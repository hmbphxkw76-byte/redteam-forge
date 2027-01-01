# 自动化执行总控（roe-implementation · 配套设计 ROE v1.3）

> 版本：v1.0｜日期：2026-12-30｜初始化（requirement-bootstrap 立项 · 用户 2026-12-30 `确认` 启动提示词 `.planning/governance/roe-implementation-kickoff-prompt.md`）：以需求先例 skill-driven-engagement-platform 总控 v1.1 为格式基准实例化；状态机 = 设计 §8 阶段 P0→P1→P2→P3（串行）；SSOT 版本引用 **v8.5**（2027-01-01 pyrit 1.3.0 升版随 SSOT 同步；前值 v8.4 2026-12-31 AB-15；CI 版本一致步骤依赖——ci.yml P1-2 slug 动态校验：本文件须含现势 SSOT 版本串，漂移即 fail-closed）。
> **地位声明**：本文件是执行编排工具（需求级流程文件 · bookkeeping 层），不是事实源。规格只引用 ROE 设计 v1.3（`.planning/governance/roe-design-v0.1.md`，评审定稿——规格唯一出处，语义逐字保真、禁凭记忆复述）与 `docs/architecture/INDEX.md`（SSOT v8.5）。冲突以设计/SSOT 原文为准；本文件禁含设计/SSOT 语义改写，发现规格问题一律走 P4 变更控制，禁止就地私改。
> **已拍板项（不得重复询问）**：scope schema 变更（roe_digest + 派生器 + local.yaml 值段渲染 + 注入闸 + 预飞 + 续跑语义）已获用户批准（设计 header 拍板登记 2026-12-30 09:51）。
> **续跑方式**：任意新会话引用本文件 → 读 `.planning/execution_status.md`（本需求经头部 `active_requirement_slug: roe-implementation` 定位）→ 按本文状态机定位当前工单续行；按 §五 单写者协议落账。

## 〇、续跑入口（新会话提示词正文 · 先例 §〇 同型）

> 定位：本节为便利入口，不承载规格；规格仍只引用 ROE 设计章节号与 SSOT 章节号（§0.2 单一出处纪律）。任意新会话可整块拷贝以下代码块作为首条消息。

```text
【redteam-forge · roe-implementation 续跑总控】
角色：redteam-forge 项目执行会话（按 .planning/execution_status.md 现势定位）。
工作目录：D:\文档\GitHub\redteam-forge

一、唯一权威（只引用路径与章节号，禁止凭记忆复述规格）
- ROE 规格：.planning/governance/roe-design-v0.1.md（v1.3 评审定稿；语义逐字保真）
- 架构 SSOT：docs/architecture/INDEX.md（v8.5；chapters 00–12 为架构唯一事实源；变更控制 = chapters/00 §0.4）
- 进度真源：.planning/execution_status.md（决策日志 / 待拍板 / 环境依赖）
- 编排：.planning/requirements/roe-implementation/automated_execution_master_control.md（本文）+ item_list_and_tickets.md（工单队列）
- 上下文：AGENTS.md（核心规则/扩展规则/资产索引；plan:v8.5）
- 流程技能：.planning/skills/dev-workflow/SKILL.md（唯一流程编排入口）+ skill-onboarding（P0 技能落位）+ requirement-bootstrap（立项/归档）

二、环境（已就绪，禁止重复安装）
- repo 内 .venvs/pyrit = pyrit==1.2.1（ADR-004 唯一安装位，禁系统安装）；全量一律 scripts/run_full_suite.py 单发禁并行
- 直跑 discover 须 env 摘除 CODEBUDDY_SAFE_DELETE_BULK_STATE_DIR 与 CODEBUDDY_TOOL_CALL_ID
- gh 账号 hmbphxkw76-byte；推送三方式轮询（ssh→gh→git，每种至多一次）

三、执行协议
1. 先读 .planning/execution_status.md 全文 → 按本文状态机定位当前阶段与 frontier → 直接续行。
2. 工单实施：分支 auto/<日期>-<工单号> 自最新 main 拉出 → TDD 红→绿两笔提交 → PR → CI 四 job 绿 → rebase 并入（线性历史）。
3. 主树脏（未跟踪残留）→ git worktree add 隔离树内操作，用完 remove。
4. 全量测试单发禁并行（共享 evidence/runs+exchange 目录互踩）。
```

