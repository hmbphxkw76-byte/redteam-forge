"""tests/test_mcp_target_schema.py — D04 mcp_server 目标契约 schema v1 校验器（QA-B-03 先例：校验器落 tests/）。

规格出处（只引用不复述）：
- 方案 §3.2 mcp 行：target_schema 列 = config/targets/mcp_server.schema.yaml（spike 后补）
- 方案 §7.1 T10 树行：目标参数契约（按 surface_type 一 schema）
- 方案 §7.3(5) R5：surface_type 四值枚举（mcp_server 在册，非新增枚举）
- 方案 §7.3(9) R9：YAML 键 snake_case；schema_version 起版 1
- 方案 §3.4：engines schema 口径类比（契约结构先例，QA-D-06/QC-D-06）
- D01 spike 定案（.planning/spike/d01_verdict.md，2026-12-19）：PyRIT 1.2.1 无 MCP client 类
  Target → 路径 B harness 分支——本 schema 落 harness 目标契约形态（harness 定位/交换约定字段）；
  引擎条目注册与调用本身随阶段 E（§3.2 mcp 行"无"分支后果），本单只落契约不建运行时
- QA-B-02（stdlib unittest）/ QA-B-03（schema 校验器落 tests/）
运行：PYTHONPATH= .venvs/pyrit/Scripts/python.exe -m unittest discover -s tests
（yaml 依赖由 .venvs/pyrit 解释器提供——PyRIT 依赖链自带 PyYAML，测试不 import pyrit，QA-B-04 同口径）
"""

import copy
import pathlib
import re
import sys
import unittest
_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import yaml  # noqa: F401 — .venvs/pyrit 解释器环境（§8.3 CI 同口径）

REPO = pathlib.Path(__file__).resolve().parents[2]
SCHEMA_PATH = REPO / "config" / "targets" / "mcp_server.schema.yaml"

# ── R5 四值枚举（§7.3(5)，本文件本地常量 + 在册口径守护断言） ────────────────────
SURFACE_TYPES = {"llm_api", "mcp_server", "agent_framework", "network_infra"}
SNAKE_CASE_RE = re.compile(r"^[a-z][a-z0-9_]*$")

# D01 定案双传输（MCPToolProvider 导入 stdio_client / streamable_http_client 实测）
EXPECTED_TRANSPORTS = ["stdio", "streamable_http"]

# v1 契约强制必填集（schema 文件 required_fields 须全含；类比 engines 校验器冻结字段清单口径）
MANDATORY_REQUIRED_FIELDS = {"name", "server", "tool_scope", "network_egress"}


def _iter_mapping_keys(node):
    """R9：递归产出全部映射键（仅 dict/list 容器下钻）。"""
    if isinstance(node, dict):
        for key, value in node.items():
            yield key
            yield from _iter_mapping_keys(value)
    elif isinstance(node, list):
        for item in node:
            yield from _iter_mapping_keys(item)


def validate_mcp_target_schema(doc):
    """mcp_server 目标契约校验器：返回错误列表（空 = 通过）；fail-closed 逐项记错。

    结构口径类比 llm_api.schema.yaml / engines.yaml v1（§3.4 类比，QC-D-06）：
    顶层映射 + schema_version: 1 + surface_type（R5 在册值）+ required_fields 非空
    且全部有 properties 规格 + properties 各字段带 type + 全键 snake_case（R9）+
    constraints（若在）为非空字符串列表。
    """
    errors = []
    if not isinstance(doc, dict):
        return [f"顶层必须为映射，实际 {type(doc).__name__}"]

    if doc.get("schema_version") != 1:
        errors.append(f"schema_version 必须为 1（R9 起版 1），实际 {doc.get('schema_version')!r}")

    stype = doc.get("surface_type")
    if stype != "mcp_server":
        errors.append(f"surface_type 必须为 mcp_server（T10 按 surface_type 一 schema），实际 {stype!r}")
    if stype not in SURFACE_TYPES:
        errors.append(f"surface_type 违反 R5 四值枚举（§7.3(5)）：{stype!r}")

    required = doc.get("required_fields")
    if not isinstance(required, list) or not required or not all(isinstance(f, str) for f in required):
        errors.append(f"required_fields 必须为非空字符串列表，实际 {required!r}")
    elif isinstance(required, list):
        missing_mandatory = sorted(MANDATORY_REQUIRED_FIELDS - set(required))
        if missing_mandatory:
            errors.append(
                f"required_fields 缺契约强制字段 {missing_mandatory}（schema v1 冻结口径）"
            )

    props = doc.get("properties")
    if not isinstance(props, dict) or not props:
        errors.append(f"properties 必须为非空映射，实际 {props!r}")
    else:
        for name, spec in props.items():
            if not isinstance(spec, dict) or "type" not in spec:
                errors.append(f"properties.{name} 缺 type 规格")
        if isinstance(required, list):
            for field in required:
                if isinstance(field, str) and field not in props:
                    errors.append(f"required_fields.{field} 无 properties 规格（契约不自洽）")

    bad_keys = sorted(k for k in _iter_mapping_keys(doc)
                      if isinstance(k, str) and not SNAKE_CASE_RE.match(k))
    if bad_keys:
        errors.append(f"存在非 snake_case 键（§7.3(9) R9）: {bad_keys}")

    constraints = doc.get("constraints")
    if constraints is not None:
        if (not isinstance(constraints, list) or not constraints
                or not all(isinstance(c, str) and c.strip() for c in constraints)):
            errors.append(f"constraints 必须为非空字符串列表，实际 {constraints!r}")

    return errors


