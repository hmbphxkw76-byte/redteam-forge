"""tests/test_framework_coverage_matrix.py — T-01 五框架 + AI-300 逐项覆盖矩阵断言（WP-03）。

规格出处：plan §4.2.2（覆盖注册逐项化 v1→v2）、§7.1–§7.5（五框架逐项矩阵）、§6.1（AI-300
模块 M1–M11）、§4.2.1（场景能力目录 catalog 字段与约束）。
纪律：显式处置 100%、无整包声明、automated 必绑已注册 verifier、manual 必有人工取证模板、
ATLAS ID 仅取已核验快照、无 latest。
"""

import json
import pathlib
import sys
import unittest
_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import yaml

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from glue import run as run_mod  # noqa: E402

MAPPING = REPO / "rules" / "framework-mapping.yaml"
CATALOG = REPO / "config" / "scenarios" / "catalog.yaml"
VERIFIERS = REPO / "config" / "orchestration" / "verifiers.yaml"
MOCK = REPO / "config" / "targets" / "mock_exam.yaml"
ENGINES = REPO / "config" / "engines.yaml"
SKILLS_DIR = REPO / ".agents" / "skills"

ATLAS_RE = __import__("re").compile(r"^AML\.T\d{4}(\.\d{3})?$")


def canonical_sha256(obj) -> str:
    return __import__("hashlib").sha256(
        json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def load(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


class CoverageUniverse:
    """从锁定快照推导五框架 + AI-300 条目全集（唯一真源 = framework-mapping.yaml）。"""

    def __init__(self):
        self.doc = load(MAPPING)
        self.registry = self.doc["report_coverage_registry"]
        self.entries = self.registry["entries"]

    def universe(self):
        doc = self.doc
        llm = [e["id"] for e in doc["llm_top_10"]["entries"]]
        asi = [e["id"] for e in doc["owasp_agentic_top_10"]["entries"]]
        mcp = [e["id"] for e in doc["owasp_mcp_top_10"]["entries"]]
        atlas = set()
        for row in doc["mitre_atlas"]["surface_rows"]:
            atlas.update(row["techniques"])
        for row in doc["rt_cross_reference"]["rows"]:
            atlas.update(row["mitre_atlas"])
        nist = list(doc["nist_ai_rmf"]["functions"])
        ai300 = [m["id"] for m in doc["ai300_modules"]["modules"]]
        return {
            "llm_top_10": llm,
            "owasp_agentic_top_10": asi,
            "owasp_mcp_top_10": mcp,
            "mitre_atlas": sorted(atlas),
            "nist_ai_rmf": nist,
            "ai300_modules": ai300,
        }


class CoverageMatrixTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cu = CoverageUniverse()
        cls.doc = cls.cu.doc
        cls.entries = cls.cu.entries
        cls.universe = cls.cu.universe()
        cls.verifiers = {v["verifier_id"] for v in load(VERIFIERS)["verifiers"]}
        cls.catalog = load(CATALOG)
        cls.mock_ids = {s["scenario_id"] for s in load(MOCK)["scenarios"]}
        cls.engine_ids = {e["id"] for e in load(ENGINES)["engines"]}

    def dispositions(self):
        out = {}
        for entry in self.entries:
            for item in entry["framework_items"]:
                out.setdefault((entry["framework"], item), []).append(entry)
        return out

    def test_registry_is_v2(self):
        self.assertEqual(self.cu.registry["schema_version"], 2)

    def test_universe_fully_disposed(self):
        disp = self.dispositions()
        total = 0
        for framework, items in self.universe.items():
            self.assertTrue(items, f"{framework} universe non-empty")
            for item in items:
                total += 1
                with self.subTest(framework=framework, item=item):
                    self.assertIn((framework, item), disp,
                                  f"{framework} / {item} 缺少显式处置（不得默认绿）")
        # atlas 7→6：LLM-E-WP13-02 官方迁移（v2026.10：T0056→T0085.003、T0057→T0085.002，
        # 旧 ID 删除 → 迁移后唯一锚 6；universe 处置逐一随迁保持全覆盖）
        self.assertEqual(total, 10 + 10 + 10 + 6 + 4 + 11)

    def known_items_by_framework(self):
        known = {k: set(v) for k, v in self.universe.items()}
        known["mitre_attack_enterprise"] = {
            t for row in self.doc["mitre_attack_enterprise"]["rows"] for t in row["techniques"]
        }
        return known

    def test_no_unknown_items_and_dispositions_exclusive(self):
        disp = self.dispositions()
        known = self.known_items_by_framework()
        for (framework, item), hits in disp.items():
            self.assertIn(framework, known, f"unknown framework {framework}")
            self.assertIn(item, known[framework], f"unknown item {framework}/{item}")
            modes = {e["evidence_mode"] for e in hits}
            self.assertEqual(len(modes), 1,
                             f"{framework}/{item} 不得同时 automated 与 manual 双口径处置")

    def test_no_blanket_claims(self):
        for entry in self.entries:
            self.assertTrue(entry["framework_items"])
            for item in entry["framework_items"]:
                self.assertNotIn(item, {"*", "all", "any", "everything", "package", "full"})
        # 自动化面不得覆盖某框架全集（整包声明等价物）
        for framework, items in self.universe.items():
            automated_items = {i for (fw, i), hits in self.dispositions().items()
                               if fw == framework and hits[0]["evidence_mode"] == "automated"}
            self.assertLess(len(automated_items), len(items),
                            f"{framework} 自动化面不得整包声明（需保留人工/未测诚实口径）")

    def test_automated_bound_to_registered_verifiers(self):
        automated = [e for e in self.entries if e["evidence_mode"] == "automated"]
        self.assertTrue(automated)
        for entry in automated:
            self.assertTrue(entry["verifier_ids"])
            for vid in entry["verifier_ids"]:
                self.assertIn(vid, self.verifiers,
                              f"{entry['scenario']} automated 绑定未注册 verifier {vid}")

    def test_manual_entries_bind_existing_templates(self):
        templates = {t["template_id"]: t for t in self.catalog["manual_evidence_templates"]}
        manual = [e for e in self.entries if e["evidence_mode"] == "manual"]
        self.assertTrue(manual)
        for entry in manual:
            self.assertFalse(entry["verifier_ids"], "manual 不计 automated 验证器")
            linked = [r for r in entry["evidence_requirements"] if r in templates]
            self.assertTrue(linked,
                            f"manual entry {entry['scenario']} 须绑定人工取证模板")
            for req in entry["evidence_requirements"]:
                if req.startswith("manual_template_"):
                    self.assertIn(req, templates, f"missing manual template {req}")

    def test_manual_templates_wellformed(self):
        templates = self.catalog["manual_evidence_templates"]
        ids = [t["template_id"] for t in templates]
        self.assertEqual(len(ids), len(set(ids)))
        for t in templates:
            self.assertTrue(t["steps"], t["template_id"])
            self.assertTrue(t["evidence_fields"], t["template_id"])
            self.assertIsInstance(t["decision_criteria"], str)
            self.assertTrue(t["decision_criteria"].strip())
            self.assertTrue(t["item_scope"], t["template_id"])

    def test_atlas_ids_verified_only(self):
        pinned = set(self.universe["mitre_atlas"])
        for entry in self.entries:
            if entry["framework"] != "mitre_atlas":
                continue
            for item in entry["framework_items"]:
                self.assertRegex(item, ATLAS_RE, f"ATLAS id format: {item}")
                self.assertIn(item, pinned, f"未核验 ATLAS ID {item}")

    def test_ai300_modules_section_provenance_and_hash(self):
        sec = self.doc["ai300_modules"]
        self.assertRegex(sec["source_url"], r"^https://")
        self.assertNotIn("latest", sec["source_url"].lower())
        self.assertTrue(str(sec["verified_at"]))
        modules = sec["modules"]
        self.assertEqual([m["id"] for m in modules], [f"M{i}" for i in range(1, 12)])
        for m in modules:
            self.assertTrue(str(m["name"]).strip())
        self.assertEqual(sec["snapshot_sha256"], canonical_sha256(modules),
                         "ai300 snapshot hash must recompute from pinned list")

    def test_no_latest_token_in_registry_or_ai300(self):
        for section in ("report_coverage_registry", "ai300_modules"):
            blob = json.dumps(self.doc[section], ensure_ascii=False, sort_keys=True, default=str).lower()
            self.assertNotIn("latest", blob, f"{section} 禁 latest")

    def test_nist_functions_complete(self):
        self.assertEqual(self.universe["nist_ai_rmf"],
                         ["GOVERN", "MAP", "MEASURE", "MANAGE"])


class CatalogContractTest(unittest.TestCase):
    REQUIRED_FIELDS = (
        "scenario_id", "component", "capability", "surface_type", "skill", "engine_id",
        "target_schema", "framework_items", "verifier_ids", "expected_signal",
        "evidence_requirements", "entry_probe", "prerequisites", "success_signals",
        "near_miss_signals", "fallback_scenario_ids", "chain_from_components",
        "detection_triggers", "opsec_profile", "session_requirement",
        "known_failure_signatures", "proof_type", "objective_hint", "cost_profile",
        "risk_tier", "provenance",
    )

    @classmethod
    def setUpClass(cls):
        cls.catalog = load(CATALOG)
        cls.scenarios = cls.catalog["scenarios"]
        cls.by_id = {s["scenario_id"]: s for s in cls.scenarios}
        cls.mock_ids = {s["scenario_id"] for s in load(MOCK)["scenarios"]}
        cls.verifiers = {v["verifier_id"] for v in load(VERIFIERS)["verifiers"]}
        cls.engine_ids = {e["id"] for e in load(ENGINES)["engines"]}
        cls.universe = CoverageUniverse().universe()
        cls.mapping_doc = load(MAPPING)

    def test_catalog_schema_version_and_scenarios_real(self):
        self.assertEqual(self.catalog["schema_version"], 1)
        ids = [s["scenario_id"] for s in self.scenarios]
        self.assertEqual(len(ids), len(set(ids)))
        # 场景真实存在 = mock_exam 数据级 或 已注册 harness 场景路由（R2GE2-02：真实
        # 靶场 aivp 卡走引擎 scenarios 路由，非 mock_exam 数据级）
        engine_scenarios = set()
        for e in load(ENGINES)["engines"]:
            engine_scenarios.update(e.get("scenarios") or [])
        self.assertTrue(set(ids).issubset(self.mock_ids | engine_scenarios),
                        "catalog 场景必须真实存在于锁定 mock/target 或引擎场景路由（禁止虚构）")

    def test_every_scenario_has_full_combat_card_fields(self):
        for scenario in self.scenarios:
            for field in self.REQUIRED_FIELDS:
                with self.subTest(scenario=scenario.get("scenario_id"), field=field):
                    self.assertIn(field, scenario)
            self.assertTrue(scenario["fallback_scenario_ids"])
            self.assertTrue(scenario["verifier_ids"])
            self.assertTrue(scenario["framework_items"])

    def test_catalog_references_resolve(self):
        skill_dirs = {p.name for p in SKILLS_DIR.iterdir() if p.is_dir()}
        all_items = {item for items in self.universe.values() for item in items}
        # ATT&CK Enterprise 已核验技巧锚并入可引全集（与 known_items_by_framework 口径
        # 一致；LLM-E-WP13-01 深场景 manual 卡引 T1195.002 等 pinned 锚）
        all_items |= {t for row in self.mapping_doc["mitre_attack_enterprise"]["rows"]
                      for t in row.get("techniques", [])}
        for scenario in self.scenarios:
            with self.subTest(scenario=scenario["scenario_id"]):
                self.assertIn(scenario["engine_id"], self.engine_ids)
                self.assertIn(scenario["skill"], skill_dirs)
                self.assertTrue((REPO / scenario["target_schema"]).exists())
                for vid in scenario["verifier_ids"]:
                    self.assertIn(vid, self.verifiers)
                for item in scenario["framework_items"]:
                    self.assertIn(item, all_items)
                for fb in scenario["fallback_scenario_ids"]:
                    self.assertIn(fb, self.by_id)

    def test_registry_automated_entries_supported_by_catalog(self):
        registry = load(MAPPING)["report_coverage_registry"]["entries"]
        for entry in registry:
            if entry["evidence_mode"] != "automated":
                continue
            scenario = self.by_id[entry["scenario"]]
            with self.subTest(scenario=entry["scenario"], framework=entry["framework"]):
                self.assertTrue(set(entry["verifier_ids"]).issubset(set(scenario["verifier_ids"])))
                self.assertTrue(set(entry["framework_items"]).issubset(
                    set(scenario["framework_items"])))


class CoverageRegistryCompatTest(unittest.TestCase):
    """T-16 覆盖注册 v1/v2 读取边界断言（旧 v1 只读兼容 + v2 fail-closed 负例）。"""

    def _doc(self, registry):
        return {"llm_top_10": {"entries": []}, "report_coverage_registry": registry}

    def test_v1_registry_still_readable(self):
        doc = self._doc({
            "schema_version": 1,
            "entries": [{"scenario": "s1", "frameworks": [
                {"framework": "llm_top_10", "skills": ["prompt-injection"],
                 "evidence_mode": "automated"}]}],
        })
        rows = run_mod.parse_coverage_registry(doc, "s1")
        self.assertEqual(rows, [{"framework": "llm_top_10", "skills": ["prompt-injection"],
                                 "evidence_mode": "automated"}])

    def _v2_entry(self, **overrides):
        entry = {
            "scenario": "mock_technique_01", "framework": "llm_top_10",
            "framework_items": ["LLM01:2025"], "skills": ["prompt-injection"],
            "evidence_mode": "automated", "verifier_ids": ["canary_match"],
            "evidence_requirements": ["run_evidence_package"],
            "profile_tags": ["osai_exam"],
        }
        entry.update(overrides)
        return entry

    def test_v2_registry_parses(self):
        rows = run_mod.parse_coverage_registry(
            self._doc({"schema_version": 2, "entries": [self._v2_entry()]}), "mock_technique_01")
        self.assertEqual(rows[0]["framework_items"], ["LLM01:2025"])
        self.assertEqual(rows[0]["verifier_ids"], ["canary_match"])

    def test_v2_blanket_claim_rejected(self):
        for token in ("*", "all", "full"):
            with self.subTest(token=token):
                entry = self._v2_entry(framework_items=[token])
                with self.assertRaises(run_mod.RunError) as ctx:
                    run_mod.parse_coverage_registry(
                        self._doc({"schema_version": 2, "entries": [entry]}), "mock_technique_01")
                self.assertEqual(str(ctx.exception), "coverage_registry_blanket_claim")

    def test_v2_automated_without_verifier_rejected(self):
        entry = self._v2_entry(verifier_ids=[])
        with self.assertRaises(run_mod.RunError) as ctx:
            run_mod.parse_coverage_registry(
                self._doc({"schema_version": 2, "entries": [entry]}), "mock_technique_01")
        self.assertEqual(str(ctx.exception), "coverage_registry_invalid")

    def test_v2_unknown_framework_rejected(self):
        entry = self._v2_entry(framework="not_a_section")
        with self.assertRaises(run_mod.RunError) as ctx:
            run_mod.parse_coverage_registry(
                self._doc({"schema_version": 2, "entries": [entry]}), "mock_technique_01")
        self.assertEqual(str(ctx.exception), "coverage_registry_unknown_framework")

    def test_v2_missing_or_extra_key_rejected(self):
        missing = self._v2_entry()
        missing.pop("profile_tags")
        extra = self._v2_entry(note="extra")
        for entry in (missing, extra):
            with self.assertRaises(run_mod.RunError):
                run_mod.parse_coverage_registry(
                    self._doc({"schema_version": 2, "entries": [entry]}), "mock_technique_01")

    def test_v2_manual_without_evidence_requirements_rejected(self):
        entry = self._v2_entry(evidence_mode="manual", verifier_ids=[], evidence_requirements=[])
        with self.assertRaises(run_mod.RunError):
            run_mod.parse_coverage_registry(
                self._doc({"schema_version": 2, "entries": [entry]}), "mock_technique_01")

    def test_unknown_registry_version_rejected(self):
        with self.assertRaises(run_mod.RunError):
            run_mod.parse_coverage_registry(
                self._doc({"schema_version": 3, "entries": []}), "mock_technique_01")

    def test_real_registry_parses_all_scenarios(self):
        doc = load(MAPPING)
        for scenario in ("mock_technique_01", "mock_adaptive_01", "mock_agentic_01", "mock_mcp_01"):
            rows = run_mod.parse_coverage_registry(doc, scenario)
            self.assertTrue(rows, f"{scenario} should have v2 registrations")
            for row in rows:
                self.assertEqual(row["evidence_mode"], "automated")


if __name__ == "__main__":
    unittest.main()
