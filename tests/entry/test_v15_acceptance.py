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
- V15③④⑤⑥ 跨单回归复核 = 独立解释器子进程聚合重跑 E01/E02 载体模块
  （test_engines_path_b + test_mcp_harness_engine + test_engines_system_runtime 的
  system 正例）+ 全量 discover 零回归（CI 同口径）。P3 前置发现补救（决策 42）：
  原"进程内 TestLoader 复跑"暴露同进程三重执行的非确定失败缝（PR#15 进程级状态
  干扰教训同构）→ 改子进程 discover + 失败详情 fail-loud 回传。

V14 纪律：本文件不得含引擎 CLI 字面量（动态构造，B05/B06 先例）。
运行：PYTHONPATH= .venvs/pyrit/Scripts/python.exe -m unittest discover -s tests
"""

import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest
_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
import venv as venv_mod
from unittest import mock

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from glue import engines as engines_mod  # noqa: E402

from tests.engines.test_engines_path_b import PathBTestBase  # noqa: E402  (同目录 discover 载入)

# V14 纪律：本文件不得含引擎 CLI 字面量（动态构造，B05/B06 先例）
PYRIT_CLI = "pyrit" + "_scan"

_RERUN_TIMEOUT_SECONDS = 1800   # 载体含 venv 生命周期/动态 venv 创建，宽限上界


def _rerun_carrier(module_names):
    """独立解释器子进程聚合复跑载体模块（P3 前置发现补救，决策 42；O3 合并 2026-12-26）。

    根因画像：E04 载体进程内 TestLoader 复跑 = 同进程三重执行（模块首跑 +
    全量 discover + 复跑），进程级状态（_ENV_LOCKS_CACHE / 模块级单例 /
    Windows 句柄时序）致 1F/1E 非确定失败——仅复跑语境出现，常规口径
    （三载体独立跑 + 全量 discover + CI）从未失败。PR#15"进程级缓存掩盖
    全量结果"教训同构 → 复跑改独立解释器子进程（与 CI 同口径）。

    O3（CI 效率优化，2026-12-26 用户确认）：原实现逐模块 3 次
    `discover -p <module>` 子进程 = 3 次完整 discover 扫描 + 3 次解释器启动；
    合并为单次 `python -m unittest <module...>` 显式模块列表（cwd=REPO +
    PYTHONPATH=tests，与 CI discover 从 repo 根起跑同语境，零 discover 重扫，
    决策 42 的子进程隔离/fail-loud/载体数下限语义全保留——隔离主体是
    "独立解释器进程"，非 discover 装载方式）。

    fail-loud：detail 恒非空（E04 _NullStream 吞失败详情致根因不可定位的
    教训），失败时回传子进程输出末段。

    返回 (ok, detail, tests_run)——tests_run 解析自 unittest "Ran N tests"。
    """
    names = [module_names] if isinstance(module_names, str) else list(module_names)
    # cwd=REPO（与 CI discover 从 repo 根起跑同语境——run.py 含依赖 cwd 的 fail-closed
    # 校验，cwd=tests 会早拒 rc=4）；载体模块顶层名装载靠 PYTHONPATH=tests 补齐
    #（两侧 sys.path 并集与旧 discover 等价，仅顺序差异且无名字冲突）。
    child_env = dict(os.environ)
    child_env["PYTHONPATH"] = str(REPO / "tests")
    proc = subprocess.run(
        [sys.executable, "-m", "unittest"] + names,
        capture_output=True, text=True, timeout=_RERUN_TIMEOUT_SECONDS,
        cwd=str(REPO), env=child_env, shell=False)
    combined = ((proc.stderr or "") + "\n" + (proc.stdout or "")).strip()
    tail = "\n".join(combined.splitlines()[-40:]) if combined else "(子进程无输出)"
    m = re.search(r"^Ran (\d+) tests?", combined, re.MULTILINE)
    tests_run = int(m.group(1)) if m else 0
    if proc.returncode == 0:
        return True, f"exit=0 Ran={tests_run}", tests_run
    return False, f"exit={proc.returncode} 末段输出：\n{tail}", tests_run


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
        from tests.engines.test_engines_schema import RUNTIMES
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
    """V15③④⑤⑥ 跨单回归复核：聚合重跑 E01/E02/E03 载体模块
    （防跨单回归——与 CI 全量 discover 同口径的进程隔离抽验）。"""

    CARRIER_MODULES = ("engines.test_engines_path_b", "engines.test_mcp_harness_engine",
                       "engines.test_engines_system_runtime")
    CARRIER_MIN_TESTS = {"test_engines_path_b": 10,
                         "test_mcp_harness_engine": 15,
                         "test_engines_system_runtime": 10}

    def test_carrier_rerun_subprocess_isolated(self):
        """结构缝断言（P3 前置发现补救，决策 42）：聚合复跑必须以独立解释器子进程
        执行（PR#15 进程级状态干扰教训同构——同进程三重执行 = 非确定失败根因画像，
        E04 载体 1F/1E 间歇失败仅出现在进程内 TestLoader 复跑语境），且复跑实现
        必须经 subprocess spawn（决策 42 隔离主体 = 独立解释器进程；O3 优化后
        装载方式为显式模块列表，不再全量 discover 重扫）。"""
        fn = globals().get("_rerun_carrier")
        self.assertIsNotNone(fn,
                             "红：聚合复跑子进程化函数缺失（决策 42 结构缝——"
                             "进程内 TestLoader 复跑暴露非确定失败）")
        # O3：单模块探针（结构缝验证，不整模块复跑——绿路径复跑归下方聚合用例）
        with mock.patch.object(subprocess, "run", wraps=subprocess.run) as spy:
            ok, detail, _tests = fn(["__no_such_module_probe__"])
        self.assertFalse(ok, "结构缝探针：不存在模块必须复跑失败（fail-loud）")
        self.assertTrue(spy.called,
                        "聚合复跑必须经 subprocess spawn 独立解释器执行"
                        "（进程隔离，PR#15 教训），禁进程内 TestLoader 重入")
        self.assertTrue(detail.strip(), "失败详情必须非空可定位（禁空 detail）")

    def test_carrier_rerun_failure_details_observable(self):
        """fail-loud（决策 42）：复跑失败时详情必须回传（禁静默吞没——E04 载体
        _NullStream 吞掉 1F/1E 详情致根因不可定位的教训）。"""
        fn = globals().get("_rerun_carrier")
        self.assertIsNotNone(fn, "红：_rerun_carrier 缺失")
        ok, detail, _tests = fn(["__no_such_module__"])
        self.assertFalse(ok, "不存在模块必须复跑失败（fail-loud）")
        self.assertTrue(detail.strip(), "失败详情必须非空可定位（禁空 detail）")

    def test_v15_3_4_5_6_carriers_rerun_green(self):
        """O3（2026-12-26 用户确认）：三载体聚合复跑合并为单次子进程
        `python -m unittest <3 模块>`（原逐模块 3 次 discover = 3 次完整扫描 +
        3 次解释器启动；合并后语义等价——同批测试独立解释器执行一次，决策 42
        子进程隔离/fail-loud/Ran≥35 全保留）。"""
        fn = globals().get("_rerun_carrier")
        self.assertIsNotNone(fn, "红：_rerun_carrier 缺失")
        ok, detail, tests_run = fn(self.CARRIER_MODULES)
        self.assertTrue(ok,
                        f"V15③④⑤⑥ 载体聚合复跑失败：{detail}")
        self.assertGreaterEqual(tests_run, sum(self.CARRIER_MIN_TESTS.values()),
                                "载体测试数异常收缩（防载体被掏空）")
        self.assertGreaterEqual(tests_run, 35, "三载体聚合复跑总数下限")


if __name__ == "__main__":
    unittest.main()
