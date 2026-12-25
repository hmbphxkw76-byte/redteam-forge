# 预算契约聚合校验崩溃：变更控制改进提案（⑤）

> 版本：v1.1｜日期：2026-12-21｜状态：**已拍板执行（2026-12-21 AskUserQuestion：方案 C + 判定一不升版 + 前 N 低噪声先行；决策 82）**
> 来源：LLM-C-WP10-02 遗留坑位⑤（budget_units=20 触发 ContractError 崩溃）
> 规格出处：SSOT §4.2.9（静态路径编译/预算逐节点校验）、§0.5（有界执行）、§0.4（变更控制）；
> 需求级方案 §5.2.9（六步契约）、§13 P4（变更控制）；bounds.yaml（默认上界唯一出处）。

## 1. 根因（代码级事实链）

| 环节 | 事实 | 代码位置 |
|---|---|---|
| ① 契约生成 | `_build_task_contract` 为每个 `planned` 节点分配固定 `budget_units=10` | `glue/orchestrate.py:1230` |
| ② 契约校验 | `validate_task_contract` 校验 `sum(task.budget_units) <= goal.budget_units`，超限即错误 | `glue/orchestrate.py:326-328` |
| ③ 异常抛出 | `StageEvaluator.__init__` 收到错误 → 抛 `ContractError` | `glue/orchestrate.py:545-551` |
| ④ 触发时点 | `_build_task_contract` + `StageEvaluator` 在**执行循环之后**才调用 | static `:1479-1482` / hybrid `:3311-3313` |
| ⑤ 崩溃后果 | 战役已执行（可能已锁定 proof），但 `campaign.json` / `events.jsonl` 收尾写入未执行 → 证据包半落盘 | static `:1510-1517` / hybrid `:3411-3413` |

**核心不一致**：契约层按「全部 planned 节点 × 10」聚合校验，执行层按 `remaining_budget() = plan.budget - 10 × steps_taken` 逐步硬闸（`:3007`）。二者口径不统一：

| goal budget | 契约聚合（3 节点 × 10） | 契约判定 | 执行器可跑步数 | 实际终态 |
|---|---|---|---|---|
| 200 | 30 | PASS | 20 | 完整路径 |
| 30 | 30 | PASS | 3 | 完整路径 |
| 20 | 30 | **ContractError** | 2 | 本可诚实 BOUND_EXHAUSTED 并锁定 proof |
| 10 | 30 | **ContractError** | 1 | 本可诚实 BOUND_EXHAUSTED |

## 2. 攻击侧影响（量化）

1. **预算错配浪费已执行算力**：`goal.budget < 10 × planned_nodes` 时，战役已跑完（budget=20 跑 2 步，可拿 ≥1 verified impact/proof），但崩溃使 `campaign.json` 未落盘 → 战果无法被报告/复验消费（M-F-07 证明完整性受损）。
2. **失败模式错误**：应是 fail-closed 结构化终态（BLOCKED/BOUND_EXHAUSTED），实际是未捕获异常 → 调用方无结构化结果，自动化链路中断。
3. **证据半落盘**：`checkpoints/` / `proofs/` / `stages/` 已写，`campaign.json` / `events.jsonl` 缺失 → 证据包不自洽。

## 3. 候选方案对比（≥3）

| 维度 | A 执行前预校验 → BLOCKED | B 契约容差降级 → COMPLETED_WITH_FAILURE | **C 预算适配裁剪 + A 兜底** |
|---|---|---|---|
| 攻击成功率 | 零战果（goal=20 本可拿 impact） | 保住战果 | **保住战果，最大化可达节点** |
| 最佳实践 | fail-fast 最优 | 软化硬约束（fail-open 风险） | **fail-closed + 诚实 NOT TESTED + 单一出处** |
| SSOT 对齐 | §4.2.9「超预算拒跑」 | 违背（契约与执行不符） | **§4.2.9 第4步「逐节点校验预算，不足标 NOT TESTED 写原因」** |
| 证据完整性 | 完整（BLOCKED 落盘） | 战后记账，契约不实 | **完整（契约与执行一致）** |
| 契约单测影响 | 无 | **破坏** `test_aggregate_budget_over_goal_rejected` | 无（契约仍严格，仅输入变合法） |
| 8/8 对齐 / V4 | 无影响 | 无影响 | 无影响（默认 budget=200 不触发裁剪） |
| 确定性 | 保持 | 保持 | 保持（affordable 由 budget 确定性推导） |
| 变更面 | 小（guard + BLOCKED 骨架） | 中（StageEvaluator 容差） | 中（共享 helper + 静态/混合两入口集成） |
| 推荐度 | 次选（ASR 损失） | 不推荐 | **首选** |

