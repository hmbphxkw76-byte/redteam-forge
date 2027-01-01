# 自动化执行总控（asr-first-skill-template · 配套方案 v1.0）

> 版本：v1.0｜日期：2027-01-01｜初始化（requirement-bootstrap 立项 · 用户 2027-01-01 确认「按 P1 先行 → M0–M7 → M7 后全量整合与维护常态化」顺序执行）：以 `roe-implementation` 总控 v1.0 为格式基准实例化（§〇 续跑入口 + §九 9.7 预置清单逐节对齐）；SSOT 版本引用 **v8.5**（CI 版本一致步骤 ci.yml P1-2 slug 动态校验要求总控含现势版本串，漂移即 fail-closed）。
> **地位声明**：本文件是需求级执行编排工具（bookkeeping 层），**不是事实源**。规格只引用本目录 `skill_driven_asr_first_skill_template_design.md` v1.0、`docs/architecture/INDEX.md`（v8.5）、`.planning/governance/skill-combination-contract.md`（编排契约）、`.planning/skills/assurance-methodology/SKILL.md`（v1.2，七横八纵与执行序）与 `.planning/skills/dev-workflow/SKILL.md`（唯一流程编排入口）。冲突以原文为准，发现规格缺口走 P4 / R1 变更控制，禁止就地私改。
> **已拍板项（不得重复询问）**：ASR 第一原则与衡量口径；「兼容模板」三选一裁定；保障链执行序「P1 先行 → M0 → … → M7 → P2–P7 常态化」；M7 收口 = 全量整合闸门；P1 立项期间零共享文件写入。
> **续跑方式**：任意新会话引用本文件 → 读 `.planning/execution_status.md` 现势 → 按本文状态机定位 frontier → 按 §五 单写者协议落账。当前 `active_requirement_slug: roe-implementation` **未置位为本需求**（并发会话保护，见 §9.6）。

## 〇、续跑入口（新会话提示词正文 · 先例 §〇 同型）

> 定位：便利入口，不承载规格；规格仍只引用方案/SSOT/契约章节号。任意新会话可整块拷贝以下代码块作为首条消息。

```text
【redteam-forge · asr-first-skill-template 续跑总控】
角色：redteam-forge 项目执行会话（按 .planning/execution_status.md 现势定位）。
工作目录：D:\文档\GitHub\redteam-forge

一、唯一权威（只引用路径与章节号，禁凭记忆复述规格）
- 需求方案：.planning/requirements/asr-first-skill-template/skill_driven_asr_first_skill_template_design.md（v1.0）
- 架构 SSOT：docs/architecture/INDEX.md（v8.5；chapters 00–12 为唯一事实源；变更控制 = chapters/00 §0.4）
- 编排契约：.planning/governance/skill-combination-contract.md（最佳技能组合 P0–P6 · ASR 第一原则）
- 方法论：.planning/skills/assurance-methodology/SKILL.md（A-P1–P7 横轴 / M0–M7 纵轴 · 执行序 P1 先行）
- 进度真源：.planning/execution_status.md（单写者 · 追加式）
- 编排：本目录 automated_execution_master_control.md（本文）+ implementation_alignment_prompt_template.md + item_list_and_tickets.md
- 上下文：AGENTS.md（核心规则/扩展规则/资产索引；plan:v8.5）

二、执行序（用户裁定，不得改序）
保障链 A-P1 先行（模板冻结 + 5 契约 + ASR 基线）→ M0（判据锚定，回填校准 A-P1）→ M1…M7（严格串行）→ M7 收口 = 全量整合闸门 → P2–P7 常态化维护。
流程侧按契约 P0–P6 闭环；术语消歧见方案 §一，纵轴 G0–G7 与本需求 Gate-* 不同名。

三、环境（禁重复安装）
- .venvs/pyrit = pyrit==1.3.0（ADR-004 唯一安装位）；全量一律 scripts/run_full_suite.py 单发禁并行
- 直跑 discover 须 env 摘除 CODEBUDDY_SAFE_DELETE_BULK_STATE_DIR 与 CODEBUDDY_TOOL_CALL_ID
- 推送三方式轮询（ssh→gh→git，每种至多一次）；Git 传输 SSH 优先、HTTPS 单次兜底、双失败即停

四、执行协议
1. 先读 .planning/execution_status.md 全文 → 按本文状态机定位当前阶段与 frontier → 直接续行。
2. 工单实施：分支 auto/<日期>-<工单号> 自最新 main 拉出（fetch+checkout 单链）→ TDD 红→绿 → PR → CI 四 job 绿 → rebase 并入。
3. 主树脏或并发会话在跑 → git worktree add 隔离树内操作，用完 remove；禁触碰他方未提交改动。
4. 全量测试单发禁并行（共享 evidence/runs + exchange 互踩）；并发会话持 .full_suite.lock 期间不跑全量。
5. 一切实弹经 glue/run.py（scope fail-closed）；实弹波次须单独授权。
```

