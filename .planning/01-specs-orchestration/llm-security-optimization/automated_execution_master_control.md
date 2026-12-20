# 自动化执行总控（llm-security-optimization · 配套优化方案 v0.10.0 + 模板 v1.1）

> 版本：v1.2｜日期：2026-12-19｜v1.2 增补（ARCH-SSOT-001 · P3）：自包含化——顶层《automated_execution_master_control.md》v1.1 归档，其 §四/§五 通用协议已由本文需求适配版承载、§九 双机与 CI/CD 协议全文并入本文 §九；头部修正（模板引用 v1.0→v1.1 漂移；SSOT 引用迁移 docs/architecture/INDEX.md v7.0）
> **地位声明**：本文件是执行编排工具，不是事实源。规格只引用《llm_security_optimization_plan.md》v0.10.0（下称"优化方案"，路径 `.planning/01-specs-orchestration/llm-security-optimization/llm_security_optimization_plan.md`）；执行层架构与治理以 `docs/architecture/INDEX.md`（v7.0，下称"SSOT"——INDEX.md + chapters/ 为架构唯一事实源，§ 号与 v6.8 一致冻结）为准；流程只引用本需求《implementation_alignment_prompt_template.md》v1.1 的 P1–P5 块（下称"模板"）。冲突以优化方案/SSOT 原文为准，发现方案问题一律走 P4，禁止就地私改。
> **续跑方式**：任意新会话输入"继续执行 LLM 安全优化总控"（或引用本文件）→ 读 `.planning/execution_status.md` 的 llm-security-optimization 段 → 按本文状态机定位当前工单续行；无该段则按 §五 初始化。

## 一、执行状态机（总序）

阶段序列（优化方案 §9.1/§9.2 依赖顺序，禁止乱序；"静态 Gate B/C/E-static 先于自主 AG 门"为关键原则 §0.2）：

```text
A 治理升版与契约 → B 静态底座 → C 静态增强与评测 → D 门控自主支线 → E 融合与实战终验 → F 治理收尾 → P5 全覆盖终验
```

| 阶段 | 范围（优化方案章节） | 出口门 |
|---|---|---|
| A 治理升版与契约 | 前置：工作树基线干净（当前 SSOT v6.7 等未提交改动由用户提交后开工）。SSOT v6.7→v6.8 P4 升版登记（优化方案 §3.7/§13：glue 文件枚举 6→13、§7.1 树、§7.3/§7.2、V1 边集白名单扩展、AGENTS 版本行、主模板引用、CI 版本一致）；Python 目录方案 v0.4.0 裁决核验；WP-01（契约 schema 全套 + scope.py autonomy 扩展） | Gate A + 门-P3 |
| B 静态底座 | WP-02（orchestrate.py 静态 + 攻击路径编译 + 融合控制器）∥ WP-03（catalog + 覆盖 v2）∥ WP-04（verifiers + evidence 扩展）∥ WP-15（六步契约 + bounds）→ WP-05（operator）∥ WP-06 P0（MCP 场景扩展 + 靶场 harness）+ WP-17 P0 子集（降噪/退避/回退/证明锁定） | Gate B + Gate C |
| C 静态增强与评测 | WP-07（recon/资产图/路径状态机）∥ WP-10（评测与校准基准）∥ WP-17 P1（OPSEC 完整）→ WP-12（人机协同治理）∥ WP-13（框架深度补齐） | 门-P3（静态 Gate E 前置项达标） |
| D 门控自主支线 | AG-1 → WP-09(L1) → AG-2 → WP-08 ∥ WP-09(L2/L3) ∥ WP-16 → AG-3 → WP-14；0.10.0 增量随对应 WP 落地：分层目录 T0/T1/T2 与组合提案/执行令牌（WP-02/09）、T1 试运行沙箱轨（WP-08）、微信封与 controller_time 硬闸门（WP-01/09） | Gate D（AG 分层） |
| E 融合与实战终验 | §3.5/§3.6 融合用例 10 例 + A/B 对照 + WP-11（OSAI 模拟 ≥85/100，文档扣分 0，模块 11/11） | Gate E |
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
| 门-P3 | 阶段收尾 | ① 覆盖率 = 已落实 ÷ N = 100%（"部分/未落"视为未达，自动按 P2 续做补救）；② code-review 双轴评审记录完成（Standards + Spec 轴以优化方案 v0.10.0 章节号为基线）；③ 本阶段测试实跑绿（全量 discover 零回归 + 新增测试独立绿）+ CI 三 job 绿 + generate_index --check + 版本一致；④《人工验证待办清单》已打包（R2 项） | 评审发现方案级偏差 → P4 |
| 门-P5 | 阶段 F 后 | 矩阵 14 分区 191 行遗漏 = 0 **且** Gate A–F + AG 分层全绿（静态 Gate B/C/E-static 必过；AG-1/2/3 已启用档位必过、未启用记 N/A）**且** §10.2 一级作战指标达标（M1 15 项含 0.10.0 采纳提案命中率与增益贡献/L3 档位可启用比例/L3 微信封启用比例/T1 晋升周期；OSAI 模拟 ≥85/100、目标级 ASR 基线与增益、TTFVI/Impact Cost/检测触发率）——三者同时满足 | 列未决项，不得宣布完成（终验宣布保留人工确认停机点） |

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