## 一、执行状态机（总序）

阶段序列（设计 §8，串行；阶段内无共享文件重叠工单可按 R-02 并行）：

```text
P0 文档层+技能层（当前）→ P1 scope/run.py 集成 → P2 G2/G3/G4 实施 → P3 G4/G5 审计回路
```

| 阶段 | 工单（item_list_and_tickets.md 同 ID） | 出口门 |
|---|---|---|
| P0 文档层+技能层 | ROE-P0-01 ROE-M/ROE-I 模板定稿 ∥ ROE-P0-02 机检脚本+P0 验收测试（依赖 01）∥ ROE-P0-03 roe-authoring 技能+三件登记 | 门-P3-P0（§8 P0 验收列全绿） |
| P1 scope/run.py 集成 | ROE-P1-01 派生器+roe_digest → ROE-P1-02 值段渲染+注入闸+迁移零差异 → ROE-P1-03 G0/G1+预飞+续跑+留痕（P1-01→02→03 依赖链：共享 glue/roe.py 与 run.py 挂点） | 门-P3-P1（§8 P1 验收列全绿 + 全量零回归） |
| P2 G2/G3/G4 实施 | ROE-P2-01 行动前分类器 → ROE-P2-02 处置流+延迟队列 ∥ ROE-P2-03 周期重签重注入（01→02 依赖；03 独立可并行） | 门-P3-P2（§8 P2 验收列全绿 + 全量零回归） |
| P3 G4/G5 审计回路 | ROE-P3-01 违规事件 schema+门接入 → ROE-P3-02 D-04 核查+ASR 度量 | 门-P3-P3（§8 P3 验收列全绿 + 全量零回归） |

- **当前工单**：ROE-P0-01（立项完成后即启动；P0-01 落盘后 P0-02/P0-03 无共享文件重叠按 R-02 评估并行）。
- 每阶段循环：逐工单 TDD 红→绿 → 门-T → 收口 PR → 门-P3 判定 → execution_status.md / execution_log.jsonl 回写。
- 本节 frontier 为初始化时点快照，以 `.planning/execution_status.md` 为唯一进度真源。

## 二、自动化门（先例 §二 同型）

| 门 | 时机 | 自动判据（全部满足即自动放行） | 失败处置 |
|---|---|---|---|
| 门-P1 | 立项拆解后 | PASS 4/4：①工单 ↔ 设计 §8 验收列逐条零遗漏零弱化（item_list_and_tickets.md 逐字承载）；②工单三要素齐（设计章节号｜生产组件｜done_when）；③命名 10 硬规则核对（slug / 文件名）；④已拍板项登记在案不重复询问 | 有缺口 → 补齐后重跑本门 |
| 门-T | 每工单完成 | ① 关联测试绿（TDD 红→绿两笔提交在案；纯文档单注明免跑理由）；② 契约/schema 负例先行（fail-closed 负例拒收）；③ CI 四 job 全绿 + 三闸（lint_arch_refs / generate_arch_docs --check / generate_index --check）+ validate_skill 全绿；④ SSOT 版本三处一致（INDEX / AGENTS.md / 本文引用）；⑤ 禁绕行断言：新增文档/代码零绕过 run.py 命令 | 不绿 → 修复重跑；方案缺口 → P4 |
| 门-P3 | 每阶段收口 | ① 本阶段 §8 验收列逐条用例全绿（覆盖率 100%）；② 双轴评审记录（Standards = SSOT 章节 / Spec = 设计章节号）；③ 全量套件单发 EXIT 0 零回归（run_full_suite.py）+ CI 四 job 绿 + 版本三处一致；④ execution_status.md / execution_log.jsonl 回写完成 | 评审发现方案级偏差 → P4 |

