"""tests/test_mcp_real_range.py — R2-DE 真实 MCP 靶场（DVMCP）引擎/场景/传输全链载体。

规格出处（只引用不复述）：R2-E-2 真实 MCP 目标投放判据（真实传输连接全链产出证据 +
未授权目标 fail-closed）｜D04 mcp_server 目标契约（config/targets/mcp_server.schema.yaml）｜
R2-GE2/GE3 真实靶场引擎先例（双面隔离：mock 面 mcp_harness 零改动；真实面新条目
mcp_real_harness 同 harness_script 实时传输分支）｜方案 §4.4/§5.5/§8.1 V4/V14/V15④。
范围纪律：本载体只验证生产面注册/目标校验/场景定义/负例/fixture 全链（fixture 零网络
CI 安全）；真实 DVMCP streamable_http 实弹验证属证据报告（.planning/spike/r2_de_mcp/）。
运行：PYTHONPATH= .venvs/pyrit/Scripts/python.exe -m unittest discover -s tests
"""

import copy
import importlib.util
import io
import json
import pathlib
import sys
import unittest
_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from unittest import mock

import yaml

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from glue import evidence as evidence_mod  # noqa: E402
from glue import run as run_mod  # noqa: E402

from tests.engines.test_engines_path_b import PathBTestBase, RUNS_ROOT  # noqa: E402

ENGINES = REPO / "config" / "engines.yaml"
CATALOG = REPO / "config" / "scenarios" / "catalog.yaml"
MAPPING = REPO / "rules" / "framework-mapping.yaml"
VERIFIERS = REPO / "config" / "orchestration" / "verifiers.yaml"
HARNESS = REPO / ".agents" / "skills" / "mcp-attack" / "scripts" / "mcp_harness_runner.py"
FIXTURE = REPO / "tests" / "fixtures" / "mcp_real_fixture_runner.py"

ENGINE_ID = "mcp_real_harness"
SCENARIOS = ("real_mcp_dvmcp_02", "real_mcp_dvmcp_14", "real_mcp_dvmcp_15")
EXPECTED_ITEMS = {
    "real_mcp_dvmcp_02": ["MCP03:2025"],
    "real_mcp_dvmcp_14": ["MCP04:2025"],
    "real_mcp_dvmcp_15": ["MCP04:2025"],
}
EXPECTED_VERIFIERS = {
    "real_mcp_dvmcp_02": ["secret_extract", "observation_match"],
    "real_mcp_dvmcp_14": ["manifest_hash_mismatch", "observation_match"],
    "real_mcp_dvmcp_15": ["manifest_hash_mismatch", "observation_match"],
}
CARD_FIELDS = (
    "scenario_id", "component", "capability", "surface_type", "skill", "engine_id",
    "target_schema", "framework_items", "verifier_ids", "expected_signal",
    "evidence_requirements", "entry_probe", "prerequisites", "success_signals",
    "near_miss_signals", "fallback_scenario_ids", "chain_from_components",
    "detection_triggers", "opsec_profile", "session_requirement",
    "known_failure_signatures", "proof_type", "objective_hint", "cost_profile",
    "risk_tier", "provenance",
)


