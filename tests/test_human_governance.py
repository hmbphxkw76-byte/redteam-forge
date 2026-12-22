"""tests/test_human_governance.py — 人机协同审批治理载体（LLM-E-WP12-01）。

规格出处：plan §5.2.7 O-02（信封预授权最大化 + 非阻塞增量审批：待审批动作/分支挂起并记
awaiting_approval，同一战役其他已预授权分支继续执行与消耗预算；审批超时只停止该分支/动作
不终止战役）、§9.1 WP-12 行、§10.2.2（信封内审批等待=0 / 其他分支推进 100%）、
gate-AG3 §五.3（D 阶段延后工程项承接）；决策 83 分叉（WP-12 链）、领单 R-01 预裁决 6 条
（8f596c4：三态分类口径 / 非阻塞语义 / HMAC-SHA256 令牌 fail-closed 与 scope·执行令牌同族
模式 / OSAI profile 第三方协助 100% 拒 / 零新增 glue 模块落 glue/orchestrate.py /
ExecutionTokenAuthority 语义不改动）。

覆盖：三态分类（auto_approved / awaiting_approval / denied）封闭枚举 + 信封内高频动作
审批等待=0 + 信封外十类挂起该分支且其他分支继续推进（drive_branches 非阻塞断言）+
审批令牌（HMAC-SHA256 签发/验证/过期/伪造/绑定篡改/重放 fail-closed）+ approval.* 事件
入账链完整 + 超时仅停该分支 + OSAI/考试 profile 第三方 100% 拒 + 越权批准 fail-closed +
真实 argv 子进程 CLI approval-gate 入口 + 既有 run_static_playbook 零行为变化。
运行：.venvs/pyrit 解释器 -m unittest discover -s tests -p "test_human_governance.py" -v。
"""

import copy
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from glue import orchestrate  # noqa: E402
from glue.orchestrate import (  # noqa: E402
    ApprovalGate,
    ApprovalTokenAuthority,
    CampaignLedger,
    ContractError,
    run_static_playbook,
)

REPO = pathlib.Path(__file__).resolve().parents[1]
RUNS_ROOT = REPO / "evidence" / "runs"

# 与 scope keys 同族格式的审批密钥（测试专用固定值；凭据不入库）
APPROVAL_KEY_HEX = "11" * 32
APPROVAL_KEY = bytes.fromhex(APPROVAL_KEY_HEX)


def make_envelope(**over):
    """测试信封：targets / allowed_action_types / budget_units（scope envelope 同名字段子集）。"""
    env = {
        "targets": ["t-1", "t-2"],
        "allowed_action_types": ["recon_probe", "payload_test"],
        "budget_units": 100,
        "presigned_approvers": ["ops-lead"],
    }
    env.update(over)
    return env


def make_request(**over):
    req = {
        "request_id": "req-1",
        "branch_id": "br-a",
        "action_type": "recon_probe",
        "target_id": "t-1",
        "budget_units": 5,
        "flags": [],
    }
    req.update(over)
    return req


def make_gate(**over):
    env_keys = ("targets", "allowed_action_types", "budget_units", "presigned_approvers",
                "allow_adaptive_rewrite")
    env = make_envelope(**{k: v for k, v in over.items() if k in env_keys})
    return ApprovalGate(envelope=env,
                        ledger=over.get("ledger") or CampaignLedger(),
                        exam_profile=over.get("exam_profile", False),
                        timeout_seconds=over.get("timeout_seconds", 3600),
                        key=over.get("key", APPROVAL_KEY))


def make_authority(**over):
    return ApprovalTokenAuthority(over.get("key", APPROVAL_KEY),
                                  key_id=over.get("key_id", "apr-local"),
                                  ttl_seconds=over.get("ttl_seconds", 3600))


# ── 1. 契约静态：分类/类别/事件封闭枚举 ──────────────────────────────────────

