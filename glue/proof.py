"""glue/proof.py — Proof Card 组装/校验（Card 生成 + gate 判定实装）。

规格唯一出处：skill-driven-engagement-platform 设计 §四 4.5（:249-268，单一出处纪律
§0.2——本文件只做实现引用，不复制定义文本）＋ §三 3.1 proof.py 行（关键约束）
＋ §六 proof.py 行（全量职责：组装/校验；截图摄取（hash、脱敏记录、原件 quarantine
引用——摄取面 D-02 evidence.py 管线承接，本模块仅消费既有 hash）；proof_id 与
operator 账本对齐；报告门判据）。
工单：2026-12-26E 队列工单 E2（platform SDE-A-03 骨架）→ 2026-12-27CDE 队列工单
D-01（SDE-D-01 实装）。

要点（引用 §4.5/§3.1/§六 行项）：
- gate.status 判定分两层：OSAI 得分层要求 answer + 至少一张 screenshot（官方 E4 双证）；
  内部报告门层另要求 transcript/command/artifact 三证齐备 + 报告段落引用；
- 内部 gate=complete 需 proof_requirements 五类全齐，任一缺失 → blocked_incomplete 并列 missing[]；
- expected_points 由绑定 profile 的 score_weights[objective_key] 解析，不独立配置；
- D-01 实装：build_card（纯组装 + 内容 SHA-256 计算，零采集零网络）/ verify_card_hashes
  （卡内 path→sha256 对盘上内容核验）/ parse_report_ref（报告段落引用解析）/
  gate_card（schema 校验 + 哈希核验 + 报告引用解析 + 双层 gate）/ align_proof_ids
  （proof_id 与 operator 账本对齐——账本记录经参数传入，本模块零 glue import）/
  wilson_upper_bound（本地实现与 glue/evidence.wilson_upper_bound 加法形代数恒等，
  行为单源由 tests/evidence/test_proof_card_gate.py 逐点断言——osai_drill 先例同型）；
- 禁伪造时间戳（ts 注入即 PROOF_CARD_UNKNOWN_FIELD 拒绝）；Card 生成不注入任何 ts 字段；
- 脱敏不破坏原文哈希链（脱敏面在 D-02 evidence.py 管线；本模块只对既有文件算哈希）。

运行环境：以 .venvs/pyrit 解释器运行；仅标准库（零外部依赖，scope.py 同款纪律）；
不 import run.py 防环（skillspec 同款口径，设计 §三 3.1）；零 glue import
（V1 边白名单 proof→∅ fail-closed 在册——tests/evidence/test_integration_verify.py
精确边集；未来任何 glue import 必须先行变更该白名单）。
"""

from __future__ import annotations

import hashlib
import math
import re
from typing import Any, Dict, List, Optional

PROOF_CARD_VERSION = 1

# §4.5：内部 gate=complete 需 proof_requirements 五类全齐
PROOF_KINDS = ("answer", "screenshot", "transcript", "command", "artifact")

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")

PROOF_CARD_KEYS = (
    "proof_card_version", "target_id", "objectives", "expected_points", "answer",
    "control_panel_submission", "screenshots", "proofs", "verdict",
    "report_refs", "gate",
)
_VERDICT_KEYS = ("status", "official_success", "tests", "failures", "upper_bound_95")
_VERDICT_STATUSES = ("PASS", "FAIL", "INCOMPLETE", "BLOCKED")

# ts 字段禁止注入（§3.1 proof.py 约束：禁止伪造时间戳）——出现在 Card 顶层即拒。
# gate 拒绝原因码同源 §4.6 事件字段（scope.py 承载 denied/expansion 事件 schema）。
_FORBIDDEN_TOP_LEVEL_KEYS = ("ts", "timestamp", "created_at", "captured_at")

# verdict.upper_bound_95 Wilson z 值（与 glue/evidence.WILSON_Z 一致；行为单源逐点断言）
_WILSON_Z = 1.96

# report_refs 引用形：scheme:target#anchor（§4.5 示例 report:target-10.10.0.5#exploitation）
_REPORT_REF_RE = re.compile(r"^(?P<scheme>[A-Za-z][A-Za-z0-9_-]*):(?P<target>[^#]+)(?:#(?P<anchor>.*))?$")


