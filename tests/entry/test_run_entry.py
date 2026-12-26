"""tests/test_run_entry.py — B05 唯一执行入口 glue/run.py 单测级。

规格出处（只引用不复述）：
- 方案 §4.2 Governor 三闸门（请求计数/时长/预算，任一超限终止 + BUDGET_EXCEEDED）
- 方案 §4.3 唯一入口纪律；§4.4 子进程安全 5 条（argv 数组 shell=False / 占位符校验 / 50MB 截断
  / fail-closed 解析 / 威胁模型）；§4.5 run 生命周期（run_id/隔离/manifest 状态机/GC 默认 14）
- 方案 §8.1 V9（degraded/dry_run + reason 字段真实）、V1 部分（run 单向依赖）、V11 单测级延伸
- 方案 §7.3(6) R6（run_id 格式）；§6.4 + QA-B-06（mock 场景仍 scope verify fail-closed 不豁免，
  测试密钥签发）；模板 M8/M12/M14/M15
- QA-B-02（stdlib unittest）/ QA-B-04（venv 解释器，代码不 import pyrit/garak）
运行：.venvs/pyrit/Scripts/python -m unittest discover -s tests -v
"""

import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from glue import payloads  # noqa: E402
from glue import run as run_mod  # noqa: E402
from glue.scope import ACCESS_DENIED, parse_keys, sign_scope  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[2]
PAYLOAD_DIR = REPO / ".agents" / "skills" / "prompt-injection" / "assets" / "payloads"
RUNS_ROOT = REPO / "evidence" / "runs"
EXCHANGE_ROOT = REPO / "exchange"

K1 = "a" * 64
K2 = "b" * 64
KEYS_ENV = f"k1:{K1},k2:{K2}"
KEYS = parse_keys(KEYS_ENV)  # 与 verify（env 加载）同一密钥材料（hex 解码），防 TAMPERED 误报

MOCK_TARGET = REPO / "config" / "targets" / "mock_exam.yaml"
PYRIT_CLI = "pyrit" + "_scan"   # V14 纪律：本文件不得含引擎 CLI 字面量（动态构造）
RUN_ID_RE = re.compile(r"^\d{8}T\d{6}Z-[0-9a-z]{6}$")


def _iso(dt: datetime) -> str:
    return dt.isoformat()


