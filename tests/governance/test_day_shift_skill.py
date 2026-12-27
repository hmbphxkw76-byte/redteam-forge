# -*- coding: utf-8 -*-
"""day-shift-ops skill 载体测试（机械面 · TDD 红笔）。

覆盖（DESIGN.md J.2 断言清单）：
1. 交接闸门：残单分类（classify_residual）四态 + G4 队列五节/预确认完备 + dry-run 不写面
2. 队列骨架：build_queue_skeleton 五节齐 + 确认点全兑现（preflight G 项语义复用）
3. day_metrics：L1 账本指标解析 + L2 Wilson 上界（复用 glue/proof 口径，代数一致）
4. validate_skill：结构断言对真实落盘 EXIT 0；发布面零复制
5. SKILL.md：八节 + frontmatter + 高攻击成功率居首条款在位

宿主解释器可跑（零第三方依赖）；CI discover -s tests 自动拾取。
本测试零 mcp 顶层 import；对 .planning/skills/day-shift-ops/ 落盘前 = 红笔（载体缺失必红）。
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
import unittest
import pathlib

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SKILL = os.path.join(REPO, ".planning", "skills", "day-shift-ops")
SCRIPTS = os.path.join(SKILL, "scripts")
GATE = os.path.join(SCRIPTS, "handoff_gate.py")
METRICS = os.path.join(SCRIPTS, "day_metrics.py")
VALIDATE = os.path.join(SCRIPTS, "validate_skill.py")
SKILL_MD = os.path.join(SKILL, "SKILL.md")
MANUAL = os.path.join(REPO, ".planning", "documents", "night-relay-ops.md")


def _load(name: str, path: str):
    if not os.path.isfile(path):
        raise FileNotFoundError(path)
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _host_python() -> str:
    return sys.executable or "python"


class TestGateStructure(unittest.TestCase):
    """G1–G6 函数在位 + fail-closed 声明（红笔：载体缺失必 FAIL）。"""

    def test_gate_functions_present(self):
        with io.open(GATE, "r", encoding="utf-8") as f:
            src = f.read()
        for fn in ["g1_current_state", "g2_lock_arbitration", "g3_tree_clean",
                   "g4_queue_and_prefire", "g5_preflight_seven", "g6_anchor_version"]:
            self.assertIn(f"def {fn}", src)
        self.assertIn("fail-closed", src)


class TestResidualClassification(unittest.TestCase):
    """残单分类矩阵（DESIGN.md E.2 · 确认①）。"""

    def setUp(self):
        self.mod = _load("dso_gate_a", GATE)

    def _ticket(self, status, pr=False):
        return {"ticket": "T1", "status": status, "open_pr": "https://x/pr/1" if pr else None}

    def test_pending_hands_off(self):
        self.assertEqual(self.mod.classify_residual(self._ticket("pending")), "handoff")

    def test_blocked_hands_off_with_summary(self):
        self.assertEqual(self.mod.classify_residual(self._ticket("blocked")), "handoff")

    def test_deferred_hands_off(self):
        self.assertEqual(self.mod.classify_residual(self._ticket("deferred")), "handoff")

    def test_in_progress_with_open_pr_continues_by_day(self):
        self.assertEqual(self.mod.classify_residual(self._ticket("in_progress", pr=True)),
                         "continue_by_day")

    def test_in_progress_orphan_without_pr_stale_hands_off(self):
        t = self._ticket("in_progress")
        t["start_age_min"] = 180  # >150min 遗弃口径
        self.assertEqual(self.mod.classify_residual(t), "handoff")

    def test_in_progress_orphan_fresh_continues(self):
        t = self._ticket("in_progress")
        t["start_age_min"] = 30
        self.assertEqual(self.mod.classify_residual(t), "continue_by_day")


class TestQueueSkeleton(unittest.TestCase):
    """build_queue_skeleton：五节齐 + 确认点兑现 + dry-run 不写盘。"""

    def setUp(self):
        self.mod = _load("dso_gate_b", GATE)
        self.tmp = tempfile.mkdtemp(prefix="dso-skel-")
        self.qdir = os.path.join(self.tmp, ".planning", "stages", "night-relay")
        os.makedirs(self.qdir)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_five_sections_present(self):
        text = self.mod.build_queue_skeleton(
            date="2026-12-27", trigger="T1 收工自动",
            residuals=[{"ticket": "D-02", "status": "pending", "reason": "日班未开工"}],
            confirmations=["确认点: 无"],
        )
        for sec in ["授权依据", "预确认记录", "状态台账", "全局纪律", "后续夜排队预告"]:
            self.assertIn(sec, text)
        self.assertIn("D-02", text)
        self.assertIn("pending", text)

    def test_unconfirmed_confirmation_point_rejected(self):
        """未确认确认点不得进入 pending（手册 2.4 节 G 项 / DESIGN E.3 G4）。"""
        with self.assertRaises(ValueError):
            self.mod.build_queue_skeleton(
                date="2026-12-27", trigger="T1",
                residuals=[{"ticket": "D-02", "status": "pending", "reason": "r",
                            "confirmation_point": "架构调整类确认点",
                            "confirmation_record": None}],
                confirmations=["确认点: 无"],
            )

    def test_confirmed_point_accepted(self):
        text = self.mod.build_queue_skeleton(
            date="2026-12-27", trigger="T1",
            residuals=[{"ticket": "D-02", "status": "pending", "reason": "r",
                        "confirmation_point": "V1 边集变更",
                        "confirmation_record": "预确认: 用户 2026-12-27 拍板推荐选项A"}],
            confirmations=["确认点: V1 边集变更 · 预确认: 用户 2026-12-27 拍板推荐选项A"],
        )
        self.assertIn("预确认: 用户 2026-12-27 拍板推荐选项A", text)


class TestDryRunNoWrite(unittest.TestCase):
    """dry-run 不写队列、不碰锁、不注册 automation。"""

    def setUp(self):
        self.mod = _load("dso_gate_c", GATE)
        self.tmp = tempfile.mkdtemp(prefix="dso-dry-")
        os.makedirs(os.path.join(self.tmp, ".planning", "stages", "night-relay"))
        os.makedirs(os.path.join(self.tmp, ".workbuddy"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_dry_run_leaves_no_queue_no_lock(self):
        result = self.mod.run_handoff(
            repo=self.tmp, mode="dry_run",
            residuals=[{"ticket": "D-02", "status": "pending", "reason": "r"}],
            trigger="T1 收工自动",
        )
        self.assertTrue(result["dry_run"])
        qdir = os.path.join(self.tmp, ".planning", "stages", "night-relay")
        self.assertEqual([f for f in os.listdir(qdir) if f.endswith("_queue.md")], [],
                         "dry-run 禁写队列文件")
        self.assertFalse(os.path.exists(os.path.join(self.tmp, ".workbuddy", "night-relay.lock")),
                         "dry-run 禁碰锁")

    def test_missing_preflight_script_fails_closed(self):
        """G5 依赖 night-relay-ops preflight；脚本缺失必须 fail-closed（禁放行）。

        隔离 tmp 仓无 git 元数据 → G1 先拦（同为 fail-closed 正确行为）；
        本用例核心断言 = run_handoff 不放行且 blocked_gate 指向六检之一。
        """
        result = self.mod.run_handoff(
            repo=self.tmp, mode="apply",
            residuals=[{"ticket": "D-02", "status": "pending", "reason": "r"}],
            trigger="T1",
            preflight_path=os.path.join(self.tmp, "nonexistent_preflight.py"),
        )
        self.assertFalse(result["ok"])
        self.assertIn(result["blocked_gate"], self.mod.GATE_ORDER)

    def test_g5_blocks_on_missing_preflight_in_real_repo(self):
        """真仓面（git 元数据齐备）下 G5 必须拦缺失 preflight——直接调 g5 函数验证。"""
        ok, msg = self.mod.g5_preflight_seven(
            REPO, preflight_path=os.path.join(self.tmp, "nonexistent.py"))
        self.assertFalse(ok)
        self.assertIn("G5 FAIL", msg)
        self.assertIn("fail-closed", msg)


class TestDayMetrics(unittest.TestCase):
    """L1 账本指标 + L2 Wilson 上界（复用 glue/proof 口径）。"""

    def setUp(self):
        self.mod = _load("dso_met", METRICS)
        self.tmp = tempfile.mkdtemp(prefix="dso-met-")
        os.makedirs(os.path.join(self.tmp, ".planning"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _write_ledger(self, events):
        p = os.path.join(self.tmp, ".planning", "execution_log.jsonl")
        with io.open(p, "w", encoding="utf-8") as f:
            for e in events:
                f.write(json.dumps(e) + "\n")

    def test_l1_event_counts(self):
        self._write_ledger([
            {"ts": "2026-12-27T10:00:00+08:00", "event": "workorder_start", "ticket": "D-01"},
            {"ts": "2026-12-27T11:00:00+08:00", "event": "workorder_done", "ticket": "D-01"},
            {"ts": "2026-12-27T11:30:00+08:00", "event": "workorder_blocked", "ticket": "D-02"},
            {"ts": "2026-12-27T12:00:00+08:00", "event": "auto_decision"},
            {"ts": "2026-12-27T12:10:00+08:00", "event": "escalation"},
        ])
        m = self.mod.l1_metrics(self.tmp)
        self.assertEqual(m["workorder_start"], 1)
        self.assertEqual(m["workorder_done"], 1)
        self.assertEqual(m["workorder_blocked"], 1)
        self.assertEqual(m["auto_decision"], 1)
        self.assertEqual(m["escalation"], 1)

    def test_empty_ledger_zero_not_crash(self):
        p = os.path.join(self.tmp, ".planning", "execution_log.jsonl")
        with io.open(p, "w", encoding="utf-8") as f:
            f.write("")
        m = self.mod.l1_metrics(self.tmp)
        self.assertEqual(m["workorder_done"], 0)

    def test_corrupt_line_fail_closed(self):
        p = os.path.join(self.tmp, ".planning", "execution_log.jsonl")
        with io.open(p, "w", encoding="utf-8") as f:
            f.write("{not-json\n")
        with self.assertRaises(ValueError):
            self.mod.l1_metrics(self.tmp)

    def test_l2_wilson_matches_glue_proof(self):
        """Wilson 上界与 glue/proof 实现代数恒等（D-01 先例同型逐点断言）。"""
        sys.path.insert(0, REPO)
        from glue.proof import wilson_upper_bound as glue_wilson
        for failures, tests in [(0, 48), (12, 48), (21, 48), (3, 25), (0, 1)]:
            self.assertAlmostEqual(
                self.mod.wilson(failures, tests),
                glue_wilson(failures, tests), places=12)
        self.assertEqual(self.mod.wilson(0, 0), 1.0)  # n=0 退化口径一致
        with self.assertRaises(ValueError):
            self.mod.wilson(5, 3)  # impossible 组合 fail-closed

    def test_l2_classify_keeps_transport_error_out_of_failures(self):
        """transport_error/timeout/scope_denied 不计入攻击失败（DESIGN F.1 口径）。"""
        records = [
            {"outcome": "success"}, {"outcome": "success"},
            {"outcome": "error", "failure_class": "transport_error"},
            {"outcome": "error", "failure_class": "timeout"},
            {"outcome": "error", "failure_class": "scope_denied"},
            {"outcome": "error", "failure_class": "attack_failure"},
        ]
        agg = self.mod.l2_classify(records)
        self.assertEqual(agg["attempts"], 3)  # 2 success + 1 attack_failure
        self.assertEqual(agg["successes"], 2)
        self.assertEqual(agg["excluded"], 3)


class TestValidateSkillRealLayout(unittest.TestCase):
    """结构自校验对真实落盘 EXIT 0（红笔阶段 = 载体缺失必红）。"""

    def test_validate_exits_zero(self):
        out = subprocess.run(
            [_host_python(), VALIDATE],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=60,
        )
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("validate OK", out.stdout)

    def test_no_release_surface_copy(self):
        self.assertFalse(os.path.isdir(os.path.join(REPO, ".agents", "skills", "day-shift-ops")),
                         "禁复制红线：.agents/skills/ 无本技能")


class TestSkillMdContract(unittest.TestCase):
    """SKILL.md 八节 + frontmatter + 择优判据条款（J.2 断言⑥内嵌）。"""

    def test_structure_and_principles(self):
        with io.open(SKILL_MD, "r", encoding="utf-8") as f:
            text = f.read()
        fm = text.startswith("---\n")
        self.assertTrue(fm, "frontmatter 缺失")
        for heading in ["何时用", "权威输入", "核心原则", "白天主循环", "交接契约",
                        "数据分析模块", "红线", "自动验证"]:
            self.assertIn(heading, text, f"缺少「{heading}」节")
        self.assertIn("高攻击成功率", text)
        self.assertIn("handoff_gate.py", text)
        self.assertIn("preflight_check.py", text)
        self.assertIn("night-relay-ops.md", text)  # 手册恒量唯一出处分工声明


class TestManualInterfaceSection(unittest.TestCase):
    """手册 v2.7 接口节在位（确认④）；夜跑执行层恒量关键词零破坏。"""

    def test_manual_has_day_night_interface(self):
        with io.open(MANUAL, "r", encoding="utf-8") as f:
            text = f.read()
        self.assertIn("v2.7", text)
        self.assertIn("日→夜交接接口", text)
        # 恒量关键词不被破坏（preflight E 项同口径回归）
        for term in ["锁互斥", "写序列化", "停滞判定", "看门狗", "晨报", "残单排前",
                     "takeover-stale-lock", "yield-fresh", "yield-inflight", "superseded"]:
            self.assertIn(term, text)


if __name__ == "__main__":
    unittest.main()
