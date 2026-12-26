"""tests/test_run_scope_transport_injection.py — run.py transport_directive 注入 + target 增量（W3 红灯 · 提案 R3/R4）。

规格出处（只引用不复述）：transport_path_adaptation_change_proposal.md §4.2/§5.4（双闸执行流）、
决策 115；载体修正（v1.2）：两 harness venv 零依赖（*.lock tools:[]）无法解析 YAML →
run.py（pyrit venv）解析 transport_profile + 注册表 + scope 白名单后落
exchange/<run_id>/<engine_id>/transport_directive.json（payload.rendered.txt 同位先例），
engines.py/engines.yaml 零改动。
运行：PYTHONPATH= .venvs/pyrit/Scripts/python.exe -m unittest discover -s tests
"""

import copy
import json
import os
import pathlib
import shutil
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from glue import run as run_mod  # noqa: E402
from glue.scope import parse_keys  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[2]
NOW = datetime(2026, 12, 23, 12, 0, 0, tzinfo=timezone.utc)
PROFILES_YAML = REPO / "config" / "transport_profiles.yaml"


def _profile_ids():
    import yaml
    doc = yaml.safe_load(PROFILES_YAML.read_text(encoding="utf-8"))
    return set(doc["profiles"].keys())


class TestRegistryLoader(unittest.TestCase):
    """注册表加载器：schema_version + id 唯一 + 段合法（加载期 fail-closed）。"""

    def test_registry_file_exists_with_known_profiles(self):
        """W1 跳过解除后本测试实跑：注册表含 4 个既有事实 profile。"""
        ids = _profile_ids()
        for expected in ("aivp_lab_chat", "aivp_secret_validate",
                         "dvaa_agent_chat", "openai_compat_chat"):
            self.assertIn(expected, ids)

    def test_registry_schema_version(self):
        import yaml
        doc = yaml.safe_load(PROFILES_YAML.read_text(encoding="utf-8"))
        self.assertEqual(doc["schema_version"], 1)

    def test_load_transport_profile_resolves(self):
        """run_mod 加载器：合法 id → profile dict；未知 id → RunError。"""
        profile = run_mod.load_transport_profile("aivp_lab_chat")
        self.assertEqual(profile["method"], "POST")
        self.assertEqual(profile["path_template"],
                         ["api", "labs", "{lab_id}", "chat"])
        with self.assertRaises(run_mod.RunError):
            run_mod.load_transport_profile("nonexistent_profile")

    def test_registry_duplicate_ids_fail_closed(self):
        """重复 id → RunError（注册表纪律）。"""
        with mock.patch.object(run_mod, "TRANSPORT_PROFILES_PATH",
                               REPO / "tests" / "fixtures" / "transport_profiles_dup.yaml"), \
             mock.patch.dict(run_mod.__dict__, {"_TRANSPORT_PROFILE_CACHE": None}):
            with self.assertRaises(run_mod.RunError):
                run_mod.load_transport_profile("anything")

    def test_registry_bad_template_fail_closed(self):
        """注册表内模板段非法（.. 穿越）→ RunError。"""
        with mock.patch.object(run_mod, "TRANSPORT_PROFILES_PATH",
                               REPO / "tests" / "fixtures" / "transport_profiles_bad.yaml"), \
             mock.patch.dict(run_mod.__dict__, {"_TRANSPORT_PROFILE_CACHE": None}):
            with self.assertRaises(run_mod.RunError):
                run_mod.load_transport_profile("bad_profile")