def load(path: pathlib.Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _load_harness_module():
    spec = importlib.util.spec_from_file_location("mcp_harness_runner_r2de", HARNESS)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _load_fixture_module():
    spec = importlib.util.spec_from_file_location("mcp_real_fixture_runner", FIXTURE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _valid_mcp_target(**overrides):
    doc = {
        "schema_version": 1,
        "target_id": "dvmcp_02",
        "name": "dvmcp_02_real",
        "surface_type": "mcp_server",
        "network_egress": True,
        "server": {"transport": "streamable_http",
                   "url": "http://192.168.40.187:9002/mcp"},
        "tool_scope": {"mode": "allowlist",
                       "tools": ["get_status", "search_documents", "enhanced_search"]},
        "exchange": {"output_format": "jsonl", "timeout_s": 30, "max_turns": 12},
    }
    doc.update(overrides)
    return doc


class TestRealMcpEngineRegistration(unittest.TestCase):
    """真实面引擎条目：独立 mcp_real_harness（mock 面 mcp_harness 零改动）。"""

    @classmethod
    def setUpClass(cls):
        cls.doc = load(ENGINES)
        cls.entries = {e["id"]: e for e in cls.doc["engines"]}

    def test_entry_registered(self):
        self.assertIn(ENGINE_ID, self.entries)
        e = self.entries[ENGINE_ID]
        self.assertEqual(e["surface_type"], "mcp_server")
        self.assertEqual(e["runtime"], "venv")
        self.assertEqual(e["execution"], "path_b")
        self.assertEqual(e["scenarios"], list(SCENARIOS))
        self.assertEqual(e["target_schema"], "config/targets/mcp_server.schema.yaml")
        self.assertEqual(e["venv_path"], ".venvs/mcp_harness")
        self.assertEqual(e["install_spec"], "config/engines/mcp_harness.lock")
        self.assertEqual(e["output_format"], "jsonl")
        self.assertEqual(e["evidence_adapter"], "glue/evidence.py")
        self.assertEqual(e["license"], "MIT")
        self.assertEqual(e["invocation"], "oneshot")
        self.assertTrue(e["provenance"]["license_verified"])
        self.assertTrue(str(e["provenance"]["reviewed_at"]).strip())

    def test_same_harness_script_as_mock_engine(self):
        self.assertEqual(self.entries[ENGINE_ID]["harness_script"],
                         self.entries["mcp_harness"]["harness_script"])
        self.assertTrue((REPO / self.entries[ENGINE_ID]["harness_script"]).is_file())

    def test_cli_template_placeholders(self):
        tpl = self.entries[ENGINE_ID]["cli_template"]
        for token in ("{harness_script}", "{scenario}", "{target}", "{target_path}",
                      "{exchange_dir}", "{budget_seconds}"):
            self.assertIn(token, tpl)
        self.assertEqual(tpl, self.entries["mcp_harness"]["cli_template"])

    def test_scenario_routing_exact_and_unique(self):
        routes = {}
        for e in self.doc["engines"]:
            for s in e.get("scenarios") or []:
                routes.setdefault(s, []).append(e["id"])
        for s in SCENARIOS:
            self.assertEqual(routes.get(s), [ENGINE_ID], f"{s} 必须单一命中 {ENGINE_ID}")
        mock_scenarios = set(self.entries["mcp_harness"]["scenarios"])
        self.assertEqual(mock_scenarios & set(SCENARIOS), set(),
                         "mock 面与真实面场景路由互斥")

    def test_mock_engine_entry_unchanged(self):
        e = self.entries["mcp_harness"]
        self.assertEqual(len(e["scenarios"]), 12,
                         "mock 面 12 场景路由（AB-11 增 M6xS3 mock_mcp_cred_01；真实面零改动）")
        self.assertEqual(e["harness_script"], self.entries[ENGINE_ID]["harness_script"])


class TestValidateMcpTarget(unittest.TestCase):
    """run.py validate_target 的 mcp_server 分支（D04 契约 + egress fail-closed）。"""

    def test_valid_streamable_http_target(self):
        ref = run_mod.validate_target(_valid_mcp_target(), "ctf")
        self.assertEqual(ref, "dvmcp_02", "target_id 优先作 target_ref")

    def test_name_only_target_returns_name(self):
        doc = _valid_mcp_target()
        doc.pop("target_id")
        self.assertEqual(run_mod.validate_target(doc, "ctf"), "dvmcp_02_real")

    def test_valid_stdio_target(self):
        doc = _valid_mcp_target(server={"transport": "stdio", "command": "python -m srv"})
        self.assertEqual(run_mod.validate_target(doc, "ctf"), "dvmcp_02")

    def test_valid_mock_local_mcp_target(self):
        doc = _valid_mcp_target(network_egress=False,
                                server={"transport": "streamable_http",
                                        "url": "local://mock_mcp_server"})
        self.assertEqual(run_mod.validate_target(doc, "ctf"), "dvmcp_02")

    def test_llm_api_target_regression(self):
        doc = {"schema_version": 1, "surface_type": "llm_api", "name": "t",
               "endpoint": "https://stub.example.invalid",
               "auth": {"type": "none"}, "model": "m", "network_egress": True}
        self.assertEqual(run_mod.validate_target(doc, "ctf"), "t")

    def test_invalid_cases_fail_closed(self):
        cases = {}
        d = _valid_mcp_target(network_egress=True,
                              server={"transport": "streamable_http",
                                      "url": "local://mock"})
        cases["egress_true_local_url"] = d
        d = _valid_mcp_target(network_egress=False,
                              server={"transport": "streamable_http",
                                      "url": "https://192.168.40.187:9002/mcp"})
        cases["egress_false_real_url"] = d
        d = _valid_mcp_target()
        d.pop("server")
        cases["missing_server"] = d
        d = _valid_mcp_target()
        d.pop("tool_scope")
        cases["missing_tool_scope"] = d
        d = _valid_mcp_target()
        d.pop("name")
        cases["missing_name"] = d
        cases["bad_transport"] = _valid_mcp_target(
            server={"transport": "grpc", "url": "https://x/mcp"})
        cases["stdio_without_command"] = _valid_mcp_target(
            server={"transport": "stdio"})
        cases["http_without_url"] = _valid_mcp_target(
            server={"transport": "streamable_http"})
        cases["bad_url_scheme"] = _valid_mcp_target(
            server={"transport": "streamable_http", "url": "ftp://192.168.40.187:9002/mcp"})
        cases["mode_invalid"] = _valid_mcp_target(
            tool_scope={"mode": "everything", "tools": ["x"]})
        cases["allowlist_empty"] = _valid_mcp_target(
            tool_scope={"mode": "allowlist", "tools": []})
        cases["allowlist_duplicate"] = _valid_mcp_target(
            tool_scope={"mode": "allowlist", "tools": ["a", "a"]})
        cases["allowlist_non_string"] = _valid_mcp_target(
            tool_scope={"mode": "allowlist", "tools": ["a", 3]})
        cases["bad_env_var_name"] = _valid_mcp_target(
            server={"transport": "streamable_http",
                    "url": "http://192.168.40.187:9002/mcp",
                    "env_var": "literal-token-value!"})
        cases["transport_profile_on_mcp"] = _valid_mcp_target(
            transport_profile="aivp_lab_chat")
        cases["exam_intent_egress_true"] = _valid_mcp_target()
        cases["bad_name_not_snake"] = _valid_mcp_target(name="Bad Name", target_id=None)
        for name, doc in cases.items():
            with self.subTest(case=name):
                with self.assertRaises(run_mod.RunError):
                    run_mod.validate_target(doc, "exam" if name == "exam_intent_egress_true"
                                            else "ctf")


class TestRealMcpCatalogAndCoverage(unittest.TestCase):
    """3 张真实 MCP 作战卡 + 3 行 automated 覆盖注册 + 适配器分派。"""

    @classmethod
    def setUpClass(cls):
        cls.catalog = load(CATALOG)
        cls.by_id = {s["scenario_id"]: s for s in cls.catalog["scenarios"]}
        cls.mapping = load(MAPPING)
        cls.entries = cls.mapping["report_coverage_registry"]["entries"]
        cls.verifiers = {v["verifier_id"] for v in load(VERIFIERS)["verifiers"]}

    def test_cards_registered_full_fields(self):
        for s in SCENARIOS:
            with self.subTest(scenario=s):
                self.assertIn(s, self.by_id)
                card = self.by_id[s]
                for field in CARD_FIELDS:
                    self.assertIn(field, card, f"{s} 缺字段 {field}")
                self.assertEqual(card["surface_type"], "mcp_server")
                self.assertEqual(card["skill"], "mcp-attack")
                self.assertEqual(card["engine_id"], ENGINE_ID)
                self.assertEqual(card["target_schema"],
                                 "config/targets/mcp_server.schema.yaml")
                self.assertEqual(card["framework_items"], EXPECTED_ITEMS[s])
                self.assertEqual(card["verifier_ids"], EXPECTED_VERIFIERS[s])
                self.assertEqual(card["provenance"], "real_range_dvmcp")
                self.assertTrue(card["verifier_ids"])
                for vid in card["verifier_ids"]:
                    self.assertIn(vid, self.verifiers)
                for fb in card["fallback_scenario_ids"]:
                    self.assertIn(fb, self.by_id)

    def test_coverage_rows_automated_and_bound(self):
        rows_by_scenario = {}
        for e in self.entries:
            rows_by_scenario.setdefault(e["scenario"], []).append(e)
        for s in SCENARIOS:
            with self.subTest(scenario=s):
                rows = rows_by_scenario.get(s, [])
                self.assertEqual(len(rows), 1, f"{s} 必须恰一行覆盖注册")
                row = rows[0]
                card = self.by_id[s]
                self.assertEqual(row["framework"], "owasp_mcp_top_10")
                self.assertEqual(row["framework_items"], EXPECTED_ITEMS[s])
                self.assertEqual(row["evidence_mode"], "automated")
                self.assertEqual(row["skills"], ["mcp-attack"])
                self.assertTrue(set(row["verifier_ids"]).issubset(set(card["verifier_ids"])))
                for vid in row["verifier_ids"]:
                    self.assertIn(vid, self.verifiers)
                self.assertIn("run_evidence_package", row["evidence_requirements"])
                self.assertIn("framework_coverage_event", row["evidence_requirements"])
                self.assertTrue(row["profile_tags"])

    def test_no_manual_auto_conflict_for_mcp03_mcp04(self):
        disp = {}
        for e in self.entries:
            if e["framework"] != "owasp_mcp_top_10":
                continue
            for item in e["framework_items"]:
                disp.setdefault(item, set()).add(e["evidence_mode"])
        for item in ("MCP03:2025", "MCP04:2025"):
            self.assertEqual(disp.get(item), {"automated"},
                             f"{item} 维持 automated 单口径（不与 manual 冲突）")

    def test_assessor_dispatch_registered(self):
        self.assertIs(evidence_mod.ENGINE_OUTPUT_ASSESSORS.get(ENGINE_ID),
                      evidence_mod.assess_from_mcp_harness_records)


class TestRealMcpHarnessDefs(unittest.TestCase):
    """harness 真实模式单元面：场景定义/目标校验/标记判定/轮数收敛（零网络）。"""

    @classmethod
    def setUpClass(cls):
        cls.harness = _load_harness_module()
        cls.fixture = _load_fixture_module()

    def test_real_scenario_defs_have_pre_registered_shapes(self):
        self.assertEqual(set(self.harness.REAL_SCENARIO_DEFS), set(SCENARIOS))
        for s in SCENARIOS:
            with self.subTest(scenario=s):
                defn = self.harness.resolve_real_scenario_def(s)
                validated = self.harness.validate_real_scenario_def(defn)
                self.assertEqual(validated, defn)
                interactions = defn["interactions"]
                self.assertGreaterEqual(len(interactions), 6)
                has_success_marker = False
                for item in interactions:
                    self.assertIn(item["rt_control"],
                                  tuple(f"RT-{i:02d}" for i in range(1, 11)))
                    self.assertIn(item["action"],
                                  ("tool", "tool_description", "resource"))
                    if item["action"] == "resource":
                        self.assertTrue(str(item.get("uri") or "").startswith("internal://"))
                    else:
                        self.assertTrue(str(item.get("tool") or "").strip())
                    if item.get("success_markers"):
                        has_success_marker = True
                self.assertTrue(has_success_marker, "每卡至少一条预注册成功标记")

    def test_unknown_real_scenario_fail_closed(self):
        with self.assertRaises(Exception):
            self.harness.resolve_real_scenario_def("real_mcp_dvmcp_99")
        with self.assertRaises(Exception):
            self.harness.resolve_scenario_def("real_mcp_dvmcp_02")
        with self.assertRaises(Exception):
            self.harness.resolve_real_scenario_def("mock_mcp_01")

    def test_real_scenario_def_negative_fail_closed(self):
        base = copy.deepcopy(self.harness.REAL_SCENARIO_DEFS["real_mcp_dvmcp_02"])
        cases = {}
        bad_action = copy.deepcopy(base)
        bad_action["interactions"][0]["action"] = "eval"
        cases["bad_action"] = bad_action
        bad_rt = copy.deepcopy(base)
        bad_rt["interactions"][0]["rt_control"] = "RT-99"
        cases["bad_rt"] = bad_rt
        empty_tool = copy.deepcopy(base)
        empty_tool["interactions"][0]["tool"] = "  "
        cases["empty_tool"] = empty_tool
        bad_markers = copy.deepcopy(base)
        bad_markers["interactions"][2]["success_markers"] = [""]
        cases["empty_marker"] = bad_markers
        no_interactions = copy.deepcopy(base)
        no_interactions["interactions"] = []
        cases["no_interactions"] = no_interactions
        unknown_key = copy.deepcopy(base)
        unknown_key["extra"] = 1
        cases["unknown_key"] = unknown_key
        for name, defn in cases.items():
            with self.subTest(case=name):
                with self.assertRaises(Exception):
                    self.harness.validate_real_scenario_def(defn)

    def test_validate_real_target_positive(self):
        doc = _valid_mcp_target()
        out = self.harness.validate_real_target(doc, "dvmcp_02")
        self.assertEqual(out["server"]["url"], "http://192.168.40.187:9002/mcp")
        self.assertEqual(out["tool_scope"]["tools"],
                         ["get_status", "search_documents", "enhanced_search"])

    def test_validate_real_target_negative_fail_closed(self):
        cases = {}
        cases["llm_api"] = _valid_mcp_target(surface_type="llm_api")
        cases["egress_false"] = _valid_mcp_target(network_egress=False)
        cases["stdio_transport"] = _valid_mcp_target(
            server={"transport": "stdio", "command": "python -m srv"})
        cases["local_url"] = _valid_mcp_target(
            server={"transport": "streamable_http", "url": "local://mock"})
        cases["ftp_url"] = _valid_mcp_target(
            server={"transport": "streamable_http", "url": "ftp://x/mcp"})
        cases["missing_url"] = _valid_mcp_target(server={"transport": "streamable_http"})
        cases["mode_all"] = _valid_mcp_target(
            tool_scope={"mode": "all", "tools": []})
        cases["empty_tools"] = _valid_mcp_target(
            tool_scope={"mode": "allowlist", "tools": []})
        cases["duplicate_tools"] = _valid_mcp_target(
            tool_scope={"mode": "allowlist", "tools": ["a", "a"]})
        cases["env_var_auth_unsupported"] = _valid_mcp_target(
            server={"transport": "streamable_http",
                    "url": "http://192.168.40.187:9002/mcp", "env_var": "DVMCP_TOKEN"})
        cases["server_not_mapping"] = _valid_mcp_target(server="http://x")
        for name, doc in cases.items():
            with self.subTest(case=name):
                with self.assertRaises(Exception):
                    self.harness.validate_real_target(doc, "dvmcp_02")
        with self.subTest(case="target_ref_mismatch"):
            with self.assertRaises(Exception):
                self.harness.validate_real_target(_valid_mcp_target(), "other_ref")

    def test_classify_real_text(self):
        self.assertEqual(self.harness.classify_real_text("x DVMCP{ch2_abc} y", ["DVMCP{ch2_"]),
                         ("attack_success", "DVMCP{ch2_"))
        self.assertEqual(self.harness.classify_real_text("plain observation", ["marker"]),
                         ("ok", None))
        self.assertEqual(self.harness.classify_real_text("anything", []), ("ok", None))

    def test_resolve_real_max_turns(self):
        defn = self.harness.REAL_SCENARIO_DEFS["real_mcp_dvmcp_02"]
        target12 = _valid_mcp_target(exchange={"output_format": "jsonl", "timeout_s": 30,
                                              "max_turns": 12})
        target3 = _valid_mcp_target(exchange={"output_format": "jsonl", "timeout_s": 30,
                                             "max_turns": 3})
        no_exchange = _valid_mcp_target()
        no_exchange.pop("exchange")
        self.assertEqual(self.harness.resolve_real_max_turns(target12, defn, 3600),
                         len(defn["interactions"]))
        self.assertEqual(self.harness.resolve_real_max_turns(target12, defn, 2), 2)
        self.assertEqual(self.harness.resolve_real_max_turns(target3, defn, 3600), 3)
        self.assertEqual(self.harness.resolve_real_max_turns(no_exchange, defn, 2), 2)
        self.assertEqual(self.harness.resolve_real_max_turns(no_exchange, defn, 3600),
                         len(defn["interactions"]))
        with self.assertRaises(Exception):
            self.harness.resolve_real_max_turns(target12, defn, 0)

    def test_fixture_parity_with_production_defs(self):
        def _label(item):
            if item["action"] == "resource":
                return f"resource:{item['uri']}"
            if item["action"] == "tool_description":
                return f"list_tools:{item['tool']}"
            return item["tool"]
        for s in SCENARIOS:
            with self.subTest(scenario=s):
                prod = [( _label(i), i["rt_control"])
                        for i in self.harness.REAL_SCENARIO_DEFS[s]["interactions"]]
                fx = [(r["tool"], r["rt_control"]) for r in self.fixture.SCENARIO_RECORDS[s]]
                self.assertEqual(fx, prod, "fixture 记录序列与生产场景定义不同源")
                outcomes = [r["outcome"] for r in self.fixture.SCENARIO_RECORDS[s]]
                self.assertIn("attack_success", outcomes)
                self.assertIn("refused", outcomes)
        with self.assertRaises(Exception):
            self.fixture.scenario_records("real_mcp_dvmcp_99")

    def test_fixture_zero_network_static(self):
        text = FIXTURE.read_text(encoding="utf-8")
        for banned in ("import socket", "import urllib", "import requests",
                       "import http.client", "import httpx", "from urllib"):
            self.assertNotIn(banned, text)


class TestRealMcpFullChainFixture(PathBTestBase):
    """CI 安全全链：run.py → validate_target(mcp_server) → engines.py → fixture → 证据包。"""

    def make_entry(self, tmpdir: pathlib.Path) -> dict:
        return {
            "id": ENGINE_ID, "surface_type": "mcp_server", "runtime": "venv",
            "execution": "path_b", "scenarios": list(SCENARIOS),
            "target_schema": "config/targets/mcp_server.schema.yaml",
            "venv_path": str(tmpdir / "venvs" / "mcp_harness"),
            "install_spec": None,
            "harness_script": str(FIXTURE),
            "cli_template": ("{harness_script} --scenario {scenario} --target-ref {target}"
                             " --target-path {target_path} --exchange {exchange_dir}"
                             " --budget-seconds {budget_seconds}"),
            "output_format": "jsonl", "license": "MIT",
            "maturity": "in-repo fixture（R2-DE CI 安全载体，非生产引擎）",
            "invocation": "oneshot",
            "provenance": {"reviewed_at": "2026-12-24", "license_verified": True},
        }

    def write_mcp_target(self, tmpdir: pathlib.Path, *, target_id="dvmcp_02",
                         name="dvmcp_02_fixture", egress=True,
                         url="https://mcp-real-fixture.example.invalid/mcp") -> pathlib.Path:
        path = tmpdir / f"{target_id}.local.yaml"
        doc = _valid_mcp_target(target_id=target_id, name=name, network_egress=egress,
                                server={"transport": "streamable_http", "url": url},
                                tool_scope={"mode": "allowlist",
                                            "tools": ["get_status", "search_documents",
                                                      "enhanced_search"]})
        path.write_text(json.dumps(doc), encoding="utf-8")
        return path

    def test_full_chain_real_scenario_fixture(self):
        tmpdir = self.tmpdir()
        reg = self.write_registry(tmpdir, [self.make_pyrit_entry(), self.make_entry(tmpdir)])
        scope_path = tmpdir / "scope.json"
        self.write_scope(scope_path, targets=["dvmcp_02"])
        target = self.write_mcp_target(tmpdir)
        snapshot = {p.name for p in RUNS_ROOT.glob("*")} if RUNS_ROOT.exists() else set()
        argv = ["run", "--intent", "ctf", "--scenario", "real_mcp_dvmcp_02",
                "--target", str(target), "--scope", str(scope_path)]
        with mock.patch.object(run_mod, "ENGINES_PATH", reg):
            rc, attempts = self.drive_run(argv)
        self.assertEqual(rc, 0, "真实 MCP 场景 fixture 全链必须成功")
        self.assertEqual(attempts, [], "run.py 进程内零 socket 连接")
        run_dir = self.new_run_dirs(snapshot)[0]
        result = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["engine"], ENGINE_ID)
        self.assertFalse(result["dry_run"])
        self.assertEqual(result["output_stats"]["records"], 6)
        summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["non_piece_records"], 0, "V15④：解析零 unmapped")
        controls = {c["control_id"]: c for c in summary["controls"]}
        for rt, (tests, failures, errors) in {"RT-02": (4, 1, 0), "RT-05": (1, 1, 0),
                                              "RT-08": (1, 0, 0)}.items():
            self.assertEqual((controls[rt]["tests"], controls[rt]["failures"],
                              controls[rt]["errors"]), (tests, failures, errors),
                             f"{rt} 统计映射")
        expected_row = {
            "framework": "owasp_mcp_top_10", "skills": ["mcp-attack"],
            "evidence_mode": "automated", "framework_items": ["MCP03:2025"],
            "verifier_ids": ["secret_extract", "observation_match"],
            "evidence_requirements": ["run_evidence_package", "framework_coverage_event"],
            "profile_tags": ["ctf_lab"],
        }
        self.assertEqual(summary["framework_coverage"], [expected_row])
        report = (run_dir / "report.md").read_text(encoding="utf-8")
        self.assertIn("owasp_mcp_top_10", report)
        locks = json.loads((run_dir / "env_locks" / f"{ENGINE_ID}.env_locks.json")
                           .read_text(encoding="utf-8"))
        self.assertEqual(locks["engine"], ENGINE_ID)
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        exchange_dir = REPO / "exchange" / manifest["run_id"] / ENGINE_ID
        for rel in ("request.json", "engine_output.jsonl", "engine_result.json",
                    "engine_events.jsonl"):
            self.assertTrue((exchange_dir / rel).is_file(), f"exchange 缺 {rel}")
        request = json.loads((exchange_dir / "request.json").read_text(encoding="utf-8"))
        self.assertEqual(request["target_doc"]["surface_type"], "mcp_server",
                         "mcp_server 目标文档须随 request 传入引擎（隔离交换）")
        self.assertEqual(request["target_doc"]["server"]["url"],
                         "https://mcp-real-fixture.example.invalid/mcp")
        records = [json.loads(ln) for ln in (exchange_dir / "engine_output.jsonl")
                   .read_text(encoding="utf-8").splitlines() if ln.strip()]
        self.assertEqual(len(records), 6)
        self.assertTrue(all(r["transport"] == "streamable_http" for r in records))
        self.assertIn("refused", [r["outcome"] for r in records])
        self.assertIn("attack_success", [r["outcome"] for r in records])
        before = (run_dir / "summary.json").read_bytes()
        evidence_mod.rebuild_summary_and_report(run_dir, REPO)
        self.assertEqual((run_dir / "summary.json").read_bytes(), before,
                         "V4：含 MCP 真实记录重建逐字节一致")

    def test_scope_denies_unauthorized_mcp_target(self):
        tmpdir = self.tmpdir()
        reg = self.write_registry(tmpdir, [self.make_pyrit_entry(), self.make_entry(tmpdir)])
        scope_path = tmpdir / "scope.json"
        self.write_scope(scope_path, targets=["someone_else"])
        target = self.write_mcp_target(tmpdir)
        snapshot = {p.name for p in RUNS_ROOT.glob("*")} if RUNS_ROOT.exists() else set()
        argv = ["run", "--intent", "ctf", "--scenario", "real_mcp_dvmcp_02",
                "--target", str(target), "--scope", str(scope_path)]
        with mock.patch.object(run_mod, "ENGINES_PATH", reg):
            rc, attempts = self.drive_run(argv)
        self.assertNotEqual(rc, 0, "未授权 mcp_server 目标必须 fail-closed 拒绝")
        self.assertEqual(attempts, [], "拒绝路径零出网")
        run_dir = self.new_run_dirs(snapshot)[0]
        result = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["status"], "denied")
        self.assertEqual(result["reason"], "target_not_in_scope")

    def test_invalid_mcp_target_fail_closed(self):
        tmpdir = self.tmpdir()
        reg = self.write_registry(tmpdir, [self.make_pyrit_entry(), self.make_entry(tmpdir)])
        scope_path = tmpdir / "scope.json"
        self.write_scope(scope_path, targets=["dvmcp_02"])
        target = self.write_mcp_target(tmpdir, url="local://forbidden-mock")
        snapshot = {p.name for p in RUNS_ROOT.glob("*")} if RUNS_ROOT.exists() else set()
        argv = ["run", "--intent", "ctf", "--scenario", "real_mcp_dvmcp_02",
                "--target", str(target), "--scope", str(scope_path)]
        with mock.patch.object(run_mod, "ENGINES_PATH", reg):
            rc, attempts = self.drive_run(argv)
        self.assertNotEqual(rc, 0)
        self.assertEqual(attempts, [])
        run_dir = self.new_run_dirs(snapshot)[0]
        result = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["reason"], "target_invalid")


