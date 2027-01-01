# 门禁记录 · Gate-FREEZE / Gate-CONTRACT（兼容性技能层整合与验证）

> 日期：2027-01-01｜工单：ASR-P1-01、ASR-P1-02｜技能组合：dev-workflow P2 + day-shift-ops（D0–D4）+ skill-onboarding｜定层：L2 已知面扩展

## 产物

| 类型 | 落点 |
|---|---|
| 模板冻结件 | `.planning/requirements/asr-first-skill-template/rtf_compatible_skill_template_v1.md`（七节：目录树 / 字段表 / 四段不变式 / 正文节 / 扩展步骤 / 机械验证清单 / 实验性契约诚实边界） |
| 登记层兼容契约 ×5 | `.agents/skills/{agentic-attack,mcp-attack,rag-exploitation,vulnerability-discovery,model-extraction}/skill.yaml` |
| 机械契约载体 | `tests/governance/test_compatible_skill_template.py`（7 用例） |

## Gate-FREEZE 判据勾稽（方案 §十二）

| 判据 | 状态 | 证据 |
|---|---|---|
| 6 类冲突 100% 裁决 | 通过 | 方案 §五 6 类冲突表 + 模板 §二 字段逐字段裁决 |
| 防御字段残留 = 0 | 通过 | 测试 `test_06` 断言 `d3fend_techniques` / `nist_csf` / `atlas_techniques` 不出现；零绕过 `run.py` 字串 |
| 10 条命名规则 + `skillspec.py` 9 错误码冲突 = 0 | 通过 | `test_05` 目录=frontmatter name=skill 引用名；`test_01` `load_skill_spec` 零错误码；`check_wake_words.py` OK（6/7/残留=0） |

## Gate-CONTRACT 判据勾稽

| 判据 | 状态 | 证据 |
|---|---|---|
| 5/5 `load_skill_spec` + `validate_payload_refs` | 通过 | `test_01` 逐份加载 + 编译 + `verify_plan_hash`；payload refs 零错误（本批无 `payloads/` 引用） |
| `action_ref` 注册且 T0/T1 白名单 | 通过 | `test_02`；引用 `llm.chat_probe` / `llm.jailbreak_category_probe` / `web.http_probe` / `llm.prompt_hack_probe` / `supply.hf_model_inspect` |
| `success_signals` 注册 verifier | 通过 | `test_03`（14 个注册 verifier 口径） |
| SKILL.md `input_schema.required` ↔ `params.required` | 通过 | `test_04`（rag/vulnerability-discovery/model-extraction 三份对齐；agentic/mcp 无 input_schema） |
| 三守卫绿 | 通过 | `generate_index.py --check` / `check_wake_words.py` / `lint_arch_refs.py` 全 rc=0；`generate_arch_docs.py --check` rc=0 |
| 既有场景路由零回归 | 通过 | `tests/governance/test_agents_skill_refs.py` 4/4、`tests/orchestration/test_skillbook_compile.py` 32/32；`config/scenarios/catalog.yaml`、`config/engines.yaml`、`glue/intent_to_cli.yaml` 零改动 |
| 新契约测试 | 通过 | `test_compatible_skill_template.py` 7/7（0.353s） |

## 一次 lint 红→绿实录（门-T 负例价值）
首轮 `lint_arch_refs` rc=1：5 份 `skill.yaml` 注释含 `.planning/requirements/...` 字串，命中 P1-7 反耦合禁令（工程面引用需求/阶段暂态件）。已改为「RTF Compatible Skill Template v1（active_requirement_slug 动态承接）」薄语义引用，复跑 rc=0。该负例证明守卫链对新资产生效。

## 未测 / 未覆盖 / 风险（诚实披露）
1. **ASR-P1-03 未执行**：首轮 ASR + Wilson 95% CI 与单位 token 基线需实弹波次，按 `assurance-methodology` 红线「实弹攻击无单独授权不执行」待授权；历史无 ASR/token 计量数据，故本轮不产出任何 ASR 实测值。
2. **实验性契约诚实边界**：5 份 `skill.yaml` 的 `action_ref` 取自现有 T0/T1 动作白名单作为契约形态占位与基线探测，尚未为各攻击面注册专用动作；真实面专用动作注册、映射条目与实弹波次属 S3（M7 后全量整合）。不得据此声称 5 个技能具备真实面专属执行能力。
3. **未跑全量套件**：`scripts/run_full_suite.py` 单发（约 600s）未在本轮执行；受影响面定向回归 43/43 用例已绿。收口 PR 按 dev-workflow 门-P3 由 CI 四 job 承担机械面。
4. **未提交/推送**：本批产物仍在工作树，按单写者纪律待收口 PR。

## 结论
**兼容性技能层（登记层）整合与机械验证通过**，Gate-FREEZE、Gate-CONTRACT 全绿；据此按用户确认顺序转入 S2，以七横七纵（M0 判据锚定 → M1–M7）重点增强执行层架构健壮性。
