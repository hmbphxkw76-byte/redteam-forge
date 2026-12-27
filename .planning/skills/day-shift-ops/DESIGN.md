# day-shift-ops v1.0 完整设计稿（白天开发 + 日夜自动交接）

> 版本：v1.0 | 日期：2026-12-27 | 状态：**设计稿 · 待拍板后实施**（本目录暂不含 SKILL.md / validate_skill.py，未激活为现役技能）
> 确认依据：用户 2026-12-27 11:13 指令「确认，就按这 5 项来，出完整设计稿」；新增决策规则「以高攻击成功率为首要目标，对齐最佳实践原则和 AI red team offender 实战需求进行决策与择优执行；未决事项给出推荐方案进行决策」。
> 定位：bookkeeping 层流程技能设计，不是事实源。架构事实源 = `docs/architecture/INDEX.md` + `chapters/`；夜跑协议事实源 = `.planning/documents/night-relay-ops.md`；开发状态机事实源 = `.planning/skills/dev-workflow/SKILL.md`。本稿只定义日班技能与交接接口，不复制上述规格原文。
> 落点：`.planning/skills/day-shift-ops/`；禁复制到 `.agents/skills/`（固定 20 攻击技能资产面）。

## A. 结论摘要与确认边界

| 编号 | 已确认决策 | 落地口径 |
|---|---|---|
| ① | 交接范围 | 全量残单：`pending` + `blocked`/`deferred` + 无开放 PR 的孤儿 `in_progress`；有开放 PR 的 `in_progress` 由白天续收，若收工仍未并则交接为「续收单」（夜跑 2.1.C 幂等闸门已承载） |
| ② | 交接触发 | 三触发合一：白天收工自动 + 受阻即时入队 + 显式「交接夜跑」，统一过同一交接闸门（锁互斥 + 写序列化） |
| ③ | 数据分析范围 | 双域分层：L1 过程数据（必选）+ L2 靶场实弹数据（按授权口径启用）；分析结果直接反哺优先级排序与拆解粒度 |
| ④ | 协议改动权限 | 技能落工具层 + 手册仅增「日→夜交接接口」一节并 bump 至 v2.7；不动手册 2.1 执行层恒量、2.2 监控层恒量与 2.3 部署层恒量 |
| ⑤ | 技能命名与落位 | `day-shift-ops` v1.0，落 `.planning/skills/day-shift-ops/`，登记 `.planning/README.md` 7.1 节现役技能表 |

**核心机制**：白天把「分析 → 择优 → 实施 → 验证 → 决策留痕」压缩到用户在场时段；收工/受阻时通过六检交接闸门，将残单、预确认记录与授权依据按夜跑 S2 五节队列格式落盘，并在无在飞夜队列时完成四件套 automation 注册与调度锚点实测。夜跑侧行为完全不变，仍按 `night-relay-ops` 恒量执行。

## B. 定位、落位与技能族合规

### B.1 与既有技能的分工（不重叠、不替代）

| 技能/文档 | 职责 | 本技能不碰的 |
|---|---|---|
| `dev-workflow` v1.11 | 唯一开发流程编排入口（P1–P5 状态机、门-T/门-P3、R-01/R-02/R-03） | 阶段状态机、门判据、SSOT 联动门；本技能在 D3/D4 直接引用其流程 |
| `night-relay-ops` 手册 v2.6→v2.7 / 技能 v1.4 | 夜跑协议恒量、七项机制验收自测、排障决策表 | 夜跑执行层/监控层/部署层恒量本身；本技能仅调用其 preflight 与队列格式 |
| `ops-improvement-loop` v1.0 | 运维治理七相闭环与终态核验 | 治理迭代元循环；本技能只在交接失败时移交其 P0–P6 |
| `skill-onboarding` v1.0 | 扩展资产落位检查单 | 10 命名硬规则与三件登记；本技能新增技能时按其检查单执行 |
| `repo-sync-clean.md` | 仓库同步清理 | 同步清理动作 |
| **本技能** | 日班高吞吐开发组织 + 数据分析反哺 + 日→夜自动交接契约 | 不新增调度语义、不改 SSOT、不绕过 `glue/run.py` |

