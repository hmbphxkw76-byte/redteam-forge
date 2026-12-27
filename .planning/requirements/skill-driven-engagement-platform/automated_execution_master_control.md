# 自动化执行总控（skill-driven-engagement-platform · 配套设计 v0.2.1）

> 版本：v1.1｜日期：2026-12-27｜门判据 L2 升级（决策 177）：门-T 判据③与门-P3 判据③追加「验证载体/验证流程改动须附端到端自证实跑证据（cleanup 后证据存活）」（源自 create-verification-skill 自证纪律 · 用户拍板门-T+门-P3 双落点）；状态机/门结构/红线其余语义零改动。
> 版本：v1.0.1｜日期：2026-12-25｜v1.0.1 结构对齐增补（CI static-checks F-06/S-05 slug 条件断言修复 · 夜跑队列 1226-M4 收口波及）：v1.0 实例化时 slug 行尚未置位，本地 validate_skill 按无活跃需求态放行（需求级断言跳过）；slug 置位与 MC 同 PR 落盘后，校验器断言升级——补 §〇 续跑入口 + §九 9.2/9.3/9.4 子节与 9.7 附录注记（F-06 锚点）；状态机/门判据/红线语义零改动，纯结构增补。
> 版本：v1.0｜日期：2026-12-25｜初始化（夜跑队列 1226-M4 · 决策 160② slug 绑定）：以归档先例 `.planning/archive/topics/llm-security-optimization/requirements/automated_execution_master_control.md` 为格式基准实例化本需求级总控；状态机 = 设计 §九 阶段 A→E；门-P1 已 PASS（`A/gate-P1-A-2026-12-24.md` 判据 ①–④ 4/4）；SSOT 版本引用 **v7.7**（CI 版本一致步骤依赖——ci.yml P1-2 slug 动态校验：本文件须含现势 SSOT 版本串，漂移即 fail-closed）。
> **地位声明**：本文件是执行编排工具（需求级流程文件 · bookkeeping 层），不是事实源。规格只引用《skill_driven_engagement_platform_design.md》v0.2.1（下称"设计"，路径 `.planning/requirements/skill-driven-engagement-platform/`）；执行层架构与治理以 `docs/architecture/INDEX.md`（v7.7，下称"SSOT"——INDEX.md + chapters/ 为架构唯一事实源）为准。冲突以设计/SSOT 原文为准；本文件禁含 SSOT 语义改写，发现规格问题一律走 P4 变更控制（SSOT chapters/00 §0.4），禁止就地私改。
> **续跑方式**：任意新会话引用本文件 → 读 `.planning/execution_status.md`（本需求经头部 `active_requirement_slug: skill-driven-engagement-platform` 定位）→ 按本文状态机定位当前工单续行；按 §五 单写者协议落账。

## 〇、续跑入口（新会话提示词正文 · 先例 §〇 同型）

> 定位：本节为便利入口，不承载规格；规格仍只引用 SSOT 与设计章节号（§0.2 单一出处纪律）。任意新会话可整块拷贝以下代码块作为首条消息。

```text
【redteam-forge · skill-driven-engagement-platform 续跑总控】
角色：redteam-forge 项目执行会话（规划机/执行机按 .planning/execution_status.md 双机状态字段落位）。
工作目录：D:\文档\GitHub\redteam-forge

一、唯一权威（只引用路径与章节号，禁止凭记忆复述规格）
- 架构 SSOT：docs/architecture/INDEX.md（v7.7；chapters 00–12 为架构唯一事实源；变更控制 = chapters/00 §0.4）
- 设计：.planning/requirements/skill-driven-engagement-platform/skill_driven_engagement_platform_design.md（v0.2.1）
- 进度真源：.planning/execution_status.md（双机状态 / 决策日志 / 待拍板队列 / handoff）
- 编排：.planning/requirements/skill-driven-engagement-platform/automated_execution_master_control.md（本文）
- 上下文：AGENTS.md（核心规则/扩展规则/资产索引；plan:v7.7）
- 流程技能：.planning/skills/dev-workflow/SKILL.md（唯一流程编排入口）+ .planning/skills/framework-review/SKILL.md（维护期/季度复核）

二、环境（已就绪，禁止重复安装）
- repo 内 .venvs/pyrit = CPython 3.13.13 + pyrit==1.2.1（ADR-004 唯一安装位，禁系统安装）
- gh 账号 hmbphxkw76-byte；推送三方式轮询（ssh→gh→git，每种至多一次）

三、执行协议
1. 先读 .planning/execution_status.md 全文 → 按本文状态机定位当前阶段与 frontier → 直接续行。
2. 领单前 git fetch origin + 核对进度真源——同一工单同一时刻仅一个会话持有（夜跑队列 = .planning/stages/night-relay/ 队列台账）。
3. 工单实施：分支 auto/<日期>-<工单号> 自最新 main 拉出 → 工单粒度 commit → PR → CI 四 job 绿 → rebase 并入（线性历史）。
4. 主树脏（未跟踪残留）→ git worktree add 隔离树内操作，用完 remove。
5. 测试一律 .venvs/pyrit/Scripts/python.exe；全量单发禁并行。
```

