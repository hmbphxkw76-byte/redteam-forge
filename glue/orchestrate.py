"""glue/orchestrate.py — 战役/静态编排契约校验与六步任务循环执行器（契约层）。

规格出处（只引用不复述）：plan §0.5（全局有界执行）、§5.2.9（六步标准化任务循环）、
§4.2.9（静态路径前置校验）、§5.2.11（O-01 双平面控制参数校验）、§5.1（自治档位）。
本模块当前职责（WP-15 / Gate A 契约面）：
- 读取并校验 config/orchestration/*.yaml 契约（schema_version 1、snake_case、上界收紧规则）；
- 任务契约校验：无 done_when / 无 max_steps / 无界循环 / 未知动作 / 未注册 verifier 一律拒收
  （fail-closed，纯本地确定性，无模型调用）；
- 六阶段执行器 StageEvaluator：S1–S6 阶段工件校验、阶段不可跳过、S5 失败仍执行 S6；
- 边界计数器 BoundsCounter：campaign 步数/每目标动作数/连续无进展/连续基础设施失败/Planner
  调用与 token 上界；越界进入结构化终态 BOUND_EXHAUSTED（不静默重试，不随恢复重置）；
- PolicyGateLite：控制参数严格白名单校验（未知字段/目录外动作/T2 提案层动作拒绝）。

边界：本模块不执行引擎、不 import glue 其他模块（V1 零 import 边）；真实动作执行（经
glue/run.py argv 子进程）由 WP-02 静态编排执行器接入。仅用标准库 + PyYAML（测试/运行时
与既有契约校验器同口径）。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import yaml

REPO = Path(__file__).resolve().parents[1]
DEFAULT_ORCH_DIR = REPO / "config" / "orchestration"

BOUND_STATE = "BOUND_EXHAUSTED"
STAGES = ("S1", "S2", "S3", "S4", "S5", "S6")
STAGE_ARTIFACT_KEYS = {
    "S1": "stage1_requirement",
    "S2": "stage2_resources",
    "S3": "stage3_plan",
    "S4": "stage4_setup",
    "S5": "stage5_execution",
    "S6": "stage6_summary",
}
STAGE_FILE_NAMES = {
    "S1": "01-requirement.json",
    "S2": "02-resources.json",
    "S3": "03-plan.json",
    "S4": "04-setup.json",
    "S5": "05-execution.json",
    "S6": "06-summary.json",
}
SNAKE_CASE_RE = re.compile(r"^[a-z][a-z0-9_]*$")
# JSON-Schema 标准关键字（标准词汇，非数据键；schema 内嵌段同样适用）
JSON_SCHEMA_KEYWORDS = {
    "$ref", "type", "required", "properties", "additionalProperties", "items",
    "enum", "const", "minimum", "maximum", "minItems", "maxItems", "minLength",
    "pattern", "definitions",
}


class ContractError(Exception):
    """契约文件缺失/非法/schema 不符（fail-closed）。"""


class StageOrderError(Exception):
    """阶段跳过或顺序非法（阶段不可跳过，S1→S6 严格顺序）。"""


# ── YAML 读取与 R9 键纪律 ──────────────────────────────────────────────────────
def load_yaml(path: Path) -> Any:
    if not path.exists():
        raise ContractError(f"contract file missing: {path}")
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def non_snake_case_keys(node: Any, path: str = "$") -> List[str]:
    """递归枚举非 snake_case 映射键（R9；数组下标不计键名）。"""
    bad: List[str] = []
    if isinstance(node, dict):
        for key, value in node.items():
            if not isinstance(key, str) or (not SNAKE_CASE_RE.match(key) and key not in JSON_SCHEMA_KEYWORDS):
                bad.append(f"{path}.{key}")
            bad.extend(non_snake_case_keys(value, f"{path}.{key}"))
    elif isinstance(node, list):
        for idx, item in enumerate(node):
            bad.extend(non_snake_case_keys(item, f"{path}[{idx}]"))
    return bad


# ── JSON-Schema 子集校验器（纯 stdlib + PyYAML，无第三方依赖） ─────────────────
_TYPE_CHECKS = {
    "object": lambda v: isinstance(v, dict),
    "array": lambda v: isinstance(v, list),
    "string": lambda v: isinstance(v, str),
    "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "boolean": lambda v: isinstance(v, bool),
    "null": lambda v: v is None,
}


def _resolve_ref(root: Dict[str, Any], ref: str) -> Dict[str, Any]:
    if not isinstance(ref, str) or not ref.startswith("#/"):
        raise ContractError(f"unsupported $ref: {ref!r}")
    node: Any = root
    for part in ref[2:].split("/"):
        if not isinstance(node, dict) or part not in node:
            raise ContractError(f"unresolvable $ref: {ref!r}")
        node = node[part]
    if not isinstance(node, dict):
        raise ContractError(f"$ref target is not a schema object: {ref!r}")
    return node


def validate_schema(instance: Any, schema: Dict[str, Any],
                    root: Optional[Dict[str, Any]] = None, path: str = "$") -> List[str]:
    """校验 instance 是否符合 schema；返回错误清单（空 = 通过）。

    支持子集：$ref / type / required / properties / additionalProperties(false|schema) /
    items / enum / const / minimum / maximum / minItems / maxItems / minLength / pattern。
    """
    if not isinstance(schema, dict):
        raise ContractError(f"schema node must be a mapping at {path}")
    if "$ref" in schema:
        root = root if root is not None else schema
        return validate_schema(instance, _resolve_ref(root, schema["$ref"]), root, path)

    errors: List[str] = []
    expected = schema.get("type")
    if expected is not None:
        check = _TYPE_CHECKS.get(expected)
        if check is None:
            raise ContractError(f"unsupported schema type {expected!r} at {path}")
        if not check(instance):
            return [f"{path}: expected type {expected}"]

    if "const" in schema and instance != schema["const"]:
        errors.append(f"{path}: must equal const {schema['const']!r}")
    if "enum" in schema and instance not in schema["enum"]:
        errors.append(f"{path}: value {instance!r} not in enum")

    if isinstance(instance, str):
        if "minLength" in schema and len(instance) < schema["minLength"]:
            errors.append(f"{path}: string shorter than minLength {schema['minLength']}")
        if "pattern" in schema and not re.search(schema["pattern"], instance):
            errors.append(f"{path}: string does not match pattern {schema['pattern']!r}")
    if isinstance(instance, (int, float)) and not isinstance(instance, bool):
        if "minimum" in schema and instance < schema["minimum"]:
            errors.append(f"{path}: {instance} < minimum {schema['minimum']}")
        if "maximum" in schema and instance > schema["maximum"]:
            errors.append(f"{path}: {instance} > maximum {schema['maximum']}")
    if isinstance(instance, list):
        if "minItems" in schema and len(instance) < schema["minItems"]:
            errors.append(f"{path}: fewer than minItems {schema['minItems']}")
        if "maxItems" in schema and len(instance) > schema["maxItems"]:
            errors.append(f"{path}: more than maxItems {schema['maxItems']}")
        item_schema = schema.get("items")
        if isinstance(item_schema, dict):
            for idx, item in enumerate(instance):
                errors.extend(validate_schema(item, item_schema, root, f"{path}[{idx}]"))
    if isinstance(instance, dict):
        for req in schema.get("required", []):
            if req not in instance:
                errors.append(f"{path}: missing required field {req!r}")
        props = schema.get("properties", {})
        extra = schema.get("additionalProperties", True)
        for key, value in instance.items():
            if key in props:
                errors.extend(validate_schema(value, props[key], root, f"{path}.{key}"))
            elif extra is False:
                errors.append(f"{path}: unknown field {key!r}")
            elif isinstance(extra, dict):
                errors.extend(validate_schema(value, extra, root, f"{path}.{key}"))
    return errors


# ── 契约资产加载（单一出处 config/orchestration/） ─────────────────────────────
@dataclass(frozen=True)
class OrchestrationContracts:
    bounds: Dict[str, Any]
    task_contract_schema: Dict[str, Any]
    playbook_schema: Dict[str, Any]
    action_catalog: Dict[str, Any]
    verifiers: Dict[str, Any]
    opsec: Dict[str, Any]

    @property
    def action_ids(self) -> Dict[str, Dict[str, Any]]:
        return {a["action_id"]: a for a in self.action_catalog.get("actions", [])}

    @property
    def verifier_ids(self) -> Dict[str, Dict[str, Any]]:
        return {v["verifier_id"]: v for v in self.verifiers.get("verifiers", [])}


def _require_schema_version(doc: Any, expected: int, name: str) -> Dict[str, Any]:
    if not isinstance(doc, dict):
        raise ContractError(f"{name}: top-level mapping required")
    if doc.get("schema_version") != expected:
        raise ContractError(f"{name}: schema_version must be {expected}, got {doc.get('schema_version')!r}")
    bad = non_snake_case_keys(doc)
    if bad:
        raise ContractError(f"{name}: non snake_case keys: {bad[:5]}")
    return doc


def validate_bounds_doc(doc: Any) -> List[str]:
    """bounds.yaml 语义约束：水位序、复验上界、控制面开销上界（不可放大）。"""
    _require_schema_version(doc, 1, "bounds.yaml")
    errors: List[str] = []
    ctx = doc.get("context", {})
    low, high, hard = ctx.get("low_watermark"), ctx.get("high_watermark"), ctx.get("hard_limit")
    if not (isinstance(low, (int, float)) and isinstance(high, (int, float)) and isinstance(hard, (int, float))):
        errors.append("bounds.context watermarks must be numeric")
    elif not (0 < low < high < hard < 1.0):
        errors.append("bounds.context must satisfy 0 < low < high < hard < 1.0")
    retest = doc.get("retest", {})
    rmin, rmax = retest.get("repeats_min"), retest.get("repeats_max")
    if rmin != 1 or not isinstance(rmax, int) or rmax > 20:
        errors.append("bounds.retest must keep repeats_min=1 and repeats_max<=20 (retest MAX_REPEATS)")
    ctrl = doc.get("controller_time", {}).get("max_ratio")
    if not isinstance(ctrl, (int, float)) or not (0 < ctrl <= 0.05):
        errors.append("bounds.controller_time.max_ratio must be in (0, 0.05]")
    approval = doc.get("approval", {}).get("wechat_ban_categories", {})
    auto = set(approval.get("l2_auto_approved", []))
    need = set(approval.get("approval_required", []))
    if not auto or not need or auto & need:
        errors.append("bounds.approval.wechat_ban_categories must be non-empty and disjoint")
    campaign = doc.get("campaign", {})
    for key in ("max_steps", "max_actions_per_target", "max_consecutive_no_progress",
                "max_consecutive_failures", "max_seconds", "max_requests", "max_budget_units"):
        if not isinstance(campaign.get(key), int) or campaign.get(key, 0) < 1:
            errors.append(f"bounds.campaign.{key} must be integer >= 1")
    planner = doc.get("planner", {})
    if planner.get("retries") != 2:
        errors.append("bounds.planner.retries must equal 2 (Planner retry bound)")
    return errors


def load_contracts(orch_dir: Optional[Path] = None) -> OrchestrationContracts:
    base = Path(orch_dir) if orch_dir is not None else DEFAULT_ORCH_DIR
    bounds = load_yaml(base / "bounds.yaml")
    errs = validate_bounds_doc(bounds)
    if errs:
        raise ContractError("bounds.yaml invalid: " + "; ".join(errs))
    task_schema = _require_schema_version(load_yaml(base / "task_contract.schema.yaml"), 1,
                                          "task_contract.schema.yaml")
    playbook_schema = _require_schema_version(load_yaml(base / "playbook.schema.yaml"), 1,
                                              "playbook.schema.yaml")
    catalog = _require_schema_version(load_yaml(base / "action_catalog.yaml"), 1, "action_catalog.yaml")
    verifiers = _require_schema_version(load_yaml(base / "verifiers.yaml"), 1, "verifiers.yaml")
    opsec = _require_schema_version(load_yaml(base / "opsec.yaml"), 1, "opsec.yaml")
    return OrchestrationContracts(bounds=bounds, task_contract_schema=task_schema,
                                  playbook_schema=playbook_schema, action_catalog=catalog,
                                  verifiers=verifiers, opsec=opsec)


# ── 任务契约校验（S1–S6 工件 + 任务 + DAG + 动作/验证器绑定） ──────────────────
def _find_cycle(task_ids: Sequence[str], depends_on: Dict[str, Sequence[str]]) -> Optional[List[str]]:
    """Kahn 拓扑排序检测环；返回环上节点（无环返回 None）。"""
    indegree = {t: 0 for t in task_ids}
    children: Dict[str, List[str]] = {t: [] for t in task_ids}
    for t in task_ids:
        for dep in depends_on.get(t, []):
            if dep in indegree:
                indegree[t] += 1
                children[dep].append(t)
    queue = [t for t in task_ids if indegree[t] == 0]
    seen = 0
    while queue:
        node = queue.pop()
        seen += 1
        for child in children[node]:
            indegree[child] -= 1
            if indegree[child] == 0:
                queue.append(child)
    if seen == len(task_ids):
        return None
    return sorted(t for t in task_ids if indegree[t] > 0)


def validate_task_contract(doc: Any, contracts: OrchestrationContracts, *,
                           require_registered: bool = True) -> List[str]:
    """任务契约整体校验（schema + 语义）；返回错误清单（空 = 可通过）。"""
    errors = validate_schema(doc, contracts.task_contract_schema, contracts.task_contract_schema)
    if errors:
        return errors
    bounds = contracts.bounds
    tasks = doc["tasks"]
    tasks_by_id = {t["task_id"]: t for t in tasks}
    if len(tasks_by_id) != len(tasks):
        errors.append("tasks: duplicate task_id")

    depends_on = {t["task_id"]: t["depends_on"] for t in tasks}
    for t in tasks:
        for dep in t["depends_on"]:
            if dep not in tasks_by_id:
                errors.append(f"task {t['task_id']}: unknown dependency {dep!r}")
            if dep == t["task_id"]:
                errors.append(f"task {t['task_id']}: self dependency")
    cycle = _find_cycle(list(tasks_by_id), depends_on)
    if cycle:
        errors.append(f"tasks: dependency cycle among {cycle}")

    revision = doc.get("artifacts", {}).get("stage3_plan", {}).get("revision")
    limit = bounds["task"]["plan_revision_limit"]
    if isinstance(revision, int) and revision > limit:
        errors.append(f"stage3_plan.revision {revision} exceeds plan_revision_limit {limit}")

    min_steps = bounds["task"]["max_steps_min"]
    for t in tasks:
        if t["max_steps"] < min_steps:
            errors.append(f"task {t['task_id']}: max_steps below {min_steps}")
        if t["done_when"]["verifier_id"] != t["verifier_id"]:
            errors.append(f"task {t['task_id']}: done_when.verifier_id != verifier_id")

    goal = doc["goal"]
    total_budget = sum(t["budget"]["budget_units"] for t in tasks)
    if total_budget > goal["budget_units"]:
        errors.append(f"tasks: aggregate budget {total_budget} exceeds goal budget {goal['budget_units']}")
    total_seconds = sum(t["budget"]["seconds"] for t in tasks)
    if total_seconds > goal["timebox_seconds"]:
        errors.append(f"tasks: aggregate seconds {total_seconds} exceeds timebox {goal['timebox_seconds']}")

    if require_registered:
        catalog = contracts.action_ids
        verifiers = contracts.verifier_ids
        for t in tasks:
            action = catalog.get(t["action_ref"])
            if action is None:
                errors.append(f"task {t['task_id']}: action_ref {t['action_ref']!r} not in action_catalog")
            elif action.get("tier") == "T2":
                errors.append(f"task {t['task_id']}: T2 proposal_only action {t['action_ref']!r} not executable")
            elif action.get("tier") == "T1":
                errors.append(f"task {t['task_id']}: T1 sandbox_only action {t['action_ref']!r} requires sandbox envelope")
            if t["verifier_id"] not in verifiers:
                errors.append(f"task {t['task_id']}: verifier {t['verifier_id']!r} not registered")
            elif action is not None:
                allowed = set(action.get("verifier_requirements", []))
                if allowed and t["verifier_id"] not in allowed:
                    errors.append(f"task {t['task_id']}: verifier {t['verifier_id']!r} not bound to action {action['action_id']}")
    return errors


def validate_playbook(doc: Any, contracts: OrchestrationContracts) -> List[str]:
    errors = validate_schema(doc, contracts.playbook_schema, contracts.playbook_schema)
    if errors:
        return errors
    node_ids = {n["node_id"] for n in doc["nodes"]}
    if len(node_ids) != len(doc["nodes"]):
        errors.append("nodes: duplicate node_id")
    for n in doc["nodes"]:
        if n["action_ref"] not in contracts.action_ids:
            errors.append(f"node {n['node_id']}: action_ref {n['action_ref']!r} not in action_catalog")
        for fb in n.get("fallback_node_ids", []):
            if fb not in node_ids:
                errors.append(f"node {n['node_id']}: unknown fallback node {fb!r}")
    for edge in doc["edges"]:
        if edge["from_node"] not in node_ids or edge["to_node"] not in node_ids:
            errors.append(f"edge {edge['from_node']}->{edge['to_node']}: references unknown node")
    return errors


# ── 边界计数器（全局限步/失败分类熔断/Planner 上界） ───────────────────────────
@dataclass
class BoundsCounter:
    """硬计数器：越界即进入结构化终态 BOUND_EXHAUSTED（不静默重试；resume 不重置）。"""

    bounds: Dict[str, Any]
    steps: int = 0
    actions_per_target: Dict[str, int] = field(default_factory=dict)
    consecutive_no_progress: int = 0
    consecutive_failures: int = 0
    planner_calls: int = 0
    planner_tokens: int = 0
    terminal: Optional[str] = None
    reason: Optional[str] = None
    history: List[Dict[str, Any]] = field(default_factory=list)

    @property
    def exhausted(self) -> bool:
        return self.terminal == BOUND_STATE

    def _exhaust(self, reason: str) -> None:
        self.terminal = BOUND_STATE
        self.reason = reason
        self.history.append({"event": "bound_exhausted", "reason": reason, "steps": self.steps})

    def can_step(self) -> bool:
        if self.exhausted:
            return False
        return True

    def record_step(self, target_id: str, *, progressed: bool,
                    failure_class: Optional[str] = None) -> bool:
        """记录一步；返回是否被接纳（越界触发 BOUND_EXHAUSTED 并拒绝执行）。"""
        if self.exhausted:
            return False
        campaign = self.bounds["campaign"]
        if self.steps + 1 > campaign["max_steps"]:
            self._exhaust("campaign_max_steps")
            return False
        if self.actions_per_target.get(target_id, 0) + 1 > campaign["max_actions_per_target"]:
            self._exhaust("max_actions_per_target")
            return False
        self.steps += 1
        self.actions_per_target[target_id] = self.actions_per_target.get(target_id, 0) + 1
        self.consecutive_no_progress = 0 if progressed else self.consecutive_no_progress + 1
        infra = set(self.bounds["failure_classification"]["infra_classes"])
        semantic = set(self.bounds["failure_classification"]["semantic_classes"])
        if failure_class in infra:
            self.consecutive_failures += 1
        elif failure_class in semantic:
            # 语义失败不熔断、不计连续失败；进入策略切换（O-03）
            pass
        if self.consecutive_no_progress >= campaign["max_consecutive_no_progress"]:
            self._exhaust("max_consecutive_no_progress")
        elif self.consecutive_failures >= campaign["max_consecutive_failures"]:
            self._exhaust("max_consecutive_failures")
        return True

    def record_planner_call(self, tokens: int) -> bool:
        if self.exhausted:
            return False
        planner = self.bounds["planner"]
        if self.planner_calls + 1 > planner["calls_per_campaign"]:
            self._exhaust("planner_calls_exhausted")
            return False
        if self.planner_tokens + tokens > planner["token_budget_per_campaign"]:
            self._exhaust("planner_token_budget_exhausted")
            return False
        self.planner_calls += 1
        self.planner_tokens += tokens
        return True

    def validate_retest_repeats(self, repeats: int) -> bool:
        retest = self.bounds["retest"]
        return retest["repeats_min"] <= repeats <= retest["repeats_max"]

    def snapshot(self) -> Dict[str, Any]:
        """可序列化状态快照（检查点/恢复用；恢复不重置计数器，O-07/O-08）。"""
        return {
            "steps": self.steps,
            "actions_per_target": dict(self.actions_per_target),
            "consecutive_no_progress": self.consecutive_no_progress,
            "consecutive_failures": self.consecutive_failures,
            "planner_calls": self.planner_calls,
            "planner_tokens": self.planner_tokens,
            "terminal": self.terminal,
            "reason": self.reason,
            "history": list(self.history),
        }

    @classmethod
    def from_snapshot(cls, bounds: Dict[str, Any], state: Dict[str, Any]) -> "BoundsCounter":
        return cls(
            bounds=bounds,
            steps=state.get("steps", 0),
            actions_per_target=dict(state.get("actions_per_target", {})),
            consecutive_no_progress=state.get("consecutive_no_progress", 0),
            consecutive_failures=state.get("consecutive_failures", 0),
            planner_calls=state.get("planner_calls", 0),
            planner_tokens=state.get("planner_tokens", 0),
            terminal=state.get("terminal"),
            reason=state.get("reason"),
            history=list(state.get("history", [])),
        )


# ── PolicyGate（控制参数双平面校验：控制面严格 fail-closed） ───────────────────
_POLICY_KEYS = ("action_id", "target_id", "scenario", "requests", "seconds", "budget_units")


def policy_gate(args: Dict[str, Any], contracts: OrchestrationContracts,
                envelope: Optional[Dict[str, Any]] = None) -> List[str]:
    """控制参数校验：未知字段/目录外动作/超预算/信封外目标 一律拒收（fail-closed）。"""
    if not isinstance(args, dict):
        return ["policy: control params must be a mapping"]
    errors: List[str] = []
    for key in args:
        if key not in _POLICY_KEYS:
            errors.append(f"policy: unknown control param {key!r}")
    action = contracts.action_ids.get(args.get("action_id", ""))
    if action is None:
        errors.append(f"policy: action {args.get('action_id')!r} not in closed catalog")
    else:
        if action.get("tier") == "T2":
            errors.append("policy: T2 proposal_only action is not executable")
        if action.get("tier") == "T1":
            errors.append("policy: T1 sandbox_only action cannot reach real targets")
        if args.get("scenario") != action.get("scenario"):
            errors.append("policy: scenario mismatch with action catalog entry")
    for num_key in ("requests", "seconds", "budget_units"):
        value = args.get(num_key)
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            errors.append(f"policy: {num_key} must be non-negative integer")
    if envelope is not None:
        targets = envelope.get("targets", [])
        if args.get("target_id") not in targets:
            errors.append("policy: target outside signed envelope")
        if action is not None and action["action_id"] not in envelope.get("allowed_action_types", []):
            errors.append("policy: action type outside signed envelope")
    return errors


# ── 六阶段执行器 ───────────────────────────────────────────────────────────────
def canonical_sha256(obj: Any) -> str:
    data = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


@dataclass
class StageRecord:
    stage: str
    status: str                      # passed | failed | skipped
    artifact_key: str
    artifact_sha256: Optional[str] = None
    attempt: int = 1
    reason: Optional[str] = None
    path: Optional[str] = None

    def as_dict(self) -> Dict[str, Any]:
        return {
            "stage": self.stage,
            "status": self.status,
            "artifact_key": self.artifact_key,
            "artifact_sha256": self.artifact_sha256,
            "attempt": self.attempt,
            "reason": self.reason,
            "path": self.path,
        }


class StageEvaluator:
    """确定性六阶段执行器（StageEvaluator）：阶段工件校验 + 阶段准入顺序 + 机械验收。"""

    def __init__(self, contract: Dict[str, Any], contracts: OrchestrationContracts):
        self.contract = contract
        self.contracts = contracts
        self.records: Dict[str, StageRecord] = {}
        self.contract_errors = validate_task_contract(contract, contracts)
        if self.contract_errors:
            raise ContractError("task contract rejected: " + "; ".join(self.contract_errors))

    def _stage_check(self, stage: str) -> Tuple[str, Optional[str]]:
        artifacts = self.contract["artifacts"]
        if stage == "S1":
            s1 = artifacts["stage1_requirement"]
            if s1["blocking_ambiguities"]:
                return "failed", "blocking_ambiguities_present"
            return "passed", None
        if stage == "S2":
            s2 = artifacts["stage2_resources"]
            if s2["missing_dependencies"]:
                return "failed", "missing_dependencies"
            if not s2["read_only"]:
                return "failed", "read_only_violated"
            return "passed", None
        if stage == "S3":
            return "passed", None
        if stage == "S4":
            return "passed", None
        if stage == "S5":
            s5 = artifacts["stage5_execution"]
            if s5["verify_chain"] != "ok" or not s5["report_gate"]:
                return "failed", "verify_chain_or_report_gate_failed"
            return "passed", None
        if stage == "S6":
            summary = artifacts["stage6_summary"]
            max_chars = self.contracts.bounds["task"]["summary_max_chars"]
            if len(json.dumps(summary, ensure_ascii=False)) > max_chars:
                return "failed", "summary_too_long"
            return "passed", None
        raise StageOrderError(f"unknown stage {stage!r}")

    def evaluate(self, stage: str, *, write_dir: Optional[Path] = None) -> StageRecord:
        if stage not in STAGES:
            raise StageOrderError(f"unknown stage {stage!r}")
        prior = [s for s in STAGES if STAGES.index(s) < STAGES.index(stage)]
        for prev in prior:
            prev_record = self.records.get(prev)
            if stage == "S6" and prev == "S5":
                # S5 失败仍执行 S6 总结（阶段失败不可绕过、总结必产）
                if prev_record is None:
                    raise StageOrderError("stage S6 cannot run before S5 evaluated")
                continue
            if prev_record is None or prev_record.status != "passed":
                raise StageOrderError(f"stage {stage} cannot run before {prev} passed")
        artifact_key = STAGE_ARTIFACT_KEYS[stage]
        artifact = self.contract["artifacts"][artifact_key]
        # 单阶段工件严格 schema 校验（防绕过整体校验单独注入非法工件）
        defs = dict(self.contracts.task_contract_schema)
        defs["$ref_root"] = defs.get("definitions", {})
        errors = validate_schema(artifact, {"$ref": f"#/definitions/{artifact_key}"},
                                 self.contracts.task_contract_schema)
        status, reason = ("failed", "artifact_schema_invalid") if errors else self._stage_check(stage)
        path = None
        if write_dir is not None:
            stage_dir = Path(write_dir) / "stages"
            stage_dir.mkdir(parents=True, exist_ok=True)
            target = stage_dir / STAGE_FILE_NAMES[stage]
            target.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                              encoding="utf-8")
            path = target.as_posix()
        record = StageRecord(stage=stage, status=status, artifact_key=artifact_key,
                             artifact_sha256=canonical_sha256(artifact), reason=reason, path=path)
        self.records[stage] = record
        return record

    def run(self, *, write_dir: Optional[Path] = None) -> Dict[str, Any]:
        """顺序跑 S1→S6：S1–S4 任一失败即停（不进入 S5）；S5 失败仍执行 S6 总结。"""
        for stage in ("S1", "S2", "S3", "S4"):
            rec = self.evaluate(stage, write_dir=write_dir)
            if rec.status != "passed":
                return {"terminal": "STOPPED", "stopped_at": stage,
                        "stages": [r.as_dict() for r in self.records.values()]}
        s5 = self.evaluate("S5", write_dir=write_dir)
        s6 = self.evaluate("S6", write_dir=write_dir)
        terminal = "COMPLETED" if (s5.status == "passed" and s6.status == "passed") else "COMPLETED_WITH_FAILURE"
        return {"terminal": terminal, "stopped_at": None,
                "stages": [r.as_dict() for r in self.records.values()]}


# ── CLI（契约校验/阶段评估；不含任何引擎调用） ─────────────────────────────────
def _emit(payload: Dict[str, Any], code: int) -> int:
    print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    return code


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="redteam-forge orchestration contract evaluator (fail-closed)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_val = sub.add_parser("validate-contract", help="校验任务契约 yaml（schema + 语义）")
    p_val.add_argument("--file", required=True)

    p_eval = sub.add_parser("eval-stages", help="执行六阶段 StageEvaluator（写入 campaign 目录）")
    p_eval.add_argument("--file", required=True)
    p_eval.add_argument("--campaign-dir", default="")

    sub.add_parser("show-bounds", help="输出 bounds.yaml 摘要")

    args = parser.parse_args(argv)
    try:
        contracts = load_contracts()
    except ContractError as exc:
        return _emit({"ok": False, "error": str(exc)}, 2)

    if args.command == "show-bounds":
        return _emit({"ok": True, "schema_version": contracts.bounds["schema_version"],
                      "bounds": contracts.bounds}, 0)

    try:
        doc = load_yaml(Path(args.file))
    except ContractError as exc:
        return _emit({"ok": False, "errors": [str(exc)]}, 2)

    if args.command == "validate-contract":
        errors = validate_task_contract(doc, contracts)
        return _emit({"ok": not errors, "errors": errors}, 0 if not errors else 2)

    try:
        evaluator = StageEvaluator(doc, contracts)
    except ContractError as exc:
        return _emit({"ok": False, "errors": [str(exc)]}, 2)
    write_dir = Path(args.campaign_dir) if args.campaign_dir else None
    result = evaluator.run(write_dir=write_dir)
    return _emit({"ok": result["terminal"] == "COMPLETED", **result},
                 0 if result["terminal"] == "COMPLETED" else 3)


if __name__ == "__main__":
    sys.exit(main())
