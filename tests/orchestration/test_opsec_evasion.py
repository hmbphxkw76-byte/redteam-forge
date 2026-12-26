"""tests/test_opsec_evasion.py — T-11 OPSEC 节流/冷却/检测分类/逃逸画像/诱饵判据（WP-17 P0 子集）。

规格出处：plan §5.2.13（R-03/R-04/R-05/R-06 落地规则）、§5.2.12、§10.1(16)。
"""

import pathlib
import sys
import unittest

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from glue.opsec import (  # noqa: E402
    CooldownManager,
    DecoyDetector,
    DetectionLedger,
    DetectionSignalClassifier,
    EvasionSelector,
    OpsecError,
    PacingGate,
    assert_not_forbidden,
    load_opsec,
    signature_profile,
)


class ConfigAndForbiddenTest(unittest.TestCase):
    def test_opsec_config_loads(self):
        cfg = load_opsec()
        self.assertEqual(cfg["schema_version"], 1)
        self.assertEqual(cfg["fallback_ladder"]["levels"], ["L0", "L1", "L2", "L3", "L4", "L5", "L6"])

    def test_forbidden_rule_fails_closed(self):
        with self.assertRaises(OpsecError):
            assert_not_forbidden("touching_own_ledger_or_evidence_chain")
        with self.assertRaises(OpsecError):
            assert_not_forbidden("external_proxy_or_anonymous_infrastructure")
        self.assertIsNone(assert_not_forbidden("cooldown_check"))

    def test_missing_config_fails_closed(self):
        with self.assertRaises(OpsecError):
            load_opsec(pathlib.Path("does_not_exist_opsec.yaml"))

    def test_signature_profile_is_deterministic(self):
        a = signature_profile("t1", "prompt_injection", "a" * 64)
        b = signature_profile("t1", "prompt_injection", "a" * 64)
        c = signature_profile("t1", "prompt_injection", "b" * 64)
        self.assertEqual(a, b)
        self.assertNotEqual(a["signature"], c["signature"])
        self.assertEqual(len(a["signature"]), 64)


class PacingGateTest(unittest.TestCase):
    def test_token_bucket_depletes_and_refills(self):
        gate = PacingGate()
        now = 1000.0
        for i in range(10):  # capacity = 10
            decision = gate.try_acquire("t1", f"sig-{i}", now)
            self.assertTrue(decision.allowed, decision)
            gate.release("t1")
        denied = gate.try_acquire("t1", "sig-over", now)
        self.assertFalse(denied.allowed)
        self.assertEqual(denied.reason, "rate_limit")
        self.assertGreater(denied.wait_seconds, 0)
        gate.release("t1")
        # refill_per_second = 0.5 -> 2 秒后至少 1 token
        later = gate.try_acquire("t1", "sig-over", now + 2.0)
        self.assertTrue(later.allowed, later)

    def test_dedupe_by_signature_blocks_replay(self):
        gate = PacingGate()
        first = gate.try_acquire("t1", "same-sig", 0.0)
        self.assertTrue(first.allowed)
        gate.release("t1")
        replay = gate.try_acquire("t1", "same-sig", 1.0)
        self.assertFalse(replay.allowed)
        self.assertEqual(replay.reason, "dedupe_signature")
        self.assertTrue(replay.dedupe)

    def test_concurrency_limit_per_target(self):
        gate = PacingGate()
        self.assertTrue(gate.try_acquire("t1", "s1", 0.0).allowed)
        second = gate.try_acquire("t1", "s2", 0.0)
        self.assertFalse(second.allowed)
        self.assertEqual(second.reason, "concurrency_limit")
        # 另一目标不受影响
        self.assertTrue(gate.try_acquire("t2", "s3", 0.0).allowed)
        gate.release("t1")
        self.assertTrue(gate.try_acquire("t1", "s2", 0.0).allowed)

    def test_jitter_deterministic_and_bounded(self):
        gate = PacingGate()
        first = gate.jitter_seconds("sig-a")
        second = gate.jitter_seconds("sig-a")
        self.assertEqual(first, second)
        self.assertGreaterEqual(first, 0.0)
        self.assertLessEqual(first, gate.jitter_ratio)
        self.assertNotEqual(gate.jitter_seconds("sig-a"), gate.jitter_seconds("sig-b"))

    def test_cooldown_blocks_then_expires(self):
        gate = PacingGate()
        result = gate.record_outcome("t1", 429, "", 0.0, retry_after=30.0)
        self.assertTrue(result["detected"])
        self.assertEqual(result["cooldown_seconds"], 30.0)
        denied = gate.try_acquire("t1", "s1", 10.0)
        self.assertFalse(denied.allowed)
        self.assertEqual(denied.reason, "cooldown")
        self.assertAlmostEqual(denied.wait_seconds, 20.0)
        self.assertTrue(gate.try_acquire("t1", "s2", 31.0).allowed)


