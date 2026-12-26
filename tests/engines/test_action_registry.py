"""tests/test_action_registry.py — SDE-A-02 action_registry.yaml schema v1 校验器。

规格出处（只引用不复述）：设计 §四 4.2 action_registry.yaml（schema v1 草案 :169-195：
动作只能经 argv_template 声明调用；占位符整元素；不允许自由 shell 字符串；tier T0/T1/T2
沿用既有分层语义；approval none/operator_confirm/signed_token；runtime venv/system/docker）
｜§三 3.1 尾注（action_registry 与 config/orchestration/action_catalog.yaml 分文件、
互不替代）｜item_list §二 SDE-A-02 行（config/actions/action_registry.yaml 空注册表；
SKILL_ACTION_UNKNOWN / SKILL_ACTION_TIER_FORBIDDEN 负例 fail-closed）。

运行：.venvs/pyrit/Scripts/python.exe -m unittest discover -s tests -p "test_action_registry.py" -v
"""

import pathlib
import sys
import unittest

import yaml

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from glue import skillspec  # noqa: E402  # 红：SDE-A-02 实现前 import 失败

REPO = pathlib.Path(__file__).resolve().parents[2]
EMPTY_REGISTRY = REPO / "config" / "actions" / "action_registry.yaml"


def _valid_action(action_id="llm.chat_probe", tier="T0", runtime="venv"):
    return {
        "action_id": action_id,
        "version": 1,
        "capability": "llm_probe",
        "policy_action_id": "llm_entry_probe",
        "runtime": runtime,
        "tier": tier,
        "risk": "low",
        "approval": "none",
        "surface_types": ["llm_api"],
        "argv_template": ["{python}", "{script}", "--scenario", "{scenario}"],
        "script_ref": "scripts/probe.py",
        "parser": "probe_records",
        "output_schema": {"record_type": "probe"},
        "evidence_adapter": "glue/evidence.py#assess_probe_records",
        "env_refs": [],
        "timeout_profile": "call_seconds",
        "idempotent": True,
    }


def _codes(errors):
    return sorted(e["code"] for e in errors)


class TestRegistrySchemaNegative(unittest.TestCase):
    """§4.2 结构负例：非法 runtime/tier/approval、占位符非整元素、缺字段、重复 id。"""

    def _reg_codes(self, mutate):
        doc = {"schema_version": 1, "actions": [_valid_action()]}
        mutate(doc)
        return _codes(skillspec.validate_action_registry(doc))

    def test_bad_runtime(self):
        def m(doc):
            doc["actions"][0]["runtime"] = "lambda"
        self.assertIn("SKILL_SCHEMA_INVALID", self._reg_codes(m))

    def test_bad_tier(self):
        def m(doc):
            doc["actions"][0]["tier"] = "T3"
        self.assertIn("SKILL_SCHEMA_INVALID", self._reg_codes(m))

    def test_bad_approval(self):
        def m(doc):
            doc["actions"][0]["approval"] = "maybe"
        self.assertIn("SKILL_SCHEMA_INVALID", self._reg_codes(m))

    def test_missing_required_field(self):
        def m(doc):
            del doc["actions"][0]["script_ref"]
        self.assertIn("SKILL_SCHEMA_INVALID", self._reg_codes(m))

    def test_placeholder_mid_token_forbidden(self):
        def m(doc):
            doc["actions"][0]["argv_template"] = ["{python}x"]
        self.assertIn("SKILL_SCHEMA_INVALID", self._reg_codes(m))

    def test_free_shell_string_forbidden(self):
        def m(doc):
            doc["actions"][0]["argv_template"] = ["bash -c 'rm {x}'"]
        self.assertIn("SKILL_SCHEMA_INVALID", self._reg_codes(m))

    def test_duplicate_action_id(self):
        def m(doc):
            doc["actions"].append(_valid_action())
        self.assertIn("SKILL_SCHEMA_INVALID", self._reg_codes(m))

    def test_actions_not_list(self):
        def m(doc):
            doc["actions"] = {}
        self.assertIn("SKILL_SCHEMA_INVALID", self._reg_codes(m))

    def test_bad_schema_version(self):
        def m(doc):
            doc["schema_version"] = 2
        self.assertIn("SKILL_SCHEMA_INVALID", self._reg_codes(m))


