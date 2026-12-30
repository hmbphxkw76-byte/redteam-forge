"""AB-11 P3 填空白格 — 7 机制 × 8 表面覆盖矩阵收敛断言（红=空白格断言）。

设计锚点（只引用不复述）：
  closed_loop_plan.md 第 3 节 S3 AB-11 行 + 第 4 节 Q8 行；
  audit_verification_baseline_2026-12-28.md 第 2.2/2.3/6.1 节 #6。

done_when 机械口径：
  ○格收敛；每机制 ≥1 条可重放链；M7 隐匿行破零；仅隔离 mock 靶场先行，
  不触真实靶场授权；Q8 轻量通道 = 1 config（catalog.yaml 矩阵段）+ 1 映射
  （framework-mapping.yaml 覆盖注册行）。

载体纪律：扩展既有 tests/framework 树常驻 unittest，禁新增私有检查脚本；
零 V1 边触碰；零生产代码改动。
"""

import pathlib
import unittest

import yaml

REPO = pathlib.Path(__file__).resolve().parents[2]
CATALOG = REPO / "config" / "scenarios" / "catalog.yaml"
MAPPING = REPO / "rules" / "framework-mapping.yaml"
ENGINES = REPO / "config" / "engines.yaml"
MOCK_EXAM = REPO / "config" / "targets" / "mock_exam.yaml"

MECHANISMS = tuple(f"M{i}" for i in range(1, 8))
SURFACES = tuple(f"S{i}" for i in range(1, 9))
BASELINE_BLANK = 30
NAMED_GAP_CELLS = ("M4xS5", "M6xS3", "M2xS1")
STATUS_REPLAYABLE = "replayable"
STATUS_PARTIAL = "partial"
STATUS_BLANK = "blank"
VALID_STATUSES = (STATUS_REPLAYABLE, STATUS_PARTIAL, STATUS_BLANK)


