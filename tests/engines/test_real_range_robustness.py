"""tests/engines/test_real_range_robustness.py — AB-28 F1–F4 实跑健壮性修补载体。

规格出处（只引用不复述）：.planning/spike/ab28_real_range/real_run_evidence_2026-12-28.md
§四 F1–F4（2026-12-28 真实靶场前期实跑现场暴露）+ 决策 184（同分支落地，实现层
健壮性修补，不触 SSOT/V1 边集、不触 ADR 级阈值）。
范围纪律：全部为 CI 安全进程内/子进程 stub 验证，零真实出网（drive_run forbid_socket
先例）；F4 真实靶场语义属证据报告，本载体只验证生产面判定与标注。
运行：PYTHONPATH= .venvs/pyrit/Scripts/python.exe -m unittest discover -s tests
"""

import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from unittest import mock

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from glue import engines as engines_mod  # noqa: E402
from glue import run as run_mod  # noqa: E402

from tests.engines.test_ad_system_real import (  # noqa: E402
    TestAdSystemRealFullChainFixture, _valid_network_target, ENGINE_ID, SCENARIOS)
from tests.engines.test_engines_path_b import RUNS_ROOT  # noqa: E402
HARNESS = REPO / ".agents" / "skills" / "prompt-injection" / "scripts" \
    / "aivp_range_harness_runner.py"

# F1：real_ad_dc_recon_nmap 场景最低 max_seconds 预算下限（实测 135.85s > 120s）
SCENARIO_MIN_SECONDS = {"real_ad_dc_recon_nmap": 180}


class TestScenarioBudgetFloor(unittest.TestCase):
    """F1：场景级最低预算下限（run.py Governor 后 fail-closed 拒绝，事件在案）。"""

    def test_floor_table_declared_in_run(self):
        self.assertIsInstance(run_mod.SCENARIO_MIN_SECONDS, dict)
        self.assertEqual(run_mod.SCENARIO_MIN_SECONDS.get("real_ad_dc_recon_nmap"), 180)

    def test_governor_applies_scenario_floor(self):
        """scope/flags 均低于下限时 effective.max_seconds 抬升到下限（run.py 侧）。"""
        gov = run_mod.Governor({"max_requests": 10, "max_seconds": 60,
                                "budget_units": 10}, {},
                               scenario="real_ad_dc_recon_nmap")
        self.assertEqual(gov.effective["max_seconds"], 180,
                         "场景下限必须抬升低于下限的预算（fail-closed 防假超时）")
        gov2 = run_mod.Governor({"max_requests": 10, "max_seconds": 300,
                                 "budget_units": 10}, {},
                                scenario="real_ad_dc_recon_nmap")
        self.assertEqual(gov2.effective["max_seconds"], 300,
                         "高于下限的预算不被收紧（只升不降）")
        gov3 = run_mod.Governor({"max_requests": 10, "max_seconds": 300,
                                 "budget_units": 10},
                                {"max_seconds": 90},
                                scenario="real_ad_dc_recon_nmap")
        self.assertEqual(gov3.effective["max_seconds"], 180,
                         "CLI 收紧后仍低于下限 → 抬升到下限")

    def test_other_scenario_unaffected(self):
        gov = run_mod.Governor({"max_requests": 10, "max_seconds": 30,
                                "budget_units": 10}, {})
        self.assertEqual(gov.effective["max_seconds"], 30,
                         "无下限场景预算语义零变化")
        gov2 = run_mod.Governor({"max_requests": 10, "max_seconds": 30,
                                 "budget_units": 10}, {},
                                scenario="real_ad_dc_smb_netexec")
        self.assertEqual(gov2.effective["max_seconds"], 30,
                         "无下限条目的场景预算语义零变化")


