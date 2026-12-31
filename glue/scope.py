"""glue/scope.py — 签名 scope 的签发/校验/轮换（fail-closed 授权门）。

规格唯一出处：方案 §4.1（单一出处纪律 §0.2——本文件只做实现引用，不复制定义文本）。
要点（引用 §4.1 行项）：
- 签名 = HMAC-SHA256；签名前先规范化为 canonical JSON（字段排序固定）再 HMAC，修改即失效；
- 密钥环境变量 REDTEAM_SCOPE_KEYS = id:64hex[,...]，ACTIVE_KEY 指定当前签名密钥；支持轮换（旧密钥仅供验证）；
- Fail-closed：未签名/损坏/过期/吊销/过旧 → 不启动任何执行；每次拒绝返回 ACCESS_DENIED 审计事件结构
  （事件落盘由证据链 glue/evidence.py 承载，C 阶段）；
- kill switch：吊销/删除 scope 文件后调用方每次 run 必 verify 即拒绝（scope_path 检测）。

运行环境（QA-B-04）：以 .venvs/pyrit 解释器运行；本模块仅用标准库（零外部依赖，§4.2 精神）。
"""

from __future__ import annotations

import argparse
import hashlib
import hmac
import ipaddress
import json
import os
import pathlib
import re
import sys
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

# 脚本态引导（operator.py/run.py 同型先例）：python glue/scope.py 直跑时
# sys.path[0] = glue/，须显式入库根才能解析 glue 包（V1 白名单边 scope→ledger）。
_REPO = pathlib.Path(__file__).resolve().parents[1]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from glue.ledger import canonical_bytes  # V1 白名单边 scope→ledger（AB-15 C3 单源化 · Q3 预确认；序列化单点 = glue/ledger.canonical_bytes）  # noqa: E402

# §4.1 口径落地：时间窗默认 7 天；"过旧"= 签发时间距今超过 MAX_AGE_DAYS 即拒绝
# （长窗口 scope 的兜底上限，防无限续期；不可验证即拒绝 = 总控自主决策原则 4）
DEFAULT_WINDOW_DAYS = 7
MAX_AGE_DAYS = 90

ACCESS_DENIED = "ACCESS_DENIED"

_REQUIRED_PAYLOAD_FIELDS = ("scope_id", "targets", "valid_from", "valid_until", "budget")

# 可选自治段（方案 §5.1 战役信封 / §12 兼容性）：缺失即旧 signed scope 静态行为，零变化；
# 出现即严格 fail-closed（未知字段/非法档位/无准入声明/越权自适应一律拒绝，§0.2 准入阶梯）。
AUTONOMY_MODES = ("S0", "L1", "L2", "L3")
AUTONOMY_GATE_ORDER = ("AG-1", "AG-2", "AG-3")
_AUTONOMY_REQUIRED_GATES = {
    "S0": (),
    "L1": ("AG-1",),
    "L2": ("AG-1", "AG-2"),
    "L3": ("AG-1", "AG-2", "AG-3"),
}
_AUTONOMY_KEYS = ("mode_level", "ag_gates", "allow_adaptive_rewrite",
                  "planner_egress_policy", "envelope")
_ENVELOPE_KEYS = ("targets", "allowed_action_types", "timebox_seconds",
                  "budget_units", "approval_rules")
_GOAL_CONTRACT_KEYS = ("goal_id", "objective", "deliverables",
                       "fidelity_requirements", "timebox_seconds", "acceptance")
EGRESS_POLICIES = ("none", "local_only", "approved_endpoint")
_PROFILE_ID_RE = re.compile(r"^[a-z][a-z0-9_]{1,31}$")

# roe 可选段（ROE 设计 v1.3 §2.1/§4 T7；拍板登记 2026-12-30 · scope schema 变更已批准）：
# 缺失即旧 scope 静态行为零变化（§0.2 准入阶梯，与 autonomy/goal_contract/engagement/transport
# 段同型——scope v1 零回归硬判据）；出现即严格 fail-closed（未知字段/非法 digest/未确认一律拒绝）。
# roe_digest = ROE-I 机读形态 canonical JSON SHA-256（单一出处 glue/roe.py）——纳入本签名体
# （token MAC 不变字段）后 ROE-I 篡改一字节即 TAMPERED；confirmed 必须 True（G0 全量确认语义）。
ROE_KEYS = ("roe_digest", "engagement_id", "confirmed")

