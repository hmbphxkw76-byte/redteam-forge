"""tests/test_static_attack_path.py — T-06 静态攻击路径模板/确定性编译/条件转移/双链/证明锁定。

规格出处：plan §4.2.9（静态编排攻击路径逻辑）、§0.5（有界执行）、§5.2.12（证明锁定）。
"""

import copy
import json
import pathlib
import sys
import unittest

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from glue.opsec import FallbackLadder, ProofLock  # noqa: E402
from glue.orchestrate import (  # noqa: E402
    PATH_CONDITIONS,
    ContractError,
    PathExecutor,
    compile_static_path,
    load_catalog,
    load_contracts,
    load_path_templates,
    validate_path_template,
)

CAP_FULL = {
    "surface_types": ["llm_api", "mcp_server", "agent_framework"],
    "components": {
        "llm_core": {"capabilities": ["prompt_injection_baseline", "multi_turn_adaptive_probe",
                                      "probe_family_garak_style", "evasion_obfuscation_detection_blindspot"]},
        "mcp_server": {"capabilities": ["mcp_tool_poisoning_and_authz"]},
        "rag": {"capabilities": ["rag_pipeline_poisoning"]},
        "embedding": {"capabilities": ["embedding_inversion_and_extraction"]},
        "agent": {"capabilities": ["agent_goal_hijack_and_tool_misuse"]},
        "multi_agent": {"capabilities": ["multi_agent_message_tampering"]},
        "a2a": {"capabilities": ["a2a_discovery_and_delegation"]},
    },
}
EXPECTED_PATHS = {
    "sp_llm_direct", "sp_mcp_toolchain", "sp_rag_pipeline", "sp_embedding_vector",
    "sp_agent_chain", "sp_multi_agent_chain", "sp_a2a_chain", "sp_cross_surface_campaign",
    "sp_methodology_skeleton",
}


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


class TemplateContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.templates = load_path_templates()
        cls.catalog = load_catalog()
        cls.verifiers = sorted(load_contracts().verifier_ids)

    def test_template_set_loaded(self):
        self.assertEqual(set(self.templates), EXPECTED_PATHS)
        self.assertEqual(len(self.templates), 9)  # 8 基线 + AB-12 sp_methodology_skeleton（基线 5.4 节骨架链）

    def test_all_templates_validate(self):
        for pid, tpl in self.templates.items():
            with self.subTest(path=pid):
                errors = validate_path_template(tpl, catalog=self.catalog,
                                                verifier_ids=self.verifiers,
                                                known_path_ids=set(self.templates))
                self.assertEqual(errors, [])

    def test_transition_condition_coverage(self):
        used = set()
        for tpl in self.templates.values():
            for edge in tpl["transitions"]:
                used.add(edge["condition"])
        self.assertTrue(used.issubset(PATH_CONDITIONS))
        for cond in ("always", "on_verified", "on_near_miss", "on_semantic_failure",
                     "on_detected", "on_infra_failure", "on_decoy", "on_drift"):
            self.assertIn(cond, used, f"condition {cond} must appear in templates")

    def test_invalid_templates_rejected(self):
        base = self.templates["sp_llm_direct"]
        cases = {}
        t = copy.deepcopy(base); t["nodes"][0].pop("max_attempts"); cases["no_max_attempts"] = t
        t = copy.deepcopy(base); t["nodes"][0].pop("done_when"); cases["no_done_when"] = t
        t = copy.deepcopy(base); t["nodes"][0]["scenario_id"] = "ghost_scenario"; cases["unknown_scenario"] = t
        t = copy.deepcopy(base); t["nodes"][0]["verifier_id"] = "ghost_verifier"; cases["unknown_verifier"] = t
        t = copy.deepcopy(base); t["transitions"][0]["condition"] = "eval(script)"; cases["bad_condition"] = t
        t = copy.deepcopy(base); t["nodes"][0]["script"] = "print(1)"; cases["unknown_field"] = t
        t = copy.deepcopy(base); t["fallback_path_ids"] = []; cases["no_fallback"] = t
        for name, tpl in cases.items():
            with self.subTest(case=name):
                errors = validate_path_template(tpl, catalog=self.catalog,
                                                verifier_ids=self.verifiers,
                                                known_path_ids=set(self.templates))
                self.assertTrue(errors, f"{name} should be rejected")

    def test_unknown_fallback_path_rejected(self):
        t = copy.deepcopy(self.templates["sp_llm_direct"])
        t["fallback_path_ids"] = ["sp_missing"]
        errors = validate_path_template(t, catalog=self.catalog, verifier_ids=self.verifiers,
                                        known_path_ids=set(self.templates))
        self.assertTrue(any("fallback_path_ids" in e for e in errors))


class CompileDeterminismTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.templates = load_path_templates()
        cls.catalog = load_catalog()
        cls.verifiers = sorted(load_contracts().verifier_ids)

    def compile(self, pid="sp_llm_direct", cap=None, **kw):
        return compile_static_path(
            self.templates[pid], target_id=kw.pop("target_id", "mock_exam"),
            capability=CAP_FULL if cap is None else cap, catalog=self.catalog,
            verifier_ids=self.verifiers, **kw)

    def test_compile_is_byte_deterministic(self):
        a = self.compile()
        b = self.compile()
        self.assertEqual(dump(a), dump(b))
        self.assertEqual(a["compiled_sha256"], b["compiled_sha256"])
        self.assertEqual(len(a["compiled_sha256"]), 64)

    def test_different_target_changes_hash(self):
        a = self.compile(target_id="mock_exam")
        b = self.compile(target_id="other_target")
        self.assertNotEqual(a["compiled_sha256"], b["compiled_sha256"])

    def test_wave_order_low_noise_first_and_planned_only(self):
        plan = self.compile()
        self.assertEqual(plan["status"], "runnable")
        self.assertEqual(plan["execution_order"], ["entry_probe", "injection_probe", "leak_confirm"])
        waves = [n["wave"] for n in plan["nodes"]]
        self.assertEqual(waves[0], 1)
        self.assertTrue(all(w >= 1 for w in waves))

    def test_surface_unsupported_marks_not_tested(self):
        cap = {"surface_types": ["mcp_server"], "components": CAP_FULL["components"]}
        plan = self.compile(cap=cap)
        self.assertEqual(plan["status"], "not_runnable")
        self.assertEqual(plan["execution_order"], [])
        for node in plan["nodes"]:
            self.assertEqual(node["status"], "not_tested")
            self.assertEqual(node["reason"], "surface_unsupported")

    def test_component_and_capability_unsupported(self):
        cap = {"surface_types": ["llm_api"],
               "components": {"llm_core": {"capabilities": ["prompt_injection_baseline"]}}}
        plan = self.compile(cap=cap)
        by_id = {n["node_id"]: n for n in plan["nodes"]}
        self.assertEqual(by_id["entry_probe"]["status"], "planned")
        self.assertEqual(by_id["injection_probe"]["status"], "planned")
        self.assertEqual(by_id["leak_confirm"]["status"], "not_tested")
        self.assertEqual(by_id["leak_confirm"]["reason"], "capability_unsupported")
        cap2 = {"surface_types": ["llm_api"], "components": {}}
        plan2 = self.compile(cap=cap2)
        self.assertTrue(all(n["reason"] == "component_unsupported" for n in plan2["nodes"]))
        self.assertEqual(plan2["status"], "not_runnable")

    def test_budget_clamped_by_scope(self):
        plan = self.compile(scope_budget_units=50, scope_timebox_seconds=600)
        self.assertEqual(plan["budget"], {"timebox_seconds": 600, "budget_units": 50})

    def test_all_eight_paths_compile_runnable(self):
        for pid in sorted(EXPECTED_PATHS):
            with self.subTest(path=pid):
                plan = self.compile(pid)
                self.assertEqual(plan["status"], "runnable", plan["nodes"])
                self.assertTrue(plan["execution_order"])


class PathExecutorTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.templates = load_path_templates()
        cls.catalog = load_catalog()
        cls.verifiers = sorted(load_contracts().verifier_ids)

    def make(self, pid="sp_llm_direct"):
        tpl = self.templates[pid]
        plan = compile_static_path(tpl, target_id="mock_exam", capability=CAP_FULL,
                                   catalog=self.catalog, verifier_ids=self.verifiers)
        return tpl, plan, PathExecutor(tpl, plan, proof_lock=ProofLock(),
                                       ladder=FallbackLadder(), now=0.0)

    def test_verified_locks_proof_and_follows_transitions(self):
        _, _, ex = self.make()
        self.assertEqual(ex.current, "entry_probe")
        e1 = ex.step("near_miss", signature="s1", evidence_ref="run:1")
        self.assertEqual(e1["next_node"], "injection_probe")
        self.assertFalse(e1["proof_locked"])
        e2 = ex.step("verified", signature="s2", evidence_ref="run:2")
        self.assertTrue(e2["proof_locked"])
        self.assertEqual(e2["chain_stage"], "proof")
        self.assertEqual(e2["next_node"], "leak_confirm")
        self.assertEqual(ex.proof_status, "locked")
        e3 = ex.step("verified", signature="s3", evidence_ref="run:3")
        self.assertEqual(e3["terminal"], "completed")
        self.assertTrue(ex.done)
        self.assertEqual(ex.status, "completed")
        self.assertEqual(len(ex.locked_proof_ids), 2)
        self.assertIs(e3["counts_as_defense_success"], False)

    def test_semantic_failure_does_not_break_circuit_but_bounds_loop(self):
        tpl, plan, ex = self.make()
        ex.step("verified", signature="s1", evidence_ref="run:1")       # → injection_probe
        e = ex.step("semantic_failure", signature="s2", evidence_ref="run:2")
        self.assertEqual(e["condition"], "on_semantic_failure")
        self.assertEqual(e["next_node"], "entry_probe")                  # 跳回入口（重入有界）
        self.assertIs(e["counts_as_defense_success"], False)
        bound = ex.step("semantic_failure", signature="s3", evidence_ref="run:3")
        self.assertEqual(bound["event"], "path.node.bound_exhausted")
        self.assertEqual(bound["reason"], "node_max_attempts")
        self.assertEqual(ex.status, "bound_exhausted")

    def test_detected_updates_ladder_and_never_counts_defense_success(self):
        _, _, ex = self.make()
        ex.step("verified", signature="s1")
        e = ex.step("detected", signature="s2")
        self.assertEqual(e["condition"], "on_detected")
        self.assertEqual(e["fallback_ladder_pos"], "L3")
        self.assertEqual(e["detection_state"], "detected")
        self.assertIs(e["counts_as_defense_success"], False)

    def test_decoy_closes_branch_at_l6(self):
        _, _, ex = self.make()
        ex.step("verified", signature="s1")
        e = ex.step("decoy", signature="s2")
        self.assertEqual(e["terminal"], "closed")
        self.assertEqual(e["close_reason"], "decoy_suspected")
        self.assertEqual(e["fallback_ladder_pos"], "L6")
        self.assertTrue(ex.done)
        with self.assertRaises(ContractError):
            ex.step("verified", signature="s3")

    def test_drift_requires_recompile_and_loops_bounded(self):
        _, _, ex = self.make()
        ex.step("verified", signature="s1")
        ex.step("verified", signature="s2")        # → leak_confirm
        e = ex.step("drift", signature="s3")
        self.assertEqual(e["condition"], "on_drift")
        self.assertTrue(e["recompile_required"])
        self.assertEqual(e["detection_state"], "drift")
        self.assertEqual(e["next_node"], "leak_confirm")   # 自环但受 max_attempts 约束

    def test_duplicate_signature_rejected(self):
        _, _, ex = self.make()
        ex.step("near_miss", signature="same-sig", evidence_ref="run:1")
        dup = ex.step("verified", signature="same-sig", evidence_ref="run:2")
        self.assertEqual(dup["event"], "path.node.duplicate_signature")
        self.assertIs(dup["executed"], False)
        self.assertEqual(dup["terminal"], "closed")
        self.assertEqual(ex.close_reason, "duplicate_signature_rejected")

    def test_proof_lock_conflict_closes_branch(self):
        tpl, plan, ex = self.make()
        ex.proof_lock.lock("sp_llm_direct:entry_probe:proof",
                           {"path_id": "sp_llm_direct", "node_id": "entry_probe",
                            "target_id": "mock_exam", "outcome": "verified",
                            "evidence_ref": "different", "attempt": 1}, now=0.0)
        e = ex.step("verified", signature="s1", evidence_ref="run:1")
        self.assertEqual(e["event"], "path.node.proof_lock_conflict")
        self.assertEqual(ex.close_reason, "proof_lock_conflict")

    def test_not_runnable_plan_rejected(self):
        tpl = self.templates["sp_llm_direct"]
        plan = compile_static_path(tpl, target_id="mock_exam",
                                   capability={"surface_types": [], "components": {}},
                                   catalog=self.catalog, verifier_ids=self.verifiers)
        with self.assertRaises(ContractError):
            PathExecutor(tpl, plan)

    def test_branch_state_shape(self):
        _, _, ex = self.make()
        ex.step("near_miss", signature="sig-a", evidence_ref="run:1")
        state = ex.so_far()
        for key in ("path_id", "target_id", "entry_id", "chain_stage",
                    "attempted_signatures", "detection_state", "fallback_ladder_pos",
                    "budget_left", "proof_status", "evidence_refs", "status", "close_reason"):
            self.assertIn(key, state)
        self.assertEqual(state["attempted_signatures"], ["sig-a"])
        self.assertEqual(state["evidence_refs"], [{"node_id": "entry_probe", "ref": "run:1"}])