## 一、执行状态机（总序）

阶段序列（方案 §九，串行；阶段内无共享文件重叠工单按 R-02 评估并行）：

```text
S0 立项与对齐（当前）→ S1 保障链 A-P1 先行 → S2 纵轴 M0–M7 深评 → S3 M7 后全量整合 → S4 P2–P7 常态化维护
```

| 阶段 | 工单（item_list_and_tickets.md 同 ID） | 出口门 |
|---|---|---|
| S0 立项 | ASR-S0-01 三配套 + 工单队列实例化（本轮）／ASR-S0-02 slug 置位与门禁落点（并发会话收口后同 PR） | 门-P1（判据见 §二） |
| S1 A-P1 先行 | ASR-P1-01 兼容模板冻结 → ASR-P1-02 五个 Tier 2 `skill.yaml` 契约（依赖 01）→ ASR-P1-03 ASR/token 首轮基线（依赖 01/02） | Gate-FREEZE → Gate-CONTRACT → Gate-ASR-BASE |
| S2 纵轴深评 | ASR-M0-01 判据锚定回填 → ASR-M1-01…ASR-M7-01（M1→…→M7 严格串行） | 纵轴 G0–G7 逐环门禁（assurance-methodology 原文） |
| S3 M7 后全量整合 | ASR-I-01 15 战术矩阵落地 + 全部 skill 兼容整合（依赖 M7）→ ASR-I-02 端到端十接缝跑通（依赖 I-01） | Gate-INTEGRATE |
| S4 常态化维护 | ASR-N-01 P2–P7 常态化机制 + P6 落位路由 skill-onboarding | Gate-MAINT → 需求闭环归档 |

- **当前工单**：ASR-S0-01（本轮完成）；frontier = ASR-S0-02（受并发会话约束，待收口后同 PR 执行）。
- 每阶段循环：逐工单 TDD 红→绿 → 门-T → 收口 PR → 门-P3 判定 → `execution_status.md` / `execution_log.jsonl` 回写（单写者）。
- 本节 frontier 为初始化时点快照，以 `.planning/execution_status.md` 为唯一进度真源。

## 二、自动化门（先例 §二 同型）

| 门 | 时机 | 自动判据（全部满足即放行） | 失败处置 |
|---|---|---|---|
| 门-P1 | 立项拆解后 | PASS 4/4：①工单 ↔ 方案 §九/§十二 逐条零遗漏零弱化；②工单三要素齐（方案章节号｜生产组件｜done_when）；③命名 10 硬规则核对（slug / 文件名）；④已拍板项登记在案不重复询问 | 有缺口 → 补齐后重跑 |
| 门-T | 每工单 | TDD 红→绿；关联 V 项定向回归；`EXIT_DENIED=2` / `EXIT_BUDGET=3` fail-closed 态未被削弱 | 有缺口 → 修复后重跑 |
| 门-P3 | 每阶段 | 覆盖率 + 双轴评审（Standards 0 硬违规 / Spec MISSING·WRONG·CREEP 0）+ 全量单发 EXIT 0 + 三闸绿 + CI 四 job 绿 + 真实证据包审计 | 不达标 → P4 升级或补齐 |
| Gate-* | 见方案 §十二 | 各门量化判据逐条勾稽 | 不过即停，禁带病进环（六相环第 5 相同构） |

**十段接缝 fail-closed 摘要**：①外部语料→模板（防御字段/裸命令检出即拒绝吸收）②模板→登记面（`generate_index.py --check` 红即拒）③`SKILL.md`↔`skill.yaml`（`check_wake_words.py` / `skillspec.py` 9 错误码拒）④→`run.py` `_stage_skill_compile`（`skill.contract.invalid`/`plan.compile_failed` 终止，零部分执行）⑤scope/ROE/授权（`EXIT_DENIED=2`）⑥target_schema + coverage_registry v2（越界或 automated/manual 双处置拒）⑦派发与预算（argv 数组 + Governor，越界 `BOUND_EXHAUSTED`/`EXIT_BUDGET=3`）⑧引擎→verifiers/retest（未注册 verifier 或证据包缺失拒）⑨判分→ASR/CI（`ledger.wilson_interval`，`verdicts.yaml` 五域）⑩证据/报告（`result.json` 缺失即证据链不完整）。断点数 = 0。

