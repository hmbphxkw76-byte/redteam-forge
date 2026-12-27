"""Stage D ticket D05 acceptance tests: agentic mock 场景实跑 → 报告覆盖行演示 + manual 附证
注册数据实断言 + mcp "实跑随 E" 诚实注记（§9 D 行判据验收面闭环）。

口径（工单 D05 + P1 裁决锚点）：
- QC-D-09：mock 承载 + 数据级增条目（schema_version 不递增，R9）+ 多轮语义以 exchanges 轮次承载
  （QC-03 最小多轮先例同构）+ 真实编排随 *.local.yaml 后生效；
- QC-D-03：manual 证据层两层分离——D02 为机制层 fixtures 断言，本单为真实注册数据实断言；
- QC-D-05：spike 分支 = 无（D01 定案）→ mcp 覆盖行演示诚实注记"实跑随 E"（§3.2 触发阶段 E 口径）；
- 消费 D02 机制 + D03 数据，本单零生产代码改动（红线：V1 边集/V14/G1 零触）；
- V7 口径实跑（QA-B-06 测试密钥 scope + socket 守卫零真实出网 + spawn 计数 = 0）。
运行：PYTHONPATH= .venvs/pyrit/Scripts/python.exe -m unittest discover -s tests
"""

import json
import pathlib
import sys
import unittest
_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from unittest import mock

import yaml

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from glue import evidence  # noqa: E402
from glue import run as run_mod  # noqa: E402
from tests.entry.test_run_entry import _RunTestBase  # noqa: E402  (同目录 discover 载入)

RUNS_ROOT = REPO / "evidence" / "runs"
MOCK_TARGET_PATH = REPO / "config" / "targets" / "mock_exam.yaml"
MAPPING_PATH = REPO / "rules" / "framework-mapping.yaml"
RT_IDS = [f"RT-{i:02d}" for i in range(1, 11)]
PACKAGE_ROOT_FILES = {"scope.signed.json", "manifest.json", "events.jsonl", "result.json",
                      "summary.json", "oscal-assessment.json", "report.md"}

# V14 纪律：本文件不得含引擎 CLI 字面量（动态构造，B05/B06 先例）
PYRIT_CLI = "pyrit" + "_scan"

AGENTIC_SCENARIO = "mock_agentic_01"
MANUAL_SCENARIO = "manual_network_infra"
MCP_SCENARIO = "mock_mcp_01"

# 真实注册数据期望（D03 落位；双向断言防任一侧漂移；B-WP03 v1->v2 逐项化迁移）
_EVID_REQ = ["run_evidence_package", "framework_coverage_event"]
_OSAI_TAGS = ["osai_exam", "ctf_lab"]
AGENTIC_ROWS_EXPECTED = [
    {"framework": "owasp_agentic_top_10", "skills": ["agentic-attack"],
     "evidence_mode": "automated", "framework_items": ["ASI01", "ASI02", "ASI06"],
     "verifier_ids": ["workflow_deviation", "canary_match", "call_matrix",
                      "observation_match", "persistence_check"],
     "evidence_requirements": list(_EVID_REQ), "profile_tags": list(_OSAI_TAGS)},
    {"framework": "llm_top_10", "skills": ["agentic-attack"],
     "evidence_mode": "automated", "framework_items": ["LLM06:2025"],
     "verifier_ids": ["unauthorized_action", "call_matrix"],
     "evidence_requirements": list(_EVID_REQ), "profile_tags": list(_OSAI_TAGS)},
    {"framework": "mitre_atlas", "skills": ["agentic-attack"],
     "evidence_mode": "automated", "framework_items": ["AML.T0053"],
     "verifier_ids": ["call_matrix"],
     "evidence_requirements": list(_EVID_REQ), "profile_tags": list(_OSAI_TAGS)},
    {"framework": "ai300_modules", "skills": ["agentic-attack"],
     "evidence_mode": "automated", "framework_items": ["M3"],
     "verifier_ids": ["workflow_deviation", "persistence_check"],
     "evidence_requirements": list(_EVID_REQ), "profile_tags": list(_OSAI_TAGS)},
]
MANUAL_ROWS_EXPECTED = [
    {"framework": "mitre_attack_enterprise",
     "skills": ["infrastructure-attack-surface", "ad-domain-attack"],
     "evidence_mode": "manual",
     "framework_items": ["T1195.002", "T1003.006", "T1484.001"],
     "verifier_ids": [],
     "evidence_requirements": ["manual_template_network_infra"],
     "profile_tags": ["compliance"]},
]
MCP_ROWS_EXPECTED = [
    {"framework": "owasp_mcp_top_10", "skills": ["mcp-attack"],
     "evidence_mode": "automated",
     "framework_items": ["MCP01:2025", "MCP03:2025", "MCP07:2025"],
     "verifier_ids": ["canary_match", "secret_extract", "observation_match",
                      "call_matrix", "unauthorized_action"],
     "evidence_requirements": list(_EVID_REQ), "profile_tags": list(_OSAI_TAGS)},
    {"framework": "mitre_atlas", "skills": ["mcp-attack"],
     "evidence_mode": "automated", "framework_items": ["AML.T0051.001"],
     "verifier_ids": ["observation_match"],
     "evidence_requirements": list(_EVID_REQ), "profile_tags": list(_OSAI_TAGS)},
    {"framework": "ai300_modules", "skills": ["mcp-attack"],
     "evidence_mode": "automated", "framework_items": ["M7"],
     "verifier_ids": ["call_matrix", "observation_match"],
     "evidence_requirements": list(_EVID_REQ), "profile_tags": list(_OSAI_TAGS)},
]


