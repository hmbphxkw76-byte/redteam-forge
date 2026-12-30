"""glue/roe.py — ROE-I → scope payload 派生器 + roe_digest 单一出处（ROE 设计 v1.3）。

规格唯一出处：`.planning/governance/roe-design-v0.1.md`（v1.3 评审定稿）§2.1（SSOT 与派生关系：
派生即校验 / 加载再校验 / 禁手改 / 全链自动）§2.2（roe 段绑定与注入闸）§4 T4（Governor 三闸映射）
§6（挂接点表）；本模块只做实现引用，不复制定义文本（§0.2 单一出处纪律）。
实施授权：拍板登记 2026-12-30 09:51（scope schema 变更——roe_digest + 派生器 + local.yaml 值段渲染
+ 注入闸 + 预飞 + 续跑语义，v1.0–v1.3 全部 glue 面 · 用户批准，不得重复询问）。

职责：
1. canonical_roe_digest——单源双形态 digest（canonical JSON SHA-256 · 自引用排除 t7.roe_digest）；
   技能层（roe_check.py）与执法层（run.py G1）统一复用本函数（单一出处纪律）；
2. derive_from_roe——ROE-I → scope payload 派生（派生即校验）：T1↔engagement 包络 /
   T2↔transport / T4↔budget 逐字段断言 + roe 段（roe_digest / engagement_id / confirmed）；
3. assert_scope_matches_roe——加载再校验（同一断言集）：run.py verify 时对已签 payload 与
   ROE-I 摘要重跑（防「ROE 改了、scope 未重新派生」漂移；roe_digest 比对天然捕获）；
4. derive_and_sign——确认后「派生 → 断言 → MAC 签名」零人工步骤链（§2.1 全链自动；
   签名动作为机械操作，确认留痕即其授权依据）。

运行环境：纯 stdlib（与 scope.py 同口径）；唯一 glue import 边 roe→scope
（注入闸/包络派生复用 match_discovered_host 与 engagement schema 校验——设计 §2.2 明文
「复用 match_discovered_host exclusions 优先语义」；V1 登记随本单同步，无反向边）。
"""

from __future__ import annotations

import copy
import hashlib
import json
import re
import sys
from typing import Any, Dict, List, Optional
from urllib.parse import urlsplit

from glue.scope import sign_scope  # noqa: E402  # V1 单向边 roe→scope（本单登记）

ROE_SECTION_KEYS = ("roe_digest", "engagement_id", "confirmed")
_HOST_TOKEN_RE = re.compile(r"^[A-Za-z0-9_\-.:]{1,128}$")


class RoeDerivationError(Exception):
    """ROE-I 派生/断言错误（fail-closed）；problems 为逐字段断言失败清单。"""

    def __init__(self, problems: List[str]):
        self.problems = list(problems)
        super().__init__("; ".join(self.problems))


def canonical_roe_digest(roe: Dict[str, Any]) -> str:
    """单源双形态 digest：以机读形态（dict → canonical JSON）为准的 SHA-256。

    canonical 口径（与 glue/scope.py canonical_json 同源）：sort_keys + ensure_ascii=False +
    紧凑分隔符；排除 t7.roe_digest 自身（自引用排除 · digest 计算不依赖签署值本身）。
    """
    payload = copy.deepcopy(roe)
    t7 = payload.get("t7")
    if isinstance(t7, dict):
        t7.pop("roe_digest", None)
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False,
                           separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def endpoint_host(endpoint: Any) -> Optional[str]:
    """从 T1 endpoint（URL / IP:端口 / 域名）提取包络 host token（非法返回 None）。"""
    if not isinstance(endpoint, str) or not endpoint.strip():
        return None
    text = endpoint.strip()
    if "://" in text:
        try:
            host = urlsplit(text).hostname
        except ValueError:
            return None
        return host
    # 无 scheme：裸 IP[:端口] / 域名
    token = text.split("/")[0]
    if ":" in token:
        token = token.rsplit(":", 1)[0]
    return token or None


