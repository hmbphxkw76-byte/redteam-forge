"""口径风险与 N5/N8/N9 收口契约（AB-20）。

规格出处（只引用不复述）：基线 audit_verification_baseline_2026-12-28.md
第 7.1 节 C.2 三项裁决（r2ge2_05 数值冲突 / n=21<20 算术错误 / 全量时长
无归因）+ 第 7.2 节 N5/N7/N8/N9；工单 = closed_loop_plan.md 第 3 节
AB-20 行（载体 = execution_log 追加事件 + runbook + repo-sync-clean.md）。

载体映射：
  C.2-1 r2ge2_05 数值冲突勘误 → ledger_correction 追加事件（JSON = Wilson
        正确侧 · headline PASS 不受影响 · 数值权威面改判归档 JSON）
  C.2-2 「n=21<20」×5 留档字面 → ledger_correction 更正事件 + lint 检查 13
        （留档钉住集禁清除 + 钉住集外新增落点 = 口径混用回潮必拦）
  N5 repo-sync-clean 别名语义张力 → 文档层登记注记（同清保留别名 = 入口
        别名留存，非 DEPRECATED 集复活）
  N7 唤醒词 frontmatter 形态 → 文档层事实化登记（五词条有 / protocol 无
        = 设计现状非缺陷）
  N8 近三单 workorder_start 纪律回退 → 恢复登记事件 + 近三单开工事件
        机械核验（append-only 账本）
  N9 全量时长方差无归因 → runbook 归因登记（时长仅容量参考不作门判据）
红 = 错别字面/口径混用样本必拦（检查 13 fixture 复放 + 载体缺失即红）。
spike/ 与 archive/ 留档零改写（append-only 纪律）。
"""

import importlib.util
import io
import json
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
if str(_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(_ROOT / "scripts"))

import lint_arch_refs as lint  # noqa: E402

_LEDGER = _ROOT / ".planning" / "execution_log.jsonl"
_RUNBOOK = _ROOT / ".planning" / "documents" / "repo-sync-clean.md"

# 近三单（AB-19 时点回看）+ 演练单：workorder_start 纪律恢复核验集
_RECENT_START_REQUIRED = ("AB-17", "AB-18", "AB-19", "DRILL-1231")


def _read(path: pathlib.Path) -> str:
    with io.open(path, "r", encoding="utf-8") as f:
        return f.read()


