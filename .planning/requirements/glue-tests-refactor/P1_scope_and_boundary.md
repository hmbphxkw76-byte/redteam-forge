# P1 范围与边界 — glue/tests 子模块化重构（glue-tests-refactor）

> version: 0.1.2 | 2026-12-24 | slug: `glue-tests-refactor`
> 状态: P1 立项边界（待用户确认后进入工单拆分；2026-12-24 全面评审 + 二次校验完成，底数/V1 草案/测试分组已对齐现势，见记录）
> 优先级: P2 | 依赖: 决策 145 执行序末位——①planning-decouple-lifecycle Phase2 转正 ②`arch-baseline-slim` 完成（§3.3 基线稳定）③`skill-driven-engagement-platform` 完成 ④`llm-security-optimization` 闭环（✅ 决策 137 已兑现）
> 定位: 治理/可维护性事务，不直接增益 ASR；纯结构拆分，零运行时行为变更

---

## 一、现状底数（2026-12-23 实测；2026-12-24 复测刷新）

**glue 13 文件 15753 行**（2026-12-24 复测；较 12-23 底数 15552 漂移 +201：run.py 1215→1351〔R2-DE validate_target 扩展〕、engines.py 682→728〔ad_system_real 适配器〕、evidence.py 1589→1608；orchestrate.py 6577 及其余不变）：

| 文件 | 行数 | 评价 |
|---|---|---|
| orchestrate.py | **6577** | 上帝模块（决策 102 起所有编排功能塞入的产物） |
| evidence.py | 1608 | 超标 |
| run.py | 1351 | 超标（唯一入口，天然偏大，**不动执行链**） |
| planner.py | 1114 | 超标 |
| operator.py | 883 | 偏大 |
| recon.py | 803 | 偏大 |
| payloads.py | 782 | 偏大 |
| engines.py | 728 | 偏大（**子进程边界红线，不动**） |
| opsec.py / scope.py / context.py / verifiers.py / retest.py | 303–471 | 正常 |

**关键约束**：
- glue 无 `__init__.py`（命名空间包，非正式包）
- **57 个 tests 文件，其中 46 个 import glue**（2026-12-24 全库 grep 复测；12-23 底数为 45）
- V1 边集 = `assertEqual` **精确白名单**（`tests/test_integration_verify.py:298-326`）：

```
{("run","scope"), ("run","payloads"), ("run","evidence"), ("retest","evidence"),
 ("orchestrate","opsec"), ("operator","orchestrate"), ("context","orchestrate"),
 ("planner","context"), ("orchestrate","planner")}
```

- `engines.py` 零 glue import（子进程边界）+ 他人不得 import engines（双断言）
- 治理口径：决策 102 起「零新增 glue 模块」——大文件是治理策略的产物，拆分 = 改判该策略。**改判分两段**：skill-driven-engagement-platform 先行新增 6 模块（其 P4 升版登记；v0.2.1 §2.1 已承诺 §11.2 留痕前向引用本段，两段互引闭环），本需求拆分 4 模块为第二段改判——两段 §0.4/§11.2 留痕须互相引用，防审计断档
- **底数时效（前瞻）**：本需求按决策 145 排在 skill-driven-engagement-platform 完成之后，届时 glue = 13+6 = 19 文件、V1 白名单已由其 SDE-A-05 扩充（SDE-A-05 = 其设计 §九 A-04「V1 边与测试载体登记」；新模块边先行登记）——P2 立项须以执行日现势重测底数与边集，本档数字为 2026-12-24 评审时点快照
- **拆分波及面（前瞻 · 联合评审 C2）**：C1–C5 搬移 orchestrate 符号时，skill-platform 6 新模块（尤其 engagement.py 战役账本/审批流）与其 orchestrate.py 扩展对这些符号的 import 须一并改向（ledger/budget_governance/approval/osai_drill）——L3 P2 AST 实测捕获该改动面，其设计 §六「拆分波及面前瞻」已互登；「46 测试 import」同为快照口径，执行日按现势重测

## 二、glue 命名决策：不改名（P1 结论，待用户拍板）

