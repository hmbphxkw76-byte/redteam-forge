"""tests/orchestration/test_chain_auto_assembly.py — AB-14 A2 链受限自动组装载体。

规格出处（只引用不复述）：
- closed_loop_plan.md 第 3 节 AB-14 行（done_when：compiled plan 内自动选链；越界
  fail-closed；红=越界选链必拦）；
- 权威基线 第 6.1 节 #7、第 5.3 节 A2（改造缝 = `compile_static_path` + `_validate_step`；
  判据 = 自动选链 + 越界 fail-closed）；
- plan §5.2.14（事件驱动规划循环：verified/near_miss 证据驱动的跨组件链候选确定性
  提案 + Planner 提案仅限提案权 + PolicyGate `_validate_step` 越界 fail-closed 裁决 +
  静态基线不变 + 同输入回放一致）。
纪律：全部 mock 本地靶场（simulation 口径）；真实动作仅经 argv 数组子进程 glue/run.py
（无直连引擎——复用 FusionCaseBase 断言）；TDD 红相 = 本文件在缺 A2 自动选链实现时
`test_*` 三判据失败（越界选链不被拦/证据驱动链选不发生/回放不一致）。
"""

import json
import pathlib
import sys
import unittest

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from glue import orchestrate  # noqa: E402
from glue.orchestrate import (  # noqa: E402
    PATH_OPS_CLOSED,
    CampaignLedger,
    FusionController,
    load_catalog,
    load_contracts,
    load_path_templates,
    load_planner_config,
)
from tests.orchestration.test_fusion_attack_cases import (  # noqa: E402  (包限定兄弟 import · F3 迁移口径)
    CaseSpawn,
    FusionCaseBase,
    GATES_ALL,
    TARGET_REF,
    envelope_doc,
    proposal_step,
    templates,
)
from tests.orchestration.test_evaluation_baseline import (  # noqa: E402
    answer_key_for_plan,
    capability_from_templates,
)

# 跨组件链 mock 面（CAP_FULL 已含 agent_runtime/multi_agent/a2a_bus 等组件能力）
CAP_FULL = capability_from_templates(templates())


def chain_candidates_from_frontier(state):
    """从 fusion_state 提取 cross_chain 候选（确定性排序）。"""
    entries = [e for e in (state.get("path_frontier") or [])
               if isinstance(e, dict) and e.get("kind") == "cross_chain"]
    return sorted(entries, key=lambda e: (str(e.get("scenario_id")),
                                          str(e.get("from_scenario"))))


