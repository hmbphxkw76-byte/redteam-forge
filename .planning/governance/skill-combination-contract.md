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
| P4 验证对齐 | `arch-ssot-governance`（三命令 + R-03 + 四段闭环）+ `night-relay-ops` preflight（G5）+ `framework-review`（映射/季度）+ **交接物验真**（`unified-format` 8.4 节：三判据 + 5 类结论性交接物 + 禁静默自修） | 全量单发 EXIT 0 + CI 四 job / 判定记录 + **回归原始问题**（错误结论在交接面被拦截，非仅组件绿）+ 旧错必失败复跑 + **确证行收口**（`unified-format` 8.5 节：CERT 三态 + 反虚假三禁 + 独立复核；禁裸完成声明） |
| P5 收口 | `dev-workflow` 单写者账本 + `night-relay-ops` 收口纪律 | checks 存在 + main==PR base → rebase merge / 账本追加 |
| P6 沉淀 | `ops-improvement-loop` 五级晋升（**纠错结论按决策表行 + 实测先例回写**）+ `terminal_state_check` + `no-prose` | ≥2 执行体复用必晋升恒量 / 晨报（含 revert 路径） / 复盘结论 100% 有链上落点 / 确证行集合随晨报留存 |

**技能触发词入口**：`必清`（九步清理）+ `白班`/`夜验`/`必核`/`必优`/`必开` 五技能入口（全文见 `docs/agents/prompts/wake-words/`；规范单一出处 = 各 SKILL.md）。

## 三·补 技能选择优先级与外部增强（2026-12-28 用户拍板 · 本地优先默认）

> **用户明文口径（逐字保真）**：「当本地技能不足以实现的时候，外部技能只是用来增强的」。本条约束一切外部技能方法论引用，与第 1 节不变量 2（单一出处）/ 3（机械验证守恒）同源。

- **默认路径（本地优先）**：任何任务的默认路径 = 本契约第 3 节 `.planning/skills/` 本地技能主导（dev-workflow / day-shift-ops / night-relay-ops / arch-ssot-governance / ops-improvement-loop / framework-review / requirement-bootstrap / skill-onboarding），按第 2 节分层门与第 4 节执行序推进；`dev-workflow` 为唯一流程编排入口。
- **外部增强边界**：仅当本地技能不足以覆盖任务所需方法论时，才允许挂载外部技能（`~/.cc-switch/skills/` pstack 7 套、`~/.workbuddy/skills/matt-pocock-skills/` 39 套等）作为增强；产物须标注「本地不足点 + 外部增强用途」，原文优先、一次一份、禁复制进仓库。
- **审计增强豁免**：审计/对抗评审场景本地 `.planning/skills/` 无对应方法论技能，外部技能作为审计增强正常挂载（口径同 `.planning/governance/audit_verification_baseline_2026-12-28.md 第 7 节`）；但仍不得替代本地治理链。
- **不可绕过项**：外部增强不得替代或绕过本契约四不变量（L0 七项 / 单一出处 / 机械验证守恒 / append-only 留痕）、P0–P6 组合与四命令 + validate glob 验证通道；不得新增私有检查脚本。
- **自动编排绑定**：以权威基线 `.planning/governance/audit_verification_baseline_2026-12-28.md` 与闭环方案 `.planning/stages/audit-baseline-optimization-2026-12-28/closed_loop_plan.md` 为实施输入，自动按第 3 节表选技能、按第 2 节定层、按第 4 节过门与收口。

## 四、执行序（任何迭代工单的默认链路）

1. 过反思三问（unified-format §8.1）→ 定层（本契约 §二）→ 选通道；
2. L2/L3 自主执行并留痕；L0/L1 先拍板后动手；
3. 按 P3 技能组合实施（TDD 红→绿；docs/** 触达过 arch-ssot-governance）；
4. P4 全量单发 + 四命令 + validate 全绿 + 交接物验真（8.4 节）+ 确证行收口（8.5 节）→ P5 原子 PR + rebase merge + 账本回写 → P6 沉淀。
5. **端到端效率约束**：治理闭环只作用于技能编排与交接面，`glue/run.py` 执行链 → 证据收集 → `glue/retest.py` 取证复现 → `glue/report_export.py` 报告呈现的调用序与并发度零改动；不新增审批、不重跑波次、不增签名环节，保障 `.agents/skills/` 业务攻击技能与执行引擎的高 ASR 与执行效率。

## 记录

- 2027-01-02 v1.2（纠错回写闭环 · L2 轻量 · 用户拍板四项推荐值）：§三 P4 增交接物验真（8.4 节）与回归原始问题、P6 增纠错结论决策表行回写；§四执行序增端到端效率约束（热路径豁免，保障业务攻击技能与执行引擎高 ASR／执行效率）；ASR 影响: 需评估（间接减少重复波次/无效工单）· 证据完整性: 正向。

- 2026-12-28 v1.1（用户拍板「当本地技能不足以实现的时候，外部技能只是用来增强的」）：增「三·补 技能选择优先级与外部增强」——本地 `.planning/skills/` 优先为默认、外部仅本地不足时增强并须标注用途、审计增强豁免、不得绕过四不变量与 P0–P6、绑定权威基线与闭环方案；AGENTS.md 持最小指针，`scripts/check_wake_words.py` 增机械断言（旧错必失败实证）。
- 2026-12-27 v1.0：docs-slim v8.0 落盘（用户确认修订提示词；第一原则 = 高 ASR 居首写入文首不可移动首节；四载体一致性由 arch-ssot-governance validate A-01/A-02/A-04 机械守护）。
- 2027-01-02 v1.3（确证行与反虚假闭环 · L2 轻量 · 用户拍板三项推荐值）：§三 P4 增确证行收口（8.5 节 CERT 三态 + 反虚假三禁 + 独立复核）、P6 增确证行集合留存；§四执行序第 4 步并接 8.5 节。ASR 影响: 需评估（间接减少表演性合规返工）· 证据完整性: 正向。
- 2027-01-02 v1.4（断言强度自守卫 · L2 轻量 · 用户拍板）：P4「旧错必失败复跑」由流程守卫升级为机械断言 `S-13`——守护 `S-08` 边界（8.1–8.5 节）与 `S-11`／`S-12` 显式 markers 判据强度；权威条款 = `unified-format` 8.5 节；实测先例 = ops 决策表第 13 行。ASR 影响: 需评估 · 证据完整性: 正向。