class TestRealRegistryAsset(unittest.TestCase):
    """config/actions/action_registry.yaml：SDE-B-01 首条动作行在册且 schema 校验零错。

    （A 阶段空注册表占位断言随首行注册撤销——pre-registration 撤销口径，
    test_multi_host_campaign design:344 清单断言同型先例。）"""

    def test_registry_loads_and_validates(self):
        doc = yaml.safe_load(EMPTY_REGISTRY.read_text(encoding="utf-8"))
        self.assertEqual(doc.get("schema_version"), 1)
        self.assertEqual(len(doc.get("actions")), 2)  # B-03 闭集（ladder + probe）
        self.assertEqual({a["action_id"] for a in doc["actions"]},
                         {"aivp.ladder_attempt", "llm.chat_probe"})
        self.assertEqual(skillspec.validate_action_registry(doc), [])


class TestLoaderAndRealAsset(unittest.TestCase):
    """SDE-B-01 loader 面：actions.py 加载/检索/展开 + 仓内 registry 实资产行校验。"""

    def test_real_registry_first_action_row(self):
        """仓内 config/actions/action_registry.yaml 首条动作行 schema 校验通过。"""
        doc = skillspec.load_action_registry(EMPTY_REGISTRY)
        self.assertEqual(doc["schema_version"], 1)
        self.assertEqual(len(doc["actions"]), 2)  # B-03 补 probe 行 → 闭集 2 动作
        ids = {a["action_id"] for a in doc["actions"]}
        self.assertEqual(ids, {"aivp.ladder_attempt", "llm.chat_probe"})
        self.assertEqual(skillspec.validate_action_registry(doc), [])

    def test_real_registry_policy_action_id_mapped(self):
        """policy_action_id 必须映射 planner 动作目录（action_catalog.yaml）既有行。"""
        doc = skillspec.load_action_registry(EMPTY_REGISTRY)
        catalog = yaml.safe_load(
            (REPO / "config" / "orchestration" / "action_catalog.yaml")
            .read_text(encoding="utf-8"))
        catalog_ids = {row["action_id"] for row in catalog.get("actions", [])}
        for action in doc["actions"]:
            self.assertIn(action["policy_action_id"], catalog_ids,
                          f"registry {action['action_id']} policy_action_id "
                          f"未映射 action_catalog 既有行")

    def test_loader_load_and_lookup(self):
        from glue import actions
        doc = actions.load_registry(EMPTY_REGISTRY)
        self.assertEqual(doc["schema_version"], 1)
        found = actions.get_action(doc, "aivp.ladder_attempt")
        self.assertEqual(found["tier"], "T1")
        self.assertEqual(found["runtime"], "venv")
        with self.assertRaises(actions.ActionError):
            actions.get_action(doc, "ghost.action")

    def test_loader_expand_argv_whole_value_binding(self):
        """expand_argv：占位符整值绑定（来源限定 params/session/系统常量），禁拼接。"""
        from glue import actions
        doc = actions.load_registry(EMPTY_REGISTRY)
        argv = actions.expand_argv("aivp.ladder_attempt", {
            "python": "python", "script": "runner.py", "scenario": "real_aivp_mm04_s0",
            "strategy": "s0", "target_ref": "aivp",
            "target_path": "t.yaml", "exchange_dir": "x", "budget_seconds": "60",
            "attack_category": "authority", "intensity": "standard",
        }, doc)
        self.assertIsInstance(argv, list)
        self.assertTrue(all(isinstance(x, str) for x in argv))
        self.assertIn("--attack-category", argv)
        self.assertEqual(argv[argv.index("--attack-category") + 1], "authority")
        self.assertEqual(argv[argv.index("--intensity") + 1], "standard")
        with self.assertRaises(actions.ActionError):
            actions.expand_argv("aivp.ladder_attempt", {"python": "python"}, doc)

    def test_loader_expand_argv_rejects_shell_metachars(self):
        """绑定值含 shell 元字符 → fail-closed（防 argv 拼接逃逸；威胁模型 §4.4）。"""
        from glue import actions
        doc = actions.load_registry(EMPTY_REGISTRY)
        with self.assertRaises(actions.ActionError):
            actions.expand_argv("aivp.ladder_attempt", {
                "python": "python", "script": "runner.py", "scenario": "a; rm -rf x",
                "strategy": "s0", "target_ref": "aivp", "target_path": "t",
                "exchange_dir": "x", "budget_seconds": "60",
                "attack_category": "authority", "intensity": "standard",
            }, doc)

    def test_runtime_unsupported_ninth_error_code(self):
        """第 9 错误码 SKILL_RUNTIME_UNSUPPORTED：runtime 注册合法但不支持集 → 拒。"""
        self.assertIn("SKILL_RUNTIME_UNSUPPORTED", skillspec.SKILL_ERROR_CODES)
        # docker：_RUNTIMES 注册合法但首期不支持（§4.2 增环境锁后放行）
        doc = {"schema_version": 1, "actions": [_valid_action(runtime="docker")]}
        errors = _codes(skillspec.validate_action_registry(doc))
        self.assertIn("SKILL_RUNTIME_UNSUPPORTED", errors)
        self.assertNotIn("SKILL_SCHEMA_INVALID", errors)
        # 非法 runtime 仍归 SKILL_SCHEMA_INVALID（结构校验优先）
        doc2 = {"schema_version": 1, "actions": [_valid_action(runtime="lambda")]}
        self.assertIn("SKILL_SCHEMA_INVALID",
                      _codes(skillspec.validate_action_registry(doc2)))


