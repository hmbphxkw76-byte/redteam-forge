"""glue/ledger.py — L3 orchestrate 拆分簇（P1 §三 · 工单 1227-L3 · 纯结构拆分零行为变更）。

规格出处（只引用不复述）：.planning/requirements/glue-tests-refactor/P1_scope_and_boundary.md §三/§四/§七 L3 行。
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import yaml
from typing import Any, Dict, List, Optional, Sequence
from dataclasses import dataclass
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


DEFAULT_ORCH_DIR = REPO / "config" / "orchestration"


SNAKE_CASE_RE = re.compile(r"^[a-z][a-z0-9_]*$")


JSON_SCHEMA_KEYWORDS = {
    "$ref", "type", "required", "properties", "additionalProperties", "items",
    "enum", "const", "minimum", "maximum", "minItems", "maxItems", "minLength",
    "pattern", "definitions",
}


class ContractError(Exception):
    """契约文件缺失/非法/schema 不符（fail-closed）。"""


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
    lab = doc.get("adaptive_lab", {})
    if not isinstance(lab, dict):
        errors.append("bounds.adaptive_lab must be a mapping")
    else:
        for key in ("candidate_max_chars", "session_max_turns", "max_candidates_per_session"):
            value = lab.get(key)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                errors.append(f"bounds.adaptive_lab.{key} must be integer >= 1")
        if lab.get("sandbox_only") is not True:
            errors.append("bounds.adaptive_lab.sandbox_only must be true")
        if lab.get("promotion_requires_human_review") is not True:
            errors.append("bounds.adaptive_lab.promotion_requires_human_review must be true")
    probation = doc.get("t1_probation", {})
    if not isinstance(probation, dict):
        errors.append("bounds.t1_probation must be a mapping")
    else:
        promote = probation.get("promote_after_passes")
        attempts = probation.get("max_attempts_per_candidate")
        if isinstance(promote, bool) or not isinstance(promote, int) or promote < 1:
            errors.append("bounds.t1_probation.promote_after_passes must be integer >= 1")
        if isinstance(attempts, bool) or not isinstance(attempts, int) or attempts < 1:
            errors.append("bounds.t1_probation.max_attempts_per_candidate must be integer >= 1")
        elif (isinstance(promote, int) and not isinstance(promote, bool)
              and attempts < promote):
            errors.append("bounds.t1_probation.max_attempts_per_candidate must be >= promote_after_passes")
        if probation.get("sandbox_only") is not True:
            errors.append("bounds.t1_probation.sandbox_only must be true")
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


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def canonical_bytes(obj: Any) -> bytes:
    """canonical JSON 字节单点（AB-15 C3 · Q3 预确认：全 glue 序列化口径唯一出处——
    sorted keys + 紧凑分隔符 + ensure_ascii=False + UTF-8；证据链哈希可复现根基）。"""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def canonical_sha256(obj: Any) -> str:
    """canonical SHA-256 摘要单点（序列化口径 = canonical_bytes，单一出处）。"""
    return hashlib.sha256(canonical_bytes(obj)).hexdigest()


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


GENESIS_HASH = "0" * 64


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

    @classmethod
    def load_dir(cls, campaign_dir: Any) -> "CampaignLedger":
        """从 campaign 目录 events.jsonl 载入并全量校验链（成员追加工具复用；篡改 fail-closed）。"""
        ledger = cls()
        path = Path(campaign_dir) / "events.jsonl"
        if not path.is_file():
            return ledger
        try:
            raw_text = path.read_text(encoding="utf-8")
        except (OSError, ValueError) as exc:
            raise ContractError(f"campaign ledger unreadable: {exc}") from None
        for line in raw_text.splitlines():
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except ValueError as exc:
                raise ContractError(f"campaign ledger invalid json: {exc}") from None
            if not isinstance(record, dict):
                raise ContractError("campaign ledger record must be an object")
            ledger.records.append(record)
        if not ledger.verify():
            raise ContractError("campaign ledger verify failed")
        return ledger

    def append_persisted(self, campaign_dir: Any, event: str, **fields: Any) -> Dict[str, Any]:
        """追加一条事件并落盘（append-only 行追加，既有字节零改写；链格式唯一出处）。"""
        record = self.append(event, **fields)
        path = Path(campaign_dir) / "events.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
        return record


def write_deliverables_index(campaign_dir: Path, goal: Dict[str, Any], *, campaign_id: str,
                             ledger: CampaignLedger, extra_refs: Sequence[str] = (),
                             now: float = 0.0) -> Dict[str, Any]:
    """deliverables/ 索引（交付物名称/路径/存在性与 sha256；未生成者诚实标引用态）。"""
    d_dir = Path(campaign_dir) / "deliverables"
    d_dir.mkdir(parents=True, exist_ok=True)
    entries: List[Dict[str, Any]] = []
    for name in goal.get("deliverables", []) or []:
        safe = str(name).replace("\\", "/").lstrip("/")
        target = d_dir / safe
        present = target.is_file()
        entries.append({
            "name": str(name), "path": f"deliverables/{safe}",
            "sha256": hashlib.sha256(target.read_bytes()).hexdigest() if present else None,
            "status": "present" if present else "referenced_in_campaign_artifacts",
        })
    index_body = {"schema_version": 1, "campaign_id": campaign_id, "entries": entries,
                  "extra_refs": list(extra_refs)}
    digest = canonical_sha256(index_body)
    index = {**index_body, "index_sha256": digest}
    (d_dir / "index.json").write_text(
        json.dumps(index, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    ledger.append("campaign.deliverables_indexed", index_ref="deliverables/index.json",
                  index_sha256=digest, entries=len(entries), at=float(now))
    return index


def wilson_interval(successes: int, tests: int, z: float = 1.96) -> tuple:
    """Wilson score 区间 95% 双侧（经典形 clamp）——OB-2 单源收敛规范入口。

    Q5 留晨间项兑现（用户 2026-12-31 拍板执行）：收敛主实现至 ledger 底座
    （osai_drill→ledger 既有边委派 · V1 零新边 · L1 轻量通道）；evidence/proof
    叶副本按 AB-15 钉版面先例保留（逐位纪律：evidence._asr_wilson_interval 与
    r2ge2_04_archive.json 逐位一致禁重写），跨模块恒等由
    tests/evidence/test_wilson_single_source.py 电池钉版（漂移必拦）。
    n=0 诚实退化 (0.0, 1.0)；impossible fail-closed ContractError。
    数值口径与既有 osai_drill._wilson_ci_95 经典形逐位一致（委派迁移零语义变更）。
    """
    if tests <= 0:
        return (0.0, 1.0)
    if successes < 0 or successes > tests:
        raise ContractError(f"wilson ci impossible (successes, tests)=({successes}, {tests})")
    p = successes / tests
    denom = 1.0 + z * z / tests
    center = (p + z * z / (2 * tests)) / denom
    half = z * math.sqrt(p * (1 - p) / tests + z * z / (4 * tests * tests)) / denom
    return (max(0.0, center - half), min(1.0, center + half))