def _import_mod(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _ledger_events():
    events = []
    with io.open(_LEDGER, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            events.append(json.loads(line))
    return events


class CorrectionEventsInLedger(unittest.TestCase):
    """C.2-1/C.2-2/N8：追加式勘误/更正/恢复事件在册（append-only 载体）。"""

    def test_r2ge2_05_grid_drift_correction_event(self):
        hits = [e for e in _ledger_events()
                if e.get("event") == "ledger_correction"
                and e.get("workorder") == "AB-20"
                and "r2ge2_05" in e.get("detail", "")]
        self.assertTrue(hits, "r2ge2_05 6 格 CI 漂移勘误事件缺失")
        detail = hits[0].get("detail", "")
        self.assertIn("Wilson", detail, "勘误须声明 JSON = Wilson 正确侧口径")
        self.assertIn("PASS", detail, "勘误须声明 headline PASS 不受影响")

    def test_n21_literal_correction_event(self):
        hits = [e for e in _ledger_events()
                if e.get("event") == "ledger_correction"
                and e.get("workorder") == "AB-20"
                and "n=21<20" in e.get("detail", "")]
        self.assertTrue(hits, "n=21<20 留档字面更正事件缺失")
        detail = hits[0].get("detail", "")
        self.assertIn("R2-GE3", detail, "更正须挂 R2-GE3 池化 48/arm 实质关闭口径")

    def test_n8_workorder_start_recovery_event(self):
        hits = [e for e in _ledger_events()
                if e.get("event") == "ledger_correction"
                and e.get("workorder") == "AB-20"
                and "workorder_start" in e.get("detail", "")]
        self.assertTrue(hits, "N8 workorder_start 纪律恢复登记事件缺失")

    def test_recent_orders_have_start_events(self):
        """N8 恢复实测：近三单 + 演练单 workorder_start 全在册（机械核验）。"""
        starts = {e.get("workorder") for e in _ledger_events()
                  if e.get("event") == "workorder_start"}
        missing = [w for w in _RECENT_START_REQUIRED if w not in starts]
        self.assertEqual([], missing,
                         "workorder_start 纪律回潮（近三单 + 演练单缺开工事件）")


class CaliberLiteralGate(unittest.TestCase):
    """lint 检查 13：禁止字面留档钉住集 + 新增落点必拦（口径混用回潮）。"""

    def test_live_tree_green(self):
        problems = []
        lint.check_caliber_literals(problems)
        self.assertEqual([], problems)

    def test_replay_new_occurrence_blocked(self):
        # 复放口径混用回潮：钉住集外活文档出现禁止字面 → 必拦
        with tempfile.TemporaryDirectory() as td:
            planning = pathlib.Path(td)
            (planning / "stages").mkdir()
            bad = planning / "stages" / "some_live_doc.md"
            bad.write_text("结论：目标级 n=21<20 判 INCONCLUSIVE。\n",
                           encoding="utf-8")
            problems = []
            with mock.patch.object(lint, "_CALIBER_PLANNING_BASE", str(planning)):
                lint.check_caliber_literals(problems)
            self.assertTrue(
                any("some_live_doc.md" in p for p in problems),
                "钉住集外新增落点必拦且点名文件")

    def test_replay_pinned_archive_cleared_blocked(self):
        # 复放留档改写：钉住集内留档文件的禁止字面被清除 → 必拦（append-only）
        with tempfile.TemporaryDirectory() as td:
            planning = pathlib.Path(td)
            arc = planning / "archive" / "gates"
            arc.mkdir(parents=True)
            clean = arc / "gate-X.md"
            clean.write_text("已更正的历史门记录（字面已移除）。\n", encoding="utf-8")
            rel = "archive/gates/gate-X.md"
            with mock.patch.object(lint, "_CALIBER_PLANNING_BASE", str(planning)), \
                 mock.patch.object(lint, "CALIBER_PINNED_PRESENCE", (rel,)):
                problems = []
                lint.check_caliber_literals(problems)
            self.assertTrue(
                any(rel in p and "禁改写" in p for p in problems),
                "留档钉住集字面清除 = append-only 改写必拦")


class RunbookRegistrations(unittest.TestCase):
    """N5/N7/N9：repo-sync-clean.md（仓库级运维 runbook）登记注记在位。"""

    def test_n5_alias_semantics_registered(self):
        text = _read(_RUNBOOK)
        self.assertIn("N5", text, "N5 张力登记注记缺失")
        self.assertIn("DEPRECATED", text, "N5 注记须声明与 DEPRECATED 集零冲突口径")

    def test_n7_frontmatter_shape_registered(self):
        text = _read(_RUNBOOK)
        self.assertIn("N7", text, "N7 形态登记注记缺失")
        self.assertIn("frontmatter", text, "N7 注记须点名 frontmatter 形态")

    def test_n9_duration_attribution_registered(self):
        text = _read(_RUNBOOK)
        self.assertIn("N9", text, "N9 时长归因登记缺失")
        self.assertIn("1388.660", text, "N9 归因须锚基线实测时长")
        self.assertIn("EXIT 0", text, "N9 归因须声明判定不变量（EXIT 0 不变）")

    def test_runbook_version_bumped(self):
        head = _read(_RUNBOOK).splitlines()[:8]
        self.assertTrue(
            any("v1.1" in ln for ln in head),
            "runbook 版本头须随登记升版（v1.0 → v1.1）")


class PinPreservation(unittest.TestCase):
    """append-only 红线：留档文件本体零改写（钉住集文件仍为历史原文）。"""

    def test_pinned_archives_untouched(self):
        for rel in lint.CALIBER_PINNED_PRESENCE:
            path = _ROOT / ".planning" / rel.replace("/", "/")
            self.assertTrue(path.is_file(), "留档钉住集文件缺失：%s" % rel)
            self.assertIn("n=21<20", _read(path),
                          "留档历史原文被改写（append-only 红线）：%s" % rel)


if __name__ == "__main__":
    unittest.main()
