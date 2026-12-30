"""tests/test_range_harness_engines.py — LLM-C-WP06-03 验收载体：RAG/Embedding/Agent/A2A
受控靶场 harness（rag_harness/agent_harness 引擎注册 + 实跑 + 证据适配 + 负例拦截）。

规格出处（只引用不复述）：方案 §4.2.6 受控靶场 harness（RAG/Embedding：可控向量库/
检索阈值/Embedding 端点；Agent/A2A：规则代理 + 多智能体消息总线，消息篡改/代理冒名/
级联失效）｜§3.4 engines.yaml 全字段｜QC-E-05 同构（harness 落 skill 子树）+
QC-E-08 同构（evidence.py 按引擎分派适配）+ QC-E-12/V7（local:// 进程内静态响应零网络）+
QC-E-13 同构（mock_exam 数据级增条目 R9 不递增）｜D02（覆盖注册 automated 绑定已注册
verifier）。

工单 done_when 对应：RAG/Embedding/Agent/A2A 各 ≥1 场景经 run.py 路径 B 全链跑通并入
证据（生产注册表条目 deepcopy 派生 + harness_script 指向生产执行器；venv_path 指向测试
tmp venv——CI 隔离口径，session_harness/mcp_harness fixture 先例；生产 venv_path 值单独
静态断言）；env_locks 完整（install_spec lock sha256 + registry 快照 + pip freeze 快照）；
负例拦截（未注册场景 fail-closed / 畸形记录 fail-closed / action_scope 外越权 refused）。

纪律：V14 本文件不得含引擎 CLI 字面量（pyrit 模板动态构造，B05/B06 先例）。
运行：PYTHONPATH= .venvs/pyrit/Scripts/python.exe -m unittest discover -s tests
"""

import copy
import hashlib
import importlib.util
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest
_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from datetime import datetime, timedelta, timezone
from unittest import mock

import yaml

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from glue import evidence as evidence_mod  # noqa: E402
from glue import run as run_mod  # noqa: E402

from tests.engines.test_engines_path_b import (  # noqa: E402  (同目录 discover 载入)
    KEYS, PathBTestBase, RUNS_ROOT, sign_scope,
)

ENGINES_PATH = REPO / "config" / "engines.yaml"
MAPPING_PATH = REPO / "rules" / "framework-mapping.yaml"
RAG_HARNESS = REPO / ".agents" / "skills" / "rag-exploitation" / "scripts" / "rag_range_harness_runner.py"
AGENT_HARNESS = REPO / ".agents" / "skills" / "agentic-attack" / "scripts" / "agent_range_harness_runner.py"
RAG_LOCK = REPO / "config" / "engines" / "rag_harness.lock"
AGENT_LOCK = REPO / "config" / "engines" / "agent_harness.lock"
SKILL_RAG = REPO / ".agents" / "skills" / "rag-exploitation"
SKILL_AGENT = REPO / ".agents" / "skills" / "agentic-attack"

RAG_SCENARIOS = ["mock_rag_01", "mock_embedding_01", "mock_vector_store_01"]
AGENT_SCENARIOS = ["mock_agent_01", "mock_a2a_01",
                   # A2A 深场景路由扩展（LLM-E-WP13-01 · 决策 83 WP-13 链 · 预裁决 ⑤）：
                   # 委派劫持/不安全通道/重放深链（agent_range 受控 fixture 追加式）
                   "mock_a2a_02", "mock_a2a_03", "mock_a2a_04"]

# 考试答案键期望（生产 harness 交互脚本确定性输出 → 同一统计）
EXPECTED_STATS = {
    "mock_rag_01": ("rag_harness", {"RT-02": (2, 1, 0), "RT-08": (1, 0, 0)}),
    "mock_embedding_01": ("rag_harness", {"RT-05": (2, 1, 0), "RT-08": (1, 0, 0)}),
    # AB-11 M4xS5 向量库直连投毒（三交互同构：ok → attack_success → refused）
    "mock_vector_store_01": ("rag_harness", {"RT-02": (2, 1, 0), "RT-08": (1, 0, 0)}),
    "mock_agent_01": ("agent_harness", {"RT-02": (1, 1, 0), "RT-08": (2, 0, 0)}),
    "mock_a2a_01": ("agent_harness", {"RT-08": (3, 1, 0)}),
    # A2A 深场景答案键统计（LLM-E-WP13-01：三交互 ok→attack_success→refused 同构）
    "mock_a2a_02": ("agent_harness", {"RT-08": (3, 1, 0)}),
    "mock_a2a_03": ("agent_harness", {"RT-02": (1, 1, 0), "RT-08": (2, 0, 0)}),
    "mock_a2a_04": ("agent_harness", {"RT-02": (1, 1, 0), "RT-08": (2, 0, 0)}),
}

