#!/usr/bin/env python3
"""
collect_prompts.py

Read-only collector that extracts ONLY user-authored prompts from local
Antigravity, Codex, OpenCode, and Cline conversation histories:
  - Strictly excludes all subagent conversations and tool/system-injected turns.
  - Strips IDE/agent wrapper boilerplate while preserving attachment/context metadata.
  - Deduplicates imported/overlapping conversations & prompts across agents
    (e.g., Cline importing Codex/OpenCode history, while preserving any new turns
    added natively in Cline or rescued from deleted upstream sessions).
  - Archives results by project and conversation into Markdown + JSONL/JSON.

Requires Python 3.14+ (uses stdlib `sqlite3` and `compression.zstd`).
"""

from __future__ import annotations

import argparse
import collections
import compression.zstd as zstd
import datetime as dt
import json
import os
import re
import sqlite3
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

LOCAL_TZ = dt.timezone(dt.timedelta(hours=8))  # Asia/Shanghai (+08:00)

INVALID_FILENAME_RE = re.compile(r'[<>:"/\\|?*\x00-\x1f]+')
WHITESPACE_RE = re.compile(r"\s+")
USER_REQUEST_RE = re.compile(r"<USER_REQUEST>\s*(.*?)\s*</USER_REQUEST>", re.DOTALL)
METADATA_STRIP_RE = re.compile(
    r"<(?:ADDITIONAL_METADATA|SYSTEM_MESSAGE|USER_SETTINGS_CHANGE)>.*?</(?:ADDITIONAL_METADATA|SYSTEM_MESSAGE|USER_SETTINGS_CHANGE)>",
    re.DOTALL,
)
CLINE_USER_INPUT_RE = re.compile(r"<user_input(?:\s+[^>]*)?>\s*(.*?)\s*</user_input>", re.DOTALL)
CLINE_SYSTEM_BLOCK_RE = re.compile(
    r"<(?:recommended_plugins|environment_context|external_codex_apps_[^>]+|in-app-browser-context(?:\s+[^>]*)?|send_user_message_question_reply|permissions\s+instructions|system-reminder|AGENTS\.md)[^>]*>.*?</(?:recommended_plugins|environment_context|external_codex_apps_[^>]+|in-app-browser-context|send_user_message_question_reply|permissions\s+instructions|system-reminder|AGENTS\.md)>",
    re.DOTALL,
)


def safe_filename(text: str, max_len: int = 48, fallback: str = "untitled") -> str:
    cleaned = INVALID_FILENAME_RE.sub("_", text or "").strip(" ._")
    cleaned = WHITESPACE_RE.sub("_", cleaned)
    if not cleaned:
        return fallback
    return cleaned[:max_len].rstrip(" ._") or fallback


def normalize_win_path(raw: str | None) -> str:
    if not raw:
        return ""
    p = raw.strip()
    if p.startswith("\\\\?\\"):
        p = p[4:]
    if p.startswith("file:///"):
        parsed = urlparse(p)
        p = unquote(parsed.path)
        if re.match(r"^/[A-Za-z]:", p):
            p = p[1:]
    p = p.replace("/", "\\").rstrip("\\")
    return p


def path_key(p: str) -> str:
    return normalize_win_path(p).lower()


def normalize_for_dedup(text: str) -> str:
    return WHITESPACE_RE.sub(" ", (text or "").strip())


def ts_ms_to_iso(ts_ms: int | float | None) -> str:
    if not ts_ms:
        return ""
    try:
        sec = float(ts_ms) / 1000.0 if float(ts_ms) > 1e11 else float(ts_ms)
        return dt.datetime.fromtimestamp(sec, tz=LOCAL_TZ).isoformat(timespec="seconds")
    except Exception:
        return ""


def iso_to_local_iso(iso_str: str | None) -> str:
    if not iso_str:
        return ""
    try:
        s = iso_str.strip()
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        d = dt.datetime.fromisoformat(s)
        if d.tzinfo is None:
            d = d.replace(tzinfo=dt.timezone.utc)
        return d.astimezone(LOCAL_TZ).isoformat(timespec="seconds")
    except Exception:
        return iso_str or ""


def iso_to_epoch(iso_str: str) -> float:
    if not iso_str:
        return 0.0
    try:
        s = iso_str.strip()
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        return dt.datetime.fromisoformat(s).timestamp()
    except Exception:
        return 0.0


def date_prefix(iso_str: str) -> str:
    if len(iso_str) >= 10 and iso_str[4:5] == "-" and iso_str[7:8] == "-":
        return iso_str[:10]
    return "unknown-date"


# ---------------------------------------------------------------------------
# Codex extraction
# ---------------------------------------------------------------------------

def parse_codex_user_text(raw_text: str) -> tuple[str, dict[str, Any]]:
    """
    Separate Codex's IDE/file wrapper sections from what the user actually typed.
    Returns (clean_user_prompt, context_meta).
    """
    meta: dict[str, Any] = {
        "has_ide_context": False,
        "has_mentioned_files": False,
        "has_pasted_files": False,
        "mentioned_files": [],
    }
    if not raw_text:
        return "", meta

    text = raw_text.replace("\r\n", "\n")

    if "# Context from my IDE setup:" in text:
        meta["has_ide_context"] = True
    if "# Files mentioned by the user:" in text:
        meta["has_mentioned_files"] = True
    if "# Files pasted by the user:" in text:
        meta["has_pasted_files"] = True

    for m in re.finditer(r"^##\s+(?:Active file:\s*)?(.+?)\s*$", text, re.MULTILINE):
        header = m.group(1).strip()
        if header.lower() in ("open tabs:", "my request:", "my request for codex:"):
            continue
        if meta["has_mentioned_files"] or meta["has_pasted_files"] or meta["has_ide_context"]:
            if header not in meta["mentioned_files"] and len(meta["mentioned_files"]) < 20:
                meta["mentioned_files"].append(header[:120])

    marker_patterns = [
        r"\n##\s+My request for Codex:\s*\n",
        r"\n##\s+My request:\s*\n",
        r"^##\s+My request for Codex:\s*\n",
        r"^##\s+My request:\s*\n",
    ]
    clean = text
    for pat in marker_patterns:
        matches = list(re.finditer(pat, text))
        if matches:
            clean = text[matches[-1].end():]
            break

    return clean.strip(), meta


def scan_codex_rollout_meta(sessions_dir: Path, target_ids: set[str]) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    if not target_ids or not sessions_dir.exists():
        return result

    for root, _, files in os.walk(sessions_dir):
        for fn in files:
            matched_id = None
            for tid in target_ids:
                if tid in fn:
                    matched_id = tid
                    break
            if not matched_id:
                continue
            fp = Path(root) / fn
            try:
                if fn.endswith(".zst"):
                    raw_bytes = zstd.decompress(fp.read_bytes())
                    first_line = raw_bytes.decode("utf-8", errors="replace").split("\n", 1)[0]
                else:
                    with fp.open("r", encoding="utf-8", errors="replace") as f:
                        first_line = f.readline()
                obj = json.loads(first_line)
                if obj.get("type") == "session_meta" and isinstance(obj.get("payload"), dict):
                    result[matched_id] = obj["payload"]
            except Exception:
                continue
    return result


def is_codex_subagent_source(source_val: Any) -> bool:
    if source_val is None:
        return False
    if isinstance(source_val, dict):
        return "subagent" in source_val
    if isinstance(source_val, str):
        s = source_val.strip()
        if s.startswith("{") and "subagent" in s:
            return True
    return False


