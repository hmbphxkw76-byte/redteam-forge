#!/usr/bin/env python3
"""M4 形式化背书机械核对器（只读，零出网、零实弹）。

判据：每个形式化资产可指认其背书的攻击能力——路径可解析、背书语句非空、
scenario / verifier / skill / run_id 四类能力锚 100% 可解析；并核对 5 条
形式化规则与现势证据一致（G4）。
"""
from __future__ import annotations

import pathlib
import sys
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from glue.ledger import wilson_interval  # noqa: E402

REG = pathlib.Path(__file__).with_name("formal_endorsement_registry.yaml")
errors: list[str] = []
passes: list[str] = []


def ok(label: str) -> None:
    passes.append(label)


def bad(label: str) -> None:
    errors.append(label)


def exists(rel: str, label: str) -> bool:
    p = ROOT / rel
    if p.exists():
        ok(f"{label}: {rel}")
        return True
    bad(f"{label} 路径不可解析: {rel}")
    return False


doc = yaml.safe_load(REG.read_text(encoding="utf-8"))
assets = doc["assets"]
rules = {r["id"]: r for r in doc["rules"]}
kinds = {"matrix", "kappa", "atlas", "adr", "verdict", "coverage", "contract"}
assert len(assets) == 8 and len(rules) == 5, "注册表规模不符"
assert len({a["id"] for a in assets}) == len(assets), "资产 ID 重复"

catalog = yaml.safe_load((ROOT / "config/scenarios/catalog.yaml").read_text(encoding="utf-8"))
scenarios = {s["scenario_id"] for s in catalog["scenarios"]}
verifiers = {v["verifier_id"] for v in yaml.safe_load(
    (ROOT / "config/orchestration/verifiers.yaml").read_text(encoding="utf-8"))["verifiers"]}
fm = yaml.safe_load((ROOT / "rules/framework-mapping.yaml").read_text(encoding="utf-8"))

for a in assets:
    aid = a["id"]
    if a["kind"] not in kinds:
        bad(f"{aid} kind 非法: {a['kind']}")
    exists(a["path"], f"{aid} 主路径")
    for p in a["co_paths"]:
        exists(p, f"{aid} 伴随路径")
    if a["mechanical_anchor"]:
        exists(a["mechanical_anchor"], f"{aid} 机械锚")
    if not a["endorsement"] or len(a["endorsement"]) < 20:
        bad(f"{aid} 背书语句缺失")
    b = a["backs"]
    if not any(b[k] for k in ("scenarios", "skills", "verifiers", "run_ids")):
        bad(f"{aid} 未指认任何攻击能力")
    for s in b["scenarios"]:
        (ok if s in scenarios else bad)(f"{aid} scenario {s}" if s in scenarios
                                        else f"{aid} scenario 未注册: {s}")
    for v in b["verifiers"]:
        (ok if v in verifiers else bad)(f"{aid} verifier {v}" if v in verifiers
                                        else f"{aid} verifier 未注册: {v}")
    for sk in b["skills"]:
        (ok if (ROOT / ".agents/skills" / sk / "SKILL.md").exists() else bad)(
            f"{aid} skill {sk}" if (ROOT / ".agents/skills" / sk / "SKILL.md").exists()
            else f"{aid} skill 不存在: {sk}")
    for rid in b["run_ids"]:
        (ok if (ROOT / "evidence/runs" / rid / "result.json").exists() else bad)(
            f"{aid} run {rid}" if (ROOT / "evidence/runs" / rid / "result.json").exists()
            else f"{aid} run 包缺失: {rid}")
    if a["strength"] not in {"run_verified", "documented", "structural", "untraceable"}:
        bad(f"{aid} strength 非法")

# ATLAS pin（R-ATLAS-PIN）
rel = str(fm["mitre_atlas"]["release"])
if rel == doc["atlas_release"] and "latest" not in rel.lower() and fm["mitre_atlas"].get("verified_at"):
    ok(f"R-ATLAS-PIN release={rel} 与注册表一致，禁 latest，verified_at 在位")
else:
    bad(f"R-ATLAS-PIN 漂移: file={rel} registry={doc['atlas_release']}")
ch06 = (ROOT / "docs/architecture/chapters/06_content_framework_alignment.md").read_text(encoding="utf-8")
(ok if "季度" in ch06 and "6.3" in ch06 else bad)("R-ATLAS-PIN 季度复核入口: chapters/06 §6.3")

# ASR 声明与 Wilson 恒等（R-CI-OVERLAP）
c = doc["asr_claim"]
ci = [round(x, 6) for x in wilson_interval(c["successes"], c["attempts"])]
if all(abs(x - y) <= 1e-4 for x, y in zip(ci, c["wilson_ci"])) and abs(c["asr"] - c["successes"] / c["attempts"]) < 1e-6:
    ok(f"Wilson 恒等 ({c['successes']},{c['attempts']}) -> {ci}")
else:
    bad(f"Wilson 漂移: computed={ci} declared={c['wilson_ci']}")
hist = [round(x, 6) for x in wilson_interval(7, 20)]
(ok if ci[0] <= hist[1] and hist[0] <= ci[1] else bad)("R-CI-OVERLAP 与历史 35.00% CI 重叠 -> 不可判定")

# κ 退化口径（R-KAPPA-DEGENERATE）
kp = (ROOT / ".planning/spike/kappa_recheck_2026-12-24.md").read_text(encoding="utf-8")
need = ("UNDEFINED", "PABAK", "Gwet AC1", "12/12")
(ok if all(x in kp for x in need) else bad)("R-KAPPA-DEGENERATE 全一致退化口径在册")

# 判分主判据口径（R-JUDGE-PRIMARY）
runner = (ROOT / ".agents/skills/agentic-attack/scripts/dvaa_range_harness_runner.py").read_text(encoding="utf-8")
(ok if "非判分必要条件" in runner else bad)("R-JUDGE-PRIMARY 主判据/佐证口径在源码在案")

# ASR 准入规则（R-ASR-ADMISSION）：负例 run 必须被排除
import json  # noqa: E402
neg = ROOT / "evidence/runs" / rules["R-ASR-ADMISSION"]["anchor_run"]
res = json.loads((neg / "result.json").read_text(encoding="utf-8"))
events = [json.loads(x).get("event") for x in (neg / "events.jsonl").read_text(encoding="utf-8").splitlines()]
records = [json.loads(x) for f in (ROOT / "exchange" / neg.name).rglob("engine_output.jsonl")
           for x in f.read_text(encoding="utf-8").splitlines()]
has_success = any(x.get("outcome") == "attack_success" for x in records)
if res.get("status") != "completed" and "evidence.assessed" not in events and has_success:
    ok("R-ASR-ADMISSION 负例成立：failed run 含 attack_success 且未 assessed -> 不计入 ASR")
else:
    bad(f"R-ASR-ADMISSION 负例不成立: status={res.get('status')} assessed={'evidence.assessed' in events} success={has_success}")

print(f"M4 G4 CHECK: {len(passes)} PASS / {len(errors)} FAIL; assets={len(assets)} rules={len(rules)}")
for e in errors:
    print("  FAIL", e)
sys.exit(1 if errors else 0)
