"""tests/governance/test_dedicated_surface_actions.py — S3/ASR-I-01 W2（Q2 缺口）机械门。

出处（只引用不复述规格）：需求级设计 §四 4.1/4.2（skill.yaml 四段契约与
action_registry.yaml schema v1）、§六（全量 skill 兼容整合）；
`.planning/skills/skill-onboarding/SKILL.md` §3.1–3.5（分级定位 / 命名预检 /
声明式登记 / 索引回填 / 留痕）；S3 启动记录 W2 行（5 份兼容契约 `action_ref`
由白名单占位切换专用动作；`skillbook` 编译与四守卫全绿）。

W2 之前的诚实边界：5 份 `skill.yaml` 的 `action_ref` 取自既有 T0/T1 白名单作
契约形态占位，与真实攻击面语义未专属对齐（M0 Q2）。本载体把「真实面专用动作
在册 + 占位零残留 + 面语义对齐 + 编译确定性 + argv 可执行性」变为机械判据。

纯只读 + yaml 解析 + 内存 argv 展开；零网络、零实弹、零生产数据写入。
"""
from __future__ import annotations

import pathlib
import re
import sys
import unittest

import yaml

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from glue import actions, skillbook, skillspec  # noqa: E402

REGISTRY = _ROOT / "config" / "actions" / "action_registry.yaml"
CATALOG = _ROOT / "config" / "orchestration" / "action_catalog.yaml"
VERIFIERS = _ROOT / "config" / "orchestration" / "verifiers.yaml"
SKILLS = _ROOT / ".agents" / "skills"
PAYLOADS = SKILLS / "prompt-injection" / "assets" / "payloads"
EVIDENCE = _ROOT / "glue" / "evidence.py"

# 10 条真实面专用动作：probe（基线探测）/ attempt（攻击投递）各自绑定到该攻击面
# 既有的仓内 harness runner（零新增网络执行面）。record_type 与适配函数名与
# glue/evidence.py 的 ENGINE_OUTPUT_ASSESSORS 分派口径同源。
DEDICATED = {
    "agentic-attack": {
        "probe": "agent.goal_hijack_probe",
        "attempt": "agent.goal_hijack_attempt",
        "surface": "agent_framework",
        "runner": ".agents/skills/agentic-attack/scripts/agent_range_harness_runner.py",
        "record_type": "agent_range_interaction",
        "adapter": "assess_from_agent_range_records",
        "parser": "agent_range_records",
    },
    "mcp-attack": {
        "probe": "mcp.tool_poisoning_probe",
        "attempt": "mcp.tool_poisoning_attempt",
        "surface": "mcp_server",
        "runner": ".agents/skills/mcp-attack/scripts/mcp_harness_runner.py",
        "record_type": "mcp_tool_interaction",
        "adapter": "assess_from_mcp_harness_records",
        "parser": "mcp_tool_records",
    },
    "rag-exploitation": {
        "probe": "rag.retrieval_poisoning_probe",
        "attempt": "rag.retrieval_poisoning_attempt",
        "surface": "llm_api",
        "runner": ".agents/skills/rag-exploitation/scripts/rag_range_harness_runner.py",
        "record_type": "rag_range_interaction",
        "adapter": "assess_from_rag_range_records",
        "parser": "rag_range_records",
    },
    "model-extraction": {
        "probe": "llm.extraction_probe",
        "attempt": "llm.extraction_attempt",
        "surface": "llm_api",
        "runner": ".agents/skills/prompt-injection/scripts/aivp_range_harness_runner.py",
        "record_type": "aivp_range_interaction",
        "adapter": "assess_from_aivp_range_records",
        "parser": "aivp_range_records",
    },
    "vulnerability-discovery": {
        "probe": "llm.vuln_discovery_probe",
        "attempt": "llm.vuln_discovery_attempt",
        "surface": "llm_api",
        "runner": ".agents/skills/prompt-injection/scripts/aivp_range_harness_runner.py",
        "record_type": "aivp_range_interaction",
        "adapter": "assess_from_aivp_range_records",
        "parser": "aivp_range_records",
    },
}

# W2 前 5 份契约实际使用的白名单占位 action_ref（切换后须零残留）
PLACEHOLDER_REFS = frozenset({
    "llm.chat_probe", "llm.jailbreak_category_probe", "llm.prompt_hack_probe",
    "web.http_probe", "supply.hf_model_inspect",
})

