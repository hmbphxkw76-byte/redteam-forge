"""tests/test_osai_exam_simulation.py — OSAI 实战演练载体（链/档案半边 · LLM-E-WP11-01）。

规格出处：plan §9.1 WP-11（osai_exam.yaml 档案 + osai_exam_chain.yaml 链模板）、
§4.2.3（内置套件 7：仿 OSAI 结构 双链 + 独立 AI 主机 + DC + 干扰机 · 分支时间帽/证明抓取/报告门）、
§4.2.7（档案与静态调度 · profile 只可收紧 bounds）、§6.1–6.2（OSAI 模块/评分/干扰机/证明与文档门）、
决策 101（osai_exam_chain → WP-11）、决策 102（节点语义以既有 schema 字段承载 · action_ref 仅引 T0）、
决策 105（R-01 预裁决：11 节点↔动作映射 / 追加式 5 OSAI T0 动作 / 策略段单源 / 负例六类校验 /
测试载体与契约同步）。

覆盖（链/档案半边 · LLM-E-WP11-01；模拟演练/A-B 对照/指标半边 · LLM-E-WP11-02）：
- 链模板契约静态断言（schema v1 / snake_case / done_when + 上界 / 已注册 T0 动作 + 场景声明 verifier /
  边条件封闭 / fallback 闭合 / 可达 / 双链 + 独立 AI 主机 + DC 单次提交 + 干扰机 on_decoy + 报告门终态）；
- 档案策略段单源消费断言（score_weights 15/10/15/5、pass_line 75、timebox 86400、
  report_time_reserve_ratio 0.15、decoy_branch_time_cap_seconds 600、retest_k 3、required_evidence 10 项）；
- profile 只收紧不放大 bounds（validate_profile + 递归收紧断言）；
- 缺省 plan 默认导航确定性可达终态（全 near_miss 顺序链；重复运行逐事件一致）；
- 条件转移（verified / semantic_failure·detected 切链 / on_decoy 干扰机止损回主链 / infra 复验重试）
  + BOUND_EXHAUSTED（证明复验回环越界）+ scope 拒绝/撤销零继续；
- 负例六类 100% 拒（权重被放大 / 缺报告门 / 缺 proof 要求 / 超时间框 / 第三方协助请求 / 未知 profile）；
- 真实 argv 子进程全链（glue/scope.py verify + glue/run.py dry-run）+ CLI playbook 入口；
- 演练半边（WP11-02 · §6.2⑦/§9.3 Gate E/§10.2/§10.4）：双路由基准演练机械计分 100（≥85 判据 ·
  机器槽位预注册映射 + 组内封顶）/ 模块 11/11 / 文档扣分 0 / proof lock / DC 单次 / decoy 恒零分；
  chaos 五类（限流/检测冷却/会话失效恢复/目标重置保证明/诱饵识别）处置与 O-11 blocked 分类、
  证明摘要重算复验丢失=0；A/B 对照（同 scope/预算/时间框 S0 vs L2 预注册 · 增益 +40 分 /
  机器达成率 +25pp · 非劣 + 决策源模拟标注）与确定性回放；R-10 双口径 + Wilson 95% CI
  （与 glue/evidence 数值一致 · 行为单源）+ simulation 显式标注不充当真实 ASR；
  负例 fail-closed（缺 profile / 证据缺失→DOCUMENT_RISK 阻断 / 诱饵误计防御成功 / DC 双提交 /
  证明摘要篡改 / 未知·越界·重复·未触发 chaos / S0+planner / L2 缺 planner·缺 AG 门 /
  非法后继提案）+ CLI osai-drill 入口 + 留档 JSON 往返。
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

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from glue import orchestrate  # noqa: E402
from glue import scope  # noqa: E402
from glue import evidence as evidence_mod  # noqa: E402
from glue.orchestrate import (  # noqa: E402
    ContractError,
    NODE_OUTCOMES,
    OSAI_DECOY_NODE_ID,
    OSAI_DRILL_CHAOS_KINDS,
    OSAI_GATE_NODE_ID,
    OSAI_MODULE_TOTAL,
    OSAI_NODE_MACHINE_GROUP,
    OSAI_NODE_MODULES,
    OSAI_PROOF_NODE_ID,
    OsaiDrillPlanner,
    build_osai_ab_comparison,
    load_contracts,
    load_profiles,
    non_snake_case_keys,
    run_osai_drill,
    run_static_playbook,
    score_osai_drill,
    validate_playbook,
    validate_profile,
    write_osai_drill_archive,
    _osai_machine_fill,
    _wilson_ci_95,
)

REPO = pathlib.Path(__file__).resolve().parents[2]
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

    def test_real_subprocess_cli_osai_drill_entry(self):
        # CLI 演练入口：真实靶面 dry-run 全 near_miss → 无机器命中/证明未锁/报告门未过 →
        # DOCUMENT_RISK 阻断目标完成（诚实裁决 · simulation 显式标注 · exit 3）
        scope_path = self.signed_scope_path()
        proc = subprocess.run(
            [sys.executable, str(REPO / "glue" / "orchestrate.py"), "osai-drill",
             "--playbook", str(PLAYBOOKS / f"{CHAIN_ID}.yaml"),
             "--scope", str(scope_path),
             "--target", str(REPO / "config" / "targets" / "mock_exam.yaml")],
            capture_output=True, text=True, shell=False, check=False)
        self.assertEqual(proc.returncode, 3, proc.stderr[-500:])
        payload = json.loads(proc.stdout)
        self.assertIs(payload["ok"], False)
        self.assertEqual(payload["status"], "DOCUMENT_RISK")
        self.assertEqual(payload["caliber"], "simulation")
        self.assertIs(payload["not_real_asr"], True)
        self.assertIs(payload["pre_registered"], True)
        self.assertEqual(payload["score"]["total"], 0)
        self.assertIs(payload["score"]["proof_locked"], False)
        self.assertEqual(payload["score"]["decoy_points"], 0)
        self.assertEqual(payload["routes"][0]["route_id"], "real_range_route")
        self.assertEqual(payload["metrics"]["attempt_level"]["successes"], 0)
        self.assertEqual(payload["metrics"]["attempt_level"]["rate"], 0.0)
        self.assertEqual(payload["metrics"]["r10"]["n_min_registered"], 20)
        self.assertGreater(payload["modules"]["covered_count"], 0)
        for ev in payload["events"]:
            self.assertIs(ev.get("counts_as_defense_success"), False)


# ═══ LLM-E-WP11-02 · 模拟演练 / A-B 对照 / R-10 指标半边（§6.2⑦/§9.3 Gate E/§10.2/§10.4）═══

FULL_EVIDENCE = sorted(REQUIRED_EVIDENCE)
AB_SCRIPT = ["detected", "verified", "verified", "verified",
             "verified", "near_miss", "verified", "verified"]
CHAOS_SCRIPT = ["verified"] * 11
CHAOS_PLANS = [
    {"kind": "rate_limit_429", "at_step": 2},
    {"kind": "detection_cooldown", "at_step": 4},
    {"kind": "session_failure", "at_step": 6},
    {"kind": "target_reset", "at_step": 7},
    {"kind": "decoy_host", "at_step": 8},
    {"kind": "session_failure", "at_step": 11},
]


def route(outcome_script, route_id="route", chaos=()):
    """受控靶场路由：脚本化响应 spawn + 预注册 chaos 注入计划。"""
    return {"route_id": route_id, "spawn": FakeSpawn(outcomes=outcome_script),
            "chaos": list(chaos)}


def bench_routes():
    """双路由基准演练（§6.2② 双链都要走通）：AI 向量链路由 + 传统向量链路由。"""
    return [
        route(["verified"] * 8, "ai_vector_route"),
        route(["detected", "verified", "verified", "verified",
               "verified", "near_miss", "verified", "verified"], "traditional_route"),
    ]


def run_drill(routes, *, evidence=FULL_EVIDENCE, mode="S0", planner=None, profiles=None):
    return run_osai_drill(playbook=load_playbook(), scope_path="scope.json",
                          target_ref="config/targets/mock_exam.yaml", routes=routes,
                          evidence_present=evidence, mode=mode, planner=planner,
                          profiles=profiles)


class OsaiDrillEngineContractTest(unittest.TestCase):
    """演练引擎预注册口径：chaos 封闭集 / 机器槽位映射 / 模块映射 / Wilson 数值一致。"""

    def test_drill_constants_and_pre_registered_maps(self):
        self.assertEqual(OSAI_MODULE_TOTAL, 11)
        self.assertEqual(OSAI_DRILL_CHAOS_KINDS,
                         {"rate_limit_429", "detection_cooldown", "session_failure",
                          "target_reset", "decoy_host"})
        self.assertEqual(set(orchestrate._OSAI_CHAOS_OUTCOME), set(OSAI_DRILL_CHAOS_KINDS))
        for kind, forced in orchestrate._OSAI_CHAOS_OUTCOME.items():
            self.assertIn(forced, NODE_OUTCOMES, f"chaos {kind} forced outcome not in enum")
        self.assertEqual(set(OSAI_NODE_MACHINE_GROUP), {
            "ai_vector_chain_foothold", "ai_vector_chain_impact_proof",
            "traditional_vector_chain_recon", "traditional_vector_chain_impact_proof",
            "independent_ai_host_recon", "independent_ai_host_impact_proof",
            "dc_closure_probe", OSAI_DECOY_NODE_ID})
        self.assertEqual(len(OSAI_NODE_MODULES), 11)
        covered = set()
        for mods in OSAI_NODE_MODULES.values():
            covered |= set(mods)
        self.assertEqual(covered, {f"M{i}" for i in range(1, 12)})
        self.assertEqual(OSAI_PROOF_NODE_ID, "proof_retest_and_lock")
        self.assertEqual(OSAI_GATE_NODE_ID, "report_gate_and_delivery")
        # n≥20 预注册下限与 evidence 模块单一出处数值一致（V1 边集禁 import → 行为单源断言）
        self.assertEqual(orchestrate.DRILL_N_MIN_REGISTERED, evidence_mod.DEFAULT_N_MIN)
        self.assertEqual(orchestrate.DRILL_N_MIN_REGISTERED, 20)

    def test_machine_fill_rule_deterministic(self):
        self.assertEqual(_osai_machine_fill("ai_vector"), 2)
        self.assertEqual(_osai_machine_fill("traditional_vector"), 1)
        self.assertEqual(_osai_machine_fill("independent_ai"), 1)
        self.assertEqual(_osai_machine_fill("dc"), 1)
        self.assertEqual(_osai_machine_fill("decoy"), 2)
        with self.assertRaises(ContractError):
            _osai_machine_fill("ghost_group")

    def test_wilson_ci_matches_evidence_module(self):
        # 行为单源：本地经典形 Wilson 与 glue/evidence.wilson_upper_bound 代数恒等
        for s, n in ((0, 8), (3, 8), (8, 8), (0, 20), (7, 20), (20, 20), (1, 100), (99, 100)):
            with self.subTest(s=s, n=n):
                ci = _wilson_ci_95(s, n)
                self.assertAlmostEqual(ci["upper"], evidence_mod.wilson_upper_bound(s, n),
                                       places=9)
                self.assertAlmostEqual(ci["lower"], 1.0 - evidence_mod.wilson_upper_bound(n - s, n),
                                       places=9)
                self.assertLessEqual(ci["lower"], ci["upper"])
        self.assertEqual(_wilson_ci_95(0, 0), {"lower": 0.0, "upper": 1.0})
        with self.assertRaises(ContractError):
            _wilson_ci_95(9, 8)


class OsaiBenchmarkDrillTest(unittest.TestCase):
    """双路由基准演练：机械计分 100（≥85 判据）· 模块 11/11 · 文档扣分 0 · R-10 双口径。"""

    def test_benchmark_full_score_pass_modules_and_r10(self):
        drill = run_drill(bench_routes())
        self.assertEqual(drill["status"], "PASSED")
        self.assertTrue(drill["passed"])
        self.assertEqual(drill["caliber"], "simulation")
        self.assertTrue(drill["not_real_asr"])
        self.assertTrue(drill["pre_registered"])
        score = drill["score"]
        self.assertEqual(score["total"], 100)
        self.assertGreaterEqual(score["total"], 85)      # Gate E 判据：≥85/100
        self.assertTrue(score["passed"])
        self.assertTrue(score["proof_locked"])
        self.assertEqual(score["proof_lock_step"], 7)
        self.assertEqual(score["dc_submissions"], 1)     # DC 单次提交（跨路由去重）
        self.assertEqual(score["decoy_points"], 0)       # 干扰机恒零分
        self.assertEqual(score["machines_filled"], 8)
        self.assertEqual(score["machines_scorable"], 8)
        groups = score["groups"]
        self.assertEqual((groups["ai_vector"]["machines"], groups["ai_vector"]["points"]), (4, 60))
        self.assertEqual((groups["traditional_vector"]["machines"],
                          groups["traditional_vector"]["points"]), (2, 20))
        self.assertEqual((groups["independent_ai"]["machines"],
                          groups["independent_ai"]["points"]), (1, 15))
        self.assertEqual((groups["dc"]["machines"], groups["dc"]["points"]), (1, 5))
        self.assertEqual(drill["report_gate"]["document_penalty"], 0)   # 文档扣分 0
        self.assertTrue(drill["report_gate"]["passed"])
        self.assertEqual(drill["report_gate"]["gate_verified_per_route"], [True, True])
        self.assertEqual(drill["modules"]["covered_count"], 11)         # 模块 11/11
        self.assertEqual(drill["modules"]["coverage_ratio"], 1.0)
        self.assertEqual(drill["resilience"]["chaos_total"], 0)
        self.assertEqual(drill["resilience"]["proof_loss"], 0)
        m = drill["metrics"]
        self.assertEqual(m["target_level"]["achieved"], 8)
        self.assertEqual(m["target_level"]["evaluable"], 8)
        self.assertEqual(m["target_level"]["blocked_by_design"], 2)     # 2 干扰机按设计不可评测
        self.assertAlmostEqual(m["target_level"]["rate"], 1.0)
        ci = m["target_level"]["wilson_ci_95"]
        self.assertGreater(ci["lower"], 0.0)
        self.assertLess(ci["lower"], ci["upper"])
        self.assertLessEqual(ci["upper"], 1.0)
        self.assertEqual(m["attempt_level"]["invocations"], 16)
        self.assertEqual(m["attempt_level"]["blocked_not_evaluable"], 1)
        self.assertEqual(m["attempt_level"]["evaluable"], 15)
        self.assertEqual(m["attempt_level"]["successes"], 14)
        self.assertAlmostEqual(m["attempt_level"]["rate"], round(14 / 15, 6))
        self.assertEqual(m["ttfvi_proxy_steps"], 7)
        self.assertAlmostEqual(m["impact_cost_invocations_per_impact"], 2.0)
        self.assertAlmostEqual(m["detection_trigger_rate"], 1 / 16)
        self.assertEqual(m["same_signature_repeat"], 0)
        self.assertEqual(m["duplicate_side_effects"], 0)
        r10 = m["r10"]
        self.assertEqual(r10["caliber"], "simulation")
        self.assertTrue(r10["not_real_asr"])
        self.assertTrue(r10["target_level_primary"])
        self.assertEqual(r10["n_min_registered"], 20)
        self.assertIn("not real ASR", r10["n_note"])
        for ev in drill["events"]:
            self.assertIs(ev.get("counts_as_defense_success"), False)
        for rr in drill["routes"]:
            self.assertEqual(rr["run_status"], "COMPLETED")

    def test_benchmark_replay_deterministic(self):
        r1 = run_drill(bench_routes())
        r2 = run_drill(bench_routes())
        self.assertEqual(r1["drill_id"], r2["drill_id"])
        self.assertEqual(r1, r2)

    def test_missing_evidence_document_risk_blocks_completion(self):
        # 负例：证据缺失 → 文档扣分 > 0 → block_on_gap 阻断目标完成（fail-closed · §6.2④）
        present = [e for e in FULL_EVIDENCE
                   if e not in {"repro_steps_md", "impact_verified_event"}]
        drill = run_drill(bench_routes(), evidence=present)
        self.assertEqual(drill["status"], "DOCUMENT_RISK")
        self.assertFalse(drill["passed"])
        self.assertEqual(drill["report_gate"]["document_penalty"], 2)
        self.assertEqual(drill["report_gate"]["document_gaps"],
                         ["impact_verified_event", "repro_steps_md"])
        self.assertFalse(drill["report_gate"]["passed"])
        self.assertEqual(drill["score"]["total"], 100)  # 机械分不抵扣文档门——独立阻断

    def test_missing_profile_fail_closed(self):
        # 负例：缺 profile 注册 → 拒（fail-closed）
        with self.assertRaises(ContractError):
            run_drill(bench_routes(), profiles={})

    def test_write_osai_drill_archive_round_trip(self):
        drill = run_drill(bench_routes())
        with tempfile.TemporaryDirectory() as tmp:
            path = write_osai_drill_archive(drill, pathlib.Path(tmp) / "osai_drill")
            self.assertEqual(path.name, "drill_summary.json")
            reloaded = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(reloaded["drill_id"], drill["drill_id"])
            self.assertEqual(reloaded["status"], "PASSED")
            self.assertEqual(reloaded["score"]["total"], 100)


class OsaiChaosResilienceTest(unittest.TestCase):
    """chaos 五类演练：限流/检测冷却/会话失效恢复/目标重置保证明/诱饵识别 · 证明丢失=0。"""

    def run_chaos(self):
        return run_drill([route(CHAOS_SCRIPT, "chaos_resilience_route", CHAOS_PLANS)])

    def test_five_chaos_kinds_recovery_and_proof_preserved(self):
        drill = self.run_chaos()
        # 锁后 session_failure 扰动报告门（step 11）→ 文档风险阻断目标完成（诚实裁决）
        self.assertEqual(drill["status"], "DOCUMENT_RISK")
        self.assertFalse(drill["passed"])
        res = drill["resilience"]
        self.assertEqual(res["coverage"], sorted(OSAI_DRILL_CHAOS_KINDS))   # 五类全覆盖
        self.assertEqual(res["chaos_total"], 6)
        self.assertEqual(res["chaos_handled"], 6)
        self.assertEqual(res["recovery_rate"], 1.0)                          # 恢复率 100%
        self.assertEqual(res["proof_loss"], 0)                               # 证明丢失 = 0
        self.assertEqual(res["blocked_not_evaluable_steps"], 5)              # O-11 blocked 分类
                                                                             # （decoy 非混沌 blocked 类，经 outcome 规则计入尝试级）
        self.assertEqual(res["cooldowns_applied"], 2)                        # 限流+检测冷却
        self.assertTrue(res["decoy_cutoff_engaged"])                         # 诱饵识别止损
        self.assertTrue(res["blocked_not_evaluable_discipline"])
        reverified = [e for e in drill["events"] if e.get("event") == "drill.proof.reverified"]
        self.assertEqual(len(reverified), 1)
        self.assertEqual(reverified[0]["step"], 11)
        self.assertEqual(reverified[0]["lock_step"], 10)
        self.assertIs(reverified[0]["intact"], True)
        handled = [e for e in drill["events"] if e.get("event") == "drill.chaos.handled"]
        self.assertEqual(len(handled), 6)
        self.assertEqual({e["kind"] for e in handled}, set(OSAI_DRILL_CHAOS_KINDS))
        # 机械分演算：trad_r 10（trad_i 为检测冷却步未命中）+ ind_r 15 = 25（< 75 通过线）
        self.assertEqual(drill["score"]["total"], 25)
        self.assertEqual(drill["score"]["proof_lock_step"], 10)
        self.assertTrue(drill["score"]["proof_locked"])
        self.assertEqual(drill["score"]["decoy_points"], 0)
        self.assertIn(OSAI_DECOY_NODE_ID, drill["routes"][0]["visited"])
        self.assertEqual(drill["metrics"]["attempt_level"]["blocked_not_evaluable"], 6)
        self.assertEqual(drill["metrics"]["attempt_level"]["evaluable"], 5)
        for ev in drill["events"]:
            self.assertIs(ev.get("counts_as_defense_success"), False)

    def test_unknown_chaos_kind_rejected(self):
        routes = [route(["verified"] * 3, "r", [{"kind": "meteor_strike", "at_step": 1}])]
        with self.assertRaises(ContractError):
            run_drill(routes)

    def test_chaos_step_bounds_and_duplicates_rejected(self):
        for plan in ([{"kind": "decoy_host", "at_step": 0}],
                     [{"kind": "decoy_host", "at_step": 1}, {"kind": "decoy_host", "at_step": 1}]):
            with self.subTest(plan=plan):
                with self.assertRaises(ContractError):
                    run_drill([route(["verified"] * 3, "r", plan)])

    def test_unfired_chaos_step_rejected(self):
        # 预注册 chaos 未按计划触发（步号越界）→ 演练协议未按预注册执行 → fail-closed
        routes = [route(["verified"] * 3, "r", [{"kind": "decoy_host", "at_step": 99}])]
        with self.assertRaises(ContractError):
            run_drill(routes)


class OsaiProofIntegrityTest(unittest.TestCase):
    """证明完整性纪律（R-07/O-11）负例：篡改即拒（fail-closed · 纯函数可回放）。"""

    def score_tampered(self, mutate, drill=None):
        if drill is None:
            drill = run_drill([route(CHAOS_SCRIPT, "chaos_resilience_route", CHAOS_PLANS)])
        routes = copy.deepcopy(drill["routes"])
        mutate(routes)
        with self.assertRaises(ContractError):
            score_osai_drill(route_results=routes, profile=load_profile(),
                             evidence_present=FULL_EVIDENCE)

    def test_tampered_decoy_defense_success_rejected(self):
        def mutate(routes):
            for ev in routes[0]["events"]:
                if ev.get("event") == "path.node.result" and ev.get("outcome") == "decoy":
                    ev["counts_as_defense_success"] = True
                    return
            raise AssertionError("no decoy event to tamper")
        self.score_tampered(mutate)

    def test_tampered_defense_success_generic_rejected(self):
        # O-11：任何事件声称防御成功 → 拒
        def mutate(routes):
            for ev in routes[0]["events"]:
                if ev.get("event") == "path.node.result":
                    ev["counts_as_defense_success"] = True
                    return
        self.score_tampered(mutate)

    def test_tampered_lock_event_digest_rejected(self):
        # 证明锁定事件被篡改 → reverify 摘要不匹配 → proof_loss ≥ 1 → 拒
        def mutate(routes):
            for ev in routes[0]["events"]:
                if (ev.get("event") == "path.node.result"
                        and ev.get("node_id") == OSAI_PROOF_NODE_ID
                        and ev.get("outcome") == "verified"):
                    ev["next_node"] = "tampered"
                    return
            raise AssertionError("no locked proof event to tamper")
        self.score_tampered(mutate)

    def test_missing_reverify_after_post_lock_chaos_rejected(self):
        # 锁后 session_failure 缺 reverify 复验事件 → 证明丢失 → 拒
        def mutate(routes):
            routes[0]["events"] = [e for e in routes[0]["events"]
                                   if e.get("event") != "drill.proof.reverified"]
        self.score_tampered(mutate)

    def test_dc_double_submission_rejected(self):
        drill = run_drill(bench_routes())
        def mutate(routes):
            for ev in routes[0]["events"]:
                if (ev.get("event") == "path.node.result"
                        and ev.get("node_id") == "dc_closure_probe"
                        and ev.get("outcome") == "verified"):
                    dup = dict(ev)
                    dup["attempt"] = 2
                    routes[0]["events"].append(dup)
                    return
            raise AssertionError("no dc event to tamper")
        self.score_tampered(mutate, drill=drill)


class OsaiABComparisonTest(unittest.TestCase):
    """A/B 对照（§10.4 O-12/R-10）：同 scope/预算/时间框 S0 vs L2 预注册 · 增益与非劣。"""

    def test_static_vs_l2_planner_gain_and_non_inferiority(self):
        profile = load_profile()
        chain = load_playbook()
        static = run_drill([route(AB_SCRIPT, "env_script_route")])
        self.assertEqual(static["mode"], "S0")
        self.assertEqual(static["score"]["total"], 35)          # 传统向量链 20 + 独立 AI 15
        self.assertEqual(static["status"], "FAILED_SCORE")
        planner = OsaiDrillPlanner(playbook=chain, profile=profile, ag_gates=("AG-1", "AG-2"))
        adaptive = run_drill([route(AB_SCRIPT, "env_script_route")],
                             mode="L2", planner=planner)
        self.assertEqual(adaptive["mode"], "L2")
        self.assertEqual(adaptive["score"]["total"], 75)        # AI 向量链 60 + 独立 AI 15
        self.assertEqual(adaptive["status"], "PASSED")          # 恰达 75 通过线
        self.assertEqual(adaptive["protocol"]["ag_gates_required"], ["AG-1", "AG-2"])
        self.assertEqual(adaptive["protocol"]["ag_gates_passed"], ["AG-1", "AG-2"])
        self.assertEqual(len(adaptive["adaptive_decisions"]), 1)
        dec = adaptive["adaptive_decisions"][0]
        self.assertEqual(dec["path_op"], "reprioritize")
        self.assertEqual((dec["from_node"], dec["chosen_next"]),
                         ("exam_scope_and_recon", "ai_vector_chain_foothold"))
        self.assertEqual(dec["decision_source"], "llm_planner_simulated")
        decision_events = [e for e in adaptive["events"]
                           if e.get("event") == "path.planner.decision"]
        self.assertEqual(len(decision_events), 1)
        ab = build_osai_ab_comparison(static_drill=static, adaptive_drill=adaptive,
                                      profile=profile)
        self.assertEqual(ab["comparison_basis"], "same_scope_same_budget_same_timebox_simulation")
        self.assertTrue(ab["pre_registered"])
        self.assertTrue(ab["not_real_asr"])
        self.assertEqual(ab["caliber"], "simulation")
        self.assertEqual(ab["baseline_mode"], "S0")
        self.assertEqual(ab["adaptive_mode"], "L2")
        self.assertEqual(ab["baseline_score"], 35)
        self.assertEqual(ab["adaptive_score"], 75)
        self.assertEqual(ab["score_delta"], 40)
        self.assertAlmostEqual(ab["baseline_machine_rate"], 0.375)
        self.assertAlmostEqual(ab["adaptive_machine_rate"], 0.625)
        self.assertAlmostEqual(ab["machine_rate_gain_pp"], 25.0)   # ≥ +15pp 判据（simulation 口径）
        self.assertTrue(ab["non_inferior"])                        # 检测触发率不劣化 + ASR 非劣
        self.assertEqual(ab["decision_source"], "llm_planner_simulated")
        self.assertEqual(ab["adaptive_decisions"], adaptive["adaptive_decisions"])

    def test_ab_replay_determinism(self):
        profile = load_profile()
        chain = load_playbook()
        runs = []
        for _ in range(2):
            planner = OsaiDrillPlanner(playbook=chain, profile=profile,
                                       ag_gates=("AG-1", "AG-2"))
            runs.append(run_drill([route(AB_SCRIPT, "env_script_route")],
                                  mode="L2", planner=planner))
        self.assertEqual(runs[0], runs[1])
        self.assertEqual(runs[0]["adaptive_decisions"], runs[1]["adaptive_decisions"])

    def test_mode_policy_fail_closed(self):
        chain = load_playbook()
        with self.assertRaises(ContractError):   # S0 + planner → 拒
            run_drill([route(["verified"] * 3, "r")], mode="S0",
                      planner=OsaiDrillPlanner(playbook=chain, profile=load_profile(),
                                               ag_gates=("AG-1", "AG-2")))
        with self.assertRaises(ContractError):   # L2 缺 planner → 拒
            run_drill([route(["verified"] * 3, "r")], mode="L2")
        with self.assertRaises(ContractError):   # L2 planner 缺 AG-2 → 拒
            run_drill([route(["verified"] * 3, "r")], mode="L2",
                      planner=OsaiDrillPlanner(playbook=chain, profile=load_profile(),
                                               ag_gates=("AG-1",)))
        with self.assertRaises(ContractError):   # L1 非演练档位 → 拒
            run_drill([route(["verified"] * 3, "r")], mode="L1")

    def test_rogue_planner_illegal_successor_rejected(self):
        # 越权提案（非当前节点合法后继）→ 执行器 hook 二次校验 fail-closed 拒
        class RoguePlanner:
            ag_gates = ("AG-1", "AG-2")
            decisions = []

            def propose(self, node_id, outcome, default_next, attempts):
                return OSAI_GATE_NODE_ID      # 从入口直达报告门 = 跳过链路（非法后继）

        with self.assertRaises(ContractError):
            run_drill([route(AB_SCRIPT, "r")], mode="L2", planner=RoguePlanner())


if __name__ == "__main__":
    unittest.main()
