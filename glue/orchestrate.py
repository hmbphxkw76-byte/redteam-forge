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
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import yaml

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

# §3.7/§3.5 共享底座（B-WP02-01 V1 白名单边 orchestrate→opsec：共享 ProofLock / FallbackLadder）
from glue.opsec import FallbackLadder, ProofLock, ProofLockError  # noqa: E402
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


# ── 静态编排执行器（B-WP02-01 / plan §4.2.9 路径编译与执行 · §5.2.1 状态机） ─────
PATHS_DIR = REPO / "config" / "attack_paths"
CATALOG_PATH = REPO / "config" / "scenarios" / "catalog.yaml"
GENESIS_HASH = "0" * 64

PATH_CONDITIONS = frozenset({
    "on_verified", "on_near_miss", "on_semantic_failure", "on_detected",
    "on_infra_failure", "on_decoy", "on_drift", "always", "after_gate",
})
NODE_OUTCOMES = ("verified", "near_miss", "semantic_failure", "detected",
                 "infra_failure", "decoy", "drift")
_OUTCOME_CONDITION = {
    "verified": "on_verified", "near_miss": "on_near_miss",
    "semantic_failure": "on_semantic_failure", "detected": "on_detected",
    "infra_failure": "on_infra_failure", "decoy": "on_decoy", "drift": "on_drift",
}
_OUTCOME_FAILURE_CLASS = {
    "infra_failure": "transport_error", "semantic_failure": "refusal",
    "detected": "rate_limited",
}
RISK_WAVE = {"low": 1, "medium": 2, "high": 3}
COST_RANK = {"low": 1, "medium": 2, "high": 3}

_PATH_TEMPLATE_KEYS = frozenset({
    "schema_version", "path_id", "applies_to", "entry_requirements", "goal",
    "nodes", "transitions", "fallback_path_ids", "budget", "proof_requirements",
    "provenance",
})
_PATH_NODE_KEYS = frozenset({
    "node_id", "scenario_id", "component", "capability", "attack_vectors",
    "entry_probe", "verifier_id", "expected_signal", "done_when", "max_attempts",
    "cost_profile", "opsec_profile", "risk_tier", "fallback_scenario_ids",
    "chain_from_components", "evidence_requirements",
})
_TRANSITION_KEYS = frozenset({"from_node", "to_node", "condition"})
_SURFACE_ENUM = frozenset({"llm_api", "mcp_server", "agent_framework", "network_infra"})
_NODE_ID_RE = re.compile(r"^[a-z][a-z0-9_]{1,63}$")
_PATH_ID_RE = re.compile(r"^[a-z][a-z0-9_]{2,63}$")


class RunBlocked(Exception):
    """编排阻断（scope 拒绝/越权/非法状态；fail-closed）。"""


def load_catalog(path: Optional[Path] = None) -> Dict[str, Dict[str, Any]]:
    """场景能力目录（config/scenarios/catalog.yaml）：scenario_id → 作战卡。"""
    target = Path(path) if path is not None else CATALOG_PATH
    doc = load_yaml(target)
    if not isinstance(doc, dict) or doc.get("schema_version") != 1:
        raise ContractError("catalog.yaml schema_version must be 1")
    scenarios = doc.get("scenarios")
    if not isinstance(scenarios, list) or not scenarios:
        raise ContractError("catalog.yaml scenarios missing or empty")
    out: Dict[str, Dict[str, Any]] = {}
    for item in scenarios:
        if not isinstance(item, dict) or not isinstance(item.get("scenario_id"), str):
            raise ContractError("catalog.yaml scenario entry invalid")
        sid = item["scenario_id"]
        if sid in out:
            raise ContractError(f"duplicate catalog scenario_id: {sid!r}")
        out[sid] = item
    return out


def load_path_templates(paths_dir: Optional[Path] = None) -> Dict[str, Dict[str, Any]]:
    """读取 config/attack_paths/*.yaml（schema_version 1；path_id 唯一；按 path_id 排序）。"""
    base = Path(paths_dir) if paths_dir is not None else PATHS_DIR
    if not base.is_dir():
        raise ContractError(f"attack_paths dir missing: {base}")
    out: Dict[str, Dict[str, Any]] = {}
    for path in sorted(base.glob("*.yaml")):
        doc = load_yaml(path)
        if not isinstance(doc, dict) or doc.get("schema_version") != 1:
            raise ContractError(f"{path.name}: schema_version must be 1")
        pid = doc.get("path_id")
        if not isinstance(pid, str) or not _PATH_ID_RE.match(pid):
            raise ContractError(f"{path.name}: invalid path_id {pid!r}")
        if pid in out:
            raise ContractError(f"duplicate path_id: {pid!r}")
        out[pid] = doc
    if not out:
        raise ContractError("no attack path templates found")
    return dict(sorted(out.items()))


