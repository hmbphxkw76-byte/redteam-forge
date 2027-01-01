# S3 · ASR-I-01 / W3 门禁记录：三态分级与契约覆盖提升（Q1 收口）

> 日期：2027-01-01 16:4x｜前置：W2 通过（10 行真实面专用动作、5 契约占位零残留）｜状态：**通过**｜ASR-I-01 全量整合收口
> 流程载体：`.planning/skills/skill-onboarding/SKILL.md` §3.1–3.6；编排入口 `dev-workflow` P2；规格只引用需求级设计 §四/§五/§十二 与 SSOT §3.2/§7.3，未就地私改。
> 纪律：零 L0/L1 架构语义改动、零实弹、零 `glue/` / `config/engines.yaml` / CI 结构逻辑改动；共享文件占用按单写者纪律登记。

## 一、S-EX-3 分级与命名预检

| 项 | 结论 |
|---|---|
| 扩展类型 | 已知攻击面新增 5 份执行契约 + 6 条专用动作（非新 surface_type 枚举、非跨面新技能）→ 1 配置入口 + 1 映射条目 |
| config 入口 | `config/actions/action_registry.yaml` 22→28；5 份 `.agents/skills/<name>/skill.yaml` 新契约 |
| 映射条目 | `rules/framework-mapping.yaml` `report_coverage_registry` 既有条目在册（ad-domain-attack 3 / adversarial-examples 4 / data-poisoning 2 / infrastructure-attack-surface 4 / safety-filter-bypass 1 条），核对后零写入 |
| 变更控制 | §0.4 未触发；SSOT 登记核对必答项 = **无**（零新 glue 模块 / schema 段 / 门或管线语义 / 顶层目录） |
| 命名 10 规则 | `skill` 标识 = 目录名 = SKILL.md frontmatter `name`；action_id 沿用 `<namespace>.<snake_case>`；procedure/step/param 键 snake_case |
| 禁绕行 | 11 份契约零 `pyrit_scan` / `--target-ref` / `python glue/run.py` / `cli_template`；`lint_arch_refs` rc=0（P1-7 反耦合零命中） |

## 二、三态分级结论（机械派生口径）

派生规则：有 `skill.yaml` = `contract`；有 `config/scenarios/catalog.yaml` 场景卡但无契约 = `routed_no_contract`；其余 = `knowledge_only`。现势资产为唯一事实源，登记面只读对齐（不得口头改判）。

| 态 | 基线（W2 后 / 设计 §四 原始盘点） | W3 终态 | 处理 |
|---|---|---|---|
| contract | 6/20（原始 1/20） | **11/20** | 5 个「有路由无契约」技能升级为执行契约 |
| routed_no_contract | 5/20（原始 10/20） | **0/20** | 全部升级，剩余 0 |
| knowledge_only | 9/20 | **9/20** | 保留知识登记，逐行补可解析证据锚 + ASR 理由，不虚增执行面 |

登记面 = `S3/skill_tristate_registry.yaml`（20 行，含 state / surface_type / evidence / asr_rationale）；机械核对器 = `S3/validate_tristate.py`（与 S3 既有 `validate_*` 同型，bookkeeping 层）。

## 三、择优裁定（ASR 第一原则）

优先把「已有场景卡与引擎路由」的 5 个技能升级为契约（攻击变量可声明式组合、ASR 实验可复现），而非给 9 个纯知识技能硬造契约：

| 技能 | 面 | probe → attempt | 依据 |
|---|---|---|---|
| adversarial-examples | llm_api | `llm.adversarial_example_probe` → `llm.adversarial_example_attempt` | 新增专用动作，绑定既有 aivp runner；TA0002 Execution 改造面 |
| data-poisoning | llm_api | `llm.data_poisoning_probe` → `llm.data_poisoning_attempt` | 新增专用动作；TA0003 Persistence + `persistence_check` 验证器 |
| safety-filter-bypass | llm_api | `llm.filter_bypass_probe` → `llm.filter_bypass_attempt` | 新增专用动作；TA0005 Stealth + `llm_evasion_*` planner 行 |
| ad-domain-attack | network_infra | `host.service_scan` → `ad.ldap_domain_enum` | 复用 E-02 既有 T1 沙箱桩动作（AD 面无仓内 harness runner，不造未验证执行路径） |
| infrastructure-attack-surface | network_infra | `k8s.rbac_review_read` → `cloud.iam_policy_read` | 同上，network_infra 面语义精确对齐 |

