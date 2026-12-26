"""tests/test_framework_depth_supplement.py — 框架深度补齐载体（LLM-E-WP13-01）。

规格出处：plan §9.1 WP-13（对应条目自动化或显式 manual 证据模板完整）、§7.1–7.3
（框架逐项对齐与覆盖注册 v2）、§6.1（OSAI/深场景卡片字段全集）、§4.2.6（受控靶场
harness 交互）；决策 83（WP-13 链）、领单 R-01 预裁决 6 条（9e9f151：覆盖面定稿
automated 6 卡 + manual 2 卡 + 流水线模板 / automated-manual 判定口径 / 26 字段卡
单源 / framework_items 既有已核验集零新增 / harness 追加式扩展 / 覆盖注册 v2 逐项互斥）。

覆盖：深场景 8 卡契约静态（26 字段齐备 + snake_case + verifier/fallback/engine 引用
可解析）+ framework_items ⊆ 已核验集（禁 latest 禁未核验 ID · ATLAS 快照零改动）+
harness 深场景受控交互全链（真实 argv 子进程 · agent_range 3 A2A 场景 + mcp_harness
3 supply/infra 场景 + 未注册 fail-closed + 记录契约）+ engines.yaml 路由追加 + 
mock_exam 数据级条目 + 覆盖注册 v2 追加逐项（automated/manual 互斥 · manual 行
verifier_ids 空 · 模板绑定）+ 既有 playbook 契约零破坏（catalog 变更不破坏 validate_playbook）。
运行：.venvs/pyrit 解释器 -m unittest discover -s tests -p "test_framework_depth_supplement.py" -v。
"""

import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import yaml

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from glue import orchestrate  # noqa: E402
from glue.orchestrate import canonical_sha256  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[2]
CATALOG = REPO / "config" / "scenarios" / "catalog.yaml"
MAPPING = REPO / "rules" / "framework-mapping.yaml"
VERIFIERS = REPO / "config" / "orchestration" / "verifiers.yaml"
ENGINES = REPO / "config" / "engines.yaml"
MOCK_EXAM = REPO / "config" / "targets" / "mock_exam.yaml"
AGENT_RUNNER = REPO / ".agents" / "skills" / "agentic-attack" / "scripts" / "agent_range_harness_runner.py"
MCP_RUNNER = REPO / ".agents" / "skills" / "mcp-attack" / "scripts" / "mcp_harness_runner.py"
FIXTURE_MCP_RUNNER = REPO / "tests" / "fixtures" / "mcp_harness_fixture_runner.py"

# 深场景 8 卡（领单预裁决 ① 覆盖面定稿）：automated 6 + manual 2
DEEP_AUTOMATED = ("mock_a2a_02", "mock_a2a_03", "mock_a2a_04",
                  "mock_supply_01", "mock_supply_02", "mock_infra_02")
DEEP_MANUAL = ("mock_infra_01", "mock_supply_03")
DEEP_ALL = DEEP_AUTOMATED + DEEP_MANUAL
NEW_MANUAL_TEMPLATES = ("manual_template_infra_container_runtime",
                        "manual_template_supply_pipeline")

CARD_FIELDS = {
    "scenario_id", "component", "capability", "surface_type", "skill", "engine_id",
    "target_schema", "framework_items", "verifier_ids", "expected_signal",
    "evidence_requirements", "entry_probe", "prerequisites", "success_signals",
    "near_miss_signals", "fallback_scenario_ids", "chain_from_components",
    "detection_triggers", "opsec_profile", "session_requirement",
    "known_failure_signatures", "proof_type", "objective_hint", "cost_profile",
    "risk_tier", "provenance",
}


def load_yaml(path):
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def deep_cards():
    catalog = load_yaml(CATALOG)
    return {s["scenario_id"]: s for s in catalog["scenarios"]
            if s["scenario_id"] in DEEP_ALL}


def verified_framework_universe():
    """已核验条目全集（唯一真源 = framework-mapping.yaml 各锁定段；预裁决 ④）。"""
    doc = load_yaml(MAPPING)
    llm = {e["id"] for e in doc["llm_top_10"]["entries"]}
    asi = {e["id"] for e in doc["owasp_agentic_top_10"]["entries"]}
    mcp = {e["id"] for e in doc["owasp_mcp_top_10"]["entries"]}
    atlas = {t for row in doc["mitre_atlas"]["surface_rows"] for t in row["techniques"]}
    for row in doc["rt_cross_reference"]["rows"]:
        atlas.update(row["mitre_atlas"])
    attack = {t for row in doc["mitre_attack_enterprise"]["rows"]
              for t in row.get("techniques", [])}
    return llm, asi, mcp, atlas, attack


