"""tests/test_v15_acceptance.py — E04 验收聚合载体：V15 七断言收口（§9 E 行完成态判据）。

规格出处（只引用不复述）：方案 §8.1 V15（① 三 venv 依赖哈希互不污染｜② pyrit venv 内
import garak 失败｜③ 子进程返回码/超时｜④ 框架输出解析无 unmapped｜⑤ mock 条目动态接入
全链｜⑥ env_locks 快照入包｜⑦ system/docker 态引擎注册与调用断言）+ §3.5（隔离事实）+
§9 E 行（V15 全断言过 = 阶段 E 完成态判据）+ 工单 E04 全部验收准则 + QC-E-02/03/10。

诚实口径（工单 E04 P2 裁决，决策 40）：
- V15①② 载体 skip-if-no-venv——CI 无 .venvs/pyrit/.venvs/mcp_harness 实体时诚实跳过
  （QC-E-02"三 venv"字面满足 = pyrit+mcp_harness+测试动态 venv；QC-E-03 garak 不注册
  不安装）；本地 R3 实体在位实跑。
- V15⑦ docker 半边 = E01 决策 37 口径（方案未定义容器语义，不自行发明结构）：R5 枚举
  在册 + fixture docker 条目注册校验通过 + engines.py 分派 fail-closed 拒绝断言；真实
  docker 引擎需求出现走 §0.4。
- V15③④⑤⑥ 跨单回归复核 = 进程内 TestLoader 聚合重跑 E01/E02 载体模块
  （test_engines_path_b + test_mcp_harness_engine + test_engines_system_runtime 的
  system 正例）+ 全量 discover 零回归（CI 同口径）。

V14 纪律：本文件不得含引擎 CLI 字面量（动态构造，B05/B06 先例）。
运行：PYTHONPATH= .venvs/pyrit/Scripts/python.exe -m unittest discover -s tests
"""

import hashlib
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest
import venv as venv_mod

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from glue import engines as engines_mod  # noqa: E402

from test_engines_path_b import PathBTestBase  # noqa: E402  (同目录 discover 载入)

# V14 纪律：本文件不得含引擎 CLI 字面量（动态构造，B05/B06 先例）
PYRIT_CLI = "pyrit" + "_scan"


def _venv_python(venv_path: pathlib.Path):
    for candidate in (venv_path / "Scripts" / "python.exe",
                      venv_path / "bin" / "python",
                      venv_path / "bin" / "python3"):
        if candidate.is_file():
            return candidate
    return None


def _pyrit_python():
    return _venv_python(REPO / ".venvs" / "pyrit")


def _mcp_harness_python():
    return _venv_python(REPO / ".venvs" / "mcp_harness")


def _freeze_hash(python_exe) -> str | None:
    """pip freeze 快照哈希（V15① 依赖哈希口径；与 engines.collect_env_locks 同源）。"""
    proc = subprocess.run([str(python_exe), "-m", "pip", "freeze"], capture_output=True,
                          text=True, timeout=180, shell=False)
    if proc.returncode != 0:
        return None
    lines = sorted(ln for ln in proc.stdout.splitlines() if ln.strip())
    return hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()


def _entities_ready() -> bool:
    pyrit = _pyrit_python()
    mcp = _mcp_harness_python()
    if pyrit is None or mcp is None:
        return False
    for exe in (pyrit, mcp):
        probe = subprocess.run([str(exe), "-c", "import sys"], capture_output=True, timeout=60)
        if probe.returncode != 0:
            return False
    return True


class TestV15ThreeVenvIsolation(unittest.TestCase):
    """V15①：三 venv 依赖哈希互不污染（QC-E-02：pyrit + mcp_harness + 测试动态 venv）。"""

    @classmethod
    def setUpClass(cls):
        if not _entities_ready():
            raise unittest.SkipTest(
                ".venvs/pyrit / .venvs/mcp_harness 实体缺失（CI 诚实跳过；本地 R3 已建立）")

    def test_three_venv_dependency_hashes_pairwise_distinct(self):
        hashes = {
            "pyrit": _freeze_hash(_pyrit_python()),
            "mcp_harness": _freeze_hash(_mcp_harness_python()),
            "dynamic_test_venv": None,
        }
        with tempfile.TemporaryDirectory(prefix="v15_dyn_") as tmp:
            dyn = pathlib.Path(tmp) / "dynamic_venv"
            venv_mod.create(str(dyn), with_pip=True)
            dyn_python = _venv_python(dyn)
            self.assertIsNotNone(dyn_python, "测试动态 venv 解释器就绪（python -m venv 零三方依赖）")
            hashes["dynamic_test_venv"] = _freeze_hash(dyn_python)
        for name, digest in hashes.items():
            self.assertTrue(digest, f"{name} freeze 哈希非空（venv 实体可快照）")
        names = list(hashes)
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                self.assertNotEqual(hashes[names[i]], hashes[names[j]],
                                    f"V15①：{names[i]} 与 {names[j]} 依赖哈希互不污染")