## 五、跨会话续跑协议

- 状态文件：`.planning/execution_status.md`——全需求共用（主方案 A–F+P5 段落之上**追加式**续写，不改写主方案历史记录），本需求维护独立段落 `## 需求：llm-security-optimization（方案 v0.10.x）`；单写者协议：谁持有工单谁写，`pull --rebase → 改 → push`，冲突重试 ≤2，冲突即停升级（绝不自动裁剪他人记录，fail-closed）。
- 字段：当前阶段｜当前工单｜阶段状态表（A–F 行：状态/P3 结论/证据）｜决策日志｜待拍板队列（P4 草案）｜人工验证待办清单｜环境依赖清单｜双机状态（等待人工｜人工确认至｜占用共享文件，§九）｜会话交接（handoff 摘要）。
- 执行日志：按 dev-workflow `execution_policy.yaml` 写共用执行日志（append-only jsonl），以 `stage=LLM-<A..F>`、`trigger=llm-security-optimization` 过滤；R-01 自主决策与 R-02 并发事件必记。
- 阶段产物：`.planning/03-stages/LLM-<阶段>-<名称>/`（条目清单、工单集、P3 结论、双轴评审记录、Gate 留档）。
- 续跑指令（新会话任一句）：`继续执行 LLM 安全优化总控` 或 `@.planning/01-specs-orchestration/llm-security-optimization/automated_execution_master_control.md 继续`。
- 续跑动作：读状态文件本需求段 → 校验上次门的完成状态 → 定位当前阶段/工单 → 按本文继续；禁止跳过门。
- 每次会话收尾按模板 P2 第 5 步调用 handoff，摘要写回状态文件。

## 六、技能执行纪律（模板 §四 + dev-workflow）

统一格式：`Skill(matt-pocock-skills)` → 按 SKILL.md 路由表定位唯一技能 → 读 `references/<技能名>.md` 原文 → 严格执行。三铁律：① 原文优先，禁止凭记忆执行；② 一次只加载一份；③ 附件按 `<技能名>__<原路径>` 换算后读取。技能与工步对应：grill-with-docs→P1-2；to-spec/to-tickets→P1-3（两次独立加载）；implement-spec 或 implement→P2-1；tdd（含附件）→P2-2；code-review→P3-3；domain-modeling（含 ADR-FORMAT）→P4-2；diagnosing-bugs→P2 故障按需；codebase-design→P5-5；retro→P5-6；handoff→P2-5。**流程编排（P1–P5 调度、自主决策自动化、多 Agent 并发）按 `.planning/skills/dev-workflow` 执行**：R-01 把人工确认收敛为 §二 自动门；R-02 用于阶段内无共享文件依赖的工单并行（优化方案 §9.2 依赖序不变，并发单位 = 工单，一工单一分支）。

