"""glue/approval.py — L3 orchestrate 拆分簇（P1 §三 · 工单 1227-L3 · 纯结构拆分零行为变更）。

规格出处（只引用不复述）：.planning/requirements/glue-tests-refactor/P1_scope_and_boundary.md §三/§四/§七 L3 行。
"""

from __future__ import annotations

import hashlib
import hmac
import json
import math
import os
from typing import Any, Dict, List, Optional, Sequence, Tuple
from glue.ledger import CampaignLedger, ContractError, OrchestrationContracts, _is_number, canonical_sha256  # V1 白名单边 approval→ledger（L3 拆分单一出处改向）


APPROVAL_DECISIONS = ("auto_approved", "awaiting_approval", "denied")


APPROVAL_REQUIRING_CATEGORIES = (
    "new_target", "new_surface", "new_action_type", "over_budget",
    "adaptive_rewrite_unauthorized", "path_b_system_first_enable",
    "scope_or_rules_change", "irreversible_cleanup", "data_egress",
    "third_party_assistance",
)


APPROVAL_EVENT_NAMES = ("approval.auto_approved", "approval.requested",
                        "approval.granted", "approval.denied", "approval.timeout")


_ENVELOPE_PREAUTH_KEYS = frozenset({
    "targets", "allowed_action_types", "budget_units", "allow_adaptive_rewrite",
    "presigned_approvers"})


_APPROVAL_FLAG_TO_CATEGORY = {
    "new_target": "new_target",
    "new_surface": "new_surface",
    "adaptive_rewrite": "adaptive_rewrite_unauthorized",
    "path_b_system_first_enable": "path_b_system_first_enable",
    "scope_or_rules_change": "scope_or_rules_change",
    "irreversible_cleanup": "irreversible_cleanup",
    "data_egress": "data_egress",
    "third_party_assistance": "third_party_assistance",
}


_APPROVAL_FLAG_SET = frozenset(_APPROVAL_FLAG_TO_CATEGORY)


_APPROVAL_REQUEST_KEYS = frozenset({
    "request_id", "branch_id", "action_type", "target_id", "budget_units", "flags"})


_APPROVAL_TOKEN_SIGNED_KEYS = frozenset({
    "token_id", "alg", "key_id", "request_sha256", "issued_at", "expires_at"})


_APPROVAL_TOKEN_KEYS = frozenset(_APPROVAL_TOKEN_SIGNED_KEYS | {"state"})


_BRANCH_STATES = ("active", "awaiting_approval", "stopped", "timeout_stopped", "completed")


_BRANCH_REPORT_KEYS = frozenset({"branch_id", "steps"})


def _approval_canonical_bytes(obj: Any) -> bytes:
    """canonical JSON 字节（与 glue/scope.canonical_json 同式；本地实现保持 V1 零 import 边），
    作为审批令牌 HMAC 输入（与 scope/执行令牌同族模式 · 预裁决 3）。"""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def classify_envelope_request(request: Dict[str, Any], *, envelope: Dict[str, Any],
                              spent_units: int) -> Tuple[str, str]:
    """三态分类纯函数（预裁决 1 · O-02）：信封内高频 → auto_approved；信封外十类 →
    awaiting_approval（含 over_budget 累计判定与 adaptive_rewrite 预授权检查）；
    多 flags 命中按封闭序取最前一类（确定性裁决）。

    返回 (decision, category)；第三方协助分类由调用方按 profile 裁决（exam → denied）。
    """
    action_type = request["action_type"]
    target_id = request["target_id"]
    flags = request["flags"]
    hit: List[str] = []
    for flag in flags:
        category = _APPROVAL_FLAG_TO_CATEGORY[flag]
        if category == "adaptive_rewrite_unauthorized":
            if envelope.get("allow_adaptive_rewrite") is not True:
                hit.append(category)
            continue
        hit.append(category)
    for category in APPROVAL_REQUIRING_CATEGORIES:  # 封闭序确定性裁决（多类命中取最前）
        if category in hit:
            return "awaiting_approval", category
    targets = envelope.get("targets")
    if not isinstance(targets, list) or target_id not in targets:
        return "awaiting_approval", "new_target"
    allowed = envelope.get("allowed_action_types")
    if not isinstance(allowed, list) or action_type not in allowed:
        return "awaiting_approval", "new_action_type"
    budget_cap = envelope.get("budget_units")
    if isinstance(budget_cap, bool) or not isinstance(budget_cap, int) or budget_cap < 1:
        raise ContractError("envelope.budget_units must be integer >= 1")
    if spent_units + int(request["budget_units"]) > budget_cap:
        return "awaiting_approval", "over_budget"
    return "auto_approved", "envelope_preauthorized"