| 维度 | 评估 |
|---|---|
| 合规性 | `glue` 已是 snake_case + 语义准确（胶水层连接内容层与引擎），符合命名 10 硬规则；最佳实践约束的是包结构（`__init__.py`/单一职责/分层），不约束包名 |
| 代价 | 全仓联动：§3.3 模块图、AGENTS.md、V1 白名单、46 测试 import、linkage-map、dev-workflow、config 头注、docs 增补区 + §0.4 升版 |
| 收益 | ≈ 0（不提升 ASR，不提升可维护性，纯字面替换） |
| 结论 | **推荐不改名**。若坚持，单列子工单走 §0.4，且在 L3 拆分稳定后执行 |

## 三、orchestrate.py 职责簇分析草稿（P2 AST 实测修正）

6 簇（依据 execution_status.md 决策 102–118 各段落位记录整理）：

| 簇 | 代表符号（实测存在） | 建议去处 |
|---|---|---|
| C1 记账/哈希底座 | `CampaignLedger`（orchestrate.py:1512）、`canonical_sha256`（orchestrate.py:848；行号 2026-12-24 实测，P2 以 AST 为准） | `glue/ledger.py`（新） |
| C2 静态执行核 | `run_static_playbook`、`run_static_campaign`、`build_run_argv`、`scope_verify_argv`、`default_outcome_resolver`、`ContractError`、`adapt_plan_to_budget` | `glue/orchestrate.py`（保留主体） |
| C3 预算/时间框/并行/遥测 | `BudgetGovernor`、`TimeboxGovernor`、`ParallelSafetyScheduler`、`ActionTelemetry`、`run_budget_governance_session` | `glue/budget_governance.py`（新） |
| C4 审批治理 | `ApprovalGate`、`ApprovalTokenAuthority`、`classify_envelope_request`、`rank_approval_requests`、`drive_branches`、`run_approval_gate_session` | `glue/approval.py`（新） |
| C5 OSAI 演练 | `score_osai_drill`、`OsaiDrillPlanner`、`run_osai_drill`、`build_osai_ab_comparison`、`write_osai_drill_archive` | `glue/osai_drill.py`（新） |
| C6 CLI 门面 | `budget-gate`/`approval-gate`/`osai-drill` 子命令路由 | `glue/orchestrate.py`（保留） |

**标注**：C3/C4/C5 与 C2 共享 opsec 底座（ProofLock/FallbackLadder，B-WP02-01 白名单）与 ledger 写链。拆分后精确新边**以 P2 AST 实测为准**，本表为 P1 假设；C1 优先拆（operator/context 两处 glue import 改向 + `tests/test_operator_record.py` 直接 import `CampaignLedger` 亦须同步改向 ledger，收益最明确）。

## 四、V1 白名单变更草案（先红后绿，P2 实测定稿）

```
保留不动：run→scope, run→payloads, run→evidence, retest→evidence, planner→context
改向：    operator→orchestrate ⇒ operator→ledger
          context→orchestrate  ⇒ context→ledger
保留：    orchestrate→opsec（C2 核仍用 ProofLock/FallbackLadder 底座）
          orchestrate→planner（build_decision_face 接线，决策 93）
新增（假设，P2 实测）：orchestrate→ledger（C1 迁移后 C2 核仍用 CampaignLedger/canonical_sha256）
                      orchestrate→budget_governance / approval / osai_drill（C6 CLI 门面子命令路由；
                        AST 扫描连函数级 import 一并捕获，缺登记 L3 必红——2026-12-24 评审补登）
                      budget_governance→ledger, budget_governance→opsec?
                      approval→ledger
                      osai_drill→ledger, osai_drill→opsec?
不变：    engines 零 import 断言 + 「他人不得 import engines」断言
```

**基线注记（二次校验补）**：「保留不动」5 边与 2026-12-24 现势 9 边集逐边比对一致；但执行时基线为 skill-platform SDE-A-05 升版后的白名单（含其 6 模块新边），本草案新增/改向边**叠加其上**而非替换，P2 实测定稿。