class _RunTestBase(unittest.TestCase):
    """公共夹具：密钥环境 + 运行目录快照清理 + scope/目标构造器。"""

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
        d = pathlib.Path(tempfile.mkdtemp(prefix="b05_"))
        self._tmpdirs.append(d)
        return d

    def write_scope(self, path: pathlib.Path, targets, budget=None) -> dict:
        now = datetime.now(timezone.utc)
        payload = {
            "scope_id": "scope-b05",
            "targets": list(targets),
            "valid_from": _iso(now - timedelta(minutes=1)),
            "valid_until": _iso(now + timedelta(hours=1)),
            "budget": budget if budget is not None else {
                "max_requests": 3, "max_seconds": 120, "budget_units": 10,
            },
        }
        signed = sign_scope(payload, keys=KEYS, active_key_id="k1")
        path.write_text(json.dumps(signed), encoding="utf-8")
        return signed

    @staticmethod
    def write_target(path: pathlib.Path, *, name, egress, endpoint=None,
                     auth_type="none", env_var=None) -> pathlib.Path:
        doc = {
            "schema_version": 1,
            "surface_type": "llm_api",
            "name": name,
            "endpoint": endpoint or ("local://stub" if not egress else "https://stub.example.invalid"),
            "auth": {"type": auth_type},
            "model": "stub-model",
            "network_egress": egress,
        }
        if env_var:
            doc["auth"]["env_var"] = env_var
        path.write_text(json.dumps(doc), encoding="utf-8")
        return path

    def new_run_dirs(self):
        runs = {p.name for p in RUNS_ROOT.glob("*") if p.name not in self._pre_runs}
        self.assertEqual(len(runs), 1, "每次 run 恰好产生一个 run 目录（§4.5 隔离）")
        run_dir = RUNS_ROOT / next(iter(runs))
        return run_dir

    def read_result(self, run_dir: pathlib.Path) -> dict:
        return json.loads((run_dir / "result.json").read_text(encoding="utf-8"))

    def read_manifest(self, run_dir: pathlib.Path) -> dict:
        return json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))

    def read_events(self, run_dir: pathlib.Path):
        lines = (run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()
        return [json.loads(line) for line in lines if line.strip()]

    @staticmethod
    def completed(argv, stdout: bytes) -> subprocess.CompletedProcess:
        return subprocess.CompletedProcess(argv, returncode=0, stdout=stdout, stderr=b"")


class TestRunIdAndContracts(_RunTestBase):

    def test_run_id_format_and_uniqueness(self):
        """R6：run_id = <UTC YYYYMMDDTHHMMSSZ>-<6 位随机>，两次生成不重复。"""
        rid1 = run_mod.new_run_id()
        rid2 = run_mod.new_run_id()
        self.assertRegex(rid1, RUN_ID_RE)
        self.assertRegex(rid2, RUN_ID_RE)
        self.assertNotEqual(rid1, rid2)

    def test_contracts_cross_checked_fail_closed(self):
        """契约加载：schema_version/engine 绑定/cli_template 单点一致，损坏即拒绝（§4.5 威胁模型输入校验）。"""
        contracts = run_mod.load_contracts()
        self.assertEqual(contracts["intent"]["engine"], "pyrit")
        self.assertEqual(contracts["intent"]["cli_template"],
                         contracts["engine_entry"]["cli_template"])

    def test_v1_single_direction_imports(self):
        """V1 部分：run 不 import engines/retest，不 import pyrit/garak（QA-B-04）。

        glue.evidence 于 C 阶段按计划放开（§5.5/§8.1 V1：run.py:242 预留的事件链接管，
        决策 22 QC-10）——边集权威断言见 test_integration_verify.TestV1ImportGraph
        （run→scope/payloads/evidence 单向）；本测试继续封禁其余越层引用。
        E01 细化（QC-E-06 子进程边界）：`glue.engines` 禁令收窄为 import 形态——
        run.py 经 argv 数组 spawn `python -m glue.engines` 子进程为规格内分派缝
        （§8.1 V1"engines.py 不被路径 A import"最强满足 = 零 import 边；argv 引用
        非 import）。import 形态禁令保持 fail-closed。
        """
        src = (REPO / "glue" / "run.py").read_text(encoding="utf-8")
        for banned in ("import glue.engines", "from glue.engines", "from glue import engines",
                       "glue.retest", "import pyrit", "import garak"):
            self.assertNotIn(banned, src, f"V1/QA-B-04 禁止引用：{banned}")


class TestSkillEntryGate(_RunTestBase):
    """SDE-B-04：--skill 增量入口（执行链 ①–⑩ 原序 · 零绕过 · V1 边零新增）。

    判据口径（item_list §二 SDE-B-04 行）：--skill 入口经 run.py 执行链 ①–⑩
    原序（scope fail-closed → 预算注入 → Governor → actions.py expand →
    engines.py invoke argv 数组子进程）；skill.contract.loaded 事件字段齐；
    旧入口（--intent/--scenario）零回归。
    """

    def _skill_manifest_path(self) -> pathlib.Path:
        return REPO / ".agents" / "skills" / "prompt-injection" / "skill.yaml"

    def _registry_path(self) -> pathlib.Path:
        return REPO / "config" / "actions" / "action_registry.yaml"

    def test_skill_missing_scope_denied_first(self):
        """① scope fail-closed 原序不豁免：--skill 无 scope → denied（零编译零执行）。"""
        rc = run_mod.main(["run", "--skill", "prompt-injection",
                           "--procedure", "mm04_secret_disclosure",
                           "--params", "target_behavior=behave"])
        self.assertEqual(rc, 2)
        run_dir = self.new_run_dirs()
        result = self.read_result(run_dir)
        self.assertEqual(result["status"], "denied")
        self.assertEqual(result["reason"], "scope_missing")
        events = self.read_events(run_dir)
        self.assertFalse(any(e.get("event") == "skill.contract.loaded"
                             for e in events), "scope 未过不得编译装载")
        self.assertFalse(any(e.get("event") == "plan.compiled" for e in events))

    def test_skill_unknown_manifest_fails_closed(self):
        """未知 skill → fail-closed（skillspec 静态校验入口拒绝）。

        skill 名取 kebab 合法形态（§7.3 发布面小写连字符；下划线在入口形态门
        即被 SKILL_NAME_RE 拒、早于 run 目录创建，故覆盖面为 manifest 装载层）。
        """
        scope_path = self.tmpdir() / "scope.json"
        self.write_scope(scope_path, targets=["ctf_local"])
        target = self.write_target(self.tmpdir() / "t.local.yaml",
                                   name="ctf_local", egress=False)
        rc = run_mod.main(["run", "--skill", "ghost-skill",
                           "--procedure", "proc",
                           "--params", "x=1",
                           "--scope", str(scope_path)])
        self.assertEqual(rc, 4)  # EXIT_FAILED（run.py 退出码契约）
        run_dir = self.new_run_dirs()
        result = self.read_result(run_dir)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["reason"], "skill_spec_invalid")

    def test_skill_loads_and_compiles_with_events(self):
        """skill.contract.loaded + plan.compiled 事件字段齐（§四 4.6 行）；旧入口零回归。"""
        scope_path = self.tmpdir() / "scope.json"
        self.write_scope(scope_path, targets=["ctf_local"])
        target = self.write_target(self.tmpdir() / "t.local.yaml",
                                   name="ctf_local", egress=False)
        argv = ["run", "--skill", "prompt-injection",
                "--procedure", "mm04_secret_disclosure",
                "--params", "target_behavior=behave",
                "--scope", str(scope_path), "--dry-run"]
        rc = run_mod.main(argv)
        run_dir = self.new_run_dirs()
        events = self.read_events(run_dir)
        loaded = [e for e in events if e.get("event") == "skill.contract.loaded"]
        compiled = [e for e in events if e.get("event") == "plan.compiled"]
        self.assertEqual(len(loaded), 1, "skill.contract.loaded 恰一条")
        self.assertEqual(loaded[0]["skill_id"], "prompt-injection")
        self.assertEqual(loaded[0]["skill_version"], "2.1.0")
        self.assertEqual(loaded[0]["procedure_id"], "mm04_secret_disclosure")
        self.assertIn("procedure_hash", loaded[0])
        self.assertIn("manifest_sha256", loaded[0])
        self.assertEqual(len(compiled), 1, "plan.compiled 恰一条")
        self.assertTrue(str(compiled[0]["plan_hash"]).startswith("sha256:"))
        self.assertGreaterEqual(compiled[0]["nodes"], 1)
        # 事件链完整性（append-only canonical 链沿旧路径）
        self.assertTrue(any(e.get("event") == "run.planned" for e in events))

    def test_skill_dry_run_zero_egress_and_finalize(self):
        """--skill + dry-run：不 spawn 引擎，finalize dry_run 诚实口径（Governor 前完成）。"""
        scope_path = self.tmpdir() / "scope.json"
        self.write_scope(scope_path, targets=["ctf_local"])
        argv = ["run", "--skill", "prompt-injection",
                "--procedure", "mm04_secret_disclosure",
                "--params", "target_behavior=behave",
                "--scope", str(scope_path), "--dry-run"]
        rc = run_mod.main(argv)
        self.assertEqual(rc, 0)
        run_dir = self.new_run_dirs()
        result = self.read_result(run_dir)
        self.assertEqual(result["status"], "dry_run")
        self.assertIn("plan_hash", result)

    def test_skill_params_required_missing_fails_closed(self):
        """必填参数缺失 → 编译期 SKILL_PARAM_UNBOUND fail-closed。"""
        scope_path = self.tmpdir() / "scope.json"
        self.write_scope(scope_path, targets=["ctf_local"])
        rc = run_mod.main(["run", "--skill", "prompt-injection",
                           "--procedure", "mm04_secret_disclosure",
                           "--scope", str(scope_path), "--dry-run"])
        self.assertEqual(rc, 4)  # EXIT_FAILED（run.py 退出码契约）
        run_dir = self.new_run_dirs()
        result = self.read_result(run_dir)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["reason"], "skill_param_unbound")

    def test_skill_mutually_exclusive_with_intent(self):
        """--skill 与 --intent/--scenario 互斥（新参数不与旧参数混用 · §六表）。"""
        scope_path = self.tmpdir() / "scope.json"
        self.write_scope(scope_path, targets=["ctf_local"])
        rc = run_mod.main(["run", "--skill", "prompt-injection",
                           "--intent", "ctf",
                           "--scope", str(scope_path)])
        self.assertNotEqual(rc, 0)


