"""tests/test_cleanup_planning_archive.py — T5 归档清理脚本治理契约单测。

规格出处：P1 文档 §五（5.1 三模式与七步顺序 / 5.2 TTL / 5.3 五道护栏 /
5.4 挂载点）——planning-decouple-lifecycle Phase2 T5（决策 150 · 工单 N4）。
覆盖：三模式骨架正例、假 slug 路径引用阻断（exit 1）、_archive_meta.json
非法（exit 2）、ttl_days < 14（exit 2 · S-06）、--force 无 reason（exit 2 ·
S-05）、--purge 无 --apply 仅打印不删、新需求目录无 meta 不触碰（R-2）、
--ack-history 软引用留痕、默认 dry-run、--archive 七步顺序与护栏行为。
运行：.venvs/pyrit/Scripts/python -m unittest discover -s tests -p \
"test_cleanup_planning_archive.py" -v
注意：本源文件内的 slug 路径引用一律以拼接构造，避免测试源自身触发
lint 工程面反耦合禁令（活文档范围含 tests/）。
"""

import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest
_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))


REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "scripts" / "cleanup_planning_archive.py"
# 解释器三候选 + sys.executable 兜底（与 glue/engines.py _venv_python 同构；
# Windows Scripts/ → POSIX bin/python → bin/python3 → 宿主解释器——跨平台守卫
# tests/governance/test_venv_path_portability_guard.py 的规范形态）。
_PY_CANDIDATES = (
    REPO_ROOT / ".venvs" / "pyrit" / "Scripts" / "python.exe",
    REPO_ROOT / ".venvs" / "pyrit" / "bin" / "python",
    REPO_ROOT / ".venvs" / "pyrit" / "bin" / "python3",
)
PY = next((c for c in _PY_CANDIDATES if c.exists()), pathlib.Path(sys.executable))


def slug_join(*parts):
    """拼接构造 slug 路径字面量，防测试源自身触发工程面反耦合禁令。"""
    return "/".join(parts)


class CleanupFixture:
    """临时仓库：.planning 骨架（requirements/stages/archive/topics + 账本）。

    脚本以副本方式落临时仓库 scripts/ 目录（保持其 REPO 自解析语义指向
    临时根，真实仓库零触碰——首次实跑污染教训的修复）。
    """

    def __init__(self, slug="demo-slug"):
        self.root = pathlib.Path(tempfile.mkdtemp(prefix="cleanup_test_"))
        self.planning = self.root / ".planning"
        self.planning.mkdir()
        self.slug = slug
        # 脚本副本（REPO 自解析 → 临时根）
        self.scripts = self.root / "scripts"
        self.scripts.mkdir()
        self.script_copy = self.scripts / "cleanup_planning_archive.py"
        shutil.copyfile(str(SCRIPT), str(self.script_copy))
        # requirements/<slug>/ 最小需求文档（含编号标题锚点 1.1/2.2）
        self.req_dir = self.planning / "requirements" / slug
        self.req_dir.mkdir(parents=True)
        (self.req_dir / "plan.md").write_text(
            "# plan\n\n## 1.1 目标\n\n正文。\n\n## 2.2 边界\n\n正文。\n",
            encoding="utf-8")
        # stages/<slug>/ 最小阶段产物
        self.stg_dir = self.planning / "stages" / slug
        self.stg_dir.mkdir(parents=True)
        (self.stg_dir / "ticket.md").write_text("# ticket\n\n正文。\n",
                                                encoding="utf-8")
        # archive/topics/ 与既有归档样例（带指针头）
        self.topics = self.planning / "archive" / "topics"
        self.topics.mkdir(parents=True)
        (self.topics / "legacy-doc.md").write_text(
            "> 已归档 · 权威去向 = docs/architecture/chapters/00_charter.md\n"
            "\n# 旧档\n\n历史正文。\n", encoding="utf-8")
        # 冻结锚点清单（scripts/ 活文档扫描面；裸数字逐行）
        self.freeze = self.scripts / "arch_anchor_freeze.txt"
        self.freeze.write_text(
            "# frozen anchors\n1.1\n2.2\n", encoding="utf-8")
        # 活文档面（docs/ 一文件 + tests/ 一文件 + .planning 活文档）
        docs = self.root / "docs"
        docs.mkdir()
        self.doc = docs / "guide.md"
        self.doc.write_text("# guide\n\n无引用正文。\n", encoding="utf-8")
        self.tests_dir = self.root / "tests"
        self.tests_dir.mkdir()
        self.test_doc = self.tests_dir / "probe.py"
        self.test_doc.write_text("# probe\n", encoding="utf-8")
        self.live_doc = self.planning / "README.md"
        self.live_doc.write_text("# planning\n\n活文档。\n", encoding="utf-8")
        # execution_status.md（active_requirement_slug 头部字段）
        self.status = self.planning / "execution_status.md"
        self.status.write_text(
            "active_requirement_slug: %s\n\n- 决策 1：样例。\n" % slug,
            encoding="utf-8")
        # execution_log.jsonl
        self.log = self.planning / "execution_log.jsonl"
        self.log.write_text("", encoding="utf-8")
        # AGENTS.md（live_files 面含）
        (self.root / "AGENTS.md").write_text("# AGENTS\n", encoding="utf-8")

    def run_cleanup(self, *args):
        proc = subprocess.run(
            [str(PY), "-X", "utf8", str(self.script_copy)]
            + [str(a) for a in args],
            cwd=str(self.root), capture_output=True, text=True,
            encoding="utf-8", errors="replace")
        return proc.returncode, proc.stdout, proc.stderr

    def cleanup(self):
        shutil.rmtree(self.root, ignore_errors=True)


