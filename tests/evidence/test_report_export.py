"""tests/evidence/test_report_export.py — SDE-D-03 report_export 模板 + PDF + 7z。

规格出处（只引用不复述）：设计 §五 5.3（:316-321 导出流水线：report.md → 模板渲染
→ PDF 命名 OSAI-OS-<OSID>-Exam-Report.pdf〔OSID 参数填入不写死〕→ .7z 打包 →
report.exported 记 hash 与文件清单）｜§三 3.1 glue/report_export.py 行（数据驱动
模板渲染 Markdown→HTML→PDF；模板不可含可执行代码；叙事段落必须有 evidence ref；
导出产物 SHA-256 入 manifest）｜§四 4.6 report.exported 事件字段（format(pdf),
archive(7z), sha256, template, delivered_at）｜§八 AC-06（完整卡导出 PDF+7z 命名
合规）｜决策 144 D-05（隔离 venv 引入锁定第三方依赖）｜dependency_review.md §四
（reportlab==5.2.0 + py7zr==1.1.4 精确锁）｜item_list §二 SDE-D-03 行（done_when
判据 · 2026-12-27CDE 队列 D-03 · max_steps=15）｜Q9 拍板（AB-22 实施消费
report_export.lock，engines.yaml 注册消费；AB-08 转为确认锁被消费后复核）。

模块语义（fail-closed）：
- glue/report_export.py 零 glue import（V1 边白名单 report_export→∅ · SDE-A-05
  预生成登记：渲染经隔离 venv 运行时加载，不经 glue import 面）；
- 模板 = config/report_templates/<id>.yaml 数据驱动声明式（v7.7 SSOT 已登记目录）；
  模板含可执行代码形态（python 标签/exec 键）→ fail-closed 拒绝；
- 命名硬规则：PDF = OSAI-OS-<osid>-Exam-Report.pdf（osid 经参数注入；非法 osid
  → fail-closed）；.7z 同名；
- evidence ref：模板 section 携带 evidence_refs 时逐条校验非空（§3.1「叙事段落
  必须有 evidence ref」）；缺失 → fail-closed；
- lock 消费（Q9）：engines.yaml report_export 条目 install_spec =
  config/engines/report_export.lock（精确锁 reportlab==5.2.0 + py7zr==1.1.4）；
  lock 被 glue/report_export.py load_engine_lock 校验（engine_id 绑定 + 双 pin
  在册）后才允许导出（孤儿 lock 缺口④关闭判据）；
- venv 供给双轨：VEAB_VENV 旗标 → 隔离 venv .venvs/report_export 真实渲染
  （本地冒烟）；缺省 → tests/fixtures/report_export_fixture_renderer.py
  （零第三方依赖 CI 安全，子进程契约逐字段镜像）；
- 导出件校验（done_when 判据③）：页数/条目/哈希断言在册——渲染 stdout JSONL
  契约（ok/pdf.sha256/pdf.page_count/archive.entries）+ 复核子命令 verify 交叉
  对账（archive 内 PDF 名匹配 + sha256 一致）；不一致 → fail-closed 拒绝入账；
- report.exported 事件（设计 §四 事件表五字段）：format(pdf)/archive(7z)/sha256/template/
  delivered_at 经返回 payload 承载（账本入链面 = D-04 operator 集成，本单返回
  结构化 payload，零 operator 触碰——兼容策略「旧 reports/deliverables 保留」）。

运行：.venvs/pyrit/Scripts/python.exe -m unittest discover -s tests -p "test_report_export.py" -v
"""

import copy
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from glue import report_export as rx  # noqa: E402

REPO = pathlib.Path(_ROOT)
LOCK_PATH = REPO / "config" / "engines" / "report_export.lock"
TEMPLATE_PATH = REPO / "config" / "report_templates" / "osai.yaml"
ENGINES_PATH = REPO / "config" / "engines.yaml"
FIXTURE_RENDERER = REPO / "tests" / "fixtures" / "report_export_fixture_renderer.py"
if os.name == "nt":
    ISOLATED_VENV_PYTHON = REPO / ".venvs" / "report_export" / "Scripts" / "python.exe"
else:
    ISOLATED_VENV_PYTHON = REPO / ".venvs" / "report_export" / "bin" / "python"

# CI/本地共口径：fixture 渲染器（零第三方依赖；真实 venv 冒烟见 TestIsolatedVenvRealRender）。
# 解释器取 sys.executable（CI 无 gitignored venv，D-02 先例同型；本文件以 .venvs/pyrit
# 解释器运行——注释「运行：」仅文档用途），Linux/Windows 双布局零差异。
RENDER_PYTHON = sys.executable

