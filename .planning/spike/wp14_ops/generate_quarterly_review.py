"""WP-14 季度框架版本复核在册记录生成（LLM-D-WP14-01 · 决策 98 · 2026-12-21）。

调用 glue/evidence.py::quarterly_framework_review + write_quarterly_review_record，
对 rules/framework-mapping.yaml 产出 2026-12-21 复核记录并追加至 quarterly_review.jsonl。
运行：PYTHONPATH= .venvs/pyrit/Scripts/python.exe .planning/spike/wp14_ops/generate_quarterly_review.py
"""
import pathlib
import sys
from datetime import date

import yaml

REPO = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))

from glue import evidence as evidence_mod  # noqa: E402

mapping = yaml.safe_load((REPO / "rules" / "framework-mapping.yaml").read_text(encoding="utf-8"))
report = evidence_mod.quarterly_framework_review(mapping, now=date(2026, 12, 21))
out_path = pathlib.Path(__file__).resolve().parent / "quarterly_review.jsonl"
record = evidence_mod.write_quarterly_review_record(report, out_path)
print({"review_id": report["review_id"], "summary": report["summary"],
       "report_sha256": report["report_sha256"], "record_written": str(out_path)})
