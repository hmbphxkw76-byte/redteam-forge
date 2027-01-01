#!/usr/bin/env python3
"""ASR-I-01 15 战术处置矩阵机械核对器（只读）：逐字保真 + 去防御化 + 高相关战术 100% 映射。"""
from __future__ import annotations

import collections
import pathlib
import sys
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[4]
doc = yaml.safe_load(pathlib.Path(__file__).with_name(
    "tactic_disposition_matrix.yaml").read_text(encoding="utf-8"))
rows = doc["rows"]
errors: list[str] = []
ok = 0

EXPECTED = [
    ("Reconnaissance", "TA0043", 103), ("Resource Development", "TA0042", 22),
    ("Initial Access", "TA0001", 467), ("Execution", "TA0002", 350),
    ("Persistence", "TA0003", 444), ("Privilege Escalation", "TA0004", 464),
    ("Stealth", "TA0005", 442), ("Defense Impairment", "TA0112", 92),
    ("Credential Access", "TA0006", 202), ("Discovery", "TA0007", 237),
    ("Lateral Movement", "TA0008", 68), ("Collection", "TA0009", 172),
    ("Command and Control", "TA0011", 123), ("Exfiltration", "TA0010", 82),
    ("Impact", "TA0040", 50),
]
if len(rows) == 15 and [(r["tactic"], r["id"], r["user_skills"]) for r in rows] == EXPECTED:
    ok += 1
else:
    errors.append("15 战术表与用户给定 ID/计数未逐字对齐")
if sum(r["user_skills"] for r in rows) == 3318:
    ok += 1
else:
    errors.append("战术-技能关联计数合计 ≠ 3318")
counts = collections.Counter(r["disposition"] for r in rows)
if dict(counts) == doc["expected_disposition_counts"]:
    ok += 1
else:
    errors.append(f"处置分布漂移: {dict(counts)}")
for r in rows:
    if r["disposition"] in {"吸收", "改造"} and not r["local_assets"]:
        errors.append(f"{r['id']} 吸收/改造但无本地资产映射")
    else:
        ok += 1
    for a in r["local_assets"]:
        if (ROOT / a).exists():
            ok += 1
        else:
            errors.append(f"{r['id']} 本地资产不可解析: {a}")
    if not str(r["provenance"]).startswith("Apache-2.0"):
        errors.append(f"{r['id']} provenance/许可证归属缺失")
    else:
        ok += 1
    if not r["reason"]:
        errors.append(f"{r['id']} 理由缺失")
    else:
        ok += 1
for tid in doc["high_relevance_tactics"]:
    r = next((x for x in rows if x["id"] == tid), None)
    if r and r["local_assets"] and r["disposition"] in {"吸收", "改造"}:
        ok += 1
    else:
        errors.append(f"高相关战术 {tid} 无映射")
BAD = ("defending-", "detecting-", "securing-", "implementing-llm-guardrails",
       "api-gateway-security-controls", "d3fend_techniques", "nist_csf", "dfir")
for r in rows:
    if r["disposition"] in {"吸收", "改造"}:
        hits = [x for x in r["external_examples"] if any(b in x.lower() for b in BAD)]
        if hits:
            errors.append(f"{r['id']} 残留防御性外部技能: {hits}")
        else:
            ok += 1

print(f"ASR-I-01 CHECK: {ok} PASS / {len(errors)} FAIL; rows={len(rows)} "
      f"dispositions={dict(counts)} sum={sum(r['user_skills'] for r in rows)}")
for x in errors:
    print("  FAIL", x)
sys.exit(1 if errors else 0)
