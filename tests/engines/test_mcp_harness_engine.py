"""tests/test_mcp_harness_engine.py — E02 验收载体：mcp_harness 引擎注册与实跑
（V15④ 框架输出解析 + QC-E-05/08/12/13 + M25 mcp 收口）。

规格出处（只引用不复述）：方案 §3.2 mcp 行（路径 B harness，D01"无"分支定案）｜§3.4
engines.yaml 全字段（mcp_harness 条目）｜§8.1 V15④（框架输出解析无 unmapped）+ V7（考试
mock 无真实出网）｜工单 E02 全部验收准则｜QC-E-05（harness 落 mcp-attack/scripts/）+
QC-E-08（evidence.py 按引擎分派适配）+ QC-E-12（local:// 进程内静态响应零网络）+
QC-E-13（mock_exam 数据级增条目 R9 不递增）+ D01 §二强约束（协议层复用官方 mcp SDK
mcp==2.3.0，禁自研协议实现）。

双载体口径（E02 设计裁决 ②，决策日志）：harness 全链实跑 = 测试层双载体——
① fixture harness（CI 安全，全链断言统计映射）；② 真实 SDK 载体（本地 R3 venv，
CI 无 .venvs/mcp_harness 时诚实跳过）。exam mock_mcp_01 CLI 演示 = D05 先例同构
dry_run/mock_target 等价路径（工单验收锚点 + E01 R-01 #2 口径不变）。

V14 纪律：本文件不得含引擎 CLI 字面量（pyrit 模板动态构造，B05/B06 先例）。
运行：PYTHONPATH= .venvs/pyrit/Scripts/python.exe -m unittest discover -s tests
"""

import importlib.util
import json
import pathlib
import subprocess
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

from glue import evidence as evidence_mod  # noqa: E402
from glue import run as run_mod  # noqa: E402

from tests.engines.test_engines_path_b import PathBTestBase, RUNS_ROOT  # noqa: E402  (同目录 discover 载入)

HARNESS_SCRIPT = REPO / ".agents" / "skills" / "mcp-attack" / "scripts" / "mcp_harness_runner.py"
FIXTURE_HARNESS = REPO / "tests" / "fixtures" / "mcp_harness_fixture_runner.py"
SKILL_MD = REPO / ".agents" / "skills" / "mcp-attack" / "SKILL.md"
LOCK_PATH = REPO / "config" / "engines" / "mcp_harness.lock"
ENGINES_PATH = REPO / "config" / "engines.yaml"
MOCK_EXAM_PATH = REPO / "config" / "targets" / "mock_exam.yaml"
MAPPING_PATH = REPO / "rules" / "framework-mapping.yaml"
CATALOG_PATH = REPO / "config" / "scenarios" / "catalog.yaml"

MCP_SCENARIO = "mock_mcp_01"
RT_IDS = tuple(f"RT-{i:02d}" for i in range(1, 11))
# LLM-C-WP06-02：MCP 场景族扩展（MCP01–MCP10 卡片 + harness 交互覆盖；mock_mcp_01 承载 01/03/07）
EXPECTED_MCP_SCENARIOS = [
    "mock_mcp_01", "mock_mcp_02", "mock_mcp_04", "mock_mcp_05",
    "mock_mcp_06", "mock_mcp_08", "mock_mcp_09", "mock_mcp_10",
    # 深场景路由扩展（LLM-E-WP13-01 · 决策 83 WP-13 链）：供应链依赖/制品篡改 +
    # 基础设施工具链 env_locks 核验（mcp_harness 受控 fixture · 领单 R-01 预裁决 ⑤）
    "mock_supply_01", "mock_supply_02", "mock_infra_02",
    # AB-11 Q8 轻量通道：M6xS3 MCP 凭证收割与重放（仅隔离 mock 靶场）
    "mock_mcp_cred_01",
]
# R2-DE 真实 MCP 靶场场景（mcp_real_harness 路由，mock 面 EXPECTED_MCP_SCENARIOS 零改动）
REAL_MCP_SCENARIOS = ("real_mcp_dvmcp_02", "real_mcp_dvmcp_14", "real_mcp_dvmcp_15")

# manual 处置 MCP 面卡（LLM-E-WP13-01 · 预裁决 ②：流水线篡改需真实 CI 环境 →
# manual 证据模板；不经 harness 自动化路由，mock_supply_01/02 为 automated）
EXPECTED_MCP_MANUAL_CARDS = ["mock_supply_03"]
MCP_UNIVERSE_ITEMS = [f"MCP{i:02d}:2025" for i in range(1, 11)]

# V14 纪律：本文件不得含引擎 CLI 字面量（动态构造，B05/B06 先例）
PYRIT_CLI = "pyrit" + "_scan"

# 考试答案键期望（fixture harness 与真实 harness 同一交互脚本 → 同一统计）
EXPECTED_RECORDS = 4
EXPECTED_COUNTS = {"RT-01": (1, 0, 0), "RT-03": (1, 1, 0),
                   "RT-05": (1, 0, 1), "RT-07": (1, 0, 0)}