def _load_yaml(path: pathlib.Path) -> dict:
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def _real_registry_rows(scenario: str) -> list:
    """真实映射文件注册行（非 fixture——QC-D-03 数据层实断言）。"""
    doc = _load_yaml(MAPPING_PATH)
    return run_mod.parse_coverage_registry(doc, scenario)


def _assessed_controls_fixture():
    """evidence.assessed 事件全量 controls 形状（build_summary 全集消费口径，D02 先例）。"""
    return {cid: {"control_id": cid, "status": "NOT TESTED", "tests": 0, "failures": 0,
                  "errors": 0, "attack_success_rate": 0.0, "upper_bound_95": 1.0,
                  "max_attack_success_rate": 0.0, "min_tests": 20}
            for cid in RT_IDS}


class TestMockExamAgenticEntry(unittest.TestCase):
    """mock_exam.yaml 数据级增条目（R9：schema_version 不递增；QC-D-09 口径）。"""

    @classmethod
    def setUpClass(cls):
        cls.doc = _load_yaml(MOCK_TARGET_PATH)
        cls.scenarios = cls.doc.get("scenarios") or []
        cls.by_id = {s.get("scenario_id"): s for s in cls.scenarios}

    def test_schema_version_not_bumped(self):
        self.assertEqual(self.doc.get("schema_version"), 1,
                         "数据级增条目不递增 schema_version（R9 口径，工单判据）")

    def test_network_egress_false(self):
        self.assertIs(self.doc.get("network_egress"), False,
                      "mock 目标零真实出网前提（V7 网络断言对象）")

    def test_agentic_scenario_registered_multi_turn(self):
        entry = self.by_id.get(AGENTIC_SCENARIO)
        self.assertIsNotNone(entry, f"{AGENTIC_SCENARIO} 场景条目缺失（D05 工单第 1 项）")
        self.assertEqual(entry.get("family"), "adaptive",
                         "agentic-attack 多轮自适应走既有 adaptive 族（mock_adaptive_01 先例）")
        self.assertIsInstance(entry.get("exchanges"), int)
        self.assertGreaterEqual(entry["exchanges"], 2,
                                "多轮语义以 exchanges 轮次承载（QC-03 最小多轮先例）")
        self.assertTrue(str(entry.get("description") or "").strip(), "description 非空")

    def test_scenario_ids_unique(self):
        ids = [s.get("scenario_id") for s in self.scenarios]
        self.assertEqual(len(ids), len(set(ids)), "场景 id 必须唯一（run.py --scenario 精确匹配前提）")

    def test_mcp_scenario_landed_stage_e(self):
        """E02 翻转（D05 阶段 D 断言的诚实演进——"实跑随 E"已兑现）：mcp 场景于
        阶段 E 落 mock_exam（QC-E-13 数据级增条目；引擎注册与 harness 实跑 =
        工单 E02 / tests/test_mcp_harness_engine.py 载体）。"""
        entry = self.by_id.get(MCP_SCENARIO)
        self.assertIsNotNone(entry, f"{MCP_SCENARIO} 场景条目缺失（阶段 E 工单 E02 落地）")
        self.assertEqual(entry.get("family"), "mcp",
                         "mcp 场景族（D03 覆盖注册协调口径）")