门禁记录落点：`.planning/stages/roe-implementation/<stage>/gate-<门>-<阶段>-<时间>.md`（标题/判定对象/结论/判据逐项表/失败项与补救去向/记录）。

## 三、自主决策原则（对齐 AGENTS.md 决策自主权 · 遇歧义自动择优，按序取第一条适用）

1. 设计原文有规定 → 照办，决策记录引用章节号（语义逐字保真，禁弱化/改写 S1 不可豁免、默认拒绝、注入闸、延迟决策队列、预飞粒度、续跑不重确认六项）。
2. 最小工件原则 → 实现必须能落设计 §6 挂接点表或工单生产组件列某行；落不进去 = 方案缺口 → P4。
3. 安全默认 fail-closed（scope/ROE 校验不可验证即拒绝；所有执行经 glue/run.py；沉默 ≠ 许可、歧义从严）。
4. 可测性优先 → 两种等价实现取验收可断言者（tests/ 载体先行）。
5. 均不适用 → 记入《待拍板队列》，跳过该工单继续其余（不阻塞）。

全部自主决策追加至 `.planning/execution_status.md` 决策日志；用户可随时否决，否决项按 P4 流程处置。

## 四、升级人工（三类 · 批量打包 · 不逐项阻塞）

| 类别 | 触发条件 | 自动化处置 |
|---|---|---|
| R1 方案级改判 | ROE 设计/SSOT 语义级改判（schema 字段、挂点、门判据、验收口径；含 AGENTS.md 架构调整重大事项：SSOT 升版 / V1 边集 / glue 语义新增 / ADR 级阈值） | 冻结偏差点 → AskUserQuestion 拍板留痕（启动提示词 §③ 明文）→ 确认后走变更控制升版并回对受影响工单 |
| R2 方案标注人工的验证 | 真实靶场相关验证（本需求 out-of-scope 不开打，预期为空；如出现 → 打包《人工验证待办清单》） | 每阶段 P3 末打包，用户批量执行后回填证据 |
| R3 环境依赖 | 6 个 local.yaml 本机资源（CI 无此资源 → 环境门 skip 先例 R6）；推送凭据 | 入《环境依赖清单》；提供前相关用例 CI skip、本地实跑留证 |

## 五、跨会话续跑协议（先例 §五 · 单写者）

- 状态文件：`.planning/execution_status.md`（全需求共用，追加式续写，不改写历史记录）；本需求经头部 `active_requirement_slug` 定位；单写者协议：谁持有工单谁写，`fetch → 重读最新 → 落笔 → push`，发现他方已写即让行，绝不自动裁剪他人记录（fail-closed）。
- 执行日志：根级 `.planning/execution_log.jsonl`（append-only）；本需求工单以 ticket=ROE-P<N>-<NN> 标注。
- 阶段产物：`.planning/stages/roe-implementation/<stage>/`（条目清单、门禁记录、评审记录）。
- 续跑动作：读状态文件 → 校验上次门完成状态 → 定位当前阶段/工单 → 按本文继续；禁止跳过门。

## 六、技能执行纪律（先例 §六 同型 · 原文优先、一次一份）

统一格式：按 `.planning/skills/dev-workflow/SKILL.md` 编排；P0 技能落位经 skill-onboarding 全流程（S-EX-3 分级定位 + 命名预检 + 三件登记 + validate 断言）；立项/归档经 requirement-bootstrap；外部技能槽位（如 P3 双轴评审）原文点名调用、一次一份、禁复制进仓库。红线：新增文档/代码零绕过 `glue/run.py` 命令；规划产物仅落 `.planning/`。

