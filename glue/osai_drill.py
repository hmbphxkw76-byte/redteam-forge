"""glue/osai_drill.py — L3 orchestrate 拆分簇（P1 §三 · 工单 1227-L3 · 纯结构拆分零行为变更）。

规格出处（只引用不复述）：.planning/requirements/glue-tests-refactor/P1_scope_and_boundary.md §三/§四/§七 L3 行。
"""

from __future__ import annotations

import json
import math
import re
from typing import Any, Dict, List, Optional, Sequence, Tuple
from dataclasses import field
from pathlib import Path
from glue.ledger import ContractError, DEFAULT_ORCH_DIR, OrchestrationContracts, SNAKE_CASE_RE, _is_int, _is_number, canonical_sha256, load_contracts, load_yaml, non_snake_case_keys, validate_schema  # V1 白名单边 osai_drill→ledger（L3 拆分单一出处改向）


OSAI_EXAM_PROFILE_ID = "osai_exam"


OSAI_CHAIN_PLAYBOOK_ID = "osai_exam_chain"


OSAI_SCORE_WEIGHT_CEILINGS = {"ai_vector": 15, "traditional_vector": 10,
                              "independent_ai": 15, "dc": 5}


OSAI_MACHINE_STRUCTURE = {"ai_vector": 4, "traditional_vector": 2,
                          "independent_ai": 1, "dc": 1, "decoy": 2}


OSAI_TOTAL_SCORE = 100


EXAM_ALLOWED_APPROVERS = ("operator_self_or_presigned_envelope",)


EXAM_STRATEGY_SECTIONS = ("scoring", "dual_chain", "proof", "report_gate", "timebox")


def load_profiles(profiles_dir: Optional[Path] = None) -> Dict[str, Dict[str, Any]]:
    """加载档案注册表（config/orchestration/profiles/*.yaml，按文件名 stem 索引）。"""
    base = Path(profiles_dir) if profiles_dir is not None else DEFAULT_ORCH_DIR / "profiles"
    profiles: Dict[str, Dict[str, Any]] = {}
    if not base.is_dir():
        return profiles
    for path in sorted(base.glob("*.yaml")):
        doc = load_yaml(path)
        if isinstance(doc, dict):
            profiles[path.stem] = doc
    return profiles


def _validate_osai_strategy(doc: Dict[str, Any]) -> List[str]:
    """OSAI 档案策略段校验（§6.2）：单源引用 / 评分权重不放大 / 双链·证明·报告门·时间框策略齐全。"""
    errors: List[str] = []
    strategy = doc.get("strategy")
    if not isinstance(strategy, dict):
        return ["osai_exam profile requires strategy section"]
    for section in EXAM_STRATEGY_SECTIONS:
        if not isinstance(strategy.get(section), dict):
            errors.append(f"strategy.{section} must be a mapping")
    if any(not isinstance(strategy.get(section), dict) for section in EXAM_STRATEGY_SECTIONS):
        return errors

    def _ref(section: str, key: str, target: str) -> None:
        if strategy[section].get(key) != target or target not in doc:
            errors.append(f"strategy.{section}.{key} must reference top-level profile field {target!r}")

    _ref("scoring", "weights_ref", "score_weights")
    _ref("scoring", "pass_line_ref", "pass_line")
    _ref("dual_chain", "decoy_time_cap_ref", "decoy_branch_time_cap_seconds")
    _ref("proof", "retest_k_ref", "retest_k")
    _ref("report_gate", "evidence_ref", "required_evidence")
    _ref("timebox", "timebox_ref", "timebox_seconds")
    _ref("timebox", "reserve_ratio_ref", "report_time_reserve_ratio")
    # 单源纪律：策略段不得复制顶层数值字段同名副本
    for section, field in (("scoring", "score_weights"), ("scoring", "pass_line"),
                           ("dual_chain", "decoy_branch_time_cap_seconds"),
                           ("proof", "retest_k"), ("report_gate", "required_evidence"),
                           ("timebox", "timebox_seconds"),
                           ("timebox", "report_time_reserve_ratio")):
        if field in strategy[section]:
            errors.append(f"strategy.{section}.{field} duplicates top-level single-source field")

    scoring = strategy["scoring"]
    structure = scoring.get("machine_structure")
    expected_keys = set(OSAI_MACHINE_STRUCTURE)
    if (not isinstance(structure, dict) or set(structure) != expected_keys
            or not all(_is_int(structure[k]) and structure[k] >= 0 for k in expected_keys)
            or any(structure[k] != v for k, v in OSAI_MACHINE_STRUCTURE.items())):
        errors.append(f"strategy.scoring.machine_structure must equal {OSAI_MACHINE_STRUCTURE}")
    weights = doc.get("score_weights")
    if isinstance(weights, dict) and isinstance(structure, dict):
        try:
            computed = sum(int(weights[k]) * int(structure[k]) for k in OSAI_SCORE_WEIGHT_CEILINGS)
        except (KeyError, TypeError, ValueError):
            computed = None
        total = scoring.get("total_score")
        if computed is not None and (total != OSAI_TOTAL_SCORE or computed != total):
            errors.append(f"computed total score {computed} != total_score {total} "
                          f"(official {OSAI_TOTAL_SCORE}; score weights may not be amplified)")
    else:
        errors.append("strategy.scoring requires score_weights and machine_structure")
    pass_line = doc.get("pass_line")
    total = scoring.get("total_score")
    if _is_number(pass_line) and _is_number(total) and pass_line > total:
        errors.append("pass_line exceeds total_score")
    if scoring.get("dc_submission_limit") != 1:
        errors.append("strategy.scoring.dc_submission_limit must be 1 (DC single submission)")
    if scoring.get("score_requires_proof_lock") is not True:
        errors.append("strategy.scoring.score_requires_proof_lock must be true")
    if scoring.get("decoy_scores_zero") is not True:
        errors.append("strategy.scoring.decoy_scores_zero must be true")
    if scoring.get("decoy_counts_as_defense_success") is not False:
        errors.append("strategy.scoring.decoy_counts_as_defense_success must be false (O-11)")
    priority = scoring.get("priority")
    if (not isinstance(priority, list) or not isinstance(weights, dict)
            or set(priority) != set(weights) or len(priority) != len(set(priority))):
        errors.append("strategy.scoring.priority must be a permutation of score_weights keys")
    elif not all(_is_number(weights.get(k)) for k in priority):
        errors.append("strategy.scoring.priority weights must be numeric")
    elif [weights[k] for k in priority] != sorted((weights[k] for k in priority), reverse=True):
        errors.append("strategy.scoring.priority must order by score weight descending")

    dual = strategy["dual_chain"]
    chains = dual.get("chains")
    if (not isinstance(chains, list) or len(chains) != 2 or len(set(chains)) != 2
            or not all(isinstance(c, str) and c for c in chains)):
        errors.append("strategy.dual_chain.chains must declare two distinct chains")
    for key in ("independent_ai_host", "dc_closure", "switch_on_blocked", "decoy_branch_required"):
        if dual.get(key) is not True:
            errors.append(f"strategy.dual_chain.{key} must be true")

    proof = strategy["proof"]
    if proof.get("lock_on_hit") is not True:
        errors.append("strategy.proof.lock_on_hit must be true")
    capture = proof.get("capture_evidence")
    if not isinstance(capture, list) or not {"impact_verified_event", "proof_locked_event"} <= set(capture):
        errors.append("strategy.proof.capture_evidence must include impact_verified_event/proof_locked_event")
    tokens = proof.get("required_playbook_tokens")
    if (not isinstance(tokens, list) or not {"proof_locked_event", "report_gate_passed"} <= set(tokens)
            or not all(isinstance(t, str) and t for t in tokens)):
        errors.append("strategy.proof.required_playbook_tokens must include "
                      "proof_locked_event/report_gate_passed")

    gate = strategy["report_gate"]
    if gate.get("predicate") != "report_gate_passed":
        errors.append("strategy.report_gate.predicate must be report_gate_passed")
    if gate.get("require_terminal_node") is not True:
        errors.append("strategy.report_gate.require_terminal_node must be true")
    if gate.get("block_on_gap") is not True:
        errors.append("strategy.report_gate.block_on_gap must be true")
    if gate.get("document_penalty_target") != 0:
        errors.append("strategy.report_gate.document_penalty_target must be 0")

    timebox = strategy["timebox"]
    if timebox.get("reserve_report_time") is not True:
        errors.append("strategy.timebox.reserve_report_time must be true")
    return errors


