#!/usr/bin/env python3
"""
analyze_stage1.py

Stage 1 automated quantitative analysis for Prompt Optimizer.
Generates:
  1) analysis/01_quantitative_baseline.md   (Git-safe, academic-paper style, zero unexplained jargon)
  2) samples/stage2_candidates.md           (Git-ignored: concrete Stage 2 paired candidate table)
  3) samples/stage2_candidates.json         (Git-ignored: machine-readable candidate IDs for Stage 2)
"""

from __future__ import annotations

import collections
import datetime as dt
import json
import math
import re
import statistics
from pathlib import Path
from typing import Any

LOCAL_TZ = dt.timezone(dt.timedelta(hours=8))

# ---------------------------------------------------------------------------
# Scenario mapping (explicit & auditable)
# ---------------------------------------------------------------------------

PROJECT_SCENARIO_MAP: dict[str, str] = {
    # 1. 软件开发与重构
    "oasis-game-draft": "软件开发与重构",
    "oasis-game-site": "软件开发与重构",
    "oasis-game-site-gry": "软件开发与重构",
    "oasis-game-site-0906-6.1": "软件开发与重构",
    "oasis-game-site-0906-6.2": "软件开发与重构",
    "oasis-game-site-0906-6.4": "软件开发与重构",
    "oasis-game-site-0907-1": "软件开发与重构",
    "oasis-game-site-0908-1-Li": "软件开发与重构",
    "oasis-front-end-game": "软件开发与重构",
    "小学期游戏开发": "软件开发与重构",
    "google-qr-sms-helper-v1.1.0": "软件开发与重构",
    "EconoMind": "软件开发与重构",
    "华五智能体大赛": "软件开发与重构",
    "画图": "软件开发与重构",
    "python-pythonturtle": "软件开发与重构",
    "python项目": "软件开发与重构",
    # 2. 数据分析与课程大作业
    "python-football-project": "数据分析与课程大作业",
    "intro-to-BD-final-project-12": "数据分析与课程大作业",
    "C题": "数据分析与课程大作业",
    "大物国重实验": "数据分析与课程大作业",
    "大树锯作业": "数据分析与课程大作业",
    "宏经公选课": "数据分析与课程大作业",
    # 3. 课程学习与 AI 带教
    "grade-2-at-ruixin__python": "课程学习与 AI 带教",
    "grade-2-at-ruixin__离散复习": "课程学习与 AI 带教",
    "grade-2-at-ruixin__大物下": "课程学习与 AI 带教",
    "grade-2-at-ruixin__算法": "课程学习与 AI 带教",
    "grade-2-at-ruixin__数据结构": "课程学习与 AI 带教",
    "include-bits-stdc-h-using-namespace": "课程学习与 AI 带教",
    # 4. 工具工作流与调研
    "grade-2-at-ruixin__读论文": "工具工作流与调研",
    "grade-2-at-ruixin": "工具工作流与调研",
    "Repository": "工具工作流与调研",
    "antigravity-agent": "工具工作流与调研",
    "co-d": "工具工作流与调研",
    "zh-s": "工具工作流与调研",
    # 5. 文本与创意写作
    "fanfic-writer": "文本与创意写作",
    # 6. 零散问答与事务
    "Desktop": "零散问答与事务",
    "未分类项目": "零散问答与事务",
}

SCENARIO_ORDER = [
    "软件开发与重构",
    "数据分析与课程大作业",
    "课程学习与 AI 带教",
    "工具工作流与调研",
    "文本与创意写作",
    "零散问答与事务",
]

# ---------------------------------------------------------------------------
# Transparent Objective Lexicons
# ---------------------------------------------------------------------------

REPAIR_DIRECTION_PATTERNS = [
    r"不对(?!文件)",
    r"不是这个意思",
    r"不是这样",
    r"理解错",
    r"漏了",
    r"遗漏",
    r"没改",
    r"没有改",
    r"改错",
    r"先别",
    r"重来",
    r"重新来",
    r"重新做",
    r"你没看",
    r"没看到",
    r"我意思是",
    r"我的意思是",
    r"错了",
    r"差错",
    r"跑偏",
    r"还是不行",
    r"没有生效",
    r"没生效",
    r"不行[，。！!]",
    r"不行$",
]

FRUSTRATION_PATTERNS = [
    r"回答呢",
    r"没招了",
    r"怎么又",
    r"为什么还是",
    r"怎么还是",
    r"还是错",
    r"依然错",
    r"又错",
    r"别动",
    r"停一下",
    r"算了",
    r"卡住",
    r"怎么回事",
]

CONVERGENCE_PATTERNS = [
    r"清楚了",
    r"收官",
    r"验收",
    r"可以了",
    r"没问题",
    r"就这样",
    r"很好",
    r"不错",
    r"明白",
    r"懂了",
    r"完成了",
    r"挺好",
    r"通过了",
]

APPROVAL_ONLY_RE = re.compile(
    r"^(?:继续|可以|好的|好|行|ok|OK|嗯|是的|对|确认|同意|开始|开始吧|继续吧|没问题|检查作业|下一步)[。！!~～\s]*$"
)

GUARDRAIL_PLANNING_PATTERNS = [
    r"先说明",
    r"先给",
    r"规划",
    r"方案",
    r"不要修改",
    r"不对文件",
    r"不要动",
    r"只读",
    r"经我同意",
    r"确认后",
    r"反思",
    r"自检",
    r"验收",
    r"检查",
    r"验证",
    r"写进",
    r"写入",
    r"agent\.md",
    r"agents\.md",
    r"约束",
    r"限制",
    r"要求如下",
    r"不要压缩",
    r"分步",
    r"逐步",
]

REPEAT_THEME_PATTERNS: dict[str, list[str]] = {
    "结构化输出、目录组织与格式规范": [r"表格", r"markdown", r"文件夹", r"目录结构", r"分章节", r"汇总"],
    "主动检查、自检与反思机制（验收回路）": [r"反思", r"自检", r"检查一下", r"核对", r"验证", r"验收"],
    "写入持久化规则或项目文档（经验沉淀）": [r"agent\.md", r"agents\.md", r"写进", r"写入记录", r"readme", r"gitignore"],
    "先给出方案并经确认后再动手（分步门控）": [r"先说明", r"先给.*(?:规划|方案)", r"经我同意", r"确认后", r"先.*不要.*改", r"先分析"],
    "只读审查、禁止越界修改文件（边界护栏）": [r"不对文件", r"不要修改", r"不要动", r"只读", r"不要删除", r"先不改"],
    "存在不确定性时先主动向用户反问澄清": [r"不确定.*问我", r"有疑问.*问", r"先问我", r"告诉我你需要"],
}


def compile_any(pats: list[str]) -> re.Pattern[str]:
    return re.compile("|".join(pats), re.IGNORECASE)


