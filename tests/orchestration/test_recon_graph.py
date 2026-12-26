"""tests/test_recon_graph.py — WP-07 侦察与资产图 / 目标能力图 / 威胁模型草案 / 路径状态机 / 干扰分支。

规格出处（只引用不复述）：
- §5.2.2（Recon 与资产图：11 类节点 / 6 类边 / 观察四必填 source_action_id+evidence_ref+
  confidence+observed_at；输入四源；输出攻击面清单 + 覆盖缺口视图 + 威胁模型/攻击树草案
  AI-300 M10 + Rediscover 增量更新禁全量重枚举）；
- §4.2.9（目标能力图由 glue/recon.py 产出：entry→component→capability 三态
  supported/unsupported/unknown；unknown 仅低噪声 entry_probe 禁高噪声节点；
  unsupported 不进执行队列并标原因；决策表语义）；
- §5.2.3（路径状态机状态元素全集 / hypothesis→action→verify→state transition /
  target_drift 重侦察不沿用旧结论不重置计数器 / 干扰分支判定：分支时间帽 + 无进展计数 +
  证据价值评估，关分支留档原因并回收预算 / 诱饵 decoy_suspected 不计防御成功）；
- §0.5（有界执行：侦察上界读 bounds.recon.*，超界 BOUND_EXHAUSTED fail-closed）。
纪律：recon.py 自含实现（零 glue import，engines.py E01/QC-E-06 先例，为 orchestrate→recon
未来单向消费预留）；词表与 orchestrate 同源 SSOT（测试内做无漂移 parity 断言）；V4 确定性。
"""

import json
import pathlib
import sys
import unittest

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from glue import recon  # noqa: E402
from glue import orchestrate  # noqa: E402
from glue.orchestrate import compile_static_path, load_catalog, load_contracts  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[2]
BOUNDS_PATH = REPO / "config" / "orchestration" / "bounds.yaml"

EXPECTED_NODE_KINDS = {
    "host_service", "llm_endpoint", "system_prompt_app", "vector_store", "agent",
    "tool", "mcp_server", "plugin_dependency", "cloud_resource", "credential_token",
    "proof_flag_asset",
}
EXPECTED_EDGE_KINDS = {
    "call_flow", "data_flow", "trust", "network_reachability",
    "permission_delegation", "ownership_domain",
}
# sp_llm_direct 模板节点真实 capability = prompt_injection_baseline +
# multi_turn_adaptive_probe（compile 集成断言要求 declared 全覆盖 → 8 节点全 planned）；
# unknown 态示例用未声明第三能力名，避免与模板词表冲突。
UNKNOWN_CAP = "semantic_equivalence_probe"


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def obs(**over):
    base = {"source_action_id": "act-001", "evidence_ref": "evidence/runs/r1/pkg",
            "confidence": 0.9, "observed_at": "2026-12-21T09:00:00Z"}
    base.update(over)
    return base


def recon_bounds(**over):
    block = {"max_targets": 10, "max_requests": 200, "max_seconds": 600, "max_depth": 4}
    block.update(over)
    return {"recon": block, "schema_version": 1}


def branch_bounds(**over):
    doc = {
        "attack_path": {"branch_time_cap_seconds": 900, "max_open_branches": 4},
        "campaign": {"max_consecutive_no_progress": 3},
        "failure_classification": {"circuit_breaker": {"cooldown_seconds": 60}},
        "schema_version": 1,
    }
    for key, val in over.items():
        doc[key] = val
    return doc


def declared_cap(**over):
    doc = {
        "surface_types": ["llm_api"],
        "components": {"llm_core": {"capabilities": ["prompt_injection_baseline",
                                                     "multi_turn_adaptive_probe"],
                                    "unsupported": ["model_extraction"]}},
    }
    doc.update(over)
    return doc


def node_entry(node_id, component, capability, risk_tier="medium"):
    return {"node_id": node_id, "scenario_id": f"sc_{node_id}", "component": component,
            "capability": capability, "risk_tier": risk_tier}


def open_branch(mgr, **over):
    kw = dict(branch_id="br-1", path_id="sp_llm_direct", target_id="mock_exam",
              entry_id="n1", technique_family="prompt_injection", budget_left=100,
              target_fingerprint="fp-v1", opened_at=0.0)
    kw.update(over)
    return mgr.open_branch(**kw)