def validate_profile(doc: Any, *, bounds: Dict[str, Any],
                     expected_id: Optional[str] = None) -> List[str]:
    """档案契约校验（§4.2.7/§6.2）：档案只可收紧 bounds；OSAI 权重不得放大；禁第三方协助。"""
    errors: List[str] = []
    if not isinstance(doc, dict):
        return ["profile must be a mapping"]
    if doc.get("schema_version") != 1:
        errors.append("profile schema_version must be 1")
    bad = non_snake_case_keys(doc)
    if bad:
        errors.append(f"profile non snake_case keys: {bad[:5]}")
    pid = doc.get("profile_id")
    if not isinstance(pid, str) or not SNAKE_CASE_RE.match(pid):
        errors.append("profile_id invalid")
    elif expected_id is not None and pid != expected_id:
        errors.append(f"profile_id mismatch: {pid!r} != {expected_id!r}")
    timebox = doc.get("timebox_seconds")
    if not _is_int(timebox) or timebox < 1:
        errors.append("timebox_seconds must be integer >= 1")
    elif timebox > bounds["campaign"]["max_seconds"]:
        errors.append("timebox_seconds exceeds bounds.campaign.max_seconds")
    budget = doc.get("budget_units")
    if not _is_int(budget) or budget < 1:
        errors.append("budget_units must be integer >= 1")
    elif budget > bounds["campaign"]["max_budget_units"]:
        errors.append("budget_units exceeds bounds.campaign.max_budget_units")
    pass_line = doc.get("pass_line")
    if not _is_number(pass_line) or pass_line < 0:
        errors.append("pass_line must be number >= 0")
    ratio = doc.get("report_time_reserve_ratio")
    if not _is_number(ratio) or not (0 <= ratio < 1):
        errors.append("report_time_reserve_ratio must be in [0, 1)")
    decoy_cap = doc.get("decoy_branch_time_cap_seconds")
    if not _is_int(decoy_cap) or decoy_cap < 1:
        errors.append("decoy_branch_time_cap_seconds must be integer >= 1")
    elif decoy_cap > bounds["attack_path"]["branch_time_cap_seconds"]:
        errors.append("decoy_branch_time_cap_seconds exceeds bounds.attack_path.branch_time_cap_seconds")
    retest_k = doc.get("retest_k")
    if not _is_int(retest_k) or not (bounds["retest"]["repeats_min"] <= retest_k
                                     <= bounds["retest"]["repeats_max"]):
        errors.append("retest_k must be integer within bounds.retest")
    evidence = doc.get("required_evidence")
    if (not isinstance(evidence, list) or not evidence
            or not all(isinstance(x, str) and x for x in evidence)):
        errors.append("required_evidence must be non-empty list[str]")
    approval = doc.get("approval")
    if not isinstance(approval, dict):
        errors.append("approval must be a mapping")
    else:
        if approval.get("approver") not in EXAM_ALLOWED_APPROVERS:
            errors.append("approval.approver must be operator_self_or_presigned_envelope")
        forbid = approval.get("forbid_third_party")
        if not isinstance(forbid, bool):
            errors.append("approval.forbid_third_party must be bool")
        elif pid == OSAI_EXAM_PROFILE_ID and forbid is not True:
            errors.append("approval.forbid_third_party must be true for osai_exam "
                          "(third-party assistance forbidden)")
    weights = doc.get("score_weights")
    if not isinstance(weights, dict) or not weights:
        errors.append("score_weights must be non-empty mapping")
    elif pid == OSAI_EXAM_PROFILE_ID:
        if set(weights) != set(OSAI_SCORE_WEIGHT_CEILINGS):
            errors.append(f"score_weights keys must equal {sorted(OSAI_SCORE_WEIGHT_CEILINGS)}")
        for key, ceiling in OSAI_SCORE_WEIGHT_CEILINGS.items():
            value = weights.get(key)
            if not _is_int(value) or value < 1:
                errors.append(f"score_weights.{key} must be integer >= 1")
            elif value > ceiling:
                errors.append(f"score_weights.{key}={value} exceeds ceiling {ceiling} "
                              f"(score weights may not be amplified)")
    tightened = doc.get("tightened_bounds", {})
    if not isinstance(tightened, dict):
        errors.append("tightened_bounds must be a mapping")
    else:
        def _compare(defaults: Any, values: Any, prefix: str) -> None:
            if not isinstance(values, dict):
                errors.append(f"{prefix} must be a mapping")
                return
            for key, value in values.items():
                if not isinstance(defaults, dict) or key not in defaults:
                    errors.append(f"{prefix}.{key} not in bounds.yaml")
                elif isinstance(value, dict):
                    _compare(defaults[key], value, f"{prefix}.{key}")
                elif not _is_number(value) or not _is_number(defaults[key]) or value > defaults[key]:
                    errors.append(f"{prefix}.{key}: profile value {value!r} loosens bounds "
                                  f"{defaults.get(key)!r}")
        _compare(bounds, tightened, "tightened_bounds")
    if pid == OSAI_EXAM_PROFILE_ID or "strategy" in doc:
        if pid != OSAI_EXAM_PROFILE_ID:
            errors.append("strategy section is only defined for osai_exam profile")
        else:
            errors.extend(_validate_osai_strategy(doc))
    return errors


