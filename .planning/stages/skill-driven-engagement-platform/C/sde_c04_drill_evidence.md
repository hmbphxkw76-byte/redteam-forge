# SDE-C-04 演练证据包 — 3 主机链（入口→pivot→内网）模拟靶场

> version: 1.0 | 2026-12-27 | relay-075433（2026-12-27CDE 队列 C-04 · 手册 night-relay-ops v2.6）
> 工单权威：`C/item_list_and_tickets.md` §二 SDE-C-04 行（只引用原文条款）；设计章节 = §五 5.2（OSAI 演练路径）、§八 AC-05、§九 C-04。
> 授权口径：决策 93/112/139 既有授权延续（队列预确认记录④覆盖）· **凭据不入库**（本包零真实凭据）。

## 一、模拟靶场口径（执行面声明）

- **靶场形态**：仓内零网络模拟执行面（设计内既有先例）——动作执行经 `glue/run.py --skill`（唯一入口）→ C-03 落地的 run-action 子进程边界 → `aivp_range_harness_runner`，`AIVP_ENDPOINT` 显式摘除后每轮输出 `outcome=error（detail.no_endpoint）` 的**诚实记录**（QC-11 不造数据：绝不伪造 attack_success），零真实网络包。
- **主机链语义面**：`glue/engagement.py`（C-02 落地面）状态机与资产图——engage init → 资产发现（过 C-01 信封匹配器）→ 立足/凭据/会话入图 → pivot → 目标达成，全程 append-only 事件链（CampaignLedger seq/prev_hash/hash）。
- **外部环境无关性**：模拟靶场零外部依赖（AIVP 192.168.40.189 本时段拒连不影响本单判据；真实靶场单 = E-04 另行处置）。

## 二、演练执行实录

- 驱动器：`sde_c04_drill_driven.py`（证据载体 · 幂等 · 退出码 0 = 全判据 PASS）；运行结果 `sde_c04_drill_result.json`；战役事件链 `sde_c04_campaign/events.jsonl`（13 事件）+ 快照 `sde_c04_campaign/engagement_state.json`。
- 三主机链（信封 `eng-c04-drill` · profile `osai_exam` · `max_hosts`=12）：

| 主机 | 角色 | 链路 | 终态 | 入图引用 |
|---|---|---|---|---|
| entry.labs.lan | 入口 | discovered→foot_hold→pivoted | pivoted | 凭据引用 `env_var:C04_SIM_ENTRY_SECRET` |
| jump.labs.lan | 跳板 | discovered→foot_hold→pivoted | pivoted | 会话 `c04-sim-smb-jump-0001`（smb） |
| inner.labs.lan | 内网目标 | discovered→foot_hold→objective_met | objective_met | 凭据引用 `secret_ref:vault://c04-sim/inner-hash` |

- skill 模拟轮（立足承载，两轮各 2 节点 engine.exit 留证 · status=completed）：
  - entry 立足：run_id `20261227T002208Z-iftowk`（probe+ladder 两节点 · exchange 逐节点子目录在位）
  - inner 立足：run_id `20261227T002210Z-waena6`（同构）
- `max_steps` 核验：演练步数 = 15（= 上限，逐主机 发现/立足/凭据或会话/迁移 事件按 §5.2 路径推进）。

## 三、零网络口径审计（证据面）

- 两轮 exchange 面（`exchange/<run_id>/skill/{probe,ladder}/`）engine_output 全记录为 `aivp_range_interaction` · `outcome=error` · `detail.error=no_endpoint`——诚实失败记录，无 attack_success 伪造。
- exchange 全部产物 grep `192.168.40`（真实靶场段）零命中——零真实靶场接触。
- 战役账本 13 事件 `verify()` = True（链头 `5247f458beba…`）；`rebuild_state` 与持久化快照逐键一致（确定性派生复验）。

## 四、AC-05 判据逐项勾稽（设计 §八 :372 行原文口径）

| AC-05 判据项 | 结果 | 证据 |
|---|---|---|
| 3 主机链（入口→pivot→内网）在模拟靶场完成 | PASS | §二 链路表（entry/jump pivoted · inner objective_met）+ 事件链 `host.status_changed` 迁移序列 |
| 会话与凭据引用入图 | PASS | 资产图 credentials/sessions 字段（仅 env_var/secret_ref 引用形态 + smb 会话标识；零明文零真实凭据） |
| 证据完整（每节点 run 记录 + 事件链 verify() 通过） | PASS | 两 run_id + status=completed + 逐节点 engine.exit（各 2 节点）；战役链 13 事件 verify()=True |
| AC-05 判据逐项勾稽 | PASS | 本表（四项全 PASS） |
| `max_steps` = 15 | PASS | 演练步数 15 ≤ 15（`sde_c04_drill_result.json` steps 字段） |

## 五、红线核对

- 凭据不入库：包内凭据均为**引用形态占位**（`C04_SIM_*`/`vault://c04-sim/*`），非真实凭据——决策 93/112/139 口径兑现。
- 零代码面变更：本单生产组件 = 证据包（工单原文「生产组件：演练证据包」），glue/engines/V1 边集零触碰（C-03 单已登记的边集不变）。
- 零全量：队列全局纪律「C-04/E-04 靶场单零全量，演练证据承载判据」——本单未跑全量套件，判据由本包机械勾稽承载。
- 唯一入口：两轮 skill run 均经 `glue/run.py`（执行链原序 · 零绕过）。

## 六、记录

- 2026-12-27 relay-075433：演练执行 + 证据包落盘 + 判据勾稽全 PASS（DRILL_EXIT=0）；外部靶场探测留痕：DVAA/DVMCP 可达、AIVP 拒连（不影响本单模拟口径，如实登记）。
