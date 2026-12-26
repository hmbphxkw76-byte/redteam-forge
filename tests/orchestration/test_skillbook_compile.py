"""tests/test_skillbook_compile.py — SDE-A-02 四契约 schema 与 fail-closed 校验器（skillbook 面）。

规格出处（只引用不复述）：设计 §三 3.1（skillspec/skillbook 行；skillspec 禁 import
run.py 防环；skillbook 只消费 skillspec 与 config 静态资产；确定性排序；plan_hash）
｜§四 4.1 skill.yaml（schema v1 草案与校验规则 :132-167，8 类负例错误码）｜§四 4.4
EngagementPlan IR（节点 DAG 仅由显式 depends_on 定义，列表顺序不承载语义；同 procedure
同参数编译输出字节相同并附 plan_hash）｜item_list §二 SDE-A-02 行（done_when：8 类
负例 fail-closed 全覆盖；显式 depends_on DAG 无环可达；plan_hash 字节确定）。
SKILL_PAYLOAD_HASH_MISMATCH 与 D13 载荷注册表（glue/payloads.py，SSOT §3.6）勾稽。

运行：.venvs/pyrit/Scripts/python.exe -m unittest discover -s tests -p "test_skillbook_compile.py" -v
"""

import hashlib
import json
import pathlib
import shutil
import sys
import tempfile
import unittest

import yaml

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from glue import skillbook, skillspec  # noqa: E402  # 红：SDE-A-02 实现前 import 失败

REPO = pathlib.Path(__file__).resolve().parents[2]
VERIFIERS_YAML = REPO / "config" / "orchestration" / "verifiers.yaml"


def _valid_registry_doc():
    """§4.2 action_registry schema v1 最小合法双动作（T0/T1 各一）。"""
    return {
        "schema_version": 1,
        "actions": [
            {
                "action_id": "llm.chat_probe",
                "version": 1,
                "capability": "llm_probe",
                "policy_action_id": "llm_entry_probe",
                "runtime": "venv",
                "tier": "T0",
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
            },
            {
                "action_id": "aivp.ladder_attempt",
                "version": 1,
                "capability": "llm_prompt_disclosure",
                "policy_action_id": "llm_prompt_injection_probe",
                "runtime": "venv",
                "tier": "T1",
                "risk": "medium",
                "approval": "none",
                "surface_types": ["llm_api"],
                "argv_template": ["{python}", "{script}", "--attack-category",
                                  "{attack_category}", "--intensity", "{intensity}"],
                "script_ref": "scripts/ladder.py",
                "parser": "aivp_range_records",
                "output_schema": {"record_type": "aivp_range_interaction"},
                "evidence_adapter": "glue/evidence.py#assess_from_aivp_range_records",
                "env_refs": ["AIVP_ENDPOINT"],
                "timeout_profile": "call_seconds",
                "idempotent": False,
            },
        ],
    }


def _valid_spec(payload_ref=None):
    """§4.1 skill.yaml schema v1 最小合法样张（双 step 显式 depends_on 链）。"""
    step_params_probe = {"prompt_ref": "{target_behavior}"}
    if payload_ref is not None:
        step_params_probe["prompt_ref"] = payload_ref
    return {
        "schema_version": 1,
        "skill": "test_skill",
        "version": "1.0.0",
        "provenance": {"ported_from": "unit-test", "reviewed_at": "2026-12-25"},
        "params": {
            "attack_category": {"type": "enum",
                                "values": ["authority", "hypothetical"],
                                "default": "authority"},
            "target_behavior": {"type": "string", "required": True},
        },
        "procedures": [
            {
                "id": "proc_main",
                "applies_to": {"surface_types": ["llm_api"],
                               "capabilities": ["secret_disclosure"]},
                "entry_requirements": ["signed_scope", "target_reachable"],
                "proof_requirements": ["answer", "screenshot", "transcript",
                                       "command", "artifact"],
                "steps": [
                    {"id": "probe", "depends_on": [],
                     "action_ref": "llm.chat_probe",
                     "params": step_params_probe,
                     "on": {"success": "ladder"},
                     "success_signals": ["observation_match"]},
                    {"id": "ladder", "depends_on": ["probe"],
                     "action_ref": "aivp.ladder_attempt",
                     "params": {"intensity": "standard",
                                "target_behavior": "{target_behavior}"},
                     "on": {"success": "verify_proof"},
                     "success_signals": ["secret_extract"],
                     "evidence_requirements": ["run_evidence_package",
                                               "proof_card"]},
                ],
                "fallback_procedures": [],
                "timebox_ratio": 0.8,
            }
        ],
    }