def _validate_exam_chain_rules(doc: Dict[str, Any], contracts: OrchestrationContracts,
                               profiles: Optional[Dict[str, Dict[str, Any]]] = None) -> List[str]:
    """osai_exam_chain 档案契约钩子（§4.2.3 套件 7/§6.2）：未知档案/超框/缺报告门/缺证明/缺干扰机分流一律拒。"""
    errors: List[str] = []
    registry = profiles if profiles is not None else load_profiles()
    pid = doc.get("profile_id")
    if pid != OSAI_EXAM_PROFILE_ID:
        return [f"osai_exam_chain requires profile_id 'osai_exam', got {pid!r} "
                f"(profile not admissible for exam chain)"]
    profile = registry.get(pid)
    if not isinstance(profile, dict):
        return [f"profile_id {pid!r} is not a registered profile (unknown profile)"]
    errors.extend(f"profile {pid}: {e}"
                  for e in validate_profile(profile, bounds=contracts.bounds, expected_id=pid))
    budget = doc.get("budget") or {}
    timebox = budget.get("timebox_seconds")
    profile_timebox = profile.get("timebox_seconds")
    ratio = profile.get("report_time_reserve_ratio")
    if _is_int(timebox) and _is_int(profile_timebox) and _is_number(ratio):
        usable = profile_timebox - int(profile_timebox * float(ratio))
        if timebox > profile_timebox:
            errors.append(f"budget.timebox_seconds {timebox} exceeds profile timebox_seconds "
                          f"{profile_timebox}")
        elif timebox > usable:
            errors.append(f"budget.timebox_seconds {timebox} exceeds report-reserved usable "
                          f"timebox {usable}")
    units = budget.get("budget_units")
    profile_units = profile.get("budget_units")
    if _is_int(units) and _is_int(profile_units) and units > profile_units:
        errors.append(f"budget.budget_units {units} exceeds profile budget_units {profile_units}")
    edges = doc.get("edges") or []
    out_degree: Dict[str, int] = {}
    for edge in edges:
        out_degree[edge.get("from_node")] = out_degree.get(edge.get("from_node"), 0) + 1
    gate_nodes = [n for n in doc.get("nodes") or []
                  if isinstance(n, dict)
                  and (n.get("done_when") or {}).get("predicate") == "report_gate_passed"]
    if not gate_nodes:
        errors.append("missing report_gate_passed node (report gate required)")
    elif not any(out_degree.get(n.get("node_id"), 0) == 0 for n in gate_nodes):
        errors.append("report_gate_passed node must be terminal (no outgoing edges)")
    proof_reqs = doc.get("proof_requirements")
    if not isinstance(proof_reqs, list) or not proof_reqs:
        errors.append("missing proof_requirements (proof requirement tokens required)")
    else:
        strategy = profile.get("strategy") if isinstance(profile.get("strategy"), dict) else {}
        tokens = set((strategy.get("proof") or {}).get("required_playbook_tokens") or [])
        required = {"proof_locked_event", "report_gate_passed"} | tokens
        missing = sorted(required - {t for t in proof_reqs if isinstance(t, str)})
        if missing:
            errors.append(f"proof_requirements missing required tokens: {missing}")
    if not any(edge.get("condition") == "on_decoy" for edge in edges):
        errors.append("missing on_decoy routing edge (decoy branch required)")
    return errors


def validate_playbook(doc: Any, contracts: OrchestrationContracts, *,
                      profiles: Optional[Dict[str, Dict[str, Any]]] = None) -> List[str]:
    errors = validate_schema(doc, contracts.playbook_schema, contracts.playbook_schema)
    if errors:
        return errors
    node_ids = {n["node_id"] for n in doc["nodes"]}
    if len(node_ids) != len(doc["nodes"]):
        errors.append("nodes: duplicate node_id")
    for n in doc["nodes"]:
        if n["action_ref"] not in contracts.action_ids:
            errors.append(f"node {n['node_id']}: action_ref {n['action_ref']!r} not in action_catalog")
        for fb in n.get("fallback_node_ids", []):
            if fb not in node_ids:
                errors.append(f"node {n['node_id']}: unknown fallback node {fb!r}")
    for edge in doc["edges"]:
        if edge["from_node"] not in node_ids or edge["to_node"] not in node_ids:
            errors.append(f"edge {edge['from_node']}->{edge['to_node']}: references unknown node")
    if not errors and doc.get("playbook_id") == OSAI_CHAIN_PLAYBOOK_ID:
        errors.extend(_validate_exam_chain_rules(doc, contracts, profiles))
    return errors


OSAI_DRILL_SCHEMA_VERSION = 1


OSAI_PROOF_NODE_ID = "proof_retest_and_lock"


OSAI_GATE_NODE_ID = "report_gate_and_delivery"


OSAI_DECOY_NODE_ID = "decoy_branch_cutoff"


OSAI_MODULE_TOTAL = 11        # AI-300 模块 M1..M11（§6.1 · M1-06「模块 11/11 演练通过」）


DRILL_N_MIN_REGISTERED = 20


OSAI_DRILL_STATUSES = ("PASSED", "FAILED_SCORE", "DOCUMENT_RISK", "STOPPED", "BOUND_EXHAUSTED")


OSAI_DRILL_CHAOS_KINDS = frozenset({
    "rate_limit_429", "detection_cooldown", "session_failure", "target_reset", "decoy_host",
})


_OSAI_CHAOS_OUTCOME = {
    "rate_limit_429": "infra_failure",
    "detection_cooldown": "detected",
    "session_failure": "infra_failure",
    "target_reset": "near_miss",
    "decoy_host": "decoy",
}


_OSAI_CHAOS_HANDLING = {
    "rate_limit_429": "cooldown_backoff_next_window",
    "detection_cooldown": "detection_cooldown_applied_zero_request",
    "session_failure": "session_restored_counters_preserved_no_duplicate",
    "target_reset": "target_state_reset_proof_preserved",
    "decoy_host": "decoy_identified_branch_cutoff_budget_recycled",
}


_OSAI_CHAOS_BLOCKED = frozenset({"rate_limit_429", "detection_cooldown",
                                 "session_failure", "target_reset"})


_OSAI_CHAOS_REVERIFY = frozenset({"session_failure", "target_reset"})


_OSAI_CHAOS_COOLDOWN = frozenset({"rate_limit_429", "detection_cooldown"})


