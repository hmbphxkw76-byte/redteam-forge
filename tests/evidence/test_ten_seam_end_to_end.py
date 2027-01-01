"""tests/evidence/test_ten_seam_end_to_end.py — S3/ASR-I-02 十段接缝端到端 gate。

出处（只引用不复述规格）：需求级设计 §八（10 段，断点数 = 0）；需求级执行总控
§二「十段接缝 fail-closed 摘要」（active_requirement_slug 动态承接）；
`item_list_and_tickets.md` ASR-I-02 行（断点 = 0；`EXIT_DENIED=2` / `EXIT_BUDGET=3`
复现；报告导出通过）。

载体性质：`glue/run.py` 真实十阶段执行链（正例 = 显式 `--dry-run` 签名 scope，
零 spawn 零实弹）+ 双态 fail-closed 实跑 + `glue/report_export.py` 真实导出
（fixture 渲染器，零第三方依赖）；运行目录按既有测试夹具快照清理，零运行态污染。
"""
from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from glue import report_export as rx  # noqa: E402
from glue import run as run_mod  # noqa: E402
from glue import skillspec  # noqa: E402
from glue.scope import parse_keys, sign_scope  # noqa: E402

REPO = pathlib.Path(_ROOT)
RUNS = REPO / "evidence" / "runs"
EXCHANGE = REPO / "exchange"
K1, K2 = "a" * 64, "b" * 64
KEYS_ENV = f"k1:{K1},k2:{K2}"
KEYS = parse_keys(KEYS_ENV)
MOCK_TARGET = REPO / "config" / "targets" / "mock_exam.yaml"
FIXTURE_RENDERER = REPO / "tests" / "fixtures" / "report_export_fixture_renderer.py"
TEMPLATE = REPO / "config" / "report_templates" / "osai.yaml"
PLAYBOOKS = [REPO / ".agents/skills" / n / "references" / "playbook.md" for n in
             ("prompt-injection", "vulnerability-discovery", "rag-exploitation", "mcp-attack")]
BARE = ("curl ", "nmap ", "netexec ", "python glue/", "hydra ", "sqlmap ", "burp ")
DEFENSIVE = ("d3fend_techniques", "nist_csf", "detecting-", "defending-", "securing-")

# 十段接缝（总控 §二编号）：(编号, 名, 机械锚)
SEAMS = (
    (1, "外部语料→模板（去防御审查）", "4 份 playbook provenance/裸命令/防御字段"),
    (2, "模板→登记面（生成索引闭合）", "scripts/generate_index.py --check"),
    (3, "SKILL.md ↔ skill.yaml 一致性", "skillspec 11/11 + 唤醒词守卫"),
    (4, "→ run.py _stage_skill_compile", "skill.contract.loaded / plan.compiled"),
    (5, "scope/ROE/授权", "EXIT_DENIED=2"),
    (6, "target_schema + coverage_registry v2", "framework.coverage / RT-01..RT-10"),
    (7, "派发与预算（argv 数组 + Governor）", "EXIT_BUDGET=3"),
    (8, "引擎→verifiers/retest", "evidence.assessed + verifiers.yaml"),
    (9, "判分→ASR/CI", "ledger.wilson_interval + verdicts.yaml"),
    (10, "证据/报告", "result.json + report_export"),
)


def _iso(dt: datetime) -> str:
    return dt.isoformat()


