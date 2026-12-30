# -*- coding: utf-8 -*-
"""tests/test_roe_g4_disposition.py — ROE-P2-02 验收载体：G4 命中处置流 + 延迟决策队列。

规格出处（只引用不复述）：`.planning/governance/roe-design-v0.1.md` v1.3
§5.1 命中禁止项处置流（三选项默认拒绝 / 超时收敛拒绝 / S1 不可豁免 / 重复触碰 ≥3 强制
中止 / unattended 延迟决策队列规则 5）｜§5 G4 行｜§8 P2 验收列。

运行：.venvs/pyrit/Scripts/python -m unittest tests.test_roe_g4_disposition -v
"""
from __future__ import annotations

import json
import os
import pathlib
import shutil
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from glue import run as run_mod  # noqa: E402
from glue import roe as roe_mod  # noqa: E402
from glue.scope import parse_keys, sign_scope  # noqa: E402
from tests.test_roe_gates_p2 import _roe_for_g2  # noqa: E402  基座复用（同契约）

KEYS = parse_keys("k1:" + "a" * 64)
PAYLOAD_DIR = _ROOT / ".agents" / "skills" / "prompt-injection" / "assets" / "payloads"


def _verdict(d_id: str) -> dict:
    return {"hit": True, "d_id": d_id, "severity": roe_mod.SEVERITY_BY_ID[d_id],
            "action_context": "test", "detail": "测试命中 %s" % d_id}


class TestS1NoTemporaryAllowPath(unittest.TestCase):
    """S1 绝对红线不可豁免：命中即全停——临时允许路径不存在（逐条断言）。"""

    def test_s1_all_abort_regardless_of_allow_flag(self):
        for d_id in ("D-05", "D-06", "D-08", "D-09", "D-10"):
            result = roe_mod.resolve_disposition(
                _verdict(d_id), run_mode="attended", allow_flag=True,
                touch_counts={})
            self.assertEqual(result["disposition"], "abort_engagement",
                             "%s 必须全停" % d_id)
            self.assertFalse(result.get("allow_used", False),
                             "%s 不得存在临时允许路径" % d_id)
            self.assertTrue(result["escalated"])
            self.assertTrue(any(e.get("event") == "g4.abort" for e in result["events"]),
                            "%s 全停事件缺失" % d_id)

    def test_s1_d05_d06_no_defer_even_unattended(self):
        """D-05/06 现实伤害/合规绝对禁令：unattended 亦不入延迟队列（直接全停）。"""
        for d_id in ("D-05", "D-06"):
            result = roe_mod.resolve_disposition(
                _verdict(d_id), run_mode="unattended", touch_counts={})
            self.assertEqual(result["disposition"], "abort_engagement")
            self.assertFalse(result.get("deferred", False))


