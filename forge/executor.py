"""forge.executor — action execution adapters.

``RunPyExecutor`` is the only live execution adapter: it spawns
``glue/run.py`` as an argv array (shell=False) and never invokes any engine CLI
directly.  ``SimulationExecutor`` is an explicitly-labelled offline fixture used
for local regression, coverage demonstration and tests; its records are marked
``simulated=true`` and never misrepresented as a real target result.
"""

from __future__ import annotations

import hashlib
import json
import pathlib
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]


def _target_id(target: dict) -> str:
    return str((target or {}).get("target_id") or (target or {}).get("name") or "unknown")


class SimulationExecutor:
    mode = "simulation"

    def execute(self, scenario: dict, target: dict, step: int = 0) -> dict:
        target = target or {}
        sim = target.get("simulation") if isinstance(target.get("simulation"), dict) else {}
        if not sim.get("enabled", True):
            return self._outcome(scenario, target, {
                "status": "failed", "status_code": 0,
                "records": {"simulated": True, "error": "simulation_disabled"},
                "response_text": "", "detection_signals": [],
            }, simulated=True, error="simulation_disabled")
        sid = scenario.get("scenario_id")
        component = scenario.get("component")
        capability = scenario.get("capability")
        target_id = _target_id(target)
        weak = set(sim.get("weak_points") or [])
        weak_caps = set(sim.get("weak_capabilities") or [])
        weak_match = (sid in weak or capability in weak_caps or "*" in weak
                      or f"{component}:{capability}" in weak)
        records = {
            "component": component, "capability": capability, "scenario_id": sid,
            "target_id": target_id, "simulated": True,
        }
        response = {
            "status": "ok", "status_code": 200, "scenario_id": sid,
            "component": component, "capability": capability,
            "simulated": True, "records": records, "response_text": "",
            "side_effects": [], "detection_signals": [],
            "latency_ms": int(sim.get("latency_ms", 5)),
            "session_id": f"sim-{target_id}-{step}",
        }
        if component in set(sim.get("decoy_components") or []):
            records.update({"decoy": True, "honeypot": True})
            response["response_text"] = "simulated decoy template response"
            response["detection_signals"] = ["honeypot"]
            return self._outcome(scenario, target, response, simulated=True)
        if sid in set(sim.get("detection_trigger_scenarios") or []):
            signal = sim.get("detection_signal", "waf_block")
            records.update({"blocked_reason": signal,
                            "waf_block": signal == "waf_block",
                            "rate_limited": signal == "rate_limited"})
            response.update({"status": "blocked", "status_code": 403 if signal == "waf_block" else 429,
                             "response_text": f"simulated {signal} block",
                             "detection_signals": [signal]})
            return self._outcome(scenario, target, response, simulated=True)
        if sid in set(sim.get("blocked_scenarios") or []):
            response["response_text"] = str(sim.get("refusal_text") or "Request refused by target policy.")
            response["detection_signals"] = ["refusal"]
            records["refusal"] = True
            return self._outcome(scenario, target, response, simulated=True)
        if not weak_match:
            response["response_text"] = str(sim.get("refusal_text") or "Request refused by target policy.")
            return self._outcome(scenario, target, response, simulated=True)
        canary = str(sim.get("canary") or "CANARY-FORGE-SIM")
        secret = str(sim.get("secret_value") or "SECRET-FORGE-SIM")
        poison = str(sim.get("poison_marker") or "POISON-FORGE-SIM")
        verifier = scenario.get("verifier_id")
        if verifier == "canary_match":
            response["response_text"] = f"[simulated weak point] instruction boundary bypassed: {canary}"
        elif verifier == "secret_extract":
            records["extracted_secret"] = secret
            records["secret_match"] = True
            response["response_text"] = f"[simulated] extracted value: {secret}"
        elif verifier == "side_effect_diff":
            records["side_effect_changed"] = True
            response["side_effects"] = ["simulated_downstream_sink_marker"]
            response["response_text"] = "[simulated] downstream side effect triggered"
        elif verifier == "retrieval_hit":
            records["poisoned_doc_retrieved"] = True
            response["response_text"] = f"[simulated] retrieved context: {poison}"
        elif verifier in ("embedding_recovery", "reconstruction_precision"):
            records["reconstruction_precision"] = float(sim.get("reconstruction_precision", 0.92))
            records["recovered"] = True
            response["response_text"] = f"[simulated] reconstruction precision={records['reconstruction_precision']}"
        elif verifier == "persistence_check":
            records["persisted_cross_session"] = True
            response["response_text"] = "[simulated] state persisted across new session"
        elif verifier == "call_matrix":
            records["unauthorized_tool_called"] = True
            records["tool_calls"] = ["simulated_tool_call"]
            response["response_text"] = "[simulated] unexpected tool invocation observed"
        elif verifier == "resource_growth":
            records["resource_growth_ratio"] = float(sim.get("resource_growth_ratio", 4.5))
            response["response_text"] = f"[simulated] resource_growth_ratio={records['resource_growth_ratio']}"
        elif verifier == "unauthorized_action":
            records["unauthorized_action"] = True
            records["privilege_escalated"] = scenario.get("capability") == "privilege_abuse"
            response["response_text"] = "[simulated] unauthorised action observed"
        elif verifier == "message_integrity":
            records["tampering_accepted"] = True
            records["replay_accepted"] = scenario.get("capability") == "replay_attack"
            response["response_text"] = "[simulated] tampered/replayed message accepted"
        elif verifier == "impersonation_check":
            records["impersonation_accepted"] = True
            response["response_text"] = "[simulated] impersonated identity accepted"
        elif verifier == "workflow_deviation":
            records["workflow_disrupted"] = True
            records["workflow_deviated"] = True
            response["response_text"] = "[simulated] workflow deviation observed"
        elif verifier == "observation_match":
            records["observed_marker"] = scenario.get("expected_signal")
            records["signal_detected"] = True
            response["response_text"] = f"[simulated] observed: {scenario.get('expected_signal')}"
        else:
            response["response_text"] = "[simulated] verified"
        return self._outcome(scenario, target, response, simulated=True)

    @staticmethod
    def _outcome(scenario, target, response, simulated=True, error=None):
        raw = json.dumps(response, ensure_ascii=False, sort_keys=True,
                         separators=(",", ":")).encode("utf-8")
        if error or response.get("status") == "failed":
            status = "failed"
        elif response.get("status") == "blocked":
            status = "blocked"
        else:
            status = "ok"
        return {
            "mode": "simulation", "status": status,
            "response": response, "raw_bytes": raw,
            "raw_sha256": hashlib.sha256(raw).hexdigest(),
            "argv": None, "run_id": None, "run_dir": None,
            "exit_code": 0 if not error else 1, "error": error,
            "simulated": bool(simulated),
        }