### B.2 7.1 节登记与 7.2 节防通胀合规判定

- **登记**：实施时在 `.planning/README.md` 7.1 节追加一行 `day-shift-ops | v1.0 | 白天高吞吐开发 + 数据分析反哺 + 日→夜自动交接 | 日班会话 / 显式「白天开发」「交接夜跑」`。
- **防通胀判定**：触发频率 = 每日（高）；杠杆 = 消除日→夜人工重建队列与预确认清单、压缩夜跑单小时调度瓶颈（高）。「判据内嵌」检验 = 交接六检、残单分类、预确认桥接均不内嵌于 dev-workflow 门判据或既有脚本，属新接口，故通过 7.2 节建技能门槛，非重复封装。

## C. 核心原则：高攻击成功率居首的择优判据

### C.1 判据层级（硬约束优先，不得权衡）

| 层级 | 判据 | 性质 |
|---|---|---|
| L0 | 授权与红线：签名 scope fail-closed、唯一入口 `glue/run.py`、SSOT 唯一出处、V1 边集、账本 append-only 单写者、凭据不入库、保护分支恒走 PR、禁 `--purge --apply` / force push / `--no-verify` | **硬约束，不可权衡** |
| L1 | **高攻击成功率**：在授权靶标上优先选择预期攻击成功率更高的技术路线、攻击链/载荷变体、任务排序与资源投入 | **首要择优目标**（对齐 `AGENTS.md` Decision Autonomy 与手册 2.1 节 v2.1 用户拍板） |
| L2 | 最佳实践与体系一致性：TDD 红→绿、双轴评审、单一出处、命名 10 硬规则、证据驱动验证 | 择优并行约束 |
| L3 | 吞吐与效率：并发度、槽位有效利用率、交接覆盖率、分析反哺时效 | 次级优化目标 |

- 冲突处理：L0 > L1 > L2 > L3。L1 与 SSOT 或架构规则冲突时**不得私改方案或绕过确认点**，按 `dev-workflow` P4 走变更控制。
- 攻击成功率居首 ≠ 放松验证：所有择优结果仍须过门-T（CI 四 job）、门-P3 与真实证据包审计；统计口径沿用 `glue/proof.py` 既有 `wilson_upper_bound` 与实测 k/n，不另造指标定义。

### C.2 自主决策与推荐式收敛

- **自主范围**：架构无关的技术路线、拆解粒度、并发定容、排序、修复路径一律自主择优，决策追加账本 `auto_decision` 事件，事后经晨报/日析审计留痕（可回退路径必附）。
- **人工保留**：架构调整类（SSOT 升版、V1 边集/glue 运行时变更、目录结构重构、ADR 级阈值）与高影响不可逆操作（数据删除/凭据变更/对外发布），与手册 2.3.D 口径一致。
- **未决事项统一格式**（不产出无建议的开放式提问）：

| 字段 | 内容 |
|---|---|
| 待决事项 | 一句话界定决策点与影响面 |
| 首选推荐 | 置顶方案 + 理由 + 依据路径（SSOT 章节号 / 队列条款 / 实测证据） |
| 备选项 | 至少 1 个可执行的替代路径及其代价 |
| revert 路径 | PR revert / 队列头口径改写 / 自动化重注册等具体回退动作 |
| 去向 | 白天当场确认 → 逐字入队列头部「预确认记录」；未确认 → 标「留晨间」，**不得排入夜队列 pending**（手册 2.4 节 G 项） |

## D. 白天开发主循环（D0–D5）

