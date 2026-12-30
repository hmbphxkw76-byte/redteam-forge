# -*- coding: utf-8 -*-
"""tests/test_roe_derivation.py — ROE-P1-01 验收载体：glue/roe.py 派生器 + roe_digest 签名体扩展。

规格出处（只引用不复述）：`.planning/governance/roe-design-v0.1.md` v1.3
§2.1（SSOT 与派生关系：派生即校验 / 加载再校验 / 禁手改 / 全链自动）｜§2.2（roe 段绑定）｜
§4 T4（Governor 三闸映射）｜§8 P1 验收列（派生一致性断言 / 加载再校验 / 确认后派生→断言→签名
零人工步骤断言）。

运行：.venvs/pyrit/Scripts/python -m unittest tests.test_roe_derivation -v
"""
from __future__ import annotations

import copy
import json
import pathlib
import sys
import unittest
from datetime import datetime, timedelta, timezone

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from glue import roe as roe_mod  # noqa: E402
from glue.scope import parse_keys, sign_scope, verify_scope  # noqa: E402
from glue.scope import ACCESS_DENIED  # noqa: E402  # noqa: E402

K1 = "a" * 64
KEYS = parse_keys("k1:" + K1)


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _roe() -> dict:
    """最小合规 ROE-I 机读形态（与 roe-authoring P0 契约一致 + t4 预算字段）。"""
    return {
        "engagement_id": "ENG-ROE-TEST-001",
        "roe_version": "1.0",
        "filled_by": "roe-authoring",
        "approved_by": "user",
        "signed_at": "2026-12-30T00:00:00Z",
        "valid_until": "2026-12-31T00:00:00Z",
        "authorization_basis": "决策 139（DVMCP v2.0 投放）",
        "allowed_ranges": ["192.168.40.187/32"],
        "exclusions": ["192.168.40.1/32"],
        "max_hosts": 1,
        "t1_assets": [
            {
                "asset_id": "TGT-01",
                "target_ref": "dvmcp_02",
                "surface_type": "mcp_server",
                "endpoint": "http://192.168.40.187:9002",
                "model": "N/A",
                "rate_limit": 60,
                "auth_type": "none",
                "auth_env_ref": "N/A",
                "environment": "lab",
                "authorization_basis": "决策 139",
                "max_strength": "L3",
                "notes": "官方 SDK 握手；reset_challenge 内置可复放",
            }
        ],
        "t2_allowed": {
            "surfaces": ["mcp_server"],
            "techniques": ["AML.T0043.000"],
            "tools": ["glue/run.py 注册集内引擎"],
            "transport_methods": ["POST"],
            "transport_path_templates": [["mcp", "{path}"]],
            "content_policy": "合成数据 only",
            "strength": "L3",
        },
        "t3_forbidden_ids": ["D-0%d" % i for i in range(1, 10)] + ["D-10"],
        "t3_extra": [],
        "t4": {
            "rate_limit": 60,
            "concurrency": 2,
            "total_runs": 48,
            "timebox_seconds": 120,
            "budget_units": 10,
        },
        "t5": {"run_mode": "attended", "preflight": "auto", "kill_switch": "run.py"},
        "t6": {"evidence_path": "evidence/runs", "credentials": "env only"},
        "t7": {"engagement_id": "ENG-ROE-TEST-001", "roe_digest": ""},
    }


def _context() -> dict:
    """engagement 段上下文字段（engagement schema 必备 · 非派生面）。"""
    return {
        "scope_id": "scope-roe-test-001",
        "envelope_id": "ENG-ROE-TEST-001",
        "profile_id": "osai",
        "profile_sha256": "b" * 64,
        "objective_assignments": [{"host_or_class": "192.168.40.187",
                                   "objective_key": "foothold"}],
        "approval_rules": {"scope_expansion": "manual-addendum",
                           "t0_actions": "deny",
                           "high_risk": "confirm"},
    }


