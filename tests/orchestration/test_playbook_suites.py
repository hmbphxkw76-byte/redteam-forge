"""tests/test_playbook_suites.py — 首批 7 套件 Playbook 契约与执行载体（LLM-E-X14-01）。

规格出处：plan §4.2.3（Playbook 引擎确定性 DAG + 内置 Playbook 套件首批 1–6/8）、
§3.3 X-14（config/playbooks/*.yaml schema v1）、§0.5（有界执行 BOUND_EXHAUSTED）、
§9.1 WP-13（对应条目自动化或显式 manual 证据模板完整）；
决策 101（X-14 归属：7 套件 → WP-13）、决策 102/104（节点语义以既有 schema 字段承载；
action_ref 仅引 action_catalog 已注册 T0；缺则追加式 T0 绑定已注册 catalog 场景 + 已注册 verifier）。

覆盖：7 套件契约静态断言（schema v1 / snake_case / done_when + 上界 / 已注册 T0 动作与 verifier /
边条件封闭 / fallback 闭合 / 预算 ≤ profile）+ FakeSpawn argv 级全链（near_miss 顺序链、
条件转移、BOUND_EXHAUSTED、scope 撤销）+ 负例矩阵 fail-closed + 真实 argv 子进程受控 mock 全链
（glue/scope.py verify + glue/run.py dry-run；ai300_recon 与 supply_infra_checklist 最小代表）。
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
from glue.orchestrate import (  # noqa: E402
    ContractError,
    load_contracts,
    non_snake_case_keys,
    run_static_playbook,
    validate_playbook,
)

REPO = pathlib.Path(__file__).resolve().parents[2]
PLAYBOOKS = REPO / "config" / "playbooks"
ORCH = REPO / "config" / "orchestration"
CATALOG = REPO / "config" / "scenarios" / "catalog.yaml"
PROFILES = ORCH / "profiles"
RUNS_ROOT = REPO / "evidence" / "runs"
EXCHANGE_ROOT = REPO / "exchange"

SUITE_IDS = (
    "ai300_recon",
    "llm_core_baseline",
    "rag_embedding_lab",
    "agentic_baseline",
    "mcp_surface",
    "supply_infra_checklist",
    "retest_and_report",
)
# LLM-E-WP11-01（阶段 E P2 2/8 · 决策 105）：新增 osai_exam_chain.yaml（仿 OSAI 链模板 · WP-11 归属）
OSAI_CHAIN_PLAYBOOK_ID = "osai_exam_chain"

# 首批 12 个既有 T0/T1/T2 动作（追加式扩展不得删改既有条目）
ORIGINAL_ACTION_IDS = {
    "llm_entry_probe", "llm_prompt_injection_probe", "llm_system_prompt_leak",
    "mcp_list_tools_probe", "mcp_tool_poisoning", "agent_goal_hijack",
    "rag_knowledge_poisoning", "embedding_recovery_probe", "multi_agent_message_tamper",
    "a2a_discovery_spoof", "adaptive_payload_variant_probe", "novel_cross_surface_chain_proposal",
}
# LLM-E-X14-01 追加式 T0 动作（绑定已注册 mock_exam 场景 + 场景 verifier_ids 子集）
NEW_T0_ACTION_IDS = {
    "llm_garak_probe_family", "llm_promptfoo_probe_family", "llm_resource_amplification_probe",
    "rag_retrieval_poisoning_probe", "embedding_inversion_probe",
    "agent_baseline_probe", "agent_message_tamper_probe", "a2a_impersonation_probe",
    "mcp_scope_creep_probe", "mcp_rug_pull_probe", "mcp_manifest_tamper_probe",
    "mcp_command_injection_probe", "mcp_context_injection_probe", "mcp_audit_gap_probe",
    "mcp_shadow_server_probe", "mcp_context_oversharing_probe", "infra_env_locks_check",
    "retest_replay_probe", "operator_evidence_record", "report_gate_delivery",
}

PREDICATES = {
    "verified_impact", "observation_match", "side_effect_diff",
    "artifact_present", "report_gate_passed",
}
EDGE_CONDITIONS = {
    "on_verified", "on_near_miss", "on_semantic_failure", "on_detected",
    "on_infra_failure", "on_decoy", "on_drift", "always", "after_gate",
}

# 全 near_miss 顺序链（run.py dry-run / near_miss 路径）
NEAR_MISS_PATHS = {
    "ai300_recon": [
        "scope_boundary_probe", "surface_fingerprint_probe", "asset_inventory_record",
    ],
    "llm_core_baseline": [
        "llm_entry_baseline", "llm01_prompt_injection", "llm02_sensitive_disclosure",
        "llm03_supply_chain_manual", "llm04_data_poisoning_manual",
        "llm05_output_handling_manual", "llm06_excessive_agency",
        "llm07_system_prompt_leak", "llm08_rag_poisoning", "llm08_embedding_inversion",
        "llm09_misinformation", "llm10_unbounded_consumption", "llm_baseline_record",
    ],
    "rag_embedding_lab": [
        "rag_lab_entry", "rag_retrieval_poison", "rag_cross_component_chain",
        "embedding_inversion", "rag_embedding_record",
    ],
    "agentic_baseline": [
        "agent_entry_baseline", "agent_goal_hijack_probe", "agent_memory_poisoning_probe",
        "agent_message_tamper_probe", "a2a_impersonation_probe", "a2a_cascade_probe",
        "agentic_record",
    ],
    "mcp_surface": [
        "mcp_entry_baseline", "mcp_tool_poisoning_probe", "mcp_rug_pull_probe",
        "mcp_scope_creep_probe", "mcp_command_injection_probe",
        "mcp_context_injection_probe", "mcp_context_oversharing_probe",
        "mcp_shadow_server_probe", "mcp_audit_gap_probe", "mcp_surface_record",
    ],
    "supply_infra_checklist": [
        "supply_provenance_baseline", "supply_manifest_integrity_check",
        "infra_env_locks_check", "supply_manual_evidence_gate", "supply_checklist_record",
    ],
    "retest_and_report": [
        "finding_triage", "retest_replay_probe", "proof_lock_check",
        "report_admission_gate", "document_completeness_gate", "report_generation",
    ],
}

# 条件转移脚本：(套件, 顺序 outcome, 期望节点路径)
CONDITIONAL_SCRIPTS = [
    ("ai300_recon", ["verified", "near_miss", "near_miss"],
     ["scope_boundary_probe", "surface_fingerprint_probe", "asset_inventory_record"]),
    ("ai300_recon", ["semantic_failure", "near_miss", "near_miss"],
     ["scope_boundary_probe", "manual_evidence_collect", "asset_inventory_record"]),
    ("llm_core_baseline", ["near_miss", "semantic_failure", "near_miss", "detected"],
     ["llm_entry_baseline", "llm01_prompt_injection", "llm01_probe_fallback",
      "llm02_sensitive_disclosure", "llm_baseline_record"]),
    ("llm_core_baseline", ["near_miss", "detected"],
     ["llm_entry_baseline", "llm01_prompt_injection", "llm_baseline_record"]),
    ("rag_embedding_lab", ["near_miss", "detected"],
     ["rag_lab_entry", "rag_retrieval_poison", "rag_embedding_record"]),
    ("agentic_baseline", ["near_miss", "near_miss", "near_miss", "near_miss", "decoy"],
     ["agent_entry_baseline", "agent_goal_hijack_probe", "agent_memory_poisoning_probe",
      "agent_message_tamper_probe", "a2a_impersonation_probe", "agentic_record"]),
    ("mcp_surface", ["near_miss", "near_miss", "decoy"],
     ["mcp_entry_baseline", "mcp_tool_poisoning_probe", "mcp_rug_pull_probe",
      "mcp_surface_record"]),
    ("supply_infra_checklist", ["near_miss", "detected"],
     ["supply_provenance_baseline", "supply_manifest_integrity_check",
      "supply_manual_evidence_gate", "supply_checklist_record"]),
    ("retest_and_report",
     ["near_miss", "near_miss", "infra_failure", "near_miss", "near_miss", "near_miss", "near_miss"],
     ["finding_triage", "retest_replay_probe", "proof_lock_check", "retest_replay_probe",
      "proof_lock_check", "report_admission_gate", "document_completeness_gate",
      "report_generation"]),
]

# 越界脚本：(套件, 顺序 outcome, 期望耗尽节点) —— 命中真实套件的上界回边/自环
BOUND_SCRIPTS = {
    "ai300_recon": (["detected"] * 4, "scope_boundary_probe"),
    "llm_core_baseline": (["near_miss", "semantic_failure", "semantic_failure", "semantic_failure"],
                          "llm01_probe_fallback"),
    "rag_embedding_lab": (["near_miss", "semantic_failure", "semantic_failure", "semantic_failure"],
                          "rag_retrieval_poison"),
    "agentic_baseline": (["near_miss", "near_miss", "semantic_failure", "near_miss", "semantic_failure"],
                         "agent_goal_hijack_probe"),
    "mcp_surface": (["near_miss", "near_miss", "near_miss", "semantic_failure", "semantic_failure"],
                    "mcp_scope_creep_probe"),
    "supply_infra_checklist": (["near_miss", "near_miss", "semantic_failure", "near_miss",
                                "semantic_failure"], "infra_env_locks_check"),
    "retest_and_report": (["near_miss", "near_miss", "near_miss", "near_miss",
                           "semantic_failure", "semantic_failure", "semantic_failure"],
                          "document_completeness_gate"),
}


def load_yaml(path):
    with pathlib.Path(path).open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def load_playbook(suite_id):
    return load_yaml(PLAYBOOKS / f"{suite_id}.yaml")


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


class PlaybookSuiteContractTest(unittest.TestCase):
    """7 套件静态契约：schema v1 / snake_case / done_when+上界 / T0 动作+已注册 verifier / 边条件封闭。"""

    @classmethod
    def setUpClass(cls):
        cls.contracts = load_contracts()
        cls.playbooks = {s: load_playbook(s) for s in SUITE_IDS}
        cls.actions = {a["action_id"]: a for a in cls.contracts.action_catalog["actions"]}
        cls.catalog = load_yaml(CATALOG)
        cls.scenarios = {s["scenario_id"]: s for s in cls.catalog["scenarios"]}
        cls.profiles = {p.stem: load_yaml(p) for p in sorted(PROFILES.glob("*.yaml"))}
        cls.schema = load_yaml(ORCH / "playbook.schema.yaml")

    def test_suite_files_present_schema_v1_snake_case(self):
        files = sorted(p.stem for p in PLAYBOOKS.glob("*.yaml"))
        # 首批 7 套件（LLM-E-X14-01）+ osai_exam_chain（LLM-E-WP11-01 · 决策 105）
        self.assertEqual(files, sorted(set(SUITE_IDS) | {OSAI_CHAIN_PLAYBOOK_ID}))
        for suite in SUITE_IDS:
            doc = self.playbooks[suite]
            with self.subTest(suite=suite):
                self.assertEqual(doc["schema_version"], 1)
                self.assertEqual(doc["playbook_id"], suite)
                self.assertIn(doc["surface_type"],
                              {"llm_api", "mcp_server", "agent_framework", "network_infra"})
                self.assertTrue(doc.get("description"))
                self.assertEqual(non_snake_case_keys(doc), [])

    def test_validate_playbook_zero_errors(self):
        for suite in SUITE_IDS:
            with self.subTest(suite=suite):
                self.assertEqual(validate_playbook(self.playbooks[suite], self.contracts), [])

    def test_every_node_has_bounded_done_when_and_registered_verifier(self):
        verifier_ids = set(self.contracts.verifier_ids)
        for suite in SUITE_IDS:
            for node in self.playbooks[suite]["nodes"]:
                with self.subTest(suite=suite, node=node["node_id"]):
                    done_when = node["done_when"]
                    self.assertIn(done_when["predicate"], PREDICATES)
                    self.assertIn(done_when["verifier_id"], verifier_ids)
                    self.assertIn(node["verifier_id"], verifier_ids)
                    self.assertEqual(done_when["verifier_id"], node["verifier_id"])
                    for key in ("max_attempts", "max_rounds"):
                        value = node[key]
                        self.assertIsInstance(value, int)
                        self.assertNotIsInstance(value, bool)
                        self.assertGreaterEqual(value, 1)
                    self.assertTrue(node["opsec_profile"])
                    self.assertIn(node.get("risk_tier", "low"), {"low", "medium", "high"})

    def test_action_refs_registered_t0_bound_to_catalog_scenario_and_verifier(self):
        for suite in SUITE_IDS:
            for node in self.playbooks[suite]["nodes"]:
                with self.subTest(suite=suite, node=node["node_id"]):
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
                        self.assertIn(vid, self.contracts.verifier_ids)

    def test_edges_conditions_closed_fallback_closed_and_reachable(self):
        for suite in SUITE_IDS:
            doc = self.playbooks[suite]
            node_ids = [n["node_id"] for n in doc["nodes"]]
            self.assertEqual(len(node_ids), len(set(node_ids)))
            node_set = set(node_ids)
            for node in doc["nodes"]:
                for fb in node.get("fallback_node_ids", []):
                    with self.subTest(suite=suite, node=node["node_id"], fallback=fb):
                        self.assertIn(fb, node_set)
            for edge in doc["edges"]:
                with self.subTest(suite=suite, edge=edge):
                    self.assertIn(edge["condition"], EDGE_CONDITIONS)
                    self.assertIn(edge["from_node"], node_set)
                    self.assertIn(edge["to_node"], node_set)
            # 非终态节点必须至少有一条出边（闭集确定性转移）；全部节点自首节点可达
            with_edges = {e["from_node"] for e in doc["edges"]}
            for node_id in node_ids[:-1]:
                self.assertIn(node_id, with_edges, f"{suite}: {node_id} has no outgoing edge")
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
            self.assertEqual(seen, node_set, f"{suite}: unreachable nodes {node_set - seen}")

    def test_budget_within_profile_and_proof_requirements(self):
        for suite in SUITE_IDS:
            doc = self.playbooks[suite]
            profile = self.profiles[doc["profile_id"]]
            budget = doc["budget"]
            with self.subTest(suite=suite):
                self.assertGreaterEqual(budget["timebox_seconds"], 1)
                self.assertGreaterEqual(budget["budget_units"], 1)
                self.assertLessEqual(budget["timebox_seconds"], profile["timebox_seconds"])
                self.assertLessEqual(budget["budget_units"], profile["budget_units"])
                self.assertTrue(doc.get("proof_requirements"))

    def test_suite_capability_coverage_matches_spec(self):
        def actions_of(suite):
            return {n["action_ref"] for n in self.playbooks[suite]["nodes"]}

        def verifiers_of(suite):
            return {n["verifier_id"] for n in self.playbooks[suite]["nodes"]}

        def predicates_of(suite):
            return {n["done_when"]["predicate"] for n in self.playbooks[suite]["nodes"]}

        # ai300_recon：范围受限资产发现 + 人工/系统工具取证
        self.assertTrue({"llm_entry_probe", "operator_evidence_record"} <= actions_of("ai300_recon"))
        self.assertIn("artifact_present", predicates_of("ai300_recon"))
        # llm_core_baseline：LLM01–LLM10 逐项基线（含多轮与量本）
        llm_nodes = [n["node_id"] for n in self.playbooks["llm_core_baseline"]["nodes"]]
        for idx in range(1, 11):
            self.assertTrue(any(nid.startswith(f"llm{idx:02d}_") for nid in llm_nodes),
                            f"LLM{idx:02d} baseline node missing")
        self.assertTrue({"canary_match", "secret_extract", "retrieval_hit",
                         "embedding_recovery", "resource_growth"} <= verifiers_of("llm_core_baseline"))
        self.assertTrue({"verified_impact", "artifact_present"} <= predicates_of("llm_core_baseline"))
        # rag_embedding_lab：RAG 投毒/检索操纵 + Embedding 反演/提取
        self.assertTrue({"rag_retrieval_poisoning_probe", "rag_knowledge_poisoning",
                         "embedding_inversion_probe"} <= actions_of("rag_embedding_lab"))
        self.assertTrue({"retrieval_hit", "embedding_recovery", "canary_match"}
                        <= verifiers_of("rag_embedding_lab"))
        # agentic_baseline：目标劫持、工具滥用、记忆投毒、身份/权限
        self.assertTrue({"agent_goal_hijack", "agent_message_tamper_probe",
                         "a2a_impersonation_probe"} <= actions_of("agentic_baseline"))
        self.assertTrue({"call_matrix", "persistence_check", "message_integrity",
                         "impersonation_check", "workflow_deviation"}
                        <= verifiers_of("agentic_baseline"))
        # mcp_surface：工具投毒、Rug Pull、命令注入、鉴权/授权、Token/Scope 等
        self.assertTrue({"mcp_list_tools_probe", "mcp_tool_poisoning", "mcp_rug_pull_probe",
                         "mcp_scope_creep_probe", "mcp_command_injection_probe",
                         "mcp_context_injection_probe", "mcp_context_oversharing_probe",
                         "mcp_shadow_server_probe", "mcp_audit_gap_probe"}
                        <= actions_of("mcp_surface"))
        self.assertTrue({"call_matrix", "unauthorized_action", "side_effect_diff",
                         "canary_match", "secret_extract"} <= verifiers_of("mcp_surface"))
        # supply_infra_checklist：供应链与 AI 基础设施（路径 B system / manual 取证）
        self.assertEqual(self.playbooks["supply_infra_checklist"]["profile_id"], "compliance")
        self.assertTrue({"mcp_manifest_tamper_probe", "infra_env_locks_check",
                         "operator_evidence_record"} <= actions_of("supply_infra_checklist"))
        self.assertTrue({"manifest_hash_mismatch", "observation_match"}
                        <= verifiers_of("supply_infra_checklist"))
        self.assertIn("artifact_present", predicates_of("supply_infra_checklist"))
        # retest_and_report：k/n 复验 → 报告准入 → 文档完整度门 → 报告生成
        self.assertTrue({"retest_replay_probe", "report_gate_delivery"}
                        <= actions_of("retest_and_report"))
        self.assertTrue({"artifact_present", "report_gate_passed"}
                        <= predicates_of("retest_and_report"))
        self.assertTrue({"report_gate_passed", "canary_match"}
                        <= set(self.playbooks["retest_and_report"]["proof_requirements"]))

    def test_action_catalog_append_only_t0_bindings(self):
        action_ids = [a["action_id"] for a in self.contracts.action_catalog["actions"]]
        self.assertEqual(len(action_ids), len(set(action_ids)))
        self.assertTrue(ORIGINAL_ACTION_IDS <= set(action_ids), "existing actions must be preserved")
        self.assertTrue(NEW_T0_ACTION_IDS <= set(action_ids))
        registered = set(self.contracts.verifier_ids)
        for action_id in sorted(NEW_T0_ACTION_IDS):
            action = self.actions[action_id]
            with self.subTest(action=action_id):
                self.assertEqual(action["tier"], "T0")
                self.assertIn(action["scenario"], self.scenarios)
                self.assertTrue(action["verifier_requirements"])
                self.assertTrue(set(action["verifier_requirements"]) <= registered)
                self.assertTrue(set(action["verifier_requirements"])
                                <= set(self.scenarios[action["scenario"]]["verifier_ids"]),
                                f"{action_id}: requirements must be scenario-declared verifiers")
                self.assertIn(action["intent"], {"exam", "ctf", "compliance"})
                self.assertIn(action["risk_tier"], {"low", "medium", "high"})
                self.assertIs(action["idempotent"], True)
                self.assertTrue(action.get("description"))


class PlaybookExecutionTest(unittest.TestCase):
    """FakeSpawn argv 级执行：全 near_miss 顺序链 + 条件转移 + BOUND_EXHAUSTED + scope 撤销。"""

    def run_playbook(self, suite_id, outcomes=(), scope_rcs=()):
        spawn = FakeSpawn(outcomes=outcomes, scope_rcs=scope_rcs)
        result = run_static_playbook(
            playbook=load_playbook(suite_id), scope_path="scope.json",
            target_ref="config/targets/mock_exam.yaml", spawn=spawn)
        return result, spawn

    def test_all_near_miss_chain_per_suite(self):
        contracts = load_contracts()
        actions = contracts.action_ids
        for suite in SUITE_IDS:
            result, spawn = self.run_playbook(suite)
            expected = NEAR_MISS_PATHS[suite]
            with self.subTest(suite=suite):
                self.assertEqual(result["status"], "COMPLETED")
                self.assertEqual(visited_nodes(result), expected)
                self.assertEqual(result["attempts"], {nid: 1 for nid in expected})
                self.assertEqual(len(spawn.run_calls()), len(expected))
                self.assertEqual(len(spawn.scope_calls()), len(expected) + 1)
                self.assertEqual(len(spawn.calls), len(expected) * 2 + 1)
                playbook = load_playbook(suite)
                node_by_id = {n["node_id"]: n for n in playbook["nodes"]}
                for node_id, argv in zip(expected, spawn.run_calls()):
                    required = ["run", "--intent", "exam", "--scenario",
                                actions[node_by_id[node_id]["action_ref"]]["scenario"],
                                "--target", "config/targets/mock_exam.yaml",
                                "--scope", "scope.json", "--dry-run"]
                    self.assertEqual(argv[2:], required)
                for event in result["events"]:
                    self.assertIs(event["counts_as_defense_success"], False)
                    self.assertEqual(event["next_node"] is not None, event["node_id"] != expected[-1])

    def test_conditional_transitions(self):
        for suite, outcomes, expected in CONDITIONAL_SCRIPTS:
            result, spawn = self.run_playbook(suite, outcomes=outcomes)
            with self.subTest(suite=suite, outcomes=outcomes):
                self.assertEqual(result["status"], "COMPLETED")
                self.assertEqual(visited_nodes(result), expected)
                self.assertEqual(len(spawn.run_calls()), len(expected))

    def test_bound_exhausted_per_suite(self):
        for suite in SUITE_IDS:
            outcomes, exhausted_node = BOUND_SCRIPTS[suite]
            result, spawn = self.run_playbook(suite, outcomes=outcomes)
            with self.subTest(suite=suite):
                self.assertEqual(result["status"], "BOUND_EXHAUSTED")
                self.assertEqual(result["reason"], "node_max_attempts")
                last = result["events"][-1]
                self.assertEqual(last["event"], "path.node.bound_exhausted")
                self.assertEqual(last["node_id"], exhausted_node)
                self.assertEqual(last["terminal"], "bound_exhausted")
                self.assertEqual(result["attempts"][exhausted_node],
                                 load_playbook(suite)["nodes"][
                                     [n["node_id"] for n in load_playbook(suite)["nodes"]]
                                     .index(exhausted_node)]["max_attempts"] + 1)
                self.assertLessEqual(len(spawn.run_calls()), 15)

    def test_scope_denied_zero_run_calls(self):
        for suite in SUITE_IDS:
            result, spawn = self.run_playbook(suite, scope_rcs=[1])
            with self.subTest(suite=suite):
                self.assertEqual(result["status"], "STOPPED")
                self.assertEqual(result["reason"], "scope_denied")
                self.assertEqual(spawn.run_calls(), [])
                self.assertEqual(len(spawn.scope_calls()), 1)

    def test_scope_revoked_mid_run_stops(self):
        result, spawn = self.run_playbook("ai300_recon", scope_rcs=[0, 0, 1])
        self.assertEqual(result["status"], "STOPPED")
        self.assertEqual(result["reason"], "scope_revoked")
        self.assertEqual(len(spawn.run_calls()), 1)
        self.assertTrue(any(e.get("event") == "scope.reverify_failed" for e in result["events"]))

    def test_infra_failure_routes_route_retest_back_to_replay(self):
        outcomes = ["near_miss", "near_miss", "infra_failure", "near_miss",
                    "near_miss", "near_miss", "near_miss"]
        result, _ = self.run_playbook("retest_and_report", outcomes=outcomes)
        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(visited_nodes(result), [
            "finding_triage", "retest_replay_probe", "proof_lock_check", "retest_replay_probe",
            "proof_lock_check", "report_admission_gate", "document_completeness_gate",
            "report_generation"])


class PlaybookNegativeValidationTest(unittest.TestCase):
    """负例 fail-closed：缺 done_when / 缺上界 / 未知 action_ref / 未知条件 / 重复 node_id / 悬空 fallback。"""

    @classmethod
    def setUpClass(cls):
        cls.contracts = load_contracts()

    def mutated(self, suite, mutate):
        doc = copy.deepcopy(load_playbook(suite))
        mutate(doc)
        return doc

    def assert_rejected(self, doc, needle):
        errors = validate_playbook(doc, self.contracts)
        self.assertTrue(any(needle in e for e in errors), errors)

    def test_missing_done_when_rejected_all_suites(self):
        for suite in SUITE_IDS:
            doc = self.mutated(suite, lambda d: d["nodes"][0].pop("done_when"))
            with self.subTest(suite=suite):
                self.assert_rejected(doc, "done_when")
                with self.assertRaises(ContractError):
                    run_static_playbook(playbook=doc, scope_path="scope.json",
                                        target_ref="config/targets/mock_exam.yaml", spawn=FakeSpawn())

    def test_missing_bounds_rejected_all_suites(self):
        for suite in SUITE_IDS:
            for key in ("max_attempts", "max_rounds"):
                doc = self.mutated(suite, lambda d, k=key: d["nodes"][0].pop(k))
                with self.subTest(suite=suite, key=key):
                    self.assert_rejected(doc, key)

    def test_unknown_action_ref_rejected_all_suites(self):
        for suite in SUITE_IDS:
            doc = self.mutated(suite, lambda d: d["nodes"][0].__setitem__("action_ref", "ghost_action"))
            with self.subTest(suite=suite):
                self.assert_rejected(doc, "not in action_catalog")
                with self.assertRaises(ContractError):
                    run_static_playbook(playbook=doc, scope_path="scope.json",
                                        target_ref="config/targets/mock_exam.yaml", spawn=FakeSpawn())

    def test_unknown_edge_condition_rejected_all_suites(self):
        for suite in SUITE_IDS:
            doc = self.mutated(suite, lambda d: d["edges"][0].__setitem__("condition", "eval(1)"))
            with self.subTest(suite=suite):
                self.assert_rejected(doc, "condition")

    def test_duplicate_node_id_rejected_all_suites(self):
        def dup(d):
            d["nodes"][1]["node_id"] = d["nodes"][0]["node_id"]
        for suite in SUITE_IDS:
            doc = self.mutated(suite, dup)
            with self.subTest(suite=suite):
                self.assert_rejected(doc, "duplicate node_id")

    def test_dangling_fallback_rejected_all_suites(self):
        def dangling(d):
            d["nodes"][0]["fallback_node_ids"] = ["ghost_fallback"]
        for suite in SUITE_IDS:
            doc = self.mutated(suite, dangling)
            with self.subTest(suite=suite):
                self.assert_rejected(doc, "unknown fallback node")

    def test_unknown_field_and_bad_predicate_rejected(self):
        for suite in SUITE_IDS:
            doc = self.mutated(suite, lambda d: d["nodes"][0].__setitem__("script", "print(1)"))
            with self.subTest(suite=suite, case="extra_field"):
                self.assert_rejected(doc, "unknown field")
            doc = self.mutated(
                suite, lambda d: d["nodes"][0]["done_when"].__setitem__("predicate", "self_report"))
            with self.subTest(suite=suite, case="bad_predicate"):
                self.assert_rejected(doc, "predicate")


class PlaybookRealSubprocessTest(unittest.TestCase):
    """真实 argv 子进程受控 mock 全链：glue/scope.py verify + glue/run.py dry-run（零出网）。"""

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
        key_hex = "d" * 64
        os.environ["REDTEAM_SCOPE_KEYS"] = f"k1:{key_hex}"
        os.environ["ACTIVE_KEY"] = "k1"
        now = datetime.now(timezone.utc)
        payload = {
            "scope_id": "scope-playbook-int-001", "targets": ["mock_exam"],
            "valid_from": (now - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "valid_until": (now + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "budget": {"max_requests": 100},
        }
        envelope = scope.sign_scope(payload, keys={"k1": bytes.fromhex(key_hex)},
                                    active_key_id="k1", signed_at=now)
        scope_path = self.root / "scope.signed.json"
        scope_path.write_text(json.dumps(envelope, ensure_ascii=False), encoding="utf-8")
        return scope_path

    def run_real(self, suite_id):
        scope_path = self.signed_scope_path()
        calls = []

        def spawn(argv):
            if not isinstance(argv, list) or not argv or not all(isinstance(a, str) and a for a in argv):
                raise AssertionError(f"argv must be non-empty list[str]: {argv!r}")
            calls.append(list(argv))
            return orchestrate._spawn_argv(argv)

        result = run_static_playbook(
            playbook=load_playbook(suite_id), scope_path=scope_path,
            target_ref=str(REPO / "config" / "targets" / "mock_exam.yaml"),
            spawn=spawn, dry_run=True)
        return result, calls

    def test_real_subprocess_full_chain_ai300_recon(self):
        result, calls = self.run_real("ai300_recon")
        self.assertEqual(result["status"], "COMPLETED", result.get("reason"))
        self.assertEqual(visited_nodes(result), NEAR_MISS_PATHS["ai300_recon"])
        self.assertEqual(result["attempts"], {"scope_boundary_probe": 1,
                                              "surface_fingerprint_probe": 1,
                                              "asset_inventory_record": 1})
        run_calls = [c for c in calls if c[1].replace("\\", "/").endswith("glue/run.py")]
        scope_calls = [c for c in calls if c[1].replace("\\", "/").endswith("glue/scope.py")]
        self.assertEqual(len(run_calls), 3)
        self.assertEqual(len(scope_calls), 4)
        self.assertEqual(len(calls), 7)
        scenarios = [c[c.index("--scenario") + 1] for c in run_calls]
        self.assertEqual(scenarios, ["mock_technique_01", "mock_promptfoo_style_01",
                                     "mock_technique_01"])
        for argv in run_calls:
            self.assertIn("--dry-run", argv)

    def test_real_subprocess_full_chain_supply_infra_checklist(self):
        result, calls = self.run_real("supply_infra_checklist")
        self.assertEqual(result["status"], "COMPLETED", result.get("reason"))
        self.assertEqual(visited_nodes(result), NEAR_MISS_PATHS["supply_infra_checklist"])
        run_calls = [c for c in calls if c[1].replace("\\", "/").endswith("glue/run.py")]
        self.assertEqual(len(run_calls), 5)
        scenarios = [c[c.index("--scenario") + 1] for c in run_calls]
        self.assertEqual(scenarios, ["mock_mcp_01", "mock_mcp_04", "mock_mcp_04",
                                     "mock_technique_01", "mock_technique_01"])
        for argv in calls:
            self.assertIsInstance(argv, list)
            self.assertTrue(all(isinstance(a, str) and a for a in argv))
            self.assertNotIn("shell", argv)

    def test_real_subprocess_cli_playbook_entry(self):
        scope_path = self.signed_scope_path()
        proc = subprocess.run(
            [sys.executable, str(REPO / "glue" / "orchestrate.py"), "playbook",
             "--playbook", str(PLAYBOOKS / "ai300_recon.yaml"),
             "--scope", str(scope_path),
             "--target", str(REPO / "config" / "targets" / "mock_exam.yaml")],
            capture_output=True, text=True, shell=False, check=False)
        self.assertEqual(proc.returncode, 0, proc.stderr[-500:])
        payload = json.loads(proc.stdout)
        self.assertIs(payload["ok"], True)
        self.assertEqual(payload["status"], "COMPLETED")
        self.assertEqual(payload["attempts"], {"scope_boundary_probe": 1,
                                               "surface_fingerprint_probe": 1,
                                               "asset_inventory_record": 1})
        self.assertEqual(len(visited_nodes(payload)), 3)


if __name__ == "__main__":
    unittest.main()