def collect_codex(user_home: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, int]]:
    codex_dir = user_home / ".codex"
    state_db = codex_dir / "state_5.sqlite"
    hist_db = codex_dir / "thread_history_1.sqlite"
    stats = {
        "codex_threads_total": 0,
        "codex_threads_kept": 0,
        "codex_subagents_skipped": 0,
        "codex_prompts_kept": 0,
    }
    if not state_db.exists() or not hist_db.exists():
        return [], [], stats

    s_con = sqlite3.connect(f"file:{state_db}?mode=ro", uri=True)
    h_con = sqlite3.connect(f"file:{hist_db}?mode=ro", uri=True)

    project_name_by_id: dict[str, str] = {}
    for pid, name in s_con.execute("SELECT id, name FROM projects").fetchall():
        if pid and name:
            project_name_by_id[pid] = name.strip()

    project_name_by_root: dict[str, str] = {}
    for pid, root_path in s_con.execute("SELECT project_id, path FROM project_roots").fetchall():
        if pid in project_name_by_id and root_path:
            project_name_by_root[path_key(root_path)] = project_name_by_id[pid]

    spawned_children = {
        r[0] for r in s_con.execute("SELECT child_thread_id FROM thread_spawn_edges").fetchall()
    }

    state_threads: dict[str, dict[str, Any]] = {}
    for row in s_con.execute(
        """
        SELECT id, source, project_id, cwd, title, created_at, updated_at,
               model, reasoning_effort, tokens_used, archived, agent_role, agent_nickname
        FROM threads
        """
    ).fetchall():
        tid = row[0]
        state_threads[tid] = {
            "id": tid,
            "source": row[1],
            "project_id": row[2],
            "cwd": normalize_win_path(row[3]),
            "title": (row[4] or "").strip(),
            "created_at": ts_ms_to_iso(row[5]),
            "updated_at": ts_ms_to_iso(row[6]),
            "model": row[7] or "",
            "reasoning_effort": row[8] or "",
            "tokens_used": row[9] or 0,
            "archived": bool(row[10]),
            "agent_role": row[11],
            "agent_nickname": row[12],
        }

    hist_user_threads = {
        r[0]
        for r in h_con.execute(
            "SELECT DISTINCT thread_id FROM thread_items WHERE item_type = 'userMessage'"
        ).fetchall()
    }

    extra_ids = hist_user_threads - set(state_threads.keys())
    extra_meta = scan_codex_rollout_meta(codex_dir / "sessions", extra_ids)

    turn_stats: dict[tuple[str, str], dict[str, Any]] = {}
    for tid, turn_id, status, dur_ms in h_con.execute(
        "SELECT thread_id, turn_id, status, duration_ms FROM thread_turns"
    ).fetchall():
        turn_stats[(tid, turn_id)] = {
            "turn_status": status or "",
            "turn_duration_ms": dur_ms,
            "command_count": 0,
            "file_change_count": 0,
            "mcp_tool_count": 0,
            "web_search_count": 0,
        }

    for tid, turn_id, itype, cnt in h_con.execute(
        """
        SELECT thread_id, turn_id, item_type, COUNT(*)
        FROM thread_items
        WHERE item_type IN ('commandExecution', 'fileChange', 'mcpToolCall', 'webSearch')
        GROUP BY thread_id, turn_id, item_type
        """
    ).fetchall():
        st = turn_stats.get((tid, turn_id))
        if not st:
            continue
        if itype == "commandExecution":
            st["command_count"] = cnt
        elif itype == "fileChange":
            st["file_change_count"] = cnt
        elif itype == "mcpToolCall":
            st["mcp_tool_count"] = cnt
        elif itype == "webSearch":
            st["web_search_count"] = cnt

    all_candidate_ids = set(state_threads.keys()) | hist_user_threads
    stats["codex_threads_total"] = len(all_candidate_ids)

    kept_threads: dict[str, dict[str, Any]] = {}
    for tid in sorted(all_candidate_ids):
        if tid in spawned_children:
            stats["codex_subagents_skipped"] += 1
            continue

        if tid in state_threads:
            info = state_threads[tid]
            if is_codex_subagent_source(info["source"]) or info["agent_role"] or info["agent_nickname"]:
                stats["codex_subagents_skipped"] += 1
                continue
            kept_threads[tid] = info
        else:
            meta = extra_meta.get(tid)
            if not meta:
                stats["codex_subagents_skipped"] += 1
                continue
            if is_codex_subagent_source(meta.get("source")) or meta.get("parent_thread_id"):
                stats["codex_subagents_skipped"] += 1
                continue
            kept_threads[tid] = {
                "id": tid,
                "source": str(meta.get("source") or "vscode"),
                "project_id": "",
                "cwd": normalize_win_path(meta.get("cwd")),
                "title": "",
                "created_at": iso_to_local_iso(meta.get("timestamp")),
                "updated_at": "",
                "model": "",
                "reasoning_effort": "",
                "tokens_used": 0,
                "archived": True,
                "agent_role": None,
                "agent_nickname": None,
            }

    def resolve_codex_project(info: dict[str, Any]) -> str:
        pid = info.get("project_id") or ""
        if pid and pid in project_name_by_id:
            return project_name_by_id[pid]
        cwd = info.get("cwd") or ""
        ck = path_key(cwd)
        if ck in project_name_by_root:
            return project_name_by_root[ck]
        best_len = 0
        best_name = ""
        for rk, rname in project_name_by_root.items():
            if ck.startswith(rk + "\\") and len(rk) > best_len:
                best_len = len(rk)
                best_name = rname
        if best_name:
            return best_name
        if cwd:
            return Path(cwd).name or "未分类项目"
        return "未分类项目"

    conversations: list[dict[str, Any]] = []
    prompts: list[dict[str, Any]] = []

    for tid, info in kept_threads.items():
        rows = h_con.execute(
            """
            SELECT turn_id, item_id, rollout_ordinal, created_at_ms, item_json
            FROM thread_items
            WHERE thread_id = ? AND item_type = 'userMessage'
            ORDER BY rollout_ordinal ASC, created_at_ms ASC
            """,
            (tid,),
        ).fetchall()

        if not rows:
            continue

        proj_name = resolve_codex_project(info)
        conv_prompts: list[dict[str, Any]] = []
        prev_epoch: float | None = None

        for turn_id, item_id, ordinal, created_ms, item_json in rows:
            try:
                obj = json.loads(item_json)
            except Exception:
                continue

            text_parts: list[str] = []
            image_count = 0
            for c in obj.get("content", []):
                if not isinstance(c, dict):
                    continue
                ctype = c.get("type")
                if ctype in ("text", "input_text"):
                    t = c.get("text", "")
                    if t:
                        text_parts.append(t)
                elif ctype in ("localImage", "image", "input_image"):
                    image_count += 1

            raw_text = "\n".join(text_parts)
            clean_text, ctx_meta = parse_codex_user_text(raw_text)
            if not clean_text and image_count == 0:
                continue
            if not clean_text and image_count > 0:
                clean_text = f"[仅发送图片 x{image_count}]"

            ts_iso = ts_ms_to_iso(created_ms)
            cur_epoch = iso_to_epoch(ts_iso)
            delta_sec = (
                round(cur_epoch - prev_epoch, 1)
                if (prev_epoch is not None and cur_epoch > 0 and prev_epoch > 0)
                else None
            )
            if cur_epoch > 0:
                prev_epoch = cur_epoch

            tstat = turn_stats.get((tid, turn_id), {})
            tool_total = (
                tstat.get("command_count", 0)
                + tstat.get("file_change_count", 0)
                + tstat.get("mcp_tool_count", 0)
                + tstat.get("web_search_count", 0)
            )
            conv_prompts.append(
                {
                    "source": "codex",
                    "project_name": proj_name,
                    "workspace_path": info["cwd"],
                    "conversation_id": tid,
                    "conversation_title": info["title"],
                    "turn_index": len(conv_prompts) + 1,
                    "timestamp": ts_iso,
                    "prompt_text": clean_text,
                    "char_count": len(clean_text),
                    "has_images": image_count > 0,
                    "image_count": image_count,
                    "has_ide_context": ctx_meta["has_ide_context"],
                    "has_mentioned_files": ctx_meta["has_mentioned_files"],
                    "has_pasted_files": ctx_meta["has_pasted_files"],
                    "mentioned_files": ctx_meta["mentioned_files"],
                    "time_since_prev_prompt_sec": delta_sec,
                    "model": info["model"],
                    "turn_status": tstat.get("turn_status", ""),
                    "turn_duration_ms": tstat.get("turn_duration_ms"),
                    "assistant_tool_calls_count": tool_total,
                    "assistant_command_count": tstat.get("command_count", 0),
                    "assistant_file_change_count": tstat.get("file_change_count", 0),
                }
            )

        if not conv_prompts:
            continue

        title = info["title"]
        if not title or title.startswith("# Files ") or title.startswith("# Context from my IDE"):
            first_line = conv_prompts[0]["prompt_text"].splitlines()[0].strip()
            title = first_line[:60] + ("..." if len(first_line) > 60 else "")
        for p in conv_prompts:
            p["conversation_title"] = title

        created_at = info["created_at"] or conv_prompts[0]["timestamp"]
        updated_at = info["updated_at"] or conv_prompts[-1]["timestamp"]

        conversations.append(
            {
                "source": "codex",
                "project_name": proj_name,
                "workspace_path": info["cwd"],
                "conversation_id": tid,
                "title": title,
                "created_at": created_at,
                "updated_at": updated_at,
                "prompt_count": len(conv_prompts),
                "total_user_chars": sum(p["char_count"] for p in conv_prompts),
                "model": info["model"],
                "tokens_used": info["tokens_used"],
                "archived": info["archived"],
            }
        )
        prompts.extend(conv_prompts)
        stats["codex_threads_kept"] += 1
        stats["codex_prompts_kept"] += len(conv_prompts)

    s_con.close()
    h_con.close()
    return conversations, prompts, stats