## 4. 推荐方案 C（预算适配裁剪 + A 兜底）

**设计**（零编译器改动、零新文件、零 import 边变化）：

1. 引入单一出处常量 `TASK_BUDGET_UNITS = 10`（现散落于 `:1230` 与 `:3007`），消除口径漂移。
2. 在 `run_static_campaign` 与 `run_hybrid_campaign` 中，`compile_static_path` 之后、执行循环之前，插入共享 helper `adapt_plan_to_budget(plan)`：
   - `affordable = goal.budget_units // TASK_BUDGET_UNITS`
   - 若 `affordable >= len(execution_order)`：plan 不变（覆盖默认 200 全部用例，零回归）。
   - 若 `1 <= affordable < len(execution_order)`：保留 `execution_order[:affordable]`（已按 wave/cost 排序＝低噪声先行，符合 §4.2.9 波次原则），其余节点 `status=not_tested` + `reason=budget_constrained`；写账本 `path.budget_constrained`（affordable / deferred_node_ids / budget_units）；重算 `compiled_sha256`。
   - 若 `affordable == 0`：走方案 A 兜底 → `BLOCKED` + `reason=budget_contract_unmet`，零 `run.spawned`，完整落盘。
3. 结果：契约聚合 = `10 × affordable <= goal` → `StageEvaluator` 不再抛异常；执行器硬闸步数 = affordable → 裁剪后路径完整跑完；诚实 NOT TESTED 节点入报告。

**理由**：以攻击成功率为首要目标，C 保住「预算内可达战果」；对齐最佳实践（fail-fast 兜底、诚实标注、单一出处、契约与执行一致）；与 SSOT §4.2.9「逐节点预算校验、不满足标 NOT TESTED 写原因」一致，属**补齐已规定但未实现的语义**，非新语义。

## 5. 变更分级判定（待拍板）

- **判定一（推荐）**：按「实现对齐 SSOT，补齐 §4.2.9 已规定的预算逐节点校验」处理 → **不升 SSOT 版本**（v7.4 保持），仅 execution_log R-01 决策留痕 + 矩阵对应行补记。依据：编译器 `compile_static_path` 零改动、schema 零改动、bounds 零改动、验收阈值零改动。
- **判定二（保守）**：视为编排语义变更 → 走 §0.4 升版 SSOT v7.5（INDEX + chapters/11 §11.2 + AGENTS.md 头部 + dist 重生成），R-03 联动门半自动出清单+草稿→人工确认后写入，validate_skill + lint_arch_refs 双绿。

## 6. 拍板结果（2026-12-21 · 决策 82）

1. 方案选择 → **C 预算适配裁剪 + A 兜底**。
2. 变更分级 → **判定一：实现对齐，不升版**（SSOT v7.4 保持）。
3. 裁剪策略 → **前 N 个低噪声先行**（execution_order[:affordable]）。

## 6a. 原需拍板项清单（留档）

1. **方案选择**：A / B / C（推荐 C）。
2. **变更分级**：判定一（实现对齐，不升版）／判定二（SSOT v7.5 升版）。
3. 裁剪策略：保留前 N 个（低噪声先行，推荐）／按 risk_tier 保留高价值节点（ASR 更激进但偏离波次原则）。

## 7. 量化验收标准（拍板后执行）

- 新用例：`goal.budget=20` + 3 节点路径 → `status != ContractError`；`path.budget_constrained` 事件存在；`execution_order` 缩至 2；第 3 节点 `not_tested` + `reason=budget_constrained`；`campaign.json` / `events.jsonl` 存在且 `verify_chain` 可复核；≥1 verified impact 或诚实 BOUND_EXHAUSTED。
- 边界：`budget=10` → BLOCKED + zero run.spawned；`budget=30/200` → 路径不变、8/8 对齐零回归。
- 回归：`test_aggregate_budget_over_goal_rejected` 保持绿；本地全量 797+ 零回归；三闸绿；validate_skill 28/28+11/11；CI 四 job 全绿。
- 不变量：O-11 检测不计防御成功；proof.lock 语义不变；V1 边集零变化；V4 确定性保持。