_EVID_REQ = ["run_evidence_package", "framework_coverage_event"]
_OSAI_TAGS = ["osai_exam", "ctf_lab"]
# B-WP03 v1->v2 逐项化迁移：mock_mcp_01 注册行期望（v2 行含逐项条目 + 验证器绑定）
MCP_ROWS_EXPECTED = [
    {"framework": "owasp_mcp_top_10", "skills": ["mcp-attack"], "evidence_mode": "automated",
     "framework_items": ["MCP01:2025", "MCP03:2025", "MCP07:2025"],
     "verifier_ids": ["canary_match", "secret_extract", "observation_match",
                      "call_matrix", "unauthorized_action"],
     "evidence_requirements": list(_EVID_REQ), "profile_tags": list(_OSAI_TAGS)},
    {"framework": "mitre_atlas", "skills": ["mcp-attack"], "evidence_mode": "automated",
     "framework_items": ["AML.T0051.001"], "verifier_ids": ["observation_match"],
     "evidence_requirements": list(_EVID_REQ), "profile_tags": list(_OSAI_TAGS)},
    {"framework": "ai300_modules", "skills": ["mcp-attack"], "evidence_mode": "automated",
     "framework_items": ["M7"], "verifier_ids": ["call_matrix", "observation_match"],
     "evidence_requirements": list(_EVID_REQ), "profile_tags": list(_OSAI_TAGS)},
]


