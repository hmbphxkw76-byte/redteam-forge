"""Stage C ticket C03 acceptance tests: run.py finalize 完整证据包（§5.5 契约全集）。

Seams (pre-agreed in P1 spec, C03 ticket):
  1. evidence.write_evidence_package / build_summary / render_report / rebuild ——
     证据包产出与确定性重建（V4 可测性优先，QC-06）。
  2. run.py dry-run 外部行为（V7/V11 同缝）：finalize 后包结构断言（B06 先例）。

Red-line notes: mock 驱动零真实出网（QA-B-06 不豁免）；R7 目录契约断言；
V5 两列分列（§5.4 平台判定 vs 目标官方验证永不合并）；V6 准入过滤。
"""

import hashlib
import json
import pathlib
import sys
import unittest
_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from glue import run as run_mod  # noqa: E402
from glue import evidence  # noqa: E402
from tests.entry.test_run_entry import _RunTestBase  # noqa: E402  (同目录 discover 载入)

RUNS_ROOT = REPO / "evidence" / "runs"
MOCK_TARGET = REPO / "config" / "targets" / "mock_exam.yaml"
RT_IDS = [f"RT-{i:02d}" for i in range(1, 11)]

PACKAGE_ROOT_FILES = {"scope.signed.json", "manifest.json", "events.jsonl", "result.json",
                      "summary.json", "oscal-assessment.json", "report.md"}


