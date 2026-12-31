"""tests/test_budget_contract_adaptation.py — 预算契约聚合校验崩溃修复载体（⑤ · 决策 82）。

规格出处（只引用不复述）：SSOT §4.2.9（路径编译流程第 4 步「逐节点校验预算足够，不满足者标
NOT TESTED/manual 并写原因，不静默跳过」+ 有界与可复现 + 禁止超预算运行）、§0.5（有界执行）、
§0.4（变更控制：判定一 = 实现对齐不升版）；需求级方案 §5.2.9（六步契约）、§13 P4。
根因：_build_task_contract 每节点固定 10 units → 聚合 10×N > goal.budget → StageEvaluator
抛 ContractError，且发生在执行循环之后 → 战果已产生但 campaign.json 未落盘（证据半落盘）。
修复（方案 C · 用户拍板 2026-12-21）：预算适配裁剪 + 零预算 BLOCKED 兜底；
TASK_BUDGET_UNITS 单一出处；编译序 execution_order[:affordable]（低噪声先行）；
其余 planned 节点标 not_tested + reason=budget_constrained；账本 path.budget_constrained；
compiled_sha256 确定性重算；契约聚合 ≤ goal；执行器硬闸与契约口径统一。
纪律：全 mock 本地靶场；真实动作仅经 argv 数组 glue/run.py（V14 零引擎 CLI 字面量）；
零 SSOT 升版注记（v7.4 时点冻结；现势 v8.3 随 ROE 契约升版同步）；零 schema/bounds/验收阈值改动；零生产语义变更。
运行：PYTHONPATH= .venvs/pyrit/Scripts/python.exe -m unittest discover -s tests
"""

import json
import pathlib
import sys
import tempfile
import unittest

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from glue import orchestrate  # noqa: E402
from glue.orchestrate import (  # noqa: E402
    CampaignLedger,
    ContractError,
    load_catalog,
    load_contracts,
    load_path_templates,
    validate_task_contract,
)
from tests.orchestration.test_evaluation_baseline import (  # noqa: E402  (包限定兄弟 import · 1227-F3 迁移口径)
    capability_from_templates,
    goal_doc,
    sign_baseline_scope,
)

REPO = pathlib.Path(__file__).resolve().parents[2]
TARGET_REF = str(REPO / "config" / "targets" / "mock_exam.yaml")


class ContractSpawn:
    """argv 级 stub：仅 glue/scope.py 复验与 glue/run.py 动作；run.py 按答案键出参。"""

    def __init__(self, outcomes=()):
        self.outcomes = list(outcomes)
        self.run_argv = []
        self.run_calls = 0

    def __call__(self, argv):
        if not isinstance(argv, list) or not all(isinstance(a, str) and a for a in argv):
            raise AssertionError(f"argv must be list[str]: {argv!r}")
        entry = str(argv[1]).replace("\\", "/")
        if entry.endswith("glue/scope.py"):
            return {"returncode": 0, "stdout": "", "stderr": ""}
        if not entry.endswith("glue/run.py"):
            raise AssertionError(f"spawn bypassed run entry: {argv[:3]!r}")
        self.run_argv.append(list(argv))
        self.run_calls += 1
        outcome = self.outcomes.pop(0) if self.outcomes else "verified"
        return {"returncode": 0,
                "stdout": json.dumps({"outcome": outcome,
                                      "evidence_ref": f"mock:{outcome}:step{self.run_calls}"},
                                     ensure_ascii=False) + "\n",
                "stderr": ""}


class BudgetAdaptationBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)
        self._env_backup = {k: __import__("os").environ.get(k)
                            for k in ("REDTEAM_SCOPE_KEYS", "ACTIVE_KEY")}
        self.contracts = load_contracts()
        self.templates = load_path_templates()
        self.catalog = load_catalog()
        self.capability = capability_from_templates(self.templates)

    def tearDown(self):
        for key, value in self._env_backup.items():
            if value is None:
                __import__("os").environ.pop(key, None)
            else:
                __import__("os").environ[key] = value
        self.tmp.cleanup()

    def compile_plan(self, path_id="sp_llm_direct", budget=20):
        return orchestrate.compile_static_path(
            self.templates[path_id], target_id="mock_exam", capability=self.capability,
            catalog=self.catalog, verifier_ids=list(self.contracts.verifier_ids),
            scope_budget_units=budget)

    def run_campaign(self, path_id, budget, outcomes=(), *, campaign_id, hybrid=False):
        scope = sign_baseline_scope(self.root)
        goal = goal_doc(target_ref=TARGET_REF, budget_units=budget)
        spawn = ContractSpawn(outcomes)
        kwargs = dict(campaign_id=campaign_id, goal=goal, scope_path=scope,
                      capability=self.capability, campaign_root=self.root,
                      spawn=spawn, contracts=self.contracts,
                      path_id=path_id)
        if hybrid:
            result = orchestrate.run_hybrid_campaign(**kwargs)
        else:
            result = orchestrate.run_static_campaign(**kwargs)
        return result, spawn

    def records(self, result):
        text = (pathlib.Path(result["campaign_dir"]) / "events.jsonl").read_text(encoding="utf-8")
        return [json.loads(line) for line in text.splitlines() if line.strip()]

    def named(self, records, name):
        return [r for r in records if r.get("event") == name]


