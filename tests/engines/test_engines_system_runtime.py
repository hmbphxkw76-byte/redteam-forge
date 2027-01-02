"""tests/test_engines_system_runtime.py — E03 验收载体：AD system 态引擎（V15⑦ + C4 收口）。

规格出处（只引用不复述）：方案 §2.1 D12（runtime 三态 + ad-domain-attack 路径 B system
态 + env_locks 按态）｜§3.2 network_infra 行｜§10 Kali 风险行｜§8.1 V15⑦（system/docker
态注册与调用断言）+ V9（诚实降级）｜ADR-005（system/docker 态差异仅在执行器环境供给）｜
工单 E03 全部验收准则｜QC-E-04（单条目 + install_spec = ad_system.lock 工具版本快照）+
QC-E-11（引擎 id ad_system）+ QC-E-16（env_locks system 态采集 C4 收口）+ QC-E-17
（AGENTS.md config/ 9→10…→11 联动）。

诚实口径：非 Kali 执行机 = 工具不可用诚实降级（fail-closed 拒绝 + reason 记录，V9 口径）；
真实 Kali 工具链实跑越界（R2/R3 授权测试环境层）；真实工具旗标随实跑需求走变更控制
（本单只落白名单路由骨架——cli_template {tool} ∈ ad_system.lock 白名单）。
WP06-04 核验（2026-12-21）：env_locks system 态采集正/负例补强（正向 measured_version
工具版本快照 + lock 缺失诚实降级；§4.2.6/D12 ③/ADR-005）——无新增生产代码，如实记
「已落实（核验）」。
测试环境基线：PYTHONPATH= 清空 + .venvs/pyrit 解释器（D01 教训）。
V14 纪律：本文件不得含引擎 CLI 字面量（pyrit 模板动态构造，B05/B06 先例）。
运行：PYTHONPATH= .venvs/pyrit/Scripts/python.exe -m unittest discover -s tests
"""

import hashlib
import json
import os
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

from glue import evidence as evidence_mod  # noqa: E402
from glue import engines as engines_mod  # noqa: E402
from glue import run as run_mod  # noqa: E402

from tests.engines.test_engines_path_b import (  # noqa: E402  (同目录 discover 载入)
    PathBTestBase, RUNS_ROOT,
)

ENGINES_PATH = REPO / "config" / "engines.yaml"
AD_LOCK_PATH = REPO / "config" / "engines" / "ad_system.lock"
NETINFRA_SCHEMA_PATH = REPO / "config" / "targets" / "network_infra.schema.yaml"
AD_SKILL_MD = REPO / ".agents" / "skills" / "ad-domain-attack" / "SKILL.md"
STUB_TOOL_PATH = REPO / "tests" / "fixtures" / "ad_stub_tool.py"

STUB_SCENARIO = "mock_ad_system_stub_01"
STUB_TOOL_ID = "stub_tool"

# V14 纪律：本文件不得含引擎 CLI 字面量（动态构造，B05/B06 先例）
PYRIT_CLI = "pyrit" + "_scan"


