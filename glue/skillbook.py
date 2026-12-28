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


def verify_plan_hash(ir: dict) -> bool:
    """加载侧 plan_hash 失配即拒（§四 4.4：profile 哈希变化须重新编译，旧 hash 不匹配拒）。

    以 canonical_bytes 对 plan_hash 覆盖域（IR 除 plan_id/plan_hash/engagement_id 外
    全量字段）重算比对；缺失/篡改/形态非法一律 False（fail-closed，不抛）。
    """
    if not isinstance(ir, dict) or not isinstance(ir.get("plan_hash"), str):
        return False
    core = {k: v for k, v in ir.items()
            if k not in ("plan_hash", "plan_id", "engagement_id")}
    try:
        digest = hashlib.sha256(canonical_bytes(core)).hexdigest()
    except (TypeError, ValueError):
        return False
    return ir["plan_hash"] == "sha256:" + digest


def build_plan_compiled_event(ir: dict, *, ts: Optional[str] = None) -> dict:
    """构建 plan.compiled 审计事件（§四 4.6 行：字段 plan_id/plan_hash/nodes 数/budget）。

    返回扁平事件体（调用方经 CampaignLedger.append 入账——沿用 seq/prev_hash/hash
    链格式唯一出处；旧 run 零该事件时链校验与 summary 重建口径不变，§四 4.6 尾注）。
    ts 缺省注入 UTC 当前时刻（append-only 审计语义；ir 非法 fail-closed 拒）。
    """
    if not isinstance(ir, dict) or not verify_plan_hash(ir):
        raise SkillSpecError([_err("SKILL_SCHEMA_INVALID",
                                   "plan_compiled_event_invalid_plan_hash")])
    event = {
        "event": "plan.compiled",
        "ts": _utc_now() if ts is None else str(ts),
        "plan_id": ir["plan_id"],
        "plan_hash": ir["plan_hash"],
        "nodes": len(ir["nodes"]),
        "budget": ir.get("budget"),
    }
    return event


def _utc_now() -> str:
    import datetime as _dt
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class PlanRecordError(Exception):
    """PlanRecord 身份解析/构造输入非法（fail-closed）。"""


class PlanRecord:
    """C1 计划态单一 owner（AB-03；基线 第 1.4 节 C1 / 第 6.1 节 #3）。

    同一 compiled plan 身份四落点（attack_path.json / manifest.params /
    IR plan_hash / ledger plan.compiled+plan.consumed）收口为单一出处：
    - compile()：compile_plan 薄封装（同一 digest 派生面，零口径复制）；
    - verify()：verify_plan_hash 薄封装（排除 plan_id/engagement_id、
      对 params/budget/nodes 敏感——属性实证随本载体常驻）；
    - resolve()：四落点 plan_id/plan_hash 一致性解析，任一漂移
      PlanRecordError fail-closed（落点分歧不可静默对账）。
    """

    # 四落点键（与基线 C1 Before 图 A–D 落点一一对应；resolve 输入契约）
    LANDINGS = ("ir", "manifest", "artifact", "ledger")

    def __init__(self, ir: dict) -> None:
        if not isinstance(ir, dict) or not ir.get("plan_id") \
                or not isinstance(ir.get("plan_hash"), str):
            raise PlanRecordError("PlanRecord requires ir with plan_id/plan_hash")
        self.ir = ir

    @classmethod
    def compile(cls, spec: dict, procedure_id: str, params: Optional[dict], *,
                profile_timebox_seconds: Optional[int] = None,
                engagement_id: Optional[str] = None) -> "PlanRecord":
        """compile_plan 薄封装：同一 digest 派生面（单一出处，零口径复制）。"""
        return cls(compile_plan(spec, procedure_id, params,
                                profile_timebox_seconds=profile_timebox_seconds,
                                engagement_id=engagement_id))

    def verify(self, ir: Optional[dict] = None) -> bool:
        """verify_plan_hash 薄封装（缺省验自有 IR；覆盖域属性见 verify_plan_hash）。"""
        return verify_plan_hash(self.ir if ir is None else ir)

    def resolve(self, landings: dict) -> dict:
        """四落点身份一致性解析（fail-closed）。

        landings：{"ir"|"manifest"|"artifact"|"ledger": {"plan_id", "plan_hash"}}
        任一落点缺键或与 IR 身份不一致 → PlanRecordError（落点分歧不可静默）。
        """
        if not isinstance(landings, dict):
            raise PlanRecordError("resolve: landings must be a dict")
        expected = {"plan_id": self.ir["plan_id"],
                    "plan_hash": self.ir["plan_hash"]}
        for key in self.LANDINGS:
            observed = landings.get(key)
            if not isinstance(observed, dict) \
                    or observed.get("plan_id") != expected["plan_id"] \
                    or observed.get("plan_hash") != expected["plan_hash"]:
                raise PlanRecordError(
                    f"resolve: landing {key!r} plan identity drift (fail-closed)")
        return dict(expected)
