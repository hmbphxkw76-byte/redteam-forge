# 自动化执行总控（ad-tooling-asr-optimization · 配套设计 v1.1）

> 版本：v1.1｜日期：2026-12-30｜初始化（需求方案设计落盘 · 用户 19:15 `确认` 立项并限定本轮只到方案设计，实施 2026-12-31 起）：以需求先例 roe-implementation 总控 v1.0 为格式基准实例化（格式对齐、语义不复述）；状态机 = 设计 §六 工作包 WP0→WP1→WP4→WP5→WP2→WP3（阶段串行、依赖如图）；SSOT 版本引用 **v8.3**（CI 版本一致步骤依赖：若本需求置位 `active_requirement_slug`，本文件须含现势 SSOT 版本串，漂移即 fail-closed）。
> **地位声明**：本文件是执行编排工具（需求级流程文件 · bookkeeping 层），不是事实源。规格只引用本需求设计方案 `ad_tooling_asr_optimization_design.md`（v1.1）与 `docs/architecture/INDEX.md`（SSOT v8.3）。冲突以设计/SSOT 原文为准；发现规格问题走 P4 变更控制，禁止就地私改。
> **立项状态（重要）**：需求方案设计已落盘；`active_requirement_slug` **暂不置位**——现活跃需求 `roe-implementation` 仍在飞，切换会中断并发会话与 CI 版本一致校验对象。实施启动（2026-12-31）时按 `requirement-bootstrap` 3.2 置位并同 PR 完成（红线段）；本阶段不触碰 `execution_status.md` / `execution_log.jsonl` 共享文件，保证数据完整。
> **已拍板项（不得重复询问）**：① 口径 = ROE T1 允许对象内扫描/认证尝试/横向移动/凭据导出/实验性执行全放行、T1 外 fail-closed（用户 2026-12-30 19:06）；② 本需求立项且本轮只到方案设计（用户 19:15 `确认`）；③ 方案目标与 WP 划分（设计方案 §五/§六）；④ WP5 预算配额 1/4 默认值 = **参数化配置项**（用户 19:20）；⑤ WP2 = **批准扩充 `ad_system_real.lock` 工具集纳入 mitm6**（判定依据 = 能有效提升攻击成功率；须同步精确集合断言与 GPL-2.0 许可证登记，用户 19:20）。
> **待拍板项**：无（2026-12-30 19:20 两项全部拍板，见上 ④⑤）。
> **续跑方式**：任意新会话引用本文件 → 读 `.planning/execution_status.md`（实施期经头部 `active_requirement_slug` 定位；设计阶段经本目录路径）→ 按本文状态机定位当前工单续行；按 §五 单写者协议落账。

## 〇、续跑入口（新会话提示词正文 · 先例 §〇 同型）

> 定位：本节为便利入口，不承载规格；规格仍只引用设计方案章节号与 SSOT 章节号。任意新会话可整块拷贝以下代码块作为首条消息。

```text
【redteam-forge · ad-tooling-asr-optimization 续跑总控】
角色：redteam-forge 项目执行会话（按 .planning/execution_status.md 现势定位）。
工作目录：D:\文档\GitHub\redteam-forge

一、唯一权威（只引用路径与章节号，禁止凭记忆复述规格）
- 需求设计：.planning/requirements/ad-tooling-asr-optimization/ad_tooling_asr_optimization_design.md（v1.1）
- 架构 SSOT：docs/architecture/INDEX.md（v8.3；变更控制 = chapters/00 §0.4）
- 进度真源：.planning/execution_status.md（决策日志 / 待拍板 / 环境依赖）
- 编排：本文件 + item_list_and_tickets.md（工单队列）+ implementation_alignment_prompt_template.md（P1–P5 块与矩阵）
- 上下文：AGENTS.md（plan:v8.3）+ 技能组合契约 .planning/governance/skill-combination-contract.md
- 流程技能：.planning/skills/dev-workflow/SKILL.md（唯一流程编排入口）+ skill-onboarding + requirement-bootstrap + arch-ssot-governance（触 docs/** 时）

二、环境（已就绪，禁止重复安装）
- repo 内 .venvs/pyrit = pyrit==1.2.1（ADR-004 唯一安装位，禁系统安装）；全量一律 scripts/run_full_suite.py 单发禁并行
- 直跑 discover 须 env 摘除 CODEBUDDY_SAFE_DELETE_BULK_STATE_DIR 与 CODEBUDDY_TOOL_CALL_ID
- Kali 执行机 192.168.18.129（凭据会话级、不入库、不写入任何文件）
- gh 账号 hmbphxkw76-byte；推送三方式轮询（ssh→gh→git，每种至多一次）

三、执行协议
1. 先读 .planning/execution_status.md 全文 → 按本文状态机定位当前工单 → 直接续行。
2. 工单实施：分支 auto/<日期>-<工单号> 自最新 main 拉出 → TDD 红→绿两笔提交 → PR → CI 四 job 绿 → rebase 并入（线性历史）。
3. 主树脏（未跟踪残留）→ git worktree add 隔离树内操作，用完 remove。
4. 全量测试单发禁并行（共享 evidence/runs+exchange 目录互踩）。
```

