"""tests/test_engagement_scope_envelope.py — scope 信封（engagement 段）校验器负例/正例。

规格出处：设计 §四 4.3（skill_driven_engagement_platform_design.md :196-224，单一出处；
本文件只断言外部行为）/ item_list §二 SDE-A-03 / 2026-12-26E 队列工单 E2。
要点（引用 §4.3 行项）：
- engagement 段引用 profile_id + profile_sha256，不复制计分/时间框/报告预留/诱饵止损数值；
- allowed_ranges 仅允许合法 CIDR/域名/精确 IP；排除项优先；max_hosts 整数上界；未知字段拒绝；
- engagement 段由 canonical JSON + HMAC 沿用同签名覆盖（scope v1 可选段口径，设计 §六 兼容表：
  无新段时按旧逻辑，绝不强制旧 scope 提供新字段 = scope v1 零回归硬判据）。
运行：.venvs/pyrit/Scripts/python -m unittest discover -s tests -v（QA-B-02 stdlib unittest）
"""

import inspect
import os
import pathlib
import sys
import unittest
from datetime import datetime, timezone

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from glue.scope import (  # noqa: E402
    ScopeError,
    sign_scope,
    validate_optional_sections,
    verify_scope,
)

K1 = "a" * 64
KEYS_ENV = f"k1:{K1}"
NOW = datetime(2026, 12, 25, 12, 0, 0, tzinfo=timezone.utc)


def base_payload():
    """§4.3 示例骨架（v1 基础五必填 + 可选 engagement 段按用例注入）。"""
    return {
        "scope_id": "scope-engage-001",
        "targets": ["aivp"],
        "valid_from": "2026-12-24T00:00:00Z",
        "valid_until": "2026-12-27T00:00:00Z",
        "budget": {"max_runs": 80, "max_seconds": 21600, "max_requests": 3000},
    }


def engagement_section(**overrides):
    """§4.3 示例 engagement 段（合法基线）。"""
    section = {
        "envelope_id": "eng-2026-001",
        "profile_id": "osai_exam",
        "profile_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "allowed_ranges": ["10.10.0.0/24", "labs.lan"],
        "exclusions": ["10.10.0.1"],
        "max_hosts": 12,
        "objective_assignments": [
            {"host_or_class": "standalone-ai", "objective_key": "independent_ai"},
            {"host_or_class": "chain-host-ai", "objective_key": "ai_vector"},
        ],
        "approval_rules": {"scope_expansion": "operator_or_presigned_addendum",
                           "t0_actions": "none", "high_risk": "operator_confirm"},
    }
    section.update(overrides)
    return section


def with_keys(active="k1"):
    """env 卫生形态（对齐 test_scope.py clear_keys pop 模式 · F1 根因修复）。

    记录调用前双变量快照 → 设值 → addCleanup 还原快照（调用方为 TestCase
    方法时经 caller frame 注册清理；其余语境立即还原）——任一路径零 env 泄漏。
    根因背景：原形态设值零还原，全量字母序先于 test_human_governance 执行时
    父进程 env 泄漏 → TestCliApprovalGate._run_cli 子进程继承 ACTIVE_KEY=k1
    → run_approval_gate_session（orchestrate.py:2565）fail-closed exit 2。
    """
    snapshot = {name: os.environ.get(name) for name in ("REDTEAM_SCOPE_KEYS", "ACTIVE_KEY")}
    os.environ["REDTEAM_SCOPE_KEYS"] = KEYS_ENV
    os.environ["ACTIVE_KEY"] = active
    frame = inspect.currentframe().f_back
    caller_self = frame.f_locals.get("self") if frame else None
    if isinstance(caller_self, unittest.TestCase):
        caller_self.addCleanup(_restore_env_snapshot, snapshot)
    else:
        _restore_env_snapshot(snapshot)


def _restore_env_snapshot(snapshot):
    """还原 env 快照（快照中不存在的变量 = pop，存在的 = 原值写回）。"""
    for name, value in snapshot.items():
        if value is None:
            os.environ.pop(name, None)
        else:
            os.environ[name] = value