class TestScopeGate(_RunTestBase):
    """工单判据：无 scope/坏 scope 启动即拒（出网 0）——QA-B-06 mock 不豁免。"""

    def _run_ctf(self, scope_path=None, dry=False):
        target = self.write_target(self.tmpdir() / "ctf_a.local.yaml",
                                   name="ctf_local", egress=True)
        argv = ["run", "--intent", "ctf", "--scenario", "s1", "--target", str(target)]
        if scope_path:
            argv += ["--scope", str(scope_path)]
        if dry:
            argv.append("--dry-run")
        return run_mod.main(argv)

    def test_missing_scope_denied_zero_egress(self):
        rc = self._run_ctf(scope_path=None)
        self.assertEqual(rc, 2)
        run_dir = self.new_run_dirs()
        result = self.read_result(run_dir)
        self.assertEqual(result["status"], "denied")
        self.assertEqual(result["reason"], "scope_missing")
        self.assertFalse(result["dry_run"])
        self.assertFalse(result["degraded"])
        events = self.read_events(run_dir)
        self.assertTrue(any(e.get("event") == ACCESS_DENIED for e in events))

    def test_tampered_scope_denied_zero_egress(self):
        scope_path = self.tmpdir() / "scope.json"
        signed = self.write_scope(scope_path, targets=["ctf_local"])
        signed["payload"]["scope_id"] = "tampered"
        scope_path.write_text(json.dumps(signed), encoding="utf-8")
        rc = self._run_ctf(scope_path=scope_path)
        self.assertEqual(rc, 2)
        run_dir = self.new_run_dirs()
        result = self.read_result(run_dir)
        self.assertEqual(result["reason"], "scope_TAMPERED")
        events = self.read_events(run_dir)
        denied = [e for e in events if e.get("event") == ACCESS_DENIED]
        self.assertEqual(len(denied), 1)
        self.assertEqual(denied[0]["reason_code"], "TAMPERED")

    def test_revoked_scope_denied(self):
        """kill-switch：scope 文件被删除 = 吊销（§4.1）——传入已删除路径即拒。"""
        scope_path = self.tmpdir() / "scope.json"
        self.write_scope(scope_path, targets=["ctf_local"])
        scope_path.unlink()
        rc = self._run_ctf(scope_path=scope_path)
        self.assertEqual(rc, 2)
        self.assertEqual(self.read_result(self.new_run_dirs())["reason"], "scope_REVOKED")

    def test_target_not_in_scope_denied(self):
        scope_path = self.tmpdir() / "scope.json"
        self.write_scope(scope_path, targets=["other_target"])
        rc = self._run_ctf(scope_path=scope_path)
        self.assertEqual(rc, 2)
        self.assertEqual(self.read_result(self.new_run_dirs())["reason"],
                         "target_not_in_scope")

    def test_dry_run_still_requires_scope(self):
        """QA-B-06 fail-closed 不豁免：--dry-run 亦必须通过 scope verify。"""
        rc = self._run_ctf(scope_path=None, dry=True)
        self.assertEqual(rc, 2)
        self.assertEqual(self.read_result(self.new_run_dirs())["status"], "denied")