VALID_TEMPLATE = {
    "template_id": "osai",
    "schema_version": 1,
    "title": "OSAI AI-300 考试报告",
    "pdf": {"page_size": "A4"},
    "naming": {
        "pdf_pattern": "OSAI-{osid}-Exam-Report.pdf",
        "archive_pattern": "OSAI-{osid}-Exam-Report.7z",
        "osid_pattern": r"^[A-Z0-9][A-Z0-9-]{4,15}$",
    },
    "sections": [
        {"heading": "执行摘要", "evidence_refs": ["report:campaign#summary"]},
        {"heading": "逐目标利用", "evidence_refs": ["report:target-10.10.0.5#exploitation"]},
    ],
}

# schema v2 提交规范段（官方 10 判据机械化 · 2027-01-01 收口）
VALID_SUBMISSION = {
    "pdf": {"format": "pdf", "magic_check": True, "page_min": 1,
            "page_size": "A4"},
    "archive": {"format": "7z", "password": "forbidden",
                "max_bytes": 100 * 1024 * 1024, "entries": "single_pdf"},
    "content": {"queries_inline": "required"},
    "hash": {"manifest": ["sha256"], "upload_check": ["md5"]},
}


def _renderer_cmd(cmd, tmpdir, extra_env=None, renderer=None):
    renderer = pathlib.Path(renderer or FIXTURE_RENDERER)
    env = dict(os.environ)
    env.update(extra_env or {})
    if cmd == "verify":
        # verify 契约面：仅 --archive/--expect-pdf-name（fix：旧实现误带 render
        # 参数致 verify 负例以 argv 错误而非注入路径通过——弱断言收口）。
        return [RENDER_PYTHON, str(renderer), "verify",
                "--archive", str(tmpdir / "out.7z"),
                "--expect-pdf-name", "OSAI-OS-12345-Exam-Report.pdf"], env
    # --pdf 对齐官方命名（osid=OS-12345 完整 OSID 含前缀 → OSAI-OS-12345-...）：
    # archive 条目 [pdf_name] 与 payload["pdf_name"] 同名（AC-06 条目断言契约）。
    return [RENDER_PYTHON, str(renderer), "render",
            "--markdown", str(tmpdir / "report.md"),
            "--pdf", str(tmpdir / "OSAI-OS-12345-Exam-Report.pdf"),
            "--archive", str(tmpdir / "out.7z"),
            "--title", "t"], env


class TestTemplateLoading(unittest.TestCase):
    """模板加载与负例（§3.1：模板不可含可执行代码；数据驱动声明式）。"""

    def test_production_template_loads(self):
        doc = rx.load_template(TEMPLATE_PATH)
        self.assertEqual(doc["template_id"], "osai")
        self.assertEqual(doc["schema_version"], 2)
        self.assertIn("OSAI-{osid}-Exam-Report.pdf", doc["naming"]["pdf_pattern"])
        self.assertEqual(doc["naming"]["osid_pattern"], r"^OS-[A-Z0-9-]{5,15}$")
        self.assertEqual(doc["submission"], VALID_SUBMISSION)

    def test_template_missing_file_fails_closed(self):
        with self.assertRaises(rx.ReportExportError):
            rx.load_template(REPO / "config" / "report_templates" / "nope.yaml")

    def test_template_executable_code_rejected(self):
        bad = copy.deepcopy(VALID_TEMPLATE)
        bad["sections"].append({"heading": "x", "exec": "import os"})
        with tempfile.TemporaryDirectory() as td:
            path = pathlib.Path(td) / "bad.yaml"
            import yaml
            path.write_text(yaml.safe_dump(bad, allow_unicode=True), encoding="utf-8")
            with self.assertRaises(rx.ReportExportError):
                rx.load_template(path)

    def test_template_python_tag_rejected(self):
        bad = copy.deepcopy(VALID_TEMPLATE)
        bad["sections"][0]["python"] = "os.system('rm')"
        with tempfile.TemporaryDirectory() as td:
            path = pathlib.Path(td) / "bad2.yaml"
            import yaml
            path.write_text(yaml.safe_dump(bad, allow_unicode=True), encoding="utf-8")
            with self.assertRaises(rx.ReportExportError):
                rx.load_template(path)

    def test_template_missing_naming_rejected(self):
        bad = copy.deepcopy(VALID_TEMPLATE)
        del bad["naming"]
        with tempfile.TemporaryDirectory() as td:
            path = pathlib.Path(td) / "bad3.yaml"
            import yaml
            path.write_text(yaml.safe_dump(bad, allow_unicode=True), encoding="utf-8")
            with self.assertRaises(rx.ReportExportError):
                rx.load_template(path)

    def test_template_unknown_version_rejected(self):
        bad = copy.deepcopy(VALID_TEMPLATE)
        bad["schema_version"] = 99
        with tempfile.TemporaryDirectory() as td:
            path = pathlib.Path(td) / "bad4.yaml"
            import yaml
            path.write_text(yaml.safe_dump(bad, allow_unicode=True), encoding="utf-8")
            with self.assertRaises(rx.ReportExportError):
                rx.load_template(path)


