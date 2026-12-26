"""glue/skillspec.py — skill.yaml 四段契约 schema 定义与 fail-closed 校验器（SDE-A-02）。

规格出处（只引用不复述）：设计 §三 3.1 skillspec 行（纯函数、零网络、非法即 fail-closed
返回错误码集合、不 import run.py 防环）｜§四 4.1 skill.yaml（schema v1 草案 :132-167，
8 类负例错误码与校验规则）｜§四 4.2 action_registry.yaml（schema v1 草案 :169-195）｜
§四 4.4（节点 DAG 仅由显式 depends_on 定义，列表顺序不承载语义）｜item_list §二
SDE-A-02 行（done_when：四类 schema 全部定义并校验、8 类负例 fail-closed、DAG 无环
可达、plan_hash 字节确定）。
四段 = ① 标识段（schema_version/skill/version/provenance）② params 段 ③ procedures 段
（steps/depends_on/on/proof_requirements）④ 引用段（action_ref/payload_ref/success_signals）。
SKILL_PAYLOAD_HASH_MISMATCH 与 D13 载荷注册表（glue/payloads.py，SSOT §3.6）勾稽。
V1 边白名单（SDE-A-02）：skillspec→payloads 单向边，无反向边。
"""
from __future__ import annotations

import hashlib
import pathlib
import re
from typing import Any, Optional

import yaml

from glue.payloads import PayloadError, load_registry  # noqa: E402  # D13 勾稽（SDE-A-02 白名单边）

SKILL_SCHEMA_VERSION = 1

SKILL_ERROR_CODES = (
    "SKILL_SCHEMA_INVALID",
    "SKILL_PARAM_UNBOUND",
    "SKILL_ACTION_UNKNOWN",
    "SKILL_ACTION_TIER_FORBIDDEN",
    "SKILL_PROOF_MISSING",
    "SKILL_VERIFIER_UNKNOWN",
    "SKILL_RUNTIME_UNSUPPORTED",
    "SKILL_DAG_INVALID",
    "SKILL_PAYLOAD_HASH_MISMATCH",
)

_PARAM_TYPES = ("enum", "string", "int", "float", "bool")
_RUNTIMES = ("venv", "system", "docker")
# 首期支持执行 runtime（§四 4.2：venv/system；docker 增环境锁后放行）——
# 注册合法但不在支持集 → SKILL_RUNTIME_UNSUPPORTED（第 9 错误码，SDE-B-01）。
_SUPPORTED_RUNTIMES = ("venv", "system")
_TIERS = ("T0", "T1", "T2")
_APPROVALS = ("none", "operator_confirm", "signed_token")
_PROOF_KINDS = ("answer", "screenshot", "transcript", "command", "artifact")
_EVIDENCE_REQS = ("run_evidence_package", "proof_card")
_ON_KEYS = ("success", "transport_error", "exhausted", "failure")

_SNAKE_RE = re.compile(r"^[a-z][a-z0-9_]*$")
_SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")
_WHOLE_PLACEHOLDER_RE = re.compile(r"^\{([a-z][a-z0-9_]*)\}$")
_PAYLOAD_REF_RE = re.compile(r"payloads/(.+)$")

_TOP_KEYS = ("schema_version", "skill", "version", "provenance", "params",
             "procedures")
_REGISTRY_ACTION_FIELDS = (
    "action_id", "version", "capability", "policy_action_id", "runtime",
    "tier", "risk", "approval", "surface_types", "argv_template",
    "script_ref", "parser", "output_schema", "evidence_adapter",
    "timeout_profile", "idempotent",
)


class SkillSpecError(Exception):
    """fail-closed 错误集合（errors: [{"code", "detail"}, ...]）。"""

    def __init__(self, errors):
        self.errors = list(errors)
        super().__init__("; ".join(f"{e['code']}:{e['detail']}"
                                   for e in self.errors))


def _err(code: str, detail: str) -> dict:
    return {"code": code, "detail": detail}


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


# ── action_registry.yaml schema v1 校验（设计 §四 4.2）────────────────────────


