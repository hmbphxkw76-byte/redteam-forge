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
import time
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
SKILL_MD = os.path.join(SKILL, "SKILL.md")
DOCTOR = os.path.join(SKILL, "scripts", "doctor_check.py")
MANUAL = os.path.join(_ROOT, ".planning", "documents", "night-relay-ops.md")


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


class TestSkillMdContract(unittest.TestCase):
    """SKILL.md 结构契约（validate 内嵌断言的测试面镜像）。"""

    def test_structure_and_ssot_boundary(self):
        with io.open(SKILL_MD, "r", encoding="utf-8") as f:
            text = f.read()
        fm = text.startswith("---\n")
        self.assertTrue(fm, "frontmatter 缺失")
        for heading in ["何时用", "权威输入", "机制验收自测", "预确认清单操作流",
                        "故障模式决策表", "自动验证"]:
            self.assertIn(heading, text, f"缺少「{heading}」节")
        self.assertIn("night-relay-ops.md", text)  # 手册恒量唯一出处分工声明
        self.assertIn("preflight_check.py", text)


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


class TestNightSkillV15Contract(unittest.TestCase):
    """v1.5 对齐契约（ops-improvement-loop 闭环：夜验 ← 白班成熟度对齐 4 项子集）。

    P1 缺口：①缺「记录」节（版本演进留痕散在 description）②分层判据无指针
    ③决策表高频行无脚本化载体 ④夜间 L1 信号无量化口径（白班 day_metrics
    仅覆盖账本日班事件面）。本契约逐项固化；旧错必失败 fixture 见 doctor 类。
    """

    def test_skill_md_has_records_section(self):
        with io.open(SKILL_MD, "r", encoding="utf-8") as f:
            text = f.read()
        self.assertIn("## 记录", text, "缺「记录」节（缺口①）")
        self.assertIn('version: "1.8"', text, "frontmatter 版本须为 1.8（随 bump 同步演进）")
        fm = text.split("---")[1]
        self.assertIn("记录节", fm, "description 须声明记录节")

    def test_records_section_has_evolution_history(self):
        """记录节必须承载 v1.0–v1.6 演进（锚点 = git log 实测提交）。"""
        with io.open(SKILL_MD, "r", encoding="utf-8") as f:
            text = f.read()
        seg = text.split("## 记录", 1)[1]
        for marker in ["v1.0", "v1.1", "v1.2", "v1.3", "v1.4", "v1.5", "v1.6"]:
            self.assertIn(marker, seg, f"记录节缺 {marker} 演进行")
        for anchor in ["88fb9cd", "3c4f851", "110bd00", "5047a36", "4b61b98"]:
            self.assertIn(anchor, seg, f"记录节缺实测提交锚 {anchor}")

    def test_layered_priority_thin_pointer(self):
        """缺口②：分层判据薄指针（指 SSOT chapters/00 0.4 节，禁复制原文）。"""
        with io.open(SKILL_MD, "r", encoding="utf-8") as f:
            text = f.read()
        self.assertIn("chapters/00 0.4 节", text)
        self.assertIn("分层判据", text)
        self.assertNotIn("## 0.4", text, "禁复制 SSOT 原文（薄指针而非搬运）")

    def test_no_dangling_anchor_form_in_v15_additions(self):
        """lint_arch_refs 坑位防线（v1.5 新增段聚焦）：存量 §2.1/§2.2/§6.2
        可解析于 chapters/02/06 命名空间（CI 绿态在案，禁误伤）；新增段
        （记录节 + 分层判据行）禁 §N.N 形态，指针须用「0.4 节」形态。"""
        import re
        with io.open(SKILL_MD, "r", encoding="utf-8") as f:
            text = f.read()
        self.assertNotIn("§0.4", text, "v1.5 分层指针须用「0.4 节」形态")
        rec_seg = text.split("## 记录", 1)[1]
        hits = re.findall(r"§\s*\d+\.\d+", rec_seg)
        self.assertEqual(hits, [], f"记录节含 §N.N 悬空引用 {hits}")
        layer_line = next(ln for ln in text.splitlines()
                          if "分层判据" in ln and "chapters/00" in ln)
        self.assertEqual(re.findall(r"§\s*\d+\.\d+", layer_line), [])

    def test_validate_exit_zero_with_v15(self):
        out = subprocess.run(
            [_host_python(), VALIDATE],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=60,
        )
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)