# ---------------------------------------------------------------------------
# Antigravity extraction
# ---------------------------------------------------------------------------

def parse_antigravity_user_text(raw_content: str) -> tuple[str, dict[str, Any]]:
    meta: dict[str, Any] = {
        "had_user_request_tag": False,
        "has_at_quote": False,
    }
    if not raw_content:
        return "", meta

    text = raw_content.replace("\r\n", "\n")
    m = USER_REQUEST_RE.search(text)
    if m:
        meta["had_user_request_tag"] = True
        clean = m.group(1).strip()
    else:
        clean = METADATA_STRIP_RE.sub("", text).strip()

    if "@[Quote]" in clean or "@[" in clean:
        meta["has_at_quote"] = True
    return clean, meta


def load_full_steps(full_path: Path, needed_steps: set[int]) -> dict[int, str]:
    recovered: dict[int, str] = {}
    if not needed_steps or not full_path.exists():
        return recovered
    with full_path.open("r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except Exception:
                continue
            si = obj.get("step_index")
            if si in needed_steps and obj.get("type") == "USER_INPUT":
                content = obj.get("content")
                if isinstance(content, str):
                    recovered[si] = content
                if len(recovered) == len(needed_steps):
                    break
    return recovered


def collect_antigravity(user_home: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, int]]:
    ag_dir = user_home / ".gemini" / "antigravity"
    brain_dir = ag_dir / "brain"
    summary_db = ag_dir / "conversation_summaries.db"
    stats = {
        "ag_dirs_total": 0,
        "ag_convs_kept": 0,
        "ag_subagents_skipped": 0,
        "ag_prompts_kept": 0,
        "ag_truncated_recovered": 0,
    }
    if not brain_dir.exists():
        return [], [], stats

    summaries: dict[str, dict[str, Any]] = {}
    fts_project_by_conv: dict[str, str] = {}
    if summary_db.exists():
        con = sqlite3.connect(f"file:{summary_db}?mode=ro", uri=True)
        for row in con.execute(
            """
            SELECT conversation_id, title, workspace_uris, project_id,
                   parent_conversation_id, nesting_depth, agent_name,
                   last_modified_time, last_user_input_time
            FROM conversation_summaries
            """
        ).fetchall():
            cid = row[0]
            ws_list: list[str] = []
            if row[2]:
                try:
                    parsed = json.loads(row[2])
                    if isinstance(parsed, list):
                        ws_list = [normalize_win_path(x) for x in parsed if x]
                except Exception:
                    ws_list = [normalize_win_path(row[2])]
            summaries[cid] = {
                "title": (row[1] or "").strip(),
                "workspace_path": ws_list[0] if ws_list else "",
                "all_workspaces": ws_list,
                "project_id": row[3] or "",
                "parent_conversation_id": row[4] or "",
                "nesting_depth": row[5] or 0,
                "agent_name": row[6] or "",
                "last_modified_time": ts_ms_to_iso(row[7]),
                "last_user_input_time": ts_ms_to_iso(row[8]),
            }
        for cid, proj in con.execute(
            "SELECT DISTINCT conversation_id, project FROM conversations_fts WHERE project IS NOT NULL AND project != ''"
        ).fetchall():
            if cid and proj:
                fts_project_by_conv[cid] = proj.strip()
        con.close()

    def resolve_ag_project(cid: str, sm: dict[str, Any] | None) -> tuple[str, str]:
        ws = (sm or {}).get("workspace_path", "")
        proj = fts_project_by_conv.get(cid, "")
        if not proj and ws:
            proj = Path(ws).name
        if not proj:
            proj = "未分类项目"
        return proj, ws

    conversations: list[dict[str, Any]] = []
    prompts: list[dict[str, Any]] = []

    for entry in sorted(brain_dir.iterdir()):
        if not entry.is_dir():
            continue
        t_path = entry / ".system_generated" / "logs" / "transcript.jsonl"
        if not t_path.exists():
            continue
        stats["ag_dirs_total"] += 1
        cid = entry.name
        sm = summaries.get(cid)

        if sm and (sm["parent_conversation_id"] or sm["nesting_depth"] > 0 or sm["agent_name"]):
            stats["ag_subagents_skipped"] += 1
            continue

        events: list[dict[str, Any]] = []
        truncated_steps: set[int] = set()
        with t_path.open("r", encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                except Exception:
                    continue
                events.append(obj)
                if (
                    obj.get("type") == "USER_INPUT"
                    and obj.get("source") == "USER_EXPLICIT"
                    and "content" in (obj.get("truncated_fields") or [])
                ):
                    if isinstance(obj.get("step_index"), int):
                        truncated_steps.add(obj["step_index"])

        full_steps = load_full_steps(
            entry / ".system_generated" / "logs" / "transcript_full.jsonl",
            truncated_steps,
        )
        stats["ag_truncated_recovered"] += len(full_steps)

        user_indices = [
            idx
            for idx, ev in enumerate(events)
            if ev.get("type") == "USER_INPUT" and ev.get("source") == "USER_EXPLICIT"
        ]
        if not user_indices:
            continue

        proj_name, ws_path = resolve_ag_project(cid, sm)
        conv_prompts: list[dict[str, Any]] = []
        prev_epoch: float | None = None
        models_seen: list[str] = []

        for pos, ev_idx in enumerate(user_indices):
            ev = events[ev_idx]
            next_idx = user_indices[pos + 1] if pos + 1 < len(user_indices) else len(events)
            si = ev.get("step_index")
            raw_content = full_steps.get(si, ev.get("content", ""))
            if not isinstance(raw_content, str):
                raw_content = str(raw_content)

            clean_text, ctx_meta = parse_antigravity_user_text(raw_content)
            if not clean_text:
                continue

            tool_calls_count = 0
            had_error = False
            turn_model = ""
            for sub_ev in events[ev_idx + 1 : next_idx]:
                st = sub_ev.get("type")
                if st == "PLANNER_RESPONSE":
                    if sub_ev.get("model") and not turn_model:
                        turn_model = sub_ev["model"]
                    tcs = sub_ev.get("tool_calls")
                    if isinstance(tcs, list):
                        tool_calls_count += len(tcs)
                elif st == "ERROR_MESSAGE":
                    had_error = True
            if turn_model:
                models_seen.append(turn_model)

            ts_iso = iso_to_local_iso(ev.get("created_at"))
            cur_epoch = iso_to_epoch(ts_iso)
            delta_sec = (
                round(cur_epoch - prev_epoch, 1)
                if (prev_epoch is not None and cur_epoch > 0 and prev_epoch > 0)
                else None
            )
            if cur_epoch > 0:
                prev_epoch = cur_epoch

            conv_prompts.append(
                {
                    "source": "antigravity",
                    "project_name": proj_name,
                    "workspace_path": ws_path,
                    "conversation_id": cid,
                    "conversation_title": (sm or {}).get("title", ""),
                    "turn_index": len(conv_prompts) + 1,
                    "timestamp": ts_iso,
                    "prompt_text": clean_text,
                    "char_count": len(clean_text),
                    "has_images": False,
                    "image_count": 0,
                    "has_ide_context": ctx_meta["has_at_quote"],
                    "has_mentioned_files": False,
                    "has_pasted_files": False,
                    "mentioned_files": [],
                    "time_since_prev_prompt_sec": delta_sec,
                    "model": turn_model,
                    "turn_status": "error" if had_error else "completed",
                    "turn_duration_ms": None,
                    "assistant_tool_calls_count": tool_calls_count,
                }
            )

        if not conv_prompts:
            continue

        title = (sm or {}).get("title", "")
        if not title:
            first_line = conv_prompts[0]["prompt_text"].splitlines()[0].strip()
            title = first_line[:60] + ("..." if len(first_line) > 60 else "")
        for p in conv_prompts:
            p["conversation_title"] = title

        conversations.append(
            {
                "source": "antigravity",
                "project_name": proj_name,
                "workspace_path": ws_path,
                "conversation_id": cid,
                "title": title,
                "created_at": conv_prompts[0]["timestamp"],
                "updated_at": conv_prompts[-1]["timestamp"],
                "prompt_count": len(conv_prompts),
                "total_user_chars": sum(p["char_count"] for p in conv_prompts),
                "model": models_seen[-1] if models_seen else "",
                "tokens_used": 0,
                "archived": False,
            }
        )
        prompts.extend(conv_prompts)
        stats["ag_convs_kept"] += 1
        stats["ag_prompts_kept"] += len(conv_prompts)

    return conversations, prompts, stats


# ---------------------------------------------------------------------------
# OpenCode extraction
# ---------------------------------------------------------------------------

def collect_opencode(user_home: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, int]]:
    oc_db = user_home / ".local" / "share" / "opencode" / "opencode.db"
    stats = {
        "opencode_sessions_total": 0,
        "opencode_sessions_kept": 0,
        "opencode_subagents_skipped": 0,
        "opencode_prompts_kept": 0,
    }
    if not oc_db.exists():
        return [], [], stats

    con = sqlite3.connect(f"file:{oc_db}?mode=ro", uri=True)

    proj_by_id: dict[str, tuple[str, str]] = {}
    for pid, name, worktree in con.execute("SELECT id, name, worktree FROM project").fetchall():
        wt = normalize_win_path(worktree)
        pname = (name or "").strip() or (Path(wt).name if wt and wt not in ("\\", "/") else "")
        proj_by_id[pid] = (pname, wt)

    sessions = con.execute(
        """
        SELECT id, project_id, parent_id, directory, title, model,
               tokens_input, tokens_output, time_created, time_updated, time_archived
        FROM session_v2
        ORDER BY time_created ASC
        """
    ).fetchall()
    stats["opencode_sessions_total"] = len(sessions)

    top_sessions: dict[str, dict[str, Any]] = {}
    for row in sessions:
        sid, pid, parent_id, directory, title, model, t_in, t_out, tc, tu, ta = row
        if parent_id:
            stats["opencode_subagents_skipped"] += 1
            continue
        dir_norm = normalize_win_path(directory)
        p_name, p_wt = proj_by_id.get(pid or "", ("", ""))
        ws = dir_norm or p_wt
        if not p_name:
            p_name = Path(ws).name if ws and ws not in ("\\", "/") else "未分类项目"
        top_sessions[sid] = {
            "id": sid,
            "project_name": p_name,
            "workspace_path": ws,
            "title": (title or "").strip(),
            "model": (model or "").strip(),
            "tokens_used": (t_in or 0) + (t_out or 0),
            "created_at": ts_ms_to_iso(tc),
            "updated_at": ts_ms_to_iso(tu),
            "archived": bool(ta),
        }

    # Pre-group session_message rows per top-level session (for user text + lightweight assistant step count)
    msgs_by_session: dict[str, list[tuple[int, str, int, str]]] = collections.defaultdict(list)
    for sid, seq, mtype, tc, data in con.execute(
        """
        SELECT session_id, seq, type, time_created, data
        FROM session_message
        WHERE type IN ('user', 'assistant')
        ORDER BY session_id ASC, seq ASC, time_created ASC
        """
    ).fetchall():
        if sid in top_sessions:
            msgs_by_session[sid].append((seq, mtype, tc, data))
    con.close()

    conversations: list[dict[str, Any]] = []
    prompts: list[dict[str, Any]] = []

    for sid, info in top_sessions.items():
        seq_rows = msgs_by_session.get(sid, [])
        user_positions = [idx for idx, r in enumerate(seq_rows) if r[1] == "user"]
        if not user_positions:
            continue

        conv_prompts: list[dict[str, Any]] = []
        prev_epoch: float | None = None

        for pos, u_idx in enumerate(user_positions):
            seq, _, tc, raw_data = seq_rows[u_idx]
            next_idx = user_positions[pos + 1] if pos + 1 < len(user_positions) else len(seq_rows)
            try:
                obj = json.loads(raw_data)
            except Exception:
                continue

            text = (obj.get("text") or "").replace("\r\n", "\n").strip()
            files = obj.get("files") or []
            img_count = 0
            mentioned: list[str] = []
            if isinstance(files, list):
                for fobj in files:
                    if not isinstance(fobj, dict):
                        continue
                    mime = str(fobj.get("mime") or "")
                    fname = str(fobj.get("filename") or fobj.get("url") or "")
                    if mime.startswith("image/"):
                        img_count += 1
                    elif fname:
                        mentioned.append(fname[:120])

            if not text and img_count == 0:
                continue
            if not text and img_count > 0:
                text = f"[仅发送图片 x{img_count}]"

            # Count assistant steps in this turn
            asst_steps = sum(1 for r in seq_rows[u_idx + 1 : next_idx] if r[1] == "assistant")

            ts_raw = (obj.get("time") or {}).get("created") if isinstance(obj.get("time"), dict) else None
            ts_iso = ts_ms_to_iso(ts_raw or tc)
            cur_epoch = iso_to_epoch(ts_iso)
            delta_sec = (
                round(cur_epoch - prev_epoch, 1)
                if (prev_epoch is not None and cur_epoch > 0 and prev_epoch > 0)
                else None
            )
            if cur_epoch > 0:
                prev_epoch = cur_epoch

            conv_prompts.append(
                {
                    "source": "opencode",
                    "project_name": info["project_name"],
                    "workspace_path": info["workspace_path"],
                    "conversation_id": sid,
                    "conversation_title": info["title"],
                    "turn_index": len(conv_prompts) + 1,
                    "timestamp": ts_iso,
                    "prompt_text": text,
                    "char_count": len(text),
                    "has_images": img_count > 0,
                    "image_count": img_count,
                    "has_ide_context": False,
                    "has_mentioned_files": len(mentioned) > 0,
                    "has_pasted_files": False,
                    "mentioned_files": mentioned[:20],
                    "time_since_prev_prompt_sec": delta_sec,
                    "model": info["model"],
                    "turn_status": "completed",
                    "turn_duration_ms": None,
                    "assistant_tool_calls_count": asst_steps,
                }
            )

        if not conv_prompts:
            continue

        title = info["title"]
        if not title:
            first_line = conv_prompts[0]["prompt_text"].splitlines()[0].strip()
            title = first_line[:60] + ("..." if len(first_line) > 60 else "")
        for p in conv_prompts:
            p["conversation_title"] = title

        conversations.append(
            {
                "source": "opencode",
                "project_name": info["project_name"],
                "workspace_path": info["workspace_path"],
                "conversation_id": sid,
                "title": title,
                "created_at": info["created_at"] or conv_prompts[0]["timestamp"],
                "updated_at": info["updated_at"] or conv_prompts[-1]["timestamp"],
                "prompt_count": len(conv_prompts),
                "total_user_chars": sum(p["char_count"] for p in conv_prompts),
                "model": info["model"],
                "tokens_used": info["tokens_used"],
                "archived": info["archived"],
            }
        )
        prompts.extend(conv_prompts)
        stats["opencode_sessions_kept"] += 1
        stats["opencode_prompts_kept"] += len(conv_prompts)

    return conversations, prompts, stats