class TestCleanupPlanningArchive(unittest.TestCase):

    def setUp(self):
        self.fx = CleanupFixture()
        self.addCleanup(self.fx.cleanup)

    # ---- 三模式骨架正例 ----

    def test_scan_mode_reports_ok(self):
        # --scan：无归档 topic（meta 管辖对象为空）→ 空清单口径 OK；
        # legacy-doc.md 无 meta → 列为「非管辖对象，不触碰」。
        rc, out, err = self.fx.run_cleanup("--scan")
        self.assertEqual(0, rc, err)
        self.assertIn("legacy-doc.md", out)  # 无 meta 对象入扫描报告

    def test_purge_without_apply_dry_run_only(self):
        # --purge 不带 --apply 仅打印不删：到期归档 topics/legacy-doc.md
        # 无 _archive_meta.json（非本机制管辖对象）→ 打印归档扫描状态。
        rc, out, err = self.fx.run_cleanup("--purge")
        self.assertEqual(0, rc, err)
        self.assertIn("legacy-doc.md", out)
        self.assertTrue((self.fx.topics / "legacy-doc.md").exists())

    def test_purge_apply_deletes_only_expired_with_meta(self):
        # 构造带合法 meta 的归档 topic（delete_after 已过期）→ --apply 删除。
        topic = self.fx.topics / "old-topic"
        topic.mkdir()
        (topic / "file.md").write_text(
            "> 已归档 · 权威去向 = docs/architecture/chapters/00_charter.md\n"
            "\n# old\n", encoding="utf-8")
        (topic / "_archive_meta.json").write_text(json.dumps({
            "slug": "old-topic", "archived_at": "2026-01-01",
            "ttl_days": 30, "delete_after": "2026-02-01",
            "status": "closed", "archive_reason": "test"}), encoding="utf-8")
        rc, out, err = self.fx.run_cleanup("--purge", "--apply")
        self.assertEqual(0, rc, err)
        self.assertFalse(topic.exists())
        # 无 meta 的 legacy-doc.md 不被触碰（R-2 同款护栏：无 meta 不管辖）
        self.assertTrue((self.fx.topics / "legacy-doc.md").exists())

    def test_archive_mode_seven_step_order(self):
        # --archive 七步顺序：闭环校验 → slug 切换 → 冻结清单重生成 →
        # 引用扫描 → git mv 双目录 → meta 写入 → 双绿事件追加。
        rc, out, err = self.fx.run_cleanup("--archive", "demo-slug",
                                            "--force", "reason text")
        self.assertEqual(0, rc, err)
        # 步骤 1：--force 留痕（跳过 P5 校验）
        self.assertIn("force", out.lower())
        # 步骤 2：active_requirement_slug 切换为空
        self.assertNotIn("demo-slug",
                         self.fx.status.read_text(encoding="utf-8").split("\n")[0])
        # 步骤 3：冻结清单重生成（plan.md 锚点 1.1/2.2 已在位不变）
        self.assertIn("1.1", self.fx.freeze.read_text(encoding="utf-8"))
        # 步骤 5：双目录已迁移至 archive/topics/<slug>/（结构保持
        # requirements/<slug> + stages/<slug> 子目录形态，git mv 语义）
        self.assertTrue((self.fx.topics / "demo-slug" / "requirements"
                         / "plan.md").exists())
        self.assertTrue((self.fx.topics / "demo-slug" / "stages"
                         / "ticket.md").exists())
        self.assertFalse(self.fx.req_dir.exists())
        self.assertFalse(self.fx.stg_dir.exists())
        # 步骤 6：_archive_meta.json 落位
        meta = self.fx.topics / "demo-slug" / "_archive_meta.json"
        self.assertTrue(meta.exists())
        data = json.loads(meta.read_text(encoding="utf-8"))
        for key in ("slug", "archived_at", "ttl_days", "delete_after",
                    "status", "archive_reason"):
            self.assertIn(key, data)
        self.assertEqual("closed", data["status"])
        # 步骤 7：execution_log 追加归档事件
        log_lines = [l for l in self.fx.log.read_text(
            encoding="utf-8").splitlines() if l.strip()]
        self.assertTrue(any("archive" in l for l in log_lines))
        self.assertEqual(2, len(log_lines))  # force_used + archived

    # ---- 负例：假 slug 路径引用 → exit 1 且列位置 ----

    def test_fake_slug_path_reference_blocked(self):
        # tests/ 临时 py 文件内构造假 slug 硬引用（requirements/<slug> 路径
        # 形态）→ --archive 扫描命中 → exit 1 并列出位置。
        probe = self.fx.tests_dir / "tmp_probe.py"
        probe.write_text(
            "SPEC = " + repr(".planning/" + "requirements" + "/"
                            + "demo-slug" + "/plan.md") + "\n",
            encoding="utf-8")
        rc, out, err = self.fx.run_cleanup("--archive", "demo-slug",
                                           "--force", "reason text")
        self.assertEqual(1, rc)
        joined = out + err
        self.assertIn("tmp_probe.py", joined)
        probe.unlink()
        # 阻断后不得执行迁移（目录原位）
        self.assertTrue(self.fx.req_dir.exists())

    # ---- 负例：_archive_meta.json 非法 → exit 2 ----

    def test_invalid_archive_meta_config_exit_2(self):
        topic = self.fx.topics / "broken-meta"
        topic.mkdir()
        (topic / "file.md").write_text("# broken\n", encoding="utf-8")
        (topic / "_archive_meta.json").write_text(
            json.dumps({"slug": "broken-meta"}), encoding="utf-8")  # 字段缺失
        rc, out, err = self.fx.run_cleanup("--purge")
        self.assertEqual(2, rc)
        self.assertIn("broken-meta", out + err)
        # 未删除（非法配置阻断触碰）
        self.assertTrue(topic.exists())

    # ---- ttl_days < 14 → exit 2（S-06） ----

    def test_ttl_below_floor_exit_2(self):
        # --archive 带 --ttl 低于 14 天下限 → 配置非法 exit 2。
        rc, out, err = self.fx.run_cleanup("--archive", "demo-slug",
                                            "--force", "reason",
                                            "--ttl", "7")
        self.assertEqual(2, rc)
        self.assertIn("14", out + err)
        self.assertTrue(self.fx.req_dir.exists())  # 未迁移

    # ---- --force 无 reason → exit 2（S-05） ----

    def test_force_without_reason_exit_2(self):
        rc, out, err = self.fx.run_cleanup("--archive", "demo-slug", "--force")
        self.assertEqual(2, rc)
        self.assertTrue(self.fx.req_dir.exists())  # 未迁移

    # ---- 新需求目录无 meta → 不触碰（R-2） ----

    def test_new_requirement_dir_without_meta_untouched(self):
        # requirements/ 下新目录（无任何 meta/闭环信号）→ --purge 不触碰。
        new_req = self.fx.planning / "requirements" / "fresh-slug"
        new_req.mkdir(parents=True)
        (new_req / "plan.md").write_text("# fresh\n", encoding="utf-8")
        rc, out, err = self.fx.run_cleanup("--purge", "--apply")
        self.assertEqual(0, rc, err)
        self.assertTrue(new_req.exists())  # 活跃 requirements/ 永不触碰

    # ---- --ack-history 软引用留痕 ----

    def test_ack_history_soft_reference_logged(self):
        # .planning 活文档（README.md）含 slug 软引用 → --ack-history 后
        # --archive 可推进，且事件留痕（历史性提及确认）。
        self.fx.live_doc.write_text(
            "# planning\n\n历史提及 %s（历史性提及）。\n" % self.fx.slug,
            encoding="utf-8")
        rc, out, err = self.fx.run_cleanup(
            "--archive", "demo-slug", "--force", "reason text",
            "--ack-history")
        self.assertEqual(0, rc, err)
        log_text = self.fx.log.read_text(encoding="utf-8")
        self.assertIn("archive.ack_history", log_text)
        self.assertTrue((self.fx.topics / "demo-slug" / "requirements"
                         / "plan.md").exists())

    def test_soft_reference_without_ack_still_proceeds_with_trace(self):
        # 软引用（历史性提及）不阻断（append-only 预期），但不带
        # --ack-history 时事件留痕标注未确认口径。
        self.fx.live_doc.write_text(
            "# planning\n\n历史提及 %s。\n" % self.fx.slug, encoding="utf-8")
        rc, out, err = self.fx.run_cleanup("--archive", "demo-slug",
                                            "--force", "reason text")
        self.assertEqual(0, rc, err)
        self.assertIn(self.fx.slug, out)  # 软引用列入扫描报告
        self.assertTrue((self.fx.topics / "demo-slug" / "requirements"
                         / "plan.md").exists())

    # ---- 默认 dry-run（--archive 无 --apply 同样仅执行安全序；护栏演示见上） ----

    def test_default_dry_run_no_delete(self):
        # 无参运行 = --scan 默认（dry-run）：目录原位、meta 原样。
        rc, out, err = self.fx.run_cleanup()
        self.assertEqual(0, rc, err)
        self.assertTrue(self.fx.req_dir.exists())
        self.assertTrue((self.fx.topics / "legacy-doc.md").exists())

    # ---- 护栏 3 软引用面路径形态历史提及（N7 实测发现回归固化） ----

    def test_soft_face_path_form_history_mention_not_blocked(self):
        # 状态/日志/README/INDEX 软引用面内含 slug 路径形态的历史性提及
        # → 按护栏 3 确认级处理（不阻断，--ack-history 显式留痕），
        # 不再误判阻断级（P1 5.3 原文口径；N7 首跑实测发现）。
        # 路径字面量经 slug_join 拼接（防测试源自身触发 P1-7 反耦合禁令）。
        self.fx.status.write_text(
            "active_requirement_slug: demo-slug\n\n- 决策 1：产物在 "
            + slug_join(".planning", "requirements", self.fx.slug)
            + " 下（历史性提及）。\n",
            encoding="utf-8")
        rc, out, err = self.fx.run_cleanup(
            "--archive", "demo-slug", "--force", "reason text",
            "--ack-history")
        self.assertEqual(0, rc, err)
        self.assertIn("0 hard", out)
        self.assertIn(self.fx.status.name, out)  # 软引用面列入报告
        self.assertIn("archive.ack_history", self.fx.log.read_text(
            encoding="utf-8"))
        self.assertTrue((self.fx.topics / "demo-slug" / "requirements"
                         / "plan.md").exists())


if __name__ == "__main__":
    unittest.main()
