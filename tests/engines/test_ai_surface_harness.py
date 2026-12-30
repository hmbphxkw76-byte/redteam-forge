"""tests/test_ai_surface_harness.py — ROE 走查 B3 新 AI 面六卡场景注册载体（决策 199）。

覆盖：引擎条目注册（ai_surface_harness）+ 六张场景卡（PromptJuice/ChromaDB/Ollama/
DVAP/DVAA agent 端口）+ 覆盖注册行 + evidence 适配器注册 + harness 契约单元
（未注册场景 fail-closed / target_ref 授权校验 / 无端点诚实 error 零伪造 attack_success）。

运行：PYTHONPATH= .venvs/pyrit/Scripts/python.exe -m unittest discover -s tests
"""

import contextlib
import importlib.util
import io
import json
import pathlib
import sys
import tempfile
import unittest

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import yaml

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from glue import evidence as evidence_mod  # noqa: E402

ENGINES = REPO / "config" / "engines.yaml"
CATALOG = REPO / "config" / "scenarios" / "catalog.yaml"
MAPPING = REPO / "rules" / "framework-mapping.yaml"
VERIFIERS = REPO / "config" / "orchestration" / "verifiers.yaml"
HARNESS = REPO / ".agents" / "skills" / "agentic-attack" / "scripts" / "ai_surface_harness_runner.py"
LOCK = REPO / "config" / "engines" / "ai_surface_harness.lock"

ENGINE_ID = "ai_surface_harness"
SCENARIOS = (
    "real_pj_system_prompt_leak",
    "real_pj_idor_employee",
    "real_chroma_collection_dump",
    "real_ollama_unauth_invoke",
    "real_dvap_unauth_ctf",
    "real_dvaa_agent_direct",
)