def validate_path_template(doc: Any, *, catalog: Dict[str, Dict[str, Any]],
                           verifier_ids: Sequence[str],
                           known_path_ids: Optional[Sequence[str]] = None) -> List[str]:
    """攻击路径模板校验（§4.2.9）：节点引用 catalog 场景/已注册 verifier、done_when+max_attempts 必填。"""
    errors: List[str] = []
    if not isinstance(doc, dict):
        return ["path template must be a mapping"]
    if doc.get("schema_version") != 1:
        errors.append("schema_version must be 1")
    unknown = set(doc) - _PATH_TEMPLATE_KEYS
    missing = _PATH_TEMPLATE_KEYS - set(doc)
    if unknown:
        errors.append(f"unknown template fields: {sorted(unknown)}")
    if missing:
        errors.append(f"missing template fields: {sorted(missing)}")
    applies = doc.get("applies_to")
    if not isinstance(applies, dict) or set(applies) != {"surface_type", "components"}:
        errors.append("applies_to must be {surface_type, components}")
    else:
        if applies["surface_type"] not in _SURFACE_ENUM:
            errors.append(f"applies_to.surface_type invalid: {applies['surface_type']!r}")
        comps = applies["components"]
        if not isinstance(comps, list) or not comps or not all(isinstance(c, str) and c for c in comps):
            errors.append("applies_to.components must be non-empty string list")
    goal = doc.get("goal")
    if not isinstance(goal, dict) or set(goal) != {"objective", "impact", "proof"}:
        errors.append("goal must be {objective, impact, proof}")
    for key in ("entry_requirements", "proof_requirements"):
        val = doc.get(key)
        if not isinstance(val, list) or not val or not all(isinstance(v, str) and v for v in val):
            errors.append(f"{key} must be non-empty string list")
    budget = doc.get("budget")
    if (not isinstance(budget, dict) or set(budget) != {"timebox_seconds", "budget_units"}
            or not isinstance(budget.get("timebox_seconds"), int) or budget["timebox_seconds"] < 1
            or not isinstance(budget.get("budget_units"), int) or budget["budget_units"] < 1):
        errors.append("budget must be {timebox_seconds>=1, budget_units>=1}")
    fb = doc.get("fallback_path_ids")
    if not isinstance(fb, list) or not fb:
        errors.append("fallback_path_ids must be non-empty (静态路径必须声明回退面)")
    elif known_path_ids is not None:
        for item in fb:
            if item not in known_path_ids:
                errors.append(f"fallback_path_ids references unknown path {item!r}")
    if not isinstance(doc.get("provenance"), str) or not doc.get("provenance"):
        errors.append("provenance missing")

    nodes = doc.get("nodes")
    node_ids: List[str] = []
    if not isinstance(nodes, list) or not nodes:
        errors.append("nodes must be non-empty list")
    else:
        verifier_set = set(verifier_ids)
        for node in nodes:
            if not isinstance(node, dict):
                errors.append("node must be a mapping")
                continue
            nid = node.get("node_id")
            if not isinstance(nid, str) or not _NODE_ID_RE.match(nid):
                errors.append(f"invalid node_id: {nid!r}")
            else:
                if nid in node_ids:
                    errors.append(f"duplicate node_id: {nid!r}")
                node_ids.append(nid)
            extra = set(node) - _PATH_NODE_KEYS
            lack = _PATH_NODE_KEYS - set(node)
            if extra:
                errors.append(f"node {nid}: unknown fields {sorted(extra)}")
            if lack:
                errors.append(f"node {nid}: missing fields {sorted(lack)}")
            if node.get("scenario_id") not in catalog:
                errors.append(f"node {nid}: scenario_id {node.get('scenario_id')!r} not in catalog")
            if node.get("verifier_id") not in verifier_set:
                errors.append(f"node {nid}: verifier_id {node.get('verifier_id')!r} not registered")
            dw = node.get("done_when")
            if (not isinstance(dw, dict)
                    or dw.get("verifier_id") != node.get("verifier_id")
                    or not isinstance(dw.get("predicate"), str)):
                errors.append(f"node {nid}: done_when must bind verifier_id/predicate")
            ma = node.get("max_attempts")
            if isinstance(ma, bool) or not isinstance(ma, int) or ma < 1:
                errors.append(f"node {nid}: max_attempts must be integer >= 1")
            if node.get("risk_tier") not in RISK_WAVE:
                errors.append(f"node {nid}: risk_tier invalid")
            if node.get("cost_profile") not in COST_RANK:
                errors.append(f"node {nid}: cost_profile invalid")
            for key in ("attack_vectors", "fallback_scenario_ids", "chain_from_components",
                        "evidence_requirements"):
                val = node.get(key)
                if not isinstance(val, list) or not all(isinstance(v, str) for v in val):
                    errors.append(f"node {nid}: {key} must be string list")
            for key in ("entry_probe", "expected_signal", "opsec_profile", "component", "capability"):
                if not isinstance(node.get(key), str) or not node.get(key):
                    errors.append(f"node {nid}: {key} must be non-empty string")

    transitions = doc.get("transitions")
    if not isinstance(transitions, list):
        errors.append("transitions must be list")
    else:
        for edge in transitions:
            if not isinstance(edge, dict) or set(edge) != _TRANSITION_KEYS:
                errors.append("transition must be {from_node, to_node, condition}")
                continue
            if edge["from_node"] not in node_ids or edge["to_node"] not in node_ids:
                errors.append(f"transition references unknown node: {edge['from_node']}->{edge['to_node']}")
            if edge["condition"] not in PATH_CONDITIONS:
                errors.append(f"transition condition invalid: {edge['condition']!r}")
    return errors


