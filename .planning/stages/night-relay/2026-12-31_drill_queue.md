# 2026-12-31 日间演练队列（DRILL-1231 · 手册 night-relay-ops v3.0 无心跳恒量 · 日间 once 首发先例）

> version: v1.0 | 2026-12-31 11:15 部署 | 派发契约：手册 v3.0 执行层恒量（2.1 节 A–I 逐字）；本队列 = 唯一派发依据，协议依据 = `.planning/documents/night-relay-ops.md`（v3.0，禁凭记忆复述）。
> 性质：功能验证演练单——白天对 v3.0 无心跳执行链做单工单实弹演练（用户 2026-12-31 11:10 确认修订提示词授权）。非正式夜跑，不注册 recurring、不建次夜 once、不改今晚部署预备清单。
> 窗口：日间 once 首发先例（手册 §五 / 决策 158 = 决策 158 日间 11:30 首发 + 12-25 日间 11:30 实录）；不适用 22:00–06:59 派单窗（该窗仅约束 recurring 派发机，日间 once 首发为在册先例）。
> 有效槽位：once scheduledAt 2026-12-31T11:20:00+08:00 单发；单工单纪律不变；队列全 done 即停。
> 夜→日交接：不适用（本队列即日间产物，收口即终态）。
> 唯一派发依据 = 本文件（工单顺序 DRILL-1231 严格串行；只引用原文条款，禁止凭记忆复述）。
> 协议依据 = `.planning/documents/night-relay-ops.md`（v3.0 原文条款逐字引用，禁凭记忆复述）。

## 授权依据与前夜实况

- 授权依据：用户 2026-12-31 11:10 指令「确认，按这个提示词执行」（修订提示词 ⑥功能面：日间 once 单工单演练授权 + 决策 191 账本在案 + 手册 §五 日间 once 先例）。
- 现势（2026-12-31 11:12 实测）：main == origin == 73c3a79（含 1231-NHB 三笔 72b5acf/5d621c5/43c42b3 + AB-15/AB-16 全部收口）；树净；零 open PR；并发 worktree 已清零；无锁；治理 245/245 OK；preflight 8/8；账本 419 行 invalid=0（决策 191 在册）。
- v3.0 恒量要点（逐字引用自手册，禁复述漂移）：执行层无强制心跳行；锁陈旧 >75min takeover-stale-lock；workorder_start 无终态 <120min yield-inflight、>120min 且无 open PR/无远端 auto/* 分支判 abandoned；停滞判定五条件；观测归追踪器快照 + 注册表卫生。

## 预确认记录（2.3.D）

- DRILL-1231 确认点：无（自主执行工单 · L3 台账行追加 · 零真实靶场触达 · 零凭据）——预确认: 用户 2026-12-31 11:10 修订提示词确认逐字在案（授权依据节），S4-G 兑现标注补记 2026-12-31 13:58。
- 未确认项 = 无；无留晨间项。

## 状态台账（派发机随各单 PR 同批更新）

| # | 工单 | 前置依赖 | status |
|---|---|---|---|
| DRILL-1231 | 手册 §六 实例台账追加 2026-12-31 日间演练行（含 v3.0 无心跳恒量首次实弹全链实测数据：once 触发/建锁/开工/PR/CI/merge/清算各环节时间戳与分钟数） | 无 | done（2026-12-31 · once 触发 11:22:27 / lock 11:23:03 / start 11:24:56 / PR #409 opened 11:26:41 / CI 4/4 / merge 11:31:53 rebase → main 3940f81 · once 触发→merge 9min26s · 零心跳行实证 · workorder_done/merge 事件 + 手册终值 + 本行 status 由续收口会话按中断恢复协议补记（PR auto/1231-drill-closeout）· 注册表核查：演练 once 消费后零残留（14:5x 实测 list 空）） |

status ∈ {pending, in_progress, done, blocked}；blocked 不自动重试；PR 未合并 = 未完成。

## 全局纪律（每单适用 · v3.0 恒量逐字继承）

- 只读开工：git fetch origin → 从 origin/main 最新切分支 auto/1231-DRILL1231；共享文件改动先登记占用（总控 §九 9.4）。
- 单工单纪律：一次运行只执行一个工单，完成/失败即退出，禁开下一单；测试一律 `.venvs/pyrit/Scripts/python.exe`；本单禁跑全量（队列明文未允许）。
- **无心跳（v3.0）**：禁向 `.workbuddy/night-relay-heartbeat.log` 写任何行；运行面留痕仅限本文件 status 列 + 账本事件 + 追踪器快照（如会话产出）。
- 账本 append-only：execution_log.jsonl 只追加；workorder_start（开工时）与 workorder_done（收口时）必落账；发现他方已标终态 → superseded 退出不覆盖。
- 收口（2.1.F 恒定路径）：commit（信息含工单号 1231-DRILL1231）→ push（ssh 失败轮询 gh → git，各至多一次）→ gh pr create → CI 四 job 全绿 → merge 前核 checks 存在且 main==PR base → rebase merge 优先，被拒则树等价核验后 --squash → merge 后 ledger merge 事件 → 树净 → 清锁（本方锁才 rm）。
- 停链（2.1.E）：任一判据不满足/命令非零/CI 红 → 该单标 blocked + workorder_blocked 事件 → 退出不重试；遇未预确认确认点 → fail-closed 停链（本单确认点为无，不适用）。
- 红线：唯一入口 run.py 零绕过（本单零引擎调用）；禁 --purge --apply；命名 10 硬规则；禁 force push / --no-verify；chapters 正文禁改写。

## 工单明细

- **DRILL-1231**：`.planning/documents/night-relay-ops.md` §六「实例台账（单行/夜）」节末追加一行 2026-12-31 日间演练行，行内容须含：日间 once 首发（scheduledAt 11:20 实测触发时刻）、v3.0 无心跳恒量首次实弹、单工单 DRILL-1231 全链各环节实测时间戳与分钟数（once 触发 / lock-acquired / workorder_start / PR opened / CI 绿 / merge / workorder_done / 清算）、总时长、零心跳行实证。台账行为实例记录非恒量变更，手册版本号不 bump。验证口径 = 行存在且含实测数据 + 三命令 EXIT 0 + preflight C 项 PASS。revert = 单 PR。
- 完成判据（done_when）：台账行在册 + PR rebase merge + CI 四绿 + workorder_done/merge 事件落账 + once 消费后由部署会话显式 delete（注册表卫生 2.8 节 C）。
