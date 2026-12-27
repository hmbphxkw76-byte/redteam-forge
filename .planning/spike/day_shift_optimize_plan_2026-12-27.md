# day-shift-ops 交接缺口优化方案（ops-improvement-loop 七相 · P0–P2 完成，P3 待启动）

> 状态：**方案已拍板（用户 2026-12-27 13:39 指令「确认这个方案」），P3 实施未启动（同指令「先不执行」）**。
> 缺口源：2026-12-27 13:34 S5 首跑可行性分析（会话留痕）；本文档 = P0–P2 产物载体。
> 晋升判定预置：单技能内脚本增强 → L2 载体（skill 脚本 + 测试用例），零协议恒量变更。

## P0 现势核查（2026-12-27 13:39 实测 · 只读）

- main `7ba5a60` == origin/main；主树 porcelain 0 项；worktree 唯一；`.workbuddy/night-relay.lock` 不存在（空闲）。
- 心跳尾部：`13:08:40 day-handoff blocked at G1`（S4 干跑首次尝试被拦）→ `13:12:20 dry-run ok`（分支隔离口径修复后通过）。
- CDE 队列在飞未全 done：D-02..E-05 残单 pending 在册 → **缺口①的双派发风险真实存在**。
- 主尾新事件（非本会话产物）：决策 176 + PR#284 merge（`4e75c47`，workorder_done 事件）——并行会话遗留工单（readme_drift 一线）已被他方实施收口；本方案零触碰、不依赖其内容。

## P1 缺口分析（对照 handoff_gate.py v1.0 实装）

| # | 缺口 | 证据 | 风险 | 时效性 | 建议载体 |
|---|---|---|---|---|---|
| ① | apply 模式缺「在飞队列分叉检测」：存在未全 done 的在飞队列时，apply 仍另写并行日队列 | `run_handoff` apply 分支仅做同文件幂等（`qpath exists → G4 拒`），无「在飞队列未全 done → 应走分支 B」判定 | **双派发**：两份队列同列同批工单，违反夜跑「唯一派发依据」恒量 | 阻塞 S5 首跑安全性（首跑前必须关闭） | L2：G4 判据收紧（fail-closed） |
| ② | 分支 B「写序列化追加」无机械载体：fetch + 重读 + 最小写窗（手册 2.1.G）纯会话手工执行 | 脚本 docstring 明示「分支 B 由会话按手册 2.1.G 执行，本脚本提供 g3/g4/g5 校验与骨架生成」 | 手工追加易发生写窗竞态、漏更新、写面越权（**台账 status 列属夜跑执行层独占写面**，手册 2.5） | 阻塞 S5 首跑执行效率与正确性 | L2：新增 `--mode append` |

## P2 拍板记录（用户 2026-12-27 13:39 确认）

1. **缺口① → G4 增强（fail-closed）**：apply 模式检测到在飞队列存在未全 done 工单 → 直接拒（`blocked_gate=G4`，提示强制改走 append/dry_run）；在飞队列不存在或已全 done → 分支 A 放行（现有分支 A 语义与幂等防重不变）。dry_run 模式不受影响（仍作全量校验）。
2. **缺口② → 新增 `--mode append`（分支 B 机械载体）**：复用 G1–G6 六检 → 持锁进临界区 → 原子执行「fetch → 重读在飞队列 → 最小写窗追加（新拆解工单行入工单明细节；交接声明/预确认记录入授权节）→ 台账一致性自检」。**红线：禁触台账 status 列（执行层独占写面，手册 2.5）**。append 无在飞队列可追时报错提示改用 apply（分支语义互斥 fail-closed）。
3. **夜跑侧零改动**（接收契约/幂等闸/锁仲裁/接口节均已覆盖）；晨报「交接接单回执」行为观察性增强，留 S5 首跑后按实际证据再议。
4. **revert 路径**：技能脚本回退 + 对应测试用例移除；手册 v2.7 零改动（append = 机械化既有 2.1.G 语义，零新增协议恒量）。

## P3 实施计划（待用户显式启动，本包禁自行开工）

- worktree 隔离：`git worktree add ../redteam-forge-dayshift-opt -b chore/day-shift-optimize-01 origin/main`。
- TDD 红（tests/governance/test_day_shift_skill.py 增用例）：
  - ① apply + 在飞队列未全 done → G4 拒（blocked_gate=G4 + 零写面断言：无新队列文件、锁零残留）；
  - ① apply + 无在飞/全 done → 分支 A 放行（既有用例回归护住）；
  - ② append 成功路径：重读 → 追加工单行 + 预确认记录 → **status 列逐字节零变化断言** → 锁退出即清；
  - ② append fail-closed：未兑现确认点工单拒（G4 既有语义复用）；无在飞队列拒并提示 apply。
- 绿：`handoff_gate.py` 增 `in_flight_queue_pending()` 谓词 + append 分支；`validate_skill.py` 断言同步；SKILL.md 记录节 bump v1.1。

## P4 验证计划（多层闸门）

1. 组件自测：test_day_shift_skill.py 全绿 + 双技能 validate EXIT 0。
2. 集成闸：架构三闸（lint_arch_refs / generate_arch_docs --check / generate_index --check）EXIT 0。
3. **回归原始问题**：① 对 CDE 现势实跑 apply → 确认被 G4 拒且零写面（原始症状 = 双派发隐患被阻断）；② append 对在飞队列真实追加演练 → status 列零变化 + 队列文件增量正确（原始症状 = 手工追加风险被机械化消除）。
4. 无回归：night-relay preflight 7/7 + 既有 22 用例全绿。

## P5 收口计划

PR（bookkeeping 禁直推 main）→ CI 四 job 全绿 → base/checks 核验 → rebase merge（拒则树等价 squash）→ 主树 pull → `terminal_state_check.py --repo . --expect "day-shift-ops"` EXIT 0。

## P6 沉淀计划

- SKILL.md 记录节 + README §7.1 版本行 bump v1.1（随实施 PR 同批）。
- day-shift-ops 故障决策表新增行候选：「apply 误写并行队列 → 防线 = G4 在飞检测」（附本方案实测先例）。
- 晋升判定：当前单执行体使用 → 维持 L2；若 night-relay 侧未来需要同型防线（≥2 执行体复用）→ 触发 L3 再议。

## 附：S5 首跑与此方案的关系

- 本方案①②关闭后，S5 首跑执行路径 = `dry_run 六检 → apply 预期被 G4 拒（在飞未全 done，防线生效验证）→ append 完成真实交接落盘`——即首跑同时成为 P4③ 的回归载体。
- S5 仍需用户显式指令（「交接夜跑」）+ 夜跑停机令处置（解除或确认仅交接半程），与本方案解耦。
