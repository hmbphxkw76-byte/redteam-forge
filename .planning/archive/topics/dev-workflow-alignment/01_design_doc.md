# dev-workflow 技能最佳实践对齐 · 设计文档

> 版本：v1.0｜日期：2026-12-19｜对象：`.planning/skills/dev-workflow/`（SKILL.md + execution_policy.yaml）
> 地位：bookkeeping 层对齐设计，不是事实源。项目规格仍只引用方案章节号；流程引用模板 P1–P5 与总控章节。

## 一、对齐目标

将 `dev-workflow` 技能对齐到两套基线，并形成"设计 → 实施 → 验证"可追溯闭环：

1. **项目实战标准**：方案 §0.2 单一出处纪律、§7.1 目录契约、§7.3 命名 10 硬规则、§4.3 唯一执行入口、总控 §一–§九（状态机/自动门/自主决策/升级人工/双机与并行/PR 流程）、模板 P1–P5 与 §四 技能链。
2. **技能开发最佳实践**：TRAE skill-creator 结构规范（frontmatter `name`/`description`，描述含"做什么 + 何时用"且 ≤200 字符）、writing-for-agents（上下文指针、渐进披露、信息层级、步骤完成判据、单一出处、消除 no-op 与重复）、可验证与 fail-closed。

## 二、现状盘点

### 2.1 能力边界（对齐前 v1.1）

| 能力 | 实现位置 | 边界 |
|---|---|---|
| 流程入口与定位 | SKILL.md 头部 + §一/§二 | 非自动发现路径，依赖 `.planning/new_session_startup_prompt.md` 指针 |
| 执行循环 | SKILL.md §3.1（7 步，含完成判据） | 只覆盖主流程，规则细节外挂 §3.2–§3.4 |
| R-01 自主决策闭环 | SKILL.md §3.2 + `rule_r01_autonomous_decision` | 参数与规则文本存在；无完成判据与可执行验证 |
| R-02 多 Agent 动态并发 | SKILL.md §3.3 + `rule_r02_parallel_agents` | 同上；阈值同时硬编码在 SKILL.md 与 YAML，存在漂移风险 |
| 执行日志 | SKILL.md §3.4 + `defaults.log_path` | 字段/事件在 SKILL.md 与 YAML 各写一份，未单一出处 |
| 红线/产出落点/技能链/记录 | SKILL.md §四/§五/§六/记录 | 已具备，但落点表未覆盖 references/scripts/对齐交付物 |

### 2.2 规范基线核对结果（差异摘要）

| 基线 | 要求 | 现状 | 差异 |
|---|---|---|---|
| 单一出处（方案 §0.2） | 每个定义/参数唯一权威处 | 阈值数值同时出现在 SKILL.md 与 `execution_policy.yaml`；日志字段双写 | 存在漂移风险 |
| 渐进披露（writing-for-agents） | 主文件保步骤，按需参考外置到 references | 无 references，SKILL.md 承担参数表与字段表 | 信息层级混杂 |
| 完成判据 | 每个步骤/规则有可判定完成条件 | 7 步有；R-01/R-02/日志无 | 规则完成态模糊 |
| 技能结构（skill-creator） | frontmatter `name`+`description`（做什么+何时用，≤200 字符） | name/description 有，无 version；调用方式未写明 | 元数据与入口说明不全 |
| 命名 10 硬规则（方案 §7.3） | 目录名 = frontmatter name = 引用名；YAML snake_case；schema_version 递增迁移 | 命名一致、键 snake_case；日志字段扩展未升版 | 结构变更需升 schema_version |
| 目录契约（方案 §7.1） | 新文件可在树内定位；bookkeeping 入 `.planning/` | 技能与产出均在 `.planning/`；对齐交付物无归档位 | 需补落点表 |
| 红线（方案 §4.3、§8.1 V14） | 不出现绕过 run.py 的引擎 CLI 调用 | SKILL.md 无引擎调用命令 | 需固化自动断言 |
| 可验证性（fail-closed） | 规则与回退可被断言/模拟 | 无验证脚本与用例 | 验证缺失 |
| 总控口径一致 | R-01/R-02 与总控 §三/§四/§九、方案 §9 对齐 | 已引用，但引用未自动校验 | 需引用存在性断言 |