## 一、执行状态机（总序）

阶段序列（设计 §九，串行；阶段内可并行但须无资源共享冲突）：

```text
A 契约与治理（当前）→ B skill 契约与编译样板 → C 多主机战役与 scope 信封 → D 证明与交付 → E 调度扩展、经验闭环与基准
```

| 阶段 | 范围（设计章节） | 出口门 |
|---|---|---|
| A 契约与治理 | A-01 P4 升版与模块落位（已兑现：夜跑队列 1226-M3 · PR #216 rebase 65b78bb · SSOT v7.6→v7.7）；A-02 四契约 schema（skill.yaml/action_registry/engagement/proof）+ 校验器；A-03 依赖选型（PDF/7z）与 license 评审；A-04 V1 边与测试载体登记；A-05 实施单 | 门-P1 **PASS**（`.planning/stages/skill-driven-engagement-platform/A/gate-P1-A-2026-12-24.md` · 4/4）；schema 负例全拒；三闸一致 |
| B skill 契约与编译样板 | B-01 skillspec/action loader；B-02 skillbook 编译 IR+hash；B-03 prompt-injection manifest + harness 参数化；B-04 `run.py --skill` 增量入口；B-05 一致性/负例测试 | 门-T；样机 AIVP 复跑参数生效；旧测试零回归 |
| C 多主机战役与 scope 信封 | C-01 scope engagement 段与 matcher；C-02 engagement 状态机与资产图；C-03 动作执行入口扩展（glue/actions+engines）；C-04 3 主机链演练；C-05 发现越界负例 | 门-T；AC-04/AC-05 绿；旧 scope 回归 |
| D 证明与交付 | D-01 proof.py/Card+gate；D-02 截图摄取/脱敏/quarantine 管线；D-03 report_export 模板+PDF+7z；D-04 operator 集成；D-05 导出件命名/格式负例 | 门-T；AC-06 绿；报告证据引用 100% 解析 |
| E 调度扩展、经验闭环与基准 | E-01 评分感知调度与 proof reserve/诱饵止损；E-02 传统向量动作包；E-03 经验回灌 registry；E-04 10 主机基准实验室与模拟评分；E-05 素材与文档闭环 | 门-P3；AC-07/AC-08/AC-09；两轴评审 0 阻塞 |

- **当前工单**：SDE-A-01 写入面已由 1226-M3 兑现（SSOT v7.7 落位 · 决策 160① R-03 用户 2026-12-25 12:46 确认）；当前 frontier = SDE-A-02∥A-03∥A-04（待新队列预告派发，依据 `.planning/stages/night-relay/2026-12-26_queue.md` 后续夜排队预告口径）。
- 每阶段循环：P1 启动 → 逐工单 P2 实施 → P3 验收；P4 任意时刻插入，插入并升版后回 P1 重新对齐受影响工单。
- 本节 frontier 为初始化时点快照，以 `.planning/execution_status.md` 为唯一进度真源。

## 二、自动化门（格式基准先例 §二 · 最小干预）

