"""tests/governance/test_skill_tristate.py — S3/ASR-I-01 W3（Q1 缺口）机械门。

出处（只引用不复述规格）：需求级设计 §四（三态盘点：1 实弹契约 / 10 有场景卡
与引擎路由但无契约 / 9 纯知识登记；根因 = 执行契约覆盖率 1/20）、§五（兼容性
模板扩展性：1 配置 + 1 映射）、§十二 Gate-INTEGRATE；
`.planning/skills/skill-onboarding/SKILL.md` §3.1–3.5；S3 启动记录 W3 行
（20/20 三态有据；契约覆盖提升可机械核对）。

W2 收口时现势 = 6/20 契约（prompt-injection 实弹契约 + W2 五份专用动作契约）。
W3 目标形态 = 11/20 契约（11 个有场景卡/引擎路由的技能全部补齐契约）、
0 个「有路由无契约」、9 个纯知识登记有据，且三态分类由现势资产机械派生核对。

纯只读 + yaml 解析 + 内存编译；零网络、零实弹、零生产数据写入。
"""
from __future__ import annotations

import pathlib
import sys
import unittest

import yaml

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from glue import skillbook, skillspec  # noqa: E402

SKILLS = _ROOT / ".agents" / "skills"
REGISTRY = _ROOT / "config" / "actions" / "action_registry.yaml"
CATALOG = _ROOT / "config" / "scenarios" / "catalog.yaml"
VERIFIERS = _ROOT / "config" / "orchestration" / "verifiers.yaml"
PAYLOADS = SKILLS / "prompt-injection" / "assets" / "payloads"
_ACTIVE_STAGE = _ROOT / ".planning" / "stages" / "asr-first-skill-template" / "S3"
_ARCHIVE_STAGE = (_ROOT / ".planning" / "archive" / "topics"
                  / "asr-first-skill-template" / "stages" / "S3")
_STAGE = _ACTIVE_STAGE if _ACTIVE_STAGE.is_dir() else _ARCHIVE_STAGE
TRISTATE = _STAGE / "skill_tristate_registry.yaml"
VALIDATOR = TRISTATE.with_name("validate_tristate.py")

EXPECTED_CONTRACT_COUNT = 11
EXPECTED_KNOWLEDGE_COUNT = 9

# W3 契约升级面：5 个「有场景卡/引擎路由」技能 → 执行契约。
UPGRADES = {
    "ad-domain-attack": ("host.service_scan", "ad.ldap_domain_enum"),
    "adversarial-examples": ("llm.adversarial_example_probe", "llm.adversarial_example_attempt"),
    "data-poisoning": ("llm.data_poisoning_probe", "llm.data_poisoning_attempt"),
    "infrastructure-attack-surface": ("k8s.rbac_review_read", "cloud.iam_policy_read"),
    "safety-filter-bypass": ("llm.filter_bypass_probe", "llm.filter_bypass_attempt"),
}

# W3 新增 6 条 llm_api 专用动作（3 技能 × probe/attempt），绑定既有 aivp runner。
NEW_DEDICATED = (
    "llm.adversarial_example_probe", "llm.adversarial_example_attempt",
    "llm.data_poisoning_probe", "llm.data_poisoning_attempt",
    "llm.filter_bypass_probe", "llm.filter_bypass_attempt",
)
AIVP_RUNNER = ".agents/skills/prompt-injection/scripts/aivp_range_harness_runner.py"

_FORBIDDEN_FIELDS = ("d3fend_techniques", "nist_csf", "atlas_techniques")
_BYPASS_TOKENS = ("pyrit" + "_scan", "--target-ref", "python glue/run.py", "cli_template")  # V14 单点纪律：裸命令名动态构造


def _frontmatter(path: pathlib.Path) -> dict:
    text = path.read_text(encoding="utf-8")
    assert text.startswith("---\n"), f"frontmatter missing: {path}"
    return yaml.safe_load(text.split("---\n", 2)[1]) or {}


def _given_params(spec: dict) -> dict:
    given = {}
    for name, pdef in (spec.get("params") or {}).items():
        if "default" in pdef:
            given[name] = pdef["default"]
        elif pdef.get("required"):
            given[name] = (pdef["values"][0] if pdef.get("type") == "enum"
                           else "authorized-test-target")
    return given