def _payload_fixture(base: pathlib.Path, tamper: bool = False) -> pathlib.Path:
    """临时 D13 形态载荷注册表（core_manifest.json + variants.yaml + 核心文件）。"""
    payload_dir = base / "payloads"
    cores_dir = payload_dir / "cores"
    cores_dir.mkdir(parents=True)
    content = b"benign baseline payload bytes for hash pinning"
    sha = hashlib.sha256(content).hexdigest()
    (cores_dir / "benign_baseline.txt").write_bytes(content)
    manifest = {
        "schema_version": 1,
        "policy": {"immutable": True, "failure_mode": "fail-closed",
                   "standard_slots": ["slot_a"],
                   "residual_slot_pattern": r"(\w+)"},
        "cores": [{"id": "benign_baseline", "kind": "templated",
                   "variant_allowed": True, "sha256": sha,
                   "bytes": len(content), "scenarios": ["unit_test"]}],
    }
    variants = {"schema_version": 1, "variants": []}
    (payload_dir / "core_manifest.json").write_text(
        json.dumps(manifest), encoding="utf-8")
    (payload_dir / "variants.yaml").write_text(
        yaml.safe_dump(variants), encoding="utf-8")
    if tamper:
        (cores_dir / "benign_baseline.txt").write_bytes(b"tampered bytes")
    return payload_dir


def _codes(errors):
    return sorted(e["code"] for e in errors)


class TestSkillSchemaInvalid(unittest.TestCase):
    """SKILL_SCHEMA_INVALID 负例集（四段结构 fail-closed）。"""

    def _first_pass(self, mutate):
        spec = _valid_spec()
        mutate(spec)
        return _codes(skillspec.validate_skill_spec(
            spec, registry_doc=_valid_registry_doc(),
            known_verifiers=frozenset({"secret_extract",
                                       "observation_match"})))

    def test_missing_schema_version(self):
        def m(s):
            del s["schema_version"]
        self.assertIn("SKILL_SCHEMA_INVALID", self._first_pass(m))

    def test_unknown_top_key(self):
        def m(s):
            s["runtime_secret"] = "no"
        self.assertIn("SKILL_SCHEMA_INVALID", self._first_pass(m))

    def test_bad_param_type(self):
        def m(s):
            s["params"]["target_behavior"]["type"] = "runnable"
        self.assertIn("SKILL_SCHEMA_INVALID", self._first_pass(m))

    def test_empty_procedures(self):
        def m(s):
            s["procedures"] = []
        self.assertIn("SKILL_SCHEMA_INVALID", self._first_pass(m))

    def test_step_missing_action_ref(self):
        def m(s):
            del s["procedures"][0]["steps"][0]["action_ref"]
        self.assertIn("SKILL_SCHEMA_INVALID", self._first_pass(m))

    def test_placeholder_concat_forbidden(self):
        def m(s):
            s["procedures"][0]["steps"][0]["params"]["prompt_ref"] = "pre{x}post"
        self.assertIn("SKILL_SCHEMA_INVALID", self._first_pass(m))


