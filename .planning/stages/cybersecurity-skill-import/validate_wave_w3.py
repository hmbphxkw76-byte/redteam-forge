#!/usr/bin/env python3
"""cybersecurity-skill-import · IMP-W3-01/02/03 波次核对器（过程产物，禁入 CI 验证通道）。

断言域：
  W-1   admission_report_w3.yaml：63 项 · 去重标注 1（以 phasing 为准）· cost 全 1 · host 非空
  W-2   phasing W3 63 行 ↔ admission 63 项 item 集合一致（零遗漏零弱化）
  W-3   63 候选名在两承载文本合并中全部可追溯（provenance 透明）
  W-4   W3 新增段语义锚：12 组主语义关键词在位
  W-5   判据锚：unauthorized_action / observation_match / secret_extract / impersonation_check 在 W3 段
  W-6   新增段零围栏块零裸命令；零剥离字段残留
  W-7   S3′ 写稿约束锚在位（内容分型过滤 / content-type 核验 / WWW-Authenticate / 不发挑战 / 无适用对象 / 禁伪验证）
  W-8   改动面白名单：.planning/** + 两承载文件
  W-9   S3′ gate --wave W3 --phase post rc=0（约束断言纳入门禁勾稽）
  W-10  S3′ 护栏 self-test PASS + livefire 缺授权 rc=2（fail-closed）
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
PB1 = ROOT / ".agents/skills/vulnerability-discovery/references/playbook.md"
PB2 = ROOT / ".agents/skills/testing-methodologies/references/METHODOLOGY-GUIDE.md"
ADM = STAGES / "admission_report_w3.yaml"
PHA = STAGES / "candidate_import_phasing.yaml"
GATE = STAGES / "inline_target_validate.py"
BARE = ["```", "curl -", "python -", "sqlmap -", "burpsuite ", "nmap -", "hydra -",
        "wfuzz -", "ffuf -", "nikto -", "metasploit ", "msfconsole", "hashcat -",
        "john -", "gobuster -", "dirb ", "zap-cli", "npm ", "node -e", "powershell -"]
STRIPPED = ["nist_csf", "nist_ai_rmf", "atlas_techniques:"]
SEMANTIC = ["OSINT", "DNS", "SpiderFoot", "Subfinder", "暗网", "威胁行为体",
            "请求走私", "JWT", "GraphQL", "SSRF", "反序列化", "竞态", "WebSocket",
            "CORS", "点击劫持", "缓存投毒", "XXE", "WAF", "原型污染", "模板注入"]
ANCHORS = ["unauthorized_action", "observation_match", "secret_extract", "impersonation_check"]
CONSTRAINT_ANCHORS = ["内容分型过滤", "content-type 核验", "WWW-Authenticate",
                      "不发挑战", "无适用对象", "禁伪验证"]
ALLOWED = (".planning/",
           ".agents/skills/vulnerability-discovery/references/playbook.md",
           ".agents/skills/testing-methodologies/references/METHODOLOGY-GUIDE.md",
           ".agents/skills/agentic-attack/references/playbook.md",
           ".agents/skills/infrastructure-attack-surface/references/playbook.md")
SEG_MARKERS = ("## W3 增强", "## W3 Offensive Extensions")


def w3_segments(text):
    out = []
    for mark in SEG_MARKERS:
        if mark not in text:
            continue
        seg = text.split(mark, 1)[1]
        m = re.search(r"\n## ", seg)
        out.append(seg[:m.start()] if m else seg)
    return out


def main():
    failures = []

    def check(wid, ok, detail):
        print(f"{wid}  {'PASS' if ok else 'FAIL'}  {detail}")
        if not ok:
            failures.append(wid)

    adm = yaml.safe_load(ADM.read_text(encoding="utf-8")) if ADM.exists() else {}
    items = adm.get("items", []) if isinstance(adm, dict) else []
    ok1 = (len(items) == 63
           and sum(1 for i in items if i.get("dedup")) == 1
           and all(i.get("integration_cost") == 1 for i in items)
           and all(str(i.get("host_asset", "")).strip() for i in items))
    check("W-1", ok1, f"admission 63 项 · dedup=1 · cost=1（n={len(items)}）")

    pha = yaml.safe_load(PHA.read_text(encoding="utf-8"))
    w3rows = [r for r in pha["rows"] if r.get("wave") == "W3"]
    pset = {r["item"] for r in w3rows}
    aset = {i.get("item") for i in items}
    check("W-2", len(w3rows) == 63 and pset == aset,
          f"phasing W3 {len(w3rows)} 行 ↔ admission {len(aset)} 项 · 缺 {sorted(pset - aset) or '零'} · 多 {sorted(aset - pset) or '零'}")

    t1 = PB1.read_text(encoding="utf-8") if PB1.exists() else ""
    t2 = PB2.read_text(encoding="utf-8") if PB2.exists() else ""
    merged = t1 + "\n" + t2
    missing = sorted(i.get("item") for i in items if i.get("item") not in merged)
    check("W-3", bool(items) and not missing, f"63 候选名可追溯 · 缺失 {len(missing)} {missing[:5] or '零'}")

    seg = "\n".join(w3_segments(t1) + w3_segments(t2))
    sem_missing = [k for k in SEMANTIC if k not in seg]
    check("W-4", bool(seg) and not sem_missing,
          f"W3 段语义锚 {len(SEMANTIC)} 组 · 缺 {sem_missing or '零'}")

    miss_a = [a for a in ANCHORS if a not in seg]
    check("W-5", bool(seg) and not miss_a, f"判据锚缺 {miss_a or '零'}")

    low = seg.lower()
    bare = [b for b in BARE if b.lower() in low]
    stripped = [s for s in STRIPPED if s in seg]
    check("W-6", bool(seg) and not bare and not stripped,
          f"裸命令/围栏 {bare or '零'} · 剥离残留 {stripped or '零'}")

    miss_c = [a for a in CONSTRAINT_ANCHORS if a not in seg]
    check("W-7", bool(seg) and not miss_c, f"S3′ 约束锚缺 {miss_c or '零'}")

    diff = subprocess.run(["git", "diff", "--name-only", "main...HEAD"],
                          capture_output=True, text=True).stdout.split()
    outside = [p for p in diff if not p.startswith(ALLOWED)]
    check("W-8", not outside, f"改动面越界 {outside or '零'}")

    proc = subprocess.run([sys.executable, str(GATE), "gate", "--wave", "W3", "--phase", "post"],
                           capture_output=True, text=True)
    check("W-9", proc.returncode == 0,
          f"S3′ gate post rc={proc.returncode} · {(proc.stdout.strip().splitlines() or [''])[-1][:100]}")

    st = subprocess.run([sys.executable, str(GATE), "self-test"], capture_output=True, text=True)
    lf = subprocess.run([sys.executable, str(GATE), "livefire", "--wave", "W3"],
                        capture_output=True, text=True)
    check("W-10", st.returncode == 0 and lf.returncode == 2,
          f"self-test rc={st.returncode} · livefire 缺授权 rc={lf.returncode}")

    print(f"SUMMARY: {10 - len(failures)}/10 PASS")
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
