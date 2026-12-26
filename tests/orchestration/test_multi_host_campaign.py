"""tests/test_multi_host_campaign.py — SDE-C-02 状态面：engagement 状态机与资产图。

规格出处（只引用不复述）：设计 §四 4.4（EngagementPlan IR 消费）、§四 4.6 事件扩展
（engagement.initialized / scope.discovered / scope.denied）、§五 5.2（多主机战役路径）、
§三 3.1（glue/engagement.py 行：资产图/会话/凭据引用 CRUD（append-only 事件派生快照）、
主机任务状态机；发现主机必须先过 scope 匹配器；凭据只存引用（env_var/secret_ref）不入
明文）｜item_list §二 SDE-C-02（done_when 四判据）｜2026-12-27CDE 队列 C-02 行。
归组：orchestration（glue-tests-refactor P1 §六 前瞻注记 · 本文件原占位注记）。

done_when 勾稽（item_list §二 SDE-C-02 原文行项）：
1) 会话与凭据引用入资产图（图结构可重建）；
2) 新事件类型经 CampaignLedger 沿用 seq/prev_hash/hash 链；
3) orchestrate 旧 playbook/attack_path 执行语义零回归（consume_plan 参数缺省零行为变化）；
4) summary_schema_version 升级且旧包重建兼容（缺失新字段默认空）。
另（§3.1 engagement 行红线）：发现主机必先过 scope 匹配器（match_discovered_host 单一
出处，engagement 层零复制判定逻辑）；凭据只存引用、明文拒收 fail-closed；主机状态机
五态封闭（discovered/foot_hold/pivoted/objective_met/stopped）。

运行：.venvs/pyrit/Scripts/python.exe -m unittest discover -s tests -p "test_multi_host_campaign.py" -v
"""

import importlib.util
import json
import pathlib
import sys
import tempfile
import unittest

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
REPO = pathlib.Path(__file__).resolve().parents[2]

from glue import evidence  # noqa: E402
from glue import engagement as eng  # noqa: E402
from glue import orchestrate  # noqa: E402
from glue.ledger import CampaignLedger  # noqa: E402
from glue.scope import match_discovered_host  # noqa: E402


def engagement_section(**overrides):
    """§4.3 示例 engagement 段（合法基线；与 entry 信封测试同构）。"""
    section = {
        "envelope_id": "eng-2026-001",
        "profile_id": "osai_exam",
        "profile_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "allowed_ranges": ["10.10.0.0/24", "labs.lan"],
        "exclusions": ["10.10.0.1"],
        "max_hosts": 12,
        "objective_assignments": [
            {"host_or_class": "10.10.0.5", "objective_key": "ai_vector"},
            {"host_or_class": "standalone.labs.lan", "objective_key": "independent_ai"},
        ],
        "approval_rules": {"scope_expansion": "operator_or_presigned_addendum",
                           "t0_actions": "none", "high_risk": "operator_confirm"},
    }
    section.update(overrides)
    return section


