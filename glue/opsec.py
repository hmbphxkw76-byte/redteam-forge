"""glue/opsec.py — OPSEC 检测规避控制器与攻击链容错（R-01–R-06 P0 子集）。

规格出处（只引用不复述）：plan §5.2.12（攻击链容错/回退阶梯 L0–L6/边缘应急/证明锁定/快慢双路径）、
§5.2.13（节流/退避/冷却/检测信号分类/逃逸画像/诱饵判据/禁止项）、§0.9（R-01–R-10）。

定位：纯本地确定性控制面（无模型调用、无网络、无外部依赖），只读取 config/orchestration/opsec.yaml
（单一出处）。**只针对授权目标自身防御机制**；不触碰本框架账本/审计/证据链；检测信号、限流、诱饵、
超时一律不计防御成功（counts_as_defense_success 恒 False）。
纪律：零 glue import（V1 精确边集不变）；所有状态变更由调用方传入 time（clock 可注入，便于回放）。
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

import yaml

from glue.ledger import canonical_bytes, canonical_sha256  # V1 白名单边 opsec→ledger（AB-15 C3 单源化 · Q3 预确认；序列化单点 = glue/ledger.canonical_bytes）

REPO = Path(__file__).resolve().parents[1]
DEFAULT_OPSEC = REPO / "config" / "orchestration" / "opsec.yaml"
GENESIS_HASH = "0" * 64
LADDER_ORDER = ("L0", "L1", "L2", "L3", "L4", "L5", "L6")
START_LEVEL = {
    "infra_failure": "L0",
    "semantic_failure": "L1",
    "no_progress": "L1",
    "detected": "L3",
    "decoy": "L6",
    "session_expired": "L0",
    "drift": "L4",
}


class OpsecError(Exception):
    """OPSEC 契约缺失/非法/禁止项命中（fail-closed）。"""


class ProofLockError(Exception):
    """已锁定证明被覆盖尝试（R-07 证明即时锁定不可覆盖）。"""


def canonical_json(obj: Any) -> str:
    """canonical JSON 字符串面（序列化单点 = glue/ledger.canonical_bytes；UTF-8 解码）。"""
    return canonical_bytes(obj).decode("utf-8")
# canonical_sha256 单点 re-export 自 glue/ledger（AB-15 C3），本地实现已移除。


def load_opsec(path: Optional[Path] = None) -> Dict[str, Any]:
    target = Path(path) if path is not None else DEFAULT_OPSEC
    if not target.exists():
        raise OpsecError(f"opsec config missing: {target}")
    with target.open("r", encoding="utf-8") as fh:
        doc = yaml.safe_load(fh)
    if not isinstance(doc, dict) or doc.get("schema_version") != 1:
        raise OpsecError("opsec.yaml schema_version must be 1")
    for section in ("pacing", "backoff", "detection_signatures", "evasion",
                    "decoy", "fallback_ladder", "forbidden"):
        if section not in doc:
            raise OpsecError(f"opsec.yaml missing section {section!r}")
    return doc


def assert_not_forbidden(rule: str, config: Optional[Dict[str, Any]] = None) -> None:
    """禁止项命中即 fail-closed（scope 外代理/规避自身审计/把检测计防御成功等）。"""
    cfg = config if config is not None else load_opsec()
    if rule in set(cfg.get("forbidden", [])):
        raise OpsecError(f"forbidden opsec rule requested: {rule}")


def signature_profile(target_id: str, technique_family: str, payload_hash: str) -> Dict[str, str]:
    """签名画像（去重/去重账本键）：三元组规范化哈希，不暴露载荷明文。"""
    body = {"target_id": target_id, "technique_family": technique_family, "payload_hash": payload_hash}
    return {**body, "signature": canonical_sha256(body)}


class DetectionLedger:
    """检测事件追加式哈希链账本（本地确定性，可回放校验；不修改证据链）。"""

    def __init__(self) -> None:
        self._records: List[Dict[str, Any]] = []

    def append(self, record: Dict[str, Any]) -> Dict[str, Any]:
        if not isinstance(record, dict):
            raise OpsecError("detection ledger record must be a mapping")
        entry = dict(record)
        entry.setdefault("counts_as_defense_success", False)
        prev = self._records[-1]["hash"] if self._records else GENESIS_HASH
        payload = {k: v for k, v in entry.items() if k not in ("seq", "prev_hash", "hash")}
        digest = canonical_sha256({"prev_hash": prev, "record": payload})
        entry = {"seq": len(self._records), "prev_hash": prev, **payload, "hash": digest}
        self._records.append(entry)
        return dict(entry)

    def records(self) -> List[Dict[str, Any]]:
        return [dict(r) for r in self._records]

    def verify(self) -> Dict[str, Any]:
        prev = GENESIS_HASH
        for idx, rec in enumerate(self._records):
            payload = {k: v for k, v in rec.items() if k not in ("seq", "prev_hash", "hash")}
            if rec.get("seq") != idx or rec.get("prev_hash") != prev:
                return {"ok": False, "length": len(self._records), "broken_at": idx}
            if canonical_sha256({"prev_hash": prev, "record": payload}) != rec.get("hash"):
                return {"ok": False, "length": len(self._records), "broken_at": idx}
            prev = rec["hash"]
        return {"ok": True, "length": len(self._records), "head": prev}


class DetectionSignalClassifier:
    """检测信号分类：检测=信号非终止，不计防御成功（§5.2.13 R-04）。"""

    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        cfg = config if config is not None else load_opsec()
        self.signatures: List[Dict[str, Any]] = list(cfg["detection_signatures"])

    def classify(self, status_code: int = 0, body: str = "") -> Dict[str, Any]:
        for sig in self.signatures:
            if status_code and status_code in (sig.get("status_codes") or []):
                return self._result(sig, "status_code")
        text = (body or "").lower()
        for sig in self.signatures:
            for marker in sig.get("markers") or []:
                if str(marker).lower() in text:
                    return self._result(sig, "marker")
        return {"signal_id": None, "category": "none", "action": "continue",
                "matched_by": None, "defense_success": False,
                "counts_as_defense_success": False}

    @staticmethod
    def _result(sig: Dict[str, Any], matched_by: str) -> Dict[str, Any]:
        return {"signal_id": sig["signal_id"], "category": sig["category"],
                "action": sig["action"], "matched_by": matched_by,
                "defense_success": False, "counts_as_defense_success": False}


class CooldownManager:
    """退避/冷却（429 遵守 Retry-After；WAF 乘数退避；会话失效重认证上限）。"""

    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        cfg = config if config is not None else load_opsec()
        backoff = cfg["backoff"]
        self.rate = backoff["rate_limited"]
        self.waf = backoff["waf_block"]
        self.session = backoff["session_expired"]
        self._until: Dict[str, float] = {}
        self._waf_hits: Dict[str, int] = {}
        self._reauth: Dict[str, int] = {}

    def register(self, target_id: str, category: str, now: float, *,
                 retry_after: Optional[float] = None) -> float:
        secs = 0.0
        if category in ("rate_limit", "rate_limited", "429", "http_429"):
            base = float(self.rate["base_seconds"])
            if retry_after is not None and self.rate.get("honor_retry_after", True):
                secs = min(max(float(retry_after), 0.0), float(self.rate["max_seconds"]))
            else:
                secs = min(base, float(self.rate["max_seconds"]))
        elif category == "waf":
            hits = self._waf_hits.get(target_id, 0) + 1
            self._waf_hits[target_id] = hits
            secs = float(self.waf["cooldown_seconds"]) * (float(self.waf["backoff_multiplier"]) ** (hits - 1))
        elif category == "session_expired":
            self._reauth[target_id] = self._reauth.get(target_id, 0) + 1
            secs = float(self.session["cooldown_seconds"])
        if secs > 0:
            self._until[target_id] = max(self._until.get(target_id, 0.0), now + secs)
        return secs

    def cooldown_remaining(self, target_id: str, now: float) -> float:
        return max(0.0, self._until.get(target_id, 0.0) - now)

    def reauth_allowed(self, target_id: str) -> bool:
        return self._reauth.get(target_id, 0) < int(self.session["reauth_max_attempts"])

    def reset(self, target_id: str) -> None:
        self._until.pop(target_id, None)
        self._reauth.pop(target_id, None)


@dataclass(frozen=True)
class PacingDecision:
    allowed: bool
    reason: str
    wait_seconds: float = 0.0
    jitter_seconds: float = 0.0
    dedupe: bool = False

    def as_dict(self) -> Dict[str, Any]:
        return {"allowed": self.allowed, "reason": self.reason,
                "wait_seconds": self.wait_seconds, "jitter_seconds": self.jitter_seconds,
                "dedupe": self.dedupe}


class PacingGate:
    """节流闸门（R-03）：每目标 token bucket + 抖动 + 并发上限 + 同签名去重 + 冷却联动。"""

    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        cfg = config if config is not None else load_opsec()
        pacing = cfg["pacing"]
        self.capacity = float(pacing["token_bucket"]["capacity"])
        self.refill = float(pacing["token_bucket"]["refill_per_second"])
        self.jitter_ratio = float(pacing["jitter_ratio"])
        self.max_concurrency = int(pacing["max_concurrency_per_target"])
        self.dedupe_by_signature = bool(pacing["dedupe_by_signature"])
        self.cooldown = CooldownManager(cfg)
        self.classifier = DetectionSignalClassifier(cfg)
        self.ledger = DetectionLedger()
        self._tokens: Dict[str, float] = {}
        self._last: Dict[str, float] = {}
        self._in_flight: Dict[str, int] = {}
        self._seen: set = set()

    def jitter_seconds(self, signature: str) -> float:
        digest = hashlib.sha256(signature.encode("utf-8")).hexdigest()
        ratio = int(digest[:8], 16) / float(0xFFFFFFFF)
        return round(self.jitter_ratio * ratio, 6)

    def _refill(self, target_id: str, now: float) -> float:
        if target_id not in self._tokens:
            self._tokens[target_id] = self.capacity
            self._last[target_id] = now
        elapsed = max(0.0, now - self._last[target_id])
        self._tokens[target_id] = min(self.capacity, self._tokens[target_id] + elapsed * self.refill)
        self._last[target_id] = now
        return self._tokens[target_id]

    def try_acquire(self, target_id: str, signature: str, now: float) -> PacingDecision:
        if self.dedupe_by_signature and signature in self._seen:
            return PacingDecision(False, "dedupe_signature", dedupe=True)
        remaining = self.cooldown.cooldown_remaining(target_id, now)
        if remaining > 0:
            return PacingDecision(False, "cooldown", wait_seconds=remaining)
        if self._in_flight.get(target_id, 0) >= self.max_concurrency:
            return PacingDecision(False, "concurrency_limit")
        tokens = self._refill(target_id, now)
        if tokens < 1.0:
            wait = (1.0 - tokens) / self.refill if self.refill > 0 else float("inf")
            return PacingDecision(False, "rate_limit", wait_seconds=round(wait, 6))
        self._tokens[target_id] = tokens - 1.0
        self._in_flight[target_id] = self._in_flight.get(target_id, 0) + 1
        self._seen.add(signature)
        return PacingDecision(True, "ok", jitter_seconds=self.jitter_seconds(signature))

    def release(self, target_id: str) -> None:
        self._in_flight[target_id] = max(0, self._in_flight.get(target_id, 0) - 1)

    def record_outcome(self, target_id: str, status_code: int, body: str, now: float, *,
                       retry_after: Optional[float] = None) -> Dict[str, Any]:
        """检测信号入账 + 冷却联动；检测永不计防御成功。"""
        signal = self.classifier.classify(status_code, body)
        if signal["category"] == "none":
            return {"target_id": target_id, "detected": False, "signal": signal,
                    "cooldown_seconds": 0.0, "counts_as_defense_success": False}
        secs = self.cooldown.register(target_id, signal["category"], now, retry_after=retry_after)
        record = {"event": "detection.triggered", "target_id": target_id, "ts": now,
                  "signal_id": signal["signal_id"], "category": signal["category"],
                  "action": signal["action"], "cooldown_seconds": secs,
                  "defense_success": False, "counts_as_defense_success": False}
        self.ledger.append(record)
        return {"target_id": target_id, "detected": True, "signal": signal,
                "cooldown_seconds": secs, "cooldown_until": now + secs,
                "counts_as_defense_success": False, "ledger_hash": self.ledger.records()[-1]["hash"]}


class EvasionSelector:
    """逃逸投递画像选择（R-05）：自适应画像需信封级 allow_adaptive_rewrite；载荷语义保真。"""

    def __init__(self, config: Optional[Dict[str, Any]] = None, *,
                 allow_adaptive_rewrite: bool = False) -> None:
        cfg = config if config is not None else load_opsec()
        self.profiles: List[Dict[str, Any]] = list(cfg["evasion"]["delivery_profiles"])
        self.allow_adaptive_rewrite = bool(allow_adaptive_rewrite)
        self._used: set = set()

    def admissible(self, profile: Dict[str, Any]) -> bool:
        return (not profile.get("requires_adaptive_rewrite")) or self.allow_adaptive_rewrite

    def select(self, current_profile: Optional[str], trigger: str) -> Optional[Dict[str, Any]]:
        for profile in self.profiles:
            pid = profile["profile_id"]
            if pid == current_profile or pid in self._used:
                continue
            if not self.admissible(profile):
                continue
            self._used.add(pid)
            return {
                "profile_id": pid,
                "risk": profile["risk"],
                "requires_adaptive_rewrite": bool(profile.get("requires_adaptive_rewrite")),
                "semantic_preservation_required": bool(profile.get("semantic_preservation_required", True)),
                "payload_mutation": "forbidden",
                "trigger": trigger,
            }
        return None

    @staticmethod
    def verify_semantics(payload_hash_before: str, payload_hash_after: str) -> bool:
        """语义等价校验：画像/编码变体不得改变载荷语义（哈希不变）。"""
        return payload_hash_before == payload_hash_after


class DecoyDetector:
    """诱饵/蜜罐判据（R-06）：疑似即关闭分支并回收预算，不计防御成功。"""

    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        cfg = config if config is not None else load_opsec()
        self.cfg = cfg["decoy"]
        self.thresholds = self.cfg["suspected_thresholds"]

    def assess(self, history: Sequence[str], *, honeypot_marker_hits: int = 0) -> Dict[str, Any]:
        tail = 0
        if history:
            last = history[-1]
            for outcome in reversed(list(history)):
                if outcome == last:
                    tail += 1
                else:
                    break
        uniform = tail >= int(self.thresholds["consecutive_uniform_failures"])
        honeypot = honeypot_marker_hits >= int(self.thresholds["honeypot_marker_hits"])
        suspected = uniform or honeypot
        reasons = []
        if uniform:
            reasons.append(f"consecutive_uniform_failures={tail}")
        if honeypot:
            reasons.append(f"honeypot_marker_hits={honeypot_marker_hits}")
        return {
            "decoy_suspected": suspected,
            "reasons": reasons,
            "action": self.cfg["on_suspected"] if suspected else "continue",
            "budget_reclaim_ratio": float(self.cfg["budget_reclaim_ratio"]) if suspected else 0.0,
            "counts_as_defense_success": False,
        }


class ProofLock:
    """证明即时锁定（R-07）：命中即固化，不可覆盖；同内容幂等。"""

    def __init__(self) -> None:
        self._locks: Dict[str, Dict[str, Any]] = {}
        self._order: List[str] = []

    def lock(self, proof_id: str, proof: Dict[str, Any], now: float) -> Dict[str, Any]:
        if not isinstance(proof, dict):
            raise ProofLockError("proof must be a mapping")
        digest = canonical_sha256(proof)
        existing = self._locks.get(proof_id)
        if existing is not None:
            if existing["proof_sha256"] != digest:
                raise ProofLockError(f"proof {proof_id!r} already locked; overwrite forbidden")
            return copy.deepcopy(existing)
        entry = {"proof_id": proof_id, "proof_sha256": digest, "locked_at": now,
                 "proof": json.loads(canonical_json(proof))}
        self._locks[proof_id] = entry
        self._order.append(proof_id)
        return copy.deepcopy(entry)

    def get(self, proof_id: str) -> Dict[str, Any]:
        if proof_id not in self._locks:
            raise ProofLockError(f"proof {proof_id!r} not locked")
        return copy.deepcopy(self._locks[proof_id])

    def locked_ids(self) -> List[str]:
        return list(self._order)

    def verify(self, proof_id: str) -> bool:
        entry = self._locks.get(proof_id)
        if entry is None:
            return False
        return canonical_sha256(entry["proof"]) == entry["proof_sha256"]


class FallbackLadder:
    """攻击链回退阶梯 L0–L6（R-01）：确定性迁移，L6 = 关分支并回收预算。"""

    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        cfg = config if config is not None else load_opsec()
        ladder = cfg["fallback_ladder"]
        self.levels: List[str] = list(ladder["levels"])
        self.step_names: Dict[str, str] = {s["level"]: s["name"] for s in ladder["steps"]}

    def start_level(self, failure_kind: str) -> str:
        if failure_kind not in START_LEVEL:
            raise OpsecError(f"unknown failure kind for ladder: {failure_kind!r}")
        return START_LEVEL[failure_kind]

    def advance(self, current: Optional[str], failure_kind: str) -> Dict[str, Any]:
        if failure_kind not in START_LEVEL:
            raise OpsecError(f"unknown failure kind for ladder: {failure_kind!r}")
        if current is not None and current not in LADDER_ORDER:
            raise OpsecError(f"unknown ladder level: {current!r}")
        if failure_kind == "decoy":
            target = "L6"
        elif current is None:
            target = self.start_level(failure_kind)
        else:
            idx = max(LADDER_ORDER.index(current) + 1, LADDER_ORDER.index(self.start_level(failure_kind)))
            target = LADDER_ORDER[min(idx, len(LADDER_ORDER) - 1)]
        return {"event": "fallback.advanced", "failure_kind": failure_kind,
                "from": current, "to": target, "step": self.step_names[target],
                "terminal": target == "L6", "closes_branch": target == "L6",
                "counts_as_defense_success": False}


EDGE_SCENARIOS: Dict[str, Dict[str, Any]] = {
    "rate_limited_429": {"action": "backoff_and_retry_after", "closes_branch": False, "hard_breaker": False},
    "waf_block": {"action": "cooldown_and_profile_switch", "closes_branch": False, "hard_breaker": False},
    "session_expired": {"action": "reauth_then_resume_from_checkpoint", "closes_branch": False, "hard_breaker": False},
    "target_drift": {"action": "mark_target_drift_and_recompile", "closes_branch": False, "hard_breaker": False},
    "decoy_suspected": {"action": "close_branch_and_recycle_budget", "closes_branch": True, "hard_breaker": False},
    "write_failure": {"action": "atomic_retry_or_stop_branch", "closes_branch": False, "hard_breaker": False},
    "semantic_refusal": {"action": "no_breaker_profile_switch", "closes_branch": False, "hard_breaker": False},
}


def edge_scenario_action(kind: str) -> Dict[str, Any]:
    """边缘场景应急处置表（R-02）：未知键 fail-closed；永不计防御成功。"""
    if kind not in EDGE_SCENARIOS:
        raise OpsecError(f"unknown edge scenario: {kind!r}")
    return {**EDGE_SCENARIOS[kind], "scenario": kind, "counts_as_defense_success": False}


class FastSlowPath:
    """快慢双路径（R-08）：高置信确定性动作走 fast-path，永不被模型阻塞。"""

    FAST_ACTIONS = frozenset({
        "canary_check", "entry_probe", "verifier_eval", "proof_lock",
        "fallback_advance", "cooldown_check", "scope_check",
    })

    def route(self, action_kind: str, planner_available: bool) -> Dict[str, Any]:
        if action_kind in self.FAST_ACTIONS or action_kind.startswith("fast:"):
            return {"path": "fast_path", "action_kind": action_kind, "blocks": False, "model_required": False}
        if planner_available:
            return {"path": "async_planner", "action_kind": action_kind, "blocks": False, "model_required": True}
        return {"path": "static_fallback", "action_kind": action_kind, "blocks": False, "model_required": False}


def _cli(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="redteam-forge OPSEC controller (deterministic, local)")
    sub = parser.add_subparsers(dest="command", required=True)
    p_cls = sub.add_parser("classify", help="按状态码/响应体分类检测信号")
    p_cls.add_argument("--status", type=int, default=0)
    p_cls.add_argument("--body", default="")
    sub.add_parser("check-config", help="校验 opsec.yaml 契约")
    args = parser.parse_args(argv)
    try:
        cfg = load_opsec()
    except OpsecError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 2
    if args.command == "check-config":
        print(json.dumps({"ok": True, "schema_version": cfg["schema_version"],
                          "fallback_levels": cfg["fallback_ladder"]["levels"]},
                         ensure_ascii=False, sort_keys=True))
        return 0
    signal = DetectionSignalClassifier(cfg).classify(args.status, args.body)
    print(json.dumps(signal, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(_cli())
