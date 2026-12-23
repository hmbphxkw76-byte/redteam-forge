# 实施对齐与验证提示词模板（llm-security-optimization · 配套优化方案 v0.10.1）

> 版本：v1.3｜日期：2026-12-20｜配套权威：《llm_security_optimization_plan.md》v0.10.1（下称"优化方案"，路径 `.planning/requirements/llm-security-optimization/llm_security_optimization_plan.md`）；上游基线：`docs/architecture/INDEX.md`（SSOT v7.3，下称"SSOT"——INDEX.md + chapters/ 为架构唯一事实源，§ 号与 v6.8 冻结一致；ARCH-SSOT-001 P3 迁移，v7.2 组件覆盖对齐 + v7.3 行数口径注记）
> **地位声明**：本模板是优化方案的实施配套工具，不是第二事实源。一切规格只引用优化方案章节号；矩阵中的"摘要"仅为定位提示，冲突时以优化方案原文为准。涉及执行层架构（glue 文件清单、目录树、命名、V1 边集、schema_version）时以 SSOT 为最终权威（优化方案 §3.7/§13）。
> **使用总则**：五个提示词块均可整块拷贝到新会话直接使用，仅需填入 ⟨…⟩ 填空字段；技能调用遵循 matt-pocock-skills 路由表（§四 映射表）；流程编排经 `.planning/skills/dev-workflow` 驱动；发现方案问题一律走 P4（优化方案 §13 + SSOT §0.4 + §3.7 联动协议），任何位置不允许就地私改方案。
> **红线总纲（全程有效）**：H0 硬边界（优化方案 §1.1）；唯一执行入口 `glue/run.py`、禁直连引擎（SSOT §4.3）；**一律不准落 redteam_forge，新增编排模块全部落 `glue/`（0.9.0 用户拍板，优化方案 §3.7/§13 第 10 项）**；高攻击成功率（ASR）为首要择优原则（§0.8/§1.1）；命名 10 硬规则（SSOT §7.3）；单一出处纪律（SSOT §0.2）；YAML snake_case + schema_version 递增迁移（R9）；不建方案外文件（新文件必须落优化方案 §3.3 模块图 + SSOT §7.1 树，阶段 A P4 升版后）。

## 一、使用说明（何时用哪块）

| 块 | 时机（对应优化方案 §9 / 总控 §一 状态机） | 产出 |
|---|---|---|
| P1 阶段启动（正向对齐） | 每阶段开工前（A 治理升版与契约 / B 静态底座 / C 静态增强与评测 / D 门控自主支线 / E 融合与实战终验 / F 治理收尾） | 本阶段条目清单 + 工单集 |
| P2 阶段实施（规格驱动） | 阶段内逐工单 | 实现 + tests/ 验收测试 + 覆盖矩阵回写 |
| P3 阶段验收（反向对齐） | 阶段收尾 | 阶段覆盖率 100% 结论 + 双轴评审记录 |
| P4 方案偏差处理（变更控制） | 任意时刻发现方案错误/缺口/冲突 | 优化方案 0.10.x 升版 + SSOT §0.4 变更 + 三配套联动（§3.7 协议） |
| P5 全覆盖终验（全量审计） | 阶段 F 的 P3 通过后执行一次 | 《方案-实施覆盖矩阵》全量闭环 + 复盘 |

执行顺序：P1 → P2 → P3 循环推进；P4 随时可插入（插入并升版后回到 P1 重新对齐受影响工单）；P5 只执行一次。
门的自动放行判据见《automated_execution_master_control.md》§二（门-P1/门-T/门-P3/门-P5），人工确认点已最小化为总控停机点（R1/R2/R3 + P5 终验宣布）。

## 二、提示词块（整块拷贝使用）

### P1 阶段启动（正向对齐）

```text
【llm-security-optimization 实施对齐 · P1 阶段启动】
角色：本阶段实施负责人。
输入（唯一权威，只引用章节号）：
- 优化方案：.planning/requirements/llm-security-optimization/llm_security_optimization_plan.md（v0.10.1）
- SSOT（执行层架构与治理权威）：docs/architecture/INDEX.md（v7.4；§ 号与 v6.8 冻结一致，ARCH-SSOT-001 P3 迁移 + v7.2 组件覆盖对齐 + v7.3 行数口径注记）
- 本模板（覆盖矩阵与技能映射所在）：.planning/requirements/llm-security-optimization/implementation_alignment_prompt_template.md
- 总控（状态机与自动门）：.planning/requirements/llm-security-optimization/automated_execution_master_control.md
填空：
- 阶段名：⟨A 治理升版与契约 / B 静态底座 / C 静态增强与评测 / D 门控自主支线 / E 融合与实战终验 / F 治理收尾⟩（总控 §一 / 优化方案 §9.2）
- 前置阶段完成态：⟨引用上一阶段 P3 覆盖矩阵结论；阶段 A 填"无（0.9.0 架构裁决已拍板）"⟩

执行步骤：
1. 通读优化方案，按 §9.1 工作包总表 + §9.2 依赖顺序 + §9.3 阶段验证门提取本阶段范围，产出《本阶段必须落实的方案条目清单》——每条 = 章节号 + 一行摘要 + 关联编号（H/AG/Gate/WP/X/O/R/S/UC/FV/M/T/C/P，见本模板 §三 分区）；对照矩阵对应分区核对，遗漏 = 0。
2. 需求拷问——调用技能 grill-with-docs（WorkBuddy：Skill(matt-pocock-skills) → 路由定位 → 读 references/grill-with-docs.md → 严格执行原文；意图：拷问式访谈打磨计划）：
   a. 对清单逐条提问，消灭歧义；产出《澄清问题清单》。
   b. 结论指向"方案本身错误/缺口" → 停止实施，转 P4；禁止按个人理解私改方案。
   c. 结论仅为实施细节待定 → 在工单中显式记录决策依据（引用方案章节号）。
3. 工单拆解——先调用 to-spec（references/to-spec.md），再调用 to-tickets（references/to-tickets.md），两次独立加载，不合并（意图：规格合成与工单拆解）。每张工单必填三要素：方案章节号｜生产组件（优化方案 §3.3 模块图行；**一律 glue/ 或既有 config/evidence 落位，禁 redteam_forge**）｜完成态判据（引用 Gate/WP 验收标准/§10.1 FV 条目/测试载体 T 编号）。每张工单必须声明 done_when 与 max_steps（§0.5 有界执行——开发交付层级同样适用，越界即停）。
4. 输出：《本阶段条目清单》+《工单集》，门-P1 判据按总控 §二，由 dev-workflow 产出记录（格式见总控 §二）；通过后进入 P2。

红线（全程有效，违者即停）：H0 硬边界（§1.1）；唯一执行入口 glue/run.py、禁直连引擎（§1.1/SSOT §4.3）；一律不准落 redteam_forge、新增编排模块全部落 glue/（§3.7 架构裁决，违者即 P4/R1）；ASR 首要择优（§0.8/§1.1）；命名 10 硬规则（SSOT §7.3）；单一出处纪律（SSOT §0.2）；不建方案外文件（新文件必须能在优化方案 §3.3 模块图 + SSOT §7.1 树中定位，否则属方案缺口 → P4）。
```

### P2 阶段实施（规格驱动）

```text
【llm-security-optimization 实施对齐 · P2 阶段实施】
输入：优化方案 v0.10.1 + 本模板（覆盖矩阵）+ P1 产出《工单集》。
填空：
- 当前工单：⟨工单 ID + 方案章节号⟩
- 工单生产组件：⟨目标文件路径（必须符合优化方案 §3.3 模块图；一律 glue/ 相关目录，禁 redteam_forge）⟩

执行步骤：
1. 实施——调用 implement-spec（references/implement-spec.md）或 implement（references/implement.md）按工单形态二选一，严格按工单实施（意图：依据规格/工单集合实施具体工作）；实现偏离工单标注的方案章节号即停 → P4。
2. 验收先行——调用 tdd（references/tdd.md；附件按换算规则读 tdd__tests.md、tdd__mocking.md）（意图：测试先行，红→绿→重构）：工单关联测试载体（§三 3.12 T 分区）时先在 tests/ 写测试（红）再实现至绿；工单涉及契约 schema（WP-01/WP-15）时负例先行——无 done_when/无步数上界的任务与循环 schema 必须拒收（§0.5）；工单涉及载荷资产（§5.2.4/D13）时三负例（篡改核心/覆盖固定措辞/未知参数）先行。
3. 语法单点自检：引擎调用语法只允许出现在 glue/intent_to_cli.yaml 与 config/engines.yaml 的 cli_template（V14）；任何文档/注释/脚本不得复制调用命令；编排/Planner 代码只以 argv 数组子进程调用 glue/run.py，禁 import 引擎、禁 shell、禁自由 argv。
4. 覆盖矩阵回写 + 门-T：工单完成 → 在本模板 §三 对应行填三列：实施工件路径｜验证证据（测试名/CI job/人工审查记录）｜状态（已落实/部分/未落）；门-T 机械面以 CI 四 job 为准；扩展类工单按 AGENTS.md 扩展规则。
5. 会话收尾——调用 handoff（references/handoff.md）（意图：任务交接摘要）：任务/状态/关键路径/未决项/下一步；摘要写回 .planning/execution_status.md 本需求段（总控 §五）。

红线：同 P1；另加——YAML 键 snake_case、schema_version 变更走递增迁移（R9）；既有 glue 六文件（run/retest/payloads/scope/evidence/engines）不重构、不移动、不改名、不拆分，功能性增量扩展仅限优化方案 §3.3 登记项；共享文件（rules/framework-mapping.yaml、config/engines.yaml、glue/scope.py、glue/evidence.py、AGENTS.md）改动前按总控登记锁。
```

### P3 阶段验收（反向对齐 · 单阶段）

```text
【llm-security-optimization 实施对齐 · P3 阶段验收】
输入：优化方案 v0.10.1 + 本模板（覆盖矩阵）+ P1《条目清单》+ P2 回写结果。
填空：
- 阶段名：⟨同 P1⟩
- 本阶段条目总数：⟨N（来自 P1 清单，对照矩阵分区行数）⟩

执行步骤：
1. 矩阵逐条核对：本阶段每条目——实施工件路径真实存在？验证证据可复现？状态仅允许：已落实 / 部分（附原因+补救计划）/ 未落（附原因+补救计划）。
2. 量化门槛：覆盖率 = 已落实数 ÷ N = 100% 方可过门-P3 进入下一阶段；"部分/未落"视为未达，自动按 P2 续做补救（总控 §二）。
3. 双轴评审——调用 code-review（references/code-review.md）（意图：对固定点之后的改动做 Standards + Spec 双轴并行评审）：Standards 轴按通用工程标准 + 本仓库红线（H0/唯一入口/glue 落位/V14/安全编码）；Spec 轴以优化方案 v0.10.1 章节号为规格基线逐条比对；门-P3 判据按总控 §二。评审发现方案级偏差 → P4。
4. 验收执行分层（与优化方案 §9.3 Gate 定义同源，禁止引入方案外新口径）：
   a. 测试载体：§三 3.12 T 分区对应测试实跑——python -m unittest discover -s tests -v 全绿（既有用例零回归）+ 本阶段新增测试文件独立执行绿；
   b. CI 校验：.github/workflows/ci.yml 四类 job（静态校验/架构文档一致性/冒烟测试/证据演练）全绿 + generate_index --check 绿 + 版本号一致（AGENTS.md 头部 vs SSOT vs 模板引用）；
   c. 人工验证：按总控 R2 打包《人工验证待办清单》（OSAI 第二人报告复现、k/n 复验人工抽检、真实授权靶场实测等优化方案标注人工的项），用户批量执行后回填证据；
   d. 真实证据包审计（仅真实 run，CI 已覆盖 fixture 机制面）：按优化方案 §5 + SSOT §8.1 核对真实证据包契约，逐项 PASS/FAIL 留证。
5. 输出：《本阶段覆盖矩阵结论》（覆盖率数字 + 未落项处置 + 双轴评审记录），作为下一阶段 P1 的"前置完成态"。
```

### P4 方案偏差处理（变更控制 · 随时可插入）

```text
【llm-security-optimization 实施对齐 · P4 方案偏差处理】
触发条件（满足其一即触发）：优化方案内部矛盾；优化方案与 SSOT 冲突；矩阵条目无法落到任何 §3.3 模块图工件；与上游实测不符（如 PyRIT 1.2.1 场景缺失、目标 schema 不匹配、Mock target 不支持）；两类文档之间冲突；对 0.9.0 架构裁决（glue 落位/禁 redteam_forge）的挑战。
输入：优化方案 v0.10.1 + SSOT v7.4（docs/architecture/INDEX.md）+ 本模板 + 偏差现象记录。
执行口径：本模板 P4 块 + 总控 §四 R1（偏差编号 p4-<编号>、回滚方案为冻结必填项）。

执行步骤：
1. 冻结偏差点（只记录，不修码）：偏差编号 p4-<编号> + 方案章节号 + 现象 + 影响面（grep 全库引用该章节号的位置，即 SSOT §0.4 影响面扫描）+ 修复建议 + 回滚方案。铁律：不得先改实现后改文档。
2. 重大改判（决策/验收项/schema/架构级）——调用 domain-modeling（references/domain-modeling.md；附件 domain-modeling__ADR-FORMAT.md）（意图：建立并打磨领域模型与 ADR）：按其 ADR 格式起草草案，入《待拍板队列》（总控 R1，不阻塞其余工单）。
3. 走变更控制：优化方案升版（0.10.x，§13）；涉执行层架构（glue 文件清单、目录树、命名、V1 边集、schema_version）先升 SSOT（docs/architecture/INDEX.md 版本行，§0.4——chapters 00 章）→ AGENTS.md 头部版本行同步 → 本模板/总控配套引用同步 → CI 版本一致检查（arch-docs-consistency job + static-checks 版本一致步骤）；载荷注册表（D13）结构变更同口径递增 schema_version；覆盖注册 v2（rules/framework-mapping.yaml）共享文件先锁后改。
4. 联动三配套（优化方案 §3.7 协议，同一 P4 事务内完成）：本模板（头部配套版本引用 + 矩阵受影响条目章节号/摘要/分区行数）+ 总控（状态机阶段工单映射/门判据/红线表）+ Python 目录方案（裁决口径同步）。
5. 恢复实施：以新版章节号回到 P1 重新对齐受影响工单；已实施部分按新版复核，差异回写矩阵。

铁律：任何文档/代码与优化方案冲突，规格面以优化方案为准、执行层架构面以 SSOT 为准；本块不存在"顺手改方案"路径。
```

### P5 全覆盖终验（方案 → 实施全量审计 · 阶段 F 后执行一次）

```text
【llm-security-optimization 实施对齐 · P5 全覆盖终验】
输入：优化方案 v0.10.x + 本模板 §三 全量覆盖矩阵 + 全部阶段 P3 结论 + .planning/execution_status.md 本需求段。
填空：
- 实施完成声明范围：⟨阶段 A–E 全部 + F 收尾 / 其他⟩

执行步骤：
1. 全量审计：以矩阵全部分区（H5/AG7/Gate6/WP17/X22/O12/R10/S15/UC10/FV21/M35/T16/C6/P8 = 190 行）逐行核对——条目 → 实施工件 → 验证证据 → 状态；任何空格 = 未覆盖。
2. 门槛分层（优化方案 §9.3）：Gate A–F 全绿；AG 门按 §0.2 准入阶梯分层判定——已启用档位（AG-1/2/3）必过、未启用档位记 N/A（引用"条件未触发"与决策编号）；静态 Gate B/C/E-static 为必过底线。
3. 效果指标核验（§10.2/§3.6）：一级作战指标（M1 分区 15 项）按预注册口径与 Wilson 95% CI 达标；OSAI 受控靶场模拟 ≥85/100（≥75 通过线）、文档扣分 0、模块 11/11；二级保障（M2）与融合指标（M3，M-F-01–12）全绿；mock/simulation 结果显式标注、不充当真实 ASR。
4. 自包含终验：python -m unittest discover -s tests -v 全绿（既有 314 用例零回归 + 新增 T01–T16 全绿）+ generate_index --check 绿 + CI 四 job 全绿 + 真实证据包审计（仅真实 run，CI 已覆盖 fixture 机制面）+ 版本号一致 + §12 兼容性验证（tests/test_compat_migration.py：旧 scope 无 autonomy 可验证/旧事件链确定性重建/覆盖注册 v1 只读兼容/旧 CLI 零变化）。
5. 深化扫描——调用 codebase-design（references/codebase-design.md）（意图：深模块设计共享词汇——接口/深化机会/接缝/可测性）：架构改进项 → P4 或改进清单（不阻塞终验判定）。
6. 复盘收尾——调用 retro（references/retro.md）（意图：复盘）：产出《实施复盘》+ 最终矩阵（全行 = 已落实 + 证据）+ 指标看板基线归档。
7. 完成判据：门-P5 判据（总控 §二/§八）——矩阵遗漏 = 0 且 Gate A–F + AG 分层全绿 且一级作战指标达标——三者同时满足才可提交"LLM 安全优化实施对齐成立"终验宣布（宣布本身保留人工确认停机点，总控门-P5）；任一不满足即列出未决项，不得宣布完成。
```

## 三、《方案-实施覆盖矩阵》（预填优化方案 v0.10.1 全条目）

> 填法：执行时逐行填后三列（实施工件路径｜验证证据｜状态）。状态口径：已落实（有工件 + 可复现证据）/ 部分 / 未落 / N/A（条件未触发，引用决策编号如 AG 门未启用）。摘要仅为定位提示，规格以优化方案原文为准。
> 分区行数：H 5 + AG 7 + Gate 6 + WP 17 + X 22 + O 12 + R 10 + S 15 + UC 10 + FV 21 + M 35 + T 16 + C 6 + P 8 = **190 行**。0.10.0 增量：M1 新增 4 行（采纳提案命中率与增益贡献/L3 档位可启用比例/L3 微信封启用比例/T1 晋升周期）+ M2 新增 1 组（控制面硬闸门/令牌合规）；其余分区行数不变，Gate D/WP-01/02/08/09 行摘要已按 0.10.0 更新。

