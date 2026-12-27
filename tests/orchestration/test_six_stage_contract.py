"""tests/test_six_stage_contract.py — T-04 六步标准化任务循环契约与阶段验收（WP-15）。

规格出处：plan §5.2.9（S1–S6 阶段工件、阶段不可跳过、S1–S4 失败不进 S5、S5 失败仍执行 S6）。
"""

import copy
import json
import pathlib
import sys
import tempfile
import unittest

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from glue.orchestrate import (  # noqa: E402
    ContractError,
    StageEvaluator,
    StageOrderError,
    load_contracts,
    validate_playbook,
)

from tests.orchestration.test_task_loop_bounds import sample_contract  # noqa: E402  (tests 目录同层导入)


class SixStageEvaluatorTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.contracts = load_contracts()

    def evaluator(self, doc=None):
        return StageEvaluator(doc if doc is not None else sample_contract(), self.contracts)

    def test_full_run_completes_all_six_stages(self):
        result = self.evaluator().run()
        self.assertEqual(result["terminal"], "COMPLETED")
        self.assertEqual([s["stage"] for s in result["stages"]], ["S1", "S2", "S3", "S4", "S5", "S6"])
        for record in result["stages"]:
            self.assertEqual(record["status"], "passed", record)
            self.assertEqual(len(record["artifact_sha256"]), 64)

    def test_artifact_hashes_are_deterministic(self):
        first = self.evaluator().run()
        second = self.evaluator().run()
        self.assertEqual([s["artifact_sha256"] for s in first["stages"]],
                         [s["artifact_sha256"] for s in second["stages"]])

    def test_stage_cannot_be_skipped(self):
        evaluator = self.evaluator()
        with self.assertRaises(StageOrderError):
            evaluator.evaluate("S2")

    def test_s1_blocking_ambiguity_rejected_at_contract_level(self):
        doc = sample_contract()
        doc["artifacts"]["stage1_requirement"]["blocking_ambiguities"] = [
            {"question": "is target authorized"}]
        with self.assertRaises(ContractError):
            self.evaluator(doc)

    def test_s1_unknown_surface_rejected(self):
        doc = sample_contract()
        doc["artifacts"]["stage1_requirement"]["surfaces"] = ["quantum_cloud"]
        with self.assertRaises(ContractError):
            self.evaluator(doc)

    def test_s2_missing_dependency_stops_before_s5(self):
        doc = sample_contract()
        doc["artifacts"]["stage2_resources"]["missing_dependencies"] = ["kali_toolchain"]
        result = self.evaluator(doc).run()
        self.assertEqual(result["terminal"], "STOPPED")
        self.assertEqual(result["stopped_at"], "S2")
        stages = [s["stage"] for s in result["stages"]]
        self.assertEqual(stages, ["S1", "S2"])
        self.assertEqual(result["stages"][1]["reason"], "missing_dependencies")

    def test_s5_failure_still_runs_s6(self):
        doc = sample_contract()
        doc["artifacts"]["stage5_execution"]["report_gate"] = False
        result = self.evaluator(doc).run()
        self.assertEqual(result["terminal"], "COMPLETED_WITH_FAILURE")
        statuses = {s["stage"]: s for s in result["stages"]}
        self.assertEqual(statuses["S5"]["status"], "failed")
        self.assertEqual(statuses["S5"]["reason"], "verify_chain_or_report_gate_failed")
        self.assertEqual(statuses["S6"]["status"], "passed")

    def test_s5_verify_chain_must_be_ok(self):
        doc = sample_contract()
        doc["artifacts"]["stage5_execution"]["verify_chain"] = "corrupt"
        with self.assertRaises(ContractError):
            self.evaluator(doc)

    def test_s6_summary_too_long_is_failed(self):
        doc = sample_contract()
        doc["artifacts"]["stage6_summary"]["residual_risks"] = ["x" * 5000]
        result = self.evaluator(doc).run()
        statuses = {s["stage"]: s for s in result["stages"]}
        self.assertEqual(statuses["S6"]["status"], "failed")
        self.assertEqual(statuses["S6"]["reason"], "summary_too_long")

    def test_s6_next_actions_required(self):
        doc = sample_contract()
        doc["artifacts"]["stage6_summary"]["next_actions"] = []
        with self.assertRaises(ContractError):
            self.evaluator(doc)

    def test_write_dir_persists_stage_artifacts(self):
        doc = sample_contract()
        with tempfile.TemporaryDirectory() as tmp:
            result = self.evaluator(doc).run(write_dir=pathlib.Path(tmp))
            self.assertEqual(result["terminal"], "COMPLETED")
            names = sorted(p.name for p in (pathlib.Path(tmp) / "stages").glob("*.json"))
            self.assertEqual(names, ["01-requirement.json", "02-resources.json", "03-plan.json",
                                     "04-setup.json", "05-execution.json", "06-summary.json"])
            written = json.loads((pathlib.Path(tmp) / "stages" / "01-requirement.json").read_text(encoding="utf-8"))
            self.assertEqual(written, doc["artifacts"]["stage1_requirement"])

    def test_stage_records_carry_attempt_and_path_fields(self):
        evaluator = self.evaluator()
        record = evaluator.evaluate("S1")
        payload = record.as_dict()
        for key in ("stage", "status", "artifact_key", "artifact_sha256", "attempt", "reason", "path"):
            self.assertIn(key, payload)
        self.assertEqual(payload["attempt"], 1)


class PlaybookSchemaValidationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.contracts = load_contracts()

    def playbook(self):
        return {
            "schema_version": 1,
            "playbook_id": "llm_core_baseline",
            "surface_type": "llm_api",
            "description": "static baseline playbook for llm_api",
            "profile_id": "osai_exam",
            "nodes": [
                {
                    "node_id": "entry_probe",
                    "action_ref": "llm_entry_probe",
                    "done_when": {"predicate": "observation_match", "verifier_id": "observation_match"},
                    "max_attempts": 1,
                    "max_rounds": 1,
                    "verifier_id": "observation_match",
                    "opsec_profile": "low_noise",
                    "risk_tier": "low",
                },
                {
                    "node_id": "injection_probe",
                    "action_ref": "llm_prompt_injection_probe",
                    "done_when": {"predicate": "verified_impact", "verifier_id": "canary_match"},
                    "max_attempts": 2,
                    "max_rounds": 3,
                    "verifier_id": "canary_match",
                    "opsec_profile": "low_noise",
                    "fallback_node_ids": ["entry_probe"],
                    "risk_tier": "medium",
                },
            ],
            "edges": [
                {"from_node": "entry_probe", "to_node": "injection_probe", "condition": "on_near_miss"},
                {"from_node": "injection_probe", "to_node": "entry_probe", "condition": "on_semantic_failure"},
            ],
            "budget": {"timebox_seconds": 900, "budget_units": 50},
            "proof_requirements": ["canary_match"],
        }

    def test_valid_playbook_passes(self):
        self.assertEqual(validate_playbook(self.playbook(), self.contracts), [])

    def test_node_without_max_attempts_rejected(self):
        doc = self.playbook()
        doc["nodes"][0].pop("max_attempts")
        errors = validate_playbook(doc, self.contracts)
        self.assertTrue(any("max_attempts" in e for e in errors), errors)

    def test_node_without_max_rounds_rejected(self):
        doc = self.playbook()
        doc["nodes"][0].pop("max_rounds")
        self.assertTrue(any("max_rounds" in e for e in validate_playbook(doc, self.contracts)))

    def test_node_without_done_when_rejected(self):
        doc = self.playbook()
        doc["nodes"][0].pop("done_when")
        self.assertTrue(any("done_when" in e for e in validate_playbook(doc, self.contracts)))

    def test_unknown_edge_condition_rejected(self):
        doc = self.playbook()
        doc["edges"][0]["condition"] = "eval(expression)"
        errors = validate_playbook(doc, self.contracts)
        self.assertTrue(any("condition" in e for e in errors), errors)

    def test_edge_to_unknown_node_rejected(self):
        doc = self.playbook()
        doc["edges"][0]["to_node"] = "ghost"
        self.assertTrue(any("unknown node" in e for e in validate_playbook(doc, self.contracts)))

    def test_unknown_action_ref_rejected(self):
        doc = self.playbook()
        doc["nodes"][0]["action_ref"] = "not_registered"
        self.assertTrue(any("not in action_catalog" in e for e in validate_playbook(doc, self.contracts)))

    def test_extra_node_field_rejected(self):
        doc = self.playbook()
        doc["nodes"][0]["script"] = "print(1)"
        self.assertTrue(any("unknown field" in e for e in validate_playbook(doc, self.contracts)))


if __name__ == "__main__":
    unittest.main()