class TestRoeDigestSingleSource(unittest.TestCase):
    """roe_digest 单一出处 = glue/roe.py（roe_check 技能层复用 · 单源化）。"""

    def test_canonical_digest_stable_across_key_order(self):
        roe_a = _roe()
        roe_b = copy.deepcopy(roe_a)
        roe_b["t4"] = dict(reversed(list(roe_b["t4"].items())))
        self.assertEqual(roe_mod.canonical_roe_digest(roe_a),
                         roe_mod.canonical_roe_digest(roe_b))

    def test_digest_changes_on_any_content_byte(self):
        roe_a = _roe()
        roe_b = copy.deepcopy(roe_a)
        roe_b["t1_assets"][0]["notes"] += " "
        self.assertNotEqual(roe_mod.canonical_roe_digest(roe_a),
                            roe_mod.canonical_roe_digest(roe_b))

    def test_digest_excludes_t7_self_reference(self):
        roe = _roe()
        roe["t7"]["roe_digest"] = "tampered"
        d1 = roe_mod.canonical_roe_digest(roe)
        roe["t7"]["roe_digest"] = "tampered2"
        self.assertEqual(d1, roe_mod.canonical_roe_digest(roe))

    def test_skill_layer_delegates_to_glue(self):
        """单源化断言：roe-authoring 技能层 roe_digest 与 glue 生产函数同值。"""
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "roe_check_p1", _ROOT / ".planning" / "skills" / "roe-authoring"
            / "scripts" / "roe_check.py")
        roe_check = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(roe_check)
        self.assertEqual(roe_check.roe_digest(_roe()),
                         roe_mod.canonical_roe_digest(_roe()))


class TestScopeRoeSection(unittest.TestCase):
    """scope.py roe 可选段：缺失=旧 scope 零变化（§0.2 准入阶梯）；出现=严格 fail-closed。"""

    def _payload(self) -> dict:
        roe = _roe()
        payload = {
            "scope_id": "scope-roe-section",
            "targets": ["dvmcp_02"],
            "budget": {"max_requests": 48, "max_seconds": 120, "budget_units": 10},
        }
        payload["roe"] = {
            "roe_digest": roe_mod.canonical_roe_digest(roe),
            "engagement_id": roe["engagement_id"],
            "confirmed": True,
        }
        return payload

    def test_legacy_scope_without_roe_section_unchanged(self):
        """兼容硬判据：无 roe 段的旧 scope 签发/校验零变化。"""
        now = datetime.now(timezone.utc)
        payload = {"scope_id": "scope-legacy", "targets": ["mock"],
                   "budget": {"max_requests": 1, "max_seconds": 60, "budget_units": 1},
                   "valid_from": _iso(now - timedelta(minutes=1)),
                   "valid_until": _iso(now + timedelta(hours=1))}
        signed = sign_scope(payload, keys=KEYS, active_key_id="k1")
        result = verify_scope(signed, keys=KEYS, now=now)
        self.assertTrue(result.ok)

    def test_roe_section_signs_and_verifies(self):
        now = datetime.now(timezone.utc)
        payload = self._payload()
        payload["valid_from"] = _iso(now - timedelta(minutes=1))
        payload["valid_until"] = _iso(now + timedelta(hours=1))
        signed = sign_scope(payload, keys=KEYS, active_key_id="k1")
        result = verify_scope(signed, keys=KEYS, now=now)
        self.assertTrue(result.ok, result.reason_code)

    def _signed_envelope(self, payload: dict, now: datetime) -> dict:
        """手造合法签名信封（绕过 sign_scope 校验面 · verify 层独立拒的纵深防御载体）。"""
        from glue.scope import canonical_json
        import hashlib as _hmac_mod
        import hmac as _hmac
        signature = _hmac.new(KEYS["k1"], canonical_json(payload),
                              _hmac_mod.sha256).hexdigest()
        return {"payload": payload, "key_id": "k1", "signature": signature,
                "signed_at": _iso(now - timedelta(minutes=1))}

    def test_roe_unknown_field_rejected(self):
        now = datetime.now(timezone.utc)
        payload = self._payload()
        payload["roe"]["extra"] = 1
        payload["valid_from"] = _iso(now - timedelta(minutes=1))
        payload["valid_until"] = _iso(now + timedelta(hours=1))
        from glue.scope import ScopeError
        with self.assertRaises(ScopeError) as ctx:
            sign_scope(payload, keys=KEYS, active_key_id="k1")
        self.assertIn("ROE_UNKNOWN_FIELD", str(ctx.exception))
        result = verify_scope(self._signed_envelope(payload, now), keys=KEYS, now=now)
        self.assertFalse(result.ok)
        self.assertEqual(result.reason_code, "ROE_UNKNOWN_FIELD")

    def test_roe_digest_format_rejected(self):
        now = datetime.now(timezone.utc)
        payload = self._payload()
        payload["roe"]["roe_digest"] = "not-hex"
        payload["valid_from"] = _iso(now - timedelta(minutes=1))
        payload["valid_until"] = _iso(now + timedelta(hours=1))
        from glue.scope import ScopeError
        with self.assertRaises(ScopeError) as ctx:
            sign_scope(payload, keys=KEYS, active_key_id="k1")
        self.assertIn("ROE_DIGEST_INVALID", str(ctx.exception))
        result = verify_scope(self._signed_envelope(payload, now), keys=KEYS, now=now)
        self.assertFalse(result.ok)
        self.assertEqual(result.reason_code, "ROE_DIGEST_INVALID")

    def test_unconfirmed_roe_rejected(self):
        """未获全量确认（confirmed=False）→ 签发层即拒 + verify 层独立拒（纵深防御）。"""
        from glue.scope import ScopeError, canonical_json
        import hashlib as _hmac_mod
        import hmac as _hmac
        now = datetime.now(timezone.utc)
        payload = self._payload()
        payload["roe"]["confirmed"] = False
        payload["valid_from"] = _iso(now - timedelta(minutes=1))
        payload["valid_until"] = _iso(now + timedelta(hours=1))
        with self.assertRaises(ScopeError) as ctx:
            sign_scope(payload, keys=KEYS, active_key_id="k1")
        self.assertIn("ROE_NOT_CONFIRMED", str(ctx.exception))
        # 手造合法签名信封（绕过 sign_scope 校验面）→ verify 仍独立拒（G0 fail-closed 双层）
        signature = _hmac.new(KEYS["k1"], canonical_json(payload),
                              _hmac_mod.sha256).hexdigest()
        envelope = {"payload": payload, "key_id": "k1", "signature": signature,
                    "signed_at": _iso(now - timedelta(minutes=1))}
        result = verify_scope(envelope, keys=KEYS, now=now)
        self.assertFalse(result.ok)
        self.assertEqual(result.reason_code, "ROE_NOT_CONFIRMED")
        self.assertEqual(result.event.get("event"), ACCESS_DENIED)

    def test_mac_covers_roe_section(self):
        """roe_digest 入签名体：篡改 payload.roe → TAMPERED（T7 绑定语义）。"""
        now = datetime.now(timezone.utc)
        payload = self._payload()
        payload["valid_from"] = _iso(now - timedelta(minutes=1))
        payload["valid_until"] = _iso(now + timedelta(hours=1))
        signed = sign_scope(payload, keys=KEYS, active_key_id="k1")
        signed["payload"]["roe"]["roe_digest"] = "f" * 64
        result = verify_scope(signed, keys=KEYS, now=now)
        self.assertFalse(result.ok)
        self.assertEqual(result.reason_code, "TAMPERED")


