"""tests/test_arch_docs.py — generate_arch_docs 治理契约单测（ARCH-SSOT-001 · P2）。

规格出处：docs/architecture/chapters/08_acceptance_ci.md §8.3（arch-docs-consistency
job 载体）；INDEX.md 单一编辑点纪律（生成物禁手改 + 版本三处一致）。
覆盖：INDEX 版本行缺失 fail-closed、dist 手改探测（--check exit 1）、
重组装幂等（连写两次一致）、--sync-version 显式同步 AGENTS 版本行。
运行：.venvs/pyrit/Scripts/python -m unittest discover -s tests -v（QA-B-02 stdlib unittest）
"""

import pathlib
import shutil
import sys
import tempfile
import unittest
_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from unittest import mock

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import generate_arch_docs as gen  # noqa: E402

CHAPTER_SLUGS = [
    "charter", "positioning", "adr", "execution", "runtime", "evidence",
    "alignment", "naming", "acceptance", "roadmap", "risk", "governance",
    "audit",
]

INDEX_TEXT = "> plan: v7.0 | 2026-12-19 | 测试 INDEX（仅版本行参与本组用例）\n"

AGENTS_TMPL = "> version: 0.1.0 | 2026-12-19 | plan: %s\n\n# 测试 AGENTS\n"


def chapter_text(num):
    fm = (
        "---\n"
        'section: "%d"\n'
        "status: 已实施\n"
        "source: 定稿方案v6.8\n"
        "supplement: 无\n"
        "supplement_status: 无\n"
        "---\n\n"
    ) % num
    body = "## %d. 章标题\n\n### %d.1 子节\n\n正文段落。\n" % (num, num)
    return fm + body


class GenFixture:
    """临时仓库：13 个假章文件（00–12）+ INDEX + AGENTS。"""

    def __init__(self, agents_ver="v7.0"):
        self.root = pathlib.Path(tempfile.mkdtemp(prefix="archdocs_test_"))
        self.arch = self.root / "docs" / "architecture"
        ch = self.arch / "chapters"
        ch.mkdir(parents=True)
        for i, slug in enumerate(CHAPTER_SLUGS):
            (ch / ("%02d_%s.md" % (i, slug))).write_text(
                chapter_text(i), encoding="utf-8")
        (self.arch / "INDEX.md").write_text(INDEX_TEXT, encoding="utf-8")
        (self.arch / "dist").mkdir()
        self.agents_path = self.root / "AGENTS.md"
        self.agents_path.write_text(AGENTS_TMPL % agents_ver, encoding="utf-8")

    def dist_path(self):
        return self.arch / "dist" / "merged_full.md"

    def cleanup(self):
        shutil.rmtree(self.root, ignore_errors=True)


class TestGenerateArchDocs(unittest.TestCase):
    """monkeypatch gen 模块常量（REPO/CH_DIR/INDEX_PATH/DIST_PATH/AGENTS_PATH）后调函数。"""

    def setUp(self):
        self.fx = GenFixture()
        self.addCleanup(self.fx.cleanup)
        fx = self.fx
        for mod, attr, val in (
            (gen, "REPO", str(fx.root)),
            (gen, "ARCH", str(fx.arch)),
            (gen, "CH_DIR", str(fx.arch / "chapters")),
            (gen, "DIST_PATH", str(fx.dist_path())),
            (gen, "INDEX_PATH", str(fx.arch / "INDEX.md")),
            (gen, "AGENTS_PATH", str(fx.agents_path)),
        ):
            p = mock.patch.object(mod, attr, val)
            p.start()
            self.addCleanup(p.stop)

    def test_index_version_line_missing_fails(self):
        # INDEX 缺「plan: vX.Y | 日期」版本行 → fail-closed（SystemExit 1）
        (self.fx.arch / "INDEX.md").write_text("# 无版本行\n", encoding="utf-8")
        with self.assertRaises(SystemExit) as cm:
            gen.cmd_write()
        self.assertEqual(1, cm.exception.code)

    def test_dist_handedit_detected_by_check(self):
        self.assertEqual(0, gen.cmd_write())
        dist = self.fx.dist_path()
        dist.write_text(dist.read_text(encoding="utf-8") + "手改行\n",
                        encoding="utf-8")
        self.assertEqual(1, gen.cmd_check())

    def test_assemble_idempotent(self):
        # 连写两次 dist 内容一致；--check 对未漂移基线返回 0
        self.assertEqual(0, gen.cmd_write())
        first = self.fx.dist_path().read_text(encoding="utf-8")
        self.assertEqual(0, gen.cmd_write())
        second = self.fx.dist_path().read_text(encoding="utf-8")
        self.assertEqual(first, second)
        self.assertEqual(0, gen.cmd_check())

    def test_sync_version_updates_agents(self):
        # 漂移态：AGENTS v6.8 vs INDEX v7.0 → --sync-version 显式同步
        self.fx.agents_path.write_text(AGENTS_TMPL % "v6.8", encoding="utf-8")
        self.assertEqual(0, gen.cmd_sync_version())
        text = self.fx.agents_path.read_text(encoding="utf-8")
        self.assertIn("plan: v7.0", text)
        self.assertNotIn("plan: v6.8", text)
        # 已同步态：幂等 no-op
        self.assertEqual(0, gen.cmd_sync_version())
        self.assertIn(
            "plan: v7.0", self.fx.agents_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