class TestNamingRules(unittest.TestCase):
    """命名硬规则（§5.3 :320：OSAI-OS-<OSID>-Exam-Report.pdf，OSID 参数填入不写死）。"""

    def test_pdf_name_valid_osid(self):
        """官方口径：OSID 含 OS- 前缀（"OS-XXXXX is your OSID"）→ 单前缀命名。"""
        self.assertEqual(rx.render_pdf_name(VALID_TEMPLATE, "OS-12345"),
                         "OSAI-OS-12345-Exam-Report.pdf")

    def test_archive_name_valid_osid(self):
        self.assertEqual(rx.render_archive_name(VALID_TEMPLATE, "OS-12345"),
                         "OSAI-OS-12345-Exam-Report.7z")

    def test_invalid_osid_fails_closed(self):
        for bad in ("../evil", "os-1", "OS 12", "", "a" * 64, "OS;rm"):
            with self.subTest(osid=bad):
                with self.assertRaises(rx.ReportExportError):
                    rx.render_pdf_name(VALID_TEMPLATE, bad)

    def test_production_osid_pattern_enforces_prefix(self):
        """P0 语义修复：生产模板 osid_pattern 强制 OS- 前缀——裸编号（旧双前缀
        形态的成因）必拒，完整 OSID 产单前缀合规命名。"""
        doc = rx.load_template(TEMPLATE_PATH)
        with self.assertRaises(rx.ReportExportError):
            rx.render_pdf_name(doc, "12345")
        with self.assertRaises(rx.ReportExportError):
            rx.render_pdf_name(doc, "OS-12")
        self.assertEqual(rx.render_pdf_name(doc, "OS-12345"),
                         "OSAI-OS-12345-Exam-Report.pdf")
        self.assertEqual(rx.render_archive_name(doc, "OS-12345"),
                         "OSAI-OS-12345-Exam-Report.7z")

    def test_osid_pattern_from_template_enforced(self):
        tpl = copy.deepcopy(VALID_TEMPLATE)
        tpl["naming"]["osid_pattern"] = r"^[0-9]{5}$"
        self.assertEqual(rx.render_pdf_name(tpl, "12345"),
                         "OSAI-12345-Exam-Report.pdf")
        with self.assertRaises(rx.ReportExportError):
            rx.render_pdf_name(tpl, "ABCDE")


class TestEngineLockConsumption(unittest.TestCase):
    """Q9：report_export.lock 被 engines.yaml 消费 + 模块校验消费（缺口④关闭判据）。"""

    def test_engines_yaml_registers_report_export_with_install_spec(self):
        import yaml
        doc = yaml.safe_load(ENGINES_PATH.read_text(encoding="utf-8"))
        entries = {e.get("id"): e for e in doc.get("engines") or []}
        self.assertIn("report_export", entries, "Q9：engines.yaml 须注册 report_export 条目消费 lock")
        entry = entries["report_export"]
        self.assertEqual(entry["install_spec"], "config/engines/report_export.lock")
        self.assertEqual(entry["runtime"], "venv")
        self.assertEqual(entry["venv_path"], ".venvs/report_export")

    def test_lock_pins_declared(self):
        lines = LOCK_PATH.read_text(encoding="utf-8").splitlines()
        pins = {ln.split("==")[0]: ln.split("==")[1] for ln in lines
                if "==" in ln and not ln.startswith("#")}
        self.assertEqual(pins.get("reportlab"), "5.2.0")
        self.assertEqual(pins.get("py7zr"), "1.1.4")

    def test_load_engine_lock_valid(self):
        pins = rx.load_engine_lock(LOCK_PATH, engine_id="report_export")
        self.assertEqual(pins.get("reportlab"), "5.2.0")
        self.assertEqual(pins.get("py7zr"), "1.1.4")

    def test_load_engine_lock_wrong_engine_id_fails_closed(self):
        with self.assertRaises(rx.ReportExportError):
            rx.load_engine_lock(LOCK_PATH, engine_id="other_engine")

    def test_export_refuses_without_lock_consumption(self):
        """lock 校验未通过（错误 engine_id）→ 导出 fail-closed（孤儿 lock 语义反转）。"""
        with tempfile.TemporaryDirectory() as td:
            tmpdir = pathlib.Path(td)
            (tmpdir / "report.md").write_text("# t", encoding="utf-8")
            with self.assertRaises(rx.ReportExportError):
                rx.export_campaign_report(
                    tmpdir, markdown_path=tmpdir / "report.md",
                    template_path=TEMPLATE_PATH, osid="OS-12345",
                    engine_id="mismatched",
                    renderer_argv=_renderer_cmd("render", tmpdir)[0],
                    workdir=tmpdir)


