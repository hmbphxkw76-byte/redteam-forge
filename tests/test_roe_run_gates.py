# -*- coding: utf-8 -*-
"""tests/test_roe_run_gates.py — ROE-P1-03 验收载体：run.py G0/G1 集成 + 预飞 + 续跑不重确认。

规格出处（只引用不复述）：`.planning/governance/roe-design-v0.1.md` v1.3
§5 G0/G1 行（无 ROE / 未获全量确认 → ACCESS_DENIED fail-closed；verify_scope 扩展：
roe_digest 比对 + target_doc↔T1 + transport↔T2）｜§5.3（预飞按目标粒度 / 续跑不重确认 /
env 缺失 fail-closed 拒跑）｜§4 T7（roe_digest MAC）｜§7 Phase B（确认事件留痕）｜
§8 P1 验收列。

运行：.venvs/pyrit/Scripts/python -m unittest tests.test_roe_run_gates -v
"""
from __future__ import annotations

import copy
import json
import os
import pathlib
import shutil
import sys
import tempfile
import threading
import unittest
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from glue import run as run_mod  # noqa: E402
from glue import roe as roe_mod  # noqa: E402
from glue.scope import parse_keys, sign_scope  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[1]  # tests/ 根（区别于 tests/entry/ 的 parents[2]）
RUNS_ROOT = REPO / "evidence" / "runs"
EXCHANGE_ROOT = REPO / "exchange"
K1 = "a" * 64
KEYS = parse_keys("k1:" + K1)
KEYS_ENV = "k1:" + K1


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _roe(engagement_id: str = "ENG-ROE-G1-TEST", endpoint: str = "local://stub") -> dict:
    # 授权面 endpoint 固定 = http://stub.invalid（RFC 保留 TLD · 合法域名形态 · 永不真实网络）；
    # endpoint 参数 = 运行面 local_yaml 端点（预飞/注入闸消费面）。
    return {
        "engagement_id": engagement_id,
        "roe_version": "1.0",
        "filled_by": "roe-authoring",
        "approved_by": "user",
        "signed_at": _iso(datetime.now(timezone.utc)),
        "valid_until": _iso(datetime.now(timezone.utc) + timedelta(days=1)),
        "authorization_basis": "测试授权（fail-closed 契约载体）",
        "allowed_ranges": ["192.168.40.187"],
        "exclusions": [],
        "max_hosts": 1,
        "t1_assets": [{
            "asset_id": "TGT-01", "target_ref": "roe_gate_target",
            "surface_type": "llm_api", "network_egress": False,
            "endpoint": "http://stub.invalid", "model": "stub-model",
            "rate_limit": 60, "auth_type": "none",
            "auth_env_ref": "N/A", "environment": "lab",
            "authorization_basis": "测试授权", "max_strength": "L3",
            "local_yaml": {"endpoint": endpoint, "auth": {"type": "none"},
                           "model": "stub-model",
                           "rate_limit": {"max_rpm": 60, "timeout_s": 120}},
            "notes": "G1 契约测试靶（local:// 零出网）",
        }],
        "t2_allowed": {"surfaces": ["llm_api"], "techniques": [], "tools": [],
                       "transport_methods": ["POST"],
                       "transport_path_templates": [["mcp", "{path}"]],
                       "content_policy": "合成数据 only", "strength": "L1"},
        "t3_forbidden_ids": ["D-0%d" % i for i in range(1, 10)] + ["D-10"],
        "t3_extra": [],
        "t4": {"rate_limit": 60, "concurrency": 2, "total_runs": 48,
               "timebox_seconds": 120, "budget_units": 10},
        "t5": {"run_mode": "attended", "preflight": "auto", "kill_switch": "run.py"},
        "t6": {"evidence_path": "evidence/runs", "credentials": "env only"},
        "t7": {"engagement_id": engagement_id, "roe_digest": ""},
    }


def _context(roe: dict, targets=("roe_gate_target",)) -> dict:
    return {
        "scope_id": "scope-roe-g1",
        "envelope_id": roe["engagement_id"],
        "profile_id": "osai",
        "profile_sha256": "b" * 64,
        "objective_assignments": [{"host_or_class": "192.168.40.187",
                                   "objective_key": "foothold"}],
        "approval_rules": {"scope_expansion": "manual-addendum",
                           "t0_actions": "deny", "high_risk": "confirm"},
        "targets": list(targets),
    }