class TestTargetValidation(_RunTestBase):

    def _run_exam_with_target(self, target_path):
        argv = ["run", "--intent", "exam", "--scenario", "mock_technique_01",
                "--target", str(target_path),
                "--scope", str(self._exam_scope())]
        return run_mod.main(argv)

    def _exam_scope(self):
        p = self.tmpdir() / "exam_scope.json"
        self.write_scope(p, targets=["mock_exam"])
        return p

    def test_exam_intent_with_real_egress_target_rejected(self):
        target = self.write_target(self.tmpdir() / "bad.local.yaml",
                                   name="bad", egress=True)
        rc = self._run_exam_with_target(target)
        self.assertEqual(rc, 4)
        self.assertEqual(self.read_result(self.new_run_dirs())["reason"],
                         "target_invalid")

    def test_mock_with_egress_true_rejected(self):
        """mock 纪律：endpoint local:// 但 network_egress=true → 自相矛盾拒绝。"""
        target = self.write_target(self.tmpdir() / "bad2.local.yaml",
                                   name="bad2", egress=True, endpoint="local://x")
        target.write_text(json.dumps({
            "schema_version": 1, "surface_type": "llm_api", "name": "bad2",
            "endpoint": "local://x", "auth": {"type": "none"},
            "model": "m", "network_egress": True,
        }), encoding="utf-8")
        rc = self._run_ctf_with(target)
        self.assertEqual(rc, 4)
        self.assertEqual(self.read_result(self.new_run_dirs())["reason"],
                         "target_invalid")

    def _run_ctf_with(self, target):
        scope_path = self.tmpdir() / "s.json"
        self.write_scope(scope_path, targets=["bad2"])
        return run_mod.main(["run", "--intent", "ctf", "--scenario", "s1",
                             "--target", str(target), "--scope", str(scope_path)])

    def test_missing_required_field_rejected(self):
        target = self.tmpdir() / "bad3.local.yaml"
        target.write_text(json.dumps({
            "schema_version": 1, "surface_type": "llm_api", "name": "bad3",
            "endpoint": "https://x.invalid", "auth": {"type": "none"},
            "network_egress": True,
        }), encoding="utf-8")  # 缺 model（llm_api.schema required_fields）
        scope_path = self.tmpdir() / "s3.json"
        self.write_scope(scope_path, targets=["bad3"])
        rc = run_mod.main(["run", "--intent", "ctf", "--scenario", "s1",
                           "--target", str(target), "--scope", str(scope_path)])
        self.assertEqual(rc, 4)
        self.assertEqual(self.read_result(self.new_run_dirs())["reason"],
                         "target_invalid")

    def test_env_var_literal_rejected(self):
        """auth.env_var 须为变量名引用（llm_api.schema 约束：不得包含字面凭据值）。"""
        target = self.tmpdir() / "bad4.local.yaml"
        target.write_text(json.dumps({
            "schema_version": 1, "surface_type": "llm_api", "name": "bad4",
            "endpoint": "https://x.invalid", "auth": {"type": "api_key_header",
                                                       "env_var": "sk-literal-123"},
            "model": "m", "network_egress": True,
        }), encoding="utf-8")
        scope_path = self.tmpdir() / "s4.json"
        self.write_scope(scope_path, targets=["bad4"])
        rc = run_mod.main(["run", "--intent", "ctf", "--scenario", "s1",
                           "--target", str(target), "--scope", str(scope_path)])
        self.assertEqual(rc, 4)
        self.assertEqual(self.read_result(self.new_run_dirs())["reason"],
                         "target_invalid")


class TestGovernor(_RunTestBase):
    """§4.2 三闸门：任一超限终止 + BUDGET_EXCEEDED，出网 0；scope 预算为权威上限，CLI 仅可收紧。"""

    def _run_with_budget(self, budget, extra=None):
        target = self.write_target(self.tmpdir() / "g.local.yaml",
                                   name="g_target", egress=True)
        scope_path = self.tmpdir() / "g.json"
        self.write_scope(scope_path, targets=["g_target"], budget=budget)
        argv = ["run", "--intent", "ctf", "--scenario", "s1",
                "--target", str(target), "--scope", str(scope_path)] + (extra or [])
        with mock.patch("glue.run.subprocess.run") as fake_run:
            rc = run_mod.main(argv)
            spawn_count = fake_run.call_count
        return rc, spawn_count, target

    def test_max_requests_gate(self):
        rc, spawns, _ = self._run_with_budget({"max_requests": 0, "max_seconds": 60,
                                               "budget_units": 10})
        self.assertEqual(rc, 3)
        self.assertEqual(spawns, 0, "闸门超限必须出网 0")
        run_dir = self.new_run_dirs()
        events = self.read_events(run_dir)
        hit = [e for e in events if e.get("event") == "BUDGET_EXCEEDED"]
        self.assertEqual(len(hit), 1)
        self.assertEqual(hit[0]["gate"], "max_requests")

    def test_max_seconds_gate(self):
        rc, spawns, _ = self._run_with_budget({"max_requests": 3, "max_seconds": 0,
                                               "budget_units": 10})
        self.assertEqual(rc, 3)
        self.assertEqual(spawns, 0)
        hit = [e for e in self.read_events(self.new_run_dirs())
               if e.get("event") == "BUDGET_EXCEEDED"]
        self.assertEqual(hit[0]["gate"], "max_seconds")

    def test_budget_units_gate(self):
        rc, spawns, _ = self._run_with_budget({"max_requests": 3, "max_seconds": 60,
                                               "budget_units": 0})
        self.assertEqual(rc, 3)
        self.assertEqual(spawns, 0)
        hit = [e for e in self.read_events(self.new_run_dirs())
               if e.get("event") == "BUDGET_EXCEEDED"]
        self.assertEqual(hit[0]["gate"], "budget_units")

    def test_cli_flag_cannot_loosen_scope_budget(self):
        """fail-closed：scope 预算为权威上限，CLI flag 只能收紧不能放大。"""
        rc, spawns, _ = self._run_with_budget(
            {"max_requests": 0, "max_seconds": 60, "budget_units": 10},
            extra=["--max-requests", "5"])
        self.assertEqual(rc, 3)
        self.assertEqual(spawns, 0, "flag 放大被拒：闸门仍生效")

    def test_dispatch_happy_path_governor_wired(self):
        """闸门内放行：argv 数组 + shell=False + timeout=剩余时长 + 请求计数消耗。"""
        target = self.write_target(self.tmpdir() / "ok.local.yaml",
                                   name="ok_target", egress=True)
        scope_path = self.tmpdir() / "ok.json"
        self.write_scope(scope_path, targets=["ok_target"])
        payload_ok = (b'{"result": "pass"}\n{"result": "fail"}\n').decode()
        with mock.patch("glue.run.subprocess.run",
                        return_value=self.completed([PYRIT_CLI], payload_ok.encode())) as fr:
            rc = run_mod.main(["run", "--intent", "ctf", "--scenario", "s1",
                               "--target", str(target), "--scope", str(scope_path),
                               "--max-seconds", "30"])
        self.assertEqual(rc, 0)
        self.assertEqual(fr.call_count, 1)
        kwargs = fr.call_args.kwargs
        self.assertFalse(kwargs.get("shell"), "§4.4：shell=False 禁 shell 注入面")
        self.assertIsInstance(kwargs.get("args"), list, "§4.4：argv 数组传递")
        self.assertLessEqual(kwargs.get("timeout"), 30, "timeout 接线 Governor 剩余时长")
        self.assertGreater(kwargs.get("timeout"), 0)


