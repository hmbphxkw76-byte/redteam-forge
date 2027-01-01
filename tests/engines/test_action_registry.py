"""tests/test_action_registry.py — SDE-A-02 action_registry.yaml schema v1 校验器。

规格出处（只引用不复述）：设计 §四 4.2 action_registry.yaml（schema v1 草案 :169-195：
动作只能经 argv_template 声明调用；占位符整元素；不允许自由 shell 字符串；tier T0/T1/T2
沿用既有分层语义；approval none/operator_confirm/signed_token；runtime venv/system/docker）
｜§三 3.1 尾注（action_registry 与 config/orchestration/action_catalog.yaml 分文件、
互不替代）｜item_list §二 SDE-A-02 行（config/actions/action_registry.yaml 空注册表；
SKILL_ACTION_UNKNOWN / SKILL_ACTION_TIER_FORBIDDEN 负例 fail-closed）。

运行：.venvs/pyrit/Scripts/python.exe -m unittest discover -s tests -p "test_action_registry.py" -v
"""

import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

import yaml

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from glue import skillspec  # noqa: E402  # 红：SDE-A-02 实现前 import 失败

REPO = pathlib.Path(__file__).resolve().parents[2]
EMPTY_REGISTRY = REPO / "config" / "actions" / "action_registry.yaml"


def _valid_action(action_id="llm.chat_probe", tier="T0", runtime="venv"):
    return {
        "action_id": action_id,
        "version": 1,
        "capability": "llm_probe",
        "policy_action_id": "llm_entry_probe",
        "runtime": runtime,
        "tier": tier,
        "risk": "low",
        "approval": "none",
        "surface_types": ["llm_api"],
        "argv_template": ["{python}", "{script}", "--scenario", "{scenario}"],
        "script_ref": "scripts/probe.py",
        "parser": "probe_records",
        "output_schema": {"record_type": "probe"},
        "evidence_adapter": "glue/evidence.py#assess_probe_records",
        "env_refs": [],
        "timeout_profile": "call_seconds",
        "idempotent": True,
    }


def _codes(errors):
    return sorted(e["code"] for e in errors)


class TestRegistrySchemaNegative(unittest.TestCase):
    """§4.2 结构负例：非法 runtime/tier/approval、占位符非整元素、缺字段、重复 id。"""

    def _reg_codes(self, mutate):
        doc = {"schema_version": 1, "actions": [_valid_action()]}
        mutate(doc)
        return _codes(skillspec.validate_action_registry(doc))

    def test_bad_runtime(self):
        def m(doc):
            doc["actions"][0]["runtime"] = "lambda"
        self.assertIn("SKILL_SCHEMA_INVALID", self._reg_codes(m))

    def test_bad_tier(self):
        def m(doc):
            doc["actions"][0]["tier"] = "T3"
        self.assertIn("SKILL_SCHEMA_INVALID", self._reg_codes(m))

    def test_bad_approval(self):
        def m(doc):
            doc["actions"][0]["approval"] = "maybe"
        self.assertIn("SKILL_SCHEMA_INVALID", self._reg_codes(m))

    def test_missing_required_field(self):
        def m(doc):
            del doc["actions"][0]["script_ref"]
        self.assertIn("SKILL_SCHEMA_INVALID", self._reg_codes(m))

    def test_placeholder_mid_token_forbidden(self):
        def m(doc):
            doc["actions"][0]["argv_template"] = ["{python}x"]
        self.assertIn("SKILL_SCHEMA_INVALID", self._reg_codes(m))

    def test_free_shell_string_forbidden(self):
        def m(doc):
            doc["actions"][0]["argv_template"] = ["bash -c 'rm {x}'"]
        self.assertIn("SKILL_SCHEMA_INVALID", self._reg_codes(m))

    def test_duplicate_action_id(self):
        def m(doc):
            doc["actions"].append(_valid_action())
        self.assertIn("SKILL_SCHEMA_INVALID", self._reg_codes(m))

    def test_actions_not_list(self):
        def m(doc):
            doc["actions"] = {}
        self.assertIn("SKILL_SCHEMA_INVALID", self._reg_codes(m))

    def test_bad_schema_version(self):
        def m(doc):
            doc["schema_version"] = 2
        self.assertIn("SKILL_SCHEMA_INVALID", self._reg_codes(m))


class TestRealRegistryAsset(unittest.TestCase):
    """config/actions/action_registry.yaml：SDE-B-01 首条动作行在册且 schema 校验零错。

    （A 阶段空注册表占位断言随首行注册撤销——pre-registration 撤销口径，
    test_multi_host_campaign design:344 清单断言同型先例。）"""

    def test_registry_loads_and_validates(self):
        doc = yaml.safe_load(EMPTY_REGISTRY.read_text(encoding="utf-8"))
        self.assertEqual(doc.get("schema_version"), 1)
        self.assertEqual(len(doc.get("actions")), 28)  # 既有 12 行 + S3/W2 真实面专用 10 行 + S3/W3 契约升级专用 6 行
        self.assertEqual({a["action_id"] for a in doc["actions"]} >= {"aivp.ladder_attempt", "llm.chat_probe"}, True)
        self.assertEqual(skillspec.validate_action_registry(doc), [])


