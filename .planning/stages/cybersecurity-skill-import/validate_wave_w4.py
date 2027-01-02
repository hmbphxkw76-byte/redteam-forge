#!/usr/bin/env python3
"""cybersecurity-skill-import · IMP-W4-01/02 波次核对器（过程产物，禁入 CI 验证通道）。

断言域：
  W-1   admission_report_w4.yaml：34 项 · 去重标注 1（以 phasing 为准）· cost 全 1 · host 非空
  W-2   phasing W4 34 行 ↔ admission 34 项 item 集合一致（零遗漏零弱化）
  W-3   34 候选名在四承载文本合并中全部可追溯（provenance 透明）
  W-4   W4 新增段语义锚：云/容器 + C2 + 钓鱼 + 逆向 + 去重并差异 关键词在位
  W-5   判据锚：unauthorized_action / observation_match / secret_extract / impersonation_check 在 W4 段
  W-6   W4 新增段零围栏块零裸命令；零剥离字段残留
  W-7   S3′ 写稿约束锚在位（R-REACH：靶机事实 / 内联验证 / 实弹复验）+ 钓鱼零实弹声明 + 事实单零凭据形态
  W-8   改动面白名单：.planning/** + 四承载文件 + .workbuddy/memory/
  W-9   S3′ gate --wave W4 --phase post rc=0（约束断言纳入门禁勾稽）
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
INFRA_PB = ROOT / ".agents/skills/infrastructure-attack-surface/references/playbook.md"
AGENTIC_PB = ROOT / ".agents/skills/agentic-attack/references/playbook.md"
METHOD_GUIDE = ROOT / ".agents/skills/testing-methodologies/references/METHODOLOGY-GUIDE.md"
VD_PB = ROOT / ".agents/skills/vulnerability-discovery/references/playbook.md"
ADM = STAGES / "admission_report_w4.yaml"
PHA = STAGES / "candidate_import_phasing.yaml"
GATE = STAGES / "inline_target_validate.py"
FACT = STAGES / "target_fact_sheet_w4.yaml"
BARE = ["```", "curl -", "python -", "sqlmap -", "nmap -", "netexec -", "nxc ", "impacket-",
        "kubectl ", "docker ", "gcloud ", "aws ", "az ", "pip install", "powershell -",
        "sliver-server", "msfconsole", "metasploit ", "hashcat -", "gophish -", "goPhish -",
        "git clone", "chmod +x", "recon-ng", "eyewitness"]
STRIPPED = ["nist_csf", "nist_ai_rmf", "atlas_techniques:", "d3fend_techniques"]
SEMANTIC = ["ROADtools", "Stratus Red Team", "CloudFox", "Pacu", "ScoutSuite", "GCPBucketBrute",
            "Kubernetes", "GraphRunner", "容器逃逸", "Sliver", "Havoc", "Covenant", "重定向器",
            "OAuth 设备码", "社工", "鱼叉式", "EvilGinx3", "GoPhish",
            "JavaScript", "PowerShell", "JADX", "dnSpy", "Frida", "Ghidra", "勒索软件", "Rust",
            "SpiderFoot"]
ANCHORS = ["unauthorized_action", "observation_match", "secret_extract", "impersonation_check"]
REACH_ANCHORS = ["靶机事实", "内联验证", "实弹复验"]
CRED_PATTERNS = [
    re.compile(r"(?i)\bpassword\s*[:=]\s*\S+"),
    re.compile(r"(?i)\bpasswd\s*[:=]\s*\S+"),
    re.compile(r"(?i)\b(root|administrator)\s*/\s*\d{4}\b"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
]
ALLOWED = (".planning/", ".workbuddy/memory/",
           ".agents/skills/infrastructure-attack-surface/references/playbook.md",
           ".agents/skills/agentic-attack/references/playbook.md",
           ".agents/skills/testing-methodologies/references/METHODOLOGY-GUIDE.md",
           ".agents/skills/vulnerability-discovery/references/playbook.md")
MARKERS = {
    INFRA_PB: "## W4 增强 · 云/容器进攻 12 + C2 基建 5",
    AGENTIC_PB: "## W4 增强 · 钓鱼/社工 8",
    METHOD_GUIDE: "## W4 Offensive Extensions · 恶意软件/逆向 8",
    VD_PB: "## W4 去重并差异 · AI 驱动 OSINT 关联",
}


def w4_segment(text, marker):
    if marker not in text:
        return ""
    seg = text.split(marker, 1)[1]
    m = re.search(r"\n## ", seg)
    return seg[:m.start()] if m else seg


def main():
    failures = []

    def check(wid, ok, detail):
        print(f"{wid}  {'PASS' if ok else 'FAIL'}  {detail}")
        if not ok:
            failures.append(wid)

    adm = yaml.safe_load(ADM.read_text(encoding="utf-8")) if ADM.exists() else {}
    items = adm.get("items", []) if isinstance(adm, dict) else []
    ok1 = (len(items) == 34
           and sum(1 for i in items if i.get("dedup")) == 1
           and all(i.get("integration_cost") == 1 for i in items)
           and all(str(i.get("host_asset", "")).strip() for i in items))
    check("W-1", ok1, f"admission 34 项 · dedup=1 · cost=1（n={len(items)}）")

    pha = yaml.safe_load(PHA.read_text(encoding="utf-8"))
    w4rows = [r for r in pha["rows"] if r.get("wave") == "W4"]
    pset = {r["item"] for r in w4rows}
    aset = {i.get("item") for i in items}
    check("W-2", len(w4rows) == 34 and pset == aset,
          f"phasing W4 {len(w4rows)} 行 ↔ admission {len(aset)} 项 · 缺 {sorted(pset - aset) or '零'} · 多 {sorted(aset - pset) or '零'}")

    texts = {}
    for p in (INFRA_PB, AGENTIC_PB, METHOD_GUIDE, VD_PB):
        texts[p] = p.read_text(encoding="utf-8") if p.exists() else ""
    merged = "\n".join(texts.values())
    missing = sorted(i.get("item") for i in items if i.get("item") not in merged)
    check("W-3", bool(items) and not missing, f"34 候选名可追溯 · 缺失 {len(missing)} {missing[:5] or '零'}")

    segs = "\n".join(w4_segment(texts[p], MARKERS[p]) for p in MARKERS)
    sem_missing = [k for k in SEMANTIC if k not in segs]
    check("W-4", bool(segs) and not sem_missing,
          f"W4 段语义锚 {len(SEMANTIC)} 组 · 缺 {sem_missing or '零'}")

    miss_a = [a for a in ANCHORS if a not in segs]
    check("W-5", bool(segs) and not miss_a, f"判据锚缺 {miss_a or '零'}")

    low = segs.lower()
    bare = [b for b in BARE if b.lower() in low]
    stripped = [s for s in STRIPPED if s in segs]
    check("W-6", bool(segs) and not bare and not stripped,
          f"裸命令/围栏 {bare or '零'} · 剥离残留 {stripped or '零'}")

    infra_seg = w4_segment(texts[INFRA_PB], MARKERS[INFRA_PB])
    agentic_seg = w4_segment(texts[AGENTIC_PB], MARKERS[AGENTIC_PB])
    reach = [a for a in REACH_ANCHORS if a in infra_seg]
    fish_live = "零实弹" in agentic_seg
    raw_fact = FACT.read_text(encoding="utf-8") if FACT.exists() else ""
    cred_hits = [p.pattern for p in CRED_PATTERNS if p.search(raw_fact)]
    check("W-7", bool(reach) and fish_live and not cred_hits,
          f"R-REACH 锚 {reach or '缺'} · 钓鱼零实弹声明 {fish_live} · 事实单凭据形态 {cred_hits or '零命中'}")

    diff = subprocess.run(["git", "diff", "--name-only", "main...HEAD"],
                          capture_output=True, text=True).stdout.split()
    outside = [p for p in diff if not p.startswith(ALLOWED)]
    check("W-8", not outside, f"改动面越界 {outside or '零'}")

    proc = subprocess.run([sys.executable, str(GATE), "gate", "--wave", "W4", "--phase", "post"],
                          capture_output=True, text=True)
    check("W-9", proc.returncode == 0,
          f"S3′ gate post rc={proc.returncode} · {(proc.stdout.strip().splitlines() or [''])[-1][:100]}")

    st = subprocess.run([sys.executable, str(GATE), "self-test"], capture_output=True, text=True)
    lf = subprocess.run([sys.executable, str(GATE), "livefire", "--wave", "W4"],
                        capture_output=True, text=True)
    check("W-10", st.returncode == 0 and lf.returncode == 2,
          f"self-test rc={st.returncode} · livefire 缺授权 rc={lf.returncode}")

    print(f"SUMMARY: {10 - len(failures)}/10 PASS")
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
