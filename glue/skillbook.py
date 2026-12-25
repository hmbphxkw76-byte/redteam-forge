"""glue/skillbook.py — EngagementPlan IR 编译入口骨架（SDE-A-02）。

规格出处（只引用不复述）：设计 §三 3.1 skillbook 行（参数绑定 + 语义校验 → 编译
EngagementPlan IR → 降为 playbook/attack_path 节点；确定性排序；plan_hash；只消费
skillspec 与 config 静态资产；编译期禁止条件分支依赖运行期秘密/网络）｜§四 4.4
EngagementPlan IR（:225-248：节点 DAG 仅由显式 depends_on 定义，列表顺序不承载语义；
同 procedure 同参数编译输出字节相同并附 plan_hash；timebox_seconds 编译期由钉定
profile 的 timebox_seconds × procedure timebox_ratio 解析）。
V1 边白名单（SDE-A-02）：skillbook→skillspec 单向边，无反向边。
"""
from __future__ import annotations

import hashlib
import json
import math
import pathlib
from typing import Any, Optional

from glue.skillspec import (SkillSpecError, _WHOLE_PLACEHOLDER_RE,  # noqa: E402
                            _err, load_known_verifiers, validate_payload_refs,
                            validate_skill_spec)

_IR_SCHEMA_VERSION = 1

_REPO_CONFIG_VERIFIERS = (pathlib.Path(__file__).resolve().parents[1]
                          / "config" / "orchestration" / "verifiers.yaml")


def canonical_bytes(obj: Any) -> bytes:
    """确定性序列化（plan_hash 字节确定口径：sorted keys / 紧凑分隔符 / UTF-8）。"""
    return json.dumps(obj, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":")).encode("utf-8")


def _bind_value(value: Any, bound: dict, errors: list, ctx: str) -> Any:
    if isinstance(value, str) and "{" in value:
        m = _WHOLE_PLACEHOLDER_RE.fullmatch(value)
        if m is None:
            errors.append(_err("SKILL_SCHEMA_INVALID",
                               f"placeholder_concat:{ctx}"))
            return value
        name = m.group(1)
        if name not in bound:
            errors.append(_err("SKILL_PARAM_UNBOUND", f"{name}:{ctx}"))
            return value
        return bound[name]
    return value


def _check_binding_types(params: dict, param_defs: dict, errors: list) -> None:
    for name, value in params.items():
        pdef = param_defs.get(name)
        if pdef is None:
            errors.append(_err("SKILL_SCHEMA_INVALID", f"unknown_binding:{name}"))
            continue
        ptype = pdef.get("type")
        ok = True
        if ptype == "enum":
            ok = isinstance(pdef.get("values"), list) and value in pdef["values"]
        elif ptype == "string":
            ok = isinstance(value, str)
        elif ptype == "int":
            ok = isinstance(value, int) and not isinstance(value, bool)
        elif ptype == "float":
            ok = isinstance(value, (int, float)) and not isinstance(value, bool)
        elif ptype == "bool":
            ok = isinstance(value, bool)
        if not ok:
            errors.append(_err("SKILL_SCHEMA_INVALID",
                               f"binding_type:{name}:{ptype}"))


def compile_plan(spec: dict, procedure_id: str, params: Optional[dict], *,
                 registry_doc: Optional[dict] = None,
                 payload_dir=None,
                 known_verifiers: Optional[frozenset] = None,
                 allowed_tiers=("T0", "T1"),
                 profile_timebox_seconds: Optional[int] = None,
                 engagement_id: Optional[str] = None) -> dict:
    """编译 EngagementPlan IR（§4.4 形态；任何判据不满足即 fail-closed）。"""
    if known_verifiers is None:
        known_verifiers = load_known_verifiers(_REPO_CONFIG_VERIFIERS)
    errors = validate_skill_spec(spec, registry_doc=registry_doc,
                                 known_verifiers=known_verifiers,
                                 allowed_tiers=allowed_tiers)
    if payload_dir is not None:
        errors.extend(validate_payload_refs(spec, payload_dir))

    proc = None
    for candidate in spec.get("procedures", []) or []:
        if isinstance(candidate, dict) and candidate.get("id") == procedure_id:
            proc = candidate
            break
    if proc is None:
        errors.append(_err("SKILL_SCHEMA_INVALID",
                           f"procedure_unknown:{procedure_id}"))

    param_defs = spec.get("params", {}) if isinstance(spec.get("params"), dict) else {}
    given = dict(params or {})
    _check_binding_types(given, param_defs, errors)
    for name, pdef in param_defs.items():
        if name not in given and "default" not in pdef and pdef.get("required"):
            errors.append(_err("SKILL_PARAM_UNBOUND", f"required_param_missing:{name}"))

    if errors:
        raise SkillSpecError(errors)

    # 绑定（声明值 > default；绑定后仍 fail-closed 复核占位符）
    bound = {}
    for name, pdef in param_defs.items():
        if name in given:
            bound[name] = given[name]
        elif "default" in pdef:
            bound[name] = pdef["default"]

    bind_errors = []
    nodes = []
    for step in proc.get("steps", []):
        step_params = step.get("params") or {}
        bindings = {key: _bind_value(value, bound, bind_errors,
                                     f"{step.get('id')}.{key}")
                    for key, value in step_params.items()}
        node = {"node_id": step["id"], "action_ref": step["action_ref"],
                "depends_on": list(step.get("depends_on") or []),
                "bindings": bindings}
        if step.get("on"):
            node["on"] = step["on"]
        if step.get("success_signals"):
            node["verifiers"] = list(step["success_signals"])
        nodes.append(node)
    if bind_errors:
        raise SkillSpecError(bind_errors)

    nodes.sort(key=lambda n: n["node_id"])  # 确定性排序：列表顺序不承载语义（§4.4）

    budget = None
    if profile_timebox_seconds is not None:
        ratio = proc.get("timebox_ratio", 1.0)
        budget = {"timebox_seconds": int(math.floor(profile_timebox_seconds * ratio)),
                  "timebox_ratio": ratio}

    canonical = {
        "schema_version": _IR_SCHEMA_VERSION,
        "skill_id": spec["skill"],
        "skill_version": spec["version"],
        "procedure_id": procedure_id,
        "params": bound,
        "nodes": nodes,
        "proof_requirements": list(proc["proof_requirements"]),
        "fallback_plan_ids": [],
    }
    if budget is not None:
        canonical["budget"] = budget
    digest = hashlib.sha256(canonical_bytes(canonical)).hexdigest()
    ir = dict(canonical)
    ir["plan_hash"] = "sha256:" + digest
    ir["plan_id"] = "plan-" + digest[:12]
    if engagement_id is not None:
        ir["engagement_id"] = engagement_id
    return ir
