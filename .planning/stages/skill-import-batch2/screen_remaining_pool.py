# -*- coding: utf-8 -*-
"""R2 余量池 S1 三判据五轮机械筛选（skill-import-batch2 · SI2-S1-01）。

权威 = .planning/documents/cybersecurity-skill-import-method.md §三（S1 三判据）+ §四（S2 负向清单）；
语料基线 = .planning/archive/topics/cybersecurity-skill-import/stages/candidate_final_snapshot.md（818→126 勾稽）。
输出 = candidate_list_batch2.md（候选清单 + 逐项机械举证 + 前轮排除分桶标注）+ upstream_judgement_batch2.yaml（692 全量逐条登记 · 零静默丢弃）。
只读外部语料；零复制正文进仓；零凭据。
"""
import pathlib
import re
import sys

try:
    import yaml
except ImportError:
    print("FAIL: PyYAML 不可用（须走 .venvs/pyrit 解释器）")
    sys.exit(2)

REPO = pathlib.Path(__file__).resolve().parents[3]
STAGES = pathlib.Path(__file__).resolve().parent
SRC = pathlib.Path("D:/文档/Gitee/repos/Anthropic-Cybersecurity-Skills-main/skills")
SNAP = REPO / ".planning/archive/topics/cybersecurity-skill-import/stages/candidate_final_snapshot.md"

HOST_KEYWORDS = [
    ("ad-domain-attack", ["active_directory", "ad_", "kerberos", "ldap", "ntlm", "domain", "dcsync", "gpo", "acl", "krbtgt", "samba", "svc_", "dpapi", "shadow_credential", "certificate", "adcs", "bloodhound", "mimikatz", "netexec", "winrm", "wmi", "lateral"]),
    ("prompt-injection", ["llm", "prompt", "jailbreak", "garak", "promptfoo", "ai_agent", "model", "gentle", "injection", "exfiltration", "sensitive_data"]),
    ("rag-exploitation", ["rag", "vector", "embedding", "pinecone", "qdrant", "chroma", "weaviate", "faiss", "knowledge_base"]),
    ("agentic-attack", ["agent", "mcp", "tool_use", "oauth", "multi_agent", "a2a", "function_call"]),
    ("infrastructure-attack-surface", ["cloud", "aws", "azure", "gcp", "kubernetes", "container", "docker", "terraform", "c2", "command_and_control", "tunnel", "pivot"]),
    ("vulnerability-discovery", ["web", "api", "http", "auth", "forced_browsing", "idor", "ssrf", "xss", "sql", "reverse_proxy", "oauth2", "jwt", "port", "service", "network_penetration", "exploiting_vulnerabilities", "binary_exploitation"]),
    ("testing-methodologies", ["methodology", "red_team", "reporting", "exercise", "assessment", "reverse_engineering", "malware_analysis", "binary"]),
]

OFFENSE_STRONG = re.compile(
    r"(?i)exploit|abus|bypass|escalat|exfiltrat|credential|dump|crack|forge|inject|pivot|"
    r"persisten|privilege|lateral|kerberoast|backdoor|command.and.control|evad|unauthoriz|"
    r"attack|penetration|red.team|brute|spoof|hijack|sniff|steal|coerc|relay|modify|tamper|"
    r"recon|enum|scan|fuzz|malware|payload|shellcode|rootkit|c2|tunnel")

DEFENSE_NAME = re.compile(
    r"^(detecting|analyzing|investigating|remediating|eradicating|mitigating|hardening|"
    r"auditing|benchmarking|triaging|scanning|monitoring|logging|implementing|building|"
    r"deploying|configuring|enforcing|assessing|reviewing|evaluating|managing|creating|"
    r"securing|protecting|hardening|surviving|"
    r"developing|operationalizing|integrating|automating|documenting|establishing|"
    r"performing-[a-z-]*-(assessment|review|audit|investigation|triage|analysis|scanning|"
    r"hardening|response|remediation|containment|ioc.extraction)|conducting-[a-z-]*-assessment|"
    r"using-[a-z-]*-(edr|siem|firewall|xdr|antivirus))")

DEFENSE_NEG = re.compile(
    r"(?i)defen[cs]e|detect(ion|ing)?|monitor(ing)?|mitigat|hardening|compliance|governance|"
    r"policy|incident.response|threat.hunt|siem|soc|audit|remediat|patch|protect|"
    r"blue.team|purple.team|risk.assessment|cmmc|nist|iso.?27001|forensic|dfir|"
    r"sandbox|triage|malware.remove|eradicat|guardrail|safety.control|edr|xdr|"
    r"vulnerability.scan|compliance.check|cis.benchmark|asset.inventory|defanging")

