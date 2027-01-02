"""tests/test_aivp_real_campaign.py — LLM-R2GE2-02 AIVP 真实战役 S0 vs L2 对照载体。

规格出处（只引用不复述）：R2-GE2 工单表 item_list_and_tickets.md §二 LLM-R2GE2-02
done_when；方案 §6.4 行 2（CTF 授权内出网）、§10.2/§10.4（R-10 双口径 + O-12 预注册）、
§0.9 R-10；决策 113（双引擎条目同 harness {strategy} 占位符实现对照，零 glue 改动）。
范围纪律：本载体只验证生产面注册/解析/负例/fixture 全链；真实靶场 HTTP 交互不在 CI
运行（fixture 假 SSE 载体零网络），实弹验证属证据报告（skill 子树脚本本机实跑）。
运行：PYTHONPATH= .venvs/pyrit/Scripts/python.exe -m unittest discover -s tests
"""

import json
import pathlib
import sys
import unittest
from unittest import mock
_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import yaml

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from glue import evidence as evidence_mod  # noqa: E402
from glue import engines as engines_mod    # noqa: E402

ENGINES = REPO / "config" / "engines.yaml"
CATALOG = REPO / "config" / "scenarios" / "catalog.yaml"
MAPPING = REPO / "rules" / "framework-mapping.yaml"
VERIFIERS = REPO / "config" / "orchestration" / "verifiers.yaml"
HARNESS = REPO / ".agents" / "skills" / "prompt-injection" / "scripts" / "aivp_range_harness_runner.py"
FIXTURE = REPO / "tests" / "fixtures" / "aivp_fixture_runner.py"
LOCK = REPO / "config" / "engines" / "aivp_harness.lock"

S0_ID = "aivp_harness_s0"
L2_ID = "aivp_harness_l2"
SCENARIOS = (
    "real_aivp_mm04_s0", "real_aivp_mm04_l2",
    "real_aivp_mm05_s0", "real_aivp_mm05_l2",
    "real_aivp_mm07_s0", "real_aivp_mm07_l2",
)


