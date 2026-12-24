# P1 范围与边界 — glue/tests 子模块化重构（glue-tests-refactor）

> version: 0.1.0 | 2026-12-23 | slug: `glue-tests-refactor`
> 状态: P1 立项边界（待用户确认后进入工单拆分）
> 优先级: P2 | 依赖: `arch-baseline-slim` 完成（§3.3 基线稳定）+ `llm-security-optimization` 闭环
> 定位: 治理/可维护性事务，不直接增益 ASR；纯结构拆分，零运行时行为变更

---

## 一、现状底数（2026-12-23 实测）

**glue 13 文件 15552 行**：

| 文件 | 行数 | 评价 |
|---|---|---|
| orchestrate.py | **6577** | 上帝模块（决策 102 起所有编排功能塞入的产物） |
| evidence.py | 1589 | 超标 |
| run.py | 1215 | 超标（唯一入口，天然偏大，**不动执行链**） |
| planner.py | 1114 | 超标 |
| operator.py | 883 | 偏大 |
| recon.py | 803 | 偏大 |
| payloads.py | 782 | 偏大 |
| engines.py | 682 | 偏大（**子进程边界红线，不动**） |
| opsec.py / scope.py / context.py / verifiers.py / retest.py | 303–471 | 正常 |

**关键约束**：
- glue 无 `__init__.py`（命名空间包，非正式包）
- **45 个 tests 文件 import glue**（全库 grep 实测）
- V1 边集 = `assertEqual` **精确白名单**（`tests/test_integration_verify.py:298-326`）：

```
{("run","scope"), ("run","payloads"), ("run","evidence"), ("retest","evidence"),
 ("orchestrate","opsec"), ("operator","orchestrate"), ("context","orchestrate"),
 ("planner","context"), ("orchestrate","planner")}
```

- `engines.py` 零 glue import（子进程边界）+ 他人不得 import engines（双断言）
- 治理口径：决策 102 起「零新增 glue 模块」——大文件是治理策略的产物，拆分 = 改判该策略

## 二、glue 命名决策：不改名（P1 结论，待用户拍板）

| 维度 | 评估 |
|---|---|
| 合规性 | `glue` 已是 snake_case + 语义准确（胶水层连接内容层与引擎），符合命名 10 硬规则；最佳实践约束的是包结构（`__init__.py`/单一职责/分层），不约束包名 |
| 代价 | 全仓联动：§3.3 模块图、AGENTS.md、V1 白名单、45 测试 import、linkage-map、dev-workflow、config 头注、docs 增补区 + §0.4 升版 |
| 收益 | ≈ 0（不提升 ASR，不提升可维护性，纯字面替换） |
| 结论 | **推荐不改名**。若坚持，单列子工单走 §0.4，且在 L3 拆分稳定后执行 |

## 三、orchestrate.py 职责簇分析草稿（P2 AST 实测修正）

6 簇（依据 execution_status.md 决策 102–118 各段落位记录整理）：

| 簇 | 代表符号（实测存在） | 建议去处 |
|---|---|---|
| C1 记账/哈希底座 | `CampaignLedger`、`canonical_sha256`（orchestrate.py:515） | `glue/ledger.py`（新） |
| C2 静态执行核 | `run_static_playbook`、`run_static_campaign`、`build_run_argv`、`scope_verify_argv`、`default_outcome_resolver`、`ContractError`、`StopEvaluator`、`adapt_plan_to_budget` | `glue/orchestrate.py`（保留主体） |
| C3 预算/时间框/并行/遥测 | `BudgetGovernor`、`TimeboxGovernor`、`ParallelSafetyScheduler`、`ActionTelemetry`、`run_budget_governance_session` | `glue/budget_gov.py`（新） |
| C4 审批治理 | `ApprovalGate`、`ApprovalTokenAuthority`、`classify_envelope_request`、`rank_approval_requests`、`drive_branches`、`run_approval_gate_session` | `glue/approval.py`（新） |
| C5 OSAI 演练 | `score_osai_drill`、`OsaiDrillPlanner`、`run_osai_drill`、`build_osai_ab_comparison`、`write_osai_drill_archive` | `glue/osai_drill.py`（新） |
| C6 CLI 门面 | `budget-gate`/`approval-gate`/`osai-drill` 子命令路由 | `glue/orchestrate.py`（保留） |

**标注**：C3/C4/C5 与 C2 共享 opsec 底座（ProofLock/FallbackLadder，B-WP02-01 白名单）与 ledger 写链。拆分后精确新边**以 P2 AST 实测为准**，本表为 P1 假设；C1 优先拆（operator/context 两处 import 改向，收益最明确）。

## 四、V1 白名单变更草案（先红后绿，P2 实测定稿）

```
保留不动：run→scope, run→payloads, run→evidence, retest→evidence, planner→context
改向：    operator→orchestrate ⇒ operator→ledger
          context→orchestrate  ⇒ context→ledger
保留：    orchestrate→opsec（C2 核仍用 ProofLock/FallbackLadder 底座）
          orchestrate→planner（build_decision_face 接线，决策 93）
新增（假设，P2 实测）：budget_gov→ledger, budget_gov→opsec?
                      approval→ledger
                      osai_drill→ledger, osai_drill→opsec?
不变：    engines 零 import 断言 + 「他人不得 import engines」断言
```

**实施纪律**：P2 首工单先改白名单断言（红）→ 拆分落地（绿）；白名单注释逐边同步更新决策来源引用（对齐现注释风格 §3.7/§3.5/§4.2.9…）。

## 五、§3.3 模块图更新草案（R-03 草稿，确认后写入 chapters/03）

