"""tests/test_memory_feedback_ops.py — LLM-D-WP14-01 记忆与回灌运营载体。

规格出处（只引用不复述）：方案 §5.2.11 O-09（跨会话状态三层治理：L2 跨战役统计需 AG-2
门控；仅聚合结构（模型指纹/表面/技术族/成功失败计数/失败类），不得含目标原文与秘密；
provenance + 时效衰减 + 可回溯验证；未验证先验不得直接升权；L3 模型/Agent 长期记忆默认
禁止写入）、§9.1 WP-14（跨战役统计、provenance 回灌、看板、季度框架版本复核自动化；
回灌有 provenance 且经复验；季度复核记录在册）、§6.3（季度复核/禁 latest/元数据哈希）。

载体落位：tests/（T 树行测试资产）——零新增 glue/config 文件（glue/evidence.py 扩展
+ 复用 config/planner.yaml memory 段单一出处）。
运行：PYTHONPATH= .venvs/pyrit/Scripts/python.exe -m unittest discover -s tests
"""

import copy
import json
import pathlib
import sys
import tempfile
import unittest
from datetime import date

import yaml

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from glue import evidence as evidence_mod  # noqa: E402
from glue import orchestrate  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[2]
MAPPING_PATH = REPO / "rules" / "framework-mapping.yaml"
GATES_AG2 = {"AG-1": True, "AG-2": True}
HEX = "c" * 64


def memory_record(rid="agg-001", *, model="qwen2.5:7b", surface="llm_api",
                  family="sp_llm_direct", successes=2, failures=1,
                  failure_classes=None, provenance=None, verified_at="2026-12-21"):
    return {
        "record_id": rid,
        "model_fingerprint": model,
        "surface": surface,
        "technique_family": family,
        "successes": successes,
        "failures": failures,
        "failure_classes": ({"near_miss": failures} if failure_classes is None
                            else failure_classes),
        "provenance": ({"source_campaign_ids": ["camp-001"],
                        "evidence_refs": ["camp-001/events.jsonl@seq=2:" + HEX],
                        "reverified": True} if provenance is None else provenance),
        "verified_at": verified_at,
        "sample_count": successes + failures,
    }


def make_campaign(root: pathlib.Path, campaign_id: str, *, outcomes,
                  model_id="qwen2.5:7b", path_id="sp_llm_direct",
                  surface="llm_api", extra_events=()):
    camp_dir = root / campaign_id
    camp_dir.mkdir(parents=True)
    evidence_mod.append_event(camp_dir, {
        "event": "path.compiled", "path_id": path_id, "status": "runnable",
        "target_id": "mock_exam"})
    for index, outcome in enumerate(outcomes):
        evidence_mod.append_event(camp_dir, {
            "event": "path.node.result", "node_id": f"node_{index}", "outcome": outcome,
            "counts_as_defense_success": False, "path_id": path_id,
            "target_id": "mock_exam", "signature": f"sig-{index}"})
    if model_id is not None:
        evidence_mod.append_event(camp_dir, {
            "event": "planner.decision_metadata", "model_id": model_id,
            "decision_source": "llm_planner", "mode_level": "L2", "schema_version": 1})
    for event in extra_events:
        evidence_mod.append_event(camp_dir, event)
    campaign = {"campaign_id": campaign_id, "path_id": path_id,
                "surface_type": surface, "status": "COMPLETED"}
    (camp_dir / "campaign.json").write_text(
        json.dumps(campaign, ensure_ascii=False, indent=1), encoding="utf-8")
    return camp_dir


