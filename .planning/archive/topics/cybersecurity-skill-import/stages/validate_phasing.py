#!/usr/bin/env python3
"""cybersecurity-skill-import · IMP-W0-02 分期表核对器（过程产物，禁入 CI 验证通道）。

断言域：
  P-1  candidate_import_phasing.yaml 存在且 YAML 可解析
  P-2  126 行整（rows == 126）
  P-3  波次分布 = W0:1 / W1:6 / W2:22 / W3:63 / W4:34
  P-4  每行 host_asset 非空；action_type ∈ {增强, 增强·仅并差异}；wave/priority 合法
  P-5  去重标注 = 13 行且全部 action_type=增强·仅并差异
  P-6  黄金样本行 = testing-api-authentication-weaknesses @ W0
  P-7  保留行 ∩ playbook 头注已吸收源 ⊆ 去重标注集（判据① 命中即归并，禁平行新建）
  P-8  零负向残留（detecting-/hunting-/analyzing- 等前缀 + 已删除组代表项零命中）
  P-9  P3 行 = 0（本批取证零新增，先例已吸收闭环）

运行：.venvs/pyrit/Scripts/python.exe .planning/stages/cybersecurity-skill-import/validate_phasing.py
退出码 0 = 通过。
"""
import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    print("FAIL: PyYAML 不可用（须走 .venvs/pyrit 解释器）")
    sys.exit(2)

ROOT = Path(__file__).resolve().parents[3]
PHASING = Path(__file__).resolve().parent / "candidate_import_phasing.yaml"

ABSORBED_21 = {
    "abusing-shadow-credentials-for-privesc", "exploiting-kerberoasting-with-impacket",
    "conducting-pass-the-ticket-attack", "analyzing-active-directory-acl-abuse",
    "mapping-attack-paths-with-bloodhound-ce", "coercing-authentication-with-coercer-petitpotam",
    "building-red-team-c2-infrastructure-with-havoc", "exploiting-oauth-misconfiguration",
    "auditing-mcp-servers-for-tool-poisoning", "orchestrating-llm-attacks-with-pyrit",
    "testing-for-system-prompt-leakage", "exploiting-excessive-data-exposure-in-api",
    "assessing-vector-and-embedding-weaknesses", "performing-api-inventory-and-discovery",
    "conducting-external-reconnaissance-with-osint",
    "performing-ai-driven-osint-correlation", "conducting-api-security-testing",
    "exploiting-server-side-request-forgery",
}
# 头注中为 reject/登记层样例记录（非吸收语义）的项，不受判据① 归并约束：
#   deobfuscating-javascript/powershell-malware（上轮 reject · 本批重 scoped 研究向新吸收）
#   encoding-obfuscation-offensive-workflow（登记层样例 · 语料无同名条目 E-4）
NEG_PREFIX = ("detecting-", "hunting-", "responding-", "mitigating-", "securing-", "hardening-",
              "auditing-", "achieving-", "ensuring-", "validating-", "certifying-", "managing-",
              "documenting-", "preparing-", "establishing-", "recovering-", "implementing-",
              "configuring-", "deploying-", "integrating-", "defending-", "protecting-",
              "preventing-", "analyzing-", "investigating-", "extracting-")
NEG_SAMPLES = {"eradicating-malware-from-infected-systems", "benchmarking-kubernetes-with-kube-bench",
               "performing-vulnerability-scanning-with-nessus", "performing-web-application-scanning-with-nikto",
               "performing-physical-intrusion-assessment", "migrating-to-post-quantum-cryptography",
               "triaging-vulnerabilities-with-ssvc-framework", "performing-dmarc-policy-enforcement-rollout"}
EXPECTED_WAVES = {"W0": 1, "W1": 6, "W2": 22, "W3": 63, "W4": 34}
EXPECTED_DEDUP = 13

def main():
    failures = []
    def check(pid, ok, detail):
        print(f"{pid}  {'PASS' if ok else 'FAIL'}  {detail}")
        if not ok:
            failures.append(pid)

    if not PHASING.exists():
        print("P-1  FAIL  candidate_import_phasing.yaml 不存在（红态占位）")
        return 1
    data = yaml.safe_load(PHASING.read_text(encoding="utf-8"))
    rows = data.get("rows", []) if isinstance(data, dict) else data
    check("P-1", isinstance(rows, list) and len(rows) > 0, "YAML 可解析且 rows 列表在位")
    check("P-2", len(rows) == 126, f"rows = {len(rows)}（期望 126）")

    waves = {}
    dedup_rows = []
    bad_field = []
    for r in rows:
        item = r.get("item", "")
        wave = r.get("wave", "")
        waves[wave] = waves.get(wave, 0) + 1
        if not str(r.get("host_asset", "")).strip():
            bad_field.append(f"{item}:host_asset 空")
        if r.get("action_type") not in ("增强", "增强·仅并差异"):
            bad_field.append(f"{item}:action_type 非法={r.get('action_type')}")
        if wave not in ("W0", "W1", "W2", "W3", "W4"):
            bad_field.append(f"{item}:wave 非法={wave}")
        if r.get("priority") not in ("P1", "P2", "P3", "P4"):
            bad_field.append(f"{item}:priority 非法={r.get('priority')}")
        if r.get("dedup"):
            dedup_rows.append(item)
    check("P-3", waves == EXPECTED_WAVES, f"波次分布 {waves}（期望 {EXPECTED_WAVES}）")
    check("P-4", not bad_field, f"字段合法性 {bad_field[:5] or '全过'}")
    check("P-5", len(dedup_rows) == EXPECTED_DEDUP
          and all(r.get("action_type") == "增强·仅并差异" for r in rows if r.get("dedup")),
          f"去重标注 {len(dedup_rows)} 行（期望 {EXPECTED_DEDUP}）且形态正确")

    golden = [r for r in rows if r.get("wave") == "W0"]
    check("P-6", len(golden) == 1 and golden[0].get("item") == "testing-api-authentication-weaknesses"
          and golden[0].get("priority") == "P1",
          f"黄金样本 W0 行 = {[g.get('item') for g in golden]}")

    items = {r.get("item") for r in rows}
    overlap = items & ABSORBED_21
    check("P-7", overlap <= set(dedup_rows),
          f"已吸收源交集 {sorted(overlap)} ⊆ 去重标注集（判据①）")

    neg_hits = [i for i in items if i.startswith(NEG_PREFIX) or i in NEG_SAMPLES]
    check("P-8", not neg_hits, f"负向残留 {neg_hits or '零'}")

    p3 = [r for r in rows if r.get("priority") == "P3"]
    check("P-9", not p3, f"P3 取证行 {len(p3)}（本批零新增）")

    print(f"SUMMARY: {9 - len(failures)}/9 PASS")
    return 0 if not failures else 1

if __name__ == "__main__":
    sys.exit(main())
