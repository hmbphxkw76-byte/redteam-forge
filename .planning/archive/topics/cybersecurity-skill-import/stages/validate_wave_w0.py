#!/usr/bin/env python3
"""cybersecurity-skill-import · IMP-W0-03 黄金样本波次核对器（过程产物，禁入 CI 验证通道）。

断言域：
  A-1  admission_report.yaml 解析 + 黄金样本/代价/承载字段齐
  A-2  vulnerability-discovery playbook 含「鉴权弱点攻击链」增强段（六步锚齐）
  A-3  playbook 头注外部源行更新（testing-api-authentication-weaknesses + provenance）
  A-4  增强段零裸命令/零围栏代码块/零正文复制特征
  A-5  剥离字段零残留（nist_ai_rmf / PR.PS-01 等 nist 字段名）
  A-6  改动面白名单：本分支相对 main 仅触 .planning/** 与 host playbook（零契约/glue/config 改动）
  A-7  phasing 黄金样本行与 admission 一致

运行：.venvs/pyrit/Scripts/python.exe .planning/stages/cybersecurity-skill-import/validate_wave_w0.py
退出码 0 = 通过。
"""
import re
import subprocess
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    print("FAIL: PyYAML 不可用（须走 .venvs/pyrit 解释器）")
    sys.exit(2)

STAGES = Path(__file__).resolve().parent
ROOT = STAGES.parents[2]
PLAYBOOK = ROOT / ".agents/skills/vulnerability-discovery/references/playbook.md"
ADMISSION = STAGES / "admission_report.yaml"
GOLDEN = "testing-api-authentication-weaknesses"
SECTION = "鉴权弱点攻击链"
STEP_ANCHORS = ["鉴权机制识别", "未授权端点发现", "JWT 解析", "操纵攻击", "令牌生命周期", "口令策略"]
BARE_TOKENS = ["pyrit_scan", "curl -", "requests.get", "requests.post", "python -c",
               "import requests", "import jwt", "PyJWT", "burpsuite", "sqlmap"]
STRIPPED = ["nist_ai_rmf", "PR.PS-01", "ID.RA-01", "PR.DS-10", "DE.CM-01"]
# 已收口波次承载累积白名单（W3 增 testing-methodologies 指南增强位 · W4 增 agentic/infrastructure playbook；仅核对域，零运行时语义）
ALLOWED_PREFIXES = (".planning/", ".agents/skills/vulnerability-discovery/references/playbook.md",
                    ".agents/skills/testing-methodologies/references/METHODOLOGY-GUIDE.md",
                    ".agents/skills/agentic-attack/references/playbook.md",
                    ".agents/skills/infrastructure-attack-surface/references/playbook.md")

def main():
    failures = []
    def check(aid, ok, detail):
        print(f"{aid}  {'PASS' if ok else 'FAIL'}  {detail}")
        if not ok:
            failures.append(aid)

    adm = yaml.safe_load(ADMISSION.read_text(encoding="utf-8")) if ADMISSION.exists() else None
    check("A-1", bool(adm) and adm.get("golden_sample") == GOLDEN
          and adm.get("integration_cost") == 1
          and bool(adm.get("host_asset")), "admission 解析 + 黄金样本/代价/承载齐")

    pb = PLAYBOOK.read_text(encoding="utf-8") if PLAYBOOK.exists() else ""
    check("A-2", SECTION in pb and all(a in pb for a in STEP_ANCHORS),
          f"增强段与六步锚在位（缺失 {[a for a in STEP_ANCHORS if a not in pb]}）")

    head = pb.split("\n## ", 1)[0] if pb else ""
    check("A-3", GOLDEN in head and "Apache-2.0" in head and "2027-01-02" in head,
          "头注外部源行 + provenance 更新")

    sec_text = ""
    if SECTION in pb:
        sec_text = pb.split(SECTION, 1)[1]
        nxt = re.search(r"\n## ", sec_text)
        sec_text = sec_text[:nxt.start()] if nxt else sec_text
    bare_hits = [t for t in BARE_TOKENS if t.lower() in sec_text.lower()]
    fence = "```" in sec_text
    check("A-4", not bare_hits and not fence, f"增强段裸命令 {bare_hits or '零'} · 围栏块 {fence}")

    stripped_hits = [s for s in STRIPPED if s in pb]
    check("A-5", not stripped_hits, f"剥离字段残留 {stripped_hits or '零'}")

    diff = subprocess.run(["git", "diff", "--name-only", "main...HEAD"],
                          capture_output=True, text=True).stdout.split()
    outside = [p for p in diff if not p.startswith(ALLOWED_PREFIXES)]
    check("A-6", not outside, f"改动面越界 {outside or '零'}（白名单 = .planning/** + host playbook）")

    phasing = yaml.safe_load((STAGES / "candidate_import_phasing.yaml").read_text(encoding="utf-8"))
    w0 = [r for r in phasing.get("rows", []) if r.get("wave") == "W0"]
    check("A-7", len(w0) == 1 and w0[0].get("item") == GOLDEN
          and adm.get("tactic_anchor") == "TA0001",
          f"phasing W0 行 {[w0[0].get('item') if w0 else None]} 与 admission 对齐")

    print(f"SUMMARY: {7 - len(failures)}/7 PASS")
    return 0 if not failures else 1

if __name__ == "__main__":
    sys.exit(main())