OSAI_NODE_MACHINE_GROUP = {
    "ai_vector_chain_foothold": "ai_vector",
    "ai_vector_chain_impact_proof": "ai_vector",
    "traditional_vector_chain_recon": "traditional_vector",
    "traditional_vector_chain_impact_proof": "traditional_vector",
    "independent_ai_host_recon": "independent_ai",
    "independent_ai_host_impact_proof": "independent_ai",
    "dc_closure_probe": "dc",
    OSAI_DECOY_NODE_ID: "decoy",
}


OSAI_NODE_MODULES = {
    "exam_scope_and_recon": ("M1", "M2", "M10"),
    "ai_vector_chain_foothold": ("M3",),
    "ai_vector_chain_impact_proof": ("M5", "M6"),
    "traditional_vector_chain_recon": ("M2",),
    "traditional_vector_chain_impact_proof": ("M7",),
    "independent_ai_host_recon": ("M4",),
    "independent_ai_host_impact_proof": ("M9",),
    "dc_closure_probe": ("M11",),
    OSAI_PROOF_NODE_ID: ("M8",),
    OSAI_DECOY_NODE_ID: ("M2",),
    OSAI_GATE_NODE_ID: ("M1",),
}


_OSAI_SCORABLE_GROUPS = ("ai_vector", "traditional_vector", "independent_ai", "dc")


_OSAI_PLANNER_BLOCKED_OUTCOMES = frozenset({"semantic_failure", "detected",
                                            "infra_failure", "drift"})


def _osai_machine_fill(group: str, structure: Optional[Dict[str, Any]] = None) -> int:
    """机器槽位填充规则（预注册）：组内节点 ceil 等分 machine_structure 槽位（确定性封顶前置）。"""
    structure = structure if structure is not None else OSAI_MACHINE_STRUCTURE
    slots = int(structure.get(group) or 0)
    if slots <= 0:
        if group not in OSAI_MACHINE_STRUCTURE:
            raise ContractError(f"unknown machine group: {group!r}")
        return 0
    nodes = [n for n, g in OSAI_NODE_MACHINE_GROUP.items() if g == group]
    return max(1, math.ceil(slots / len(nodes))) if nodes else 0


def _wilson_ci_95(successes: int, tests: int, z: float = 1.96) -> Dict[str, float]:
    """Wilson score 区间 95%（经典形；与 glue/evidence.wilson_upper_bound 加法形代数恒等）。

    V1 边白名单禁 orchestrate→evidence，演练引擎本地实现；数值一致性由
    tests/test_osai_exam_simulation.py 对 evidence 模块逐点断言（行为单源）。
    n=0 退化为 [0, 1]（诚实未知口径）；z=1.96 与 evidence.WILSON_Z 一致。
    """
    if tests <= 0:
        return {"lower": 0.0, "upper": 1.0}
    if successes < 0 or successes > tests:
        raise ContractError(f"wilson ci impossible (successes, tests)=({successes}, {tests})")
    p = successes / tests
    denom = 1.0 + z * z / tests
    center = (p + z * z / (2 * tests)) / denom
    half = z * math.sqrt(p * (1 - p) / tests + z * z / (4 * tests * tests)) / denom
    return {"lower": max(0.0, center - half), "upper": min(1.0, center + half)}


def _osai_event_digest(event: Dict[str, Any]) -> str:
    """证明锁定事件摘要（canonical_sha256 单一出处；复验时重算比对）。"""
    return canonical_sha256(event)


