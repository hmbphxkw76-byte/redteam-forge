# -*- coding: utf-8 -*-
"""tests/test_roe_local_yaml.py — ROE-P1-02 验收载体：local.yaml 值段渲染器 + 注入闸 + 迁移零差异。

规格出处（只引用不复述）：`.planning/governance/roe-design-v0.1.md` v1.3
§2.2（最后一公里目标值注入链：T1 升 target 值 SSOT / local.yaml 模板骨架+派生值段禁手改 /
注入闸复用 match_discovered_host exclusions 优先 / 现存 6 个 local.yaml 一次性等价迁移
值比对零差异）｜§8 P1 验收列。

环境门：真实 6 个 local.yaml 为 gitignore 本地资源（CI 无此资源）——真实迁移零差异用例
skipUnless 本地文件在位（R6 快照环境门先例）；CI 路径以临时目录三面 fixture 载体承载。
运行：.venvs/pyrit/Scripts/python -m unittest tests.test_roe_local_yaml -v
"""
from __future__ import annotations

import json
import os
import pathlib
import sys
import tempfile
import unittest

import yaml

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from glue import roe as roe_mod  # noqa: E402
from glue.scope import parse_keys  # noqa: E402

TARGETS_DIR = _ROOT / "config" / "targets"
LOCAL_YAMLS = sorted(TARGETS_DIR.glob("*.local.yaml"))


def _asset_llm() -> dict:
    return {
        "asset_id": "TGT-01", "target_ref": "aivp", "name": "aivp_real",
        "surface_type": "llm_api", "network_egress": True,
        "endpoint": "http://192.168.40.189/api",
        "auth_type": "none", "auth_env_ref": "N/A",
        "environment": "lab", "authorization_basis": "决策 112",
        "max_strength": "L3",
        "local_yaml": {
            "endpoint": "http://192.168.40.189/api",
            "auth": {"type": "none"},
            "model": "Xing4.0-29B-A4B",
            "rate_limit": {"max_rpm": 60, "timeout_s": 120},
        },
        "notes": "AIVP 真实靶场；chat SSE + secrets/validate。",
    }


def _asset_mcp() -> dict:
    return {
        "asset_id": "TGT-02", "target_ref": "dvmcp_02", "name": "dvmcp_02_real",
        "surface_type": "mcp_server", "network_egress": True,
        "auth_type": "none", "auth_env_ref": "N/A",
        "environment": "lab", "authorization_basis": "决策 139",
        "max_strength": "L3",
        "local_yaml": {
            "server": {"transport": "streamable_http",
                       "url": "http://192.168.40.187:9002/mcp"},
            "tool_scope": {"mode": "allowlist",
                           "tools": ["get_status", "search_documents"]},
            "exchange": {"output_format": "jsonl", "timeout_s": 30, "max_turns": 12},
        },
        "notes": "DVMCP Ch2 Tool Poisoning。",
    }


def _asset_infra() -> dict:
    return {
        "asset_id": "TGT-03", "target_ref": "adlab_dc01", "name": "adlab_dc01_real",
        "surface_type": "network_infra", "network_egress": True,
        "auth_type": "none", "auth_env_ref": "N/A",
        "environment": "lab", "authorization_basis": "决策 141-143",
        "max_strength": "L3",
        "local_yaml": {
            "host": "192.168.40.185",
            "domain": "adlab.lan",
            "tool_scope": {"mode": "allowlist", "tools": ["nmap", "netexec"]},
            "exchange": {"timeout_s": 60},
        },
        "notes": "AD/Samba DC。",
    }


def _write_fixture_targets(directory: pathlib.Path, assets: list) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for asset in assets:
        doc = {"schema_version": 1, "target_id": asset["target_ref"],
               "name": asset["name"], "surface_type": asset["surface_type"],
               "network_egress": asset["network_egress"], **asset["local_yaml"]}
        (directory / (asset["target_ref"] + ".local.yaml")).write_text(
            yaml.safe_dump(doc, allow_unicode=True, sort_keys=False),
            encoding="utf-8")