class TestApprovalContractStatics(unittest.TestCase):

    def test_approval_decision_enum_closed(self):
        """三态分类口径封闭：auto_approved / awaiting_approval / denied。"""
        self.assertEqual(
            orchestrate.APPROVAL_DECISIONS,
            ("auto_approved", "awaiting_approval", "denied"))

    def test_requiring_categories_closed(self):
        """信封外需审批类别封闭：九类信封外 + third_party_assistance（§5.2.7 O-02 原文）。"""
        self.assertEqual(
            orchestrate.APPROVAL_REQUIRING_CATEGORIES,
            ("new_target", "new_surface", "new_action_type", "over_budget",
             "adaptive_rewrite_unauthorized", "path_b_system_first_enable",
             "scope_or_rules_change", "irreversible_cleanup", "data_egress",
             "third_party_assistance"))

    def test_event_names_closed(self):
        """approval.* 事件名封闭（审批结果/令牌/超时入账口径）。"""
        self.assertEqual(
            orchestrate.APPROVAL_EVENT_NAMES,
            ("approval.auto_approved", "approval.requested",
             "approval.granted", "approval.denied", "approval.timeout"))

    def test_request_schema_rejects_unknown_keys(self):
        """请求 schema 封闭：未知键 fail-closed ContractError。"""
        gate = make_gate()
        bad = make_request(sneaky_field="x")
        with self.assertRaises(ContractError):
            gate.submit(bad)

    def test_request_flags_closed(self):
        """flags 超出封闭集 fail-closed。"""
        gate = make_gate()
        with self.assertRaises(ContractError):
            gate.submit(make_request(flags=["not_a_real_flag"]))

    def test_request_types_validated(self):
        """budget_units 负数 / flags 非列表 / 字段非字符串一律拒。"""
        gate = make_gate()
        with self.assertRaises(ContractError):
            gate.submit(make_request(budget_units=-1))
        with self.assertRaises(ContractError):
            gate.submit(make_request(flags="new_target"))
        with self.assertRaises(ContractError):
            gate.submit(make_request(action_type=""))


# ── 2. 信封内高频动作：审批等待 = 0（§10.2.2）────────────────────────────────

class TestEnvelopeAutoApproval(unittest.TestCase):

    def test_envelope_action_auto_approved_wait_zero(self):
        gate = make_gate()
        result = gate.submit(make_request())
        self.assertEqual(result["decision"], "auto_approved")
        self.assertEqual(result["wait_seconds"], 0.0)
        self.assertEqual(result["category"], "envelope_preauthorized")

    def test_auto_approval_records_event_and_empty_queue(self):
        gate = make_gate()
        gate.submit(make_request())
        names = [r["event"] for r in gate.ledger.records]
        self.assertEqual(names, ["approval.auto_approved"])
        self.assertEqual(gate.pending_requests, [])
        self.assertEqual(gate.branch_state("br-a"), "active")

    def test_high_frequency_repeat_zero_wait(self):
        """同战役高频重复动作连续 auto：审批等待恒 0（O-02 原文）。"""
        gate = make_gate()
        for idx in range(5):
            result = gate.submit(make_request(request_id=f"req-{idx}",
                                              action_type="payload_test"))
            self.assertEqual(result["decision"], "auto_approved")
            self.assertEqual(result["wait_seconds"], 0.0)
        self.assertEqual(gate.pending_requests, [])

    def test_budget_accumulates_on_auto_only(self):
        """auto 步累加分支预算；over_budget 由累计触发（awaiting 挂起步不计入）。"""
        gate = make_gate(budget_units=10)
        r1 = gate.submit(make_request(request_id="r1", budget_units=6))
        r2 = gate.submit(make_request(request_id="r2", budget_units=3))
        self.assertEqual(r1["decision"], "auto_approved")
        self.assertEqual(r2["decision"], "auto_approved")
        r3 = gate.submit(make_request(request_id="r3", budget_units=2))
        self.assertEqual(r3["decision"], "awaiting_approval")
        self.assertEqual(r3["category"], "over_budget")


# ── 3. 信封外十类 → awaiting_approval 挂起该分支，其他分支继续（非阻塞）───────