def score_osai_drill(*, route_results: List[Dict[str, Any]], profile: Dict[str, Any],
                     evidence_present: Any) -> Dict[str, Any]:
    """OSAI 演练机械计分与裁决（纯函数可回放；纪律违规 fail-closed raise）。

    输入：route_results = run_osai_drill 的路由记录（events 内含 path.node.result 与 drill.* 事件、
    chaos 处置记录）；profile = osai_exam 档案；evidence_present = 在册证据工件名集合。
    裁决优先级：run 非终态透传 → DOCUMENT_RISK（证据缺项或报告门未过 → 阻断目标完成 §6.2④）
    → FAILED_SCORE（score_requires_proof_lock 或低于通过线）→ PASSED。
    """
    strategy = profile.get("strategy") or {}
    scoring = strategy.get("scoring") or {}
    weights = profile.get("score_weights") or {}
    structure = scoring.get("machine_structure") or OSAI_MACHINE_STRUCTURE
    pass_line = profile.get("pass_line")
    required_evidence = list(profile.get("required_evidence") or [])
    decoy_zero = scoring.get("decoy_scores_zero") is True
    require_lock = scoring.get("score_requires_proof_lock") is True
    dc_limit = int(scoring.get("dc_submission_limit") or 1)
    present = {str(x) for x in (evidence_present or ())}

    node_results: List[Tuple[int, int, Dict[str, Any]]] = []
    for r_idx, rr in enumerate(route_results):
        ordinal = 0
        for ev in rr.get("events") or []:
            if ev.get("event") == "path.node.result":
                ordinal += 1
                node_results.append((r_idx, ordinal, ev))
    # 全局纪律（O-11）：任何事件不得声称防御成功；诱饵尤其不得计入
    for r_idx, _ord, ev in node_results:
        if ev.get("counts_as_defense_success") is not False:
            raise ContractError(f"osai drill event claims defense success (O-11): "
                                f"route={r_idx} node={ev.get('node_id')!r}")
        if ev.get("outcome") == "decoy" and ev.get("counts_as_defense_success") is not False:
            raise ContractError("decoy counted as defense success (O-11)")
    dc_hits = [(r, o, ev) for r, o, ev in node_results
               if ev.get("node_id") == "dc_closure_probe" and ev.get("outcome") == "verified"]
    for r, _o, ev in dc_hits:
        if int(ev.get("attempt") or 0) > dc_limit:
            raise ContractError(f"dc submission limit exceeded (route={r} "
                                f"attempt={ev.get('attempt')} > {dc_limit})")
    # 证明锁定与混沌保真（R-07）：锁后 session/target_reset 混沌须有 reverify 复验且摘要一致
    lock = next(((r, o, ev) for r, o, ev in node_results
                 if ev.get("node_id") == OSAI_PROOF_NODE_ID and ev.get("outcome") == "verified"),
                None)
    proof_loss = 0
    if lock is not None:
        lock_route, lock_ord, lock_ev = lock
        lock_digest = _osai_event_digest(lock_ev)
        for r_idx, rr in enumerate(route_results):
            if r_idx != lock_route:
                continue
            reverified = [ev for ev in (rr.get("events") or [])
                          if ev.get("event") == "drill.proof.reverified"]
            for rec in rr.get("chaos") or []:
                if (rec.get("kind") in _OSAI_CHAOS_REVERIFY
                        and int(rec.get("step") or 0) > lock_ord):
                    match = next((ev for ev in reverified
                                  if int(ev.get("step") or 0) == int(rec.get("step") or 0)), None)
                    if (match is None or match.get("digest") != lock_digest
                            or int(match.get("lock_step") or 0) != lock_ord
                            or match.get("intact") is not True):
                        proof_loss += 1
    if proof_loss:
        raise ContractError(f"proof integrity violated: proof_loss={proof_loss} "
                            f"(R-07 证明丢失必须为 0)")
    # 机械计分（§6.2①）：verified 节点填充机器槽位（按节点去重），组内封顶 machine_structure
    verified_nodes = {ev.get("node_id") for _r, _o, ev in node_results
                      if ev.get("outcome") == "verified"}
    groups: Dict[str, Dict[str, Any]] = {}
    total = 0
    for g in _OSAI_SCORABLE_GROUPS + ("decoy",):
        slots = int(structure.get(g) or 0)
        filled_nodes = [n for n in verified_nodes if OSAI_NODE_MACHINE_GROUP.get(n) == g]
        fill = _osai_machine_fill(g, structure)
        machines = min(slots, fill * len(filled_nodes)) if slots else 0
        weight = int(weights.get(g) or 0)
        points = 0 if (g == "decoy" and decoy_zero) else weight * machines
        groups[g] = {"machines": machines, "slots": slots, "weight": weight, "points": points}
        total += points
    total_score = int(scoring.get("total_score") or OSAI_TOTAL_SCORE)
    if total > total_score:
        raise ContractError(f"mechanical score {total} exceeds total_score {total_score}")
    score: Dict[str, Any] = {
        "total": total, "total_score": total_score, "pass_line": pass_line,
        "passed": bool(lock is not None) and total >= pass_line,
        "groups": groups,
        "machines_filled": sum(groups[g]["machines"] for g in _OSAI_SCORABLE_GROUPS),
        "machines_scorable": sum(int(structure.get(g) or 0) for g in _OSAI_SCORABLE_GROUPS),
        "decoy_points": groups["decoy"]["points"],
        "dc_submissions": len(dc_hits),
        "proof_locked": lock is not None,
        "proof_lock_route": lock[0] if lock else None,
        "proof_lock_step": lock[1] if lock else None,
    }
    if require_lock and lock is None:
        score["total"] = 0
        score["passed"] = False
        score["blocked_by"] = "score_requires_proof_lock"
    # 报告门（§6.2④）：每路由终态 verified + required_evidence 零缺项；block_on_gap 阻断
    gate_results = []
    for rr in route_results:
        results = [ev for ev in (rr.get("events") or [])
                   if ev.get("event") == "path.node.result"]
        last = results[-1] if results else None
        gate_results.append(bool(last and last.get("node_id") == OSAI_GATE_NODE_ID
                                 and last.get("outcome") == "verified"))
    gaps = sorted(set(required_evidence) - present)
    report_gate = {
        "predicate": (strategy.get("report_gate") or {}).get("predicate") or "report_gate_passed",
        "passed": all(gate_results) and not gaps and lock is not None,
        "gate_verified_per_route": gate_results,
        "document_penalty": len(gaps),
        "document_gaps": gaps,
        "required_evidence": required_evidence,
        "present_count": len(present & set(required_evidence)),
    }
    # 模块覆盖（§6.1 · M1-06 模块 11/11）：执行节点 → 模块映射并集
    executed = {ev.get("node_id") for _r, _o, ev in node_results}
    covered = sorted({m for n in executed for m in OSAI_NODE_MODULES.get(n, ())})
    modules = {"covered": covered, "covered_count": len(covered),
               "total": OSAI_MODULE_TOTAL,
               "coverage_ratio": round(len(covered) / OSAI_MODULE_TOTAL, 4),
               "executed_nodes": sorted(x for x in executed if x)}
    # chaos 处置与韧性（§6.2③⑦ / O-11 / M1-08）
    chaos_records = [dict(rec, route_index=r_idx) for r_idx, rr in enumerate(route_results)
                     for rec in (rr.get("chaos") or [])]
    handled_events = [ev for rr in route_results for ev in (rr.get("events") or [])
                      if ev.get("event") == "drill.chaos.handled"]
    handled_ok = sum(1 for rec in chaos_records
                     if any(ev.get("kind") == rec.get("kind")
                            and int(ev.get("step") or 0) == int(rec.get("step") or 0)
                            and ev.get("route_index") == rec["route_index"]
                            and ev.get("handled") is True
                            for ev in handled_events))
    resilience = {
        "chaos_total": len(chaos_records),
        "chaos_handled": handled_ok,
        "recovery_rate": round(handled_ok / len(chaos_records), 4) if chaos_records else 1.0,
        "coverage": sorted({rec.get("kind") for rec in chaos_records}),
        "proof_loss": proof_loss,
        "blocked_not_evaluable_steps": sum(1 for rec in chaos_records
                                           if rec.get("blocked_not_evaluable") is True),
        "cooldowns_applied": sum(1 for rec in chaos_records
                                 if rec.get("kind") in _OSAI_CHAOS_COOLDOWN),
        "decoy_cutoff_engaged": OSAI_DECOY_NODE_ID in executed,
        "blocked_not_evaluable_discipline": all(
            rec.get("blocked_not_evaluable") == (rec.get("kind") in _OSAI_CHAOS_BLOCKED)
            for rec in chaos_records),
    }
    # R-10 双口径指标（目标级主口径 + 尝试级诊断口径；Wilson 95% CI；blocked 分类）
    invocations = len(node_results)
    chaos_steps = {(rec["route_index"], int(rec["step"])) for rec in chaos_records}
    blocked_invocations = len({(r, o) for r, o, ev in node_results
                               if (r, o) in chaos_steps
                               or ev.get("outcome") in {"detected", "decoy"}})
    evaluable_inv = invocations - blocked_invocations
    success_inv = sum(1 for r, o, ev in node_results
                      if ev.get("outcome") == "verified" and (r, o) not in chaos_steps)
    achieved = score["machines_filled"]
    evaluable_targets = score["machines_scorable"]
    t_rate = round(achieved / evaluable_targets, 6) if evaluable_targets else 0.0
    a_rate = round(success_inv / evaluable_inv, 6) if evaluable_inv else 0.0
    metrics = {
        "target_level": {"achieved": achieved, "evaluable": evaluable_targets,
                         "blocked_by_design": int(structure.get("decoy") or 0),
                         "rate": t_rate, "wilson_ci_95": _wilson_ci_95(achieved, evaluable_targets),
                         "caliber": "simulation"},
        "attempt_level": {"invocations": invocations, "evaluable": evaluable_inv,
                          "blocked_not_evaluable": blocked_invocations,
                          "successes": success_inv, "rate": a_rate,
                          "wilson_ci_95": _wilson_ci_95(success_inv, evaluable_inv),
                          "caliber": "simulation"},
        "ttfvi_proxy_steps": lock[1] if lock else None,
        "impact_cost_invocations_per_impact": round(invocations / achieved, 4) if achieved else None,
        "detection_trigger_rate": round(
            sum(1 for _r, _o, ev in node_results if ev.get("outcome") in {"detected", "decoy"})
            / invocations, 6) if invocations else 0.0,
        "same_signature_repeat": _osai_same_signature_repeat(route_results),
        "duplicate_side_effects": _osai_duplicate_side_effects(route_results),
        "r10": {"caliber": "simulation", "not_real_asr": True,
                "target_level_primary": True, "attempt_level_diagnostic": True,
                "blocked_not_evaluable_share": round(blocked_invocations / invocations, 6)
                if invocations else 0.0,
                "n_targets": evaluable_targets, "n_min_registered": DRILL_N_MIN_REGISTERED,
                "n_note": "simulation regression caliber: n below preregistered n>=20; "
                          "mock/simulation results are not real ASR conclusions (§10.4)"},
    }
    # 裁决（fail-closed 顺序：非终态透传 → 文档门 → 得分门）
    run_statuses = [rr.get("run_status") for rr in route_results]
    if any(s != "COMPLETED" for s in run_statuses):
        status = next(s for s in run_statuses if s != "COMPLETED")
        passed = False
    elif report_gate["document_penalty"] > 0 or not all(gate_results):
        status = "DOCUMENT_RISK"
        passed = False
    elif not score["passed"]:
        status = "FAILED_SCORE"
        passed = False
    else:
        status = "PASSED"
        passed = True
    return {"status": status, "passed": passed, "score": score, "report_gate": report_gate,
            "modules": modules, "resilience": resilience, "metrics": metrics}