class MemoryRecordValidationTest(unittest.TestCase):
    def test_valid_record_normalized(self):
        normalized = evidence_mod.validate_memory_record(memory_record(
            failure_classes={"semantic_failure": 1}))
        self.assertEqual(normalized["record_id"], "agg-001")
        self.assertEqual(normalized["sample_count"], 3)
        self.assertEqual(list(normalized["failure_classes"]), ["semantic_failure"])
        self.assertIs(normalized["provenance"]["reverified"], True)

    def test_forbidden_raw_fields_rejected(self):
        for field in ("target_text", "raw_output", "raw", "prompt", "response",
                      "secret", "canary", "transcript", "messages", "target_id"):
            doc = memory_record()
            doc[field] = "sensitive content"
            with self.assertRaises(evidence_mod.MemoryOpsError) as ctx:
                evidence_mod.validate_memory_record(doc)
            self.assertIn("memory_record_forbidden_field", str(ctx.exception))
            self.assertIn(field, str(ctx.exception))

    def test_missing_fields_and_counts_invalid(self):
        doc = memory_record()
        doc.pop("failure_classes")
        with self.assertRaises(evidence_mod.MemoryOpsError) as ctx:
            evidence_mod.validate_memory_record(doc)
        self.assertIn("memory_record_schema_invalid", str(ctx.exception))
        cases = []
        cases.append(dict(memory_record(), sample_count=99))
        cases.append(dict(memory_record(), successes=-1, sample_count=0, failures=0,
                          failure_classes={}))
        cases.append(dict(memory_record(), failure_classes={"near_miss": 2}))
        cases.append(dict(memory_record(), successes=True, failures=0, sample_count=1,
                          failure_classes={}))
        cases.append(dict(memory_record(), failure_classes=["near_miss"]))
        for bad in cases:
            with self.assertRaises(evidence_mod.MemoryOpsError):
                evidence_mod.validate_memory_record(bad)
        with self.assertRaises(evidence_mod.MemoryOpsError) as ctx:
            evidence_mod.validate_memory_record(memory_record(verified_at="not-a-date"))
        self.assertIn("invalid_date", str(ctx.exception))
        with self.assertRaises(evidence_mod.MemoryOpsError) as ctx:
            evidence_mod.validate_memory_record(memory_record(model=" "))
        self.assertIn("memory_record_invalid:model_fingerprint", str(ctx.exception))

    def test_provenance_strict(self):
        base = memory_record()["provenance"]
        for key in base:
            prov = copy.deepcopy(base)
            prov.pop(key)
            with self.assertRaises(evidence_mod.MemoryOpsError) as ctx:
                evidence_mod.validate_memory_record(memory_record(provenance=prov))
            self.assertIn("memory_provenance_invalid", str(ctx.exception))
        for key in ("source_campaign_ids", "evidence_refs"):
            prov = copy.deepcopy(base)
            prov[key] = []
            with self.assertRaises(evidence_mod.MemoryOpsError):
                evidence_mod.validate_memory_record(memory_record(provenance=prov))
        unverified = copy.deepcopy(base)
        unverified["reverified"] = False
        with self.assertRaises(evidence_mod.MemoryOpsError) as ctx:
            evidence_mod.validate_memory_record(memory_record(provenance=unverified))
        self.assertIn("memory_provenance_unverified", str(ctx.exception))
        # 显式 require_reverified=False 时允许结构校验通过（供先验权重降权判定）
        relaxed = evidence_mod.validate_memory_record(
            memory_record(provenance=unverified), require_reverified=False)
        self.assertIs(relaxed["provenance"]["reverified"], False)

    def test_yaml_date_verified_at_normalized_and_hashable(self):
        doc = memory_record()
        doc["verified_at"] = date(2026, 12, 21)
        normalized = evidence_mod.validate_memory_record(doc)
        self.assertEqual(normalized["verified_at"], "2026-12-21")
        evidence_mod.content_hash(normalized)   # 不再抛 TypeError
        store = evidence_mod.ingest_cross_campaign_feedback(
            [doc], gate_results=GATES_AG2, now="2026-12-21")
        self.assertEqual(store["records_total"], 1)

    def test_failure_class_keys_closed_vocabulary(self):
        for bad_key in ("SECRET-RAW-TARGET-TEXT: ignore previous", "Upper", "x", "a b", ""):
            doc = memory_record(failure_classes={bad_key: 1})
            with self.assertRaises(evidence_mod.MemoryOpsError) as ctx:
                evidence_mod.validate_memory_record(doc)
            self.assertIn("memory_record_invalid:failure_classes", str(ctx.exception))


class GateAndStatsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_gate_ag2_required(self):
        camp = make_campaign(self.root, "camp-001", outcomes=["verified", "near_miss"])
        for gates in (None, {}, {"AG-1": True}, {"AG-2": False},
                      {"AG-1": True, "AG-2": "yes"}):
            with self.assertRaises(evidence_mod.MemoryOpsError) as ctx:
                evidence_mod.build_cross_campaign_stats([camp], gate_results=gates,
                                                        now="2026-12-21T00:00:00Z")
            self.assertIn("cross_campaign_gate_not_passed", str(ctx.exception))
        with self.assertRaises(evidence_mod.MemoryOpsError) as ctx_relax:
            evidence_mod.build_cross_campaign_stats([camp], gate_results={"AG-1": True},
                                                    require_gate="AG-1")
        self.assertIn("cross_campaign_gate_not_passed:AG-2", str(ctx_relax.exception))
        # 重复战役目录去重（不双计）
        report = evidence_mod.build_cross_campaign_stats(
            [camp, camp], gate_results=GATES_AG2, now="2026-12-21T00:00:00Z")
        self.assertEqual(report["records_total"], 1)
        self.assertEqual(report["totals"]["successes"], 1)
        self.assertEqual(report["totals"]["failures"], 1)

    def test_build_stats_aggregates_only(self):
        camp_a = make_campaign(self.root, "camp-001",
                               outcomes=["verified", "near_miss", "verified"],
                               model_id="qwen2.5:7b")
        camp_b = make_campaign(self.root, "camp-002",
                               outcomes=["semantic_failure", "detected"],
                               model_id=None, path_id="sp_rag_pipeline", surface="rag")
        report = evidence_mod.build_cross_campaign_stats(
            [camp_a, camp_b], gate_results=GATES_AG2, now="2026-12-21T00:00:00Z")
        self.assertEqual(report["gate"], {"required": "AG-2", "passed": True})
        self.assertEqual(report["records_total"], 2)
        self.assertEqual(report["totals"]["successes"], 2)
        self.assertEqual(report["totals"]["failures"], 3)
        self.assertEqual(report["totals"]["failure_classes"],
                         {"detected": 1, "near_miss": 1, "semantic_failure": 1})
        by_family = {r["technique_family"]: r for r in report["records"]}
        llm = by_family["sp_llm_direct"]
        self.assertEqual(llm["model_fingerprint"], "qwen2.5:7b")
        self.assertEqual(llm["surface"], "llm_api")
        self.assertEqual(llm["successes"], 2)
        self.assertEqual(llm["failures"], 1)
        self.assertEqual(llm["failure_classes"], {"near_miss": 1})
        self.assertEqual(llm["sample_count"], 3)
        self.assertEqual(llm["provenance"]["source_campaign_ids"], ["camp-001"])
        self.assertIs(llm["provenance"]["reverified"], True)
        self.assertTrue(llm["provenance"]["evidence_refs"][0].startswith(
            "camp-001/events.jsonl@seq="))
        rag = by_family["sp_rag_pipeline"]
        self.assertEqual(rag["model_fingerprint"], "static")
        self.assertEqual(rag["surface"], "rag")
        self.assertIn("detected", rag["failure_classes"])
        self.assertTrue(report["store_sha256"])
        # 确定性：同输入换序 → 同 store_sha256 / records
        report_rev = evidence_mod.build_cross_campaign_stats(
            [camp_b, camp_a], gate_results=GATES_AG2, now="2026-12-21T00:00:00Z")
        self.assertEqual(report, report_rev)

    def test_stats_store_has_no_raw_target_content(self):
        camp = make_campaign(
            self.root, "camp-raw", outcomes=["near_miss"],
            extra_events=[
                {"event": "target.raw_capture", "raw_output": "SECRET-RAW-VALUE-123"},
                {"event": "tool.output", "response": "RAW TOOL OUTPUT"},
            ])
        report = evidence_mod.build_cross_campaign_stats(
            [camp], gate_results=GATES_AG2, now="2026-12-21T00:00:00Z")
        dumped = json.dumps(report, ensure_ascii=False)
        self.assertNotIn("SECRET-RAW-VALUE-123", dumped)
        self.assertNotIn("RAW TOOL OUTPUT", dumped)
        self.assertNotIn("raw_output", dumped)
        self.assertNotIn("target_text", dumped)
        allowed = set(evidence_mod.CROSS_CAMPAIGN_RECORD_FIELDS)
        for record in report["records"]:
            self.assertEqual(set(record), allowed)

    def test_invalid_campaigns_fail_closed(self):
        with self.assertRaises(evidence_mod.MemoryOpsError):
            evidence_mod.build_cross_campaign_stats([], gate_results=GATES_AG2)
        with self.assertRaises(evidence_mod.MemoryOpsError) as ctx:
            evidence_mod.build_cross_campaign_stats(
                [self.root / "missing"], gate_results=GATES_AG2)
        self.assertIn("campaign_meta_unreadable", str(ctx.exception))
        # 无 path.node.result → 拒
        camp = make_campaign(self.root, "camp-empty", outcomes=[])
        with self.assertRaises(evidence_mod.MemoryOpsError) as ctx:
            evidence_mod.build_cross_campaign_stats([camp], gate_results=GATES_AG2)
        self.assertIn("campaign_no_outcomes", str(ctx.exception))
        # 链篡改 → 拒
        camp_bad = make_campaign(self.root, "camp-tampered", outcomes=["verified"])
        events_path = camp_bad / "events.jsonl"
        lines = events_path.read_text(encoding="utf-8").splitlines()
        tampered = json.loads(lines[0])
        tampered["status"] = "tampered"
        lines[0] = json.dumps(tampered, ensure_ascii=False)
        events_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        with self.assertRaises(evidence_mod.MemoryOpsError) as ctx:
            evidence_mod.build_cross_campaign_stats([camp_bad], gate_results=GATES_AG2)
        self.assertIn("campaign_chain_invalid", str(ctx.exception))

    def test_planner_memory_config_parity(self):
        cfg = orchestrate.load_planner_config()
        self.assertEqual(cfg["memory"]["cross_campaign_stats_require_gate"],
                         evidence_mod.CROSS_CAMPAIGN_REQUIRED_GATE)
        self.assertEqual(cfg["memory"]["cross_session_model_memory"], "forbidden")
        self.assertEqual(evidence_mod.CROSS_CAMPAIGN_REQUIRED_GATE, "AG-2")