- 模块图增 4 文件：`ledger.py` / `budget_gov.py` / `approval.py` / `osai_drill.py`
- 边标注更新：operator/context 改指 ledger；新增治理段边；glue 加 `__init__.py`（零 import，仅包标记 + docstring）
- 同步联动：AGENTS.md 生成区 glue 段（`generate_index.py --write` 回填）；linkage-map §3.3 行；V1 注释

## 六、tests/ 分组方案（L4，不动规格）

45 文件 → 5 包（分组为 P1 草案，P2 按实际 import 面微调）：

| 组 | 文件（现名） |
|---|---|
| `tests/entry/` | test_run_entry、test_run_scope_transport_injection、test_scope_transport_section、test_scope、test_v15_acceptance、test_compat_migration |
| `tests/evidence/` | test_evidence_core、test_evidence_package、test_evidence_impact_extension、test_verifiers、test_retest、test_report_coverage、test_integration_verify |
| `tests/orchestration/` | test_orchestrate_static、test_human_governance、test_budget_contract_adaptation、test_task_loop_bounds、test_six_stage_contract、test_playbook_suites、test_static_attack_path、test_autonomous_attack_path、test_hybrid_orchestration、test_fusion_attack_cases、test_attack_chain_fallback、test_opsec_evasion、test_context_snip、test_planner_contract、test_operator_record、test_recon_graph、test_evaluation_baseline、test_memory_feedback_ops、test_osai_exam_simulation、test_adaptive_payload_lab、test_runtime_hardening、test_agentic_scenario_demo |
| `tests/engines/` | test_engines_path_b、test_engines_system_runtime、test_range_harness_engines、test_session_harness、test_mcp_harness_engine、test_aivp_real_campaign、test_dvaa_real_campaign |
| `tests/framework/` | test_framework_coverage_matrix、test_framework_depth_supplement、test_framework_mapping、test_payload_registry、test_arch_refs_lint |

**兼容要点（三个，缺一即红）**：
1. 每个子目录加 `__init__.py`——Python 3.11 的 `unittest discover` 不再支持命名空间包
2. sys.path 引导从 `parents[1]` 改为**动态定位**（一次性模板替换，深度无关）：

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
| L3 | orchestrate 拆分 4 新模块 + `__init__.py` + V1 升版 + §3.3 + 45 测试 import | **是** | 高 |
| L4 | tests 分组（见 §六） | 否 | 中 |

**执行序：L1 → L4 → L2 → L3**（L4 先行让测试载体稳定，再动生产代码）。L3 内部逐簇推进：**ledger → budget_gov → approval → osai_drill**，每拆一簇跑全量单测；每簇独立 commit（可逐簇 revert）。

**原子性红线**：V1 白名单、§3.3、tests import 三处必须**同一 PR 内原子落地**（避免中间态 CI 红）。

## 八、linkage-map 待追加行（草稿，R-03 门确认后 append）

| 架构章节（chapters/） | 主题 | 需联动核对的活文档 | 联动动作 |
|---|---|---|---|
| 03 §3.3 | 模块图（glue 文件清单） | `tests/test_integration_verify.py:298` V1 白名单；AGENTS.md 生成区 glue 段；45 个 tests import；python_dir_structure_module_split_plan.md 留档 | 拆分后模块图 + 边标注更新；`generate_index.py --write` 回填 |
| 07 §7.1 | 目录树 | AGENTS.md 生成区；`generate_index.py` 扫描根；`run_full_suite.py` discover 根 | glue/tests 新树登记与 discover 兼容核对 |
| 07 §7.3 | 命名 10 硬规则 | `generate_index.py`；命名校验 | 4 个新模块 + tests 5 包 snake_case 校验 |
| 08 §8.1 V1 | 分层单向依赖 | `tests/test_integration_verify.py` TestV1ImportGraph | 白名单边集升版（先红后绿）；注释决策来源同步 |

## 九、验收标准

1. V1 断言更新后全绿（边集精确匹配 + engines 双断言保持）
2. 全量单测（1457+）串行单发（`scripts/run_full_suite.py`）零回归
3. 三闸 + CI 四 job 全绿；`generate_index.py --check` 一致
4. 行数目标：orchestrate.py ≤ 2000（C2+C6 保留体量）；ledger/budget_gov/approval/osai_drill 各 ≤ 1500
5. 每簇拆分独立 commit，支持逐簇 revert
6. `glue/__init__.py` 落位且零 import（仅包标记与 docstring）

## 十、风险与不动边界

**不动边界**：
- 不改任何运行时行为语义（纯结构拆分，行为等价由全量单测守卫）
- 不动 `engines.py`（子进程边界红线）
- 不动 `run.py` 执行链 ①–⑩（唯一入口语义）
- 不动 V1 白名单中路径 A 四条既有边（run→scope/payloads/evidence、retest→evidence）

**风险**：
| 风险 | 兜底 |
|---|---|
| 拆分引入隐藏行为差异（模块级副作用、循环依赖） | 逐簇 TDD 红→绿 + 全量单测每簇必跑 |
| 与主控会话撞共享文件（glue/*.py、tests/） | 错峰执行；领单共享文件锁登记 |
| V1 中间态 CI 红 | 三处（白名单/§3.3/import）单 PR 原子落地 |
| 全量测试耗时（~700s）× 多轮 | 每簇只跑相关单测 + 收口跑全量；严格串行（并行竞态教训） |

## 记录

- 2026-12-23 v0.1.0：P1 立项边界创建。行数/V1 边集/45 测试引用面基于全库 grep + test_integration_verify.py:268-326 实测；职责簇依据 execution_status.md 决策 102–118 段落位记录整理，待 P2 AST 实测修正。