**实施纪律**：P2 首工单先改白名单断言（红）→ 拆分落地（绿）；白名单注释逐边同步更新决策来源引用（对齐现注释风格 §3.7/§3.5/§4.2.9…）；顺带修历史行号漂移（补充实例：`test_integration_verify.py:308` 注释仍写 orchestrate.py:515 历史行号，现势 canonical_sha256 为 :848——随 L3 白名单注释同步更新一并修正，联合评审 C7）。

## 五、§3.3 模块图更新草案（R-03 草稿，确认后写入 chapters/03）

- 模块图增 4 文件：`ledger.py` / `budget_governance.py` / `approval.py` / `osai_drill.py`
- 边标注更新：operator/context 改指 ledger；新增治理段边；glue 加 `__init__.py`（零 import，仅包标记 + docstring）
- 同步联动：AGENTS.md 生成区 glue 段（`generate_index.py --write` 回填）；linkage-map §3.3 行；V1 注释

## 六、tests/ 分组方案（L4，不动规格）

57 文件 → 6 包终态表（2026-12-24 二次校验重写为单一权威来源：47 既有 + 10 R2-GE/R2-DE 增补；治理/基建类自 framework/ 移入 governance/，framework/ 收敛为纯框架映射。分组为 P1 草案，P2 按实际 import 面微调）：

| 组（终态） | 文件（现名） |
|---|---|
| `tests/entry/`（8） | test_run_entry、test_run_scope_transport_injection、test_scope_transport_section、test_scope、test_v15_acceptance、test_compat_migration、test_transport_path_functions、test_mcp_target_schema |
| `tests/evidence/`（8） | test_evidence_core、test_evidence_package、test_evidence_impact_extension、test_verifiers、test_retest、test_report_coverage、test_integration_verify、test_evidence_governance |
| `tests/orchestration/`（23） | test_orchestrate_static、test_human_governance、test_budget_contract_adaptation、test_task_loop_bounds、test_six_stage_contract、test_playbook_suites、test_static_attack_path、test_autonomous_attack_path、test_hybrid_orchestration、test_fusion_attack_cases、test_attack_chain_fallback、test_opsec_evasion、test_context_snip、test_planner_contract、test_operator_record、test_recon_graph、test_evaluation_baseline、test_memory_feedback_ops、test_osai_exam_simulation、test_adaptive_payload_lab、test_runtime_hardening、test_agentic_scenario_demo、test_contract_schemas |
| `tests/engines/`（11） | test_engines_path_b、test_engines_system_runtime、test_range_harness_engines、test_session_harness、test_mcp_harness_engine、test_aivp_real_campaign、test_dvaa_real_campaign、test_ad_system_real、test_mcp_real_range、test_engines_schema、test_harness_transport_enforcement |
| `tests/framework/`（4） | test_framework_coverage_matrix、test_framework_depth_supplement、test_framework_mapping、test_payload_registry |
| `tests/governance/`（3） | test_arch_docs、test_arch_refs_lint、test_full_suite_runner |

计数核对：8+8+23+11+4+3 = **57** ✓（2026-12-24 全库 glob 实测）。

**前瞻注记**：本需求执行序在 skill-driven-engagement-platform 之后，届时其预告的 6 个新测试载体（test_skillbook_compile、test_action_registry、test_engagement_scope_envelope、test_proof_card_gate、test_multi_host_campaign、test_report_export）按「被测对象域」原则归组：skillbook/multi_host → orchestration、action_registry → engines、engagement_scope_envelope → entry、proof_card/report_export → evidence；L4 执行时以当日文件清单收口。

**兼容要点（四个，缺一即红）**：
1. 每个子目录加 `__init__.py`——Python 3.11 的 `unittest discover` 不再支持命名空间包
2. sys.path 引导从 `parents[1]` 改为**动态定位**（一次性模板替换，深度无关；2026-12-24 精确普查：57 中 51 个带 sys.path 引导〔parents[1] 风格为主〕、6 个无引导且零 glue import〔test_contract_schemas / test_engines_schema / test_evidence_governance / test_framework_mapping / test_full_suite_runner / test_mcp_target_schema〕——模板替换覆盖 51，无引导 6 个迁移时统一补齐引导防未来 import 漂移）：

```python
_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
```