| 门 | 时机 | 自动判据（全部满足即自动放行） | 失败处置 |
|---|---|---|---|---|
| 门-P1 | P1 产出后 | 已判定 **PASS 4/4**（条目↔设计 §九 行数一致零遗漏 / 歧义清零 / 工单三要素齐 + done_when/max_steps / 红线核对含 glue 落位）；记录 `.planning/stages/skill-driven-engagement-platform/A/gate-P1-A-2026-12-24.md` | 有缺口 → 补齐后重跑本门 |
| 门-T | 每工单完成 | ① 关联测试绿（TDD 红→绿或纯文档单注明免跑理由）；② 契约/schema 负例先行（三负例拒收）；③ 三闸 + validate_skill×2 全绿 + 验证载体/验证流程改动须附端到端自证实跑证据（cleanup 后证据存活 · L2 决策 177）；④ SSOT 版本三处一致（INDEX / AGENTS.md / 本文引用） | 不绿 → 修复重跑；方案缺口 → P4 |
| 门-P3 | 阶段 E 收尾 | ① 条目覆盖率 100%；② code-review 双轴评审记录完成（以设计 v0.2.1 章节号为基线）；③ 测试实跑绿 + CI 四 job 绿 + 版本一致 + 验证载体端到端自证实跑证据（cleanup 后证据存活 · L2 决策 177） | 评审发现方案级偏差 → P4 |

门禁记录模板与落点同先例：`.planning/stages/skill-driven-engagement-platform/<stage>/<门>-<阶段>-<时间>.md`（标题/判定对象/结论/判据逐项表/失败项与补救去向/记录）。

## 三、自主决策原则（遇歧义自动择优，按序取第一条适用）

1. 设计原文有规定 → 照办，决策记录引用章节号。
2. 最小工件原则 → 实现必须能落设计 §3.1 模块清单某行（或既有 SSOT §7.1 树既有位置）；落不进去 = 方案缺口 → P4。
3. 安全默认 fail-closed（scope 校验不可验证即拒绝；所有执行经 glue/run.py）。
4. 可测性优先 → 两种等价实现取验收可断言者（tests/ 载体先行）。
5. 均不适用 → 记入《待拍板队列》，跳过该工单继续其余（不阻塞）。

全部自主决策追加至 `.planning/execution_status.md` 决策日志；用户可随时否决，否决项按 P4 流程处置。

## 四、升级人工（三类 · 批量打包 · 不逐项阻塞）

| 类别 | 触发条件 | 自动化处置 |
|---|---|---|
| R1 方案级改判 | 设计/SSOT 语义级改判（schema 字段、模块落位、门判据、验收口径） | 冻结偏差点 → 影响面 grep → 草案入《待拍板队列》；用户确认后走 SSOT §0.4 变更控制升版并回 P1 |
| R2 方案标注人工的验证 | 真实靶场实测、人工抽检、跨 agent 实测 | 每阶段 P3 末打包《人工验证待办清单》，用户批量执行后回填证据 |
| R3 环境依赖 | AIVP 靶场端点、PDF/7z 工具链 license 落地、推送凭据 | 入《环境依赖清单》；提供前相关工单挂起，其余继续 |

## 五、跨会话续跑协议（先例 §五 · 单写者）

- 状态文件：`.planning/execution_status.md`（全需求共用，追加式续写，不改写历史记录）；本需求经头部 `active_requirement_slug` 定位；单写者协议：谁持有工单谁写，`fetch → 重读最新 → 落笔 → push`，发现他方已写即让行，绝不自动裁剪他人记录（fail-closed）。
- 执行日志：根级 `.planning/execution_log.jsonl`（append-only）；夜跑队列工单以 `order=1226-M<N>` 标注。
- 阶段产物：`.planning/stages/skill-driven-engagement-platform/<stage>/`（条目清单、工单集、门禁记录、评审记录）。
- 续跑动作：读状态文件 → 校验上次门完成状态 → 定位当前阶段/工单 → 按本文继续；禁止跳过门。

## 六、技能执行纪律（matt-pocock-skills 路由 + dev-workflow 唯一编排）

统一格式：`Skill(matt-pocock-skills)` → 按 SKILL.md 路由表定位唯一技能 → 读 `references/<技能名>.md` 原文 → 严格执行。三铁律：① 原文优先，禁止凭记忆执行；② 一次只加载一份；③ 附件按 `<技能名>__<原路径>` 换算后读取。技能与工步对应：grill-with-docs→P1-2；to-spec/to-tickets→P1-3（两次独立加载）；implement-spec 或 implement→P2-1；tdd→P2-2；code-review→P3-3；domain-modeling→P4-2；diagnosing-bugs→P2 故障按需；handoff→会话收尾。流程编排（P1–P5 调度、自主决策自动化）按 `.planning/skills/dev-workflow` 执行；framework-review = 维护期/季度复核。