## 三、对齐项清单与优先级

> 优先级：P0 = 必须关闭（不关闭不得宣布对齐完成）；P1 = 应当关闭；P2 = 增强项。验收指标逐项对应验证用例（见 `03_verification_report.md`）。

| ID | 优先级 | 对齐项 | 现状 → 目标 | 验收指标 | 验证用例 |
|---|---|---|---|---|---|
| A-01 | P0 | 阈值参数单一出处 | SKILL.md 硬编码数值 → 只引参数名，数值唯一出处 = `execution_policy.yaml` | SKILL.md 无硬编码阈值；YAML 含全部参数 | S-01 |
| A-02 | P0 | 日志字段/事件单一出处 | SKILL.md 与 YAML 双写 → YAML `defaults.log_format`/`log_fields` + 各规则 `logging.events` 唯一定义，schema_version 1→2 | 字段集/事件集一致且仅一处定义 | F-05 / S-03 |
| A-03 | P1 | 渐进披露 | 无 references → 新增 `references/policy-schema.md`、`references/execution-log-schema.md`，SKILL.md 保留步骤与指针 | SKILL.md ≤120 行；无孤儿 reference | S-08 |
| A-04 | P1 | 规则完成判据 | R-01/R-02/日志无 → 各补"完成判据"且可检查 | 3 处完成判据存在且可断言 | F-03/F-04/F-05 |
| A-05 | P1 | 调用入口说明 | 未写明 → SKILL.md 写明指针入口与显式口令，与 `new_session_startup_prompt.md` 一致 | 两处入口一致 | F-01/S-06 |
| A-06 | P0 | 自动验证脚本 | 无 → 新增 `scripts/validate_skill.py`（结构/规范/参数约束/场景模拟） | 脚本退出码 0，全部用例 PASS | F-01~F-08 / S-01~S-08 / C-01~C-10 |
| A-07 | P1 | 元数据规范 | 缺 version、description 未列全触发分支 → 补 `version`、完善 description 触发分支、name=目录名 | frontmatter 三字段合规，description ≤200 字符 | F-01 |
| A-08 | P0 | 项目红线合规 | 无自动断言 → 脚本断言不绕 run.py、不在 `.agents/skills/`、V2 索引不变、G1 无新增 | 断言全过 + `generate_index.py --check` 绿 | S-02/S-04/S-07 |
| A-09 | P0 | 口径引用可定位 | 章节引用未校验 → 断言引用章节标题在方案/总控/模板中存在 | 引用存在性断言全过 | S-05 |
| A-10 | P0 | 回退行为可验证 | 回退仅文字描述 → 场景模拟覆盖配置非法/负载超限/不可测/冲突/R-01 边界 | 场景用例 ≥10 条全过 | C-01~C-10 |
| A-11 | P2 | 交付物落点与索引 | 无归档位 → `.planning/04-topics/dev-workflow-alignment/` 四件套；SKILL.md 落点表补 references/scripts/交付物 | 四件套齐全互链；落点表含新行 | S-06 |
| A-12 | P0 | 原有核心功能保留 | 重构风险 → 7 步循环、门判据、红线、落点表、技能链、记录全部保留 | 保留项 6/6 断言通过 | F-02/F-06/F-07/F-08 |

## 四、适配范围

**In scope**
- `.planning/skills/dev-workflow/SKILL.md`
- `.planning/skills/dev-workflow/execution_policy.yaml`（schema_version 1→2，仅新增日志字段/事件键，不改 R-01/R-02 既有语义）
- 新增 `.planning/skills/dev-workflow/references/policy-schema.md`
- 新增 `.planning/skills/dev-workflow/references/execution-log-schema.md`
- 新增 `.planning/skills/dev-workflow/scripts/validate_skill.py`
- 新增 `.planning/04-topics/dev-workflow-alignment/` 四件套