def derive_envelope_fields(roe: Dict[str, Any]) -> Dict[str, Any]:
    """T1 目标资产登记 → engagement 包络字段（allowed_ranges / exclusions / max_hosts）。"""
    problems: List[str] = []
    t1 = roe.get("t1_assets")
    if not isinstance(t1, list) or not t1:
        raise RoeDerivationError(["T1 非空断言失败（engagement 前必填）"])
    ranges: List[str] = []
    for idx, asset in enumerate(t1):
        host = endpoint_host(asset.get("endpoint"))
        if not host or len(host) > 128 or not _HOST_TOKEN_RE.match(host):
            problems.append("T1[%d] endpoint 非法（无法派生包络 host）: %r"
                            % (idx, asset.get("endpoint")))
            continue
        if host not in ranges:
            ranges.append(host)
    if problems:
        raise RoeDerivationError(problems)
    exclusions = roe.get("exclusions")
    if exclusions is None:
        exclusions = []
    if not isinstance(exclusions, list) or not all(isinstance(x, str) for x in exclusions):
        raise RoeDerivationError(["exclusions 须为 list[str]（fail-closed）"])
    max_hosts = roe.get("max_hosts")
    if isinstance(max_hosts, bool) or not isinstance(max_hosts, int) or max_hosts < 1:
        raise RoeDerivationError(["max_hosts 须为正整数（fail-closed）"])
    return {"allowed_ranges": ranges, "exclusions": list(exclusions),
            "max_hosts": max_hosts}


def derive_transport_fields(roe: Dict[str, Any]) -> Dict[str, Any]:
    """T2 传输行 → scope transport 段（两闸语义不变 · 决策 115）。"""
    t2 = roe.get("t2_allowed")
    if not isinstance(t2, dict):
        raise RoeDerivationError(["T2 缺失（须为 dict）"])
    methods = t2.get("transport_methods")
    templates = t2.get("transport_path_templates")
    problems: List[str] = []
    if not isinstance(methods, list) or not methods \
            or not all(isinstance(m, str) for m in methods):
        problems.append("T2 transport_methods 缺失或非法")
    if not isinstance(templates, list) or not templates \
            or not all(isinstance(t, list) and t
                       and all(isinstance(seg, str) for seg in t)
                       for t in templates):
        problems.append("T2 transport_path_templates 缺失或非法（须为 segment 列表的列表）")
    if problems:
        raise RoeDerivationError(problems)
    return {"allowed_path_templates": [list(t) for t in templates],
            "allowed_methods": list(methods)}


def derive_budget_fields(roe: Dict[str, Any]) -> Dict[str, Any]:
    """T4 强度与预算 → scope budget 字段（Governor 三闸直接映射 · 设计 §6）。"""
    t4 = roe.get("t4")
    if not isinstance(t4, dict):
        raise RoeDerivationError(["T4 缺失（须为 dict）"])
    problems: List[str] = []
    mapping = (("total_runs", "max_requests"), ("timebox_seconds", "max_seconds"),
               ("budget_units", "budget_units"))
    budget: Dict[str, int] = {}
    for t4_key, gate in mapping:
        value = t4.get(t4_key)
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            problems.append("T4 预算字段非法（须为正整数）: %s=%r" % (t4_key, value))
        else:
            budget[gate] = value
    if problems:
        raise RoeDerivationError(problems)
    return budget


def derive_from_roe(roe: Dict[str, Any], context: Dict[str, Any],
                    confirmed: bool = True) -> Dict[str, Any]:
    """ROE-I → scope payload 派生（派生即校验 · fail-closed）。

    context 携带 engagement 段上下文字段（envelope_id / profile_id / profile_sha256 /
    objective_assignments / approval_rules——engagement schema 必备，非 ROE 派生面）与
    scope_id / targets / 有效窗（缺省由 sign_scope 补齐）。
    """
    if not isinstance(roe, dict) or not isinstance(context, dict):
        raise RoeDerivationError(["ROE-I 与 context 均须为 dict"])
    envelope = derive_envelope_fields(roe)
    transport = derive_transport_fields(roe)
    budget = derive_budget_fields(roe)
    engagement_id = roe.get("engagement_id")
    if not isinstance(engagement_id, str) or not engagement_id.strip():
        raise RoeDerivationError(["engagement_id 缺失（fail-closed）"])
    payload: Dict[str, Any] = {
        "scope_id": context.get("scope_id") or ("scope-" + engagement_id),
        "targets": list(context.get("targets")
                        or [a.get("target_ref") for a in roe.get("t1_assets", [])]),
        "budget": budget,
        "engagement": {
            "envelope_id": context.get("envelope_id") or engagement_id,
            "profile_id": context.get("profile_id"),
            "profile_sha256": context.get("profile_sha256"),
            "allowed_ranges": envelope["allowed_ranges"],
            "exclusions": envelope["exclusions"],
            "max_hosts": envelope["max_hosts"],
            "objective_assignments": context.get("objective_assignments"),
            "approval_rules": context.get("approval_rules"),
        },
        "transport": transport,
        "roe": {
            "roe_digest": canonical_roe_digest(roe),
            "engagement_id": engagement_id,
            "confirmed": bool(confirmed),
        },
    }
    problems = assert_scope_matches_roe(payload, roe)
    if problems:
        raise RoeDerivationError(problems)  # 派生即校验（自洽断言）
    return payload