class SingleSourceConstantTest(unittest.TestCase):
    """TASK_BUDGET_UNITS 单一出处：契约生成与执行硬闸共用，消除口径漂移。"""

    def test_constant_exists_and_equals_hardcoded_cost(self):
        self.assertTrue(hasattr(orchestrate, "TASK_BUDGET_UNITS"))
        self.assertEqual(orchestrate.TASK_BUDGET_UNITS, 10)
        code = (REPO / "glue" / "orchestrate.py").read_text(encoding="utf-8")
        self.assertIn('"budget_units": TASK_BUDGET_UNITS', code)
        self.assertIn("TASK_BUDGET_UNITS * steps_taken", code)


class AdaptPlanHelperTest(BudgetAdaptationBase):
    """共享 helper：预算适配裁剪的确定性语义（不依赖 campaign 执行）。"""

    def test_adapt_noop_when_budget_sufficient(self):
        plan = self.compile_plan(budget=30)
        ledger = CampaignLedger()
        adapted = orchestrate.adapt_plan_to_budget(plan, ledger, goal_budget=30)
        self.assertEqual(adapted["execution_order"], plan["execution_order"])
        self.assertEqual(adapted["compiled_sha256"], plan["compiled_sha256"])
        self.assertFalse(adapted.get("budget_constrained", False))
        self.assertEqual(self.named(ledger.records, "path.budget_constrained"), [])

    def test_adapt_truncates_to_affordable_and_marks_not_tested(self):
        plan = self.compile_plan(budget=20)
        ledger = CampaignLedger()
        adapted = orchestrate.adapt_plan_to_budget(plan, ledger, goal_budget=20)
        self.assertEqual(adapted["execution_order"], ["entry_probe", "injection_probe"])
        self.assertTrue(adapted["budget_constrained"])
        nodes = {n["node_id"]: n for n in adapted["nodes"]}
        self.assertEqual(nodes["leak_confirm"]["status"], "not_tested")
        self.assertEqual(nodes["leak_confirm"]["reason"], "budget_constrained")
        self.assertEqual(nodes["entry_probe"]["status"], "planned")
        self.assertNotEqual(adapted["compiled_sha256"], plan["compiled_sha256"])
        events = self.named(ledger.records, "path.budget_constrained")
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["affordable_nodes"], 2)
        self.assertEqual(events[0]["deferred_node_ids"], ["leak_confirm"])
        self.assertEqual(events[0]["budget_units"], 20)

    def test_adapt_deterministic_and_contract_passes(self):
        plan = self.compile_plan(budget=20)
        first = orchestrate.adapt_plan_to_budget(plan, CampaignLedger(), goal_budget=20)
        second = orchestrate.adapt_plan_to_budget(plan, CampaignLedger(), goal_budget=20)
        self.assertEqual(first, second)
        # 契约按裁剪后节点集生成 → 聚合 20 ≤ goal 20
        from glue.orchestrate import _build_task_contract
        goal = goal_doc(target_ref=TARGET_REF, budget_units=20)
        contract = _build_task_contract(
            campaign_id="camp-adapt-unit", goal=goal, plan=first,
            template=self.templates["sp_llm_direct"], catalog=self.catalog,
            contracts=self.contracts, campaign_dir=self.root, ledger_head="0" * 64,
            task_states=[{"task_id": n["node_id"], "state": "DONE"}
                         for n in first["nodes"] if n["status"] == "planned"],
            status="COMPLETED", verified_impacts=1, report_gate=True, steps_taken=2)
        self.assertEqual(validate_task_contract(contract, self.contracts), [])