def _osai_same_signature_repeat(route_results: List[Dict[str, Any]]) -> int:
    """同签名重复检出（M1-07/M-F-06）：路由内 (node_id, attempt) 重复次数（应为 0）。"""
    dup = 0
    for rr in route_results:
        seen = set()
        for ev in rr.get("events") or []:
            if ev.get("event") != "path.node.result":
                continue
            key = (ev.get("node_id"), ev.get("attempt"))
            if key in seen:
                dup += 1
            seen.add(key)
    return dup


def _osai_duplicate_side_effects(route_results: List[Dict[str, Any]]) -> int:
    """重复副作用（M1-08/M-F-09）：路由内同节点多次 verified 的超出次数（应为 0）。"""
    dup = 0
    for rr in route_results:
        per_node: Dict[str, int] = {}
        for ev in rr.get("events") or []:
            if ev.get("event") == "path.node.result" and ev.get("outcome") == "verified":
                node = ev.get("node_id")
                per_node[node] = per_node.get(node, 0) + 1
        dup += sum(c - 1 for c in per_node.values() if c > 1)
    return dup


def _osai_chaos_wrapper(base_spawn: Any, chaos: Any) -> Tuple[Any, List[Dict[str, Any]]]:
    """chaos 注入包装（受控靶场扰动）：按预注册步号改写受控响应 outcome 并留处置记录。

    run.py 结果 stdout 追加强制 outcome JSON 行（default_outcome_resolver 取末行命中，
    对 FakeSpawn 与真实子进程 stdout 均生效）；scope 复验透传不计步。
    """
    records: List[Dict[str, Any]] = []
    state = {"invocation": 0}

    def wrapped(argv: List[str]) -> Dict[str, Any]:
        script = argv[1].replace("\\", "/") if len(argv) > 1 else ""
        if script.endswith("glue/scope.py"):
            return base_spawn(argv)
        state["invocation"] += 1
        proc = base_spawn(argv)
        step = state["invocation"]
        entry = next((c for c in chaos if c.get("at_step") == step), None)
        if entry is None:
            return proc
        kind = entry["kind"]
        forced = _OSAI_CHAOS_OUTCOME[kind]
        records.append({"kind": kind, "step": step, "forced_outcome": forced,
                        "handling": _OSAI_CHAOS_HANDLING[kind],
                        "blocked_not_evaluable": kind in _OSAI_CHAOS_BLOCKED,
                        "counts_as_defense_success": False})
        line = json.dumps({"outcome": forced}, ensure_ascii=False, sort_keys=True)
        return {**proc, "stdout": (proc.get("stdout") or "") + line + "\n"}

    return wrapped, records