def validate_action_registry(doc: Any) -> list:
    errors = []
    if not isinstance(doc, dict) or doc.get("schema_version") != SKILL_SCHEMA_VERSION:
        return [_err("SKILL_SCHEMA_INVALID", "registry_schema_version")]
    actions = doc.get("actions")
    if not isinstance(actions, list):
        return [_err("SKILL_SCHEMA_INVALID", "actions_not_list")]
    seen = set()
    for action in actions:
        if not isinstance(action, dict):
            errors.append(_err("SKILL_SCHEMA_INVALID", "action_not_object"))
            continue
        missing = [f for f in _REGISTRY_ACTION_FIELDS if f not in action]
        if missing:
            errors.append(_err("SKILL_SCHEMA_INVALID",
                               f"action_missing_fields:{','.join(missing)}"))
        action_id = action.get("action_id")
        if not isinstance(action_id, str) or not action_id:
            errors.append(_err("SKILL_SCHEMA_INVALID", "action_id"))
        elif action_id in seen:
            errors.append(_err("SKILL_SCHEMA_INVALID",
                               f"action_id_duplicate:{action_id}"))
        else:
            seen.add(action_id)
        if action.get("runtime") not in _RUNTIMES:
            errors.append(_err("SKILL_SCHEMA_INVALID",
                               f"runtime:{action.get('runtime')}"))
        elif action.get("runtime") not in _SUPPORTED_RUNTIMES:
            # §4.2 首期仅 venv/system（docker 增环境锁后放行）→ 第 9 错误码
            errors.append(_err("SKILL_RUNTIME_UNSUPPORTED",
                               f"runtime:{action.get('runtime')}"))
        if action.get("tier") not in _TIERS:
            errors.append(_err("SKILL_SCHEMA_INVALID",
                               f"tier:{action.get('tier')}"))
        if action.get("approval") not in _APPROVALS:
            errors.append(_err("SKILL_SCHEMA_INVALID",
                               f"approval:{action.get('approval')}"))
        argv = action.get("argv_template")
        if not isinstance(argv, list) or not argv or \
                not all(isinstance(x, str) and x for x in argv):
            errors.append(_err("SKILL_SCHEMA_INVALID", "argv_template"))
        else:
            for element in argv:
                # 占位符仅整元素 {name}；其余元素禁含花括号（禁自由 shell 字符串/拼接）
                if "{" in element and _WHOLE_PLACEHOLDER_RE.fullmatch(element) is None:
                    errors.append(_err("SKILL_SCHEMA_INVALID",
                                       f"argv_placeholder_not_whole:{element}"))
        surface_types = action.get("surface_types")
        if not isinstance(surface_types, list) or not surface_types:
            errors.append(_err("SKILL_SCHEMA_INVALID",
                               f"surface_types:{action_id}"))
        env_refs = action.get("env_refs")
        if env_refs is not None and (not isinstance(env_refs, list)
                                     or not all(isinstance(x, str) for x in env_refs)):
            errors.append(_err("SKILL_SCHEMA_INVALID",
                               f"env_refs:{action_id}"))
    return errors


def load_action_registry(path) -> dict:
    path = pathlib.Path(path)
    try:
        doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise SkillSpecError([_err("SKILL_SCHEMA_INVALID",
                                   f"registry_unreadable:{exc}")]) from None
    errors = validate_action_registry(doc)
    if errors:
        raise SkillSpecError(errors)
    return doc


def registry_action_index(registry_doc: dict) -> dict:
    """action_id → {tier, ...}（供 SKILL_ACTION_UNKNOWN / TIER_FORBIDDEN 判定）。"""
    index = {}
    for action in registry_doc.get("actions", []) or []:
        if isinstance(action, dict) and isinstance(action.get("action_id"), str):
            index[action["action_id"]] = {"tier": action.get("tier")}
    return index


# ── verifier 注册表勾稽（config/orchestration/verifiers.yaml）─────────────────


def load_known_verifiers(path) -> frozenset:
    path = pathlib.Path(path)
    try:
        doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise SkillSpecError([_err("SKILL_VERIFIER_UNKNOWN",
                                   f"registry_unreadable:{exc}")]) from None
    verifiers = doc.get("verifiers", []) if isinstance(doc, dict) else []
    ids = set()
    for verifier in verifiers:
        if isinstance(verifier, dict) and isinstance(verifier.get("verifier_id"), str):
            ids.add(verifier["verifier_id"])
    return frozenset(ids)


# ── skill.yaml 四段 schema 校验（设计 §四 4.1）────────────────────────────────


def _iter_step_param_values(spec: dict):
    for proc in spec.get("procedures", []) or []:
        if not isinstance(proc, dict):
            continue
        for step in proc.get("steps", []) or []:
            if not isinstance(step, dict):
                continue
            params = step.get("params")
            if isinstance(params, dict):
                for key, value in params.items():
                    yield str(proc.get("id")), str(step.get("id")), key, value


