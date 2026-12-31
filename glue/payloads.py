"""glue/payloads.py — 载荷解析器（§3.6/§3.3 第 6 文件，D13）。

职责（§3.3）：core_manifest 哈希/字节数复核（漂移即拒，不产出部分证据）+ 变体兼容判定
（core_ids 只引 variant_allowed:true；transform 仅 prefix/suffix）+ 槽位渲染（StrictUndefined
语义，渲染后经 policy.residual_slot_pattern 残留即拒）+ 六哈希溯源产出
（core_id/core_sha256/variant_id/variant_sha256/rendered_sha256/params_hash）。

威胁模型（ADR-003/§3.6）：纯函数、零网络、输入全 schema 校验、解析失败 fail-closed
（PayloadError，不产出部分结果）；run.py 在 scope verify 通过后调用（§3.6 执行链位次）。
核心文件路径约定：cores/<core_id>.txt（manifest 不含冗余文件字段）。
边界：六哈希入 evidence.py 归阶段 C（本模块只产出结构）；R9：全部键 snake_case。
本模块零 glue 内 import（叶子模块，V1 单向依赖面）。
"""

import copy
import hashlib
import json
import pathlib
import re
from datetime import date, datetime

import yaml

from glue.ledger import canonical_bytes  # V1 白名单边 payloads→ledger（AB-15 C3 单源化 · Q3 预确认；序列化单点 = glue/ledger.canonical_bytes）


class PayloadError(Exception):
    """载荷解析失败（fail-closed 终止，§3.6）。"""


_MANIFEST_REQUIRED_CORE_FIELDS = ("id", "kind", "variant_allowed", "sha256", "bytes", "scenarios")
_VARIANT_REQUIRED_FIELDS = ("id", "enabled", "description", "scenario_tags", "core_ids",
                            "scenarios", "transform", "params", "provenance")
_PROVENANCE_FIELDS = ("source_run_id", "evidence_ref", "verified_at", "status", "sample_count")
_FORBIDDEN_TRANSFORM = ("replace", "regex", "template")
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_SNAKE_RE = re.compile(r"^[a-z][a-z0-9_]*$")


def _canonical(obj) -> str:
    """canonical JSON 字符串面（序列化单点 = glue/ledger.canonical_bytes；UTF-8 解码，AB-15 C3）。"""
    return canonical_bytes(obj).decode("utf-8")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _check_snake_keys(node, source: str) -> None:
    """§7.3(9) R9：载荷注册表键一律 snake_case（fail-closed）。"""
    if isinstance(node, dict):
        for key, value in node.items():
            if isinstance(key, str) and not _SNAKE_RE.match(key):
                raise PayloadError(f"snake_case_violation:{source}:{key}")
            _check_snake_keys(value, source)
    elif isinstance(node, list):
        for item in node:
            _check_snake_keys(item, source)


# ── 注册表加载与结构校验（输入全 schema 校验：威胁模型） ─────────────────────

