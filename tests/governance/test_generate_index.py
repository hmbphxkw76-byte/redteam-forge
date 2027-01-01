"""tests/governance/test_generate_index.py — generate_index 治理契约单测（决策 176 · README 防漂移）。

规格出处：AGENTS.md Asset Index 生成区（V2）+ README.md 人面资产计数一致性（决策 176）。
覆盖：README 资产计数与索引生成结果一致（skills/subagents/commands）、
计数漂移 fail-closed（exit 1）、README 缺失资产行 fail-closed、
--check 整合路径（AGENTS.md 块 OK 但 README 漂移仍 exit 1）。
运行：.venvs/pyrit/Scripts/python -m unittest discover -s tests -v（QA-B-02 stdlib unittest）
"""

from __future__ import annotations

import pathlib
import sys
import unittest

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import generate_index as gi  # noqa: E402


class TestReadmeDrift(unittest.TestCase):
    """readme_drift 纯函数：README 资产计数 vs 索引生成结果。"""

    def setUp(self):
        self.generated = gi.scan_assets()

    def test_current_readme_ok(self):
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        self.assertEqual(gi.readme_drift(readme, self.generated), [])

    def test_count_drift_fails(self):
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        drifted = readme.replace("(20 skills)", "(21 skills)")
        problems = gi.readme_drift(drifted, self.generated)
        self.assertTrue(any("skills" in p for p in problems))

    def test_missing_assets_line_fails(self):
        problems = gi.readme_drift("# readme without assets line\n", self.generated)
        self.assertEqual(len(problems), 3)  # skills + subagents + commands

    def test_subagent_count_drift_fails(self):
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        drifted = readme.replace("(7 subagents)", "(8 subagents)")
        problems = gi.readme_drift(drifted, self.generated)
        self.assertTrue(any("subagents" in p for p in problems))

    def test_command_name_drift_fails(self):
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        drifted = readme.replace("(attack / test / report)", "(attack / test)")
        problems = gi.readme_drift(drifted, self.generated)
        self.assertTrue(any("commands" in p for p in problems))


class TestCheckModeIntegration(unittest.TestCase):
    """--check 整合路径：AGENTS.md 块匹配但 README 漂移仍须 exit 1。"""

    def test_check_or_write_readme_drift_exit_1(self):
        readme_path = REPO_ROOT / "README.md"
        # 字节保真读写（newline=""）：README 索引态为 CRLF（attr -text），
        # 文本模式 universal-newlines 回写会在 Linux CI 上把 CRLF 抹成 LF，
        # 造成 P6 porcelain 净门假红（真实事故 2027-01-01 run 53086117497）。
        with open(readme_path, "r", encoding="utf-8", newline="") as fh:
            original = fh.read()
        drifted = original.replace("(20 skills)", "(99 skills)")
        try:
            with open(readme_path, "w", encoding="utf-8", newline="") as fh:
                fh.write(drifted)
            rc = gi.check_or_write("--check")
        finally:
            with open(readme_path, "w", encoding="utf-8", newline="") as fh:
                fh.write(original)
        self.assertEqual(rc, 1)


if __name__ == "__main__":
    unittest.main()