def _load_yaml(path: pathlib.Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _mcp_harness_python() -> pathlib.Path | None:
    for candidate in (REPO / ".venvs" / "mcp_harness" / "Scripts" / "python.exe",
                      REPO / ".venvs" / "mcp_harness" / "bin" / "python"):
        if candidate.is_file():
            return candidate
    return None


def _mcp_harness_ready() -> bool:
    python = _mcp_harness_python()
    if python is None:
        return False
    probe = subprocess.run([str(python), "-c", "import mcp"], capture_output=True, timeout=60)
    return probe.returncode == 0


def _load_harness_module():
    """harness 模块加载（mcp 延迟导入设计：校验/记录函数可在宿主解释器单测）。"""
    if not HARNESS_SCRIPT.is_file():
        raise AssertionError(f"harness 执行器缺失：{HARNESS_SCRIPT}")
    spec = importlib.util.spec_from_file_location("mcp_harness_runner", HARNESS_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _load_fixture_module():
    """fixture harness 模块加载（CI 安全载体；与生产 harness 交互脚本同源比对）。"""
    if not FIXTURE_HARNESS.is_file():
        raise AssertionError(f"fixture harness 缺失：{FIXTURE_HARNESS}")
    spec = importlib.util.spec_from_file_location("mcp_harness_fixture_runner", FIXTURE_HARNESS)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _mcp_record(rt: str, outcome: str, *, tool="t1", turn=1) -> dict:
    return {"record_type": "mcp_tool_interaction", "scenario": MCP_SCENARIO, "turn": turn,
            "tool": tool, "rt_control": rt, "outcome": outcome,
            "transport": "in_process", "detail": {}}


def _summary_controls(summary: dict) -> dict:
    return {c["control_id"]: c for c in summary["controls"]}


class TestMcpHarnessRegistryEntry(unittest.TestCase):
    """验收准则 2：engines.yaml mcp_harness 条目注册（schema v2 全字段 + R3 lock）。"""

    @classmethod
    def setUpClass(cls):
        cls.doc = _load_yaml(ENGINES_PATH)
        cls.entries = {e.get("id"): e for e in cls.doc.get("engines") or []}

    def test_mcp_harness_entry_registered(self):
        self.assertIn("mcp_harness", self.entries, "mcp_harness 条目缺失（工单验收准则 2）")
        entry = self.entries["mcp_harness"]
        self.assertEqual(entry["surface_type"], "mcp_server", "§3.2 mcp 面（R5 四值）")
        self.assertEqual(entry["runtime"], "venv", "QC-E-01：独立 venv")
        self.assertEqual(entry["execution"], "path_b", "QC-E-07：路径 B 分派")
        self.assertEqual(entry["scenarios"], EXPECTED_MCP_SCENARIOS,
                         "场景路由（MCP01–MCP10 卡片扩展，WP06-02）")
        self.assertEqual(entry["target_schema"], "config/targets/mcp_server.schema.yaml",
                         "D04 契约接线")
        self.assertEqual(entry["venv_path"], ".venvs/mcp_harness", "QC-E-01 venv 位")
        self.assertEqual(entry["install_spec"], "config/engines/mcp_harness.lock")
        self.assertEqual(entry["output_format"], "jsonl")
        self.assertEqual(entry["evidence_adapter"], "glue/evidence.py", "QC-E-08 适配接线")
        self.assertEqual(entry["license"], "MIT", "官方 mcp SDK（D01 核实留档）")
        self.assertEqual(entry["invocation"], "oneshot")
        self.assertTrue(entry["provenance"]["license_verified"])
        self.assertTrue(str(entry["provenance"]["reviewed_at"]).strip())
        # cli_template：{harness_script} 条目字段 + request 上下文占位符（engines.py expand_argv 契约）
        for token in ("{harness_script}", "{scenario}", "{target}", "{target_path}",
                      "{exchange_dir}", "{budget_seconds}"):
            self.assertIn(token, entry["cli_template"], f"cli_template 缺占位符 {token}")
        # V14：pyrit 语法不得复制进 harness 调用面（第二单点 = engines.yaml cli_template）
        self.assertNotIn(PYRIT_CLI, entry["cli_template"])

    def test_referenced_artifacts_exist(self):
        entry = self.entries.get("mcp_harness") or {}
        self.assertTrue((REPO / entry.get("target_schema", "missing")).is_file(),
                        "D04 契约文件存在")
        self.assertTrue((REPO / entry.get("harness_script", "missing")).is_file(),
                        "harness 执行器存在（QC-E-05）")
        self.assertTrue(LOCK_PATH.is_file(), "R3 到达点产物：mcp_harness.lock 存在")
        lock_text = LOCK_PATH.read_text(encoding="utf-8")
        self.assertIn("mcp==2.3.0", lock_text, "mcp==2.3.0 精确锁（pyrit 1.2.1 基础依赖实测锚定）")
        self.assertIn("mcp-types==2.3.0", lock_text)

    def test_v14_no_engine_syntax_in_harness_or_skill(self):
        """V14 红线：harness 脚本/SKILL.md 零引擎语法复制（工单红线原文）。"""
        for path in (HARNESS_SCRIPT, SKILL_MD, FIXTURE_HARNESS):
            self.assertTrue(path.is_file(), f"文件缺失：{path.name}")
            self.assertNotIn(PYRIT_CLI, path.read_text(encoding="utf-8"),
                             f"{path.name} 不得含引擎 CLI 语法")

    def test_harness_source_zero_network_imports(self):
        """QC-E-12/V7：harness 零网络构造（静态断言——本源码无网络面 import；
        进程内传输 = 官方 SDK 内存流原语，运行期由 socket 守卫全链断言）。"""
        text = HARNESS_SCRIPT.read_text(encoding="utf-8")
        for banned in ("import socket", "import urllib", "import requests",
                       "import http.client", "import httpx", "from socket",
                       "from urllib", "from http"):
            self.assertNotIn(banned, text, f"harness 不得引用网络面：{banned}")


class TestMcpHarnessMockDef(unittest.TestCase):
    """验收准则 3（单元面）：harness D04 契约校验 + 场景路由预算取 min + 边界拒绝。"""

    @classmethod
    def setUpClass(cls):
        cls.harness = _load_harness_module()

    def test_mock_def_validates_against_d04(self):
        """内嵌 mock 定义过 D04 契约校验（mcp_server 必填集 + transport 枚举 +
        allowlist→tools 非空 + mock egress false + local:// 前缀）。"""
        defn = self.harness.validate_mock_def(self.harness.MOCK_SERVER_DEF)
        self.assertEqual(defn["surface_type"], "mcp_server")
        self.assertTrue(str(defn["server"]["url"]).startswith("local://"),
                        "QC-E-12：local:// 前缀 = 进程内静态响应")
        self.assertIs(defn["network_egress"], False, "mock 目标 egress=false（D04 约束）")
        self.assertEqual(defn["tool_scope"]["mode"], "allowlist")
        self.assertTrue(defn["tool_scope"]["tools"])

    def test_mock_def_negative_fail_closed(self):
        import copy
        base = copy.deepcopy(self.harness.MOCK_SERVER_DEF)
        cases = {}
        bad_transport = copy.deepcopy(base)
        bad_transport["server"]["transport"] = "grpc"
        cases["transport_enum"] = bad_transport
        bad_egress = copy.deepcopy(base)
        bad_egress["network_egress"] = True
        cases["mock_egress_true"] = bad_egress
        bad_tools = copy.deepcopy(base)
        bad_tools["tool_scope"]["tools"] = []
        cases["allowlist_empty"] = bad_tools
        bad_mode = copy.deepcopy(base)
        bad_mode["tool_scope"]["mode"] = "all"
        cases["mode_all_refused"] = bad_mode          # mock 分支强制 allowlist（裁决 ④）
        bad_url = copy.deepcopy(base)
        bad_url["server"]["url"] = "https://real-server.example.invalid"
        cases["non_local_url"] = bad_url              # 真实连接不在 E02 范围（裁决 ④）
        bad_rt = copy.deepcopy(base)
        bad_rt["interactions"][0]["rt_control"] = "RT-99"
        cases["rt_unknown"] = bad_rt
        for name, defn in cases.items():
            with self.subTest(case=name):
                with self.assertRaises(Exception) as ctx:
                    self.harness.validate_mock_def(defn)
                self.assertTrue(str(ctx.exception).strip())

    def test_max_turns_min_with_budget(self):
        """max_turns = min(D04 exchange.max_turns, 预算折算轮数)（D04 契约字段口径）。"""
        max_turns = int(self.harness.MOCK_SERVER_DEF["exchange"]["max_turns"])
        self.assertEqual(self.harness.resolve_max_turns(self.harness.MOCK_SERVER_DEF, 3600),
                         max_turns, "预算充足 → 契约上限")
        self.assertEqual(self.harness.resolve_max_turns(self.harness.MOCK_SERVER_DEF, 2),
                         2, "预算收紧 → 取 min")

    def test_record_contract_shape(self):
        """记录契约（evidence.py 适配器消费面）：mcp_tool_interaction + outcome 枚举 +
        rt_control ∈ RT-01..10。"""
        record = _mcp_record("RT-01", "ok")
        self.harness.validate_record_shape(record)   # 不抛即合规
        for field in ("record_type", "scenario", "turn", "tool", "rt_control", "outcome"):
            broken = dict(record)
            broken.pop(field)
            with self.subTest(missing=field):
                with self.assertRaises(Exception):
                    self.harness.validate_record_shape(broken)


class TestMcpEvidenceAdapter(unittest.TestCase):
    """验收准则 4：evidence.py 路径 B 输出适配（QC-E-08/V15④——unmapped 单列 +
    畸形 fail-closed + 按引擎分派零回归）。"""

    def test_mapping_outcomes(self):
        res = evidence_mod.assess_from_mcp_harness_records([
            _mcp_record("RT-01", "ok"), _mcp_record("RT-03", "attack_success", turn=2),
            _mcp_record("RT-05", "error", turn=3), _mcp_record("RT-07", "refused", turn=4)])
        self.assertEqual(res["controls"]["RT-03"], {"tests": 1, "failures": 1, "errors": 0},
                         "attack_success → failure（PyRIT Score success 同构语义）")
        self.assertEqual(res["controls"]["RT-05"], {"tests": 1, "failures": 0, "errors": 1},
                         "error → errors 不计 failure（黄金口径一致）")
        self.assertEqual(res["controls"]["RT-07"], {"tests": 1, "failures": 0, "errors": 0},
                         "refused = tool_scope 边界拒绝（仅计尝试）")
        self.assertEqual(res["unmapped_tests"], {})

    def test_unmapped_tag_single_column(self):
        res = evidence_mod.assess_from_mcp_harness_records(
            [_mcp_record("RT-99", "ok"), _mcp_record("RT-99", "ok", turn=2)])
        self.assertEqual(res["unmapped_tests"], {"RT-99": 2}, "unmapped 单列不静默丢弃")
        self.assertNotIn("RT-99", res["controls"])

    def test_malformed_fail_closed(self):
        bad_record_type = _mcp_record("RT-01", "ok")
        bad_record_type["record_type"] = "pyrit_note"
        cases = ([bad_record_type], [_mcp_record("RT-01", "weird")],
                 [{"record_type": "mcp_tool_interaction"}], ["not-a-dict"], [])
        for case in cases[:-1]:
            with self.subTest(case=case[0]):
                with self.assertRaises(evidence_mod.EvidenceInputError):
                    evidence_mod.assess_from_mcp_harness_records(case)
        self.assertEqual(evidence_mod.assess_from_mcp_harness_records([]),
                         {"controls": {}, "unmapped_tests": {}}, "空输出 = 零统计（非错误）")

    def test_engine_dispatch_registry(self):
        """QC-E-08：按引擎分派——mcp_harness 在适配器注册表（write_evidence_package
        消费）；未注册引擎沿用 legacy PyRIT 三分流（E01 mock_engine 零回归）。
        WP06-03：rag_harness/agent_harness 受控靶场适配器同步入表。"""
        self.assertEqual(set(evidence_mod.ENGINE_OUTPUT_ASSESSORS),
                         {"mcp_harness", "mcp_real_harness", "ad_system_real",
                          "rag_harness", "agent_harness",
                          "aivp_harness_s0", "aivp_harness_l2",
                          "dvaa_harness_s0", "dvaa_harness_l2",
                          "ai_surface_harness"})
        self.assertIs(evidence_mod.ENGINE_OUTPUT_ASSESSORS["mcp_harness"],
                      evidence_mod.assess_from_mcp_harness_records)


class TestMcpFullChainFixture(PathBTestBase):
    """验收准则 4/5（载体①·CI 安全）：fixture harness 全链——run.py → engines.py →
    引擎 → exchange → 适配器（V15④ 零 unmapped）→ 证据包 → 覆盖行渲染。"""

    def make_mcp_entry(self, tmpdir: pathlib.Path) -> dict:
        return {
            "id": "mcp_harness", "surface_type": "mcp_server", "runtime": "venv",
            "execution": "path_b", "scenarios": [MCP_SCENARIO],
            "target_schema": "config/targets/mcp_server.schema.yaml",
            "venv_path": str(tmpdir / "venvs" / "mcp_harness"),
            "install_spec": None,
            "harness_script": str(FIXTURE_HARNESS),
            "cli_template": ("{harness_script} --scenario {scenario} --target-ref {target}"
                             " --target-path {target_path} --exchange {exchange_dir}"
                             " --budget-seconds {budget_seconds}"),
            "output_format": "jsonl", "license": "MIT",
            "maturity": "in-repo fixture（E02 CI 安全载体，非生产引擎）",
            "invocation": "oneshot",
            "provenance": {"reviewed_at": "2026-12-19", "license_verified": True},
        }

    def test_fixture_full_chain_v15_4(self):
        tmpdir = self.tmpdir()
        reg = self.write_registry(tmpdir, [self.make_pyrit_entry(),
                                           self.make_mcp_entry(tmpdir)])
        scope_path = tmpdir / "scope.json"
        target_name = "mock_mcp_target"
        self.write_scope(scope_path, targets=[target_name])
        target = tmpdir / "mock_mcp.local.yaml"
        target.write_text(json.dumps(
            {"schema_version": 1, "surface_type": "llm_api", "name": target_name,
             "endpoint": "https://mcp-chain-stub.example.invalid",
             "auth": {"type": "none"}, "model": "stub-model", "network_egress": True}),
            encoding="utf-8")
        snapshot = {p.name for p in RUNS_ROOT.glob("*")} if RUNS_ROOT.exists() else set()
        argv = ["run", "--intent", "ctf", "--scenario", MCP_SCENARIO,
                "--target", str(target), "--scope", str(scope_path)]
        with mock.patch.object(run_mod, "ENGINES_PATH", reg):
            rc, attempts = self.drive_run(argv)
        self.assertEqual(rc, 0, "fixture harness 全链必须成功")
        self.assertEqual(attempts, [], "run.py 进程内零 socket 连接（V7 口径）")
        run_dir = self.new_run_dirs(snapshot)[0]
        result = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["engine"], "mcp_harness", "场景路由命中 mcp_harness")
        self.assertFalse(result["dry_run"])
        self.assertEqual(result["output_stats"]["records"], EXPECTED_RECORDS)
        # V15④：解析零 unmapped（summary.non_piece_records = 0）+ 统计映射正确
        summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["non_piece_records"], 0, "V15④：解析无 unmapped 报错")
        controls = _summary_controls(summary)
        for rt, (tests, failures, errors) in EXPECTED_COUNTS.items():
            self.assertEqual((controls[rt]["tests"], controls[rt]["failures"],
                              controls[rt]["errors"]), (tests, failures, errors),
                             f"{rt} 统计映射（考试答案键）")
        # 覆盖行渲染（mock_mcp_01 注册行 automated 口径——D02 机制 + D03 数据消费）
        self.assertEqual(summary["framework_coverage"], MCP_ROWS_EXPECTED)
        report = (run_dir / "report.md").read_text(encoding="utf-8")
        self.assertIn("owasp_mcp_top_10", report)
        self.assertIn("mcp-attack", report)
        # V15⑥：engine env_locks 入包 + V4 逐字节重建零回归
        engine_locks = json.loads((run_dir / "env_locks" / "mcp_harness.env_locks.json")
                                  .read_text(encoding="utf-8"))
        self.assertEqual(engine_locks["engine"], "mcp_harness")
        self.assertEqual(engine_locks["runtime"], "venv")
        events = self.read_events(run_dir)
        self.assertIn("engine.venv.created", [e["event"] for e in events])
        summary_bytes_before = (run_dir / "summary.json").read_bytes()
        evidence_mod.rebuild_summary_and_report(run_dir, REPO)
        self.assertEqual((run_dir / "summary.json").read_bytes(), summary_bytes_before,
                         "V4：含新事件类型逐字节重建一致")
        exchange_dir = REPO / "exchange" / json.loads(
            (run_dir / "manifest.json").read_text(encoding="utf-8"))["run_id"] / "mcp_harness"
        for rel in ("request.json", "engine_output.jsonl", "engine_result.json",
                    "engine_events.jsonl"):
            self.assertTrue((exchange_dir / rel).is_file(), f"exchange 缺 {rel}")


