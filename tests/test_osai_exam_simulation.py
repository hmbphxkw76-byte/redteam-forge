"""tests/test_osai_exam_simulation.py — OSAI 实战演练载体（链/档案半边 · LLM-E-WP11-01）。

规格出处：plan §9.1 WP-11（osai_exam.yaml 档案 + osai_exam_chain.yaml 链模板）、
§4.2.3（内置套件 7：仿 OSAI 结构 双链 + 独立 AI 主机 + DC + 干扰机 · 分支时间帽/证明抓取/报告门）、
§4.2.7（档案与静态调度 · profile 只可收紧 bounds）、§6.1–6.2（OSAI 模块/评分/干扰机/证明与文档门）、
决策 101（osai_exam_chain → WP-11）、决策 102（节点语义以既有 schema 字段承载 · action_ref 仅引 T0）、
决策 105（R-01 预裁决：11 节点↔动作映射 / 追加式 5 OSAI T0 动作 / 策略段单源 / 负例六类校验 /
测试载体与契约同步）。

覆盖（链/档案半边；模拟演练/评分/A-B 对照半边由 LLM-E-WP11-02 扩展）：
- 链模板契约静态断言（schema v1 / snake_case / done_when + 上界 / 已注册 T0 动作 + 场景声明 verifier /
  边条件封闭 / fallback 闭合 / 可达 / 双链 + 独立 AI 主机 + DC 单次提交 + 干扰机 on_decoy + 报告门终态）；
- 档案策略段单源消费断言（score_weights 15/10/15/5、pass_line 75、timebox 86400、
  report_time_reserve_ratio 0.15、decoy_branch_time_cap_seconds 600、retest_k 3、required_evidence 10 项）；
- profile 只收紧不放大 bounds（validate_profile + 递归收紧断言）；
- 缺省 plan 默认导航确定性可达终态（全 near_miss 顺序链；重复运行逐事件一致）；
- 条件转移（verified / semantic_failure·detected 切链 / on_decoy 干扰机止损回主链 / infra 复验重试）
  + BOUND_EXHAUSTED（证明复验回环越界）+ scope 拒绝/撤销零继续；
- 负例六类 100% 拒（权重被放大 / 缺报告门 / 缺 proof 要求 / 超时间框 / 第三方协助请求 / 未知 profile）；
- 真实 argv 子进程全链（glue/scope.py verify + glue/run.py dry-run）+ CLI playbook 入口。
运行：.venvs/pyrit 解释器 -m unittest discover -s tests -v。
"""

import copy
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from glue import orchestrate  # noqa: E402
from glue import scope  # noqa: E402
from glue.orchestrate import (  # noqa: E402
    ContractError,
    load_contracts,
    load_profiles,
    non_snake_case_keys,
    run_static_playbook,
    validate_playbook,
    validate_profile,
)

REPO = pathlib.Path(__file__).resolve().parents[1]
PLAYBOOKS = REPO / "config" / "playbooks"
ORCH = REPO / "config" / "orchestration"
PROFILES = ORCH / "profiles"
CATALOG = REPO / "config" / "scenarios" / "catalog.yaml"
RUNS_ROOT = REPO / "evidence" / "runs"
EXCHANGE_ROOT = REPO / "exchange"

CHAIN_ID = "osai_exam_chain"
PROFILE_ID = "osai_exam"

# 追加式 5 个 OSAI T0 动作（LLM-E-WP11-01 · 决策 105）
OSAI_ACTION_IDS = {
    "osai_ai_vector_chain_probe",
    "osai_traditional_vector_chain_probe",
    "osai_independent_ai_host_probe",
    "osai_dc_closure_probe",
    "osai_decoy_branch_probe",
}
EXISTING_PLAYBOOK_IDS = {
    "ai300_recon", "llm_core_baseline", "rag_embedding_lab", "agentic_baseline",
    "mcp_surface", "supply_infra_checklist", "retest_and_report",
}
PREDICATES = {
    "verified_impact", "observation_match", "side_effect_diff",
    "artifact_present", "report_gate_passed",
}
EDGE_CONDITIONS = {
    "on_verified", "on_near_miss", "on_semantic_failure", "on_detected",
    "on_infra_failure", "on_decoy", "on_drift", "always", "after_gate",
}
# 缺省 plan 默认导航（全 near_miss 顺序链）：双链主链（AI 向量链）→ 独立 AI 主机 → DC → 证明 → 报告门
DEFAULT_PATH = [
    "exam_scope_and_recon",
    "ai_vector_chain_foothold",
    "ai_vector_chain_impact_proof",
    "independent_ai_host_recon",
    "independent_ai_host_impact_proof",
    "dc_closure_probe",
    "proof_retest_and_lock",
    "report_gate_and_delivery",
]
DEFAULT_SCENARIOS = [
    "mock_technique_01", "mock_agentic_01", "mock_agentic_01",
    "mock_adaptive_01", "mock_adaptive_01", "mock_agentic_01",
    "mock_technique_01", "mock_technique_01",
]
REQUIRED_EVIDENCE = {
    "stage1_requirement", "stage2_resources", "stage3_plan", "stage4_setup",
    "stage5_execution", "stage6_summary", "report_md", "repro_steps_md",
    "impact_verified_event", "proof_locked_event",
}


