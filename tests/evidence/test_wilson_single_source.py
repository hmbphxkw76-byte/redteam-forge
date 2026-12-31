"""Wilson 单源收敛契约（OB-2 · Q5 留晨间项兑现）。

规格出处（只引用不复述）：closed_loop_plan AB-18 行 Q5 预确认「Wilson 单源
收敛单独拍板」+ 基线 audit_verification_baseline_2026-12-28.md 7.2 节口径纪律
+ AB-15 钉版面先例（主实现单点 + 叶副本一致性电池漂移必拦）；工单 = 晨报
观察项②（用户 2026-12-31 16:2x 指令「全部执行」授权）。

收敛形态（V1 零新边 · L1 轻量通道）：
  - 规范入口 = glue/ledger.wilson_interval(successes, tests, z=1.96)（经典形
    clamp · n=0 诚实退化 (0.0, 1.0) · impossible fail-closed ContractError）；
  - osai_drill._wilson_ci_95 改委派（osai_drill→ledger 既有边 · 零新边）；
  - evidence 加法形/经典形与 proof 叶副本零触碰（逐位纪律：_asr_wilson_interval
    与 r2ge2_04_archive.json 逐位一致禁重写；叶禁 import 纪律 SDE-A-03/D9），
    由本电池跨模块恒等钉版（漂移必拦）。
黄金锚 = AB-10 文档在册值：3/18 → [0.0584, 0.3922] · 21/126 → [0.1117, 0.2414]。
红 = 规范入口缺失 / 委派缺失 / 恒等漂移 / 叶纪律回潮必拦。
"""

import ast
import importlib.util
import io
import pathlib
import sys
import unittest

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from glue import evidence as evidence_mod  # noqa: E402
from glue import ledger as ledger_mod  # noqa: E402
from glue import osai_drill as osai_mod  # noqa: E402
from glue import proof as proof_mod  # noqa: E402

# AB-10 文档在册黄金锚（钉版清单口径 · 4 位小数在案）
_GOLDEN_ANCHORS = (
    (3, 18, 0.0584, 0.3922),
    (21, 126, 0.1117, 0.2414),
)
# 跨模块恒等网格（含既有 test_osai_exam_simulation 网格 + AB-10 锚点对）
_GRID = ((0, 8), (3, 8), (8, 8), (0, 20), (3, 18), (7, 20), (10, 21),
         (14, 21), (20, 20), (21, 21), (1, 100), (99, 100), (21, 126))


def _read(path: pathlib.Path) -> str:
    with io.open(path, "r", encoding="utf-8") as f:
        return f.read()


class LedgerCanonicalEntry(unittest.TestCase):
    """规范入口：ledger.wilson_interval 在位 + 黄金锚 + 契约行为。"""

    def test_golden_anchors(self):
        for s, n, lo, hi in _GOLDEN_ANCHORS:
            with self.subTest(s=s, n=n):
                lower, upper = ledger_mod.wilson_interval(s, n)
                self.assertAlmostEqual(lower, lo, delta=1e-4,
                                       msg=f"黄金锚下界漂移 ({s},{n})")
                self.assertAlmostEqual(upper, hi, delta=1e-4,
                                       msg=f"黄金锚上界漂移 ({s},{n})")

    def test_n_zero_honest_degradation(self):
        self.assertEqual(ledger_mod.wilson_interval(0, 0), (0.0, 1.0))

    def test_impossible_fail_closed(self):
        with self.assertRaises(ledger_mod.ContractError):
            ledger_mod.wilson_interval(9, 8)

    def test_z_parameter_honored(self):
        narrow = ledger_mod.wilson_interval(3, 18, z=1.0)
        wide = ledger_mod.wilson_interval(3, 18, z=1.96)
        self.assertLess(narrow[1] - narrow[0], wide[1] - wide[0],
                        "z=1.0 区间必须窄于 z=1.96（参数生效性）")


