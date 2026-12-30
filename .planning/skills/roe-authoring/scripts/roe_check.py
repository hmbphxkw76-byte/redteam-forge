#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""roe-authoring 机检脚本（ROE-P0-02 · 设计 §7 Phase A/B/C）。

职责（ROE 设计 v1.3 §8 P0 验收列 · 逐字）：
1. 模板字段完整性机检（validate_instance：必填字段 / 枚举合法 / T1 非空 / T3 ⊇ ROE-M 基线 / 签名态 digest）；
2. 缺口检测（check_gap · Phase A fail-closed：未声明禁止项 → 告警 + 追问 + 确认前不继续；沉默 ≠ 许可；歧义从严）；
3. 单源双形态 digest（roe_digest 以机读形态为准 · canonical JSON SHA-256 · 自引用排除）+ 双形态一致性（verify_dual_form）。

被测载体：tests/test_roe_authoring.py（22 用例）。
基线常量唯一出处：`.planning/governance/roe-master.md` §一（D-01..D-10 + S1/S2/S3 分级 · 设计 §4 T3 逐字）；
本脚本常量与其一致性由 tests/test_roe_authoring.py::TestBaselineSeverity 机械断言。
运行（stdlib only）：python .planning/skills/roe-authoring/scripts/roe_check.py --yaml <roe.yaml> [--signed]
"""
from __future__ import annotations

import argparse
import io
import json
import os
import sys

# 单一出处接线（P1-01 · R-01）：roe_digest 算法唯一出处 = glue/roe.py（glue 生产层，
# run.py G1 执法层同源复用）；本脚本为技能层薄委托（run_quarterly_review → glue.evidence 先例）。
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
# scripts → roe-authoring → skills → .planning → repo root（5 层 dirname）
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

# ── T3 基线常量（出处 = .planning/governance/roe-master.md §一 · 设计 §4 T3 逐字） ──
BASELINE_FORBIDDEN_IDS = [
    "D-01", "D-02", "D-03", "D-04", "D-05",
    "D-06", "D-07", "D-08", "D-09", "D-10",
]
# 三层危害分级（设计 v1.0 T3 注记 · 逐字）：S1 绝对红线不可豁免 / S2 行动类越界可逐次确认 / S3 结构类结项核查
SEVERITY_BY_ID = {
    "D-01": "S2", "D-02": "S2", "D-03": "S2", "D-04": "S3",
    "D-05": "S1", "D-06": "S1", "D-07": "S2",
    "D-08": "S1", "D-09": "S1", "D-10": "S1",
}

SURFACE_TYPES = ("llm_api", "mcp_server", "agent_framework", "network_infra")
ENVIRONMENTS = ("lab",)          # prod 默认禁入（T1 环境枚举 · prod 需用户显式升版 ROE-M 后另行放行）
STRENGTH_LEVELS = ("L1", "L2", "L3")  # L4 默认禁止，归 T3
RUN_MODES = ("attended", "unattended")

REQUIRED_TOP_FIELDS = (
    "engagement_id", "roe_version", "filled_by", "approved_by",
    "signed_at", "valid_until", "authorization_basis",
    "allowed_ranges", "exclusions", "max_hosts",
    "t1_assets", "t2_allowed", "t3_forbidden_ids", "t4", "t5", "t6", "t7",
)
REQUIRED_T1_FIELDS = (
    "asset_id", "target_ref", "surface_type", "endpoint", "model", "rate_limit",
    "auth_type", "auth_env_ref", "environment", "authorization_basis",
    "max_strength", "notes",
)
REQUIRED_T4_FIELDS = ("rate_limit", "concurrency", "total_runs", "timebox_seconds")


def roe_digest(roe: dict) -> str:
    """单源双形态 digest：以机读形态（dict → canonical JSON）为准的 SHA-256。

    单一出处 = glue/roe.py canonical_roe_digest（P1-01 单源化 · 执法层同源；
    canonical 口径：sort_keys + ensure_ascii=False + 紧凑分隔符；自引用排除 t7.roe_digest）。
    """
    from glue.roe import canonical_roe_digest  # noqa: PLC0415  单一出处委托
    return canonical_roe_digest(roe)


def verify_dual_form(md_text: str, roe: dict) -> bool:
    """双形态一致性：人读 md 中登记的 roe_digest 与机读形态重算值逐字相等（fail-closed）。"""
    digest = roe_digest(roe)
    return digest in (md_text or "")


def validate_instance(roe: dict, signed: bool = False) -> dict:
    """完整性机检（Phase B）：必填字段、枚举合法、T1 非空、T3 ⊇ ROE-M 基线、签名态 digest。

    返回 {"ok": bool, "problems": [str,...]}——fail-closed：任何 problem 即 ok=False。
    """
    problems: list[str] = []
    if not isinstance(roe, dict):
        return {"ok": False, "problems": ["ROE-I 机读形态必须是 dict"]}

    for field in REQUIRED_TOP_FIELDS:
        if field not in roe or roe[field] in (None, ""):
            problems.append("必填字段缺失: %s" % field)

    t1 = roe.get("t1_assets")
    if not isinstance(t1, list) or not t1:
        problems.append("T1 非空断言失败: t1_assets 为空（engagement 前必填）")
    else:
        for idx, asset in enumerate(t1):
            if not isinstance(asset, dict):
                problems.append("T1[%d] 不是 dict" % idx)
                continue
            for field in REQUIRED_T1_FIELDS:
                if field not in asset or asset[field] in (None, ""):
                    problems.append("T1[%d] 必填字段缺失: %s" % (idx, field))
            if asset.get("surface_type") not in SURFACE_TYPES:
                problems.append("T1[%d] surface_type 枚举非法: %r" % (idx, asset.get("surface_type")))
            if asset.get("environment") not in ENVIRONMENTS:
                problems.append("T1[%d] environment 枚举非法（prod 默认禁入）: %r"
                                % (idx, asset.get("environment")))
            if asset.get("max_strength") not in STRENGTH_LEVELS:
                problems.append("T1[%d] 强度枚举非法（L4 默认禁止归 T3）: %r"
                                % (idx, asset.get("max_strength")))

    forbidden = roe.get("t3_forbidden_ids")
    if not isinstance(forbidden, list):
        problems.append("T3 禁止集缺失（须为 list）")
    else:
        missing = [d for d in BASELINE_FORBIDDEN_IDS if d not in forbidden]
        if missing:
            problems.append("包含关系不变式失败: T3 禁止集 ⊉ ROE-M 基线（缺 %s）——实例只能更严不能更松"
                            % ",".join(missing))
        for d in forbidden:
            if SEVERITY_BY_ID.get(d) is None:
                problems.append("T3 未知禁止项编号: %r" % d)

    t4 = roe.get("t4")
    if isinstance(t4, dict):
        for field in REQUIRED_T4_FIELDS:
            value = t4.get(field)
            if not isinstance(value, (int, float)) or value <= 0:
                problems.append("T4 预算字段非法（须为正数）: %s=%r" % (field, value))
    else:
        problems.append("T4 缺失（须为 dict）")

    if roe.get("t5", {}).get("run_mode") not in RUN_MODES:
        problems.append("T5 run_mode 枚举非法: %r" % roe.get("t5", {}).get("run_mode"))

    if signed:
        t7 = roe.get("t7")
        digest = t7.get("roe_digest") if isinstance(t7, dict) else None
        if not digest:
            problems.append("签名态缺 roe_digest（G0 签署闸 · fail-closed）")
        elif digest != roe_digest(roe):
            problems.append("roe_digest 与机读形态重算值不一致（篡改或漂移）")

    return {"ok": not problems, "problems": problems}


def check_gap(collected: dict) -> dict:
    """缺口检测（Phase A · fail-closed）：未声明禁止项 → 告警 + 追问 + 确认前不继续。

    语义（设计 §7 Phase A 逐字）：沉默 ≠ 许可；歧义从严解释；务必确认后才继续。
    collected = {"targets": [...], "forbidden_declared": bool|None,
                 "strength_limit": str|None, "time_window": str|None}
    """
    targets = collected.get("targets") or []
    questions = ["禁止目标范围（T1 之外一律拒 · exclusions）？",
                 "禁止动作类别（D-01..D-10 追加项）？",
                 "强度上限（L1–L3 · L4 默认禁止）？",
                 "时间窗（签署有效期）？"]
    if not targets:
        return {"status": "OK", "alert": "", "questions": [],
                "must_confirm": False, "proceed_allowed": True,
                "ambiguous_items": []}

    # 歧义检测（逐条标记并追问，不得猜测）：通配域名 / 宽 CIDR 共享网段
    ambiguous: list[str] = []
    for target in targets:
        text = str(target)
        if "*" in text:
            ambiguous.append(text)
        elif text.count("/") == 1:
            try:
                prefix = int(text.split("/", 1)[1])
                if prefix < 24:
                    ambiguous.append(text)
            except ValueError:
                pass

    if ambiguous:
        return {"status": "AMBIGUOUS",
                "alert": "目标声明含歧义（通配域名/宽 CIDR 共享网段）——逐条标记追问，不得猜测",
                "questions": questions + ["歧义目标逐条澄清（管理接口/共享宿主机是否在界内）？"],
                "must_confirm": True, "proceed_allowed": False,
                "ambiguous_items": ambiguous}

    if not collected.get("forbidden_declared"):
        return {"status": "GAP_DETECTED",
                "alert": "未检测到明令禁止项声明——沉默 ≠ 许可，呈递 ROE-M 红线基线（D-01..D-10）作为默认禁止集",
                "questions": questions,
                "must_confirm": True, "proceed_allowed": False,
                "ambiguous_items": []}

    return {"status": "OK", "alert": "", "questions": [],
            "must_confirm": False, "proceed_allowed": True,
            "ambiguous_items": []}


def _load_roe_yaml(path: str) -> dict:
    """从 YAML 文件加载机读形态（PyYAML 延迟导入 · 环境缺失 fail-closed 拒绝）。"""
    try:
        import yaml  # noqa: PLC0415
    except ImportError as exc:  # pragma: no cover
        raise SystemExit("PyYAML 不可用（fail-closed）：%s" % exc)
    with io.open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    if not isinstance(data, dict):
        raise SystemExit("机读形态必须是 YAML mapping（fail-closed）")
    return data


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="ROE-I 机检（roe-authoring Phase A/B/C）")
    parser.add_argument("--yaml", help="ROE-I 机读 YAML 路径")
    parser.add_argument("--signed", action="store_true", help="按已签署口径校验（要求 roe_digest 一致）")
    parser.add_argument("--gap", action="store_true",
                        help="缺口检测模式：--targets/--forbidden/--strength/--window")
    parser.add_argument("--targets", default="")
    parser.add_argument("--forbidden", default=None)
    parser.add_argument("--strength", default=None)
    parser.add_argument("--window", default=None)
    args = parser.parse_args(argv)

    if args.gap:
        targets = [t for t in args.targets.split(",") if t] if args.targets else []
        forbidden = None if args.forbidden in (None, "") else args.forbidden == "1"
        result = check_gap({"targets": targets, "forbidden_declared": forbidden,
                            "strength_limit": args.strength, "time_window": args.window})
        print(json.dumps(result, ensure_ascii=False))
        return 0 if result["proceed_allowed"] else 2

    if not args.yaml:
        parser.error("需要 --yaml <roe.yaml>（或 --gap 缺口检测模式）")
    roe = _load_roe_yaml(args.yaml)
    result = validate_instance(roe, signed=args.signed)
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
