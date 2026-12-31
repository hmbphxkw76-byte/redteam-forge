# -*- coding: utf-8 -*-
"""AB-17 C4 orchestrate 门面与巨文件拆分 · 零新边合规口径契约测试（红→绿）。

工单 = 2026-12-30_queue.md AB-17 行（Q4 条件单 · 已拍板口径）+ closed_loop_plan.md 第 3 节
AB-17 行（L0/L1 · V1 + 冻结锚点零意外触碰 · 红=锚点漂移必拦 · revert 单 PR）。

合规口径（队列红线「V1 边集仅 AB-15 按 Q3 明文登记，其余单禁触」推导）：
- 禁新增 orchestrate 顶层 glue.* import（拆出独立模块会产生新 V1 边 → L0 须另行拍板，
  本单不走该路径）；故 AB-17 合规实施 = 同文件巨函数结构化 + 显式 facade（__all__ 冻结）。
- Q4 拍板意图的 StageEvaluator/PathExecutor/FusionController 三类已在位（AB-16 与更早
  改造产物），本契约冻结其公共面防回涨。

旧错必失败（决策 177 硬判据）：
- 巨函数回填（run_static_campaign/run_static_playbook 行数超限）必拦；
- __all__ 缺失或面蔓延（顶层新增公共符号超出冻结清单）必拦；
- 新增顶层 glue import（V1 边漂移）必拦。
"""
from __future__ import annotations

import ast
import io
import pathlib
import unittest

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
ORCH = _ROOT / "glue" / "orchestrate.py"

# 白名单六出边（tests/evidence/test_integration_verify.py V1 精确边集 · orchestrate 侧）
V1_OUT_EDGES = {"opsec", "planner", "ledger", "budget_governance", "approval", "osai_drill"}

# facade 冻结清单 = AB-17 实施时点既有顶层公共符号（31 个 · 消费方 osai_drill + 17 测试文件）
FACADE_FROZEN = [
    "StageOrderError", "validate_task_contract", "StageEvaluator", "RunBlocked",
    "load_catalog", "load_path_templates", "validate_path_template",
    "compile_static_path", "adapt_plan_to_budget", "scope_verify_argv",
    "plan_to_playbook", "consume_plan", "build_run_argv", "default_outcome_resolver",
    "OpsecLoop", "PathExecutor", "ScoreAwareScheduler", "apply_decoy_stop_loss",
    "assert_no_stopped_branch_action", "run_static_campaign", "run_static_playbook",
    "normalize_level", "load_planner_config", "resolve_effective_level",
    "FusionController", "t1_promotion_candidate", "write_campaign_checkpoint",
    "scope_payload_from_verify", "fusion_envelope_from_scope", "project_l1_step",
    "make_planner_runtime_callable", "run_hybrid_campaign", "main",
]


def _tree() -> ast.Module:
    with io.open(ORCH, "r", encoding="utf-8") as f:
        return ast.parse(f.read())


def _top_level_public(tree: ast.Module) -> list[str]:
    names = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and not node.name.startswith("_"):
            names.append(node.name)
    return names


def _func_body_lines(tree: ast.Module, name: str) -> int:
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return node.end_lineno - node.lineno + 1
    return -1


class TestOrchestrateFacadeContract(unittest.TestCase):
    """AB-17 C4 · 显式 facade interface（零新边合规口径）。"""

    def setUp(self):
        self.tree = _tree()

    def test_dunder_all_present_and_frozen(self):
        """旧错必失败：__all__ 缺失（现势）→ 红；实施后冻结面 == 清单。"""
        found = None
        for node in self.tree.body:
            if isinstance(node, ast.Assign):
                for t in node.targets:
                    if isinstance(t, ast.Name) and t.id == "__all__":
                        found = node
        self.assertIsNotNone(found, "orchestrate.py 缺显式 facade __all__（AB-17 红笔判据）")
        exported = ast.literal_eval(found.value)
        self.assertEqual(sorted(exported), sorted(FACADE_FROZEN),
                         "facade 冻结面漂移（禁面蔓延/禁私删公共入口）")

    def test_public_surface_subset_of_frozen(self):
        """顶层公共 def/class 必须全数入 __all__（结构化新增私有 _ 前缀函数不违规）。"""
        public = _top_level_public(self.tree)
        stray = [n for n in public if n not in FACADE_FROZEN]
        self.assertEqual(stray, [], f"顶层公共符号超出冻结清单（面蔓延）: {stray}")

    def test_run_static_campaign_decomposed(self):
        """旧错必失败：巨函数回填必拦（现势 ~307 行 → 上限 150）。"""
        lines = _func_body_lines(self.tree, "run_static_campaign")
        self.assertGreater(lines, 0, "run_static_campaign 缺失")
        self.assertLessEqual(lines, 150, f"run_static_campaign 仍为巨函数（{lines} 行 > 150 上限）")

    def test_run_static_playbook_decomposed(self):
        """旧错必失败：巨函数回填必拦（现势 ~230 行 → 上限 120）。"""
        lines = _func_body_lines(self.tree, "run_static_playbook")
        self.assertGreater(lines, 0, "run_static_playbook 缺失")
        self.assertLessEqual(lines, 120, f"run_static_playbook 仍为巨函数（{lines} 行 > 120 上限）")

    def test_v1_out_edges_unchanged(self):
        """V1 边集护栏：orchestrate 顶层 glue.* import 集合 == 白名单六边（零新增）。"""
        edges = set()
        for node in self.tree.body:
            if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("glue."):
                edges.add(node.module.split(".", 1)[1])
            elif isinstance(node, ast.Import):
                for a in node.names:
                    if a.name.startswith("glue."):
                        edges.add(a.name.split(".", 1)[1])
        self.assertEqual(edges, V1_OUT_EDGES,
                         f"V1 出边漂移（队列红线：仅 AB-15 可登记，其余单禁触）: "
                         f"new={edges - V1_OUT_EDGES} lost={V1_OUT_EDGES - edges}")

    def test_consumers_importable_surface(self):
        """消费方兼容护栏：osai_drill 引用的公共符号仍可从 orchestrate 导入。"""
        import importlib
        mod = importlib.import_module("glue.orchestrate")
        for name in ["run_hybrid_campaign", "run_static_campaign", "run_static_playbook",
                     "StageEvaluator", "PathExecutor", "FusionController", "compile_static_path",
                     "consume_plan", "load_catalog", "load_planner_config"]:
            self.assertTrue(hasattr(mod, name), f"公共入口丢失: {name}")


if __name__ == "__main__":
    unittest.main()