- 6 条新动作全 T1（仅隔离靶场，零 T0 晋升）、`approval: none`、provenance 三项齐、`policy_action_id` 全映射 action_catalog 既有行、`argv_template` 旗标与 aivp runner argparse 逐项对齐。
- 替代方案权衡：①只做知识登记不改契约——零 ASR 执行面增益，不满足「契约覆盖提升可机械核对」；②为 9 个纯知识技能也造契约——缺场景卡/引擎路由支撑，属虚增执行面并违反诚实边界。故取 5 契约 + 9 知识登记有据。

## 四、TDD 红→绿与判据勾稽

| 判据 | 载体 | 结果 |
|---|---|---|
| 红：登记面缺失 / 6 行动作缺失 / 5 契约缺失 | `tests/governance/test_skill_tristate.py` 首跑 | **Ran 8 tests · FAILED (failures=5, errors=25)** |
| 绿：8 项机械门 | 同上 | **Ran 8 tests · OK** |
| 20/20 三态由现势资产派生、证据锚可解析 | `test_01` `test_02` `test_04` `test_08` | 全过 |
| 契约覆盖 6→11、有路由无契约态归零 | `test_03` | 全过 |
| 6 行新动作 + 5 升级契约 action_ref 面语义对齐 | `test_05` `test_06` | 全过 |
| 11/11 契约 schema + 载荷引用 + `compile_plan`/`verify_plan_hash` + 命名 + 禁绕行 | `test_07` | 全过 |
| 独立机械核对器 | `S3/validate_tristate.py` | **78 PASS / 0 FAIL**（skills=20 contracts=11 actions=28） |
| 钉版断言同步 | `test_action_registry.py` 三处 22→28；`test_dedicated_surface_actions.py` 22→28 | 既有行零回归 |
| 定向回归（9 载体） | W2/W3 新载体 + 契约/动作/编译/框架 7 既有载体 | **Ran 158 tests · OK** |
| 四命令 + validate glob | `lint_arch_refs` / `generate_arch_docs --check` / `generate_index --check` / `check_wake_words` / 10 个 `validate_skill.py` | 4/4 rc=0；10/10 OK（gate 记录后复跑仍绿） |

## 五、诚实边界与写入面

- 写入面：`config/actions/action_registry.yaml`（+6 行）、5 份新 `skill.yaml`、2 处钉版断言文件（3+1 行）、新增 1 载体测试 + 1 登记录 + 1 核对器 + 本门禁记录 + kickoff 补记 + 账本两行。
- **零实弹、零 ASR 实测值**；11/20 契约为声明式登记与编译期确定性，不等于 11 个技能有实弹战果。9 个纯知识技能未伪造契约。`rules/framework-mapping.yaml` / `config/engines.yaml` / `glue/` / `docs/**` / CI 零改动；未提交/推送，待收口 PR（沿用 W1/W2 口径）。
- ASR-I-01 收口：W1（6 高相关战术 playbook）+ W2（Q2 专用动作）+ W3（Q1 三态与契约覆盖）全部完成；Q1/Q2 缺口关闭，AD / DVMCP 实弹面与 `.venvs/report_export` 重建仍属后续范围。

## 六、revert 路径

按收口 PR 整体 `git revert`：还原注册表 W3 段、删除 5 份新契约、回滚 4 处钉版、删除新增载体/登记录/核对器/门禁记录；`execution_status.md` 决策行与 `execution_log.jsonl` 事件流 append-only 不改写。零运行态数据、零证据包、零自动化注册被触碰。

## 七、下一步 frontier

**ASR-I-02 十段接缝端到端跑通**（断点 = 0；`EXIT_DENIED=2` / `EXIT_BUDGET=3` 双态复现；报告导出通过）→ S4 / ASR-N-01 常态化维护。
