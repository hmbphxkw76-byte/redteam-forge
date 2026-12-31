"""P5 八类失误 100% 机械载体收口契约（AB-19）。

规格出处（只引用不复述）：基线 audit_verification_baseline_2026-12-28.md
第 3.5 节（P1–P8 八类反复失误模式）+ 第 4.6 节建议 4/6/7/8 + 第 6.1 节
#4–#8；工单 = closed_loop_plan.md 第 3 节 AB-19 行（依赖 AB-04/AB-10/AB-13
载体在位，8/8 有载体；禁私有检查脚本——载体全部为既有 validate / CI /
lint / 常驻测试扩展）。

八类 × 载体映射（汇总核对矩阵）：
  P1 lint/CI 豁免漂移       → AB-13：gate_exemptions.yaml 声明式单源 +
                              lint 检查 10 parity 互检（check_gate_parity）
  P2 SSOT 升版涟漪          → 本单：config/orchestration/version_ripples.yaml
                              声明式涟漪清单 + lint 检查 12（check_version_ripples）
  P3 新 import 边未登记 V1  → 本单：V1 精确边集漂移点名报告
                              （test_integration_verify 模块级
                              EXPECTED_V1_EDGES + v1_edge_drift_report，
                              报错文案点名应登记边）
  P4 测试假绿/假覆盖        → AB-10：mock 作用域 AST 元检查
                              （test_mock_scope_meta.scan_file 假绿必拦）
  P5 计数口径不统一         → AB-04：splitlines 语义单点
                              （lint._handwritten_lines，禁 split 换行枚举幻影行）
  P6 工作树/仓库根产物残留  → 本单：CI static-checks porcelain 净前移步骤
                              （PR 门前置：非净 exit 1）
  P7 分支删除先于树等价核验 → AB-13：树等价登记载体（lint 检查 11）
  P8 设计口径与实跑接口不符 → 本单：schema 钉版 + golden argv 冒烟
                              （engines.expand_argv 真实展开路径冻结值）

红 = 8 类历史失误逐类复放必拦（本文件各复放样本内嵌；新载体缺失即红）。
零 V1 边触碰；零生产 import 面变化。
"""

import ast
import importlib.util
import io
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
if str(_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(_ROOT / "scripts"))

import lint_arch_refs as lint  # noqa: E402

import yaml  # noqa: E402

_CI_PATH = _ROOT / ".github" / "workflows" / "ci.yml"
_RIPPLES_YAML = _ROOT / "config" / "orchestration" / "version_ripples.yaml"
_GOVERNANCE_DIR = _ROOT / "tests" / "governance"
_ENGINES_TEST = _ROOT / "tests" / "engines" / "test_engines_schema.py"
_EVIDENCE_TEST = _ROOT / "tests" / "evidence" / "test_integration_verify.py"

# P2 涟漪清单钉住集（削减 = 门禁弱化必拦；增项走变更控制同步本集）
_RIPPLE_PINNED_IDS = ["agents_header", "index_header", "dist_header",
                      "changelog_latest"]

# P8 golden argv（冻结值 · engines.expand_argv 真实展开路径）。模板经 engines.yaml
# pyrit 主条目动态取值 + 首词元动态构造（V14 纪律：本文件零引擎 CLI 字面量）。
_GOLDEN_REQUEST = {
    "scenario": "garak.mock_smoke",
    "target_ref": "mock_exam",
    "target_path": "config/targets/mock_exam.yaml",
    "exchange_dir": "exchange/20261231T000000Z-ab19c0",
    "run_id": "20261231T000000Z-ab19c0",
}
_GOLDEN_ARGV = ["pyrit" + "_scan", "run", "garak.mock_smoke",
                "--target", "mock_exam"]


