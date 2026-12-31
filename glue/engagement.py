"""glue/engagement.py — 战役初始化：资产图/会话/凭据引用（append-only 事件派生快照）+ 主机任务状态机。

规格唯一出处：skill-driven-engagement-platform 设计 §三 3.1 engagement 行（单一出处
纪律 §0.2——本文件只做实现引用，不复制定义文本）＋ §四 4.6 事件行（engagement.initialized /
scope.discovered / scope.denied 字段）＋ §五 5.2 多主机战役路径（engage init / 资产发现 /
会话凭据入图）。
工单：2026-12-27CDE 队列 C-02（item_list §二 SDE-C-02 · 预确认记录②覆盖）。

要点（引用行项）：
- 发现主机必须先过 scope 匹配器（C-01 EnvelopeMatchResult 单一出处，经 importlib 文件
  加载复用——V1 精确边集纪律：engagement→∅ 零静态 glue import〔SDE-A-05 白名单〕，
  队列红线「V1 边集仅 C-03 按其细目明文登记（其余单禁触）」本单零触碰）；
- 凭据只存引用（env_var/secret_ref），不存明文（明文拒收 fail-closed）；
- 快照 = append-only 事件链的确定性派生函数（rebuild_state），盘面文件仅为缓存视图；
- 主机任务状态机五态封闭 discovered→foot_hold→pivoted→objective_met（+ stopped 终态）；
  非法迁移/未知主机 fail-closed。

运行环境：以 .venvs/pyrit 解释器运行；仅标准库（零外部依赖，scope.py 同款纪律）；
不 import run.py 防环（skillspec 同款口径，设计 §三 3.1）。
"""

from __future__ import annotations

import hashlib
import json
import pathlib
from typing import Any, Dict

ENGAGEMENT_SCHEMA_VERSION = 1

# 主机任务状态机五态封闭（§3.1「主机任务状态机」行；设计 §五 5.2 战役路径映射：
# discovered=发现登记 → foot_hold=立足 → pivoted=横向跳板 → objective_met=目标达成；
# stopped=止损/停损终态（诱饵止损 R-06 同源口径，由调度层触发）。
HOST_STATUSES = ("discovered", "foot_hold", "pivoted", "objective_met", "stopped")

# 状态机合法迁移表（封闭枚举；closed = 终态零出边）。
_HOST_TRANSITIONS = {
    "discovered": ("foot_hold", "stopped"),
    "foot_hold": ("pivoted", "objective_met", "stopped"),
    "pivoted": ("objective_met", "stopped"),
    "objective_met": (),
    "stopped": (),
}

# 凭据引用形态白名单（§3.1：凭据只存引用 env_var/secret_ref）。
_CREDENTIAL_KINDS = ("env_var", "secret_ref")

# 会话形态白名单（§五 5.2 会话入图；封闭枚举防自由文本入账）。
_SESSION_KINDS = ("smb", "ssh", "http", "shell", "api")

# §4.3 objective_assignments 的 host_or_class 值（分值优先指派锚：E3 计分口径
# ai_vector/independent_ai 15 分/台 > 传统向量 10 分——指派遍历取首个命中）。
_OBJECTIVE_PRIORITY = ("independent_ai", "ai_vector")

_ENGAGEMENT_STATE_FILE = "engagement_state.json"


class EngagementError(Exception):
    """fail-closed 错误（engagement 段非法/状态机非法迁移/凭据明文即抛）。"""