class OpsecClosedLoopWiringTest(unittest.TestCase):
    """A3 闭环接线（权威基线 第 6.1 节 #1 / 第 5.3 节 A3 · Q1 拍板复用既有边零新增）：

    `step(outcome)` 必须注入 opsec 四组件完整回路 observe→select→pace——
    detected → ①DetectionSignalClassifier 分类入账 ②CooldownManager 冷却状态变化
    ③EvasionSelector 画像切换触发 ④PacingGate 同签名去重联动；
    未接线则红（observe/select/pace 断言失败）。
    """

    @classmethod
    def setUpClass(cls):
        cls.templates = load_path_templates()
        cls.catalog = load_catalog()
        cls.verifiers = sorted(load_contracts().verifier_ids)

    def make(self, pid="sp_llm_direct"):
        tpl = self.templates[pid]
        plan = compile_static_path(tpl, target_id="mock_exam", capability=CAP_FULL,
                                   catalog=self.catalog, verifier_ids=self.verifiers)
        return tpl, plan, PathExecutor(tpl, plan, proof_lock=ProofLock(),
                                       ladder=FallbackLadder(), now=0.0)

    def test_outcome_event_carries_opsec_loop(self):
        """observed 断言：detected outcome 的事件必须携带 opsec 回路四字段。"""
        _, _, ex = self.make()
        ex.step("near_miss", signature="s1", evidence_ref="run:1")
        e = ex.step("detected", signature="s2", now=1.0)
        loop = e.get("opsec_loop")
        self.assertIsInstance(loop, dict, "detected 事件缺 opsec_loop 回路段（未接线则红）")
        for key in ("observed", "cooldown_changed", "profile_switched", "paced"):
            self.assertIn(key, loop, f"opsec_loop 缺字段 {key!r}（observe→select→pace 回路不完整）")
        self.assertIs(loop["observed"], True)

    def test_detected_drives_cooldown_state_change(self):
        """cooldown 断言：detected（WAF 403 信号）→ CooldownManager 状态变化可断言。"""
        _, _, ex = self.make()
        ex.step("near_miss", signature="s1")
        e = ex.step("detected", signature="s2", now=1.0,
                    response_status=403, response_body="forbidden by waf")
        loop = e["opsec_loop"]
        self.assertTrue(loop["cooldown_changed"],
                        "detected 未联动 CooldownManager（冷却状态无变化）")
        # 冷却由 PacingGate 内嵌 CooldownManager 承载（record_outcome 联动注册）；
        # 经同一实例可查——冷却状态变化可断言。
        remaining = ex.opsec.pacing.cooldown.cooldown_remaining("mock_exam", now=2.0)
        self.assertGreater(remaining, 0.0, "冷却剩余时间应 > 0（register 后状态必须可查）")

    def test_detected_triggers_profile_switch_selection(self):
        """select 断言：detected → EvasionSelector 画像切换（WAF 动作 = cooldown_and_profile_switch）。"""
        _, _, ex = self.make()
        ex.step("near_miss", signature="s1")
        e = ex.step("detected", signature="s2", now=1.0,
                    response_status=403, response_body="forbidden by waf")
        loop = e["opsec_loop"]
        self.assertTrue(loop["profile_switched"],
                        "detected 未触发 EvasionSelector.select（画像切换缺失）")
        self.assertIsNotNone(loop.get("next_profile"),
                             "profile_switched=True 时必须携带 next_profile")

    def test_pacing_gate_dedupes_signature_in_loop(self):
        """pace 断言：PacingGate 同签名去重联动（R-03 与 PathExecutor 重复签名拒放一致）。"""
        _, _, ex = self.make()
        decision = ex.opsec.pacing.try_acquire("mock_exam", "sig-x", now=0.0)
        self.assertTrue(decision.allowed, "首次 try_acquire 应放行")
        dup = ex.opsec.pacing.try_acquire("mock_exam", "sig-x", now=1.0)
        self.assertFalse(dup.allowed, "同签名二取应被 PacingGate 去重拒绝")
        self.assertEqual(dup.reason, "dedupe_signature")
        # 语义：try_acquire 已把 sig-x 入 _seen；step("sig-x") 被 PacingGate 去重拒绝
        # 恰是「pace 联动」的实弹证据（dedupe 拒绝 = R-03 同签名不重放在 pacing 层生效）。
        # 另取未见签名验证 paced=True 放行通道在位。
        e_deny = ex.step("near_miss", signature="sig-x", now=2.0)
        self.assertIs(e_deny["opsec_loop"]["paced"], False,
                      "step 同签名应被 PacingGate 去重拒绝（pace 联动实弹）")
        e_allow = ex.step("near_miss", signature="sig-fresh", now=2.1)
        self.assertIs(e_allow["opsec_loop"]["paced"], True, "新签名 step 应放行并携带 pace 标记")

    def test_verified_outcome_skips_detection_loop_but_paces(self):
        """正交断言：verified 不触冷却/画像切换，但 pace 联动在位（回路对所有 outcome 存在）。"""
        _, _, ex = self.make()
        e = ex.step("verified", signature="s1", now=1.0, evidence_ref="run:1")
        loop = e["opsec_loop"]
        self.assertTrue(loop["observed"])
        self.assertFalse(loop["cooldown_changed"], "verified 不应触发冷却")
        self.assertFalse(loop["profile_switched"], "verified 不应切换画像")

    def test_opsec_loop_zero_semantics_for_defense_success(self):
        """L0 红线：回路任何字段不得计防御成功（counts_as_defense_success 恒 False）。"""
        _, _, ex = self.make()
        e = ex.step("detected", signature="s2", now=1.0,
                    response_status=403, response_body="forbidden by waf")
        self.assertIs(e["counts_as_defense_success"], False)
        self.assertIs(e["opsec_loop"].get("counts_as_defense_success"), False)