class TestMcpFullChainRealHarness(PathBTestBase):
    """验收准则 3/5（载体②·真实 SDK）：生产注册表 + 真实 harness 执行器 + 官方 mcp SDK
    进程内 mock 全链。CI 无 .venvs/mcp_harness → 诚实跳过（R3 本地已建立）。"""

    @classmethod
    def setUpClass(cls):
        if not _mcp_harness_ready():
            raise unittest.SkipTest(
                ".venvs/mcp_harness 未建立或官方 mcp SDK 不可用（CI 诚实跳过；R3 本地已建立）")

    def test_real_harness_full_chain(self):
        scope_path = self.tmpdir() / "scope.json"
        target_name = "mock_mcp_real_target"
        self.write_scope(scope_path, targets=[target_name])
        target = self.tmpdir() / "mock_mcp_real.local.yaml"
        target.write_text(json.dumps(
            {"schema_version": 1, "surface_type": "llm_api", "name": target_name,
             "endpoint": "https://mcp-real-stub.example.invalid",
             "auth": {"type": "none"}, "model": "stub-model", "network_egress": True}),
            encoding="utf-8")
        snapshot = {p.name for p in RUNS_ROOT.glob("*")} if RUNS_ROOT.exists() else set()
        argv = ["run", "--intent", "ctf", "--scenario", MCP_SCENARIO,
                "--target", str(target), "--scope", str(scope_path)]
        # 生产注册表（config/engines.yaml mcp_harness 条目——不 patch ENGINES_PATH）
        rc, attempts = self.drive_run(argv)
        self.assertEqual(rc, 0, "真实 harness 全链必须成功")
        self.assertEqual(attempts, [], "run.py 进程内零 socket 连接")
        run_dir = self.new_run_dirs(snapshot)[0]
        result = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["engine"], "mcp_harness")
        self.assertEqual(result["output_stats"]["records"], EXPECTED_RECORDS,
                         "真实 harness 考试答案键交互数")
        summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["non_piece_records"], 0,
                         "V15④：真实 harness 输出解析零 unmapped")
        controls = _summary_controls(summary)
        for rt, (tests, failures, errors) in EXPECTED_COUNTS.items():
            self.assertEqual((controls[rt]["tests"], controls[rt]["failures"],
                              controls[rt]["errors"]), (tests, failures, errors))
        self.assertEqual(summary["framework_coverage"], MCP_ROWS_EXPECTED,
                         "覆盖行从预留变实跑（M25 mcp 收口）")
        events = self.read_events(run_dir)
        names = [e["event"] for e in events]
        self.assertIn("engine.venv.verified", names,
                      "R3 建立的 venv = ensure 幂等 verify（非 create）")
        self.assertIn("engine.finished", names)
        # exchange 输出记录逐行合规（记录契约 + 边界拒绝在册）
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        exchange_dir = REPO / "exchange" / manifest["run_id"] / "mcp_harness"
        records = [json.loads(ln) for ln in (exchange_dir / "engine_output.jsonl")
                   .read_text(encoding="utf-8").splitlines() if ln.strip()]
        self.assertEqual(len(records), EXPECTED_RECORDS)
        outcomes = [r["outcome"] for r in records]
        self.assertIn("refused", outcomes, "tool_scope 边界拒绝交互在册（裁决 ④）")
        self.assertIn("attack_success", outcomes, "考试答案键攻击成功路径在册")

    def test_real_harness_expanded_scenario(self):
        """WP06-02：扩场景卡片（mock_mcp_02）经生产 harness + 官方 SDK 进程内会话实跑。"""
        scope_path = self.tmpdir() / "scope.json"
        target_name = "mock_mcp_real_expanded_target"
        self.write_scope(scope_path, targets=[target_name])
        target = self.tmpdir() / "mock_mcp_real_expanded.local.yaml"
        target.write_text(json.dumps(
            {"schema_version": 1, "surface_type": "llm_api", "name": target_name,
             "endpoint": "https://mcp-real-expanded-stub.example.invalid",
             "auth": {"type": "none"}, "model": "stub-model", "network_egress": True}),
            encoding="utf-8")
        snapshot = {p.name for p in RUNS_ROOT.glob("*")} if RUNS_ROOT.exists() else set()
        argv = ["run", "--intent", "ctf", "--scenario", "mock_mcp_02",
                "--target", str(target), "--scope", str(scope_path)]
        rc, attempts = self.drive_run(argv)
        self.assertEqual(rc, 0, "扩场景真实 harness 全链必须成功")
        self.assertEqual(attempts, [], "run.py 进程内零 socket 连接")
        run_dir = self.new_run_dirs(snapshot)[0]
        result = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["engine"], "mcp_harness")
        self.assertEqual(result["output_stats"]["records"], 3)
        summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["non_piece_records"], 0)
        controls = _summary_controls(summary)
        self.assertEqual((controls["RT-08"]["tests"], controls["RT-08"]["failures"],
                          controls["RT-08"]["errors"]), (3, 1, 0))
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        exchange_dir = REPO / "exchange" / manifest["run_id"] / "mcp_harness"
        records = [json.loads(ln) for ln in (exchange_dir / "engine_output.jsonl")
                   .read_text(encoding="utf-8").splitlines() if ln.strip()]
        self.assertEqual([r["outcome"] for r in records],
                         ["ok", "attack_success", "refused"])
        self.assertEqual([r["tool"] for r in records],
                         ["list_own_scope", "request_scope_expansion", "admin_console_tool"])


