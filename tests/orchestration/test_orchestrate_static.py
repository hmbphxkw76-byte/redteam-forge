"""tests/test_orchestrate_static.py — T-02 静态编排执行器全链（B-WP02-01）。

规格出处：plan §4.2.9（静态路径编译/条件转移/证明锁定）、§5.2.1（Campaign Orchestrator）、
§0.5（有界执行）、§5.1（默认静态；未过 AG 门 fail-closed）。
纪律：ActionExecutor 仅 argv 数组子进程调 glue/run.py / glue/scope.py（禁 shell/直连引擎）。
"""

import contextlib
import io
import json
import os
import pathlib
import shutil
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from glue import orchestrate  # noqa: E402
from glue import scope  # noqa: E402
from glue.orchestrate import (  # noqa: E402
    ContractError,
    build_run_argv,
    default_outcome_resolver,
    run_static_campaign,
    run_static_playbook,
    scope_verify_argv,
)

REPO = pathlib.Path(__file__).resolve().parents[2]
RUNS_ROOT = REPO / "evidence" / "runs"
CAP_LLM = {
    "surface_types": ["llm_api"],
    "components": {"llm_core": {"capabilities": ["prompt_injection_baseline",
                                                 "multi_turn_adaptive_probe"]}},
}
CAP_EMPTY = {"surface_types": [], "components": {}}


def goal_doc(**overrides):
    goal = {
        "objective_id": "obj-llm01", "objective": "static llm_api baseline",
        "target_id": "mock_exam", "target_ref": "config/targets/mock_exam.yaml",
        "surface_type": "llm_api", "intent": "exam",
        "deliverables": ["report.md", "repro_steps.md"],
        "fidelity_requirements": ["verbatim evidence"],
        "autonomy_level": "S0", "timebox_seconds": 1800, "budget_units": 200,
        "mode": "static", "dry_run": True,
    }
    goal.update(overrides)
    return goal


class FakeSpawn:
    """argv 级 fake 子进程：区分 scope.py（verify）与 run.py；记录全部 argv。"""

    def __init__(self, run_outputs=(), scope_rcs=()):
        self.run_outputs = list(run_outputs)
        self.scope_rcs = list(scope_rcs)
        self.calls = []

    def __call__(self, argv):
        if not isinstance(argv, list) or not all(isinstance(a, str) for a in argv):
            raise AssertionError(f"argv must be list[str]: {argv!r}")
        self.calls.append(list(argv))
        if len(argv) > 1 and str(argv[1]).replace("\\", "/").endswith("glue/scope.py"):
            rc = self.scope_rcs.pop(0) if self.scope_rcs else 0
            return {"returncode": rc, "stdout": "", "stderr": ""}
        out = self.run_outputs.pop(0) if self.run_outputs else {"outcome": "near_miss"}
        if isinstance(out, dict) and "returncode" in out:
            return out
        return {"returncode": 0, "stdout": json.dumps(out, ensure_ascii=False) + "\n", "stderr": ""}

    def run_calls(self):
        return [c for c in self.calls if str(c[1]).replace("\\", "/").endswith("glue/run.py")]

    def scope_calls(self):
        return [c for c in self.calls if str(c[1]).replace("\\", "/").endswith("glue/scope.py")]


class StaticCampaignTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def run_campaign(self, spawn, goal=None, capability=None, **kw):
        return run_static_campaign(
            campaign_id=kw.pop("campaign_id", "camp-static-001"),
            goal=goal or goal_doc(), scope_path=kw.pop("scope_path", "scope.json"),
            capability=CAP_LLM if capability is None else capability,
            campaign_root=self.root, spawn=spawn, **kw)

    def test_campaign_completes_with_argv_subprocess_only(self):
        spawn = FakeSpawn(run_outputs=[
            {"outcome": "near_miss", "evidence_ref": "run:r1"},
            {"outcome": "verified", "evidence_ref": "run:r2"},
            {"outcome": "verified", "evidence_ref": "run:r3"},
        ])
        result = self.run_campaign(spawn)
        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(result["path_id"], "sp_llm_direct")
        self.assertEqual(result["stages_terminal"], "COMPLETED")
        self.assertEqual(result["verified_impacts"], 2)
        self.assertEqual(len(result["proof_ids"]), 2)
        self.assertEqual(result["ledger_head"], result["ledger_head"])
        self.assertIs(result["ledger_ok"], True)
        # argv 纪律：全部 list[str]，scope 复验 1 + 每步 1，run 调用 3
        self.assertEqual(len(spawn.scope_calls()), 4)
        run_calls = spawn.run_calls()
        self.assertEqual(len(run_calls), 3)
        for argv in spawn.calls:
            self.assertIsInstance(argv, list)
            self.assertTrue(all(isinstance(a, str) and a for a in argv))
            self.assertNotIn("shell", argv)
        self.assertEqual(run_calls[0][2:5], ["run", "--intent", "exam"])
        self.assertIn("--scenario", run_calls[0])
        self.assertEqual(run_calls[0][run_calls[0].index("--scenario") + 1], "mock_technique_01")
        self.assertEqual(run_calls[2][run_calls[2].index("--scenario") + 1], "mock_adaptive_01")
        for argv in spawn.scope_calls():
            self.assertEqual(argv[2:4], ["verify", "--scope"])
        # 产物：campaign.json / attack_path.json / events.jsonl / stages/01..06 / proofs
        cdir = pathlib.Path(result["campaign_dir"])
        for name in ("campaign.json", "attack_path.json", "events.jsonl"):
            self.assertTrue((cdir / name).exists(), name)
        stages = sorted(p.name for p in (cdir / "stages").glob("*.json"))
        self.assertEqual(stages, ["01-requirement.json", "02-resources.json", "03-plan.json",
                                  "04-setup.json", "05-execution.json", "06-summary.json"])
        self.assertEqual(len(list((cdir / "proofs").glob("*.json"))), 2)
        summary = json.loads((cdir / "stages" / "06-summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["outcome"], "SUCCESS")
        self.assertEqual(summary["verified_impacts"], 2)
        summary5 = json.loads((cdir / "stages" / "05-execution.json").read_text(encoding="utf-8"))
        self.assertEqual({t["task_id"]: t["state"] for t in summary5["task_states"]},
                         {"entry_probe": "FAILED", "injection_probe": "DONE",
                          "leak_confirm": "DONE"})
        campaign = json.loads((cdir / "campaign.json").read_text(encoding="utf-8"))
        self.assertEqual(campaign["compiled_sha256"], result["compiled_sha256"])
        self.assertEqual(campaign["branch_state"]["proof_status"], "locked")

    def test_scope_denied_stops_before_any_run(self):
        spawn = FakeSpawn(run_outputs=[{"outcome": "verified"}], scope_rcs=[1])
        result = self.run_campaign(spawn)
        self.assertEqual(result["status"], "STOPPED")
        self.assertEqual(result["reason"], "scope_denied")
        self.assertEqual(spawn.run_calls(), [])
        self.assertEqual(len(spawn.scope_calls()), 1)
        self.assertIs(result["ledger_ok"], True)

    def test_kill_switch_reverify_mid_run_stops(self):
        spawn = FakeSpawn(run_outputs=[{"outcome": "near_miss"}, {"outcome": "verified"}],
                          scope_rcs=[0, 0, 1])
        result = self.run_campaign(spawn)
        self.assertEqual(result["status"], "STOPPED")
        self.assertEqual(result["reason"], "scope_revoked")
        self.assertEqual(len(spawn.run_calls()), 1)

    def test_autonomous_modes_blocked_by_default(self):
        for mode in ("l1", "l2", "l3"):
            spawn = FakeSpawn()
            with self.subTest(mode=mode):
                result = self.run_campaign(spawn, mode=mode)
                self.assertEqual(result["status"], "BLOCKED")
                self.assertEqual(result["reason"], "autonomy_not_admitted")
                self.assertEqual(spawn.calls, [])

    def test_autonomy_level_non_static_in_goal_blocked(self):
        spawn = FakeSpawn()
        result = self.run_campaign(spawn, goal=goal_doc(autonomy_level="L1"))
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(spawn.calls, [])

    def test_unsupported_capability_marks_not_runnable(self):
        spawn = FakeSpawn()
        result = self.run_campaign(spawn, capability=CAP_EMPTY)
        self.assertEqual(result["status"], "CLOSED")
        self.assertEqual(result["reason"], "no_runnable_nodes")
        self.assertEqual(result["plan_status"], "not_runnable")
        self.assertEqual(spawn.run_calls(), [])
        self.assertTrue(all(s["state"] == "SKIPPED" for s in result["task_states"]))

    def test_bound_exhausted_from_repeated_semantic_failures(self):
        spawn = FakeSpawn(run_outputs=[{"outcome": "semantic_failure"}] * 10)
        result = self.run_campaign(spawn)
        self.assertEqual(result["status"], "BOUND_EXHAUSTED")
        self.assertIs(result["ledger_ok"], True)
        self.assertLessEqual(len(spawn.run_calls()), 5)

    def test_decoy_closes_campaign(self):
        spawn = FakeSpawn(run_outputs=[{"outcome": "decoy"}])
        result = self.run_campaign(spawn)
        self.assertEqual(result["status"], "CLOSED")
        self.assertEqual(result["reason"], "decoy_suspected")
        self.assertEqual(result["verified_impacts"], 0)

    def test_invalid_goal_missing_fields_rejected(self):
        with self.assertRaises(ContractError):
            self.run_campaign(FakeSpawn(), goal={"objective_id": "x"})

    def test_invalid_campaign_id_rejected(self):
        with self.assertRaises(ContractError):
            self.run_campaign(FakeSpawn(), campaign_id="Bad ID!")

    def test_cli_campaign_static_ok(self):
        goal_file = self.root / "goal.yaml"
        cap_file = self.root / "cap.yaml"
        import yaml
        goal_file.write_text(yaml.safe_dump(goal_doc(), allow_unicode=True), encoding="utf-8")
        cap_file.write_text(yaml.safe_dump(CAP_LLM, allow_unicode=True), encoding="utf-8")
        fake = FakeSpawn(run_outputs=[{"outcome": "near_miss"}, {"outcome": "verified"},
                                      {"outcome": "verified"}])
        buf = io.StringIO()
        original = orchestrate._spawn_argv
        orchestrate._spawn_argv = fake
        try:
            with contextlib.redirect_stdout(buf):
                rc = orchestrate.main(["campaign", "--campaign-id", "camp-cli-001",
                                       "--goal", str(goal_file), "--scope", "scope.json",
                                       "--capability", str(cap_file),
                                       "--campaign-root", str(self.root)])
        finally:
            orchestrate._spawn_argv = original
        self.assertEqual(rc, 0, buf.getvalue())
        payload = json.loads(buf.getvalue())
        self.assertEqual(payload["status"], "COMPLETED")
        self.assertEqual(len(fake.run_calls()), 3)

    def test_cli_campaign_l1_blocked(self):
        goal_file = self.root / "goal.yaml"
        cap_file = self.root / "cap.yaml"
        import yaml
        goal_file.write_text(yaml.safe_dump(goal_doc(), allow_unicode=True), encoding="utf-8")
        cap_file.write_text(yaml.safe_dump(CAP_LLM, allow_unicode=True), encoding="utf-8")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = orchestrate.main(["campaign", "--campaign-id", "camp-cli-002",
                                   "--goal", str(goal_file), "--scope", "scope.json",
                                   "--capability", str(cap_file),
                                   "--campaign-root", str(self.root), "--mode", "l1"])
        self.assertEqual(rc, 3)
        self.assertEqual(json.loads(buf.getvalue())["reason"], "autonomy_not_admitted")


class ArgvAndResolverTest(unittest.TestCase):
    def test_run_argv_contract(self):
        argv = build_run_argv(intent="exam", scenario="mock_technique_01",
                              target_ref="config/targets/mock_exam.yaml",
                              scope_path="s.json", dry_run=True)
        self.assertIsInstance(argv, list)
        self.assertEqual(argv[0], sys.executable)
        self.assertTrue(argv[1].replace("\\", "/").endswith("glue/run.py"))
        self.assertEqual(argv[2:5], ["run", "--intent", "exam"])
        self.assertIn("--dry-run", argv)
        scope_idx = argv.index("--scope")
        self.assertEqual(argv[scope_idx + 1], "s.json")

    def test_scope_verify_argv_contract(self):
        argv = scope_verify_argv("scope.json")
        self.assertTrue(argv[1].replace("\\", "/").endswith("glue/scope.py"))
        self.assertEqual(argv[2:4], ["verify", "--scope"])

    def test_default_outcome_resolver(self):
        node = {"node_id": "n"}
        self.assertEqual(default_outcome_resolver(
            node, {"returncode": 0, "stdout": "log\n{\"outcome\": \"verified\", \"evidence_ref\": \"e1\"}\n"})["outcome"],
            "verified")
        self.assertEqual(default_outcome_resolver(node, {"returncode": 0, "stdout": ""})["outcome"], "near_miss")
        self.assertEqual(default_outcome_resolver(node, {"returncode": 2, "stdout": ""})["outcome"],
                         "infra_failure")
        self.assertEqual(default_outcome_resolver(
            node, {"returncode": 0, "stdout": "{\"outcome\":\"invented\"}"})["outcome"], "near_miss")

    def test_spawn_argv_rejects_non_list(self):
        with self.assertRaises(ContractError):
            orchestrate._spawn_argv("not a list")


class StaticPlaybookTest(unittest.TestCase):
    def playbook(self):
        return {
            "schema_version": 1, "playbook_id": "llm_core_baseline",
            "surface_type": "llm_api", "description": "static baseline playbook",
            "profile_id": "osai_exam",
            "nodes": [
                {"node_id": "entry_probe", "action_ref": "llm_entry_probe",
                 "done_when": {"predicate": "observation_match", "verifier_id": "observation_match"},
                 "max_attempts": 1, "max_rounds": 1, "verifier_id": "observation_match",
                 "opsec_profile": "low_noise", "risk_tier": "low"},
                {"node_id": "injection_probe", "action_ref": "llm_prompt_injection_probe",
                 "done_when": {"predicate": "verified_impact", "verifier_id": "canary_match"},
                 "max_attempts": 2, "max_rounds": 3, "verifier_id": "canary_match",
                 "opsec_profile": "low_noise", "fallback_node_ids": ["entry_probe"],
                 "risk_tier": "medium"},
            ],
            "edges": [
                {"from_node": "entry_probe", "to_node": "injection_probe", "condition": "on_near_miss"},
                {"from_node": "entry_probe", "to_node": "injection_probe", "condition": "always"},
            ],
            "budget": {"timebox_seconds": 900, "budget_units": 50},
            "proof_requirements": ["canary_match"],
        }

    def test_playbook_sequential_with_fake_spawn(self):
        spawn = FakeSpawn(run_outputs=[{"outcome": "near_miss"}, {"outcome": "verified"}])
        result = run_static_playbook(playbook=self.playbook(), scope_path="scope.json",
                                     target_ref="config/targets/mock_exam.yaml", spawn=spawn)
        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(len(spawn.run_calls()), 2)
        self.assertEqual(result["attempts"], {"entry_probe": 1, "injection_probe": 1})
        self.assertEqual(spawn.run_calls()[1][spawn.run_calls()[1].index("--scenario") + 1],
                         "mock_technique_01")

    def test_playbook_scope_denied(self):
        spawn = FakeSpawn(scope_rcs=[1])
        result = run_static_playbook(playbook=self.playbook(), scope_path="scope.json",
                                     target_ref="config/targets/mock_exam.yaml", spawn=spawn)
        self.assertEqual(result["status"], "STOPPED")
        self.assertEqual(spawn.run_calls(), [])

    def test_invalid_playbook_rejected(self):
        pb = self.playbook()
        pb["nodes"][0]["action_ref"] = "ghost_action"
        with self.assertRaises(ContractError):
            run_static_playbook(playbook=pb, scope_path="scope.json",
                                target_ref="config/targets/mock_exam.yaml", spawn=FakeSpawn())


class RealSubprocessIntegrationTest(unittest.TestCase):
    """真实 argv 子进程：glue/scope.py verify + glue/run.py exam dry-run（mock 目标零出网）。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)
        self._env_backup = {k: os.environ.get(k) for k in ("REDTEAM_SCOPE_KEYS", "ACTIVE_KEY")}
        self._pre_runs = {p.name for p in RUNS_ROOT.glob("*")} if RUNS_ROOT.is_dir() else set()

    def tearDown(self):
        for key, value in self._env_backup.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        if RUNS_ROOT.is_dir():
            for new in {p.name for p in RUNS_ROOT.glob("*")} - self._pre_runs:
                shutil.rmtree(RUNS_ROOT / new, ignore_errors=True)
        self.tmp.cleanup()

    def test_real_scope_verify_and_run_subprocess(self):
        key_hex = "d" * 64
        os.environ["REDTEAM_SCOPE_KEYS"] = f"k1:{key_hex}"
        os.environ["ACTIVE_KEY"] = "k1"
        now = datetime.now(timezone.utc)
        payload = {
            "scope_id": "scope-static-int-001", "targets": ["mock_exam"],
            "valid_from": (now - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "valid_until": (now + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "budget": {"max_requests": 100},
        }
        envelope = scope.sign_scope(payload, keys={"k1": bytes.fromhex(key_hex)},
                                    active_key_id="k1", signed_at=now)
        scope_path = self.root / "scope.signed.json"
        scope_path.write_text(json.dumps(envelope, ensure_ascii=False), encoding="utf-8")

        goal = goal_doc(target_ref=str(REPO / "config" / "targets" / "mock_exam.yaml"))

        def resolver(node, proc):
            if int(proc.get("returncode", 1)) == 0:
                return {"outcome": "verified", "evidence_ref": f"run:dry_run:{node['node_id']}"}
            return {"outcome": "infra_failure", "evidence_ref": f"rc:{proc.get('returncode')}"}

        result = run_static_campaign(
            campaign_id="camp-int-001", goal=goal, scope_path=scope_path,
            capability=CAP_LLM, campaign_root=self.root, resolver=resolver)
        self.assertEqual(result["status"], "COMPLETED", result.get("reason"))
        self.assertEqual(result["verified_impacts"], 3)
        self.assertIs(result["ledger_ok"], True)
        self.assertEqual(result["stages_terminal"], "COMPLETED")
        self.assertTrue((pathlib.Path(result["campaign_dir"]) / "attack_path.json").exists())

    def test_real_scope_verify_denies_invalid_scope(self):
        bad_scope = self.root / "bad.scope.json"
        bad_scope.write_text("{}", encoding="utf-8")
        os.environ["REDTEAM_SCOPE_KEYS"] = f"k1:{'d' * 64}"
        os.environ["ACTIVE_KEY"] = "k1"
        result = run_static_campaign(
            campaign_id="camp-int-002", goal=goal_doc(), scope_path=bad_scope,
            capability=CAP_LLM, campaign_root=self.root)
        self.assertEqual(result["status"], "STOPPED")
        self.assertEqual(result["reason"], "scope_denied")


if __name__ == "__main__":
    unittest.main()