## 七、提交与推送（先例 §七 同型 · 用户级硬约定）

- 一工单一分支：`auto/<日期>-<工单号>`，自最新 origin/main 拉出；主树脏时用隔离工作树（`git worktree add`），用完 remove。
- 合并方式 = rebase merge（linear history）；PR 必检 CI 四 job 全绿；merge 前核 checks 存在且 main==PR base（陈旧则 update-branch 后复验）。
- 推送三方式轮询（ssh → gh → git，每方式至多一次，同任务内不重试已失败方式；全败登记原因转人工兜底）；禁 force push / --no-verify；禁破坏提交历史、禁丢提交。
- 共享文件（AGENTS.md / engines.yaml / intent_to_cli.yaml / framework-mapping.yaml / constraints.txt / execution_status.md）改动先在 execution_status.md 登记占用。
- bookkeeping 禁直推 main（保护分支钩子恒拒，恒走 PR）。

## 八、最终交付定义（kickoff §⑥⑦ 同型）

1. 设计 §8 P0–P3 验收列逐条用例全绿并回填证据（门-P3-P0/P1/P2/P3 判定记录）。
2. roe-authoring validate 断言通过 + 三件登记核对（README §7.1 / linkage-map / 索引回填）。
3. 6 个现存 local.yaml 迁移后与 T1 派生渲染逐字节等价（零差异验证）。
4. 全部 PR 并入 main（CI 绿）+ 带证据收尾报告（提交号 / 门结论 / 覆盖率 / 遗留清单）+ 全量套件单发 EXIT 0 零回归。

## 九、双机与 CI/CD（先例 §九 同型 · 通用协议）

> 定位：编排层协议，不改动事实源；与设计/SSOT 冲突时以设计/SSOT 为准（§0.2）。

### 9.1 角色划分

| 角色 | 载体 | 职责 |
|---|---|---|
| 规划机（本机） | 人在环 | ① R1 拍板（架构级变更 · AskUserQuestion）；② R2 人工验证批量执行回填；③ R3 环境凭据提供；④ 终验宣布确认 |
| 执行机 | 无人值守 | 定时触发续跑 → 状态机 + 自动门 → TDD 实施 → 工单分支 push → PR → CI 全绿自动并入 main → 状态回写 |

### 9.2 停机点、确认通道与执行机触发

- 停机点 = 三类升级人工（R1/R2/R3）+ 需求终验宣布：到达即把待办打包写入《execution_status.md》并 push，对应工单/阶段挂起，其余继续。
- 确认通道：① 《execution_status.md》`等待人工` 置否；② commit 信息 `确认: <类型>-<编号>`；③ push main。
- 执行机触发：定时任务 → `git fetch` → 仅当 `等待人工 = 否` 且存在未完成工单时启动新会话续跑；否则退出不动作。
- 并行边界：夜跑队列（`.planning/stages/night-relay/` 台账，audit-baseline-optimization-2026-12-28 闭环方案 AB 余单）与本需求并行运行——其依据 = closed_loop_plan + 队列台账，不依赖本需求 slug；两线共享 execution_status.md / execution_log.jsonl 单写者协议与全量单发纪律。

### 9.3 分支与合并策略

- 一工单一分支：`auto/<日期>-<工单号>`，自最新 main 拉出；PR 标题含工单号。
- 合并方式 = rebase merge（linear history，required_linear_history 强制）；落地提交 SHA 相对分支被重写，追溯锚点 = PR 编号 + 落地提交消息（含工单号）。
- PR 必检 + 自动合并：CI 四 job 全绿自动并入；分支保护五条（禁 force-push / 禁删除 / CI 必检 + strict up-to-date / required_linear_history / conversation resolution），enforce_admins 生效。

### 9.4 并行规则（并行单位 = 阶段内无共享文件重叠工单；阶段序列串行不变）

