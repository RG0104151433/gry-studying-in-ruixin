# Prompt Optimizer（个人提示词归档与迭代优化系统）

本目录用于收集、整理并系统性复盘本人在 **Antigravity / Codex / OpenCode / Cline** 四个 Agent 工具中亲自输入的提示词，支持持续的量化分析与提示词能力迭代。

## 目录结构

```text
prompt-optimizer/
├── README.md                    # 本说明文档
├── ANALYSIS_PLAN.md             # 基于五条原则的六阶段完整分析与迭代方案
├── scripts/
│   └── collect_prompts.py       # 四工具只读采集 + 自动去重脚本（Python 3.14 标准库，零依赖）
├── analysis/                    # 【可提交 Git】脱敏后的量化基线、模式总结、优化模板与迭代日志
├── samples/                     # 【已忽略】阶段 2 导出的抽样三段式轨迹包（含原始对话片段，仅本地使用）
└── archive/                     # 【已忽略】全量归档资料（重复运行脚本可安全增量刷新）
    ├── INDEX.md                 # 总览索引（按项目/工具统计 + Top 15 高频迭代对话）
    ├── prompts.jsonl            # 标准化结构化数据（每行一条本人提示词 + 轻量行为指标）
    ├── conversations.json       # 对话级元数据汇总
    └── by_project/              # 按项目 → 对话分类的纯 Markdown 阅读版
        └── <项目名>/
            ├── _project_summary.md
            └── <日期>_<工具>_<标题>_<短ID>.md
```

## 采集与去重规则

- **严格只读**：所有 SQLite 数据库均以只读模式 (`mode=ro`) 打开，绝不修改任何工具的原始数据。
- **仅保留本人手写提示词（自动过滤全部子 Agent 与系统包装文本）**：
  - **Antigravity**：过滤 `nesting_depth > 0` 或有 `parent_conversation_id` 的子 Agent；提取 `USER_INPUT (USER_EXPLICIT)` 中 `<USER_REQUEST>` 正文；自动回查 `transcript_full.jsonl` 还原被截断的长提示词。
  - **Codex**：过滤 `guardian` 与 `thread_spawn` 子 Agent；合并当前列表线程与历史库保留线程；剥离 `# Context from my IDE setup:` / `# Files mentioned by the user:` 包装头，仅保留 `## My request:` 之后的本人正文。
  - **OpenCode**：读取 `opencode.db` 的 `session_v2` 与 `session_message (type='user')`，过滤 `parent_id` 非空的子 Agent，自动避开合成工具回传文本。
  - **Cline**：读取 `~/.cline/data/db/sessions.db` 与对应 `.messages.json`，过滤子 Agent、纯 `tool_result` 以及 `<recommended_plugins>` / `<environment_context>` / `<external_codex_apps_*>` 等系统注入块；提取原生 `<user_input mode="...">` 与有效用户输入正文。
- **跨工具智能去重**：
  - 优先级顺序：`antigravity` > `codex` > `opencode` > `cline`。
  - 对于 Cline 从 Codex / OpenCode 导入的历史会话：若全部轮次均已存在于上游工具，则整会话去重；若导入后在 Cline 中继续产生了新的本人输入轮次，则仅裁剪上游已有的重复轮次，完整保留 Cline 新增轮次；若上游原会话已删除，则自动保留以防历史丢失。

## 如何刷新资料库

随时在 PowerShell 中运行以下命令即可重新采集 4 个工具的最新对话并去重刷新 `archive/`：

```powershell
& "C:\Users\EasonG\AppData\Local\Python\bin\python.exe" "c:\Users\EasonG\Desktop\Repository\grade-2-at-ruixin\prompt-optimizer\scripts\collect_prompts.py"
```

## 隐私与 Git 提交边界

根目录 `.gitignore` 已明确配置忽略所有原始与抽样提示词文件（`prompt-optimizer/archive/`、`prompt-optimizer/raw/`、`prompt-optimizer/samples/`、`prompt-optimizer/**/*.jsonl`）：

- **不会提交**：具体历史提示词原文、含原始对话标题/片段的索引与抽样轨迹包。
- **会提交**：采集与分析脚本（`scripts/`）、分析方法论（`ANALYSIS_PLAN.md`）、脱敏后的分析结论与可复用提示词优化模板（`analysis/`）。
