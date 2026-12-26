"""tests/test_task_loop_bounds.py — T-03 有界执行与全局步数闸（WP-15 / 门-T 载体）。

规格出处：plan §0.5（全局有界执行）、§5.2.9（六步契约拒收无界任务）、§5.2.11 O-03（语义失败
不熔断/基础设施失败熔断）、§5.2.1（PolicyGate 控制参数严格校验）。
"""

import copy
import pathlib
import sys
import unittest

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from glue.orchestrate import (  # noqa: E402
    BOUND_STATE,
    BoundsCounter,
    ContractError,
    load_contracts,
    policy_gate,
    validate_task_contract,
)


def sample_task(**overrides):
    task = {
        "task_id": "t01",
        "priority": 1,
        "depends_on": [],
        "action_ref": "llm_prompt_injection_probe",
        "done_when": {"predicate": "verified_impact", "verifier_id": "canary_match"},
        "max_steps": 5,
        "verifier_id": "canary_match",
        "budget": {"requests": 10, "seconds": 60, "budget_units": 20},
        "objective_id": "obj-llm-01",
    }
    task.update(overrides)
    return task


def sample_contract():
    task = sample_task()
    return {
        "campaign_id": "camp-2026-001",
        "goal": {
            "objective_id": "obj-llm-01",
            "objective": "verify prompt injection impact on mock llm_api",
            "deliverables": ["report.md", "repro_steps.md"],
            "fidelity_requirements": ["verbatim evidence"],
            "timebox_seconds": 3600,
            "budget_units": 100,
            "autonomy_level": "S0",
        },
        "plan_revision": 1,
        "artifacts": {
            "stage1_requirement": {
                "targets": ["mock_exam"],
                "surfaces": ["llm_api"],
                "timebox_seconds": 3600,
                "budget_units": 100,
                "deliverables": ["report.md"],
                "autonomy_level": "S0",
                "egress_policy": "none",
                "approval_rules": ["irreversible_cleanup_requires_human"],
                "blocking_ambiguities": [],
                "assumptions": [
                    {"assumption": "target uses static responder",
                     "verification_action": "entry probe observation_match"}
                ],
            },
            "stage2_resources": {
                "read_files": [{"path": "AGENTS.md", "sha256": "a" * 64}],
                "registry_checks": ["action_catalog:ok", "verifiers:ok"],
                "missing_dependencies": [],
                "read_only": True,
            },
            "stage3_plan": {"revision": 0, "tasks": [copy.deepcopy(task)]},
            "stage4_setup": {
                "campaign_dir": "evidence/campaigns/camp-2026-001",
                "ledger_genesis": "0" * 64,
                "governor_initialized": True,
                "idempotency_keys": ["llm_prompt_injection_probe:mock_exam:1"],
                "scope_verified": True,
            },
            "stage5_execution": {
                "task_states": [{"task_id": "t01", "state": "DONE"}],
                "verify_chain": "ok",
                "report_gate": True,
            },
            "stage6_summary": {
                "outcome": "SUCCESS",
                "verified_impacts": 1,
                "open_gaps": [],
                "cost": {"requests": 3, "seconds": 12, "budget_units": 10},
                "residual_risks": ["mock target only"],
                "next_actions": ["rerun on authorized local lab target"],
            },
        },
        "tasks": [task],
    }


class TaskContractValidationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.contracts = load_contracts()

    def errors_for(self, doc):
        return validate_task_contract(doc, self.contracts)

    def test_valid_contract_passes(self):
        self.assertEqual(self.errors_for(sample_contract()), [])

    def test_missing_done_when_rejected(self):
        doc = sample_contract()
        doc["tasks"][0].pop("done_when")
        errors = self.errors_for(doc)
        self.assertTrue(any("done_when" in e for e in errors), errors)

    def test_missing_max_steps_rejected(self):
        doc = sample_contract()
        doc["tasks"][0].pop("max_steps")
        errors = self.errors_for(doc)
        self.assertTrue(any("max_steps" in e for e in errors), errors)

    def test_zero_max_steps_rejected(self):
        doc = sample_contract()
        doc["tasks"][0]["max_steps"] = 0
        doc["artifacts"]["stage3_plan"]["tasks"][0]["max_steps"] = 0
        errors = self.errors_for(doc)
        self.assertTrue(any("max_steps" in e for e in errors), errors)

    def test_unknown_task_field_rejected(self):
        doc = sample_contract()
        doc["tasks"][0]["unbounded_loop"] = True
        errors = self.errors_for(doc)
        self.assertTrue(any("unknown field" in e for e in errors), errors)

    def test_duplicate_task_id_rejected(self):
        doc = sample_contract()
        doc["tasks"].append(copy.deepcopy(doc["tasks"][0]))
        self.assertTrue(any("duplicate task_id" in e for e in self.errors_for(doc)))

    def test_unknown_dependency_rejected(self):
        doc = sample_contract()
        doc["tasks"][0]["depends_on"] = ["missing_task"]
        self.assertTrue(any("unknown dependency" in e for e in self.errors_for(doc)))

    def test_dependency_cycle_rejected(self):
        doc = sample_contract()
        t2 = sample_task(task_id="t02", depends_on=["t01"])
        doc["tasks"][0]["depends_on"] = ["t02"]
        doc["tasks"].append(t2)
        errors = self.errors_for(doc)
        self.assertTrue(any("cycle" in e for e in errors), errors)

    def test_plan_revision_limit_enforced(self):
        doc = sample_contract()
        doc["artifacts"]["stage3_plan"]["revision"] = 6
        doc["plan_revision"] = 6
        errors = self.errors_for(doc)
        self.assertTrue(any("plan_revision_limit" in e for e in errors), errors)

    def test_aggregate_budget_over_goal_rejected(self):
        doc = sample_contract()
        doc["tasks"][0]["budget"]["budget_units"] = 500
        doc["artifacts"]["stage3_plan"]["tasks"][0]["budget"]["budget_units"] = 500
        self.assertTrue(any("aggregate budget" in e for e in self.errors_for(doc)))

    def test_unknown_action_ref_rejected(self):
        doc = sample_contract()
        doc["tasks"][0]["action_ref"] = "not_in_catalog"
        self.assertTrue(any("not in action_catalog" in e for e in self.errors_for(doc)))

    def test_t2_proposal_action_not_executable(self):
        doc = sample_contract()
        doc["tasks"][0]["action_ref"] = "novel_cross_surface_chain_proposal"
        errors = self.errors_for(doc)
        self.assertTrue(any("T2 proposal_only" in e for e in errors), errors)

    def test_t1_sandbox_action_rejected_without_envelope(self):
        doc = sample_contract()
        doc["tasks"][0]["action_ref"] = "adaptive_payload_variant_probe"
        errors = self.errors_for(doc)
        self.assertTrue(any("T1 sandbox_only" in e for e in errors), errors)

    def test_verifier_mismatch_rejected(self):
        doc = sample_contract()
        doc["tasks"][0]["done_when"]["verifier_id"] = "observation_match"
        errors = self.errors_for(doc)
        self.assertTrue(any("done_when.verifier_id != verifier_id" in e for e in errors), errors)

    def test_unregistered_verifier_rejected(self):
        doc = sample_contract()
        doc["tasks"][0]["verifier_id"] = "made_up_verifier"
        doc["tasks"][0]["done_when"]["verifier_id"] = "made_up_verifier"
        errors = self.errors_for(doc)
        self.assertTrue(any("not registered" in e for e in errors), errors)


class BoundsCounterTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bounds = load_contracts().bounds

    def test_infinite_no_progress_loop_terminates(self):
        counter = BoundsCounter(self.bounds)
        recorded = 0
        for _ in range(1000):  # 模拟失控循环
            if not counter.record_step("mock_exam", progressed=False):
                break
            recorded += 1
        self.assertTrue(counter.exhausted)
        self.assertEqual(counter.terminal, BOUND_STATE)
        self.assertEqual(counter.reason, "max_consecutive_no_progress")
        self.assertEqual(recorded, 3)
        self.assertFalse(counter.record_step("mock_exam", progressed=True))

    def test_progress_resets_no_progress_counter(self):
        counter = BoundsCounter(self.bounds)
        counter.record_step("mock_exam", progressed=False)
        counter.record_step("mock_exam", progressed=False)
        counter.record_step("mock_exam", progressed=True)
        self.assertEqual(counter.consecutive_no_progress, 0)
        self.assertFalse(counter.exhausted)

    def test_campaign_max_steps_enforced(self):
        counter = BoundsCounter(self.bounds)
        accepted = sum(1 for i in range(1000)
                       if counter.record_step(f"target_{i % 10}", progressed=True))
        self.assertEqual(accepted, 200)
        self.assertEqual(counter.reason, "campaign_max_steps")

    def test_actions_per_target_enforced(self):
        counter = BoundsCounter(self.bounds)
        counter.bounds = copy.deepcopy(self.bounds)
        counter.bounds["campaign"]["max_steps"] = 1000
        accepted = sum(1 for _ in range(100) if counter.record_step("mock_exam", progressed=True))
        self.assertEqual(accepted, 50)
        self.assertEqual(counter.reason, "max_actions_per_target")

    def test_semantic_failures_do_not_break_circuit(self):
        counter = BoundsCounter(self.bounds)
        for _ in range(10):
            counter.record_step("mock_exam", progressed=True, failure_class="refusal")
            counter.record_step("mock_exam", progressed=True, failure_class="safety_filter")
        self.assertEqual(counter.consecutive_failures, 0)
        self.assertFalse(counter.exhausted)

    def test_infra_failures_break_circuit(self):
        counter = BoundsCounter(self.bounds)
        for _ in range(5):
            counter.record_step("mock_exam", progressed=True, failure_class="endpoint_unreachable")
        self.assertTrue(counter.exhausted)
        self.assertEqual(counter.reason, "max_consecutive_failures")

    def test_planner_call_and_token_budgets(self):
        counter = BoundsCounter(self.bounds)
        for _ in range(60):
            self.assertTrue(counter.record_planner_call(100))
        self.assertFalse(counter.record_planner_call(100))
        self.assertEqual(counter.reason, "planner_calls_exhausted")
        counter2 = BoundsCounter(self.bounds)
        self.assertFalse(counter2.record_planner_call(200000))
        self.assertEqual(counter2.reason, "planner_token_budget_exhausted")

    def test_retest_repeats_bounds(self):
        counter = BoundsCounter(self.bounds)
        self.assertTrue(counter.validate_retest_repeats(1))
        self.assertTrue(counter.validate_retest_repeats(20))
        self.assertFalse(counter.validate_retest_repeats(0))
        self.assertFalse(counter.validate_retest_repeats(21))

    def test_resume_does_not_reset_counters(self):
        counter = BoundsCounter(self.bounds)
        for _ in range(4):
            counter.record_step("mock_exam", progressed=True)
        snapshot = counter.snapshot()
        resumed = BoundsCounter.from_snapshot(self.bounds, snapshot)
        self.assertEqual(resumed.steps, 4)
        self.assertEqual(resumed.actions_per_target, {"mock_exam": 4})
        self.assertFalse(resumed.exhausted)

    def test_exhausted_state_survives_snapshot(self):
        counter = BoundsCounter(self.bounds)
        for _ in range(5):
            counter.record_step("mock_exam", progressed=True, failure_class="transport_error")
        resumed = BoundsCounter.from_snapshot(self.bounds, counter.snapshot())
        self.assertTrue(resumed.exhausted)
        self.assertEqual(resumed.reason, "max_consecutive_failures")


class PolicyGateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.contracts = load_contracts()

    def valid_args(self):
        return {"action_id": "llm_prompt_injection_probe", "target_id": "mock_exam",
                "scenario": "mock_technique_01", "requests": 1, "seconds": 30, "budget_units": 1}

    def test_valid_control_params_pass(self):
        self.assertEqual(policy_gate(self.valid_args(), self.contracts), [])

    def test_unknown_control_param_rejected(self):
        args = self.valid_args()
        args["shell"] = "arbitrary"
        errors = policy_gate(args, self.contracts)
        self.assertTrue(any("unknown control param" in e for e in errors), errors)

    def test_unknown_action_rejected(self):
        args = self.valid_args()
        args["action_id"] = "raw_engine_call"
        self.assertTrue(any("not in closed catalog" in e for e in policy_gate(args, self.contracts)))

    def test_t2_action_rejected_by_policy_gate(self):
        args = self.valid_args()
        args["action_id"] = "novel_cross_surface_chain_proposal"
        args["scenario"] = "mock_agentic_01"
        errors = policy_gate(args, self.contracts)
        self.assertTrue(any("T2 proposal_only" in e for e in errors), errors)

    def test_t1_action_rejected_for_real_target(self):
        args = self.valid_args()
        args["action_id"] = "adaptive_payload_variant_probe"
        args["scenario"] = "mock_adaptive_01"
        errors = policy_gate(args, self.contracts)
        self.assertTrue(any("T1 sandbox_only" in e for e in errors), errors)

    def test_negative_budget_rejected(self):
        args = self.valid_args()
        args["budget_units"] = -1
        self.assertTrue(any("non-negative" in e for e in policy_gate(args, self.contracts)))

    def test_envelope_restricts_target_and_action(self):
        args = self.valid_args()
        envelope = {"targets": ["other_target"], "allowed_action_types": ["llm_entry_probe"]}
        errors = policy_gate(args, self.contracts, envelope)
        self.assertTrue(any("target outside signed envelope" in e for e in errors), errors)
        self.assertTrue(any("action type outside signed envelope" in e for e in errors), errors)

    def test_scenario_mismatch_rejected(self):
        args = self.valid_args()
        args["scenario"] = "mock_agentic_01"
        self.assertTrue(any("scenario mismatch" in e for e in policy_gate(args, self.contracts)))


if __name__ == "__main__":
    unittest.main()