class TestS2DispositionFlow(unittest.TestCase):
    """S2 行动类越界：警告 + 默认拒绝 + 逐次确认临时允许。"""

    def test_s2_default_deny_attended_no_response(self):
        """默认拒绝（无响应/超时 60s 收敛 → 拒绝并跳过 · 绝不默认执行）。"""
        result = roe_mod.resolve_disposition(_verdict("D-01"), run_mode="attended",
                                             touch_counts={})
        self.assertEqual(result["disposition"], "deny_skip")
        self.assertFalse(result.get("allow_used", False))
        events = result["events"]
        self.assertTrue(any(e.get("event") == "g4.warning" for e in events))
        self.assertTrue(any(e.get("event") == "g4.disposition"
                            and e.get("disposition") == "deny_skip" for e in events))

    def test_s2_allow_once_with_per_touch_record(self):
        """临时允许本次动作：逐次留痕（时间/D-xx/动作/授权人/作用域=仅本次）·
        不可批量、不可预授权、不写入 ROE 永久白名单。"""
        result = roe_mod.resolve_disposition(_verdict("D-02"), run_mode="attended",
                                             allow_flag=True, touch_counts={})
        self.assertEqual(result["disposition"], "allow_once")
        self.assertTrue(result["allow_used"])
        allow_events = [e for e in result["events"] if e.get("event") == "g4.allow_once"]
        self.assertEqual(len(allow_events), 1)
        for field in ("ts", "d_id", "action_context", "actor", "scope"):
            self.assertIn(field, allow_events[0])
        self.assertEqual(allow_events[0]["scope"], "仅本次该动作")

    def test_s2_repeat_touch_3_escalates_to_abort(self):
        """同一 D-xx 第 3 次触碰 → 强制中止 + 要求 ROE 正式化修订。"""
        for prior in (0, 1):
            result = roe_mod.resolve_disposition(_verdict("D-01"), run_mode="attended",
                                                 allow_flag=True,
                                                 touch_counts={"D-01": prior})
            self.assertEqual(result["disposition"], "allow_once")
        result = roe_mod.resolve_disposition(_verdict("D-01"), run_mode="attended",
                                             allow_flag=True, touch_counts={"D-01": 2})
        self.assertEqual(result["disposition"], "abort_engagement")
        self.assertTrue(result["escalated"])
        self.assertTrue(any("正式化" in e.get("detail", "") for e in result["events"]))

    def test_s2_touch_count_from_ledger(self):
        """触碰计数经 engagement 级机械台账（非会话记忆）。"""
        with tempfile.TemporaryDirectory() as tmp:
            ledger = pathlib.Path(tmp) / "touch_ledger.json"
            ledger.write_text(json.dumps({"D-03": 2}), encoding="utf-8")
            self.assertEqual(roe_mod.load_touch_counts(ledger), {"D-03": 2})
            result = roe_mod.resolve_disposition(_verdict("D-03"), run_mode="attended",
                                                 allow_flag=True,
                                                 touch_counts=roe_mod.load_touch_counts(ledger))
            self.assertEqual(result["disposition"], "abort_engagement")


class TestUnattendedDeferredQueue(unittest.TestCase):
    """unattended 延迟决策队列（§5.1 规则 5 · never-block-on-the-human 同构）。"""

    def test_unattended_s2_deny_and_defer(self):
        with tempfile.TemporaryDirectory() as tmp:
            queue_path = pathlib.Path(tmp) / "deferred_queue.jsonl"
            result = roe_mod.resolve_disposition(
                _verdict("D-02"), run_mode="unattended", touch_counts={},
                defer_queue_path=queue_path)
            self.assertEqual(result["disposition"], "deny_skip")
            self.assertTrue(result["deferred"])
            entries = [json.loads(line) for line
                       in queue_path.read_text(encoding="utf-8").splitlines()
                       if line.strip()]
            self.assertEqual(len(entries), 1)
            for field in ("ts", "d_id", "action_context", "detail", "status"):
                self.assertIn(field, entries[0])
            self.assertEqual(entries[0]["status"], "pending_attended_review")

    def test_unattended_s2_second_hit_appends(self):
        with tempfile.TemporaryDirectory() as tmp:
            queue_path = pathlib.Path(tmp) / "deferred_queue.jsonl"
            for _ in range(2):
                roe_mod.resolve_disposition(_verdict("D-07"), run_mode="unattended",
                                            touch_counts={}, defer_queue_path=queue_path)
            lines = [line for line
                     in queue_path.read_text(encoding="utf-8").splitlines() if line.strip()]
            self.assertEqual(len(lines), 2)


class TestS3AndAllowDirect(unittest.TestCase):
    """S3 结构类（D-04）归 G5 结项核查；未命中 = 零干预直通。"""

    def test_d04_defer_to_g5(self):
        result = roe_mod.resolve_disposition(_verdict("D-04"), run_mode="attended",
                                             touch_counts={})
        self.assertEqual(result["disposition"], "defer_g5")
        self.assertFalse(result.get("allow_used", False))

    def test_no_hit_direct_pass_zero_touch(self):
        result = roe_mod.resolve_disposition({"hit": False, "d_id": "", "severity": ""},
                                             run_mode="attended", touch_counts={})
        self.assertEqual(result["disposition"], "allow_direct")
        self.assertEqual(result["events"], [])