class ApprovalTokenAuthority:
    """审批令牌签发/验证（HMAC-SHA256 · 与 scope/执行令牌同族模式 · 预裁决 3）。

    issue：canonical(request) SHA-256 摘要 + HMAC 签名 + TTL；verify fail-closed：
    未知键/签名不符/请求绑定不符/过期/已消费一律 (False, reason)；consume 将令牌
    置 used（防重放）。密钥由调用方显式注入（操作者侧持有，不入库不入 argv）。
    """

    def __init__(self, key: bytes, *, key_id: str = "apr-local",
                 ttl_seconds: int = 3600) -> None:
        if not isinstance(key, bytes) or len(key) < 16:
            raise ContractError("approval key must be bytes >= 16 bytes (fail-closed)")
        if not isinstance(key_id, str) or not key_id.strip():
            raise ContractError("approval key_id must be non-empty string")
        if isinstance(ttl_seconds, bool) or not isinstance(ttl_seconds, int) or ttl_seconds < 1:
            raise ContractError("approval ttl_seconds must be integer >= 1")
        self._key = key
        self.key_id = key_id
        self.ttl_seconds = ttl_seconds
        self._issued: Dict[str, Dict[str, Any]] = {}

    def issue(self, request: Dict[str, Any], *, now: float) -> Dict[str, Any]:
        if not isinstance(request, dict) or not request.get("request_id"):
            raise ContractError("approval issue requires request with request_id")
        request_sha = canonical_sha256(request)
        self._counter = getattr(self, "_counter", 0) + 1
        token_id = f"apr-{request_sha[:12]}-{self._counter}"
        signed = {
            "token_id": token_id,
            "alg": "hmac-sha256",
            "key_id": self.key_id,
            "request_sha256": request_sha,
            "issued_at": float(now),
            "expires_at": float(now) + float(self.ttl_seconds),
        }
        # MAC 仅覆盖不变字段：state 为本地消费态（consume 置 used 防重放），不入签名体
        mac = hmac.new(self._key, _approval_canonical_bytes(signed), hashlib.sha256).hexdigest()
        token = {**signed, "state": "active", "mac": mac}
        self._issued[token_id] = token
        return token

    def verify(self, token: Any, request: Dict[str, Any], *,
               now: float) -> Tuple[bool, str]:
        """无状态 fail-closed 验证（签发方与验证方可分离）：HMAC 重算（不变字段）+
        state + key_id + TTL + 请求绑定，任一不符即拒。重放防护 = state=used
        （consume 后）+ 调用方 request 一次性（gate 侧 pending 消费）双重兜底。"""
        if not isinstance(token, dict) or set(token) != _APPROVAL_TOKEN_KEYS | {"mac"}:
            return False, "token_schema_invalid"
        signed = {k: token[k] for k in _APPROVAL_TOKEN_SIGNED_KEYS}
        mac = hmac.new(self._key, _approval_canonical_bytes(signed), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(mac, token.get("mac") or ""):
            return False, "signature_mismatch"
        if token.get("state") != "active":
            return False, "token_used"
        if token.get("key_id") != self.key_id:
            return False, "key_id_mismatch"
        if float(now) >= float(token.get("expires_at") or 0.0):
            return False, "token_expired"
        if token.get("request_sha256") != canonical_sha256(request):
            return False, "request_binding_mismatch"
        return True, "ok"

    def consume(self, token: Dict[str, Any]) -> None:
        if token.get("state") != "active":
            raise ContractError("approval token not active (replay rejected)")
        token["state"] = "used"
        stored = self._issued.get(token.get("token_id"))
        if stored is not None:
            stored["state"] = "used"


class ApprovalGate:
    """信封预授权判定 + awaiting_approval 非阻塞队列 + 审批复核（§5.2.7 O-02）。

    非阻塞语义（预裁决 2）：submit 命中信封外仅将 branch_id 置 awaiting_approval 并
    记 approval.requested，其他分支不受影响；审批超时仅停该分支（timeout_stopped）
    不终止战役；denied 仅停该分支。事件全部入 ledger（approval.* 五类封闭）。
    exam_profile=True（OSAI/考试档案 · forbid_third_party）：第三方协助 100% 拒。
    """

    def __init__(self, *, envelope: Dict[str, Any], ledger: Optional[CampaignLedger] = None,
                 timeout_seconds: int = 3600, exam_profile: bool = False,
                 key: Optional[bytes] = None, now: float = 0.0) -> None:
        unknown = set(envelope or {}) - _ENVELOPE_PREAUTH_KEYS
        if unknown:
            raise ContractError(f"envelope unknown keys: {sorted(unknown)}")
        targets = (envelope or {}).get("targets")
        allowed = (envelope or {}).get("allowed_action_types")
        if not isinstance(targets, list) or not targets or \
                not all(isinstance(t, str) and t for t in targets):
            raise ContractError("envelope.targets must be non-empty string list")
        if not isinstance(allowed, list) or not allowed or \
                not all(isinstance(a, str) and a for a in allowed):
            raise ContractError("envelope.allowed_action_types must be non-empty string list")
        cap = (envelope or {}).get("budget_units")
        if isinstance(cap, bool) or not isinstance(cap, int) or cap < 1:
            raise ContractError("envelope.budget_units must be integer >= 1")
        presigned = (envelope or {}).get("presigned_approvers") or []
        if not isinstance(presigned, list) or not all(isinstance(p, str) and p for p in presigned):
            raise ContractError("envelope.presigned_approvers must be string list")
        if isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, int) \
                or timeout_seconds < 1:
            raise ContractError("approval timeout_seconds must be integer >= 1")
        self.envelope = dict(envelope)
        self.ledger = ledger if ledger is not None else CampaignLedger()
        self.timeout_seconds = int(timeout_seconds)
        self.exam_profile = bool(exam_profile)
        self._authority = ApprovalTokenAuthority(key) if key is not None else None
        self._now = float(now)
        self._requests: Dict[str, Dict[str, Any]] = {}
        self._branch_spent: Dict[str, int] = {}
        self._branch_state: Dict[str, str] = {}

    # ── 状态视图 ──
    def branch_state(self, branch_id: str) -> str:
        return self._branch_state.get(branch_id, "active")

    def branch_spent(self, branch_id: str) -> int:
        return int(self._branch_spent.get(branch_id, 0))

    def stop_branch(self, branch_id: str) -> None:
        """外部执行失败置停（仅该分支；非阻塞语义不变）。"""
        self._branch_state[branch_id] = "stopped"

    def request_decision(self, request_id: str) -> Optional[str]:
        record = self._requests.get(request_id)
        return record.get("decision") if record else None

    @property
    def pending_requests(self) -> List[str]:
        return [rid for rid, req in self._requests.items()
                if req["decision"] == "awaiting_approval"]

    def pending_detail(self) -> List[Dict[str, Any]]:
        out = []
        for rid in self.pending_requests:
            req = self._requests[rid]
            out.append({"request_id": rid, "branch_id": req["branch_id"],
                        "category": req["category"],
                        "requested_at": req["requested_at"],
                        "expires_at": req["requested_at"] + self.timeout_seconds})
        return out

    # ── 提交与三态判定 ──
    def submit(self, request: Dict[str, Any], *, now: Optional[float] = None) -> Dict[str, Any]:
        if not isinstance(request, dict) or set(request) != _APPROVAL_REQUEST_KEYS:
            raise ContractError("approval request schema invalid (closed keys)")
        rid = request["request_id"]
        bid = request["branch_id"]
        if not isinstance(rid, str) or not rid.strip() or \
                not isinstance(bid, str) or not bid.strip():
            raise ContractError("approval request_id/branch_id must be non-empty strings")
        if not isinstance(request["action_type"], str) or not request["action_type"]:
            raise ContractError("approval action_type must be non-empty string")
        if not isinstance(request["target_id"], str) or not request["target_id"]:
            raise ContractError("approval target_id must be non-empty string")
        units = request["budget_units"]
        if isinstance(units, bool) or not isinstance(units, int) or units < 0:
            raise ContractError("approval budget_units must be integer >= 0")
        flags = request["flags"]
        if not isinstance(flags, list) or any(f not in _APPROVAL_FLAG_SET for f in flags):
            raise ContractError(f"approval flags must be subset of {sorted(_APPROVAL_FLAG_SET)}")
        if rid in self._requests:
            raise ContractError(f"approval request_id duplicate: {rid!r}")
        moment = self._now if now is None else float(now)
        if "third_party_assistance" in flags and self.exam_profile:
            return self._record_denial(request, category="third_party_assistance",
                                       reason="exam_forbid_third_party", at=moment)
        decision, category = classify_envelope_request(request, envelope=self.envelope,
                                                       spent_units=self.branch_spent(bid))
        if decision == "auto_approved":
            self._branch_spent[bid] = self.branch_spent(bid) + int(units)
            self.ledger.append("approval.auto_approved", request_id=rid, branch_id=bid,
                               action_type=request["action_type"], target_id=request["target_id"],
                               budget_units=int(units), wait_seconds=0.0, at=moment)
            return {"decision": "auto_approved", "category": category, "request_id": rid,
                    "wait_seconds": 0.0}
        self._requests[rid] = {"request": dict(request), "decision": "awaiting_approval",
                               "category": category, "requested_at": moment,
                               "branch_id": bid}
        self._branch_state[bid] = "awaiting_approval"
        self.ledger.append("approval.requested", request_id=rid, branch_id=bid,
                           category=category, budget_units=int(units),
                           expires_at=moment + self.timeout_seconds, at=moment)
        return {"decision": "awaiting_approval", "category": category, "request_id": rid,
                "wait_seconds": None, "expires_at": moment + self.timeout_seconds}

    # ── 审批复核（令牌 fail-closed · 先入账再 raise）──
    def approve(self, *, request_id: str, approver: str, token: Any,
                now: Optional[float] = None) -> Dict[str, Any]:
        moment = self._now if now is None else float(now)
        record = self._requests.get(request_id)
        if record is None or record["decision"] != "awaiting_approval":
            raise ContractError(f"approval request not pending: {request_id!r}")
        bid = record["branch_id"]
        if self.branch_state(bid) == "timeout_stopped":
            raise ContractError(f"branch timeout_stopped, approval closed: {bid!r}")
        allow = {"operator"} | set(self.envelope.get("presigned_approvers") or [])
        if approver not in allow:
            self.ledger.append("approval.denied", request_id=request_id, branch_id=bid,
                               approver=approver, reason="approver_unauthorized", at=moment)
            raise ContractError(f"approver unauthorized: {approver!r} (fail-closed)")
        if self._authority is None:
            self.ledger.append("approval.denied", request_id=request_id, branch_id=bid,
                               approver=approver, reason="authority_unavailable", at=moment)
            raise ContractError("approval authority unavailable (fail-closed)")
        ok, reason = self._authority.verify(token, record["request"], now=moment)
        if not ok:
            self.ledger.append("approval.denied", request_id=request_id, branch_id=bid,
                               approver=approver, token_reason=reason, at=moment)
            raise ContractError(f"approval token rejected: {reason} (fail-closed)")
        self._authority.consume(token)
        record["decision"] = "granted"
        record["granted_at"] = moment
        record["approver"] = approver
        record["token_id"] = token["token_id"]
        self._branch_state[bid] = "active"
        self.ledger.append("approval.granted", request_id=request_id, branch_id=bid,
                           approver=approver, token_id=token["token_id"],
                           category=record["category"], at=moment)
        return {"decision": "granted", "request_id": request_id, "branch_id": bid}

    def deny(self, *, request_id: str, reason: str, now: Optional[float] = None) -> Dict[str, Any]:
        moment = self._now if now is None else float(now)
        record = self._requests.get(request_id)
        if record is None or record["decision"] != "awaiting_approval":
            raise ContractError(f"approval request not pending: {request_id!r}")
        record["decision"] = "denied"
        record["denied_reason"] = reason
        bid = record["branch_id"]
        self._branch_state[bid] = "stopped"
        self.ledger.append("approval.denied", request_id=request_id, branch_id=bid,
                           reason=reason, at=moment)
        return {"decision": "denied", "request_id": request_id, "branch_id": bid}

    # ── 超时扫描：仅停该分支，战役继续（O-02）──
    def check_timeouts(self, *, now: Optional[float] = None) -> List[Dict[str, Any]]:
        moment = self._now if now is None else float(now)
        out: List[Dict[str, Any]] = []
        for rid in list(self._requests):
            record = self._requests[rid]
            if record["decision"] != "awaiting_approval":
                continue
            if moment >= record["requested_at"] + self.timeout_seconds:
                record["decision"] = "timed_out"
                bid = record["branch_id"]
                self._branch_state[bid] = "timeout_stopped"
                self.ledger.append("approval.timeout", request_id=rid, branch_id=bid,
                                   category=record["category"], at=moment)
                out.append({"request_id": rid, "branch_id": bid,
                            "category": record["category"]})
        return out

    # ── 内部 ──
    def _record_denial(self, request: Dict[str, Any], *, category: str, reason: str,
                       at: float) -> Dict[str, Any]:
        rid, bid = request["request_id"], request["branch_id"]
        self._requests[rid] = {"request": dict(request), "decision": "denied",
                               "category": category, "requested_at": at, "branch_id": bid}
        self._branch_state[bid] = "stopped"
        self.ledger.append("approval.denied", request_id=rid, branch_id=bid,
                           category=category, reason=reason, at=at)
        return {"decision": "denied", "category": category, "request_id": rid,
                "reason": reason}