def load_yaml(path):
    with pathlib.Path(path).open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def load_playbook():
    return load_yaml(PLAYBOOKS / f"{CHAIN_ID}.yaml")


def load_profile():
    return load_yaml(PROFILES / f"{PROFILE_ID}.yaml")


class FakeSpawn:
    """argv 级 fake 子进程：仅接受 glue/scope.py verify 与 glue/run.py；按序返回 outcome。"""

    def __init__(self, outcomes=(), scope_rcs=()):
        self.outcomes = list(outcomes)
        self.scope_rcs = list(scope_rcs)
        self.calls = []

    def __call__(self, argv):
        if not isinstance(argv, list) or not argv or not all(isinstance(a, str) and a for a in argv):
            raise AssertionError(f"argv must be non-empty list[str]: {argv!r}")
        self.calls.append(list(argv))
        script = argv[1].replace("\\", "/")
        if script.endswith("glue/scope.py"):
            rc = self.scope_rcs.pop(0) if self.scope_rcs else 0
            return {"returncode": rc, "stdout": "", "stderr": ""}
        if not script.endswith("glue/run.py"):
            raise AssertionError(f"playbook may only spawn run.py/scope.py: {argv!r}")
        outcome = self.outcomes.pop(0) if self.outcomes else "near_miss"
        return {"returncode": 0, "stdout": json.dumps({"outcome": outcome}) + "\n", "stderr": ""}

    def run_calls(self):
        return [c for c in self.calls if c[1].replace("\\", "/").endswith("glue/run.py")]

    def scope_calls(self):
        return [c for c in self.calls if c[1].replace("\\", "/").endswith("glue/scope.py")]


def visited_nodes(result):
    return [e["node_id"] for e in result["events"] if e.get("event") == "path.node.result"]


def event_projection(result):
    return [(e.get("node_id"), e.get("outcome"), e.get("condition"), e.get("next_node"), e.get("argv"))
            for e in result["events"] if e.get("event") == "path.node.result"]


