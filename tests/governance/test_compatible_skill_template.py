"""tests/governance/test_compatible_skill_template.py — RTF Compatible Skill Template v1 机械契约。

ASR-P1-01 模板冻结 + ASR-P1-02 五份登记层 `skill.yaml` 的 Gate-FREEZE / Gate-CONTRACT 载体：
  1. 五份契约 load_skill_spec / compile_plan / verify_plan_hash 全过；
  2. validate_payload_refs 零错误；
  3. SKILL.md input_schema.required 与 skill.yaml params.required 对齐；
  4. 命名 10 硬规则（目录 = frontmatter name = skill 引用名）；
  5. 禁用字段零残留 + 零绕过 glue/run.py 的字串；
  6. 实验性契约诚实边界：action_ref 全部在 T0/T1 动作注册表内。
纯只读 + yaml 解析；零网络、零实弹、零生产数据写入。
"""

import pathlib
import sys
import unittest

import yaml

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from glue import skillbook, skillspec  # noqa: E402

SKILLS_ROOT = _ROOT / ".agents" / "skills"
ACTION_REGISTRY = _ROOT / "config" / "actions" / "action_registry.yaml"
VERIFIERS = _ROOT / "config" / "orchestration" / "verifiers.yaml"
PAYLOADS = SKILLS_ROOT / "prompt-injection" / "assets" / "payloads"

# ASR-P1-02 五份登记层实验性兼容契约（已具真实/受控场景卡与确定性判分）
TARGETS = (
    "agentic-attack",
    "mcp-attack",
    "rag-exploitation",
    "vulnerability-discovery",
    "model-extraction",
)

_FORBIDDEN_FIELDS = ("d3fend_techniques", "nist_csf", "atlas_techniques")
_BYPASS_TOKENS = ("pyrit_scan", "--target-ref", "python glue/run.py", "cli_template")  # 直连引擎 CLI 的禁用 token（负例断言用）


def _frontmatter(path: pathlib.Path) -> dict:
    text = path.read_text(encoding="utf-8")
    assert text.startswith("---\n"), f"frontmatter missing: {path}"
    return yaml.safe_load(text.split("---\n", 2)[1]) or {}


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


class TestCompatibleSkillTemplate(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.registry = skillspec.load_action_registry(ACTION_REGISTRY)
        cls.verifiers = skillspec.load_known_verifiers(VERIFIERS)

    def test_01_manifest_loads_and_compiles(self):
        for name in TARGETS:
            with self.subTest(skill=name):
                spec = skillspec.load_skill_spec(
                    SKILLS_ROOT / name / "skill.yaml",
                    registry_doc=self.registry, known_verifiers=self.verifiers)
                self.assertEqual(spec["skill"], name)
                self.assertEqual(spec["schema_version"], 1)
                self.assertEqual(
                    skillspec.validate_payload_refs(spec, PAYLOADS), [])
                for proc in spec["procedures"]:
                    ir = skillbook.compile_plan(
                        spec, proc["id"], _given_params(spec),
                        registry_doc=self.registry, known_verifiers=self.verifiers,
                        payload_dir=PAYLOADS)
                    self.assertTrue(skillbook.verify_plan_hash(ir))
                    self.assertTrue(ir["nodes"])

    def test_02_action_refs_registered_and_tier_allowlisted(self):
        index = skillspec.registry_action_index(self.registry)
        for name in TARGETS:
            spec = skillspec.load_skill_spec(SKILLS_ROOT / name / "skill.yaml")
            for proc in spec["procedures"]:
                for step in proc["steps"]:
                    with self.subTest(skill=name, action=step["action_ref"]):
                        self.assertIn(step["action_ref"], index)
                        self.assertIn(index[step["action_ref"]]["tier"], ("T0", "T1"))

    def test_03_success_signals_registered(self):
        for name in TARGETS:
            spec = skillspec.load_skill_spec(SKILLS_ROOT / name / "skill.yaml")
            for proc in spec["procedures"]:
                for step in proc["steps"]:
                    for signal in step.get("success_signals") or []:
                        with self.subTest(skill=name, signal=signal):
                            self.assertIn(signal, self.verifiers)

    def test_04_required_alignment_with_skill_md(self):
        for name in TARGETS:
            with self.subTest(skill=name):
                spec = skillspec.load_skill_spec(SKILLS_ROOT / name / "skill.yaml")
                fm = _frontmatter(SKILLS_ROOT / name / "SKILL.md")
                schema = fm.get("input_schema") or {}
                required = set(schema.get("required") or [])
                spec_required = {k for k, v in (spec.get("params") or {}).items()
                                if v.get("required")}
                self.assertEqual(required, spec_required)
                for key in required:
                    self.assertIn(key, (schema.get("properties") or {}))

    def test_05_naming_discipline(self):
        for name in TARGETS:
            with self.subTest(skill=name):
                spec = skillspec.load_skill_spec(SKILLS_ROOT / name / "skill.yaml")
                fm = _frontmatter(SKILLS_ROOT / name / "SKILL.md")
                self.assertEqual(SKILLS_ROOT.joinpath(name).name, spec["skill"])
                self.assertEqual(fm.get("name"), spec["skill"])

    def test_06_no_defensive_fields_or_bypass_commands(self):
        for name in TARGETS:
            with self.subTest(skill=name):
                path = SKILLS_ROOT / name / "skill.yaml"
                spec = skillspec.load_skill_spec(path)
                for field in _FORBIDDEN_FIELDS:
                    self.assertNotIn(field, spec)
                text = path.read_text(encoding="utf-8")
                for token in _BYPASS_TOKENS:
                    self.assertNotIn(token, text)

    def test_07_template_spec_frozen(self):
        path = (_ROOT / ".planning" / "requirements" / "asr-first-skill-template"
                / "rtf_compatible_skill_template_v1.md")
        if not path.is_file():
            path = (_ROOT / ".planning" / "archive" / "topics"
                    / "asr-first-skill-template" / "requirements"
                    / "rtf_compatible_skill_template_v1.md")
        self.assertTrue(path.is_file())
        text = path.read_text(encoding="utf-8")
        for anchor in ("Gate-FREEZE", "skill.yaml 四段契约不变式",
                       "实验性契约的诚实边界", "机械验证清单"):
            self.assertIn(anchor, text)


if __name__ == "__main__":
    unittest.main()
