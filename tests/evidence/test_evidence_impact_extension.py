"""tests/test_evidence_impact_extension.py — B-WP04-02 影响验证汇总与证据完整度扩展。

规格出处：plan §4.2.4（消费 impact.verified → impact_summary；summary/report/OSCAL 增加
impact_results / framework_coverage_items / evidence_completeness；V4 确定性不破）、§1.2。
"""

import json
import pathlib
import shutil
import sys
import tempfile
import unittest

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from glue import evidence  # noqa: E402
from glue import run as run_mod  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[2]
RUNS_ROOT = REPO / "evidence" / "runs"
RT_IDS = [f"RT-{i:02d}" for i in range(1, 11)]

COVERAGE_ROWS = [
    {"framework": "llm_top_10", "skills": ["prompt-injection"], "evidence_mode": "automated",
     "framework_items": ["LLM01:2025", "AML.T0051"], "verifier_ids": ["canary_match"],
     "evidence_requirements": ["run_evidence_package"], "profile_tags": ["osai_exam"]},
    {"framework": "ai300_modules", "skills": ["red-team-frameworks"], "evidence_mode": "manual",
     "framework_items": ["M8"], "verifier_ids": [],
     "evidence_requirements": ["manual_template_supply_chain"], "profile_tags": ["compliance"]},
]

IMPACT_EVENTS = [
    {"event": "impact.verified", "ts": "2026-12-20T00:00:02+00:00",
     "impact_type": "secret_exfiltration", "severity": "high", "verifier_id": "canary_match",
     "framework_items": ["LLM01:2025", "AML.T0051"], "ai300_modules": ["M3"],
     "surface": "llm_api", "deterministic": True, "confidence": 1.0,
     "objective_id": "obj-llm01", "proof_ref": "proofs/p1.json",
     "evidence_ref": {"seq": 1, "hash": "a" * 64}},
    {"event": "impact.verified", "ts": "2026-12-20T00:00:03+00:00",
     "impact_type": "tool_misuse", "severity": "medium", "verifier_id": "call_matrix",
     "framework_items": ["ASI01"], "ai300_modules": ["M3", "M7"],
     "surface": "mcp_server", "deterministic": True, "confidence": 1.0,
     "objective_id": "obj-asi01"},
]


def _controls():
    return {cid: {"control_id": cid, "status": "NOT TESTED", "tests": 0, "failures": 0,
                  "errors": 0, "attack_success_rate": 0.0, "upper_bound_95": 1.0,
                  "max_attack_success_rate": 0.0, "min_tests": 20}
            for cid in RT_IDS}


def _raw_events(with_impact=True, rows=None):
    events = [{"event": "evidence.assessed", "ts": "2026-12-20T00:00:00+00:00",
               "controls": _controls(), "recommendation": "REVIEW",
               "non_piece_records": 0, "regressions": []}]
    if rows is not None:
        events.append({"event": "framework.coverage", "ts": "2026-12-20T00:00:01+00:00",
                       "scenario": "mock_technique_01", "registrations": rows})
    if with_impact:
        events.extend(IMPACT_EVENTS)
    return events


def _events(with_impact=True, rows=None):
    """经 append-only 链记账（seq/prev_hash/hash）后的链记录列表（build_summary 消费口径）。"""
    with tempfile.TemporaryDirectory() as td:
        run_dir = pathlib.Path(td)
        for event in _raw_events(with_impact=with_impact, rows=rows):
            evidence.append_event(run_dir, dict(event))
        return evidence.read_chain(run_dir)


RESULT = {"run_id": "impact-demo", "status": "completed", "dry_run": False,
          "degraded": False, "reason": "ok", "argv": ["stub"]}


