"""tests/governance/test_ci_efficiency.py — CI 效率优化载体契约（P3 TDD 红稿）。

覆盖范围：
- `scripts/ci_test_selector.py`：影响面选测 Tier（fail-closed 全量兜底）、常驻快速集
  精确覆盖步骤名所示 QA-B-03 / V14 / R5·R9 / V11·V7·V9 / V1 单测级。
- `scripts/verify_install_closure.py`：`constraints.txt` 唯一基线 → `pyrit.lock` 完整闭包
  → wheelhouse 逐包覆盖机械校验（QA-B-05 / ADR-004 / 决策 165 离线精确安装）。

数据完整性优先口径：未知路径 / 空 diff / git 失败 / 检查点异常一律回退全量或拒绝放行；
载体自身 stdlib only、零网络面、零第三方依赖（CI 静态 job 仅装 PyYAML）。
"""

import contextlib
import importlib.util
import io
import pathlib
import tempfile
import unittest
from unittest import mock

REPO = pathlib.Path(__file__).resolve().parents[2]
SCRIPTS = REPO / "scripts"


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _imports(path):
    import ast
    tree = ast.parse(path.read_text(encoding="utf-8"))
    out = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            out.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            out.add(node.module.split(".")[0])
    return out


class TestCiTestSelector(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = SCRIPTS / "ci_test_selector.py"
        cls.assertTrue(cls.path.is_file(), "红：scripts/ci_test_selector.py 缺失")
        cls.mod = _load("ci_test_selector", cls.path)

    def test_fast_set_files_all_exist(self):
        """常驻快速集不得含臆造路径（防静默漏测）。"""
        files = self.mod.FAST_TEST_FILES
        self.assertTrue(files, "快速集不得为空")
        for rel in files:
            with self.subTest(rel=rel):
                self.assertTrue((REPO / "tests" / rel).is_file(),
                                f"快速集文件不存在：{rel}")
                self.assertNotIn("..", pathlib.PurePosixPath(rel).parts)

    def test_fast_set_covers_named_anchors(self):
        """步骤名所列验收项逐字落载体：QA-B-03 / V14 / R5·R9 / V11·V7·V9 / V1。"""
        have = set(self.mod.FAST_TEST_FILES)
        anchors = {
            "engines/test_engines_schema.py": "QA-B-03 + V14 前置 + R5/R9 枚举 snake_case",
            "orchestration/test_contract_schemas.py": "V11/V7/V9 契约 schema",
            "entry/test_scope.py": "V11 scope fail-closed",
            "evidence/test_integration_verify.py": "V1 边集",
            "entry/test_mcp_target_schema.py": "target_schema 单点",
        }
        for rel, why in anchors.items():
            with self.subTest(anchor=why):
                self.assertIn(rel, have, f"步骤名验收项无常驻载体：{why}")

    def test_doc_only_paths_select_fast(self):
        for paths in (
            [".planning/execution_status.md"],
            ["docs/architecture/INDEX.md", "README.md"],
            [".planning/spike/note.md", "AGENTS.md"],
        ):
            with self.subTest(paths=paths):
                self.assertEqual(self.mod.select_tier(paths), "fast")

    def test_planning_non_md_is_code_not_doc(self):
        """P4 缺口收紧：.planning/** 下仅 .md 属文档面；治理脚本等非 .md 是可执行代码，
        必须回退全量（否则只改 preflight_check.py 的 PR 会静默跳过治理回归）。"""
        for paths in (
            [".planning/skills/night-relay-ops/scripts/preflight_check.py"],
            [".planning/skills/day-shift-ops/scripts/handoff_gate.py"],
            [".planning/notes/data.json"],
            [".planning/execution_status.md", ".planning/execution_log.jsonl"],
        ):
            with self.subTest(paths=paths):
                self.assertEqual(self.mod.select_tier(paths), "full",
                                 ".planning 非 .md 变更不得走快速层")

    def test_code_paths_select_full(self):
        prefixes = ("glue/run.py", "config/constraints.txt", "tests/governance/x.py",
                    "scripts/run_full_suite.py", ".github/workflows/ci.yml",
                    ".agents/skills/prompt-injection/SKILL.md", "rules/framework-mapping.yaml")
        for p in prefixes:
            with self.subTest(path=p):
                self.assertEqual(self.mod.select_tier([p]), "full")

    def test_empty_unknown_and_mixed_fail_closed_to_full(self):
        cases = ([], None, ["unknown/new.bin"], ["README.md", "glue/run.py"],
                 ["../escape.py"], ["LICENSE"])
        for paths in cases:
            with self.subTest(paths=paths):
                self.assertEqual(self.mod.select_tier(paths), "full",
                                 "无法确定影响面必须回退全量（禁静默跳过回归）")

    def test_changed_files_git_failure_is_fail_closed(self):
        # 两次调用均须在失败注入下（决策 181 修正：原第二次调用在 mock 外跑真实
        # git diff——纯文档 PR 时返回 fast 层与断言矛盾，属环境依赖假绿）
        with mock.patch.object(self.mod.subprocess, "run", side_effect=OSError("git down")):
            self.assertIsNone(self.mod.changed_files("origin/main", "HEAD"))
            self.assertEqual(self.mod.select_tier(
                self.mod.changed_files("origin/main", "HEAD")), "full")

    def test_changed_files_parses_diff_lines(self):
        fake = mock.Mock(returncode=0, stdout="a.md\nsub/b.py\n", stderr="")
        with mock.patch.object(self.mod.subprocess, "run", return_value=fake):
            self.assertEqual(self.mod.changed_files("origin/main", "HEAD"),
                             ["a.md", "sub/b.py"])

    def test_selector_is_stdlib_only_and_no_network(self):
        imported = _imports(self.path)
        self.assertFalse(imported & {"socket", "urllib", "http", "yaml", "requests"},
                         "选测载体不得引入网络面或第三方依赖")
        self.assertTrue(imported <= {"__future__", "argparse", "io", "os", "pathlib",
                                     "re", "subprocess", "sys", "unittest",
                                     "contextlib", "json", "time", "typing"},
                        f"选测载体引入非白名单 import：{imported - {'__future__','argparse','io','os','pathlib','re','subprocess','sys','unittest','contextlib','json','time','typing'}}")

    def test_full_tier_keeps_original_discover_command(self):
        """Tier-2 必须逐字保留 `python -m unittest discover -s tests -v` 口径。"""
        cmd = self.mod.full_command(sys_executable="PY")
        self.assertEqual(cmd, ["PY", "-m", "unittest", "discover", "-s", "tests", "-v"])


class TestInstallClosure(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = SCRIPTS / "verify_install_closure.py"
        cls.assertTrue(cls.path.is_file(), "红：scripts/verify_install_closure.py 缺失")
        cls.mod = _load("verify_install_closure", cls.path)
        cls.constraints = cls.mod.parse_pins(REPO / "config" / "constraints.txt")
        cls.lock = cls.mod.parse_pins(REPO / "config" / "engines" / "pyrit.lock")

    def test_real_lock_is_exact_closure_of_constraints(self):
        """constraints.txt 唯一基线：其精确锁必须逐字出现在 pyrit.lock。"""
        self.assertEqual(len(self.constraints), 2)
        self.assertEqual(len(self.lock), 128, "QA-B-05 freeze 128 行基线")
        self.assertEqual(self.mod.verify_pins(self.constraints, self.lock), [])

    def test_lock_pins_have_no_markers_or_duplicates(self):
        names = [n for n, _ in self.lock]
        self.assertEqual(len(names), len(set(names)), "闭包内重复包")
        text = (REPO / "config" / "engines" / "pyrit.lock").read_text(encoding="utf-8")
        self.assertNotIn(";", "".join(l for l in text.splitlines() if "==" in l),
                         "pyrit.lock 出现环境 marker（零 marker 口径）")

    def test_verify_pins_rejects_drift_marker_and_missing(self):
        bad = [("pyrit", "1.2.2"), ("PyYAML", "6.0.5")]
        self.assertTrue(self.mod.verify_pins(self.constraints, bad),
                        "版本漂移必须拒绝")
        self.assertEqual(self.mod.verify_pins([("pyrit", "1.2.1")], self.lock), [],
                         "合法子集不得误报")
        drifted = self.mod.verify_pins([("pyrit", "1.2.1"), ("missing", "9.9")], self.lock)
        self.assertTrue(drifted, "缺失基线 pin 必须拒绝")

    def test_parse_pins_rejects_marker_and_floating(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "bad.lock"
            p.write_text("pyrit==1.2.1\nnumpy>=2.0\nfoo==1.0; python_version<'3.14'\n",
                         encoding="utf-8")
            with self.assertRaises(ValueError):
                self.mod.parse_pins(p)

    def test_wheel_index_covers_real_lock_and_detects_missing(self):
        with tempfile.TemporaryDirectory() as d:
            wh = pathlib.Path(d)
            for name, ver in self.lock[:3]:
                # PEP 427：distribution 中的 [-.] 转义为 '_'
                (wh / f"{name.replace('-', '_')}-{ver}-py3-none-any.whl").write_bytes(b"")
            idx = self.mod.wheel_index(wh)
            self.assertEqual(self.mod.verify_wheels(self.lock[:3], idx), [],
                             "wheel 文件名归一化（PEP 427）须覆盖真实 pin")
            self.assertEqual(len(self.mod.verify_wheels(self.lock, idx)), 125)

    def test_wheel_index_handles_escaped_hyphenated_distribution(self):
        with tempfile.TemporaryDirectory() as d:
            wh = pathlib.Path(d)
            (wh / "annotated_doc-0.0.7-py3-none-any.whl").write_bytes(b"")
            idx = self.mod.wheel_index(wh)
            self.assertEqual(self.mod.verify_wheels([("annotated-doc", "0.0.7")], idx), [],
                             "转义连字符发行名须还原归一化匹配")

    def test_windows_lock_snapshot_is_audit_only_not_linux_install_input(self):
        """P4 实测：lock 为 Windows 快照（pywin32），Linux 安装只认 constraints 基线。"""
        text = (REPO / "config" / "engines" / "pyrit.lock").read_text(encoding="utf-8")
        self.assertIn("Windows 布局", text)
        self.assertIn("pywin32==", text)
        with tempfile.TemporaryDirectory() as d:
            wh = pathlib.Path(d)
            for name, ver in self.constraints:
                (wh / f"{name}-{ver}-py3-none-any.whl").write_bytes(b"")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = self.mod.main(["--wheelhouse", str(wh)])
            self.assertEqual(rc, 0,
                             "仅基线 pin 的 wheel 即可 PASS —— lock 不作 Linux 完整闭包")
            self.assertIn("OK", buf.getvalue())

    def test_main_fails_closed_on_incomplete_wheelhouse(self):
        with tempfile.TemporaryDirectory() as d:
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = self.mod.main(["--wheelhouse", d])
            self.assertEqual(rc, 2, "闭包不完整必须拒绝放行（数据完整性优先）")
            self.assertIn("FAIL", buf.getvalue())

    def test_closure_script_is_stdlib_only_and_no_network(self):
        imported = _imports(self.path)
        self.assertFalse(imported & {"socket", "urllib", "http", "yaml", "requests"})


if __name__ == "__main__":
    unittest.main()