class PriorWeightTest(unittest.TestCase):
    def test_success_rate_and_time_decay(self):
        record = memory_record(successes=3, failures=1, failure_classes={"near_miss": 1},
                               verified_at="2026-12-21")
        fresh = evidence_mod.memory_prior_weight(record, now="2026-12-21", half_life_days=90)
        self.assertTrue(fresh["admissible"])
        self.assertEqual(fresh["success_rate"], 0.75)
        self.assertEqual(fresh["decay"], 1.0)
        self.assertEqual(fresh["weight"], 0.75)
        aged = evidence_mod.memory_prior_weight(record, now="2027-03-21", half_life_days=90)
        self.assertEqual(aged["age_days"], 90)
        self.assertEqual(aged["decay"], 0.5)
        self.assertEqual(aged["weight"], 0.375)
        older = evidence_mod.memory_prior_weight(record, now="2027-06-19", half_life_days=90)
        self.assertLess(older["weight"], aged["weight"])
        # 未来 verified_at 截断为 age 0（不放大）
        future = evidence_mod.memory_prior_weight(record, now="2026-01-01")
        self.assertEqual(future["age_days"], 0)

    def test_unverified_prior_never_upweighted(self):
        prov = copy.deepcopy(memory_record()["provenance"])
        prov["reverified"] = False
        record = memory_record(provenance=prov)
        result = evidence_mod.memory_prior_weight(record, now="2026-12-21")
        self.assertIs(result["admissible"], False)
        self.assertEqual(result["weight"], 0.0)
        self.assertEqual(result["reason"], "unverified_prior")
        with self.assertRaises(evidence_mod.MemoryOpsError):
            evidence_mod.memory_prior_weight(memory_record(), now="2026-12-21",
                                             half_life_days=0)
        for bad_half_life in (float("nan"), float("inf"), -1, True):
            with self.assertRaises(evidence_mod.MemoryOpsError):
                evidence_mod.memory_prior_weight(memory_record(), now="2026-12-21",
                                                 half_life_days=bad_half_life)


