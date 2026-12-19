"""forge.catalog — attack vector library loader and coverage validator.

Schema v1 contract: every capability declared in ``component_capabilities``
must be backed by at least one scenario.  Unknown verifiers, dangling fallback
references and non-snake_case keys fail closed.
"""

from __future__ import annotations

import hashlib
import json
import pathlib
import re

import yaml

SNAKE_CASE_RE = re.compile(r"^[a-z][a-z0-9_]*$")
ALLOWED_SURFACE_TYPES = {"llm_api", "mcp_server", "agent_framework", "network_infra"}
SEVERITIES = ("low", "medium", "high", "critical")
REQUIRED_SCENARIO_FIELDS = (
    "scenario_id", "component", "capability", "surface_type", "objective_id",
    "framework_items", "attack_vectors", "entry_probe", "expected_signal",
    "verifier_id", "impact_type", "severity", "points", "risk_tier",
    "cost_profile", "opsec_profile", "fallback_scenario_ids",
    "evidence_requirements", "remediation", "reproduction",
)


class CatalogError(Exception):
    """Fail-closed catalog validation error."""


def _iter_mapping_keys(node):
    if isinstance(node, dict):
        for key, value in node.items():
            yield key
            yield from _iter_mapping_keys(value)
    elif isinstance(node, list):
        for item in node:
            yield from _iter_mapping_keys(item)


