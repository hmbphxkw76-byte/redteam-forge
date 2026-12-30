"""P0b 门禁修补三小件 + N4 契约单测（AB-13）。

规格出处：基线 audit_verification_baseline_2026-12-28.md 第 4.3 / 4.5 / 4.6-1 /
4.6-3 / 第 3.5 节 P1/P7 / 第 6.1 节 #8 / 第 7.2 节 N4 节；工单 =
closed_loop_plan.md 第 3 节 AB-13 行（Q6 预确认：扩展既有 static-checks，
必检 contexts 不变，禁私有检查脚本）。
覆盖四小件：
  1. cww（check_wake_words.py）入 CI static-checks 载体（含恰一次断言）；
  2. G8 豁免声明式 YAML 单源（config/orchestration/gate_exemptions.yaml）+
     CI 消费 + 内联 pathspec 回潮拦截 + 钉住集 + lint 检查 10 parity（含 fixture）；
  3. P7 branch-delete 前树等价核验命令登记载体（lint 检查 11 + 缺失复放 fixture）；
  4. N4 ci.yml 陈旧注释「required_linear_history 保持 false」清零。
红 = 各载体缺失 / 内联回潮 / 登记缺失样本必拦。
注意：本源文件内引用字符拼接构造，避免测试源自身触发 lint（活文档范围含
tests/）。
"""

import io
import pathlib
import re
import tempfile
import unittest
from unittest import mock

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
import sys

if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
if str(_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(_ROOT / "scripts"))

import lint_arch_refs as lint  # noqa: E402

import yaml  # noqa: E402

_CI_PATH = _ROOT / ".github" / "workflows" / "ci.yml"
_YAML_PATH = _ROOT / "config" / "orchestration" / "gate_exemptions.yaml"
_EXCLUDE_MARK = ":" + "(exclude)"  # 拼接构造防自触发（同 lint 源口径）

# G8 豁免钉住集 = 重构前 ci.yml 内联 pathspec 三条目（AB-13 逐字平移）；
# 削减任一条目 = 门禁弱化必拦（增项走变更控制同步本钉住集）。
_G8_PINNED = {
    ".planning/**",
    "docs/architecture/**",
    ".github/workflows/ci.yml",
}

_VALID_YAML = (
    "schema_version: 1\n"
    "g8:\n"
    "  excludes:\n"
    '    - ".planning/**"\n'
)


def _read(path: pathlib.Path) -> str:
    with io.open(path, "r", encoding="utf-8") as f:
        return f.read()


def _ci_text() -> str:
    return _read(_CI_PATH)


def _static_checks_section() -> str:
    """static-checks job 体 = 文件头至下一个顶层 job 定界前（行首两空格 job id）。"""
    return _ci_text().split("\n  arch-docs-consistency:")[0]


class CwwCiCarrier(unittest.TestCase):
    """小件 1：cww 入既有 static-checks 步骤（禁私有检查脚本 · Q6）。"""

    def test_static_checks_invokes_cww(self):
        self.assertRegex(
            _static_checks_section(),
            r"python scripts/check_wake_words\.py",
            "static-checks 必须实调 check_wake_words.py（基线 4.3：运行时有用、"
            "CI 无载体 = 双重地位缺口）")

    def test_cww_invoked_exactly_once_in_ci(self):
        n = len(re.findall(r"^\s*python scripts/check_wake_words\.py\s*$",
                           _ci_text(), re.M))
        self.assertEqual(
            1, n,
            "cww 在 ci.yml 内必须恰一次实跑调用（防私有重复检查面回潮）")


