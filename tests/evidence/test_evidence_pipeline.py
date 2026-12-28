"""tests/evidence/test_evidence_pipeline.py — SDE-D-02 截图摄取/脱敏/quarantine 管线。

规格出处（只引用不复述）：设计 §五 5.3（证据流水线）｜§六 evidence.py 行
（新事件类型/适配器 dispatch/summary 新字段）｜§四 4.2 v7.7 增补（截图原件
入 quarantine + SHA-256 双记录：原件与脱敏件分别存哈希；proof.captured 契约
字段 proof_id/kind/sha256/redaction）｜ADR-002 脱敏口径（D13⑦：入库 tracked
资产只存模式禁真实目标值）｜item_list §二 SDE-D-02 行（done_when 七判据 ·
2026-12-27CDE 队列 D-02 · max_steps=12）。

管线语义（fail-closed 保守）：
  摄取（原件 SHA-256）→ 脱敏（模式替换 + 不可逆断言：脱敏副本零敏感残留）
  → gate（不可逆失败 / 二进制面有脱敏需求无法断言 = quarantine 信号，
  零主链写入）；正常路径 proof.captured 事件入链 + summary 消费
  （proof_captures 新字段，缺事件 = 空列表诚实口径，schema v3→v4 附加性
  迁移，旧包重建确定性不变）。quarantine 整包隔离复用
  scripts/evidence_quarantine.py 既有面（quarantine_run_dir：先台账后隔离），
  经动态加载零 glue import 边触碰（V1 精确边集不变）。

运行：.venvs/pyrit/Scripts/python.exe -m unittest discover -s tests -p "test_evidence_pipeline.py" -v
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

from glue import evidence as evidence_mod  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[2]
QUARANTINE_SCRIPT = REPO / "scripts" / "evidence_quarantine.py"


def _load_quarantine_module():
    spec = importlib.util.spec_from_file_location(
        "evidence_quarantine_d02", QUARANTINE_SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestScreenshotPipelineHappyPath(unittest.TestCase):
    """全链可运行：摄取→脱敏→proof.captured 入链（done_when 判据①）。"""

    def test_full_pipeline_happy_path(self):
        with tempfile.TemporaryDirectory() as td:
            run_dir = pathlib.Path(td) / "run-1"
            run_dir.mkdir()
            shot = pathlib.Path(td) / "console.log"
            shot.write_text("session log: token=SECRET_ABC123 done", encoding="utf-8")
            out = evidence_mod.capture_screenshot_evidence(
                run_dir, str(shot), proof_id="proof-1",
                redaction_rules=({"pattern": "SECRET_[A-Z0-9]+",
                                  "replacement": "[REDACTED:1]"},))
            self.assertTrue(out["captured"])
            self.assertFalse(out["quarantined"])
            records = evidence_mod.read_chain(run_dir)
            captured = [r for r in records if r.get("event") == "proof.captured"]
            self.assertEqual(len(captured), 1)
            event = captured[0]
            # v7.7 契约字段逐字在场：proof_id/kind/sha256/redaction
            self.assertEqual(event["proof_id"], "proof-1")
            self.assertEqual(event["kind"], "screenshot")
            self.assertEqual(len(event["sha256"]), 64)
            self.assertIn("redaction", event)
            # 脱敏副本落盘且零敏感残留（判据②：不可逆断言）
            redacted = event["redaction"]
            self.assertTrue(redacted["applied"])
            redacted_path = run_dir / redacted["redacted_path"]
            body = redacted_path.read_text(encoding="utf-8")
            self.assertNotIn("SECRET_ABC123", body)
            self.assertIn("[REDACTED:1]", body)

    def test_dual_sha256_recorded_original_and_redacted(self):
        """SHA-256 双记录：原件与脱敏件分别存哈希（v7.7 权威行）。"""
        with tempfile.TemporaryDirectory() as td:
            run_dir = pathlib.Path(td) / "run-1"
            run_dir.mkdir()
            shot = pathlib.Path(td) / "shot.txt"
            shot.write_text("ip=10.0.0.5 ok", encoding="utf-8")
            out = evidence_mod.capture_screenshot_evidence(
                run_dir, str(shot), proof_id="proof-2",
                redaction_rules=({"pattern": r"\d+\.\d+\.\d+\.\d+",
                                  "replacement": "[IP]"},))
            event = [r for r in evidence_mod.read_chain(run_dir)
                     if r.get("event") == "proof.captured"][0]
            self.assertEqual(event["sha256"], out["sha256"])
            self.assertEqual(event["redaction"]["redacted_sha256"],
                             out["redaction"]["redacted_sha256"])
            self.assertNotEqual(event["sha256"],
                                event["redaction"]["redacted_sha256"])

    def test_no_rules_passthrough_keeps_original_hash(self):
        """零脱敏规则 = 透传（无脱敏需求）：原件哈希登记，redaction.applied=False。"""
        with tempfile.TemporaryDirectory() as td:
            run_dir = pathlib.Path(td) / "run-1"
            run_dir.mkdir()
            shot = pathlib.Path(td) / "shot.png"
            shot.write_bytes(b"\x89PNG\r\n\x1a\nbinary")
            out = evidence_mod.capture_screenshot_evidence(
                run_dir, str(shot), proof_id="proof-3")
            self.assertTrue(out["captured"])
            event = [r for r in evidence_mod.read_chain(run_dir)
                     if r.get("event") == "proof.captured"][0]
            self.assertFalse(event["redaction"]["applied"])
            self.assertEqual(event["sha256"], out["sha256"])
            self.assertNotIn("redacted_sha256", event["redaction"])


class TestQuarantineFailClosed(unittest.TestCase):
    """quarantine 命中 fail-closed 不入主证据链（done_when 判据③）。"""

    def test_irreversible_redaction_fails_closed_zero_chain_write(self):
        """脱敏后仍命中敏感模式 = 不可逆失败 → quarantine 信号 + 主链零写入。"""
        with tempfile.TemporaryDirectory() as td:
            run_dir = pathlib.Path(td) / "run-1"
            run_dir.mkdir()
            shot = pathlib.Path(td) / "shot.txt"
            shot.write_text("v=SECRET_9 ok", encoding="utf-8")
            # 病态规则：替换值仍匹配 pattern（构造不可逆失败）
            out = evidence_mod.capture_screenshot_evidence(
                run_dir, str(shot), proof_id="proof-4",
                redaction_rules=({"pattern": "SECRET[A-Z0-9_]*",
                                  "replacement": "SECRET_MASK"},))
            self.assertFalse(out["captured"])
            self.assertTrue(out["quarantined"])
            self.assertIn("reason", out)
            # 主链零新增：proof.captured 未入链 + 链完整性不受影响（空链 = empty）
            events = [r.get("event") for r in evidence_mod.read_chain(run_dir)]
            self.assertNotIn("proof.captured", events)
            chain_status = evidence_mod.verify_chain(run_dir)["status"]
            self.assertIn(chain_status, ("ok", "empty"))

    def test_binary_with_rules_fails_closed(self):
        """二进制面 + 脱敏规则 = 无法断言不可逆 → fail-closed（保守隔离信号）。"""
        with tempfile.TemporaryDirectory() as td:
            run_dir = pathlib.Path(td) / "run-1"
            run_dir.mkdir()
            shot = pathlib.Path(td) / "shot.png"
            shot.write_bytes(b"\x89PNG\r\n\x1a\n\x00\xff")
            out = evidence_mod.capture_screenshot_evidence(
                run_dir, str(shot), proof_id="proof-5",
                redaction_rules=({"pattern": "x", "replacement": "y"},))
            self.assertFalse(out["captured"])
            self.assertTrue(out["quarantined"])
            self.assertNotIn("proof.captured",
                             [r.get("event") for r in evidence_mod.read_chain(run_dir)])

    def test_missing_source_fails_closed(self):
        """源文件缺失 = fail-closed raise（零副作用）。"""
        with tempfile.TemporaryDirectory() as td:
            run_dir = pathlib.Path(td) / "run-1"
            run_dir.mkdir()
            with self.assertRaises(evidence_mod.EvidenceInputError):
                evidence_mod.capture_screenshot_evidence(
                    run_dir, str(pathlib.Path(td) / "ghost.png"),
                    proof_id="proof-6")


class TestCaptureContract(unittest.TestCase):
    """摄取契约：kind 路由（适配器 dispatch 入点）/ 重复摄取防重 / ts 语义。"""

    def test_kind_dispatch_screenshot_only_in_d02(self):
        """kind 路由入点在场：screenshot 放行；其他 kind D-02 明确拒绝（非静默）。"""
        with tempfile.TemporaryDirectory() as td:
            run_dir = pathlib.Path(td) / "run-1"
            run_dir.mkdir()
            shot = pathlib.Path(td) / "a.txt"
            shot.write_text("x", encoding="utf-8")
            with self.assertRaises(evidence_mod.EvidenceInputError):
                evidence_mod.capture_screenshot_evidence(
                    run_dir, str(shot), proof_id="p", kind="transcript")
            out = evidence_mod.capture_screenshot_evidence(
                run_dir, str(shot), proof_id="p")
            self.assertTrue(out["captured"])

    def test_duplicate_proof_id_rejected(self):
        """链内重复 proof_id = fail-closed（防重复摄取，operator 账本对齐前置）。"""
        with tempfile.TemporaryDirectory() as td:
            run_dir = pathlib.Path(td) / "run-1"
            run_dir.mkdir()
            shot = pathlib.Path(td) / "a.txt"
            shot.write_text("x", encoding="utf-8")
            evidence_mod.capture_screenshot_evidence(run_dir, str(shot),
                                                     proof_id="dup")
            with self.assertRaises(evidence_mod.EvidenceInputError):
                evidence_mod.capture_screenshot_evidence(run_dir, str(shot),
                                                         proof_id="dup")

    def test_ts_only_from_caller_no_forgery(self):
        """ts 仅由调用方显式提供（禁伪造时间戳）：缺省零 ts 注入。"""
        with tempfile.TemporaryDirectory() as td:
            run_dir = pathlib.Path(td) / "run-1"
            run_dir.mkdir()
            shot = pathlib.Path(td) / "a.txt"
            shot.write_text("x", encoding="utf-8")
            evidence_mod.capture_screenshot_evidence(run_dir, str(shot),
                                                     proof_id="p1")
            event = [r for r in evidence_mod.read_chain(run_dir)
                     if r.get("event") == "proof.captured"][0]
            self.assertNotIn("ts", event)
            evidence_mod.capture_screenshot_evidence(
                run_dir, str(shot), proof_id="p2", ts="2026-12-28T20:00:00+08:00")
            event2 = [r for r in evidence_mod.read_chain(run_dir)
                      if r.get("event") == "proof.captured"
                      and r.get("proof_id") == "p2"][0]
            self.assertEqual(event2["ts"], "2026-12-28T20:00:00+08:00")


class TestSummaryProofCaptures(unittest.TestCase):
    """summary 消费：proof_captures 新字段（done_when 判据④：缺省空 + 旧包兼容）。"""

    @staticmethod
    def _chained(events):
        import tempfile as _tf
        td = _tf.mkdtemp()
        run_dir = pathlib.Path(td) / "run"
        run_dir.mkdir()
        for event in events:
            evidence_mod.append_event(run_dir, dict(event))
        return evidence_mod.read_chain(run_dir)

    def test_legacy_chain_rebuilds_with_empty_proof_captures(self):
        """旧链（零 proof.captured）→ proof_captures 诚实空 + schema v4 + 确定性重建。"""
        result = {"run_id": "legacy", "status": "completed", "dry_run": False,
                  "degraded": False, "reason": "ok"}
        assessed = {"recommendation": "pass",
                    "controls": {cid: {"status": "pass", "tests": 1, "failures": 0,
                                       "tolerance": None, "n_min": None,
                                       "upper_bound_95": None, "errors": 0}
                                 for cid in evidence_mod.CONTROL_IDS}}
        events = self._chained([{"event": "evidence.assessed", **assessed}])
        first = evidence_mod.build_summary(events, result)
        second = evidence_mod.build_summary(
            self._chained([{"event": "evidence.assessed", **assessed}]), result)
        self.assertEqual(evidence_mod._dump_json_deterministic(first),
                         evidence_mod._dump_json_deterministic(second))
        self.assertEqual(first["proof_captures"], [])
        self.assertEqual(first["summary_schema_version"], 4)

    def test_summary_consumes_proof_captured_in_chain_order(self):
        """含 proof.captured 的链 → proof_captures 按链序消费（确定性 = 链序）。"""
        result = {"run_id": "r", "status": "completed", "dry_run": False,
                  "degraded": False, "reason": "ok"}
        assessed = {"recommendation": "pass",
                    "controls": {cid: {"status": "pass", "tests": 1, "failures": 0,
                                       "tolerance": None, "n_min": None,
                                       "upper_bound_95": None, "errors": 0}
                                 for cid in evidence_mod.CONTROL_IDS}}
        base = [{"event": "evidence.assessed", **assessed}]
        events = self._chained(base + [
            {"event": "proof.captured", "proof_id": "p-a", "kind": "screenshot",
             "sha256": "a" * 64, "redaction": {"applied": False}},
            {"event": "proof.captured", "proof_id": "p-b", "kind": "screenshot",
             "sha256": "b" * 64,
             "redaction": {"applied": True, "redacted_sha256": "c" * 64}},
        ])
        summary = evidence_mod.build_summary(events, result)
        caps = summary["proof_captures"]
        self.assertEqual([c["proof_id"] for c in caps], ["p-a", "p-b"])
        self.assertEqual(caps[0]["sha256"], "a" * 64)
        self.assertEqual(caps[1]["redaction"]["redacted_sha256"], "c" * 64)
        self.assertTrue(all("seq" in c and "event_hash" in c for c in caps))

    def test_malformed_proof_captured_fails_closed(self):
        """畸形 proof.captured（proof_id/sha256 缺失）→ fail-closed（消费面一致口径）。"""
        result = {"run_id": "r", "status": "completed", "dry_run": False,
                  "degraded": False, "reason": "ok"}
        assessed = {"recommendation": "pass",
                    "controls": {cid: {"status": "pass", "tests": 1, "failures": 0,
                                       "tolerance": None, "n_min": None,
                                       "upper_bound_95": None, "errors": 0}
                                 for cid in evidence_mod.CONTROL_IDS}}
        events = self._chained([{"event": "evidence.assessed", **assessed},
                                {"event": "proof.captured", "kind": "screenshot"}])
        with self.assertRaises(evidence_mod.EvidenceInputError):
            evidence_mod.build_summary(events, result)


class TestQuarantineWrapper(unittest.TestCase):
    """quarantine 整包隔离复用 scripts/evidence_quarantine.py 既有面（工单明文）。"""

    def test_wrapper_ledgers_and_moves(self):
        mod = _load_quarantine_module()
        with tempfile.TemporaryDirectory() as td:
            runs_root = pathlib.Path(td) / "runs"
            pkg = runs_root / "run-q"
            pkg.mkdir(parents=True)
            (pkg / "sensitive.bin").write_bytes(b"\x00\x01")
            ledger = pathlib.Path(td) / "ledger.jsonl"
            quarantine_root = pathlib.Path(td) / "quarantine"
            entry = evidence_mod.quarantine_run_evidence(
                pkg, reason="d02_sensitive_hit",
                runs_root=runs_root, quarantine_root=quarantine_root,
                ledger_path=ledger)
            self.assertFalse(pkg.exists(), "源包已移出主证据根")
            self.assertTrue(any(quarantine_root.rglob("run-q")))
            self.assertEqual(entry["run_id"], "run-q")
            self.assertEqual(entry["reason"], "d02_sensitive_hit")
            ledger_entry = json.loads(ledger.read_text(encoding="utf-8").splitlines()[-1])
            self.assertEqual(ledger_entry["run_id"], "run-q")
            self.assertTrue(ledger_entry["files"])


if __name__ == "__main__":
    unittest.main()