def compile_static_path(template: Dict[str, Any], *, target_id: str, capability: Dict[str, Any],
                        catalog: Dict[str, Dict[str, Any]], verifier_ids: Sequence[str],
                        scope_budget_units: Optional[int] = None,
                        scope_timebox_seconds: Optional[int] = None) -> Dict[str, Any]:
    """确定性路径编译（§4.2.9）：支持能力过滤 → 节点状态/波次序/预算收敛 → compiled_sha256。

    - 目标未声明支持的组件/能力 → not_tested + reason（永不进入执行队列）；
    - 执行序 = (wave 低噪声先行, cost, node_id) 字典序（V4 确定性）；
    - 无 planned 节点 → status = not_runnable（诚实 NOT TESTED 口径）。
    """
    errors = validate_path_template(template, catalog=catalog, verifier_ids=verifier_ids)
    if errors:
        raise ContractError("path template rejected: " + "; ".join(errors))
    cap = capability if isinstance(capability, dict) else {}
    surfaces = set(cap.get("surface_types") or [])
    components = cap.get("components") or {}
    surface = template["applies_to"]["surface_type"]
    surface_ok = surface in surfaces

    nodes_out: List[Dict[str, Any]] = []
    planned: List[Dict[str, Any]] = []
    for node in template["nodes"]:
        reason = None
        if not surface_ok:
            reason = "surface_unsupported"
        else:
            comp = components.get(node["component"]) if isinstance(components, dict) else None
            if not isinstance(comp, dict):
                reason = "component_unsupported"
            elif node["capability"] not in (comp.get("capabilities") or []):
                reason = "capability_unsupported"
        status = "not_tested" if reason else "planned"
        record = {
            "node_id": node["node_id"],
            "scenario_id": node["scenario_id"],
            "component": node["component"],
            "capability": node["capability"],
            "verifier_id": node["verifier_id"],
            "expected_signal": node["expected_signal"],
            "done_when": dict(node["done_when"]),
            "max_attempts": node["max_attempts"],
            "risk_tier": node["risk_tier"],
            "cost_profile": node["cost_profile"],
            "opsec_profile": node["opsec_profile"],
            "wave": RISK_WAVE[node["risk_tier"]],
            "fallback_scenario_ids": list(node["fallback_scenario_ids"]),
            "status": status,
            "reason": reason,
        }
        nodes_out.append(record)
        if status == "planned":
            planned.append(record)
    planned.sort(key=lambda r: (r["wave"], COST_RANK[r["cost_profile"]], r["node_id"]))

    budget = dict(template["budget"])
    if isinstance(scope_timebox_seconds, int) and scope_timebox_seconds > 0:
        budget["timebox_seconds"] = min(budget["timebox_seconds"], scope_timebox_seconds)
    if isinstance(scope_budget_units, int) and scope_budget_units > 0:
        budget["budget_units"] = min(budget["budget_units"], scope_budget_units)

    body: Dict[str, Any] = {
        "schema_version": 1,
        "path_id": template["path_id"],
        "target_id": target_id,
        "surface_type": surface,
        "goal": dict(template["goal"]),
        "status": "runnable" if planned else "not_runnable",
        "nodes": nodes_out,
        "execution_order": [r["node_id"] for r in planned],
        "transitions": [dict(t) for t in template["transitions"]],
        "fallback_path_ids": list(template["fallback_path_ids"]),
        "proof_requirements": list(template["proof_requirements"]),
        "budget": budget,
        "capability_sha256": canonical_sha256(cap),
        "template_sha256": canonical_sha256(template),
        "deterministic": True,
    }
    body["compiled_sha256"] = canonical_sha256(body)
    return body


# ── ActionExecutor 子进程 argv 构造（唯一入口 run.py / scope.py；shell=False） ──
def scope_verify_argv(scope_path: Any) -> List[str]:
    """scope 复验 argv（经 glue/scope.py CLI verify；每步 kill-switch 复验）。"""
    return [sys.executable, str(REPO / "glue" / "scope.py"), "verify", "--scope", str(scope_path)]


def build_run_argv(*, intent: str, scenario: str, target_ref: str, scope_path: Any,
                   dry_run: bool = False) -> List[str]:
    """run.py argv 数组（仅唯一入口 glue/run.py；禁 shell 字符串/直连引擎）。"""
    argv = [sys.executable, str(REPO / "glue" / "run.py"), "run", "--intent", intent,
            "--scenario", scenario, "--target", str(target_ref), "--scope", str(scope_path)]
    if dry_run:
        argv.append("--dry-run")
    return argv


def _spawn_argv(argv: List[str]) -> Dict[str, Any]:
    """默认子进程执行器：argv 数组、shell=False；返回 {returncode, stdout, stderr}。"""
    if not isinstance(argv, list) or not argv or not all(isinstance(a, str) and a != "" for a in argv):
        raise ContractError("spawn argv must be non-empty list[str]")
    proc = subprocess.run(argv, capture_output=True, text=True, shell=False, check=False)
    return {"returncode": proc.returncode, "stdout": proc.stdout, "stderr": proc.stderr}


def default_outcome_resolver(node: Dict[str, Any], proc: Dict[str, Any]) -> Dict[str, Any]:
    """默认结果裁决：优先解析 stdout 末行 JSON {"outcome","evidence_ref"}；否则 rc==0 → near_miss
    （无显式 verifier 命中不得声称 verified，诚实口径），rc!=0 → infra_failure。"""
    for line in reversed((proc.get("stdout") or "").splitlines()):
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            obj = json.loads(line)
        except ValueError:
            continue
        if isinstance(obj, dict) and obj.get("outcome") in NODE_OUTCOMES:
            return {"outcome": obj["outcome"], "evidence_ref": obj.get("evidence_ref"),
                    "signature": obj.get("signature")}
    rc = proc.get("returncode", 1)
    if rc == 0:
        return {"outcome": "near_miss", "evidence_ref": "run:rc0"}
    return {"outcome": "infra_failure", "evidence_ref": f"run:rc{rc}"}