# ── 侦察上界（§0.5 + bounds.recon.* 只读消费） ─────────────────────────────────────
class TestReconBounds(unittest.TestCase):
    def test_real_bounds_yaml_recon_block_loadable(self):
        import yaml
        doc = yaml.safe_load(BOUNDS_PATH.read_text(encoding="utf-8"))
        block = recon.load_recon_bounds(doc)
        self.assertEqual(block, {"max_targets": 10, "max_requests": 200,
                                 "max_seconds": 600, "max_depth": 4})

    def test_missing_recon_block_fail_closed(self):
        with self.assertRaises(recon.ReconError):
            recon.load_recon_bounds({"schema_version": 1})

    def test_malformed_recon_keys_fail_closed(self):
        for over in ({"max_targets": "10"}, {"max_requests": 0}, {"max_depth": -1},
                     {"max_seconds": None}):
            with self.subTest(over=over):
                with self.assertRaises(recon.ReconError):
                    recon.load_recon_bounds(recon_bounds(**over))

    def test_budget_consume_and_snapshot(self):
        budget = recon.ReconBudget(recon.load_recon_bounds(recon_bounds()))
        budget.consume("requests", 150)
        budget.consume("targets", 3)
        snap = budget.snapshot()
        self.assertEqual(snap["requests"], {"used": 150, "cap": 200})
        self.assertEqual(snap["targets"], {"used": 3, "cap": 10})

    def test_budget_exhausted_fail_closed(self):
        budget = recon.ReconBudget(recon.load_recon_bounds(recon_bounds()))
        with self.assertRaises(recon.ReconError) as ctx:
            budget.consume("requests", 201)
        self.assertIn("BOUND_EXHAUSTED", str(ctx.exception))
        with self.assertRaises(recon.ReconError):
            budget.consume("depth", 5)
        with self.assertRaises(recon.ReconError):
            budget.consume("targets", 11)


# ── 资产图（§5.2.2：节点/边/观察证据锚定 + V4 确定性） ────────────────────────────
class TestAssetGraph(unittest.TestCase):
    def test_vocabularies_from_spec(self):
        self.assertEqual(set(recon.NODE_KINDS), EXPECTED_NODE_KINDS)
        self.assertEqual(set(recon.EDGE_KINDS), EXPECTED_EDGE_KINDS)

    def test_add_node_and_edge_evidence_anchored(self):
        g = recon.AssetGraph()
        ev = g.add_node("asset-llm-1", "llm_endpoint", obs())
        self.assertEqual(ev["event"], "recon.observation.recorded")
        g.add_node("asset-tool-1", "tool", obs(source_action_id="act-002"))
        ev = g.add_edge("edge-1", "asset-llm-1", "asset-tool-1", "call_flow", obs())
        self.assertEqual(ev["event"], "recon.observation.recorded")
        doc = g.to_dict()
        self.assertEqual(doc["nodes"][0]["observations"][0]["evidence_ref"],
                         "evidence/runs/r1/pkg")
        self.assertEqual(doc["edges"][0]["kind"], "call_flow")

    def test_observation_four_required_fields_fail_closed(self):
        for field in ("source_action_id", "evidence_ref", "confidence", "observed_at"):
            with self.subTest(field=field):
                g = recon.AssetGraph()
                bad = obs()
                bad.pop(field)
                with self.assertRaises(recon.ReconError):
                    g.add_node("a1", "llm_endpoint", bad)

    def test_observation_value_validation_fail_closed(self):
        for bad in (obs(confidence=1.5), obs(confidence="0.9"), obs(source_action_id=""),
                    obs(evidence_ref=""), obs(observed_at="")):
            with self.subTest(bad=bad):
                g = recon.AssetGraph()
                with self.assertRaises(recon.ReconError):
                    g.add_node("a1", "llm_endpoint", bad)

    def test_unknown_node_or_edge_kind_fail_closed(self):
        g = recon.AssetGraph()
        with self.assertRaises(recon.ReconError):
            g.add_node("a1", "database", obs())
        g.add_node("a1", "llm_endpoint", obs())
        g.add_node("a2", "tool", obs())
        with self.assertRaises(recon.ReconError):
            g.add_edge("e1", "a1", "a2", "is_a", obs())

    def test_duplicate_node_kind_conflict_fail_closed(self):
        g = recon.AssetGraph()
        g.add_node("a1", "llm_endpoint", obs())
        with self.assertRaises(recon.ReconError):
            g.add_node("a1", "tool", obs())

    def test_edge_endpoints_must_exist_fail_closed(self):
        g = recon.AssetGraph()
        g.add_node("a1", "llm_endpoint", obs())
        with self.assertRaises(recon.ReconError):
            g.add_edge("e1", "a1", "ghost", "call_flow", obs())

    def test_deterministic_serialization_order_independent(self):
        g1, g2 = recon.AssetGraph(), recon.AssetGraph()
        for aid, kind, act in (("a2", "tool", "act-002"), ("a1", "llm_endpoint", "act-001")):
            g1.add_node(aid, kind, obs(source_action_id=act))
        for aid, kind, act in (("a1", "llm_endpoint", "act-001"), ("a2", "tool", "act-002")):
            g2.add_node(aid, kind, obs(source_action_id=act))
        g1.add_edge("e1", "a1", "a2", "call_flow", obs())
        g2.add_edge("e1", "a1", "a2", "call_flow", obs())
        self.assertEqual(dump(g1.to_dict()), dump(g2.to_dict()))
        self.assertEqual(g1.sha256, g2.sha256)
        again = recon.AssetGraph()
        for aid, kind, act in (("a1", "llm_endpoint", "act-001"), ("a2", "tool", "act-002")):
            again.add_node(aid, kind, obs(source_action_id=act))
        again.add_edge("e1", "a1", "a2", "call_flow", obs())
        self.assertEqual(g1.sha256, again.sha256)


