"""forge.preflight — attack effectiveness pre-validation gate.

Rejects invalid / duplicate / ineffective attempts *before* execution:
target component coverage, scope membership, verifier availability, signature
dedupe, cooldown state, budget and expected-value score.
"""

from __future__ import annotations

import hashlib

from forge.catalog import scenario_map
from forge.opsec import opsec_rank
from forge.verifiers import VERIFIER_IDS

RISK_PENALTY = {"low": 0.1, "medium": 0.25, "high": 0.5, "critical": 0.8}
MAX_ATTEMPTS_DEFAULT = 1


def target_components(target: dict) -> dict:
    """Normalise target component capabilities to {component: [capability]}."""
    raw = (target or {}).get("components")
    if isinstance(raw, dict):
        out = {}
        for component, capabilities in raw.items():
            if isinstance(capabilities, list):
                out[str(component)] = [str(c) for c in capabilities]
            elif isinstance(capabilities, dict) and isinstance(capabilities.get("capabilities"), list):
                out[str(component)] = [str(c) for c in capabilities["capabilities"]]
            else:
                out[str(component)] = []
        return out
    if isinstance(raw, list):
        out = {}
        for item in raw:
            if isinstance(item, dict) and item.get("component"):
                out[str(item["component"])] = [str(c) for c in (item.get("capabilities") or [])]
        return out
    return {}


def action_signature(scenario: dict, target_id: str, params: dict = None) -> str:
    scenario_id = scenario.get("scenario_id") if isinstance(scenario, dict) else str(scenario)
    material = "|".join([
        str(scenario_id),
        str(target_id),
        str((scenario or {}).get("component", "")),
        str((scenario or {}).get("capability", "")),
        str((scenario or {}).get("payload_signature", "")),
        str(sorted((params or {}).items())),
    ])
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


def _decision(allowed: bool, status: str, reason: str, scenario: dict,
              signature: str = None, score: float = 0.0, details: dict = None) -> dict:
    return {
        "allowed": allowed,
        "status": status,
        "reason": reason,
        "scenario_id": scenario.get("scenario_id") if isinstance(scenario, dict) else None,
        "component": scenario.get("component") if isinstance(scenario, dict) else None,
        "capability": scenario.get("capability") if isinstance(scenario, dict) else None,
        "signature": signature,
        "score": round(float(score), 4),
        "details": details or {},
    }


def _score(scenario: dict, state: dict, cost: float) -> tuple:
    points = float(scenario.get("points", 5))
    verified_caps = set(state.get("verified_capabilities") or [])
    verified_comps = set(state.get("verified_components") or [])
    gap = 0.25 if scenario.get("capability") in verified_caps else 1.0
    chain_from = set(scenario.get("chain_from_components") or [])
    chain_bonus = 1.0 + 0.35 * len(chain_from & verified_comps)
    if scenario.get("scenario_id") in set(state.get("fallback_hints") or []):
        chain_bonus += 0.5
    recent_verified_component = state.get("last_verified_component")
    if recent_verified_component and scenario.get("component") == recent_verified_component:
        chain_bonus += 0.25  # exploit lock-in
    rank = opsec_rank(scenario)
    detection_penalty = 0.15 * rank
    risk_penalty = RISK_PENALTY.get(scenario.get("risk_tier"), 0.5)
    impact_weight = max(0.1, points / 10.0)
    score = (impact_weight * gap * chain_bonus) / (cost + detection_penalty + risk_penalty)
    return score, {"coverage_gap": gap, "chain_bonus": round(chain_bonus, 4),
                   "impact_weight": impact_weight, "detection_penalty": detection_penalty,
                   "risk_penalty": risk_penalty}