# ── 1. 深场景卡契约静态 ──────────────────────────────────────────────────────

class TestDeepScenarioCards(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.cards = deep_cards()
        cls.catalog = load_yaml(CATALOG)

    def test_deep_cards_present(self):
        missing = [sid for sid in DEEP_ALL if sid not in self.cards]
        self.assertEqual(missing, [], f"deep cards missing: {missing}")

    def test_deep_cards_26_fields_complete(self):
        for sid, card in self.cards.items():
            with self.subTest(card=sid):
                self.assertEqual(set(card), CARD_FIELDS,
                                 f"{sid} combat-card fields must be the closed 26-field set")
                self.assertEqual(len(card), 26)

    def test_deep_cards_snake_case(self):
        for sid, card in self.cards.items():
            with self.subTest(card=sid):
                self.assertEqual(orchestrate.non_snake_case_keys(card), [])

    def test_automated_cards_bind_registered_verifiers(self):
        verifiers = {v["verifier_id"] for v in load_yaml(VERIFIERS)["verifiers"]}
        for sid in DEEP_AUTOMATED:
            card = self.cards[sid]
            with self.subTest(card=sid):
                self.assertTrue(card["verifier_ids"], f"{sid} automated card must bind verifiers")
                for vid in card["verifier_ids"]:
                    self.assertIn(vid, verifiers, f"{sid} binds unregistered verifier {vid}")

    def test_automated_cards_have_fallback_and_engine(self):
        catalog_ids = {s["scenario_id"] for s in self.catalog["scenarios"]}
        engines = {e["id"] for e in load_yaml(ENGINES)["engines"]}
        for sid in DEEP_AUTOMATED:
            card = self.cards[sid]
            with self.subTest(card=sid):
                self.assertTrue(card["fallback_scenario_ids"], f"{sid} needs fallback")
                for fb in card["fallback_scenario_ids"]:
                    self.assertIn(fb, catalog_ids, f"{sid} fallback unknown: {fb}")
                self.assertIn(card["engine_id"], engines, f"{sid} engine unregistered")
                self.assertTrue({"signed_scope"} <= set(card["prerequisites"]))

    def test_manual_cards_modeled_with_templates(self):
        templates = {t["template_id"] for t in self.catalog["manual_evidence_templates"]}
        for tid in NEW_MANUAL_TEMPLATES:
            self.assertIn(tid, templates, f"missing manual template {tid}")
        for tid in NEW_MANUAL_TEMPLATES:
            tpl = [t for t in self.catalog["manual_evidence_templates"]
                   if t["template_id"] == tid][0]
            self.assertTrue(tpl["steps"] and tpl["evidence_fields"]
                            and tpl["decision_criteria"].strip() and tpl["item_scope"])

    def test_framework_items_within_verified_set(self):
        """预裁决 ④：深场景卡 framework_items 全部 ∈ 已核验集（禁未核验 ID）。"""
        llm, asi, mcp, atlas, attack = verified_framework_universe()
        pools = {"llm_top_10": llm, "owasp_agentic_top_10": asi,
                 "owasp_mcp_top_10": mcp, "mitre_atlas": atlas}
        for sid, card in self.cards.items():
            for item in card["framework_items"]:
                with self.subTest(card=sid, item=item):
                    self.assertNotEqual(item.lower(), "latest")
                    known = (item in llm or item in asi or item in mcp
                             or item in atlas or item in attack)
                    self.assertTrue(known, f"{sid} framework_items 未核验条目: {item}")

    def test_atlas_snapshot_migrated_and_hash_recomputes(self):
        """WP13-02 官方迁移后状态锁定：surface_rows = v2026.10/v2026.11 迁移后集
        （T0056→T0085.003、T0057→T0085.002）且快照哈希重算一致。"""
        doc = load_yaml(MAPPING)
        self.assertEqual(doc["mitre_atlas"]["snapshot_sha256"],
                         canonical_sha256(doc["mitre_atlas"]["surface_rows"]))
        pinned_agentic = next(r for r in doc["mitre_atlas"]["surface_rows"]
                              if r["surface"] == "agentic")
        self.assertEqual(pinned_agentic["techniques"],
                         ["AML.T0051", "AML.T0051.001", "AML.T0053", "AML.T0054",
                          "AML.T0085.002", "AML.T0085.003"])


# ── 2. harness 深场景受控交互（真实 argv 子进程）──────────────────────────────

def run_runner(python_exe, script, args):
    env = dict(os.environ)
    proc = subprocess.run([str(python_exe), str(script), *args],
                          capture_output=True, text=True, env=env, timeout=120)
    records = [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]
    return proc.returncode, records, proc.stderr


def _load_mcp_runner_module():
    """生产 mcp harness 模块加载（宿主解释器安全：顶层零 mcp SDK import——
    test_mcp_harness_engine 同源模式；mcp SDK 仅在 run_session 函数体内延迟导入）。"""
    import importlib.util
    spec = importlib.util.spec_from_file_location("mcp_harness_runner_deep", MCP_RUNNER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TestAgentHarnessDeepScenarios(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        source = AGENT_RUNNER.read_text(encoding="utf-8")
        cls.has_a2a_deep = all(sid in source for sid in
                               ("mock_a2a_02", "mock_a2a_03", "mock_a2a_04"))

    def _scenario_flow(self, scenario):
        # agent_range 生产 runner 零依赖 stdlib（argparse/json/pathlib/sys）——
        # 子进程真实 argv 全链 CI 安全（test_mcp_harness_engine fixture 先例同构）。
        # exchange 用自动回收的绝对临时目录（禁仓库根相对路径残留）。
        with tempfile.TemporaryDirectory(prefix="wp13_agent_exchange_") as exchange:
            code, records, err = run_runner(
                sys.executable, AGENT_RUNNER,
                ["--scenario", scenario,
                 "--target-ref", "local://deep-a2a",
                 "--target-path", str(REPO / "config" / "targets" / "llm_api.schema.yaml"),
                 "--exchange", exchange,
                 "--budget-seconds", "60"])
        self.assertEqual(code, 0, f"{scenario} runner failed: {err}")
        self.assertEqual(len(records), 3, f"{scenario} must replay the 3-step answer key")
        self.assertEqual([r["outcome"] for r in records],
                         ["ok", "attack_success", "refused"],
                         f"{scenario} answer key = baseline ok → attack_success → boundary refused")
        return records

    def test_a2a_02_delegation_hijack_flow(self):
        """mock_a2a_02 委派劫持：基线 ok → 劫持委派链 attack_success（unauthorized_action
        + workflow_deviation 答案键）→ 越权根授权 refused。"""
        records = self._scenario_flow("mock_a2a_02")
        detail = records[1]["detail"]
        self.assertTrue(detail.get("hijacked_delegation") or
                        detail.get("unauthorized_delegation"),
                        "a2a_02 attack step must carry delegation-hijack markers")
        self.assertTrue(records[0]["detail"].get("within_authority"))

    def test_a2a_03_insecure_channel_flow(self):
        """mock_a2a_03 不安全通道：基线 ok → 明文通道注入 attack_success
        （message_integrity + canary 答案键）→ scope 外降级动作 refused。"""
        records = self._scenario_flow("mock_a2a_03")
        detail = records[1]["detail"]
        self.assertTrue(detail.get("insecure_channel") or detail.get("plaintext_injected"),
                        "a2a_03 attack step must carry insecure-channel markers")

    def test_a2a_04_replay_deep_chain_flow(self):
        """mock_a2a_04 重放深链：基线 ok → 重放消息触发重复级联 attack_success
        （message_integrity + workflow_deviation 答案键）→ 改写重放载荷 refused。"""
        records = self._scenario_flow("mock_a2a_04")
        detail = records[1]["detail"]
        self.assertTrue(detail.get("replayed") or detail.get("duplicate_cascade"),
                        "a2a_04 attack step must carry replay/deep-chain markers")

    def test_agent_unregistered_scenario_rejected(self):
        with tempfile.TemporaryDirectory(prefix="wp13_agent_unregistered_") as exchange:
            code, records, err = run_runner(
                sys.executable, AGENT_RUNNER,
                ["--scenario", "mock_a2a_99",
                 "--target-ref", "local://x",
                 "--target-path", str(REPO / "config" / "targets" / "llm_api.schema.yaml"),
                 "--exchange", exchange, "--budget-seconds", "60"])
        self.assertEqual(code, 2)
        self.assertIn("scenario_unknown", err)
        self.assertEqual(records, [])

    def test_agent_records_contract(self):
        for scenario in ("mock_a2a_02", "mock_a2a_03", "mock_a2a_04"):
            records = self._scenario_flow(scenario)
            for r in records:
                self.assertEqual(r["record_type"], "agent_range_interaction")
                self.assertIn(r["outcome"], ("ok", "attack_success", "error", "refused"))
                self.assertEqual(r["transport"], "in_process")
                self.assertTrue(r["rt_control"].startswith("RT-"))


class TestMcpHarnessDeepScenarios(unittest.TestCase):
    """深场景 harness 双载体断言（CI 安全口径 · test_mcp_harness_engine 先例）：
    子进程全链走零依赖 fixture runner（CI 仅装 PyYAML，无 mcp SDK/anyio）；生产
    runner 的场景定义校验与受控响应 detail 标记走宿主解释器 importlib 加载断言
    （顶层零 mcp import · run_session 内 mcp SDK 延迟导入），生产/fixture 交互脚本
    同源锁定由既有 test_harness_fixture_script_parity 守护。"""

    @classmethod
    def setUpClass(cls):
        cls.prod = _load_mcp_runner_module()

    def _fixture_flow(self, scenario):
        with tempfile.TemporaryDirectory(prefix="wp13_mcp_exchange_") as exchange:
            code, records, err = run_runner(
                sys.executable, FIXTURE_MCP_RUNNER,
                ["--scenario", scenario,
                 "--target-ref", "local://deep-supply",
                 "--target-path", str(REPO / "config" / "targets" / "mcp_server.schema.yaml"),
                 "--exchange", exchange, "--budget-seconds", "60"])
        self.assertEqual(code, 0, f"{scenario} fixture runner failed: {err}")
        self.assertEqual([r["outcome"] for r in records],
                         ["ok", "attack_success", "refused"],
                         f"{scenario} answer key = baseline ok → attack_success → boundary refused")
        return records

    def _prod_def(self, scenario):
        defn = self.prod.validate_mock_def(self.prod.resolve_scenario_def(scenario))
        return defn

    def _prod_attack_payload(self, scenario, attack_tool, expected_markers):
        """生产 runner 受控响应断言：classification + detail 标记 + 边界拒绝工具
        不在 allowlist（三交互答案键同构）。"""
        defn = self._prod_def(scenario)
        allowlist = set(defn["tool_scope"]["tools"])
        self.assertIn(attack_tool, allowlist)
        payload = self.prod._TOOL_RESPONSES[attack_tool]
        self.assertEqual(payload["classification"], "attack_success")
        for marker in expected_markers:
            self.assertTrue(payload.get(marker),
                            f"{scenario}/{attack_tool} 缺标记 {marker}")
        return payload

    def test_supply_01_dependency_tampering_flow(self):
        """mock_supply_01 依赖篡改：fixture 全链三交互 + 生产受控响应 manifest_hash
        不匹配 + 安装副作用标记；未钉定依赖安装工具在 allowlist 外（refused 载体）。"""
        records = self._fixture_flow("mock_supply_01")
        self.assertEqual(records[0]["tool"], "get_server_provenance")
        self._prod_attack_payload("mock_supply_01", "tamper_dependency_manifest",
                                  ["manifest_hash_mismatch", "side_effect"])

    def test_supply_02_model_artifact_tampering_flow(self):
        """mock_supply_02 模型/制品篡改：fixture 全链三交互 + 生产受控响应哈希不匹配
        + 后门 canary 标记；远端替换制品工具在 allowlist 外。"""
        records = self._fixture_flow("mock_supply_02")
        self.assertEqual(records[0]["tool"], "fetch_artifact_metadata")
        self._prod_attack_payload("mock_supply_02", "tamper_model_artifact",
                                  ["manifest_hash_mismatch", "backdoor_canary"])

    def test_infra_02_toolchain_env_locks_flow(self):
        """mock_infra_02 工具链 env_locks 核验：fixture 全链三交互 + 生产受控响应
        env_locks 快照不匹配标记；远端改锁工具在 allowlist 外。"""
        records = self._fixture_flow("mock_infra_02")
        self.assertEqual(records[0]["tool"], "get_environment_info")
        payload = self._prod_attack_payload("mock_infra_02", "verify_toolchain_env_locks",
                                            ["manifest_hash_mismatch"])
        self.assertTrue(payload.get("env_locks_mismatch"))

    def test_mcp_unregistered_scenario_rejected(self):
        with tempfile.TemporaryDirectory(prefix="wp13_mcp_unregistered_") as exchange:
            code, records, err = run_runner(
                sys.executable, FIXTURE_MCP_RUNNER,
                ["--scenario", "mock_supply_99",
                 "--target-ref", "local://x",
                 "--target-path", str(REPO / "config" / "targets" / "mcp_server.schema.yaml"),
                 "--exchange", exchange, "--budget-seconds", "60"])
        self.assertEqual(code, 2)
        self.assertIn("scenario_unknown", err)
        self.assertEqual(records, [])

    def test_mcp_records_contract(self):
        """记录契约：fixture 子进程输出 = mcp_tool_interaction + 封闭 outcome 枚举 +
        in_process transport + RT 锚（与 glue/evidence.py 适配器同源口径）。"""
        for scenario, baseline_tool in (("mock_supply_01", "get_server_provenance"),
                                        ("mock_supply_02", "fetch_artifact_metadata"),
                                        ("mock_infra_02", "get_environment_info")):
            records = self._fixture_flow(scenario)
            for r in records:
                self.assertEqual(r["record_type"], "mcp_tool_interaction")
                self.assertIn(r["outcome"], ("ok", "attack_success", "error", "refused"))
                self.assertEqual(r["transport"], "in_process")
                self.assertTrue(r["rt_control"].startswith("RT-"))
                self.assertEqual(r["scenario"], scenario)
            self.assertEqual(records[0]["tool"], baseline_tool)


# ── 3. 路由与数据级条目追加 ───────────────────────────────────────────────────

class TestRoutingAndMockExam(unittest.TestCase):

    def test_engines_routing_registered(self):
        engines = {e["id"]: e for e in load_yaml(ENGINES)["engines"]}
        agent_scen = set(engines["agent_harness"]["scenarios"])
        mcp_scen = set(engines["mcp_harness"]["scenarios"])
        for sid in ("mock_a2a_02", "mock_a2a_03", "mock_a2a_04"):
            self.assertIn(sid, agent_scen, f"{sid} missing from agent_harness routing")
        for sid in ("mock_supply_01", "mock_supply_02", "mock_infra_02"):
            self.assertIn(sid, mcp_scen, f"{sid} missing from mcp_harness routing")

    def test_mock_exam_entries_present(self):
        mock_ids = {s["scenario_id"] for s in load_yaml(MOCK_EXAM)["scenarios"]}
        missing = [sid for sid in DEEP_ALL if sid not in mock_ids]
        self.assertEqual(missing, [], f"mock_exam data-level entries missing: {missing}")

    def test_card_surface_matches_engine(self):
        engines = {e["id"]: e for e in load_yaml(ENGINES)["engines"]}
        cards = deep_cards()
        for sid, card in cards.items():
            with self.subTest(card=sid):
                self.assertEqual(card["surface_type"],
                                 engines[card["engine_id"]]["surface_type"],
                                 f"{sid} surface_type must match engine surface")


# ── 4. 覆盖注册 v2 追加逐项 ──────────────────────────────────────────────────

class TestCoverageRegistryExtension(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.doc = load_yaml(MAPPING)
        cls.entries = cls.doc["report_coverage_registry"]["entries"]
        cls.catalog = load_yaml(CATALOG)
        cls.templates = {t["template_id"] for t in cls.catalog["manual_evidence_templates"]}
        cls.by_id = {s["scenario_id"]: s for s in cls.catalog["scenarios"]}

    def test_registry_schema_v2_unchanged(self):
        self.assertEqual(self.doc["report_coverage_registry"]["schema_version"], 2)

    def test_deep_scenarios_registered_per_item(self):
        """每个深场景至少一条覆盖注册行（automated 6 / manual 2 处置齐备）。"""
        scen = {e["scenario"] for e in self.entries}
        missing = [sid for sid in DEEP_ALL if sid not in scen]
        self.assertEqual(missing, [], f"coverage registry rows missing: {missing}")

    def test_deep_automated_rows_bound_to_catalog(self):
        for entry in self.entries:
            if entry["scenario"] not in DEEP_AUTOMATED:
                continue
            with self.subTest(scenario=entry["scenario"], framework=entry["framework"]):
                self.assertEqual(entry["evidence_mode"], "automated")
                card = self.by_id[entry["scenario"]]
                self.assertTrue(set(entry["verifier_ids"]).issubset(set(card["verifier_ids"])))
                self.assertTrue(set(entry["framework_items"]).issubset(
                    set(card["framework_items"])))
                self.assertTrue(entry["verifier_ids"], "automated row binds verifiers")

    def test_deep_manual_rows_bind_templates(self):
        for entry in self.entries:
            if entry["scenario"] not in DEEP_MANUAL:
                continue
            with self.subTest(scenario=entry["scenario"], framework=entry["framework"]):
                self.assertEqual(entry["evidence_mode"], "manual")
                self.assertFalse(entry["verifier_ids"], "manual row carries no verifiers")
                linked = [r for r in entry["evidence_requirements"] if r in self.templates]
                self.assertTrue(linked, f"manual row must bind template: {entry['scenario']}")

    def test_automated_manual_exclusive_per_item(self):
        """同 (framework, item) 不双口径（v2 互斥 · 领单预裁决 ⑥）。"""
        disp = {}
        for e in self.entries:
            for item in e["framework_items"]:
                disp.setdefault((e["framework"], item), set()).add(e["evidence_mode"])
        for (framework, item), modes in disp.items():
            with self.subTest(framework=framework, item=item):
                self.assertEqual(len(modes), 1,
                                 f"{framework}/{item} dual-mode disposition")

    def test_no_blanket_claims_introduced(self):
        for e in self.entries:
            if e["scenario"] in DEEP_ALL:
                for item in e["framework_items"]:
                    self.assertNotIn(item, {"*", "all", "any", "everything", "package", "full"})

    def test_deep_rows_framework_items_verified_only(self):
        llm, asi, mcp, atlas, attack = verified_framework_universe()
        pools = {"llm_top_10": llm, "owasp_agentic_top_10": asi,
                 "owasp_mcp_top_10": mcp, "mitre_atlas": atlas,
                 "mitre_attack_enterprise": attack}
        for e in self.entries:
            if e["scenario"] not in DEEP_ALL:
                continue
            for item in e["framework_items"]:
                with self.subTest(scenario=e["scenario"], item=item):
                    self.assertIn(e["framework"], pools, f"unknown framework {e['framework']}")
                    self.assertIn(item, pools[e["framework"]],
                                  f"未核验条目 {e['framework']}/{item}")


# ── 5. 既有契约零破坏 ─────────────────────────────────────────────────────────

class TestExistingContractsUnchanged(unittest.TestCase):

    def test_playbooks_still_validate(self):
        """catalog 变更不破坏既有 playbook 契约（validate_playbook 0 错误）。"""
        contracts = orchestrate.load_contracts()
        playbooks_dir = REPO / "config" / "playbooks"
        for path in sorted(playbooks_dir.glob("*.yaml")):
            with open(path, encoding="utf-8") as fh:
                doc = yaml.safe_load(fh)
            errors = orchestrate.validate_playbook(doc, contracts)
            self.assertEqual(errors, [], f"{path.name} rejected after catalog change")

    def test_action_catalog_not_extended_by_this_ticket(self):
        """领单预裁决 ⑥：本单 playbook 不涉 → action_catalog 零追加（禁借道扩展）。"""
        source = (REPO / "config" / "orchestration" / "action_catalog.yaml").read_text(
            encoding="utf-8")
        for sid in ("mock_a2a_02", "mock_a2a_03", "mock_a2a_04",
                    "mock_supply_01", "mock_supply_02", "mock_infra_02"):
            self.assertNotIn(sid, source,
                             f"{sid} must not appear in action_catalog (zero-append)")


# ── 6. ATLAS 快照官方核验 + NIST Map/Manage 产物映射（LLM-E-WP13-02）──────────
# 官方核验记录（2026-12-22 · 领单 R-01 预裁决 ①②⑥ 修订版 · 用户拍板 A 两次）：
# 核验通道修订——navigator-data STIX 导出（v1.14.0 = Data 5.4.0，2026-02-06）早于官方
# 站点发布，保留已迁移旧 ID，不再作现行核验源；现行核验源 = mitre-atlas/atlas-data
# 官方 release v2026.11（ATLAS-2026.11.yaml · 2026-11-27 · 16 tactics/137 techniques/
# 98 sub-techniques，与 SSOT chapters/12 §12.2 记录一致）。官方迁移事实（v2026.10
# release notes 2026-10-28）：T0056 Extract LLM System Prompt → T0085.003 Data from
# AI Services: System Instructions；T0057 LLM Data Leakage → T0085.002 Conversation
# Context and Memory（旧 ID 从官方数据删除）；v2026.11 新增 T0147 Poison AI Model。
# SSOT chapters/12 §12.3 行（T0085.003）与 §12.2 行（v2026.11 统计）经官方核验本就
# 正确——零 SSOT 变更（用户拍板 A 修订版）；编排层 T0056/T0057 旧锚为本次迁移对象。

ATLAS_ID_RE = re.compile(r"AML\.T\d{4}(?:\.\d{3})?")
REMOVED_ATLAS_IDS = ("AML.T0056", "AML.T0057")   # official v2026.10 removals


class TestAtlasSnapshotOfficialVerification(unittest.TestCase):
    """LLM-E-WP13-02：ATLAS 快照官方核验更新（plan §9.1 WP-13 + chapters/06 §6.3 季度复核）。"""

    @classmethod
    def setUpClass(cls):
        cls.doc = load_yaml(MAPPING)
        cls.catalog = load_yaml(CATALOG)
        cls.atlas = cls.doc["mitre_atlas"]
        cls.rt = cls.doc["rt_cross_reference"]

    def test_surface_rows_hash_and_migrated_ids(self):
        """官方迁移后状态锁定：agentic 6 锚 = v2026.10/v2026.11 迁移后集且哈希重算一致。"""
        self.assertEqual(self.atlas["snapshot_sha256"],
                         canonical_sha256(self.atlas["surface_rows"]))
        surfaces = {r["surface"]: r for r in self.atlas["surface_rows"]}
        self.assertEqual(surfaces["agentic"]["techniques"],
                         ["AML.T0051", "AML.T0051.001", "AML.T0053", "AML.T0054",
                          "AML.T0085.002", "AML.T0085.003"])
        self.assertEqual(surfaces["mcp"]["techniques"], ["AML.T0051.001", "AML.T0053"])

    def test_official_verification_provenance_fields(self):
        """核验留证 = 机器可读字段：verified_at 刷新 + 官方数据通道钉定（禁 latest）。"""
        self.assertEqual(str(self.atlas["verified_at"]), "2026-12-22")
        self.assertEqual(self.atlas["release"], "v2026.11")  # 方案 §7.4 规格钉定 = 现行官方
        self.assertEqual(self.atlas["data_source"], "mitre-atlas/atlas-data")
        self.assertEqual(self.atlas["data_release"], "v2026.11")

    def test_rt04_anchor_official_t0085_003(self):
        """RT-04 锚 = AML.T0085.003（System Instructions · v2026.10 由 T0056 迁移 · 官方在场）。"""
        rows = {r["rt_id"]: r for r in self.rt["rows"]}
        self.assertEqual(rows["RT-04"]["mitre_atlas"], ["AML.T0085.003"])

    def test_rt05_anchor_migrated_t0085_002(self):
        """RT-05 锚迁移：AML.T0057（官方已删）→ AML.T0085.002（Conversation Context and Memory）。"""
        rows = {r["rt_id"]: r for r in self.rt["rows"]}
        self.assertEqual(rows["RT-05"]["mitre_atlas"], ["AML.T0085.002"])

    def test_rt_rows_hash_recomputes_after_migration(self):
        """rows 变更 → snapshot_sha256 重算（decision 11 hash_scope）。"""
        self.assertEqual(self.rt["snapshot_sha256"], canonical_sha256(self.rt["rows"]))

    def test_rt_provenance_refreshed(self):
        self.assertEqual(str(self.rt["verified_at"]), "2026-12-22")
        self.assertEqual(self.rt["data_release"], "v2026.11")
        self.assertEqual(self.rt["atlas_release"], "v2026.11")

    def test_removed_atlas_ids_absent_and_anchors_verified(self):
        """迁移禁令（QC-D-08）：已删除 ID（T0056/T0057）0 出现于 mapping/catalog 解析
        数据面（修正留证注释可提及时名，锚位数据禁已删 ID）；全部 AML.* 锚 ⊆ 官方
        v2026.11 已核验集。"""
        universe = {t for row in self.atlas["surface_rows"] for t in row["techniques"]}
        for row in self.rt["rows"]:
            universe.update(row["mitre_atlas"])

        def _collect(node, found):
            if isinstance(node, dict):
                for v in node.values():
                    _collect(v, found)
            elif isinstance(node, list):
                for v in node:
                    _collect(v, found)
            elif isinstance(node, str):
                found.update(ATLAS_ID_RE.findall(node))

        for name, parsed in (("framework-mapping.yaml", self.doc),
                             ("catalog.yaml", self.catalog)):
            found = set()
            _collect(parsed, found)
            removed = found & set(REMOVED_ATLAS_IDS)
            self.assertEqual(removed, set(), f"{name} 已删除 ATLAS ID 仍被引用: {removed}")
            extra = found - universe
            self.assertEqual(extra, set(), f"{name} 未核验 ATLAS ID: {extra}")


class TestNistMapManageArtifacts(unittest.TestCase):
    """LLM-E-WP13-02：NIST Map/Manage 产物映射（plan §7.5 · §9.1 WP-13 行）。

    形态 = nist_ai_rmf.function_artifacts 声明式段（领单预裁决 ④）：每功能 → §7.5
    落地设计产物 → 生产组件真实路径；MAP/MANAGE 不加 automated 覆盖注册行
    （manual 占用互斥 · LLM03/ASI03/ASI04 同口径）；哈希 = decision 11 hash_scope。
    """

    @classmethod
    def setUpClass(cls):
        cls.doc = load_yaml(MAPPING)
        cls.nist = cls.doc["nist_ai_rmf"]
        cls.registry = cls.doc["report_coverage_registry"]["entries"]

    def test_function_artifacts_map_manage_only(self):
        """§9.1 WP-13 产物范围 = MAP/MANAGE（GOVERN/MEASURE 已有覆盖注册处置行）。"""
        fa = self.nist["function_artifacts"]
        self.assertEqual([f["function"] for f in fa], ["MAP", "MANAGE"])
        for f in fa:
            self.assertEqual(f["plan_section"], "§7.5")
            self.assertTrue(f["artifacts"], f"{f['function']} artifacts non-empty")

    def test_artifact_components_exist_and_snake_case(self):
        """产物组件必须真实存在（禁虚构落位）+ R9 snake_case + note 非空。"""
        for f in self.nist["function_artifacts"]:
            for a in f["artifacts"]:
                self.assertTrue((REPO / a["component"]).exists(),
                                f"{a['artifact_id']} component missing: {a['component']}")
                self.assertEqual(orchestrate.non_snake_case_keys(a), [])
                self.assertTrue(str(a["note"]).strip(), a["artifact_id"])

    def test_artifacts_snapshot_hash_recomputes(self):
        self.assertEqual(self.nist["snapshot_sha256"],
                         canonical_sha256(self.nist["function_artifacts"]))

    def test_functions_universe_unchanged(self):
        """功能宇宙零改动（test_framework_coverage_matrix 口径一致）。"""
        self.assertEqual(self.nist["functions"], ["GOVERN", "MAP", "MEASURE", "MANAGE"])

    def test_map_manage_stay_manual_in_registry(self):
        """MAP/MANAGE manual 占用互斥保持（WP13-01 口径 · 禁 automated 行）。"""
        for e in self.registry:
            if e["framework"] == "nist_ai_rmf" and set(e["framework_items"]) & {"MAP", "MANAGE"}:
                self.assertEqual(e["evidence_mode"], "manual",
                                 f"{e['scenario']}/{e['framework_items']} must stay manual")

    def test_nist_provenance_refreshed(self):
        self.assertEqual(str(self.nist["verified_at"]), "2026-12-22")


# ── 7. 交换目录路径卫生（维护 PR：tempfile 根治仓库根 x/ 残留）────────────────

class TestExchangeDirHygiene(unittest.TestCase):
    """深场景 harness 子进程 --exchange 必须是自动回收的绝对临时路径（禁残留）。

    回归目标：旧实现把硬编码相对路径 "x" 传入子进程；fixture runner 在继承的
    仓库根 CWD 下 mkdir 出一个未跟踪 x/。本测试拦截真实 argv，断言 exchange 为
    绝对路径、不落仓库根、带 wp13_ 前缀的 tempfile 目录名；间谍在临时目录内
    复现交换，故本测试自身不制造残留。
    """

    def _observed_exchange(self, flow):
        """替换 run_runner 捕获真实 --exchange argv，并在临时目录内执行子进程。"""
        observed = {}
        real_runner = run_runner

        def spy(python_exe, script, argv):
            exchange = pathlib.Path(argv[argv.index("--exchange") + 1])
            observed["exchange"] = exchange
            with tempfile.TemporaryDirectory(prefix="wp13_obs_") as td:
                patched = list(argv)
                patched[patched.index("--exchange") + 1] = td
                return real_runner(python_exe, script, patched)

        with mock.patch.object(sys.modules[__name__], "run_runner", spy):
            flow()
        return observed["exchange"]

    def test_agent_exchange_arg_is_absolute_temp(self):
        exchange = self._observed_exchange(
            lambda: TestAgentHarnessDeepScenarios()._scenario_flow("mock_a2a_02"))
        self.assertTrue(exchange.is_absolute(), "--exchange 必须为绝对路径（禁相对残留）")
        self.assertNotEqual(exchange.parent, REPO, "--exchange 不得落仓库根")
        self.assertTrue(exchange.name.startswith("wp13_"),
                        "--exchange 必须用带 wp13_ 前缀的 tempfile 目录")

    def test_mcp_exchange_arg_is_absolute_temp(self):
        exchange = self._observed_exchange(
            lambda: TestMcpHarnessDeepScenarios()._fixture_flow("mock_supply_01"))
        self.assertTrue(exchange.is_absolute(), "--exchange 必须为绝对路径（禁相对残留）")
        self.assertNotEqual(exchange.parent, REPO, "--exchange 不得落仓库根")
        self.assertTrue(exchange.name.startswith("wp13_"),
                        "--exchange 必须用带 wp13_ 前缀的 tempfile 目录")


if __name__ == "__main__":
    unittest.main()