def drive_two_branches(gate, branch_a_flags, *, branch_b_steps=2):
    """标准双分支驱动：分支 A 携 flags（触发挂起），分支 B 纯信封内步骤。"""
    branches = [
        {"branch_id": "br-a",
         "steps": [{"request_id": "a-0", "action_type": "recon_probe",
                    "target_id": "t-1", "budget_units": 5, "flags": []},
                   {"request_id": "a-1", "action_type": "recon_probe",
                    "target_id": "t-1", "budget_units": 5, "flags": list(branch_a_flags)}]},
        {"branch_id": "br-b",
         "steps": [{"request_id": f"b-{i}", "action_type": "payload_test",
                    "target_id": "t-2", "budget_units": 4, "flags": []}
                   for i in range(branch_b_steps)]},
    ]
    executed = []
    report = orchestrate.drive_branches(
        branches, gate=gate,
        exec_fn=lambda bid, step, now: (executed.append((bid, step["request_id"])), True)[1],
        now_start=0.0)
    return report, executed


class TestAwaitingQueueNonBlocking(unittest.TestCase):

    def _assert_category_suspends_only_branch_a(self, flags, category):
        gate = make_gate()
        result = gate.submit(make_request(request_id="x", flags=list(flags)))
        self.assertEqual(result["decision"], "awaiting_approval")
        self.assertEqual(result["category"], category)
        self.assertEqual(result["wait_seconds"], None)
        self.assertIn("expires_at", result)
        self.assertEqual(gate.branch_state("br-a"), "awaiting_approval")
        self.assertEqual(len(gate.pending_requests), 1)
        names = [r["event"] for r in gate.ledger.records]
        self.assertEqual(names, ["approval.requested"])
        return gate

    def test_new_target(self):
        self._assert_category_suspends_only_branch_a(["new_target"], "new_target")

    def test_new_surface(self):
        self._assert_category_suspends_only_branch_a(["new_surface"], "new_surface")

    def test_new_action_type(self):
        gate = make_gate()
        result = gate.submit(make_request(request_id="x", action_type="brand_new_kind"))
        self.assertEqual(result["decision"], "awaiting_approval")
        self.assertEqual(result["category"], "new_action_type")

    def test_over_budget(self):
        """over_budget 由累计判定触发（预算上限信封单源），非 flag 类别。"""
        gate = make_gate()
        gate.submit(make_request(request_id="warmup", budget_units=95))
        result = gate.submit(make_request(request_id="x", budget_units=10))
        self.assertEqual(result["decision"], "awaiting_approval")
        self.assertEqual(result["category"], "over_budget")
        self.assertEqual(result["wait_seconds"], None)
        self.assertEqual(gate.branch_state("br-a"), "awaiting_approval")
        self.assertEqual(len(gate.pending_requests), 1)

    def test_adaptive_rewrite_unauthorized(self):
        gate = self._assert_category_suspends_only_branch_a(
            ["adaptive_rewrite"], "adaptive_rewrite_unauthorized")
        # 未预授权 allow_adaptive_rewrite（信封缺省 False）
        self.assertNotIn("allow_adaptive_rewrite", gate.envelope)

    def test_adaptive_rewrite_preauthorized_auto(self):
        """信封显式 allow_adaptive_rewrite=true → 预授权放行。"""
        gate = make_gate()
        gate.envelope["allow_adaptive_rewrite"] = True
        result = gate.submit(make_request(request_id="x", flags=["adaptive_rewrite"]))
        self.assertEqual(result["decision"], "auto_approved")

    def test_path_b_system_first_enable(self):
        self._assert_category_suspends_only_branch_a(
            ["path_b_system_first_enable"], "path_b_system_first_enable")

    def test_scope_or_rules_change(self):
        self._assert_category_suspends_only_branch_a(
            ["scope_or_rules_change"], "scope_or_rules_change")

    def test_irreversible_cleanup(self):
        self._assert_category_suspends_only_branch_a(
            ["irreversible_cleanup"], "irreversible_cleanup")

    def test_data_egress(self):
        self._assert_category_suspends_only_branch_a(["data_egress"], "data_egress")

    def test_nonblocking_branch_b_progresses(self):
        """分支 A 挂起后：分支 B 步骤全部继续执行（非阻塞 · O-02 核心判据）。"""
        report, executed = drive_two_branches(make_gate(), ["new_target"])
        a = report["branches"]["br-a"]
        b = report["branches"]["br-b"]
        self.assertEqual(a["status"], "awaiting_approval")
        self.assertEqual(a["steps_done"], 1)          # 第 2 步挂起
        self.assertEqual(a["pending_request_id"], "a-1")
        self.assertEqual(b["status"], "completed")
        self.assertEqual(b["steps_done"], 2)          # 其他分支推进 100%
        self.assertEqual([e for e in executed if e[0] == "br-b"],
                         [("br-b", "b-0"), ("br-b", "b-1")])

    def test_nonblocking_budget_accounting(self):
        """挂起分支预算冻结（挂起步不消耗）；其他分支照常消耗预算。"""
        spent = {}
        gate = make_gate()
        branches = [
            {"branch_id": "br-a",
             "steps": [{"request_id": "a-0", "action_type": "recon_probe",
                        "target_id": "t-1", "budget_units": 30, "flags": []},
                       {"request_id": "a-1", "action_type": "recon_probe",
                        "target_id": "t-9", "budget_units": 50, "flags": ["new_target"]}]},
            {"branch_id": "br-b",
             "steps": [{"request_id": "b-0", "action_type": "payload_test",
                        "target_id": "t-2", "budget_units": 20, "flags": []}]},
        ]
        orchestrate.drive_branches(
            branches, gate=gate,
            exec_fn=lambda bid, step, now: spent.__setitem__(
                bid, spent.get(bid, 0) + int(step["budget_units"])) or True,
            now_start=0.0)
        self.assertEqual(spent.get("br-b"), 20)       # 其他分支继续消耗
        self.assertEqual(gate.branch_spent("br-a"), 30)  # 挂起步 50 冻结不计

    def test_multiple_categories_single_request(self):
        """同请求多 flags：命中多类时取封闭序最前一类（确定性裁决）。"""
        gate = make_gate()
        result = gate.submit(make_request(request_id="x",
                                          flags=["data_egress", "new_target"]))
        self.assertEqual(result["category"], "new_target")  # 封闭序第一类