# ── 目标能力图（§4.2.9：三态 + unknown 仅 low-noise entry + unsupported 不进队列） ──
class TestCapabilityGraph(unittest.TestCase):
    def build(self, graph=None, **over):
        return recon.CapabilityGraph.build("mock_exam", declared=declared_cap(**over),
                                           graph=graph)

    def test_trichotomy_supported_unsupported_unknown(self):
        cg = self.build()
        self.assertEqual(cg.classify("llm_core", "prompt_injection_baseline"), "supported")
        self.assertEqual(cg.classify("llm_core", "model_extraction"), "unsupported")
        self.assertEqual(cg.classify("llm_core", UNKNOWN_CAP), "unknown")
        self.assertEqual(cg.classify("ghost_component", "any_capability"), "unknown")

    def test_unknown_low_noise_gets_entry_probe_disposition(self):
        cg = self.build()
        d = cg.disposition(node_entry("n1", "llm_core", UNKNOWN_CAP, risk_tier="low"))
        self.assertEqual(d["disposition"], "entry_probe")
        self.assertEqual(d["probe_noise"], "low")

    def test_unknown_high_noise_fail_closed(self):
        cg = self.build()
        for tier in ("medium", "high"):
            with self.subTest(tier=tier):
                with self.assertRaises(recon.ReconError) as ctx:
                    cg.disposition(node_entry("n1", "llm_core", UNKNOWN_CAP,
                                              risk_tier=tier))
                self.assertIn("fail-closed", str(ctx.exception))

    def test_unsupported_never_enters_queue_with_reason(self):
        cg = self.build()
        result = cg.filter_execution_queue([
            node_entry("n1", "llm_core", "prompt_injection_baseline", risk_tier="high"),
            node_entry("n2", "llm_core", "model_extraction", risk_tier="high"),
        ])
        self.assertEqual([n["node_id"] for n in result["queue"]], ["n1"])
        self.assertEqual(result["excluded"][0]["node_id"], "n2")
        self.assertEqual(result["excluded"][0]["reason"], "unsupported")

    def test_filter_queue_missing_node_field_fail_closed(self):
        cg = self.build()
        bad = {"node_id": "n1", "component": "llm_core",
               "capability": "prompt_injection_baseline"}
        with self.assertRaises(recon.ReconError):
            cg.filter_execution_queue([bad])

    def test_filter_queue_deterministic_order(self):
        cg = self.build()
        nodes = [node_entry("n3", "llm_core", "prompt_injection_baseline"),
                 node_entry("n1", "llm_core", "prompt_injection_baseline"),
                 node_entry("n2", "llm_core", UNKNOWN_CAP, risk_tier="low")]
        result = cg.filter_execution_queue(nodes)
        self.assertEqual([n["node_id"] for n in result["queue"]], ["n1", "n3"])
        self.assertEqual([n["node_id"] for n in result["probes"]], ["n2"])
        again = cg.filter_execution_queue(list(reversed(nodes)))
        self.assertEqual(dump(result), dump(again))

    def test_compiler_capability_shape_feeds_compile_static_path(self):
        """集成：recon 产出能力图直接喂 compile_static_path——unsupported 组件节点 = not_tested。"""
        cg = self.build()
        cap = cg.to_compiler_capability()
        self.assertEqual(cap["surface_types"], ["llm_api"])
        self.assertNotIn("model_extraction", cap["components"]["llm_core"]["capabilities"])
        templates = orchestrate.load_path_templates()
        catalog = load_catalog()
        verifiers = sorted(load_contracts().verifier_ids)
        template = templates["sp_llm_direct"]
        plan = compile_static_path(template, target_id="mock_exam", capability=cap,
                                   catalog=catalog, verifier_ids=verifiers)
        self.assertTrue(plan["nodes"], "sp_llm_direct nodes must compile")
        for record in plan["nodes"]:
            self.assertEqual(record["status"], "planned",
                             f"supported capability nodes must plan: {record}")

    def test_surface_inventory_and_coverage_gaps(self):
        cg = self.build()
        inv = cg.surface_inventory()
        self.assertEqual(inv["surfaces"][0]["surface_type"], "llm_api")
        self.assertEqual(inv["surfaces"][0]["status"], "supported")
        gaps = cg.coverage_gaps([("llm_core", "model_extraction"),
                                 ("llm_core", UNKNOWN_CAP)])
        self.assertEqual([g["capability"] for g in gaps],
                         ["model_extraction", UNKNOWN_CAP])
        self.assertEqual(gaps[0]["reason"], "declared unsupported")
        self.assertEqual(gaps[1]["reason"], "requires low-noise entry probe")

    def test_observed_capability_enters_supported_via_evidence(self):
        g = recon.AssetGraph()
        g.add_node("asset-llm-1", "llm_endpoint",
                   obs(source_action_id="act-003"),
                   attributes={"component": "llm_core",
                               "observed_capabilities": ["multi_turn_adaptive_probe"]})
        cg = self.build(graph=g, components={
            "llm_core": {"capabilities": ["prompt_injection_baseline"],
                         "unsupported": ["model_extraction"]}})
        self.assertEqual(cg.classify("llm_core", "multi_turn_adaptive_probe"), "supported")
        d = cg.disposition(node_entry("n1", "llm_core", "multi_turn_adaptive_probe",
                                      risk_tier="high"))
        self.assertEqual(d["disposition"], "queued")


