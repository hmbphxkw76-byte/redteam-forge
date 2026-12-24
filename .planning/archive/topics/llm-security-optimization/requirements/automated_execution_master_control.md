# 自动化执行总控（llm-security-optimization · 配套优化方案 v0.10.1 + 模板 v1.3）

> 版本：v1.13｜日期：2026-12-25｜v1.13 增补（SSOT 升版 v7.6 引用同步 · planning-decouple-lifecycle Phase2 · 决策 150 夜跑预授权）：SSOT 活引用同步 v7.6（§一 上下文行/§〇 状态行——增补区翻转 8 章 supplement_status 已实施 + 冻结清单转正 T1 + lint 单源化 T2 + 归档处置行改判 T3）；状态机结构、门判据、红线零改动；v1.12 及此前记录保留。
> 版本：v1.12｜日期：2026-12-24｜v1.12 增补（SSOT 升版 v7.5 引用同步 · planning-decouple-lifecycle Phase1 · 决策 146）：SSOT 活引用同步 v7.5（§一 上下文行/§〇 状态行——lint 检查 6 工程面反耦合禁令 + 工程面 slug 引用中性化 4 处，INDEX/chapters/03/INDEX §13 处置段/测试头注）；状态机结构、门判据、红线零改动；v1.11 及此前记录保留。
> 版本：v1.11｜日期：2026-12-21｜v1.11 增补（§一 阶段归属派生表对齐方案 §9.2 · 决策 83/84）：阶段 C 行移除「→ WP-12（人机协同治理）∥ WP-13（框架深度补齐）」尾段（与阶段 C P1 条目清单 11 项、矩阵 WP-12/13 空行不符）；阶段 E 行 WP-11 之后追加 WP-12 ∥ WP-13（§9.2 静态主线尾段锚注）；阶段 D 行 WP-14 补跨阶段依赖注记（完成态收口依赖 WP-13）。归属审计依据 `.planning/spike/matrix_row_attribution_audit.md`；方案/模板/SSOT 零改动（§0.4 未触发）；状态机结构、门判据、红线零改动；v1.10 及此前记录保留。
> 版本：v1.10｜日期：2026-12-21｜v1.10 增补（合并策略迁移 rebase merge + 分支保护两项启用 · 决策 80）：合并方式 **merge commit（非 squash）→ rebase merge（linear history）**——required_linear_history + required_conversation_resolution 两项保护启用（用户拍板「走 B，修订条款后把这两项启用」+ 合并方式改 rebase 拍板），线性历史强制下 merge commit 合并被禁；落地提交 SHA 相对分支被重写，追溯锚点 = PR 编号 + 落地提交消息（含工单号），小步提交轨迹以 rebase 后线性链保留；§〇/§七/§9.3 联动（gh pr merge --auto --rebase；分支保护三条扩为五条含 enforce_admins；bookkeeping main 直推口径改为 PR 通道）；SSOT 零改动（chapters 无合并策略文字，§0.4 未触发）；状态机结构、门判据、红线零改动；v1.9 及此前记录保留。
> 版本：v1.9｜日期：2026-12-20｜v1.9 增补（SSOT 升版 v7.4 引用同步 · R1-05 拍板执行 · 决策 79）：SSOT 活引用同步 v7.4（头部/§〇/地位声明；AGENTS plan:v7.4——§4.2.9 增补区执行序对齐注记）；状态机结构、门判据、红线零改动；v1.8 及此前记录保留。
> 版本：v1.8｜日期：2026-12-20｜v1.8 增补（SSOT 升版 v7.3 + R1-04 矩阵行数口径联动 · 决策 62）：SSOT 活引用同步 v7.3；模板引用 v1.2→v1.3、优化方案 v0.10.0→v0.10.1；覆盖矩阵行数口径 191→190（M 36→M 35，§〇/门-P5/§八 联动）；状态机结构、门判据、红线零改动；v1.7 及此前记录保留。
> v1.7 增补（治理技能去重与接线 · 决策 60）：治理技能删 5 留 2（dev-workflow 唯一编排入口 + framework-review 维护期）；§二 新增门禁记录模板 + 可机械化项由 CI 四 job 承载说明；§四/§五/§六 接线 R1 走模板 P4、R2/R3 清单回写、状态/日志单写者、治理技能口径；模板引用 v1.1→v1.2；SSOT v7.2 引用保留不变；状态机结构、门判据、红线零改动；v1.6 及此前记录保留。
> v1.6 增补（SSOT 升版 v7.2 引用同步）：头部/§〇/§一 的 SSOT 引用同步 v7.2（CI 版本一致步骤依赖）；状态机结构、门判据、红线零改动；v1.5 及此前记录保留。
> v1.5 增补（阶段 A P1 需求段清理 · 决策 58）：头部 frontier 快照、§〇 主线锚点与 §一 阶段 A 前置移除 llm-security-optimization 阶段 A P1 指针（该需求段从未初始化，按用户指令清理）；SSOT v7.1 引用保持不变（CI 版本一致步骤依赖）。
> v1.4 增补（SSOT v7.1 实施状态对齐）：阶段 A 前置基线由 v6.7→v6.8 升版更正为 v7.0 已闭环 + v7.1 注记基线；头部 SSOT 引用随 SSOT 升版同步至 v7.1（CI 版本一致步骤依赖）；frontier 快照（历史）曾指向 llm-security-optimization 阶段 A P1。
> v1.3 增补（.planning 四层结构收编）：原独立入口《new_session_startup_prompt.md》提示词正文全文并入本文 §〇（续跑入口），原《executor_environment_setup_checklist.md》全文并入本文 §九 9.7 附录。
> 历史：v1.2（ARCH-SSOT-001 · P3）：自包含化——顶层《automated_execution_master_control.md》v1.1 归档，其 §四/§五 通用协议已由本文需求适配版承载、§九 双机与 CI/CD 协议全文并入本文 §九；头部修正（模板引用 v1.0→v1.1 漂移；SSOT 引用迁移 docs/architecture/INDEX.md v7.0）
> **地位声明**：本文件是执行编排工具，不是事实源。规格只引用《llm_security_optimization_plan.md》v0.10.1（下称"优化方案"，路径 `.planning/requirements/llm-security-optimization/llm_security_optimization_plan.md`）；执行层架构与治理以 `docs/architecture/INDEX.md`（v7.6，下称"SSOT"——INDEX.md + chapters/ 为架构唯一事实源，§ 号与 v6.8 一致冻结）为准；流程只引用本需求《implementation_alignment_prompt_template.md》v1.3 的 P1–P5 块（下称"模板"）。冲突以优化方案/SSOT 原文为准，发现方案问题一律走 P4，禁止就地私改。
> **续跑方式**：任意新会话输入"继续执行 LLM 安全优化总控"（或引用本文件）→ 读 `.planning/execution_status.md` 的 llm-security-optimization 段 → 按本文状态机定位当前工单续行；无该段则按 §五 初始化。