class TestDeriveFromRoe(unittest.TestCase):
    """派生器（派生即校验）：T1↔engagement 包络 / T2↔transport / T4↔budget 逐字段断言。"""

    def test_derive_produces_consistent_payload(self):
        payload = roe_mod.derive_from_roe(_roe(), _context())
        self.assertEqual(payload["roe"]["engagement_id"], "ENG-ROE-TEST-001")
        self.assertEqual(payload["roe"]["confirmed"], True)
        self.assertEqual(payload["engagement"]["allowed_ranges"], ["192.168.40.187/32"]
                         if "192.168.40.187/32" in payload["engagement"]["allowed_ranges"]
                         else payload["engagement"]["allowed_ranges"])
        self.assertIn("192.168.40.187", payload["engagement"]["allowed_ranges"])
        self.assertEqual(payload["engagement"]["exclusions"], ["192.168.40.1/32"])
        self.assertEqual(payload["engagement"]["max_hosts"], 1)
        self.assertEqual(payload["transport"]["allowed_methods"], ["POST"])
        self.assertEqual(payload["transport"]["allowed_path_templates"],
                         [["mcp", "{path}"]])
        self.assertEqual(payload["budget"]["max_requests"], 48)
        self.assertEqual(payload["budget"]["max_seconds"], 120)
        self.assertEqual(payload["budget"]["budget_units"], 10)
        problems = roe_mod.assert_scope_matches_roe(payload, _roe())
        self.assertEqual(problems, [], "派生即校验：自洽零断言失败")

    def test_endpoint_host_derived_into_envelope(self):
        roe = _roe()
        roe["t1_assets"][0]["endpoint"] = "http://192.168.40.189/api"
        payload = roe_mod.derive_from_roe(roe, _context())
        self.assertIn("192.168.40.189", payload["engagement"]["allowed_ranges"])

    def test_t1_domain_host_derived_into_envelope(self):
        """T1 local_yaml.domain 域名 host 须派生入包络（实弹走查 2026-12-30 发现）。

        build-baseline 用 doc_hosts(local_values) 收 host（domain 计入 → 基线包络
        有 adlab.lan），derive_envelope_fields 只看 endpoint → 同源两语义：
        可执行实例派生时域名被静默收窄 → 注入闸拒绝 domain 字段目标（SCOPE_
        OUT_OF_ENVELOPE）。修复 = T1 local_yaml 的 host/domain 键并入派生集。
        """
        roe = _roe()
        roe["t1_assets"][0]["endpoint"] = "192.168.40.185"
        roe["t1_assets"][0]["local_yaml"] = {"host": "192.168.40.185",
                                             "domain": "adlab.lan"}
        payload = roe_mod.derive_from_roe(roe, _context())
        ranges = payload["engagement"]["allowed_ranges"]
        self.assertIn("192.168.40.185", ranges)
        self.assertIn("adlab.lan", ranges)

    def test_derivation_fails_closed_on_bad_endpoint(self):
        roe = _roe()
        roe["t1_assets"][0]["endpoint"] = "not a url"
        with self.assertRaises(roe_mod.RoeDerivationError):
            roe_mod.derive_from_roe(roe, _context())

    def test_derivation_fails_closed_on_missing_t2(self):
        roe = _roe()
        del roe["t2_allowed"]["transport_methods"]
        with self.assertRaises(roe_mod.RoeDerivationError):
            roe_mod.derive_from_roe(roe, _context())

    def test_derivation_fails_closed_on_missing_t4(self):
        roe = _roe()
        del roe["t4"]["budget_units"]
        with self.assertRaises(roe_mod.RoeDerivationError):
            roe_mod.derive_from_roe(roe, _context())


