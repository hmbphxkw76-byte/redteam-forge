"""AB-09 N2 AD 残留收口 — catalog 全量注册面守卫（红=未注册卡必拦）。

规格出处（只引用不复述）：closed_loop_plan.md §3 AB-09 行（基线第 2.3 节②、
第 7.2 节 N2、第 6.2 节候选 4）；基线 = audit_verification_baseline_2026-12-28.md
「catalog 进 registry 37/42」缺口（未注册 5 卡含 real AD 两卡）。

判据（done_when）：
1. catalog 42/42 场景全部出现在 report_coverage_registry（未注册卡必拦 —
   含 real_ad_dc_recon_nmap / real_ad_dc_smb_netexec 两张 real AD 卡）。
2. real AD 两卡入册 = mitre_attack_enterprise 行 manual 口径（与既有
   manual_network_infra 处置同 (framework,item) 口径互斥一致），
   绑定人工取证模板 manual_template_network_infra。
3. 注册行经 glue/run.py parse_coverage_registry 实解析可读（v2 契约）。
"""

import unittest
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
MAPPING = REPO / "rules" / "framework-mapping.yaml"
CATALOG = REPO / "config" / "scenarios" / "catalog.yaml"


def load(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


class RegistryFullCatalogTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = load(MAPPING)
        cls.entries = cls.doc["report_coverage_registry"]["entries"]
        cls.registered = {e["scenario"] for e in cls.entries}
        cls.catalog_ids = [s["scenario_id"] for s in load(CATALOG)["scenarios"]]

    def test_all_catalog_scenarios_registered(self):
        """done_when ①：catalog 42/42 进 registry（缺任一卡必拦，含 real AD 两卡）。"""
        missing = [sid for sid in self.catalog_ids if sid not in self.registered]
        self.assertEqual(
            missing, [],
            f"catalog {len(self.catalog_ids)} 卡须全量注册，未注册: {missing}")

    def test_real_ad_cards_registered_manual_with_template(self):
        """done_when ②：real AD 两卡入册 = manual 行 + manual_template_network_infra 模板。"""
        for sid in ("real_ad_dc_recon_nmap", "real_ad_dc_smb_netexec"):
            with self.subTest(scenario=sid):
                rows = [e for e in self.entries if e["scenario"] == sid]
                self.assertTrue(rows, f"{sid} 未入 coverage registry")
                att_rows = [r for r in rows if r["framework"] == "mitre_attack_enterprise"]
                self.assertTrue(att_rows, f"{sid} 缺 mitre_attack_enterprise 处置行")
                for row in att_rows:
                    self.assertEqual(row["evidence_mode"], "manual",
                                     f"{sid} T1003.006/T1484.001 已 manual 占用（互斥）")
                    self.assertEqual(row["verifier_ids"], [],
                                     "manual 行不计 automated 验证器")
                    self.assertIn("manual_template_network_infra",
                                  row["evidence_requirements"],
                                  f"{sid} manual 行须绑定 network_infra 人工模板")
                    self.assertEqual(set(row["framework_items"]),
                                     {"T1003.006", "T1484.001"},
                                     f"{sid} 处置锚 = 卡片 framework_items 全集")

    def test_real_ad_cards_parse_via_run_contract(self):
        """done_when ③：注册行经 run.py parse_coverage_registry 实解析可读（v2 契约）。"""
        import sys
        sys.path.insert(0, str(REPO / "glue"))
        import run as run_mod
        doc = load(MAPPING)
        for sid in ("real_ad_dc_recon_nmap", "real_ad_dc_smb_netexec",
                    "mock_garak_style_01", "mock_promptfoo_style_01", "mock_mcp_08"):
            with self.subTest(scenario=sid):
                rows = run_mod.parse_coverage_registry(doc, sid)
                self.assertTrue(rows, f"{sid} parse_coverage_registry 零行 = 未注册")
                for row in rows:
                    self.assertIn(row["evidence_mode"], ("automated", "manual"))
                    self.assertTrue(row["framework_items"])


if __name__ == "__main__":
    unittest.main()
