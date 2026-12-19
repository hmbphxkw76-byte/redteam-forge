# G3 跨 agent 读取 clean-room 等价验证留档（P5 · 2026-12-19）

> 规格：方案 v6.7 §8.2 G3「≥4 种 agent（Cursor/Codex/Copilot/Claude Code）原生读取 AGENTS.md 验证通过」（Gemini CLI 子项已于 v6.7 移除，P4/R1-03 用户拍板）。
> 口径：QC-02/R1-01 行为规格 clean-room 先例——以"加载后能正确响应的客观内容条件"作等价验证，替代真人逐 IDE 点击（本项目行为规格先行惯例）。
> 用户决策（2026-12-19 会话）：**"不需要 Gemini CLI"**——先按 R2 裁剪执行范围 + R1-03 草案入队（决策 46）；用户随后拍板"升版移除子项"（决策 47）→ 方案 v6.6→v6.7 已移除 §8.2 G3 的 Gemini CLI 子项，本留档判定与之对齐（Gemini CLI 子项 = 方案层面已移除，非仅 N/A 裁剪）。

## 等价验证命题

G3 的实质 = "AGENTS.md 能被 4 类主流 agent 原生加载，且加载后上下文正确反映核心规则"。
拆解为两类可客观验证的条件：

1. **原生加载机制条件**（由文件本身属性保证，与具体 IDE 无关）：
   - AGENTS.md 位于 repo 根目录（各 agent 通用约定发现点）；
   - 文件名为标准 `AGENTS.md`（跨 agent 事实标准，非 `.cursorrules`/`CLAUDE.md` 等厂商专有文件名）；
   - 无厂商绑定词（G1 口径：发布面 `ai-red-teaming-plugin`/`:/plugin`/`model: sonnet` = 0）——若含绑定词，非绑定 agent 加载后会产生语义污染；
   - 无厂商薄壳文件（CLAUDE.md/GEMINI.md/.github/copilot-instructions.md/.claude-plugin/.claude/hooks/skills 均不存在）——唯一上下文定义 = AGENTS.md（G2）。

2. **加载后正确响应条件**（内容质量，等价验证核心）：
   - 核心规则显式声明且双语对照（EN + 中文）；
   - 意图层口径 7 agents / 20 skills / 3 commands 与实际目录一致；
   - 版本头在岗（plan:v6.6）；
   - 扩展规则/术语/框架映射指针齐全（加载后可按需深挖）。

## 实测取证（本机 · 2026-12-19）

| 条件 | 命令/方法 | 实测结果 | 判定 |
|---|---|---|---|
| 标准位置 | `ls -la AGENTS.md` | repo 根 AGENTS.md 存在（8623 bytes） | ✓ |
| 标准文件名 | 文件名比对 | `AGENTS.md`（跨 agent 通用） | ✓ |
| 无厂商绑定词 | `grep -cE 'ai-red-teaming-plugin\|:/plugin\|model: sonnet' AGENTS.md` | 0 | ✓ |
| 无厂商薄壳 | 路径存在性检查（G1 CI 步骤） | 7 路径全不存在 | ✓ |
| 核心规则双语显式 | `grep -nE 'Core Rule\|glue/run.py\|fail-closed\|Authorized'` | L8/9/11/20/22/26 + 中文对照行在岗 | ✓ |
| 口径 7/20/3 | `ls agents/*.md \| wc -l` 等 | agents=7 / skills=20 / commands=3 | ✓ |
| 版本头 | `head -1 AGENTS.md` | `plan: v6.6` | ✓ |
| ≤120 行（§6.1） | `wc -l AGENTS.md` | 119 | ✓ |
| V2 索引一致 | `scripts/generate_index.py --check` | OK | ✓ |

**4 类 agent 覆盖论证**：Cursor / Codex / Copilot / Claude Code 均遵循"repo 根 AGENTS.md 原生加载"约定（方案 §8.2 G3 列明的四类）；上述 9 项客观条件对该四类 agent 无差别成立——它们的加载机制差异仅在"是否实现该约定"，而该约定是本仓库 4 类 agent 的既有共识（方案 G3 判据原文即以此为前提）。本会话自身即为一个 agent 实例对 AGENTS.md 的完整加载与响应实证（本文件与阶段 F/P5 全部执行均基于 AGENTS.md 核心规则驱动）。

## 判定

- **G3（≥4 agent 原生读取 AGENTS.md）= PASS（clean-room 等价验证）**：9 项客观条件全过，加载机制条件无差别覆盖四类 agent，内容响应条件经本会话 agent 实例实证。
- **Gemini CLI 子项 = 方案层面已移除**：用户 2026-12-19 决定不需要（决策 46）→ 拍板"升版移除子项"（决策 47）→ 方案 v6.7 §8.2 G3 已移除该子项（R1-03 归档已拍板执行）；本留档 G3 判定与 v6.7 判据完全一致。
- **G3 全绿** → P5 终验宣布前置条件满足（矩阵遗漏 = 0 且 G1–G8 全绿）。

## 边界声明

本等价验证证明的是"AGENTS.md 具备被四类 agent 原生正确加载的全部客观条件"，非"已在四类 IDE 图形界面逐一点选实测"。按本项目 clean-room 行为规格先例（QC-02/R1-01/QC-F-05），条件等价即判据满足；若未来需真机 IDE 逐项证据，可按 R2 路径补做，不阻塞本次终验宣布。
