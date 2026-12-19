# 执行日志 Schema（execution_log.jsonl）

> 字段集唯一出处：`../execution_policy.yaml` → `defaults.log_fields`；事件集 = `defaults` + 各规则 `logging.events`。
> 落点与单写者：`defaults.log_path`、`defaults.single_writer`（调度会话单写者，总控 §九 9.4.3）。

## 一、写入协议

- **追加式**：只追加行、不改写/不删除既有行；一行一个 JSON 对象（JSONL，UTF-8）。
- **单写者**：调度会话统一写；子 Agent 返回结构化结果，不直接写日志。
- **时机**：规则触发检查、决策、并发定容、实例起止、回退、冲突升级各写一条；失败不吞日志（写失败按 fail-closed 报错并停当前调度）。
- **时间**：`ts` 用 UTC ISO8601（含时区）。

## 二、字段定义（`defaults.log_fields`）

| 字段 | 类型 | 必填 | 语义 |
|---|---|---|---|
| `ts` | string | 是 | UTC ISO8601 时间戳 |
| `rule_id` | string | 是 | `R-01` / `R-02` |
| `phase` | string | 是 | P1–P5 |
| `stage` | string | 是 | A–F / P5 |
| `ticket` | string/null | 否 | 工单号；非工单级事件为 null |
| `event` | string | 是 | 事件枚举（见下） |
| `trigger` | string/object | 是 | 触发原因（如 `on_ambiguity`、`ready_tickets>=min`、`load_exceeded`） |
| `candidates` | array | 否 | 候选路径/决策项列表；无候选为 `[]` |
| `chosen` | string/object | 否 | 最终选择（决策或并发方案）；无则 null |
| `basis` | string | 是 | 依据：方案章节号 / 总控 §三条目 / 配置键 |
| `agents_planned` | integer/null | 否 | 计划并发数（R-02 事件） |
| `agents_actual` | integer/null | 否 | 实际并发数（实例结束/回退事件） |
| `complexity` | string/null | 否 | `low` / `medium` / `high` |
| `load` | object/null | 否 | `{cpu_percent, free_memory_mb}` 采样值 |
| `outcome` | string | 是 | `success` / `failed` / `queued` / `escalated` / `serial_fallback` / `not_triggered` |
| `duration_ms` | integer/null | 否 | 事件耗时（毫秒） |

## 三、事件枚举

- **R-01**：`auto_decision`（自动决策）、`escalation`（转人工/待拍板队列）
- **R-02**：`trigger_check`（触发检查）、`concurrency_planned`（定容）、`agent_started`、`agent_finished`、`fallback`（回退串行）、`conflict_escalated`（冲突冻结升级）

## 四、示例（示意，非真实运行记录）

```json
{"ts":"2026-12-19T08:00:00+00:00","rule_id":"R-01","phase":"P2","stage":"E","ticket":"E01","event":"auto_decision","trigger":"on_multiple_candidates","candidates":["path_a","path_b"],"chosen":"path_b","basis":"总控 §三 第1条 + 方案 §3.2","agents_planned":null,"agents_actual":null,"complexity":null,"load":null,"outcome":"success","duration_ms":12}
{"ts":"2026-12-19T08:01:00+00:00","rule_id":"R-02","phase":"P2","stage":"E","ticket":null,"event":"concurrency_planned","trigger":"ready_tickets>=min_ready_tickets","candidates":["E02","E03"],"chosen":{"agents":2,"queue":[]},"basis":"execution_policy.yaml rule_r02_parallel_agents.concurrency.sizing_formula","agents_planned":2,"agents_actual":null,"complexity":"medium","load":{"cpu_percent":35,"free_memory_mb":6144},"outcome":"success","duration_ms":20}
```

## 五、监控与调优指标

| 指标 | 计算 | 用途 |
|---|---|---|
| 自动决策率 | `auto_decision` / (`auto_decision` + `escalation`) | 衡量 R-01 减少人工交互效果 |
| 升级率 | `escalation` / R-01 总事件 | 过高 → 检查触发条件/放行判据是否过严 |
| 并发触发率 | `trigger_check` 中触发次数 / 总次数 | 判断 `min_ready_tickets` 是否合理 |
| 并发利用率 | `agents_actual / agents_planned` | 偏低 → 检查负载护栏或工单粒度 |
| 回退率 | `fallback` / R-02 总事件 | 偏高 → 检查 worktree/配置稳定性 |
| 冲突率 | `conflict_escalated` / R-02 总事件 | 偏高 → 收紧并行范围（共享文件/依赖边） |