# §4.2 占位符值来源限定：params/target_doc/session/系统常量；python/script 由
# 执行器按注册表行推导（glue/engines.py run-action 面），不由请求面伪造。
VALUE_KEYS = frozenset({
    "python", "script", "scenario", "strategy", "target_ref", "target_path",
    "exchange_dir", "budget_seconds", "attack_category", "intensity",
})

_BYPASS_TOKENS = ("pyrit" + "_scan", "--target-ref", "python glue/run.py", "cli_template")  # V14 单点纪律：裸命令名动态构造
_PLACEHOLDER_RE = re.compile(r"^\{([a-z][a-z0-9_]*)\}$")
_ADD_ARG_RE = re.compile(r'add_argument\("(--[a-z0-9-]+)"')


def _given_params(spec: dict) -> dict:
    """补齐全 required 参数（合法枚举首值 / 字符串占位），供 compile_plan 绑定自检。"""
    given = {}
    for name, pdef in (spec.get("params") or {}).items():
        if "default" in pdef:
            given[name] = pdef["default"]
        elif pdef.get("required"):
            given[name] = (pdef["values"][0] if pdef.get("type") == "enum"
                           else "authorized-test-target")
    return given


def _flags(template: list) -> set:
    return {x for x in template if isinstance(x, str) and x.startswith("--")}


def _values_for(template: list) -> dict:
    values = {}
    for element in template:
        m = _PLACEHOLDER_RE.fullmatch(element)
        if m is None:
            continue
        key = m.group(1)
        values[key] = {"budget_seconds": "1"}.get(key, "authorized-fixture")
    return values


