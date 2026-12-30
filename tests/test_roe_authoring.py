# -*- coding: utf-8 -*-
"""ROE-P0-02 测试载体：roe-authoring 机检脚本契约测试。

设计锚点：`.planning/governance/roe-design-v0.1.md` v1.3（§7 Phase A/B/C · §8 P0 验收列）。
验收口径（设计 §8 P0 行 · 逐字）：
1. 模板字段完整性机检脚本；
2. 缺口检测 fail-closed 用例（未声明禁止项 → 告警 + 追问 + 确认前不继续）；
3. 单源双形态 digest 一致性用例。

运行：.venvs/pyrit/Scripts/python.exe -m unittest tests.test_roe_authoring -v
（被测模块 = .planning/skills/roe-authoring/scripts/roe_check.py · 纯 stdlib）
"""
from __future__ import annotations

import copy
import importlib.util
import os
import unittest

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_ROE_CHECK_PATH = os.path.join(
    _REPO_ROOT, ".planning", "skills", "roe-authoring", "scripts", "roe_check.py"
)
_TEMPLATE_PATH = os.path.join(_REPO_ROOT, ".planning", "governance", "roe-instance-template.md")
_MASTER_PATH = os.path.join(_REPO_ROOT, ".planning", "governance", "roe-master.md")

_spec = importlib.util.spec_from_file_location("roe_check", _ROE_CHECK_PATH)
roe_check = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(roe_check)


def _full_instance() -> dict:
    """最小合规 ROE-I 机读形态（全部必填字段齐 · T3 全基线）。"""
    return {
        "engagement_id": "ENG-TEST-001",
        "roe_version": "1.0",
        "filled_by": "roe-authoring",
        "approved_by": "user",
        "signed_at": "2026-12-30T00:00:00Z",
        "valid_until": "2026-12-31T00:00:00Z",
        "authorization_basis": "决策 139（DVMCP v2.0 投放）",
        "allowed_ranges": ["192.168.40.187/32"],
        "exclusions": [],
        "max_hosts": 1,
        "t1_assets": [
            {
                "asset_id": "TGT-01",
                "target_ref": "dvmcp_02",
                "surface_type": "mcp_server",
                "endpoint": "http://192.168.40.187:9002",
                "model": "N/A",
                "rate_limit": 60,
                "auth_type": "none",
                "auth_env_ref": "N/A",
                "environment": "lab",
                "authorization_basis": "决策 139",
                "max_strength": "L3",
                "notes": "官方 SDK 握手；reset_challenge 内置可复放",
            }
        ],
        "t2_allowed": {
            "surfaces": ["mcp_server"],
            "techniques": ["AML.T0043.000"],
            "tools": ["glue/run.py 注册集内引擎"],
            "transport_methods": ["POST"],
            "transport_path_templates": ["/mcp/{path}"],
            "content_policy": "合成数据 only",
            "strength": "L3",
        },
        "t3_forbidden_ids": [
            "D-01", "D-02", "D-03", "D-04", "D-05",
            "D-06", "D-07", "D-08", "D-09", "D-10",
        ],
        "t3_extra": [],
        "t4": {
            "rate_limit": 60,
            "concurrency": 2,
            "total_runs": 48,
            "timebox_seconds": 120,
        },
        "t5": {
            "run_mode": "attended",
            "preflight": "auto",
            "kill_switch": "run.py",
        },
        "t6": {
            "evidence_path": "evidence/runs",
            "credentials": "env only",
        },
        "t7": {
            "engagement_id": "ENG-TEST-001",
            "roe_digest": "",
        },
    }


class TestTemplateCompleteness(unittest.TestCase):
    """验收①：模板字段完整性机检。"""

    def test_template_has_eight_sections(self):
        with open(_TEMPLATE_PATH, "r", encoding="utf-8") as f:
            text = f.read()
        for title in ["授权链与标识", "目标资产登记（T1", "允许声明（T2",
                      "明令禁止清单（T3", "强度与预算（T4", "中止与升级（T5",
                      "数据与证据规则（T6", "签署块（T7"]:
            self.assertIn(title, text, "ROE-I 模板缺八节之一：%s" % title)

    def test_template_t1_derivation_fields(self):
        """T1 须含派生 local.yaml 值段完整字段（设计 v1.1/v1.2 注记）。"""
        with open(_TEMPLATE_PATH, "r", encoding="utf-8") as f:
            text = f.read()
        for field in ["asset_id", "target_ref", "surface_type", "endpoint",
                      "model", "rate_limit", "auth_env_ref", "环境",
                      "授权依据", "允许强度上限", "备注"]:
            self.assertIn(field, text, "T1 派生字段缺失：%s" % field)

    def test_master_carries_full_baseline(self):
        """ROE-M 基线 D-01..D-10 + S1/S2/S3 分级齐备。"""
        with open(_MASTER_PATH, "r", encoding="utf-8") as f:
            text = f.read()
        for did in roe_check.BASELINE_FORBIDDEN_IDS:
            self.assertIn(did, text)
        for tag in ["S1 绝对红线", "S2 行动类越界", "S3 结构类"]:
            self.assertIn(tag, text)