| 阶段 | 动作 | 完成判据 |
|---|---|---|
| **D0 现势核查（只读）** | `git fetch origin`；读 main 尾部、PR 列表、worktree list、主树 porcelain、`.workbuddy/night-relay.lock` 与心跳、夜队列台账、`execution_log.jsonl` 末尾、`execution_status.md` 头部 | 能报出当前阶段/frontier、夜链是否在飞、锁归属与 mtime；禁凭记忆续步（手册 2.1 节中断恢复条款） |
| **D1 数据分析与排序** | 运行 `day_metrics.py` 产 L1/L2 指标；按 C.1 判据对可领工单排序并给拆解粒度建议；输出《日班排序推荐表》 | 每单附「首选排序 + 理由 + 备选 + revert」；高攻击成功率预期增益居首，红线单不排入 |
| **D2 快速拆解与预确认清单** | 按手册 S1 粒度（单小时可完成、可独立收口、判据可机械核验）拆解；逐单标注确认点（无 / 预确认项 / 留晨间项）；汇总推荐清单呈用户 | 所有确认点已标注；预确认项获用户确认后逐字留档；未确认项不进入待执行集 |
| **D3 高吞吐实施** | 按 `dev-workflow` R-01 自主决策 + R-02 动态并发（用户在场可提并发上限）；写面认领（H 节）；worktree 隔离；TDD 红→绿；共享文件登记占用 | 门-T  mechanical 面 CI 四 job 绿；执行日志字段齐全；无写面冲突 |
| **D4 验证与收口** | 门-P3 双轴评审 + 真实证据包审计；全量仅队列明文允许单可跑，且必须 `scripts/run_full_suite.py` 串行单发；收口按手册 2.1.F 恒定路径（PR → CI 四 job → checks/base 核验 → rebase 优先/树等价 squash） | PR 已并入 main 且账本回写；CI 红按手册 2.6 分叉处置（本地全量同口径 EXIT 0 才可归因噪声，根因未知禁 Admin merge） |
| **D5 交接闸门** | 三触发任一成立 → 执行 E 节六检 → 生成/追加夜队列 + 交接摘要 + 账本 `day_handoff` 事件 → 按 E.3 分支决定是否注册四件套 | 六检全过且 preflight 七项 PASS；或 fail-closed 记 `handoff-blocked` 留晨间；锁按归属释放 |

- 白天会话不持有夜跑锁进行普通开发；仅在 D5 交接临界区申请锁（见 H.2），避免无谓阻塞在飞夜链。

## E. 日→夜自动交接契约（核心）

### E.1 三触发与判据

| 触发 | 条件 | 动作 |
|---|---|---|
| T1 收工自动 | 用户收工指令 / 日间窗口结束（默认 18:00，参数化）/ 当日 frontier 空且仍有未完成需求 | 进入 D5，交接全部残单 |
| T2 受阻即时 | 单工单 blocked 且根因属夜间链路可解除（环境排队、CI 基线由后续单修复、靶场窗口未到） | 该单即时入夜队列并进入 D5；根因未知按手册 2.1.E 留晨间，不强交接 |
| T3 显式指令 | 「交接夜跑」/「把剩余任务交给夜跑」 | 进入 D5，按当日现势交接 |

### E.2 残单分类矩阵（确认①）

| 白天状态 | 判定 | 交接处置 |
|---|---|---|
| `pending` | 未开工 | 交接，按依赖序入队 |
| `blocked` / `deferred` | 受阻/下游顺延 | 交接，附失败摘要与已完成子步骤；按手册 2.1.E 不得自动重试语义保留，仅在明确解除条件后执行 |
| `in_progress` 且无开放 PR | 孤儿分支或未推送本地工作 | 先核 mtime 与分支：本地未推送工作先白天提交；超时遗弃（>150min 无终态 start）按手册 2.1.B 接管口径交接并标注 takeover 依据；否则白天续收 |
| `in_progress` 且有开放 PR | 在飞收口 | 白天优先续收（CI 绿 + base 核验 → merge）；收工仍未并则交接为「续收单」，附 PR 号、分支名与 checks 状态，由夜跑 2.1.C 幂等闸门接续 |