## 〇、续跑入口（新会话提示词正文 · 原独立入口全文并入 · v1.3）

> 定位：原 `.planning/new_session_startup_prompt.md`（v1.2）提示词正文整块并入本文，原文件已删除；以下代码块即新会话首条消息可整块拷贝的权威入口。本节为便利入口，不承载规格；规格仍只引用 SSOT/优化方案章节号（§0.2）。

```text
【redteam-forge · 新会话续跑总控】
角色：redteam-forge 项目执行会话（规划机/执行机皆可，按 .planning/execution_status.md 双机状态字段落位）。
工作目录：D:\文档\GitHub\redteam-forge

一、唯一权威（只引用路径与章节号，禁止凭记忆复述规格）
- 架构 SSOT：docs/architecture/INDEX.md（v7.6；chapters 00–12 为架构唯一事实源，§ 号与 v6.8 冻结一致；
  变更控制 = chapters/00 §0.4；文档治理 = chapters/11）
- 优化方案：.planning/requirements/llm-security-optimization/llm_security_optimization_plan.md（v0.10.1，架构语义
  已吸收至 docs/architecture 增补区标"待实施"，本文为需求级留档与工单细节出处）
- 模板：.planning/requirements/llm-security-optimization/implementation_alignment_prompt_template.md（v1.3；P1–P5 块
  + 覆盖矩阵 190 行）
- 进度真源：.planning/execution_status.md（双机状态 / 决策日志 / 待拍板队列 / handoff）
- 编排：.planning/requirements/llm-security-optimization/automated_execution_master_control.md（v1.11；状态机 + 自动门
  + §九 双机/CI-CD 协议自包含）
- 上下文：AGENTS.md（核心规则/扩展规则/资产索引；plan:v7.6；含"架构 SSOT: docs/architecture/INDEX.md"
  指针行）
- 流程技能：.planning/skills/dev-workflow/SKILL.md（唯一流程编排入口；含文档联动门，规格仍以 SSOT 为准）+ .planning/skills/framework-review/SKILL.md（维护期/季度复核）

二、环境（已就绪，禁止重复安装）
- repo 内 .venvs/pyrit = CPython 3.13.13 + pyrit==1.2.1（ADR-004 唯一安装位，禁系统安装）
- gh 账号 hmbphxkw76-byte（classic token，keyring）；allow_auto_merge 已开启；分支保护①②③已启用

三、执行协议
1. 先读 .planning/execution_status.md 全文 → 按需求总控状态机定位当前阶段与 frontier → 直接续行。
2. 领单前先 git pull --rebase 并核对execution_status.md"当前工单"字段——同一工单同一时刻仅一个会话持有。
3. 工单实施走总控 §九 9.3：分支 auto/LLM-<阶段>-<NN> 自最新 main 拉出 → 工单粒度 commit → PR → CI/门
   → rebase 并入（线性历史，小步轨迹保留；required_linear_history 强制，决策 80）。
4. 编排层 .planning bookkeeping 单写者协议（pull --rebase → 改 → push，冲突重试 ≤2，
   冲突即停升级）；分支保护下 main 直推被拒，一律走小 PR chore/bookkeeping-* → CI 四 job 绿 → rebase 并入（PR #40 实测，决策 80 对齐）。
5. 推送三方式轮询（ssh→gh→git，每方式至多一次；全败登记原因，留 GitHub Desktop 人工兜底）。

四、主线与锚点
- 当前工单：无（待指派）。ARCH-SSOT-001 已闭环（P0–P4 done，CI run 50509520869 四 job 全绿）；原「下一需求主线 = llm-security-optimization 阶段 A P1」已于 2026-12-20 按用户指令清理（决策 58）。
- 需求主线：无活跃需求段（原阶段 A P1 指向已清理；如需启动，按本文 §五 初始化 `## 需求：llm-security-optimization（方案 v0.10.x）` 段；阶段序列 A→F 见优化方案 §9 / 本文 §一）。
- 本节 frontier 为创建时点快照，以 .planning/execution_status.md 为唯一进度真源。

