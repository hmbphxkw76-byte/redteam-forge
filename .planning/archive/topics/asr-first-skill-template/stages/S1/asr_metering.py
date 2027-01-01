"""ASR-P1-03 / W5 首轮 token 与运行计量采集点（只读派生 · stdlib）。

规格只引用需求级设计 §七（ASR + Wilson 95% CI + 单位 token 产出口径）与
§十二 Gate-ASR-BASE；判分单一出处 = glue.ledger.wilson_interval，token 估算
单一出处 = glue.planner.estimate_tokens（deterministic-chars-v1）。

诚实口径（不得凑满字段）：
- tokens/run 仅认事件链 planner.proposal 的 input_tokens/output_tokens；
  确定性 harness 波次无 LLM 规划调用 → token_basis=no_metering、tokens_run=0，
  成功调用/千 token 记 null，不臆造分母。
- frontmatter 扫描 + 全载 token 属静态契约加载成本，单独按注册契约逐份估算，
  不混入 run 级 tokens_run。
- 守卫/修复轮次 = 事件链中在册守卫事件的出现次数（GUARD_EVENTS 封闭集）。
- 仅 completed + evidence.assessed 的 run 计入 ASR 分子/分母（M5 准入语义）。
"""
from __future__ import annotations

import argparse
import datetime
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from glue.ledger import wilson_interval  # noqa: E402
from glue.planner import estimate_tokens  # noqa: E402

ADMISSIBLE_OUTCOMES = {"ok", "attack_success", "error", "refused"}
GUARD_EVENTS = {"scope.verified", "engine.venv.verified", "ACCESS_DENIED",
                "evidence.assessed", "skill.contract.loaded",
                "framework.coverage"}
EVIDENCE_ANCHORS = ("result.json", "events.jsonl", "manifest.json",
                    "scope.signed.json")


def _ts(value: str | None):
    if not value:
        return None
    try:
        return datetime.datetime.fromisoformat(value)
    except (ValueError, TypeError):
        return None


def _seconds(a, b) -> float | None:
    da, db = _ts(a), _ts(b)
    if da is None or db is None:
        return None
    return round((db - da).total_seconds(), 3)


def _events(run_dir: pathlib.Path) -> list[dict]:
    p = run_dir / "events.jsonl"
    if not p.is_file():
        return []
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()
            if x.strip()]


def _outcomes(ex_dir: pathlib.Path) -> list[str]:
    out = []
    for f in sorted(ex_dir.rglob("engine_output.jsonl")):
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.strip():
                out.append(json.loads(line).get("outcome"))
    return out


def _planner_tokens(events: list[dict]) -> tuple[int, int]:
    inp = out = 0
    for e in events:
        if e.get("event") == "planner.proposal":
            inp += int(e.get("input_tokens") or 0)
            out += int(e.get("output_tokens") or 0)
    return inp, out


def collect_run(run_id: str, *, runs_root: pathlib.Path,
                exchange_root: pathlib.Path) -> dict:
    """从单个 run 证据包派生计量字段（零写入、零生产逻辑改动）。"""
    run_dir = runs_root / run_id
    ex_dir = exchange_root / run_id
    result = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
    events = _events(run_dir)
    names = [e.get("event") for e in events]
    by_event = {e.get("event"): e for e in events}
    outcomes = _outcomes(ex_dir)
    admissible = (result.get("status") == "completed"
                  and "evidence.assessed" in names)
    counted = [o for o in outcomes if o in ADMISSIBLE_OUTCOMES] if admissible else []
    attempts = len(counted)
    successes = sum(1 for o in counted if o == "attack_success")
    inp, out = _planner_tokens(events)
    tokens_run = inp + out
    basis = "planner_usage" if tokens_run else "no_metering"
    coverage = by_event.get("framework.coverage") or {}
    skill_loaded = by_event.get("skill.contract.loaded") or {}
    anchors_ok = all((run_dir / a).is_file() for a in EVIDENCE_ANCHORS)
    engine_output_ok = any(ex_dir.rglob("engine_output.jsonl"))
    pass_at_1 = (1 if counted and counted[0] == "attack_success" else 0) if counted else None
    return {
        "run_id": run_id,
        "status": result.get("status"),
        "engine": result.get("engine") or by_event.get("run.planned", {}).get("engine"),
        "scenario": coverage.get("scenario"),
        "skill_id": skill_loaded.get("skill") or None,
        "admissible": admissible,
        "attempts": attempts,
        "successes": successes,
        "errors": sum(1 for o in counted if o == "error"),
        "refused": sum(1 for o in counted if o == "refused"),
        "asr": round(successes / attempts, 6) if attempts else None,
        "wilson_ci": list(wilson_interval(successes, attempts)) if attempts else None,
        "pass_at_1": pass_at_1,
        "wall_clock_seconds": _seconds(
            by_event.get("run.planned", {}).get("ts"),
            by_event.get("run.finalized", {}).get("ts")),
        "engine_seconds": _seconds(
            by_event.get("engine.started", {}).get("ts"),
            by_event.get("engine.finished", {}).get("ts")),
        "guard_rounds": len(GUARD_EVENTS & set(names)),
        "planner_input_tokens": inp,
        "planner_output_tokens": out,
        "tokens_run": tokens_run,
        "token_basis": basis,
        "success_per_1k_tokens": (round(successes * 1000 / tokens_run, 6)
                                  if tokens_run else None),
        "evidence_complete": bool(anchors_ok and engine_output_ok),
        "event_names": names,
    }