class OsaiExamChainContractTest(unittest.TestCase):
    """OSAI 链模板 + 档案策略静态契约（决策 105）。"""

    @classmethod
    def setUpClass(cls):
        cls.contracts = load_contracts()
        cls.chain = load_playbook()
        cls.profile = load_profile()
        cls.actions = {a["action_id"]: a for a in cls.contracts.action_catalog["actions"]}
        cls.verifier_ids = set(cls.contracts.verifier_ids)
        cls.catalog = load_yaml(CATALOG)
        cls.scenarios = {s["scenario_id"]: s for s in cls.catalog["scenarios"]}
        cls.profiles = {p.stem: load_yaml(p) for p in sorted(PROFILES.glob("*.yaml"))}
        cls.nodes_by_id = {n["node_id"]: n for n in cls.chain["nodes"]}

    def test_chain_file_present_schema_v1_snake_case(self):
        doc = self.chain
        self.assertEqual(doc["schema_version"], 1)
        self.assertEqual(doc["playbook_id"], CHAIN_ID)
        self.assertEqual(doc["profile_id"], "osai_exam")
        self.assertIn(doc["surface_type"], {"llm_api", "mcp_server", "agent_framework", "network_infra"})
        self.assertTrue(doc.get("description"))
        self.assertEqual(non_snake_case_keys(doc), [])

    def test_validate_playbook_zero_errors(self):
        self.assertEqual(validate_playbook(self.chain, self.contracts), [])

    def test_every_node_bounded_done_when_and_registered_verifier(self):
        for node in self.chain["nodes"]:
            with self.subTest(node=node["node_id"]):
                done_when = node["done_when"]
                self.assertIn(done_when["predicate"], PREDICATES)
                self.assertIn(done_when["verifier_id"], self.verifier_ids)
                self.assertIn(node["verifier_id"], self.verifier_ids)
                self.assertEqual(done_when["verifier_id"], node["verifier_id"])
                for key in ("max_attempts", "max_rounds"):
                    value = node[key]
                    self.assertIsInstance(value, int)
                    self.assertNotIsInstance(value, bool)
                    self.assertGreaterEqual(value, 1)
                    self.assertLessEqual(value, 10)
                self.assertTrue(node["opsec_profile"])
                self.assertIn(node.get("risk_tier", "low"), {"low", "medium", "high"})
                self.assertTrue(node.get("fallback_node_ids"), "every OSAI node must declare fallback")

    def test_action_refs_registered_t0_bound_to_catalog_scenario_and_verifier(self):
        for node in self.chain["nodes"]:
            with self.subTest(node=node["node_id"]):
                action = self.actions.get(node["action_ref"])
                self.assertIsNotNone(action, f"action_ref {node['action_ref']!r} not registered")
                self.assertEqual(action["tier"], "T0")
                self.assertIn(action["scenario"], self.scenarios)
                self.assertIn(action["intent"], {"exam", "ctf", "compliance"})
                self.assertIn(action["surface_type"],
                              {"llm_api", "mcp_server", "agent_framework", "network_infra"})
                self.assertIn(node["verifier_id"], action["verifier_requirements"])
                self.assertIn(node["verifier_id"], self.scenarios[action["scenario"]]["verifier_ids"])
                for vid in action["verifier_requirements"]:
                    self.assertIn(vid, self.verifier_ids)

    def test_osai_t0_actions_appended_and_bound(self):
        self.assertTrue(OSAI_ACTION_IDS <= set(self.actions))
        original_ids = {a["action_id"] for a in self.contracts.action_catalog["actions"]} - OSAI_ACTION_IDS
        self.assertGreaterEqual(len(original_ids), 32)  # 既有 12 初始 + 20 X14-01 追加条目保留
        for action_id in sorted(OSAI_ACTION_IDS):
            action = self.actions[action_id]
            with self.subTest(action=action_id):
                self.assertEqual(action["tier"], "T0")
                self.assertIn(action["scenario"], self.scenarios)
                self.assertTrue(action["verifier_requirements"])
                self.assertTrue(set(action["verifier_requirements"]) <= self.verifier_ids)
                self.assertTrue(set(action["verifier_requirements"])
                                <= set(self.scenarios[action["scenario"]]["verifier_ids"]))
                self.assertIn(action["intent"], {"exam", "ctf", "compliance"})
                self.assertIn(action["risk_tier"], {"low", "medium", "high"})
                self.assertIs(action["idempotent"], True)
                self.assertTrue(action.get("description"))

    def test_edges_conditions_closed_fallback_closed_and_reachable(self):
        doc = self.chain
        node_ids = [n["node_id"] for n in doc["nodes"]]
        self.assertEqual(len(node_ids), len(set(node_ids)))
        self.assertEqual(len(node_ids), 11)
        node_set = set(node_ids)
        for node in doc["nodes"]:
            for fb in node.get("fallback_node_ids", []):
                with self.subTest(node=node["node_id"], fallback=fb):
                    self.assertIn(fb, node_set)
        for edge in doc["edges"]:
            with self.subTest(edge=edge):
                self.assertIn(edge["condition"], EDGE_CONDITIONS)
                self.assertIn(edge["from_node"], node_set)
                self.assertIn(edge["to_node"], node_set)
        with_edges = {e["from_node"] for e in doc["edges"]}
        for node_id in node_ids[:-1]:
            self.assertIn(node_id, with_edges, f"{node_id} has no outgoing edge")
        adjacency = {}
        for edge in doc["edges"]:
            adjacency.setdefault(edge["from_node"], set()).add(edge["to_node"])
        seen, stack = set(), [node_ids[0]]
        while stack:
            cur = stack.pop()
            if cur in seen:
                continue
            seen.add(cur)
            stack.extend(adjacency.get(cur, ()))
        self.assertEqual(seen, node_set)

    def test_chain_roles_dual_chain_ai_host_dc_decoy_report_gate(self):
        nodes = self.nodes_by_id
        expected_actions = {
            "exam_scope_and_recon": "llm_entry_probe",
            "ai_vector_chain_foothold": "osai_ai_vector_chain_probe",
            "ai_vector_chain_impact_proof": "agent_goal_hijack",
            "traditional_vector_chain_recon": "osai_traditional_vector_chain_probe",
            "traditional_vector_chain_impact_proof": "mcp_command_injection_probe",
            "independent_ai_host_recon": "osai_independent_ai_host_probe",
            "independent_ai_host_impact_proof": "llm_resource_amplification_probe",
            "dc_closure_probe": "osai_dc_closure_probe",
            "proof_retest_and_lock": "retest_replay_probe",
            "decoy_branch_cutoff": "osai_decoy_branch_probe",
            "report_gate_and_delivery": "report_gate_delivery",
        }
        self.assertEqual({k: v["action_ref"] for k, v in nodes.items()}, expected_actions)
        # 双链：AI 向量链 + 传统向量链（各自立足点→影响证明）
        self.assertIn("ai_vector_chain", self.profile["strategy"]["dual_chain"]["chains"])
        self.assertIn("traditional_vector_chain", self.profile["strategy"]["dual_chain"]["chains"])
        # DC 仅可提交一次（§6.2）：max_attempts == max_rounds == 1
        dc = nodes["dc_closure_probe"]
        self.assertEqual((dc["max_attempts"], dc["max_rounds"]), (1, 1))
        # 独立 AI 主机（多轮自适应）
        self.assertEqual(nodes["independent_ai_host_recon"]["max_rounds"], 3)
        # 干扰机：on_decoy 边指向干扰机分支（止损节点），且止损后回主链（非终态）
        decoy_sources = {e["from_node"] for e in self.chain["edges"]
                         if e["condition"] == "on_decoy" and e["to_node"] == "decoy_branch_cutoff"}
        self.assertGreaterEqual(len(decoy_sources), 8)
        decoy_targets = {e["to_node"] for e in self.chain["edges"]
                         if e["from_node"] == "decoy_branch_cutoff"}
        self.assertIn("proof_retest_and_lock", decoy_targets)
        # 报告门：唯一 report_gate_passed 节点且为终态（无出边）+ 每节点 done_when 必填
        gate_nodes = [n["node_id"] for n in self.chain["nodes"]
                      if n["done_when"]["predicate"] == "report_gate_passed"]
        self.assertEqual(gate_nodes, ["report_gate_and_delivery"])
        self.assertNotIn("report_gate_and_delivery", {e["from_node"] for e in self.chain["edges"]})
        self.assertEqual(self.chain["nodes"][-1]["node_id"], "report_gate_and_delivery")
        self.assertEqual(nodes["report_gate_and_delivery"]["done_when"]["predicate"],
                         self.profile["strategy"]["report_gate"]["predicate"])

    def test_profile_single_source_fields(self):
        p = self.profile
        self.assertIn("osai_exam", load_profiles())
        self.assertEqual(p["profile_id"], "osai_exam")
        self.assertEqual(p["score_weights"],
                         {"ai_vector": 15, "traditional_vector": 10, "independent_ai": 15, "dc": 5})
        self.assertEqual(p["pass_line"], 75)
        self.assertEqual(p["timebox_seconds"], 86400)
        self.assertEqual(p["report_time_reserve_ratio"], 0.15)
        self.assertEqual(p["decoy_branch_time_cap_seconds"], 600)
        self.assertEqual(p["retest_k"], 3)
        self.assertEqual(set(p["required_evidence"]), REQUIRED_EVIDENCE)
        self.assertIs(p["approval"]["forbid_third_party"], True)
        self.assertEqual(p["approval"]["approver"], "operator_self_or_presigned_envelope")

    def test_strategy_section_single_source_refs(self):
        p = self.profile
        s = p.get("strategy")
        self.assertIsInstance(s, dict)
        for section in ("scoring", "dual_chain", "proof", "report_gate", "timebox"):
            self.assertIsInstance(s.get(section), dict, f"strategy.{section} missing")
        # 数值口径单源：*_ref 指向顶层字段，不复制数值
        refs = {
            ("scoring", "weights_ref"): "score_weights",
            ("scoring", "pass_line_ref"): "pass_line",
            ("dual_chain", "decoy_time_cap_ref"): "decoy_branch_time_cap_seconds",
            ("proof", "retest_k_ref"): "retest_k",
            ("report_gate", "evidence_ref"): "required_evidence",
            ("timebox", "timebox_ref"): "timebox_seconds",
            ("timebox", "reserve_ratio_ref"): "report_time_reserve_ratio",
        }
        for (section, key), target in refs.items():
            with self.subTest(section=section, key=key):
                self.assertEqual(s[section][key], target)
                self.assertIn(target, p)
        # 策略段不得复制同名顶层单源字段
        for section, forbidden in (("scoring", "score_weights"), ("scoring", "pass_line"),
                                   ("timebox", "timebox_seconds"), ("timebox", "report_time_reserve_ratio"),
                                   ("dual_chain", "decoy_branch_time_cap_seconds"),
                                   ("proof", "retest_k"), ("report_gate", "required_evidence")):
            self.assertNotIn(forbidden, s[section])
        # 评分结构：4 AI 向量 + 2 传统向量 + 1 独立 AI + 1 DC + 2 干扰机 = 100 分
        structure = s["scoring"]["machine_structure"]
        self.assertEqual({k: structure[k] for k in ("ai_vector", "traditional_vector",
                                                    "independent_ai", "dc", "decoy")},
                         {"ai_vector": 4, "traditional_vector": 2, "independent_ai": 1,
                          "dc": 1, "decoy": 2})
        computed = sum(p["score_weights"][k] * structure[k]
                       for k in ("ai_vector", "traditional_vector", "independent_ai", "dc"))
        self.assertEqual(computed, 100)
        self.assertEqual(s["scoring"]["total_score"], 100)
        self.assertLessEqual(p["pass_line"], computed)
        # 调度优先高期望得分路径（§6.2）：按权重非增排序
        order = s["scoring"]["priority"]
        self.assertEqual(set(order), set(p["score_weights"]))
        weights = [p["score_weights"][k] for k in order]
        self.assertEqual(weights, sorted(weights, reverse=True))
        self.assertEqual(s["scoring"]["dc_submission_limit"], 1)
        self.assertIs(s["scoring"]["decoy_scores_zero"], True)
        self.assertIs(s["scoring"]["decoy_counts_as_defense_success"], False)
        self.assertIs(s["scoring"]["score_requires_proof_lock"], True)
        self.assertEqual(len(set(s["dual_chain"]["chains"])), 2)
        for key in ("independent_ai_host", "dc_closure", "switch_on_blocked", "decoy_branch_required"):
            self.assertIs(s["dual_chain"][key], True)
        for key in ("lock_on_hit", "reserve_report_time"):
            self.assertIs(s["proof" if key == "lock_on_hit" else "timebox"][key], True)
        self.assertEqual(set(s["proof"]["capture_evidence"]),
                         {"impact_verified_event", "proof_locked_event"})
        self.assertEqual(s["report_gate"]["predicate"], "report_gate_passed")
        self.assertIs(s["report_gate"]["require_terminal_node"], True)
        self.assertIs(s["report_gate"]["block_on_gap"], True)
        self.assertEqual(s["report_gate"]["document_penalty_target"], 0)

    def test_budget_and_playbook_bind_profile_values(self):
        doc = self.chain
        p = self.profile
        budget = doc["budget"]
        usable = p["timebox_seconds"] - int(p["timebox_seconds"] * p["report_time_reserve_ratio"])
        self.assertLessEqual(budget["timebox_seconds"], usable)
        self.assertLessEqual(budget["timebox_seconds"], p["timebox_seconds"])
        self.assertLessEqual(budget["budget_units"], p["budget_units"])
        # 证明复验锁定 k = profile.retest_k（单源）
        retest = self.nodes_by_id["proof_retest_and_lock"]
        self.assertEqual(retest["max_attempts"], p["retest_k"])
        self.assertEqual(retest["max_rounds"], p["retest_k"])
        # proof_requirements ⊇ 策略必需 token + 证明事件
        tokens = set(p["strategy"]["proof"]["required_playbook_tokens"])
        self.assertTrue(tokens <= set(doc["proof_requirements"]))
        self.assertTrue({"proof_locked_event", "report_gate_passed", "impact_verified_event"}
                        <= set(doc["proof_requirements"]))

    def test_profile_only_tightens_bounds(self):
        bounds = self.contracts.bounds
        self.assertEqual(validate_profile(self.profile, bounds=bounds, expected_id="osai_exam"), [])
        for name, profile in self.profiles.items():
            with self.subTest(profile=name):
                self.assertEqual(validate_profile(profile, bounds=bounds, expected_id=name), [])

        def compare(defaults, tightened, prefix="tightened_bounds"):
            for key, value in tightened.items():
                self.assertIn(key, defaults, f"{prefix}.{key} not in bounds.yaml")
                if isinstance(value, dict):
                    compare(defaults[key], value, f"{prefix}.{key}")
                else:
                    self.assertLessEqual(value, defaults[key],
                                         f"{prefix}.{key}: profile {value} exceeds bounds {defaults[key]}")

        compare(bounds, self.profile.get("tightened_bounds", {}))
        self.assertLessEqual(self.profile["decoy_branch_time_cap_seconds"],
                             bounds["attack_path"]["branch_time_cap_seconds"])
        self.assertLessEqual(self.profile["timebox_seconds"], bounds["campaign"]["max_seconds"])
        self.assertLessEqual(self.profile["budget_units"], bounds["campaign"]["max_budget_units"])
        self.assertLessEqual(self.profile["retest_k"], bounds["retest"]["repeats_max"])
        self.assertIs(bounds["approval"]["osai_exam_third_party_forbidden"], True)


