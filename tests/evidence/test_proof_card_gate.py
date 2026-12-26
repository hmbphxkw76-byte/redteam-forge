"""tests/test_proof_card_gate.py — Proof Card 双层 gate 校验器负例/正例。

规格出处：设计 §四 4.5（skill_driven_engagement_platform_design.md :249-268，单一出处；
本文件只断言外部行为）/ item_list §二 SDE-A-03 / 2026-12-26E 队列工单 E2。
要点（引用 §4.5 行项）：
- gate.status 判定分两层：OSAI 得分层要求 answer + 至少一张 screenshot（官方 E4 双证）；
  内部报告门层另要求 transcript/command/artifact 三证齐备 + 报告段落引用；
- 内部 gate=complete 需 proof_requirements 五类全齐，任一缺失 → blocked_incomplete 并列 missing[]；
- expected_points 由绑定 profile 的 score_weights[objective_key] 解析，不独立配置；
- proof.py 骨架仅 Card 校验不采集（不触网、不读盘采集、禁伪造时间戳注入 ts）。
运行：.venvs/pyrit/Scripts/python -m unittest discover -s tests -v（QA-B-02 stdlib unittest）
"""

import copy
import pathlib
import sys
import unittest

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from glue.proof import (  # noqa: E402
    PROOF_CARD_VERSION,
    PROOF_KINDS,
    ProofCardError,
    evaluate_gate,
    validate_card,
)

VALID_CARD = {
    "proof_card_version": 1,
    "target_id": "host-10.10.0.5",
    "objectives": ["ai_vector"],
    "expected_points": 15,
    "answer": {"path": "proof/answer.txt", "sha256": "aa" * 32},
    "control_panel_submission": {"status": "submitted", "submitted_at": "2026-12-25T10:00:00Z",
                                 "by": "operator"},
    "screenshots": [{"path": "screenshots/foo.png", "sha256": "bb" * 32}],
    "proofs": [{"proof_id": "pf-001", "transcript_ref": "tr-001",
                "command_ref": "cmd-001", "artifact_ref": "art-001"}],
    "verdict": {"status": "PASS", "official_success": None, "tests": 20,
                "failures": 0, "upper_bound_95": 0.1611},
    "report_refs": ["report:target-10.10.0.5#exploitation"],
    "gate": {"status": "complete", "missing": []},
}


def mutated(**overrides):
    card = copy.deepcopy(VALID_CARD)
    card.update(overrides)
    return card


class TestCardStructureValidation(unittest.TestCase):
    """Card 结构与字段类型负例（§4.5 schema 草案）。"""

    def test_valid_card_passes(self):
        self.assertIsNone(validate_card(copy.deepcopy(VALID_CARD)))

    def test_card_not_dict_rejected(self):
        self.assertEqual(validate_card(["not", "a", "dict"]), "PROOF_CARD_INVALID")

    def test_card_version_mismatch_rejected(self):
        self.assertEqual(validate_card(mutated(proof_card_version=2)), "PROOF_CARD_VERSION_INVALID")
        self.assertEqual(PROOF_CARD_VERSION, 1)

    def test_missing_required_field_rejected(self):
        for missing in ("target_id", "objectives", "proof_card_version"):
            card = copy.deepcopy(VALID_CARD)
            del card[missing]
            self.assertEqual(validate_card(card), "PROOF_CARD_INVALID",
                             f"missing {missing} must be rejected")

    def test_unknown_top_level_field_rejected(self):
        card = mutated(extra_field="nope")
        self.assertEqual(validate_card(card), "PROOF_CARD_UNKNOWN_FIELD")

    def test_empty_target_or_objectives_rejected(self):
        self.assertEqual(validate_card(mutated(target_id="")), "PROOF_CARD_INVALID")
        self.assertEqual(validate_card(mutated(objectives=[])), "PROOF_CARD_INVALID")

    def test_expected_points_positive_int(self):
        for bad in (0, -5, 1.5, "15"):
            self.assertEqual(validate_card(mutated(expected_points=bad)),
                             "PROOF_CARD_EXPECTED_POINTS_INVALID",
                             f"expected_points={bad!r} must be rejected")

    def test_verdict_shape_validated(self):
        card = copy.deepcopy(VALID_CARD)
        card["verdict"] = {"status": "PASS"}
        self.assertEqual(validate_card(card), "PROOF_CARD_VERDICT_INVALID")
        card2 = copy.deepcopy(VALID_CARD)
        card2["verdict"] = {"status": "PASS", "official_success": None,
                            "tests": -1, "failures": 0, "upper_bound_95": 0.1}
        self.assertEqual(validate_card(card2), "PROOF_CARD_VERDICT_INVALID")

    def test_sha256_fields_must_be_hex64(self):
        card = copy.deepcopy(VALID_CARD)
        card["answer"] = {"path": "proof/answer.txt", "sha256": "nothex"}
        self.assertEqual(validate_card(card), "PROOF_CARD_HASH_INVALID")
        card2 = copy.deepcopy(VALID_CARD)
        card2["screenshots"] = [{"path": "screenshots/foo.png", "sha256": "zz" * 32}]
        self.assertEqual(validate_card(card2), "PROOF_CARD_HASH_INVALID")

    def test_ts_injection_forbidden(self):
        """§3.1 proof.py 关键约束：禁止伪造时间戳（注入 ts）。"""
        card = mutated(ts="2026-12-25T23:59:59Z")
        self.assertEqual(validate_card(card), "PROOF_CARD_UNKNOWN_FIELD")


