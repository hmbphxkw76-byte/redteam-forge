"""tests/test_ad_system_real.py — R2-E-1 真实 Kali/AD 环境 ad_system 路径 B 载体。

规格出处（只引用不复述）：R2-E-1「ad_system 真实 Kali/AD 环境实跑（V15⑦ 真实半边）」——
经 glue/run.py 唯一入口 + 签名 scope（fail-closed）驱动 system 态引擎真实实跑，引擎
真实执行产出证据（四态判定 + 事件链完整）；D12 ③ ad_system.lock 工具版本快照（非 Kali
诚实未采集、Kali 实采回填）；方案 §4.4 argv 数组 + V14 配置单源（场景旗标声明在
engines.yaml scenario_argv，零 shell 拼接）；QC-E-08/V15④ 专属证据适配器（system 工具
原始文本 ≠ PyRIT piece 记录，controls 保持 NOT TESTED 诚实口径、零 unmapped）。
范围纪律：本载体只验证生产面注册/目标校验/参数展开/负例/CI 安全 stub 全链；真实 Kali
192.168.18.19 ↔ 授权 AD 域控 192.168.40.185 实弹验证属证据报告（spike/r2_de_mcp/）。
"""

import copy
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

from glue import engines as engines_mod  # noqa: E402
from glue import evidence as evidence_mod  # noqa: E402
from glue import run as run_mod  # noqa: E402

from tests.engines.test_engines_path_b import PathBTestBase, RUNS_ROOT  # noqa: E402

ENGINES = REPO / "config" / "engines.yaml"
CATALOG = REPO / "config" / "scenarios" / "catalog.yaml"
MAPPING = REPO / "rules" / "framework-mapping.yaml"
VERIFIERS = REPO / "config" / "orchestration" / "verifiers.yaml"
LOCK = REPO / "config" / "engines" / "ad_system_real.lock"
STUB = REPO / "tests" / "fixtures" / "ad_system_real_stub.py"

ENGINE_ID = "ad_system_real"
SCENARIOS = ("real_ad_dc_recon_nmap", "real_ad_dc_smb_netexec",
             "real_ad_nullauth_ldap_rootdse", "real_ad_nullauth_enum_deep",
             "real_ad_nullauth_rpc_enum", "real_ad_svc_kerberoast",
             "real_ad_svc_auth_validate")
CARD_FIELDS = (
    "scenario_id", "component", "capability", "surface_type", "skill", "engine_id",
    "target_schema", "framework_items", "verifier_ids", "expected_signal",
    "evidence_requirements", "entry_probe", "prerequisites", "success_signals",
    "near_miss_signals", "fallback_scenario_ids", "chain_from_components",
    "detection_triggers", "opsec_profile", "session_requirement",
    "known_failure_signatures", "proof_type", "objective_hint", "cost_profile",
    "risk_tier", "provenance",
)


