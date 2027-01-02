#!/usr/bin/env python3
"""cybersecurity-skill-import · IMP-W2-01 波次核对器（过程产物，禁入 CI 验证通道）。

断言域：
  W-1  admission_report_w2.yaml：22 项 · 去重标注 8（以 phasing 为准）· cost 全 1 · host 非空
  W-2  ad-domain-attack playbook：22 候选名全部可追溯（provenance 透明）
  W-3  W2 增强段语义锚：14 组主语义关键词在位
  W-4  判据锚：secret_extract / impersonation_check / unauthorized_action / observation_match 在 W2 段
  W-5  新增段零围栏块零裸命令；零剥离字段残留（nist_csf / nist_ai_rmf / atlas_techniques:）
  W-6  S3′ 写稿约束 R-REACH 锚在位（内联验证 / 靶机事实 / 实弹复验）
  W-7  改动面白名单：.planning/** + ad-domain-attack playbook
  W-8  S3′ gate --wave W2 --phase post rc=0（约束断言纳入门禁勾稽）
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
PB = ROOT / ".agents/skills/ad-domain-attack/references/playbook.md"
ADM = STAGES / "admission_report_w2.yaml"
GATE = STAGES / "inline_target_validate.py"
BARE = ["impacket-", "GetUserSPNs.py", "secretsdump.py", "ntlmrelayx.py", "wmiexec.py",
        "psexec.py", "nxc ", "netexec -", "netexec.exe", "certipy -", "certipy.exe",
        "rubeus -", "rubeus.exe", "mimikatz -", "mimikatz.exe", "lazagne -", "lazagne.exe",
        "hashcat -", "curl -", "python -", "```"]
STRIPPED = ["nist_csf", "nist_ai_rmf", "atlas_techniques:"]
SEMANTIC = ["DPAPI", "LaZagne", "Kerberoasting", "DCSync", "KRBTGT", "ESC1", "ESC8",
            "Certipy", "Coercer", "PetitPotam", "MITM", "约束委派", "S4U2Proxy",
            "传递票据", "NetExec", "WMI", "noPAC", "Zerologon", "SMB", "BloodHound",
            "Cypher", "特权账户"]
# 已收口波次承载累积白名单（W3 增两处增强位 · W4 增 agentic/infrastructure playbook；仅核对域，零运行时语义）
ALLOWED = (".planning/",
           ".agents/skills/ad-domain-attack/references/playbook.md",
           ".agents/skills/vulnerability-discovery/references/playbook.md",
           ".agents/skills/testing-methodologies/references/METHODOLOGY-GUIDE.md",
           ".agents/skills/agentic-attack/references/playbook.md",
           ".agents/skills/infrastructure-attack-surface/references/playbook.md")


def w2_segment(text):
    if "## W2 增强" not in text:
        return ""
    seg = text.split("## W2 增强", 1)[1]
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
    ok1 = (len(items) == 22
           and sum(1 for i in items if i.get("dedup")) == 8
           and all(i.get("integration_cost") == 1 for i in items)
           and all(str(i.get("host_asset", "")).strip() for i in items))
    check("W-1", ok1, f"admission 22 项 · dedup=8 · cost=1（n={len(items)}）")

    text = PB.read_text(encoding="utf-8") if PB.exists() else ""
    missing = [i.get("item") for i in items if i.get("item") not in text]
    check("W-2", bool(items) and not missing, f"22 候选名可追溯 · 缺失 {missing or '零'}")

    seg = w2_segment(text)
    sem_missing = [k for k in SEMANTIC if k not in seg]
    check("W-3", bool(seg) and not sem_missing,
          f"W2 段语义锚 {len(SEMANTIC)} 组 · 缺 {sem_missing or '零'}")

    anchors = ["secret_extract", "impersonation_check", "unauthorized_action", "observation_match"]
    miss_a = [a for a in anchors if a not in seg]
    check("W-4", bool(seg) and not miss_a, f"判据锚缺 {miss_a or '零'}")

    low = seg.lower()
    bare = [b for b in BARE if b.lower() in low]
    stripped = [s for s in STRIPPED if s in seg]
    check("W-5", bool(seg) and not bare and not stripped,
          f"裸命令/围栏 {bare or '零'} · 剥离残留 {stripped or '零'}")

    reach = [a for a in ("内联验证", "靶机事实", "实弹复验") if a in text]
    check("W-6", bool(reach), f"R-REACH 锚 {reach or '缺'}")

    diff = subprocess.run(["git", "diff", "--name-only", "main...HEAD"],
                          capture_output=True, text=True).stdout.split()
    outside = [p for p in diff if not p.startswith(ALLOWED)]
    check("W-7", not outside, f"改动面越界 {outside or '零'}")

    proc = subprocess.run([sys.executable, str(GATE), "gate", "--wave", "W2", "--phase", "post"],
                          capture_output=True, text=True)
    check("W-8", proc.returncode == 0,
          f"S3′ gate post rc={proc.returncode} · {(proc.stdout.strip().splitlines() or [''])[-1][:90]}")

    print(f"SUMMARY: {8 - len(failures)}/8 PASS")
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