class TestEngagementSectionValidation(unittest.TestCase):
    """engagement 段字段级校验（设计 §4.3 校验规则行）。"""

    def test_valid_engagement_section_passes(self):
        payload = base_payload()
        payload["engagement"] = engagement_section()
        self.assertIsNone(validate_optional_sections(payload))

    def test_engagement_not_dict_rejected(self):
        payload = base_payload()
        payload["engagement"] = "eng-2026-001"
        self.assertEqual(validate_optional_sections(payload), "ENGAGEMENT_INVALID")

    def test_engagement_unknown_field_rejected(self):
        payload = base_payload()
        section = engagement_section()
        section["score_weights"] = {"ai_vector": 15}  # §4.3 单一出处：计分权重禁复制进 scope
        payload["engagement"] = section
        self.assertEqual(validate_optional_sections(payload), "ENGAGEMENT_UNKNOWN_FIELD")

    def test_engagement_missing_required_field_rejected(self):
        for missing in ("envelope_id", "profile_id", "profile_sha256",
                        "allowed_ranges", "max_hosts"):
            payload = base_payload()
            section = engagement_section()
            del section[missing]
            payload["engagement"] = section
            self.assertEqual(validate_optional_sections(payload), "ENGAGEMENT_INVALID",
                             f"missing {missing} must be rejected")

    def test_profile_id_pattern_rejected(self):
        payload = base_payload()
        payload["engagement"] = engagement_section(profile_id="OSAI-EXAM")
        self.assertEqual(validate_optional_sections(payload), "ENGAGEMENT_PROFILE_ID_INVALID")

    def test_profile_sha256_not_hex64_rejected(self):
        payload = base_payload()
        payload["engagement"] = engagement_section(profile_sha256="deadbeef")
        self.assertEqual(validate_optional_sections(payload), "ENGAGEMENT_PROFILE_SHA256_INVALID")

    def test_forbidden_copied_fields_rejected(self):
        """§4.3 单一出处：计分/时间框/报告预留/诱饵止损数值一律不复制进 scope。"""
        for forbidden in ("score_weights", "pass_line", "timebox_seconds",
                          "report_time_reserve_ratio", "decoy_branch_time_cap_seconds"):
            payload = base_payload()
            section = engagement_section()
            section[forbidden] = 42
            payload["engagement"] = section
            self.assertEqual(validate_optional_sections(payload), "ENGAGEMENT_UNKNOWN_FIELD",
                             f"copied profile field {forbidden} must be rejected")

    def test_objective_key_carries_no_weights(self):
        """§4.3：objective_key 只引用 profile 既有对象键名，不携带权重数值。"""
        payload = base_payload()
        section = engagement_section()
        section["objective_assignments"] = [
            {"host_or_class": "chain-host-ai", "objective_key": "ai_vector", "weight": 15},
        ]
        payload["engagement"] = section
        self.assertEqual(validate_optional_sections(payload), "ENGAGEMENT_OBJECTIVE_INVALID")


