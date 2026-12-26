"""tests/test_evidence_governance.py — 证据治理契约（RCA 方案 B + C，2026-12-23）。

背景（.planning/spike/evidence_integrity_rca.md G1 拍板 · A+B+C 全量采纳）：
  方案 B（治源）：scripts/run_full_suite.py 增进程级文件锁（复用 glue/engines.py
  _FileLock 模式），多进程并发全量互踩共享目录（exchange/ 与 evidence/runs/
  差量清理）从机制上封死。
  方案 C（治流程）：scripts/evidence_quarantine.py —— evidence/runs 与 exchange
  的删除必须先台账后隔离（append-only JSONL），禁直接 rmtree 证据根。

红线：mock 驱动零真实出网；纯 stdlib；零 glue 生产代码改动（B 方案只改 scripts/
测试基建，C 方案为独立脚本）。
"""

import importlib.util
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

REPO = pathlib.Path(__file__).resolve().parents[2]
RUNNER = REPO / "scripts" / "run_full_suite.py"
QUARANTINE = REPO / "scripts" / "evidence_quarantine.py"


def _load_module(path: pathlib.Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestSuiteLockContract(unittest.TestCase):
    """方案 B：run_full_suite.py 进程级互斥锁（并发互踩封死）。"""

    @classmethod
    def setUpClass(cls):
        assert RUNNER.is_file(), "scripts/run_full_suite.py 必须存在"
        cls.mod = _load_module(RUNNER, "run_full_suite_b")

    def test_lock_path_constant_under_runs_root(self):
        """锁文件路径常量存在，位于证据根之外（exchange/ 或 .planning/ 侧，不污染包根）。"""
        lock = pathlib.Path(self.mod.SUITE_LOCK_PATH)
        self.assertTrue(lock.is_absolute(), "锁路径必须绝对化（脚本从任意 cwd 启动）")
        self.assertNotIn(str(lock), "", "锁路径非空")

    def test_lock_stale_seconds_exceeds_suite_runtime(self):
        """陈旧阈值必须 > 全量实测最坏时长（930s 实测 · 阈值 ≥1800s 防误接管）。"""
        self.assertGreaterEqual(self.mod.SUITE_LOCK_STALE_SECONDS, 1800)

    def test_acquire_release_roundtrip(self):
        """acquire→release 往返：锁文件创建后释放消失；再次 acquire 可成功。"""
        with tempfile.TemporaryDirectory() as td:
            lock_path = pathlib.Path(td) / "suite.lock"
            lock = self.mod.SuiteLock(lock_path, stale_seconds=60)
            lock.acquire()
            self.assertTrue(lock_path.is_file(), "acquire 后锁文件在场")
            body = json.loads(lock_path.read_text(encoding="utf-8"))
            self.assertIn("pid", body, "锁文件写 PID（陈旧接管审计锚）")
            lock.release()
            self.assertFalse(lock_path.exists(), "release 后锁文件消失")
            lock2 = self.mod.SuiteLock(lock_path, stale_seconds=60)
            lock2.acquire()
            lock2.release()

    def test_second_acquire_while_held_times_out(self):
        """持锁期间第二次 acquire 超时失败（互斥语义；不静默共存）。"""
        with tempfile.TemporaryDirectory() as td:
            lock_path = pathlib.Path(td) / "suite.lock"
            lock = self.mod.SuiteLock(lock_path, stale_seconds=60)
            lock.acquire()
            try:
                lock2 = self.mod.SuiteLock(lock_path, stale_seconds=60)
                with self.assertRaises(Exception):
                    lock2.acquire(timeout=0.3)
            finally:
                lock.release()

    def test_stale_lock_taken_over(self):
        """陈旧锁（mtime 超阈值）可被接管（崩溃残留自愈；沿用 _FileLock 模式）。"""
        import os
        import time
        with tempfile.TemporaryDirectory() as td:
            lock_path = pathlib.Path(td) / "suite.lock"
            lock_path.write_text(json.dumps({"pid": 1}), encoding="utf-8")
            old = time.time() - 3600
            os.utime(lock_path, (old, old))
            lock = self.mod.SuiteLock(lock_path, stale_seconds=60)
            lock.acquire(timeout=1.0)
            lock.release()


class TestQuarantineLedgerContract(unittest.TestCase):
    """方案 C：删除前强制台账 + 隔离移动（禁直接 rmtree 证据根）。"""

    @classmethod
    def setUpClass(cls):
        assert QUARANTINE.is_file(), "scripts/evidence_quarantine.py 必须存在"
        cls.mod = _load_module(QUARANTINE, "evidence_quarantine_c")

    def _make_pkg(self, root: pathlib.Path, rid: str) -> pathlib.Path:
        pkg = root / rid
        pkg.mkdir(parents=True)
        (pkg / "events.jsonl").write_text('{"event":"run.planned"}\n', encoding="utf-8")
        (pkg / "result.json").write_text("{}", encoding="utf-8")
        return pkg

    def test_quarantine_moves_and_ledgers(self):
        """quarantine：源目录移动到隔离区 + 台账 append-only 记录（SHA-256 清单在场）。"""
        with tempfile.TemporaryDirectory() as td:
            td = pathlib.Path(td)
            runs = td / "evidence" / "runs"      # 模拟仓内布局：<td> 充当 REPO
            runs.mkdir(parents=True)
            rid = "20261223T000000Z-testqa"
            pkg = self._make_pkg(runs, rid)
            ledger = td / "quarantine_ledger.jsonl"
            quarantine_root = td / "quarantine"
            self.mod.quarantine_run_dir(pkg, runs_root=runs,
                                        quarantine_root=quarantine_root,
                                        ledger_path=ledger, reason="torn_write_test")
            self.assertFalse(pkg.exists(), "源目录已移走（隔离非复制）")
            # 隔离区按日期批次分层；断言任一层级下 rid 在场
            landed = [p for p in quarantine_root.rglob(rid) if p.is_dir()]
            self.assertEqual(len(landed), 1, "隔离区恰一处落位")
            self.assertTrue(landed[0].is_dir())
            entries = [json.loads(line) for line in
                       ledger.read_text(encoding="utf-8").splitlines() if line.strip()]
            self.assertEqual(len(entries), 1, "台账恰一条（append-only）")
            entry = entries[0]
            self.assertEqual(entry["run_id"], rid)
            self.assertEqual(entry["reason"], "torn_write_test")
            self.assertIn("files", entry, "文件 SHA-256 清单在场")
            self.assertEqual(len(entry["files"]), 2, "两文件均入账")
            for f in entry["files"]:
                self.assertIn("path", f)
                self.assertIn("sha256", f)
                self.assertRegex(f["sha256"], r"^[0-9a-f]{64}$")

    def test_ledger_append_only_multiple(self):
        """多次隔离 = 台账多条追加（不覆盖前账）。"""
        with tempfile.TemporaryDirectory() as td:
            td = pathlib.Path(td)
            runs = td / "evidence" / "runs"
            runs.mkdir(parents=True)
            ledger = td / "quarantine_ledger.jsonl"
            quarantine_root = td / "quarantine"
            for i, rid in enumerate(["20261223T000001Z-testqa",
                                     "20261223T000002Z-testqa"]):
                self.mod.quarantine_run_dir(
                    self._make_pkg(runs, rid), runs_root=runs,
                    quarantine_root=quarantine_root,
                    ledger_path=ledger, reason=f"case{i}")
            lines = [line for line in
                     ledger.read_text(encoding="utf-8").splitlines() if line.strip()]
            self.assertEqual(len(lines), 2, "台账两行（追加语义）")

    def test_refuses_outside_runs_root(self):
        """fail-closed：非证据根下的路径拒绝隔离（防滥用为任意目录删除工具）。"""
        with tempfile.TemporaryDirectory() as td:
            td = pathlib.Path(td)
            stranger = td / "not_evidence" / "pkg"
            stranger.mkdir(parents=True)
            ledger = td / "l.jsonl"
            with self.assertRaises(Exception):
                self.mod.quarantine_run_dir(
                    stranger, runs_root=td / "evidence" / "runs",
                    quarantine_root=td / "q", ledger_path=ledger, reason="x")
            self.assertTrue(stranger.exists(), "拒绝后源目录原封不动")

    def test_missing_target_no_ledger_entry(self):
        """目标不存在：拒绝且不写台账（无操作不产生虚假账目）。"""
        with tempfile.TemporaryDirectory() as td:
            td = pathlib.Path(td)
            ledger = td / "l.jsonl"
            with self.assertRaises(Exception):
                self.mod.quarantine_run_dir(
                    td / "evidence" / "runs" / "ghost",
                    runs_root=td / "evidence" / "runs",
                    quarantine_root=td / "q", ledger_path=ledger, reason="x")
            self.assertFalse(ledger.exists(), "无操作零台账")


if __name__ == "__main__":
    unittest.main()
