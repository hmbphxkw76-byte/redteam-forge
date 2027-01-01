"""tests/governance/test_session_preflight.py — P0-1 全会话预检 + 主树 claim 契约。

验收锚（v2 提示词 §⑥-2）：
  四态机械判定（porcelain 洁/claim 在位/活锁/全过）+ claim 生命周期
  （--claim 留存/--release PID 校验）+ 死 claim 回收事件 + worktree 免 claim 放行。
纯 stdlib + git 子进程；临时仓隔离，零真实仓库副作用。
"""

import importlib.util
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time
import unittest

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

REPO = pathlib.Path(__file__).resolve().parents[2]
SCRIPT = REPO / "scripts" / "session_preflight.py"


def _load_module(path: pathlib.Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _reaped_dead_pid() -> int:
    proc = subprocess.Popen([sys.executable, "-c", "pass"])
    proc.wait()
    return proc.pid


class TestSessionPreflightContract(unittest.TestCase):
    """P0-1：全会话开工预检 + 主树 claim（并发互踩封死 · 接入面）。"""

    @classmethod
    def setUpClass(cls):
        assert SCRIPT.is_file(), "scripts/session_preflight.py 必须存在"
        cls.mod = _load_module(SCRIPT, "session_preflight_mod")

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = pathlib.Path(self.tmp.name) / "repo"
        self.repo.mkdir()
        self._git("init", "-q")
        self._git("config", "user.email", "t@t.local")
        self._git("config", "user.name", "t")
        (self.repo / "seed.txt").write_text("seed\n", encoding="utf-8")
        (self.repo / ".gitignore").write_text("exchange/\n", encoding="utf-8")
        self._git("add", ".")
        self._git("commit", "-q", "-m", "seed")
        (self.repo / "exchange").mkdir()

    def _git(self, *args, cwd=None):
        out = subprocess.run(["git", *args], cwd=str(cwd or self.repo),
                             capture_output=True, text=True,
                             encoding="utf-8", errors="replace")
        self.assertEqual(out.returncode, 0,
                         f"git {' '.join(args)} 失败: {out.stderr}")
        return out.stdout

    def _run(self, *argv):
        rc = self.mod.main(list(argv) + ["--repo", str(self.repo)])
        return rc

    def _last_json(self):
        # main() 直印单行 JSON；重定向 stdout 捕获并解析（始终注入 --repo 隔离）
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = self.mod.main(list(self._argv) + ["--repo", str(self.repo)])
        return rc, json.loads(buf.getvalue().strip().splitlines()[-1])

    def test_clean_repo_passes(self):
        """态 1：porcelain 洁 + 无 claim + 无活锁 → rc=0。"""
        self._argv = []
        rc, payload = self._last_json()
        self.assertEqual(rc, 0)
        self.assertTrue(payload["ok"], payload)
        self.assertFalse(payload["in_worktree"])

    def test_dirty_porcelain_fails_and_allow_dirty_overrides(self):
        """态 2：porcelain 非洁 → rc=1 reason=porcelain_dirty；--allow-dirty 显式豁免。"""
        (self.repo / "stray.txt").write_text("x\n", encoding="utf-8")
        self._argv = []
        rc, payload = self._last_json()
        self.assertEqual(rc, 1)
        self.assertTrue(any(r["reason"] == "porcelain_dirty"
                            for r in payload["reasons"]))
        self._argv = ["--allow-dirty"]
        rc, payload = self._last_json()
        self.assertEqual(rc, 0, payload)

    def test_live_claim_blocks(self):
        """态 3：主树 claim 被存活进程持有 → rc=1 + worktree 提示。"""
        claim = self.repo / "exchange" / ".main_tree.lock"
        claim.write_text(json.dumps({"pid": os.getpid(), "ts": time.time()}),
                         encoding="utf-8")
        self._argv = []
        rc, payload = self._last_json()
        self.assertEqual(rc, 1)
        self.assertTrue(any(r["reason"] == "main_tree_claim_held_live"
                            for r in payload["reasons"]))

    def test_live_suite_lock_blocks(self):
        """态 4：exchange/.full_suite.lock 持有者存活 → rc=1 reason=full_suite_running。"""
        lock = self.repo / "exchange" / ".full_suite.lock"
        lock.write_text(json.dumps({"pid": os.getpid(), "ts": time.time()}),
                        encoding="utf-8")
        self._argv = []
        rc, payload = self._last_json()
        self.assertEqual(rc, 1)
        self.assertTrue(any(r["reason"] == "full_suite_running"
                            for r in payload["reasons"]))

    def test_claim_lifecycle_persists_and_release_pid_checked(self):
        """--claim 留存锁文件（非 release-unlink）；二次 --claim 被拒；
        --release 校验持有人 PID；他人 claim 拒释放。"""
        self._argv = ["--claim"]
        rc, payload = self._last_json()
        self.assertEqual(rc, 0, payload)
        claim = self.repo / "exchange" / ".main_tree.lock"
        self.assertTrue(claim.is_file(), "claim 必须留存磁盘")
        body = json.loads(claim.read_text(encoding="utf-8"))
        self.assertEqual(body["pid"], os.getpid())

        self._argv = ["--claim"]
        rc, _ = self._last_json()
        self.assertEqual(rc, 1, "第二个 --claim 必须被存活 claim 拒绝")

        # 他人（死 PID）持有 → release 拒绝且文件保留
        dead = _reaped_dead_pid()
        claim.write_text(json.dumps({"pid": dead, "ts": time.time()}),
                         encoding="utf-8")
        self._argv = ["--release"]
        rc, payload = self._last_json()
        self.assertEqual(rc, 1)
        self.assertEqual(payload["reasons"][0]["reason"], "claim_not_owned_by_self")
        self.assertTrue(claim.is_file(), "拒释放后 claim 原封不动")

        # 死 claim 经陈旧路径重新接管后，本人释放成功
        old = time.time() - 3600
        os.utime(claim, (old, old))
        self._argv = ["--claim"]
        rc, payload = self._last_json()
        self.assertEqual(rc, 0, payload)
        self._argv = ["--release"]
        rc, payload = self._last_json()
        self.assertEqual(rc, 0, payload)
        self.assertFalse(claim.exists(), "释放后 claim 消失")

    def test_dead_claim_reclaimed_with_event(self):
        """死 claim → --claim 自动接管 + lock_reclaim_dead_pid 事件（SuiteLock 单源）。"""
        claim = self.repo / "exchange" / ".main_tree.lock"
        claim.write_text(json.dumps({"pid": _reaped_dead_pid(), "ts": 0}),
                         encoding="utf-8")
        old = time.time() - 3600
        os.utime(claim, (old, old))
        self._argv = ["--claim"]
        rc, payload = self._last_json()
        self.assertEqual(rc, 0, payload)
        events = self.repo / "exchange" / ".main_tree.lock.events.jsonl"
        self.assertTrue(events.is_file(), "接管事件台账在场")
        self.assertIn("lock_reclaim_dead_pid", events.read_text(encoding="utf-8"))

    def test_worktree_session_exempt_from_claim(self):
        """worktree 内会话免主树 claim（天然隔离）；主仓 claim 存活不阻塞 worktree。"""
        self._git("config", "extensions.worktreeConfig", "true")
        self._git("worktree", "add", "-q", "wt1", "HEAD")
        wt = self.repo / "wt1"
        claim = self.repo / "exchange" / ".main_tree.lock"
        claim.write_text(json.dumps({"pid": os.getpid(), "ts": time.time()}),
                         encoding="utf-8")
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = self.mod.main(["--repo", str(wt)])
        payload = json.loads(buf.getvalue().strip().splitlines()[-1])
        self.assertEqual(rc, 0, payload)
        self.assertTrue(payload["in_worktree"], payload)


if __name__ == "__main__":
    unittest.main()
