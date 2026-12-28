# 白班 → 夜跑交接预备件（D5 · 六检 PASS · 待 P2 拍板后激活）

> **定位**：`.planning/skills/day-shift-ops/` v1.2 D5 交接闸门产出；交接对象 = `night-relay-ops` v1.5；协议恒量唯一出处 = `.planning/documents/night-relay-ops.md`（不复制恒量原文）。
> **依附方案**：`closed_loop_plan.md`（同目录，PR #307 rebase merge `4644e35`）；**唯一实施事实源** = `.planning/governance/audit_verification_baseline_2026-12-28.md`。
> **当前状态**：**激活就绪（2026-12-28 15:2x 用户拍板后转态）**——Q1–Q10 与 H1/H2 共 12 项已全数按首选推荐拍板（逐字记录见 `closed_loop_plan.md` 头部「预确认记录」）；H1 = 恢复夜跑自动化派发（撤销 12-27 停机点），目标首发 = 2026-12-28 18:00（validFrom = 17:00）；H2 = 指定 `2026-12-27CDE_queue.md` 走分支 B append（禁触 status 列）。本件由「交接预备（未激活）」转为「激活就绪」，待 D5 显式 T3 触发执行分支 B 落盘 + automation 四件套注册 + G6 核验。

## 1. D5 六检实测（2026-12-28 13:30）

| 检 | 实测结果 |
|---|---|
| G1 现势核查 | PASS：fetch OK · origin/main 已含于 HEAD · 主树净 · 队列目录在位 |
| G2 锁仲裁 | PASS：锁空闲（临界区外不持锁） |
| G3 树与写面净 | PASS：主树净 · worktree 唯一 |
| G4 队列与预确认 | dry_run PASS（残单确认点全兑现 · 既有队列预确认完备）；**队列歧义 fail-closed 已触发**：2 个队列均含未完态工单（`2026-12-26E_queue.md`、`2026-12-27CDE_queue.md`），激活时按手册 2.1.G 须显式 `--queue-path` 裁决，禁自动猜测 |
| G5 机制验收七项 | PASS：`night-relay-ops/scripts/preflight_check.py` 7/7（A 锁原子性 / B 隔离面 / C 账本 305 行 0 损坏 / D 收口路径 / E 兜底链 / F 调度锚点交互项 / G 预确认完备性） |
| G6 锚点与版本 | PROMPT：手册现版 v2.7；激活注册后须 `automation_update(mode=view)` 逐一核验 `nextRunAt == 目标首发`；在飞 prompt 恒量版本 != v2.7 时队列头显式声明代差窗 |

**白班自校验**：`validate_skill.py` EXIT=0（八节/六检函数/残单分类/手册接口/发布面零复制/零 glue import）。

## 2. 交接前置条件（未满足，禁激活）

1. **P2 集中拍板 Q1–Q8**（见 `closed_loop_plan.md` 第 4 节）——全部 20 张工单均含架构级确认点或依赖其裁决；按手册 2.3.D 与白班第 7 节红线，**未确认项标「留晨间」，禁入夜队列 pending**；夜间执行体遇未预确认确认点须 fail-closed blocked（unconfirmed-blocked），不阻塞链上其他单。
2. **用户显式撤销 12-27 停机指令**——「现在所有的夜跑都停了」仍生效；恢复派发须显式授权后才能 `automation_update` 注册四件套（派发机/追踪器 recurring + 部署单 once；`validFrom = 目标首发−1h`）。
3. **队列归属显式裁决**——在飞队列 `2026-12-26E_queue.md` 与 `2026-12-27CDE_queue.md` 均含未完态；按 v1.1 在飞检测 fail-closed，apply 禁另写并行队列，激活时按 `--queue-path` 走分支 B（append 最小写窗、禁触 status 列）或先由用户裁决存量队列终态后走分支 A。

## 3. 待拍板事项（首选推荐置顶 · 含备选项与 revert）

| # | 待确认事项 | 首选推荐（理由） | 备选项 | revert 路径 |
|---|---|---|---|---|
| **H1** | 是否恢复夜跑自动化派发（撤销 12-27 停机点） | **暂不恢复**：先由主会话按白班串行完成 S1（AB-01–AB-05），积累预确认记录后再交接（守停机点 + 高 ASR 首单优先） | 立即恢复四件套并交接 AB-01 起全量工单 | 不注册即无副作用；已注册则 `automation_update` 删除四件套 |
| **H2** | 若恢复，队列归属裁决 | **指定 `2026-12-27CDE_queue.md` 走分支 B append**（最近在飞队列，v1.1 在飞检测免双派发） | 用户裁决存量两队列终态后走分支 A 新建 `2026-12-28day_queue.md` | revert 本次追加行（保留 status 列零变化） |
| **Q1–Q8** | 架构级确认点（V1 边集 / asr 落点 / C3 / C4 / C5 / CI 必检 / SSOT 升版 / S-EX-3） | 逐项见 `closed_loop_plan.md` 第 4 节 | 同节备选项 | 各工单 revert 单 PR |

## 4. 激活操作序列（拍板后一键执行，本件不预执行）

1. 按 `closed_loop_plan.md` 第 4 节 P2 一次性拍板 Q1–Q8；逐字写入队列头「预确认记录」段；
2. 若 H1 = 恢复：执行 `handoff_gate.py --mode append --queue-path <H2 裁决队列> --trigger T3 --residuals-json <已兑现确认点的残单>`（六检全过 + 禁触 status 列自检）；或按裁决走 `--mode apply`；
3. `automation_update` 注册四件套 → `mode=view` 逐一核验 `nextRunAt == 目标首发`（G6）；
4. 账本 append-only 写 `day_handoff` 事件；心跳追加 `preflight-7-7-pass` 留痕（运行面，不脏树）。

## 5. 交接包清单

| 项 | 路径 | 状态 |
|---|---|---|
| 权威基线（唯一实施事实源） | `.planning/governance/audit_verification_baseline_2026-12-28.md` | 已入 main `6ceb97f` |
| 完整闭环方案（20 工单 + 8 确认点 + 覆盖矩阵） | `.planning/stages/audit-baseline-optimization-2026-12-28/closed_loop_plan.md` | 已入 main `4644e35` |
| 本交接预备件 | `.planning/stages/audit-baseline-optimization-2026-12-28/handoff_package.md` | 待 PR 收口 |
| 机械验收载体 | `day-shift-ops/scripts/handoff_gate.py` + `day_metrics.py` · `night-relay-ops/scripts/preflight_check.py` | 6/6 + 7/7 PASS |

---

*本件为 D5 交接预备（未激活）；守白班第 7 节红线：未确认确认点禁入夜队列 pending、账本 append-only 单写者、锁唯一载体 `.workbuddy/night-relay.lock`。*