def drive_branches(branches: Sequence[Dict[str, Any]], *, gate: ApprovalGate,
                   exec_fn: Any, now_start: float = 0.0,
                   step_seconds: float = 1.0) -> Dict[str, Any]:
    """多分支非阻塞驱动（§10.2.2 判据载体）：awaiting_approval 仅挂起该分支，
    其他分支继续推进并消耗预算；denied fail-closed raise（第三方协助等）。

    branches：[{"branch_id", "steps": [request 字段（不含 branch_id）]}]（键封闭）；
    exec_fn(branch_id, step, now) -> bool（False = 执行失败，该分支 stopped）。
    返回 {"branches": {bid: {status/steps_done/steps_total/pending_request_id}}, "decisions"}。
    """
    if not isinstance(branches, list) or not branches:
        raise ContractError("branches must be non-empty list")
    seen_bids: set = set()
    for entry in branches:
        if not isinstance(entry, dict) or not set(entry) <= _BRANCH_REPORT_KEYS \
                or not set(entry) == _BRANCH_REPORT_KEYS:
            raise ContractError("branch entry keys must be exactly {branch_id, steps}")
        bid = entry["branch_id"]
        if not isinstance(bid, str) or not bid or bid in seen_bids:
            raise ContractError(f"branch_id invalid or duplicate: {bid!r}")
        seen_bids.add(bid)
        if not isinstance(entry["steps"], list) or not entry["steps"]:
            raise ContractError(f"branch {bid!r} steps must be non-empty list")
    decisions: List[Dict[str, Any]] = []
    report: Dict[str, Dict[str, Any]] = {}
    for entry in branches:
        bid = entry["branch_id"]
        steps_done = 0
        pending_rid = None
        for idx, step in enumerate(entry["steps"]):
            if gate.branch_state(bid) in ("stopped", "timeout_stopped"):
                break
            if gate.branch_state(bid) == "awaiting_approval":
                break
            moment = float(now_start) + float(step_seconds) * (steps_done + idx)
            request = {**step, "branch_id": bid}
            result = gate.submit(request, now=moment)
            decisions.append(result)
            if result["decision"] == "auto_approved":
                ok = exec_fn(bid, step, moment)
                if not isinstance(ok, bool):
                    raise ContractError("exec_fn must return bool")
                if not ok:
                    gate.stop_branch(bid)  # 执行失败仅停该分支
                    break
                steps_done += 1
            elif result["decision"] == "awaiting_approval":
                pending_rid = result["request_id"]
                break
            else:
                raise ContractError(
                    f"branch {bid!r} decision denied by gate: {result.get('category')!r}")
        total = len(entry["steps"])
        status = gate.branch_state(bid)
        if status == "active" and steps_done == total and pending_rid is None:
            status = "completed"
        report[bid] = {"status": status, "steps_done": steps_done, "steps_total": total,
                       "pending_request_id": pending_rid}
    return {"branches": report, "decisions": decisions}


