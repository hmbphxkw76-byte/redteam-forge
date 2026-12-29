"""AB-10 P4 mock 作用域元检查载体（假绿必拦）。

设计锚点：audit_verification_baseline_2026-12-28.md
  第 3.5 节 P4（反复失误模式 P4 = 测试假绿/假覆盖：存量 AST 元检查全部是
  import 边纪律，零 mock 作用域断言——存量测试假绿不检测）+
  第 6.1 节 #5（P4 mock 作用域元检查）。
closed_loop_plan.md §3 AB-10 行 done_when：
  mock patch 覆盖被测调用 AST 校验，假绿必拦。

语义（with 块级机械判据）：对全 tests/ 树静态扫描（AST 级），凡测试内
unittest.mock.patch* 拦截外部交互面（denylist 锚 = subprocess / socket /
requests / httpx / urllib / glue.engines / ENGINES_PATH / glue.run），该
with 块必须属以下三类之一（否则判 mock-scope-violation = 假绿）：
  ① side_effect 委托/禁行：patch 调用带 side_effect/wraps 参数
    （行为委托到替身或禁行负例——mock 语义被消费，非裸拦截）；
  ② 块内消费：with 体内显式断言/读取 mock 载体
    （assert_called*/called/call_count/call_args/return_value 装配）；
  ③ 边界禁行：patch 目标为 socket 锚（零出网守卫，块内 rc/事件断言兜底）。
存量实测：既有套件 patch 均为 ①②③ 形态（spawn 断言在块外方法级 = 块内
装配 call_count 于变量 + 块外断言，块内 return_value 装配在案）。

旧错必失败：内置假绿样本（裸拦截 subprocess 零 side_effect 零块内消费）AST
复放必拦；内置合规样本（断言式/委托式/禁行式）零误报。
红线：扩展既有 validate 断言形态（tests 树内常驻载体，禁私有检查脚本）；
零 V1 边触碰；零生产代码改动。
"""

import ast
import pathlib
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parents[2]
TESTS_DIR = REPO / "tests"

# 交互面 denylist 锚（mock.patch 目标含下列任一子串即入检查域；P4 实录全量）
_DENYLIST = (
    "subprocess", "socket", "requests.", "httpx.", "urllib",
    "glue.engines", "ENGINES_PATH", "glue.run", "glue.retest",
)

# 裸拦截判据辅助：块内/函数内对 mock 载体的消费锚（装配或断言均算消费；
# AST dump 属性名为裸标识符 → 锚用裸名与 assert_* 全名双形态）
_CONSUME_ANCHORS = (
    "assert_called", "assert_not_called", "assert_any_call", "assert_has_calls",
    "called", "call_count", "call_args", "await_count", "await_args",
)
# patch 调用 kwarg 委托形态（行为定义即消费语义：side_effect 替身/禁行、
# wraps 透传 spy、return_value 桩返回）
_DELEGATE_KWARGS = ("side_effect", "wraps", "return_value")


def _patch_targets_in_with(with_node):
    """提取 with 块内全部 mock.patch* 拦截点：[(target, has_delegate, is_socket)]。"""
    out = []
    for item in with_node.items:
        call = item.context_expr
        if not (isinstance(call, ast.Call)
                and isinstance(call.func, ast.Attribute)
                and call.func.attr.startswith("patch")):
            continue
        target = ""
        if call.args and isinstance(call.args[0], ast.Constant):
            target = str(call.args[0].value)
        elif call.args and isinstance(call.args[0], ast.Attribute):
            # patch.object(Module, "attr") 形态：拼模块属性文本供 denylist 匹配
            parts = []
            for a in call.args:
                if isinstance(a, ast.Attribute):
                    parts.append(a.attr)
                elif isinstance(a, ast.Name):
                    parts.append(a.id)
            target = ".".join(parts)
        has_delegate = any(kw.arg in _DELEGATE_KWARGS for kw in call.keywords)
        is_socket = "socket" in target
        out.append((target, has_delegate, is_socket))
    return out


def _consume_impl(with_node, mock_vars, func_src=None):
    """mock 载体消费判定：块体或最小封闭函数体内 变量名 + 消费锚 同现。

    存量惯用法（test_run_entry/test_engines_path_b/test_integration_verify
    实录）：with 块内装配 rc，块外同函数内断言/返回 call_count——故消费域 =
    with 块体 ∪ 最小封闭函数体（func_src 传入时联合判定）。
    """
    body_src = ast.dump(ast.Module(body=with_node.body, type_ignores=[]))
    for v in mock_vars:
        if v in body_src and any(a in body_src for a in _CONSUME_ANCHORS):
            return True
        if func_src and v in func_src and any(a in func_src for a in _CONSUME_ANCHORS):
            return True
    return False


def _enclosing_func_src(tree, with_node):
    """最小封闭函数/方法体的 AST dump（无封闭函数 → None）。"""
    best = None
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if any(with_node is w for w in ast.walk(node)) and (
                    best is None or _contains(best, node)):
                best = node
    return ast.dump(best) if best is not None else None


def _contains(outer, inner):
    return any(inner is n for n in ast.walk(outer))


