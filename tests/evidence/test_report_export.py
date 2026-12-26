"""tests/test_report_export.py — SDE-A-05 测试载体占位（report export 域）。

规格出处（只引用不复述）：设计 §三 3.1（glue/report_export.py 行：数据驱动报告模板
渲染 Markdown→HTML→PDF；.7z 打包与命名规则）｜§五 5.3（隔离 venv lock）｜§八 8.1
AC-06（完整卡导出 PDF+7z 命名合规）｜item_list §二 SDE-A-05 行（design :344 待新增
清单合并去重后仅剩两件占位 · 2026-12-26E 队列工单 E4 步骤 2）。

占位性质：本载体随 SDE-A-05 登记落盘，实际用例待 glue/report_export.py 落盘的
后续工单填充（预注册防遗漏）；依赖评审选定方案 = ReportLab 5.2.0 + py7zr 1.1.4
精确锁（dependency_review.md · E3 产出，config/engines/report_export.lock 草案）；
被测对象域归组前瞻 = evidence（glue-tests-refactor P1 §六 前瞻注记）。

运行：.venvs/pyrit/Scripts/python.exe -m unittest discover -s tests -p "test_report_export.py" -v
"""

import pathlib
import sys
import unittest

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
REPO = pathlib.Path(__file__).resolve().parents[2]


class TestReportExportPlaceholder(unittest.TestCase):
    """占位守护：report export 执行面未落盘——载体先登记防清单遗漏。"""

    def test_report_export_module_pending_registration(self):
        """glue/report_export.py 未落盘即占位成立（落盘后由后续工单替换为实作用例）。"""
        self.assertFalse((REPO / "glue" / "report_export.py").exists(),
                         "glue/report_export.py 已落盘：本占位载体须由实施工单"
                         "替换为 report export 实作用例（AC-06）")

    def test_dependency_lock_draft_registered(self):
        """E3 评审产出在册：lock 草案与评审记录落盘核对（零 engines.yaml 改动）。"""
        self.assertTrue((REPO / "config" / "engines" / "report_export.lock").exists(),
                        "report_export.lock 草案缺失（E3 产出应已随 PR#231 收口）")
        self.assertTrue((REPO / ".planning" / "stages" / "skill-driven-engagement-platform"
                         / "A" / "dependency_review.md").exists(),
                        "dependency_review.md 评审记录缺失")


if __name__ == "__main__":
    unittest.main()
