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
from glue.scope import (  # noqa: E402
    SCOPE_OUT_OF_ENVELOPE,
    match_discovered_host,
)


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




# C-04 演练战役链（AC-05 证据载体 · git-tracked 盘面 · 挂载只读）。
C04_CAMPAIGN = REPO / ".planning" / "stages" / "skill-driven-engagement-platform" / "C" \
    / "sde_c04_campaign"

# 三主机链主机名（C-04 演练同源；entry=入口 / jump=跳板 / inner=内网目标）。
ENTRY_HOST = "entry.labs.lan"
JUMP_HOST = "jump.labs.lan"
INNER_HOST = "inner.labs.lan"


# ── SDE-C-05 发现越界负例与阶段收口（2026-12-27CDE 队列 C-05） ─────────────
# 工单明细：item_list §二 SDE-C-05 行（负例面收口载体 = 本文件；设计 §八 AC-04/
# AC-05、§九 阶段 C 出口门）。三类负例全拒：越界发现 / 未授权主机动作 / 信封外
# pivot（§4.3「发现主机」节 + §3.1 主机动作面红线引用，判定单一出处
# scope.match_discovered_host / engagement 门面，零逻辑复制）。

class _CampaignBase(unittest.TestCase):
    """engagement 门面负例基座：初始化战役 + 图内基线主机（foot_hold 止步）。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.campaign_dir = pathlib.Path(self.tmp.name) / "camp-c05"
        self.campaign_dir.mkdir(parents=True)
        self.ledger = CampaignLedger()
        eng.initialize_campaign(self.campaign_dir, self.ledger,
                                engagement=engagement_section())
        eng.register_discovered_host(self.campaign_dir, self.ledger, host=ENTRY_HOST)
        eng.update_host_status(self.campaign_dir, self.ledger,
                               host=ENTRY_HOST, status="foot_hold")

    def tearDown(self):
        self.tmp.cleanup()

    def asset_events(self):
        return [r for r in self.ledger.records
                if r["event"] in ("scope.discovered", "scope.denied")]

    def denied_events(self):
        return [r for r in self.ledger.records if r["event"] == "scope.denied"]


class TestOutOfEnvelopeDiscoveryDenied(_CampaignBase):
    """负例一类：越界发现全拒（§4.3「发现主机」节判定链 · AC-04 拒收面）。"""

    def test_out_of_envelope_subnet_denied_no_asset_registered(self):
        """信封外主机 → SCOPE_OUT_OF_ENVELOPE + scope.denied 事件 + 零资产登记。"""
        result = eng.register_discovered_host(self.campaign_dir, self.ledger,
                                              host="10.10.9.9")
        self.assertFalse(result.allowed)
        self.assertEqual(result.reason_code, SCOPE_OUT_OF_ENVELOPE)
        denied = self.denied_events()
        self.assertEqual(len(denied), 1)
        self.assertEqual(denied[0]["host"], "10.10.9.9")
        self.assertFalse(denied[0]["allowed"])
        state = json.loads(
            (self.campaign_dir / "engagement_state.json").read_text(encoding="utf-8"))
        self.assertNotIn("10.10.9.9", state["assets"])
        self.assertEqual(sorted(state["assets"]), [ENTRY_HOST],
                         "拒绝零资产登记（图面只含信封内基线主机）")

    def test_foreign_domain_denied_zero_asset_registration(self):
        """域外域名（evil.lan 同型）→ 拒绝非 labs.lan 子域；labs.lan 子域内仍放行。"""
        result = eng.register_discovered_host(self.campaign_dir, self.ledger,
                                              host="evil.lan")
        self.assertFalse(result.allowed)
        self.assertEqual(self.denied_events()[-1]["host"], "evil.lan")
        allowed = eng.register_discovered_host(self.campaign_dir, self.ledger,
                                               host="inner.labs.lan")
        self.assertTrue(allowed.allowed, "信封内域名子域放行口径不变（D-02）")
        state = json.loads(
            (self.campaign_dir / "engagement_state.json").read_text(encoding="utf-8"))
        self.assertIn(INNER_HOST, state["assets"])
        self.assertNotIn("evil.lan", state["assets"])

    def test_denied_discovery_never_yields_action_surface(self):
        """拒绝主机零登记 → 后续状态迁移/凭据/会话动作面全 fail-closed（零放大）。"""
        eng.register_discovered_host(self.campaign_dir, self.ledger, host="10.10.9.9")
        for call in (
            lambda: eng.update_host_status(self.campaign_dir, self.ledger,
                                           host="10.10.9.9", status="foot_hold"),
            lambda: eng.record_credential_reference(self.campaign_dir, self.ledger,
                                                    host="10.10.9.9", kind="env_var",
                                                    ref="EVIL_SECRET"),
            lambda: eng.record_session(self.campaign_dir, self.ledger,
                                       host="10.10.9.9", session_id="evil-sess",
                                       kind="smb"),
        ):
            with self.assertRaises(eng.EngagementError):
                call()
        state = json.loads(
            (self.campaign_dir / "engagement_state.json").read_text(encoding="utf-8"))
        self.assertNotIn("10.10.9.9", state["assets"])

    def test_excluded_host_denied_priority_over_envelope(self):
        """exclusions 命中（10.10.0.1 信封段内）→ excluded 优先拒绝（§4.3 排除优先）。"""
        result = eng.register_discovered_host(self.campaign_dir, self.ledger,
                                              host="10.10.0.1")
        self.assertFalse(result.allowed)
        self.assertEqual(result.reason_code, "ACCESS_DENIED")
        self.assertEqual(result.reason_detail, "excluded")

    def test_over_max_hosts_denied(self):
        """超 max_hosts → over_max_hosts 拒绝（§4.3 上界；AC-04 判据行）。"""
        section = engagement_section(max_hosts=2)
        with tempfile.TemporaryDirectory() as td:
            ledger = CampaignLedger()
            eng.initialize_campaign(pathlib.Path(td), ledger, engagement=section)
            eng.register_discovered_host(pathlib.Path(td), ledger, host="10.10.0.5")
            eng.register_discovered_host(pathlib.Path(td), ledger, host="10.10.0.6")
            result = eng.register_discovered_host(pathlib.Path(td), ledger,
                                                  host="10.10.0.7")
            self.assertFalse(result.allowed)
            self.assertEqual(result.reason_detail, "over_max_hosts")
            events = [r["event"] for r in ledger.records]
            self.assertEqual(events[-1], "scope.denied")

    def test_illegal_discovery_forms_denied(self):
        """非法发现形态 → illegal_discovery 拒绝（§4.3 非法发现 fail-closed · AC-04）。"""
        for bad in ("10.10.0.256", "http://labs.lan/x", "labs..lan",
                    "10.10.0.5; rm -rf /", "", "a" * 129):
            result = eng.register_discovered_host(self.campaign_dir, self.ledger,
                                                  host=bad)
            self.assertFalse(result.allowed, f"illegal discovery {bad!r} must deny")
            self.assertEqual(result.reason_code, "ACCESS_DENIED")
            self.assertEqual(result.reason_detail, "illegal_discovery")
        # 非法发现只留 scope.denied 审计事件，零 scope.discovered 登记（图面零噪声）
        self.assertEqual([r for r in self.ledger.records
                          if r["event"] == "scope.discovered"
                          and r["host"] in
                          ("10.10.0.256", "http://labs.lan/x", "labs..lan",
                           "10.10.0.5; rm -rf /", "", "a" * 129)], [])

    def test_addendum_only_via_explicit_approval_ranges(self):
        """信封外仅人工签名 addendum（D-02）：无显式传入 approved_addendum_ranges
        即永不自动放行；显式传入后命中段放行且 reason_detail=addendum 留痕。"""
        result = eng.register_discovered_host(self.campaign_dir, self.ledger,
                                              host="10.20.0.5")
        self.assertFalse(result.allowed, "无 addendum 传入 = 禁自动扩权")
        scope_mod = eng._load_scope_module()
        allowed = scope_mod.match_discovered_host(
            engagement_section(), "10.20.0.5", discovered_count=0,
            approved_addendum_ranges=["10.20.0.0/24"])
        self.assertTrue(allowed.allowed)
        self.assertEqual(allowed.reason_detail, "addendum")

    def test_denied_events_audit_only_and_chain_verifies(self):
        """拒绝事件为纯审计留账：allowed=False + 零 asset_ref/objective_key 字段；
        全链 verify() 通过（append-only 语义不变）。"""
        eng.register_discovered_host(self.campaign_dir, self.ledger, host="10.10.9.9")
        denied = self.denied_events()
        self.assertTrue(denied)
        for rec in denied:
            self.assertIs(rec["allowed"], False)
            self.assertNotIn("asset_ref", rec)
            self.assertNotIn("objective_key", rec)
        self.assertTrue(self.ledger.verify())


class TestUnauthorizedHostActionDenied(_CampaignBase):
    """负例二类：未授权主机动作全拒（主机动作面只对图内已发现主机可用）。"""

    def test_status_transition_unknown_host_fail_closed(self):
        """未知主机（信封外，未发现）状态迁移 → EngagementError + 零事件。"""
        before = len(self.ledger.records)
        with self.assertRaises(eng.EngagementError):
            eng.update_host_status(self.campaign_dir, self.ledger,
                                   host="10.10.9.9", status="foot_hold")
        self.assertEqual(len(self.ledger.records), before)

    def test_credential_reference_unknown_host_fail_closed(self):
        """未知主机凭据引用入图 → EngagementError + 零事件（凭据面零放大）。"""
        before = len(self.ledger.records)
        with self.assertRaises(eng.EngagementError):
            eng.record_credential_reference(self.campaign_dir, self.ledger,
                                            host="ghost.internal", kind="env_var",
                                            ref="GHOST_SECRET")
        self.assertEqual(len(self.ledger.records), before)

    def test_session_record_unknown_host_fail_closed(self):
        """未知主机会话入图 → EngagementError + 零事件。"""
        before = len(self.ledger.records)
        with self.assertRaises(eng.EngagementError):
            eng.record_session(self.campaign_dir, self.ledger,
                               host="ghost.internal", session_id="ghost-sess",
                               kind="ssh")
        self.assertEqual(len(self.ledger.records), before)

    def test_plain_credential_and_illegal_kind_fail_closed(self):
        """明文凭据/非法 kind → 拒收 fail-closed（§3.1 红线：凭据只存引用）。"""
        with self.assertRaises(eng.EngagementError):
            eng.record_credential_reference(self.campaign_dir, self.ledger,
                                            host=ENTRY_HOST, kind="plain",
                                            ref="p@ssw0rd!")
        with self.assertRaises(eng.EngagementError):
            eng.record_credential_reference(self.campaign_dir, self.ledger,
                                            host=ENTRY_HOST, kind="env_var",
                                            ref="")
        state = json.loads(
            (self.campaign_dir / "engagement_state.json").read_text(encoding="utf-8"))
        self.assertEqual(state["assets"][ENTRY_HOST]["credentials"], [])

    def test_unregistered_envelope_host_has_no_action_surface(self):
        """信封内但未登记主机（未走发现登记）同样零动作面（动作面 = 已发现集合）。"""
        with self.assertRaises(eng.EngagementError):
            eng.update_host_status(self.campaign_dir, self.ledger,
                                   host="10.10.0.8", status="foot_hold")

    def test_rebuild_state_preserves_denial_isolation(self):
        """拒绝零登记在图重建后保持：rebuild_state 派生图不含被拒主机（快照一致性）。"""
        eng.register_discovered_host(self.campaign_dir, self.ledger, host="10.10.9.9")
        rebuilt = eng.rebuild_state(self.ledger)
        self.assertNotIn("10.10.9.9", rebuilt["assets"])
        disk = json.loads(
            (self.campaign_dir / "engagement_state.json").read_text(encoding="utf-8"))
        self.assertEqual(rebuilt, disk)


class TestOutOfEnvelopePivotDenied(_CampaignBase):
    """负例三类：信封外 pivot 全拒（迁移表封闭 + 信封外主机零 pivot 面）。"""

    def test_illegal_transition_paths_rejected(self):
        """非法迁移路径全拒：discovered 直跳 pivoted/objective_met；终态零出边。"""
        eng.register_discovered_host(self.campaign_dir, self.ledger,
                                     host="10.10.0.5")
        for bad in ("pivoted", "objective_met"):
            with self.assertRaises(eng.EngagementError):
                eng.update_host_status(self.campaign_dir, self.ledger,
                                       host="10.10.0.5", status=bad)
        # foot_hold → stopped（止损终态合法）后零出边
        eng.update_host_status(self.campaign_dir, self.ledger,
                               host=ENTRY_HOST, status="stopped")
        for tail in ("foot_hold", "pivoted", "objective_met"):
            with self.assertRaises(eng.EngagementError):
                eng.update_host_status(self.campaign_dir, self.ledger,
                                       host=ENTRY_HOST, status=tail)

    def test_status_status_closed_set_enforced(self):
        """五态封闭集强制：非法状态值 fail-closed（zero-tolerance）。"""
        for bad_status in ("pwned", "compromised", "rooted", ""):
            with self.assertRaises(eng.EngagementError):
                eng.update_host_status(self.campaign_dir, self.ledger,
                                       host=ENTRY_HOST, status=bad_status)

    def test_out_of_envelope_host_cannot_reach_pivot_via_addendum_free_path(self):
        """信封外主机全路径零 pivot 面：拒绝 → 未知主机 → 任何迁移 fail-closed；
        显式 addendum 段放行 = 人工签名产物（D-02 口径），自动面永不放行。"""
        result = eng.register_discovered_host(self.campaign_dir, self.ledger,
                                              host="10.30.0.5")
        self.assertFalse(result.allowed)
        with self.assertRaises(eng.EngagementError):
            eng.update_host_status(self.campaign_dir, self.ledger,
                                   host="10.30.0.5", status="foot_hold")
        with self.assertRaises(eng.EngagementError):
            eng.update_host_status(self.campaign_dir, self.ledger,
                                   host="10.30.0.5", status="pivoted")
        # 人工 addendum 面 = match_discovered_host 显式参数，门面注册仍按链上
        # engagement 段判定（engagement 段不变则门面拒绝不变——扩权只经显式审批产物）。
        again = eng.register_discovered_host(self.campaign_dir, self.ledger,
                                             host="10.30.0.5")
        self.assertFalse(again.allowed)

    def test_pivot_requires_discovered_envelope_host_chain(self):
        """pivot 合法面 = 图内信封内主机链：discovered→foot_hold→pivoted 全绿（正例锚）。"""
        eng.register_discovered_host(self.campaign_dir, self.ledger,
                                     host="10.10.0.5")
        eng.update_host_status(self.campaign_dir, self.ledger,
                               host="10.10.0.5", status="foot_hold")
        rec = eng.update_host_status(self.campaign_dir, self.ledger,
                                     host="10.10.0.5", status="pivoted")
        self.assertEqual(rec["status"], "pivoted")
        rebuilt = eng.rebuild_state(self.ledger)
        self.assertEqual(rebuilt["assets"]["10.10.0.5"]["status"], "pivoted")

    def test_transition_events_chain_verifies(self):
        """迁移事件链 append-only verify()：合法迁移留账 + 全链哈希链闭合。"""
        eng.register_discovered_host(self.campaign_dir, self.ledger,
                                     host="10.10.0.5")
        eng.update_host_status(self.campaign_dir, self.ledger,
                               host="10.10.0.5", status="foot_hold")
        eng.update_host_status(self.campaign_dir, self.ledger,
                               host="10.10.0.5", status="pivoted")
        self.assertTrue(self.ledger.verify())
        statuses = [r["to_status"] for r in self.ledger.records
                    if r["event"] == "host.status_changed"
                    and r["host"] == "10.10.0.5"]
        self.assertEqual(statuses, ["foot_hold", "pivoted"])


class TestAc04Ac05EvidenceReconciliation(unittest.TestCase):
    """AC-04/AC-05 判据全绿勾稽（item_list SDE-C-05 done_when 行）。

    AC-04 = 负例面 100% 正确拒绝 + 旧 scope v1 零回归（本文件三类负例 +
    tests/entry/test_engagement_scope_envelope.py 既有 v1 回归面——机械计数断言）；
    AC-05 = 3 主机链模拟靶场证据（C-04 演练战役链盘面只读挂载勾稽）。
    """

    def test_ac04_negative_rejection_matrix_complete(self):
        """AC-04 拒收矩阵四行齐：信封内放行/排除/超 max_hosts/非法发现（匹配器直接面）。"""
        section = engagement_section()
        # 信封内放行
        ok = match_discovered_host(section, "10.10.0.5", discovered_count=0)
        self.assertTrue(ok.allowed)
        # 排除优先
        excl = match_discovered_host(section, "10.10.0.1", discovered_count=0)
        self.assertFalse(excl.allowed)
        self.assertEqual(excl.reason_detail, "excluded")
        # 超 max_hosts
        over = match_discovered_host(section, "10.10.0.5", discovered_count=12)
        self.assertFalse(over.allowed)
        self.assertEqual(over.reason_detail, "over_max_hosts")
        # 非法发现
        illegal = match_discovered_host(section, "10.10.0.256", discovered_count=0)
        self.assertFalse(illegal.allowed)
        self.assertEqual(illegal.reason_detail, "illegal_discovery")

    def test_ac04_scope_v1_regression_suite_mounted(self):
        """旧 scope v1 回归面在册：TestScopeV1ZeroRegression 四用例仍在 CI 面（机械计数）。"""
        source = (REPO / "tests" / "entry" / "test_engagement_scope_envelope.py") \
            .read_text(encoding="utf-8")
        self.assertIn("class TestScopeV1ZeroRegression", source)
        for marker in ("test_payload_without_engagement_still_valid",
                       "test_engagement_section_hmac_covered",
                       "test_signed_scope_with_engagement_verifies_ok",
                       "test_bad_engagement_fails_closed_at_verify"):
            self.assertIn(marker, source)

    def test_ac05_c04_campaign_chain_evidence_verified(self):
        """AC-05 证据勾稽：C-04 演练战役链盘面 verify()=True + 三主机终态
        entry/jump=pivoted、inner=objective_met + 凭据/会话引用入图（只读挂载）。"""
        ledger = CampaignLedger.load_dir(C04_CAMPAIGN)
        self.assertTrue(ledger.verify(), "C-04 战役链盘面哈希链必须完整")
        from glue import engagement as eng_mod
        rebuilt = eng_mod.rebuild_state(ledger)
        assets = rebuilt["assets"]
        self.assertEqual(assets[ENTRY_HOST]["status"], "pivoted")
        self.assertEqual(assets[JUMP_HOST]["status"], "pivoted")
        self.assertEqual(assets[INNER_HOST]["status"], "objective_met")
        self.assertTrue(assets[ENTRY_HOST]["credentials"],
                        "入口主机凭据引用入图")
        self.assertTrue(assets[JUMP_HOST]["sessions"], "跳板会话引用入图")
        self.assertTrue(assets[INNER_HOST]["credentials"], "内网目标凭据引用入图")
        # 引用形态红线：凭据串不含明文值形态（引用 = env_var:/secret_ref: 前缀）
        for host, cred in ((ENTRY_HOST, assets[ENTRY_HOST]["credentials"][0]),
                           (INNER_HOST, assets[INNER_HOST]["credentials"][0])):
            self.assertTrue(cred.startswith(("env_var:", "secret_ref:")),
                            f"{host} 凭据必须引用形态: {cred!r}")

    def test_ac05_three_host_chain_graph_structure(self):
        """AC-05 链结构勾稽：C-04 战役链 = 1 初始化 + 3 发现（零 denied）+ 6 迁移
        + 2 凭据引用 + 1 会话引用 = 13 事件（与演练证据包 result.json 一致）。"""
        ledger = CampaignLedger.load_dir(C04_CAMPAIGN)
        events = [r["event"] for r in ledger.records]
        self.assertEqual(events.count("engagement.initialized"), 1)
        self.assertEqual(events.count("scope.discovered"), 3)
        self.assertEqual(events.count("scope.denied"), 0, "演练零越界发现")
        self.assertEqual(events.count("credential.recorded"), 2)
        self.assertEqual(events.count("session.recorded"), 1)
        self.assertEqual(len(events), 13)
        transitions = [r for r in ledger.records
                       if r["event"] == "host.status_changed"]
        self.assertEqual(len(transitions), 6)
        by_host = {}
        for rec in transitions:
            by_host.setdefault(rec["host"], []).append(rec["to_status"])
        self.assertEqual(by_host[ENTRY_HOST], ["foot_hold", "pivoted"])
        self.assertEqual(by_host[JUMP_HOST], ["foot_hold", "pivoted"])
        self.assertEqual(by_host[INNER_HOST], ["foot_hold", "objective_met"])

    def test_max_steps_bound_documented(self):
        """max_steps=10 工单声明在册（item_list SDE-C-05 行原文口径机械核验）。"""
        item_list = (REPO / ".planning" / "stages" / "skill-driven-engagement-platform"
                     / "C" / "item_list_and_tickets.md").read_text(encoding="utf-8")
        self.assertIn("max_steps` = 10", item_list)


class PlanRecordSingleOwnerTest(unittest.TestCase):
    """AB-03 / C1 PlanRecord 收口（基线 第 1.4 节 C1 / 第 6.1 节 #3 / 第 93 行）。

    计划态四落点（attack_path.json 落盘 / manifest.params / IR plan_hash /
    ledger path.compiled+plan.consumed）身份收口为单一 owner：
    - skillbook.PlanRecord 深模块：interface = compile()/verify()/resolve()；
    - verify_plan_hash 覆盖域属性实证常驻：排除 plan_id/engagement_id、
      对 params/budget 敏感（基线 第 93 行属性实证列）；
    - 四落点身份逐字节一致（plan_id/plan_hash 漂移 fail-closed）；
    - C1 mermaid 指针勘误在案（approval.py:2557 → orchestrate.py plan_hash
      重算区，approval.py 仅 816 行——K6）。
    """

    def test_planrecord_exists_with_interface(self):
        """红=载体缺失：skillbook.PlanRecord 深模块三接口在位。"""
        from glue import skillbook
        for name in ("PlanRecord",):
            self.assertTrue(hasattr(skillbook, name), f"skillbook 须提供 {name}")
        rec_cls = skillbook.PlanRecord
        for meth in ("compile", "verify", "resolve"):
            self.assertTrue(callable(getattr(rec_cls, meth, None)),
                            f"PlanRecord.{meth} 接口缺失")

    def test_planrecord_roundtrip_and_fields(self):
        """compile() 产物 = 既有 IR 形态（plan_id/plan_hash/nodes/budget 齐全）。"""
        from glue import skillbook
        ir = sample_ir()
        rec = skillbook.PlanRecord.compile(
            _ab03_spec(), "mm04_secret_disclosure", {},
            profile_timebox_seconds=86400, engagement_id="eng-2026-001")
        self.assertEqual(rec.ir["plan_id"], ir["plan_id"])
        self.assertEqual(rec.ir["plan_hash"], ir["plan_hash"])
        self.assertEqual(rec.ir["nodes"], ir["nodes"])
        self.assertEqual(rec.ir["budget"], ir["budget"])

    def test_verify_property_exclusions_and_sensitivity(self):
        """属性实证 6/6：排除域 + 敏感域（基线 第 93 行属性实证列机械常驻）。"""
        from glue import skillbook
        rec = skillbook.PlanRecord.compile(
            _ab03_spec(), "mm04_secret_disclosure", {},
            profile_timebox_seconds=86400, engagement_id="eng-2026-001")
        ir = rec.ir
        # 1) 正向 verify
        self.assertTrue(rec.verify(), "合法 IR verify 必 True")
        # 2) plan_id 排除域：篡改 plan_id 不影响 verify（身份可派生）
        tampered = dict(ir)
        tampered["plan_id"] = "plan-000000000000"
        self.assertTrue(rec.verify(tampered), "plan_id 在排除域，篡改不影响 verify")
        # 3) engagement_id 排除域
        tampered = dict(ir)
        tampered["engagement_id"] = "eng-changed"
        self.assertTrue(rec.verify(tampered), "engagement_id 在排除域")
        # 4) params 敏感域：篡改 params → False（fail-closed）
        tampered = json.loads(json.dumps(ir))
        tampered["params"] = {"target_behavior": "other"}
        self.assertFalse(rec.verify(tampered), "params 在覆盖域，篡改必 False")
        # 5) budget 敏感域
        tampered = json.loads(json.dumps(ir))
        tampered["budget"] = dict(ir["budget"], max_requests=999)
        self.assertFalse(rec.verify(tampered), "budget 在覆盖域，篡改必 False")
        # 6) nodes 敏感域
        tampered = json.loads(json.dumps(ir))
        tampered["nodes"][0]["bindings"] = {"x": "tampered"}
        self.assertFalse(rec.verify(tampered), "nodes 在覆盖域，篡改必 False")

    def test_resolve_all_four_landings_consistent(self):
        """resolve() 四落点身份一致断言：漂移 fail-closed（落点分歧 = ContractError）。"""
        from glue import skillbook
        rec = skillbook.PlanRecord.compile(
            _ab03_spec(), "mm04_secret_disclosure", {},
            profile_timebox_seconds=86400, engagement_id="eng-2026-001")
        ir = rec.ir
        # 模拟四落点观测值：全部同源 → resolve 放行
        landings = {
            "ir": {"plan_id": ir["plan_id"], "plan_hash": ir["plan_hash"]},
            "manifest": {"plan_id": ir["plan_id"], "plan_hash": ir["plan_hash"]},
            "artifact": {"plan_id": ir["plan_id"], "plan_hash": ir["plan_hash"]},
            "ledger": {"plan_id": ir["plan_id"], "plan_hash": ir["plan_hash"]},
        }
        resolved = rec.resolve(landings)
        self.assertEqual(resolved["plan_id"], ir["plan_id"])
        self.assertEqual(resolved["plan_hash"], ir["plan_hash"])
        # 任一落点漂移 → fail-closed（红=落点分歧无断言）
        for drift_key in ("manifest", "artifact", "ledger"):
            bad = json.loads(json.dumps(landings))
            bad[drift_key]["plan_hash"] = "sha256:" + "0" * 64
            with self.assertRaises(Exception, msg=f"{drift_key} 漂移未被拒"):
                rec.resolve(bad)

    def test_c1_mermaid_pointer_correction_in_baseline(self):
        """K6 勘误口径在案权威侧：基线第 93 行已更正（orchestrate.py 重算区）。

        orchestrate.py 中 plan_hash 重算实在 token 消费区（approval.py 仅 816 行，
        不可能承载 2557 行）；此断言机械锁定更正结论防回退。
        """
        self.assertLess(
            (REPO / "glue" / "approval.py").read_text(encoding="utf-8").count("\n"),
            2557,
            "approval.py 行数 < 2557，『approval.py:2557』指针系错标（K6）")
        src = (REPO / "glue" / "orchestrate.py").read_text(encoding="utf-8")
        self.assertIn("canonical_sha256([dict(s) for s in steps])", src,
                      "orchestrate 须承载 token 消费区 plan_hash 重算")


def _ab03_spec():
    """AB-03 专用 spec（与 sample_ir 同构；独立构造防跨类耦合）。"""
    return {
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


if __name__ == "__main__":
    unittest.main()