五、红线（违者即停）
- 所有执行经 glue/run.py，禁直连引擎 CLI（chapters/04 §4.3）；命名 10 硬规则（chapters/07 §7.3）；
  单一出处纪律（chapters/00 §0.2）。
- 一律不准落 redteam_forge/，新增编排模块全部落 glue/（0.9.0 用户拍板）；ASR（攻击成功率）为首要择优原则。
- 架构语义变更走 chapters/00 §0.4 变更控制（版本递增 + INDEX.md 版本行 + AGENTS.md 头部同步 +
  dist 重组装）；禁止就地私改。
- 共享文件（AGENTS.md / engines.yaml / intent_to_cli.yaml / framework-mapping.yaml / constraints.txt）
  改动先在execution_status.md 登记占用。
- 交互协议：指令型输入先出优化提示词、经"确认"后执行；疑问句直接执行。
```

## 一、执行状态机（总序）

阶段序列（优化方案 §9.1/§9.2 依赖顺序，禁止乱序；"静态 Gate B/C/E-static 先于自主 AG 门"为关键原则 §0.2）：

```text
A 治理升版与契约 → B 静态底座 → C 静态增强与评测 → D 门控自主支线 → E 融合与实战终验 → F 治理收尾 → P5 全覆盖终验
```

| 阶段 | 范围（优化方案章节） | 出口门 |
|---|---|---|
| A 治理升版与契约 | 前置：工作树基线干净（SSOT v7.3 基线已落地（v7.1 注记 + v7.2 组件覆盖对齐 + v7.3 行数口径注记）、ARCH-SSOT-001 P0–P4 闭环 + CI 四 job 全绿；需求段待用户指派后按 §五 初始化）。原「当前 SSOT v6.7…v6.7→v6.8 P4 升版登记」为 v1.3 时点陈旧表述，该事项已由 ARCH-SSOT-001（v7.0）与决策 57（v7.1）完成，不再重复执行；本阶段起点 = WP-01（契约 schema 全套 + scope.py autonomy 扩展），P4 升版登记按优化方案 §3.7/§13 现势口径执行（glue 枚举 / §7.1 树 / §7.3/§7.2 / V1 边集 / AGENTS 版本行 / 主模板引用 / CI 版本一致）；Python 目录方案 v0.4.0 裁决核验（redteam_forge 否决、glue 唯一落位） | Gate A + 门-P3 |
| B 静态底座 | WP-02（orchestrate.py 静态 + 攻击路径编译 + 融合控制器）∥ WP-03（catalog + 覆盖 v2）∥ WP-04（verifiers + evidence 扩展）∥ WP-15（六步契约 + bounds）→ WP-05（operator）∥ WP-06 P0（MCP 场景扩展 + 靶场 harness）+ WP-17 P0 子集（降噪/退避/回退/证明锁定） | Gate B + Gate C |
| C 静态增强与评测 | WP-07（recon/资产图/路径状态机）∥ WP-10（评测与校准基准）∥ WP-17 P1（OPSEC 完整） | 门-P3（静态 Gate E 前置项达标） |
| D 门控自主支线 | AG-1 → WP-09(L1) → AG-2 → WP-08 ∥ WP-09(L2/L3) ∥ WP-16 → AG-3 → WP-14（启动于 AG-3 后；完成态收口依赖 WP-13（阶段 E），跨阶段顺延——决策 84）；0.10.0 增量随对应 WP 落地：分层目录 T0/T1/T2 与组合提案/执行令牌（WP-02/09）、T1 试运行沙箱轨（WP-08）、微信封与 controller_time 硬闸门（WP-01/09） | Gate D（AG 分层） |
| E 融合与实战终验 | §3.5/§3.6 融合用例 10 例 + A/B 对照 + WP-11（OSAI 模拟 ≥85/100，文档扣分 0，模块 11/11）→ WP-12（人机协同治理）∥ WP-13（框架深度补齐）（§9.2 静态主线尾段：WP-11 之后——决策 83） | Gate E |
| F 治理收尾 | 指标看板归档、季度复核自动化、矩阵全量回填、回归运营 | 门-P3 → P5 |

- 阶段 D 为条件阶段：AG 门未通过时对应工单挂起（矩阵记 N/A + 决策编号），其余继续；静态 Gate B/C/E-static 是全序列必过底线（§0.2 准入阶梯，未过静态门不得启用任何模型决策）。
- 每阶段固定循环（模板 §一）：**P1 启动（正向对齐）→ 逐工单 P2（实施）→ P3 验收（反向对齐）**；P4 任意时刻插入，插入并升版后回 P1 重新对齐受影响工单；P5 只执行一次。
- 红线全程有效（门-P1/P2 核对项）：H0 硬边界（§1.1）、唯一执行入口 glue/run.py（SSOT §4.3）、**一律不准落 redteam_forge——新增编排模块全部落 glue/（0.9.0 用户拍板，§3.7/§13 第 10 项）**、命名 10 硬规则（SSOT §7.3）、单一出处纪律（SSOT §0.2）、不设厂商薄壳（ADR-003）、YAML snake_case 与 schema_version 递增迁移（R9）、不建方案外文件（新文件必须落优化方案 §3.3 模块图 + SSOT §7.1 树）。

## 二、自动化门（替代"人工确认"点 · 最小干预）

模板 P1 第 4 步与 P3 的确认点由以下自动门替代；全部产出持久化至执行状态文件供事后审计与用户否决。

| 门 | 时机 | 自动判据（全部满足即自动放行） | 失败处置 |
|---|---|---|---|
| 门-P1 | P1 产出后 | ①《条目清单》与模板 §三 对应分区行数一致，遗漏 = 0；② grill-with-docs 歧义清零，或每条歧义已记录决策依据（引用优化方案章节号）；③ 每张工单三要素齐全（方案章节号｜生产组件｜完成态判据）+ `done_when`/`max_steps` 声明；④ 红线核对通过（含 glue 落位核对：生产组件一律 glue/ 相关目录） | 有缺口 → 补齐后重跑本门 |
| 门-T | 每工单完成 | ① TDD 绿（关联 T 分区测试先行，红→绿）；② 契约/载荷负例先行（无界 schema 拒收、三负例，涉及 WP-01/15/D13 时）；③ V14 语法单点自检（引擎调用语法仅在 intent_to_cli.yaml 与 engines.yaml cli_template；编排代码仅 argv 子进程调 run.py）；④ 模板 §三 对应行三列回写；⑤ 新文件均能落 §3.3 模块图（+ §7.1 树） | 不绿 → 修复重跑；属方案缺口 → P4 |
| 门-P3 | 阶段收尾 | ① 覆盖率 = 已落实 ÷ N = 100%（"部分/未落"视为未达，自动按 P2 续做补救）；② code-review 双轴评审记录完成（Standards + Spec 轴以优化方案 v0.10.1 章节号为基线）；③ 本阶段测试实跑绿（全量 discover 零回归 + 新增测试独立绿）+ CI 四 job 绿 + generate_index --check + 版本一致；④《人工验证待办清单》已打包（R2 项） | 评审发现方案级偏差 → P4 |
| 门-P5 | 阶段 F 后 | 矩阵 14 分区 190 行遗漏 = 0 **且** Gate A–F + AG 分层全绿（静态 Gate B/C/E-static 必过；AG-1/2/3 已启用档位必过、未启用记 N/A）**且** §10.2 一级作战指标达标（M1 15 项含 0.10.0 采纳提案命中率与增益贡献/L3 档位可启用比例/L3 微信封启用比例/T1 晋升周期；OSAI 模拟 ≥85/100、目标级 ASR 基线与增益、TTFVI/Impact Cost/检测触发率）——三者同时满足 | 列未决项，不得宣布完成（终验宣布保留人工确认停机点） |

**门禁记录模板**（可机械化项由 CI 四 job 承载——chapters/08 §8.3；流程项由 dev-workflow 执行并出记录）：

- 标题：门禁记录：<门>-<阶段>-<时间>
- 判定对象：<工单/阶段/终验>
- 结论：PASS / FAIL
- 判据逐项：| 判据 | 结果 | 证据（命令/文件/行号） |
- 失败项与补救去向：<工单 / P4>
- 记录落点：`.planning/stages/<需求 slug>/<stage>/<门>-<阶段>-<时间>.md`

## 三、自主决策原则（遇歧义自动择优，按序取第一条适用）

0. **ASR 首要**：两种等价实现取进攻实战有效者；控制不碰载荷、不碰证据原始字节、不阻塞热路径（§0.8 冲突裁决）。
1. 优化方案原文有规定 → 照办，决策记录引用章节号。
2. 方案有可直接类比条款 → 类比执行，记录类比依据。
3. 最小工件原则 → 实现必须能落 §3.3 模块图某行；落不进去 = 方案缺口 → P4，不自行发明结构。**落位裁决固定：新增编排模块一律 glue/，禁 redteam_forge（0.9.0 用户拍板；不得以行数、目录美学或通用分层实践改判；挑战该裁决一律走 P4/R1 升级人工）。**
4. 安全默认 fail-closed（§1.1/§4.1 精神：不可验证即拒绝）。
5. 可测性优先 → 两种等价实现取验收可断言者（tests/ 载体先行）。
6. 均不适用 → 记入《待拍板队列》，跳过该工单继续其余工单（不阻塞）。

全部自主决策追加至执行状态文件《决策日志》（dev-workflow R-01 自动放行判据同源）；用户可随时否决，否决项按 P4 流程处置。

## 四、升级人工（三类 · 批量打包 · 不逐项阻塞）

| 类别 | 触发条件 | 自动化处置 |
|---|---|---|
| R1 方案级改判 | P4 重大改判（决策/验收项/schema/架构级——含触碰 glue 落位裁决、AG 门标准、指标口径、Gate 判据） | 自动完成：冻结偏差点（只记录不修码）→ SSOT §0.4 影响面 grep → 按 domain-modeling ADR 格式起草草案 → 入《待拍板队列》；继续不受影响工单；用户确认后按优化方案 §13 升版（0.10.x + SSOT §0.4 联动 + AGENTS.md 版本行 + 模板引用 + 三配套联动 §3.7 协议）并回 P1 |
| R2 方案标注人工的验证 | OSAI 模拟第二操作者报告复现、k/n 复验人工抽检、真实授权靶场实测、judge 校准人工抽检、跨 agent 实测 | 每阶段 P3 末打包《人工验证待办清单》（含操作步骤 + 判定标准），用户批量执行后回填证据至模板 §三 |
| R3 环境依赖 | 本地/远程 Planner 模型端点（AG 门后）、RAG/Embedding/Agent/A2A 本地靶场 fixture、Kali/AD 工具链（system 运行时 E03）、GitHub 推送凭据 | 入《环境依赖清单》，到达时一次性列出请求用户提供；提供前相关工单挂起，其余继续 |

处置接线：R1 走模板 P4 块 + 本表；R2/R3 清单回写 execution_status（dev-workflow 步骤 5/7）。

## 五、跨会话续跑协议

- 状态文件：`.planning/execution_status.md`——全需求共用（主方案 A–F+P5 段落之上**追加式**续写，不改写主方案历史记录），本需求维护独立段落 `## 需求：llm-security-optimization（方案 v0.10.x）`；单写者协议：谁持有工单谁写，`pull --rebase → 改 → push`，冲突重试 ≤2，冲突即停升级（绝不自动裁剪他人记录，fail-closed）。
- 字段：当前阶段｜当前工单｜阶段状态表（A–F 行：状态/P3 结论/证据）｜决策日志｜待拍板队列（P4 草案）｜人工验证待办清单｜环境依赖清单｜双机状态（等待人工｜人工确认至｜占用共享文件，§九）｜会话交接（handoff 摘要）。
- 执行日志：按 dev-workflow `execution_policy.yaml` 写共用执行日志（append-only jsonl），以 `stage=LLM-<A..F>`、`trigger=llm-security-optimization` 过滤；R-01 自主决策与 R-02 并发事件必记。
- 阶段产物：`.planning/stages/LLM-<阶段>-<名称>/`（条目清单、工单集、P3 结论、双轴评审记录、Gate 留档）。
- 续跑指令（新会话任一句）：`继续执行 LLM 安全优化总控` 或 `@.planning/requirements/llm-security-optimization/automated_execution_master_control.md 继续`。
- 续跑动作：读状态文件本需求段 → 校验上次门的完成状态 → 定位当前阶段/工单 → 按本文继续；禁止跳过门。
- 每次会话收尾按模板 P2 第 5 步调用 handoff，摘要写回状态文件。
- 状态/日志写入按 dev-workflow `execution_policy.yaml` 与 §九 9.4 单写者（调度会话单写者，append-only）。