**Out of scope（明确不动）**
- `.agents/skills/` 20 个攻击技能及其索引（方案 §6.2 口径）
- `AGENTS.md` 生成区、`glue/`、`config/`、`rules/`、`tests/`、`.github/workflows/ci.yml`
- `.planning/` 根级现有 12 个文件及 `阶段A–E-工单/`、`spike/`（ci.yml 硬编码路径与 36 处引用）
- 方案/模板/总控正文（发现方案缺口才走 P4，本次无方案级变更）

## 五、实施步骤（每项可追溯）

| 步骤 | 动作 | 产出 | 对应对齐项 |
|---|---|---|---|
| 1 | 更新 `execution_policy.yaml`：schema_version 2，新增 `defaults.log_format`/`log_fields`；R-01 logging 增 `escalation` 事件 | 参数唯一出处 | A-02 |
| 2 | 新增 `references/policy-schema.md`（参数全表 + 调优指南） | 外置参考 | A-03 |
| 3 | 新增 `references/execution-log-schema.md`（字段/事件/样例/追加式写者约定） | 外置参考 | A-03 |
| 4 | 重构 `SKILL.md`：去硬编码数值、补完成判据、调用方式、参考与脚本节、落点表新行、v1.2 记录 | SKILL.md v1.2 | A-01/A-03/A-04/A-05/A-07/A-11/A-12 |
| 5 | 新增 `scripts/validate_skill.py` 并实跑 | 自动验证证据 | A-06/A-08/A-09/A-10 |
| 6 | 撰写实施记录与验证报告、闭环交付物 | 交付物四件套 | A-11 |

## 六、风险与回滚

| 风险 | 缓解 | 回滚 |
|---|---|---|
| 参数外置后执行者漏看 YAML | SKILL.md 顶部与 3.2/3.3/3.4 均放指针；references 被验证脚本强制引用 | 恢复 v1.1 SKILL.md + schema_version 1 |
| schema_version 升版影响既有消费方 | 仅新增键、不改既有键语义；文件头注记迁移说明；验证脚本断言旧键齐全 | 删除新增键并回落 schema_version 1 |
| 验证脚本依赖 PyYAML | 统一用 `.venvs/pyrit` 解释器（ADR-004 唯一环境），脚本头部写明 | 脚本仅 bookkeeping 使用，不影响 CI |
| 改动误触发布面 | 全部改动限定在 `.planning/`；V2 check + 路径断言 | git 回退单文件 |

## 七、验证方案（多维度）

- **功能完整性 F-01~F-08**：结构、7 步循环、R-01/R-02/日志规则要素、权威路径、技能链、记录。
- **规范符合性 S-01~S-08**：单一出处、命名/落点、YAML schema 与约束、红线、章节引用、目录存在、V2 索引、渐进披露。
- **场景适配性 C-01~C-10**：串行/并发触发、复杂度定容、负载超限排队、负载不可测默认、配置非法回退、R-01 自动放行/升级/冲突冻结。

核心验收指标（全部满足才可宣布对齐完成）：
1. 对齐项关闭率 = 12/12 = 100%；
2. 验证用例通过率 = 26/26 = 100%（F8 + S8 + C10）；
3. 原有核心功能保留项 = 6/6；
4. `generate_index.py --check` 绿、`.agents/skills/` 仍为 20 个；
5. 可追溯三元组（对齐项 ↔ 改动位置 ↔ 验证用例）覆盖率 = 100%。

## 八、增量变更记录

| 日期 | 版本 | 变更 | 验证用例 |
|---|---|---|---|
| 2026-12-19 | v1.3 | §五 增补多需求子目录命名与归属规则：一仓库一套顶层目录；多需求共用顶层并按 `<需求 slug>` 建子目录（01-specs-orchestration / 02-state / 04-topics / 99-归档）；阶段类固定 `03-stages/<阶段>-<名称>/` 不按需求另建；slug 命名规范；归属去重（跨需求共享放顶层公共目录、独立项目各自仓库）；状态/日志全局共写并用 `stage`/`ticket`/`trigger` 过滤。验证脚本新增 S-09 | S-09 |