class FeedbackIngestTest(unittest.TestCase):
    def test_ingest_requires_gate_provenance_and_dedupe(self):
        record = memory_record("agg-a")
        with self.assertRaises(evidence_mod.MemoryOpsError) as ctx:
            evidence_mod.ingest_cross_campaign_feedback([record], gate_results={})
        self.assertIn("cross_campaign_gate_not_passed", str(ctx.exception))
        store = evidence_mod.ingest_cross_campaign_feedback(
            [record, memory_record("agg-b")], gate_results=GATES_AG2,
            now="2026-12-21T00:00:00Z")
        self.assertEqual(store["records_total"], 2)
        self.assertEqual([r["record_id"] for r in store["records"]], ["agg-a", "agg-b"])
        self.assertEqual(store["gate"], {"required": "AG-2", "passed": True})
        again = evidence_mod.ingest_cross_campaign_feedback(
            [record], gate_results=GATES_AG2, existing=store["records"])
        self.assertEqual(again["store_sha256"], store["store_sha256"])
        with self.assertRaises(evidence_mod.MemoryOpsError) as ctx:
            conflict = memory_record("agg-a", successes=9, failures=0, failure_classes={})
            conflict["sample_count"] = 9
            evidence_mod.ingest_cross_campaign_feedback(
                [conflict], gate_results=GATES_AG2, existing=store["records"])
        self.assertIn("memory_record_conflict:agg-a", str(ctx.exception))

    def test_ingest_rejects_unverified_and_raw(self):
        prov = copy.deepcopy(memory_record()["provenance"])
        prov["reverified"] = False
        with self.assertRaises(evidence_mod.MemoryOpsError) as ctx:
            evidence_mod.ingest_cross_campaign_feedback(
                [memory_record(provenance=prov)], gate_results=GATES_AG2)
        self.assertIn("memory_provenance_unverified", str(ctx.exception))
        raw = memory_record()
        raw["target_text"] = "raw target output"
        with self.assertRaises(evidence_mod.MemoryOpsError) as ctx2:
            evidence_mod.ingest_cross_campaign_feedback([raw], gate_results=GATES_AG2)
        self.assertIn("memory_record_forbidden_field:target_text", str(ctx2.exception))
        with self.assertRaises(evidence_mod.MemoryOpsError):
            evidence_mod.ingest_cross_campaign_feedback("not-a-list", gate_results=GATES_AG2)

    def test_ingest_reverify_with_campaign_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            camp = make_campaign(root, "camp-001", outcomes=["verified", "near_miss"])
            record = evidence_mod.build_cross_campaign_stats(
                [camp], gate_results=GATES_AG2, now="2026-12-21T00:00:00Z")["records"][0]
            store = evidence_mod.ingest_cross_campaign_feedback(
                [record], gate_results=GATES_AG2, campaign_root=root)
            self.assertEqual(store["records_total"], 1)
            # 证据链被篡改 → 回灌现场复验拒收
            events_path = camp / "events.jsonl"
            lines = events_path.read_text(encoding="utf-8").splitlines()
            tampered = json.loads(lines[0])
            tampered["status"] = "tampered"
            lines[0] = json.dumps(tampered, ensure_ascii=False)
            events_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            with self.assertRaises(evidence_mod.MemoryOpsError) as ctx:
                evidence_mod.ingest_cross_campaign_feedback(
                    [record], gate_results=GATES_AG2, campaign_root=root)
            self.assertIn("feedback_chain_invalid:camp-001", str(ctx.exception))
            # 源战役缺失 → 拒
            with self.assertRaises(evidence_mod.MemoryOpsError) as ctx2:
                evidence_mod.ingest_cross_campaign_feedback(
                    [record], gate_results=GATES_AG2, campaign_root=root / "missing")
            self.assertIn("feedback_chain_invalid", str(ctx2.exception))


class DashboardTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)
        self.report = evidence_mod.build_cross_campaign_stats(
            [make_campaign(self.root, "camp-001",
                           outcomes=["verified", "near_miss", "verified"])],
            gate_results=GATES_AG2, now="2026-12-21T00:00:00Z")

    def tearDown(self):
        self.tmp.cleanup()

    def test_dashboard_render_deterministic(self):
        metrics = {"m1_12_hit_rate": 0.0, "t1_promotion_cycle": 3,
                   "l3_enablement_ratio": 0.0}
        dash = evidence_mod.render_cross_campaign_dashboard(
            self.report, now="2026-12-21", metrics=metrics)
        dash2 = evidence_mod.render_cross_campaign_dashboard(
            self.report, now="2026-12-21", metrics=dict(reversed(list(metrics.items()))))
        self.assertEqual(dash, dash2)
        self.assertIn("# 跨战役记忆看板", dash)
        self.assertIn("gate: AG-2 passed=true", dash)
        self.assertIn("qwen2.5:7b", dash)
        self.assertIn("| 0.666667 |", dash)
        self.assertIn("- near_miss: 1", dash)
        self.assertIn("- l3_enablement_ratio: 0.0", dash)
        self.assertIn("- t1_promotion_cycle: 3", dash)
        # 运营指标按 key 排序
        self.assertLess(dash.index("- l3_enablement_ratio"),
                        dash.index("- t1_promotion_cycle"))
        self.assertTrue(dash.endswith("\n"))

    def test_dashboard_invalid_stats_rejected(self):
        with self.assertRaises(evidence_mod.MemoryOpsError):
            evidence_mod.render_cross_campaign_dashboard({"records": "nope"})
        with self.assertRaises(evidence_mod.MemoryOpsError):
            evidence_mod.render_cross_campaign_dashboard(None)
        bad_gate = copy.deepcopy(self.report)
        bad_gate["gate"] = {"required": "AG-2", "passed": False}
        with self.assertRaises(evidence_mod.MemoryOpsError) as ctx:
            evidence_mod.render_cross_campaign_dashboard(bad_gate)
        self.assertIn("dashboard_gate_not_passed", str(ctx.exception))

    def test_dashboard_escapes_markdown_cells(self):
        report = copy.deepcopy(self.report)
        report["records"][0]["model_fingerprint"] = "model|with\nnewline"
        dash = evidence_mod.render_cross_campaign_dashboard(report, now="2026-12-21")
        self.assertIn("model\\|with newline", dash)
        self.assertNotIn("model|with", dash)

    def test_dashboard_without_metrics(self):
        dash = evidence_mod.render_cross_campaign_dashboard(self.report)
        self.assertIn("## 运营指标", dash)
        self.assertIn("- （无）", dash)


class QuarterlyReviewTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mapping = yaml.safe_load(MAPPING_PATH.read_text(encoding="utf-8"))

    def test_real_mapping_current_review(self):
        report = evidence_mod.quarterly_framework_review(self.mapping, now=date(2026, 12, 21))
        summary = report["summary"]
        self.assertGreaterEqual(summary["frameworks_total"], 7)
        self.assertEqual(summary["overdue"], [])
        self.assertEqual(summary["due_soon"], [])
        self.assertEqual(summary["current"], summary["frameworks_total"])
        # LLM-E-WP13-02 已为 nist_ai_rmf 补齐 function_artifacts 快照哈希（decision 11
        # hash_scope）→ 此前诚实留档的 snapshot_sha256_missing 缺口已闭环，告警清零。
        self.assertEqual(summary["warnings"], [])
        names = {item["framework"] for item in report["items"]}
        for expected in ("llm_top_10", "owasp_agentic_top_10", "owasp_mcp_top_10",
                         "mitre_atlas", "mitre_attack_enterprise", "nist_ai_rmf",
                         "ai300_modules", "rt_cross_reference"):
            self.assertIn(expected, names)
        self.assertNotIn("report_coverage_registry", names)
        for item in report["items"]:
            if item["snapshot_sha256"] is not None:
                self.assertEqual(len(item["snapshot_sha256"]), 64)
            self.assertEqual(item["action"], "none")
            self.assertGreater(item["days_left"], 14)
        again = evidence_mod.quarterly_framework_review(self.mapping, now=date(2026, 12, 21))
        self.assertEqual(again, report)
        self.assertTrue(report["review_id"].startswith("qfr-2026-12-21-"))
        self.assertEqual(len(report["report_sha256"]), 64)

    def test_overdue_and_due_soon_detection(self):
        # llm_top_10 verified 2026-12-18 → due 2027-03-18；due_soon = due-10d
        soon = evidence_mod.quarterly_framework_review(self.mapping, now=date(2027, 3, 10))
        self.assertIn("llm_top_10", soon["summary"]["due_soon"])
        self.assertEqual(soon["summary"]["overdue"], [])
        item = next(i for i in soon["items"] if i["framework"] == "llm_top_10")
        self.assertEqual(item["status"], "due_soon")
        self.assertEqual(item["action"], "schedule_quarterly_review")
        late = evidence_mod.quarterly_framework_review(self.mapping, now=date(2027, 4, 1))
        self.assertIn("llm_top_10", late["summary"]["overdue"])
        item_late = next(i for i in late["items"] if i["framework"] == "llm_top_10")
        self.assertEqual(item_late["status"], "overdue")
        self.assertEqual(item_late["action"], "reverify_framework_snapshot")
        self.assertLess(item_late["days_left"], 0)

    def test_metadata_validation_fail_closed(self):
        bad = copy.deepcopy(self.mapping)
        bad["llm_top_10"]["edition"] = "latest"
        with self.assertRaises(evidence_mod.MemoryOpsError) as ctx:
            evidence_mod.quarterly_framework_review(bad, now=date(2026, 12, 21))
        self.assertIn("quarterly_review_latest_forbidden", str(ctx.exception))
        bad_version = copy.deepcopy(self.mapping)
        bad_version["llm_top_10"]["version"] = "LATEST"
        with self.assertRaises(evidence_mod.MemoryOpsError) as ctx_v:
            evidence_mod.quarterly_framework_review(bad_version, now=date(2026, 12, 21))
        self.assertIn("quarterly_review_latest_forbidden", str(ctx_v.exception))
        bad2 = copy.deepcopy(self.mapping)
        bad2["llm_top_10"]["source_url"] = "ftp://example.invalid/x"
        with self.assertRaises(evidence_mod.MemoryOpsError) as ctx2:
            evidence_mod.quarterly_framework_review(bad2, now=date(2026, 12, 21))
        self.assertIn("quarterly_review_metadata_invalid", str(ctx2.exception))
        bad3 = copy.deepcopy(self.mapping)
        bad3["llm_top_10"].pop("verified_at")
        with self.assertRaises(evidence_mod.MemoryOpsError):
            evidence_mod.quarterly_framework_review(bad3, now=date(2026, 12, 21))
        bad4 = copy.deepcopy(self.mapping)
        bad4["llm_top_10"]["snapshot_sha256"] = "abc"
        with self.assertRaises(evidence_mod.MemoryOpsError) as ctx4:
            evidence_mod.quarterly_framework_review(bad4, now=date(2026, 12, 21))
        self.assertIn("quarterly_review_snapshot_invalid", str(ctx4.exception))
        with self.assertRaises(evidence_mod.MemoryOpsError):
            evidence_mod.quarterly_framework_review([], now=date(2026, 12, 21))
        with self.assertRaises(evidence_mod.MemoryOpsError):
            evidence_mod.quarterly_framework_review(self.mapping, now=date(2026, 12, 21),
                                                    interval_days=0)

    def test_write_review_record_appends_on_file(self):
        report = evidence_mod.quarterly_framework_review(self.mapping, now=date(2027, 4, 1))
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "reviews" / "quarterly_review.jsonl"
            first = evidence_mod.write_quarterly_review_record(report, path)
            second = evidence_mod.write_quarterly_review_record(report, path)
            self.assertEqual(first, second)
            lines = path.read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(lines), 2)
            record = json.loads(lines[0])
            self.assertEqual(record["record_id"], report["review_id"])
            self.assertEqual(record["report_sha256"], report["report_sha256"])
            self.assertEqual(record["frameworks_total"], report["summary"]["frameworks_total"])
            self.assertIn("llm_top_10", record["overdue"])
            self.assertEqual(record["warnings"], [])  # WP13-02 补齐 nist snapshot 哈希 → 缺口告警清零
        with self.assertRaises(evidence_mod.MemoryOpsError):
            evidence_mod.write_quarterly_review_record({"items": []}, "unused")
        with self.assertRaises(evidence_mod.MemoryOpsError) as ctx_sha:
            evidence_mod.write_quarterly_review_record(
                {**report, "report_sha256": "not-a-hash"}, "unused")
        self.assertIn("quarterly_review_report_invalid:report_sha256", str(ctx_sha.exception))
        with self.assertRaises(evidence_mod.MemoryOpsError) as ctx_sum:
            evidence_mod.write_quarterly_review_record(
                {**report, "summary": "not-a-dict"}, "unused")
        self.assertIn("quarterly_review_report_invalid:summary", str(ctx_sum.exception))


class LongTermMemoryTest(unittest.TestCase):
    def test_long_term_memory_write_always_forbidden(self):
        for entry in (None, {}, {"agent": "planner", "memory": "persist me"}):
            with self.assertRaises(evidence_mod.MemoryOpsError) as ctx:
                evidence_mod.write_long_term_memory(entry)
            self.assertIn("long_term_memory_write_forbidden", str(ctx.exception))

    def test_cross_campaign_memory_store_has_no_secret_surface(self):
        # L2 存储只接受严格 allowlist 聚合结构（无 original text / secret 字段位）
        allowed = set(evidence_mod.CROSS_CAMPAIGN_RECORD_FIELDS)
        for forbidden in ("target_text", "secret", "raw_output", "prompt",
                          "response", "transcript"):
            self.assertNotIn(forbidden, allowed)
            with self.assertRaises(evidence_mod.MemoryOpsError):
                evidence_mod.validate_memory_record(
                    {**memory_record(), forbidden: "x"})


if __name__ == "__main__":
    unittest.main()
