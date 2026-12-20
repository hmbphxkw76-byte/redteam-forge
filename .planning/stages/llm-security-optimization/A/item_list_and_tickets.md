# llm-security-optimization · 阶段 A（治理升版与契约）· 条目清单与工单集（P1 产出）

> 版本：v1.0｜日期：2026-12-20｜基线：SSOT v7.3（docs/architecture/INDEX.md）· 优化方案 v0.10.1 · 模板 v1.3 · 需求总控 v1.8 · dev-workflow v1.7｜HEAD：`ec16c37`（main = origin/main，工作树干净）
> 范围来源：优化方案 §9.1 工作包总表（WP-01、WP-15）+ §9.2 依赖顺序 + §9.3 Gate A + 模板 §三 矩阵待实施行。本次实施对象 = 模板 §三 全部待实施行（190 行全空）中的阶段 A 切片；其余阶段（B–F/P5）由后续波次依 §9.2 依赖顺序推进。
> 一次性确认口径：本清单经用户长文启动提示词（定稿启动 v1.0，2026-12-20，附带「对齐最佳实践、ASR 优先、尽量减少人工干预」授权）直接进入 P2；门-P1 按需求总控 §二 自动判据执行并留记录。

## 一、前置门校验

- 基线工作树干净（`git status --short --branch` = `## main...origin/main`，无变更，无 stash）。
- 三道本地闸 + 技能自校验：`generate_arch_docs.py --check` rc=0；`lint_arch_refs.py` rc=0；`generate_index.py --check` rc=0；`validate_skill.py` 28/28 PASS。
- CI 四 job 基线：见下《门-P1 记录》（启动时以 `gh run list` 快照补录）。

## 二、本阶段条目清单（阶段 A 切片）

| 条目 ID | 方案章节号 | 摘要（定位提示） | 矩阵分区 | 状态（P1 时点） |
|---|---|---|---|---|
| A-01 | §3.3 / §5.2.9 | 编排层契约文件全套：`config/orchestration/bounds.yaml`、`task_contract.schema.yaml`、`playbook.schema.yaml`、`action_catalog.yaml`、`verifiers.yaml`、`opsec.yaml`、`profiles/{osai_exam,ctf_lab,compliance}.yaml`、`config/planner.yaml`（schema_version 1、snake_case、单一出处） | WP-01 / X-08..X-14 / X-17 | 待实施 |
| A-02 | §5.1 / §12 | `glue/scope.py` 可选段 `autonomy` / `goal_contract` / `profile` 严格校验：旧 scope 零行为变化；新段 fail-closed（未知字段/非法档位/无 AG 准入声明/越权 `allow_adaptive_rewrite` 拒绝） | WP-01 / X-21 / P-1 | 待实施 |
| A-03 | §3.5 | 分层动作目录 `tier`（T0/T1/T2）字段、`controller_time` 闸门（≤5%）、微信封动作类别级预授权清单（低风险自动/高风险审批）落 `action_catalog.yaml` + `bounds.yaml` | WP-01 / X-08 / WP-15 | 待实施 |
| A-04 | §5.2.9 / §0.5 | 六步任务循环 `StageEvaluator`：S1–S6 工件严格 schema 校验、阶段不可跳过、S1–S4 失败不进 S5、S5 失败仍执行 S6、阶段工件 sha256 确定性 | WP-15 / T-04 | 待实施 |
| A-05 | §0.5 / §5.2.11 | `BoundsCounter` 硬计数器：campaign max_steps=200、max_actions_per_target=50、连续无进展 3、连续基础设施失败 5（语义失败不熔断）、Planner 调用/token 预算、复验 1..20；越界结构化终态 `BOUND_EXHAUSTED`，快照恢复不重置 | WP-15 / T-03 | 待实施 |
| A-06 | §5.2.11 O-01 / §5.2.1 | `policy_gate` 控制参数严格白名单校验（未知字段/目录外动作/T2 提案层/T1 沙箱层越真实目标/负预算/信封外目标与动作 一律拒绝） | WP-15 / WP-01 | 待实施 |
| A-07 | §9.3 | Gate A 门禁记录（契约 schema 校验通过 + 无界任务拒收 + 命名/schema_version/共享文件锁合规 + 索引检查与单测绿） | 矩阵 Gate 行 GA | 待实施 |
| A-08 | §3.3 / §0.4 | SSOT 升版登记核验：SSOT v7.0–v7.3 已登记 glue 新模块名/目录树/命名规则（P-1）；本阶段只核验不重升版 | P-1 | 已由 v7.0/v7.3 承接（核验） |
| A-09 | §7.3 / §7.1 | 命名与目录评审：新文件均 snake_case / 位于 config/orchestration 与 config/planner.yaml / glue/orchestrate.py；`schema_version: 1` 齐备；无 `redteam_forge/`、无方案外路径 | P-2 | 待实施（随工单完成） |
| A-10 | §0.4 / 总控 §九 9.4 | 共享文件锁登记：`glue/scope.py`（X-21/A-02）、`AGENTS.md` 生成区（脚本回填）、`.planning/execution_status.md`（单写者） | WP-01 / P-3 | 登记于 execution_status「占用共享文件」 |

> 备注：本阶段不触碰 `rules/framework-mapping.yaml`（覆盖注册 v2 属 WP-03 阶段 B）、`config/engines.yaml`（system 运行时属 WP-06）。冻结增补区原文零改动；本次无 §0.4 语义变更，R-03 文档联动门未触发。

## 三、工单集（三要素 + done_when / max_steps）

| 工单号 | 方案章节号 | 生产组件（落位） | 完成态判据（done_when） | 依赖 | 分支 | max_steps |
|---|---|---|---|---|---|---|
| LLM-A-WP01-01 | §3.3 / §5.2.9 / §5.1 / §12 / §3.5 | `config/orchestration/*`（8 文件）、`config/planner.yaml`、`glue/scope.py`、`tests/test_contract_schemas.py`、`tests/test_compat_migration.py` | 契约 schema 静态校验全绿（23 断言）+ 旧 scope 兼容与新段 fail-closed 断言全绿（17 断言）+ `generate_index.py --check` 绿 + 全量 unittest 零回归 + CI 四 job 绿 | 无 | `auto/LLM-A-WP01-01` | 12 |
| LLM-A-WP15-01 | §0.5 / §5.2.9 / §5.2.11 O-01 / §5.2.1 | `glue/orchestrate.py`（StageEvaluator / BoundsCounter / policy_gate / 契约加载器）、`tests/test_task_loop_bounds.py`、`tests/test_six_stage_contract.py` | 有界执行/熔断/快照恢复/PolicyGate 断言全绿 + 六阶段验收断言全绿 + 全量 unittest 零回归 + CI 四 job 绿 | LLM-A-WP01-01 | `auto/LLM-A-WP15-01` | 12 |

### 后续 frontier（不在本次会话执行）

- 阶段 A 余项：Gate A 门禁记录归档 → 阶段 A done(P3 需覆盖矩阵 GA 行回填)；随后阶段 B：WP-02（静态编排执行器 `--mode static` + 路径编译 + 融合控制器）∥ WP-03（catalog + 覆盖注册 v2）∥ WP-04（`glue/verifiers.py` + `impact.verified`）∥ WP-17 P0 子集 → WP-05/WP-06。
- 每张工单三要素齐备；矩阵 §三 三列随工单回写（本阶段涉及 WP-01/WP-15/GA/P-1/P-2/P-3/部分 X 行，回写补齐待 P3 收口逐行核验）。