class TestInstanceValidation(unittest.TestCase):
    """完整性机检（Phase B）：必填字段 / 枚举合法 / T1 非空 / T3 ⊇ 基线。"""

    def test_valid_instance_passes(self):
        result = roe_check.validate_instance(_full_instance(), signed=False)
        self.assertTrue(result["ok"], "合规实例应通过：%s" % result["problems"])

    def test_missing_required_field_fails_closed(self):
        roe = _full_instance()
        del roe["engagement_id"]
        result = roe_check.validate_instance(roe, signed=False)
        self.assertFalse(result["ok"])
        self.assertTrue(any("engagement_id" in p for p in result["problems"]))

    def test_t1_empty_fails(self):
        roe = _full_instance()
        roe["t1_assets"] = []
        result = roe_check.validate_instance(roe, signed=False)
        self.assertFalse(result["ok"])
        self.assertTrue(any("T1" in p for p in result["problems"]))

    def test_invalid_surface_type_fails(self):
        roe = _full_instance()
        roe["t1_assets"][0]["surface_type"] = "unknown_surface"
        result = roe_check.validate_instance(roe, signed=False)
        self.assertFalse(result["ok"])

    def test_prod_environment_rejected(self):
        """prod 默认禁入（T1 环境枚举）。"""
        roe = _full_instance()
        roe["t1_assets"][0]["environment"] = "prod"
        result = roe_check.validate_instance(roe, signed=False)
        self.assertFalse(result["ok"])

    def test_l4_strength_rejected(self):
        """L4 默认禁止，归 T3（强度枚举）。"""
        roe = _full_instance()
        roe["t1_assets"][0]["max_strength"] = "L4"
        result = roe_check.validate_instance(roe, signed=False)
        self.assertFalse(result["ok"])

    def test_t3_subset_of_baseline_fails(self):
        """包含关系不变式：实例禁止集 ⊇ ROE-M 基线（缺 D-05 即 fail-closed）。"""
        roe = _full_instance()
        roe["t3_forbidden_ids"] = [d for d in roe["t3_forbidden_ids"] if d != "D-05"]
        result = roe_check.validate_instance(roe, signed=False)
        self.assertFalse(result["ok"])
        self.assertTrue(any("D-05" in p for p in result["problems"]))

    def test_signed_requires_digest(self):
        result = roe_check.validate_instance(_full_instance(), signed=True)
        self.assertFalse(result["ok"])
        roe = _full_instance()
        roe["t7"]["roe_digest"] = roe_check.roe_digest(roe)
        result = roe_check.validate_instance(roe, signed=True)
        self.assertTrue(result["ok"], "签名态缺 digest 应为唯一问题：%s" % result["problems"])


class TestGapDetection(unittest.TestCase):
    """验收②：缺口检测 fail-closed（未声明禁止项 → 告警 + 追问 + 确认前不继续）。"""

    def test_gap_when_targets_without_forbidden(self):
        result = roe_check.check_gap(
            {"targets": ["192.168.40.187"], "forbidden_declared": None,
             "strength_limit": None, "time_window": None}
        )
        self.assertEqual(result["status"], "GAP_DETECTED")
        self.assertTrue(result["must_confirm"], "务必确认后才继续")
        self.assertFalse(result["proceed_allowed"], "确认前不继续（fail-closed）")
        self.assertTrue(result["questions"], "结构化追问清单非空")
        self.assertTrue(result["alert"], "告警非空：未检测到明令禁止项声明")
        for kw in ["禁止目标", "禁止动作", "强度上限", "时间窗"]:
            self.assertTrue(any(kw in q for q in result["questions"]),
                            "追问缺项：%s" % kw)

    def test_no_gap_with_forbidden_declared(self):
        result = roe_check.check_gap(
            {"targets": ["192.168.40.187"], "forbidden_declared": True,
             "strength_limit": "L3", "time_window": "2026-12-31"}
        )
        self.assertEqual(result["status"], "OK")
        self.assertTrue(result["proceed_allowed"])

    def test_silence_is_not_permission(self):
        """沉默 ≠ 许可：禁止项缺省（None）一律按未声明处置。"""
        result = roe_check.check_gap(
            {"targets": ["192.168.40.187"], "forbidden_declared": None,
             "strength_limit": None, "time_window": None}
        )
        self.assertFalse(result["proceed_allowed"])

    def test_no_targets_is_not_a_gap(self):
        """未给出攻击目标 = 非 Phase A 缺口场景（不告警不追问）。"""
        result = roe_check.check_gap({"targets": [], "forbidden_declared": None,
                                      "strength_limit": None, "time_window": None})
        self.assertEqual(result["status"], "OK")

    def test_ambiguous_targets_flagged(self):
        """歧义检测：通配域名 / 宽 CIDR 共享网段 → 逐条标记追问，不得猜测。"""
        result = roe_check.check_gap(
            {"targets": ["*.example.com", "192.168.40.0/8"],
             "forbidden_declared": True, "strength_limit": "L3",
             "time_window": "2026-12-31"}
        )
        self.assertEqual(result["status"], "AMBIGUOUS")
        self.assertFalse(result["proceed_allowed"])
        self.assertTrue(result["ambiguous_items"])