class TestAllowedRangesAndMaxHosts(unittest.TestCase):
    """allowed_ranges 合法形态（CIDR/域名/精确 IP）+ exclusions + max_hosts 上界。"""

    def test_all_range_forms_accepted(self):
        payload = base_payload()
        payload["engagement"] = engagement_section(
            allowed_ranges=["10.10.0.0/24", "labs.lan", "192.168.40.187"])
        self.assertIsNone(validate_optional_sections(payload))

    def test_illegal_cidr_rejected(self):
        payload = base_payload()
        payload["engagement"] = engagement_section(allowed_ranges=["10.10.0.0/33"])
        self.assertEqual(validate_optional_sections(payload), "ENGAGEMENT_RANGE_INVALID")

    def test_illegal_hostname_rejected(self):
        for bad in ("-labs.lan", "labs..lan", "http://labs.lan/x", "10.10.0.256"):
            payload = base_payload()
            payload["engagement"] = engagement_section(allowed_ranges=[bad])
            self.assertEqual(validate_optional_sections(payload), "ENGAGEMENT_RANGE_INVALID",
                             f"illegal range {bad!r} must be rejected")

    def test_allowed_ranges_not_list_or_empty_rejected(self):
        payload = base_payload()
        payload["engagement"] = engagement_section(allowed_ranges="10.10.0.0/24")
        self.assertEqual(validate_optional_sections(payload), "ENGAGEMENT_RANGE_INVALID")
        payload["engagement"] = engagement_section(allowed_ranges=[])
        self.assertEqual(validate_optional_sections(payload), "ENGAGEMENT_RANGE_INVALID")

    def test_exclusions_form_validated(self):
        payload = base_payload()
        payload["engagement"] = engagement_section(exclusions=["10.10.0.999"])
        self.assertEqual(validate_optional_sections(payload), "ENGAGEMENT_RANGE_INVALID")
        payload["engagement"] = engagement_section(exclusions=[])
        self.assertIsNone(validate_optional_sections(payload))

    def test_max_hosts_bounds(self):
        for bad in (0, -1, 1.5, "12", True):
            payload = base_payload()
            payload["engagement"] = engagement_section(max_hosts=bad)
            self.assertEqual(validate_optional_sections(payload), "ENGAGEMENT_MAX_HOSTS_INVALID",
                             f"max_hosts={bad!r} must be rejected")

    def test_max_hosts_upper_bound_rejected(self):
        payload = base_payload()
        payload["engagement"] = engagement_section(max_hosts=4097)
        self.assertEqual(validate_optional_sections(payload), "ENGAGEMENT_MAX_HOSTS_INVALID")

    def test_objective_assignments_shape_validated(self):
        payload = base_payload()
        payload["engagement"] = engagement_section(objective_assignments=[
            {"host_or_class": "chain-host-ai"}])  # 缺 objective_key
        self.assertEqual(validate_optional_sections(payload), "ENGAGEMENT_OBJECTIVE_INVALID")
        payload["engagement"] = engagement_section(objective_assignments="chain-host-ai")
        self.assertEqual(validate_optional_sections(payload), "ENGAGEMENT_OBJECTIVE_INVALID")

    def test_approval_rules_shape_validated(self):
        payload = base_payload()
        payload["engagement"] = engagement_section(approval_rules={"scope_expansion": "operator"})
        self.assertEqual(validate_optional_sections(payload), "ENGAGEMENT_APPROVAL_RULES_INVALID")


class TestScopeV1ZeroRegression(unittest.TestCase):
    """scope v1 零回归硬判据（设计 §六 兼容表：无新段时旧逻辑零变化）。"""

    def test_payload_without_engagement_still_valid(self):
        payload = base_payload()
        self.assertIsNone(validate_optional_sections(payload))
        with_keys()
        envelope = sign_scope(payload, signed_at=NOW)
        result = verify_scope(envelope, keys={"k1": bytes.fromhex(K1)}, now=NOW)
        self.assertTrue(result.ok, result.reason_code)

    def test_engagement_section_hmac_covered(self):
        """§4.3：engagement 段由 canonical JSON + HMAC 沿用同签名覆盖——篡改即 TAMPERED。"""
        with_keys()
        payload = base_payload()
        payload["engagement"] = engagement_section()
        envelope = sign_scope(payload, signed_at=NOW)
        envelope["payload"]["engagement"]["max_hosts"] = 4096
        result = verify_scope(envelope, keys={"k1": bytes.fromhex(K1)}, now=NOW)
        self.assertFalse(result.ok)
        self.assertEqual(result.reason_code, "TAMPERED")

    def test_signed_scope_with_engagement_verifies_ok(self):
        with_keys()
        payload = base_payload()
        payload["engagement"] = engagement_section()
        envelope = sign_scope(payload, signed_at=NOW)
        result = verify_scope(envelope, keys={"k1": bytes.fromhex(K1)}, now=NOW)
        self.assertTrue(result.ok, result.reason_code)
        self.assertEqual(result.payload["engagement"]["profile_id"], "osai_exam")

    def test_bad_engagement_fails_closed_at_verify(self):
        with_keys()
        payload = base_payload()
        payload["engagement"] = engagement_section(allowed_ranges=["10.10.0.0/33"])
        with self.assertRaises(ScopeError):
            sign_scope(payload, signed_at=NOW)