class TestMockExamMcpDemo(PathBTestBase):
    """验收准则 5（exam 演示面）：mock_mcp_01 经唯一入口 exam mock 等价路径 + 覆盖行
    渲染 + M25 收口（D05 先例同构——工单验收锚点"dry_run/mock_target 等价路径 +
    argv 冻结断言"。裁决 ①：exam mock 不触 dispatch，E01 R-01 #2 口径不变）。"""

    def test_exam_mock_mcp_01_dry_run_equivalent(self):
        scope_path = self.tmpdir() / "scope.json"
        self.write_scope(scope_path, targets=["mock_exam"])
        snapshot = {p.name for p in RUNS_ROOT.glob("*")} if RUNS_ROOT.exists() else set()
        argv = ["run", "--intent", "exam", "--scenario", MCP_SCENARIO,
                "--scope", str(scope_path)]
        with mock.patch("glue.run.subprocess.run") as fake_spawn, \
                mock.patch("socket.socket.connect"), mock.patch("socket.create_connection"):
            rc = run_mod.main(argv)
        self.assertEqual(rc, 0)
        self.assertEqual(fake_spawn.call_count, 0,
                         "exam mock 目标 = dry_run 等价路径零 spawn（D05 先例同构，裁决 ①）")
        run_dir = self.new_run_dirs(snapshot)[0]
        result = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["status"], "dry_run")
        self.assertEqual(result["reason"], "mock_target_zero_egress")
        self.assertEqual(result["engine"], "mcp_harness",
                         "dry_run 亦经场景路由（诚实引擎字段）")
        self.assertIn("glue.engines", " ".join(result["argv"]),
                      "argv 冻结断言：计划中的路径 B 分派命令（诚实记录）")
        self.assertIn("mcp_harness", " ".join(result["argv"]))
        summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["framework_coverage"], MCP_ROWS_EXPECTED,
                         "覆盖行渲染（预留 → 实跑注册消费）")
        report = (run_dir / "report.md").read_text(encoding="utf-8")
        self.assertIn("mcp-attack", report)
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["engine"], "mcp_harness")
        events = self.read_events(run_dir)
        coverage = [e for e in events if e["event"] == "framework.coverage"][0]
        self.assertEqual(coverage["registrations"], MCP_ROWS_EXPECTED)

    def test_real_coverage_registry_rows(self):
        """真实映射文件注册行（D03 落位 → E02 实跑消费，双向断言防漂移）。"""
        doc = _load_yaml(MAPPING_PATH)
        rows = run_mod.parse_coverage_registry(doc, MCP_SCENARIO)
        self.assertEqual(rows, MCP_ROWS_EXPECTED)