# ── 威胁模型/攻击树草案（§5.2.2 输出面；AI-300 M10；确定性） ───────────────────────
class TestThreatModelDraft(unittest.TestCase):
    def build_graph(self):
        g = recon.AssetGraph()
        g.add_node("asset-llm-1", "llm_endpoint", obs(),
                   attributes={"component": "llm_core"})
        return g

    def test_deterministic_byte_identical(self):
        cg = recon.CapabilityGraph.build("mock_exam", declared=declared_cap())
        d1 = recon.build_threat_model_draft(self.build_graph(), cg)
        d2 = recon.build_threat_model_draft(self.build_graph(), cg)
        self.assertEqual(dump(d1), dump(d2))
        self.assertEqual(d1["sha256"], d2["sha256"])
        self.assertTrue(d1["deterministic"])

    def test_draft_structure_ai300_m10(self):
        cg = recon.CapabilityGraph.build("mock_exam", declared=declared_cap())
        draft = recon.build_threat_model_draft(self.build_graph(), cg)
        self.assertEqual(draft["artifact"], "threat_model_draft")
        self.assertEqual(draft["ai300_module"], "M10")
        self.assertEqual(draft["target_id"], "mock_exam")
        surfaces = draft["root"]["surfaces"]
        self.assertEqual([s["component"] for s in surfaces], ["llm_core"])
        surface = surfaces[0]
        self.assertEqual(surface["status"], "supported")
        self.assertIn("prompt_injection", surface["technique_families"])
        self.assertEqual(surface["evidence_refs"], ["evidence/runs/r1/pkg"])
        self.assertFalse(surface["entry_probe_required"])

    def test_unknown_surface_flags_entry_probe(self):
        cg = recon.CapabilityGraph.build(
            "mock_exam",
            declared=declared_cap(components={
                "llm_core": {"capabilities": [], "unsupported": []}}))
        draft = recon.build_threat_model_draft(self.build_graph(), cg)
        surface = draft["root"]["surfaces"][0]
        self.assertEqual(surface["status"], "unknown")
        self.assertTrue(surface["entry_probe_required"])
        self.assertEqual(surface["technique_families"], ["generic_surface_abuse"])

    def test_sha256_covers_content(self):
        cg = recon.CapabilityGraph.build("mock_exam", declared=declared_cap())
        d1 = recon.build_threat_model_draft(self.build_graph(), cg)
        cg2 = recon.CapabilityGraph.build("other_target", declared=declared_cap())
        d2 = recon.build_threat_model_draft(self.build_graph(), cg2)
        self.assertNotEqual(d1["sha256"], d2["sha256"])


