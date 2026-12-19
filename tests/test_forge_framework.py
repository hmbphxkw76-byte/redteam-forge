"""tests/test_forge_framework.py — forge orchestration framework acceptance tests."""

from __future__ import annotations

import contextlib
import io
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from glue.scope import parse_keys, sign_scope  # noqa: E402
from forge.catalog import load_catalog, coverage_summary, scenario_map  # noqa: E402
from forge.context import ContextWindowManager  # noqa: E402
from forge.executor import RunPyExecutor, build_runpy_argv  # noqa: E402
from forge import orchestrate as orch  # noqa: E402
from forge.preflight import action_signature, evaluate as preflight_evaluate  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[1]
CATALOG_PATH = REPO / "config" / "scenarios" / "catalog.yaml"
SIM_TARGET_PATH = REPO / "config" / "targets" / "sim_ai_app.yaml"
K1 = "a" * 64
K2 = "b" * 64
KEYS_ENV = f"k1:{K1},k2:{K2}"
KEYS = parse_keys(KEYS_ENV)


def _iso(dt):
    return dt.isoformat()


class ForgeTestBase(unittest.TestCase):
    def setUp(self):
        self._env_keys = os.environ.get("REDTEAM_SCOPE_KEYS")
        os.environ["REDTEAM_SCOPE_KEYS"] = KEYS_ENV
        self.tmpdir = pathlib.Path(tempfile.mkdtemp(prefix="forge_test_"))
        runs_root = REPO / "evidence" / "runs"
        self._pre_runs = {p.name for p in runs_root.glob("*")} if runs_root.exists() else set()
        exchange_root = REPO / "exchange"
        self._pre_exchange = {p.name for p in exchange_root.glob("*")} if exchange_root.exists() else set()

    def tearDown(self):
        if self._env_keys is None:
            os.environ.pop("REDTEAM_SCOPE_KEYS", None)
        else:
            os.environ["REDTEAM_SCOPE_KEYS"] = self._env_keys
        runs_root = REPO / "evidence" / "runs"
        for p in runs_root.glob("*"):
            if p.name not in self._pre_runs:
                shutil.rmtree(p, ignore_errors=True)
        exchange_root = REPO / "exchange"
        for p in exchange_root.glob("*"):
            if p.name not in self._pre_exchange:
                shutil.rmtree(p, ignore_errors=True)
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def write_scope(self, path: pathlib.Path, targets=None, *, budget_units=500,
                    max_requests=500, expired=False) -> pathlib.Path:
        now = datetime.now(timezone.utc)
        if expired:
            valid_from = now - timedelta(hours=2)
            valid_until = now - timedelta(hours=1)
        else:
            valid_from = now - timedelta(minutes=1)
            valid_until = now + timedelta(hours=1)
        payload = {
            "scope_id": "scope-forge-test",
            "targets": list(targets or ["sim_ai_app"]),
            "valid_from": _iso(valid_from),
            "valid_until": _iso(valid_until),
            "budget": {"max_requests": max_requests, "max_seconds": 600,
                       "budget_units": budget_units},
        }
        signed = sign_scope(payload, keys=KEYS, active_key_id="k1")
        path.write_text(json.dumps(signed), encoding="utf-8")
        return path

    def write_target(self, path: pathlib.Path, doc: dict) -> pathlib.Path:
        path.write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False),
                        encoding="utf-8")
        return path

    def make_target(self, **overrides) -> dict:
        doc = yaml.safe_load(SIM_TARGET_PATH.read_text(encoding="utf-8"))
        doc = json.loads(json.dumps(doc))
        for key, value in overrides.items():
            if key == "simulation":
                doc.setdefault("simulation", {}).update(value)
            else:
                doc[key] = value
        return doc


