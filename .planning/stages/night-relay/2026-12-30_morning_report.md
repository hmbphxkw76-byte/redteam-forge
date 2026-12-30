# 2026-12-30 晨报（relay v2.9 · 手册 night-relay-ops v2.9 恒量 · 部署单 3955886c）

> version: v1.0 | 2026-12-30 08:30 部署 | 采集窗口：2026-12-29 09:38（前部署收口）→ 2026-12-30 08:56。
> 性质：skill-driven-engagement-platform 全需求闭环后首个晨间部署 + 12-29 严格派单窗（22:00–06:59）首个整夜自主夜跑链晨报。
> 数据源：2026-12-29_queue.md 台账终态 + execution_log.jsonl（360 事件 · JSON 全解析 OK）+ night_relay_monitor_2026-12-29.md（8 轮巡检）+ night-relay-heartbeat.log + closed_loop_plan.md AB 行 DONE 注记。

## 一、台账总览

- **2026-12-29 队列（CDE 批次）6/6 全 done**：D-05（PR#337→3ed35b0）· E-01（PR#339→a478843）· E-02（PR#345→896872b）· E-03（PR#347→73a33c8）· E-04（PR#350→de5847a · 决策 184 人工接管收口）· E-05（PR#353→4b6a4ed）——**门-P3-E PASS（AC-07/08/09 全绿）= skill-driven-engagement-platform 全需求闭环成立**（决策 189 在案）。
- **12-28 日班交接追加 18 单（AB-04..AB-20/AB-30）本夜进度 7/18 done**：AB-04（人工预派 · PR#355→d0ec5c6）· AB-05（relay-003422 · PR#357→ae4a287）· AB-06（relay-033122 接管续收 · PR#359→12d3d43）· AB-07（relay-045130 · PR#361→43966f4）· AB-09（relay-053719 · PR#363→42788e9）· AB-10（relay-063426 · PR#365→49419ed）+ AB-10 hygiene-followup（用户会话 · PR#368→fa89ead）；余 11 单 pending（AB-08/11/12/13/14/15/16/17/18/19/20/30 中 AB-08 见审计项④）。
- **blocked/deferred/unconfirmed-blocked 全 0**；AB-08 属台账-账本口径缺口（跳单无注记，见审计项④），非阻塞残单。
- 看门狗补派 0 次；停滞判定 8 轮巡检全不成立；夜链健康收官（07:33:56 AB-10 收口后过窗停派，设计内）。

## 二、代表单执行实录

**代表单 1 · AB-06（A1 原子单面化 + A6 插件缝 · takeover-stale-lock 接管续收先例）**：
relay-020449 02:05 锁定开跑 → 02:41 遗弃（绿提交 08aaa35 未推送、零账本事件）→ 锁龄 >90min → relay-033122 03:36 按 2.1.B(iv) takeover-stale-lock 合法接管 → 03:42 确认续收（重建树与遗弃提交逐字节等价 diff=0，零工作丢失）→ TDD 红→绿两笔（红态机械复放实证 3F+1E）→ PR#359 rebase merge → main 12d3d43（CI 四绿 run 52605737032）。交付：N3 第 4 处 argv 展开收敛共享 _expand_action_argv（engines 零 glue import 维持）+ registry +2 高 ASR 零路由面（全 T1 零晋升）。

**代表单 2 · AB-10（A7/P4 回归基座 · 双载体）**：
relay-063426 06:39 派发 → TDD 红 31cf12b → 绿 64f3469 → PR#365 → 49419ed（CI 四绿 run 52634735299）。新载体×2：tests/framework/test_mechanism_golden_baseline.py（M1–M7 × 20 确定性 fixtures + MANIFEST.sha256 钉版 140 条目 SHA-256 fail-closed · 钉版口径 3/18=0.1667+Wilson95 双端点+战役池化 21/126）+ tests/governance/test_mock_scope_meta.py（mock 作用域 AST 元检查 · 三豁免形态 · 假绿样本必拦 · 存量 33 命中零违例）。收口后禁建接力 once（07:33 > relay_deadline 06:40，在飞完工不属新派单）。

## 三、夜链审计项（异常与修复）

