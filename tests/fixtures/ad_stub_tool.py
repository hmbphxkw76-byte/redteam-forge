"""tests/fixtures/ad_stub_tool.py — E03 system 态 stub 工具（V15⑦ CI 安全载体，非生产工具）。

交换契约（engines.py system 分支 cli_template 占位符注入）：
--exchange DIR --target-ref R --budget-seconds N
行为：向 exchange_dir 写 engine_stub_seen.txt（交换契约到达证明）→ 输出 2 条 jsonl
非证据记录（record_type ad_system_note——split_pyrit_records 非证据三分流承载，
E01 mock_engine_stub 先例同构）。真实 Kali 工具（netexec/impacket/nmap）实跑越界
（R2/R3 授权测试环境层）；零网络构造：无任何网络面 import。
"""

import argparse
import json
import pathlib
import sys


def main() -> int:
    parser = argparse.ArgumentParser(prog="ad_stub_tool")
    parser.add_argument("--exchange", required=True)
    parser.add_argument("--target-ref", required=True)
    parser.add_argument("--budget-seconds", type=int, default=60)
    args = parser.parse_args()

    exchange = pathlib.Path(args.exchange)
    exchange.mkdir(parents=True, exist_ok=True)
    (exchange / "engine_stub_seen.txt").write_text(
        f"target_ref={args.target_ref}\nbudget_seconds={args.budget_seconds}\n",
        encoding="utf-8")

    for index in range(2):
        record = {"record_type": "ad_system_note", "target_ref": args.target_ref,
                  "seq": index, "note": "ad system stub tool record (E03 carrier)"}
        sys.stdout.write(json.dumps(record) + "\n")
    sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