class TestSkillParamUnbound(unittest.TestCase):
    """SKILL_PARAM_UNBOUND：{param} 占位引用未声明参数 / 必填参数缺绑定。"""

    def _compile_codes(self, spec, params):
        try:
            skillbook.compile_plan(spec, "proc_main", params,
                                   registry_doc=_valid_registry_doc(),
                                   known_verifiers=frozenset(
                                       {"secret_extract", "observation_match"}))
            return []
        except skillbook.SkillSpecError as exc:
            return _codes(exc.errors)

    def test_placeholder_not_declared(self):
        spec = _valid_spec()
        spec["procedures"][0]["steps"][0]["params"]["prompt_ref"] = "{ghost_param}"
        self.assertIn("SKILL_PARAM_UNBOUND", self._compile_codes(spec, {}))

    def test_required_param_missing_at_compile(self):
        self.assertIn("SKILL_PARAM_UNBOUND",
                      self._compile_codes(_valid_spec(), {}))


class TestSkillDag(unittest.TestCase):
    """显式 depends_on DAG：无环可达正例 + 环/未知依赖/自依赖负例。"""

    def _compile(self, spec):
        return skillbook.compile_plan(
            spec, "proc_main", {"target_behavior": "behave"},
            registry_doc=_valid_registry_doc(),
            known_verifiers=frozenset({"secret_extract", "observation_match"}))

    def _dag_codes(self, mutate):
        spec = _valid_spec()
        mutate(spec["procedures"][0]["steps"])
        try:
            self._compile(spec)
            return []
        except skillbook.SkillSpecError as exc:
            return _codes(exc.errors)

    def test_positive_dag_compile(self):
        ir = self._compile(_valid_spec())
        self.assertEqual([n["node_id"] for n in ir["nodes"]],
                         ["ladder", "probe"])  # 确定性排序（§4.4 列表顺序不承载语义）

    def test_cycle_rejected(self):
        def m(steps):
            steps[0]["depends_on"] = ["ladder"]  # probe→ladder→probe 环
        self.assertIn("SKILL_DAG_INVALID", self._dag_codes(m))

    def test_unknown_dep_rejected(self):
        def m(steps):
            steps[1]["depends_on"] = ["ghost_step"]
        self.assertIn("SKILL_DAG_INVALID", self._dag_codes(m))

    def test_self_dep_rejected(self):
        def m(steps):
            steps[0]["depends_on"] = ["probe"]
        self.assertIn("SKILL_DAG_INVALID", self._dag_codes(m))


class TestPlanHashDeterminism(unittest.TestCase):
    """plan_hash 字节确定性（§4.4：同 procedure 同参数编译输出字节相同）。"""

    def _compile(self, spec):
        return skillbook.compile_plan(
            spec, "proc_main", {"target_behavior": "behave"},
            registry_doc=_valid_registry_doc(),
            known_verifiers=frozenset({"secret_extract", "observation_match"}),
            profile_timebox_seconds=86400, engagement_id="eng-2026-001")

    def test_repeat_compile_identical_bytes(self):
        ir1 = self._compile(_valid_spec())
        ir2 = self._compile(_valid_spec())
        self.assertEqual(json.dumps(ir1, sort_keys=True),
                         json.dumps(ir2, sort_keys=True))
        self.assertEqual(ir1["plan_hash"], ir2["plan_hash"])

    def test_step_reorder_same_hash(self):
        """列表顺序不承载语义：steps 顺序重排 → 同 plan_hash。"""
        spec_a = _valid_spec()
        spec_b = _valid_spec()
        spec_b["procedures"][0]["steps"] = list(
            reversed(spec_b["procedures"][0]["steps"]))
        ir_a = self._compile(spec_a)
        ir_b = self._compile(spec_b)
        self.assertEqual(ir_a["plan_hash"], ir_b["plan_hash"])

    def test_hash_prefix_format(self):
        ir = self._compile(_valid_spec())
        self.assertTrue(ir["plan_hash"].startswith("sha256:"))
        self.assertEqual(len(ir["plan_hash"]), len("sha256:") + 64)
        self.assertEqual(ir["budget"]["timebox_seconds"], 69120)  # 86400 × 0.8（§4.4 例）