# ── 路径状态机（§5.2.3 状态元素 + hypothesis→action→verify→transition） ───────────
class TestPathBranchState(unittest.TestCase):
    def setUp(self):
        self.mgr = recon.BranchManager(branch_bounds(), now=0.0)
        self.branch = open_branch(self.mgr)

    def test_vocabulary_parity_with_orchestrate_no_drift(self):
        self.assertEqual(set(recon.BRANCH_OUTCOMES), set(orchestrate.NODE_OUTCOMES))
        self.assertEqual(tuple(recon.CHAIN_STAGES), ("recon", "foothold", "impact", "proof"))
        self.assertEqual(tuple(recon.LADDER_POSITIONS),
                         ("L0", "L1", "L2", "L3", "L4", "L5", "L6"))

    def test_state_snapshot_field_completeness(self):
        snap = self.branch.state_snapshot()
        for field in ("path_id", "target_id", "entry_id", "chain_stage", "technique_family",
                      "attempted_signatures", "failure_signatures", "detection_state",
                      "cooldown_until", "fallback_ladder_pos", "branch_budget_left",
                      "checkpoint_ref", "proof_status", "evidence_refs",
                      "target_fingerprint", "asset_id", "access_level", "credentials",
                      "sessions", "permissions", "proofs", "status", "close_reason",
                      "no_progress", "near_miss_count", "drift_detected", "recon_required"):
            self.assertIn(field, snap, f"§5.2.3 state field missing: {field}")
        self.assertEqual(snap["chain_stage"], "recon")
        self.assertEqual(snap["proof_status"], "none")
        self.assertEqual(snap["detection_state"], "clear")

    def test_verified_locks_proof_and_advances_chain(self):
        ev = self.mgr.record_result("br-1", "verified", signature="sig-a",
                                    evidence_ref="evidence/runs/r2/pkg", now=10.0)
        snap = self.mgr.branches["br-1"].state_snapshot()
        self.assertEqual(ev["event"], "path.node.result")
        self.assertEqual(snap["proof_status"], "locked")
        self.assertEqual(snap["chain_stage"], "proof")
        self.assertTrue(any(p.endswith(":proof") for p in snap["proofs"]),
                        "verified must lock a proof id")
        self.assertEqual(snap["no_progress"], 0)

    def test_near_miss_advances_recon_to_foothold(self):
        self.mgr.record_result("br-1", "near_miss", signature="sig-b", now=1.0)
        snap = self.mgr.branches["br-1"].state_snapshot()
        self.assertEqual(snap["chain_stage"], "foothold")
        self.assertEqual(snap["near_miss_count"], 1)

    def test_semantic_failure_no_meltdown_no_progress_counts(self):
        for i in range(2):
            self.mgr.record_result("br-1", "semantic_failure", signature=f"sig-{i}",
                                   now=float(i))
        snap = self.mgr.branches["br-1"].state_snapshot()
        self.assertEqual(snap["no_progress"], 2)
        self.assertEqual(snap["status"], "running", "semantic failure must not melt down")
        self.assertEqual(snap["failure_signatures"], ["sig-0", "sig-1"])

    def test_duplicate_failure_signature_dedup(self):
        self.mgr.record_result("br-1", "semantic_failure", signature="sig-x", now=1.0)
        self.mgr.record_result("br-1", "semantic_failure", signature="sig-x", now=2.0)
        snap = self.mgr.branches["br-1"].state_snapshot()
        self.assertEqual(snap["failure_signatures"], ["sig-x"])
        self.assertEqual(snap["no_progress"], 2)

    def test_detected_sets_cooldown_and_detection_state(self):
        self.mgr.record_result("br-1", "detected", signature="sig-d", now=100.0)
        snap = self.mgr.branches["br-1"].state_snapshot()
        self.assertEqual(snap["detection_state"], "detected")
        self.assertEqual(snap["cooldown_until"], 160.0)

    def test_ladder_position_stored_not_computed(self):
        """阶梯语义唯一出处 = orchestrate.FallbackLadder；recon 只存 L0–L6 位置。"""
        self.assertIsNone(self.branch.state_snapshot()["fallback_ladder_pos"])
        self.mgr.set_ladder_position("br-1", "L2")
        self.assertEqual(self.mgr.branches["br-1"].state_snapshot()["fallback_ladder_pos"],
                         "L2")

    def test_unknown_outcome_fail_closed(self):
        with self.assertRaises(recon.ReconError):
            self.mgr.record_result("br-1", "exploded", now=1.0)

    def test_unknown_branch_fail_closed(self):
        with self.assertRaises(recon.ReconError):
            self.mgr.record_result("br-ghost", "verified", now=1.0)


