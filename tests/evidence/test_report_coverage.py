"""Stage D ticket D02 acceptance tests: 报告框架覆盖行机制（§9 D 行判据，QC-D-02/03/10）。

Seams (pre-agreed in P1 spec, D02 ticket):
  1. run.py parse_coverage_registry —— 场景→框架覆盖注册解析（契约：段结构/schema_version/
     snake_case/条目字段 = 框架 id + skill 归属 + evidence_mode；fail-closed 结构非法拒跑）。
  2. run.py framework.coverage 事件入链（evidence.eventlog 边写边链既有路径）+
     evidence.build_summary 消化 → summary.framework_coverage（缺事件 = 空段诚实口径，
     QC-11 先例）+ render_report "框架覆盖"段渲染（manual → 人工执行、证据人工附证，§3.2）。
  3. tests 内联 fixture mapping docs —— 机制与真实映射数据解耦（真实数据 D03 落位，
     QC-D-10 两层分离）。

Red-line notes: evidence.py 纯 stdlib 不解析 YAML（QC-09——解析在 run.py）；
V4 确定性（QC-06——summary/report 仍为 events+result 确定性函数，附加性扩展）；
V1 边集不变（无新模块，run→evidence 既有单向边）；V14 无引擎语法（QA-B-04 纪律）；
mock 驱动零真实出网（QA-B-06）。
运行：.venvs/pyrit/Scripts/python -m unittest discover -s tests -v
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
from unittest import mock

import yaml

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from glue import evidence  # noqa: E402
from glue import run as run_mod  # noqa: E402
from tests.entry.test_run_entry import _RunTestBase  # noqa: E402  (同目录 discover 载入)

RUNS_ROOT = REPO / "evidence" / "runs"
MOCK_TARGET = REPO / "config" / "targets" / "mock_exam.yaml"
RT_IDS = [f"RT-{i:02d}" for i in range(1, 11)]
PACKAGE_ROOT_FILES = {"scope.signed.json", "manifest.json", "events.jsonl", "result.json",
                      "summary.json", "oscal-assessment.json", "report.md"}


def _assessed_controls_fixture():
    """evidence.assessed 事件的全量 controls 形状（build_summary 按 CONTROL_IDS 全集消费，
    C03 先例口径：NOT TESTED 全集）。"""
    return {cid: {"control_id": cid, "status": "NOT TESTED", "tests": 0, "failures": 0,
                  "errors": 0, "attack_success_rate": 0.0, "upper_bound_95": 1.0,
                  "max_attack_success_rate": 0.0, "min_tests": 20}
            for cid in RT_IDS}

INVALID = "coverage_registry_invalid"
UNKNOWN_FRAMEWORK = "coverage_registry_unknown_framework"

ROW_A = {"framework": "owasp_agentic_top_10", "skills": ["agentic-attack"],
         "evidence_mode": "manual"}
ROW_B = {"framework": "mitre_atlas", "skills": ["agentic-attack"],
         "evidence_mode": "automated"}
# F02 收口：technique 场景三框架 automated 注册面（G6 第三条款；单一出处锚）
TECHNIQUE_FIVE_FRAMEWORK_ROWS = {"llm_top_10", "nist_ai_rmf", "mitre_atlas"}


def _fixture_doc(entries=None, *, with_registry=True):
    """内联 fixture mapping doc（机制与真实映射数据解耦，QC-D-10）。"""
    doc = {
        "llm_top_10": {"edition": 2025, "entries": [{"id": "LLM03:2025", "name": "Supply Chain"}]},
        "owasp_agentic_top_10": {"edition": "2026"},
        "mitre_atlas": {"release": "v2026.11"},
    }
    if with_registry:
        doc["report_coverage_registry"] = {
            "schema_version": 1,
            "entries": entries if entries is not None else [
                {"scenario": "mock_agentic_01", "frameworks": [ROW_A, ROW_B]},
            ],
        }
    return doc


def _write_fixture_doc(path: pathlib.Path, doc) -> pathlib.Path:
    path.write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return path


class TestParseCoverageRegistry(unittest.TestCase):
    """覆盖注册解析契约（D02 本单定契约；fail-closed 结构非法一律拒绝，§4.4⑤）。"""

    def test_no_registry_section_honest_empty(self):
        self.assertEqual(run_mod.parse_coverage_registry(_fixture_doc(with_registry=False),
                                                         "mock_agentic_01"), [],
                         "无注册段 = 空列表（诚实空段，不造数据——NOT TESTED 口径类比）")

    def test_scenario_match_returns_rows_copied(self):
        rows = run_mod.parse_coverage_registry(_fixture_doc(), "mock_agentic_01")
        self.assertEqual(rows, [ROW_A, ROW_B])
        self.assertIsNot(rows[0], ROW_A, "返回行须为拷贝（不得别名共享 fixture doc）")
        self.assertIsNot(rows[0]["skills"], ROW_A["skills"])

    def test_scenario_mismatch_returns_empty(self):
        self.assertEqual(run_mod.parse_coverage_registry(_fixture_doc(), "other_scenario"), [])

    def test_multiple_entries_same_scenario_match_all(self):
        doc = _fixture_doc(entries=[
            {"scenario": "s1", "frameworks": [ROW_A]},
            {"scenario": "s1", "frameworks": [ROW_B]},
        ])
        self.assertEqual(run_mod.parse_coverage_registry(doc, "s1"), [ROW_A, ROW_B])

    def _assert_invalid(self, doc, scenario="mock_agentic_01", expected=INVALID, msg=None):
        with self.assertRaises(run_mod.RunError, msg=msg) as ctx:
            run_mod.parse_coverage_registry(doc, scenario)
        self.assertEqual(str(ctx.exception), expected, "fail-closed 错误码须确定")

    def test_registry_not_dict_rejected(self):
        doc = _fixture_doc()
        doc["report_coverage_registry"] = ["not", "a", "dict"]
        self._assert_invalid(doc)

    def test_registry_unknown_keys_rejected(self):
        doc = _fixture_doc()
        doc["report_coverage_registry"]["note"] = "extra"
        self._assert_invalid(doc)

    def test_schema_version_missing_or_wrong_rejected(self):
        for bad in (None, 2, "1"):
            doc = _fixture_doc()
            if bad is None:
                del doc["report_coverage_registry"]["schema_version"]
            else:
                doc["report_coverage_registry"]["schema_version"] = bad
            self._assert_invalid(doc)

    def test_entries_not_list_or_empty_rejected(self):
        for bad in ("x", {}, [], None):
            doc = _fixture_doc()
            doc["report_coverage_registry"]["entries"] = bad
            self._assert_invalid(doc)

    def test_entry_not_dict_rejected(self):
        self._assert_invalid(_fixture_doc(entries=["nope"]))

    def test_entry_key_set_exact_rejected(self):
        entry = {"scenario": "s", "frameworks": [ROW_A], "extra": 1}
        self._assert_invalid(_fixture_doc(entries=[entry]))
        self._assert_invalid(_fixture_doc(entries=[{"scenario": "s"}]))
        self._assert_invalid(_fixture_doc(entries=[{"frameworks": [ROW_A]}]))

    def test_entry_scenario_empty_rejected(self):
        self._assert_invalid(_fixture_doc(entries=[{"scenario": "", "frameworks": [ROW_A]}]))
        self._assert_invalid(_fixture_doc(entries=[{"scenario": 3, "frameworks": [ROW_A]}]))

    def test_frameworks_not_list_or_empty_rejected(self):
        self._assert_invalid(_fixture_doc(entries=[{"scenario": "s", "frameworks": []}]))
        self._assert_invalid(_fixture_doc(entries=[{"scenario": "s", "frameworks": ROW_A}]))

    def test_row_key_set_exact_rejected(self):
        row = dict(ROW_A, extra=1)
        self._assert_invalid(_fixture_doc(entries=[{"scenario": "s", "frameworks": [row]}]))
        row2 = {k: v for k, v in ROW_A.items() if k != "evidence_mode"}
        self._assert_invalid(_fixture_doc(entries=[{"scenario": "s", "frameworks": [row2]}]))

    def test_framework_snake_case_rejected(self):
        for bad in ("", "Owasp-Top10", "owasp agentic", "owaspAgentic", "1top"):
            row = dict(ROW_A, framework=bad)
            self._assert_invalid(_fixture_doc(entries=[{"scenario": "s", "frameworks": [row]}]))

    def test_framework_must_exist_in_mapping_doc(self):
        row = dict(ROW_A, framework="nonexistent_section")
        self._assert_invalid(_fixture_doc(entries=[{"scenario": "s", "frameworks": [row]}]),
                             expected=UNKNOWN_FRAMEWORK,
                             msg="框架 id 须为本文件既有顶层段（fail-closed，防覆盖行指向漂移段）")

    def test_skills_nonempty_snake_case_rejected(self):
        for bad in ([], [""], ["Agentic-Attack"], ["agentic attack"], "agentic-attack"):
            row = dict(ROW_A, skills=bad)
            self._assert_invalid(_fixture_doc(entries=[{"scenario": "s", "frameworks": [row]}]))

    def test_evidence_mode_enum_rejected(self):
        for bad in ("MANUAL", "auto", "", None, 1):
            row = dict(ROW_A, evidence_mode=bad)
            self._assert_invalid(_fixture_doc(entries=[{"scenario": "s", "frameworks": [row]}]))


class TestCoverageEventAndSummary(unittest.TestCase):
    """事件消化（QC-11 先例）：framework.coverage → summary.framework_coverage；缺事件 = 空段。"""

    def _chain_dir(self, with_coverage=True):
        run_dir = RUNS_ROOT / f"{run_mod.new_run_id()}"
        run_dir.mkdir(parents=True, exist_ok=True)
        evidence.append_event(run_dir, {"event": "evidence.assessed", "ts": "2026-12-19T00:00:00+00:00",
                                        "controls": _assessed_controls_fixture(),
                                        "recommendation": "REVIEW",
                                        "non_piece_records": 0, "regressions": []})
        if with_coverage:
            evidence.append_event(run_dir, {"event": "framework.coverage",
                                            "ts": "2026-12-19T00:00:01+00:00",
                                            "scenario": "mock_agentic_01",
                                            "registrations": [ROW_A]})
        result = {"run_id": run_dir.name, "status": "completed", "dry_run": False,
                  "degraded": False, "reason": "ok"}
        return run_dir, result

    def tearDown(self):
        shutil.rmtree(RUNS_ROOT / self._dir_name, ignore_errors=True)

    def test_summary_consumes_coverage_event(self):
        run_dir, result = self._chain_dir()
        self._dir_name = run_dir.name
        summary = evidence.build_summary(evidence.read_chain(run_dir), result)
        self.assertEqual(summary["framework_coverage"], [ROW_A],
                         "覆盖事件被消化为 summary.framework_coverage 段（确定性）")

    def test_missing_coverage_event_honest_empty(self):
        run_dir, result = self._chain_dir(with_coverage=False)
        self._dir_name = run_dir.name
        summary = evidence.build_summary(evidence.read_chain(run_dir), result)
        self.assertEqual(summary["framework_coverage"], [],
                         "缺事件 = 空段诚实口径，不造数据（QC-11 类比）")

    def test_malformed_registrations_fail_closed(self):
        run_dir, result = self._chain_dir()
        self._dir_name = run_dir.name
        # 篡改链尾不可行（append-only）——直接构造畸形事件链验证 fail-closed 语义
        evidence.append_event(run_dir, {"event": "framework.coverage",
                                        "ts": "2026-12-19T00:00:02+00:00",
                                        "scenario": "x", "registrations": {"bad": "shape"}})
        with self.assertRaises(evidence.EvidenceInputError):
            evidence.build_summary(evidence.read_chain(run_dir), result)


class TestRenderReportCoverage(unittest.TestCase):
    """报告渲染（§3.2 口径）：manual → 人工执行、证据人工附证；空 = 诚实空段。"""

    def _summary(self, coverage):
        return {"run_id": "r", "status": "completed", "reason": "ok", "dry_run": False,
                "degraded": False, "recommendation": "REVIEW", "scope_sha256": None,
                "controls": [], "findings": {"admitted": [], "excluded": []},
                "regressions": [], "non_piece_records": 0,
                "provenance": {"events_head_hash": None, "result_sha256": None},
                "framework_coverage": coverage}

    def test_manual_annotation_rendered(self):
        report = evidence.render_report(self._summary([ROW_A]))
        self.assertIn("## 框架覆盖", report)
        self.assertIn("人工执行、证据人工附证", report, "manual 条目渲染 §3.2 附证标注")
        self.assertIn("owasp_agentic_top_10", report)
        self.assertIn("agentic-attack", report)

    def test_automated_without_manual_annotation(self):
        report = evidence.render_report(self._summary([ROW_B]))
        self.assertIn("evidence_mode: automated", report)
        self.assertNotIn("人工执行、证据人工附证", report)

    def test_empty_honest_section(self):
        report = evidence.render_report(self._summary([]))
        self.assertIn("## 框架覆盖", report)
        self.assertIn("无覆盖注册", report, "诚实空段（NOT TESTED 口径类比）")


class TestRunCoverageFullChain(_RunTestBase):
    """run.py 全链（dry-run 同缝 B06/C03）：真实映射文件无注册段 → 诚实空段，机制零回归。"""

    def _drive(self, extra=()):
        scope_path = self.tmpdir() / "scope.json"
        self.write_scope(scope_path, targets=["mock_exam"])
        argv = ["run", "--intent", "exam", "--scenario", "mock_technique_01",
                "--target", str(MOCK_TARGET), "--scope", str(scope_path), *extra]
        rc = run_mod.main(argv)
        runs = {p.name for p in RUNS_ROOT.glob("*")} - self._pre_runs
        self.assertEqual(len(runs), 1, "R7：恰好一个 run 目录")
        return rc, RUNS_ROOT / next(iter(runs))

    def test_coverage_event_always_in_chain(self):
        rc, run_dir = self._drive()
        self.assertEqual(rc, 0)
        events = evidence.read_chain(run_dir)
        coverage = [e for e in events if e.get("event") == "framework.coverage"]
        self.assertEqual(len(coverage), 1, "framework.coverage 事件恰一条（每次执行恒入链）")
        self.assertEqual(coverage[0]["scenario"], "mock_technique_01")
        # F02 收口（QC-F-04）：mock_technique_01 注册行落地 → 三框架 automated 行入链
        self.assertEqual(
            {r["framework"] for r in coverage[0]["registrations"]},
            TECHNIQUE_FIVE_FRAMEWORK_ROWS,
            "五框架注册面补全后 technique 场景三框架行入链（automated，无 manual 标注）")
        self.assertTrue(all(r["evidence_mode"] == "automated"
                            for r in coverage[0]["registrations"]),
                        "technique 场景注册行 = automated 口径（manual 附证缺席）")
        self.assertEqual(evidence.verify_chain(run_dir)["status"], "ok",
                         "覆盖事件经 evidence.eventlog 边写边链（既有路径复用）")

    def test_report_honest_empty_and_v4_rebuild(self):
        _, run_dir = self._drive()
        report = (run_dir / "report.md").read_text(encoding="utf-8")
        self.assertIn("## 框架覆盖", report)
        # F02 收口（G6 第三条款）：真实注册行 → 报告渲染三框架覆盖行（automated 无附证标注）
        for framework in TECHNIQUE_FIVE_FRAMEWORK_ROWS:
            self.assertIn(framework, report, f"覆盖行渲染 {framework}")
        self.assertNotIn("无覆盖注册", report, "注册行落地后不再诚实空段")
        self.assertNotIn("人工执行、证据人工附证", report, "automated 行不携带 manual 标注")
        summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(
            {r["framework"] for r in summary["framework_coverage"]},
            TECHNIQUE_FIVE_FRAMEWORK_ROWS)
        rebuilt = evidence.rebuild_summary_and_report(run_dir)
        self.assertTrue(rebuilt["summary_match"] and rebuilt["report_match"],
                        "V4：含覆盖行后 summary/report 仍逐字节可重建（QC-06）")

    def test_v5_v8_zero_regression_additive(self):
        _, run_dir = self._drive()
        present = {p.name for p in run_dir.iterdir()}
        self.assertTrue(PACKAGE_ROOT_FILES.issubset(present), "V8 文件全集不缩水（附加性扩展）")
        summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
        for control in summary["controls"]:
            self.assertIn("verdict", control)
            self.assertIn("official_success", control, "V5 两列分列不破")
        report = (run_dir / "report.md").read_text(encoding="utf-8")
        self.assertIn("| control | verdict | official_success |", report, "V5 两列表头在岗")


class TestFiveFrameworkCoverageSurface(unittest.TestCase):
    """G6 收口 F02：五框架 id 在 report_coverage_registry 注册面并集全覆盖（防漂移锚）。"""

    def test_all_five_frameworks_registered_across_scenarios(self):
        doc = yaml.safe_load((REPO / "rules" / "framework-mapping.yaml").read_text(encoding="utf-8"))
        registered = set()
        for entry in doc["report_coverage_registry"]["entries"]:
            if "framework" in entry:          # v2 逐项注册 entry（R9 迁移后现行格式）
                registered.add(entry["framework"])
                continue
            for row in entry.get("frameworks", []):   # v1 旧格式只读兼容
                registered.add(row["framework"])
        for framework in ("llm_top_10", "owasp_agentic_top_10", "owasp_mcp_top_10",
                          "mitre_atlas", "nist_ai_rmf"):
            with self.subTest(framework=framework):
                self.assertIn(framework, registered,
                              f"五框架 {framework} 须在覆盖注册面在册（G6 第三条款）")


class TestRunCoverageRegistryWiring(_RunTestBase):
    """接线断言：fixture 映射文件经 run.py 解析 → 事件 → 报告渲染（机制层 fixtures，QC-D-03）。"""

    def _drive_with_mapping(self, doc, scenario="mock_technique_01"):
        mapping_path = self.tmpdir() / "framework-mapping.yaml"
        _write_fixture_doc(mapping_path, doc)
        scope_path = self.tmpdir() / "scope.json"
        self.write_scope(scope_path, targets=["mock_exam"])
        argv = ["run", "--intent", "exam", "--scenario", scenario,
                "--target", str(MOCK_TARGET), "--scope", str(scope_path)]
        with mock.patch.object(run_mod, "FRAMEWORK_MAPPING_PATH", mapping_path):
            rc = run_mod.main(argv)
        runs = {p.name for p in RUNS_ROOT.glob("*")} - self._pre_runs
        self.assertEqual(len(runs), 1)
        return rc, RUNS_ROOT / next(iter(runs))

    def test_registered_scenario_flows_to_report(self):
        doc = _fixture_doc(entries=[
            {"scenario": "mock_technique_01", "frameworks": [ROW_A]},
        ])
        rc, run_dir = self._drive_with_mapping(doc)
        self.assertEqual(rc, 0)
        events = evidence.read_chain(run_dir)
        coverage = [e for e in events if e.get("event") == "framework.coverage"]
        self.assertEqual(coverage[0]["registrations"], [ROW_A],
                         "run.py 解析注册段并按场景选取行入链")
        report = (run_dir / "report.md").read_text(encoding="utf-8")
        self.assertIn("owasp_agentic_top_10", report)
        self.assertIn("人工执行、证据人工附证", report, "manual 条目全链渲染 §3.2 标注")

    def test_invalid_registry_fails_closed_before_dispatch(self):
        doc = _fixture_doc(entries=[
            {"scenario": "mock_technique_01",
             "frameworks": [{"framework": "owasp_agentic_top_10", "skills": ["agentic-attack"],
                             "evidence_mode": "bogus"}]},
        ])
        rc, run_dir = self._drive_with_mapping(doc)
        self.assertNotEqual(rc, 0, "结构非法 fail-closed 拒跑（§4.4⑤，spawn 之前）")
        result = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["reason"], "coverage_registry_invalid")
        events = evidence.read_chain(run_dir)
        self.assertTrue(any(e.get("event") == "coverage.registry_invalid" for e in events),
                        "失败事件入链（诚实记录）")
        self.assertNotIn("argv", result, "拒跑路径不得携带 argv（未至调度面）")

    def test_mapping_file_missing_fails_closed(self):
        scope_path = self.tmpdir() / "scope.json"
        self.write_scope(scope_path, targets=["mock_exam"])
        argv = ["run", "--intent", "exam", "--scenario", "mock_technique_01",
                "--target", str(MOCK_TARGET), "--scope", str(scope_path)]
        missing = self.tmpdir() / "nope.yaml"
        with mock.patch.object(run_mod, "FRAMEWORK_MAPPING_PATH", missing):
            rc = run_mod.main(argv)
        self.assertNotEqual(rc, 0, "映射文件缺失 = 不可验证即拒绝（§4.1 fail-closed）")
        runs = {p.name for p in RUNS_ROOT.glob("*")} - self._pre_runs
        result = json.loads((RUNS_ROOT / next(iter(runs)) / "result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["reason"], "coverage_registry_invalid")


class TestV4RebuildWithCoverage(unittest.TestCase):
    """V4 含覆盖行逐字节重建（completed 路径单元级，C03 先例）。"""

    def setUp(self):
        self._run_dir = RUNS_ROOT / f"{run_mod.new_run_id()}"
        self._run_dir.mkdir(parents=True, exist_ok=True)

    def tearDown(self):
        shutil.rmtree(self._run_dir, ignore_errors=True)

    def test_rebuild_byte_identical_with_coverage(self):
        run_dir = self._run_dir
        for event in ({"event": "run.planned", "intent": "exam"},
                      {"event": "run.running"},
                      {"event": "scope.verified", "scope_id": "scope-d02"},
                      {"event": "framework.coverage", "scenario": "mock_agentic_01",
                       "registrations": [ROW_A, ROW_B]}):
            evidence.append_event(run_dir, {**event, "ts": "2026-12-19T00:00:00+00:00"})
        result = {"run_id": run_dir.name, "status": "completed", "dry_run": False,
                  "degraded": False, "reason": "ok", "argv": ["stub", "argv"]}
        (run_dir / "result.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        evidence.write_evidence_package(run_dir, REPO, records=[], raw_output_bytes=b"",
                                        scope_path=None)
        summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["framework_coverage"], [ROW_A, ROW_B])
        rebuilt = evidence.rebuild_summary_and_report(run_dir)
        self.assertTrue(rebuilt["summary_match"] and rebuilt["report_match"],
                        "V4：framework_coverage 段随事件确定性重建")


if __name__ == "__main__":
    unittest.main()
