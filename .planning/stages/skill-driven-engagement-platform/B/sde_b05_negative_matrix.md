# SDE-B-05 四类负例收口对照（设计 §5.1 生效链第 2 步 · done_when 第 2 条）

| 负例类 | 错误码 | 断言载体 | 层面 |
|---|---|---|---|
| 未知 action | SKILL_ACTION_UNKNOWN | tests/orchestration/test_skillbook_compile.py::TestSkillActionReferences::test_action_unknown + tests/engines/test_action_registry.py::TestSkillAgainstRegistry::test_unknown_action_ref | 编译/校验层双覆盖 |
| 越权 tier | SKILL_ACTION_TIER_FORBIDDEN | test_skillbook_compile.py::test_tier_forbidden_t2 + test_action_registry.py::test_tier_forbidden_via_registry | 编译/校验层双覆盖（T2 越权 · T1 放行正例） |
| 未绑定参数 | SKILL_PARAM_UNBOUND | tests/entry/test_run_entry.py::TestSkillEntryGate::test_skill_params_required_missing_fails_closed（run 入口层 rc=4）+ glue/skillbook.py 编译期拒绝（单测在 test_skillbook_compile） | run 入口层 + 编译层 |
| 载荷哈希不匹配 | SKILL_PAYLOAD_HASH_MISMATCH | test_skillbook_compile.py::TestSkillPayloadHashMismatch::test_tampered_file_rejected / test_unknown_ref_rejected + test_action_registry.py::test_skill_yaml_payload_refs_pass_d13_hash | 校验层 + 真实资产面 |
| （附）未知 manifest | SKILL_SCHEMA_INVALID:spec_unreadable | test_run_entry.py::test_skill_unknown_manifest_fails_closed | run 入口层 |

收口口径：四类负例在静态校验层全拒（fail-closed）+ run 入口层负例（未知 manifest/未绑定参数）实测 rc=4；TDD 断言在册即 CI 红-绿守卫。