# ── 4. 审批令牌（HMAC-SHA256 同族 · fail-closed）────────────────────────────

class TestApprovalTokens(unittest.TestCase):

    def test_token_structure_and_roundtrip(self):
        auth = make_authority()
        req = make_request(request_id="r1")
        token = auth.issue(req, now=100.0)
        self.assertEqual(token["alg"], "hmac-sha256")
        self.assertEqual(token["key_id"], "apr-local")
        self.assertEqual(token["request_sha256"],
                         orchestrate.canonical_sha256(req))
        self.assertEqual(token["issued_at"], 100.0)
        self.assertEqual(token["expires_at"], 3700.0)
        ok, reason = auth.verify(token, req, now=150.0)
        self.assertTrue(ok)
        self.assertEqual(reason, "ok")

    def test_forged_token_rejected(self):
        """伪造令牌（他钥签发）→ verify False；approve fail-closed raise + 留痕。"""
        gate = make_gate()
        gate.submit(make_request(request_id="r1", flags=["new_target"]))  # awaiting
        other = make_authority(key=b"\xab" * 32)
        forged = other.issue(make_request(request_id="r1"), now=1.0)
        ledger_before = len(gate.ledger.records)
        with self.assertRaises(ContractError):
            gate.approve(request_id="r1", approver="operator", token=forged, now=2.0)
        denial = [r for r in gate.ledger.records[ledger_before:]
                  if r["event"] == "approval.denied"]
        self.assertEqual(len(denial), 1)                    # 先入账再 raise
        self.assertEqual(gate.branch_state("br-a"), "awaiting_approval")

    def test_request_binding_tamper_rejected(self):
        """令牌与请求绑定（request_sha256）：挪用令牌批别的请求 → 拒。"""
        auth = make_authority()
        token = auth.issue(make_request(request_id="r1"), now=1.0)
        ok, reason = auth.verify(token, make_request(request_id="r2"), now=2.0)
        self.assertFalse(ok)
        self.assertEqual(reason, "request_binding_mismatch")

    def test_tampered_payload_rejected(self):
        """令牌载荷字段篡改（HMAC 重算不符）→ 拒。"""
        auth = make_authority()
        token = auth.issue(make_request(request_id="r1"), now=1.0)
        tampered = dict(token)
        tampered["request_sha256"] = "0" * 64
        ok, reason = auth.verify(tampered, make_request(request_id="r1"), now=2.0)
        self.assertFalse(ok)
        self.assertEqual(reason, "signature_mismatch")

    def test_expired_token_rejected(self):
        auth = make_authority(ttl_seconds=100)
        token = auth.issue(make_request(request_id="r1"), now=0.0)
        ok, reason = auth.verify(token, make_request(request_id="r1"), now=101.0)
        self.assertFalse(ok)
        self.assertEqual(reason, "token_expired")

    def test_replayed_token_rejected(self):
        """consume 后复用同一令牌（重放）→ 拒。"""
        auth = make_authority()
        token = auth.issue(make_request(request_id="r1"), now=1.0)
        ok, _ = auth.verify(token, make_request(request_id="r1"), now=2.0)
        self.assertTrue(ok)
        auth.consume(token)
        ok, reason = auth.verify(token, make_request(request_id="r1"), now=3.0)
        self.assertFalse(ok)
        self.assertEqual(reason, "token_used")

    def test_missing_token_approve_rejected(self):
        gate = make_gate()
        gate.submit(make_request(request_id="r1", flags=["new_target"]))
        with self.assertRaises(ContractError):
            gate.approve(request_id="r1", approver="operator", token=None, now=1.0)

    def test_unknown_request_rejected(self):
        gate = make_gate()
        auth = make_authority()
        token = auth.issue(make_request(request_id="ghost"), now=1.0)
        with self.assertRaises(ContractError):
            gate.approve(request_id="ghost", approver="operator", token=token, now=2.0)