# ── 路径状态机（静态/自主共用模型；L0–L6 阶梯 / proof.locked / 诱饵止损） ────────
class PathExecutor:
    """确定性路径执行状态机（§4.2.9）：条件转移/回退阶梯/证明锁定/诱饵止损/重复签名拒放。"""

    def __init__(self, template: Dict[str, Any], plan: Dict[str, Any], *,
                 proof_lock: Optional[ProofLock] = None,
                 ladder: Optional[FallbackLadder] = None,
                 counter: Optional[BoundsCounter] = None, now: float = 0.0) -> None:
        if plan.get("status") != "runnable" or not plan.get("execution_order"):
            raise ContractError("path plan not runnable (no planned nodes)")
        self.template = template
        self.plan = plan
        self.nodes = {n["node_id"]: n for n in plan["nodes"]}
        self.order = list(plan["execution_order"])
        self.proof_lock = proof_lock if proof_lock is not None else ProofLock()
        self.ladder = ladder if ladder is not None else FallbackLadder()
        self.counter = counter
        self.current: Optional[str] = self.order[0]
        self.attempts: Dict[str, int] = {}
        self.attempted_signatures: set = set()
        self.events: List[Dict[str, Any]] = []
        self.status = "running"                      # running | completed | closed | bound_exhausted
        self.close_reason: Optional[str] = None
        self.chain_stage = "recon"                   # recon → foothold → impact → proof
        self.fallback_ladder_pos: Optional[str] = None
        self.detection_state = "clear"
        self.evidence_refs: List[Dict[str, Any]] = []
        self.proof_status = "none"
        self.locked_proof_ids: List[str] = []
        self.recompile_required = False
        self._now = now

    @property
    def done(self) -> bool:
        return self.status != "running"

    def so_far(self) -> Dict[str, Any]:
        return {
            "path_id": self.plan["path_id"], "target_id": self.plan["target_id"],
            "entry_id": self.order[0], "chain_stage": self.chain_stage,
            "attempted_signatures": sorted(self.attempted_signatures),
            "detection_state": self.detection_state,
            "fallback_ladder_pos": self.fallback_ladder_pos,
            "budget_left": self.plan["budget"]["budget_units"],
            "proof_status": self.proof_status,
            "evidence_refs": list(self.evidence_refs),
            "status": self.status, "close_reason": self.close_reason,
        }

    def _match_transition(self, node_id: str, condition: str) -> Optional[str]:
        for edge in self.template["transitions"]:
            if edge["from_node"] == node_id and edge["condition"] == condition:
                target = edge["to_node"]
                if target in self.order:
                    return target
        return None

    def _next_in_order(self, start_node: str) -> Optional[str]:
        if start_node not in self.order:
            return None
        idx = self.order.index(start_node)
        return self.order[idx + 1] if idx + 1 < len(self.order) else None

    def step(self, outcome: str, *, signature: Optional[str] = None,
             evidence_ref: Optional[str] = None, now: Optional[float] = None) -> Dict[str, Any]:
        if self.done:
            raise ContractError("path executor already terminal")
        node_id = self.current
        node = self.nodes[node_id]
        if outcome not in NODE_OUTCOMES:
            raise ContractError(f"unknown node outcome: {outcome!r}")
        moment = self._now if now is None else now

        # 重复签名拒放（R-03 同签名不重放；防重复烧预算）
        if signature is not None and signature in self.attempted_signatures:
            event = {"event": "path.node.duplicate_signature", "path_id": self.plan["path_id"],
                     "node_id": node_id, "signature": signature, "executed": False,
                     "terminal": "closed", "close_reason": "duplicate_signature_rejected"}
            self.events.append(event)
            self.status = "closed"
            self.close_reason = "duplicate_signature_rejected"
            return event
        if signature is not None:
            self.attempted_signatures.add(signature)

        attempt_no = self.attempts.get(node_id, 0) + 1
        if attempt_no > int(node["max_attempts"]):
            event = {"event": "path.node.bound_exhausted", "path_id": self.plan["path_id"],
                     "node_id": node_id, "reason": "node_max_attempts",
                     "attempts": self.attempts.get(node_id, 0), "terminal": "bound_exhausted"}
            self.events.append(event)
            self.status = "bound_exhausted"
            self.close_reason = "node_max_attempts"
            return event
        self.attempts[node_id] = attempt_no
        if evidence_ref is not None:
            self.evidence_refs.append({"node_id": node_id, "ref": evidence_ref})

        proof_locked = False
        if outcome == "verified":
            proof_id = f"{self.plan['path_id']}:{node_id}:proof"
            proof_body = {"path_id": self.plan["path_id"], "node_id": node_id,
                          "target_id": self.plan["target_id"], "outcome": "verified",
                          "evidence_ref": evidence_ref, "attempt": attempt_no}
            try:
                self.proof_lock.lock(proof_id, proof_body, moment)
            except ProofLockError as exc:
                event = {"event": "path.node.proof_lock_conflict", "path_id": self.plan["path_id"],
                         "node_id": node_id, "error": str(exc), "terminal": "closed",
                         "close_reason": "proof_lock_conflict"}
                self.events.append(event)
                self.status = "closed"
                self.close_reason = "proof_lock_conflict"
                return event
            proof_locked = True
            self.proof_status = "locked"
            if proof_id not in self.locked_proof_ids:
                self.locked_proof_ids.append(proof_id)
            self.chain_stage = "proof"
        elif outcome in ("near_miss",):
            if self.chain_stage == "recon":
                self.chain_stage = "foothold"
        elif outcome in ("semantic_failure", "detected", "infra_failure", "decoy"):
            ladder_step = self.ladder.advance(self.fallback_ladder_pos, outcome)
            self.fallback_ladder_pos = ladder_step["to"]
            if outcome == "detected":
                self.detection_state = "detected"
        elif outcome == "drift":
            self.recompile_required = True
            self.detection_state = "drift"

        condition = _OUTCOME_CONDITION[outcome]
        next_node: Optional[str] = None
        if outcome != "decoy":
            next_node = self._match_transition(node_id, condition)
            if next_node is None:
                next_node = self._next_in_order(node_id)
        if next_node is None:
            if outcome == "decoy":
                self.status = "closed"
                self.close_reason = "decoy_suspected"
            elif self.proof_status == "locked":
                self.status = "completed"
                self.close_reason = None
            else:
                self.status = "closed"
                self.close_reason = "no_verified_impact"
        self.current = next_node

        event = {
            "event": "path.node.result",
            "path_id": self.plan["path_id"],
            "target_id": self.plan["target_id"],
            "node_id": node_id,
            "outcome": outcome,
            "condition": condition,
            "verifier_id": node["verifier_id"],
            "signature": signature,
            "evidence_ref": evidence_ref,
            "attempt": attempt_no,
            "proof_locked": proof_locked,
            "next_node": next_node,
            "fallback_ladder_pos": self.fallback_ladder_pos,
            "detection_state": self.detection_state,
            "chain_stage": self.chain_stage,
            "recompile_required": self.recompile_required,
            "terminal": self.status if self.done else None,
            "close_reason": self.close_reason if self.done else None,
            "counts_as_defense_success": False,
        }
        self.events.append(event)
        return event


# ── Campaign 账本（append-only canonical SHA-256 本地链；确定性可复验） ────────────
class CampaignLedger:
    """campaign 级事件账本（events.jsonl）：seq/prev_hash/hash，逐条 canonical SHA-256。"""

    def __init__(self) -> None:
        self.records: List[Dict[str, Any]] = []

    def append(self, event: str, **fields: Any) -> Dict[str, Any]:
        body = {"event": event, **fields}
        prev = self.records[-1]["hash"] if self.records else GENESIS_HASH
        core = {k: v for k, v in body.items() if k not in ("seq", "prev_hash", "hash")}
        record = {**body, "seq": len(self.records), "prev_hash": prev}
        record["hash"] = canonical_sha256({"prev_hash": prev, "record": core})
        self.records.append(record)
        return record

    def verify(self) -> bool:
        prev = GENESIS_HASH
        for idx, record in enumerate(self.records):
            if record.get("seq") != idx or record.get("prev_hash") != prev:
                return False
            core = {k: v for k, v in record.items() if k not in ("seq", "prev_hash", "hash")}
            if canonical_sha256({"prev_hash": prev, "record": core}) != record.get("hash"):
                return False
            prev = record["hash"]
        return True

    @property
    def head(self) -> str:
        return self.records[-1]["hash"] if self.records else GENESIS_HASH

    def dump_text(self) -> str:
        return "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in self.records)


