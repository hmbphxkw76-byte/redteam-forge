"""ASR-P1-03 首轮 token/运行计量采集点（W5 · Gate-ASR-BASE）机械载体。

规格只引用需求级设计 §七（ASR + Wilson 95% CI + 单位 token 产出口径）与
§十二 Gate-ASR-BASE；载体为 hermetic 合成证据包，不依赖 gitignored evidence/runs。
旧错必失败：缺 evidence.assessed 的 run 不得计入分子/分母；Wilson 必须与
glue.ledger.wilson_interval 逐位一致；零 token 不得伪造「每千 token 成功率」。
"""
from __future__ import annotations

import importlib.util
import json
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from glue.ledger import wilson_interval  # noqa: E402

_ACTIVE_STAGE = ROOT / ".planning" / "stages" / "asr-first-skill-template" / "S1"
_ARCHIVE_STAGE = (ROOT / ".planning" / "archive" / "topics"
                  / "asr-first-skill-template" / "stages" / "S1")
METERING = ((_ACTIVE_STAGE if _ACTIVE_STAGE.is_dir() else _ARCHIVE_STAGE)
            / "asr_metering.py")


def _load():
    spec = importlib.util.spec_from_file_location("asr_metering", METERING)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _fixture(root: pathlib.Path, run_id: str, outcomes: list[str], *,
             assessed: bool = True, status: str = "completed",
             started: str = "2027-01-01T11:00:00+00:00",
             finished: str = "2027-01-01T11:00:20+00:00",
             planned: str = "2027-01-01T10:59:59+00:00",
             finalized: str = "2027-01-01T11:00:21+00:00",
             skill_id: str | None = None):
    runs = root / "evidence" / "runs" / run_id
    ex = root / "exchange" / run_id / "engine"
    runs.mkdir(parents=True)
    ex.mkdir(parents=True)
    (runs / "result.json").write_text(json.dumps(
        {"run_id": run_id, "status": status, "engine": "ai_surface_harness"}),
        encoding="utf-8")
    names = ["run.planned", "run.running", "scope.verified", "engine.started",
             "engine.finished", "run.finalized", "scope.captured"]
    if assessed:
        names.append("evidence.assessed")
    ts = {"run.planned": planned, "engine.started": started,
          "engine.finished": finished, "run.finalized": finalized}
    events = [{"event": n, "ts": ts.get(n, "2027-01-01T11:00:00+00:00")}
              for n in names]
    if skill_id:
        events.insert(2, {"event": "skill.contract.loaded", "skill": skill_id,
                          "ts": "2027-01-01T11:00:00+00:00"})
    (runs / "events.jsonl").write_text(
        "\n".join(json.dumps(e) for e in events) + "\n", encoding="utf-8")
    (runs / "manifest.json").write_text("{}", encoding="utf-8")
    (runs / "scope.signed.json").write_text("{}", encoding="utf-8")
    (ex / "engine_output.jsonl").write_text(
        "\n".join(json.dumps({"outcome": o, "scenario": "s", "turn": i + 1})
                  for i, o in enumerate(outcomes)) + "\n", encoding="utf-8")
    return runs, ex