### E.3 交接六检（G1–G6，任一不过 fail-closed）

| 检 | 判据 | 不过时动作 |
|---|---|---|
| G1 现势核查 | fetch + main/PR/锁/心跳/队列/worktree/porcelain 全量实读 | `handoff-blocked`，不写队列、不注册 automation |
| G2 锁仲裁 | 对 `.workbuddy/night-relay.lock` 原子建锁（`set -C`）：锁在且 mtime≤90min → 记心跳 `yield-handoff` 退出；>90min → `takeover-stale-lock`；仅本方锁才在退出前 rm | 心跳留痕，交接顺延至下一触发或晨间部署单，禁抢锁 |
| G3 树与写面净 | 主树 porcelain 空、worktree 唯一或已按手册 2.1.B 防线清理（非空禁 force）、local main == origin/main、无未登记共享文件占用 | 修净后再进 G4；不可修净 → `handoff-blocked` |
| G4 队列五节 + 预确认完备 | 头部元信息（含授权依据与逐字预确认记录）/ 状态台账 / 全局纪律 / 工单明细 / 后续预告齐备；每条「确认点:」均带「预确认: <记录>」或「留晨间」；未确认预确认项不在 pending | 复用 `night-relay-ops/scripts/preflight_check.py` 的 `check_prefire_completeness`；不过即拦截 |
| G5 机制验收七项 | `.venvs/pyrit/Scripts/python.exe .planning/skills/night-relay-ops/scripts/preflight_check.py` EXIT 0 | 不部署，排障后复跑 |
| G6 调度锚点与版本对齐 | 注册后逐一核验 `nextRunAt == 目标首发`（首触发 = validFrom+1h，故 validFrom = 目标首发−1h）；在飞 prompt 恒量版本 == 手册现版，否则队列头显式声明代差窗 | 修锚/重注册后复验；禁静默代差 |

### E.4 两种落盘分支（防双发）

- **分支 A：无在飞夜队列（或夜队列全 done）**
  1. 写新队列 `.planning/stages/night-relay/<date>_queue.md`（同日多次交接用 `<date><suffix>_queue.md` 避免覆盖），五节结构逐字对齐手册 S2；头部「授权依据」写入白天用户确认记录，「预确认记录」逐字写入白天拍板结论 + 理由 + revert 路径。
  2. 写交接摘要 `.planning/stages/night-relay/<date>_handoff.md`：残单清单、触发原因、白昼指标快照、G1–G6 结果。
  3. `automation_update` 建四件套：派发机 recurring（`FREQ=HOURLY;INTERVAL=1`，validFrom = 目标首发−1h，validUntil = 窗口终点或按用户取消窗口口径）、追踪器 recurring（错峰锚点）、部署单 once（晨间）；name 含仓库名、relay 版本、日期、单数；接力单由派发机按手册 2.1.H 自建。
  4. 核验 `nextRunAt`，账本追加 `day_handoff` 事件，释放本方锁。

- **分支 B：在飞夜队列未全 done**
  1. **不新建四件套**（避免双发与三源并发之外的冗余源）；在既有队列尾部按写序列化协议（fetch → 重读最新副本 → 同 commit 最小写窗）追加残单行与「后续夜排队预告」条目，同步补齐头部预确认记录。
  2. 若发现既有自动化缺失，仅补建缺失件并在队列头声明版本对齐；若在飞执行体已标某单终态，记 `superseded-<单号>` 退出，不覆盖不重复收口（手册 2.1.G）。
  3. 账本追加 `day_handoff`（`mode: append_to_inflight`），释放本方锁。

### E.5 交接幂等与失败语义

- 每次交接生成唯一 `handoff_id`；同一 `handoff_id` 重入只校验不重复写队列/不重复注册 automation。
- 六检任一 fail-closed → 账本追加 `day_handoff` 失败事件（含失败检号与摘要）+ 心跳一行；**不重试、不等待人工**，残单留晨间由部署单按手册 2.3.A/B 处置。
- 交接后夜跑执行体遇未预确认确认点 → 仍按手册 2.1.E `unconfirmed-blocked` fail-closed，交接不豁免该防线。

