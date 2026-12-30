"""tests/test_arch_refs_lint.py — lint_arch_refs 治理契约单测（ARCH-SSOT-001 · P2）。

规格出处：docs/architecture/chapters/08_acceptance_ci.md §8.3（引用/版本/注册表/
归档纪律四类探测）；双源解析与活文档范围 = 架构文档重构执行提示词 v1.4。
覆盖：悬空引用报错、INDEX 注册表行与磁盘不一致报错、锚点重复报错、
归档缺指针头报错、活文档引用归档路径报错；附基线全绿用例（fixture 有效性）。
运行：.venvs/pyrit/Scripts/python -m unittest discover -s tests -v
注意：本源文件内的引用字符与归档路径一律以转义/拼接构造，避免测试源自身
触发 lint 检查（活文档范围含 tests/）。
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
import lint_arch_refs as lint  # noqa: E402

SEC = "\u00a7"  # 引用字符（§），转义构造防自触发
ARCHIVE_PATH_MARK = ".planning/" + "archive/"  # 归档路径标记，拼接构造防自触发

CHAPTER_SLUGS = [
    "charter", "positioning", "adr", "execution", "runtime", "evidence",
    "alignment", "naming", "acceptance", "roadmap", "risk", "governance",
    "audit",
]

SUP_CHAPTERS = (0, 5, 10)  # 带增补区定界符的假章（覆盖标记行/注册表分支）

AGENTS_TEXT = "> version: 0.1.0 | 2026-12-19 | plan: v7.0\n\n# 测试 AGENTS\n"

ARCHIVED_TEXT = (
    "> 已归档 · 权威去向 = docs/architecture/chapters/00_charter_change_control.md\n"
    "\n# 归档样例\n\n历史留档正文。\n"
)


def chapter_text(num):
    sup = num in SUP_CHAPTERS
    # v8.0 schema：frontmatter 仅 {section}（R-GOV-01/09）
    fm = '---\nsection: "%d"\n---\n\n' % num
    body = "## %d. 章标题\n\n### %d.1 子节\n\n正文段落。\n" % (num, num)
    if sup:
        # 装饰标题带锚点 N.1（与 §N.1 子节同值：装饰标题天然不参与锚点集——
        # HEAD_RE 匹配任意编号标题；冻结清单必须含 N.1 才能解析限定词引用）
        body += (
            "<!-- llm-opt-supplement:start | source: 测试源v0.1 -->\n\n"
            "### 【测试源 §%d.1】增补正文\n\n增补段落。\n\n"
            "<!-- llm-opt-supplement:end -->\n" % num
        )
    return fm + body


def index_text():
    rows = ["| 章号 | 文件路径 | 摘要 |", "|---|---|---|"]
    for n, slug in enumerate(CHAPTER_SLUGS):
        rows.append("| %s%d | chapters/%02d_%s.md | 摘要 %d |"
                    % (SEC, n, n, slug, n))
    return ("# 测试架构 SSOT INDEX\n\n"
            "> plan: v7.0 | 2026-12-19 | 测试 INDEX\n\n"
            "## 一、章节注册表\n\n" + "\n".join(rows) + "\n")


class LintFixture:
    """临时仓库：13 假章 + 假 INDEX（注册表 13 行）+ AGENTS + dist + 活文档/归档。"""

    def __init__(self):
        self.root = pathlib.Path(tempfile.mkdtemp(prefix="archlint_test_"))
        self.arch = self.root / "docs" / "architecture"
        ch = self.arch / "chapters"
        ch.mkdir(parents=True)
        for i, slug in enumerate(CHAPTER_SLUGS):
            (ch / ("%02d_%s.md" % (i, slug))).write_text(
                chapter_text(i), encoding="utf-8")
        self.index_path = self.arch / "INDEX.md"
        self.index_path.write_text(index_text(), encoding="utf-8")
        (self.root / "AGENTS.md").write_text(AGENTS_TEXT, encoding="utf-8")
        (self.arch / "dist").mkdir()
        self.planning = self.root / ".planning"
        self.planning.mkdir()
        self.live_doc = self.planning / "活文档样例.md"
        self.live_doc.write_text("# 活文档\n\n本文件不引用任何归档。\n",
                                 encoding="utf-8")
        self.archive_dir = self.planning / "archive"
        self.archive_dir.mkdir()
        (self.archive_dir / "归档样例.md").write_text(ARCHIVED_TEXT,
                                                     encoding="utf-8")

    def dist_path(self):
        return self.arch / "dist" / "merged_full.md"

    def cleanup(self):
        shutil.rmtree(self.root, ignore_errors=True)


class TestLintArchRefs(unittest.TestCase):
    """同步 patch gen 与 lint 两模块常量（lint import generate_arch_docs）。"""

    def setUp(self):
        self.fx = LintFixture()
        self.addCleanup(self.fx.cleanup)
        self._patch_all()
        # dist 经组装函数产出（gen 常量已指向临时仓库），保证基线 diff 为空
        gen.write_text(str(self.fx.dist_path()),
                       gen.assemble(*gen.index_version_line()))

    def _patch_all(self):
        fx = self.fx
        gen_vals = {
            "REPO": str(fx.root),
            "ARCH": str(fx.arch),
            "CH_DIR": str(fx.arch / "chapters"),
            "DIST_PATH": str(fx.dist_path()),
            "INDEX_PATH": str(fx.index_path),
            "AGENTS_PATH": str(fx.root / "AGENTS.md"),
        }
        lint_vals = dict(gen_vals)
        lint_vals.update({
            "PLANNING": str(fx.planning),
            "ARCHIVE_DIR": str(fx.archive_dir),
            "FREEZE": str(fx.planning / "arch_anchor_freeze.txt"),
            "SNAPSHOT68": str(fx.archive_dir / "最终定稿方案-唯一真实事实源.md"),
            "TASK_SPEC": str(fx.planning / "req" / "架构文档重构执行提示词.md"),
        })
        for mod, vals in ((gen, gen_vals), (lint, lint_vals)):
            for attr, val in vals.items():
                p = mock.patch.object(mod, attr, val)
                p.start()
                self.addCleanup(p.stop)

    def test_baseline_green(self):
        # fixture 有效性：五类检查全过，main 返回 0
        self.assertEqual(0, lint.main())

    def test_dangling_ref_reported(self):
        # 活文档引用不可解析编号（9.9 不在任何锚点集）→ 悬空引用报错
        self.fx.live_doc.write_text(
            "# 活文档\n\n见 %s9.9 的规格定义。\n" % SEC, encoding="utf-8")
        problems = []
        lint.check_refs(problems)
        self.assertTrue(any("悬空引用" in p and "9.9" in p for p in problems))
        self.assertEqual(1, lint.main())

    def test_registry_row_mismatch_reported(self):
        # 注册表第 3 行指向不存在文件 → 注册表与磁盘不一致报错
        text = self.fx.index_path.read_text(encoding="utf-8")
        bad = text.replace("chapters/03_execution.md", "chapters/03_missing.md")
        self.assertNotEqual(text, bad)
        self.fx.index_path.write_text(bad, encoding="utf-8")
        problems = []
        lint.check_registry(problems)
        self.assertTrue(any("指向不存在文件" in p for p in problems))
        self.assertEqual(1, lint.main())

    def test_duplicate_anchor_reported(self):
        # 05 章追加与 03 章重复的编号标题 → 锚点唯一性违反报错
        ch5 = self.fx.arch / "chapters" / "05_evidence.md"
        ch5.write_text(ch5.read_text(encoding="utf-8") + "### 3.1 重复锚点\n",
                       encoding="utf-8")
        problems = []
        lint.check_refs(problems)
        self.assertTrue(any("锚点唯一性违反" in p for p in problems))

    def test_archive_pointer_missing_reported(self):
        # 归档文件缺「已归档 · 权威去向」指针头 → 归档纪律报错
        (self.fx.archive_dir / "无指针头样例.md").write_text(
            "# 旧文档\n\n缺指针头正文。\n", encoding="utf-8")
        problems = []
        lint.check_archive(problems)
        self.assertTrue(any("缺指针头" in p for p in problems))
        self.assertEqual(1, lint.main())

    def test_live_doc_archive_ref_reported(self):
        # 目录级机制性提及（路径后无文件名，如冻结章/规则文本的「拷入」句式）→ 放行
        self.fx.live_doc.write_text(
            "# 活文档\n\n处置建议：拷入 %s，仅供追溯（非权威）。\n" % ARCHIVE_PATH_MARK,
            encoding="utf-8")
        problems = []
        lint.check_archive(problems)
        self.assertFalse(problems)
        # 引用具体归档文件为权威来源 → 归档纪律报错
        self.fx.live_doc.write_text(
            "# 活文档\n\n权威来源见 %s归档样例.md\n" % ARCHIVE_PATH_MARK,
            encoding="utf-8")
        problems = []
        lint.check_archive(problems)
        self.assertTrue(any("正文引用" in p for p in problems))
        self.assertEqual(1, lint.main())

    def test_archive_allow_by_basename_for_task_spec(self):
        # P1-1 解耦标志测试配套：任务规格文件经本地 rename 后（路径变、文件名不变）
        # 其归档历史引用仍按文件名放行——否则 rename 探针必假红。
        moved = self.fx.planning / "req_moved"
        moved.mkdir()
        (moved / "架构文档重构执行提示词.md").write_text(
            "# 任务规格\n\n权威来源见 " + ARCHIVE_PATH_MARK + "归档样例.md\n",
            encoding="utf-8")
        problems = []
        lint.check_archive(problems)
        self.assertFalse(problems)

    def test_engineering_face_transient_ref_reported(self):
        # P1-7 反耦合禁令：工程活文档引用 .planning 需求/阶段暂态件 slug 路径 → 报错
        # （测试源以拼接构造，防自触发）
        eng = self.fx.root / "docs" / "工程文档样例.md"
        eng.write_text(
            "# 工程文档\n\n规格见 " + self.fx.planning.as_posix()
            + "/requirements/" + "some-slug/plan.md\n", encoding="utf-8")
        problems = []
        lint.check_engineering_face(problems)
        self.assertTrue(any("P1-7" in p for p in problems))
        self.assertEqual(1, lint.main())

    def test_engineering_face_mechanism_mention_allowed(self):
        # 目录级机制性提及（.planning/stages/ 后无具体 slug）→ 放行（P1-7 slug 级正则）
        eng = self.fx.root / "docs" / "工程文档样例二.md"
        eng.write_text(
            "# 工程文档\n\n阶段产物落 " + self.fx.planning.as_posix()
            + "/stages/（目录级机制性提及）。\n", encoding="utf-8")
        problems = []
        lint.check_engineering_face(problems)
        self.assertFalse(problems)
        self.assertEqual(0, lint.main())

    def test_process_content_changelog_row_reported(self):
        # D-2 检查 7（v8.0）：docs/ 章文件出现版本台账行 → 报错
        ch = self.fx.arch / "chapters" / "11_governance.md"
        ch.write_text(
            '---\nsection: "11"\n---\n\n## 11. 治理\n\n| 版本 | 日期 | 变更 |\n'
            "| v5.0 | 2026-12-18 | 初版 |\n", encoding="utf-8")
        problems = []
        lint.check_process_content(problems)
        self.assertTrue(any("过程内容" in p and "v5.0" in p for p in problems))
        self.assertEqual(1, lint.main())

    def test_process_content_ledger_row_reported(self):
        # D-2 检查 7：评审/审计台账行（S-xx / A-x / Cx 形态）→ 报错
        ch = self.fx.arch / "chapters" / "12_audit.md"
        ch.write_text(
            '---\nsection: "12"\n---\n\n## 12. 审计\n\n| 建议ID | 定级 |\n'
            "| S-AR-1 | P0 |\n", encoding="utf-8")
        problems = []
        lint.check_process_content(problems)
        self.assertTrue(any("过程内容" in p and "S-AR-1" in p for p in problems))

    def test_process_content_migration_pointer_allowed(self):
        # D-2 检查 7：单行指针（载体迁移登记句式）放行，基线保持全绿
        ch = self.fx.arch / "chapters" / "11_governance.md"
        ch.write_text(
            '---\nsection: "11"\n---\n\n## 11.2 版本记录\n\n'
            "> " + "载体迁移登记（v8.0）" + "：逐版记录迁治理载体。\n",
            encoding="utf-8")
        problems = []
        lint.check_process_content(problems)
        self.assertFalse(problems)

    def test_frontmatter_extra_field_reported(self):
        # R-GOV-01/09（v8.0）：frontmatter 出现保留集外字段 → 报错
        ch = self.fx.arch / "chapters" / "03_execution.md"
        ch.write_text(
            '---\nsection: "3"\nstatus: 已实施\n---\n\n## 3. 章\n\n### 3.1 子节\n\n正文。\n',
            encoding="utf-8")
        problems = []
        lint.check_registry(problems)
        self.assertTrue(any("保留集外字段" in p for p in problems))
        self.assertEqual(1, lint.main())

    def test_freeze_resolves_plan_refs(self):
        # T2 单源化后（v7.6 转正登记，见冻结清单头注）：冻结清单 = 唯一补充锚点源。
        # 「优化方案 §x.y」与一般 § 引用经 scripts/arch_anchor_freeze.txt（裸数字逐行）
        # 解析；清单文件本身属活文档扫描面（fixture 中位于 .planning/），裸数字
        # 无 § 前缀 → 不得自引悬空。
        freeze = self.fx.planning / "arch_anchor_freeze.txt"
        freeze.write_text(
            "# generated header line（注释行忽略）\n5.2.6\n3.3\n", encoding="utf-8")
        self.fx.live_doc.write_text(
            "# 活文档\n\n见 【原优化方案 %s5.2.6】 与 %s3.3 的规格定义。\n" % (SEC, SEC),
            encoding="utf-8")
        problems = []
        lint.check_refs(problems)
        self.assertFalse(problems)
        self.assertEqual(0, lint.main())

    def test_single_source_ignores_plans_present(self):
        # 单源期望（T2 行为规格反转点）：原文在位但 lint 不再读原文——
        # 假 req 目录仍建、原文仍含锚点 9.9，但 9.9 不在冻结清单 →
        # 对 9.9 的引用判悬空（v6.8 ∪ 冻结清单锚点集均无）。
        req = self.fx.planning / "req"
        req.mkdir()
        (req / "最终LLM安全优化方案.md").write_text(
            "## 5\n\n### 5.2\n\n#### 9.9 冻结外锚点\n", encoding="utf-8")
        self.fx.live_doc.write_text(
            "# 活文档\n\n见 【原优化方案 %s9.9】 与 %s9.9 的规格定义。\n" % (SEC, SEC),
            encoding="utf-8")
        problems = []
        lint.check_refs(problems)
        # 两条 9.9 引用（首条显式限定词；次条 14 字符上下文窗回溯至首条
        # 的「原优化方案」字样）均按「优化方案」口径对冻结清单校验 →
        # 清单不含 9.9 → 判不可解析（v6.8 ∪ 冻结清单均无）。
        self.assertEqual(2, sum(1 for p in problems if "不可解析" in p and "9.9" in p))
        self.assertFalse(any("悬空引用" in p and "9.9" in p for p in problems))


class TestLintBudgetGate(TestLintArchRefs):
    """检查 8 预算门（B2 · v8.2 docs-slim W2）：数量闸与质量闸（检查 1–7）正交。

    旧错必失败（决策 177）：超限树必 FAIL（旧树 chapters 2350 行同型必拦）、
    合规树必 PASS。Tier-1 注入面口径：AGENTS.md 按手写面计数（剔除
    generated:start/end 机械生成资产索引块，2026-12-27 用户拍板——生成块随
    repo 资产数自动伸缩，非手写治理内容），INDEX.md 全文件计数。
    """

    def test_baseline_budget_green(self):
        # fixture 小树合规：检查 8 零报错，main 仍 0
        problems = []
        lint.check_budget(problems)
        self.assertFalse(problems)
        self.assertEqual(0, lint.main())

    def test_chapters_hard_cap_reported(self):
        # 旧错必失败：总量 > 硬上限 2200 → 阻断（旧树 2350 行同型必拦）
        ch = self.fx.arch / "chapters" / "09_roadmap.md"
        body = "\n".join("填充行 %d" % i for i in range(2198))
        ch.write_text('---\nsection: "9"\n---\n\n## 9. 章标题\n\n'
                      + body, encoding="utf-8")
        problems = []
        lint.check_budget(problems)
        self.assertTrue(any("硬上限" in p and "chapters" in p for p in problems))
        self.assertEqual(1, lint.main())

    def test_chapters_soft_cap_warn_only(self):
        # 软超限（介于软硬之间）→ 不产生 problem（exit 0，预警走 stderr）
        ch = self.fx.arch / "chapters" / "09_roadmap.md"
        ch.write_text('---\nsection: "9"\n---\n\n## 9. 章标题\n\n'
                      + "x\n" * 497, encoding="utf-8")
        with mock.patch.object(lint, "BUDGET_CH_TOTAL_SOFT", 100), \
                mock.patch.object(lint, "BUDGET_CH_TOTAL_HARD", 10000):
            problems = []
            lint.check_budget(problems)
            self.assertFalse(problems)
        # dist 重组装保证质量闸（检查 4）不干扰本用例的 warn-only 判定
        gen.write_text(str(self.fx.dist_path()),
                       gen.assemble(*gen.index_version_line()))
        self.assertEqual(0, lint.main())

    def test_ch05_single_chapter_cap_reported(self):
        # ch05 单章 > 481（W1 实际 438 × 1.10 校准）→ 阻断
        ch = self.fx.arch / "chapters" / "05_evidence.md"
        body = "\n".join("证据行 %d" % i for i in range(479))
        ch.write_text('---\nsection: "5"\n---\n\n## 5. 章标题\n\n'
                      + body, encoding="utf-8")
        problems = []
        lint.check_budget(problems)
        self.assertTrue(any("ch05" in p for p in problems))
        self.assertEqual(1, lint.main())

    def test_agents_handwritten_over_cap_reported(self):
        # AGENTS.md 手写面 131 行（含版本头行，无生成块）> 130 → 阻断
        agents = self.fx.root / "AGENTS.md"
        agents.write_text(
            "> version: 0.1.0 | 2026-12-19 | plan: v7.0\n"
            + "\n".join("手写行 %d" % i for i in range(130)),
            encoding="utf-8")
        problems = []
        lint.check_budget(problems)
        self.assertTrue(any("AGENTS.md" in p and "手写面" in p for p in problems))
        self.assertEqual(1, lint.main())

    def test_agents_generated_block_excluded(self):
        # AGENTS.md 手写面 130 行（含版本头行）+ 生成块 59 行 = 全文件 189
        # → 手写面口径 PASS（≤130）
        genmark = "<!-- " + "generated:" + "start -->"
        genmark_end = "<!-- " + "generated:" + "end -->"
        lines = ["> version: 0.1.0 | 2026-12-19 | plan: v7.0"]
        lines.extend("手写行 %d" % i for i in range(129))
        lines.append(genmark)
        lines.extend("生成资产行 %d" % i for i in range(59))
        lines.append(genmark_end)
        (self.fx.root / "AGENTS.md").write_text("\n".join(lines), encoding="utf-8")
        problems = []
        lint.check_budget(problems)
        self.assertFalse(any("AGENTS.md" in p for p in problems))

    def test_handwritten_lines_matches_physical_lines_caliber(self):
        # AB-04 · N1 门禁双口径修复（基线第 7.2 节 N1 / 第 4.6 节建议 5 / 第 3.1 节）：
        # _handwritten_lines 旧实现 split("\n") 枚举对尾换行文件多计 1 幻影行
        # （= 物理行 +1），与同文件 check_budget 钦定 len(splitlines()) 口径分裂
        # （旧错实证：「114→104」物理行叙事被门禁读作 105）。修复后三断言：
        # ① 尾换行文件：手写面 == 物理行口径（差值 0）；
        # ② 计数载体唯一性：模块源码计数逻辑禁 split("\n")（P5 计数单一 function）；
        # ③ 幻影行负样本：无尾换行文件计数不受影响（语义不变）。
        genmark = "<!-- " + "generated:" + "start -->"
        genmark_end = "<!-- " + "generated:" + "end -->"
        # 构造：版本头 1 行 + 手写 4 行 + 生成块 3 行，尾换行结尾（read_text 归一后）
        lines = ["> version: 0.1.0 | 2026-12-19 | plan: v7.0",
                 "手写行 1", "手写行 2", "手写行 3", "手写行 4",
                 genmark, "生成资产行", genmark_end]
        text = "\n".join(lines) + "\n"
        agents = self.fx.root / "AGENTS.md"
        agents.write_text(text, encoding="utf-8")
        physical_total = len(text.splitlines())
        # 手写面构造即知 = 5（1 版本头 + 4 手写行；生成块 3 行含标记全剔除），
        # 期望值取字面数（独立 oracle），不以平行实现推导防循环论证。
        self.assertEqual(8, physical_total)  # 尾换行：8 内容行（splitlines 不产幻影行）
        # ① 修复后口径 = 物理行口径（len(splitlines()) 语义）：手写面 5
        self.assertEqual(5, lint._handwritten_lines(str(agents)))
        # ①' 旧错必失败对照：split 枚举旧口径必为 6（+1 幻影行，幻影行在生成块
        # 外被计数）——修复后断言禁回退（旧树复放本用例必红）
        self.assertNotEqual(6, lint._handwritten_lines(str(agents)))
        # ② 计数单一 function：_handwritten_lines 源码禁 split("\n") 载体
        # （P5 建议原文 = splitlines 语义单点；模块其余 split("\n") 均为逐行
        # 解析非计数，不在本断言范围——仅钉计数函数自身源码段）
        src = pathlib.Path(lint.__file__).read_text(encoding="utf-8")
        fn_src = src.split("def _handwritten_lines", 1)[1].split("\ndef ", 1)[0]
        self.assertNotIn('split("\\n")', fn_src)
        self.assertIn("splitlines", fn_src)
        # ③ 无尾换行文件：计数语义不变（无幻影行差异面）
        agents.write_text("\n".join(lines), encoding="utf-8")
        self.assertEqual(5, lint._handwritten_lines(str(agents)))

    def test_index_over_cap_reported(self):
        # INDEX.md 61 行 > 60 → 阻断（保持版本行/13 行注册表防检查 2/3 干扰）
        rows = ["| %s%d | chapters/%02d_ch.md | 摘要 |" % (SEC, n, n)
                for n in range(13)]
        body = (["# 测试 INDEX", "> plan: v7.0 | 2026-12-19", "",
                 "## 一、章节注册表", "",
                 "| 章号 | 文件路径 | 摘要 |", "|---|---|---|"]
                + rows
                + ["", "## 二、尾节"]
                + ["多余行 %d" % i for i in range(39)])
        (self.fx.arch / "INDEX.md").write_text("\n".join(body), encoding="utf-8")
        problems = []
        lint.check_budget(problems)
        self.assertTrue(any("INDEX.md" in p for p in problems))
        self.assertEqual(1, lint.main())


class TestLintGlueModuleRegistration(TestLintArchRefs):
    """检查 9 glue 模块登记对账（v8.4 · 决策 196 SSOT 反向联动闭环）。

    双向核对 glue/*.py 文件集 ↔ ch03 §3.3 注册行集：未登记模块 / 登记了
    不存在的模块，任一方向漂移即 FAIL，报错指明登记出处（ch03 §3.3 表）。
    旧错必失败（决策 177）：roe-implementation 实施后 SSOT 零登记树
    （glue/roe.py 在、ch03 §3.3 无该行）必拦——v8.3 前真实历史先例。
    """

    # fixture 假仓 glue 目录无 .py 文件 → 基线双向空集一致
    def test_baseline_empty_glue_green(self):
        problems = []
        lint.check_glue_registration(problems)
        self.assertFalse(problems)
        self.assertEqual(0, lint.main())

    def test_unregistered_glue_module_fails(self):
        # 旧错必失败：glue/roe.py 落盘但 ch03 §3.3 无注册行（v8.3 前先例）
        (self.fx.root / "glue").mkdir()
        (self.fx.root / "glue" / "roe.py").write_text("# roe\n", encoding="utf-8")
        problems = []
        lint.check_glue_registration(problems)
        self.assertTrue(any("roe.py" in p and "3.3" in p for p in problems))
        self.assertEqual(1, lint.main())

    def test_registered_but_missing_module_fails(self):
        # 反向：ch03 登记了不存在的模块
        (self.fx.root / "glue").mkdir()
        (self.fx.root / "glue" / "scope.py").write_text("# scope\n", encoding="utf-8")
        ch03 = self.fx.arch / "chapters" / "03_execution.md"
        ch03.write_text('---\nsection: "3"\n---\n\n## 3. 章\n\n'
                        "| `glue/scope.py` | 签名 scope |\n"
                        "| `glue/ghost.py` | 幽灵模块 |\n", encoding="utf-8")
        problems = []
        lint.check_glue_registration(problems)
        self.assertTrue(any("ghost.py" in p for p in problems))
        self.assertEqual(1, lint.main())

    def test_registered_module_green(self):
        # 双向一致 → PASS
        (self.fx.root / "glue").mkdir()
        (self.fx.root / "glue" / "scope.py").write_text("# scope\n", encoding="utf-8")
        ch03 = self.fx.arch / "chapters" / "03_execution.md"
        ch03.write_text('---\nsection: "3"\n---\n\n## 3. 章\n\n'
                        "| `glue/scope.py` | 签名 scope |\n", encoding="utf-8")
        problems = []
        lint.check_glue_registration(problems)
        self.assertFalse(problems)


if __name__ == "__main__":
    unittest.main()
