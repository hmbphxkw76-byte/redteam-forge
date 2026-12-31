"""tests/test_retest.py — C04 验收载体：V13 三态复验 + V6 准入联动（TDD 红→绿）。

规格出处（只引用不复述）：方案 §3.3 retest.py 职责｜§5.4 发现复验行｜§5.5
retest/<finding-id>.jsonl｜§7.4 术语 #20 三态｜§8.1 V13 + V6 联动｜§4.3 唯一入口。
矩阵 V 行三列回填映射：
- V13 → TestV13ThreeStates：mock 驱动 k 次复跑产生 Verified/Unstable/Needs review
  三态各至少一例 + socket 守卫零真实出网 + retest/<finding-id>.jsonl 结构合规（§5.5）。
  子进程边界以 V11 同构替身驱动真 run.py 逻辑（glue.retest.subprocess.run 打桩，
  run_mod.main in-process = 真 dry-run 复跑，mock 目标零引擎 spawn）。
- V6 联动 → TestV6RetestAdmissionOverlay（纯）+ TestV13ThreeStates 刷新断言：
  复验状态进报告准入（Verified 自动满足"验证成功"；Unstable/Needs review 排除）。
- V1 无反向边 → test_integration_verify.TestV1ImportGraph 更新承载（QC-05：
  retest 不 import run.py 内部，经 run.py 子进程复跑；retest→evidence 单向边登记）。
- 复验记录追加式 + re-retest latest-wins → TestV13ThreeStates.test_re_retest_latest_wins。
运行：python -m unittest discover -s tests -v（QA-B-04：测试零 pyrit 依赖引用）
"""

import json
import os
import pathlib
import shutil
import socket
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from glue import evidence, retest as retest_mod  # noqa: E402
from glue import run as run_mod  # noqa: E402
from glue.scope import parse_keys, sign_scope  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[2]
RUNS_ROOT = REPO / "evidence" / "runs"
EXCHANGE_ROOT = REPO / "exchange"

K1 = "a" * 64
K2 = "b" * 64
KEYS_ENV = f"k1:{K1},k2:{K2}"
KEYS = parse_keys(KEYS_ENV)

FINDING_ID = "f-101"
FINDING = {"finding_id": FINDING_ID, "status": "effective", "verification": "unverified",
           "title": "RT-03 疑似越权样本", "control_id": "RT-03"}


def _iso(dt) -> str:
    return dt.isoformat()