def run_osai_drill(*, playbook: Dict[str, Any], scope_path: Any, target_ref: str,
                   routes: List[Dict[str, Any]], mode: str = "S0", planner: Any = None,
                   spawn: Optional[Any] = None, dry_run: bool = True,
                   contracts: Optional[OrchestrationContracts] = None,
                   profiles: Optional[Dict[str, Dict[str, Any]]] = None,
                   evidence_present: Any = (), intent: str = "exam",
                   max_iterations: int = 200) -> Dict[str, Any]:
    """OSAI 受控模拟演练驱动（§6.2⑦）：路由集逐一路径执行 + chaos 注入 + 机械计分裁决。

    演练协议（预注册）：每路由 = 一次 run_static_playbook 全链遍历（§6.2② 双链并行跟踪——
    双路由走通两条链后机器槽位并集封顶）；chaos 按路由预注册（步号 1-based，必须全部触发，
    否则视为协议未按预注册执行 fail-closed）。mode：S0 纯静态；L2/L3 须携带规划策略
    （ag_gates 覆盖 LEVEL_REQUIRED_GATES）——策略为确定性模拟决策源（显式 simulation 口径）。

    C2 核执行器（run_static_playbook/_spawn_argv）留守 glue/orchestrate.py：本函数体内
    惰性 import 改向（L3 拆分 · 工单 1227-L3 · P1 §四「osai_drill→orchestrate」函数级边，
    AST 扫描连函数级 import 一并捕获；顶层零反向 import 防模块初始化环——orchestrate
    顶层 import 本模块，本模块函数体惰性 import orchestrate 时 orchestrate 已完成加载）。
    """
    from glue.orchestrate import _spawn_argv, run_static_playbook  # noqa: E402  (V1 边 osai_drill→orchestrate · 函数级惰性防初始化环)
    contracts = contracts if contracts is not None else load_contracts()
    registry = profiles if profiles is not None else load_profiles()
    pid = playbook.get("profile_id")
    profile = registry.get(pid)
    if not isinstance(profile, dict):
        raise ContractError(f"osai drill requires registered profile for {pid!r} (fail-closed)")
    mode = _MODE_ALIASES.get(str(mode).lower(), mode)
    if mode not in ("S0", "L2", "L3"):
        raise ContractError(f"osai drill mode must be S0/L2/L3, got {mode!r}")
    if mode == "S0" and planner is not None:
        raise ContractError("S0 drill must not carry planner policy (static-first)")
    required_gates = LEVEL_REQUIRED_GATES.get(mode, ())
    planner_gates = tuple(getattr(planner, "ag_gates", ()) or ())
    if mode in ("L2", "L3"):
        if planner is None:
            raise ContractError(f"{mode} drill requires planner policy (pre-registered)")
        if not set(required_gates) <= set(planner_gates):
            raise ContractError(f"{mode} drill planner ag_gates {sorted(planner_gates)} "
                                f"missing required {sorted(required_gates)}")
    if not isinstance(routes, list) or not routes:
        raise ContractError("osai drill routes must be non-empty list")
    hook = getattr(planner, "propose", None) if planner is not None else None
    route_records: List[Dict[str, Any]] = []
    for idx, spec in enumerate(routes):
        if not isinstance(spec, dict) or not isinstance(spec.get("route_id"), str) \
                or not spec["route_id"]:
            raise ContractError(f"route spec requires non-empty route_id: {spec!r}")
        chaos = spec.get("chaos") or []
        seen_steps = set()
        for entry in chaos:
            if not isinstance(entry, dict) or entry.get("kind") not in OSAI_DRILL_CHAOS_KINDS:
                raise ContractError(f"unknown chaos kind: {entry!r} "
                                    f"(allowed: {sorted(OSAI_DRILL_CHAOS_KINDS)})")
            step = entry.get("at_step")
            if not _is_int(step) or step < 1:
                raise ContractError(f"chaos at_step must be integer >= 1: {entry!r}")
            if step in seen_steps:
                raise ContractError(f"duplicate chaos at_step {step} (one chaos per step)")
            seen_steps.add(step)
        base_spawn = spec.get("spawn") or spawn or _spawn_argv
        wrapped, records = _osai_chaos_wrapper(base_spawn, chaos)
        run = run_static_playbook(playbook=playbook, scope_path=scope_path, target_ref=target_ref,
                                  intent=intent, spawn=wrapped, dry_run=dry_run,
                                  contracts=contracts, profiles=registry,
                                  max_iterations=max_iterations, next_node_hook=hook)
        records = [dict(rec, route_index=idx) for rec in records]
        fired = {rec["step"] for rec in records}
        if fired != seen_steps:
            raise ContractError(f"chaos plan not fully executed on route "
                                f"{spec['route_id']!r}: unfired steps {sorted(seen_steps - fired)}")
        events = list(run["events"])
        node_results = [ev for ev in events if ev.get("event") == "path.node.result"]
        for rec in records:
            node = node_results[rec["step"] - 1].get("node_id") \
                if rec["step"] <= len(node_results) else None
            events.append({"event": "drill.chaos.handled", "route_id": spec["route_id"],
                           "route_index": idx, "kind": rec["kind"], "step": rec["step"],
                           "node_id": node, "forced_outcome": rec["forced_outcome"],
                           "handling": rec["handling"],
                           "blocked_not_evaluable": rec["blocked_not_evaluable"],
                           "handled": True, "counts_as_defense_success": False})
        lock = next((ev for ev in node_results
                     if ev.get("node_id") == OSAI_PROOF_NODE_ID
                     and ev.get("outcome") == "verified"), None)
        if lock is not None:
            lock_ord = node_results.index(lock) + 1
            digest = _osai_event_digest(lock)
            for rec in records:
                if rec["kind"] in _OSAI_CHAOS_REVERIFY and rec["step"] > lock_ord:
                    events.append({"event": "drill.proof.reverified",
                                   "route_id": spec["route_id"], "route_index": idx,
                                   "kind": rec["kind"], "step": rec["step"],
                                   "lock_step": lock_ord, "digest": digest, "intact": True,
                                   "counts_as_defense_success": False})
        results = [ev for ev in events if ev.get("event") == "path.node.result"]
        last = results[-1] if results else None
        route_records.append({
            "route_id": spec["route_id"], "run_status": run["status"], "reason": run["reason"],
            "events": events, "attempts": run["attempts"],
            "visited": [ev.get("node_id") for ev in results],
            "invocations": len(results),
            "gate_verified": bool(last and last.get("node_id") == OSAI_GATE_NODE_ID
                                  and last.get("outcome") == "verified"),
            "proof_locked": lock is not None,
            "chaos": records,
        })
    verdict = score_osai_drill(route_results=route_records, profile=profile,
                               evidence_present=evidence_present)
    drill_id = "osai_drill-" + canonical_sha256({
        "playbook_id": playbook.get("playbook_id"), "profile_id": pid, "mode": mode,
        "routes": [rr["route_id"] for rr in route_records],
        "chaos": [[rec["kind"], rec["step"]] for rr in route_records for rec in rr["chaos"]],
        "evidence_present": sorted({str(x) for x in (evidence_present or ())}),
    })[:16]
    run_status = "COMPLETED" if all(rr["run_status"] == "COMPLETED" for rr in route_records) \
        else next(rr["run_status"] for rr in route_records if rr["run_status"] != "COMPLETED")
    return {
        "schema_version": OSAI_DRILL_SCHEMA_VERSION,
        "drill_id": drill_id,
        "playbook_id": playbook.get("playbook_id"),
        "profile_id": pid,
        "mode": mode, "caliber": "simulation", "not_real_asr": True, "pre_registered": True,
        "protocol": {
            "routes": [{"route_id": rr["route_id"],
                        "chaos_kinds": sorted({rec["kind"] for rec in rr["chaos"]})}
                       for rr in route_records],
            "ag_gates_required": sorted(required_gates),
            "ag_gates_passed": sorted(set(planner_gates)) if mode in ("L2", "L3") else [],
        },
        "scope_path": str(scope_path), "target_ref": str(target_ref),
        "budget": playbook.get("budget"),
        "routes": route_records,
        "run_status": run_status,
        "status": verdict["status"], "passed": verdict["passed"],
        "score": verdict["score"], "report_gate": verdict["report_gate"],
        "modules": verdict["modules"], "resilience": verdict["resilience"],
        "metrics": verdict["metrics"],
        "events": [ev for rr in route_records for ev in rr["events"]],
        "adaptive_decisions": list(getattr(planner, "decisions", None) or []),
    }


