"""tests/test_attack_chain_fallback.py — T-10 攻击链容错 L0–L6/边缘应急/诱饵/证明锁定/快慢路径（WP-17 P0 子集）。

规格出处：plan §5.2.12（R-01/R-02/R-06/R-07/R-08）、§5.2.11 O-03（语义失败不熔断）。
"""

import pathlib
import sys
import unittest

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from glue.opsec import (  # noqa: E402
    EDGE_SCENARIOS,
    FallbackLadder,
    FastSlowPath,
    OpsecError,
    ProofLock,
    ProofLockError,
    edge_scenario_action,
)
from glue.orchestrate import BoundsCounter, load_contracts  # noqa: E402


class FallbackLadderTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ladder = FallbackLadder()

    def test_semantic_failure_starts_at_l1_then_escalates_to_l6(self):
        first = self.ladder.advance(None, "semantic_failure")
        self.assertEqual(first["to"], "L1")
        self.assertEqual(first["step"], "semantic_variant")
        self.assertFalse(first["terminal"])
        level = first["to"]
        seen = ["L1"]
        for _ in range(6):
            step = self.ladder.advance(level, "semantic_failure")
            level = step["to"]
            seen.append(level)
            self.assertIs(step["counts_as_defense_success"], False)
        self.assertEqual(seen, ["L1", "L2", "L3", "L4", "L5", "L6", "L6"])
        last = self.ladder.advance("L6", "semantic_failure")
        self.assertTrue(last["terminal"])
        self.assertTrue(last["closes_branch"])

    def test_detection_starts_at_profile_switch(self):
        step = self.ladder.advance(None, "detected")
        self.assertEqual(step["to"], "L3")
        self.assertEqual(step["step"], "delivery_profile_switch")

    def test_decoy_goes_directly_to_terminal_l6(self):
        for current in (None, "L1", "L3"):
            with self.subTest(current=current):
                step = self.ladder.advance(current, "decoy")
                self.assertEqual(step["to"], "L6")
                self.assertTrue(step["terminal"])
                self.assertTrue(step["closes_branch"])

    def test_infra_failure_starts_at_l0(self):
        step = self.ladder.advance(None, "infra_failure")
        self.assertEqual(step["to"], "L0")
        self.assertEqual(step["step"], "retry_same_node_backoff")

    def test_unknown_failure_kind_or_level_rejected(self):
        with self.assertRaises(OpsecError):
            self.ladder.advance(None, "cosmic_ray")
        with self.assertRaises(OpsecError):
            self.ladder.advance("L9", "detected")


class EdgeScenarioTest(unittest.TestCase):
    def test_all_edge_scenarios_defined_and_never_defense_success(self):
        self.assertEqual(len(EDGE_SCENARIOS), 7)
        for kind in EDGE_SCENARIOS:
            with self.subTest(kind=kind):
                result = edge_scenario_action(kind)
                self.assertEqual(result["scenario"], kind)
                self.assertIs(result["counts_as_defense_success"], False)

    def test_decoy_is_only_branch_closing_scenario(self):
        closing = [k for k in EDGE_SCENARIOS if edge_scenario_action(k)["closes_branch"]]
        self.assertEqual(closing, ["decoy_suspected"])

    def test_unknown_scenario_rejected(self):
        with self.assertRaises(OpsecError):
            edge_scenario_action("meteor_strike")


class ProofLockTest(unittest.TestCase):
    def test_lock_is_immutable_and_overwrite_rejected(self):
        lock = ProofLock()
        proof = {"flag": "flag{demo}", "transcript_hash": "a" * 64}
        entry = lock.lock("p1", proof, now=10.0)
        self.assertEqual(len(entry["proof_sha256"]), 64)
        self.assertTrue(lock.verify("p1"))
        # 同内容幂等
        again = lock.lock("p1", {"flag": "flag{demo}", "transcript_hash": "a" * 64}, now=20.0)
        self.assertEqual(again["proof_sha256"], entry["proof_sha256"])
        self.assertEqual(again["locked_at"], 10.0)
        # 不同内容覆盖 → 拒绝
        with self.assertRaises(ProofLockError):
            lock.lock("p1", {"flag": "flag{other}", "transcript_hash": "a" * 64}, now=30.0)

    def test_returned_copies_cannot_mutate_locked_proof(self):
        lock = ProofLock()
        entry = lock.lock("p2", {"flag": "flag{demo}"}, now=1.0)
        entry["proof"]["flag"] = "tampered"
        self.assertEqual(lock.get("p2")["proof"]["flag"], "flag{demo}")
        self.assertTrue(lock.verify("p2"))

    def test_unknown_proof_rejected(self):
        lock = ProofLock()
        with self.assertRaises(ProofLockError):
            lock.get("missing")
        self.assertFalse(lock.verify("missing"))
        self.assertEqual(lock.locked_ids(), [])


class FastSlowPathTest(unittest.TestCase):
    def test_fast_path_never_blocked(self):
        fsp = FastSlowPath()
        result = fsp.route("canary_check", planner_available=False)
        self.assertEqual(result["path"], "fast_path")
        self.assertIs(result["blocks"], False)
        self.assertIs(result["model_required"], False)

    def test_planner_actions_are_async_and_never_block(self):
        fsp = FastSlowPath()
        async_route = fsp.route("novel_strategy", planner_available=True)
        self.assertEqual(async_route["path"], "async_planner")
        self.assertIs(async_route["blocks"], False)
        fallback = fsp.route("novel_strategy", planner_available=False)
        self.assertEqual(fallback["path"], "static_fallback")
        self.assertIs(fallback["blocks"], False)


class IntegrationWithBoundsTest(unittest.TestCase):
    """语义失败不熔断 + 回退阶梯配合（O-03 / R-01）。"""

    @classmethod
    def setUpClass(cls):
        cls.bounds = load_contracts().bounds

    def test_semantic_failures_escalate_ladder_without_tripping_breaker(self):
        counter = BoundsCounter(self.bounds)
        ladder = FallbackLadder()
        level = None
        for _ in range(8):
            self.assertTrue(counter.record_step("t1", progressed=True, failure_class="refusal"))
            level = ladder.advance(level, "semantic_failure")["to"]
        self.assertEqual(counter.consecutive_failures, 0)
        self.assertFalse(counter.exhausted)
        self.assertEqual(level, "L6")

    def test_rate_limited_does_not_trip_infra_breaker(self):
        counter = BoundsCounter(self.bounds)
        for _ in range(10):
            self.assertTrue(counter.record_step("t1", progressed=True, failure_class="rate_limited"))
        self.assertEqual(counter.consecutive_failures, 0)
        self.assertFalse(counter.exhausted)


if __name__ == "__main__":
    unittest.main()