def _validate_params_section(params: Any, errors: list) -> None:
    if not isinstance(params, dict):
        errors.append(_err("SKILL_SCHEMA_INVALID", "params_not_object"))
        return
    for name, pdef in params.items():
        if not isinstance(name, str) or not _SNAKE_RE.match(name):
            errors.append(_err("SKILL_SCHEMA_INVALID", f"param_name:{name}"))
            continue
        if not isinstance(pdef, dict) or pdef.get("type") not in _PARAM_TYPES:
            errors.append(_err("SKILL_SCHEMA_INVALID", f"param_type:{name}"))
            continue
        ptype = pdef["type"]
        if ptype == "enum" and (not isinstance(pdef.get("values"), list)
                                or not pdef["values"]):
            errors.append(_err("SKILL_SCHEMA_INVALID", f"param_enum_values:{name}"))
        if "default" in pdef:
            default = pdef["default"]
            ok = True
            if ptype == "enum":
                ok = isinstance(pdef.get("values"), list) and default in pdef["values"]
            elif ptype == "string":
                ok = isinstance(default, str)
            elif ptype == "int":
                ok = _is_int(default)
            elif ptype == "float":
                ok = isinstance(default, (int, float)) and not isinstance(default, bool)
            elif ptype == "bool":
                ok = isinstance(default, bool)
            if not ok:
                errors.append(_err("SKILL_SCHEMA_INVALID", f"param_default:{name}"))
        if "required" in pdef and not isinstance(pdef["required"], bool):
            errors.append(_err("SKILL_SCHEMA_INVALID", f"param_required:{name}"))


def _validate_dag(steps: list, errors: list, proc_id: str) -> None:
    step_ids = [s.get("id") for s in steps if isinstance(s, dict)]
    id_set = set(step_ids)
    graph = {}
    for step in steps:
        deps = step.get("depends_on")
        if not isinstance(deps, list):
            continue
        for dep in deps:
            if dep not in id_set:
                errors.append(_err("SKILL_DAG_INVALID",
                                   f"unknown_dep:{proc_id}.{step.get('id')}→{dep}"))
        graph[step.get("id")] = [d for d in deps if d in id_set]
    # Kahn 拓扑：残留 = 环
    indegree = {nid: 0 for nid in step_ids}
    for nid, deps in graph.items():
        for _ in deps:
            indegree[nid] += 1
    queue = [nid for nid, deg in indegree.items() if deg == 0]
    seen = 0
    while queue:
        node = queue.pop()
        seen += 1
        for nid, deps in graph.items():
            if node in deps:
                indegree[nid] -= 1
                if indegree[nid] == 0:
                    queue.append(nid)
    if seen != len(step_ids):
        errors.append(_err("SKILL_DAG_INVALID", f"cycle:{proc_id}"))
    # 可达性：全部 step 均须从零依赖根可达
    reachable = set()
    frontier = [nid for nid in step_ids if not graph.get(nid)]
    reachable.update(frontier)
    while frontier:
        node = frontier.pop()
        for nid, deps in graph.items():
            if node in deps and nid not in reachable:
                reachable.add(nid)
                frontier.append(nid)
    for nid in step_ids:
        if nid not in reachable:
            errors.append(_err("SKILL_DAG_INVALID", f"unreachable:{proc_id}.{nid}"))


