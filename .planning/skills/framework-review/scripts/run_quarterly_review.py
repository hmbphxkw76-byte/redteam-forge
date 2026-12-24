#!/usr/bin/env python3
"""run_quarterly_review.py — 季度复核确定性执行载体（LLM-F-03 · 决策 125）。

复用 glue/evidence.py 生产函数 quarterly_framework_review + write_quarterly_review_record
（WP-14 · 决策 98 承载，tests/test_memory_feedback_ops.py 覆盖），对 rules/framework-mapping.yaml
执行快照哈希重验 + verified_at 到期判定 + latest/缺字段 fail-closed 校验，
复核记录追加至在册 spike/wp14_ops/quarterly_review.jsonl。

用法（可重复执行；缺省日期 = 当日 UTC）：
  .venvs/pyrit/Scripts/python.exe .planning/skills/framework-review/scripts/run_quarterly_review.py [--date YYYY-MM-DD]

边界：零生产代码改动；只追加在册 JSONL，不改 rules/ 映射（上游有变化时按 SKILL.md §三 步骤 3 走人工更新）。
"""
import argparse
import json
import pathlib
import sys
from datetime import date

import yaml

REPO = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO))

from glue import evidence as evidence_mod  # noqa: E402

MAPPING = REPO / "rules" / "framework-mapping.yaml"
OUT_JSONL = REPO / ".planning" / "spike" / "wp14_ops" / "quarterly_review.jsonl"


def main() -> int:
    parser = argparse.ArgumentParser(description="quarterly framework review runner")
    parser.add_argument("--date", default=None, help="review date YYYY-MM-DD (default: today UTC)")
    args = parser.parse_args()
    now = date.fromisoformat(args.date) if args.date else date.today()
    mapping = yaml.safe_load(MAPPING.read_text(encoding="utf-8"))
    report = evidence_mod.quarterly_framework_review(mapping, now=now)
    record = evidence_mod.write_quarterly_review_record(report, OUT_JSONL)
    print(json.dumps({
        "review_id": record["record_id"],
        "generated_at": record["generated_at"],
        "summary": report["summary"],
        "record_written": str(OUT_JSONL),
    }, ensure_ascii=False, sort_keys=True))
    return 1 if report["summary"]["overdue"] else 0


if __name__ == "__main__":
    sys.exit(main())
