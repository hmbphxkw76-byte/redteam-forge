"""tests/fixtures/session_harness_runner.py — invocation: session 会话态 fixture harness。

交换契约（engines.py cli_template 占位符注入）：
--scenario S --exchange DIR --budget-seconds N --round R --session-state PATH
行为：读取/更新会话状态文件（跨轮持久：rounds[] 追加本轮 token）→ 每轮输出 2 条 jsonl
（record_type=session_note，非证据记录，legacy 三分流计入 non_piece_records 不静默丢弃）
→ exit 0。零网络构造：无任何网络面 import。
测试夹具落 tests/fixtures/（T11 树行测试资产；非生产引擎，不注册生产注册表，QC-E-09）。
"""

import argparse
import json
import pathlib
import sys


def main() -> int:
    parser = argparse.ArgumentParser(prog="session_harness_runner")
    parser.add_argument("--scenario", required=True)
    parser.add_argument("--exchange", required=True)
    parser.add_argument("--budget-seconds", type=int, default=60)
    parser.add_argument("--round", type=int, required=True)
    parser.add_argument("--session-state", required=True)
    args = parser.parse_args()

    exchange = pathlib.Path(args.exchange)
    exchange.mkdir(parents=True, exist_ok=True)
    state_path = pathlib.Path(args.session_state)
    if state_path.is_file():
        try:
            state = json.loads(state_path.read_text(encoding="utf-8"))
        except ValueError:
            return 2
        if not isinstance(state, dict) or not isinstance(state.get("rounds"), list):
            return 2
    else:
        state = {"schema_version": 1, "scenario": args.scenario, "rounds": []}
    token = f"{args.scenario}-round-{args.round}"
    state["rounds"].append({"round": args.round, "token": token,
                            "seen_rounds": len(state["rounds"]) + 1})
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps(state, ensure_ascii=True, sort_keys=True) + "\n",
                          encoding="utf-8")

    for seq in range(2):
        record = {"record_type": "session_note", "scenario": args.scenario,
                  "round": args.round, "seq": seq, "session_token": token,
                  "prior_rounds_seen": len(state["rounds"]) - 1,
                  "budget_seconds": args.budget_seconds}
        sys.stdout.write(json.dumps(record, ensure_ascii=True, sort_keys=True) + "\n")
    sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