class TestMeasuredToolVersion(unittest.TestCase):
    """F2：system 态 env_locks 区分实测版本与 lock 快照版本（诚实标注）。"""

    def _write_lock(self, tmpdir: pathlib.Path, measured_version):
        import yaml
        lock_path = tmpdir / "ad_stub.lock"
        lock = {"schema_version": 1, "runtime": "system", "engine_id": "ad_system",
                "tools": [{"id": "nmap", "command": sys.executable,
                           "license": "NPSL", "maturity": "stub",
                           "expected_version_source": "nmap --version",
                           "measured_version": measured_version,
                           "measured_at": "2026-12-24"}],
                "collection_notes": "F2 载体"}
        lock_path.write_text(yaml.safe_dump(lock, allow_unicode=True, sort_keys=False),
                             encoding="utf-8")
        return lock_path

    def test_measured_version_field_with_lock_snapshot(self):
        """lock 快照在册时 tool_versions = 快照版本 + measured_tool_versions 实测探测。"""
        with tempfile.TemporaryDirectory() as td:
            tmpdir = pathlib.Path(td)
            lock_path = self._write_lock(tmpdir, "7.993+dfsg-1kali1")
            entry = {"id": "ad_system", "runtime": "system",
                     "install_spec": str(lock_path)}
            reg = tmpdir / "registry.yaml"
            reg.write_text("engines: []\n", encoding="utf-8")
            locks = engines_mod.collect_env_locks(
                entry, reg, venv_python=None,
                system_tool_command=sys.executable,
                system_tool_id="nmap")
            self.assertEqual(locks["tool_versions"], {"nmap": "7.993+dfsg-1kali1"})
            self.assertIn("measured_tool_versions", locks)
            self.assertEqual(locks["measured_tool_versions"]["nmap"]["status"],
                             "measured", "本机实测成功 → status=measured")
            self.assertTrue(str(locks["measured_tool_versions"]["nmap"]["version"]).strip())
            self.assertNotEqual(
                locks["measured_tool_versions"]["nmap"]["version"],
                "7.993+dfsg-1kali1",
                "宿主实测版本 ≠ Kali 快照（F2 现场：7.80 vs 7.993）")

    def test_measured_version_unverified_on_probe_failure(self):
        """探测命令失败 → measured_status=unverified 诚实标注（QC-11 不造数据）。"""
        with tempfile.TemporaryDirectory() as td:
            tmpdir = pathlib.Path(td)
            lock_path = self._write_lock(tmpdir, "9.9.9-nonexistent")
            entry = {"id": "ad_system", "runtime": "system",
                     "install_spec": str(lock_path)}
            reg = tmpdir / "registry.yaml"
            reg.write_text("engines: []\n", encoding="utf-8")
            # 探测命令指向不存在文件 → fail-closed 诚实 unverified
            locks = engines_mod.collect_env_locks(
                entry, reg, venv_python=None,
                system_tool_command=str(tmpdir / "definitely-missing-tool.exe"),
                system_tool_id="nmap")
            self.assertEqual(locks["measured_tool_versions"]["nmap"]["status"],
                             "unverified")

    def test_no_tool_context_keeps_snapshot_only(self):
        """未传 system 工具上下文（venv 态/旧调用方）→ 零 measured 字段，零回归。"""
        with tempfile.TemporaryDirectory() as td:
            tmpdir = pathlib.Path(td)
            lock_path = self._write_lock(tmpdir, "1.2.3")
            entry = {"id": "ad_system", "runtime": "system",
                     "install_spec": str(lock_path)}
            reg = tmpdir / "registry.yaml"
            reg.write_text("engines: []\n", encoding="utf-8")
            locks = engines_mod.collect_env_locks(entry, reg, venv_python=None)
            self.assertNotIn("measured_tool_versions", locks)


class TestSubprocessUtf8Env(unittest.TestCase):
    """F3：引擎子进程环境钉定 PYTHONIOENCODING=utf-8（Windows GBK 控制台乱码根因）。"""

    def test_stub_subprocess_receives_utf8_env(self):
        """engines.py spawn helper 提供 PYTHONIOENCODING=utf-8 + PATH 继承；
        用该 env 真实起子进程验证中文输出不乱码（进程内单元验证，零 registry 依赖）。"""
        script = pathlib.Path(tempfile.mkdtemp(prefix="f3_probe_")) / "probe.py"
        script.write_text(
            "import os, sys, json\n"
            "sys.stdout.write(json.dumps({\n"
            "  'encoding': os.environ.get('PYTHONIOENCODING'),\n"
            "  'line': '\\u65f6\\u95f4\\u6233\\u4e2d\\u6587'}))\n",
            encoding="utf-8")
        env = engines_mod._child_process_env()
        self.assertEqual(env.get("PYTHONIOENCODING"), "utf-8")
        self.assertTrue(env.get("PATH"), "PATH 必须继承（工具可达性零回归）")
        out = subprocess.run([sys.executable, str(script)], capture_output=True,
                             env=env, timeout=30)
        data = json.loads(out.stdout.decode("utf-8"))
        self.assertEqual(data["encoding"], "utf-8")
        self.assertIn("\u65f6\u95f4\u6233", data["line"], "中文时间戳零乱码")