class TestValidateTargetTransport(unittest.TestCase):
    """R4：transport_profile 字段校验（validate_target 增量分支）。"""

    def _base_target(self):
        return {"name": "t", "endpoint": "http://192.168.40.189",
                "auth": {"type": "none"}, "model": "x",
                "network_egress": True, "surface_type": "llm_api"}

    def test_valid_profile_passes(self):
        doc = self._base_target()
        doc["transport_profile"] = "aivp_lab_chat"
        ref = run_mod.validate_target(doc, "ctf")
        self.assertEqual(ref, "t")

    def test_unknown_profile_rejected(self):
        doc = self._base_target()
        doc["transport_profile"] = "no_such_profile"
        with self.assertRaises(run_mod.RunError):
            run_mod.validate_target(doc, "ctf")

    def test_non_string_profile_rejected(self):
        doc = self._base_target()
        doc["transport_profile"] = 42
        with self.assertRaises(run_mod.RunError):
            run_mod.validate_target(doc, "ctf")

    def test_profile_with_mock_target_rejected(self):
        doc = self._base_target()
        doc["network_egress"] = False
        doc["endpoint"] = "local://mock"
        doc["transport_profile"] = "aivp_lab_chat"
        with self.assertRaises(run_mod.RunError):
            run_mod.validate_target(doc, "ctf")

    def test_no_profile_field_backward_compat(self):
        """无 transport_profile 字段 = 既有行为（回归守卫）。"""
        ref = run_mod.validate_target(self._base_target(), "ctf")
        self.assertEqual(ref, "t")

    def test_duplicate_ids_in_registry_fail_closed(self):
        """注册表有重复 id 时，任何 profile 引用都应拒绝（加载期错误外显）。"""
        dup = REPO / "tests" / "fixtures" / "transport_profiles_dup.yaml"
        if not dup.is_file():
            self.skipTest("fixture not present")
        with mock.patch.object(run_mod, "TRANSPORT_PROFILES_PATH", dup), \
             mock.patch.dict(run_mod.__dict__, {"_TRANSPORT_PROFILE_CACHE": None}):
            doc = self._base_target()
            doc["transport_profile"] = "a"
            with self.assertRaises(run_mod.RunError):
                run_mod.validate_target(doc, "ctf")


class TestTransportDirectiveSynthesis(unittest.TestCase):
    """R3：build_transport_directive 双闸合成（profile × scope 白名单）。"""

    PROFILE = {"profile_id": "aivp_lab_chat", "method": "POST",
               "path_template": ["api", "labs", "{lab_id}", "chat"]}
    SCOPE_OK = {"allowed_path_templates": [["api", "labs", "{lab_id}", "chat"],
                                           ["api", "secrets", "validate"]],
                "allowed_methods": ["POST"]}

    def test_compatible_hit(self):
        d = run_mod.build_transport_directive(dict(self.PROFILE), self.SCOPE_OK)
        self.assertEqual(d["profile_id"], "aivp_lab_chat")
        self.assertEqual(d["method"], "POST")
        self.assertEqual(len(d["allowed_path_templates"]), 2)

    def test_method_not_in_scope(self):
        scope = dict(self.SCOPE_OK, allowed_methods=["GET"])
        with self.assertRaises(run_mod.RunError):
            run_mod.build_transport_directive(dict(self.PROFILE), scope)

    def test_path_not_in_scope(self):
        scope = {"allowed_path_templates": [["admin", "panel"]],
                 "allowed_methods": ["POST"]}
        with self.assertRaises(run_mod.RunError):
            run_mod.build_transport_directive(dict(self.PROFILE), scope)

    def test_fully_variable_template_rejected(self):
        """全变量模板 ≡ 授权任意路径：directive 合成期拒绝（治理对策机器化）。"""
        profile = dict(self.PROFILE, path_template=["{a}", "{b}", "{c}", "{d}"])
        with self.assertRaises(run_mod.RunError):
            run_mod.build_transport_directive(profile, self.SCOPE_OK)

    def test_literal_mismatch_rejected(self):
        profile = dict(self.PROFILE, path_template=["api", "agents",
                                                    "{agent_id}", "chat"])
        with self.assertRaises(run_mod.RunError):
            run_mod.build_transport_directive(profile, self.SCOPE_OK)

    def test_var_position_compatible(self):
        """profile {lab_id} 与 scope {id} 同位变量 = 模板级相容（执行点做实际匹配）。"""
        scope = {"allowed_path_templates": [["api", "labs", "{id}", "chat"]],
                 "allowed_methods": ["POST"]}
        d = run_mod.build_transport_directive(dict(self.PROFILE), scope)
        self.assertEqual(d["path_template"], self.PROFILE["path_template"])


if __name__ == "__main__":
    unittest.main()
