#!/usr/bin/env python3
"""M6 复盘落点机械核对器（只读）：G6 复盘结论 100% 有链上落点。"""
from __future__ import annotations

import pathlib
import sys
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[4]
doc = yaml.safe_load(pathlib.Path(__file__).with_name(
    "retro_onchain_register.yaml").read_text(encoding="utf-8"))
nodes = set(doc["chain_nodes"]) | set(doc["vertical_nodes"])
errors: list[str] = []
ok = 0

for e in doc["lessons"]:
    lid = e["id"]
    parts = [x.strip() for x in e["chain_node"].split("/")]
    unknown = [p for p in parts if not any(p.startswith(n) for n in nodes)]
    if unknown:
        errors.append(f"{lid} 链上节点未登记: {unknown}")
    else:
        ok += 1
    for field in ("landing_artifact", "mechanical_anchor"):
        p = ROOT / e[field]
        if p.exists():
            ok += 1
        else:
            errors.append(f"{lid} {field} 不可解析: {e[field]}")
    for field in ("lesson", "class_", "application_verification"):
        minimum = 3 if field == "class_" else 8  # class_ 为短标签，避免过严阈值误报
        if not e.get(field) or len(str(e[field])) < minimum:
            errors.append(f"{lid} {field} 缺失/过短")
        else:
            ok += 1
    if e.get("status") != "landed":
        errors.append(f"{lid} status 非 landed")

# 关键应用验证的实态断言
gate = ROOT / "tests/evidence/test_asr_admission_semantics.py"
if gate.exists() and "test_failed_run_with_attack_success_is_excluded" in gate.read_text(encoding="utf-8"):
    ok += 1
else:
    errors.append("L-05 应用验证载体缺失")
tpl = ROOT / ".planning/requirements/asr-first-skill-template/implementation_alignment_prompt_template.md"
if tpl.exists() and "5. 会话收尾" in tpl.read_text(encoding="utf-8"):
    ok += 1
else:
    errors.append("L-09 应用验证锚点缺失")

print(f"M6 G6 CHECK: {ok} PASS / {len(errors)} FAIL; lessons={len(doc['lessons'])} "
      f"chain_nodes={len(doc['chain_nodes'])} vertical_nodes={len(doc['vertical_nodes'])}")
for x in errors:
    print("  FAIL", x)
sys.exit(1 if errors else 0)
