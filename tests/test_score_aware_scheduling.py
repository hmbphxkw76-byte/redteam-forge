"""tests/test_score_aware_scheduling.py — 评分感知调度 + proof reserve/诱饵止损载体
（SDE-E-01 · 设计 §五 5.2 / §六 orchestrate.py 行 / §九 E-01）。

规格出处（只引用不复述）：设计 §5.2 调度策略原文 `priority_score = weight × confidence
(verifier/harness prior) ÷ expected_cost`（进展事件刷新 confidence；候选为空或预算富余
触发复核；一切 path_op 提议仍受既有 PolicyGate / T0-T1-T2 / 信封令牌约束；不引入模型直接
改状态）；§3.1 orchestrate.py（扩展）行职责「评分/时间感知优先队列；proof-first 与 proof
reserve；诱饵止损」+ 兼容策略「不改旧 playbook 执行语义」；§5.2.7 动态预算三层守恒
（Σstage + 池 + Σ分支预留 ≡ total）与 budget.* 事件封闭；item_list_and_tickets.md E-01 行
done_when（评分感知调度可运行（按分值优先级重排节点）；proof reserve 语义在册（预算预留）；
诱饵止损触发 fail-closed（止损后零后续动作）；旧 playbook/attack_path 语义零回归；新事件经
CampaignLedger 链校验；TDD 红→绿；全量单发 EXIT 0）；预确认⑥ + Q10（AB-01 后叠加，
2026-12-28 集中拍板在案）。

落位（零新增 glue 模块 · V1 边集不变）：ScoreAwareScheduler / SCORE_REFRESH_DELTAS /
apply_decoy_stop_loss / assert_no_stopped_branch_action 落 glue/orchestrate.py（C2 执行核）；
reserve_proof 方法 + budget.proof_reserved 事件 + reserve_proof 会话算子落
glue/budget_governance.py（C3 单一出处，orchestrate re-export 门面自动承载）。

运行：.venvs/pyrit 解释器 -m unittest discover -s tests -p "test_score_aware_scheduling.py" -v。
"""

import pathlib
import sys
import unittest

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from glue import orchestrate  # noqa: E402
from glue.ledger import CampaignLedger, ContractError  # noqa: E402


def make_budget(**over):
    base = {"total_budget_units": 100, "stage_reserves": {"recon": 0.2}}
    base.update(over)
    return orchestrate.BudgetGovernor(**base)


def make_scheduler():
    """三候选确定性样例：n-low=0.1 < n-mid=0.5 < n-high=1.2（公式手工演算值）。"""
    return orchestrate.ScoreAwareScheduler([
        {"node_id": "n-low", "weight": 5, "confidence": 0.2, "expected_cost": 10},
        {"node_id": "n-mid", "weight": 10, "confidence": 0.5, "expected_cost": 10},
        {"node_id": "n-high", "weight": 15, "confidence": 0.8, "expected_cost": 10},
    ])


# ── 1. 评分感知调度（设计 §5.2 公式 + 进展刷新 + 确定性重排）──────────────────