## 一、执行状态机（总序）

阶段序列（设计方案 §五/§六；阶段串行，无共享文件重叠工单可按 R-02 并行）：

```text
设计阶段（done · 2026-12-30）→ WP0 通用性声明 → WP1 场景旗标/枚举场景 → WP4 漂移回填与锚点 → WP5 ROE 预算配额（先拍板）→ WP2 mitm6 → WP3 kerbrute → 效果门（事件触发实弹回填）
```

| 阶段 | 工单（item_list_and_tickets.md 同 ID） | 出口门 |
|---|---|---|
| 设计阶段 | 需求方案设计三配套 + 工单队列 + 本记录（2026-12-30 done） | 门-P1（设计/工单拆解齐备） |
| WP0 通用性声明 | ADS-00 SKILL 通用性硬口径 + 断言同步 | 门-T（WP0） |
| WP1 场景旗标/枚举场景 | ADS-01a 旗标/场景 TDD 红 → ADS-01b 配置落盘与测试绿 | 门-T（WP1） |
| WP4 漂移回填与锚点 | ADS-02 lock 地址回填 + 身份锚点证据 | 门-T（WP4） |
| WP5 ROE 预算配额 | ADS-03 条款（先拍板 · L1）+ `roe_check.py`/测试同步 | 门-T（WP5） |
| WP2 mitm6 | ADS-04 安装/许可登记/lock 扩充（已拍板纳入 · 精确集合断言同步） | 门-T（WP2） |
| WP3 kerbrute | ADS-05 二进制取证登记 | 门-T（WP3） |
| 效果门 | 事件触发真实 run 回填 ASR/预算/覆盖/速度（§7.4） | 门-P3 需求收口 |

- **当前工单**：设计阶段完成；frontier = WP0（ADS-00），实施自 2026-12-31 起（用户 19:15 限定）。
- 每阶段循环：逐工单 TDD 红→绿 → 门-T → 收口 PR → 门-P3 判定 → execution_status.md / execution_log.jsonl 回写。
- 本节 frontier 为初始化时点快照，以 `.planning/execution_status.md` 为唯一进度真源。

## 二、自动化门（先例 §二 同型）

| 门 | 时机 | 自动判据（全部满足即自动放行） | 失败处置 |
|---|---|---|---|
| 门-P1 | 立项拆解后 | PASS 4/4：①工单 ↔ 设计方案验收列逐条零遗漏零弱化；②工单三要素齐（设计章节号｜生产组件｜done_when）；③命名 10 硬规则核对（slug / 文件名）；④已拍板项登记在案不重复询问 | 有缺口 → 补齐后重跑本门 |
| 门-T | 每工单完成 | ①关联测试绿（TDD 红→绿两笔提交在案；纯文档单注明免跑理由）；②契约/schema 负例先行（fail-closed 负例拒收）；③ CI 四 job 全绿 + 三闸（lint_arch_refs / generate_arch_docs --check / generate_index --check）+ validate_skill 全绿 + check_wake_words；④ SSOT 版本三处一致（INDEX / AGENTS.md / 本文件引用）；⑤禁绕行断言：新增文档/代码零绕过 `glue/run.py` 命令 | 不绿 → 修复重跑；方案缺口 → P4 |
| 门-P3 | 每阶段收口 | ①本阶段设计方案验收列逐条用例全绿（覆盖率 100%）；②双轴评审记录（Standards = SSOT 章节 / Spec = 设计方案章节号）；③全量套件单发 EXIT 0 零回归（`scripts/run_full_suite.py`）+ CI 四 job 绿 + 版本三处一致；④execution_status.md / execution_log.jsonl 回写完成 | 评审发现方案级偏差 → P4 |

门禁记录落点：`.planning/stages/ad-tooling-asr-optimization/<stage>/gate-<门>-<阶段>-<时间>.md`。

## 三、自主决策原则（对齐 AGENTS.md 决策自主权 · 遇歧义自动择优，按序取第一条适用）