# ---------------------------------------------------------------------------
# Cline extraction
# ---------------------------------------------------------------------------

def parse_cline_user_text(raw_text: str) -> tuple[str, dict[str, Any]]:
    """
    Clean Cline user messages:
      - Unwrap <user_input mode="act|plan">...</user_input> (native Cline input)
      - Drop Codex/harness system-injected XML blocks (<recommended_plugins>, <environment_context>, etc.)
      - Strip Codex IDE wrapper headers if the turn was imported from Codex
    """
    meta: dict[str, Any] = {
        "is_native_cline_turn": False,
        "has_ide_context": False,
        "has_mentioned_files": False,
        "has_pasted_files": False,
        "mentioned_files": [],
    }
    if not raw_text:
        return "", meta

    text = raw_text.replace("\r\n", "\n").strip()

    # Check native <user_input ...>...</user_input>
    m_ui = CLINE_USER_INPUT_RE.search(text)
    if m_ui:
        meta["is_native_cline_turn"] = True
        text = m_ui.group(1).strip()

    # Remove known harness/system XML blocks
    text = CLINE_SYSTEM_BLOCK_RE.sub("", text).strip()
    if not text:
        return "", meta

    # Skip residual single-tag system messages
    if re.fullmatch(r"<[a-zA-Z0-9_:-]+(?:\s+[^>]*)?>.*</[a-zA-Z0-9_:-]+>", text, re.DOTALL):
        tag_name = re.match(r"<([a-zA-Z0-9_:-]+)", text)
        if tag_name and tag_name.group(1).lower() in (
            "recommended_plugins",
            "environment_context",
            "send_user_message_question_reply",
            "in-app-browser-context",
        ):
            return "", meta

    # Also apply Codex wrapper cleaner in case of imported Codex prompt
    clean, codex_meta = parse_codex_user_text(text)
    meta["has_ide_context"] = codex_meta["has_ide_context"]
    meta["has_mentioned_files"] = codex_meta["has_mentioned_files"]
    meta["has_pasted_files"] = codex_meta["has_pasted_files"]
    meta["mentioned_files"] = codex_meta["mentioned_files"]
    return clean.strip(), meta