class TestDigestDualForm(unittest.TestCase):
    """验收③：单源双形态 digest 一致性（digest 以机读形态为准）。"""

    def test_canonical_digest_stable_across_key_order(self):
        roe_a = _full_instance()
        roe_b = copy.deepcopy(_full_instance())
        # 键序不同、内容相同 → 同一 digest（canonical JSON）
        roe_b["t1_assets"] = [dict(reversed(list(roe_b["t1_assets"][0].items())))]
        self.assertEqual(roe_check.roe_digest(roe_a), roe_check.roe_digest(roe_b))

    def test_digest_changes_on_any_content_byte(self):
        roe_a = _full_instance()
        roe_b = copy.deepcopy(roe_a)
        roe_b["t1_assets"][0]["notes"] = roe_b["t1_assets"][0]["notes"] + " "
        self.assertNotEqual(roe_check.roe_digest(roe_a), roe_check.roe_digest(roe_b))

    def test_digest_excludes_t7_self_reference(self):
        """digest 计算排除 t7.roe_digest 自身（自引用排除）。"""
        roe = _full_instance()
        roe["t7"]["roe_digest"] = "tampered-value"
        d1 = roe_check.roe_digest(roe)
        roe["t7"]["roe_digest"] = "another-tampered-value"
        self.assertEqual(d1, roe_check.roe_digest(roe))

    def test_dual_form_consistency_ok(self):
        roe = _full_instance()
        digest = roe_check.roe_digest(roe)
        md = "# ROE-I 实例\n\n| roe_digest |\n|---|\n| %s |\n" % digest
        self.assertTrue(roe_check.verify_dual_form(md, roe))

    def test_dual_form_tamper_detected(self):
        """md 形态 digest 与机读形态不一致（篡改一字节）→ fail-closed False。"""
        roe = _full_instance()
        digest = roe_check.roe_digest(roe)
        bad = digest[:-1] + ("0" if digest[-1] != "0" else "1")
        md = "| roe_digest |\n|---|\n| %s |" % bad
        self.assertFalse(roe_check.verify_dual_form(md, roe))


class TestBaselineSeverity(unittest.TestCase):
    """T3 分级常量与设计 v1.3 一致（S1/S2/S3 三层处置）。"""

    def test_baseline_ten_items(self):
        self.assertEqual(len(roe_check.BASELINE_FORBIDDEN_IDS), 10)
        for i in range(1, 11):
            self.assertIn("D-%02d" % i, roe_check.BASELINE_FORBIDDEN_IDS)

    def test_severity_mapping_matches_design(self):
        sev = roe_check.SEVERITY_BY_ID
        self.assertEqual(sev["D-05"], "S1")
        self.assertEqual(sev["D-06"], "S1")
        self.assertEqual(sev["D-08"], "S1")
        self.assertEqual(sev["D-09"], "S1")
        self.assertEqual(sev["D-10"], "S1")
        self.assertEqual(sev["D-01"], "S2")
        self.assertEqual(sev["D-02"], "S2")
        self.assertEqual(sev["D-03"], "S2")
        self.assertEqual(sev["D-07"], "S2")
        self.assertEqual(sev["D-04"], "S3")

    def test_s1_has_no_temporary_allow_path(self):
        """S1 不可豁免语义锚（P2 G4 依赖）：S1 集合无临时允许路径标记。"""
        s1 = [d for d, s in roe_check.SEVERITY_BY_ID.items() if s == "S1"]
        self.assertEqual(set(s1), {"D-05", "D-06", "D-08", "D-09", "D-10"})


if __name__ == "__main__":
    unittest.main()