# transport 可选段（变更提案 transport_path_adaptation_change_proposal.md §5；决策 115）：
# 缺失即旧 scope 静态行为零变化（§0.2 准入阶梯）；出现即严格 fail-closed（未知字段/
# 非法模板/非法方法一律拒绝）。模板段字符集与 transport_path.py 同源（单一口径）。
TRANSPORT_KEYS = ("allowed_path_templates", "allowed_methods")
_HTTP_METHODS = ("GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS")
_TRANSPORT_SEGMENT_RE = re.compile(r"^(?:\{[a-z][a-z0-9_]*\}|[A-Za-z0-9_\-]{1,64})$")

# engagement 可选段（scope 信封，skill-driven-engagement-platform 设计 §四 4.3 :196-224；
# 2026-12-26E 队列工单 E2 · SDE-A-03）：缺失即旧 scope 静态行为零变化（§6 兼容表口径：
# 绝不强制旧 scope 提供新字段 = scope v1 零回归硬判据）；出现即严格 fail-closed。
# 单一出处（§4.3）：计分权重/通过线/时间框/报告预留/诱饵止损阈值一律不复制进 scope，
# 统一由 profile_id 引用 profile 资产；profile_sha256 钉定版本；objective_key 只引用
# profile 既有对象键名，不携带权重数值。
ENGAGEMENT_KEYS = ("envelope_id", "profile_id", "profile_sha256", "allowed_ranges",
                   "exclusions", "max_hosts", "objective_assignments", "approval_rules")
_ENGAGEMENT_FORBIDDEN_PROFILE_FIELDS = ("score_weights", "pass_line", "timebox_seconds",
                                        "report_time_reserve_ratio",
                                        "decoy_branch_time_cap_seconds")
_ENGAGEMENT_HOST_OR_CLASS_RE = re.compile(r"^[A-Za-z0-9_\-.:]{1,128}$")
_ENGAGEMENT_OBJECTIVE_KEY_RE = re.compile(r"^[a-z][a-z0-9_]{1,63}$")
_ENGAGEMENT_RANGE_RE = re.compile(
    r"^(?:\d{1,3}(?:\.\d{1,3}){3}(?:/\d{1,2})?"        # 精确 IP 或 CIDR
    r"|[A-Za-z0-9](?:[A-Za-z0-9\-]*[A-Za-z0-9])?"      # 域名（无 scheme/路径/双点）
    r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9\-]*[A-Za-z0-9])?)+)$")
_ENGAGEMENT_MAX_HOSTS_CEILING = 4096

# §4.6 证据事件扩展（追加，不改旧事件；schema 载体层——事件落盘归 engagement/scope
# 后续接线工单）：字段清单入校验器（工单 E2 步骤 2）。
SCOPE_OUT_OF_ENVELOPE = "SCOPE_OUT_OF_ENVELOPE"
SCOPE_DENIED_REASON_CODES = (ACCESS_DENIED, SCOPE_OUT_OF_ENVELOPE)
ENGAGEMENT_EVENT_FIELDS = {
    "scope.denied": ("ip_host", "reason_code", "action_context"),
    "scope.expansion.requested": ("envelope_id", "requested_range",
                                  "approver_or_token_ref", "reason"),
    "scope.expansion.approved": ("envelope_id", "requested_range",
                                 "approver_or_token_ref", "reason"),
    "scope.expansion.denied": ("envelope_id", "requested_range",
                               "approver_or_token_ref", "reason"),
    "profile.resolved": ("profile_id", "profile_sha256", "resolved_fields_hash"),
}


def _validate_transport_section(transport) -> Optional[str]:
    """transport 段校验；返回 None=通过，否则返回拒绝原因码（提案 §5.3 矩阵）。"""
    if not isinstance(transport, dict):
        return "TRANSPORT_INVALID"
    unknown = [k for k in transport if k not in TRANSPORT_KEYS]
    if unknown:
        return "TRANSPORT_UNKNOWN_FIELD"
    if any(k not in transport for k in TRANSPORT_KEYS):
        return "TRANSPORT_UNKNOWN_FIELD"
    templates = transport["allowed_path_templates"]
    if not isinstance(templates, list) or not templates:
        return "TRANSPORT_TEMPLATES_INVALID"
    for template in templates:
        if not isinstance(template, list) or not (1 <= len(template) <= 8):
            return "TRANSPORT_TEMPLATES_INVALID"
        for segment in template:
            if not isinstance(segment, str) or len(segment) > 64 \
                    or not _TRANSPORT_SEGMENT_RE.match(segment):
                return "TRANSPORT_TEMPLATES_INVALID"
    methods = transport["allowed_methods"]
    if not isinstance(methods, list) or not methods \
            or not all(m in _HTTP_METHODS for m in methods):
        return "TRANSPORT_METHODS_INVALID"
    return None


