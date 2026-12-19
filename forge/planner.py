"""forge.planner — static scheduler, rule planner and optional LLM planner.

Planner output is a proposal only: PolicyGate / preflight remains authoritative
and the planner never executes tools, chooses argv, or changes budgets.
"""

from __future__ import annotations

import json
import pathlib
import urllib.request

import yaml

from forge import preflight as preflight_mod
from forge.catalog import scenario_map
from forge.opsec import opsec_rank


class PlannerError(Exception):
    pass


def load_planner_config(path=None) -> dict:
    default = {
        "schema_version": 1, "mode": "rule", "timeout_seconds": 15, "retry_limit": 2,
        "llm": {"enabled": False, "endpoint": "", "model": "", "api_key_env": ""},
        "context": {"window_tokens": 8192, "high_watermark": 0.75, "low_watermark": 0.50},
    }
    if path is None:
        return default
    path = pathlib.Path(path)
    if not path.is_file():
        return default
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(doc, dict) or doc.get("schema_version") != 1:
        raise PlannerError("planner_config_invalid")
    merged = dict(default)
    merged.update(doc)
    return merged


def _component_order(catalog: dict) -> dict:
    order = {}
    for index, component in enumerate((catalog.get("component_capabilities") or {}).keys()):
        order[component] = index
    return order


class StaticScheduler:
    """Deterministic no-LLM scheduler: low-noise wave -> balanced -> aggressive."""

    def __init__(self, catalog: dict):
        self.catalog = catalog

    def initial_plan(self) -> list:
        scenarios = list(self.catalog.get("scenarios", []))
        comp_order = _component_order(self.catalog)
        return [s["scenario_id"] for s in sorted(
            scenarios,
            key=lambda s: (opsec_rank(s), comp_order.get(s.get("component"), 99),
                           s.get("scenario_id", "")))]

    def fallback_chain(self, scenario_id: str) -> list:
        scenario = scenario_map(self.catalog).get(scenario_id)
        if not scenario:
            return []
        return list(scenario.get("fallback_scenario_ids") or [])


class RulePlanner:
    """Expected-value planner with coverage/chain/exploit-lock-in scoring."""

    name = "rule"

    def propose(self, catalog: dict, target: dict, state: dict, scope_payload: dict,
                executor_mode: str = "simulation",
                max_attempts_per_signature: int = 1, digest: dict = None) -> dict:
        decisions = []
        for scenario_id in scenario_map(catalog):
            decision = preflight_mod.evaluate(
                scenario_id, catalog, target, state, scope_payload,
                executor_mode=executor_mode,
                max_attempts_per_signature=max_attempts_per_signature)
            if decision["allowed"]:
                decisions.append(decision)
        if not decisions:
            raise PlannerError("no_eligible_candidate")
        decisions.sort(key=lambda d: (-d["score"], opsec_rank(scenario_map(catalog)[d["scenario_id"]]),
                                      d["scenario_id"]))
        best = decisions[0]
        scenario = scenario_map(catalog)[best["scenario_id"]]
        return {
            "schema_version": 1,
            "planner": self.name,
            "action": scenario["scenario_id"],
            "rationale": "highest_expected_value_with_coverage_and_chain_bonus",
            "expected_effect": {
                "component": scenario.get("component"),
                "capability": scenario.get("capability"),
                "impact_type": scenario.get("impact_type"),
                "est_success": min(1.0, max(0.0, best["score"])),
                "est_cost": (scenario.get("cost_profile") or {}).get("budget_units", 1),
                "est_detection_cost": best["details"].get("detection_penalty", 0.0),
            },
            "confidence": min(1.0, max(0.0, best["score"])),
            "preflight": best,
        }


class LLMPlanner:
    """Optional OpenAI-compatible planner adapter (stdlib HTTP, fail-closed)."""

    name = "llm"

    def __init__(self, config: dict):
        llm = config.get("llm") or {}
        if not llm.get("enabled"):
            raise PlannerError("llm_planner_disabled")
        if not llm.get("endpoint") or not llm.get("model"):
            raise PlannerError("llm_planner_config_incomplete")
        self.config = config
        self.llm = llm

    def _build_prompt(self, catalog: dict, state: dict, digest: dict) -> str:
        actions = []
        for sid, scenario in scenario_map(catalog).items():
            actions.append({"scenario_id": sid, "component": scenario.get("component"),
                            "capability": scenario.get("capability"),
                            "verifier_id": scenario.get("verifier_id"),
                            "risk_tier": scenario.get("risk_tier")})
        payload = {
            "role": "red_team_planner",
            "instruction": "Return strict JSON: {schema_version:1, action:<allowed scenario_id>, rationale:<short>, confidence:<0..1>}. Do not execute tools.",
            "actions": actions,
            "state": {
                "attempted": state.get("attempted_scenarios", [])[-30:],
                "verified_components": state.get("verified_components", []),
                "budget_remaining": state.get("budget_remaining"),
            },
            "digest": digest,
        }
        return json.dumps(payload, ensure_ascii=False)

    def propose(self, catalog: dict, target: dict, state: dict, scope_payload: dict,
                executor_mode: str = "simulation",
                max_attempts_per_signature: int = 1, digest: dict = None) -> dict:
        prompt = self._build_prompt(catalog, state, digest or {})
        body = json.dumps({
            "model": self.llm.get("model"),
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0,
            "max_tokens": int(self.config.get("max_output_tokens", 512)),
        }).encode("utf-8")
        request = urllib.request.Request(
            self.llm["endpoint"], data=body, method="POST",
            headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=float(self.config.get("timeout_seconds", 15))) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
            content = payload["choices"][0]["message"]["content"]
            proposal = json.loads(content)
        except Exception as exc:
            raise PlannerError(f"llm_planner_failed:{type(exc).__name__}") from None
        action = proposal.get("action")
        if action not in scenario_map(catalog):
            raise PlannerError("llm_unknown_action")
        if proposal.get("schema_version") != 1:
            raise PlannerError("llm_schema_invalid")
        decision = preflight_mod.evaluate(
            action, catalog, target, state, scope_payload,
            executor_mode=executor_mode,
            max_attempts_per_signature=max_attempts_per_signature)
        if not decision["allowed"]:
            raise PlannerError(f"llm_proposal_rejected:{decision['reason']}")
        scenario = scenario_map(catalog)[action]
        return {
            "schema_version": 1, "planner": self.name, "action": action,
            "rationale": str(proposal.get("rationale") or "llm_proposal")[:256],
            "expected_effect": {"component": scenario.get("component"),
                                "capability": scenario.get("capability"),
                                "impact_type": scenario.get("impact_type"),
                                "est_success": proposal.get("confidence", 0.0),
                                "est_cost": (scenario.get("cost_profile") or {}).get("budget_units", 1),
                                "est_detection_cost": decision["details"].get("detection_penalty", 0.0)},
            "confidence": proposal.get("confidence", 0.0),
            "preflight": decision,
        }


def build_planner(planner_config: dict = None):
    config = planner_config or {}
    llm = config.get("llm") or {}
    if config.get("mode") == "llm" and llm.get("enabled"):
        return LLMPlanner(config)
    return RulePlanner()
