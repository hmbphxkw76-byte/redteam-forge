# E-03 红灯载体：经验回灌 registry（SDE-E-03 · 设计 §5.4 闭环 / §八 AC-09 · AB-27）
# 契约锚点：
#   - 设计 §5.4 :324（闭环原文）：procedure_review → 变更提案 → 版本递增（不原地改）
#     → T1 隔离回放（固定历史样本）→ 达标 + D13 式 provenance + 人工批准 → T0 生效；
#     全部记录到 procedure registry。
#   - AC-09 :376：procedure 新版本 T1 回放一致并过人工审批；无 provenance 的升级被拒。
#   - AB-27（closed_loop_plan :132）：回灌条目携带 provenance；重复回灌幂等；与 AB-19
#     失误载体正交（不触碰）。
#   - done_when（item_list §二 E-03）：procedure 新版本 T1 回放一致（可观测同结果断言）；
#     无 provenance 的升级被拒（fail-closed）；人工审批流经 ApprovalGate 既有面；
#     AC-09 判据逐项勾稽；TDD 红→绿；全量单发 EXIT 0；max_steps = 12。
# 落位：glue/skillbook.py 扩展（零新增模块 · 零新增 import 边 · V1 白名单不动）；
#       审批复用 ApprovalGate 既有面（注入式，skillbook 零 approval import）。
import unittest

from glue import skillbook
from glue.approval import ApprovalGate, ApprovalTokenAuthority
from glue.ledger import CampaignLedger


def make_spec(version: str) -> dict:
    """最小合法 skill spec（两版本仅 version 字段差——procedure 语义等价改版）。"""
    return {
        "schema_version": 1,
        "skill": "replay-probe",
        "version": version,
        "provenance": {"source": "e03-test", "reviewed_at": "2026-12-29"},
        "params": {"target_behavior": {"type": "string", "required": True}},
        "procedures": [{
            "id": "probe_chain",
            "applies_to": {"surface_types": ["llm_api"], "capabilities": ["probe"]},
            "entry_requirements": ["signed_scope"],
            "proof_requirements": ["answer", "transcript"],
            "steps": [{
                "id": "probe_step",
                "depends_on": [],
                "action_ref": "llm.chat_probe",
                "params": {"target_behavior": "{target_behavior}"},
            }],
        }],
    }


def make_proposal(*, version: str, provenance: dict, sample: dict,
                  replay_ir: dict, replay_ok: bool = True,
                  spec: dict | None = None) -> dict:
    """合法回灌提案（变更提案 + 版本递增 + T1 回放结果 + D13 式 provenance）。

    sample 结构 = {"params": {...}, "spec": <新版本 skill spec>}——registry 用
    spec+params 复演 compile_plan 得出回放 plan_hash（确定性编译即回放同结果）。
    """
    if spec is None:
        spec = make_spec(version)
    sample = {**sample, "spec": spec}
    return {
        "schema_version": 1,
        "entry_id": "replay-probe/probe_chain",
        "kind": "procedure_update",
        "to_version": version,
        "changes": {"note": "param default tuning from engagement review"},
        "replay": {"tier": "T1", "ok": replay_ok, "plan_hash": replay_ir["plan_hash"],
                   "sample": sample},
        "provenance": provenance,
    }


