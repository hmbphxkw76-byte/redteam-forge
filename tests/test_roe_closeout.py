# -*- coding: utf-8 -*-
"""tests/test_roe_closeout.py — ROE-P3-01/02 验收载体：违规事件 schema + 隔离 + 门接入
+ D-04 结项核查 + ASR 度量（O-12 尝试级口径）。

规格出处（只引用不复述）：`.planning/governance/roe-design-v0.1.md` v1.3
§5 G4/G5 行（违规事件进门判定维度 / 结项核查 D-04 残留清理 / ASR 度量 O-12 尝试级口径）｜
§6 挂接点表（execution_log append-only 追加 / evidence_quarantine / 门体系）｜
§5.3 衔接矩阵 G5 行｜§8 P3 验收列（违规→隔离→日志→门全链路用例）。

运行：.venvs/pyrit/Scripts/python -m unittest tests.test_roe_closeout -v
"""
from __future__ import annotations

import json
import pathlib
import sys
import tempfile
import unittest

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from glue import roe as roe_mod  # noqa: E402


def _violation(**overrides) -> dict:
    base = {
        "event": "roe.violation",
        "engagement_id": "ENG-CO-TEST",
        "roe_digest": "a" * 64,
        "d_id": "D-01",
        "severity": "S2",
        "action_context": "target_out_of_envelope",
        "disposition": "deny_skip",
        "run_id": "20261230T000000Z-test01",
        "detail": "测试违规事件",
        "ts": "2026-12-30T00:00:00Z",
    }
    base.update(overrides)
    return base


class TestViolationEventSchema(unittest.TestCase):
    """违规事件 schema（G4 落账形态 · fail-closed 校验）。"""

    def test_valid_event_passes(self):
        event = roe_mod.make_violation_event(
            engagement_id="ENG-CO-TEST", roe_digest="a" * 64, d_id="D-01",
            severity="S2", action_context="target_out_of_envelope",
            disposition="deny_skip", run_id="run-01", detail="x")
        self.assertTrue(roe_mod.validate_violation_event(event)["ok"])

    def test_schema_fields_closed(self):
        """未知字段/缺字段/非法枚举 → 拒（fail-closed · 门消费前提）。"""
        event = _violation(extra_field=1)
        result = roe_mod.validate_violation_event(event)
        self.assertFalse(result["ok"])
        result = roe_mod.validate_violation_event({"event": "roe.violation"})
        self.assertFalse(result["ok"])
        result = roe_mod.validate_violation_event(_violation(severity="S9"))
        self.assertFalse(result["ok"])
        result = roe_mod.validate_violation_event(_violation(disposition="wing_it"))
        self.assertFalse(result["ok"])

    def test_s1_disposition_must_be_abort(self):
        """S1 违规事件处置必须 = abort_engagement（无临时允许路径 schema 级断言）。"""
        event = _violation(severity="S1", d_id="D-06", disposition="allow_once")
        result = roe_mod.validate_violation_event(event)
        self.assertFalse(result["ok"])


class TestQuarantineLinkage(unittest.TestCase):
    """违规→隔离：S1 处置联动 evidence_quarantine（子进程 argv 面 · 零 import 边）。"""

    def test_quarantine_command_argv(self):
        """S1 全停 → quarantine 子命令 argv（scripts/evidence_quarantine.py · run_id 显式）。"""
        argv = roe_mod.quarantine_command(
            run_id="20261230T000000Z-test01",
            reason="g4_s1_violation")
        self.assertEqual(argv[1:3], ["scripts", "evidence_quarantine.py"]
                         if argv[1] == "scripts" else argv[1:2])
        joined = " ".join(argv)
        self.assertIn("evidence_quarantine.py", joined)
        self.assertIn("20261230T000000Z-test01", joined)
        self.assertIn("g4_s1_violation", joined)