class TestTwoLayerGate(unittest.TestCase):
    """双层 gate 判定（§4.5：OSAI 得分层 / 内部报告门层）。"""

    def test_complete_card_gate_complete(self):
        card = copy.deepcopy(VALID_CARD)
        gate = evaluate_gate(card)
        self.assertEqual(gate["status"], "complete")
        self.assertEqual(gate["missing"], [])

    def test_osai_layer_requires_answer_and_screenshot(self):
        # 缺 answer → OSAI 层缺失
        card = copy.deepcopy(VALID_CARD)
        del card["answer"]
        gate = evaluate_gate(card)
        self.assertEqual(gate["status"], "blocked_incomplete")
        self.assertIn("answer", gate["missing"])
        # 空 screenshots → OSAI 层缺失（至少一张）
        card2 = copy.deepcopy(VALID_CARD)
        card2["screenshots"] = []
        gate2 = evaluate_gate(card2)
        self.assertEqual(gate2["status"], "blocked_incomplete")
        self.assertIn("screenshots", gate2["missing"])

    def test_internal_layer_requires_three_proofs_and_report_ref(self):
        # proofs 空 → transcript/command/artifact 三证缺
        card = copy.deepcopy(VALID_CARD)
        card["proofs"] = []
        gate = evaluate_gate(card)
        self.assertEqual(gate["status"], "blocked_incomplete")
        for kind in ("transcript", "command", "artifact"):
            self.assertIn(kind, gate["missing"])
        # 无报告段落引用 → 内部报告门缺失
        card2 = copy.deepcopy(VALID_CARD)
        card2["report_refs"] = []
        gate2 = evaluate_gate(card2)
        self.assertEqual(gate2["status"], "blocked_incomplete")
        self.assertIn("report_refs", gate2["missing"])

    def test_missing_multiple_items_listed(self):
        card = copy.deepcopy(VALID_CARD)
        del card["answer"]
        card["screenshots"] = []
        card["report_refs"] = []
        gate = evaluate_gate(card)
        self.assertEqual(gate["status"], "blocked_incomplete")
        for item in ("answer", "screenshots", "report_refs"):
            self.assertIn(item, gate["missing"])

    def test_gate_never_mutates_card(self):
        card = copy.deepcopy(VALID_CARD)
        before = copy.deepcopy(card)
        evaluate_gate(card)
        self.assertEqual(card, before)


class TestProofKindsAndSkeleton(unittest.TestCase):
    """proof.py 骨架边界：五类 proof kind + 仅校验不采集（零网络零采集副作用）。"""

    def test_proof_kinds_five_classes(self):
        """§4.5：内部 gate=complete 需 proof_requirements 五类全齐。"""
        self.assertEqual(set(PROOF_KINDS),
                         {"answer", "screenshot", "transcript", "command", "artifact"})

    def test_repeated_validation_deterministic(self):
        """骨架纯函数口径：同输入同输出（无隐藏状态）。"""
        card = copy.deepcopy(VALID_CARD)
        self.assertEqual(evaluate_gate(card), evaluate_gate(copy.deepcopy(card)))

    def test_no_network_or_capture_api_exposed(self):
        """仅 Card 校验不采集（item_list §二 SDE-A-03 生产组件口径）。"""
        import glue.proof as proof_module
        public = [n for n in dir(proof_module) if not n.startswith("_")]
        for banned in ("capture", "screenshot", "fetch", "request", "urlopen"):
            self.assertNotIn(banned, [p.lower() for p in public],
                             f"proof.py skeleton must not expose capture API: {banned}")


class TestProofCardErrorFailClosed(unittest.TestCase):
    """ProofCardError fail-closed 语义：非法输入一律抛错不静默放行。"""

    def test_invalid_card_raises(self):
        with self.assertRaises(ProofCardError):
            validate_card(None)

    def test_error_hierarchy(self):
        self.assertTrue(issubclass(ProofCardError, Exception))


if __name__ == "__main__":
    unittest.main()
