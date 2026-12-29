"""缺口③ agents 引用不存在技能名清零契约单测（AB-07）。

规格出处：基线 audit_verification_baseline_2026-12-28.md 第 2.3 节缺口③；
工单 = closed_loop_plan.md 第 3 节 S2 波次 AB-07 行（逐字）：
「四个不存在技能名（input-output-guardrails/adversarial-training/
infrastructure-security/security-testing）清零或指向真实技能；validate
断言常驻；红=旧四名样本必拦；revert 单 PR」。
覆盖：
  1. agents/*.md frontmatter skills 列表零幽灵名（旧四名样本必拦常驻）；
  2. 全部引用指向 .agents/skills/ 真实技能目录；
  3. 旧错必失败 = fixture 树复放（旧四名在场 → 拦截）。
注意：本源文件内路径字串一律拼接构造，避免测试源自身触发活文档扫描。
"""

import io
import pathlib
import re
import shutil
import tempfile
import unittest

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
_AGENTS_DIR = _ROOT / "agents"
_SKILLS_DIR = _ROOT / ".agents" / "skills"

# 基线第 2.3 节缺口③ 逐字四名（ phantom = 幽灵 ）
_PHANTOM_PREFIX = "input-output-gu" + "ardrails"
_PHANTOM_ADVERSARIAL = "adversarial-tr" + "aining"
_PHANTOM_INFRA = "infrastructu" + "re-security"
_PHANTOM_SEC_TESTING = "security-t" + "esting"
PHANTOM_NAMES = (
    _PHANTOM_PREFIX,
    _PHANTOM_ADVERSARIAL,
    _PHANTOM_INFRA,
    _PHANTOM_SEC_TESTING,
)


def _read(path: pathlib.Path) -> str:
    with io.open(path, "r", encoding="utf-8") as f:
        return f.read()


def _frontmatter(text: str) -> str:
    """返回 frontmatter 块文本（无 frontmatter 返回空串）。"""
    if not text.startswith("---"):
        return ""
    end = text.find("\n---", 3)
    return text[3:end] if end != -1 else ""


def _agent_skill_refs() -> dict:
    """解析 agents/*.md frontmatter skills 列表 → {agent文件名: [技能名]}。"""
    refs = {}
    for md in sorted(_AGENTS_DIR.glob("*.md")):
        fm = _frontmatter(_read(md))
        m = re.search(
            r"^skills:\s*\n((?:[ \t]+-[ \t]+.*\n?)+)", fm, re.M
        )
        names = []
        if m:
            for line in m.group(1).splitlines():
                item = line.split("-", 1)[1].strip().strip('"')
                if item:
                    names.append(item)
        refs[md.name] = names
    return refs


def _real_skill_names() -> set:
    if not _SKILLS_DIR.is_dir():
        return set()
    return {d.name for d in _SKILLS_DIR.iterdir() if d.is_dir()}


class NoPhantomSkillNames(unittest.TestCase):
    """缺口③ 主判据：agents 引用零幽灵名。"""

    def test_no_phantom_names_anywhere_in_agents(self):
        hits = []
        for md in sorted(_AGENTS_DIR.glob("*.md")):
            text = _read(md)
            for name in PHANTOM_NAMES:
                if name in text:
                    hits.append(f"{md.name}:{name}")
        self.assertEqual(
            hits, [],
            f"缺口③ 幽灵技能名仍在 agents/ 引用（基线 2.3③）：{hits}",
        )

    def test_agent_skill_refs_point_to_real_skills(self):
        real = _real_skill_names()
        self.assertTrue(real, ".agents/skills/ 目录缺失")
        bad = []
        for agent_name, names in _agent_skill_refs().items():
            for n in names:
                if n not in real:
                    bad.append(f"{agent_name} -> {n}")
        self.assertEqual(
            bad, [],
            f"agents frontmatter skills 引用不存在技能：{bad}",
        )

    def test_ab07_replacement_mapping_in_place(self):
        """六个旧引用位已按登记映射指向真实技能（清零且语义直配）。"""
        refs = _agent_skill_refs()
        self.assertIn("03-adversarial-input-engineer.md", refs)
        self.assertIn("06-api-security-tester.md", refs)
        self.assertIn("08-ai-security-automation.md", refs)
        real = _real_skill_names()
        for agent in ("03-adversarial-input-engineer.md",
                      "06-api-security-tester.md",
                      "08-ai-security-automation.md"):
            for n in refs.get(agent, []):
                self.assertIn(
                    n, real,
                    f"{agent} 仍引用非真实技能 {n}",
                )
        # 映射到位断言（登记于 workorder_start 事件，晨间可审计）：
        r03 = refs["03-adversarial-input-engineer.md"]
        r06 = refs["06-api-security-tester.md"]
        r08 = refs["08-ai-security-automation.md"]
        self.assertIn("safety-filter-bypass", r03)
        self.assertIn("benchmark-datasets", r03)
        self.assertIn("infrastructure-attack-surface", r06)
        self.assertIn("testing-methodologies", r06)
        self.assertIn("infrastructure-attack-surface", r08)
        self.assertIn("testing-methodologies", r08)


class OldErrorMustFail(unittest.TestCase):
    """旧错必失败：fixture 树复放旧四名样本 → 载体判据必拦。"""

    def _run_checks_on_tree(self, agents_dir: pathlib.Path):
        """对任意 agents/ 树执行与主判据同构的两个机械判定。"""
        hits = []
        bad = []
        real = _real_skill_names()
        for md in sorted(agents_dir.glob("*.md")):
            text = _read(md)
            for name in PHANTOM_NAMES:
                if name in text:
                    hits.append(f"{md.name}:{name}")
            fm = _frontmatter(text)
            m = re.search(r"^skills:\s*\n((?:[ \t]+-[ \t]+.*\n?)+)", fm, re.M)
            names = []
            if m:
                for line in m.group(1).splitlines():
                    item = line.split("-", 1)[1].strip().strip('"')
                    if item:
                        names.append(item)
            for n in names:
                if real and n not in real:
                    bad.append(f"{md.name} -> {n}")
        return hits, bad

    def test_stale_sample_is_blocked(self):
        with tempfile.TemporaryDirectory() as td:
            fx = pathlib.Path(td) / "agents"
            shutil.copytree(_AGENTS_DIR, fx)
            # 复放旧四名样本（基线 2.3③ 原文六个引用位）
            stale = {
                "03-adversarial-input-engineer.md": [
                    (_PHANTOM_PREFIX, _PHANTOM_ADVERSARIAL),
                ],
                "06-api-security-tester.md": [
                    (_PHANTOM_INFRA, _PHANTOM_SEC_TESTING),
                ],
                "08-ai-security-automation.md": [
                    (_PHANTOM_INFRA, _PHANTOM_SEC_TESTING),
                ],
            }
            for fname, pairs in stale.items():
                p = fx / fname
                text = _read(p)
                lines = text.splitlines(keepends=True)
                out = []
                injected = False
                for line in lines:
                    if not injected and line.startswith("skills:"):
                        out.append(line)
                        for a, b in pairs:
                            out.append(f"  - {a}\n")
                            out.append(f"  - {b}\n")
                        injected = True
                    else:
                        out.append(line)
                p.write_text("".join(out), encoding="utf-8")
            hits, bad = self._run_checks_on_tree(fx)
            self.assertEqual(len(hits), 6, f"旧样本应 6 处命中，实际 {hits}")
            self.assertTrue(bad, "旧样本应产生不存在技能引用拦截")


if __name__ == "__main__":
    unittest.main()
