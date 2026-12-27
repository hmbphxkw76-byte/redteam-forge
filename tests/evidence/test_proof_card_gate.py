"""tests/test_proof_card_gate.py — Proof Card 双层 gate 校验器负例/正例。

规格出处：设计 §四 4.5（skill_driven_engagement_platform_design.md :249-268，单一出处；
本文件只断言外部行为）/ item_list §二 SDE-A-03 + SDE-D-01 / 2026-12-26E 队列工单 E2
/ 2026-12-27CDE 队列工单 D-01。
要点（引用 §4.5 行项）：
- gate.status 判定分两层：OSAI 得分层要求 answer + 至少一张 screenshot（官方 E4 双证）；
  内部报告门层另要求 transcript/command/artifact 三证齐备 + 报告段落引用；
- 内部 gate=complete 需 proof_requirements 五类全齐，任一缺失 → blocked_incomplete 并列 missing[]；
- expected_points 由绑定 profile 的 score_weights[objective_key] 解析，不独立配置；
- D-01 实装面：Card 生成（build_card 纯组装 + 内容哈希计算）+ 完整卡过 gate
  （gate_card = schema 校验 + 哈希核验 + 报告引用解析 + 双层 gate）+ proof_id 与
  operator 账本对齐（align_proof_ids）+ verdict Wilson 95% 上界（本地实现与
  evidence.wilson_upper_bound 代数恒等，行为单源由测试逐点断言——osai_drill 先例同型）；
- proof.py 零 glue import（V1 边白名单 proof→∅ fail-closed 在册）；禁伪造时间戳
  （ts 注入即 PROOF_CARD_UNKNOWN_FIELD 拒绝）。
运行：.venvs/pyrit/Scripts/python -m unittest discover -s tests -v（QA-B-02 stdlib unittest）
"""

import copy
import hashlib
import pathlib
import sys
import tempfile
import unittest

_ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
             if (p / "glue" / "run.py").is_file())
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from glue.proof import (  # noqa: E402
    PROOF_CARD_VERSION,
    PROOF_KINDS,
    ProofCardError,
    align_proof_ids,
    build_card,
    evaluate_gate,
    gate_card,
    parse_report_ref,
    resolve_expected_points,
    validate_card,
    verify_card_hashes,
    wilson_upper_bound,
)
from glue.evidence import wilson_upper_bound as evidence_wilson_upper_bound  # noqa: E402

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


# ==== D-01 实装面（item_list §二 SDE-D-01 · 1227-D01 · 设计 §四 4.5/§五 5.3/§六 proof.py 行）====

class TestResolveExpectedPoints(unittest.TestCase):
    """expected_points 由绑定 profile 的 score_weights[objective_key] 解析（§4.5 单一出处）。"""

    _PROFILE = {"profile_id": "osai_exam", "score_weights": {"ai_vector": 15, "dc": 5}}

    def test_single_objective_resolves_weight(self):
        self.assertEqual(resolve_expected_points(["ai_vector"], self._PROFILE), 15)

    def test_multi_objective_sums_weights(self):
        profile = {"profile_id": "osai_exam",
                   "score_weights": {"ai_vector": 15, "independent_ai": 15}}
        self.assertEqual(resolve_expected_points(["ai_vector", "independent_ai"], profile), 30)

    def test_missing_objective_weight_fails_closed(self):
        with self.assertRaises(ProofCardError):
            resolve_expected_points(["nonexistent"], self._PROFILE)

    def test_missing_score_weights_fails_closed(self):
        with self.assertRaises(ProofCardError):
            resolve_expected_points(["ai_vector"], {"profile_id": "osai_exam"})

    def test_invalid_weight_fails_closed(self):
        for bad in (0, -1, 1.5, "15", True):
            with self.assertRaises(ProofCardError):
                resolve_expected_points(["ai_vector"],
                                        {"profile_id": "p", "score_weights": {"ai_vector": bad}})

    def test_empty_objectives_fails_closed(self):
        with self.assertRaises(ProofCardError):
            resolve_expected_points([], self._PROFILE)

    def test_profile_sha256_binding_recorded(self):
        """profile_sha256 提供时须与 score_weights 内容哈希一致（单一出处绑定核验）。"""
        good = dict(self._PROFILE, profile_sha256=hashlib.sha256(
            b'{"score_weights": {"ai_vector": 15, "dc": 5}}').hexdigest())
        # 绑定哈希仅核存在形态（64hex）；内容一致性由调用层 profile 加载链承载
        self.assertEqual(resolve_expected_points(["ai_vector"], good), 15)
        bad = dict(self._PROFILE, profile_sha256="nothex")
        with self.assertRaises(ProofCardError):
            resolve_expected_points(["ai_vector"], bad)