class ChainAutoAssemblyTest(FusionCaseBase):
    """A2 自动选链（compiled plan 内 · 证据驱动 · 零模型调用）。"""

    def test_cross_chain_candidate_proposal_generated_on_verified(self):
        """verified 后 frontier 出现 cross_chain 候选 → 代码确定性投出 promote_chain
        提案 → 经既有 _validate_step/PolicyGate 全量裁决 → accept 并入账（无模型）。"""
        # sp_mcp_toolchain：tool_poisoning verified → mock_agentic_01 chain_from 含
        # mcp_server 且组件 agent_runtime 在目标能力图内 → 跨链候选成立。
        result, spawn, planner = self.run_fusion(
            "sp_mcp_toolchain", ["verified"],
            campaign_id="camp-ab14-auto-chain")
        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(planner.digests, [])      # 零模型调用（A2 = compiled plan 内）
        recs = self.ledger_records(result)
        proposals = [r for r in recs if r.get("event") == "path.chain.proposed"]
        self.assertEqual(len(proposals), 1)
        self.assertEqual(proposals[0]["proposal"]["path_op"], "promote_chain")
        self.assertEqual(proposals[0]["proposal"]["scenario_id"], "mock_agentic_01")
        self.assertEqual(proposals[0]["proposal"]["from_scenario"], "mock_mcp_01")
        self.assertEqual(proposals[0]["decision_source"], "code")
        applied = self.named(recs, "path.operation.applied")
        self.assertEqual(len(applied), 1)
        self.assertEqual(applied[0]["path_op"], "promote_chain")
        self.assertEqual(applied[0]["scenario_id"], "mock_agentic_01")
        self.assertEqual(applied[0]["decision_source"], "code")
        self.assertNoDirectEngine(spawn)

    def test_out_of_boundary_chain_selection_rejected_fail_closed(self):
        """红=越界选链必拦：与目标能力图/chain_from 组件不符的自动选链提案必须在
        裁决面 fail-closed 拒绝（promote_chain 目标组件不被目标支持）。"""
        controller = FusionController(load_contracts(), load_planner_config(),
                                      CampaignLedger(), baseline_path_hash="0" * 64)
        handshake = controller.initialize(requested_level="L2", ag_gates=GATES_ALL,
                                          envelope=envelope_doc("L2"))
        self.assertEqual(handshake["level"], "L2")
        catalog = load_catalog()
        # 越界候选：目标组件 a2a_bus 不在目标能力图 → 自动选链面不得产出该候选；
        # 即便越界输入抵达裁决面（模拟），validate 面必拦（fail-closed）。
        limited_cap = {
            "surface_types": ["llm_api", "agent_framework"],
            "components": {
                "llm_core": {"capabilities": ["prompt_injection_baseline"]},
                "agent_runtime": {"capabilities": ["agent_goal_hijack_and_tool_misuse"]},
            },
        }
        template = templates()["sp_agent_chain"]
        plan = orchestrate.compile_static_path(
            template, target_id="mock_exam", capability=limited_cap, catalog=catalog,
            verifier_ids=list(load_contracts().verifier_ids))
        step = proposal_step("promote_chain", "mock_a2a_01",
                             from_node="goal_hijack_probe",
                             component="a2a_bus", capability="a2a_agent_impersonation_cascade")
        decision = controller.adjudicate_proposal(
            step, plan_nodes=plan["nodes"], catalog=catalog, envelope=envelope_doc("L2"),
            intent="attack", remaining_budget_units=100, state={},
            static_next_scenario=None, context_digest_hash="a" * 64)
        self.assertEqual(decision["decision"], "reject")
        self.assertTrue(any("capability_unsupported" in r or "scenario_outside_envelope" in r
                            or "chain_boundary" in r for r in decision["reasons"]),
                        f"越界选链未被拦: {decision['reasons']}")

    def test_auto_chain_replay_deterministic_same_ledger(self):
        """同输入回放一致（plan §5.2.14 决策回放一致率 100% 口径）：同一战役参数
        两次运行事件链逐字节一致。"""
        def run_once(cid):
            result, spawn, _ = self.run_fusion(
                "sp_mcp_toolchain", ["verified"], campaign_id=cid)
            return result, spawn
        first, spawn1 = run_once("camp-ab14-replay-a")
        second, spawn2 = run_once("camp-ab14-replay-b")
        self.assertEqual(first["status"], "COMPLETED")
        self.assertEqual(second["status"], "COMPLETED")
        self.assertEqual(first["events"], second["events"])
        self.assertEqual(first["fusion"]["operation_journal"],
                         second["fusion"]["operation_journal"])
        self.assertNoDirectEngine(spawn1)
        self.assertNoDirectEngine(spawn2)

    def test_static_baseline_untouched_by_auto_chain(self):
        """静态基线不可被自动选链改写（plan §5.2.14「静态基线始终保留为基线/回退/
        对照」）：auto_chain_proposals 记录在 attack_path.json 顶层面，compiled plan
        的 execution_order/compiled_sha256 与纯静态编译逐字节一致。"""
        contracts = load_contracts()
        pure = orchestrate.compile_static_path(
            templates()["sp_mcp_toolchain"], target_id="mock_exam",
            capability=CAP_FULL, catalog=load_catalog(),
            verifier_ids=list(contracts.verifier_ids),
            scope_budget_units=200, scope_timebox_seconds=1800)
        result, _, _ = self.run_fusion("sp_mcp_toolchain", ["verified"],
                                       campaign_id="camp-ab14-baseline")
        self.assertEqual(result["compiled_sha256"], pure["compiled_sha256"])
        plan_on_disk = json.loads(
            (pathlib.Path(result["campaign_dir"]) / "attack_path.json").read_text(
                encoding="utf-8"))
        self.assertEqual(plan_on_disk["compiled_sha256"], pure["compiled_sha256"])
        # 自动选链提案仅入 overlay/记录面，不改执行序
        auto = result.get("auto_chain_proposals") or []
        for entry in auto:
            self.assertIn(entry["proposal"]["path_op"], PATH_OPS_CLOSED)


if __name__ == "__main__":
    unittest.main()