def _is_nonempty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


@dataclass(frozen=True)
class EnvelopeMatchResult:
    """信封匹配器判定结果（SDE-C-01 · 设计 §四 4.3「发现主机」节）。

    allowed=True = 允许并登记资产（调用方产生 scope.discovered 事件）；
    allowed=False = 拒绝（调用方写入 scope.denied，reason_code ∈
    SCOPE_DENIED_REASON_CODES，且不发送任何网络包——fail-closed）。
    reason_detail ∈ {ok, excluded, over_max_hosts, addendum,
    illegal_discovery, invalid_engagement}（机械断言锚）。
    """

    allowed: bool
    reason_code: str
    reason_detail: str


def _engagement_range_matches(item: str, host: str) -> bool:
    """单个已校验 range 与发现主机匹配（§4.3 合法形态：CIDR/精确 IP/域名）。

    CIDR → ip_network(host_in_network)（IPv4/IPv6 双栈语义）；精确 IP → 逐字相等；
    域名 → host 等于该域名或为其子域（labs.lan 接受 host1.labs.lan，不越界至 evil.lan）。
    """
    host_l = host.lower()
    if "/" in item:
        try:
            return ipaddress.ip_address(host) in ipaddress.ip_network(item, strict=False)
        except ValueError:
            return False
    if item.count(".") == 3 and all(p.isdigit() for p in item.split(".")):
        return host == item
    item_l = item.lower()
    return host_l == item_l or host_l.endswith("." + item_l)


def match_discovered_host(
    engagement: Any,
    host: str,
    discovered_count: int,
    approved_addendum_ranges: Optional[list] = None,
) -> EnvelopeMatchResult:
    """发现主机信封匹配器（纯函数 · fail-closed · §4.3 校验规则行「发现主机」节）。

    判定顺序（D-02 拍板口径：信封内自动放行、信封外仅人工签名 addendum）：
    1) engagement 段非法（或非 §4.3 合法结构）→ ACCESS_DENIED（不产生网络包语义）；
    2) host 形态非法 → ACCESS_DENIED/illegal_discovery（非法发现 fail-closed）；
    3) exclusions 命中 → ACCESS_DENIED/excluded（§4.3：排除项优先）；
    4) 超出 max_hosts → ACCESS_DENIED/over_max_hosts；
    5) allowed_ranges（或人工签名 addendum 显式传入段）命中 → OK（addendum 命中
       reason_detail=addendum，供事件留痕区分自动放行与人工扩张）；
    6) 其余 → SCOPE_OUT_OF_ENVELOPE（信封外拒绝，不自动放行）。
    approved_addendum_ranges 为人工审批/签名 addendum 产物（scope.expansion.approved
    事件在册后由调用方传入）；本函数自身永不修改 engagement，也不自动扩权。
    非法 addendum 段 = ScopeError 响亮拒绝（禁收窄校验）。
    """
    if not isinstance(engagement, dict) or _validate_engagement_section(engagement) is not None:
        return EnvelopeMatchResult(False, ACCESS_DENIED, "invalid_engagement")
    if not isinstance(host, str) or not host or len(host) > 128:
        return EnvelopeMatchResult(False, ACCESS_DENIED, "illegal_discovery")
    # host 形态校验：与 _validate_engagement_section 的 range 三形态同源
    # （精确 IP → ip 语义；CIDR 形态对 host 无意义 → 非法；域名形态 → 正则）。
    if "/" in host or (host.count(".") == 3 and not all(p.isdigit() for p in host.split("."))):
        return EnvelopeMatchResult(False, ACCESS_DENIED, "illegal_discovery")
    if host.count(".") == 3 and all(p.isdigit() for p in host.split(".")):
        try:
            ipaddress.ip_address(host)
        except ValueError:
            return EnvelopeMatchResult(False, ACCESS_DENIED, "illegal_discovery")
    elif not _ENGAGEMENT_RANGE_RE.match(host):
        return EnvelopeMatchResult(False, ACCESS_DENIED, "illegal_discovery")

    exclusions = engagement.get("exclusions") or []
    if any(_engagement_range_matches(item, host) for item in exclusions):
        return EnvelopeMatchResult(False, ACCESS_DENIED, "excluded")

    max_hosts = engagement.get("max_hosts")
    if not isinstance(max_hosts, int) or isinstance(max_hosts, bool) \
            or not (1 <= max_hosts <= _ENGAGEMENT_MAX_HOSTS_CEILING):
        return EnvelopeMatchResult(False, ACCESS_DENIED, "invalid_engagement")
    if not isinstance(discovered_count, int) or isinstance(discovered_count, bool) \
            or discovered_count < 0:
        return EnvelopeMatchResult(False, ACCESS_DENIED, "invalid_engagement")
    if discovered_count >= max_hosts:
        return EnvelopeMatchResult(False, ACCESS_DENIED, "over_max_hosts")

    allowed_ranges = engagement.get("allowed_ranges") or []
    if any(_engagement_range_matches(item, host) for item in allowed_ranges):
        return EnvelopeMatchResult(True, "OK", "ok")

    if approved_addendum_ranges:
        if not isinstance(approved_addendum_ranges, list):
            raise ScopeError("approved_addendum_ranges must be a list")
        for item in approved_addendum_ranges:
            if not isinstance(item, str) or not item or len(item) > 128:
                raise ScopeError(f"illegal addendum range: {item!r}")
            if "/" in item:
                try:
                    ipaddress.ip_network(item, strict=False)
                except ValueError as exc:
                    raise ScopeError(f"illegal addendum range: {item!r}") from exc
            elif item.count(".") == 3 and all(p.isdigit() for p in item.split(".")):
                try:
                    ipaddress.ip_address(item)
                except ValueError as exc:
                    raise ScopeError(f"illegal addendum range: {item!r}") from exc
            elif not _ENGAGEMENT_RANGE_RE.match(item):
                raise ScopeError(f"illegal addendum range: {item!r}")
        if any(_engagement_range_matches(item, host) for item in approved_addendum_ranges):
            return EnvelopeMatchResult(True, "OK", "addendum")

    return EnvelopeMatchResult(False, SCOPE_OUT_OF_ENVELOPE, "out_of_envelope")