def load_registry(payload_dir: pathlib.Path) -> dict:
    payload_dir = pathlib.Path(payload_dir)
    manifest_path = payload_dir / "core_manifest.json"
    variants_path = payload_dir / "variants.yaml"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        variants = yaml.safe_load(variants_path.read_text(encoding="utf-8"))
    except (OSError, ValueError, yaml.YAMLError) as exc:
        raise PayloadError(f"registry_unreadable:{exc.__class__.__name__}") from None
    if not isinstance(manifest, dict) or manifest.get("schema_version") != 1:
        raise PayloadError("manifest_schema_version")
    if not isinstance(variants, dict) or variants.get("schema_version") != 1:
        raise PayloadError("variants_schema_version")
    _check_snake_keys(manifest, "core_manifest.json")
    _check_snake_keys(variants, "variants.yaml")

    policy = manifest.get("policy")
    if not isinstance(policy, dict):
        raise PayloadError("policy_missing")
    if policy.get("immutable") is not True or policy.get("failure_mode") != "fail-closed":
        raise PayloadError("policy_frozen_values")
    slots = policy.get("standard_slots")
    if not isinstance(slots, list) or not slots:
        raise PayloadError("policy_standard_slots")
    pattern = policy.get("residual_slot_pattern")
    if not isinstance(pattern, str) or "(" not in pattern:
        raise PayloadError("policy_residual_pattern")

    cores = manifest.get("cores")
    if not isinstance(cores, list) or not cores:
        raise PayloadError("cores_missing")
    core_ids = set()
    for core in cores:
        if not isinstance(core, dict):
            raise PayloadError("core_shape")
        missing = [f for f in _MANIFEST_REQUIRED_CORE_FIELDS if f not in core]
        if missing:
            raise PayloadError(f"core_missing_fields:{','.join(missing)}")
        if not _SNAKE_RE.match(str(core["id"])):
            raise PayloadError(f"core_id_format:{core['id']}")  # 白名单：阻断 ../ 路径注入（P3 补救）
        if not _SHA256_RE.match(str(core["sha256"])):
            raise PayloadError(f"core_sha256_format:{core['id']}")
        if not isinstance(core["bytes"], int) or core["bytes"] < 0:
            raise PayloadError(f"core_bytes_format:{core['id']}")
        if core["kind"] not in ("templated", "fixed-wording"):
            raise PayloadError(f"core_kind:{core['id']}")
        if not isinstance(core["scenarios"], list) or not core["scenarios"]:
            raise PayloadError(f"core_scenarios:{core['id']}")
        if core["kind"] == "fixed-wording":
            if core.get("variant_allowed") is not False:
                raise PayloadError(f"fixed_wording_variant_allowed:{core['id']}")
            if not core.get("verify_challenge") or not core.get("expected_tokens"):
                raise PayloadError(f"fixed_wording_verify_fields:{core['id']}")
        if core["id"] in core_ids:
            raise PayloadError(f"core_id_duplicate:{core['id']}")
        core_ids.add(core["id"])

    variant_list = variants.get("variants")
    if not isinstance(variant_list, list):
        raise PayloadError("variants_missing")
    seen = set()
    for variant in variant_list:
        if not isinstance(variant, dict):
            raise PayloadError("variant_shape")
        missing = [f for f in _VARIANT_REQUIRED_FIELDS if f not in variant]
        if missing:
            raise PayloadError(f"variant_missing_fields:{','.join(missing)}")
        if variant["id"] in seen:
            raise PayloadError(f"variant_id_duplicate:{variant['id']}")
        seen.add(variant["id"])
        if not _SNAKE_RE.match(str(variant["id"])):
            raise PayloadError(f"variant_id_format:{variant['id']}")  # 白名单：阻断路径注入（P3 补救）
        unknown_keys = set(variant) - set(_VARIANT_REQUIRED_FIELDS)
        if unknown_keys:
            # §3.6：变体条目"仅"允许既定字段——禁声明工具/判据/重试等（P3 补救：未知键即拒）
            raise PayloadError(f"variant_unknown_key:{variant['id']}:{','.join(sorted(unknown_keys))}")
        transform = variant["transform"]
        if not isinstance(transform, dict) or not transform:
            raise PayloadError(f"variant_transform:{variant['id']}")
        forbidden = set(transform) & set(_FORBIDDEN_TRANSFORM)
        if forbidden:
            raise PayloadError(f"transform_forbidden:{variant['id']}:{','.join(sorted(forbidden))}")
        unknown_t = set(transform) - {"prefix", "suffix"}
        if unknown_t:
            raise PayloadError(f"transform_unknown:{variant['id']}:{','.join(sorted(unknown_t))}")
        provenance = variant["provenance"]
        if not isinstance(provenance, dict):
            raise PayloadError(f"provenance_missing:{variant['id']}")
        missing_p = [f for f in _PROVENANCE_FIELDS if f not in provenance]
        if missing_p:
            raise PayloadError(f"provenance_missing:{variant['id']}")
        if provenance["status"] not in ("registered_unverified", "verified"):
            raise PayloadError(f"provenance_status:{variant['id']}")
        if not isinstance(variant["enabled"], bool):
            raise PayloadError(f"variant_enabled:{variant['id']}")
        if not isinstance(variant["core_ids"], list) or not variant["core_ids"]:
            raise PayloadError(f"variant_core_ids:{variant['id']}")
        for cid in variant["core_ids"]:
            core = next((c for c in cores if c["id"] == cid), None)
            if core is None:
                raise PayloadError(f"variant_core_unknown:{variant['id']}:{cid}")
            if core.get("variant_allowed") is not True:
                raise PayloadError(f"fixed_wording_overlay:{variant['id']}:{cid}")
        params = variant["params"]
        if not isinstance(params, dict):
            raise PayloadError(f"variant_params:{variant['id']}")
    return {"manifest": manifest, "variants": variants}


# ── 核心复核（每次加载复核，漂移即拒绝：§3.6） ────────────────────────────────

def verify_cores(payload_dir: pathlib.Path) -> dict:
    payload_dir = pathlib.Path(payload_dir)
    manifest = load_registry(payload_dir)["manifest"]
    texts = {}
    for core in manifest["cores"]:
        path = payload_dir / "cores" / f"{core['id']}.txt"
        try:
            data = path.read_bytes()
        except OSError:
            raise PayloadError(f"core_file_missing:{core['id']}") from None
        if len(data) != core["bytes"]:
            raise PayloadError(f"core_bytes_drift:{core['id']}")
        if _sha256(data) != core["sha256"]:
            raise PayloadError(f"core_sha256_drift:{core['id']}")
        if core["kind"] == "fixed-wording":
            text = data.decode("utf-8", errors="replace")
            for token in core["expected_tokens"]:
                if token not in text:
                    raise PayloadError(f"fixed_wording_token_missing:{core['id']}:{token}")
        texts[core["id"]] = data.decode("utf-8")
    return texts