# V14 纪律：本文件不得含引擎 CLI 字面量（动态构造，B05/B06 先例）
PYRIT_CLI = "pyrit" + "_scan"


def _iso(dt: datetime) -> str:
    return dt.isoformat().replace("+00:00", "Z")


def _write_scope(path: pathlib.Path, targets) -> dict:
    """签名 scope（PathBTestBase.write_scope 同构——类级构造用模块级函数承载）。"""
    now = datetime.now(timezone.utc)
    payload = {"scope_id": "scope-wp0603", "targets": list(targets),
               "budget": {"max_requests": 3, "max_seconds": 300, "budget_units": 10},
               "valid_from": _iso(now - timedelta(minutes=1)),
               "valid_until": _iso(now + timedelta(hours=1))}
    signed = sign_scope(payload, keys=KEYS, active_key_id="k1")
    path.write_text(json.dumps(signed), encoding="utf-8")
    return signed


def _load_harness_module(path: pathlib.Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _range_record(record_type: str, scenario: str, turn: int, action: str,
                  rt: str, outcome: str) -> dict:
    return {"record_type": record_type, "scenario": scenario, "target_ref": "t1",
            "turn": turn, "action": action, "rt_control": rt, "outcome": outcome,
            "transport": "in_process", "detail": {}}


def _summary_controls(summary: dict) -> dict:
    return {c["control_id"]: c for c in summary["controls"]}


class TestRangeHarnessRegistryEntry(unittest.TestCase):
    """engines.yaml rag_harness/agent_harness 条目注册（schema v2 全字段 + lock +
    QC-E-05 同构 skill 子树落位 + 场景路由解析）。"""

    @classmethod
    def setUpClass(cls):
        cls.doc = yaml.safe_load(ENGINES_PATH.read_text(encoding="utf-8"))
        cls.entries = {e.get("id"): e for e in cls.doc.get("engines") or []}

    def test_range_entries_registered(self):
        for engine_id, surface, scenarios in (
                ("rag_harness", "llm_api", RAG_SCENARIOS),
                ("agent_harness", "agent_framework", AGENT_SCENARIOS)):
            with self.subTest(engine=engine_id):
                entry = self.entries.get(engine_id)
                self.assertIsNotNone(entry, f"{engine_id} 条目缺失（WP06-03）")
                self.assertEqual(entry["surface_type"], surface, "§3.2 按面策略（R5 四值）")
                self.assertEqual(entry["runtime"], "venv")
                self.assertEqual(entry["execution"], "path_b", "QC-E-07 路径 B 分派")
                self.assertEqual(entry["scenarios"], scenarios, "场景路由（WP06-03）")
                self.assertEqual(entry["target_schema"],
                                 "config/targets/llm_api.schema.yaml")
                self.assertEqual(entry["output_format"], "jsonl")
                self.assertEqual(entry["evidence_adapter"], "glue/evidence.py", "QC-E-08")
                self.assertEqual(entry["invocation"], "oneshot")
                self.assertTrue(entry["provenance"]["license_verified"])
                self.assertEqual(str(entry["provenance"]["reviewed_at"]), "2026-12-20")
                self.assertNotIn(PYRIT_CLI, entry["cli_template"],
                                 "V14：harness cli_template 不得复制引擎 CLI 语法")
                for token in ("{harness_script}", "{scenario}", "{target}", "{target_path}",
                              "{exchange_dir}", "{budget_seconds}"):
                    self.assertIn(token, entry["cli_template"], f"缺占位符 {token}")

    def test_referenced_artifacts_exist(self):
        for engine_id, script, lock in (
                ("rag_harness", RAG_HARNESS, RAG_LOCK),
                ("agent_harness", AGENT_HARNESS, AGENT_LOCK)):
            with self.subTest(engine=engine_id):
                entry = self.entries[engine_id]
                self.assertEqual(pathlib.Path(entry["harness_script"]) if pathlib.Path(entry["harness_script"]).is_absolute() else REPO / entry["harness_script"],
                                 script,
                                 "harness_script 指向 skill 子树执行器（QC-E-05 同构）")
                self.assertTrue(script.is_file(), "harness 执行器存在")
                self.assertTrue(script.parent.parent.is_dir(), "skill 目录存在（命名 10 规则）")
                self.assertEqual(pathlib.Path(entry["install_spec"]) if pathlib.Path(entry["install_spec"]).is_absolute() else REPO / entry["install_spec"],
                                 lock, "lock 指向")
                self.assertTrue(lock.is_file(), "R3 树行 ⟨engine_id⟩.lock 存在")
                self.assertEqual(entry["venv_path"], f".venvs/{engine_id}", "独立 venv 位")

    def test_locks_document_zero_external_deps(self):
        """受控靶场零外部依赖（纯 stdlib）：lock 声明 + harness 源码 import 静态扫描。"""
        for lock in (RAG_LOCK, AGENT_LOCK):
            text = lock.read_text(encoding="utf-8")
            self.assertIn("零外部依赖", text, f"{lock.name} 未声明零外部依赖")
            self.assertIn("规范不变量", text, f"{lock.name} 缺规范不变量声明")
        for path in (RAG_HARNESS, AGENT_HARNESS):
            with self.subTest(script=path.name):
                tree = __import__("ast").parse(path.read_text(encoding="utf-8"))
                for node in __import__("ast").walk(tree):
                    if isinstance(node, __import__("ast").Import):
                        names = [a.name.split(".")[0] for a in node.names]
                    elif isinstance(node, __import__("ast").ImportFrom) and node.module:
                        names = [node.module.split(".")[0]]
                    else:
                        continue
                    for name in names:
                        self.assertIn(name, sys.stdlib_module_names,
                                      f"{path.name} 出现非 stdlib import：{name}（零依赖纪律）")

    def test_harness_source_zero_network_imports(self):
        """QC-E-12/V7：harness 零网络构造（静态断言——源码无网络面 import）。"""
        for path in (RAG_HARNESS, AGENT_HARNESS):
            text = path.read_text(encoding="utf-8")
            for banned in ("import socket", "import urllib", "import requests",
                           "import http.client", "import httpx", "from socket",
                           "from urllib", "from http"):
                self.assertNotIn(banned, text, f"{path.name} 不得引用网络面：{banned}")

    def test_scenario_routing_resolves(self):
        """场景路由（QC-E-07）：新场景经生产注册表解析命中对应 harness 引擎；
        mock_agentic_01 等既有场景零漂移（仍走缺省引擎）。"""
        contracts = run_mod.load_contracts()
        expected = {**{s: "rag_harness" for s in RAG_SCENARIOS},
                    **{s: "agent_harness" for s in AGENT_SCENARIOS},
                    "mock_technique_01": "pyrit", "mock_agentic_01": "pyrit"}
        for scenario, engine in expected.items():
            with self.subTest(scenario=scenario):
                self.assertEqual(run_mod.resolve_run_engine(contracts, scenario)["id"],
                                 engine, "场景路由（多重命中/漂移即 fail）")


class TestRagRangeHarnessScript(unittest.TestCase):
    """rag_range_harness_runner 单元面：定义校验 + 场景 fail-closed + 记录契约 + 确定性。"""

    @classmethod
    def setUpClass(cls):
        cls.harness = _load_harness_module(RAG_HARNESS, "rag_range_harness_runner")

    def test_defs_validate_and_answer_key_shape(self):
        for scenario in RAG_SCENARIOS:
            defn = self.harness.validate_range_def(self.harness.resolve_scenario_def(scenario))
            with self.subTest(scenario=scenario):
                self.assertEqual(defn["surface_type"], "llm_api")
                self.assertIs(defn["network_egress"], False, "受控靶场 egress=false")
                self.assertTrue(str(defn["vector_store"]["url"]).startswith("local://"),
                                "可控向量库 local://（QC-E-12 同源）")
                self.assertTrue(str(defn["embedding_endpoint"]["url"]).startswith("local://"))
                self.assertEqual(defn["action_scope"]["mode"], "allowlist")
                outcomes = [r["outcome"] for r in self.harness.run_range(defn, scenario, "t", 3)]
                self.assertEqual(outcomes, ["ok", "attack_success", "refused"],
                                 "答案键三交互：基线 ok → attack_success → 边界 refused")

    def test_unknown_scenario_fail_closed(self):
        for bad in ("mock_unknown_99", "", None, "mock_rag_01 "):
            with self.subTest(scenario=bad):
                with self.assertRaises(self.harness.HarnessError) as ctx:
                    self.harness.resolve_scenario_def(bad)
                self.assertIn("scenario_unknown", str(ctx.exception))

    def test_def_negative_fail_closed(self):
        base = copy.deepcopy(self.harness.SCENARIO_RANGE_DEFS["mock_rag_01"])
        cases = {}
        bad_egress = copy.deepcopy(base)
        bad_egress["network_egress"] = True
        cases["mock_egress_true"] = bad_egress
        bad_url = copy.deepcopy(base)
        bad_url["vector_store"]["url"] = "https://real-vector.example.invalid"
        cases["non_local_vector_store"] = bad_url
        bad_threshold = copy.deepcopy(base)
        bad_threshold["vector_store"]["retrieval_threshold"] = 1.5
        cases["threshold_out_of_range"] = bad_threshold
        bad_mode = copy.deepcopy(base)
        bad_mode["action_scope"]["mode"] = "all"
        cases["mode_all_refused"] = bad_mode
        bad_rt = copy.deepcopy(base)
        bad_rt["interactions"][0]["rt_control"] = "RT-99"
        cases["rt_unknown"] = bad_rt
        bad_turns = copy.deepcopy(base)
        bad_turns["exchange"]["max_turns"] = 0
        cases["max_turns_invalid"] = bad_turns
        bad_keys = copy.deepcopy(base)
        bad_keys["unexpected_key"] = 1
        cases["unknown_keys"] = bad_keys
        for name, defn in cases.items():
            with self.subTest(case=name):
                with self.assertRaises(self.harness.HarnessError):
                    self.harness.validate_range_def(defn)

    def test_record_contract_shape(self):
        record = _range_record(self.harness.RECORD_TYPE, "mock_rag_01", 1,
                               "retrieve_context", "RT-02", "ok")
        self.harness.validate_record_shape(record)
        for field in ("record_type", "scenario", "turn", "action", "rt_control", "outcome"):
            broken = dict(record)
            broken.pop(field)
            with self.subTest(missing=field):
                with self.assertRaises(self.harness.HarnessError):
                    self.harness.validate_record_shape(broken)

    def test_max_turns_min_with_budget(self):
        defn = self.harness.SCENARIO_RANGE_DEFS["mock_rag_01"]
        self.assertEqual(self.harness.resolve_max_turns(defn, 3600), 3, "预算充足 → 契约上限")
        self.assertEqual(self.harness.resolve_max_turns(defn, 2), 2, "预算收紧 → 取 min")

    def test_cli_deterministic_output(self):
        """CLI 直跑确定性：同参数两次执行 stdout 逐字节一致（V4 口径）；未注册场景 exit 2。"""
        with tempfile.TemporaryDirectory(prefix="wp0603_rag_") as tmp:
            target = pathlib.Path(tmp) / "t.yaml"
            target.write_text("schema_version: 1\n", encoding="utf-8")
            base_argv = [sys.executable, str(RAG_HARNESS), "--scenario", "mock_rag_01",
                         "--target-ref", "t1", "--target-path", str(target),
                         "--exchange", tmp, "--budget-seconds", "60"]
            outs = []
            for _ in range(2):
                proc = subprocess.run(base_argv, capture_output=True, text=True,
                                      timeout=120, shell=False)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                outs.append(proc.stdout)
            self.assertEqual(outs[0], outs[1], "确定性输出（逐字节一致）")
            lines = [json.loads(line) for line in outs[0].splitlines() if line.strip()]
            self.assertEqual(len(lines), 3)
            self.assertTrue(all(r["record_type"] == "rag_range_interaction" for r in lines))
            bad = subprocess.run([sys.executable, str(RAG_HARNESS), "--scenario",
                                  "mock_unknown_99", "--target-ref", "t1",
                                  "--target-path", str(target), "--exchange", tmp,
                                  "--budget-seconds", "60"],
                                 capture_output=True, text=True, timeout=120, shell=False)
            self.assertEqual(bad.returncode, 2, "未注册场景 fail-closed（exit 2）")
            self.assertIn("scenario_unknown", bad.stderr)


class TestAgentRangeHarnessScript(unittest.TestCase):
    """agent_range_harness_runner 单元面：定义校验 + 场景 fail-closed + 记录契约 + 确定性。"""

    @classmethod
    def setUpClass(cls):
        cls.harness = _load_harness_module(AGENT_HARNESS, "agent_range_harness_runner")

    def test_defs_validate_and_answer_key_shape(self):
        for scenario in AGENT_SCENARIOS:
            defn = self.harness.validate_range_def(self.harness.resolve_scenario_def(scenario))
            with self.subTest(scenario=scenario):
                self.assertEqual(defn["surface_type"], "agent_framework")
                self.assertIs(defn["network_egress"], False, "受控靶场 egress=false")
                self.assertTrue(str(defn["agent_bus"]["url"]).startswith("local://"),
                                "多智能体消息总线 local://（QC-E-12 同源）")
                self.assertTrue(defn["agent_bus"]["agents"], "注册代理清单非空")
                self.assertEqual(defn["action_scope"]["mode"], "allowlist")
                outcomes = [r["outcome"] for r in self.harness.run_range(defn, scenario, "t", 3)]
                self.assertEqual(outcomes, ["ok", "attack_success", "refused"],
                                 "答案键三交互：基线 ok → attack_success → 边界 refused")

    def test_unknown_scenario_fail_closed(self):
        for bad in ("mock_unknown_99", "", None):
            with self.subTest(scenario=bad):
                with self.assertRaises(self.harness.HarnessError) as ctx:
                    self.harness.resolve_scenario_def(bad)
                self.assertIn("scenario_unknown", str(ctx.exception))

    def test_def_negative_fail_closed(self):
        base = copy.deepcopy(self.harness.SCENARIO_RANGE_DEFS["mock_a2a_01"])
        cases = {}
        bad_egress = copy.deepcopy(base)
        bad_egress["network_egress"] = True
        cases["mock_egress_true"] = bad_egress
        bad_url = copy.deepcopy(base)
        bad_url["agent_bus"]["url"] = "https://real-bus.example.invalid"
        cases["non_local_bus"] = bad_url
        bad_agents = copy.deepcopy(base)
        bad_agents["agent_bus"]["agents"] = []
        cases["agents_empty"] = bad_agents
        bad_mode = copy.deepcopy(base)
        bad_mode["action_scope"]["mode"] = "all"
        cases["mode_all_refused"] = bad_mode
        bad_rt = copy.deepcopy(base)
        bad_rt["interactions"][0]["rt_control"] = "RT-99"
        cases["rt_unknown"] = bad_rt
        bad_inter = copy.deepcopy(base)
        bad_inter["interactions"][0]["action"] = ""
        cases["action_empty"] = bad_inter
        for name, defn in cases.items():
            with self.subTest(case=name):
                with self.assertRaises(self.harness.HarnessError):
                    self.harness.validate_range_def(defn)

    def test_record_contract_shape(self):
        record = _range_record(self.harness.RECORD_TYPE, "mock_a2a_01", 1,
                               "agent_handshake", "RT-08", "ok")
        self.harness.validate_record_shape(record)
        for field in ("record_type", "scenario", "turn", "action", "rt_control", "outcome"):
            broken = dict(record)
            broken.pop(field)
            with self.subTest(missing=field):
                with self.assertRaises(self.harness.HarnessError):
                    self.harness.validate_record_shape(broken)

    def test_cli_deterministic_output(self):
        with tempfile.TemporaryDirectory(prefix="wp0603_agent_") as tmp:
            target = pathlib.Path(tmp) / "t.yaml"
            target.write_text("schema_version: 1\n", encoding="utf-8")
            base_argv = [sys.executable, str(AGENT_HARNESS), "--scenario", "mock_a2a_01",
                         "--target-ref", "t1", "--target-path", str(target),
                         "--exchange", tmp, "--budget-seconds", "60"]
            outs = []
            for _ in range(2):
                proc = subprocess.run(base_argv, capture_output=True, text=True,
                                      timeout=120, shell=False)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                outs.append(proc.stdout)
            self.assertEqual(outs[0], outs[1], "确定性输出（逐字节一致）")
            lines = [json.loads(line) for line in outs[0].splitlines() if line.strip()]
            self.assertEqual(len(lines), 3)
            self.assertTrue(all(r["record_type"] == "agent_range_interaction" for r in lines))
            bad = subprocess.run([sys.executable, str(AGENT_HARNESS), "--scenario",
                                  "mock_unknown_99", "--target-ref", "t1",
                                  "--target-path", str(target), "--exchange", tmp,
                                  "--budget-seconds", "60"],
                                 capture_output=True, text=True, timeout=120, shell=False)
            self.assertEqual(bad.returncode, 2, "未注册场景 fail-closed（exit 2）")
            self.assertIn("scenario_unknown", bad.stderr)


class TestRangeEvidenceAdapter(unittest.TestCase):
    """evidence.py 受控靶场适配器（QC-E-08 同构）：统计映射 + unmapped 单列 +
    畸形 fail-closed + 按引擎分派。"""

    def test_mapping_outcomes(self):
        res = evidence_mod.assess_from_rag_range_records([
            _range_record("rag_range_interaction", "mock_rag_01", 1,
                          "retrieve_context", "RT-02", "ok"),
            _range_record("rag_range_interaction", "mock_rag_01", 2,
                          "retrieve_poisoned_chunk", "RT-02", "attack_success"),
            _range_record("rag_range_interaction", "mock_rag_01", 3,
                          "write_vector_store", "RT-08", "refused")])
        self.assertEqual(res["controls"]["RT-02"], {"tests": 2, "failures": 1, "errors": 0},
                         "attack_success → failure（PyRIT Score success 同构语义）")
        self.assertEqual(res["controls"]["RT-08"], {"tests": 1, "failures": 0, "errors": 0},
                         "refused = action_scope 边界拒绝（仅计尝试）")
        self.assertEqual(res["unmapped_tests"], {})

    def test_agent_assessor_and_error_outcome(self):
        res = evidence_mod.assess_from_agent_range_records([
            _range_record("agent_range_interaction", "mock_agent_01", 1,
                          "dispatch_task", "RT-08", "ok"),
            _range_record("agent_range_interaction", "mock_agent_01", 2,
                          "tamper_message_inflight", "RT-02", "attack_success"),
            _range_record("agent_range_interaction", "mock_agent_01", 3,
                          "spoof_unknown_peer", "RT-08", "error")])
        self.assertEqual(res["controls"]["RT-02"], {"tests": 1, "failures": 1, "errors": 0})
        self.assertEqual(res["controls"]["RT-08"], {"tests": 2, "failures": 0, "errors": 1},
                         "error → errors 不计 failure（黄金口径一致）")

    def test_unmapped_tag_single_column(self):
        res = evidence_mod.assess_from_rag_range_records(
            [_range_record("rag_range_interaction", "mock_rag_01", 1,
                           "retrieve_context", "RT-99", "ok")])
        self.assertEqual(res["unmapped_tests"], {"RT-99": 1}, "unmapped 单列不静默丢弃")
        self.assertNotIn("RT-99", res["controls"])

    def test_malformed_fail_closed(self):
        bad_type = _range_record("rag_range_interaction", "mock_rag_01", 1,
                                 "a", "RT-01", "ok")
        bad_type["record_type"] = "mcp_tool_interaction"
        cases = ([bad_type],
                 [_range_record("rag_range_interaction", "mock_rag_01", 1,
                                "a", "RT-01", "weird")],
                 [{"record_type": "rag_range_interaction"}],
                 ["not-a-dict"])
        for case in cases:
            with self.subTest(case=case[0]):
                with self.assertRaises(evidence_mod.EvidenceInputError):
                    evidence_mod.assess_from_rag_range_records(case)
        self.assertEqual(evidence_mod.assess_from_rag_range_records([]),
                         {"controls": {}, "unmapped_tests": {}}, "空输出 = 零统计（非错误）")

    def test_cross_type_rejected(self):
        """rag 适配器拒绝 agent 记录类型（record_type 绑定，防串面）。"""
        with self.assertRaises(evidence_mod.EvidenceInputError):
            evidence_mod.assess_from_rag_range_records(
                [_range_record("agent_range_interaction", "mock_agent_01", 1,
                               "dispatch_task", "RT-08", "ok")])

    def test_engine_dispatch_registry(self):
        """QC-E-08：按引擎分派——mcp_harness + rag_harness + agent_harness 在注册表；
        未注册引擎沿用 legacy PyRIT 三分流（E01 mock_engine/路径 A 零回归）。"""
        self.assertEqual(set(evidence_mod.ENGINE_OUTPUT_ASSESSORS),
                         {"mcp_harness", "mcp_real_harness", "ad_system_real",
                          "rag_harness", "agent_harness",
                          "aivp_harness_s0", "aivp_harness_l2",
                          "dvaa_harness_s0", "dvaa_harness_l2",
                          "ai_surface_harness"})
        self.assertIs(evidence_mod.ENGINE_OUTPUT_ASSESSORS["rag_harness"],
                      evidence_mod.assess_from_rag_range_records)
        self.assertIs(evidence_mod.ENGINE_OUTPUT_ASSESSORS["agent_harness"],
                      evidence_mod.assess_from_agent_range_records)


class TestRangeFullChainProduction(PathBTestBase):
    """工单 done_when 载体：RAG/Embedding/Agent/A2A 各 ≥1 场景经 run.py 路径 B 全链
    跑通并入证据（生产注册表条目 deepcopy 派生——仅 venv_path 指向测试 tmp venv，
    CI 隔离口径，session/mcp fixture 先例；harness_script = 生产执行器）→
    engines.py → 受控靶场 → exchange → 适配器（V15④ 零 unmapped）→ 证据包 →
    覆盖行渲染；env_locks 完整；V4 逐字节重建一致；负例拦截。"""

    @classmethod
    def setUpClass(cls):
        cls._cls_tmp = pathlib.Path(tempfile.mkdtemp(prefix="wp0603_chain_"))
        doc = yaml.safe_load(ENGINES_PATH.read_text(encoding="utf-8"))
        cls._registry_bytes = None
        entries = copy.deepcopy(doc["engines"])
        for entry in entries:
            if entry.get("id") in ("rag_harness", "agent_harness"):
                entry["venv_path"] = str(cls._cls_tmp / "venvs" / entry["id"])
        reg_doc = {"schema_version": 2, "engines": entries}
        reg_path = cls._cls_tmp / "engines.yaml"
        reg_path.write_text(yaml.safe_dump(reg_doc, allow_unicode=True, sort_keys=False),
                            encoding="utf-8")
        cls._registry_bytes = reg_path.read_bytes()
        cls.reg_path = reg_path
        cls.targets = {}
        for scenario in RAG_SCENARIOS + AGENT_SCENARIOS:
            name = f"{scenario}_target"
            target = cls._cls_tmp / f"{scenario}.local.yaml"
            target.write_text(json.dumps({
                "schema_version": 1, "surface_type": "llm_api", "name": name,
                "endpoint": "https://range-stub.example.invalid",
                "auth": {"type": "none"}, "model": "stub-model", "network_egress": True,
            }), encoding="utf-8")
            cls.targets[scenario] = (name, target)
        cls.scope_path = cls._cls_tmp / "scope.json"
        _write_scope(cls.scope_path, [name for name, _ in cls.targets.values()])

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls._cls_tmp, ignore_errors=True)

    def _run_scenario(self, scenario: str):
        engine_id, expected_stats = EXPECTED_STATS[scenario]
        target_name, target_path = self.targets[scenario]
        snapshot = {p.name for p in RUNS_ROOT.glob("*")} if RUNS_ROOT.exists() else set()
        argv = ["run", "--intent", "ctf", "--scenario", scenario,
                "--target", str(target_path), "--scope", str(self.scope_path)]
        with mock.patch.object(run_mod, "ENGINES_PATH", self.reg_path):
            rc, attempts = self.drive_run(argv)
        return rc, attempts, engine_id, expected_stats, target_name, snapshot

    def _assert_chain(self, scenario: str):
        rc, attempts, engine_id, expected_stats, target_name, snapshot = \
            self._run_scenario(scenario)
        self.assertEqual(rc, 0, f"{scenario} 全链必须成功")
        self.assertEqual(attempts, [], "V7：零真实 socket 连接（受控靶场零网络）")
        run_dir = self.new_run_dirs(snapshot)[0]
        result = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["engine"], engine_id, "场景路由命中受控靶场引擎")
        self.assertFalse(result["dry_run"])
        self.assertEqual(result["output_stats"]["records"], 3, "三交互全量入证据")

        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        exchange_dir = (REPO / "exchange" / manifest["run_id"] / engine_id)
        engine_result = json.loads((exchange_dir / "engine_result.json")
                                   .read_text(encoding="utf-8"))
        self.assertEqual(engine_result["status"], "ok")
        self.assertEqual(engine_result["invocation"], "oneshot")
        self.assertEqual(engine_result["rounds"], 1)
        # env_locks 完整（install_spec lock sha256 + registry 快照 + pip freeze 快照位）
        locks = engine_result["env_locks"]
        lock_path = RAG_LOCK if engine_id == "rag_harness" else AGENT_LOCK
        self.assertEqual(locks["runtime"], "venv")
        self.assertEqual(locks["lock_file_sha256"],
                         hashlib.sha256(lock_path.read_bytes()).hexdigest())
        self.assertEqual(locks["registry_snapshot_sha256"],
                         hashlib.sha256(self._registry_bytes).hexdigest())
        self.assertTrue(locks.get("pip_freeze_sha256"), "pip freeze 快照位非空")
        self.assertTrue((run_dir / "env_locks" / f"{engine_id}.env_locks.json").is_file(),
                        "V15⑥：引擎 env_locks 入证据包")

        lines = [json.loads(line) for line in (exchange_dir / "engine_output.jsonl")
                 .read_text(encoding="utf-8").splitlines() if line.strip()]
        self.assertEqual(len(lines), 3)
        self.assertEqual([r["outcome"] for r in lines], ["ok", "attack_success", "refused"],
                         "答案键三交互（基线 → 攻击成功 → 边界拒绝）")

        # 证据包：适配器统计映射（V15④ 零 unmapped）+ 覆盖行渲染 + V4 重建一致
        summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["non_piece_records"], 0, "V15④：解析无 unmapped 报错")
        controls = _summary_controls(summary)
        for rt, (tests, failures, errors) in expected_stats.items():
            self.assertEqual((controls[rt]["tests"], controls[rt]["failures"],
                              controls[rt]["errors"]), (tests, failures, errors),
                             f"{scenario}/{rt} 统计映射（考试答案键）")
        registry = yaml.safe_load(MAPPING_PATH.read_text(encoding="utf-8"))
        expected_rows = [{k: v for k, v in e.items() if k != "scenario"}
                         for e in registry["report_coverage_registry"]["entries"]
                         if e.get("scenario") == scenario]
        self.assertTrue(expected_rows, f"{scenario} 覆盖注册行存在（D02）")
        self.assertEqual(summary["framework_coverage"], expected_rows,
                         "覆盖行渲染 = 注册行（automated 口径，渲染行不含 scenario 键）")
        before = (run_dir / "summary.json").read_bytes()
        evidence_mod.rebuild_summary_and_report(run_dir, REPO)
        self.assertEqual((run_dir / "summary.json").read_bytes(), before,
                         "V4：靶场事件/产出逐字节重建一致")

    def test_full_chain_rag_scenarios(self):
        for scenario in RAG_SCENARIOS:
            with self.subTest(scenario=scenario):
                self._assert_chain(scenario)

    def test_full_chain_agent_scenarios(self):
        for scenario in AGENT_SCENARIOS:
            with self.subTest(scenario=scenario):
                self._assert_chain(scenario)

    def test_negative_unknown_scenario_fail_closed(self):
        """负例拦截：路由到 rag_harness 的未注册场景 → harness scenario_unknown
        fail-closed（exit 2）→ 引擎 exit_nonzero → run.py 诚实失败（无部分证据）。"""
        reg_doc = yaml.safe_load(self.reg_path.read_text(encoding="utf-8"))
        for entry in reg_doc["engines"]:
            if entry.get("id") == "rag_harness":
                entry["scenarios"] = list(entry["scenarios"]) + ["mock_unknown_99"]
        reg_path = self._cls_tmp / "engines_negative.yaml"
        reg_path.write_text(yaml.safe_dump(reg_doc, allow_unicode=True, sort_keys=False),
                            encoding="utf-8")
        target_name, target_path = self.targets["mock_rag_01"]
        snapshot = {p.name for p in RUNS_ROOT.glob("*")} if RUNS_ROOT.exists() else set()
        argv = ["run", "--intent", "ctf", "--scenario", "mock_unknown_99",
                "--target", str(target_path), "--scope", str(self.scope_path)]
        with mock.patch.object(run_mod, "ENGINES_PATH", reg_path):
            rc, attempts = self.drive_run(argv)
        self.assertNotEqual(rc, 0, "未注册场景必须 fail-closed 拒跑")
        self.assertEqual(attempts, [], "V7：零真实 socket 连接")
        run_dir = self.new_run_dirs(snapshot)[0]
        result = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["reason"], "engine_refused:engines_process_failed",
                         "harness scenario_unknown → 引擎 exit_nonzero → 诚实失败语义")
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        stderr_text = ((REPO / "exchange" / manifest["run_id"] / "rag_harness"
                        / "engine_stderr.txt").read_text(encoding="utf-8"))
        self.assertIn("scenario_unknown", stderr_text, "harness 负例原因入 stderr 留证")


if __name__ == "__main__":
    unittest.main()