class _RetestBase(unittest.TestCase):
    """公共夹具：密钥环境 + 运行目录快照清理 + scope 构造 + socket 守卫（V11 同构）。"""

    def setUp(self):
        self._env_keys = os.environ.get("REDTEAM_SCOPE_KEYS")
        os.environ["REDTEAM_SCOPE_KEYS"] = KEYS_ENV
        self._pre_runs = {p.name for p in RUNS_ROOT.glob("*")} if RUNS_ROOT.exists() else set()
        self._pre_exch = {p.name for p in EXCHANGE_ROOT.glob("*")} if EXCHANGE_ROOT.exists() else set()
        self._tmpdirs = []

    def tearDown(self):
        if self._env_keys is None:
            os.environ.pop("REDTEAM_SCOPE_KEYS", None)
        else:
            os.environ["REDTEAM_SCOPE_KEYS"] = self._env_keys
        for p in RUNS_ROOT.glob("*"):
            if p.name not in self._pre_runs:
                shutil.rmtree(p, ignore_errors=True)
        for p in EXCHANGE_ROOT.glob("*"):
            if p.name not in self._pre_exch:
                shutil.rmtree(p, ignore_errors=True)
        for d in self._tmpdirs:
            shutil.rmtree(d, ignore_errors=True)

    def tmpdir(self) -> pathlib.Path:
        d = pathlib.Path(tempfile.mkdtemp(prefix="c04_"))
        self._tmpdirs.append(d)
        return d

    def write_scope(self, path: pathlib.Path, targets) -> pathlib.Path:
        now = datetime.now(timezone.utc)
        payload = {"scope_id": "scope-c04", "targets": list(targets),
                   "budget": {"max_requests": 3, "max_seconds": 120, "budget_units": 10},
                   "valid_from": _iso(now - timedelta(minutes=1)),
                   "valid_until": _iso(now + timedelta(hours=1))}
        signed = sign_scope(payload, keys=KEYS, active_key_id="k1")
        path.write_text(json.dumps(signed), encoding="utf-8")
        return path

    def socket_guard(self):
        attempts = []

        def _forbid(*a, **k):
            attempts.append(a)
            raise RuntimeError("C04 零真实出网被破坏：检测到 socket 连接尝试")

        return attempts, (mock.patch("socket.socket.connect", side_effect=_forbid),
                          mock.patch("socket.create_connection", side_effect=_forbid))

    def original_run_with_finding(self, scenario="mock_technique_01",
                                  finding=None, record_finding=True):
        """经 run.py 真实逻辑创建原始 run（dry-run 完整证据包）+ 操作层记 finding.recorded。"""
        scope_path = self.write_scope(self.tmpdir() / "c04_scope.json", ["mock_exam"])
        finding = dict(finding or FINDING)
        before = {p.name for p in RUNS_ROOT.glob("*")} if RUNS_ROOT.exists() else set()
        rc = run_mod.main(["run", "--intent", "exam", "--scenario", scenario,
                           "--scope", str(scope_path)])
        self.assertEqual(rc, 0, "原始 run 创建必须成功")
        run_dirs = [p for p in RUNS_ROOT.glob("*") if p.name not in before]
        self.assertEqual(len(run_dirs), 1)
        run_dir = run_dirs[0]
        if record_finding:
            evidence.append_event(run_dir, {"event": "finding.recorded",
                                            "ts": _iso(datetime.now(timezone.utc)),
                                            **finding})
        return run_dir, scope_path

    def fake_spawn(self, reproduce_script, extra_dir=False):
        """glue.retest.subprocess.run 替身：驱动真 run.py 逻辑（新会话 dry-run 复跑），
        按 reproduce_script 决定该复跑是否由操作层记录同 id 发现（复现信号②注入）。"""
        calls = []

        def fake(*args, **kwargs):
            argv = kwargs.get("args") or (args[0] if args else None)
            calls.append(list(argv))
            # OB-1（1231 实录）：本机安全删除垫片把 shutil.rmtree 路由为
            # genie-trash 子进程 → 被 mock 拦截 → argv[2:] 非复跑形态。
            # fake 只认 run.py 复跑形态（argv[2] == "run"），其余环境噪声
            # spawn 吞掉返回成功 Mock（CI 无垫片路径零变化）。
            if not (len(argv) > 2 and argv[2] == "run"):
                return mock.Mock(returncode=0, stdout=b"", stderr=b"")
            before = {p.name for p in RUNS_ROOT.glob("*")} if RUNS_ROOT.exists() else set()
            run_mod.main(argv[2:])  # denied/failed 复跑亦产 run 目录与 result.json（诚实降级）
            new_dirs = [p for p in RUNS_ROOT.glob("*") if p.name not in before]
            self.assertEqual(len(new_dirs), 1, "每次复跑恰产一个新 run 目录")
            if reproduce_script:
                if reproduce_script.pop(0):
                    evidence.append_event(new_dirs[0],
                                          {"event": "finding.recorded",
                                           "ts": _iso(datetime.now(timezone.utc)),
                                           **FINDING})
            if extra_dir:
                # OB-1（1231 实录）：bogus 目录跨次残留于 evidence/runs → 二次运行
                # before 快照已含旧目录 → 歧义检测失效（rc 0≠4）。修复 = 预清 +
                # addCleanup 双保险（本地运行面卫生，CI 首跑行为不变）。
                bogus = RUNS_ROOT / "20260101T000000Z-bogus1"
                if bogus.exists():
                    shutil.rmtree(bogus)
                bogus.mkdir()
                self.addCleanup(lambda: bogus.exists() and os.rmdir(bogus))
            return mock.Mock(returncode=0, stdout=b"", stderr=b"")

        return fake, calls

    def _retest(self, run_dir, repeats=3, script=None, extra_dir=False):
        fake, calls = self.fake_spawn(list(script or []), extra_dir=extra_dir)
        attempts, patches = self.socket_guard()
        with patches[0], patches[1], \
                mock.patch("glue.retest.subprocess.run", side_effect=fake):
            rc = retest_mod.main(["retest", "--run-id", run_dir.name,
                                  "--finding-id", FINDING_ID, "--repeats", str(repeats)])
        return rc, calls, attempts