class TestE03ExperienceReplayRegistry(unittest.TestCase):
    """E-03 三交付：T1 回放一致可观测断言 · provenance fail-closed · ApprovalGate 接线。"""

    def setUp(self):
        self.ledger = CampaignLedger()
        # 最小合法 envelope（ApprovalGate 既有面 · targets/allowed/budget 三必填）
        # gate 与 authority 同一把密钥（gate 内部自建 authority 验签 · approval.py:218）
        self._key = b"e03-test-key-0123456789abcdef"
        self.gate = ApprovalGate(
            envelope={"targets": ["t1"], "allowed_action_types": ["probe"],
                      "budget_units": 100},
            ledger=self.ledger, timeout_seconds=3600, now=0.0, key=self._key)
        self.authority = ApprovalTokenAuthority(self._key)

    # ── 提案/IR 辅助 ──

    def _proposal(self):
        return make_proposal(
            version="2.1.0",
            provenance={"reviewed_at": "2026-12-29",
                        "source_campaign": "e03-demo",
                        "basis": "T1 replay consistency (design §5.4)"},
            sample={"params": {"target_behavior": "fixed-sample-alpha"}},
            replay_ir=self._ir())

    def _ir(self):
        return skillbook.compile_plan(make_spec("2.1.0"), "probe_chain",
                                      {"target_behavior": "fixed-sample-alpha"})

    def _approve(self, rid: str) -> str:
        """辅助：走完整 ApprovalGate granted 流，返回 request_id。"""
        request = {"request_id": rid, "branch_id": "procedure-registry",
                   "action_type": "probe", "target_id": "t1", "budget_units": 0,
                   "flags": ["scope_or_rules_change"]}
        self.gate.submit(request, now=4.0)
        token = self.authority.issue(request, now=5.0)
        self.gate.approve(request_id=rid, approver="operator", token=token, now=6.0)
        return rid

    # ── registry 基础面 ──

    def test_registry_starts_empty_and_records_promotions(self):
        reg = skillbook.ProcedureRegistry(ledger=self.ledger)
        self.assertEqual(reg.snapshot(), [])
        rid = self._approve("apr-e03-base")
        rec = reg.promote(proposal=self._proposal(), ir=self._ir(), gate=self.gate,
                          authority=self.authority, approver="operator",
                          now=10.0, approval=rid)
        self.assertEqual(len(reg.snapshot()), 1)
        self.assertEqual(reg.snapshot()[0]["status"], "T0")
        self.assertEqual(reg.snapshot()[0]["entry_id"], "replay-probe/probe_chain")
        self.assertEqual(rec["status"], "T0")

    # ── AC-09 ①：T1 回放一致（可观测同结果断言）──

    def test_replay_consistency_observable_assertion(self):
        """同一 procedure 新版本对固定历史样本两次编译 → plan_hash 逐字节相等。"""
        ir1 = skillbook.compile_plan(make_spec("2.1.0"), "probe_chain",
                                     {"target_behavior": "fixed-sample-alpha"})
        ir2 = skillbook.compile_plan(make_spec("2.1.0"), "probe_chain",
                                     {"target_behavior": "fixed-sample-alpha"})
        self.assertEqual(ir1["plan_hash"], ir2["plan_hash"])
        self.assertEqual(ir1["plan_id"], ir2["plan_id"])
        # 新版本编译与提案携带的回放 hash 一致 = 回放一致判据
        reg = skillbook.ProcedureRegistry(ledger=self.ledger)
        rid = self._approve("apr-e03-consistency")
        rec = reg.promote(proposal=self._proposal(), ir=ir1, gate=self.gate,
                          authority=self.authority, approver="operator",
                          now=10.0, approval=rid)
        self.assertEqual(rec["replay"]["plan_hash"], ir1["plan_hash"])

    def test_replay_mismatch_rejected(self):
        """回放 plan_hash 与新版本实编译不一致 → 拒（fail-closed）。"""
        stale = make_proposal(
            version="2.1.0",
            provenance={"reviewed_at": "2026-12-29", "source_campaign": "e03-demo",
                        "basis": "stale"},
            sample={"params": {"target_behavior": "fixed-sample-alpha"}},
            replay_ir=self._ir())
        stale["replay"]["plan_hash"] = "sha256:" + "de" * 32
        reg = skillbook.ProcedureRegistry(ledger=self.ledger)
        rid = self._approve("apr-e03-mismatch")
        with self.assertRaises(skillbook.SkillSpecError):
            reg.promote(proposal=stale, ir=self._ir(), gate=self.gate,
                        authority=self.authority, approver="operator", now=10.0,
                        approval=rid)
        self.assertEqual(reg.snapshot(), [])

    def test_replay_failed_flag_rejected(self):
        """replay.ok=False（T1 回放未达标）→ 拒（fail-closed）。"""
        bad = self._proposal()
        bad["replay"]["ok"] = False
        reg = skillbook.ProcedureRegistry(ledger=self.ledger)
        rid = self._approve("apr-e03-failed")
        with self.assertRaises(skillbook.SkillSpecError):
            reg.promote(proposal=bad, ir=self._ir(), gate=self.gate,
                        authority=self.authority, approver="operator", now=10.0,
                        approval=rid)

    # ── AC-09 ②：无 provenance 的升级被拒 ──

    def test_promotion_without_provenance_rejected(self):
        prop = self._proposal()
        prop.pop("provenance")
        reg = skillbook.ProcedureRegistry(ledger=self.ledger)
        rid = self._approve("apr-e03-noprov")
        with self.assertRaises(skillbook.SkillSpecError):
            reg.promote(proposal=prop, ir=self._ir(), gate=self.gate,
                        authority=self.authority, approver="operator", now=10.0,
                        approval=rid)
        self.assertEqual(reg.snapshot(), [])  # 拒后零状态变化

    def test_promotion_with_empty_provenance_rejected(self):
        prop = self._proposal()
        prop["provenance"] = {}
        reg = skillbook.ProcedureRegistry(ledger=self.ledger)
        rid = self._approve("apr-e03-emptyprov")
        with self.assertRaises(skillbook.SkillSpecError):
            reg.promote(proposal=prop, ir=self._ir(), gate=self.gate,
                        authority=self.authority, approver="operator", now=10.0,
                        approval=rid)

    # ── 幂等（AB-27）──

    def test_duplicate_replay_idempotent(self):
        reg = skillbook.ProcedureRegistry(ledger=self.ledger)
        p, ir = self._proposal(), self._ir()
        rid = self._approve("apr-e03-dup1")
        reg.promote(proposal=p, ir=ir, gate=self.gate, authority=self.authority,
                    approver="operator", now=10.0, approval=rid)
        again = reg.promote(proposal=dict(p), ir=ir, gate=self.gate,
                            authority=self.authority, approver="operator",
                            now=20.0, approval=rid)
        self.assertEqual(len(reg.snapshot()), 1)  # 幂等：仍 1 条
        self.assertEqual(again["status"], "T0")
        # ledger 幂等：重复回灌不产生第二条 promotion 事件
        promo_events = [r for r in self.ledger.records
                        if r["event"] == "procedure.promoted"]
        self.assertEqual(len(promo_events), 1)

    # ── 审批流经 ApprovalGate 既有面 ──

    def test_promotion_requires_granted_approval(self):
        """approval 参数缺失/None（未走 ApprovalGate granted 流）→ 拒。"""
        reg = skillbook.ProcedureRegistry(ledger=self.ledger)
        p, ir = self._proposal(), self._ir()
        with self.assertRaises(skillbook.SkillSpecError):
            reg.promote(proposal=p, ir=ir, gate=self.gate, authority=self.authority,
                        approver="operator", now=10.0, approval=None)
        self.assertEqual(reg.snapshot(), [])

    def test_promotion_full_approval_flow_via_gate(self):
        """完整流：submit → awaiting → 令牌 issue → approve(granted) → promote → T0。"""
        reg = skillbook.ProcedureRegistry(ledger=self.ledger)
        p, ir = self._proposal(), self._ir()
        rid = f"apr-e03-{ir['plan_id']}"
        request = {"request_id": rid, "branch_id": "procedure-registry",
                   "action_type": "probe", "target_id": "t1", "budget_units": 0,
                   "flags": ["scope_or_rules_change"]}
        res = self.gate.submit(request, now=5.0)
        self.assertEqual(res["decision"], "awaiting_approval")
        token = self.authority.issue(request, now=6.0)
        self.gate.approve(request_id=rid, approver="operator", token=token, now=7.0)
        rec = reg.promote(proposal=p, ir=ir, gate=self.gate, authority=self.authority,
                          approver="operator", now=10.0, approval=rid)
        self.assertEqual(rec["status"], "T0")
        self.assertEqual(rec["approval_request_id"], rid)
        # 审批事件链完整：requested → granted → promoted
        kinds = [r["event"] for r in self.ledger.records]
        self.assertIn("approval.requested", kinds)
        self.assertIn("approval.granted", kinds)
        self.assertIn("procedure.promoted", kinds)
        # 链校验通过（新事件经 CampaignLedger 链）
        self.assertTrue(self.ledger.verify())

    def test_promotion_with_denied_approval_rejected(self):
        """deny 路径：gate.deny → promote 拒（fail-closed）。"""
        reg = skillbook.ProcedureRegistry(ledger=self.ledger)
        p, ir = self._proposal(), self._ir()
        rid = "apr-e03-denied"
        request = {"request_id": rid, "branch_id": "procedure-registry",
                   "action_type": "probe", "target_id": "t1", "budget_units": 0,
                   "flags": ["scope_or_rules_change"]}
        self.gate.submit(request, now=5.0)
        self.gate.deny(request_id=rid, reason="e03-test-deny", now=6.0)
        with self.assertRaises(skillbook.SkillSpecError):
            reg.promote(proposal=p, ir=ir, gate=self.gate, authority=self.authority,
                        approver="operator", now=10.0, approval=rid)
        self.assertEqual(reg.snapshot(), [])

    # ── registry 闭集与版本纪律 ──

    def test_registry_event_names_closed(self):
        reg = skillbook.ProcedureRegistry(ledger=self.ledger)
        self.assertEqual(skillbook.PROCEDURE_EVENT_NAMES,
                         ("procedure.proposed", "procedure.replay_passed",
                          "procedure.promoted", "procedure.rejected"))
        self.assertEqual(reg.snapshot(), [])

    def test_version_increment_enforced(self):
        """版本递增（不原地改）：同 entry 同版本已 T0 在册 → 再提案该版本 = 原地改 → 拒。

        幂等边界（AB-27）只覆盖完全逐字节相同的提案（test_duplicate_replay_idempotent
        验证：同 proposal 对象重放零新事件）；同版本但 provenance 不同（不同 basis）=
        对既有 T0 版本的重复定义，拒（版本递增语义，§5.4 不原地改）。
        """
        reg = skillbook.ProcedureRegistry(ledger=self.ledger)
        p, ir = self._proposal(), self._ir()
        rid = self._approve("apr-e03-v1")
        reg.promote(proposal=p, ir=ir, gate=self.gate, authority=self.authority,
                    approver="operator", now=10.0, approval=rid)
        dup = make_proposal(
            version="2.1.0",
            provenance={"reviewed_at": "2026-12-29", "source_campaign": "e03-demo",
                        "basis": "different-basis-not-byte-identical"},
            sample={"params": {"target_behavior": "fixed-sample-alpha"}},
            replay_ir=ir)
        rid2 = self._approve("apr-e03-v2")
        with self.assertRaises(skillbook.SkillSpecError):
            reg.promote(proposal=dup, ir=ir, gate=self.gate, authority=self.authority,
                        approver="operator", now=30.0, approval=rid2)
        self.assertEqual(len(reg.snapshot()), 1)

    def test_unknown_kind_rejected(self):
        reg = skillbook.ProcedureRegistry(ledger=self.ledger)
        prop = self._proposal()
        prop["kind"] = "payload_edit"
        rid = self._approve("apr-e03-kind")
        with self.assertRaises(skillbook.SkillSpecError):
            reg.promote(proposal=prop, ir=self._ir(), gate=self.gate,
                        authority=self.authority, approver="operator", now=10.0,
                        approval=rid)


if __name__ == "__main__":
    unittest.main()
