---
name: day-shift-ops
version: "1.4"
description: redteam-forge 白天开发流程技能——高攻击成功率居首的自主择优、L1 过程/L2 靶场双域数据分析反哺、日→夜自动交接七检（G1–G7）与预确认桥接；v1.1 增 apply 在飞检测防双派发 + append 分支 B 机械载体（最小写窗/禁触 status 列）；v1.2 增分层判据规范出处薄指针（chapters/00 0.4 节）、夜间 L1 信号口径（night_metrics 双源并入 day_metrics 单一出处）与排障先例薄指针（夜验决策表，不复制行）；v1.3 增 G7 后台任务清算自检（交接前会话后台任务逐项处置留痕，禁静默滞留，手册 v2.9 2.8 节 A 判据对偶载体）。白天开发、收工交接或显式「交接夜跑」时使用。
---

# day-shift-ops 白天开发流程技能

> 定位：bookkeeping 层流程技能，不是事实源。开发状态机 = `dev-workflow`（P1–P5 唯一编排入口，本技能 D3/D4 直接引用其流程）；夜跑协议恒量唯一出处 = `.planning/documents/night-relay-ops.md`（本技能只调用其 preflight 与队列格式，不复制恒量原文，禁凭记忆复述）。本技能 = 白天高吞吐组织 + 数据分析反哺 + 日→夜交接契约。
> 落点：`.planning/skills/day-shift-ops/`；不得复制到 `.agents/skills/`（该目录固定 20 攻击技能，受方案 6.2 节 / V2 / G2 / G4 约束）。
> 调用：日班会话显式输入「白天开发」/「交接夜跑」，或收工自动触发（T1）；设计依据 = `DESIGN.md`（本目录 v1.0，用户 2026-12-27 拍板 5 项决策）。

## 一、何时用

- 白天组织开发迭代（现势核查 → 数据分析排序 → 拆解 → 实施 → 收口）且需与夜跑链衔接
- 收工/受阻时把残单（pending / blocked / deferred / 孤儿 in_progress）自动交接给夜跑执行
- 需要日班吞吐、夜跑执行与攻击成功率数据的分析反哺时（排序与拆解粒度决策）

## 二、权威输入（只引用，不复述规格）

| 角色 | 路径 | 用途 |
|---|---|---|
| 夜跑协议恒量 | `.planning/documents/night-relay-ops.md` | 恒量原文/队列五节/预确认/收口路径（本技能交接闸门引用对象） |
| 开发状态机 | `.planning/skills/dev-workflow/SKILL.md` | P1–P5 流程、门-T/门-P3、R-01/R-02（D3/D4 引用，不复制） |
| 进度真源 | `.planning/execution_status.md` + `.planning/execution_log.jsonl` | 当前 frontier、决策日志、事件账本（L1 数据源） |
| 队列台账 | `.planning/stages/night-relay/<date>_queue.md` | 在飞夜队列（分支 B 追加对象）/ 残单来源 |
| 交接载体 | 本技能 `scripts/handoff_gate.py` + `scripts/day_metrics.py` | G1–G7 七检、残单分类、队列骨架、L1/L2 指标 |
| 夜跑验收器 | `.planning/skills/night-relay-ops/scripts/preflight_check.py` | G5 复用：机制验收八项（EXIT 0 方过） |

## 三、核心原则（择优判据 · 硬约束优先）

1. **L0 硬约束（不可权衡）**：签名 scope fail-closed、唯一入口 `glue/run.py`、SSOT 唯一出处、V1 边集、账本 append-only 单写者、凭据不入库、保护分支恒走 PR、禁 force push / --no-verify / --purge --apply。
2. **L1 高攻击成功率居首**（AI red team offender 实战口径）：任务排序、技术路线、攻击链/载荷变体取舍、数据分析反哺优先级，均以授权靶标上预期攻击成功率增益居首。
3. **L2 最佳实践与体系一致性**：TDD 红→绿、双轴评审、单一出处、命名 10 硬规则、证据驱动。
4. **L3 吞吐与效率**：并发度、槽位利用率、交接覆盖率、分析时效（次级目标）。
5. 冲突处理：L0 > L1 > L2 > L3；L1 与 SSOT/架构规则冲突时**禁私改方案或绕过确认点**，走 dev-workflow P4 变更控制。分层判据规范出处 = SSOT `docs/architecture/chapters/00` 0.4 节（薄指针，禁复制原文）。
6. **未决事项统一格式**（禁无建议开放式提问）：待决事项 + 首选推荐（置顶，注理由与依据路径）+ 备选项 + revert 路径；用户确认后逐字入队列头部「预确认记录」，未确认项标「留晨间」禁入 pending。
7. **排障先例查阅**：调度/收口/worktree 类故障先查 night-relay-ops（夜验）故障模式决策表（16 行实测先例，单向引用不复制行）；白班侧复用的恒量化先例以手册 2.1.B/2.1.F 防线为准；无心跳三重现势判据出处 = 手册 v3.0 2.1.A/2.1.B④ 与 night-relay-ops doctor_check.py F4（本技能只薄指针引用，不复制判据原文）。