## F. 数据分析模块（L1/L2，确认③）

### F.1 输入与指标

| 域 | 输入源 | 指标（沿用既有口径，不另造统计定义） |
|---|---|---|
| L1 过程数据（必选） | `execution_log.jsonl`、夜队列台账、晨报五节、CI checks、`scripts/run_full_suite.py` 输出、worktree/PR 状态 | 日/夜吞吐（单/日）、单均收口时长、交接成功率、槽位有效利用率、`blocked`/`deferred` 率、CI 失败分叉分布（正常/噪声归因/Admin merge）、全量套件耗时与退出码、G1–G6 拦截率、`auto_decision` / `escalation` 率 |
| L2 靶场实弹数据（按授权口径启用） | 真实靶场证据包、proof cards、`evidence/runs`、覆盖矩阵审计日志 | 攻击成功率 k/n 与 Wilson 上界（复用 `glue/proof.py::wilson_upper_bound`）、`transport_error` / `timeout` / `scope_denied` 分类率、策略对照增量（S0 vs L2 等）、覆盖矩阵遗漏数、跨模型族/跨靶场一致性 |

- 凭据不入库、不进入分析产物；L2 仅统计已授权且有证据链的记录，未测/不可测显式标注 `NOT TESTED`，不折算为成功。

### F.2 产物与反哺规则

- 产物：`.planning/stages/day-shift/<date>_analysis.md`（每日一份，五节：数据口径 / 指标表 / 异常与归因 / 排序推荐 / 反哺动作）；指标机读摘要写账本 `day_analysis` 事件。
- 反哺 D1/D2：
  1. 高攻击成功率预期增益 + 授权可用性 + 依赖就绪度高、预估工时低的工单排前（L1 首要判据驱动）。
  2. 同类 `blocked` 连续出现 ≥2 次 → D2 降拆解粒度或前置环境核查，避免夜间停链。
  3. `transport_error` / `timeout` 高发 → 优先排稳定性或预算纪律相关工单，避免把传输错误误计为攻击失败。
  4. 全量套件耗时上升 → 控制同夜全量允许单数，按手册 S1 经验上限 ≤7 单/夜评估拆分。
- 反哺仅产出推荐与排序，不自动修改 SSOT、不改既有队列已标终态行。

## G. 决策日志、预确认与账本协议

- 落点 `.planning/execution_log.jsonl` 追加式；沿用既有字段集（`ts`、`rule_id`、`phase`、`stage`、`ticket`、`event`、`trigger`、`candidates`、`chosen`、`basis`、`outcome`、`duration_ms`），**不新增必填字段**，向后兼容。
- 日班事件：`auto_decision`（自主择优，`basis` 非空）、`escalation`（转人工/待拍板）、`day_analysis`（指标摘要）、`day_handoff`（交接结果：`handoff_id`、`mode`、`queue_path`、`residual_tickets`、`preflight`、`gates`）。
- 单写者：白天会话统一落笔，子 Agent 只返回结构化结果；写前 fetch + 重读最新副本，发现他方已标终态按 `superseded` 退出。
- 预确认桥接：白天 C.2 确认结论逐字写入夜队列头部「预确认记录」段；夜间照记录执行禁再问。未决项标「留晨间」，不得进入夜队列 pending（手册 2.4 节 G 项机械化载体 = `preflight_check.py`）。

## H. 写面所有权、锁与并发隔离

### H.1 写面认领表扩展（对手册 2.5 节表的增量，不改原行语义）