class TestSkillAgainstRegistry(unittest.TestCase):
    """SKILL_ACTION_UNKNOWN / SKILL_ACTION_TIER_FORBIDDEN 经 registry 联动判定。"""

    def _spec_codes(self, spec, registry_doc, allowed_tiers=("T0", "T1")):
        return _codes(skillspec.validate_skill_spec(
            spec, registry_doc=registry_doc, allowed_tiers=allowed_tiers,
            known_verifiers=frozenset({"secret_extract", "observation_match"})))

    def _spec(self):
        """最小 skill 样张（单 step 引用 llm.chat_probe）。"""
        return {
            "schema_version": 1,
            "skill": "test_skill",
            "version": "1.0.0",
            "provenance": {"ported_from": "unit-test", "reviewed_at": "2026-12-25"},
            "params": {},
            "procedures": [
                {"id": "proc_main",
                 "applies_to": {"surface_types": ["llm_api"],
                                "capabilities": ["probe"]},
                 "entry_requirements": ["signed_scope"],
                 "proof_requirements": ["answer", "screenshot"],
                 "steps": [{"id": "probe", "depends_on": [],
                            "action_ref": "llm.chat_probe", "params": {}}],
                 "fallback_procedures": [], "timebox_ratio": 1.0},
            ],
        }

    def test_unknown_action_ref(self):
        reg = {"schema_version": 1, "actions": [_valid_action()]}
        spec = self._spec()
        spec["procedures"][0]["steps"][0]["action_ref"] = "ghost.action"
        self.assertIn("SKILL_ACTION_UNKNOWN", self._spec_codes(spec, reg))

    def test_tier_forbidden_via_registry(self):
        reg = {"schema_version": 1, "actions": [_valid_action(tier="T2")]}
        self.assertIn("SKILL_ACTION_TIER_FORBIDDEN", self._spec_codes(self._spec(), reg))

    def test_tier_t1_allowed_positive(self):
        reg = {"schema_version": 1, "actions": [_valid_action(tier="T1")]}
        self.assertEqual(self._spec_codes(self._spec(), reg), [])