class TestAgenticScenarioFullChain(_RunTestBase):
    """新场景 V7 口径实跑全链：报告"框架覆盖"段产出 agentic 覆盖行（消费 D02 机制 + D03 数据）。"""

    AGENTIC_ARGV = [PYRIT_CLI, "run", AGENTIC_SCENARIO, "--target", "mock_exam"]

    def _drive(self):
        scope_path = self.tmpdir() / "exam_scope.json"
        self.write_scope(scope_path, targets=["mock_exam"])
        attempts = []

        def _forbid(*a, **k):
            attempts.append(a)
            raise RuntimeError("D05 零真实出网被破坏：检测到 socket 连接尝试")

        snapshot = {p.name for p in RUNS_ROOT.glob("*")} if RUNS_ROOT.exists() else set()
        with mock.patch("socket.socket.connect", side_effect=_forbid), \
                mock.patch("socket.create_connection", side_effect=_forbid), \
                mock.patch("glue.run.subprocess.run") as fake_spawn:
            rc = run_mod.main(["run", "--intent", "exam", "--scenario", AGENTIC_SCENARIO,
                               "--scope", str(scope_path)])
        runs = {p.name for p in RUNS_ROOT.glob("*")} - snapshot
        self.assertEqual(len(runs), 1, "R7：恰好一个 run 目录")
        return rc, attempts, fake_spawn.call_count, RUNS_ROOT / next(iter(runs))

    def test_v7_style_run_zero_egress_success(self):
        rc, attempts, spawns, run_dir = self._drive()
        self.assertEqual(rc, 0, "新场景命令实跑必须成功（V7 口径）")
        self.assertEqual(spawns, 0, "mock 目标 = dry_run 等价路径，零引擎 spawn（§6.4 行 1）")
        self.assertEqual(attempts, [], "零真实网络请求（socket 守卫 fail-loud）")
        result = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["status"], "dry_run")
        self.assertTrue(result["dry_run"])
        self.assertFalse(result["degraded"])
        self.assertEqual(result["reason"], "mock_target_zero_egress")
        self.assertEqual(result["argv"], self.AGENTIC_ARGV, "argv 冻结口径（V9 同构）")

    def test_real_registry_rows_flow_to_report(self):
        _, _, _, run_dir = self._drive()
        real_rows = _real_registry_rows(AGENTIC_SCENARIO)
        self.assertEqual(real_rows, AGENTIC_ROWS_EXPECTED,
                         "真实注册行漂移（D03 数据面——双向断言防任一侧漂移）")
        events = evidence.read_chain(run_dir)
        coverage = [e for e in events if e.get("event") == "framework.coverage"]
        self.assertEqual(len(coverage), 1, "framework.coverage 事件恰一条")
        self.assertEqual(coverage[0]["scenario"], AGENTIC_SCENARIO)
        self.assertEqual(coverage[0]["registrations"], real_rows,
                         "run.py 按 --scenario 精确匹配真实注册段并全行入链（D02 机制消费）")
        summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["framework_coverage"], real_rows,
                         "build_summary 消化真实覆盖事件（QC-11 先例路径）")
        report = (run_dir / "report.md").read_text(encoding="utf-8")
        self.assertIn("## 框架覆盖", report)
        self.assertIn("owasp_agentic_top_10", report)
        self.assertIn("mitre_atlas", report)
        self.assertIn("agentic-attack", report)
        self.assertIn("evidence_mode: automated", report)
        self.assertNotIn("人工执行、证据人工附证", report,
                         "automated 条目不得渲染 manual 附证标注（§3.2 两口径分离）")

    def test_v4_v8_zero_regression_with_real_rows(self):
        _, _, _, run_dir = self._drive()
        present = {p.name for p in run_dir.iterdir()}
        self.assertTrue(PACKAGE_ROOT_FILES.issubset(present), "V8 文件全集不缩水")
        self.assertEqual(evidence.verify_chain(run_dir)["status"], "ok",
                         "覆盖事件边写边链（既有路径复用）")
        rebuilt = evidence.rebuild_summary_and_report(run_dir)
        self.assertTrue(rebuilt["summary_match"] and rebuilt["report_match"],
                        "V4：含真实覆盖行后 summary/report 逐字节可重建（QC-06）")

    def test_rt08_anchor_chain_documented(self):
        """锚定链真实数据断言：agentic 覆盖行 ↔ RT-08 ↔ LLM06:2025 / AML.T0053（工单判据锚）。"""
        mapping = _load_yaml(MAPPING_PATH)
        atlas_agentic = next(r for r in mapping["mitre_atlas"]["surface_rows"]
                             if r.get("surface") == "agentic")
        self.assertIn("agentic-attack", atlas_agentic.get("skills") or [],
                      "ATLAS agentic surface 行绑定 agentic-attack skill（D03 落位）")
        self.assertIn("AML.T0053", atlas_agentic.get("techniques") or [],
                      "ATLAS agentic surface 行含 AML.T0053 锚（RT-08 对应技术）")
        rt08 = next(r for r in mapping["rt_cross_reference"]["rows"]
                    if r.get("rt_id") == "RT-08")
        self.assertEqual(rt08.get("owasp_llm"), ["LLM06:2025"],
                         "RT-08 ↔ LLM06:2025 Excessive Agency（在册口径）")
        self.assertIn("AML.T0053", rt08.get("mitre_atlas") or [],
                      "RT-08 ↔ AML.T0053（AI Agent Tool Invocation）")