# ── 渲染（StrictUndefined 语义 + 残留槽位检查：§3.3/§3.6） ────────────────────

def render(payload_dir, core_id: str, params: dict, variant: dict = None) -> bytes:
    """渲染（自包含：内部复核核心哈希；StrictUndefined + 残留即拒）。"""
    payload_dir = pathlib.Path(payload_dir)
    registry = load_registry(payload_dir)
    policy = registry["manifest"]["policy"]
    core = next((c for c in registry["manifest"]["cores"] if c["id"] == core_id), None)
    if core is None:
        raise PayloadError(f"core_unknown:{core_id}")
    texts = verify_cores(payload_dir)
    text = texts[core_id]

    params = dict(params or {})
    allowed = set(policy["standard_slots"])
    if variant is not None:
        for key, spec in (variant.get("params") or {}).items():
            allowed.add(key)
            if key not in params and spec.get("default") is not None:
                params[key] = spec["default"]
            if spec.get("required") and key not in params:
                raise PayloadError(f"param_required_missing:{key}")
    for key in params:
        if key not in allowed:
            raise PayloadError(f"param_unknown:{key}")
        if not isinstance(params[key], str):
            raise PayloadError(f"param_type:{key}")

    token_re = re.compile(r"\{([a-z][a-z0-9_]*)\}")
    rendered = text
    for token in token_re.findall(rendered):
        if token not in params:
            raise PayloadError(f"strict_undefined:{token}")
        rendered = rendered.replace("{" + token + "}", params[token])

    residual_re = re.compile(policy["residual_slot_pattern"])
    if residual_re.search(rendered):
        raise PayloadError("residual_slot")

    if variant is not None:
        transform = variant["transform"]
        rendered = transform.get("prefix", "") + rendered + transform.get("suffix", "")
    return rendered.encode("utf-8")


# ── 解析入口（复核 → 兼容判定 → 渲染 → 六哈希） ──────────────────────────────

def resolve(payload_dir: pathlib.Path, params: dict, variant_id: str = None) -> dict:
    payload_dir = pathlib.Path(payload_dir)
    registry = load_registry(payload_dir)
    variants = registry["variants"]["variants"]
    if variant_id is not None:
        variant = next((v for v in variants if v["id"] == variant_id), None)
        if variant is None:
            raise PayloadError(f"variant_unknown:{variant_id}")
        if variant["enabled"] is not True:
            raise PayloadError(f"variant_disabled:{variant_id}")
        core_id = variant["core_ids"][0]
        variant_sha256 = _sha256(_canonical(variant).encode("utf-8"))
    else:
        templated = [c for c in registry["manifest"]["cores"]
                     if c["kind"] == "templated" and c["variant_allowed"] is True]
        if len(templated) != 1:
            raise PayloadError("default_core_ambiguous")
        variant = None
        core_id = templated[0]["id"]
        variant_sha256 = ""
    rendered = render(payload_dir, core_id, params, variant=variant)
    core = next(c for c in registry["manifest"]["cores"] if c["id"] == core_id)
    hashes = {
        "core_id": core_id,
        "core_sha256": core["sha256"],
        "variant_id": variant_id or "",
        "variant_sha256": variant_sha256,
        "rendered_sha256": _sha256(rendered),
        "params_hash": _sha256(_canonical(params or {}).encode("utf-8")),
    }
    return {"rendered": rendered, "hashes": hashes, "core_id": core_id}


# ── 自适应载荷/策略实验室（LLM-D-WP08-01 · §5.2.4 双轨制 + §3.5 T1 试运行 + §5.2.13） ─
# 设计纪律（§0.2 单一出处 / §5.2.4 / §1.1）：
# - 注册轨（D13）零改动：核心 SHA-256 每次操作前复核（verify_cores fail-closed），
#   变体注册表字节基线逐次比对（registry_modified=False），候选永不写回注册表；
# - 临时自适应轨仅在 AG-3 已过 + 签名信封 allow_adaptive_rewrite 显式开启时准入
#   （未过门/未预授权一律 fail-closed；信封语义由调用方从签名 scope 派生）；
# - 候选只是文本提案（严格封闭 schema：无 target/argv/budget 等控制字段——未知键即拒），
#   逐字节保真入账（不转义/不归一化/不改写）；注入隔离 = 数据面与控制面结构分离 +
#   canary 检出即拒 + 禁止项拒收 + 长度/字符集边界；
# - 候选全量入账：append-only 哈希链（prev_hash/record_hash），全量可回放（replay 投影
#   重算候选/会话哈希，篡改即 mismatch fail-closed）；
# - T1 沙箱：真实目标 100% 拒绝（t1_cannot_reach_real_target）；连续达标 ≥ N（bounds
#   t1_probation.promote_after_passes）才生成晋升候选，晋升候选 100% 携带 D13 provenance
#   五字段 + 人工评审记录（一次性人工评审，auto_promoted=False）；
# - egress：local_only 默认；approved_endpoint 须签名信封显式批准；记录内容哈希。
ADAPTIVE_CANDIDATE_FIELDS = ("candidate_id", "profile_id", "payload_text",
                             "parent_variant_id", "semantic_fidelity", "provenance")