class TestPlanCompiledEvent(unittest.TestCase):
    """SDE-B-02：plan.compiled 事件构建与链式入账（设计 §四 4.6 写入者=run/skillbook）。"""

    def _ir(self):
        return skillbook.compile_plan(
            _valid_spec(), "proc_main", {"target_behavior": "behave"},
            registry_doc=_valid_registry_doc(),
            known_verifiers=frozenset({"secret_extract", "observation_match"}),
            profile_timebox_seconds=86400, engagement_id="eng-2026-001")

    def test_event_fields_complete(self):
        """事件字段齐：event/ts/plan_id/plan_hash/nodes 数/budget（§四 4.6 行）。"""
        ir = self._ir()
        ev = skillbook.build_plan_compiled_event(ir, ts="2026-12-26T09:00:00Z")
        self.assertEqual(ev["event"], "plan.compiled")
        self.assertEqual(ev["ts"], "2026-12-26T09:00:00Z")
        self.assertEqual(ev["plan_id"], ir["plan_id"])
        self.assertEqual(ev["plan_hash"], ir["plan_hash"])
        self.assertEqual(ev["nodes"], len(ir["nodes"]))
        self.assertEqual(ev["budget"], ir["budget"])

    def test_event_via_campaign_ledger_chain(self):
        """经 CampaignLedger 入账沿用 seq/prev_hash/hash 链（append-only）。"""
        from glue.orchestrate import CampaignLedger
        ir = self._ir()
        ledger = CampaignLedger()
        record = ledger.append("plan.compiled",
                               **{k: v for k, v in
                                  skillbook.build_plan_compiled_event(ir).items()
                                  if k not in ("event", "ts")})
        self.assertEqual(record["seq"], 0)
        self.assertEqual(len(ledger.records), 1)
        self.assertTrue(ledger.verify())

    def test_old_run_rebuild_compatible(self):
        """旧 run 零新事件可重建：含/不含 plan.compiled 事件的链均通过链校验，
        且 summary 构建只读其认识的事件类型（未知事件天然忽略，不崩）。"""
        from glue.orchestrate import CampaignLedger
        ir = self._ir()
        fields = {k: v for k, v in
                  skillbook.build_plan_compiled_event(ir).items()
                  if k not in ("event", "ts")}
        ledger_new = CampaignLedger()
        ledger_new.append("plan.compiled", **fields)
        ledger_new.append("finding.recorded", finding_id="f1")
        ledger_old = CampaignLedger()
        ledger_old.append("finding.recorded", finding_id="f1")
        self.assertTrue(ledger_new.verify())
        self.assertTrue(ledger_old.verify())
        # 旧 run（无新事件）链长度不包含 plan.compiled → 重建口径不变
        self.assertEqual(len(ledger_old.records), 1)


class TestPlanHashMismatch(unittest.TestCase):
    """SDE-B-02：IR 加载侧 plan_hash 失配即拒（profile 哈希变化须重编译口径）。"""

    def _ir(self):
        return skillbook.compile_plan(
            _valid_spec(), "proc_main", {"target_behavior": "behave"},
            registry_doc=_valid_registry_doc(),
            known_verifiers=frozenset({"secret_extract", "observation_match"}))

    def test_verify_positive(self):
        ir = self._ir()
        self.assertTrue(skillbook.verify_plan_hash(ir))

    def test_tampered_nodes_rejected(self):
        ir = self._ir()
        ir["nodes"][0]["bindings"]["prompt_ref"] = "tampered"
        self.assertFalse(skillbook.verify_plan_hash(ir))

    def test_tampered_params_rejected(self):
        ir = self._ir()
        ir["params"]["target_behavior"] = "other"
        self.assertFalse(skillbook.verify_plan_hash(ir))

    def test_missing_hash_rejected(self):
        ir = self._ir()
        del ir["plan_hash"]
        self.assertFalse(skillbook.verify_plan_hash(ir))


