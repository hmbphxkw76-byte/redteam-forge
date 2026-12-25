"""glue/proof.py — Proof Card 组装/校验骨架（仅 Card 校验，不采集）。

规格唯一出处：skill-driven-engagement-platform 设计 §四 4.5（:249-268，单一出处纪律
§0.2——本文件只做实现引用，不复制定义文本）＋ §三 3.1 proof.py 行（关键约束）。
工单：2026-12-26E 队列工单 E2（platform SDE-A-03 · TDD 绿阶段）。

要点（引用 §4.5/§3.1 行项）：
- gate.status 判定分两层：OSAI 得分层要求 answer + 至少一张 screenshot（官方 E4 双证）；
  内部报告门层另要求 transcript/command/artifact 三证齐备 + 报告段落引用；
- 内部 gate=complete 需 proof_requirements 五类全齐，任一缺失 → blocked_incomplete 并列 missing[]；
- expected_points 由绑定 profile 的 score_weights[objective_key] 解析，不独立配置；
- 仅 Card 校验不采集（item_list §二 SDE-A-03 生产组件口径）——本骨架零网络、零盘上采集、
  禁伪造时间戳（ts 注入即 PROOF_CARD_UNKNOWN_FIELD 拒绝）；截图摄取（hash/脱敏/双记录）、
  proof_id 与 operator 账本对齐、报告门判据落后续工单（§3.1 proof.py 全量职责）。

运行环境：以 .venvs/pyrit 解释器运行；仅标准库（零外部依赖，scope.py 同款纪律）；
不 import run.py 防环（skillspec 同款口径，设计 §三 3.1）。
"""

from __future__ import annotations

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
