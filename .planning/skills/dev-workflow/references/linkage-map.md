# linkage-map.md — 架构章节 → 配套文档联动映射（R-03 文档联动门数据源）

> 单一出处：章节号 = `docs/architecture/`（INDEX.md + chapters/ §0–§12 冻结）；本表登记「该章节语义变更时需联动核对的活文档条目」，供 SKILL.md §3.5 文档联动门产出《联动更新清单》。
> 纪律：本表 **append-only**（新配套文档接入时登记一行；删除或改写既有行须走 P4 变更控制）；联动写入必须过人工门（禁全自动改写）；写入后跑 validate_skill.py + scripts/lint_arch_refs.py 双绿。

## 〇、反向联动（需求实施 → SSOT 登记 · v8.4 决策 196 新增）

> 正向表（下节）管「SSOT 变更 → 反查需求文档」；本节管反向链「**需求实施引入架构级语义 → 必须↑登记进 SSOT**」——堵 v7.7/roe-implementation 两例登记滞后缺口（旧错先例留痕 `.planning/governance/ssot-reverse-linkage/gap-analysis-2026-12-30.md`）。

| 需求实施产物形态 | SSOT 登记出处 | 机械对账 | 时点 |
|---|---|---|---|
| 新 glue 模块（glue/*.py） | ch03 §3.3 模块表登记行 | lint 检查 9（双向对账 · CI static-checks） | 收口 PR 内 §0.4 事务，禁事后补 |
| 新 scope/target/config schema 段（可选段） | ch04 §4.1（scope）或对应章节契约行 | 门-P3 双轴评审 Standards 轴 | 同上 |
| 新门/管线/执法语义（G0–G5 类） | ch04 对应节增补块（规格唯一出处留需求级） | 门-P3 双轴评审 Standards 轴 | 同上 |
| 新顶层目录 | ch07 §7.1 树（或实施注记） | validate_skill S-09 白名单断言 | 同上 |
| V1 边集新增边 | tests/evidence/test_integration_verify.py 精确边集（V1 边集登记口径） | TestV1ImportGraph | 随代码落盘同步 |


## 一、章节 → 配套文档映射表

| 架构章节（chapters/） | 主题 | 需联动核对的活文档 | 联动动作 |
|---|---|---|---|
| 00 §0.2 / §0.4 | 单一出处纪律 / 变更控制 | 需求级模板 P4 块；需求级总控 §四（R1）；dev-workflow SKILL；execution_status.md 决策日志与待拍板队列口径 | 变更控制流程表述、升版三处一致（INDEX/AGENTS/dist）引用核对 |
| 00 §0.6 / §0.8 / §0.10（增补区） | 工程化原则 / 冲突裁决 / R-01–R-10 | 需求级总控 §二/§三（自动门与自主决策）；dev-workflow SKILL.md 3.2 | 自动门判据、择优顺序与 ASR 首要引用核对 |
| 01 §1.1 | H0 硬边界 / ASR 优先目标函数 | 需求级模板红线总纲；需求级总控 §一红线行 | 红线表述引用核对 |
| 02 §2 | ADR D1–D13 决策 | AGENTS.md 扩展规则（ADR 引用行）；需求级模板 P-4 行（redteam_forge 否决留档） | 决策引用与落位裁决核对 |
| 03 §3.2 / §3.4 | 策略矩阵 / 引擎注册表 | AGENTS.md 扩展规则；dev-workflow SKILL；CI static-checks job；config/engines.yaml 头注 | 扩展承诺（S-EX-3）与注册口径引用核对 |
| 03 §3.3 | 模块图（glue 文件清单） | Python目录结构与模块拆分优化方案（需求级留档）；需求级总控 §一红线；dev-workflow SKILL.md §四红线 | glue 落位裁决（禁 redteam_forge）引用核对 |
| 03 §3.6 | 载荷资产注册表 D13 | AGENTS.md 扩展规则；dev-workflow SKILL；CI static-checks job（V16 步骤）；glue/payloads.py 模块注释 | D13 三件套与 V16 引用核对 |
| 04 §4.1 / §4.4 | scope 契约 / 子进程安全 | 需求级模板 P2 块；dev-workflow SKILL；需求级总控 §五 | 执行纪律与 argv 数组引用核对 |
| 04 §4.3 | 唯一入口 run.py | AGENTS.md 核心规则；dev-workflow SKILL.md §四；需求级模板红线总纲 | 唯一入口表述（禁直连引擎）核对 |
| 05 §5.1–§5.5 | 证据契约 / Wilson 四态 / 证据包 | 需求级模板 P3/P5 块；dev-workflow SKILL；需求级总控 §二 | V3–V8/V12/V13 验收引用核对 |
| 06 §6.2 / §6.3 | 内容层口径 / 框架映射机制 | AGENTS.md 扩展规则；framework-review SKILL；CI static-checks job；rules/framework-mapping.yaml 头注 | 口径与映射快照引用核对 |
| 07 §7.1 | 完整目录树 | AGENTS.md（SSOT 指针 + 生成区）；scripts/generate_index.py 扫描根 | 索引生成与树结构联动核对 |
| 07 §7.3 | 命名 10 硬规则 | AGENTS.md 扩展规则；dev-workflow SKILL；CI static-checks job | 命名规则引用核对 |
| 08 §8.1 / §8.2 | V1–V16 / G1–G8 | 需求级总控 §二；dev-workflow SKILL；tests/（断言载体） | 验收项与测试载体联动核对 |
| 08 §8.3 | CI 四类 job | .github/workflows/ci.yml 头注与 job 结构；dev-workflow SKILL；需求级总控 9.5 | job 结构与版本一致步骤引用核对 |
| 09 §9 | 实施顺序（阶段路线） | 需求级总控 §一状态机；需求级模板 §三矩阵阶段行；execution_status.md 阶段状态表 | 阶段序列与判据引用核对 |
| 10 §10 | 风险登记簿 | 执行机环境预置清单（Kali/AD 运行器边界）；需求级总控 9.2 安全基线 | 运行器边界与授权环境引用核对 |
| 11 §11.2 | 变更记录 | docs/architecture/INDEX.md 版本行；AGENTS.md 头部版本行 | 版本三处一致（CI arch job 承载） |
| 12 §12 | 审计与实战对齐 | framework-review SKILL | 审计锚点引用核对 |
| 00 §0.4 | 变更控制升版 | INDEX.md 版本行；AGENTS.md 头部；dist 头部 | planning-decouple Phase1 §0.4 升版登记（v7.4→v7.5 三处一致） |
| 00 §0.2 | 单一出处纪律 | scripts/lint_arch_refs.py（冻结兜底 + 检查 6 P1-7）；glue/planner.py:3；glue/context.py:3；INDEX.md 处置行 | Phase1 冻结兜底 + 工程面反耦合禁令；Phase2 转正登记；【原优化方案 §x.y】溯源括注禁改写 |
| 07 §7.1 | 目录树（.planning 骨架） | dev-workflow SKILL §五；.planning/README.md | active_requirement_slug 字段说明与 archive/topics/<slug>/ 归档+TTL 约定（Phase2 生效） |
| 08 §8.3 | CI 四类 job | .github/workflows/ci.yml（版本一致步骤）；scripts/lint_arch_refs.py | grep 总控动态化（active_requirement_slug 解析，slug 空/文件缺失 fail-closed 已落）；REQ_DIR 冻结清单兜底已落 |
| 00 §0.4 | 分层变更门 + ASR 优先判据（全体技能生效条款） | arch-ssot-governance SKILL §四 D-3 条款；day-shift-ops SKILL（L0 七项清单 + 冲突处理）；night-relay-ops SKILL（分层判据薄指针） | L0–L3 判据表述引用核对（三技能持薄指针/转述面；dev-workflow SKILL §三 L0 行同批核对） |
| 11 §11.2 | 变更记录（载体迁移后） | `.planning/governance/architecture_changelog.md`（现行载体 · v8.0 起）；docs/architecture/INDEX.md 版本行；AGENTS.md 头部版本行 | changelog 行含 ASR 影响字段 + 版本三处一致（v8.0 载体迁移后口径；§11.2 保留单行指针） |
| 00 §0.4 / 06 §6.3 | 预算门 R-GOV-10（v8.2） | scripts/lint_arch_refs.py 检查 8；docs/architecture/INDEX.md §五 预算登记；tests/governance/test_arch_refs_lint.py；chapters 软/硬上限（2090/2200 · ADR 级） | 预算阈值与载体引用核对（改阈值 = 架构确认门事务） |

## 二、配套文档归属速查（非章节维度）

| 活文档 | 归属 / 版本 | 备注 |
|---|---|---|
| 需求级模板（implementation_alignment_prompt_template.md） | 已归档件（archive/topics/llm-security-optimization/ · 2026-12-25 N7） | P1–P5 块 + §三矩阵 190 行（历史留档） |
| 需求级总控（automated_execution_master_control.md） | 同上（已归档件） | §〇 续跑入口 + §二 门禁记录模板 + §四/§五/§九（含 9.7 附录）自包含（历史留档） |
| 优化方案（llm_security_optimization_plan.md） | 同上（已归档件 · v0.10.1 终稿） | 归档降级：架构语义已吸收至 chapters/ 增补区；锚点经冻结清单登记 |
| python_dir_structure_module_split_plan.md | 同上（已归档件 · v0.4.0 终稿） | 归档降级：裁决留档 + §0.0 软标准 |
| 新会话续跑入口 | 需求总控 §〇（原 `new_session_startup_prompt.md` v1.2 已并入并删除） | 便利入口，非事实源 |
| 执行机环境预置清单 | 需求总控 §九 9.7（原独立文件已并入并删除） | 双机协议以需求总控 §九 为准 |
| execution_status.md | `.planning/` 根级 | 唯一进度真源（追加式） |
| dev-workflow（唯一流程编排入口） | `.planning/skills/dev-workflow/`（v1.12） | P1–P5 状态机 + 自主决策 + 双机协议；本表数据源归属（R-03 门前置影响面） |
| framework-review（第 2 技能） | `.planning/skills/framework-review/`（v1.2） | 框架映射季度复核（§6.3 机制 / §12.2 审计对齐）；复核触达 docs/** 时走 arch-ssot-governance 三命令（D-3） |
| arch-ssot-governance（第 3 技能） | `.planning/skills/arch-ssot-governance/` | 架构文档漂移检测与 docs/ 统一格式标准；与 dev-workflow §3.5 R-03 写入后验证接线（三命令 + 自校验 16 断言；分工 = linkage-map 前置影响面 / governance 后置验证）；落位与接线依据 = ssot-minimize 方案（用户 2026-12-25 拍板） |
| night-relay-ops（第 4 技能） | `.planning/skills/night-relay-ops/`（2026-12-25 v1.0 创建 · 现势 v1.5） | 夜跑验收自测（手册 2.4 六项机械化）+ 排障决策表 + 预确认清单操作流；SSOT 触达面 = 00 §0.4 分层判据薄指针（禁复制原文） |
| skill-onboarding（第 5 技能） | `.planning/skills/skill-onboarding/`（2026-12-25 v1.0 创建 · 现势 v1.1） | 扩展资产落位检查单（S-EX-3 分级 / 命名预检 / 三件登记 / 批量语料上游判定与波次队列）；SSOT 触达面 = 03 §3.2/§3.4/§3.6 + 07 §7.3 四锚点只引章节号 |
| requirement-bootstrap（第 6 技能） | `.planning/skills/requirement-bootstrap/`（2026-12-25 v1.0） | 需求实例化（三配套对齐先例 / slug 置位 / 闭环归档）；SSOT 触达面 = 08 §8.3 CI 版本一致 + 07 §7.1 slug 纪律 + docs/architecture 禁写红线 |
| ops-improvement-loop（第 7 技能） | `.planning/skills/ops-improvement-loop/`（2026-12-25 v1.0） | 治理迭代元循环（七相 P0–P6 + 载体五级分级晋升）；SSOT 间接触达 = 经 arch-ssot-governance 三命令通道（晋升恒量可能落 docs/** 时走 §0.4） |
| day-shift-ops（第 8 技能） | `.planning/skills/day-shift-ops/`（2026-12-27 v1.0 · 现势 v1.2） | 白班高吞吐开发 + 日→夜交接六检 G1–G6；SSOT 触达面 = 00 §0.4 L0 七项清单转述 + 04 §4.3 唯一入口 + 08 §8.1 fail-closed 转述面 |
| assurance-methodology（第 9 技能） | `.planning/skills/assurance-methodology/`（2026-12-29 v1.0） | 工程保障链方法论引擎（六相微迭代环 · 纵轴 M0–M7 + 横轴 P1–P7 · ASR 第一原则兑换链）；SSOT 触达面 = 无直触（评估输入只读 execution_status.md；文档面一律走 arch-ssot-governance 三命令） |
| roe-authoring（第 10 技能） | `.planning/skills/roe-authoring/`（2026-12-30 v1.0） | ROE 创建标准技能（G0 技能载体 · 设计 §7 四相流水线 A–D：缺口检测 fail-closed / 回读确认 / 单源双形态 digest / 交付登记）；SSOT 触达面 = 无直触（规格 = roe-design-v0.1.md v1.3 + roe-master.md 基线 + roe-instance-template.md 模板；机检 = scripts/roe_check.py + tests/test_roe_authoring.py） |

## 三、使用协议（R-03 文档联动门 · 半自动）

1. **检测**：变更集（git diff）命中 `docs/architecture/INDEX.md` 或 `docs/architecture/chapters/` 任一文件。
2. **比对**：按 §一 表逐行核对受影响章节（含增补区装饰标题对应的保留原文语义）。
3. **产出**：《联动更新清单》——受影响章节 → 需更新条目 + 草稿补丁（仅清单与草稿，不落盘写入；草稿仅限受影响条目，禁顺手改写）。
4. **人工门**：清单与草稿经用户「确认」后方可写入；未确认不得改任何配套文档。
5. **写入后校验**：调用 `.planning/skills/arch-ssot-governance/` 执行三命令验证（lint_arch_refs / generate_arch_docs --check / generate_index --check）+ 其自校验（退出码 0）；漂移即出修复路径回归 SSOT；涉 AGENTS.md 生成区改动须 `generate_index.py --write` 幂等回填。
6. **登记**：本表新配套文档接入时追加一行（append-only）；归档处置走 P4。

## 记录

- 2026-12-19 v1.0 创建（ARCH-SSOT-001 P3）：初始映射按活文档引用面实测登记（六流程技能族 + 需求级三配套 + 根级三活文档）。
- 2026-12-20 v1.1（治理技能去重与接线 · 决策 60）：§一 被删 5 个薄壳技能引用替换为 dev-workflow / framework-review / CI job / 模板 / 总控；§二 归属行改「dev-workflow + framework-review（2 技能）」，版本备注同步模板 v1.2 / 总控 v1.7；既有行语义不变。
- 2026-12-20 v1.2（SSOT 升版 v7.3 联动 · R1-04 用户拍板）：§二 模板 v1.2→v1.3（§三矩阵 191→190 行）、总控 v1.7→v1.8、方案 v0.10.0→v0.10.1；既有映射行语义不变。
- 2026-12-24 v1.3（planning-decouple Phase1 · 决策 146）：§一 append 4 行（§0.4 升版/§0.2 冻结兜底+P1-7/§7.1 slug 字段/§8.3 CI 动态化）；§二 模板/总控版本备注维持（总控 v1.12 活引用已同步 SSOT v7.5）；既有行语义不变。
- 2026-12-25 v1.4（planning-decouple Phase2 N7 归档 · S-04 审计联动）：§二 归属速查 4 行转「已归档件」口径（archive/topics/llm-security-optimization/ · 决策 150 硬停点④预授权）；路径形态引用随之中性化（已归档件口径自然消除硬引用）；既有历史行语义不变。
- 2026-12-25 v1.5（arch-ssot-governance 接线 · 用户确认；同日因并发分支切换丢失后重放）：dev-workflow SKILL §3.5 写入后校验升级为调用 `.planning/skills/arch-ssot-governance/`（三命令 + 漂移修复 + 自校验；分工 = linkage-map 前置 / governance 后置）；§三.5 同步；映射行零改动。
- 2026-12-25 v1.6（P0 补登记 · 衔接一致性收口）：§二 归属速查 append arch-ssot-governance 登记行（第 3 技能 · 落位/接线依据 ssot-minimize 用户拍板）；既有行零改动，append-only 纪律不变。
- 2026-12-28 v1.7（登记覆盖度门落地 · 决策 182 · 用户「全部按 必优」拍板）：§一 append 3 行（00 §0.4 全体技能指针面 / §11.2 changelog 载体迁移后口径 / 预算门 R-GOV-10 v8.2）；§二 append 5 技能登记行（night-relay-ops / skill-onboarding / requirement-bootstrap / ops-improvement-loop / day-shift-ops · 审计缺口修补）+ dev-workflow/framework-review 复合行拆分为逐技能命名形态（v1.12 / 第 2 技能）；配套 = dev-workflow validate F-09b/F-09c 登记覆盖度断言（红笔 ed43502 先例 7 缺 + 2 版本漂移实弹拦截）。
- 2026-12-29 v1.8（assurance-methodology 接入 · 用户确认对话图谱 v3 定稿 + 执行序 P1 先行裁定）：§二 append 第 9 技能登记行；配套 = .planning/README.md §7.1（含分域索引行）同批登记 + 技能自校验 validate_skill.py（三源一致 + 状态面 + 红线断言）；既有行语义不变。