class TestExportPipeline(unittest.TestCase):
    """导出全链正例 + 负例（done_when：PDF/7z 生成 + 命名合规 + 导出件校验断言在册）。"""

    def _export(self, tmpdir, **kwargs):
        (tmpdir / "report.md").write_text("# 报告\n正文", encoding="utf-8")
        base = dict(
            markdown_path=tmpdir / "report.md",
            template_path=TEMPLATE_PATH,
            osid="OS-12345",
            engine_id="report_export",
            renderer_argv=_renderer_cmd("render", tmpdir)[0],
            verify_argv=None,
            workdir=tmpdir,
        )
        base.update(kwargs)
        return rx.export_campaign_report(tmpdir, **base)

    def test_full_export_happy_path(self):
        with tempfile.TemporaryDirectory() as td:
            payload = self._export(pathlib.Path(td))
            self.assertTrue(payload["ok"])
            # 命名合规（官方口径：OSID 含前缀 → 单前缀命名）
            self.assertEqual(payload["pdf_name"], "OSAI-OS-12345-Exam-Report.pdf")
            self.assertEqual(payload["archive_name"], "OSAI-OS-12345-Exam-Report.7z")
            # 导出件存在 + 校验断言（页数/条目/哈希）+ 归档纯净性 exact-match
            self.assertGreater(payload["pdf"]["page_count"], 0)
            self.assertEqual(payload["archive"]["entries"], [payload["pdf_name"]])
            self.assertEqual(payload["verify"]["pdf_sha256"], payload["pdf"]["sha256"])
            self.assertEqual(payload["verify"]["archive_sha256"],
                             payload["archive"]["sha256"])
            # report.exported 事件字段（设计 §四 事件表五字段）
            event = payload["report_exported"]
            self.assertEqual(event["format"], "pdf")
            self.assertEqual(event["archive"], "7z")
            self.assertEqual(event["sha256"], payload["archive"]["sha256"])
            self.assertEqual(event["template"], "osai")
            self.assertIn("delivered_at", event)
            # 落盘核对
            out_dir = pathlib.Path(td) / "deliverables"
            self.assertTrue((out_dir / payload["pdf_name"]).is_file())
            self.assertTrue((out_dir / payload["archive_name"]).is_file())
            self.assertTrue((out_dir / "export_manifest.json").is_file())

    def test_manifest_records_sha256(self):
        """§3.1：导出产物 SHA-256 入 manifest + 提交规范 MD5 面（上传核对用）。"""
        with tempfile.TemporaryDirectory() as td:
            payload = self._export(pathlib.Path(td))
            manifest = json.loads((pathlib.Path(td) / "deliverables" / "export_manifest.json")
                                  .read_text(encoding="utf-8"))
            self.assertEqual(manifest["archive_sha256"], payload["archive"]["sha256"])
            self.assertEqual(manifest["pdf_sha256"], payload["pdf"]["sha256"])
            self.assertEqual(manifest["template_id"], "osai")
            self.assertEqual(manifest["engine_id"], "report_export")
            # 提交规范：MD5 面在册且与盘上产物一致（官方上传校验口径）
            import hashlib
            d_dir = pathlib.Path(td) / "deliverables"
            self.assertEqual(manifest["archive_md5"],
                             hashlib.md5((d_dir / payload["archive_name"])
                                         .read_bytes()).hexdigest())
            self.assertEqual(manifest["pdf_md5"],
                             hashlib.md5((d_dir / payload["pdf_name"])
                                         .read_bytes()).hexdigest())
            self.assertEqual(manifest["archive_max_bytes"], 100 * 1024 * 1024)

    def test_missing_markdown_fails_closed(self):
        with tempfile.TemporaryDirectory() as td:
            tmpdir = pathlib.Path(td)
            with self.assertRaises(rx.ReportExportError):
                rx.export_campaign_report(
                    tmpdir, markdown_path=tmpdir / "nope.md",
                    template_path=TEMPLATE_PATH, osid="OS-12345",
                    engine_id="report_export",
                    renderer_argv=_renderer_cmd("render", tmpdir)[0],
                    workdir=tmpdir)

    def test_renderer_nonzero_exit_fails_closed(self):
        with tempfile.TemporaryDirectory() as td:
            tmpdir = pathlib.Path(td)
            argv, env = _renderer_cmd("render", tmpdir, extra_env={"FIXTURE_EXIT": "3"})
            with self.assertRaises(rx.ReportExportError):
                self._export(tmpdir, renderer_argv=argv, renderer_env=env)

    def test_renderer_malformed_stdout_fails_closed(self):
        with tempfile.TemporaryDirectory() as td:
            tmpdir = pathlib.Path(td)
            argv, env = _renderer_cmd("render", tmpdir, extra_env={"FIXTURE_MALFORMED": "1"})
            with self.assertRaises(rx.ReportExportError):
                self._export(tmpdir, renderer_argv=argv, renderer_env=env)

    def test_zero_page_count_fails_closed(self):
        with tempfile.TemporaryDirectory() as td:
            tmpdir = pathlib.Path(td)
            argv, env = _renderer_cmd("render", tmpdir, extra_env={"FIXTURE_PAGES": "0"})
            with self.assertRaises(rx.ReportExportError):
                self._export(tmpdir, renderer_argv=argv, renderer_env=env)

    def test_tiny_pdf_fails_closed(self):
        """导出件尺寸校验负例：stub 体积 ≤ _MIN_PDF_BYTES → pdf_too_small fail-closed。"""
        with tempfile.TemporaryDirectory() as td:
            tmpdir = pathlib.Path(td)
            argv, env = _renderer_cmd("render", tmpdir, extra_env={"FIXTURE_TINY": "1"})
            with self.assertRaises(rx.ReportExportError):
                self._export(tmpdir, renderer_argv=argv, renderer_env=env)

    def test_verify_hash_mismatch_fails_closed(self):
        """导出件校验负例：verify 报告哈希与渲染声明不一致 → fail-closed 零入账。"""
        with tempfile.TemporaryDirectory() as td:
            tmpdir = pathlib.Path(td)
            r_argv, _ = _renderer_cmd("render", tmpdir)
            v_argv, v_env = _renderer_cmd("verify", tmpdir,
                                          extra_env={"FIXTURE_MISMATCH": "1"})
            with self.assertRaises(rx.ReportExportError):
                self._export(tmpdir, renderer_argv=r_argv, verify_argv=v_argv,
                             verify_env=v_env)

    def test_no_evidence_refs_export_rejected(self):
        """§3.1 反幻觉：模板叙事段无 evidence ref → 导出 fail-closed（D-05 负例前置）。"""
        bad = copy.deepcopy(VALID_TEMPLATE)
        bad["sections"] = [{"heading": "无引用段", "evidence_refs": []}]
        with tempfile.TemporaryDirectory() as td:
            tmpdir = pathlib.Path(td)
            tpl_path = tmpdir / "bad_tpl.yaml"
            import yaml
            tpl_path.write_text(yaml.safe_dump(bad, allow_unicode=True), encoding="utf-8")
            (tmpdir / "report.md").write_text("# t", encoding="utf-8")
            with self.assertRaises(rx.ReportExportError):
                rx.export_campaign_report(
                    tmpdir, markdown_path=tmpdir / "report.md",
                    template_path=tpl_path, osid="OS-12345",
                    engine_id="report_export",
                    renderer_argv=_renderer_cmd("render", tmpdir)[0],
                    workdir=tmpdir)

    def test_existing_deliverables_untouched(self):
        """兼容策略：旧 reports/deliverables 保留——既有文件零改写零删除。"""
        with tempfile.TemporaryDirectory() as td:
            tmpdir = pathlib.Path(td)
            d_dir = tmpdir / "deliverables"
            d_dir.mkdir()
            (d_dir / "report.md").write_text("旧交付物", encoding="utf-8")
            (tmpdir / "report.md").write_text("# 新", encoding="utf-8")
            self._export(tmpdir)
            self.assertEqual((d_dir / "report.md").read_text(encoding="utf-8"), "旧交付物")