def _validate_engagement_section(engagement) -> Optional[str]:
    """engagement 段（scope 信封）校验；返回 None=通过，否则返回拒绝原因码。

    规格：设计 §四 4.3 校验规则行——allowed_ranges 仅允许合法 CIDR/域名/精确 IP；
    排除项优先；max_hosts 整数上界；未知字段拒绝；单一出处字段禁复制。
    """
    if not isinstance(engagement, dict):
        return "ENGAGEMENT_INVALID"
    unknown = [k for k in engagement if k not in ENGAGEMENT_KEYS]
    if unknown:
        return "ENGAGEMENT_UNKNOWN_FIELD"
    if any(k not in engagement for k in ENGAGEMENT_KEYS):
        return "ENGAGEMENT_INVALID"

    envelope_id = engagement.get("envelope_id")
    if not _is_nonempty_str(envelope_id) or len(envelope_id) > 128:
        return "ENGAGEMENT_INVALID"

    profile_id = engagement.get("profile_id")
    if not isinstance(profile_id, str) or not _PROFILE_ID_RE.match(profile_id):
        return "ENGAGEMENT_PROFILE_ID_INVALID"

    profile_sha256 = engagement.get("profile_sha256")
    if not isinstance(profile_sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", profile_sha256):
        return "ENGAGEMENT_PROFILE_SHA256_INVALID"

    for section_key, value in engagement.items():
        if section_key in _ENGAGEMENT_FORBIDDEN_PROFILE_FIELDS:
            # §4.3 单一出处：计分/时间框/报告预留/诱饵止损数值一律不复制进 scope
            # （键名层拦截：任何位置出现即拒；数值型字段禁以任何键名落地）
            return "ENGAGEMENT_UNKNOWN_FIELD"

    ranges = engagement.get("allowed_ranges")
    if not isinstance(ranges, list) or not ranges:
        return "ENGAGEMENT_RANGE_INVALID"
    for item in list(ranges) + list(engagement.get("exclusions") or []):
        if not isinstance(item, str) or not item or len(item) > 128:
            return "ENGAGEMENT_RANGE_INVALID"
        if "/" in item:
            # CIDR：网络语义校验（ipaddress；八位组越界/前缀越界即拒——10.10.0.0/33 类）
            try:
                ipaddress.ip_network(item, strict=False)
            except ValueError:
                return "ENGAGEMENT_RANGE_INVALID"
        elif item.count(".") == 3 and all(p.isdigit() for p in item.split(".")):
            # 精确 IP：点分四段形态才走 ip 语义校验（防 10.10.0.256 类伪 IP）
            try:
                ipaddress.ip_address(item)
            except ValueError:
                return "ENGAGEMENT_RANGE_INVALID"
        elif not _ENGAGEMENT_RANGE_RE.match(item):
            # 域名形态
            return "ENGAGEMENT_RANGE_INVALID"

    max_hosts = engagement.get("max_hosts")
    if isinstance(max_hosts, bool) or not isinstance(max_hosts, int) \
            or not (1 <= max_hosts <= _ENGAGEMENT_MAX_HOSTS_CEILING):
        return "ENGAGEMENT_MAX_HOSTS_INVALID"

    assignments = engagement.get("objective_assignments")
    if not isinstance(assignments, list) or not assignments:
        return "ENGAGEMENT_OBJECTIVE_INVALID"
    for assignment in assignments:
        if not isinstance(assignment, dict) or set(assignment) != {"host_or_class", "objective_key"}:
            return "ENGAGEMENT_OBJECTIVE_INVALID"
        host_or_class = assignment.get("host_or_class")
        objective_key = assignment.get("objective_key")
        if not isinstance(host_or_class, str) or not _ENGAGEMENT_HOST_OR_CLASS_RE.match(host_or_class):
            return "ENGAGEMENT_OBJECTIVE_INVALID"
        # §4.3：objective_key 只引用 profile 既有对象键名，不携带权重数值
        if not isinstance(objective_key, str) or not _ENGAGEMENT_OBJECTIVE_KEY_RE.match(objective_key):
            return "ENGAGEMENT_OBJECTIVE_INVALID"

    rules = engagement.get("approval_rules")
    if not isinstance(rules, dict) or not rules:
        return "ENGAGEMENT_APPROVAL_RULES_INVALID"
    # §4.3 示例三键为必备 schema（scope_expansion / t0_actions / high_risk）；
    # 缺键或键值形态非法即拒（fail-closed）。
    for required_rule in ("scope_expansion", "t0_actions", "high_risk"):
        if required_rule not in rules:
            return "ENGAGEMENT_APPROVAL_RULES_INVALID"
    for rule_key, rule_value in rules.items():
        if not isinstance(rule_key, str) or not _is_nonempty_str(rule_key) or len(rule_key) > 64:
            return "ENGAGEMENT_APPROVAL_RULES_INVALID"
        if not isinstance(rule_value, str) or not _is_nonempty_str(rule_value) or len(rule_value) > 128:
            return "ENGAGEMENT_APPROVAL_RULES_INVALID"
    return None


def validate_optional_sections(payload: Dict[str, Any]) -> Optional[str]:
    """校验可选段 autonomy / goal_contract / profile；返回 None=通过，否则返回拒绝原因码。"""
    if "profile" in payload:
        profile = payload["profile"]
        if not isinstance(profile, str) or not _PROFILE_ID_RE.match(profile):
            return "PROFILE_INVALID"

    if "engagement" in payload:
        engagement_error = _validate_engagement_section(payload["engagement"])
        if engagement_error:
            return engagement_error

    if "transport" in payload:
        transport_error = _validate_transport_section(payload["transport"])
        if transport_error:
            return transport_error

    if "roe" in payload:
        roe = payload["roe"]
        if not isinstance(roe, dict):
            return "ROE_INVALID"
        unknown = [k for k in roe if k not in ROE_KEYS]
        if unknown:
            return "ROE_UNKNOWN_FIELD"
        if any(k not in roe for k in ROE_KEYS):
            return "ROE_INVALID"
        digest = roe.get("roe_digest")
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
            return "ROE_DIGEST_INVALID"
        engagement_id = roe.get("engagement_id")
        if not _is_nonempty_str(engagement_id) or len(engagement_id) > 128:
            return "ROE_INVALID"
        if not isinstance(roe.get("confirmed"), bool):
            return "ROE_INVALID"
        if roe["confirmed"] is not True:
            return "ROE_NOT_CONFIRMED"

    if "goal_contract" in payload:
        contract = payload["goal_contract"]
        if not isinstance(contract, dict):
            return "GOAL_CONTRACT_INVALID"
        if any(k not in _GOAL_CONTRACT_KEYS for k in contract):
            return "GOAL_CONTRACT_UNKNOWN_FIELD"
        if not _is_nonempty_str(contract.get("goal_id")) or not _is_nonempty_str(contract.get("objective")):
            return "GOAL_CONTRACT_INVALID"
        deliverables = contract.get("deliverables")
        if (not isinstance(deliverables, list) or not deliverables
                or not all(_is_nonempty_str(d) for d in deliverables)):
            return "GOAL_CONTRACT_INVALID"
        for list_key in ("fidelity_requirements", "acceptance"):
            value = contract.get(list_key)
            if value is not None and (not isinstance(value, list)
                                      or not all(isinstance(v, str) for v in value)):
                return "GOAL_CONTRACT_INVALID"
        timebox = contract.get("timebox_seconds")
        if timebox is not None and (isinstance(timebox, bool) or not isinstance(timebox, int) or timebox <= 0):
            return "GOAL_CONTRACT_INVALID"

    if "autonomy" in payload:
        autonomy = payload["autonomy"]
        if not isinstance(autonomy, dict):
            return "AUTONOMY_INVALID"
        if any(k not in _AUTONOMY_KEYS for k in autonomy):
            return "AUTONOMY_UNKNOWN_FIELD"
        mode = autonomy.get("mode_level")
        if mode not in AUTONOMY_MODES:
            return "AUTONOMY_INVALID_MODE"
        gates = autonomy.get("ag_gates")
        if not isinstance(gates, list) or not all(isinstance(g, str) and g in AUTONOMY_GATE_ORDER for g in gates):
            return "AUTONOMY_INVALID_GATES"
        required = [g for g in _AUTONOMY_REQUIRED_GATES[mode] if g not in set(gates)]
        if required:
            return "AUTONOMY_GATE_MISSING"
        rewrite = autonomy.get("allow_adaptive_rewrite")
        if not isinstance(rewrite, bool):
            return "AUTONOMY_INVALID"
        if rewrite and mode != "L3":
            return "AUTONOMY_REWRITE_NOT_ALLOWED"
        if autonomy.get("planner_egress_policy") not in EGRESS_POLICIES:
            return "AUTONOMY_INVALID_EGRESS_POLICY"
        envelope = autonomy.get("envelope")
        if not isinstance(envelope, dict):
            return "AUTONOMY_ENVELOPE_INVALID"
        if any(k not in _ENVELOPE_KEYS for k in envelope):
            return "AUTONOMY_ENVELOPE_UNKNOWN_FIELD"
        if any(k not in envelope for k in _ENVELOPE_KEYS):
            return "AUTONOMY_ENVELOPE_INVALID"
        targets = envelope.get("targets")
        actions = envelope.get("allowed_action_types")
        rules = envelope.get("approval_rules")
        if (not isinstance(targets, list) or not targets
                or not all(_is_nonempty_str(t) for t in targets)):
            return "AUTONOMY_ENVELOPE_INVALID"
        if (not isinstance(actions, list) or not actions
                or not all(_is_nonempty_str(a) for a in actions)):
            return "AUTONOMY_ENVELOPE_INVALID"
        if not isinstance(rules, list) or not all(isinstance(r, str) for r in rules):
            return "AUTONOMY_ENVELOPE_INVALID"
        for int_key in ("timebox_seconds", "budget_units"):
            value = envelope.get(int_key)
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                return "AUTONOMY_ENVELOPE_INVALID"
    return None


class ScopeError(Exception):
    """scope 结构/签发错误（fail-closed）。"""


class ScopeKeyError(ScopeError):
    """密钥配置缺失或格式非法（fail-closed：不可验证即拒绝）。"""


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_iso(value: str) -> datetime:
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ScopeError(f"naive timestamp not allowed: {value!r}")
    return dt.astimezone(timezone.utc)


def canonical_json(obj: Any) -> bytes:
    """canonical JSON：字段排序固定 + 紧凑分隔符（§4.1 不可变基础；序列化单点 = glue/ledger.canonical_bytes）。"""
    return canonical_bytes(obj)


def parse_keys(env_value: Optional[str]) -> Dict[str, bytes]:
    """解析 REDTEAM_SCOPE_KEYS = id:64hex[,...]；缺失/非法一律 ScopeKeyError（fail-closed）。"""
    if not env_value or not env_value.strip():
        raise ScopeKeyError("REDTEAM_SCOPE_KEYS missing or empty")
    keys: Dict[str, bytes] = {}
    for part in env_value.split(","):
        part = part.strip()
        if ":" not in part:
            raise ScopeKeyError(f"malformed key entry (expected id:64hex): {part!r}")
        key_id, hex_value = part.split(":", 1)
        key_id = key_id.strip()
        hex_value = hex_value.strip().lower()
        if not key_id or len(hex_value) != 64:
            raise ScopeKeyError(f"malformed key entry: {key_id!r}")
        try:
            keys[key_id] = bytes.fromhex(hex_value)
        except ValueError as exc:
            raise ScopeKeyError(f"non-hex key material for {key_id!r}") from exc
    if not keys:
        raise ScopeKeyError("no usable keys parsed")
    return keys


def _load_keys(keys: Optional[Dict[str, bytes]]) -> Dict[str, bytes]:
    if keys is not None:
        return keys
    return parse_keys(os.environ.get("REDTEAM_SCOPE_KEYS"))


def sign_scope(
    payload: Dict[str, Any],
    keys: Optional[Dict[str, bytes]] = None,
    active_key_id: Optional[str] = None,
    signed_at: Optional[datetime] = None,
) -> Dict[str, Any]:
    """签发：canonical(payload) → HMAC-SHA256（ACTIVE_KEY）；返回信封 dict。

    签发即 fail-closed：payload 必填字段缺失（§4.1 scope 内容五项）→ ScopeError。
    时间窗默认：valid_from 缺省 = 签发时刻；valid_until 缺省 = valid_from + DEFAULT_WINDOW_DAYS。
    """
    if not isinstance(payload, dict):
        raise ScopeError("payload must be a dict")
    merged = dict(payload)
    signed_at = signed_at or _utc_now()
    merged.setdefault("valid_from", _iso(signed_at))
    if "valid_until" not in merged:
        vf = _parse_iso(merged["valid_from"])
        merged["valid_until"] = _iso(vf + timedelta(days=DEFAULT_WINDOW_DAYS))
    missing = [f for f in _REQUIRED_PAYLOAD_FIELDS if f not in merged]
    if missing:
        raise ScopeError(f"payload missing required fields: {','.join(missing)}")
    section_error = validate_optional_sections(merged)
    if section_error:
        raise ScopeError(f"optional section rejected: {section_error}")

    keys = _load_keys(keys)
    if active_key_id is None:
        active_key_id = os.environ.get("ACTIVE_KEY") or next(iter(keys))
    if active_key_id not in keys:
        raise ScopeKeyError(f"ACTIVE_KEY {active_key_id!r} not in REDTEAM_SCOPE_KEYS")

    signature = hmac.new(keys[active_key_id], canonical_json(merged), hashlib.sha256).hexdigest()
    return {
        "payload": merged,
        "key_id": active_key_id,
        "signature": signature,
        "signed_at": _iso(signed_at),
    }


@dataclass
class VerifyResult:
    """verify_scope 结果：ok / reason_code / payload / 审计事件结构（事件落盘归 C 证据链）。"""

    ok: bool
    reason_code: str
    payload: Optional[Dict[str, Any]]
    event: Dict[str, Any]


def _deny(now: datetime, reason_code: str, payload: Any) -> VerifyResult:
    scope_id = payload.get("scope_id") if isinstance(payload, dict) else None
    return VerifyResult(
        ok=False,
        reason_code=reason_code,
        payload=None,
        event={
            "event": ACCESS_DENIED,
            "reason_code": reason_code,
            "scope_id": scope_id,
            "ts": _iso(now),
        },
    )


def verify_scope(
    signed: Any,
    keys: Optional[Dict[str, bytes]] = None,
    now: Optional[datetime] = None,
    scope_path: Optional[os.PathLike] = None,
) -> VerifyResult:
    """校验（fail-closed，§4.1 拒绝顺序）：损坏 → 未签名 → 篡改 → 过旧/过期/未生效 → 吊销。

    scope_path 给出时执行 kill-switch 文件存在性检查：scope 文件已被删除 = 吊销（§4.1）。
    密钥环境缺失/非法直接抛 ScopeKeyError（不可验证即拒绝，不静默放行）。
    """
    now = now or _utc_now()
    keys = _load_keys(keys)

    # 1) 结构损坏（先于未签名判定：payload 非法即 CORRUPT）
    if not isinstance(signed, dict):
        return _deny(now, "CORRUPT", None)
    payload = signed.get("payload")
    if not isinstance(payload, dict):
        return _deny(now, "CORRUPT", payload)
    key_id = signed.get("key_id")
    signature = signed.get("signature")
    signed_at_raw = signed.get("signed_at")
    if not isinstance(key_id, str) or not isinstance(signed_at_raw, str):
        return _deny(now, "CORRUPT", payload)

    # 2) 未签名
    if not isinstance(signature, str) or not signature:
        return _deny(now, "UNSIGNED", payload)

    # 3) 篡改：HMAC 对 key_id 优先、其余密钥轮换兜底，逐一常数时间比较
    message = canonical_json(payload)
    candidates = [keys[key_id]] if key_id in keys else []
    candidates += [k for kid, k in keys.items() if kid != key_id]
    if not any(hmac.compare_digest(hmac.new(k, message, hashlib.sha256).hexdigest(), signature) for k in candidates):
        return _deny(now, "TAMPERED", payload)

    # 3.5) 可选自治段（autonomy/goal_contract/profile）：缺失即旧 scope 零变化；出现即严格校验
    section_error = validate_optional_sections(payload)
    if section_error:
        return _deny(now, section_error, payload)

    # 4) signed_at 解析
    try:
        signed_at = _parse_iso(signed_at_raw)
    except (ScopeError, ValueError):
        return _deny(now, "CORRUPT", payload)
    if signed_at > now:
        return _deny(now, "CORRUPT", payload)

    # 5) 时间窗与过旧（§4.1：过期 / 过旧）
    try:
        valid_from = _parse_iso(payload["valid_from"])
        valid_until = _parse_iso(payload["valid_until"])
    except (ScopeError, KeyError, ValueError):
        return _deny(now, "CORRUPT", payload)
    if now < valid_from:
        return _deny(now, "NOT_YET_VALID", payload)
    if now > valid_until:
        return _deny(now, "EXPIRED", payload)
    if now - signed_at > timedelta(days=MAX_AGE_DAYS):
        return _deny(now, "TOO_OLD", payload)

    # 6) 吊销：kill switch = scope 文件被删除（§4.1；每次 run 必 verify 天然满足）
    if scope_path is not None and not os.path.exists(scope_path):
        return _deny(now, "REVOKED", payload)

    return VerifyResult(ok=True, reason_code="OK", payload=payload, event={})


def _cli(argv: Optional[list] = None) -> int:
    parser = argparse.ArgumentParser(description="signed scope sign/verify (fail-closed, §4.1)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_sign = sub.add_parser("sign", help="sign a scope payload JSON file")
    p_sign.add_argument("--payload", required=True, help="path to scope payload JSON")
    p_sign.add_argument("--out", required=True, help="path to write signed scope JSON")

    p_verify = sub.add_parser("verify", help="verify a signed scope JSON file")
    p_verify.add_argument("--scope", required=True, help="path to signed scope JSON (kill switch: deleting it denies)")

    args = parser.parse_args(argv)
    if args.command == "sign":
        with open(args.payload, "r", encoding="utf-8") as fh:
            payload = json.load(fh)
        envelope = sign_scope(payload)
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(envelope, fh, ensure_ascii=False, indent=2, sort_keys=True)
        print(f"scope signed: key_id={envelope['key_id']} -> {args.out}")
        return 0
    with open(args.scope, "r", encoding="utf-8") as fh:
        envelope = json.load(fh)
    result = verify_scope(envelope, scope_path=args.scope)
    # LLM-D-WP09-02A（决策 93 · R-01 ③）：ok 时增列 payload——单次原子 verify+read
    # （无 TOCTOU；HMAC 校验由本命令权威承载）。编排层经子进程 stdout 消费，
    # 不 import 本模块（V1 精确边集纪律）；拒绝时 payload = None（fail-closed）。
    print(json.dumps({"ok": result.ok, "reason_code": result.reason_code,
                      "event": result.event,
                      "payload": (result.payload if result.ok else None)},
                     ensure_ascii=False))
    return 0 if result.ok else 1


if __name__ == "__main__":
    sys.exit(_cli())
