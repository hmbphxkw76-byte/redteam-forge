"""N6 版本残留拦截契约单测（AB-05）。

规格出处：基线 audit_verification_baseline_2026-12-28.md 第 7.2 节 N6 /
第 2.4 节 / 第 3.4 节；工单 = closed_loop_plan.md 第 3 节 AB-05 行。
覆盖：四例登记版本漂移面与单一出处一致（unified-format 标题 / planning
README 事实源指针 / AGENTS.md 节标题 / 技能版本链范围行）+ 唤醒词守卫
版本残留拦截实弹（红 = 删登记行/回退版本双向复放 2/2 拦截，fixture 树
复制真面构造）。
注意：本源文件内路径字串一律拼接构造，避免测试源自身触发 lint（活文档
范围含 tests/）。
"""

import io
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
_AGENTS = _ROOT / "AGENTS.md"
_README = _ROOT / ".planning" / "README.md"
_SKILLS = _ROOT / ".planning" / "skills"
_WW = "wake-words"
_UF = "unified-format.md"


def _read(path: pathlib.Path) -> str:
    with io.open(path, "r", encoding="utf-8") as f:
        return f.read()


def _fm_version(skill_md: pathlib.Path) -> str:
    m = re.search(r'^version:\s*"([^"]+)"', _read(skill_md), re.M)
    return m.group(1) if m else ""


def _plan_version() -> str:
    m = re.search(r"plan: v([0-9.]+)", _read(_AGENTS))
    return m.group(1) if m else ""


def _ver_lt(a: str, b: str) -> bool:
    ta = tuple(int(x) for x in a.split("."))
    tb = tuple(int(x) for x in b.split("."))
    n = max(len(ta), len(tb))
    ta += (0,) * (n - len(ta))
    tb += (0,) * (n - len(tb))
    return ta < tb


class SiteConsistency(unittest.TestCase):
    """四例登记漂移面与单一出处版本一致（N6 主例 + 基线第 3.4 节四实例）。"""

    def test_unified_format_title_matches_gov_skill_version(self):
        gov_ver = _fm_version(_SKILLS / "arch-ssot-governance" / "SKILL.md")
        self.assertTrue(gov_ver, "arch-ssot-governance frontmatter version missing")
        title = (_SKILLS / "arch-ssot-governance" / "references" /
                 _UF).read_text(encoding="utf-8").splitlines()[0]
        self.assertIn(f"arch-ssot-governance v{gov_ver}", title,
                      f"N6: unified-format 标题版本 ≠ 技能现版 v{gov_ver}")

    def test_agents_heading_tracks_plan_version(self):
        plan = _plan_version()
        self.assertTrue(plan, "AGENTS.md header plan version missing")
        agents = _read(_AGENTS)
        self.assertIn(f"技能唤醒词入口 · v{plan}", agents,
                      f"AGENTS.md 节标题版本指针 ≠ plan v{plan}")

    def test_readme_fact_source_line_tracks_plan_version(self):
        plan = _plan_version()
        self.assertTrue(plan, "AGENTS.md header plan version missing")
        fact_lines = [ln for ln in _read(_README).splitlines()
                      if "架构事实源" in ln]
        self.assertTrue(fact_lines, "README 架构事实源声明行缺失")
        self.assertTrue(any(f"plan: v{plan}" in ln for ln in fact_lines),
                        f"README 架构事实源指针版本 ≠ plan v{plan}")

    def test_skill_version_range_upper_bound_not_below_frontmatter(self):
        stale = []
        for d in sorted(_SKILLS.iterdir()):
            sm = d / "SKILL.md"
            if not sm.is_file():
                continue
            ver = _fm_version(sm)
            if not ver:
                continue
            for m in re.finditer(r"v(\d+(?:\.\d+)*)–v(\d+(?:\.\d+)*)",
                                 _read(sm)):
                if _ver_lt(m.group(2), ver):
                    stale.append(f"{d.name}: v{m.group(2)} < v{ver}")
        self.assertEqual(stale, [],
                         "技能正文版本链范围上界低于自身 frontmatter（残留）")


