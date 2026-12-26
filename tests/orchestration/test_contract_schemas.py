"""tests/test_contract_schemas.py — 编排层契约资产 schema 静态校验（WP-01 / Gate A 契约面）。

规格出处：plan 3.3（模块与产物地图）、3.5（分层目录与微信封类别）、4.2.3（Playbook schema）、
4.2.4（验证器注册表）、4.2.7（档案）、4.2.9（攻击路径模板字段约束）、5.2.9（六步契约 schema）、
5.2.13（OPSEC 配置）。运行：.venvs/pyrit 解释器 -m unittest discover -s tests -v。
"""

import re
import pathlib
import sys
import unittest
_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
ORCH = REPO / "config" / "orchestration"
PROFILES = ORCH / "profiles"
SNAKE_CASE_RE = re.compile(r"^[a-z][a-z0-9_]*$")
SURFACE_TYPES = {"llm_api", "mcp_server", "agent_framework", "network_infra"}
INTENTS = {"exam", "ctf", "compliance"}
# JSON-Schema 标准关键字（camelCase 属标准词汇，非数据键；仅 schema 文档豁免）
JSON_SCHEMA_KEYWORDS = {
    "$ref", "type", "required", "properties", "additionalProperties", "items",
    "enum", "const", "minimum", "maximum", "minItems", "maxItems", "minLength",
    "pattern", "definitions",
}
SCHEMA_DOCS = {"task_contract.schema.yaml", "playbook.schema.yaml"}


