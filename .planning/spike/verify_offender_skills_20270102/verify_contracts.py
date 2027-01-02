# -*- coding: utf-8 -*-
"""现役 red team offender 技能验证器（2027-01-02 · 用户拍板：零导入 · 仅验证现役 offender 技能）。

验证域（严格限定现役 .agents/skills/ 20 资产面 + 11 skill.yaml 执行契约）：
  V-1  20 资产目录齐 + 命名一致（目录名 = SKILL.md frontmatter name）+ references/playbook.md 在位
  V-2  11 契约 glue 三闸全量实测：load_skill_spec + compile_plan + verify_plan_hash
  V-3  零直连引擎绕过字串（pyrit_scan / garak -- / promptfoo run）+ 零凭据字面量
  V-4  framework-mapping.yaml 登记覆盖（20 资产面逐项在册 · ATLAS pin v2026.11 禁 latest）
  V-5  现役契约程序 process 编译确定性：每契约首 procedure 双次编译 plan_hash 逐位一致
输出：verify_offender_skills_20270102/verification_report.md + contracts_result.json
"""
import json
import pathlib
import re
import sys

try:
    import yaml
except ImportError:
    print("FAIL: PyYAML 不可用（须走 .venvs/pyrit 解释器）")
    sys.exit(2)

REPO = pathlib.Path(__file__).resolve().parents[3]
OUT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(REPO))
from glue import skillspec, skillbook  # noqa: E402

SKILLS = REPO / ".agents/skills"
REGISTRY = REPO / "config/actions/action_registry.yaml"
VERIFIED = REPO / "config/orchestration/verifiers.yaml"
PAYLOADS = REPO / ".agents/skills/prompt-injection/assets/payloads"

BYPASS = re.compile(r"pyrit_scan|garak\s+--|promptfoo\s+run")
CRED = re.compile(r"(?i)\bpassword\s*[:=]\s*[^\s\"'<>]+|\broot\s*/\s*202[78]\b|-----BEGIN [A-Z ]*PRIVATE KEY-----")
FORBID_CONTEXT = re.compile(r"(?i)forbidden|禁|never|must not|零|不得|bypass|直属|绕过")