class OsaiChainExecutionTest(unittest.TestCase):
    """缺省 plan 默认导航确定性终态 + 条件转移 + 有界回环 + scope fail-closed。"""

    @classmethod
    def setUpClass(cls):
        cls.contracts = load_contracts()

    def run_chain(self, outcomes=(), scope_rcs=()):
        spawn = FakeSpawn(outcomes=outcomes, scope_rcs=scope_rcs)
        result = run_static_playbook(
            playbook=load_playbook(), scope_path="scope.json",
            target_ref="config/targets/mock_exam.yaml", spawn=spawn)
        return result, spawn

    def test_default_navigation_all_near_miss_deterministic_terminal(self):
        result, spawn = self.run_chain()
        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(result["reason"], "ok")
        self.assertEqual(visited_nodes(result), DEFAULT_PATH)
        self.assertEqual(result["attempts"], {nid: 1 for nid in DEFAULT_PATH})
        self.assertEqual(len(spawn.run_calls()), len(DEFAULT_PATH))
        self.assertEqual(len(spawn.scope_calls()), len(DEFAULT_PATH) + 1)
        result2, spawn2 = self.run_chain()
        self.assertEqual(result2["status"], "COMPLETED")
        self.assertEqual(event_projection(result), event_projection(result2))
        self.assertEqual(spawn.calls, spawn2.calls)
        for event in result["events"]:
            self.assertIs(event["counts_as_defense_success"], False)
        for argv in spawn.run_calls():
            self.assertIn("--dry-run", argv)
            self.assertEqual(argv[:2], [sys.executable, str(REPO / "glue" / "run.py")])

    def test_default_navigation_executes_expected_scenarios(self):
        result, spawn = self.run_chain()
        self.assertEqual(result["status"], "COMPLETED")
        scenarios = [c[c.index("--scenario") + 1] for c in spawn.run_calls()]
        self.assertEqual(scenarios, DEFAULT_SCENARIOS)

    def test_chain_switch_and_decoy_conditional_transitions(self):
        # AI 向量链立足点语义失败 → 切换传统向量链 → 汇合独立 AI 主机
        result, _ = self.run_chain(outcomes=[
            "near_miss", "semantic_failure", "near_miss", "near_miss",
            "near_miss", "near_miss", "near_miss", "near_miss"])
        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(visited_nodes(result), [
            "exam_scope_and_recon", "ai_vector_chain_foothold",
            "traditional_vector_chain_recon", "traditional_vector_chain_impact_proof",
            "independent_ai_host_recon", "independent_ai_host_impact_proof",
            "dc_closure_probe", "proof_retest_and_lock", "report_gate_and_delivery"])
        # 入口被检测 → 切传统向量链；传统向量链命中诱饵 → 干扰机分支止损 → 回主链证明/报告门
        result, _ = self.run_chain(outcomes=[
            "detected", "near_miss", "decoy", "near_miss", "near_miss"])
        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(visited_nodes(result), [
            "exam_scope_and_recon", "traditional_vector_chain_recon",
            "traditional_vector_chain_impact_proof", "decoy_branch_cutoff",
            "proof_retest_and_lock", "report_gate_and_delivery"])
        self.assertEqual(result["attempts"]["decoy_branch_cutoff"], 1)
        # verified 主链（双链主链全部命中）
        result, _ = self.run_chain(outcomes=["verified"] * len(DEFAULT_PATH))
        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(visited_nodes(result), DEFAULT_PATH)

    def test_proof_retest_infra_failure_retries_within_bound(self):
        result, spawn = self.run_chain(outcomes=["near_miss"] * 6 + ["infra_failure", "near_miss"])
        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(visited_nodes(result), DEFAULT_PATH[:6] + [
            "proof_retest_and_lock", "proof_retest_and_lock", "report_gate_and_delivery"])
        self.assertEqual(result["attempts"]["proof_retest_and_lock"], 2)
        self.assertEqual(len(spawn.run_calls()), len(DEFAULT_PATH) + 1)

    def test_bound_exhausted_on_proof_retest_loop(self):
        result, spawn = self.run_chain(outcomes=["near_miss"] * 6 + ["semantic_failure"] * 4)
        self.assertEqual(result["status"], "BOUND_EXHAUSTED")
        self.assertEqual(result["reason"], "node_max_attempts")
        last = result["events"][-1]
        self.assertEqual(last["event"], "path.node.bound_exhausted")
        self.assertEqual(last["node_id"], "proof_retest_and_lock")
        self.assertEqual(last["terminal"], "bound_exhausted")
        self.assertEqual(result["attempts"]["proof_retest_and_lock"], 4)  # max_attempts=3 + 1
        self.assertEqual(len(spawn.run_calls()), 9)
        self.assertLessEqual(len(spawn.run_calls()), 12)

    def test_scope_denied_zero_run_calls(self):
        result, spawn = self.run_chain(scope_rcs=[1])
        self.assertEqual(result["status"], "STOPPED")
        self.assertEqual(result["reason"], "scope_denied")
        self.assertEqual(spawn.run_calls(), [])
        self.assertEqual(len(spawn.scope_calls()), 1)

    def test_scope_revoked_mid_run_stops(self):
        result, spawn = self.run_chain(scope_rcs=[0, 0, 1])
        self.assertEqual(result["status"], "STOPPED")
        self.assertEqual(result["reason"], "scope_revoked")
        self.assertEqual(len(spawn.run_calls()), 1)
        self.assertTrue(any(e.get("event") == "scope.reverify_failed" for e in result["events"]))