class TestV15GarakIsolation(unittest.TestCase):
    """V15②：pyrit venv 内 import garak 失败（QC-E-03：garak 不注册不安装，§3.5）。"""

    @classmethod
    def setUpClass(cls):
        if _pyrit_python() is None:
            raise unittest.SkipTest(".venvs/pyrit 实体缺失（CI 诚实跳过；本地已建立）")

    def test_pyrit_venv_garak_import_fails(self):
        proc = subprocess.run([str(_pyrit_python()), "-c", "import garak"],
                              capture_output=True, text=True, timeout=120, shell=False)
        self.assertNotEqual(proc.returncode, 0,
                            "V15②：pyrit venv 内 import garak 必须失败（依赖隔离，M10 count=0 延续）")


class TestV15DockerClosure(PathBTestBase):
    """V15⑦ docker 态收口（QC-E-10 诚实口径 + E01 决策 37：方案未定义容器语义，
    不自行发明结构——R5 枚举在册 + fixture 条目注册校验通过 + 分派 fail-closed 拒绝）。"""

    def test_runtime_enum_contains_docker(self):
        """R5：runtime 三值枚举 docker 在册（test_engines_schema 同源口径独立复核）。"""
        from test_engines_schema import RUNTIMES
        self.assertEqual(RUNTIMES, {"venv", "system", "docker"})
        self.assertIn("docker", RUNTIMES)

    def test_mock_docker_entry_registry_validation_passes(self):
        """mock docker 条目经 engines.py 注册表校验通过（测试夹具——生产注册表无
        docker 条目，不造数据）。"""
        tmpdir = self.tmpdir()
        entry = {
            "id": "mock_docker_engine", "surface_type": "llm_api", "runtime": "docker",
            "execution": "path_b", "scenarios": [],
            "target_schema": "config/targets/llm_api.schema.yaml",
            "install_spec": None,
            "cli_template": "{stub_path} --scenario {scenario} --exchange {exchange_dir}",
            "stub_path": str(REPO / "tests" / "fixtures" / "mock_engine_stub.py"),
            "output_format": "jsonl", "license": "MIT",
            "maturity": "in-repo mock fixture（E04 docker 枚举校验载体，非生产引擎）",
            "invocation": "oneshot",
            "provenance": {"reviewed_at": "2026-12-19", "license_verified": True},
        }
        reg = self.write_registry(tmpdir, [entry])
        engines = engines_mod.load_registry(reg)          # schema 校验通过（R5 枚举在册）
        found = engines_mod.find_entry(engines, "mock_docker_engine")
        self.assertEqual(found["runtime"], "docker")
        # 分派面 = fail-closed 拒绝（E01 决策 37：runtime_unsupported:docker）
        from glue import run as run_mod
        run_id = run_mod.new_run_id()
        exchange_dir = REPO / "exchange" / run_id / "mock_docker_engine"
        exchange_dir.mkdir(parents=True, exist_ok=True)
        target = tmpdir / "target.yaml"
        target.write_text("{}", encoding="utf-8")
        request = {"run_id": run_id, "engine_id": "mock_docker_engine",
                   "scenario": "any", "target_ref": "stub", "target_path": str(target),
                   "exchange_dir": str(exchange_dir), "budget": {"max_seconds": 60},
                   "payload_rendered_path": None}
        request_path = exchange_dir / "request.json"
        request_path.write_text(json.dumps(request), encoding="utf-8")
        rc = engines_mod.main(["run", "--engines", str(reg), "--engine",
                               "mock_docker_engine", "--request", str(request_path)])
        self.assertEqual(rc, 2, "docker 态分派 = fail-closed 拒绝（决策 37 口径）")
        self.assertFalse((exchange_dir / "engine_output.jsonl").is_file(),
                         "拒绝执行不产出部分证据")


class TestV15CarrierRerun(unittest.TestCase):
    """V15③④⑤⑥ 跨单回归复核：进程内 TestLoader 聚合重跑 E01/E02/E03 载体模块
    （防跨单回归——全量 discover 的同口径进程内抽验）。"""

    CARRIER_MODULES = ("test_engines_path_b", "test_mcp_harness_engine",
                       "test_engines_system_runtime")
    CARRIER_MIN_TESTS = {"test_engines_path_b": 10,
                         "test_mcp_harness_engine": 15,
                         "test_engines_system_runtime": 10}

    def test_v15_3_4_5_6_carriers_rerun_green(self):
        loader = unittest.defaultTestLoader
        total_run = 0
        for module_name in self.CARRIER_MODULES:
            suite = loader.loadTestsFromName(module_name)
            result = unittest.TextTestRunner(verbosity=0, stream=_NullStream()).run(suite)
            total_run += result.testsRun
            self.assertTrue(result.wasSuccessful(),
                            f"V15③④⑤⑥ 载体 {module_name} 聚合复跑失败："
                            f"{len(result.failures)}F/{len(result.errors)}E")
            self.assertGreaterEqual(result.testsRun, self.CARRIER_MIN_TESTS[module_name],
                                    f"{module_name} 载体测试数异常收缩（防载体被掏空）")
        self.assertGreaterEqual(total_run, 35, "三载体聚合复跑总数下限")


class _NullStream:
    """静默聚合复跑输出（避免嵌套 runner 污染 discover 输出）。"""

    def write(self, *args, **kwargs):
        pass

    def flush(self):
        pass


if __name__ == "__main__":
    unittest.main()