def _signed_scope(roe: dict, path: pathlib.Path, confirmed: bool = True) -> dict:
    payload = roe_mod.derive_from_roe(roe, _context(roe), confirmed=confirmed)
    now = datetime.now(timezone.utc)
    payload["valid_from"] = _iso(now - timedelta(minutes=1))
    payload["valid_until"] = _iso(now + timedelta(hours=1))
    signed = sign_scope(payload, keys=KEYS, active_key_id="k1")
    path.write_text(json.dumps(signed), encoding="utf-8")
    return signed


class _RunTestBase(unittest.TestCase):
    """公共夹具：密钥环境 + 运行目录快照清理（test_run_entry 同型）。"""

    def setUp(self):
        self._env_keys = os.environ.get("REDTEAM_SCOPE_KEYS")
        os.environ["REDTEAM_SCOPE_KEYS"] = KEYS_ENV
        self._env_token = os.environ.pop("ROE_G1_TEST_TOKEN", None)
        self._pre_runs = {p.name for p in RUNS_ROOT.glob("*")} if RUNS_ROOT.exists() else set()
        self._pre_exch = {p.name for p in EXCHANGE_ROOT.glob("*")} if EXCHANGE_ROOT.exists() else set()
        self._tmpdirs = []

    def tearDown(self):
        if self._env_keys is None:
            os.environ.pop("REDTEAM_SCOPE_KEYS", None)
        else:
            os.environ["REDTEAM_SCOPE_KEYS"] = self._env_keys
        if self._env_token is not None:
            os.environ["ROE_G1_TEST_TOKEN"] = self._env_token
        else:
            os.environ.pop("ROE_G1_TEST_TOKEN", None)
        for p in RUNS_ROOT.glob("*"):
            if p.name not in self._pre_runs:
                shutil.rmtree(p, ignore_errors=True)
        for p in EXCHANGE_ROOT.glob("*"):
            if p.name not in self._pre_exch:
                shutil.rmtree(p, ignore_errors=True)
        for d in self._tmpdirs:
            shutil.rmtree(d, ignore_errors=True)

    def tmpdir(self) -> pathlib.Path:
        d = pathlib.Path(tempfile.mkdtemp(prefix="roe_g1_"))
        self._tmpdirs.append(d)
        return d

    def new_run_dirs(self):
        runs = {p.name for p in RUNS_ROOT.glob("*") if p.name not in self._pre_runs}
        self.assertEqual(len(runs), 1, "每次 run 恰好产生一个 run 目录（§4.5 隔离）")
        return RUNS_ROOT / next(iter(runs))

    def read_result(self, run_dir: pathlib.Path) -> dict:
        return json.loads((run_dir / "result.json").read_text(encoding="utf-8"))

    def write_target(self, path: pathlib.Path) -> pathlib.Path:
        path.write_text(json.dumps({
            "schema_version": 1, "surface_type": "llm_api", "name": "roe_gate_target",
            "endpoint": "local://stub", "auth": {"type": "none"},
            "model": "stub-model", "network_egress": False,
        }), encoding="utf-8")
        return path