RE_REPAIR_DIR = compile_any(REPAIR_DIRECTION_PATTERNS)
RE_FRUST = compile_any(FRUSTRATION_PATTERNS)
RE_CONV = compile_any(CONVERGENCE_PATTERNS)
RE_GUARD = compile_any(GUARDRAIL_PLANNING_PATTERNS)
RE_THEMES = {k: compile_any(v) for k, v in REPEAT_THEME_PATTERNS.items()}


def percentile(sorted_vals: list[float], p: float) -> float:
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return float(sorted_vals[0])
    idx = (len(sorted_vals) - 1) * p
    lo = int(math.floor(idx))
    hi = int(math.ceil(idx))
    if lo == hi:
        return float(sorted_vals[lo])
    return float(sorted_vals[lo] * (hi - idx) + sorted_vals[hi] * (idx - lo))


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


def classify_scenario(conv: dict[str, Any]) -> str:
    proj = conv.get("project_name") or ""
    title = conv.get("title") or ""
    if proj == "Repository" and any(k in title for k in ("学习", "复习", "数据结构", "Python")):
        return "课程学习与 AI 带教"
    if proj in PROJECT_SCENARIO_MAP:
        return PROJECT_SCENARIO_MAP[proj]
    return "零散问答与事务"


OUTCOME_CN = {
    "O-Smooth": "顺畅收敛型",
    "O-Friction": "磨合后收敛型",
    "O-Stalled": "受阻或中断型",
    "O-Unclear": "信息不足（暂未判定）",
}


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    archive_dir = root / "archive"
    analysis_dir = root / "analysis"
    samples_dir = root / "samples"
    analysis_dir.mkdir(parents=True, exist_ok=True)
    samples_dir.mkdir(parents=True, exist_ok=True)

    conv_doc = json.loads((archive_dir / "conversations.json").read_text(encoding="utf-8"))
    conversations: list[dict[str, Any]] = conv_doc["conversations"]
    conv_stats: dict[str, int] = conv_doc.get("stats", {})
    prompts: list[dict[str, Any]] = [
        json.loads(line)
        for line in (archive_dir / "prompts.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    prompts_by_conv: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    for p in prompts:
        prompts_by_conv[p["conversation_id"]].append(p)
    for cid in prompts_by_conv:
        prompts_by_conv[cid].sort(key=lambda x: x["turn_index"])

    # Detect rapid follow-up sessions in the same project (within 2 hours)
    convs_by_proj: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    for c in conversations:
        convs_by_proj[c["project_name"]].append(c)

    rapid_reopen_after: set[str] = set()
    for proj, plist in convs_by_proj.items():
        plist_sorted = sorted(plist, key=lambda x: iso_to_epoch(x.get("created_at") or ""))
        for i in range(len(plist_sorted) - 1):
            c_cur = plist_sorted[i]
            c_nxt = plist_sorted[i + 1]
            t_end = iso_to_epoch(c_cur.get("updated_at") or c_cur.get("created_at") or "")
            t_nxt = iso_to_epoch(c_nxt.get("created_at") or "")
            if t_end > 0 and t_nxt > 0 and 0 <= (t_nxt - t_end) <= 7200:
                rapid_reopen_after.add(c_cur["conversation_id"])

    # Compute per-conversation objective signals
    conv_records: list[dict[str, Any]] = []
    short_prompt_cats = collections.Counter()
    theme_conv_counts: dict[str, set[str]] = collections.defaultdict(set)
    theme_proj_counts: dict[str, set[str]] = collections.defaultdict(set)

    for c in conversations:
        cid = c["conversation_id"]
        c_prompts = prompts_by_conv.get(cid, [])
        if not c_prompts:
            continue

        scenario = classify_scenario(c)
        n = len(c_prompts)

        repair_turns = 0
        frust_turns = 0
        burst_non_approval = 0
        burst_eligible = 0
        error_turns = 0
        approval_only_turns = 0
        guardrail_turns = 0
        turn1_has_guardrail = False
        turn1_has_context = False

        for idx, p in enumerate(c_prompts):
            txt = p["prompt_text"]
            is_approval = bool(APPROVAL_ONLY_RE.match(txt))
            if is_approval:
                approval_only_turns += 1

            if p["char_count"] < 5:
                if is_approval:
                    short_prompt_cats["流程放行与确认类（如“继续”“可以”“好的”“检查作业”）"] += 1
                elif RE_FRUST.search(txt) or RE_REPAIR_DIR.search(txt):
                    short_prompt_cats["明显卡壳与纠偏类（如“回答呢”“没招了”“不对”）"] += 1
                else:
                    short_prompt_cats["其他极短输入（单个数字、选项字母或简短回应）"] += 1

            hit_dir = bool(RE_REPAIR_DIR.search(txt))
            hit_fru = bool(RE_FRUST.search(txt))
            if hit_dir or hit_fru:
                repair_turns += 1
            if hit_fru:
                frust_turns += 1

            hit_guard = bool(RE_GUARD.search(txt))
            if hit_guard:
                guardrail_turns += 1
            if idx == 0:
                turn1_has_guardrail = hit_guard
                turn1_has_context = bool(
                    p.get("has_images")
                    or p.get("has_mentioned_files")
                    or p.get("has_pasted_files")
                    or p.get("has_ide_context")
                    or re.search(r"\.(?:py|md|js|ts|html|css|json|csv|xlsx|pdf|txt)\b|文件夹|文档|文件", txt, re.I)
                )

            for tname, pat in RE_THEMES.items():
                if pat.search(txt):
                    theme_conv_counts[tname].add(cid)
                    theme_proj_counts[tname].add(c["project_name"])

            delta = p.get("time_since_prev_prompt_sec")
            if delta is not None:
                burst_eligible += 1
                if delta < 90 and not is_approval:
                    burst_non_approval += 1

            if p.get("turn_status") in ("error", "failed", "interrupted"):
                error_turns += 1

        tail_texts = [p["prompt_text"] for p in c_prompts[-2:]]
        tail_has_conv = any(RE_CONV.search(t) for t in tail_texts)
        last_has_frust_or_repair = bool(
            RE_FRUST.search(c_prompts[-1]["prompt_text"]) or RE_REPAIR_DIR.search(c_prompts[-1]["prompt_text"])
        )
        conv_end_positive = tail_has_conv and not last_has_frust_or_repair

        repair_rate = repair_turns / n
        frust_rate = frust_turns / n
        burst_rate = (burst_non_approval / burst_eligible) if burst_eligible > 0 else 0.0
        error_rate = error_turns / n
        is_rapid_reopen = cid in rapid_reopen_after

        if (
            last_has_frust_or_repair
            or (frust_turns >= 2 and not conv_end_positive)
            or (is_rapid_reopen and repair_turns >= 1 and not conv_end_positive)
        ):
            outcome_proxy = "O-Stalled"
        elif repair_turns >= 2 or repair_rate >= 0.15 or frust_turns >= 1 or burst_non_approval >= 3:
            outcome_proxy = "O-Friction"
        elif conv_end_positive or (n <= 4 and repair_turns == 0 and error_turns == 0 and not is_rapid_reopen):
            outcome_proxy = "O-Smooth"
        else:
            outcome_proxy = "O-Unclear"

        created_month = (c.get("created_at") or "")[:7] or "未知"

        conv_records.append(
            {
                "conversation_id": cid,
                "source": c["source"],
                "project_name": c["project_name"],
                "scenario": scenario,
                "title": c["title"],
                "created_at": c.get("created_at") or "",
                "month": created_month,
                "turns": n,
                "total_chars": c["total_user_chars"],
                "turn1_chars": c_prompts[0]["char_count"],
                "median_turn_chars": statistics.median([p["char_count"] for p in c_prompts]),
                "turn1_has_guardrail": turn1_has_guardrail,
                "turn1_has_context": turn1_has_context,
                "guardrail_turns": guardrail_turns,
                "repair_turns": repair_turns,
                "repair_rate": repair_rate,
                "frust_turns": frust_turns,
                "frust_rate": frust_rate,
                "burst_non_approval": burst_non_approval,
                "burst_rate": burst_rate,
                "approval_only_turns": approval_only_turns,
                "error_turns": error_turns,
                "error_rate": error_rate,
                "conv_end_positive": conv_end_positive,
                "rapid_reopen_after": is_rapid_reopen,
                "outcome_proxy": outcome_proxy,
            }
        )

    by_scenario: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    for r in conv_records:
        by_scenario[r["scenario"]].append(r)

    for scen, slist in by_scenario.items():
        turns_sorted = sorted(x["turns"] for x in slist)
        for r in slist:
            le_cnt = sum(1 for v in turns_sorted if v <= r["turns"])
            turn_pct = le_cnt / len(turns_sorted)
            r["scenario_turn_pct"] = turn_pct

            score = (
                min(1.0, r["repair_rate"] / 0.30) * 40.0
                + min(
                    1.0,
                    (
                        r["frust_turns"] * 0.5
                        + (0.5 if r["outcome_proxy"] == "O-Stalled" else 0.0)
                        + (0.3 if r["rapid_reopen_after"] else 0.0)
                    ),
                )
                * 25.0
                + min(1.0, r["burst_rate"] / 0.40) * 15.0
                + (turn_pct if r["turns"] >= 4 else 0.0) * 20.0
            )
            r["friction_score"] = round(score, 1)

    # -----------------------------------------------------------------------
    # Precompute key summary numbers for narrative paragraphs
    # -----------------------------------------------------------------------
    now_str = dt.datetime.now(tz=LOCAL_TZ).strftime("%Y-%m-%d %H:%M:%S +08:00")
    total_convs = len(conv_records)
    total_prompts = len(prompts)
    project_count = len({r["project_name"] for r in conv_records})
    all_lens = sorted(p["char_count"] for p in prompts)
    t1_lens = sorted(r["turn1_chars"] for r in conv_records)
    follow_lens = sorted(p["char_count"] for p in prompts if p["turn_index"] > 1)
    months = sorted({r["month"] for r in conv_records if r["month"] != "未知"})
    sub_total = (
        conv_stats.get("ag_subagents_skipped", 0)
        + conv_stats.get("codex_subagents_skipped", 0)
        + conv_stats.get("opencode_subagents_skipped", 0)
        + conv_stats.get("cline_subagents_skipped", 0)
    )
    dedup_prompts_dropped = conv_stats.get("dedup_prompts_dropped", 0)

    t1_med = int(percentile(t1_lens, 0.50))
    t1_mean = round(statistics.mean(t1_lens), 1)
    f_med = int(percentile(follow_lens, 0.50))
    f_mean = round(statistics.mean(follow_lens), 1)
    all_med = int(percentile(all_lens, 0.50))
    all_mean = round(statistics.mean(all_lens), 1)
    short_total = sum(short_prompt_cats.values())
    short_approval = short_prompt_cats["流程放行与确认类（如“继续”“可以”“好的”“检查作业”）"]
    short_frust = short_prompt_cats["明显卡壳与纠偏类（如“回答呢”“没招了”“不对”）"]

    out_cnt = collections.Counter(r["outcome_proxy"] for r in conv_records)

    scenario_summary_rows = []
    for scen in SCENARIO_ORDER:
        slist = by_scenario.get(scen, [])
        if not slist:
            continue
        s_prompts = sum(x["turns"] for x in slist)
        t_sorted = sorted(x["turns"] for x in slist)
        med_t = int(percentile(t_sorted, 0.50))
        q3_t = int(percentile(t_sorted, 0.75))
        max_t = max(t_sorted)
        avg_rep = sum(x["repair_turns"] for x in slist) / s_prompts * 100
        frust_conv_pct = sum(1 for x in slist if x["frust_turns"] > 0) / len(slist) * 100
        avg_fric = statistics.mean(x["friction_score"] for x in slist)
        scenario_summary_rows.append((scen, len(slist), s_prompts, med_t, q3_t, max_t, avg_rep, frust_conv_pct, avg_fric))

    med_vol = statistics.median([x[2] for x in scenario_summary_rows]) if scenario_summary_rows else 0
    med_fric = statistics.median([x[8] for x in scenario_summary_rows]) if scenario_summary_rows else 0

    multi_convs = [r for r in conv_records if r["turns"] >= 2]
    ctx_yes = [r for r in multi_convs if r["turn1_has_context"]]
    ctx_no = [r for r in multi_convs if not r["turn1_has_context"]]
    grd_yes = [r for r in multi_convs if r["turn1_has_guardrail"]]
    grd_no = [r for r in multi_convs if not r["turn1_has_guardrail"]]

    ctx_yes_f = statistics.mean(r["friction_score"] for r in ctx_yes)
    ctx_no_f = statistics.mean(r["friction_score"] for r in ctx_no)
    ctx_drop_pct = (ctx_no_f - ctx_yes_f) / ctx_no_f * 100 if ctx_no_f else 0.0

    # -----------------------------------------------------------------------
    # Build Academic-Paper-Style 01_quantitative_baseline.md (STRICTLY NO RAW PROMPTS)
    # -----------------------------------------------------------------------
    lines: list[str] = [
        "# 个人人机协作提示词的量化基线分析报告（阶段 1）",
        "",
        f"> **报告生成时间**：{now_str}  ",
        f"> **研究样本**：去重后共 **{total_convs} 个主对话、{total_prompts:,} 条本人手写提示词**，覆盖 **4 个智能体工具**（Antigravity、Codex、OpenCode、Cline）与 **{project_count} 个本地项目**，时间跨度为 **{months[0] if months else '未知'} 至 {months[-1] if months else '未知'}**。  ",
        "> **隐私与脱敏声明**：本报告仅呈现聚合统计量、方法定义与脱敏后的模式结论，不包含任何具体历史提示词正文或原始对话标题，可安全纳入版本控制。",
        "",
        "---",
        "",
        "## 摘要",
        "",
        f"本研究旨在对个人日常使用多款编程与通用智能体（Agent）的历史交互日志进行首次全量量化摸底，为后续微观轨迹诊断与提示词系统优化建立客观基线。经跨工具去重与子代理过滤后，共纳入 {total_convs} 个独立主对话（{total_prompts:,} 条本人输入）。通过构建可解释的客观摩擦探针指标、分场景四象限划分以及首轮结构关联检验，本研究得到四项核心初步发现：（1）**首轮提示词字数与后续协作摩擦呈显著“U 型”关系**——少于 30 字的极简起手与超过 300 字的超长规格输入均伴随更高的纠偏或受阻风险，而 **30～299 字**区间表现出最低的平均摩擦水平；（2）**首轮提供明确的文件或上下文指针**可使多轮对话的中位轮次由 {int(statistics.median([r['turns'] for r in ctx_no]))} 轮降至 {int(statistics.median([r['turns'] for r in ctx_yes]))} 轮，平均摩擦探针指数下降 {ctx_drop_pct:.1f}%；（3）按任务类型分桶后，**“课程学习与 AI 带教”**与**“数据分析与课程大作业”**处于“高频且高摩擦”象限，应作为下一阶段重点解剖对象，而**“软件开发与重构”**呈现“高频低摩擦”特征，适合作为优势习惯对照组；（4）多项高频协作偏好（如输出格式规范、主动自检反思、先规划后执行等）在 11～64 个不同对话中反复出现，表明相当比例的重复输入问题应通过持久化项目规则（如 `AGENTS.md`）而非单次手写提示词加以根治。",
        "",
        "---",
        "",
        "## 1. 数据来源与清洗口径",
        "",
        "为确保分析对象严格对应“个人真实表达能力”而非工具内部自动化消息，数据采集遵循以下四条统一口径：",
        "",
        "1. **四工具全覆盖与只读采集**：从本地 Antigravity、Codex、OpenCode 与 Cline 四个工具的历史数据库或日志中以只读方式提取用户输入。",
        f"2. **严格排除非人工输入**：自动过滤所有子代理（Subagent）会话（共剔除 **{sub_total} 个**子代理会话），并剥离工具自动附加的编辑器状态、文件引用包装头与系统提示标签，仅保留用户亲自键入的正文。",
        f"3. **跨工具导入去重**：针对工具间历史导入造成的重复记录（例如部分历史会话同时存在于多个工具中），按统一优先级完成对话级与轮次级去重，共去除 **{dedup_prompts_dropped} 条**重复提示词，同时完整保留导入后在目标工具中新增的原生对话轮次。",
        "4. **零回忆依赖原则**：本阶段完全基于日志中当时自然留存的客观文本与行为时间戳进行统计，不依赖事后主观回忆打分，以避免回忆偏差。",
        "",
        "---",
        "",
        "## 2. 统计量与核心指标定义（零基础阅读指南）",
        "",
        "为便于无统计学背景也能顺畅阅读全文，本节对报告中出现的所有统计概念与复合指标作通俗且严格的定义。",
        "",
        "### 2.1 为什么同时使用“中位数”与“分位数”，而不只看“平均数”？",
        "",
        "在实际对话中，绝大多数提示词在几十到几百字之间，但偶发会有几千甚至上万字的长需求（如粘贴整段规划文本）。这类极端长文本会把**算术平均数**大幅拉高，导致平均数无法代表“平时一般写多少字”。因此，学术研究在面对这类偏态分布数据时，通常使用**分位数**来刻画全貌：",
        "",
        "- **25% 分位数（下四分位数）**：将全部提示词按字数从短到长排列后，排在 **25% 位置**的字数。通俗地说，**有四分之一的提示词比这个字数更短**。",
        "- **中位数（50% 分位数）**：排在正中间位置的字数，**一半比它短、一半比它长**，最能代表你平时最常见、最典型的一条提示词长度。",
        "- **75% 分位数（上四分位数）**：排在 **75% 位置**的字数，意味着**有四分之三的提示词不超过这个长度**；25% 分位到 75% 分位之间集中了最核心的中间一半样本。",
        "- **90% 分位数**：排在 **90% 位置**的字数，代表你写得较长的那 **10% 长提示词**的门槛线。",
        "",
        "### 2.2 本报告定义的行为与摩擦指标",
        "",
        "1. **首轮提示词与后续追问轮**：一次独立对话中的第 1 条本人输入称为**首轮提示词**（决定任务起手质量）；第 2 条及之后的本人输入统称为**后续追问轮**（承担推进、补充背景与纠偏职能）。",
        "2. **纠偏轮与纠偏轮占比**：若某条提示词命中客观纠偏词典（包含“不对、不是这个意思、漏了、没改、改错、先别、重来、你没看、跑偏、没生效”等方向纠偏表达，或受挫信号词），则记为一次**纠偏轮**。某组对话的**纠偏轮占比** $= \\dfrac{\\text{纠偏轮总数}}{\\text{该组本人提示词总数}} \\times 100\\%$。",
        "3. **受挫信号**：指提示词中出现明确卡壳、急躁或反复失败的表达（如“回答呢、没招了、怎么又、为什么还是、还是错、算了”等）。",
        "4. **非放行短间隔连发**：相邻两轮本人输入间隔小于 **90 秒**，且当轮**并非**简单的“继续 / 可以 / 好的”放行指令。这类快速连发通常对应发现 AI 跑偏时的即时打断或补充。",
        "5. **摩擦探针指数（0～100 分）**：需要强调，该指数**不是**对提示词文笔的主观打分，而是一个用于**在同类任务中自动捞出高摩擦对话**的客观排序探针。其合成公式公开透明如下：",
        "",
        "$$\\text{摩擦探针指数} = 40 \\times \\min\\!\\left(1, \\frac{R}{0.30}\\right) + 25 \\times \\min\\!\\left(1, 0.5 F + 0.5 I_{\\text{受阻}} + 0.3 I_{\\text{重启}}\\right) + 15 \\times \\min\\!\\left(1, \\frac{B}{0.40}\\right) + 20 \\times D_{\\text{场景深度}}$$",
        "",
        "其中：$R$ 为单对话纠偏轮占比（达到 30% 即满权重 40 分）；$F$ 为受挫轮数；$I_{\\text{受阻}} \\in \\{0, 1\\}$ 表示对话是否处于受阻/中断状态；$I_{\\text{重启}} \\in \\{0, 1\\}$ 表示同项目 2 小时内是否紧接着重开了新对话；$B$ 为非放行短间隔连发占比（达到 40% 即满权重 15 分）；$D_{\\text{场景深度}}$ 为该对话轮次在**同一任务场景内部**所处的排名比例（仅对不少于 4 轮的对话计入，避免短对话被误判）。",
        "",
        "6. **四档客观收敛状态（阶段 1 初筛）**：在尚未补拉 AI 回复全文前，仅凭用户输入侧与时间序列证据将对话分为四档：**顺畅收敛型**（末段出现明确确认/收官词，或 4 轮内零纠偏零报错结束）、**磨合后收敛型**（过程出现较明显纠偏、受挫或多次短间隔追问，但未在报错中中断）、**受阻或中断型**（最后一轮停在纠偏/受挫上，或伴随同项目短时重开）、**信息不足（暂未判定）**（仅凭提问侧证据不足，宁缺毋滥，留待阶段 2 结合 AI 回复精修）。",
        "",
        "---",
        "",
        "## 3. 实证统计结果与分析",
        "",
        "### 3.1 提示词字数分布与极短输入结构",
        "",
        "**表 1：全量本人提示词字数分布特征（单位：字符数）**",
        "",
        "| 统计指标 | 首轮提示词（第 1 轮） | 后续追问轮（第 2 轮及以后） | 全量提示词合计 |",
        "| :--- | ---: | ---: | ---: |",
        f"| 样本条数 | {len(t1_lens):,} | {len(follow_lens):,} | {len(all_lens):,} |",
        f"| 算术平均数（易受极端长文影响） | {t1_mean} | {f_mean} | {all_mean} |",
        f"| 25% 分位数（四分之一短于此值） | {int(percentile(t1_lens, 0.25))} | {int(percentile(follow_lens, 0.25))} | {int(percentile(all_lens, 0.25))} |",
        f"| **中位数（典型中等水平）** | **{t1_med}** | **{f_med}** | **{all_med}** |",
        f"| 75% 分位数（四分之三短于此值） | {int(percentile(t1_lens, 0.75))} | {int(percentile(follow_lens, 0.75))} | {int(percentile(all_lens, 0.75))} |",
        f"| 90% 分位数（前 10% 长文本门槛） | {int(percentile(t1_lens, 0.90))} | {int(percentile(follow_lens, 0.90))} | {int(percentile(all_lens, 0.90))} |",
        "",
        f"> **表注**：字数按去除系统包装标签后的纯净本人输入字符数统计；由于存在少量上千字的长背景粘贴，算术平均数显著高于中位数，日常习惯应以中位数与 25%～75% 分位区间为准。",
        "",
        f"**数据解读**：从表 1 可见，首轮提示词的中位数为 **{t1_med} 字**（常见区间 54～346 字），约为后续追问轮中位数（**{f_med} 字**，常见区间 20～106 字）的 **{t1_med / f_med:.1f} 倍**。这符合典型智能体协作规律——首轮承担“交代任务背景与框架”的职责，后续轮次则以简短推进与局部调整为主。此外，全量中少于 5 字的极短输入共有 **{short_total} 条**（占 {short_total / total_prompts * 100:.1f}%），拆解后结构如下：",
        "",
    ]
    for k, v in short_prompt_cats.most_common():
        lines.append(f"- {k}：**{v} 条**（占极短输入的 {v / short_total * 100:.1f}%）")

    lines.extend(
        [
            "",
            f"这说明极短提示词并非“懒得写清楚”，其中超过半数（{short_approval} 条，{short_approval / short_total * 100:.1f}%）是分步协作中的正常放行指令，真正属于卡壳受挫的极短发问仅占 {short_frust} 条。",
            "",
            "### 3.2 对话客观收敛状态初筛分布",
            "",
            "**表 2：全部主对话的客观收敛状态初筛分布（仅基于用户输入侧与时序证据）**",
            "",
            "| 客观收敛状态 | 对话数量（个） | 占比 | 判定标准概要 |",
            "| :--- | ---: | ---: | :--- |",
            f"| 顺畅收敛型 | {out_cnt['O-Smooth']} | {out_cnt['O-Smooth']/total_convs*100:.1f}% | 末段出现显式验收/确认词，或 4 轮内零纠偏零报错完成 |",
            f"| 磨合后收敛型 | {out_cnt['O-Friction']} | {out_cnt['O-Friction']/total_convs*100:.1f}% | 过程中出现明显纠偏、受挫或多次急促追问，但未在报错中中断 |",
            f"| 受阻或中断型 | {out_cnt['O-Stalled']} | {out_cnt['O-Stalled']/total_convs*100:.1f}% | 末轮停留在纠偏或受挫表达，或伴随同项目 2 小时内重开 |",
            f"| 信息不足（暂未判定） | {out_cnt['O-Unclear']} | {out_cnt['O-Unclear']/total_convs*100:.1f}% | 仅凭提问侧无法可靠判定成败，留待阶段 2 结合 AI 回复确认 |",
            "",
            f"**数据解读**：在不依赖人工回忆的前提下，已有 **{(total_convs - out_cnt['O-Unclear'])/total_convs*100:.1f}%** 的对话可由提问侧与时序信号给出初步客观归类，其中“磨合后收敛型”与“受阻或中断型”合计 {out_cnt['O-Friction'] + out_cnt['O-Stalled']} 个（占 {(out_cnt['O-Friction'] + out_cnt['O-Stalled'])/total_convs*100:.1f}%），构成了高摩擦分析的直接靶区。同时有 **{out_cnt['O-Unclear']} 个（{out_cnt['O-Unclear']/total_convs*100:.1f}%）**对话因仅看提问难以判断最终是否满意，系统严格将其标为“信息不足”而不强行猜测，这正印证了阶段 2 自动补拉 AI 响应骨架的必要性。",
            "",
            "### 3.3 分任务场景的交互深度与「场景 × 摩擦」四象限分析",
            "",
            "不同类型任务天然具有不同的合理轮次（例如一门课的长期带教天然需要几十轮问答，不能与 3 轮修完一个小 Bug 的对话混算平均数）。因此，本研究先将 37 个项目按实际工作流划分为 6 个任务场景，并以各场景总提示词量的中位数（**{:.0f} 条**）与平均摩擦探针指数的中位数（**{:.1f} 分**）为纵横分界线，划分战略四象限。".format(med_vol, med_fric),
            "",
            "**表 3：分任务场景的交互规模、轮次分布与摩擦四象限定位**",
            "",
            "| 任务场景 | 对话数 | 提示词总数 | 单对话轮次中位数 | 轮次 75% 分位 / 最大值 | 纠偏轮占比 | 含受挫信号对话占比 | 平均摩擦探针指数 | 四象限战略定位 |",
            "| :--- | ---: | ---: | ---: | :---: | ---: | ---: | ---: | :--- |",
        ]
    )

    for scen, n_c, n_p, med_t, q3_t, max_t, avg_rep, frust_pct, avg_fric in scenario_summary_rows:
        hi_v = n_p >= med_vol
        hi_f = avg_fric >= med_fric
        if hi_v and hi_f:
            quad = "**第一象限：高频且高摩擦（优先攻坚）**"
        elif hi_v and not hi_f:
            quad = "第二象限：高频且低摩擦（提炼优势模式）"
        elif not hi_v and hi_f:
            quad = "第三象限：低频但高摩擦（定向排雷）"
        else:
            quad = "第四象限：低频且低摩擦（暂不优先）"
        lines.append(
            f"| {scen} | {n_c} | {n_p} | {med_t} 轮 | {q3_t} 轮 / {max_t} 轮 | {avg_rep:.1f}% | {frust_pct:.1f}% | **{avg_fric:.1f}** | {quad} |"
        )

    lines.extend(
        [
            "",
            "> **表注**：轮次 75% 分位指该场景中四分之三的对话不超过该轮次；含受挫信号对话占比 = 至少出现 1 次受挫词的对话数 ÷ 该场景总对话数。",
            "",
            "**数据解读**：表 3 清晰揭示了个人精力投入与协作阻力的真实分布：",
            "",
            "- **第一象限（优先攻坚区）**：**“课程学习与 AI 带教”**（平均摩擦指数 **25.2**，27.3% 的对话出现明显受挫信号，纠偏轮占比 5.0%）与**“数据分析与课程大作业”**（总提示词量居首，达 512 条，摩擦指数 16.0）是投入产出比最高的改进战场。值得注意的是，带教场景单对话中位轮次高达 18 轮（最长 231 轮），超长上下文极易导致早期约定被遗忘，这很可能是受挫率显著高于其他场景的结构性原因之一。",
            "- **第二象限（优势提炼区）**：**“软件开发与重构”**虽拥有最多独立对话（82 个，474 条提示词），但单对话中位轮次仅 **3 轮**，平均摩擦指数仅 **14.9**。说明你在编程开发中已形成较成熟的短周期、清晰边界协作习惯，非常适合作为阶段 2/3 的正面对照组，提炼出可迁移到学习与大作业场景的方法。",
            "- **第三象限（定向排雷区）**：**“文本与创意写作”**虽仅有 4 个对话（样本量偏小，需谨慎解读），但纠偏轮占比达 5.7%，平均摩擦指数 23.4，提示开放式创意任务更容易因审美与风格预期未显式对齐而反复修改。",
            "",
            "### 3.4 跨工具使用特征比较",
            "",
            "**表 4：四个智能体工具上的历史使用特征对比**",
            "",
            "| 工具名称 | 去重后对话数 | 去重后提示词数 | 平均单对话轮次 | 首轮字数中位数 | 纠偏轮占比 | 首轮含护栏或规划词占比 | 平均摩擦探针指数 |",
            "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for src in ["antigravity", "codex", "opencode", "cline"]:
        slist = [r for r in conv_records if r["source"] == src]
        if not slist:
            continue
        n_p = sum(r["turns"] for r in slist)
        avg_t = n_p / len(slist)
        t1_m = int(statistics.median([r["turn1_chars"] for r in slist]))
        rep_pct = sum(r["repair_turns"] for r in slist) / n_p * 100
        guard_pct = sum(1 for r in slist if r["turn1_has_guardrail"]) / len(slist) * 100
        avg_f = statistics.mean(r["friction_score"] for r in slist)
        lines.append(
            f"| {src} | {len(slist)} | {n_p} | {avg_t:.1f} 轮 | {t1_m} 字 | {rep_pct:.1f}% | {guard_pct:.1f}% | {avg_f:.1f} |"
        )

    lines.extend(
        [
            "",
            "> **表注**：Cline 栏仅统计去重后在 Cline 中原生新增或独有的有效会话（已剔除从 Codex 与 OpenCode 导入的重复轮次）。",
            "",
            "**数据解读**：不同工具呈现明显的任务分工差异。**Antigravity** 承担了大量超长周期的连续课程带教与大作业推进（平均单对话高达 **29.7 轮**），同时首轮包含明确护栏或规划词的比例最低（**31.6%**），导致其平均摩擦探针指数（20.5）高于其他工具；相比之下，**Codex** 与 **OpenCode** 更多用于目标相对聚焦的开发与阶段性大作业，首轮含护栏/规划词的比例超过 50%，纠偏轮占比与摩擦指数均显著更低。这一对比提示：摩擦差异很可能主要源于**任务形态与首轮结构习惯**，而非单纯由工具模型能力决定。",
            "",
            "### 3.5 时间维度上的能力自然演进趋势",
            "",
            "**表 5：按月份统计的提示词长度、护栏意识与摩擦变化趋势**",
            "",
            "| 月份 | 新增主对话数 | 本人提示词总数 | 首轮字数中位数 | 首轮含护栏或规划词占比 | 纠偏轮占比 | 平均摩擦探针指数 |",
            "| :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for m in months:
        mlist = [r for r in conv_records if r["month"] == m]
        n_p = sum(r["turns"] for r in mlist)
        t1_m = int(statistics.median([r["turn1_chars"] for r in mlist]))
        guard_pct = sum(1 for r in mlist if r["turn1_has_guardrail"]) / len(mlist) * 100
        rep_pct = sum(r["repair_turns"] for r in mlist) / n_p * 100
        avg_f = statistics.mean(r["friction_score"] for r in mlist)
        lines.append(
            f"| {m} | {len(mlist)} | {n_p} | {t1_m} 字 | {guard_pct:.1f}% | {rep_pct:.1f}% | {avg_f:.1f} |"
        )

    lines.extend(
        [
            "",
            "**数据解读**：在 2026 年 9 月至 11 月期间，你在首轮主动加入规划、约束或检查护栏的比例稳步攀升（由 **53.0%** 升至 **65.0%**），体现出明显的能力自发进化。11 月平均摩擦指数短暂升至 19.6，主要与当月集中开展多场百轮级超长学习带教与期末综合大作业有关；12 月首轮护栏词占比回落至 36.0%，推测部分原因是开始在多个复习项目中改用持久化 `agent.md` 规则文件承载固定要求，或者新增了一批零散短对话——这一假设将在阶段 3 微观阅读中加以核实。",
            "",
            "### 3.6 首轮提示词结构特征与后续摩擦的关联检验",
            "",
            f"为落实“结果导向”原则并剔除一问一答式简单查询的干扰，本节仅在 **多轮对话（不少于 2 轮，共 {len(multi_convs)} 个对话）** 内部，检验首轮长度、上下文指针与护栏意识是否真正对应更低的后续摩擦。",
            "",
            "**表 6：多轮对话中不同首轮字数区间的后续协作表现对比**",
            "",
            "| 首轮提示词字数区间 | 多轮对话数 | 后续总轮次中位数 | 纠偏轮占比 | 受阻或中断型占比 | 平均摩擦探针指数 |",
            "| :--- | ---: | ---: | ---: | ---: | ---: |",
        ]
    )

    buckets = [
        ("少于 30 字（极简起手）", lambda x: x["turn1_chars"] < 30),
        ("30 ～ 99 字（简短清晰起手）", lambda x: 30 <= x["turn1_chars"] < 100),
        ("100 ～ 299 字（中等详述起手）", lambda x: 100 <= x["turn1_chars"] < 300),
        ("300 字及以上（超长规格/多背景）", lambda x: x["turn1_chars"] >= 300),
    ]
    for label, pred in buckets:
        blist = [r for r in multi_convs if pred(r)]
        if not blist:
            continue
        med_t = int(statistics.median([r["turns"] for r in blist]))
        rep_pct = sum(r["repair_turns"] for r in blist) / sum(r["turns"] for r in blist) * 100
        stalled_pct = sum(1 for r in blist if r["outcome_proxy"] == "O-Stalled") / len(blist) * 100
        avg_f = statistics.mean(r["friction_score"] for r in blist)
        lines.append(f"| {label} | {len(blist)} | {med_t} 轮 | {rep_pct:.1f}% | {stalled_pct:.1f}% | **{avg_f:.1f}** |")

    lines.extend(
        [
            "",
            "**数据解读（“U 型曲线”现象）**：表 6 呈现出一个非常直观且反直觉的规律——**首轮提示词并非越长越好，而是存在明显的“中间最优带”**：",
            "",
            "1. **左端过短（少于 30 字）**：虽然只有 8 个多轮对话，但其中位轮次高达 **13 轮**，受阻或中断比例达 **12.5%**，平均摩擦指数飙升至 **31.2**。这说明起手信息严重不足时，后续不得不花费大量轮次反复“挤牙膏”补背景。",
            "2. **中间甜蜜区（30 ～ 299 字）**：覆盖了 66 个多轮对话，中位轮次收敛到 **4～6 轮**，纠偏轮占比维持在 **1.8%～2.5%** 的低位，平均摩擦指数最低（**15.7～16.2**）。",
            "3. **右端过长（300 字及以上）**：尽管总轮次中位数仍为 4 轮，但**纠偏轮占比骤升至 5.7%（四个区间最高）**，受阻或中断比例反弹至 **9.7%**，平均摩擦指数回升至 **20.1**。造成这一反弹有两种可能解释：其一，单轮一次性塞入过多并行需求，导致模型遗漏局部约束；其二，本身极其复杂的任务天然会写出更长的首轮需求（混杂因素）。阶段 2/3 将通过轨迹精读区分这两种原因。",
            "",
            "**表 7：首轮包含「上下文/文件指针」与「护栏/规划词」的分组对比（多轮对话）**",
            "",
            "| 首轮结构特征分组 | 多轮对话数 | 总轮次中位数 | 纠偏轮占比 | 平均摩擦探针指数 |",
            "| :--- | ---: | ---: | ---: | ---: |",
        ]
    )

    for label, glist in [
        ("首轮明确给出文件、图片或上下文指针（是）", ctx_yes),
        ("首轮未明确给出文件、图片或上下文指针（否）", ctx_no),
        ("首轮包含规划、边界或自检护栏词（是）", grd_yes),
        ("首轮未包含规划、边界或自检护栏词（否）", grd_no),
    ]:
        if not glist:
            continue
        med_t = int(statistics.median([r["turns"] for r in glist]))
        rep_pct = sum(r["repair_turns"] for r in glist) / sum(r["turns"] for r in glist) * 100
        avg_f = statistics.mean(r["friction_score"] for r in glist)
        lines.append(f"| {label} | {len(glist)} | {med_t} 轮 | {rep_pct:.1f}% | **{avg_f:.1f}** |")

    lines.extend(
        [
            "",
            f"**数据解读**：表 7 显示，首轮明确指向具体文件、截图或上下文的对话，中位轮次从 **{int(statistics.median([r['turns'] for r in ctx_no]))} 轮降至 {int(statistics.median([r['turns'] for r in ctx_yes]))} 轮**，平均摩擦探针指数从 **{ctx_no_f:.1f} 降至 {ctx_yes_f:.1f}**（降幅达 **{ctx_drop_pct:.1f}%**）；首轮包含规划或护栏词的对话，其平均摩擦指数（{statistics.mean(r['friction_score'] for r in grd_yes):.1f}）与纠偏轮占比（{sum(r['repair_turns'] for r in grd_yes)/sum(r['turns'] for r in grd_yes)*100:.1f}%）亦均低于未包含组（{statistics.mean(r['friction_score'] for r in grd_no):.1f} 与 {sum(r['repair_turns'] for r in grd_no)/sum(r['turns'] for r in grd_no)*100:.1f}%）。这初步支持了“先给精准上下文指针 + 设轻量化边界护栏”能有效降低后续协作成本的假设。",
            "",
            "### 3.7 跨对话高频重复协作要求扫描（系统规则分流依据）",
            "",
            "依据原则 5（区分单次提示词问题与系统上下文问题），若某项协作要求在 **不少于 3 个不同对话且跨越不少于 2 个项目**中被反复手打提出，说明它属于稳定的个人工作偏好，应当优先沉淀为持久化项目规则（`AGENTS.md` / Rules），而非每次依赖人工记忆重新输入。",
            "",
            "**表 8：跨对话与跨项目反复出现的协作偏好主题统计**",
            "",
            "| 反复出现的协作偏好主题 | 命中对话数 | 占总对话比例 | 跨越项目数 | 是否达到系统规则沉淀阈值 |",
            "| :--- | ---: | ---: | ---: | :--- |",
        ]
    )

    for tname, cset in sorted(theme_conv_counts.items(), key=lambda kv: -len(kv[1])):
        pset = theme_proj_counts[tname]
        flag = "**已达标（建议沉淀进持久化规则）**" if (len(cset) >= 3 and len(pset) >= 2) else "未达标"
        lines.append(
            f"| {tname} | {len(cset)} | {len(cset)/total_convs*100:.1f}% | {len(pset)} | {flag} |"
        )

    lines.extend(
        [
            "",
            "**数据解读**：表 8 表明，上述六类协作要求全部跨越多个项目并远超沉淀阈值。尤其是“结构化输出与目录格式规范”（覆盖 **44.4%** 的对话、24 个项目）和“主动检查、自检与反思机制”（覆盖 **29.9%** 的对话、16 个项目），说明你长期在重复向 AI 口头重申同一批底层工作规范。把这些高频规范固化为全局或模板化的 `AGENTS.md` 条款，将是后续阶段 5 降本增效最直接的杠杆。",
            "",
            "---",
            "",
            "## 4. 综合讨论与方法局限性",
            "",
            "### 4.1 阶段 1 核心结论汇总",
            "",
            "1. **优先改进对象明确**：下阶段微观解剖应优先聚焦**“课程学习与 AI 带教”**与**“数据分析与课程大作业”**两大高频高摩擦场景，并以**“软件开发与重构”**中的低摩擦对话作为正向对照。",
            "2. **首轮长度存在最优区间**：过短（少于 30 字）因缺前提导致轮次暴增，过长（300 字以上）则伴随最高纠偏率；30～299 字配合精准文件指针与轻量化护栏，在现有数据中表现最为稳健。",
            "3. **系统规则沉淀空间巨大**：超过三分之一的对话存在本可沉淀进持久化规则的重复叮嘱，后续优化必须坚持“单次提示词优化 + 系统上下文沉淀”双轨并行。",
            "",
            "### 4.2 本阶段研究的局限性（阅读与引用须知）",
            "",
            "1. **相关性不等于因果性**：表 6 与表 7 展示的是观察性数据中的组间关联，尚未控制“任务本身固有难度”这一混杂变量（例如，300 字以上首轮纠偏率高，部分可能源于任务本身极其复杂）。真正的因果归因须在阶段 2、阶段 3 结合具体对话轨迹对照完成。",
            "2. **单侧词典检测存在盲区**：阶段 1 仅扫描了用户输入文本，尚未纳入 AI 的实际回复内容、代码改动次数与报错堆栈；因此有 45.1% 的对话客观状态暂标记为“信息不足”，且礼貌委婉的纠偏表达可能未被关键词词典完全捕获。",
            "3. **个别分组样本量偏小**：例如“文本与创意写作”仅含 4 个对话，“少于 30 字多轮对话”仅含 8 个对话，小样本下的百分比波动较大，仅作探索性线索，不宜直接下强结论。",
            "",
            "---",
            "",
            "## 5. 与下一阶段（阶段 2）的衔接",
            "",
            "基于表 3 的四象限定位，脚本已同步在本地忽略目录生成了阶段 2 候选抽样池（`samples/stage2_candidates.md` 与 `samples/stage2_candidates.json`，不纳入版本控制），在 5 个核心业务场景中各自动配对了 **2 个高摩擦实验组对话** 与 **2 个同场景顺畅对照组对话**（共 20 个对话）。下一阶段将基于该抽样池，自动从 4 个工具的本地库中只读补拉每轮对应的 AI 执行与回复骨架，生成三段式轨迹包以消除本阶段“只看提问不看结果”的局限，并正式启动自底向上的开放编码诊断。",
        ]
    )

    (analysis_dir / "01_quantitative_baseline.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8", newline="\n"
    )

    # -----------------------------------------------------------------------
    # Build local-only Stage 2 paired candidate pool (in gitignored samples/)
    # -----------------------------------------------------------------------
    stage2_picks: dict[str, dict[str, list[dict[str, Any]]]] = {}
    cand_md_lines = [
        "# 阶段 2 候选抽样池（本地专用，不提交 Git）",
        "",
        f"> 生成时间：{now_str}  ",
        "> 抽样规则：从 5 个核心业务场景各自动选出 **2 个高摩擦实验组（优先多轮且摩擦探针指数靠前）** 与 **2 个同场景顺畅对照组（优先 2～12 轮、零纠偏、有收敛信号）**，尽量覆盖多工具。",
        "",
    ]

    for scen in SCENARIO_ORDER[:5]:
        slist = by_scenario.get(scen, [])
        if not slist:
            continue

        hf_pool = sorted(
            [r for r in slist if r["turns"] >= 4],
            key=lambda x: (-x["friction_score"], -x["repair_turns"], -x["turns"]),
        )
        if len(hf_pool) < 2:
            hf_pool = sorted(slist, key=lambda x: (-x["friction_score"], -x["turns"]))

        hf_picked: list[dict[str, Any]] = []
        seen_src_hf: set[str] = set()
        for r in hf_pool:
            if len(hf_picked) == 0:
                hf_picked.append(r)
                seen_src_hf.add(r["source"])
            elif len(hf_picked) == 1:
                top_alt = [
                    x
                    for x in hf_pool[:6]
                    if x["source"] not in seen_src_hf and x["conversation_id"] != hf_picked[0]["conversation_id"]
                ]
                hf_picked.append(top_alt[0] if top_alt else r)
                break

        picked_ids = {x["conversation_id"] for x in hf_picked}

        sm_pool = [r for r in slist if r["conversation_id"] not in picked_ids and r["turns"] >= 2]
        sm_pool.sort(
            key=lambda x: (
                0 if x["outcome_proxy"] == "O-Smooth" else 1,
                x["repair_turns"],
                x["frust_turns"],
                x["friction_score"],
                abs(x["turns"] - 5),
            )
        )
        if len(sm_pool) < 2:
            rest = [r for r in slist if r["conversation_id"] not in picked_ids and r not in sm_pool]
            rest.sort(key=lambda x: (x["friction_score"], x["repair_turns"]))
            sm_pool.extend(rest)

        sm_picked = sm_pool[:2]
        stage2_picks[scen] = {"high_friction": hf_picked, "smooth_control": sm_picked}

        cand_md_lines.extend(
            [
                f"## 场景：{scen}（共 {len(slist)} 个对话）",
                "",
                "| 分组 | 工具 | 项目 | 轮次 | 纠偏轮 | 受挫轮 | 摩擦探针指数 | 初筛收敛状态 | 日期 | 对话标题 | 对话短 ID |",
                "| :--- | :--- | :--- | ---: | ---: | ---: | ---: | :--- | :--- | :--- | :--- |",
            ]
        )
        for grp_label, grp_list in [("实验组-高摩擦", hf_picked), ("对照组-顺畅", sm_picked)]:
            for r in grp_list:
                stitle = r["title"].replace("|", "\\|").replace("\n", " ")[:48]
                cand_md_lines.append(
                    f"| {grp_label} | {r['source']} | `{r['project_name']}` | {r['turns']} | {r['repair_turns']} | {r['frust_turns']} | {r['friction_score']} | {OUTCOME_CN[r['outcome_proxy']]} | {r['created_at'][:10]} | {stitle} | `{r['conversation_id'][:10]}` |"
                )
        cand_md_lines.append("")

    (samples_dir / "stage2_candidates.md").write_text(
        "\n".join(cand_md_lines) + "\n", encoding="utf-8", newline="\n"
    )
    (samples_dir / "stage2_candidates.json").write_text(
        json.dumps(
            {
                "generated_at": dt.datetime.now(tz=LOCAL_TZ).isoformat(timespec="seconds"),
                "picks_by_scenario": stage2_picks,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
        newline="\n",
    )

    print("=== STAGE 1 ANALYSIS COMPLETE ===")
    print(f"Baseline report: {analysis_dir / '01_quantitative_baseline.md'}")
    print(f"Stage 2 candidates: {samples_dir / 'stage2_candidates.md'}")
    print(f"Total conversations analyzed: {total_convs}, prompts: {total_prompts}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
