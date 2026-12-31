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
    "ApprovalGate",
    "ApprovalTokenAuthority",
    "BOUND_STATE",
    "BoundsCounter",
    "CampaignLedger",
    "ContractError",
    "ExecutionTokenAuthority",
    "FusionController",
    "NODE_OUTCOMES",
    "OSAI_DECOY_NODE_ID",
    "OSAI_DRILL_CHAOS_KINDS",
    "OSAI_GATE_NODE_ID",
    "OSAI_MODULE_TOTAL",
    "OSAI_NODE_MACHINE_GROUP",
    "OSAI_NODE_MODULES",
    "OSAI_PROOF_NODE_ID",
    "OpsecLoop",
    "OsaiDrillPlanner",
    "OverheadGovernor",
    "PATH_CONDITIONS",
    "PATH_OPS_CLOSED",
    "PathExecutor",
    "RunBlocked",
    "ScoreAwareScheduler",
    "StageEvaluator",
    "StageOrderError",
    "TASK_BUDGET_UNITS",
    "_build_task_contract",
    "_contains_injection",
    "_emit",
    "_ensure_campaign_layout",
    "_estimate_tokens",
    "_find_cycle",
    "_kill_switch_active",
    "_osai_machine_fill",
    "_pick_action_for_node",
    "_planner_trigger_event",
    "_rebind_step_digest",
    "_resolve_component_by_capability",
    "_rsc_autonomy_gate",
    "_rsc_blocked_autonomy",
    "_rsc_compile_and_budget",
    "_rsc_execute_nodes",
    "_rsc_finalize",
    "_rsc_select_template",
    "_scope_digest",
    "_spawn_argv",
    "_target_capability_names",
    "_wilson_ci_95",
    "adapt_plan_to_budget",
    "apply_decoy_stop_loss",
    "assert_no_stopped_branch_action",
    "build_osai_ab_comparison",
    "build_run_argv",
    "canonical_sha256",
    "compile_static_path",
    "consume_plan",
    "default_outcome_resolver",
    "fusion_envelope_from_scope",
    "load_catalog",
    "load_contracts",
    "load_path_templates",
    "load_planner_config",
    "load_profiles",
    "main",
    "make_planner_runtime_callable",
    "non_snake_case_keys",
    "normalize_level",
    "plan_to_playbook",
    "policy_gate",
    "project_l1_step",
    "resolve_effective_level",
    "run_hybrid_campaign",
    "run_osai_drill",
    "run_static_campaign",
    "run_static_playbook",
    "scope_payload_from_verify",
    "scope_verify_argv",
    "score_osai_drill",
    "t1_promotion_candidate",
    "validate_path_template",
    "validate_playbook",
    "validate_profile",
    "validate_task_contract",
    "write_campaign_checkpoint",
    "write_osai_drill_archive",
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


def _top_level_bound_names(tree: ast.Module) -> set:
    """facade 实际承载面 = 顶层全部绑定（def/class/赋值/re-export import）。"""
    bound = set()
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            bound.add(node.name)
        elif isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name):
                    bound.add(t.id)
        elif isinstance(node, ast.ImportFrom):
            bound.update(a.asname or a.name for a in node.names)
        elif isinstance(node, ast.Import):
            bound.update((a.asname or a.name) for a in node.names)
    return bound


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
        """V1 边集护栏：orchestrate 顶层 glue.* import 集合 ⊆ 白名单（零新增；白名单为
        准入集非必须集——实测 orchestrate 无 planner 出边属合规，P1 §四「以 AST 实测为准」）。"""
        edges = set()
        for node in self.tree.body:
            if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("glue."):
                edges.add(node.module.split(".", 1)[1])
            elif isinstance(node, ast.Import):
                for a in node.names:
                    if a.name.startswith("glue."):
                        edges.add(a.name.split(".", 1)[1])
        new_edges = edges - V1_OUT_EDGES
        self.assertEqual(new_edges, set(),
                         f"V1 出边漂移（队列红线：仅 AB-15 可登记，其余单禁触）: new={new_edges}")

    def test_consumer_surface_static(self):
        """消费方兼容护栏（静态 AST · 零环境依赖）：全仓 glue/ 与 tests/ 对
        glue.orchestrate 的 ImportFrom 引用符号（含函数内惰性 import）⊆ 冻结清单。"""
        referenced = set()
        for path in list((_ROOT / "glue").glob("*.py")) + list((_ROOT / "tests").rglob("*.py")):
            try:
                tree = ast.parse(path.read_text(encoding="utf-8"))
            except (OSError, SyntaxError, UnicodeDecodeError):
                continue
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and node.module == "glue.orchestrate":
                    referenced.update(a.name for a in node.names)
        self.assertTrue(referenced, "全仓应存在 glue.orchestrate 引用（护栏空集 = 扫描失效）")
        missing = referenced - set(FACADE_FROZEN)
        self.assertEqual(missing, set(), f"消费方引用符号超出冻结清单: {missing}")
        defined = _top_level_bound_names(self.tree)
        self.assertEqual(referenced - defined, set(),
                         f"orchestrate 顶层绑定缺失消费方所需符号: {referenced - defined}")


if __name__ == "__main__":
    unittest.main()