class TestNightSkillV16Contract(unittest.TestCase):
    """v1.6 对齐契约（决策 187：夜→日反交接经验沉淀）。

    12-29 实录：day→night 方向已有六检机械化（day-shift v1.1+），困难集中在
    反方向——晨间「残单要不要交接白班」无机械判据，靠临场语义判断。沉淀 =
    手册 v2.8 增 2.7 节夜→日反交接口（覆盖判定三态 + 桥接载体明文化 +
    validFrom/validUntil 窗口唯一载体）+ 本技能决策表 +2 行。
    """

    def test_skill_md_version_and_v16_rows(self):
        with io.open(SKILL_MD, "r", encoding="utf-8") as f:
            text = f.read()
        self.assertGreaterEqual(
            [ln for ln in text.splitlines() if ln.startswith("version:")][0].count('"'),
            2, "frontmatter version 行在位（版本值随 bump 演进，V17 契约单独断言）")
        for phrase in ["覆盖判定三态", "validFrom/validUntil"]:
            self.assertIn(phrase, text, f"决策表缺 v1.6 行关键词 {phrase}")

    def test_manual_has_reverse_handoff_section(self):
        with io.open(MANUAL, "r", encoding="utf-8") as f:
            text = f.read()
        self.assertIn("v2.8", text)
        self.assertIn("夜→日反交接口", text)
        # 恒量关键词零破坏（E 项同口径回归）
        for term in ["锁互斥", "写序列化", "停滞判定", "看门狗", "晨报", "残单排前"]:
            self.assertIn(term, text)


