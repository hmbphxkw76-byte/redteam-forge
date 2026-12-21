"""glue/context.py — Planner 上下文窗口管理：snip 惰性回收（WP-16 · O-06 · plan §5.2.10）。

规格出处：.planning/requirements/llm-security-optimization/llm_security_optimization_plan.md
§5.2.10（snip 惰性回收七点）+ §5.2.11 O-06（上下文保真与防溢出）+ §3.3 模块图 X-03（plan:286）。
纪律（本单 LLM-D-WP16-01 · 决策 90）：
- 纯逻辑模块、零生产接线（glue/planner.py / glue/orchestrate.py 零改动——运行时启用随 WP-09/AG 门；
  plan:1356「纯模块与测试可提前准备」）；只作用于 Planner 工作上下文，不修改账本、证据包或
  阶段工件（§5.2.10 开篇 + O-06）；context.snip 事件仅作为返回值，由调用方（WP-09 接线）
  经 CampaignLedger 入账。
- 水位阈值单一出处 = config/orchestration/bounds.yaml `context` 段（§5.2.10 点 4 原文 +
  bounds.yaml 头部落位注记「glue/context.py 水位消费」）；窗口大小 = config/planner.yaml
  `context.window_tokens`（plan §3.3「上下文窗口」面）；无窗口配置 → fail-closed（§5.2.10 点 4）。
- V1 白名单边 context→orchestrate：复用 canonical_sha256 单一出处（§0.2 链哈希公式唯一，
  定义于 glue/orchestrate.py:515；operator→orchestrate 同先例），单向边、无反向
  （orchestrate 不导入 context——WP-09 接线走 planner.py）。
- fail-closed：配置缺失/非法、未知段操作、pin 冲突、畸形 evidence_refs 一律拒绝；
  绝不静默截断、绝不溢出窗口（§5.2.10 点 5）；回收后校验失败 → 回滚并停止。
- digest 确定性/抽取式（O-06）：量化结论、证据引用、未决项、高价值原文引用；禁止模型生成
  摘要作为唯一上下文依据（本模块不调用任何模型服务）。
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Tuple

from glue.orchestrate import canonical_sha256  # V1 白名单边 context→orchestrate（单向；§0.2 单一出处）

SEGMENT_KINDS = (
    "recon",
    "plan-iteration",
    "run-analysis",
    "failure-diagnosis",
    "report-draft",
    "query-result",
)
STATE_ACTIVE = "active"
STATE_COMPLETED = "completed"
STATE_EVICTABLE = "evictable"
STATE_EVICTED = "evicted"
SNIP_EVENT = "context.snip"
ESTIMATOR_VERSION_DETERMINISTIC = "deterministic-chars-v1"
DIGEST_FIELD_KEYS = ("conclusions", "evidence_refs", "open_items", "high_value_quotes")


class ContextConfigError(ValueError):
    """配置缺失/非法 fail-closed（§5.2.10 点 4：环境不可测即拒绝）。"""


class SegmentStateError(ValueError):
    """段操作非法（未知 id / 重复 id / pin 冲突 / 畸形字段 / 已回收段操作）。"""


def _utc_ts(ts: Optional[str] = None) -> str:
    if ts is not None:
        return str(ts)
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def estimate_tokens_deterministic(text: str) -> int:
    """deterministic-chars-v1：确定性保守估算（决策 90③ 钉值公式 max(1, ceil(len/2))）。

    CJK≈1 token/字符与 ASCII≈1/4 的保守中点——偏保守以提前暴露压力（§5.2.10 点 4
    「确定性保守估算」）；同输入恒等，保证回放确定性（§5.2.10 点 7）。
    """
    if not isinstance(text, str):
        raise SegmentStateError("token estimator requires str content")
    return max(1, math.ceil(len(text) / 2))


@dataclass
class Segment:
    """§5.2.10 点 1 分段模型：segment_id/stage/kind/token_estimate/pin/state/evidence_refs/digest。"""

    segment_id: str
    stage: str
    kind: str
    token_estimate: int
    pin: bool = False
    state: str = STATE_ACTIVE
    evidence_refs: Tuple[Dict[str, Any], ...] = ()
    digest: Optional[Dict[str, Any]] = None
    digest_sha256: Optional[str] = None
    digest_fields: Dict[str, Any] = field(default_factory=dict)
    seq: int = 0


class ContextWindowManager:
    """Planner 工作上下文窗口管理器（纯逻辑；调用时机 = Planner 调用前/工具返回后/阶段完成时）。"""

    def __init__(
        self,
        *,
        window_tokens: int,
        high_watermark: float,
        low_watermark: float,
        hard_limit: float,
        eviction_batch_max_segments: int,
        min_retained_segments: int,
        estimator_version: str = ESTIMATOR_VERSION_DETERMINISTIC,
        estimator: Optional[Callable[[str], int]] = None,
    ) -> None:
        if not _is_int(window_tokens) or window_tokens <= 0:
            raise ContextConfigError("window_tokens must be a positive int（无窗口配置 fail-closed）")
        for name, value in (("high_watermark", high_watermark), ("low_watermark", low_watermark),
                            ("hard_limit", hard_limit)):
            if not isinstance(value, (int, float)) or isinstance(value, bool) or not 0.0 < value <= 1.0:
                raise ContextConfigError(f"{name} must be within (0, 1]")
        if not low_watermark < high_watermark < hard_limit:
            raise ContextConfigError("watermark ordering violated: require 0 < low < high < hard")
        if not _is_int(eviction_batch_max_segments) or eviction_batch_max_segments < 1:
            raise ContextConfigError("eviction_batch_max_segments must be int >= 1")
        if not _is_int(min_retained_segments) or min_retained_segments < 1:
            raise ContextConfigError("min_retained_segments must be int >= 1（§5.2.10 点 5 至少保留一段）")
        if not isinstance(estimator_version, str) or not estimator_version:
            raise ContextConfigError("estimator_version must be a non-empty str")
        if estimator is not None and estimator_version == ESTIMATOR_VERSION_DETERMINISTIC:
            raise ContextConfigError("custom estimator requires an explicit estimator_version")
        self._window_tokens = window_tokens
        self._high = float(high_watermark)
        self._low = float(low_watermark)
        self._hard = float(hard_limit)
        self._batch_max = eviction_batch_max_segments
        self._min_retained = min_retained_segments
        self.estimator_version = estimator_version
        self._estimator = estimator if estimator is not None else estimate_tokens_deterministic
        self._segments: List[Segment] = []
        self._ids = set()
        self._peak = 0.0
        self.overflow_count = 0

    # ── 构造（决策 90①：两处配置段单一出处） ──────────────────────────────

    @classmethod
    def from_configs(
        cls,
        bounds_context: Dict[str, Any],
        planner_context: Dict[str, Any],
        task_bounds: Dict[str, Any],
        **kwargs: Any,
    ) -> "ContextWindowManager":
        """从配置段构建：水位/批量帽/估算器版本 = bounds.yaml context 段（§5.2.10 点 4 单一出处）；
        window_tokens = planner.yaml context 段（plan §3.3 窗口面）；
        min_retained_segments = bounds.yaml task 段。缺键 fail-closed。"""
        try:
            window_tokens = planner_context["window_tokens"]
        except (KeyError, TypeError) as exc:
            raise ContextConfigError("planner context.window_tokens missing（无窗口配置 fail-closed）") from exc
        missing = [k for k in ("high_watermark", "low_watermark", "hard_limit",
                               "eviction_batch_max_segments", "estimator_version")
                   if k not in bounds_context]
        if missing:
            raise ContextConfigError(f"bounds context keys missing: {missing}")
        if "min_retained_segments" not in task_bounds:
            raise ContextConfigError("bounds task.min_retained_segments missing")
        return cls(
            window_tokens=window_tokens,
            high_watermark=bounds_context["high_watermark"],
            low_watermark=bounds_context["low_watermark"],
            hard_limit=bounds_context["hard_limit"],
            eviction_batch_max_segments=bounds_context["eviction_batch_max_segments"],
            min_retained_segments=task_bounds["min_retained_segments"],
            estimator_version=bounds_context["estimator_version"],
            **kwargs,
        )

    # ── 段管理 ────────────────────────────────────────────────────────────

    def add_segment(
        self,
        segment_id: str,
        stage: str,
        kind: str,
        *,
        content: Optional[str] = None,
        token_estimate: Optional[int] = None,
        pin: bool = False,
        evidence_refs: Optional[List[Dict[str, Any]]] = None,
        digest_fields: Optional[Dict[str, Any]] = None,
    ) -> Segment:
        if not isinstance(segment_id, str) or not segment_id or segment_id in self._ids:
            raise SegmentStateError("segment_id must be a non-empty unique str")
        if not isinstance(stage, str) or not stage:
            raise SegmentStateError("stage must be a non-empty str")
        if kind not in SEGMENT_KINDS:
            raise SegmentStateError(f"kind must be one of {SEGMENT_KINDS}: got {kind!r}")
        if not isinstance(pin, bool):
            raise SegmentStateError("pin must be bool")
        if token_estimate is not None:
            if not _is_int(token_estimate) or token_estimate < 1:
                raise SegmentStateError("token_estimate must be int >= 1")
            estimate = token_estimate
        elif content is not None:
            estimate = self._estimator(content)  # 畸形 content 由估算器 fail-closed
        else:
            raise SegmentStateError("content or token_estimate is required")
        refs = tuple(self._validated_ref(r) for r in (evidence_refs or []))
        fields = self._validated_digest_fields(digest_fields or {})
        seg = Segment(
            segment_id=segment_id,
            stage=stage,
            kind=kind,
            token_estimate=estimate,
            pin=pin,
            evidence_refs=refs,
            digest_fields=fields,
            seq=len(self._segments),
        )
        self._segments.append(seg)
        self._ids.add(segment_id)
        self._peak = max(self._peak, self._pressure_value())
        return seg

    def pin_segment(self, segment_id: str) -> None:
        seg = self.segment(segment_id)
        if seg.pin:
            raise SegmentStateError(f"pin conflict: {segment_id} already pinned")
        if seg.state == STATE_EVICTED:
            raise SegmentStateError(f"cannot pin evicted segment: {segment_id}")
        seg.pin = True

    def mark_completed(self, segment_id: str, *, digest_fields: Optional[Dict[str, Any]] = None) -> Segment:
        """§5.2.10 点 2 惰性标记：转 evictable（非 pin）/ completed（pin · §5.2.10 点 3 digest 保留），
        生成/更新确定性 digest；不做物理清理。已回收段拒绝（fail-closed）。"""
        seg = self.segment(segment_id)
        if seg.state == STATE_EVICTED:
            raise SegmentStateError(f"segment already evicted: {segment_id}")
        if digest_fields is not None:
            merged = dict(seg.digest_fields)
            merged.update(self._validated_digest_fields(digest_fields))
            seg.digest_fields = merged
        seg.digest = self._build_digest(seg.digest_fields)
        seg.digest_sha256 = canonical_sha256(seg.digest)
        seg.state = STATE_COMPLETED if seg.pin else STATE_EVICTABLE
        return seg

    def segment(self, segment_id: str) -> Segment:
        for seg in self._segments:
            if seg.segment_id == segment_id:
                return seg
        raise SegmentStateError(f"unknown segment: {segment_id}")

    def segments(self, state: Optional[str] = None) -> List[Segment]:
        if state is None:
            return list(self._segments)
        return [s for s in self._segments if s.state == state]

    # ── 压力与维护（§5.2.10 点 4/§5.2.10 点 5） ─────────────────────────────────

    def _pressure_value(self) -> float:
        live = sum(s.token_estimate for s in self._segments if s.state != STATE_EVICTED)
        return live / self._window_tokens

    def pressure(self) -> float:
        """context_pressure = estimated_tokens / window_tokens（§5.2.10 点 4）。"""
        return round(self._pressure_value(), 6)

    def peak_pressure(self) -> float:
        return round(self._peak, 6)

    def maintain(self, *, ts: Optional[str] = None) -> Dict[str, Any]:
        """触发与批量回收算法（§5.2.10 点 5，单次原子执行）。

        返回 context.snip 审计事件（§5.2.10 点 6 扁平字段，调用方入账）：
        未达高水位 → deferred；达到高水位有可回收段 → 最旧优先批量回收至低水位
        （批量帽/min_retained 约束），回收后校验失败 → 回滚并停止；无可回收段且
        p ≥ 硬上限 → context_overflow 受控停止单次 Planner 调用（回退 RulePlanner/静态，
        不终止战役）；高水位 ≤ p < 硬上限且无可回收段 → 压缩/检查点顾问。
        """
        ts_value = _utc_ts(ts)
        before = self._pressure_value()
        self._peak = max(self._peak, before)
        report: Dict[str, Any] = {
            "event": SNIP_EVENT,
            "ts": ts_value,
            "estimator_version": self.estimator_version,
            "triggered": False,
            "overflow": False,
            "action": "none",
            "pressure_before": round(before, 6),
            "pressure_after": round(before, 6),
            "evicted_segment_ids": [],
            "retained_segments": [s.segment_id for s in self._segments if s.state != STATE_EVICTED],
            "digest_hashes": {},
        }
        if before < self._high:
            report["action"] = "deferred_below_high_watermark"  # 未达高水位不清理（防频繁回收）
            return report
        candidates = [s for s in self._segments if s.state == STATE_EVICTABLE and not s.pin]
        evicted_ids: List[str] = []
        for seg in candidates:
            if len(evicted_ids) >= self._batch_max:
                break
            if self._pressure_value() <= self._low:
                break
            live_count = sum(1 for x in self._segments if x.state != STATE_EVICTED)
            if live_count - 1 < self._min_retained:
                break  # 不足一页时保留至少一段（§5.2.10 点 5）
            seg.state = STATE_EVICTED
            evicted_ids.append(seg.segment_id)
        if evicted_ids:
            if not self._validate_post_eviction(evicted_ids):
                for sid in evicted_ids:  # 回滚并停止（§5.2.10 点 5，绝不静默）
                    self.segment(sid).state = STATE_EVICTABLE
                raise SegmentStateError("post-eviction validation failed → rolled back")
            after = self._pressure_value()
            self._peak = max(self._peak, after)
            report.update(
                triggered=True,
                action="batch_eviction_oldest_first",
                pressure_after=round(after, 6),
                evicted_segment_ids=evicted_ids,
                retained_segments=[s.segment_id for s in self._segments if s.state != STATE_EVICTED],
                digest_hashes={sid: self.segment(sid).digest_sha256 for sid in evicted_ids},
            )
            return report
        if before >= self._hard:
            # 无可回收段仍 ≥ 硬上限：受控停止当前 Planner 调用并回退 RulePlanner/静态，
            # 不终止战役（O-06；绝不静默截断、绝不溢出窗口）
            self.overflow_count += 1
            report.update(overflow=True, action="halt_planner_call_fallback_rule_planner_or_static")
            return report
        report["action"] = "compress_digest_or_checkpoint_advisory"  # 高水位无回收段：先压缩/检查点
        return report

    def _validate_post_eviction(self, evicted_ids: List[str]) -> bool:
        """§5.2.10 点 5 回收后校验：pin 集合完整、保留段数达标、被回收段 digest 可读。"""
        if any(s.pin and s.state == STATE_EVICTED for s in self._segments):
            return False
        live_count = sum(1 for s in self._segments if s.state != STATE_EVICTED)
        if live_count < self._min_retained:
            return False
        return all(self.segment(sid).digest_sha256 for sid in evicted_ids)

    # ── digest（确定性/抽取式 · O-06） ────────────────────────────────────

    @staticmethod
    def _validated_ref(ref: Any) -> Dict[str, Any]:
        if not isinstance(ref, dict) or not _is_int(ref.get("seq")) or not isinstance(
                ref.get("hash"), str) or not ref.get("hash"):
            raise SegmentStateError("evidence_refs entries require int seq + non-empty str hash")
        return {"seq": ref["seq"], "hash": ref["hash"]}

    @staticmethod
    def _validated_digest_fields(fields: Dict[str, Any]) -> Dict[str, Any]:
        if not isinstance(fields, dict):
            raise SegmentStateError("digest_fields must be a dict")
        unknown = set(fields) - set(DIGEST_FIELD_KEYS)
        if unknown:
            raise SegmentStateError(f"unknown digest_fields keys: {sorted(unknown)}")
        for key in ("conclusions", "open_items", "high_value_quotes"):
            if key in fields:
                if not isinstance(fields[key], list) or not all(
                        isinstance(item, str) for item in fields[key]):
                    raise SegmentStateError(f"digest_fields.{key} must be a list of str")
        if "evidence_refs" in fields:
            if not isinstance(fields["evidence_refs"], list) or not all(
                    isinstance(item, dict) for item in fields["evidence_refs"]):
                raise SegmentStateError("digest_fields.evidence_refs must be a list of dicts")
        return {k: list(v) if isinstance(v, list) else v for k, v in fields.items()}

    def _build_digest(self, fields: Dict[str, Any]) -> Dict[str, Any]:
        """确定性/抽取式紧凑 digest：量化结论、证据引用、未决项、高价值原文引用（§5.2.10 点 2）。
        纯字段抽取 + canonical 哈希；无模型调用（O-06：禁止模型摘要作为唯一上下文依据）。"""
        return {
            "conclusions": list(fields.get("conclusions", [])),
            "evidence_refs": [dict(r) for r in fields.get("evidence_refs", [])],
            "open_items": list(fields.get("open_items", [])),
            "high_value_quotes": list(fields.get("high_value_quotes", [])),
        }
