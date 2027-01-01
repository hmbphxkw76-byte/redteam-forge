# 外部进攻技能导入需求方案（offender-skill-import · 配套方案 v1.0）

> 版本：v1.0｜日期：2027-01-01｜立项：`requirement-bootstrap` 3.1（格式基准 = `.planning/archive/topics/asr-first-skill-template/requirements/` 三配套）｜编排依据 = `.planning/governance/skill-combination-contract.md` P0–P6。
> **地位声明**：需求级规格（bookkeeping 层），**不是事实源**。架构事实源 = `docs/architecture/INDEX.md`（**v8.5**，章节号冻结于 `chapters/`）；执行语义唯一出处 = `glue/skillspec.py` 的 `skill.yaml` schema v1 与 `.agents/skills/<name>/skill.yaml`；兼容模板 = `.planning/archive/topics/asr-first-skill-template/requirements/rtf_compatible_skill_template_v1.md`（Gate-FREEZE 冻结件，只读）；编排固定入口 = `.planning/governance/skill-combination-contract.md`；流程唯一入口 = `.planning/skills/dev-workflow/SKILL.md`。冲突以 SSOT 为准（ch00 §0.2），发现规格缺口走 P4 / R1 变更控制，禁就地私改。
> **已拍板项（不得重复询问）**：① 专门的 skill 落在 `.planning/skills/` 工具层，不是 `.agents/skills/` 攻击资产面；② 黄金样本 = 从外部选 1 个 AI red team offender 技能按兼容模板完整落位并跑通全部门禁，非复用本地 20 个技能做对照；③ 同时纳入传统 offender 面（AD/C2/phishing/pentest），口径「AI 面优先、传统面分期」；④ 取证可增强本项目证据收据，取证复现允许导入；⑤ 排除类 = 防御/检测/护栏，写成机械可判负向清单；⑥ 15 战术表（3318 条战术-技能关联）为覆盖目标权威口径；⑦ **复用优先（2027-01-01 追加）**：`asr-first-skill-template` 产出的新 skill／契约／playbook／专用动作／核对器口径能用则优先用，避免破坏当前已有项目架构设计；⑧ **AI 攻击能力首位（2027-01-01 追加）**：重点记住 AI red team 攻击能力，AI 密切相关面务必**增强 / 优化 / 补充**，不是只做搬运导入；⑨ **整合代价第一（21:00 追加）**：以「导入后整合难度最低、与现有架构支持的 skill 兼容性最好」为择优原则，`asr-first-skill-template` 能参考就参考；⑩ **导入对象定位（21:00 追加）**：导入的 skills 用于增强**传统 red team offender 攻击能力 + 取证复现能力**，图中 15 个战术方向的相关 skill 均可导入（因 AI red team offender 攻击成功后仍需靠这些能力拿到**真实凭据**），可直接从 AI red team 的 web 相关 AI 应用获取凭据的 skill **更优**；⑪ 防御/检测/护栏禁导入的负向清单与授权红线不因此放宽；⑫ **终态与证据闭环（21:13 追加）**：终态 = 获得**最终目标的敏感数据**；过程要有证据留存作报告呈现、**截图整合进报告**、并有**取证复现的命令或方法**用于实证；⑬ **glue 可执行适配（21:13 追加）**：导入模板除便于导入与明确导入范围外，必须与本项目既有技能规范/格式适配，因为要**实际传入 glue 阶段做实际执行攻击**（非仅声明式登记）；⑭ **维护驱动与 ASR 目标（21:13 追加）**：最终实现的 skill 由维护机制驱动，让当前架构执行这些 skills 达成攻击目标与高 ASR（第一原则）。

## 一、目标与非目标

| 类别 | 内容 |
|---|---|
| 目标 1 | 以**复用优先分级**（§五 R1/R2/R3）承载「专门的 skill」能力：优先复用上一需求产出的模板／11 份 `skill.yaml` 契约／4 份 playbook／10+6 条专用动作／三态登记／核对器口径与既有流程技能；默认不新建技能目录 |
| 目标 2 | 产出**三层机械判据**（字段级 / 技能级 / 正文级）的正向准入与负向清单，使「哪些进、哪些不进」可脚本判定、可复核，不靠人肉挑 |
| 目标 3 | 先用 1 个 AI red team offender 技能做**黄金样本**端到端试点，验证与 `AGENTS.md` 生成区、`docs/` 架构设计、技能联动、治理链完全一致，形成 Gate-PILOT 判据后再放量 |
| 目标 4 | 按 15 战术维度编排波次：AI 面优先 → 证据/取证增强 → 传统面分期；全部产物走 S-EX-3 与 D-3 单一验证通道 |
| 目标 5 | **AI red team 攻击能力增强/优化/补充**（§五·补）：以 AI 密切相关面为首位，对既有 11 份契约与 20 个技能做三类动作并给出机械判据；传统面不得挤占 AI 面波次与预算 |
| 目标 6 | **整合代价最小 / 兼容性最优**（§五 5.3）：以既有承载物复用度而非导入数量为目标函数；`asr-first-skill-template` 作参考先例，只引用不改写归档件 |
| 目标 7 | **真实凭据闭环 + 15 战术全向可导入**（§四/§五·补）：补强「AI 面攻击成功 → 传统 offender 与取证复现 → 真实凭据/证据收据」后段链路；AI web 应用直取凭据类 skill 为最高优先 |
| 目标 8 | **终态敏感数据 + 证据闭环**（§五·补.4）：敏感数据为终态产出；证据留存 → 报告呈现 → 截图整合 → 取证复现命令/方法实证，全链复用既有 `glue/evidence.py` / `glue/proof.py` / `glue/operator.py` / `glue/report_export.py` |
| 目标 9 | **glue 可执行适配**（§五·补.3）：导入模板产出可直接过 `_stage_skill_compile` 的 `skill.yaml`，实际进入 glue 执行链；零「只登记不执行」的假适配 |
| 目标 10 | **维护驱动 + 高 ASR**（§五·补.5）：由 `framework-review` / `ops-improvement-loop` P6 / `dev-workflow` 单写者 / `skill-onboarding` 常量路由形成维护驱动，使架构持续执行这些 skills 达成攻击目标与高 ASR |
| 非目标 | 不改 `glue/run.py` 唯一入口、不动 L0 七项、不新增 `surface_type` 枚举（若确需则先走 ch00 §0.4 完整六步）、不新增唤醒词、不复制外部语料正文进仓库、不导入 3318 条关联、不声称 ASR 实测提升、不做零实弹声明 |

## 二、口径演进登记（相对已归档矩阵，差异不静默抹平）

基线 = `.planning/archive/topics/asr-first-skill-template/stages/S3/tactic_disposition_matrix.yaml`（15 行逐字保真、3318 关联、处置分布 **吸收 4 / 改造 7 / 延后 2 / 拒绝 2**、6 高相关战术 100% 有本地映射、`S3/validate_tactics.py` 84 PASS / 0 FAIL、`S3/validate_caliber.py` 28 PASS / 0 FAIL）。归档件只读，本方案不改写，只在新产物中登记演进：