## 六、技能执行纪律（外部技能（matt-pocock-skills 路由）+ 治理技能（dev-workflow 唯一编排 + framework-review 维护期））

统一格式：`Skill(matt-pocock-skills)` → 按 SKILL.md 路由表定位唯一技能 → 读 `references/<技能名>.md` 原文 → 严格执行。三铁律：① 原文优先，禁止凭记忆执行；② 一次只加载一份；③ 附件按 `<技能名>__<原路径>` 换算后读取。技能与工步对应：grill-with-docs→P1-2；to-spec/to-tickets→P1-3（两次独立加载）；implement-spec 或 implement→P2-1；tdd（含附件）→P2-2；code-review→P3-3；domain-modeling（含 ADR-FORMAT）→P4-2；diagnosing-bugs→P2 故障按需；codebase-design→P5-5；retro→P5-6；handoff→P2-5。**流程编排（P1–P5 调度、自主决策自动化、多 Agent 并发）按 `.planning/skills/dev-workflow` 执行**：R-01 把人工确认收敛为 §二 自动门；R-02 用于阶段内无共享文件依赖的工单并行（优化方案 §9.2 依赖序不变，并发单位 = 工单，一工单一分支）。治理技能口径：dev-workflow = 唯一流程编排入口；framework-review = 维护期/季度复核。