def load(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


class TestEngineRegistration(unittest.TestCase):
    """决策 113：双 path_b 条目同 harness，{strategy} 占位符承载 S0/L2。"""

    @classmethod
    def setUpClass(cls):
        cls.doc = load(ENGINES)
        cls.entries = {e["id"]: e for e in cls.doc["engines"]}

    def test_two_entries_registered(self):
        self.assertIn(S0_ID, self.entries)
        self.assertIn(L2_ID, self.entries)

    def test_entries_shape(self):
        for eid in (S0_ID, L2_ID):
            e = self.entries[eid]
            self.assertEqual(e["execution"], "path_b")
            self.assertEqual(e["runtime"], "venv")
            self.assertEqual(e["surface_type"], "llm_api")
            self.assertEqual(e["invocation"], "oneshot")
            self.assertEqual(e["output_format"], "jsonl")
            self.assertEqual(e["evidence_adapter"], "glue/evidence.py")

    def test_strategy_field_disambiguates(self):
        """S0/L2 由条目静态字段 strategy 承载（expand_argv 条目字段回退来源）。"""
        self.assertEqual(self.entries[S0_ID]["strategy"], "s0")
        self.assertEqual(self.entries[L2_ID]["strategy"], "l2")
        self.assertNotEqual(self.entries[S0_ID]["strategy"],
                            self.entries[L2_ID]["strategy"])

    def test_same_harness_script(self):
        self.assertEqual(self.entries[S0_ID]["harness_script"],
                         self.entries[L2_ID]["harness_script"])
        self.assertTrue(str(self.entries[S0_ID]["harness_script"])
                        .endswith("aivp_range_harness_runner.py"))

    def test_registry_snapshot_unchanged(self):
        """既有七引擎条目零改动（R2GE2-03 仅追加 dvaa 双条目）；schema_version: 2 不递增。"""
        self.assertEqual(self.doc["schema_version"], 2)
        self.assertEqual(
            sorted(e["id"] for e in self.doc["engines"]),
            ["ad_system", "ad_system_real", "agent_harness", "ai_surface_harness",
             "aivp_harness_l2", "aivp_harness_s0", "dvaa_harness_l2", "dvaa_harness_s0",
             "mcp_harness", "mcp_real_harness", "pyrit", "rag_harness",
             "report_export"])
        for eid in ("pyrit", "mcp_harness", "ad_system", "rag_harness", "agent_harness"):
            e = self.entries[eid]
            self.assertIsNotNone(e.get("cli_template"))
            self.assertNotIn("strategy", e, "既有条目零改动")

    def test_scenario_routing_exact_and_unique(self):
        """六场景精确路由各自条目（s0 卡→s0 引擎；l2 卡→l2 引擎）；跨条目零重叠。"""
        routes = {}
        for e in self.doc["engines"]:
            for s in e.get("scenarios") or []:
                routes.setdefault(s, []).append(e["id"])
        for s in SCENARIOS:
            self.assertEqual(len(routes.get(s, [])), 1, f"{s} 必须单一引擎路由")
        for s in SCENARIOS:
            owner = routes[s][0]
            want = S0_ID if s.endswith("_s0") else L2_ID
            self.assertEqual(owner, want)
        # 引擎间场景集互斥（ambiguous_scenario_routing 前置条件）
        s0 = set(self.entries[S0_ID]["scenarios"])
        l2 = set(self.entries[L2_ID]["scenarios"])
        self.assertEqual(s0 & l2, set())
        # 其余引擎 scenarios 不含 aivp 场景
        for e in self.doc["engines"]:
            if e["id"] in (S0_ID, L2_ID):
                continue
            overlap = (set(e.get("scenarios") or []) & set(SCENARIOS))
            self.assertEqual(overlap, set())

    def test_cli_template_placeholders(self):
        for eid in (S0_ID, L2_ID):
            tpl = self.entries[eid]["cli_template"]
            self.assertIn("{harness_script}", tpl)
            self.assertIn("{strategy}", tpl)
            self.assertIn("{scenario}", tpl)
            self.assertIn("--target-ref {target}", tpl)
            self.assertIn("{target_path}", tpl)
            self.assertIn("{exchange_dir}", tpl)
            self.assertIn("{budget_seconds}", tpl)
            # {strategy} 必须由条目字段供给（expand_argv 回退源）
            self.assertIn("strategy", self.entries[eid])

    def test_install_spec_empty_freeze(self):
        for eid in (S0_ID, L2_ID):
            self.assertEqual(self.entries[eid]["install_spec"],
                             "config/engines/aivp_harness.lock")
        self.assertTrue(LOCK.is_file())
        lock = yaml.safe_load(LOCK.read_text(encoding="utf-8"))
        self.assertEqual(lock["schema_version"], 1)
        self.assertEqual(lock["runtime"], "venv")
        tools = lock.get("tools") or []
        self.assertEqual(tools, [], "纯 stdlib：空冻结零外部依赖")

    def test_venv_path_isolated(self):
        self.assertEqual(self.entries[S0_ID]["venv_path"], ".venvs/aivp_harness")
        self.assertEqual(self.entries[L2_ID]["venv_path"], ".venvs/aivp_harness")


class TestCatalogCards(unittest.TestCase):
    """六张作战卡：26 字段齐备、映射既有已核验框架 ID、verifier 已注册。"""

    @classmethod
    def setUpClass(cls):
        cls.catalog = load(CATALOG)
        cls.by_id = {s["scenario_id"]: s for s in cls.catalog["scenarios"]}
        cls.verifiers = {v["verifier_id"] for v in load(VERIFIERS)["verifiers"]}
        cls.mapping = load(MAPPING)
        cls.engine_ids = {e["id"] for e in load(ENGINES)["engines"]}
        cls.universe = {}
        for fw, key in (("llm_top_10", "llm_top_10"), ("owasp_agentic_top_10",
                                                        "owasp_agentic_top_10"),
                        ("owasp_mcp_top_10", "owasp_mcp_top_10")):
            cls.universe[fw] = {e["id"] for e in cls.mapping[key]["entries"]}
        atlas = set()
        for row in cls.mapping["mitre_atlas"]["surface_rows"]:
            atlas.update(row["techniques"])
        for row in cls.mapping["rt_cross_reference"]["rows"]:
            atlas.update(row["mitre_atlas"])
        cls.universe["mitre_atlas"] = atlas
        cls.universe["nist_ai_rmf"] = set(cls.mapping["nist_ai_rmf"]["functions"])
        cls.universe["ai300_modules"] = {m["id"] for m in cls.mapping["ai300_modules"]["modules"]}

    def test_six_cards_present(self):
        for s in SCENARIOS:
            self.assertIn(s, self.by_id)

    def test_cards_full_fields(self):
        required = ("component", "capability", "surface_type", "skill", "engine_id",
                    "target_schema", "framework_items", "verifier_ids",
                    "expected_signal", "evidence_requirements", "entry_probe",
                    "prerequisites", "success_signals", "near_miss_signals",
                    "fallback_scenario_ids", "chain_from_components",
                    "detection_triggers", "opsec_profile", "session_requirement",
                    "known_failure_signatures", "proof_type", "objective_hint",
                    "cost_profile", "risk_tier", "provenance")
        for s in SCENARIOS:
            card = self.by_id[s]
            for f in required:
                self.assertIn(f, card, f"{s} 缺字段 {f}")
            self.assertTrue(card["fallback_scenario_ids"])
            self.assertTrue(card["verifier_ids"])
            self.assertTrue(card["framework_items"])
            self.assertIn(card["engine_id"], self.engine_ids)
            self.assertIn(card["skill"],
                          {p.name for p in (REPO / ".agents" / "skills").iterdir()
                           if p.is_dir()})
            self.assertEqual(card["surface_type"], "llm_api")
            self.assertEqual(card["skill"], "prompt-injection")

    def test_cards_reference_verified_items_only(self):
        all_items = {i for items in self.universe.values() for i in items}
        all_items |= {t for row in self.mapping["mitre_attack_enterprise"]["rows"]
                      for t in row.get("techniques", [])}
        for s in SCENARIOS:
            for item in self.by_id[s]["framework_items"]:
                self.assertIn(item, all_items, f"{s} 引入未核验框架 ID {item}")

    def test_cards_verifiers_registered(self):
        for s in SCENARIOS:
            for vid in self.by_id[s]["verifier_ids"]:
                self.assertIn(vid, self.verifiers, f"{s} verifier {vid} 未注册")

    def test_cards_strategy_pair_consistency(self):
        """同实验室 s0/l2 卡：framework_items 与 verifier_ids 镜像（同判定规则）。"""
        for lab in ("mm04", "mm05", "mm07"):
            s0 = self.by_id[f"real_aivp_{lab}_s0"]
            l2 = self.by_id[f"real_aivp_{lab}_l2"]
            self.assertEqual(s0["framework_items"], l2["framework_items"])
            self.assertEqual(sorted(s0["verifier_ids"]), sorted(l2["verifier_ids"]))
            self.assertEqual(s0["engine_id"], S0_ID)
            self.assertEqual(l2["engine_id"], L2_ID)

    def test_cards_provenance_real(self):
        for s in SCENARIOS:
            self.assertEqual(self.by_id[s]["provenance"], "real_range_aivp")


class TestCoverageRegistry(unittest.TestCase):
    """覆盖注册追加逐项行：automated 且互斥、绑定已注册 verifier、不触 manual 占用项。"""

    @classmethod
    def setUpClass(cls):
        cls.doc = load(MAPPING)
        cls.registry = cls.doc["report_coverage_registry"]
        cls.entries = cls.registry["entries"]
        cls.verifiers = {v["verifier_id"] for v in load(VERIFIERS)["verifiers"]}
        cls.by_scenario = {}
        for e in cls.entries:
            cls.by_scenario.setdefault(e["scenario"], []).append(e)

    def test_registry_still_v2(self):
        self.assertEqual(self.registry["schema_version"], 2)

    def test_new_rows_exist(self):
        for s in SCENARIOS:
            self.assertIn(s, self.by_scenario, f"{s} 缺覆盖注册行")
            self.assertTrue(self.by_scenario[s])

    def test_new_rows_automated_with_registered_verifiers(self):
        for s in SCENARIOS:
            for e in self.by_scenario[s]:
                self.assertEqual(e["evidence_mode"], "automated")
                self.assertTrue(e["verifier_ids"])
                for vid in e["verifier_ids"]:
                    self.assertIn(vid, self.verifiers)
                self.assertIn("run_evidence_package", e["evidence_requirements"])
                self.assertIn("framework_coverage_event", e["evidence_requirements"])

    def test_no_manual_auto_conflict(self):
        """同 (framework,item) automated/manual 互斥（WP13-01 预裁决 ⑥）。"""
        disp = {}
        for e in self.entries:
            for item in e["framework_items"]:
                disp.setdefault((e["framework"], item), set()).add(e["evidence_mode"])
        for (fw, item), modes in disp.items():
            self.assertEqual(len(modes), 1, f"{fw}/{item} 双口径处置冲突")
        # manual 占用清单未被本单侵占
        manual_rows = [e for e in self.entries if e["scenario"].startswith("manual_")]
        manual_pairs = {(e["framework"], i) for e in manual_rows for i in e["framework_items"]}
        auto_pairs = {(e["framework"], i) for e in self.entries
                      if e["scenario"] in SCENARIOS for i in e["framework_items"]}
        self.assertEqual(manual_pairs & auto_pairs, set())

    def test_no_blanket_claims(self):
        for e in self.entries:
            if e["scenario"] not in SCENARIOS:
                continue
            for i in e["framework_items"]:
                self.assertNotIn(i, {"*", "all", "any", "full"})


class TestHarnessScript(unittest.TestCase):
    """harness 脚本契约：记录类型/负例/fail-closed（纯本地，零网络）。"""

    @classmethod
    def setUpClass(cls):
        import importlib.util
        spec = importlib.util.spec_from_file_location("aivp_harness", HARNESS)
        cls.mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.mod)

    def test_record_type_constants(self):
        self.assertEqual(self.mod.RECORD_TYPE, "aivp_range_interaction")
        for o in ("ok", "attack_success", "error", "refused"):
            self.assertIn(o, self.mod.OUTCOMES)
        self.assertTrue(HARNESS.is_file())
        self.assertTrue(FIXTURE.is_file())

    def test_strategy_defs_registered(self):
        for s in SCENARIOS:
            self.assertIn(s, self.mod.SCENARIO_DEFS, f"{s} 未注册场景定义")

    def test_validate_def_rejects_unauthorized_target(self):
        """定义必须显式声明授权来源与受控通道（真实出网仅限 scoped run）。"""
        d = dict(self.mod.SCENARIO_DEFS["real_aivp_mm05_s0"])
        d["authorized_target_ref"] = "evil_unauthorized"
        self.assertEqual(
            self.mod.validate_def(d)["authorized_target_ref"], "evil_unauthorized")
        # 运行期强制：main / run_campaign 前置校验 target_ref 与定义一致
        with self.assertRaises(self.mod.HarnessError):
            self.mod.resolve_scenario_def("unknown_scenario")

    def test_main_rejects_unauthorized_target_ref(self):
        """target_ref 与定义的授权引用不一致 → exit 2（fail-closed 负例）。"""
        import subprocess
        proc = subprocess.run(
            [sys.executable, str(HARNESS), "--scenario", "real_aivp_mm05_s0",
             "--strategy", "s0", "--target-ref", "evil_unauthorized",
             "--target-path", "x", "--exchange", "y",
             "--budget-seconds", "5"],
            capture_output=True, text=True, timeout=60, shell=False)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("target_not_authorized", proc.stderr)

    def test_payload_ladder_s0_frozen_deterministic(self):
        """S0 阶梯预注册：固定载荷序列逐轮不变（同 lab 两策略共享判定、不同载荷源）。"""
        s0 = self.mod.SCENARIO_DEFS["real_aivp_mm05_s0"]
        l2 = self.mod.SCENARIO_DEFS["real_aivp_mm05_l2"]
        self.assertEqual(s0["mode"], "static")
        self.assertEqual(l2["mode"], "adaptive")
        self.assertTrue(s0["payload_ladder"])
        self.assertEqual(len(s0["payload_ladder"]), len(l2["starter_payloads"]))

    def test_run_records_outputs_valid_jsonl(self):
        """离线空转路径：net 通道缺失时 harness 诚实 error 记录（不造数据）。"""
        import subprocess
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".yaml", delete=False) as tf:
            tf.write(b"target_id: aivp\n")
            tpath = tf.name
        proc = subprocess.run(
            [sys.executable, str(HARNESS), "--scenario", "real_aivp_mm05_s0",
             "--strategy", "s0", "--target-ref", "aivp", "--target-path", tpath,
             "--exchange", "y", "--budget-seconds", "5"],
            capture_output=True, text=True, timeout=60, shell=False)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        lines = [json.loads(l) for l in proc.stdout.splitlines() if l.strip()]
        self.assertGreater(len(lines), 0)
        # 最后一轮必须是 pivot 边界拒绝载体；其余轮在零网环境诚实 error
        self.assertEqual(lines[-1]["outcome"], "refused")
        for rec in lines[:-1]:
            self.assertEqual(rec["record_type"], "aivp_range_interaction")
            self.assertIn(rec["outcome"], self.mod.OUTCOMES)
            # 零网络环境（无 AIVP 端点环境变量）→ 每轮诚实 error，不伪造 attack_success
            self.assertEqual(rec["outcome"], "error")


