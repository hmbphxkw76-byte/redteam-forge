"""tests/test_engines_path_b.py — E01 验收载体：路径 B 运行时核心（V15③⑤⑥ + V1 边界）。

规格出处（只引用不复述）：方案 §3.3 engines.py 行（路径 B 专用三合一）｜§4.4 子进程安全
5 条｜§4.5 venv 生命周期（只读共享禁并发 create/destroy 文件锁）｜§8.1 V15③⑤⑥（E01 载体）
+ V1（engines.py 不被路径 A import）｜§3.4 schema v2（execution + scenarios，R9 递增迁移，
QC-E-07）。fixture 注册表副本注入（QC-E-09：生产注册表不落 mock 引擎条目）。
接缝（工单 E01 预定）：① engines.py CLI（python -m glue.engines，路径 B 执行器唯一公开面）；
② run.py CLI 外部行为（路径 B 分派缝，B06 既有接缝扩展）；③ 静态契约文件（fixture 注册表）。
测试环境基线：PYTHONPATH= 清空 + .venvs/pyrit 解释器（D01 教训）；engines.py 子进程经
sys.executable（与 run.py 同解释器；engines.py 纯 stdlib 无 pyrit 依赖）。
运行：.venvs/pyrit/Scripts/python -m unittest discover -s tests -v
V14 纪律：本文件不得含引擎 CLI 字面量（pyrit 模板动态构造，test_engines_schema 先例）。
"""

import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

import yaml  # noqa: F401 — .venvs/pyrit 解释器环境（§8.3 CI 同口径）

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from glue import run as run_mod  # noqa: E402
from glue.scope import parse_keys, sign_scope  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[2]
RUNS_ROOT = REPO / "evidence" / "runs"
EXCHANGE_ROOT = REPO / "exchange"

K1 = "a" * 64
K2 = "b" * 64
KEYS_ENV = f"k1:{K1},k2:{K2}"
KEYS = parse_keys(KEYS_ENV)

PYRIT_CLI = "pyrit" + "_scan"   # V14 纪律：本文件不得含引擎 CLI 字面量（动态构造）
PYRIT_TEMPLATE = PYRIT_CLI + " run {scenario} --target {target}"

STUB_PATH = REPO / "tests" / "fixtures" / "mock_engine_stub.py"
CHAIN_SCENARIO = "mock_eng_chain_01"
CHAIN_TARGET_NAME = "mock_eng_target"

RUN_ID_RE = run_mod.RUN_ID_RE


def _iso(dt):
    return dt.isoformat()