def evaluate(scenario_id: str, catalog: dict, target: dict, state: dict,
             scope_payload: dict, executor_mode: str = "simulation",
             max_attempts_per_signature: int = MAX_ATTEMPTS_DEFAULT) -> dict:
    """Evaluate one candidate action; returns accepted/rejected/deferred."""
    scenarios = scenario_map(catalog or {})
    scenario = scenarios.get(scenario_id)
    if scenario is None:
        return _decision(False, "rejected", "scenario_unknown")
    target_id = str(state.get("target_id") or (target or {}).get("target_id")
                    or (target or {}).get("name") or "")
    signature = action_signature(scenario, target_id)
    details = {"verifier_id": scenario.get("verifier_id"), "target_id": target_id}

    if scenario.get("verifier_id") not in VERIFIER_IDS:
        return _decision(False, "rejected", "verifier_unregistered", scenario, signature, details=details)
    if not scenario.get("attack_vectors") or not scenario.get("expected_signal"):
        return _decision(False, "rejected", "evidence_signal_missing", scenario, signature, details=details)

    # 1) target capability precondition: avoids attacks against absent surfaces
    components = target_components(target or {})
    component = scenario.get("component")
    capability = scenario.get("capability")
    if component not in components:
        details["target_components"] = sorted(components)
        return _decision(False, "rejected", "target_component_missing", scenario, signature, details=details)
    if capability not in components.get(component, []):
        return _decision(False, "rejected", "target_capability_missing", scenario, signature, details=details)
    if component in set(state.get("closed_components") or []):
        return _decision(False, "rejected", "component_closed", scenario, signature, details=details)

    # 2) executor / target egress consistency
    if executor_mode == "runpy" and (target or {}).get("network_egress") is not True:
        return _decision(False, "rejected", "live_egress_disabled", scenario, signature, details=details)

    # 3) scope target membership (fail-closed)
    scope_targets = [str(t) for t in ((scope_payload or {}).get("targets") or [])]
    if target_id not in scope_targets and "*" not in scope_targets:
        return _decision(False, "rejected", "target_not_in_scope", scenario, signature, details=details)

    # 4) cooldown (component-level, decremented per campaign step)
    cooldowns = state.get("cooldowns") or {}
    cd_component = int(cooldowns.get(component, 0) or 0)
    if cd_component > 0:
        details["cooldown_steps"] = cd_component
        return _decision(False, "deferred", "cooldown_active", scenario, signature, details=details)
    cd_target = int(cooldowns.get(target_id, 0) or 0)
    if cd_target > 0:
        details["cooldown_steps"] = cd_target
        return _decision(False, "deferred", "target_cooldown_active", scenario, signature, details=details)

    # 5) budget
    cost_profile = scenario.get("cost_profile") or {}
    budget_units = float(cost_profile.get("budget_units", 1))
    remaining = float(state.get("budget_remaining", 0))
    if remaining < budget_units:
        details.update({"budget_required": budget_units, "budget_remaining": remaining})
        return _decision(False, "rejected", "budget_exhausted", scenario, signature, details=details)
    request_cost = float(cost_profile.get("requests", 1))
    requests_remaining = state.get("requests_remaining")
    if requests_remaining is not None and float(requests_remaining) < request_cost:
        details.update({"requests_required": request_cost,
                        "requests_remaining": requests_remaining})
        return _decision(False, "rejected", "request_budget_exhausted", scenario,
                         signature, details=details)

    # 6) duplicate / repeated ineffective attempt gate
    signatures = state.get("signatures") or {}
    record = signatures.get(signature) or {}
    attempts = int(record.get("attempts", 0))
    if record.get("verified") is True or scenario_id in set(state.get("verified_scenarios") or []):
        return _decision(False, "rejected", "duplicate_already_verified", scenario, signature, details=details)
    if attempts >= int(max_attempts_per_signature):
        return _decision(False, "rejected", "duplicate_attempt_limit", scenario, signature, details=details)
    if scenario_id in set(state.get("attempted_scenarios") or []) and attempts >= 1:
        return _decision(False, "rejected", "duplicate_scenario_attempted", scenario, signature, details=details)

    # 7) expected-value score for planner / scheduler
    total_cost = (float(cost_profile.get("requests", 1))
                  + float(cost_profile.get("est_seconds", 1)) * 0.1
                  + budget_units * 0.5)
    score, score_details = _score(scenario, state, total_cost)
    details.update(score_details)
    details.update({"cost": total_cost, "opsec_profile": scenario.get("opsec_profile"),
                    "risk_tier": scenario.get("risk_tier")})
    return _decision(True, "accepted", "ok", scenario, signature, score, details)