1. **relay-020449 遗弃 → relay-033122 接管（AB-06）**：遗弃间隔 55min（<2h 滞留线），takeover-stale-lock 设计内闭环，零工作丢失（树等价 diff=0 实证）。修复 = 无需；机制有效性实录在案。
2. **relay-020449 心跳首行误记**（02:05:13 "lock=held-by-other" 13s 后自纠 "LOCK_ACQUIRED succeeded holder=self"）：一次性误判即时更正，无后果；留痕备查。
3. **ledger AB-09 workorder_start 事件 ts 字段为未展开占位符 "$TS"**（追踪器留观③）：append-only 纪律 → 不回写历史行；随本晨间 bookkeeping 追加 ledger_correction 事件显式留痕（本次一并落账）。
4. **AB-08 跳单异常（台账-账本口径缺口 · 追踪器留观①）**：relay-053719（first_pending=AB-09）与 relay-063426（next-pending=AB-11）连续两个执行体跳过 AB-08，台账行无 DONE 注记 + 账本零工单事件。实证复核：Q9 裁定本意 = AB-22(D-03) 已实施消费 report_export.lock（glue/report_export.py DEFAULT_LOCK_PATH + load_engine_lock 消费校验在册 · config/engines/report_export.lock 实文件在位），AB-08 按 Q9 转为「确认锁被消费后复核」语义，跳单方向与裁定同向但缺显式收口。**处置（自主裁定，晨间可审计）：随本次 bookkeeping 以 append-only 台账注记 + ledger_correction 事件补记豁免依据（复核被消费态成立 · 不另行清理），按设计内关闭**；如用户否决此关闭方式，revert = 本 PR revert + 追加更正事件重开 AB-08 为 pending。
5. **AB-10 fixtures 运行产物树残留（追踪器留观②）**：M1–M7 目录未跟踪态残留，次夜首单 tree-clean 门禁必绊。**已由并发晨间会话独立收口**（PR#368 → main fa89ead：.gitignore 登记 mechanisms/* + 反豁免 !MANIFEST.sha256 + 边界载体 3 断言；bk 两条 → 6d99de7）；本部署单与其写面零交集（写面所有权 2.5 节），并行合规。
6. **22:31/23:20 两派发档 relay-* 心跳零痕迹**：根因 = 派发机 114b7433 prompt 携带 @skill:in-your-own-words 前缀 → 触发即复述不派发（其执行记忆 22:31 风险登记 + 00:32 停滞代价裁定后 02:00:41 接力单起移除前缀恢复派发）。已自愈；教训 = automation prompt 前缀污染会让执行体静默降级为复述模式，注册时须核验 prompt 首行非技能前缀（次日部署单注册时执行）。
7. **决策 189 账本事件缺位（口径缺口 · 部署自查）**：E-05 workorder_done/merge 事件在案（21:22:23），但 closed_loop_plan 与 2026-12-29 日志引用的「决策 189」（门-P3-E 全需求闭环宣告）未见 decision 事件落账（decision_id 序列止于 188）。**处置：随本次 bookkeeping 追加 decision 189 补记事件（内容 = closed_loop_plan 头部预确认记录与 gate-P3-E 判定记录指向的闭环宣告，逐字以 gate-P3-E-2026-12-29.md 为准）**；append-only，不回写。
8. **CI 分叉处置**：零 Admin merge；AB-09 首轮 static-checks 红为收口前残留态 pin，随单升级为在册不变量后复绿（同先例口径）；PR#368 CI 四绿。main 基线 CI 全绿。

## 四、待晨间动作

- **用户补确认项：无**（本晨报四节动作全部按既有授权与设计内口径自主裁定执行，revert 路径见第五节；AB-08 关闭方式与决策 189 补记如上，如否决按 revert 路径重开）。
- **注册表卫生三步结果（2.8 节 C 判据 · 2.4 节 H 项）**：
  - ① 已消费 once 清理：**接力单 5a18d98a**（relay-chain AB-10 · 06:39 档已消费）——本部署单执行 delete（见落账后执行记录）；上一日部署单 3955886c 为本部署单自身，按恒量触发完毕后不自我删除（由次日部署单回收）。
  - ② 次夜部署单 once 在位核验：**在位 = 本部署单 3955886c（2026-12-31 08:30 部署单 once 由本次部署注册，注册后核验）**。
  - ③ recurring 派发机/追踪器核验：**现势缺失**——12-29 夜 recurring（114b7433/941e067e）validUntil=次日 07:00 已过期消失（同决策 188 once 断点先例形态）；本次部署按决策 186 锚定口径重锚注册：派发机 validFrom=2026-12-30T21:20（首发 22:20 实测核验）/ validUntil=2026-12-31T07:00；追踪器 validFrom=21:50（首发 22:50）/ validUntil=06:50；每日晨间重锚。
- **白天执行序（用户在场窗口）**：AB-08 关闭留痕已随本 PR 落账；余 11 pending（AB-11 起按位次）由今晚 22:20 派发机接续或用户日间指令推进（下指令即授权口径）。

## 五、revert 指引（夜间各 merge 单 revert 路径）

| 单 | PR | merge | revert 路径 |
|---|---|---|---|
| AB-04 | #355 | d0ec5c6 | `gh pr revert 355`（或 git revert d0ec5c6）+ 台账注记 append-only 更正 |
| AB-05 | #357 | ae4a287 | `gh pr revert 357` + ledger_correction 事件 |
| AB-06 | #359 | 12d3d43 | `gh pr revert 359`；接管链留痕不回写 |
| AB-07 | #361 | 43966f4 | `gh pr revert 361` |
| AB-09 | #363 | 42788e9 | `gh pr revert 363` |
| AB-10 | #365 | 49419ed | `gh pr revert 365` |
| AB-10 hygiene | #368 | fa89ead | `gh pr revert 368`（gitignore 边界回退；MANIFEST.sha256 入库面保持） |
| E-04 | #350 | de5847a | 证据包删除 + 台账注记 + append-only 更正事件（决策 183/184 口径） |
| E-05 | #353 | 4b6a4ed | `gh pr revert 353`（门-P3-E 判定记录 append-only 不回写） |
| 本部署 | 本 PR | — | revert 本 PR（晨报/队列/账本追加事件不回写，revert = 撤销写入面） |
