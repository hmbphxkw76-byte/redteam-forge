# execution_policy.yaml 参数参考（R-01 / R-02 / R-03）

> 单一出处：数值与开关以 `../execution_policy.yaml` 为准；本文件只解释键的语义、取值约束与调优方法，不复写数值。
> 配置缺失或解析失败 → 按 `defaults.fail_closed_fallback` 回退串行单 Agent 并保留全部门与人工确认点（fail-closed）。

## 一、公共键（`defaults`）

| 键 | 语义 | 约束 |
|---|---|---|
| `log_path` | 执行日志 JSONL 落点 | 必须位于 `.planning/` 内且父目录存在 |
| `log_format` | 日志格式 | 固定 `jsonl`（追加式） |
| `log_fields` | 日志必填字段集（唯一出处，见 `execution-log-schema.md`） | 与 `execution-log-schema.md` 字段定义一一对应 |
| `fail_closed_fallback` | 配置非法/缺失时的回退策略 | 固定 `serial_single_agent` |
| `single_writer` | 日志单写者 | 固定 `scheduler_session`（总控 §九 9.4.3 单写者协议） |

## 二、R-01 自主决策闭环（`rule_r01_autonomous_decision`）

| 键 | 语义 | 取值/约束 |
|---|---|---|
| `enabled` | 规则开关 | bool；`false` 时全部决策按原流程人工/队列处理 |
| `rule_id` | 日志规则标识 | 固定 `R-01` |
| `scope.phases` | 生效环节 | 子集于 `[P1, P2, P3, P4, P5]`；P4 不在自动拍板范围 |
| `scope.stages` | 生效阶段 | 子集于 `[A, B, C, D, E, F, P5]` |
| `scope.decision_types` | 适用决策类型 | 实施细节/路径选择/工单排序/测试策略/落点/失败恢复 |
| `trigger.*` | 触发条件 | 四项 bool；任一为 true 即触发规则检查 |
| `selection_order_ref` | 择优顺序引用 | 指向总控 §三 六条原则（只引用不复写） |
| `auto_pass_conditions.*` | 自动放行四判据 | 全部为 true 才自动执行，否则入《待拍板队列》 |
| `escalation_exceptions` | 人工豁免清单 | 总控 §四 R1/R2/R3、停机点、P5 终验宣布、共享文件冲突 |
| `max_auto_decisions_per_ticket` | 单工单自动决策上限 | 正整数；超限按 `on_limit_reached` 处置 |
| `on_limit_reached` | 超限动作 | 固定 `enqueue_pending_decision` |
| `logging.enabled` | 决策日志开关 | bool |
| `logging.events` | 决策日志事件 | 固定 `[auto_decision, escalation]` |

**调优提示**：放宽自动化 → 增加 `decision_types` 或放宽 `trigger`；收紧 → 关闭某项 `trigger` 或减少 `decision_types`。涉及方案级语义的改动只能走 P4（总控 §四 R1），不通过改本配置绕过。

## 三、R-02 多 Agent 动态并发（`rule_r02_parallel_agents`）