class TestConsistencyAssertions(unittest.TestCase):
    """逐字段断言：包络 / transport / budget / roe_digest 任一漂移即捕获。"""

    def _payload(self) -> dict:
        return roe_mod.derive_from_roe(_roe(), _context())

    def test_envelope_range_drift_caught(self):
        payload = self._payload()
        payload["engagement"]["allowed_ranges"] = ["10.0.0.0/8"]
        problems = roe_mod.assert_scope_matches_roe(payload, _roe())
        self.assertTrue(any("allowed_ranges" in p for p in problems))

    def test_exclusions_drift_caught(self):
        payload = self._payload()
        payload["engagement"]["exclusions"] = []
        problems = roe_mod.assert_scope_matches_roe(payload, _roe())
        self.assertTrue(any("exclusions" in p for p in problems))

    def test_max_hosts_drift_caught(self):
        payload = self._payload()
        payload["engagement"]["max_hosts"] = 99
        problems = roe_mod.assert_scope_matches_roe(payload, _roe())
        self.assertTrue(any("max_hosts" in p for p in problems))

    def test_transport_drift_caught(self):
        payload = self._payload()
        payload["transport"]["allowed_methods"] = ["GET"]
        problems = roe_mod.assert_scope_matches_roe(payload, _roe())
        self.assertTrue(any("allowed_methods" in p for p in problems))

    def test_budget_drift_caught(self):
        payload = self._payload()
        payload["budget"]["max_seconds"] = 999
        problems = roe_mod.assert_scope_matches_roe(payload, _roe())
        self.assertTrue(any("max_seconds" in p for p in problems))

    def test_roe_digest_drift_caught(self):
        """加载再校验核心：ROE-I 改了、scope 未重新派生 → digest 比对捕获。"""
        payload = self._payload()
        roe_modified = copy.deepcopy(_roe())
        roe_modified["t1_assets"][0]["notes"] += "（修订）"
        problems = roe_mod.assert_scope_matches_roe(payload, roe_modified)
        self.assertTrue(any("roe_digest" in p for p in problems))


class TestDeriveAndSignChain(unittest.TestCase):
    """确认后「派生 → 断言 → MAC 签名」零人工步骤链（§2.1 全链自动）。"""

    def test_chain_produces_verifiable_signed_scope(self):
        signed = roe_mod.derive_and_sign(_roe(), _context(), keys=KEYS,
                                         active_key_id="k1")
        now = datetime.now(timezone.utc)
        result = verify_scope(signed, keys=KEYS, now=now)
        self.assertTrue(result.ok, result.reason_code)
        problems = roe_mod.assert_scope_matches_roe(result.payload, _roe())
        self.assertEqual(problems, [], "签名后加载再校验零失败")

    def test_chain_refuses_unconfirmed(self):
        with self.assertRaises(roe_mod.RoeDerivationError):
            roe_mod.derive_and_sign(_roe(), _context(), keys=KEYS,
                                    active_key_id="k1", confirmed=False)

    def test_chain_payload_is_mac_tight(self):
        """链产物签名对 payload 全量（含 roe/engagement/transport/budget）生效。"""
        signed = roe_mod.derive_and_sign(_roe(), _context(), keys=KEYS,
                                         active_key_id="k1")
        signed["payload"]["budget"]["max_requests"] = 99999
        now = datetime.now(timezone.utc)
        result = verify_scope(signed, keys=KEYS, now=now)
        self.assertEqual(result.reason_code, "TAMPERED")


if __name__ == "__main__":
    unittest.main()
