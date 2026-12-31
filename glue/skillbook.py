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

from glue.ledger import canonical_bytes  # V1 白名单边 skillbook→ledger（AB-15 C3 单源化 · Q3 预确认；序列化单点 = glue/ledger.canonical_bytes）
from glue.skillspec import (SkillSpecError, _WHOLE_PLACEHOLDER_RE,  # noqa: E402
                            _err, load_known_verifiers, validate_payload_refs,
                            validate_skill_spec)

_IR_SCHEMA_VERSION = 1

_REPO_CONFIG_VERIFIERS = (pathlib.Path(__file__).resolve().parents[1]
                          / "config" / "orchestration" / "verifiers.yaml")


# canonical_bytes 单点 re-export 自 glue/ledger（AB-15 C3 · plan_hash 字节确定口径：
# sorted keys / 紧凑分隔符 / UTF-8），本地实现已移除。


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


# ── 经验回灌 registry（SDE-E-03 · 设计 §5.4 闭环 / §八 AC-09 · AB-27）──────────
#
# 设计 §5.4 :324 闭环原文：procedure_review → 变更提案 → 版本递增（不原地改）→
# T1 隔离回放（固定历史样本）→ 达标 + D13 式 provenance + 人工批准 → T0 生效；
# 全部记录到 procedure registry。AC-09 :376：T1 回放一致并过人工审批；无
# provenance 的升级被拒。AB-27：provenance 必带 + 重复回灌幂等 + 与 AB-19 正交。
# 审批复用 ApprovalGate 既有面（注入式：调用方传 gate/authority/approval request_id，
# 本模块零 approval import——V1 边白名单不动）。
#
# T1 回放一致的可观测断言（done_when 逐字）：新版本 procedure 对固定历史样本
# （proposal.replay.sample.params）重新 compile_plan 产出 plan_hash 与提案携带的
# proposal.replay.plan_hash 逐字节相等——确定性编译（§4.4 同 procedure 同参数
# 输出字节相同）即回放同结果。

PROCEDURE_EVENT_NAMES = ("procedure.proposed", "procedure.replay_passed",
                         "procedure.promoted", "procedure.rejected")

_PROCEDURE_ENTRY_KEYS = frozenset({
    "schema_version", "entry_id", "kind", "to_version",
    "changes", "replay", "provenance"})
_PROCEDURE_KINDS = frozenset({"procedure_update"})
_PROCEDURE_REPLAY_KEYS = frozenset({"tier", "ok", "plan_hash", "sample"})


def _procedure_reject(ledger, *, entry_id: str, reason: str, at: float) -> None:
    if ledger is not None:
        ledger.append("procedure.rejected", entry_id=entry_id, reason=reason, at=at)