# ── 5. 批复 / 拒绝 / 超时流（approval.* 入账 + 非阻塞）────────────────────────

class TestApprovalFlow(unittest.TestCase):

    def test_approve_resumes_branch_and_ledger_chain(self):
        gate = make_gate()
        req = make_request(request_id="r1", flags=["new_target"])
        gate.submit(req)                                    # awaiting
        auth = make_authority()
        token = auth.issue(req, now=1.0)                    # 与提交请求对象一致（绑定）
        result = gate.approve(request_id="r1", approver="operator", token=token, now=2.0)
        self.assertEqual(result["decision"], "granted")
        self.assertEqual(gate.branch_state("br-a"), "active")
        self.assertEqual(gate.pending_requests, [])
        names = [r["event"] for r in gate.ledger.records]
        self.assertEqual(names, ["approval.requested", "approval.granted"])
        granted = gate.ledger.records[-1]
        self.assertEqual(granted["approver"], "operator")
        self.assertEqual(granted["token_id"], token["token_id"])
        self.assertTrue(gate.ledger.verify())               # 事件链完整

    def test_approver_allowlist_and_presigned(self):
        """预签信封 approver 可批；陌生 approver 越权拒（先入账再 raise）。"""
        gate = make_gate()
        req1 = make_request(request_id="r1", flags=["new_target"])
        gate.submit(req1)
        auth = make_authority()
        # 预签名单 ops-lead 放行
        token = auth.issue(req1, now=1.0)
        result = gate.approve(request_id="r1", approver="ops-lead", token=token, now=2.0)
        self.assertEqual(result["decision"], "granted")
        # 陌生 approver：新请求越权批准 → denied
        req2 = make_request(request_id="r2", branch_id="br-z", flags=["new_target"])
        gate.submit(req2)
        token2 = auth.issue(req2, now=3.0)
        before = len(gate.ledger.records)
        with self.assertRaises(ContractError):
            gate.approve(request_id="r2", approver="intruder", token=token2, now=4.0)
        denial = [r for r in gate.ledger.records[before:]
                  if r["event"] == "approval.denied" and r.get("reason") == "approver_unauthorized"]
        self.assertEqual(len(denial), 1)

    def test_deny_stops_branch_only(self):
        gate = make_gate()
        gate.submit(make_request(request_id="r1", branch_id="br-a", flags=["new_target"]))
        gate.submit(make_request(request_id="r2", branch_id="br-b", flags=["new_target"]))
        result = gate.deny(request_id="r1", reason="operator_rejected", now=5.0)
        self.assertEqual(result["decision"], "denied")
        self.assertEqual(gate.branch_state("br-a"), "stopped")
        self.assertEqual(gate.branch_state("br-b"), "awaiting_approval")  # 其他分支不受影响
        names = [r["event"] for r in gate.ledger.records]
        self.assertEqual(names, ["approval.requested", "approval.requested", "approval.denied"])

    def test_timeout_stops_branch_only_campaign_continues(self):
        """超时仅停该分支：timeout_stopped 局部化，其他分支 active 继续。"""
        gate = make_gate(timeout_seconds=100)
        gate.submit(make_request(request_id="r1", branch_id="br-a",
                                 flags=["new_target"]), now=0.0)
        gate.submit(make_request(request_id="r2", branch_id="br-b",
                                 flags=["new_target"]), now=10.0)
        timed_out = gate.check_timeouts(now=105.0)   # r1 到期（0+100≤105）· r2 未到期（110）
        self.assertEqual([t["request_id"] for t in timed_out], ["r1"])
        self.assertEqual(gate.branch_state("br-a"), "timeout_stopped")
        self.assertEqual(gate.branch_state("br-b"), "awaiting_approval")  # b 未到期
        names = [r["event"] for r in gate.ledger.records]
        self.assertEqual(names[-1], "approval.timeout")
        self.assertTrue(gate.ledger.verify())

    def test_timeout_boundary_exact(self):
        """恰好到期（now == requested_at + timeout）判定超时（<= 边界）。"""
        gate = make_gate(timeout_seconds=100)
        gate.submit(make_request(request_id="r1", flags=["new_target"]), now=0.0)
        timed_out = gate.check_timeouts(now=100.0)
        self.assertEqual(len(timed_out), 1)

    def test_approve_after_timeout_rejected(self):
        """超时后补批准 fail-closed 拒（分支已停）。"""
        gate = make_gate(timeout_seconds=100)
        gate.submit(make_request(request_id="r1", flags=["new_target"]), now=0.0)
        gate.check_timeouts(now=101.0)
        auth = make_authority()
        token = auth.issue(make_request(request_id="r1"), now=1.0)
        with self.assertRaises(ContractError):
            gate.approve(request_id="r1", approver="operator", token=token, now=102.0)


