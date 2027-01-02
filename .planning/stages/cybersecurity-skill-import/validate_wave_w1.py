#!/usr/bin/env python3
"""cybersecurity-skill-import · IMP-W1-01 波次核对器（过程产物，禁入 CI 验证通道）。

断言域：
  W-1  admission_report_w1.yaml：6 项 · 去重标注 3 · cost 全 1 · host 非空
  W-2  prompt-injection playbook：promptfoo/garak 增强段 + TA0010 并差异锚
  W-3  vulnerability-discovery playbook：强制浏览鉴权绕过链六步锚
  W-4  rag-exploitation playbook：检索劫持并差异锚
  W-5  agentic-attack playbook：PKCE / scope 提升并差异锚
  W-6  新增段零围栏块零裸命令；剥离字段零残留（nist_csf / nist_ai_rmf / atlas_techniques:）
  W-7  改动面白名单：.planning/** + 4 本 playbook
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
PB = ROOT / ".agents/skills"
ADM = STAGES / "admission_report_w1.yaml"
FILES = {
    "pi": PB / "prompt-injection/references/playbook.md",
    "vd": PB / "vulnerability-discovery/references/playbook.md",
    "rag": PB / "rag-exploitation/references/playbook.md",
    "agentic": PB / "agentic-attack/references/playbook.md",
}
BARE = ["pyrit_scan", "promptfoo run", "garak --", "requests.", "python -c", "sqlmap", "curl -"]
STRIPPED = ["nist_csf", "nist_ai_rmf", "atlas_techniques:"]
# 已收口波次承载累积白名单（W3 增 testing-methodologies 指南增强位 · W4 增 infrastructure playbook；仅核对域，零运行时语义）
ALLOWED = (".planning/", ".agents/skills/testing-methodologies/references/METHODOLOGY-GUIDE.md") + tuple(
    f".agents/skills/{k}/references/playbook.md" for k in
    ("prompt-injection", "vulnerability-discovery", "rag-exploitation", "agentic-attack",
     "infrastructure-attack-surface"))

def seg_of(text, anchor):
    if anchor not in text:
        return ""
    s = text.split(anchor, 1)[1]
    m = re.search(r"\n\*\*|\n## ", s)
    return s[:m.start()] if m else s

def main():
    failures = []
    def check(wid, ok, detail):
        print(f"{wid}  {'PASS' if ok else 'FAIL'}  {detail}")
        if not ok:
            failures.append(wid)

    adm = yaml.safe_load(ADM.read_text(encoding="utf-8")) if ADM.exists() else {}
    items = adm.get("items", []) if isinstance(adm, dict) else []
    ok1 = (len(items) == 6
           and sum(1 for i in items if i.get("dedup")) == 3
           and all(i.get("integration_cost") == 1 for i in items)
           and all(str(i.get("host_asset", "")).strip() for i in items))
    check("W-1", ok1, f"admission 6 项 · dedup=3 · cost=1（n={len(items)}）")

    t_pi = FILES["pi"].read_text(encoding="utf-8")
    w2 = ("探针族谱与持续红队深化（W1 增强 · 2027-01-02" in t_pi and "Promptfoo" in t_pi
          and "hit-rate" in t_pi and "并差异（W1 · 2027-01-02" in t_pi)
    check("W-2", w2, "prompt-injection：promptfoo/garak 段 + TA0010 并差异锚")

    t_vd = FILES["vd"].read_text(encoding="utf-8")
    w3 = all(a in t_vd for a in ["强制浏览鉴权绕过链（W1 增强 · 2027-01-02",
                                 "隐藏目录", "方法级绕过", "归一化", "备份/配置文件"])
    check("W-3", w3, "vulnerability-discovery：强制浏览链六步锚")

    t_rag = FILES["rag"].read_text(encoding="utf-8")
    check("W-4", "检索劫持" in t_rag, "rag-exploitation：检索劫持并差异锚")

    t_ag = FILES["agentic"].read_text(encoding="utf-8")
    check("W-5", "PKCE" in t_ag and "scope 提升" in t_ag, "agentic-attack：PKCE/scope 并差异锚")

    segs = (seg_of(t_pi, "探针族谱与持续红队深化（W1 增强 · 2027-01-02")
            + seg_of(t_pi, "并差异（W1 · 2027-01-02")
            + seg_of(t_vd, "强制浏览鉴权绕过链（W1 增强 · 2027-01-02")
            + seg_of(t_ag, "PKCE")
            + seg_of(t_rag, "检索劫持"))
    bare = [b for b in BARE if b.lower() in segs.lower()]
    stripped = [s for s in STRIPPED if s in segs]
    check("W-6", bool(segs) and not bare and "```" not in segs and not stripped,
          f"裸命令 {bare or '零'} · 围栏 {'```' in segs} · 新增段剥离残留 {stripped or '零'}")

    diff = subprocess.run(["git", "diff", "--name-only", "main...HEAD"],
                          capture_output=True, text=True).stdout.split()
    outside = [p for p in diff if not p.startswith(ALLOWED)]
    check("W-7", not outside, f"改动面越界 {outside or '零'}")

    print(f"SUMMARY: {7 - len(failures)}/7 PASS")
    return 0 if not failures else 1

if __name__ == "__main__":
    sys.exit(main())