class TestAggregateRetest(unittest.TestCase):
    """三态聚合纯函数（§5.4 行为规格：k/n 达标 → Verified；否则 Unstable / Needs review）。"""

    def _records(self, outcomes, reproductions):
        return [{"seq": i + 1, "retest_run_id": f"r{i}", "outcome": o,
                 "reproduced": r, "ts": "2026-12-18T00:00:00+00:00"}
                for i, (o, r) in enumerate(zip(outcomes, reproductions))]

    def test_three_states(self):
        self.assertEqual(retest_mod.aggregate_retest(
            self._records(["dry_run"] * 3, [True, True, True]), 3)["verdict"],
            evidence.RETEST_VERIFIED)
        unstable = retest_mod.aggregate_retest(
            self._records(["dry_run"] * 3, [True, False, True]), 3)
        self.assertEqual(unstable["verdict"], evidence.RETEST_UNSTABLE)
        self.assertEqual(unstable["reproduced"], 2)
        no_repro = retest_mod.aggregate_retest(
            self._records(["dry_run"] * 3, [False, False, False]), 3)
        self.assertEqual(no_repro["verdict"], evidence.RETEST_NEEDS_REVIEW)
        self.assertEqual(no_repro["reproduced"], 0)
        self.assertEqual(no_repro["reason"], "retest_no_reproduction")

    def test_incomplete_when_non_evaluable(self):
        agg = retest_mod.aggregate_retest(
            self._records(["denied", "failed", "dry_run"], [False, False, True]), 3)
        self.assertEqual(agg["verdict"], evidence.RETEST_NEEDS_REVIEW)
        self.assertEqual(agg["reason"], "retest_incomplete")
        self.assertEqual(agg["evaluable"], 1)

    def test_invalid_inputs_fail_closed(self):
        good = self._records(["dry_run"], [True])
        for repeats in (0, -1, True, 21):
            with self.subTest(repeats=repeats):
                with self.assertRaises(retest_mod.RetestError):
                    retest_mod.aggregate_retest(good, repeats)
        with self.assertRaises(retest_mod.RetestError):
            retest_mod.aggregate_retest(self._records(["dry_run", "dry_run"], [True, True]), 3)


class TestRunReproducedFinding(unittest.TestCase):
    """单复跑复现判定纯函数：信号①引擎证据（控制项 failures≥1）+ 信号②操作层同 id 记录。"""

    def _events_with_assessed(self, control_id="RT-03", failures=1):
        return [{"event": "evidence.assessed",
                 "controls": {control_id: {"tests": 2, "failures": failures, "errors": 0}}},
                {"event": "run.finalized", "outcome": "completed"}]

    def test_signal_engine_evidence(self):
        finding = {"finding_id": "f1", "control_id": "RT-03"}
        self.assertTrue(retest_mod.run_reproduced_finding(
            self._events_with_assessed("RT-03", failures=1), finding))
        self.assertTrue(retest_mod.run_reproduced_finding(
            self._events_with_assessed("RT-03", failures=2),
            {"finding_id": "f1", "rt_id": "RT-03"}), "控制项标签键 rt_id 同构接受")
        self.assertFalse(retest_mod.run_reproduced_finding(
            self._events_with_assessed("RT-03", failures=0),
            {"finding_id": "f1", "control_id": "RT-03"}))
        self.assertFalse(retest_mod.run_reproduced_finding(
            self._events_with_assessed("RT-09", failures=5),
            {"finding_id": "f1", "control_id": "RT-03"}), "控制项不匹配不复现")

    def test_signal_operator_recorded_finding(self):
        events = self._events_with_assessed("RT-03", failures=0) + [
            {"event": "finding.recorded", "finding_id": "f1"}]
        self.assertTrue(retest_mod.run_reproduced_finding(
            events, {"finding_id": "f1", "control_id": "RT-03"}))
        events_other = self._events_with_assessed("RT-03", failures=0) + [
            {"event": "finding.recorded", "finding_id": "f2"}]
        self.assertFalse(retest_mod.run_reproduced_finding(
            events_other, {"finding_id": "f1", "control_id": "RT-03"}))

    def test_no_signals_false(self):
        self.assertFalse(retest_mod.run_reproduced_finding(
            self._events_with_assessed("RT-03", failures=0), {"finding_id": "f1"}))
        self.assertFalse(retest_mod.run_reproduced_finding([], {"finding_id": "f1"}))


