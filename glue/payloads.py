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

import hashlib
import json
import pathlib
import re

import yaml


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
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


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
