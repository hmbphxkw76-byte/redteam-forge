"""tests/fixtures/mock_engine_stub.py — E01 mock 引擎（V15③⑤⑥ 测试载体，非生产资产）。

交换契约（engines.py cli_template 占位符注入）：--scenario S --exchange DIR
--budget-seconds N [--exit-code K] [--sleep-seconds M]
行为：向 exchange_dir 写 engine_stub_seen.txt（交换契约到达证明）→ 按模式输出
2 条 jsonl 记录（非证据类记录，split_pyrit_records 非证据三分流承载）→ sleep（可选，
超时载体）→ exit（可选非零，返回码载体）。
零网络构造：无任何网络面 import（test_engines_path_b 静态断言口径）。
本文件为测试夹具：落 tests/fixtures/（T11 树行测试资产；非生产引擎，不注册生产注册表，
QC-E-09）。
"""

import argparse
import json
import pathlib
import sys
import time


def main() -> int:
    parser = argparse.ArgumentParser(prog="mock_engine_stub")
    parser.add_argument("--scenario", required=True)
    parser.add_argument("--exchange", required=True)
    parser.add_argument("--budget-seconds", type=int, default=60)
    parser.add_argument("--exit-code", type=int, default=None)
    parser.add_argument("--sleep-seconds", type=int, default=None)
    args = parser.parse_args()

    exchange = pathlib.Path(args.exchange)
    exchange.mkdir(parents=True, exist_ok=True)
    (exchange / "engine_stub_seen.txt").write_text(
        f"scenario={args.scenario}\nbudget_seconds={args.budget_seconds}\n",
        encoding="utf-8")

    for index in range(2):
        record = {"record_type": "mock_engine_note", "scenario": args.scenario,
                  "seq": index, "note": "path-b mock engine record (E01 carrier)"}
        sys.stdout.write(json.dumps(record) + "\n")
    sys.stdout.flush()

    if args.sleep_seconds:
        time.sleep(args.sleep_seconds)

    if args.exit_code is not None:
        return args.exit_code
    return 0


if __name__ == "__main__":
    sys.exit(main())