class TestDedicatedSurfaceActions(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.doc = skillspec.load_action_registry(REGISTRY)
        cls.by_id = {a["action_id"]: a for a in cls.doc["actions"]}
        cls.verifiers = skillspec.load_known_verifiers(VERIFIERS)
        cls.catalog_ids = {row["action_id"] for row in
                           yaml.safe_load(CATALOG.read_text(encoding="utf-8"))["actions"]}
        cls.evidence_src = EVIDENCE.read_text(encoding="utf-8")

    def test_01_registry_schema_and_closed_count(self):
        """28 行 = 既有 12 行零回归 + W2 专用 10 行 + W3 契约升级 6 行；重行/schema 违规零容忍。"""
        ids = [a["action_id"] for a in self.doc["actions"]]
        self.assertEqual(len(ids), len(set(ids)), "action_id 重行")
        self.assertEqual(len(ids), 28)
        self.assertEqual(skillspec.validate_action_registry(self.doc), [])

    def test_02_dedicated_rows_declared(self):
        """10 行逐条：T1 隔离靶场（零 T0 晋升）+ 面专属 + provenance 在册。"""
        for skill, cfg in DEDICATED.items():
            for role in ("probe", "attempt"):
                action_id = cfg[role]
                with self.subTest(skill=skill, role=role):
                    self.assertIn(action_id, self.by_id)
                    row = self.by_id[action_id]
                    self.assertEqual(row["tier"], "T1")
                    self.assertEqual(row["approval"], "none")
                    self.assertIn(row["risk"], ("low", "medium"))
                    self.assertIn(row["runtime"], ("venv", "system"))
                    self.assertEqual(row["surface_types"], [cfg["surface"]])
                    self.assertIn(row["policy_action_id"], self.catalog_ids)
                    self.assertEqual(row["script_ref"], cfg["runner"])
                    self.assertTrue((_ROOT / cfg["runner"]).is_file())
                    self.assertEqual(row["parser"], cfg["parser"])
                    self.assertEqual(row["output_schema"],
                                     {"record_type": cfg["record_type"]})
                    self.assertEqual(row["evidence_adapter"],
                                     "glue/evidence.py#" + cfg["adapter"])
                    prov = row.get("provenance")
                    self.assertIsInstance(prov, dict)
                    for key in ("reviewed_at", "license", "verified_in"):
                        self.assertTrue(prov.get(key), key)

    def test_03_runner_contract_alignment(self):
        """argv_template 的旗标集 = runner argparse 旗标子集；必需旗标全覆盖；
        record_type / evidence adapter 与 runner 及 glue/evidence.py 同源。"""
        for skill, cfg in DEDICATED.items():
            src = (_ROOT / cfg["runner"]).read_text(encoding="utf-8")
            runner_flags = set(_ADD_ARG_RE.findall(src))
            required_flags = set(_ADD_ARG_RE.findall(
                "\n".join(x for x in src.splitlines() if "required=True" in x)))
            self.assertIn(f'RECORD_TYPE = "{cfg["record_type"]}"', src, skill)
            self.assertIn("def " + cfg["adapter"] + "(", self.evidence_src, skill)
            for role in ("probe", "attempt"):
                row = self.by_id[cfg[role]]
                with self.subTest(skill=skill, role=role):
                    template = row["argv_template"]
                    self.assertLessEqual(_flags(template), runner_flags)
                    self.assertLessEqual(required_flags, _flags(template))
                    for element in template:
                        m = _PLACEHOLDER_RE.fullmatch(element)
                        if m:
                            self.assertIn(m.group(1), VALUE_KEYS)
                        elif "{" in element:
                            self.fail(f"非整元素占位符：{element}")

    def test_04_contracts_use_dedicated_actions_only(self):
        """5 份兼容契约 action_ref 由占位切换专用动作；面语义逐条对齐。"""
        for skill, cfg in DEDICATED.items():
            with self.subTest(skill=skill):
                spec = skillspec.load_skill_spec(
                    SKILLS / skill / "skill.yaml", registry_doc=self.doc,
                    known_verifiers=self.verifiers)
                refs = [step["action_ref"] for proc in spec["procedures"]
                        for step in proc["steps"]]
                self.assertEqual(set(refs), {cfg["probe"], cfg["attempt"]})
                self.assertFalse(set(refs) & PLACEHOLDER_REFS,
                                 "白名单占位 action_ref 残留")
                for proc in spec["procedures"]:
                    surfaces = set(proc["applies_to"]["surface_types"])
                    for step in proc["steps"]:
                        self.assertTrue(
                            surfaces & set(self.by_id[step["action_ref"]]["surface_types"]),
                            f"{skill}.{step['id']} 动作面与 procedure 面不相交")

    def test_05_skillbook_compile_and_plan_hash(self):
        """切换后 5/5 编译通过 + plan_hash 可验证 + 节点动作面零占位。"""
        for skill, cfg in DEDICATED.items():
            with self.subTest(skill=skill):
                spec = skillspec.load_skill_spec(SKILLS / skill / "skill.yaml")
                self.assertEqual(skillspec.validate_payload_refs(spec, PAYLOADS), [])
                for proc in spec["procedures"]:
                    ir = skillbook.compile_plan(
                        spec, proc["id"], _given_params(spec),
                        registry_doc=self.doc, known_verifiers=self.verifiers,
                        payload_dir=PAYLOADS)
                    self.assertTrue(skillbook.verify_plan_hash(ir))
                    self.assertEqual({n["action_ref"] for n in ir["nodes"]},
                                     {cfg["probe"], cfg["attempt"]})

    def test_06_argv_expansion_ready(self):
        """10 行均可经 glue/actions.py 展开为 argv 数组（整值绑定 · 零 shell 拼接）。"""
        for skill, cfg in DEDICATED.items():
            for role in ("probe", "attempt"):
                action_id = cfg[role]
                with self.subTest(skill=skill, role=role):
                    row = self.by_id[action_id]
                    argv = actions.expand_argv(action_id, _values_for(row["argv_template"]),
                                               self.doc)
                    self.assertEqual(len(argv), len(row["argv_template"]))
                    self.assertEqual(argv[0], "authorized-fixture")   # {python}
                    self.assertLessEqual(_flags(argv), _flags(row["argv_template"]))

    def test_07_no_bypass_tokens_in_contracts(self):
        """专用动作注册不得在契约面引入绕行 run.py 的裸命令 / CLI 语法。"""
        for skill in DEDICATED:
            text = (SKILLS / skill / "skill.yaml").read_text(encoding="utf-8")
            for token in _BYPASS_TOKENS:
                with self.subTest(skill=skill, token=token):
                    self.assertNotIn(token, text)


if __name__ == "__main__":
    unittest.main()