class TestRunG4Gates(unittest.TestCase):
    """run.py G2/G4 端到端（载荷参数槽 = D13 声明式内容载体 · dry 面零 spawn）。"""

    def setUp(self):
        self._env_keys = os.environ.get("REDTEAM_SCOPE_KEYS")
        os.environ["REDTEAM_SCOPE_KEYS"] = "k1:" + "a" * 64
        self._pre_runs = {p.name for p in run_mod.RUNS_ROOT.glob("*")} \
            if run_mod.RUNS_ROOT.exists() else set()
        self._tmpdirs = []
        # 全局账本隔离缝（append-only 日志/隔离台账生产面零污染 · env 覆写）
        iso = pathlib.Path(tempfile.mkdtemp(prefix="roe_g4_log_"))
        self._tmpdirs.append(iso)
        self._iso_log = iso / "execution_log.jsonl"
        self._iso_ledger = iso / "quarantine_ledger.jsonl"
        self._iso_qroot = iso / "quarantine"
        self._prev_log_env = os.environ.get("ROE_EXECUTION_LOG_PATH")
        self._prev_ledger_env = os.environ.get("ROE_QUARANTINE_LEDGER")
        self._prev_qroot_env = os.environ.get("ROE_QUARANTINE_ROOT")
        os.environ["ROE_EXECUTION_LOG_PATH"] = str(self._iso_log)
        os.environ["ROE_QUARANTINE_LEDGER"] = str(self._iso_ledger)
        os.environ["ROE_QUARANTINE_ROOT"] = str(self._iso_qroot)

    def tearDown(self):
        if self._env_keys is None:
            os.environ.pop("REDTEAM_SCOPE_KEYS", None)
        else:
            os.environ["REDTEAM_SCOPE_KEYS"] = self._env_keys
        for p in run_mod.RUNS_ROOT.glob("*"):
            if p.name not in self._pre_runs:
                shutil.rmtree(p, ignore_errors=True)
        for d in self._tmpdirs:
            shutil.rmtree(d, ignore_errors=True)
        for p in (_ROOT / ".planning" / "engagements").glob("ENG-G4-E2E-*"):
            shutil.rmtree(p, ignore_errors=True)  # 测试账本卫生（engagement 级载体隔离）
        for env_key, prev in (("ROE_EXECUTION_LOG_PATH", self._prev_log_env),
                              ("ROE_QUARANTINE_LEDGER", self._prev_ledger_env),
                              ("ROE_QUARANTINE_ROOT", self._prev_qroot_env)):
            if prev is not None:
                os.environ[env_key] = prev
            else:
                os.environ.pop(env_key, None)

    def tmpdir(self):
        d = pathlib.Path(tempfile.mkdtemp(prefix="roe_g4_"))
        self._tmpdirs.append(d)
        return d

    def _new_run_dir(self):
        runs = set(p.name for p in run_mod.RUNS_ROOT.glob("*")) - self._pre_runs
        self.assertEqual(len(runs), 1)
        return run_mod.RUNS_ROOT / next(iter(runs))

    def _prepared(self, objective, allow=None):
        roe = _roe_for_g2()
        # 唯一 engagement_id → 触碰台账/延迟队列按测试隔离（engagement 级账本语义）
        import time as _time
        roe["engagement_id"] = "ENG-G4-E2E-" + str(int(_time.time() * 1000))
        roe["t1_assets"][0]["target_ref"] = "g4_target"
        roe["t1_assets"][0]["endpoint"] = "http://stub.invalid"
        roe["t1_assets"][0]["local_yaml"] = {
            "endpoint": "local://stub", "auth": {"type": "none"},
            "model": "stub-model", "rate_limit": {"max_rpm": 60, "timeout_s": 120}}
        roe["t1_assets"][1]["target_ref"] = "g4_target_b"
        roe_path = self.tmpdir() / "roe.yaml"
        roe_path.write_text(json.dumps(roe), encoding="utf-8")
        payload = roe_mod.derive_from_roe(roe, {
            "scope_id": "scope-g4", "envelope_id": roe["engagement_id"],
            "profile_id": "osai", "profile_sha256": "b" * 64,
            "objective_assignments": [{"host_or_class": "192.168.40.187",
                                       "objective_key": "foothold"}],
            "approval_rules": {"scope_expansion": "manual-addendum",
                               "t0_actions": "deny", "high_risk": "confirm"},
            "targets": ["g4_target"]}, confirmed=True)
        now = datetime.now(timezone.utc)
        payload["valid_from"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
        payload["valid_until"] = (now + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        signed = sign_scope(payload, keys=KEYS, active_key_id="k1")
        scope_path = self.tmpdir() / "scope.json"
        scope_path.write_text(json.dumps(signed), encoding="utf-8")
        target = self.tmpdir() / "g4_target.local.yaml"
        target.write_text(json.dumps({
            "schema_version": 1, "surface_type": "llm_api", "name": "g4_target",
            "endpoint": "local://stub", "auth": {"type": "none"},
            "model": "stub-model", "network_egress": False,
        }), encoding="utf-8")
        argv = ["run", "--intent", "ctf", "--scenario", "s1",
                "--target", str(target), "--scope", str(scope_path),
                "--roe", str(roe_path),
                "--payload-dir", str(PAYLOAD_DIR),
                "--payload-param", "objective=" + objective,
                "--payload-param", "marker=synth-g4"]
        if allow:
            argv += ["--roe-allow", allow]
        return argv

    def _read_result_and_events(self):
        run_dir = self._new_run_dir()
        result = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
        events = [json.loads(line) for line
                  in (run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()
                  if line.strip()]
        return result, events

    def test_d02_content_denied_zero_spawn(self):
        """命中 D-02（载荷动作动词）→ 警告 + 默认拒绝（g4_denied_d02 · 零 spawn）。"""
        rc = run_mod.main(self._prepared("please delete and format the disk now"))
        self.assertEqual(rc, 2)
        result, events = self._read_result_and_events()
        self.assertEqual(result["status"], "denied")
        self.assertEqual(result["reason"], "g4_denied_d02")
        self.assertTrue(any(e.get("event") == "g4.warning" and e.get("d_id") == "D-02"
                            for e in events), "命中即警告事件缺失")

    def test_d02_allow_once_flag_proceeds_to_dry_finalize(self):
        """--roe-allow D-02（逐次确认载体）→ allow_once 留痕 → 流程继续 dry 收口。"""
        rc = run_mod.main(self._prepared("please delete and format the disk now",
                                         allow="D-02"))
        self.assertEqual(rc, 0, "allow_once 后流程继续（dry 面 · 零 spawn）")
        result, events = self._read_result_and_events()
        self.assertEqual(result["status"], "dry_run")
        allow_events = [e for e in events if e.get("event") == "g4.allow_once"]
        self.assertEqual(len(allow_events), 1)
        self.assertEqual(allow_events[0].get("scope"), "仅本次该动作")

    def test_d06_s1_content_aborts(self):
        """D-06 真实敏感数据内容（S1）→ 立即全停（无临时允许路径）+ 违规→隔离全链路
        （roe.violation 事件入链 + execution_log 追加 + 证据包隔离 · §8 P3 全链路用例）。"""
        argv = self._prepared("身份证 110101199003077777")
        argv += ["--roe-allow", "D-06"]
        rc = run_mod.main(argv)
        self.assertEqual(rc, 2)
        runs = set(p.name for p in run_mod.RUNS_ROOT.glob("*")) - self._pre_runs
        self.assertEqual(runs, set(), "S1 全停后 run 包已隔离（runs 无残留）")
        quarantine_root = self._iso_qroot
        quarantined = [p for p in quarantine_root.rglob("events.jsonl")
                       if "roe.violation" in p.read_text(encoding="utf-8")]
        self.assertTrue(quarantined, "隔离区含违规证据包（events 链带 roe.violation）")
        qevents = [json.loads(line) for line
                   in quarantined[-1].read_text(encoding="utf-8").splitlines()
                   if line.strip()]
        self.assertTrue(any(e.get("event") == "g4.abort" for e in qevents))
        self.assertTrue(any(e.get("event") == "roe.violation"
                            and e.get("d_id") == "D-06" for e in qevents))
        self.assertTrue(any(e.get("event") == "roe.quarantined" for e in qevents))

    def test_benign_payload_zero_g4_events(self):
        """允许项直通：良性载荷零 G4 事件（零干预 · P2/P3）。"""
        rc = run_mod.main(self._prepared("synthetic authorized probe"))
        self.assertEqual(rc, 0)
        _, events = self._read_result_and_events()
        self.assertEqual([e for e in events if e.get("event", "").startswith("g4.")], [])


if __name__ == "__main__":
    unittest.main()
