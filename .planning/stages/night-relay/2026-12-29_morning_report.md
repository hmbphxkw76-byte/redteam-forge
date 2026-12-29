# 2026-12-29 晨间部署单晨报（relay v2.7 · 手册 night-relay-ops v2.7 恒量 · CDE 无窗延展批次）

> version: v1.0 | 2026-12-29 09:30 部署单产出（automation 5320dd9b · once 08:30 触发）| 协议依据 = .planning/documents/night-relay-ops.md（v2.7 原文条款逐字引用）
> 派发契约：relay v2.7 · 前夜主读 = 2026-12-27CDE_queue.md（含 12-28 日班交接追加 18 单明细）· 次夜部署 = 2026-12-29_queue.md（残单排前）· 授权链 = 用户 2026-12-26 20:15 + 决策 183/184 + 本部署单触发留痕

## 一、台账总览

**2026-12-27CDE 队列（17 行主台账 + 12-28 日班交接追加 18 单明细）**：截至 09:30 快照 **11/17 done**，6 pending（D-05、E-01..E-05），**0 blocked / 0 deferred / 0 unconfirmed-blocked**。

| # | 工单 | status | 证据锚 |
|---|---|---|---|
| B-05 | SDE-B-05 一致性/负例 + AIVP 复跑 + 全量 | done | PR#258→5fee0cd + 续收 PR#261→1a972ae · relay-215019 |
| L3 | orchestrate 拆分（四簇） | done | PR#262/#263→2ae1747 · 全量 1654 EXIT 0 · 492.755s |
| C-01 | scope engagement 段 + envelope matcher | done | PR#264/#265→287c0ac · 全量 1665 EXIT 0 · 482.564s |
| C-02 | engagement 状态机 + 资产图（orchestrate 扩展 ⚠） | done | PR#266/#267→d429005 · TDD 23/23 · 全量 1686 EXIT 0 |
| C-03 | 动作执行入口扩展（V1 边集 ⚠） | done | relay-044228 接管 relay-013631 · PR#268/#269→a144f42 · 全量 1703 EXIT 0 |
| C-04 | 3 主机链演练（模拟靶场） | done | PR#270/#271→fd73222 · AC-05 四判据 PASS · 13 事件链 verify=True |
| C-05 | 发现越界负例 + 门-T-C 收口 | done | PR#273/#274→e644a35 · 门-T-C PASS · 全量 1727 EXIT 0 |
| D-01 | proof.py Proof Card + gate | done | PR#275/#276/#277→ea53b19 · TDD 55/55 · 全量 1762 EXIT 0 |
| D-02 | 截图摄取/脱敏/quarantine 管线 | done | relay-201600 · TDD 红 fad82ab→绿 4d1dc05 · PR#323→a733b32 · 全量 1923 EXIT 0（1324s） |
| D-03 | report_export 模板 + PDF + 7z（隔离 venv ⚠） | done | relay-011625/031625 两次接管续 relay-220330 · PR#326→7f2a96e · 全量 1948 EXIT 0（950.072s） |
| D-04 | operator 集成 | done | relay-081640 收口接管续 relay-051619 · PR#328→b892d78 · 全量 1955 EXIT 0（864.985s） |
| D-05 | 导出件命名/格式负例 + 门-T-D 收口 | pending | 首个 pending · 次夜队列 D-05 行 |
| E-01 | 评分感知调度 + proof reserve/诱饵止损（orchestrate 扩展 ⚠） | pending | 预确认⑥在案 · 全量明文允许 |
| E-02 | 传统向量动作包 8 白名单（全 T1 ⚠） | pending | 预确认⑦在案 · 全量明文允许 |
| E-03 | 经验回灌 registry | pending | — |
| E-04 | 10 主机基准实验室 + AC-08 硬门（靶场 ⚠） | pending | 决策 183 真实靶场单独授权 + 决策 184 人工暂停点；首 pending 触达时置 blocked |
| E-05 | 素材与文档闭环 + 门-P3-E 收口 = 全需求闭环 | pending | E-04 blocked 时同步 deferred |

**追加单执行进度（12-28 日班交接 · handoff_id 2026-12-28-dayhandoff）**：AB-21/AB-22/AB-23 按决策 183 S6 映射对应台账 D-02/D-03/D-04，均已 done；AB-24..AB-29 对应台账 D-05..E-05（同上首 pending 串行口径）；AB-04..AB-20、AB-30 无台账行 = 未开工属正常，按闭环计划 S1..S6 波次位次在台账全 done 后接续。Q9「孤儿 report_export.lock」消费前提已由 D-03 兑现（engines.yaml report_export 注册 + 3 快照断言 11→12），AB-08 复核时按消费态判定。

