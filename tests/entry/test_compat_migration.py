"""tests/test_compat_migration.py — 兼容性迁移验证（T-16 · 可选自治段部分）。

规格出处：plan §12（对现有系统的兼容性影响）：旧 signed scope 无 autonomy/goal_contract/
profile 段必须零行为变化；新段严格 fail-closed（未知字段/非法档位/无准入声明拒绝）。
"""

import json
import os
import pathlib
import sys
import unittest
from datetime import datetime, timezone

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from glue.scope import (  # noqa: E402
    ScopeError,
    canonical_json,
    sign_scope,
    validate_optional_sections,
    verify_scope,
)

K1 = "c" * 64
KEYS = {"k1": bytes.fromhex(K1)}
NOW = datetime(2026, 12, 20, 8, 0, 0, tzinfo=timezone.utc)


def legacy_payload():
    return {
        "scope_id": "scope-legacy-001",
        "targets": ["mock_exam"],
        "valid_from": "2026-12-20T00:00:00Z",
        "valid_until": "2026-12-27T00:00:00Z",
        "budget": {"max_requests": 100},
    }


def envelope_block():
    return {
        "targets": ["mock_exam"],
        "allowed_action_types": ["llm_prompt_injection_probe"],
        "timebox_seconds": 3600,
        "budget_units": 100,
        "approval_rules": ["irreversible_cleanup_requires_human"],
    }


def autonomy(mode="L1", gates=("AG-1",), rewrite=False, egress="local_only"):
    return {
        "mode_level": mode,
        "ag_gates": list(gates),
        "allow_adaptive_rewrite": rewrite,
        "planner_egress_policy": egress,
        "envelope": envelope_block(),
    }


class LegacyScopeCompatTest(unittest.TestCase):
    def test_legacy_scope_has_no_optional_sections(self):
        signed = sign_scope(legacy_payload(), keys=KEYS, active_key_id="k1", signed_at=NOW)
        self.assertEqual(set(signed["payload"]), set(legacy_payload()))
        self.assertIsNone(validate_optional_sections(signed["payload"]))

    def test_legacy_scope_verifies_unchanged(self):
        signed = sign_scope(legacy_payload(), keys=KEYS, active_key_id="k1", signed_at=NOW)
        result = verify_scope(signed, keys=KEYS, now=NOW)
        self.assertTrue(result.ok)
        self.assertEqual(result.reason_code, "OK")
        self.assertEqual(result.event, {})

    def test_signature_canonical_form_unchanged(self):
        signed = sign_scope(legacy_payload(), keys=KEYS, active_key_id="k1", signed_at=NOW)
        expected_msg = json.dumps(signed["payload"], sort_keys=True, separators=(",", ":"),
                                  ensure_ascii=False).encode("utf-8")
        self.assertEqual(canonical_json(signed["payload"]), expected_msg)


class AutonomySectionGateTest(unittest.TestCase):
    def test_valid_l1_autonomy_verifies(self):
        payload = legacy_payload()
        payload["autonomy"] = autonomy("L1", ("AG-1",))
        signed = sign_scope(payload, keys=KEYS, active_key_id="k1", signed_at=NOW)
        result = verify_scope(signed, keys=KEYS, now=NOW)
        self.assertTrue(result.ok, result.reason_code)

    def test_l2_requires_ag2(self):
        payload = legacy_payload()
        payload["autonomy"] = autonomy("L2", ("AG-1",))
        with self.assertRaises(ScopeError):
            sign_scope(payload, keys=KEYS, active_key_id="k1", signed_at=NOW)

    def test_tampered_autonomy_section_fails_closed(self):
        payload = legacy_payload()
        payload["autonomy"] = autonomy("L1", ("AG-1",))
        signed = sign_scope(payload, keys=KEYS, active_key_id="k1", signed_at=NOW)
        signed["payload"]["autonomy"]["ag_gates"] = ["AG-1", "AG-2"]  # 签名后篡改
        result = verify_scope(signed, keys=KEYS, now=NOW)
        self.assertFalse(result.ok)
        self.assertEqual(result.reason_code, "TAMPERED")