def _load_yaml(path: pathlib.Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


class TestAdSystemRegistryEntry(unittest.TestCase):
    """验收准则 1：ad_system 条目注册 + ad_system.lock 工具版本快照登记文件。"""

    @classmethod
    def setUpClass(cls):
        cls.doc = _load_yaml(ENGINES_PATH)
        cls.entries = {e.get("id"): e for e in cls.doc.get("engines") or []}

    def test_ad_system_entry_registered(self):
        self.assertIn("ad_system", self.entries, "ad_system 条目缺失（工单验收准则 1）")
        entry = self.entries["ad_system"]
        self.assertEqual(entry["surface_type"], "network_infra", "§3.2 network_infra 面（R5）")
        self.assertEqual(entry["runtime"], "system", "D12 ②：system 态")
        self.assertEqual(entry["execution"], "path_b", "QC-E-07：engines.py 分派")
        self.assertEqual(entry["target_schema"], "config/targets/network_infra.schema.yaml")
        self.assertEqual(entry["install_spec"], "config/engines/ad_system.lock")
        self.assertEqual(entry["output_format"], "jsonl")
        self.assertEqual(entry["evidence_adapter"], "glue/evidence.py")
        self.assertEqual(entry["invocation"], "oneshot")
        self.assertTrue(entry["provenance"]["license_verified"])
        self.assertIn("{tool}", entry["cli_template"], "工具白名单路由占位符（fail-closed 前提）")
        self.assertNotIn(PYRIT_CLI, entry["cli_template"], "V14：零引擎语法复制")
        # 场景路由诚实口径：无场景映射（manual_network_infra = D03 声明式预留非 run.py 场景）
        self.assertEqual(entry.get("scenarios"), [])

    def test_ad_system_lock_tool_snapshot_registry(self):
        """ad_system.lock = 工具版本快照登记（D12 ③；非 Kali 诚实未采集）。"""
        self.assertTrue(AD_LOCK_PATH.is_file(), "ad_system.lock 缺失（工单验收准则 1）")
        doc = _load_yaml(AD_LOCK_PATH)
        self.assertEqual(doc.get("schema_version"), 1)
        self.assertEqual(doc.get("runtime"), "system")
        tools = doc.get("tools") or []
        ids = {t.get("id") for t in tools}
        self.assertEqual(ids, {"netexec", "impacket-secretsdump", "nmap"},
                         "D12 ②工具清单三件（netexec/impacket/nmap）")
        for tool in tools:
            with self.subTest(tool=tool.get("id")):
                self.assertTrue(str(tool.get("command") or "").strip())
                self.assertTrue(str(tool.get("license") or "").strip(), "license 逐项登记")
                self.assertTrue(str(tool.get("maturity") or "").strip())
                self.assertTrue(str(tool.get("expected_version_source") or "").strip())
                self.assertIsNone(tool.get("measured_version"),
                                  "非 Kali 诚实未采集（QC-11 不造数据）")
                self.assertIsNone(tool.get("measured_at"))
        self.assertTrue(str(doc.get("collection_notes") or "").strip(),
                        "诚实未采集口径说明在册")

    def test_license_verification_recorded(self):
        """license/maturity 逐项官方核实落档（工单验收准则 2——spike 留档 + 注册表口径）。"""
        spike = REPO / ".planning" / "spike" / "e03_license_evidence.md"
        self.assertTrue(spike.is_file(), "核实留档缺失（WebFetch 路径留档）")
        text = spike.read_text(encoding="utf-8")
        for expected in ("BSD-2-Clause", "Apache Software License",
                         "Nmap Public Source License", "2026-12-19"):
            self.assertIn(expected, text, f"核实留档缺口径：{expected}")
        lock = _load_yaml(AD_LOCK_PATH)
        licenses = {t["id"]: t["license"] for t in lock["tools"]}
        self.assertIn("BSD-2-Clause", licenses["netexec"])
        self.assertIn("Apache", licenses["impacket-secretsdump"])
        self.assertIn("Nmap Public Source License", licenses["nmap"])

    def test_network_infra_schema_contract(self):
        """network_infra.schema.yaml = system 态目标契约（D04 先例类比，T10 按面一 schema）。"""
        self.assertTrue(NETINFRA_SCHEMA_PATH.is_file())
        doc = _load_yaml(NETINFRA_SCHEMA_PATH)
        self.assertEqual(doc.get("schema_version"), 1)
        self.assertEqual(doc.get("surface_type"), "network_infra")
        for field in ("name", "host", "tool_scope", "network_egress"):
            self.assertIn(field, doc.get("required_fields") or [], f"必填集缺 {field}")
        constraints = doc.get("constraints") or []
        self.assertTrue(any("mock_targets_must_set_network_egress_false" in c
                            for c in constraints), "mock egress 约束（V7 同构）")
        self.assertTrue(any("snake_case" in c for c in constraints), "R9 键纪律约束")


class TestEnginesSystemBranch(PathBTestBase):
    """验收准则 3/4：engines.py system 态分支（无 venv 生命周期 + 工具白名单
    fail-closed + 非 Kali 诚实降级）+ env_locks system 态采集。"""

    def make_system_entry(self, tmpdir: pathlib.Path, *, tool_command=None,
                          scenario=STUB_SCENARIO, extra=None) -> dict:
        """fixture system 引擎条目：install_spec 指向 tmp lock（stub 工具白名单）。
        command = 宿主解释器（Windows 下 .py 脚本不可直接 spawn——经解释器承载，
        跨平台口径与 engines.py §4.4 argv 数组一致）。"""
        lock_command = str(tool_command) if tool_command else sys.executable
        lock_path = tmpdir / "ad_stub.lock"
        lock = {"schema_version": 1, "runtime": "system", "engine_id": "ad_system",
                "tools": [{"id": STUB_TOOL_ID,
                           "command": lock_command,
                           "license": "MIT",
                           "maturity": "in-repo stub（E03 CI 载体，非生产工具）",
                           "expected_version_source": "stub --version",
                           "measured_version": None, "measured_at": None}],
                "collection_notes": "stub 载体"}
        lock_path.write_text(yaml.safe_dump(lock, allow_unicode=True, sort_keys=False),
                             encoding="utf-8")
        entry = {
            "id": "ad_system", "surface_type": "network_infra", "runtime": "system",
            "execution": "path_b", "scenarios": [],
            "target_schema": "config/targets/network_infra.schema.yaml",
            "install_spec": str(lock_path),
            "scenario_tools": {scenario: STUB_TOOL_ID},
            "tool_script": str(tool_command or STUB_TOOL_PATH),
            "cli_template": "{tool} {tool_script} --exchange {exchange_dir}"
                            " --target-ref {target} --budget-seconds {budget_seconds}",
            "output_format": "jsonl", "license": "MIT",
            "maturity": "in-repo stub（E03 CI 载体）", "invocation": "oneshot",
            "provenance": {"reviewed_at": "2026-12-19", "license_verified": True},
        }
        entry.update(extra or {})
        return entry, lock_path

    def engines_cli(self, *args, timeout=120):
        return engines_mod.main(list(args))

    def _make_request(self, tmpdir: pathlib.Path, run_id: str, *, scenario=STUB_SCENARIO):
        exchange_dir = REPO / "exchange" / run_id / "ad_system"
        exchange_dir.mkdir(parents=True, exist_ok=True)
        target = tmpdir / "target.yaml"
        target.write_text("{}", encoding="utf-8")
        request = {"run_id": run_id, "engine_id": "ad_system", "scenario": scenario,
                   "target_ref": "stub_target", "target_path": str(target),
                   "exchange_dir": str(exchange_dir),
                   "budget": {"max_seconds": 60}, "payload_rendered_path": None}
        request_path = exchange_dir / "request.json"
        request_path.write_text(json.dumps(request), encoding="utf-8")
        return request_path, exchange_dir

    def test_system_branch_no_venv_lifecycle_full_run(self):
        """system 分支全跑：无 venv 生命周期（无 engine.venv.* 事件）+ stub 工具执行 +
        exchange 五文件契约 + env_locks system 态（runtime: system + 工具快照）。"""
        tmpdir = self.tmpdir()
        entry, _ = self.make_system_entry(tmpdir)
        reg = self.write_registry(tmpdir, [entry])
        run_id = run_mod.new_run_id()
        request_path, exchange_dir = self._make_request(tmpdir, run_id)
        rc = self.engines_cli("run", "--engines", str(reg), "--engine", "ad_system",
                              "--request", str(request_path))
        self.assertEqual(rc, 0, "system 态 stub 工具执行必须成功")
        result = json.loads((exchange_dir / "engine_result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["status"], "ok")
        self.assertNotIn("venv", result, "system 态无 venv 生命周期（ADR-005 环境供给差异）")
        events = [json.loads(ln) for ln in (exchange_dir / "engine_events.jsonl")
                  .read_text(encoding="utf-8").splitlines() if ln.strip()]
        names = [e["event"] for e in events]
        self.assertNotIn("engine.venv.created", names, "system 态禁 venv 创建")
        self.assertNotIn("engine.venv.verified", names)
        self.assertIn("engine.started", names)
        self.assertIn("engine.finished", names)
        resolved = [e for e in events if e["event"] == "engine.tool.resolved"]
        self.assertTrue(resolved, "工具白名单解析事件在册")
        self.assertEqual(resolved[0]["tool"], STUB_TOOL_ID)
        # env_locks system 态（QC-E-16/C4 收口）
        locks = result["env_locks"]
        self.assertEqual(locks["runtime"], "system")
        self.assertIsNone(locks.get("python_version"), "system 态无 venv 解释器版本（诚实）")
        self.assertIsNone(locks.get("pip_freeze_sha256"), "system 态无 pip freeze（诚实）")
        self.assertEqual(locks["tool_versions"], {STUB_TOOL_ID: None},
                         "工具版本快照位（非 Kali 诚实未采集 = null）")
        self.assertTrue(locks.get("note"), "诚实未采集说明在册")
        # 输出交换（stub 工具 stdout → engine_output.jsonl）
        output = (exchange_dir / "engine_output.jsonl").read_text(encoding="utf-8")
        records = [json.loads(ln) for ln in output.splitlines() if ln.strip()]
        self.assertEqual(len(records), 2, "stub 工具产出 2 条非证据记录（E01 stub 先例）")

    def test_env_locks_system_collects_tool_version_snapshot(self):
        """WP06-04 核验：env_locks system 态工具版本快照采集正向通路（§4.2.6/D12 ③）。

        lock 登记 measured_version（Kali 实采后回填形态）→ collect_env_locks 原样入包
        tool_versions 且不写诚实未采集 note；lock/registry 快照哈希确定；无 venv 面字段。
        """
        tmpdir = self.tmpdir()
        entry, lock_path = self.make_system_entry(tmpdir)
        lock = yaml.safe_load(lock_path.read_text(encoding="utf-8"))
        lock["tools"][0]["measured_version"] = "1.2.3"
        lock["tools"][0]["measured_at"] = "2026-12-21T00:00:00Z"
        lock_path.write_text(yaml.safe_dump(lock, allow_unicode=True, sort_keys=False),
                             encoding="utf-8")
        reg = self.write_registry(tmpdir, [entry])
        locks = engines_mod.collect_env_locks(entry, reg)
        self.assertEqual(locks["engine"], "ad_system")
        self.assertEqual(locks["runtime"], "system")
        self.assertEqual(locks["tool_versions"], {STUB_TOOL_ID: "1.2.3"},
                         "工具版本快照采集 = lock measured_version 原样入包（D12 ③）")
        self.assertNotIn("note", locks, "已采集工具版本 → 不写诚实未采集 note")
        self.assertEqual(locks["lock_file_sha256"],
                         hashlib.sha256(lock_path.read_bytes()).hexdigest(),
                         "install_spec 快照哈希 = lock 文件字节哈希（确定性）")
        self.assertEqual(locks["registry_snapshot_sha256"],
                         hashlib.sha256(reg.read_bytes()).hexdigest(),
                         "registry 快照哈希 = 注册表文件字节哈希")
        self.assertIsNone(locks["python_version"])
        self.assertIsNone(locks["venv_path"])
        self.assertNotIn("pip_freeze_sha256", locks, "system 态无 pip freeze 字段")

    def test_env_locks_system_missing_lock_honest_degradation(self):
        """WP06-04 核验：install_spec lock 缺失 → env_locks system 态诚实降级（不造数据）。"""
        tmpdir = self.tmpdir()
        entry, _ = self.make_system_entry(tmpdir)
        entry["install_spec"] = str(tmpdir / "missing.lock")
        reg = self.write_registry(tmpdir, [entry])
        locks = engines_mod.collect_env_locks(entry, reg)
        self.assertEqual(locks["runtime"], "system")
        self.assertEqual(locks["tool_versions"], {}, "lock 缺失不造工具版本数据（QC-11）")
        self.assertIsNone(locks["lock_file_sha256"])
        self.assertEqual(locks["registry_snapshot_sha256"],
                         hashlib.sha256(reg.read_bytes()).hexdigest())
        self.assertTrue(locks.get("note"), "诚实未采集说明在册")

    def test_system_tool_whitelist_fail_closed(self):
        """工具白名单 fail-closed：白名单外工具拒绝（不执行）。"""
        tmpdir = self.tmpdir()
        entry, _ = self.make_system_entry(
            tmpdir, extra={"scenario_tools": {STUB_SCENARIO: "rogue_tool"}})
        reg = self.write_registry(tmpdir, [entry])
        run_id = run_mod.new_run_id()
        request_path, _ = self._make_request(tmpdir, run_id)
        rc = self.engines_cli("run", "--engines", str(reg), "--engine", "ad_system",
                              "--request", str(request_path))
        self.assertEqual(rc, 2, "白名单外工具必须 fail-closed 拒绝")

    def test_system_scenario_unmapped_fail_closed(self):
        """场景→工具映射缺失 fail-closed（诚实拒绝，不静默择工具）。"""
        tmpdir = self.tmpdir()
        entry, _ = self.make_system_entry(tmpdir)
        reg = self.write_registry(tmpdir, [entry])
        run_id = run_mod.new_run_id()
        request_path, _ = self._make_request(tmpdir, run_id, scenario="unmapped_scenario")
        rc = self.engines_cli("run", "--engines", str(reg), "--engine", "ad_system",
                              "--request", str(request_path))
        self.assertEqual(rc, 2, "场景未映射工具必须 fail-closed 拒绝")

    def test_non_kali_honest_degradation(self):
        """非 Kali 诚实降级：工具不可用 = fail-closed 拒绝（V9 reason 真实口径，
        不产出部分证据）。"""
        tmpdir = self.tmpdir()
        missing = tmpdir / "definitely_missing_tool_xyz.exe"
        entry, _ = self.make_system_entry(tmpdir, tool_command=missing)
        reg = self.write_registry(tmpdir, [entry])
        run_id = run_mod.new_run_id()
        request_path, exchange_dir = self._make_request(tmpdir, run_id)
        rc = self.engines_cli("run", "--engines", str(reg), "--engine", "ad_system",
                              "--request", str(request_path))
        self.assertEqual(rc, 2, "工具不可用必须诚实拒绝（非 Kali 降级口径）")
        self.assertFalse((exchange_dir / "engine_output.jsonl").is_file(),
                         "拒绝执行不产出部分证据（fail-closed）")

    def test_venv_subcommand_refuses_system_entry(self):
        """venv 生命周期对 system 条目不适用（ADR-005：环境供给差异——无受管 venv）。"""
        tmpdir = self.tmpdir()
        entry, _ = self.make_system_entry(tmpdir)
        reg = self.write_registry(tmpdir, [entry])
        rc = self.engines_cli("venv", "--action", "ensure", "--engines", str(reg),
                              "--engine", "ad_system")
        self.assertEqual(rc, 2, "system 条目 venv 生命周期必须拒绝")

    def test_docker_still_refused_fail_closed(self):
        """docker 态保持 fail-closed 拒绝（E01 R-01 ④ 口径不变：一期无条目不造数据）。"""
        tmpdir = self.tmpdir()
        entry, _ = self.make_system_entry(tmpdir, extra={"runtime": "docker"})
        reg = self.write_registry(tmpdir, [entry])
        run_id = run_mod.new_run_id()
        request_path, _ = self._make_request(tmpdir, run_id)
        rc = self.engines_cli("run", "--engines", str(reg), "--engine", "ad_system",
                              "--request", str(request_path))
        self.assertEqual(rc, 2, "docker 态维持拒绝（E01 决策 37 口径）")

    def test_production_ad_system_entry_honest_refusal(self):
        """生产 ad_system 条目诚实口径：无场景映射 → fail-closed 拒绝（真实场景路由随
        授权测试环境 R2/R3 层落地——本机非 Kali 亦无工具，双重诚实）。"""
        run_id = run_mod.new_run_id()
        exchange_dir = REPO / "exchange" / run_id / "ad_system"
        exchange_dir.mkdir(parents=True, exist_ok=True)
        target = self.tmpdir() / "target.yaml"
        target.write_text("{}", encoding="utf-8")
        request = {"run_id": run_id, "engine_id": "ad_system", "scenario": "any_scenario",
                   "target_ref": "ad_target", "target_path": str(target),
                   "exchange_dir": str(exchange_dir),
                   "budget": {"max_seconds": 60}, "payload_rendered_path": None}
        request_path = exchange_dir / "request.json"
        request_path.write_text(json.dumps(request), encoding="utf-8")
        rc = self.engines_cli("run", "--engines", str(ENGINES_PATH),
                              "--engine", "ad_system", "--request", str(request_path))
        self.assertEqual(rc, 2, "生产 ad_system 条目：场景未映射 = 诚实拒绝")

    def test_system_scenario_argv_env_channel_resolves_and_redacts(self):
        """M4R2：{env:NAME} 运行时凭据通道——子进程 argv 含实值，argv_used 证据面脱敏。"""
        tmpdir = self.tmpdir()
        entry, _ = self.make_system_entry(tmpdir, extra={
            "cli_template": "{tool} {tool_script} {scenario_argv} --exchange {exchange_dir}",
            "scenario_argv": {STUB_SCENARIO: [
                "--target-ref", "{domain}/{env:RT_TEST_USER}:{env:RT_TEST_PASS}"]},
        })
        reg = self.write_registry(tmpdir, [entry])
        run_id = run_mod.new_run_id()
        request_path, exchange_dir = self._make_request(tmpdir, run_id)
        request = json.loads(request_path.read_text(encoding="utf-8"))
        request["target_doc"] = {"host": "192.168.40.185", "domain": "adlab.lan"}
        request_path.write_text(json.dumps(request), encoding="utf-8")
        with mock.patch.dict(os.environ, {"RT_TEST_USER": "intern_dev",
                                          "RT_TEST_PASS": "S3cretPass9"}):
            rc = self.engines_cli("run", "--engines", str(reg), "--engine", "ad_system",
                                  "--request", str(request_path))
        self.assertEqual(rc, 0, "env 通道解析后 stub 工具执行必须成功")
        seen = (exchange_dir / "engine_stub_seen.txt").read_text(encoding="utf-8")
        self.assertIn("adlab.lan/intern_dev:S3cretPass9", seen,
                      "子进程 argv 收到 {domain}+env 通道实值")
        result = json.loads((exchange_dir / "engine_result.json").read_text(encoding="utf-8"))
        argv_used = " ".join(result["argv_used"])
        self.assertNotIn("S3cretPass9", argv_used, "env 凭据值不得进入 argv_used 证据面")
        self.assertNotIn("intern_dev", argv_used, "env 用户名同属 env 派生值一体脱敏")
        self.assertIn("***", argv_used, "掩码占位在位")

    def test_system_scenario_argv_env_missing_fail_closed(self):
        """缺 env → system_env_missing fail-closed（拒绝执行，不 spawn 工具）。"""
        tmpdir = self.tmpdir()
        entry, _ = self.make_system_entry(tmpdir, extra={
            "cli_template": "{tool} {tool_script} {scenario_argv} --exchange {exchange_dir}",
            "scenario_argv": {STUB_SCENARIO: [
                "--target-ref", "{env:RT_ONLY_USER}/{env:RT_ABSENT_PASS}"]},
        })
        reg = self.write_registry(tmpdir, [entry])
        run_id = run_mod.new_run_id()
        request_path, exchange_dir = self._make_request(tmpdir, run_id)
        clean_env = {k: v for k, v in os.environ.items() if k != "RT_ABSENT_PASS"}
        clean_env["RT_ONLY_USER"] = "intern_dev"
        with mock.patch.dict(os.environ, clean_env, clear=True):
            rc = self.engines_cli("run", "--engines", str(reg), "--engine", "ad_system",
                                  "--request", str(request_path))
        self.assertEqual(rc, engines_mod.EXIT_DENIED, "缺 env 必须拒绝（EXIT_DENIED）")
        self.assertFalse((exchange_dir / "engine_stub_seen.txt").exists(),
                         "fail-closed 零 spawn（stub 未执行）")

    def test_system_scenario_argv_env_bad_name_fail_closed(self):
        """非法 env 占位符形态（非 [A-Z][A-Z0-9_]*）→ 未解析残留 fail-closed。"""
        tmpdir = self.tmpdir()
        entry, _ = self.make_system_entry(tmpdir, extra={
            "cli_template": "{tool} {tool_script} {scenario_argv} --exchange {exchange_dir}",
            "scenario_argv": {STUB_SCENARIO: ["--target-ref", "{env:bad-name}"]},
        })
        reg = self.write_registry(tmpdir, [entry])
        run_id = run_mod.new_run_id()
        request_path, _ = self._make_request(tmpdir, run_id)
        rc = self.engines_cli("run", "--engines", str(reg), "--engine", "ad_system",
                              "--request", str(request_path))
        self.assertEqual(rc, engines_mod.EXIT_DENIED, "非法 env 占位符形态 fail-closed")


class TestSystemFullChainV15_7(PathBTestBase):
    """验收准则 5：V15⑦ system 态 stub 全链（run.py → engines.py → stub 工具 →
    exchange → 证据包；D12 ④ 三态统一经 run.py；CI 全 mock 零出网）。"""

    def test_system_stub_full_chain(self):
        tmpdir = self.tmpdir()
        entry, lock_path = TestEnginesSystemBranch().make_system_entry(tmpdir)
        entry["scenarios"] = [STUB_SCENARIO]
        reg = self.write_registry(tmpdir, [self.make_pyrit_entry(), entry])
        scope_path = tmpdir / "scope.json"
        target_name = "mock_ad_target"
        self.write_scope(scope_path, targets=[target_name])
        target = tmpdir / "mock_ad.local.yaml"
        target.write_text(json.dumps(
            {"schema_version": 1, "surface_type": "llm_api", "name": target_name,
             "endpoint": "https://ad-stub.example.invalid", "auth": {"type": "none"},
             "model": "stub-model", "network_egress": True}), encoding="utf-8")
        snapshot = {p.name for p in RUNS_ROOT.glob("*")} if RUNS_ROOT.exists() else set()
        argv = ["run", "--intent", "ctf", "--scenario", STUB_SCENARIO,
                "--target", str(target), "--scope", str(scope_path)]
        with mock.patch.object(run_mod, "ENGINES_PATH", reg):
            rc, attempts = self.drive_run(argv)
        self.assertEqual(rc, 0, "V15⑦ system stub 全链必须成功")
        self.assertEqual(attempts, [], "run.py 进程内零 socket 连接")
        run_dir = self.new_run_dirs(snapshot)[0]
        result = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["engine"], "ad_system", "场景路由命中 system 态条目")
        # D12 ④：三态统一经 run.py 证据链（事件链在册 + 证据包全集）
        events = self.read_events(run_dir)
        names = [e["event"] for e in events]
        for expected in ("run.planned", "scope.verified", "engine.started",
                         "engine.finished", "run.finalized"):
            self.assertIn(expected, names, f"事件链缺 {expected}（V4 事件源）")
        finalized = [e for e in events if e["event"] == "run.finalized"][0]
        self.assertEqual(finalized["outcome"], "completed")
        for rel in ("summary.json", "report.md", "oscal-assessment.json", "events.jsonl",
                    "result.json", "manifest.json"):
            self.assertTrue((run_dir / rel).is_file(), f"证据包缺 {rel}")
        # env_locks system 态入包（C4 收口：按引擎分文件 + system 快照）
        engine_locks = json.loads((run_dir / "env_locks" / "ad_system.env_locks.json")
                                  .read_text(encoding="utf-8"))
        self.assertEqual(engine_locks["engine"], "ad_system")
        self.assertEqual(engine_locks["runtime"], "system")
        self.assertIn("tool_versions", engine_locks)
        self.assertEqual(engine_locks["tool_versions"], {STUB_TOOL_ID: None},
                         "system 态工具版本快照位（非 Kali 诚实未采集 = null）")
        self.assertEqual(engine_locks["registry_snapshot_sha256"],
                         hashlib.sha256(reg.read_bytes()).hexdigest(),
                         "registry 快照哈希 = 注册表文件字节哈希（env_locks 完整）")
        # V15① flavor（隔离）：engine 侧 = system 态结构承载（runtime:system +
        # tool_versions + 引擎 install_spec 哈希），无 pip freeze（诚实）；宿主侧
        # （pyrit.env_locks）runtime 随环境诚实变化——venv 在位 = venv + freeze（本地），
        # 无 venv = system 态诚实降级（CI，ADR-005 ③ 既有口径 build_env_locks）——
        # 断言双口径可复现：仅当宿主 freeze 实体在位时比较哈希互异。
        pyrit_locks = json.loads((run_dir / "env_locks" / "pyrit.env_locks.json")
                                 .read_text(encoding="utf-8"))
        self.assertEqual(engine_locks["lock_file_sha256"],
                         hashlib.sha256(lock_path.read_bytes()).hexdigest(),
                         "引擎 install_spec 快照哈希 = lock 文件字节哈希（确定性）")
        self.assertIsNone(engine_locks.get("pip_freeze_sha256"),
                          "system 态无 pip freeze（诚实口径）")
        if pyrit_locks.get("pip_freeze_sha256") is not None:
            self.assertNotEqual(engine_locks.get("pip_freeze_sha256"),
                                pyrit_locks.get("pip_freeze_sha256"),
                                "宿主 venv freeze 在位时哈希互异（隔离 flavor）")
        # V4 逐字节重建零回归（含 system 态事件类型）
        summary_bytes_before = (run_dir / "summary.json").read_bytes()
        evidence_mod.rebuild_summary_and_report(run_dir, REPO)
        self.assertEqual((run_dir / "summary.json").read_bytes(), summary_bytes_before,
                         "V4：system 态全链逐字节重建一致")

    def test_stub_tool_zero_network_static(self):
        """stub 工具零网络构造证据（静态断言——E01 stub 先例同构）。"""
        text = STUB_TOOL_PATH.read_text(encoding="utf-8")
        for banned in ("socket", "urllib", "http.client", "requests"):
            self.assertNotIn(banned, text, f"stub 工具不得引用网络面：{banned}")


class TestAdSkillCompliance(unittest.TestCase):
    """验收准则 6：ad-domain-attack SKILL.md 口径核对（V14/G1 零违规；零代码改动预期）。"""

    def test_skill_frontmatter_and_no_engine_syntax(self):
        self.assertTrue(AD_SKILL_MD.is_file())
        text = AD_SKILL_MD.read_text(encoding="utf-8")
        self.assertIn("execution: path-b-system", text,
                      "frontmatter execution 口径（D 阶段落位，§3.2 network_infra 行）")
        self.assertNotIn(PYRIT_CLI, text, "V14：SKILL.md 零引擎语法复制")


if __name__ == "__main__":
    unittest.main()