**基线现势**：main = `ada66fe`（PR#331 于 09:00:18 merge → E-04 人工暂停点决策 184 + F1–F4 真实靶场健壮性修补 14 用例红→绿）· CI 四 job 全绿 · 全量基线 1955 EXIT 0（D-04 · 864.985s）· 账本 321 事件全量 JSON 解析 0 损坏 · 队列头预确认 8 项在案（①–⑤ 已 done 留事后审计，⑥⑦⑧ 待执行/暂停点覆盖）。

## 二、代表单执行实录

**代表单 ① = D-03 report_export 模板 + PDF + 7z（隔离 venv ⚠ · 预确认⑤覆盖）**：

- **遗弃与两次接管链**：relay-220330（22:04 锁 / 22:15 start）→ 23:21 TDD 红相 62cb90e（24 例）后持有者活性近零（00:16 零 python.exe、末写 23:32、末提交 23:21）；01:17 relay-011625 按 2.1.B④ 遗弃线（在飞 181.4min > 150min，活性四门全破）执行 takeover-stale-lock，幂等续收 auto/1228-D03 绿相（无 force/无 reset：py7zr 1.1.4 `SevenZipFile` 无 `read()/readall()` API 根因链 5 项修复 → 临时目录 `extract(targets=)` 键控提取 + fixture stub ≥200B + FIXTURE_TINY 负例 + verify 契约补 `archive_sha256` 三方同形 + engines.yaml report_export 注册〔Q9 激活〕+ 快照断言 11→12，提交 1d11493）；全量单发结果不可证（pid 29368 死、无日志无终态）→ 03:17 relay-031625 二次接管（在飞 301min > 150min）重跑全量单发 1948 EXIT 0（950.072s）留证 → 03:57 workorder_done → 04:22 PR#326 rebase merge → main 7f2a96e → bookkeeping PR#327 → d4e748c。
- **CI 两轮闭环**：第一轮 8 errors（解释器写死 Windows 布局致 Linux FileNotFoundError → `RENDER_PYTHON=sys.executable` + `ISOLATED_VENV` 双布局）；第二轮 lint G-01 悬空章节引用 4 处（D-03 自产注释笔误 → 中文数字形态归零）。均分支内修复，无 Admin merge、无 v2.6 分叉触发。零工作丢失。

**代表单 ② = D-04 operator 集成（2.3.B 收口接管先例）**：

- **接力与预录决策点**：05:16 relay-051619 dispatch → TDD 红 6e1f663（10 例）→ 绿 5ca5983（proof-capture/proof-card/operator-export 三子命令，glue/operator.py 204 行 + tests/evidence/test_operator_integration.py 417 行）→ arch 修复 eac9faf（悬空章节引用归零）→ 定向 6 簇全绿 + 三静态闸 OK + 全量 1955 EXIT 0（864.985s）→ PR#328 06:42 open，CI 4/4 SUCCESS MERGEABLE。07:16 relay-071617 判「在飞 127min < 150min + 收口相新鲜证据」，yield-inflight 拒接管并预录 08:16 决策点；08:20 relay-081640 按 2.3.B 收口接管（在飞 ~184min > 150min + 活性四门全破 + merge 前置 08:18 复核 CLEAN/base==origin/main）→ 08:26 workorder_done → 08:52 PR#328 rebase merge → b892d78 → bookkeeping PR#329（1eef588 + lint 修复 65a0835）+ PR#330（db6016c）。
- **判据勾稽**：operator 三子命令全链可运行 ✓ · 全量单发 EXIT 0 ✓ · CI 四 job 全绿 ✓ · rebase merge main ✓ · V1 边集零触碰 ✓。

## 三、夜链审计项（异常与修复）