class TestDoctorCheckContract(unittest.TestCase):
    """缺口③：决策表高频行机械化载体 doctor_check.py（F1/F2/F3）。

    载体定位：preflight 七项之外的排障辅助检（advisory/门禁双模式独立开关），
    零 glue import；旧错必失败 fixture 以真实历史错误形态构造。
    """

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="nro-doctor-")
        os.makedirs(os.path.join(self.tmp, ".planning"))
        os.makedirs(os.path.join(self.tmp, ".workbuddy"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _ledger(self, records):
        p = os.path.join(self.tmp, ".planning", "execution_log.jsonl")
        with io.open(p, "w", encoding="utf-8") as f:
            for r in records:
                f.write(json.dumps(r) + "\n")
        return p

    def test_structure_functions_present(self):
        with io.open(DOCTOR, "r", encoding="utf-8") as f:
            src = f.read()
        for fn in ["doctor_next_run_at_slots", "doctor_superseded_scan",
                   "doctor_worktree_hygiene", "main"]:
            self.assertIn(f"def {fn}", src)
        self.assertNotIn("import glue", src, "编排层载体禁 glue import")
        self.assertIn("fail-closed", src)

    def test_worktree_hygiene_passes_single_main(self):
        mod = _load("nro_doc1", DOCTOR)
        ok, msg = mod.doctor_worktree_hygiene(self.tmp)
        self.assertTrue(ok, msg)

    def test_worktree_hygiene_flags_locked_worktree(self):
        """旧错必失败 fixture：nru 残留实录（手册 2.1.B v2.5 防线对象）。

        真实先例：12-25 #212 收口后 worktree redteam-forge-nru 残留引发用户疑虑。
        git 真态语义：gitdir 指向存在路径 = 在册 worktree（残留）；指向不存在
        路径 = prunable（prune 语义不算残留）。
        """
        wt = os.path.join(self.tmp, ".git", "worktrees", "redteam-forge-nru")
        os.makedirs(wt)
        target = os.path.join(self.tmp, "redteam-forge-nru", ".git")
        os.makedirs(os.path.join(self.tmp, "redteam-forge-nru"))
        with io.open(target, "w", encoding="utf-8") as f:
            f.write("stub\n")
        with io.open(os.path.join(wt, "gitdir"), "w", encoding="utf-8") as f:
            f.write(target + "\n")
        mod = _load("nro_doc2", DOCTOR)
        ok, msg = mod.doctor_worktree_hygiene(self.tmp)
        self.assertFalse(ok, "残留 worktree 必须拦截（旧错必失败）")
        self.assertIn("redteam-forge-nru", msg)

    def test_worktree_hygiene_ignores_prunable(self):
        """prunable（目录已删的悬空记录）不算残留——git worktree prune 语义。"""
        mod = _load("nro_doc3", DOCTOR)
        wt = os.path.join(self.tmp, ".git", "worktrees", "redteam-forge-nru")
        os.makedirs(wt)
        with io.open(os.path.join(wt, "gitdir"), "w", encoding="utf-8") as f:
            f.write("D:/nonexistent-dir-12345/redteam-forge-nru/.git\n")
        ok, msg = mod.doctor_worktree_hygiene(self.tmp)
        self.assertTrue(ok, msg)

    def test_superseded_scan_advisory_on_clean_ledger(self):
        mod = _load("nro_doc4", DOCTOR)
        self._ledger([
            {"ts": "2026-12-27T10:00:00+08:00", "event": "workorder_start", "ticket": "X"},
            {"ts": "2026-12-27T11:00:00+08:00", "event": "workorder_done", "ticket": "X"},
        ])
        ok, msg = mod.doctor_superseded_scan(self.tmp)
        self.assertTrue(ok, msg)

    def test_superseded_scan_detects_duplicate_terminal(self):
        """P1 实录：决策 166 文字引用 superseded 风险；协议 2.1.G 写序列化对象。

        真实账本零实弹先例 → advisory 输出（不构成门禁），但形态必须可检出。
        """
        mod = _load("nro_doc5", DOCTOR)
        self._ledger([
            {"ts": "2026-12-27T10:00:00+08:00", "event": "workorder_done",
             "workorder": "X", "order": "O-1", "detail": "done"},
            {"ts": "2026-12-27T10:05:00+08:00", "event": "workorder_done",
             "workorder": "X", "order": "O-1", "detail": "重复收口（竞态）"},
        ])
        ok, msg = mod.doctor_superseded_scan(self.tmp)
        self.assertTrue(ok, "无实弹先例 → advisory 不拦截")
        self.assertIn("advisory", msg.lower())
        self.assertIn("O-1", msg, "须报出重复终态工单标识")

    def test_superseded_scan_corrupt_ledger_fail_closed(self):
        """账本损坏行 → doctor F2 fail-closed（与 day_metrics 同纪律）。"""
        mod = _load("nro_doc6", DOCTOR)
        p = os.path.join(self.tmp, ".planning", "execution_log.jsonl")
        with io.open(p, "w", encoding="utf-8") as f:
            f.write("{broken\n")
        ok, msg = mod.doctor_superseded_scan(self.tmp)
        self.assertFalse(ok, "损坏账本 fail-closed")
        self.assertIn("FAIL", msg)

    def test_next_run_at_slots_needs_automation_surface(self):
        """F1 交互项脚本化边界：无 automation 注册面时 SKIP 语义（非 FAIL）。

        S4-F 判据（注册后 nextRunAt == 目标首发）依赖 automation_update 返回值，
        本载体只产出比对清单供会话执行——决策 158 锚点滑动实录的复检辅助。
        """
        mod = _load("nro_doc7", DOCTOR)
        ok, msg = mod.doctor_next_run_at_slots(self.tmp)
        self.assertTrue(ok, msg)
        self.assertIn("SKIP", msg)

    def test_doctor_main_exit_zero_on_real_repo(self):
        """真仓实跑：主树当前健康态 → exit 0。"""
        out = subprocess.run(
            [_host_python(), DOCTOR, "--repo", REPO],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=60,
        )
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)

    def test_doctor_cli_check_selection(self):
        """独立开关 --check f2,f3（F1 默认 SKIP 语义单独可选）。"""
        out = subprocess.run(
            [_host_python(), DOCTOR, "--repo", REPO, "--check", "f2,f3"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=60,
        )
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("F2", out.stdout)
        self.assertIn("F3", out.stdout)
        self.assertNotIn("F1", out.stdout, "--check 选择后未选项不得执行")


class TestNightMetricsL1Contract(unittest.TestCase):
    """缺口④：夜间 L1 信号量化口径（day_metrics.night_metrics 双源）。

    账本面 fail-closed（损坏行 raise）；心跳运行面容错（缺失/损坏行
    计数报出禁中断）——心跳是 gitignored 运行面，纪律与账本不同源。
    """

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="nro-nm-")
        os.makedirs(os.path.join(self.tmp, ".planning"))
        os.makedirs(os.path.join(self.tmp, ".workbuddy"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _ledger(self, records):
        p = os.path.join(self.tmp, ".planning", "execution_log.jsonl")
        with io.open(p, "w", encoding="utf-8") as f:
            for r in records:
                f.write(json.dumps(r) + "\n")

    def _heartbeat(self, lines):
        p = os.path.join(self.tmp, ".workbuddy", "night-relay-heartbeat.log")
        with io.open(p, "w", encoding="utf-8") as f:
            for ln in lines:
                f.write(ln + "\n")

    def _load_metrics(self):
        dm = os.path.join(REPO, ".planning", "skills", "day-shift-ops",
                          "scripts", "day_metrics.py")
        return _load("nro_nm_met", dm)

    def test_night_metrics_account_ledger_only(self):
        self._ledger([
            {"ts": "2026-12-27T10:00:00+08:00", "event": "workorder_blocked",
             "ticket": "X", "reason": "unconfirmed"},
            {"ts": "2026-12-27T11:00:00+08:00", "event": "escalation", "ticket": "X"},
        ])
        self._heartbeat(["2026-12-27T10:05 yield-mutex he holder age 5min",
                         "2026-12-27T11:05 takeover-stale-lock age 120min first_pending=Y"])
        m = self._load_metrics().night_metrics(self.tmp)
        self.assertEqual(m["ledger"]["workorder_blocked"], 1)
        self.assertEqual(m["ledger"]["escalation"], 1)
        self.assertEqual(m["ledger"]["events_total"], 2)
        self.assertEqual(m["heartbeat"]["yield_mutex"], 1)
        self.assertEqual(m["heartbeat"]["takeover_stale_lock"], 1)

    def test_night_metrics_heartbeat_only(self):
        self._ledger([])  # 合法空账本（零事件）；账本缺失另行 fail-closed 测
        self._heartbeat([
            "x yield-fresh (lock age 4min fresh)",
            "x yield-inflight (holder dispatching F1)",
            "x superseded-abc 退出不覆盖",
        ])
        m = self._load_metrics().night_metrics(self.tmp)
        self.assertEqual(m["heartbeat"]["yield_fresh"], 1)
        self.assertEqual(m["heartbeat"]["yield_inflight"], 1)
        self.assertEqual(m["heartbeat"]["superseded"], 1)
        self.assertEqual(m["ledger"]["events_total"], 0)

    def test_night_metrics_missing_ledger_fail_closed(self):
        mod = self._load_metrics()
        self._heartbeat(["x yield-mutex"])
        with self.assertRaises(ValueError):
            mod.night_metrics(self.tmp)

    def test_night_metrics_corrupt_ledger_fail_closed(self):
        p = os.path.join(self.tmp, ".planning", "execution_log.jsonl")
        with io.open(p, "w", encoding="utf-8") as f:
            f.write("{broken\n")
        mod = self._load_metrics()
        with self.assertRaises(ValueError):
            mod.night_metrics(self.tmp)

    def test_night_metrics_missing_heartbeat_tolerated(self):
        """心跳缺失（未部署夜跑）= 全零，不 raise（运行面容错）。"""
        self._ledger([{"ts": "2026-12-27T10:00:00+08:00",
                       "event": "workorder_blocked", "ticket": "X"}])
        m = self._load_metrics().night_metrics(self.tmp)
        self.assertEqual(m["ledger"]["workorder_blocked"], 1)
        self.assertEqual(sum(m["heartbeat"].values()), 0)

    def test_night_metrics_corrupt_heartbeat_lines_counted(self):
        """心跳损坏行计数报出禁中断（12-25 实测：混合时区格式属正常特性）。"""
        self._ledger([])  # 合法空账本
        self._heartbeat(["", "garbage line no signal", "x unconfirmed-blocked fail-closed"])
        m = self._load_metrics().night_metrics(self.tmp)
        self.assertEqual(m["heartbeat"]["unconfirmed_blocked"], 1)
        self.assertEqual(m["heartbeat"]["corrupt_or_empty_lines"], 2)

    def test_night_metrics_watchdog_and_relay_created(self):
        self._ledger([])  # 合法空账本
        self._heartbeat([
            "wd: 看门狗有界补派 relay-1（同期 ≤1/全晚 ≤2/无效即停）",
            "chain relay created: once relay-1227-once-D02 at 11:00 (+12min)",
        ])
        m = self._load_metrics().night_metrics(self.tmp)
        self.assertEqual(m["heartbeat"]["watchdog_dispatch"], 1)
        self.assertEqual(m["heartbeat"]["relay_created"], 1)


class TestNightSkillV17Contract(unittest.TestCase):
    """v1.7 对齐契约（决策 188 方向：会话与后台任务清算 + once 注册表卫生）。

    12-29 实录归因：①执行层收口协议只有逻辑退出无物理清算；②会话内后台
    任务（watcher ut5f0J）挂靠拖长寿命无自检；③部署层职责无 once 注册表
    卫生项（已消费 5320dd9b 残留 ACTIVE + 次夜 6cd91713 消失双实证）。
    沉淀 = 手册 v2.9 增 2.8 节三判据（A 执行层清算 / B 监控层滞留观察 /
    C 部署层注册表卫生）+ preflight 增 H 项 + 本技能决策表 +1 行。
    """

    def test_skill_md_version_and_v17_row(self):
        with io.open(SKILL_MD, "r", encoding="utf-8") as f:
            text = f.read()
        self.assertIn('version: "1.8"', text, "frontmatter 版本须为 1.8（随 bump 同步演进）")
        self.assertIn("注册表核查", text, "决策表缺 v1.7 注册表核查行")

    def test_manual_v29_cleanup_section(self):
        with io.open(MANUAL, "r", encoding="utf-8") as f:
            text = f.read()
        self.assertIn("v2.9", text, "手册版本须 bump v2.9")
        self.assertIn("会话与后台任务清算", text)
        for kw in ["物理清算", "滞留嫌疑", "注册表卫生"]:
            self.assertIn(kw, text, f"2.8 节缺判据关键词 {kw}")
        # 恒量关键词零破坏（E 项同口径回归）
        for term in ["锁互斥", "写序列化", "停滞判定", "看门狗", "晨报", "残单排前"]:
            self.assertIn(term, text)

    def test_manual_24_section_has_eight_items(self):
        """2.4 节自测恒量七项 → 八项（H 注册表卫生实测）。"""
        with io.open(MANUAL, "r", encoding="utf-8") as f:
            text = f.read()
        seg = text.split("### 2.4", 1)[1].split("### 2.5", 1)[0]
        self.assertIn("H. **注册表卫生实测", seg, "2.4 节缺 H 项")
        self.assertIn("八项", seg, "2.4 节头未声明八项")

    def test_manual_section5_once_lifecycle_pit(self):
        with io.open(MANUAL, "r", encoding="utf-8") as f:
            text = f.read()
        seg = text.split("## 五、", 1)[1].split("## 六、", 1)[0]
        self.assertIn("once 生命周期", seg, "§五 缺 once 生命周期坑位行")

    def test_preflight_has_check_registry_hygiene(self):
        with io.open(PREFLIGHT, "r", encoding="utf-8") as f:
            src = f.read()
        self.assertIn("def check_registry_hygiene", src, "preflight 缺 H 项函数")

    def test_preflight_registry_hygiene_semantics(self):
        """H 项三路：tmp 仓（无注册面）SKIP；真仓（注册表不可脚本直读）PROMPT 语义。"""
        mod = _load("pf_h1", PREFLIGHT)
        tmp = tempfile.mkdtemp(prefix="nro-h-")
        try:
            os.makedirs(os.path.join(tmp, ".planning", "stages", "night-relay"))
            ok, msg = mod.check_registry_hygiene(tmp)
            self.assertTrue(ok, msg)
            # 队列在而注册面缺失 → 有保留（非阻断，交互核验）
            self.assertIn("SKIP", msg)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        ok, msg = mod.check_registry_hygiene(REPO)
        self.assertTrue(ok, msg)

    def test_preflight_smoke_mentions_h_item(self):
        """真仓冒烟输出含 H 项（preflight 七项 → 八项）。"""
        out = subprocess.run(
            [_host_python(), PREFLIGHT, "--repo", REPO],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=120,
        )
        self.assertIn("H 注册表卫生", out.stdout, out.stdout + out.stderr)

    def test_wake_words_entry_bumped_17(self):
        ww = os.path.join(_ROOT, "docs", "agents", "prompts", "wake-words",
                          "night-relay-ops.md")
        with io.open(ww, "r", encoding="utf-8") as f:
            text = f.read()
        self.assertIn('skill_version: "1.8"', text)


class TestNightSkillV18HeartbeatlessContract(unittest.TestCase):
    """v1.8 / 手册 v3.0 无心跳与执行效率契约（用户 2026-12-31 确认）。

    根因实证：AB-13 遗弃 173min、AB-14 遗弃 ~205min（5 个执行体复用同型
    变通，按 ops-improvement-loop 三级晋升硬规则必须晋升恒量）。旧语义
    「锁 mtime 90min + 心跳行 + inflight 150min」产生 173–239min 空窗；
    新语义取消强制心跳行，改为「锁 mtime 75min + 账本 workorder_start
    120min 无终态 + 无 open PR / 无远端 auto/* 分支」三重现势判据，
    停滞判定六条件 → 五条件。旧错必失败 fixture 见本类阈值断言。
    """

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="nro-v18-")
        os.makedirs(os.path.join(self.tmp, ".planning"))
        os.makedirs(os.path.join(self.tmp, ".workbuddy"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _doctor(self):
        return _load("nro_doc_v18", DOCTOR)

    def _ledger(self, records):
        p = os.path.join(self.tmp, ".planning", "execution_log.jsonl")
        with io.open(p, "w", encoding="utf-8") as f:
            for r in records:
                f.write(json.dumps(r) + "\n")
        return p

    def test_manual_v30_no_heartbeat_constants(self):
        with io.open(MANUAL, "r", encoding="utf-8") as f:
            text = f.read()
        self.assertIn("v3.0", text, "手册须 bump v3.0")
        self.assertIn("75min", text, "2.1.A 锁陈旧阈值须为 75min")
        self.assertIn("120min", text, "2.1.B④ 遗弃阈值须为 120min")
        self.assertIn("五条件", text, "2.2.C 停滞判定须由六条件收敛为五条件")
        self.assertIn("无心跳", text, "手册须显式声明无心跳模式")
        # 恒定不变量零破坏（E 项同口径回归）
        for term in ["锁互斥", "写序列化", "停滞判定", "看门狗", "晨报", "残单排前"]:
            self.assertIn(term, text)

    def test_skill_and_entry_version_bumped_18(self):
        with io.open(SKILL_MD, "r", encoding="utf-8") as f:
            text = f.read()
        self.assertIn('version: "1.8"', text, "night-relay-ops 须 bump v1.8")
        self.assertIn("AB-13", text, "决策表须增实测先例 AB-13/AB-14")
        ww = os.path.join(_ROOT, "docs", "agents", "prompts", "wake-words",
                          "night-relay-ops.md")
        with io.open(ww, "r", encoding="utf-8") as f:
            self.assertIn('skill_version: "1.8"', f.read())

    def test_doctor_has_f4_and_classifier(self):
        with io.open(DOCTOR, "r", encoding="utf-8") as f:
            src = f.read()
        for fn in ["classify_inflight_disposition", "doctor_inflight_disposition",
                   "stall_five_conditions"]:
            self.assertIn(f"def {fn}", src, f"doctor 缺无心跳判据函数 {fn}")
        self.assertIn('"f4": doctor_inflight_disposition', src)

    def test_stale_lock_75_beats_old_90(self):
        """旧错必失败：锁龄 80min 在旧 90min 口径下判 yield-mutex，
        新 75min 口径必须 takeover-stale-lock（缩短挂起空窗）。"""
        mod = self._doctor()
        self.assertEqual(
            mod.classify_inflight_disposition(80, 0, False, False),
            "takeover-stale-lock",
        )

    def test_abandon_120_beats_old_150(self):
        """旧错必失败：start_age 130min 在旧 150min 口径下判 yield-inflight，
        新 120min + 无 PR 无远端分支必须判 abandoned。"""
        mod = self._doctor()
        self.assertEqual(
            mod.classify_inflight_disposition(20, 130, False, False),
            "abandoned",
        )

    def test_open_pr_or_remote_branch_blocks_abandon(self):
        """防误杀在飞：有 open PR 或远端 auto/* 分支时禁判遗弃，走续收。"""
        mod = self._doctor()
        self.assertEqual(
            mod.classify_inflight_disposition(20, 130, True, False),
            "in_progress_continue",
        )
        self.assertEqual(
            mod.classify_inflight_disposition(20, 130, False, True),
            "in_progress_continue",
        )
        self.assertEqual(
            mod.classify_inflight_disposition(20, 60, False, False),
            "yield-inflight",
        )

    def test_no_heartbeat_independence(self):
        """无心跳语义：心跳文件存在与否不得改变 F4 处置与输出。"""
        mod = self._doctor()
        self._ledger([{"ts": "2026-12-31T02:41:13+08:00",
                       "event": "workorder_start", "workorder": "AB-14"}])
        lock = os.path.join(self.tmp, ".workbuddy", "night-relay.lock")
        with io.open(lock, "w", encoding="utf-8") as f:
            f.write("relay-024000\n")
        old = time.time() - 130 * 60
        os.utime(lock, (old, old))
        ok1, msg1 = mod.doctor_inflight_disposition(self.tmp)
        hb = os.path.join(self.tmp, ".workbuddy", "night-relay-heartbeat.log")
        with io.open(hb, "w", encoding="utf-8") as f:
            f.write("2026-12-31T02:30:00+08:00 | relay-024000 | still alive\n")
        ok2, msg2 = mod.doctor_inflight_disposition(self.tmp)
        self.assertEqual(ok1, ok2)
        self.assertEqual(msg1, msg2)
        self.assertIn("abandoned", msg1)

    def test_stall_five_conditions_without_heartbeat(self):
        mod = self._doctor()
        self.assertTrue(mod.stall_five_conditions(True, True, True, True, True))
        self.assertFalse(mod.stall_five_conditions(True, True, True, False, True))
        with io.open(DOCTOR, "r", encoding="utf-8") as f:
            src = f.read()
        fn = src.split("def stall_five_conditions", 1)[1].split("\ndef ", 1)[0]
        self.assertNotIn("heartbeat", fn, "五条件不得回退依赖心跳")

    def test_inflight_disposition_corrupt_ledger_fail_closed(self):
        mod = self._doctor()
        with io.open(self._ledger([]), "a", encoding="utf-8") as f:
            f.write("{broken\n")
        ok, msg = mod.doctor_inflight_disposition(self.tmp)
        self.assertFalse(ok, "账本损坏行必须 fail-closed")
        self.assertIn("FAIL", msg)


if __name__ == "__main__":
    unittest.main()