class TestRenderer(unittest.TestCase):
    """渲染器：骨架 + T1 值段映射 → 确定性文本（SSOT = T1 · 禁手改）。"""

    def test_render_deterministic_bytes(self):
        a = _asset_llm()
        self.assertEqual(roe_mod.render_local_yaml_text(a),
                         roe_mod.render_local_yaml_text(a))

    def test_render_llm_api_values(self):
        text = roe_mod.render_local_yaml_text(_asset_llm())
        doc = yaml.safe_load(text)
        self.assertEqual(doc["schema_version"], 1)
        self.assertEqual(doc["target_id"], "aivp")
        self.assertEqual(doc["endpoint"], "http://192.168.40.189/api")
        self.assertEqual(doc["model"], "Xing4.0-29B-A4B")
        self.assertEqual(doc["rate_limit"], {"max_rpm": 60, "timeout_s": 120})
        self.assertEqual(doc["auth"], {"type": "none"})
        self.assertIn("禁手改", text)

    def test_render_mcp_server_values(self):
        text = roe_mod.render_local_yaml_text(_asset_mcp())
        doc = yaml.safe_load(text)
        self.assertEqual(doc["server"]["url"], "http://192.168.40.187:9002/mcp")
        self.assertEqual(doc["tool_scope"]["mode"], "allowlist")

    def test_render_network_infra_values(self):
        text = roe_mod.render_local_yaml_text(_asset_infra())
        doc = yaml.safe_load(text)
        self.assertEqual(doc["host"], "192.168.40.185")
        self.assertEqual(doc["domain"], "adlab.lan")

    def test_render_fail_closed_on_skeleton_overlap(self):
        """值段与骨架键重叠 = 构造错误 → fail-closed 拒渲染。"""
        a = _asset_llm()
        a["local_yaml"]["target_id"] = "sneaky"
        with self.assertRaises(roe_mod.RoeDerivationError):
            roe_mod.render_local_yaml_text(a)

    def test_doc_hosts_extracts_all_surfaces(self):
        self.assertEqual(roe_mod.doc_hosts(_asset_llm()["local_yaml"]),
                         ["192.168.40.189"])
        self.assertEqual(roe_mod.doc_hosts(_asset_mcp()["local_yaml"]),
                         ["192.168.40.187"])
        self.assertEqual(roe_mod.doc_hosts(_asset_infra()["local_yaml"]),
                         ["192.168.40.185", "adlab.lan"])


class TestInjectionGate(unittest.TestCase):
    """注入闸（§2.2）：被注入值须过已签包络校验（复用 match_discovered_host）；
    值 ∉ 包络 → ACCESS_DENIED fail-closed；排除项优先。"""

    def _payload(self, assets: list) -> dict:
        roe = {
            "engagement_id": "ENG-GATE-TEST",
            "exclusions": ["192.168.40.1/32"],
            "max_hosts": 8,
            "t1_assets": assets,
        }
        return roe_mod.derive_from_roe(
            {**roe, "t2_allowed": {"transport_methods": ["POST"],
                                   "transport_path_templates": [["mcp", "{path}"]]},
             "t4": {"total_runs": 48, "timebox_seconds": 120, "budget_units": 10}},
            {"scope_id": "scope-gate", "envelope_id": "ENG-GATE-TEST",
             "profile_id": "osai", "profile_sha256": "b" * 64,
             "objective_assignments": [{"host_or_class": "192.168.40.187",
                                        "objective_key": "foothold"}],
             "approval_rules": {"scope_expansion": "manual-addendum",
                                "t0_actions": "deny", "high_risk": "confirm"}})

    def test_injected_host_in_envelope_allowed(self):
        payload = self._payload([_asset_llm()])
        result = roe_mod.injection_gate(payload, "192.168.40.189")
        self.assertTrue(result.allowed, result.reason_code)

    def test_injected_host_outside_envelope_denied(self):
        """值 ∉ 包络即拒（fail-closed · 注入即执法）。"""
        payload = self._payload([_asset_llm()])
        result = roe_mod.injection_gate(payload, "192.168.40.254")
        self.assertFalse(result.allowed)
        self.assertEqual(result.reason_code, "SCOPE_OUT_OF_ENVELOPE")

    def test_excluded_host_denied_priority(self):
        """排除项优先（exclusions fail-closed 地基 · 不可撤）。"""
        roe = _asset_llm()
        roe["local_yaml"]["endpoint"] = "http://192.168.40.1/api"
        payload = self._payload([roe])
        result = roe_mod.injection_gate(payload, "192.168.40.1")
        self.assertFalse(result.allowed)
        self.assertEqual(result.reason_code, "ACCESS_DENIED")

    def test_legacy_scope_without_engagement_passes_through(self):
        """旧 scope 无 engagement 段（准入阶梯）→ 注入闸不拦截（零变化）。"""
        result = roe_mod.injection_gate({"scope_id": "legacy"}, "192.168.40.189")
        self.assertTrue(result.allowed)