1. **stale-lock / 遗弃接管 3 次（全设计内闭环）**：01:17 relay-011625 接管 relay-220330（D-03，在飞 181.4min > 150min）；03:17 relay-031625 接管 relay-011625（D-03，全量结果不可证）；08:20 relay-081640 接管 relay-051619（D-04，2.3.B 收口相合 PR）。三笔均幂等续收（无 force / 无 reset / 绿相保留），零工作丢失，PR#325 工单外写面全程不触碰。
2. **看门狗补派 0 次**：追踪器 7 轮巡检（23:35 / 23:40 / 00:16 / 00:41 / 01:16 / 02:46 / 04:33 / 06:47 / 07:28 / 08:53）全判「在飞正常」，停滞六条件全晚零满足；00:16/00:41 两轮 yield-inflight 依据 2.1.B④ 150min 阈值拒抢跑，01:16 达线后由执行层合规接管，验证「监控只读 + 执行层接管」分层有效。
3. **blocked / deferred / unconfirmed-blocked = 0**：全夜无停链残单；决策 184 E-04 暂停点未触发（首 pending 始终 ≠ E-04，末态首 pending = D-05），未自动执行任何 E-04 实弹动作。
4. **CI 分叉处置**：无 Admin merge、无噪声归因、无 v2.6 分叉触发。D-03 PR#326 两轮分支内修复（跨平台解释器 + 悬空章节引用）；D-04 bookkeeping PR#329 悬空章节引用 lint 修复（同 D-03 第二轮先例）。main CI 基线全绿。
5. **工单外写面并发收尾**：日班 PR#325（E-04 暂停点 + F1–F4 原分支）于 08:55:11 CLOSED 未 merge，由 rebase 版 PR#331 承接并于 09:00:18 merge → main `ada66fe`；执行层并发收尾零冲突，留痕合规。
6. **被动 watcher 留观**：00:2x 任务注册表发现只读 D-03 PR 轮询 watcher（ut5f0J，非本轮创建，零写面），不计入手册活性证据链，不处置。
7. **时序与账本完整性 ADVISORY**：ledger 08:52 merge 事件与心跳 09:05 行属名义 ts 预写（文件 mtime 08:47:43/08:48:18，D-03 先例同型）；ledger_checkpoint.json 02:42 的 ts_regress 6 属历史乱序 append 统计非异常；账本 321/321 全量 JSON 解析 0 损坏。
8. **09:16 派发档窗口**：09:24 前无心跳/无新分支/无锁/无 python 进程（该档未落执行痕迹），本部署会话 09:24:26 持锁占写窗，无双发风险。

## 四、待晨间动作

1. **E-04 人工半天接管（决策 184 · 用户 12-29 上午起）**：派发机推进至首 pending == E-04 时机械判定 blocked(人工接管·决策 184) + E-05 deferred + 账本 workorder_blocked 事件后退出；当前首 pending = D-05，故今晨尚未产生 blocked 留痕。用户人工会话接管 E-04 须遵守决策 183 硬前提：签名 scope `scope-ab28-realrange-2026-12-28`（7 天有效，删 scope 即 REVOKED）、凭据仅会话级注入不入库、唯一入口 `glue/run.py` 零绕过、靶场单零全量、禁跳过 AC-08 硬门。**环境核查**：12-28 20:22 本机对 `192.168.40.{183,185,187,189}` 全 TCP/ICMP 超时（宿主 192.168.10.95 / VMnet8 192.168.18.1，非 40 网段），实跑前须先确认网络可达；不可达则诚实留痕，禁伪造证据。F1–F4 实现层健壮性修补已随 PR#331 落 main，为人工接管提供支撑。
2. **残单排前处置**：本夜零 blocked/deferred；D-05 → E-01 → E-02 → E-03 按次夜队列串行派发，至 E-04 触发暂停点。
3. **链健康与重锚（决策 186 严格窗修订）**：用户 09:40 指令「22:00 开始派单、06:59 停止派单；已派发不在窗口内的先停止」覆盖此前无窗延展口径。核查现势零白天在飞（09:16 档 relay-091633 已 yield-mutex 让行，无锁/无 python 进程/无 open PR/无 worktree，账本末事件 09:31 决策 185）；派发机 `eac3e7a5` 重锚 validFrom=2026-12-29T21:20 / validUntil=2026-12-30T07:00（nextRunAt=22:20）、追踪器 `2fcc2904` 同窗（nextRunAt=22:50）、次日部署单 once `6cd91713`（08:30）每日重锚窗口；清理已消费接力 once `1d9d3784`。白天 07:00–21:59 禁新派单，06:59 后禁建接力 once，在飞工单允许完成当前收口。
3b. **夜→日交接核对（决策 186）**：对齐 `day-shift-ops` v1.2 与手册 2.6 节——白班权威闭环方案 `stages/audit-baseline-optimization-2026-12-28/closed_loop_plan.md`（白班主执 · 夜跑交接）第 0.1/3 节已编排全部余下工单（S1–S5 AB-04..AB-20 + S6 AB-21..AB-30，其中 AB-24..AB-29 = 本台账 D-05..E-05，旧队列并入声明明令「不删除、不静默取消」），**故夜验无需另开交接单**（避免重复派发与 G4 队列歧义 fail-closed）；晨报五节 + 残单排前次夜队列即夜→日桥接载体。仅当 06:59 窗末出现白班方案未覆盖的新残单时，晨间部署单补交接单（待确认事项 + 推荐选项 + 理由 + revert 路径）+ `day_handoff` 事件。
4. **预确认清单呈递（2.3.D）**：见第六节，8 项按推荐选项在案，⑥ E-01 / ⑦ E-02 待执行、⑧ E-04 已由决策 183/184 显式覆盖；用户否决任一项则该单标撤回留痕（已 done 项维持留痕待事后审计）。
5. 用户如需加速/暂停派发链或调整队列优先级，直接下指令即可（下指令即授权口径）。