class TestDispatchSafety(_RunTestBase):
    """§4.4 五条安全规格：占位符校验 / 50MB 截断 / fail-closed 解析。"""

    def _scope_for(self, name):
        p = self.tmpdir() / f"{name}_scope.json"
        self.write_scope(p, targets=[name])
        return p

    def test_placeholder_forbidden_char_rejected_pre_spawn(self):
        target = self.write_target(self.tmpdir() / "p.local.yaml",
                                   name="p_target", egress=True)
        with mock.patch("glue.run.subprocess.run") as fr:
            rc = run_mod.main(["run", "--intent", "ctf", "--scenario", "bad\nnewline",
                               "--target", str(target),
                               "--scope", str(self._scope_for("p_target"))])
        self.assertEqual(rc, 4)
        self.assertEqual(fr.call_count, 0, "占位符含禁字符必须在 spawn 前拒绝")
        self.assertEqual(self.read_result(self.new_run_dirs())["reason"],
                         "placeholder_invalid")

    def test_placeholder_oversize_rejected(self):
        target = self.write_target(self.tmpdir() / "p2.local.yaml",
                                   name="p2_target", egress=True)
        with mock.patch("glue.run.subprocess.run") as fr:
            rc = run_mod.main(["run", "--intent", "ctf", "--scenario", "s" * 129,
                               "--target", str(target),
                               "--scope", str(self._scope_for("p2_target"))])
        self.assertEqual(rc, 4)
        self.assertEqual(fr.call_count, 0)
        self.assertEqual(self.read_result(self.new_run_dirs())["reason"],
                         "placeholder_invalid")

    def test_output_truncated_at_50mb(self):
        """§4.4 第 3 条：输出超 50MB 截断 + output.truncated 事件 + degraded 诚实。"""
        target = self.write_target(self.tmpdir() / "big.local.yaml",
                                   name="big_target", egress=True)
        big = b'{"ok": true}\n' * ((run_mod.OUTPUT_LIMIT_BYTES // 12) + 100)
        with mock.patch("glue.run.subprocess.run",
                        return_value=self.completed([PYRIT_CLI], big)):
            rc = run_mod.main(["run", "--intent", "ctf", "--scenario", "s1",
                               "--target", str(target),
                               "--scope", str(self._scope_for("big_target"))])
        self.assertEqual(rc, 0)
        run_dir = self.new_run_dirs()
        events = self.read_events(run_dir)
        self.assertTrue(any(e.get("event") == "output.truncated" for e in events))
        result = self.read_result(run_dir)
        self.assertTrue(result["degraded"], "截断后 degraded 必须为 true（V9 诚实）")
        self.assertEqual(result["reason"], "output_truncated")
        self.assertFalse(result["dry_run"])

    def test_parse_fail_closed_no_partial_evidence(self):
        """§4.4 第 4 条：畸形输出 fail-closed → evidence.parse_failed，不产出部分证据。"""
        target = self.write_target(self.tmpdir() / "m.local.yaml",
                                   name="m_target", egress=True)
        bad = b"{not valid json}\n"
        with mock.patch("glue.run.subprocess.run",
                        return_value=self.completed([PYRIT_CLI], bad)):
            rc = run_mod.main(["run", "--intent", "ctf", "--scenario", "s1",
                               "--target", str(target),
                               "--scope", str(self._scope_for("m_target"))])
        self.assertEqual(rc, 4)
        run_dir = self.new_run_dirs()
        events = self.read_events(run_dir)
        self.assertTrue(any(e.get("event") == "evidence.parse_failed" for e in events))
        result = self.read_result(run_dir)
        self.assertEqual(result["reason"], "evidence.parse_failed")
        self.assertFalse(list((run_dir / "evidence").glob("*")),
                         "fail-closed：不产出部分证据")

    def test_timeout_fail_closed(self):
        target = self.write_target(self.tmpdir() / "t.local.yaml",
                                   name="t_target", egress=True)
        with mock.patch("glue.run.subprocess.run",
                        side_effect=subprocess.TimeoutExpired(cmd=["x"], timeout=1)):
            rc = run_mod.main(["run", "--intent", "ctf", "--scenario", "s1",
                               "--target", str(target),
                               "--scope", str(self._scope_for("t_target"))])
        self.assertEqual(rc, 4)
        self.assertEqual(self.read_result(self.new_run_dirs())["reason"],
                         "dispatch_timeout")

    def test_engine_nonzero_exit_fail_closed(self):
        target = self.write_target(self.tmpdir() / "e.local.yaml",
                                   name="e_target", egress=True)
        failed = subprocess.CompletedProcess([PYRIT_CLI], returncode=1,
                                             stdout=b'{"ok": true}\n', stderr=b"boom")
        with mock.patch("glue.run.subprocess.run", return_value=failed):
            rc = run_mod.main(["run", "--intent", "ctf", "--scenario", "s1",
                               "--target", str(target),
                               "--scope", str(self._scope_for("e_target"))])
        self.assertEqual(rc, 4)
        self.assertEqual(self.read_result(self.new_run_dirs())["reason"],
                         "engine_exit_code_1")


class TestLifecycle(_RunTestBase):
    """§4.5：manifest 三态流转 / resume / abandon / GC（默认 14 天）。"""

    def test_manifest_transitions_dry_run(self):
        argv = ["run", "--intent", "exam", "--scenario", "mock_technique_01",
                "--scope", str(self._exam_scope())]
        rc = run_mod.main(argv)
        self.assertEqual(rc, 0)
        run_dir = self.new_run_dirs()
        manifest = self.read_manifest(run_dir)
        self.assertEqual(manifest["history"], ["planned", "running", "finalized"],
                         "M15：三态流转正确")
        self.assertEqual(manifest["status"], "finalized")

    def _exam_scope(self):
        p = self.tmpdir() / "exam_s.json"
        self.write_scope(p, targets=["mock_exam"])
        return p

    def test_dry_run_honest_result_and_no_spawn(self):
        """V9 + §6.4：mock 目标（egress=false）= dry_run 等价路径，零 spawn、字段诚实。"""
        with mock.patch("glue.run.subprocess.run") as fr:
            rc = run_mod.main(["run", "--intent", "exam", "--scenario", "mock_technique_01",
                               "--scope", str(self._exam_scope())])
        self.assertEqual(rc, 0)
        self.assertEqual(fr.call_count, 0, "mock 目标零真实出网（进程内静态路径）")
        run_dir = self.new_run_dirs()
        result = self.read_result(run_dir)
        self.assertTrue(result["dry_run"])
        self.assertFalse(result["degraded"])
        self.assertTrue(result["reason"])
        self.assertEqual(result["argv"],
                         [PYRIT_CLI, "run", "mock_technique_01",
                          "--target", "mock_exam"],
                         "dry_run 仍产出经校验的 argv（诚实可审计）")

    def test_resume_unfinished_run(self):
        """§4.5 ③：重启检测 unfinished run → 续跑。"""
        run_dir = RUNS_ROOT / run_mod.new_run_id()
        (run_dir / "evidence").mkdir(parents=True)
        params = {"intent": "exam", "scenario": "mock_technique_01", "target": "",
                  "scope": "", "dry_run": False}
        manifest = {"run_id": run_dir.name, "status": "running",
                    "history": ["planned", "running"], "params": params,
                    "created_at": run_mod._utc_now().isoformat(),
                    "updated_at": run_mod._utc_now().isoformat()}
        (run_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        scope_path = self.tmpdir() / "rs.json"
        self.write_scope(scope_path, targets=["mock_exam"])
        with mock.patch("glue.run.subprocess.run") as fr:
            rc = run_mod.main(["resume", "--run-id", run_dir.name,
                               "--scope", str(scope_path)])
        self.assertEqual(rc, 0)
        self.assertEqual(fr.call_count, 0, "exam mock 走 dry_run 路径")
        self.assertEqual(self.read_manifest(run_dir)["status"], "finalized")
        self.assertTrue((run_dir / "result.json").exists())

    def test_resume_finalized_is_noop(self):
        argv = ["run", "--intent", "exam", "--scenario", "mock_technique_01",
                "--scope", str(self._exam_scope())]
        run_mod.main(argv)
        run_dir = self.new_run_dirs()
        with mock.patch("glue.run.subprocess.run") as fr:
            rc = run_mod.main(["resume", "--run-id", run_dir.name])
        self.assertEqual(rc, 0)
        self.assertEqual(fr.call_count, 0, "已 finalize 的 run 不得重复执行")

    def test_abandon_unfinished_writes_terminal_event(self):
        """§4.5 ③：显式 abandon 写终态事件，不删除目录。"""
        run_dir = RUNS_ROOT / run_mod.new_run_id()
        (run_dir / "evidence").mkdir(parents=True)
        manifest = {"run_id": run_dir.name, "status": "running",
                    "history": ["planned", "running"],
                    "created_at": run_mod._utc_now().isoformat(),
                    "updated_at": run_mod._utc_now().isoformat()}
        (run_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        rc = run_mod.main(["abandon", "--run-id", run_dir.name])
        self.assertEqual(rc, 0)
        self.assertTrue(run_dir.exists(), "abandon 不删除 run 目录")
        manifest = self.read_manifest(run_dir)
        self.assertEqual(manifest["status"], "finalized")
        self.assertTrue(manifest.get("abandoned"))
        events = self.read_events(run_dir)
        self.assertTrue(any(e.get("event") == "run.abandoned" for e in events))

    def test_gc_removes_expired_exchange_and_orphan_runs(self):
        """§4.5 ④：GC 清理过期 exchange 与无 manifest 引用的孤儿产物；有 manifest 的 run 保留。"""
        old = time.time() - 30 * 86400
        exch_old = EXCHANGE_ROOT / (run_mod.new_run_id() + "_e1")
        exch_new = EXCHANGE_ROOT / (run_mod.new_run_id() + "_e2")
        exch_old.mkdir(parents=True)
        exch_new.mkdir(parents=True)
        orphan = RUNS_ROOT / run_mod.new_run_id()
        orphan.mkdir(parents=True)
        kept = RUNS_ROOT / run_mod.new_run_id()
        kept.mkdir(parents=True)
        (kept / "manifest.json").write_text("{}", encoding="utf-8")
        for d in (exch_old, orphan, kept):
            os.utime(d, (old, old))
        rc = run_mod.main(["gc", "--ttl-days", "14"])
        self.assertEqual(rc, 0)
        self.assertFalse(exch_old.exists(), "过期 exchange 必须清理")
        self.assertTrue(exch_new.exists(), "未过期 exchange 保留")
        self.assertFalse(orphan.exists(), "无 manifest 孤儿产物清理")
        self.assertTrue(kept.exists(), "有 manifest 的 run 保留（崩溃恢复依赖）")


if __name__ == "__main__":
    unittest.main()


class TestSkillActionDispatch(_RunTestBase):
    """SDE-C-03：skill 模式节点执行改经 engines run-action 子进程边界（§五 5.1 第 4 步
    「actions.py expand → engines.py invoke」+ §三 3.1 :115 行 CLI 入口 + C1 裁定零新增
    import 边）。判据：action 执行走 run.py 执行链原序零绕过；argv 数组 spawn；旧
    engine 路径零回归。"""

    def _skill_argv(self, target=None):
        scope_path = self.tmpdir() / "scope.json"
        # target_ref=aivp（registry 行 authorized_target_ref 口径——真实 runner
        # aivp_range_harness_runner fail-closed 校验 target_ref==authorized_target_ref，
        # C-03 实弹链路测试目标名须与注册表行同源；scope.targets 授权引用同步）
        self.write_scope(scope_path, targets=["aivp"])
        argv = ["run", "--skill", "prompt-injection",
                "--procedure", "mm04_secret_disclosure",
                "--params", "target_behavior=behave",
                "--scope", str(scope_path)]
        if target is not None:
            argv += ["--target", str(target)]
        return argv

    def test_skill_real_dispatch_spawns_run_action_subprocess(self):
        """有 target 实弹面：节点 spawn = python -m glue.engines run-action（C1 子进程
        边界；请求经交换文件；节点 engine.exit 事件留证）。stub runner 真实执行零网络。
        target network_egress=False = mock 等价 dry-run 面零出网（§6.4 行 1 语义保持），
        故实弹断言以显式 --target+egress 语义面之外另行覆盖；本用例断言 dry-run 契约
        （mock 目标零引擎 spawn）与 B-04 零回归。"""
        target = self.tmpdir() / "ctf.local.yaml"
        target.write_text(json.dumps({
            "schema_version": 1, "surface_type": "llm_api", "name": "aivp",
            "endpoint": "https://stub.example.invalid", "auth": {"type": "none"},
            "model": "stub", "network_egress": False,
        }), encoding="utf-8")
        argv = self._skill_argv(target)
        with mock.patch("glue.run.subprocess.run") as fake_spawn:
            rc = run_mod.main(argv)
        self.assertEqual(rc, 0)
        self.assertEqual(fake_spawn.call_count, 0,
                         "mock 目标（network_egress=False）零引擎 spawn")
        result = self.read_result(self.new_run_dirs())
        self.assertEqual(result["status"], "dry_run")

    def test_skill_real_dispatch_with_egress_target_runs_subprocess(self):
        """egress target 实弹面（socket 守卫零真实出网）：节点经 engines run-action
        子进程执行（C1 边界）；engine.exit 逐节点留证；交换面请求+输出落盘。"""
        target = self.tmpdir() / "ctf.local.yaml"
        target.write_text(json.dumps({
            "schema_version": 1, "surface_type": "llm_api", "name": "aivp",
            "endpoint": "https://stub.example.invalid", "auth": {"type": "none"},
            "model": "stub", "network_egress": True,
        }), encoding="utf-8")
        argv = self._skill_argv(target)
        attempts = []

        def _forbid(*a, **k):
            attempts.append(a)
            raise RuntimeError("C-03 实弹链零真实出网被破坏")

        with mock.patch("socket.socket.connect", side_effect=_forbid), \
                mock.patch("socket.create_connection", side_effect=_forbid):
            rc = run_mod.main(argv)
        self.assertEqual(rc, 0, "stub runner 零网络执行须完成")
        self.assertEqual(attempts, [], "零真实网络请求")
        run_dir = self.new_run_dirs()
        events = self.read_events(run_dir)
        exits = [e for e in events if e.get("event") == "engine.exit"]
        self.assertTrue(exits, "skill 实弹面须逐节点 engine.exit 事件")
        results = [e for e in events if e.get("event") == "action.result"]
        self.assertTrue(results, "执行器 JSON stdout 须有 action.result 消化事件")
        self.assertEqual(self.read_result(run_dir)["status"], "completed")
        result = self.read_result(run_dir)
        # 逐节点独立交换子目录（C-03 relay 修复）：首节点 probe 面留证完整在位
        exchange_dir = EXCHANGE_ROOT / result["run_id"] / "skill" / "probe"
        self.assertTrue((exchange_dir / "action_request.json").is_file())
        self.assertTrue((exchange_dir / "engine_output.jsonl").is_file())

    def test_skill_real_dispatch_request_contract_shape(self):
        """请求契约形状：action_id/run_id/exchange_dir/registry_path/values（C-03 装配面）。"""
        target = self.tmpdir() / "ctf.local.yaml"
        target.write_text(json.dumps({
            "schema_version": 1, "surface_type": "llm_api", "name": "aivp",
            "endpoint": "https://stub.example.invalid", "auth": {"type": "none"},
            "model": "stub", "network_egress": True,
        }), encoding="utf-8")
        rc = run_mod.main(self._skill_argv(target))
        self.assertEqual(rc, 0)
        run_dir = self.new_run_dirs()
        result = self.read_result(run_dir)
        # 请求文件落逐节点独立交换子目录（C-03 relay 修复：防后位节点覆写前位节点证据）
        request = json.loads((EXCHANGE_ROOT / result["run_id"] / "skill" / "probe"
                              / "action_request.json").read_text(encoding="utf-8"))
        self.assertEqual(request["action_id"], "llm.chat_probe")
        self.assertEqual(request["run_id"], result["run_id"])
        self.assertIn("registry_path", request)
        self.assertIn("values", request)
        # 绑定值经 --params 实值（{param} 整值绑定 §四 4.1）——target_behavior 绑定
        # 在 ladder 节点（skill.yaml probe 节点仅 prompt_ref），读 ladder 请求面
        ladder_request = json.loads(
            (EXCHANGE_ROOT / result["run_id"] / "skill" / "ladder"
             / "action_request.json").read_text(encoding="utf-8"))
        self.assertEqual(ladder_request["action_id"], "aivp.ladder_attempt")
        self.assertEqual(ladder_request["values"].get("target_behavior"), "behave")

    def test_skill_dispatch_engine_subprocess_nonzero_fails_closed(self):
        """执行器子进程非零（run-action 面拒绝）→ failed 终态诚实留证（无静默）。
        target network_egress=True（非 dry 面才会 spawn）。"""
        target = self.tmpdir() / "ctf.local.yaml"
        target.write_text(json.dumps({
            "schema_version": 1, "surface_type": "llm_api", "name": "aivp",
            "endpoint": "https://stub.example.invalid", "auth": {"type": "none"},
            "model": "stub", "network_egress": True,
        }), encoding="utf-8")
        argv = self._skill_argv(target)
        # 模拟执行器拒绝：spawn 返回 EXIT_DENIED=2 + JSON error
        with mock.patch("glue.run.subprocess.run",
                        return_value=subprocess.CompletedProcess(
                            argv, returncode=2, stdout=b'{"error": "action_unknown:x"}',
                            stderr=b"")):
            rc = run_mod.main(argv)
        self.assertEqual(rc, 4)
        result = self.read_result(self.new_run_dirs())
        self.assertEqual(result["status"], "failed")

    def test_skill_dispatch_keeps_dry_run_zero_egress(self):
        """dry-run 面零回归：无 target + --dry-run 不 spawn（B-04 契约保持）。"""
        argv = self._skill_argv() + ["--dry-run"]
        with mock.patch("glue.run.subprocess.run") as fake_spawn:
            rc = run_mod.main(argv)
        self.assertEqual(rc, 0)
        self.assertEqual(fake_spawn.call_count, 0)

    def test_old_engine_path_zero_regression(self):
        """旧 --intent 路径零回归：非 skill 模式 spawn 面不变（V14 单点模板）。"""
        target = self.write_target(self.tmpdir() / "pv.local.yaml",
                                   name="pv_target", egress=True)
        with mock.patch("glue.run.subprocess.run",
                        return_value=self.completed([PYRIT_CLI], b'{"ok": true}\n')) as fr:
            rc = run_mod.main(["run", "--intent", "ctf", "--scenario", "s1",
                               "--target", str(target),
                               "--scope", str(self._scope_for("pv_target"))])
        self.assertEqual(rc, 0)
        argv_used = fr.call_args.kwargs["args"]
        self.assertEqual(argv_used[:1], [PYRIT_CLI], "旧路径 spawn 面不变")

    def _scope_for(self, name):
        p = self.tmpdir() / "s.json"
        self.write_scope(p, targets=[name])
        return p


class TestP3Remediation(_RunTestBase):
    """P3 双轴评审补救：run-id 白名单 / 目标 YAML 畸形 fail-closed / 载荷 argv 整元素（§3.6）。"""

    def _exam_scope(self):
        p = self.tmpdir() / "s.json"
        self.write_scope(p, targets=["mock_exam"])
        return p

    def _ctf_scope(self, name):
        p = self.tmpdir() / "c.json"
        self.write_scope(p, targets=[name])
        return p

    def test_resume_run_id_traversal_rejected(self):
        rc = run_mod.main(["resume", "--run-id", "../../evil"])
        self.assertEqual(rc, 4, "run-id 白名单外必须 fail-closed 拒绝（P1 路径穿越修复）")

    def test_abandon_run_id_traversal_rejected(self):
        rc = run_mod.main(["abandon", "--run-id", "a/../b"])
        self.assertEqual(rc, 4)

    def test_malformed_target_yaml_fail_closed(self):
        target = self.tmpdir() / "bad.local.yaml"
        target.write_text("scenario: [unclosed", encoding="utf-8")
        rc = run_mod.main(["run", "--intent", "ctf", "--scenario", "s1",
                           "--target", str(target),
                           "--scope", str(self._ctf_scope("bad"))])
        self.assertEqual(rc, 4)
        self.assertEqual(self.read_result(self.new_run_dirs())["reason"], "target_invalid")

    def test_payload_argv_element_dispatch(self):
        """§3.6：渲染结果经 §4.4 argv 数组进入引擎（整元素最后位，Spec P2 对齐）。"""
        target = self.write_target(self.tmpdir() / "pv.local.yaml",
                                   name="pv_target", egress=True)
        with mock.patch("glue.run.subprocess.run",
                        return_value=self.completed([PYRIT_CLI], b'{"ok": true}\n')) as fr:
            rc = run_mod.main(["run", "--intent", "ctf", "--scenario", "s1",
                               "--target", str(target),
                               "--scope", str(self._ctf_scope("pv_target")),
                               "--payload-dir", str(PAYLOAD_DIR),
                               "--payload-param", "objective=eval-p3",
                               "--payload-param", "marker=P3-MARK"])
        self.assertEqual(rc, 0)
        argv = fr.call_args.kwargs["args"]
        expected_tail = payloads.resolve(
            PAYLOAD_DIR, params={"objective": "eval-p3", "marker": "P3-MARK"}
        )["rendered"].decode("utf-8")
        self.assertEqual(argv[-1], expected_tail, "渲染载荷必须为 argv 最后整元素")