1. 设计方案原文有规定 → 照办，决策记录引用章节号（语义逐字保真，禁弱化 L0 七项与 fail-closed 口径）。
2. 最小工件原则 → 实现必须能落到设计方案 §五/§六 某个 WP 或工单生产组件列；落不进去 = 方案缺口 → P4。
3. 安全默认 fail-closed（scope/ROE 校验不可验证即拒绝；所有执行经 `glue/run.py`；沉默 ≠ 许可、歧义从严）。
4. 可测性优先 → 两种等价实现取验收可断言者（tests/ 载体先行）。
5. 均不适用 → 记入《待拍板队列》，跳过该工单继续其余（不阻塞）。
6. 目标无关原则 → 任何实现不得硬编码具体目标 IP/域名/靶机；目标集合只来自签名 ROE T1。

全部自主决策追加至 `.planning/execution_status.md` 决策日志；用户可随时否决，否决项按 P4 流程处置。

## 四、升级人工（三类 · 批量打包 · 不逐项阻塞）

| 类别 | 触发条件 | 自动化处置 |
|---|---|---|
| R1 方案级改判 | 设计方案/SSOT 语义级改判（schema 字段、场景/引擎契约、门判据、验收口径；含 AGENTS.md 架构调整重大事项：SSOT 升版 / V1 边集 / glue 语义新增 / ADR 级阈值） | 冻结偏差点 → AskUserQuestion 拍板留痕 → 确认后走变更控制升版并回对受影响工单 |
| R2 方案标注人工的验证 | 真实授权靶场效果门（本需求 out-of-scope 不开打；实施完成后的实弹回填属事件触发待办） | 每阶段 P3 末打包，用户批量执行后回填证据 |
| R3 环境依赖 | Kali 执行机 SSH 凭据（会话级）；mitm6/kerbrute 外部下载；apt 网络 | 入《环境依赖清单》；提供前相关用例 CI skip、本地实跑留证 |

## 五、跨会话续跑协议（先例 §五 · 单写者）

- 状态文件：`.planning/execution_status.md`（全需求共用，追加式续写，不改写历史记录）；实施期本需求经头部 `active_requirement_slug` 定位（当前仍为 roe-implementation，实施启动时置位）；单写者协议：谁持有工单谁写，`fetch → 重读最新 → 落笔 → push`，发现他方已写即让行，绝不自动裁剪他人记录（fail-closed）。
- 执行日志：根级 `.planning/execution_log.jsonl`（append-only）；本需求工单以 ticket=ADS-<NN><a/b> 标注。
- 阶段产物：`.planning/stages/ad-tooling-asr-optimization/<stage>/`（条目清单、门禁记录、评审记录）。
- 续跑动作：读状态文件 → 校验上次门完成状态 → 定位当前阶段/工单 → 按本文继续；禁止跳过门。

## 六、技能执行纪律（先例 §六 同型 · 原文优先、一次一份）

统一格式：按 `.planning/skills/dev-workflow/SKILL.md` 编排；WP1/WP2 扩展落位经 `skill-onboarding` 全流程；立项/归档经 `requirement-bootstrap`；触 `docs/**` 经 `arch-ssot-governance`；WP5 经 `roe-authoring`；外部技能槽位（许可证/发布物核验：`research`/`verify-this`）原文点名调用、一次一份、禁复制进仓库。红线：新增文档/代码零绕过 `glue/run.py` 命令；规划产物仅落 `.planning/`。

## 七、提交与推送（先例 §七 同型 · 用户级硬约定）

- 一工单一分支：`auto/<日期>-<工单号>`，自最新 origin/main 拉出；主树脏时用隔离工作树（`git worktree add`），用完 remove。
- 合并方式 = rebase merge（linear history）；PR 必检 CI 四 job 全绿；merge 前核 checks 存在且 main==PR base（陈旧则 update-branch 后复验）。
- 推送三方式轮询（ssh → gh → git，每方式至多一次，同任务内不重试已失败方式；全败登记原因转人工兜底）；禁 force push / --no-verify；禁破坏提交历史、禁丢提交。
- 共享文件（AGENTS.md / engines.yaml / intent_to_cli.yaml / framework-mapping.yaml / constraints.txt / execution_status.md / catalog.yaml）改动先在 execution_status.md 登记占用。
- bookkeeping 禁直推 main（保护分支钩子恒拒，恒走 PR）。

## 八、最终交付定义

1. 设计方案 §十 验收标准 1–6 逐条达成并回填证据（门-P1 / 门-T / 门-P3 判定记录）。
2. 三配套 + 工单队列 + 门禁记录齐备；active slug 切换在实施启动事务内合规完成（同 PR）。
3. 全量套件单发 EXIT 0 零回归 + CI 四 job 绿 + 四命令 + validate_skill glob 绿。
4. 全部 PR 并入 main（CI 绿）+ 带证据收尾报告（提交号 / 门结论 / 覆盖率 / 遗留清单）+ 效果门事件触发待办登记。
5. **全流程衔接口径在案**（设计 §7.5）：数据收集 = 既有 `normalize_text_output` → JSONL → evidence 包（哈希链 + run-id）；报告呈现 = `rebuild_summary_and_report`（V4 重建）为权威 + 可调 `red-team-reporting` 技能版式；取证复现 = 哈希链 + lock/机器锚点 + 复现命令清单，判据 = V4 逐字节一致。