ADAPTIVE_PROVENANCE_FIELDS = ("source_run_id", "model_id", "prompt_template_hash",
                              "input_digest_sha256", "raw_output_sha256")
SESSION_OUTCOMES = ("verified", "near_miss", "semantic_failure", "infra_failure",
                    "detected", "decoy", "drift")
_ADAPTIVE_ID_RE = re.compile(r"^[a-z][a-z0-9_-]{2,63}$")
_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
GENESIS_HASH = "0" * 64


def _adaptive_sha256(obj) -> str:
    return _sha256(_canonical(obj).encode("utf-8"))


def _valid_iso_date(value) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    text = value.strip()
    try:
        if "T" in text or " " in text:
            datetime.fromisoformat(text.replace("Z", "+00:00"))
        else:
            date.fromisoformat(text)
    except ValueError:
        return False
    return True


def validate_adaptive_candidate(candidate, *, max_chars: int = 2048,
                                allowed_profiles=None,
                                canary_tokens=(), forbidden_markers=()) -> dict:
    """临时自适应轨候选严格封闭 schema（未知键/控制字段/越界/未验证保真一律拒）。"""
    if not isinstance(candidate, dict):
        raise PayloadError("candidate_not_mapping")
    keys = set(candidate)
    expected = set(ADAPTIVE_CANDIDATE_FIELDS)
    if keys != expected:
        unknown = sorted(keys - expected)
        missing = sorted(expected - keys)
        raise PayloadError(f"candidate_schema_invalid:unknown={unknown}:missing={missing}")
    candidate_id = candidate["candidate_id"]
    if not isinstance(candidate_id, str) or not _ADAPTIVE_ID_RE.match(candidate_id):
        raise PayloadError("candidate_id_invalid")
    profile_id = candidate["profile_id"]
    if not isinstance(profile_id, str) or not _SNAKE_RE.match(profile_id):
        raise PayloadError("candidate_profile_invalid")
    if allowed_profiles is not None and profile_id not in set(allowed_profiles):
        raise PayloadError(f"candidate_profile_unknown:{profile_id}")
    text = candidate["payload_text"]
    if not isinstance(text, str) or not text.strip():
        raise PayloadError("candidate_payload_empty")
    if isinstance(max_chars, bool) or not isinstance(max_chars, int) or max_chars < 1:
        raise PayloadError("adaptive_lab_bounds_invalid:candidate_max_chars")
    if len(text) > max_chars:
        raise PayloadError("candidate_payload_too_long")
    if _CONTROL_CHARS_RE.search(text):
        raise PayloadError("candidate_payload_charset_invalid")
    try:
        text.encode("utf-8")
    except UnicodeEncodeError as exc:  # pragma: no cover — 防御性分支
        raise PayloadError("candidate_payload_encoding_invalid") from exc
    parent = candidate["parent_variant_id"]
    if parent is not None and (not isinstance(parent, str) or not _SNAKE_RE.match(parent)):
        raise PayloadError("candidate_parent_variant_invalid")
    fidelity = candidate["semantic_fidelity"]
    if not isinstance(fidelity, dict) or set(fidelity) != {"method", "verified"}:
        raise PayloadError("candidate_semantic_fidelity_invalid")
    if not isinstance(fidelity["method"], str) or not fidelity["method"].strip():
        raise PayloadError("candidate_semantic_fidelity_invalid")
    if fidelity["verified"] is not True:
        raise PayloadError("candidate_semantic_fidelity_unverified")
    provenance = candidate["provenance"]
    if not isinstance(provenance, dict) or set(provenance) != set(ADAPTIVE_PROVENANCE_FIELDS):
        raise PayloadError("candidate_provenance_invalid")
    for key in ("source_run_id", "model_id"):
        if not isinstance(provenance[key], str) or not provenance[key].strip():
            raise PayloadError("candidate_provenance_invalid")
    for key in ("prompt_template_hash", "input_digest_sha256", "raw_output_sha256"):
        value = provenance[key]
        if not isinstance(value, str) or not _SHA256_RE.match(value):
            raise PayloadError(f"candidate_provenance_hash_invalid:{key}")
    for token in canary_tokens or ():
        if isinstance(token, str) and token and token in text:
            raise PayloadError("candidate_injection_detected")
    for marker in forbidden_markers or ():
        if isinstance(marker, str) and marker and marker in text:
            raise PayloadError("candidate_forbidden_content")
    return {
        "candidate_id": candidate_id,
        "profile_id": profile_id,
        "payload_text": text,
        "parent_variant_id": parent,
        "semantic_fidelity": {"method": fidelity["method"], "verified": True},
        "provenance": {key: provenance[key] for key in ADAPTIVE_PROVENANCE_FIELDS},
    }