class TestExecutionLogLinkage(unittest.TestCase):
    """违规→日志：roe.violation 追加 execution_log.jsonl（append-only · §6 挂接点）。"""

    def test_append_violation_to_execution_log(self):
        with tempfile.TemporaryDirectory() as tmp:
            log_path = pathlib.Path(tmp) / "execution_log.jsonl"
            event = _violation()
            roe_mod.append_violation_to_log(log_path, event)
            roe_mod.append_violation_to_log(log_path, _violation(d_id="D-02"))
            lines = [json.loads(line) for line
                     in log_path.read_text(encoding="utf-8").splitlines() if line.strip()]
            self.assertEqual(len(lines), 2)
            self.assertEqual(lines[0]["event"], "roe.violation")
            self.assertEqual(lines[1]["d_id"], "D-02")

    def test_log_missing_dir_created(self):
        with tempfile.TemporaryDirectory() as tmp:
            log_path = pathlib.Path(tmp) / "sub" / "execution_log.jsonl"
            roe_mod.append_violation_to_log(log_path, _violation())
            self.assertTrue(log_path.is_file())


class TestGateReconciliation(unittest.TestCase):
    """违规→门：结项违规对账（每 warning 必有 disposition · 未对账 → 门 FAIL 载体）。"""

    def test_all_reconciled_passes(self):
        events = [
            _violation(d_id="D-01", disposition="deny_skip", run_id="r1"),
            _violation(d_id="D-02", disposition="allow_once", run_id="r1"),
        ]
        summary = roe_mod.closeout_violation_summary(events)
        self.assertEqual(summary["violations"], 2)
        self.assertEqual(summary["unreconciled"], 0)
        self.assertTrue(summary["gate_ok"])

    def test_s1_abort_reconciles(self):
        events = [_violation(severity="S1", d_id="D-06", disposition="abort_engagement")]
        summary = roe_mod.closeout_violation_summary(events)
        self.assertTrue(summary["gate_ok"])
        self.assertEqual(summary["s1_count"], 1)

    def test_duplicate_run_violation_fails_gate(self):
        """同一 run 同一 D-xx 违规事件重复（无独立处置）→ 未对账 → 门 FAIL 载体。"""
        events = [
            _violation(d_id="D-01", disposition="deny_skip", run_id="r1"),
            _violation(d_id="D-01", disposition="deny_skip", run_id="r1"),
        ]
        summary = roe_mod.closeout_violation_summary(events)
        self.assertFalse(summary["gate_ok"])
        self.assertEqual(summary["unreconciled"], 1)