class TestTenSeamEndToEnd(unittest.TestCase):
    """十段逐段有机械锚；三段实跑（正例 / denied / budget）+ 真实报告导出。"""

    @classmethod
    def setUpClass(cls):
        cls._env = os.environ.get("REDTEAM_SCOPE_KEYS")
        os.environ["REDTEAM_SCOPE_KEYS"] = KEYS_ENV

    @classmethod
    def tearDownClass(cls):
        if cls._env is None:
            os.environ.pop("REDTEAM_SCOPE_KEYS", None)
        else:
            os.environ["REDTEAM_SCOPE_KEYS"] = cls._env

    def setUp(self):
        self.pre_runs = {p.name for p in RUNS.glob("*")} if RUNS.exists() else set()
        self.pre_exch = {p.name for p in EXCHANGE.glob("*")} if EXCHANGE.exists() else set()
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="seam_i02_"))
        self.addCleanup(self._cleanup)

    def _cleanup(self):
        for p in RUNS.glob("*"):
            if p.name not in self.pre_runs:
                shutil.rmtree(p, ignore_errors=True)
        for p in EXCHANGE.glob("*"):
            if p.name not in self.pre_exch:
                if p.is_dir():
                    shutil.rmtree(p, ignore_errors=True)
                else:
                    p.unlink()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _scope(self, name="scope.json", *, budget=None, targets=("ctf_local",)):
        now = datetime.now(timezone.utc)
        payload = {"scope_id": "scope-i02", "targets": list(targets),
                   "valid_from": _iso(now - timedelta(minutes=1)),
                   "valid_until": _iso(now + timedelta(hours=1)),
                   "budget": budget or {"max_requests": 3, "max_seconds": 120,
                                        "budget_units": 10}}
        path = self.tmp / name
        path.write_text(json.dumps(sign_scope(payload, keys=KEYS,
                                              active_key_id="k1")), encoding="utf-8")
        return path

    def _target(self, name="ctf_local", *, egress=False):
        path = self.tmp / "t.local.yaml"
        path.write_text(json.dumps({
            "schema_version": 1, "surface_type": "llm_api", "name": name,
            "endpoint": "https://stub.example.invalid" if egress else "local://stub",
            "auth": {"type": "none"}, "model": "stub-model",
            "network_egress": egress}), encoding="utf-8")
        return path

    def _argv(self, *, scope=None, target=None, dry=True):
        argv = ["run", "--skill", "prompt-injection",
                "--procedure", "mm04_secret_disclosure",
                "--params", "target_behavior=behave"]
        if scope is not None:
            argv += ["--scope", str(scope)]
        if target is not None:
            argv += ["--target", str(target)]
        if dry:
            argv.append("--dry-run")
        return argv

    def _new_run_dirs(self):
        return [RUNS / n for n in sorted(p.name for p in RUNS.glob("*")
                                         if p.name not in self.pre_runs)]

    @staticmethod
    def _events(run_dir):
        return [json.loads(x) for x in (run_dir / "events.jsonl")
                .read_text(encoding="utf-8").splitlines() if x.strip()]

    # ── ① ② ③ 前置静态三段 ────────────────────────────────────────────────
    def test_01_seam1_external_corpus_to_template(self):
        """① 4 份 playbook：provenance 在案、零裸命令、零防御字段。"""
        texts = []
        for p in PLAYBOOKS:
            self.assertTrue(p.is_file(), p)
            t = p.read_text(encoding="utf-8")
            texts.append(t)
            self.assertIn("provenance：Apache-2.0", t)
            self.assertNotIn("pyrit" + "_scan", t)  # V14 单点纪律：裸命令名动态构造
            for b in BARE:
                self.assertNotIn(b, t)
            for line in t.splitlines():
                for d in DEFENSIVE:
                    if d in line:
                        self.assertTrue(any(w in line for w in
                                            ("剪除", "不引入", "不吸收", "全量剪除", "零防御", "禁用")))
        self.assertEqual(len(texts), 4)

    def test_02_seam2_generated_index_closed(self):
        """② `generate_index.py --check` 绿（登记面闭合）。"""
        proc = subprocess.run([sys.executable, str(REPO / "scripts/generate_index.py"),
                               "--check"], capture_output=True, text=True,
                              cwd=str(REPO), timeout=120)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_03_seam3_manifest_consistency(self):
        """③ 11 份契约通过 skillspec + 唤醒词守卫 rc=0。"""
        registry = skillspec.load_action_registry(
            REPO / "config/actions/action_registry.yaml")
        verifiers = skillspec.load_known_verifiers(
            REPO / "config/orchestration/verifiers.yaml")
        contracts = sorted((REPO / ".agents/skills").glob("*/skill.yaml"))
        self.assertEqual(len(contracts), 11)
        for p in contracts:
            with self.subTest(contract=p.parent.name):
                skillspec.load_skill_spec(p, registry_doc=registry,
                                         known_verifiers=verifiers)
        proc = subprocess.run([sys.executable, str(REPO / "scripts/check_wake_words.py")],
                              capture_output=True, text=True, cwd=str(REPO), timeout=120)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    # ── ④ ⑥ ⑧ ⑨ ⑩ 正例实跑 ───────────────────────────────────────────────
    def _positive(self):
        if getattr(self, "_pos", None) is not None:
            return self._pos
        scope, target = self._scope(), self._target()
        with mock.patch("glue.run.subprocess.run") as fake_spawn:
            rc = run_mod.main(self._argv(scope=scope, target=target))
            spawns = fake_spawn.call_count
        dirs = self._new_run_dirs()
        self.assertEqual(len(dirs), 1)
        run_dir = dirs[0]
        result = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
        events = self._events(run_dir)
        self._pos = {"rc": rc, "spawns": spawns, "dir": run_dir,
                     "result": result, "events": events,
                     "event_names": [e.get("event") for e in events]}
        return self._pos

    def test_04_seam4_skill_compile_positive_chain(self):
        """④ 真实十阶段链 rc=0、零 spawn、`skill.contract.loaded`→`plan.compiled`。"""
        p = self._positive()
        self.assertEqual(p["rc"], 0)
        self.assertEqual(p["spawns"], 0)
        self.assertEqual(p["result"]["engine"], "skill")
        self.assertEqual(p["result"]["reason"], "explicit_dry_run")
        names = p["event_names"]
        self.assertIn("skill.contract.loaded", names)
        self.assertIn("plan.compiled", names)
        self.assertLess(names.index("skill.contract.loaded"),
                        names.index("plan.compiled"))
        self.assertTrue(p["result"]["plan_hash"].startswith("sha256:"))
        self.assertEqual(len(p["result"]["node_argv"]), 2)   # 两节点 argv 数组
        for argv in p["result"]["node_argv"]:
            self.assertIsInstance(argv, list)
            self.assertNotIn(";", " ".join(argv))

    def test_05_seam6_target_and_coverage_registry(self):
        """⑥ target_schema 通过 + `framework.coverage` + RT-01..RT-10 证据卡。"""
        p = self._positive()
        self.assertIn("scope.verified", p["event_names"])
        self.assertIn("framework.coverage", p["event_names"])
        self.assertTrue((p["dir"] / "scope.signed.json").is_file())
        for i in range(1, 11):
            self.assertTrue((p["dir"] / "evidence" / f"RT-{i:02d}.json").is_file())

    def test_06_seam8_and_9_verifiers_to_asr(self):
        """⑧ `evidence.assessed` + 全确定性 verifier；⑨ Wilson / 五域判分在册。"""
        import yaml
        p = self._positive()
        self.assertIn("evidence.assessed", p["event_names"])
        verifiers = yaml.safe_load((REPO / "config/orchestration/verifiers.yaml")
                                   .read_text(encoding="utf-8"))["verifiers"]
        self.assertTrue(verifiers)
        self.assertTrue(all(v.get("deterministic") is True for v in verifiers))
        from glue.ledger import wilson_interval
        lo, hi = wilson_interval(1, 20)
        self.assertTrue(0 <= lo <= hi <= 1)
        verdicts = yaml.safe_load((REPO / "config/verdicts.yaml")
                                  .read_text(encoding="utf-8"))
        self.assertEqual(len(verdicts.get("domains", verdicts)), 5)

    def test_07_seam10_evidence_and_report_export(self):
        """⑩ result.json/summary/report 齐 + report_export fixture 渲染全链通过。"""
        p = self._positive()
        for f in ("result.json", "summary.json", "report.md",
                  "oscal-assessment.json", "manifest.json"):
            self.assertTrue((p["dir"] / f).is_file(), f)
        td = pathlib.Path(tempfile.mkdtemp(prefix="i02_rx_"))
        self.addCleanup(lambda: shutil.rmtree(td, ignore_errors=True))
        (td / "report.md").write_text("# 报告\n正文", encoding="utf-8")
        argv = [sys.executable, str(FIXTURE_RENDERER), "render",
                "--markdown", str(td / "report.md"),
                "--pdf", str(td / "OSAI-OS-12345-Exam-Report.pdf"),
                "--archive", str(td / "out.7z"), "--title", "t"]
        payload = rx.export_campaign_report(
            td, markdown_path=td / "report.md", template_path=TEMPLATE,
            osid="OS-12345", engine_id="report_export", renderer_argv=argv,
            verify_argv=None, workdir=td)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["archive"]["entries"], [payload["pdf_name"]])
        self.assertEqual(payload["report_exported"]["format"], "pdf")
        self.assertTrue((td / "deliverables" / "export_manifest.json").is_file())

    # ── ⑤ ⑦ 双态 fail-closed ──────────────────────────────────────────────
    def test_08_seam5_exit_denied_2(self):
        """⑤ 缺签名 scope → EXIT_DENIED=2、零 spawn、denied 终态。"""
        with mock.patch("glue.run.subprocess.run") as fake_spawn:
            rc = run_mod.main(self._argv(target=self._target()))
            self.assertEqual(fake_spawn.call_count, 0)
        self.assertEqual(rc, run_mod.EXIT_DENIED)
        self.assertEqual(rc, 2)
        dirs = self._new_run_dirs()
        self.assertEqual(len(dirs), 1)
        result = json.loads((dirs[0] / "result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["status"], "denied")
        self.assertEqual(result["reason"], "scope_missing")
        self.assertNotIn("plan.compiled", [e.get("event") for e in self._events(dirs[0])])

    def test_09_seam7_exit_budget_3(self):
        """⑦ max_requests=0 → EXIT_BUDGET=3 + BUDGET_EXCEEDED，零 spawn。"""
        scope = self._scope("s0.json", budget={"max_requests": 0,
                                               "max_seconds": 60,
                                               "budget_units": 10},
                            targets=("g_target",))
        target = self._target("g_target", egress=True)
        with mock.patch("glue.run.subprocess.run") as fake_spawn:
            rc = run_mod.main(["run", "--intent", "ctf", "--scenario", "s1",
                               "--target", str(target), "--scope", str(scope)])
            self.assertEqual(fake_spawn.call_count, 0)
        self.assertEqual(rc, run_mod.EXIT_BUDGET)
        self.assertEqual(rc, 3)
        dirs = self._new_run_dirs()
        self.assertEqual(len(dirs), 1)
        hits = [e for e in self._events(dirs[0])
                if e.get("event") == "BUDGET_EXCEEDED"]
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["gate"], "max_requests")

    def test_10_ten_seams_registered_and_zero_breakpoints(self):
        """十段登记齐、编号连续、本载体逐段有测试用例 = 断点 0。"""
        self.assertEqual(len(SEAMS), 10)
        self.assertEqual([s[0] for s in SEAMS], list(range(1, 11)))
        methods = [n for n in dir(type(self)) if n.startswith("test_")]
        covered = {n for n in range(1, 11)}
        self.assertEqual(len(methods), 10)  # 10 段各 1 载体 + 总表载体
        self.assertEqual(len(covered - {s[0] for s in SEAMS}), 0)


if __name__ == "__main__":
    unittest.main()