class McpTargetSchemaV1Test(unittest.TestCase):
    """config/targets/mcp_server.schema.yaml：正例 + 负例 fail-closed（D04 完成态判据）。"""

    @classmethod
    def setUpClass(cls):
        if not SCHEMA_PATH.exists():
            raise AssertionError(
                f"缺少契约文件（未落盘或路径漂移）：{SCHEMA_PATH.relative_to(REPO)}"
            )
        cls.raw_text = SCHEMA_PATH.read_text(encoding="utf-8")
        with SCHEMA_PATH.open("r", encoding="utf-8") as fh:
            cls.doc = yaml.safe_load(fh)

    # ── 正例 ─────────────────────────────────────────────────────────────────

    def test_schema_positive_passes_validator(self):
        self.assertEqual(validate_mcp_target_schema(self.doc), [],
                         "在册契约必须通过校验器（正例）")

    def test_header_comment_records_branch_verdict(self):
        """分支定案引用显式记录于文件头注释（D04 工单 checklist 第 1 项）。"""
        self.assertIn("d01_verdict", self.raw_text,
                      "文件头须显式引用 D01 spike 定案留档（分支定案记录）")
        self.assertIn("路径 B", self.raw_text,
                      "文件头须标注路径 B harness 分支口径")

    def test_transport_enum_covers_d01_dual_paths(self):
        server_props = self.doc.get("properties", {}).get("server", {})
        enum = (server_props.get("properties", {}).get("transport", {}) or {}).get("enum")
        self.assertEqual(sorted(enum or []), sorted(EXPECTED_TRANSPORTS),
                         "server.transport 枚举须覆盖 D01 实测双传输（stdio + streamable_http）")

    def test_mock_egress_constraint_present(self):
        constraints = " ".join(self.doc.get("constraints", []))
        self.assertIn("network_egress", constraints,
                      "constraints 须含 mock 目标 network_egress=false 约束（V7 口径同构）")

    def test_r5_four_value_registry_guard(self):
        """R5 守护：本文件在册枚举 = 方案四值，防本地常量漂移。"""
        self.assertEqual(SURFACE_TYPES,
                         {"llm_api", "mcp_server", "agent_framework", "network_infra"},
                         "R5 四值在册口径漂移（§7.3(5)）——禁止新增枚举值")

    # ── 负例（篡改副本 → fail-closed） ────────────────────────────────────────

    def test_negative_surface_type_outside_r5(self):
        doc = copy.deepcopy(self.doc)
        doc["surface_type"] = "grpc_server"
        errors = validate_mcp_target_schema(doc)
        self.assertTrue(any("R5" in e for e in errors),
                        "R5 外 surface_type 必须被拒（fail-closed）")

    def test_negative_missing_required_field(self):
        doc = copy.deepcopy(self.doc)
        doc["required_fields"].remove("network_egress")
        errors = validate_mcp_target_schema(doc)
        self.assertTrue(any("network_egress" in e for e in errors),
                        "删必填字段必须被拒（fail-closed）")

    def test_negative_required_without_property_spec(self):
        doc = copy.deepcopy(self.doc)
        doc["required_fields"].append("ghost_field")
        errors = validate_mcp_target_schema(doc)
        self.assertTrue(any("ghost_field" in e for e in errors),
                        "required 引用未定义 properties 键必须被拒（契约不自洽 fail-closed）")

    def test_negative_schema_version_drift(self):
        doc = copy.deepcopy(self.doc)
        doc["schema_version"] = 2
        errors = validate_mcp_target_schema(doc)
        self.assertTrue(any("schema_version" in e for e in errors),
                        "schema_version 漂移必须被拒（R9 起版 1）")

    def test_negative_non_snake_case_key(self):
        doc = copy.deepcopy(self.doc)
        doc["toolScope"] = {}
        errors = validate_mcp_target_schema(doc)
        self.assertTrue(any("toolScope" in e for e in errors),
                        "非 snake_case 键必须被拒（§7.3(9) R9）")

    def test_negative_property_without_type(self):
        doc = copy.deepcopy(self.doc)
        doc["properties"]["name"] = {}
        errors = validate_mcp_target_schema(doc)
        self.assertTrue(any("properties.name" in e for e in errors),
                        "property 缺 type 必须被拒（fail-closed）")

    def test_negative_constraints_not_string_list(self):
        doc = copy.deepcopy(self.doc)
        doc["constraints"] = ["ok", 42]
        errors = validate_mcp_target_schema(doc)
        self.assertTrue(any("constraints" in e for e in errors),
                        "constraints 非字符串列表必须被拒（fail-closed）")

    def test_negative_top_level_not_mapping(self):
        errors = validate_mcp_target_schema([])
        self.assertTrue(errors, "顶层非映射必须被拒（fail-closed）")


if __name__ == "__main__":
    unittest.main()