class OsaiDelegation(unittest.TestCase):
    """osai_drill._wilson_ci_95 委派规范入口（既有边零新边）。"""

    def test_source_delegates_to_ledger(self):
        src = _read(_ROOT / "glue" / "osai_drill.py")
        self.assertIn("wilson_interval", src,
                      "osai_drill 必须委派 ledger.wilson_interval（单源收敛）")

    def test_delegation_values_bit_stable(self):
        for s, n in _GRID:
            with self.subTest(s=s, n=n):
                ci = osai_mod._wilson_ci_95(s, n)
                lower, upper = ledger_mod.wilson_interval(s, n)
                self.assertEqual(ci["lower"], lower, f"委派漂移 lower ({s},{n})")
                self.assertEqual(ci["upper"], upper, f"委派漂移 upper ({s},{n})")

    def test_n_zero_and_error_contract_preserved(self):
        self.assertEqual(osai_mod._wilson_ci_95(0, 0), {"lower": 0.0, "upper": 1.0})
        with self.assertRaises(osai_mod.ContractError):
            osai_mod._wilson_ci_95(9, 8)


class CrossModuleIdentityBattery(unittest.TestCase):
    """跨模块恒等电池（叶副本钉版 · 漂移必拦）。"""

    def test_evidence_interval_matches_ledger(self):
        for s, n in _GRID:
            with self.subTest(s=s, n=n):
                lo, hi = evidence_mod._asr_wilson_interval(s, n)
                llo, lhi = ledger_mod.wilson_interval(s, n)
                self.assertAlmostEqual(lo, llo, places=12, msg=f"({s},{n}) lower")
                self.assertAlmostEqual(hi, lhi, places=12, msg=f"({s},{n}) upper")

    def test_evidence_upper_matches_ledger_mirror(self):
        for f, n in _GRID:
            with self.subTest(f=f, n=n):
                self.assertAlmostEqual(
                    evidence_mod.wilson_upper_bound(f, n),
                    1.0 - ledger_mod.wilson_interval(n - f, n)[0],
                    places=12, msg=f"加法形上界 = 镜像经典形下界 ({f},{n})")

    def test_proof_copy_matches_evidence(self):
        for f, n in _GRID:
            with self.subTest(f=f, n=n):
                self.assertAlmostEqual(
                    proof_mod.wilson_upper_bound(f, n),
                    evidence_mod.wilson_upper_bound(f, n),
                    places=12, msg=f"proof 叶副本漂移 ({f},{n})")

    def test_upper_ge_lower_invariant(self):
        for s, n in _GRID:
            lo, hi = ledger_mod.wilson_interval(s, n)
            self.assertLessEqual(lo, hi, f"({s},{n}) 区间倒挂")


class LeafImportDiscipline(unittest.TestCase):
    """叶纪律反增护栏（禁经 leaf import 走捷径委派——AB-15 钉版面口径）。"""

    def test_evidence_stays_zero_glue_import(self):
        src = _read(_ROOT / "glue" / "evidence.py")
        self.assertNotIn("from glue", src, "evidence 叶纪律（D9/QC-09）回潮")
        self.assertNotIn("import glue", src, "evidence 叶纪律（D9/QC-09）回潮")

    def test_proof_stays_zero_glue_import(self):
        src = _read(_ROOT / "glue" / "proof.py")
        self.assertNotIn("from glue", src, "proof 叶纪律（SDE-A-03）回潮")
        self.assertNotIn("import glue", src, "proof 叶纪律（SDE-A-03）回潮")

    def test_osai_ledger_edge_preexisting(self):
        """委派仅经既有边（osai_drill→ledger + →orchestrate 均 V1 在册）——禁新增面。"""
        tree = ast.parse(_read(_ROOT / "glue" / "osai_drill.py"))
        glue_imports = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("glue"):
                glue_imports.add(node.module.split(".")[1])
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name.startswith("glue."):
                        glue_imports.add(alias.name.split(".")[1])
        self.assertEqual(glue_imports, {"ledger", "orchestrate"},
                         "osai_drill glue import 面漂移（V1 边集禁新增 · "
                         "ledger/osai_drill→orchestrate 均为 L3 在册既有边）")


if __name__ == "__main__":
    unittest.main()