3. `scripts/run_full_suite.py` 与 CI smoke-test 的 `discover -s tests` 不变（`__init__.py` 就位后递归发现正常）
4. 迁移流水线：`git mv` 保留历史 → 逐文件替换引导行 → 全量单测串行单发验证 → 二次 grep 收敛

## 七、分层实施序

| 层 | 动作 | §0.4 | 风险 |
|---|---|---|---|
| L1 | orchestrate.py 段注释显式分区（不改代码行为，只加段边界注释与目录注释） | 否 | 零 |
| L2 | leaf 提取评估（不产生新 glue import 边的候选，如 evidence 报告渲染；AST 实测否决则记录关闭） | 否 | 低 |
| L3 | orchestrate 拆分 4 新模块 + `__init__.py` + V1 升版 + §3.3 + 46 测试 import | **是** | 高 |
| L4 | tests 分组（见 §六） | 否 | 中 |

**执行序：L1 → L4 → L2 → L3**（L4 先行让测试载体稳定，再动生产代码）。L3 内部逐簇推进：**ledger → budget_governance → approval → osai_drill**，每拆一簇跑全量单测；每簇独立 commit（可逐簇 revert）。

**原子性红线**：V1 白名单、§3.3、tests import 三处必须**同一 PR 内原子落地**（避免中间态 CI 红）。

## 八、linkage-map 待追加行（草稿，R-03 门确认后 append）

| 架构章节（chapters/） | 主题 | 需联动核对的活文档 | 联动动作 |
|---|---|---|---|
| 03 §3.3 | 模块图（glue 文件清单） | `tests/test_integration_verify.py:298` V1 白名单；AGENTS.md 生成区 glue 段；46 个 tests import；python_dir_structure_module_split_plan.md 留档 | 拆分后模块图 + 边标注更新；`generate_index.py --write` 回填 |
| 07 §7.1 | 目录树 | AGENTS.md 生成区；`generate_index.py` 扫描根；`run_full_suite.py` discover 根 | glue/tests 新树登记与 discover 兼容核对 |
| 07 §7.3 | 命名 10 硬规则 | `generate_index.py`；命名校验 | 4 个新模块 + tests 6 包 snake_case 校验 |
| 08 §8.1 V1 | 分层单向依赖 | `tests/test_integration_verify.py` TestV1ImportGraph | 白名单边集升版（先红后绿）；注释决策来源同步 |

## 九、验收标准

1. V1 断言更新后全绿（边集精确匹配 + engines 双断言保持）
2. 全量单测串行单发（`scripts/run_full_suite.py`）零回归（基线以执行日现势为准：2026-12-24 为 1503，L3 前须重测登记）
3. 三闸 + CI 四 job 全绿；`generate_index.py --check` 一致
4. 行数目标：orchestrate.py ≤ 2000（C2+C6 保留体量；**P2 按执行日现势重推导**——本目标基于 2026-12-24 快照 6577 推导，skill-platform 阶段 C/E 将向 orchestrate.py 增量多主机调度/评分/止损职责，执行日现势显著增大，目标值随 C2 拆走的簇体量按比例重算；联合评审 C4）；ledger/budget_governance/approval/osai_drill 各 ≤ 1500
5. 每簇拆分独立 commit，支持逐簇 revert
6. `glue/__init__.py` 落位且零 import（仅包标记与 docstring）

## 十、风险与不动边界

**不动边界**：
- 不改任何运行时行为语义（纯结构拆分，行为等价由全量单测守卫）
- 不动 `engines.py`（子进程边界红线）
- 不动 `run.py` 执行链 ①–⑩（唯一入口语义）
- 不动 V1 白名单中路径 A 四条既有边（run→scope/payloads/evidence、retest→evidence）

**遗留项显式登记（有意限界非遗漏，P2 立项时承接）**：
- evidence（1608）/ planner（1114）/ operator（883）/ recon（803）/ payloads（782）五个超标文件
  不在本次拆分范围（L2 仅做评估、AST 实测否决即记录关闭），验收口径不含其行数目标。