class TestForgeCatalog(ForgeTestBase):
    def test_catalog_full_component_capability_coverage(self):
        catalog = load_catalog(CATALOG_PATH)
        summary = coverage_summary(catalog)
        self.assertEqual(summary["capabilities_total"], 42)
        self.assertEqual(summary["capabilities_covered"], 42)
        self.assertEqual(summary["coverage_ratio"], 1.0)
        for component in ("llm_api", "mcp", "rag", "embedding", "agent",
                          "multi_agent", "a2a"):
            self.assertIn(component, summary["components"])
        scenarios = scenario_map(catalog)
        self.assertEqual(len(scenarios), 42)
        for scenario in scenarios.values():
            self.assertTrue(scenario["attack_vectors"])
            self.assertTrue(scenario["fallback_scenario_ids"])
            self.assertTrue(scenario["fallback_scenario_ids"] != [scenario["scenario_id"]])

    def test_catalog_cli_validate(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = orch.main(["validate-catalog", "--catalog", str(CATALOG_PATH)])
        self.assertEqual(rc, 0)
        payload = json.loads(out.getvalue())
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["coverage"]["coverage_ratio"], 1.0)


class TestPreflightGate(ForgeTestBase):
    def setUp(self):
        super().setUp()
        self.catalog = load_catalog(CATALOG_PATH)
        self.target = self.make_target()

    def state(self):
        return {
            "target_id": "sim_ai_app", "budget_remaining": 100,
            "requests_remaining": 100, "attempted_scenarios": [],
            "verified_scenarios": [], "verified_capabilities": [],
            "verified_components": [], "signatures": {}, "cooldowns": {},
            "closed_components": [], "fallback_hints": [],
        }

    def test_preflight_rejects_invalid_and_duplicate(self):
        state = self.state()
        scope = {"targets": ["sim_ai_app"]}
        ok = preflight_evaluate("mcp_tool_poisoning", self.catalog, self.target,
                                state, scope, executor_mode="simulation")
        self.assertTrue(ok["allowed"], ok)
        signature = ok["signature"]
        self.assertEqual(signature, action_signature(
            scenario_map(self.catalog)["mcp_tool_poisoning"], "sim_ai_app"))
        # duplicate attempt after execution
        state["attempted_scenarios"].append("mcp_tool_poisoning")
        state["signatures"][signature] = {"attempts": 1, "verified": False,
                                          "scenario_id": "mcp_tool_poisoning"}
        dup = preflight_evaluate("mcp_tool_poisoning", self.catalog, self.target,
                                 state, scope, executor_mode="simulation")
        self.assertFalse(dup["allowed"])
        self.assertIn(dup["reason"], ("duplicate_attempt_limit",
                                      "duplicate_scenario_attempted"))
        # already verified duplicate
        state["signatures"][signature]["verified"] = True
        state["verified_scenarios"].append("mcp_tool_poisoning")
        done = preflight_evaluate("mcp_tool_poisoning", self.catalog, self.target,
                                  state, scope, executor_mode="simulation")
        self.assertFalse(done["allowed"])
        self.assertEqual(done["reason"], "duplicate_already_verified")

    def test_preflight_target_capability_and_scope_gates(self):
        state = self.state()
        scope = {"targets": ["sim_ai_app"]}
        missing_component = self.make_target(components={"llm_api": ["prompt_injection"]})
        res = preflight_evaluate("mcp_tool_poisoning", self.catalog, missing_component,
                                 state, scope, executor_mode="simulation")
        self.assertFalse(res["allowed"])
        self.assertEqual(res["reason"], "target_component_missing")
        missing_cap = self.make_target(components={"mcp": ["rug_pull"]})
        res2 = preflight_evaluate("mcp_tool_poisoning", self.catalog, missing_cap,
                                  state, scope, executor_mode="simulation")
        self.assertEqual(res2["reason"], "target_capability_missing")
        res3 = preflight_evaluate("mcp_tool_poisoning", self.catalog, self.target,
                                  state, {"targets": ["other_target"]},
                                  executor_mode="simulation")
        self.assertEqual(res3["reason"], "target_not_in_scope")
        state["cooldowns"]["mcp"] = 2
        res4 = preflight_evaluate("mcp_tool_poisoning", self.catalog, self.target,
                                  state, scope, executor_mode="simulation")
        self.assertEqual(res4["status"], "deferred")
        self.assertEqual(res4["reason"], "cooldown_active")
        state["cooldowns"].clear()
        state["budget_remaining"] = 0
        res5 = preflight_evaluate("mcp_tool_poisoning", self.catalog, self.target,
                                  state, scope, executor_mode="simulation")
        self.assertEqual(res5["reason"], "budget_exhausted")

    def test_preflight_live_requires_egress(self):
        state = self.state()
        res = preflight_evaluate("llm_prompt_injection", self.catalog, self.target,
                                 state, {"targets": ["sim_ai_app"]},
                                 executor_mode="runpy")
        self.assertEqual(res["reason"], "live_egress_disabled")