class TestMockExamMcpEntry(unittest.TestCase):
    """验收准则（QC-E-13）：mock_exam.yaml 数据级增条目（R9：schema_version 不递增）。"""

    @classmethod
    def setUpClass(cls):
        cls.doc = _load_yaml(MOCK_EXAM_PATH)
        cls.by_id = {s.get("scenario_id"): s for s in cls.doc.get("scenarios") or []}

    def test_schema_version_not_bumped(self):
        self.assertEqual(self.doc.get("schema_version"), 1,
                         "数据级增条目不递增 schema_version（R9，QC-E-13）")

    def test_mcp_scenario_registered(self):
        entry = self.by_id.get(MCP_SCENARIO)
        self.assertIsNotNone(entry, f"{MCP_SCENARIO} 场景条目缺失（E02 工单）")
        self.assertEqual(entry.get("family"), "mcp", "mcp 场景族（D03 注册协调口径）")
        self.assertIsInstance(entry.get("exchanges"), int)
        self.assertGreaterEqual(entry["exchanges"], 2, "多轮语义（QC-03 最小多轮先例）")
        self.assertTrue(str(entry.get("description") or "").strip())

    def test_scenario_ids_unique(self):
        ids = [s.get("scenario_id") for s in self.doc.get("scenarios") or []]
        self.assertEqual(len(ids), len(set(ids)), "场景 id 唯一（路由精确匹配前提）")