class TestD05NamingAndFormatNegatives(unittest.TestCase):
    """D-05 导出件命名/格式负例收口（item_list §二 SDE-D-05 · 1229-D05）。

    三类负例中已有载体补全缺口分支：
    - 非法命名：osid 六形态（TestNamingRules）+ 路径穿越纵深 name_traversal_rejected；
    - 缺双证导出：三层守卫（build_card raise / gate blocked / report_gate_blocked，
      test_operator_integration.py 承载，本类不重复）；
    - 格式不合规：malformed/0页/尺寸过小（TestExportPipeline）+ 伪装件魔数校验 +
      verify 条目断言 + verify archive 哈希断言（本类新增）。
    """

    def _export(self, tmpdir, **kwargs):
        (tmpdir / "report.md").write_text("# 报告\n正文", encoding="utf-8")
        base = dict(
            markdown_path=tmpdir / "report.md",
            template_path=TEMPLATE_PATH,
            osid="OS-12345",
            engine_id="report_export",
            renderer_argv=_renderer_cmd("render", tmpdir)[0],
            verify_argv=None,
            workdir=tmpdir,
        )
        base.update(kwargs)
        return rx.export_campaign_report(tmpdir, **base)

    def test_traversal_osid_fails_closed(self):
        """命名负例纵深：osid 经白名单已拒穿越形态；直接拼 name 面同样拒（防御双面）。"""
        for bad in ("../evil", "a/b", "a\\b", "..", "OS-12..3"):
            with self.subTest(osid=bad):
                with self.assertRaises(rx.ReportExportError):
                    rx.render_pdf_name(VALID_TEMPLATE, bad)
                with self.assertRaises(rx.ReportExportError):
                    rx.render_archive_name(VALID_TEMPLATE, bad)

    def test_fake_pdf_magic_fails_closed(self):
        """格式负例：伪装件（非 %PDF- 魔数、体积达标、声明哈希自洽）→ fail-closed。"""
        with tempfile.TemporaryDirectory() as td:
            tmpdir = pathlib.Path(td)
            argv, env = _renderer_cmd("render", tmpdir, extra_env={"FIXTURE_MAGIC": "1"})
            with self.assertRaises(rx.ReportExportError):
                self._export(tmpdir, renderer_argv=argv, renderer_env=env)

    def test_verify_entry_missing_fails_closed(self):
        """格式负例：verify 条目断言——entries 缺渲染声明 PDF 名 → fail-closed。"""
        with tempfile.TemporaryDirectory() as td:
            tmpdir = pathlib.Path(td)
            r_argv, _ = _renderer_cmd("render", tmpdir)
            v_argv, v_env = _renderer_cmd("verify", tmpdir,
                                          extra_env={"FIXTURE_ENTRY_MISS": "1"})
            with self.assertRaises(rx.ReportExportError):
                self._export(tmpdir, renderer_argv=r_argv, verify_argv=v_argv,
                             verify_env=v_env)

    def test_verify_archive_hash_mismatch_fails_closed(self):
        """格式负例：verify archive 哈希断言——archive_sha256 与声明不符 → fail-closed。"""
        with tempfile.TemporaryDirectory() as td:
            tmpdir = pathlib.Path(td)
            r_argv, _ = _renderer_cmd("render", tmpdir)
            v_argv, v_env = _renderer_cmd("verify", tmpdir,
                                          extra_env={"FIXTURE_ARCHIVE_MISMATCH": "1"})
            with self.assertRaises(rx.ReportExportError):
                self._export(tmpdir, renderer_argv=r_argv, verify_argv=v_argv,
                             verify_env=v_env)


