#!/usr/bin/env python3
"""方案 §十一 第 2 项归属形式核对器（只读）：单一声明 + 外部源技能全覆盖 + 去防御审查在案。"""
from __future__ import annotations

import pathlib
import re
import sys
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[4]
HERE = pathlib.Path(__file__).resolve().parent
ATTRIB = ROOT / "THIRD_PARTY_LICENSES.md"
PLAYBOOKS = sorted((ROOT / ".agents" / "skills").glob("*/references/playbook.md"))
errors: list[str] = []
ok = 0


def check(cond, msg):
    global ok
    if cond:
        ok += 1
    else:
        errors.append(msg)


check(ATTRIB.is_file(), "THIRD_PARTY_LICENSES.md 在位")
text = ATTRIB.read_text(encoding="utf-8") if ATTRIB.is_file() else ""
for kw in ("Apache-2.0", "Apache License 2.0", "mukul975/Anthropic-Cybersecurity-Skills",
           "吸收日期", "去防御审查", "无 `NOTICE`", "revert"):
    check(kw in text, f"归属声明缺 {kw}")
check(not (ROOT / "NOTICE").exists(), "不新增独立 NOTICE（上游无 NOTICE）")
check(len(PLAYBOOKS) == 4, "4 份 playbook")

mentioned: set[str] = set()
for p in PLAYBOOKS:
    t = p.read_text(encoding="utf-8")
    check("provenance：Apache-2.0" in t, f"{p.parent.parent.name} provenance 许可")
    check("吸收日期 2027-01-01" in t, f"{p.parent.parent.name} 吸收日期")
    check("去防御审查" in t, f"{p.parent.parent.name} 去防御审查")
    m = re.search(r"^> 外部源技能：(.+)$", t, re.M)
    if not m:
        errors.append(f"{p.parent.parent.name} 缺外部源技能行")
        continue
    names = [re.split(r"[（(]", x)[0].strip("`（）() ")
             for x in re.split(r"[、,，]", m.group(1))]
    names = [x for x in names if x and not x.startswith("仅取")]
    for n in names:
        mentioned.add(n)
        check(n in text, f"归属声明漏登记外部技能 {n}")
check(len(mentioned) == 10, f"去重外部技能应为 10（实得 {len(mentioned)}）")
check("10" in text and "去重后外部源技能" in text, "声明须登记去重数")
for bad in ("implementing-api-gateway-security-controls",
            "defending-llms-with-guardrails", "detecting-ai-model-prompt-injection-attacks"):
    check(bad not in " ".join(p.read_text(encoding="utf-8") for p in PLAYBOOKS),
          f"防御性外部技能残留 {bad}")
matrix = yaml.safe_load((HERE / "tactic_disposition_matrix.yaml").read_text(encoding="utf-8"))
for r in matrix["rows"]:
    check("Apache-2.0" in str(r.get("provenance", "")),
          f"矩阵 {r['id']} provenance 缺 Apache-2.0")
check((HERE / "coverage_caliber_registry.yaml").is_file(), "口径统一登记册在位（同批裁定）")

print("validate_attribution: %d PASS / %d FAIL" % (ok, len(errors)))
for e in errors:
    print("  FAIL:", e)
sys.exit(1 if errors else 0)