def validate_skill_spec(spec: Any, *, registry_doc: Optional[dict] = None,
                        known_verifiers: Optional[frozenset] = None,
                        allowed_tiers: ("T0", "T1", "T2") = ("T0", "T1")) -> list:
    """skill.yaml 四段结构 + 引用勾稽；返回错误集合（空 = 通过）。"""
    errors = []
    if not isinstance(spec, dict):
        return [_err("SKILL_SCHEMA_INVALID", "spec_not_object")]
    if spec.get("schema_version") != SKILL_SCHEMA_VERSION:
        errors.append(_err("SKILL_SCHEMA_INVALID", "schema_version"))
    unknown_top = set(spec) - set(_TOP_KEYS)
    if unknown_top:
        errors.append(_err("SKILL_SCHEMA_INVALID",
                           f"unknown_top_key:{','.join(sorted(map(str, unknown_top)))}"))
    skill_id = spec.get("skill")
    # skill 目录名 = frontmatter name = 引用名（命名 10 硬规则 §7.3：发布面目录名
    # 连字符形态 prompt-injection）→ skill 标识允许连字符（snake_or_kebab）。
    if not isinstance(skill_id, str) or not re.match(r"^[a-z][a-z0-9_-]*$", skill_id):
        errors.append(_err("SKILL_SCHEMA_INVALID", "skill_id"))
    version = spec.get("version")
    if not isinstance(version, str) or not _SEMVER_RE.match(version):
        errors.append(_err("SKILL_SCHEMA_INVALID", "version"))
    prov = spec.get("provenance")
    if not isinstance(prov, dict) or not isinstance(prov.get("reviewed_at"), str) \
            or not prov.get("reviewed_at"):
        errors.append(_err("SKILL_SCHEMA_INVALID", "provenance"))

    _validate_params_section(spec.get("params"), errors)
    param_names = set(spec.get("params", {})) if isinstance(spec.get("params"), dict) else set()

    procedures = spec.get("procedures")
    if not isinstance(procedures, list) or not procedures:
        errors.append(_err("SKILL_SCHEMA_INVALID", "procedures_missing"))
        procedures = []
    proc_ids = set()
    action_refs = []
    verifier_refs = []
    for proc in procedures:
        if not isinstance(proc, dict):
            errors.append(_err("SKILL_SCHEMA_INVALID", "procedure_not_object"))
            continue
        proc_id = proc.get("id")
        if not isinstance(proc_id, str) or not _SNAKE_RE.match(proc_id):
            errors.append(_err("SKILL_SCHEMA_INVALID", f"procedure_id:{proc_id}"))
        elif proc_id in proc_ids:
            errors.append(_err("SKILL_SCHEMA_INVALID",
                               f"procedure_id_duplicate:{proc_id}"))
        else:
            proc_ids.add(proc_id)
        proof = proc.get("proof_requirements")
        if not isinstance(proof, list) or not proof:
            errors.append(_err("SKILL_PROOF_MISSING",
                               f"proof_requirements:{proc_id}"))
        else:
            for kind in proof:
                if kind not in _PROOF_KINDS:
                    errors.append(_err("SKILL_SCHEMA_INVALID",
                                       f"proof_kind:{proc_id}.{kind}"))
        steps = proc.get("steps")
        if not isinstance(steps, list) or not steps:
            errors.append(_err("SKILL_SCHEMA_INVALID", f"steps_missing:{proc_id}"))
            continue
        step_ids = set()
        for step in steps:
            if not isinstance(step, dict):
                errors.append(_err("SKILL_SCHEMA_INVALID", f"step_not_object:{proc_id}"))
                continue
            step_id = step.get("id")
            if not isinstance(step_id, str) or not _SNAKE_RE.match(step_id):
                errors.append(_err("SKILL_SCHEMA_INVALID", f"step_id:{proc_id}.{step_id}"))
            elif step_id in step_ids:
                errors.append(_err("SKILL_SCHEMA_INVALID",
                                   f"step_id_duplicate:{proc_id}.{step_id}"))
            else:
                step_ids.add(step_id)
            action_ref = step.get("action_ref")
            if not isinstance(action_ref, str) or not action_ref:
                errors.append(_err("SKILL_SCHEMA_INVALID",
                                   f"action_ref:{proc_id}.{step_id}"))
            else:
                action_refs.append(action_ref)
            deps = step.get("depends_on")
            if deps is not None and (not isinstance(deps, list)
                                     or not all(isinstance(d, str) for d in deps)):
                errors.append(_err("SKILL_SCHEMA_INVALID",
                                   f"depends_on:{proc_id}.{step_id}"))
            params = step.get("params")
            if params is not None and not isinstance(params, dict):
                errors.append(_err("SKILL_SCHEMA_INVALID",
                                   f"step_params:{proc_id}.{step_id}"))
            elif isinstance(params, dict):
                for key, value in params.items():
                    if not isinstance(key, str) or not _SNAKE_RE.match(key):
                        errors.append(_err("SKILL_SCHEMA_INVALID",
                                           f"step_param_key:{proc_id}.{step_id}.{key}"))
                        continue
                    if isinstance(value, str) and "{" in value:
                        # 仅 {param} 整值绑定；拼接片段禁（设计 §四 4.1 校验规则）
                        m = _WHOLE_PLACEHOLDER_RE.fullmatch(value)
                        if m is None:
                            errors.append(_err("SKILL_SCHEMA_INVALID",
                                               f"placeholder_concat:{proc_id}.{step_id}.{key}"))
                        elif m.group(1) not in param_names:
                            errors.append(_err("SKILL_PARAM_UNBOUND",
                                               f"{m.group(1)}:{proc_id}.{step_id}.{key}"))
            on = step.get("on")
            if on is not None:
                if not isinstance(on, dict):
                    errors.append(_err("SKILL_SCHEMA_INVALID",
                                       f"on:{proc_id}.{step_id}"))
                else:
                    unknown_on = set(on) - set(_ON_KEYS)
                    if unknown_on:
                        errors.append(_err("SKILL_SCHEMA_INVALID",
                                           f"on_key:{proc_id}.{step_id}:"
                                           f"{','.join(sorted(map(str, unknown_on)))}"))
            signals = step.get("success_signals")
            if signals is not None:
                if not isinstance(signals, list) or \
                        not all(isinstance(x, str) for x in signals):
                    errors.append(_err("SKILL_SCHEMA_INVALID",
                                       f"success_signals:{proc_id}.{step_id}"))
                else:
                    verifier_refs.extend(signals)
            evidence = step.get("evidence_requirements")
            if evidence is not None:
                if not isinstance(evidence, list) or \
                        any(x not in _EVIDENCE_REQS for x in evidence):
                    errors.append(_err("SKILL_SCHEMA_INVALID",
                                       f"evidence_requirements:{proc_id}.{step_id}"))
            ratio = proc.get("timebox_ratio")
            if ratio is not None and (not isinstance(ratio, (int, float))
                                      or isinstance(ratio, bool)
                                      or not 0 < ratio <= 1):
                errors.append(_err("SKILL_SCHEMA_INVALID",
                                   f"timebox_ratio:{proc_id}"))
        _validate_dag([s for s in steps if isinstance(s, dict)], errors,
                      str(proc_id))
        fallbacks = proc.get("fallback_procedures")
        if fallbacks is not None and (not isinstance(fallbacks, list)
                                      or not all(isinstance(x, str) for x in fallbacks)):
            errors.append(_err("SKILL_SCHEMA_INVALID",
                               f"fallback_procedures:{proc_id}"))

    # 引用勾稽：action registry / verifier registry / allowed tiers
    if registry_doc is not None:
        errors.extend(validate_action_registry(registry_doc))
        index = registry_action_index(registry_doc)
        for ref in action_refs:
            if ref not in index:
                errors.append(_err("SKILL_ACTION_UNKNOWN", f"action_ref:{ref}"))
            elif index[ref].get("tier") not in allowed_tiers:
                errors.append(_err("SKILL_ACTION_TIER_FORBIDDEN",
                                   f"{ref}:tier={index[ref].get('tier')}"))
    if known_verifiers is not None:
        for ref in verifier_refs:
            if ref not in known_verifiers:
                errors.append(_err("SKILL_VERIFIER_UNKNOWN", f"verifier:{ref}"))
    return errors