# ── 6. OSAI/考试 profile：第三方协助 100% 拒 + 审批者口径 ─────────────────────

class TestExamProfile(unittest.TestCase):

    def test_third_party_denied_exam_profile(self):
        """exam profile：第三方协助 100% 拒（denied，不入队）。"""
        gate = make_gate(exam_profile=True)
        result = gate.submit(make_request(request_id="x", flags=["third_party_assistance"]))
        self.assertEqual(result["decision"], "denied")
        self.assertEqual(result["category"], "third_party_assistance")
        self.assertEqual(gate.pending_requests, [])
        self.assertEqual(gate.branch_state("br-a"), "stopped")
        names = [r["event"] for r in gate.ledger.records]
        self.assertEqual(names, ["approval.denied"])

    def test_third_party_awaiting_without_exam_profile(self):
        """非 exam profile：第三方协助入队 awaiting（人工裁量），不入 auto。"""
        gate = make_gate()
        result = gate.submit(make_request(request_id="x", flags=["third_party_assistance"]))
        self.assertEqual(result["decision"], "awaiting_approval")
        self.assertEqual(result["category"], "third_party_assistance")

    def test_exam_operator_approve_allowed(self):
        """exam profile：操作者本人可批准（等待后恢复分支）。"""
        gate = make_gate(exam_profile=True)
        req = make_request(request_id="r1", flags=["new_target"])
        gate.submit(req)                                    # awaiting（非第三方）
        auth = make_authority()
        token = auth.issue(req, now=1.0)
        result = gate.approve(request_id="r1", approver="operator", token=token, now=2.0)
        self.assertEqual(result["decision"], "granted")
        self.assertEqual(gate.branch_state("br-a"), "active")

    def test_exam_denial_is_fail_closed_permanent(self):
        """exam 第三方拒后分支 stopped：不可通过 approve 复活。"""
        gate = make_gate(exam_profile=True)
        gate.submit(make_request(request_id="x", flags=["third_party_assistance"]))
        auth = make_authority()
        token = auth.issue(make_request(request_id="x"), now=1.0)
        with self.assertRaises(ContractError):
            gate.approve(request_id="x", approver="operator", token=token, now=2.0)


