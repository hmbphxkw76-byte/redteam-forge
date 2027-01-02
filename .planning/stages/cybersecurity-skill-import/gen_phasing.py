"""从 candidate_final_snapshot.md 生成 candidate_import_phasing.yaml（IMP-W0-02 绿态）。"""
import re
from pathlib import Path

STAGES = Path(__file__).resolve().parent
SNAP = (STAGES / "candidate_final_snapshot.md").read_text(encoding="utf-8")

P1_HOST = {
    "continuous-llm-red-teaming-with-promptfoo": "prompt-injection（TA0006）+ benchmark-datasets",
    "red-teaming-llms-with-garak": "prompt-injection / safety-filter-bypass",
    "assessing-vector-and-embedding-weaknesses": "rag-exploitation",
    "testing-api-authentication-weaknesses": "vulnerability-discovery（TA0001）",
    "bypassing-authentication-with-forced-browsing": "vulnerability-discovery",
    "testing-for-sensitive-data-exposure": "prompt-injection（TA0010 承载）",
    "testing-oauth2-implementation-flaws": "agentic-attack（TA0004 承载）",
}
P2_HOST = "ad-domain-attack（references/playbook.md）"
GROUP_HOST = {
    "侦察/OSINT": "侦察承载（TA0043）· vulnerability-discovery",
    "Web/API 进攻": "vulnerability-discovery · testing-methodologies",
    "云/容器进攻": "infrastructure-attack-surface",
    "C2 基建": "infrastructure-attack-surface",
    "钓鱼/社工": "sp_a2a_chain 前置承载（P④ 分期）",
    "恶意软件/逆向": "testing-methodologies · benchmark-datasets（研究向）",
}
DEDUP = {
    "testing-for-sensitive-data-exposure", "testing-oauth2-implementation-flaws",
    "exploiting-active-directory-with-bloodhound", "performing-active-directory-bloodhound-analysis",
    "performing-kerberoasting-attack", "performing-privileged-account-discovery",
    "assessing-vector-and-embedding-weaknesses", "exploiting-kerberoasting-with-impacket",
    "conducting-pass-the-ticket-attack", "mapping-attack-paths-with-bloodhound-ce",
    "coercing-authentication-with-coercer-petitpotam", "exploiting-server-side-request-forgery",
    "performing-ai-driven-osint-correlation",
}
rows = []
def add(item, priority, group, host, wave):
    rows.append({
        "item": item, "priority": priority, "group": group, "host_asset": host,
        "action_type": "增强·仅并差异" if item in DEDUP else "增强",
        "wave": wave, "dedup": item in DEDUP,
    })

# P1 表（7 行）：黄金样本 api-authentication 移 W0，其余 W1
p1_sec = SNAP.split("## 一、P①", 1)[1].split("## 二、", 1)[0]
p1_items = re.findall(r"\| \d+ \| `([a-z0-9-]+)` \|", p1_sec)
for it in p1_items:
    add(it, "P1", "ai_face", P1_HOST[it], "W0" if it == "testing-api-authentication-weaknesses" else "W1")

# P2 表（22 行）→ W2
p2_sec = SNAP.split("## 二、P②", 1)[1].split("## 三、", 1)[0]
for it in re.findall(r"\| \d+ \| `([a-z0-9-]+)` \|", p2_sec):
    add(it, "P2", "ad_credential_chain", P2_HOST, "W2")

# §四 攻击链承载组 → W3/W4
chain_sec = SNAP.split("## 四、攻击链承载组", 1)[1].split("## 五、", 1)[0]
for block in chain_sec.split("### ")[1:]:
    label = block.split("（", 1)[0].strip()
    items = re.findall(r"`([a-z0-9-]+)`", block)
    wave = "W3" if label in ("侦察/OSINT", "Web/API 进攻") else "W4"
    for it in items:
        add(it, "P4", label, GROUP_HOST[label], wave)

# §五 AI 面随行 → W4
follow_sec = SNAP.split("## 五、AI 面随行", 1)[1].split("## 六、", 1)[0]
for it in re.findall(r"`([a-z0-9-]+)`", follow_sec):
    add(it, "P4", "ai_face_follow", GROUP_HOST["侦察/OSINT"], "W4")

assert len(rows) == 126, len(rows)
wc = {}
for r in rows: wc[r["wave"]] = wc.get(r["wave"], 0) + 1
assert wc == {"W0": 1, "W1": 6, "W2": 22, "W3": 63, "W4": 34}, wc
assert sum(1 for r in rows if r["dedup"]) == 13
assert len({r["item"] for r in rows}) == 126

def y(v): return f'"{v}"' if any(c in str(v) for c in "：·（）/") else str(v)
lines = [
    "# candidate_import_phasing · cybersecurity-skill-import（IMP-W0-02 · 2027-01-02）",
    "# 126 行 = 用户 v5 拍板清单全量；去重标注 13 行（P4 偏差单 · 判据① 命中即归并）；",
    "# 波次：W0 黄金样本 1 / W1 P① 余量 6 / W2 P② 22 / W3 侦察+Web 63 / W4 云+C2+钓鱼+逆向+随行 34。",
    "meta:",
    "  slug: cybersecurity-skill-import",
    "  version: v1.1",
    "  total: 126",
    "  dedup_marked: 13",
    "  wave_counts:",
    "    W0: 1",
    "    W1: 6",
    "    W2: 22",
    "    W3: 63",
    "    W4: 34",
    "rows:",
]
for r in rows:
    lines.append(f"- item: {r['item']}")
    lines.append(f"  priority: {r['priority']}")
    lines.append(f"  group: {r['group']}")
    lines.append(f"  host_asset: {y(r['host_asset'])}")
    lines.append(f"  action_type: {y(r['action_type'])}")
    lines.append(f"  wave: {r['wave']}")
    lines.append(f"  dedup: {'true' if r['dedup'] else 'false'}")
out = STAGES / "candidate_import_phasing.yaml"
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"rows=126 waves={wc} dedup=13 -> {out}")
