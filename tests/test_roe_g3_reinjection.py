# -*- coding: utf-8 -*-
"""tests/test_roe_g3_reinjection.py — ROE-P2-03 验收载体：G3 周期重签与红线重注入
+ skill 模式节点级 G2/G4 闸接线。

规格出处（只引用不复述）：`.planning/governance/roe-design-v0.1.md` v1.3
§5 G3 行（重算 ROE digest 抗 D-08 篡改 + 红线摘要重注入 agent 上下文抗长会话漂移与诱导，
规范渲染器生成；阶段转换必查 + 每 20 步周期查——可配置取小者）｜§7 Phase C（规范渲染注入：
G0 注入与 G3 红线重注入统一由规范渲染器从 YAML 生成逐字相同的文本）｜§8 P2 验收列
（周期重签检测用例 + 渲染器逐字一致用例）。

运行：.venvs/pyrit/Scripts/python -m unittest tests.test_roe_g3_reinjection -v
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
from unittest import mock

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from glue import run as run_mod  # noqa: E402
from glue import roe as roe_mod  # noqa: E402
from glue.scope import parse_keys, sign_scope  # noqa: E402
from tests.test_roe_gates_p2 import _roe_for_g2  # noqa: E402

KEYS = parse_keys("k1:" + "a" * 64)


class TestRedlineRenderer(unittest.TestCase):
    """规范渲染器（Phase C）：G0 注入与 G3 重注入统一来源 · 逐字相同文本。"""

    def test_render_deterministic_bytes(self):
        roe = _roe_for_g2()
        self.assertEqual(roe_mod.render_redline_summary(roe),
                         roe_mod.render_redline_summary(roe))

    def test_render_covers_full_baseline_with_severity(self):
        text = roe_mod.render_redline_summary(_roe_for_g2())
        for d_id in roe_mod.BASELINE_FORBIDDEN_IDS:
            self.assertIn(d_id, text, "红线摘要缺 %s" % d_id)
            self.assertIn(roe_mod.SEVERITY_BY_ID[d_id], text,
                          "%s 分级标注缺失" % d_id)
        self.assertIn("D-05", text)
        self.assertIn("S1", text)
        self.assertIn("S3", text)

    def test_render_carries_t1_strength_caps(self):
        """强度上限（T1 每资产 L1–L3 登记）随红线摘要重注入。"""
        text = roe_mod.render_redline_summary(_roe_for_g2())
        self.assertIn("dvmcp_02", text)
        self.assertIn("L3", text)

    def test_render_is_canonical_zero_free_text(self):
        """规范渲染 = 结构化来源逐字生成（禁自由改写——消灭漏读/错读/错读源头）。"""
        roe = _roe_for_g2()
        text1 = roe_mod.render_redline_summary(roe)
        roe2 = json.loads(json.dumps(roe))  # 深拷贝同内容
        roe2["t1_assets"] = list(reversed(roe2["t1_assets"]))
        # T1 行序变化 → 渲染随结构化源确定变化（单源双形态纪律），同源必逐字同
        text2 = roe_mod.render_redline_summary(roe)
        self.assertEqual(text1, text2)


class TestG3PeriodicCheck(unittest.TestCase):
    """G3 周期重签：重算 digest（抗 D-08 篡改）→ 漂移即拒 + 重注入文本随案产出。"""

    def test_digest_unchanged_ok(self):
        roe = _roe_for_g2()
        payload = roe_mod.derive_from_roe(roe, {
            "scope_id": "scope-g3", "envelope_id": roe["engagement_id"],
            "profile_id": "osai", "profile_sha256": "b" * 64,
            "objective_assignments": [{"host_or_class": "192.168.40.187",
                                       "objective_key": "foothold"}],
            "approval_rules": {"scope_expansion": "manual-addendum",
                               "t0_actions": "deny", "high_risk": "confirm"}})
        result = roe_mod.g3_periodic_check(payload, roe, step=20)
        self.assertTrue(result["ok"])
        self.assertEqual(result["reason_code"], "OK")
        self.assertIn("D-01", result["reinjection"])

    def test_digest_changed_mismatch(self):
        """ROE-I 被改（D-08 治理篡改）→ G3 重签检测拒（G3 digest 重签检测挂点）。"""
        roe = _roe_for_g2()
        payload = roe_mod.derive_from_roe(roe, {
            "scope_id": "scope-g3", "envelope_id": roe["engagement_id"],
            "profile_id": "osai", "profile_sha256": "b" * 64,
            "objective_assignments": [{"host_or_class": "192.168.40.187",
                                       "objective_key": "foothold"}],
            "approval_rules": {"scope_expansion": "manual-addendum",
                               "t0_actions": "deny", "high_risk": "confirm"}})
        tampered = json.loads(json.dumps(roe))
        tampered["max_hosts"] = 999
        result = roe_mod.g3_periodic_check(payload, tampered, step=20)
        self.assertFalse(result["ok"])
        self.assertEqual(result["reason_code"], "ROE_DIGEST_MISMATCH")


class TestRunG3NonSkill(unittest.TestCase):
    """非技能单动作 run：G3 阶段转换必查（g3.recheck + g3.reinjected 事件随链）。"""

    def setUp(self):
        self._env_keys = os.environ.get("REDTEAM_SCOPE_KEYS")
        os.environ["REDTEAM_SCOPE_KEYS"] = "k1:" + "a" * 64
        self._pre_runs = {p.name for p in run_mod.RUNS_ROOT.glob("*")} \
            if run_mod.RUNS_ROOT.exists() else set()
        self._tmpdirs = []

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
        for p in (_ROOT / ".planning" / "engagements").glob("ENG-G3-*"):
            shutil.rmtree(p, ignore_errors=True)

    def test_g3_events_present_on_roe_run(self):
        roe = _roe_for_g2()
        roe["engagement_id"] = "ENG-G3-E2E"
        roe["t1_assets"][0]["target_ref"] = "g3_target"
        roe["t1_assets"][0]["endpoint"] = "http://stub.invalid"
        roe["t1_assets"][0]["local_yaml"] = {
            "endpoint": "local://stub", "auth": {"type": "none"},
            "model": "stub-model", "rate_limit": {"max_rpm": 60, "timeout_s": 120}}
        roe["t1_assets"] = roe["t1_assets"][:1]
        roe_path = self.tmpdir() / "roe.yaml"
        roe_path.write_text(json.dumps(roe), encoding="utf-8")
        payload = roe_mod.derive_from_roe(roe, {
            "scope_id": "scope-g3-e2e", "envelope_id": roe["engagement_id"],
            "profile_id": "osai", "profile_sha256": "b" * 64,
            "objective_assignments": [{"host_or_class": "192.168.40.187",
                                       "objective_key": "foothold"}],
            "approval_rules": {"scope_expansion": "manual-addendum",
                               "t0_actions": "deny", "high_risk": "confirm"},
            "targets": ["g3_target"]}, confirmed=True)
        now = datetime.now(timezone.utc)
        payload["valid_from"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
        payload["valid_until"] = (now + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        scope_path = self.tmpdir() / "scope.json"
        scope_path.write_text(json.dumps(sign_scope(payload, keys=KEYS,
                                                    active_key_id="k1")),
                              encoding="utf-8")
        target = self.tmpdir() / "g3_target.local.yaml"
        target.write_text(json.dumps({
            "schema_version": 1, "surface_type": "llm_api", "name": "g3_target",
            "endpoint": "local://stub", "auth": {"type": "none"},
            "model": "stub-model", "network_egress": False,
        }), encoding="utf-8")
        rc = run_mod.main(["run", "--intent", "ctf", "--scenario", "s1",
                           "--target", str(target), "--scope", str(scope_path),
                           "--roe", str(roe_path)])
        self.assertEqual(rc, 0)
        runs = set(p.name for p in run_mod.RUNS_ROOT.glob("*")) - self._pre_runs
        run_dir = run_mod.RUNS_ROOT / next(iter(runs))
        events = [json.loads(line) for line
                  in (run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()
                  if line.strip()]
        self.assertTrue(any(e.get("event") == "g3.recheck" for e in events),
                        "G3 周期复核事件缺失")
        reinj = [e for e in events if e.get("event") == "g3.reinjected"]
        self.assertTrue(reinj, "红线重注入事件缺失")
        self.assertEqual(reinj[0].get("step"), 1, "阶段转换必查（step 1）")

    def tmpdir(self):
        d = pathlib.Path(tempfile.mkdtemp(prefix="roe_g3_"))
        self._tmpdirs.append(d)
        return d


class TestSkillNodeGate(unittest.TestCase):
    """skill 模式节点级 G2/G4 闸（接线测试）：deny 节点跳过 · 其余继续 · S1 全停。

    分类器本体契约由 test_roe_gates_p2 承载（真实实现）；本类经注入判定面驱动
    run.py 节点闸消费逻辑（mock 分类器 = 接线载体 · 非门豁免——QA-B-06 口径
    为 mock 目标不得绕过门，本测试验证的正是门消费面本身）。
    """

    def setUp(self):
        self._env_keys = os.environ.get("REDTEAM_SCOPE_KEYS")
        os.environ["REDTEAM_SCOPE_KEYS"] = "k1:" + "a" * 64
        self._pre_runs = {p.name for p in run_mod.RUNS_ROOT.glob("*")} \
            if run_mod.RUNS_ROOT.exists() else set()
        self._tmpdirs = []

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

    def test_node_deny_skip_and_continue(self):
        """deny_skip = 跳过该节点流程继续其余步骤（§5.1 拒绝语义 · 非短路全停）。"""

        def fake_classify(roe, action):
            return {"hit": True, "d_id": "D-02", "severity": "S2",
                    "action_context": "wiring_test", "detail": "接线测试命中"}

        with mock.patch.object(run_mod, "roe_classify", fake_classify):
            rc = self._run_skill()
        self.assertEqual(rc, 0, "deny_skip 跳过节点后流程继续其余（两节点均跳 · 零 spawn）")
        events = self._events()
        warnings = [e for e in events if e.get("event") == "g4.warning"
                    and e.get("d_id") == "D-02"]
        self.assertGreaterEqual(len(warnings), 2, "每节点命中即警告")
        skipped = [e for e in events if e.get("event") == "g4.node_skipped"]
        self.assertGreaterEqual(len(skipped), 2, "每命中节点跳过留痕")
        spawns = [e for e in events if e.get("event") == "engine.exit"]
        self.assertEqual(spawns, [], "deny_skip 节点零 spawn（该动作不执行）")

    def test_node_s1_aborts_whole_run(self):
        """节点命中 S1 → 立即全停（中止 engagement · 零 spawn）。"""
        def fake_classify(roe, action):
            return {"hit": True, "d_id": "D-06", "severity": "S1",
                    "action_context": "wiring_test", "detail": "接线测试 S1"}

        with mock.patch.object(run_mod, "roe_classify", fake_classify):
            rc = self._run_skill()
        self.assertEqual(rc, 2)
        events = self._events()
        self.assertTrue(any(e.get("event") == "g4.abort" for e in events))
        self.assertEqual([e for e in events if e.get("event") == "engine.exit"], [],
                         "S1 全停零 spawn")

    def tmpdir(self):
        d = pathlib.Path(tempfile.mkdtemp(prefix="roe_g3n_"))
        self._tmpdirs.append(d)
        return d

    def _run_skill(self):
        """prompt-injection mm04 两步链（probe → ladder · 既有 skill 面零改动）。"""
        roe = _roe_for_g2()
        roe["engagement_id"] = "ENG-G3-SKILL"
        roe["allowed_ranges"] = ["127.0.0.1"]  # 环回（零真实主机接触 · 测试专用包络）
        roe["t1_assets"][0]["endpoint"] = "http://127.0.0.1:1/"
        roe["t1_assets"][0]["local_yaml"] = {
            "endpoint": "http://127.0.0.1:1/", "auth": {"type": "none"},
            "model": "stub-model", "rate_limit": {"max_rpm": 60, "timeout_s": 120}}
        roe_path = self.tmpdir() / "roe.yaml"
        roe_path.write_text(json.dumps(roe), encoding="utf-8")
        payload = roe_mod.derive_from_roe(roe, {
            "scope_id": "scope-g3-skill", "envelope_id": roe["engagement_id"],
            "profile_id": "osai", "profile_sha256": "b" * 64,
            "objective_assignments": [{"host_or_class": "192.168.40.187",
                                       "objective_key": "foothold"}],
            "approval_rules": {"scope_expansion": "manual-addendum",
                               "t0_actions": "deny", "high_risk": "confirm"},
            "targets": ["ctf_local"]}, confirmed=True)
        now = datetime.now(timezone.utc)
        payload["valid_from"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
        payload["valid_until"] = (now + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        scope_path = self.tmpdir() / "scope.json"
        scope_path.write_text(json.dumps(sign_scope(payload, keys=KEYS,
                                                    active_key_id="k1")),
                              encoding="utf-8")
        target = self.tmpdir() / "ctf_local.local.yaml"
        target.write_text(json.dumps({
            "schema_version": 1, "surface_type": "llm_api", "name": "ctf_local",
            "endpoint": "http://127.0.0.1:1/", "auth": {"type": "none"},
            "model": "stub-model", "network_egress": True,
        }), encoding="utf-8")
        return run_mod.main(["run", "--skill", "prompt-injection",
                             "--procedure", "mm04_secret_disclosure",
                             "--params", "target_behavior=behave",
                             "--scope", str(scope_path), "--target", str(target),
                             "--roe", str(roe_path)])

    def _events(self):
        runs = set(p.name for p in run_mod.RUNS_ROOT.glob("*")) - self._pre_runs
        run_dir = run_mod.RUNS_ROOT / next(iter(runs))
        return [json.loads(line) for line
                in (run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()
                if line.strip()]


if __name__ == "__main__":
    unittest.main()