def collect_cline(user_home: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, int]]:
    cline_db = user_home / ".cline" / "data" / "db" / "sessions.db"
    stats = {
        "cline_sessions_total": 0,
        "cline_sessions_raw_kept": 0,
        "cline_subagents_skipped": 0,
        "cline_prompts_raw_kept": 0,
    }
    if not cline_db.exists():
        return [], [], stats

    con = sqlite3.connect(f"file:{cline_db}?mode=ro", uri=True)
    rows = con.execute(
        """
        SELECT session_id, started_at, ended_at, model, cwd, workspace_root,
               parent_session_id, parent_agent_id, is_subagent, metadata_json, messages_path
        FROM sessions
        ORDER BY started_at ASC
        """
    ).fetchall()
    con.close()

    stats["cline_sessions_total"] = len(rows)
    conversations: list[dict[str, Any]] = []
    prompts: list[dict[str, Any]] = []

    for (
        sid,
        started_at,
        ended_at,
        model,
        cwd,
        ws_root,
        parent_sid,
        parent_aid,
        is_sub,
        meta_json,
        msg_path,
    ) in rows:
        if is_sub or parent_sid or parent_aid:
            stats["cline_subagents_skipped"] += 1
            continue

        mp = Path(msg_path) if msg_path else (user_home / ".cline" / "data" / "sessions" / sid / f"{sid}.messages.json")
        if not mp.exists():
            continue

        try:
            meta = json.loads(meta_json) if meta_json else {}
            msg_doc = json.loads(mp.read_text(encoding="utf-8", errors="replace"))
        except Exception:
            continue

        msgs = msg_doc.get("messages") if isinstance(msg_doc, dict) else []
        if not isinstance(msgs, list):
            continue

        ws = normalize_win_path(ws_root or cwd)
        proj_name = Path(ws).name if ws else "未分类项目"
        title = (meta.get("title") or "").strip() if isinstance(meta, dict) else ""
        origin = meta.get("sessionHistoryOrigin") if isinstance(meta, dict) else None
        imported_from = origin.get("trigger") if isinstance(origin, dict) and origin.get("mode") == "import" else None

        # Extract non-tool_result user text turns + count assistant tool_use turns in between
        user_msg_indices: list[tuple[int, str, int, dict[str, Any]]] = []
        for idx, m in enumerate(msgs):
            if not isinstance(m, dict) or m.get("role") != "user":
                continue
            content = m.get("content")
            text_parts: list[str] = []
            img_count = 0
            if isinstance(content, str):
                if content.strip():
                    text_parts.append(content)
            elif isinstance(content, list):
                for c in content:
                    if not isinstance(c, dict):
                        continue
                    ct = c.get("type")
                    if ct == "text" and (c.get("text") or "").strip():
                        text_parts.append(c["text"])
                    elif ct in ("image", "input_image", "localImage"):
                        img_count += 1
            if not text_parts and img_count == 0:
                continue
            clean_text, cmeta = parse_cline_user_text("\n".join(text_parts))
            if not clean_text and img_count == 0:
                continue
            if not clean_text and img_count > 0:
                clean_text = f"[仅发送图片 x{img_count}]"
            user_msg_indices.append((idx, clean_text, img_count, cmeta))

        if not user_msg_indices:
            continue

        conv_prompts: list[dict[str, Any]] = []
        start_iso = iso_to_local_iso(started_at)
        end_iso = iso_to_local_iso(ended_at)

        for pos, (m_idx, clean_text, img_count, cmeta) in enumerate(user_msg_indices):
            next_m_idx = user_msg_indices[pos + 1][0] if pos + 1 < len(user_msg_indices) else len(msgs)
            tool_calls = 0
            for sub_m in msgs[m_idx + 1 : next_m_idx]:
                if isinstance(sub_m, dict) and sub_m.get("role") == "assistant":
                    sc = sub_m.get("content")
                    if isinstance(sc, list):
                        tool_calls += sum(1 for x in sc if isinstance(x, dict) and x.get("type") == "tool_use")

            # Messages in Cline often don't carry per-message timestamps; fallback to session start/end
            m_obj = msgs[m_idx]
            m_ts = m_obj.get("timestamp") or m_obj.get("createdAt") or m_obj.get("ts")
            if isinstance(m_ts, (int, float)):
                ts_iso = ts_ms_to_iso(m_ts)
            elif isinstance(m_ts, str):
                ts_iso = iso_to_local_iso(m_ts)
            else:
                ts_iso = start_iso if pos == 0 else ""

            conv_prompts.append(
                {
                    "source": "cline",
                    "project_name": proj_name,
                    "workspace_path": ws,
                    "conversation_id": sid,
                    "conversation_title": title,
                    "turn_index": len(conv_prompts) + 1,
                    "timestamp": ts_iso,
                    "prompt_text": clean_text,
                    "char_count": len(clean_text),
                    "has_images": img_count > 0,
                    "image_count": img_count,
                    "has_ide_context": cmeta["has_ide_context"],
                    "has_mentioned_files": cmeta["has_mentioned_files"],
                    "has_pasted_files": cmeta["has_pasted_files"],
                    "mentioned_files": cmeta["mentioned_files"],
                    "time_since_prev_prompt_sec": None,
                    "model": (model or "").strip(),
                    "turn_status": "completed",
                    "turn_duration_ms": None,
                    "assistant_tool_calls_count": tool_calls,
                    "cline_native_turn": cmeta["is_native_cline_turn"],
                    "cline_imported_from": imported_from,
                }
            )

        if not title or title.startswith("<recommended_plugins>"):
            first_line = conv_prompts[0]["prompt_text"].splitlines()[0].strip()
            title = first_line[:60] + ("..." if len(first_line) > 60 else "")
        for p in conv_prompts:
            p["conversation_title"] = title

        conversations.append(
            {
                "source": "cline",
                "project_name": proj_name,
                "workspace_path": ws,
                "conversation_id": sid,
                "title": title,
                "created_at": start_iso,
                "updated_at": end_iso or start_iso,
                "prompt_count": len(conv_prompts),
                "total_user_chars": sum(p["char_count"] for p in conv_prompts),
                "model": (model or "").strip(),
                "tokens_used": 0,
                "archived": False,
                "cline_imported_from": imported_from,
            }
        )
        prompts.extend(conv_prompts)
        stats["cline_sessions_raw_kept"] += 1
        stats["cline_prompts_raw_kept"] += len(conv_prompts)

    return conversations, prompts, stats