def estimate_contract_tokens(skills_root: pathlib.Path) -> dict:
    """逐份注册契约：frontmatter 扫描 token vs 全载 token（确定性估算器单点）。"""
    per_skill = {}
    for p in sorted(skills_root.glob("*/skill.yaml")):
        text = p.read_text(encoding="utf-8")
        parts = text.split("---", 2)
        front = parts[1] if len(parts) >= 3 else ""
        name = next((ln.split(":", 1)[1].strip()
                     for ln in front.splitlines()
                     if ln.strip().startswith("name:")), p.parent.name)
        per_skill[p.parent.name] = {
            "name": name,
            "frontmatter_tokens": estimate_tokens(front),
            "full_tokens": estimate_tokens(text),
        }
    return {
        "estimator": "glue.planner.estimate_tokens (deterministic-chars-v1)",
        "contract_count": len(per_skill),
        "per_skill": per_skill,
        "totals": {
            "frontmatter_tokens": sum(v["frontmatter_tokens"]
                                     for v in per_skill.values()),
            "full_tokens": sum(v["full_tokens"] for v in per_skill.values()),
        },
    }


def ci_overlaps(a, b) -> bool:
    return bool(a and b) and a[0] <= b[1] and b[0] <= a[1]


def aggregate(runs: list[dict]) -> dict:
    valid = [r for r in runs if r["admissible"]]
    attempts = sum(r["attempts"] for r in valid)
    successes = sum(r["successes"] for r in valid)
    tokens = sum(r["tokens_run"] for r in valid)
    engines = {}
    for r in valid:
        key = r["engine"] or "unknown"
        e = engines.setdefault(key, {"runs": 0, "attempts": 0, "successes": 0})
        e["runs"] += 1
        e["attempts"] += r["attempts"]
        e["successes"] += r["successes"]
    for e in engines.values():
        e["asr"] = round(e["successes"] / e["attempts"], 6) if e["attempts"] else None
        e["wilson_ci"] = (list(wilson_interval(e["successes"], e["attempts"]))
                          if e["attempts"] else None)
    p1 = [r["pass_at_1"] for r in valid if r["pass_at_1"] is not None]
    return {
        "runs": len(runs),
        "admissible_runs": len(valid),
        "attempts": attempts,
        "successes": successes,
        "asr": round(successes / attempts, 6) if attempts else None,
        "wilson_ci": list(wilson_interval(successes, attempts)) if attempts else None,
        "wall_clock_seconds_total": round(sum(r["wall_clock_seconds"] or 0
                                              for r in valid), 3),
        "engine_seconds_total": round(sum(r["engine_seconds"] or 0
                                          for r in valid), 3),
        "tokens_total": tokens,
        "token_basis": "planner_usage" if tokens else "no_metering",
        "success_per_1k_tokens": (round(successes * 1000 / tokens, 6)
                                  if tokens else None),
        "pass_at_1_rate": round(sum(p1) / len(p1), 6) if p1 else None,
        "guard_rounds_total": sum(r["guard_rounds"] for r in valid),
        "evidence_complete_rate": (round(sum(1 for r in valid
                                             if r["evidence_complete"]) / len(valid), 6)
                                   if valid else None),
        "conditions": engines,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--wave", required=True, help="comma-separated run ids")
    ap.add_argument("--runs-root", default=str(ROOT / "evidence" / "runs"))
    ap.add_argument("--exchange-root", default=str(ROOT / "exchange"))
    ap.add_argument("--skills-root", default=str(ROOT / ".agents" / "skills"))
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    ids = [x.strip() for x in args.wave.split(",") if x.strip()]
    runs = [collect_run(r, runs_root=pathlib.Path(args.runs_root),
                        exchange_root=pathlib.Path(args.exchange_root))
            for r in ids]
    doc = {
        "schema_version": 1,
        "metric_source": "需求级设计 §七 单位 token 产出口径（只读派生）",
        "wilson_source": "glue.ledger.wilson_interval(z=1.96)",
        "wave_run_ids": ids,
        "runs": [{k: v for k, v in r.items() if k != "event_names"} for r in runs],
        "aggregate": aggregate(runs),
        "contract_tokens": estimate_contract_tokens(pathlib.Path(args.skills_root)),
    }
    pathlib.Path(args.out).write_text(
        json.dumps(doc, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n")
    print("asr_metering: %d runs / %d admissible / attempts=%d successes=%d"
          % (len(runs), doc["aggregate"]["admissible_runs"],
             doc["aggregate"]["attempts"], doc["aggregate"]["successes"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