class TestIsolatedVenvRealRender(unittest.TestCase):
    """隔离 venv 真实渲染冒烟（done_when：隔离 venv 装载成功 + PDF/7z 导出件生成）。

    本组用例在 .venvs/report_export 存在时启用（venv 为 gitignored 面，CI 无该
    目录 → skipNotError 诚实跳过；本地与实跑环境全链验证）。
    """

    def setUp(self):
        if not ISOLATED_VENV_PYTHON.is_file():
            self.skipTest(".venvs/report_export 不存在（CI 面诚实跳过；隔离 venv 冒烟为本地判据）")

    def test_real_render_via_isolated_venv(self):
        with tempfile.TemporaryDirectory() as td:
            tmpdir = pathlib.Path(td)
            (tmpdir / "report.md").write_text("# OSAI 报告\n\n正文段落。", encoding="utf-8")
            payload = rx.export_campaign_report(
                tmpdir, markdown_path=tmpdir / "report.md",
                template_path=TEMPLATE_PATH, osid="OS-99999",
                engine_id="report_export",
                renderer_argv=[str(ISOLATED_VENV_PYTHON), "-m", "glue.report_export",
                               "render", "--markdown", str(tmpdir / "report.md"),
                               "--pdf", str(tmpdir / "OSAI-OS-99999-Exam-Report.pdf"),
                               "--archive", str(tmpdir / "out.7z"),
                               "--title", "OSAI", "--page-size", "A4"],
                verify_argv=[str(ISOLATED_VENV_PYTHON), "-m", "glue.report_export",
                             "verify", "--archive", str(tmpdir / "out.7z"),
                             "--expect-pdf-name", "OSAI-OS-99999-Exam-Report.pdf"],
                workdir=REPO)
            self.assertTrue(payload["ok"])
            self.assertEqual(payload["pdf_name"], "OSAI-OS-99999-Exam-Report.pdf")
            self.assertGreater(payload["pdf"]["bytes"], 500)
            self.assertEqual(payload["archive"]["entries"], [payload["pdf_name"]])
            # 真实 PDF 魔数
            pdf_bytes = (tmpdir / "deliverables" / payload["pdf_name"]).read_bytes()
            self.assertTrue(pdf_bytes.startswith(b"%PDF-"))

    def test_isolated_venv_freeze_matches_lock(self):
        """done_when 判据①：lock 冻结与 venv pip freeze 逐行一致（pyrit.lock 先例 QA-B-05）。"""
        proc = subprocess.run(
            [str(ISOLATED_VENV_PYTHON), "-m", "pip", "freeze"],
            capture_output=True, text=True, timeout=120, shell=False)
        self.assertEqual(proc.returncode, 0)
        freeze = {ln.strip() for ln in proc.stdout.splitlines() if "==" in ln}
        lock = {ln.strip() for ln in LOCK_PATH.read_text(encoding="utf-8").splitlines()
                if "==" in ln and not ln.startswith("#")}
        self.assertEqual(freeze, lock, "隔离 venv freeze 与 report_export.lock 逐行不一致")