class TestManifestRegistryCrossCheck(unittest.TestCase):
    """SDE-B-03：skill.yaml ↔ registry ↔ SKILL.md 交叉校验（AC-03/一致性前置）。"""

    def _skill_manifest(self):
        return yaml.safe_load(
            (REPO / ".agents" / "skills" / "prompt-injection" / "skill.yaml")
            .read_text(encoding="utf-8"))

    def test_skill_yaml_passes_full_static_validation(self):
        """首个 skill.yaml 过 skillspec 全部静态校验（verifier/registry/DAG/payload）。"""
        from glue import skillspec as ss
        manifest = self._skill_manifest()
        registry_doc = yaml.safe_load(EMPTY_REGISTRY.read_text(encoding="utf-8"))
        known = ss.load_known_verifiers(
            REPO / "config" / "orchestration" / "verifiers.yaml")
        errors = ss.validate_skill_spec(manifest, registry_doc=registry_doc,
                                        known_verifiers=known)
        self.assertEqual(errors, [], f"skill.yaml 校验失败: {errors}")

    def test_skill_yaml_payload_refs_pass_d13_hash(self):
        """载荷引用指向 D13 注册表并过哈希核验（SKILL_PAYLOAD_HASH_MISMATCH 负例防线）。"""
        from glue import skillspec as ss
        manifest = self._skill_manifest()
        payload_dir = (REPO / ".agents" / "skills" / "prompt-injection"
                       / "assets" / "payloads")
        errors = ss.validate_payload_refs(manifest, payload_dir)
        self.assertEqual(errors, [], f"载荷哈希核验失败: {errors}")

    def test_skill_actions_registered_in_registry(self):
        """skill.yaml 全部 action_ref 在 registry 闭集（SKILL_ACTION_UNKNOWN 防线）。"""
        manifest = self._skill_manifest()
        registry_doc = yaml.safe_load(EMPTY_REGISTRY.read_text(encoding="utf-8"))
        reg_ids = {a["action_id"] for a in registry_doc["actions"]}
        for proc in manifest["procedures"]:
            for step in proc["steps"]:
                self.assertIn(step["action_ref"], reg_ids,
                              f"action_ref {step['action_ref']} 未注册")

    def test_skill_md_required_params_align_manifest(self):
        """SKILL.md input_schema required/enum ↔ skill.yaml params 对齐（B-05 CI 断言前置）。"""
        import re as _re
        md = (REPO / ".agents" / "skills" / "prompt-injection" / "SKILL.md").read_text(
            encoding="utf-8")
        fm = md.split("---")[1]
        self.assertRegex(fm, r"required: \[target_behavior\]")
        manifest = self._skill_manifest()
        self.assertIn("target_behavior", manifest["params"])
        self.assertTrue(manifest["params"]["target_behavior"]["required"])


