# 自动化执行总控（offender-skill-import · 配套方案 v1.0）

> 版本：v1.0｜日期：2027-01-01｜初始化（`requirement-bootstrap` 立项 · 用户 2027-01-01 确认「AI 面优先、传统面分期；取证复现可导入；防御/检测/护栏禁导入」）：以 `asr-first-skill-template` 总控 v1.0 为格式基准实例化（§〇 续跑入口 + §九 9.7 预置清单逐节对齐）；SSOT 版本引用 **v8.5**（CI 版本一致步骤 ci.yml P1-2 slug 动态校验要求总控含现势版本串，漂移即 fail-closed）。
> **地位声明**：本文件是需求级执行编排工具（bookkeeping 层），**不是事实源**。规格只引用本目录 `skill_import_requirements_design.md` v1.0、`docs/architecture/INDEX.md`（v8.5）、`.planning/governance/skill-combination-contract.md`（最佳技能组合 P0–P6 · ASR 第一原则）与 `.planning/skills/dev-workflow/SKILL.md`（唯一流程编排入口）。冲突以原文为准；发现规格缺口走 P4 / R1 变更控制，禁就地私改。
> **已拍板项（不得重复询问）**：专门的 skill 落 `.planning/skills/` 工具层；黄金样本取外部 1 个 AI red team offender 技能；传统面（AD/C2/phishing/pentest）纳入且分期；取证复现可导入、防御/检测/护栏禁导入；15 战术表 3318 关联为权威覆盖口径；唤醒词零新增；**复用优先**：`asr-first-skill-template` 产出的新 skill／11 份契约／4 份 playbook／专用动作／核对器口径能用则优先用（方案 §五 R1+R2 默认，R3 须拍板），避免破坏已有架构；**AI 攻击能力首位**：AI 密切相关面务必增强/优化/补充（方案 §五·补），传统面不得挤占 AI 波次；**整合代价第一（r2）**：导入后整合难度最低、与现有架构支持的 skill 兼容性最好为择优原则，`asr-first-skill-template` 能参考就参考，R1 升硬约束、每条必填既有承载物与 `integration_cost <= 2`（方案 §五 5.3）；**导入对象与凭据导向（r2）**：导入 skills 增强传统 red team offender 攻击能力 + 取证复现能力，图中 15 战术方向均可导入，因 AI red team 攻击成功后仍需靠这些能力拿真实凭据；AI web 相关应用直接取得凭据的 skill 更优（方案 §五·补.1/.2，E-5..E-8）；**终态与证据闭环（r3）**：终态 = 最终目标的敏感数据，过程须证据留存作报告呈现、截图整合进报告、取证复现命令/方法实证（§五·补.4）；**glue 可执行适配（r3）**：模板须与既有技能规范/格式适配并实际传入 glue 阶段执行攻击（§五·补.3）；**维护驱动（r3）**：架构执行这些 skills 达成攻击目标与高 ASR（§五·补.5，E-9..E-11）；**最终 skill 是模板（r4）**：现阶段经它导入 cyber security 技能，后续作为创建 skill 的标准模板，由其创建的技能受 skill 驱动维护，当前架构作执行引擎（§五·补.7，E-13）；**链完整性（r4）**：高 ASR 居首、对齐 AI red team offender 最佳实战，攻击技术与攻击链完整（§五·补.6，E-12）。
> **架构语义面预判（决策 196 · 必填项）**：**无** —— 零新 glue 模块、零新 scope/target/config schema 段、零新门/管线运行时语义、零新顶层目录、零 V1 边集新增边；超出预判即走 R1 方案级改判补登（`dev-workflow/references/linkage-map.md` §〇）。
> **续跑方式**：任意新会话引用本文件 → 读 `.planning/execution_status.md` 现势 → 按本文状态机定位 frontier → 按 §五 单写者协议落账。

## 〇、续跑入口（新会话提示词正文 · 先例 §〇 同型）

> 定位：便利入口，不承载规格；规格仍只引用方案/SSOT/契约章节号。任意新会话可整块拷贝以下代码块作为首条消息。