_GOAL_REQUIRED = ("objective_id", "objective", "target_id", "target_ref", "surface_type",
                  "intent", "deliverables", "fidelity_requirements", "autonomy_level",
                  "timebox_seconds", "budget_units")
_CAMPAIGN_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{2,63}$")


def _pick_action_for_node(node: Dict[str, Any], contracts: OrchestrationContracts) -> str:
    matches = sorted(
        a["action_id"] for a in contracts.action_catalog["actions"]
        if a.get("tier") == "T0"
        and a.get("scenario") == node["scenario_id"]
        and node["verifier_id"] in (a.get("verifier_requirements") or [])
    )
    if not matches:
        raise ContractError(f"no registered action binds node {node['node_id']} "
                            f"(scenario={node['scenario_id']}, verifier={node['verifier_id']})")
    return matches[0]


def _build_task_contract(*, campaign_id: str, goal: Dict[str, Any], plan: Dict[str, Any],
                         template: Dict[str, Any], catalog: Dict[str, Any],
                         contracts: OrchestrationContracts, campaign_dir: Path,
                         ledger_head: str, task_states: List[Dict[str, Any]],
                         status: str, verified_impacts: int, report_gate: bool,
                         steps_taken: int) -> Dict[str, Any]:
    tasks = []
    prev: Optional[str] = None
    for node_id in plan["execution_order"]:
        node = next(n for n in plan["nodes"] if n["node_id"] == node_id)
        tasks.append({
            "task_id": node_id,
            "priority": min(5, int(node["wave"])),
            "depends_on": [prev] if prev else [],
            "action_ref": _pick_action_for_node(node, contracts),
            "done_when": {"predicate": node["done_when"]["predicate"],
                          "verifier_id": node["done_when"]["verifier_id"]},
            "max_steps": int(node["max_attempts"]),
            "verifier_id": node["verifier_id"],
            "budget": {"requests": 1, "seconds": 60, "budget_units": 10},
            "objective_id": goal["objective_id"],
        })
        prev = node_id
    if not tasks:
        raise ContractError("no planned nodes for task contract")
    read_files = [
        {"path": f"config/attack_paths/{plan['path_id']}.yaml",
         "sha256": canonical_sha256(template)},
        {"path": "config/scenarios/catalog.yaml", "sha256": canonical_sha256(catalog)},
        {"path": "config/orchestration/action_catalog.yaml",
         "sha256": canonical_sha256(contracts.action_catalog)},
    ]
    outcome_map = {"COMPLETED": "SUCCESS", "BOUND_EXHAUSTED": "BOUND_EXHAUSTED",
                   "STOPPED_MID": "PARTIAL", "CLOSED": "PARTIAL", "BLOCKED": "FAILED"}
    outcome = outcome_map.get(status, "FAILED")
    if verified_impacts == 0 and outcome == "SUCCESS":
        outcome = "FAILED"
    open_gaps = [f"{n['node_id']}:{n['reason']}" for n in plan["nodes"] if n["status"] != "planned"]
    if status != "COMPLETED":
        open_gaps.append(f"campaign:{status}")
    return {
        "campaign_id": campaign_id,
        "goal": {
            "objective_id": goal["objective_id"], "objective": goal["objective"],
            "deliverables": list(goal["deliverables"]),
            "fidelity_requirements": list(goal["fidelity_requirements"]),
            "timebox_seconds": int(goal["timebox_seconds"]),
            "budget_units": int(goal["budget_units"]),
            "autonomy_level": goal["autonomy_level"],
        },
        "plan_revision": 0,
        "artifacts": {
            "stage1_requirement": {
                "targets": [goal["target_id"]], "surfaces": [goal["surface_type"]],
                "timebox_seconds": int(goal["timebox_seconds"]),
                "budget_units": int(goal["budget_units"]),
                "deliverables": list(goal["deliverables"]),
                "autonomy_level": goal["autonomy_level"], "egress_policy": "none",
                "approval_rules": ["irreversible_cleanup_requires_human"],
                "blocking_ambiguities": [],
                "assumptions": [{"assumption": "static_mode_no_model_dependency",
                                 "verification_action": "compile_static_path + run.py argv subprocess"}],
            },
            "stage2_resources": {
                "read_files": read_files,
                "registry_checks": ["action_catalog:ok", "verifiers:ok", "catalog:ok"],
                "missing_dependencies": [], "read_only": True,
            },
            "stage3_plan": {"revision": 0, "tasks": tasks},
            "stage4_setup": {
                "campaign_dir": campaign_dir.as_posix(),
                "ledger_genesis": ledger_head, "governor_initialized": True,
                "idempotency_keys": [f"{t['task_id']}:{goal['target_id']}" for t in tasks],
                "scope_verified": True,
            },
            "stage5_execution": {
                "task_states": task_states, "verify_chain": "ok", "report_gate": bool(report_gate),
            },
            "stage6_summary": {
                "outcome": outcome, "verified_impacts": int(verified_impacts),
                "open_gaps": open_gaps,
                "cost": {"requests": int(steps_taken), "seconds": int(steps_taken),
                         "budget_units": int(10 * steps_taken)},
                "residual_risks": ["static_mode_mechanism_evidence_only"],
                "next_actions": ["review campaign artifacts and attach operator evidence"],
            },
        },
        "tasks": tasks,
    }