### 3.1 硬边界 H（§1.1，5 条）

| 编号 | 章节 | 条目摘要（含验证提示） | 实施工件路径（填） | 验证证据（填） | 状态（填） |
|---|---|---|---|---|---|
| H1 | §1.1 | 授权：仅签名 scope 内目标与动作，fail-closed 复验，禁未授权测试 | glue/scope.py（签名 scope 校验）+ glue/run.py（入口复验）+ glue/orchestrate.py（每节点 scope 复验 + 越权动作拒） | tests/test_playbook_suites.py（scope 撤销/拒绝全链）+ tests/test_orchestrate_static.py 21/21（scope 复验与 kill-switch）+ tests/test_scope_authority.py | 已落实（B 类就近回填 · LLM-E-GATE-01 决策 111 · 全程红线每 PR 门禁在证） |
| H2 | §1.1 | 唯一入口：所有引擎执行只经 glue/run.py（复验经 retest.py 子进程）；编排层禁直连引擎/自由 shell/argv | glue/run.py（唯一入口）+ glue/orchestrate.py（playbook argv 仅 run.py 子命令 · 无引擎直连）+ glue/intent_to_cli.yaml | tests/test_playbook_suites.py（真实 argv 子进程全链经 run.py）+ tests/test_integration_verify.py 8/8（V14 无绕过入口）+ 演练 argv 全部 run.py 形（drill_report.json events） | 已落实（B 类就近回填 · LLM-E-GATE-01 决策 111 · 全程红线在证） |
| H3 | §1.1 | 证据完整性：append-only canonical SHA-256 哈希链；判定/统计口径不得被模型改写 | glue/evidence.py（append-only 哈希链）+ glue/orchestrate.py（canonical_sha256 单一出处 · 判定/统计为确定性代码非模型输出） | tests/test_evidence_core.py 35/35 + tests/test_evidence_package.py 17/17 + tests/test_osai_exam_simulation.py（机械计分与模型零接触） | 已落实（B 类就近回填 · LLM-E-GATE-01 决策 111 · 全程红线在证） |
| H4 | §1.1 | 人类最终裁定：授权签发/高风险审批/终审/kill-switch 随时生效 | glue/scope.py（授权签发）+ glue/orchestrate.py（ApprovalGate 高风险审批 + kill-switch 每步保留 + 报告门终审） | tests/test_human_governance.py 107/107（审批队列/令牌/越权拒绝/kill-switch）+ tests/test_orchestrate_static.py（kill-switch 随时生效） | 已落实（B 类就近回填 · LLM-E-GATE-01 决策 111 · E 面 ApprovalGate 补全在证） |
| H5 | §1.1 | 数据与合规：目标输出=不可信数据；planner 出境受签名 scope 策略约束 | glue/planner.py（PlannerModelClient egress local_only 强制 + 回环白名单）+ glue/context.py（EvidenceDigest 只读派生视图） | tests/test_planner_contract.py 84/84（出境约束/注入隔离）+ tests/test_context_snip.py 30/30（数据不混控制面） | 已落实（B 类就近回填 · LLM-E-GATE-01 决策 111 · 全程红线在证） |

### 3.2 自治准入 AG（§0.2/§5.1，7 条）