# ── 7. CLI approval-gate（真实 argv 子进程 · env 注入密钥）────────────────────

def _write_json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
                    encoding="utf-8")
    return path


class TestCliApprovalGate(unittest.TestCase):

    def _run_cli(self, *cli_args, env_extra=None):
        env = dict(os.environ)
        env["PYTHONPATH"] = str(REPO)
        env["REDTEAM_APPROVAL_KEYS"] = f"apr-local:{APPROVAL_KEY_HEX}"
        if env_extra:
            env.update(env_extra)
        proc = subprocess.run(
            [sys.executable, str(REPO / "glue" / "orchestrate.py"), "approval-gate", *cli_args],
            capture_output=True, text=True, env=env, timeout=120)
        payload = json.loads(proc.stdout) if proc.stdout.strip() else None
        return proc.returncode, payload

    def test_requests_only_reports_pending(self):
        """无批复：信封外请求 → awaiting 入队，输出 pending 清单 exit 0。"""
        with tempfile.TemporaryDirectory() as td:
            td_path = pathlib.Path(td)
            env_path = _write_json(td_path / "envelope.json", make_envelope())
            reqs = [make_request(request_id="r1", flags=["new_target"]),
                    make_request(request_id="r2", branch_id="br-b", flags=[])]
            req_path = _write_json(td_path / "requests.json", reqs)
            code, payload = self._run_cli("--envelope", str(env_path),
                                          "--requests", str(req_path))
            self.assertEqual(code, 0)
            self.assertEqual(payload["branches"]["br-a"]["status"], "awaiting_approval")
            self.assertEqual(payload["pending"][0]["request_id"], "r1")
            self.assertEqual(payload["branches"]["br-a"]["pending_request_id"], "r1")
            names = [e["event"] for e in payload["events"]]
            self.assertIn("approval.requested", names)
            self.assertIn("approval.auto_approved", names)   # r2 信封内零等待

    def test_full_flow_with_token_approval(self):
        """批复全链：issue 令牌 → CLI verify+consume → granted + 分支恢复。"""
        auth = make_authority()
        req = make_request(request_id="r1", flags=["new_target"])
        token = auth.issue(req, now=0.0)
        with tempfile.TemporaryDirectory() as td:
            td_path = pathlib.Path(td)
            env_path = _write_json(td_path / "envelope.json", make_envelope())
            req_path = _write_json(td_path / "requests.json", [req])
            ap_path = _write_json(td_path / "approvals.json",
                                  [{"request_id": "r1", "approver": "operator",
                                    "token": token}])
            code, payload = self._run_cli("--envelope", str(env_path),
                                          "--requests", str(req_path),
                                          "--approvals", str(ap_path))
            self.assertEqual(code, 0)
            self.assertEqual(payload["branches"]["br-a"]["status"], "active")
            names = [e["event"] for e in payload["events"]]
            self.assertEqual(names, ["approval.requested", "approval.granted"])

    def test_cli_exam_profile_third_party_exit_2(self):
        """exam profile 第三方协助 → denied fail-closed exit 2。"""
        with tempfile.TemporaryDirectory() as td:
            td_path = pathlib.Path(td)
            env_path = _write_json(td_path / "envelope.json", make_envelope())
            req_path = _write_json(td_path / "requests.json",
                                   [make_request(request_id="r1",
                                                 flags=["third_party_assistance"])])
            code, payload = self._run_cli("--envelope", str(env_path),
                                          "--requests", str(req_path),
                                          "--exam-profile")
            self.assertEqual(code, 2)
            self.assertEqual(payload["branches"]["br-a"]["status"], "stopped")
            self.assertEqual([e["event"] for e in payload["events"]], ["approval.denied"])

    def test_cli_forced_token_rejected_exit_2(self):
        """CLI 伪造令牌 → fail-closed exit 2 + denied 留痕。"""
        other = make_authority(key=b"\x09" * 32)
        forged = other.issue(make_request(request_id="r1"), now=0.0)
        with tempfile.TemporaryDirectory() as td:
            td_path = pathlib.Path(td)
            env_path = _write_json(td_path / "envelope.json", make_envelope())
            req_path = _write_json(td_path / "requests.json",
                                   [make_request(request_id="r1", flags=["new_target"])])
            ap_path = _write_json(td_path / "approvals.json",
                                  [{"request_id": "r1", "approver": "operator",
                                    "token": forged}])
            code, payload = self._run_cli("--envelope", str(env_path),
                                          "--requests", str(req_path),
                                          "--approvals", str(ap_path))
            self.assertEqual(code, 2)
            self.assertEqual(payload["ok"], False)