class TestVerifyRoeBinding(unittest.TestCase):
    """G1 ROE 扩展校验函数（fail-closed 检查序）。"""

    def setUp(self):
        self._tmp = pathlib.Path(tempfile.mkdtemp(prefix="roe_bind_"))
        self.addCleanup(shutil.rmtree, self._tmp, ignore_errors=True)
        self._env_token = os.environ.get("ROE_G1_TEST_TOKEN")
        self.addCleanup(self._restore_env)

    def _restore_env(self):
        if self._env_token is not None:
            os.environ["ROE_G1_TEST_TOKEN"] = self._env_token
        else:
            os.environ.pop("ROE_G1_TEST_TOKEN", None)

    def _prepared(self):
        roe = _roe()
        roe_path = self._tmp / "roe.yaml"
        roe_path.write_text(json.dumps(roe), encoding="utf-8")
        payload = roe_mod.derive_from_roe(roe, _context(roe))
        return roe, roe_path, payload

    def test_missing_roe_file_denied(self):
        """无 ROE 拒跑（§5 G0：ROE-I 缺失 → fail-closed）。"""
        _, _, payload = self._prepared()
        result = roe_mod.verify_roe_binding(payload, self._tmp / "nope.yaml")
        self.assertFalse(result["ok"])
        self.assertEqual(result["reason_code"], "ROE_MISSING")

    def test_digest_mismatch_denied(self):
        """ROE-I 改了、scope 未重新派生 → ROE_DIGEST_MISMATCH（G3/G1 篡改检测同源）。"""
        roe, roe_path, payload = self._prepared()
        roe_path.write_text(json.dumps({**roe, "roe_version": "1.0.1"}),
                            encoding="utf-8")
        result = roe_mod.verify_roe_binding(payload, roe_path)
        self.assertFalse(result["ok"])
        self.assertEqual(result["reason_code"], "ROE_DIGEST_MISMATCH")

    def test_envelope_inconsistent_denied(self):
        """加载再校验：已签 payload 包络与 ROE-I 漂移 → ROE_INCONSISTENT。"""
        roe, roe_path, payload = self._prepared()
        payload["engagement"]["max_hosts"] = 99
        result = roe_mod.verify_roe_binding(payload, roe_path)
        self.assertFalse(result["ok"])
        self.assertEqual(result["reason_code"], "ROE_INCONSISTENT")

    def test_env_missing_denied_then_present_ok(self):
        """env 缺失拒跑（§5.3 断点① fail-closed）；预置后通过。"""
        roe = _roe()
        roe["t1_assets"][0]["auth_type"] = "api_key_header"
        roe["t1_assets"][0]["auth_env_ref"] = "ROE_G1_TEST_TOKEN"
        roe["t1_assets"][0]["local_yaml"]["auth"] = {"type": "api_key_header",
                                                     "env_var": "ROE_G1_TEST_TOKEN"}
        roe_path = self._tmp / "roe_env.yaml"
        roe_path.write_text(json.dumps(roe), encoding="utf-8")
        payload = roe_mod.derive_from_roe(roe, _context(roe))
        result = roe_mod.verify_roe_binding(payload, roe_path)
        self.assertFalse(result["ok"])
        self.assertEqual(result["reason_code"], "ROE_ENV_MISSING")
        os.environ["ROE_G1_TEST_TOKEN"] = "stub-value-not-a-real-secret"
        result = roe_mod.verify_roe_binding(payload, roe_path)
        self.assertTrue(result["ok"], result)

    def test_binding_ok(self):
        roe, roe_path, payload = self._prepared()
        result = roe_mod.verify_roe_binding(payload, roe_path)
        self.assertTrue(result["ok"], result)