## 七、提交与推送（先例 §七 · 用户级硬约定）

- 一工单一分支：`auto/<日期>-<工单号>`（夜跑队列口径如 `auto/1226-M4`），自最新 origin/main 拉出；主树脏时用隔离工作树（`git worktree add`），用完 remove。
- 合并方式 = rebase merge（linear history）；PR 必检 CI 四 job 全绿；merge 前核 checks 存在且 main==PR base（陈旧则 update-branch 后复验）。
- 推送三方式轮询（ssh → gh → git，每方式至多一次，同任务内不重试已失败方式；全败登记原因转人工兜底）；禁 force push / --no-verify。
- 共享文件（AGENTS.md / engines.yaml / intent_to_cli.yaml / framework-mapping.yaml / constraints.txt / execution_status.md）改动先在 execution_status.md 登记占用。
- bookkeeping 直推被拒且为非快进（他方先推）→ fetch + rebase origin/main 后同方式重推一次；仍被拒走 PR 收口。

## 八、最终交付定义（先例 §八 · 同型）

1. 设计 §八 8.1 需求级验收 AC-01..AC-09 全绿并回填证据。
2. 阶段 B–E 出口门（门-T×3 + 门-P3）全绿记录。
3. P5 型复盘 + 全量审计记录（全量测试零回归 + CI 四 job 全绿 + 版本三处一致）。

## 九、双机与 CI/CD（先例 §九 同型 · 通用协议）

> 定位：编排层协议，不改动事实源；与设计/SSOT 冲突时以设计/SSOT 为准（§0.2）。设计口径（用户确认 2026-12-18）：个人纯开发项目，人工干预最小化——人只保留五类确认点与停机点处置，其余全自动。

### 9.1 角色划分

| 角色 | 载体 | 职责 |
|---|---|---|
| 规划机（本机） | 人在环 | ① R1 拍板；② R2 人工验证批量执行回填；③ R3 环境凭据提供；④ 终验宣布确认 |
| 执行机 | 无人值守 | 定时触发续跑 → 状态机 + 自动门 → P2 实施 + TDD → 工单分支 push → PR → CI 全绿自动并入 main → 状态回写 |

### 9.2 停机点、确认通道与执行机触发

- 停机点 = 三类升级人工（R1/R2/R3）+ 终验宣布：到达即把待办打包写入《execution_status.md》并 push，对应工单/阶段挂起，其余继续。
- 确认通道：① 《execution_status.md》`等待人工` 置否、`人工确认至` 填阶段/工单号；② commit 信息 `确认: <类型>-<编号>`；③ push main。
- 执行机触发：定时任务（Windows 任务计划程序或 WorkBuddy 定时自动化）→ `git fetch` → 仅当 `等待人工 = 否` 且存在未完成工单时启动新会话续跑；否则退出不动作。

### 9.3 分支与合并策略

- 一工单一分支：`auto/<日期>-<工单号>`，自最新 main 拉出；PR 标题含工单号。
- 合并方式 = rebase merge（linear history，required_linear_history 强制）；落地提交 SHA 相对分支被重写，追溯锚点 = PR 编号 + 落地提交消息（含工单号）。
- PR 必检 + 自动合并：CI 四 job 全绿自动并入；分支保护五条（禁 force-push / 禁删除 / CI 必检 + strict up-to-date / required_linear_history / conversation resolution），enforce_admins 生效。

### 9.4 并行规则（并行单位 = 阶段内工单；阶段序列串行不变）

1. 一工单一分支互不共享工作区（多任务时用 git worktree 按分支分目录）。
2. 共享文件串行化：锁中工单排队不并行（锁 = 《execution_status.md》"占用共享文件"字段）。
3. 《execution_status.md》单写者协议：谁持有工单谁写；写入走 `fetch → 改 → push`（冲突重试 ≤2）；追加式记录冲突极少，冲突即停升级，绝不自动裁剪他人记录（fail-closed）。
4. 冲突升级：共享文件代码冲突执行机不得自行裁决 → 冻结该工单入《待拍板队列》（R1 路径），继续其余。

