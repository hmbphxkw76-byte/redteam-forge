# 夜跑接力运维契约（night-relay-ops）

> 版本：v1.0 | 2026-12-25 | 依据 2026-12-25 夜跑全链成功经验落盘（relay v1.4/v1.4.1 · 七单队列）。
> 定位：仓库级夜跑运维契约，入 git、不入发布面，**不是事实源**。事实源 = 各 automation prompt 原文 + 队列台账（`.planning/stages/night-relay/<日期>_queue.md`）；本文固化体系设计与已验证经验，供跨夜复制、人工接管与口径核对时对齐。
> 与既有入口边界：dev-workflow 管开发状态机 A→F+P5；必清（repo-sync-clean.md）管仓库同步清理；本文只管夜跑三层体系。三者互不触发、互不代行。

## 一、三层体系与权责（观察权 / 处置权分离）

| 层 | 载体 | 权责 | 节奏 |
|---|---|---|---|
| 执行层 | 派发机 automation（recurring） | 锁互斥+心跳 → 幂等闸门 → 单工单派发 → 并发安全收口 → 链式接力 | validFrom 锚 00:20 + HOURLY |
| 监控层 | 追踪器 automation（recurring） | 七项旁证只读采集 → 交叉判定 → 停滞判定 → 有界看门狗 → 快照落盘 | validFrom 锚 00:50 + HOURLY |
| 部署层 | 部署单 automation（once） | 晨间按台账终态部署明晚队列（残单排前） | 08:30 一次性 |

- 夜窗有界：00:20 / 00:50 → validUntil 07:59，之后由晨间 08:30 部署单接管。
- **观察权与处置权分离**：监控层默认零干预（只记录不处置），处置权归晨间部署单与用户；唯一例外 = 看门狗有界补派（§三）。

## 二、监控层七项旁证与判定（纯只读）

1. **七项旁证**：a 台账 status 列 / b `execution_log.jsonl` 新事件 / c `auto/*` 分支 + worktree / d 树态（main 且脏 = 异常；auto/* 或 worktree 脏 = 在飞正常）/ e 开放 PR / f 心跳日志 tail（调度层存活确定性证据）/ g 锁 + mtime（≤90 分钟 = 在飞正常）。
2. **交叉判定**：台账-证据一致性（如标 done 但无 workorder_done 事件/PR → 不一致）；在飞证据链 = ledger 新事件 ∨ auto/* 分支 ∨ open PR ∨ 新鲜锁 ∨ 首个 pending 单存在无终态 start，任一存在即非停滞。
3. **停滞判定（确定性口径）**：连续两轮满足六条件（ledger 零新事件 + 心跳零新增 + 无 auto/* 分支 + 无 open PR + 锁缺失或陈旧>90min + 台账零变化）且队列未全 done 且无 blocked/deferred → ⚠️ 报警。**单轮无变化不报**；只读生产单前半程零 ledger 痕迹但锁在/心跳在 = 在飞正常。
4. **快照落盘**：追加 3–8 行至 `.workbuddy/night_relay_monitor_<日期>.md`（`== HH:MM 巡检 ==` 格式）；写入前 `git check-ignore` 复验，未忽略则只输出报告不落盘（严禁弄脏工作树）。

## 三、看门狗有界补派（零干预红线的唯一例外）

- 触发仅限停滞判定成立；用 automation_update 建 once 补派单（scheduledAt = 当前+3min），prompt = 补派规约**逐字复制**（含锁互斥/让行/幂等闸门/停链/收口全协议）。
- 有界纪律：同一停滞期至多 1 次；全晚累计 ≤2 次；补派后下一轮仍零痕迹 → 记「深度停滞（补派无效）」并停止补派，留晨间处置；每次补派必记入快照。

## 四、运行机制实录（跨夜复制的硬约束）

- **错峰实现**：调度器 RRULE 仅小时级（BYMINUTE 无效），:20/:50 错峰靠 **validFrom 锚点**（派发 00:20 / 巡检 00:50）+ `FREQ=HOURLY;INTERVAL=1` 实现近似整点错位，非调度器精确保证。
- **执行层防双发四闸**：锁互斥（`set -C` 原子建锁；锁在 mtime≤90min 让行、>90min 接管）+ 新鲜让行（ledger 尾事件 <5min 且非本方）+ 长时在飞让行（无终态 start <150min；超时视为遗弃接管）+ 幂等闸门（台账终态直退）。
- **账本写序列化**：写台账/账本/execution_status 前必 `git fetch` + 重读最新副本落笔 + 与本批产物同 commit 最小写窗；发现他方已标终态（superseded）→ 退出不覆盖不重复收口。
- **收口协议**：PR → CI 四绿 → merge 前核 checks 存在 + main==PR base（陈旧 → 等 ≤10min 复检 / `gh pr update-branch` 非 force → 复验后再并）→ rebase merge → ledger merge 事件 + bookkeeping 提交直推 main（非 FF 被拒 → rebase 后同方式重推一次，仍拒走 PR）。
- **链式接力**：merge 收口后队列有 pending 且 <07:40 → once +10min 接力单（prompt 全文复制；每链节全新单会话，保单会话单工单纪律）。
- **prompt 全自包含**：队列路径、日期、窗口边界逐字入 prompt；跨夜口径修订（如 PR #193 设计内遗留除外标注）随队列迭代写入新 prompt，不改旧 prompt。

## 五、坑位与载体选型

- 快照/心跳/锁仅限 `.workbuddy/`（整目录 gitignore，.gitignore:20）；任何落盘前必须 `git check-ignore` 复验。
- 监控知识载体 = **documents 契约文档（本文）而非 skill**：操作逻辑已活体化于 automation prompt，skill 教操作是冗余；且 `.agents/skills/` 为攻击面资产体系（命名 10 硬规则 + CI），运维文档禁混入。skill 升级触发：跨仓库复用 → 用户级 skill；巡检/解析脚本化 → `.planning/skills/` 形态（参照 framework-review）。
- 旁证口径以 prompt 原文为准（v1.4 五项 → v1.4.1 七项新增 heartbeat/lock 两项）；本文与 prompt 冲突时改本文。
- 停滞判定勿用「盘上零活动时长」模糊口径，用六条件 + 连续两轮的确定性口径（12-24 版已废弃）。

## 六、跨夜复制四件套

新夜 = 队列文件（`<日期>_queue.md`，含工单顺序+状态台账+全局纪律+红线+各单执行指令）+ 派发机（recurring · validFrom 00:20）+ 追踪器（recurring · validFrom 00:50）+ 部署单（once · 08:30）。四件套 prompt 全自包含，红线从队列文件原文逐字引用，禁凭记忆复述。

## 记录

- 2026-12-25 v1.0：按当日夜跑全链成功经验落盘；口径核对钉死两处（五项 → 七项旁证；零干预红线 + 看门狗唯一例外）；错峰机制实录（validFrom 锚点，非 BYMINUTE）；载体选型 = documents 契约模式，双落（本文 + 云记忆方法论一条）。