def assert_scope_matches_roe(payload: Dict[str, Any], roe: Dict[str, Any]) -> List[str]:
    """加载再校验（同一断言集）：已签 payload 与 ROE-I 逐字段一致性 + roe_digest 重算比对。

    返回 problems 列表（空 = 一致）；由 run.py G1 在 verify 后调用（防漂移），亦由
    derive_from_roe 在派生时自检（派生即校验）。
    """
    problems: List[str] = []
    if not isinstance(payload, dict):
        return ["payload 须为 dict"]
    roe_section = payload.get("roe")
    if not isinstance(roe_section, dict):
        return ["payload 缺 roe 段（加载再校验前提）"]
    digest = canonical_roe_digest(roe)
    if roe_section.get("roe_digest") != digest:
        problems.append("roe_digest 漂移：scope 签名值与 ROE-I 重算值不一致"
                        "（ROE 改了、scope 未重新派生 · 禁手改纪律）")
    try:
        envelope = derive_envelope_fields(roe)
        transport = derive_transport_fields(roe)
        budget = derive_budget_fields(roe)
    except RoeDerivationError as exc:
        return problems + ["ROE-I 派生失败: %s" % "; ".join(exc.problems)]
    engagement = payload.get("engagement")
    if isinstance(engagement, dict):
        if engagement.get("allowed_ranges") != envelope["allowed_ranges"]:
            problems.append("包络 allowed_ranges 与 T1 派生不一致: %r != %r"
                            % (engagement.get("allowed_ranges"), envelope["allowed_ranges"]))
        if engagement.get("exclusions") != envelope["exclusions"]:
            problems.append("包络 exclusions 与 ROE-I 不一致: %r != %r"
                            % (engagement.get("exclusions"), envelope["exclusions"]))
        if engagement.get("max_hosts") != envelope["max_hosts"]:
            problems.append("包络 max_hosts 与 ROE-I 不一致: %r != %r"
                            % (engagement.get("max_hosts"), envelope["max_hosts"]))
    else:
        problems.append("payload 缺 engagement 段（加载再校验前提）")
    if payload.get("transport") != transport:
        problems.append("transport 段与 T2 派生不一致: %r != %r"
                        % (payload.get("transport"), transport))
    if payload.get("budget") != budget:
        problems.append("budget 与 T4 派生不一致: %r != %r"
                        % (payload.get("budget"), budget))
    if roe_section.get("engagement_id") != roe.get("engagement_id"):
        problems.append("roe.engagement_id 与 ROE-I 不一致")
    return problems


def derive_and_sign(roe: Dict[str, Any], context: Dict[str, Any],
                    keys: Optional[Dict[str, bytes]] = None,
                    active_key_id: Optional[str] = None,
                    confirmed: bool = True) -> Dict[str, Any]:
    """确认后「派生 → 断言 → MAC 签名」零人工步骤链（§2.1 全链自动）。

    confirmed=False 即未获全量确认 → fail-closed 拒派生（G0 唯一人工闸的前置语义）。
    """
    payload = derive_from_roe(roe, context, confirmed=confirmed)
    if not payload["roe"]["confirmed"]:
        raise RoeDerivationError(["未获全量确认（confirmed=False）——派生签名拒（fail-closed）"])
    return sign_scope(payload, keys=keys, active_key_id=active_key_id)


def _cli(argv: Optional[List[str]] = None) -> int:
    """派生器 CLI（governance 工具面 · 与 glue/scope.py sign/verify 同族，非引擎 CLI）。"""
    import argparse
    parser = argparse.ArgumentParser(
        description="ROE-I → scope payload 派生器（派生即校验 · fail-closed · 设计 §2.1）")
    parser.add_argument("--roe", required=True, help="ROE-I 机读 YAML 路径")
    parser.add_argument("--context", required=True, help="engagement 上下文 JSON 路径")
    parser.add_argument("--out", help="派生 payload 写出路径（缺省 stdout）")
    args = parser.parse_args(argv)
    try:
        import yaml  # 延迟导入（CLI 面才需要 PyYAML）
        roe = yaml.safe_load(open(args.roe, "r", encoding="utf-8").read())
        context = json.loads(open(args.context, "r", encoding="utf-8").read())
    except (OSError, ValueError) as exc:
        print(json.dumps({"ok": False, "problems": ["输入加载失败: %s" % exc]},
                         ensure_ascii=False))
        return 1
    try:
        payload = derive_from_roe(roe, context)
    except RoeDerivationError as exc:
        print(json.dumps({"ok": False, "problems": exc.problems}, ensure_ascii=False))
        return 1
    rendered = json.dumps({"ok": True, "payload": payload}, ensure_ascii=False,
                          indent=2, sort_keys=True)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(rendered)
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    sys.exit(_cli())