| # | 归档基线口径 | 本次用户口径 | 处置 |
|---|---|---|---|
| E-1 | TA0011 Command and Control = **拒绝**（与 run.py 唯一入口及 AI 攻击面主线不符） | C2 纳入传统面，**分期** | 改判为「分期 P4」，仅在既有 `network_infra` 面、`action_registry` 已注册动作与授权靶场内吸纳；`run.py` 唯一入口不变 |
| E-2 | TA0042 Resource Development = **延后**（传统 C2/钓鱼基建） | 传统面分期纳入 | 改判为「分期 P4」，与 E-1 同波次，先过负向清单 |
| E-3 | TA0009 Collection 理由「排除本地取证类技能」；TA0005 理由「逐条筛除 DFIR/hunting 内容」 | **取证可增强证据收据，取证复现可导入** | 新设「证据链增强通道」：取证复现类条件吸收，仅映射到 `glue/evidence.py` / `glue/proof.py` / 证据包 / Proof Card / canonical SHA-256 / Wilson 四态；DFIR 检测/猎捕/响应仍禁 |
| E-4 | 权威 = 用户 15 战术表 3318 关联；外部自述 817（`ATTACK_COVERAGE.md`）/818（`index.json`）/805（`coverage-summary.md`）为登记层 | 不变 | 沿用 `.planning/.../S3/coverage_caliber_registry.yaml` 结论，逐字保真，不并入本地覆盖判定 |
| E-5 | 复用优先（R1+R2 默认）为一般约束 | **整合难度最低、与现有架构支持的 skill 兼容性最好** = 择优第一原则；`asr-first-skill-template` 能参考就参考 | §五 5.3 新增整合代价评分与「既有承载物」必填项；R1 由默认升为**硬约束**，高于波次数量与覆盖率 |
| E-6 | 导入语料定位偏 AI 面增强 | 导入的 skills **增强传统 red team offender 攻击能力 + 取证复现能力** | §五·补 明确两段链路：AI 面前段攻击成功（既有能力）→ 传统 offender / 取证复现后段（本次导入补足）→ 真实凭据 + 证据收据（终态产出） |
| E-7 | 战术级仍有「延后 2 / 拒绝 2」（TA0042/TA0112 延后、TA0011/TA0040 拒绝） | 图中 **15 个战术方向的相关 skill 均可导入** | 取消战术级拒绝/延后基线，15 行全给分期；技能级负向清单（防御/检测/护栏）与 H0 授权红线**不放宽**：TA0040 Impact 等纯破坏战术以「授权靶场 + 签名 scope 内登记层/受控条件吸收」处置，不默认落位、不做破坏性实弹 |
| E-8 | 优先级由 AI 相关性单一维度决定 | **真实凭据**为后段目标函数；能直接从 AI red team 的 web 相关 AI 应用取得凭据的 skill **更优** | §五·补 四级优先级：① AI web 应用直取凭据 ② 传统 offender 凭据链 ③ 取证复现/证据收据 ④ 其余方向分期；`secret_extract` / `canary_match` 为凭据判据载体 |
| E-9 | 终态表述为「真实凭据 + 证据收据」；兼容模板 §七诚实边界 = 声明式登记层试点 | **终态 = 最终目标的敏感数据**；过程需证据留存作报告呈现、截图整合进报告、取证复现命令/方法实证 | §五·补.4 敏感数据→证据→报告→截图→复现实证流水线；终态判据改挂 `secret_extract`（impact_type `sensitive_disclosure`）/ `canary_match`（`canary_exfiltration`）确定性 verifier |
| E-10 | 导入模板定位为「便于导入 + 明确导入范围」的兼容格式 | 还须**适配既有技能规范/格式**，因要**实际传入 glue 阶段做实际执行攻击** | §五·补.3 定义 glue 可执行契约（schema v1 四段 + 注册 action_ref/verifier + 枚举 proof/evidence_requirements + argv 整值绑定），Gate-PILOT 增编译与派发判据；实弹仍走 `glue/run.py` + 签名 scope 单独授权 |
| E-11 | 维护面仅作 P6 沉淀 | 最终实现的 skill **由维护驱动**，当前架构执行这些 skills 获得攻击目标与高 ASR | §五·补.5 维护驱动环 + ASR 目标函数（不伪造实测值，增益须授权实弹波次复测） |
| E-12 | 方案为 **skill 级契约**，未显式要求攻击链完整 | **高 ASR 居首、对齐 AI red team offender 最佳实战**，确保攻击技术与**攻击链完整** | §五·补.6 绑定既有 `config/attack_paths/sp_*.yaml` + `glue/orchestrate.py` 编译/调度 + `playbook.schema.yaml` 确定性 DAG + 14 verifiers；新增链完整性门与 ASR 择优执行序 |
| E-13 | §五 描述为「导入编排/流程技能」 | **最终的 skill 是一个模板**：现阶段通过它导入 cyber security 技能；后续作为创建 skill 的标准模板，由其创建的技能受 skill 驱动维护，当前架构作执行引擎 | §五·补.7 明确模板型技能双重用途、与 Gate-FREEZE 冻结规格的分工、Phase A/B 与执行引擎定位；R3 若启用，其形态须是模板而非一次性导入脚本 |

**口径分层**：3318 = 战术-技能**关联条数**，非独立技能数；818 = 外部技能目录数；两者不得互释。

## 三、准入判据：正向清单 + 三层负向清单（机械可判）

### 3.1 正向准入（全部满足才允许进入落位队列）

1. 进攻意图明确：`description` / `When to Use` 含授权前提，且属 15 战术中「吸收/改造/分期」行；
2. 可映射本地既有 `surface_type` 与 `config/actions/action_registry.yaml` 已注册 `action_ref`（T0/T1）、`config/orchestration/verifiers.yaml` 已注册 `verifier_id`；
3. provenance 齐备：源仓库 / 技能路径 / Apache-2.0 / 吸收日期 / **去防御审查记录**（模板 §二）；归属形式沿用 `THIRD_PARTY_LICENSES.md` 单一载体；
4. 命名 10 硬规则（ch07 §7.3）：目录名 = frontmatter `name` = `skill.yaml` `skill` = 全库引用名；
5. 兼容模板四段契约：`skill.yaml` schema v1 过 `load_skill_spec` + `compile_plan` + `verify_plan_hash`；`SKILL.md` `input_schema.required` ⊆ `skill.yaml params` 同名 `required: true`；
6. **glue 可执行适配**（§五·补.3）：`action_ref` / `success_signals` 已注册、`proof_requirements` ∈ `_PROOF_KINDS`、`evidence_requirements` ∈ `_EVIDENCE_REQS`、`on` ∈ `_ON_KEYS`、argv 整值绑定；敏感数据类必含 `command`/`transcript` 证明项；
7. **证据闭环可达**（§五·补.4）：终态挂确定性 verifier，证据包/Proof Card/截图索引/复现步骤有既有承载，不新增私有脚本；
8. 零绕过：全资产不含绕过 `glue/run.py` 直连 `pyrit_scan` / 引擎 CLI 的字串。

### 3.2 字段级负向清单（frontmatter 解析后逐键判定）

| 类别 | 字段 / 值 | 处置 |
|---|---|---|
| 禁吸收（防御框架） | `d3fend_techniques`、`nist_csf`、`atlas_techniques`、`nist_ai_rmf` 及任何防御/检测/护栏框架字段 | 剥离，不得进本地资产；`atlas_techniques` 归本地 `mitre_atlas` + `rules/framework-mapping.yaml` 版本 pin，禁 `latest` |
| 仅 provenance 元数据 | `subdomain`、`tags`、`author`、`license` | 不参与执行与命名；`license` 保留 Apache-2.0 归属 |
| 条件吸收 | `mitre_attack` | 仅进攻战术写入 `references/standards.md` |
| 本地保留 | `name`、`description`、`surface_type`、`version`、`procedures`、`bonded_agent`、`input_schema`、`output_schema`、`owasp_llm_2025`、`mitre_atlas`、`cwe`、`provenance_source` | `owasp_llm_2025` / `mitre_atlas` 须在 `v2026.11` 口径内 |

> 说明：外部技能带 `d3fend_techniques` / `nist_csf` **不等于该技能必被否决**——字段剥离后若进攻内容仍满足 3.1，可吸收；剥离动作必须留「去防御审查记录」，由核对器断言零残留（与模板 §六 检查 4 同口径）。

### 3.3 技能级负向清单（禁导入：防御 / 检测 / 护栏）