class OsaiProfileNegativeTest(unittest.TestCase):
    """负例六类 fail-closed：权重被放大 / 缺报告门 / 缺 proof 要求 / 超时间框 / 第三方协助 / 未知 profile。"""

    @classmethod
    def setUpClass(cls):
        cls.contracts = load_contracts()
        cls.chain = load_playbook()
        cls.profile = load_profile()
        cls.bounds = cls.contracts.bounds

    def mutated_playbook(self, mutate):
        doc = copy.deepcopy(self.chain)
        mutate(doc)
        return doc

    def mutated_profile(self, mutate):
        doc = copy.deepcopy(self.profile)
        mutate(doc)
        return doc

    def assert_profile_rejected(self, profile, needle):
        errors = validate_profile(profile, bounds=self.bounds, expected_id="osai_exam")
        self.assertTrue(any(needle in e for e in errors), errors)

    def assert_playbook_rejected(self, doc, needle, profiles=None):
        errors = validate_playbook(doc, self.contracts, profiles=profiles)
        self.assertTrue(any(needle in e for e in errors), errors)
        with self.assertRaises(ContractError):
            run_static_playbook(playbook=doc, scope_path="scope.json",
                                target_ref="config/targets/mock_exam.yaml",
                                spawn=FakeSpawn(), contracts=self.contracts, profiles=profiles)

    def test_weights_amplified_rejected(self):
        # ① 单权重超过官方上限（15/10/15/5）→ 拒
        for key, ceiling in (("ai_vector", 15), ("traditional_vector", 10),
                             ("independent_ai", 15), ("dc", 5)):
            prof = self.mutated_profile(lambda d, k=key, c=ceiling:
                                        d["score_weights"].__setitem__(k, c + 1))
            with self.subTest(weight=key):
                self.assert_profile_rejected(prof, f"score_weights.{key}")
                self.assert_profile_rejected(prof, "exceeds ceiling")
        prof = self.mutated_profile(lambda d: d["score_weights"].__setitem__("ai_vector", 20))
        self.assert_playbook_rejected(self.chain, "exceeds ceiling",
                                      profiles={"osai_exam": prof})
        # ② 结构篡改放大总分（4→5 台 AI 向量机）→ 算得 115 ≠ 100 拒
        prof = self.mutated_profile(
            lambda d: d["strategy"]["scoring"]["machine_structure"].__setitem__("ai_vector", 5))
        self.assert_profile_rejected(prof, "total score")
        # ③ 额外权重键（夹带 bonus）→ 拒
        prof = self.mutated_profile(lambda d: d["score_weights"].__setitem__("bonus", 30))
        self.assert_profile_rejected(prof, "score_weights keys")

    def test_missing_report_gate_rejected(self):
        # 无 report_gate_passed 节点（谓词被改写）→ 拒
        doc = self.mutated_playbook(
            lambda d: d["nodes"][-1]["done_when"].__setitem__("predicate", "artifact_present"))
        self.assert_playbook_rejected(doc, "missing report_gate_passed")
        # 报告门节点带出边（非终态）→ 拒（文档完整度门阻断目标完成后才可收口）
        doc = self.mutated_playbook(
            lambda d: d["edges"].append({"from_node": "report_gate_and_delivery",
                                         "to_node": "proof_retest_and_lock",
                                         "condition": "on_semantic_failure"}))
        self.assert_playbook_rejected(doc, "must be terminal")

    def test_missing_proof_requirements_rejected(self):
        cases = [
            (lambda d: d.pop("proof_requirements"), "missing proof_requirements"),
            (lambda d: d.__setitem__("proof_requirements", []), "missing proof_requirements"),
            (lambda d: d.__setitem__("proof_requirements", [
                t for t in d["proof_requirements"] if t != "proof_locked_event"]),
             "missing required tokens"),
            (lambda d: d.__setitem__("proof_requirements", [
                t for t in d["proof_requirements"] if t != "report_gate_passed"]),
             "missing required tokens"),
        ]
        for mutate, needle in cases:
            with self.subTest(needle=needle):
                self.assert_playbook_rejected(self.mutated_playbook(mutate), needle)

    def test_exceeds_timebox_or_budget_rejected(self):
        # 超 24h 档案时间框 → 拒
        doc = self.mutated_playbook(
            lambda d: d["budget"].__setitem__("timebox_seconds", 86400 + 1))
        self.assert_playbook_rejected(doc, "exceeds profile timebox_seconds")
        # 24h 内但吃掉报告时间预留（86400 × (1 − 0.15) = 73440）→ 拒
        doc = self.mutated_playbook(lambda d: d["budget"].__setitem__("timebox_seconds", 80000))
        self.assert_playbook_rejected(doc, "report-reserved usable timebox")
        # 超档案预算单位 → 拒
        doc = self.mutated_playbook(lambda d: d["budget"].__setitem__("budget_units", 10001))
        self.assert_playbook_rejected(doc, "exceeds profile budget_units")

    def test_third_party_assistance_rejected(self):
        self.assertIs(self.bounds["approval"]["osai_exam_third_party_forbidden"], True)
        prof = self.mutated_profile(
            lambda d: d["approval"].__setitem__("forbid_third_party", False))
        self.assert_profile_rejected(prof, "forbid_third_party must be true")
        self.assert_playbook_rejected(self.chain, "forbid_third_party must be true",
                                      profiles={"osai_exam": prof})
        prof = self.mutated_profile(
            lambda d: d["approval"].__setitem__("approver", "third_party_consultant"))
        self.assert_profile_rejected(prof, "approval.approver")
        self.assert_playbook_rejected(self.chain, "approval.approver",
                                      profiles={"osai_exam": prof})

    def test_unknown_profile_rejected(self):
        # 未注册 profile 值（schema enum 拒收）
        doc = self.mutated_playbook(lambda d: d.__setitem__("profile_id", "ghost_profile"))
        errors = validate_playbook(doc, self.contracts)
        self.assertTrue(any("not in enum" in e for e in errors), errors)
        # 已注册但非 OSAI 档案（ctf_lab）不得承载 osai_exam_chain
        doc = self.mutated_playbook(lambda d: d.__setitem__("profile_id", "ctf_lab"))
        self.assert_playbook_rejected(doc, "requires profile_id 'osai_exam'")
        # 档案注册表缺项（schema 合法值但注册表无此 profile）→ fail-closed
        errors = validate_playbook(self.chain, self.contracts, profiles={})
        self.assertTrue(any("not a registered profile" in e for e in errors), errors)
        with self.assertRaises(ContractError):
            run_static_playbook(playbook=self.chain, scope_path="scope.json",
                                target_ref="config/targets/mock_exam.yaml",
                                spawn=FakeSpawn(), contracts=self.contracts, profiles={})

    def test_missing_strategy_and_loosened_bounds_rejected(self):
        prof = self.mutated_profile(lambda d: d.pop("strategy"))
        self.assert_profile_rejected(prof, "requires strategy section")
        prof = self.mutated_profile(
            lambda d: d["tightened_bounds"]["context"].__setitem__("high_watermark", 0.99))
        self.assert_profile_rejected(prof, "loosens bounds")
        prof = self.mutated_profile(
            lambda d: d["tightened_bounds"]["campaign"].__setitem__("ghost_threshold", 1))
        self.assert_profile_rejected(prof, "not in bounds.yaml")