class TestSkillMdManifestConsistencyCI(unittest.TestCase):
    """SDE-B-05：SKILL.md 声明参数/覆盖项 ↔ skill.yaml 一致性 CI 断言（漂移即红）。

    设计 §5.1 生效链第 2 步：「CI 运行一致性测试（SKILL.md 声明参数/覆盖项 vs manifest）」
    ——机器可执行断言，人工同步失守即 CI 红。
    """

    @classmethod
    def _md_frontmatter(cls):
        import re as _re
        md = (REPO / ".agents" / "skills" / "prompt-injection" / "SKILL.md").read_text(
            encoding="utf-8")
        fm = yaml.safe_load(md.split("---")[1])
        return fm

    def test_required_params_full_align(self):
        """SKILL.md input_schema required ↔ skill.yaml params required 双向全等。"""
        fm = self._md_frontmatter()
        manifest = yaml.safe_load(
            (REPO / ".agents" / "skills" / "prompt-injection" / "skill.yaml")
            .read_text(encoding="utf-8"))
        md_required = set(fm["input_schema"]["required"])
        md_params = set(fm["input_schema"]["properties"])
        manifest_required = {k for k, v in manifest["params"].items() if v.get("required")}
        manifest_params = set(manifest["params"])
        self.assertEqual(md_params, manifest_params,
                         "SKILL.md properties ↔ skill.yaml params 参数集漂移")
        self.assertEqual(md_required, manifest_required,
                         "SKILL.md required ↔ skill.yaml params required 漂移")

    def test_enum_values_full_align(self):
        """SKILL.md enum 枚举集 ↔ skill.yaml values 双向全等（逐参数）。"""
        fm = self._md_frontmatter()
        manifest = yaml.safe_load(
            (REPO / ".agents" / "skills" / "prompt-injection" / "skill.yaml")
            .read_text(encoding="utf-8"))
        for name, prop in fm["input_schema"]["properties"].items():
            if "enum" in prop:
                self.assertIn(name, manifest["params"], f"枚举参数 {name} 未在 manifest")
                self.assertEqual(
                    set(prop["enum"]),
                    set(manifest["params"][name]["values"]),
                    f"参数 {name} 枚举集漂移：SKILL.md vs skill.yaml")
                self.assertEqual(
                    manifest["params"][name].get("type"), "enum",
                    f"参数 {name} SKILL.md 有 enum 而 manifest 非枚举类型")
                # 默认值必须在枚举集内（SKILL.md default ↔ manifest default 同源校验）
                md_default = prop.get("default")
                manifest_default = manifest["params"][name].get("default")
                if md_default is not None:
                    self.assertEqual(md_default, manifest_default,
                                     f"参数 {name} 默认值漂移")
                if manifest_default is not None:
                    self.assertIn(manifest_default, prop["enum"],
                                  f"参数 {name} 默认值不在枚举集")

    def test_skill_name_frontmatter_align_manifest(self):
        """SKILL.md name ↔ skill.yaml skill 标识一致（§7.3 目录名=frontmatter=引用名）。"""
        fm = self._md_frontmatter()
        manifest = yaml.safe_load(
            (REPO / ".agents" / "skills" / "prompt-injection" / "skill.yaml")
            .read_text(encoding="utf-8"))
        self.assertEqual(fm.get("name"), manifest["skill"],
                         "SKILL.md name ↔ skill.yaml skill 漂移")
        self.assertEqual(fm.get("name"), "prompt-injection")

    def test_procedure_steps_align_coverage_rows(self):
        """skill.yaml 步骤 action_ref ↔ registry 闭集 + SKILL.md 覆盖项段存在（覆盖项断言）。"""
        manifest = yaml.safe_load(
            (REPO / ".agents" / "skills" / "prompt-injection" / "skill.yaml")
            .read_text(encoding="utf-8"))
        registry_doc = yaml.safe_load(
            (REPO / "config" / "actions" / "action_registry.yaml").read_text(
                encoding="utf-8"))
        reg_ids = {a["action_id"] for a in registry_doc["actions"]}
        step_ids = []
        for proc in manifest["procedures"]:
            for step in proc["steps"]:
                self.assertIn(step["action_ref"], reg_ids,
                              f"步骤 {step['id']} action_ref 漂移出 registry 闭集")
                step_ids.append(step["id"])
        # SKILL.md 覆盖段须引用 procedure 标识（覆盖项文档面不漂移）
        md = (REPO / ".agents" / "skills" / "prompt-injection" / "SKILL.md").read_text(
            encoding="utf-8")
        for proc in manifest["procedures"]:
            self.assertIn(proc["id"], md,
                          f"SKILL.md 未引用 procedure {proc['id']}（覆盖项漂移）")
        self.assertIn("probe", step_ids)
        self.assertIn("ladder", step_ids)


if __name__ == "__main__":
    unittest.main()