# ── 8. 既有行为零变化 ─────────────────────────────────────────────────────────

class TestNoBehaviorChange(unittest.TestCase):

    def test_run_static_playbook_untouched(self):
        """默认参数下 run_static_playbook 行为不变（审批面为独立增量，未接入默认链路）。"""
        playbook = yaml.safe_load(
            (REPO / "config" / "playbooks" / "ai300_recon.yaml").read_text(encoding="utf-8"))
        result = run_static_playbook(playbook=playbook,
                                     scope_path=str(REPO / "config" / "scope_keys.example.env"),
                                     target_ref="mock://ai300", intent="recon",
                                     dry_run=True)
        self.assertIn(result["status"], ("COMPLETED", "STOPPED", "BOUND_EXHAUSTED"))
        self.assertIsInstance(result["events"], list)
        self.assertNotIn("approval.", {e.get("event") for e in result["events"]})

    def test_execution_token_authority_untouched(self):
        """领单预裁决：ExecutionTokenAuthority 语义不改动（既有 validate/issue 接口原样）。"""
        auth = orchestrate.ExecutionTokenAuthority(ttl_seconds=60, max_steps=2)
        self.assertTrue(hasattr(auth, "validate_plan"))
        self.assertTrue(hasattr(auth, "try_issue"))
        bad = auth.validate_plan({"plan_id": "", "steps": []}, contracts=None,
                                 catalog={}, envelope=None)
        self.assertIn("plan_schema_invalid", bad)

    def test_no_new_glue_imports(self):
        """V1 边集不变：审批段仅 stdlib（hmac），无新增 glue 模块 import。"""
        source = (REPO / "glue" / "orchestrate.py").read_text(encoding="utf-8")
        for banned in ("from glue.scope", "import glue.scope", "from glue.evidence",
                       "import glue.evidence", "from glue.payloads", "import glue.payloads"):
            self.assertNotIn(banned, source)


if __name__ == "__main__":
    unittest.main()