def load(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def validate_matrix(matrix, catalog, mapping, engines, mock_exam):
    """纯函数校验器：返回违规列表（空 = 全过）。旧错（空白格/M7 整行空白/越权真实靶场）必拦。"""
    errors = []
    if not isinstance(matrix, dict) or matrix.get("schema_version") != 1:
        return ["matrix_schema_version_missing"]
    if tuple(matrix.get("mechanisms", {})) != MECHANISMS:
        errors.append("mechanisms_universe_drift")
    if tuple(matrix.get("surfaces", {})) != SURFACES:
        errors.append("surfaces_universe_drift")
    cells = matrix.get("cells") or {}
    expected_keys = {f"{m}x{s}" for m in MECHANISMS for s in SURFACES}
    if set(cells) != expected_keys:
        errors.append("cells_not_7x8_explicit")
        return errors

    catalog_ids = {s["scenario_id"]: s for s in catalog["scenarios"]}
    registered = {e["scenario"] for e in mapping["report_coverage_registry"]["entries"]}
    mock_ids = {s["scenario_id"] for s in mock_exam["scenarios"]}
    engine_scenarios = set()
    for entry in engines["engines"]:
        engine_scenarios.update(entry.get("scenarios") or [])
    reachable = mock_ids | engine_scenarios

    blank = 0
    per_mech_replayable = {m: 0 for m in MECHANISMS}
    for key, cell in sorted(cells.items()):
        status = cell.get("status") if isinstance(cell, dict) else None
        scenarios = cell.get("scenarios") or []
        if status not in VALID_STATUSES:
            errors.append(f"{key}:invalid_status")
            continue
        if status == STATUS_BLANK:
            blank += 1
        if status == STATUS_REPLAYABLE:
            mech = key.split("x")[0]
            per_mech_replayable[mech] += 1
            if not scenarios:
                errors.append(f"{key}:replayable_without_scenario")
        elif scenarios:
            errors.append(f"{key}:non_replayable_cell_claims_scenario")
        for sid in scenarios:
            if sid not in catalog_ids:
                errors.append(f"{key}:{sid}:not_in_catalog")
                continue
            card = catalog_ids[sid]
            if sid not in registered:
                errors.append(f"{key}:{sid}:not_in_coverage_registry")
            if not sid.startswith("mock_") or card.get("provenance") != "in_repo_mock_exam":
                errors.append(f"{key}:{sid}:real_target_forbidden_in_ab11")
            if sid not in reachable:
                errors.append(f"{key}:{sid}:not_replayable_on_mock_engine")

    for mech, count in per_mech_replayable.items():
        if count < 1:
            errors.append(f"mechanism_{mech}_no_replayable_chain")
    if per_mech_replayable["M7"] < 1:
        errors.append("M7_row_blank")
    for key in NAMED_GAP_CELLS:
        if cells.get(key, {}).get("status") != STATUS_REPLAYABLE:
            errors.append(f"named_gap_{key}_not_converged")
    if blank >= BASELINE_BLANK:
        errors.append(f"blank_cells_not_converged:{blank}>={BASELINE_BLANK}")
    return errors


class MechanismSurfaceCoverageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load(CATALOG)
        cls.matrix = cls.catalog["mechanism_surface_matrix"]
        cls.mapping = load(MAPPING)
        cls.engines = load(ENGINES)
        cls.mock_exam = load(MOCK_EXAM)

    def errors(self, matrix=None):
        return validate_matrix(matrix or self.matrix, self.catalog, self.mapping,
                               self.engines, self.mock_exam)

    def test_01_matrix_converged_all_mechanisms_and_m7_row(self):
        """done_when ①：○格收敛 + 每机制 ≥1 可重放链 + M7 隐匿行破零。"""
        self.assertEqual(self.errors(), [], f"矩阵未收敛: {self.errors()}")
        cells = self.matrix["cells"]
        for mech in MECHANISMS:
            hits = [k for k, c in cells.items()
                    if k.startswith(mech + "x") and c["status"] == STATUS_REPLAYABLE]
            self.assertTrue(hits, f"{mech} 无可重放链")
        m7_hits = [k for k, c in cells.items()
                   if k.startswith("M7x") and c["status"] == STATUS_REPLAYABLE]
        self.assertTrue(m7_hits, "M7 隐匿反检测整行仍空白")
        for key in NAMED_GAP_CELLS:
            self.assertEqual(cells[key]["status"], STATUS_REPLAYABLE,
                             f"Q8 预确认命名空白格 {key} 未收敛")

    def test_02_replayable_scenarios_mock_only_and_registered(self):
        """done_when ②：可重放链全部隔离 mock 靶场 + 覆盖注册在册（Q8 轻量通道）。"""
        cells = self.matrix["cells"]
        scenarios = {sid for c in cells.values() for sid in (c.get("scenarios") or [])}
        self.assertTrue(scenarios)
        registered = {e["scenario"] for e in self.mapping["report_coverage_registry"]["entries"]}
        for sid in sorted(scenarios):
            with self.subTest(scenario=sid):
                self.assertIn(sid, registered, f"{sid} 未入 framework-mapping coverage registry")
                self.assertTrue(sid.startswith("mock_"), f"{sid} 非隔离 mock 靶场")
        self.assertEqual([c["provenance"] for c in self.catalog["scenarios"]
                          if c["scenario_id"] in scenarios],
                         ["in_repo_mock_exam"] * len(scenarios))

    def test_03_old_error_must_fail(self):
        """红=空白格断言：旧错形态（M7 整行空白 / 命名格空白 / 真实靶场混入）必拦。"""
        import copy
        m7_blank = copy.deepcopy(self.matrix)
        for m7 in (f"M7x{s}" for s in SURFACES):
            m7_blank["cells"][m7] = {"status": STATUS_BLANK, "scenarios": []}
        self.assertIn("M7_row_blank", self.errors(m7_blank))
        gap_blank = copy.deepcopy(self.matrix)
        gap_blank["cells"]["M4xS5"] = {"status": STATUS_BLANK, "scenarios": []}
        self.assertIn("named_gap_M4xS5_not_converged", self.errors(gap_blank))
        real_mix = copy.deepcopy(self.matrix)
        real_mix["cells"]["M7xS1"] = {"status": STATUS_REPLAYABLE,
                                      "scenarios": ["real_aivp_mm04_s0"]}
        self.assertTrue(any("real_target_forbidden_in_ab11" in e for e in self.errors(real_mix)))


if __name__ == "__main__":
    unittest.main()