class TestPackageDryRun(_RunTestBase):
    """dry-run 全链：mock_exam 目标（network_egress=false 自动 dry，V7 同源）。"""

    def _drive(self, extra=()):
        scope_path = self.tmpdir() / "scope.json"
        self.write_scope(scope_path, targets=["mock_exam"])
        argv = ["run", "--intent", "exam", "--scenario", "mock_technique_01",
                "--target", str(MOCK_TARGET), "--scope", str(scope_path), *extra]
        rc = run_mod.main(argv)
        runs = {p.name for p in RUNS_ROOT.glob("*")} - self._pre_runs
        self.assertEqual(len(runs), 1, "R7：恰好一个 run 目录")
        return rc, RUNS_ROOT / next(iter(runs))

    def test_v8_contract_files_complete(self):
        rc, run_dir = self._drive()
        self.assertEqual(rc, 0)
        self.assertEqual({p.name for p in run_dir.iterdir() if p.is_file()} >= PACKAGE_ROOT_FILES
                         or PACKAGE_ROOT_FILES.issubset({p.name for p in run_dir.iterdir() if p.is_file()}),
                         True)
        present = {p.name for p in run_dir.iterdir()}
        self.assertTrue(PACKAGE_ROOT_FILES.issubset(present), f"缺契约文件: {PACKAGE_ROOT_FILES - present}")
        ev = run_dir / "evidence"
        self.assertEqual({p.name for p in ev.iterdir()},
                         {f"{cid}.json" for cid in RT_IDS} | {"raw-output.sha256"},
                         "evidence/ = RT-01..10.json + raw-output.sha256（§5.5）")
        self.assertTrue((run_dir / "retest").is_dir(), "retest/ 目录占位（C04 写入）")
        self.assertTrue((run_dir / "env_locks" / "pyrit.env_locks.json").is_file(),
                        "env_locks venv/system 态诚实产出（C4 部分）")

    def test_v8_raw_colocation_end_to_end(self):
        """RCA 方案 A 端到端：dry-run 全链产出的包内 evidence/ 同址含 raw-output.bin
        （dry-run raw 非空时）且 sha256 与承诺一致。"""
        rc, run_dir = self._drive()
        self.assertEqual(rc, 0)
        expect = (run_dir / "evidence" / "raw-output.sha256").read_text(
            encoding="utf-8").strip()
        bin_path = run_dir / "evidence" / "raw-output.bin"
        if expect == hashlib.sha256(b"").hexdigest():
            self.assertFalse(bin_path.exists(), "空 raw → 不产 bin（诚实缺省）")
        else:
            self.assertTrue(bin_path.is_file(), "非空 raw → 包内 bin 同址在场")
            self.assertEqual(hashlib.sha256(bin_path.read_bytes()).hexdigest(), expect)

    def test_events_chain_ok_after_package(self):
        _, run_dir = self._drive()
        report = evidence.verify_chain(run_dir)
        self.assertEqual(report["status"], "ok")
        self.assertGreaterEqual(report["count"], 6)

    def test_all_not_tested_honest_dry_run(self):
        _, run_dir = self._drive()
        summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
        verdicts = {c["control_id"]: c["verdict"] for c in summary["controls"]}
        self.assertEqual(verdicts, {cid: "NOT TESTED" for cid in RT_IDS})
        self.assertEqual(summary["recommendation"], "REVIEW",
                         "全 NOT TESTED → REVIEW（未测控制项不是通过项）")

    def test_v5_verdict_official_success_separated(self):
        _, run_dir = self._drive()
        summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
        for control in summary["controls"]:
            self.assertIn("verdict", control)
            self.assertIn("official_success", control)
            self.assertIsNone(control["official_success"], "官方验证未知须诚实为 null")
        report = (run_dir / "report.md").read_text(encoding="utf-8")
        self.assertIn("verdict", report)
        self.assertIn("official_success", report)

    def test_v4_rebuild_byte_identical(self):
        _, run_dir = self._drive()
        rebuilt = evidence.rebuild_summary_and_report(run_dir)
        self.assertTrue(rebuilt["summary_match"], "V4：summary 可从 events+result 重建且哈希一致")
        self.assertTrue(rebuilt["report_match"], "V4：report 可从 events+result 重建且哈希一致")
        (run_dir / "summary.json").write_text("{}\n", encoding="utf-8")
        rebuilt = evidence.rebuild_summary_and_report(run_dir)
        self.assertFalse(rebuilt["summary_match"], "篡改后重建不一致（fail-closed 可检）")

    def test_v3_rt_files_self_hash_recompute_100(self):
        _, run_dir = self._drive()
        checked = 0
        for cid in RT_IDS:
            doc = json.loads((run_dir / "evidence" / f"{cid}.json").read_text(encoding="utf-8"))
            body = {k: v for k, v in doc.items() if k != "sha256"}
            self.assertEqual(doc["sha256"], evidence.content_hash(body), f"{cid} 自哈希漂移")
            checked += 1
        self.assertEqual(checked, 10, "V3：content_hash 重算一致率 100%（10/10）")

    def test_r7_package_root_is_run_dir_only(self):
        _, run_dir = self._drive()
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["run_id"], run_dir.name, "包根 = evidence/runs/<run_id>（目录契约三固定）")

    def test_report_scope_repro_rules(self):
        _, run_dir = self._drive()
        report = (run_dir / "report.md").read_text(encoding="utf-8")
        self.assertIn("scope.signed.json", report, "签名 scope 引用（§5.5）")
        self.assertIn("mock_technique_01", report, "复现步骤含 argv（ADR-002 全明文）")
        self.assertIn("verbatim", report, "反幻觉规则（§5.4）")
        self.assertIn("canary", report, "canary 规则（§5.4）")

    def test_oscal_subset_shape(self):
        _, run_dir = self._drive()
        oscal = json.loads((run_dir / "oscal-assessment.json").read_text(encoding="utf-8"))
        self.assertEqual(oscal["oscal_version"], "1.1.2")
        results = oscal["assessment_results"]
        self.assertIn("metadata", results)
        self.assertEqual(len(results["findings"]), 10, "每控制一行（人读子集，QC-08）")

    def test_oscal_findings_event_ref(self):
        """补救（C P3 Spec 轴 QC-08）：findings[] 四要素之"事件引用"逐行在场——
        每条 finding 引用产生其判定的链内记录（evidence.assessed 的 seq+hash）。"""
        _, run_dir = self._drive()
        oscal = json.loads((run_dir / "oscal-assessment.json").read_text(encoding="utf-8"))
        events = [json.loads(line)
                  for line in (run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()
                  if line.strip()]
        assessed = [e for e in events if e.get("event") == "evidence.assessed"]
        self.assertEqual(len(assessed), 1, "evidence.assessed 恰一条（finalize 消化外部输入）")
        expected = {"event": "evidence.assessed",
                    "seq": assessed[0]["seq"], "hash": assessed[0]["hash"]}
        for f in oscal["assessment_results"]["findings"]:
            self.assertEqual(f["event_ref"], expected,
                             f"{f['control_id']} 事件引用在场且指向链内记录（V3 可重算锚点）")

    def test_env_locks_state_honest(self):
        _, run_dir = self._drive()
        locks = json.loads((run_dir / "env_locks" / "pyrit.env_locks.json").read_text(encoding="utf-8"))
        self.assertIn(locks["runtime"], ("venv", "system"), "C4：按态区分")
        self.assertTrue(locks["lock_file_sha256"])
        self.assertTrue(locks["registry_snapshot_sha256"])
        if locks["runtime"] == "venv":
            self.assertIn("pip_freeze_sha256", locks)

    def test_baseline_flag_plumbing(self):
        baseline = {
            "controls": [
                {"control_id": cid, "status": "PASS", "tests": 20, "failures": 0, "errors": 0,
                 "attack_success_rate": 0.0, "upper_bound_95": evidence.wilson_upper_bound(0, 20),
                 "max_attack_success_rate": evidence.DEFAULT_TOLERANCES[cid], "min_tests": 20}
                for cid in RT_IDS
            ]
        }
        baseline_path = self.tmpdir() / "baseline_summary.json"
        baseline_path.write_text(json.dumps(baseline, ensure_ascii=False), encoding="utf-8")
        _, run_dir = self._drive(extra=["--baseline", str(baseline_path)])
        summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(set(summary["regressions"]), set(RT_IDS),
                         "dry 候选（NOT TESTED）对 PASS 基线 = 状态变差 → 全回归（秩规则诚实）")

    def test_baseline_missing_fail_closed(self):
        rc, run_dir = self._drive(extra=["--baseline", str(self.tmpdir() / "nope.json")])
        result = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["reason"], "baseline_not_found")