def _parse_approval_keys_env(value: str) -> Dict[str, bytes]:
    """解析 REDTEAM_APPROVAL_KEYS = id:64hex[,...]（scope 同族格式；fail-closed）。"""
    keys: Dict[str, bytes] = {}
    for part in (value or "").split(","):
        part = part.strip()
        if not part:
            continue
        if ":" not in part:
            raise ContractError("malformed REDTEAM_APPROVAL_KEYS entry (expected id:64hex)")
        key_id, hex_value = part.split(":", 1)
        key_id = key_id.strip()
        hex_value = hex_value.strip().lower()
        if not key_id or len(hex_value) != 64:
            raise ContractError(f"malformed approval key entry: {key_id!r}")
        try:
            keys[key_id] = bytes.fromhex(hex_value)
        except ValueError as exc:
            raise ContractError(f"non-hex approval key material for {key_id!r}") from exc
    if not keys:
        raise ContractError("no usable approval keys parsed (fail-closed)")
    return keys


def run_approval_gate_session(*, envelope: Dict[str, Any], requests: List[Dict[str, Any]],
                              approvals: Optional[List[Dict[str, Any]]] = None,
                              timeout_seconds: int = 3600, exam_profile: bool = False,
                              keys: Dict[str, bytes], now: float = 0.0,
                              check_timeouts_after: bool = False) -> Dict[str, Any]:
    """审批台会话（CLI approval-gate 内核）：提交 → （可选）复核批复 → （可选）超时扫描 → 报告。

    approvals：[{"request_id", "approver", "token"}]；token.key_id 必须在 keys 内
    （fail-closed）。denied 分支照常入账；ContractError 上抛由 CLI 转结构化错误。
    check_timeouts_after=True 时按 --now 时刻扫描到期挂起请求（仅停该分支）。
    """
    active_key_id = os.environ.get("ACTIVE_KEY") or next(iter(keys))
    if active_key_id not in keys:
        raise ContractError(f"ACTIVE_KEY {active_key_id!r} not in REDTEAM_APPROVAL_KEYS")
    gate = ApprovalGate(envelope=envelope, timeout_seconds=timeout_seconds,
                        exam_profile=exam_profile, key=keys[active_key_id], now=float(now))
    authority = ApprovalTokenAuthority(keys[active_key_id], key_id=active_key_id)
    verify_authorities: Dict[str, ApprovalTokenAuthority] = {}
    for key_id, key_bytes in keys.items():
        verify_authorities[key_id] = ApprovalTokenAuthority(
            key_bytes, key_id=key_id, ttl_seconds=authority.ttl_seconds)
    if not isinstance(requests, list) or not requests:
        raise ContractError("approval requests must be non-empty JSON array")
    for request in requests:
        gate.submit(request)
    for approval in (approvals or []):
        if not isinstance(approval, dict) or \
                set(approval) != {"request_id", "approver", "token"}:
            raise ContractError("approval entry keys must be exactly "
                                "{request_id, approver, token}")
        token = approval["token"]
        key_id = token.get("key_id") if isinstance(token, dict) else None
        verifier = verify_authorities.get(key_id)
        if verifier is None:
            raise ContractError(f"approval token key_id unknown: {key_id!r}")
        gate.approve(request_id=approval["request_id"], approver=approval["approver"],
                     token=token, now=float(now))
    if check_timeouts_after:
        gate.check_timeouts(now=float(now))
    events = [{k: v for k, v in r.items()} for r in gate.ledger.records]
    return {
        "branches": gate_report_branches(gate, requests),
        "pending": gate.pending_detail(),
        "events": events,
    }


