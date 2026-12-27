# -*- coding: utf-8 -*-
"""night-relay-ops skill 载体测试（机械面）。

覆盖：
1. preflight 六项 check_ 函数存在且可调用（结构契约）
2. 锁原子性实测在隔离环境下 PASS/FAIL 两路（EEXIST 互斥语义）
3. 账本完整性：正常 JSONL / 损坏行 / decision_id 回退 三路判定
4. gitignore 隔离：真实仓 .workbuddy/ 覆盖（守卫摘除由 CI 保证；本测试只读仓面）
5. validate_skill.py 结构校验对真实 skill 落盘 PASS（零 mcp 顶层 import）

宿主解释器可跑（零第三方依赖）；CI discover -s tests 自动拾取。
"""
from __future__ import annotations

import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import pathlib
import unittest
_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SKILL = os.path.join(REPO, ".planning", "skills", "night-relay-ops")
PREFLIGHT = os.path.join(SKILL, "scripts", "preflight_check.py")
VALIDATE = os.path.join(SKILL, "scripts", "validate_skill.py")


def _load(name: str, path: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _host_python() -> str:
    return sys.executable or "python"


class TestPreflightStructure(unittest.TestCase):
    """六项函数在位 + fail-closed 兜底声明。"""

    def test_six_check_functions_present(self):
        with io.open(PREFLIGHT, "r", encoding="utf-8") as f:
            src = f.read()
        for fn in ["check_lock_atomicity", "check_gitignore_isolation",
                   "check_ledger_integrity", "check_closeout_path",
                   "check_fallback_chain", "check_schedule_anchor"]:
            self.assertIn(f"def {fn}", src)
        self.assertIn("fail-closed", src)

    def test_preflight_script_smoke_on_real_repo(self):
        """真仓冒烟：B/E 项必 PASS（gitignore 面 + 手册恒量在位）。"""
        out = subprocess.run(
            [_host_python(), PREFLIGHT, "--repo", REPO],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=120,
        )
        self.assertIn("B PASS", out.stdout, out.stdout + out.stderr)
        self.assertIn("E PASS", out.stdout, out.stdout + out.stderr)
        # 实验产物零残留
        self.assertFalse(os.path.exists(
            os.path.join(REPO, ".workbuddy", "preflight-lock-atomicity-test")))


class TestLockAtomicity(unittest.TestCase):
    """A 项语义：隔离环境两路实测。"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="nro-lock-")
        self.wb = os.path.join(self.tmp, ".workbuddy")
        os.makedirs(self.wb)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_first_create_then_second_blocked(self):
        mod = _load("pf_a", PREFLIGHT)
        ok, msg = mod.check_lock_atomicity(self.tmp)
        self.assertTrue(ok, msg)
        self.assertFalse(os.path.exists(os.path.join(self.wb, "preflight-lock-atomicity-test")),
                         "实验锁用后必须即删")

    def test_preexisting_lock_is_not_treated_as_mutex_failure(self):
        # 预置同路径残留文件应被清理后重测（幂等自检）
        stale = os.path.join(self.wb, "preflight-lock-atomicity-test")
        with io.open(stale, "w") as f:
            f.write("stale")
        mod = _load("pf_b", PREFLIGHT)
        ok, msg = mod.check_lock_atomicity(self.tmp)
        self.assertTrue(ok, msg)


class TestLedgerIntegrity(unittest.TestCase):
    """C 项三路：正常 / 损坏行 / decision_id 回退。"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="nro-ledger-")
        os.makedirs(os.path.join(self.tmp, ".planning"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _write(self, lines):
        p = os.path.join(self.tmp, ".planning", "execution_log.jsonl")
        with io.open(p, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")

    def test_valid_ledger_passes(self):
        self._write([
            json.dumps({"ts": "2026-12-25T10:00:00+08:00", "event": "decision",
                        "decision_id": 158}),
            json.dumps({"ts": "2026-12-25T10:40:00+08:00", "event": "decision",
                        "decision_id": 159}),
            # 同 id 多事件重引（决策 138 先例）必须 PASS
            json.dumps({"ts": "2026-12-25T11:00:00+08:00", "event": "workorder_start",
                        "decision_id": 159}),
        ])
        mod = _load("pf_c", PREFLIGHT)
        ok, msg = mod.check_ledger_integrity(self.tmp)
        self.assertTrue(ok, msg)

    def test_corrupt_line_fails(self):
        self._write([
            json.dumps({"ts": "2026-12-25T10:00:00+08:00", "event": "decision",
                        "decision_id": 1}),
            "{not-valid-json",
        ])
        mod = _load("pf_d", PREFLIGHT)
        ok, msg = mod.check_ledger_integrity(self.tmp)
        self.assertFalse(ok)
        self.assertIn("FAIL", msg)

    def test_decision_id_regression_fails(self):
        self._write([
            json.dumps({"ts": "2026-12-25T10:40:00+08:00", "event": "decision",
                        "decision_id": 159}),
            json.dumps({"ts": "2026-12-25T11:00:00+08:00", "event": "decision",
                        "decision_id": 157}),
        ])
        mod = _load("pf_e", PREFLIGHT)
        ok, msg = mod.check_ledger_integrity(self.tmp)
        self.assertFalse(ok)
        self.assertIn("回退", msg)

    def test_ts_wallclock_disorder_is_advisory_not_blocking(self):
        """历史更正导致的墙钟乱序 + 混合时区 → C 项仍 PASS（ADVISORY 提示）。"""
        self._write([
            json.dumps({"ts": "2026-12-25T10:40:00+08:00", "event": "decision",
                        "decision_id": 158}),
            json.dumps({"ts": "2026-12-25T04:55:22", "event": "workorder_start"}),  # 无时区乱序
            json.dumps({"ts": "2026-12-25T05:12:30+0800", "event": "decision",
                        "decision_id": 159}),  # 混合格式
        ])
        mod = _load("pf_h", PREFLIGHT)
        ok, msg = mod.check_ledger_integrity(self.tmp)
        self.assertTrue(ok, msg)
        self.assertIn("ADVISORY", msg)


class TestGitignoreIsolationRealRepo(unittest.TestCase):
    """B 项真仓校验：.workbuddy/ 代表路径集全命中。"""

    def test_runtime_dir_ignored(self):
        mod = _load("pf_f", PREFLIGHT)
        ok, msg = mod.check_gitignore_isolation(REPO)
        self.assertTrue(ok, msg)


class TestValidateSkillRealLayout(unittest.TestCase):
    """结构自校验对真实落盘 PASS。"""

    def test_validate_exits_zero(self):
        out = subprocess.run(
            [_host_python(), VALIDATE],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=60,
        )
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("validate OK", out.stdout)


class TestRealLedgerSanity(unittest.TestCase):
    """真仓账本回归：当前 main 账本必须过 C 项（防口径过严误拦真账本）。"""

    def test_real_ledger_passes(self):
        mod = _load("pf_g", PREFLIGHT)
        ok, msg = mod.check_ledger_integrity(REPO)
        self.assertTrue(ok, msg)


class TestPrefireCompleteness(unittest.TestCase):
    """G 项：预确认完备性三路（兑现 / 未兑现含 pending / 无标注向后兼容）。"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="nro-prefire-")
        self.qdir = os.path.join(self.tmp, ".planning", "stages", "night-relay")
        os.makedirs(self.qdir)
        self.q = os.path.join(self.qdir, "2026-12-26_queue.md")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _write(self, content):
        with io.open(self.q, "w", encoding="utf-8") as f:
            f.write(content)

    def test_all_confirmed_passes(self):
        self._write("| M1 | xx（确认点: SSOT 升版 · 预确认: 用户 12-25 拍板推荐选项A） | pending |\n")
        mod = _load("pf_h1", PREFLIGHT)
        ok, msg = mod.check_prefire_completeness(self.tmp)
        self.assertTrue(ok, msg)
        self.assertIn("G PASS", msg)
        self.assertNotIn("有保留", msg)

    def test_leftover_tag_passes(self):
        self._write("| M2 | xx（确认点: 对外发布 · 留晨间） | pending |\n")
        mod = _load("pf_h2", PREFLIGHT)
        ok, msg = mod.check_prefire_completeness(self.tmp)
        self.assertTrue(ok, msg)

    def test_unfulfilled_with_pending_fails(self):
        self._write("| M1 | xx（确认点: SSOT 升版） | pending |\n")
        mod = _load("pf_h3", PREFLIGHT)
        ok, msg = mod.check_prefire_completeness(self.tmp)
        self.assertFalse(ok)
        self.assertIn("G FAIL", msg)

    def test_no_annotation_backcompat(self):
        self._write("# queue v2.3-era, no annotations\n| M1 | xx | pending |\n")
        mod = _load("pf_h4", PREFLIGHT)
        ok, msg = mod.check_prefire_completeness(self.tmp)
        self.assertTrue(ok, msg)
        self.assertIn("有保留", msg)

    def test_missing_queue_passes_reserved(self):
        mod = _load("pf_h5", PREFLIGHT)
        ok, msg = mod.check_prefire_completeness(self.tmp)  # 空目录 → 缺队列
        self.assertTrue(ok, msg)


class TestLedgerCheckpointOldErrorMustFail(unittest.TestCase):
    """决策 179 · ops-improvement-loop P6「旧错必失败」L2 硬判据：
    增量校验点必须仍能拦截历史错误类型（损坏行 / id 回退 / 前缀被改写 / 截断）。"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="nro-checkpoint-")
        os.makedirs(os.path.join(self.tmp, ".planning"))
        self.ledger = os.path.join(self.tmp, ".planning", "execution_log.jsonl")
        self.mod = _load("pf_cp", PREFLIGHT)
        self._append([{"ts": "2026-12-25T10:00:00+08:00", "decision_id": 1}])
        ok, msg = self.mod.check_ledger_integrity(self.tmp)
        self.assertTrue(ok, msg)   # 建立好状态校验点
        self.assertTrue(os.path.isfile(os.path.join(self.tmp, ".workbuddy",
                                                   "ledger_checkpoint.json")))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _append(self, records, raw=None):
        with io.open(self.ledger, "a", encoding="utf-8", newline="") as f:
            f.write(raw if raw is not None else
                    "".join(json.dumps(r) + "\n" for r in records))

    def test_incremental_path_actually_used(self):
        self._append([{"ts": "2026-12-25T11:00:00+08:00", "decision_id": 2}])
        ok, msg = self.mod.check_ledger_integrity(self.tmp)
        self.assertTrue(ok, msg)
        self.assertIn("增量段", msg, "append-only 新增段必须走增量解析")

    def test_appended_corrupt_line_still_fails(self):
        self._append(None, raw="{not-json\n")
        ok, msg = self.mod.check_ledger_integrity(self.tmp)
        self.assertFalse(ok, "校验点不得掩盖新增损坏行")
        self.assertIn("FAIL", msg)

    def test_appended_id_regression_still_fails(self):
        self._append([{"ts": "2026-12-25T11:00:00+08:00", "decision_id": 0}])
        ok, msg = self.mod.check_ledger_integrity(self.tmp)
        self.assertFalse(ok)
        self.assertIn("回退", msg)

    def test_prefix_rewrite_falls_back_to_full_and_fails(self):
        with io.open(self.ledger, "w", encoding="utf-8", newline="") as f:
            f.write("{broken-prefix\n")
        ok, msg = self.mod.check_ledger_integrity(self.tmp)
        self.assertFalse(ok, "前缀哈希不匹配必须回退全量并拦截")
        self.assertIn("全量", msg)


if __name__ == "__main__":
    unittest.main()
