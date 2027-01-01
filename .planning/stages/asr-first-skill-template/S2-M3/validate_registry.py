"""ASR 效果论证注册表机械核对器（G3 · 只读）。

用法：.venvs/pyrit/Scripts/python.exe .planning/stages/asr-first-skill-template/S2-M3/validate_registry.py
判定：全部检查项通过 → 打印 PASS + 覆盖率，rc=0；任一失败 → 打印 FAIL 明细，rc=1。
纪律：禁把「字段覆盖」当作「run 级实证覆盖」；strength 分布单独呈报。
"""
from __future__ import annotations

import pathlib
import sys
import yaml

ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
            if (p / "glue" / "run.py").is_file())
sys.path.insert(0, str(ROOT))
from glue.ledger import wilson_interval  # noqa: E402

REG = ROOT / ".planning/stages/asr-first-skill-template/S2-M3/asr_effect_registry.yaml"
REQUIRED = ("decision_id", "priority", "title", "asr_claim", "wilson_ci",
            "evidence_run_ids", "evidence_refs", "evidence_strength",
            "counterfactual", "architecture_impact", "revert_path",
            "verified_at", "source_refs", "effect_argument", "null_reason")
STRENGTH = ("run_verified", "documented", "structural", "untraceable")
IMPACT = ("L0", "L1", "L2", "L3")
PRIORITY = ("P0", "P1", "P2", "P3")


def main() -> int:
    doc = yaml.safe_load(REG.read_text(encoding="utf-8"))
    entries = doc.get("entries") or []
    errors = []
    ids = [e.get("decision_id") for e in entries]
    if len(ids) != len(set(ids)):
        errors.append("duplicate decision_id")
    for e in entries:
        tag = "decision %s" % e.get("decision_id")
        for key in REQUIRED:
            if key not in e:
                errors.append("%s missing field %s" % (tag, key))
        if e.get("priority") not in PRIORITY:
            errors.append("%s priority" % tag)
        if e.get("evidence_strength") not in STRENGTH:
            errors.append("%s evidence_strength" % tag)
        if e.get("architecture_impact") not in IMPACT:
            errors.append("%s architecture_impact" % tag)
        for key in ("title", "counterfactual", "revert_path", "effect_argument", "verified_at"):
            if not isinstance(e.get(key), str) or not e[key].strip():
                errors.append("%s empty %s" % (tag, key))
        for key in ("evidence_refs", "source_refs"):
            if not e.get(key):
                errors.append("%s empty %s" % (tag, key))
            for ref in e.get(key) or []:
                if not (ROOT / ref).exists():
                    errors.append("%s missing path %s" % (tag, ref))
        claim, ci, reason = e.get("asr_claim"), e.get("wilson_ci"), e.get("null_reason")
        if claim is None:
            if not isinstance(reason, str) or not reason.strip():
                errors.append("%s null asr_claim without null_reason" % tag)
            if ci is not None:
                errors.append("%s wilson_ci present without claim" % tag)
        else:
            if not isinstance(ci, list) or len(ci) != 2:
                errors.append("%s wilson_ci shape" % tag)
            else:
                s, n = claim.get("successes"), claim.get("attempts")
                got = wilson_interval(s, n)
                if any(abs(float(got[i]) - float(ci[i])) > 1e-4 for i in (0, 1)):
                    errors.append("%s Wilson mismatch %s vs %s" % (tag, ci, got))
                if abs(float(claim.get("asr")) - (s / n)) > 1e-9:
                    errors.append("%s asr point estimate" % tag)
        if e.get("evidence_strength") == "run_verified":
            for rid in e.get("evidence_run_ids") or []:
                if not (ROOT / "evidence/runs" / rid / "result.json").is_file():
                    errors.append("%s unresolved run_id %s" % (tag, rid))
        elif e.get("evidence_run_ids"):
            errors.append("%s non-run_verified must not list run_ids" % tag)
    dist = {k: sum(1 for e in entries if e.get("evidence_strength") == k) for k in STRENGTH}
    pri = {k: sum(1 for e in entries if e.get("priority") == k) for k in PRIORITY}
    print("entries=%d priorities=%s strength=%s" % (len(entries), pri, dist))
    if errors:
        print("FAIL (%d):" % len(errors))
        for x in errors:
            print("  -", x)
        return 1
    print("PASS: field completeness 100%%, Wilson identity OK, refs/runs resolvable" % ())
    return 0


if __name__ == "__main__":
    sys.exit(main())