## 四、白天主循环（D0–D5）

1. **D0 现势核查（只读）**：fetch + main/PR/锁/心跳/队列/worktree/porcelain/账本末尾——禁凭记忆续步。
2. **D1 数据分析与排序**：跑 `day_metrics.py` 产 L1/L2 指标 → 按第三节判据输出《日班排序推荐表》（每单附首选+理由+备选+revert）。
3. **D2 快速拆解与预确认清单**：按手册 S1 粒度（单小时可完成、可独立收口、判据可机械核验）；逐单标注确认点（无/预确认项/留晨间项）。
4. **D3 高吞吐实施**：按 dev-workflow R-01/R-02 执行；worktree 隔离；共享文件登记占用；全量单发纪律不放松；每个会话开工前跑 `scripts/session_preflight.py`（三检 + 主树 claim，P0 并发守卫 · 2027-01-01），主树被占即转 worktree。
5. **D4 验证与收口**：门-P3 双轴评审 + 真实证据包审计；收口走手册 2.1.F 恒定路径（PR → CI 四 job → checks/base 核验 → rebase 优先/树等价 squash）。
6. **D5 交接闸门**：三触发任一成立 → 运行 `handoff_gate.py`（七检）→ 按分支 A/B 落盘 → 账本 `day_handoff` 事件；交接方会话后台任务申报走 `--session-ctx-json`（G7 契约）。

## 五、交接契约（核心）

### 5.1 三触发与残单分类

- **T1 收工自动**（用户收工指令/日间窗口结束/frontier 空）；**T2 受阻即时**（夜间链路可解除的 blocked；根因未知留晨间）；**T3 显式指令**（「交接夜跑」）。
- 分类口径：`pending`/`blocked`/`deferred` → 交接；`in_progress` 有开放 PR → 白天续收（收工未并交接为续收单）；无 PR 且 start 超 120min → 遗弃接管口径交接；新鲜孤儿 → 白天续收。
- 载体：`handoff_gate.py classify_residual`（机械判定，禁临场自行分类）。

> **纠错回写薄指针（8.4 节）**：执行后交接物验真与错误结论回写按 `arch-ssot-governance/references/unified-format.md` 8.4 节 + `ops-improvement-loop` 决策表／五级分级；本技能既有判据／门／流水线零改动（热路径豁免 · ASR 影响: 需评估 · 证据完整性: 正向）。
> **确证行薄指针（8.5 节）**：完成声明／反思／纠正／核实须按 `arch-ssot-governance/references/unified-format.md` 8.5 节落 CERT 确证行（V|X|P 三态 + 证据指针 + 独立复核），禁裸声明与虚假反思／虚假纠正／虚假报告；本技能既有判据／门／流水线零改动（热路径豁免 · ASR 影响: 需评估 · 证据完整性: 正向）。


### 5.2 交接七检（G1–G7，任一不过 fail-closed）

| 检 | 判据 | 载体函数 |
|---|---|---|
| G1 现势核查 | fetch OK · HEAD==origin/main · 主树净 · 队列目录在位 | `g1_current_state` |
| G2 锁仲裁 | 新鲜锁（≤75min）让行记运行面事件 yield-handoff；陈旧锁（>75min）takeover-stale-lock；apply 模式本方原子建锁 | `g2_lock_arbitration` |
| G3 树与写面净 | porcelain 空 + worktree 唯一（非空禁 force，手册 2.1.B 防线） | `g3_tree_clean` |
| G4 队列与预确认 | 残单确认点全兑现 + 既有队列预确认完备（未确认项禁入 pending，手册 2.3.D） | `g4_queue_and_prefire` |
| G5 机制验收八项 | night-relay-ops preflight EXIT 0（八项全过） | `g5_preflight_seven` |
| G6 锚点与版本 | 注册后 nextRunAt == 目标首发（validFrom = 目标首发−1h）；在飞 prompt 版本代差显式声明 | `g6_anchor_version`（交互项） |
| G7 后台任务清算 | 交接方会话后台任务（watcher/CI 轮询/全量等待器）逐项处置：stopped 或 keep_with_reason 带理由（只读零写面 + 留观终点）；未申报 = fail-closed（禁静默滞留，手册 2.8 节 A） | `g7_background_cleanup` |