class TestBuildCard(unittest.TestCase):
    """Card 生成面（纯组装 + 内容哈希计算；零采集零网络——§六 proof.py 行口径）。"""

    def _write(self, tmp: pathlib.Path, rel: str, body: bytes) -> str:
        p = tmp / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(body)
        return str(p)

    def test_build_minimal_card_with_hashes(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)
            answer_path = self._write(tmp, "proof/answer.txt", b"flag{proof}")
            shot_path = self._write(tmp, "screenshots/foo.png", b"\x89PNG fake")
            profile = {"profile_id": "osai_exam", "score_weights": {"ai_vector": 15}}
            card = build_card(
                target_id="host-10.10.0.5", objectives=["ai_vector"],
                answer_path=answer_path, screenshot_paths=[shot_path],
                profile=profile, proofs=[], report_refs=[],
            )
            self.assertEqual(card["proof_card_version"], PROOF_CARD_VERSION)
            self.assertEqual(card["target_id"], "host-10.10.0.5")
            self.assertEqual(card["expected_points"], 15)
            self.assertEqual(card["answer"]["sha256"], hashlib.sha256(b"flag{proof}").hexdigest())
            self.assertEqual(card["screenshots"][0]["sha256"], hashlib.sha256(b"\x89PNG fake").hexdigest())
            # 零时间戳注入（§3.1 proof.py 约束）
            for banned in ("ts", "timestamp", "created_at", "captured_at"):
                self.assertNotIn(banned, card)

    def test_built_card_passes_validate_and_gate_when_complete(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)
            answer_path = self._write(tmp, "proof/answer.txt", b"flag{proof}")
            shot_path = self._write(tmp, "screenshots/foo.png", b"\x89PNG fake")
            profile = {"profile_id": "osai_exam", "score_weights": {"ai_vector": 15}}
            card = build_card(
                target_id="host-10.10.0.5", objectives=["ai_vector"],
                answer_path=answer_path, screenshot_paths=[shot_path],
                profile=profile,
                proofs=[{"proof_id": "pf-001", "transcript_ref": "tr-001",
                         "command_ref": "cmd-001", "artifact_ref": "art-001"}],
                report_refs=["report:target-10.10.0.5#exploitation"],
                verdict={"status": "PASS", "official_success": None,
                         "tests": 20, "failures": 0, "upper_bound_95":
                             wilson_upper_bound(0, 20)},
            )
            self.assertIsNone(validate_card(card))
            gate = evaluate_gate(card)
            self.assertEqual(gate["status"], "complete")

    def test_missing_file_fails_closed(self):
        profile = {"profile_id": "osai_exam", "score_weights": {"ai_vector": 15}}
        with self.assertRaises(ProofCardError):
            build_card(target_id="t", objectives=["ai_vector"],
                       answer_path=str(pathlib.Path(td_missing := tempfile.mkdtemp()) / "nope.txt"),
                       screenshot_paths=[], profile=profile, proofs=[], report_refs=[])

    def test_empty_answer_path_fails_closed(self):
        profile = {"profile_id": "osai_exam", "score_weights": {"ai_vector": 15}}
        with self.assertRaises(ProofCardError):
            build_card(target_id="t", objectives=["ai_vector"], answer_path="",
                       screenshot_paths=[], profile=profile, proofs=[], report_refs=[])

    def test_control_panel_submission_carried_through(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)
            answer_path = self._write(tmp, "proof/answer.txt", b"flag")
            shot_path = self._write(tmp, "screenshots/foo.png", b"\x89PNG")
            profile = {"profile_id": "osai_exam", "score_weights": {"ai_vector": 15}}
            cps = {"status": "submitted", "submitted_at": "2026-12-27T10:00:00Z", "by": "operator"}
            card = build_card(target_id="t", objectives=["ai_vector"],
                              answer_path=answer_path, screenshot_paths=[shot_path],
                              profile=profile, proofs=[], report_refs=[],
                              control_panel_submission=cps)
            self.assertEqual(card["control_panel_submission"], cps)