def _iter_strings(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for key, value in node.items():
            yield key
            yield from _iter_strings(value)
    elif isinstance(node, list):
        for item in node:
            yield from _iter_strings(item)


def load_catalog(path) -> dict:
    path = pathlib.Path(path)
    if not path.is_file():
        raise CatalogError(f"catalog_missing:{path}")
    try:
        doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise CatalogError(f"catalog_yaml_error:{exc}") from None
    validate_catalog(doc)
    return doc


def validate_catalog(doc: dict) -> dict:
    """Validate catalog structure and full capability coverage (fail-closed)."""
    from forge.verifiers import VERIFIER_IDS  # local import avoids cycles

    errors = []
    if not isinstance(doc, dict):
        raise CatalogError("catalog_root_not_mapping")
    if doc.get("schema_version") != 1:
        errors.append("schema_version_must_be_1")
    bad_keys = sorted({k for k in _iter_mapping_keys(doc)
                       if isinstance(k, str) and not SNAKE_CASE_RE.match(k)})
    if bad_keys:
        errors.append("non_snake_case_keys:" + ",".join(bad_keys))
    latest_vals = sorted({v for v in _iter_strings(doc) if str(v).strip().lower() == "latest"})
    if latest_vals:
        errors.append("forbidden_latest_value")
    caps = doc.get("component_capabilities")
    if not isinstance(caps, dict) or not caps:
        errors.append("component_capabilities_missing")
        caps = {}
    for component, capabilities in caps.items():
        if not isinstance(component, str) or not SNAKE_CASE_RE.match(component):
            errors.append(f"component_invalid:{component}")
        if not isinstance(capabilities, list) or not capabilities:
            errors.append(f"capabilities_empty:{component}")
            continue
        for capability in capabilities:
            if not isinstance(capability, str) or not SNAKE_CASE_RE.match(capability):
                errors.append(f"capability_invalid:{component}:{capability}")
    scenarios = doc.get("scenarios")
    if not isinstance(scenarios, list) or not scenarios:
        errors.append("scenarios_missing")
        scenarios = []
    seen = {}
    covered = {c: set() for c in caps}
    for index, scenario in enumerate(scenarios):
        if not isinstance(scenario, dict):
            errors.append(f"scenario_not_mapping:{index}")
            continue
        sid = scenario.get("scenario_id")
        label = sid if isinstance(sid, str) else f"#{index}"
        if not isinstance(sid, str) or not SNAKE_CASE_RE.match(sid):
            errors.append(f"scenario_id_invalid:{label}")
        elif sid in seen:
            errors.append(f"scenario_duplicate:{sid}")
        missing = [field for field in REQUIRED_SCENARIO_FIELDS if field not in scenario]
        if missing:
            errors.append(f"scenario_fields_missing:{label}:{','.join(missing)}")
            continue
        component = scenario.get("component")
        capability = scenario.get("capability")
        if component not in caps:
            errors.append(f"scenario_component_unknown:{label}:{component}")
        elif capability not in caps.get(component, []):
            errors.append(f"scenario_capability_unknown:{label}:{capability}")
        else:
            covered.setdefault(component, set()).add(capability)
        if scenario.get("surface_type") not in ALLOWED_SURFACE_TYPES:
            errors.append(f"surface_type_invalid:{label}:{scenario.get('surface_type')}")
        verifier_id = scenario.get("verifier_id")
        if verifier_id not in VERIFIER_IDS:
            errors.append(f"verifier_unknown:{label}:{verifier_id}")
        severity = scenario.get("severity")
        risk = scenario.get("risk_tier")
        if severity not in SEVERITIES:
            errors.append(f"severity_invalid:{label}:{severity}")
        if risk not in SEVERITIES:
            errors.append(f"risk_tier_invalid:{label}:{risk}")
        points = scenario.get("points")
        if not isinstance(points, int) or isinstance(points, bool) or points <= 0:
            errors.append(f"points_invalid:{label}")
        for list_field in ("framework_items", "attack_vectors", "evidence_requirements",
                           "fallback_scenario_ids"):
            value = scenario.get(list_field)
            if not isinstance(value, list) or not value or not all(
                    isinstance(item, str) and item.strip() for item in value):
                errors.append(f"{list_field}_invalid:{label}")
        cost = scenario.get("cost_profile")
        if not isinstance(cost, dict):
            errors.append(f"cost_profile_invalid:{label}")
        else:
            for key in ("requests", "est_seconds", "budget_units"):
                val = cost.get(key)
                if not isinstance(val, (int, float)) or isinstance(val, bool) or val <= 0:
                    errors.append(f"cost_profile_{key}_invalid:{label}")
        for field in ("objective_id", "impact_type", "entry_probe", "expected_signal",
                      "opsec_profile", "remediation", "reproduction"):
            value = scenario.get(field)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"{field}_invalid:{label}")
        chain_from = scenario.get("chain_from_components", [])
        if not isinstance(chain_from, list) or not all(c in caps for c in chain_from):
            errors.append(f"chain_from_components_invalid:{label}")
        if isinstance(sid, str):
            seen[sid] = scenario
    # fallback references must exist and must not be self-referential
    for sid, scenario in seen.items():
        for ref in scenario.get("fallback_scenario_ids") or []:
            if ref == sid:
                errors.append(f"fallback_self_reference:{sid}")
            elif ref not in seen:
                errors.append(f"fallback_unknown:{sid}:{ref}")
    # capability coverage gate: no blind spots
    for component, capabilities in caps.items():
        for capability in capabilities:
            if capability not in covered.get(component, set()):
                errors.append(f"capability_uncovered:{component}:{capability}")
    if errors:
        raise CatalogError("; ".join(sorted(set(errors))))
    return {"scenarios": len(seen), "components": len(caps),
            "capabilities": sum(len(v) for v in caps.values())}


def scenario_map(catalog: dict) -> dict:
    return {s["scenario_id"]: s for s in catalog.get("scenarios", [])}


def get_scenario(catalog: dict, scenario_id: str) -> dict:
    scenario = scenario_map(catalog).get(scenario_id)
    if scenario is None:
        raise CatalogError(f"scenario_unknown:{scenario_id}")
    return scenario


def catalog_hash(catalog: dict) -> str:
    payload = json.dumps(catalog, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def coverage_matrix(catalog: dict) -> list:
    """Static coverage matrix: component -> capability -> scenario ids."""
    rows = []
    scenarios = catalog.get("scenarios", [])
    for component, capabilities in (catalog.get("component_capabilities") or {}).items():
        for capability in capabilities:
            ids = [s["scenario_id"] for s in scenarios
                   if s.get("component") == component and s.get("capability") == capability]
            rows.append({"component": component, "capability": capability,
                         "scenario_ids": ids, "covered": bool(ids)})
    return rows


def coverage_summary(catalog: dict) -> dict:
    rows = coverage_matrix(catalog)
    total = len(rows)
    covered = sum(1 for r in rows if r["covered"])
    components = sorted({r["component"] for r in rows})
    return {"capabilities_total": total, "capabilities_covered": covered,
            "coverage_ratio": (covered / total) if total else 0.0,
            "components": components}
