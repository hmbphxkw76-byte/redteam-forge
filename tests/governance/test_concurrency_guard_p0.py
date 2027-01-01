"""tests/governance/test_concurrency_guard_p0.py — P0 并发守卫三件套契约（2027-01-01）。

P0-2 锁活性校验 → tests/evidence/test_evidence_governance.py（SuiteLock 原契约处）；
本文件覆盖：
  P0-3b exchange 撕裂孤儿判定 + 启动对账 fail-closed 拒跑（glue/run.py）；
  P0-3a 异常路径 abandoned 终态兜底（RunSession.run except 分支）；
  P0-3b evidence_quarantine.py --exchange-orphans（台账 + 隔离 + dry-run + 非法形态跳过）。
纯 stdlib + 临时目录隔离；零真实证据根副作用。
"""

import importlib.util
import json
import pathlib
import shutil
import sys
import tempfile
import unittest
from types import SimpleNamespace

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from glue import run as run_mod  # noqa: E402

QUARANTINE = _ROOT / "scripts" / "evidence_quarantine.py"


def _load_module(path: pathlib.Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class _TempRoots(unittest.TestCase):
    """EXCHANGE_ROOT/RUNS_ROOT 指向临时目录（模块常量注入 + 自动还原）。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        td = pathlib.Path(self.tmp.name)
        self.exchange = td / "exchange"
        self.runs = td / "evidence" / "runs"
        self.exchange.mkdir(parents=True)
        self.runs.mkdir(parents=True)
        orig = (run_mod.EXCHANGE_ROOT, run_mod.RUNS_ROOT)
        run_mod.EXCHANGE_ROOT = self.exchange
        run_mod.RUNS_ROOT = self.runs
        self.addCleanup(setattr, run_mod, "EXCHANGE_ROOT", orig[0])
        self.addCleanup(setattr, run_mod, "RUNS_ROOT", orig[1])

    def _make_paired(self, rid: str):
        (self.runs / rid).mkdir()
        (self.exchange / rid).mkdir()

    def _make_orphan(self, rid: str):
        (self.exchange / rid).mkdir()


class TestExchangeOrphanDetection(_TempRoots):
    """P0-3b：撕裂孤儿判定（目录名 = run_id 口径）。"""

    def test_paired_not_orphan_and_orphan_detected(self):
        self._make_paired("20270101T010101Z-aaaa01")
        self._make_orphan("20270101T020202Z-bbbb02")
        orphans = run_mod._exchange_orphans()
        self.assertEqual([p.name for p in orphans],
                         ["20270101T020202Z-bbbb02"], "仅撕裂孤儿在册")

    def test_files_and_non_run_id_dirs_exempt(self):
        (self.exchange / ".full_suite.lock").write_text("{}", encoding="utf-8")
        (self.exchange / "not-a-run-id").mkdir()
        self.assertEqual(run_mod._exchange_orphans(), [], "文件与非 run-id 目录零误报")

    def test_missing_exchange_root(self):
        shutil.rmtree(self.exchange)
        self.assertEqual(run_mod._exchange_orphans(), [])


class TestStartupReconcileAutoQuarantine(_TempRoots):
    """P0-3b：启动对账自动隔离——孤儿在场时 bootstrap 自动台账+隔离后放行
    （用户拍板口径：不再等人工必清；隔离失败才 fail-closed 拒跑）。"""

    def test_bootstrap_auto_quarantines_orphans(self):
        rid = "20270101T090909Z-iiii09"
        self._make_orphan(rid)
        (self.exchange / rid / "raw-output.jsonl").write_text("torn\n",
                                                              encoding="utf-8")
        session = run_mod.RunSession(SimpleNamespace())
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()):   # 吞 bootstrap 的隔离回执行
            try:
                session._stage_bootstrap()
            except Exception as exc:  # noqa: BLE001 —— 仅断言隔离门与孤儿门语义
                self.assertNotIn("exchange_orphan_quarantine_failed", str(exc))
                self.assertNotIn("exchange_orphans_present", str(exc))
        self.assertFalse((self.exchange / rid).exists(), "孤儿已自动隔离")
        ledger = self.exchange / ".quarantine_ledger.jsonl"
        self.assertTrue(ledger.is_file(), "运行时台账（gitignored）在场")
        entry = json.loads(ledger.read_text(encoding="utf-8").splitlines()[0])
        self.assertEqual(entry["exchange_dir"], rid)
        self.assertEqual(entry["reason"], "torn_run_startup_reconcile")
        self.assertEqual(len(entry["files"]), 1)
        self.assertRegex(entry["files"][0]["sha256"], r"^[0-9a-f]{64}$")
        qroot = pathlib.Path(self.tmp.name) / "evidence" / "quarantine"
        landed = [p for p in qroot.rglob(rid) if p.is_dir()]
        self.assertEqual(len(landed), 1, "隔离区（派生根）恰一处落位")
        self.assertFalse(run_mod._exchange_orphans(), "对账后零孤儿")

    def test_bootstrap_passes_when_paired(self):
        self._make_paired("20270101T010101Z-aaaa01")
        session = run_mod.RunSession(SimpleNamespace())
        # 配对态零孤儿 → 零隔离动作，bootstrap 照常推进（后续参数校验异常不在本测范围）
        try:
            session._stage_bootstrap()
        except Exception as exc:  # noqa: BLE001
            self.assertNotIn("exchange_orphan", str(exc), "配对态不得触发隔离门")

    def test_quarantine_failure_fail_closed(self):
        """隔离器不可用（假 python 解释器路径不可行→rc≠0）→ RunError 拒跑。"""
        rid = "20270101T091919Z-jjjj19"
        self._make_orphan(rid)
        orig = run_mod.sys.executable
        run_mod.sys = SimpleNamespace(executable=str(self.exchange / "no-such-python"))
        try:
            with self.assertRaises(run_mod.RunError) as ctx:
                run_mod._quarantine_exchange_orphans_or_die()
            self.assertIn("exchange_orphan_quarantine_failed", str(ctx.exception))
        finally:
            import sys as _sys
            run_mod.sys = _sys
        self.assertTrue((self.exchange / rid).exists(),
                        "隔离失败 → 源目录原封不动（fail-closed 零半删）")


class TestAbandonOnCrash(_TempRoots):
    """P0-3a：异常路径 abandoned 终态兜底（不删目录；幂等；禁掩盖原始故障）。"""

    def _make_unfinished_run(self, rid: str):
        run_dir = self.runs / rid
        (run_dir / "evidence").mkdir(parents=True)
        (self.exchange / rid / "skill").mkdir(parents=True)
        (run_dir / "manifest.json").write_text(
            json.dumps({"run_id": rid, "status": "running", "stages": {}}),
            encoding="utf-8")
        return run_dir

    def test_crash_writes_abandoned_final_state(self):
        rid = "20270101T040404Z-dddd04"
        run_dir = self._make_unfinished_run(rid)
        session = run_mod.RunSession(SimpleNamespace(), run_id=rid)
        session.run_dir = run_dir

        def _boom(_session):
            raise RuntimeError("boom")

        session.STAGE_SEQUENCE = [(name, _boom)
                                  for name in run_mod.RunSession.GOLDEN_STAGE_ORDER]
        with self.assertRaises(RuntimeError):
            session.run()
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["status"], "finalized")
        self.assertEqual(manifest["stages"]["abandon"], "crash_guard")
        self.assertTrue(manifest.get("abandoned"))
        result = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["status"], "abandoned")
        self.assertEqual(result.get("reason"), "abandoned_on_crash")
        self.assertTrue((self.exchange / rid).exists(), "异常路径不删 exchange 目录")

    def test_finalized_run_not_touched(self):
        rid = "20270101T050505Z-eeee05"
        run_dir = self._make_unfinished_run(rid)
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        manifest["status"] = "finalized"
        (run_dir / "manifest.json").write_text(json.dumps(manifest),
                                               encoding="utf-8")
        session = run_mod.RunSession(SimpleNamespace(), run_id=rid)
        session.run_dir = run_dir
        session._mark_abandoned_on_crash()
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        self.assertNotIn("abandoned", manifest, "已终态 run 幂等零触碰")


class TestQuarantineExchangeOrphans(unittest.TestCase):
    """P0-3b：exchange 孤儿整批隔离（与 run 包同一 append-only 台账口径）。"""

    @classmethod
    def setUpClass(cls):
        assert QUARANTINE.is_file(), "scripts/evidence_quarantine.py 必须存在"
        cls.mod = _load_module(QUARANTINE, "evidence_quarantine_p0")

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        td = pathlib.Path(self.tmp.name)
        self.exchange = td / "exchange"
        self.runs = td / "evidence" / "runs"
        self.exchange.mkdir(parents=True)
        self.runs.mkdir(parents=True)

    def test_find_reports_skip_and_other(self):
        (self.exchange / "20270101T060606Z-ffff06").mkdir()   # 孤儿
        (self.runs / "20270101T010101Z-aaaa01").mkdir()
        (self.exchange / "20270101T010101Z-aaaa01").mkdir()   # 配对
        (self.exchange / "manual-dir").mkdir()                # 非 run-id 形态
        (self.exchange / ".full_suite.lock").write_text("{}", encoding="utf-8")
        scan = self.mod.find_exchange_orphans(exchange_root=self.exchange,
                                              runs_root=self.runs)
        self.assertEqual([p.name for p in scan["orphans"]],
                         ["20270101T060606Z-ffff06"])
        self.assertEqual(scan["skipped"],
                         [{"name": "manual-dir", "why": "not_run_id_shaped"}])
        self.assertEqual(scan["other_entries"], 1)

    def test_quarantine_orphans_end_to_end_ledger(self):
        rid = "20270101T070707Z-gggg07"
        orphan = self.exchange / rid
        orphan.mkdir()
        (orphan / "payload.rendered.txt").write_text("torn\n", encoding="utf-8")
        ledger = pathlib.Path(self.tmp.name) / "ledger.jsonl"
        qroot = pathlib.Path(self.tmp.name) / "quarantine"
        result = self.mod.quarantine_exchange_orphans(
            reason="p0_torn_run", exchange_root=self.exchange,
            runs_root=self.runs, quarantine_root=qroot, ledger_path=ledger)
        self.assertEqual(len(result["entries"]), 1)
        entry = result["entries"][0]
        self.assertEqual(entry["exchange_dir"], rid)
        self.assertEqual(len(entry["files"]), 1)
        self.assertRegex(entry["files"][0]["sha256"], r"^[0-9a-f]{64}$")
        self.assertFalse(orphan.exists(), "孤儿已移入隔离区")
        landed = [p for p in qroot.rglob(rid) if p.is_dir()]
        self.assertEqual(len(landed), 1, "隔离区恰一处落位")
        lines = [json.loads(line) for line in
                 ledger.read_text(encoding="utf-8").splitlines() if line.strip()]
        self.assertEqual(len(lines), 1, "台账恰一条")
        self.assertEqual(lines[0]["exchange_dir"], rid)
        self.assertEqual(lines[0]["reason"], "p0_torn_run")

    def test_dry_run_zero_side_effects(self):
        rid = "20270101T080808Z-hhhh08"
        (self.exchange / rid).mkdir()
        ledger = pathlib.Path(self.tmp.name) / "ledger.jsonl"
        qroot = pathlib.Path(self.tmp.name) / "quarantine"
        result = self.mod.quarantine_exchange_orphans(
            reason="p0_torn_run", exchange_root=self.exchange,
            runs_root=self.runs, quarantine_root=qroot, ledger_path=ledger,
            dry_run=True)
        self.assertEqual(result["entries"], [], "dry-run 零移动")
        self.assertFalse(ledger.exists(), "dry-run 零台账")
        self.assertTrue((self.exchange / rid).exists(), "dry-run 源目录原封不动")


if __name__ == "__main__":
    unittest.main()