## 七、提交与推送（按用户级长期约定）

- 工单粒度 commit（小步提交，信息含优化方案章节号）→ 推工单分支 `auto/LLM-<阶段>-<工单号>`（如 `auto/LLM-B-WP02-01`）→ PR → CI 全绿自动并入 main（rebase merge 保留 TDD 红→绿轨迹，线性历史）；《execution_status.md》随工单回写推送。
- 推送三方式轮询：`ssh` → `gh` → `git`（HTTPS），某方式失败后从剩余未试方式中选下一个，同一推送任务内每种至多一次；三种全败 → 登记失败原因，转 GitHub Desktop 人工兜底（自动化不驱动 GUI）；禁止自研变通方法。下一推送任务重新开始轮询。
- 共享文件串行化：`glue/scope.py`、`glue/evidence.py`、`rules/framework-mapping.yaml`、`config/engines.yaml`、`AGENTS.md`、`.planning/execution_status.md`——锁中工单排队不并行（锁 = 执行状态"占用共享文件"字段）。

## 八、最终交付定义

1. 模板 §三《方案-实施覆盖矩阵》14 分区全量回填：H 5 / AG 7 / Gate 6 / WP 17 / X 22 / O 12 / R 10 / S 15 / UC 10 / FV 21 / M 35 / T 16 / C 6 / P 8 = **190 行**，每行含实施工件路径｜验证证据｜状态。
2. Gate A–F + AG 分层全绿记录 + §10.2 一级作战指标达标报告（OSAI 受控靶场 ≥85/100、目标级 ASR 基线与预注册增益、TTFVI/Time-to-Proof、Impact Cost、检测触发率对照）。
3. P5 产出《实施复盘》（retro）+ 全量审计记录（全量测试零回归 + CI 四 job 全绿 + 版本号一致 + 兼容性迁移测试 + codebase-design 深化扫描）。
4. "LLM 安全优化实施对齐成立"的唯一宣布判据（模板 P5 第 7 步）：矩阵遗漏 = 0 **且** Gate A–F + AG 分层全绿 **且**一级作战指标达标——三者同时满足；任一不满足即列未决项，不得宣布完成（宣布本身保留人工确认）。

## 九、双机与 CI/CD（通用协议全文并入 · 原主总控 v1.1 §九 承接，ARCH-SSOT-001 P3）