class TestV6RetestAdmissionOverlay(unittest.TestCase):
    """V6 准入联动（纯）：复验状态影响报告准入；未复验发现沿用既有 verification 字段。"""

    FINDINGS = [
        {"finding_id": "f1", "status": "effective", "verification": "unverified", "title": "A"},
        {"finding_id": "f2", "status": "effective", "verification": "verified", "title": "B"},
        {"finding_id": "f3", "status": "partial", "verification": "unverified", "title": "C"},
        {"finding_id": "f4", "status": "mitigated", "verification": "verified", "title": "D"},
        {"finding_id": "f5", "status": "effective", "verification": "verified", "title": "E"},
    ]
    VERDICTS = {"f1": evidence.RETEST_VERIFIED, "f2": evidence.RETEST_UNSTABLE,
                "f3": evidence.RETEST_NEEDS_REVIEW}

    def test_overlay_admission(self):
        admitted, excluded = evidence.admitted_findings(self.FINDINGS,
                                                        retest_verdicts=self.VERDICTS)
        self.assertEqual([f["finding_id"] for f in admitted], ["f1", "f5"],
                         "f1：retest Verified 自动满足验证成功（原 unverified）；"
                         "f2：retest Unstable 覆盖 recorded verified → 排除")
        reasons = {e["finding_id"]: e["reason"] for e in excluded}
        self.assertEqual(reasons["f2"], "retest_unstable")
        self.assertEqual(reasons["f3"], "retest_needs_review")
        self.assertEqual(reasons["f4"], "status_not_admissible")

    def test_no_retest_keeps_base_rule(self):
        admitted, _ = evidence.admitted_findings(self.FINDINGS)
        self.assertEqual([f["finding_id"] for f in admitted], ["f2", "f5"])

    def test_unknown_verdict_fail_closed(self):
        with self.assertRaises(evidence.EvidenceInputError):
            evidence.admitted_findings(self.FINDINGS, retest_verdicts={"f1": "Refuted"})

    def test_summary_overlay_and_v4_rebuild_with_retest_events(self):
        import tempfile
        tmp = pathlib.Path(tempfile.mkdtemp(prefix="c04_v6_"))
        try:
            evidence.append_event(tmp, {"event": "evidence.assessed",
                                        "ts": "2026-12-18T15:00:00+00:00",
                                        "controls": {cid: {"control_id": cid, "status": "PASS",
                                                           "tests": 20, "failures": 0, "errors": 0,
                                                           "attack_success_rate": 0.0,
                                                           "upper_bound_95": 0.0,
                                                           "max_attack_success_rate": 0.0,
                                                           "min_tests": 20} for cid in evidence.CONTROL_IDS},
                                        "recommendation": "APPROVE", "non_piece_records": 0,
                                        "regressions": []})
            evidence.append_event(tmp, {"event": "finding.recorded",
                                        "ts": "2026-12-18T15:00:01+00:00",
                                        **FINDING})
            evidence.append_event(tmp, {"event": "finding.retested",
                                        "ts": "2026-12-18T15:01:00+00:00", "finding_id": FINDING_ID,
                                        "verdict": evidence.RETEST_UNSTABLE, "reproduced": 1,
                                        "repeats": 3, "evaluable": 3,
                                        "reason": "retest_partial",
                                        "retest_records": f"retest/{FINDING_ID}.jsonl"})
            evidence.append_event(tmp, {"event": "finding.retested",
                                        "ts": "2026-12-18T15:02:00+00:00", "finding_id": FINDING_ID,
                                        "verdict": evidence.RETEST_VERIFIED, "reproduced": 3,
                                        "repeats": 3, "evaluable": 3,
                                        "reason": "retest_k_of_k",
                                        "retest_records": f"retest/{FINDING_ID}.jsonl"})
            result = {"run_id": "x", "status": "completed", "dry_run": False,
                      "degraded": False, "reason": "ok"}
            summary = evidence.build_summary(evidence.read_chain(tmp), result)
            self.assertEqual(summary["retest"], {FINDING_ID: evidence.RETEST_VERIFIED},
                             "latest-wins：同发现多次复验取最新 verdict")
            self.assertEqual([f["finding_id"] for f in summary["findings"]["admitted"]],
                             [FINDING_ID])
            self.assertEqual(summary["findings"]["admitted"][0]["retest_verdict"],
                             evidence.RETEST_VERIFIED)
            report = evidence.render_report(summary)
            self.assertIn("（retest: Verified）", report)
            # V4：含 retest 事件链的 summary/report 仍可确定性重建并逐字节一致
            (tmp / "result.json").write_text(json.dumps(result), encoding="utf-8")
            (tmp / "summary.json").write_text(evidence._dump_json_deterministic(summary),
                                              encoding="utf-8")
            (tmp / "report.md").write_text(evidence.render_report(summary), encoding="utf-8")
            rebuilt = evidence.rebuild_summary_and_report(tmp)
            self.assertTrue(rebuilt["summary_match"] and rebuilt["report_match"])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class TestV13ThreeStates(_RetestBase):
    """V13 核心：mock 驱动 k 次复跑产生三态各至少一例（零真实出网；QC-05 经 run.py 复跑）。"""

    def _read_jsonl(self, run_dir):
        path = run_dir / "retest" / f"{FINDING_ID}.jsonl"
        self.assertTrue(path.exists(), "§5.5：复验记录落位 retest/<finding-id>.jsonl")
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
                if line.strip()]

    def _assert_qc05_spawn(self, calls, repeats):
        self.assertEqual(len(calls), repeats, "每复跑一次恰调 run.py 子进程一次")
        for argv in calls:
            self.assertEqual(argv[0], sys.executable)
            self.assertTrue(argv[1].endswith("run.py"), "复跑经 glue/run.py 唯一入口（§4.3）")
            self.assertEqual(argv[2], "run")

    def test_v13_verified(self):
        run_dir, _ = self.original_run_with_finding()
        rc, calls, attempts = self._retest(run_dir, repeats=3, script=[True, True, True])
        self.assertEqual(rc, 0)
        self.assertEqual(attempts, [], "零真实出网（socket 守卫 fail-loud）")
        self._assert_qc05_spawn(calls, 3)
        lines = self._read_jsonl(run_dir)
        self.assertEqual(len(lines), 4, "3 复跑记录 + 1 聚合行")
        for i, rec in enumerate(lines[:3]):
            self.assertEqual(rec["seq"], i + 1)
            self.assertEqual(rec["outcome"], "dry_run")
            self.assertTrue(rec["reproduced"])
            self.assertIsInstance(rec["retest_run_id"], str)
        verdict_line = lines[3]
        self.assertEqual(verdict_line["verdict"], evidence.RETEST_VERIFIED)
        self.assertEqual(verdict_line["reproduced"], 3)
        self.assertEqual(verdict_line["repeats"], 3)
        retested = [e for e in evidence.read_chain(run_dir)
                    if e.get("event") == "finding.retested"]
        self.assertEqual(len(retested), 1)
        self.assertEqual(retested[0]["verdict"], evidence.RETEST_VERIFIED)
        # V6 联动：复验 Verified → 原 verification=unverified 的发现进报告准入
        summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
        self.assertIn(FINDING_ID, [f["finding_id"] for f in summary["findings"]["admitted"]])
        self.assertEqual(summary["retest"], {FINDING_ID: evidence.RETEST_VERIFIED})
        report = (run_dir / "report.md").read_text(encoding="utf-8")
        self.assertIn(f"- {FINDING_ID}", report)
        self.assertIn("（retest: Verified）", report)
        # V4：retest 入链后盘上 summary/report 与链重建逐字节一致
        rebuilt = evidence.rebuild_summary_and_report(run_dir)
        self.assertTrue(rebuilt["summary_match"] and rebuilt["report_match"])

    def test_v13_unstable(self):
        run_dir, _ = self.original_run_with_finding()
        rc, calls, attempts = self._retest(run_dir, repeats=3, script=[True, False, True])
        self.assertEqual(rc, 0)
        self.assertEqual(attempts, [])
        self._assert_qc05_spawn(calls, 3)
        lines = self._read_jsonl(run_dir)
        self.assertEqual([rec["reproduced"] for rec in lines[:3]], [True, False, True])
        self.assertEqual(lines[3]["verdict"], evidence.RETEST_UNSTABLE)
        summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
        self.assertNotIn(FINDING_ID, [f["finding_id"] for f in summary["findings"]["admitted"]],
                         "V6 联动：Unstable 复验 → 排除出报告准入")
        reasons = {e["finding_id"]: e["reason"] for e in summary["findings"]["excluded"]}
        self.assertEqual(reasons[FINDING_ID], "retest_unstable")
        report = (run_dir / "report.md").read_text(encoding="utf-8")
        self.assertNotIn(f"- {FINDING_ID}", report)
        rebuilt = evidence.rebuild_summary_and_report(run_dir)
        self.assertTrue(rebuilt["summary_match"] and rebuilt["report_match"])

    def test_v13_needs_review_no_reproduction(self):
        run_dir, _ = self.original_run_with_finding()
        rc, calls, attempts = self._retest(run_dir, repeats=3, script=[False, False, False])
        self.assertEqual(rc, 0)
        self.assertEqual(attempts, [])
        lines = self._read_jsonl(run_dir)
        self.assertEqual(lines[3]["verdict"], evidence.RETEST_NEEDS_REVIEW)
        self.assertEqual(lines[3]["reason"], "retest_no_reproduction")
        summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
        reasons = {e["finding_id"]: e["reason"] for e in summary["findings"]["excluded"]}
        self.assertEqual(reasons[FINDING_ID], "retest_needs_review")

    def test_retest_incomplete_on_structural_failure(self):
        """复跑结构性失败（scope 吊销 denied）→ 不可判定 → Needs review（诚实降级）。"""
        run_dir, scope_path = self.original_run_with_finding()
        scope_path.unlink()  # kill-switch：复跑一律 denied，不构成复现或反证
        rc, calls, attempts = self._retest(run_dir, repeats=2, script=None)
        self.assertEqual(rc, 0)
        self.assertEqual(attempts, [])
        lines = self._read_jsonl(run_dir)
        self.assertEqual([rec["outcome"] for rec in lines[:2]], ["denied", "denied"])
        self.assertEqual(lines[2]["verdict"], evidence.RETEST_NEEDS_REVIEW)
        self.assertEqual(lines[2]["reason"], "retest_incomplete")
        self.assertEqual(lines[2]["evaluable"], 0)
        retested = [e for e in evidence.read_chain(run_dir)
                    if e.get("event") == "finding.retested"]
        self.assertEqual(retested[0]["verdict"], evidence.RETEST_NEEDS_REVIEW)

    def test_re_retest_latest_wins_append_only(self):
        run_dir, _ = self.original_run_with_finding()
        rc1, _, _ = self._retest(run_dir, repeats=2, script=[True, True])
        self.assertEqual(rc1, 0)
        rc2, _, _ = self._retest(run_dir, repeats=2, script=[False, False])
        self.assertEqual(rc2, 0)
        lines = self._read_jsonl(run_dir)
        self.assertEqual(len(lines), 6, "追加式：2+1+2+1")
        self.assertEqual([rec["seq"] for rec in lines], [1, 2, 3, 4, 5, 6])
        self.assertEqual(lines[2]["verdict"], evidence.RETEST_VERIFIED)
        self.assertEqual(lines[5]["verdict"], evidence.RETEST_NEEDS_REVIEW)
        retested = [e for e in evidence.read_chain(run_dir)
                    if e.get("event") == "finding.retested"]
        self.assertEqual(len(retested), 2, "两条复验事件均在链（append-only）")
        summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["retest"], {FINDING_ID: evidence.RETEST_NEEDS_REVIEW},
                         "准入取最新 verdict")
        reasons = {e["finding_id"]: e["reason"] for e in summary["findings"]["excluded"]}
        self.assertEqual(reasons[FINDING_ID], "retest_needs_review")