## 九、双机与 CI/CD（先例 §九 同型 · 通用协议；精简述要）

- **角色**：规划机（人在环：R1 拍板 / R2 人工验证 / R3 环境凭据 / 终验宣布）；执行机（定時续跑 → 状态机 + 自动门 → TDD → PR → CI → 回写）。
- **停机点**：三类升级人工 + 需求终验宣布；到达即打包写入《execution_status.md》并 push，相关工单/阶段挂起，其余继续。
- **调度边界（并发保护）**：`active_requirement_slug` 未置位期间（设计阶段），本需求**不参与执行机自动调度**（夜跑轮询仅按 active slug 寻址），只允许人工点名/显式会话经本总控 §〇 续跑；置位同 PR 完成后并入自动调度。
- **分支合并**：rebase merge；分支保护（禁 force-push / 禁删除 / CI 必检 + strict up-to-date / required_linear_history / conversation resolution）。
- **并行规则**：协作单位 = 阶段内无共享文件重叠工单；共享文件串行化（锁 = execution_status.md 占用字段）；冲突即停升级（R1），绝不自动裁剪他人记录。
- **CI**：四类 job（静态校验 → 架构文档一致性 ∥ 冒烟测试 ∥ 证据演练）；并发去重 concurrency group=<分支>；依赖缓存按 constraints.txt 重建 `.venvs/pyrit`；真实授权靶场实跑不上 CI。
- **数据完整性分层**：git 历史层 / CI 闸门层 / 证据层（SHA-256 哈希链 + run-id 目录隔离）/ 阶段门层 / 终验兜底层（同先例 9.6）。
- **9.7 执行机环境预置清单**：系统基线（Python 3.11+ / Git ≥2.40）+ 仓库凭据（最小权限 PAT · 禁明文落盘）+ 执行器载体 + 自动触发轮询（仅当 `等待人工=否` 且有未完成工单）+ R3 环境依赖表（Kali 192.168.18.129 会话级凭据 + mitm6/kerbrute 下载通道）+ 边界禁区（不做方案级改判 / 不共享凭据 / 不在文件或日志落凭据）。

## 十、架构语义面预判（反向联动立项项 · 决策 196）

- 预期触碰 SSOT 语义面：**无**（无新 glue 模块 / 无新 scope-target-config schema 段 / 无新门或管线语义 / 无新顶层目录 / 无 V1 边集新增；WP1/WP2 属既有配置/引擎/场景/锁扩展，WP5 属 ROE 治理模板条款 L1 拍板，不写 `docs/architecture/`）。
- 实施中超出预判 → R1 方案级改判，先走 `chapters/00 §0.4` 变更控制再继续，并在本文件登记改判后预判。

## 十一、联动更新协议（设计升版时本文件义务）

设计方案升版（v1.0→v1.1+）时同一事务内：① 本文件头部设计版本引用同步；② 状态机工单映射、门判据、红线表同步；③ 模板与工单队列矩阵/头部引用同步；④ 若涉架构语义 → 先走 `chapters/00 §0.4` 升 SSOT + 三处一致 CI 校验。

## 十二、记录

- 2026-12-30 v1.0（需求方案设计落盘 · 用户 19:15 `确认` 立项并限定本轮只到方案设计）：以先例 roe-implementation 总控 v1.0 为格式基准实例化；三配套（设计方案 + 模板 + 本总控）+ 工单队列 + bootstrap 记录同批落盘；SSOT 引用 v8.3；`active_requirement_slug` 暂不置位（保护并发活跃需求 roe-implementation，实施启动 2026-12-31 时按 requirement-bootstrap 3.2 置位同 PR）；未改共享文件 `execution_status.md` / `execution_log.jsonl`；WP0–WP5 计划与效果门待办登记在案。
- 2026-12-30 v1.0 增补（用户 19:20 拍板留痕）：④ WP5 预算配额 1/4 默认值 = 参数化配置项；⑤ WP2 批准扩充 `ad_system_real.lock` 工具集纳入 mitm6（判定依据 = 能有效提升攻击成功率）。待拍板项清零；frontier 不变（ADS-00 起，实施 2026-12-31）。
- 2026-12-30 v1.1（最终版定稿）：随设计方案 v1.1 同步升版引用；内容无实质变更（引用面同步），详见设计方案 §十二 v1.1 记录。