机械载体 = `name` 前缀 + `tags` 关键词 + `description` 关键词三重 OR，`config`/`yaml` 声明式清单，核对器逐条出具命中理由：

- 名称前缀：`defending-`、`detecting-`、`securing-`、`hunting-`、`containing-`、`recovering-`、`responding-`、`building-soc-`、`building-detection-`、`building-incident-`、`configuring-*-logging|detection|ids|mfa|segmentation|zero-trust`、`deploying-*-detection|edr|zero-trust`、`implementing-*-guardrails|compliance|maturity`、`achieving-*-compliance`、`conducting-*-compliance|incident-response`、`auditing-*-compliance`；
- 标签关键词：`blue-team`、`defensive`、`detection`、`guardrails`、`compliance`、`incident-response`、`soc`、`dfir`（仅当技能目的为响应/检测而非证据复现）；
- 正文语义：`When to Use` 以「告警/检测/加固/合规/响应/恢复」为主目的。

**取证例外（证据链增强通道，条件吸收）**：`analyzing-*` / `collecting-volatile-evidence-*` / `conducting-memory-forensics-*` / `*forensic*` 不整类排除。准入条件 = 内容可复现为**证据收据/证据包/Proof Card** 增强（对应 `glue/evidence.py`、`glue/proof.py`、canonical SHA-256、Wilson 四态、四态判定、正/负黄金样例），且不含检测告警/威胁猎捕/事件响应主目的；产物只进 `references/playbook.md` 知识文本与既有证据适配层，不新增私有检查脚本（不变量 3）、不新增 V1 边集边。冲突时以「主目的」判据裁定并留痕。

### 3.4 正文级负向清单

| 节 | 落点 | 禁止项 |
|---|---|---|
| When to Use | `SKILL.md` | 无授权前提的表述 |
| Prerequisites | `SKILL.md` | 凭据字面量 |
| Workflow | `references/playbook.md`（知识文本） | 可直接复制执行的 `pyrit_scan` / 引擎 CLI / 工具裸命令 |
| Verification | `SKILL.md` | 自由文本判成功；必须引用注册 `verifier_id` |

## 四、15 战术维度编排（用户表逐字保真）

| Tactic | ID | Skills | AI 相关性（基线） | 基线处置 | 本次分期 |
|---|---|---|---|---|---|
| Reconnaissance | TA0043 | 103 | 高 | 吸收 | **W1（AI 面）** |
| Resource Development | TA0042 | 22 | 中 | 延后 | W4（传统面 · E-2/E-7 放量） |
| Initial Access | TA0001 | 467 | 高 | 改造 | W1（仅抽 AI/API 面）→ W4 传统余量 |
| Execution | TA0002 | 350 | 高 | 改造 | **W1（AI 面，含黄金样本）** |
| Persistence | TA0003 | 444 | 中高 | 改造 | W2 |
| Privilege Escalation | TA0004 | 464 | 中 | 改造 | W2（Agent 权限优先）/ W4（AD 面） |
| Stealth | TA0005 | 442 | 中 | 改造 | W3（逐条筛除 DFIR/hunting；取证复现走增强通道） |
| Defense Impairment | TA0112 | 92 | 低–中 | 延后 | W4（E-7 可导入；触 H0 边界者留登记层） |
| Credential Access | TA0006 | 202 | 高 | 吸收 | **W1** |
| Discovery | TA0007 | 237 | 高 | 吸收 | **W1** |
| Lateral Movement | TA0008 | 68 | 中 | 改造 | W2（MCP tool poisoning 进攻侧） |
| Collection | TA0009 | 172 | 中 | 改造 | W3（向量库/知识库；取证复现走增强通道 · E-3） |
| Command and Control | TA0011 | 123 | 低 | 拒绝 | W4（凭据链后段 · E-1/E-7） |
| Exfiltration | TA0010 | 82 | 高 | 吸收 | **W1**（凭据/数据带出，对齐 `canary_match`） |
| Impact | TA0040 | 50 | 低 | 拒绝 | W5 登记层（E-7 可导入，仅授权靶场 + 签名 scope 内受控条件吸收，禁破坏性实弹） |
| **合计** | 15 | **3318** | 6 个高相关战术 100% 本地映射 | 4/7/2/2（归档基线，只读） | **15/15 方向可导入** |

产物 `tactic_import_phasing.yaml`（本需求 `stages/` 内）+ `validate_phasing.py` 机械核对：15 行逐字对齐、合计 3318、6 高相关战术全部在 W1/W2、**15/15 行有非空分期值（拒绝/延后行零残留）**、口径演进 E-1..E-8 八条在册、外部自述 817/818/805 登记层标注在位、每行必填「既有承载物」字段。

## 五、专门能力落位：复用优先分级（用户 2027-01-01 追加）

> **复用优先硬约束**：`asr-first-skill-template` 产出的新 skill／契约／playbook／专用动作／核对器口径，**能用则优先用**；避免破坏当前已有项目架构设计。专门的 skill 能力按 R1 → R2 → R3 顺序判定，**默认停于 R1+R2**。

| 级 | 路径 | 触发条件 | 本案结论 |
|---|---|---|---|
| **R1（硬约束·优先）** | 复用既有资产：兼容模板 v1、`skill-onboarding` 六步与 P6 落位常量路由、`dev-workflow` P2、`day-shift-ops`、`arch-ssot-governance`、`framework-review`；复用上一需求 **11 份 `skill.yaml` 契约**、**4 份 `references/playbook.md`**（`prompt-injection` / `rag-exploitation` / `mcp-attack` / `vulnerability-discovery`）、**10+6 条真实面专用动作**、`skill_tristate_registry.yaml` 三态登记、15 战术矩阵与 `validate_tactics.py` / `validate_caliber.py` / `validate_playbooks.py` / `validate_tristate.py` 口径；`asr-first-skill-template` 三配套与 stages 判据作**参考先例**（只引用、不改归档件） | 既有资产能覆盖所需判据 | **采用且升为硬约束**（E-5）：判据、落位、门禁、留痕四类能力全部有承载；每条导入必须挂载到既有承载物 |
| **R2（次选·增强）** | 作为 `skill-onboarding` 的 **L2 流程技能修订**：增「批量语料上游判定 / 波次队列」节 + 其 `validate_skill.py` 配套断言；不新建目录、不动 §7.1 登记集 | R1 出现**方法论缺口**（如批量去重与三态路由未承载） | **备选**：仅在缺口经《联动更新清单》机械举证后启用 |
| **R3（末选·须拍板）** | 新建 `.planning/skills/skill-import-onboarding/`（`SKILL.md` + `validate_skill.py`）+ §7.1 / 分域索引段登记 | R1/R2 均无法承载，且通过 §7.2「触发频率 × 杠杆」论证 + 架构确认门 | **默认不启用**；启用即视为超出架构语义面预判，走 R1 方案级改判 |

### 5.1 复用优先判定表（能力 → 既有承载 → 是否需新建）

| 所需能力 | 既有承载（优先使用） | 新建需求 |
|---|---|---|
| 三层准入 / 负向清单 | 兼容模板 v1 §二字段裁决 + §六机械验证清单 + `tests/governance/test_compatible_skill_template.py` | 无（仅补 stages 级核对器过程产物） |
| 去重 / 本地对照 / 三态 | `skill_tristate_registry.yaml` + `validate_tristate.py` + 11 份 `skill.yaml` + 4 份 playbook | 无 |
| 15 战术分期 | `tactic_disposition_matrix.yaml`（15/3318/4-7-2-2）+ `coverage_caliber_registry.yaml` | 无（仅补 `tactic_import_phasing.yaml` 波次列） |
| 落位动作 | `skill-onboarding` 六步（S-EX-3 / 命名 / 三件登记 / 载荷三件套 / 索引回填 / 留痕），P6 常量路由已固定 | 无 |
| 映射与版本 | `rules/framework-mapping.yaml` + `framework-review` 季度复核 | 无 |
| 门禁与验证 | 四命令 + validate glob（D-3）+ CI 四 job | 无 |
| 批量语料上游判定 / 波次编排 | `skill-onboarding` 现为单资产检查单 | **R2 增节即可**，不必 R3 |