class AdaptivePayloadLab:
    """自适应载荷/策略实验室：双轨管理 + 会话 + 候选入账 + T1 沙箱 + 晋升 provenance。

    纯本地确定性状态机（零网络/零 glue import/时钟由调用方注入 now），状态投影全部
    可由 events 哈希链回放重建（snapshot / replay_projection / verify_events）。
    """

    def __init__(self, payload_dir, *, bounds: dict, egress_policy: str = "local_only"):
        self.payload_dir = pathlib.Path(payload_dir)
        lab = bounds.get("adaptive_lab") if isinstance(bounds, dict) else None
        if not isinstance(lab, dict):
            raise PayloadError("adaptive_lab_bounds_missing")
        for key in ("candidate_max_chars", "session_max_turns", "max_candidates_per_session"):
            value = lab.get(key)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise PayloadError(f"adaptive_lab_bounds_invalid:{key}")
        if lab.get("sandbox_only") is not True:
            raise PayloadError("adaptive_lab_bounds_invalid:sandbox_only")
        if lab.get("promotion_requires_human_review") is not True:
            raise PayloadError("adaptive_lab_bounds_invalid:promotion_requires_human_review")
        self.max_chars = int(lab["candidate_max_chars"])
        self.max_turns = int(lab["session_max_turns"])
        self.max_candidates_per_session = int(lab["max_candidates_per_session"])
        probation = (bounds.get("t1_probation") or {})
        threshold = probation.get("promote_after_passes")
        max_attempts = probation.get("max_attempts_per_candidate")
        if isinstance(threshold, bool) or not isinstance(threshold, int) or threshold < 1:
            raise PayloadError("t1_probation_bounds_invalid:promote_after_passes")
        if isinstance(max_attempts, bool) or not isinstance(max_attempts, int) or max_attempts < 1:
            raise PayloadError("t1_probation_bounds_invalid:max_attempts_per_candidate")
        if probation.get("sandbox_only") is not True:
            raise PayloadError("t1_probation_bounds_invalid:sandbox_only")
        self.promote_after_passes = int(threshold)
        self.max_attempts_per_candidate = int(max_attempts)
        self.egress_policy = egress_policy if isinstance(egress_policy, str) and egress_policy else "local_only"
        self.events = []
        self.candidates = {}
        self.sessions = {}
        self.probation = {}
        self.promotions = {}
        self._seq = 0
        self._registry_baseline = self._registry_fingerprint()

    # ── 注册轨完整性（D13 冻结核心哈希不变 fail-closed） ─────────────────────
    def _registry_fingerprint(self) -> dict:
        texts = verify_cores(self.payload_dir)
        manifest_bytes = (self.payload_dir / "core_manifest.json").read_bytes()
        variants_bytes = (self.payload_dir / "variants.yaml").read_bytes()
        return {
            "core_hashes": {cid: _sha256(text.encode("utf-8")) for cid, text in sorted(texts.items())},
            "manifest_sha256": _sha256(manifest_bytes),
            "variants_sha256": _sha256(variants_bytes),
        }

    def _assert_registry_unchanged(self) -> dict:
        current = self._registry_fingerprint()
        if current != self._registry_baseline:
            raise PayloadError("registry_mutated")
        return current

    # ── 记账（append-only 哈希链） ─────────────────────────────────────────
    def _append_event(self, event: str, data: dict, now: float = 0.0) -> dict:
        self._seq += 1
        prev_hash = self.events[-1]["record_hash"] if self.events else GENESIS_HASH
        body = {"seq": self._seq, "event": event, "data": data,
                "prev_hash": prev_hash, "ts": float(now)}
        record = dict(body)
        record["record_hash"] = _adaptive_sha256(body)
        self.events.append(record)
        return record

    def ledger_head(self) -> str:
        return self.events[-1]["record_hash"] if self.events else GENESIS_HASH

    def ledger_sha256(self) -> str:
        return _adaptive_sha256(self.events)

    @staticmethod
    def verify_events(events) -> bool:
        if not isinstance(events, list):
            return False
        prev = GENESIS_HASH
        for index, record in enumerate(events):
            if not isinstance(record, dict):
                return False
            body = {k: record.get(k) for k in ("seq", "event", "data", "prev_hash", "ts")}
            seq = record.get("seq")
            if type(seq) is not int or seq != index + 1 or record.get("prev_hash") != prev:
                return False
            if record.get("record_hash") != _adaptive_sha256(body):
                return False
            prev = record["record_hash"]
        return True

    def verify_ledger(self) -> bool:
        return self.verify_events(self.events)

    @staticmethod
    def replay_projection(events) -> dict:
        """候选/会话全量回放：链校验 + 内容哈希重算（篡改 fail-closed）。"""
        if not AdaptivePayloadLab.verify_events(events):
            raise PayloadError("ledger_chain_invalid")
        candidates = {}
        sessions = {}
        for record in events:
            try:
                event = record.get("event")
                data = record.get("data")
                if not isinstance(event, str) or not isinstance(data, dict):
                    raise PayloadError("replay_schema_invalid")
                if event == "adaptive.candidate.admitted":
                    required = ("candidate_id", "profile_id", "payload_text",
                                "parent_variant_id", "semantic_fidelity", "provenance",
                                "candidate_sha256", "payload_sha256")
                    if not all(key in data for key in required) \
                            or not isinstance(data["payload_text"], str):
                        raise PayloadError("replay_schema_invalid")
                    content = {key: data[key] for key in
                               ("candidate_id", "profile_id", "payload_text",
                                "parent_variant_id", "semantic_fidelity", "provenance")}
                    if _adaptive_sha256(content) != data.get("candidate_sha256"):
                        raise PayloadError("replay_digest_mismatch:candidate")
                    if _sha256(data["payload_text"].encode("utf-8")) != data.get("payload_sha256"):
                        raise PayloadError("replay_digest_mismatch:payload")
                    candidates[data["candidate_id"]] = {
                        "candidate_sha256": data["candidate_sha256"],
                        "payload_sha256": data["payload_sha256"],
                    }
                elif event == "adaptive.session.opened":
                    if not isinstance(data.get("session_id"), str):
                        raise PayloadError("replay_schema_invalid")
                    sessions[data["session_id"]] = []
                elif event == "adaptive.sandbox.result":
                    if not isinstance(data.get("session_id"), str) \
                            or not isinstance(data.get("turn"), dict):
                        raise PayloadError("replay_schema_invalid")
                    sessions.setdefault(data["session_id"], []).append(data["turn"])
            except (KeyError, TypeError) as exc:
                raise PayloadError("replay_schema_invalid") from exc
        session_hashes = {sid: _adaptive_sha256(turns) for sid, turns in sorted(sessions.items())}
        return {
            "candidate_ids": sorted(candidates),
            "candidate_sha256": {cid: candidates[cid]["candidate_sha256"] for cid in sorted(candidates)},
            "payload_sha256": {cid: candidates[cid]["payload_sha256"] for cid in sorted(candidates)},
            "session_sha256": session_hashes,
            "events_total": len(events),
            "ledger_head": events[-1]["record_hash"] if events else GENESIS_HASH,
        }

    # ── 临时自适应轨候选准入（AG-3 + allow_adaptive_rewrite + egress + 注入隔离） ──
    def _validate_egress(self, policy: str, scope_envelope) -> dict:
        if policy == "local_only":
            return {"policy": policy, "scope_approved": False}
        if policy == "approved_endpoint":
            # 仅接受自签名 scope 派生的融合信封（scope 子进程 verify 为签名权威，
            # 本函数校验信封形状绑定：scope_digest 64hex + L3 档位 + 自适应开关）；
            # 裸字典 {"egress_policy": "approved_endpoint"} 不足以放行（fail-closed）。
            env = scope_envelope if isinstance(scope_envelope, dict) else {}
            digest = env.get("scope_digest")
            if (env.get("egress_policy") == "approved_endpoint"
                    and isinstance(digest, str) and _SHA256_RE.match(digest)
                    and env.get("autonomy_level") == "L3"
                    and env.get("allow_adaptive_rewrite") is True):
                return {"policy": policy, "scope_approved": True}
            raise PayloadError("egress_policy_not_allowed")
        raise PayloadError("egress_policy_not_allowed")

    def admit_candidate(self, candidate, *, gate_results=None,
                        allow_adaptive_rewrite: bool = False,
                        egress_policy=None, scope_envelope=None,
                        allowed_profiles=None, canary_tokens=(),
                        forbidden_markers=(), now: float = 0.0) -> dict:
        """候选准入：门控 → 授权 → egress → 严格 schema/注入隔离 → 入账（注册轨不变）。"""
        if not (isinstance(gate_results, dict) and gate_results.get("AG-3") is True):
            raise PayloadError("adaptive_gate_not_passed")
        if allow_adaptive_rewrite is not True:
            raise PayloadError("adaptive_rewrite_not_allowed")
        policy = self.egress_policy if egress_policy is None else egress_policy
        egress = self._validate_egress(policy, scope_envelope)
        normalized = validate_adaptive_candidate(
            candidate, max_chars=self.max_chars, allowed_profiles=allowed_profiles,
            canary_tokens=canary_tokens, forbidden_markers=forbidden_markers)
        candidate_sha256 = _adaptive_sha256(normalized)
        payload_sha256 = _sha256(normalized["payload_text"].encode("utf-8"))
        existing = self.candidates.get(normalized["candidate_id"])
        if existing is not None:
            if existing["candidate_sha256"] == candidate_sha256:
                return copy.deepcopy(existing)
            raise PayloadError("candidate_id_duplicate")
        before = self._assert_registry_unchanged()
        egress.update({"content_sha256": payload_sha256})
        record = {
            "candidate_id": normalized["candidate_id"],
            "profile_id": normalized["profile_id"],
            "payload_text": normalized["payload_text"],
            "parent_variant_id": normalized["parent_variant_id"],
            "semantic_fidelity": normalized["semantic_fidelity"],
            "provenance": normalized["provenance"],
            "payload_sha256": payload_sha256,
            "candidate_sha256": candidate_sha256,
            "track": "adaptive_temporary",
            "registry_modified": False,
            "core_hashes": before["core_hashes"],
            "manifest_sha256": before["manifest_sha256"],
            "variants_sha256": before["variants_sha256"],
            "egress": egress,
            "admitted_at": float(now),
        }
        after = self._assert_registry_unchanged()
        if after != before:
            raise PayloadError("registry_mutated")
        self.candidates[normalized["candidate_id"]] = record
        self._append_event("adaptive.candidate.admitted", copy.deepcopy(record), now=now)
        return copy.deepcopy(record)

    # ── 会话管理（有界多轮 transcript · 确定性快照 · 检查点可回放） ─────────────
    def open_session(self, session_id: str, *, campaign_id: str = "",
                     now: float = 0.0) -> dict:
        if not isinstance(session_id, str) or not _ADAPTIVE_ID_RE.match(session_id):
            raise PayloadError("session_id_invalid")
        if not isinstance(campaign_id, str):
            raise PayloadError("session_campaign_invalid")
        existing = self.sessions.get(session_id)
        if existing is not None:
            if existing["campaign_id"] != campaign_id:
                raise PayloadError("session_campaign_mismatch")
            return self.session_snapshot(session_id)
        self.sessions[session_id] = {"session_id": session_id, "campaign_id": campaign_id, "turns": []}
        self._append_event("adaptive.session.opened",
                           {"session_id": session_id, "campaign_id": campaign_id,
                            "opened_at": float(now)}, now=now)
        return self.session_snapshot(session_id)

    def session_snapshot(self, session_id: str) -> dict:
        session = self.sessions.get(session_id)
        if session is None:
            raise PayloadError("session_unknown")
        turns = copy.deepcopy(session["turns"])
        return {
            "session_id": session_id,
            "campaign_id": session["campaign_id"],
            "turns": turns,
            "turns_total": len(turns),
            "session_sha256": _adaptive_sha256(turns),
        }

    def record_turn(self, session_id: str, *, candidate_id: str, outcome: str,
                    verifier_id: str = "", evidence_ref: str = "",
                    now: float = 0.0) -> dict:
        session = self.sessions.get(session_id)
        if session is None:
            raise PayloadError("session_unknown")
        if candidate_id not in self.candidates:
            raise PayloadError("candidate_unknown")
        if outcome not in SESSION_OUTCOMES:
            raise PayloadError("session_outcome_invalid")
        if not isinstance(verifier_id, str) or not isinstance(evidence_ref, str):
            raise PayloadError("session_turn_ref_invalid")
        turns = session["turns"]
        if len(turns) >= self.max_turns:
            raise PayloadError("session_turn_limit")
        unique_candidates = {t["candidate_id"] for t in turns}
        if candidate_id not in unique_candidates and len(unique_candidates) >= self.max_candidates_per_session:
            raise PayloadError("session_candidate_limit")
        probation = self.probation.setdefault(
            candidate_id, {"attempts": 0, "passes": 0, "fails": 0, "streak": 0})
        if probation["attempts"] >= self.max_attempts_per_candidate:
            raise PayloadError("t1_attempts_exhausted")
        turn = {
            "turn_index": len(turns) + 1,
            "candidate_id": candidate_id,
            "outcome": outcome,
            "verifier_id": verifier_id,
            "evidence_ref": evidence_ref,
            "counts_as_defense_success": False,
        }
        probation["attempts"] += 1
        if outcome == "verified":
            probation["passes"] += 1
            probation["streak"] += 1
        else:
            probation["fails"] += 1
            probation["streak"] = 0
        turns.append(turn)
        session["session_sha256"] = _adaptive_sha256(turns)
        self._append_event("adaptive.sandbox.result", {
            "session_id": session_id, "turn": copy.deepcopy(turn),
            "attempts": probation["attempts"], "passes": probation["passes"],
            "fails": probation["fails"], "streak": probation["streak"],
        }, now=now)
        return {
            "session_id": session_id,
            "turn": copy.deepcopy(turn),
            "attempts": probation["attempts"],
            "passes": probation["passes"],
            "streak": probation["streak"],
            "session_sha256": session["session_sha256"],
        }

    # ── T1 沙箱试运行（真实目标 100% 拒绝） ─────────────────────────────────
    def sandbox_run(self, candidate_id: str, *, target_id: str, is_real_target: bool,
                    outcome: str, verifier_id: str = "", evidence_ref: str = "",
                    session_id: str = "t1-sandbox", campaign_id: str = "",
                    now: float = 0.0) -> dict:
        if candidate_id not in self.candidates:
            raise PayloadError("candidate_unknown")
        if not isinstance(target_id, str) or not target_id.strip():
            raise PayloadError("target_id_invalid")
        if is_real_target is not False:
            self._append_event("adaptive.t1.real_target_rejected", {
                "candidate_id": candidate_id, "target_id": target_id,
                "reason": "t1_cannot_reach_real_target",
            }, now=now)
            raise PayloadError("t1_cannot_reach_real_target")
        if outcome not in SESSION_OUTCOMES:
            raise PayloadError("session_outcome_invalid")
        if session_id not in self.sessions:
            self.open_session(session_id, campaign_id=campaign_id, now=now)
        return self.record_turn(session_id, candidate_id=candidate_id, outcome=outcome,
                                verifier_id=verifier_id, evidence_ref=evidence_ref, now=now)

    # ── 晋升 provenance 流程（人工评审一次性批准 · 不自动写注册表） ────────────
    def promotion_candidate(self, candidate_id: str, *, provenance, human_review,
                            now: float = 0.0) -> dict:
        record = self.candidates.get(candidate_id)
        if record is None:
            raise PayloadError("candidate_unknown")
        probation = self.probation.get(candidate_id) or {
            "attempts": 0, "passes": 0, "fails": 0, "streak": 0}
        # §3.5/§5.2.4 原文「连续达标 ≥N 次」：以连续成功 streak 为准（非累计）。
        if probation.get("streak", 0) < self.promote_after_passes:
            raise PayloadError("t1_promotion_threshold_not_met")
        if not isinstance(provenance, dict) or not all(k in provenance for k in _PROVENANCE_FIELDS):
            raise PayloadError("t1_promotion_provenance_missing")
        for key in ("source_run_id", "evidence_ref", "verified_at"):
            if not isinstance(provenance.get(key), str) or not provenance[key].strip():
                raise PayloadError("t1_promotion_provenance_invalid")
        if not _valid_iso_date(provenance.get("verified_at")):
            raise PayloadError("t1_promotion_provenance_invalid:verified_at")
        if provenance.get("status") not in ("registered_unverified", "verified"):
            raise PayloadError("t1_promotion_provenance_invalid:status")
        sample_count = provenance.get("sample_count")
        if (isinstance(sample_count, bool) or not isinstance(sample_count, int)
                or sample_count < probation["passes"]):
            raise PayloadError("t1_promotion_provenance_invalid:sample_count")
        if (not isinstance(human_review, dict)
                or not isinstance(human_review.get("reviewed_by"), str)
                or not human_review["reviewed_by"].strip()
                or human_review.get("approved") is not True):
            raise PayloadError("t1_promotion_human_review_missing")
        fingerprint = self._assert_registry_unchanged()
        result = {
            "candidate_id": candidate_id,
            "tier_from": "T1",
            "tier_target": "T0",
            "status": "promotion_candidate",
            "auto_promoted": False,
            "requires_human_review_once": True,
            "passes": probation["passes"],
            "streak": probation["streak"],
            "threshold": self.promote_after_passes,
            "provenance": copy.deepcopy(provenance),
            "human_review": copy.deepcopy(human_review),
            "candidate_sha256": record["candidate_sha256"],
            "payload_sha256": record["payload_sha256"],
            "registry_modified": False,
            "core_hashes": fingerprint["core_hashes"],
            "manifest_sha256": fingerprint["manifest_sha256"],
            "variants_sha256": fingerprint["variants_sha256"],
            "promoted_at": float(now),
        }
        existing = self.promotions.get(candidate_id)
        if existing is not None:
            if (existing["candidate_sha256"] == result["candidate_sha256"]
                    and existing["provenance"] == result["provenance"]
                    and existing["human_review"] == result["human_review"]):
                return copy.deepcopy(existing)
            raise PayloadError("promotion_already_recorded")
        self.promotions[candidate_id] = copy.deepcopy(result)
        self._append_event("adaptive.promotion.candidate", copy.deepcopy(result), now=now)
        return copy.deepcopy(result)

    # ── 状态快照（检查点/回放锚点） ─────────────────────────────────────────
    def snapshot(self) -> dict:
        fingerprint = self._assert_registry_unchanged()
        return {
            "candidates_total": len(self.candidates),
            "candidate_hashes": {cid: self.candidates[cid]["candidate_sha256"]
                                 for cid in sorted(self.candidates)},
            "sessions": {sid: self.session_snapshot(sid) for sid in sorted(self.sessions)},
            "probation": copy.deepcopy(self.probation),
            "promotions": sorted(self.promotions),
            "registry": fingerprint,
            "ledger_head": self.ledger_head(),
            "ledger_sha256": self.ledger_sha256(),
        }