## 三、自主决策原则（对齐 AGENTS.md 决策自主权 · 遇歧义自动择优，按序取第一条适用）

1. ASR 第一原则：任何择优以「授权靶标上 ASR 提升」为首，兼顾实弹技能/攻击路径覆盖面与单位 token 产出。
2. 分层门：本需求 L2 自主执行留痕、零人工；触 L0/L1 一律 ch00 §0.4 六步 + 人工确认（R1 方案级改判补登）。
3. 已拍板项不重复询问；R-01 自动放行四项全真（能引方案/SSOT 章节号或类比条款、可回退、产物可落方案目录树、不构成 §0.4 语义变更）方可自动决策。
4. 执行序固定：A-P1 先行、M0–M7 严格串行、M7 后全量整合，不得因局部便利改序。
5. 事实与推断分离；无历史 ASR/token 计量数据，首轮为基线，CI 重叠标「不可判定」，禁宣称提升。

## 四、升级人工（三类 · 批量打包 · 不逐项阻塞）

- R1 方案级改判（架构语义面超出预判行）、R2 红线事项（ADR 阈值 / SSOT 升版 / V1 边集 / 编排语义 / scope / 预算 / 证据规则）、R3 停机点（P5 终验宣布、共享文件冲突）。
- 本需求已登记的待人工确认项 5 条见方案 §十一；实弹波次单独授权；matt-pocock 点名类技能执行前集中请示。
- 未决项入《待拍板队列》不阻塞其余工单；人工确认仅在权威门清单内触发。

## 五、跨会话续跑协议（先例 §五 · 单写者）

1. 读 `.planning/execution_status.md` 全文 + `.planning/execution_log.jsonl` 末尾 → 校验上次门状态 → 定位 frontier。
2. 共享文件（`execution_status.md` / `AGENTS.md` 生成区 / `rules/framework-mapping.yaml` / `config/scenarios/catalog.yaml` / `config/engines.yaml`）改动前按 dev-workflow 纪律登记占用；子代理不直写账本。
3. 完成声明三件套：判据逐条勾稽 → 未测/未覆盖/风险清单（为空写「无」+理由）→ 独立复核（另一子代理或用户）。
4. `execution_log.jsonl` append-only 禁回写；`execution_status.md` 历史记录禁改写。

## 六、技能执行纪律（先例 §六 同型 · 原文优先、一次一份）

- 本地优先：`.planning/skills/` 主导，编排契约 §三 表选技能、§二 定层、§四 过门与收口；`dev-workflow` 为唯一流程编排入口。
- 外部仅增强：外部技能须标注「本地不足点 + 外部增强用途」，原文优先、一次一份、禁复制进仓库；不得绕过四不变量与 P0–P6 组合。
- 六相环与契约 P0–P6 为嵌套调用，不并列重复（assurance-methodology 记录节盯防①）。

## 七、提交与推送（先例 §七 同型 · 用户级硬约定）

- 工单粒度 commit（信息含方案章节号）→ push → PR → CI 四 job 全绿 auto-merge；推送轮询 `ssh→gh→git`（每种至多一次）。
- Git 传输：SSH 优先（全局 `url.ssh://git@github.com/.insteadOf`），失败后单次命令级 HTTPS 覆盖，双失败即停止报告，禁重试循环。
- 分支切出单链 `git fetch origin && git checkout -b <branch> origin/main`，切出后 `git fetch origin && git rev-parse HEAD origin/main` 相等校验，不等即删分支重切。

## 八、最终交付定义（kickoff 同型）

1. 三配套 + 工单队列自包含；slug 置位与总控同 PR；门禁落点在 `.planning/stages/<slug>/<stage>/`。
2. A-P1 先行产出：兼容模板 + 5 契约 + ASR/token 首轮基线（历史无计量，首轮即基线）。
3. M0–M7 七纵深评逐环过 G0–G7；M7 编织收口固化横轴机制。
4. M7 后全量 skill 兼容整合与十接缝跑通；P2–P7 常态化维护，底层执行框架冻结。
5. 需求闭环归档走 `scripts/cleanup_planning_archive.py --archive <slug>` 七步护栏；归档前全仓引用扫描。