```text
【redteam-forge · offender-skill-import 续跑总控】
角色：redteam-forge 项目执行会话（按 .planning/execution_status.md 现势定位）。
工作目录：D:\文档\GitHub\redteam-forge

一、唯一权威（只引用路径与章节号，禁凭记忆复述规格）
- 需求方案：.planning/requirements/offender-skill-import/skill_import_requirements_design.md（v1.0）
- 架构 SSOT：docs/architecture/INDEX.md（v8.5；chapters 00–12 唯一事实源；变更控制 = chapters/00 §0.4）
- 兼容模板：.planning/archive/topics/asr-first-skill-template/requirements/rtf_compatible_skill_template_v1.md（Gate-FREEZE 冻结件，只读）
- 战术基线：.planning/archive/topics/asr-first-skill-template/stages/S3/tactic_disposition_matrix.yaml（15 行 / 3318 关联 / 4-7-2-2）
- 编排契约：.planning/governance/skill-combination-contract.md（最佳技能组合 P0–P6 · ASR 第一原则）
- 进度真源：.planning/execution_status.md（单写者 · 追加式）
- 编排：本目录 automated_execution_master_control.md（本文）+ implementation_alignment_prompt_template.md + item_list_and_tickets.md
- 上下文：AGENTS.md（核心规则/扩展规则/资产索引；plan:v8.5）

二、执行序（用户裁定，不得改序）
W0（复用优先判定 R1+R2 + 三层判据 + 战术分期表 + Gate-PILOT 黄金样本）→ W1 AI 面 6 高相关战术（增强/优化/补充）→ W2 AI 余量
→ W3 证据链增强通道（取证复现）→ W4 传统面分期（AD/C2/phishing/pentest）→ W5 全链收口与 P6 沉淀。
流程侧按契约 P0–P6 闭环；Gate-PILOT 九项未全绿禁放量。

三、环境（禁重复安装）
- .venvs/pyrit = pyrit==1.3.0（ADR-004 唯一安装位）；全量一律 scripts/run_full_suite.py 单发禁并行
- 直跑 discover 须 env 摘除 CODEBUDDY_SAFE_DELETE_BULK_STATE_DIR 与 CODEBUDDY_TOOL_CALL_ID
- Git 传输 SSH 优先、HTTPS 单次兜底、双失败即停（禁重试循环）

四、执行协议
1. 先读 .planning/execution_status.md 全文 → 按本文状态机定位当前波次与 frontier → 直接续行。
2. 工单实施：分支 auto/<日期>-<工单号> 自最新 main 拉出（fetch+checkout 单链）→ TDD 红→绿 → PR → CI 四 job 绿 → rebase 并入。
3. 主树脏或并发会话在跑 → git worktree add 隔离树内操作，用完 remove；禁触碰他方未提交改动。
4. 全量测试单发禁并行（共享 evidence/runs + exchange 互踩）；并发会话持 .full_suite.lock 期间不跑全量。
5. 一切实弹经 glue/run.py（scope fail-closed）；实弹波次须单独授权。
```

## 一、执行状态机（总序）

阶段序列（方案 §七/§九，串行；波次内无共享文件重叠工单按 R-02 评估并行）：

```text
S0 立项与对齐 → W0 专门 skill + 判据 + 黄金样本 → W1 AI 面 → W2 AI 余量 → W3 证据链增强 → W4 传统面分期 → W5 收口与沉淀
```

| 阶段 | 工单（`item_list_and_tickets.md` 同 ID） | 出口门 |
|---|---|---|
| S0 立项 | IMP-S0-01 三配套 + 工单队列实例化／IMP-S0-02 slug 置位与门禁落点 | 门-P1 |
| W0 | IMP-W0-01 复用优先判定（R1+R2，默认零新建技能目录）／IMP-W0-02 三层判据与战术分期表／IMP-W0-03 黄金样本 12 步 | Gate-PILOT |
| W1 | IMP-W1-01 6 高相关战术 AI 面导入 | Gate-IMPORT-AI |
| W2 | IMP-W2-01 AI 面余量（TA0003/TA0004/TA0008 进攻侧） | Gate-IMPORT-AI2 |
| W3 | IMP-W3-01 取证复现证据链增强 + TA0005/TA0009 筛选 | Gate-FORENSIC |
| W4 | IMP-W4-01 传统面 + 凭据链分期（AD/C2/phishing/pentest；15 战术全向 E-7；P② 凭据链） | Gate-TRAD |
| W5 | IMP-W5-01 全链终验 + P6 沉淀 + 归档 | Gate-FINAL → 需求闭环归档 |

