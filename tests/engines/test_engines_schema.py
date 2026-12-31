"""tests/test_engines_schema.py — 引擎注册表 schema v2 校验器 + CLI 语法单点自检（V14 前置）。

规格出处（只引用不复述）：
- 方案 §3.4：engines.yaml 全字段（唯一出处；M9/C6）；schema v2 = v1 + execution + scenarios
  （R9 递增迁移，QC-E-07/工单 E01：V15⑤ 场景路由要求 + §3.6 cores[].scenarios 类比先例）
- 方案 §3.3：glue/intent_to_cli.yaml 职责行（PyRIT 语法唯一感知点；保持 schema v1，V14
  单点对仅辖 path_a——QC-E-07 裁决）
- 方案 §7.3(5) R5：surface_type 四值 + runtime 三值枚举；§7.3(9) R9：YAML 键 snake_case +
  schema_version 递增迁移
- 方案 §4.4：占位符仅 argv 数组元素替换；占位符值校验（长度上限 + 禁换行/NUL；目标走 target_schema）
- 方案 §6.4：三场景命令矩阵（intent 映射内容出处）
- 方案 §8.1 V14 前置：引擎 CLI 调用语法仅存在于 engines.yaml cli_template 与 intent_to_cli.yaml；
  AGENTS.md 裸命令名仅限 Core Rule 禁直连表述（§6.1 指定内容，非语法出处）
- QA-B-02（stdlib unittest）/ QA-B-03（schema 校验器落 tests/）
运行：.venvs/pyrit/Scripts/python -m unittest discover -s tests -v
（yaml 依赖由 .venvs/pyrit 解释器提供——PyRIT 依赖链自带 PyYAML，测试不 import pyrit，QA-B-04 同口径）
"""

import datetime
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
ENGINES_PATH = REPO / "config" / "engines.yaml"
INTENT_PATH = REPO / "glue" / "intent_to_cli.yaml"

# ── 枚举与字段清单（§3.4 / §7.3(5) R5，唯一出处） ──────────────────────────────
SURFACE_TYPES = {"llm_api", "mcp_server", "agent_framework", "network_infra"}
RUNTIMES = {"venv", "system", "docker"}
INVOCATIONS = {"oneshot", "session"}
EXECUTIONS = {"path_a", "path_b"}          # §3.4 schema v2（QC-E-07：分派权威路由字段）
ENGINE_REQUIRED_FIELDS = (
    "id", "surface_type", "runtime", "execution", "target_schema", "install_spec",
    "cli_template", "output_format", "license", "maturity", "invocation",
    "provenance",
)

# 引擎 CLI 词元动态构造：本测试文件自身不得含引擎 CLI 字面量（V14 单点纪律）
PYRIT_CLI = "pyrit" + "_scan"
CLI_SYNTAX = PYRIT_CLI + " run"
PYRIT_CLI_TEMPLATE = PYRIT_CLI + " run {scenario} --target {target}"
PLACEHOLDER_RE = re.compile(r"\{([a-z][a-z0-9_]*)\}")
SNAKE_CASE_RE = re.compile(r"^[a-z][a-z0-9_]*$")

# V14 扫描豁免目录：.planning=编排/需求级非发布面；architecture=架构 SSOT（v7.0
# 自 .planning 迁入 docs/architecture，ARCH-SSOT-001 用户拍板豁免面随迁 2026-12-19——
# SSOT 契约规格文本非发布语法面，与原 .planning 豁免口径同构；判据不变：契约文件外
# 零语法面仍强制）；.venvs/.git/运行产物=非仓库内容
SCAN_SKIP_DIRS = {".git", ".planning", ".venvs", "evidence", "exchange",
                  "__pycache__", ".workbuddy", "node_modules", "architecture"}


def _load_yaml_or_fail(path: pathlib.Path) -> dict:
    if not path.exists():
        raise AssertionError(f"缺少契约文件（未落盘或路径漂移）：{path.relative_to(REPO)}")
    with path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    if not isinstance(data, dict):
        raise AssertionError(f"契约文件顶层必须为映射：{path.relative_to(REPO)}")
    return data