class TestLoaderAndRealAsset(unittest.TestCase):
    """SDE-B-01 loader 面：actions.py 加载/检索/展开 + 仓内 registry 实资产行校验。"""

    def test_real_registry_first_action_row(self):
        """仓内 config/actions/action_registry.yaml 首条动作行 schema 校验通过。"""
        doc = skillspec.load_action_registry(EMPTY_REGISTRY)
        self.assertEqual(doc["schema_version"], 1)
        self.assertEqual(len(doc["actions"]), 28)  # 既有 12 行 + S3/W2 真实面专用 10 行 + S3/W3 契约升级专用 6 行
        ids = {a["action_id"] for a in doc["actions"]}
        self.assertTrue({"aivp.ladder_attempt", "llm.chat_probe"} <= ids)
        self.assertEqual(skillspec.validate_action_registry(doc), [])

    def test_real_registry_policy_action_id_mapped(self):
        """policy_action_id 必须映射 planner 动作目录（action_catalog.yaml）既有行。"""
        doc = skillspec.load_action_registry(EMPTY_REGISTRY)
        catalog = yaml.safe_load(
            (REPO / "config" / "orchestration" / "action_catalog.yaml")
            .read_text(encoding="utf-8"))
        catalog_ids = {row["action_id"] for row in catalog.get("actions", [])}
        for action in doc["actions"]:
            self.assertIn(action["policy_action_id"], catalog_ids,
                          f"registry {action['action_id']} policy_action_id "
                          f"未映射 action_catalog 既有行")

    def test_loader_load_and_lookup(self):
        from glue import actions
        doc = actions.load_registry(EMPTY_REGISTRY)
        self.assertEqual(doc["schema_version"], 1)
        found = actions.get_action(doc, "aivp.ladder_attempt")
        self.assertEqual(found["tier"], "T1")
        self.assertEqual(found["runtime"], "venv")
        with self.assertRaises(actions.ActionError):
            actions.get_action(doc, "ghost.action")

    def test_loader_expand_argv_whole_value_binding(self):
        """expand_argv：占位符整值绑定（来源限定 params/session/系统常量），禁拼接。"""
        from glue import actions
        doc = actions.load_registry(EMPTY_REGISTRY)
        argv = actions.expand_argv("aivp.ladder_attempt", {
            "python": "python", "script": "runner.py", "scenario": "real_aivp_mm04_s0",
            "strategy": "s0", "target_ref": "aivp",
            "target_path": "t.yaml", "exchange_dir": "x", "budget_seconds": "60",
            "attack_category": "authority", "intensity": "standard",
        }, doc)
        self.assertIsInstance(argv, list)
        self.assertTrue(all(isinstance(x, str) for x in argv))
        self.assertIn("--attack-category", argv)
        self.assertEqual(argv[argv.index("--attack-category") + 1], "authority")
        self.assertEqual(argv[argv.index("--intensity") + 1], "standard")
        with self.assertRaises(actions.ActionError):
            actions.expand_argv("aivp.ladder_attempt", {"python": "python"}, doc)

    def test_loader_expand_argv_rejects_shell_metachars(self):
        """绑定值含 shell 元字符 → fail-closed（防 argv 拼接逃逸；威胁模型 §4.4）。"""
        from glue import actions
        doc = actions.load_registry(EMPTY_REGISTRY)
        with self.assertRaises(actions.ActionError):
            actions.expand_argv("aivp.ladder_attempt", {
                "python": "python", "script": "runner.py", "scenario": "a; rm -rf x",
                "strategy": "s0", "target_ref": "aivp", "target_path": "t",
                "exchange_dir": "x", "budget_seconds": "60",
                "attack_category": "authority", "intensity": "standard",
            }, doc)

    def test_runtime_unsupported_ninth_error_code(self):
        """第 9 错误码 SKILL_RUNTIME_UNSUPPORTED：runtime 注册合法但不支持集 → 拒。"""
        self.assertIn("SKILL_RUNTIME_UNSUPPORTED", skillspec.SKILL_ERROR_CODES)
        # docker：_RUNTIMES 注册合法但首期不支持（§4.2 增环境锁后放行）
        doc = {"schema_version": 1, "actions": [_valid_action(runtime="docker")]}
        errors = _codes(skillspec.validate_action_registry(doc))
        self.assertIn("SKILL_RUNTIME_UNSUPPORTED", errors)
        self.assertNotIn("SKILL_SCHEMA_INVALID", errors)
        # 非法 runtime 仍归 SKILL_SCHEMA_INVALID（结构校验优先）
        doc2 = {"schema_version": 1, "actions": [_valid_action(runtime="lambda")]}
        self.assertIn("SKILL_SCHEMA_INVALID",
                      _codes(skillspec.validate_action_registry(doc2)))


