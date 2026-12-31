# -*- coding: utf-8 -*-
"""S-1 · AB-17 提取遗漏教训机械守卫（ops-improvement-loop 沉淀 · 决策表行配套载体）。

教训（2026-12-31 AB-17 实测）：巨函数提取（闭包 → 模块级函数）时手工列参数遗漏
分支专用变量（_rsc_autonomy_gate 漏 capability，仅自治委派分支使用）→ NameError
由编排回归 934 用例后置暴露（PR #410 修复 · 账本 AB-17 workorder_done 在案）。

守卫能力（旧错必失败 · 决策 177）：
1. 检测器对合成漏参数 fixture 必拦（`def f(): return capability` 形态 = 重构前原样）；
2. 真实 glue/orchestrate.py 全部 `_rsc_*` 提取函数 + run_static_campaign/playbook
   现状零未绑定名（引用 − 本地绑定 − 内建 ⊆ 参数 ∪ 模块级绑定）；
3. 该检测模式可复用于任意「提取重构」工单（import 本模块 assert_no_unbound_names）。

零生产代码改动、零新边（纯测试载体）；检测器若漏抓 fixture 即本测试红。
"""
from __future__ import annotations

import ast
import builtins
import io
import pathlib
import unittest

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
ORCH = _ROOT / "glue" / "orchestrate.py"

_BUILTIN_NAMES = frozenset(dir(builtins))


def _local_bindings(fn: ast.FunctionDef) -> set:
    """函数体内本地绑定名（赋值/for/with/except/comprehension/嵌套 def 参数与绑定）。"""
    local = set()
    for a in fn.args.args + fn.args.kwonlyargs:
        local.add(a.arg)
    if fn.args.vararg:
        local.add(fn.args.vararg.arg)
    if fn.args.kwarg:
        local.add(fn.args.kwarg.arg)

    class _V(ast.NodeVisitor):
        def visit_Name(self, node: ast.Name):
            if isinstance(node.ctx, (ast.Store, ast.Del)):
                local.add(node.id)

        def visit_FunctionDef(self, node: ast.FunctionDef):
            local.add(node.name)
            for a in node.args.args + node.args.kwonlyargs:
                local.add(a.arg)
            self.generic_visit(node)

        visit_AsyncFunctionDef = visit_FunctionDef

        def visit_Lambda(self, node: ast.Lambda):
            for a in node.args.args + node.args.kwonlyargs:
                local.add(a.arg)
            self.generic_visit(node)

        def visit_Comprehension(self, node: ast.comprehension):
            for t in ast.walk(node.target):
                if isinstance(t, ast.Name):
                    local.add(t.id)
            self.generic_visit(node)

        def visit_ExceptHandler(self, node: ast.ExceptHandler):
            if node.name:
                local.add(node.name)
            self.generic_visit(node)

    _V().visit(fn)
    return local


def assert_no_unbound_names(tree: ast.Module, fn_name: str,
                            module_bindings: set) -> list:
    """提取完整性检测器：函数体 Load 语境引用 − 本地绑定 − 内建 − 模块级绑定 = 必须为空。

    返回未绑定名清单（空 = 通过）；非空 = 提取遗漏参数（capability 型旧错）。
    """
    fn = next((n for n in ast.walk(tree)
               if isinstance(n, ast.FunctionDef) and n.name == fn_name), None)
    if fn is None:
        return [f"<function {fn_name} not found>"]
    local = _local_bindings(fn)
    unbound = set()
    for node in ast.walk(fn):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
            name = node.id
            if name not in local and name not in module_bindings \
                    and name not in _BUILTIN_NAMES:
                unbound.add(name)
    return sorted(unbound)


def _top_level_bound_names(tree: ast.Module) -> set:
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


class TestExtractionIntegrityGuard(unittest.TestCase):
    """S-1 · 检测器能力 + orchestrate 提取现状完整性。"""

    def setUp(self):
        self.tree = ast.parse(io.open(ORCH, "r", encoding="utf-8").read())
        self.module_bindings = _top_level_bound_names(self.tree)

    def test_detector_catches_missing_param_fixture(self):
        """旧错必失败 fixture：capability 型遗漏（引用无参数无模块定义）必拦。"""
        fixture = ast.parse(
            "def _rsc_autonomy_gate(goal):\n"
            "    return run_hybrid_campaign(capability=capability)\n")
        unbound = assert_no_unbound_names(fixture, "_rsc_autonomy_gate",
                                          _top_level_bound_names(fixture))
        self.assertIn("capability", unbound,
                      "检测器未抓到 capability 型遗漏（守卫失效 = 本测试红）")
        self.assertIn("run_hybrid_campaign", unbound,
                      "模块级函数未在绑定面时同样须报（fixture 双名验证）")

    def test_detector_clean_function_passes(self):
        """反例：参数齐备的函数零误报。"""
        fixture = ast.parse(
            "def _rsc_ok(goal, capability):\n"
            "    return run_hybrid_campaign(capability=capability, g=goal)\n")
        unbound = assert_no_unbound_names(fixture, "_rsc_ok",
                                          {"run_hybrid_campaign"})
        self.assertEqual(unbound, [], "参数齐备函数不得误报")

    def test_all_rsc_functions_fully_bound(self):
        """真实现状：orchestrate 全部 _rsc_* 提取函数 + 两个主驱动零未绑定名。"""
        targets = [n.name for n in self.tree.body
                   if isinstance(n, ast.FunctionDef)
                   and (n.name.startswith("_rsc_")
                        or n.name in ("run_static_campaign", "run_static_playbook",
                                      "run_hybrid_campaign"))]
        self.assertGreaterEqual(len(targets), 8, "提取函数集合缩水（应 ≥8）")
        leaked = {}
        for name in targets:
            unbound = assert_no_unbound_names(self.tree, name, self.module_bindings)
            if unbound:
                leaked[name] = unbound
        self.assertEqual(leaked, {},
                         f"提取遗漏（capability 型旧错复现）: {leaked}")


if __name__ == "__main__":
    unittest.main()