def _pyrit_cli_template() -> str:
    doc = yaml.safe_load(_read(_ROOT / "config" / "engines.yaml"))
    for engine in doc.get("engines") or []:
        if isinstance(engine, dict) and engine.get("id") == "pyrit":
            return engine["cli_template"]
    raise AssertionError("engines.yaml 缺少 pyrit 主条目（P8 golden 前置）")


def _read(path: pathlib.Path) -> str:
    with io.open(path, "r", encoding="utf-8") as f:
        return f.read()


def _import_mod(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _static_checks_section() -> str:
    """static-checks job 体 = 文件头至下一个顶层 job 定界前（同 test_p0b 口径）。"""
    return _read(_CI_PATH).split("\n  arch-docs-consistency:")[0]


def _mock_scope_mod():
    return _import_mod("test_mock_scope_meta",
                       _GOVERNANCE_DIR / "test_mock_scope_meta.py")


def _tiv_mod():
    return _import_mod("test_integration_verify", _EVIDENCE_TEST)


class P1GateParityCarrier(unittest.TestCase):
    """P1（AB-13 载体在位核对）：豁免单源 + lint/CI parity 互检绿。"""

    def test_live_parity_green(self):
        problems = []
        lint.check_gate_parity(problems)
        self.assertEqual([], problems)


class P2VersionRipples(unittest.TestCase):
    """P2（本单新载体）：SSOT 升版涟漪清单声明式机械化（基线 4.6 节建议 4）。"""

    def test_registry_exists_pinned_schema_and_spots(self):
        self.assertTrue(_RIPPLES_YAML.is_file(),
                        "version_ripples.yaml 缺失（声明式涟漪清单在位性）")
        data = yaml.safe_load(_read(_RIPPLES_YAML))
        self.assertEqual(1, data.get("schema_version"), "涟漪清单 schema 钉版 v1")
        ripples = data.get("ripples")
        self.assertIsInstance(ripples, list) and self.assertTrue(ripples)
        ids = [r.get("id") for r in ripples]
        self.assertEqual(_RIPPLE_PINNED_IDS, ids,
                         "涟漪清单条目集漂移（削减 = 门禁弱化必拦；增项走变更控制）")
        for r in ripples:
            self.assertIn("{version}", r.get("pattern", ""),
                          "pattern 必须携带 {version} 占位符（升版机械替换点）")
            self.assertTrue(r.get("path"), "条目缺 path")

    def test_live_all_spots_carry_current_version(self):
        problems = []
        lint.check_version_ripples(problems)
        self.assertEqual([], problems)

    def test_replay_stale_spot_blocked_and_named(self):
        # 复放历史失误 P2：某涟漪点停留在旧版本（升版漏改）→ 必拦且点名路径
        with tempfile.TemporaryDirectory() as td:
            stale = pathlib.Path(td) / "stale_header.md"
            stale.write_text("> plan: v0.0 | 2000-01-01\n", encoding="utf-8")
            yml = pathlib.Path(td) / "version_ripples.yaml"
            yml.write_text(
                "schema_version: 1\n"
                "ripples:\n"
                "  - id: stale_header\n"
                "    path: " + str(stale).replace("\\", "/") + "\n"
                "    pattern: 'plan: v{version}'\n",
                encoding="utf-8")
            problems = []
            with mock.patch.object(lint, "VERSION_RIPPLES_YAML", str(yml)):
                lint.check_version_ripples(problems)
            self.assertEqual(1, len(problems), "旧版本残spot必拦")
            self.assertIn("stale_header.md", problems[0], "报错必须点名未升版路径")

    def test_replay_missing_registry_blocked(self):
        with mock.patch.object(
                lint, "VERSION_RIPPLES_YAML",
                str(pathlib.Path(tempfile.gettempdir()) / "no_such_ripples.yaml")):
            problems = []
            lint.check_version_ripples(problems)
        self.assertTrue(any("version_ripples.yaml" in p for p in problems),
                        "清单缺失 fail-closed 必拦")

    def test_replay_empty_ripples_blocked(self):
        with tempfile.TemporaryDirectory() as td:
            yml = pathlib.Path(td) / "version_ripples.yaml"
            yml.write_text("schema_version: 1\nripples: []\n", encoding="utf-8")
            problems = []
            with mock.patch.object(lint, "VERSION_RIPPLES_YAML", str(yml)):
                lint.check_version_ripples(problems)
            self.assertTrue(problems, "空清单 fail-closed 必拦（防空豁免）")


class P3V1EdgeDriftNaming(unittest.TestCase):
    """P3（本单新载体）：V1 精确边集漂移点名报告（基线 4.6 节建议 8）。

    历史失误复放：新 import 边落码而未先行登记 V1——旧报错仅整表倾倒，
    修复后报错文案必须点名未登记边与登记动作。
    """

    @classmethod
    def setUpClass(cls):
        cls.tiv = _tiv_mod()

    def test_identity_report_clean(self):
        self.assertEqual(
            "", self.tiv.v1_edge_drift_report(set(self.tiv.EXPECTED_V1_EDGES)),
            "登记边集自等价：零漂移零报告")

    def test_replay_unregistered_edge_named(self):
        poisoned = set(self.tiv.EXPECTED_V1_EDGES) | {("rogue_mod", "ledger")}
        report = self.tiv.v1_edge_drift_report(poisoned)
        self.assertIn("未登记", report, "漂移报告必须点名未登记边类别")
        self.assertIn("rogue_mod", report, "报错必须点名未登记边源模块")
        self.assertIn("ledger", report, "报错必须点名未登记边目标模块")

    def test_replay_missing_registered_edge_named(self):
        reduced = set(self.tiv.EXPECTED_V1_EDGES) - {("run", "scope")}
        report = self.tiv.v1_edge_drift_report(reduced)
        self.assertIn("缺失", report, "漂移报告必须点名已登记边缺失类别")
        self.assertIn("run", report, "报错必须点名缺失边")
        self.assertIn("scope", report)


class P4MockScopeCarrier(unittest.TestCase):
    """P4（AB-10 载体在位核对 + 复放）：mock 假绿必拦。"""

    def test_replay_bare_interception_blocked(self):
        m = _mock_scope_mod()
        with tempfile.TemporaryDirectory() as td:
            bad = pathlib.Path(td) / "t_bare_mock.py"
            bad.write_text(
                "from unittest import mock\n"
                "class T(unittest.TestCase):\n"
                "    def test_x(self):\n"
                "        with mock.patch('subprocess.run'):\n"
                "            pass\n",
                encoding="utf-8")
            violations = m.scan_file(bad)
            self.assertTrue(violations, "裸拦截 subprocess 零消费零委托必拦")
            self.assertTrue(
                any("subprocess" in v[2] for v in violations),
                "违例报告点名 patch 目标")


class P5CountingSingleFunction(unittest.TestCase):
    """P5（AB-04 载体在位核对 + 复放）：splitlines 语义单点，幻影行必非。"""

    def test_trailing_newline_no_phantom_line(self):
        with tempfile.TemporaryDirectory() as td:
            f = pathlib.Path(td) / "AGENTS.md"
            f.write_text("a\nb\nc\n", encoding="utf-8")  # 尾换行 3 内容行
            n = lint._handwritten_lines(str(f))
            self.assertEqual(3, n, "splitlines 口径：尾换行文件不产幻影行")
            self.assertNotEqual(4, n, "split 换行枚举旧口径（+1 幻影行）必非")


class P6PorcelainGate(unittest.TestCase):
    """P6（本单新载体）：porcelain 净前移到 PR 门（基线 4.6 节建议 6）。"""

    def test_static_checks_has_porcelain_step(self):
        sec = _static_checks_section()
        self.assertIn("git status --porcelain", sec,
                      "static-checks 必须含 porcelain 净检查步骤（PR 门产物残留必拦）")
        self.assertIn("exit 1", sec, "非净必须 fail-closed exit 1")

    def test_porcelain_step_positioned_after_generation(self):
        sec = _static_checks_section()
        idx_gen = sec.find("generate_index")
        idx_por = sec.find("git status --porcelain")
        self.assertGreater(idx_por, idx_gen,
                           "porcelain 步骤必须位于生成类步骤之后（净前移 = 门末端兜底）")

    def test_pinned_manifest_not_rewritten_at_runtime(self):
        """P6 首战实录复放（CI run 52922545280）：golden 冷启动 generate_fixtures
        运行时改写入库钉版清单 MANIFEST.sha256（tracked）→ 工作树残留 → PR 门
        拦截。修复契约 = 钉版清单在位时禁改写（gitignored attempt 产物照常生成，
        清单漂移由 test_01 逐哈希复核 fail-closed 承担）。"""
        m = _import_mod(
            "test_mechanism_golden_baseline",
            _ROOT / "tests" / "framework" / "test_mechanism_golden_baseline.py")
        with tempfile.TemporaryDirectory() as td:
            gdir = pathlib.Path(td) / "mechanisms"
            gdir.mkdir()
            man = gdir / "MANIFEST.sha256"
            man.write_text("pinned-pinned\n", encoding="utf-8")
            with mock.patch.object(m, "GOLDEN_DIR", gdir), \
                 mock.patch.object(m, "MANIFEST_PATH", man):
                m.generate_fixtures()
            self.assertEqual("pinned-pinned\n", man.read_text(encoding="utf-8"),
                             "钉版清单在位时运行时禁改写（tracked 残留 = P6 必拦）")
            self.assertTrue(list(gdir.glob("*/attempt_*.json")),
                            "gitignored 运行产物照常生成（冷启动可用性不变）")


class P7TreeEquivCarrier(unittest.TestCase):
    """P7（AB-13 载体在位核对 + 复放）：树等价登记载体。"""

    def test_live_tree_equiv_green(self):
        problems = []
        lint.check_tree_equiv_carriers(problems)
        self.assertEqual([], problems)

    def test_replay_stripped_carrier_blocked(self):
        with tempfile.TemporaryDirectory() as td:
            stripped = pathlib.Path(td) / "stripped.md"
            stripped.write_text("收口：PR 合并后删分支。\n", encoding="utf-8")
            problems = []
            with mock.patch.object(
                    lint, "TREE_EQUIV_CARRIERS", (str(stripped),)):
                lint.check_tree_equiv_carriers(problems)
            self.assertTrue(
                any("树等价" in p for p in problems),
                "登记载体缺树等价命令必拦")


class P8GoldenArgv(unittest.TestCase):
    """P8（本单新载体）：schema 钉版 + golden argv 冒烟（基线 4.6 节建议 7）。"""

    def test_golden_argv_real_expansion_path(self):
        from glue import engines as engines_mod
        entry = {"cli_template": _pyrit_cli_template()}
        argv = engines_mod.expand_argv(entry, dict(_GOLDEN_REQUEST), 120)
        self.assertEqual(_GOLDEN_ARGV, argv,
                         "golden argv 漂移 = 设计口径与实跑接口不符（P8 必拦；"
                         "变更须经变更控制同步冻结值）")

    def test_engines_schema_hosts_golden_carrier(self):
        text = _read(_ENGINES_TEST)
        self.assertIn("golden", text.lower(),
                      "test_engines_schema 必须常驻 golden argv 钉版载体（扩展既有"
                      "契约面，禁私有检查脚本）")

    def test_intent_schema_version_pinned(self):
        doc = yaml.safe_load(_read(_ROOT / "glue" / "intent_to_cli.yaml"))
        self.assertEqual(1, doc.get("schema_version"),
                         "映射契约 schema 钉版 v1（结构变更须递增并同步消费端）")


if __name__ == "__main__":
    unittest.main()