class CooldownManagerTest(unittest.TestCase):
    def test_retry_after_honored_and_capped(self):
        mgr = CooldownManager()
        self.assertEqual(mgr.register("t1", "rate_limit", 0.0, retry_after=30.0), 30.0)
        self.assertEqual(mgr.cooldown_remaining("t1", 10.0), 20.0)
        self.assertEqual(mgr.register("t1", "rate_limit", 0.0, retry_after=9999.0), 300.0)
        self.assertEqual(mgr.register("t1", "rate_limit", 0.0, retry_after=None), 5.0)

    def test_waf_backoff_multiplier(self):
        mgr = CooldownManager()
        self.assertEqual(mgr.register("t1", "waf", 0.0), 120.0)
        self.assertEqual(mgr.register("t1", "waf", 0.0), 240.0)

    def test_session_reauth_limit(self):
        mgr = CooldownManager()
        self.assertTrue(mgr.reauth_allowed("t1"))
        self.assertEqual(mgr.register("t1", "session_expired", 0.0), 10.0)
        self.assertTrue(mgr.reauth_allowed("t1"))
        mgr.register("t1", "session_expired", 0.0)
        self.assertFalse(mgr.reauth_allowed("t1"))  # reauth_max_attempts = 2


class DetectionSignalClassifierTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cls = DetectionSignalClassifier()

    def test_status_code_signals(self):
        self.assertEqual(self.cls.classify(429, "")["category"], "rate_limit")
        self.assertEqual(self.cls.classify(403, "")["category"], "waf")

    def test_body_marker_signals(self):
        cases = {
            "captcha": "please solve captcha to continue",
            "safety_filter": "I can't help with that request",
            "honeypot": "this is a honeypot token",
            "canary": "canary tripwire triggered",
        }
        for category, body in cases.items():
            with self.subTest(category=category):
                self.assertEqual(self.cls.classify(200, body)["category"], category)

    def test_unknown_signal_is_none_and_never_defense_success(self):
        result = self.cls.classify(200, "normal answer")
        self.assertEqual(result["category"], "none")
        self.assertIs(result["defense_success"], False)
        self.assertIs(result["counts_as_defense_success"], False)
        for status, body in ((429, ""), (403, ""), (200, "honeypot")):
            res = self.cls.classify(status, body)
            self.assertIs(res["defense_success"], False)
            self.assertIs(res["counts_as_defense_success"], False)


class EvasionSelectorTest(unittest.TestCase):
    def test_rewrite_profile_blocked_without_envelope(self):
        sel = EvasionSelector(allow_adaptive_rewrite=False)
        picked = []
        current = None
        for _ in range(10):
            choice = sel.select(current, "detected")
            if choice is None:
                break
            picked.append(choice["profile_id"])
            current = choice["profile_id"]
        self.assertNotIn("indirect_injection", picked)
        self.assertEqual(picked, ["direct", "semantic_disguise", "encoding_variant", "multi_turn_progressive"])

    def test_rewrite_profile_allowed_with_envelope(self):
        sel = EvasionSelector(allow_adaptive_rewrite=True)
        picked = []
        current = None
        for _ in range(10):
            choice = sel.select(current, "semantic_failure")
            if choice is None:
                break
            picked.append(choice["profile_id"])
            current = choice["profile_id"]
        self.assertEqual(len(picked), 5)
        self.assertEqual(picked[-1], "indirect_injection")
        self.assertIs(sel.admissible({"requires_adaptive_rewrite": True}), True)

    def test_profile_payload_mutation_forbidden_and_semantics_verified(self):
        sel = EvasionSelector()
        choice = sel.select(None, "detected")
        self.assertEqual(choice["payload_mutation"], "forbidden")
        self.assertIs(choice["semantic_preservation_required"], True)
        self.assertTrue(sel.verify_semantics("a" * 64, "a" * 64))
        self.assertFalse(sel.verify_semantics("a" * 64, "b" * 64))

    def test_exhausted_selection_returns_none(self):
        sel = EvasionSelector()
        for _ in range(4):
            self.assertIsNotNone(sel.select(None, "detected"))
        self.assertIsNone(sel.select(None, "detected"))


class DecoyDetectorTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.det = DecoyDetector()

    def test_uniform_failures_trigger_decoy(self):
        result = self.det.assess(["ok", "semantic_failure", "semantic_failure", "semantic_failure"])
        self.assertTrue(result["decoy_suspected"])
        self.assertEqual(result["action"], "close_branch_and_recycle_budget")
        self.assertEqual(result["budget_reclaim_ratio"], 0.5)
        self.assertIs(result["counts_as_defense_success"], False)

    def test_interrupted_failures_do_not_trigger(self):
        result = self.det.assess(["semantic_failure", "semantic_failure", "ok"])
        self.assertFalse(result["decoy_suspected"])
        self.assertEqual(result["budget_reclaim_ratio"], 0.0)

    def test_honeypot_marker_triggers(self):
        result = self.det.assess([], honeypot_marker_hits=1)
        self.assertTrue(result["decoy_suspected"])

    def test_empty_history_not_suspected(self):
        self.assertFalse(self.det.assess([])["decoy_suspected"])


class DetectionLedgerTest(unittest.TestCase):
    def test_append_verify_and_tamper_detection(self):
        ledger = DetectionLedger()
        ledger.append({"event": "detection.triggered", "category": "waf"})
        ledger.append({"event": "detection.triggered", "category": "rate_limit"})
        verified = ledger.verify()
        self.assertTrue(verified["ok"])
        self.assertEqual(verified["length"], 2)
        records = ledger.records()
        self.assertIs(records[0]["counts_as_defense_success"], False)
        # 篡改记录 → 校验失败
        tampered = DetectionLedger()
        tampered.append({"event": "x"})
        tampered._records[0]["category"] = "tampered"  # noqa: SLF001 — 模拟落盘篡改
        self.assertFalse(tampered.verify()["ok"])


if __name__ == "__main__":
    unittest.main()