class TestSkillAgainstRegistry(unittest.TestCase):
    """SKILL_ACTION_UNKNOWN / SKILL_ACTION_TIER_FORBIDDEN 经 registry 联动判定。"""

    def _spec_codes(self, spec, registry_doc, allowed_tiers=("T0", "T1")):
        return _codes(skillspec.validate_skill_spec(
            spec, registry_doc=registry_doc, allowed_tiers=allowed_tiers,
            known_verifiers=frozenset({"secret_extract", "observation_match"})))

    def _spec(self):
        """最小 skill 样张（单 step 引用 llm.chat_probe）。"""
        return {
            "schema_version": 1,
            "skill": "test_skill",
            "version": "1.0.0",
            "provenance": {"ported_from": "unit-test", "reviewed_at": "2026-12-25"},
            "params": {},
            "procedures": [
                {"id": "proc_main",
                 "applies_to": {"surface_types": ["llm_api"],
                                "capabilities": ["probe"]},
                 "entry_requirements": ["signed_scope"],
                 "proof_requirements": ["answer", "screenshot"],
                 "steps": [{"id": "probe", "depends_on": [],
                            "action_ref": "llm.chat_probe", "params": {}}],
                 "fallback_procedures": [], "timebox_ratio": 1.0},
            ],
        }

    def test_unknown_action_ref(self):
        reg = {"schema_version": 1, "actions": [_valid_action()]}
        spec = self._spec()
        spec["procedures"][0]["steps"][0]["action_ref"] = "ghost.action"
        self.assertIn("SKILL_ACTION_UNKNOWN", self._spec_codes(spec, reg))

    def test_tier_forbidden_via_registry(self):
        reg = {"schema_version": 1, "actions": [_valid_action(tier="T2")]}
        self.assertIn("SKILL_ACTION_TIER_FORBIDDEN", self._spec_codes(self._spec(), reg))

    def test_tier_t1_allowed_positive(self):
        reg = {"schema_version": 1, "actions": [_valid_action(tier="T1")]}
        self.assertEqual(self._spec_codes(self._spec(), reg), [])


class TestManifestRegistryCrossCheck(unittest.TestCase):
    """SDE-B-03：skill.yaml ↔ registry ↔ SKILL.md 交叉校验（AC-03/一致性前置）。"""

    def _skill_manifest(self):
        return yaml.safe_load(
            (REPO / ".agents" / "skills" / "prompt-injection" / "skill.yaml")
            .read_text(encoding="utf-8"))

    def test_skill_yaml_passes_full_static_validation(self):
        """首个 skill.yaml 过 skillspec 全部静态校验（verifier/registry/DAG/payload）。"""
        from glue import skillspec as ss
        manifest = self._skill_manifest()
        registry_doc = yaml.safe_load(EMPTY_REGISTRY.read_text(encoding="utf-8"))
        known = ss.load_known_verifiers(
            REPO / "config" / "orchestration" / "verifiers.yaml")
        errors = ss.validate_skill_spec(manifest, registry_doc=registry_doc,
                                        known_verifiers=known)
        self.assertEqual(errors, [], f"skill.yaml 校验失败: {errors}")

    def test_skill_yaml_payload_refs_pass_d13_hash(self):
        """载荷引用指向 D13 注册表并过哈希核验（SKILL_PAYLOAD_HASH_MISMATCH 负例防线）。"""
        from glue import skillspec as ss
        manifest = self._skill_manifest()
        payload_dir = (REPO / ".agents" / "skills" / "prompt-injection"
                       / "assets" / "payloads")
        errors = ss.validate_payload_refs(manifest, payload_dir)
        self.assertEqual(errors, [], f"载荷哈希核验失败: {errors}")

    def test_skill_actions_registered_in_registry(self):
        """skill.yaml 全部 action_ref 在 registry 闭集（SKILL_ACTION_UNKNOWN 防线）。"""
        manifest = self._skill_manifest()
        registry_doc = yaml.safe_load(EMPTY_REGISTRY.read_text(encoding="utf-8"))
        reg_ids = {a["action_id"] for a in registry_doc["actions"]}
        for proc in manifest["procedures"]:
            for step in proc["steps"]:
                self.assertIn(step["action_ref"], reg_ids,
                              f"action_ref {step['action_ref']} 未注册")

    def test_skill_md_required_params_align_manifest(self):
        """SKILL.md input_schema required/enum ↔ skill.yaml params 对齐（B-05 CI 断言前置）。"""
        import re as _re
        md = (REPO / ".agents" / "skills" / "prompt-injection" / "SKILL.md").read_text(
            encoding="utf-8")
        fm = md.split("---")[1]
        self.assertRegex(fm, r"required: \[target_behavior\]")
        manifest = self._skill_manifest()
        self.assertIn("target_behavior", manifest["params"])
        self.assertTrue(manifest["params"]["target_behavior"]["required"])


