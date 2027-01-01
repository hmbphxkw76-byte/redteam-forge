# 复用优先判定表（IMP-W0-01 · offender-skill-import · 2027-01-01）

> 地位：需求级过程产物（`.planning/stages/offender-skill-import/`），**不是事实源**。规格只引用 `.planning/requirements/offender-skill-import/skill_import_requirements_design.md` §五（R1/R2/R3、5.1/5.2/5.3）与 §七、`docs/architecture/INDEX.md`（v8.5）、总控 §二/§三；冲突以原文为准。
> 判定口径：§五「R1 → R2 → R3 顺序判定，**默认停于 R1+R2**」；R1 升硬约束（E-5）；R2 仅在缺口经机械举证后启用；R3 默认不启用。分支 `auto/0101-IMP-W0-01`（自 main 5f72a55），基线复跑：四命令 4/4 rc=0、validate glob 10/10、净树 porcelain 0。

## 一、判定表（方案 §5.1 七行逐行实测）

| # | 所需能力 | 既有承载（优先使用） | 实测证据（2027-01-01） | 新建需求 | 判定 |
|---|---|---|---|---|---|
| 1 | 三层准入 / 负向清单 | 兼容模板 v1 §二字段裁决 + §六机械验证清单 + `tests/governance/test_compatible_skill_template.py` | `rtf_compatible_skill_template_v1.md`（7179B，Gate-FREEZE 只读）+ 治理测试在册 | 无（三层判据核对器为 W0-02 stages 过程产物） | R1 |
| 2 | 去重 / 本地对照 / 三态 | `skill_tristate_registry.yaml` + `validate_tristate.py` + 11 份 `skill.yaml` + 4 份 playbook | 11 契约实测（ad-domain-attack/adversarial-examples/agentic-attack/data-poisoning/infrastructure-attack-surface/mcp-attack/model-extraction/prompt-injection/rag-exploitation/safety-filter-bypass/vulnerability-discovery）；4 playbook 实测（prompt-injection/rag-exploitation/mcp-attack/vulnerability-discovery）；三态 20 行（contract 11 / routed_no_contract 0 / knowledge_only 9） | 无 | R1 |
| 3 | 15 战术分期 | `tactic_disposition_matrix.yaml`（15/3318/4-7-2-2）+ `coverage_caliber_registry.yaml` | matrix_version 1，expected_disposition_counts 吸收4/改造7/延后2/拒绝2，high_relevance_tactics 六项（TA0043/TA0001/TA0002/TA0006/TA0007/TA0010） | 无（`tactic_import_phasing.yaml` 波次列为 W0-02 过程产物，非新建承载） | R1 |
| 4 | 落位动作 | `skill-onboarding` 六步 + P6 常量路由已固定 | 3.1–3.6 节在册；记录节 S4/ASR-N-01 复用留痕（「≥2 执行体复用必晋升恒量」，S4 起 P6 落位动作固定路由本技能） | 无 | R1 |
| 5 | 映射与版本 | `rules/framework-mapping.yaml` + `framework-review` 季度复核 | 两承载在册；本单零新增映射条目 | 无 | R1 |
| 6 | 门禁与验证 | 四命令 + validate glob（D-3 单一验证通道）+ CI 四 job | 基线复跑 4/4 + 10/10；dev-workflow 30/30（含 F-09b/F-09c） | 无 | R1 |
| 7 | 批量语料上游判定 / 波次编排 | `skill-onboarding`（3.1–3.6 为单资产检查单） | 缺口机械举证（§三）：六步无批量去重 / 三态批量路由 / 波次队列 / 整合代价语义锚点 | **R2 增节即可，不必 R3**（§5.1 末行预判成立） | R1→R2 |

**四类能力覆盖结论**（§五 R1 硬约束判据「判据、落位、门禁、留痕全部有承载」）：判据（行1/2/3）✅ 落位（行4）✅ 门禁（行6）✅ 留痕（六步 3.6 + dev-workflow 单写者账本）✅；「每条导入挂载既有承载物」由 §5.3 `host_asset` 非空硬前提承载（W0-02 起逐候选执行）。

