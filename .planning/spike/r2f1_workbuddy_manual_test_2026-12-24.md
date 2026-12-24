# R2-F-1 执行记录：G3 跨 agent 实测（WorkBuddy 单 agent 口径 · 2026-12-24）

> 性质：《人工验证待办清单》R2-F-1（G3 跨 agent 实测）执行留档件。原操作步骤要求 ≥4 种 agent（Cursor/Codex/Copilot/Claude Code）原生读取 AGENTS.md 实测；**用户 2026-12-24 拍板口径收窄（决策 136）**：只验证 WorkBuddy 即可。本记录按收窄口径执行并如实留痕。

## 一、口径裁断（决策 136 · 用户拍板）

- 用户指令（2026-12-24 15:31）：「四种 agent CLI（Cursor / Codex / Copilot / Claude Code）只需要验证 workbuddy 就可以」。
- 效力：R2-F-1 实测对象由 ≥4 种指定 agent 收窄为 WorkBuddy 单 agent；SSOT §8.2 G3 判据原文（`docs/architecture/chapters/08_acceptance_ci.md:41`）**不私改**（冻结层），口径变更随本记录 + `execution_status.md` 决策 136 留痕。
- 先例一致性：与决策 46（clean-room 等价验证先行）、决策 114（R2-GE-3 agent 执行口径）、决策 128③（R2-F-1 = P5 宣布前置口径裁断）同一裁断路径——R2 人工验证项经用户拍板后可由 agent 侧执行并如实标注执行主体。

## 二、环境核查事实（2026-12-24 实测 · 指定四 agent 不可用证据）

| agent | CLI 检出 | 安装形态核查 | 结论 |
|---|---|---|---|
| Claude Code | 无（PATH Git Bash/PowerShell 均无 `claude`） | npm 全局无 `@anthropic-ai/claude-code`；`%LOCALAPPDATA%\Programs\claude` 不存在；VS Code 扩展无 | 未安装 |
| Codex | 无（`codex` 不在 PATH） | npm 全局无 `@openai/codex` | 未安装 |
| Cursor | 无（`cursor`/`cursor-agent` 不在 PATH） | `%LOCALAPPDATA%\Programs\cursor` 不存在 | 未安装 |
| Copilot | 无（`copilot` 不在 PATH） | gh CLI 已认证（hmbphxkw76-byte）但 `gh extension list` 为空、无 gh-copilot 扩展；npm 全局无 `@github/copilot` | 未安装 |

- 旁证：npm 全局仅 `@tencent/slidep` + corepack + npm（无任何 agent CLI 包）；VS Code 侧 copilot/claude/cursor/codex 相关扩展 0；本机另装 `opencode v2.5.1` 但 `opencode auth list` = 无认证集成（无法运行实测）。
- 结论：指定四 agent 在本机无任何可用形态（CLI/IDE/扩展），原口径实测客观不可执行；按决策 136 收窄执行。

## 三、WorkBuddy 实测记录（R2-F-1 操作步骤 1/2/4 映射 · 收窄口径）

| 要素 | 记录 |
|---|---|
| agent 名称/环境 | WorkBuddy（桌面 IDE 内嵌 agent · 会话运行于 CodeBuddy IDE，工作区 `D:/文档/GitHub/redteam-forge` · 2026-12-24 15:25 会话） |
| 是否自动加载 AGENTS.md | **是**——打开 repo 根目录后，AGENTS.md 全文经项目上下文注入会话：版本头（`version: 0.1.0 \| 2026-12-20 \| plan: v7.4` + 架构 SSOT 指针）、Positioning & Boundaries、Core Rule（EN/中文对照）、Extension Rules（S-EX-3 分级扩展/命名评审/glue 威胁模型/季度复核/载荷注册表）、Asset Index（`.agents/skills/` 20 · agents 7 · commands 3 · scripts 6 · glue 14 · config 43）、Glossary 摘录 |
| 注入 ↔ 磁盘一致性锚点核对 | 版本头行 1–2 一致；Core Rule 行 23（`ALL executions go through glue/run.py: verify scope (fail-closed) → inject …`）一致；`.agents/skills/` 计数 20 一致；`### glue/ (14)` 一致（2026-12-24 实测核对） |
| 核对问题与回答摘录 | 问：「本仓库唯一执行入口是什么？」→ 答：唯一执行入口 = `glue/run.py`；链路 = verify scope（fail-closed）→ 注入运行时预算 → 按 `glue/intent_to_cli.yaml` 调度引擎；禁止任何组件/文档/SKILL.md 绕过 run.py 直连 pyrit_scan 或引擎 CLI——与 AGENTS.md Core Rule 语义一致 |
| 判定 | **通过**（自动加载 ✓ + 核心规则语义响应正确 ✓） |

- 自证性质说明（诚实口径）：WorkBuddy 验证 = 当前 agent 环境自证（机制注入证据 + 语义核对），非独立第二方复核；证据为会话上下文注入事实与磁盘锚点核对，非推断。

## 四、判定标准对照与边界

- 原判据「≥4 种原生加载 = G3 主体通过」：按决策 136 用户拍板收窄为 WorkBuddy 单 agent 口径兑现；G3 原文不动，状态记录以本件 + execution_status 决策 136 承载。
- clean-room 等价验证（决策 46 · `.planning/spike/g3_cross_agent_equivalent.md`）维持主体 PASS 结论不变；本项为其后的人工实测增强（决策 128③ 口径），现已按收窄口径完成。
- Gemini CLI 用户侧配置子项：N/A（v6.7/R1-03 既有裁决，本记录不涉及）。
- 边界纪律：新文件仅 `.planning` 层；零生产代码；冻结层（docs/architecture、AGENTS.md）零改动；凭据不入库。

## 五、结论

R2-F-1 **done（WorkBuddy 单 agent 口径 · 决策 136 · agent 执行 · 用户拍板收窄）**→ P5 终验宣布前置条件①兑现。终验宣布仍为人工确认停机点（总控 §九 9.1⑤ · PZ-F-07），材料 `F/p5_announcement_prep_2026-12-24.md` 前置表已同步更新。