class G8DeclarativeExemptions(unittest.TestCase):
    """小件 2：G8 豁免声明式 YAML 单源 + CI 消费 + parity（基线 4.6-1）。"""

    def test_yaml_exists_with_pinned_set(self):
        self.assertTrue(_YAML_PATH.is_file(),
                        "gate_exemptions.yaml 缺失（声明式单源在位性）")
        data = yaml.safe_load(_read(_YAML_PATH))
        self.assertIn("schema_version", data)
        excludes = data["g8"]["excludes"]
        self.assertIsInstance(excludes, list)
        self.assertEqual(_G8_PINNED, set(excludes),
                         "G8 豁免集漂移（削减 = 门禁弱化必拦；增删走变更控制）")
        for entry in excludes:
            self.assertFalse(entry.startswith(_EXCLUDE_MARK),
                             "条目不得自带 pathspec 前缀（消费端拼装）")

    def test_ci_g8_step_consumes_yaml(self):
        self.assertIn("gate_exemptions.yaml", _static_checks_section(),
                      "ci.yml G8 步骤必须消费声明式 YAML（单源断裂 = 内联回潮）")

    def test_ci_has_no_inline_exclude_literals(self):
        # 与 lint 检查 10 同语义：注释行豁免（自描述合法）+ 拼装构造赋值行豁免；
        # 直用形态（pathspec 参数位出现 :(exclude) 字面量）必拦。
        offending = [
            ln for ln in _ci_text().splitlines()
            if not ln.lstrip().startswith("#")
            and _EXCLUDE_MARK in ln.replace("EXCL_MARK=':'\"(exclude)\"", "")
            .replace("' :(exclude)'", "")
        ]
        self.assertEqual(
            [], offending,
            "ci.yml 零内联 :(exclude) pathspec 直用字面量（豁免必须走 YAML 单源；"
            "消费端以字符串拼装构造 pathspec 前缀）")

    def test_lint_parity_green_on_live_repo(self):
        problems = []
        lint.check_gate_parity(problems)
        self.assertEqual([], problems)

    def test_lint_parity_green_on_valid_fixture(self):
        with tempfile.TemporaryDirectory() as td:
            yml = pathlib.Path(td) / "gate_exemptions.yaml"
            yml.write_text(_VALID_YAML, encoding="utf-8")
            ci = pathlib.Path(td) / "ci.yml"
            ci.write_text("  run: |\n    python scripts/x.py  # gate_exemptions.yaml\n",
                          encoding="utf-8")
            problems = []
            with mock.patch.object(lint, "GATE_EXEMPTIONS_YAML", str(yml)), \
                 mock.patch.object(lint, "CI_YML", str(ci)):
                lint.check_gate_parity(problems)
            self.assertEqual([], problems)

    def test_lint_parity_flags_missing_yaml(self):
        problems = []
        with mock.patch.object(lint, "GATE_EXEMPTIONS_YAML",
                               str(pathlib.Path(tempfile.gettempdir()) /
                                   "p0b_no_such_gate_exemptions.yaml")):
            lint.check_gate_parity(problems)
        self.assertEqual(1, len(problems))
        self.assertIn("gate_exemptions.yaml", problems[0])

    def test_lint_parity_flags_shape_drift(self):
        with tempfile.TemporaryDirectory() as td:
            yml = pathlib.Path(td) / "gate_exemptions.yaml"
            yml.write_text("schema_version: 1\ng8:\n  excludes: []\n",
                           encoding="utf-8")
            problems = []
            with mock.patch.object(lint, "GATE_EXEMPTIONS_YAML", str(yml)), \
                 mock.patch.object(lint, "CI_YML",
                                   str(_ROOT / ".github" / "workflows" / "ci.yml")):
                lint.check_gate_parity(problems)
            self.assertEqual(1, len(problems),
                             "excludes 空形态 = fail-closed 必拦")

    def test_lint_parity_flags_inline_regression(self):
        with tempfile.TemporaryDirectory() as td:
            ci = pathlib.Path(td) / "ci.yml"
            ci.write_text("  run: |\n"
                          "    # gate_exemptions.yaml\n"
                          "    if git grep -E 'X' -- . ':" + "(exclude).planning/**';"
                          " then :; fi\n",
                          encoding="utf-8")
            problems = []
            with mock.patch.object(lint, "CI_YML", str(ci)), \
                 mock.patch.object(lint, "GATE_EXEMPTIONS_YAML",
                                   str(pathlib.Path(td) / "gate_exemptions.yaml")):
                (pathlib.Path(td) / "gate_exemptions.yaml").write_text(
                    _VALID_YAML, encoding="utf-8")
                lint.check_gate_parity(problems)
            self.assertTrue(
                any(_EXCLUDE_MARK in p for p in problems),
                "内联 :(exclude) pathspec 回潮必拦")


class TreeEquivCarriers(unittest.TestCase):
    """小件 3：P7 branch-delete 前树等价核验命令登记载体（基线 4.6-3）。"""

    def test_lint_tree_equiv_green_on_live_repo(self):
        problems = []
        lint.check_tree_equiv_carriers(problems)
        self.assertEqual([], problems)

    def test_lint_tree_equiv_flags_missing_carrier(self):
        with tempfile.TemporaryDirectory() as td:
            gone = pathlib.Path(td) / "SKILL.md"  # 载体文件缺失
            stripped = pathlib.Path(td) / "stripped.md"
            stripped.write_text("收口路径：PR 合并后删分支。\n", encoding="utf-8")
            intact = pathlib.Path(td) / "intact.md"
            intact.write_text(
                "核验：git diff origin/main <branch> --stat 为空 = 树等价。\n",
                encoding="utf-8")
            problems = []
            with mock.patch.object(
                    lint, "TREE_EQUIV_CARRIERS", (str(gone), str(stripped),
                                                  str(intact))):
                lint.check_tree_equiv_carriers(problems)
            self.assertEqual(2, len(problems),
                             "载体缺失与命令未登记两条各拦一；在册载体不误报")
            self.assertTrue(all("树等价" in p for p in problems))


class N4StaleComment(unittest.TestCase):
    """小件 4：N4 ci.yml 陈旧注释清零（基线 7.2 N4 · live=true 侧成立）。"""

    def test_ci_no_stale_linear_history_comment(self):
        self.assertNotIn(
            "required_linear_history 保持 false", _ci_text(),
            "第三处分支保护矛盾源必须清零（live 实测 required_linear_history=true）")

    def test_ci_states_linear_history_true(self):
        self.assertIn("required_linear_history=true", _ci_text(),
                      "ci.yml 分支保护注释必须与 live 实测一致")


if __name__ == "__main__":
    unittest.main()