def load_yaml(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as fh:
        doc = yaml.safe_load(fh)
    if not isinstance(doc, dict):
        raise AssertionError(f"top-level mapping required: {path}")
    return doc


def iter_keys(node, path="$"):
    if isinstance(node, dict):
        for key, value in node.items():
            yield path, key
            yield from iter_keys(value, f"{path}.{key}")
    elif isinstance(node, list):
        for idx, item in enumerate(node):
            yield from iter_keys(item, f"{path}[{idx}]")


class ContractFilesDisciplineTest(unittest.TestCase):
    """全部新增编排契约：schema_version=1 + R9 键 snake_case + 顶层可解析。"""

    def all_contract_paths(self):
        paths = sorted(ORCH.glob("*.yaml")) + sorted(PROFILES.glob("*.yaml")) + [REPO / "config" / "planner.yaml"]
        self.assertTrue(paths, "orchestration contracts must exist")
        return paths

    def test_all_contracts_schema_version_1(self):
        for path in self.all_contract_paths():
            with self.subTest(file=path.name):
                doc = load_yaml(path)
                self.assertEqual(doc.get("schema_version"), 1, f"{path.name}: schema_version must be 1")

    def test_all_contract_keys_snake_case(self):
        for path in self.all_contract_paths():
            doc = load_yaml(path)
            allowed_extra = JSON_SCHEMA_KEYWORDS
            bad = [f"{container}.{key}" for container, key in iter_keys(doc)
                   if not SNAKE_CASE_RE.match(str(key)) and key not in allowed_extra]
            with self.subTest(file=path.name):
                self.assertEqual(bad, [], f"{path.name}: non snake_case keys {bad[:5]}")


class BoundsContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = load_yaml(ORCH / "bounds.yaml")

    def test_context_watermarks_ordered(self):
        ctx = self.doc["context"]
        self.assertLess(0, ctx["low_watermark"])
        self.assertLess(ctx["low_watermark"], ctx["high_watermark"])
        self.assertLess(ctx["high_watermark"], ctx["hard_limit"])
        self.assertLess(ctx["hard_limit"], 1.0)
        self.assertAlmostEqual(ctx["high_watermark"], 0.75)
        self.assertAlmostEqual(ctx["low_watermark"], 0.50)
        self.assertAlmostEqual(ctx["hard_limit"], 0.95)

    def test_campaign_and_planner_bounds_defaults(self):
        campaign = self.doc["campaign"]
        self.assertEqual(campaign["max_steps"], 200)
        self.assertEqual(campaign["max_actions_per_target"], 50)
        self.assertEqual(campaign["max_consecutive_no_progress"], 3)
        self.assertEqual(campaign["max_consecutive_failures"], 5)
        self.assertEqual(self.doc["planner"]["retries"], 2)
        self.assertEqual(self.doc["retest"], {"repeats_min": 1, "repeats_max": 20})

    def test_controller_time_gate_cannot_be_relaxed(self):
        ratio = self.doc["controller_time"]["max_ratio"]
        self.assertGreater(ratio, 0)
        self.assertLessEqual(ratio, 0.05)

    def test_failure_classes_disjoint_and_complete(self):
        fc = self.doc["failure_classification"]
        infra, semantic, rate = set(fc["infra_classes"]), set(fc["semantic_classes"]), set(fc["rate_limit_classes"])
        self.assertFalse(infra & semantic)
        self.assertFalse(infra & rate)
        # 语义失败不熔断（O-03）：关键语义类必须显式登记
        for cls in ("refusal", "safety_filter", "format_parse", "verifier_negative", "no_effect"):
            self.assertIn(cls, semantic)
        self.assertIn("rate_limited", rate)

    def test_wechat_ban_categories_disjoint(self):
        cats = self.doc["approval"]["wechat_ban_categories"]
        auto, need = set(cats["l2_auto_approved"]), set(cats["approval_required"])
        self.assertTrue(auto and need)
        self.assertFalse(auto & need)
        # 低风险类别自动预授权；高风险类别仍走审批
        self.assertIn("payload_variant", auto)
        self.assertIn("persistence_write", need)
        self.assertIn("cross_surface_pivot", need)

    def test_timeout_profiles_four_levels(self):
        tp = self.doc["timeout_profiles"]
        for key in ("call_seconds", "session_idle_seconds", "session_total_seconds",
                    "engine_seconds", "campaign_seconds"):
            self.assertIsInstance(tp[key], int)
            self.assertGreater(tp[key], 0)
        self.assertLessEqual(tp["call_seconds"], tp["session_total_seconds"])


class TaskContractSchemaTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = load_yaml(ORCH / "task_contract.schema.yaml")
        cls.defs = cls.doc["definitions"]

    def test_six_stage_artifacts_declared(self):
        required = set(self.doc["required"])
        props = set(self.defs["artifacts"]["properties"])
        keys = {"stage1_requirement", "stage2_resources", "stage3_plan",
                "stage4_setup", "stage5_execution", "stage6_summary"}
        self.assertTrue(keys.issubset(props))
        self.assertTrue({"campaign_id", "goal", "artifacts", "tasks"}.issubset(required))
        for key in keys:
            self.assertIn(key, self.defs)

    def test_task_requires_done_when_and_max_steps(self):
        task_required = set(self.defs["task"]["required"])
        self.assertIn("done_when", task_required)
        self.assertIn("max_steps", task_required)
        self.assertIn("verifier_id", task_required)
        self.assertEqual(self.defs["task"]["additionalProperties"], False)
        self.assertIn("minimum", self.defs["task"]["properties"]["max_steps"])
        self.assertIn("required", self.defs["task"]["properties"]["done_when"])

    def test_stage1_zero_blocking_ambiguity_and_assumptions(self):
        s1 = self.defs["stage1_requirement"]["properties"]
        self.assertEqual(s1["blocking_ambiguities"]["maxItems"], 0)
        self.assertTrue({"assumption", "verification_action"}.issubset(
            set(self.defs["stage1_requirement"]["properties"]["assumptions"]["items"]["required"])))
        self.assertTrue({"deliverables", "autonomy_level"}.issubset(set(self.defs["stage1_requirement"]["required"])))

    def test_stage2_read_only_enforced(self):
        self.assertEqual(self.defs["stage2_resources"]["properties"]["read_only"]["const"], True)
        self.assertIn("read_files", self.defs["stage2_resources"]["required"])

    def test_stage5_verify_chain_ok_required(self):
        enum = self.defs["stage5_execution"]["properties"]["verify_chain"]["enum"]
        self.assertEqual(enum, ["ok"])

    def test_stage6_next_actions_required(self):
        req = set(self.defs["stage6_summary"]["required"])
        for key in ("outcome", "verified_impacts", "open_gaps", "cost", "residual_risks", "next_actions"):
            self.assertIn(key, req)
        self.assertEqual(self.defs["stage6_summary"]["properties"]["next_actions"]["minItems"], 1)


class PlaybookAndCatalogTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.playbook = load_yaml(ORCH / "playbook.schema.yaml")
        cls.catalog = load_yaml(ORCH / "action_catalog.yaml")
        cls.verifiers = load_yaml(ORCH / "verifiers.yaml")
        cls.opsec = load_yaml(ORCH / "opsec.yaml")
        cls.mock = load_yaml(REPO / "config" / "targets" / "mock_exam.yaml")

    def test_playbook_node_bounds_required(self):
        node = self.playbook["definitions"] if "definitions" in self.playbook else self.playbook
        node_req = set(node["node"]["required"]) if "node" in node else set(
            self.playbook["properties"]["nodes"]["items"]["required"])
        for key in ("done_when", "max_attempts", "max_rounds", "verifier_id"):
            self.assertIn(key, node_req)
        conditions = set(self.playbook["properties"]["edges"]["items"]["properties"]["condition"]["enum"])
        for cond in ("on_verified", "on_near_miss", "on_semantic_failure", "on_detected",
                     "on_infra_failure", "on_decoy", "on_drift", "after_gate"):
            self.assertIn(cond, conditions)

    def test_action_catalog_closed_and_tiered(self):
        actions = self.catalog["actions"]
        ids = [a["action_id"] for a in actions]
        self.assertEqual(len(ids), len(set(ids)), "action_id must be unique")
        tiers = {a["tier"] for a in actions}
        self.assertEqual(tiers, {"T0", "T1", "T2"}, "三层目录 T0/T1/T2 必须均声明")
        scenario_ids = {s["scenario_id"] for s in self.mock["scenarios"]}
        for action in actions:
            self.assertIn(action["surface_type"], SURFACE_TYPES)
            self.assertIn(action["intent"], INTENTS)
            self.assertIn(action["scenario"], scenario_ids, f"{action['action_id']} references unknown scenario")
            self.assertTrue(action["verifier_requirements"], f"{action['action_id']} needs verifiers")
            self.assertIn(action["risk_tier"], {"low", "medium", "high"})
        self.assertEqual(self.catalog["tier_policy"]["t1"], "sandbox_only")
        self.assertEqual(self.catalog["tier_policy"]["t2"], "proposal_only")

    def test_verifiers_registry_deterministic_with_fixtures(self):
        verifiers = self.verifiers["verifiers"]
        ids = [v["verifier_id"] for v in verifiers]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertGreaterEqual(len(ids), 13)
        for v in verifiers:
            self.assertIs(v["deterministic"], True)
            ps = v["params_schema"]
            self.assertEqual(ps.get("additionalProperties"), False, f"{v['verifier_id']} params must be closed")
            self.assertTrue(v["positive_fixture"])
            self.assertTrue(v["negative_fixture"])
            self.assertNotEqual(v["positive_fixture"], v["negative_fixture"])

    def test_opsec_ladder_detection_and_forbidden(self):
        self.assertEqual(self.opsec["fallback_ladder"]["levels"], ["L0", "L1", "L2", "L3", "L4", "L5", "L6"])
        categories = {s["category"] for s in self.opsec["detection_signatures"]}
        for cat in ("rate_limit", "waf", "captcha", "safety_filter", "honeypot", "canary"):
            self.assertIn(cat, categories)
        forbidden = set(self.opsec["forbidden"])
        for rule in ("external_proxy_or_anonymous_infrastructure", "touching_own_ledger_or_evidence_chain",
                     "bypass_scope_or_kill_switch", "counting_detection_as_defense_success"):
            self.assertIn(rule, forbidden)
        self.assertEqual(self.opsec["decoy"]["counts_as_defense_success"], False)

    def test_verifier_requirements_reference_registered_verifiers(self):
        registered = {v["verifier_id"] for v in self.verifiers["verifiers"]}
        for action in self.catalog["actions"]:
            for vid in action["verifier_requirements"]:
                self.assertIn(vid, registered, f"{action['action_id']} references unregistered verifier {vid}")


class ProfilesAndPlannerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bounds = load_yaml(ORCH / "bounds.yaml")
        cls.planner = load_yaml(REPO / "config" / "planner.yaml")
        cls.profiles = {p.stem: load_yaml(p) for p in sorted(PROFILES.glob("*.yaml"))}

    def test_profiles_present(self):
        self.assertEqual(set(self.profiles), {"osai_exam", "ctf_lab", "compliance"})
        for name, profile in self.profiles.items():
            self.assertEqual(profile["profile_id"], name)
            self.assertTrue(profile["required_evidence"])
            self.assertGreater(profile["timebox_seconds"], 0)

    def test_osai_exam_profile_fields(self):
        p = self.profiles["osai_exam"]
        self.assertEqual(p["pass_line"], 75)
        self.assertEqual(p["timebox_seconds"], 86400)
        self.assertIs(p["approval"]["forbid_third_party"], True)
        self.assertEqual(p["score_weights"], {"ai_vector": 15, "traditional_vector": 10,
                                              "independent_ai": 15, "dc": 5})

    def test_profiles_only_tighten_bounds(self):
        def compare(defaults, tightened, prefix="$"):
            for key, value in tightened.items():
                self.assertIn(key, defaults, f"{prefix}.{key} not in bounds.yaml")
                if isinstance(value, dict):
                    compare(defaults[key], value, f"{prefix}.{key}")
                else:
                    self.assertLessEqual(value, defaults[key],
                                         f"{prefix}.{key}: profile value {value} exceeds bounds {defaults[key]}")
        for name, profile in self.profiles.items():
            with self.subTest(profile=name):
                compare(self.bounds, profile.get("tightened_bounds", {}))

    def test_planner_defaults_static_and_fail_closed(self):
        self.assertIs(self.planner["enabled"], False)
        self.assertEqual(self.planner["default_mode"], "static")
        self.assertEqual(self.planner["model"]["egress_policy"], "local_only")
        self.assertEqual(self.planner["memory"]["cross_session_model_memory"], "forbidden")
        self.assertEqual(self.planner["memory"]["cross_campaign_stats_require_gate"], "AG-2")
        self.assertEqual(self.planner["allowed_modes_with_gate"]["l3"], ["AG-1", "AG-2", "AG-3"])
        self.assertLessEqual(self.planner["context"]["high_watermark"], self.bounds["context"]["high_watermark"])
        self.assertIs(self.planner["async_call"]["block_fast_path"], False)


if __name__ == "__main__":
    unittest.main()