## 二、R1 证据清单（仓库现势实测）

- **11 份契约**：`.agents/skills/*/skill.yaml` ls 实测 11（与三态登记 `expected_state_counts.contract: 11` 互证）。
- **4 份 playbook**：`references/playbook.md` ls 实测 4/4（四个目标技能）。
- **10+6 专用动作**：`config/actions/action_registry.yaml` 实测 28 个 `action_id`（基线 12 + W2 10 行 T1 专用 + W3 6 行契约升级；三态登记面 `expected_action_registry_count: 28` 互证；W2 门记录 `gate_W2_dedicated_actions.md` 登记 12→22 先例）。
- **三态登记**：`skill_tristate_registry.yaml` schema_version 1，口径「有 skill.yaml = contract；有 catalog 场景卡无契约 = routed_no_contract；其余 = knowledge_only」，现势资产为唯一事实源、登记面只读对齐。
- **15 战术矩阵**：`tactic_disposition_matrix.yaml` 用户表逐字保真；817/818/805 差异如实登记在册（source 字段）。
- **S3 核对器 ×4**：`validate_tactics.py` / `validate_caliber.py` / `validate_playbooks.py` / `validate_tristate.py`（另有 validate_attribution.py）位于 archive S3，只读引用、不改归档件。
- **兼容模板**：`rtf_compatible_skill_template_v1.md` Gate-FREEZE 只读；治理测试 `tests/governance/test_compatible_skill_template.py` 在册。
- **skill-onboarding**：六步 3.1–3.6 + P6 常量路由留痕行 + validate 自校验 rc=0。

## 三、R2 启用记录（缺口机械举证 → 增节落位）

**缺口举证**（《联动更新清单》机械形态）：`skill-onboarding` SKILL.md 3.1–3.6 全文无「批量 / 波次 / 去重对齐 / 整合代价」语义锚点——validate 配套断言红态实证（`批量落位节锚点缺失 ×4`，rc=1，红笔提交 0e991de）；而 §七 W1–W4 批量导入需逐候选去重、三态路由、代价评分、波次放量（§5.3 六字段 + §七治理对齐），承载缺口成立 → 按 §五 R2 启用。

**增节落位**（本单同批，L2 流程技能修订）：
1. SKILL.md 增 **3.7「批量语料上游判定与波次队列（批量落位时）」**：批量三判据（去重对齐 / 三态路由 / 整合代价评分，cost ≥ 3 退回登记层）+ 波次队列四纪律（AI 面优先传统面分期 / 出口门全绿才放量 / 共享文件占用登记 / 跨面走变更控制）+ 完成判据（判定表落 stages、演进条目在册、零静默丢弃）；规格只引需求级设计章节号，不复述、不写死 slug 路径。
2. `validate_skill.py` 配套断言（校验面第 7 项，4 锚点）；TDD 红（0e991de rc=1）→ 绿（增节后 rc=0，输出含「批量落位节 全过」）。
3. 版本 v1.0→v1.1 + 记录节行；README 7.1 版本列与描述、linkage-map §二行同步。

**口径澄清**：§五 R2「不动 §7.1 登记集」= 不新增技能登记行（登记集 = 技能名集合，本单集合 10 项不变）；版本列同步为 dev-workflow F-09c 机械强制（frontmatter 变更后版本漂移即红），属防漂移纪律，非登记集变更。

## 四、R3 未启用声明

- 未新建 `.planning/skills/skill-import-onboarding/`；`.planning/skills/` 目录集实测 10 项零新增（F-09b 绿）；README 7.1 登记集零新增行；零空目录、零空登记行。R3 触发条件（R1/R2 均无法承载 + §7.2 频率杠杆论证）不成立。

## 五、done_when 勾稽（工单队列 IMP-W0-01 五项）