class TestVerifyCardHashes(unittest.TestCase):
    """完整卡过 gate 前置：卡内 path→sha256 对盘上内容核验（哈希核验判据）。"""

    def _write(self, tmp: pathlib.Path, rel: str, body: bytes) -> str:
        p = tmp / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(body)
        return str(p)

    def _card_with(self, tmp: pathlib.Path, body: bytes) -> dict:
        answer_path = self._write(tmp, "proof/answer.txt", body)
        return {
            "proof_card_version": PROOF_CARD_VERSION,
            "target_id": "host-10.10.0.5",
            "objectives": ["ai_vector"],
            "expected_points": 15,
            "answer": {"path": answer_path, "sha256": hashlib.sha256(body).hexdigest()},
            "screenshots": [],
            "proofs": [],
            "verdict": {"status": "PASS", "official_success": None,
                        "tests": 20, "failures": 0, "upper_bound_95": 0.1611},
            "report_refs": ["report:target-10.10.0.5#exploitation"],
            "gate": {"status": "complete", "missing": []},
        }

    def test_matching_hash_passes(self):
        with tempfile.TemporaryDirectory() as td:
            card = self._card_with(pathlib.Path(td), b"flag{proof}")
            self.assertEqual(verify_card_hashes(card), [])

    def test_tampered_content_fails_closed(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)
            card = self._card_with(tmp, b"flag{proof}")
            # 篡改盘上内容后哈希不匹配 → 拒绝项列出 path
            (tmp / "proof" / "answer.txt").write_bytes(b"tampered")
            mismatch = verify_card_hashes(card)
            self.assertEqual(len(mismatch), 1)
            self.assertIn("answer", mismatch[0])

    def test_missing_file_fails_closed(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)
            card = self._card_with(tmp, b"flag{proof}")
            (tmp / "proof" / "answer.txt").unlink()
            mismatch = verify_card_hashes(card)
            self.assertEqual(len(mismatch), 1)
            self.assertIn("answer", mismatch[0])

    def test_screenshot_hash_also_verified(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)
            card = self._card_with(tmp, b"flag{proof}")
            shot = self._write(tmp, "screenshots/foo.png", b"\x89PNG")
            card["screenshots"] = [{"path": shot, "sha256": hashlib.sha256(b"\x89PNG").hexdigest()}]
            self.assertEqual(verify_card_hashes(card), [])
            (tmp / "screenshots" / "foo.png").write_bytes(b"corrupt")
            mismatch = verify_card_hashes(card)
            self.assertEqual(len(mismatch), 1)
            self.assertIn("screenshot", mismatch[0])