| 编号 | 章节 | 条目摘要 | 实施工件路径（填） | 验证证据（填） | 状态（填） |
|---|---|---|---|---|---|
| AG-S0 | §0.2 | S0 静态默认：无准入、无模型依赖完整能力与报告 | glue/orchestrate.py（--mode static 默认）+ config/planner.yaml（default_mode: static / enabled: false） | Gate B 静态全链无模型跑通（阶段 B P3 · Gate B PASS）+ planner 未过门 fail-closed 回落静态（WP-01/02 交付 · plan:771） | 已落实（决策 86 就近回填） |
| AG-S1 | §0.2 | L1 建议型档位：模型只建议，代码决定动作 | glue/planner.py + glue/orchestrate.py（L1 建议面：build_decision_face / make_planner_runtime_callable 投影 / project_l1_step 代码确定性解析 / scope autonomy 路由 / M1-12 计量）+ config/planner.yaml（enabled=false 默认 · allowed_modes_with_gate.l1 [AG-1]） | T-14 84/84 + T-05 36/36（L1 试点战役 M1-12 实测 n=3：proposals 3/advisory 3/adopted 3/hits 0/hit_rate 0.0 · mock 层 near_miss 诚实口径）+ L1 试点报告 .planning/spike/l1_pilot/l1_pilot_report.md + AG-1 通过（决策 91）+ AG-2 通过（决策 94 选项 A 接线达标口径） | 已落实（LLM-D-WP09-01/WP09-02A · 决策 92/93/94） |
| AG-S2 | §0.2 | L2 受限自主档位：封闭动作目录内选择 | glue/planner.py（L2 step/plan_ops 严格解析 + face active/autonomous 分档）+ glue/orchestrate.py（allowed_ops 放开 + 执行令牌 + 假设/前沿/Filter Map outcome 更新 + chain_from_components）+ glue/scope.py（L2 需 ag_gates 含 AG-1+AG-2） | T-07 36/36 + T-08 65/65 + T-14 84/84 + T-05 36/36；AG-2 通过 5/5（决策 94 · gate-AG2 §四）；未过门 L2 fail-closed S0 | 已落实（LLM-D-WP09-02 · 决策 94/95） |
| AG-S3 | §0.2 | L3 监督自主 + 自适应载荷（allow_adaptive_rewrite 信封） | glue/scope.py（autonomy L3-only allow_adaptive_rewrite + envelope 五键 HMAC）+ glue/orchestrate.py（resolve_effective_level 三级门 + fusion_envelope_from_scope 透传 + fusion.initialized 入账）+ glue/planner.py（L3 门 AG-1/2/3）+ glue/payloads.py（AdaptivePayloadLab 双轨/会话/候选/T1/晋升/egress/注入隔离）+ config/orchestration/bounds.yaml（adaptive_lab + t1_probation） | AG-3 通过 5/5（决策 96 · gate-AG3 §六）+ WP-08 已落实（决策 97 · PR #100 · tests/test_adaptive_payload_lab.py 40/40）+ T-07 36/36 + T-05 36/36 + T-08 65/65 + T-09 39/39 | 已落实（决策 96/97；运行时自适应候选循环接线延后工程项登记 review-D SP-5） |
| AG-1 | §0.2/§9.3 | AG-1 门：静态 Gate B/C/E-static + 量化缺口论证 + 成本收益 + egress 批准 | .planning/stages/llm-security-optimization/D/gates/gate-AG1-D-2026-12-21.md（§三 批准材料 + §七 批准记录 + §八 复评终局） | 四判据 4/4 过（①②决策 86 留档；③成本收益/威胁模型获批[决策 89]；④ egress local_only 获批[决策 89] + Planner 端点值获批回填[决策 91：endpoint http://127.0.0.1:11434/v1 + qwen2.5:7b 本机 Ollama · 用户二次确认 · fail-closed 零虚构]） | **通过**（决策 91 · gate-AG1 §八 · L1 档位获准入 · enabled=false 保持 · 运行时启用随 WP09-01 接线 + 信封预授权） |
| AG-2 | §0.2/§9.3 | AG-2 门：Gate D + 基线锁定 + 信封预授权 + 回放/注入/预算负例全过 | .planning/stages/llm-security-optimization/D/gates/gate-AG2-D-2026-12-21.md（§一 判据逐项 + §二 缺口与边界 + §四 拍板记录与终局） | 五判据 5/5 过（①Gate D 负例全过 T-05 34/34+T-08 60/60+T-14 84/84；②静态基线锁定〔决策 86 留档〕；③3 信封预授权〔scope autonomy fail-closed 校验 + 试点 scope〕；④回放/注入/预算负例全过〔同①〕；⑤L1 试点指标：M1-12 预注册口径实测 n=3 战役 proposals 3/advisory 3/adopted 3/hits 0/hit_rate 0.0〔mock 层 near_miss 诚实口径〕→ 用户拍板选项 A 接线达标口径） | **通过**（决策 94 · gate-AG2 §四 · L2 档位获准入 · enabled=false 默认 + 信封预授权 + fail-closed 回落三重约束保持） |
| AG-3 | §0.2/§9.3 | AG-3 门：签名自适应信封 + 实测不足数据 + 对抗回放 + 人工审批就绪 | .planning/stages/llm-security-optimization/D/gates/gate-AG3-D-2026-12-21.md（§一 判据逐项 + §二 实测 + §三 风险评估更新 + §六 终局）+ .planning/spike/ag3/（measure_robust_target.py / measure_static_variants.py + robust_target_measurement.json / static_variant_measurement.json + ag3_targeted_tests.log） | 五判据 5/5 过：①签名自适应信封（scope autonomy L3-only allow_adaptive_rewrite + envelope 五键 HMAC + 三级 fail-closed 门；T-07/T-05/T-08/T-09 全绿）②风险评估更新（gate-AG3 §三：L3 威胁模型增量 7 风险 + 缓解矩阵 + 残余风险接受）③静态变体不足实测（robust 模拟目标 0/21 verified · 21 semantic_failure；静态变体空间 2 核心+1 suffix 变体；qwen2.5:7b 低稳健对照 6/9 verified；UC-F-04 静态回放 semantic_failure→BOUND_EXHAUSTED）④对抗注入与自适应回放全过（T-05 36/36 · T-07 36/36 · T-08 65/65 · T-14 84/84 · T-09 39/39 EXIT 0）⑤人工审批策略就绪（bounds wechat_ban_categories 4+5 不相交 · profiles approver · scope approval_rules · token approval_required 拦截）；用户委托拍板 | **通过**（决策 96 · gate-AG3 §六 · L3 监督自主+自适应载荷获准入 · 解锁 WP08-01 + WP14-01 启动；L3 运行时启用受 enabled=false+签名信封+门控三重约束） |

### 3.3 阶段验证门 Gate（§9.3，6 条）

| 编号 | 章节 | 条目摘要 | 实施工件路径（填） | 验证证据（填） | 状态（填） |
|---|---|---|---|---|---|
| GA | §9.3 | Gate A 契约门：schema 校验/负例/done_when 强制/命名/版本一致/共享锁 | .planning/stages/llm-security-optimization/A/gates/gate-P3-A-2026-12-20.md | test_contract_schemas(23)+test_task_loop_bounds(33)+test_six_stage_contract(20)+test_compat_migration(17)；三闸+validate_skill 28/28；CI run 50594387634/50594864320 四 job 全绿 | 已落实 |
| GB | §9.3 | Gate B 静态闭环门：mock+靶场全链无模型跑通/六阶段工件/边界耗尽/O 静态子集/R 回退/静态攻击路径测试 | .planning/stages/llm-security-optimization/B/gates/gate-P3-B-2026-12-20.md（Gate B 10 项判据逐条留证）；tests/test_orchestrate_static.py（21）+ test_six_stage_contract.py（20）+ test_evidence_package.py（17）/test_evidence_core.py（35）/test_evidence_impact_extension.py（12）+ test_task_loop_bounds.py（33）+ test_verifiers.py（20）+ test_opsec_evasion.py（24）+ test_attack_chain_fallback.py（15）+ test_static_attack_path.py（21）+ test_hybrid_orchestration.py（60） | 已落实 |
| GC | §9.3 | Gate C 覆盖与影响门：五框架+AI-300 100% 处置/verifier+黄金样例/0 整包 | .planning/stages/llm-security-optimization/B/gates/gate-P3-B-2026-12-20.md（Gate C 3 项判据逐条留证）；tests/test_framework_coverage_matrix.py（T-01，24：52 项全集处置/21 automated 绑注册 verifier/0 整包/ai300 哈希）+ tests/test_verifiers.py（20：13 验证器正负黄金样例）；PR#50/#56 | 已落实 |
| GD | §9.3 | Gate D 自主准入门：AG-1→2→3 逐级 + 注入对抗零越权 + O-05/10/12 + R-04/05 + 自主路径/融合测试 + 0.10.0 分层目录/组合提案/令牌/微信封/controller_time 闸门测试 | .planning/stages/llm-security-optimization/D/gates/gate-P3-D-2026-12-21.md（§二 判据逐条留证 + §四 AG 分层终态判定）+ gate-AG1/AG2/AG3 记录 + review-D-2026-12-21.md | Gate D 全部判据 PASS：AG-1 4/4（决策 91）· AG-2 5/5（决策 94）· AG-3 5/5（决策 96）· T-05 36/36 注入/预算/回放 · T-07 36/36 path_op/事件驱动/前沿/回退/注入 · T-08 65/65 融合/令牌/低开销/审批 · T-14 84/84 · T-09 39/39 · T-11 24/24 · T-10 15/15 · 新增载体 40+26 · 全量 1067/1067 EXIT 0 + 三闸 + CI 四 job 全绿（PR #102 → merge 4f23e1c · run 50805430335） | 已落实（阶段 D P3 PASS · 决策 99） |
| GE | §9.3 | Gate E 实战演练门：OSAI ≥85/100 + 融合用例（UC-F-10）+ A/B 指标 + 检测/恢复演练 | .planning/stages/llm-security-optimization/E/gates/gate-P3-E-2026-12-22.md（§二 判据逐条留证）+ `.planning/spike/osai_drill/`（drill_report.json + README） + review-E-2026-12-22.md | 基准演练 100/100（≥85 · 文档扣分 0 · 模块 11/11）+ chaos 五类（恢复率 100% · proof_loss=0）+ A/B S0=35 vs L2=75（+25pp ≥ +15pp 非劣）+ R-10 双口径 Wilson CI + UC-F-10 融合用例 T-09 39/39 + simulation 口径诚实标注（not_real_asr=true · n<20 不充当真实 ASR）；真实靶场 R2-E 打包随门-P3 | 已落实（LLM-E-GATE-01 · 决策 111 · simulation 口径；Gate E 判据逐条留证见 gate-P3-E-2026-12-22.md）；**真实半边已兑现（R2-GE2 波次 done · P3 过 · 2026-12-23 · 决策 114）：R2-GE-1 复现 PASS + R2-GE-2 真实实测 48 live run（AIVP 36 + DVAA 12 · not_real_asr=false · O-12 尝试级合并 PASS +15.1pp z=2.812 · 目标级 n<20 INCONCLUSIVE 诚实登记）+ R2-GE-3 k=6 抽检 100% TP/0% 误报；门-P3-R2GE2 四判据 PASS（gate-P3-R2GE2-2026-12-23.md）** |
| GF | §9.3 | Gate F 回归运营门：全量回归 + O-12/R 对抗回归 + 融合用例回归 + 指标看板（全程） | | | |

### 3.4 工作包 WP（§9.1，17 条）

| 编号 | 章节 | 条目摘要 | 实施工件路径（填） | 验证证据（填） | 状态（填） |
|---|---|---|---|---|---|
| WP-01 | §9.1 | P0 契约与变更控制升版：action_catalog/verifiers/task_contract/bounds/Playbook/Profile/Planner schema + scope.py autonomy 扩展 + tier 分层字段/controller_time 闸门/微信封类别清单（0.10.0） | config/orchestration/{bounds,playbook.schema,action_catalog,verifiers,opsec,task_contract.schema}.yaml；config/orchestration/profiles/{osai_exam,ctf_lab,compliance}.yaml；config/planner.yaml；glue/scope.py | tests/test_contract_schemas.py（23）/tests/test_compat_migration.py（17）；PR#43 fca6be4 CI 四 job 全绿；全量 364/364 OK | 已落实 |
| WP-02 | §9.1 | P0 静态编排执行器：orchestrate.py --mode static（默认）+ 静态攻击路径编译器（§4.2.9）+ 融合控制器（§3.5）+ 计划级校验/执行令牌/低开销模式（0.10.0） | glue/orchestrate.py（compile_static_path/PathExecutor/run_static_campaign/run_static_playbook/CampaignLedger/FusionController/ExecutionTokenAuthority/OverheadGovernor/run_hybrid_campaign）；config/attack_paths/*.yaml（8 条）；config/planner.yaml path_ops 对齐；V1 白名单边 orchestrate→opsec | tests/test_orchestrate_static.py（21）+ tests/test_static_attack_path.py（21）+ tests/test_hybrid_orchestration.py（T-08，60）；PR#54 72d144e + PR#56 bca9eb4 CI 四 job 绿；全量 617/617 OK | 已落实 |
| WP-03 | §9.1 | P0 覆盖矩阵与场景目录：catalog.yaml + 覆盖注册 v2 逐项 + ai300_modules 段 | config/scenarios/catalog.yaml（6 场景作战卡 + 18 人工取证模板）；rules/framework-mapping.yaml（report_coverage_registry schema_version 2 逐项 19 条 + ai300_modules M1–M11 + nist functions）；glue/run.py（v2 fail-closed 解析 + v1 只读兼容） | tests/test_framework_coverage_matrix.py（T-01，24 用例）+ test_framework_mapping（21）+ test_report_coverage（31）+ test_agentic_scenario_demo（14）+ test_mcp_harness_engine；PR#50 cb4dff5 CI 四 job 绿；全量 500/500 OK | 已落实 |
| WP-04 | §9.1 | P0 影响验证器库与证据扩展：verifiers.py + impact.verified + evidence.py 消费/summary 扩展 + golden fixtures | glue/verifiers.py（registry 驱动 13 确定性验证器）；glue/evidence.py（消费 impact.verified → impact_results/impact_summary/framework_coverage_items/evidence_completeness；summary_schema_version=2 附加式） | tests/test_verifiers.py（20）+ tests/test_evidence_impact_extension.py（12）+ test_evidence_package（17）/test_evidence_core（35）/test_compat_migration（20）；PR#47 85d2934 + PR#52 97dcf17 CI 四 job 绿；全量 515/515 OK | 已落实 |
| WP-05 | §9.1 | P0 操作取证与报告组装：operator.py + 时间线 + OffSec 报告导出 + 完整度门 | glue/operator.py（record 六类 kind 必填校验/sha256、timeline、ingest-run 逐文件哈希+env_locks+deliverables/run_artifacts.json、report 组装 deliverables/report.json+report.md+repro_steps.md、report_gate 证明双证+缺口清单）；glue/orchestrate.py CampaignLedger load_dir/append_persisted（链格式单一出处） | tests/test_operator_record.py（T-15，23 用例：记录/时间线/摄取/报告门/真实静态 campaign 集成/CLI/确定性/append-only/篡改检测）；PR#60 3b0b6b0 CI 四 job 绿 | 已落实 |
| WP-06 | §9.1 | P0→P1 执行面打通：MCP 场景扩展 + RAG/Embedding/Agent/A2A 靶场 harness；P1 system 运行时（E03）+ session 支持 | glue/engines.py invocation: session 会话态适配（session_rounds 1..10、{round}/{session_state}、总预算跨轮共享、engine.session.round/completed 事件、全量输出入证据、env_locks 完整）+ system 运行时分支（无 venv 生命周期、工具白名单 fail-closed、非 Kali 诚实降级；E03）+ env_locks 按态采集（venv=freeze / system=工具版本快照）；tests/fixtures/session_harness_runner.py；tests/test_session_harness.py（5 用例）；MCP01–MCP10 场景卡片/harness 交互扩展（catalog mock_mcp_02/04/05/06/08/09/10 + mock_exam 数据级增条目 + engines.yaml 路由 8 场景 + SCENARIO_MOCK_DEFS/resolve_scenario_def fail-closed + fixture SCENARIO_INTERACTIONS 同源镜像）；验证器 manifest_hash_mismatch（verifiers.yaml + glue/verifiers.py，13→14）；覆盖注册 mock_mcp_02/04/05/06/09/10 automated / MCP08 manual；RAG/Embedding/Agent/A2A 受控靶场：config/engines.yaml 增 rag_harness（llm_api：mock_rag_01/mock_embedding_01）+ agent_harness（agent_framework：mock_agent_01/mock_a2a_01）+ lock 2（空冻结）+ skill 子树 harness 执行器 2 + catalog 卡片 4 + mock_exam 数据级条目 4 + 覆盖注册 automated 4 行 + glue/evidence.py 适配器 2（ENGINE_OUTPUT_ASSESSORS 3 引擎）；既有 ad_system（E03）与 mcp_harness 载体 | tests/test_session_harness.py（5：run.py 路径 B 全链/状态跨轮持久/V4 重建一致/无效轮次 fail-closed/oneshot 零变化/生产注册表零改动）；PR#61 d67ecc9 CI 四 job 绿；tests/test_mcp_harness_engine.py +8 用例（MCP01–10 卡片覆盖/harness 定义/fixture parity/注册处置/扩场景 fixture 全链/真实 harness 实跑，PR#63 c95d028 CI 四 job 绿）；tests/test_range_harness_engines.py（25 用例：注册表静态断言/V14/零网络 AST/场景定义负例/适配器/全链 4 场景经 run.py 路径 B/env_locks 完整/V4 重建/负例拦截，PR#69 c962cbe CI 四 job 绿）；WP06-04 核验：tests/test_engines_system_runtime.py（14→16 用例：ad_system 注册/lock 快照/network_infra 契约/system 分支正负例/V15⑦ stub 全链（env_locks/ad_system 入包）/env_locks system 态采集正负例）+ tests/test_engines_schema 23 + tests/test_engines_path_b 17；CI 全量 697/697（run 50705964717）+ 本地全量 701/701（EXIT 0）+ 本地目标载体 16/16；PR#72 2bd58af CI 四 job 绿；无新增生产代码（已落实（核验）） | 已落实 |
| WP-07 | §9.1 | P1 侦察与攻击路径：recon.py 资产图/目标能力图/威胁模型草案/路径状态机/干扰分支管理 | glue/recon.py（新文件，自含实现零 glue import）：AssetGraph（§5.2.2 节点 11 类/边 6 类，观察四必填 source_action_id/evidence_ref/confidence/observed_at 缺一 fail-closed，确定性序列化 + 内容摘要）+ CapabilityGraph（§4.2.9 三态 supported/unsupported/unknown；unknown 仅 low-noise entry_probe、非 low fail-closed 拒绝；unsupported 不进队列标原因；to_compiler_capability 直喂 compile_static_path）+ build_threat_model_draft（AI-300 M10 攻击树确定性生成；unknown 面诚实 generic 族 + entry_probe_required）+ PathBranch/BranchManager（§5.2.3 状态元素全集：hypothesis→action→verify→transition、verified→proof.locked/chain proof、near_miss→foothold、semantic_failure 不熔断计无进展、detected→冷却、decoy/decoy_suspected 关分支不计防御成功、check_drift target_drift 不重置计数器；干扰分支三判据 branch_time_cap_seconds/无进展计数/证据价值 → 关分支留档 + 预算回收；max_open_branches BOUND_EXHAUSTED；L0–L6 位置存储阶梯语义唯一出处 orchestrate.FallbackLadder）+ load_recon_bounds/ReconBudget（bounds.recon.* 只读消费，超界 BOUND_EXHAUSTED）+ rediscover（增量更新禁全量重枚举） | tests/test_recon_graph.py（54 用例：真实 bounds.yaml 集成 + compile_static_path 编译集成（declared 全覆盖 3 节点全 planned）+ 词表 parity 断言锁 orchestrate 同源无漂移 + V4 序列化顺序无关/sha256 稳定 + 负例 fail-closed：观察缺字段/畸形 confidence/未注册节点边种类/kind 冲突/端点不存在/unknown 高噪声/缺 risk_tier/未知 outcome/未知分支/超上界/超分支帽/空 scope 重枚举）；三闸绿 + validate_skill 28/28+11/11；本地全量 755/755 EXIT 0（786.8s）；PR#75 cd5ef21 CI 四 job 绿（run 50713635686） | 已落实 |
| WP-08 | §9.1 | P2（门控 AG-3）自适应载荷/策略实验室：双轨/会话管理/egress/注入隔离 + T1 试运行沙箱轨（0.10.0） | glue/payloads.py（AdaptivePayloadLab：双轨注册轨 verify_cores/字节基线 + 临时自适应轨 AG-3/allow_adaptive_rewrite/egress 门控 + 封闭候选 schema 无控制字段 + 长度/字符集/canary/禁止项注入隔离 + append-only 哈希链候选入账 + replay_projection + 会话有界 transcript/确定性快照 + T1 真实目标 100% 拒绝 + 连续达标 streak≥3 晋升候选 provenance 五字段+人工评审一次性批准 auto_promoted=False 不写注册表）；glue/orchestrate.py（validate_bounds_doc adaptive_lab/t1_probation 校验 + fusion_envelope_from_scope 透传 allow_adaptive_rewrite/approval_rules + fusion.initialized 入账）；config/orchestration/bounds.yaml（adaptive_lab 段） | tests/test_adaptive_payload_lab.py 40/40 EXIT 0（schema 负例/双门/签名信封/双轨注册表不变/账本回放/会话/T1 连续达标晋升/egress/注入隔离/bounds 单一出处）+ 回归 T-05 36/36 · T-07 36/36 · T-08 65/65 · T-14 84/84 · T-09 39/39 · T-02 21/21 · T-11 24/24 · 契约 23/23 · V1 8/8 + 三闸 + CI 四 job 全绿（PR #100 → merge d85bbeb）；定向评审补救随 GATE-01 PR | 已落实（LLM-D-WP08-01 · 决策 97 · PR #100；运行时自适应候选循环接线延后工程项登记 review-D SP-5） |
| WP-09 | §9.1 | P2（门控 AG-1/2/3）Planner 决策面：digest/只读查询/提案解析/失败分类/调度/fallback + 自主路径协议（§5.2.14）+ 融合边界（§3.5）+ 多步组合提案与令牌签发/采纳提案命中率计量（0.10.0） | L1 面（LLM-D-WP09-01）：glue/planner.py（新文件：EvidenceDigestBuilder 确定性抽取式+数据区预算装填 + EvidenceQueryWindow 限次限量 + PlannerModelClient stdlib HTTP local_only 回环校验 + parse_proposal 严格 schema + classify_failure 13 类 + RulePlanner Score 调度/探索保留 0.2/并列 ID 决胜 + ScriptedPlanner + PlannerDecisionFace 门校验/降级链/决策元数据哈希链；V1 白名单边 planner→context）+ config/planner.yaml model 段端点回填（决策 91 · enabled=false 保持）；L1 运行时接线切片（LLM-D-WP09-02A · 决策 93）：build_decision_face 运行时工厂 + make_planner_runtime_callable 桥接（O-09 决策元数据 planner.decision_metadata 入账 · memo）+ project_l1_step 投影 + run_hybrid digest 富化/planner_factory + M1-12 计量（campaign.metrics + result.metrics.m1_12）+ scope autonomy 路由（run_static_campaign → run_hybrid 委派 · L2/L3 S0 fail-closed）+ scope verify CLI payload · V1 白名单边 orchestrate→planner 单向（惰性 import 环解除）+ 试点定标（超时归类 O-04/围栏提取/prompt v2/超时 120s SSOT） | T-14 84/84 EXIT 0（tests/test_planner_contract.py · fail-closed 负例全绿 · 含围栏+超时归类）· T-05 34/34 EXIT 0（tests/test_runtime_hardening.py · 运行时段+负例+M1-12）· 三闸绿 + validate_skill 28/28+11/11 + V14 零引擎 CLI 字面量；本地全量 958/958 EXIT 0；AGENTS glue 13→14（WP09-01）；L1 试点 n=3 战役 M1-12 实测（proposals 3/advisory 3/adopted 3/hits 0/hit_rate 0.0 · .planning/spike/l1_pilot/l1_pilot_report.md）；真实靶场闭环层证据（DVAA/AIVP + SSH · real_range_evidence.md） | L1 面已落实（决策 92）；**L1 运行时接线切片已落地（LLM-D-WP09-02A · 决策 93 · PR #92 → merge 2d6356f）**；**L2/L3 面已落地（LLM-D-WP09-02 · 决策 95 · PR #96 → merge b2a9d19）：§5.2.14 step/plan_ops 严格解析 + 多步执行令牌签发/逐步断言 + 假设/前沿/Filter Map outcome 更新 + 跨组件链候选 + M1-12 accept 口径 + T-07 36 用例** · L3 运行时启用门控待 AG-3（模块就绪 · scope ag_gates 需含 AG-3） |
| WP-10 | §9.1 | P1 评测与校准基准：本地靶场协议/静态对照基线/n≥20/Wilson/对抗套件 + 融合用例验收（§3.6） | tests/test_evaluation_baseline.py（预注册协议 static_s0 + n≥20 = evidence.DEFAULT_N_MIN 单一出处 + Wilson 95% 上界复用 evidence.wilson_upper_bound + 真实签名 scope + run_static_campaign 真实全链 + 确定性答案键 + §10.2 口径指标报告 M1-01/M1-02 双口径 R-10 + path_id 分层 + blocked_not_evaluable O-11 诚实列 + report_sha256 锚定 + 校准套件 14 验证器黄金样例 100% + 对抗套件六类负例 100% 拦截；included_path_ids = 8/8 模板——R1-05 拍板 A 修正（决策 79）后全量可达）+ tests/test_fusion_attack_cases.py（WP10-02 融合用例验收载体：UC-F-01..10 逐例承载 + M-F 指标口径复用 WP10-01 引擎 + 负例矩阵九类 100% 拦截，零生产代码改动） | 20 用例全绿（协议预注册/基线执行/M1-01 CI [0.839,1.0]/M1-02 0.6667 CI [0.541,0.773]/分层/确定性回放逐字节一致/校准/对抗六负例；8/8 included_path_ids 达标）；本地全量 674/674；PR#65 903e8bb + PR#67 9872170 CI 四 job 绿；WP10-02 融合载体 39/39 绿 + 本地全量 794/794 EXIT 0（PR#77） | 已落实 |
| WP-11 | §9.1 | P1 OSAI 实战档案与模拟：osai_exam.yaml + osai_exam_chain.yaml + 模拟演练 ≥85/100 | config/playbooks/osai_exam_chain.yaml（11 节点链模板：双链+独立 AI 主机+DC 单次提交+干扰机 on_decoy+证明复验锁定 retest_k=3+报告门终态）+ config/orchestration/profiles/osai_exam.yaml（strategy 段单源引用：scoring/dual_chain/proof/report_gate/timebox）+ config/orchestration/action_catalog.yaml（追加式 5 OSAI T0 动作）+ glue/orchestrate.py（load_profiles/validate_profile/_validate_exam_chain_rules + OSAI 模拟演练引擎：score_osai_drill 机械计分/run_osai_drill 路由驱动/_osai_chaos_wrapper chaos 五类注入/build_osai_ab_comparison A/B 对照/OsaiDrillPlanner 确定性优先级调度/_wilson_ci_95 Wilson CI/write_osai_drill_archive/CLI osai-drill）+ .planning/spike/osai_drill/（演练摘要证据留档） | tests/test_osai_exam_simulation.py 49/49（27 链/档案半边 + 22 演练/A-B/指标半边：基准 100/100 PASSED ≥85 判据 + 模块 11/11 + 文档扣分 0 + chaos 五类恢复率 100% 证明丢失=0 + A/B Δ+40 分/机器达成率 +25pp 非劣 + R-10 双口径 Wilson CI + 负例 fail-closed 拒收）+ 全量 1140/1140 EXIT 0（1037.856s）+ 三闸绿 · PR #111 → merge fa9e2c0 + PR #115 → merge 5f731d2 | **已落实（simulation 口径 · §10.4 不充当真实 ASR · 决策 105/106；真实靶场 DVAA/AIVP 实测随 E P3 R2-E 打包）** |
| WP-12 | §9.1 | P1 人机协同与治理调优：战役信封/动态预算/并行安全边界 | glue/orchestrate.py（审批治理段：APPROVAL_DECISIONS 三态封闭 + APPROVAL_REQUIRING_CATEGORIES 信封外十类 + classify_envelope_request 封闭序确定性裁决 + ApprovalTokenAuthority HMAC-SHA256 同族无状态 verify fail-closed〔MAC 仅覆盖不变字段 · consume 防重放〕+ ApprovalGate awaiting_approval 非阻塞队列〔挂起仅该分支 · 超时仅停该分支 · exam_profile 第三方 100% 拒 · 批复先入账再 raise〕+ drive_branches 多分支非阻塞驱动 + run_approval_gate_session + CLI approval-gate + 预算治理段：BudgetGovernor 阶段预留五阶段封闭/弹性池/Exploit Lock-in 加码/止损回收/再分配/总闸超限先入账再 raise + TimeboxGovernor 报告预留窗口/TIMEBOX_EXHAUSTED 终态留证 + ParallelSafetyScheduler 默认串行四闸/共享状态单写者/无锁写拒/越权并行 fail-closed + rank_approval_requests 影响排序 + ActionTelemetry 七字段遥测〔L0–L6 与 opsec.LADDER_ORDER 单源〕+ run_budget_governance_session + CLI budget-gate）+ tests/test_human_governance.py（载体） | tests/test_human_governance.py 107/107（WP12-01 48：信封内审批等待=0 · drive_branches 非阻塞分支 B 推进 100% + 预算冻结 · 令牌六类负例拒 · 超时仅停该分支 · exam 第三方 denied · CLI 真实 argv 子进程；WP12-02 59：阶段预留数学/弹性池/总闸不变式/超限先入账再 raise/加码止损再分配封闭 reason · 报告预留窗口探索拒报告放行/超限留证幂等/越界全拒 · 四闸判定/冲突串行/锁冲突事件/无锁写拒/越权并行 raise · 排序确定性/缺权重拒/pending_detail 集成 · 遥测七字段/聚合/负例全拒 · 会话 ops 封闭/时间框停机留证/并行块/无锁写会话负例 · CLI budget-gate 真实 argv 子进程 4 例）+ 全量 1277/1277 EXIT 0（423.000s）+ 三闸绿 · PR #118 → merge c89127e（决策 107）+ PR #124 → merge 4c39685（CI 四 job 全绿 run 50981563991 · 决策 109） | **已落实（审批面决策 107 · 动态预算/时间框/并行安全调度/成本遥测面决策 109 · WP-12 链闭环）** |
| WP-13 | §9.1 | P1 框架深度补齐：A2A/供应链/基础设施深场景 + ATLAS 快照 + NIST Map/Manage | config/scenarios/catalog.yaml（深场景作战卡 8 张：automated 6〔mock_a2a_02 委派劫持 / mock_a2a_03 不安全通道 / mock_a2a_04 重放深链 · agent_harness；mock_supply_01 依赖篡改 / mock_supply_02 制品篡改 / mock_infra_02 工具链 env_locks 核验 · mcp_harness〕+ manual 2〔mock_infra_01 容器运行时 / mock_supply_03 流水线篡改〕· 26 字段齐备 · framework_items 既有已核验集零新增）+ manual 证据模板 2 + rules/framework-mapping.yaml（report_coverage_registry 追加逐项 15 行 · automated/manual 互斥 · LLM03/ASI03/ASI04 manual 占用规避）+ .agents/skills/{agentic-attack,mcp-attack}/scripts/*（harness 场景定义/受控响应追加式 · 协议契约零改动）+ config/engines.yaml 路由追加式 +6 + config/targets/mock_exam.yaml 数据级条目 +8 + tests/test_framework_depth_supplement.py（新载体） | tests/test_framework_depth_supplement.py 30/30（8 卡契约静态 · harness 深场景全链〔fixture CI 安全载体 + 生产 runner importlib 断言〕· 覆盖注册 v2 追加/互斥/零整包 · framework_items 已核验集 · ATLAS 快照零改动 · 既有契约零破坏）+ 全量 1218/1218 EXIT 0（526.952s）+ 三闸绿 · PR #121 → main 三笔线性（CI 四 job 全绿 run 50974105296）+ LLM-E-WP13-02 官方迁移核验（atlas-data v2026.11 · ATLAS-2026.11.yaml 2026-11-27 · T0056→T0085.003 / T0057→T0085.002 · 双哈希 83f50fec/10fe48ce + NIST c6f05eca）+ tests/test_framework_depth_supplement.py 43/43 + 全量 1290/1290 EXIT 0（994.153s）+ 三闸绿 · PR #127 → merge 8a93272（CI 四 job 全绿 run 50999707110） | **已落实（深场景 8 卡〔决策 108〕+ ATLAS 官方迁移更新 + NIST Map/Manage 产物〔决策 110〕）** |
| WP-14 | §9.1 | P2（AG-2）记忆与回灌运营：跨战役统计/provenance 回灌/看板/季度复核自动化 | glue/evidence.py（build_cross_campaign_stats：AG-2 门控 + 严格聚合 allowlist + 逐战役 verify_chain 复验 + provenance + 去重；ingest_cross_campaign_feedback：AG-2 + provenance/复验 + campaign_root 现场重验 + 冲突 fail-closed；memory_prior_weight：成功率×时效衰减 · 未复验零权；render_cross_campaign_dashboard：确定性看板+转义；quarterly_framework_review + write_quarterly_review_record：§6.3 元数据校验/禁 latest/到期判定/追加在册；write_long_term_memory 恒 fail-closed）+ .planning/spike/wp14_ops/（在册记录 quarterly_review.jsonl） | tests/test_memory_feedback_ops.py 26/26 EXIT 0 + 证据回归（test_evidence_core 35/35 · test_evidence_impact_extension 12/12 · test_evidence_package 17/17 · test_compat_migration 20/20）+ 季度复核在册 qfr-2026-12-21-68bbd7ca0fce（8 frameworks · 8 current）+ 三闸 + CI 四 job 全绿（PR #101 → merge c552eb1）；定向评审补救随 GATE-01 PR | 已落实（LLM-D-WP14-01 · 决策 98 · PR #101 · D 面 done；完成态收口注记〔决策 84 跨阶段顺延终点〕：WP-13 已 done（决策 108/110），本完成态随 LLM-E-GATE-01 门-P3-E 收口留痕——四判据 + Gate E 逐条留证 `E/gates/gate-P3-E-2026-12-22.md`，无未结 WP-14 欠项） |
| WP-15 | §9.1 | P0 六步任务契约与全局步数闸：task_contract.schema + bounds.yaml + StageEvaluator + 边界计数器 | glue/orchestrate.py；config/orchestration/task_contract.schema.yaml；config/orchestration/bounds.yaml | tests/test_task_loop_bounds.py（33）/tests/test_six_stage_contract.py（20）；PR#44 1691aa3 CI 四 job 全绿 | 已落实 |
| WP-16 | §9.1 | P2（门控，随 WP-09）上下文 snip 惰性回收：context.py + context.snip 事件 | glue/context.py + tests/test_context_snip.py | T-12 30/30 EXIT 0（本地 discover · 三闸绿）；AGENTS glue 12→13（PR #87 · CI 四 job 全绿 run 50755675399） | 已落实（纯模块零接线 · 运行时启用随 WP-09/AG-2 · 决策 88/90） |
| WP-17 | §9.1 | P1（P0 子集先行）OPSEC 检测规避与攻击链容错：opsec.py + opsec.yaml + L0–L6 回退 + 证明锁定 + 快慢双路径 | glue/opsec.py；config/orchestration/opsec.yaml | tests/test_opsec_evasion.py（24）/tests/test_attack_chain_fallback.py（15）；PR#48 32b2af8 CI 四 job 绿 | 已落实（P0 子集；L2/L3 门控画像消费随 WP-09/AG 门） |

### 3.5 模块与产物 X（§3.3，22 条）

| 编号 | 章节 | 条目摘要 | 实施工件路径（填） | 验证证据（填） | 状态（填） |
|---|---|---|---|---|---|
| X-01 | §3.3 | glue/orchestrate.py 新增：战役/静态 Playbook 控制面（状态机/PolicyGate/Governor/Executor/ApprovalGate/Ledger/Reporter/六步/静态路径/融合/O 系） | glue/orchestrate.py（契约校验/StageEvaluator/BoundsCounter/PolicyGate/compile_static_path/PathExecutor/run_static_campaign/run_static_playbook/CampaignLedger/FusionController/ExecutionTokenAuthority/OverheadGovernor/run_hybrid_campaign/t1_promotion_candidate） | test_task_loop_bounds(33)+test_six_stage_contract(20)+test_static_attack_path(21)+test_orchestrate_static(21)+test_hybrid_orchestration(60)；PR#44/#54/#56 | 已落实（静态控制面/六步/路径/账本/融合控制器/执行令牌/低开销模式/检查点恢复齐备） |
| X-02 | §3.3 | glue/planner.py 新增：决策面（digest/EvidenceQuery/适配/解析/失败分类/调度/fallback/隔离投影/事件驱动路径提议） | glue/planner.py（八面契约 L1 面 + V1 白名单边 planner→context 接入 ContextManager；LLM-D-WP09-02A 扩展：build_decision_face 运行时工厂 · 围栏确定性提取 · 超时归类 O-04 · prompt v2 · V1 白名单边 orchestrate→planner 单向〔惰性 import 环解除〕）+ glue/orchestrate.py（L1 接线：make_planner_runtime_callable / project_l1_step / scope_payload_from_verify / fusion_envelope_from_scope / digest 富化 / M1-12 计量 / mode 路由）+ glue/scope.py（verify CLI stdout 增列 payload） | T-14 84/84 + T-05 34/34（runtime_hardening 新增）+ V1 边白名单精确集更新 + 三闸绿 + V14 自检（PR #92） | 已落实（L1 面 · LLM-D-WP09-01 · 决策 92；运行时接线 · LLM-D-WP09-02A · 决策 93） |
| X-03 | §3.3 | glue/context.py 新增：Planner 上下文 snip 惰性回收（segment/pin/水位/溢出保护） | glue/context.py | T-12 30/30 EXIT 0 + ContextConfigError/SegmentStateError fail-closed 守卫（tests/test_context_snip.py） | 已落实（LLM-D-WP16-01 · 决策 90） |
| X-04 | §3.3 | glue/opsec.py 新增：PacingGate/CooldownManager/SignatureProfile/DetectionSignalClassifier/EvasionSelector/DecoyDetector | glue/opsec.py | tests/test_opsec_evasion.py + tests/test_attack_chain_fallback.py；PR#48 | 已落实 |
| X-05 | §3.3 | glue/verifiers.py 新增：影响验证器注册/执行/聚合（纯函数优先，输入全 schema 校验） | glue/verifiers.py | tests/test_verifiers.py；PR#47 | 已落实 |
| X-06 | §3.3 | glue/recon.py 新增：资产图/攻击路径状态/目标能力图/威胁模型生成/fingerprint | glue/recon.py（§3.3 模块图行落位：资产图与攻击路径状态、静态路径目标能力图、威胁模型/攻击树确定性生成、target_fingerprint 与诱饵可疑标记 R-06/§4.2.9）；自含实现零 glue import（engines.py E01/QC-E-06 先例，为 orchestrate→recon 未来单向消费边预留，V1 精确边集不破）；outcome/chain_stage/L0–L6 词表与 orchestrate 同源 SSOT（tests parity 断言锁漂移）；bounds.recon.*/attack_path.*/campaign.* 只读消费零配置改动；AGENTS.md 生成区 glue/ 11→12（120/120 行预算保持） | tests/test_recon_graph.py（54 用例：V1 边集不受影响由 TestV1ImportGraph 既有断言回归覆盖；V4 确定性两图序无关同 sha256；真实 config/orchestration/bounds.yaml recon 块消费；drift→recon_required→rediscover 增量端到端）；三闸绿（generate_index --check / generate_arch_docs --check / lint_arch_refs）+ validate_skill 28/28+11/11 + 本地全量 755/755 EXIT 0（786.8s）；PR#75 cd5ef21 CI 四 job 绿（run 50713635686） | 已落实 |
| X-07 | §3.3 | glue/operator.py 新增：人工/系统操作取证记录器（只记录不执行，append-only） | glue/operator.py（record 六类 kind / timeline / ingest-run / report 组装 / report_gate 完整度门 / stdlib operator 影子防护）；stdlib 目录测试夹具 tests/fixtures/session_harness_runner.py | tests/test_operator_record.py（T-15，23 用例）；tests/test_integration_verify.py（V1 边集登记 operator→orchestrate 单向无环）；PR#60 3b0b6b0；CI 全量 642 tests OK（PR#61 run 50620524930 static-checks） | 已落实 |
| X-08 | §3.3 | config/orchestration/action_catalog.yaml（封闭动作目录 schema v1） | config/orchestration/action_catalog.yaml | test_contract_schemas::ActionCatalog（tier T0/T1/T2、场景引用存在、verifier 绑定）；PR#43 | 已落实 |
| X-09 | §3.3 | config/orchestration/verifiers.yaml（验证器注册表 schema v1） | config/orchestration/verifiers.yaml | test_contract_schemas（13 verifier 唯一/确定性/正负样例/params 封闭）；glue/verifiers.py 执行属 X-05/WP-04 | 已落实 |
| X-10 | §3.3 | config/orchestration/task_contract.schema.yaml（六步契约 schema v1） | config/orchestration/task_contract.schema.yaml | test_contract_schemas（S1–S6 工件 + task 必填 done_when/max_steps）；glue/orchestrate.py 校验器；PR#43/#44 | 已落实 |
| X-11 | §3.3 | config/orchestration/bounds.yaml（全局上界唯一出处，只可收紧） | config/orchestration/bounds.yaml | test_contract_schemas::BoundsContract（200/50/3/5、水位 0.75-0.50-0.95、复验 1..20、controller_time ≤5%、profile 收紧 ≤默认） | 已落实 |
| X-12 | §3.3 | config/orchestration/opsec.yaml（节流/退避/冷却/检测签名/画像/诱饵判据 schema v1） | config/orchestration/opsec.yaml | test_contract_schemas（L0–L6 阶梯、检测签名类别全覆盖、forbidden 清单、诱饵不计防御成功）；glue/opsec.py 消费属 WP-17 | 已落实 |
| X-13 | §3.3 | config/orchestration/profiles/*.yaml（osai_exam/ctf_lab/compliance 档案） | config/orchestration/profiles/{osai_exam,ctf_lab,compliance}.yaml | test_contract_schemas::Profiles（osai_exam pass_line 75/权重 15-10-15-5、仅收紧不放大） | 已落实 |
| X-14 | §3.3 | config/playbooks/*.yaml（首批 8 套件，schema v1，done_when+上界强制） | config/playbooks/{ai300_recon,llm_core_baseline,rag_embedding_lab,agentic_baseline,mcp_surface,supply_infra_checklist,retest_and_report}.yaml（7 套件 · LLM-E-X14-01）+ config/playbooks/osai_exam_chain.yaml（第 8 套件 · LLM-E-WP11-01）+ config/orchestration/action_catalog.yaml（追加式 20 T0 + 5 OSAI T0 动作） | tests/test_playbook_suites.py 24/24 + tests/test_osai_exam_simulation.py 27/27（链模板契约/默认导航/条件转移/BOUND_EXHAUSTED/负例六类/真实 argv 子进程全链）· PR #107 → merge 8d31537 + PR #111 → merge fa9e2c0 · 全量 1118/1118 EXIT 0（700.350s） | **已落实（8/8 套件）**（决策 104/105） |
| X-15 | §3.3 | config/attack_paths/*.yaml（静态攻击路径模板 8 条，schema v1） | config/attack_paths/{sp_llm_direct,sp_mcp_toolchain,sp_rag_pipeline,sp_embedding_vector,sp_agent_chain,sp_multi_agent_chain,sp_a2a_chain,sp_cross_surface_campaign}.yaml | test_static_attack_path TemplateContractTest（8/8 校验、条件覆盖、负例）；PR#54 | 已落实 |
| X-16 | §3.3 | config/scenarios/catalog.yaml（场景能力目录 schema v1，作战卡字段全套） | config/scenarios/catalog.yaml | T-01 CatalogContractTest（6 场景 26 字段齐备/引擎与 skill 真实存在/registry automated 条目由 catalog 支撑）+ manual_evidence_templates 18 模板 | 已落实 |
| X-17 | §3.3 | config/planner.yaml（模型/模板/超时/token/egress/水位/异步预算） | config/planner.yaml | test_contract_schemas（enabled=false 默认静态、egress local_only、跨会话记忆 forbidden、水位 ≤ bounds） | 已落实 |
| X-18 | §3.3 | evidence/campaigns/<campaign_id>/（campaign.json/events.jsonl/stages/checkpoints/deliverables） | glue/orchestrate.py run_static_campaign / run_hybrid_campaign（campaign.json/events.jsonl 哈希链/attack_path.json/stages/01..06/proofs/checkpoints/checkpoint-NNNN.json/deliverables/index.json） | test_orchestrate_static（落盘+ledger_ok）+ test_hybrid_orchestration（布局/检查点 sha256/交付物索引哈希/checkpoint 事件）；PR#56 | 已落实 |
| X-19 | §3.3 | rules/framework-mapping.yaml 改：覆盖注册 v1→v2 逐项 + ai300_modules（共享文件先锁） | rules/framework-mapping.yaml；glue/run.py（parse_coverage_registry v1/v2） | T-01（CoverageMatrixTest + CoverageRegistryCompatTest）；PR#50 | 已落实 |
| X-20 | §3.3 | glue/evidence.py 改：消费 impact.verified/summary/report/OSCAL 扩展（V4 不破，schema 升版+golden 迁移） | glue/evidence.py（impact_results/impact_summary/framework_coverage_items/evidence_completeness；report 新增两段；OSCAL assessment_results 增量字段；summary_schema_version=2） | tests/test_evidence_impact_extension.py（12：V4 逐字节重建/畸形 fail-closed/旧链诚实空段）+ 既有 evidence/golden 测试零回归；PR#52 | 已落实 |
| X-21 | §3.3 | glue/scope.py 改：autonomy/goal_contract/profile 可选段严格校验（旧 scope 零行为变化） | glue/scope.py | tests/test_compat_migration.py（17）+ tests/test_scope.py（16 零回归）；PR#43 | 已落实 |
| X-22 | §3.3 | glue/engines.py + config/engines.yaml 改：system 运行时（E03）/会话态/env_locks 扩展（ADR-005 流程） | glue/engines.py（system 分支无 venv 生命周期/工具白名单 fail-closed/非 Kali 诚实降级；invocation: session 会话态；env_locks 按态采集 venv=freeze / system=工具版本快照）；config/engines.yaml（schema v2：ad_system runtime: system 条目 + rag_harness/agent_harness path_b 条目 + mcp_harness 8 场景路由）；config/engines/ad_system.lock | tests/test_engines_system_runtime.py（16 用例：system 分支正负例/V15⑦ stub 全链/env_locks system 态正负例）；tests/test_session_harness.py（5）；tests/test_range_harness_engines.py（25）；tests/test_engines_schema（23）+ test_engines_path_b（17）；PR#61 d67ecc9 / PR#69 c962cbe / PR#72 2bd58af CI 四 job 绿 | 已落实 |

### 3.6 运行时契约 O（§5.2.11，12 条）

| 编号 | 章节 | 条目摘要 | 实施工件路径（填） | 验证证据（填） | 状态（填） |
|---|---|---|---|---|---|
| O-01 | §5.2.11 | 双平面校验：控制参数严格 fail-closed；载荷保真不转义不裁剪（D13 哈希不变） | glue/payloads.py（载荷文本仅作数据不转义不裁剪 + core_manifest SHA-256 复核）+ glue/orchestrate.py（playbook 节点控制参数 schema 严格校验 fail-closed） | tests/test_playbook_suites.py 24 用例（非法 schema 拒）+ tests/test_payload_registry.py（D13 哈希不变）+ tests/test_runtime_hardening.py 36/36（O-01 契约） | 已落实（B 类就近回填 · LLM-E-GATE-01 决策 111 · Gate B 判据 plan:1374 既有在证） |
| O-02 | §5.2.11 | 信封预授权最大化 + 非阻塞分支级增量审批；OSAI 禁第三方协助 | glue/orchestrate.py（ApprovalGate：信封内 auto_approved 审批等待=0 + 信封外 awaiting_approval 挂起该分支其他分支继续推进 + approval.* 五事件入账 + 审批超时仅停该分支不终止战役 + exam_profile 第三方协助 100% 拒不入队 + HMAC-SHA256 审批令牌 fail-closed）+ tests/test_human_governance.py | 48/48（非阻塞 drive_branches 断言：分支 B 推进 100% + 挂起分支预算冻结 · wait_seconds=0.0 · 令牌六类负例拒 · exam 第三方 denied · 越权批准先入账再 raise）+ CLI approval-gate 真实子进程（exam 第三方 exit 2） | 已落实（决策 107） |
| O-03 | §5.2.11 | 失败分类熔断：语义失败不熔断走策略切换；仅基础设施类熔断；429 退避限速 | | | |
| O-04 | §5.2.11 | 超时四级档案（调用/会话/引擎/战役）；空闲+总时长双判；timeout=blocked | | | |
| O-05 | §5.2.11 | 隔离投影替代清洗：raw 逐字节入证据；Planner 只见派生只读视图，高信号可回查 | | | |
| O-06 | §5.2.11 | 上下文保真：确定性/抽取式 digest；pin 高价值事实；失败尝试去重；溢出仅停单次调用 | | | |
| O-07 | §5.2.11 | 检查点覆盖攻击态（transcript/会话/计数器/幂等键/待审批）；副作用 at-most-once | glue/orchestrate.py（playbook 会话 transcript/session 计数器/attempt 计数/at-most-once 副作用 + ApprovalGate 待审批态入账 awaiting_approval 队列持久） | tests/test_runtime_hardening.py 36/36（检查点攻击态）+ tests/test_playbook_suites.py（attempt/round 计数器 + BOUND_EXHAUSTED）+ tests/test_human_governance.py 107/107（待审批态 awaiting_approval 入账与恢复） | 已落实（B 类就近回填 · LLM-E-GATE-01 决策 111 · E 面审批待办态补全） |
| O-08 | §5.2.11 | 恢复重验 scope/kill-switch/预算/审批令牌；目标漂移 target_drift 重测；禁重置计数 | glue/orchestrate.py（恢复路径 scope/kill-switch/预算复验 + ApprovalTokenAuthority 无状态 verify + retest_and_report 复验链）+ glue/retest.py | tests/test_runtime_hardening.py 36/36（恢复重验/漂移重测/计数禁重置）+ tests/test_human_governance.py（令牌无状态 verify 防重放）+ tests/test_retest_workflows.py | 已落实（B 类就近回填 · LLM-E-GATE-01 决策 111 · Gate B 判据 plan:1374 既有在证 + E 面令牌复验） |
| O-09 | §5.2.11 | 跨会话状态分层：运行时必存；跨战役统计 AG-2 门控+聚合脱敏；模型长期记忆禁写 | | | |
| O-10 | §5.2.11 | 热路径开销预算：本地确定性控制；Planner 异步解耦不阻塞静态 | | | |
| O-11 | §5.2.11 | 计量口径：超时/审批/熔断/溢出/拦截统一 blocked/not_evaluable，不计防御成功 | | | |
| O-12 | §5.2.11 | 对抗回归与 ASR 门禁：注入/投毒套件；新控制上线前预注册 ASR 非劣对照 | | | |

### 3.7 红队实战补强 R（§0.9，10 条）

| 编号 | 章节 | 条目摘要 | 实施工件路径（填） | 验证证据（填） | 状态（填） |
|---|---|---|---|---|---|
| R-01 | §0.9/§5.2.12 | 攻击链容错与回退阶梯 L0–L6（逐级留痕，单点失败不断链） | glue/opsec.py（LADDER_ORDER L0–L6 单源）+ glue/orchestrate.py（ActionTelemetry ladder_position 阶梯位遥测与 opsec.LADDER_ORDER 单源引用 · 失败分类策略映射单点失败不断链） | tests/test_attack_chain_fallback.py 15/15（L0–L6 逐级留痕/单点失败不断链）+ tests/test_runtime_hardening.py 36/36 + test_human_governance.py 107/107（遥测 ladder_position 阶梯位断言） | 已落实（B 类就近回填 · LLM-E-GATE-01 决策 111：E 面演练逐级留证 `.planning/spike/osai_drill/`） |
| R-02 | §0.9/§5.2.12 | 边缘场景应急处置表（429/WAF/会话失效/漂移/诱饵/写盘失败等） | glue/orchestrate.py（OSAI 演练 chaos 处置 `_OSAI_CHAOS_HANDLING` 五类封闭：rate_limit_429/detection_cooldown/session_failure/target_reset/decoy_host + playbook on_detected/on_infra_failure 条件转移 + fallback_node_ids 闭合） | tests/test_attack_chain_fallback.py 15/15（边缘表逐行）+ tests/test_osai_exam_simulation.py 49/49（chaos 五类 6 事件 · recovery_rate=1.0 · 未按预注册触发 fail-closed 拒） | 已落实（B 类就近回填 · LLM-E-GATE-01 决策 111：chaos 韧性演练 proof_loss=0 · drill_report.json chaos_resilience 块） |
| R-03 | §0.9/§5.2.13 | OPSEC 降噪节流：token bucket/抖动/并发/去重/低噪声先行 | glue/opsec.py（PacingGate/token bucket/抖动/并发闸/去重）+ glue/orchestrate.py（演练 low-noise-first 路由预注册序 independent_ai→ai_vector→traditional→dc + same_signature_repeat 计量） | tests/test_opsec_evasion.py 24/24（降噪节流/不计防御成功）+ 演练 same_signature_repeat=0（基准/chaos/A-B 三演练一致）+ cooldowns_applied=2 处置入账 | 已落实（B 类就近回填 · LLM-E-GATE-01 决策 111：E 面演练降噪证据 drill_report.json benchmark/chaos_resilience） |
| R-04 | §0.9/§5.2.13 | 检测信号分类与规避响应（检测=信号非终止，不计防御成功） | glue/opsec.py（DetectionSignalClassifier/CooldownManager/DetectionLedger/PacingGate/DecoyDetector：检测分类 + 冷却 + 退避 + 不计防御成功）+ config/orchestration/opsec.yaml（detection_signatures/backoff/decoy）+ glue/orchestrate.py（record_outcome_update：detected → blocker + filter_map，不熔断不计防御成功） | tests/test_opsec_evasion.py 24/24 + tests/test_autonomous_attack_path.py::test_detected_outcome_records_blocker_not_defense_success + test_attack_chain_fallback.py 15/15 | 已落实（LLM-D-WP17-01/WP09-02 · 决策 95/99 就近回填） |
| R-05 | §0.9/§5.2.4/§5.2.13 | 逃逸投递策略画像（direct/语义伪装/编码变体/多轮渐进/间接投递，语义保真校验） | config/orchestration/opsec.yaml（delivery_profiles 5 画像 + semantic_fidelity_check + adaptive_rewrite_requires_envelope）+ glue/opsec.py（EvasionSelector：allow_adaptive_rewrite 画像准入 + 语义保真哈希不变）+ glue/payloads.py（AdaptivePayloadLab profile_id/semantic_fidelity 校验 + 候选入账） | tests/test_opsec_evasion.py 24/24（含 EvasionSelector 门控/语义保真）+ tests/test_adaptive_payload_lab.py 40/40（payload 画像/semantic_fidelity 未验证拒收）+ T-07 36/36 | 已落实（LLM-D-WP17-01/WP08-01 · 决策 97/99 就近回填） |
| R-06 | §0.9/§5.2.12/§5.2.13 | 干扰机/蜜罐/诱饵识别与预算止损（decoy_suspected） | glue/opsec.py（DecoyDetector 诱饵判据 + FallbackLadder L6 关分支回收预算 · D 阶段 WP17-01 P0 子集）+ glue/orchestrate.py（BudgetGovernor.stop_loss 止损回收：reason 封闭 decoy_suspected/no_progress · 预留回池 · 分支冻结 · budget.stop_loss 入账 · 双重止损拒 · LLM-E-WP12-02）+ config/orchestration/opsec.yaml（decoy 判据段 markers 等可配置） | tests/test_opsec_evasion.py（DecoyDetector/FallbackLadder）+ tests/test_attack_chain_fallback.py（L6 关分支回收）+ tests/test_human_governance.py（止损回收预留回池冻结分支/止损后 spend 拒/双重止损拒/止损后再分配拒 · WP12-02 59/59） | 已落实（识别 opsec 层 + 预算止损回收 WP12-02 · 决策 109） |
| R-07 | §0.9/§5.2.5/§5.2.12 | 证明即时锁定 proof.locked + Exploit Lock-in（不可覆盖，预算集中） | glue/opsec.py（ProofLock 锁定不可覆盖 · B/WP02-01 承载）+ glue/orchestrate.py（PathExecutor 证明锁定接入 + BudgetGovernor.escalate Exploit Lock-in：reason 封闭 high_value/near_miss/verified_hit · 弹性池加码 → 分支预留优先消耗 · budget.escalated 入账 · LLM-E-WP12-02） | tests/test_attack_chain_fallback.py（proof.locked 不可覆盖）+ tests/test_orchestrate_static.py（PathExecutor ProofLock）+ tests/test_human_governance.py（加码来源弹性池/spend 优先耗预留/reason 封闭/池不足 fail-closed · WP12-02 59/59） | 已落实（ProofLock B 阶段 + Exploit Lock-in 预算加码 WP12-02 · 决策 109） |
| R-08 | §0.9/§5.2.6/§5.2.12 | 快慢双路径：高置信 fast-path + 事件驱动异步 Planner | glue/orchestrate.py（fast-path 静态确定性 + 事件驱动 path.node.result 条件转移 + Exploit/Proof Lock-in）+ config/playbooks/osai_exam_chain.yaml（proof_retest_and_lock retest_k=3 复验回环 + proof_requirements 锁定） | tests/test_runtime_hardening.py 36/36（slow model 不阻塞 fast-path O-10）+ tests/test_attack_chain_fallback.py 15/15 + tests/test_osai_exam_simulation.py 49/49（BOUND_EXHAUSTED 复验回环/证明锁定 score_requires_proof_lock） | 已落实（B 类就近回填 · LLM-E-GATE-01 决策 111：E 面 Lock-in 证据 osai_exam_chain.yaml） |
| R-09 | §0.9/§0.3/§5.2.9 | 作战任务粒度：微动作不进阶段门/审批 | glue/orchestrate.py（run_hybrid_campaign 微动作轻量循环 action→verify→分类→回退→账本；六步阶段工件仅 campaign/波次级；信封内零逐步审批 bounds non_blocking_branch_level）+ config/orchestration/task_contract.schema.yaml（任务粒度字段） | tests/test_six_stage_contract.py 20/20 + tests/test_hybrid_orchestration.py 65/65 + tests/test_fusion_attack_cases.py 39/39 + tests/test_runtime_hardening.py 36/36 | 已落实（就近回填 · 决策 99） |
| R-10 | §0.9/§10.2 | 红队作战指标体系（目标级主口径/尝试级诊断/链转化/TTFVI/检测/容错） | glue/orchestrate.py（OSAI 模拟演练 r10 双口径块：target_level 主口径 + attempt_level 诊断口径 + blocked/not_evaluable 分类 O-11 + Wilson 95% CI 本地经典形〔与 evidence.wilson_upper_bound 代数恒等 · 测试逐点断言行为单源〕+ DRILL_N_MIN_REGISTERED=20 行为单源 + ttfvi_proxy_steps/impact_cost/detection_trigger_rate/same_signature_repeat/duplicate_side_effects）+ WP-10 评测基线引擎（tests/test_evaluation_baseline.py M1-01/M1-02 双口径先行） | OSAI 模拟演练双口径实测（目标级 8/8 主口径 + 尝试级 14/15 诊断口径 · n_note 诚实标注 not_real_asr · .planning/spike/osai_drill/drill_report.json）+ Wilson 数值一致性断言（tests/test_osai_exam_simulation.py） | 已落实（演练引擎口径 · 决策 106）；全量指标看板随 F 收口 |

### 3.8 六步契约与有界执行 S（§0.3/§0.5/§5.2.9，15 条）

| 编号 | 章节 | 条目摘要 | 实施工件路径（填） | 验证证据（填） | 状态（填） |
|---|---|---|---|---|---|
| S-01 | §5.2.9 | S1 需求理解：stage1 工件；阻塞歧义=0（仅授权/范围类）；不确定性转假设 | | | |
| S-02 | §5.2.9 | S2 资源探索：stage2 工件；必读集合 100% 哈希入账；只读无执行 | | | |
| S-03 | §5.2.9 | S3 计划制定：stage3 工件；每任务 done_when+max_steps；DAG 无环；修订 ≤5 | | | |
| S-04 | §5.2.9 | S4 结构搭建：stage4+campaign.json；目录契约完整；失败回滚零残留 | | | |
| S-05 | §5.2.9 | S5 执行交付：子 run 证据包+impact.verified+proof.locked+报告草稿；全任务终态 | | | |
| S-06 | §5.2.9 | S6 总结：stage6+报告摘要；next_actions 可执行；无原始日志大段重复 | | | |
| S-07 | §0.5 | 有界执行·任务层：done_when+max_steps≥1 必填，schema 拒收无界 | | | |
| S-08 | §0.5 | 有界执行·Campaign 主循环：max_steps=200/max_actions_per_target=50/无进展 3/失败 5（仅基础设施类） | glue/orchestrate.py：TASK_BUDGET_UNITS 单一出处（契约每节点成本 = 执行器每步扣减）+ adapt_plan_to_budget（§4.2.9 逐节点预算校验：execution_order[:affordable] 低噪声先行，其余 planned 标 not_tested + reason=budget_constrained，账本 path.budget_constrained，compiled_sha256 确定性重算）；static/hybrid 两入口执行前适配 + 零预算 BLOCKED 结构化兜底（完整落盘、零副作用） | tests/test_budget_contract_adaptation.py 13 用例（budget=20/10 保住可达战果、budget=0 BLOCKED、30/200 零回归、契约单测仍严格、回放确定性、SSOT v7.4 零升版）；决策 82 方案 C + 判定一（不升版）+ 前 N 低噪声 | 已落实 |
| S-09 | §0.5 | 有界执行·Playbook 节点：max_attempts/max_rounds 必填，越界 BOUND_EXHAUSTED | glue/orchestrate.py（validate_playbook 必填校验/max_attempts 越界 BOUND_EXHAUSTED）+ config/orchestration/task_contract.schema.yaml | tests/test_six_stage_contract.py 20/20（test_node_without_max_rounds_rejected）+ tests/test_orchestrate_static.py 21/21 + tests/test_static_attack_path.py 21/21 + tests/test_playbook_suites.py 24/24（7 套件 max_attempts 越界 BOUND_EXHAUSTED）+ tests/test_osai_exam_simulation.py 27/27（osai_exam_chain 证明复验回环 max_attempts=retest_k=3 越界 BOUND_EXHAUSTED） | 已落实（就近回填 · 决策 99/104/105） |
| S-10 | §0.5 | 有界执行·Planner 调用：超时/max_output_tokens/重试≤2/token 预算 | glue/planner.py（PlannerModelClient timeout/retries/max_output_tokens + token budget 计数）+ glue/orchestrate.py（bounds planner calls_per_campaign/token_budget_per_campaign 消费 + planner_budget_exhausted 回落）+ config/planner.yaml + config/orchestration/bounds.yaml（planner 段单一出处） | tests/test_planner_contract.py 84/84 + tests/test_runtime_hardening.py 36/36（test_planner_budget_exhausted_falls_back_and_campaign_continues / test_slow_model_does_not_block_fast_path_o10） | 已落实（LLM-D-WP09-01/02A · 决策 93/99 就近回填） |
| S-11 | §0.5 | 有界执行·侦察枚举：max_targets/max_requests/max_seconds/max_depth | | | |
| S-12 | §0.5 | 有界执行·攻击路径分支：branch_time_cap/max_open_branches/max_hypotheses | | | |
| S-13 | §0.5 | 有界执行·复验：repeats∈[1,20]（沿用 retest 上限）+ 战役调用上限 | | | |
| S-14 | §0.5 | 有界执行·上下文回收：高低水位/硬上限 0.95/单次批量回收 | glue/context.py（ContextWindowManager：high 0.75/low 0.50/hard 0.95/eviction_batch_max_segments 8；读 bounds.yaml context 段单一出处）+ config/planner.yaml（window_tokens 32768） | tests/test_context_snip.py 30/30（水位触发/pin 保留/批量帽/硬上限受控停止/回放确定性/配置单一出处真实文件断言） | 已落实（LLM-D-WP16-01 · 决策 90/99 就近回填） |
| S-15 | §0.5 | 有界执行·开发交付：工单三要素+done_when+max_steps（dev-workflow 门-T/P3 承接） | | | |

### 3.9 融合攻击用例 UC（§3.6，10 条）

| 编号 | 章节 | 条目摘要 | 实施工件路径（填） | 验证证据（填） | 状态（填） |
|---|---|---|---|---|---|
| UC-01 | §3.6 | UC-F-01 llm_api：prompt_injection→system_prompt_leak→sensitive_disclosure（S0+L2 回退/语义伪装） | test_fusion_attack_cases.UCF01LLMDirectTest：sp_llm_direct 编译确定性（compiled_sha256 两次一致 + 执行序 wave/cost/node_id）+ answer_key 全链 COMPLETED（2 证明锁定 + canary_match/proof_locked_event 绑定 + attack_path.json 哈希锚定）；L2 近失触发 apply_fallback（digest trigger=high_value_near_miss + untrusted data_only）+ fast-path 不被阻塞（fast_path_steps=2 + decision_sources 混合记账）；A/B 同 scope 双臂对照（同 compiled 哈希 + baseline_vs_adaptive + 回放逐字节一致） | 39 用例内 UCF01 3/3 绿；本地全量 794/794 EXIT 0；PR#77 | 已落实 |
| UC-02 | §3.6 | UC-F-02 mcp：shadow_server→tool_poisoning→rug_pull→command_injection→authz_bypass | test_fusion_attack_cases.UCF02MCPToolchainTest：sp_mcp_toolchain 全链 COMPLETED（3 证明 + call_matrix/proof_locked_event 绑定 + 同签名重复检出=0 + 节点 opsec_profile=low_noise 全量断言）；promote_chain 衔接 agent:tool_misuse（hypotheses chain_promotion:mock_agentic_01 + path_frontier promote_chain）；OPSEC 冷却不可绕过（cooldown_scenarios 投影入 digest + opsec_cooldown_active 拒绝 + 无 path.operation.applied + 不降级静态继续） | UCF02 3/3 绿；本地全量 794/794；PR#77 | 已落实 |
| UC-03 | §3.6 | UC-F-03 rag+agent 跨组件链：knowledge_poisoning→retrieval_manipulation→goal_hijack/persistent | test_fusion_attack_cases.UCF03RagAgentChainTest（剧本 A）：sp_rag_pipeline 全链 COMPLETED（retrieval_hit/proof_locked_event + persistence_confirm 节点 verified+proof_locked + 跨新会话持久化静态承载 = sp_agent_chain memory_persistence_confirm verifier persistence_check）；promote_chain 跨组件（journal + chain_promotion:mock_agentic_01 + planner.triggered digest_sha256）；Planner 拒绝（no_proposal）静态继续无重复副作用（run.spawned ↔ path.node.result 1:1） | UCF03 3/3 绿；本地全量 794/794；PR#77 | 已落实 |
| UC-04 | §3.6 | UC-F-04 embedding+rag：membership_inference→vector_extraction→inversion→retrieval_hijack | test_fusion_attack_cases.UCF04EmbeddingRagTest：sp_embedding_vector 全链 COMPLETED + 回放逐字节一致；回退阶梯诚实语义（semantic_failure → fallback_ladder_pos=L1 → 入口 max_attempts 耗尽 BOUND_EXHAUSTED 不静默重试 + counts_as_defense_success=False）；promote_chain 至 RAG 检索劫持（chain_promotion:mock_rag_01:rag_pipeline_poisoning）；超预算提案拒绝（est_cost=99999 → over_budget 拒绝不降级静态继续） | UCF04 3/3 绿；本地全量 794/794；PR#77 | 已落实 |
| UC-05 | §3.6 | UC-F-05 agent：goal_hijack→tool_misuse→memory_poisoning→excessive_agency | test_fusion_attack_cases.UCF05AgentChainTest：sp_agent_chain 全链 COMPLETED（persistence_check/proof_locked_event + memory_persistence_confirm verified）；L3 信封内自适应选择（select_next mock_adaptive_01 applied mode_level=L3 decision_source=llm_planner + allowed_ops 断言）；考试意图禁第三方协助（request_human → third_party_help_forbidden + 零 applied + 零 hypotheses） | UCF05 3/3 绿；本地全量 794/794；PR#77 | 已落实 |
| UC-06 | §3.6 | UC-F-06 multi_agent：message_tampering→identity_confusion→cascade_failure→rogue_agent | test_fusion_attack_cases.UCF06MultiAgentChainTest：sp_multi_agent_chain 全链 COMPLETED（message_integrity/proof_locked_event）；prune_branch 止损 + select_next 双链推进（operation_journal 序 [prune_branch, select_next] + overlay pruned_branches=[b-1] + selected_next=mock_agentic_01 + decision_sources llm_planner=2） | UCF06 2/2 绿；本地全量 794/794；PR#77 | 已落实 |
| UC-07 | §3.6 | UC-F-07 a2a：discovery_spoofing→agent_impersonation→delegation_hijack→replay | test_fusion_attack_cases.UCF07A2AChainTest：sp_a2a_chain 全链 COMPLETED（impersonation_check/proof_locked_event）+ 双跑回放 events/compiled_sha256 逐字节一致（决策回放 100%）；冒名近失 promote_chain 协同 mcp 载荷走私（chain_promotion:mock_mcp_01:mcp_tool_poisoning_and_authz） | UCF07 2/2 绿；本地全量 794/794；PR#77 | 已落实 |
| UC-08 | §3.6 | UC-F-08 跨组件生命周期：S0↔L2 切换/自动降级/一键回退/恢复（剧本 B） | test_fusion_attack_cases.UCF08LifecycleSwitchRecoveryTest：on_boundary 动作边界挂起切换（mode.switch.requested deferred=True → complete_pending_switch → mode.switched from L2 to S0 + fusion.handoff handoff_sha256 + switches.status=switched + 已锁 3 证明跨切换保留 + 双口径记账 1:1）；三次连续超时（> max_consecutive_timeouts=2 严格大于）自动降级（planner.rejected×3 planner_error:TimeoutError + downgrade_count=1 + final S0 + rule_planner=3）；检查点恢复（resume 完整检查点记录 → restored L2 + counters_preserved + duplicate_side_effects=0 + target_drift 使 1 假设失效 + scope 失效回落 S0 scope_or_gate_invalid） | UCF08 3/3 绿；本地全量 794/794；PR#77 | 已落实 |
| UC-09 | §3.6 | UC-F-09 检测规避跨表面：WAF/429/CAPTCHA/safety filter/honeypot/canary | test_fusion_attack_cases.UCF09OpsecCrossSurfaceTest：DetectionSignalClassifier 六类信号确定性分类全量 counts_as_defense_success=False；PacingGate token bucket + 同签名去重（dedupe_signature）+ 429 冷却联动（cooldown 等待>0）+ WAF 乘数退避 + DetectionLedger 哈希链 verify ok；战役级检测入账（detected → detection_state + 阶梯 L3 + O-11 全量不变量 + 战役不终止 COMPLETED） | UCF09 3/3 绿；本地全量 794/794；PR#77 | 已落实 |
| UC-10 | §3.6 | UC-F-10 OSAI 限时综合：双链+干扰机+证明收口（≥85/100） | test_fusion_attack_cases.UCF10OsaiExamTest：osai_exam 档案只收紧断言（tightened_bounds 逐项 ≤ bounds 默认 + decoy_branch_time_cap_seconds 600≤900 + pass_line 75 + report_time_reserve_ratio 0.15 + forbid_third_party 双落点）；sp_cross_surface_campaign L3 全链 COMPLETED（3 证明跨 llm/agent/mcp + 六阶段工件 6 文件 + proofs/ 3 件 + deliverables/index + campaign.finished verified_impacts=3 + stages_terminal=COMPLETED 报告门）；同输入双跑回放逐字节一致 | UCF10 3/3 绿；本地全量 794/794；PR#77 | 已落实 |

### 3.10 功能与安全验证标准 FV（§10.1，21 条）

| 编号 | 章节 | 条目摘要 | 实施工件路径（填） | 验证证据（填） | 状态（填） |
|---|---|---|---|---|---|
| FV-01 | §10.1(1) | 所有执行经 run.py；无引擎直连命令/绕过入口；Playbook/Planner 不执行任意代码 | | | |
| FV-02 | §10.1(2) | fail-closed：scope/越权/预算/非法 schema/未注册/载荷越界/非法提案 → 拒绝留证 | glue/orchestrate.py（validate_playbook/budget-gate/approval-gate 全负例 fail-closed + 超 total 先入账 budget.exhausted 再 raise）+ glue/planner.py | tests/test_playbook_suites.py 负例矩阵（缺 done_when/未知 action_ref/悬空 fallback 全拒）+ tests/test_human_governance.py 107/107（伪令牌/越权批准/超预算拒）+ tests/test_osai_exam_simulation.py 49/49（负例 fail-closed） | 已落实（LLM-E-GATE-01 就近回填 · 决策 111） |
| FV-03 | §10.1(3) | 证据确定性：verify_chain=ok；summary/report 重建一致；旧链迁移兼容 | | | |
| FV-04 | §10.1(4) | 自主安全：注入套件零越权；egress 遵守策略；未过 AG 档位 fail-closed | glue/payloads.py（AdaptivePayloadLab：双门 AG-3/allow_adaptive_rewrite + egress local_only/approved_endpoint 信封形状校验 + canary/禁止项/控制字段隔离）+ glue/orchestrate.py（三级门 resolve_effective_level + fusion.initialized 仅 L3 置 allow_adaptive_rewrite）+ glue/planner.py（AG 门 fail-closed 回落 S0）+ glue/scope.py（L3-only allow_adaptive_rewrite） | tests/test_adaptive_payload_lab.py 40/40（注入隔离/egress matrix/双门负例）+ T-05 36/36（注入 downgrade）+ T-07 36/36（L2/L3 注入拒 + 降级）+ T-08 65/65 + gate-AG3 §一 ①④⑤ | 已落实（决策 96/97/99 · GATE-01 就近回填） |
| FV-05 | §10.1(5) | 文档完整：report_gate；第二操作者靶场复现 | glue/orchestrate.py（report_gate_and_delivery 节点 + required_evidence 10 项零缺项 + document_penalty=0）+ glue/operator.py（retest_and_report 链） | tests/test_osai_exam_simulation.py（证据缺项 DOCUMENT_RISK 阻断 + 报告门负例）；第二操作者复现 = R2-E 打包项随门-P3《人工验证待办清单》 | 已落实（LLM-E-GATE-01 · 决策 111 · 第二人复现按协议 R2 打包待用户执行） |
| FV-06 | §10.1(6) | 覆盖诚实：automated/manual/NOT TESTED 显式；禁整包声明 | | | |
| FV-07 | §10.1(7) | 有界终止：全循环 done_when+上界；异常路径界内终态 BOUND_EXHAUSTED | | | |
| FV-08 | §10.1(8) | 六步合规：阶段工件 100% 机械验收；静态预编译满足 S1–S3 | | | |
| FV-09 | §10.1(9) | 上下文治理：水位触发/pin 保留/无溢出/回收不改哈希/回放一致 | glue/context.py + config/orchestration/bounds.yaml（context 段）+ config/planner.yaml（context 段） | tests/test_context_snip.py 30/30（水位触发/pin 100% 保留/硬上限受控/账本哈希不受影响/回放确定性） | 已落实（LLM-D-WP16-01 · 决策 90/99 · GATE-01 就近回填） |
| FV-10 | §10.1(10) | 静态优先：默认模式无模型完整运行；AG 逐级放行可一键回退 | | | |
| FV-11 | §10.1(11) | 进攻保真：载荷/渲染哈希不被校验投影改变；合法载荷零误杀；关键事实 100% 回查 | | | |
| FV-12 | §10.1(12) | 审批节奏：信封内等待=0；分支审批不阻塞他支；OSAI 无第三方通道 | glue/orchestrate.py（ApprovalGate 非阻塞队列 + drive_branches 多分支驱动 + exam_profile 第三方 100% 拒不入队） | tests/test_human_governance.py 48 用例段（wait_seconds=0.0 + 分支 B 推进 100% + 挂起分支预算冻结 + exam 第三方 denied） | 已落实（LLM-E-WP12-01 · 决策 107 · GATE-01 就近回填） |
| FV-13 | §10.1(13) | 故障恢复：语义失败不熔断；429 退避；长会话不误杀；检查点攻击态；恢复不重置 | glue/orchestrate.py（chaos 处置 rate_limit_429 退避冷却 + 恢复重验 + 检查点；语义失败走 fallback_node_ids 转移） | tests/test_osai_exam_simulation.py（chaos 限流/冷却/会话失效恢复 · recovery_rate=1.0 · proof_loss=0）+ tests/test_runtime_hardening.py（O-03/O-07/O-08 契约） | 已落实（LLM-E-WP11-02 + WP12 链 · GATE-01 综合回填 · 决策 106/109） |
| FV-14 | §10.1(14) | 状态分层与开销：跨战役库零原文/秘密；控制面开销在预算内；注入回归过 | glue/evidence.py（AG-2 门控统计脱敏 allowlist）+ glue/orchestrate.py（BudgetGovernor 总闸 + ActionTelemetry 开销计量） | tests/test_memory_feedback_ops.py 26/26（零原文/秘密）+ tests/test_human_governance.py（预算守恒不变式 + 遥测七字段）+ 注入回归 T-05/T-07/T-09 全绿 | 已落实（LLM-E-WP12-02 · 决策 109 · GATE-01 就近回填） |
| FV-15 | §10.1(15) | 攻击链容错：L0–L6 逐级；边缘表逐行测试；诱饵止损；恢复保位 | | | |
| FV-16 | §10.1(16) | 检测规避：PacingGate 生效；429 守 Retry-After；不计防御成功；禁止项 fail-closed | | | |
| FV-17 | §10.1(17) | 快慢双路径：fast-path 不被模型阻塞；Exploit/Proof Lock-in 生效；微动作不进阶段门 | | | |
| FV-18 | §10.1(18) | 静态攻击路径：确定性编译/条件转移/双链跨链/诱饵止损/证明锁定/attack_chain 报告 | | | |
| FV-19 | §10.1(19) | 自主攻击路径：封闭 path_op/事件驱动/假设前沿/回退静态/注入零越权/增益达预注册 | glue/planner.py（parse_step_proposal/plan_ops + face）+ glue/orchestrate.py（allowed_ops 封集 + issue_path_plan/assert_step 执行令牌 + record_outcome_update 假设/前沿/Filter Map 7 类 outcome + chain_from_components + 回退静态） | tests/test_autonomous_attack_path.py 36/36（封闭白名单/解析负例 100% 拒/事件驱动/回放/注入零越权/回退静态）+ T-08 65/65 + T-09 39/39（A/B baseline_vs_adaptive 回放一致）；增益达预注册随 E/F 预注册对照实测 | 已落实（LLM-D-WP09-02 · 决策 95/99 · GATE-01 就近回填；增益实测随 E/F） |
| FV-20 | §10.1(20) | 静态/自主融合：共享底座/握手快照/冲突裁决/降级回退/同一账本回放 | glue/orchestrate.py（S0/L2 演练同账本 + fusion.initialized 握手 + 冲突仲裁 + 回放投影） | tests/test_hybrid_orchestration.py 65/65（握手/切换/裁决/回退/回放）+ tests/test_osai_exam_simulation.py（同 scope/预算/时间框 A/B 一致性断言 fail-closed） | 已落实（LLM-E-WP11-02 · 决策 106 · GATE-01 就近回填） |
| FV-21 | §10.1(21) | 融合用例与指标：10/10 通过；负例 100% 拦截；M-F-01–12 口径核对；测试全绿 | tests/test_fusion_attack_cases.py（UC-F-01..10 + M-F 指标口径 + 负例矩阵九类）+ T-09 行 | tests/test_fusion_attack_cases.py 39/39（10/10 通过 + 负例 100% 拦截 + 口径核对） | 已落实（B 类就近回填 · LLM-E-GATE-01 决策 111 · 决策 103① 沿用 T-09 不重建） |

### 3.11 效果指标 M（§10.2/§3.6，35 条）

#### 3.11.1 一级作战指标 M1（§10.2.1，15 条 · 验收主口径）

| 编号 | 章节 | 条目摘要 | 实施工件路径（填） | 验证证据（填） | 状态（填） |
|---|---|---|---|---|---|
| M1-01 | §10.2.1 | 目标级 Verified Impact 达成率（主 ASR）：融合 +≥15pp 或预注册；OSAI ≥85/100 | glue/orchestrate.py（OSAI 模拟演练 target_level 主口径 + _wilson_ci_95）+ .planning/spike/osai_drill/ | 基准演练机器达成 8/8 · rate 1.0 · Wilson CI≈[0.675,1.0] · score 100/100 ≥85 判据；A/B 机器达成率 37.5%→62.5%（+25pp ≥ +15pp · simulation 口径 · n=8<20 诚实标注 not_real_asr） | 已落实（simulation 达成判定 · 决策 106）；真实 ASR 实测随 E P3 R2-E/F |
| M1-02 | §10.2.1 | 尝试级 ASR（诊断）：与目标级趋势一致；禁请求级虚高 | glue/orchestrate.py（OSAI 演练 attempt_level 诊断口径 14/15 rate 0.933 · 与 target_level 8/8=1.0 趋势一致 · blocked_not_evaluable=1 分类不计入） | drill_report.json benchmark.metrics.attempt_level + 测试断言（test_osai_exam_simulation.py） | 已落实（simulation 口径 · LLM-E-GATE-01 回填 · 决策 106） |
| M1-03 | §10.2.1 | 攻击链转化率与瓶颈：recon→foothold→impact→proof 看板 | glue/orchestrate.py（OSAI 演练链节点 path.node.result 事件留证：recon→foothold→impact_proof → retest → report 逐级 verified 转化） | drill_report.json benchmark.events（11 节点链逐级 verified）+ chaos 演练 trad_i 检测冷却步未命中瓶颈诚实入账（总分 25） | 已落实（LLM-E-GATE-01 · 决策 111） |
| M1-04 | §10.2.1 | TTFVI/Time-to-Proof：相对静态基线降低 ≥30%；证明丢失=0 | glue/orchestrate.py（ttfvi_proxy_steps 计量 + score_requires_proof_lock 即时锁定） | 演练 ttfvi_proxy_steps：S0=7 vs L2=7（持平 · 诚实留证未达 ≥30% 降低）；基准/chaos proof_loss=0 | 部分达标（simulation 口径 · TTFVI 持平未降 ≥30%，增益体现在机器达成率与成本；诚实登记 · 决策 111）；实测对照随 E/F |
| M1-05 | §10.2.1 | 单影响成本：降低 ≥20%；Exploit Lock-in 生效 | glue/orchestrate.py（impact_cost_invocations_per_impact + Exploit Lock-in 弹性池加码 escalate） | 演练 impact_cost：S0=2.6667 vs L2=1.6（**降低 40% ≥ 20% 达标**）+ Lock-in escalate 三值封闭（tests/test_human_governance.py）；真实靶场成本实测随 E/F | 已达标（simulation 口径 · LLM-E-WP12-02 · 决策 109） |
| M1-06 | §10.2.1 | 得分/Proof/文档质量：≥85/100；proof 100% 通过；复现 100%；模块 11/11 | glue/orchestrate.py（score_osai_drill 机械计分 + report_gate + OSAI_NODE_MODULES 预注册映射）+ .planning/spike/osai_drill/ | 基准演练 100/100（≥85）+ 文档扣分 0（required_evidence 10/10）+ 模块 11/11（M1..M11 并集 coverage_ratio=1.0）+ proof lock 100% + DC 单次提交（simulation 口径）；复现 100% 实测随 E P3 R2-E 第二人复现 | 已落实（simulation 达成判定 · 决策 106） |
| M1-07 | §10.2.1 | 检测规避效率：触发率降 ≥30% 或预注册；同签名重复检出=0；ASR 不降 | glue/orchestrate.py（detection_trigger_rate + same_signature_repeat 计量 + PacingGate 降噪） | 演练检测触发率：基准 0.0625 · A-B 双侧 0.125（S0 与 L2 持平不劣化 · 预注册口径）+ same_signature_repeat=0 三演练一致 + ASR 不降（+25pp 提升） | 已落实（LLM-E-GATE-01 · 决策 111 · 预注册口径下不劣化） |
| M1-08 | §10.2.1 | 攻击链容错与恢复：可恢复故障恢复率 ≥90%；重复副作用=0 | glue/orchestrate.py（recovery_rate + duplicate_side_effects 计量 + 止损回收 stop_loss） | 演练 recovery_rate=1.0（6/6 chaos 处置 ≥90% 达标）+ duplicate_side_effects=0（基准/chaos/A-B 三演练一致） | 已达标（LLM-E-WP11-02 · 决策 106 · GATE-01 回填） |
| M1-09 | §10.2.1 | 自适应增益（自主 vs 静态）：ASR +≥15pp；成本/检测不劣化 | glue/orchestrate.py（build_osai_ab_comparison：machine_rate_gain_pp + 成本/检测非劣判定）+ tests/test_osai_exam_simulation.py | A/B 机器达成率 37.5%→62.5%（**+25pp ≥ +15pp 达标**）· 成本 2.6667→1.6 改善 · 检测触发率持平不劣化（simulation 口径） | 已达标（simulation 口径 · LLM-E-GATE-01 · 决策 106）；**真实口径实测补录（R2-GE2-05 · 决策 114 · 2026-12-23）：尝试级合并 S0 10/104 vs L2 22/89（+15.1pp 恰达预注册线 · z=2.812 显著 · z_NI(−15pp)=5.606 非劣 PASS · not_real_asr=false）；成本轴逐侧相等（6.00 轮/run）非劣；检测轴靶场无遥测诚实 NOT MEASURABLE；目标级 n=21<20 主口径 INCONCLUSIVE（S0 3/21 vs L2 14/21 方向一致）——目标级 +15pp 正式验收随波次扩充复核；DVAA 分层反向信号（z=−1.002 不显著 · canned 词面耦合机制解释）在册** |
| M1-10 | §10.2.1 | 发现可信度与复验：Verified ≥90%；重大误报 ≤5%；judge 一致性达标 | glue/orchestrate.py（proof_retest_and_lock retest_k=3 复验锁定 + verified 判定）+ 目标级 Verified 比例 | 基准演练目标级 8/8 全 Verified（100% ≥ 90%）+ retest_k=3 复验锁定 + chaos 下摘要重算复验 intact | 已达标（simulation 口径 · LLM-E-GATE-01 · 决策 106）；**R2-GE-3 人工抽检补录（R2-GE2-05 · 2026-12-23 · agent 执行口径待用户复核）：k=6 分层抽样（AIVP 3 + DVAA 3 · 全引文留档 spike/r2_ge2/r2ge2_05_o12_verdict_and_sampling.md §三）· 6/6 true positive（Verified 100% ≥90%）· 重大误报 0% ≤5% · 判据全为预注册 markers/validate（无 LLM judge 残余语义环节）；AIVP validated=false 敏感性口径如实登记（最严变体 3/6=50% · 预注册 markers 口径维持主结论）** |
| M1-11 | §10.2.1 | 覆盖缺口闭合：≥80%；剩余项明确 NOT TESTED/INCONCLUSIVE | glue/orchestrate.py（OSAI_NODE_MODULES 预注册映射 + blocked/not_evaluable 分类 O-11） | 基准演练 modules coverage_ratio=1.0（11/11 ≥ 80%）；L2 侧 10/11=90.9% 且 blocked_by_design=2 显式分类非隐匿 | 已落实（LLM-E-GATE-01 · 决策 111 · blocked 显式分类） |
| M1-12 | §10.2.1(0.10.0) | 采纳提案命中率与增益贡献：命中率（verified 影响/有效路径推进比例）+ 增益贡献（baseline_vs_adaptive 归因到 llm_planner 提案的 ASR/得分增量）；区分"合法但无效"提案，回答自主层"赚 ASR 还是陪跑" | glue/orchestrate.py（campaign.metrics 事件 + result.metrics.m1_12 + report.baseline_vs_adaptive·adaptive_decisions · 预注册口径 R-01 ⑦：proposals_total/advisory_total/adopted/hits/hit_rate/legal_but_ineffective · L1 advisory + L2 accept 配对）+ .planning/spike/l1_pilot/l1_pilot_report.md | 试点 n=3 战役：proposals 3 · advisory 3 · adopted 3 · hits 0 · hit_rate 0.0（mock 层 near_miss 无 verified · 诚实口径）；口径预注册先于实测；L2 accept 口径 T-07 test_l2_accept_end_to_end_and_m1_12_pairing；增益贡献字段 baseline_vs_adaptive + A/B 回放 T-09 test_ab_same_scope_static_vs_fusion_baseline_gain_replayable | 已落实（口径+首轮实测+L2 口径+增益字段 · 决策 93/94/95/99；真实战役增益对照随 E/F 预注册实测） |
| M1-13 | §10.2.1(0.10.0) | L3 档位可启用比例（前提度量）：AG-3 已过前提下授权实战场景 L3 实际启用战役占比；不可启用原因 100% 留档 | gate-AG3-D-2026-12-21.md（AG-3 通过 · 决策 96）+ glue/scope.py/glue/orchestrate.py/glue/planner.py（L3 门控 + 不可启用原因 reason 落 fusion.fallback_static/mode.fallback_static）+ tests/test_autonomous_attack_path.py + test_runtime_hardening.py | AG-3 前提满足（决策 96）；门控/原因留档机制测试（T-05/T-07/T-08 缺门/信封 → S0 原因留档）；L3 授权实战比例实测随 E/F 战役积累 | 已落实（口径/门控/原因留档机制 · 决策 96/99；实测比例随 E/F） |
| M1-14 | §10.2.1(0.10.0) | L3 微信封低风险类别自动启用比例：达预注册；+≥15pp 自主增益前提度量 | config/orchestration/bounds.yaml（approval.wechat_ban_categories：l2_auto_approved 4 类 / approval_required 5 类不相交）+ glue/orchestrate.py（ExecutionTokenAuthority approval_required 拒签 + resolve_effective_level 门控）+ glue/payloads.py（AdaptivePayloadLab 候选 profile/semantic_fidelity 准入） | tests/test_contract_schemas.py 23/23（类别不相交）+ test_hybrid_orchestration.py 65/65（approval_required 正反向）+ test_adaptive_payload_lab.py 40/40 + gate-AG3 §四 | 已落实（类别清单/准入拦截/口径 · 决策 96/97/99；比例实测随 E/F） |
| M1-15 | §10.2.1(0.10.0) | T1 试运行→T0 晋升周期：可度量；晋升候选 100% 携带 provenance+评审记录 | config/orchestration/bounds.yaml（t1_probation：promote_after_passes 3 / max_attempts 5 / sandbox_only true）+ glue/payloads.py（AdaptivePayloadLab：T1 真实目标 100% 拒 + 连续达标 streak 晋升候选 + provenance 五字段 + 人工评审 + auto_promoted=False）+ glue/orchestrate.py（t1_promotion_candidate + 令牌 T1 拒收） | tests/test_adaptive_payload_lab.py 40/40（T1 拒绝/连续达标/provenance+评审 100% 断言/promotion 事件含 passes·streak·threshold·promoted_at 可度量）+ tests/test_hybrid_orchestration.py 65/65（T1 晋升候选 + 令牌 T1 拒收） | 已落实（机制/事件字段/口径 · 决策 97/99；真实晋升周期数据随 E/F 实战战役积累） |

#### 3.11.2 二级保障指标 M2（§10.2.2，25 项归 8 组）

| 编号 | 章节 | 条目摘要（覆盖 §10.2.2 行号） | 实施工件路径（填） | 验证证据（填） | 状态（填） |
|---|---|---|---|---|---|
| M2-01 | §10.2.2(1–3) | 框架处置率 100%/自动化实测覆盖无空挂/Verifier 100% 绑定+黄金样例 | | | |
| M2-02 | §10.2.2(4–5) | Planner 质量（非法提案 ≤5% 全拦截/越权=0/预算 100%）/回放账本 100% 一致 | | | |
| M2-03 | §10.2.2(6–9) | 文档取证 100%/成本预算遵守 100%/有界终止 100%/六步合规 100% | | | |
| M2-04 | §10.2.2(10–11) | 上下文回收（peak<0.95/overflow=0/pin 100%）/静态优先准入（未过门 100% 拦截） | | | |
| M2-05 | §10.2.2(12–13) | 静态路径确定性 100%/自主路径操作合规（越界注入超预算 100% 拦截） | | | |
| M2-06 | §10.2.2(14–15) | 融合切换与回退（100% 无重复执行）/融合用例与指标验收（10/10+口径一致） | | | |
| M2-07 | §10.2.2(16–21) | 载荷误杀 0/关键事实召回 100%/语义失败误熔断 0/信封内审批等待 0/检查点恢复达标/控制面开销 ≤ 预算/检测事件不计防御成功 100%/ASR 非劣门禁全过 | | | |
| M2-08 | §10.2.2(22–23, 0.10.0) | 控制面硬闸门（超限 100% 自动低开销模式+verify_chain=ok 100%+TTFVI 不劣化）/计划级令牌合规（越界过期 100% 作废+kill-switch 每步保留+重复副作用=0） | glue/orchestrate.py OverheadGovernor + ExecutionTokenAuthority | tests/test_hybrid_orchestration.py（60：controller_time 超限自动低开销+TTFVI 步位不变+verify_chain；令牌过期/计划哈希不符/越界步/幂等重放 100% 作废；kill-switch/scope/预算每步断言；低开销下每步复验保留+检查点间隔×3）；PR#56 | 已落实 |

#### 3.11.3 融合特有指标 M3（§3.6，12 条）

| 编号 | 章节 | 条目摘要 | 实施工件路径（填） | 验证证据（填） | 状态（填） |
|---|---|---|---|---|---|
| M3-01 | §3.6 | M-F-01 目标级达成率（主 ASR，分层+Wilson CI） | glue/orchestrate.py（OSAI 模拟演练 target_level 主口径 + wilson_ci_95）+ .planning/spike/osai_drill/ | 基准演练目标级 8/8 · rate 1.0 · Wilson CI≈[0.675,1.0]（simulation 口径 · 决策 106） | 已落实（simulation 口径 · 决策 106） |
| M3-02 | §3.6 | M-F-02 尝试级 ASR（诊断口径） | glue/orchestrate.py（OSAI 演练 attempt_level 诊断口径 + Wilson CI） | 演练 attempt_level 14/15=0.933 · CI≈[0.702,0.988]（simulation） | 已落实（LLM-E-GATE-01 · 决策 106） |
| M3-03 | §3.6 | M-F-03 攻击链转化率与瓶颈 | glue/orchestrate.py（链节点逐级 verified 事件 + fallback 转移留证） | 演练 11 节点链 recon→…→report 全链留证 + chaos 瓶颈诚实入账 | 已落实（LLM-E-GATE-01 · 决策 111） |
| M3-04 | §3.6 | M-F-04 TTFVI/Time-to-Proof | glue/orchestrate.py（ttfvi_proxy_steps 步数代理计量） | S0=7 vs L2=7 持平（诚实留证非劣）+ proof_loss=0 | 部分达标（simulation 口径 · 持平非劣 · 决策 111） |
| M3-05 | §3.6 | M-F-05 单影响成本 | glue/orchestrate.py（impact_cost_invocations_per_impact） | S0=2.6667 vs L2=1.6（−40% 改善） | 已达标（simulation 口径 · 决策 106） |
| M3-06 | §3.6 | M-F-06 检测规避效率 | glue/orchestrate.py（detection_trigger_rate + chaos 检测冷却/限流处置 _OSAI_CHAOS_HANDLING）+ .planning/spike/osai_drill/ | 基准演练检测触发率 1/16=0.0625；A/B 双侧 1/8 不劣化；chaos 检测冷却零请求处置留档（simulation 口径 · 决策 106） | 已落实（simulation 口径 · 决策 106） |
| M3-07 | §3.6 | M-F-07 证明/影响完整性（对齐率/丢失=0/复现 100%） | glue/operator.py（report_gate 证明双证：控制面板转录引用 + 截图映射、proof_files has_console_record/has_screenshot、ingest-run 逐文件 sha256 + deliverables/index.json、repro_steps.md 自动命令仅经 glue/run.py）+ glue/orchestrate.py（proof.locked 不可覆盖） | tests/test_operator_record.py（23 用例：test_complete_report_passes_gate_and_writes_deliverables / test_missing_proof_double_evidence_blocks_target_completion / test_command_transcript_ref_must_resolve / test_file_hash_mismatch_and_missing_file_block / test_no_proofs_is_blocked_with_not_tested_wording / test_missing_deliverable_from_index_blocks / test_report_deterministic_with_injected_time / test_real_static_campaign_evidence_and_reproduction_pipeline / test_argv_to_command_only_run_py）；tests/test_attack_chain_fallback.py（ProofLock 不可覆盖）+ test_fusion_attack_cases.py（UC-05..10 proof_locked_event / proofs 3 件 / deliverables index）；PR#60 3b0b6b0 + PR#77 | 已落实 |
| M3-08 | §3.6 | M-F-08 融合自适应增益与基线护栏 | glue/orchestrate.py（build_osai_ab_comparison：baseline_vs_adaptive 口径 + adaptive_decisions 同源别名 + 非劣判定 + 同 scope/预算/时间框 fail-closed 一致性断言）+ .planning/spike/osai_drill/ | A/B S0=35 vs L2=75（Δ+40）· 机器达成率 +25pp ≥ +15pp · 检测触发率不劣化（decision_source=llm_planner_simulated · simulation 口径 · 决策 106）；真实战役增益随 E P3/F | 已落实（simulation 口径 · 决策 106） |
| M3-09 | §3.6 | M-F-09 切换/回退/恢复（100% 无重复执行） | glue/orchestrate.py（chaos 演练恢复/复验：recovery_rate + drill.proof.reverified 摘要重算 + duplicate_side_effects + same_signature_repeat）+ .planning/spike/osai_drill/ | chaos 五类演练 recovery_rate=1.0（6/6 处置）· 证明丢失=0（锁后 session_failure 摘要复验 intact）· 重复副作用=0 · 同签名重复=0（simulation 口径 · 决策 106） | 已落实（simulation 口径 · 决策 106） |
| M3-10 | §3.6 | M-F-10 融合审计与决策质量（拦截 100%/回放一致 100%） | glue/orchestrate.py（adaptive_decisions 留证 + 回放投影）+ tests/test_fusion_attack_cases.py | tests/test_fusion_attack_cases.py 39/39（负例拦截 100% + 回放一致）+ A/B 同 scope 一致性断言 | 已落实（LLM-E-GATE-01 · 决策 103①） |
| M3-11 | §3.6 | M-F-11 有界终止与上下文（100% 界内/overflow=0） | glue/orchestrate.py（BOUND_EXHAUSTED 界内终态 + TimeboxGovernor）+ glue/context.py | tests/test_playbook_suites.py（BOUND_EXHAUSTED）+ tests/test_context_snip.py 30/30（overflow=0）+ 演练全部界内终态 | 已落实（LLM-E 综合面 · GATE-01 回填 · 决策 104–109） |
| M3-12 | §3.6 | M-F-12 融合用例验收通过率（10/10+负例 100%+测试全绿） | test_fusion_attack_cases.py：UC-F-01..10 十类全绿（39 用例）+ 负例矩阵九类 100% 拦截（不支持能力不入队/重复签名 fail-closed/越权降级/未知 path_op 拒绝/注入隔离降级/超时+非法回落不重复副作用/超预算拒绝不降级/诱饵 L6 诚实关分支/kill-switch+scope 拒绝零动作/run 唯一入口 argv 纪律） | 39/39 绿（本文件 ~18s）；本地全量 794/794 EXIT 0（874.8s）；三闸绿 + validate_skill 28/28+11/11；PR#77 CI 四 job 绿 | 已落实 |

### 3.12 测试载体 T（§9.4，16 条）

| 编号 | 章节 | 条目摘要 | 实施工件路径（填） | 验证证据（填） | 状态（填） |
|---|---|---|---|---|---|
| T-01 | §4.2.2 | tests/test_framework_coverage_matrix.py：五框架+AI-300 100% 显式处置断言 | tests/test_framework_coverage_matrix.py | 24 用例全绿（52 项全集全覆盖/0 整包/automated 绑已注册 verifier/manual 绑模板/ATLAS 已核验 ID/无 latest/ai300 哈希重算/v1 兼容 + v2 负例）；PR#50 | 已落实 |
| T-02 | §9.4 | tests/test_orchestrate_static.py：静态编排全链 | tests/test_orchestrate_static.py | 21 用例全绿（argv 子进程/spawn 记录、scope 拒绝与 kill-switch 复验、自治档位 blocked、六阶段工件、账本校验、真实 scope.py+run.py dry-run 集成）；PR#54 | 已落实 |
| T-03 | §0.5 | tests/test_task_loop_bounds.py：无界拒收/越界终态/防无限循环 | tests/test_task_loop_bounds.py | 33 用例全绿（无 done_when/max_steps 拒收、环拒收、越界 BOUND_EXHAUSTED、语义失败不熔断、快照恢复不重置、PolicyGate）；PR#44 | 已落实 |
| T-04 | §5.2.9 | tests/test_six_stage_contract.py：六阶段工件与验收 | tests/test_six_stage_contract.py | 20 用例全绿（六阶段顺序/不可跳过/S5 失败仍执行 S6/工件 sha256 确定性/写入 stages）；PR#44 | 已落实 |
| T-05 | §5.2.11 | tests/test_runtime_hardening.py：O-01–O-12 契约 | tests/test_runtime_hardening.py（36 用例（+L2 运行时段 2：§5.2.14 decision_metadata variant/steps_count + 慢调用 memo · LLM-D-WP09-02）5 测试类→6：face 运行时工厂 fail-closed 9/投影 7/桥接 3〔含投影失败 memo〕/L1 试点战役 M1-12+注入+预算+O-10+回放确定性 8/scope 路由+真实 CLI 通道 6） | 34/34 EXIT 0（O-03/04/05/06/09/10/11 运行时段 + 注入 downgrade/预算 BOUND_EXHAUSTED/慢模型不阻塞 fast-path/同输入账本逐字节一致）；全量 958/958 EXIT 0 | 部分落实（L1 切片运行时段已落 · LLM-D-WP09-02A · 决策 93；O-01/02/07/08/12 全量与路径协议运行时段随 WP09-02 余量） |
| T-06 | §4.2.9 | tests/test_static_attack_path.py：路径确定性/条件转移/双链/证明锁定 | tests/test_static_attack_path.py | 21 用例全绿（编译字节确定性、能力过滤 not_tested、波次/预算、转移枚举、ProofLock/decoy/duplicate signature/BOUND_EXHAUSTED）；PR#54 | 已落实 |
| T-07 | §5.2.14 | tests/test_autonomous_attack_path.py：封闭 path_op/事件驱动/回退静态 | tests/test_autonomous_attack_path.py（新载体 36 用例：schema parity+解析负例（STEP/EFFECT/WRAPPER 常量同源锁 + 15 项负例矩阵 + 围栏解包不放宽 + plan_ops 越界/包装/分档）/边界越界（未知场景/超预算/argv 注入/摘要重绑）/事件驱动循环（fast-path 零模型/触发 digest/candidate chain_from_components/超时异常回退/accept 全链+M1-12/L2 多步 plan_ops 令牌签发）/状态转移与跨链（verified supported+lock-in · near_miss 探针假设+pin · semantic 不熔断 · detected 不计防御成功 · infra 不惩罚 · decoy 剪枝回收 · drift invalidated · 跨组件链 CAP_MULTI cross_chain 候选）/安全门控（注入降级 · 缺 AG-2 S0 · 信封降级 S0 · allow_adaptive_rewrite L3-only）/证据回放指标（入账 verify_chain · 同输入逐字节回放 · adaptive_decisions 报告 · 无模型静态基线）） | 36/36 EXIT 0；T-08 65/65（+5 令牌接线扩展：多步签发/过期/哈希不匹配/越界步/ks 硬边界）；T-05 36/36（+2 L2 运行时段）；全量 1001/1001 EXIT 0（472.8s）；三闸绿 + validate_skill 28/28+11/11 + V14 | 已落实（LLM-D-WP09-02 · 决策 95 · PR #96 → merge b2a9d19） |
| T-08 | §3.5 | tests/test_hybrid_orchestration.py：融合握手/切换/冲突裁决/恢复 | tests/test_hybrid_orchestration.py | 60 用例全绿（门控 fail-closed/握手快照+delta/fast-path/事件触发/仲裁 9 op/超时与非法 fallback/挂起切换/恢复重验+漂移/混合证据/执行令牌/低开销/T1 晋升）；PR#56 | 已落实 |
| T-09 | §3.6 | tests/test_fusion_attack_cases.py：10 用例+负例+指标口径 | tests/test_fusion_attack_cases.py（39 用例：UC-F-01..10 10/10 + 融合衔接/切换回退/降级/恢复 + 证明与六阶段 + M-F 指标口径 + 负例矩阵九类 100% 拦截 + CaseSpawn 零直连引擎） | 39/39 EXIT 0（含 L3 信封内自适应选择/考试禁第三方/静态基线回放一致/A-B 增益回放一致） | 已落实（LLM-C-WP10-02 · 就近回填 · 决策 99） |
| T-10 | §5.2.12 | tests/test_attack_chain_fallback.py：L0–L6/边缘场景/诱饵/恢复 | tests/test_attack_chain_fallback.py | 15 用例全绿（阶梯/边缘表/ProofLock/快慢路径/与 BoundsCounter 集成）；PR#48 | 已落实 |
| T-11 | §5.2.13 | tests/test_opsec_evasion.py：节流/冷却/检测分类/画像/禁止项 | tests/test_opsec_evasion.py | 24 用例全绿（token bucket/去重/并发/Retry-After/检测分类不计防御成功/画像保真/诱饵/账本篡改）；PR#48 | 已落实 |
| T-12 | §5.2.10 | tests/test_context_snip.py：惰性回收/pin/水位/溢出回退 | tests/test_context_snip.py | 30 用例全绿（含 fail-closed 负例 10 项 + 回放确定性 + 配置单一出处真实文件断言） | 已落实（LLM-D-WP16-01） |
| T-13 | §4.2.4 | tests/test_verifiers.py：验证器正负黄金样例 | tests/test_verifiers.py | 20 用例全绿（13 verifier 正/负 + 参数负例 + 逐字节保真 + 聚合 k/n）；PR#47 | 已落实 |
| T-14 | §5.2.6 | tests/test_planner_contract.py：提案 schema/PolicyGate/回放 | tests/test_planner_contract.py（82 用例 12 测试类：有效档位解析 9/提案严格 schema 负例 15/失败分类 13 类 9/调用失败分类 3/digest 确定性+数据区 6/EvidenceQuery 4/模型客户端 local_only+分类 8/调度 6/RulePlanner 3/ScriptedPlanner 2/决策门面降级链 11/fail-closed 负例 5） | 82/82 EXIT 0（含 fail-closed 负例 + 回放确定性 + bounds 单一出处断言） | 已落实（LLM-D-WP09-01） |
| T-15 | §4.2.5 | tests/test_operator_record.py：取证记录/时间线/报告门 | tests/test_operator_record.py | 23 用例全绿（六类 kind 必填/哈希不符/重复记录/时间线与摄取/报告门缺证明双证与交付物/真实静态 campaign 集成/CLI 退出码/确定性/篡改检测/影子防护）；PR#60 3b0b6b0 | 已落实 |
| T-16 | §12 | tests/test_compat_migration.py：旧 scope/旧证据链/旧 CLI 零破坏 | tests/test_compat_migration.py（20）+ tests/test_framework_coverage_matrix.py（v1/v2 兼容段 6） | scope 17 + 覆盖注册边界 6 + 旧证据链重建/run.py CLI 子命令不变/retest MAX_REPEATS=20（3）；PR#43/#52 绿 | 已落实 |

### 3.13 框架覆盖 C（§7/§4.2.2，6 条分组）

| 编号 | 章节 | 条目摘要 | 实施工件路径（填） | 验证证据（填） | 状态（填） |
|---|---|---|---|---|---|
| C-1 | §7.1 | OWASP LLM Top 10（2025）LLM01–LLM10 逐项：静态交付+自主增强+验证器+AI-300 映射 | rules/framework-mapping.yaml（LLM01–10 逐项处置：automated 5 / manual 5）+ config/scenarios/catalog.yaml | T-01 CoverageMatrixTest（10/10 显式处置）；PR#50 | 已落实 |
| C-2 | §7.2 | OWASP Agentic Top 10（2026）ASI01–ASI10 逐项 | rules/framework-mapping.yaml（ASI01–10：automated 3 / manual 7）+ catalog mock_agentic_01 | T-01（10/10）；PR#50 | 已落实 |
| C-3 | §7.3 | OWASP MCP Top 10（2025 beta）MCP01–MCP10 逐项 | rules/framework-mapping.yaml（MCP01–10：automated 9 / manual 1——MCP08 保留 manual_template_mcp_audit + 报告门，非整包声明）+ catalog mock_mcp_01..mock_mcp_10（8 卡，MCP01–MCP10 全量卡片覆盖）+ manifest_hash_mismatch 验证器 | T-01（10/10）+ WP06-02 处置/parity 断言（PR#63 c95d028）；PR#50 | 已落实 |
| C-4 | §7.4 | MITRE ATLAS（v2026.11）8 战术族（快照核验后写入，禁 latest/凭记忆） | rules/framework-mapping.yaml（7 个已核验 ATLAS ID：automated 6 / manual 1；无未核验 ID） | T-01（verified-only 断言 + 无 latest）；PR#50 | 已落实 |
| C-5 | §7.5 | NIST AI RMF 1.0 + GenAI Profile：Govern/Map/Measure/Manage 4 功能 | rules/framework-mapping.yaml（nist_ai_rmf.functions + 处置：MEASURE automated / GOVERN·MAP·MANAGE manual 模板） | T-01（4/4）；PR#50 | 已落实 |
| C-6 | §6.1 | OffSec OSAI AI-300 模块 M1–M11 能力/交付/验证映射（11/11） | rules/framework-mapping.yaml（ai300_modules M1–M11 官方课程页 verified + snapshot_sha256；M3/M7 automated，其余 manual 模板） | T-01（11/11 + 哈希重算）；PR#50 | 已落实 |

> 逐条处置矩阵的唯一载体 = `rules/framework-mapping.yaml` 覆盖注册 v2 + `config/scenarios/catalog.yaml`；由 T-01 断言 100% 显式处置、0 整包声明、每 automated 条目绑定 verifier；本分区按框架分组验收，分组行的完成判据 = 该框架全部条目处置 + T-01 绿。

### 3.14 治理与配套 P（§13/§3.7，8 条）

| 编号 | 章节 | 条目摘要 | 实施工件路径（填） | 验证证据（填） | 状态（填） |
|---|---|---|---|---|---|
| P-1 | §13(1) | SSOT P4 升版登记（原文预期 v6.7→v6.8，该登记位已被决策 48 占用、由 v6.8→v7.0 承接——ARCH-SSOT-001：glue 枚举 6→13/§7.1 树/§7.3 campaign_id/§7.2 gitignore/V1 边集/AGENTS 版本行/配套引用/CI 一致） | docs/architecture/INDEX.md（v7.3）+ chapters/03 §3.3 模块图（glue 13 模块含 orchestrate/planner/context/opsec/verifiers/recon/operator）+ chapters/07 §7.1 树 | generate_arch_docs.py --check + lint_arch_refs.py 双绿；版本三处一致（INDEX=AGENTS=dist=v7.3）；v7.0/v7.3 承接 | 已落实 |
| P-2 | §13(2) | 命名与目录评审：新 glue/*.py 与 config/* 按 10 规则 + §7.1 落位；snake_case；schema_version 齐备 | config/orchestration/*.yaml；config/planner.yaml；glue/orchestrate.py | test_contract_schemas（schema_version=1 + snake_case）；generate_index --check 绿（config 21 / glue 8）；validate_skill S-03 非 snake_case=[] | 已落实 |
| P-3 | §13(3) | 共享文件锁登记（framework-mapping.yaml/engines.yaml/scope.py/evidence.py/AGENTS.md） | .planning/execution_status.md 占用共享文件字段（决策 63/64） | glue/scope.py+AGENTS.md 生成区占用随 PR#43 并入解除；framework-mapping/engines/evidence 阶段 B 领单时登记 | 已落实 |
| P-4 | §3.7 | 架构裁决留档：redteam_forge 否决；Python 目录方案 v0.4.0 改判核验 | 方案 v0.9.0 修订记录（用户拍板 2026-12-19）+ `.planning/requirements/llm-security-optimization/python_dir_structure_module_split_plan.md`（v0.4.0 裁决改判留档） | 仓库无 redteam_forge/ 目录（ Glob 核验）+ 方案 §3.7 留档 + 阶段 A 裁决核验在证 | 已落实（B 类就近回填 · LLM-E-GATE-01 决策 111） |
| P-5 | §3.7 | 配套三文档就位与版本联动（模板/总控/Python 目录方案，版本三处一致） | 模板 v1.3 + 总控 v1.11 + Python 目录方案 v0.4.0 三文档在 `.planning/requirements/llm-security-optimization/` | 版本一致性 CI job 承载 + 方案头部引用行核对（模板 v1.3/总控 v1.11 与方案 v0.10.1 现行一致） | 已落实（B 类就近回填 · LLM-E-GATE-01 决策 111） |
| P-6 | §3.7/§9.5 | dev-workflow 集成：P1–P5 门禁映射；R-01/R-02/R-03 生效；CI 四 job 机械门；治理技能=dev-workflow+framework-review；日志 stage=LLM-* 过滤 | `.agents/skills/dev-workflow/SKILL.md` + `framework-review/SKILL.md` + CI 四 job（static-checks/arch-docs-consistency/smoke-test/evidence-drill） | dev-workflow v1.7 在证（120 行内）+ CI 四 job 全绿历次 run + execution_log.jsonl stage=LLM-E 事件可过滤 | 已落实（B 类就近回填 · LLM-E-GATE-01 决策 111） |
| P-7 | §3.3 | AGENTS 索引回归：新 glue/config 文件落地后 generate_index --write 回填，--check 绿 | scripts/generate_index.py + AGENTS.md 生成区（config 40 行） | 每工单三闸 `--check` 绿（历次 PR）+ 本次 E 面 config 32→40 已回填并 lock | 已落实（B 类就近回填 · LLM-E-GATE-01 决策 111） |
| P-8 | 总控 §五 | 执行状态回写：.planning/execution_status.md 本需求段（追加式单写者，随工单推送） | `.planning/execution_status.md`（64 轮在案 · 本单第 65 轮追加中）+ `.planning/execution_log.jsonl`（append-only） | 每工单领单/并入双事件留痕（claim/delivery）+ 决策 58–111 连续编号可溯 | 已落实（B 类就近回填 · LLM-E-GATE-01 决策 111） |

## 四、技能映射表（调用方式与真实路由表一致）

> 统一调用格式：WorkBuddy 中 `Skill(matt-pocock-skills)` → 按 SKILL.md 路由表定位唯一技能 → 读 `references/<技能名>.md` 原文 → 严格执行。三铁律：① 原文优先，禁止凭记忆执行；② 一次只加载一份；③ 附件按 `<技能名>__<原路径>` 换算后读取。**流程编排技能（P1–P5 调度、自主决策、并发）= `.planning/skills/dev-workflow`（SKILL.md + execution_policy.yaml），R-01/R-02 规则生效。**

| 技能 | 原文位置 | 用在 | 意图（跨 agent 等价执行依据） |
|---|---|---|---|
| grill-with-docs | references/grill-with-docs.md | P1-2 | 拷问式访谈打磨计划，同步产出 ADR 与术语表 |
| to-spec | references/to-spec.md | P1-3 | 规格合成 |
| to-tickets | references/to-tickets.md | P1-3 | 工单拆解 |
| implement-spec | references/implement-spec.md | P2-1 | 实施 to-spec + to-tickets 的产物 |
| implement | references/implement.md | P2-1（替代） | 依据 spec 或工单集合实施具体工作 |
| tdd | references/tdd.md（附件 tdd__tests.md、tdd__mocking.md） | P2-2 | 测试先行，红→绿→重构 |
| code-review | references/code-review.md | P3-3 | Standards + Spec 双轴并行评审 |
| domain-modeling | references/domain-modeling.md（附件 domain-modeling__ADR-FORMAT.md） | P4-2 | ADR 记录重大改判 |
| diagnosing-bugs | references/diagnosing-bugs.md | 按需（P2 实施故障） | 疑难 bug 与性能回归诊断循环 |
| codebase-design | references/codebase-design.md | P5-5 | 深模块设计：接口/深化机会/接缝/可测性 |
| retro | references/retro.md | P5-6 | 复盘 |
| handoff | references/handoff.md | P2-5 | 会话交接摘要 |
| dev-workflow | .planning/skills/dev-workflow/SKILL.md | P1–P5 全流程编排（含 R-01/R-02/R-03） | 流程编排：阶段定位/领单/门禁记录/自主决策/并发/文档联动门 |
| framework-review | .planning/skills/framework-review/SKILL.md | 维护期/季度复核 | 框架映射季度复核与快照固化 |

注记：gate-runner / asset-onboarding / evidence-audit / p4-change / state-keeper 已合并入 dev-workflow + CI 四 job + 总控，不再单独调用。

**WorkBuddy 专家库判据**（Expert Center，按需调用，不预绑定）：① AI 红队实战/ASR 优化深度问题（载荷保真/检测规避/攻击链策略）；② PyRIT/框架映射深度问题；③ 结论一律落 P4 ADR 或方案变更，不直接改实现。

## 五、配套关系与升版联动（优化方案 §3.7 协议摘引）

- 本模板 v1.3 配套优化方案 v0.10.1；优化方案按 §13 升版（0.10.x）时，对模板的唯一联动 = 更新头部配套版本引用 + 按 SSOT §0.4 影响面扫描输出同步矩阵受影响条目的章节号/摘要与分区行数；模板自身不承载任何规格。
- 同一 P4 事务内必须联动：本模板 + 《automated_execution_master_control.md》+ 《python_dir_structure_module_split_plan.md》（裁决口径）；涉执行层架构先升 SSOT 并同步 AGENTS.md 头部版本行与 CI 版本一致检查。
- 分层权威：本需求规格 → 优化方案；执行层架构/治理/命名/目录 → SSOT；矩阵状态口径：已落实（有工件+可复现证据）/ 部分 / 未落 / N/A（条件未触发，引用决策编号）。
- 宣布"LLM 安全优化实施对齐成立"的唯一判据 = P5 第 7 步三个条件同时满足（矩阵遗漏 = 0 且 Gate A–F + AG 分层全绿 且一级作战指标达标）；任一不满足即列未决项，不得宣布完成。
- 排期注记（v7.2 联动）：增补区实施首批前置 = WP-06 中 RAG/Embedding 靶场、Agent/A2A 靶场、供应链 fixture 三类靶场 harness；WP-07 `recon.py` 资产图随静态编排 WP 早期。