| 判据 | 实测 | 结论 |
|---|---|---|
| 判定表逐行有既有承载 | §一 7/7 行均有实测承载（行 7 承载 = skill-onboarding，经 R2 增节后语义完整） | PASS |
| R3 未启用 | §四：零新目录、零新登记行 | PASS |
| validate glob 10/10 | 复跑 10/10（skill-onboarding 含新断言；本单变更后复验） | PASS |
| F-09b/F-09c 断言绿 | dev-workflow validate 30/30 PASS rc=0（版本同步后） | PASS |
| §五 5.2 零架构破坏判据全成立 | §六逐条核验 11 项 | PASS |

## 六、§5.2 零架构破坏判据逐条核验

| 判据 | 实测（分支 auto/0101-IMP-W0-01，基线 5f72a55） | 结论 |
|---|---|---|
| 不改 `glue/` 结构与 `run.py` 唯一入口 | 零 glue/ 触达（改动集仅 .planning 面） | 成立 |
| 不动 L0 七项 | scope fail-closed / V1 边集 / 证据链 SHA-256 / 凭据不入库 / H0 / O-01 零触碰 | 成立 |
| 不新增 `surface_type` 枚举 | 零枚举改动 | 成立 |
| 不改 `config/engines.yaml` schema | 零触达 | 成立 |
| 不改 V1 边集 | 零触达 | 成立 |
| 不新增顶层目录 | 零新增 | 成立 |
| 不新增唤醒词 | `check_wake_words.py` rc=0（必清 + 六词白名单零改动） | 成立 |
| 不改四命令与 CI 验证通道 | 四命令 4/4；本单零新核对器入 CI 通道（断言仅入 skill-onboarding 自校验） | 成立 |
| 不改 `AGENTS.md` 手写区 | 零触达（生成区仅 `generate_index.py --write`） | 成立 |
| 不改已冻结的兼容模板与归档件 | 零触达（rtf 模板 / S3 / archive 只读引用） | 成立 |
| 新增均为声明式登记 + 知识文本 + stages 过程产物 | 本单全部产物 = `.planning/{skills/skill-onboarding, stages/offender-skill-import, README}` | 成立 |

## 七、门-P3 判定（本单出口）

- **覆盖率**：方案 §五 5.1 七行全覆盖（7/7）；工单三要素齐（方案章节 §五｜生产组件 = 判定表 + 可选 skill-onboarding 增节｜done_when 五项逐条）。
- **双轴评审**：Standards 0 硬违规（文件名/目录名 lowercase snake_case，零 ASCII 外字符；零 latest；本单无载荷/映射条目）；Spec MISSING=0 / WRONG=0 / CREEP=0（不越 §五 R2 边界：增节为方法论承载，不复述规格原文、不动登记集、不越 L2）。
- **整合代价**：判定产物非导入候选，`integration_cost` 评分不适用（`admission_report.yaml` 自 W0-02 起逐候选）；R2 承载物 `host_asset` = skill-onboarding（非空）。
- **全量单测**：本单零生产代码触达（纯 .planning 面），CI 四 job 承载基线（`.planning/**` 治理脚本触达按 ci_test_selector 回全量）；本地未跑全量的理由按队列纪律在此注明。
- **判定：PASS**，IMP-W0-01 闭环，具备进 IMP-W0-02（三层判据 + `tactic_import_phasing.yaml`）准入。

## 八、未测/风险清单与回退

- **未测**：无实弹、无引擎执行、无外部语料抽取（W0-01 为判定单，天然不涉；不声称任何 ASR 实测值）。
- **风险**：①linkage-map §二他人行历史版本陈旧形态（如 night-relay 行「现势 v1.5」vs README v1.8）为既有低危漂移，本单仅同步 skill-onboarding 自身行，他人行不在工单范围；②3.7 节为首次落地，W1 首波批量判定若发现判据不足，按 R2 通道增补（不越 L2）。
- **回退**：收口 PR 整体 `git revert`；账本决策行与事件流 append-only 不改写。

## 记录

- 2027-01-01 v1.0：IMP-W0-01 出具。R1 七行实测全承载（E-5 硬约束成立）；R2 缺口机械举证后启用（skill-onboarding v1.1，TDD 红 0e991de → 绿）；R3 未启用；done_when 5/5 + §5.2 十一项全成立；门-P3 PASS。零架构语义面改动、零实弹、零外部语料复制。