class TestScoreAwareScheduler(unittest.TestCase):

    def test_priority_score_formula_exact(self):
        """公式逐字：weight × confidence ÷ expected_cost（15×0.5÷10 = 0.75 精确）。"""
        self.assertEqual(
            orchestrate.ScoreAwareScheduler.priority_score(15, 0.5, 10), 0.75)
        self.assertEqual(
            orchestrate.ScoreAwareScheduler.priority_score(10, 0.8, 5), 1.6)

    def test_ranked_by_score_descending(self):
        """按分值优先级排序（重排节点）：1.2 > 0.5 > 0.1。"""
        ranked = make_scheduler().ranked()
        self.assertEqual([nid for nid, _ in ranked],
                         ["n-high", "n-mid", "n-low"])
        self.assertEqual(ranked[0][1], 1.2)
        self.assertEqual(ranked[2][1], 0.1)

    def test_tie_breaks_deterministic_by_node_id(self):
        """同分节点按 node_id 字典序（确定性 · 无随机源）。"""
        s = orchestrate.ScoreAwareScheduler([
            {"node_id": "n-b", "weight": 5, "confidence": 1.0, "expected_cost": 10},
            {"node_id": "n-a", "weight": 10, "confidence": 0.5, "expected_cost": 10},
        ])
        self.assertEqual([nid for nid, _ in s.ranked()], ["n-a", "n-b"])
        self.assertEqual(s.ranked()[0][1], 0.5)

    def test_progress_refresh_flips_order(self):
        """进展事件刷新 confidence → 重排翻转：B(2.0) 先 → A(2.7) 反超 B(1.5)。"""
        s = orchestrate.ScoreAwareScheduler([
            {"node_id": "n-a", "weight": 15, "confidence": 0.6, "expected_cost": 5},
            {"node_id": "n-b", "weight": 10, "confidence": 0.4, "expected_cost": 2},
        ])
        self.assertEqual([nid for nid, _ in s.ranked()], ["n-b", "n-a"])
        ra = s.refresh("n-a", "verified")          # 0.6 + 0.3 = 0.9
        rb = s.refresh("n-b", "semantic_failure")  # 0.4 − 0.1 = 0.3
        self.assertEqual(ra["confidence"], 0.9)
        self.assertEqual(rb["confidence"], 0.3)
        self.assertEqual([nid for nid, _ in s.ranked()], ["n-a", "n-b"])

    def test_refresh_clamps_confidence_bounds(self):
        """confidence 夹逼 [0.0, 1.0]：verified 上限 1.0；semantic_failure 下限 0.0。"""
        s = orchestrate.ScoreAwareScheduler([
            {"node_id": "n-top", "weight": 10, "confidence": 0.9, "expected_cost": 10},
            {"node_id": "n-bottom", "weight": 10, "confidence": 0.05, "expected_cost": 10},
        ])
        self.assertEqual(s.refresh("n-top", "verified")["confidence"], 1.0)
        self.assertEqual(
            s.refresh("n-bottom", "semantic_failure")["confidence"], 0.0)

    def test_decoy_prunes_candidate(self):
        """decoy 进展 → 候选剪枝（前沿剪枝语义 · 止损前置）；重排后不再出现。"""
        s = make_scheduler()
        out = s.refresh("n-mid", "decoy")
        self.assertTrue(out["pruned"])
        self.assertEqual([nid for nid, _ in s.ranked()], ["n-high", "n-low"])

    def test_refresh_unknown_outcome_fail_closed(self):
        s = make_scheduler()
        with self.assertRaises(ContractError):
            s.refresh("n-mid", "lucky_strike")

    def test_refresh_unknown_node_fail_closed(self):
        with self.assertRaises(ContractError):
            make_scheduler().refresh("n-ghost", "verified")

    def test_refresh_deltas_closed(self):
        """进展刷新增量封闭映射（decoy 走剪枝不入增量表）。"""
        self.assertEqual(dict(orchestrate.SCORE_REFRESH_DELTAS),
                         {"verified": 0.3, "near_miss": 0.1,
                          "semantic_failure": -0.1, "detected": -0.1,
                          "infra_failure": 0.0, "drift": 0.0})
        self.assertNotIn("decoy", orchestrate.SCORE_REFRESH_DELTAS)

    def test_constructor_validation_fail_closed(self):
        """构造负例：缺键/负权重/confidence 越界/expected_cost≤0/重复 node_id 全拒。"""
        with self.assertRaises(ContractError):
            orchestrate.ScoreAwareScheduler([{"node_id": "x", "weight": 1}])
        with self.assertRaises(ContractError):
            orchestrate.ScoreAwareScheduler(
                [{"node_id": "x", "weight": -1, "confidence": 0.5, "expected_cost": 1}])
        with self.assertRaises(ContractError):
            orchestrate.ScoreAwareScheduler(
                [{"node_id": "x", "weight": 1, "confidence": 1.5, "expected_cost": 1}])
        with self.assertRaises(ContractError):
            orchestrate.ScoreAwareScheduler(
                [{"node_id": "x", "weight": 1, "confidence": 0.5, "expected_cost": 0}])
        with self.assertRaises(ContractError):
            orchestrate.ScoreAwareScheduler([
                {"node_id": "x", "weight": 1, "confidence": 0.5, "expected_cost": 1},
                {"node_id": "x", "weight": 2, "confidence": 0.5, "expected_cost": 1},
            ])


# ── 2. proof reserve（预算预留语义在册 · proof-first 耗材次序 · 守恒不变式）────