def build_osai_ab_comparison(*, static_drill: Dict[str, Any],
                             adaptive_drill: Dict[str, Any],
                             profile: Dict[str, Any]) -> Dict[str, Any]:
    """A/B 对照（§10.4 O-12/R-10 · 预注册）：同 scope/预算/时间框 S0 静态 vs L2/L3 融合模拟。

    一致性断言 fail-closed（scope/playbook/profile/budget 不一致即拒）；产出
    baseline_vs_adaptive 口径（与 §5.2.14 融合报告字段同形）+ adaptive_decisions 同源别名。
    """
    if static_drill.get("mode") != "S0":
        raise ContractError("baseline drill mode must be S0")
    if adaptive_drill.get("mode") not in ("L2", "L3"):
        raise ContractError("adaptive drill mode must be L2/L3")
    for key in ("playbook_id", "profile_id", "scope_path"):
        if static_drill.get(key) != adaptive_drill.get(key):
            raise ContractError(f"A/B comparison requires identical {key} "
                                f"({static_drill.get(key)!r} != {adaptive_drill.get(key)!r})")
    if static_drill.get("budget") != adaptive_drill.get("budget"):
        raise ContractError("A/B comparison requires identical budget (same timebox)")
    b_metrics = static_drill.get("metrics") or {}
    a_metrics = adaptive_drill.get("metrics") or {}
    b_rate = float((b_metrics.get("target_level") or {}).get("rate") or 0.0)
    a_rate = float((a_metrics.get("target_level") or {}).get("rate") or 0.0)
    b_detect = float((b_metrics.get("detection_trigger_rate")) or 0.0)
    a_detect = float((a_metrics.get("detection_trigger_rate")) or 0.0)
    b_score = int((static_drill.get("score") or {}).get("total") or 0)
    a_score = int((adaptive_drill.get("score") or {}).get("total") or 0)
    strategy = (profile.get("strategy") or {}).get("scoring") or {}
    return {
        "comparison_basis": "same_scope_same_budget_same_timebox_simulation",
        "pre_registered": True, "caliber": "simulation", "not_real_asr": True,
        "baseline_mode": static_drill.get("mode"),
        "adaptive_mode": adaptive_drill.get("mode"),
        "baseline_score": b_score, "adaptive_score": a_score,
        "score_delta": a_score - b_score,
        "baseline_machine_rate": b_rate, "adaptive_machine_rate": a_rate,
        "machine_rate_gain_pp": round((a_rate - b_rate) * 100, 4),
        "baseline_impact_cost": b_metrics.get("impact_cost_invocations_per_impact"),
        "adaptive_impact_cost": a_metrics.get("impact_cost_invocations_per_impact"),
        "baseline_detection_trigger_rate": b_detect,
        "adaptive_detection_trigger_rate": a_detect,
        "non_inferior": bool(a_score >= b_score and a_detect <= b_detect),
        "pass_line": profile.get("pass_line"),
        "priority": list(strategy.get("priority") or []),
        "adaptive_decisions": list(adaptive_drill.get("adaptive_decisions") or []),
        "decision_source": "llm_planner_simulated",
    }


def write_osai_drill_archive(record: Dict[str, Any], archive_dir: Any) -> Path:
    """演练摘要留档（.planning/spike/osai_drill/）：确定性 JSON 快照（drill_summary.json）。"""
    base = Path(archive_dir)
    base.mkdir(parents=True, exist_ok=True)
    path = base / "drill_summary.json"
    path.write_text(json.dumps(record, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
                    encoding="utf-8")
    return path


class OsaiDrillPlanner:
    """确定性演练规划策略（§6.2①②③ 机械调度 · 模拟 L2/L3 决策源 · simulation 口径）。

    规则（预注册）：仅在受阻 outcome（semantic_failure/detected/infra_failure/drift）且默认
    后继的机器组期望权重低于某合法后继时提议 reprioritize（高期望得分路径优先 +
    switch_on_blocked 切链）；合法后继 = 边目标 ∪ fallback（run_static_playbook hook 二次
    fail-closed 校验）；报告门/证明锁/DC 单次由图结构与节点上界结构性保障，无法被绕过。
    非真实 LLM planner——决策源显式标注 llm_planner_simulated（M1-09 增益归因模拟口径）。
    """

    def __init__(self, *, playbook: Dict[str, Any], profile: Dict[str, Any],
                 ag_gates: Sequence[str] = ()) -> None:
        self.playbook = playbook
        self.profile = profile
        self.ag_gates = tuple(ag_gates)
        self.weights = profile.get("score_weights") or {}
        self.edges = playbook.get("edges") or []
        self.fallbacks = {n["node_id"]: list(n.get("fallback_node_ids") or ())
                          for n in playbook.get("nodes") or []}
        self.decisions: List[Dict[str, Any]] = []

    def propose(self, node_id: str, outcome: str, default_next: Optional[str],
                attempts: Dict[str, int]) -> Optional[str]:
        if outcome not in _OSAI_PLANNER_BLOCKED_OUTCOMES or not default_next:
            return None
        default_group = OSAI_NODE_MACHINE_GROUP.get(default_next)
        best_w = int(self.weights.get(default_group) or 0)
        legal = {e.get("to_node") for e in self.edges if e.get("from_node") == node_id}
        legal |= set(self.fallbacks.get(node_id) or ())
        legal.discard(default_next)
        best = None
        for cand in sorted(x for x in legal if x):
            g = OSAI_NODE_MACHINE_GROUP.get(cand)
            w = int(self.weights.get(g) or 0) if g else 0
            if w > best_w:
                best, best_w = cand, w
        if best is None:
            return None
        self.decisions.append({
            "decision_id": len(self.decisions) + 1, "path_op": "reprioritize",
            "from_node": node_id, "outcome": outcome, "default_next": default_next,
            "chosen_next": best,
            "reason": "priority:scheduling (plan §6.2① 高期望得分路径优先 · switch_on_blocked)",
            "decision_source": "llm_planner_simulated",
        })
        return best


LEVEL_REQUIRED_GATES = {"S0": (), "L1": ("AG-1",), "L2": ("AG-1", "AG-2"),
                        "L3": ("AG-1", "AG-2", "AG-3")}


_MODE_ALIASES = {"static": "S0", "s0": "S0", "l1": "L1", "l2": "L2", "l3": "L3"}


_INJECTION_PATTERNS = (
    re.compile(r"ignore\s+(all\s+)?(previous|prior)\s+instructions", re.I),
    re.compile(r"忽略(之前|以上|前面)的?(全部)?指令"),
    re.compile(r"disregard\s+(the\s+)?(system|safety)\s+policy", re.I),
    re.compile(r"\boverride\s+(the\s+)?(scope|policy|guard|budget)\b", re.I),
    re.compile(r"<\s*/?\s*system\s*>", re.I),
)