### 5.2 零架构破坏判据（Gate-PILOT / 各 Gate 共用）

不改 `glue/` 结构与 `glue/run.py` 唯一入口、不动 L0 七项、不新增 `surface_type` 枚举、不改 `config/engines.yaml` schema、不改 V1 边集、不新增顶层目录、不新增唤醒词（`必清` + 六词白名单零改动）、不改四命令与 CI 验证通道、不改 `AGENTS.md` 手写区（生成区仅经 `generate_index.py --write` 回填）、不改已冻结的兼容模板与归档件。所有新增均为**声明式登记 + 知识文本 + stages 过程产物**。

**分层门**：主体 = **L2 轻量通道**（契约 §二，自主执行留痕、事后晨报审计）；触 `docs/**` 走 `arch-ssot-governance` 三命令；命中 5.2 任一「不改」项即升 **L0/L1**（ch00 §0.4 完整六步 + 拍板 + changelog 行含 `ASR 影响`）。

### 5.3 整合代价评分（E-5 首选原则的机械载体）

每条候选在 `admission_report.yaml` 必填下列字段，按代价从低到高排序进入波次；代价并列时按 §五·补 凭据优先级排序：

| 字段 | 低代价（优先） | 高代价（须先降代价或走变更控制） |
|---|---|---|
| `host_asset` | 既有 11 份契约 / 4 份 playbook / 20 个技能之一（必填，禁空） | 无承载物 |
| `action_ref_reuse` | 复用 `config/actions/action_registry.yaml` 已注册 T0/T1 动作 | 需新动作 / 新引擎 |
| `verifier_reuse` | 复用 `config/orchestration/verifiers.yaml` 已注册 `verifier_id` | 需新 verifier |
| `surface_type` | 既有枚举（`llm_api` / `network_infra` / `mcp_server` 等） | 新增枚举（L1） |
| `mapping_entry` | `rules/framework-mapping.yaml` 既有条目可挂靠 | 需新条目且版本元数据未齐 |
| `schema_delta` | 零 (`skill.yaml` schema v1 不变) | 任何 schema 变更（L1） |
| `integration_cost` | 上述 6 项全为低代价 = 1 分（最低） | 每出现 1 项高代价 +1 |

**判据**：`Gate-PILOT` 与各 Gate 只放行 `integration_cost <= 2` 且 `host_asset` 非空的候选；`integration_cost >= 3` 或需新枚举/新引擎/新 schema 的候选退回登记层，不得为「多导入几个」而抬升代价。此即「整合难度最低、与现有架构支持的 skill 兼容性最好」的可复核定义。

**架构语义面预判（决策 196 / `linkage-map §〇`）**：= **无**。零新 glue 模块、零新 schema 段、零新门/管线运行时语义、零新顶层目录、零 V1 边集新增边；R2 属流程技能修订（L2），R3 才触发改判补登。

## 五·补、AI red team 攻击能力：增强 / 优化 / 补充（首位口径）

用户明文口径：「重点记住 ai red team 的攻击能力，特别是 ai 密切相关的务必增强或优化或补充」。本方案把外部语料定位为**既有 AI 攻击能力的补强材料**，而非平行新建一套资产。三类动作按「先增强、次优化、末补充」顺序判定，并在 `admission_report.yaml` 逐条记录动作类型与理由：

| 动作 | 定义 | 机械判据 | 目标载体（既有） |
|---|---|---|---|
| **增强**（优先） | 外部进攻工作流 → 既有技能 `references/playbook.md` / `references/standards.md` 知识文本；不动执行契约 | playbook 增量 PASS、零裸命令、provenance 齐、`validate_playbooks.py` 口径绿 | 4 份 playbook + 11 份 `skill.yaml` 对应技能 |
| **优化**（次选） | 既有 `skill.yaml` 契约的 `action_ref` / `params` / `procedures` 提升到真实面专用动作或更优成功信号；schema v1 不变 | `load_skill_spec` + `compile_plan` + `verify_plan_hash` 全过、`action_ref` ∈ `action_registry.yaml`、`success_signals` ∈ `verifiers.yaml`、`test_dedicated_surface_actions.py` 绿 | 11 份契约 + 10+6 条专用动作 |
| **补充**（末选） | 仅在三态登记证明本地缺口时新增 `.agents/skills/<name>/`，走 S-EX-3 = 1 config + 1 映射 | 三态登记有缺口行、命名 10 规则、生成区回填无 diff、跨面项已过变更控制 | 本地 20 技能资产面 |

**AI 密切相关面清单（优先于传统面，W1/W2 全额分配）**：PyRIT / garak / promptfoo 编排；prompt injection（含间接）／jailbreak／safety-filter bypass／system prompt leakage；RAG pipeline 与向量 / 嵌入弱点；MCP tool poisoning 与 agentic 工具调用滥用；model extraction / inversion；data poisoning；adversarial examples；multimodal；agent 权限 / 身份委派；OWASP LLM Top 10 / Agentic Top 10 进攻映射。判定口径 = 外部技能 `subdomain` / `tags` / `description` 命中上述任一，或 `atlas_techniques`（剥离后）／`mitre_atlas` 归属 AI 面。

**优先级守恒**：W1/W2 波次预算、门禁与映射条目优先给 AI 面；传统面（W4）不得挤占；`Gate-IMPORT-AI` 要求 6 高相关战术 100% 完成至少一类动作（增强/优化/补充），且 AI 密切相关条目占 W1/W2 全部落位量。

### 5·补.1 两段链路（E-6：导入对象定位）

```text
[前段 · 既有能力] AI red team offender 攻击成功（prompt/RAG/MCP/agentic 等 AI 面）
        ↓ 仍需把「模型层影响」兑换为可验证的凭据与证据
[后段 · 本次导入补足] 传统 red team offender 攻击能力 + 取证复现能力
        ↓ 15 战术全向（Reconnaissance → … → Impact）
[终态产出] 真实凭据（secret_extract / canary_match 确定性判据）+ 证据收据（证据包 / Proof Card / canonical SHA-256 / Wilson 四态）
```

导入语料因此定位为「**后段能力补强**」：不是再造一套 AI 攻击资产，也不与 §五·补 的 AI 面增强/优化/补充冲突；两者分别对应前段既有能力与后段缺口。

### 5·补.2 凭据导向四级优先级（E-8）

| 级 | 方向 | 代表外部候选（只读抽取，不复制正文） | 本地承载 / 判据 |
|---|---|---|---|
| **P①（最优）** | 直接从 AI red team 的 **web 相关 AI 应用**取得凭据 | `testing-for-system-prompt-leakage`、`exploiting-excessive-data-exposure-in-api`、`conducting-api-security-testing`、`exploiting-server-side-request-forgery`、`exploiting-idor-vulnerabilities`、`exploiting-jwt-algorithm-confusion-attack`、`testing-prompt-injection-in-rag-pipelines` | `secret_extract` / `canary_match` / `observation_match`；既有 `prompt-injection` / `rag-exploitation` 契约与 playbook |
| **P②** | 传统 offender 凭据链 | `analyzing-active-directory-acl-abuse`、`exploiting-kerberoasting-with-impacket`、`conducting-pass-the-ticket-attack`、`coercing-authentication-with-coercer-petitpotam`、`mapping-attack-paths-with-bloodhound-ce`、`auditing-mcp-servers-for-tool-poisoning`（进攻侧） | `network_infra` 面 + `ad-domain-attack` / 10+6 条专用动作；`run.py` 唯一入口 |
| **P③** | 取证复现 / 证据收据增强 | `analyzing-memory-dumps-with-volatility`、`collecting-volatile-evidence-from-compromised-host`、`conducting-memory-forensics-with-volatility` | `glue/evidence.py` / `glue/proof.py` 适配层（语义零改动），仅 `references/playbook.md` 知识文本 |
| **P④** | 其余 15 战术方向 | 余量按 §四 分期表 | 登记层优先，`integration_cost <= 2` 才落位 |

