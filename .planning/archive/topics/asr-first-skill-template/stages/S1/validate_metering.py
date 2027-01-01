#!/usr/bin/env python3
"""Gate-ASR-BASE 核对器（只读）：基线登记册与真仓证据逐项重算一致 + 诚实边界锁定。"""
from __future__ import annotations

import importlib.util
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT))
from glue.ledger import wilson_interval  # noqa: E402

spec = importlib.util.spec_from_file_location("asr_metering", HERE / "asr_metering.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
doc = json.loads((HERE / "asr_metering_baseline.json").read_text(encoding="utf-8"))
errors: list[str] = []
ok = 0


def check(cond, msg):
    global ok
    if cond:
        ok += 1
    else:
        errors.append(msg)


check(doc["schema_version"] == 1, "schema_version")
check(doc["wilson_source"] == "glue.ledger.wilson_interval(z=1.96)", "Wilson 单一出处")
ids = doc["wave_run_ids"]
check(len(ids) == len(set(ids)) == len(doc["runs"]), "波次 run 数一致且无重复")
live = [m.collect_run(r, runs_root=ROOT / "evidence" / "runs",
                       exchange_root=ROOT / "exchange") for r in ids]
for got, exp in zip(live, doc["runs"]):
    for k, v in exp.items():
        check(got.get(k) == v, f"{got['run_id']} 字段 {k} 与真仓重算不一致")
    check(got["evidence_complete"], f"{got['run_id']} 证据锚不齐")
check(m.aggregate(live) == doc["aggregate"], "聚合与真仓重算逐字段一致")
agg = doc["aggregate"]
check(agg["wilson_ci"] == list(wilson_interval(agg["successes"], agg["attempts"])),
      "Wilson 与 ledger 逐位一致")
check(agg["attempts"] >= 20, "n≥20 建议值达成（否则须如实标 n/CI 宽度）")
check(agg["evidence_complete_rate"] == 1.0, "证据包 100%")
check(agg["token_basis"] == "no_metering" and agg["tokens_total"] == 0,
      "确定性 harness 波次零 LLM 计量，不得伪造 tokens/run")
check(agg["success_per_1k_tokens"] is None, "零 token 时每千 token 成功率须为 null")
check(all(r["success_per_1k_tokens"] is None for r in doc["runs"]), "逐 run 零 token 诚实")
ct = doc["contract_tokens"]
check(ct["estimator"].startswith("glue.planner.estimate_tokens"), "token 估算单一出处")
check(ct["contract_count"] == 11, "11 份注册契约")
check(ct["totals"]["frontmatter_tokens"] < ct["totals"]["full_tokens"],
      "frontmatter 扫描 token < 全载 token")
check(ct["totals"] == {
    "frontmatter_tokens": sum(v["frontmatter_tokens"] for v in ct["per_skill"].values()),
    "full_tokens": sum(v["full_tokens"] for v in ct["per_skill"].values())},
    "静态契约 token 合计自洽")
# 与 M1 历史波次 CI 重叠 → 不得宣称提升
m1_ci = list(wilson_interval(17, 40))
check(m.ci_overlaps(agg["wilson_ci"], m1_ci),
      "与 M1 波次 CI 重叠口径核对（重叠则禁宣称提升）")
print("validate_metering: %d PASS / %d FAIL" % (ok, len(errors)))
for e in errors:
    print("  FAIL:", e)
sys.exit(1 if errors else 0)