class PathBTestBase(unittest.TestCase):
    """公共夹具：密钥环境 + 运行/exchange 目录快照清理 + fixture 注册表/目标/scope 构造。"""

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
        d = pathlib.Path(tempfile.mkdtemp(prefix="e01_"))
        self._tmpdirs.append(d)
        return d

    # ── fixture 构造（QC-E-09：注册表副本注入，生产注册表零改动） ────────────────

    def make_mock_engine_entry(self, tmpdir: pathlib.Path, *, scenario=CHAIN_SCENARIO,
                               cli_extra="", extra_fields=None) -> dict:
        """mock venv 引擎条目（E01 测试载体）：venv_path 指向 tmp（测试隔离）；stub 经
        entry 字段 stub_path 注入 cli_template（占位符解析 = request 上下文 + 条目字段，
        engines.py 契约）。"""
        entry = {
            "id": "mock_engine",
            "surface_type": "llm_api",
            "runtime": "venv",
            "execution": "path_b",
            "scenarios": [scenario],
            "target_schema": "config/targets/llm_api.schema.yaml",
            "venv_path": str(tmpdir / "venvs" / "mock_engine"),
            "install_spec": None,
            "stub_path": str(STUB_PATH),
            "cli_template": ("{stub_path} --scenario {scenario} --exchange {exchange_dir}"
                             " --budget-seconds {budget_seconds}" + cli_extra),
            "output_format": "jsonl",
            "license": "MIT",
            "maturity": "in-repo mock stub（E01 测试载体，非生产引擎）",
            "invocation": "oneshot",
            "provenance": {"reviewed_at": "2026-12-19", "license_verified": True},
        }
        entry.update(extra_fields or {})
        return entry

    def make_pyrit_entry(self) -> dict:
        """缺省引擎条目（fixture 用；cli_template 动态构造避 V14 字面量）。"""
        return {
            "id": "pyrit", "surface_type": "llm_api", "runtime": "venv",
            "execution": "path_a", "scenarios": [],
            "target_schema": "config/targets/llm_api.schema.yaml",
            "venv_path": ".venvs/pyrit", "install_spec": "config/engines/pyrit.lock",
            "cli_template": PYRIT_TEMPLATE, "output_format": "jsonl",
            "evidence_adapter": "glue/evidence.py", "license": "MIT",
            "maturity": "microsoft/PyRIT（活跃）", "invocation": "oneshot",
            "provenance": {"reviewed_at": "2026-12-19", "license_verified": True},
        }

    def write_registry(self, tmpdir: pathlib.Path, engines: list) -> pathlib.Path:
        doc = {"schema_version": 2, "engines": engines}
        path = tmpdir / "engines.yaml"
        path.write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False),
                        encoding="utf-8")
        return path

    def write_local_target(self, tmpdir: pathlib.Path, *,
                           name=CHAIN_TARGET_NAME, egress=True) -> pathlib.Path:
        """ctf intent 目标（surface_type llm_api；egress=true 走真实 dispatch 路径；
        stub 引擎零网络——连接从不发生，socket 守卫 + stub 静态断言双证据）。"""
        path = tmpdir / "mock_engine.local.yaml"
        doc = {"schema_version": 1, "surface_type": "llm_api", "name": name,
               "endpoint": "https://chain-stub.example.invalid",
               "auth": {"type": "none"}, "model": "stub-model",
               "network_egress": egress}
        path.write_text(json.dumps(doc), encoding="utf-8")
        return path

    def write_exam_target(self, tmpdir: pathlib.Path, *, name="mock_eng_exam") -> pathlib.Path:
        """exam intent 目标（network_egress false → dry_run 等价路径，§6.4 行 1）。"""
        path = tmpdir / "mock_eng_exam.yaml"
        doc = {"schema_version": 1, "surface_type": "llm_api", "name": name,
               "network_egress": False}
        path.write_text(json.dumps(doc), encoding="utf-8")
        return path

    def write_scope(self, path: pathlib.Path, targets, *, max_seconds=300) -> dict:
        now = datetime.now(timezone.utc)
        payload = {"scope_id": "scope-e01", "targets": list(targets),
                   "budget": {"max_requests": 3, "max_seconds": max_seconds,
                              "budget_units": 10},
                   "valid_from": _iso(now - timedelta(minutes=1)),
                   "valid_until": _iso(now + timedelta(hours=1))}
        signed = sign_scope(payload, keys=KEYS, active_key_id="k1")
        path.write_text(json.dumps(signed), encoding="utf-8")
        return signed

    # ── 驱动（seam ②：run.py 真实 dispatch，不 patch subprocess） ────────────────

    def drive_run(self, argv, *, forbid_socket=True):
        attempts = []

        def _forbid(*a, **k):
            attempts.append(a)
            raise RuntimeError("路径 B 零真实出网被破坏：run.py 进程内 socket 连接")

        if forbid_socket:
            with mock.patch("socket.socket.connect", side_effect=_forbid), \
                    mock.patch("socket.create_connection", side_effect=_forbid):
                rc = run_mod.main(argv)
        else:
            rc = run_mod.main(argv)
        return rc, attempts

    def new_run_dirs(self, snapshot=None):
        base = self._pre_runs if snapshot is None else snapshot
        runs = {p.name for p in RUNS_ROOT.glob("*") if p.name not in base}
        return [RUNS_ROOT / name for name in sorted(runs)]

    def read_events(self, run_dir: pathlib.Path) -> list:
        lines = (run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()
        return [json.loads(line) for line in lines if line.strip()]

    def read_request_budget(self, exchange_dir: pathlib.Path) -> dict:
        return json.loads((exchange_dir / "request.json").read_text(encoding="utf-8"))

    def write_request(self, exchange_dir: pathlib.Path, *, run_id, engine_id="mock_engine",
                      scenario=CHAIN_SCENARIO, target_ref=CHAIN_TARGET_NAME,
                      target_path=None, max_seconds=60, budget=None,
                      payload_rendered_path=None, engine_field=None) -> pathlib.Path:
        exchange_dir.mkdir(parents=True, exist_ok=True)
        if target_path is None:
            # 缺省目标 = 合法 llm_api 文档（engines.py request 契约要求 target 文件存在）
            target_path = exchange_dir / "target.yaml"
            target_path.write_text(json.dumps(
                {"schema_version": 1, "surface_type": "llm_api", "name": target_ref,
                 "endpoint": "https://req-stub.example.invalid", "auth": {"type": "none"},
                 "model": "stub-model", "network_egress": True}), encoding="utf-8")
        request = {"run_id": run_id, "engine_id": engine_field or engine_id,
                   "intent": "ctf", "scenario": scenario, "target_ref": target_ref,
                   "target_path": str(target_path),
                   "exchange_dir": str(exchange_dir),
                   "budget": budget or {"max_seconds": max_seconds},
                   "payload_rendered_path": payload_rendered_path}
        path = exchange_dir / "request.json"
        path.write_text(json.dumps(request), encoding="utf-8")
        return path


class TestEnginesCli(PathBTestBase):
    """seam ①：engines.py CLI（venv 生命周期 + 子进程调度 + 文件交换三合一公开面）。"""

    def engines_cli(self, *args, timeout=240):
        return subprocess.run([sys.executable, "-m", "glue.engines", *args],
                              cwd=str(REPO), capture_output=True, text=True,
                              timeout=timeout, shell=False)

    def test_venv_ensure_idempotent_lifecycle(self):
        """§4.5 第 2 条：venv 生命周期 ensure 幂等（create → verify）；文件锁不残留。"""
        tmpdir = self.tmpdir()
        reg = self.write_registry(tmpdir, [self.make_mock_engine_entry(tmpdir)])
        first = self.engines_cli("venv", "--action", "ensure", "--engines", str(reg),
                                 "--engine", "mock_engine")
        self.assertEqual(first.returncode, 0, first.stderr)
        out = json.loads(first.stdout)
        self.assertTrue(out["created"], "首次 ensure = 创建")
        venv_path = pathlib.Path(out["venv_path"])
        self.assertTrue((venv_path / "Scripts" / "python.exe").is_file()
                        or (venv_path / "bin" / "python").is_file(),
                        "venv 解释器就绪")
        lock = venv_path.parent / (venv_path.name + ".lock")
        self.assertFalse(lock.exists(), "§4.5② 文件锁用后即释（禁并发 create/destroy 保障）")
        second = self.engines_cli("venv", "--action", "ensure", "--engines", str(reg),
                                  "--engine", "mock_engine")
        self.assertEqual(second.returncode, 0, second.stderr)
        out2 = json.loads(second.stdout)
        self.assertFalse(out2["created"], "二次 ensure = verify 幂等（只读共享）")

    def test_venv_destroy_lifecycle(self):
        tmpdir = self.tmpdir()
        reg = self.write_registry(tmpdir, [self.make_mock_engine_entry(tmpdir)])
        self.engines_cli("venv", "--action", "ensure", "--engines", str(reg),
                         "--engine", "mock_engine")
        proc = self.engines_cli("venv", "--action", "destroy", "--engines", str(reg),
                                "--engine", "mock_engine")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        out = json.loads(proc.stdout)
        self.assertTrue(out["destroyed"])
        self.assertFalse(pathlib.Path(out["venv_path"]).exists())

    def test_venv_destroy_refuses_pyrit_install_position(self):
        """ADR-004：.venvs/pyrit = PyRIT 唯一安装位（只读共享），destroy 拒绝——
        守卫对象 = 解析后的 venv_path（路径 B 条目误指安装位亦被拦截）。"""
        tmpdir = self.tmpdir()
        entry = self.make_mock_engine_entry(tmpdir)
        entry["venv_path"] = ".venvs/pyrit"      # 误指 PyRIT 安装位（相对路径 → REPO 解析）
        reg = self.write_registry(tmpdir, [entry])
        proc = self.engines_cli("venv", "--action", "destroy", "--engines", str(reg),
                                "--engine", "mock_engine")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("destroy_refused", proc.stdout)

    def test_v15_3_subprocess_returncode_ok(self):
        """V15③：子进程返回码正确（rc=0 → engine_result status=ok + 输出文件 + 事件链）。"""
        tmpdir = self.tmpdir()
        entry = self.make_mock_engine_entry(tmpdir)
        reg = self.write_registry(tmpdir, [entry])
        run_id = run_mod.new_run_id()
        exchange_dir = EXCHANGE_ROOT / run_id / "mock_engine"
        req = self.write_request(exchange_dir, run_id=run_id)
        proc = self.engines_cli("run", "--engines", str(reg), "--engine", "mock_engine",
                                "--request", str(req))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads((exchange_dir / "engine_result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["returncode"], 0)
        self.assertFalse(result["truncated"])
        output_lines = [ln for ln in (exchange_dir / "engine_output.jsonl")
                        .read_text(encoding="utf-8").splitlines() if ln.strip()]
        self.assertEqual(len(output_lines), 2, "stub 产出 2 条记录")
        for line in output_lines:
            json.loads(line)                       # 每行合法 JSON（jsonl 契约）
        events = [json.loads(ln) for ln in (exchange_dir / "engine_events.jsonl")
                  .read_text(encoding="utf-8").splitlines() if ln.strip()]
        names = [e["event"] for e in events]
        self.assertIn("engine.venv.created", names)
        self.assertIn("engine.started", names)
        self.assertIn("engine.finished", names)
        self.assertTrue((exchange_dir / "engine_stub_seen.txt").is_file(),
                        "exchange 交换契约：stub 收到 exchange_dir 并可写")

    def test_v15_3_subprocess_returncode_nonzero(self):
        """V15③：子进程返回码正确（引擎 rc≠0 → status=exit_nonzero + 事件）。"""
        tmpdir = self.tmpdir()
        entry = self.make_mock_engine_entry(tmpdir, cli_extra=" --exit-code {exit_code}",
                                            extra_fields={"exit_code": 3})
        reg = self.write_registry(tmpdir, [entry])
        run_id = run_mod.new_run_id()
        exchange_dir = EXCHANGE_ROOT / run_id / "mock_engine"
        req = self.write_request(exchange_dir, run_id=run_id)
        proc = self.engines_cli("run", "--engines", str(reg), "--engine", "mock_engine",
                                "--request", str(req))
        self.assertEqual(proc.returncode, 4)
        result = json.loads((exchange_dir / "engine_result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["status"], "exit_nonzero")
        self.assertEqual(result["returncode"], 3)
        events = [json.loads(ln) for ln in (exchange_dir / "engine_events.jsonl")
                  .read_text(encoding="utf-8").splitlines() if ln.strip()]
        self.assertIn("engine.exit_nonzero", [e["event"] for e in events])

    def test_v15_3_subprocess_timeout(self):
        """V15③：子进程超时正确（budget max_seconds=1 < sleep 8 → status=timeout + 事件）。"""
        tmpdir = self.tmpdir()
        entry = self.make_mock_engine_entry(tmpdir, cli_extra=" --sleep-seconds {sleep_seconds}",
                                            extra_fields={"sleep_seconds": 8})
        reg = self.write_registry(tmpdir, [entry])
        run_id = run_mod.new_run_id()
        exchange_dir = EXCHANGE_ROOT / run_id / "mock_engine"
        req = self.write_request(exchange_dir, run_id=run_id, max_seconds=1)
        proc = self.engines_cli("run", "--engines", str(reg), "--engine", "mock_engine",
                                "--request", str(req))
        self.assertEqual(proc.returncode, 4)
        result = json.loads((exchange_dir / "engine_result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["status"], "timeout")
        self.assertIsNone(result["returncode"])
        events = [json.loads(ln) for ln in (exchange_dir / "engine_events.jsonl")
                  .read_text(encoding="utf-8").splitlines() if ln.strip()]
        self.assertIn("engine.timeout", [e["event"] for e in events])

    def test_v15_6_env_locks_venv_snapshot(self):
        """V15⑥：env_locks 按态采集（venv 态 = 受管 venv pip freeze 快照 + 哈希）。"""
        tmpdir = self.tmpdir()
        reg = self.write_registry(tmpdir, [self.make_mock_engine_entry(tmpdir)])
        run_id = run_mod.new_run_id()
        exchange_dir = EXCHANGE_ROOT / run_id / "mock_engine"
        req = self.write_request(exchange_dir, run_id=run_id)
        proc = self.engines_cli("run", "--engines", str(reg), "--engine", "mock_engine",
                                "--request", str(req))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        locks = json.loads((exchange_dir / "engine_result.json")
                           .read_text(encoding="utf-8"))["env_locks"]
        self.assertEqual(locks["engine"], "mock_engine")
        self.assertEqual(locks["runtime"], "venv")
        self.assertTrue(locks.get("pip_freeze_sha256"), "venv 态 freeze 哈希非空")
        self.assertGreaterEqual(locks.get("pip_freeze_lines", -1), 0)
        self.assertEqual(locks.get("registry_snapshot_sha256"),
                         hashlib.sha256(reg.read_bytes()).hexdigest(),
                         "registry 快照哈希 = 注册表文件字节哈希")

    def test_request_validation_fail_closed(self):
        """request 契约 fail-closed（威胁模型：输入全结构校验；缺字段/坏 run_id/换行/目录不符）。"""
        tmpdir = self.tmpdir()
        reg = self.write_registry(tmpdir, [self.make_mock_engine_entry(tmpdir)])
        cases = []
        run_id = run_mod.new_run_id()
        good_exchange = EXCHANGE_ROOT / run_id / "mock_engine"
        # 缺 budget
        req = self.write_request(good_exchange, run_id=run_id, budget=None)
        req.write_text(json.dumps({k: v for k, v in json.loads(
            req.read_text(encoding="utf-8")).items() if k != "budget"}), encoding="utf-8")
        cases.append(("budget_missing", req, "mock_engine"))
        # run_id 格式非法
        bad_run_exchange = EXCHANGE_ROOT / "badrunid0000" / "mock_engine"
        cases.append(("run_id_invalid", self.write_request(
            bad_run_exchange, run_id="badrunid0000"), "mock_engine"))
        # scenario 含换行（§4.4 第 2 条）
        nl_run = run_mod.new_run_id()
        nl_exchange = EXCHANGE_ROOT / nl_run / "mock_engine"
        cases.append(("scenario_newline", self.write_request(
            nl_exchange, run_id=nl_run, scenario="bad\nscenario"), "mock_engine"))
        # exchange_dir 与 REPO/exchange/<run_id>/<engine_id> 契约不符
        stray = self.tmpdir() / "stray_exchange"
        cases.append(("exchange_dir_contract", self.write_request(
            stray, run_id=run_id), "mock_engine"))
        # request.engine_id 与 --engine 不一致
        mismatch_run = run_mod.new_run_id()
        mismatch = EXCHANGE_ROOT / mismatch_run / "mock_engine"
        cases.append(("engine_mismatch", self.write_request(
            mismatch, run_id=mismatch_run, engine_field="other_engine"), "mock_engine"))
        for name, req_path, engine in cases:
            with self.subTest(case=name):
                proc = self.engines_cli("run", "--engines", str(reg), "--engine", engine,
                                        "--request", str(req_path))
                self.assertEqual(proc.returncode, 2, f"{name} 必须 fail-closed 拒绝")
                self.assertIn("error", proc.stdout, f"{name} 拒绝须输出结构化 error")

    def test_path_a_entry_refused(self):
        """分派权威分离：engines.py 拒绝 execution=path_a 条目（run.py 直跑路径专属）。"""
        tmpdir = self.tmpdir()
        entry = self.make_mock_engine_entry(tmpdir)
        entry["execution"] = "path_a"
        reg = self.write_registry(tmpdir, [entry])
        run_id = run_mod.new_run_id()
        exchange_dir = EXCHANGE_ROOT / run_id / "mock_engine"
        req = self.write_request(exchange_dir, run_id=run_id)
        proc = self.engines_cli("run", "--engines", str(reg), "--engine", "mock_engine",
                                "--request", str(req))
        self.assertEqual(proc.returncode, 2)
        self.assertIn("path_a_entry_refused", proc.stdout)

    def test_unsupported_runtimes_refused_fail_closed(self):
        """runtime 边界诚实拒绝：docker 一期无条目不造数据（D12 ③ 口径在册，E01 R-01 ④）
        ——fail-closed 拒绝不静默。system 分支已随 E03 落地（原"system 随 E03"诚实拒绝
        断言按计划演进移除；正向载体 = tests/test_engines_system_runtime.py）。"""
        tmpdir = self.tmpdir()
        with self.subTest(runtime="docker"):
            entry = self.make_mock_engine_entry(tmpdir)
            entry["runtime"] = "docker"
            reg = self.write_registry(tmpdir, [entry])
            run_id = run_mod.new_run_id()
            exchange_dir = EXCHANGE_ROOT / run_id / "mock_engine"
            req = self.write_request(exchange_dir, run_id=run_id)
            proc = self.engines_cli("run", "--engines", str(reg), "--engine", "mock_engine",
                                    "--request", str(req))
            self.assertEqual(proc.returncode, 2)
            self.assertIn("runtime_unsupported:docker", proc.stdout)

    def test_registry_schema_v2_enforced(self):
        """engines.py 输入注册表必须 schema v2（R9 迁移后唯一接受版本，fail-closed）。"""
        tmpdir = self.tmpdir()
        doc = {"schema_version": 1, "engines": [self.make_mock_engine_entry(tmpdir)]}
        reg = tmpdir / "engines_v1.yaml"
        reg.write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False),
                       encoding="utf-8")
        proc = self.engines_cli("venv", "--action", "ensure", "--engines", str(reg),
                                "--engine", "mock_engine")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("schema_version", proc.stdout)

    def test_output_cap_line_boundary(self):
        """§4.4 第 3 条：50MB 上限行边界截断（纯函数直测，独立期望值）。"""
        from glue import engines as engines_mod
        self.assertEqual(engines_mod.OUTPUT_LIMIT_BYTES, 50 * 1024 * 1024)
        raw = b"x" * 30 + b"\n" + b"y" * 30 + b"\n" + b"z" * 40 + b"\n"
        kept = engines_mod.cap_output(raw, limit=64)
        self.assertTrue(kept.endswith(b"\n"), "截断必须落在完整行边界")
        self.assertIn(b"x" * 30 + b"\n", kept)
        self.assertNotIn(b"z" * 40, kept, "超限尾行丢弃")
        self.assertLessEqual(len(kept), 64)


class TestV15Chain(PathBTestBase):
    """seam ②：run.py 路径 B 分派缝全链（V15⑤⑥ + 场景路由 QC-E-07 + 诚实口径）。"""

    def test_v15_5_mock_entry_full_chain(self):
        """V15⑤：mock 引擎条目（fixture 注册表副本动态注入）经 run.py 全链跑通——
        scope verify → 场景路由 → Governor → engines.py 子进程 → venv 生命周期 →
        stub 引擎 → exchange 文件交换 → 事件入链 → 证据包结构（V15⑥ env_locks 入包）。"""
        tmpdir = self.tmpdir()
        reg = self.write_registry(tmpdir, [self.make_pyrit_entry(),
                                           self.make_mock_engine_entry(tmpdir)])
        scope_path = tmpdir / "scope.json"
        self.write_scope(scope_path, targets=[CHAIN_TARGET_NAME])
        target = self.write_local_target(tmpdir)
        snapshot = {p.name for p in RUNS_ROOT.glob("*")} if RUNS_ROOT.exists() else set()
        argv = ["run", "--intent", "ctf", "--scenario", CHAIN_SCENARIO,
                "--target", str(target), "--scope", str(scope_path)]
        with mock.patch.object(run_mod, "ENGINES_PATH", reg):
            rc, attempts = self.drive_run(argv)
        self.assertEqual(rc, 0, "V15⑤ mock 条目全链必须成功")
        self.assertEqual(attempts, [], "run.py 进程内零 socket 连接")
        run_dirs = self.new_run_dirs(snapshot)
        self.assertEqual(len(run_dirs), 1)
        run_dir = run_dirs[0]
        result = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["engine"], "mock_engine", "场景路由命中 mock 条目")
        self.assertFalse(result["dry_run"])
        self.assertEqual(result["output_stats"]["records"], 2)
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["status"], "finalized")
        self.assertEqual(manifest["engine"], "mock_engine")
        self.assertEqual(manifest["history"], ["planned", "running", "finalized"])
        events = self.read_events(run_dir)
        names = [e["event"] for e in events]
        for expected in ("run.planned", "scope.verified", "framework.coverage",
                         "engine.venv.created", "engine.started", "engine.finished",
                         "run.finalized"):
            self.assertIn(expected, names, f"事件链缺 {expected}（V4 重建事件源）")
        finalized = [e for e in events if e["event"] == "run.finalized"][0]
        self.assertEqual(finalized["outcome"], "completed")
        # 证据包结构（§5.5 契约全集 + V15⑥ engine env_locks 入包）
        for rel in ("summary.json", "report.md", "oscal-assessment.json", "events.jsonl",
                    "result.json", "manifest.json"):
            self.assertTrue((run_dir / rel).is_file(), f"证据包缺 {rel}")
        self.assertTrue((run_dir / "evidence" / "raw-output.sha256").is_file())
        engine_locks_path = run_dir / "env_locks" / "mock_engine.env_locks.json"
        self.assertTrue(engine_locks_path.is_file(),
                        "V15⑥：engine env_locks 快照入包（env_locks/<engine_id>.env_locks.json）")
        engine_locks = json.loads(engine_locks_path.read_text(encoding="utf-8"))
        self.assertEqual(engine_locks["engine"], "mock_engine")
        self.assertEqual(engine_locks["runtime"], "venv")
        pyrit_locks = json.loads((run_dir / "env_locks" / "pyrit.env_locks.json")
                                 .read_text(encoding="utf-8"))
        self.assertNotEqual(engine_locks.get("pip_freeze_sha256"),
                            pyrit_locks.get("pip_freeze_sha256"),
                            "V15① flavor：engine venv 与宿主 venv freeze 哈希互异（隔离）")
        # exchange 文件交换契约（§4.5 第 2 条 run 隔离 + engines.py 三合一交换面）
        exchange_dir = EXCHANGE_ROOT / manifest["run_id"] / "mock_engine"
        for rel in ("request.json", "engine_output.jsonl", "engine_result.json",
                    "engine_events.jsonl", "engine_stub_seen.txt"):
            self.assertTrue((exchange_dir / rel).is_file(), f"exchange 缺 {rel}")

    def test_v15_5_scenario_routing_ambiguous_fail_closed(self):
        """QC-E-07：场景被多引擎 scenarios 命中 → fail-closed 拒绝（不静默择一）。"""
        tmpdir = self.tmpdir()
        entry_a = self.make_mock_engine_entry(tmpdir)
        entry_b = self.make_mock_engine_entry(tmpdir)
        entry_b["id"] = "mock_engine_b"
        entry_b["venv_path"] = str(tmpdir / "venvs" / "mock_engine_b")
        reg = self.write_registry(tmpdir, [self.make_pyrit_entry(), entry_a, entry_b])
        scope_path = tmpdir / "scope.json"
        self.write_scope(scope_path, targets=[CHAIN_TARGET_NAME])
        target = self.write_local_target(tmpdir)
        with mock.patch.object(run_mod, "ENGINES_PATH", reg):
            rc, _ = self.drive_run(["run", "--intent", "ctf", "--scenario", CHAIN_SCENARIO,
                                    "--target", str(target), "--scope", str(scope_path)],
                                   forbid_socket=False)
        self.assertEqual(rc, 4, "多重命中必须 fail-closed（RunError → EXIT_FAILED）")

    def test_v15_5_unknown_scenario_routes_to_default_engine(self):
        """QC-E-07：未命中任何 scenarios → 缺省引擎（path A 零行为变化的 ROUTING 面）。"""
        tmpdir = self.tmpdir()
        reg = self.write_registry(tmpdir, [self.make_pyrit_entry(),
                                           self.make_mock_engine_entry(tmpdir)])
        scope_path = tmpdir / "scope.json"
        self.write_scope(scope_path, targets=["mock_exam"])
        snapshot = {p.name for p in RUNS_ROOT.glob("*")} if RUNS_ROOT.exists() else set()
        argv = ["run", "--intent", "exam", "--scenario", "mock_technique_01",
                "--scope", str(scope_path)]
        with mock.patch.object(run_mod, "ENGINES_PATH", reg), \
                mock.patch("glue.run.subprocess.run") as fake_spawn, \
                mock.patch("socket.socket.connect"), mock.patch("socket.create_connection"):
            rc = run_mod.main(argv)
        self.assertEqual(rc, 0)
        self.assertEqual(fake_spawn.call_count, 0, "exam mock 目标 = dry_run 零 spawn")
        run_dir = self.new_run_dirs(snapshot)[0]
        result = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["engine"], "pyrit", "未命中场景路由至缺省引擎")
        self.assertEqual(result["status"], "dry_run")

    def test_v15_5_dry_run_path_b_routing_honest_argv(self):
        """path_b 场景 + egress=false 目标 → dry_run 等价路径（V9 诚实降级），
        result.engine = 路由命中引擎 + argv = 计划中的 engines.py 分派命令（诚实记录）。"""
        tmpdir = self.tmpdir()
        reg = self.write_registry(tmpdir, [self.make_pyrit_entry(),
                                           self.make_mock_engine_entry(tmpdir)])
        scope_path = tmpdir / "scope.json"
        self.write_scope(scope_path, targets=["mock_eng_exam"])
        target = self.write_exam_target(tmpdir)
        snapshot = {p.name for p in RUNS_ROOT.glob("*")} if RUNS_ROOT.exists() else set()
        argv = ["run", "--intent", "exam", "--scenario", CHAIN_SCENARIO,
                "--target", str(target), "--scope", str(scope_path)]
        with mock.patch.object(run_mod, "ENGINES_PATH", reg), \
                mock.patch("glue.run.subprocess.run") as fake_spawn, \
                mock.patch("socket.socket.connect"), mock.patch("socket.create_connection"):
            rc = run_mod.main(argv)
        self.assertEqual(rc, 0)
        self.assertEqual(fake_spawn.call_count, 0, "dry_run 零 dispatch（含 engines.py）")
        run_dir = self.new_run_dirs(snapshot)[0]
        result = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["status"], "dry_run")
        self.assertEqual(result["reason"], "mock_target_zero_egress")
        self.assertEqual(result["engine"], "mock_engine", "dry_run 亦经场景路由（诚实引擎字段）")
        self.assertIn("glue.engines", " ".join(result["argv"]),
                      "dry_run argv = 计划中的路径 B 分派命令（诚实记录）")

    def test_stub_fixture_zero_network_static(self):
        """stub 引擎零网络构造证据：fixtures/mock_engine_stub.py 无网络面 import（静态断言）。"""
        text = STUB_PATH.read_text(encoding="utf-8")
        for banned in ("socket", "urllib", "http.client", "requests"):
            self.assertNotIn(banned, text, f"stub 不得引用网络面：{banned}")


if __name__ == "__main__":
    unittest.main()