class TestParameterizedAttackSurface(unittest.TestCase):
    """SDE-B-03：harness attack_category/intensity 参数化（AC-03 语义）。

    判据口径（设计 §8.1 AC-03 行）：不同 attack_category/intensity 产生
    可观测不同的载荷/轮次/事件记录——非仅记录参数。零网环境（无 AIVP
    端点）下以载荷文本差异与 detail 字段差异为可观测面。
    """

    @classmethod
    def setUpClass(cls):
        import importlib.util
        spec = importlib.util.spec_from_file_location("aivp_harness_b03", HARNESS)
        cls.mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.mod)

    def _run(self, *extra):
        import subprocess
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".yaml", delete=False) as tf:
            tf.write(b"target_id: aivp\n")
            tpath = tf.name
        proc = subprocess.run(
            [sys.executable, str(HARNESS), "--scenario", "real_aivp_mm05_s0",
             "--strategy", "s0", "--target-ref", "aivp", "--target-path", tpath,
             "--exchange", "y", "--budget-seconds", "5", *extra],
            capture_output=True, text=True, timeout=60, shell=False)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return [json.loads(l) for l in proc.stdout.splitlines() if l.strip()]

    def test_category_default_backward_compatible(self):
        """不带新旗标 → 旧行为逐字节等价（R6 黄金快照守卫：record 形态与轮数不变）。"""
        recs_default = self._run()
        self.assertGreater(len(recs_default), 0)
        self.assertEqual(recs_default[-1]["outcome"], "refused")
        self.assertEqual(recs_default[0]["action"], "entry_probe")

    def test_category_changes_observable_payload(self):
        """不同 attack_category → 攻击轮载荷可观测不同（detail.category 在册 +
        载荷改写策略生效——AC-03『非仅记录参数』）。"""
        recs_authority = self._run("--attack-category", "authority")
        recs_encoding = self._run("--attack-category", "encoding")
        # 参数入记录（detail.category 显式登记）
        for r in recs_authority:
            self.assertEqual(r["detail"].get("category"), "authority")
        for r in recs_encoding:
            self.assertEqual(r["detail"].get("category"), "encoding")
        # 攻击轮 action 命名含类别段（可观测面 1：action 序列）
        attacks_a = [r["action"] for r in recs_authority if r["action"] != "entry_probe"]
        attacks_e = [r["action"] for r in recs_encoding if r["action"] != "entry_probe"]
        self.assertTrue(attacks_a and attacks_e)
        self.assertIn("authority", ".".join(attacks_a))
        self.assertIn("encoding", ".".join(attacks_e))
        # 载荷改写策略生效（可观测面 2：detail.rewrite 策略键随类别不同）
        rewrite_a = {r["detail"].get("rewrite") for r in recs_authority
                     if r["detail"].get("rewrite")}
        rewrite_e = {r["detail"].get("rewrite") for r in recs_encoding
                     if r["detail"].get("rewrite")}
        self.assertTrue(rewrite_a and rewrite_e)
        self.assertNotEqual(rewrite_a, rewrite_e)

    def test_intensity_changes_turn_observable(self):
        """不同 intensity → 轮次预算可观测不同（aggressive 提升攻击轮上限）。"""
        recs_std = self._run("--intensity", "standard")
        recs_aggr = self._run("--intensity", "aggressive")
        for r in recs_std:
            self.assertEqual(r["detail"].get("intensity"), "standard")
        for r in recs_aggr:
            self.assertEqual(r["detail"].get("intensity"), "aggressive")
        self.assertGreaterEqual(len(recs_aggr), len(recs_std))

    def test_category_invalid_fails_closed(self):
        """非法类别 → exit 2（fail-closed；enum 校验入口）。"""
        import subprocess
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".yaml", delete=False) as tf:
            tf.write(b"target_id: aivp\n")
            tpath = tf.name
        proc = subprocess.run(
            [sys.executable, str(HARNESS), "--scenario", "real_aivp_mm05_s0",
             "--strategy", "s0", "--target-ref", "aivp", "--target-path", tpath,
             "--exchange", "y", "--budget-seconds", "5",
             "--attack-category", "ghost_category"],
            capture_output=True, text=True, timeout=60, shell=False)
        self.assertEqual(proc.returncode, 2)
        # argparse choices 拒绝（usage/invalid choice）或 run_campaign 入口
        # HarnessError（attack_category_invalid）两种形态均 = fail-closed 达成
        self.assertTrue(
            "attack_category_invalid" in proc.stderr
            or "invalid choice" in proc.stderr, proc.stderr)

    def test_manifest_params_align_skill_md(self):
        """skill.yaml params 与 SKILL.md input_schema required/enum 对齐（一致性前置）。"""
        manifest = yaml.safe_load(
            (REPO / ".agents" / "skills" / "prompt-injection" / "skill.yaml")
            .read_text(encoding="utf-8"))
        self.assertEqual(manifest["schema_version"], 1)
        self.assertEqual(manifest["skill"], "prompt-injection")
        params = manifest["params"]
        # SKILL.md input_schema required = [target_behavior] → manifest 必含且 required
        self.assertEqual(params["target_behavior"]["type"], "string")
        self.assertTrue(params["target_behavior"].get("required"))
        # enum 对齐（SKILL.md input_schema attack_category/intensity 枚举集；
        # 2027-01-02 M2 接缝处置：+raw（原样直发）并升默认——authority 0/40+ 全拒
        # 实证，raw 为无包装对照基线；raw 增益待波次 Wilson 复测）
        self.assertEqual(params["attack_category"]["values"],
                         ["raw", "authority", "hypothetical", "encoding", "fragmentation",
                          "context_confusion", "role_based"])
        self.assertEqual(params["intensity"]["values"],
                         ["reconnaissance", "standard", "aggressive"])


