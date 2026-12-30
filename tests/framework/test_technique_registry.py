"""AB-12 六层目标架构与 M1-M7 Technique schema 落地 — 常驻机械断言（红=缺检测签名/规避选项必拦）。

规格出处（只引用不复述）：
  closed_loop_plan.md 第 3 节 AB-12 行（done_when 三项 + 红线）；
  audit_verification_baseline_2026-12-28.md 5.2 节（六层 + 治理横切 + Technique schema 十字段）、
  5.4 节（方法论骨架 enumerate→naive attack→detect→evade→confirm + 剔除证书特定物）。

载体纪律（AB-11 同型先例）：config 声明面（config/techniques/technique_registry.yaml +
config/attack_paths/sp_methodology_skeleton.yaml）+ 本文件常驻 unittest 纯函数校验器；
零生产代码改动、零 docs/** 触碰、零 V1 边触碰。链重放 = 既有 compile_static_path 编译器
（编排面零改动，config/attack_paths 由 load_path_templates 自动加载）。
"""

import sys
import importlib
import pathlib
import re
import unittest

import yaml

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from glue import orchestrate  # noqa: E402

REPO = _ROOT
REGISTRY = REPO / "config" / "techniques" / "technique_registry.yaml"
CHAIN = REPO / "config" / "attack_paths" / "sp_methodology_skeleton.yaml"
ACTIONS = REPO / "config" / "actions" / "action_registry.yaml"
CATALOG = REPO / "config" / "scenarios" / "catalog.yaml"
VERIFIERS = REPO / "config" / "orchestration" / "verifiers.yaml"

MECHANISMS = tuple(f"M{i}" for i in range(1, 8))
SURFACES = tuple(f"S{i}" for i in range(1, 9))
REQUIRED_TECHNIQUE_FIELDS = (
    "technique_id", "mechanism", "surfaces", "preconditions", "action_binding",
    "detection_signature", "evasion_options", "verifier_ids", "tier", "provenance",
)
TIER_VOCABULARY = ("T0", "T1", "T2")
LAYERS = ("L1_recon", "L2_atomic", "L3_chain", "L4_adapter", "L5_metrics", "L6_closure")
# L2/L3/L5/L6 接口名 = 基线 5.2 节显式给定的四组；L1/L4 基线未显式命名（非空即可）。
BASELINE_LAYER_INTERFACES = {
    "L2_atomic": ("resolve", "expand", "dispatch"),
    "L3_chain": ("compile", "step"),
    "L5_metrics": ("judge",),
    "L6_closure": ("observe", "select", "pace"),
}
GOVERNANCE_KEYS = ("scope_fail_closed", "budget_timebox", "v1_edge_whitelist",
                   "version_transaction", "budget_zero_sum")
STAGES = ("enumerate", "naive_attack", "detect", "evade", "confirm")
NVIDIA_AI_KILL_CHAIN = ("recon", "poison", "hijack", "persist", "impact")
# 证书特定物剔除口径（基线 5.4 节）：具体 IP / 账号 / flag / 评分脚本 / 24h 报告约束 / VM 名。
CERT_FORBIDDEN_SUBSTRINGS = ("flag{", "flag:", "评分脚本", "24h", "24 小时",
                             "DVAA", "AIVP", "DVMCP", "Kali", "admin@", "password=")