### 9.5 CI/CD 实践原则（先例 §9.5 同型 · 个人项目最小干预）

- 四类 job（SSOT chapters/08 §8.3 唯一出处）：静态校验 →（架构文档一致性 ∥ 冒烟测试 ∥ 证据演练）fan-out——静态最廉价先跑统一前置；smoke/evidence 无数据依赖并行（O1，2026-12-26 用户确认，快速失败语义与必检清单不变）。
- 并发去重：concurrency group=<分支>；依赖缓存按 constraints.txt（pyrit==1.2.1）重建 .venvs/pyrit；零密钥（全 mock target）；不采纳 Dependabot（ADR-004 精确锁冲突）。
- 真实授权靶场/Kali/AD system 态实跑不上 CI——按 R3 以授权测试环境内自托管 runner 或执行机本地实跑承接。
- 新增测试随 `python -m unittest discover -s tests -v` 自动纳入既有 job，不改 job 结构。

### 9.6 数据完整性分层（先例 §9.6 同型）

| 层 | 机制 | 载体 |
|---|---|---|
| 1 git 历史层 | 提交哈希链 + 追加式历史 + 禁 force-push/禁删除 | 分支保护 ①② |
| 2 CI 闸门层 | PR 必检 + up-to-date + auto-merge | 分支保护 ③ + SSOT chapters/08 §8.3 |
| 3 证据层 | 证据包 SHA-256 哈希链 + run-id 目录隔离 | glue/evidence.py（ADR-001 v3） |
| 4 阶段门层 | 门-P3 覆盖率 100% + 双轴评审 | §二 |
| 5 终验兜底层 | P5 型终验：覆盖全 + 门全绿才宣布完成 | §八 |

### 9.7 附录「执行机环境预置清单」（先例 §9.7 同型注记）

> 定位：先例全文在归档 MC §九 9.7 附录（`.planning/archive/topics/llm-security-optimization/requirements/automated_execution_master_control.md`）；本需求执行机沿用同型基线：系统基线（关睡眠/Python 3.11+/Git ≥2.40）+ 仓库凭据（最小权限 PAT · 禁明文落盘）+ 执行器载体（WorkBuddy 定时自动化或 agent CLI）+ 自动触发轮询（仅当 `等待人工=否` 且有未完成工单）+ R3 环境依赖表 + 边界禁区（不做方案级改判/不共享凭据）。适用机型 = 授权测试网络内的执行机；规划机（本机）无需执行本附录。具体依赖差异（AIVP 端点、PDF/7z 工具链）按 R3 到达时登记。

## 十、联动更新协议（设计 §0.4 升版时本文件义务）

设计按变更控制升版（v0.2.x）时，同一事务内：① 本文头部 SSOT 版本引用同步（CI 版本一致步骤依赖）；② 状态机阶段工单映射、门判据、红线表同步；③ 模板（implementation_alignment_prompt_template.md）矩阵/头部引用同步；④ 涉执行层架构先升 SSOT（§0.4）+ AGENTS.md 版本行 + 三处一致 CI 校验。

## 记录

- 2026-12-25 v1.0.1（夜跑队列 1226-M4 收口波及 · CI F-06/S-05 slug 断言修复）：补 §〇 续跑入口 + §九 9.2/9.3/9.4/9.5/9.6/9.7 全子节 + §六 技能执行纪律 + §八 最终交付定义 + §十 联动更新协议——先例同型结构对齐；状态机/门判据/红线语义零改动，纯结构增补。v1.0 及此前记录保留。
- 2026-12-25 v1.0（夜跑队列 1226-M4 · 决策 160②）：以归档先例为格式基准初始化实例化；`active_requirement_slug: skill-driven-engagement-platform` 置位（execution_status.md 头部同批同 PR）；SSOT 引用 v7.7；门-P1 PASS 承接（A/gate-P1-A-2026-12-24.md）；当前工单 SDE-A-01 写入面已兑现（1226-M3 · PR #216），frontier = SDE-A-02∥A-03∥A-04。