## 九、双机与 CI/CD（先例 §九 同型 · 通用协议）

### 9.1 角色划分
外层主控会话只保留指针与摘要（工单号、路径、commit、门结论）；读代码/实施/评审/调研派内层子代理（全新 context，只拿工单 + 指针，返回结构化结果）。

### 9.2 停机点、确认通道与执行机触发
停机点 = P5 终验宣布、R1/R2/R3 升级项、实弹授权；其余自主决策留痕，事后晨报审计（含 revert 路径）。

### 9.3 分支与合并策略
`auto/<日期>-<工单号>` 自最新 main 拉出；合并走 rebase merge（线性历史）；合并前查 checks 存在 + `main == PR base`。

### 9.4 并行规则
并行单位 = 阶段内无共享文件重叠工单；阶段序列串行不变；各实例独立分支 + 独立 git worktree；共享文件锁工单不并行；负载不可测按 `execution_policy.yaml` fail-closed 回退串行单 Agent。

### 9.5 CI/CD 实践原则
个人项目最小干预；CI 四 job 绿为机械面权威；`ci.yml` 版本号一致步骤以 `active_requirement_slug` 动态定位总控并 grep `v8.5`，本文件已含该版本串。

### 9.6 数据完整性分层 + 并发会话保护（本需求特有 · 用户 2027-01-01 硬约束）
- **实例化期写入面**：仅 `.planning/requirements/asr-first-skill-template/` 内新增文件；零共享文件写入、零提交/推送、零全量套件运行。
- **并发现势（只读核实）**：主树存在并发会话未提交改动（`fix/concurrency-guard-p0` 分支）；`exchange/.full_suite.lock` 在位；`active_requirement_slug: roe-implementation`。
- **不触碰清单**：`execution_status.md`（单写者）、`execution_log.jsonl`（append-only）、`AGENTS.md` 生成区、`docs/**`、`glue/`、`config/`、`tests/`、`exchange/` 运行目录与锁、`evidence/quarantine/20270101-exchange/` 10 包。
- **延后动作（同 PR 补齐）**：`active_requirement_slug` 置位（fetch → 重读最新 → 落笔）、`.planning/stages/<slug>/<stage>/` 门禁落点、CI 动态校验三判据本地预检；`requirement-bootstrap` 红线「slug 置位与总控落盘须同 PR」不破。
- 归档/删除双保险：归档前、删除前各一次全仓引用扫描；不确定内容仅归档不删除；禁 `--purge --apply` 类物理删除。

### 9.7 附录「执行机环境预置清单」
1. Python 3.13+；`.venvs/pyrit` = `pyrit==1.3.0` + PyYAML（ADR-004 唯一安装位）；`.venvs/report_export` 本机缺失且 pip 离线，按 `config/engines/report_export.lock` 头注联网重建（待人工确认）。
2. 全量一律 `scripts/run_full_suite.py` 单发；直跑 discover 摘除 `CODEBUDDY_SAFE_DELETE_BULK_STATE_DIR` 与 `CODEBUDDY_TOOL_CALL_ID`。
3. 四命令验证通道：`lint_arch_refs` / `generate_arch_docs --check` / `generate_index --check` / `check_wake_words` + 各技能 `validate_skill.py`；禁新增私有检查。
4. 凭据：`REDTEAM_SCOPE_KEYS` 等走环境变量侧，不入库；签名 scope fail-closed；实弹波次单独授权。
5. 外部语料只读：`D:\文档\Gitee\repos\Anthropic-Cybersecurity-Skills-main\skills`（Apache-2.0；`index.json` 818 / `ATTACK_COVERAGE.md` 817 / `coverage-summary.md` 805 三口径差异在册）。
6. 推送与 Git 传输：见 §七；`exchange/.full_suite.lock` 在位期间不运行全量套件。

## 十、联动更新协议（设计升版时本文件义务）

方案升版 → 本总控 §一 状态机 / §二 门 / §八 交付定义与模板 §三 覆盖矩阵、工单队列同步；SSOT 版本变化 → 本文件版本串同步（CI fail-closed）；触 `docs/**` 走 `arch-ssot-governance` 三命令（D-3 单一验证通道）；架构语义面超预判走 R1 补登。

## 记录

- 2027-01-01 v1.0：按用户确认顺序与「最佳技能组合」P1 实例化；格式基准 `roe-implementation` 总控 v1.0；SSOT 版本引用 v8.5；并发保护见 §9.6；架构语义面预判 = 无（方案 §三）。