### 5.3 两种落盘分支（防双发 · v1.1 载体化）

- **分支 A（在飞队列不存在或全 done）**：`handoff_gate.py --mode apply` 写新队列（五节骨架 = `build_queue_skeleton`，同日多次交接用后缀防覆盖）→ `automation_update` 注册四件套（派发机/追踪器 recurring + 部署单 once；接力单由派发机自建）→ 核验 nextRunAt → 账本 `day_handoff`。**v1.1 在飞检测 fail-closed**：apply 检测到在飞队列存在未全 done 工单 → 直接拒（blocked_gate=G4），强制改走 append（防双派发，唯一派发依据恒量）；载体谓词 `in_flight_queue_pending`。
- **分支 B（在飞队列未全 done）**：`handoff_gate.py --mode append` 机械载体——六检 → 持锁进临界区 → 重读在飞队列 → 最小写窗追加（工单明细行续号 + 预确认记录入授权节）→ 台账一致性自检。**红线：禁触台账 status 列（执行层独占写面，手册 2.5）**，追加后自检既有 status 行逐字节零变化；同 handoff_id 重入幂等零重复写；无在飞队列可追 → 拒并提示改用 apply（分支互斥 fail-closed）。
- 幂等：同一 handoff_id 重入只校验不重复写；dry_run 模式零写面（不写队列、不碰锁、不注册 automation，不因在飞拒）。
- 失败语义：六检任一 FAIL → 账本 `day_handoff` 失败事件 + 心跳留痕，不重试不等待人工，残单留晨间；**锁退出即清**（本方持锁无论成败退出前释放，库级内聚禁残留）。

## 六、数据分析模块（L1/L2）

- **L1 过程数据（必选）**：账本事件计数（start/done/blocked/auto_decision/escalation/day_handoff）+ 单均收口时长；载体 `day_metrics.py l1_metrics`（损坏行 fail-closed）。
- **夜间 L1 信号口径（v1.2 增补）**：夜间专属信号量化并入本技能 `day_metrics.py night_metrics`（单一出处纪律，禁第三个指标脚本）——账本面（relay_created/trigger_check/blocked 等，fail-closed）+ 心跳运行面（yield-mutex/takeover-stale-lock/unconfirmed-blocked/看门狗补派/superseded 等，容错计数）；`--night` 开关输出；夜间信号只入心跳不入账本（12-25/12-26 实录），心跳行格式跨代不齐用子串匹配。v1.4 口径注记：夜跑执行层手册 v3.0 起取消强制心跳行，历史心跳行仅作兼容统计；白班交接事件型运行面留痕（day-handoff）与夜跑存活心跳不同源，不构成无心跳模式回退。
- **L2 靶场口径（按授权启用）**：attempts = success + attack_failure；`transport_error`/`timeout`/`scope_denied` 不计入攻击失败；Wilson 95% 上界 = `day_metrics.wilson`（与 glue/proof 代数恒等，测试逐点断言；本模块零 glue import）。
- **反哺规则**：高成功率增益 + 依赖就绪 + 低工时排前；同类 blocked 连续 ≥2 次 → 降拆解粒度；transport_error 高发 → 优先稳定性工单；全量耗时上升 → 控制同夜全量允许单数。
- 产物：`.planning/stages/day-shift/<date>_analysis.md` + 账本 `day_analysis` 事件；分析只产推荐，不自动改 SSOT/已标终态行。

## 七、红线（违者即停）

- 所有执行经 `glue/run.py`；本技能两个脚本属编排层工具（零生产代码改动，零引擎 CLI 调用）。
- 夜跑执行层/监控层/部署层恒量禁改；交接只写队列与账本，不改恒量语义（手册 2.6 节接口条款为准）。
- 锁唯一载体 = `.workbuddy/night-relay.lock`（gitignored；落盘前 check-ignore 复验）；日班普通开发不持锁，仅 D5 临界区持锁。
- 未确认确认点禁入夜队列 pending；夜间 unconfirmed-blocked fail-closed 防线不因交接豁免。
- 账本 append-only 单写者；写前 fetch + 重读 + 最小写窗；发现 superseded 退出不覆盖。

## 八、自动验证

```bash
python .planning/skills/day-shift-ops/scripts/validate_skill.py
```

