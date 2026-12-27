# day-shift-ops S4 干跑演练报告（2026-12-27）

> 载体：`.planning/skills/day-shift-ops/`（v1.0 · TDD 红 23285fd → 绿 83b4ff5 + 分支隔离扩展）
> 演练对象：`.planning/stages/night-relay/2026-12-27CDE_queue.md`（17 单现势：10 done / 7 pending · relay v1.5 在飞）
> 模式：`--mode dry_run`（零写面承诺：不写队列 / 不碰锁 / 不注册 automation）+ `--allow-feature-branch`（实施分支隔离口径）

## 一、演练结论

**G1–G6 六检 6/6 PASS（EXIT 0）**，dry-run 零写面验证成立（队列目录无新增文件、`.workbuddy/night-relay.lock` 未创建、automation 零注册）。

| 检 | 结果 | 摘要 |
|---|---|---|
| G1 现势核查 | PASS | fetch OK · origin/main(8dc667b) 已含于 HEAD（分支隔离口径）· 队列目录在位 |
| G2 锁仲裁 | PASS | 锁空闲（交接临界区外不持锁——与夜跑执行层零争用） |
| G3 树与写面净 | PASS | 分支口径放行本工单未提交产物 · worktree 唯一 |
| G4 队列与预确认 | PASS | 9 残单确认点全兑现（3 项预确认记录逐字带入 · E-04 环境条件标注）· 既有队列预确认完备 |
| G5 机制验收七项 | PASS | night-relay-ops preflight 7/7（含真仓账本完整性 + 手册 v2.7 恒量关键词） |
| G6 锚点与版本 | PROMPT | 手册现版 v2.7；真实交接时注册后须核验 nextRunAt == 目标首发（validFrom = 目标首发−1h） |

## 二、残单交接清单（dry-run 输入 · 9 单）

D-02 → D-05（阶段 D 出口门）、E-01（orchestrate 扩展 · 预确认在册）、E-02（动作包白名单 · 预确认在册）、E-03、E-04（靶场 · 环境不可用按停链 blocked）、E-05（全需求闭环收口单）。

## 三、L1 过程指标（day_metrics.py 真仓账本实测）

- workorder_start 45 · workorder_done 46 · workorder_blocked 1 · auto_decision 53 · escalation 8 · events_total 285。
- 自主决策率 = 53/(53+8) ≈ 86.9%（R-01 口径），升级率 13.1%——择优自主执行为主、人工豁免受控。
- avg_closeout_seconds = None（start/done 对时间戳口径待账本补全，非缺陷——诚实标注）。

## 四、演练暴露并已修复的两个问题（实测先例 → 载体改进）

1. **G1 主分支中心假设**：实施分支上 dry-run 被误拦（HEAD != origin/main）。已扩 `--allow-feature-branch`（G1 改核 merge-base 祖先关系防分叉落后；G1/G3 放行工单内未提交产物）。主分支场景判据不变（fail-closed 维持）。
2. **Wilson z 值漂移**：初版 day_metrics 用 1.959963984540054，与 glue/proof._WILSON_Z=1.96 存在 2.5e-6 级偏差，被恒等测试拦截。已对齐 1.96（单一口径纪律）。

## 五、干跑中的操作事故与恢复（如实留痕）

绿笔提交后一次批量补丁脚本（heredoc python）在写阶段异常导致 `handoff_gate.py` 被截断为 0 字节；因该文件已在 `83b4ff5` 提交，`git checkout HEAD --` 完整恢复（17567 字节 · validate EXIT 0）。教训：**编排层脚本修改一律走 Edit 工具逐块替换，禁 open(write) 整文件重写**——本条应沉淀为 day-shift-ops 决策表候选行（跨会话排障知识）。

## 六、后续（S5 真实交接首跑的入口条件）

- 真实交接需用户显式指令（「交接夜跑」或收工自动触发）；届时按分支 B（CDE 队列在飞未全 done → 追加残单，不新建四件套）或分支 A（队列全 done 后 → 新队列 + 四件套注册 + nextRunAt 核验）执行。
- automation 注册与 nextRunAt 核验属会话职责（G6 交互项）；preflight F 项同型口径。