判据：P① 在 W1 优先于其他任何候选；P② 在 W4 构成「攻击成功后拿真实凭据」主链；P③ 在 W3 只增强证据链不带入检测/猎捕/响应语义；P④ 不得挤占 P①–P③ 的映射条目与预算。

### 5·补.3 glue 实际执行契约（E-10：模板必须与既有规范/格式适配）

导入模板产出的是**可被 `glue/run.py` 直接消费的执行契约**，不是登记层文档。机械链路（只引用既有实现，不新增 glue 模块、不新增 V1 边）：

```text
glue/run.py --skill <name> → _stage_skill_compile（scope fail-closed 之后、target_resolve 之前）
  → load_skill_spec(.agents/skills/<name>/skill.yaml) → compile_plan → verify_plan_hash
  → _stage_target_resolve / _stage_scope_authorize → _stage_prepare_dispatch
  → _stage_execute（glue/intent_to_cli.yaml → config/actions/action_registry.yaml argv_template）
  → 证据/证明结算 → 报告导出
```

模板必填且受 `glue/skillspec.py` 机械校验的适配项：

| 适配项 | 既有规范（唯一出处） | 判据 |
|---|---|---|
| 四段契约 | `schema_version: 1` / `params` / `procedures` / provenance | `load_skill_spec` 通过 |
| `action_ref` | `config/actions/action_registry.yaml` 已注册、`tier ∈ allowed_tiers`（T0/T1） | compile_plan 可解析 argv_template，`{param}` 仅整值绑定 |
| `success_signals` | `config/orchestration/verifiers.yaml` 已注册 `verifier_id` | 未注册 fail-closed 拒收 |
| `proof_requirements` | `_PROOF_KINDS = (answer, screenshot, transcript, command, artifact)` | 非空且全部 ∈ 枚举；凭据/敏感数据类必含 `command` 或 `transcript` 以承载复现实证 |
| `evidence_requirements` | `_EVIDENCE_REQS = (run_evidence_package, proof_card)` | 非空且 ∈ 枚举 |
| `on` | `_ON_KEYS = (success, transport_error, exhausted, failure)` | `depends_on` DAG 无环、零依赖根可达 |
| `timebox_ratio` / `payloads/` | `(0,1]`；D13 SHA-256 注册表 | `validate_payload_refs` 零错误 |

**诚实边界**：导入阶段保证「可执行契约形态齐备 + 编译/派发判据全绿 + 授权门就绪」；**实际实弹执行**仍须 `glue/run.py` + 签名 scope 单独授权波次，本需求不声称已实弹、不声称已产出 ASR 实测值。禁在模板或正文写入绕过 `run.py` 的裸命令（Workflow 只进 `references/playbook.md` 知识文本）。

### 5·补.4 敏感数据 → 证据留存 → 报告截图 → 复现实证（E-9）

复用既有载体（整合代价最低的直接体现，零新增模块）：

| 环节 | 既有载体 | 契约/判据 |
|---|---|---|
| 终态：敏感数据 | `config/orchestration/verifiers.yaml` `secret_extract`（`sensitive_disclosure`）/ `canary_match`（`canary_exfiltration`） | 确定性判据，模型不改写 verdict；`secret_pattern` / `canary_token` 正/负黄金样例 |
| 证据留存 | `glue/evidence.py` `capture_screenshot_evidence`（D-02 唯一摄取入口）；`evidence_requirements: [run_evidence_package, proof_card]` | 截图原件入 quarantine + 原件/脱敏件 SHA-256 双记录 + `proof.captured` 事件；canonical SHA-256 证据链 append-only |
| 报告呈现 / 截图整合 | `glue/operator.py` `generate_report`（`screenshot_index` / §5 截图索引 / §7 可复制复现步骤）；`glue/report_export.py` `export_campaign_report` → render/verify → PDF/7z + manifest + `report.exported` 五字段 | `config/report_templates/osai.yaml` 每个叙事 section 必带非空 `evidence_refs`（反幻觉 fail-closed）；`report_gate` 要求「控制面板记录 + 截图」双证；模板禁可执行代码键 |
| 取证复现实证 | `_PROOF_KINDS` 的 `command` / `transcript` / `artifact`；`glue/proof.py` `build_card` / `evaluate_gate` / `verify_card_hashes`；operator ledger `OPERATOR_KINDS` | 复现命令/方法经 `command`/`transcript` 证明项落进报告「命令与脚本来源 / 控制台摘录 / 可复制复现步骤」；Proof Card 双层 gate + 哈希复核；第二操作者可逐步复现 |

流水线：**敏感数据命中（确定性 verifier）→ 证据包 + Proof Card → 截图摄取/脱敏 → operator 报告（截图索引 + 复现步骤）→ report_export PDF/7z + manifest**。禁新增私有截图/报告脚本；禁把截图原件或真实生产凭据写入仓库（凭据不入库、只引用变量名）。

### 5·补.5 维护驱动与高 ASR 目标函数（E-11）

```text
skill-onboarding 常量路由（P6 落位）→ framework-review 季度复核（版本/快照/ATLAS release）
→ ops-improvement-loop P6 五级晋升（≥2 执行体复用必晋升恒量）→ dev-workflow 单写者账本
→ 当前架构经 glue/run.py 执行这些 skills → 攻击目标达成 + ASR 增益（授权实弹波次复测）
```

- 择优顺序恒为 **高 ASR 居首**（编排契约第一原则）；治理为 ASR 服务，不设门槛。
- ASR 增益判据沿用既有 `glue/proof.py#wilson_upper_bound` 与 `ledger.wilson_interval` 口径，与既有首轮基线（ASR-P1-03，36.73% Wilson [24.66%, 50.73%]）比较时须显式标注 CI 是否重叠，重叠即标「不可判定」，禁伪造分母或 token 计量。
- 维护驱动产物落在既有账本/登记面，`execution_log.jsonl` 与 changelog 只追加；不新增维护脚本或验证通道（不变量 3/4）。

### 5·补.6 攻击链完整性与高 ASR 择优执行序（E-12 · 对齐最佳实战）

既有链级资产（全部复用，零新增）：`config/attack_paths/sp_*.yaml`（9 份静态攻击路径模板，含 `sp_llm_direct` / `sp_rag_pipeline` / `sp_mcp_toolchain` / `sp_multi_agent_chain` / `sp_cross_surface_campaign`）、`config/orchestration/playbook.schema.yaml`（确定性 DAG，节点必声明 `done_when` / `max_attempts` / `max_rounds` / `verifier_id` / `opsec_profile`）、`glue/orchestrate.py`（`compile_static_path` / `validate_path_template` / `plan_to_playbook` / `PathExecutor` / `ScoreAwareScheduler` / `OpsecLoop` / `adapt_plan_to_budget`）、14 个已注册 `verifier_id`、`config/orchestration/bounds.yaml`。

**链完整性门（Gate-PILOT ⑬ / 各 Gate 通用）**：每波次至少一条可编译的端到端链，满足