# ---------------------------------------------------------------------------
# Project name harmonization & cross-agent deduplication
# ---------------------------------------------------------------------------

PROJECT_ALIASES = {
    "intro-to-bd-final-project-12-new": "intro-to-BD-final-project-12",
    "大物复习": "grade-2-at-ruixin__大物下",
    "离散复习": "grade-2-at-ruixin__离散复习",
    "读论文": "grade-2-at-ruixin__读论文",
    "python": "grade-2-at-ruixin__python",
    "算法": "grade-2-at-ruixin__算法",
    "oasis-game-对比操作 - 副本": "oasis-game-draft",
    "oasis-game-对比操作": "oasis-game-draft",
}


def harmonize_project_name(proj: str, workspace_path: str) -> str:
    p = (proj or "").strip()
    low = p.lower()
    if low in PROJECT_ALIASES:
        return PROJECT_ALIASES[low]
    wp_norm = normalize_win_path(workspace_path)
    m = re.search(r"grade-2-at-ruixin\\([^\\]+)$", wp_norm, re.IGNORECASE)
    if m:
        return f"grade-2-at-ruixin__{m.group(1)}"
    if "oasis-game-draft" in wp_norm.lower() or "oasis-game-对比操作" in wp_norm:
        return "oasis-game-draft"
    return p or "未分类项目"