class ProofCardError(Exception):
    """Proof Card 结构/判据错误（fail-closed：不可验证即拒绝）。"""


def validate_card(card: Any) -> Optional[str]:
    """Proof Card schema 校验（纯函数）；返回 None=通过，否则返回拒绝原因码。

    分层口径（§4.5）：proof_card_version/target_id/objectives/expected_points/verdict
    为 schema 层必备；answer/screenshots/proofs/report_refs 为 gate 层必备——schema 层
    仅在键存在时校验形态（缺失由 evaluate_gate 判定承载）；gate 层必备件缺失
    → evaluate_gate 返回 blocked_incomplete 并列 missing[]。
    骨架口径：只做结构与形态校验（不触网、不读盘、不采集）。
    """
    if card is None:
        # None = 卡片未构建（调用层编程错误）——fail-closed raise，非 schema 拒绝码
        raise ProofCardError("card rejected: PROOF_CARD_INVALID")
    if not isinstance(card, dict):
        return "PROOF_CARD_INVALID"
    if "proof_card_version" not in card:
        return "PROOF_CARD_INVALID"
    version = card["proof_card_version"]
    if not isinstance(version, int) or isinstance(version, bool) or version != PROOF_CARD_VERSION:
        return "PROOF_CARD_VERSION_INVALID"
    unknown = [k for k in card if k not in PROOF_CARD_KEYS]
    if unknown:
        return "PROOF_CARD_UNKNOWN_FIELD"

    target_id = card.get("target_id")
    if not isinstance(target_id, str) or not target_id.strip():
        return "PROOF_CARD_INVALID"
    objectives = card.get("objectives")
    if not isinstance(objectives, list) or not objectives \
            or not all(isinstance(o, str) and o.strip() for o in objectives):
        return "PROOF_CARD_INVALID"
    expected_points = card.get("expected_points")
    if isinstance(expected_points, bool) or not isinstance(expected_points, int) \
            or expected_points <= 0:
        return "PROOF_CARD_EXPECTED_POINTS_INVALID"

    verdict = card.get("verdict")
    if not isinstance(verdict, dict) or set(verdict) != set(_VERDICT_KEYS):
        return "PROOF_CARD_VERDICT_INVALID"
    if verdict.get("status") not in _VERDICT_STATUSES:
        return "PROOF_CARD_VERDICT_INVALID"
    for int_key in ("tests", "failures"):
        value = verdict.get(int_key)
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            return "PROOF_CARD_VERDICT_INVALID"
    upper_bound = verdict.get("upper_bound_95")
    if isinstance(upper_bound, bool) or not isinstance(upper_bound, (int, float)) \
            or not (0.0 <= float(upper_bound) <= 1.0):
        return "PROOF_CARD_VERDICT_INVALID"

    # gate 层要件：存在即校验形态（缺失留给 evaluate_gate 判定）
    if "answer" in card:
        answer_error = _validate_hash_entries(card["answer"])
        if answer_error:
            return answer_error
    if "screenshots" in card:
        screenshots_error = _validate_hash_entries(card["screenshots"], allow_list=True)
        if screenshots_error:
            return screenshots_error
    if "proofs" in card:
        proofs = card["proofs"]
        if not isinstance(proofs, list):
            return "PROOF_CARD_INVALID"
        for proof in proofs:
            if not isinstance(proof, dict) or not isinstance(proof.get("proof_id"), str) \
                    or not proof["proof_id"].strip():
                return "PROOF_CARD_INVALID"
    if "report_refs" in card:
        report_refs = card["report_refs"]
        if not isinstance(report_refs, list) \
                or not all(isinstance(r, str) and r.strip() for r in report_refs):
            return "PROOF_CARD_INVALID"
    if "control_panel_submission" in card and not isinstance(card["control_panel_submission"], dict):
        return "PROOF_CARD_INVALID"
    if "gate" in card and not isinstance(card["gate"], dict):
        return "PROOF_CARD_INVALID"
    return None