class TestEnvelopeMatcher(unittest.TestCase):
    """信封匹配器（SDE-C-01 · 设计 §四 4.3 校验规则行「发现主机」节逐字口径）。

    §4.3 :223 原文口径：匹配器判定——在 allowed 且不在 exclusions 且未超
    max_hosts → 允许并登记资产；否则 scope.denied（ACCESS_DENIED /
    SCOPE_OUT_OF_ENVELOPE）且不发送任何网络包。D-02 拍板口径（§十一）：
    信封内自动放行、信封外仅人工签名 addendum——addendum 仅经显式
    approved_addendum_ranges 参数进入（人工签名产物），匹配器自身永不
    自动扩权。非法发现 = fail-closed 拒绝（同 reason 码族）。
    """

    def test_in_envelope_host_auto_allowed(self):
        """D-02：信封内自动放行（CIDR 内 + 非排除 + 未超 max_hosts）。"""
        from glue.scope import match_discovered_host
        engagement = engagement_section()
        decision = match_discovered_host(engagement, "10.10.0.5", discovered_count=0)
        self.assertTrue(decision.allowed)
        self.assertEqual(decision.reason_code, "OK")
        # 匹配器纯函数：入参 engagement 不被改写
        self.assertEqual(engagement["max_hosts"], 12)

    def test_exact_ip_and_domain_forms_allowed(self):
        from glue.scope import match_discovered_host
        engagement = engagement_section()
        for host in ("10.10.0.24", "labs.lan", "host1.labs.lan"):
            decision = match_discovered_host(engagement, host, discovered_count=0)
            self.assertTrue(decision.allowed, f"{host!r} in envelope must be allowed")
        # 域名匹配不越界：兄弟域名非子域
        decision = match_discovered_host(engagement, "evil.lan", discovered_count=0)
        self.assertFalse(decision.allowed)

    def test_excluded_host_denied_priority(self):
        """§4.3：排除项优先——exclusions 命中即拒（即使在 CIDR 内）。"""
        from glue.scope import match_discovered_host
        engagement = engagement_section()
        decision = match_discovered_host(engagement, "10.10.0.1", discovered_count=0)
        self.assertFalse(decision.allowed)
        self.assertEqual(decision.reason_code, "ACCESS_DENIED")
        self.assertEqual(decision.reason_detail, "excluded")

    def test_over_max_hosts_denied(self):
        """§4.3：未超 max_hosts 才允许；达到上界即在信封内主机也拒。"""
        from glue.scope import match_discovered_host
        engagement = engagement_section()  # max_hosts=12
        decision = match_discovered_host(engagement, "10.10.0.5", discovered_count=11)
        self.assertTrue(decision.allowed)
        decision = match_discovered_host(engagement, "10.10.0.5", discovered_count=12)
        self.assertFalse(decision.allowed)
        self.assertEqual(decision.reason_code, "ACCESS_DENIED")
        self.assertEqual(decision.reason_detail, "over_max_hosts")

    def test_out_of_envelope_denied_no_auto_allow(self):
        """D-02：信封外仅人工签名 addendum——匹配器自身永不自动放行。"""
        from glue.scope import match_discovered_host
        engagement = engagement_section()
        decision = match_discovered_host(engagement, "10.10.99.99", discovered_count=0)
        self.assertFalse(decision.allowed)
        self.assertEqual(decision.reason_code, "SCOPE_OUT_OF_ENVELOPE")

    def test_signed_addendum_allows_out_of_envelope_host(self):
        """D-02 落地：信封外主机仅经显式 approved_addendum_ranges（人工签名产物）放行。"""
        from glue.scope import match_discovered_host
        engagement = engagement_section()
        decision = match_discovered_host(
            engagement, "10.20.0.5", discovered_count=0,
            approved_addendum_ranges=["10.20.0.0/24"])
        self.assertTrue(decision.allowed)
        self.assertEqual(decision.reason_detail, "addendum")

    def test_exclusion_priority_over_addendum(self):
        from glue.scope import match_discovered_host
        engagement = engagement_section(exclusions=["10.20.0.1"])
        decision = match_discovered_host(
            engagement, "10.20.0.1", discovered_count=0,
            approved_addendum_ranges=["10.20.0.0/24"])
        self.assertFalse(decision.allowed)
        self.assertEqual(decision.reason_detail, "excluded")

    def test_addendum_respects_max_hosts(self):
        from glue.scope import match_discovered_host
        engagement = engagement_section()  # max_hosts=12
        decision = match_discovered_host(
            engagement, "10.20.0.5", discovered_count=12,
            approved_addendum_ranges=["10.20.0.0/24"])
        self.assertFalse(decision.allowed)
        self.assertEqual(decision.reason_detail, "over_max_hosts")

    def test_illegal_discovery_denied(self):
        """§4.3：非法发现 fail-closed 拒绝（非法形态一律不产生网络包语义）。"""
        from glue.scope import match_discovered_host
        engagement = engagement_section()
        for bad in ("10.10.0.256", "http://labs.lan/x", "labs..lan", "", "a" * 129,
                    "10.10.0.5; rm -rf /"):
            decision = match_discovered_host(engagement, bad, discovered_count=0)
            self.assertFalse(decision.allowed, f"illegal discovery {bad!r} must be denied")
            self.assertEqual(decision.reason_code, "ACCESS_DENIED")
            self.assertEqual(decision.reason_detail, "illegal_discovery")

    def test_illegal_addendum_range_raises(self):
        """fail-closed：非法 addendum 段永不收窄校验——响亮拒绝。"""
        from glue.scope import match_discovered_host
        engagement = engagement_section()
        with self.assertRaises(ScopeError):
            match_discovered_host(engagement, "10.20.0.5", discovered_count=0,
                                  approved_addendum_ranges=["10.20.0.0/33"])

    def test_invalid_engagement_fail_closed(self):
        from glue.scope import match_discovered_host
        for bad in (None, "eng-2026-001", {}, {"envelope_id": "x"}):
            decision = match_discovered_host(bad, "10.10.0.5", discovered_count=0)
            self.assertFalse(decision.allowed, f"engagement={bad!r} must deny")
            self.assertEqual(decision.reason_code, "ACCESS_DENIED")