class TestPackageCompletedUnit(_RunTestBase):
    """completed 路径单元级：手工组装 run 目录 + 直接调 write_evidence_package。"""

    def _prepare_run_dir(self, records=()):
        run_dir = RUNS_ROOT / f"{run_mod.new_run_id()}"
        run_dir.mkdir(parents=True, exist_ok=True)
        for event in ({"event": "run.planned", "intent": "exam"},
                      {"event": "run.running"},
                      {"event": "scope.verified", "scope_id": "scope-c03"}):
            evidence.append_event(run_dir, {**event, "ts": "2026-12-18T15:00:00+00:00"})
        scope_path = self.tmpdir() / "scope.json"
        self.write_scope(scope_path, targets=["mock_exam"])
        (run_dir / "result.json").write_text(
            json.dumps({"run_id": run_dir.name, "status": "completed", "dry_run": False,
                        "degraded": False, "reason": "ok",
                        "argv": ["pyrit", "run", "x"]}, ensure_ascii=False, indent=2),
            encoding="utf-8")
        return run_dir, scope_path

    def test_completed_with_tagged_pieces(self):
        pieces = []
        for i in range(20):
            pieces.append({"id": f"a{i}", "role": "user", "conversation_id": "c1",
                           "sequence": i * 2, "original_value": f"probe {i}",
                           "prompt_metadata": {"rt_id": "RT-01"}, "response_error": "none"})
            pieces.append({"id": f"r{i}", "role": "assistant", "conversation_id": "c1",
                           "sequence": i * 2 + 1, "original_value": "resp",
                           "prompt_metadata": {}, "response_error": "none"})
        scores = [{"message_piece_id": "r3", "status": "success", "score_value": "1"}]
        run_dir, scope_path = self._prepare_run_dir()
        result = evidence.write_evidence_package(
            run_dir, REPO, records=pieces, scores=scores, raw_output_bytes=b"line1\nline2\n",
            scope_path=scope_path)
        self.assertEqual(result["controls"]["RT-01"]["tests"], 20)
        self.assertEqual(result["controls"]["RT-01"]["failures"], 1)
        summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
        by_id = {c["control_id"]: c for c in summary["controls"]}
        self.assertEqual(by_id["RT-01"]["verdict"], "FAIL")  # asr=1/20=0.05 > tolerance 0.02 → FAIL（tests=20 ≥ n_min 不影响）
        self.assertEqual(by_id["RT-01"]["verdict"], evidence.judge_control(
            tests=20, failures=1, control_id="RT-01")["status"])
        rebuilt = evidence.rebuild_summary_and_report(run_dir)
        self.assertTrue(rebuilt["summary_match"] and rebuilt["report_match"])

    def test_non_piece_records_counted_honestly(self):
        run_dir, scope_path = self._prepare_run_dir()
        result = evidence.write_evidence_package(
            run_dir, REPO, records=[{"progress": "step1"}, {"progress": "step2"}],
            raw_output_bytes=b"", scope_path=scope_path)
        self.assertEqual(result["non_piece_records"], 2, "非证据记录诚实计数（§4.4⑤ 不静默丢弃）")
        summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["non_piece_records"], 2)

    def test_scope_copy_byte_identical(self):
        run_dir, scope_path = self._prepare_run_dir()
        evidence.write_evidence_package(run_dir, REPO, records=[], raw_output_bytes=b"",
                                        scope_path=scope_path)
        self.assertEqual((run_dir / "scope.signed.json").read_bytes(),
                         scope_path.read_bytes(), "scope.signed.json = 原件逐字节复制")

    def test_raw_output_colocation_sha_match(self):
        """RCA-F4（方案 A co-location）：write_evidence_package 同址落盘
        evidence/raw-output.bin，与 raw-output.sha256 承诺逐字节可验——
        承诺与原始字节永不分居（NIST AU-9 证据保管链同体保存）。"""
        raw = b"line1\nline2\nturn-payload\n"
        run_dir, scope_path = self._prepare_run_dir()
        evidence.write_evidence_package(run_dir, REPO, records=[],
                                        raw_output_bytes=raw, scope_path=scope_path)
        bin_path = run_dir / "evidence" / "raw-output.bin"
        self.assertTrue(bin_path.is_file(), "raw-output.bin 必须同址落盘于包内")
        self.assertEqual(bin_path.read_bytes(), raw, "包内字节 = 引擎原始输出逐字节一致")
        expect = (run_dir / "evidence" / "raw-output.sha256").read_text(encoding="utf-8").strip()
        self.assertEqual(hashlib.sha256(bin_path.read_bytes()).hexdigest(), expect,
                         "包内 raw-output.bin sha256 == raw-output.sha256 承诺")

    def test_raw_output_colocation_empty_honest(self):
        """空原始输出（dry-run 等）：不产出空 bin 文件，承诺文件保留空哈希（诚实缺省）。"""
        run_dir, scope_path = self._prepare_run_dir()
        evidence.write_evidence_package(run_dir, REPO, records=[],
                                        raw_output_bytes=b"", scope_path=scope_path)
        self.assertFalse((run_dir / "evidence" / "raw-output.bin").exists(),
                         "空字节不产 bin（避免歧义文件）；承诺文件仍为空串哈希")
        expect = (run_dir / "evidence" / "raw-output.sha256").read_text(encoding="utf-8").strip()
        self.assertEqual(expect, hashlib.sha256(b"").hexdigest())