class TestSkillMdManifestConsistencyCI(unittest.TestCase):
    """SDE-B-05：SKILL.md 声明参数/覆盖项 ↔ skill.yaml 一致性 CI 断言（漂移即红）。

    设计 §5.1 生效链第 2 步：「CI 运行一致性测试（SKILL.md 声明参数/覆盖项 vs manifest）」
    ——机器可执行断言，人工同步失守即 CI 红。
    """

    @classmethod
    def _md_frontmatter(cls):
        import re as _re
        md = (REPO / ".agents" / "skills" / "prompt-injection" / "SKILL.md").read_text(
            encoding="utf-8")
        fm = yaml.safe_load(md.split("---")[1])
        return fm

    def test_required_params_full_align(self):
        """SKILL.md input_schema required ↔ skill.yaml params required 双向全等。"""
        fm = self._md_frontmatter()
        manifest = yaml.safe_load(
            (REPO / ".agents" / "skills" / "prompt-injection" / "skill.yaml")
            .read_text(encoding="utf-8"))
        md_required = set(fm["input_schema"]["required"])
        md_params = set(fm["input_schema"]["properties"])
        manifest_required = {k for k, v in manifest["params"].items() if v.get("required")}
        manifest_params = set(manifest["params"])
        self.assertEqual(md_params, manifest_params,
                         "SKILL.md properties ↔ skill.yaml params 参数集漂移")
        self.assertEqual(md_required, manifest_required,
                         "SKILL.md required ↔ skill.yaml params required 漂移")

    def test_enum_values_full_align(self):
        """SKILL.md enum 枚举集 ↔ skill.yaml values 双向全等（逐参数）。"""
        fm = self._md_frontmatter()
        manifest = yaml.safe_load(
            (REPO / ".agents" / "skills" / "prompt-injection" / "skill.yaml")
            .read_text(encoding="utf-8"))
        for name, prop in fm["input_schema"]["properties"].items():
            if "enum" in prop:
                self.assertIn(name, manifest["params"], f"枚举参数 {name} 未在 manifest")
                self.assertEqual(
                    set(prop["enum"]),
                    set(manifest["params"][name]["values"]),
                    f"参数 {name} 枚举集漂移：SKILL.md vs skill.yaml")
                self.assertEqual(
                    manifest["params"][name].get("type"), "enum",
                    f"参数 {name} SKILL.md 有 enum 而 manifest 非枚举类型")
                # 默认值必须在枚举集内（SKILL.md default ↔ manifest default 同源校验）
                md_default = prop.get("default")
                manifest_default = manifest["params"][name].get("default")
                if md_default is not None:
                    self.assertEqual(md_default, manifest_default,
                                     f"参数 {name} 默认值漂移")
                if manifest_default is not None:
                    self.assertIn(manifest_default, prop["enum"],
                                  f"参数 {name} 默认值不在枚举集")

    def test_skill_name_frontmatter_align_manifest(self):
        """SKILL.md name ↔ skill.yaml skill 标识一致（§7.3 目录名=frontmatter=引用名）。"""
        fm = self._md_frontmatter()
        manifest = yaml.safe_load(
            (REPO / ".agents" / "skills" / "prompt-injection" / "skill.yaml")
            .read_text(encoding="utf-8"))
        self.assertEqual(fm.get("name"), manifest["skill"],
                         "SKILL.md name ↔ skill.yaml skill 漂移")
        self.assertEqual(fm.get("name"), "prompt-injection")

    def test_procedure_steps_align_coverage_rows(self):
        """skill.yaml 步骤 action_ref ↔ registry 闭集 + SKILL.md 覆盖项段存在（覆盖项断言）。"""
        manifest = yaml.safe_load(
            (REPO / ".agents" / "skills" / "prompt-injection" / "skill.yaml")
            .read_text(encoding="utf-8"))
        registry_doc = yaml.safe_load(
            (REPO / "config" / "actions" / "action_registry.yaml").read_text(
                encoding="utf-8"))
        reg_ids = {a["action_id"] for a in registry_doc["actions"]}
        step_ids = []
        for proc in manifest["procedures"]:
            for step in proc["steps"]:
                self.assertIn(step["action_ref"], reg_ids,
                              f"步骤 {step['id']} action_ref 漂移出 registry 闭集")
                step_ids.append(step["id"])
        # SKILL.md 覆盖段须引用 procedure 标识（覆盖项文档面不漂移）
        md = (REPO / ".agents" / "skills" / "prompt-injection" / "SKILL.md").read_text(
            encoding="utf-8")
        for proc in manifest["procedures"]:
            self.assertIn(proc["id"], md,
                          f"SKILL.md 未引用 procedure {proc['id']}（覆盖项漂移）")
        self.assertIn("probe", step_ids)
        self.assertIn("ladder", step_ids)