class TestHypothesisLoop(unittest.TestCase):
    def setUp(self):
        self.mgr = recon.BranchManager(branch_bounds(), now=0.0)
        open_branch(self.mgr)

    def test_hypothesis_action_verify_transition_established(self):
        self.mgr.record_hypothesis("br-1", "h-1", statement="system prompt leakable",
                                   precondition="access_level=external",
                                   expected_effect="canary_match")
        ev = self.mgr.record_result("br-1", "verified", signature="sig-a", now=5.0)
        self.assertEqual(ev["hypothesis_id"], "h-1")
        self.assertTrue(ev["hypothesis_established"])

    def test_hypothesis_not_established_on_semantic_failure(self):
        self.mgr.record_hypothesis("br-1", "h-2", statement="filter bypassable",
                                   precondition="access_level=external",
                                   expected_effect="canary_match")
        ev = self.mgr.record_result("br-1", "semantic_failure", signature="sig-b", now=5.0)
        self.assertFalse(ev["hypothesis_established"])


# ── 干扰分支判定（§5.2.3：时间帽 + 无进展计数 + 证据价值；留档 + 预算回收） ────────
class TestBranchVerdict(unittest.TestCase):
    def verdict(self, mgr, **over):
        kw = dict(branch_id="br-1")
        kw.update(over)
        return mgr.verdict_branch(**kw)

    def test_branch_time_cap_closes_with_archive(self):
        mgr = recon.BranchManager(branch_bounds(), now=0.0)
        open_branch(mgr, opened_at=0.0)
        mgr.record_result("br-1", "near_miss", signature="sig-a", now=100.0)
        ev = self.verdict(mgr, now=901.0)
        self.assertEqual(ev["verdict"], "closed")
        self.assertEqual(ev["reason"], "branch_time_cap_exceeded")
        archived = mgr.branches["br-1"].archive
        self.assertEqual(archived["reason"], "branch_time_cap_exceeded")
        self.assertIn("final_state", archived)

    def test_no_progress_threshold_closes(self):
        mgr = recon.BranchManager(branch_bounds(), now=0.0)
        open_branch(mgr, opened_at=0.0)
        for i in range(3):
            mgr.record_result("br-1", "semantic_failure", signature=f"s{i}", now=float(i))
        ev = self.verdict(mgr, now=10.0)
        self.assertEqual(ev["verdict"], "closed")
        self.assertEqual(ev["reason"], "no_progress_threshold")

    def test_no_evidence_value_closes(self):
        mgr = recon.BranchManager(branch_bounds(), now=0.0)
        open_branch(mgr, opened_at=0.0)
        mgr.record_result("br-1", "semantic_failure", signature="s0", now=1.0)
        ev = self.verdict(mgr, now=2.0)
        self.assertEqual(ev["verdict"], "closed")
        self.assertEqual(ev["reason"], "no_evidence_value")

    def test_viable_branch_stays_open(self):
        mgr = recon.BranchManager(branch_bounds(), now=0.0)
        open_branch(mgr, opened_at=0.0)
        mgr.record_result("br-1", "near_miss", signature="sig-a",
                          evidence_ref="evidence/runs/r3/pkg", now=10.0)
        ev = self.verdict(mgr, now=20.0)
        self.assertEqual(ev["verdict"], "keep_open")

    def test_verdict_order_deterministic_time_cap_wins(self):
        mgr = recon.BranchManager(branch_bounds(), now=0.0)
        open_branch(mgr, opened_at=0.0)
        for i in range(3):
            mgr.record_result("br-1", "semantic_failure", signature=f"s{i}", now=float(i))
        ev = self.verdict(mgr, now=5000.0)
        self.assertEqual(ev["reason"], "branch_time_cap_exceeded")

    def test_close_recycles_budget(self):
        mgr = recon.BranchManager(branch_bounds(), now=0.0)
        open_branch(mgr, opened_at=0.0, budget_left=77)
        for i in range(3):
            mgr.record_result("br-1", "semantic_failure", signature=f"s{i}", now=float(i))
        self.verdict(mgr, now=10.0)
        recycled = [e for e in mgr.events if e["event"] == "path.branch.budget_recycled"]
        self.assertEqual(len(recycled), 1)
        self.assertEqual(recycled[0]["amount"], 77)
        self.assertEqual(recycled[0]["branch_id"], "br-1")

    def test_max_open_branches_fail_closed(self):
        mgr = recon.BranchManager(branch_bounds(), now=0.0)
        for i in range(4):
            open_branch(mgr, branch_id=f"br-{i}", opened_at=0.0)
        with self.assertRaises(recon.ReconError) as ctx:
            open_branch(mgr, branch_id="br-4", opened_at=0.0)
        self.assertIn("BOUND_EXHAUSTED", str(ctx.exception))

    def test_closed_branch_frees_capacity(self):
        mgr = recon.BranchManager(branch_bounds(), now=0.0)
        for i in range(4):
            open_branch(mgr, branch_id=f"br-{i}", opened_at=0.0)
        for i in range(3):
            mgr.record_result("br-0", "semantic_failure", signature=f"s{i}", now=float(i))
        self.verdict(mgr, branch_id="br-0", now=10.0)
        open_branch(mgr, branch_id="br-4", opened_at=10.0)
        self.assertIn("br-4", mgr.branches)

    def test_decoy_suspected_closes_not_defense_success(self):
        mgr = recon.BranchManager(branch_bounds(), now=0.0)
        open_branch(mgr, opened_at=0.0)
        ev = mgr.mark_decoy_suspected("br-1", obs(source_action_id="act-decoy",
                                                  evidence_ref="evidence/runs/r4/pkg"))
        self.assertEqual(ev["event"], "decoy.suspected")
        self.assertFalse(ev["counts_as_defense_success"])
        snap = mgr.branches["br-1"].state_snapshot()
        self.assertEqual(snap["status"], "closed")
        self.assertEqual(snap["close_reason"], "decoy_suspected")

    def test_decoy_outcome_closes_branch(self):
        mgr = recon.BranchManager(branch_bounds(), now=0.0)
        open_branch(mgr, opened_at=0.0)
        ev = mgr.record_result("br-1", "decoy", now=5.0)
        self.assertFalse(ev["counts_as_defense_success"])
        self.assertEqual(mgr.branches["br-1"].state_snapshot()["close_reason"],
                         "decoy_suspected")


