# -*- coding: utf-8 -*-
"""day-shift-ops skill 载体测试（机械面 · TDD 红笔）。

覆盖（DESIGN.md J.2 断言清单）：
1. 交接闸门：残单分类（classify_residual）四态 + G4 队列五节/预确认完备 + dry-run 不写面
2. 队列骨架：build_queue_skeleton 五节齐 + 确认点全兑现（preflight G 项语义复用）
3. day_metrics：L1 账本指标解析 + L2 Wilson 上界（复用 glue/proof 口径，代数一致）
4. validate_skill：结构断言对真实落盘 EXIT 0；发布面零复制
5. SKILL.md：八节 + frontmatter + 高攻击成功率居首条款在位
6. 缺口①②（优化方案 2026-12-27 P3）：apply 在飞检测双派发防线 +
   append 分支 B 最小写窗（status 列逐字节零变化 + 锁零残留）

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
        t["start_age_min"] = 180  # >120min 遗弃口径（手册 v3.0 2.1.B④）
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
            session_ctx={"background_tasks": []},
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


def _write_inflight_queue(repo: str, statuses: dict, with_cp_unfulfilled: bool = False):
    """在 tmp 仓落一份在飞队列文件（statuses: {ticket: status}）。返回队列路径。"""
    qdir = os.path.join(repo, ".planning", "stages", "night-relay")
    os.makedirs(qdir, exist_ok=True)
    qpath = os.path.join(qdir, "2026-12-26X_queue.md")
    lines = ["# 2026-12-26X 夜队列", "", "## 状态台账", "",
             "| # | 工单 | 交接原因 | status |",
             "|---|---|---|---|"]
    for i, (tk, st) in enumerate(statuses.items(), 1):
        cp = ""
        if with_cp_unfulfilled and tk == list(statuses)[0]:
            cp = " 确认点: 架构调整类"
        lines.append(f"| {i} | {tk} | 测试残单{cp} | {st} |")
    lines += ["", "## 工单明细", ""]
    for i, tk in enumerate(statuses, 1):
        lines.append(f"{i}. {tk}: 测试残单")
    with io.open(qpath, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return qpath


class TestApplyInFlightDetection(unittest.TestCase):
    """缺口①（优化方案 P2①）：apply 遇在飞队列未全 done → G4 fail-closed 拒，零写面。"""

    def setUp(self):
        self.mod = _load("dso_gate_if", GATE)
        self.tmp = tempfile.mkdtemp(prefix="dso-if-")
        os.makedirs(os.path.join(self.tmp, ".planning", "stages", "night-relay"))
        os.makedirs(os.path.join(self.tmp, ".workbuddy"))
        os.makedirs(os.path.join(self.tmp, ".planning", "documents"))
        with io.open(os.path.join(self.tmp, ".planning", "documents",
                                  "night-relay-ops.md"), "w", encoding="utf-8") as f:
            f.write("版本：v2.7 | 测试手册头")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _preheat_gates(self):
        """tmp 仓无 git 元数据，G1/G3 主分支口径必拦——隔离仓用 monkeypatch 双闸预热放行。"""
        self._orig_g1, self._orig_g3 = self.mod.g1_current_state, self.mod.g3_tree_clean
        self.mod.g1_current_state = lambda repo, allow_feature_branch=False: \
            (True, "G1 PASS(test): 隔离仓预热放行")
        self.mod.g3_tree_clean = lambda repo, allow_feature_branch=False: \
            (True, "G3 PASS(test): 隔离仓预热放行")

    def _restore_gates(self):
        self.mod.g1_current_state, self.mod.g3_tree_clean = self._orig_g1, self._orig_g3

    def test_apply_rejected_when_inflight_queue_not_all_done(self):
        """在飞队列存在 pending → apply 拒（blocked_gate=G4）且零写面（防双派发）。"""
        self._preheat_gates()
        try:
            qpath = _write_inflight_queue(self.tmp, {"D-01": "done", "D-02": "pending"})
            result = self.mod.run_handoff(
                repo=self.tmp, mode="apply",
                residuals=[{"ticket": "E-01", "status": "pending", "reason": "r"}],
                trigger="T1")
            self.assertFalse(result["ok"])
            self.assertEqual(result["blocked_gate"], "G4")
            self.assertIn("在飞", result["gates"]["G4"]["msg"])
            # 零写面：今日新队列不得出现
            qdir = os.path.join(self.tmp, ".planning", "stages", "night-relay")
            self.assertEqual(
                [f for f in os.listdir(qdir) if f.endswith("day_queue.md")], [],
                "apply 被拒后禁写新队列（防双派发）")
            self.assertFalse(os.path.exists(
                os.path.join(self.tmp, ".workbuddy", "night-relay.lock")),
                "fail-closed 退出禁残留锁")
            self.assertTrue(os.path.isfile(qpath), "在飞队列本身零改动")
        finally:
            self._restore_gates()

    def _fake_pf(self) -> str:
        pf = os.path.join(self.tmp, "fake_preflight.py")
        with io.open(pf, "w", encoding="utf-8") as f:
            f.write("import sys; sys.exit(0)\n")
        return pf

    def test_apply_allowed_when_no_inflight_queue(self):
        """无在飞队列 → 分支 A 放行（既有语义回归护住）。"""
        self._preheat_gates()
        try:
            result = self.mod.run_handoff(
                repo=self.tmp, mode="apply",
                residuals=[{"ticket": "E-01", "status": "pending", "reason": "r"}],
                trigger="T1", preflight_path=self._fake_pf(),
                session_ctx={"background_tasks": []})
            self.assertTrue(result["ok"], json.dumps(result["gates"], ensure_ascii=False))
            self.assertTrue(result["queue_written"])
            self.assertTrue(os.path.isfile(result["queue_written"]))
        finally:
            self._restore_gates()

    def test_apply_allowed_when_inflight_all_done(self):
        """在飞队列全 done → 分支 A 放行（新队列承载新一天残单）。"""
        self._preheat_gates()
        try:
            _write_inflight_queue(self.tmp, {"D-01": "done"})
            result = self.mod.run_handoff(
                repo=self.tmp, mode="apply",
                residuals=[{"ticket": "E-01", "status": "pending", "reason": "r"}],
                trigger="T1", preflight_path=self._fake_pf(),
                session_ctx={"background_tasks": []})
            self.assertTrue(result["ok"], json.dumps(result["gates"], ensure_ascii=False))
            self.assertTrue(result["queue_written"])
        finally:
            self._restore_gates()

    def test_dry_run_unaffected_by_inflight(self):
        """dry_run 在在飞场景仍作全量校验（dry_run 零写面本就无双派发风险）。"""
        self._preheat_gates()
        try:
            _write_inflight_queue(self.tmp, {"D-02": "pending"})
            result = self.mod.run_handoff(
                repo=self.tmp, mode="dry_run",
                residuals=[{"ticket": "E-01", "status": "pending", "reason": "r"}],
                trigger="T1", preflight_path=self._fake_pf(),
                session_ctx={"background_tasks": []})
            self.assertTrue(result["ok"], json.dumps(result["gates"], ensure_ascii=False))
        finally:
            self._restore_gates()


class TestAppendMode(unittest.TestCase):
    """缺口②（优化方案 P2②）：--mode append 分支 B 机械载体（最小写窗 + status 零变化）。"""

    def setUp(self):
        self.mod = _load("dso_gate_ap", GATE)
        self.tmp = tempfile.mkdtemp(prefix="dso-ap-")
        os.makedirs(os.path.join(self.tmp, ".planning", "stages", "night-relay"))
        os.makedirs(os.path.join(self.tmp, ".workbuddy"))
        os.makedirs(os.path.join(self.tmp, ".planning", "documents"))
        with io.open(os.path.join(self.tmp, ".planning", "documents",
                                  "night-relay-ops.md"), "w", encoding="utf-8") as f:
            f.write("版本：v2.7 | 测试手册头")
        self.qpath = _write_inflight_queue(self.tmp, {"D-01": "done", "D-02": "pending"})

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _preheat_gates(self):
        self._orig_g1, self._orig_g3 = self.mod.g1_current_state, self.mod.g3_tree_clean
        self.mod.g1_current_state = lambda repo, allow_feature_branch=False: \
            (True, "G1 PASS(test): 隔离仓预热放行")
        self.mod.g3_tree_clean = lambda repo, allow_feature_branch=False: \
            (True, "G3 PASS(test): 隔离仓预热放行")

    def _restore_gates(self):
        self.mod.g1_current_state, self.mod.g3_tree_clean = self._orig_g1, self._orig_g3

    def _fake_pf(self) -> str:
        pf = os.path.join(self.tmp, "fake_preflight.py")
        with io.open(pf, "w", encoding="utf-8") as f:
            f.write("import sys; sys.exit(0)\n")
        return pf

    def test_append_writes_ticket_line_and_confirmation_minimal_window(self):
        """append 成功路径：追加工单明细行 + 预确认记录；status 列逐字节零变化；锁退出即清。"""
        self._preheat_gates()
        try:
            with io.open(self.qpath, "r", encoding="utf-8") as f:
                before = f.read()
            result = self.mod.run_handoff(
                repo=self.tmp, mode="append",
                residuals=[{"ticket": "E-01", "status": "pending", "reason": "日班受阻即时交接",
                            "confirmation_point": "隔离 venv 引入锁定依赖",
                            "confirmation_record": "预确认: 用户 2026-12-27 拍板按 D-05 决策执行"}],
                trigger="T2 受阻即时", preflight_path=self._fake_pf(),
                session_ctx={"background_tasks": []})
            self.assertTrue(result["ok"], json.dumps(result["gates"], ensure_ascii=False))
            self.assertEqual(result["queue_written"], self.qpath)
            with io.open(self.qpath, "r", encoding="utf-8") as f:
                after = f.read()
            # status 列逐字节零变化：原 status 行必须原样存在
            for ln in before.splitlines():
                if ln.startswith("|") and " pending " in ln:
                    self.assertIn(ln, after, "既有 status 行被改动（禁触台账 status 列）")
            # 追加面正确
            self.assertIn("E-01", after)
            self.assertIn("预确认: 用户 2026-12-27 拍板按 D-05 决策执行", after)
            self.assertIn("T2 受阻即时", after)
            # 锁退出即清
            self.assertFalse(os.path.exists(
                os.path.join(self.tmp, ".workbuddy", "night-relay.lock")))
            # 心跳留痕
            hb = os.path.join(self.tmp, ".workbuddy", "night-relay-heartbeat.log")
            self.assertTrue(os.path.isfile(hb))
            self.assertIn("append ok", io.open(hb, "r", encoding="utf-8").read())
        finally:
            self._restore_gates()

    def test_append_idempotent_same_handoff_id(self):
        """同 handoff_id 重入只校验不重复写（幂等闸）。"""
        self._preheat_gates()
        try:
            res = [{"ticket": "E-01", "status": "pending", "reason": "r"}]
            r1 = self.mod.run_handoff(repo=self.tmp, mode="append",
                                      residuals=res, trigger="T3 显式指令",
                                      preflight_path=self._fake_pf(),
                                      session_ctx={"background_tasks": []})
            self.assertTrue(r1["ok"])
            with io.open(self.qpath, "r", encoding="utf-8") as f:
                after1 = f.read()
            r2 = self.mod.run_handoff(repo=self.tmp, mode="append",
                                      residuals=res, trigger="T3 显式指令",
                                      preflight_path=self._fake_pf(),
                                      session_ctx={"background_tasks": []})
            self.assertTrue(r2["ok"])
            self.assertFalse(r2.get("appended"), "同 handoff_id 重入禁重复写")
            with io.open(self.qpath, "r", encoding="utf-8") as f:
                after2 = f.read()
            self.assertEqual(after1, after2, "幂等重入后队列零字节变化")
        finally:
            self._restore_gates()

    def test_append_fails_closed_without_inflight_queue(self):
        """无在飞队列可追 → 拒且提示改用 apply（分支语义互斥 fail-closed）。"""
        self._preheat_gates()
        try:
            os.remove(self.qpath)
            result = self.mod.run_handoff(
                repo=self.tmp, mode="append",
                residuals=[{"ticket": "E-01", "status": "pending", "reason": "r"}],
                trigger="T1", preflight_path=self._fake_pf())
            self.assertFalse(result["ok"])
            self.assertEqual(result["blocked_gate"], "G4")
            self.assertIn("apply", result["gates"]["G4"]["msg"])
        finally:
            self._restore_gates()

    def test_append_rejects_unconfirmed_point(self):
        """未兑现确认点工单拒（G4 既有语义复用，禁入 pending）。"""
        self._preheat_gates()
        try:
            result = self.mod.run_handoff(
                repo=self.tmp, mode="append",
                residuals=[{"ticket": "E-01", "status": "pending", "reason": "r",
                            "confirmation_point": "架构调整类确认点",
                            "confirmation_record": None}],
                trigger="T1", preflight_path=self._fake_pf())
            self.assertFalse(result["ok"])
            self.assertEqual(result["blocked_gate"], "G4")
        finally:
            self._restore_gates()


class TestQueueResolutionCompat(unittest.TestCase):
    """队列识别兼容性（用户 2026-12-27 指令：夜跑队列将全部重排，day-shift-ops 必须与
    夜跑 skill 产出的新队列正确对接）——多队列共存选择 + 代际格式变体。"""

    def setUp(self):
        self.mod = _load("dso_gate_qr", GATE)
        self.tmp = tempfile.mkdtemp(prefix="dso-qr-")
        os.makedirs(os.path.join(self.tmp, ".planning", "stages", "night-relay"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _queue(self, name: str, table: list[str]) -> str:
        qpath = os.path.join(self.tmp, ".planning", "stages", "night-relay", name)
        with io.open(qpath, "w", encoding="utf-8") as f:
            f.write("\n".join(table) + "\n")
        return qpath

    def test_multi_queue_picks_inflight_not_lexical_last(self):
        """全 done 历史队列 + 在飞队列并存 → 识别在飞队列（禁按字典序盲取）。"""
        # 字典序更大（'_' > 'C'）但全 done 的历史队列（v2.5 代 3 列表）
        self._queue("2026-12-27_queue.md", [
            "# 夜队列", "| # | 工单 | status |", "|---|---|---|",
            "| F1 | 修复 | done（PR 1227-F1 · 注记） |",
        ])
        # 字典序更小但在飞的 CDE 队列（4 列表）
        expect = self._queue("2026-12-27CDE_queue.md", [
            "# CDE 队列", "| # | 工单 | 前置依赖 | status |", "|---|---|---|---|",
            "| D-01 | 前置 | — | done（PR 1227-D01 · 注记） |",
            "| D-02 | 残单 | D-01 | pending |",
        ])
        has_inflight, has_pending, qpath = self.mod.in_flight_queue_pending(self.tmp)
        self.assertTrue(has_inflight)
        self.assertTrue(has_pending)
        self.assertEqual(os.path.basename(qpath), os.path.basename(expect))

    def test_done_with_annotation_not_inflight(self):
        """done（注记）形态（夜跑台账真实写法）不算未完态——3 列表全 done → 无在飞。"""
        self._queue("2026-12-27_queue.md", [
            "# 夜队列", "| # | 工单 | status |", "|---|---|---|",
            "| F1 | 修复 | done（PR 1227-F1 · CI 四绿 · 全量 EXIT 0） |",
            "| F2 | 复跑 | done（全量 1622 · 955.042s） |",
        ])
        has_inflight, has_pending, qpath = self.mod.in_flight_queue_pending(self.tmp)
        self.assertFalse(has_inflight)
        self.assertFalse(has_pending)

    def test_three_col_and_four_col_tables_both_parsed(self):
        """3 列与 4 列代际台账同被解析（夜跑 skill 队列格式兼容）。"""
        self._queue("2026-12-27A_queue.md", [
            "# A", "| # | 工单 | status |", "|---|---|---|",
            "| X1 | 残单 | pending |",
        ])
        has_inflight, has_pending, _ = self.mod.in_flight_queue_pending(self.tmp)
        self.assertTrue(has_inflight and has_pending)
        # 4 列表
        qdir = os.path.join(self.tmp, ".planning", "stages", "night-relay")
        os.remove(os.path.join(qdir, "2026-12-27A_queue.md"))
        self._queue("2026-12-27B_queue.md", [
            "# B", "| # | 工单 | 前置依赖 | status |", "|---|---|---|---|",
            "| X2 | 残单 | — | blocked |",
        ])
        has_inflight, has_pending, _ = self.mod.in_flight_queue_pending(self.tmp)
        self.assertTrue(has_inflight and has_pending)

    def test_multi_queue_both_unfinished_fail_closed(self):
        """多队列并存且均含未完态 → ValueError 歧义（fail-closed 交会话裁决，禁自动猜测）。"""
        self._queue("2026-12-27A_queue.md", [
            "# A", "| # | 工单 | status |", "|---|---|---|",
            "| X1 | 残单 | pending |",
        ])
        self._queue("2026-12-27B_queue.md", [
            "# B", "| # | 工单 | status |", "|---|---|---|",
            "| X2 | 残单 | pending |",
        ])
        with self.assertRaises(ValueError):
            self.mod.in_flight_queue_pending(self.tmp)

    def test_explicit_queue_path_overrides_ambiguity(self):
        """歧义场景会话显式裁决（queue_path 覆盖）→ 按指定队列判定（手册 2.1.G 会话裁决载体）。"""
        self._queue("2026-12-27A_queue.md", [
            "# A", "| # | 工单 | status |", "|---|---|---|",
            "| X1 | 残单 | pending |",
        ])
        bpath = self._queue("2026-12-27B_queue.md", [
            "# B", "| # | 工单 | status |", "|---|---|---|",
            "| X2 | 残单 | pending |",
        ])
        # 自动解析 → 歧义
        with self.assertRaises(ValueError):
            self.mod.in_flight_queue_pending(self.tmp)
        # 显式裁决 B → 按 B 判定
        has_inflight, has_pending, qpath = self.mod.in_flight_queue_pending(
            self.tmp, queue_path=bpath)
        self.assertTrue(has_inflight and has_pending)
        self.assertEqual(os.path.basename(qpath), "2026-12-27B_queue.md")

    def test_append_explicit_queue_path_writes_target(self):
        """append 显式队列路径 → 追加写入裁决目标（歧义场景对接真实在飞队列）。"""
        self.mod2 = _load("dso_gate_qp2", GATE)
        tmp2 = tempfile.mkdtemp(prefix="dso-qp2-")
        try:
            os.makedirs(os.path.join(tmp2, ".planning", "stages", "night-relay"))
            os.makedirs(os.path.join(tmp2, ".workbuddy"))
            os.makedirs(os.path.join(tmp2, ".planning", "documents"))
            with io.open(os.path.join(tmp2, ".planning", "documents",
                                      "night-relay-ops.md"), "w", encoding="utf-8") as f:
                f.write("版本：v2.7 | 测试手册头")
            legacy = os.path.join(tmp2, ".planning", "stages", "night-relay", "2026-12-26E_queue.md")
            with io.open(legacy, "w", encoding="utf-8") as f:
                f.write("# 历史队列\n| # | 工单 | status |\n|---|---|---|\n"
                        "| E4 | 旧单 | blocked（注记：已恢复 done） |\n")
            target = os.path.join(tmp2, ".planning", "stages", "night-relay", "2026-12-27CDE_queue.md")
            with io.open(target, "w", encoding="utf-8") as f:
                f.write("# 在飞队列\n| # | 工单 | 前置依赖 | status |\n|---|---|---|---|\n"
                        "| D-02 | 残单 | D-01 | pending |\n\n## 工单明细\n\n1. D-02: 残单\n")
            self._orig_g1, self._orig_g3 = self.mod2.g1_current_state, self.mod2.g3_tree_clean
            self.mod2.g1_current_state = lambda repo, allow_feature_branch=False: \
                (True, "G1 PASS(test)")
            self.mod2.g3_tree_clean = lambda repo, allow_feature_branch=False: \
                (True, "G3 PASS(test)")
            pf = os.path.join(tmp2, "fake_preflight.py")
            with io.open(pf, "w", encoding="utf-8") as f:
                f.write("import sys; sys.exit(0)\n")
            try:
                result = self.mod2.run_handoff(
                    repo=tmp2, mode="append",
                    residuals=[{"ticket": "E-01", "status": "pending", "reason": "r"}],
                    trigger="T3 显式指令", preflight_path=pf,
                    queue_path=target,
                    session_ctx={"background_tasks": []})
                self.assertTrue(result["ok"], json.dumps(result["gates"], ensure_ascii=False))
                self.assertEqual(result["queue_written"], target)
                with io.open(target, "r", encoding="utf-8") as f:
                    after = f.read()
                self.assertIn("E-01", after)
                with io.open(legacy, "r", encoding="utf-8") as f:
                    self.assertNotIn("E-01", f.read(), "非裁决目标队列禁被写入")
            finally:
                self.mod2.g1_current_state, self.mod2.g3_tree_clean = \
                    self._orig_g1, self._orig_g3
        finally:
            shutil.rmtree(tmp2, ignore_errors=True)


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

    def test_gate_has_inflight_predicate_and_append_mode(self):
        """缺口①②载体在位：in_flight_queue_pending 谓词 + append 分支 + CLI mode 选项。"""
        with io.open(GATE, "r", encoding="utf-8") as f:
            src = f.read()
        self.assertIn("def in_flight_queue_pending", src)
        self.assertIn('"append"', src)
        self.assertIn("--mode", src)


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


class TestDaySkillV12Contract(unittest.TestCase):
    """v1.2 对齐契约（ops-improvement-loop 闭环 4 项子集 · 白班侧）。

    ①-2 分层判据薄指针（规范出处 = SSOT chapters/00 0.4 节，禁复制原文）；
    ①-4 night_metrics 并入 day_metrics.py 单一出处（禁新立第三个指标脚本）；
    ①-4' 排障先例薄指针（P2 拍板：加，一行指向夜验决策表，禁复制行）。
    """

    def test_layered_priority_pointer_in_skill_md(self):
        with io.open(SKILL_MD, "r", encoding="utf-8") as f:
            text = f.read()
        self.assertIn("chapters/00 0.4 节", text, "缺分层判据薄指针（缺口②白班侧）")
        self.assertIn("分层判据", text)

    def test_night_metrics_pointer_in_skill_md(self):
        with io.open(SKILL_MD, "r", encoding="utf-8") as f:
            text = f.read()
        self.assertIn("night_metrics", text, "缺夜间 L1 指标口径指针（缺口④）")

    def test_residual_precedent_pointer_line(self):
        """P2 拍板（2026-12-27 确认含默认推荐口径）：加排障先例指针行。"""
        with io.open(SKILL_MD, "r", encoding="utf-8") as f:
            text = f.read()
        self.assertIn("night-relay-ops", text)
        self.assertIn("排障先例", text)

    def test_night_metrics_in_day_metrics_module(self):
        """night_metrics 必须在 day_metrics.py（单一出处，禁新脚本）。"""
        self.assertTrue(os.path.isfile(METRICS))
        with io.open(METRICS, "r", encoding="utf-8") as f:
            src = f.read()
        self.assertIn("def night_metrics", src)
        self.assertNotIn("night_metrics.py", src.replace("day_metrics.py", ""),
                         "禁新立独立指标脚本")

    def test_version_bump_12(self):
        with io.open(SKILL_MD, "r", encoding="utf-8") as f:
            text = f.read()
        self.assertIn('version: "1.4"', text)  # 版本断言随 bump 同步演进（V16 先例）

    def test_validate_exit_zero_with_v12(self):
        out = subprocess.run(
            [_host_python(), VALIDATE],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=60,
        )
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)

    def test_night_metrics_heartbeat_signal_counts(self):
        """真实心跳先例形态（12-25/12-26/12-27 实录行抽样重构）。"""
        mod = _load("dso_nm", METRICS)
        tmp = tempfile.mkdtemp(prefix="dso-nm-")
        try:
            os.makedirs(os.path.join(tmp, ".planning"))
            os.makedirs(os.path.join(tmp, ".workbuddy"))
            p = os.path.join(tmp, ".planning", "execution_log.jsonl")
            with io.open(p, "w", encoding="utf-8") as f:
                f.write(json.dumps({"ts": "2026-12-27T03:00:00+08:00",
                                    "event": "workorder_start", "ticket": "C-03"}) + "\n")
            hb = os.path.join(tmp, ".workbuddy", "night-relay-heartbeat.log")
            with io.open(hb, "w", encoding="utf-8") as f:
                f.write("2026-12-27T03:07:20+08:00 | relay-030644 | trigger=recurring-0306 "
                        "yield-mutex: lock held by relay-013631 (mtime 02:38:30, age 28.8min) | exiting\n")
                f.write("2026-12-27T04:43:03 takeover-stale-lock relay-044228 "
                        "(prev holder age 124.0min > 90min) first_pending=none\n")
            m = mod.night_metrics(tmp)
            self.assertEqual(m["heartbeat"]["yield_mutex"], 1)
            self.assertEqual(m["heartbeat"]["takeover_stale_lock"], 1)
            self.assertEqual(m["ledger"]["workorder_start"], 1)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class TestDaySkillV13Contract(unittest.TestCase):
    """v1.3 对齐契约（决策 188 方向 · 会话与后台任务清算 / 手册 v2.9 2.8 节联动）。

    12-29 实录归因（用户问询「夜→日交接时另外的会话不能正常结束」）：
    ①执行层收口协议只定义逻辑退出，无物理清算步；②会话内后台任务
    （watcher ut5f0J 实录）挂靠拖长会话寿命且无自检闸；③会话清算无主
    （追踪器只读 / 部署层职责无清算项）。白班侧沉淀 = 交接六检 → 七检
    （G7 后台任务清算自检），载体 = handoff_gate.g7_background_cleanup。
    """

    def test_skill_md_version_13_and_g7_row(self):
        with io.open(SKILL_MD, "r", encoding="utf-8") as f:
            text = f.read()
        self.assertIn('version: "1.4"', text, "frontmatter 版本须为 1.3")
        self.assertIn("G7", text, "SKILL.md 缺 G7 后台任务清算自检行")
        self.assertIn("后台任务", text)

    def test_gate_has_g7_function_and_registered(self):
        with io.open(GATE, "r", encoding="utf-8") as f:
            src = f.read()
        self.assertIn("def g7_background_cleanup", src, "handoff_gate 缺 G7 载体函数")
        self.assertIn('"G7"', src, "G7 未注册进 GATE_ORDER")

    def test_g7_pass_on_clean_registry(self):
        """无未处置后台任务声明 → PASS。"""
        mod = _load("dso_g7a", GATE)
        ok, msg = mod.g7_background_cleanup({"background_tasks": []})
        self.assertTrue(ok, msg)
        self.assertIn("G7 PASS", msg)

    def test_g7_blocks_on_undisposed_watcher(self):
        """未处置 watcher → FAIL 且报出任务标识（旧错必失败：ut5f0J 实录形态）。"""
        mod = _load("dso_g7b", GATE)
        tasks = [{"id": "ut5f0J", "kind": "watcher",
                  "description": "D-03 PR open->MERGED 60s 轮询"}]
        ok, msg = mod.g7_background_cleanup({"background_tasks": tasks})
        self.assertFalse(ok, "未处置后台任务必须拦（旧错必失败）")
        self.assertIn("G7 FAIL", msg)
        self.assertIn("ut5f0J", msg)

    def test_g7_pass_when_all_disposed(self):
        """全部任务带处置记录（stopped/keep_with_reason）→ PASS 且留观项须带理由。"""
        mod = _load("dso_g7c", GATE)
        tasks = [
            {"id": "t1", "kind": "watcher", "disposition": "stopped"},
            {"id": "t2", "kind": "watcher", "disposition": "keep_with_reason",
             "reason": "只读观察者零写面，留观至收口"},
        ]
        ok, msg = mod.g7_background_cleanup({"background_tasks": tasks})
        self.assertTrue(ok, msg)
        self.assertIn("t2", msg, "留观项必须在 PASS 消息中留痕")

    def test_g7_keep_with_reason_requires_reason(self):
        """keep_with_reason 缺理由 → FAIL（禁静默滞留）。"""
        mod = _load("dso_g7d", GATE)
        tasks = [{"id": "t3", "kind": "watcher", "disposition": "keep_with_reason"}]
        ok, msg = mod.g7_background_cleanup({"background_tasks": tasks})
        self.assertFalse(ok)
        self.assertIn("理由", msg)

    def test_g7_fail_closed_on_corrupt_input(self):
        """输入损坏（非 dict / tasks 非 list / 任务缺 id）→ fail-closed 拒。"""
        mod = _load("dso_g7e", GATE)
        ok, msg = mod.g7_background_cleanup(None)
        self.assertFalse(ok)
        self.assertIn("G7 FAIL", msg)
        ok, msg = mod.g7_background_cleanup({"background_tasks": "not-a-list"})
        self.assertFalse(ok)
        ok, msg = mod.g7_background_cleanup({"background_tasks": [{"kind": "watcher"}]})
        self.assertFalse(ok, "缺 id 任务 fail-closed")

    def test_g7_wired_into_run_handoff(self):
        """G7 必须接入 run_handoff 主链（调用点在 G6 调用之后、ok 判定之前）。"""
        with io.open(GATE, "r", encoding="utf-8") as f:
            src = f.read()
        g6_call = src.find("g6_anchor_version(repo)")
        g7_call = src.find("g7_background_cleanup(session_ctx)")
        self.assertGreater(g6_call, 0, "run_handoff 缺 G6 调用")
        self.assertGreater(g7_call, g6_call, "G7 调用必须在 G6 调用之后")

    def test_validate_checks_g7(self):
        """validate_skill.py 必须校验 G7（缺函数即 FAIL）。"""
        with io.open(VALIDATE, "r", encoding="utf-8") as f:
            src = f.read()
        self.assertIn("g7_background_cleanup", src)

    def test_wake_words_entry_bumped_13(self):
        """wake-words 入口版本联动（1.2 → 1.3）。"""
        ww = os.path.join(REPO, "docs", "agents", "prompts", "wake-words",
                          "day-shift-ops.md")
        self.assertTrue(os.path.isfile(ww))
        with io.open(ww, "r", encoding="utf-8") as f:
            text = f.read()
        self.assertIn('skill_version: "1.4"', text)

    def test_manual_v29_has_session_cleanup_section(self):
        """手册 v2.9 2.8 节（夜侧恒量）在位——白班 G7 的对偶出处。"""
        with io.open(MANUAL, "r", encoding="utf-8") as f:
            text = f.read()
        self.assertIn("v2.9", text)
        self.assertIn("会话与后台任务清算", text)


if __name__ == "__main__":
    unittest.main()