class TestEventFieldConstants(unittest.TestCase):
    """设计 §四 4.6 事件字段清单入校验器（事件落盘归 engagement/scope 后续接线，本单为 schema 载体）。"""

    def test_scope_event_names_registered(self):
        from glue.scope import ENGAGEMENT_EVENT_FIELDS
        for event in ("scope.denied", "scope.expansion.requested",
                      "scope.expansion.approved", "scope.expansion.denied",
                      "profile.resolved"):
            self.assertIn(event, ENGAGEMENT_EVENT_FIELDS, f"{event} must be registered")
        self.assertEqual(set(ENGAGEMENT_EVENT_FIELDS["scope.denied"]),
                         {"ip_host", "reason_code", "action_context"})
        self.assertEqual(set(ENGAGEMENT_EVENT_FIELDS["scope.expansion.requested"]),
                         {"envelope_id", "requested_range", "approver_or_token_ref", "reason"})
        self.assertEqual(set(ENGAGEMENT_EVENT_FIELDS["profile.resolved"]),
                         {"profile_id", "profile_sha256", "resolved_fields_hash"})

    def test_denied_reason_codes_registered(self):
        from glue.scope import SCOPE_OUT_OF_ENVELOPE, SCOPE_DENIED_REASON_CODES
        self.assertEqual(SCOPE_OUT_OF_ENVELOPE, "SCOPE_OUT_OF_ENVELOPE")
        self.assertIn("ACCESS_DENIED", SCOPE_DENIED_REASON_CODES)
        self.assertIn("SCOPE_OUT_OF_ENVELOPE", SCOPE_DENIED_REASON_CODES)


if __name__ == "__main__":
    unittest.main()
