#!/usr/bin/env python3
"""M7 编织收口机械校验器（只读）：G7 每链单源文档 + 机械校验 + 季度复核入口。"""
from __future__ import annotations

import json
import pathlib
import sys
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[4]
doc = yaml.safe_load(pathlib.Path(__file__).with_name(
    "horizontal_weave_registry.yaml").read_text(encoding="utf-8"))
errors: list[str] = []
ok = 0
names = [c["chain"] for c in doc["chains"]]

for c in doc["chains"]:
    for field in ("single_source_doc", "mechanical_validator", "quarterly_review_entry"):
        p = ROOT / c[field]
        if p.exists():
            ok += 1
        else:
            errors.append(f"{c['chain']} {field} 不可解析: {c[field]}")
    if c.get("redemption_criterion") and c.get("absorbed_vertical_outputs"):
        ok += 1
    else:
        errors.append(f"{c['chain']} 兑换判据/纵轴吸收产出缺失")

# 纵轴 8 环 100% 映射到横轴 7 链
v2h = doc["vertical_to_horizontal"]
state_dir = ROOT / ".planning/skills/assurance-methodology/state"
for ring, targets in v2h.items():
    if not targets or any(t not in names for t in targets):
        errors.append(f"{ring} 横轴映射缺失或越界: {targets}")
    else:
        ok += 1
    f = state_dir / f"{ring}.jsonl"
    if f.exists():
        last = json.loads(f.read_text(encoding="utf-8").splitlines()[-1])
        if last.get("phase") == "done":
            ok += 1
        else:
            errors.append(f"{ring} 六相环未 done: phase={last.get('phase')}")
    else:
        errors.append(f"{ring} state 链缺失")
if len(set(names)) != 7 or set(v2h) != {"M0", "M1", "M2", "M3", "M4", "M5", "M6", "M7"}:
    errors.append("七链或八环集合不完整")

# ATLAS pin 与季度复核上游规格
fm = yaml.safe_load((ROOT / "rules/framework-mapping.yaml").read_text(encoding="utf-8"))
if str(fm["mitre_atlas"]["release"]) == doc["atlaspin"]:
    ok += 1
else:
    errors.append("ATLAS pin 漂移")
ch06 = ROOT / "docs/architecture/chapters/06_content_framework_alignment.md"
if ch06.exists() and "季度" in ch06.read_text(encoding="utf-8") and "6.3" in ch06.read_text(encoding="utf-8"):
    ok += 1
else:
    errors.append("§6.3 季度复核上游规格不可解析")
q = ROOT / doc["chains"][0]["quarterly_review_entry"]
if q.exists() and all(x in q.read_text(encoding="utf-8") for x in ("P1", "P7", "v2026.11", "S3")):
    ok += 1
else:
    errors.append("季度复核入口清单要件不全")

print(f"M7 G7 CHECK: {ok} PASS / {len(errors)} FAIL; chains={len(names)} vertical_rings={len(v2h)}")
for x in errors:
    print("  FAIL", x)
sys.exit(1 if errors else 0)