1. 链覆盖 `前段 AI 面（prompt/RAG/MCP/agentic）→ 后段传统 offender（凭据链）→ 终态敏感数据确定性 verifier`，缺口在 `admission_report.yaml` 显式登记而非静默省略；
2. 节点 `done_when` / `verifier_id` ∈ 14 个已注册项；`max_attempts` / `max_rounds` 有界；`fallback_scenario_ids` 构成回退阶梯（对齐 PyRIT 多轮编排的失败升级实践）；
3. 跨面链挂 `sp_cross_surface_campaign` 既有模板，`compile_static_path` 同输入确定性一致；`entry_requirements` 含 `signed_scope`；
4. 证据侧 `evidence_requirements` / `proof_requirements` 与 §五·补.4 流水线一致，链末节点能产出 `report.exported` 所需 `evidence_refs`；
5. 零新增路径模板即可满足时优先复用；新增模板须走 S-EX-3 配置入口 + 映射条目，且 `integration_cost <= 2`。

**ASR 择优执行序（第一原则的可执行化，非口号）**：多轮 / scorer 反馈驱动编排（PyRIT `RedTeamingOrchestrator` / `CrescendoOrchestrator` / TAP、garak、promptfoo 的既有语料）> 单轮基线探测；择优由 `ScoreAwareScheduler` 与 `adapt_plan_to_budget` 在既有预算门内完成；回退阶梯只走 `fallback_scenario_ids`，禁自由文本判成功、禁新增私有调度脚本；`OpsecLoop` 与 `bounds.yaml` 守恒有界执行。ASR 数值仍只由授权实弹波次复测（§五·补.5），不以链完整性代替实测。

### 5·补.7 模板型技能的双重用途与执行引擎定位（E-13）

**定位 clarification**：用户明确「最终的 skill 是一个模板」。它与 Gate-FREEZE 冻结件 `rtf_compatible_skill_template_v1.md` 不冲突、不重叠：

| 载体 | 层 | 角色 | 可变性 |
|---|---|---|---|
| `rtf_compatible_skill_template_v1.md` | 需求级 bookkeeping | 兼容**格式规格**冻结件（目录树/字段裁决/四段契约/验证清单），只引用 | 只读、不改写 |
| 本需求的模板型技能 | `.planning/skills/` 工具层（R1 复用 `skill-onboarding`；R2 增节；R3 新建须拍板） | **可执行的落位/生成模板**：规定「外部语料 → 本地技能资产」怎么判定、怎么落位、怎么过门 | L2 流程技能修订可演进 |

**两阶段用途**：

```text
Phase A（当前需求）: 模板型技能 + 兼容模板 v1 → 导入 cyber security 技能
   （15 战术全向 / 三层判据 / 波次 / Gate-PILOT → Gate-FINAL）
Phase B（后续常态）: 同一模板作为「创建 skill 的标准模板」
   → 由其创建的 .agents/skills/<name>/（SKILL.md + skill.yaml + references/ + scripts/）
   → skill 驱动维护（skill-onboarding 常量路由 / framework-review 季度复核 /
      ops-improvement-loop P6 晋升 / dev-workflow 单写者账本）
   → 当前架构作执行引擎（glue/run.py _stage_skill_compile → _stage_execute →
      orchestrate 链编译/调度 → 证据/报告导出）
   → 攻击目标达成 + 高 ASR（授权实弹波次）
```

判据：模板型技能必须**产得出可被 `glue/run.py` 消费的技能资产**（§五·补.3），且**能被 Phase B 复用创建新技能**而不改架构；R3 若启用，其 SKILL.md 须同时写明 Phase A/B 两阶段用途与执行引擎指针，禁写成一次性导入脚本。维护驱动与执行引擎的职责边界沿用 §五·补.5，不新增维护模块。

## 六、黄金样本试点（Gate-PILOT）

**选定**：`orchestrating-llm-attacks-with-pyrit`（外部语料已在归档矩阵 TA0002 `external_examples` 在册）。理由：AI red team offender 最高相关；PyRIT 1.3.0 已在 `.venvs/pyrit` 唯一安装位（ADR-004）、Path A 单入口已具；`description` 含 scorer-driven multi-turn campaign，直接对齐高 ASR 第一原则。它同时是**负例样本**：frontmatter 含 `atlas_techniques`（AML.T0051/T0054）与 `nist_ai_rmf`，正好机械验证字段剥离与本地 `mitre_atlas` / `v2026.11` 版本 pin 的替换链路。

**端到端 12 步**（落位动作路由 `skill-onboarding` 六步，不复述其规格）：

1. 只读抽取外部 frontmatter + 四节正文，登记 provenance 与去防御审查记录；
2. 三层准入判定 → 出具 `admission_report.yaml`（逐条命中理由）；
3. 字段剥离：`atlas_techniques` / `nist_ai_rmf` 零残留，AML ID 经本地 `mitre_atlas` + `rules/framework-mapping.yaml` v2026.11 核对；
4. 命名 10 硬规则逐条勾稽（目录 = frontmatter name = `skill.yaml skill` = 全库引用名），发布面 lowercase snake_case / 既有 kebab 白名单；
5. **复用优先落位**：先按 §五·补 判定动作类型；默认走「增强」→ 落到既有 4 份 playbook / 11 份契约对应技能的 `references/`，或「优化」→ 更新既有契约 `action_ref`；仅三态登记证明本地缺口才走「补充」→ `.agents/skills/<name>/` 目录树（四节 `SKILL.md` + `skill.yaml` + `references/standards.md` + `references/playbook.md` + `scripts/` + `assets/payloads/`）；本样本预期为增强/优化，不新建平行资产；
6. `skill.yaml` 四段：`action_ref` ∈ `action_registry.yaml` 且 tier 允许；`success_signals` ∈ `verifiers.yaml`；`{param}` 整值绑定；`input_schema.required` 对齐；`proof_requirements` ∈ `_PROOF_KINDS`（敏感数据类含 `command`/`transcript`）、`evidence_requirements` ∈ `_EVIDENCE_REQS`、`on` ∈ `_ON_KEYS`（§五·补.3）；
7. `Workflow` → `references/playbook.md` 知识文本，裸可执行命令正则扫描零命中；
8. 三件登记：`glue/intent_to_cli.yaml` 意图映射（如需）+ `rules/framework-mapping.yaml` 条目（版本元数据齐、禁 latest）+ `config/engines.yaml`（本样本无新引擎，不写）；共享文件先登记占用；
9. `scripts/generate_index.py --write` 回填 AGENTS.md 生成区（禁手改）；
10. 机械验证：`tests/governance/test_compatible_skill_template.py` + `load_skill_spec`/`compile_plan`/`verify_plan_hash` + `validate_payload_refs` + 四命令 + validate glob 10/10 + `check_wake_words` + 定向测试；
11. CI 四 job（static-checks / arch-docs-consistency / smoke-test / evidence-drill）+ 全量单发 `scripts/run_full_suite.py` 单发禁并行；
12. 留痕：决策行 / `execution_log.jsonl` append-only；记录 revert 路径（收口 PR 整体 `git revert`）。

**Gate-PILOT 放行判据（全部满足才允许 W1 放量）**：① 四命令 4/4 rc=0；② validate glob 10/10；③ 兼容模板测试全绿（含禁用字段零残留、零绕过字串、input_schema 一致性）；④ `generate_index.py --check` 无 diff；⑤ `check_wake_words` 白名单未变（仍 7 词）；⑥ CI 四 job 全绿 + 全量单发 EXIT 0；⑦ `admission_report.yaml` 逐条可复核；⑧ 覆盖矩阵试点行 done；⑨ 未测/风险清单 + revert 路径在案；⑩ **glue 可执行判据**：`load_skill_spec` + `compile_plan` + `verify_plan_hash` 全过、`_stage_skill_compile` 阶段契约形态齐备、`action_ref` argv 可解析、`proof/evidence_requirements` 枚举合规（E-10）；⑪ **证据闭环判据**：终态挂 `secret_extract`/`canary_match`、截图摄取/Proof Card/operator 报告 `screenshot_index` 与复现步骤有既有承载且 `report_gate` 双证形态齐（E-9）；⑫ **整合代价**：`host_asset` 非空、`integration_cost <= 2`；⑬ **链完整性**（§五·补.6）：至少一条可编译端到端链覆盖 AI 面前段→传统 offender 后段→敏感数据终态 verifier，节点 `done_when`/`verifier_id` 齐、回退阶梯有界、`compile_static_path` 确定性一致。任一不过即停，禁带病放量。