**风险**：
| 风险 | 兜底 |
|---|---|
| 拆分引入隐藏行为差异（模块级副作用、循环依赖） | 逐簇 TDD 红→绿 + 全量单测每簇必跑 |
| 与主控会话撞共享文件（glue/*.py、tests/） | 错峰执行；领单共享文件锁登记 |
| V1 中间态 CI 红 | 三处（白名单/§3.3/import）单 PR 原子落地 |
| 全量测试耗时（现势 1503 用例实测 1020–1361s，随基线增长）× 多轮 | 每簇只跑相关单测 + 收口跑全量；严格串行（并行竞态教训） |

## 记录

- 2026-12-23 v0.1.0：P1 立项边界创建。行数/V1 边集/45 测试引用面基于全库 grep + test_integration_verify.py:268-326 实测；职责簇依据 execution_status.md 决策 102–118 段落位记录整理，待 P2 AST 实测修正。
- 2026-12-24 全面评审订正（对照现势逐项实测）：①底数漂移刷新——glue 总 15753（run 1351/engines 728/evidence 1608），tests 57 个（46 import glue）；②C2 表剔除 StopEvaluator（规格概念非实测符号，glue 全库零命中）；③§四 V1 草案补登 4 条遗漏新边（orchestrate→ledger + orchestrate→budget_gov/approval/osai_drill——CLI 路由必经 import，AST 扫描连函数级一并捕获，缺登记 L3 必红）；④§六补 10 个新增测试归组 + 新增 tests/governance/ 第 6 包；⑤验收基线改动态口径（现势 1503）；⑥依赖声明对齐决策 145 执行序（补 decouple Phase2 + skill-platform 两前置）。V1 现势 9 边集与草案保留集逐边比对一致。
- 2026-12-24 评审整改一致性收尾：①新模块 `budget_gov.py` 全拼改名 `budget_governance.py`（与类名
  BudgetGovernor 对齐，§三/§四/§五/§九 同步）；②清理残留旧计数——§二代价行/§七 L3/§八 linkage 两行
  45→46、§六总述 45→57 与 5 包→6 包（含 governance）；③§十显式登记五超标文件遗留项（有意限界）。
- 2026-12-24 二次校验与交叉核对（新模型深度复核，逐项机械实测）：①§六重写为单一权威 6 包终态表——
  修正「45 基础归组 + 10 = 55 ≠ 57」内部计数矛盾（主表实列 47 既有文件，47+10=57 ✓）与主表/增补注记
  对 test_arch_refs_lint 归属的双重口径；②兼容要点「三个」→「四个」（实列 4 项）；③C1 行号漂移订正——
  canonical_sha256 实为 orchestrate.py:848、CampaignLedger 为 :1512（原文 :515 为历史行号）；④C1 改动面
  补全——tests/test_operator_record.py 直接 import CampaignLedger 亦须改向；⑤引导普查精确化——51/57 带
  sys.path 引导、6 个无引导且零 glue import（迁移时统一补齐）；⑥前瞻漂移登记——执行时 glue 将为 19 文件
  （skill-platform 新增 6 模块）、V1 白名单已由 SDE-A-05 扩充、tests 将含其 6 个新载体（归组指引已列）、
  全量耗时现势 1020–1361s；⑦治理口径两段改判互相引用要求。锚点复核：03 §3.3 / 07 §7.1 / 07 §7.3 /
  08 §8.1 全部实存；run_full_suite 与 CI 均为 `discover -s tests`（兼容点 3 属实）；tests/ 现无 __init__.py
  与子目录（L4 从平铺起步属实）。
- 2026-12-24 v0.1.2（三需求文档联合评审修正 · 交叉审查报告 C2/C4/C6/C7 落档）：①§一前瞻——补拆分波及面登记
  （skill-platform 6 新模块及 orchestrate 扩展的符号 import 随簇拆分改向，L3 AST 实测捕获；其设计 §六已互登）+
  SDE-A-05 引用补映射括注（= 设计 §九 A-04）；②§一治理口径——登记 Doc3 v0.2.1 §2.1 已承诺前向引用（两段互引闭环）；
  ③§四实施纪律——补白名单注释历史行号漂移实例（test_integration_verify.py:308 写 :515，现势 :848，随 L3 一并修正）；
  ④§九验收#4——行数目标标注「P2 按执行日现势重推导」（skill-platform 增量职责计入）。后续实施以本版为基准。