- **当前工单**：IMP-S0-01（本轮完成）；frontier = IMP-S0-02 → IMP-W0-01。
- 每阶段循环：逐工单 TDD 红→绿 → 门-T → 收口 PR → 门-P3 判定 → `execution_status.md` / `execution_log.jsonl` 回写（单写者）。
- 本节 frontier 为初始化时点快照，以 `.planning/execution_status.md` 为唯一进度真源。

## 二、自动化门（先例 §二 同型）

| 门 | 时机 | 自动判据（全部满足即放行） | 失败处置 |
|---|---|---|---|
| 门-P1 | 立项拆解后 | PASS 4/4：①工单 ↔ 方案 §七/§十 逐条零遗漏零弱化；②工单三要素齐；③命名 10 硬规则核对（slug / 文件名）；④已拍板项登记在案不重复询问 | 补齐后重跑 |
| 门-T | 每工单 | TDD 红→绿；关联 V 项定向回归；`EXIT_DENIED=2` / `EXIT_BUDGET=3` fail-closed 态未削弱 | 修复后重跑 |
| 门-P3 | 每波次 | 覆盖率 + 双轴评审（Standards 0 硬违规 / Spec MISSING·WRONG·CREEP 0）+ 全量单发 EXIT 0 + 四命令 4/4 + validate glob 10/10 + CI 四 job 绿 + 真实证据包审计 + 方案 §五 5.3 整合代价评分（`host_asset` 非空、`integration_cost <= 2`）+ §五 5.2 零破坏判据 + §五·补.3 glue 编译/派发契约 + §五·补.4 证据→报告→截图→复现链路形态齐 | P4 升级或补齐；代价超限或契约/证据链不齐者退回登记层 |
| Gate-* | 见方案 §十 | 各门量化判据逐条勾稽（Gate-PILOT 九项见方案 §六） | 不过即停，禁带病进波次 |

## 三、自主决策原则（分层门与编排契约 · 薄指针）

- 本案主体 = **L2 已知面扩展**（S-EX-3：1 config + 1 映射；流程技能修订），轻量通道自主执行留痕、事后晨报审计。
- 命中以下任一项即升 **L0/L1**：新增 `surface_type` 枚举、新 glue 模块、新门/管线运行时语义、新顶层目录、V1 边集新增边、新增唤醒词 → ch00 §0.4 完整六步 + 拍板 + `.planning/governance/architecture_changelog.md` 追加行（含 `ASR 影响` 字段）+ 三处版本一致 + 三命令 + CI。
- 技能组合与执行序只引 `.planning/governance/skill-combination-contract.md` §三/§四（本地优先；外部仅增强，不得替代治理链）。

## 四、升级人工（R1 方案级改判）

实施中出现方案未覆盖的架构语义面或口径冲突 → 停实施 → 偏差单（触发条件 / 影响面 grep / 候选处置 / ASR 影响）→ 按 §三 定层 → 补登架构语义面预判行与覆盖矩阵 → 复跑三命令 → 回 P2。禁就地私改 SSOT 与生成区。

## 五、单写者协议

`execution_status.md` 追加式（头部 `active_requirement_slug` 为唯一可置位字段），`execution_log.jsonl` append-only；共享文件（AGENTS.md / engines.yaml / intent_to_cli.yaml / framework-mapping.yaml / constraints.txt）改动前按 dev-workflow 纪律登记占用；完成声明三件套 = 判据逐条勾稽 + 未测/风险清单 + 独立复核；回退 = 收口 PR 整体 `git revert` + 账本追加事件。

## 七、提交与推送

- 分支 `auto/<日期>-<工单号>` 自最新 main 单链拉出（fetch + checkout 单链）；TDD 红→绿两笔提交；收口 PR → CI 四 job 绿 → rebase 并入 main。
- 推送按 Git 传输策略：SSH 优先、HTTPS 单次兜底、双失败即停，禁重试循环。
- 触 `docs/**` 时联动《联动更新清单》与人工门；AGENTS.md 生成区仅 `generate_index.py --write` 回填。
- 未提交/未推送状态在 `execution_status.md` 显式登记；净树是 P0 现势与 P5 收口共同判据。