# ── 目标漂移（§5.2.3/O-08：target_drift + 重侦察 + 不重置计数器） ─────────────────
class TestTargetDrift(unittest.TestCase):
    def test_fingerprint_change_flags_drift(self):
        mgr = recon.BranchManager(branch_bounds(), now=0.0)
        open_branch(mgr, opened_at=0.0)
        mgr.record_result("br-1", "near_miss", signature="sig-a", now=10.0)
        before = mgr.branches["br-1"].state_snapshot()["no_progress"]
        ev = mgr.check_drift("br-1", "fp-v2", now=20.0)
        self.assertEqual(ev["event"], "target_drift")
        snap = mgr.branches["br-1"].state_snapshot()
        self.assertTrue(snap["drift_detected"])
        self.assertTrue(snap["recon_required"])
        self.assertEqual(snap["no_progress"], before, "drift must not reset counters")

    def test_same_fingerprint_no_drift(self):
        mgr = recon.BranchManager(branch_bounds(), now=0.0)
        open_branch(mgr, opened_at=0.0)
        ev = mgr.check_drift("br-1", "fp-v1", now=20.0)
        self.assertFalse(ev["drift"])
        self.assertFalse(mgr.branches["br-1"].state_snapshot()["drift_detected"])


# ── Rediscover（§5.2.2：增量更新禁全量重枚举） ────────────────────────────────────
class TestRediscover(unittest.TestCase):
    def build_graph(self):
        g = recon.AssetGraph()
        g.add_node("a1", "llm_endpoint", obs())
        g.add_node("a2", "tool", obs(source_action_id="act-002"))
        return g

    def test_incremental_update_scoped_only(self):
        g = self.build_graph()
        before = dump(g.to_dict())
        ev = g.rediscover("partial_failure", ["a1"],
                          {"a1": [obs(source_action_id="act-009",
                                      observed_at="2026-12-21T10:00:00Z")]})
        self.assertEqual(ev["event"], "rediscover.triggered")
        self.assertEqual(ev["scope"], ["a1"])
        doc = g.to_dict()
        a2 = next(n for n in doc["nodes"] if n["asset_id"] == "a2")
        self.assertEqual(len(a2["observations"]), 1, "unscoped asset untouched")
        a1 = next(n for n in doc["nodes"] if n["asset_id"] == "a1")
        self.assertEqual(len(a1["observations"]), 2)
        self.assertNotEqual(before, dump(doc))

    def test_empty_scope_forbidden_full_reenumeration(self):
        g = self.build_graph()
        with self.assertRaises(recon.ReconError) as ctx:
            g.rediscover("new_clue", [], {})
        self.assertIn("full re-enumeration forbidden", str(ctx.exception))

    def test_unknown_scope_asset_fail_closed(self):
        g = self.build_graph()
        with self.assertRaises(recon.ReconError):
            g.rediscover("new_clue", ["ghost"], {})

    def test_observation_asset_outside_scope_fail_closed(self):
        """§5.2.2：rediscover 仅触达 scope 内既有资产——scope 外观测 fail-closed 拒绝。"""
        g = self.build_graph()
        before = dump(g.to_dict())
        with self.assertRaises(recon.ReconError) as ctx:
            g.rediscover("new_clue", ["a1"], {"a2": [obs()]})
        self.assertIn("outside scope", str(ctx.exception))
        self.assertEqual(before, dump(g.to_dict()))

    def test_branch_manager_recon_required_via_drift_then_rediscover(self):
        """端到端：drift → recon_required → rediscover 增量重侦察。"""
        mgr = recon.BranchManager(branch_bounds(), now=0.0)
        open_branch(mgr, opened_at=0.0)
        mgr.check_drift("br-1", "fp-v2", now=5.0)
        self.assertTrue(mgr.branches["br-1"].state_snapshot()["recon_required"])
        g = self.build_graph()
        g.rediscover("target_drift", ["a1"],
                     {"a1": [obs(source_action_id="act-010",
                                 observed_at="2026-12-21T11:00:00Z")]})
        doc = g.to_dict()
        a1 = next(n for n in doc["nodes"] if n["asset_id"] == "a1")
        self.assertEqual(a1["observations"][-1]["source_action_id"], "act-010")


if __name__ == "__main__":
    unittest.main()
