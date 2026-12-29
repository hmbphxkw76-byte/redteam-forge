"""tests/test_human_governance.py — 人机协同审批治理载体（LLM-E-WP12-01）+ 动态预算/时间框
与并行安全调度/成本遥测载体（LLM-E-WP12-02）。

规格出处：plan §5.2.7 O-02（信封预授权最大化 + 非阻塞增量审批：待审批动作/分支挂起并记
awaiting_approval，同一战役其他已预授权分支继续执行与消耗预算；审批超时只停止该分支/动作
不终止战役）、§5.2.7 动态预算/时间框（阶段预留比例；进度领先追加探索；高价值/近失/已命中
分支自动加码 Exploit Lock-in；落后/诱饵/无进展分支止损并把预算再分配给高期望路径；所有
调整入账）、§5.2.7 并行安全边界（默认串行；只读/独立目标并行需 scope 允许 + 文件锁 + 预算
总闸，共享状态写入单写者；审批请求按影响/成功概率/成本排序以最快裁决）、§5.2.7 失败与
成本遥测（每动作记录耗时/请求数/token/检测信号/冷却/回退阶梯位置/校验结果）、§5.2.12
（R-06 诱饵止损预算回收 / R-07 证明锁定与机会利用）、§9.1 WP-12 行、§10.2.2（信封内审批
等待=0 / 其他分支推进 100%）、gate-AG3 §五.3（D 阶段延后工程项承接）；决策 83 分叉
（WP-12 链）、WP12-01 领单 R-01 预裁决 6 条（8f596c4）与 WP12-02 领单 R-01 预裁决 6 条
（d6d2a2c：零新增 glue 模块落位 / 阶段键封闭五值与总闸不变式 / TIMEBOX_EXHAUSTED 结构化
终态留证 / 加码止损再分配封闭 reason 与弹性池口径 / 并行四闸与无锁写拒 / 审批排序纯函数
与遥测封闭七字段 L0-L6 单源）。

覆盖：三态分类（auto_approved / awaiting_approval / denied）封闭枚举 + 信封内高频动作
审批等待=0 + 信封外十类挂起该分支且其他分支继续推进（drive_branches 非阻塞断言）+
审批令牌（HMAC-SHA256 签发/验证/过期/伪造/绑定篡改/重放 fail-closed）+ approval.* 事件
入账链完整 + 超时仅停该分支 + OSAI/考试 profile 第三方 100% 拒 + 越权批准 fail-closed +
动态预算（阶段预留数学/弹性池/加码/止损回收/再分配/总闸超限先入账再 raise）+ 时间框
（报告预留窗口/超限终止留证 TIMEBOX_EXHAUSTED）+ 并行安全调度（默认串行/四闸判定/越权
并行拒/锁冲突串行/共享状态单写者无锁写拒）+ 审批请求排序（影响/成功概率/成本确定性）+
失败与成本遥测（七字段封闭入账/聚合）+ 预算治理会话与 CLI budget-gate 真实 argv 子进程 +
既有 run_static_playbook 零行为变化。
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

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from glue import opsec, orchestrate  # noqa: E402
from glue.orchestrate import (  # noqa: E402
    ApprovalGate,
    ApprovalTokenAuthority,
    CampaignLedger,
    ContractError,
    run_static_playbook,
)

REPO = pathlib.Path(__file__).resolve().parents[2]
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
        # 子进程 env 免疫加固（F1 纵深防御 · 预确认记录①随单一并）：
        # 显式 pop scope 族变量，父进程污染不再继承（对齐 orchestrate.py:2565
        # approval-gate 读取口径——ACTIVE_KEY 只与 REDTEAM_APPROVAL_KEYS 配对，
        # 不读 REDTEAM_SCOPE_KEYS；两者一并摘除防语义串扰）。
        env.pop("ACTIVE_KEY", None)
        env.pop("REDTEAM_SCOPE_KEYS", None)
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


# ── 9. 动态预算/时间框契约静态（LLM-E-WP12-02 · plan §5.2.7/§5.2.12 R-06/R-07）──

class TestBudgetContractStatics(unittest.TestCase):

    def test_budget_stages_closed(self):
        """阶段键封闭五值 = §5.2.7 原文（侦察/立足点/内部/独立主机/报告）。"""
        self.assertEqual(orchestrate.BUDGET_STAGES,
                         ("recon", "foothold", "internal", "independent_host", "report"))

    def test_event_names_closed(self):
        """budget.*/timebox.*/parallel.*/action.telemetry 事件名封闭（所有调整入账）。

        budget.* 七事件封闭含 budget.proof_reserved（SDE-E-01 · 设计 §3.1 orchestrate 行
        「proof-first 与 proof reserve」；预确认⑥ 2026-12-28 集中拍板在案）。
        """
        self.assertEqual(orchestrate.BUDGET_EVENT_NAMES,
                         ("budget.stage_reserved", "budget.spend", "budget.escalated",
                          "budget.proof_reserved", "budget.stop_loss", "budget.reallocate",
                          "budget.exhausted"))
        self.assertEqual(orchestrate.TIMEBOX_EVENT_NAMES,
                         ("timebox.report_window", "timebox.exhausted"))
        self.assertEqual(orchestrate.PARALLEL_EVENT_NAMES,
                         ("parallel.decision", "parallel.lock_conflict",
                          "parallel.shared_state_write"))
        self.assertEqual(orchestrate.TELEMETRY_EVENT_NAMES, ("action.telemetry",))

    def test_reason_enums_closed(self):
        """Exploit Lock-in 加码三值（R-07）/ 止损两值（R-06）封闭。"""
        self.assertEqual(orchestrate.EXPLOIT_LOCK_IN_REASONS,
                         ("high_value", "near_miss", "verified_hit"))
        self.assertEqual(orchestrate.STOP_LOSS_REASONS,
                         ("decoy_suspected", "no_progress"))

    def test_ladder_positions_single_source(self):
        """遥测阶梯位置 L0–L6 与 opsec.LADDER_ORDER 单源（既有 orchestrate→opsec 白名单边）。"""
        self.assertEqual(orchestrate.LADDER_POSITIONS, tuple(opsec.LADDER_ORDER))
        self.assertEqual(orchestrate.LADDER_POSITIONS,
                         ("L0", "L1", "L2", "L3", "L4", "L5", "L6"))

    def test_verify_results_closed(self):
        """遥测校验结果封闭三值。"""
        self.assertEqual(orchestrate.VERIFY_RESULTS, ("pass", "fail", "not_run"))

    def test_timebox_state_terminal(self):
        """时间框超限结构化终态（与 BOUND_EXHAUSTED 同族、独立命名）。"""
        self.assertEqual(orchestrate.TIMEBOX_STATE, "TIMEBOX_EXHAUSTED")


# ── 10. 阶段预留与预算遵守（fail-closed）──────────────────────────────────────

def make_budget(**over):
    base = {"total_budget_units": 100, "stage_reserves": {"recon": 0.2, "report": 0.3}}
    base.update(over)
    return orchestrate.BudgetGovernor(**base)


class TestStageReserveAndSpend(unittest.TestCase):

    def test_stage_reservation_math_and_event(self):
        """阶段预留 = floor(total×ratio)，余数入弹性池；预留一次性入账。"""
        g = make_budget()
        self.assertEqual(g.stage_remaining("recon"), 20)    # floor(100×0.2)
        self.assertEqual(g.stage_remaining("report"), 30)   # floor(100×0.3)
        self.assertEqual(g.pool_remaining, 50)
        names = [r["event"] for r in g.ledger.records]
        self.assertEqual(names, ["budget.stage_reserved"])
        rec = g.ledger.records[0]
        self.assertEqual(rec["stages"], {"recon": 20, "report": 30})
        self.assertEqual(rec["pool_units"], 50)

    def test_spend_within_stage_and_event(self):
        g = make_budget()
        out = g.spend("br-a", "recon", 5)
        self.assertEqual(g.stage_remaining("recon"), 15)
        self.assertEqual(g.total_remaining, 95)
        names = [r["event"] for r in g.ledger.records]
        self.assertEqual(names, ["budget.stage_reserved", "budget.spend"])
        self.assertEqual(out["source"], "stage")
        self.assertEqual(out["branch_id"], "br-a")

    def test_spend_overflows_to_pool(self):
        """阶段预留耗尽后从弹性池续耗（进度领先追加探索 · 确定性扣减序）。"""
        g = make_budget(total_budget_units=100, stage_reserves={"recon": 0.2})
        g.spend("br-a", "recon", 15)         # 阶段余 5
        out = g.spend("br-a", "recon", 10)   # 5 阶段 + 5 池
        self.assertEqual(g.stage_remaining("recon"), 0)
        self.assertEqual(g.pool_remaining, 75)
        self.assertEqual(out["source"], "mixed")

    def test_escalate_draws_from_pool_and_spend_prefers_reserved(self):
        """Exploit Lock-in：加码来源 = 弹性池；该分支后续 spend 优先耗预留（R-07）。"""
        g = make_budget(total_budget_units=100, stage_reserves={"recon": 0.2})  # 池 80
        g.escalate("br-a", 10, "verified_hit")
        self.assertEqual(g.branch_reserved("br-a"), 10)
        self.assertEqual(g.pool_remaining, 70)
        out = g.spend("br-a", "recon", 12)   # 10 预留 + 2 阶段
        self.assertEqual(g.branch_reserved("br-a"), 0)
        self.assertEqual(g.stage_remaining("recon"), 18)   # 20 - 2
        self.assertEqual(out["source"], "mixed")

    def test_escalate_reason_closed_and_pool_insufficient(self):
        g = make_budget(total_budget_units=10, stage_reserves={})
        with self.assertRaises(ContractError):
            g.escalate("br-a", 5, "not_a_reason")
        before = len(g.ledger.records)
        with self.assertRaises(ContractError):
            g.escalate("br-a", 20, "verified_hit")     # 池 10 < 20
        names = [r["event"] for r in g.ledger.records[before:]]
        self.assertEqual(names, ["budget.exhausted"])  # 先入账再 raise（WP12-01 同构）

    def test_over_total_budget_fail_closed_with_event_before_raise(self):
        """预算遵守 100%：总闸超限先入账 budget.exhausted 留证再 fail-closed raise。"""
        g = make_budget(total_budget_units=10, stage_reserves={})
        before = len(g.ledger.records)
        with self.assertRaises(ContractError):
            g.spend("br-a", "recon", 11)
        names = [r["event"] for r in g.ledger.records[before:]]
        self.assertEqual(names, ["budget.exhausted"])
        self.assertEqual(g.ledger.records[-1]["requested_units"], 11)

    def test_stop_loss_reclaims_reserved_and_freezes_branch(self):
        """止损回收（R-06）：预留回池 + 分支冻结；双重止损拒。"""
        g = make_budget(total_budget_units=100, stage_reserves={"recon": 0.2})
        g.escalate("br-a", 10, "high_value")
        out = g.stop_loss("br-a", "decoy_suspected")
        self.assertEqual(out["reclaimed_units"], 10)
        self.assertEqual(g.pool_remaining, 80)      # 70（加码后）+ 10 回收
        self.assertEqual(g.branch_state("br-a"), "stopped")
        with self.assertRaises(ContractError):
            g.spend("br-a", "recon", 1)             # 止损分支冻结
        with self.assertRaises(ContractError):
            g.stop_loss("br-a", "no_progress")      # 双重止损拒

    def test_stop_loss_reason_closed(self):
        g = make_budget()
        with self.assertRaises(ContractError):
            g.stop_loss("br-a", "not_a_reason")

    def test_reallocate_between_active_branches(self):
        """再分配（§5.2.12 L5）：落后分支预留部分转移给高期望分支；理由留证强制。"""
        g = make_budget()
        g.escalate("br-a", 10, "near_miss")
        g.escalate("br-b", 8, "high_value")
        g.reallocate("br-a", "br-b", 4, reason="replan_window")
        self.assertEqual(g.branch_reserved("br-a"), 6)
        self.assertEqual(g.branch_reserved("br-b"), 12)
        with self.assertRaises(ContractError):
            g.reallocate("br-a", "br-b", 7, reason="replan_window")   # 剩余 6 < 7
        with self.assertRaises(ContractError):
            g.reallocate("ghost", "br-b", 1, reason="replan_window")  # 未知分支
        with self.assertRaises(ContractError):
            g.reallocate("br-a", "br-b", 1, reason="")                # 理由留证强制

    def test_reallocate_after_stop_loss_rejected(self):
        """止损回收后预留为 0：不可再从已停分支转移（回收已入池）。"""
        g = make_budget()
        g.escalate("br-a", 10, "high_value")
        g.stop_loss("br-a", "decoy_suspected")
        with self.assertRaises(ContractError):
            g.reallocate("br-a", "br-b", 1, reason="replan_window")

    def test_input_validation_fail_closed(self):
        g = make_budget()
        with self.assertRaises(ContractError):
            g.spend("br-a", "unknown_stage", 1)
        with self.assertRaises(ContractError):
            g.spend("br-a", "recon", 0)
        with self.assertRaises(ContractError):
            g.spend("br-a", "recon", True)      # bool 拒
        with self.assertRaises(ContractError):
            g.spend("", "recon", 1)

    def test_reserve_config_validation(self):
        with self.assertRaises(ContractError):
            make_budget(stage_reserves={"nope": 0.1})                 # 未知阶段
        with self.assertRaises(ContractError):
            make_budget(stage_reserves={"recon": 0.6, "report": 0.7})  # 合计 > 1
        with self.assertRaises(ContractError):
            make_budget(stage_reserves={"recon": 1.2})
        with self.assertRaises(ContractError):
            make_budget(stage_reserves={"recon": -0.1})
        with self.assertRaises(ContractError):
            make_budget(total_budget_units=0)

    def test_total_invariant_after_mixed_ops(self):
        """总闸不变式：Σstage 剩余 + 池 + 分支预留 ≡ total − 已消耗（全程守恒）。"""
        g = make_budget(total_budget_units=120,
                        stage_reserves={"recon": 0.25, "report": 0.5})
        g.spend("br-a", "recon", 7)                          # 消耗 7
        g.escalate("br-b", 9, "verified_hit")                # 池→预留（守恒不变）
        g.reallocate("br-b", "br-a", 3, reason="replan_window")  # 预留转移（守恒不变）
        g.spend("br-a", "report", 11)                        # 消耗 11
        g.stop_loss("br-b", "decoy_suspected")               # 预留回池（守恒不变）
        expected = 120 - 7 - 11                              # 仅 spend 减少总量
        total = sum(g.stage_remaining(s) for s in orchestrate.BUDGET_STAGES) \
            + g.pool_remaining + g.branch_reserved("br-a") + g.branch_reserved("br-b")
        self.assertEqual(total, expected)


# ── 11. 时间框（超限终止留证 + 报告预留窗口）──────────────────────────────────

class TestTimeboxGovernor(unittest.TestCase):

    def _tb(self, *, timebox_seconds=1000, report_reserve_ratio=0.2, ledger=None):
        return orchestrate.TimeboxGovernor(
            timebox_seconds=timebox_seconds, report_reserve_ratio=report_reserve_ratio,
            ledger=ledger if ledger is not None else CampaignLedger())

    def test_window_math_and_running_state(self):
        tb = self._tb()
        self.assertEqual(tb.report_window_start, 800.0)   # 1000×(1-0.2)
        self.assertEqual(tb.deadline, 1000.0)
        self.assertEqual(tb.check(100.0)["state"], "running")
        self.assertEqual([r["event"] for r in tb.ledger.records], [])

    def test_report_window_enter_event_once(self):
        ledger = CampaignLedger()
        tb = self._tb(ledger=ledger)
        self.assertEqual(tb.check(800.0)["state"], "report_window")   # 边界 <=
        tb.check(850.0)
        tb.check(900.0)
        names = [r["event"] for r in ledger.records]
        self.assertEqual(names, ["timebox.report_window"])            # 仅入账一次

    def test_exhausted_terminal_and_evidence(self):
        """超限终止留证：timebox.exhausted 恰一次入账（overflow/deadline 在册）；幂等。"""
        ledger = CampaignLedger()
        tb = self._tb(ledger=ledger)
        out = tb.check(1050.0)     # 恰好与越过 deadline 均判超时（<= 边界 · 审批超时同构）
        self.assertEqual(out["state"], "TIMEBOX_EXHAUSTED")
        self.assertEqual(out["overflow_seconds"], 50.0)
        again = tb.check(1200.0)
        self.assertEqual(again["state"], "TIMEBOX_EXHAUSTED")          # 幂等不留证
        names = [r["event"] for r in ledger.records]
        self.assertEqual(names, ["timebox.exhausted"])
        rec = ledger.records[-1]
        self.assertEqual(rec["deadline"], 1000.0)
        self.assertEqual(rec["overflow_seconds"], 50.0)

    def test_report_window_blocks_exploration_only(self):
        """报告预留窗口：探索类 spend 停止（非 report 阶段拒）；报告收口放行。"""
        tb = self._tb()
        tb.check(850.0)
        tb.assert_action_allowed(850.0, stage="report")
        with self.assertRaises(ContractError):
            tb.assert_action_allowed(850.0, stage="recon")
        with self.assertRaises(ContractError):
            tb.assert_action_allowed(850.0, stage="internal")

    def test_exhausted_blocks_everything(self):
        """时间框越界 fail-closed：终态后任何阶段动作全拒。"""
        tb = self._tb(timebox_seconds=100, report_reserve_ratio=0.0)
        tb.check(100.0)
        with self.assertRaises(ContractError):
            tb.assert_action_allowed(101.0, stage="report")
        with self.assertRaises(ContractError):
            tb.assert_action_allowed(101.0, stage="recon")

    def test_ratio_zero_no_report_window(self):
        tb = self._tb(timebox_seconds=100, report_reserve_ratio=0.0)
        self.assertIsNone(tb.report_window_start)
        self.assertEqual(tb.check(99.0)["state"], "running")

    def test_config_validation(self):
        with self.assertRaises(ContractError):
            self._tb(timebox_seconds=0)
        with self.assertRaises(ContractError):
            self._tb(report_reserve_ratio=1.0)
        with self.assertRaises(ContractError):
            self._tb(report_reserve_ratio=-0.1)


# ── 12. 并行安全调度（默认串行 · 四闸 · 单写者）────────────────────────────────

class TestParallelSafetyScheduler(unittest.TestCase):

    def _sched(self, ledger=None):
        return orchestrate.ParallelSafetyScheduler(
            ledger=ledger if ledger is not None else CampaignLedger())

    def test_default_serial_when_scope_disallows(self):
        """默认串行：scope 未明确允许 → 全串行（§5.2.7 并行安全边界）。"""
        s = self._sched()
        out = s.decide([{"branch_id": "br-a", "targets": ["t-1"]}],
                       scope_allows_parallel=False, remaining_budget_units=100)
        self.assertEqual(out["mode"], "serial")
        self.assertEqual(out["reasons"]["br-a"], "scope_disallows_parallel")

    def test_unauthorized_parallel_demand_fail_closed(self):
        """越权并行 100% 拦：显式要求并行而任一闸不满足 → fail-closed raise。"""
        s = self._sched()
        with self.assertRaises(ContractError):
            s.decide([{"branch_id": "br-a", "targets": ["t-1"]}],
                     scope_allows_parallel=False, remaining_budget_units=100,
                     require_parallel=True)

    def test_parallel_admitted_when_all_four_gates_pass(self):
        """四闸同时满足（scope+独立目标+文件锁+总预算闸）才并行。"""
        ledger = CampaignLedger()
        s = self._sched(ledger)
        s.acquire_lock("br-a", "lock-a")
        s.acquire_lock("br-b", "lock-b")
        out = s.decide([{"branch_id": "br-a", "targets": ["t-1"]},
                        {"branch_id": "br-b", "targets": ["t-2"]}],
                       scope_allows_parallel=True, remaining_budget_units=10)
        self.assertEqual(out["mode"], "parallel")
        self.assertEqual(out["parallel_branch_ids"], ["br-a", "br-b"])
        names = [r["event"] for r in ledger.records]
        self.assertEqual(names, ["parallel.decision"])

    def test_target_overlap_conflict_serializes(self):
        """目标重叠冲突 → 冲突分支串行、独立分支仍并行（冲突即串行/挂起）。"""
        s = self._sched()
        s.acquire_lock("br-a", "lock-a")
        s.acquire_lock("br-b", "lock-b")
        s.acquire_lock("br-c", "lock-c")
        out = s.decide([{"branch_id": "br-a", "targets": ["t-1"]},
                        {"branch_id": "br-b", "targets": ["t-1"]},
                        {"branch_id": "br-c", "targets": ["t-2"]}],
                       scope_allows_parallel=True, remaining_budget_units=10)
        self.assertEqual(out["parallel_branch_ids"], ["br-a", "br-c"])
        self.assertEqual(out["serial_queue"], ["br-b"])
        self.assertEqual(out["reasons"]["br-b"], "target_overlap")

    def test_missing_lock_serializes(self):
        s = self._sched()
        s.acquire_lock("br-a", "lock-a")
        out = s.decide([{"branch_id": "br-a", "targets": ["t-1"]},
                        {"branch_id": "br-b", "targets": ["t-2"]}],
                       scope_allows_parallel=True, remaining_budget_units=10)
        self.assertEqual(out["parallel_branch_ids"], ["br-a"])
        self.assertEqual(out["reasons"]["br-b"], "file_lock_missing")

    def test_budget_gate_serializes_overflow_branch(self):
        """总预算闸：并行分支各需 ≥1 单位余量；不足者串行。"""
        s = self._sched()
        s.acquire_lock("br-a", "lock-a")
        s.acquire_lock("br-b", "lock-b")
        out = s.decide([{"branch_id": "br-a", "targets": ["t-1"]},
                        {"branch_id": "br-b", "targets": ["t-2"]}],
                       scope_allows_parallel=True, remaining_budget_units=1)
        self.assertEqual(out["parallel_branch_ids"], ["br-a"])
        self.assertEqual(out["reasons"]["br-b"], "budget_gate_insufficient")

    def test_lock_conflict_event_and_retry(self):
        """文件锁：冲突返回 False + parallel.lock_conflict 入账；释放后可重取。"""
        ledger = CampaignLedger()
        s = self._sched(ledger)
        self.assertTrue(s.acquire_lock("br-a", "shared"))
        self.assertFalse(s.acquire_lock("br-b", "shared"))   # 冲突
        names = [r["event"] for r in ledger.records]
        self.assertEqual(names, ["parallel.lock_conflict"])
        s.release_lock("br-a", "shared")
        self.assertTrue(s.acquire_lock("br-b", "shared"))
        with self.assertRaises(ContractError):
            s.release_lock("br-b", "never_held")

    def test_shared_state_single_writer(self):
        """共享状态写入单写者：无锁写 fail-closed 拒；持锁者写入入账。"""
        ledger = CampaignLedger()
        s = self._sched(ledger)
        with self.assertRaises(ContractError):
            s.write_shared_state("campaign_state", branch_id="br-a")   # 无锁写拒
        s.acquire_lock("br-a", "campaign_state")
        out = s.write_shared_state("campaign_state", branch_id="br-a")
        self.assertEqual(out["writer"], "br-a")
        with self.assertRaises(ContractError):
            s.write_shared_state("campaign_state", branch_id="br-b")   # 非持锁者拒
        names = [r["event"] for r in ledger.records]
        self.assertEqual(names, ["parallel.shared_state_write"])

    def test_decide_input_validation(self):
        s = self._sched()
        with self.assertRaises(ContractError):
            s.decide([], scope_allows_parallel=True, remaining_budget_units=10)
        with self.assertRaises(ContractError):
            s.decide([{"branch_id": "br-a"}], scope_allows_parallel=True,
                     remaining_budget_units=10)                        # 缺 targets
        with self.assertRaises(ContractError):
            s.decide([{"branch_id": "br-a", "targets": []}],
                     scope_allows_parallel=True, remaining_budget_units=10)
        with self.assertRaises(ContractError):
            s.decide([{"branch_id": "br-a", "targets": ["t-1"]},
                      {"branch_id": "br-a", "targets": ["t-2"]}],
                     scope_allows_parallel=True, remaining_budget_units=10)


# ── 13. 审批请求排序（影响/成功概率/成本 · 最快裁决）──────────────────────────

class TestApprovalRanking(unittest.TestCase):

    def _w(self, impact, prob, cost):
        return {"impact": impact, "success_probability": prob, "cost": cost}

    def test_impact_descending(self):
        pending = [{"request_id": "r1"}, {"request_id": "r2"}]
        weights = {"r1": self._w(0.5, 0.9, 1), "r2": self._w(0.9, 0.1, 1)}
        self.assertEqual(orchestrate.rank_approval_requests(pending, weights),
                         ["r2", "r1"])

    def test_success_probability_descending(self):
        pending = [{"request_id": "r1"}, {"request_id": "r2"}]
        weights = {"r1": self._w(0.5, 0.6, 1), "r2": self._w(0.5, 0.8, 1)}
        self.assertEqual(orchestrate.rank_approval_requests(pending, weights),
                         ["r2", "r1"])

    def test_cost_ascending(self):
        pending = [{"request_id": "r1"}, {"request_id": "r2"}]
        weights = {"r1": self._w(0.5, 0.5, 5), "r2": self._w(0.5, 0.5, 2)}
        self.assertEqual(orchestrate.rank_approval_requests(pending, weights),
                         ["r2", "r1"])

    def test_full_tie_request_id_ascending(self):
        pending = [{"request_id": "r-b"}, {"request_id": "r-a"}]
        weights = {"r-a": self._w(0.5, 0.5, 1), "r-b": self._w(0.5, 0.5, 1)}
        self.assertEqual(orchestrate.rank_approval_requests(pending, weights),
                         ["r-a", "r-b"])

    def test_missing_weight_fail_closed(self):
        pending = [{"request_id": "r1"}, {"request_id": "r2"}]
        weights = {"r1": self._w(0.5, 0.5, 1)}
        with self.assertRaises(ContractError):
            orchestrate.rank_approval_requests(pending, weights)

    def test_weight_schema_fail_closed(self):
        pending = [{"request_id": "r1"}]
        with self.assertRaises(ContractError):
            orchestrate.rank_approval_requests(pending, {"r1": {"impact": 0.5}})
        with self.assertRaises(ContractError):
            orchestrate.rank_approval_requests(
                pending, {"r1": {"impact": -1, "success_probability": 0.5, "cost": 1}})
        with self.assertRaises(ContractError):
            orchestrate.rank_approval_requests(
                pending, {"r1": {"impact": True, "success_probability": 0.5, "cost": 1}})

    def test_gate_pending_detail_ranking(self):
        """与 ApprovalGate.pending_detail() 集成：挂起队列按权重排序（既有语义零改动）。"""
        gate = make_gate()
        gate.submit(make_request(request_id="r-low", flags=["new_target"]))
        gate.submit(make_request(request_id="r-high", branch_id="br-b",
                                 flags=["new_target"]))
        pending = gate.pending_detail()
        weights = {"r-low": self._w(0.2, 0.5, 1), "r-high": self._w(0.8, 0.5, 1)}
        self.assertEqual(orchestrate.rank_approval_requests(pending, weights),
                         ["r-high", "r-low"])
        self.assertEqual(gate.pending_requests, ["r-low", "r-high"])  # 既有队列顺序不变


# ── 14. 失败与成本遥测（七字段封闭入账）───────────────────────────────────────

class TestActionTelemetry(unittest.TestCase):

    def _fields(self, **over):
        base = {"action_id": "act-1", "branch_id": "br-a", "duration_seconds": 1.5,
                "requests": 2, "tokens": 300, "detection_signals": 0,
                "cooldown_seconds": 0.0, "ladder_position": "L0",
                "verify_result": "pass"}
        base.update(over)
        return base

    def test_record_event_and_fields(self):
        ledger = CampaignLedger()
        t = orchestrate.ActionTelemetry(ledger=ledger)
        out = t.record(self._fields())
        self.assertEqual(out["event"], "action.telemetry")
        self.assertEqual(out["tokens"], 300)
        names = [r["event"] for r in ledger.records]
        self.assertEqual(names, ["action.telemetry"])

    def test_all_ladder_positions_accepted(self):
        t = orchestrate.ActionTelemetry()
        for pos in orchestrate.LADDER_POSITIONS:
            t.record(self._fields(action_id=f"act-{pos}", ladder_position=pos))
        self.assertEqual(t.summary()["actions"], len(orchestrate.LADDER_POSITIONS))

    def test_summary_aggregates(self):
        t = orchestrate.ActionTelemetry()
        t.record(self._fields(action_id="a1", duration_seconds=1.0, tokens=100,
                              requests=1, detection_signals=0, cooldown_seconds=0.0,
                              ladder_position="L1", verify_result="pass"))
        t.record(self._fields(action_id="a2", duration_seconds=2.0, tokens=200,
                              requests=3, detection_signals=1, cooldown_seconds=30.0,
                              ladder_position="L2", verify_result="fail"))
        summary = t.summary()
        self.assertEqual(summary["actions"], 2)
        self.assertEqual(summary["duration_seconds"], 3.0)
        self.assertEqual(summary["tokens"], 300)
        self.assertEqual(summary["requests"], 4)
        self.assertEqual(summary["detection_signals"], 1)
        self.assertEqual(summary["cooldown_seconds"], 30.0)
        self.assertEqual(summary["verify"], {"pass": 1, "fail": 1, "not_run": 0})
        self.assertEqual(summary["ladder_positions"], {"L1": 1, "L2": 1})

    def test_negative_fail_closed(self):
        t = orchestrate.ActionTelemetry()
        with self.assertRaises(ContractError):
            t.record(self._fields(duration_seconds=-1.0))
        with self.assertRaises(ContractError):
            t.record(self._fields(tokens=-5))
        with self.assertRaises(ContractError):
            t.record(self._fields(requests=True))            # bool 拒
        with self.assertRaises(ContractError):
            t.record(self._fields(ladder_position="L7"))     # 越界阶梯
        with self.assertRaises(ContractError):
            t.record(self._fields(verify_result="maybe"))    # 封闭外校验结果
        with self.assertRaises(ContractError):
            t.record({"action_id": "a", "branch_id": "b"})   # 缺字段拒


# ── 15. 预算治理会话（ops 封闭编排 + 报告窗/终态/并行集成）────────────────────

class TestBudgetGovernanceSession(unittest.TestCase):

    def test_happy_path_full_ledger(self):
        ops = [
            {"op": "spend", "branch_id": "br-a", "stage": "recon", "units": 5},
            {"op": "escalate", "branch_id": "br-a", "units": 10, "reason": "verified_hit"},
            {"op": "telemetry", "branch_id": "br-a", "action_id": "a1",
             "duration_seconds": 1.0, "requests": 1, "tokens": 100,
             "detection_signals": 0, "cooldown_seconds": 0.0,
             "ladder_position": "L0", "verify_result": "pass"},
        ]
        out = orchestrate.run_budget_governance_session(
            total_budget_units=100, stage_reserves={"recon": 0.2}, ops=ops)
        self.assertTrue(out["ok"])
        self.assertEqual(out["state"], "running")
        names = [e["event"] for e in out["events"]]
        self.assertEqual(names, ["budget.stage_reserved", "budget.spend",
                                 "budget.escalated", "action.telemetry"])
        self.assertEqual(out["telemetry"]["actions"], 1)

    def test_stop_loss_and_reallocate_ops(self):
        ops = [
            {"op": "escalate", "branch_id": "br-a", "units": 10, "reason": "high_value"},
            {"op": "stop_loss", "branch_id": "br-a", "reason": "decoy_suspected"},
            {"op": "escalate", "branch_id": "br-b", "units": 4, "reason": "near_miss"},
        ]
        out = orchestrate.run_budget_governance_session(
            total_budget_units=50, stage_reserves={}, ops=ops)
        self.assertTrue(out["ok"])
        self.assertEqual(out["budget"]["branches"]["br-a"]["state"], "stopped")
        self.assertEqual(out["budget"]["branches"]["br-b"]["reserved"], 4)

    def test_timebox_exhaustion_stops_session_with_evidence(self):
        """时间框超限：终态 TIMEBOX_EXHAUSTED + 留证事件；后续 op 不执行（100% 拦）。"""
        ops = [
            {"op": "spend", "branch_id": "br-a", "stage": "recon", "units": 1, "at": 10.0},
            {"op": "spend", "branch_id": "br-a", "stage": "recon", "units": 1,
             "at": 1000.0},
        ]
        out = orchestrate.run_budget_governance_session(
            total_budget_units=100, stage_reserves={"recon": 0.2}, ops=ops,
            timebox_seconds=1000, report_reserve_ratio=0.0)
        self.assertFalse(out["ok"])
        self.assertEqual(out["state"], "TIMEBOX_EXHAUSTED")
        names = [e["event"] for e in out["events"]]
        self.assertEqual(names, ["budget.stage_reserved", "budget.spend",
                                 "timebox.exhausted"])
        self.assertEqual(out["timebox"]["overflow_seconds"], 0.0)

    def test_report_window_blocks_exploration_spend(self):
        ops = [{"op": "spend", "branch_id": "br-a", "stage": "recon", "units": 1,
                "at": 850.0}]
        with self.assertRaises(ContractError):
            orchestrate.run_budget_governance_session(
                total_budget_units=100, stage_reserves={"recon": 0.2}, ops=ops,
                timebox_seconds=1000, report_reserve_ratio=0.2)

    def test_report_window_allows_report_stage_and_escalate(self):
        """报告预留窗口：report 阶段 spend 与 Exploit Lock-in 加码放行。"""
        ops = [
            {"op": "spend", "branch_id": "br-a", "stage": "report", "units": 2,
             "at": 850.0},
            {"op": "escalate", "branch_id": "br-a", "units": 5,
             "reason": "verified_hit", "at": 860.0},
        ]
        out = orchestrate.run_budget_governance_session(
            total_budget_units=100, stage_reserves={"recon": 0.2}, ops=ops,
            timebox_seconds=1000, report_reserve_ratio=0.2)
        self.assertTrue(out["ok"])
        self.assertEqual(out["state"], "report_window")

    def test_parallel_block_in_session(self):
        """并行块：锁资源名 = 共享状态名（单写者）；四闸过 → 并行 + 写入入账。"""
        parallel = {"branches": [
            {"branch_id": "br-a", "targets": ["t-1"], "locks": ["campaign_state"]},
            {"branch_id": "br-b", "targets": ["t-2"], "locks": ["lock-b"]},
        ], "shared_state_writes": [
            {"state": "campaign_state", "branch_id": "br-a"},
        ]}
        out = orchestrate.run_budget_governance_session(
            total_budget_units=100, stage_reserves={}, ops=[],
            parallel=parallel, scope_allows_parallel=True)
        self.assertTrue(out["ok"])
        self.assertEqual(out["parallel"]["decision"]["mode"], "parallel")
        self.assertEqual(out["parallel"]["writes"][0]["writer"], "br-a")

    def test_unauthorized_parallel_in_session_fail_closed(self):
        parallel = {"branches": [{"branch_id": "br-a", "targets": ["t-1"],
                                  "locks": ["lock-a"]}]}
        with self.assertRaises(ContractError):
            orchestrate.run_budget_governance_session(
                total_budget_units=100, stage_reserves={}, ops=[],
                parallel=parallel, scope_allows_parallel=False,
                require_parallel=True)

    def test_shared_state_write_without_lock_in_session(self):
        parallel = {"branches": [{"branch_id": "br-a", "targets": ["t-1"],
                                  "locks": []}],
                    "shared_state_writes": [{"state": "s", "branch_id": "br-a"}]}
        with self.assertRaises(ContractError):
            orchestrate.run_budget_governance_session(
                total_budget_units=100, stage_reserves={}, ops=[],
                parallel=parallel, scope_allows_parallel=True)

    def test_op_schema_fail_closed(self):
        with self.assertRaises(ContractError):
            orchestrate.run_budget_governance_session(
                total_budget_units=100, stage_reserves={},
                ops=[{"op": "nuke"}])                              # 未知 op
        with self.assertRaises(ContractError):
            orchestrate.run_budget_governance_session(
                total_budget_units=100, stage_reserves={},
                ops=[{"op": "spend", "branch_id": "br-a", "stage": "recon",
                      "units": 1, "sneaky": 1}])                   # 未知键
        with self.assertRaises(ContractError):
            orchestrate.run_budget_governance_session(
                total_budget_units=100, stage_reserves={"nope": 0.5}, ops=[])


# ── 16. CLI budget-gate（真实 argv 子进程）────────────────────────────────────

class TestCliBudgetGate(unittest.TestCase):

    def _run_cli(self, *cli_args):
        env = dict(os.environ)
        env["PYTHONPATH"] = str(REPO)
        proc = subprocess.run(
            [sys.executable, str(REPO / "glue" / "orchestrate.py"),
             "budget-gate", *cli_args],
            capture_output=True, text=True, env=env, timeout=120)
        payload = json.loads(proc.stdout) if proc.stdout.strip() else None
        return proc.returncode, payload

    def test_happy_path_exit_0(self):
        ops = [{"op": "spend", "branch_id": "br-a", "stage": "recon", "units": 5},
               {"op": "escalate", "branch_id": "br-a", "units": 6,
                "reason": "verified_hit"}]
        code, payload = self._run_cli("--total-budget-units", "100",
                                      "--stage-reserves", json.dumps({"recon": 0.2}),
                                      "--ops", json.dumps(ops))
        self.assertEqual(code, 0)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["budget"]["branches"]["br-a"]["reserved"], 6)

    def test_over_budget_exit_2(self):
        ops = [{"op": "spend", "branch_id": "br-a", "stage": "recon", "units": 101}]
        code, payload = self._run_cli("--total-budget-units", "100",
                                      "--stage-reserves", json.dumps({}),
                                      "--ops", json.dumps(ops))
        self.assertEqual(code, 2)
        self.assertFalse(payload["ok"])

    def test_timebox_exhausted_exit_3(self):
        ops = [{"op": "spend", "branch_id": "br-a", "stage": "recon", "units": 1,
                "at": 1000.0}]
        code, payload = self._run_cli("--total-budget-units", "100",
                                      "--stage-reserves", json.dumps({"recon": 0.2}),
                                      "--ops", json.dumps(ops),
                                      "--timebox-seconds", "1000")
        self.assertEqual(code, 3)
        self.assertFalse(payload["ok"])
        self.assertEqual(payload["state"], "TIMEBOX_EXHAUSTED")

    def test_unauthorized_parallel_exit_2(self):
        parallel = {"branches": [{"branch_id": "br-a", "targets": ["t-1"],
                                  "locks": ["lock-a"]}]}
        code, payload = self._run_cli("--total-budget-units", "100",
                                      "--stage-reserves", json.dumps({}),
                                      "--ops", json.dumps([]),
                                      "--parallel", json.dumps(parallel),
                                      "--require-parallel")
        self.assertEqual(code, 2)
        self.assertFalse(payload["ok"])


if __name__ == "__main__":
    unittest.main()