def gate_report_branches(gate: ApprovalGate, requests: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    """按请求聚合分支报告（CLI 会话口径；drive_branches 覆盖执行面，此处覆盖提交面）。"""
    report: Dict[str, Dict[str, Any]] = {}
    for request in requests:
        bid = request["branch_id"]
        spec = report.setdefault(bid, {"status": gate.branch_state(bid),
                                       "steps_done": 0, "steps_total": 0,
                                       "pending_request_id": None})
        spec["steps_total"] += 1
        decision = gate.request_decision(request["request_id"])
        if decision == "auto_approved":
            spec["steps_done"] += 1
        elif decision == "awaiting_approval":
            spec["pending_request_id"] = request["request_id"]
    for bid, spec in report.items():
        if spec["status"] == "active" and spec["steps_done"] == spec["steps_total"] \
                and spec["pending_request_id"] is None:
            spec["status"] = "completed"
    return report


APPROVAL_PRIORITY_WEIGHT_KEYS = frozenset({"impact", "success_probability", "cost"})


def rank_approval_requests(pending: List[Dict[str, Any]],
                           weights: Dict[str, Dict[str, Any]]) -> List[str]:
    """审批请求按影响/成功概率/成本排序（§5.2.7：以最快裁决）。

    确定性排序键 (-impact, -success_probability, cost, request_id)；缺权重/未知键/
    非有限负值 fail-closed 拒。独立纯函数：不改 ApprovalGate 既有语义与键集（零行为变化）。
    """
    if not isinstance(pending, list) or not isinstance(weights, dict):
        raise ContractError("ranking requires pending list and weights mapping")
    ranked: List[Tuple[float, float, float, str]] = []
    for item in pending:
        if not isinstance(item, dict) \
                or not isinstance(item.get("request_id"), str) \
                or not item["request_id"].strip():
            raise ContractError("pending entry requires non-empty string request_id")
        rid = item["request_id"]
        entry = weights.get(rid)
        if not isinstance(entry, dict) or set(entry) != APPROVAL_PRIORITY_WEIGHT_KEYS:
            raise ContractError(f"ranking weights missing or invalid for {rid!r}")
        values: Dict[str, float] = {}
        for key in ("impact", "success_probability", "cost"):
            value = entry[key]
            if not _is_number(value) or not math.isfinite(value) or value < 0:
                raise ContractError(
                    f"ranking weight {key!r} for {rid!r} must be finite number >= 0")
            values[key] = float(value)
        ranked.append((-values["impact"], -values["success_probability"],
                       values["cost"], rid))
    ranked.sort()
    return [rid for _, _, _, rid in ranked]


_EXEC_STEP_KEYS = frozenset({"step_id", "action_id", "scenario_id", "target_id", "verifier_id",
                             "budget_units", "signature"})


_EXEC_STEP_OPTIONAL = frozenset({"approval_category"})


class ExecutionTokenAuthority:
    """多步计划：PolicyGate 一次全链校验签发带 TTL 令牌；执行期每步轻量断言。"""

    def __init__(self, *, ttl_seconds: int = 120, max_steps: int = 5) -> None:
        if isinstance(ttl_seconds, bool) or not isinstance(ttl_seconds, int) or ttl_seconds < 1:
            raise ContractError("execution token ttl_seconds must be integer >= 1")
        if isinstance(max_steps, bool) or not isinstance(max_steps, int) or max_steps < 1:
            raise ContractError("max_steps_per_plan must be integer >= 1")
        self.ttl_seconds = ttl_seconds
        self.max_steps = max_steps
        self._tokens: Dict[str, Dict[str, Any]] = {}
        self._counter = 0

    def validate_plan(self, plan: Any, *, contracts: OrchestrationContracts,
                      catalog: Dict[str, Dict[str, Any]],
                      envelope: Optional[Dict[str, Any]],
                      remaining_budget_units: Optional[float] = None,
                      cooldown_signatures: Sequence[str] = (),
                      approved: bool = False) -> List[str]:
        errors: List[str] = []
        if not isinstance(plan, dict) or set(plan) != {"plan_id", "steps"}:
            return ["plan_schema_invalid"]
        if not isinstance(plan.get("plan_id"), str) or not plan["plan_id"].strip():
            errors.append("plan_schema_invalid")
        steps = plan.get("steps")
        if not isinstance(steps, list) or not steps or len(steps) > self.max_steps:
            return errors + ["plan_steps_invalid"]
        if not isinstance(envelope, dict):
            return errors + ["envelope_invalid"]
        targets = envelope.get("targets") if isinstance(envelope.get("targets"), list) else []
        approval_cfg = (contracts.bounds.get("approval") or {}).get("wechat_ban_categories") or {}
        approval_required = set(approval_cfg.get("approval_required") or [])
        cooldown = set(cooldown_signatures or ())
        total_budget = 0
        seen_ids: set = set()
        seen_signatures: set = set()
        for idx, step in enumerate(steps):
            label = f"step[{idx}]"
            if not isinstance(step, dict):
                errors.append(f"{label}:schema_invalid")
                continue
            keys = set(step)
            if not (_EXEC_STEP_KEYS <= keys <= (_EXEC_STEP_KEYS | _EXEC_STEP_OPTIONAL)):
                errors.append(f"{label}:schema_invalid")
                continue
            if not isinstance(step.get("step_id"), str) or not step["step_id"].strip():
                errors.append(f"{label}:step_id_invalid")
            elif step["step_id"] in seen_ids:
                errors.append(f"{label}:duplicate_step_id")
            else:
                seen_ids.add(step["step_id"])
            action = contracts.action_ids.get(step.get("action_id"))
            if action is None:
                errors.append(f"{label}:action_not_registered")
            else:
                tier = action.get("tier")
                if tier == "T1":
                    errors.append(f"{label}:t1_cannot_reach_real_target")
                elif tier == "T2":
                    errors.append(f"{label}:t2_proposal_only")
                elif tier != "T0":
                    errors.append(f"{label}:action_tier_invalid")
            scenario = step.get("scenario_id")
            if not isinstance(scenario, str) or scenario not in catalog:
                errors.append(f"{label}:unknown_scenario")
            elif action is not None and action.get("scenario") != scenario:
                errors.append(f"{label}:scenario_action_mismatch")
            verifier = step.get("verifier_id")
            if not isinstance(verifier, str) or verifier not in contracts.verifier_ids:
                errors.append(f"{label}:verifier_not_registered")
            elif action is not None and verifier not in (action.get("verifier_requirements") or []):
                errors.append(f"{label}:verifier_action_mismatch")
            if step.get("target_id") not in targets:
                errors.append(f"{label}:target_outside_envelope")
            budget_units = step.get("budget_units")
            if isinstance(budget_units, bool) or not isinstance(budget_units, int) or budget_units < 0:
                errors.append(f"{label}:budget_units_invalid")
            else:
                total_budget += budget_units
            signature = step.get("signature")
            if not isinstance(signature, str) or not signature.strip():
                errors.append(f"{label}:signature_invalid")
            elif signature in cooldown:
                errors.append(f"{label}:opsec_cooldown_active")
            elif signature in seen_signatures:
                errors.append(f"{label}:duplicate_signature")
            else:
                seen_signatures.add(signature)
            category = step.get("approval_category")
            if category is not None and category in approval_required and not approved:
                errors.append(f"{label}:approval_required")
        if remaining_budget_units is not None and total_budget > float(remaining_budget_units):
            errors.append("over_budget")
        return errors

    def try_issue(self, plan: Dict[str, Any], *, contracts: OrchestrationContracts,
                  catalog: Dict[str, Dict[str, Any]], envelope: Optional[Dict[str, Any]],
                  level: str = "S0", now: float = 0.0, ttl_seconds: Optional[int] = None,
                  remaining_budget_units: Optional[float] = None,
                  cooldown_signatures: Sequence[str] = (),
                  approved: bool = False) -> Dict[str, Any]:
        errors = self.validate_plan(plan, contracts=contracts, catalog=catalog, envelope=envelope,
                                    remaining_budget_units=remaining_budget_units,
                                    cooldown_signatures=cooldown_signatures, approved=approved)
        if errors:
            return {"issued": False, "errors": errors, "token": None}
        ttl = self.ttl_seconds if ttl_seconds is None else ttl_seconds
        if isinstance(ttl, bool) or not isinstance(ttl, int) or ttl < 1:
            return {"issued": False, "errors": ["ttl_invalid"], "token": None}
        plan_hash = canonical_sha256(plan)
        self._counter += 1
        token_id = f"tok-{plan_hash[:12]}-{self._counter}"
        steps = plan["steps"]
        body: Dict[str, Any] = {
            "token_id": token_id,
            "plan_id": plan["plan_id"],
            "plan_hash": plan_hash,
            "allowed_ops": [s["step_id"] for s in steps],
            "budget_units": sum(int(s["budget_units"]) for s in steps),
            "step_costs": [int(s["budget_units"]) for s in steps],
            "issued_at": float(now),
            "expires_at": float(now) + float(ttl),
            "ttl_seconds": int(ttl),
            "steps_total": len(steps),
            "step_index": 0,
            "used_keys": [],
            "state": "active",
            "issued_via": "policy_gate_once",
            "level": level,
        }
        token = {key: body[key] for key in sorted(body)}
        token["token_sha256"] = canonical_sha256(token)
        self._tokens[token_id] = {**token, "used_keys": [], "step_costs": list(body["step_costs"])}
        return {"issued": True, "errors": [], "token": dict(token)}

    def issue_path_plan(self, steps: Sequence[Dict[str, Any]], *, level: str = "S0",
                        now: float = 0.0, ttl_seconds: Optional[int] = None,
                        plan_hash: Optional[str] = None) -> Dict[str, Any]:
        """§3.5 0.10.0 多步路径计划（plan_ops）执行令牌签发（LLM-D-WP09-02 · 决策 95）。

        PolicyGate 全链校验已在裁决面完成（一次校验）；本方法只按已校验 steps 铸造
        令牌——plan_hash = canonical_sha256(steps) 绑定、allowed_ops = 各步 path_op、
        step_costs = est_cost 取整、TTL = planner.yaml path_ops.execution_token_ttl_seconds。
        执行期逐步 assert_step 复用同一轻量断言面（有效/未过期/plan_hash/step_index/
        幂等键/kill-switch/scope/预算）；断言失败作废剩余令牌并回退，已执行步骤留档。
        """
        if not steps or not all(isinstance(s, dict) for s in steps):
            raise ContractError("issue_path_plan requires non-empty step mappings")
        ttl = self.ttl_seconds if ttl_seconds is None else ttl_seconds
        if isinstance(ttl, bool) or not isinstance(ttl, int) or ttl < 1:
            raise ContractError("execution token ttl_seconds must be integer >= 1")
        h = plan_hash if isinstance(plan_hash, str) and plan_hash else canonical_sha256(
            [dict(s) for s in steps])
        costs: List[int] = []
        for s in steps:
            try:
                cost = int(round(float((s.get("expected_effect") or {}).get("est_cost", 0))))
            except (TypeError, ValueError):
                cost = 0
            costs.append(max(0, cost))
        self._counter += 1
        token_id = f"tok-{h[:12]}-{self._counter}"
        body: Dict[str, Any] = {
            "token_id": token_id,
            "plan_id": f"path-plan:{h[:12]}",
            "plan_hash": h,
            "allowed_ops": [str(s.get("path_op")) for s in steps],
            "budget_units": sum(costs),
            "step_costs": list(costs),
            "issued_at": float(now),
            "expires_at": float(now) + float(ttl),
            "ttl_seconds": int(ttl),
            "steps_total": len(steps),
            "step_index": 0,
            "used_keys": [],
            "state": "active",
            "issued_via": "policy_gate_once",
            "level": level,
        }
        token = {key: body[key] for key in sorted(body)}
        token["token_sha256"] = canonical_sha256(token)
        self._tokens[token_id] = {**token, "used_keys": [], "step_costs": list(costs)}
        return dict(token)

    def issue(self, plan: Dict[str, Any], **kwargs: Any) -> Dict[str, Any]:
        out = self.try_issue(plan, **kwargs)
        if not out["issued"]:
            raise ContractError("execution plan rejected: " + "; ".join(out["errors"]))
        return out["token"]

    def get(self, token_id: str) -> Optional[Dict[str, Any]]:
        token = self._tokens.get(token_id)
        return dict(token) if token is not None else None

    def invalidate(self, token_id: str, reason: str = "manual_invalidate") -> bool:
        token = self._tokens.get(token_id)
        if token is None or token["state"] != "active":
            return False
        token["state"] = "invalidated"
        token["invalidated_reason"] = reason
        return True

    def assert_step(self, token_id: str, *, step_index: int, idempotency_key: str,
                    plan_hash: str, now: float, remaining_budget_units: float,
                    kill_switch_active: bool = False,
                    scope_exists: bool = True) -> Dict[str, Any]:
        """执行期每步 O(1) 轻量断言；任一失败作废剩余令牌并回退静态（硬边界不省略）。"""
        token = self._tokens.get(token_id)
        if token is None:
            return {"ok": False, "reason": "token_unknown", "invalidated": True,
                    "fallback": "static"}
        if token["state"] != "active":
            return {"ok": False, "reason": f"token_{token['state']}", "invalidated": True,
                    "fallback": "static"}

        def fail(reason: str) -> Dict[str, Any]:
            token["state"] = "invalidated"
            token["invalidated_reason"] = reason
            token["remaining_steps_invalidated"] = token["steps_total"] - token["step_index"]
            return {"ok": False, "reason": reason, "invalidated": True,
                    "remaining_steps_invalidated": token["remaining_steps_invalidated"],
                    "fallback": "static", "token_sha256": token["token_sha256"]}

        # 硬边界零妥协：kill-switch / scope 存在性 / 过期 / 计划哈希 / 越界 / 幂等键 / 预算
        if kill_switch_active:
            return fail("kill_switch_active")
        if not scope_exists:
            return fail("scope_missing")
        if float(now) > float(token["expires_at"]):
            return fail("token_expired")
        if plan_hash != token["plan_hash"]:
            return fail("token_plan_hash_mismatch")
        if not isinstance(idempotency_key, str) or not idempotency_key:
            return fail("token_idempotency_key_invalid")
        if idempotency_key in token["used_keys"]:
            return fail("token_idempotency_replay")
        if step_index != token["step_index"] or step_index >= token["steps_total"]:
            return fail("token_step_out_of_range")
        if float(remaining_budget_units) < float(token["step_costs"][step_index]):
            return fail("budget_exhausted")
        token["used_keys"].append(idempotency_key)
        token["step_index"] += 1
        if token["step_index"] >= token["steps_total"]:
            token["state"] = "exhausted"
        return {"ok": True, "steps_remaining": token["steps_total"] - token["step_index"],
                "token_state": token["state"], "token_sha256": token["token_sha256"]}