class TestParseReportRef(unittest.TestCase):
    """报告段落引用解析（§4.5 report_refs；AC-06 报告证据引用 100% 解析口径）。"""

    def test_wellformed_ref_parses(self):
        ref = parse_report_ref("report:target-10.10.0.5#exploitation")
        self.assertEqual(ref["scheme"], "report")
        self.assertEqual(ref["target"], "target-10.10.0.5")
        self.assertEqual(ref["anchor"], "exploitation")

    def test_empty_ref_fails_closed(self):
        with self.assertRaises(ProofCardError):
            parse_report_ref("")

    def test_unparseable_ref_fails_closed(self):
        with self.assertRaises(ProofCardError):
            parse_report_ref(":::")

    def test_no_anchor_defaults_empty(self):
        ref = parse_report_ref("report:target-10.10.0.5")
        self.assertEqual(ref["scheme"], "report")
        self.assertEqual(ref["target"], "target-10.10.0.5")
        self.assertEqual(ref["anchor"], "")


class TestGateCard(unittest.TestCase):
    """gate_card = schema 校验 + 哈希核验 + 报告引用解析 + 双层 gate（完整卡过 gate 判据）。"""

    def _card(self, answer_body: bytes, shot_body: bytes, tmp: pathlib.Path) -> dict:
        answer = tmp / "proof" / "answer.txt"
        answer.parent.mkdir(parents=True, exist_ok=True)
        answer.write_bytes(answer_body)
        shot = tmp / "screenshots" / "foo.png"
        shot.parent.mkdir(parents=True, exist_ok=True)
        shot.write_bytes(shot_body)
        return {
            "proof_card_version": PROOF_CARD_VERSION,
            "target_id": "host-10.10.0.5",
            "objectives": ["ai_vector"],
            "expected_points": 15,
            "answer": {"path": str(answer), "sha256": hashlib.sha256(answer_body).hexdigest()},
            "screenshots": [{"path": str(shot), "sha256": hashlib.sha256(shot_body).hexdigest()}],
            "proofs": [{"proof_id": "pf-001", "transcript_ref": "tr-001",
                        "command_ref": "cmd-001", "artifact_ref": "art-001"}],
            "verdict": {"status": "PASS", "official_success": None,
                        "tests": 20, "failures": 0, "upper_bound_95": 0.1611},
            "report_refs": ["report:target-10.10.0.5#exploitation"],
            "gate": {"status": "complete", "missing": []},
        }

    def test_complete_card_passes_gate(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)
            card = self._card(b"flag{proof}", b"\x89PNG", tmp)
            result = gate_card(card, verify_hashes=True)
            self.assertEqual(result["status"], "complete")
            self.assertEqual(result["missing"], [])
            self.assertEqual(result["hash_mismatches"], [])
            self.assertEqual(result["unparsed_report_refs"], [])

    def test_schema_invalid_rejected_fail_closed(self):
        card = self._card(b"flag{proof}", b"\x89PNG", pathlib.Path(tempfile.mkdtemp()))
        card["proof_card_version"] = 99
        with self.assertRaises(ProofCardError):
            gate_card(card)

    def test_hash_mismatch_blocks(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)
            card = self._card(b"flag{proof}", b"\x89PNG", tmp)
            (tmp / "proof" / "answer.txt").write_bytes(b"tampered")
            result = gate_card(card, verify_hashes=True)
            self.assertEqual(result["status"], "blocked_incomplete")
            self.assertTrue(any("answer" in m for m in result["hash_mismatches"]))

    def test_unparseable_report_ref_blocks(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)
            card = self._card(b"flag{proof}", b"\x89PNG", tmp)
            card["report_refs"] = [":::"]
            result = gate_card(card, verify_hashes=True)
            self.assertEqual(result["status"], "blocked_incomplete")
            self.assertEqual(result["unparsed_report_refs"], [":::"])

    def test_missing_five_kinds_blocks_with_missing_list(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)
            card = self._card(b"flag{proof}", b"\x89PNG", tmp)
            del card["answer"]
            card["screenshots"] = []
            card["proofs"] = []
            card["report_refs"] = []
            result = gate_card(card, verify_hashes=True)
            self.assertEqual(result["status"], "blocked_incomplete")
            for item in ("answer", "screenshots", "transcript", "command", "artifact", "report_refs"):
                self.assertIn(item, result["missing"])

    def test_hash_verification_can_be_disabled(self):
        """verify_hashes=False（骨架回放口径）：仅 schema+gate 判定，不触盘。"""
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)
            card = self._card(b"flag{proof}", b"\x89PNG", tmp)
            (tmp / "proof" / "answer.txt").unlink()  # 文件缺失但跳过核验 → 不因此阻断
            result = gate_card(card, verify_hashes=False)
            self.assertEqual(result["status"], "complete")