| 键 | 语义 | 取值/约束 |
|---|---|---|
| `enabled` | 规则开关 | bool；`false` 时恒为串行单 Agent |
| `rule_id` | 日志规则标识 | 固定 `R-02` |
| `scope.phases` | 生效环节 | 仅 `[P2]` |
| `scope.unit` | 并行单位 | 固定 `ticket`（阶段内工单，总控 §九 9.4） |
| `scope.stage_sequence_parallel` | 阶段序列并行 | 固定 `false`（方案 §9 阶段串行不变） |
| `scope.exclude_when_shared_file_locked` | 共享文件锁工单不并行 | 固定 `true` |
| `scope.require_disjoint_branches` / `require_disjoint_worktrees` | 独立分支/worktree | 固定 `true` |
| `trigger.*` | 触发条件 | `min_ready_tickets` 为正整数；其余三项 bool 且全部满足才触发 |
| `concurrency.min_agents` / `default_agents` / `max_agents` | 并发上下限与默认值 | 满足 `min_agents ≤ default_agents ≤ max_agents`；`max_agents ≤ 3`（对齐总控 §九 9.2） |
| `concurrency.max_agents_by_complexity` | 复杂度定容上限 | 键固定 `low/medium/high`，值为正整数且 ≤ `max_agents` |
| `concurrency.complexity_criteria` | 复杂度判据 | 只作判定说明，不参与计算 |
| `concurrency.load_guard.*` | 资源负载护栏 | CPU/内存阈值为数值；`sample_before_dispatch` 为 bool；`on_unmeasurable` 取值 `use_default_agents` 或 `serial` |
| `concurrency.sizing_formula` | 定容公式（说明性） | 实际计算：`clamp(min(ready_tickets, max_agents, max_agents_by_complexity[highest_complexity]), min_agents, max_agents)` |
| `concurrency.queue_policy` | 排队策略 | `fifo` |
| `concurrency.on_load_exceeded` | 负载超限动作 | `queue_remaining`（排队不丢单） |
| `quality_gates.*` | 质量门 | 每实例独立过门-T、阶段门-P3 不变、冲突冻结升级、合并引用总控 §九 9.3 |
| `fallback.*` | 回退动作 | 配置非法/worktree 失败 → `serial`；冲突 → `serial_remaining` |
| `logging.enabled` / `logging.events` | 并发日志 | 事件集见 YAML；覆盖触发检查、定容、实例起止、回退、冲突升级 |

**调优提示**：提高吞吐 → 在 `max_agents` 上限内调高 `default_agents` 或低复杂度上限；保守 → 调低 `max_agents_by_complexity` 或收紧 `load_guard`。任何调优只改 YAML 并递增 `schema_version`（若结构变化），不改 SKILL.md 流程。

## 四、R-03 文档联动门（`rule_r03_doc_linkage_gate`）

| 键 | 语义 | 取值/约束 |
|---|---|---|
| `enabled` | 规则开关 | bool；`false` 时联动门不触发（架构变更联动退化为无门人工流程） |
| `rule_id` | 规则标识 | 固定 `R-03` |
| `watch_paths` | 检测范围 | 变更集（git diff）命中任一即触发门；固定 `docs/architecture/INDEX.md` + `docs/architecture/chapters/` |
| `linkage_map` | 联动映射数据源 | 固定 `.planning/skills/dev-workflow/references/linkage-map.md`（append-only） |
| `produce` | 门产物 | 固定 `linkage_update_list`（《联动更新清单》：受影响章节 → 需更新条目 + 草稿补丁） |
| `draft_scope` | 草稿边界 | 固定 `affected_entries_only`（仅受影响条目，禁顺手改写） |
| `manual_confirm_required` | 人工确认硬门 | 固定 `true`——写入必须经用户「确认」，**禁全自动改写**（技能只产出清单与草稿） |
| `post_write_checks` | 写入后校验 | `validate_skill` + `lint_arch_refs` 双脚本退出码 0 |
| `on_unconfirmed` | 未确认处置 | 固定 `hold_draft`（草稿留档待拍板，不写入任何配套文档） |

**调优提示**：本门为半自动硬门（ARCH-SSOT-001 P3 落地），`manual_confirm_required` 禁止置 `false`；watch_paths 扩围（新增 SSOT 文件）走 P4 变更控制并在 linkage-map 追加登记。

## 五、schema_version 迁移记录

| 版本 | 日期 | 变更 |
|---|---|---|
| 1 | 2026-12-19 | 初始：R-01 / R-02 参数集与 defaults |
| 2 | 2026-12-19 | 新增 `defaults.log_format` / `defaults.log_fields`（日志字段唯一出处）与 R-01 `logging.events`；既有键语义不变 |
| 3 | 2026-12-19 | ARCH-SSOT-001 P3：新增 `rule_r03_doc_linkage_gate`（文档联动门，半自动）；既有键语义不变 |