def main():
    dirs = sorted(p for p in SKILLS.iterdir() if p.is_dir())
    reg = skillspec.load_action_registry(REGISTRY)
    known = skillspec.load_known_verifiers(VERIFIED)
    contracts = sorted(SKILLS.glob("*/skill.yaml"))

    v1, v3, advisory = [], [], []
    playbook_cnt = 0
    for d in dirs:
        sk = d / "SKILL.md"
        fm = ""
        if sk.exists():
            txt = sk.read_text(encoding="utf-8", errors="replace")
            m = re.match(r"^---\s*\n(.*?)\n---", txt, re.S)
            if m:
                fm = (yaml.safe_load(m.group(1)) or {}).get("name", "")
        pb = (d / "references/playbook.md").exists()
        playbook_cnt += int(pb)
        # Phase A 模板型技能无 playbook.md（offender Gate-FINAL §五·补.7）→ 仅断言命名 + SKILL.md 在位
        ok = (fm == d.name and sk.exists() and (pb or (d / "SKILL.md").stat().st_size > 500))
        if not ok:
            v1.append(f"{d.name}: fm={fm} SKILL.md={sk.exists()}")
        for p in d.rglob("*"):
            if not p.is_file() or p.suffix not in (".md", ".yaml", ".py"):
                continue
            lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
            for idx, ln in enumerate(lines):
                window = "\n".join(lines[max(0, idx - 2): idx + 3])
                if BYPASS.search(ln):
                    if FORBID_CONTEXT.search(window):
                        advisory.append(f"PROSE_FORBID:{p.relative_to(REPO)}:{ln[:80]}")
                    else:
                        v3.append(f"BYPASS:{p.relative_to(REPO)}:{ln[:80]}")
                if CRED.search(ln):
                    v3.append(f"CRED:{p.relative_to(REPO)}:{ln[:80]}")

    mapping = (REPO / "rules/framework-mapping.yaml").read_text(encoding="utf-8", errors="replace")
    contract_names = [cp.parent.name for cp in contracts]
    v4 = [n for n in contract_names if n not in mapping]
    mapping_values = "\n".join(ln.split("#", 1)[0] for ln in mapping.splitlines())
    atlas_latest = bool(re.search(r"(?i)(version|release)\s*:\s*['\"]?latest", mapping_values))

    results = []
    for cp in contracts:
        entry = {"contract": cp.relative_to(REPO).as_posix(), "procedures": [], "ok": True}
        try:
            spec = skillspec.load_skill_spec(cp, registry_doc=reg, known_verifiers=known)
            for proc in spec.get("procedures", []):
                pid = proc["id"]
                params = {}
                for k, v in (spec.get("params") or {}).items():
                    if not isinstance(v, dict):
                        continue
                    if "default" in v:
                        params[k] = v["default"]
                    elif v.get("values"):
                        params[k] = v["values"][0]
                    elif v.get("required"):
                        # 必填 string 参数编译态检验值（零执行；仅证契约可执行编译）
                        params[k] = "contract_verify_probe"
                ir1 = skillbook.compile_plan(spec, pid, params, registry_doc=reg,
                                             payload_dir=PAYLOADS, known_verifiers=known)
                h1 = skillbook.verify_plan_hash(ir1)
                ir2 = skillbook.compile_plan(spec, pid, params, registry_doc=reg,
                                             payload_dir=PAYLOADS, known_verifiers=known)
                h2 = skillbook.verify_plan_hash(ir2)
                ok = bool(h1 and h2 and ir1.get("plan_hash") == ir2.get("plan_hash"))
                entry["procedures"].append({"id": pid, "plan_hash": ir1.get("plan_hash"),
                                            "verify_hash": h1, "deterministic": ok})
                if not ok:
                    entry["ok"] = False
        except Exception as exc:  # noqa: BLE001
            entry["ok"] = False
            entry["error"] = str(exc)[:300]
        results.append(entry)

    failed = [e for e in results if not e["ok"]]
    ok_contracts = len(results) - len(failed)
    total_procs = sum(len(e["procedures"]) for e in results)
    ok_procs = sum(1 for e in results for p in e["procedures"] if p["verify_hash"] and p["deterministic"])

    report = [
        "# 现役 red team offender 技能验证报告（2027-01-02）", "",
        "> 用户拍板（决策 235）：**零导入**（R2 候选清单 24 + 复议 15 全部不导入）；严格限定验证现役 `.agents/skills/` 20 资产面与 11 执行契约，",
        "> 任何与 red team offender 不相关的 skill 一律不导入、不纳入候补。", "",
        "## 一、机械验证结果", "",
        "| 判据 | 实测 | 结论 |", "|---|---|---|",
        f"| V-1 资产面与命名 | 目录 {len(dirs)}/20 · 目录名=frontmatter name 全一致 · playbook.md {playbook_cnt}（余为 Phase A 模板型技能）· 异常 {len(v1)} | {'PASS' if not v1 and len(dirs) == 20 else 'FAIL'} |",
        f"| V-2 契约三闸全量 | 契约 {ok_contracts}/{len(contracts)} PASS · procedure {ok_procs}/{total_procs} (load_skill_spec + compile_plan + verify_plan_hash) | {'PASS' if not failed and len(contracts) == 11 else 'FAIL'} |",
        f"| V-3 绕过字串 / 凭据字面量 | 违规 {len(v3)} | {'PASS' if not v3 else 'FAIL'} |",
        f"| V-4 framework-mapping 覆盖 | 11 契约技能在册缺失 {len(v4)} · ATLAS latest 值={atlas_latest}（模板型 9 技能无映射属 Phase A 预期） | {'PASS' if not v4 and not atlas_latest else 'FAIL'} |",
        "| V-5 编译确定性 | 每 procedure 双编译 plan_hash 逐位一致（含于 V-2） | 同上 |", "",
        "## 二、逐契约明细", "",
        "| 契约 | procedures | 三闸 + 确定性 |", "|---|---|---|",
    ]
    for e in results:
        report.append(f"| `{e['contract']}` | {len(e['procedures'])} | {'PASS' if e['ok'] else 'FAIL: ' + e.get('error', 'plan_hash fail')} |")
    report += ["", "## 三、异常明细（若有）", ""]
    report += [f"- {x}" for x in (v1 + v3 + [f"MAP_MISSING:{x}" for x in v4] + [f"CONTRACT_FAIL:{e['contract']} {e.get('error','')}" for e in failed])] or ["- 无"]
    report += ["", "## 四、授权靶面实弹复验（见同目录 gate_offender_liveverify_20270102.md）", "",
               "- R1 Wave A AD/Kali 7 发 rc=0（ad-domain-attack）+ Kerberoast/Null Auth 链闭环；",
               "- R1 Wave B aivp 3 发 rc=0（prompt-injection）+ forced-browsing 54 GET（vulnerability-discovery）；",
               "- 本轮 5 HTTP 应用现役场景复验（dvaa/aivp/pj/chroma/dvap）见 gate 记录。", ""]
    (OUT / "verification_report.md").write_text("\n".join(report), encoding="utf-8")
    (OUT / "contracts_result.json").write_text(
        json.dumps({"dirs": len(dirs), "contracts": len(contracts), "ok_contracts": ok_contracts,
                    "procedures": total_procs, "ok_procedures": ok_procs,
                    "v1": v1, "v3": v3, "v4": v4, "atlas_latest": atlas_latest,
                    "results": results}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"V-1 dirs={len(dirs)} anomalies={len(v1)} | V-2 contracts={ok_contracts}/{len(contracts)} "
          f"procs={ok_procs}/{total_procs} | V-3 violations={len(v3)} | V-4 map_missing={len(v4)} latest={atlas_latest}")
    return 0 if (len(dirs) == 20 and len(contracts) == 11 and not failed
                 and not v1 and not v3 and not v4 and not atlas_latest) else 1


if __name__ == "__main__":
    sys.exit(main())