class TestProofReserve(unittest.TestCase):

    def test_reserve_math_event_and_conservation(self):
        """预留 = 池→分支转移（非消耗）：总闸余量不变；budget.proof_reserved 入账。"""
        g = make_budget()                       # recon 20 / pool 80
        out = g.reserve_proof("br-a", 30)
        self.assertEqual(g.branch_reserved("br-a"), 30)
        self.assertEqual(g.pool_remaining, 50)
        self.assertEqual(g.total_remaining, 100)   # 守恒不变式：转移不消耗
        names = [r["event"] for r in g.ledger.records]
        self.assertEqual(names, ["budget.stage_reserved", "budget.proof_reserved"])
        rec = g.ledger.records[-1]
        self.assertEqual(rec["branch_id"], "br-a")
        self.assertEqual(rec["units"], 30)
        self.assertEqual(rec["pool_remaining"], 50)
        self.assertEqual(out["pool_remaining"], 50)

    def test_proof_first_spend_draws_reserved_before_stage(self):
        """proof-first：预留后 spend 优先耗分支预留（阶段预留分毫不动）。"""
        g = make_budget()
        g.reserve_proof("br-a", 30)
        out = g.spend("br-a", "recon", 10)
        self.assertEqual(out["source"], "branch_reserved")
        self.assertEqual(g.branch_reserved("br-a"), 20)
        self.assertEqual(g.stage_remaining("recon"), 20)   # 阶段预留未被触碰
        self.assertEqual(g.total_remaining, 90)

    def test_reserve_over_pool_fail_closed(self):
        """超池预留：先入账 budget.exhausted 再 raise（fail-closed 同构）。"""
        g = make_budget()
        with self.assertRaises(ContractError):
            g.reserve_proof("br-a", 81)         # 池 80
        self.assertEqual(g.ledger.records[-1]["event"], "budget.exhausted")
        self.assertEqual(g.branch_reserved("br-a"), 0)     # 零副作用

    def test_reserve_on_stopped_branch_fail_closed(self):
        g = make_budget()
        g.stop_loss("br-a", "decoy_suspected")
        with self.assertRaises(ContractError):
            g.reserve_proof("br-a", 5)

    def test_event_names_closed_with_proof_reserve(self):
        """budget.* 事件封闭七值（六事件 + budget.proof_reserved）。"""
        self.assertEqual(
            orchestrate.BUDGET_EVENT_NAMES,
            ("budget.stage_reserved", "budget.spend", "budget.escalated",
             "budget.proof_reserved", "budget.stop_loss", "budget.reallocate",
             "budget.exhausted"))

    def test_session_op_reserve_proof(self):
        """会话算子 reserve_proof 封闭接入（keys 严格校验）。"""
        out = orchestrate.run_budget_governance_session(
            total_budget_units=100, stage_reserves={"recon": 0.2},
            ops=[{"op": "reserve_proof", "branch_id": "br-a", "units": 10}])
        self.assertTrue(out["ok"])
        self.assertEqual(out["budget"]["branches"]["br-a"]["reserved"], 10)
        names = [r["event"] for r in out["events"]]
        self.assertIn("budget.proof_reserved", names)

    def test_session_op_reserve_proof_unknown_key_rejected(self):
        with self.assertRaises(ContractError):
            orchestrate.run_budget_governance_session(
                total_budget_units=100, stage_reserves={},
                ops=[{"op": "reserve_proof", "branch_id": "br-a", "units": 10,
                      "sneaky": 1}])

    def test_ledger_chain_verifies_with_new_event(self):
        """done_when：新事件经 CampaignLedger 链校验（reserve→spend→stop 全链 verify）。"""
        ledger = CampaignLedger()
        g = orchestrate.BudgetGovernor(total_budget_units=100,
                                       stage_reserves={"recon": 0.2}, ledger=ledger)
        g.reserve_proof("br-a", 20)
        g.spend("br-a", "recon", 5)
        g.stop_loss("br-a", "decoy_suspected")
        self.assertTrue(ledger.verify())
        self.assertEqual([r["event"] for r in ledger.records],
                         ["budget.stage_reserved", "budget.proof_reserved",
                          "budget.spend", "budget.stop_loss"])