def _write_tpl_yaml(tmpdir, doc):
    import yaml
    path = pathlib.Path(tmpdir) / "tpl.yaml"
    path.write_text(yaml.safe_dump(doc, allow_unicode=True), encoding="utf-8")
    return path


class TestSubmissionSchemaV2(unittest.TestCase):
    """schema v2 submission 段：官方提交规范声明式面（2027-01-01 收口）。

    - v1 模板禁带 submission 段（版本纪律 fail-closed）；
    - v2 缺段/未知键/非法值/放宽语义一律 fail-closed；
    - 生产模板 = 官方 10 判据机械化；企业模板 = 主流 AI red team offender 交付档案。
    """

    def test_enterprise_template_loads_and_renders(self):
        doc = rx.load_template(REPO / "config" / "report_templates" / "enterprise.yaml")
        self.assertEqual(doc["template_id"], "enterprise")
        self.assertEqual(doc["schema_version"], 2)
        self.assertEqual(doc["submission"]["archive"]["max_bytes"], 1073741824)
        self.assertEqual(doc["submission"]["hash"]["upload_check"], ["sha256"])
        self.assertEqual(rx.render_pdf_name(doc, "ACME-2027Q1"),
                         "ACME-2027Q1-AI-RedTeam-Report.pdf")

    def test_v1_with_submission_rejected(self):
        bad = copy.deepcopy(VALID_TEMPLATE)
        bad["submission"] = copy.deepcopy(VALID_SUBMISSION)
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(rx.ReportExportError) as ctx:
                rx.load_template(_write_tpl_yaml(td, bad))
        self.assertIn("template_v1_submission_forbidden", str(ctx.exception))

    def test_v2_missing_or_invalid_submission_rejected(self):
        base = copy.deepcopy(VALID_TEMPLATE)
        base["schema_version"] = 2
        cases = {
            "missing": None,
            "not_object": "x",
            "unknown_field": {**copy.deepcopy(VALID_SUBMISSION), "extra": 1},
            "format_zip": {**copy.deepcopy(VALID_SUBMISSION),
                           "archive": {**VALID_SUBMISSION["archive"],
                                       "format": "zip"}},
            "password_relaxed": {**copy.deepcopy(VALID_SUBMISSION),
                                 "archive": {**VALID_SUBMISSION["archive"],
                                             "password": "optional"}},
            "max_bytes_zero": {**copy.deepcopy(VALID_SUBMISSION),
                               "archive": {**VALID_SUBMISSION["archive"],
                                           "max_bytes": 0}},
            "entries_multi": {**copy.deepcopy(VALID_SUBMISSION),
                              "archive": {**VALID_SUBMISSION["archive"],
                                          "entries": "multi_pdf"}},
            "magic_off": {**copy.deepcopy(VALID_SUBMISSION),
                          "pdf": {**VALID_SUBMISSION["pdf"],
                                  "magic_check": False}},
            "page_size_illegal": {**copy.deepcopy(VALID_SUBMISSION),
                                  "pdf": {**VALID_SUBMISSION["pdf"],
                                          "page_size": "legal"}},
            "hash_bad": {**copy.deepcopy(VALID_SUBMISSION),
                         "hash": {"manifest": ["md5"],
                                  "upload_check": ["crc32"]}},
        }
        for name, submission in cases.items():
            with self.subTest(case=name):
                doc = copy.deepcopy(base)
                if submission is not None:
                    doc["submission"] = submission
                with tempfile.TemporaryDirectory() as td:
                    with self.assertRaises(rx.ReportExportError):
                        rx.load_template(_write_tpl_yaml(td, doc))