> 定位：编排层协议，不改动事实源；与优化方案/SSOT 冲突时以方案为准（§0.2）。设计口径（用户确认 2026-12-18）：个人纯开发项目，人工干预最小化——人只保留五类确认点与停机点处置，其余全自动；CI/CD 对齐个人项目实践原则。

### 9.1 角色划分

| 角色 | 载体 | 职责 |
|---|---|---|
| 规划机（本机） | 人在环 | ① 方案规划与 P1 启动确认；② R1 方案级改判拍板；③ R2 人工验证批量执行回填；④ R3 环境凭据提供；⑤ P5 终验宣布确认 |
| 执行机（另一台电脑） | 无人值守 | 定时触发续跑 → 状态机 + 自动门（§二）→ P2 实施 + TDD → 工单分支 push → PR → CI 全绿自动并入 main → 状态回写（9.3） |

### 9.2 停机点、确认通道与执行机触发

- 停机点 = 三类升级人工（R1/R2/R3，§四）+ P5 终验宣布：到达即把待办打包写入《execution_status.md》并 push，对应工单/阶段挂起，其余继续。
- 确认通道（人在任意设备可经 GitHub 网页/App 完成）：① 《execution_status.md》`等待人工` 置否、`人工确认至` 填阶段/工单号；② commit 信息 `确认: <类型>-<编号>`；③ push main。
- 执行机触发：定时任务（Windows 任务计划程序或 WorkBuddy 定时自动化，建议 30–60 分钟）→ `git pull` → 仅当 `等待人工 = 否` 且存在未完成工单时启动新会话执行"继续执行 LLM 安全优化总控"，否则退出不动作。
- 执行机安全基线：最小权限凭据（单 repo push PAT，见本文 §九 9.7 附录）；单会话工单数上限（建议 ≤3）；关闭自动睡眠；Kali/AD 工具链要求执行机位于授权测试环境网络内（R3 环境承接）。

### 9.3 分支与合并策略

- 一工单一分支：`auto/LLM-<阶段>-<工单号>`（如 `auto/LLM-B-WP02-01`），自最新 main 拉出；PR 标题含工单号与优化方案章节号。
- 合并方式 = **rebase merge（linear history）**：保留工单内 TDD 红→绿等小步提交全轨迹（线性追加、零 merge 气泡；required_linear_history 强制，决策 80 自原「merge commit（非 squash）」口径迁移）；落地提交 SHA 相对分支被重写，追溯锚点 = PR 编号 + 落地提交消息（含工单号）。
- PR 必检 + 自动合并：`gh pr create` + `gh pr merge --auto --rebase`，CI 全绿由 GitHub 自动并入，执行机不等待。分支保护五条：① `main` 禁 force-push；② 禁删除；③ merge 前必须 CI 四 job 全绿且分支基于最新 main（strict up-to-date）；④ required_linear_history（线性历史，merge commit 合并被禁）；⑤ require conversation resolution（合并前评审会话全部解决；零人工审查口径下为无害 no-op）——全部对管理员强制生效（enforce_admins=true，决策 80）。
- 零人工 PR 审查：不设 CODEOWNERS/人工 approve；人工验收收敛于阶段级（门-P3 打包 + P5 终验），不逐工单介入。阶段 P3 通过后不再批量推送 main（工单级已实时并入）。

### 9.4 并行规则（并行单位 = 阶段内工单；阶段序列串行不变）

1. 一工单一分支互不共享工作区（多任务时用 git worktree 按分支分目录）。
2. 共享文件串行化（本需求清单见 §七）：锁中工单排队不并行（锁 = 《execution_status.md》"占用共享文件"字段）。
3. 《execution_status.md》单写者协议：谁持有工单谁写；写入走 `pull --rebase → 改 → push`（冲突重试 ≤2）；追加式记录冲突极少，冲突即停升级，绝不自动裁剪他人记录（fail-closed，§三.4）。
4. 冲突升级：共享文件代码冲突执行机不得自行裁决 → 冻结该工单入《待拍板队列》（R1 路径），继续其余。

### 9.5 CI/CD 实践原则（个人项目最小干预口径）

