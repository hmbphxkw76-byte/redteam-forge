"""tests/governance/test_venv_path_portability_guard.py — venv 解释器路径跨平台守卫。

规格出处（只引用不复述）：docs/migration_rebuild_runbook.md §四（venv 解释器
引用规范：一律多候选，与 glue/engines.py _venv_python 三候选同构，必要时
sys.executable 兜底）。

机械校验对象 = tests/ 全树 test_*.py 的【代码级】字符串字面量（AST 提取；
模块/类/函数 docstring 不计——docstring 内 Windows 路径属文档用法说明，非运行面）。
判据：模块代码级出现 "Scripts" 路径部件字面量（Windows venv 布局）时，同模块
必须存在 POSIX 布局伴生候选（"bin" 路径部件字面量）或 sys.executable 回退
（attribute executable 引用）——单候选 Windows 硬编码在 Kali bin/ 布局上解释器
缺失，必拦。

运行（解释器平台中立：仓内 venv bin/python 或 Scripts/python.exe 均可）::
    python -m unittest discover -s tests -p "test_venv_path_portability_guard.py" -v
"""

import ast
import pathlib
import unittest

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())

GUARD_SELF = "test_venv_path_portability_guard.py"


def _code_string_literals(tree: ast.AST) -> list[str]:
    """AST 提取代码级字符串常量（排除模块/类/函数 docstring 首 Expr）。"""
    docstring_ids = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef,
                             ast.FunctionDef, ast.AsyncFunctionDef)):
            body = getattr(node, "body", [])
            if (body and isinstance(body[0], ast.Expr)
                    and isinstance(body[0].value, ast.Constant)
                    and isinstance(body[0].value.value, str)):
                docstring_ids.add(id(body[0].value))
    return [n.value for n in ast.walk(tree)
            if isinstance(n, ast.Constant) and isinstance(n.value, str)
            and id(n) not in docstring_ids]


def _sys_executable_used(tree: ast.AST) -> bool:
    return any(isinstance(n, ast.Attribute) and n.attr == "executable"
               for n in ast.walk(tree))


def _violation_reason(source: str) -> str | None:
    """单模块违规判定：None = 合规；str = 违规原因（检测器单一判定点）。"""
    tree = ast.parse(source)
    literals = _code_string_literals(tree)
    if "Scripts" not in literals:
        return None
    if "bin" in literals or _sys_executable_used(tree):
        return None
    return ("code-level 'Scripts' literal without 'bin' candidate "
            "or sys.executable fallback")


class TestDetectorSelfProof(unittest.TestCase):
    """检测器自证：合成违规样本必检出 + 合成多候选样本必放行（守卫自身有效性）。"""

    def test_detector_flags_windows_only_module(self):
        violating = (
            "import pathlib\n"
            "PY = pathlib.Path('.venvs') / 'x' / 'Scripts' / 'python.exe'\n"
        )
        self.assertIsNotNone(_violation_reason(violating))

    def test_detector_accepts_bin_candidate_module(self):
        ok = (
            "import pathlib, sys\n"
            "PY = pathlib.Path('.venvs') / 'x' / 'Scripts' / 'python.exe'\n"
            "if not PY.is_file():\n"
            "    PY = pathlib.Path('.venvs') / 'x' / 'bin' / 'python'\n"
        )
        self.assertIsNone(_violation_reason(ok))

    def test_detector_accepts_sys_executable_fallback_module(self):
        ok = (
            "import pathlib, sys\n"
            "PY = pathlib.Path('.venvs') / 'x' / 'Scripts' / 'python.exe'\n"
            "if not PY.exists():\n"
            "    PY = pathlib.Path(sys.executable)\n"
        )
        self.assertIsNone(_violation_reason(ok))

    def test_docstring_only_scripts_not_flagged(self):
        ok = (
            "'运行：.venvs/pyrit/Scripts/python -m unittest discover'\n"
            "import pathlib\n"
            "PY = pathlib.Path(sys.executable)\n"  # noqa: 检测样本用
        )
        self.assertIsNone(_violation_reason(ok))


class TestTreeZeroViolations(unittest.TestCase):
    """真树扫描：tests/ 全树代码级单候选 Windows 硬编码 = 0。"""

    def test_zero_violations(self):
        violations = []
        for p in sorted((_ROOT / "tests").rglob("test_*.py")):
            if p.name == GUARD_SELF:
                continue
            reason = _violation_reason(p.read_text(encoding="utf-8"))
            if reason:
                violations.append(f"{p.relative_to(_ROOT).as_posix()}: {reason}")
        self.assertEqual(
            violations, [],
            "跨平台守卫违规清单（非空即 fail，修复口径见 "
            "docs/migration_rebuild_runbook.md §四）:\n" + "\n".join(violations))


if __name__ == "__main__":
    unittest.main()