def load(path: pathlib.Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _valid_network_target(**overrides):
    doc = {
        "schema_version": 1,
        "target_id": "adlab_dc01",
        "name": "adlab_dc01_real",
        "surface_type": "network_infra",
        "network_egress": True,
        "host": "192.168.40.185",
        "domain": "adlab.lan",
        "tool_scope": {"mode": "allowlist", "tools": ["nmap", "netexec",
                                                    "impacket-secretsdump",
                                                    "impacket-GetUserSPNs",
                                                    "smbclient", "rpcclient",
                                                    "ldapsearch"]},
        "exchange": {"timeout_s": 60},
    }
    doc.update(overrides)
    return doc


class TestAdSystemRealRegistry(unittest.TestCase):
    """真实 system 态引擎条目与 ad_system_real.lock 实采快照。"""

    @classmethod
    def setUpClass(cls):
        cls.doc = load(ENGINES)
        cls.entries = {e["id"]: e for e in cls.doc["engines"]}

    def test_entry_registered(self):
        self.assertIn(ENGINE_ID, self.entries)
        e = self.entries[ENGINE_ID]
        self.assertEqual(e["surface_type"], "network_infra")
        self.assertEqual(e["runtime"], "system")
        self.assertEqual(e["execution"], "path_b")
        self.assertEqual(e["scenarios"], list(SCENARIOS))
        self.assertEqual(e["target_schema"], "config/targets/network_infra.schema.yaml")
        self.assertEqual(e["install_spec"], "config/engines/ad_system_real.lock")
        self.assertEqual(e["output_format"], "jsonl")
        self.assertEqual(e["evidence_adapter"], "glue/evidence.py")
        self.assertEqual(e["invocation"], "oneshot")
        self.assertTrue(e["provenance"]["license_verified"])
        self.assertIn("{tool}", e["cli_template"])
        self.assertIn("{scenario_argv}", e["cli_template"])
        self.assertNotIn("pyrit" + "_scan", e["cli_template"])

    def test_scenario_tool_and_argv_bindings(self):
        e = self.entries[ENGINE_ID]
        tools = e["scenario_tools"]
        argv = e["scenario_argv"]
        self.assertEqual(set(tools), set(SCENARIOS))
        self.assertEqual(set(argv), set(SCENARIOS))
        for s in SCENARIOS:
            self.assertIsInstance(tools[s], str)
            self.assertIsInstance(argv[s], list)
            self.assertTrue(argv[s])
            self.assertTrue(all(isinstance(a, str) and a.strip() for a in argv[s]))
            for a in argv[s]:
                self.assertNotIn("\n", a)
                self.assertNotIn("\0", a)
        self.assertEqual(tools["real_ad_dc_recon_nmap"], "nmap")
        self.assertEqual(tools["real_ad_dc_smb_netexec"], "netexec")
        self.assertEqual(tools["real_ad_nullauth_ldap_rootdse"], "ldapsearch")
        self.assertEqual(tools["real_ad_nullauth_enum_deep"], "netexec")
        self.assertEqual(tools["real_ad_nullauth_rpc_enum"], "rpcclient")
        self.assertEqual(tools["real_ad_svc_kerberoast"], "impacket-GetUserSPNs")
        self.assertEqual(tools["real_ad_svc_auth_validate"], "smbclient")
        self.assertIn("{host}", argv["real_ad_dc_recon_nmap"])
        for s in SCENARIOS:
            self.assertTrue(any("{host}" in a or "{domain}" in a for a in argv[s]),
                            f"{s} argv 须引用目标文档占位符")
        # M4 链纪律：凭据零字面量（kerberoast 走 {env:...} 运行时通道 · validate 走 ops authfile）
        kerb = argv["real_ad_svc_kerberoast"]
        self.assertIn("{env:RT_AD_USER}", " ".join(kerb), "kerberoast 凭据走环境变量通道")
        self.assertIn("{env:RT_AD_PASS}", " ".join(kerb))
        self.assertNotIn("svc_report", " ".join(kerb))
        self.assertNotIn("intern_dev", " ".join(kerb))
        validate_argv = argv["real_ad_svc_auth_validate"]
        self.assertIn("-A", validate_argv, "validate 须 authfile 通道（凭据文件 ops 供给）")

    def test_lock_measured_versions_from_kali(self):
        self.assertTrue(LOCK.is_file())
        doc = load(LOCK)
        self.assertEqual(doc["schema_version"], 1)
        self.assertEqual(doc["runtime"], "system")
        self.assertEqual(doc["engine_id"], ENGINE_ID)
        ids = {t["id"] for t in doc["tools"]}
        self.assertEqual(ids, {"netexec", "impacket-secretsdump", "nmap",
                               "impacket-GetUserSPNs", "smbclient", "rpcclient",
                               "ldapsearch"})
        for t in doc["tools"]:
            self.assertTrue(str(t.get("measured_version") or "").strip(),
                            f"{t['id']} 须有 Kali 实采版本（不造数据）")
            self.assertTrue(str(t.get("measured_at") or "").strip())
            self.assertTrue(str(t.get("license") or "").strip())
            self.assertTrue(str(t.get("command") or "").strip())
        self.assertTrue(str(doc.get("collection_notes") or "").strip())

    def test_original_ad_system_skeleton_unchanged(self):
        e = self.entries["ad_system"]
        self.assertEqual(e.get("scenarios"), [])
        self.assertEqual(e.get("cli_template"), "{tool}")
        self.assertNotIn("scenario_argv", e)

    def test_scenario_routing_exact_and_unique(self):
        routes = {}
        for e in self.doc["engines"]:
            for s in e.get("scenarios") or []:
                routes.setdefault(s, []).append(e["id"])
        for s in SCENARIOS:
            self.assertEqual(routes.get(s), [ENGINE_ID])


class TestValidateNetworkInfraTarget(unittest.TestCase):
    """run.py validate_target 的 network_infra 分支（D04 类比 + egress fail-closed）。"""

    def test_valid_target(self):
        self.assertEqual(run_mod.validate_target(_valid_network_target(), "ctf"),
                         "adlab_dc01")

    def test_name_only_target(self):
        doc = _valid_network_target()
        doc.pop("target_id")
        self.assertEqual(run_mod.validate_target(doc, "ctf"), "adlab_dc01_real")

    def test_invalid_cases_fail_closed(self):
        cases = {}
        d = _valid_network_target(); d.pop("host"); cases["missing_host"] = d
        d = _valid_network_target(); d.pop("tool_scope"); cases["missing_tool_scope"] = d
        d = _valid_network_target(); d.pop("name"); cases["missing_name"] = d
        cases["egress_false"] = _valid_network_target(network_egress=False)
        cases["public_host"] = _valid_network_target(host="8.8.8.8")
        cases["url_scheme_host"] = _valid_network_target(host="https://adlab.lan")
        cases["bad_mode"] = _valid_network_target(
            tool_scope={"mode": "everything", "tools": ["nmap"]})
        cases["empty_tools"] = _valid_network_target(
            tool_scope={"mode": "allowlist", "tools": []})
        cases["dup_tools"] = _valid_network_target(
            tool_scope={"mode": "allowlist", "tools": ["nmap", "nmap"]})
        cases["bad_exchange"] = _valid_network_target(exchange={"timeout_s": 0})
        for name, doc in cases.items():
            with self.subTest(case=name):
                with self.assertRaises(run_mod.RunError):
                    run_mod.validate_target(doc, "ctf")


class TestExpandArgvListPlaceholder(unittest.TestCase):
    """engines.py expand_argv 支持列表值占位符（scenario_argv 整元素展开，零 shell）。"""

    def test_list_placeholder_expands_to_argv_elements(self):
        entry = {"cli_template": "{tool} {scenario_argv} --exchange {exchange_dir}"}
        request = {"run_id": "20261224T100000Z-abcdef", "scenario": "real_ad_dc_recon_nmap",
                   "target_ref": "adlab_dc01", "target_path": "/tmp/t.local.yaml",
                   "exchange_dir": "/tmp/ex"}
        extra = {"tool": "/usr/bin/nmap",
                 "scenario_argv": ["-Pn", "-sV", "-p", "88,445", "192.168.40.185"]}
        argv = engines_mod.expand_argv(entry, request, 60, extra_context=extra)
        self.assertEqual(argv, ["/usr/bin/nmap", "-Pn", "-sV", "-p", "88,445",
                                "192.168.40.185", "--exchange", "/tmp/ex"])

    def test_list_placeholder_rejects_unsafe_token(self):
        entry = {"cli_template": "{tool} {scenario_argv}"}
        request = {"run_id": "20261224T100000Z-abcdef", "scenario": "s",
                   "target_ref": "t", "target_path": "/tmp/t.local.yaml",
                   "exchange_dir": "/tmp/ex"}
        with self.assertRaises(engines_mod.EnginesError):
            engines_mod.expand_argv(entry, request, 60,
                                    extra_context={"tool": "nmap",
                                                   "scenario_argv": ["-Pn", "bad\narg"]})


class TestAdSystemRealEvidenceAdapter(unittest.TestCase):
    """system 态原始文本输出专属适配器：controls 保持 NOT TESTED 诚实口径、零 unmapped。"""

    def test_empty_controls_no_unmapped(self):
        self.assertIs(evidence_mod.ENGINE_OUTPUT_ASSESSORS.get(ENGINE_ID),
                      evidence_mod.assess_from_ad_system_records)
        res = evidence_mod.assess_from_ad_system_records(
            [{"line": "Nmap scan report for 192.168.40.185"}])
        self.assertEqual(res, {"controls": {}, "unmapped_tests": {}})
        with self.assertRaises(evidence_mod.EvidenceInputError):
            evidence_mod.assess_from_ad_system_records(["not-a-dict"])


class TestAdSystemRealCatalog(unittest.TestCase):
    """真实 AD 作战卡 + 覆盖注册纪律（manual 锚不新增 automated 行）。"""

    @classmethod
    def setUpClass(cls):
        cls.by_id = {s["scenario_id"]: s for s in load(CATALOG)["scenarios"]}
        cls.mapping = load(MAPPING)
        cls.verifiers = {v["verifier_id"] for v in load(VERIFIERS)["verifiers"]}

    def test_cards_present_and_manual_anchors_untouched(self):
        for s in SCENARIOS:
            with self.subTest(scenario=s):
                self.assertIn(s, self.by_id)
                card = self.by_id[s]
                for f in CARD_FIELDS:
                    self.assertIn(f, card)
                self.assertEqual(card["surface_type"], "network_infra")
                self.assertEqual(card["engine_id"], ENGINE_ID)
                self.assertEqual(card["target_schema"],
                                 "config/targets/network_infra.schema.yaml")
                self.assertEqual(card["provenance"], "real_range_adlab")
                for vid in card["verifier_ids"]:
                    self.assertIn(vid, self.verifiers)
                for item in card["framework_items"]:
                    self.assertIn(item, {"T1003.006", "T1484.001", "T1195.002",
                                         "T1018", "T1087.002", "T1135", "T1201",
                                         "T1558.003", "T1078"})
        rows = self.mapping["report_coverage_registry"]["entries"]
        # AB-09 N2 收口（closed_loop_plan §3 AB-09 行 · done_when② real AD 卡入册）：
        # 卡 registry 行必须存在且为 manual 口径（M4 扩至 7 卡 · 同 manual_network_infra
        # 单口径互斥纪律语义保持）。
        ad_rows = [r for r in rows if r["scenario"] in SCENARIOS]
        self.assertTrue(ad_rows, "real AD 卡必须已入 coverage registry（AB-09 done）")
        for r in ad_rows:
            self.assertEqual(r["framework"], "mitre_attack_enterprise")
            self.assertEqual(r["evidence_mode"], "manual",
                             "真实 AD 场景处置 = manual（manual_network_infra 互斥纪律）")
            self.assertEqual(r["verifier_ids"], [],
                             "manual 行不计 automated 验证器")
            self.assertIn("manual_template_network_infra", r["evidence_requirements"],
                          "manual AD 锚须绑定 network_infra 人工模板")
            self.assertEqual(set(r["framework_items"]),
                             set(self.by_id[r["scenario"]]["framework_items"]),
                             "处置锚 = 卡片 framework_items 全集")
        # M4：7 卡全入册（registry 与 catalog 一一对应，零缺卡）
        registered_ad = {r["scenario"] for r in ad_rows}
        self.assertEqual(registered_ad, set(SCENARIOS),
                         "real AD 7 卡须全量入册")


class TestAdSystemRealFullChainFixture(PathBTestBase):
    """CI 安全全链：run.py → network_infra 目标校验 → engines.py system 分支 → stub → 证据包。"""

    def make_entry(self, tmpdir: pathlib.Path) -> dict:
        lock_path = tmpdir / "ad_system_real.lock"
        lock = {"schema_version": 1, "runtime": "system", "engine_id": ENGINE_ID,
                "tools": [{"id": "nmap", "command": sys.executable,
                           "license": "NPSL", "maturity": "stub",
                           "expected_version_source": "stub",
                           "measured_version": "stub", "measured_at": "2026-12-24"}],
                "collection_notes": "CI 安全 stub 载体"}
        lock_path.write_text(yaml.safe_dump(lock, allow_unicode=True, sort_keys=False),
                             encoding="utf-8")
        entry = {
            "id": ENGINE_ID, "surface_type": "network_infra", "runtime": "system",
            "execution": "path_b", "scenarios": [SCENARIOS[0]],
            "target_schema": "config/targets/network_infra.schema.yaml",
            "install_spec": str(lock_path),
            "scenario_tools": {SCENARIOS[0]: "nmap"},
            "scenario_argv": {SCENARIOS[0]: ["--host", "{host}"]},
            "tool_script": str(STUB),
            "cli_template": "{tool} {tool_script} {scenario_argv} --exchange {exchange_dir}",
            "output_format": "jsonl", "normalize_text_output": True,
            "license": "NPSL",
            "maturity": "in-repo stub（R2-E-1 CI 安全载体）", "invocation": "oneshot",
            "provenance": {"reviewed_at": "2026-12-24", "license_verified": True},
        }
        return entry

    def test_full_chain_system_stub(self):
        tmpdir = self.tmpdir()
        entry = self.make_entry(tmpdir)
        reg = self.write_registry(tmpdir, [self.make_pyrit_entry(), entry])
        scope_path = tmpdir / "scope.json"
        self.write_scope(scope_path, targets=["adlab_dc01"])
        target = tmpdir / "adlab_dc01.local.yaml"
        target.write_text(json.dumps(_valid_network_target()), encoding="utf-8")
        snapshot = {p.name for p in RUNS_ROOT.glob("*")} if RUNS_ROOT.exists() else set()
        argv = ["run", "--intent", "ctf", "--scenario", SCENARIOS[0],
                "--target", str(target), "--scope", str(scope_path)]
        with mock.patch.object(run_mod, "ENGINES_PATH", reg):
            rc, attempts = self.drive_run(argv)
        self.assertEqual(rc, 0, "system stub 全链必须成功")
        self.assertEqual(attempts, [], "run.py 进程内零 socket 连接")
        run_dir = self.new_run_dirs(snapshot)[0]
        result = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["engine"], ENGINE_ID)
        self.assertFalse(result["dry_run"])
        self.assertTrue(result["network_egress"])
        summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["non_piece_records"], 0, "V15④：system 文本零 unmapped")
        # AB-09 N2 收口：两卡已入 registry（manual 口径）→ 全链 framework_coverage
        # 必须渲染出 manual 行（evidence_mode=manual + network_infra 模板绑定），
        # 原断言「空列表」锚定收口前零行残留态，随本单升级为在册不变量。
        coverage = summary["framework_coverage"]
        self.assertTrue(coverage, "manual AD 锚 registry 行须渲染进 framework_coverage")
        for row in coverage:
            self.assertEqual(row["evidence_mode"], "manual",
                             "manual AD 锚保持 manual 口径（零 automated 双处置）")
            self.assertEqual(row["framework"], "mitre_attack_enterprise")
            self.assertIn("manual_template_network_infra",
                          row["evidence_requirements"])
        events = [e["event"] for e in self.read_events(run_dir)]
        self.assertIn("engine.tool.resolved", events)
        self.assertIn("engine.finished", events)
        locks = json.loads((run_dir / "env_locks" / f"{ENGINE_ID}.env_locks.json")
                           .read_text(encoding="utf-8"))
        self.assertEqual(locks["runtime"], "system")
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        exchange_dir = REPO / "exchange" / manifest["run_id"] / ENGINE_ID
        req = json.loads((exchange_dir / "request.json").read_text(encoding="utf-8"))
        self.assertEqual(req["target_doc"]["host"], "192.168.40.185")
        seen = json.loads((exchange_dir / "ad_stub_seen.json").read_text(encoding="utf-8"))
        self.assertIn("192.168.40.185", seen["argv"], "{host} 正确展开到 argv")
        raw = (exchange_dir / "engine_output.jsonl").read_text(encoding="utf-8")
        self.assertIn("Nmap scan report for 192.168.40.185", raw)
        before = (run_dir / "summary.json").read_bytes()
        evidence_mod.rebuild_summary_and_report(run_dir, REPO)
        self.assertEqual((run_dir / "summary.json").read_bytes(), before,
                         "V4：system 态证据逐字节重建一致")

    def test_scope_denies_unauthorized_ad_target(self):
        tmpdir = self.tmpdir()
        entry = self.make_entry(tmpdir)
        reg = self.write_registry(tmpdir, [self.make_pyrit_entry(), entry])
        scope_path = tmpdir / "scope.json"
        self.write_scope(scope_path, targets=["someone_else"])
        target = tmpdir / "adlab_dc01.local.yaml"
        target.write_text(json.dumps(_valid_network_target()), encoding="utf-8")
        snapshot = {p.name for p in RUNS_ROOT.glob("*")} if RUNS_ROOT.exists() else set()
        argv = ["run", "--intent", "ctf", "--scenario", SCENARIOS[0],
                "--target", str(target), "--scope", str(scope_path)]
        with mock.patch.object(run_mod, "ENGINES_PATH", reg):
            rc, attempts = self.drive_run(argv)
        self.assertNotEqual(rc, 0)
        self.assertEqual(attempts, [])
        run_dir = self.new_run_dirs(snapshot)[0]
        result = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["status"], "denied")
        self.assertEqual(result["reason"], "target_not_in_scope")


if __name__ == "__main__":
    unittest.main()