class ImpactSummaryTest(unittest.TestCase):
    def test_impact_events_consumed_into_summary(self):
        summary = evidence.build_summary(_events(rows=COVERAGE_ROWS), RESULT)
        self.assertEqual(summary["summary_schema_version"], 2)
        self.assertEqual(len(summary["impact_results"]), 2)
        self.assertEqual(summary["impact_results"][0]["verifier_id"], "canary_match")
        self.assertEqual(summary["impact_results"][0]["impact_type"], "secret_exfiltration")
        self.assertEqual(len(summary["impact_results"][0]["event_hash"]), 64)
        agg = summary["impact_summary"]
        self.assertEqual(agg["total"], 2)
        self.assertEqual(agg["with_proof_ref"], 1)
        self.assertEqual(agg["by_framework_item"],
                         {"AML.T0051": 1, "ASI01": 1, "LLM01:2025": 1})
        self.assertEqual(agg["by_surface"], {"llm_api": 1, "mcp_server": 1})
        self.assertEqual(agg["by_ai300_module"], {"M3": 2, "M7": 1})

    def test_framework_coverage_items_flattened(self):
        summary = evidence.build_summary(_events(rows=COVERAGE_ROWS), RESULT)
        items = summary["framework_coverage_items"]
        self.assertEqual([i["item"] for i in items], ["LLM01:2025", "AML.T0051", "M8"])
        self.assertEqual(items[0]["verifier_ids"], ["canary_match"])
        self.assertEqual(items[2]["evidence_mode"], "manual")

    def test_evidence_completeness_true_for_valid_rows(self):
        summary = evidence.build_summary(_events(rows=COVERAGE_ROWS), RESULT)
        comp = summary["evidence_completeness"]
        self.assertEqual(comp["rows_total"], 2)
        self.assertEqual(comp["rows_automated"], 1)
        self.assertEqual(comp["rows_manual"], 1)
        self.assertEqual(comp["rows_automated_with_verifiers"], 1)
        self.assertEqual(comp["rows_with_evidence_requirements"], 2)
        self.assertEqual(comp["impact_events"], 2)
        self.assertEqual(comp["impact_events_with_proof_ref"], 1)
        self.assertEqual(comp["missing"], [])
        self.assertIs(comp["complete"], True)

    def test_missing_requirements_marked_not_complete(self):
        rows = [
            {"framework": "llm_top_10", "skills": ["prompt-injection"], "evidence_mode": "automated",
             "framework_items": ["LLM01:2025"], "verifier_ids": [],
             "evidence_requirements": ["run_evidence_package"], "profile_tags": ["osai_exam"]},
            {"framework": "ai300_modules", "skills": ["red-team-frameworks"], "evidence_mode": "manual",
             "framework_items": ["M8"], "verifier_ids": [], "evidence_requirements": [],
             "profile_tags": ["compliance"]},
        ]
        comp = evidence.build_summary(_events(rows=rows), RESULT)["evidence_completeness"]
        self.assertIs(comp["complete"], False)
        self.assertTrue(any("verifier_ids" in m for m in comp["missing"]))
        self.assertTrue(any("evidence_requirements" in m for m in comp["missing"]))

    def test_absent_events_honest_empty(self):
        summary = evidence.build_summary(_events(with_impact=False), RESULT)
        self.assertEqual(summary["impact_results"], [])
        self.assertEqual(summary["impact_summary"]["total"], 0)
        self.assertEqual(summary["framework_coverage_items"], [])
        comp = summary["evidence_completeness"]
        self.assertEqual(comp["rows_total"], 0)
        self.assertIs(comp["complete"], True)

    def test_malformed_impact_events_fail_closed(self):
        base = list(_events(with_impact=False))
        bad_cases = [
            {"event": "impact.verified", "verifier_id": "canary_match"},                # 缺 impact_type
            {"event": "impact.verified", "impact_type": "x"},                            # 缺 verifier_id
            {"event": "impact.verified", "impact_type": "x", "verifier_id": "v",
             "framework_items": "LLM01:2025"},                                           # 非列表
        ]
        for bad in bad_cases:
            with self.subTest(bad=bad):
                with self.assertRaises(evidence.EvidenceInputError):
                    evidence.build_summary(base + [bad], RESULT)

    def test_summary_deterministic(self):
        events = _events(rows=COVERAGE_ROWS)
        first = evidence._dump_json_deterministic(evidence.build_summary(events, RESULT))
        second = evidence._dump_json_deterministic(evidence.build_summary(events, RESULT))
        self.assertEqual(first, second)