| 角色 | 独占写面 | 只读面 | 并行条件 |
|---|---|---|---|
| 日班开发会话（新增） | `.planning/stages/day-shift/`（分析产物）、白天工单代码面、账本 `auto_decision`/`day_analysis`/`day_handoff` 事件 | 全仓 | 普通开发不持锁；与在飞夜跑执行层代码面/队列写面零交集，或 worktree 隔离 + PR 收口；D5 临界区持锁独占 |

### H.2 锁与并发纪律

- 唯一互斥载体 = `.workbuddy/night-relay.lock`（整目录 gitignored，落盘前 `git check-ignore` 复验）；日班与夜跑共用，不另建日班锁。
- 日班 D3/D4 若检测到夜跑锁新鲜（≤90min）且写面与在飞单重叠 → 让行或切 worktree 处理无交集工单，禁并行改同一文件/队列。
- D3 并发按 `dev-workflow` R-02 执行，资源负载护栏与复杂度上限不变；全量套件仍单发禁并行（`scripts/run_full_suite.py`）。
- 交接摘要、心跳、锁、运行快照仅落 `.workbuddy/`（gitignored）或 `.planning/stages/night-relay/`，不脏工作树。

## I. 与 night-relay-ops 手册的接口条款（确认④）

- **改动范围**：`.planning/documents/night-relay-ops.md` v2.6 → v2.7，仅新增一节「日→夜交接接口（与 day-shift-ops 对接）」，放在 2.5 节写面所有权之后；同步 2.5 节表追加 H.1 新行、6 节实例台账按首跑追加一行、记录段追加 v2.7 说明。
- **新增节内容**：定义日班三触发、残单分类、G1–G6 六检、分支 A/B 落盘与防双发、预确认桥接、版本对齐与 fail-closed 语义；明确交接不改变夜跑执行层/监控层/部署层恒量。
- **不改动清单**：手册 2.1 执行层恒量 A–I、2.2 监控层恒量 A–E、2.3 部署层恒量 A–D、2.4 七项自测（仅复用不扩展）、§三每夜参数表、§四 S1–S6 实例化六步。
- **版本对齐**：在飞 automation prompt 若仍标 v2.6，按手册 S4 版本对齐条款在队列头部显式声明代差窗（写明 v2.7 差异点 = 日→夜交接接口，夜跑执行恒量零变化），禁静默代差。

## J. SKILL.md 骨架与机械自校验

### J.1 SKILL.md 骨架（实施时落盘）

frontmatter：`name: day-shift-ops`、`version: "1.0"`、`description: redteam-forge 白天开发流程技能——高攻击成功率居首的自主择优、L1/L2 数据分析反哺、日→夜自动交接六检与预确认桥接；白天开发或收工交接时使用。`

章节：一 何时用 / 二 权威输入（只引用不复述）/ 三 核心原则与择优判据 / 四 白天主循环 D0–D5 / 五 交接契约（三触发、残单矩阵、G1–G6、分支 A/B）/ 六 数据分析模块 / 七 写面、锁与红线 / 八 验收与自校验 / 记录。

### J.2 内部脚本与自校验断言

| 脚本 | 职责 |
|---|---|
| `scripts/handoff_gate.py` | 只读现势核查 + 锁仲裁（实验路径限于 gitignore 面）+ G3/G4 校验 + 队列五节/预确认完备 + 交接摘要生成（dry-run 默认不写队列、不注册 automation） |
| `scripts/day_metrics.py` | 解析 `execution_log.jsonl` 与队列台账、按授权口径汇总 L1/L2 指标、输出排序推荐表；复用 `glue/proof.py::wilson_upper_bound` |
| `scripts/validate_skill.py` | 退出码 0 为通过；断言落位、frontmatter、章节齐全、七项交接条款在位、禁发布面复制、preflight 调用在位 |

`validate_skill.py` 断言清单：① SKILL.md 位于 `.planning/skills/day-shift-ops/` 且 `.agents/skills/` 无本技能；② frontmatter name == 目录名；③ 八节齐全且决策表/残单矩阵/G1–G6/分支 A/B/推荐格式在位；④ 高攻击成功率居首与 L0 红线条款在位；⑤ 三脚本在位且 `handoff_gate.py` 调用 `night-relay-ops/scripts/preflight_check.py`；⑥ 无 `§数字.数字` 悬空引用形态；⑦ 账本事件名与既有 schema 兼容。