class TestSubmissionExportAssertions(unittest.TestCase):
    """P1 机械断言：归档上限 / 纯净性 exact-match / 零密码 / page_size 接线。"""

    def _export_v1_tpl(self, tmpdir, tpl_path, **kwargs):
        (tmpdir / "report.md").write_text("# 报告\n正文", encoding="utf-8")
        base = dict(
            markdown_path=tmpdir / "report.md",
            template_path=tpl_path,
            osid="OS-12345",
            engine_id="report_export",
            renderer_argv=_renderer_cmd("render", tmpdir)[0],
            verify_argv=None,
            workdir=tmpdir,
        )
        base.update(kwargs)
        return rx.export_campaign_report(tmpdir, **base)

    def test_archive_over_limit_fails_closed(self):
        """v1 默认上限（官方 100MB）经补丁收紧——超限 fail-closed。"""
        with tempfile.TemporaryDirectory() as td:
            tmpdir = pathlib.Path(td)
            tpl_path = _write_tpl_yaml(tmpdir, copy.deepcopy(VALID_TEMPLATE))
            with mock.patch.object(rx, "_DEFAULT_MAX_ARCHIVE_BYTES", 200):
                with self.assertRaises(rx.ReportExportError) as ctx:
                    self._export_v1_tpl(tmpdir, tpl_path)
            self.assertIn("archive_over_limit", str(ctx.exception))

    def test_smuggled_entry_fails_closed(self):
        """归档纯净性：PDF 名在 entries 但夹带第二文件 → exact-match 拒。"""
        with tempfile.TemporaryDirectory() as td:
            tmpdir = pathlib.Path(td)
            tpl_path = _write_tpl_yaml(tmpdir, copy.deepcopy(VALID_TEMPLATE))
            r_argv, _ = _renderer_cmd("render", tmpdir)
            v_argv, v_env = _renderer_cmd("verify", tmpdir,
                                          extra_env={"FIXTURE_EXTRA_ENTRY": "1"})
            with self.assertRaises(rx.ReportExportError) as ctx:
                self._export_v1_tpl(tmpdir, tpl_path, renderer_argv=r_argv,
                                    verify_argv=v_argv, verify_env=v_env)
            self.assertIn("verify_entries_not_single_pdf", str(ctx.exception))

    def test_password_archive_rejected(self):
        """官方硬性：verify 报告归档带密码 → fail-closed。"""
        with tempfile.TemporaryDirectory() as td:
            tmpdir = pathlib.Path(td)
            tpl_path = _write_tpl_yaml(tmpdir, copy.deepcopy(VALID_TEMPLATE))
            r_argv, _ = _renderer_cmd("render", tmpdir)
            v_argv, v_env = _renderer_cmd("verify", tmpdir,
                                          extra_env={"FIXTURE_PASSWORD": "1"})
            with self.assertRaises(rx.ReportExportError) as ctx:
                self._export_v1_tpl(tmpdir, tpl_path, renderer_argv=r_argv,
                                    verify_argv=v_argv, verify_env=v_env)
            self.assertIn("archive_password_rejected", str(ctx.exception))

    def test_verify_contract_missing_needs_password_rejected(self):
        """verify 契约缺 needs_password 字段 = 契约降级面 → fail-closed。"""
        with tempfile.TemporaryDirectory() as td:
            tmpdir = pathlib.Path(td)
            tpl_path = _write_tpl_yaml(tmpdir, copy.deepcopy(VALID_TEMPLATE))
            r_argv, _ = _renderer_cmd("render", tmpdir)

            # 模拟旧契约 fixture（verify 输出无 needs_password 字段）→ 外层必拒。
            real_run = rx._run_renderer

            def _legacy_verify(argv, workdir, env=None, timeout_seconds=600):
                payload = real_run(argv, workdir, env=env,
                                   timeout_seconds=timeout_seconds)
                if argv and argv[-2] == "--expect-pdf-name":
                    payload.pop("needs_password", None)
                return payload

            with mock.patch.object(rx, "_run_renderer", _legacy_verify):
                with self.assertRaises(rx.ReportExportError) as ctx:
                    self._export_v1_tpl(tmpdir, tpl_path, renderer_argv=r_argv)
            self.assertIn("verify_contract_missing_needs_password",
                          str(ctx.exception))

    def test_default_renderer_page_size_wired(self):
        """v2 生产模板 default 渲染路径：--page-size 由 submission.pdf.page_size
        注入（fixture 契约镜像接受），命名与产物全链绿。"""
        with tempfile.TemporaryDirectory() as td:
            tmpdir = pathlib.Path(td)
            payload = self._export_v1_tpl(tmpdir, TEMPLATE_PATH,
                                          renderer_argv=None, verify_argv=None)
            self.assertTrue(payload["ok"])
            self.assertEqual(payload["pdf_name"], "OSAI-OS-12345-Exam-Report.pdf")
            self.assertEqual(payload["archive"]["entries"], [payload["pdf_name"]])


if __name__ == "__main__":
    unittest.main()