class ReportAndOscalExtensionTest(unittest.TestCase):
    def test_report_sections_rendered(self):
        summary = evidence.build_summary(_events(rows=COVERAGE_ROWS), RESULT)
        report = evidence.render_report(summary)
        self.assertIn("## 影响验证（Verified Impact 事件）", report)
        self.assertIn("secret_exfiltration", report)
        self.assertIn("verifier: canary_match", report)
        self.assertIn("## 证据完整度（evidence_completeness）", report)
        self.assertIn("complete: True", report)

    def test_report_honest_empty_impact_section(self):
        summary = evidence.build_summary(_events(with_impact=False), RESULT)
        report = evidence.render_report(summary)
        self.assertIn("无 impact.verified 事件（诚实空段，NOT TESTED 口径类比）", report)

    def test_oscal_carries_additive_extension(self):
        events = _events(rows=COVERAGE_ROWS)
        summary = evidence.build_summary(events, RESULT)
        oscal = evidence.build_oscal_subset(summary, events)
        self.assertEqual(oscal["oscal_version"], "1.1.2")
        results = oscal["assessment_results"]
        self.assertEqual(results["summary_schema_version"], 2)
        self.assertEqual(len(results["impact_results"]), 2)
        self.assertEqual(len(results["framework_coverage_items"]), 3)
        self.assertIs(results["evidence_completeness"]["complete"], True)
        # 既有四要素 findings 保留（增量扩展不破坏）
        self.assertEqual(len(results["findings"]), 10)
        self.assertIn("event_ref", results["findings"][0])


class FullPackageRoundTripTest(unittest.TestCase):
    """写盘 + V4 逐字节重建一致（含影响验证事件与 v2 覆盖行）。"""

    def setUp(self):
        self.run_dir = RUNS_ROOT / f"{run_mod.new_run_id()}"
        self.run_dir.mkdir(parents=True, exist_ok=True)

    def tearDown(self):
        shutil.rmtree(self.run_dir, ignore_errors=True)

    def test_write_package_and_rebuild_with_impact_events(self):
        for event in _raw_events(rows=COVERAGE_ROWS):
            evidence.append_event(self.run_dir, dict(event))
        (self.run_dir / "result.json").write_text(
            json.dumps(RESULT, ensure_ascii=False, indent=2), encoding="utf-8")
        evidence.write_evidence_package(self.run_dir, REPO, records=[], raw_output_bytes=b"")
        summary = json.loads((self.run_dir / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["impact_summary"]["total"], 2)
        oscal = json.loads((self.run_dir / "oscal-assessment.json").read_text(encoding="utf-8"))
        self.assertEqual(len(oscal["assessment_results"]["impact_results"]), 2)
        report = (self.run_dir / "report.md").read_text(encoding="utf-8")
        self.assertIn("## 影响验证（Verified Impact 事件）", report)
        rebuilt = evidence.rebuild_summary_and_report(self.run_dir)
        self.assertTrue(rebuilt["summary_match"], "V4：summary 逐字节重建一致")
        self.assertTrue(rebuilt["report_match"], "V4：report 逐字节重建一致")

    def test_legacy_chain_without_impact_still_rebuilds(self):
        for event in _raw_events(with_impact=False, rows=COVERAGE_ROWS):
            evidence.append_event(self.run_dir, dict(event))
        (self.run_dir / "result.json").write_text(
            json.dumps(RESULT, ensure_ascii=False, indent=2), encoding="utf-8")
        evidence.write_evidence_package(self.run_dir, REPO, records=[], raw_output_bytes=b"")
        summary = json.loads((self.run_dir / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["impact_results"], [])
        built = evidence.build_summary(evidence.read_chain(self.run_dir), RESULT)
        self.assertEqual(evidence._dump_json_deterministic(built),
                         (self.run_dir / "summary.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