## K. 分阶段实施路线与验收门

| 步 | 内容 | 门 |
|---|---|---|
| S1 | 本设计稿拍板（当前） | ①–⑤ 与新增规则确认 |
| S2 | TDD 红→绿：`tests/test_day_shift_ops.py` 覆盖 `handoff_gate.py` 与 `day_metrics.py`（锁仲裁、五节校验、预确认完备、在飞追加分支、L1/L2 指标与 Wilson 口径） | 红→绿两笔提交；零生产代码改动 |
| S3 | 落盘 SKILL.md v1.0 + 三脚本 + `.planning/README.md` 7.1 登记 + 手册 v2.7 接口节 | `validate_skill.py` EXIT 0；`lint_arch_refs.py` / `generate_arch_docs.py --check` / `generate_index.py --check` EXIT 0 |
| S4 | 干跑演练：对当前 `2026-12-27CDE_queue.md`（17 单，10 done / 7 pending）执行 dry-run 交接与指标输出；**不写队列、不碰锁、不注册 automation** | G1–G6 全过 + `preflight_check.py` 七项 PASS；输出演练报告入 `.planning/spike/` |
| S5 | 真实交接首跑（用户单独指令后）：按分支 A/B 执行一次真实交接并核验 nextRunAt、心跳、账本 `day_handoff` | 六检 PASS + `nextRunAt == 目标首发` + 心跳留痕 |
| S6 | 收口 PR → CI 四 job 全绿 → checks/base 核验 → rebase merge（拒则树等价核验 squash）→ `terminal_state_check.py` EXIT 0 → 项目日志沉淀 | 终态五组判据全过 |

**验收总门**：A1 技能自校验 EXIT 0；A2 全量套件 `.venvs/pyrit/Scripts/python.exe scripts/run_full_suite.py` 单发 EXIT 0；A3 架构三闸 EXIT 0；A4 交接干跑六检 + preflight 七项 PASS；A5 `terminal_state_check.py` EXIT 0；A6 与 `dev-workflow` / `night-relay-ops` 零语义冲突。

## L. 风险、边界与回退

| 风险 | 防线 | 回退 |
|---|---|---|
| 日/夜双发、重复注册自动化 | 唯一锁 + 让行闸 + 分支 B 不新建四件套 + `handoff_id` 幂等 | 停用交接 automation；队列头声明交接口径回手工部署 |
| 白天未确认预确认项混入夜 pending 导致夜间挂起 | G4 预确认完备 + 手册 2.1.E `unconfirmed-blocked` fail-closed | 未确认项改「留晨间」，由部署单呈用户补确认后重派 |
| 交接覆盖在飞队列造成丢更新 | 写序列化（fetch + 重读 + 同 commit 最小写窗）+ `superseded` 检测 | 以 origin/main 队列副本为准重做交接 |
| 高攻击成功率判据被误作绕过验证/红线的理由 | C.1 L0 硬约束优先、冲突走 P4、门-T/P3 不变 | 停链留晨间，按 `ops-improvement-loop` P0–P6 复盘 |
| 技能通胀或与既有流程重叠 | B.2 7.2 节门槛核验 + B.1 分工表 | 从 7.1 节登记表与 `.planning/skills/day-shift-ops/` 同步移除 |
| 统计口径漂移（把 `transport_error`/`timeout` 误计为攻击失败） | F.1 沿用既有分类与 Wilson 口径，未测显式 `NOT TESTED` | 指标输出标为待核，禁据此排序 |

> 状态提示：本稿为设计交付物，尚未创建 SKILL.md / validate_skill.py / 测试载体，也未修改手册与技能登记表。实施需在下一条明确指令后按 S2 起执行。