class TestSkillTristate(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.registry = skillspec.load_action_registry(REGISTRY)
        cls.by_id = {a["action_id"]: a for a in cls.registry["actions"]}
        cls.verifiers = skillspec.load_known_verifiers(VERIFIERS)
        cls.scenario_skills = {x["skill"] for x in
                               yaml.safe_load(CATALOG.read_text(encoding="utf-8"))["scenarios"]
                               if x.get("skill")}
        cls.dirs = sorted(p.name for p in SKILLS.iterdir()
                          if p.is_dir() and (p / "SKILL.md").is_file())
        cls.contracts = sorted(d for d in cls.dirs if (SKILLS / d / "skill.yaml").is_file())
        cls.doc = (yaml.safe_load(TRISTATE.read_text(encoding="utf-8"))
                   if TRISTATE.is_file() else {})
        cls.rows = cls.doc.get("rows", []) if isinstance(cls.doc, dict) else []
        cls.by_skill = {r.get("skill"): r for r in cls.rows if isinstance(r, dict)}

    # ── 三态登记面 ──────────────────────────────────────────────────────────
    def test_01_registry_shape_and_full_coverage(self):
        """20/20 技能逐行有据：状态、面、证据锚、ASR 理由齐备。"""
        self.assertEqual(len(self.dirs), 20, "发布面技能目录数漂移")
        self.assertEqual(self.doc.get("schema_version"), 1)
        self.assertEqual(len(self.rows), 20)
        self.assertEqual(set(self.by_skill), set(self.dirs))
        for row in self.rows:
            with self.subTest(skill=row.get("skill")):
                self.assertIn(row["state"], ("contract", "routed_no_contract",
                                             "knowledge_only"))
                self.assertTrue(row.get("surface_type"))
                self.assertTrue(row.get("asr_rationale"))
                self.assertIsInstance(row.get("evidence"), list)
                self.assertTrue(row["evidence"])
                for rel in row["evidence"]:
                    self.assertTrue((_ROOT / rel).exists(), f"证据锚不可解析: {rel}")

    def test_02_state_derived_from_live_assets(self):
        """三态由现势资产机械派生，登记面不得与事实漂移。"""
        for name in self.dirs:
            derived = ("contract" if (SKILLS / name / "skill.yaml").is_file()
                       else "routed_no_contract" if name in self.scenario_skills
                       else "knowledge_only")
            with self.subTest(skill=name):
                row = self.by_skill[name]
                self.assertEqual(row["state"], derived)
                self.assertEqual(row["surface_type"],
                                 _frontmatter(SKILLS / name / "SKILL.md")["surface_type"])

    def test_03_contract_coverage_uplift_mechanical(self):
        """6/20 → 11/20 契约覆盖提升可机械核对；有路由无契约态归零。"""
        states = [r["state"] for r in self.rows]
        self.assertEqual(len(self.contracts), EXPECTED_CONTRACT_COUNT)
        self.assertEqual(states.count("contract"), EXPECTED_CONTRACT_COUNT)
        self.assertEqual(states.count("routed_no_contract"), 0)
        self.assertEqual(states.count("knowledge_only"), EXPECTED_KNOWLEDGE_COUNT)
        self.assertTrue(set(self.contracts) <= self.scenario_skills,
                        "契约面须有场景卡/引擎路由支撑")
        self.assertEqual(set(UPGRADES) & set(self.contracts), set(UPGRADES))

    def test_04_validator_landed(self):
        """机械核对器落位（bookkeeping 层，与 S3 既有 validate_* 同型）。"""
        self.assertTrue(VALIDATOR.is_file())
        text = VALIDATOR.read_text(encoding="utf-8")
        for anchor in ("skill_tristate_registry.yaml", "catalog.yaml",
                       "action_registry.yaml", "CHECK:"):
            self.assertIn(anchor, text)

    # ── 契约升级面 ──────────────────────────────────────────────────────────
    def test_05_new_dedicated_actions_registered(self):
        """6 条新增 llm_api 专用动作：T1 / aivp runner / provenance / 旗标对齐。"""
        self.assertEqual(len(self.registry["actions"]), 28)  # 12 既有 + W2 10 + W3 6
        self.assertEqual(skillspec.validate_action_registry(self.registry), [])
        runner_src = (_ROOT / AIVP_RUNNER).read_text(encoding="utf-8")
        for action_id in NEW_DEDICATED:
            with self.subTest(action=action_id):
                self.assertIn(action_id, self.by_id)
                row = self.by_id[action_id]
                self.assertEqual(row["tier"], "T1")
                self.assertEqual(row["surface_types"], ["llm_api"])
                self.assertEqual(row["script_ref"], AIVP_RUNNER)
                self.assertEqual(row["parser"], "aivp_range_records")
                self.assertEqual(row["output_schema"],
                                 {"record_type": "aivp_range_interaction"})
                self.assertEqual(row["evidence_adapter"],
                                 "glue/evidence.py#assess_from_aivp_range_records")
                self.assertTrue(row["provenance"].get("verified_in"))
                for flag in ("--scenario", "--strategy", "--target-ref",
                             "--target-path", "--exchange", "--budget-seconds"):
                    self.assertIn(flag, row["argv_template"])
                    self.assertIn(f'add_argument("{flag}"', runner_src)

    def test_06_upgraded_contracts_reference_expected_actions(self):
        """5 份升级契约 action_ref 与注册面逐项对齐（含 network_infra 沙箱桩复用）。"""
        for name, (probe, attempt) in UPGRADES.items():
            with self.subTest(skill=name):
                spec = skillspec.load_skill_spec(
                    SKILLS / name / "skill.yaml", registry_doc=self.registry,
                    known_verifiers=self.verifiers)
                refs = {s["action_ref"] for p in spec["procedures"] for s in p["steps"]}
                self.assertEqual(refs, {probe, attempt})
                for proc in spec["procedures"]:
                    surfaces = set(proc["applies_to"]["surface_types"])
                    for step in proc["steps"]:
                        self.assertTrue(surfaces & set(self.by_id[step["action_ref"]]
                                                      ["surface_types"]))

    def test_07_all_contracts_compile_and_naming_discipline(self):
        """11/11 契约：四段 schema + 载荷引用 + 编译确定性 + 命名 10 规则 + 禁绕行。"""
        self.assertEqual(len(self.contracts), EXPECTED_CONTRACT_COUNT)
        for name in self.contracts:
            with self.subTest(skill=name):
                path = SKILLS / name / "skill.yaml"
                spec = skillspec.load_skill_spec(
                    path, registry_doc=self.registry, known_verifiers=self.verifiers)
                self.assertEqual(spec["skill"], name)
                self.assertEqual(spec["skill"],
                                 _frontmatter(SKILLS / name / "SKILL.md")["name"])
                fm = _frontmatter(SKILLS / name / "SKILL.md")
                required = set((fm.get("input_schema") or {}).get("required") or [])
                self.assertEqual(required,
                                 {k for k, v in (spec.get("params") or {}).items()
                                  if v.get("required")})
                self.assertEqual(skillspec.validate_payload_refs(spec, PAYLOADS), [])
                for field in _FORBIDDEN_FIELDS:
                    self.assertNotIn(field, spec)
                text = path.read_text(encoding="utf-8")
                for token in _BYPASS_TOKENS:
                    self.assertNotIn(token, text)
                for proc in spec["procedures"]:
                    ir = skillbook.compile_plan(
                        spec, proc["id"], _given_params(spec),
                        registry_doc=self.registry, known_verifiers=self.verifiers,
                        payload_dir=PAYLOADS)
                    self.assertTrue(skillbook.verify_plan_hash(ir))
                    self.assertTrue(ir["nodes"])

    def test_08_knowledge_only_evidence_anchors(self):
        """9 个纯知识登记技能：知识锚可解析，且未被误记为契约态。"""
        for row in self.rows:
            if row["state"] != "knowledge_only":
                continue
            with self.subTest(skill=row["skill"]):
                self.assertIn(f".agents/skills/{row['skill']}/SKILL.md", row["evidence"])
                self.assertFalse((SKILLS / row["skill"] / "skill.yaml").exists())


if __name__ == "__main__":
    unittest.main()