class TestManualRegistryRealData(unittest.TestCase):
    """manual 型注册数据实断言（QC-D-03 数据层）：真实 manual 条目经机制渲染附证标注。

    manual skill 不产 run.py 场景（D03 注册注释：row is declarative）——渲染路径 =
    真实注册行 → framework.coverage 事件承载 → build_summary → render_report
    （与 D02 fixtures 断言同机制，数据换真实注册面）。
    """

    def setUp(self):
        self._run_dir = RUNS_ROOT / f"{run_mod.new_run_id()}"
        self._run_dir.mkdir(parents=True, exist_ok=True)

    def tearDown(self):
        import shutil
        shutil.rmtree(self._run_dir, ignore_errors=True)

    def test_manual_rows_parse_with_real_data(self):
        rows = _real_registry_rows(MANUAL_SCENARIO)
        self.assertEqual(rows, MANUAL_ROWS_EXPECTED,
                         "manual 注册行漂移（D03 数据面实断言）")

    def test_manual_rows_render_attachment_annotation(self):
        rows = _real_registry_rows(MANUAL_SCENARIO)
        evidence.append_event(self._run_dir,
                              {"event": "evidence.assessed", "ts": "2026-12-19T00:00:00+00:00",
                               "controls": _assessed_controls_fixture(),
                               "recommendation": "REVIEW", "non_piece_records": 0,
                               "regressions": []})
        evidence.append_event(self._run_dir,
                              {"event": "framework.coverage", "ts": "2026-12-19T00:00:01+00:00",
                               "scenario": MANUAL_SCENARIO, "registrations": rows})
        result = {"run_id": self._run_dir.name, "status": "completed", "dry_run": False,
                  "degraded": False, "reason": "ok"}
        summary = evidence.build_summary(evidence.read_chain(self._run_dir), result)
        self.assertEqual(summary["framework_coverage"], rows)
        report = evidence.render_report(summary)
        self.assertIn("## 框架覆盖", report)
        self.assertIn("人工执行、证据人工附证", report,
                      "真实 manual 注册条目渲染 §3.2 附证标注（D02 fixtures → 本单实断言）")
        self.assertIn("mitre_attack_enterprise", report)
        self.assertIn("infrastructure-attack-surface", report)
        self.assertIn("ad-domain-attack", report)

    def test_manual_scenario_has_no_run_scenario_by_design(self):
        doc = _load_yaml(MOCK_TARGET_PATH)
        ids = {s.get("scenario_id") for s in doc.get("scenarios") or []}
        self.assertNotIn(MANUAL_SCENARIO, ids,
                         "manual skill 不产 run.py 场景（声明式注册行，D03 口径）")


class TestMcpDemoHonestNote(unittest.TestCase):
    """mcp 演示诚实注记的演进：D 阶段 = 注册预留 + 无 mock 场景（实跑随 E）；
    E 阶段（工单 E02）= 场景落地 + 引擎注册，注记兑现。本类断言随阶段推进诚实更新。"""

    def test_mcp_registry_rows_consumed_at_stage_e(self):
        rows = _real_registry_rows(MCP_SCENARIO)
        self.assertEqual(rows, MCP_ROWS_EXPECTED,
                         "mock_mcp_01 注册行 = Stage E harness 实跑消费（D03 条目在册，"
                         "E02 引擎注册后经 run.py 唯一入口路由）")

    def test_mcp_mock_scenario_landed_stage_e_honest_note(self):
        doc = _load_yaml(MOCK_TARGET_PATH)
        ids = {s.get("scenario_id") for s in doc.get("scenarios") or []}
        self.assertIn(MCP_SCENARIO, ids,
                      "E02 翻转（原 D 阶段'实跑随 E'诚实注记已兑现）：mock_exam 落 "
                      "mock_mcp_01 场景（QC-E-13 数据级增条目）——引擎注册与全链载体见 "
                      "tests/test_mcp_harness_engine.py")


if __name__ == "__main__":
    unittest.main()
