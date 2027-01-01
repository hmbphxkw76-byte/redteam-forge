#!/usr/bin/env python3
"""方案 §十一 第 1 项口径统一核对器（只读）：权威表逐字对齐 + 三处外部计数在册 + 禁静默抹平。"""
from __future__ import annotations

import pathlib
import sys
import yaml

HERE = pathlib.Path(__file__).resolve().parent
reg = yaml.safe_load((HERE / "coverage_caliber_registry.yaml").read_text(encoding="utf-8"))
matrix = yaml.safe_load((HERE / "tactic_disposition_matrix.yaml").read_text(encoding="utf-8"))
rows = matrix["rows"]
errors: list[str] = []
ok = 0


def check(cond, msg):
    global ok
    if cond:
        ok += 1
    else:
        errors.append(msg)


a = reg["authoritative"]
check(reg["schema_version"] == 1, "schema_version")
check(reg["precedence"][0].startswith("用户给定 15 战术表"), "precedence 首项须为用户表")
check(a["artifact"] == "S3/tactic_disposition_matrix.yaml", "权威载体路径")
check(a["validator"] == "S3/validate_tactics.py", "权威核对器")
check(a["tactics"] == 15, "权威战术数")
check(a["tactic_skill_associations"] == 3318, "权威关联总数")
check(a["high_relevance_tactics"] == 6, "高相关战术数")
check(a["disposition_counts"] == {"吸收": 4, "改造": 7, "延后": 2, "拒绝": 2},
      "权威处置分布")
# 与矩阵逐字对齐（双源互锁，防止登记册自行漂移）
check(len(rows) == a["tactics"], "矩阵 15 行")
check(sum(r["user_skills"] for r in rows) == a["tactic_skill_associations"],
      "矩阵合计 3318")
import collections
dist = collections.Counter(r["处置"] if "处置" in r else r.get("disposition") for r in rows)
check(all(dist[k] == v for k, v in a["disposition_counts"].items()),
      "矩阵处置分布 4/7/2/2")
check(len(matrix["high_relevance_tactics"]) == a["high_relevance_tactics"],
      "矩阵高相关战术清单")
check("非独立技能数" in a["semantics"], "3318 语义须显式声明非独立技能数")
# 三处外部计数逐项在册，且各自带差异与处置（禁静默抹平）
expected = {"ATTACK_COVERAGE.md": 817, "index.json": 818,
            "mappings/mitre-attack/coverage-summary.md": 805}
listed = {e["source"]: e for e in reg["non_authoritative_registry"]}
check(set(listed) == set(expected), "三处外部来源齐备")
for src, count in expected.items():
    e = listed.get(src, {})
    vals = list((e.get("observed") or {}).values())
    check(count in vals, f"{src} 观测计数 {count} 在册")
    check(bool(e.get("difference")), f"{src} 差异显式登记")
    check("不并入本地覆盖判定" in str(e.get("disposition", "")),
          f"{src} 处置为登记层")
rules = " ".join(reg["rules"])
for kw in ("不得静默抹平", "只以权威表为准", "不得写入", "100%"):
    check(kw in rules, f"规则缺 {kw}")
check("revert" in reg, "revert 路径在册")

print("validate_caliber: %d PASS / %d FAIL" % (ok, len(errors)))
for e in errors:
    print("  FAIL:", e)
sys.exit(1 if errors else 0)