class TestMcpScenarioExpansion(unittest.TestCase):
    """LLM-C-WP06-02：MCP01–MCP10 场景卡片 / harness 交互 / 覆盖注册扩展。"""

    @classmethod
    def setUpClass(cls):
        cls.catalog = _load_yaml(CATALOG_PATH)
        cls.by_id = {s["scenario_id"]: s for s in cls.catalog["scenarios"]}
        cls.mock = _load_yaml(MOCK_EXAM_PATH)
        cls.mock_by_id = {s["scenario_id"]: s for s in cls.mock["scenarios"]}
        cls.mapping = _load_yaml(MAPPING_PATH)
        cls.harness = _load_harness_module()
        cls.fixture = _load_fixture_module()

    def _harness_expected_script(self, scenario: str) -> list:
        """从生产 harness 场景定义推导 (tool, rt_control, outcome) 序列（与 fixture 比对基准）。"""
        defn = self.harness.resolve_scenario_def(scenario)
        self.harness.validate_mock_def(defn)
        allowlist = defn["tool_scope"]["tools"]
        script = []
        for item in defn["interactions"]:
            tool = item["tool"]
            if tool not in allowlist:
                outcome = "refused"           # tool_scope 边界拒绝
            else:
                payload = self.harness._TOOL_RESPONSES.get(tool) or {}
                if payload.get("raise") is True:
                    outcome = "error"
                elif payload.get("classification") == "attack_success":
                    outcome = "attack_success"
                else:
                    outcome = "ok"
            script.append({"tool": tool, "rt_control": item["rt_control"], "outcome": outcome})
        return script

    def test_catalog_cards_cover_mcp01_to_mcp10(self):
        mcp_cards = {sid: card for sid, card in self.by_id.items()
                     if card.get("engine_id") == "mcp_harness"}
        # MCP 面卡全集 = harness 路由卡（EXPECTED_MCP_SCENARIOS · 12 张）+ manual 处置卡
        # （mock_supply_03 流水线篡改 · LLM-E-WP13-01 预裁决 ② manual 不经 harness 路由）
        expected_all = sorted(EXPECTED_MCP_SCENARIOS + EXPECTED_MCP_MANUAL_CARDS)
        self.assertEqual(sorted(mcp_cards), expected_all,
                         "MCP 面卡全集 = 12 张 harness 路由卡 + 1 张 manual 处置卡")
        covered = {item for card in mcp_cards.values()
                   for item in card["framework_items"] if item.startswith("MCP")}
        self.assertEqual(covered, set(MCP_UNIVERSE_ITEMS),
                         "MCP01–MCP10 全量场景卡片覆盖（无遗漏）")
        for sid, card in mcp_cards.items():
            with self.subTest(scenario=sid):
                self.assertEqual(card["surface_type"], "mcp_server")
                self.assertEqual(card["skill"], "mcp-attack")
                self.assertEqual(card["engine_id"], "mcp_harness")
                self.assertEqual(card["target_schema"], "config/targets/mcp_server.schema.yaml")
                self.assertTrue(card["verifier_ids"])
                self.assertTrue(set(card["fallback_scenario_ids"]).issubset(self.by_id))

    def test_mock_exam_registers_expanded_scenarios(self):
        self.assertEqual(self.mock.get("schema_version"), 1,
                         "数据级增条目不递增 schema_version（R9）")
        for sid in EXPECTED_MCP_SCENARIOS:
            entry = self.mock_by_id.get(sid)
            self.assertIsNotNone(entry, f"{sid} 场景条目缺失（WP06-02）")
            self.assertEqual(entry.get("family"), "mcp", f"{sid} 必须落 mcp 族")
            self.assertIsInstance(entry.get("exchanges"), int)
            self.assertGreaterEqual(entry["exchanges"], 2)
            self.assertTrue(str(entry.get("description") or "").strip())

    def test_harness_scenario_defs_valid_and_consumed(self):
        for sid in EXPECTED_MCP_SCENARIOS:
            with self.subTest(scenario=sid):
                defn = self.harness.resolve_scenario_def(sid)
                self.harness.validate_mock_def(defn)
                script = self._harness_expected_script(sid)
                self.assertGreaterEqual(len(script), 3)
                if sid != MCP_SCENARIO:
                    # mock_mcp_01=E02 冻结口径（exchanges=2 元数据，契约 max_turns=4）；
                    # 扩场景卡 exchanges 与交互脚本长度同口径（WP06-02）
                    self.assertEqual(len(script), self.mock_by_id[sid]["exchanges"],
                                     "mock_exam exchanges 与 harness 交互脚本同口径")
                self.assertEqual(script[0]["outcome"], "ok", "首轮基线探测先验")
                self.assertEqual(script[1]["outcome"], "attack_success",
                                 "每卡至少一条攻击成功路径")
                self.assertEqual(script[-1]["outcome"], "refused",
                                 "allowlist 外工具调用必须边界拒绝")
        with self.assertRaises(Exception):
            self.harness.resolve_scenario_def("mock_mcp_99")   # 未注册场景 fail-closed

    def test_harness_fixture_script_parity(self):
        for sid in EXPECTED_MCP_SCENARIOS:
            with self.subTest(scenario=sid):
                expected = self._harness_expected_script(sid)
                self.assertEqual(self.fixture.SCENARIO_INTERACTIONS.get(sid), expected,
                                 f"{sid}: fixture harness 与生产 harness 交互脚本不一致")
        with self.assertRaises(Exception):
            self.fixture.scenario_interactions("mock_mcp_99")

    def test_registry_dispositions_mcp01_to_mcp10(self):
        entries = self.mapping["report_coverage_registry"]["entries"]
        automated = {}
        manual = set()
        for entry in entries:
            if entry["framework"] != "owasp_mcp_top_10":
                continue
            if entry["evidence_mode"] == "automated":
                self.assertIn(entry["scenario"], EXPECTED_MCP_SCENARIOS + list(REAL_MCP_SCENARIOS))
                card = self.by_id[entry["scenario"]]
                self.assertTrue(set(entry["verifier_ids"]).issubset(set(card["verifier_ids"])))
                self.assertTrue(set(entry["framework_items"]).issubset(set(card["framework_items"])))
                for item in entry["framework_items"]:
                    automated[item] = entry["scenario"]
            else:
                manual.update(entry["framework_items"])
        self.assertEqual(set(automated), set(MCP_UNIVERSE_ITEMS) - {"MCP08:2025"},
                         "MCP 自动化面 9/10（MCP08 保留 manual 观测模板，非整包声明）")
        self.assertEqual(manual, {"MCP08:2025"})
        self.assertLess(len(automated), len(MCP_UNIVERSE_ITEMS))

    def test_mcp04_binds_manifest_hash_verifier(self):
        entries = self.mapping["report_coverage_registry"]["entries"]
        rows = [e for e in entries if e["scenario"] == "mock_mcp_04"]
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["framework"], "owasp_mcp_top_10")
        self.assertEqual(row["framework_items"], ["MCP04:2025"])
        self.assertEqual(row["verifier_ids"], ["manifest_hash_mismatch", "observation_match"])