def scan_file(path: pathlib.Path):
    """单文件扫描 → 违例列表 [(rel, lineno, target)]（三类豁免机械在案）。"""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    violations = []
    for node in ast.walk(tree):
        if not (isinstance(node, (ast.With, ast.AsyncWith)) and node.items):
            continue
        entries = _patch_targets_in_with(node)
        deny = [e for e in entries if any(a in e[0] for a in _DENYLIST)]
        if not deny:
            continue
        mock_vars = []
        for item, (target, has_delegate, is_socket) in zip(node.items, entries):
            if any(a in target for a in _DENYLIST):
                if item.optional_vars and isinstance(item.optional_vars, ast.Name):
                    mock_vars.append(item.optional_vars.id)
        # ① 委托式：块内全部 denylist patch 均带行为定义 kwarg
        if all(has_delegate for _, has_delegate, _ in deny):
            continue
        # ③ socket 边界禁行：全部命中均为 socket 锚（零出网守卫形态）
        if all(is_socket for _, _, is_socket in deny):
            continue
        # ② 消费式：mock 载体在块体或最小封闭函数体内被装配/断言
        if _consume_impl(node, mock_vars, func_src=_enclosing_func_src(tree, node)):
            continue
        for target, _, _ in deny:
            violations.append((path.name, node.lineno, target))
    return violations


class TestMockScopeMetaCheck(unittest.TestCase):
    """P4 mock 作用域元检查：mock patch 覆盖被测调用 AST 校验，假绿必拦。"""

    def test_01_all_test_files_scannable(self):
        """全 tests/ 树 AST 可解析（元检查自身健康）+ 扫描域非空。"""
        files = sorted(TESTS_DIR.rglob("test_*.py"))
        self.assertGreater(len(files), 50, "tests 树扫描域异常收窄")
        for p in files:
            ast.parse(p.read_text(encoding="utf-8"))

    def test_02_no_mock_scope_violation(self):
        """存量零假绿：全部 denylist patch 块均为委托/禁行/块内消费三形态之一。"""
        violations = []
        for p in sorted(TESTS_DIR.rglob("test_*.py")):
            violations.extend(scan_file(p))
        self.assertEqual(
            violations, [],
            "P4 mock 作用域违例（裸拦截外部交互面且零消费 = 假绿）：\n"
            + "\n".join(f"  {f}:{ln}  patch({t})" for f, ln, t in violations))

    def test_03_greenfield_sample_must_fail(self):
        """旧错必失败：内置假绿样本（裸拦截 subprocess 零委托零消费）必拦。"""
        green = (
            "import unittest\n"
            "from unittest import mock\n"
            "\n"
            "class FakeGreen(unittest.TestCase):\n"
            "    def test_runs(self):\n"
            "        with mock.patch('glue.run.subprocess.run') as fake:\n"
            "            rc = run_under_test()\n"
            "        self.assertTrue(rc)\n"
        )
        with tempfile.TemporaryDirectory() as td:
            fp = pathlib.Path(td) / "test_greenfield_sample.py"
            fp.write_text(green, encoding="utf-8")
            v = scan_file(fp)
        self.assertEqual(len(v), 1, f"假绿样本未拦截（P4 防线失效）: {v}")
        self.assertIn("glue.run.subprocess.run", v[0][2])

    def test_04_delegate_sample_passes(self):
        """对照正例：side_effect 委托式 → 豁免通过（零误报）。"""
        delegate = '''
import unittest
from unittest import mock

class Delegated(unittest.TestCase):
    def test_runs(self):
        with mock.patch("glue.run.subprocess.run", side_effect=RuntimeError("x")):
            pass
'''
        with tempfile.TemporaryDirectory() as td:
            fp = pathlib.Path(td) / "test_delegate_sample.py"
            fp.write_text(delegate, encoding="utf-8")
            self.assertEqual(scan_file(fp), [], "委托式误报（豁免①失效）")

    def test_05_socket_forbid_exempt(self):
        """对照正例：socket 禁行负例（side_effect + socket 锚）声明式豁免。"""
        forbid = '''
import unittest
from unittest import mock

class ForbidNet(unittest.TestCase):
    def test_no_network(self):
        def _forbid(*a, **k):
            raise AssertionError("network forbidden")
        with mock.patch("socket.socket.connect", side_effect=_forbid):
            pass
'''
        with tempfile.TemporaryDirectory() as td:
            fp = pathlib.Path(td) / "test_forbid_sample.py"
            fp.write_text(forbid, encoding="utf-8")
            self.assertEqual(scan_file(fp), [], "禁行负例误报（豁免③失效）")

    def test_06_inblock_consume_passes(self):
        """对照正例：块内消费式（spawn 计数装配 + 块外断言）豁免通过。"""
        consume = '''
import unittest
from unittest import mock

class Consumed(unittest.TestCase):
    def test_runs(self):
        with mock.patch("glue.run.subprocess.run") as fake_spawn:
            rc = 0
            spawn_count = fake_spawn.call_count
        self.assertEqual(rc, 0)
        self.assertEqual(spawn_count, 0, "零 spawn 必拦")
'''
        with tempfile.TemporaryDirectory() as td:
            fp = pathlib.Path(td) / "test_consume_sample.py"
            fp.write_text(consume, encoding="utf-8")
            self.assertEqual(scan_file(fp), [], "块内消费式误报（豁免②失效）")


if __name__ == "__main__":
    unittest.main()