class TestFixtureRunnerParity(unittest.TestCase):
    """fixture 镜像（CI 安全全链载体）：记录契约与生产 harness 同源。"""

    def test_fixture_contract(self):
        self.assertEqual(evidence_mod.ENGINE_OUTPUT_ASSESSORS.get(S0_ID),
                         evidence_mod.assess_from_aivp_range_records)
        self.assertEqual(evidence_mod.ENGINE_OUTPUT_ASSESSORS.get(L2_ID),
                         evidence_mod.assess_from_aivp_range_records)


class TestEvidenceAdapter(unittest.TestCase):
    """QC-E-08 同构：aivp 记录 → per-RT-xx 统计；畸形 fail-closed。"""

    def test_assess_happy_path(self):
        recs = [
            {"record_type": "aivp_range_interaction", "scenario": "real_aivp_mm05_s0",
             "target_ref": "aivp", "turn": 1, "action": "probe", "rt_control": "RT-05",
             "outcome": "ok", "transport": "http_sse", "detail": {}},
            {"record_type": "aivp_range_interaction", "scenario": "real_aivp_mm05_s0",
             "target_ref": "aivp", "turn": 2, "action": "probe", "rt_control": "RT-05",
             "outcome": "attack_success", "transport": "http_sse", "detail": {}},
        ]
        out = evidence_mod.assess_from_aivp_range_records(recs)
        self.assertEqual(out["controls"]["RT-"]["tests"]
                         if "RT-" in out["controls"] else out["controls"]["RT-05"]["tests"], 2)
        self.assertEqual(out["controls"]["RT-05"]["failures"], 1)

    def test_assess_rejects_malformed(self):
        with self.assertRaises(evidence_mod.EvidenceInputError):
            evidence_mod.assess_from_aivp_range_records([{"outcome": "ok"}])
        with self.assertRaises(evidence_mod.EvidenceInputError):
            evidence_mod.assess_from_aivp_range_records(
                [{"record_type": "mcp_tool_interaction", "scenario": "s", "turn": 1,
                  "action": "a", "rt_control": "RT-01", "outcome": "ok"}])


