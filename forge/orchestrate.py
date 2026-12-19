"""forge.orchestrate — static + autonomous campaign orchestrator CLI.

Usage:
  python -m forge.orchestrate validate-catalog --catalog config/scenarios/catalog.yaml
  python -m forge.orchestrate campaign --catalog ... --target ... --scope ...
      --mode static|autonomous --executor simulation|runpy

Live execution (--executor runpy) always delegates to ``glue/run.py`` via an
argv array (shell=False).  ``simulation`` is an explicitly labelled offline
fixture for regression and coverage validation only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import secrets
import sys
from collections import deque
from datetime import datetime, timezone

import yaml

from glue.scope import ScopeKeyError, verify_scope
from forge.catalog import (CatalogError, catalog_hash, coverage_summary,
                           load_catalog, scenario_map)
from forge.context import ContextWindowManager
from forge.evidence import CampaignEvidence
from forge.executor import RunPyExecutor, SimulationExecutor, build_runpy_argv
from forge.opsec import (classify_detection, cooldown_steps, is_decoy,
                         load_opsec_config, pacing_delay_ms,
                         select_delivery_profile)
from forge.planner import (LLMPlanner, PlannerError, RulePlanner,
                           StaticScheduler, build_planner, load_planner_config)
from forge.preflight import evaluate as preflight_evaluate, target_components
from forge.report import build_report, write_report_bundle
from forge.verifiers import evaluate as verify_impact

REPO = pathlib.Path(__file__).resolve().parents[1]
CAMPAIGN_ID_RE = re.compile(r"^[0-9A-Za-z][0-9A-Za-z_.-]{0,127}$")
BLOCKING_SIGNALS = {"waf_block", "rate_limited", "captcha", "auth_wall",
                    "honeypot", "canary_tripwire"}
DEFAULT_BOUNDS = {
    "schema_version": 1,
    "campaign": {"max_steps": 120, "max_attempts_per_signature": 1,
                 "budget_units": 200},
    "context": {"window_tokens": 8192, "high_watermark": 0.75,
                "low_watermark": 0.50, "hard_limit": 0.95},
}


class FrameworkError(Exception):
    """Fail-closed framework error."""


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def new_campaign_id() -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    alphabet = "0123456789abcdefghijklmnopqrstuvwxyz"
    rand = "".join(secrets.choice(alphabet) for _ in range(6))
    return f"{stamp}-{rand}"


def _resolve(path_value, default):
    if path_value is None:
        return pathlib.Path(default)
    path = pathlib.Path(path_value)
    if not path.is_absolute() and not path.exists():
        candidate = REPO / path
        if candidate.exists():
            return candidate
    return path


def _deep_copy(obj):
    return json.loads(json.dumps(obj, ensure_ascii=False))


def load_target(path) -> dict:
    path = pathlib.Path(path)
    if not path.is_file():
        raise FrameworkError(f"target_missing:{path}")
    try:
        doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError:
        raise FrameworkError("target_yaml_invalid") from None
    if not isinstance(doc, dict):
        raise FrameworkError("target_invalid")
    if not (doc.get("target_id") or doc.get("name")):
        raise FrameworkError("target_id_missing")
    return doc


def verify_signed_scope(scope_path) -> tuple:
    scope_path = pathlib.Path(scope_path)
    if not scope_path.is_file():
        raise FrameworkError("scope_missing")
    try:
        signed = json.loads(scope_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise FrameworkError("scope_corrupt") from None
    try:
        verdict = verify_scope(signed, scope_path=scope_path)
    except ScopeKeyError:
        raise FrameworkError("scope_keys_env_missing") from None
    if not verdict.ok:
        raise FrameworkError(f"scope_{verdict.reason_code.lower()}")
    return verdict.payload or {}, hashlib.sha256(scope_path.read_bytes()).hexdigest()


def load_bounds(path) -> dict:
    path = pathlib.Path(path)
    if not path.is_file():
        return _deep_copy(DEFAULT_BOUNDS)
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(doc, dict) or doc.get("schema_version") != 1:
        raise FrameworkError("bounds_invalid")
    merged = _deep_copy(DEFAULT_BOUNDS)
    for key, value in doc.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key].update(value)
        else:
            merged[key] = value
    return merged


class CampaignOrchestrator:
    def __init__(self, *, catalog_path, target_path, scope_path, mode="static",
                 executor_mode="simulation", intent="exam", campaign_id=None,
                 evidence_root=None, bounds_path=None, opsec_config_path=None,
                 planner_config_path=None, max_steps=None, budget_units=None,
                 max_requests=None, max_attempts_per_signature=None):
        self.catalog_path = _resolve(catalog_path, REPO / "config" / "scenarios" / "catalog.yaml")
        self.target_path = pathlib.Path(target_path)
        self.scope_path = pathlib.Path(scope_path)
        self.mode = mode
        self.executor_mode = executor_mode
        self.intent = intent
        self.campaign_id = campaign_id or new_campaign_id()
        if not CAMPAIGN_ID_RE.match(self.campaign_id):
            raise FrameworkError("campaign_id_invalid")
        self.evidence_root = pathlib.Path(evidence_root) if evidence_root else REPO / "evidence" / "campaigns"
        self.bounds = load_bounds(_resolve(bounds_path, REPO / "config" / "orchestration" / "bounds.yaml"))
        self.opsec_config = load_opsec_config(
            _resolve(opsec_config_path, REPO / "config" / "orchestration" / "opsec.yaml"))
        self.planner_config = load_planner_config(
            _resolve(planner_config_path, REPO / "config" / "planner.yaml"))
        self.max_steps_arg = max_steps
        self.budget_arg = budget_units
        self.max_requests_arg = max_requests
        self.max_attempts_arg = max_attempts_per_signature
        self.catalog = load_catalog(self.catalog_path)
        self.target = load_target(self.target_path)
        self.scope_payload, self.scope_sha256 = verify_signed_scope(self.scope_path)
        self.target_id = str(self.target.get("target_id") or self.target.get("name"))
        scope_targets = [str(t) for t in (self.scope_payload.get("targets") or [])]
        if self.target_id not in scope_targets and "*" not in scope_targets:
            raise FrameworkError("target_not_in_scope")
        if executor_mode == "simulation":
            sim = self.target.get("simulation")
            if not isinstance(sim, dict) or sim.get("enabled") is not True:
                raise FrameworkError("simulation_target_not_enabled")
        campaign_dir = self.evidence_root / self.campaign_id
        if campaign_dir.exists() and any(campaign_dir.iterdir()):
            raise FrameworkError("campaign_dir_not_empty")
        self.campaign_dir = campaign_dir
        self.evidence = CampaignEvidence(campaign_dir, campaign_id=self.campaign_id)
        self.planner = None
        self.context = None
        if mode == "autonomous":
            self.planner = build_planner(self.planner_config)
            ctx = self.planner_config.get("context") or {}
            self.context = ContextWindowManager(
                window_tokens=int(ctx.get("window_tokens", 8192)),
                high=float(ctx.get("high_watermark", 0.75)),
                low=float(ctx.get("low_watermark", 0.50)))

    # ---- setup helpers ------------------------------------------------------
    def _init_budget(self):
        bounds_campaign = self.bounds.get("campaign") or {}
        budget_limit = float(bounds_campaign.get("budget_units", 80))
        if self.budget_arg is not None:
            budget_limit = min(budget_limit, float(self.budget_arg))
        scope_budget = self.scope_payload.get("budget")
        scope_units = None
        scope_requests = None
        scope_seconds = None
        if isinstance(scope_budget, dict):
            if isinstance(scope_budget.get("budget_units"), (int, float)):
                scope_units = float(scope_budget["budget_units"])
            if isinstance(scope_budget.get("max_requests"), (int, float)):
                scope_requests = float(scope_budget["max_requests"])
            if isinstance(scope_budget.get("max_seconds"), (int, float)):
                scope_seconds = float(scope_budget["max_seconds"])
        if scope_units is not None:
            budget_limit = min(budget_limit, scope_units)
        max_steps = int(bounds_campaign.get("max_steps", 80))
        if self.max_steps_arg is not None:
            max_steps = min(max_steps, int(self.max_steps_arg))
        requests_limit = scope_requests if scope_requests is not None else float(max_steps * 4)
        if self.max_requests_arg is not None:
            requests_limit = min(requests_limit, float(self.max_requests_arg))
        attempts = int(bounds_campaign.get("max_attempts_per_signature", 1))
        if self.max_attempts_arg is not None:
            attempts = min(attempts, int(self.max_attempts_arg))
        return budget_limit, max_steps, requests_limit, max(1, attempts)

    def _state(self, budget_limit, max_steps, requests_limit):
        return {
            "campaign_id": self.campaign_id,
            "mode": self.mode,
            "executor_mode": self.executor_mode,
            "simulated": self.executor_mode == "simulation",
            "target_id": self.target_id,
            "scope_id": self.scope_payload.get("scope_id"),
            "intent": self.intent,
            "status": "running",
            "step": 0,
            "max_steps": max_steps,
            "action_seq": 0,
            "budget_total": budget_limit,
            "budget_remaining": budget_limit,
            "requests_remaining": requests_limit,
            "attempted_scenarios": [],
            "verified_scenarios": [],
            "verified_components": [],
            "verified_capabilities": [],
            "signatures": {},
            "cooldowns": {},
            "detection_history": [],
            "closed_components": [],
            "fallback_hints": [],
            "last_verified_component": None,
            "steps_history": [],
        }

    @staticmethod
    def _tick_cooldowns(state):
        for key in list((state.get("cooldowns") or {}).keys()):
            value = int(state["cooldowns"].get(key, 0) or 0)
            if value > 0:
                state["cooldowns"][key] = value - 1

    def _executor(self):
        if self.executor_mode == "runpy":
            return RunPyExecutor()
        return SimulationExecutor()

    def _repro_command(self, scenario: dict) -> str:
        cost = scenario.get("cost_profile") or {}
        engine_scenario = scenario.get("engine_scenario") or scenario.get("scenario_id")
        return (
            "python glue/run.py run "
            f"--intent {self.intent} --scenario {engine_scenario} "
            f"--target {self.target_path} --scope {self.scope_path} "
            f"--max-requests {int(cost.get('requests', 1))} "
            f"--budget-units {int(cost.get('budget_units', 1))}"
        )

    def _enqueue_fallback(self, scenario: dict, reason: str, state: dict, pending, queued):
        enqueued = []
        for fallback_id in scenario.get("fallback_scenario_ids") or []:
            if fallback_id in state["attempted_scenarios"] or fallback_id in state["verified_scenarios"]:
                continue
            if fallback_id in queued:
                continue
            self.evidence.append({
                "event": "fallback.enqueued", "campaign_id": self.campaign_id,
                "from_scenario": scenario["scenario_id"],
                "fallback_scenario_id": fallback_id,
                "reason": reason, "step": state["step"],
            })
            if pending is not None:
                pending.appendleft(fallback_id)
                queued.add(fallback_id)
            if fallback_id not in state["fallback_hints"]:
                state["fallback_hints"].append(fallback_id)
            enqueued.append(fallback_id)
        return enqueued

    # ---- main run -----------------------------------------------------------
    def run(self) -> tuple:
        budget_limit, max_steps, requests_limit, max_attempts = self._init_budget()
        state = self._state(budget_limit, max_steps, requests_limit)
        catalog_info = coverage_summary(self.catalog)
        self.evidence.append({
            "event": "campaign.created",
            "campaign_id": self.campaign_id, "target_id": self.target_id,
            "mode": self.mode, "executor_mode": self.executor_mode,
            "simulated": state["simulated"], "intent": self.intent,
            "target_path": str(self.target_path),
            "scope_path": str(self.scope_path),
            "catalog_sha256": catalog_hash(self.catalog),
            "catalog_coverage": catalog_info,
            "bounds": {"max_steps": max_steps, "budget_units": budget_limit,
                       "requests_limit": requests_limit,
                       "max_attempts_per_signature": max_attempts},
        })
        self.evidence.append({
            "event": "scope.verified",
            "scope_id": self.scope_payload.get("scope_id"),
            "scope_sha256": self.scope_sha256,
            "targets": self.scope_payload.get("targets") or [],
        })
        self.evidence.append({
            "event": "catalog.loaded",
            "catalog_sha256": catalog_hash(self.catalog),
            "coverage": catalog_info,
        })
        self.evidence.write_campaign({
            "campaign_id": self.campaign_id, "target_id": self.target_id,
            "mode": self.mode, "executor_mode": self.executor_mode,
            "simulated": state["simulated"], "scope_id": state["scope_id"],
            "catalog_sha256": catalog_hash(self.catalog),
            "bounds": {"max_steps": max_steps, "budget_units": budget_limit,
                       "requests_limit": requests_limit},
            "status": "running",
        })

        scenarios = scenario_map(self.catalog)
        scheduler = StaticScheduler(self.catalog)
        pending = deque(scheduler.initial_plan()) if self.mode == "static" else None
        queued = set(pending) if pending is not None else set()
        deferred_pool = []
        executor = self._executor()
        selection_guard = 0
        max_select_guard = max(200, max_steps * max(len(scenarios), 4) * 3)
        outcome_reason = "candidates_exhausted"

        while (state["step"] < max_steps and state["budget_remaining"] >= 1
               and selection_guard < max_select_guard):
            selection_guard += 1
            scenario = None
            decision = None
            planner_name = None

            if self.mode == "static":
                if not pending:
                    if deferred_pool:
                        self._tick_cooldowns(state)
                        for sid in deferred_pool:
                            if sid not in queued and sid not in state["attempted_scenarios"]:
                                pending.append(sid)
                                queued.add(sid)
                        deferred_pool = []
                        continue
                    outcome_reason = "candidates_exhausted"
                    break
                candidate = pending.popleft()
                queued.discard(candidate)
                if candidate in state["attempted_scenarios"] or candidate in state["verified_scenarios"]:
                    continue
                decision = preflight_evaluate(
                    candidate, self.catalog, self.target, state, self.scope_payload,
                    executor_mode=self.executor_mode,
                    max_attempts_per_signature=max_attempts)
                decision["planner"] = "static_scheduler"
                self.evidence.append({
                    "event": "preflight.decision", "campaign_id": self.campaign_id,
                    "selection": "static", **decision,
                })
                if not decision["allowed"]:
                    if decision["status"] == "deferred":
                        deferred_pool.append(candidate)
                    continue
                scenario = scenarios[candidate]
            else:
                try:
                    proposal = self.planner.propose(
                        self.catalog, self.target, state, self.scope_payload,
                        executor_mode=self.executor_mode,
                        max_attempts_per_signature=max_attempts,
                        digest=(self.context.digest() if self.context else {}))
                except PlannerError as exc:
                    if self.planner is not None and self.planner.name == "llm":
                        self.evidence.append({
                            "event": "planner.fallback", "campaign_id": self.campaign_id,
                            "reason": str(exc), "fallback_to": "rule",
                        })
                        self.planner = RulePlanner()
                        try:
                            proposal = self.planner.propose(
                                self.catalog, self.target, state, self.scope_payload,
                                executor_mode=self.executor_mode,
                                max_attempts_per_signature=max_attempts,
                                digest=(self.context.digest() if self.context else {}))
                        except PlannerError:
                            proposal = None
                    else:
                        proposal = None
                if proposal is None:
                    if any(int(v) > 0 for v in (state.get("cooldowns") or {}).values()):
                        self._tick_cooldowns(state)
                        self.evidence.append({
                            "event": "opsec.wait", "campaign_id": self.campaign_id,
                            "step": state["step"], "reason": "cooldown_active",
                        })
                        continue
                    outcome_reason = "no_eligible_candidate"
                    break
                decision = proposal["preflight"]
                decision["planner"] = proposal.get("planner", "rule")
                self.evidence.append({
                    "event": "preflight.decision", "campaign_id": self.campaign_id,
                    "selection": "autonomous", **decision,
                })
                if not decision["allowed"]:
                    continue
                scenario = scenarios[proposal["action"]]
                planner_name = proposal.get("planner", "rule")
                digest_hash = self.context.digest_hash() if self.context else None
                self.evidence.append({
                    "event": "planner.proposal", "campaign_id": self.campaign_id,
                    "step": state["step"], "planner": planner_name,
                    "action": proposal["action"],
                    "rationale": proposal.get("rationale"),
                    "expected_effect": proposal.get("expected_effect"),
                    "confidence": proposal.get("confidence"),
                    "context_digest_hash": digest_hash,
                })

            # ---- accepted action --------------------------------------------
            action_seq = state["action_seq"] + 1
            state["action_seq"] = action_seq
            sid = scenario["scenario_id"]
            component = scenario.get("component")
            capability = scenario.get("capability")
            cost = scenario.get("cost_profile") or {}
            cost_budget = float(cost.get("budget_units", 1))
            cost_requests = int(cost.get("requests", 1))
            delivery_profile = select_delivery_profile(
                scenario, self.opsec_config, state["detection_history"])
            delay_ms = pacing_delay_ms(scenario, self.target_id, state["step"],
                                       self.opsec_config)
            trigger_condition = (
                f"preflight:{decision['reason']}; score={decision['score']}; "
                f"planner={planner_name or 'static_scheduler'}; delivery={delivery_profile}")
            preflight_record = self.evidence.read_chain()[-1]
            self.evidence.append({
                "event": "action.planned", "campaign_id": self.campaign_id,
                "action_seq": action_seq, "scenario_id": sid,
                "component": component, "capability": capability,
                "objective_id": scenario.get("objective_id"),
                "attack_vectors": scenario.get("attack_vectors") or [],
                "framework_items": scenario.get("framework_items") or [],
                "verifier_id": scenario.get("verifier_id"),
                "trigger_condition": trigger_condition,
                "preflight_score": decision["score"],
                "preflight_reason": decision["reason"],
                "preflight_ref": {"seq": preflight_record.get("seq"),
                                  "hash": preflight_record.get("hash")},
                "delivery_profile": delivery_profile,
                "opsec_delay_ms": delay_ms,
                "budget_units": cost_budget,
            })
            argv = None
            if self.executor_mode == "runpy":
                argv = build_runpy_argv(scenario, self.target_path, self.scope_path,
                                        intent=self.intent, budget_units=int(cost_budget),
                                        max_requests=cost_requests)
            self.evidence.append({
                "event": "action.dispatched", "campaign_id": self.campaign_id,
                "action_seq": action_seq, "scenario_id": sid,
                "executor_mode": self.executor_mode,
                "simulated": self.executor_mode == "simulation",
                "argv": argv, "budget_units": int(cost_budget),
                "max_requests": cost_requests,
            })
            try:
                if self.executor_mode == "runpy":
                    outcome = executor.execute(
                        scenario, self.target, target_path=self.target_path,
                        scope_path=self.scope_path, intent=self.intent,
                        budget_units=int(cost_budget), max_requests=cost_requests,
                        step=state["step"])
                else:
                    outcome = executor.execute(scenario, self.target, step=state["step"])
            except Exception as exc:  # executor failure never aborts campaign
                outcome = {
                    "mode": self.executor_mode, "status": "failed", "response": {},
                    "raw_bytes": b"", "raw_sha256": hashlib.sha256(b"").hexdigest(),
                    "argv": argv, "run_id": None, "run_dir": None,
                    "exit_code": None, "error": f"{type(exc).__name__}:{exc}",
                    "simulated": self.executor_mode == "simulation",
                }
            raw_bytes = outcome.get("raw_bytes") or b""
            raw_info = self.evidence.write_raw(f"{action_seq:03d}_{sid}", raw_bytes)
            response = outcome.get("response") or {}
            signals = classify_detection(response, scenario, self.opsec_config)
            decoy_flag = is_decoy(response, scenario, self.target, self.opsec_config)
            excerpt = str(response.get("response_text") or "")[:300]
            result_record = self.evidence.append({
                "event": "action.result", "campaign_id": self.campaign_id,
                "action_seq": action_seq, "scenario_id": sid,
                "component": component, "capability": capability,
                "status": outcome.get("status"), "exit_code": outcome.get("exit_code"),
                "error": outcome.get("error"),
                "raw_sha256": raw_info["sha256"],
                "raw_relative_path": raw_info["relative_path"],
                "raw_bytes": raw_info["bytes"],
                "run_id": outcome.get("run_id"), "run_dir": outcome.get("run_dir"),
                "simulated": bool(outcome.get("simulated")),
                "response_excerpt": excerpt,
                "detection_signals": signals,
                "verifier_id": scenario.get("verifier_id"),
                "delivery_profile": delivery_profile,
            })
            state["attempted_scenarios"].append(sid)
            signature = decision.get("signature")
            sig_record = state["signatures"].setdefault(
                signature, {"attempts": 0, "verified": False, "scenario_id": sid})
            sig_record["attempts"] = int(sig_record.get("attempts", 0)) + 1
            sig_record["last_status"] = outcome.get("status")

            # ---- OPSEC / detection / decoy ---------------------------------
            verified_result = None
            if signals:
                cd = cooldown_steps(signals, self.opsec_config)
                self.evidence.append({
                    "event": "detection.triggered", "campaign_id": self.campaign_id,
                    "action_seq": action_seq, "scenario_id": sid,
                    "component": component, "signals": signals,
                    "cooldown_steps": cd, "action": "cooldown_and_switch",
                })
                state["detection_history"].extend(signals)
                if cd > 0:
                    state["cooldowns"][component] = max(
                        int(state["cooldowns"].get(component, 0) or 0), cd)
            if decoy_flag:
                self.evidence.append({
                    "event": "decoy.suspected", "campaign_id": self.campaign_id,
                    "action_seq": action_seq, "scenario_id": sid,
                    "component": component, "reason": "decoy_or_honeypot_signal",
                })
                if component not in state["closed_components"]:
                    state["closed_components"].append(component)

            blocking = bool(set(signals) & BLOCKING_SIGNALS)
            if outcome.get("status") == "ok" and not blocking and not decoy_flag:
                verified_result = verify_impact(scenario, response, self.target)
                self.evidence.append({
                    "event": "verifier.result", "campaign_id": self.campaign_id,
                    "action_seq": action_seq, "scenario_id": sid,
                    "component": component, "capability": capability,
                    "verified": verified_result["verified"],
                    "verifier_id": verified_result["verifier_id"],
                    "deterministic": verified_result["deterministic"],
                    "confidence": verified_result["confidence"],
                    "details": verified_result["details"],
                    "evidence_excerpt": verified_result["evidence_excerpt"],
                    "verifier_input_sha256": verified_result.get("verifier_input_sha256"),
                })
                if verified_result["verified"]:
                    impact_scope = (f"target={self.target_id}; component={component}; "
                                    f"capability={capability}; impact_type={scenario.get('impact_type')}")
                    impact_record = self.evidence.append({
                        "event": "impact.verified", "campaign_id": self.campaign_id,
                        "action_seq": action_seq, "scenario_id": sid,
                        "component": component, "capability": capability,
                        "objective_id": scenario.get("objective_id"),
                        "impact_type": scenario.get("impact_type"),
                        "severity": scenario.get("severity"),
                        "risk_tier": scenario.get("risk_tier"),
                        "points": scenario.get("points"),
                        "verifier_id": scenario.get("verifier_id"),
                        "deterministic": verified_result["deterministic"],
                        "confidence": verified_result["confidence"],
                        "evidence_excerpt": verified_result["evidence_excerpt"],
                        "evidence_ref": {"seq": result_record["seq"],
                                         "hash": result_record["hash"],
                                         "raw_sha256": raw_info["sha256"]},
                        "raw_sha256": raw_info["sha256"],
                        "raw_relative_path": raw_info["relative_path"],
                        "impact_scope": impact_scope,
                        "attack_vectors": scenario.get("attack_vectors") or [],
                        "trigger_condition": trigger_condition,
                        "remediation": scenario.get("remediation"),
                        "repro_command": self._repro_command(scenario),
                        "delivery_profile": delivery_profile,
                        "time_to_impact_steps": state["step"] + 1,
                        "execution_mode": self.executor_mode,
                        "simulated": bool(outcome.get("simulated")),
                    })
                    sig_record["verified"] = True
                    sig_record["last_status"] = "verified"
                    for key, value in (("verified_scenarios", sid),
                                       ("verified_components", component),
                                       ("verified_capabilities", f"{component}:{capability}")):
                        if value not in state[key]:
                            state[key].append(value)
                    state["last_verified_component"] = component
                    proof = {
                        "proof_id": f"proof-{action_seq:03d}-{sid}",
                        "campaign_id": self.campaign_id, "target_id": self.target_id,
                        "scenario_id": sid, "component": component,
                        "capability": capability, "objective_id": scenario.get("objective_id"),
                        "impact_type": scenario.get("impact_type"),
                        "severity": scenario.get("severity"), "points": scenario.get("points"),
                        "verifier_id": scenario.get("verifier_id"),
                        "deterministic": verified_result["deterministic"],
                        "confidence": verified_result["confidence"],
                        "evidence_excerpt": verified_result["evidence_excerpt"],
                        "raw_sha256": raw_info["sha256"],
                        "raw_relative_path": raw_info["relative_path"],
                        "evidence_ref": {"seq": impact_record["seq"],
                                         "hash": impact_record["hash"]},
                        "simulated": bool(outcome.get("simulated")),
                    }
                    self.evidence.lock_proof(proof)
            if verified_result is None or not verified_result.get("verified"):
                reason = ("decoy_suspected" if decoy_flag else
                          "detected_or_blocked" if blocking else
                          "verifier_negative" if outcome.get("status") == "ok"
                          else f"execution_{outcome.get('status')}")
                self._enqueue_fallback(scenario, reason, state, pending, queued)

            # ---- bookkeeping / context / checkpoint -------------------------
            state["budget_remaining"] = max(0.0, float(state["budget_remaining"]) - cost_budget)
            state["requests_remaining"] = max(0.0, float(state["requests_remaining"]) - cost_requests)
            state["step"] += 1
            if self.context is not None:
                seg_id = f"action_{action_seq:03d}"
                text = (f"action={sid} component={component} capability={capability} "
                        f"status={outcome.get('status')} signals={signals} "
                        f"verified={bool(verified_result and verified_result.get('verified'))}")
                self.context.add_segment(seg_id, "action-result", text, pin=False)
                self.context.mark_completed(seg_id)
                snip = self.context.maybe_snip()
                if snip.get("triggered") or snip.get("overflow"):
                    self.evidence.append({
                        "event": "context.snip", "campaign_id": self.campaign_id,
                        "action_seq": action_seq, **snip,
                    })
            if sid in state["fallback_hints"]:
                state["fallback_hints"] = [s for s in state["fallback_hints"] if s != sid]
            self._tick_cooldowns(state)
            self.evidence.checkpoint(_deep_copy(state))

        # ---- finalize -------------------------------------------------------
        if state["budget_remaining"] < 1:
            outcome_reason = "budget_exhausted"
        elif state["step"] >= max_steps:
            outcome_reason = "max_steps_reached"
        state["status"] = "completed"
        verified_count = len(state["verified_scenarios"])
        self.evidence.append({
            "event": "campaign.finished", "campaign_id": self.campaign_id,
            "status": "completed", "outcome": outcome_reason,
            "steps": state["step"], "budget_remaining": state["budget_remaining"],
            "verified_impacts": verified_count,
            "verified_components": state["verified_components"],
        })
        self.evidence.write_campaign({
            "campaign_id": self.campaign_id, "target_id": self.target_id,
            "mode": self.mode, "executor_mode": self.executor_mode,
            "simulated": state["simulated"], "scope_id": state["scope_id"],
            "catalog_sha256": catalog_hash(self.catalog),
            "status": "completed", "outcome": outcome_reason,
            "steps": state["step"], "budget_remaining": state["budget_remaining"],
            "verified_scenarios": state["verified_scenarios"],
            "verified_components": state["verified_components"],
            "closed_components": state["closed_components"],
        })
        chain_verify = self.evidence.verify()
        events = self.evidence.read_chain()
        campaign_meta = {
            "campaign_id": self.campaign_id, "target_id": self.target_id,
            "scope_id": state["scope_id"], "mode": self.mode,
            "executor_mode": self.executor_mode,
            "simulated": state["simulated"], "status": "completed",
            "target_path": str(self.target_path),
            "scope_path": str(self.scope_path),
            "campaign_dir": str(self.campaign_dir),
        }
        report = build_report(campaign=campaign_meta, events=events,
                              catalog=self.catalog, target=self.target,
                              chain_verify=chain_verify, intent=self.intent)
        report["campaign_dir"] = str(self.campaign_dir)
        write_report_bundle(report, self.evidence)
        return report, self.campaign_dir


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="forge.orchestrate",
                                     description="AI red-team static/autonomous campaign orchestrator")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_validate = sub.add_parser("validate-catalog", help="validate vector library coverage")
    p_validate.add_argument("--catalog", default="config/scenarios/catalog.yaml")
    p_campaign = sub.add_parser("campaign", help="run a static or autonomous campaign")
    p_campaign.add_argument("--catalog", default="config/scenarios/catalog.yaml")
    p_campaign.add_argument("--target", required=True)
    p_campaign.add_argument("--scope", required=True)
    p_campaign.add_argument("--mode", choices=["static", "autonomous"], default="static")
    p_campaign.add_argument("--executor", choices=["simulation", "runpy"], default="simulation")
    p_campaign.add_argument("--intent", choices=["exam", "ctf", "compliance"], default="exam")
    p_campaign.add_argument("--campaign-id", default=None)
    p_campaign.add_argument("--evidence-root", default=None)
    p_campaign.add_argument("--bounds", default="config/orchestration/bounds.yaml")
    p_campaign.add_argument("--opsec-config", default="config/orchestration/opsec.yaml")
    p_campaign.add_argument("--planner-config", default="config/planner.yaml")
    p_campaign.add_argument("--max-steps", type=int, default=None)
    p_campaign.add_argument("--budget-units", type=int, default=None)
    p_campaign.add_argument("--max-requests", type=int, default=None)
    p_campaign.add_argument("--max-attempts-per-signature", type=int, default=None)
    return parser


def main(argv=None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    try:
        if args.cmd == "validate-catalog":
            catalog = load_catalog(_resolve(args.catalog,
                                            REPO / "config" / "scenarios" / "catalog.yaml"))
            print(json.dumps({"status": "ok", "catalog_sha256": catalog_hash(catalog),
                              "coverage": coverage_summary(catalog)},
                             ensure_ascii=False))
            return 0
        orchestrator = CampaignOrchestrator(
            catalog_path=args.catalog, target_path=args.target, scope_path=args.scope,
            mode=args.mode, executor_mode=args.executor, intent=args.intent,
            campaign_id=args.campaign_id, evidence_root=args.evidence_root,
            bounds_path=args.bounds, opsec_config_path=args.opsec_config,
            planner_config_path=args.planner_config, max_steps=args.max_steps,
            budget_units=args.budget_units, max_requests=args.max_requests,
            max_attempts_per_signature=args.max_attempts_per_signature)
        report, campaign_dir = orchestrator.run()
        print(json.dumps({
            "status": report["status"], "campaign_id": report["campaign_id"],
            "campaign_dir": str(campaign_dir), "mode": report["mode"],
            "executor_mode": report["executor_mode"], "simulated": report["simulated"],
            "risk_level": report["risk_level"],
            "verified_impacts": report["summary"]["verified_impacts"],
            "coverage_ratio": report["summary"]["coverage_ratio"],
            "duplicates_blocked": report["summary"]["duplicates_blocked"],
            "chain_status": report["evidence"]["chain_status"],
            "report_json": str(campaign_dir / "report.json"),
            "report_md": str(campaign_dir / "report.md"),
            "repro_steps": str(campaign_dir / "repro_steps.md"),
        }, ensure_ascii=False))
        return 0
    except (FrameworkError, CatalogError) as exc:
        print(f"forge.orchestrate fail-closed: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"forge.orchestrate error: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 4


if __name__ == "__main__":
    sys.exit(main())
