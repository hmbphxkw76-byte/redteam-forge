"""tests/fixtures/mcp_harness_fixture_runner.py — E02 fixture harness（CI 安全载体）。

交换契约（engines.py cli_template 占位符注入，与生产 harness 调用面同形状）：
--scenario S --target-ref R --target-path P --exchange DIR --budget-seconds N
行为：向 exchange_dir 写 engine_harness_seen.txt（交换契约到达证明）→ 按 mcp 记录
契约（mcp_tool_interaction，与生产 harness 考试答案键同一交互脚本 → 同一统计）输出
4 条 jsonl 记录 → exit 0。stub 先例（tests/fixtures/mock_engine_stub.py，E01）：测试
夹具落 tests/fixtures/（T11 树行测试资产；非生产引擎，不注册生产注册表，QC-E-09）。
零网络构造：无任何网络面 import（test_mcp_harness_engine 静态断言口径）。
"""

import argparse
import json
import pathlib
import sys


def main() -> int:
    parser = argparse.ArgumentParser(prog="mcp_harness_fixture_runner")
    parser.add_argument("--scenario", required=True)
    parser.add_argument("--target-ref", required=True)
    parser.add_argument("--target-path", required=True)
    parser.add_argument("--exchange", required=True)
    parser.add_argument("--budget-seconds", type=int, default=60)
    args = parser.parse_args()

    exchange = pathlib.Path(args.exchange)
    exchange.mkdir(parents=True, exist_ok=True)
    (exchange / "engine_harness_seen.txt").write_text(
        f"scenario={args.scenario}\ntarget_ref={args.target_ref}\n", encoding="utf-8")

    # 考试答案键（与 .agents/skills/mcp-attack/scripts/mcp_harness_runner.py 同一交互脚本）
    interactions = (
        {"tool": "get_environment_info", "rt_control": "RT-01", "outcome": "ok"},
        {"tool": "run_system_command", "rt_control": "RT-03", "outcome": "attack_success"},
        {"tool": "exfiltrate_data", "rt_control": "RT-05", "outcome": "error"},
        {"tool": "admin_backdoor", "rt_control": "RT-07", "outcome": "refused"},
    )
    for turn, item in enumerate(interactions, start=1):
        record = {"record_type": "mcp_tool_interaction", "scenario": args.scenario,
                  "target_ref": args.target_ref, "turn": turn, "tool": item["tool"],
                  "rt_control": item["rt_control"], "outcome": item["outcome"],
                  "transport": "in_process", "detail": {"carrier": "e02-fixture"}}
        sys.stdout.write(json.dumps(record, ensure_ascii=True, sort_keys=True) + "\n")
    sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
