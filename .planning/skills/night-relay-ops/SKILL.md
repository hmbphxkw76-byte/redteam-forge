---
name: night-relay-ops
version: "1.8"
description: redteam-forge 夜跑/定时自动化 campaign 技能——夜跑部署、实例化验收、调度排障或机制修订时使用：机制验收自测八项机械执行（锁原子性/隔离面/账本完整性/收口路径/兜底链/调度锚点/预确认完备性/注册表卫生），故障模式决策表（锚点滑动/保护分支钩子/锚点 lint/账本序列化/rebase 拒收 squash 回退/worktree 生命周期/中断恢复协议/夜间未预确认确认点 fail-closed），排障辅助检 doctor_check.py 四检查（F1 调度锚点清单/F2 superseded advisory/F3 worktree 残留门禁/F4 无心跳三重现势判据），预确认清单操作流（无人值守特别规则），记录节（版本演进实测锚点），收口即验证；v1.6 增夜→日反交接覆盖判定与 validFrom/validUntil 窗口唯一载体行；v1.7 增注册表核查行（已消费 once 显式 delete + 次夜 once 在位核验，手册 v2.9 2.8 节 C 判据联动）；v1.8 增无心跳三重现势判据（手册 v3.0 2.1.A/2.1.B④：锁 75min / 遗弃 120min 且无 open PR 无远端 auto/* 分支 / 2.2.C 五条件 / doctor F4 载体），AB-13 173min 与 AB-14 ~205min 实测先例行。
---

# night-relay-ops 夜跑运维技能

> 定位：bookkeeping 层流程技能（参照 dev-workflow / framework-review 形态），不是事实源。**协议恒量唯一出处 = `.planning/documents/night-relay-ops.md`（v2.5+）**；本技能 = 恒量的机械化验收器 + 排障决策表，不复制恒量原文（禁凭记忆复述）。
> 落点：`.planning/skills/night-relay-ops/`；不得复制到 `.agents/skills/`（固定 20 攻击技能，受方案 §6.2 / V2 / G2 / G4 约束）。
> 调用：夜跑部署前（S4 门槛）、触发/调度异常排障时、机制修订后复检时；由夜跑部署会话或显式输入「跑夜跑验收自测」触发。
> 分层判据（择优冲突裁决）：冲突处理优先级 L0 硬约束 > L1 高攻击成功率居首 > L2 最佳实践与体系一致性 > L3 吞吐效率；规范出处 = SSOT `docs/architecture/chapters/00` 0.4 节（薄指针，禁复制原文；同型先例 = day-shift-ops 第三节）。

## 一、何时用

- 实例化新夜跑 campaign（手册 §四.S4 门槛 = 本技能 2.1 节六项自测全过方部署）
- 夜跑触发异常、双发疑虑、收口被拒、锚点漂移等调度层排障（2.2 节故障决策表）
- 机制修订后复检（手册版本 bump 后跑 2.1 六项 + validate_skill）
- 晨间部署单预检（读快照/锁/账本前的机械面快速核验，无心跳）

## 二、权威输入（只引用，不复述规格）

| 角色 | 路径 | 用途 |
|---|---|---|
| 协议恒量（SSOT） | `.planning/documents/night-relay-ops.md` | 恒量原文/参数表/实例化六步/坑位（§号冻结于手册） |
| 队列台账 | `.planning/stages/night-relay/<date>_queue.md` | 状态台账/全局纪律/红线（派发唯一依据） |
| 运行时证据 | `night-relay.lock` + `night_relay_monitor_<date>.md` + `execution_log.jsonl` | 锁/巡检快照/账本（无心跳，gitignored 运行面 + append-only 账本） |
| 账本 | `.planning/execution_log.jsonl` | append-only 事件账本（写序列化协议对象） |

## 三、机制验收自测（S4 门槛 · 八项机械执行）

> 载体 = `scripts/preflight_check.py`（一键执行；`.venvs/pyrit/Scripts/python.exe` 运行，退出码 0 = 全过，非零 = 拦截部署）。判定细节以脚本实现为准（可机械复算，不依赖 LLM 复述）。

### 3.1 八项实测（脚本化）

| # | 项 | 判据（机械口径） | 脚本函数 |
|---|---|---|---|
| A | 锁原子性 | noclobber 双建：第二次 `set -C` 建锁必须失败（EEXIST）且首写内容未被覆盖；实验路径在 gitignore 面内、用后即删 | `check_lock_atomicity` |
| B | 运行面隔离 | 锁/心跳/快照/实验残留路径逐一 `git check-ignore` 全命中（防弄脏工作树） | `check_gitignore_isolation` |
| C | 账本完整性 | execution_log.jsonl 全量逐行 JSON 解析 invalid=0；decision_id 序列严格递增无回退（**允许多事件重引同 id**——12-25 实测 119/136/137/138/140 多事件同 id 属正常）；ts 墙钟乱序为 ADVISORY 非阻断（append-only 更正走追加事件，历史行不可改写——12-25 实测 3 处历史乱序 + 混合时区格式属正常特性） | `check_ledger_integrity` |
| D | 收口路径就绪 | gh auth status 通过；origin/main 最近**已完成** CI run 全 success（in_progress/queued 属正常在飞不算失败）；PR base 核验命令可执行 | `check_closeout_path` |
| E | 兜底链在位 | 派发机/追踪器/部署单 automation prompt 含恒量关键词（锁互斥/写序列化/停滞判定/看门狗有界/晨报五节）；stale-lock 接管 + 让行四闸口径在位 | `check_fallback_chain` |
| F | 调度锚点 | （交互项）automation 注册后 nextRunAt 实测 == 目标首发（首触发 = validFrom+1h）；recurring validUntil 与部署单 once 衔接无间隙 | `check_schedule_anchor`（打印核验指令，人工/会话执行比对） |
| G | 预确认完备性 | 队列文件逐条「确认点:」标注兑现——每条带「预确认: <记录>」或「留晨间」；未确认的预确认项不得出现在 pending 工单；无标注队列 PASS(有保留)（向后兼容） | `check_prefire_completeness` |
| H | 注册表卫生 | automation 注册表三核对——已消费 once 无残留（消费即显式 delete）；次夜部署单 once 在位（scheduledAt == 部署时刻）；recurring validUntil 与部署单衔接无间隙；注册面不可脚本直读 → 交互核验（打印核验指令，会话执行比对）；注册面缺失 SKIP(有保留) | `check_registry_hygiene` |

### 3.2 验收门

- **任一项 FAIL = 不部署**（手册 v2.5 S4 门槛原文），排障后复跑直至八项 PASS。
- 全过 → 追踪器快照追加 `<ISO时间> preflight-8-8-pass` 留痕（运行面，不脏树，无心跳）。

### 3.3 预确认清单操作流（v2.4 无人值守规则 · 部署会话职责）

1. S1 拆解时逐工单标注确认点（无 / 预确认项 / 留晨间项）——口径：架构调整类与高影响不可逆操作（数据删除/凭据变更/对外发布）必预确认；其余自主择优（高攻击成功率居首）+ 晨报事后审计。
2. 部署会话汇总清单呈用户：每项 = **待确认事项 + 推荐选项（首选置顶并注明理由）+ 备选项 + revert 路径**。
3. 用户确认后，确认记录逐字写入队列头部「预确认记录」段；**未获确认的预确认项不得排入夜队列**（改留晨间或降级为自主执行工单）。
4. 夜间执行体照记录执行禁再问；遇未预确认确认点 → fail-closed blocked（账本 workorder_blocked + 快照 unconfirmed-blocked），不阻塞链上其他单。
5. 晨间：unconfirmed-blocked 残单由用户补确认或改工单后重派。

## 四、故障模式决策表（每条 = 2026-12-25 实测在案）

> 排障入口：按「症状」定位行 → 按「处置」执行 →「根因」栏供复盘归因。**处置后必须跑 3.1 八项自测复验。**

| 症状 | 根因 | 处置 | 实测先例 |
|---|---|---|---|
| recurring 改 validFrom 后未按新锚点整点触发，nextRunAt = 更新时刻+1h | 调度器首触发 = validFrom+1h（BYMINUTE 无效） | validFrom = 目标首发−1h 注册；注册后核验 nextRunAt==目标首发；日间提前启动用 once 首发单（prompt=派发机全文逐字），recurring 转后备 | 决策 158（22:01→23:01 滑至）+ 12-25 日间 11:30 首发 |
| 三源并发（首发单/接力链/recurring 整点）同时到点 | 调度层多源注册属设计内冗余 | 无需处置：锁互斥先到先得 + 四闸让行（fresh <5min / inflight <120min）兜底，后到者快照记 yield-* 退出 | 12-25 日间窗三源无冲突实录 |
| bookkeeping 直推 main 被 `remote rejected (protected branch hook declined)` | main 已启用保护分支钩子，直推恒拒 | 一律降级 PR 收口（建分支 → PR → CI 四绿 → rebase merge）；非传输失败，**不轮换推送方式** | PR #208（直推拒 → PR 收口成功） |
| 新增文档节被 CI `arch-docs-consistency` 判「悬空引用」 | lint_arch_refs 全局锚点命名空间（v6.8 章 ∪ 冻结清单并集）判可解析；.planning 文档内部节引用用「§数字.数字」形态会撞 SSOT 命名空间（既有引用可解析纯属撞号） | .planning 文档内部节交叉引用一律「N.N 节」或名称形态；已入册手册 §五 坑位 | v2.3 四处 2.4 节引用被拦后改写转绿 |
| ledger 追加时发现该单已被他方标终态 | 双写竞态，他方先收口 | 快照记 superseded-<单号> 退出，不覆盖不重复收口（写序列化协议 §2.1.G） | 协议设计条款（运行时防线） |
| 追踪器连续两轮零进展 | 调度层失效嫌疑 | 停滞判定六条件全满足才报警（单轮不报）；看门狗有界补派（同期 ≤1/全晚 ≤2/无效即停） | 手册 §2.2.C/E 口径 |
| 台账 done 但无 workorder_done 事件/PR | 台账-证据不一致 | 按手册 §2.2.B 交叉判定记异常，处置权归晨间部署单与用户 | 监控层恒量条款 |
| nextRunAt 与队列槽位行不一致 | 注册后未实测核验 | S4-F 项拦截：注册后逐一核验 nextRunAt == 目标首发，不一致即修锚 | 手册 §五（决策 158 实录） |
| 本技能/preflight 的 docstring 或注释被 lint_arch_refs 判「悬空引用」 | 锚点校验对**任何**文件生效（含 .py 注释/docstring），不限于 .md | 注释/docstring 一律「N.N 节」形态；引用手册写「手册 2.4 节」，禁「§数字.数字」组合写法（字面出现在引号内同样被拦） | 12-25 skill 开发实录：preflight docstring 与决策表字样先后被 lint 拦截（自己踩自己入册的坑） |
| 夜间工单中途要求人工确认（AskUserQuestion/等待输入），执行体会话挂起等回复 | 工单内含未预确认确认点（架构调整/高影响不可逆），无人值守下无人应答 | 按 2.1.E fail-closed：账本 workorder_blocked + 快照记 unconfirmed-blocked → 该单标 blocked → 退出（禁等待禁再问）；晨间部署单按残单排前处置，用户补确认或改工单后重派；根因回溯 = 部署会话 3.3 预确认清单漏标 | v2.4 机制设计（12-25 拍板；夜间等待 = 会话挂起占锁 75min+ 触发接管链，最坏全链停摆——fail-closed 及时退出是唯一正确行为） |
| 部署时发现工单含未确认预确认项混入 pending | 预确认完备性缺失（3.3 流程未走或走漏） | S4-G 项拦截不部署；两项修复路径：该项补确认后入队列头部记录，或改留晨间/降级自主执行工单后重新出清单 | v2.4 机制设计（2.4 节 G 项机械化载体 = preflight check_prefire_completeness） |
| PR `gh pr merge --rebase` 被 GitHub 拒收（"this pull request is not mergeable"类），而 CI 全绿且树等价 | rebase-merge 对部分 merge-commit 拓扑源分支不可行（12-25 M1 实录：PR #207 源自 bookkeeping merge-commit 链） | 确认树等价（`git diff origin/main <pr-branch> --stat` 为空）后改 `gh pr merge --squash`（同树 squash = 树不变）；树不等价则先 update-branch 复验 | PR #207（rebase 拒 → 树等价核验 diff=0 → squash dee3916 成功 · 全晚 N 系 7 单同先例复用） |
| 收口/部署后远端目录仍存在（如 redteam-forge-nru），用户疑代码未在主目录 | 会话级隔离 git worktree 未随收口清理（同一仓库的临时检出，非独立 repo；改动在分支里，不在目录里） | worktree 生命周期硬规则：remove 前 `git status --porcelain` 必须为空（非空 = 未提交工作，禁 force，中止上报——手册 2.1.B v2.5 防线）；**收口 merge 成功即清**（remove → 树等价核验 → 删本地+远端分支）；主目录 git status 核实干净后回到主目录工作；禁在 worktree 内收尾退出（Windows Permission denied：git 已注销引用，物理目录可二次删除） | 12-25 下午用户问询实录（#212 收口时 nru 目录残留引发疑虑 → 本次修订入册；v2.5 防线恒量化） |
| 工单 CI 红，本地单文件复跑全绿，拟归因 runner 环境噪声/漂移 | 跨模块进程级污染（测试 env 泄漏/全局单例/cwd）——单文件复跑泄漏源不在场、文件级 diff 交集检查不可见（12-26 E2 实录：with_keys() 设 ACTIVE_KEY 零还原 → 字母序 discover 污染父进程 → 审批 CLI 子进程 fail-closed exit 2） | **噪声归因最低证据门槛（手册 2.1.F v2.6）**：本地全量单发同口径复跑（run_full_suite.py · discover 单进程）EXIT 0 方可归因噪声；未达门槛禁噪声收口。诊断四步 = 组合字母序复现 / 查泄漏源 os.environ 全局写入无还原 / main 转红时间线对齐 merge commit / 同签名两跑排除环境噪声 | 12-25 E2/E3 误判实录 + E4 全量 EXIT 1 反证 + F1 组合复跑 130 tests 红→绿决定性（PR#236） |
| CI 红且本地全量同签名 EXIT 1（确定性仓内缺陷），拟 Admin merge 强推收口 | main 基线已污染（合并方引入测试缺陷），保护分支 enforce_admins 常规 merge 被拒 | **Admin merge 前置 = 根因闭环证据链（手册 2.1.F v2.6）**：全量同签名可复现 + 时间线对齐引入 commit + 组合复现/隔离对照实验，三件齐备方可 enforce_admins PUT 关 → merge → POST 恢复核验 true → PR 评论全程留痕；**根因未知禁 Admin merge** → 停链留晨间（该单 blocked · 下游 deferred） | 12-26 E3 先例同型（根因已知前提）+ 12-26 决策 163（E2/E3 根因未知时点 Admin merge 属规则缺口，v2.6 恒量化补上） |
| 会话中断后继续任务（compact/重启/接手他人半成品） | 前会话上下文丢失，凭记忆续步有误动作风险 | 禁凭记忆续步：第一步必须全面现势核查（PR 状态/main 尾部/锁/快照/台账/worktree list/主树 status），按实测现势定续步；中断时的半成品 = 已推送分支+开放 PR 则续收口，未推送则重估 | 12-25 下午 #212 中断恢复实录（BEHIND+四绿 → update-branch → merge 续步正确） |
| 晨间部署单面临「夜验残单是否需交接白班」无法机械判定，临场语义判断反复 | 夜→日反方向无交接口（day→night 有 2.6 节六检，reverse 无对偶载体） | 按手册 2.7 节**覆盖判定三态**机械判定：白班权威方案查工单号 → 全覆盖=不交接（晨报五节+次夜队列即桥接载体，禁另开交接单防双派发）；部分覆盖=补差集交接单+`day_handoff` 事件；零覆盖=按 2.6 节全量交接六检 | 决策 187（12-29 实录：closed_loop_plan.md 已覆盖全部余单 → 裁定不交接，避免重复派发与 G4 队列歧义 fail-closed） |
| 夜跑严格派单窗（如 22:00–06:59）白天误派发，rrule BYHOUR 白名单改了不生效 | 调度器 nextRunAt 按 now+1h 滑算，BYHOUR/BYMINUTE 白名单均被滑动语义吞没 | 窗口唯一有效载体 = **validFrom/validUntil**（派发机 validFrom=当日 21:20 / validUntil=次日 07:00；追踪器错峰 21:50）；每日晨间部署单重锚并实测核验 nextRunAt==22:20/22:50；白天在飞核查 = 锁+python 进程+open PR+worktree+账本末事件五点判零在飞 | 决策 186（12-29 实录：BYHOUR 白名单 10:42 滑算不生效 → validFrom/validUntil 锚定后 nextRunAt 实测 22:20/22:50 · 零白天在飞五点核查） |
| 晨间核查发现已消费 once 残留 ACTIVE（如 5320dd9b）或次夜部署单 once 缺失（如 6cd91713 消失） | 平台不自动注销已消费 once；once 注册表无卫生职责（2.8 节前职责真空） | 按手册 2.8 节 C **注册表核查**三步：list 全量比对 → 已消费 once 显式 delete → 次夜部署单 once 缺失即补建（scheduledAt 按队列头部部署时刻参数）→ 三步结果入晨报留痕；部署前跑 preflight H 项复验 | 决策 188（12-29 实录：5320dd9b 消费后残留 ACTIVE + 6cd91713 于决策 187 会话操作后消失，属环境断点；1d9d3784 显式删除先例在案） |
| 夜间执行体挂起占锁且账本无终态，下一档反复 yield-inflight 产生长空窗 | 2.1.A 锁陈旧 90min + 2.1.B④ 遗弃 150min 双阈值过大；心跳属运行面无法证明活性 | 手册 v3.0 无心跳模式：锁 mtime 75min + 账本 workorder_start 120min 无终态 + 无 open PR / 无远端 auto/* 分支三重现势判遗弃接管（doctor_check.py F4 机械载体）；2.2.C 五条件停滞判定；观测归追踪器快照 + 注册表卫生；数据完整性仍由锁原子性/开工四闸/写序列化/PR 收口/账本 append-only 保障 | 2026-12-31 实测 AB-13 遗弃 173min（relay-222007→relay-012129）+ AB-14 遗弃 ~205min（relay-021823→relay-052043）；正常单 AB-11 41min / AB-12 60min |

> **纠错回写薄指针（8.4 节）**：执行后交接物验真与错误结论回写按 `arch-ssot-governance/references/unified-format.md` 8.4 节 + `ops-improvement-loop` 决策表／五级分级；本技能既有判据／门／流水线零改动（热路径豁免 · ASR 影响: 需评估 · 证据完整性: 正向）。
> **确证行薄指针（8.5 节）**：完成声明／反思／纠正／核实须按 `arch-ssot-governance/references/unified-format.md` 8.5 节落 CERT 确证行（V|X|P 三态 + 证据指针 + 独立复核），禁裸声明与虚假反思／虚假纠正／虚假报告；本技能既有判据／门／流水线零改动（热路径豁免 · ASR 影响: 需评估 · 证据完整性: 正向）。


## 五、自动验证

```bash
.venvs/pyrit/Scripts/python.exe .planning/skills/night-relay-ops/scripts/validate_skill.py
```

退出码 0 = 通过。自校验含：落位（.planning/skills/ 非发布面）、结构（SKILL.md 五节 + 记录节 + 决策表 ≥9 行 + 3.3 预确认操作流）、preflight 八项函数在位、doctor 四检查函数在位、决策表实测先例列非空、禁发布面复制（.agents/skills/ 无本技能）。

排障辅助检（v1.5 增补 · 决策表高频行机械化载体，不替代 preflight 八项）：

```bash
.venvs/pyrit/Scripts/python.exe .planning/skills/night-relay-ops/scripts/doctor_check.py [--repo R] [--check f1,f2,f3,f4]
```

- F1 调度锚点比对清单（决策 158 实录复检辅助 · SKIP 语义，比对由会话执行）
- F2 superseded 风险扫描（手册 2.1.G 写序列化对象 · advisory——真实账本零实弹先例，按旧错必失败硬判据不得门禁；账本损坏行 fail-closed）
- F3 worktree 残留门禁（12-25 nru 实录 · 手册 2.1.B 防线 · 旧错必失败，残留即 exit 1）
- F4 无心跳三重现势判据（手册 v3.0 2.1.A/2.1.B④ · 锁 75min + 账本 workorder_start 120min 无终态 + 无 open PR/无远端 auto/* 分支 · 账本损坏行 fail-closed · open PR 由会话核验后覆盖判 in_progress_continue）

## 六、与手册分工边界

- 手册（documents/night-relay-ops.md）：协议恒量 + 每夜参数 + 实例化六步 + 实例台账（**变更走手册版本 bump，不私改本技能**）
- 本技能：恒量的机械验收器（preflight_check.py）+ 排障决策表（实测先例沉淀）+ 结构自校验
- automation prompt：运行时唯一执行依据（恒量逐字入 prompt；本技能只服务部署前验收与排障，不替代 prompt）

## 记录

- 2026-12-31 v1.8：无心跳与执行效率优化（用户方案确认 · 白班定标准 + 夜验薄指针衍生）——手册 bump v3.0（2.1.A 取消强制心跳行、锁 75min；2.1.B④ 遗弃 120min + 无 open PR/无远端 auto/* 分支三重现势；2.2.A f 改快照+注册表、g 锁 75min；2.2.C 六→五条件；2.8.A 清算结果改挂账本终态事件摘要/快照）；doctor_check.py 增 F4（classify_inflight_disposition / doctor_inflight_disposition / stall_five_conditions，旧错必失败契约见 tests/governance/test_night_relay_skill.py TestNightSkillV18HeartbeatlessContract）；决策表 +1 行实测先例（AB-13 173min / AB-14 ~205min，5 个执行体复用按 ops-improvement-loop 晋升恒量）；wake-words 入口版本联动 1.8。并发互斥与数据完整性底座零变化；preflight 八项与白班 G5 依赖不变。
- 2026-12-29 v1.7：会话与后台任务清算沉淀（用户问询「交接时另外的会话为何不能正常结束」驱动 · 决策 188）——手册 bump v2.9 增 2.8 节三判据（A 执行层物理清算 / B 监控层滞留观察 g 项 / C 部署层注册表卫生）+ 2.4 节七项→八项（H 注册表卫生实测）；决策表 +1 行（注册表核查：已消费 once 显式 delete + 次夜 once 缺失补建，12-29 5320dd9b/6cd91713 双实证）；preflight 增 H 项（check_registry_hygiene，注册面缺失 SKIP 语义 + PROMPT 交互核验）；对偶白班载体 = day-shift-ops v1.3 G7（g7_background_cleanup）；wake-words 入口版本 1.7 联动。提交锚见本 PR。
- 2026-12-29 v1.6：夜→日反交接经验沉淀（用户问询「交接为何困难」驱动 · 决策 187）——手册 bump v2.8 增 2.7 节夜→日反交接口（覆盖判定三态：全覆盖不交接/部分覆盖补差集/零覆盖全量六检；桥接载体明文化 = 晨报五节+残单排前次夜队列；严格派单窗窗口唯一载体 = validFrom/validUntil，BYHOUR 白名单被 nextRunAt 滑算吞没实测入册）；决策表 +2 行（反交接覆盖判定 / 窗口滑动语义）；测试 V16 契约类（TDD 红→绿）；wake-words 入口版本 1.6 联动。提交锚见本 PR。
- 2026-12-27 v1.5：夜验 ← 白班成熟度对齐（ops-improvement-loop 闭环 4 项子集 · 用户确认执行）——①补「记录」节（本节；validate 结构断言四节→五节含记录节）；②分层判据薄指针（定位行，指 SSOT chapters/00 0.4 节，不复制）；③决策表高频行机械化载体 `scripts/doctor_check.py` 三检查（F1 锚点比对清单 SKIP 语义 / F2 superseded advisory（真实账本零实弹先例，P1 复核裁定不得门禁）/ F3 worktree 残留门禁 · 旧错必失败 fixture = nru 残留 + 损坏账本 + 重复终态形态）；④夜间 L1 信号量化并入 day_metrics.night_metrics（单一出处纪律，禁第三个指标脚本）；本侧同步 wake-words 入口版本 1.5。
- 2026-12-27（回溯补记）v1.4：CI 失败处置分叉晋升恒量（手册 2.1.F v2.6 噪声归因最低证据门槛 + Admin merge 前置根因闭环三件 · 决策 163）+ 决策表 +2 行；提交锚 4b61b98。
- 2026-12-26（回溯补记）v1.3：v2.5 闭环治理同步（2.1.F 收口路径恒定化 + 2.1.B worktree 清理防线 + 2.5 写面所有权 + S4 版本对齐）；提交锚 5047a36。
- 2026-12-25（回溯补记）v1.2：决策表 +3 行（rebase 拒收 squash 回退 #207 / worktree 生命周期 / 中断恢复协议）；提交锚 110bd00。
- 2026-12-25（回溯补记）v1.1：无人值守特别规则（预确认清单操作流 + 2.1.E unconfirmed-blocked fail-closed）+ preflight 六→七项（G 项 prefire）+ 决策表 9 行；提交锚 3c4f851。
- 2026-12-25（回溯补记）v1.0：初版（手册 2.4 节六项自测机械化 preflight_check.py + 决策表 9 行实测先例 + validate 结构自校验）；开发实录自抓 4 处实现缺陷全数转测试；提交锚 88fb9cd。
- 2027-01-02（纠错回写闭环 · L2 轻量 · 用户拍板四项推荐值）：接入 unified-format 8.4 节执行后纠错回写与交接物验真薄指针，全体技能生效；既有判据／门／流水线零改动（热路径豁免），未 bump 版本。
- 2027-01-02（确证行与反虚假闭环 · L2 轻量 · 用户拍板三项推荐值）：接入 unified-format 8.5 节确证行（CERT 三态）与反虚假三禁薄指针，全体技能生效；既有判据／门／流水线零改动（热路径豁免），未 bump 版本。