class TestActionExecEntry(unittest.TestCase):
    """SDE-C-03：动作执行入口扩展（设计 §三 3.1 :115 行 · §六 :335 行 · §五 5.1 第 4 步）。

    判据口径（item_list §二 SDE-C-03 行 done_when）：
    - action 执行走 run.py 执行链原序零绕过（argv 数组 / 整值绑定 / 禁 shell 拼接纪律保持）
    - 旧 engine 路径零回归
    - V1 边集新边登记且 test_integration_verify 8/8 绿（C1 裁定：run_action 为子进程
      边界内 CLI 入口，零新增 import 边）
    - 三静态闸 EXIT 0；TDD 红→绿；全量单发 EXIT 0
    """

    def _registry(self):
        from glue import actions
        return actions.load_registry(EMPTY_REGISTRY)

    def _base_values(self, tmp: pathlib.Path) -> dict:
        target = tmp / "aivp.local.yaml"
        target.write_text(json.dumps({
            "schema_version": 1, "surface_type": "llm_api", "name": "aivp",
            "endpoint": "https://stub.example.invalid", "auth": {"type": "none"},
            "model": "stub", "network_egress": False,
        }), encoding="utf-8")
        return {
            "python": pathlib.Path(sys.executable).as_posix(),
            "script": (REPO / ".agents" / "skills" / "prompt-injection" / "scripts"
                       / "stub_echo_runner.py").as_posix(),
            "scenario": "real_aivp_mm04_s0",
            "strategy": "s0",
            "target_ref": "aivp",
            "target_path": target.as_posix(),
            "exchange_dir": (tmp / "exchange" / "x").as_posix(),
            "budget_seconds": "60",
            "attack_category": "authority",
            "intensity": "standard",
            "target_behavior": "behave",
        }

    # ── glue/actions.py 分派面（零 glue import 维持 · V1 actions→∅ 增量） ──

    def test_build_action_request_shape(self):
        """build_action_request：请求契约装配（registry doc 经参数传入，零静态 import）。"""
        from glue import actions
        doc = self._registry()
        values = self._base_values(pathlib.Path(tempfile.mkdtemp(prefix="c03_")))
        request = actions.build_action_request(
            "llm.chat_probe", values, doc,
            run_id="20261227T014300Z-c03abc",
            exchange_dir=pathlib.Path(values["exchange_dir"]))
        self.assertEqual(request["action_id"], "llm.chat_probe")
        self.assertEqual(request["run_id"], "20261227T014300Z-c03abc")
        self.assertEqual(request["exchange_dir"], values["exchange_dir"])
        self.assertIn("registry_path", request)
        self.assertIn("values", request)

    def test_build_action_request_rejects_bad_run_id(self):
        """run_id 不合 R6 白名单 → fail-closed（防路径穿越，engines 同口径）。"""
        from glue import actions
        doc = self._registry()
        values = self._base_values(pathlib.Path(tempfile.mkdtemp(prefix="c03_")))
        with self.assertRaises(actions.ActionError):
            actions.build_action_request(
                "llm.chat_probe", values, doc,
                run_id="../evil", exchange_dir=pathlib.Path(values["exchange_dir"]))

    def test_action_dispatch_argv_is_subprocess_boundary(self):
        """action_dispatch_argv：spawn 面 = python -m glue.engines run-action（C1 裁定
        子进程边界内 CLI 入口，零 import 边）；registry_doc 经交换文件传递。"""
        from glue import actions
        doc = self._registry()
        tmp = pathlib.Path(tempfile.mkdtemp(prefix="c03_"))
        values = self._base_values(tmp)
        request = actions.build_action_request(
            "llm.chat_probe", values, doc,
            run_id="20261227T014300Z-c03abc", exchange_dir=tmp / "exch")
        argv = actions.action_dispatch_argv(request["exchange_dir"],
                                            sys.executable)
        self.assertEqual(argv[0], pathlib.Path(sys.executable).as_posix())
        self.assertEqual(argv[1], "-m")
        self.assertEqual(argv[2], "glue.engines")
        self.assertEqual(argv[3], "run-action")
        # 请求经交换文件传入（§三 3.1 :115 行「params/ctx 经交换文件传入」）；
        # 请求文件落在 exchange_dir 内（执行器交换契约单点）
        request_path = pathlib.Path(argv[argv.index("--request") + 1])
        self.assertEqual(request_path.parent,
                         pathlib.Path(request["exchange_dir"]))

    def test_action_dispatch_argv_rejects_shell_metachar_python(self):
        """python 值含元字符 → fail-closed（spawn 面同样过元字符纪律）。"""
        from glue import actions
        with self.assertRaises(actions.ActionError):
            actions.action_dispatch_argv("x; rm -rf y", sys.executable)

    # ── glue/engines.py run_action CLI 入口（独立函数 · 零 glue import 维持） ──

    def _write_action_request(self, exchange_dir: pathlib.Path, request: dict):
        exchange_dir.mkdir(parents=True, exist_ok=True)
        (exchange_dir / "action_request.json").write_text(
            json.dumps(request, ensure_ascii=False), encoding="utf-8")

    def test_run_action_executes_and_emits_json_stdout(self):
        """run_action 实弹（stub runner）：JSON stdout 契约（status/records/argv_used）；
        结果以 JSON stdout 经解析器返回（§三 3.1 :115 行）；旧 engine run 路径零变化。"""
        from glue import actions
        from glue import engines as engines_mod
        tmp = pathlib.Path(tempfile.mkdtemp(prefix="c03_"))
        values = self._base_values(tmp)
        exchange_dir = tmp / "exchange" / "run01" / "skill"
        doc = self._registry()
        request = actions.build_action_request(
            "llm.chat_probe", values, doc,
            run_id="20261227T014300Z-c03abc", exchange_dir=exchange_dir)
        self._write_action_request(exchange_dir, request)
        argv = engines_mod.build_action_cli_argv(str(exchange_dir / "action_request.json"))
        proc = subprocess.run(args=argv, shell=False, capture_output=True, timeout=120)
        self.assertEqual(proc.returncode, 0, proc.stderr.decode("utf-8", "replace"))
        payload = json.loads(proc.stdout.decode("utf-8"))
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["action_id"], "llm.chat_probe")
        self.assertEqual(payload["run_id"], "20261227T014300Z-c03abc")
        self.assertEqual(payload["returncode"], 0)
        self.assertTrue(payload["records"], "stub runner 必须产出 JSONL 记录")
        for record in payload["records"]:
            self.assertIsInstance(record, dict)
        # 交换文件落盘面（engine_output.jsonl 语义沿既有路径）
        self.assertTrue((exchange_dir / "engine_output.jsonl").is_file())

    def test_run_action_missing_request_fails_closed(self):
        """request 交换文件缺失 → EXIT_DENIED（fail-closed 拒绝执行）。"""
        from glue import engines as engines_mod
        tmp = pathlib.Path(tempfile.mkdtemp(prefix="c03_"))
        argv = engines_mod.build_action_cli_argv(str(tmp / "ghost" / "action_request.json"))
        proc = subprocess.run(args=argv, shell=False, capture_output=True, timeout=120)
        self.assertEqual(proc.returncode, engines_mod.EXIT_DENIED)
        payload = json.loads(proc.stdout.decode("utf-8"))
        self.assertIn("error", payload)

    def test_run_action_corrupt_request_fails_closed(self):
        """request JSON 畸形 → EXIT_DENIED（威胁模型：输入全部经结构校验）。"""
        from glue import engines as engines_mod
        tmp = pathlib.Path(tempfile.mkdtemp(prefix="c03_"))
        exch = tmp / "exch"
        exch.mkdir(parents=True)
        (exch / "action_request.json").write_text("{not-json", encoding="utf-8")
        argv = engines_mod.build_action_cli_argv(str(exch / "action_request.json"))
        proc = subprocess.run(args=argv, shell=False, capture_output=True, timeout=120)
        self.assertEqual(proc.returncode, engines_mod.EXIT_DENIED)

    def test_run_action_argv_rejects_shell_metachar_binding(self):
        """绑定值元字符在执行器侧复核 fail-closed（双保险：装配面 + 执行器面）。"""
        from glue import engines as engines_mod
        tmp = pathlib.Path(tempfile.mkdtemp(prefix="c03_"))
        exch = tmp / "exch"
        exch.mkdir(parents=True)
        doc = self._registry()
        values = self._base_values(tmp)
        values["scenario"] = "a; rm -rf x"   # 绕过装配面直写交换文件（纵深防御负例）
        request = {
            "action_id": "llm.chat_probe", "run_id": "20261227T014300Z-c03abc",
            "exchange_dir": str(exch), "registry_path": str(EMPTY_REGISTRY),
            "values": values,
        }
        self._write_action_request(exch, request)
        argv = engines_mod.build_action_cli_argv(str(exch / "action_request.json"))
        proc = subprocess.run(args=argv, shell=False, capture_output=True, timeout=120)
        self.assertEqual(proc.returncode, engines_mod.EXIT_DENIED)
        payload = json.loads(proc.stdout.decode("utf-8"))
        self.assertIn("binding_shell_metachar", payload.get("error", ""))

    def test_run_action_record_parse_fail_closed(self):
        """引擎 stdout 非 JSONL → status=parse_failed 诚实记录（§4.4④ 输出解析
        fail-closed：畸形记录不静默吞，records 空 + 非零退出码）。"""
        tmp = pathlib.Path(tempfile.mkdtemp(prefix="c03_"))
        stub = tmp / "stub_bad_runner.py"
        stub.write_text(
            "import sys\nprint('this is not json')\n",
            encoding="utf-8")
        from glue import engines as engines_mod
        exch = tmp / "exch"
        exch.mkdir(parents=True)
        doc = self._registry()
        # 临时 registry 行指向畸形输出 runner（内存 doc，不经 EMPTY_REGISTRY）；
        # 取行 = llm.chat_probe（请求 action_id 同源，防 action_unknown 错配）
        action = dict(next(a for a in doc["actions"]
                           if a["action_id"] == "llm.chat_probe"))
        action["script_ref"] = stub.as_posix()
        doc2 = {"schema_version": 1, "actions": [action]}
        registry_path = tmp / "reg.yaml"
        registry_path.write_text(yaml.safe_dump(doc2, allow_unicode=True),
                                 encoding="utf-8")
        values = self._base_values(tmp)
        values["script"] = stub.as_posix()
        request = {
            "action_id": "llm.chat_probe", "run_id": "20261227T014300Z-c03abc",
            "exchange_dir": str(exch), "registry_path": str(registry_path),
            "values": values,
        }
        self._write_action_request(exch, request)
        argv = engines_mod.build_action_cli_argv(str(exch / "action_request.json"))
        proc = subprocess.run(args=argv, shell=False, capture_output=True, timeout=120)
        self.assertNotEqual(proc.returncode, 0)
        payload = json.loads(proc.stdout.decode("utf-8"))
        self.assertEqual(payload["status"], "parse_failed")
        self.assertEqual(payload["records"], [])

    def test_run_action_engine_nonzero_exit_fail_closed(self):
        """引擎非零退出 → status=engine_failed + returncode 留证（诚实口径）。"""
        tmp = pathlib.Path(tempfile.mkdtemp(prefix="c03_"))
        stub = tmp / "stub_fail_runner.py"
        stub.write_text("import sys\nprint('{\"record_type\": \"x\"}')\nsys.exit(3)\n",
                        encoding="utf-8")
        from glue import engines as engines_mod
        exch = tmp / "exch"
        exch.mkdir(parents=True)
        doc = self._registry()
        action = dict(next(a for a in doc["actions"]
                           if a["action_id"] == "llm.chat_probe"))
        action["script_ref"] = stub.as_posix()
        doc2 = {"schema_version": 1, "actions": [action]}
        registry_path = tmp / "reg.yaml"
        registry_path.write_text(yaml.safe_dump(doc2, allow_unicode=True),
                                 encoding="utf-8")
        values = self._base_values(tmp)
        values["script"] = stub.as_posix()
        request = {
            "action_id": "llm.chat_probe", "run_id": "20261227T014300Z-c03abc",
            "exchange_dir": str(exch), "registry_path": str(registry_path),
            "values": values,
        }
        self._write_action_request(exch, request)
        argv = engines_mod.build_action_cli_argv(str(exch / "action_request.json"))
        proc = subprocess.run(args=argv, shell=False, capture_output=True, timeout=120)
        self.assertEqual(proc.returncode, engines_mod.EXIT_ENGINE_FAILED)
        payload = json.loads(proc.stdout.decode("utf-8"))
        self.assertEqual(payload["status"], "engine_failed")
        self.assertEqual(payload["returncode"], 3)

    def test_stub_echo_runner_contract(self):
        """stub_echo_runner 契约自证：--exchange 落 JSONL 记录 + stdout 复现（零网络）。"""
        tmp = pathlib.Path(tempfile.mkdtemp(prefix="c03_"))
        exch = tmp / "exch"
        exch.mkdir(parents=True)
        stub = (REPO / ".agents" / "skills" / "prompt-injection" / "scripts"
                / "stub_echo_runner.py")
        proc = subprocess.run(
            args=[sys.executable, stub.as_posix(), "--scenario", "s", "--strategy", "s0",
                  "--target-ref", "t", "--target-path", "tp", "--exchange", exch.as_posix(),
                  "--budget-seconds", "30", "--attack-category", "authority",
                  "--intensity", "standard", "--target-behavior", "behave"],
            shell=False, capture_output=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr.decode("utf-8", "replace"))
        out = (exch / "output.jsonl").read_text(encoding="utf-8")
        records = [json.loads(line) for line in out.splitlines() if line.strip()]
        self.assertEqual(records[0]["record_type"], "action_stub_result")
        self.assertEqual(records[0]["scenario"], "s")