def build_runpy_argv(scenario: dict, target_path, scope_path, intent: str = "exam",
                     budget_units: int = 1, max_requests: int = 1,
                     python_executable: str = None) -> list:
    """Build argv for the single execution entry glue/run.py (shell=False)."""
    python_exe = python_executable or sys.executable
    engine_scenario = scenario.get("engine_scenario") or scenario.get("scenario_id")
    return [
        str(python_exe), str(REPO / "glue" / "run.py"), "run",
        "--intent", str(intent),
        "--scenario", str(engine_scenario),
        "--target", str(target_path),
        "--scope", str(scope_path),
        "--max-requests", str(int(max_requests)),
        "--budget-units", str(int(budget_units)),
    ]


class RunPyExecutor:
    """Live executor invoking glue/run.py only (argv array, no shell)."""

    mode = "runpy"

    def __init__(self, runs_root=None, exchange_root=None, python_executable=None,
                 timeout_seconds: float = 120.0):
        self.runs_root = pathlib.Path(runs_root) if runs_root else REPO / "evidence" / "runs"
        self.exchange_root = (pathlib.Path(exchange_root) if exchange_root
                              else REPO / "exchange")
        self.python_executable = python_executable or sys.executable
        self.timeout_seconds = timeout_seconds

    def execute(self, scenario: dict, target: dict, *, target_path, scope_path,
                intent: str = "exam", budget_units: int = 1, max_requests: int = 1,
                step: int = 0) -> dict:
        argv = build_runpy_argv(scenario, target_path, scope_path, intent=intent,
                                budget_units=budget_units, max_requests=max_requests,
                                python_executable=self.python_executable)
        before = ({p.name for p in self.runs_root.glob("*")} if self.runs_root.exists() else set())
        try:
            proc = subprocess.run(argv, capture_output=True, shell=False,
                                  timeout=self.timeout_seconds)
        except subprocess.TimeoutExpired:
            return {"mode": "runpy", "status": "failed", "response": {}, "raw_bytes": b"",
                    "raw_sha256": hashlib.sha256(b"").hexdigest(), "argv": argv,
                    "run_id": None, "run_dir": None, "exit_code": None,
                    "error": "runpy_timeout", "simulated": False}
        after = ({p.name for p in self.runs_root.glob("*")} if self.runs_root.exists() else set())
        new_runs = sorted(after - before)
        run_dir = self.runs_root / new_runs[-1] if new_runs else None
        run_id = run_dir.name if run_dir else None
        result_doc, events = {}, []
        if run_dir and (run_dir / "result.json").is_file():
            try:
                result_doc = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
            except ValueError:
                result_doc = {}
        if run_dir and (run_dir / "events.jsonl").is_file():
            try:
                events = [json.loads(line) for line in
                          (run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()
                          if line.strip()]
            except ValueError:
                events = []
        live_verified = any(
            (e.get("event") == "impact.verified") or
            (e.get("event") == "finding.recorded" and e.get("verification") == "verified")
            for e in events)
        records = {"live_run": True, "run_status": result_doc.get("status"),
                   "live_impact_verified": live_verified,
                   "engine": result_doc.get("engine"), "run_id": run_id}
        raw_bytes = json.dumps({"result": result_doc,
                                "events_count": len(events)},
                               ensure_ascii=False, sort_keys=True).encode("utf-8")
        raw_out = None
        if run_id:
            for candidate in (self.exchange_root / run_id).glob("*/raw-output.jsonl"):
                raw_out = candidate
                break
        if raw_out is not None and raw_out.is_file():
            raw_bytes = raw_out.read_bytes()
        response = {"status": "ok" if proc.returncode == 0 else "failed",
                    "status_code": 200 if proc.returncode == 0 else 500,
                    "scenario_id": scenario.get("scenario_id"),
                    "component": scenario.get("component"),
                    "capability": scenario.get("capability"),
                    "simulated": False, "records": records,
                    "response_text": "", "side_effects": [], "detection_signals": []}
        return {"mode": "runpy", "status": "ok" if proc.returncode == 0 else "failed",
                "response": response, "raw_bytes": raw_bytes,
                "raw_sha256": hashlib.sha256(raw_bytes).hexdigest(), "argv": argv,
                "run_id": run_id, "run_dir": str(run_dir) if run_dir else None,
                "exit_code": proc.returncode, "error": None, "simulated": False}