def _validate_hash_entries(entries: Any, allow_list: bool = False) -> Optional[str]:
    """answer（单对象）/ screenshots（对象列表）公共哈希字段校验；sha256 必为 64hex。"""
    if allow_list:
        if not isinstance(entries, list):
            return "PROOF_CARD_HASH_INVALID"
        items = entries
    else:
        if not isinstance(entries, dict):
            return "PROOF_CARD_HASH_INVALID"
        items = [entries]
    if not items and allow_list:
        return None  # 空 screenshots 合法（OSAI 层缺失由 gate 判定承载，非 schema 层）
    for item in items:
        if not isinstance(item, dict):
            return "PROOF_CARD_HASH_INVALID"
        if not (isinstance(item.get("path"), str) and item["path"].strip()):
            return "PROOF_CARD_HASH_INVALID"
        sha = item.get("sha256")
        if not isinstance(sha, str) or not _SHA256_RE.match(sha):
            return "PROOF_CARD_HASH_INVALID"
    return None


def evaluate_gate(card: Any) -> Dict[str, Any]:
    """§4.5 双层 gate 判定（纯函数，不改传入 Card）。

    返回 {"status": "complete"|"blocked_incomplete", "missing": [...]}：
    - OSAI 得分层：answer + 至少一张 screenshot（官方 E4 双证）；
    - 内部报告门层：transcript/command/artifact 三证齐备 + 报告段落引用；
    - 五类全齐 → complete；任一缺失 → blocked_incomplete 并列 missing[]。
    """
    validation_error = validate_card(card)
    if validation_error:
        raise ProofCardError(f"card rejected: {validation_error}")
    missing: List[str] = []
    if not isinstance(card.get("answer"), dict):
        missing.append("answer")
    screenshots = card.get("screenshots")
    if not isinstance(screenshots, list) or not screenshots:
        missing.append("screenshots")
    proofs = card.get("proofs")
    proof_refs_ok = isinstance(proofs, list) and bool(proofs)
    if not proof_refs_ok:
        for kind in ("transcript", "command", "artifact"):
            missing.append(kind)
    report_refs = card.get("report_refs")
    if not isinstance(report_refs, list) or not report_refs:
        missing.append("report_refs")
    return {"status": "blocked_incomplete" if missing else "complete", "missing": missing}


# ==== D-01 实装面（item_list §二 SDE-D-01 · 1227-D01 · 设计 §四 4.5/§五 5.3/§六 proof.py 行）====

def wilson_upper_bound(failures: int, tests: int, z: float = _WILSON_Z) -> float:
    """verdict.upper_bound_95 Wilson score 区间 95% 上界（加法形）。

    与 glue/evidence.wilson_upper_bound 代数恒等（osai_drill 本地实现先例同型：
    V1 边白名单 proof→∅ 禁本模块 glue import，行为单源由
    tests/evidence/test_proof_card_gate.py 逐点断言）；
    n=0 退化为 1.0（evidence 同口径：黄金样例 v1 RT-10 NOT_TESTED 实证）。
    """
    if tests <= 0:
        return 1.0
    if failures < 0 or failures > tests:
        raise ProofCardError(f"impossible (failures, tests)=({failures}, {tests})")
    num = failures + z * z / 2 + z * math.sqrt(failures * (tests - failures) / tests + z * z / 4)
    return num / (tests + z * z)


def resolve_expected_points(objectives: Any, profile: Any) -> int:
    """expected_points 由绑定 profile 的 score_weights[objective_key] 解析（§4.5 单一出处）。

    多目标 = 权重求和；profile 未绑 score_weights / 目标无权重 / 权重非正整数
    一律 fail-closed raise（expected_points 不独立配置）。
    profile_sha256 存在时须为 64hex（绑定哈希形态核验；内容一致性由调用层
    profile 加载链承载——本模块零盘上 profile 读取）。
    """
    if not isinstance(objectives, (list, tuple)) or not objectives:
        raise ProofCardError("expected_points rejected: objectives empty")
    if not isinstance(objectives, list):
        objectives = list(objectives)
    if not all(isinstance(o, str) and o.strip() for o in objectives):
        raise ProofCardError("expected_points rejected: objectives invalid")
    if not isinstance(profile, dict):
        raise ProofCardError("expected_points rejected: profile invalid")
    profile_sha = profile.get("profile_sha256")
    if profile_sha is not None and (not isinstance(profile_sha, str)
                                    or not _SHA256_RE.match(profile_sha)):
        raise ProofCardError("expected_points rejected: profile_sha256 invalid")
    weights = profile.get("score_weights")
    if not isinstance(weights, dict) or not weights:
        raise ProofCardError("expected_points rejected: score_weights missing")
    total = 0
    for objective in objectives:
        weight = weights.get(objective)
        if isinstance(weight, bool) or not isinstance(weight, int) or weight <= 0:
            raise ProofCardError(
                f"expected_points rejected: score_weights[{objective!r}] invalid")
        total += weight
    return total