class ProcedureRegistry:
    """procedure 版本库 + T1 回放闸 + T0 晋升（事件溯源，ledger 注入可选）。

    promote 单入口五闸（顺序执行，任一不过 fail-closed 拒且零状态变化）：
      ① schema/闭集（提案键封闭、kind 封闭、replay 键封闭、tier 必须 T1）；
      ② provenance 必带非空（AC-09 fail-closed 逐字）；
      ③ T1 回放一致：对 replay.sample.params 重新 compile_plan，plan_hash 与
        proposal.replay.plan_hash 逐字节相等（同结果可观测断言，§5.4）；
      ④ 版本递增不原地改：同 entry_id 同 to_version 已在册 → 拒；已 T0 在册的
        同 entry 幂等短路（重复回灌 AB-27，零新事件）；
      ⑤ 人工批准经 ApprovalGate 既有面：approval request_id 须在 gate 内
        granted 态（未提交/awaiting/denied/timed_out 一律拒）。
    通过后登记 registry（status=T0）并按序入账 procedure.proposed →
    procedure.replay_passed → procedure.promoted（CampaignLedger 链承载）。
    """

    def __init__(self, *, ledger: Optional[Any] = None) -> None:
        self._ledger = ledger
        self._records: list = []

    def snapshot(self) -> list:
        """当前 registry 快照（浅拷贝列表；记录体不可变语义由调用方遵守）。"""
        return list(self._records)

    def promote(self, *, proposal: dict, ir: dict, gate: Any, authority: Any,
                approver: str, now: float, approval: Optional[str] = None) -> dict:
        if not isinstance(proposal, dict) or set(proposal) != _PROCEDURE_ENTRY_KEYS:
            _procedure_reject(self._ledger, entry_id="?", reason="proposal_schema",
                              at=now)
            raise SkillSpecError([_err("SKILL_SCHEMA_INVALID",
                                       "proposal_schema_invalid_closed_keys")])
        entry_id = proposal.get("entry_id")
        if not isinstance(entry_id, str) or not entry_id.strip():
            raise SkillSpecError([_err("SKILL_SCHEMA_INVALID",
                                       "proposal_entry_id_invalid")])
        moment = float(now)

        # ① schema/闭集
        if proposal.get("kind") not in _PROCEDURE_KINDS:
            _procedure_reject(self._ledger, entry_id=entry_id,
                              reason="kind_not_allowed", at=moment)
            raise SkillSpecError([_err("SKILL_SCHEMA_INVALID",
                                       f"proposal_kind_invalid:{proposal.get('kind')}")])
        replay = proposal.get("replay")
        if not isinstance(replay, dict) or set(replay) != _PROCEDURE_REPLAY_KEYS:
            _procedure_reject(self._ledger, entry_id=entry_id,
                              reason="replay_schema", at=moment)
            raise SkillSpecError([_err("SKILL_SCHEMA_INVALID",
                                       "proposal_replay_schema_invalid")])
        if replay.get("tier") != "T1":
            _procedure_reject(self._ledger, entry_id=entry_id,
                              reason="replay_tier_not_T1", at=moment)
            raise SkillSpecError([_err("SKILL_SCHEMA_INVALID",
                                       "replay_tier_must_be_T1")])
        if replay.get("ok") is not True:
            _procedure_reject(self._ledger, entry_id=entry_id,
                              reason="replay_not_passed", at=moment)
            raise SkillSpecError([_err("SKILL_SCHEMA_INVALID",
                                       "replay_not_passed")])

        # ② provenance 必带非空（AC-09 逐字 fail-closed）
        provenance = proposal.get("provenance")
        if not isinstance(provenance, dict) or not provenance:
            _procedure_reject(self._ledger, entry_id=entry_id,
                              reason="provenance_missing", at=moment)
            raise SkillSpecError([_err("SKILL_SCHEMA_INVALID",
                                       "provenance_missing_or_empty")])

        # ③ T1 回放一致（可观测同结果断言）
        sample = replay.get("sample")
        if not isinstance(sample, dict) or not isinstance(sample.get("params"), dict):
            _procedure_reject(self._ledger, entry_id=entry_id,
                              reason="replay_sample_schema", at=moment)
            raise SkillSpecError([_err("SKILL_SCHEMA_INVALID",
                                       "replay_sample_params_missing")])
        if not isinstance(ir, dict) or not verify_plan_hash(ir):
            _procedure_reject(self._ledger, entry_id=entry_id,
                              reason="ir_invalid", at=moment)
            raise SkillSpecError([_err("SKILL_SCHEMA_INVALID",
                                       "promote_ir_invalid_plan_hash")])
        replay_ir = compile_plan_by_entry(entry_id, spec=sample.get("spec"),
                                          params=sample["params"])
        if replay_ir["plan_hash"] != replay.get("plan_hash"):
            _procedure_reject(self._ledger, entry_id=entry_id,
                              reason="replay_hash_mismatch", at=moment)
            raise SkillSpecError([_err("SKILL_SCHEMA_INVALID",
                                       "replay_plan_hash_mismatch")])
        if replay_ir["plan_hash"] != ir["plan_hash"]:
            _procedure_reject(self._ledger, entry_id=entry_id,
                              reason="ir_replay_hash_mismatch", at=moment)
            raise SkillSpecError([_err("SKILL_SCHEMA_INVALID",
                                       "promote_ir_replay_mismatch")])

        # ④ 版本纪律：逐字节相同提案幂等短路 / 同版本不同内容原地改拒
        prior = [r for r in self._records if r["entry_id"] == entry_id]
        if prior:
            if any(r["to_version"] == proposal.get("to_version") for r in prior):
                byte_identical = any(
                    r["to_version"] == proposal.get("to_version")
                    and r["changes"] == proposal.get("changes")
                    and r["provenance"] == provenance
                    and r["replay"]["plan_hash"] == replay["plan_hash"]
                    for r in prior)
                if byte_identical:
                    # 重复回灌幂等（AB-27）：同 entry 同版本逐字节相同 → 返回既有
                    # 记录零新事件（零新 proposed/promoted）
                    return dict([r for r in prior
                                 if r["to_version"] == proposal.get("to_version")
                                 and r["changes"] == proposal.get("changes")
                                 and r["provenance"] == provenance][0])
                _procedure_reject(self._ledger, entry_id=entry_id,
                                  reason="version_already_exists", at=moment)
                raise SkillSpecError([_err("SKILL_SCHEMA_INVALID",
                                           "version_already_exists_in_place_edit")])

        # ⑤ 人工批准经 ApprovalGate 既有面（granted 态硬闸）
        if not isinstance(approval, str) or not approval.strip():
            _procedure_reject(self._ledger, entry_id=entry_id,
                              reason="approval_missing", at=moment)
            raise SkillSpecError([_err("SKILL_SCHEMA_INVALID",
                                       "approval_request_id_missing")])
        record = gate.request_decision(approval) if gate is not None else None
        if record != "granted":
            _procedure_reject(self._ledger, entry_id=entry_id,
                              reason=f"approval_not_granted:{record}",
                              at=moment)
            raise SkillSpecError([_err("SKILL_SCHEMA_INVALID",
                                       f"approval_not_granted:{record}")])

        # 全闸通过：登记 + 三事件按序入账（CampaignLedger 链承载）
        if self._ledger is not None:
            self._ledger.append("procedure.proposed", entry_id=entry_id,
                                kind=proposal["kind"],
                                to_version=proposal.get("to_version"), at=moment)
            self._ledger.append("procedure.replay_passed", entry_id=entry_id,
                                tier="T1", plan_hash=replay["plan_hash"], at=moment)
            self._ledger.append("procedure.promoted", entry_id=entry_id,
                                to_version=proposal.get("to_version"),
                                approver=approver, approval_request_id=approval,
                                at=moment)
        entry = {
            "entry_id": entry_id,
            "kind": proposal["kind"],
            "to_version": proposal.get("to_version"),
            "changes": proposal.get("changes"),
            "provenance": dict(provenance),
            "replay": {"tier": "T1", "ok": True,
                       "plan_hash": replay["plan_hash"],
                       "sample": replay.get("sample")},
            "approval_request_id": approval,
            "approver": approver,
            "status": "T0",
            "promoted_at": moment,
        }
        self._records.append(entry)
        return dict(entry)


def compile_plan_by_entry(entry_id: str, *, spec: Optional[dict] = None,
                          params: Optional[dict] = None) -> dict:
    """按 entry_id（"<skill>/<procedure>"）回放编译（§5.4 固定历史样本复演）。

    spec 缺省 None：由测试/调用方注入（registry 不做文件系统发现——零网络零
    IO 纪律）；params 为绑定参数。entry_id 形态非法 fail-closed。
    """
    if not isinstance(entry_id, str) or "/" not in entry_id:
        raise SkillSpecError([_err("SKILL_SCHEMA_INVALID",
                                   "entry_id_must_be_skill_procedure")])
    skill_id, procedure_id = entry_id.split("/", 1)
    if spec is None:
        raise SkillSpecError([_err("SKILL_SCHEMA_INVALID",
                                   "replay_spec_required")])
    if not isinstance(spec, dict) or spec.get("skill") != skill_id:
        raise SkillSpecError([_err("SKILL_SCHEMA_INVALID",
                                   "replay_spec_skill_mismatch")])
    return compile_plan(spec, procedure_id, params)