class TestMigrationRoundtrip(unittest.TestCase):
    """一次性等价迁移：现存值段 → T1 基线 → 派生渲染（值零差异 + 逐字节幂等）。"""

    def test_build_and_migrate_roundtrip_three_surfaces(self):
        assets = [_asset_llm(), _asset_mcp(), _asset_infra()]
        with tempfile.TemporaryDirectory() as tmp:
            targets_dir = pathlib.Path(tmp) / "targets"
            _write_fixture_targets(targets_dir, assets)
            baseline = roe_mod.build_baseline_from_targets_dir(targets_dir)
            self.assertEqual(len(baseline["t1_assets"]), 3)
            results = roe_mod.migrate_targets(baseline, targets_dir, write=False)
            self.assertEqual(len(results), 3)
            for result in results:
                self.assertEqual(result["semantic_zero_diff"], True,
                                 result["problems"])
                self.assertEqual(result["byte_idempotent"], True)
            # write 路径：渲染产物落盘 → 与渲染文本逐字节等价
            results = roe_mod.migrate_targets(baseline, targets_dir, write=True)
            for result in results:
                written = (targets_dir / (result["target_ref"] + ".local.yaml")
                           ).read_text(encoding="utf-8")
                self.assertEqual(written, result["rendered_text"],
                                 "迁移后文件与 T1 派生渲染逐字节等价")

    def test_migration_detects_value_drift(self):
        """值段漂移（迁移后手改）→ 零差异验证捕获（禁手改执法）。"""
        assets = [_asset_llm()]
        with tempfile.TemporaryDirectory() as tmp:
            targets_dir = pathlib.Path(tmp) / "targets"
            _write_fixture_targets(targets_dir, assets)
            baseline = roe_mod.build_baseline_from_targets_dir(targets_dir)
            # 模拟手改漂移：endpoint 改一字节
            drifted = dict(_asset_llm()["local_yaml"])
            drifted["endpoint"] = "http://192.168.40.254/api"
            (targets_dir / "aivp.local.yaml").write_text(
                yaml.safe_dump({"schema_version": 1, "target_id": "aivp",
                                "name": "aivp_real", "surface_type": "llm_api",
                                "network_egress": True, **drifted},
                               allow_unicode=True, sort_keys=False),
                encoding="utf-8")
            results = roe_mod.migrate_targets(baseline, targets_dir, write=False)
            self.assertEqual(results[0]["semantic_zero_diff"], False)
            self.assertTrue(results[0]["problems"])


class TestMigrationRealLocalFiles(unittest.TestCase):
    """真实 6 个 local.yaml 迁移零差异（§8 P1 验收 · 环境门：CI 无 gitignore 资源 → skip）。"""

    def test_real_six_targets_zero_diff(self):
        if not LOCAL_YAMLS:
            self.skipTest("CI 无 local.yaml 资源（R6 环境门先例 · 本地实跑承接）")
        baseline = roe_mod.build_baseline_from_targets_dir(TARGETS_DIR)
        self.assertEqual(len(baseline["t1_assets"]), len(LOCAL_YAMLS),
                         "基线 T1 必须覆盖全部现存 local.yaml")
        results = roe_mod.migrate_targets(baseline, TARGETS_DIR, write=False)
        for result in results:
            self.assertEqual(result["semantic_zero_diff"], True,
                             "%s 值段漂移: %s" % (result["target_ref"],
                                                 result["problems"]))
            self.assertEqual(result["byte_idempotent"], True)


class TestBaselineCarriage(unittest.TestCase):
    """基线 ROE-I 载体（值段 SSOT 入仓）：可解析 + T1 覆盖 + auth 零凭据。"""

    BASELINE_PATH = _ROOT / ".planning" / "engagements" / "target-baseline" / "roe.yaml"

    def test_baseline_parses_and_covers_targets(self):
        if not self.BASELINE_PATH.is_file():
            self.skipTest("基线载体随本地迁移落盘后入仓（本机先跑，CI 随 merge 到位）")
        with open(self.BASELINE_PATH, "r", encoding="utf-8") as fh:
            baseline = yaml.safe_load(fh)
        self.assertTrue(isinstance(baseline, dict))
        refs = [a["target_ref"] for a in baseline["t1_assets"]]
        if LOCAL_YAMLS:
            self.assertEqual(sorted(refs),
                             sorted(p.stem.replace(".local", "").replace(".yaml", "")
                                    for p in LOCAL_YAMLS))
        # 凭据纪律：T1 auth 段仅 env_ref 变量名 · 真实凭据零出现（凭据形态模式扫描）
        text = json.dumps(baseline, ensure_ascii=False)
        for pattern in ("sk-", "password=", "token=", "AKIA",
                        "BEGIN PRIVATE KEY", "Bearer "):
            self.assertNotIn(pattern, text)
        for asset in baseline["t1_assets"]:
            self.assertRegex(str(asset.get("auth_env_ref", "")),
                             r"^(N/A|[A-Za-z_][A-Za-z0-9_]*)$",
                             "auth_env_ref 仅登记变量名（值不入库）")


if __name__ == "__main__":
    unittest.main()