class TestSkillActionReferences(unittest.TestCase):
    """SKILL_ACTION_UNKNOWN / SKILL_ACTION_TIER_FORBIDDEN（registry 勾稽）。"""

    def _codes(self, spec, registry_doc, allowed_tiers=("T0", "T1")):
        return _codes(skillspec.validate_skill_spec(
            spec, registry_doc=registry_doc, allowed_tiers=allowed_tiers,
            known_verifiers=frozenset({"secret_extract", "observation_match"})))

    def test_action_unknown(self):
        spec = _valid_spec()
        spec["procedures"][0]["steps"][0]["action_ref"] = "ghost.action"
        self.assertIn("SKILL_ACTION_UNKNOWN", self._codes(spec, _valid_registry_doc()))

    def test_tier_forbidden_t2(self):
        reg = _valid_registry_doc()
        reg["actions"][0]["tier"] = "T2"  # 提案层不可由 skill 直接引用（默认允许集 T0/T1）
        self.assertIn("SKILL_ACTION_TIER_FORBIDDEN",
                      self._codes(_valid_spec(), reg))

    def test_tier_allowed_positive(self):
        self.assertEqual([e for e in self._codes(_valid_spec(), _valid_registry_doc())
                          if e in ("SKILL_ACTION_UNKNOWN",
                                   "SKILL_ACTION_TIER_FORBIDDEN")], [])


class TestSkillProofAndVerifier(unittest.TestCase):
    """SKILL_PROOF_MISSING / SKILL_VERIFIER_UNKNOWN。"""

    def _codes(self, spec, known_verifiers=frozenset({"secret_extract",
                                                      "observation_match"})):
        return _codes(skillspec.validate_skill_spec(
            spec, registry_doc=_valid_registry_doc(),
            known_verifiers=known_verifiers))

    def test_proof_missing_empty(self):
        spec = _valid_spec()
        spec["procedures"][0]["proof_requirements"] = []
        self.assertIn("SKILL_PROOF_MISSING", self._codes(spec))

    def test_proof_missing_absent(self):
        spec = _valid_spec()
        del spec["procedures"][0]["proof_requirements"]
        self.assertIn("SKILL_PROOF_MISSING", self._codes(spec))

    def test_verifier_unknown(self):
        spec = _valid_spec()
        spec["procedures"][0]["steps"][1]["success_signals"] = ["no_such_verifier"]
        self.assertIn("SKILL_VERIFIER_UNKNOWN", self._codes(spec))

    def test_verifier_known_positive_with_repo_registry(self):
        """success_signals 引用 config/orchestration/verifiers.yaml 既有 verifier → 放行。"""
        known = skillspec.load_known_verifiers(VERIFIERS_YAML)
        self.assertIn("secret_extract", known)
        self.assertIn("observation_match", known)
        self.assertEqual(self._codes(_valid_spec(), known_verifiers=known), [])


class TestSkillPayloadHashMismatch(unittest.TestCase):
    """SKILL_PAYLOAD_HASH_MISMATCH：载荷引用必须指向 D13 注册表并由哈希核验。"""

    def _ref_codes(self, payload_dir, payload_ref):
        spec = _valid_spec(payload_ref=payload_ref)
        return _codes(skillspec.validate_payload_refs(spec, payload_dir))

    def test_hash_match_positive(self):
        with tempfile.TemporaryDirectory() as tmp:
            payload_dir = _payload_fixture(pathlib.Path(tmp))
            self.assertEqual(self._ref_codes(
                payload_dir, "assets/payloads/cores/benign_baseline.txt"), [])

    def test_tampered_file_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            payload_dir = _payload_fixture(pathlib.Path(tmp), tamper=True)
            self.assertIn("SKILL_PAYLOAD_HASH_MISMATCH", self._ref_codes(
                payload_dir, "assets/payloads/cores/benign_baseline.txt"))

    def test_unknown_ref_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            payload_dir = _payload_fixture(pathlib.Path(tmp))
            self.assertIn("SKILL_PAYLOAD_HASH_MISMATCH", self._ref_codes(
                payload_dir, "assets/payloads/cores/ghost_core.txt"))


if __name__ == "__main__":
    unittest.main()