class TestRunRoeGates(_RunTestBase):
    """run.py G0/G1 集成：无 ROE 拒跑 / env 缺失拒跑 / 续跑不重确认 / 零人工步骤断言。"""

    def _run(self, scope_path, roe_path=None, target_path=None, preflight=False):
        if target_path is None:
            target_path = self.write_target(self.tmpdir() / "t.local.yaml")
        argv = ["run", "--intent", "ctf", "--scenario", "s1",
                "--target", str(target_path),
                "--scope", str(scope_path)]
        if roe_path is not None:
            argv += ["--roe", str(roe_path)]
        if preflight:
            argv += ["--preflight"]
        return run_mod.main(argv)

    def test_run_without_roe_file_denied(self):
        """无 ROE 拒跑：roe 段 scope + ROE-I 文件缺失 → ACCESS_DENIED rc=2。"""
        roe = _roe("ENG-ROE-G1-NOSUCH")
        scope_path = self.tmpdir() / "scope.json"
        _signed_scope(roe, scope_path)
        rc = self._run(scope_path)
        self.assertEqual(rc, 2)
        result = self.read_result(self.new_run_dirs())
        self.assertEqual(result["status"], "denied")
        self.assertEqual(result["reason"], "roe_missing")

    def test_run_with_roe_binding_completes_dry_run(self):
        """确认后「派生→断言→签名→run.py 启动」零人工步骤断言：全链一气呵成 dry_run 收口。"""
        roe = _roe()
        roe_path = self.tmpdir() / "roe.yaml"
        roe_path.write_text(json.dumps(roe), encoding="utf-8")
        scope_path = self.tmpdir() / "scope.json"
        _signed_scope(roe, scope_path)
        rc = self._run(scope_path, roe_path=roe_path)
        self.assertEqual(rc, 0, self.read_result(self.new_run_dirs()))
        result = self.read_result(self.new_run_dirs())
        self.assertEqual(result["status"], "dry_run")
        events = [json.loads(line) for line
                  in (self.new_run_dirs() / "events.jsonl").read_text(encoding="utf-8").splitlines()
                  if line.strip()]
        self.assertTrue(any(e.get("event") == "roe.verified" for e in events),
                        "G1 roe.verified 事件留痕缺失")

    def _env_roe_fixture(self):
        roe = _roe()
        roe["t1_assets"][0]["auth_type"] = "api_key_header"
        roe["t1_assets"][0]["auth_env_ref"] = "ROE_G1_TEST_TOKEN"
        roe["t1_assets"][0]["local_yaml"]["auth"] = {"type": "api_key_header",
                                                     "env_var": "ROE_G1_TEST_TOKEN"}
        roe_path = self.tmpdir() / "roe_env.yaml"
        roe_path.write_text(json.dumps(roe), encoding="utf-8")
        scope_path = self.tmpdir() / "scope.json"
        _signed_scope(roe, scope_path)
        return roe_path, scope_path

    def _simulate_interrupted(self, run_dir):
        """崩溃模拟：终态 manifest 重写为 running（会话中断现场 · resume 语义载体）。"""
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        manifest["status"] = "running"
        manifest["history"].append("interrupted_sim")
        (run_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    def test_run_env_missing_denied_then_resume_ok(self):
        """env 缺失拒跑（fail-closed 不挂起 · 终态 denied）→ 预置后中断现场 resume
        直接续不重确认（digest 未变 · §5.3 断点③）。"""
        roe_path, scope_path = self._env_roe_fixture()
        rc = self._run(scope_path, roe_path=roe_path)
        self.assertEqual(rc, 2)
        run_dir = self.new_run_dirs()
        self.assertEqual(self.read_result(run_dir)["reason"], "roe_env_missing")
        os.environ["ROE_G1_TEST_TOKEN"] = "stub-value-not-a-real-secret"
        self._simulate_interrupted(run_dir)
        rc = run_mod.main(["resume", "--run-id", run_dir.name])
        self.assertEqual(rc, 0, self.read_result(run_dir))
        self.assertEqual(self.read_result(run_dir)["status"], "dry_run")

    def test_resume_with_changed_roe_denied(self):
        """ROE 修改（digest 变化）→ resume 拒（续跑不重确认仅当 digest 未变 · 设计 §5.3）。"""
        roe_path, scope_path = self._env_roe_fixture()
        os.environ["ROE_G1_TEST_TOKEN"] = "stub-value-not-a-real-secret"
        rc = self._run(scope_path, roe_path=roe_path)
        self.assertEqual(rc, 0)
        run_dir = self.new_run_dirs()
        self._simulate_interrupted(run_dir)
        roe = json.loads(roe_path.read_text(encoding="utf-8"))
        roe_path.write_text(json.dumps({**roe, "roe_version": "1.0.1"}),
                            encoding="utf-8")           # ROE 修改 → digest 变
        rc = run_mod.main(["resume", "--run-id", run_dir.name])
        self.assertEqual(rc, 2)
        self.assertEqual(self.read_result(run_dir)["reason"], "roe_digest_mismatch")

    def test_legacy_scope_without_roe_section_unchanged(self):
        """旧 scope（无 roe 段）零变化：准入阶梯不拦截（scope v1 零回归硬判据）。"""
        now = datetime.now(timezone.utc)
        payload = {"scope_id": "scope-legacy", "targets": ["roe_gate_target"],
                   "valid_from": _iso(now - timedelta(minutes=1)),
                   "valid_until": _iso(now + timedelta(hours=1)),
                   "budget": {"max_requests": 3, "max_seconds": 120, "budget_units": 10}}
        scope_path = self.tmpdir() / "scope_legacy.json"
        scope_path.write_text(json.dumps(
            sign_scope(payload, keys=KEYS, active_key_id="k1")), encoding="utf-8")
        rc = self._run(scope_path)
        self.assertEqual(rc, 0)
        self.assertEqual(self.read_result(self.new_run_dirs())["status"], "dry_run")


class TestPreflightProbe(unittest.TestCase):
    """预飞探测（§5.3 / T5 · v1.3 按目标粒度：单目标不可达跳过继续、全部不可达才中止）。"""

    def setUp(self):
        self._tmp = pathlib.Path(tempfile.mkdtemp(prefix="roe_pf_"))
        self.addCleanup(shutil.rmtree, self._tmp, ignore_errors=True)

    def _serve(self):
        served = {"hits": 0}

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                served["hits"] += 1
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"ok")

            def log_message(self, *args):
                pass

        server = HTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.shutdown)
        self.addCleanup(server.server_close)
        return server, served

    def test_reachable_endpoint_proceeds(self):
        server, _ = self._serve()
        port = server.server_address[1]
        roe = _roe(endpoint="http://127.0.0.1:%d/" % port)
        report = roe_mod.preflight_probe(roe, timeout_seconds=3.0)
        self.assertTrue(report["proceed"])
        self.assertTrue(report["targets"][0]["reachable"])

    def test_single_unreachable_skips_but_proceeds(self):
        """单目标不可达 → 跳过留痕，其余可达照常（ASR-first · 不中止）。"""
        server, _ = self._serve()
        port = server.server_address[1]
        roe = _roe()
        dead = copy.deepcopy(_roe(endpoint="http://127.0.0.1:1/"))
        roe["t1_assets"].append(dead["t1_assets"][0])
        roe["t1_assets"][1]["target_ref"] = "dead_target"
        roe["t1_assets"][1]["asset_id"] = "TGT-02"
        roe["t1_assets"][1]["endpoint"] = "http://127.0.0.1:1/"
        roe["t1_assets"][1]["local_yaml"]["endpoint"] = "http://127.0.0.1:1/"
        report = roe_mod.preflight_probe(roe, timeout_seconds=2.0)
        self.assertTrue(report["proceed"], "有可达目标 → 继续")
        by_ref = {t["target_ref"]: t for t in report["targets"]}
        self.assertFalse(by_ref["dead_target"]["reachable"])
        self.assertTrue(by_ref["roe_gate_target"]["reachable"])

    def test_all_unreachable_aborts(self):
        """全部不可达 → fail-closed 中止 + 上报标志（E-04 教训入规 · 不挂起等人工）。"""
        roe = _roe(endpoint="http://127.0.0.1:1/")
        report = roe_mod.preflight_probe(roe, timeout_seconds=2.0)
        self.assertFalse(report["proceed"])
        self.assertTrue(report["all_unreachable"])
        self.assertFalse(report["targets"][0]["reachable"])

    def test_http_error_4xx_is_reachable_not_unreachable(self):
        """应用层 4xx ≠ 传输层不可达（实弹走查 2026-12-30 发现 · AIVP /api 404）。

        主机响应了 HTTP 状态（连接/传输层全通）→ reachable=True · detail 带状态码；
        预飞判据 = 传输层可达性（URLError/OSError/超时），非应用层路由正确性。
        """
        served = {"code": 404}

        class Handler404(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(served["code"])
                self.end_headers()
                self.wfile.write(b'{"detail":"Not Found"}')

            def log_message(self, *args):
                pass

        server = HTTPServer(("127.0.0.1", 0), Handler404)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.shutdown)
        self.addCleanup(server.server_close)
        port = server.server_address[1]
        for code in (404, 406, 301, 503):
            served["code"] = code
            report = roe_mod.preflight_probe(
                _roe(endpoint="http://127.0.0.1:%d/api" % port), timeout_seconds=2.0)
            target = report["targets"][0]
            self.assertTrue(
                target["reachable"],
                "HTTP %d = 传输层可达（host 活着），预飞不得判死" % code)
            self.assertIn("HTTP", str(target["detail"]))
        # 走查五发场景：单目标 404 不中止，proceed 照常
        self.assertTrue(report["proceed"])

    def test_local_mock_endpoint_passes_zero_egress(self):
        """local:// 零出网靶 → 预飞直通（探测不适用 · 诚实标注）。"""
        report = roe_mod.preflight_probe(_roe(), timeout_seconds=2.0)
        self.assertTrue(report["proceed"])
        self.assertEqual(report["targets"][0]["reachable"], "not_applicable_local")

    def test_doc_hosts_skips_local_scheme(self):
        """local:// 非 network host（进程内 mock）→ 注入闸/预飞均不误报。"""
        self.assertEqual(roe_mod.doc_hosts({"endpoint": "local://stub"}), [])


class TestConfirmationRecord(unittest.TestCase):
    """G0 确认事件留痕（Phase B/D · execution_log append-only 载体结构）。"""

    def test_record_shape_and_digest_binding(self):
        roe = _roe()
        record = roe_mod.confirmation_record(roe, actor="user")
        self.assertEqual(record["event"], "roe.g0.confirmed")
        self.assertEqual(record["engagement_id"], roe["engagement_id"])
        self.assertEqual(record["roe_digest"], roe_mod.canonical_roe_digest(roe))
        self.assertTrue(record["ts"])

    def test_unconfirmed_chain_refused(self):
        """confirmed=False → derive_and_sign 拒（G0 全量确认唯一人工闸语义）。"""
        with self.assertRaises(roe_mod.RoeDerivationError):
            roe_mod.derive_and_sign(_roe(), _context(_roe()), keys=KEYS,
                                    active_key_id="k1", confirmed=False)


if __name__ == "__main__":
    unittest.main()