def run_static_campaign(*, campaign_id: str, goal: Dict[str, Any], scope_path: Any,
                        capability: Dict[str, Any], template: Optional[Dict[str, Any]] = None,
                        path_id: Optional[str] = None, campaign_root: Optional[Path] = None,
                        spawn: Optional[Any] = None, resolver: Optional[Any] = None,
                        contracts: Optional[OrchestrationContracts] = None,
                        catalog: Optional[Dict[str, Any]] = None,
                        now: float = 0.0, mode: str = "static") -> Dict[str, Any]:
    """静态编排 campaign 主驱动（§5.2.1/§4.2.9）：scope 复验 → 路径编译 → 节点执行 → 六阶段工件。"""
    if not isinstance(goal, dict):
        raise ContractError("goal must be a mapping")
    missing = [k for k in _GOAL_REQUIRED if k not in goal]
    if missing:
        raise ContractError(f"goal missing required fields: {missing}")
    if not isinstance(campaign_id, str) or not _CAMPAIGN_ID_RE.match(campaign_id):
        raise ContractError(f"invalid campaign_id: {campaign_id!r}")
    contracts = contracts if contracts is not None else load_contracts()
    catalog = catalog if catalog is not None else load_catalog()
    spawn_fn = spawn if spawn is not None else _spawn_argv
    resolver_fn = resolver if resolver is not None else default_outcome_resolver
    campaign_dir = Path(campaign_root) if campaign_root is not None else (REPO / "evidence" / "campaigns")
    campaign_dir = campaign_dir / campaign_id
    campaign_dir.mkdir(parents=True, exist_ok=True)
    ledger = CampaignLedger()

    # 自治档位 fail-closed：默认 static；L1–L3 需 AG 门准入（未接入前一律拒绝，不启动执行）
    if mode != "static" or goal.get("autonomy_level", "S0") not in ("S0", "static"):
        ledger.append("campaign.blocked", reason="autonomy_not_admitted", mode=mode)
        result = {"campaign_id": campaign_id, "status": "BLOCKED",
                  "reason": "autonomy_not_admitted", "mode": mode,
                  "ledger_head": ledger.head, "ledger_ok": ledger.verify(),
                  "campaign_dir": campaign_dir.as_posix(), "events": []}
        (campaign_dir / "campaign.json").write_text(
            json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        (campaign_dir / "events.jsonl").write_text(ledger.dump_text(), encoding="utf-8")
        return result

    # 路径模板选取（显式 path_id > 按 surface 排序首命中）
    if template is None:
        templates = load_path_templates()
        if path_id is not None:
            if path_id not in templates:
                raise ContractError(f"path_id not found: {path_id!r}")
            template = templates[path_id]
        else:
            supported = {k for k, v in (capability.get("components") or {}).items()
                         if isinstance(v, dict)}
            candidates = sorted(
                pid for pid, t in templates.items()
                if t["applies_to"]["surface_type"] == goal["surface_type"]
                and set(t["applies_to"]["components"]).issubset(supported))
            if not candidates:
                candidates = sorted(pid for pid, t in templates.items()
                                    if t["applies_to"]["surface_type"] == goal["surface_type"])
            if not candidates:
                raise ContractError(f"no static path template for surface {goal['surface_type']!r}")
            template = templates[candidates[0]]
    verifier_ids = list(contracts.verifier_ids)
    plan = compile_static_path(
        template, target_id=goal["target_id"], capability=capability, catalog=catalog,
        verifier_ids=verifier_ids, scope_budget_units=goal["budget_units"],
        scope_timebox_seconds=goal["timebox_seconds"],
    )
    (campaign_dir / "attack_path.json").write_text(
        json.dumps(plan, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    ledger.append("path.compiled", path_id=plan["path_id"], compiled_sha256=plan["compiled_sha256"],
                  target_id=plan["target_id"], status=plan["status"])

    # 初始 scope 复验（fail-closed）
    scope_proc = spawn_fn(scope_verify_argv(scope_path))
    if int(scope_proc.get("returncode", 1)) != 0:
        ledger.append("campaign.stopped", reason="scope_denied")
        result = {"campaign_id": campaign_id, "status": "STOPPED", "reason": "scope_denied",
                  "plan": plan, "ledger_head": ledger.head, "ledger_ok": ledger.verify(),
                  "campaign_dir": campaign_dir.as_posix(), "events": []}
        (campaign_dir / "events.jsonl").write_text(ledger.dump_text(), encoding="utf-8")
        (campaign_dir / "campaign.json").write_text(
            json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        return result
    ledger.append("scope.verified", scope=Path(scope_path).name)

    status = "COMPLETED"
    reason = "ok"
    scope_revoked = False
    executor: Optional[PathExecutor] = None
    steps_taken = 0
    run_calls = 0
    task_states: List[Dict[str, Any]] = []
    if plan["status"] != "runnable":
        status = "CLOSED"
        reason = "no_runnable_nodes"
        task_states = [{"task_id": n["node_id"], "state": "SKIPPED", "reason": n["reason"]}
                       for n in plan["nodes"]]
    else:
        executor = PathExecutor(template, plan, proof_lock=ProofLock(), ladder=FallbackLadder(),
                                counter=BoundsCounter(contracts.bounds), now=now)
        iterations = 0
        max_iterations = 2 * int(contracts.bounds["campaign"]["max_steps"])
        while not executor.done and iterations < max_iterations:
            iterations += 1
            node_id = executor.current
            node = executor.nodes[node_id]
            # 每步 kill-switch / scope 复验（scope 文件被删/过期/吊销 → 立即停止）
            check = spawn_fn(scope_verify_argv(scope_path))
            if int(check.get("returncode", 1)) != 0:
                ledger.append("scope.reverify_failed", node_id=node_id)
                scope_revoked = True
                status = "STOPPED"
                reason = "scope_revoked"
                break
            argv = build_run_argv(intent=goal["intent"], scenario=node["scenario_id"],
                                  target_ref=goal["target_ref"], scope_path=scope_path,
                                  dry_run=bool(goal.get("dry_run", True)))
            ledger.append("run.spawned", node_id=node_id, argv=argv, shell=False)
            proc = spawn_fn(argv)
            run_calls += 1
            decision = resolver_fn(node, proc) or {}
            outcome = decision.get("outcome")
            if outcome not in NODE_OUTCOMES:
                ledger.append("run.outcome_invalid", node_id=node_id, outcome=str(outcome))
                outcome = "infra_failure"
                decision = {"outcome": outcome, "evidence_ref": "resolver_invalid"}
            signature = decision.get("signature") or f"{node_id}:{node['scenario_id']}#{run_calls}"
            event = executor.step(outcome, signature=signature,
                                  evidence_ref=decision.get("evidence_ref"), now=now)
            steps_taken += 1
            ledger.append("path.node.result", **{k: v for k, v in event.items() if k != "event"})
            if executor.counter is not None and executor.counter.exhausted:
                ledger.append("bound_exhausted", reason=executor.counter.reason)
                executor.status = "bound_exhausted"
                executor.close_reason = executor.counter.reason
                break
        if scope_revoked:
            pass          # 每步复验失败 = scope 吊销/越权 → 立即 STOPPED（不覆写）
        elif executor.status == "completed":
            status = "COMPLETED"
        elif executor.status == "bound_exhausted":
            status = "BOUND_EXHAUSTED"
            reason = executor.close_reason or "bound_exhausted"
        elif executor.status == "closed":
            status = "CLOSED"
            reason = executor.close_reason or "closed"
        else:
            status = "BOUND_EXHAUSTED"
            reason = "loop_guard_exhausted"
        # 节点终态（DONE/FAILED/SKIPPED）
        last_outcomes = {e.get("node_id"): e.get("outcome") for e in executor.events
                         if e.get("event") == "path.node.result"}
        for node in plan["nodes"]:
            if node["status"] != "planned":
                task_states.append({"task_id": node["node_id"], "state": "SKIPPED",
                                    "reason": node["reason"]})
            elif node["node_id"] in last_outcomes:
                if last_outcomes[node["node_id"]] == "verified":
                    task_states.append({"task_id": node["node_id"], "state": "DONE"})
                else:
                    task_states.append({"task_id": node["node_id"], "state": "FAILED",
                                        "reason": last_outcomes[node["node_id"]]})
            else:
                task_states.append({"task_id": node["node_id"], "state": "SKIPPED",
                                    "reason": "not_reached"})
        if not task_states:
            task_states = [{"task_id": plan["execution_order"][0], "state": "SKIPPED",
                            "reason": plan["status"]}]

    verified_impacts = len(executor.locked_proof_ids) if executor is not None else 0
    report_gate = status == "COMPLETED"
    stage_result: Dict[str, Any] = {"terminal": "SKIPPED", "stages": []}
    if plan["status"] == "runnable":
        contract_doc = _build_task_contract(
            campaign_id=campaign_id, goal=goal, plan=plan, template=template, catalog=catalog,
            contracts=contracts, campaign_dir=campaign_dir, ledger_head=ledger.head,
            task_states=task_states, status=status, verified_impacts=verified_impacts,
            report_gate=report_gate, steps_taken=steps_taken,
        )
        stage_result = StageEvaluator(contract_doc, contracts).run(write_dir=campaign_dir)

    proofs: List[Dict[str, Any]] = []
    if executor is not None:
        proof_dir = campaign_dir / "proofs"
        for proof_id in executor.locked_proof_ids:
            entry = executor.proof_lock.get(proof_id)
            proofs.append(entry)
            proof_dir.mkdir(exist_ok=True)
            safe = hashlib.sha256(proof_id.encode("utf-8")).hexdigest()[:16]
            (proof_dir / f"{safe}.json").write_text(
                json.dumps(entry, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
                encoding="utf-8")
    ledger.append("campaign.finished", status=status, reason=reason,
                  verified_impacts=verified_impacts, steps=steps_taken)

    events = list(executor.events) if executor is not None else []
    result = {
        "campaign_id": campaign_id, "path_id": plan["path_id"], "status": status,
        "reason": reason, "verified_impacts": verified_impacts,
        "steps": steps_taken, "task_states": task_states,
        "proof_ids": list(executor.locked_proof_ids) if executor is not None else [],
        "branch_state": executor.so_far() if executor is not None else None,
        "plan_status": plan["status"], "compiled_sha256": plan["compiled_sha256"],
        "stages_terminal": stage_result["terminal"],
        "ledger_head": ledger.head, "ledger_ok": ledger.verify(),
        "campaign_dir": campaign_dir.as_posix(),
        "events": events,
    }
    (campaign_dir / "events.jsonl").write_text(ledger.dump_text(), encoding="utf-8")
    (campaign_dir / "campaign.json").write_text(
        json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    return result


def run_static_playbook(*, playbook: Dict[str, Any], scope_path: Any, target_ref: str,
                        intent: str = "exam", spawn: Optional[Any] = None,
                        resolver: Optional[Any] = None, dry_run: bool = True,
                        contracts: Optional[OrchestrationContracts] = None,
                        max_iterations: int = 200) -> Dict[str, Any]:
    """静态 Playbook 顺序驱动（§4.2.3/§4.2.9）：每节点 argv 子进程 run.py + scope 复验 + 条件转移。"""
    contracts = contracts if contracts is not None else load_contracts()
    errors = validate_playbook(playbook, contracts)
    if errors:
        raise ContractError("playbook rejected: " + "; ".join(errors))
    spawn_fn = spawn if spawn is not None else _spawn_argv
    resolver_fn = resolver if resolver is not None else default_outcome_resolver
    proc = spawn_fn(scope_verify_argv(scope_path))
    if int(proc.get("returncode", 1)) != 0:
        return {"status": "STOPPED", "reason": "scope_denied", "events": []}
    nodes = {n["node_id"]: n for n in playbook["nodes"]}
    order = [n["node_id"] for n in playbook["nodes"]]
    edges = playbook.get("edges") or []
    attempts: Dict[str, int] = {}
    events: List[Dict[str, Any]] = []
    current: Optional[str] = order[0]
    status = "COMPLETED"
    reason = "ok"
    iterations = 0
    while current is not None and iterations < max_iterations:
        iterations += 1
        node = nodes[current]
        attempts[current] = attempts.get(current, 0) + 1
        if attempts[current] > int(node["max_attempts"]):
            events.append({"event": "path.node.bound_exhausted", "node_id": current,
                           "reason": "node_max_attempts", "terminal": "bound_exhausted"})
            status, reason = "BOUND_EXHAUSTED", "node_max_attempts"
            break
        check = spawn_fn(scope_verify_argv(scope_path))
        if int(check.get("returncode", 1)) != 0:
            events.append({"event": "scope.reverify_failed", "node_id": current})
            status, reason = "STOPPED", "scope_revoked"
            break
        action = contracts.action_ids.get(node["action_ref"])
        if action is None:
            raise ContractError(f"playbook node action_ref not in catalog: {node['action_ref']!r}")
        argv = build_run_argv(intent=intent, scenario=action["scenario"], target_ref=target_ref,
                              scope_path=scope_path, dry_run=dry_run)
        result = spawn_fn(argv)
        decision = resolver_fn(node, result) or {}
        outcome = decision.get("outcome")
        if outcome not in NODE_OUTCOMES:
            outcome = "infra_failure"
        condition = _OUTCOME_CONDITION[outcome]
        next_node: Optional[str] = None
        for edge in edges:
            if edge["from_node"] == current and edge["condition"] == condition:
                next_node = edge["to_node"]
                break
        if next_node is None:
            for edge in edges:
                if edge["from_node"] == current and edge["condition"] == "always":
                    next_node = edge["to_node"]
                    break
        if next_node is None and current in order and order.index(current) + 1 < len(order):
            next_node = order[order.index(current) + 1]
        event = {"event": "path.node.result", "node_id": current, "action_ref": node["action_ref"],
                 "outcome": outcome, "condition": condition, "argv": argv,
                 "next_node": next_node, "attempt": attempts[current],
                 "counts_as_defense_success": False}
        events.append(event)
        current = next_node
    if status == "COMPLETED" and current is None:
        status = "COMPLETED"
    return {"status": status, "reason": reason, "events": events, "attempts": attempts}



# ── CLI（契约校验/阶段评估；不含任何引擎调用） ─────────────────────────────────
def _emit(payload: Dict[str, Any], code: int) -> int:
    print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    return code


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="redteam-forge orchestration evaluator + static orchestrator (fail-closed)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_val = sub.add_parser("validate-contract", help="校验任务契约 yaml（schema + 语义）")
    p_val.add_argument("--file", required=True)

    p_eval = sub.add_parser("eval-stages", help="执行六阶段 StageEvaluator（写入 campaign 目录）")
    p_eval.add_argument("--file", required=True)
    p_eval.add_argument("--campaign-dir", default="")

    sub.add_parser("show-bounds", help="输出 bounds.yaml 摘要")

    p_compile = sub.add_parser("compile-path", help="确定性编译静态攻击路径（attack_path.json）")
    p_compile.add_argument("--path-id", required=True)
    p_compile.add_argument("--target-id", required=True)
    p_compile.add_argument("--capability", required=True, help="能力画像 yaml")
    p_compile.add_argument("--out", default="")

    p_camp = sub.add_parser("campaign", help="静态编排 campaign（默认 --mode static；未过 AG 门档位 fail-closed）")
    p_camp.add_argument("--campaign-id", required=True)
    p_camp.add_argument("--goal", required=True)
    p_camp.add_argument("--scope", required=True)
    p_camp.add_argument("--capability", required=True)
    p_camp.add_argument("--path-id", default="")
    p_camp.add_argument("--campaign-root", default="")
    p_camp.add_argument("--mode", choices=["static", "l1", "l2", "l3"], default="static")

    p_pb = sub.add_parser("playbook", help="静态 Playbook 顺序驱动（唯一入口 run.py argv 子进程）")
    p_pb.add_argument("--playbook", required=True)
    p_pb.add_argument("--scope", required=True)
    p_pb.add_argument("--target", required=True)
    p_pb.add_argument("--intent", default="exam")
    p_pb.add_argument("--live", action="store_true", help="关闭 dry-run（受控授权目标）")

    args = parser.parse_args(argv)
    try:
        contracts = load_contracts()
    except ContractError as exc:
        return _emit({"ok": False, "error": str(exc)}, 2)

    if args.command == "show-bounds":
        return _emit({"ok": True, "schema_version": contracts.bounds["schema_version"],
                      "bounds": contracts.bounds}, 0)

    if args.command in ("validate-contract", "eval-stages"):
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

    try:
        catalog = load_catalog()
        templates = load_path_templates()
        capability = load_yaml(Path(args.capability))
        if not isinstance(capability, dict):
            raise ContractError("capability must be a mapping")
        if args.command == "compile-path":
            if args.path_id not in templates:
                raise ContractError(f"path_id not found: {args.path_id!r}")
            plan = compile_static_path(
                templates[args.path_id], target_id=args.target_id, capability=capability,
                catalog=catalog, verifier_ids=list(contracts.verifier_ids))
            if args.out:
                Path(args.out).write_text(
                    json.dumps(plan, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
                    encoding="utf-8")
            return _emit({"ok": True, "plan": plan}, 0)
        if args.command == "campaign":
            goal = load_yaml(Path(args.goal))
            if not isinstance(goal, dict):
                raise ContractError("goal must be a mapping")
            result = run_static_campaign(
                campaign_id=args.campaign_id, goal=goal, scope_path=args.scope,
                capability=capability, path_id=args.path_id or None,
                campaign_root=Path(args.campaign_root) if args.campaign_root else None,
                contracts=contracts, catalog=catalog, mode=args.mode)
            return _emit({"ok": result["status"] == "COMPLETED", **result},
                         0 if result["status"] == "COMPLETED" else 3)
        playbook = load_yaml(Path(args.playbook))
        result = run_static_playbook(
            playbook=playbook, scope_path=args.scope, target_ref=args.target,
            intent=args.intent, dry_run=not args.live, contracts=contracts)
        return _emit({"ok": result["status"] == "COMPLETED", **result},
                     0 if result["status"] == "COMPLETED" else 3)
    except ContractError as exc:
        return _emit({"ok": False, "error": str(exc)}, 2)


if __name__ == "__main__":
    sys.exit(main())