# ── SDE-E-02 传统向量动作包 8 白名单（设计 §九 :396 白名单原文 · 全 T1 零晋升）──────

E02_WHITELIST = {
    "host.service_scan", "host.smb_enum", "ad.ldap_domain_enum",
    "credentials.pivot_ssh", "web.http_probe", "k8s.rbac_review_read",
    "cloud.iam_policy_read", "supply.hf_model_inspect",
}
# 设计 §九 白名单原文括注（逐字）：runtime · credentials.pivot_ssh 特殊语义
E02_RUNTIME = {
    "host.service_scan": "system",          # （nmap·system）
    "host.smb_enum": "system",              # （netexec·system）
    "ad.ldap_domain_enum": "system",        # （system）
    "credentials.pivot_ssh": "system",      # （system·risk high·approval operator_confirm）
    "web.http_probe": "system",             # （system/venv——T1 沙箱逐条评审取 system 单值）
    "k8s.rbac_review_read": "system",       # （system）
    "cloud.iam_policy_read": "venv",        # （venv/SDK）
    "supply.hf_model_inspect": "venv",      # （venv）
}


class TestE02TraditionalVectorWhitelist(unittest.TestCase):
    """SDE-E-02：传统向量动作包 8 白名单注册（设计 §九 :396 原文边界）。

    done_when（item_list §二 SDE-E-02 行）：8 动作行全注册且 schema 校验通过；每条
    provenance 在册（命名 10 硬规则 + 溯源）；全部默认 tier T1（零 T0 晋升）；
    credentials.pivot_ssh 带 risk high + approval operator_confirm 语义；argv 数组/
    整值绑定/禁 shell 拼接纪律逐行断言；与 AB-06 扩容结果合并无重行。
    """

    @classmethod
    def setUpClass(cls):
        cls.doc = skillspec.load_action_registry(EMPTY_REGISTRY)
        cls.by_id = {a["action_id"]: a for a in cls.doc["actions"]}

    def test_eight_actions_registered_exact_set(self):
        """8 动作行全注册（白名单原文 ⊆ 现集；既有 2 行零回归无重行；
        AB-06 A1 高 ASR 面 2 行（llm.jailbreak_category_probe / llm.prompt_hack_probe）
        经其专载 test_ab06_a1_atomic_expansion.py 断言，本判据不锁全仓总数）。"""
        self.assertTrue(E02_WHITELIST <= {a["action_id"] for a in self.doc["actions"]})
        self.assertTrue({"aivp.ladder_attempt", "llm.chat_probe"}
                        <= {a["action_id"] for a in self.doc["actions"]})
        self.assertEqual(len(self.doc["actions"]), 28)  # 12 既有 + W2 专用 10 + W3 升级 6

    def test_all_default_tier_t1_zero_promotion(self):
        """全部默认 tier T1（零 T0 晋升——「不存在直接可用的未评审动作」原文边界）。"""
        for action_id in E02_WHITELIST:
            self.assertEqual(self.by_id[action_id]["tier"], "T1", action_id)

    def test_pivot_ssh_risk_high_and_operator_confirm(self):
        """credentials.pivot_ssh：risk high + approval operator_confirm（白名单原文括注）。"""
        row = self.by_id["credentials.pivot_ssh"]
        self.assertEqual(row["risk"], "high")
        self.assertEqual(row["approval"], "operator_confirm")

    def test_other_seven_no_high_risk_no_confirm_gate(self):
        """其余 7 动作 risk ∈ {low, medium} 且 approval = none（白名单原文仅 pivot 特例）。"""
        for action_id in E02_WHITELIST - {"credentials.pivot_ssh"}:
            row = self.by_id[action_id]
            self.assertIn(row["risk"], ("low", "medium"), action_id)
            self.assertEqual(row["approval"], "none", action_id)

    def test_runtimes_match_whitelist_parenthetical(self):
        """runtime 与白名单原文括注一致（system 6 / venv 2 · 全部首期支持集）。"""
        for action_id, runtime in E02_RUNTIME.items():
            self.assertEqual(self.by_id[action_id]["runtime"], runtime, action_id)

    def test_schema_and_provenance_per_row(self):
        """逐行 schema 校验 + provenance 在册（reviewed_at + license + verified_in 溯源）。"""
        self.assertEqual(skillspec.validate_action_registry(self.doc), [])
        for action_id in E02_WHITELIST:
            prov = self.by_id[action_id].get("provenance")
            self.assertIsInstance(prov, dict, action_id)
            self.assertTrue(prov.get("reviewed_at"), action_id)
            self.assertTrue(prov.get("license"), action_id)
            self.assertTrue(prov.get("verified_in"), action_id)

    def test_policy_action_id_mapped_to_catalog(self):
        """policy_action_id 全部映射 action_catalog 既有行（planner 只见 policy 面）。"""
        catalog = yaml.safe_load(
            (REPO / "config" / "orchestration" / "action_catalog.yaml")
            .read_text(encoding="utf-8"))
        catalog_ids = {row["action_id"] for row in catalog.get("actions", [])}
        for action_id in E02_WHITELIST:
            self.assertIn(self.by_id[action_id]["policy_action_id"], catalog_ids,
                          action_id)

    def test_argv_discipline_per_row(self):
        """argv 数组纪律逐行断言：占位符整元素 + 首元素 {python} + script 占位符在位。"""
        for action_id in E02_WHITELIST:
            argv = self.by_id[action_id]["argv_template"]
            self.assertIsInstance(argv, list)
            self.assertTrue(argv)
            self.assertEqual(argv[0], "{python}", action_id)
            self.assertIn("{script}", argv, action_id)
            for element in argv:
                if "{" in element:
                    self.assertRegex(element, r"^\{[a-z][a-z0-9_]*\}$", action_id)

    def test_script_refs_exist_in_repo(self):
        """script_ref 指向仓内存在的脚本（执行器 script_ref 存在性纪律 · fail-closed 前置）。"""
        for action_id in E02_WHITELIST:
            ref = self.by_id[action_id]["script_ref"]
            path = pathlib.Path(ref)
            path = path if path.is_absolute() else (REPO / ref)
            self.assertTrue(path.is_file(), f"{action_id}: {ref}")

    def test_output_record_type_and_adapter_per_row(self):
        """output_schema.record_type + evidence_adapter 逐行在册（传统向量记录面单源）。"""
        for action_id in E02_WHITELIST:
            row = self.by_id[action_id]
            self.assertIn("record_type", row.get("output_schema", {}), action_id)
            self.assertTrue(row.get("evidence_adapter"), action_id)

    def test_pivot_ssh_expand_argv_positive_and_negative(self):
        """pivot_ssh expand_argv 实弹：合法绑定整值展开成功；元字符值 fail-closed。"""
        from glue import actions
        argv = actions.expand_argv("credentials.pivot_ssh", {
            "python": pathlib.Path(sys.executable).as_posix(),   # Windows 反斜杠 ∈ 拒绝集
            "script": (REPO / "tests" / "fixtures" / "ad_stub_tool.py").as_posix(),
            "scenario": "pivot_ssh_probe", "target_ref": "adlab_dc01",
            "target_path": (REPO / "config" / "targets"
                            / "adlab_dc01.local.yaml").as_posix(),
            "exchange_dir": "x", "budget_seconds": "60",
        }, self.doc)
        self.assertIsInstance(argv, list)
        self.assertTrue(all(isinstance(x, str) for x in argv))
        with self.assertRaises(actions.ActionError):
            actions.expand_argv("credentials.pivot_ssh", {
                "python": pathlib.Path(sys.executable).as_posix(), "script": "s.py",
                "scenario": "a; rm -rf x", "target_ref": "t",
                "target_path": "tp", "exchange_dir": "x", "budget_seconds": "60",
            }, self.doc)

    def test_tier_promotion_via_skill_validate_blocked(self):
        """T0 晋升拦截：skill 引用白名单动作并声明 allowed_tiers=("T0",) →
        SKILL_ACTION_TIER_FORBIDDEN（全 T1 零晋升红线的校验器面承载）。"""
        spec = {
            "schema_version": 1, "skill": "t1_probe", "version": "1.0.0",
            "provenance": {"ported_from": "unit-test", "reviewed_at": "2026-12-29"},
            "params": {},
            "procedures": [
                {"id": "proc_main",
                 "applies_to": {"surface_types": ["network_infra"],
                                "capabilities": ["probe"]},
                 "entry_requirements": ["signed_scope"],
                 "proof_requirements": ["answer"],
                 "steps": [{"id": "scan", "depends_on": [],
                            "action_ref": "host.service_scan", "params": {}}],
                 "fallback_procedures": [], "timebox_ratio": 1.0},
            ],
        }
        codes = _codes(skillspec.validate_skill_spec(
            spec, registry_doc=self.doc, allowed_tiers=("T0",),
            known_verifiers=frozenset({"observation_match"})))
        self.assertIn("SKILL_ACTION_TIER_FORBIDDEN", codes)
        # 反向：T1 允许面通过（同一引用在 allowed_tiers=("T0","T1") 下无 tier 错误）
        codes_t1 = _codes(skillspec.validate_skill_spec(
            spec, registry_doc=self.doc, allowed_tiers=("T0", "T1"),
            known_verifiers=frozenset({"observation_match"})))
        self.assertNotIn("SKILL_ACTION_TIER_FORBIDDEN", codes_t1)


if __name__ == "__main__":
    unittest.main()