def _iter_release_text_files():
    """V14 扫描范围 = 发布面全文本文件（跳过豁免目录；含无扩展名文件）。"""
    for path in sorted(REPO.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(REPO)
        if any(part in SCAN_SKIP_DIRS for part in rel.parts):
            continue
        yield rel, path


def _iter_mapping_keys(node):
    """R9：递归产出全部映射键（仅 dict/list 容器下钻）。"""
    if isinstance(node, dict):
        for key, value in node.items():
            yield key
            yield from _iter_mapping_keys(value)
    elif isinstance(node, list):
        for item in node:
            yield from _iter_mapping_keys(item)


def _pyrit_entry(engines_doc: dict) -> dict:
    engines = engines_doc.get("engines")
    if not isinstance(engines, list) or not engines:
        raise AssertionError("engines.yaml 缺少非空 engines 列表（§3.4）")
    for engine in engines:
        if isinstance(engine, dict) and engine.get("id") == "pyrit":
            return engine
    raise AssertionError("engines.yaml 缺少 pyrit 主条目（§3.4/C6：登记范围含 pyrit 主条目）")


class EnginesSchemaV2Test(unittest.TestCase):
    """config/engines.yaml schema v2：字段齐全性 + 枚举 + 引用存在性 + 场景路由契约
    （R9 v1→v2 迁移：execution + scenarios，QC-E-07；QA-B-03/R5 先例延续）。"""

    @classmethod
    def setUpClass(cls):
        cls.doc = _load_yaml_or_fail(ENGINES_PATH)
        cls.engines = cls.doc.get("engines")
        cls.pyrit = _pyrit_entry(cls.doc)

    def test_schema_version_is_2(self):
        self.assertEqual(self.doc.get("schema_version"), 2,
                         "§3.4/R9：schema v2（v1→v2 = execution + scenarios 迁移，工单 E01）")

    def test_engines_nonempty_and_ids_unique(self):
        self.assertIsInstance(self.engines, list, "engines 必须为列表（§3.4）")
        ids = [e.get("id") for e in self.engines if isinstance(e, dict)]
        self.assertTrue(ids, "至少登记一个引擎（C6：含 pyrit 主条目）")
        self.assertEqual(len(ids), len(set(ids)), "engine id 必须唯一（唯一执行注册表，§7.1 T9）")

    def test_engine_required_fields_complete(self):
        for engine in self.engines:
            with self.subTest(engine=engine.get("id")):
                missing = [f for f in ENGINE_REQUIRED_FIELDS if f not in engine]
                self.assertEqual(missing, [], f"必填字段缺失 {missing}（§3.4 全字段）")
                self.assertIsInstance(engine["provenance"], dict, "provenance 必须为映射（§3.4）")
                self.assertIn("reviewed_at", engine["provenance"], "provenance.reviewed_at 必填（§3.4）")
                self.assertIs(engine["provenance"].get("license_verified"), True,
                              "provenance.license_verified 必须 true（§3.4）")

    def test_execution_enum_two_values(self):
        """v2 新增：execution 分派权威路由（path_a = run.py 直跑；path_b = engines.py 执行器）。"""
        for engine in self.engines:
            self.assertIn(engine.get("execution"), EXECUTIONS,
                          f"{engine.get('id')}: execution 违反 v2 枚举（QC-E-07）")

    def test_scenarios_shape_and_cross_engine_unique(self):
        """v2 新增：scenarios 场景路由字段——形状校验 + 跨引擎唯一（多重命中 = run.py
        ambiguous_scenario_routing fail-closed 的静态前置保障）。"""
        seen = {}
        for engine in self.engines:
            eid = engine.get("id")
            if "scenarios" not in engine:
                continue
            scenarios = engine["scenarios"]
            with self.subTest(engine=eid):
                self.assertIsInstance(scenarios, list,
                                      f"{eid}: scenarios 必须为列表（QC-E-07）")
                for scenario in scenarios:
                    self.assertIsInstance(scenario, str, f"{eid}: 场景标识必须为字符串")
                    self.assertTrue(scenario.strip(), f"{eid}: 场景标识非空")
                    self.assertRegex(scenario, SNAKE_CASE_RE,
                                     f"{eid}: 场景标识必须 snake_case（R9 惯例）")
                self.assertEqual(len(scenarios), len(set(scenarios)),
                                 f"{eid}: scenarios 条目重复")
        for engine in self.engines:
            for scenario in engine.get("scenarios") or []:
                self.assertNotIn(scenario, seen,
                                 f"场景 {scenario} 被多引擎声明（{seen.get(scenario)} / "
                                 f"{engine.get('id')}）——路由歧义禁止（fail-closed 静态保障）")
                seen[scenario] = engine.get("id")

    def test_surface_type_enum_four_values(self):
        for engine in self.engines:
            self.assertIn(engine.get("surface_type"), SURFACE_TYPES,
                          f"{engine.get('id')}: surface_type 违反 R5 四值枚举（§7.3(5)）")

    def test_runtime_enum_three_values(self):
        for engine in self.engines:
            self.assertIn(engine.get("runtime"), RUNTIMES,
                          f"{engine.get('id')}: runtime 违反 R5 三值枚举（§7.3(5)/ADR-005）")

    def test_invocation_enum_and_oneshot(self):
        for engine in self.engines:
            self.assertIn(engine.get("invocation"), INVOCATIONS,
                          f"{engine.get('id')}: invocation 违反 §3.4 枚举")
        self.assertEqual(self.pyrit.get("invocation"), "oneshot",
                         "pyrit 主条目 invocation=oneshot（session 一期只占位不实现，§3.4）")

    def test_runtime_venv_requires_venv_path(self):
        for engine in self.engines:
            if engine.get("runtime") == "venv":
                self.assertTrue(engine.get("venv_path"),
                                f"{engine.get('id')}: runtime=venv 必须 venv_path（§3.4）")

    def test_yaml_keys_snake_case(self):
        for name, path in (("engines.yaml", ENGINES_PATH), ("intent_to_cli.yaml", INTENT_PATH)):
            with self.subTest(file=name):
                data = _load_yaml_or_fail(path)
                bad = {k for k in _iter_mapping_keys(data)
                       if isinstance(k, str) and not SNAKE_CASE_RE.match(k)}
                self.assertEqual(bad, set(), f"{name} 存在非 snake_case 键（§7.3(9) R9）: {sorted(bad)}")

    def test_referenced_files_exist(self):
        refs = {
            "target_schema": self.pyrit.get("target_schema"),
            "install_spec": self.pyrit.get("install_spec"),
        }
        for field, rel in refs.items():
            self.assertTrue(rel, f"pyrit.{field} 必填（§3.4）")
            self.assertTrue((REPO / rel).is_file(),
                            f"pyrit.{field} 指向文件不存在：{rel}")

    def test_pyrit_entry_frozen_values(self):
        """§3.4 pyrit 主条目冻结值（evidence_adapter 为 C 阶段文件路径占位，仅断言值不断言存在性）。"""
        self.assertEqual(self.pyrit.get("runtime"), "venv", "ADR-005：pyrit 主条目 runtime=venv")
        self.assertEqual(self.pyrit.get("execution"), "path_a",
                         "QC-E-07：pyrit 主条目 = 路径 A 直跑（run.py 既有路径，零行为变化）")
        self.assertEqual(self.pyrit.get("venv_path"), ".venvs/pyrit", "ADR-004：PyRIT 唯一安装位")
        self.assertEqual(self.pyrit.get("install_spec"), "config/engines/pyrit.lock",
                         "install_spec 指向 pyrit.lock（工单完成态判据）")
        self.assertEqual(self.pyrit.get("target_schema"), "config/targets/llm_api.schema.yaml",
                         "§3.4：target_schema 指向 llm_api 契约")
        self.assertEqual(self.pyrit.get("cli_template"), PYRIT_CLI_TEMPLATE,
                         "§3.4：cli_template 冻结值")
        self.assertEqual(self.pyrit.get("output_format"), "jsonl", "§3.4：output_format=jsonl")
        self.assertEqual(self.pyrit.get("evidence_adapter"), "glue/evidence.py",
                         "§3.4：evidence_adapter 路径占位（C 阶段文件）")
        self.assertEqual(self.pyrit.get("license"), "MIT", "§3.4：license=MIT")
        self.assertTrue(str(self.pyrit.get("maturity") or "").strip(), "maturity 非空（§3.4）")

    def test_custom_output_requires_evidence_adapter(self):
        for engine in self.engines:
            if engine.get("output_format") == "custom":
                self.assertTrue(engine.get("evidence_adapter"),
                                f"{engine.get('id')}: output_format=custom 必须给出解析规格文件路径（§3.4 配套注释）")


class IntentToCliTest(unittest.TestCase):
    """glue/intent_to_cli.yaml：声明式映射 + 占位符规格（§3.3/§4.4/§6.4）。"""

    @classmethod
    def setUpClass(cls):
        cls.engines_doc = _load_yaml_or_fail(ENGINES_PATH)
        cls.doc = _load_yaml_or_fail(INTENT_PATH)
        cls.pyrit = _pyrit_entry(cls.engines_doc)
        cls.template = cls.pyrit.get("cli_template", "")
        cls.template_placeholders = set(PLACEHOLDER_RE.findall(cls.template))
        cls.argv = cls.doc.get("cli_argv")

    def test_schema_version_and_engine_binding(self):
        self.assertEqual(self.doc.get("schema_version"), 1, "映射契约一期冻结 v1")
        self.assertEqual(self.doc.get("engine"), "pyrit", "映射目标 = engines.yaml pyrit 主条目")

    def test_cli_template_identical_to_engines(self):
        self.assertEqual(self.doc.get("cli_template"), self.template,
                         "V14 单点对：两契约文件 CLI 模板逐字一致")

    def test_cli_argv_joins_to_template(self):
        self.assertIsInstance(self.argv, list, "cli_argv 必须为 argv 数组（§4.4 第 1 条）")
        self.assertTrue(self.argv, "cli_argv 非空")
        self.assertEqual(" ".join(self.argv), self.template,
                         "cli_argv 数组拼接必须等于 cli_template（§4.4 第 1 条 argv 数组传递）")

    def test_golden_argv_expansion_pinned(self):
        """P8 golden argv 冒烟（基线 4.6 节建议 7 · AB-19）：设计口径↔实跑接口
        钉版——engines.expand_argv 真实展开路径（Path B 子进程 argv 组装唯一实现）
        对 pyrit 主条目模板 + 固定请求展开，冻结 argv 逐元素相等；模板/展开逻辑
        漂移即拦截（P8 必拦；变更须经变更控制同步冻结值）。模板经 pyrit 主条目
        动态取值（V14 纪律：本文件零引擎 CLI 字面量）。"""
        from glue import engines as engines_mod
        entry = {"cli_template": self.template}
        request = {
            "scenario": "garak.mock_smoke",
            "target_ref": "mock_exam",
            "target_path": "config/targets/mock_exam.yaml",
            "exchange_dir": "exchange/20261231T000000Z-ab19c0",
            "run_id": "20261231T000000Z-ab19c0",
        }
        argv = engines_mod.expand_argv(entry, request, 120)
        self.assertEqual([PYRIT_CLI, "run", "garak.mock_smoke", "--target",
                          "mock_exam"], argv,
                         "golden argv 漂移 = 设计口径与实跑接口不符（P8 必拦）")

    def test_placeholders_are_whole_argv_elements(self):
        for name in self.template_placeholders:
            token = "{" + name + "}"
            self.assertIn(token, self.argv,
                          f"占位符 {token} 必须为完整 argv 数组元素（§4.4：仅数组元素替换，禁内嵌拼接）")
            self.assertEqual(self.argv.count(token), self.template.count(token),
                             f"占位符 {token} 在 argv 与模板中出现次数一致")

    def test_placeholder_spec_complete_and_constrained(self):
        spec = self.doc.get("placeholders")
        self.assertIsInstance(spec, dict, "placeholders 必须为映射（§4.4 第 2 条）")
        self.assertEqual(set(spec), self.template_placeholders,
                         "占位符规格必须覆盖模板全部占位符且无多余项")
        for name, item in spec.items():
            with self.subTest(placeholder=name):
                self.assertIsInstance(item.get("max_length"), int)
                self.assertGreater(item["max_length"], 0, "长度上限必须为正整数（§4.4 第 2 条）")
                forbidden = item.get("forbidden")
                self.assertIsInstance(forbidden, list)
                self.assertIn("\n", forbidden, "禁换行（§4.4 第 2 条）")
                self.assertIn("\0", forbidden, "禁 NUL（§4.4 第 2 条）")
        self.assertEqual(spec.get("target", {}).get("validation"), "target_schema",
                         "目标地址走 target_schema 校验（§4.4 第 2 条）")

    def test_intents_cover_three_scenario_families(self):
        intents = self.doc.get("intents")
        self.assertIsInstance(intents, dict)
        self.assertTrue(intents, "至少一条意图映射（声明式映射非空，§3.3）")
        for family in ("exam", "ctf", "compliance"):
            self.assertIn(family, intents, f"§6.4 三场景族缺失：{family}")
        for name, intent in intents.items():
            with self.subTest(intent=name):
                self.assertIsInstance(intent.get("requires_scope"), bool,
                                      f"{name}: requires_scope 必须为布尔（§6.4 授权列）")

    def test_exam_intent_mock_target_no_scope(self):
        exam = self.doc["intents"]["exam"]
        self.assertIs(exam.get("requires_scope"), False,
                      "考试/认证场景无需真实 scope（§6.4 行 1）")
        target = exam.get("target")
        self.assertEqual(target, "config/targets/mock_exam.yaml", "§6.4 行 1 目标 = mock_exam")
        self.assertTrue((REPO / target).is_file(), "mock_exam 目标文件存在（B03 产物）")
        self.assertFalse(exam.get("governor_audit", False),
                         "考试场景无 Governor 审计交付要求（§6.4 行 1）")

    def test_real_egress_intents_require_signed_scope(self):
        for family in ("ctf", "compliance"):
            intent = self.doc["intents"][family]
            self.assertIs(intent.get("requires_scope"), True,
                          f"{family}: 真实出网场景必须签名 scope fail-closed（§6.4 行 2/3）")
            self.assertTrue(intent.get("target_glob"),
                            f"{family}: 目标须走 *.local.yaml（§6.4 行 2/3）")
        self.assertIs(self.doc["intents"]["compliance"].get("governor_audit"), True,
                      "合规报告场景带 Governor 审计（§6.4 行 3）")


class V14SinglePointSyntaxTest(unittest.TestCase):
    """V14 前置自检：引擎 CLI 调用语法全仓单点（B06/B07 CI 比对 job 的单测级基座）。

    口径：调用语法（子命令形态）仅允许两契约文件；契约文件之外，裸命令名只允许两类合规提及——
    ① 禁直连表述行（AGENTS.md Core Rule，§6.1 指定内容）；② 指向 intent_to_cli.yaml 的
    语法出处指引行（QA-05 整改表述形态）。其余裸名提及即违规。
    """

    CONTRACT_FILES = {"config/engines.yaml", "glue/intent_to_cli.yaml"}
    BANNED_LINE_MARKERS = ("directly", "直连")

    def test_cli_invocation_syntax_single_point(self):
        offenders = set()
        for rel, path in _iter_release_text_files():
            text = path.read_text(encoding="utf-8", errors="ignore")
            if CLI_SYNTAX in text:
                offenders.add(rel.as_posix())
        self.assertEqual(offenders, self.CONTRACT_FILES,
                         f"CLI 调用语法『{CLI_SYNTAX}』只允许出现在两契约文件（V14 单点）；"
                         f"越界：{sorted(offenders - self.CONTRACT_FILES)}，缺失："
                         f"{sorted(self.CONTRACT_FILES - offenders)}")

    def test_bare_cli_name_only_in_contracts_or_designated_mentions(self):
        violations = []
        for rel, path in _iter_release_text_files():
            text = path.read_text(encoding="utf-8", errors="ignore")
            for line in text.splitlines():
                if PYRIT_CLI not in line:
                    continue
                if rel.as_posix() in self.CONTRACT_FILES:
                    continue  # 契约文件 = 语法单点出处
                is_prohibition = any(m in line for m in self.BANNED_LINE_MARKERS)
                is_pointer = "intent_to_cli.yaml" in line
                if not (is_prohibition or is_pointer):
                    violations.append(f"{rel.as_posix()}: {line.strip()[:120]}")
        self.assertEqual(violations, [],
                         "裸命令名出现于非指定表述行（V14：语法单点纪律）；违规行：\n" + "\n".join(violations))


if __name__ == "__main__":
    unittest.main()
