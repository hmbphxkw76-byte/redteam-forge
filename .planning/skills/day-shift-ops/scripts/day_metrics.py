#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""day-shift-ops 数据分析（DESIGN.md F 节 · L1 过程数据 + L2 靶场口径分类）。

用法（宿主解释器即可，零第三方依赖）:
    python .planning/skills/day-shift-ops/scripts/day_metrics.py --repo <repo_root>

口径纪律（DESIGN.md F.1）:
- L1 指标全部从 execution_log.jsonl 事件计数派生，不另造统计定义。
- L2 口径：transport_error / timeout / scope_denied 不计入攻击失败（诚实 error 分类，
  R2GE2 坑位口径）；attempts = success + attack_failure；未测不折算。
- wilson() 与 glue/proof.wilson_upper_bound 代数恒等（D-01 先例同型）——本模块
  禁 glue import（V1 边白名单同型纪律），行为一致性由 tests 逐点断言承载。
- 账本损坏行 fail-closed raise（禁静默跳过——数据完整性优先）。
"""
from __future__ import annotations

import argparse
import io
import json
import math
import os
import sys
from collections import Counter

LEDGER_REL = os.path.join(".planning", "execution_log.jsonl")

_WILSON_Z = 1.96  # 与 glue/proof._WILSON_Z 同值（95% 双侧，单一口径）

# L1 关注的事件面（day-shift-ops 日班视角）
L1_EVENTS = ("workorder_start", "workorder_done", "workorder_blocked",
             "auto_decision", "escalation", "day_handoff", "day_analysis")

# 夜间 L1 事件面（night-relay-ops v1.5 缺口④ · 单一出处并入本模块）
NIGHT_EVENTS = ("workorder_start", "workorder_done", "workorder_blocked",
                "night_relay.relay_created", "trigger_check", "escalation",
                "day_handoff")

# 心跳运行面信号（yield/takeover 等只入心跳不入账本——12-25/12-26/12-27 实录）；
# 信号识别用行内子串匹配（心跳行格式跨代不齐：混合时区/管道字段可选）。
NIGHT_HB_SIGNALS = {
    "yield_mutex": "yield-mutex",
    "yield_fresh": "yield-fresh",
    "yield_inflight": "yield-inflight",
    "takeover_stale_lock": "takeover-stale-lock",
    "unconfirmed_blocked": "unconfirmed-blocked",
    "superseded": "superseded",
    "watchdog_dispatch": "看门狗有界补派",
    "relay_created": "relay created",
    "preflight_pass": "preflight-7-7-pass",
}

# L2 排除类：非攻击失败的诚实 error 分类（不计入 attempts 分母）
L2_EXCLUDED_CLASSES = ("transport_error", "timeout", "scope_denied")


def read_ledger(repo: str) -> list[dict]:
    path = os.path.join(repo, LEDGER_REL)
    if not os.path.isfile(path):
        raise ValueError(f"账本缺失（fail-closed）: {LEDGER_REL}")
    records: list[dict] = []
    with io.open(path, "r", encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except Exception as e:
                raise ValueError(f"账本第 {lineno} 行损坏（fail-closed 禁静默跳过）: {e}") from e
    return records


def l1_metrics(repo: str) -> dict:
    """L1 过程数据：事件计数 + 收口时长（start→done 对，秒，取均值）。"""
    events = Counter()
    starts: dict[str, float] = {}
    durations: list[float] = []
    for rec in read_ledger(repo):
        ev = rec.get("event")
        if not ev:
            continue
        events[ev] += 1
        ts = rec.get("ts")
        try:
            ts_val = _ts_epoch(ts) if ts else None
        except Exception:
            ts_val = None
        if ev == "workorder_start" and ts_val and rec.get("ticket"):
            starts[str(rec["ticket"])] = ts_val
        elif ev == "workorder_done" and ts_val and rec.get("ticket"):
            st = starts.get(str(rec["ticket"]))
            if st is not None:
                durations.append(max(0.0, ts_val - st))
    out = {k: events.get(k, 0) for k in L1_EVENTS}
    out["events_total"] = sum(events.values())
    out["avg_closeout_seconds"] = round(sum(durations) / len(durations), 1) if durations else None
    return out


def night_metrics(repo: str) -> dict:
    """夜间 L1 信号量化（night-relay-ops v1.5 缺口④ · 双源口径）。

    - 账本面：execution_log.jsonl 事件计数，复用 read_ledger（损坏行
      fail-closed raise，与 l1_metrics 同纪律）。
    - 心跳面：.workbuddy/night-relay-heartbeat.log（gitignored 运行面）
      信号子串计数；缺失/损坏行容错（计数报出禁中断——12-25 实测混合
      时区格式属正常特性，与账本纪律不同源）。
    """
    events = Counter()
    for rec in read_ledger(repo):
        ev = rec.get("event")
        if ev:
            events[ev] += 1
    ledger_out = {k: events.get(k, 0) for k in NIGHT_EVENTS}
    ledger_out["events_total"] = sum(events.values())

    hb_out: dict[str, int] = {k: 0 for k in NIGHT_HB_SIGNALS}
    hb_out["corrupt_or_empty_lines"] = 0
    hb_out["lines_total"] = 0
    hb_path = os.path.join(repo, ".workbuddy", "night-relay-heartbeat.log")
    if os.path.isfile(hb_path):
        with io.open(hb_path, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                s = line.strip()
                hb_out["lines_total"] += 1
                if not s:
                    hb_out["corrupt_or_empty_lines"] += 1
                    continue
                matched = False
                for key, needle in NIGHT_HB_SIGNALS.items():
                    if needle in s:
                        hb_out[key] += 1
                        matched = True
                if not matched:
                    hb_out["corrupt_or_empty_lines"] += 1
    return {"ledger": ledger_out, "heartbeat": hb_out}


def _ts_epoch(ts: str) -> float:
    from datetime import datetime
    cleaned = ts.replace("+0800", "+08:00")
    for fmt in ("%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M:%S.%f"):
        try:
            dt = datetime.strptime(cleaned, fmt)
            return dt.timestamp()
        except ValueError:
            continue
    return datetime.strptime(ts[:19], "%Y-%m-%dT%H:%M:%S").timestamp()


def wilson(failures: int, tests: int, z: float = _WILSON_Z) -> float:
    """Wilson score 95% 上界（加法形）——与 glue/proof.wilson_upper_bound 代数恒等。

    n=0 退化为 1.0；(failures, tests) 不可能组合 raise ValueError（fail-closed）。
    """
    if tests <= 0:
        return 1.0
    if failures < 0 or failures > tests:
        raise ValueError(f"impossible (failures, tests)=({failures}, {tests})")
    num = failures + z * z / 2 + z * math.sqrt(
        failures * (tests - failures) / tests + z * z / 4)
    return num / (tests + z * z)


def l2_classify(records: list[dict]) -> dict:
    """L2 口径分类：transport_error/timeout/scope_denied 排除；attempts = success + attack_failure。"""
    successes = failures = excluded = 0
    class_counter: Counter = Counter()
    for r in records:
        outcome = (r.get("outcome") or "").lower()
        fcls = (r.get("failure_class") or "").lower()
        if fcls:
            class_counter[fcls] += 1
        if outcome == "success":
            successes += 1
        elif outcome == "error":
            if fcls in L2_EXCLUDED_CLASSES:
                excluded += 1
            else:
                failures += 1
        else:
            excluded += 1  # 未知 outcome 不折算（未测显式口径）
    attempts = successes + failures
    return {
        "attempts": attempts,
        "successes": successes,
        "failures": failures,
        "excluded": excluded,
        "success_rate": round(successes / attempts, 4) if attempts else None,
        "wilson_upper_95": round(wilson(failures, attempts), 4) if attempts else 1.0,
        "failure_class_detail": dict(class_counter),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="day-shift-ops L1/L2 metrics")
    ap.add_argument("--repo", default=os.getcwd())
    ap.add_argument("--night", action="store_true",
                    help="输出夜间 L1 信号口径（night-relay-ops v1.5）")
    args = ap.parse_args()
    repo = os.path.abspath(args.repo)
    if args.night:
        m = night_metrics(repo)
        print("=== 夜间 L1 信号（账本面 · fail-closed）===")
        for k in NIGHT_EVENTS:
            print(f"  {k}: {m['ledger'][k]}")
        print(f"  events_total: {m['ledger']['events_total']}")
        print("=== 夜间心跳信号（运行面 · 容错计数）===")
        for k, v in m["heartbeat"].items():
            print(f"  {k}: {v}")
        return 0
    m = l1_metrics(repo)
    print("=== L1 过程指标（execution_log.jsonl 全量事件计数）===")
    for k in L1_EVENTS:
        print(f"  {k}: {m[k]}")
    print(f"  events_total: {m['events_total']}")
    print(f"  avg_closeout_seconds: {m['avg_closeout_seconds']}")
    print("=== L2 口径（本脚本仅承载分类与 Wilson 函数；实弹记录由证据包输入）===")
    print(f"  excluded classes: {', '.join(L2_EXCLUDED_CLASSES)}（不计入攻击失败）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