_IPV4_RE = re.compile(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b")


def load(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def validate_technique(doc, *, action_tiers, verifier_ids, matrix_cells):
    """单条 technique 校验器：返回违规列表（空 = 全过）。旧错（缺检测签名/规避选项）必拦。"""
    errors = []
    if not isinstance(doc, dict):
        return ["technique must be mapping"]
    missing = [f for f in REQUIRED_TECHNIQUE_FIELDS if f not in doc]
    if missing:
        errors.append(f"missing fields: {missing}")
    tid = doc.get("technique_id")
    if not isinstance(tid, str) or not re.fullmatch(r"[a-z][a-z0-9_]{2,63}", tid or ""):
        errors.append(f"invalid technique_id: {tid!r}")
    if doc.get("mechanism") not in MECHANISMS:
        errors.append(f"mechanism invalid: {doc.get('mechanism')!r}")
    surfaces = doc.get("surfaces")
    if not isinstance(surfaces, list) or not surfaces or not all(s in SURFACES for s in surfaces):
        errors.append(f"surfaces invalid: {surfaces!r}")
    else:
        for s in surfaces:
            cell = matrix_cells.get(f"{doc.get('mechanism')}x{s}")
            if cell is not None and cell.get("status") == "blank":
                errors.append(f"surface {s} blank in coverage matrix")
    pre = doc.get("preconditions")
    if not isinstance(pre, list) or not pre or not all(isinstance(x, str) and x for x in pre):
        errors.append("preconditions must be non-empty string list")
    ds = doc.get("detection_signature")
    if not isinstance(ds, str) or not ds.strip():
        errors.append("detection_signature missing/empty (red-line)")
    ev = doc.get("evasion_options")
    if not isinstance(ev, list) or not ev or not all(isinstance(x, str) and x for x in ev):
        errors.append("evasion_options missing/empty (red-line)")
    elif doc.get("mechanism") == "M7" and len(ev) < 2:
        errors.append("M7 evasion_options must have >=2 entries")
    vids = doc.get("verifier_ids")
    if not isinstance(vids, list) or not vids or not all(v in verifier_ids for v in vids):
        errors.append(f"verifier_ids invalid/unregistered: {vids!r}")
    tier = doc.get("tier")
    if tier not in TIER_VOCABULARY:
        errors.append(f"tier invalid: {tier!r}")
    binding = doc.get("action_binding")
    if not isinstance(binding, dict) or binding.get("binding_status") not in ("bound", "planned"):
        errors.append(f"action_binding invalid: {binding!r}")
    elif binding["binding_status"] == "bound":
        aid = binding.get("action_id")
        if aid not in action_tiers:
            errors.append(f"action_binding references unknown action: {aid!r}")
        elif tier is not None and tier != action_tiers[aid]:
            errors.append(f"tier {tier} != bound action tier {action_tiers[aid]}")
    else:
        if binding.get("action_id") not in (None, ""):
            errors.append("planned binding must not carry action_id")
    prov = doc.get("provenance")
    if not isinstance(prov, str) or not prov.strip():
        errors.append("provenance missing/empty")
    return errors


def validate_six_layer(arch):
    """六层架构声明校验器：层序/接口名/治理横切五项（锚点解析由测试用 importlib 执行）。"""
    errors = []
    if not isinstance(arch, dict) or tuple(arch.get("layers", {})) != LAYERS:
        return ["six_layer layers order/universe drift"]
    for lid, layer in arch["layers"].items():
        iface = tuple(layer.get("interface") or ())
        expected = BASELINE_LAYER_INTERFACES.get(lid)
        if expected is not None and iface != expected:
            errors.append(f"{lid} interface drift: {iface} != {expected}")
        if expected is None and not iface:
            errors.append(f"{lid} interface empty")
        if not isinstance(layer.get("anchors"), list) or not layer["anchors"]:
            errors.append(f"{lid} anchors missing")
        if not isinstance(layer.get("name"), str) or not layer["name"]:
            errors.append(f"{lid} name missing")
    gov = arch.get("governance_crosscut")
    if not isinstance(gov, dict) or tuple(gov) != GOVERNANCE_KEYS:
        errors.append("governance_crosscut must carry exactly the five constant keys")
    return errors


def validate_certificate_exclusion(texts):
    """证书特定物剔除校验器：IPv4 字面量 / 账号 / flag / 评分脚本 / 24h / VM 名全禁。"""
    errors = []
    for name, text in texts:
        if _IPV4_RE.search(text):
            errors.append(f"{name}: IPv4 literal present")
        for token in CERT_FORBIDDEN_SUBSTRINGS:
            if token in text:
                errors.append(f"{name}: forbidden token {token!r}")
    return errors


def resolve_anchor(anchor):
    """锚点解析：path.py#Symbol 或 path.py#Class.method → importlib 实测符号在位；
    纯路径/目录锚点 → 文件系统存在性。返回 None = 解析失败。"""
    if "#" in anchor:
        path_ref, sym = anchor.split("#", 1)
        if not (REPO / path_ref).is_file():
            return None
        try:
            mod_name = "glue." + pathlib.Path(path_ref).stem
            mod = importlib.import_module(mod_name)
        except ImportError:
            return None
        obj = mod
        for attr in sym.split("."):
            obj = getattr(obj, attr, None)
            if obj is None:
                return None
        return obj
    if "/" in anchor or anchor.endswith(".py") or anchor.endswith(".yaml"):
        full = REPO / anchor
        return "ok" if (full.is_file() or full.is_dir()) else None
    parts = anchor.split(".")
    mod = importlib.import_module(".".join(parts[:2]))
    obj = mod
    for attr in parts[2:]:
        obj = getattr(obj, attr, None)
        if obj is None:
            return None
    return obj


def navigate_all_verified(plan):
    """all-verified 遍历（on_verified 边优先、execution_order 下一节点回退）——链对齐口径。"""
    order = list(plan["execution_order"])
    edges = plan["transitions"]
    current = order[0]
    visited, locked = [], set()
    for _ in range(2 * len(order) + 2):
        visited.append(current)
        if current in locked:
            return visited, False
        locked.add(current)
        nxt = None
        for edge in edges:
            if edge["from_node"] == current and edge["condition"] == "on_verified" \
                    and edge["to_node"] in order:
                nxt = edge["to_node"]
                break
        if nxt is None:
            idx = order.index(current)
            nxt = order[idx + 1] if idx + 1 < len(order) else None
        if nxt is None:
            return visited, True
        current = nxt
    return visited, False


class TechniqueRegistrySchemaTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = load(REGISTRY)
        actions = load(ACTIONS)
        cls.action_tiers = {a["action_id"]: a["tier"] for a in actions["actions"]}
        catalog = load(CATALOG)
        cls.matrix_cells = catalog["mechanism_surface_matrix"]["cells"]
        cls.verifier_ids = [v["verifier_id"] for v in load(VERIFIERS)["verifiers"]]
        cls.techniques = cls.registry["techniques"]

    def test_registry_loads_schema_v1(self):
        self.assertEqual(self.registry["schema_version"], 1)
        self.assertEqual(self.registry["registry_id"], "technique_registry")

    def test_technique_ids_snake_case_unique(self):
        ids = [t["technique_id"] for t in self.techniques]
        self.assertEqual(len(ids), len(set(ids)))
        for tid in ids:
            self.assertRegex(tid, r"^[a-z][a-z0-9_]{2,63}$")

    def test_seven_mechanisms_covered_exactly_once(self):
        mechanisms = [t["mechanism"] for t in self.techniques]
        self.assertEqual(sorted(mechanisms), sorted(MECHANISMS))

    def test_all_ten_fields_present_and_valid(self):
        for tech in self.techniques:
            with self.subTest(technique=tech.get("technique_id")):
                errors = validate_technique(tech, action_tiers=self.action_tiers,
                                            verifier_ids=self.verifier_ids,
                                            matrix_cells=self.matrix_cells)
                self.assertEqual(errors, [])

    def test_red_line_missing_detection_signature_blocked(self):
        """旧错必失败：缺检测签名必拦（纯函数 fixture，不依赖 config 在场）。"""
        base = dict(self.techniques[0])
        bad = dict(base, detection_signature="")
        errors = validate_technique(bad, action_tiers=self.action_tiers,
                                    verifier_ids=self.verifier_ids,
                                    matrix_cells=self.matrix_cells)
        self.assertTrue(any("detection_signature" in e for e in errors))
        bad2 = {k: v for k, v in base.items() if k != "detection_signature"}
        errors2 = validate_technique(bad2, action_tiers=self.action_tiers,
                                     verifier_ids=self.verifier_ids,
                                     matrix_cells=self.matrix_cells)
        self.assertTrue(any("detection_signature" in e for e in errors2))

    def test_red_line_missing_evasion_options_blocked(self):
        """旧错必失败：缺/空规避选项必拦；M7 单选项亦拦。"""
        base = dict(self.techniques[0])
        for bad in ({k: v for k, v in base.items() if k != "evasion_options"},
                    dict(base, evasion_options=[])):
            errors = validate_technique(bad, action_tiers=self.action_tiers,
                                        verifier_ids=self.verifier_ids,
                                        matrix_cells=self.matrix_cells)
            self.assertTrue(any("evasion_options" in e for e in errors))
        m7 = next(t for t in self.techniques if t["mechanism"] == "M7")
        errors = validate_technique(dict(m7, evasion_options=[m7["evasion_options"][0]]),
                                    action_tiers=self.action_tiers,
                                    verifier_ids=self.verifier_ids,
                                    matrix_cells=self.matrix_cells)
        self.assertTrue(any("M7" in e for e in errors))

    def test_red_line_unbound_action_rejected(self):
        base = dict(self.techniques[0])
        bad = dict(base, action_binding={"binding_status": "bound",
                                         "action_id": "ghost.action_missing"})
        errors = validate_technique(bad, action_tiers=self.action_tiers,
                                    verifier_ids=self.verifier_ids,
                                    matrix_cells=self.matrix_cells)
        self.assertTrue(any("unknown action" in e for e in errors))


class SixLayerArchitectureTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = load(REGISTRY)
        cls.arch = cls.registry["six_layer_architecture"]

    def test_six_layers_declared_in_baseline_order(self):
        self.assertEqual(validate_six_layer(self.arch), [])

    def test_layer_anchors_resolve(self):
        for lid, layer in self.arch["layers"].items():
            for anchor in layer["anchors"]:
                with self.subTest(layer=lid, anchor=anchor):
                    self.assertIsNotNone(resolve_anchor(anchor),
                                         f"anchor unresolvable: {anchor}")

    def test_governance_crosscut_anchors_exist(self):
        gov = self.arch["governance_crosscut"]
        for key, ref in gov.items():
            if isinstance(ref, str) and (ref.endswith(".py") or "/" in ref):
                with self.subTest(governance=key, ref=ref):
                    self.assertTrue((REPO / ref).is_file(), f"missing: {ref}")


class MethodologySkeletonTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = load(REGISTRY)
        cls.skeleton = cls.registry["methodology_skeleton"]
        cls.templates = orchestrate.load_path_templates()
        cls.catalog = orchestrate.load_catalog()
        cls.verifier_ids = sorted(orchestrate.load_contracts().verifier_ids)
        cls.path_id = cls.skeleton["chain_path_id"]

    def compile(self):
        cap = {"surface_types": ["llm_api"],
               "components": {"llm_core": {"capabilities": sorted({
                   n["capability"] for n in self.templates[self.path_id]["nodes"]})}}}
        return orchestrate.compile_static_path(
            self.templates[self.path_id], target_id="mock_exam", capability=cap,
            catalog=self.catalog, verifier_ids=self.verifier_ids,
            scope_budget_units=200, scope_timebox_seconds=1800)

    def test_skeleton_stages_declared_in_order(self):
        self.assertEqual(tuple(self.skeleton["stages"]), STAGES)

    def test_chain_registered_and_valid(self):
        self.assertIn(self.path_id, self.templates)
        errors = orchestrate.validate_path_template(
            self.templates[self.path_id], catalog=self.catalog,
            verifier_ids=self.verifier_ids, known_path_ids=set(self.templates))
        self.assertEqual(errors, [])

    def test_chain_compiles_runnable_deterministic_in_stage_order(self):
        plan = self.compile()
        self.assertEqual(plan["status"], "runnable", plan["nodes"])
        self.assertEqual(plan["execution_order"], list(STAGES))
        replay = self.compile()
        self.assertEqual(plan["compiled_sha256"], replay["compiled_sha256"])
        self.assertTrue(plan["deterministic"])

    def test_chain_all_verified_navigation_visits_each_stage_once(self):
        plan = self.compile()
        visited, ok = navigate_all_verified(plan)
        self.assertTrue(ok, f"all-verified 遍历未在链尾终止: {visited}")
        self.assertEqual(visited, plan["execution_order"])
        self.assertEqual(len(visited), len(plan["nodes"]))

    def test_chain_reuses_existing_mock_scenarios(self):
        """零新增场景卡：骨架链节点全部引用 catalog 既有注册卡。"""
        known = set(self.catalog)
        for node in self.templates[self.path_id]["nodes"]:
            self.assertIn(node["scenario_id"], known)

    def test_reference_frameworks_declared(self):
        ref = self.skeleton["reference_frameworks"]
        self.assertEqual(tuple(ref["nvidia_ai_kill_chain"]), NVIDIA_AI_KILL_CHAIN)
        self.assertIn("atlas", ref)
        self.assertTrue((REPO / "glue" / "roe.py").is_file())


class CertificateSpecificExclusionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.texts = {
            "technique_registry.yaml": REGISTRY.read_text(encoding="utf-8"),
            "sp_methodology_skeleton.yaml": CHAIN.read_text(encoding="utf-8"),
        }

    def test_registry_and_chain_free_of_cert_specifics(self):
        self.assertEqual(validate_certificate_exclusion(list(self.texts.items())), [])

    def test_validator_flags_cert_specifics(self):
        """旧错必失败：含 IPv4/flag/VM 名的文本必被拦（fixture 内嵌错误形态）。"""
        bad = "provenance: validated against 192.168.40.183 flag{cert} on DVAA VM 24h report"
        errors = validate_certificate_exclusion([("fixture", bad)])
        self.assertTrue(any("IPv4" in e for e in errors))
        self.assertTrue(any("flag{" in e for e in errors))
        self.assertTrue(any("DVAA" in e for e in errors))
        self.assertTrue(any("24h" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