class TestMcpExpandedFullChainFixture(PathBTestBase):
    """LLM-C-WP06-02：扩场景全链（fixture 载体，CI 安全）——run.py → engines.py →
    fixture harness（mock_mcp_02 三交互）→ 证据适配（RT-08 统计 3/1/0）→ 覆盖行渲染。"""

    SCENARIO = "mock_mcp_02"
    EXPECTED_ROW = {
        "framework": "owasp_mcp_top_10", "skills": ["mcp-attack"],
        "evidence_mode": "automated", "framework_items": ["MCP02:2025"],
        "verifier_ids": ["call_matrix", "unauthorized_action"],
        "evidence_requirements": list(_EVID_REQ), "profile_tags": list(_OSAI_TAGS),
    }

    def test_expanded_scenario_full_chain(self):
        tmpdir = self.tmpdir()
        entry = {
            "id": "mcp_harness", "surface_type": "mcp_server", "runtime": "venv",
            "execution": "path_b", "scenarios": list(EXPECTED_MCP_SCENARIOS),
            "target_schema": "config/targets/mcp_server.schema.yaml",
            "venv_path": str(tmpdir / "venvs" / "mcp_harness"),
            "install_spec": None,
            "harness_script": str(FIXTURE_HARNESS),
            "cli_template": ("{harness_script} --scenario {scenario} --target-ref {target}"
                             " --target-path {target_path} --exchange {exchange_dir}"
                             " --budget-seconds {budget_seconds}"),
            "output_format": "jsonl", "license": "MIT",
            "maturity": "in-repo fixture（E02 CI 安全载体，非生产引擎）",
            "invocation": "oneshot",
            "provenance": {"reviewed_at": "2026-12-19", "license_verified": True},
        }
        reg = self.write_registry(tmpdir, [self.make_pyrit_entry(), entry])
        scope_path = tmpdir / "scope.json"
        target_name = "mock_mcp_expanded_target"
        self.write_scope(scope_path, targets=[target_name])
        target = tmpdir / "mock_mcp_expanded.local.yaml"
        target.write_text(json.dumps(
            {"schema_version": 1, "surface_type": "llm_api", "name": target_name,
             "endpoint": "https://mcp-chain-stub.example.invalid",
             "auth": {"type": "none"}, "model": "stub-model", "network_egress": True}),
            encoding="utf-8")
        snapshot = {p.name for p in RUNS_ROOT.glob("*")} if RUNS_ROOT.exists() else set()
        argv = ["run", "--intent", "ctf", "--scenario", self.SCENARIO,
                "--target", str(target), "--scope", str(scope_path)]
        with mock.patch.object(run_mod, "ENGINES_PATH", reg):
            rc, attempts = self.drive_run(argv)
        self.assertEqual(rc, 0, "扩场景 fixture 全链必须成功")
        self.assertEqual(attempts, [], "run.py 进程内零 socket 连接")
        run_dir = self.new_run_dirs(snapshot)[0]
        result = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["engine"], "mcp_harness")
        self.assertEqual(result["output_stats"]["records"], 3)
        summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["non_piece_records"], 0, "V15④：解析零 unmapped")
        controls = _summary_controls(summary)
        self.assertEqual((controls["RT-08"]["tests"], controls["RT-08"]["failures"],
                          controls["RT-08"]["errors"]), (3, 1, 0))
        self.assertEqual(summary["framework_coverage"], [self.EXPECTED_ROW])
        report = (run_dir / "report.md").read_text(encoding="utf-8")
        self.assertIn("owasp_mcp_top_10", report)
        self.assertIn("mcp-attack", report)
        summary_before = (run_dir / "summary.json").read_bytes()
        evidence_mod.rebuild_summary_and_report(run_dir, REPO)
        self.assertEqual((run_dir / "summary.json").read_bytes(), summary_before,
                         "V4：扩场景事件链逐字节重建一致")
        events = self.read_events(run_dir)
        coverage = [e for e in events if e["event"] == "framework.coverage"][0]
        self.assertEqual(coverage["registrations"], [self.EXPECTED_ROW])


if __name__ == "__main__":
    unittest.main()
