#!/usr/bin/env python3
"""ASR-I-01 / W1 机械核对器：6 个高相关战术 100% 有 playbook 落点、零裸命令、零防御字段。"""
from __future__ import annotations

import pathlib
import sys
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[4]
EXT = pathlib.Path("D:/文档/Gitee/repos/Anthropic-Cybersecurity-Skills-main/skills")
matrix = yaml.safe_load(pathlib.Path(__file__).with_name(
    "tactic_disposition_matrix.yaml").read_text(encoding="utf-8"))
high = matrix["high_relevance_tactics"]
PLAYBOOKS = [
    ".agents/skills/prompt-injection/references/playbook.md",
    ".agents/skills/vulnerability-discovery/references/playbook.md",
    ".agents/skills/rag-exploitation/references/playbook.md",
    ".agents/skills/mcp-attack/references/playbook.md",
]
BARE = ("curl ", "nmap ", "netexec ", "python glue/", "pyrit_scan", "hydra ", "sqlmap ", "burp ")
DEFENSIVE = ("d3fend_techniques:", "nist_csf:", "detecting-", "defending-", "securing-", "DFIR 取证工具")
errors: list[str] = []
ok = 0
texts = []
for rel in PLAYBOOKS:
    p = ROOT / rel
    if not p.exists():
        errors.append(f"playbook 缺失: {rel}")
        continue
    t = p.read_text(encoding="utf-8")
    texts.append(t)
    ok += 1
    if "provenance：Apache-2.0" in t and "吸收日期" in t and "去防御审查" in t:
        ok += 1
    else:
        errors.append(f"{rel} provenance/许可证/去防御审查标注缺失")
    if "glue/run.py" in t and "fail-closed" in t:
        ok += 1
    else:
        errors.append(f"{rel} 唯一入口与 fail-closed 纪律缺失")
    hits = [b for b in BARE if b in t]
    if hits:
        errors.append(f"{rel} 含裸命令/工具调用: {hits}")
    else:
        ok += 1
    # 防御字段仅允许出现在「剪除/不引入」的否定语境行内
    for line in t.splitlines():
        for d in DEFENSIVE:
            if d in line and not any(w in line for w in ("剪除", "不引入", "不吸收", "全量剪除", "零防御", "禁用")):
                errors.append(f"{rel} 防御字段残留: {line[:80]}")
    ok += 1

joined = "\n".join(texts)
for tid in high:
    if tid in joined:
        ok += 1
    else:
        errors.append(f"高相关战术 {tid} 无 playbook 落点")
# 外部源代表技能存在性（本地语料只读）
sources = ["orchestrating-llm-attacks-with-pyrit", "testing-for-system-prompt-leakage",
           "conducting-api-security-testing", "performing-api-inventory-and-discovery",
           "assessing-vector-and-embedding-weaknesses", "auditing-mcp-servers-for-tool-poisoning"]
for s in sources:
    if (EXT / s / "SKILL.md").exists():
        ok += 1
    else:
        errors.append(f"外部源技能不可解析: {s}")

print(f"ASR-I-01/W1 CHECK: {ok} PASS / {len(errors)} FAIL; playbooks={len(PLAYBOOKS)} high_tactics={len(high)}")
for x in errors:
    print("  FAIL", x)
sys.exit(1 if errors else 0)