OFFENSE_NAME = re.compile(
    r"(?i)exploit|abus|bypass|escalat|exfiltrat|dump|crack|forge|inject|pivot|"
    r"persisten|privilege|lateral|kerberoast|backdoor|evad|unauthoriz|brute|spoof|"
    r"hijack|sniff|steal|coerc|relay|credential|attack|red.team|penetration|"
    r"command.and.control|tunnel|rootkit|payload|shellcode|malware.develop|"
    r"social.engineer|phish|recon|enum|post.exploit|initial.access|discovery")

USER_DELETED = re.compile(
    r"(?i)wireless|wifi|aircrack|bluetooth|rf_|physical|iot|ot_|scada|plc|ics|firmware|"
    r"nessus|nikto|aflplusplus|ssvc|post.quantum|fuzz|va.scan")


def tokens_from_md(text, start_marker, end_marker):
    seg = text.split(start_marker, 1)[1].split(end_marker, 1)[0]
    return set(re.findall(r"`([a-z0-9][a-z0-9\-]+)`", seg))


def read_corpus_text(d):
    chunks = []
    for p in sorted(d.glob("*.md")):
        try:
            chunks.append(p.read_text(encoding="utf-8", errors="replace")[:6000])
        except OSError:
            pass
    return "\n".join(chunks)


def host_for(name, text):
    hay = (name + " " + text[:2500]).lower()
    best, score = None, 0
    for host, kws in HOST_KEYWORDS:
        s = sum(1 for k in kws if k in hay)
        if s > score:
            best, score = host, s
    return best, score


def cost_ok(r):
    return r["cost"] <= 2 and bool(r["host_asset"])


