"""tests/test_multi_host_campaign.py — SDE-A-05 测试载体占位（multi-host campaign 域）。

规格出处（只引用不复述）：设计 §三 3.1（glue/engagement.py、glue/orchestrate.py 扩展行）
｜§八 8.1 AC-05（多主机链）/ AC-08（OSAI 同构基准）｜item_list §二 SDE-A-05 行
（design :344 待新增清单合并去重后仅剩两件占位 · 2026-12-26E 队列工单 E4 步骤 2）。

占位性质：本载体随 SDE-A-05 登记落盘，实际用例待 glue/engagement.py 与 orchestrate.py
多主机扩展落盘的后续工单填充（预注册防遗漏）；被测对象域归组前瞻 = orchestration
（glue-tests-refactor P1 §六 前瞻注记）。

运行：.venvs/pyrit/Scripts/python.exe -m unittest discover -s tests -p "test_multi_host_campaign.py" -v
"""

import pathlib
import sys
import unittest

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
REPO = pathlib.Path(__file__).resolve().parents[2]


class TestMultiHostCampaignPlaceholder(unittest.TestCase):
    """占位守护：multi-host campaign 执行面未落盘——载体先登记防清单遗漏。"""

    def test_engagement_module_pending_registration(self):
        """glue/engagement.py 未落盘即占位成立（落盘后由后续工单替换为实作用例）。"""
        self.assertFalse((REPO / "glue" / "engagement.py").exists(),
                         "glue/engagement.py 已落盘：本占位载体须由实施工单"
                         "替换为 multi-host campaign 实作用例（AC-05/AC-08）")

    def test_design_line344_carrier_manifest_closed(self):
        """design :344 六载体清单核对：四实作 + 本占位 + report_export 占位 = 全登记。

        1227-F3 L4 分组后按 P1 §六终态表 + 前瞻注记包落位核对（原扁平路径字面量
        REPO/"tests"/f"{name}.py" 在 6 包重组后失效——本次留证微调 = 清单语义不变，
        落位路径随终态表：skillbook/multi_host→orchestration、action_registry→engines、
        engagement_scope_envelope→entry、proof_card/report_export→evidence）。
        """
        carrier_pkgs = {
            "test_skillbook_compile": "orchestration",
            "test_action_registry": "engines",
            "test_engagement_scope_envelope": "entry",
            "test_proof_card_gate": "evidence",
            "test_multi_host_campaign": "orchestration",
            "test_report_export": "evidence",
        }
        for name, pkg in carrier_pkgs.items():
            with self.subTest(carrier=name):
                self.assertTrue((REPO / "tests" / pkg / f"{name}.py").exists(),
                                f"design :344 载体 {name} 未登记（期望包 "
                                f"tests/{pkg}/{name}.py）")


if __name__ == "__main__":
    unittest.main()