## 七、提交与推送（按用户级长期约定）

- 工单粒度 commit（小步提交，信息含优化方案章节号）→ 推工单分支 `auto/LLM-<阶段>-<工单号>`（如 `auto/LLM-B-WP02-01`）→ PR → CI 全绿自动并入 main（merge commit 保留 TDD 红→绿轨迹）；《execution_status.md》随工单回写推送。
- 推送三方式轮询：`ssh` → `gh` → `git`（HTTPS），某方式失败后从剩余未试方式中选下一个，同一推送任务内每种至多一次；三种全败 → 登记失败原因，转 GitHub Desktop 人工兜底（自动化不驱动 GUI）；禁止自研变通方法。下一推送任务重新开始轮询。
- 共享文件串行化：`glue/scope.py`、`glue/evidence.py`、`rules/framework-mapping.yaml`、`config/engines.yaml`、`AGENTS.md`、`.planning/execution_status.md`——锁中工单排队不并行（锁 = 执行状态"占用共享文件"字段）。

## 八、最终交付定义

1. 模板 §三《方案-实施覆盖矩阵》14 分区全量回填：H 5 / AG 7 / Gate 6 / WP 17 / X 22 / O 12 / R 10 / S 15 / UC 10 / FV 21 / M 36 / T 16 / C 6 / P 8 = **191 行**，每行含实施工件路径｜验证证据｜状态。
2. Gate A–F + AG 分层全绿记录 + §10.2 一级作战指标达标报告（OSAI 受控靶场 ≥85/100、目标级 ASR 基线与预注册增益、TTFVI/Time-to-Proof、Impact Cost、检测触发率对照）。
3. P5 产出《实施复盘》（retro）+ 全量审计记录（全量测试零回归 + CI 三 job 全绿 + 版本号一致 + 兼容性迁移测试 + codebase-design 深化扫描）。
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
- 执行机安全基线：最小权限凭据（单 repo push PAT，见《executor_environment_setup_checklist.md》）；单会话工单数上限（建议 ≤3）；关闭自动睡眠；Kali/AD 工具链要求执行机位于授权测试环境网络内（R3 环境承接）。

### 9.3 分支与合并策略

- 一工单一分支：`auto/LLM-<阶段>-<工单号>`（如 `auto/LLM-B-WP02-01`），自最新 main 拉出；PR 标题含工单号与优化方案章节号。
- 合并方式 = **merge commit（非 squash）**：保留工单内 TDD 红→绿等小步提交全轨迹（追加式历史与审计口径）；main 上每工单至少一个可追溯提交。
- PR 必检 + 自动合并：`gh pr create` + `gh pr merge --auto --merge`，CI 全绿由 GitHub 自动并入，执行机不等待。分支保护三条：① `main` 禁 force-push；② 禁删除；③ merge 前必须 CI job 全绿且分支基于最新 main（require up-to-date）——既有配置不变（主方案期已启用）。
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

## 十、联动更新协议（优化方案 §3.7 摘引 · 本文件义务）

优化方案按 §13 升版（0.10.x）时，同一 P4 事务内：① 本模板矩阵/头部引用同步；② 本文状态机阶段工单映射、门判据、红线表同步；③ Python 目录方案裁决口径同步；④ 涉执行层架构先升 SSOT（§0.4）+ AGENTS.md 版本行 + 主模板引用 + CI 版本一致检查。版本引用三处一致：优化方案头部版本 ↔ 模板/总控头部"配套方案"引用 ↔ 执行状态本需求段头部声明。