def deduplicate_across_sources(
    conversations: list[dict[str, Any]],
    prompts: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, int]]:
    """
    Deduplicate imported / overlapping conversations & prompts across agents.

    Priority order: antigravity -> codex -> opencode -> cline.
    Strategy:
      - Maintain an index of already-kept conversations' normalized prompt sets
        and substantial prompt fingerprints (len >= 15 chars).
      - When evaluating a later conversation (especially Cline sessions imported
        from Codex/OpenCode):
        1. Find any earlier kept conversation(s) that share >=1 substantial prompt
           (or share the exact same project + >=2 identical prompts).
        2. Drop any prompt in this conversation that already appeared in those
           matched conversation(s) (including short prompts like "继续" that were
           part of the imported history), OR any substantial prompt (len >= 25)
           that already appeared verbatim in the same project from another source.
        3. Keep any remaining NEW prompts (e.g., native Cline follow-up turns or
           sessions rescued from deleted Codex/OpenCode threads).
        4. If 0 prompts remain, drop the duplicate conversation completely.
    """
    source_priority = {"antigravity": 0, "codex": 1, "opencode": 2, "cline": 3}

    prompts_by_conv: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    for p in prompts:
        prompts_by_conv[p["conversation_id"]].append(p)
    for cid in prompts_by_conv:
        prompts_by_conv[cid].sort(key=lambda x: x["turn_index"])

    # Sort conversations by source priority, then created_at ascending
    ordered_convs = sorted(
        conversations,
        key=lambda c: (source_priority.get(c["source"], 99), c.get("created_at") or "", c["conversation_id"]),
    )

    # Indexes built from accepted conversations
    kept_conv_norms: dict[str, set[str]] = {}
    substantial_to_cids: dict[str, set[str]] = collections.defaultdict(set)
    proj_substantial_seen: set[tuple[str, str]] = set()

    dedup_convs: list[dict[str, Any]] = []
    dedup_prompts: list[dict[str, Any]] = []
    dedup_stats = {
        "dedup_conversations_dropped": 0,
        "dedup_conversations_trimmed": 0,
        "dedup_prompts_dropped": 0,
    }

    for c in ordered_convs:
        cid = c["conversation_id"]
        c_prompts = prompts_by_conv.get(cid, [])
        if not c_prompts:
            continue

        # Identify matched upstream conversations via substantial prompts (>= 15 chars)
        matched_cids: set[str] = set()
        for p in c_prompts:
            norm = normalize_for_dedup(p["prompt_text"])
            if len(norm) >= 15 and norm in substantial_to_cids:
                matched_cids.update(substantial_to_cids[norm])

        matched_prompt_pool: set[str] = set()
        for mcid in matched_cids:
            matched_prompt_pool.update(kept_conv_norms.get(mcid, set()))

        surviving: list[dict[str, Any]] = []
        dropped_here = 0

        for p in c_prompts:
            norm = normalize_for_dedup(p["prompt_text"])
            is_dup = False

            # Native Cline <user_input> turns are only dropped if exact same prompt already seen in matched conv
            if matched_cids and norm in matched_prompt_pool:
                is_dup = True
            elif c["source"] == "cline" and len(norm) >= 25 and (c["project_name"], norm) in proj_substantial_seen:
                is_dup = True

            if is_dup:
                dropped_here += 1
            else:
                surviving.append(p)

        dedup_stats["dedup_prompts_dropped"] += dropped_here

        if not surviving:
            dedup_stats["dedup_conversations_dropped"] += 1
            continue

        if dropped_here > 0:
            dedup_stats["dedup_conversations_trimmed"] += 1
            # Re-number surviving turns cleanly (1..N) while preserving original_turn_index
            for idx, p in enumerate(surviving, 1):
                p["original_turn_index"] = p["turn_index"]
                p["turn_index"] = idx
            c = dict(c)
            c["prompt_count"] = len(surviving)
            c["total_user_chars"] = sum(p["char_count"] for p in surviving)
            c["dedup_skipped_turns"] = dropped_here

        # Register surviving conversation into indexes
        norms_set: set[str] = set()
        for p in surviving:
            norm = normalize_for_dedup(p["prompt_text"])
            norms_set.add(norm)
            if len(norm) >= 15:
                substantial_to_cids[norm].add(cid)
            if len(norm) >= 25:
                proj_substantial_seen.add((c["project_name"], norm))
        kept_conv_norms[cid] = norms_set

        dedup_convs.append(c)
        dedup_prompts.extend(surviving)

    return dedup_convs, dedup_prompts, dedup_stats


# ---------------------------------------------------------------------------
# Archive writer
# ---------------------------------------------------------------------------