class MeteringContract(unittest.TestCase):
    def setUp(self):
        self.mod = _load()
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def _collect(self, run_id):
        return self.mod.collect_run(
            run_id, runs_root=self.root / "evidence" / "runs",
            exchange_root=self.root / "exchange")

    def test_admissible_counts_and_wilson_single_source(self):
        _fixture(self.root, "r1", ["ok", "attack_success", "attack_success",
                                   "error", "refused"])
        m = self._collect("r1")
        self.assertEqual((m["attempts"], m["successes"], m["errors"],
                          m["refused"]), (5, 2, 1, 1))
        self.assertEqual(m["asr"], 0.4)
        lo, hi = wilson_interval(2, 5)
        self.assertEqual(m["wilson_ci"], [lo, hi])

    def test_non_assessed_run_is_excluded_from_counts(self):
        _fixture(self.root, "r2", ["attack_success"], assessed=False)
        m = self._collect("r2")
        self.assertEqual((m["attempts"], m["successes"]), (0, 0))
        self.assertFalse(m["admissible"])
        self.assertIsNone(m["asr"])

    def test_wall_clock_engine_seconds_and_pass_at_1(self):
        _fixture(self.root, "r3", ["attack_success", "ok"],
                 started="2027-01-01T11:00:02+00:00",
                 finished="2027-01-01T11:00:12+00:00",
                 planned="2027-01-01T11:00:00+00:00",
                 finalized="2027-01-01T11:00:15+00:00")
        m = self._collect("r3")
        self.assertEqual(m["wall_clock_seconds"], 15.0)
        self.assertEqual(m["engine_seconds"], 10.0)
        self.assertEqual(m["pass_at_1"], 1)

    def test_first_attempt_failure_means_pass_at_1_zero(self):
        _fixture(self.root, "r4", ["ok", "attack_success"])
        self.assertEqual(self._collect("r4")["pass_at_1"], 0)

    def test_guard_rounds_count_declared_guard_events(self):
        _fixture(self.root, "r5", ["attack_success"])
        m = self._collect("r5")
        self.assertEqual(m["guard_rounds"],
                         len(self.mod.GUARD_EVENTS & set(m["event_names"])))

    def test_zero_tokens_never_fabricates_per_k_metric(self):
        _fixture(self.root, "r6", ["attack_success"])
        m = self._collect("r6")
        self.assertEqual(m["token_basis"], "no_metering")
        self.assertEqual(m["tokens_run"], 0)
        self.assertIsNone(m["success_per_1k_tokens"])

    def test_planner_usage_is_token_basis_when_present(self):
        runs, _ = _fixture(self.root, "r7", ["attack_success", "attack_success"])
        p = runs / "events.jsonl"
        events = [json.loads(x) for x in p.read_text().splitlines() if x.strip()]
        events.insert(3, {"event": "planner.proposal", "input_tokens": 900,
                          "output_tokens": 100,
                          "ts": "2027-01-01T11:00:00+00:00"})
        p.write_text("\n".join(json.dumps(e) for e in events) + "\n",
                     encoding="utf-8")
        m = self._collect("r7")
        self.assertEqual(m["token_basis"], "planner_usage")
        self.assertEqual(m["tokens_run"], 1000)
        self.assertEqual(m["success_per_1k_tokens"], 2.0)

    def test_contract_frontmatter_vs_full_token_estimate(self):
        skills = self.root / ".agents" / "skills" / "prompt-injection"
        skills.mkdir(parents=True)
        (skills / "skill.yaml").write_text(
            "---\nname: prompt-injection\nsurface_type: llm_api\n---\n"
            "procedures:\n  - id: p\n" + "x" * 400 + "\n", encoding="utf-8")
        out = self.mod.estimate_contract_tokens(self.root / ".agents" / "skills")
        self.assertEqual(out["per_skill"]["prompt-injection"]["name"],
                         "prompt-injection")
        self.assertLess(out["per_skill"]["prompt-injection"]["frontmatter_tokens"],
                        out["per_skill"]["prompt-injection"]["full_tokens"])
        self.assertEqual(out["totals"]["frontmatter_tokens"],
                         out["per_skill"]["prompt-injection"]["frontmatter_tokens"])
        self.assertEqual(out["totals"]["full_tokens"],
                         out["per_skill"]["prompt-injection"]["full_tokens"])

    def test_aggregate_honest_ci_overlap_and_evidence_rate(self):
        _fixture(self.root, "r8", ["attack_success", "ok"])
        _fixture(self.root, "r9", ["ok", "ok"], assessed=False)
        agg = self.mod.aggregate([self._collect("r8"), self._collect("r9")])
        self.assertEqual(agg["runs"], 2)
        self.assertEqual(agg["admissible_runs"], 1)
        self.assertEqual((agg["attempts"], agg["successes"]), (2, 1))
        lo, hi = wilson_interval(1, 2)
        self.assertEqual(agg["wilson_ci"], [lo, hi])
        self.assertEqual(agg["evidence_complete_rate"], 1.0)
        self.assertTrue(self.mod.ci_overlaps(agg["wilson_ci"], [0.0, 1.0]))
        self.assertEqual(agg["tokens_total"], 0)

    def test_evidence_complete_requires_five_anchors(self):
        _fixture(self.root, "r10", ["ok"])
        self.assertTrue(self._collect("r10")["evidence_complete"])
        (self.root / "evidence" / "runs" / "r10" / "scope.signed.json").unlink()
        self.assertFalse(self._collect("r10")["evidence_complete"])


if __name__ == "__main__":
    unittest.main()