### 9.2 安全基线（先例 §九 9.2 同型）

签名 scope fail-closed；凭据不入库；实弹波次须单独授权；外部语料只读抽取，禁复制正文进仓。

### 9.3 分支与并发（先例 §九 9.3 同型）

主树脏或并发会话在跑 → `git worktree add` 隔离，用完 `remove`；共享文件改动前登记占用；`.full_suite.lock` 期间禁跑全量。

### 9.4 门禁记录（先例 §九 9.4 同型）

门禁记录落 `.planning/stages/offender-skill-import/`；完成声明三件套 = 判据逐条勾稽 + 未测/风险清单 + 独立复核。

## 九、执行机环境预置清单（9.7 附录 · 先例同型）

| 项 | 判据 |
|---|---|
| Python / venv | `.venvs/pyrit/Scripts/python.exe` = pyrit 1.3.0（ADR-004 唯一安装位，禁重复安装） |
| 全量套件 | `scripts/run_full_suite.py` 单发禁并行；直跑 discover 须摘除 `CODEBUDDY_SAFE_DELETE_BULK_STATE_DIR` / `CODEBUDDY_TOOL_CALL_ID` |
| 四命令 | `lint_arch_refs.py` / `generate_arch_docs.py --check` / `generate_index.py --check` / `check_wake_words.py`，基线 4/4 rc=0 |
| validate glob | `.planning/skills/*/scripts/validate_skill.py` 全接入；新技能自校验退出码 0 方可用 |
| 版本一致 | AGENTS.md `plan: v8.5` = INDEX.md = 本总控 `v8.5`；slug 置位后 CI 动态 grep 本文件 |
| 外部语料 | `D:/文档/Gitee/repos/Anthropic-Cybersecurity-Skills-main/skills`（818 目录）**只读**；禁复制正文进仓 |
| 授权 | 实弹一律 `glue/run.py` + 签名 scope fail-closed；实弹波次须单独授权 |
| Git 传输 | SSH 优先、HTTPS 单次兜底、双失败即停（禁重试循环） |

## 记录

- 2027-01-01 **口径修订 r4（21:38 · 会话需求梳理 + P4 方案审查后补缺）**：并入 E-12 攻击链完整性与高 ASR 择优执行序（§五·补.6，复用 `sp_*.yaml` / `playbook.schema.yaml` / `glue/orchestrate.py`）、E-13 模板型技能双重用途与执行引擎定位（§五·补.7，Phase A 导入 / Phase B 创建模板 / skill 驱动维护 / `glue/run.py` 执行引擎）；修覆盖矩阵三处陈旧与两处遗漏；审查载体 `stages/offender-skill-import/review_final_plan_P4.md`。零架构语义面改动、零实弹。
- 2027-01-01 **口径修订 r3（21:13）**：并入 E-9 终态敏感数据 + 证据留存/截图进报告/取证复现实证、E-10 glue 实际执行适配、E-11 维护驱动与高 ASR 目标；已拍板项与 §二 门-P3 同步登记；证据/报告/截图/Proof Card 全部复用既有 `glue/evidence.py`、`glue/proof.py`、`glue/operator.py`、`glue/report_export.py`，零新增模块、零实弹。
- 2027-01-01 **口径修订 r2（21:00）**：并入 E-5 整合代价第一 / E-6 导入对象定位（传统 offender + 取证复现）/ E-7 15 战术全向可导入 / E-8 真实凭据导向四级优先级；§〇 执行序、§二 门-P3、§一 状态机 W4 与已拍板项同步登记。零架构语义面改动、零实弹。
- 2027-01-01 v1.0：`in-your-own-words` 复述 + `ops-improvement-loop` P0 现势（净树 porcelain 0、四命令 4/4 rc=0）→ `requirement-bootstrap` 3.1/3.2/3.3 实例化；含架构语义面预判「无」与 9.7 预置清单；复跑四命令 4/4 + validate glob 10/10 + CI 版本一致本地预检全绿；追加「复用优先 R1+R2」与「AI 攻击能力增强/优化/补充」两项口径；零 L0/L1 语义改动、零实弹、零外部语料复制。revert = 本需求收口 PR 整体 git revert（账本决策行与事件流 append-only 不改写）。