退出码 0 = 通过（落位/frontmatter/八节/六检函数/残单分类/手册接口条款/发布面零复制/禁 glue import）。测试载体 = `tests/governance/test_day_shift_skill.py`（21 用例：六检结构、分类矩阵、骨架、dry-run 零写面、L1/L2 口径、Wilson 恒等、手册接口、发布面红线）。

## 记录

- 2026-12-31 v1.4：白班定标准 + 夜验薄指针衍生（用户方案确认）——5.1/5.2 残单分类与 G2 锁仲裁阈值随手册 v3.0 同步 150→120min / 90→75min（handoff_gate.py ORPHAN_STALE_MIN/STALE_LOCK_MIN 联动）；第三节第 7 条薄指针引用手册 v3.0 2.1.A/2.1.B④ 与 night-relay-ops doctor F4 三重现势判据（不复制判据原文）；第六节增口径注记（夜跑无强制心跳 vs 白班交接事件型留痕）；wake-words 入口版本联动 1.4。并发互斥与数据完整性底座（锁原子性/最小写窗/禁触 status 列/账本单写者）零变化。
- 2026-12-29 v1.3：会话与后台任务清算自检（用户问询「交接时另外的会话为何不能正常结束」驱动 · 决策 188 对偶沉淀）——交接六检 → 七检（G7 `g7_background_cleanup`：会话后台任务逐项 stopped / keep_with_reason 带理由，未申报 fail-closed，禁静默滞留）；run_handoff 增 session_ctx 参数 + CLI --session-ctx-json；手册 v2.9 2.8 节 A 判据为夜侧对偶出处；测试 V13 契约类（TDD 红→绿）；wake-words 入口版本 1.3 联动。12-29 实录 = watcher ut5f0J PR 轮询滞留无处置留痕。提交锚见本 PR。
- 2026-12-27 v1.2：夜验 ← 白班对齐白班侧（ops-improvement-loop 闭环 · 用户确认执行）——第三节 +7 排障先例薄指针（夜验决策表单向引用）+ 分层判据出处薄指针（chapters/00 0.4 节）；第六节增夜间 L1 信号口径（night_metrics 双源并入 day_metrics.py 单一出处，--night 开关）；测试 +8 用例（契约 7 + 心跳信号 1）。
- 2026-12-27 v1.1b：队列识别兼容（用户拍板目标「对接后续夜跑 skill 创建的任务队列」· 真实夜跑暂不执行）——_resolve_queue 多队列共存改在飞优先（禁字典序盲取，12-27 实录 CDE 在飞 + F 批全 done 历史队列并存会误选）+ 多队列均含未完态 ValueError 歧义 fail-closed + 会话显式裁决载体（in_flight_queue_pending / g4 / run_handoff / CLI --queue-path）+ 台账代际格式兼容（v2.5 代 3 列 | # | 工单 | status | 与 v2.7 代 4 列通用：status 恒取末列）+ done（注记）形态按终态前缀判定；测试 37 用例；P4 真实仓回归 6/6（spike/p4_regression_check.py）。
- 2026-12-27 v1.1：交接缺口①②关闭（优化方案 `.planning/spike/day_shift_optimize_plan_2026-12-27.md` P2 用户拍板）——①apply 在飞检测 fail-closed（`in_flight_queue_pending` 谓词；在飞未全 done 拒 apply 强制走 append，防双派发）；②`--mode append` 分支 B 机械载体（持锁临界区重读 + 最小写窗追加 + 禁触 status 列自检 + 同 handoff_id 幂等 + 无在飞拒并提示 apply）；锁生命周期内聚（fail-closed 退出即清，TDD 抓出残留锁缺陷后修复）；测试 31 用例。手册 v2.7 零改动（append = 机械化既有 2.1.G 语义）。
- 2026-12-27 v1.0：初版落盘（用户拍板 5 项决策：全量残单交接/三触发合一/L1+L2 双域分析/手册仅增交接接口节 bump v2.7/命名 day-shift-ops 落 `.planning/skills/`）。TDD 红（23285fd）→ 绿笔实装三脚本 + SKILL.md。设计稿 = 同目录 DESIGN.md（v1.0，12 节）。
- 2027-01-02（纠错回写闭环 · L2 轻量 · 用户拍板四项推荐值）：接入 unified-format 8.4 节执行后纠错回写与交接物验真薄指针，全体技能生效；既有判据／门／流水线零改动（热路径豁免），未 bump 版本。
- 2027-01-02（确证行与反虚假闭环 · L2 轻量 · 用户拍板三项推荐值）：接入 unified-format 8.5 节确证行（CERT 三态）与反虚假三禁薄指针，全体技能生效；既有判据／门／流水线零改动（热路径豁免），未 bump 版本。