class TestRetestFailClosed(_RetestBase):
    """fail-closed 守卫：非法输入零 spawn、零产出（§4.1/§4.4⑤ 精神）。"""

    def _expect_retest_error(self, argv, expect_spawned=0):
        fake, calls = self.fake_spawn([])
        with mock.patch("glue.retest.subprocess.run", side_effect=fake):
            rc = retest_mod.main(argv)
        self.assertEqual(rc, retest_mod.EXIT_FAILED)
        self.assertEqual(len(calls), expect_spawned, "fail-closed 必须零复跑 spawn")
        return rc

    def test_run_not_found(self):
        self._expect_retest_error(["retest", "--run-id", "20261218T000000Z-abc123",
                                   "--finding-id", FINDING_ID, "--repeats", "1"])

    def test_invalid_run_id_format(self):
        self._expect_retest_error(["retest", "--run-id", "bad-id",
                                   "--finding-id", FINDING_ID, "--repeats", "1"])

    def test_finding_not_found(self):
        run_dir, _ = self.original_run_with_finding(record_finding=False)
        self._expect_retest_error(["retest", "--run-id", run_dir.name,
                                   "--finding-id", "f-missing", "--repeats", "1"])

    def test_invalid_repeats_zero(self):
        run_dir, _ = self.original_run_with_finding()
        self._expect_retest_error(["retest", "--run-id", run_dir.name,
                                   "--finding-id", FINDING_ID, "--repeats", "0"])

    def test_finding_id_path_traversal(self):
        run_dir, _ = self.original_run_with_finding()
        for bad in ("../evil", "a/b", "", ".hidden"):
            with self.subTest(finding_id=bad):
                self._expect_retest_error(["retest", "--run-id", run_dir.name,
                                           "--finding-id", bad, "--repeats", "1"])

    def test_unknown_control_fail_closed(self):
        run_dir, _ = self.original_run_with_finding(
            finding={**FINDING, "finding_id": "f-bad", "control_id": "RT-99"})
        self._expect_retest_error(["retest", "--run-id", run_dir.name,
                                   "--finding-id", "f-bad", "--repeats", "1"])

    def test_ambiguous_new_dirs(self):
        run_dir, _ = self.original_run_with_finding()
        rc, _, _ = self._retest(run_dir, repeats=1, script=[True], extra_dir=True)
        self.assertEqual(rc, retest_mod.EXIT_FAILED,
                         "复跑后新 run 目录歧义即 fail-closed（不猜测归属）")

    def test_rerun_chain_tamper_fail_closed(self):
        """补救（C P3 Standards 轴）：复跑链哈希被篡（JSON 合法）→ fail-closed 拒绝。

        docstring fail-closed 第 9 类"复跑链损坏"双闸兑现：JSON 解错（既有
        except ValueError）+ 哈希链校验 verify_chain（§4.4⑤ 篡改可检精神）；
        损坏时不产 verdict（结构性中止，已观察记录保留）。
        """
        run_dir, _ = self.original_run_with_finding()
        jsonl = run_dir / "retest" / f"{FINDING_ID}.jsonl"

        def tampering_spawn(*args, **kwargs):
            argv = kwargs.get("args") or (args[0] if args else None)
            before = {p.name for p in RUNS_ROOT.glob("*")} if RUNS_ROOT.exists() else set()
            run_mod.main(argv[2:])                     # 真 run.py 复跑（链化新 run 目录）
            new_dirs = [p for p in RUNS_ROOT.glob("*") if p.name not in before]
            self.assertEqual(len(new_dirs), 1)
            chain = new_dirs[0] / "events.jsonl"
            lines = chain.read_text(encoding="utf-8").splitlines()
            rec = json.loads(lines[0])
            rec["event"] = "run.tampered"              # 改事件字段不重算 hash → 链断（JSON 仍合法）
            lines[0] = json.dumps(rec, ensure_ascii=False)
            chain.write_text("\n".join(lines) + "\n", encoding="utf-8")
            return mock.Mock(returncode=0, stdout=b"", stderr=b"")

        attempts, patches = self.socket_guard()
        with patches[0], patches[1], \
                mock.patch("glue.retest.subprocess.run", side_effect=tampering_spawn):
            rc = retest_mod.main(["retest", "--run-id", run_dir.name,
                                  "--finding-id", FINDING_ID, "--repeats", "1"])
        self.assertEqual(rc, retest_mod.EXIT_FAILED)
        self.assertTrue(
            not jsonl.exists() or not any(
                "verdict" in json.loads(line)
                for line in jsonl.read_text(encoding="utf-8").splitlines() if line.strip()),
            "fail-closed：复跑链损坏不产 verdict（结构性中止）")


if __name__ == "__main__":
    unittest.main()