## 五、revert 指引

| 项 | revert 路径 |
|---|---|
| D-02 截图摄取/脱敏/quarantine | PR#323 revert（同批 ledger 事件 append-only 更正不回写） |
| D-03 report_export + PDF/7z（隔离 venv ⚠） | PR#326 revert + bookkeeping PR#327 revert；Q9 激活项 = engines.yaml report_export 注册行回退 + 快照断言 12→11 |
| D-04 operator 集成 | PR#328 revert + bookkeeping PR#329/#330 revert |
| PR#331（E-04 暂停点决策 184 + F1–F4 健壮性） | PR#331 revert（7ed1182/f8a9997/ada66fe 三提交逐笔可回退）+ 决策 184 append-only 更正事件 + automation prompt 复原 |
| 本部署单自身（晨报 + 2026-12-29 队列） | 部署 PR revert（删两文件 + 队列头部重锚回滚 + automation prompt 回滚）；账本 deployment/decision 行 append-only 不回写 |

## 六、预确认清单呈递（手册 2.3.D · 用户确认项）

以下 8 项预确认记录已在队列头部按推荐选项写入；呈用户事后审计/否决（确认后逐字补记确认行；否决任一项则该单标撤回留痕——已 done 项维持留痕待审计，未派发单暂停派发）：

1. **① L3 orchestrate 拆分（已 done）**——推荐选项：按 P1 §七 L3 行执行。理由：C-02/C-03 均写 orchestrate.py，L3 先行消除写面冲突。revert：PR revert。→ **请确认或否决**。
2. **② C-02 orchestrate 运行时扩展（已 done）**——推荐选项：实施并执行。理由：设计 §六 既定改造清单 + D-02/D-06 已拍板。revert：PR revert。→ **请确认或否决**。
3. **③ C-03 V1 边集变更（已 done · 实际零新增边）**——推荐选项：实施并执行。理由：设计 §六 既定调用面 + B-04 同型先例。revert：PR revert + 边集登记行回退。→ **请确认或否决**。
4. **④ C-04 3 主机链模拟靶场演练（已 done）**——推荐选项：按决策 93/112/139 既有授权口径执行（凭据不入库）。理由：同源授权延续 + 模拟靶场零网络 stub 承载。revert：证据包删除 + 台账注记。→ **请确认或否决**。
5. **⑤ D-03 隔离 venv 引入锁定第三方依赖 PDF/7z（已 done）**——推荐选项：按 D-05 拍板执行（license/maturity 评审 + lock 冻结）。理由：决策 144 D-05 已拍板。revert：lock/venv 删除 + PR revert。→ **请确认或否决**。
6. **⑥ E-01 orchestrate 评分调度扩展（pending · 次夜队列）**——推荐选项：实施并执行。理由：设计 §六 既定 + C-02 同型先例 + Q10 在 AB-01 后叠加。revert：PR revert。→ **请确认或否决**。
7. **⑦ E-02 动作包 8 白名单注册（全 T1 · pending · 次夜队列）**——推荐选项：按设计 §九 白名单原文注册。理由：无「直接可用」未评审动作红线。revert：registry 行回退 + PR revert。→ **请确认或否决**。
8. **⑧ E-04 AC-08 硬门靶场执行（pending · 决策 184 人工暂停点）**——推荐选项：按决策 183 真实靶场单独授权执行 10 主机基准（凭据不入库、签名 scope 在位），由用户 12-29 上午半天人工会话接管，夜间禁自动实弹。理由：用户显式补齐单独授权 + 暂停点拍板。revert：证据包删除 + 台账注记 + append-only 更正事件。→ **请确认或否决**。

> 架构调整类确认点汇总（队列头部原文）：C-02 / C-03 / E-01 / E-02 四项——夜间照记录执行禁再问；晨间否决则标撤回留痕。Q3（AB-15 V1 白名单边）/ Q5（AB-18 判定词表注册表）/ Q6（AB-13）/ Q8（AB-11）/ Q9（AB-08）/ Q10（AB-25）已由 2026-12-28 15:2x 用户集中拍板在案（closed_loop_plan.md 头部预确认记录逐字权威），本呈递不阻塞收口（无人值守规则）。
