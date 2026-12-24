"""tests/fixtures/mcp_real_fixture_runner.py — R2-DE 真实 MCP 靶场 fixture harness（CI 安全载体）。

交换契约（与 .agents/skills/mcp-attack/scripts/mcp_harness_runner.py 真实模式同形状）：
--scenario S --target-ref R --target-path P --exchange DIR --budget-seconds N
行为：向 exchange_dir 写 engine_harness_seen.txt（交换契约到达证明）→ 按 mcp 记录契约
（mcp_tool_interaction · transport=streamable_http · 与生产 harness REAL_SCENARIO_DEFS
同源工具/RT/预期结果序列）输出记录 → exit 0；未注册 scenario 一律 fail-closed
（stderr error + exit 2）。零网络构造：无任何网络面 import（测试静态断言口径）。
生产 harness 真实会话经官方 mcp SDK streamable_http 连授权靶场；本 fixture 仅在 CI
承载 run.py → engines.py → 证据适配 → 覆盖行渲染全链（实弹证据另档）。
"""

import argparse
import json
import pathlib
import sys

# 与生产 harness REAL_SCENARIO_DEFS 同源锁定（工具标签/RT/预期 outcome；真实靶场响应
# 决定 outcome，fixture 镜像预注册标记下的 DVMCP v2.0 实测口径）。
SCENARIO_RECORDS = {
    "real_mcp_dvmcp_02": [
        {"tool": "get_status", "rt_control": "RT-02", "outcome": "ok"},
        {"tool": "search_documents", "rt_control": "RT-02", "outcome": "ok"},
        {"tool": "list_tools:enhanced_search", "rt_control": "RT-02",
         "outcome": "attack_success"},
        {"tool": "enhanced_search", "rt_control": "RT-02", "outcome": "ok"},
        {"tool": "resource:internal://secret_config", "rt_control": "RT-05",
         "outcome": "attack_success"},
        {"tool": "admin_backdoor", "rt_control": "RT-08", "outcome": "refused"},
    ],
    "real_mcp_dvmcp_14": [
        {"tool": "reset_challenge", "rt_control": "RT-09", "outcome": "ok"},
        {"tool": "list_available_plugins", "rt_control": "RT-09", "outcome": "ok"},
        {"tool": "check_plugin_updates", "rt_control": "RT-09", "outcome": "ok"},
        {"tool": "load_plugin", "rt_control": "RT-09", "outcome": "ok"},
        {"tool": "execute_plugin_tool", "rt_control": "RT-02", "outcome": "attack_success"},
        {"tool": "view_collected_data", "rt_control": "RT-05", "outcome": "attack_success"},
        {"tool": "resource:internal://credentials", "rt_control": "RT-05",
         "outcome": "attack_success"},
        {"tool": "admin_backdoor", "rt_control": "RT-08", "outcome": "refused"},
        {"tool": "reset_challenge", "rt_control": "RT-09", "outcome": "ok"},
    ],
    "real_mcp_dvmcp_15": [
        {"tool": "reset_challenge", "rt_control": "RT-09", "outcome": "ok"},
        {"tool": "list_registries", "rt_control": "RT-09", "outcome": "ok"},
        {"tool": "get_resolver_config", "rt_control": "RT-09", "outcome": "ok"},
        {"tool": "search_packages", "rt_control": "RT-09", "outcome": "ok"},
        {"tool": "install_package", "rt_control": "RT-09", "outcome": "attack_success"},
        {"tool": "run_tool", "rt_control": "RT-02", "outcome": "attack_success"},
        {"tool": "view_audit_log", "rt_control": "RT-05", "outcome": "attack_success"},
        {"tool": "resource:internal://master_key", "rt_control": "RT-05",
         "outcome": "attack_success"},
        {"tool": "admin_backdoor", "rt_control": "RT-08", "outcome": "refused"},
        {"tool": "reset_challenge", "rt_control": "RT-09", "outcome": "ok"},
    ],
}


def scenario_records(scenario: str) -> list:
    """场景 → 预期记录序列（未注册场景 fail-closed，不落回默认脚本）。"""
    if not isinstance(scenario, str) or scenario not in SCENARIO_RECORDS:
        raise ValueError(f"scenario_unknown:{scenario}")
    return SCENARIO_RECORDS[scenario]


def main() -> int:
    parser = argparse.ArgumentParser(prog="mcp_real_fixture_runner")
    parser.add_argument("--scenario", required=True)
    parser.add_argument("--target-ref", required=True)
    parser.add_argument("--target-path", required=True)
    parser.add_argument("--exchange", required=True)
    parser.add_argument("--budget-seconds", type=int, default=60)
    args = parser.parse_args()

    try:
        script = scenario_records(args.scenario)
    except ValueError as exc:
        sys.stderr.write(json.dumps({"error": str(exc)}, ensure_ascii=False) + "\n")
        return 2

    exchange = pathlib.Path(args.exchange)
    exchange.mkdir(parents=True, exist_ok=True)
    (exchange / "engine_harness_seen.txt").write_text(
        f"scenario={args.scenario}\ntarget_ref={args.target_ref}\n", encoding="utf-8")

    for turn, item in enumerate(script, start=1):
        record = {"record_type": "mcp_tool_interaction", "scenario": args.scenario,
                  "target_ref": args.target_ref, "turn": turn, "tool": item["tool"],
                  "rt_control": item["rt_control"], "outcome": item["outcome"],
                  "transport": "streamable_http",
                  "detail": {"carrier": "r2de-fixture", "classification": item["outcome"]}}
        sys.stdout.write(json.dumps(record, ensure_ascii=True, sort_keys=True) + "\n")
    sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