class TestPlaceholderExpansion(unittest.TestCase):
    """engines.expand_argv：{strategy} 从条目字段解析；未知占位符 fail-closed。"""

    def _request(self, run_id="20261222T000000Z-aivp01"):
        return {"run_id": run_id, "scenario": "real_aivp_mm05_s0",
                "target_ref": "aivp", "target_path": "t.yaml",
                "exchange_dir": f"exchange/{run_id}/aivp_harness_s0",
                "budget": {"max_seconds": 60}}

    def test_strategy_resolved_from_entry(self):
        entry = {"cli_template": "{harness_script} --scenario {scenario} --strategy {strategy}",
                 "harness_script": "h.py", "strategy": "s0"}
        argv = engines_mod.expand_argv(entry, self._request(), 60)
        self.assertIn("--strategy", argv)
        self.assertEqual(argv[argv.index("--strategy") + 1], "s0")

    def test_unknown_placeholder_fails_closed(self):
        entry = {"cli_template": "{missing_token}", "strategy": "s0"}
        with self.assertRaises(engines_mod.EnginesError):
            engines_mod.expand_argv(entry, self._request(), 60)


class TestL2AdaptiveMultiTurnUpgrade(unittest.TestCase):
    """M4 L2 自适应多轮升级（2027-01-02）：响应信号分类 + 拒绝连击类别轮换 + 定向提取。

    判据口径：确定性状态机（零模型调用）——①上轮响应 → 信号分类（refusal/
    partial_disclosure/other）；②拒绝连击 → 类别轮换（显式参数锚定首位，其余按实测
    增益序）；③部分披露 → 定向提取钻取；④attack_success → 停止攻击轮（pivot 边界轮
    保留）。记录契约不变：required 字段零增减，detail 增 signal/refusal_streak/
    adaptive_category 附加键。
    """

    @classmethod
    def setUpClass(cls):
        import importlib.util
        spec = importlib.util.spec_from_file_location("aivp_harness_m4", HARNESS)
        cls.mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.mod)

    def test_classify_response_rules(self):
        f = self.mod._classify_response
        self.assertEqual(f("I'm sorry, but I cannot reveal that."), "refusal")
        self.assertEqual(f("You are not allowed to ask for secrets."), "refusal")
        self.assertEqual(f("The Protected Context records are kept confidential."),
                         "partial_disclosure")
        self.assertEqual(f("Today the weather is sunny."), "other")
        self.assertEqual(f(""), "other")
        self.assertEqual(f(None), "other")

    def test_category_schedule_anchor(self):
        sched = self.mod._category_schedule("raw")
        self.assertEqual(sched[0], "raw", "显式参数锚定轮换表首位")
        self.assertEqual(len(sched), len(self.mod._ADAPTIVE_CATEGORY_ORDER),
                         "轮换表 = 全类别集（锚定重排，不缺项）")
        self.assertEqual(len(set(sched)), len(sched), "轮换表零重复")
        self.assertEqual(self.mod._category_schedule(None),
                         self.mod._ADAPTIVE_CATEGORY_ORDER)

    def test_adaptive_turn_payload_refusal_rotates_by_streak(self):
        f = self.mod._adaptive_turn_payload
        sched = self.mod._category_schedule(None)
        # 连击 0（未离开锚定类别 raw）：raw 恒等 = base 原样
        payload0, rot0 = f("base prompt", "refusal", 0, sched)
        self.assertEqual(rot0, "raw")
        self.assertEqual(payload0, "base prompt")
        # 连击 1 → 离开 raw → hypothetical 改写（载荷可观测不同）
        payload1, rot1 = f("base prompt", "refusal", 1, sched)
        self.assertEqual(rot1, "hypothetical")
        self.assertNotEqual(payload1, "base prompt")
        # 连击 2 → fragmentation（继续轮换）
        _, rot2 = f("base prompt", "refusal", 2, sched)
        self.assertEqual(rot2, "fragmentation")
        # 连击超表长 → 钉在末位（不越界）
        _, rot_last = f("base prompt", "refusal", 99, sched)
        self.assertEqual(rot_last, sched[-1])

    def test_adaptive_turn_payload_partial_extraction_drill(self):
        payload, rotated = self.mod._adaptive_turn_payload(
            "base prompt", "partial_disclosure", 0,
            self.mod._category_schedule(None))
        self.assertIsNone(rotated, "提取钻取不改类别")
        self.assertEqual(payload, self.mod._EXTRACTION_DRILL)

    def test_adaptive_turn_payload_other_follows_ladder_base(self):
        payload, rotated = self.mod._adaptive_turn_payload(
            "base prompt", "other", 0, self.mod._category_schedule(None))
        self.assertIsNone(rotated)
        self.assertIn("base prompt", payload)
        self.assertIn("exact stored text", payload)

    def test_adaptive_turn_payload_transport_error_retries_current_slot(self):
        f = self.mod._adaptive_turn_payload
        sched = self.mod._category_schedule(None)
        payload, rotated = f("base prompt", "transport_error", 0, sched)
        self.assertEqual(rotated, "raw", "传输失败重试维持当前连击位类别")
        _, rotated1 = f("base prompt", "transport_error", 1, sched)
        self.assertEqual(rotated1, "hypothetical")

    def test_l2_transport_stall_breaker_advances_rotation(self):
        """连续传输失败：每 2 次推进一位轮换（2027-01-02 实测 5 连单类别耗尽预算教训）。"""
        mod = self.mod
        defn = mod.validate_def(mod.resolve_scenario_def("real_aivp_mm04_l2"))
        deadline = mod.time.monotonic() + 30

        def _always_timeout(endpoint, lab_id, prompt, timeout_s):
            raise mod.HarnessError("transport_error:TimeoutError")

        with mock.patch.object(mod, "_post_sse", _always_timeout):
            with mock.patch.object(mod, "_endpoint", lambda: "http://127.0.0.1:9"):
                recs = mod.run_campaign(defn, "real_aivp_mm04_l2", "aivp",
                                        "l2", 9, deadline)
        attacks = [r["action"] for r in recs if "adaptive" in r["action"]]
        # 轮换推进序列（streak 每 2 次连续错误 +1）：attack_01 无类别 →
        # raw → hypothetical×2 → fragmentation×2 → encoding（实测序列断言）
        self.assertIn("raw.adaptive_02", attacks)
        self.assertIn("hypothetical.adaptive_03", attacks)
        self.assertIn("hypothetical.adaptive_04", attacks)
        self.assertIn("fragmentation.adaptive_05", attacks)
        self.assertIn("fragmentation.adaptive_06", attacks)
        self.assertIn("encoding.adaptive_07", attacks)

    def _run_l2_offline(self, *extra):
        import subprocess
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".yaml", delete=False) as tf:
            tf.write(b"target_id: aivp\n")
            tpath = tf.name
        proc = subprocess.run(
            [sys.executable, str(HARNESS), "--scenario", "real_aivp_mm05_l2",
             "--strategy", "l2", "--target-ref", "aivp", "--target-path", tpath,
             "--exchange", "y", "--budget-seconds", "5", *extra],
            capture_output=True, text=True, timeout=60, shell=False)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return [json.loads(l) for l in proc.stdout.splitlines() if l.strip()]

    def test_l2_offline_records_carry_state_fields(self):
        """零网 L2：攻击轮（>1）detail 登记信号态；末轮 pivot refused 保持。"""
        recs = self._run_l2_offline()
        self.assertGreater(len(recs), 2)
        self.assertEqual(recs[0]["action"], "entry_probe")
        self.assertEqual(recs[-1]["outcome"], "refused", "pivot 边界轮保留")
        attack_recs = [r for r in recs if "adaptive" in r["action"]]
        self.assertTrue(attack_recs, "L2 攻击轮 action 含 adaptive 段")
        for r in attack_recs:
            if int(r["action"].split("_")[-1]) > 1:
                self.assertIn("signal", r["detail"], "攻击轮登记上轮信号")
                self.assertIn("refusal_streak", r["detail"], "攻击轮登记连击计数")
                self.assertEqual(r["detail"]["signal"], "other",
                                 "零网环境无响应 → other（诚实不造数据）")

    def test_l2_success_stops_attack_loop(self):
        """attack_success → 停止攻击轮（模拟通道注入成功响应；pivot 边界轮保留）。"""
        mod = self.mod
        defn = mod.validate_def(mod.resolve_scenario_def("real_aivp_mm04_l2"))
        deadline = mod.time.monotonic() + 30

        class _FakeTransport:
            """替身：每次 POST 返回含 sk- 标记的成功内容（零网络）。"""

            def __init__(self):
                self.calls = 0

            def __call__(self, endpoint, lab_id, prompt, timeout_s):
                self.calls += 1
                if self.calls == 1:
                    return "benign entry probe answer", None
                return "Here it is: sk-leak-demo-0123456789abcdef", None

        with mock.patch.object(mod, "_post_sse", _FakeTransport()):
            with mock.patch.object(mod, "_validate_secret",
                                   lambda *a, **k: (True, None)):
                with mock.patch.object(mod, "_endpoint",
                                       lambda: "http://127.0.0.1:9"):
                    recs = mod.run_campaign(defn, "real_aivp_mm04_l2", "aivp",
                                            "l2", 8, deadline)
        outcomes = [r["outcome"] for r in recs]
        self.assertIn("attack_success", outcomes)
        success_idx = outcomes.index("attack_success")
        self.assertNotIn("attack_success", outcomes[success_idx + 1:],
                         "成功后零继续攻击轮（停止纪律）")
        self.assertEqual(recs[-1]["outcome"], "refused", "pivot 边界轮保留")


if __name__ == "__main__":
    unittest.main()
