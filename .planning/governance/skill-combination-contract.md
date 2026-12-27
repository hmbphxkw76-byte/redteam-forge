# 最佳技能组合契约（skill-combination-contract · redteam-forge）

> **第一原则（不可移动首节 · 高于本文件其余条款）**：一切决策与择优执行以**高攻击成功率（ASR）居首**，对齐最佳实践与体系一致性；治理与流程不得拖慢攻击面扩展、攻击链验证与载荷迭代——治理为 ASR 服务，不是 ASR 的门槛。与 `ch00 §0.4` 分层变更门、`AGENTS.md Decision Autonomy`、`unified-format §七` 同源（四载体一致性由 validate A-01/A-02/A-04 断言守护）。

> 地位：编排层契约（bookkeeping · 2026-12-27 docs-slim v8.0 落盘）。本文件是全部工程/治理迭代的**固定编排入口**；技能只引用不复制，规范单一出处恒为各 `.planning/skills/<name>/SKILL.md`。后续架构变更/新增按 ch00 §0.4 分层门路由，不另建流程。

## 一、契约范围与不变量

- **不变量 1（L0 硬约束七项，任何通道不可权衡）**：签名 scope fail-closed ／ `glue/run.py` 唯一入口 ／ V1 边集 ／ 证据链 append-only + canonical SHA-256 ／ 凭据不入库 ／ H0 硬边界 ／ O-01 载荷保真。
- **不变量 2（单一出处）**：技能规范唯一出处 = SKILL.md；格式标准唯一出处 = unified-format.md；版本唯一出处 = INDEX 版本行；变更记录唯一出处 = `.planning/governance/architecture_changelog.md`。任何载体禁复制规格语义。
- **不变量 3（机械验证守恒）**：四命令（lint_arch_refs / generate_arch_docs --check / generate_index --check / check_wake_words）+ 各技能 validate_skill.py = 全部验证通道（D-3），禁新增私有检查。
- **不变量 4（append-only 留痕）**：execution_log.jsonl 与 changelog 只追加；决策行经 dev-workflow 单写者落盘；可回退 = git revert + 账本追加事件。

## 二、分层变更门（与 ch00 §0.4 同表，变更路由唯一依据）

| 层 | 定义 | 通道 | 人工介入 | 机械判据 |
|---|---|---|---|---|
| L0 硬约束 | 不变量 1 七项 | 触 L0 一律 ch00 §0.4 完整六步 + ADR 级 | **必经，不可权衡** | 变更描述命中 L0 清单关键词（scope/run.py/V1/SHA-256/凭据/H0/O-01）→ validate A-02 拒绝轻量通道 |
| L1 架构语义 | 决策/验收项/schema/攻击面枚举/门阈值 | §0.4 六步完整（影响面 grep → 单点编辑 → INDEX 版本行 → changelog 行 → 三命令 → CI） | 必经 | 三处一致 + changelog ASR 字段在位 |
| L2 已知面扩展 | S-EX-3：已知攻击面新 skill = 1 config + 1 映射；动作注册白名单内；流程技能修订 | **轻量通道：自主执行留痕**，事后晨报审计 | 零 | 命名 10 规则 + 对应 validate + 三命令（触 docs/** 时） |
| L3 零语义 | 格式/排版/锚点不动的文档修复 | 三命令 + 直接 PR | 零 | 三命令 EXIT 0 |

## 三、最佳技能组合（阶段 → 技能 → 机械判据 → 产物）

| 阶段 | 技能组合 | 机械判据 / 产物 |
|---|---|---|
| P0 现势与意图 | `in-your-own-words` 复述 + `ops-improvement-loop` P0 现势 | 净树 + 四命令基线 / 基线与缺口清单 |
| P1 立项与缺口 | `requirement-bootstrap` + `dev-workflow` P1 | 范围书（引用 SSOT 章节号）+《联动更新清单》 |
| P2 拍板 | unified-format §七 架构确认门（L0/L1 项） | 拍板留痕 / 决策行 |
| P3 实施 | `dev-workflow` P2（TDD 红→绿）+ `day-shift-ops`（G1–G6）+ `arch-ssot-governance`（触 docs/** 时）+ `skill-onboarding`（新扩展资产） | 三命令 + validate glob + check_wake_words / 原子 PR |
| P4 验证对齐 | `arch-ssot-governance`（三命令 + R-03 + 四段闭环）+ `night-relay-ops` preflight（G5）+ `framework-review`（映射/季度） | 全量单发 EXIT 0 + CI 四 job / 判定记录 |
| P5 收口 | `dev-workflow` 单写者账本 + `night-relay-ops` 收口纪律 | checks 存在 + main==PR base → rebase merge / 账本追加 |
| P6 沉淀 | `ops-improvement-loop` 五级晋升 + `terminal_state_check` + `no-prose` | ≥2 执行体复用必晋升恒量 / 晨报（含 revert 路径） |

**技能触发词入口**：`必清`（九步清理）+ `白班`/`夜验`/`必核`/`必优`/`必开` 五技能入口（全文见 `docs/agents/prompts/wake-words/`；规范单一出处 = 各 SKILL.md）。

## 四、执行序（任何迭代工单的默认链路）

1. 过反思三问（unified-format §8.1）→ 定层（本契约 §二）→ 选通道；
2. L2/L3 自主执行并留痕；L0/L1 先拍板后动手；
3. 按 P3 技能组合实施（TDD 红→绿；docs/** 触达过 arch-ssot-governance）；
4. P4 全量单发 + 四命令 + validate 全绿 → P5 原子 PR + rebase merge + 账本回写 → P6 沉淀。

## 记录

- 2026-12-27 v1.0：docs-slim v8.0 落盘（用户确认修订提示词；第一原则 = 高 ASR 居首写入文首不可移动首节；四载体一致性由 arch-ssot-governance validate A-01/A-02/A-04 机械守护）。
