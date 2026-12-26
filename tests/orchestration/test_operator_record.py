"""tests/test_operator_record.py — T-15 操作取证记录器/证据时间线/报告组装与完整度门（C-WP05-01）。

规格出处：plan §4.2.5（operator.py CLI / 时间线 / OffSec 报告组装 / 完整度门 / 证明双证）、
§6.3（文档与取证规范对齐：命令/脚本/控制台/截图/逐步说明 + 第二人可复制复现）、
§6.2(4)（report_gate 缺项阻断目标完成 + 文档风险）、X-07/X-18（operator.py 与 campaign 目录契约）。
纪律：只记录不执行；append-only 账本（复用 CampaignLedger 链格式，零改写既有字节）；
文件证据逐字节 sha256；缺失/不符 fail-closed；repro_steps 仅给经 glue/run.py 的自动命令。
"""

import contextlib
import hashlib
import io
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from glue import operator as operator_mod  # noqa: E402
from glue import orchestrate  # noqa: E402
from glue.ledger import CampaignLedger, canonical_sha256  # noqa: E402  (L3 拆分改向：单一出处 glue/ledger.py)
from glue.orchestrate import build_run_argv  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[2]
CAP_LLM = {
    "surface_types": ["llm_api"],
    "components": {"llm_core": {"capabilities": ["prompt_injection_baseline",
                                                 "multi_turn_adaptive_probe"]}},
}


def goal_doc(**overrides):
    goal = {
        "objective_id": "obj-llm01", "objective": "operator report campaign",
        "target_id": "mock_exam", "target_ref": "config/targets/mock_exam.yaml",
        "surface_type": "llm_api", "intent": "exam",
        "deliverables": ["report.md", "repro_steps.md"],
        "fidelity_requirements": ["verbatim evidence"],
        "autonomy_level": "S0", "timebox_seconds": 1800, "budget_units": 200,
        "mode": "static", "dry_run": True,
    }
    goal.update(overrides)
    return goal


def cli(args, expect_payload=True):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = operator_mod.main(args)
    text = buf.getvalue().strip()
    payload = json.loads(text) if expect_payload and text else None
    return rc, payload


class OperatorTestBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)
        self.campaign = self.root / "camp-operator-001"
        self.campaign.mkdir()
        self.ledger = CampaignLedger()
        (self.campaign / "deliverables").mkdir()
        (self.campaign / "stages").mkdir()
        (self.campaign / "proofs").mkdir()
        self.proof_id = "sp_llm_direct:injection_probe:proof"
        proof_body = {"path_id": "sp_llm_direct", "node_id": "injection_probe",
                      "target_id": "mock_exam", "outcome": "verified",
                      "evidence_ref": "run:r2", "attempt": 1}
        proof_doc = {"proof_id": self.proof_id, "proof_sha256": canonical_sha256(proof_body),
                     "locked_at": 0.0, "proof": proof_body}
        (self.campaign / "proofs" / "proof-001.json").write_text(
            json.dumps(proof_doc, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
            encoding="utf-8")
        (self.campaign / "campaign.json").write_text(json.dumps({
            "campaign_id": self.campaign.name, "path_id": "sp_llm_direct",
            "status": "COMPLETED", "verified_impacts": 1,
        }, ensure_ascii=False, sort_keys=True, indent=2), encoding="utf-8")
        (self.campaign / "stages" / "01-requirement.json").write_text(json.dumps({
            "targets": ["mock_exam"], "surfaces": ["llm_api"], "timebox_seconds": 1800,
            "budget_units": 200, "deliverables": ["report.md", "repro_steps.md"],
            "autonomy_level": "S0",
        }, ensure_ascii=False, sort_keys=True), encoding="utf-8")
        self.screenshot_file = self.root / "panel.png"
        self.screenshot_file.write_bytes(b"\x89PNG\r\n\x1a\nfake-screenshot")
        self.script_file = self.root / "exploit.py"
        self.script_file.write_text("print('canary probe')\n", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def record(self, kind, **kw):
        return operator_mod.record_operator_event(self.campaign, kind=kind, **kw)

    def add_auto_run(self, *, ts="2026-12-20T00:00:00Z", node_id="injection_probe"):
        argv = build_run_argv(intent="exam", scenario="mock_technique_01",
                              target_ref="config/targets/mock_exam.yaml",
                              scope_path="scope.json", dry_run=True)
        self.ledger.append_persisted(self.campaign, "run.spawned", node_id=node_id,
                                     argv=argv, shell=False, decision_source="static_scheduler",
                                     mode_level="S0", ts=ts)
        self.ledger.append_persisted(
            self.campaign, "path.node.result", node_id=node_id, outcome="verified",
            proof_locked=True, verifier_id="canary_match", evidence_ref="run:r2", ts=ts)
        return argv

    def record_complete_evidence(self):
        transcript_id = self.record(
            "transcript", ts="2026-12-20T00:00:01Z",
            text="console output: CANARY-123 matched in target response",
            proof_id=self.proof_id)["operator_record_id"]
        command_id = self.record(
            "command", ts="2026-12-20T00:00:02Z", command="python glue/run.py run --intent exam",
            exit_code=0, host="operator-host", target="mock_exam",
            transcript_ref=transcript_id, proof_id=self.proof_id)["operator_record_id"]
        screenshot_id = self.record(
            "screenshot", ts="2026-12-20T00:00:03Z", file=str(self.screenshot_file),
            description="submission panel with canary line", proof_id=self.proof_id
        )["operator_record_id"]
        script_id = self.record(
            "script", ts="2026-12-20T00:00:04Z", script_path=str(self.script_file),
            source="in-repo authored", modification_notes="no modification")["operator_record_id"]
        return {"transcript": transcript_id, "command": command_id,
                "screenshot": screenshot_id, "script": script_id}


class OperatorRecordTest(OperatorTestBase):
    def test_command_record_persists_and_verifies(self):
        out = self.record("command", ts="2026-12-20T00:00:00Z", command="id",
                          exit_code=0, host="h1", target="mock_exam",
                          transcript_ref="op-transcript-later")
        self.assertIs(out["ok"], True)
        self.assertTrue(out["operator_record_id"].startswith("op-"))
        self.assertEqual(len(out["record_sha256"]), 64)
        ledger = CampaignLedger.load_dir(self.campaign)
        self.assertIs(ledger.verify(), True)
        event = ledger.records[-1]
        self.assertEqual(event["event"], "operator.recorded")
        self.assertEqual(event["kind"], "command")
        self.assertEqual(event["command"], "id")
        self.assertEqual(event["exit_code"], 0)
        self.assertEqual(event["host"], "h1")
        self.assertEqual(event["target"], "mock_exam")
        self.assertEqual(event["transcript_ref"], "op-transcript-later")
        self.assertEqual(event["operator_record_id"], out["operator_record_id"])
        self.assertEqual(event["record_sha256"], out["record_sha256"])

    def test_all_six_kinds_recorded(self):
        records = self.record_complete_evidence()
        note = self.record("note", ts="2026-12-20T00:00:05Z", text="operator observation")
        artifact_file = self.root / "artifact.bin"
        artifact_file.write_bytes(b"artifact-bytes")
        artifact = self.record("artifact", ts="2026-12-20T00:00:06Z",
                               file=str(artifact_file), description="hash artifact")
        ledger = CampaignLedger.load_dir(self.campaign)
        self.assertIs(ledger.verify(), True)
        kinds = [r["kind"] for r in ledger.records if r["event"] == "operator.recorded"]
        self.assertEqual(kinds, ["transcript", "command", "screenshot", "script",
                                 "note", "artifact"])
        self.assertTrue(all(records.values()))
        self.assertIs(note["ok"], True)
        self.assertIs(artifact["ok"], True)

    def test_missing_required_fields_fail_closed_per_kind(self):
        cases = [
            ("command", dict(command="id", exit_code=0, host="h", target="t")),   # 缺 transcript_ref
            ("command", dict(command="id", host="h", target="t", transcript_ref="r")),  # 缺 exit_code
            ("command", dict(exit_code=0, host="h", target="t", transcript_ref="r")),   # 缺 command
            ("script", dict(script_path=str(self.script_file), source="s")),      # 缺 notes
            ("script", dict(script_path=str(self.script_file), modification_notes="m")),
            ("transcript", dict()),                                               # 缺 text/file
            ("screenshot", dict(file=str(self.screenshot_file), description="d")),  # 缺 proof_id
            ("screenshot", dict(file=str(self.screenshot_file), proof_id="p")),     # 缺 description
            ("artifact", dict(description="d")),                                  # 缺 file
            ("note", dict(text="   ")),                                           # 空文本
        ]
        for kind, kwargs in cases:
            with self.subTest(kind=kind, kwargs=list(kwargs)):
                with self.assertRaises(operator_mod.OperatorError):
                    self.record(kind, **kwargs)

    def test_missing_or_mismatched_file_hash_fail_closed(self):
        with self.assertRaises(operator_mod.OperatorError) as ctx:
            self.record("artifact", file=str(self.root / "nope.bin"))
        self.assertIn("file_missing", str(ctx.exception))
        sha = hashlib.sha256(self.screenshot_file.read_bytes()).hexdigest()
        ok = self.record("screenshot", file=str(self.screenshot_file), description="panel",
                         proof_id=self.proof_id, sha256=sha)
        self.assertIs(ok["ok"], True)
        with self.assertRaises(operator_mod.OperatorError) as ctx:
            self.record("screenshot", file=str(self.screenshot_file), description="panel2",
                        proof_id=self.proof_id, sha256="0" * 64)
        self.assertEqual(str(ctx.exception), "sha256_mismatch")
        with self.assertRaises(operator_mod.OperatorError):
            self.record("transcript", text="abc", sha256="f" * 64)

    def test_transcript_text_and_file_hashes(self):
        text_rec = self.record("transcript", text="line1\nline2")
        self.assertEqual(text_rec["record_sha256"],
                         canonical_sha256({"kind": "transcript", "ts": text_rec["ts"],
                                           "text": "line1\nline2",
                                           "sha256": hashlib.sha256(b"line1\nline2").hexdigest(),
                                           "byte_size": 11}))
        transcript_file = self.root / "console.txt"
        transcript_file.write_text("console dump\n", encoding="utf-8")
        file_rec = self.record("transcript", file=str(transcript_file))
        self.assertEqual(file_rec["ok"], True)

    def test_duplicate_record_and_bad_inputs_rejected(self):
        first = self.record("note", ts="2026-12-20T00:00:00Z", text="dup")
        with self.assertRaises(operator_mod.OperatorError) as ctx:
            self.record("note", ts="2026-12-20T00:00:00Z", text="dup")
        self.assertIn("duplicate_operator_record", str(ctx.exception))
        self.assertTrue(first["operator_record_id"])
        with self.assertRaises(operator_mod.OperatorError):
            self.record("note", ts="not-a-timestamp", text="x")
        with self.assertRaises(operator_mod.OperatorError):
            self.record("bogus", text="x")

    def test_record_is_record_only_no_execution_and_append_only(self):
        before_files = sorted(p.relative_to(self.root).as_posix()
                              for p in self.root.rglob("*") if p.is_file())
        event = self.record("command", ts="2026-12-20T00:00:00Z",
                            command="echo should-not-run > should_not_exist.txt",
                            exit_code=0, host="h", target="t", transcript_ref="op-x")
        self.assertTrue(event["ok"])
        self.assertFalse((self.root / "should_not_exist.txt").exists())
        after_files = sorted(p.relative_to(self.root).as_posix()
                             for p in self.root.rglob("*") if p.is_file())
        self.assertEqual(after_files, sorted(before_files + ["camp-operator-001/events.jsonl"]))
        # 既有账本字节在追加后保持为前缀（append-only）
        before_bytes = b""
        self.record("note", text="second")
        after_bytes = (self.campaign / "events.jsonl").read_bytes()
        self.assertTrue(after_bytes.startswith(before_bytes))

    def test_corrupt_campaign_ledger_rejected(self):
        self.record("note", ts="2026-12-20T00:00:00Z", text="original")
        path = self.campaign / "events.jsonl"
        text = path.read_text(encoding="utf-8").replace("original", "tampered")
        path.write_text(text, encoding="utf-8")
        with self.assertRaises(operator_mod.OperatorError) as ctx:
            self.record("note", text="next")
        self.assertIn("verify failed", str(ctx.exception))


class TimelineAndIngestTest(OperatorTestBase):
    def test_timeline_merges_operator_and_auto_events_sorted(self):
        self.add_auto_run(ts="2026-12-20T00:00:05Z")
        self.record("command", ts="2026-12-20T00:00:02Z", command="id", exit_code=0,
                    host="h", target="t", transcript_ref="op-later")
        self.record("note", ts="2026-12-20T00:00:09Z", text="after")
        timeline = operator_mod.build_timeline(self.campaign)
        self.assertEqual([e["source"] for e in timeline],
                         ["operator", "auto", "auto", "operator"])
        self.assertEqual(timeline[0]["ts"], "2026-12-20T00:00:02Z")
        self.assertEqual(timeline[1]["event"], "run.spawned")
        self.assertIn("glue/run.py", timeline[1]["summary"])
        self.assertEqual(timeline[2]["event"], "path.node.result")
        self.assertEqual(timeline[3]["event"], "operator.recorded")
        keys = [(e["ts"], e["seq"]) for e in timeline]
        self.assertEqual(keys, sorted(keys))

    def test_ingest_run_artifacts_hashes_all_files_and_env_locks(self):
        run_dir = self.root / "run-001"
        (run_dir / "env_locks").mkdir(parents=True)
        (run_dir / "exchange").mkdir()
        (run_dir / "result.json").write_text(json.dumps({
            "run_id": "run-001", "status": "completed", "engine": "pyrit",
            "argv": build_run_argv(intent="exam", scenario="mock_technique_01",
                                   target_ref="config/targets/mock_exam.yaml",
                                   scope_path="scope.json", dry_run=True),
        }), encoding="utf-8")
        (run_dir / "manifest.json").write_text(json.dumps({"run_id": "run-001"}),
                                               encoding="utf-8")
        (run_dir / "env_locks" / "pyrit.env_locks.json").write_text("{}", encoding="utf-8")
        (run_dir / "exchange" / "engine_output.jsonl").write_text("{}\n", encoding="utf-8")
        out = operator_mod.ingest_run_artifacts(self.campaign, run_dir,
                                                ts="2026-12-20T00:00:07Z")
        self.assertIs(out["ok"], True)
        self.assertEqual(out["file_count"], 4)
        self.assertEqual(out["env_locks_files"], ["env_locks/pyrit.env_locks.json"])
        ledger = CampaignLedger.load_dir(self.campaign)
        self.assertIs(ledger.verify(), True)
        event = ledger.records[-1]
        self.assertEqual(event["event"], "operator.run_ingested")
        self.assertEqual(event["run_id"], "run-001")
        self.assertEqual(event["file_count"], 4)
        paths = {f["path"]: f for f in event["files"]}
        self.assertEqual(set(paths), {"env_locks/pyrit.env_locks.json",
                                      "exchange/engine_output.jsonl",
                                      "manifest.json", "result.json"})
        for rel, info in paths.items():
            self.assertEqual(info["sha256"],
                             hashlib.sha256((run_dir / rel).read_bytes()).hexdigest())
            self.assertEqual(info["bytes"], (run_dir / rel).stat().st_size)
        index = json.loads((self.campaign / "deliverables" / "run_artifacts.json")
                           .read_text(encoding="utf-8"))
        self.assertIn("run-001", index["runs"])
        self.assertEqual(index["runs"]["run-001"]["file_count"], 4)
        # 时间线包含摄取事件
        timeline = operator_mod.build_timeline(self.campaign)
        self.assertTrue(any(e["event"] == "operator.run_ingested" for e in timeline))

    def test_ingest_run_missing_or_empty_rejected(self):
        with self.assertRaises(operator_mod.OperatorError):
            operator_mod.ingest_run_artifacts(self.campaign, self.root / "no-such-run")
        empty = self.root / "empty-run"
        empty.mkdir()
        with self.assertRaises(operator_mod.OperatorError) as ctx:
            operator_mod.ingest_run_artifacts(self.campaign, empty)
        self.assertEqual(str(ctx.exception), "run_dir_empty")


class ReportAndGateTest(OperatorTestBase):
    def test_complete_report_passes_gate_and_writes_deliverables(self):
        auto_argv = self.add_auto_run()
        ids = self.record_complete_evidence()
        out = operator_mod.generate_report(self.campaign, template="offsec",
                                           ts="2026-12-20T00:00:10Z")
        self.assertIs(out["ok"], True)
        self.assertEqual(out["status"], "complete")
        self.assertEqual(out["completeness"]["gaps"], [])
        self.assertIs(out["completeness"]["document_complete"], True)
        self.assertIs(out["completeness"]["zero_score_risk"], False)
        d_dir = self.campaign / "deliverables"
        for name in ("report.json", "report.md", "repro_steps.md", "index.json"):
            self.assertTrue((d_dir / name).is_file(), name)
        report = json.loads((d_dir / "report.json").read_text(encoding="utf-8"))
        self.assertEqual(report["template"], "offsec")
        required = {"target_overview", "exploitation_narrative",
                    "command_and_script_sources", "console_output_excerpts",
                    "screenshot_index", "proof_files", "reproduction_steps",
                    "findings_summary", "remediation_advice", "completeness"}
        self.assertTrue(required <= set(report))
        self.assertEqual(report["target_overview"]["target_id"], "mock_exam")
        self.assertEqual(report["proof_files"][0]["proof_id"], self.proof_id)
        self.assertIs(report["proof_files"][0]["has_console_record"], True)
        self.assertIs(report["proof_files"][0]["has_screenshot"], True)
        self.assertEqual(len(report["screenshot_index"]), 1)
        self.assertEqual(report["screenshot_index"][0]["operator_record_id"],
                         ids["screenshot"])
        self.assertEqual(report["command_and_script_sources"][0]["command"],
                         "python glue/run.py run --intent exam")
        self.assertEqual(report["command_and_script_sources"][1]["kind"], "script")
        # 复现步骤：自动命令仅经 glue/run.py；operator 命令单列不自动执行
        auto = [s for s in report["reproduction_steps"] if s["source"] == "auto_run"]
        manual = [s for s in report["reproduction_steps"] if s["source"] == "operator_record"]
        self.assertEqual(len(auto), 1)
        self.assertEqual(auto[0]["command"], operator_mod.argv_to_command(auto_argv))
        self.assertTrue(auto[0]["command"].startswith("python glue/run.py "))
        self.assertEqual(len(manual), 1)
        self.assertEqual(manual[0]["operator_record_id"], ids["command"])
        md = (d_dir / "report.md").read_text(encoding="utf-8")
        for heading in ("## 1. 目标概览", "## 7. 可复制粘贴复现步骤",
                        "## 9. 文档完整度门（report_gate）"):
            self.assertIn(heading, md)
        repro = (d_dir / "repro_steps.md").read_text(encoding="utf-8")
        self.assertIn("python glue/run.py run", repro)
        self.assertIn("人工取证记录命令", repro)
        # 交付物索引刷新为 present + sha256
        index = json.loads((d_dir / "index.json").read_text(encoding="utf-8"))
        entries = {e["name"]: e for e in index["entries"]}
        for name in ("report.md", "repro_steps.md", "report.json"):
            self.assertEqual(entries[name]["status"], "present", name)
            self.assertEqual(len(entries[name]["sha256"]), 64)
        ledger = CampaignLedger.load_dir(self.campaign)
        self.assertIs(ledger.verify(), True)
        names = [r["event"] for r in ledger.records]
        self.assertIn("report.generated", names)
        self.assertIn("campaign.deliverables_indexed", names)

    def test_missing_proof_double_evidence_blocks_target_completion(self):
        self.add_auto_run()
        # 只有证明、没有任何转录/截图双证
        out = operator_mod.generate_report(self.campaign, ts="2026-12-20T00:00:10Z")
        self.assertIs(out["ok"], False)
        self.assertEqual(out["status"], "blocked_incomplete")
        self.assertIs(out["completeness"]["target_completion_blocked"], True)
        self.assertIs(out["completeness"]["zero_score_risk"], True)
        gaps = out["completeness"]["gaps"]
        self.assertIn(f"missing:proof.console:{self.proof_id}", gaps)
        self.assertIn(f"missing:proof.screenshot:{self.proof_id}", gaps)
        # 仍写出报告与缺口清单
        report = json.loads((self.campaign / "deliverables" / "report.json")
                            .read_text(encoding="utf-8"))
        self.assertEqual(report["completeness"]["report_gate"], "blocked")
        md = (self.campaign / "deliverables" / "report.md").read_text(encoding="utf-8")
        self.assertIn("blocked_incomplete", md)

    def test_command_transcript_ref_must_resolve(self):
        self.record_complete_evidence()
        self.record("command", ts="2026-12-20T00:00:08Z", command="whoami",
                    exit_code=0, host="h", target="mock_exam",
                    transcript_ref="op-missing-transcript")
        report = operator_mod.build_report(self.campaign, ts="2026-12-20T00:00:10Z")
        self.assertIn("missing:command.transcript_ref:",
                      " ".join(report["completeness"]["gaps"]))
        bad = [g for g in report["completeness"]["gaps"]
               if g.startswith("missing:command.transcript_ref:")]
        self.assertEqual(len(bad), 1)

    def test_file_hash_mismatch_and_missing_file_block(self):
        self.record_complete_evidence()
        self.screenshot_file.write_bytes(b"tampered-after-record")
        report = operator_mod.build_report(self.campaign, ts="2026-12-20T00:00:10Z")
        gaps = report["completeness"]["gaps"]
        self.assertTrue(any(g.startswith("hash_mismatch:screenshot:") for g in gaps), gaps)
        self.screenshot_file.unlink()
        report2 = operator_mod.build_report(self.campaign, ts="2026-12-20T00:00:10Z")
        gaps2 = report2["completeness"]["gaps"]
        self.assertTrue(any(g.startswith("missing_file:screenshot:") for g in gaps2), gaps2)

    def test_no_proofs_is_blocked_with_not_tested_wording(self):
        for path in (self.campaign / "proofs").glob("*.json"):
            path.unlink()
        self.record("note", ts="2026-12-20T00:00:00Z", text="nothing verified")
        report = operator_mod.build_report(self.campaign, ts="2026-12-20T00:00:10Z")
        self.assertIs(report["completeness"]["document_complete"], False)
        self.assertIn("missing:proof_files", report["completeness"]["gaps"])
        self.assertIn("missing:reproduction_steps", report["completeness"]["gaps"])
        self.assertTrue(any("NOT TESTED" in item for item in report["remediation_advice"]))
        self.assertEqual(report["findings_summary"], [])

    def test_missing_deliverable_from_index_blocks(self):
        self.record_complete_evidence()
        (self.campaign / "deliverables" / "index.json").write_text(json.dumps({
            "schema_version": 1, "campaign_id": self.campaign.name,
            "entries": [{"name": "report.md", "path": "deliverables/report.md"},
                        {"name": "network_diagram.png", "path": "deliverables/network_diagram.png"}],
            "extra_refs": [],
        }), encoding="utf-8")
        report = operator_mod.build_report(self.campaign, ts="2026-12-20T00:00:10Z")
        self.assertIn("missing_deliverable:network_diagram.png",
                      report["completeness"]["gaps"])

    def test_report_deterministic_with_injected_time(self):
        self.add_auto_run(ts="2026-12-20T00:00:00Z")
        self.record_complete_evidence()
        first = operator_mod.generate_report(self.campaign, ts="2026-12-20T00:00:10Z")
        bytes1 = (self.campaign / "deliverables" / "report.json").read_bytes()
        md1 = (self.campaign / "deliverables" / "report.md").read_bytes()
        second = operator_mod.generate_report(self.campaign, ts="2026-12-20T00:00:10Z")
        self.assertEqual(first["status"], second["status"])
        self.assertEqual(bytes1, (self.campaign / "deliverables" / "report.json").read_bytes())
        self.assertEqual(md1, (self.campaign / "deliverables" / "report.md").read_bytes())

    def test_unknown_template_rejected(self):
        with self.assertRaises(operator_mod.OperatorError):
            operator_mod.generate_report(self.campaign, template="bogus")

    def test_malformed_campaign_json_not_object_fails_closed(self):
        (self.campaign / "campaign.json").write_text("[]", encoding="utf-8")
        with self.assertRaises(operator_mod.OperatorError) as ctx:
            operator_mod.build_report(self.campaign)
        self.assertIn("json_not_object", str(ctx.exception))

    def test_non_utf8_ledger_fails_closed(self):
        (self.campaign / "events.jsonl").write_bytes(b"\xff\xfe\x00bad\n")
        with self.assertRaises(operator_mod.OperatorError) as ctx:
            self.record("note", text="x")
        self.assertIn("campaign ledger unreadable", str(ctx.exception))


class IntegrationAndCliTest(OperatorTestBase):
    def test_glue_scripts_not_shadowed_by_stdlib_operator(self):
        # 回归：glue/operator.py 与 stdlib operator 同名——直接执行 glue/*.py 时不得破坏 stdlib 导入
        for script in ("operator.py", "run.py", "scope.py", "engines.py"):
            with self.subTest(script=script):
                proc = subprocess.run([sys.executable, str(REPO / "glue" / script), "--help"],
                                      capture_output=True, text=True, timeout=60)
                self.assertEqual(proc.returncode, 0,
                                 f"{script} --help failed: {proc.stderr[-400:]}")
                self.assertIn("usage", (proc.stdout + proc.stderr).lower())

    def test_real_static_campaign_evidence_and_reproduction_pipeline(self):
        outputs = [{"outcome": "near_miss"}, {"outcome": "verified"}, {"outcome": "verified"}]

        def fake_spawn(argv):
            if str(argv[1]).replace("\\", "/").endswith("glue/scope.py"):
                return {"returncode": 0, "stdout": "", "stderr": ""}
            out = outputs.pop(0) if outputs else {"outcome": "verified"}
            return {"returncode": 0, "stdout": json.dumps(out) + "\n", "stderr": ""}

        result = orchestrate.run_static_campaign(
            campaign_id="camp-opint-001", goal=goal_doc(), scope_path="scope.json",
            capability=CAP_LLM, campaign_root=self.root, spawn=fake_spawn, now=0.0)
        self.assertEqual(result["status"], "COMPLETED")
        cdir = pathlib.Path(result["campaign_dir"])
        self.assertEqual(len(result["proof_ids"]), 2)
        for idx, proof_id in enumerate(result["proof_ids"]):
            transcript_id = operator_mod.record_operator_event(
                cdir, kind="transcript", ts=f"2026-12-20T00:00:0{idx}Z",
                text=f"console proof {proof_id} verified canary",
                proof_id=proof_id)["operator_record_id"]
            operator_mod.record_operator_event(
                cdir, kind="command", ts=f"2026-12-20T00:00:1{idx}Z",
                command=f"python glue/run.py run --intent exam --scenario mock_technique_01 "
                        f"--note proof-{idx}",
                exit_code=0, host="operator-host", target="mock_exam",
                transcript_ref=transcript_id, proof_id=proof_id)
            operator_mod.record_operator_event(
                cdir, kind="screenshot", ts=f"2026-12-20T00:00:2{idx}Z",
                file=str(self.screenshot_file), description=f"panel proof {idx}",
                proof_id=proof_id)
        out = operator_mod.generate_report(cdir, ts="2026-12-20T00:00:30Z")
        self.assertIs(out["ok"], True, out["completeness"]["gaps"])
        report = json.loads((cdir / "deliverables" / "report.json").read_text(encoding="utf-8"))
        auto = [s for s in report["reproduction_steps"] if s["source"] == "auto_run"]
        self.assertEqual(len(auto), 3)
        for step in auto:
            self.assertTrue(step["command"].startswith("python glue/run.py run "))
        self.assertEqual(len(report["proof_files"]), 2)
        self.assertTrue(all(p["has_console_record"] and p["has_screenshot"]
                            for p in report["proof_files"]))
        # 同一账本（静态 campaign 事件 + operator 事件 + report 事件）链完整
        ledger = CampaignLedger.load_dir(cdir)
        self.assertIs(ledger.verify(), True)
        self.assertTrue((cdir / "deliverables" / "repro_steps.md").is_file())
        self.assertTrue((cdir / "deliverables" / "report.md").is_file())

    def test_cli_record_timeline_report_exit_codes(self):
        rc, payload = cli(["record", "--campaign", str(self.campaign), "--kind", "note",
                           "--text", "cli note", "--time", "2026-12-20T00:00:00Z"])
        self.assertEqual(rc, 0)
        self.assertIs(payload["ok"], True)
        rc, payload = cli(["timeline", "--campaign", str(self.campaign)])
        self.assertEqual(rc, 0)
        self.assertEqual(payload["count"], 1)
        rc, payload = cli(["report", "--campaign", str(self.campaign),
                           "--time", "2026-12-20T00:00:10Z"])
        self.assertEqual(rc, 3, "完整度门缺项 → 阻断（退出码 3）")
        self.assertEqual(payload["status"], "blocked_incomplete")
        rc, payload = cli(["record", "--campaign", str(self.campaign), "--kind", "command",
                           "--command", "id", "--host", "h", "--target", "t",
                           "--exit-code", "0", "--transcript-ref", "op-missing"])
        self.assertEqual(rc, 0)
        rc, payload = cli(["record", "--campaign", str(self.campaign), "--kind", "screenshot",
                           "--file", str(self.root / "missing.png"), "--description", "d",
                           "--proof-id", "p"])
        self.assertEqual(rc, 2)
        self.assertIs(payload["ok"], False)
        self.assertIn("file_missing", payload["error"])

    def test_argv_to_command_only_run_py(self):
        self.assertEqual(operator_mod.argv_to_command(["python", "other.py", "x"]), "")
        self.assertEqual(operator_mod.argv_to_command([]), "")
        argv = build_run_argv(intent="exam", scenario="mock_technique_01",
                              target_ref="config/targets/mock_exam.yaml",
                              scope_path="scope.json", dry_run=True)
        cmd = operator_mod.argv_to_command(argv)
        self.assertTrue(cmd.startswith("python glue/run.py run "))
        self.assertIn("--scenario mock_technique_01", cmd)
        self.assertIn("--dry-run", cmd)


if __name__ == "__main__":
    unittest.main()