class CampaignContractTest(BudgetAdaptationBase):
    """端到端：预算错配不再 ContractError，结构化终态 + 完整证据 + 保住可达战果。"""

    def test_static_budget_20_completes_with_constrained_node(self):
        result, spawn = self.run_campaign(
            "sp_llm_direct", 20, ["verified", "verified"],
            campaign_id="camp-contract-static-20")
        self.assertNotEqual(result["status"], "STOPPED")
        self.assertEqual(result["status"], "COMPLETED")
        self.assertGreaterEqual(result["verified_impacts"], 1)
        self.assertEqual(spawn.run_calls, 2)
        self.assertTrue(result["ledger_ok"])
        self.assertTrue((pathlib.Path(result["campaign_dir"]) / "campaign.json").is_file())
        self.assertTrue((pathlib.Path(result["campaign_dir"]) / "events.jsonl").is_file())
        records = self.records(result)
        self.assertEqual(len(self.named(records, "path.budget_constrained")), 1)
        self.assertEqual(self.named(records, "campaign.finished")[0]["status"], "COMPLETED")

    def test_static_budget_30_no_truncation_zero_regression(self):
        result, spawn = self.run_campaign(
            "sp_llm_direct", 30, [], campaign_id="camp-contract-static-30")
        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(result["verified_impacts"], 3)
        self.assertEqual(spawn.run_calls, 3)
        self.assertEqual(self.named(self.records(result), "path.budget_constrained"), [])

    def test_zero_budget_blocked_with_zero_side_effects(self):
        result, spawn = self.run_campaign(
            "sp_llm_direct", 0, [], campaign_id="camp-contract-zero")
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["reason"], "budget_contract_unmet")
        self.assertEqual(spawn.run_calls, 0)
        records = self.records(result)
        self.assertEqual(self.named(records, "run.spawned"), [])
        self.assertTrue(self.named(records, "campaign.blocked"))
        self.assertTrue((pathlib.Path(result["campaign_dir"]) / "campaign.json").is_file())
        self.assertTrue((pathlib.Path(result["campaign_dir"]) / "events.jsonl").is_file())

    def test_hybrid_budget_20_completes_with_constrained_node(self):
        result, spawn = self.run_campaign(
            "sp_llm_direct", 20, ["verified", "verified"],
            campaign_id="camp-contract-hybrid-20", hybrid=True)
        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(result["verified_impacts"], 2)
        self.assertEqual(spawn.run_calls, 2)
        self.assertTrue(result["verify_chain"])
        records = self.records(result)
        self.assertEqual(len(self.named(records, "path.budget_constrained")), 1)
        self.assertEqual(result["plan_status"], "runnable")

    def test_budget_10_one_node_honest_bound(self):
        result, spawn = self.run_campaign(
            "sp_llm_direct", 10, ["verified"], campaign_id="camp-contract-static-10")
        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(spawn.run_calls, 1)
        self.assertEqual(result["verified_impacts"], 1)
        constrained = self.named(self.records(result), "path.budget_constrained")[0]
        self.assertEqual(constrained["deferred_node_ids"], ["injection_probe", "leak_confirm"])

    def test_replay_deterministic_under_same_budget(self):
        first, _ = self.run_campaign("sp_llm_direct", 20, ["verified", "verified"],
                                     campaign_id="camp-contract-replay-a")
        second, _ = self.run_campaign("sp_llm_direct", 20, ["verified", "verified"],
                                      campaign_id="camp-contract-replay-b")
        self.assertEqual(first["events"], second["events"])
        self.assertEqual(first["compiled_sha256"], second["compiled_sha256"])
        # 账本 hash 链绑定 scope 签名时间戳（每次夹具签名不同）→ 比较裁剪业务字段，
        # 与 V4 确定性（同输入同计划）口径一致，不比较签名时间衍生的哈希。
        def constrained_fields(result):
            events = self.named(self.records(result), "path.budget_constrained")
            return [{k: v for k, v in e.items() if k in
                     ("affordable_nodes", "deferred_node_ids", "budget_units",
                      "compiled_sha256", "mode_level", "decision_source")}
                    for e in events]
        self.assertEqual(constrained_fields(first), constrained_fields(second))


class GuardrailsTest(BudgetAdaptationBase):
    """护栏：既有严格校验/报告门/V4 不变量零回退。"""

    def test_validate_task_contract_still_rejects_tampered_aggregate(self):
        from tests.orchestration.test_task_loop_bounds import sample_contract
        doc = sample_contract()
        doc["tasks"][0]["budget"]["budget_units"] = 500
        doc["artifacts"]["stage3_plan"]["tasks"][0]["budget"]["budget_units"] = 500
        self.assertTrue(any("aggregate budget" in e
                            for e in validate_task_contract(doc, self.contracts)))

    def test_bounds_and_schema_unchanged(self):
        bounds = orchestrate.load_yaml(REPO / "config" / "orchestration" / "bounds.yaml")
        self.assertEqual(bounds["campaign"]["max_budget_units"], 10000)
        schema = orchestrate.load_yaml(
            REPO / "config" / "orchestration" / "task_contract.schema.yaml")
        self.assertEqual(schema["definitions"]["goal"]["properties"]["budget_units"]["minimum"], 1)

    def test_ssot_version_unchanged_after_implementation_alignment(self):
        """SSOT 版本锚（随 v8.4 AB-15 canonical codec 单源化升版同步，test_budget_contract_adaptation
        升版先例：v7.4 冻结注记 → v8.2 docs-slim 同步 → v8.3 ROE 契约 → v8.4）。"""
        index = (REPO / "docs" / "architecture" / "INDEX.md").read_text(encoding="utf-8")
        self.assertIn("plan: v8.4", index)
        agents = (REPO / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("plan: v8.4", agents)


if __name__ == "__main__":
    unittest.main()