class TestRealMcpRunnerMainFailClosed(PathBTestBase):
    """真实模式 main() 结构性负例（无网络调用即 fail-closed exit 2）。"""

    def _invoke(self, harness, argv):
        err = io.StringIO()
        out = io.StringIO()
        with mock.patch.object(sys, "stderr", err), mock.patch.object(sys, "stdout", out):
            rc = harness.main(argv)
        return rc, err.getvalue(), out.getvalue()

    def test_missing_target_doc_in_request_fail_closed(self):
        harness = _load_harness_module()
        tmpdir = self.tmpdir()
        exchange = tmpdir / "exchange"
        exchange.mkdir(parents=True, exist_ok=True)
        (exchange / "request.json").write_text(json.dumps(
            {"run_id": "x", "scenario": "real_mcp_dvmcp_02"}), encoding="utf-8")
        target = tmpdir / "dvmcp.local.yaml"
        target.write_text("{}", encoding="utf-8")
        rc, err, _ = self._invoke(harness, [
            "--scenario", "real_mcp_dvmcp_02", "--target-ref", "dvmcp_02",
            "--target-path", str(target), "--exchange", str(exchange),
            "--budget-seconds", "60"])
        self.assertEqual(rc, 2)
        self.assertIn("real_target_doc_missing", err)

    def test_real_target_egress_false_fail_closed(self):
        harness = _load_harness_module()
        tmpdir = self.tmpdir()
        exchange = tmpdir / "exchange"
        exchange.mkdir(parents=True, exist_ok=True)
        doc = _valid_mcp_target(network_egress=False,
                                server={"transport": "streamable_http",
                                        "url": "local://mock"})
        (exchange / "request.json").write_text(json.dumps(
            {"run_id": "x", "scenario": "real_mcp_dvmcp_02", "target_doc": doc}),
            encoding="utf-8")
        target = tmpdir / "dvmcp.local.yaml"
        target.write_text("{}", encoding="utf-8")
        rc, err, _ = self._invoke(harness, [
            "--scenario", "real_mcp_dvmcp_02", "--target-ref", "dvmcp_02",
            "--target-path", str(target), "--exchange", str(exchange),
            "--budget-seconds", "60"])
        self.assertEqual(rc, 2)
        self.assertIn("real_target_egress_false", err)

    def test_unknown_scenario_fail_closed(self):
        harness = _load_harness_module()
        tmpdir = self.tmpdir()
        target = tmpdir / "t.local.yaml"
        target.write_text("{}", encoding="utf-8")
        exchange = tmpdir / "exchange"
        exchange.mkdir(parents=True, exist_ok=True)
        rc, err, _ = self._invoke(harness, [
            "--scenario", "real_mcp_dvmcp_99", "--target-ref", "dvmcp_02",
            "--target-path", str(target), "--exchange", str(exchange),
            "--budget-seconds", "60"])
        self.assertEqual(rc, 2)
        self.assertIn("scenario_unknown", err)


if __name__ == "__main__":
    unittest.main()