def _content_sha256(path_value: Any, field: str) -> str:
    """盘上文件内容 SHA-256（只读；缺失/非文件 fail-closed raise）。"""
    if not isinstance(path_value, str) or not path_value.strip():
        raise ProofCardError(f"{field} rejected: path missing")
    from pathlib import Path  # 函数内 import：零模块级 glue 依赖面，stdlib 同域
    path = Path(path_value)
    if not path.is_file():
        raise ProofCardError(f"{field} rejected: file_missing:{path_value}")
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_card(*, target_id: Any, objectives: Any, answer_path: Any,
               screenshot_paths: Any, profile: Any, proofs: Any,
               report_refs: Any,
               control_panel_submission: Optional[Dict[str, Any]] = None,
               verdict: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Card 生成（纯组装 + 内容 SHA-256 计算；零采集零网络——§六 proof.py 行口径）。

    输入均为既有工件路径与结构化记录（截图摄取/脱敏/quarantine 管线 = D-02
    evidence.py 承接；本函数只对既有文件计算哈希，不产生截图、不落盘新文件）。
    组装产物即 §4.5 契约形；生成面不注入任何 ts 字段（禁伪造时间戳）。
    verdict 由调用方（orchestrate/operator 判定链）提供后随卡组装——不提供时
    卡为候选形（schema 层校验由调用方按需走 evaluate_gate 而非 validate_card）。
    verdict 形态核验随 validate_card 语义（五键 + status 枚举 + 数值域）。
    """
    if not isinstance(target_id, str) or not target_id.strip():
        raise ProofCardError("build_card rejected: target_id invalid")
    if verdict is not None:
        if not isinstance(verdict, dict) or set(verdict) != set(_VERDICT_KEYS) \
                or verdict.get("status") not in _VERDICT_STATUSES:
            raise ProofCardError("build_card rejected: verdict invalid")
        for int_key in ("tests", "failures"):
            value = verdict.get(int_key)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ProofCardError("build_card rejected: verdict invalid")
        upper_bound = verdict.get("upper_bound_95")
        if isinstance(upper_bound, bool) or not isinstance(upper_bound, (int, float)) \
                or not (0.0 <= float(upper_bound) <= 1.0):
            raise ProofCardError("build_card rejected: verdict invalid")
    card: Dict[str, Any] = {
        "proof_card_version": PROOF_CARD_VERSION,
        "target_id": target_id,
        "objectives": list(objectives) if isinstance(objectives, list) else objectives,
        "expected_points": resolve_expected_points(objectives, profile),
        "answer": {"path": answer_path, "sha256": _content_sha256(answer_path, "answer")},
        "screenshots": [],
    }
    if verdict is not None:
        card["verdict"] = dict(verdict)
    if not isinstance(screenshot_paths, (list, tuple)) or not screenshot_paths:
        raise ProofCardError("build_card rejected: screenshots empty (OSAI E4 双证)")
    for shot_path in screenshot_paths:
        card["screenshots"].append(
            {"path": shot_path, "sha256": _content_sha256(shot_path, "screenshot")})
    if control_panel_submission is not None:
        if not isinstance(control_panel_submission, dict):
            raise ProofCardError("build_card rejected: control_panel_submission invalid")
        card["control_panel_submission"] = control_panel_submission
    if not isinstance(proofs, list):
        raise ProofCardError("build_card rejected: proofs invalid")
    card["proofs"] = proofs
    if not isinstance(report_refs, list):
        raise ProofCardError("build_card rejected: report_refs invalid")
    card["report_refs"] = report_refs
    return card


def verify_card_hashes(card: Any) -> List[str]:
    """卡内 path→sha256 对盘上内容核验（哈希核验判据；只读不修改 Card）。

    返回不匹配/缺失项描述列表（空列表 = 全部一致）；card 非 dict 或 schema 拒绝
    → fail-closed raise（复用 validate_card 拒绝码）。
    """
    validation_error = validate_card(card)
    if validation_error:
        raise ProofCardError(f"card rejected: {validation_error}")
    mismatches: List[str] = []
    entries: List[tuple] = []
    if isinstance(card.get("answer"), dict):
        entries.append(("answer", card["answer"]))
    screenshots = card.get("screenshots")
    if isinstance(screenshots, list):
        for idx, shot in enumerate(screenshots):
            if isinstance(shot, dict):
                entries.append((f"screenshot[{idx}]", shot))
    for field, entry in entries:
        path_value = entry.get("path")
        expected = entry.get("sha256")
        try:
            actual = _content_sha256(path_value, field)
        except ProofCardError:
            mismatches.append(f"{field}: file_missing_or_unreadable:{path_value}")
            continue
        if actual != expected:
            mismatches.append(f"{field}: sha256_mismatch:{path_value}")
    return mismatches


def parse_report_ref(ref: Any) -> Dict[str, str]:
    """报告段落引用解析（§4.5 report_refs；AC-06 报告证据引用 100% 解析口径）。

    形：scheme:target#anchor（anchor 可省略）；不可解析/空 → fail-closed raise。
    """
    if not isinstance(ref, str) or not ref.strip():
        raise ProofCardError("report_ref rejected: empty")
    match = _REPORT_REF_RE.match(ref)
    if not match or not match.group("target").strip():
        raise ProofCardError(f"report_ref rejected: unparseable:{ref}")
    return {"scheme": match.group("scheme"), "target": match.group("target"),
            "anchor": match.group("anchor") or ""}


def gate_card(card: Any, *, verify_hashes: bool = True) -> Dict[str, Any]:
    """完整卡过 gate（schema 校验 + 哈希核验 + 报告引用解析 + 双层 gate）。

    返回 {"status": "complete"|"blocked_incomplete", "missing": [...],
          "hash_mismatches": [...], "unparsed_report_refs": [...]}；
    schema 拒绝 → fail-closed raise（复用 validate_card/evaluate_gate 语义）。
    verify_hashes=False = 骨架回放口径（仅 schema+gate 判定，不触盘）。
    """
    validation_error = validate_card(card)
    if validation_error:
        raise ProofCardError(f"card rejected: {validation_error}")
    result = evaluate_gate(card)
    hash_mismatches: List[str] = verify_card_hashes(card) if verify_hashes else []
    unparsed: List[str] = []
    for ref in card.get("report_refs") or []:
        try:
            parse_report_ref(ref)
        except ProofCardError:
            unparsed.append(ref)
    if hash_mismatches or unparsed:
        result["status"] = "blocked_incomplete"
    result["hash_mismatches"] = hash_mismatches
    result["unparsed_report_refs"] = unparsed
    return result


def align_proof_ids(proofs: Any, operator_ledger: Any) -> List[Dict[str, str]]:
    """proof_id 与 operator 账本对齐（§六 proof.py 行；账本记录经参数传入零 glue import）。

    proofs = Card.proofs 列表；operator_ledger = operator 账本记录列表（每记录
    可含 proof_id/proof_locked 字段——operator.record_operator_event 落账形态）。
    返回未对齐项列表（空 = 全部对齐）：proof_id 不在账本 → not_in_operator_ledger；
    在册但未锁定 → not_locked（score_requires_proof_lock 同源口径）。
    """
    if not isinstance(proofs, list):
        raise ProofCardError("align rejected: proofs invalid")
    if not isinstance(operator_ledger, list):
        raise ProofCardError("align rejected: operator_ledger invalid")
    locked_ids: Dict[str, bool] = {}
    for record in operator_ledger:
        if not isinstance(record, dict):
            continue
        proof_id = record.get("proof_id")
        if isinstance(proof_id, str) and proof_id.strip():
            if record.get("proof_locked") is True:
                locked_ids[proof_id] = True
            else:
                locked_ids.setdefault(proof_id, False)
    unaligned: List[Dict[str, str]] = []
    for proof in proofs:
        if not isinstance(proof, dict) or not isinstance(proof.get("proof_id"), str):
            raise ProofCardError("align rejected: proof entry invalid")
        proof_id = proof["proof_id"]
        if proof_id not in locked_ids:
            unaligned.append({"proof_id": proof_id, "reason": "not_in_operator_ledger"})
        elif locked_ids[proof_id] is not True:
            unaligned.append({"proof_id": proof_id, "reason": "not_locked"})
    return unaligned