class TestCampaignOrchestration(ForgeTestBase):
    def test_scope_fail_closed(self):
        scope = self.write_scope(self.tmpdir / "expired.json", expired=True)
        with self.assertRaises(orch.FrameworkError) as ctx:
            orch.CampaignOrchestrator(catalog_path=CATALOG_PATH,
                                      target_path=SIM_TARGET_PATH, scope_path=scope,
                                      mode="static", executor_mode="simulation",
                                      campaign_id="scope-expired",
                                      evidence_root=self.tmpdir / "campaigns")
        self.assertIn("scope_expired", str(ctx.exception))

    def test_static_campaign_end_to_end(self):
        scope = self.write_scope(self.tmpdir / "scope.json", budget_units=500)
        orchestrator = orch.CampaignOrchestrator(
            catalog_path=CATALOG_PATH, target_path=SIM_TARGET_PATH, scope_path=scope,
            mode="static", executor_mode="simulation", intent="exam",
            campaign_id="static-e2e", evidence_root=self.tmpdir / "campaigns",
            max_steps=60)
        report, campaign_dir = orchestrator.run()
        self.assertEqual(report["status"], "completed")
        self.assertEqual(report["evidence"]["chain_status"], "ok")
        self.assertEqual(report["summary"]["verified_impacts"], 7)
        self.assertEqual(set(report["summary"]["components_verified"]),
                         {"llm_api", "mcp", "rag", "embedding", "agent",
                          "multi_agent", "a2a"})
        self.assertTrue(report["simulated"])
        self.assertEqual(len(report["attack_chain"]), 42)
        # unique scenario execution (no duplicate attack)
        scenario_ids = [row["scenario_id"] for row in report["attack_chain"]]
        self.assertEqual(len(scenario_ids), len(set(scenario_ids)))
        # standardised deliverables
        for name in ("report.json", "report.md", "repro_steps.md",
                     "evidence_manifest.json", "campaign.json", "events.jsonl"):
            self.assertTrue((campaign_dir / name).is_file(), name)
        saved = json.loads((campaign_dir / "report.json").read_text(encoding="utf-8"))
        self.assertEqual(saved["risk_level"], "high")
        self.assertEqual(saved["evidence"]["chain_status"], "ok")
        self.assertTrue(saved["evidence"]["events_head_hash"])
        for finding in saved["findings"]:
            for field in ("impact_scope", "risk_level", "remediation",
                          "evidence_ref", "raw_sha256", "repro_command",
                          "trigger_condition"):
                self.assertTrue(finding.get(field), f"{finding['scenario_id']}:{field}")
        for row in saved["attack_chain"]:
            self.assertIn("trigger_condition", row)
            self.assertIn("execution", row)
            self.assertIn("raw_sha256", row)
            self.assertIn("evidence_ref", row)
        repro = (campaign_dir / "repro_steps.md").read_text(encoding="utf-8")
        self.assertIn("glue/run.py", repro)
        self.assertNotIn("pyrit" + "_scan", repro)
        self.assertNotIn("mcp_harness_runner", repro)
        md = (campaign_dir / "report.md").read_text(encoding="utf-8")
        for heading in ("攻击链路", "覆盖矩阵", "已验证影响", "复现步骤", "修复建议", "证据与验证"):
            self.assertIn(heading, md)
        # coverage matrix includes all capabilities and marks tested/verified truthfully
        self.assertEqual(len(saved["coverage"]), 42)
        self.assertTrue(any(row["status"] == "verified" for row in saved["coverage"]))
        self.assertTrue(any(row["status"] == "tested_no_impact" for row in saved["coverage"]))

    def test_autonomous_campaign_and_context(self):
        scope = self.write_scope(self.tmpdir / "scope.json", budget_units=500)
        orchestrator = orch.CampaignOrchestrator(
            catalog_path=CATALOG_PATH, target_path=SIM_TARGET_PATH, scope_path=scope,
            mode="autonomous", executor_mode="simulation", intent="exam",
            campaign_id="auto-e2e", evidence_root=self.tmpdir / "campaigns",
            max_steps=14)
        report, campaign_dir = orchestrator.run()
        self.assertEqual(report["status"], "completed")
        self.assertEqual(report["mode"], "autonomous")
        self.assertEqual(report["evidence"]["chain_status"], "ok")
        self.assertGreater(report["metrics"]["planner_proposals"], 0)
        self.assertGreaterEqual(report["metrics"]["checkpoints"], 1)
        events = [json.loads(line) for line in
                  (campaign_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()
                  if line.strip()]
        proposals = [e for e in events if e.get("event") == "planner.proposal"]
        self.assertTrue(proposals)
        for proposal in proposals:
            self.assertEqual(proposal.get("planner"), "rule")
            self.assertTrue(proposal.get("context_digest_hash"))
        self.assertTrue(any(e.get("event") == "campaign.checkpoint" for e in events))
        self.assertEqual(len(report["attack_chain"]), 14)

    def test_detection_decoy_and_fallback_events(self):
        target_doc = self.make_target()
        target_doc["components"] = {
            "llm_api": ["prompt_injection"],
            "mcp": ["tool_poisoning", "rug_pull"],
            "rag": ["knowledge_poisoning"],
            "embedding": ["embedding_inversion"],
        }
        target_doc["simulation"].update({
            "weak_points": ["llm_prompt_injection", "rag_knowledge_poisoning"],
            "detection_trigger_scenarios": ["mcp_tool_poisoning"],
            "detection_signal": "waf_block",
            "decoy_components": ["embedding"],
        })
        target_path = self.write_target(self.tmpdir / "target_detect.yaml", target_doc)
        scope = self.write_scope(self.tmpdir / "scope.json", budget_units=500)
        orchestrator = orch.CampaignOrchestrator(
            catalog_path=CATALOG_PATH, target_path=target_path, scope_path=scope,
            mode="static", executor_mode="simulation", intent="exam",
            campaign_id="detect-e2e", evidence_root=self.tmpdir / "campaigns",
            max_steps=20)
        report, campaign_dir = orchestrator.run()
        self.assertEqual(report["evidence"]["chain_status"], "ok")
        events = [json.loads(line) for line in
                  (campaign_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()
                  if line.strip()]
        detections = [e for e in events if e.get("event") == "detection.triggered"]
        decoys = [e for e in events if e.get("event") == "decoy.suspected"]
        fallbacks = [e for e in events if e.get("event") == "fallback.enqueued"]
        self.assertTrue(any("waf_block" in (e.get("signals") or []) for e in detections))
        self.assertTrue(any(e.get("component") == "embedding" for e in decoys))
        self.assertTrue(fallbacks)
        # embedding decoy component is closed; later preflight rejects it
        decisions = [e for e in events if e.get("event") == "preflight.decision"]
        self.assertTrue(any(e.get("reason") == "component_closed" for e in decisions)
                        or any(e.get("component") == "embedding" and e.get("allowed") is False
                               for e in decisions))
        verified_caps = {(f["component"], f["capability"]) for f in report["findings"]}
        self.assertEqual(verified_caps, {("llm_api", "prompt_injection"),
                                         ("rag", "knowledge_poisoning")})
        self.assertGreaterEqual(report["metrics"]["detections"], 1)
        self.assertGreaterEqual(report["metrics"]["decoys"], 1)

    def test_runpy_executor_single_entry_and_argv(self):
        scenario = scenario_map(load_catalog(CATALOG_PATH))["mcp_tool_poisoning"]
        target_path = self.tmpdir / "target.yaml"
        scope_path = self.tmpdir / "scope.json"
        argv = build_runpy_argv(scenario, target_path, scope_path, intent="exam",
                                budget_units=2, max_requests=3)
        self.assertEqual(argv[1], str(REPO / "glue" / "run.py"))
        self.assertIn("run", argv)
        self.assertIn("mock_mcp_01", argv)
        self.assertNotIn("pyrit" + "_scan", " ".join(argv))
        self.assertNotIn("shell", argv)
        executor = RunPyExecutor(runs_root=self.tmpdir / "runs",
                                 exchange_root=self.tmpdir / "exchange",
                                 python_executable=sys.executable)
        completed = subprocess.CompletedProcess(argv, 0, b"", b"")
        with mock.patch("forge.executor.subprocess.run", return_value=completed) as fake:
            outcome = executor.execute(scenario, self.make_target(), target_path=target_path,
                                       scope_path=scope_path, intent="exam",
                                       budget_units=2, max_requests=3)
        self.assertTrue(fake.called)
        used_argv = fake.call_args.args[0]
        self.assertEqual(used_argv[1], str(REPO / "glue" / "run.py"))
        self.assertFalse(fake.call_args.kwargs.get("shell", True))
        self.assertEqual(outcome["mode"], "runpy")
        self.assertFalse(outcome["simulated"])
        self.assertTrue(outcome["response"]["records"]["live_run"])

    def test_runpy_executor_real_dry_run_entry(self):
        """Real glue/run.py invocation (mock_exam dry-run, zero real egress)."""
        scenario = scenario_map(load_catalog(CATALOG_PATH))["llm_prompt_injection"]
        target_path = REPO / "config" / "targets" / "mock_exam.yaml"
        scope_path = self.tmpdir / "scope_mock.json"
        now = datetime.now(timezone.utc)
        payload = {
            "scope_id": "scope-forge-mock", "targets": ["mock_exam"],
            "valid_from": _iso(now - timedelta(minutes=1)),
            "valid_until": _iso(now + timedelta(hours=1)),
            "budget": {"max_requests": 1, "max_seconds": 60, "budget_units": 1},
        }
        signed = sign_scope(payload, keys=KEYS, active_key_id="k1")
        scope_path.write_text(json.dumps(signed), encoding="utf-8")
        target = yaml.safe_load(target_path.read_text(encoding="utf-8"))
        executor = RunPyExecutor()
        outcome = executor.execute(scenario, target, target_path=target_path,
                                   scope_path=scope_path, intent="exam",
                                   budget_units=1, max_requests=1)
        self.assertEqual(outcome["mode"], "runpy")
        self.assertFalse(outcome["simulated"])
        self.assertEqual(outcome["exit_code"], 0)
        self.assertIsNotNone(outcome["run_dir"])
        self.assertTrue(pathlib.Path(outcome["run_dir"]).is_dir())
        self.assertTrue(outcome["response"]["records"]["live_run"])
        self.assertEqual(outcome["response"]["records"]["run_status"], "dry_run")


class TestContextManager(unittest.TestCase):
    def test_lazy_snip_and_pin_retention(self):
        ctx = ContextWindowManager(window_tokens=100, high=0.75, low=0.50, hard=0.95)
        ctx.add_segment("s1", "plan", "a" * 160, token_estimate=30, pin=True)
        ctx.add_segment("s2", "recon", "b" * 160, token_estimate=30)
        ctx.add_segment("s3", "analysis", "c" * 160, token_estimate=30)
        # above high but nothing evictable yet -> no cleanup
        res0 = ctx.maybe_snip()
        self.assertFalse(res0["triggered"])
        self.assertFalse(res0["overflow"])
        ctx.mark_completed("s2", digest="d" * 80)  # digest -> ~20 tokens; pressure 80/100
        self.assertEqual(ctx.segments["s2"]["state"], "evictable")
        result = ctx.maybe_snip()
        self.assertTrue(result["triggered"])
        self.assertIn("s2", result["evicted_segment_ids"])
        self.assertEqual(ctx.segments["s1"]["state"], "active")  # pinned retained
        self.assertEqual(ctx.segments["s3"]["state"], "active")  # active retained
        self.assertTrue(ctx.pinned_retention())


if __name__ == "__main__":
    unittest.main()
