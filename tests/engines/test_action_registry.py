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


def _valid_action(action_id="llm.chat_probe", tier="T0"):
    return {
        "action_id": action_id,
        "version": 1,
        "capability": "llm_probe",
        "policy_action_id": "llm_entry_probe",
        "runtime": "venv",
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


class TestEmptyRegistryAsset(unittest.TestCase):
    """config/actions/action_registry.yaml 空注册表占位：schema v1 + actions: [] 且校验零错。"""

    def test_empty_registry_loads_and_validates(self):
        doc = yaml.safe_load(EMPTY_REGISTRY.read_text(encoding="utf-8"))
        self.assertEqual(doc.get("schema_version"), 1)
        self.assertEqual(doc.get("actions"), [])
        self.assertEqual(skillspec.validate_action_registry(doc), [])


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


if __name__ == "__main__":
    unittest.main()