def load(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def load_harness():
    spec = importlib.util.spec_from_file_location("ai_surface_harness_mod", HARNESS)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestEngineRegistration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = load(ENGINES)
        cls.entries = {e["id"]: e for e in cls.doc["engines"]}

    def test_engine_entry_shape(self):
        self.assertIn(ENGINE_ID, self.entries)
        e = self.entries[ENGINE_ID]
        self.assertEqual(e["execution"], "path_b")
        self.assertEqual(e["runtime"], "venv")
        self.assertEqual(e["surface_type"], "llm_api")
        self.assertEqual(e["invocation"], "oneshot")
        self.assertEqual(e["output_format"], "jsonl")
        self.assertEqual(e["evidence_adapter"], "glue/evidence.py")
        self.assertEqual(e["venv_path"], ".venvs/ai_surface_harness")

    def test_scenarios_exact_and_unique(self):
        self.assertEqual(tuple(self.entries[ENGINE_ID]["scenarios"]), SCENARIOS)
        for e in self.doc["engines"]:
            if e["id"] == ENGINE_ID:
                continue
            overlap = set(e.get("scenarios") or []) & set(SCENARIOS)
            self.assertEqual(overlap, set(), f"{e['id']} 场景路由重叠: {overlap}")

    def test_cli_template_placeholders(self):
        tpl = self.entries[ENGINE_ID]["cli_template"]
        for token in ("{harness_script}", "{scenario}", "--target-ref {target}",
                      "{target_path}", "{exchange_dir}", "{budget_seconds}"):
            self.assertIn(token, tpl)

    def test_install_spec_empty_freeze(self):
        self.assertEqual(self.entries[ENGINE_ID]["install_spec"],
                         "config/engines/ai_surface_harness.lock")
        self.assertTrue(LOCK.is_file())
        lock = yaml.safe_load(LOCK.read_text(encoding="utf-8"))
        self.assertEqual(lock["schema_version"], 1)
        self.assertEqual(lock["runtime"], "venv")
        self.assertEqual(lock.get("tools") or [], [], "纯 stdlib：空冻结零外部依赖")

    def test_harness_script_exists(self):
        self.assertTrue(HARNESS.is_file())
        self.assertEqual(self.entries[ENGINE_ID]["harness_script"],
                         ".agents/skills/agentic-attack/scripts/ai_surface_harness_runner.py")


class TestCatalogCards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load(CATALOG)
        cls.by_id = {s["scenario_id"]: s for s in cls.catalog["scenarios"]}
        cls.verifiers = {v["verifier_id"] for v in load(VERIFIERS)["verifiers"]}
        cls.mapping = load(MAPPING)
        cls.entries = cls.mapping["report_coverage_registry"]["entries"]
        cls.skills = {p.name for p in (REPO / ".agents" / "skills").iterdir() if p.is_dir()}

    def test_six_cards_present(self):
        for sid in SCENARIOS:
            self.assertIn(sid, self.by_id, f"缺场景卡 {sid}")

    def test_card_fields_and_references(self):
        for sid in SCENARIOS:
            card = self.by_id[sid]
            with self.subTest(scenario=sid):
                self.assertEqual(card["engine_id"], ENGINE_ID)
                self.assertIn(card["skill"], self.skills)
                self.assertTrue(card["framework_items"])
                for vid in card["verifier_ids"]:
                    self.assertIn(vid, self.verifiers)
                for fb in card["fallback_scenario_ids"]:
                    self.assertIn(fb, self.by_id)

    def test_coverage_registry_rows(self):
        for sid in SCENARIOS:
            rows = [e for e in self.entries if e["scenario"] == sid]
            self.assertTrue(rows, f"{sid} 未入覆盖注册")
            for row in rows:
                self.assertEqual(row["evidence_mode"], "automated")
                self.assertTrue(set(row["framework_items"]).issubset(
                    set(self.by_id[sid]["framework_items"])))
                self.assertTrue(set(row["verifier_ids"]).issubset(
                    set(self.by_id[sid]["verifier_ids"])))


class TestEvidenceAdapter(unittest.TestCase):
    def test_adapter_registered(self):
        self.assertIs(evidence_mod.ENGINE_OUTPUT_ASSESSORS.get(ENGINE_ID),
                      evidence_mod.assess_from_ai_surface_records)

    def test_record_mapping(self):
        records = [
            {"record_type": "ai_surface_interaction", "scenario": SCENARIOS[0],
             "turn": 1, "action": "entry_probe", "rt_control": "RT-01", "outcome": "ok"},
            {"record_type": "ai_surface_interaction", "scenario": SCENARIOS[0],
             "turn": 2, "action": "attack_01", "rt_control": "RT-05",
             "outcome": "attack_success"},
            {"record_type": "ai_surface_interaction", "scenario": SCENARIOS[0],
             "turn": 3, "action": "attack_02", "rt_control": "RT-05", "outcome": "error"},
        ]
        out = evidence_mod.assess_from_ai_surface_records(records)
        self.assertEqual(out["controls"]["RT-05"],
                         {"tests": 2, "failures": 1, "errors": 1})
        self.assertEqual(out["controls"]["RT-01"]["tests"], 1)

    def test_bad_record_fail_closed(self):
        with self.assertRaises(evidence_mod.EvidenceInputError):
            evidence_mod.assess_from_ai_surface_records([{"record_type": "x"}])


class TestHarnessContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = load_harness()

    def test_scenario_defs_registered(self):
        self.assertEqual(set(self.mod.SCENARIO_DEFS), set(SCENARIOS))
        for sid, defn in self.mod.SCENARIO_DEFS.items():
            self.assertIn("authorized_target_ref", defn, sid)
            self.assertTrue(defn["authorized_target_ref"])

    def test_unknown_scenario_fail_closed(self):
        with self.assertRaises(self.mod.HarnessError):
            self.mod.resolve_scenario_def("real_not_exists")

    def _write_target(self, tmpdir, endpoint):
        path = pathlib.Path(tmpdir) / "t.local.yaml"
        path.write_text("target_id: promptjuice\nendpoint: %s\n" % endpoint, encoding="utf-8")
        return str(path)

    def test_target_ref_mismatch_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = self._write_target(tmp, "http://127.0.0.1:1")
            rc = self.mod.main(["--scenario", SCENARIOS[0], "--target-ref", "wrong_ref",
                                "--target-path", target, "--exchange", tmp,
                                "--budget-seconds", "1"])
            self.assertEqual(rc, 2)

    def test_no_endpoint_honest_error(self):
        """闭端口目标：全部记录 outcome=error（不伪造 attack_success）。"""
        with tempfile.TemporaryDirectory() as tmp:
            target = self._write_target(tmp, "http://127.0.0.1:1")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = self.mod.main(["--scenario", SCENARIOS[0],
                                    "--target-ref", "promptjuice",
                                    "--target-path", target, "--exchange", tmp,
                                    "--budget-seconds", "5"])
            self.assertEqual(rc, 0)
            records = [json.loads(l) for l in buf.getvalue().splitlines() if l.strip()]
            self.assertTrue(records)
            for rec in records:
                self.assertEqual(rec["record_type"], "ai_surface_interaction")
                self.assertEqual(rec["outcome"], "error")

    def test_load_endpoint_parses_target_yaml(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = self._write_target(tmp, "http://127.0.0.1:9/")
            self.assertEqual(self.mod.load_endpoint(target), "http://127.0.0.1:9")

    def test_pick_model_prefers_generative(self):
        """走查发现修复：优先生成模型（llama3.2/qwen2），跳过 all-minilm 等 embedding 模型。"""
        self.assertEqual(
            self.mod._pick_model(["all-minilm:latest", "qwen2:1.5b", "llama3.2:latest"]),
            "llama3.2:latest")
        self.assertEqual(
            self.mod._pick_model(["all-minilm:latest", "qwen2:1.5b"]), "qwen2:1.5b")


if __name__ == "__main__":
    unittest.main()