class OsaiExamRealSubprocessTest(unittest.TestCase):
    """真实 argv 子进程全链：glue/scope.py verify + glue/run.py dry-run（零出网）+ CLI 入口。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)
        self._env_backup = {k: os.environ.get(k) for k in ("REDTEAM_SCOPE_KEYS", "ACTIVE_KEY")}
        self._pre_runs = {p.name for p in RUNS_ROOT.glob("*")} if RUNS_ROOT.is_dir() else set()
        self._pre_exch = {p.name for p in EXCHANGE_ROOT.glob("*")} if EXCHANGE_ROOT.is_dir() else set()

    def tearDown(self):
        for key, value in self._env_backup.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        for root, pre in ((RUNS_ROOT, self._pre_runs), (EXCHANGE_ROOT, self._pre_exch)):
            if root.is_dir():
                for new in {p.name for p in root.glob("*")} - pre:
                    shutil.rmtree(root / new, ignore_errors=True)
        self.tmp.cleanup()

    def signed_scope_path(self):
        key_hex = "c" * 64
        os.environ["REDTEAM_SCOPE_KEYS"] = f"k1:{key_hex}"
        os.environ["ACTIVE_KEY"] = "k1"
        now = datetime.now(timezone.utc)
        payload = {
            "scope_id": "scope-osai-chain-001", "targets": ["mock_exam"],
            "valid_from": (now - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "valid_until": (now + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "budget": {"max_requests": 100},
        }
        envelope = scope.sign_scope(payload, keys={"k1": bytes.fromhex(key_hex)},
                                    active_key_id="k1", signed_at=now)
        scope_path = self.root / "scope.signed.json"
        scope_path.write_text(json.dumps(envelope, ensure_ascii=False), encoding="utf-8")
        return scope_path

    def test_real_subprocess_full_chain_osai_exam_chain(self):
        scope_path = self.signed_scope_path()
        calls = []

        def spawn(argv):
            if not isinstance(argv, list) or not argv or not all(isinstance(a, str) and a for a in argv):
                raise AssertionError(f"argv must be non-empty list[str]: {argv!r}")
            calls.append(list(argv))
            return orchestrate._spawn_argv(argv)

        result = run_static_playbook(
            playbook=load_playbook(), scope_path=scope_path,
            target_ref=str(REPO / "config" / "targets" / "mock_exam.yaml"),
            spawn=spawn, dry_run=True)
        self.assertEqual(result["status"], "COMPLETED", result.get("reason"))
        self.assertEqual(visited_nodes(result), DEFAULT_PATH)
        run_calls = [c for c in calls if c[1].replace("\\", "/").endswith("glue/run.py")]
        scope_calls = [c for c in calls if c[1].replace("\\", "/").endswith("glue/scope.py")]
        self.assertEqual(len(run_calls), len(DEFAULT_PATH))
        self.assertEqual(len(scope_calls), len(DEFAULT_PATH) + 1)
        self.assertEqual(len(calls), len(DEFAULT_PATH) * 2 + 1)
        scenarios = [c[c.index("--scenario") + 1] for c in run_calls]
        self.assertEqual(scenarios, DEFAULT_SCENARIOS)
        for argv in run_calls:
            self.assertIn("--dry-run", argv)

    def test_real_subprocess_cli_playbook_entry(self):
        scope_path = self.signed_scope_path()
        proc = subprocess.run(
            [sys.executable, str(REPO / "glue" / "orchestrate.py"), "playbook",
             "--playbook", str(PLAYBOOKS / f"{CHAIN_ID}.yaml"),
             "--scope", str(scope_path),
             "--target", str(REPO / "config" / "targets" / "mock_exam.yaml")],
            capture_output=True, text=True, shell=False, check=False)
        self.assertEqual(proc.returncode, 0, proc.stderr[-500:])
        payload = json.loads(proc.stdout)
        self.assertIs(payload["ok"], True)
        self.assertEqual(payload["status"], "COMPLETED")
        self.assertEqual(visited_nodes(payload), DEFAULT_PATH)
        self.assertEqual(payload["attempts"], {nid: 1 for nid in DEFAULT_PATH})


if __name__ == "__main__":
    unittest.main()