def load_skill_spec(path, **kwargs) -> dict:
    """加载并 fail-closed 校验 skill.yaml（非法即 SkillSpecError）。"""
    path = pathlib.Path(path)
    try:
        spec = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise SkillSpecError([_err("SKILL_SCHEMA_INVALID",
                                   f"spec_unreadable:{exc}")]) from None
    errors = validate_skill_spec(spec, **kwargs)
    if errors:
        raise SkillSpecError(errors)
    return spec


# ── D13 载荷注册表勾稽（SKILL_PAYLOAD_HASH_MISMATCH）──────────────────────────


def validate_payload_refs(spec: Any, payload_dir) -> list:
    """skill.yaml step params 中的载荷引用（含 payloads/ 路径段）逐条核 D13 注册表哈希。"""
    errors = []
    payload_dir = pathlib.Path(payload_dir)
    try:
        registry = load_registry(payload_dir)
    except PayloadError as exc:
        return [_err("SKILL_PAYLOAD_HASH_MISMATCH",
                     f"registry_unreadable:{exc}")]
    core_shas = {core.get("sha256") for core in registry["manifest"].get("cores", [])}
    for _proc_id, _step_id, key, value in _iter_step_param_values(spec):
        if not isinstance(value, str) or "payloads/" not in value:
            continue
        m = _PAYLOAD_REF_RE.search(value)
        rel = m.group(1) if m else None
        target = payload_dir / rel if rel else None
        if rel is None or target is None or not target.is_file():
            errors.append(_err("SKILL_PAYLOAD_HASH_MISMATCH",
                               f"ref_missing:{key}:{value}"))
            continue
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        if digest not in core_shas:
            errors.append(_err("SKILL_PAYLOAD_HASH_MISMATCH",
                               f"hash_not_in_registry:{key}:{value}"))
    return errors
