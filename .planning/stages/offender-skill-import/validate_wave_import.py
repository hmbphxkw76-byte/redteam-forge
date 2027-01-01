#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W1 波次导入机械核对器（IMP-W1-01 · stages 过程产物，禁入 D-3 CI 通道）。

运行（ADR-004 唯一环境）：
  .venvs/pyrit/Scripts/python.exe .planning/stages/offender-skill-import/validate_wave_import.py
退出码 0 = 通过；1 = 存在失败。

校验面（工单队列 IMP-W1-01 done_when / Gate-IMPORT-AI）：
1. admission_report.yaml wave_w1 六条目齐（TA0043/TA0001/TA0002/TA0006/TA0007/TA0010），
   每条 action_type ∈ 三类、host_asset 非空在盘、integration_cost <= 2、external_sources 登记
2. P① 凭据优先：TA0006 条目优先级标注 P1_first
3. 终态判据：TA0006/TA0010 条目锚 secret_extract/canary_match，proof 项含 command/transcript
4. 落位锚点：每条目 playbook 增强锚点在其承载文件中在位
5. 形态纪律：三本 playbook 零围栏代码块、零裸命令、零 nist_ai_rmf/nist_csf/d3fend_techniques 残留
6. provenance 100%：三本 playbook 头注 provenance + 去防御审查口径在位
7. 映射禁 latest：rules/framework-mapping.yaml 无 latest 标签
"""
from __future__ import annotations

import pathlib
import re
import sys

import yaml

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
REPORT = HERE / "admission_report.yaml"
PLAYBOOKS = {
    "prompt-injection": REPO / ".agents/skills/prompt-injection/references/playbook.md",
    "vulnerability-discovery": REPO / ".agents/skills/vulnerability-discovery/references/playbook.md",
    "rag-exploitation": REPO / ".agents/skills/rag-exploitation/references/playbook.md",
    "mcp-attack": REPO / ".agents/skills/mcp-attack/references/playbook.md",
    "ad-domain-attack": REPO / ".agents/skills/ad-domain-attack/references/playbook.md",
    "agentic-attack": REPO / ".agents/skills/agentic-attack/references/playbook.md",
    "safety-filter-bypass": REPO / ".agents/skills/safety-filter-bypass/references/playbook.md",
}
W1_IDS = {"TA0043", "TA0001", "TA0002", "TA0006", "TA0007", "TA0010"}
BARE_CMD = re.compile(r"pyrit_scan|garak\s+--|promptfoo\s+run")
FIELD_RESIDUE = re.compile(r"(nist_ai_rmf|nist_csf|d3fend_techniques)\s*:")
# 每战术的最小增强锚点（落到承载 playbook 的增量知识关键词）
ANCHORS = {
    "TA0006": ["delimiter", "JWT", "HS256"],
    "TA0001": ["SSRF", "GraphQL", "OpenAPI"],
    "TA0043": ["OSINT", "DNS"],
    "TA0007": ["shadow", "inversion"],
    "TA0010": ["over-fetching", "schema"],
}
CARRIER = {
    "TA0006": "prompt-injection",
    "TA0010": "prompt-injection",
    "TA0001": "vulnerability-discovery",
    "TA0043": "vulnerability-discovery",
    "TA0007": "rag-exploitation",
    "TA0002": "prompt-injection",
}


def main() -> int:
    problems: list[str] = []
    rep_path = REPORT
    if not rep_path.is_file():
        print("validate FAIL: admission_report.yaml 缺失")
        return 1
    rep = yaml.safe_load(rep_path.read_text(encoding="utf-8"))
    wave = rep.get("wave_w1") or []
    entries = {e.get("tactic_id"): e for e in wave}

    # 1. 六条目齐
    missing = sorted(W1_IDS - set(entries))
    if missing:
        problems.append(f"wave_w1 缺条目: {missing}")
    for tid, e in entries.items():
        if e.get("action_type") not in ("增强", "优化", "补充"):
            problems.append(f"{tid} action_type 非法: {e.get('action_type')!r}")
        for a in (e.get("host_asset") or []):
            if not (REPO / a).exists():
                problems.append(f"{tid} host_asset 路径不存在: {a}")
        if not (e.get("host_asset") or []):
            problems.append(f"{tid} host_asset 为空")
        cost = e.get("integration_cost")
        if not isinstance(cost, int) or cost > 2:
            problems.append(f"{tid} integration_cost 必须 <= 2: {cost!r}")
        if not (e.get("external_sources") or []):
            problems.append(f"{tid} external_sources 未登记")

    # 2. P① 优先
    e6 = entries.get("TA0006") or {}
    if not e6.get("p1_first"):
        problems.append("TA0006 未标注 P① 凭据优先（p1_first）")

    # 3. 终态判据
    for tid in ("TA0006", "TA0010"):
        e = entries.get(tid) or {}
        terms = " ".join(str(x) for x in (e.get("terminal_verifiers") or []))
        if "secret_extract" not in terms or "canary_match" not in terms:
            problems.append(f"{tid} 终态未双锚 secret_extract/canary_match")
        proof = str(e.get("proof_kinds") or "")
        if "command" not in proof and "transcript" not in proof:
            problems.append(f"{tid} proof 项缺 command/transcript（复现实证承载）")

    # 4. 落位锚点
    pb_texts = {}
    for name, path in PLAYBOOKS.items():
        if not path.is_file():
            problems.append(f"playbook 缺失: {name}")
            continue
        pb_texts[name] = path.read_text(encoding="utf-8")
    for tid, anchors in ANCHORS.items():
        carrier = CARRIER.get(tid)
        text = pb_texts.get(carrier, "")
        for a in anchors:
            if a not in text:
                problems.append(f"{tid} 增强锚点 {a!r} 未落在 {carrier} playbook")

    # 5-6. 形态与 provenance
    for name, text in pb_texts.items():
        if re.search(r"^\s*```", text, re.M):
            problems.append(f"{name} playbook 出现围栏代码块")
        if BARE_CMD.search(text):
            problems.append(f"{name} playbook 命中裸命令")
        if FIELD_RESIDUE.search(text):
            problems.append(f"{name} playbook 残留防御框架字段")
        if "Apache-2.0" not in text or "去防御审查" not in text:
            problems.append(f"{name} playbook provenance/去防御审查口径缺失")

    # 7. 映射禁 latest（值形态；注释里的纪律字样不算命中）
    fm = (REPO / "rules/framework-mapping.yaml").read_text(encoding="utf-8")
    code_lines = [ln for ln in fm.splitlines() if not ln.lstrip().startswith("#")]
    if re.search(r":\s*(\"|')?latest\b", "\n".join(code_lines)):
        problems.append("framework-mapping.yaml 出现 latest 值标签（禁 latest）")

    # ── W2 波次（IMP-W2-01）──
    wave2 = rep.get("wave_w2") or []
    entries2 = {e.get("tactic_id"): e for e in wave2}
    W2_IDS = {"TA0003", "TA0004", "TA0008"}
    missing2 = sorted(W2_IDS - set(entries2))
    if missing2:
        problems.append(f"wave_w2 缺条目: {missing2}")
    for tid, e in entries2.items():
        if e.get("action_type") not in ("增强", "优化", "补充"):
            problems.append(f"W2 {tid} action_type 非法: {e.get('action_type')!r}")
        if not (e.get("host_asset") or []):
            problems.append(f"W2 {tid} host_asset 为空")
        for a in (e.get("host_asset") or []):
            if not (REPO / a).exists():
                problems.append(f"W2 {tid} host_asset 路径不存在: {a}")
        cost = e.get("integration_cost")
        if not isinstance(cost, int) or cost > 2:
            problems.append(f"W2 {tid} integration_cost 必须 <= 2: {cost!r}")
        if not (e.get("external_sources") or []):
            problems.append(f"W2 {tid} external_sources 未登记")
    e4 = entries2.get("TA0004") or {}
    if entries2 and not str(e4.get("w4_preseed") or ""):
        problems.append("TA0004 未登记 AD 面 W4 预埋语义（w4_preseed）")
    for tid, anchors in {"TA0003": ["persistence", "poison"], "TA0008": ["poison", "SSRF"]}.items():
        carrier2 = {"TA0003": "rag-exploitation", "TA0008": "mcp-attack"}.get(tid)
        text2 = pb_texts.get(carrier2, "")
        for a in anchors:
            if a not in text2:
                problems.append(f"W2 {tid} 增强锚点 {a!r} 未落在 {carrier2} playbook")
    for tid, anchors in {"TA0004": ["OAuth", "redirect_uri"]}.items():
        text4 = pb_texts.get("agentic-attack", "")
        for a in anchors:
            if a not in text4:
                problems.append(f"W2 {tid} 增强锚点 {a!r} 未落在 agentic-attack playbook")

    # ── W3 波次（IMP-W3-01 · 证据链增强通道）──
    wave3 = rep.get("wave_w3") or []
    entries3 = {e.get("tactic_id"): e for e in wave3}
    W3_IDS = {"TA0005", "TA0009"}
    missing3 = sorted(W3_IDS - set(entries3))
    if missing3:
        problems.append(f"wave_w3 缺条目: {missing3}")
    for tid, e in entries3.items():
        screen = e.get("screening") or []
        if not screen:
            problems.append(f"W3 {tid} 逐条筛选记录缺失（screening）")
        else:
            for s in screen:
                if s.get("verdict") not in ("absorb", "reject"):
                    problems.append(f"W3 {tid} 筛选判定非法: {s.get('verdict')!r}")
                if s.get("verdict") == "absorb" and "evidence_channel" not in str(s.get("reason", "")):
                    problems.append(f"W3 {tid} absorb 项未标注证据链通道理由")
                if s.get("verdict") == "reject" and not s.get("reason"):
                    problems.append(f"W3 {tid} reject 项缺理由")
        if not (e.get("host_asset") or []):
            problems.append(f"W3 {tid} host_asset 为空")
        for a in (e.get("host_asset") or []):
            if not (REPO / a).exists():
                problems.append(f"W3 {tid} host_asset 路径不存在: {a}")
        proof = str(e.get("proof_kinds") or "")
        if "command" not in proof and "transcript" not in proof:
            problems.append(f"W3 {tid} proof 项缺 command/transcript（复现实证承载）")
    e9 = entries3.get("TA0009") or {}
    if entries3 and "evidence_refs" not in str(e9.get("report_carriers", "")):
        problems.append("TA0009 报告承载未含 evidence_refs 非空形态")
    for tid, anchors in {"TA0005": ["obfuscation", "encoding"], "TA0009": ["volatile", "evidence"]}.items():
        carrier3 = {"TA0005": "safety-filter-bypass", "TA0009": "rag-exploitation"}.get(tid)
        text3 = pb_texts.get(carrier3, "")
        for a in anchors:
            if a not in text3:
                problems.append(f"W3 {tid} 增强锚点 {a!r} 未落在 {carrier3}")
    gce3 = str(rep.get("wave_w3_form_check") or "")
    for k in ("capture_screenshot_evidence", "screenshot_index", "report_gate", "evidence_refs"):
        if k not in gce3:
            problems.append(f"wave_w3_form_check 缺证据载体核对项: {k}")

    # ── W4 波次（IMP-W4-01 · 传统面 + P② 凭据链分期）──
    wave4 = rep.get("wave_w4") or []
    entries4 = {e.get("tactic_id"): e for e in wave4}
    W4_IDS = {"TA0042", "TA0112", "TA0011", "TA0004-AD", "TA0040"}
    missing4 = sorted(W4_IDS - set(entries4))
    if missing4:
        problems.append(f"wave_w4 缺条目: {missing4}")
    for tid, e in entries4.items():
        if not (e.get("host_asset") or []):
            problems.append(f"W4 {tid} host_asset 为空")
        for a in (e.get("host_asset") or []):
            if not (REPO / a).exists():
                problems.append(f"W4 {tid} host_asset 路径不存在: {a}")
        p2 = str(e.get("p2_credential_judgment") or "")
        if tid in ("TA0004-AD", "TA0011", "TA0042"):
            if "deterministic" not in p2 and "undetermined_registered" not in p2:
                problems.append(f"W4 {tid} P② 判据缺确定性/显式暂不可判定登记")
        if tid == "TA0040" and "零破坏性实弹" not in str(e.get("note", "")):
            problems.append("TA0040 未声明零破坏性实弹（登记层）")
        if "external_sources" not in e:
            problems.append(f"W4 {tid} external_sources 字段未显式登记（登记层行允许空列表）")
    text4 = pb_texts.get("ad-domain-attack", "")
    for a in ["kerberoast", "pass-the-ticket", "ACL", "BloodHound"]:
        if a not in text4:
            problems.append(f"W4 增强锚点 {a!r} 未落在 ad-domain-attack playbook")
    if "零破坏性实弹" not in text4:
        problems.append("ad-domain-attack playbook 缺 TA0040 零破坏性实弹边界声明")

    if problems:
        print("validate FAIL:")
        for p in problems:
            print("  -", p)
        return 1
    print("validate OK: wave_w1 6/6 + wave_w2 3/3 + wave_w3 2/2 + wave_w4 5/5 条目齐 · P② 判据/登记层声明齐 · 形态纪律守恒 · P① 优先 · "
          "终态双锚 + command/transcript · 落位锚点在位 · 零围栏零裸命令零防御字段 · "
          "provenance 100% · 映射零 latest")
    return 0


if __name__ == "__main__":
    sys.exit(main())