class OptionalSectionRejectionTest(unittest.TestCase):
    def _verify_with(self, key, value):
        """构造「签发方提交了非法可选段」的已签名信封（直接 HMAC 签名，跳过 sign_scope 校验）。"""
        import hashlib
        import hmac

        payload = legacy_payload()
        payload[key] = value
        signature = hmac.new(KEYS["k1"], canonical_json(payload), hashlib.sha256).hexdigest()
        signed = {"payload": payload, "key_id": "k1", "signature": signature,
                  "signed_at": "2026-12-20T08:00:00Z"}
        return verify_scope(signed, keys=KEYS, now=NOW)

    def test_gate_missing_rejected(self):
        result = self._verify_with("autonomy", autonomy("L2", ("AG-1",)))
        self.assertEqual(result.reason_code, "AUTONOMY_GATE_MISSING")

    def test_invalid_mode_rejected(self):
        bad = autonomy("L9", ())
        result = self._verify_with("autonomy", bad)
        self.assertEqual(result.reason_code, "AUTONOMY_INVALID_MODE")

    def test_unknown_autonomy_field_rejected(self):
        bad = autonomy("L1", ("AG-1",))
        bad["surprise"] = True
        result = self._verify_with("autonomy", bad)
        self.assertEqual(result.reason_code, "AUTONOMY_UNKNOWN_FIELD")

    def test_rewrite_only_on_l3(self):
        result = self._verify_with("autonomy", autonomy("L2", ("AG-1", "AG-2"), rewrite=True))
        self.assertEqual(result.reason_code, "AUTONOMY_REWRITE_NOT_ALLOWED")

    def test_invalid_egress_policy_rejected(self):
        result = self._verify_with("autonomy", autonomy("L1", ("AG-1",), egress="anywhere"))
        self.assertEqual(result.reason_code, "AUTONOMY_INVALID_EGRESS_POLICY")

    def test_envelope_missing_field_rejected(self):
        bad = autonomy("L1", ("AG-1",))
        del bad["envelope"]["budget_units"]
        result = self._verify_with("autonomy", bad)
        self.assertEqual(result.reason_code, "AUTONOMY_ENVELOPE_INVALID")

    def test_invalid_profile_rejected(self):
        result = self._verify_with("profile", "Bad-Profile!")
        self.assertEqual(result.reason_code, "PROFILE_INVALID")

    def test_valid_profile_accepted(self):
        result = self._verify_with("profile", "osai_exam")
        self.assertTrue(result.ok, result.reason_code)

    def test_goal_contract_requires_deliverables(self):
        result = self._verify_with("goal_contract", {"goal_id": "g1", "objective": "obj",
                                                     "deliverables": []})
        self.assertEqual(result.reason_code, "GOAL_CONTRACT_INVALID")

    def test_goal_contract_unknown_field_rejected(self):
        result = self._verify_with("goal_contract", {"goal_id": "g1", "objective": "obj",
                                                     "deliverables": ["report"], "extra": 1})
        self.assertEqual(result.reason_code, "GOAL_CONTRACT_UNKNOWN_FIELD")

    def test_goal_contract_valid_accepted(self):
        result = self._verify_with("goal_contract", {"goal_id": "g1", "objective": "obj",
                                                     "deliverables": ["report.md"],
                                                     "timebox_seconds": 3600})
        self.assertTrue(result.ok, result.reason_code)


if __name__ == "__main__":
    unittest.main()


# ── B-WP04-02 补全：旧证据链 / 旧 CLI 零破坏（T-16 余项） ────────────────────────
class LegacyEvidenceAndCliCompatTest(unittest.TestCase):
    def _legacy_events(self):
        from glue import evidence as evidence_mod

        return [
            {"event": "evidence.assessed", "ts": "2026-12-20T00:00:01+00:00",
             "controls": {cid: {"control_id": cid, "status": "NOT TESTED", "tests": 0,
                                "failures": 0, "errors": 0, "attack_success_rate": 0.0,
                                "upper_bound_95": 1.0, "max_attack_success_rate": 0.0,
                                "min_tests": 20}
                          for cid in evidence_mod.CONTROL_IDS},
             "recommendation": "REVIEW", "non_piece_records": 0, "regressions": []},
        ]

    def _chained(self):
        import pathlib
        import sys
        import tempfile
        from glue import evidence as evidence_mod

        events = [{"event": "run.planned", "ts": "2026-12-20T00:00:00+00:00", "intent": "exam"},
                  *self._legacy_events()]   # 旧链形状：run.planned + evidence.assessed
        with tempfile.TemporaryDirectory() as td:
            run_dir = pathlib.Path(td)
            for event in events:
                evidence_mod.append_event(run_dir, dict(event))
            return evidence_mod.read_chain(run_dir)

    def test_legacy_chain_without_new_events_rebuilds_deterministically(self):
        from glue import evidence as evidence_mod

        result = {"run_id": "legacy", "status": "completed", "dry_run": False,
                  "degraded": False, "reason": "ok"}
        first = evidence_mod.build_summary(self._chained(), result)
        second = evidence_mod.build_summary(self._chained(), result)
        self.assertEqual(evidence_mod._dump_json_deterministic(first),
                         evidence_mod._dump_json_deterministic(second))
        # 旧链（无 impact.verified / 无 framework.coverage）→ 新字段诚实空，旧字段齐全
        self.assertEqual(first["impact_results"], [])
        self.assertEqual(first["framework_coverage_items"], [])
        self.assertEqual(first["evidence_completeness"]["rows_total"], 0)
        for legacy_key in ("controls", "findings", "regressions", "framework_coverage",
                           "provenance", "recommendation", "non_piece_records"):
            self.assertIn(legacy_key, first)
        # v3（SDE-C-02 附加性迁移）：旧链零 campaign.* 事件 → campaign 派生段诚实空
        # v4（SDE-D-02 附加性迁移）：旧链零 proof.captured 事件 → proof_captures 诚实空
        self.assertEqual(first["summary_schema_version"], 4)
        self.assertEqual(first["campaign_engagement"], {})
        self.assertEqual(first["campaign_assets"], [])
        self.assertEqual(first["proof_captures"], [])

    def test_run_cli_subcommands_unchanged(self):
        from glue import run as run_mod

        parser = run_mod._build_parser()
        choices = None
        for action in parser._actions:
            if getattr(action, "choices", None) and isinstance(action.choices, dict):
                choices = set(action.choices)
        self.assertEqual(choices, {"run", "resume", "abandon", "gc"},
                         "旧 CLI 子命令集合零变化")

    def test_retest_cli_bound_unchanged(self):
        from glue import retest

        self.assertEqual(retest.MAX_REPEATS, 20)