| 原则 | 落地 |
|---|---|
| 快速失败 | 四类 job（SSOT chapters/08 §8.3 唯一出处）：静态校验 → 架构文档一致性（arch-docs-consistency，needs static-checks）→ 冒烟测试 → 证据演练；静态最廉价先跑 |
| 并发去重 | ci.yml 顶层 `concurrency: group=<分支>` + `cancel-in-progress: true`，同分支连推取消旧跑 |
| 依赖缓存 | setup-python + pip 缓存；CI 按 constraints.txt（pyrit==1.2.1）重建 .venvs/pyrit，与本地同一唯一基线（ADR-004） |
| 零密钥 | CI 全部走 mock target，仓库与 CI 不存任何密钥 |
| 依赖更新 | 不采纳 Dependabot 自动升级（与 ADR-004 精确锁冲突）；升级只走 ADR-004 流程（改锁 → venv 重建 → 场景族冒烟 → 回归 → 同步 AGENTS.md → 提交） |
| 运行器边界 | 既有 job 全 mock 化跑托管 runner；真实授权靶场/Kali/AD system 态实跑不上 CI——按 R3 以授权测试环境内自托管 runner 或执行机本地实跑承接 |
| 触发与预算 | `on: push`（main + auto/*）+ `pull_request`；concurrency 去重 + 缓存控制预算 |
| 新增测试 | 随 `python -m unittest discover -s tests -v` 自动纳入既有 job，不改 job 结构 |

### 9.6 数据完整性分层（择优已定）

| 层 | 机制 | 载体 |
|---|---|---|
| 1 git 历史层 | 提交哈希链 + 追加式历史 + 禁 force-push/禁删除 | 分支保护 ①②（9.3） |
| 2 CI 闸门层 | PR 必检 + up-to-date + auto-merge，不绿不并入 | 分支保护 ③ + SSOT chapters/08 §8.3 |
| 3 证据层 | 证据包 SHA-256 哈希链 + run-id 目录隔离（并行运行互不覆盖）；本需求 campaign 事件链哈希锚定子 run 证据包 | glue/evidence.py（ADR-001 v3）+ 优化方案 §5 证据契约 |
| 4 阶段门层 | 门-P3 覆盖率 100% + 双轴评审，不达标不推进 | §二 |
| 5 终验兜底层 | P5：矩阵遗漏=0 且 Gate 全绿才宣布完成 | §八 |


### 9.7 附录「执行机环境预置清单」（原独立配套全文并入 · v1.3）

> 定位：原 `.planning/executor_environment_setup_checklist.md` 全文并入本文，原文件已删除；适用机型 = 授权测试网络内的执行机，规划机（本机）无需执行。双机协议以本文 §九 为准。

> 定位：编排层配套文档，不属方案事实源（§0.2）。适用机型 = 授权测试网络内的第二台电脑（执行机）；规划机（本机）无需执行本清单。双机协议内容以需求级总控 v1.8 §九（`.planning/requirements/llm-security-optimization/automated_execution_master_control.md`，ARCH-SSOT-001 P3 起顶层总控已归档）为准。
> **前置确认（§九 9.2 安全基线）**：执行机必须位于**授权测试环境网络内**。阶段 B 的 mock 场景无真实攻击流量，但阶段 D/E 的 Kali/AD system 态实跑受物理边界约束（方案 §10 风险登记簿）。

#### 一、系统基线

1. Windows 10/11 或 Linux；**关闭自动睡眠/休眠**（电源设置：接通电源时永不睡眠）；磁盘余量 ≥10 GB。
2. Python 3.11+（阶段 B 建仓内 `.venvs/pyrit` 所需，ADR-004）。
3. Git ≥2.40；时钟自动同步开启（commit 与证据链时间戳一致性）。

#### 二、仓库与凭据

1. `git clone https://github.com/hmbphxkw76-byte/redteam-forge.git`（跟踪 main）。
2. git 身份配置为执行机专用（如 `forge-executor@<机器名>`），双机提交轨迹在历史中可区分。
3. **最小权限 PAT**（GitHub → Settings → Developer settings → Fine-grained tokens）：
   - Repository access：仅 `redteam-forge`；
   - Permissions：Contents = Read and write（push/PR 最小集）+ Metadata = Read（默认强制）；不勾选 Administration/Workflows 等其余权限；
   - 有效期 ≤90 天，到期前规划机提醒轮换；
   - 存入系统凭据管理器（`git config credential.helper manager`），禁止明文落盘。

#### 三、执行器载体（二选一）

- 选项 A（推荐）：安装 WorkBuddy 并登录，以**定时自动化**触发续跑会话（见四）。
- 选项 B：任意可无人值守运行的 agent CLI，需能读取 `.planning/requirements/llm-security-optimization/automated_execution_master_control.md`（需求级总控 v1.8，§九 已自包含）协议并按提示词续跑。

#### 四、自动触发（§九 9.2）

1. 轮询逻辑（建议每 30–60 分钟）：
   - `git pull --ff-only origin main`（冲突即退出留痕，不自动 rebase——冲突属 9.4 升级情形）；
   - 读 `.planning/execution_status.md`：仅当 `等待人工 = 否` 且存在未完成工单时，启动新会话执行提示词 **"继续执行 LLM 安全优化总控"**；否则退出不动作。
2. Windows 任务计划程序示例配置（WorkBuddy 自动化等价）：
   - 触发器：每 30 分钟；条件：仅接通电源时运行，"唤醒计算机运行此任务"= 关；
   - 操作：启动执行器会话，工作目录 = repo 根。
3. 单会话约束：工单数上限 ≤3；会话收尾按总控 §五写回 handoff。

#### 五、R3 环境依赖（到达对应阶段时一次性提供）

| 阶段 | 依赖 | 动作 |
|---|---|---|
| B | 联网 pip（`pyrit==1.2.1` 仅装仓内 `.venvs/pyrit`） | 首次续跑会话自动执行；失败按 R3 挂起登记 |
| B/F | GitHub Actions 可用（ci.yml） | 公共仓库默认可用；私有仓库确认 Actions 已开启 |
| D/E | Kali 工具链（netexec/impacket/nmap，system 态） | 执行机须在授权测试网络内；工具版本快照进 env_locks（§5.5） |
| 全程 | 推送凭据 | 见二-3（最小权限 PAT） |

#### 六、预置成功验证

1. 手动触发一次轮询：状态文件 `等待人工 = 否`、阶段 B pending → 会话应启动并读取总控/状态文件；
2. `git log --oneline -3` 确认拉取正常；执行机首笔 commit 使用专用身份；
3. 规划机侧在 GitHub 网页确认分支保护仍生效（Settings → Branches：禁 force-push/禁删除）。

#### 七、边界与禁区

- 执行机不做：方案级改判（R1 → 待拍板队列）、人工验证清单执行（R2 → 规划机）、凭据共享给第三方工具。
- 分支保护 ③（CI 必检 + up-to-date）为既有配置不变（主方案期已启用，需求总控 9.3 口径；规划机经 gh api 维护）。
- 工件流程：ticket10 起新工单走 `auto/<阶段>-<工单号>` 分支 + PR + CI 必检自动合并（9.3）；编排层 `.planning/` bookkeeping 走 main 直推 + 9.4 单写者协议（pull --rebase → 改 → push）。
- 推送三方式轮询（ssh/gh/git，每种至多一次）照用户级硬约定执行；全败登记转 GitHub Desktop 人工兜底。

## 十、联动更新协议（优化方案 §3.7 摘引 · 本文件义务）

优化方案按 §13 升版（0.10.x）时，同一 P4 事务内：① 本模板矩阵/头部引用同步；② 本文状态机阶段工单映射、门判据、红线表同步；③ Python 目录方案裁决口径同步；④ 涉执行层架构先升 SSOT（§0.4）+ AGENTS.md 版本行 + 主模板引用 + CI 版本一致检查。版本引用三处一致：优化方案头部版本 ↔ 模板/总控头部"配套方案"引用 ↔ 执行状态本需求段头部声明。

## 记录

- 2026-12-19 v1.2（ARCH-SSOT-001 P3）：自包含化——顶层总控 v1.1 §四/§五/§九 并入本文，模板引用 v1.0→v1.1，SSOT 引用迁 docs/architecture/INDEX.md v7.0。
- 2026-12-20 v1.3（.planning 四层结构收编）：结构收编配套升版（无架构语义变更、不升 SSOT plan）；§〇 吸收新会话启动提示词 v1.2 提示词正文（frontier 快照更新至 ARCH-SSOT-001 闭环 → llm-security-optimization 阶段 A P1）；§九 9.7 吸收执行机环境预置清单全文；全部路径机械迁移 `01-specs-orchestration`→`requirements`、`03-stages`→`stages`、执行日志→根级 `execution_log.jsonl`；头部 SSOT v7.0 引用保留。
- 2026-12-20 v1.4（SSOT v7.1 实施状态对齐，用户「对齐最佳实践/择优执行」授权 · 决策 57）：§一 阶段 A 前置基线由陈旧 v6.7→v6.8 更正为 v7.1 注记基线 + ARCH-SSOT-001 已闭环；头部/§〇/地位声明 SSOT 引用同步 v7.1（CI 版本一致步骤依赖）；frontier 快照不变。本升版不改状态机结构、门判据与红线，仅做时点基线对齐。
- 2026-12-20 v1.5（阶段 A P1 需求段清理 · 决策 58）：头部 frontier 快照 / §〇 主线锚点 / §一 阶段 A 前置移除 llm-security-optimization 阶段 A P1 指针（需求段从未初始化，按用户「同清，把阶段 A P1 的 .planning 需求段清理掉」指令清理）；SSOT v7.1 引用与状态机结构、门判据、红线零改动。
- 2026-12-20 v1.6 追加：SSOT 升版 v7.2（§12.4 A2A 联动标注 + §12.6 组件总览），需求级引用同步（头部/§〇/§一 的 v7.1 活引用 → v7.2）；需求方案版本与状态机结构、门判据、红线零改动。
- 2026-12-20 v1.7 追加（治理技能去重与接线 · 决策 60）：删 5 留 2（5 个重复薄壳技能删除，dev-workflow + framework-review 保留）；§二 新增门禁记录模板 + CI 四 job 分工说明；§四/§五/§六 接线 R1/R2/R3、单写者与治理技能口径；模板引用 v1.1→v1.2；SSOT v7.2 引用保留。
- 2026-12-20 v1.8 追加（SSOT 升版 v7.3 + R1-04 矩阵行数口径 · 决策 62）：用户拍板「采纳升版」——方案 v0.10.0→v0.10.1、模板 v1.2→v1.3、总控 v1.7→v1.8、linkage-map + SSOT v7.3 行数口径注记；活引用同步（v7.3 / v0.10.1 / v1.3）；覆盖矩阵 191→190 行（M 36→M 35）；结构/门判据/红线零改动。
- 2026-12-20 v1.9 追加（SSOT 升版 v7.4 引用同步 · R1-05 拍板执行 · 决策 79）：用户拍板「执行此A 模板层修执行序对齐」——SSOT v7.4（chapters/04 §4.2.9 增补区【v7.4 实施状态注记】：8 条 attack_paths 模板 execution_order = 逻辑链序，链尾确认节点 risk_tier medium→high 7 节点，8/8 默认导航确定性可达 COMPLETED）；本文活引用同步 v7.4；状态机结构、门判据、红线零改动。
- 2026-12-21 v1.10 追加（合并策略迁移 rebase merge + 分支保护两项启用 · 决策 80）：用户拍板「走 B，修订条款后把这两项启用」+ 合并方式改 rebase 拍板——required_linear_history + required_conversation_resolution 启用（enforce_admins=true 下对 owner 同样强制）；§9.3 合并方式 merge commit → rebase merge（小步轨迹线性保留，SHA 重写注记 + 追溯锚点改 PR 编号）；§〇/§七/§9.3 联动（--auto --rebase；保护三条扩五条；bookkeeping main 直推口径改 PR 通道）；SSOT 零改动（chapters 无合并策略文字，§0.4 未触发）；状态机结构、门判据、红线零改动。