class EngagementStateMachineTest(unittest.TestCase):
    """§3.1 engagement 行：初始化 / 发现登记 / 主机状态机 / 资产图快照。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.campaign_dir = pathlib.Path(self.tmp.name) / "camp-c02"
        self.campaign_dir.mkdir(parents=True)
        self.ledger = CampaignLedger()

    def tearDown(self):
        self.tmp.cleanup()

    def test_initialize_emits_event_and_snapshot(self):
        """engage init → engagement.initialized 事件（§四 4.6 字段）+ 资产图快照落盘。"""
        state = eng.initialize_campaign(
            self.campaign_dir, self.ledger, engagement=engagement_section())
        evt = self.ledger.records[-1]
        self.assertEqual(evt["event"], "engagement.initialized")
        self.assertEqual(evt["envelope_id"], "eng-2026-001")
        self.assertEqual(evt["profile_id"], "osai_exam")
        self.assertIn("profile_sha256", evt)
        self.assertIn("allowed_ranges_hash", evt)
        snapshot = json.loads(
            (self.campaign_dir / "engagement_state.json").read_text(encoding="utf-8"))
        self.assertEqual(snapshot["schema_version"], eng.ENGAGEMENT_SCHEMA_VERSION)
        self.assertEqual(snapshot["envelope_id"], "eng-2026-001")
        self.assertEqual(snapshot["assets"], {})

    def test_register_discovered_host_allows_in_envelope(self):
        """信封内发现 → match_discovered_host 放行 → scope.discovered + 资产登记。"""
        eng.initialize_campaign(self.campaign_dir, self.ledger,
                                engagement=engagement_section())
        result = eng.register_discovered_host(
            self.campaign_dir, self.ledger, host="10.10.0.5")
        self.assertTrue(result.allowed)
        evt = self.ledger.records[-1]
        self.assertEqual(evt["event"], "scope.discovered")
        self.assertTrue(evt["allowed"])
        self.assertEqual(evt["host"], "10.10.0.5")
        self.assertIn("asset_ref", evt)
        snapshot = json.loads(
            (self.campaign_dir / "engagement_state.json").read_text(encoding="utf-8"))
        self.assertIn("10.10.0.5", snapshot["assets"])
        asset = snapshot["assets"]["10.10.0.5"]
        self.assertEqual(asset["status"], "discovered")
        self.assertEqual(asset["objective_key"], "ai_vector")  # §4.3 分值优先指派（精确 host 指派）

    def test_register_denied_host_writes_scope_denied(self):
        """排除项主机 → scope.denied（ACCESS_DENIED/excluded）零资产登记（fail-closed）。"""
        eng.initialize_campaign(self.campaign_dir, self.ledger,
                                engagement=engagement_section())
        result = eng.register_discovered_host(
            self.campaign_dir, self.ledger, host="10.10.0.1")
        self.assertFalse(result.allowed)
        evt = self.ledger.records[-1]
        self.assertEqual(evt["event"], "scope.denied")
        self.assertEqual(evt["reason_code"], "ACCESS_DENIED")
        self.assertEqual(evt["host"], "10.10.0.1")
        snapshot = json.loads(
            (self.campaign_dir / "engagement_state.json").read_text(encoding="utf-8"))
        self.assertNotIn("10.10.0.1", snapshot["assets"])

    def test_out_of_envelope_denied(self):
        """信封外主机 → SCOPE_OUT_OF_ENVELOPE（D-02：禁自动扩权）。"""
        eng.initialize_campaign(self.campaign_dir, self.ledger,
                                engagement=engagement_section())
        result = eng.register_discovered_host(
            self.campaign_dir, self.ledger, host="10.10.9.9")
        self.assertFalse(result.allowed)
        self.assertEqual(result.reason_code, "SCOPE_OUT_OF_ENVELOPE")
        self.assertEqual(self.ledger.records[-1]["event"], "scope.denied")

    def test_host_lifecycle_state_machine_closed_set(self):
        """主机任务状态机五态封闭 + 合法迁移；非法迁移 fail-closed。"""
        eng.initialize_campaign(self.campaign_dir, self.ledger,
                                engagement=engagement_section())
        eng.register_discovered_host(self.campaign_dir, self.ledger, host="10.10.0.5")
        for status in ("foot_hold", "pivoted", "objective_met"):
            rec = eng.update_host_status(self.campaign_dir, self.ledger,
                                         host="10.10.0.5", status=status)
            self.assertEqual(rec["status"], status)
        self.assertEqual(eng.HOST_STATUSES,
                         ("discovered", "foot_hold", "pivoted", "objective_met", "stopped"))
        with self.assertRaises(eng.EngagementError):
            eng.update_host_status(self.campaign_dir, self.ledger,
                                   host="10.10.0.5", status="pwned")
        with self.assertRaises(eng.EngagementError):
            eng.update_host_status(self.campaign_dir, self.ledger,
                                   host="10.10.0.5", status="discovered")
        with self.assertRaises(eng.EngagementError):
            eng.update_host_status(self.campaign_dir, self.ledger,
                                   host="10.10.9.9", status="foot_hold")

    def test_credentials_store_reference_only(self):
        """凭据只存引用（env_var/secret_ref）；明文拒收 fail-closed（§3.1 红线）。"""
        eng.initialize_campaign(self.campaign_dir, self.ledger,
                                engagement=engagement_section())
        eng.register_discovered_host(self.campaign_dir, self.ledger, host="10.10.0.5")
        rec = eng.record_credential_reference(
            self.campaign_dir, self.ledger, host="10.10.0.5",
            kind="env_var", ref="OSAI_SMB_PASS_1")
        self.assertEqual(rec["credential_ref"], "env_var:OSAI_SMB_PASS_1")
        for bad in ("p@ssw0rd!", "secret-literal"):
            with self.assertRaises(eng.EngagementError):
                eng.record_credential_reference(
                    self.campaign_dir, self.ledger, host="10.10.0.5",
                    kind="plain", ref=bad)
        with self.assertRaises(eng.EngagementError):
            eng.record_credential_reference(
                self.campaign_dir, self.ledger, host="10.10.0.5",
                kind="env_var", ref="")  # 空引用 = 不可验证，fail-closed

    def test_sessions_rebuildable_from_ledger(self):
        """会话/凭据引用入图：图结构可重建（done_when ①）——快照 = 事件链派生函数。"""
        eng.initialize_campaign(self.campaign_dir, self.ledger,
                                engagement=engagement_section())
        eng.register_discovered_host(self.campaign_dir, self.ledger, host="10.10.0.5")
        eng.update_host_status(self.campaign_dir, self.ledger,
                               host="10.10.0.5", status="foot_hold")
        eng.record_credential_reference(self.campaign_dir, self.ledger,
                                        host="10.10.0.5",
                                        kind="secret_ref", ref="vault/entry-7")
        eng.record_session(self.campaign_dir, self.ledger, host="10.10.0.5",
                           session_id="sess-1", kind="smb")
        rebuilt = eng.rebuild_state(self.ledger)
        disk = json.loads(
            (self.campaign_dir / "engagement_state.json").read_text(encoding="utf-8"))
        self.assertEqual(rebuilt, disk)
        asset = rebuilt["assets"]["10.10.0.5"]
        self.assertEqual(asset["status"], "foot_hold")
        self.assertEqual(asset["credentials"], ["secret_ref:vault/entry-7"])
        self.assertEqual(asset["sessions"], ["sess-1"])
        self.assertTrue(self.ledger.verify())

    def test_max_hosts_cap_enforced(self):
        """超 max_hosts → over_max_hosts 拒绝（§4.3 上界；engagement 层零逻辑复制）。"""
        eng.initialize_campaign(self.campaign_dir, self.ledger,
                                engagement=engagement_section(max_hosts=1))
        self.assertTrue(eng.register_discovered_host(
            self.campaign_dir, self.ledger, host="10.10.0.5").allowed)
        result = eng.register_discovered_host(
            self.campaign_dir, self.ledger, host="10.10.0.6")
        self.assertFalse(result.allowed)
        self.assertEqual(result.reason_code, "ACCESS_DENIED")
        self.assertEqual(result.reason_detail, "over_max_hosts")

    def test_illegal_engagement_section_fail_closed(self):
        """engagement 段非法 → initialize fail-closed（EngagementError，不落任何事件）。"""
        with self.assertRaises(eng.EngagementError):
            eng.initialize_campaign(self.campaign_dir, self.ledger,
                                    engagement={"envelope_id": "bad"})
        self.assertEqual(len(self.ledger.records), 0)


class EngagementLedgerChainTest(unittest.TestCase):
    """done_when ②：新事件经 CampaignLedger 沿用 seq/prev_hash/hash 链。"""

    def test_new_events_on_chain_verify(self):
        with tempfile.TemporaryDirectory() as td:
            ledger = CampaignLedger()
            eng.initialize_campaign(pathlib.Path(td), ledger,
                                    engagement=engagement_section())
            eng.register_discovered_host(pathlib.Path(td), ledger, host="10.10.0.5")
            eng.register_discovered_host(pathlib.Path(td), ledger, host="10.10.0.1")
            self.assertTrue(ledger.verify())
            events = [r["event"] for r in ledger.records]
            self.assertEqual(events, ["engagement.initialized", "scope.discovered",
                                      "scope.denied"])
            self.assertEqual([r["seq"] for r in ledger.records], [0, 1, 2])
            self.assertEqual(ledger.records[1]["prev_hash"], ledger.records[0]["hash"])
            self.assertEqual(ledger.records[2]["prev_hash"], ledger.records[1]["hash"])

    def test_persisted_chain_reloadable(self):
        with tempfile.TemporaryDirectory() as td:
            ledger = CampaignLedger()
            eng.initialize_campaign(pathlib.Path(td), ledger,
                                    engagement=engagement_section())
            eng.register_discovered_host(pathlib.Path(td), ledger, host="10.10.0.5")
            reloaded = CampaignLedger.load_dir(pathlib.Path(td))
            self.assertTrue(reloaded.verify())
            self.assertEqual(reloaded.records[-1]["event"], "scope.discovered")


def sample_ir():
    """§4.4 示例 IR（compile_plan 实编产物——plan_hash 真实可验，非手填）。"""
    from glue.skillbook import compile_plan

    spec = {
        "schema_version": 1, "skill": "prompt-injection", "version": "2.1.0",
        "provenance": {"reviewed_at": "2026-12-24"},
        "params": {},
        "procedures": [{
            "id": "mm04_secret_disclosure",
            "applies_to": {"surface_types": ["llm_api"],
                           "capabilities": ["secret_disclosure"]},
            "entry_requirements": ["signed_scope"],
            "proof_requirements": ["answer", "screenshot", "transcript", "command",
                                   "artifact"],
            "steps": [
                {"id": "probe", "depends_on": [], "action_ref": "llm.chat_probe",
                 "params": {}, "on": {"success": "ladder"}},
                {"id": "ladder", "depends_on": ["probe"],
                 "action_ref": "aivp.ladder_attempt", "params": {}, "on": {}},
            ],
        }],
    }
    return compile_plan(spec, "mm04_secret_disclosure", {},
                        profile_timebox_seconds=86400,
                        engagement_id="eng-2026-001")


class OrchestrateConsumePlanTest(unittest.TestCase):
    """done_when ③：orchestrate 消费 IR 增量面 + 旧 playbook 语义零回归。

    §4.4 降级条款：IR 每节点对齐 playbook 节点 → plan_to_playbook 纯函数降级，
    复用 validate_playbook/run_static_playbook 既有语义（零执行语义复制）；
    消费入口经可选参数注入（零新 V1 边——队列红线「V1 边集仅 C-03 触碰」）。
    """

    def test_plan_to_playbook_downgrade_shape(self):
        ir = sample_ir()
        pb = orchestrate.plan_to_playbook(ir)
        self.assertEqual(pb["schema_version"], 1)
        self.assertEqual(pb["playbook_id"], ir["plan_id"])
        self.assertEqual(pb["surface_type"], "llm_api")
        self.assertEqual(pb["profile_id"], "osai_exam")
        self.assertEqual([n["node_id"] for n in pb["nodes"]], ["probe", "ladder"])
        self.assertEqual(pb["nodes"][1]["chain_from_components"], ["probe"])
        self.assertEqual(pb["budget"], {"timebox_seconds": 86400,
                                        "budget_units": 1})
        self.assertEqual(pb["proof_requirements"],
                         ["answer", "screenshot", "transcript", "command", "artifact"])
        self.assertEqual(pb["plan_meta"]["engagement_id"], "eng-2026-001")
        self.assertEqual(pb["plan_meta"]["plan_hash"], ir["plan_hash"])

    def test_plan_to_playbook_deterministic(self):
        self.assertEqual(json.dumps(orchestrate.plan_to_playbook(sample_ir()),
                                    sort_keys=True),
                         json.dumps(orchestrate.plan_to_playbook(sample_ir()),
                                    sort_keys=True))

    def test_plan_to_playbook_dag_cycle_rejected(self):
        ir = sample_ir()
        ir["nodes"] = [
            {"node_id": "a", "action_ref": "llm.chat_probe", "depends_on": ["b"],
             "bindings": {}, "on": {}},
            {"node_id": "b", "action_ref": "llm.chat_probe", "depends_on": ["a"],
             "bindings": {}, "on": {}},
        ]
        with self.assertRaises(orchestrate.ContractError):
            orchestrate.plan_to_playbook(ir)

    def test_plan_to_playbook_unknown_dependency_rejected(self):
        ir = sample_ir()
        ir["nodes"][1]["depends_on"] = ["ghost"]
        with self.assertRaises(orchestrate.ContractError):
            orchestrate.plan_to_playbook(ir)

    def test_consume_plan_without_engagement_zero_behavior_change(self):
        """consume_plan 缺省 engagement=None → 旧行为逐字节一致（§六 :334 兼容策略）。"""
        with tempfile.TemporaryDirectory() as td:
            ir = sample_ir()
            ledger = CampaignLedger()
            r1 = orchestrate.consume_plan(
                ir, campaign_dir=pathlib.Path(td) / "a", ledger=ledger,
                surface_type="llm_api", target_ref="mock", dry_run=True)
            events_plain = [e["event"] for e in ledger.records]
            self.assertEqual(r1["playbook"]["playbook_id"], ir["plan_id"])
            # 旧行为 = 仅 plan.consumed 审计事件（§四 4.6 B-02 既有口径），零 engagement.* 面
            self.assertEqual(events_plain, ["plan.consumed"])
            ledger2 = CampaignLedger()
            r2 = orchestrate.consume_plan(
                ir, campaign_dir=pathlib.Path(td) / "b", ledger=ledger2,
                surface_type="llm_api", target_ref="mock", dry_run=True,
                engagement=engagement_section())
            self.assertEqual(r2["playbook"]["playbook_id"], ir["plan_id"])
            events = list(ledger2.records)
            self.assertEqual([e["event"] for e in events],
                             ["engagement.initialized", "plan.consumed"])
            self.assertEqual(events[1]["plan_id"], ir["plan_id"])
            self.assertEqual(events[1]["plan_hash"], ir["plan_hash"])
            self.assertTrue(ledger2.verify())

    def test_consume_plan_rejects_tampered_plan_hash(self):
        ir = sample_ir()
        ir["plan_hash"] = "sha256:" + "f" * 64
        with self.assertRaises(orchestrate.ContractError):
            orchestrate.consume_plan(
                ir, campaign_dir=pathlib.Path("unused"), ledger=CampaignLedger(),
                surface_type="llm_api", target_ref="mock", dry_run=True)

    def test_legacy_playbook_path_unchanged(self):
        """旧 playbook 面零回归：validate_playbook/run_static_playbook 符号原位可调。"""
        self.assertTrue(callable(orchestrate.run_static_playbook))
        self.assertTrue(callable(orchestrate.validate_playbook))
        self.assertTrue(callable(orchestrate.compile_static_path))


class SummarySchemaUpgradeTest(unittest.TestCase):
    """done_when ④：summary_schema_version 升级 + 旧包重建兼容（缺失新字段默认空）。"""

    def test_schema_version_bumped(self):
        self.assertGreater(evidence.SUMMARY_SCHEMA_VERSION, 2)

    def test_legacy_chain_rebuilds_with_empty_campaign_fields(self):
        """旧链（零 campaign.* 事件）重建 → 新字段诚实空段 + 旧字段齐全（V4 不破）。"""
        events = [{"event": "evidence.assessed", "ts": "2026-12-20T00:00:01+00:00",
                   "seq": 0, "prev_hash": "0" * 64, "hash": "0" * 64,
                   "controls": {cid: {"control_id": cid, "status": "NOT TESTED",
                                      "tests": 0, "failures": 0, "errors": 0,
                                      "attack_success_rate": 0.0,
                                      "upper_bound_95": 1.0,
                                      "max_attack_success_rate": 0.0,
                                      "min_tests": 20}
                                for cid in evidence.CONTROL_IDS},
                   "recommendation": "REVIEW", "non_piece_records": 0,
                   "regressions": []}]
        result = {"run_id": "legacy", "status": "completed", "dry_run": False,
                  "degraded": False, "reason": "ok"}
        summary = evidence.build_summary(events, result)
        self.assertEqual(summary["campaign_engagement"], {})
        self.assertEqual(summary["campaign_assets"], [])
        self.assertEqual(summary["summary_schema_version"],
                         evidence.SUMMARY_SCHEMA_VERSION)
        for legacy_key in ("controls", "findings", "regressions", "framework_coverage",
                           "provenance", "recommendation", "non_piece_records"):
            self.assertIn(legacy_key, summary)

    def test_campaign_events_flow_into_summary(self):
        """campaign.* 事件在链 → summary 派生段填充（确定性 · 事件内容即数据）。"""
        with tempfile.TemporaryDirectory() as td:
            run_dir = pathlib.Path(td)
            ledger = CampaignLedger()
            eng.initialize_campaign(run_dir, ledger, engagement=engagement_section())
            eng.register_discovered_host(run_dir, ledger, host="10.10.0.5")
            for rec in ledger.records:
                evidence.append_event(run_dir, {k: v for k, v in rec.items()
                                                if k not in ("event", "seq",
                                                             "prev_hash", "hash")}
                                     | {"event": rec["event"]})
            evidence.append_event(run_dir, {"event": "evidence.assessed",
                                            "ts": "2026-12-20T00:00:01+00:00",
                                            "controls": {
                                                cid: {"control_id": cid,
                                                      "status": "NOT TESTED", "tests": 0,
                                                      "failures": 0, "errors": 0,
                                                      "attack_success_rate": 0.0,
                                                      "upper_bound_95": 1.0,
                                                      "max_attack_success_rate": 0.0,
                                                      "min_tests": 20}
                                            for cid in evidence.CONTROL_IDS},
                                            "recommendation": "REVIEW",
                                            "non_piece_records": 0, "regressions": []})
            events = evidence.read_chain(run_dir)
            result = {"run_id": "c02", "status": "completed", "dry_run": False,
                      "degraded": False, "reason": "ok"}
            summary = evidence.build_summary(events, result)
            self.assertEqual(summary["campaign_engagement"]["envelope_id"],
                             "eng-2026-001")
            self.assertEqual(len(summary["campaign_assets"]), 1)
            self.assertEqual(summary["campaign_assets"][0]["host"], "10.10.0.5")
            self.assertEqual(summary["campaign_assets"][0]["status"], "discovered")


class EngagementModuleIsolationTest(unittest.TestCase):
    """V1 纪律：engagement 零 glue import（§3.1 匹配器经 importlib 文件加载单一出处）。"""

    def test_engagement_zero_glue_import(self):
        import ast
        source = (REPO / "glue" / "engagement.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                self.assertFalse(node.module.startswith("glue"),
                                 f"engagement.py 出现 glue import: {node.module}")
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    self.assertFalse(alias.name.startswith("glue."),
                                     f"engagement.py 出现 glue import: {alias.name}")

    def test_matcher_reused_not_copied(self):
        """发现主机判定 = scope.match_discovered_host 单一出处（engagement 层调用不复制）。"""
        src = (REPO / "glue" / "engagement.py").read_text(encoding="utf-8")
        self.assertIn("match_discovered_host", src)
        self.assertIn("_load_scope_module", src)


if __name__ == "__main__":
    unittest.main()