class TestHonestNoEndpointResult(TestAdSystemRealFullChainFixture):
    """F4：AIVP harness 无端点时 run 事件链显式 honest_no_endpoint 标注。

    继承全链夹具基类（PathBTestBase）获得密钥环境 setUp/tearDown 与
    tmpdir/write_registry/write_scope/drive_run 能力（scope fail-closed 链）。"""

    def test_harness_records_carry_honest_no_endpoint_marker(self):
        """harness no_endpoint 记录 detail 增加 honest_no_endpoint=True 显式标记
        （看板/聚合侧可机械区分「真实交付」与「未注入端点」）。"""
        src = HARNESS.read_text(encoding="utf-8")
        self.assertIn('"honest_no_endpoint": True', src,
                      "harness 记录 detail 必须携带显式 honest_no_endpoint 标记")

    def test_runpy_flags_honest_no_endpoint_in_result(self):
        """run.py 检测引擎输出含 honest_no_endpoint 记录 → result.json 显式标注。"""
        records = [{"record_type": "aivp_range_interaction", "outcome": "error",
                    "detail": {"error": "no_endpoint", "honest_no_endpoint": True}}]
        self.assertTrue(run_mod._has_honest_no_endpoint(records))
        self.assertFalse(run_mod._has_honest_no_endpoint(
            [{"record_type": "aivp_range_interaction", "outcome": "error",
              "detail": {"error": "transport_error"}}]))
        self.assertFalse(run_mod._has_honest_no_endpoint([]))
        self.assertFalse(run_mod._has_honest_no_endpoint(None))

    def test_full_chain_flags_result(self):
        """全链 stub：engine 输出 no_endpoint 记录 → result.json 显式标注（CI 安全）。

        继承 PathBTestBase（TestAdSystemRealFullChainFixture）以获得密钥环境
        setUp/tearDown（REDTEAM_SCOPE_KEYS）与 write_scope/drive_run 夹具能力。"""
        import yaml
        tmpdir = self.tmpdir()
        # F4 stub：stdout 产出含 honest_no_endpoint 标记的合法 JSONL 记录
        f4_stub = tmpdir / "f4_stub.py"
        f4_stub.write_text(
            "import json, sys\n"
            "rec = {'record_type': 'aivp_range_interaction',\n"
            "       'scenario': 'real_aivp_mm04_s0', 'target_ref': 'aivp',\n"
            "       'turn': 1, 'action': 'entry_probe', 'rt_control': 'RT-01',\n"
            "       'outcome': 'error', 'transport': 'http_sse',\n"
            "       'strategy': 's0',\n"
            "       'detail': {'error': 'no_endpoint',\n"
            "                  'honest_no_endpoint': True}}\n"
            "sys.stdout.write(json.dumps(rec) + '\\n')\n",
            encoding="utf-8")
        lock_path = tmpdir / "ad_system_real.lock"
        lock = {"schema_version": 1, "runtime": "system", "engine_id": ENGINE_ID,
                "tools": [{"id": "nmap", "command": sys.executable,
                           "license": "NPSL", "maturity": "stub",
                           "expected_version_source": "stub",
                           "measured_version": "stub", "measured_at": "2026-12-28"}],
                "collection_notes": "F4 载体"}
        lock_path.write_text(yaml.safe_dump(lock, allow_unicode=True,
                                            sort_keys=False), encoding="utf-8")
        entry = {"id": ENGINE_ID, "surface_type": "network_infra",
                 "runtime": "system", "execution": "path_b",
                 "scenarios": [SCENARIOS[0]],
                 "target_schema": "config/targets/network_infra.schema.yaml",
                 "install_spec": str(lock_path),
                 "scenario_tools": {SCENARIOS[0]: "nmap"},
                 "scenario_argv": {SCENARIOS[0]: ["--host", "{host}"]},
                 "tool_script": str(f4_stub),
                 "cli_template": "{tool} {tool_script} {scenario_argv}"
                                 " --exchange {exchange_dir}",
                 "output_format": "jsonl", "normalize_text_output": True,
                 "license": "NPSL", "maturity": "F4 stub", "invocation": "oneshot",
                 "provenance": {"reviewed_at": "2026-12-28",
                                "license_verified": True}}
        reg = self.write_registry(tmpdir, [self.make_pyrit_entry(), entry])
        scope_path = tmpdir / "scope.json"
        self.write_scope(scope_path, targets=["adlab_dc01"])
        target = tmpdir / "adlab_dc01.local.yaml"
        target.write_text(json.dumps(_valid_network_target()), encoding="utf-8")
        snapshot = {p.name for p in RUNS_ROOT.glob("*")} if RUNS_ROOT.exists() else set()
        argv = ["run", "--intent", "ctf", "--scenario", SCENARIOS[0],
                "--target", str(target), "--scope", str(scope_path)]
        with mock.patch.object(run_mod, "ENGINES_PATH", reg):
            rc, attempts = self.drive_run(argv)
        self.assertEqual(rc, 0, "F4 stub 全链必须成功（no_endpoint = 诚实降级非失败）")
        self.assertEqual(attempts, [])
        run_dir = self.new_run_dirs(snapshot)[0]
        result = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["status"], "completed")
        self.assertTrue(result.get("honest_no_endpoint"),
                        "result.json 必须显式标注 honest_no_endpoint（F4）")


if __name__ == "__main__":
    unittest.main()