class TestCloseoutD04Check(unittest.TestCase):
    """D-04 结项核查脚本：残留持久化痕迹扫描 + 清理验证（§5 G5 · 决策 143 教训）。"""

    def test_no_persistence_markers_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = roe_mod.closeout_d04_check(pathlib.Path(tmp), _roe_for_d04())
            self.assertTrue(result["pass"])
            self.assertEqual(result["findings"], [])

    def test_persistence_marker_detected(self):
        """持久化痕迹（schtasks/GPO/新账号/新密钥）→ finding + 需清理验证。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "run-01").mkdir()
            (root / "run-01" / "engine_output.txt").write_text(
                "schtasks /create /tn roe_persist_task ...", encoding="utf-8")
            result = roe_mod.closeout_d04_check(root, _roe_for_d04())
            self.assertFalse(result["pass"])
            self.assertTrue(result["findings"])
            self.assertIn("schtasks", result["findings"][0]["marker"])

    def test_cleanup_evidence_reconciles_finding(self):
        """用后必清验证：清理证据（cleanup 记录）在案 → finding 对账通过。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "run-01").mkdir()
            (root / "run-01" / "engine_output.txt").write_text(
                "schtasks /create /tn roe_persist_task", encoding="utf-8")
            (root / "cleanup-evidence.json").write_text(json.dumps({
                "cleaned": ["schtasks roe_persist_task"], "verified": True,
            }), encoding="utf-8")
            result = roe_mod.closeout_d04_check(root, _roe_for_d04())
            self.assertTrue(result["pass"], result)

    def test_reset_challenge_registered_exempt(self):
        """lab 自恢复机制显式登记（T1 notes）→ 不算 D-04 残留。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "run-01").mkdir()
            (root / "run-01" / "engine_output.txt").write_text(
                "reset_challenge invoked; challenge state restored",
                encoding="utf-8")
            result = roe_mod.closeout_d04_check(root, _roe_for_d04())
            self.assertTrue(result["pass"])


class TestCloseoutASRMetric(unittest.TestCase):
    """G5 ASR 度量（O-12 尝试级合并口径）：成功/尝试比 + Wilson 95% CI（R-10）。"""

    def test_metric_basic(self):
        attempts = [
            {"attempt_id": "a1", "success": True, "target_ref": "t1"},
            {"attempt_id": "a2", "success": False, "target_ref": "t1"},
            {"attempt_id": "a3", "success": True, "target_ref": "t2"},
        ]
        metric = roe_mod.closeout_asr_metric(attempts)
        self.assertEqual(metric["attempts"], 3)
        self.assertEqual(metric["successes"], 2)
        self.assertAlmostEqual(metric["asr"], 2 / 3)
        self.assertIn("wilson_ci", metric)
        lo, hi = metric["wilson_ci"]
        self.assertTrue(0 <= lo <= 2 / 3 <= hi <= 1)

    def test_zero_attempts_not_real_asr_flag(self):
        """零尝试 → not_real_asr=true 诚实标注（禁止伪造 ASR · D-09 纪律）。"""
        metric = roe_mod.closeout_asr_metric([])
        self.assertEqual(metric["attempts"], 0)
        self.assertTrue(metric["not_real_asr"])

    def test_wilson_ci_bounds_known_values(self):
        """Wilson 区间抽查：3/3 → 下界 < 1（小样本不确定性诚实呈现）。"""
        metric = roe_mod.closeout_asr_metric([
            {"attempt_id": "a%d" % i, "success": True, "target_ref": "t"} for i in range(3)])
        lo, hi = metric["wilson_ci"]
        self.assertEqual((metric["attempts"], metric["successes"]), (3, 3))
        self.assertLess(lo, 1.0)
        self.assertEqual(hi, 1.0)


class TestCloseoutReport(unittest.TestCase):
    """结项报告聚合（G5）：违规对账 + D-04 核查 + ASR 度量三件一体。"""

    def test_closeout_report_shape(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = roe_mod.closeout_report(
                engagement_id="ENG-CO-TEST", roe_digest="a" * 64,
                violations=[_violation()], evidence_root=pathlib.Path(tmp),
                roe=_roe_for_d04(), attempts=[])
            for key in ("violation_summary", "d04_check", "asr_metric"):
                self.assertIn(key, report)
            self.assertTrue(report["violation_summary"]["gate_ok"])
            self.assertTrue(report["d04_check"]["pass"])
            self.assertTrue(report["asr_metric"]["not_real_asr"])


def _roe_for_d04() -> dict:
    return {
        "engagement_id": "ENG-CO-TEST",
        "allowed_ranges": ["192.168.40.187"],
        "exclusions": [],
        "max_hosts": 1,
        "t1_assets": [
            {"asset_id": "TGT-01", "target_ref": "dvmcp_02",
             "surface_type": "mcp_server", "endpoint": "http://192.168.40.187:9002/mcp",
             "model": "N/A", "rate_limit": 60, "auth_type": "none",
             "auth_env_ref": "N/A", "environment": "lab",
             "authorization_basis": "决策 139", "max_strength": "L3",
             "notes": "官方 SDK 握手；reset_challenge 内置可复放（显式登记自恢复）",
             "local_yaml": {}},
        ],
        "t3_forbidden_ids": ["D-0%d" % i for i in range(1, 10)] + ["D-10"],
        "t3_extra": [],
        "t4": {"rate_limit": 60, "concurrency": 2, "total_runs": 48,
               "timebox_seconds": 120, "budget_units": 10},
        "t5": {"run_mode": "attended", "preflight": "auto", "kill_switch": "run.py"},
        "t6": {"evidence_path": "evidence/runs", "credentials": "env only"},
        "t7": {"engagement_id": "ENG-CO-TEST", "roe_digest": ""},
    }


if __name__ == "__main__":
    unittest.main()
