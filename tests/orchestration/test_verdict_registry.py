# -*- coding: utf-8 -*-
"""AB-18 C5 判定词表统一 · Q5 零语义变更契约测试（红→绿）。

工单 = 2026-12-30_queue.md AB-18 行 + closed_loop_plan.md 第 3 节 AB-18 行
（L0 判据语义 / Q5 预确认「先落注册表 + 转换函数零语义变更」/ 红=五套互译漂移必拦 /
revert 单 PR；Wilson 单源收敛另走 ch00 0.4 六步拍板 → 本单零触及）。

零语义变更口径：
- 注册表 = config/verdicts.yaml（数据文件，零 glue 模块边——V1 边集零触碰）；
- 转换函数落既有模块 glue/evidence.py（消费面已在，零新增 glue.* import）；
- 只登记既有词表与注释在案的等价关系，不发明新映射；未登记对 fail-closed。

旧错必失败：注册表缺域 / 词表与源常量漂移 / 未登记对互译不 fail-closed → 必拦。
"""
from __future__ import annotations

import ast
import io
import pathlib
import unittest

try:
    import yaml
    _HAS_YAML = True
except ImportError:
    _HAS_YAML = False

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
REGISTRY = _ROOT / "config" / "verdicts.yaml"
EVIDENCE = _ROOT / "glue" / "evidence.py"

DOMAINS = ["verifier_aggregate", "retest_three_state", "finding_admission",
           "node_outcome", "run_exit_code"]

# 五套词表的源常量（单一出处 = 各 glue 模块；注册表必须逐项一致 = 互译漂移必拦）
SOURCE_VOCAB = {
    "verifier_aggregate": ["PASS", "FAIL", "PARTIAL"],
    "retest_three_state": ["Verified", "Unstable", "Needs review"],
    "finding_admission": ["effective", "partial"],
    "node_outcome": ["verified", "near_miss", "semantic_failure", "detected",
                     "infra_failure", "decoy", "drift"],
    "run_exit_code": {"OK": 0, "DENIED": 2, "BUDGET": 3, "FAILED": 4},
}

# 注释在案的既有等价对（零语义变更 = 仅登记既有关系，禁发明映射）。
# 唯一在案对：retest "Verified" ≡ 节点结局 "verified"（同字面同义「验证成功」；
# 依据 = evidence.py §6.4「Verified 自动满足验证成功」+ 687 行 verification == _VERIFICATION_PASS）。
# Unstable/Needs review 与 finding_admission 无在案等价（V6 准入明文「一律排除」→ 不登记）。
KNOWN_EQUIVALENCES = [
    {"from_domain": "retest_three_state", "value": "Verified",
     "to_domain": "node_outcome", "target": "verified",
     "source": "evidence.py §6.4/687：Verified 自动满足验证成功（同字面同义）"},
]


def _load_registry():
    with io.open(REGISTRY, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


class TestVerdictRegistryContract(unittest.TestCase):
    """AB-18 · 注册表在位 + 五域齐 + 词表零漂移。"""

    @unittest.skipUnless(_HAS_YAML, "PyYAML required (ADR-004 pyrit venv)")
    def test_registry_exists_five_domains(self):
        """旧错必失败：注册表缺失/缺域 → 红。"""
        self.assertTrue(REGISTRY.is_file(), "config/verdicts.yaml 缺失（AB-18 红笔判据）")
        reg = _load_registry()
        for dom in DOMAINS:
            self.assertIn(dom, reg.get("domains", {}), f"注册表缺域 {dom}")

    @unittest.skipUnless(_HAS_YAML, "PyYAML required (ADR-004 pyrit venv)")
    def test_registry_matches_source_vocab(self):
        """互译漂移必拦：注册表每域词表与 glue 源常量逐项一致。"""
        reg = _load_registry()["domains"]
        for dom, expect in SOURCE_VOCAB.items():
            got = reg[dom]["values"] if isinstance(reg[dom], dict) else reg[dom]
            if isinstance(expect, dict):
                self.assertEqual(got, expect, f"{dom} 词表漂移")
            else:
                self.assertEqual(sorted(got), sorted(expect), f"{dom} 词表漂移")

    @unittest.skipUnless(_HAS_YAML, "PyYAML required (ADR-004 pyrit venv)")
    def test_equivalences_registered(self):
        """既有等价对在册（零语义变更 = 只登记既有关系）。"""
        reg = _load_registry()
        eqs = reg.get("equivalences") or []
        for want in KNOWN_EQUIVALENCES:
            hit = [e for e in eqs
                   if e.get("from_domain") == want["from_domain"]
                   and e.get("value") == want["value"]
                   and e.get("to_domain") == want["to_domain"]
                   and e.get("target") == want["target"]]
            self.assertTrue(hit, f"既有等价对未登记: {want['from_domain']}:{want['value']}"
                                 f" → {want['to_domain']}:{want['target']}")

    def test_translate_function_in_evidence(self):
        """转换函数落既有模块（零新边）：evidence.py 定义 translate_verdict。"""
        tree = ast.parse(io.open(EVIDENCE, "r", encoding="utf-8").read())
        fns = [n.name for n in tree.body if isinstance(n, ast.FunctionDef)]
        self.assertIn("translate_verdict", fns,
                      "glue/evidence.py 缺 translate_verdict（AB-18 红笔判据）")
        # 零新边护栏：evidence 顶层 glue.* import 集不变（AB-18 禁新增模块依赖）
        edges = set()
        for node in tree.body:
            if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("glue."):
                edges.add(node.module.split(".", 1)[1])
        self.assertNotIn("verdict_registry", edges, "禁新增 glue 模块依赖（零新边口径）")

    @unittest.skipUnless(_HAS_YAML, "PyYAML required (ADR-004 pyrit venv)")
    def test_translate_known_pair_and_fail_closed(self):
        """互译行为：已登记对正确翻译；未登记对 fail-closed（禁猜测）。"""
        import importlib
        import sys
        if str(_ROOT) not in sys.path:
            sys.path.insert(0, str(_ROOT))
        ev = importlib.import_module("glue.evidence")
        self.assertEqual(
            ev.translate_verdict("Verified", "retest_three_state", "node_outcome"),
            "verified")
        # 同域规范化：值在词表内即原样返回
        self.assertEqual(
            ev.translate_verdict("PASS", "verifier_aggregate", "verifier_aggregate"), "PASS")
        with self.assertRaises(Exception):
            ev.translate_verdict("Needs review", "retest_three_state", "node_outcome")


if __name__ == "__main__":
    unittest.main()
