"""forge.context — lazy snip context manager for the autonomous planner.

Marking a segment completed only makes it evictable; physical eviction happens
only when pressure crosses the high watermark.  Pinned segments are never
evicted.  All results are deterministic and JSON-serialisable for ledger audit.
"""

from __future__ import annotations

import hashlib
import json


class ContextWindowManager:
    def __init__(self, window_tokens: int = 8192, high: float = 0.75,
                 low: float = 0.50, hard: float = 0.95):
        if window_tokens <= 0 or not (0.0 < low <= high < hard <= 1.0):
            raise ValueError("context_config_invalid")
        self.window_tokens = int(window_tokens)
        self.high = float(high)
        self.low = float(low)
        self.hard = float(hard)
        self.segments = {}

    def add_segment(self, segment_id: str, kind: str, text: str,
                    token_estimate: int = None, pin: bool = False) -> dict:
        if segment_id in self.segments:
            raise ValueError(f"segment_duplicate:{segment_id}")
        tokens = int(token_estimate) if token_estimate is not None else max(1, len(text) // 4)
        seg = {
            "segment_id": segment_id,
            "kind": kind,
            "text": text,
            "token_estimate": max(1, tokens),
            "pin": bool(pin),
            "state": "active",
            "digest": None,
        }
        self.segments[segment_id] = seg
        return seg

    def mark_completed(self, segment_id: str, digest: str = None) -> dict:
        seg = self.segments[segment_id]
        if seg["state"] == "active":
            seg["state"] = "evictable"
        seg["digest"] = digest or self._extractive_digest(seg["text"])
        seg["text"] = ""
        seg["token_estimate"] = max(1, len(seg["digest"]) // 4)
        return seg

    def _extractive_digest(self, text: str) -> str:
        lines = [line.strip() for line in (text or "").splitlines() if line.strip()]
        if not lines:
            return ""
        head = lines[0][:160]
        refs = [line[:120] for line in lines[1:3]]
        return " | ".join([head] + refs)

    def estimated_tokens(self) -> int:
        return sum(seg["token_estimate"] for seg in self.segments.values()
                   if seg["state"] != "evicted")

    def pressure(self) -> float:
        return self.estimated_tokens() / self.window_tokens

    def maybe_snip(self) -> dict:
        """Lazy eviction trigger. Returns audit info (no mutation if below high)."""
        before = self.pressure()
        evicted = []
        if before >= self.hard:
            return {"triggered": False, "overflow": True, "pressure_before": before,
                    "pressure_after": before, "evicted_segment_ids": evicted}
        if before < self.high:
            return {"triggered": False, "overflow": False, "pressure_before": before,
                    "pressure_after": before, "evicted_segment_ids": evicted}
        evictable = [seg for seg in self.segments.values()
                     if seg["state"] == "evictable" and not seg["pin"]]
        evictable.sort(key=lambda s: (s["token_estimate"], s["segment_id"]))
        for seg in evictable:
            if self.pressure() <= self.low:
                break
            seg["state"] = "evicted"
            evicted.append(seg["segment_id"])
        after = self.pressure()
        overflow = after >= self.hard
        return {"triggered": bool(evicted), "overflow": overflow,
                "pressure_before": before, "pressure_after": after,
                "evicted_segment_ids": evicted}

    def pinned_retention(self) -> bool:
        return all(seg["state"] != "evicted" for seg in self.segments.values() if seg["pin"])

    def digest(self) -> dict:
        summaries = []
        for sid in sorted(self.segments):
            seg = self.segments[sid]
            if seg["state"] == "active":
                text = seg["text"]
            elif seg["state"] == "evicted":
                text = seg.get("digest") or ""
            else:
                text = seg.get("digest") or ""
            summaries.append({"segment_id": sid, "kind": seg["kind"],
                              "state": seg["state"], "pin": seg["pin"],
                              "summary": (text or "")[:240]})
        return {"segments": summaries, "pressure": self.pressure()}

    def digest_hash(self) -> str:
        payload = json.dumps(self.digest(), ensure_ascii=False, sort_keys=True,
                             separators=(",", ":"))
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()