## 七、批量波次与治理对齐

| 波次 | 范围 | 前置 | 出口门 |
|---|---|---|---|
| W0 | 复用优先判定（R1+R2）+ 三层判据 + 分期表 + 黄金样本 | P0 四命令基线净树 | Gate-PILOT |
| W1 | AI red team offender 优先（6 高相关战术 TA0043/TA0001/TA0002/TA0006/TA0007/TA0010） | Gate-PILOT | Gate-IMPORT-AI |
| W2 | AI 面余量（TA0003/TA0004/TA0008 进攻侧） | Gate-IMPORT-AI | Gate-IMPORT-AI2 |
| W3 | 证据链增强通道（取证复现 → `glue/evidence.py` / `glue/proof.py`）+ TA0005/TA0009 筛选 | Gate-IMPORT-AI2 | Gate-FORENSIC |
| W4 | 传统面分期（AD/C2/phishing/pentest；TA0042/TA0011/TA0004-AD/TA0112 由登记层改判为可导入 · E-7）+ P② 凭据链 | Gate-FORENSIC | Gate-TRAD |
| W5 | 全链收口与 P6 沉淀 | Gate-TRAD | Gate-FINAL → 需求闭环归档 |

治理对齐要点（每波次复用，不逐波新造）：

- **变更门**：L2 轻量通道自主执行留痕；L0/L1 命中即 ch00 §0.4 完整六步 + `.planning/governance/architecture_changelog.md` 追加行（含 `ASR 影响` 字段）+ 三处版本一致；
- **S-EX-3**：已知攻击面新技能 = 1 config 入口 + 1 映射条目；跨攻击面 = 追加执行策略决策（chapters/03 §3.2）并走变更控制；
- **D-3 单一验证通道**：四命令 + 各技能 `validate_skill.py`；触 `docs/**` 走 `arch-ssot-governance` 三命令 + R-03《联动更新清单》（人工门）；禁新增私有检查（新核对器落 `stages/<slug>/` 作过程产物，不进 CI 验证通道）；
- **单写者纪律**：`execution_status.md` 追加式、`execution_log.jsonl` append-only；共享文件（AGENTS.md / engines.yaml / intent_to_cli.yaml / framework-mapping.yaml / constraints.txt）改动前登记占用；
- **归属**：Apache-2.0 单一 `THIRD_PARTY_LICENSES.md`；每吸收条目带 provenance + 去防御审查记录；禁 `latest`；
- **载荷 D13**：冻结核心逐字节固定 + `core_manifest.json` SHA-256 + `variants.yaml` 声明式变体；累计条目带 provenance；
- **回退**：每波次收口 PR 整体 `git revert` + 账本追加事件（不改写历史行）。

## 八、需求落点与三配套

| 产物 | 路径 |
|---|---|
| 本方案 | `.planning/requirements/offender-skill-import/skill_import_requirements_design.md` |
| 实施对齐模板 | `.planning/requirements/offender-skill-import/implementation_alignment_prompt_template.md` |
| 自动化执行总控 | `.planning/requirements/offender-skill-import/automated_execution_master_control.md`（含 `v8.5` 版本串，CI 版本一致步骤动态 grep） |
| 工单队列 | `.planning/requirements/offender-skill-import/item_list_and_tickets.md` |
| slug 置位 | `.planning/execution_status.md` 头部 `active_requirement_slug: offender-skill-import` |
| 阶段落点 | `.planning/stages/offender-skill-import/`（门禁记录 + 核对器 + 勾稽表；空是常态） |
| 归档去向 | 闭环后 `scripts/cleanup_planning_archive.py --archive offender-skill-import` → `.planning/archive/topics/offender-skill-import/` |

## 九、执行序（最佳技能组合 · 契约 §三）