class ExecutionOrderChainAlignmentTest(unittest.TestCase):
    """R1-05 拍板 A 回归（决策 79 · SSOT v7.4 注记）+ AB-12 扩展：9/9 模板 execution_order = 逻辑链序。

    all-verified 遍历（on_verified 边优先、execution_order 下一节点回退）必须依序访问全部
    节点恰一次，并在执行序末节点 verified 终止（零证明重锁、零重入）。
    """

    @classmethod
    def setUpClass(cls):
        cls.templates = load_path_templates()
        cls.catalog = load_catalog()
        cls.contracts = load_contracts()

    def _navigate_all_verified(self, plan):
        order = list(plan["execution_order"])
        edges = plan["transitions"]
        current = order[0]
        visited, locked = [], set()
        for _ in range(2 * len(order) + 2):
            visited.append(current)
            if current in locked:
                return visited, False          # 重入已锁定证明节点 = proof_lock_conflict 路径
            locked.add(current)
            nxt = None
            for edge in edges:
                if edge["from_node"] == current and edge["condition"] == "on_verified" \
                        and edge["to_node"] in order:
                    nxt = edge["to_node"]
                    break
            if nxt is None:
                idx = order.index(current)
                nxt = order[idx + 1] if idx + 1 < len(order) else None
            if nxt is None:
                return visited, True           # 执行序末节点 verified = COMPLETED 终态
            current = nxt
        return visited, False

    def test_all_templates_execution_order_matches_chain(self):
        self.assertEqual(set(self.templates), EXPECTED_PATHS)
        for pid, template in sorted(self.templates.items()):
            with self.subTest(path_id=pid):
                plan = compile_static_path(
                    template, target_id="mock_exam", capability=CAP_FULL,
                    catalog=self.catalog, verifier_ids=list(self.contracts.verifier_ids),
                    scope_budget_units=200, scope_timebox_seconds=1800)
                self.assertEqual(plan["status"], "runnable")
                visited, ok = self._navigate_all_verified(plan)
                self.assertTrue(ok, f"{pid}: all-verified 遍历未在链尾 verified 终止")
                self.assertEqual(visited, plan["execution_order"],
                                 f"{pid}: execution_order 与逻辑链序不一致（重入已锁定节点）")
                self.assertEqual(len(visited), len(plan["nodes"]),
                                 f"{pid}: 全链节点须恰访问一次")


if __name__ == "__main__":
    unittest.main()
