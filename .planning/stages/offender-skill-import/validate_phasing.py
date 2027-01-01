#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""tactic_import_phasing.yaml 机械核对器（IMP-W0-02 · stages 过程产物，禁入 D-3 CI 通道）。

运行（ADR-004 唯一环境）：
  .venvs/pyrit/Scripts/python.exe .planning/stages/offender-skill-import/validate_phasing.py
退出码 0 = 通过；1 = 存在失败。

校验面（方案 §四 / 工单队列 IMP-W0-02 done_when）：
1. 15/15 行逐字对齐基线矩阵（tactic/id/user_skills/ai_relevance/baseline_disposition 只读比对）
2. user_skills 合计 = 3318（关联条数口径，非独立技能数，两者不得互释）
3. 6 高相关战术全部落在 W1/W2 分期
4. 15/15 行 phasing 非空；phasing 值零「拒绝/延后」残留
5. 口径演进 E-1..E-13 十三条在册
6. 外部自述 817/818/805 登记层标注在位（E-4）
7. 每行 host_asset 非空且路径在盘存在
8. admission_criteria 指针在位（方案 3.1–3.4 只引用）
"""
from __future__ import annotations

import pathlib
import re
import sys

import yaml

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
PHASING = HERE / "tactic_import_phasing.yaml"
MATRIX = REPO / ".planning/archive/topics/asr-first-skill-template/stages/S3/tactic_disposition_matrix.yaml"

HIGH6 = {"TA0043", "TA0001", "TA0002", "TA0006", "TA0007", "TA0010"}
EVO_IDS = {f"E-{i}" for i in range(1, 14)}


def main() -> int:
    problems: list[str] = []

    if not PHASING.is_file():
        print("validate FAIL:")
        print("  - tactic_import_phasing.yaml 缺失（产出前核对器先行，TDD 红）")
        return 1

    ph = yaml.safe_load(PHASING.read_text(encoding="utf-8"))
    mx = yaml.safe_load(MATRIX.read_text(encoding="utf-8"))
    mx_rows = {r["id"]: r for r in mx["rows"]}
    rows = ph.get("rows") or []

    # 1. 15/15 行逐字对齐
    ids = [r.get("id") for r in rows]
    if len(rows) != 15:
        problems.append(f"行数 {len(rows)} != 15")
    if set(ids) != set(mx_rows):
        problems.append(f"id 集合与矩阵不一致: 差集={set(ids) ^ set(mx_rows)}")
    for r in rows:
        m = mx_rows.get(r.get("id"))
        if not m:
            continue
        for k in ("tactic", "user_skills", "ai_redteam_relevance", "disposition"):
            if r.get(k) != m.get(k):
                problems.append(f"{r.get('id')} 字段 {k} 与矩阵逐字不一致: {r.get(k)!r} != {m.get(k)!r}")

    # 2. 合计 3318
    total = sum(int(r.get("user_skills") or 0) for r in rows)
    if total != 3318:
        problems.append(f"user_skills 合计 {total} != 3318")

    # 3. 6 高相关全在 W1/W2
    for r in rows:
        if r.get("id") in HIGH6:
            phz = str(r.get("phasing") or "")
            if not re.search(r"W[12]", phz):
                problems.append(f"高相关 {r.get('id')} 未落 W1/W2: {phz!r}")

    # 4. phasing 非空 + 零拒绝/延后残留
    for r in rows:
        phz = str(r.get("phasing") or "").strip()
        if not phz:
            problems.append(f"{r.get('id')} phasing 为空（15/15 非空判据）")
        elif re.search(r"拒绝|延后", phz):
            problems.append(f"{r.get('id')} phasing 残留拒绝/延后字样: {phz!r}")

    # 5. E-1..E-13 在册
    evo = {str(e.get("id")) for e in (ph.get("evolution") or [])}
    missing_evo = sorted(EVO_IDS - evo)
    if missing_evo:
        problems.append(f"口径演进缺条: {missing_evo}")

    # 6. 817/818/805 登记层标注
    caliber_text = str(ph.get("caliber_note") or "") + str(ph.get("source") or "")
    for token in ("817", "818", "805", "3318"):
        if token not in caliber_text:
            problems.append(f"登记层标注缺 {token}（E-4 口径分层）")

    # 7. host_asset 非空且路径在盘
    for r in rows:
        assets = r.get("host_asset") or []
        if not assets:
            problems.append(f"{r.get('id')} host_asset 为空（必填禁空）")
            continue
        for a in assets:
            if not (REPO / a).exists():
                problems.append(f"{r.get('id')} host_asset 路径不存在: {a}")

    # 8. admission_criteria 指针
    ac = str(ph.get("admission_criteria") or "")
    for anchor in ("3.1", "3.2", "3.3", "3.4"):
        if anchor not in ac:
            problems.append(f"admission_criteria 缺方案 §三 {anchor} 指针")

    if problems:
        print("validate FAIL:")
        for p in problems:
            print("  -", p)
        return 1
    print(f"validate OK: 15/15 行逐字对齐 · 合计 3318 · 高相关 6 项全落 W1/W2 · "
          f"phasing 15/15 非空零残留 · E-1..E-13 在册 · 817/818/805 在位 · "
          f"host_asset 15/15 非空且在盘 · 准入判据指针齐")
    return 0


if __name__ == "__main__":
    sys.exit(main())
