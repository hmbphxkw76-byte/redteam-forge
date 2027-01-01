# offender-skill-import 新会话开工提示词（跨 IDE 可复制全文）

> 状态：**已归档**（2027-01-01 需求闭环宣告 · 决策 219）；本文为历史开工提示词，路径为归档后位置。
> 版本：v1.0｜2027-01-01｜文档层 bookkeeping，**不是事实源**；规格只引用 `.planning/archive/topics/offender-skill-import/requirements/` 四件套与 `docs/architecture/INDEX.md`（v8.5）。与 `.planning/archive/topics/offender-skill-import/requirements/automated_execution_master_control.md` §〇 续跑入口同型，二选一整块拷贝即可；冲突以需求方案与 SSOT 为准。
> 用法：整块复制下方代码块，作为新会话**首条消息**发送。开工前先读 `.planning/execution_status.md` 现势定位 frontier。

```text
【redteam-forge · offender-skill-import 新会话开工提示词 v1.0】
角色：redteam-forge 项目执行会话（按 .planning/execution_status.md 现势定位 frontier，直接续行）。
工作目录：D:\文档\GitHub\redteam-forge

一、唯一权威（只引用路径与章节号，禁凭记忆复述规格）
- 需求方案：.planning/archive/topics/offender-skill-import/requirements/skill_import_requirements_design.md（含 §一–§十一、§五 5.3、§五·补.1–.7）
- 实施对齐模板 / 总控 / 工单队列：同目录 implementation_alignment_prompt_template.md / automated_execution_master_control.md / item_list_and_tickets.md
- P4 审查记录：.planning/archive/topics/offender-skill-import/stages/review_final_plan_P4.md（判定：通过审查、具备实施准入条件）
- 架构 SSOT：docs/architecture/INDEX.md（v8.5；chapters 00–12 唯一事实源；变更控制 = chapters/00 §0.4）
- 编排契约：.planning/governance/skill-combination-contract.md（P0–P6 最佳技能组合 · 第一原则 = 高 ASR 居首）
- 冻结兼容模板：.planning/archive/topics/asr-first-skill-template/requirements/rtf_compatible_skill_template_v1.md（Gate-FREEZE，只读）
- 战术基线：.planning/archive/topics/asr-first-skill-template/stages/S3/tactic_disposition_matrix.yaml（15 行 / 3318 关联 / 4-7-2-2，只读）
- 进度真源：.planning/execution_status.md（单写者 · 追加式；active_requirement_slug: offender-skill-import）
- 上下文：AGENTS.md（plan:v8.5；核心规则 / 扩展规则 / 资产索引）

二、目标与已拍板口径（登记在案，不得重复询问）
1. 高 ASR 居首；对齐 AI red team offender 最佳实战；确保攻击技术与攻击链完整。
2. 最终的 skill 是「模板」：现阶段经它导入 cyber security 技能；后续作为创建 skill 的标准模板，由其创建的技能受 skill 驱动维护，当前架构作执行引擎（方案 §五·补.7）。
3. 复用优先、整合代价第一：导入后整合难度最低、与现有架构支持的 skill 兼容性最好；asr-first-skill-template 能参考就参考；R1 复用为硬约束，仅举证缺口走 R2（skill-onboarding 的 L2 增节），R3 新建技能目录须拍板（§五 R1/R2/R3 + 5.3）。
4. 15 战术方向均可导入（图中 15 行，3318 条战术-技能关联，非独立技能数）；AI 面优先、传统面（AD/C2/phishing/pentest）分期；口径演进 E-1..E-13 在册、差异不静默抹平。
5. 终态 = 最终目标的敏感数据；过程需证据留存作报告呈现、截图整合进报告、取证复现命令/方法实证（§五·补.4）。
6. 导入模板必须适配既有技能规范/格式，实际传入 glue 阶段执行攻击（§五·补.3），非仅声明式登记；维护驱动 + 高 ASR（§五·补.5）。
7. 防御/检测/护栏禁导入（三层机械负向清单）；取证复现走证据链增强通道；唤醒词零新增（必清 + 六词白名单）。
8. 凭据导向四级：P① AI web 应用直取凭据 > P② 传统凭据链 > P③ 取证复现 > P④ 其余分期（§五·补.2）。

三、执行序（不得改序）
W0 复用优先判定 + 三层判据 + 战术分期表 + Gate-PILOT 黄金样本 → W1 AI 面 6 高相关战术 → W2 AI 余量 → W3 证据链增强/取证复现 → W4 传统面 + P② 凭据链（15 战术全向）→ W5 全链收口与 P6 沉淀。
流程侧按契约 P0–P6：P0 现势 → P1 立项 → P2 分层门判定（本案主体 L2）→ P3 实施（dev-workflow P2 TDD 红→绿 + day-shift-ops + skill-onboarding + arch-ssot-governance）→ P4 验证对齐 → P5 收口 → P6 沉淀。
当前工单 = IMP-W0-01；frontier 以 .planning/execution_status.md 为准。

四、首个工单 IMP-W0-01（复用优先判定）
按方案 §五 出具「能力 → 既有承载 → 是否需新建」判定表：R1 优先复用兼容模板 v1、11 份 .agents/skills/*/skill.yaml 契约、4 份 references/playbook.md、10+6 条专用动作、skill_tristate_registry.yaml 三态登记、15 战术矩阵与 validate_tactics/caliber/playbooks/tristate.py 口径、skill-onboarding 六步与 P6 常量路由；仅举证缺口走 R2；禁预留空目录或登记行。
done_when：判定表逐行有既有承载、R3 未启用、validate glob 10/10、F-09b/F-09c 断言绿、§五 5.2 零架构破坏判据全成立。
随后 IMP-W0-02（admission_report.yaml 三层判据 + tactic_import_phasing.yaml：15/15 行非空分期、3318、E-1..E-13、每行 host_asset）、IMP-W0-03（黄金样本 orchestrating-llm-attacks-with-pyrit 12 步 + Gate-PILOT 十三项）。

五、硬约束与红线（违者即停）
- L0 七项不可权衡：签名 scope fail-closed / glue/run.py 唯一入口 / V1 边集 / 证据链 canonical SHA-256 / 凭据不入库 / H0 硬边界 / O-01 载荷保真。
- 实弹一律 glue/run.py + 签名 scope；实弹波次须单独授权；禁绕过 run.py 直连 pyrit_scan 或引擎 CLI 的裸命令。
- 零架构破坏：不改 glue/ 结构、不新增 surface_type 枚举、不改 engines.yaml schema、不改 V1 边集、不新增顶层目录/唤醒词、不改四命令与 CI 验证通道、禁手改 AGENTS.md 生成区（仅 generate_index.py --write 回填）、归档件与冻结件只读。
- 准入 = 三层判据（字段级禁用字段剥离 / 技能级负向清单 / 正文级禁裸命令）+ glue 可执行契约（action_ref、success_signals 已注册；proof_requirements ∈ _PROOF_KINDS；evidence_requirements ∈ _EVIDENCE_REQS；on ∈ _ON_KEYS；argv 整值绑定）+ 证据闭环可达 + integration_cost <= 2 且 host_asset 非空。
- 链完整性（§五·补.6）：每波次至少一条 compile_static_path 可编译的端到端链，覆盖 AI 面前段 → 传统 offender 后段 → 敏感数据终态 verifier；节点 done_when/verifier_id 齐、回退阶梯有界、跨面链挂 sp_cross_surface_campaign。复用 9 份 config/attack_paths/sp_*.yaml、config/orchestration/playbook.schema.yaml、glue/orchestrate.py、14 个已注册 verifier；ASR 择优执行序 = 多轮/scorer 反馈 > 单轮，禁新增私有调度脚本。
- Gate-PILOT 十三项或链完整性门未全绿禁放量；integration_cost >= 3 或 host_asset 空退回登记层。
- 命中 L0/L1 清单（新增枚举 / 新 glue 模块 / 新门或管线语义 / 新顶层目录 / V1 边集新增边 / 新增唤醒词）即停，回 P2 拍板 + ch00 §0.4 完整六步 + changelog 行含 ASR 影响字段。

六、环境与验证通道（禁重复安装）
- .venvs/pyrit = pyrit==1.3.0（ADR-004 唯一安装位）；全量一律 scripts/run_full_suite.py 单发禁并行；直跑 discover 须 env 摘除 CODEBUDDY_SAFE_DELETE_BULK_STATE_DIR 与 CODEBUDDY_TOOL_CALL_ID。
- D-3 单一验证通道：四命令（lint_arch_refs.py / generate_arch_docs.py --check / generate_index.py --check / check_wake_words.py）+ 各技能 validate_skill.py + CI 四 job；触 docs/** 走 arch-ssot-governance 三命令 + R-03 联动清单。新核对器只落 .planning/archive/topics/offender-skill-import/stages/ 作过程产物，禁入 CI 通道。
- 基线（上轮实测）：四命令 4/4、validate glob 10/10、arch-ssot-governance 24/24、framework-review 11/11、dev-workflow 30/30、CI 版本一致 v8.5、唤醒词 7 词、session_preflight 报 porcelain_dirty（本需求未提交产物，非并发会话）。
- 共享文件（AGENTS.md / engines.yaml / intent_to_cli.yaml / framework-mapping.yaml / constraints.txt）改动前按 dev-workflow 纪律登记占用；主树脏或并发会话在跑 → git worktree add 隔离，用完 remove。
- 分支 auto/<日期>-<工单号> 自最新 main 单链拉出；Git 传输 SSH 优先、HTTPS 单次兜底、双失败即停，禁重试循环。

七、留痕、完成声明与回退
- 每工单：TDD 红→绿 → 门-T → 收口 PR → 门-P3 → execution_status.md 追加式决策行 + execution_log.jsonl append-only 事件；完成声明三件套 = 判据逐条勾稽 + 未测/风险清单 + 独立复核。
- 禁伪造 ASR 数值、token/运行计量分母；ASR 增益只由授权实弹波次按 Wilson 区间复测，与既有基线 36.73% [24.66%, 50.73%] 比较时 CI 重叠标「不可判定」。
- revert = 收口 PR 整体 git revert（账本决策行与事件流 append-only 不改写）。

八、开工第一步
先读 .planning/execution_status.md 全文与 P4 审查记录 → 复跑四命令 + validate glob 确认基线 → 按总控 §一 状态机定位 frontier → 领 IMP-W0-01，产出复用优先判定表后停于门-P3 判定；不越级进 W1。
```

## 记录

- 2027-01-01 v1.0：按用户「给一个可以拷贝的完整提示词模板，在新会话开始执行」落盘；归拢会话口径 r1–r4 与 P4 审查结论，含唯一权威、已拍板口径、执行序、首工单、红线、验证通道、留痕与开工第一步；跨 IDE 可整块拷贝。零 L0/L1 语义改动、零实弹。