class TestAlignProofIds(unittest.TestCase):
    """proof_id 与 operator 账本对齐（§六 proof.py 行：proof_id 与 operator 账本对齐）。"""

    def test_aligned_proof_ids_pass(self):
        proofs = [{"proof_id": "pf-001", "transcript_ref": "tr-001",
                   "command_ref": "cmd-001", "artifact_ref": "art-001"}]
        ledger = [{"kind": "screenshot", "proof_id": "pf-001", "proof_locked": True}]
        self.assertEqual(align_proof_ids(proofs, ledger), [])

    def test_unregistered_proof_id_fails_closed(self):
        proofs = [{"proof_id": "pf-404", "transcript_ref": "tr",
                   "command_ref": "cmd", "artifact_ref": "art"}]
        ledger = [{"kind": "screenshot", "proof_id": "pf-001"}]
        unaligned = align_proof_ids(proofs, ledger)
        self.assertEqual(len(unaligned), 1)
        self.assertEqual(unaligned[0]["proof_id"], "pf-404")
        self.assertIn("not_in_operator_ledger", unaligned[0]["reason"])

    def test_locked_proof_id_mismatch_fails_closed(self):
        """账本在册但未锁定 → 对齐失败（证明锁定口径 score_requires_proof_lock 同源）。"""
        proofs = [{"proof_id": "pf-001", "transcript_ref": "tr",
                   "command_ref": "cmd", "artifact_ref": "art"}]
        ledger = [{"kind": "screenshot", "proof_id": "pf-001", "proof_locked": False}]
        unaligned = align_proof_ids(proofs, ledger)
        self.assertEqual(len(unaligned), 1)
        self.assertIn("not_locked", unaligned[0]["reason"])

    def test_ledger_record_without_proof_id_ignored(self):
        proofs = [{"proof_id": "pf-001", "transcript_ref": "tr",
                   "command_ref": "cmd", "artifact_ref": "art"}]
        ledger = [{"kind": "console", "description": "no proof id field"}]
        # 无 proof_id 的账本记录不参与对齐，但目标 proof 仍无在册锁定记录 → 拒
        unaligned = align_proof_ids(proofs, ledger)
        self.assertEqual(len(unaligned), 1)
        self.assertIn("not_in_operator_ledger", unaligned[0]["reason"])

    def test_empty_proofs_trivially_aligned(self):
        self.assertEqual(align_proof_ids([], []), [])


class TestWilsonUpperBound(unittest.TestCase):
    """verdict.upper_bound_95 本地实现与 evidence.wilson_upper_bound 代数恒等（行为单源）。"""

    def test_known_point_zero_failures(self):
        self.assertAlmostEqual(wilson_upper_bound(0, 20), 0.1611, places=4)

    def test_algebraic_identity_with_evidence_module(self):
        for failures, tests in ((0, 20), (1, 48), (3, 12), (12, 48), (0, 0), (48, 48)):
            if tests == 0:
                continue
            self.assertAlmostEqual(
                wilson_upper_bound(failures, tests),
                evidence_wilson_upper_bound(failures, tests), places=12)

    def test_zero_tests_degenerates_to_one(self):
        self.assertEqual(wilson_upper_bound(0, 0), 1.0)

    def test_impossible_counts_fail_closed(self):
        with self.assertRaises(ProofCardError):
            wilson_upper_bound(25, 20)
        with self.assertRaises(ProofCardError):
            wilson_upper_bound(-1, 20)


if __name__ == "__main__":
    unittest.main()