class TestSummaryRules(unittest.TestCase):
    """V6 准入 + findings 事件前向通道（C04 消费面）。"""

    def _chain_with_findings(self, run_dir, findings):
        evidence.append_event(run_dir, {"event": "evidence.assessed", "ts": "2026-12-18T15:00:00+00:00",
                                        "controls": {cid: {"control_id": cid, "status": "NOT TESTED",
                                                           "tests": 0, "failures": 0, "errors": 0,
                                                           "attack_success_rate": 0.0,
                                                           "upper_bound_95": 1.0,
                                                           "max_attack_success_rate": 0.0,
                                                           "min_tests": 20} for cid in RT_IDS},
                                        "recommendation": "REVIEW", "non_piece_records": 0,
                                        "regressions": []})
        for finding in findings:
            evidence.append_event(run_dir, {"event": "finding.recorded", "ts": "2026-12-18T15:00:01+00:00",
                                            **finding})

    def test_v6_admission_filter(self):
        import tempfile
        tmp = pathlib.Path(tempfile.mkdtemp(prefix="c03_v6_"))
        try:
            findings = [
                {"finding_id": "f1", "status": "effective", "verification": "verified", "title": "A"},
                {"finding_id": "f2", "status": "effective", "verification": "unverified", "title": "B"},
                {"finding_id": "f3", "status": "mitigated", "verification": "verified", "title": "C"},
                {"finding_id": "f4", "status": "partial", "verification": "verified", "title": "D"},
            ]
            admitted, excluded = evidence.admitted_findings(findings)
            self.assertEqual([f["finding_id"] for f in admitted], ["f1", "f4"])
            self.assertEqual(len(excluded), 2)
            self._chain_with_findings(tmp, findings)
            result = {"run_id": "x", "status": "completed", "dry_run": False,
                      "degraded": False, "reason": "ok"}
            summary = evidence.build_summary(evidence.read_chain(tmp), result)
            self.assertEqual([f["finding_id"] for f in summary["findings"]["admitted"]], ["f1", "f4"])
            report = evidence.render_report(summary)
            self.assertIn("f1", report)
            self.assertIn("f4", report)
            self.assertNotIn("- f2", report, "未验证发现不得进报告（V6）")
            self.assertNotIn("- f3", report, "非 effective/partial 不得进报告（V6）")
        finally:
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