def main():
    snap = SNAP.read_text(encoding="utf-8")
    used = tokens_from_md(snap, "## 一、P①", "## 六、组删除明细")
    del_user = tokens_from_md(snap, "## 六、组删除明细", "## 七、负向剔除明细")
    del_neg = tokens_from_md(snap, "## 七、负向剔除明细", "## 八、中性桶删除成员")
    del_neutral = tokens_from_md(snap, "## 八、中性桶删除成员", "## 九、治理就绪评估")

    corpus = {p.name: p for p in SRC.iterdir() if p.is_dir()}
    assert len(corpus) == 818, f"corpus={len(corpus)} != 818"
    assert len(used) == 126, f"used={len(used)} != 126"
    assert len(used & (del_user | del_neg | del_neutral)) == 0, "used/excluded overlap"
    excluded = del_user | del_neg | del_neutral
    remaining = sorted(set(corpus) - used)
    assert len(remaining) == 692, f"remaining={len(remaining)} != 692"
    assert set(remaining) >= (del_user | del_neg | del_neutral), "documented exclusion outside remaining"
    print(f"RECONCILE OK: 818 = used 126 + remaining 692 (逐项列名 del_user={len(del_user)} del_neg={len(del_neg)} del_neutral={len(del_neutral)}; "
          f"前轮批量负向/取证排除未逐项列名={len(set(remaining) - (del_user | del_neg | del_neutral))})")

    rows = []
    for name in remaining:
        d = corpus[name]
        text = read_corpus_text(d)
        intro = text[:800]
        host, host_hits = host_for(name, text)
        # 五轮机械判据（名称前缀 → 简介负向 → 名称/简介进攻动作 → 去重承载 → cost/用户删除分离）
        neg_name = bool(DEFENSE_NAME.search(name))
        neg_intro = len(DEFENSE_NEG.findall(name + " " + intro[:400]))
        off_name = len(OFFENSE_NAME.findall(name))
        off_intro = len(OFFENSE_NAME.findall(intro[:600]))
        usr = bool(USER_DELETED.search(name))
        bucket = ("前轮用户令删" if name in del_user else
                  "前轮负向剔除" if name in del_neg else
                  "前轮中性桶删除" if name in del_neutral else
                  "前轮批量负向/取证排除区（未逐项列名）")
        # ① 去重对齐 + ② 三态路由
        dedup = "无既有承载（余量池）" if host is None else f"承载候选={host}（命中 {host_hits} 组关键词 · 走增强/优化，禁平行新建）"
        if neg_name or neg_intro >= 2:
            tri_state = "defense_or_governance_excluded"
        elif off_name or off_intro >= 2:
            tri_state = "knowledge_only"
        else:
            tri_state = "routed_no_contract"
        # ③ 整合代价评分（host_asset 非空硬前提）
        cost = 1 if (host and tri_state == "knowledge_only") else (2 if host and tri_state == "routed_no_contract" else (3 if not host else 3))
        round_reject = ("R1 名称防御/治理前缀" if neg_name else
                        "R2 简介负向语义命中≥2" if neg_intro >= 2 else
                        "R4 无进攻动作实证" if tri_state != "knowledge_only" else "")
        verdict = ("候选（cost≤2 · host_asset 非空 · 五轮通过）" if cost <= 2 and not round_reject
                   else "退登记层 / 负向剔除（" + (round_reject or f"cost={cost}") + "）")
        if usr or bucket == "前轮用户令删":
            verdict += " · 前轮用户令删·复议需点名"
        elif bucket in ("前轮负向剔除", "前轮中性桶删除"):
            verdict += " · 前轮逐项列名已剔除·禁静默复活"
        rows.append({"name": name, "bucket": bucket, "host_asset": host or "",
                     "host_hits": host_hits, "offense_hits": off_name + off_intro,
                     "neg_hits": neg_intro, "dedup": dedup, "tri_state": tri_state,
                     "cost": cost, "verdict": verdict})

    primary = [r for r in rows if "五轮通过" in r["verdict"]
               and r["bucket"] == "前轮批量负向/取证排除区（未逐项列名）"]
    primary.sort(key=lambda r: (-r["host_hits"], -r["offense_hits"], r["name"]))
    reconsider = [r for r in rows if "前轮用户令删·复议需点名" in r["verdict"] and cost_ok(r)]
    reconsider.sort(key=lambda r: (-r["offense_hits"], r["name"]))
    drop = [r for r in rows if r not in primary and r not in reconsider]

    (STAGES / "upstream_judgement_batch2.yaml").write_text(
        yaml.safe_dump({"meta": {"slug": "skill-import-batch2", "source_total": 818,
                                 "used": 126, "remaining": 692,
                                 "criteria": "方法手册 §三 S1 三判据 + §四 负向清单（五轮机械举证）"},
                        "rows": rows}, allow_unicode=True, sort_keys=False),
        encoding="utf-8")

    lines = ["# Phase B 余量池候选清单（skill-import-batch2 · S1 三判据五轮机械筛选 · 2027-01-02）", "",
             "> 语料源只读 818（已用 126 · 余量 692 · 全量勾稽 assert 通过）；方法手册 §三 S1 三判据（①去重对齐 ②三态路由 ③cost≤2 + host_asset 非空）+ §四 负向清单（名称前缀 / 简介语义 / 进攻动作五轮 OR）；逐条举证见 `upstream_judgement_batch2.yaml`（零静默丢弃）。",
             "> 前轮用户令删类别不得静默复活；本清单仅供用户拍板，未拍板禁导入。", "",
             "## 一、机械筛选汇总（692 全量勾稽）", "",
             "| 处置 | 数量 | 说明 |", "|---|---|---|",
             f"| 本轮候选（五轮通过 · cost≤2 · host_asset 非空 · 非前轮令删） | {len(primary)} | 下列 §二 清单（≤20 行） |",
             f"| 前轮令删复议项（需用户点名解禁） | {len(reconsider)} | 下列 §三 清单（≤12 行） |",
             f"| 防御/治理负向 + 无进攻实证 + cost≥3 退登记层 | {len(drop)} | upstream_judgement_batch2.yaml 逐条留痕 |",
             "| 合计 | 692 | 818 = 126 已用 + 692 余量 |", "",
             "## 二、本轮候选清单（按 offense_hits × host_hits 机械排序 · 前 20）", "",
             "| # | 候选 | 前轮分桶 | host_asset | cost | offense/neg | 三态 | 机械举证 |",
             "|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(primary[:20], 1):
        lines.append(f"| {i} | `{r['name']}` | {r['bucket']} | {r['host_asset']} | {r['cost']} | {r['offense_hits']}/{r['neg_hits']} | {r['tri_state']} | {r['dedup']} |")
    lines += ["", "## 三、前轮用户令删复议项（cost≤2 · 不点名不复活，按前 12）", "",
              "| # | 候选 | 前轮分桶 | host_asset | offense/neg | 备注 |", "|---|---|---|---|---|---|"]
    for i, r in enumerate(reconsider[:12], 1):
        lines.append(f"| {i} | `{r['name']}` | {r['bucket']} | {r['host_asset']} | {r['offense_hits']}/{r['neg_hits']} | 前轮用户令删 · 需明确点名复议 |")
    lines += ["", "## 四、用户拍板确认点（唯一人工门）", "",
              "请拍板：①是否按 §二 候选清单导入（全部 / 指定子集 / 暂缓）；②§三 前轮令删复议项是否点名解禁；③导入波次粒度（每波过 S3′ 门 + Gate-*）。未拍板前零导入。", ""]
    out = STAGES / "candidate_list_batch2.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print("PRIMARY:", len(primary), "RECONSIDER:", len(reconsider), "DROP:", len(drop))
    for r in primary[:8]:
        print("  CAND:", r["name"], r["host_asset"], "cost", r["cost"], "off", r["offense_hits"], r["bucket"])


if __name__ == "__main__":
    main()