1. 一工单一分支互不共享工作区（多任务时用 git worktree 按分支分目录）。
2. 共享文件串行化：锁中工单排队不并行（锁 = 《execution_status.md》"占用共享文件"字段）。
3. 《execution_status.md》单写者协议：谁持有工单谁写；写入走 `fetch → 改 → push`（冲突重试 ≤2）；追加式记录冲突极少，冲突即停升级，绝不自动裁剪他人记录（fail-closed）。
4. 冲突升级：共享文件代码冲突执行机不得自行裁决 → 冻结该工单入《待拍板队列》（R1 路径），继续其余。

### 9.5 CI/CD 实践原则（先例 §9.5 同型 · 个人项目最小干预）

- 四类 job（SSOT chapters/08 §8.3 唯一出处）：静态校验 →（架构文档一致性 ∥ 冒烟测试 ∥ 证据演练）fan-out。
- 并发去重：concurrency group=<分支>；依赖缓存按 constraints.txt（pyrit==1.2.1）重建 .venvs/pyrit；零密钥（全 mock target）。
- 真实授权靶场实跑不上 CI（本需求 out-of-scope 不开打）；新增测试随 `python -m unittest discover -s tests -v` 自动纳入既有 job，不改 job 结构。

### 9.6 数据完整性分层（先例 §9.6 同型）

| 层 | 机制 | 载体 |
|---|---|---|
| 1 git 历史层 | 提交哈希链 + 追加式历史 + 禁 force-push/禁删除 | 分支保护 ①② |
| 2 CI 闸门层 | PR 必检 + up-to-date + auto-merge | 分支保护 ③ + SSOT chapters/08 §8.3 |
| 3 证据层 | 证据包 SHA-256 哈希链 + run-id 目录隔离 | glue/evidence.py（ADR-001 v3） |
| 4 阶段门层 | 门-P3 覆盖率 100% + 双轴评审 | §二 |
| 5 终验兜底层 | 需求终验：验收列全绿 + 门全绿才宣布完成 | §八 |

### 9.7 附录「执行机环境预置清单」

> 先例全文在归档 MC §九 9.7 附录（`.planning/archive/topics/llm-security-optimization/requirements/automated_execution_master_control.md`）；本需求沿用同型基线：系统基线（Python 3.11+/Git ≥2.40）+ 仓库凭据（最小权限 PAT · 禁明文落盘）+ 执行器载体（WorkBuddy 定时自动化或 agent CLI）+ 自动触发轮询（仅当 `等待人工=否` 且有未完成工单）+ R3 环境依赖表 + 边界禁区（不做方案级改判/不共享凭据）。具体依赖差异（6 个 local.yaml 本机资源）按 R3 到达时登记。

## 十、联动更新协议（设计升版时本文件义务）

ROE 设计按变更控制升版（v1.3→v1.4+）时，同一事务内：① 本文头部 SSOT 版本引用同步（CI 版本一致步骤依赖）；② 状态机阶段工单映射、门判据、红线表同步；③ 模板与工单队列矩阵/头部引用同步；④ 涉执行层架构先升 SSOT（§0.4）+ AGENTS.md 版本行 + 三处一致 CI 校验。

## 记录

- 2026-12-30 v1.0（requirement-bootstrap 立项 · 用户 `确认` 启动提示词）：以需求先例（skill-driven-engagement-platform 总控 v1.1）为格式基准实例化；`active_requirement_slug: roe-implementation` 置位（execution_status.md 头部同批同 PR）；SSOT 引用 v8.2；规格唯一出处 = `.planning/governance/roe-design-v0.1.md` v1.3（governance 载体引用不复制，三配套 = 模板 + 总控 + 工单队列，对齐启动提示词 §⑦ 交付物清单）；状态机 P0→P3 四阶段 11 工单；已拍板项（scope schema 变更 2026-12-30）登记在案。