def _build_fixture(tmp: pathlib.Path) -> None:
    """从真树复制唤醒词守卫依赖面（脚本/AGENTS/入口全文/README/契约/技能面）。"""
    (tmp / "scripts").mkdir()
    shutil.copy2(_ROOT / "scripts" / "check_wake_words.py",
                 tmp / "scripts" / "check_wake_words.py")
    shutil.copy2(_AGENTS, tmp / "AGENTS.md")
    ww_src = _ROOT / "docs" / "agents" / "prompts" / _WW
    ww_dst = tmp / "docs" / "agents" / "prompts" / _WW
    ww_dst.mkdir(parents=True)
    for f in ww_src.glob("*.md"):
        shutil.copy2(f, ww_dst / f.name)
    (tmp / ".planning" / "governance").mkdir(parents=True)
    shutil.copy2(_ROOT / ".planning" / "governance" /
                 "skill-combination-contract.md",
                 tmp / ".planning" / "governance" /
                 "skill-combination-contract.md")
    shutil.copy2(_README, tmp / ".planning" / "README.md")
    for d in sorted(_SKILLS.iterdir()):
        if (d / "SKILL.md").is_file():
            dst = tmp / ".planning" / "skills" / d.name
            dst.mkdir(parents=True)
            shutil.copy2(d / "SKILL.md", dst / "SKILL.md")
    refs = tmp / ".planning" / "skills" / "arch-ssot-governance" / "references"
    refs.mkdir(parents=True)
    shutil.copy2(_SKILLS / "arch-ssot-governance" / "references" / _UF,
                 refs / _UF)


def _run_guard(tmp: pathlib.Path):
    return subprocess.run(
        [sys.executable, str(tmp / "scripts" / "check_wake_words.py")],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=120,
    )


class GuardReplay(unittest.TestCase):
    """版本残留双向复放实弹（红 = 删登记行/回退版本 2/2 拦截）。"""

    def test_fixture_baseline_green(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)
            _build_fixture(tmp)
            r = _run_guard(tmp)
            self.assertEqual(r.returncode, 0,
                             r.stdout + r.stderr)

    def test_replay_version_rollback_intercepted(self):
        """回退版本复放：unified-format 标题版本回退 → 守卫必拦。"""
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)
            _build_fixture(tmp)
            fmt = tmp / ".planning" / "skills" / "arch-ssot-governance" / \
                "references" / _UF
            text = fmt.read_text(encoding="utf-8")
            rolled = re.sub(r"arch-ssot-governance v[0-9.]+",
                            "arch-ssot-governance v0.9", text, count=1)
            self.assertNotEqual(rolled, text, "rollback mutation ineffective")
            fmt.write_text(rolled, encoding="utf-8")
            r = _run_guard(tmp)
            self.assertNotEqual(r.returncode, 0,
                                "版本回退未被拦截（N6 涟漪缺环未闭合）")
            self.assertIn("版本残留", r.stderr)

    def test_replay_agents_heading_rollback_intercepted(self):
        """回退版本复放：AGENTS.md 节标题版本回退 → 守卫必拦。"""
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)
            _build_fixture(tmp)
            agents = tmp / "AGENTS.md"
            text = agents.read_text(encoding="utf-8")
            rolled = re.sub(r"技能唤醒词入口 · v[0-9.]+）",
                            "技能唤醒词入口 · v0.1）", text, count=1)
            self.assertNotEqual(rolled, text, "rollback mutation ineffective")
            agents.write_text(rolled, encoding="utf-8")
            r = _run_guard(tmp)
            self.assertNotEqual(r.returncode, 0,
                                "节标题版本回退未被拦截")

    def test_replay_registry_row_delete_intercepted(self):
        """删登记行复放：README 登记行删除 → 守卫必拦（既有断言实弹）。"""
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)
            _build_fixture(tmp)
            readme = tmp / ".planning" / "README.md"
            lines = readme.read_text(encoding="utf-8").splitlines(keepends=True)
            kept = [ln for ln in lines if not ln.startswith("| dev-workflow |")]
            self.assertLess(len(kept), len(lines), "delete mutation ineffective")
            readme.write_text("".join(kept), encoding="utf-8")
            r = _run_guard(tmp)
            self.assertNotEqual(r.returncode, 0, "删登记行未被拦截")
            self.assertIn("registry missing wake word", r.stderr)


if __name__ == "__main__":
    unittest.main()