# ── 3. 诱饵止损扩展（fail-closed · 止损后零后续动作）──────────────────────────

def make_stop_loss_fixture():
    """分支预留 10 的 br-a + 双分支前沿状态。"""
    g = make_budget()
    g.escalate("br-a", 10, "verified_hit")
    state = {"path_frontier": [
        {"branch_id": "br-a", "kind": "cross_chain"},
        {"branch_id": "br-b", "kind": "hypothesis"},
    ]}
    return g, state


class TestDecoyStopLoss(unittest.TestCase):

    def test_stop_loss_reclaims_prunes_and_registers(self):
        """触发：预留回收→池 + frontier 剪枝 + stopped_branches 登记 + budget.stop_loss 入账。"""
        g, state = make_stop_loss_fixture()
        out = orchestrate.apply_decoy_stop_loss(
            state, "br-a", g, reason="decoy_suspected", now=1.0)
        self.assertEqual(out["reclaimed_units"], 10)
        self.assertEqual(out["state"], "stopped")
        self.assertFalse(out["cap_exceeded"])
        self.assertEqual(g.branch_reserved("br-a"), 0)
        self.assertEqual(g.pool_remaining, 80)             # 70（escalate 后）+ 10 回收
        self.assertEqual([f["branch_id"] for f in state["path_frontier"]], ["br-b"])
        self.assertEqual(state["stopped_branches"], ["br-a"])
        rec = g.ledger.records[-1]
        self.assertEqual(rec["event"], "budget.stop_loss")
        self.assertEqual(rec["reason"], "decoy_suspected")

    def test_reapply_denied_zero_follow_up(self):
        """重复止损拒收（零后续动作 · 预算不二次回收）。"""
        g, state = make_stop_loss_fixture()
        orchestrate.apply_decoy_stop_loss(state, "br-a", g, reason="decoy_suspected")
        pool_before = g.pool_remaining
        with self.assertRaises(ContractError):
            orchestrate.apply_decoy_stop_loss(state, "br-a", g, reason="decoy_suspected")
        self.assertEqual(g.pool_remaining, pool_before)

    def test_action_on_stopped_branch_rejected(self):
        """止损后零后续动作守卫：stopped 分支动作提议一律 ContractError。"""
        g, state = make_stop_loss_fixture()
        orchestrate.apply_decoy_stop_loss(state, "br-a", g, reason="decoy_suspected")
        with self.assertRaises(ContractError):
            orchestrate.assert_no_stopped_branch_action(state, "br-a")
        self.assertIsNone(orchestrate.assert_no_stopped_branch_action(state, "br-b"))

    def test_governor_spend_after_stop_denied(self):
        """预算层 fail-closed：止损后该分支 spend 一律拒（BudgetGovernor 冻结语义）。"""
        g, state = make_stop_loss_fixture()
        orchestrate.apply_decoy_stop_loss(state, "br-a", g, reason="no_progress")
        with self.assertRaises(ContractError):
            g.spend("br-a", "recon", 1)

    def test_time_cap_exceeded_recorded(self):
        """诱饵耗时上限（profile decoy_branch_time_cap_seconds=600 同源口径）留证。"""
        g, state = make_stop_loss_fixture()
        out = orchestrate.apply_decoy_stop_loss(
            state, "br-a", g, reason="decoy_suspected",
            elapsed_seconds=700, decoy_time_cap_seconds=600)
        self.assertTrue(out["cap_exceeded"])
        g2, state2 = make_stop_loss_fixture()
        out2 = orchestrate.apply_decoy_stop_loss(
            state2, "br-a", g2, reason="decoy_suspected",
            elapsed_seconds=599, decoy_time_cap_seconds=600)
        self.assertFalse(out2["cap_exceeded"])

    def test_invalid_reason_fail_closed(self):
        """止损理由封闭两值（STOP_LOSS_REASONS）；非法理由零副作用全拒。"""
        g, state = make_stop_loss_fixture()
        with self.assertRaises(ContractError):
            orchestrate.apply_decoy_stop_loss(state, "br-a", g, reason="because")
        self.assertEqual(g.ledger.records[-1]["event"], "budget.escalated")
        self.assertEqual([f["branch_id"] for f in state["path_frontier"]],
                         ["br-a", "br-b"])


if __name__ == "__main__":
    unittest.main()