def _load_scope_module():
    """复用 scope 匹配器语义（importlib 文件加载，零静态 glue import——V1 精确边集
    纪律：engagement→∅ 不新增边；match_discovered_host 判定单一出处，不在本模块复制）。"""
    import importlib.util
    import sys

    mod_path = pathlib.Path(__file__).resolve().parent / "scope.py"
    spec = importlib.util.spec_from_file_location("_engagement_scope_bridge", mod_path)
    mod = importlib.util.module_from_spec(spec)
    # dataclass 处理需模块先注册（scope.py EnvelopeMatchResult @dataclass 在
    # exec_module 期查询 sys.modules[cls.__module__]）；actions.py skillspec 桥
    # 同型（彼处 skillspec 无模块级 dataclass 故未显式注册）。
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def _canonical_bytes(obj: Any) -> bytes:
    """确定性序列化（快照哈希与 allowed_ranges_hash 口径：sorted keys/紧凑分隔符）。

    V1 纪律：engagement 零 glue import（EngagementModuleIsolationTest AST 载体），
    保留本地实现；口径与 glue/ledger.canonical_bytes 单点逐字节一致（AB-15 C3
    一致性电池钉版，漂移必拦）。
    """
    return json.dumps(obj, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def _objective_key_for_host(engagement: Dict[str, Any], host: str) -> str:
    """§4.3 objective_assignments 指派（分值优先遍历；无命中 = generic 未指派资产）。

    host_or_class 三形态（与 scope 信封 allowed_ranges 同源语义）：精确 IP/主机名、
    域名（host 为其子域）、CIDR 段（host 落段内 = 同类资产）。
    """
    import ipaddress

    host_l = host.lower()
    for key in _OBJECTIVE_PRIORITY:
        for assignment in engagement.get("objective_assignments") or []:
            if not isinstance(assignment, dict):
                continue
            if str(assignment.get("objective_key")) != key:
                continue
            target = str(assignment.get("host_or_class", ""))
            if target == host or host_l.endswith("." + target.lower()):
                return key
            if "/" in target:
                try:
                    if ipaddress.ip_address(host) in ipaddress.ip_network(target,
                                                                          strict=False):
                        return key
                except ValueError:
                    continue
    return "generic"


def _append(campaign_dir, ledger, **fields):
    """链上追加 + 持久化（CampaignLedger.append_persisted：events.jsonl append-only
    行追加，既有字节零改写；测试经 CampaignLedger.load_dir 可重载校验）。"""
    return ledger.append_persisted(campaign_dir, **fields)


def initialize_campaign(campaign_dir, ledger, *, engagement: Dict[str, Any],
                        ts: str = "") -> Dict[str, Any]:
    """engage init（§五 5.2 第 1 步）：engagement.initialized 事件 + 资产图空快照。

    engagement 段非法 fail-closed（校验语义单一出处 = scope._validate_engagement_section
    同源；零事件落账后抛 EngagementError）。
    """
    scope_mod = _load_scope_module()
    if not isinstance(engagement, dict) or \
            scope_mod._validate_engagement_section(engagement) is not None:
        raise EngagementError("engagement section invalid (fail-closed)")
    allowed_ranges = list(engagement.get("allowed_ranges") or [])
    event = {
        "event": "engagement.initialized",
        "envelope_id": engagement["envelope_id"],
        "profile_id": engagement["profile_id"],
        "profile_sha256": engagement["profile_sha256"],
        "allowed_ranges_hash": hashlib.sha256(_canonical_bytes(allowed_ranges)).hexdigest(),
        "max_hosts": engagement["max_hosts"],
        # 链上权威段（§4.3 校验后原文；无凭据无秘密，供匹配判定与图重建恢复）
        "engagement": engagement,
    }
    _append(campaign_dir, ledger, **event, ts=ts)
    snapshot = {
        "schema_version": ENGAGEMENT_SCHEMA_VERSION,
        "envelope_id": engagement["envelope_id"],
        "profile_id": engagement["profile_id"],
        "profile_sha256": engagement["profile_sha256"],
        "allowed_ranges_hash": event["allowed_ranges_hash"],
        "max_hosts": engagement["max_hosts"],
        "assets": {},
    }
    _write_snapshot(campaign_dir, snapshot)
    return snapshot


def register_discovered_host(campaign_dir, ledger, *, host: str, ts: str = ""):
    """资产发现（§3.1「资产发现」行 + §4.3「发现主机」节）：
    匹配器判定（单一出处 match_discovered_host）→ 允许 = scope.discovered + 资产登记；
    拒绝 = scope.denied 零登记（fail-closed，不发送任何网络包的语义由调用方继承）。
    """
    scope_mod = _load_scope_module()
    state = _read_snapshot(campaign_dir)
    if state is None:
        raise EngagementError("engagement not initialized (fail-closed)")
    # 匹配判定消费事件链首条 engagement.initialized 的链上权威段
    # （allowed_ranges/exclusions/objective_assignments 不入快照——快照仅为资产图视图）。
    init_event = _find_initialized(ledger)
    if init_event is None:
        raise EngagementError("engagement.initialized event missing (fail-closed)")
    engagement = dict(init_event["engagement"])

    result = scope_mod.match_discovered_host(
        engagement, host, discovered_count=len(state["assets"]))
    if result.allowed:
        _append(campaign_dir, ledger, event="scope.discovered", host=host, allowed=True,
                      reason_code=result.reason_code, reason_detail=result.reason_detail,
                      asset_ref=f"assets/{host}", objective_key=_objective_key_for_host(
                          engagement, host),
                      ts=ts)
        state["assets"][host] = {
            "host": host,
            "status": "discovered",
            "objective_key": _objective_key_for_host(engagement, host),
            "credentials": [],
            "sessions": [],
        }
        _write_snapshot(campaign_dir, state)
    else:
        _append(campaign_dir, ledger, event="scope.denied", host=host, allowed=False,
                      reason_code=result.reason_code, reason_detail=result.reason_detail,
                      ts=ts)
    return result


def _find_initialized(ledger):
    for record in ledger.records:
        if record.get("event") == "engagement.initialized":
            return record
    return None


def update_host_status(campaign_dir, ledger, *, host: str, status: str,
                       reason: str = "", ts: str = "") -> Dict[str, Any]:
    """主机任务状态机迁移（封闭五态 + 合法迁移表；非法迁移/未知主机 fail-closed）。"""
    if status not in HOST_STATUSES:
        raise EngagementError(f"illegal host status: {status!r}")
    state = _read_snapshot(campaign_dir)
    if state is None or host not in state["assets"]:
        raise EngagementError(f"unknown host: {host!r}")
    current = state["assets"][host]["status"]
    if status not in _HOST_TRANSITIONS[current]:
        raise EngagementError(
            f"illegal transition: {current!r} -> {status!r}")
    _append(campaign_dir, ledger, event="host.status_changed", host=host, from_status=current,
                  to_status=status, reason=reason, ts=ts)
    state["assets"][host]["status"] = status
    _write_snapshot(campaign_dir, state)
    return {"host": host, "status": status}


def record_credential_reference(campaign_dir, ledger, *, host: str, kind: str,
                                ref: str, ts: str = "") -> Dict[str, Any]:
    """凭据引用入图（§3.1：只存 env_var/secret_ref 引用；明文/空引用拒收 fail-closed）。"""
    if kind not in _CREDENTIAL_KINDS:
        raise EngagementError(f"illegal credential kind: {kind!r}")
    if not isinstance(ref, str) or not ref.strip():
        raise EngagementError("credential reference must be a non-empty reference "
                              "(plaintext rejected, fail-closed)")
    if "\n" in ref or len(ref) > 256:
        raise EngagementError("credential reference malformed (fail-closed)")
    state = _read_snapshot(campaign_dir)
    if state is None or host not in state["assets"]:
        raise EngagementError(f"unknown host: {host!r}")
    credential_ref = f"{kind}:{ref}"
    _append(campaign_dir, ledger, event="credential.recorded", host=host,
                  credential_ref=credential_ref, ts=ts)
    if credential_ref not in state["assets"][host]["credentials"]:
        state["assets"][host]["credentials"].append(credential_ref)
    _write_snapshot(campaign_dir, state)
    return {"host": host, "credential_ref": credential_ref}


def record_session(campaign_dir, ledger, *, host: str, session_id: str, kind: str,
                   ts: str = "") -> Dict[str, Any]:
    """会话入图（§五 5.2「凭据/会话入图」；仅引用标识，凭据值零落账）。"""
    if kind not in _SESSION_KINDS:
        raise EngagementError(f"illegal session kind: {kind!r}")
    if not isinstance(session_id, str) or not session_id.strip() or len(session_id) > 128:
        raise EngagementError("session_id must be a non-empty reference (fail-closed)")
    state = _read_snapshot(campaign_dir)
    if state is None or host not in state["assets"]:
        raise EngagementError(f"unknown host: {host!r}")
    _append(campaign_dir, ledger, event="session.recorded", host=host, session_id=session_id,
                  session_kind=kind, ts=ts)
    if session_id not in state["assets"][host]["sessions"]:
        state["assets"][host]["sessions"].append(session_id)
    _write_snapshot(campaign_dir, state)
    return {"host": host, "session_id": session_id}


def rebuild_state(ledger) -> Dict[str, Any]:
    """资产图 = append-only 事件链的确定性派生快照（done_when ① 图结构可重建）。"""
    snapshot: Dict[str, Any] | None = None
    for record in ledger.records:
        event = record.get("event")
        if event == "engagement.initialized":
            snapshot = {
                "schema_version": ENGAGEMENT_SCHEMA_VERSION,
                "envelope_id": record["envelope_id"],
                "profile_id": record["profile_id"],
                "profile_sha256": record["profile_sha256"],
                "allowed_ranges_hash": record["allowed_ranges_hash"],
                "max_hosts": record["max_hosts"],
                "assets": {},
            }
        elif event == "scope.discovered" and snapshot is not None:
            host = record["host"]
            snapshot["assets"][host] = {
                "host": host,
                "status": "discovered",
                "objective_key": record.get("objective_key", "generic"),
                "credentials": [],
                "sessions": [],
            }
        elif event == "scope.denied":
            pass  # 拒绝零资产登记（fail-closed 审计留账）
        elif event == "host.status_changed" and snapshot is not None:
            host = record["host"]
            if host in snapshot["assets"]:
                snapshot["assets"][host]["status"] = record["to_status"]
        elif event == "credential.recorded" and snapshot is not None:
            host = record["host"]
            if host in snapshot["assets"] \
                    and record["credential_ref"] not in snapshot["assets"][host]["credentials"]:
                snapshot["assets"][host]["credentials"].append(record["credential_ref"])
        elif event == "session.recorded" and snapshot is not None:
            host = record["host"]
            if host in snapshot["assets"] \
                    and record["session_id"] not in snapshot["assets"][host]["sessions"]:
                snapshot["assets"][host]["sessions"].append(record["session_id"])
    if snapshot is None:
        raise EngagementError("no engagement.initialized event on ledger (rebuild fail-closed)")
    return snapshot


def _snapshot_path(campaign_dir) -> pathlib.Path:
    return pathlib.Path(campaign_dir) / _ENGAGEMENT_STATE_FILE


def _write_snapshot(campaign_dir, snapshot: Dict[str, Any]) -> None:
    path = _snapshot_path(campaign_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(snapshot, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
                    encoding="utf-8")


def _read_snapshot(campaign_dir) -> Dict[str, Any] | None:
    path = _snapshot_path(campaign_dir)
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))
