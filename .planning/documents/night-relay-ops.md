# 夜跑与定时自动化实例化手册（night-relay-ops）

> 版本：v3.0 | 2026-12-31 | 泛化改版：适配任意开发需求的夜跑与周期性自动任务 campaign，不绑定特定队列或日期；v2.1 增决策自主权原则（§一）；v2.2 增首触发规则与 nextRunAt 核验（§四/§五）；v2.3 增机制验收自测恒量（2.4 节，S4/§五 联动）；v2.4 增无人值守特别规则（§一 + 2.3.D 预确认清单 + 2.1.E unconfirmed-blocked + 2.4 节 G 项）；v2.5 增闭环治理（2.1.F 收口路径恒定化 + 2.1.B worktree 清理防线 + 2.5 节写面所有权 + S4 版本对齐 + §五 晋升管线）。 v2.6 增 CI 失败处置分叉（2.1.F：噪声归因最低证据 = 本地全量同口径 EXIT 0；Admin merge 前置 = 根因闭环证据链）。v2.7 增日→夜交接接口（2.6 节，与 day-shift-ops 技能对接——夜跑执行层/监控层/部署层恒量零变化）。v2.8 增夜→日反交接口（2.7 节，覆盖判定三态机械判定 + 桥接载体明文化 + 严格派单窗窗口唯一载体 validFrom/validUntil——用户 2026-12-29 问询「交接为何困难」驱动，决策 187）。v2.9 增会话与后台任务清算（2.8 节，执行层物理清算 + 监控层滞留观察 + 部署层注册表卫生 + 2.4 节七项→八项——用户 2026-12-29 问询「交接时另外的会话为何不能正常结束」驱动，决策 188）。v3.0 增无心跳执行效率优化（2.1.A 取消强制心跳行 + 锁陈旧 90→75min、2.1.B④ 遗弃 150→120min 且无 open PR/无远端 auto/* 分支、2.2.A f 旁证改快照+注册表、2.2.C 六条件→五条件、2.8.A 清算改挂账本终态事件摘要/快照——用户 2026-12-31 方案确认；AB-13 173min / AB-14 ~205min 遗弃实测，5 个执行体复用同型变通按 ops-improvement-loop 晋升恒量）。
> 定位：仓库级运维手册，入 git、不入发布面。两层事实源：**协议恒量**（§二，跨实例禁改）→ **每夜实例**（automation prompt 原文 + 队列台账，运行时唯一依据）。本文 = 实例化的生成源；实例与本文冲突时，先核 prompt 原文再修本文。
> 边界：dev-workflow 管开发状态机 A→F+P5；必清（repo-sync-clean.md）管仓库同步清理；本文只管定时自动化 campaign（夜跑 = 默认形态；周期性扫描类任务同构适配）。三者互不触发、互不代行。

## 一、三层体系与权责（观察权 / 处置权分离）

| 层 | 载体 | 权责 | 节奏（参数见 §三） |
|---|---|---|---|
| 执行层 | 派发机 automation（recurring） | 锁互斥（无心跳）→ 开工四闸 → 幂等闸门 → 单工单派发 → 并发安全收口 → 链式接力 | validFrom 锚 {{dispatch_anchor}} + HOURLY |
| 监控层 | 追踪器 automation（recurring） | 七项旁证只读采集（无心跳）→ 交叉判定 → 五条件停滞判定 → 有界看门狗 → 快照落盘 | validFrom 锚 {{patrol_anchor}} + HOURLY |
| 部署层 | 部署单 automation（once） | 晨间按台账终态产晨报 + 部署次夜队列（残单排前） | {{deploy_time}} 一次性 |

- 夜窗有界：recurring 全部设 validUntil={{window_end}}，此后由部署层接管。
- **观察权与处置权分离**：监控默认零干预（只记录不处置），处置权归部署单与用户；唯一例外 = 看门狗有界补派（§2.2.E）。
- **决策自主权（最小人工干预 · 用户 2026-12-25 拍板）**：工单拆解与技术路线由执行体自主择优定稿并执行，择优判据 = **高攻击成功率居首**（AI red team offender 实战口径）+ 最佳实践对齐 + 体系一致性；**人工确认仅限涉及架构调整的重大事项**（SSOT 升版、V1 边集/glue 运行时逻辑变更、目录结构重构、ADR 级阈值变更）；架构无关决策一律自主执行，事后经晨报审计留痕（revert 指引可回退）。
- **无人值守特别规则（用户 2026-12-25 拍板）**：夜跑全程零人工介入为目标。确认点**前移**——部署会话（用户在场时刻）产出预确认清单（每项 = 待确认事项 + 推荐选项 + 理由 + revert 路径），用户夜跑前一次性确认，确认记录逐字入队列头部授权依据；夜间执行体照记录执行，**禁再问**。夜间遇未预确认的确认点 → 该单 fail-closed 标 blocked（账本 workorder_blocked + 追踪器快照记 unconfirmed-blocked），不阻塞链上其他单，晨间按预确认或用户补确认后重派。确认点分类：架构调整类（§一 列举）必预确认；高影响不可逆操作（数据删除/凭据变更/对外发布）必预确认；其余一律自主择优执行 + 晨报事后审计。

## 二、协议恒量（跨实例禁改，实例化时逐字复制进 prompt）

### 2.1 执行层恒量（派发机）

A. **锁互斥（第一动作；无心跳；仅动 .workbuddy/ 下 gitignored 文件）**：原子建锁 `set -C; echo relay-<HHMMSS> > .workbuddy/night-relay.lock`；锁在且 mtime≤75min → yield-mutex 退出（本轮零仓内动作；处置入追踪器快照，禁写心跳行）；>75min → 覆盖接管记 takeover-stale-lock。**无心跳模式（v3.0）**：取消「每次触发必向 .workbuddy/night-relay-heartbeat.log 追加一行」的强制要求；互斥与并发安全只依赖锁原子性 + 账本 append-only + 2.1.G 写序列化，运行面观测由追踪器快照与部署层注册表卫生承担。退出前仅当锁属本方才 rm。

B. **开工四闸（任一不过 → 本轮 abort+原因终止，零仓内改动；处置入追踪器快照，禁写心跳行）**：① git fetch origin；② 主树净检查（脏 → `git worktree add ../<repo>-wd -b auto/<prefix>-<单号> origin/main` 隔离操作；**worktree 清理防线（v2.5）**：remove 前必须 `git status --porcelain` 为空——非空 = 有未提交工作，中止清理、快照记 worktree-dirty-suspended 并留待处置，**禁 force**，防丢失工作；空则常规 remove，Windows 下 Permission denied 时 git 已注销引用、物理目录可二次删除）；③ 新鲜让行（ledger 尾事件 <5min 且非本方所写 → yield-fresh 退出，防双发）；④ 长时在飞让行（首个 pending 单有 workorder_start 无终态且 <120min → yield-inflight 退出；**超 120min 且无 open PR、无远端 auto/* 分支** → 视为遗弃 abandoned，接管重派；存在 open PR 或远端 auto/* 分支 → 判 in_progress_continue 续收，禁判遗弃，防误杀在飞；机械载体 = night-relay-ops skill doctor_check.py F4，账本损坏行 fail-closed）。

C. **幂等闸门**：台账全 done → all-done 退出；当前单 in_progress（PR 已建未并）→ 续收（CI 绿 + base 核验 → rebase merge）→ collect 退出；blocked → blocked-standby 退出。

D. **单会话单工单纪律**：一次运行至多一个工单，完成或受阻即退，禁开下一单；测试只在持锁且经四闸确认无他方在飞时执行；全量仅队列明文允许的单可跑，且必须 scripts/run_full_suite.py 串行单发禁并行。

E. **停链协议**：任一判据不满足/命令非零/CI 红 → 该单标 blocked + ledger 追加 workorder_blocked（含失败摘要与已完成子步骤）→ 同批把台账下游全部标 deferred → 退出不重试。**含无人值守确认点判定**：工单执行中遇未预确认的确认点（架构调整类/高影响不可逆，且队列头部无对应确认记录）→ 账本 workorder_blocked + 追踪器快照记 unconfirmed-blocked → 按本协议停链（夜间禁等待人工、禁再问；链上其他单不受阻，后续由调度/接力照常派发）。

F. **收口协议（并发安全 · v2.5 路径恒定化）**：commit（信息含工单号）→ push（ssh 失败轮询 gh → git，各至多一次，同任务内禁重试已失败方式）→ **gh pr create 收口（恒定路径——main 已启用保护分支钩子，bookkeeping 直推 main 恒拒，禁再尝试直推；12-25 实测 4+ 执行体各空转一轮后晋升为恒量）** → CI 全绿 → merge 前核 checks 存在且 main==PR base（陈旧 → 等 ≤10min 复检一次，仍陈旧 gh pr update-branch 非 force → CI 复验 → 再核后 merge）→ **merge 策略：rebase merge 优先；被 GitHub 拒收（非 mergeable）时，`git diff origin/main <pr-branch> --stat` 树等价核验（空 = 内容已全在 main）后改 `--squash`（同树 squash 树不变，12-25 PR #207 实测）；树不等价 → update-branch 复验后再试** → 他方先并（MERGED）→ collect-done-by-other 幂等退出按成功口径 → merge 后 ledger merge 事件 + bookkeeping 分支建 PR 收口（同恒定路径）→ 树净 → 清锁。

**CI 失败处置分叉（v2.6 · 12-26 E 批次实录晋升）**：CI 红 ≠ 一律 blocked，按证据分三支——①**噪声归因最低证据门槛**：归因「runner 环境噪声/环境漂移」前必须本地全量单发同口径复跑（scripts/run_full_suite.py · 与 CI 同 discover 单进程口径）EXIT 0；未达门槛禁以噪声归因收口（12-25 E2/E3 实录：单文件绿 + 失败模块与 diff 文件级零交集即归因噪声——跨模块进程级污染〔env/全局单例/cwd〕两类检查均不可见，E4 全量 EXIT 1 反证为仓内确定性缺陷）。②**Admin merge 前置 = 根因闭环证据链**：全量同签名 EXIT 1 可本地复现（排除 runner 特有）+ 时间线对齐引入 commit（main 基线转红恰始于某 merge run）+ 组合复现/隔离对照实验，三件齐备方可 enforce_admins 临时关闭 → merge → 立即恢复核验 true → PR 评论全程留痕（12-26 E3 先例同型）；**根因未知时禁 Admin merge**，改停链留晨间。③正常路径维持 CI 全绿 merge；blocked 判据（本节 E）不变。

G. **账本写序列化**：写队列台账/execution_log/execution_status 前必 git fetch + 重读最新副本落笔 + 与本批产物同 commit 最小写窗；发现他方已标终态（superseded）→ 退出不覆盖不重复收口。

H. **链式接力**：merge 收口后队列有 pending 且 (now+10min) < {{relay_deadline}} → automation_update 建 once +10min 接力单，prompt = 本规约全文逐字复制（每链节全新单会话，保单工单纪律；锁互斥防与整点触发碰撞，后到者让行）。

I. **防堆积四因子免疫**：单会话单工单（防上下文耗尽）/ 工单外零写作（防范围蔓延）/ 全量单发（防并行互踩）/ 锁+写序列化（防双发丢更新）。

### 2.2 监控层恒量（追踪器）

A. **七项旁证（纯只读，禁 fetch/pull/checkout/commit/push/建删任何文件；无心跳）**：a 读队列台账 status 列 / b tail execution_log 提取上轮快照后新事件（workorder_start/done/blocked、decision、merge 等）/ c 当前分支 + auto/* 分支 + worktree list / d git status --porcelain（main 且脏 = 异常；auto/* 或 worktree 脏 = 在飞正常）/ e gh pr list --state open（网络失败重试一次，仍失败记 gh_unavailable 不算异常）/ f **追踪器快照 + 部署层注册表卫生核对**（替代原心跳 tail：调度层存活证据由 2.8 节 C 注册表核对与上轮快照增量共同承担）/ g 锁 + mtime（在且 ≤75min = 在飞正常；缺失或陈旧 >75min 记录之）。

B. **交叉判定（写进快照）**：台账-证据一致性（如标 done 但无对应 workorder_done 事件/PR → 不一致）；在飞证据链 = ledger 新事件 ∨ auto/* 分支 ∨ open PR ∨ 新鲜锁 ∨ 首个 pending 单存在无终态 start，任一存在即非停滞；全 done → ✅ 夜链全部完成；存在 blocked/deferred → 列残单号与失败摘要，注明晨间部署单按残单排前规则处置。

C. **停滞判定（确定性口径 · 五条件）**：连续两轮满足五条件（ledger 零新事件 + 无 auto/* 分支 + 无 open PR + 锁缺失或陈旧>75min + 台账零变化；机械载体 = night-relay-ops skill doctor_check.py `stall_five_conditions`）且队列未全 done 且无 blocked/deferred → ⚠️ 报警；**单轮无变化不报**；只读生产单前半程零 ledger 痕迹但锁在/存在无终态 start = 在飞正常。

D. **快照落盘**：追加 3–8 行至 .workbuddy/night_relay_monitor_{{date}}.md（`== HH:MM 巡检 ==` 格式：台账状态一行 + 新事件一行 + 判定一行 + 补派动作一行如有）；写入前 git check-ignore 复验，未忽略则跳过落盘只输出报告（严禁弄脏工作树）。

E. **看门狗有界补派（零干预唯一例外）**：仅停滞判定成立时触发——automation_update 建 once 补派单（scheduledAt = 当前+3min），prompt = §2.1 执行层恒量全文 + 队列文件原文（第一动作快照记 watchdog-fired；name 注 watchdog）；有界纪律：同一停滞期至多 1 次（自首次报警至出现新进展痕迹止）、全晚累计 ≤2 次、补派后下一轮仍零痕迹 → 记深度停滞停止补派留晨间处置；每次补派必记入快照。

### 2.3 部署层恒量（晨间部署单 · once）

A. 读前夜队列台账终态 + execution_log 夜间事件全集 + 追踪器快照，产**晨报五节**：台账总览 / 代表单执行实录 / 夜链审计项（异常与修复）/ 待晨间动作 / revert 指引。
B. **部署次夜队列**：按晨间用户确认与残单排前规则写新队列文件（结构见 §四.S2）；授权依据（用户预授权留痕）与前夜实况逐字入头部；残单（blocked/deferred/待审计项）排晨间处置或在用户确认后排入新队列。
C. **落账收口**：decision 行 + deployment 事件 + bookkeeping 提交直推 main，晨报与队列同 PR 收口（先例 fa7215b）。
D. **预确认清单（无人值守特别规则 · 部署层职责）**：S1 拆解时逐工单标注确认点（无 / 预确认项 / 留晨间项）→ 部署会话汇总为预确认清单（每项 = 待确认事项 + **推荐选项** + 理由 + revert 路径），随部署呈用户 → 用户确认后，确认记录逐字写入队列头部「预确认记录」段 → 夜间执行体照记录执行禁再问（2.1.E unconfirmed-blocked 兜底）；未获确认的预确认项不得排入夜队列（改留晨间或降级为自主执行工单）。

### 2.4 机制验收自测恒量（部署层 · S4 实例化与机制修订后复检逐项实测，方法零仓内改动）

协议恒量（§2.1/§2.2）回答「该有什么」，本节回答「怎么证明有效」——恒量入 prompt ≠ 机制生效；凡实例化（S4）或机制修订后逐项实测留痕，任一项不过 = 不部署（12-25 实录：六项全过方准日间首发；v2.9 起八项）。

A. **锁原子性实测**：对独立实验路径双建锁——`( set -C; echo t1 > lock )` 成功后再试 `( set -C; echo t2 > lock )`，必须 EEXIST 阻断且首写内容未被覆盖；实验路径属 gitignore 面内，用后即删。
B. **运行面隔离实测**：锁/心跳/监控快照/实验残留等运行时产物路径逐一 `git check-ignore`，全部命中方通过（现势锚：.gitignore:20 整目录忽略 `.workbuddy/`）；任一未命中 = 会弄脏工作树 = 阻断部署。
C. **账本完整性实测**：execution_log.jsonl 全量逐行 JSON 解析 invalid=0；decision_id/事件序列无空洞；append-only 实测 = 与 origin 对照无历史改写痕迹。
D. **收口路径就绪实测**：gh 认证有效、main CI 基线最近 run 全绿、checks/base 核验命令可执行；并发收口协议（§2.1.F）与账本写序列化（§2.1.G）已在派发机 prompt 逐字在位。
E. **兜底链在位实测**：追踪器 prompt 含停滞判定确定性口径（§2.2.C 六条件 + 连续两轮）与看门狗有界补派（§2.2.E：同期 ≤1 次/全晚 ≤2 次/无效即停）；部署单 prompt 含晨报五节与残单排前（§2.3.A/B）。
F. **调度锚点实测**：注册后逐一核验 nextRunAt == 目标首发（首触发 = validFrom+1h，§五）；recurring validUntil 与部署单 once 时刻衔接无间隙无重叠；主树干净、无非设计内野分支/残锁。
G. **预确认完备性实测（v2.4 无人值守规则联动）**：队列文件确认点标注 100% 兑现——每条「确认点:」行必须带「预确认: <记录>」或「留晨间」；未获确认的预确认项不得在队列 pending 工单中出现；无任何标注的队列记 PASS(有保留)（向后兼容 v2.3 前队列）。机械化载体 = night-relay-ops skill preflight G 项。
H. **注册表卫生实测（v2.9 · 2.8 节 C 判据联动）**：automation 注册表三核对——已消费 once 无残留（上一日部署单/接力单/首发单逐个比对，消费即 delete）；次夜部署单 once 在位（scheduledAt == {{deploy_time}}）；recurring validUntil 与部署单衔接无间隙。注册面不可脚本直读 → H 项交互核验（preflight 打印核验指令，会话执行 automation_update(mode=list) 比对后记 PASS）；注册面缺失记 SKIP(有保留) 不阻断。机械化载体 = night-relay-ops skill preflight H 项。

### 2.5 写面所有权（v2.5 · 并发会话纪律恒量化）

多会话/多角色并发时，写面按本表认领；**零交集方可并行**，交集方让行或隔离（worktree 分支）。新角色进场先查本表认领写面，禁临场自行判断：

| 角色 | 独占写面 | 只读面 | 并行条件 |
|---|---|---|---|
| 执行层（派发机/接力） | 队列台账 status 列 + 工单代码面 + ledger workorder 事件 | 全仓 | 持锁期间独占 |
| 监控层（追踪器） | 仅 `.workbuddy/` 快照（append） | 全仓 | 恒可并行（纯只读+快照） |
| 部署层（晨间部署单） | 晨报 + 次夜队列 + ledger deployment/decision 事件 | 全仓 | 夜链全 done 后独占 |
| 维护会话（文档/技能/治理修订） | `.planning/documents/` + `.planning/skills/` + tests 载体 | 全仓 | 与执行层写面零交集 + worktree 隔离，收口走 PR |
| 日班会话（day-shift-ops，v2.7） | `.planning/stages/day-shift/` 分析产物 + 白天工单代码面 + ledger auto_decision/day_analysis/day_handoff 事件 | 全仓 | 普通开发不持锁；与在飞执行层写面零交集或 worktree 隔离；交接临界区持锁独占 |

- 12-25 实录：三方并发（执行层 M1–M4 + 维护会话 v2.3/v2.4 修订 + 他会话 PR #222）全程零冲突，写面认领 + 隔离验证有效——本节即该实录恒量化。
- 2.4 节七项自测对维护会话同等适用（改手册/技能后复跑 preflight + validate）。
- 日班会话进场先查本表认领写面（v2.7 增行）；其交接契约详见 2.6 节。

### 2.6 日→夜交接接口（v2.7 · 与 day-shift-ops 技能对接）

本节定义白天会话把残单交接给夜跑的接口契约；**执行层/监控层/部署层恒量（2.1/2.2/2.3 节）零变化**——交接只新增「队列写入方」与「触发源」，不改变夜间执行语义。机械化载体 = `.planning/skills/day-shift-ops/scripts/handoff_gate.py`（六检 fail-closed）。

A. **三触发**：T1 收工自动（用户收工指令/日间窗口结束/frontier 空）；T2 受阻即时（blocked 且根因属夜间链路可解除；根因未知留晨间，禁强交接）；T3 显式指令（「交接夜跑」）。三触发统一过同一交接闸门。

B. **残单分类（机械判定禁临场自行分类）**：`pending`/`blocked`/`deferred` → 交接；`in_progress` 有开放 PR → 白天续收（收工未并交接为续收单，夜跑 2.1.C 幂等闸门接续）；无 PR 且 start 超 120min → 遗弃接管口径（2.1.B ④）交接；新鲜孤儿 → 白天续收。

C. **交接六检（G1–G6，任一不过 fail-closed，不重试不等待人工，残单留晨间）**：G1 现势核查（fetch + HEAD==origin/main + 主树净）/ G2 锁仲裁（新鲜锁 ≤75min 让行、快照记 yield-handoff；陈旧锁 >75min takeover-stale-lock；本方原子建锁仅限交接临界区）/ G3 树与写面净（porcelain 空 + worktree 唯一，2.1.B 防线适用）/ G4 队列与预确认（残单确认点全兑现 + 既有队列预确认完备；未确认项禁入 pending，2.3.D 口径）/ G5 机制验收八项（本手册 2.4 节 = preflight_check.py EXIT 0 方过）/ G6 锚点与版本（注册后 nextRunAt == 目标首发，首触发 = validFrom+1h；在飞 prompt 代差显式声明，禁静默代差）。

D. **两种落盘分支（防双发）**：分支 A（无在飞队列或全 done）→ 写新队列（五节结构 = S2；同日多次交接后缀防覆盖）→ 注册四件套（S3；接力单由派发机自建）→ 核验 nextRunAt → 账本 `day_handoff` 事件。分支 B（在飞队列未全 done）→ **不新建四件套**；按写序列化（2.1.G：fetch + 重读最新副本 + 同 commit 最小写窗）追加残单行与预确认记录；他方已标终态 → superseded 退出不覆盖。

E. **幂等与失败语义**：同一 handoff_id 重入只校验不重复写；dry_run 模式零写面（不写队列不碰锁不注册 automation）；六检失败 → 账本 `day_handoff` 失败事件（含 blocked_gate）+ 追踪器快照留痕（无心跳）。

F. **预确认桥接**：白天确认结论（含推荐选项与理由 + revert 路径）逐字写入队列头部「预确认记录」段；夜间照记录执行禁再问（2.1.E unconfirmed-blocked 兜底不因交接豁免）。

### 2.7 夜→日反交接口（v2.8 · 晨间残单交接白班的机械判据）

2.6 节定义 day→night 方向；本节定义反方向——晨间部署单/白班会话面临「夜验残单要不要交接白班」时的机械判定，禁临场语义判断（12-29 实录：无此节时需逐单语义分析 + 用户问询裁定，固化后为三态查表）。

A. **覆盖判定三态（先查白班权威方案，禁直接开交接单）**：以白班当前权威闭环方案（现势 = `.planning/stages/audit-baseline-optimization-2026-12-28/closed_loop_plan.md`）为查表对象，逐残单号核对——
- **全覆盖**（全部残单均已在白班方案工单序列中，含映射声明）：**不交接**。晨报五节 + 残单排前次夜队列即夜→日桥接载体，禁另开交接单（防重复派发与 G4 队列歧义 fail-closed——同一残单若既入白班方案又开交接单即双派发）。
- **部分覆盖**：仅对差集残单补交接单（待确认事项 + 推荐选项 + 理由 + revert 路径）+ 账本 `day_handoff` 事件；被覆盖残单禁重复开单。
- **零覆盖**（白班方案不在位或完全未覆盖）：按 2.6 节全量交接六检走 day→night 反向不适用的兜底——残单全部留晨间用户处置，白班会话按 dev-workflow 排程消化。

B. **桥接载体明文化**：夜→日常态交接 = 三件套——①晨报五节（2.3.A，含夜链审计与 revert 指引）；②次夜队列头部「前夜实况」段（S2 ①，残单状态与失败摘要逐字）；③账本 deployment/decision 事件链。交接困难的历史根因 = 交接语义分散在晨报正文、队列头部与账本事件三处且无覆盖判定入口；本节将「查哪个方案、判哪三态、何时禁开单」集中明文化后，交接判定从语义分析降为查表。

C. **严格派单窗窗口唯一载体（12-29 决策 186 实测恒量化）**：夜跑如需严格派单窗（如 22:00–06:59），**禁用 rrule BYHOUR/BYMINUTE 白名单**（调度器 nextRunAt 按 now+1h 滑算，白名单被滑动语义吞没——12-29 实测 BYHOUR=22,23,0..6 仍 10:42 滑算）；唯一有效载体 = **validFrom/validUntil 锚定**（派发机 validFrom=当日 21:20 / validUntil=次日 07:00 → nextRunAt 实测 22:20；追踪器错峰 21:50 → 22:50）；每日晨间部署单重锚并核验 nextRunAt 实测值。白天在飞核查五点判零在飞：锁 + python 进程 + open PR + worktree + 账本末事件。

D. **日班确认与执行层确认点边界**：夜验「用户下指令即授权」口径（§一 决策自主权）与白班会话中的指令型确认互不预豁免——日班工单如涉及架构调整类确认点，须白班会话显式确认（AskUserQuestion 或显式「确认」），下指令不等于对该工单内部确认点的预确认；未确认项按 2.3.D 留晨间，禁入 pending。

### 2.8 会话与后台任务清算（v2.9 · 交接边界的会话退场契约）

12-29 实录归因：交接的**数据契约**（队列/晨报/六检）运转正常，但会话生命周期无清算契约——执行层收口协议只有逻辑退出（yield/all-done/collect/superseded），无物理清算步；会话内后台任务（watcher ut5f0J PR 轮询 ≤2h 实录）挂靠拖长会话寿命且无自检闸；once 注册表无卫生职责（已消费 5320dd9b 残留 ACTIVE + 次夜 6cd91713 缺失双实证）。本节按层补齐清算职责，**执行层收口/监控层只读/部署层职责的既有恒量语义零变化**——只增清算步，不改既有步骤。

A. **执行层物理清算（2.1.F 收口协议末步增补 · v3.0 无心跳改挂）**：merge 收口或本轮退出（yield/collect/blocked-standby/all-done）后，执行体**在账本终态事件写入之前**完成物理清算三步——①枚举本会话在册后台任务（PR 轮询 watcher/CI 轮询/全量子进程等待器）；②逐项处置：可停即停（TaskStop/终止等待），须留观者须携带理由声明「只读零写面 + 留观终点」；③清算结果并入**账本终态事件摘要字段**（实施时核对 ledger schema，禁新增事件类型、禁改 canonical SHA-256 签名语义）或追踪器快照（如 `bg-cleanup: 1 stopped, 1 keep(reason)`）。**禁静默滞留**——账本终态事件已写而后台任务未处置 = 协议违规（晨报审计项）。白班对偶载体 = day-shift-ops 交接七检 G7（`g7_background_cleanup`）。

B. **监控层滞留观察项（v2.9 旁证增补 · v3.0 无心跳归快照）**：追踪器巡检时观察会话任务注册表面——发现「非本方创建 + 存续 ≥2h + 零写面」的后台任务记**滞留嫌疑**（快照留痕 + 标注任务标识与 kind），**只记录不处置**（观察权/处置权分离不变）；处置建议归晨报，由部署层或用户执行。滞留嫌疑连续 ≥2 轮同任务在册 → 快照升级为「建议清算」并点名责任层。

C. **部署层注册表卫生（2.3 节职责增补 + 2.4 节 H 项）**：晨间部署单在产晨报与部署次夜队列之外，增补**注册表卫生步**——①`automation_update(mode=list)` 全量比对：上一日已消费的 once（部署单/接力单/首发单）必须显式 delete（平台不自动回收，12-29 实测 1d9d3784 靠显式删除清理、5320dd9b 消费后残留 ACTIVE）；②次夜部署单 once 在位核验：缺失即补建（12-29 实录 6cd91713 于决策 187 会话操作后消失，属环境断点，补建依据 = 队列头部部署时刻参数）；③recurring 四件套锚点按 2.7.C 重锚口径核验。注册表卫生三步结果逐项写入晨报「待晨间动作」节留痕。机械化载体 = preflight H 项（`check_registry_hygiene`，注册面缺失 SKIP 语义 + PROMPT 交互核验）。

D. **平台能力边界（如实声明，禁臆造）**：宿主平台对 agent 会话进程的回收时机不由仓内代码控制——本节约束对象为**协议层行为**（后台任务处置留痕 + once 注册表显式回收 + 滞留观察），非进程级 kill；执行体不得声称或承诺「终结他方会话进程」，跨层处置仅限「报告 + 建议留痕」。

## 三、每夜参数表（实例化必填）

| 参数 | 默认值 | 说明 |
|---|---|---|
| date | — | 队列日期 |
| queue_path | `.planning/stages/night-relay/{{date}}_queue.md` | 唯一派发依据 |
| workorder_prefix | PDL-N…（可自定义，如 1226-M…） | 分支/提交/台账命名 |
| dispatch_anchor | 00:20 | 派发机 validFrom（错峰锚点） |
| patrol_anchor | 00:50 | 追踪器 validFrom（巡在 :20 派发的工单中段；**RRULE 仅小时级，BYMINUTE 无效**） |
| window_end | 07:59 | 全部 recurring 的 validUntil |
| relay_deadline | window_end − 20min | 接力链上界 |
| deploy_time | 08:30 | 部署单 once 的 scheduledAt |
| slot_window | 队列头部明文 | 有效槽位（如 01:05–07:05，每小时一个） |
| 红线 | 队列文件「全局纪律/红线」节 | 逐字引用禁改写；仓库级恒定红线（§四.S2 ③）每夜继承 |

## 四、实例化手册（六步）

**S1 需求拆解（自主定稿）**：任意开发需求 → 工单序列：严格顺序、每单「单小时可完成、可独立收口（PR 可 merge）、判据可机械核验」；强依赖冲突单不排同夜；禁单夜堆积（经验上限 ≤7 单/夜）。拆解与技术路线按 §一 决策自主权择优定稿，**默认不设用户确认轮**；仅当工单序列或内容涉及架构调整（§一 列举）时中止并请用户确认；拆解结果随队列落盘，供晨报事后审计。

**S2 写队列文件（唯一派发依据 · 五节）**：
① 头部元信息（性质 / 派发契约 / 有效槽位 / 授权依据 / **预确认记录**〔v2.4 无人值守规则〕/ 前夜实况）；
② 状态台账（表：# / 工单 / status ∈ {pending, in_progress, done, blocked}；blocked 不自动重试、下游标 deferred；PR 未并 = 未完成）；
③ 全局纪律（每单适用：开工方式 / 单工单纪律 / 测试口径 / 账本 append-only / 收口 / 停链 / 红线）；
④ 各工单明细（依据 = 引用路径+章节号禁复述规格 / 执行步骤 / 判据 / 特别红线）；
⑤ 后续夜排队预告（跨夜排程，防堆积）。
仓库级恒定红线每夜继承（现势）：chapters 正文与溯源括注禁改写 / 不动 spike 与既有 archive / skills 与根级两账本永久驻留 / 不改 glue 运行时逻辑与 V1 边集 / 禁 --purge --apply / 禁 force push 与 --no-verify / 账本 append-only 单写者。

**S3 创建四件套**（automation_update；接力单由派发机自行链式创建，不手工建）：
- 派发机：recurring · rrule=`FREQ=HOURLY;INTERVAL=1` · validFrom={{date}}T{{dispatch_anchor}} · validUntil={{date}}T{{window_end}} · cwds=<repo 绝对路径>
- 追踪器：recurring · 同 rrule · validFrom={{date}}T{{patrol_anchor}} · validUntil 同派发机
- 部署单：once · scheduledAt={{date+1}}T{{deploy_time}}
- prompt 生成：§2.x 恒量条款逐字复制 + §三参数注入 + 队列文件原文条款引用（禁凭记忆复述）；name 带仓库名、relay 版本、日期、单数（辨识与对账用）。

**S4 预检清单（go/no-go）**：队列五节齐备且红线逐字、授权依据留痕（用户下指令即授权；架构调整类须显式确认后方可部署）/ **预确认清单完备且确认记录入队列头部（2.3.D；未确认项不得 pending）** / **版本对齐检查（v2.5）**：在飞/将注册 automation prompt 的恒量版本标记 == 手册现版本；不一致二选一——重注册 prompt（automation_update 改 prompt 属允许操作）或队列头部显式声明代差窗（写明「本队列按 vN 恒量运行，vN+1 差异点 = …」），禁静默代差 / 主树干净且 .workbuddy/ 经 git check-ignore 实测 / 四件套数量、锚点、窗口、once 时刻逐一核对，注册后 nextRunAt 实测 == 目标首发（首触发 = validFrom+1h，见 §五；错峰 = validFrom 锚点近似错位，真隔离靠锁互斥+让行闸）/ main CI 基线绿 / 停滞判定与看门狗口径已入追踪器 prompt（防监控静默）/ **机制验收自测（2.4 节）八项逐一实测全过**（锁原子性 / gitignore 隔离 / 账本完整性 / 收口路径 / 兜底链 / 调度锚点 / 预确认完备性 / 注册表卫生——H 项交互核验语义见 2.4 节）。

**S5 夜间运行**：派发机每小时触发 → 四闸 → 一单收口 → 接力；追踪器每小时巡检落快照，异常只记录；**全窗零人工介入（预授权 + 预确认记录范围内）**——夜间遇未预确认确认点按 2.1.E fail-closed blocked，禁等待禁再问。

**S6 晨间闭环**：部署单 {{deploy_time}} 触发 → 晨报五节 + 残单排前 + 次夜队列部署 → 用户晨间处置待办（审计/评审/拍板——属事后审计，非事前干预；**unconfirmed-blocked 残单 = 用户补确认或改工单后重派**）→ 下一夜循环或收束归档。

## 五、坑位与载体选型

- 快照/心跳/锁仅限 `.workbuddy/`（整目录 gitignore，.gitignore:20）；任何落盘前 git check-ignore 复验。
- **严格派单窗唯一载体 = validFrom/validUntil**：BYHOUR/BYMINUTE 白名单被 nextRunAt 滑算吞没（12-29 实测），窗口锚定与晨间重锚口径见 2.7 节 C。
- **once 生命周期 = 显式回收（v2.9）**：平台不自动注销已消费 once——已消费部署单/接力单/首发单由下一轮部署单按 2.8 节 C 显式 delete；次夜部署单缺失即补建（12-29 双实证：1d9d3784 靠显式删除清理 vs 5320dd9b 消费后残留 ACTIVE + 6cd91713 会话操作后消失属断点）。机械化载体 = preflight H 项。
- 错峰靠 validFrom 锚点非 BYMINUTE（调度器不支持分钟级）；错峰只是近似整点错位，隔离的真保障 = 锁互斥 + 让行闸，不是时刻。
- **调度器首触发 = validFrom + 1h**（12-25/12-26 两次实测：00:20→01:21、22:01→23:01）；实例化时 validFrom = 目标首发 − 1h，注册后必须核验 nextRunAt == 目标首发（12-26 决策 158 实录：validFrom 22:01 首发滑至 23:01，锚点前移 21:01 修正）。
- 停滞判定禁用「盘上零活动时长」模糊口径（12-24 版已废弃），v3.0 起用五条件 + 连续两轮确定性口径（取消心跳零新增行条件；机械载体 = night-relay-ops skill doctor_check.py `stall_five_conditions`）。
- CI 轮询判定必须显式复核完整 statusCheckRollup，禁依赖简化计数脚本（12-25 实测简化 jq 误报全绿，merge 前复核拦住）。
- **机制有效性靠实测不靠声称**：恒量写入 prompt ≠ 机制生效，S4 必须跑 2.4 节自测留痕（12-25 实录：锁双建 EEXIST / ledger 全量解析 0 损坏 / check-ignore 全命中，三项实测通过后方准首发）。
- **错峰锚点的滑动语义**：recurring 修改 validFrom 后 nextRunAt = 更新时刻 +1h（非新锚点整点）；日间提前启动场景推荐 once 首发单（prompt = 派发机全文逐字）+ recurring 转后备触发，三源并发（首发单/接力链/recurring）由锁互斥 + 四闸让行兜底，属设计内冗余而非缺陷。
- **文档内部节引用勿用 §数字形态**：§数字引用在带全局锚点校验的仓库（lint_arch_refs：v6.8 章锚点 ∪ 冻结清单并集判可解析）会被判悬空——本文档既有 2.1–2.3 节引用可解析纯属与 SSOT 锚点撞号，内部节交叉引用一律用「N.N 节」或名称形态（12-25 实录：v2.3 四处 2.4 节引用被 CI 锚点 lint 拦截后改写）。
- **CI 红本地绿先全量再归因（v2.6）**：跨模块进程级污染（测试 env 泄漏/全局单例/cwd）在单文件复跑与文件级 diff 交集两类检查下均不可见（12-26 E2 实录：with_keys() 设 ACTIVE_KEY 零还原 → 字母序 discover 污染父进程 → 审批 CLI 子进程 fail-closed exit 2）；诊断四步 = 组合字母序复现 / 泄漏源 os.environ 全局写入无还原 / main 转红时间线对齐 merge commit / 同签名两跑排除环境噪声（决定性验证载体 = 修复单组合复跑红→绿，F1 PR#236 实录 130 tests）。
- 载体选型：本文档 = documents 契约模式而非 skill（操作逻辑已活体化于 automation prompt，skill 教操作冗余；`.agents/skills/` 为攻击面资产体系，运维文档禁混入）。升级触发：跨仓库复用 → 用户级 skill；巡检/解析脚本化 → `.planning/skills/` 形态（参照 framework-review）。
- **实测先例 → 决策表 → 恒量晋升管线（v2.5）**：变通/经验的载体分级 = 会话记忆（单会话便利）→ skill 决策表行（跨会话排障，附实测先例）→ 协议恒量（跨执行体强制）。**晋升触发：同一变通被 ≥2 个执行体复用 = 必须晋升恒量**（12-25 实录：bookkeeping-PR 收口被 7+ 执行体各临场变通、直推死路径空转 4+ 次 → v2.5 恒定化）；影响部署 go/no-go 的判据 = 必须进 2.4 节自测项机械化（载体 = night-relay-ops skill preflight）；治理迭代全流程载体 = `ops-improvement-loop` skill（七相闭环 P0–P6 + 终态机械化核验 terminal_state_check.py）。
- prompt 与本文冲突 → 先核 prompt 原文（运行时事实源）再修本文；口径修订随队列迭代进新 prompt，不改在飞旧 prompt。

## 六、实例台账（单行/夜）

- 2026-12-25：七单队列 PDL-N1–N7 · relay v1.4/v1.4.1 · 7/7 全 done · 全晚看门狗补派 0 次 · 本手册 v1.0 依据。
- 2026-12-26：两单队列 1226-M1/M2 · 部署单 fa7215b 预授权落地 · 口径修订示例：PR #193（weekly-scan）设计内遗留除外标注随队列入新 prompt；派发窗提前至 12-25 22:01（决策 158 用户拍板）· 首触发=validFrom+1h 锚点修正（21:01→首发 22:01 实证）· 晨间部署单补注册（89686207 · 08:30 · 四件套补齐）。
- 2026-12-26（E 批次 + F 队列）：E 批次 19:00 起 E1/E2/E3 done · E4 blocked（00:40 · E2 env 泄漏根因）· E5–E7 deferred · 看门狗 0 补派；用户 09:20 指令提前起跑 → F1 done（PR#236 · 组合复跑红→绿决定性）+ F 队列链式续推；同日维护会话 bump **v2.6**（CI 失败处置分叉晋升恒量 · 决策 163）。
- 2026-12-25（日间）：用户指令提前首发 11:30（once 首发单 = 派发机全文逐字 · recurring 转后备触发）· 首发前机制验收自测六项全过（锁双建 EEXIST / check-ignore 全命中 / ledger 253 行 0 损坏 / CI 基线绿 / 兜底链在位 / nextRunAt=11:30 实测）· 11:33:20 心跳 dispatch M1 成功 · 验收方法泛化入册（v2.3）。
- 2026-12-31（日间 · DRILL-1231 功能验证演练）：日间 once 首发（scheduledAt 11:20 实测触发 11:22:27 · 手册 v3.0 无心跳恒量首次实弹 · 单工单自主执行零确认点）· 全链实测：once 触发 11:22:27（+2.5min vs scheduledAt）/ lock-acquired 11:23:03（relay-112303 原子首获）/ workorder_start 11:24:56 / PR opened 11:26:41（PR #409）/ CI 绿 4/4（static-checks/arch-docs-consistency/smoke-test/evidence-drill 全 SUCCESS）/ merge 11:31:53（rebase → main 3940f81）/ workorder_done 14:54 / 清算 14:54（锁释放 + 注册表核查：演练 once 消费后零残留）· once 触发→merge 净时长 9min26s · merge 后终态事件因前执行体会话中断未落账，由续收口会话（day-shift-drill-closeout-2026-12-31 · 锁 relay-145352）按中断恢复协议补记（workorder_done/merge 事件追加 + 本行终值回填 + 队列 status 终态，均走 bookkeeping PR）· 四闸实测：fetch OK main==origin 73c3a79 / 主树脏（队列文件 + spike 日志未跟踪）→ worktree 隔离 redteam-forge-wd / 账本尾 10:49:15 无新鲜让行 / 无本单在飞事件（AB-16 终态在册）· v3.0 无心跳实证：全程零心跳行写入，互斥与观测仅靠锁原子性 + 账本 append-only + 写序列化（2.1.A 口径）· 台账行为实例记录非恒量变更，手册版本号不 bump。

## 记录

- 2026-12-31 v3.0：无心跳执行效率优化（用户 2026-12-31 方案确认 · 白班定标准 + 夜验薄指针衍生）——2.1.A 取消强制心跳行、锁陈旧 90→75min；2.1.B④ 遗弃 150→120min 且须无 open PR、无远端 auto/* 分支（防误杀在飞），三重现势判据机械载体 = doctor_check.py F4（classify_inflight_disposition / doctor_inflight_disposition）；2.2.A f 心跳旁证改追踪器快照 + 注册表卫生、g 锁阈值 75min；2.2.C 停滞判定六→五条件（stall_five_conditions）；2.8.A 后台任务清算结果改挂账本终态事件摘要/快照（禁新增事件类型、禁改 canonical SHA-256）；2.6.B/C/E 白班对偶阈值同步 120/75min；day-shift-ops v1.4 + night-relay-ops v1.8 + wake-words 入口联动。实测先例 = AB-13 遗弃 173min（relay-222007→relay-012129）、AB-14 遗弃 ~205min（relay-021823→relay-052043），5 个执行体复用同型变通按 ops-improvement-loop 晋升恒量；正常单 AB-11 41min / AB-12 60min 为误判裕度基线。并发互斥与数据完整性底座（锁原子性/开工四闸/幂等闸门/写序列化/PR 收口/账本 append-only）零变化；F/H 项交互核验、S4 八项门槛与白班 G5 依赖不变。

- 2026-12-29 v2.9：会话与后台任务清算（用户问询「交接时另外的会话为何不能正常结束」驱动 · 决策 188）——增 2.8 节三判据（A 执行层收口末步物理清算：后台任务逐项处置+心跳终态行留痕，禁静默滞留；B 监控层七项旁证增 g 项滞留观察：≥2h 零写面非本方任务快照留痕只记录不处置；C 部署层注册表卫生：已消费 once 显式 delete + 次夜 once 在位核验 + 缺失补建）+ D 平台能力边界如实声明（协议层约束非进程 kill）；2.4 节七项→八项（H 注册表卫生实测，交互核验语义）；§五 增 once 生命周期坑位行；day-shift-ops v1.3 交接六检→七检（G7 后台任务清算自检 g7_background_cleanup）+ night-relay-ops v1.7 决策表 +1 行（注册表核查）+ preflight H 项。12-29 双实证 = watcher ut5f0J 滞留 + 5320dd9b 残留 ACTIVE + 6cd91713 消失；执行层/监控层/部署层既有恒量语义零变化。

- 2026-12-29 v2.8：夜→日反交接口（用户问询「交接为何困难、经验如何沉淀」驱动 · 决策 187）——增 2.7 节（覆盖判定三态机械判定 = 全覆盖不交接/部分覆盖补差集/零覆盖留晨间；桥接载体三件套明文化；严格派单窗窗口唯一载体 validFrom/validUntil 恒量化（BYHOUR 白名单被 nextRunAt 滑算吞没实测入册）；日班指令授权与工单内部确认点边界）；§五 增窗口载体坑位行。12-29 实录 = 决策 186（白班 closed_loop_plan.md 全覆盖 → 裁定不交接）+ 决策 187（本节固化）；执行层/监控层/部署层恒量零变化。

- 2026-12-27 v2.7：日→夜交接接口（用户拍板 day-shift-ops 5 项决策实施）——增 2.6 节（三触发/残单分类/交接六检 G1–G6 fail-closed/分支 A·B 防双发/幂等与失败语义/预确认桥接）；2.5 节写面所有权表增日班会话行；执行层/监控层/部署层恒量零变化。机械化载体 = `.planning/skills/day-shift-ops/`（handoff_gate.py 六检 + day_metrics.py L1/L2 + validate_skill.py；测试 tests/governance/test_day_shift_skill.py）。

- 2026-12-26 v2.6：CI 失败处置分叉晋升恒量（用户拍板「v2.6 全量沉淀」· 决策 163）——2.1.F 增三分支：①噪声归因最低证据 = 本地全量同口径 EXIT 0；②Admin merge 前置 = 根因闭环证据链三件（全量同签名 + 时间线对齐 + 组合对照实验）+ enforce_admins 关→merge→恢复核验 + PR 评论留痕，根因未知禁用；③正常路径与 blocked 判据不变。§五 增「CI 红本地绿先全量再归因」坑位行（E2 跨模块 env 污染实录 + 诊断四步法）；skill night-relay-ops v1.4 决策表 +2 行。触发依据 = 晋升管线 ≥2 执行体复用规则（同一判据 E2/E3/E4/F 队列 prompt 共 4 处引用）。

- 2026-12-25 v2.5：闭环治理（用户拍板全量闭环包）——2.1.F 收口路径恒定化（bookkeeping 直推 main 死路径剪枝：保护分支钩子下恒拒 4+ 次空转实测晋升恒量；merge 策略 rebase 优先/拒则树等价核验 squash #207 先例）+ 2.1.B worktree 清理防线（porcelain 非空禁 force）+ 2.5 节写面所有权恒量化（12-25 三方并发实录成文）+ S4 版本对齐检查（在飞 prompt 代差显式声明，禁静默代差）+ §五 晋升管线（≥2 执行体复用必晋升恒量）+ 载体增补 ops-improvement-loop skill（七相闭环）。

- 2026-12-25 v2.4：用户拍板无人值守特别规则——目标 = 夜跑全程零人工介入、任务有序完成、数据完整无缺；机制 = 确认点前移（部署时预确认清单含推荐选项 → 确认记录入队列头部 → 夜间照记录执行禁再问）+ 夜间未预确认确认点 fail-closed blocked（2.1.E，不阻塞链上其他单）+ 2.4 节增 G 项预确认完备性实测 + S2 头部增预确认记录段 + S4 六项→七项 + S5/S6 口径更新；择优判据维持高攻击成功率居首（AI red team offender 实战口径）。

- 2026-12-25 v2.3：用户问询驱动（六大实践原则是否在册 + 通用最佳实践模板）——增 2.4 节机制验收自测恒量（部署层六项实测：锁原子性/gitignore 隔离/账本完整性/收口路径/兜底链/调度锚点）；S4 增自测门槛；§五 增三坑位（实测不靠声称 / 错峰锚点滑动语义与日间 once 首发 / 内部节引用禁用 §数字形态）；实例台账增 12-25 日间首发行。12-25 实录：日间首发单 11:30 触发 M1 成功（心跳 11:33:20 dispatch M1），首发前六项自测全过。
- 2026-12-25 v2.2：交叉验证修正（决策 159）——调度器首触发 = validFrom+1h 规则入册（§五）+ §四.S4 nextRunAt 实测核验 + §六 12-26 实例行补全（决策 158 派发窗提前 / 锚点修正 / 部署单补注册四件套补齐）。

- 2026-12-25 v2.1：用户拍板写入决策自主权规则（尽量减少人工干预；择优判据 = 高攻击成功率居首 + AI red team offender 实战 + 最佳实践；人工确认仅限架构调整重大事项）——§一 增原则条、S1 改自主定稿默认无确认轮、S4 授权口径更新（下指令即授权）、S6 注明晨间处置属事后审计。
- 2026-12-25 v2.0：按用户泛化要求改版（「适配任意夜跑/自动任务」）——协议恒量/每夜参数分离、六步实例化手册、四件套模板采用「骨架+恒量全文」形态（用户拍板）、实例降为台账行、部署层恒量从产物证据重建（部署单为 once 已执行移除，晨报五节 + 队列五节结构实证）。
- 2026-12-25 v1.0：初版体系契约；口径钉死（五项→七项旁证；零干预红线+看门狗唯一例外）；错峰机制实录；载体选型双落（本文 + 云记忆方法论一条）。
