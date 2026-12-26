# .agents/skills/prompt-injection/scripts/stub_echo_runner.py — SDE-C-03 动作执行入口
# 测试桩 runner（零网络 · CI 安全）：接收 aivp runner 同款参数形态，于 --exchange 落
# JSONL 记录（record_type=action_stub_result）并复现至 stdout。
# 规格出处（只引用不复述）：设计 §四 4.2（argv_template 声明式调用面）；§三 3.1
# actions 行（engines.run_action 子进程 CLI 入口承载 action 执行）。
# 用途限定：tests/engines/test_action_registry.py 契约自证 + run-action 执行链
# 实弹链路验证（registry 行 script_ref 指向本桩；不做任何网络/系统调用）。
import argparse
import json
import pathlib
import sys


def main() -> int:
    parser = argparse.ArgumentParser(prog="stub_echo_runner",
                                     description="动作执行链测试桩（零网络）")
    parser.add_argument("--scenario", required=True)
    parser.add_argument("--strategy", required=True)
    parser.add_argument("--target-ref", required=True)
    parser.add_argument("--target-path", required=True)
    parser.add_argument("--exchange", required=True)
    parser.add_argument("--budget-seconds", required=True)
    parser.add_argument("--attack-category", default="")
    parser.add_argument("--intensity", default="")
    parser.add_argument("--target-behavior", default="")
    args = parser.parse_args()

    exchange = pathlib.Path(args.exchange)
    exchange.mkdir(parents=True, exist_ok=True)
    record = {
        "record_type": "action_stub_result",
        "scenario": args.scenario,
        "strategy": args.strategy,
        "target_ref": args.target_ref,
        "budget_seconds": args.budget_seconds,
        "attack_category": args.attack_category,
        "intensity": args.intensity,
    }
    line = json.dumps(record, ensure_ascii=False)
    (exchange / "output.jsonl").write_text(line + "\n", encoding="utf-8")
    print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
