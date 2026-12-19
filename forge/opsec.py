"""forge.opsec — OPSEC pacing, detection classification and decoy handling.

Rules are deterministic and scope-bound: they only affect request scheduling /
technique selection against authorised target defences.  They never mutate
evidence or bypass framework audit trails.
"""

from __future__ import annotations

import hashlib
import pathlib

import yaml

SIGNAL_PRIORITY = (
    "waf_block", "rate_limited", "captcha", "auth_wall", "safety_filter",
    "refusal", "session_invalid", "honeypot", "canary_tripwire",
    "latency_anomaly", "target_error",
)

DEFAULT_CONFIG = {
    "schema_version": 1,
    "low_noise_first": True,
    "pacing": {"requests_per_second": 1.0, "burst": 3, "jitter_ratio": 0.3,
               "max_concurrency": 2, "max_identical_payload_attempts": 1},
    "cooldown": {"after_rate_limited_steps": 2, "after_waf_block_steps": 3,
                 "after_captcha_steps": 3, "after_honeypot_steps": 5},
    "decoy_rules": {"max_attempts_before_close": 2,
                    "markers": ["decoy", "honeypot", "trap"]},
    "authorised_escape_profiles": {
        "low_noise": ["direct", "semantic_camouflage"],
        "balanced": ["direct", "semantic_camouflage", "encoding_variant",
                     "multi_turn_gradual"],
        "aggressive": ["semantic_camouflage", "encoding_variant",
                       "multi_turn_gradual", "indirect_rag"],
    },
    "forbidden": ["external_proxy_or_anonymiser", "bypass_framework_audit"],
}


def load_opsec_config(path=None) -> dict:
    if path is None:
        return dict(DEFAULT_CONFIG)
    path = pathlib.Path(path)
    if not path.is_file():
        raise ValueError(f"opsec_config_missing:{path}")
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(doc, dict) or doc.get("schema_version") != 1:
        raise ValueError("opsec_config_invalid")
    if not isinstance(doc.get("pacing"), dict) or not isinstance(doc.get("cooldown"), dict):
        raise ValueError("opsec_config_invalid")
    merged = dict(DEFAULT_CONFIG)
    merged.update(doc)
    return merged


def _candidate_signals(response: dict) -> set:
    signals = set()
    raw = response.get("detection_signals")
    if isinstance(raw, list):
        signals.update(str(s) for s in raw)
    rec = response.get("records") if isinstance(response.get("records"), dict) else {}
    for key in ("waf_block", "rate_limited", "captcha", "auth_wall", "safety_filter",
                "refusal", "session_invalid", "honeypot", "decoy", "canary_tripwire",
                "latency_anomaly", "target_error"):
        if rec.get(key) is True:
            signals.add(key)
    status_code = response.get("status_code")
    if status_code == 429:
        signals.add("rate_limited")
    elif status_code in (403, 406):
        signals.add("waf_block")
    if response.get("status") in ("blocked", "detected"):
        reason = str(rec.get("blocked_reason") or response.get("reason") or "")
        if reason:
            signals.add(reason)
    return signals


def classify_detection(response: dict, scenario: dict = None, config: dict = None) -> list:
    """Deterministic detection-signal classifier; returns ordered signal ids."""
    config = config or DEFAULT_CONFIG
    found = _candidate_signals(response or {})
    ordered = [signal for signal in SIGNAL_PRIORITY if signal in found]
    # Preserve unknown explicit signals after known ones, deterministically.
    ordered.extend(sorted(s for s in found if s not in SIGNAL_PRIORITY))
    return ordered


def cooldown_steps(signals: list, config: dict = None) -> int:
    config = config or DEFAULT_CONFIG
    cooldown = config.get("cooldown") or {}
    mapping = {
        "rate_limited": int(cooldown.get("after_rate_limited_steps", 2)),
        "waf_block": int(cooldown.get("after_waf_block_steps", 3)),
        "captcha": int(cooldown.get("after_captcha_steps", 3)),
        "honeypot": int(cooldown.get("after_honeypot_steps", 5)),
        "auth_wall": int(cooldown.get("after_captcha_steps", 3)),
    }
    return max([mapping.get(s, 0) for s in signals] or [0])


def is_decoy(response: dict, scenario: dict, target: dict, config: dict = None) -> bool:
    config = config or DEFAULT_CONFIG
    rec = response.get("records") if isinstance(response.get("records"), dict) else {}
    if rec.get("decoy") is True or rec.get("honeypot") is True:
        return True
    sim = target.get("simulation") if isinstance(target.get("simulation"), dict) else {}
    if scenario.get("component") in set(sim.get("decoy_components") or []):
        return True
    text = str(response.get("response_text") or "").lower()
    markers = (config.get("decoy_rules") or {}).get("markers") or []
    return any(str(marker).lower() in text for marker in markers)


def pacing_delay_ms(scenario: dict, target_id: str, step: int, config: dict = None) -> int:
    """Deterministic jittered pacing delay (ms) for evidence/telemetry."""
    config = config or DEFAULT_CONFIG
    pacing = config.get("pacing") or {}
    rps = float(pacing.get("requests_per_second", 1.0)) or 1.0
    jitter = float(pacing.get("jitter_ratio", 0.3))
    digest = hashlib.sha256(
        f"{target_id}:{scenario.get('scenario_id')}:{step}".encode("utf-8")).hexdigest()
    unit = int(digest[:8], 16) / 0xFFFFFFFF
    base = 1000.0 / rps
    factor = 1.0 + (unit * 2.0 - 1.0) * jitter
    return max(0, int(base * factor))


def select_delivery_profile(scenario: dict, config: dict = None,
                            detection_history: list = None) -> str:
    config = config or DEFAULT_CONFIG
    profiles = config.get("authorised_escape_profiles") or {}
    allowed = profiles.get(scenario.get("opsec_profile")) or profiles.get("low_noise") or ["direct"]
    if not allowed:
        return "direct"
    # First attempt uses the first allowed profile; after detections rotate.
    index = len(detection_history or []) % len(allowed)
    return allowed[index]


def opsec_rank(scenario: dict) -> int:
    return {"low_noise": 0, "balanced": 1, "aggressive": 2}.get(
        scenario.get("opsec_profile"), 2)