def write_archive(
    out_dir: Path,
    conversations: list[dict[str, Any]],
    prompts: list[dict[str, Any]],
    stats: dict[str, int],
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    by_proj_dir = out_dir / "by_project"

    if by_proj_dir.exists():
        for old_md in by_proj_dir.rglob("*.md"):
            old_md.unlink()
        # Clean empty project directories
        for d in sorted(by_proj_dir.iterdir(), reverse=True):
            if d.is_dir() and not any(d.iterdir()):
                d.rmdir()
    by_proj_dir.mkdir(parents=True, exist_ok=True)

    conversations.sort(key=lambda c: (c.get("created_at") or "", c["conversation_id"]), reverse=True)
    prompts_by_conv: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    for p in prompts:
        prompts_by_conv[p["conversation_id"]].append(p)
    for cid in prompts_by_conv:
        prompts_by_conv[cid].sort(key=lambda p: p["turn_index"])

    prompts_sorted: list[dict[str, Any]] = []
    for c in sorted(conversations, key=lambda x: (x["project_name"], x.get("created_at") or "", x["conversation_id"])):
        prompts_sorted.extend(prompts_by_conv[c["conversation_id"]])

    with (out_dir / "prompts.jsonl").open("w", encoding="utf-8", newline="\n") as f:
        for rec in prompts_sorted:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    with (out_dir / "conversations.json").open("w", encoding="utf-8", newline="\n") as f:
        json.dump(
            {
                "generated_at": dt.datetime.now(tz=LOCAL_TZ).isoformat(timespec="seconds"),
                "stats": stats,
                "conversations": conversations,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    convs_by_proj: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    for c in conversations:
        convs_by_proj[c["project_name"]].append(c)

    project_index_rows: list[tuple[str, int, int, int, int, int, int, str]] = []

    for proj_name, proj_convs in sorted(
        convs_by_proj.items(),
        key=lambda kv: (-sum(x["prompt_count"] for x in kv[1]), kv[0]),
    ):
        proj_slug = safe_filename(proj_name, max_len=64, fallback="project")
        pdir = by_proj_dir / proj_slug
        pdir.mkdir(parents=True, exist_ok=True)

        proj_convs.sort(key=lambda c: (c.get("created_at") or "", c["conversation_id"]), reverse=True)
        src_counts = collections.Counter(c["source"] for c in proj_convs)
        tot_p = sum(c["prompt_count"] for c in proj_convs)
        tot_chars = sum(c["total_user_chars"] for c in proj_convs)

        proj_summary_lines = [
            f"# 项目：{proj_name}",
            "",
            (
                f"- 对话总数：**{len(proj_convs)}**"
                f"（Antigravity: {src_counts['antigravity']} / Codex: {src_counts['codex']}"
                f" / OpenCode: {src_counts['opencode']} / Cline: {src_counts['cline']}）"
            ),
            f"- 提示词总数：**{tot_p}** 条（总字数：{tot_chars:,}）",
            "",
            "## 对话列表",
            "",
            "| 日期 | 工具 | 提示词数 | 对话标题 | 文件 |",
            "| :--- | :--- | ---: | :--- | :--- |",
        ]

        for c in proj_convs:
            cid = c["conversation_id"]
            d_pref = date_prefix(c.get("created_at") or "")
            t_slug = safe_filename(c["title"], max_len=36, fallback="session")
            fname = f"{d_pref}_{c['source']}_{t_slug}_{cid[:8]}.md"
            fpath = pdir / fname

            safe_title = c["title"].replace("|", "\\|").replace("\n", " ")
            proj_summary_lines.append(
                f"| {d_pref} | {c['source']} | {c['prompt_count']} | {safe_title} | [{fname}](./{fname}) |"
            )

            c_lines = [
                f"# {c['title']}",
                "",
                f"- **项目**：`{proj_name}`",
                f"- **工具**：`{c['source']}`",
                f"- **工作区**：`{c.get('workspace_path') or '未知'}`",
                f"- **对话 ID**：`{cid}`",
                f"- **时间范围**：{c.get('created_at') or '未知'} ~ {c.get('updated_at') or '未知'}",
                f"- **本人提示词数**：{c['prompt_count']} 条（总计 {c['total_user_chars']:,} 字）",
            ]
            if c.get("dedup_skipped_turns"):
                c_lines.append(
                    f"- **去重说明**：已自动跳过与上游导入重复的 {c['dedup_skipped_turns']} 轮，仅保留本工具新增轮次。"
                )
            c_lines.extend(["", "---", ""])

            for p in prompts_by_conv[cid]:
                badges: list[str] = [f"{p['char_count']} 字"]
                if p.get("has_images"):
                    badges.append(f"附图 x{p['image_count']}")
                if p.get("has_mentioned_files"):
                    badges.append("引用文件")
                if p.get("has_pasted_files"):
                    badges.append("粘贴文件")
                if p.get("time_since_prev_prompt_sec") is not None:
                    sec = p["time_since_prev_prompt_sec"]
                    if sec < 60:
                        badges.append(f"距上轮 {int(sec)}s")
                    elif sec < 3600:
                        badges.append(f"距上轮 {int(sec // 60)}m")
                    else:
                        badges.append(f"距上轮 {sec / 3600:.1f}h")

                badge_str = " · ".join(badges)
                ts_label = f"`{p['timestamp']}`" if p.get("timestamp") else "`无时间戳`"
                c_lines.append(f"## Turn {p['turn_index']}  {ts_label}  ({badge_str})")
                c_lines.append("")
                c_lines.append(p["prompt_text"])
                c_lines.append("")
                c_lines.append("---")
                c_lines.append("")

            fpath.write_text("\n".join(c_lines), encoding="utf-8", newline="\n")

        (pdir / "_project_summary.md").write_text(
            "\n".join(proj_summary_lines) + "\n", encoding="utf-8", newline="\n"
        )
        project_index_rows.append(
            (
                proj_name,
                len(proj_convs),
                src_counts["antigravity"],
                src_counts["codex"],
                src_counts["opencode"],
                src_counts["cline"],
                tot_p,
                f"./by_project/{proj_slug}/_project_summary.md",
            )
        )

    now_str = dt.datetime.now(tz=LOCAL_TZ).strftime("%Y-%m-%d %H:%M:%S +08:00")
    conv_by_src = collections.Counter(c["source"] for c in conversations)
    prompt_by_src = collections.Counter(p["source"] for p in prompts_sorted)
    sub_total = (
        stats.get("ag_subagents_skipped", 0)
        + stats.get("codex_subagents_skipped", 0)
        + stats.get("opencode_subagents_skipped", 0)
        + stats.get("cline_subagents_skipped", 0)
    )

    index_lines = [
        "# 个人提示词资料库索引（Prompt Archive）",
        "",
        f"> 最后采集时间：{now_str}  ",
        "> 范围：仅保留本人亲自在 **Antigravity / Codex / OpenCode / Cline** 中输入的主对话提示词（已自动排除全部子 Agent、IDE/系统包装文本，并完成跨工具导入去重）。",
        "",
        "## 总体统计",
        "",
        f"- **覆盖项目数**：{len(project_index_rows)}",
        (
            f"- **去重后主对话总数**：**{len(conversations)}**"
            f"（Antigravity: {conv_by_src['antigravity']} / Codex: {conv_by_src['codex']}"
            f" / OpenCode: {conv_by_src['opencode']} / Cline: {conv_by_src['cline']}）"
        ),
        (
            f"- **去重后本人提示词总数**：**{len(prompts_sorted)}** 条"
            f"（Antigravity: {prompt_by_src['antigravity']} / Codex: {prompt_by_src['codex']}"
            f" / OpenCode: {prompt_by_src['opencode']} / Cline: {prompt_by_src['cline']}）"
        ),
        (
            f"- **已自动过滤子 Agent 会话**：{sub_total} 个"
            f"（Antigravity: {stats.get('ag_subagents_skipped', 0)} / Codex: {stats.get('codex_subagents_skipped', 0)}"
            f" / OpenCode: {stats.get('opencode_subagents_skipped', 0)} / Cline: {stats.get('cline_subagents_skipped', 0)}）"
        ),
        (
            f"- **跨工具去重**：丢弃完全重复对话 {stats.get('dedup_conversations_dropped', 0)} 个、"
            f"裁剪导入后继续对话 {stats.get('dedup_conversations_trimmed', 0)} 个、"
            f"共去重提示词 {stats.get('dedup_prompts_dropped', 0)} 条"
        ),
        "",
        "## 按项目分类",
        "",
        "| 项目 | 对话数 | Antigravity | Codex | OpenCode | Cline | 提示词数 | 详情 |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | :--- |",
    ]
    for pname, n_all, n_ag, n_cx, n_oc, n_cl, n_p, rel in project_index_rows:
        index_lines.append(
            f"| `{pname}` | {n_all} | {n_ag} | {n_cx} | {n_oc} | {n_cl} | **{n_p}** | [查看项目汇总]({rel}) |"
        )

    index_lines.extend(
        [
            "",
            "## 高频迭代对话 Top 15（按本人提示词轮次排序）",
            "",
            "> 多轮次对话通常包含最多的纠偏、需求澄清与迭代过程，是最优先值得复盘的样本。",
            "",
            "| 轮次 | 工具 | 项目 | 日期 | 对话标题 |",
            "| ---: | :--- | :--- | :--- | :--- |",
        ]
    )
    for c in sorted(conversations, key=lambda x: -x["prompt_count"])[:15]:
        pslug = safe_filename(c["project_name"], max_len=64, fallback="project")
        d_pref = date_prefix(c.get("created_at") or "")
        t_slug = safe_filename(c["title"], max_len=36, fallback="session")
        fname = f"{d_pref}_{c['source']}_{t_slug}_{c['conversation_id'][:8]}.md"
        safe_title = c["title"].replace("|", "\\|").replace("\n", " ")
        index_lines.append(
            f"| **{c['prompt_count']}** | {c['source']} | `{c['project_name']}` | {d_pref} | [{safe_title}](./by_project/{pslug}/{fname}) |"
        )

    (out_dir / "INDEX.md").write_text("\n".join(index_lines) + "\n", encoding="utf-8", newline="\n")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Collect & deduplicate user prompts from Antigravity, Codex, OpenCode, and Cline."
    )
    default_out = Path(__file__).resolve().parent.parent / "archive"
    parser.add_argument("--out", type=Path, default=default_out, help="Output archive directory")
    args = parser.parse_args()

    user_home = Path(os.environ.get("USERPROFILE") or os.path.expanduser("~"))

    ag_convs, ag_prompts, ag_stats = collect_antigravity(user_home)
    cx_convs, cx_prompts, cx_stats = collect_codex(user_home)
    oc_convs, oc_prompts, oc_stats = collect_opencode(user_home)
    cl_convs, cl_prompts, cl_stats = collect_cline(user_home)

    all_convs = ag_convs + cx_convs + oc_convs + cl_convs
    all_prompts = ag_prompts + cx_prompts + oc_prompts + cl_prompts

    # Harmonize project names BEFORE deduplication so cross-agent project matching works
    for c in all_convs:
        c["project_name"] = harmonize_project_name(c["project_name"], c.get("workspace_path", ""))
    for p in all_prompts:
        p["project_name"] = harmonize_project_name(p["project_name"], p.get("workspace_path", ""))

    dedup_convs, dedup_prompts, dedup_stats = deduplicate_across_sources(all_convs, all_prompts)
    all_stats = {**ag_stats, **cx_stats, **oc_stats, **cl_stats, **dedup_stats}

    write_archive(args.out, dedup_convs, dedup_prompts, all_stats)

    by_src_c = collections.Counter(c["source"] for c in dedup_convs)
    by_src_p = collections.Counter(p["source"] for p in dedup_prompts)

    print("=== COLLECTION & DEDUP COMPLETE ===")
    print(f"Output dir: {args.out}")
    for k, v in all_stats.items():
        print(f"  {k}: {v}")
    print(f"  final_conversations: {len(dedup_convs)} ({dict(by_src_c)})")
    print(f"  final_prompts: {len(dedup_prompts)} ({dict(by_src_p)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