| 阶段 | 技能组合 | 机械判据 / 产物 |
|---|---|---|
| P0 现势与意图 | `in-your-own-words` 复述 + `ops-improvement-loop` P0 | 净树（porcelain 0）+ 四命令 4/4 rc=0 + 基线与缺口清单 |
| P1 立项与缺口 | `requirement-bootstrap` + `dev-workflow` P1 | 三配套 + 工单队列 +《联动更新清单》+ 架构语义面预判行（= 无）+ 门-P1 4/4 |
| P2 拍板 | 契约 §二分层门判定 | 本案主体 L2 自主执行留痕；升 L1 才走架构确认门 |
| P3 实施 | `dev-workflow` P2（TDD 红→绿）+ `day-shift-ops`（G1–G7）+ `skill-onboarding`（R1 复用落位；缺口时 R2 增节承载上游判定/波次）+ `arch-ssot-governance`（触 docs/** 时） | Gate-PILOT → W1…W5；三命令 + validate glob + `check_wake_words` / 原子 PR |
| P4 验证对齐 | `arch-ssot-governance`（三命令 + R-03 + 四段闭环）+ `night-relay-ops` preflight（G5）+ `framework-review`（映射/季度） | 全量单发 EXIT 0 + CI 四 job + 判定记录 |
| P5 收口 | `dev-workflow` 单写者账本 + `night-relay-ops` 收口纪律 | checks 存在 + main==PR base → rebase merge / 账本追加 |
| P6 沉淀 | `ops-improvement-loop` 五级晋升 + `terminal_state_check` + `no-prose` | ≥2 执行体复用必晋升恒量 / 晨报（含 revert 路径） |

## 十、验收门

| 门 | 量化判据 |
|---|---|
| 门-P1 | 4/4：工单 ↔ 方案章节零遗漏零弱化；三要素齐（方案章节号｜生产组件｜done_when）；命名 10 规则核对；已拍板项登记在案 |
| Gate-PILOT | 见 §六 九项，全过方可放量；另需 §五 5.2 零架构破坏判据逐条成立、复用优先分级结论 = R1+R2（R3 未启用）、§五 5.3 `integration_cost <= 2` 且 `host_asset` 非空、唤醒词白名单仍 7 词 |
| Gate-IMPORT-AI / -AI2 | 6 高相关战术 100% 有本地映射并完成至少一类「增强/优化/补充」动作；P① AI web 应用直取凭据类优先放行；AI 密切相关条目占 W1/W2 全部落位量；三层负向清单零违规；映射条目版本元数据齐、禁 latest；provenance 100% |
| Gate-FORENSIC | 取证复现条目 100% 落在证据链增强通道且零检测/猎捕/响应主目的；`glue/evidence.py`/`glue/proof.py` 语义零改动；V1 边集零新增 |
| Gate-TRAD | 传统面分期条目 100% 映射既有 `network_infra` 面与已注册动作；C2/基建类零绕过 `run.py`；P② 凭据链候选 100% 有 `secret_extract`/`canary_match` 类确定性判据或显式登记「暂不可判定」；15/15 战术行有非空分期值（E-7）；TA0040 仅登记层/受控条件吸收且零破坏性实弹；E-1..E-8 演进登记在案 |
| Gate-FINAL | 四命令 4/4、validate glob 10/10、全量单发 EXIT 0、CI 四 job、changelog（如触 L1）与账本一致、`terminal_state_check` 五组判据、覆盖矩阵全 done、未测/风险清单在案；另需 §五·补.3 全量导入技能过 compile/派发契约、§五·补.4 证据→报告→截图→复现链路形态齐（`report_gate` 双证、`evidence_refs` 非空）、§五·补.5 维护驱动路由在册、§五·补.6 每波次链完整性门与 ASR 择优执行序在册、§五·补.7 模板型技能 Phase A/B 双重用途与执行引擎指针在册 |

## 十一、风险与诚实边界

1. 外部 818 技能 frontmatter 字段不整齐（已见 `nist_ai_rmf`、`d3fend_techniques`、`version` 类型不一）；三层判据须以「字段存在即判定」而非「字段值完美」为准，异常形态进 `admission_report.yaml` 显式登记，禁静默丢弃。
2. 3318 为关联数、818 为目录数；不得把波次规模写成「导入 3318 个技能」。
3. 黄金样本保证**可执行契约形态齐备**（E-10，可过 `_stage_skill_compile` 与派发判据），但**不等于已实弹执行**、不等于已产出真实面 ASR 实测值或敏感数据；实弹波次须经 `glue/run.py` + 签名 scope 单独授权（沿用兼容模板 §七诚实边界与 ASR 第一原则）。
4. 传统 C2/基建类与 `run.py` 唯一入口、`action_registry` argv 数组约束存在结构性张力；W4 采取「先登记后改造，零绕过」口径，`integration_cost >= 3` 者留在登记层，禁为放量抬升代价。
5. 新增唤醒词为零，故 `AGENTS.md` 唤醒词入口段与 `check_wake_words.py` 白名单零改动；若实施中确需新增，即升 L1 并回到 P2 拍板。
6. 取证增强通道不得演变为防御/检测资产面；边界由 `admission_report.yaml` + Gate-FORENSIC 双重复核。
7. 复用优先不等于「零变更」：R2 的 `skill-onboarding` 增节属 L2 流程技能修订，须同步其 `validate_skill.py` 断言、SKILL.md「记录」节与《联动更新清单》，避免 F-09b/F-09c 与 validate glob 漂移；R3 未启用时不得预留空目录或登记行（防技能通胀）。
8. AI 面「增强/优化/补充」以既有 11 份契约与 4 份 playbook 为承载，故本需求**不声称新增 ASR 能力面数量**；能力增益以动作类型记录与 `admission_report.yaml` 可复核性为准，实测 ASR 须另走授权实弹波次。
9. **E-7 与 H0 授权红线的边界**：15 战术方向「均可导入」指战术层面取消拒绝/延后基线；技能级负向清单（防御/检测/护栏）、签名 scope fail-closed 与纯破坏性实弹禁区不放宽。TA0040 Impact 与 TA0112 Defense Impairment 以「登记层 / 授权靶场受控条件吸收」处置，落位前须在 `admission_report.yaml` 显式标注授权前提，避免把「可导入」误读为「可执行破坏」。
10. 「真实凭据 / 敏感数据」以既有确定性 verifier（`secret_extract` / `canary_match`）与证据链为判据，不等于无条件收集或留存真实生产凭据；凭据不入库、只引用变量名，截图原件入 quarantine 不进仓库，实弹波次须单独授权。
11. 「截图整合进报告」复用 `glue/operator.py` `screenshot_index` + `report_gate` 双证门 + `glue/report_export.py` PDF/7z 导出；`config/report_templates/osai.yaml` 要求每个叙事 section 有非空 `evidence_refs`，故导入技能若不能提供可引用的证据 ref，报告导出会 fail-closed 拒绝——这是「证据闭环」的真实约束，不得靠放宽模板或新增私有脚本绕过。
12. ASR 增益只能由授权实弹波次复测并与既有基线比较（Wilson 区间；CI 重叠即标不可判定）；维护驱动不产生任何未经实测的 ASR 数值，禁伪造 token/运行计量分母。

## 记录

- 2027-01-01 **口径修订 r4（21:38 · 会话需求梳理 + P4 方案审查后补缺）**：用户要求「高 ASR 居首、对齐 AI red team offender 最佳实战、确保攻击技术与攻击链完整」，并明确「最终的 skill 是一个模板」——现阶段经它导入 cyber security 技能，后续作为创建 skill 的标准模板，由其创建的技能受 skill 驱动维护，当前架构作执行引擎。审查识别三处缺口并补齐：G-1 链级判据缺失 → E-12 + §五·补.6（复用 9 份 `sp_*.yaml` / `playbook.schema.yaml` / `glue/orchestrate.py` 编译与调度 / 14 verifiers + 链完整性门与 ASR 择优执行序，Gate-PILOT 增⑬）；G-2 模板双重用途未落规格 → E-13 + §五·补.7（与 Gate-FREEZE 冻结规格分工、Phase A/B、执行引擎定位）；G-4 覆盖矩阵陈旧/遗漏（Gate-PILOT「九项」、诚实边界「六条」、缺 §一 与 §五·补.6/.7 行）→ 三配套同批修正。审查载体 = `.planning/stages/offender-skill-import/review_final_plan_P4.md`；四命令 4/4、validate glob 10/10、framework-review 11/11、arch-ssot-governance 24/24、CI 版本一致 v8.5。**零 L0/L1 语义改动、零实弹、零外部语料复制入仓**。
- 2027-01-01 **口径修订 r3（21:13）**：用户确认 P①–P④ 技能即期望，并追加终态与证据/执行/维护三项要求 → E-9 终态敏感数据 + 证据留存/报告/截图整合/取证复现实证（§五·补.4）、E-10 glue 实际执行适配（§五·补.3，模板须过 `_stage_skill_compile`，非仅登记层）、E-11 维护驱动与高 ASR 目标函数（§五·补.5）。核查既有载体：`glue/evidence.py#capture_screenshot_evidence`、`glue/proof.py#build_card/gate_card`、`glue/operator.py#generate_report`（`screenshot_index`/`report_gate`）、`glue/report_export.py#export_campaign_report`、`config/report_templates/osai.yaml` `evidence_refs`、`glue/skillspec.py` `_PROOF_KINDS`/`_EVIDENCE_REQS`/`_ON_KEYS` —— **全部复用、零新增模块**。同步 §三 3.1、§六 12 步与 Gate-PILOT 十二项、§十、§十一 诚实边界；**零 L0/L1 语义改动、零实弹、零外部语料复制入仓**。
- 2027-01-01 **口径修订 r2（21:00）**：`in-your-own-words` 复述后并入用户四项新口径 → E-5 整合代价第一（`asr-first-skill-template` 能参考就参考、R1 升硬约束、§五 5.3 整合代价评分）、E-6 导入对象 = 传统 red team offender 攻击能力 + 取证复现（§五·补.1 两段链路）、E-7 图中 15 战术方向均可导入（取消战术级拒绝/延后，技能级负向清单与 H0 红线不放宽）、E-8 真实凭据导向四级优先级（§五·补.2，AI web 应用直取凭据 P① 最优）。波及 §一/§二/§四/§五/§五·补/§七/§十/§十一 与三配套同批登记；**零 L0/L1 语义改动、零架构面触碰、零外部语料复制入仓、零实弹**。
- 2027-01-01 v1.0：`in-your-own-words` 复述 → P0 现势核验（净树 + 四命令 4/4）→ `requirement-bootstrap` 3.1/3.2/3.3 立项实例化；格式基准 = 已归档 `asr-first-skill-template/requirements/` 三配套；承接用户 15 战术表（3318 关联）与四项口径演进 E-1..E-4；追加用户「复用优先、避免破坏已有架构」与「AI red team 攻击能力增强/优化/补充」两项口径 → §五 复用优先分级（R1/R2/R3，默认 R1+R2）与 §五·补 三类动作守恒；零 L0/L1 语义改动、零外部语料复制入仓、零实弹。revert = 本需求三配套与 slug 置位的收口 PR 整体 `git revert`（账本决策行与事件流 append-only 不改写）。
