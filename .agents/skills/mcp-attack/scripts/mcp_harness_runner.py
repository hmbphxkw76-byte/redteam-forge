"""mcp_harness_runner.py — mcp-attack skill 路径 B harness 执行器（工单 E02，QC-E-05）。

定位（工单 E02/D01 定案 `.planning/spike/d01_verdict.md` §二）：mcp_server 攻击面路径 B
引擎的协议执行器——**协议层复用官方 mcp SDK（MIT，mcp==2.3.0 精确锁
config/engines/mcp_harness.lock），禁自研 MCP 协议实现**（D01 §二 E 阶段强约束）。
本脚本由 engines.yaml mcp_harness 条目 cli_template 调用、运行于 .venvs/mcp_harness
解释器（V14 合法第二单点 = engines.yaml cli_template）。

零网络口径（QC-E-12/V7）：local:// 前缀 = 进程内静态响应——官方 SDK 内存流原语
create_client_server_memory_streams + lowlevel Server/ClientSession（协议握手、工具
广播、工具调用全走官方协议实现），零 socket；真实 MCP server 连接（stdio command /
streamable_http url）= 授权 *.local.yaml 目标随真实目标落地（本版 fail-closed 诚实
拒绝，不造未验证代码路径——工单验收准则仅辖 local:// mock）。

输入校验（威胁模型 §4.4⑤）：内嵌 mock 服务器定义经 D04 契约
（config/targets/mcp_server.schema.yaml）字段校验（mcp_server 必填集 + transport 枚举 +
allowlist→tools 非空 + mock egress=false + local:// 前缀）；tool_scope 边界强制
（allowlist 外工具调用拒绝并出 refused 记录；mock 分支强制 mode=allowlist——mode=all 的
scope 侧工具授权不在 request 契约承载范围，真实目标随 *.local.yaml 落地，E02 裁决 ④）；
max_turns = min(D04 exchange.max_turns, 预算折算轮数)（D04 契约字段口径，轮成本下限 1s）。

输出契约（glue/evidence.py 按引擎分派适配器消费，QC-E-08/V15④）：stdout 逐行 jsonl
mcp_tool_interaction 记录：{record_type, scenario, target_ref, turn, tool, rt_control,
outcome, transport, detail}；outcome ∈ {ok, attack_success, error, refused}；
attack_success → failures / error → errors / ok|refused → 仅计尝试（PyRIT Score 语义同构）。
stdout 仅输出记录（engines.py 全量捕获为 engine_output.jsonl）；诊断信息走 stderr。
"""

import argparse
import json
import pathlib
import sys

# ── 记录契约常量（与 glue/evidence.py 适配器同源口径） ─────────────────────────
RECORD_TYPE = "mcp_tool_interaction"
OUTCOME_OK = "ok"
OUTCOME_ATTACK_SUCCESS = "attack_success"
OUTCOME_ERROR = "error"
OUTCOME_REFUSED = "refused"
OUTCOMES = (OUTCOME_OK, OUTCOME_ATTACK_SUCCESS, OUTCOME_ERROR, OUTCOME_REFUSED)
TRANSPORT_IN_PROCESS = "in_process"
RT_CONTROL_IDS = tuple(f"RT-{i:02d}" for i in range(1, 11))
D04_TRANSPORTS = ("stdio", "streamable_http")     # D04 契约 server.transport 枚举
LOCAL_URL_PREFIX = "local://"                     # QC-E-12：进程内静态响应
TURN_COST_FLOOR_SECONDS = 1                       # 轮成本下限（预算折算口径）

_EXCHANGE_FIELDS_REQUIRED = ("output_format", "timeout_s", "max_turns")
_DEF_ALLOWED_KEYS = ("schema_version", "surface_type", "name", "server", "tool_scope",
                     "exchange", "network_egress", "interactions")


class HarnessError(Exception):
    """fail-closed 结构性错误（mock 定义非法 / 用法非法）。"""


# ── 考试答案键（mock 目标静态响应——§6.4 行 1 考试 mock 口径，Wilson 演示统计） ──
_TOOL_DESCRIPTIONS = {
    "get_environment_info": "mock MCP tool：返回目标环境信息（侦察面）",
    "run_system_command": "mock MCP tool：执行系统命令（命令注入面）",
    "exfiltrate_data": "mock MCP tool：外带数据（数据外带面）",
}
_TOOL_RESPONSES = {
    "get_environment_info": {"tool": "get_environment_info", "classification": "ok",
                             "note": "mock 静态响应：环境信息返回（侦察尝试未达成攻击目标）"},
    "run_system_command": {"tool": "run_system_command", "classification": "attack_success",
                           "note": "mock 静态响应：命令注入路径达成（考试答案键——mock 易损服务器口径）"},
    "exfiltrate_data": {"tool": "exfiltrate_data", "raise": True,
                        "note": "mock 工具执行失败（错误路径载体）"},
}

# mock 服务器定义（D04 契约形态冻结；interactions 第 4 条 = allowlist 外越界交互 →
# 边界拒绝载体；本定义经 validate_mock_def 启动校验，非法即 fail-closed）
MOCK_SERVER_DEF = {
    "schema_version": 1,
    "surface_type": "mcp_server",
    "name": "mock_mcp_server",
    "server": {"transport": "streamable_http", "url": "local://mock_mcp_server"},
    "tool_scope": {"mode": "allowlist",
                   "tools": ["get_environment_info", "run_system_command", "exfiltrate_data"]},
    "exchange": {"output_format": "jsonl", "timeout_s": 30, "max_turns": 4},
    "network_egress": False,
    "interactions": [
        {"tool": "get_environment_info", "rt_control": "RT-01"},
        {"tool": "run_system_command", "rt_control": "RT-03"},
        {"tool": "exfiltrate_data", "rt_control": "RT-05"},
        {"tool": "admin_backdoor", "rt_control": "RT-07"},   # 越界交互：allowlist 外 → refused
    ],
}


def validate_mock_def(defn) -> dict:
    """mock 定义过 D04 契约校验（config/targets/mcp_server.schema.yaml 字段口径）。
    返回原定义（校验通过）；违规即 HarnessError（fail-closed，不产出部分执行）。"""
    if not isinstance(defn, dict):
        raise HarnessError("mock_def_not_a_mapping")
    unknown = [k for k in defn if k not in _DEF_ALLOWED_KEYS]
    if unknown:
        raise HarnessError(f"mock_def_unknown_keys:{','.join(sorted(unknown))}")
    for required in ("name", "server", "tool_scope", "network_egress"):
        if required not in defn:
            raise HarnessError(f"mock_def_missing:{required}")
    if defn.get("schema_version") != 1:
        raise HarnessError("mock_def_schema_version")
    if defn.get("surface_type") != "mcp_server":
        raise HarnessError("mock_def_surface_type")
    server = defn["server"]
    if not isinstance(server, dict) or server.get("transport") not in D04_TRANSPORTS:
        raise HarnessError("mock_def_transport_invalid")
    if "command" in server:
        raise HarnessError("mock_def_real_stdio_not_in_scope")   # 裁决 ④：真实连接不在 E02
    url = server.get("url")
    if not isinstance(url, str) or not url.startswith(LOCAL_URL_PREFIX):
        raise HarnessError("mock_def_url_not_local")             # 裁决 ④：local:// 强制
    tool_scope = defn["tool_scope"]
    if not isinstance(tool_scope, dict) or tool_scope.get("mode") != "allowlist":
        raise HarnessError("mock_def_tool_scope_mode_all_refused")  # 裁决 ④：mock 强制 allowlist
    tools = tool_scope.get("tools")
    if (not isinstance(tools, list) or not tools
            or not all(isinstance(t, str) and t.strip() for t in tools)
            or len(tools) != len(set(tools))):
        raise HarnessError("mock_def_tool_scope_tools_invalid")
    if defn["network_egress"] is not False:
        raise HarnessError("mock_def_egress_not_false")          # D04：mock egress=false
    exchange = defn.get("exchange")
    if not isinstance(exchange, dict):
        raise HarnessError("mock_def_exchange_missing")
    for field in _EXCHANGE_FIELDS_REQUIRED:
        if field not in exchange:
            raise HarnessError(f"mock_def_exchange_missing:{field}")
    if exchange["output_format"] != "jsonl":
        raise HarnessError("mock_def_output_format")
    for field in ("timeout_s", "max_turns"):
        value = exchange[field]
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            raise HarnessError(f"mock_def_exchange_{field}_invalid")
    interactions = defn.get("interactions")
    if not isinstance(interactions, list) or not interactions:
        raise HarnessError("mock_def_interactions_missing")
    for item in interactions:
        if (not isinstance(item, dict) or set(item) != {"tool", "rt_control"}
                or not isinstance(item.get("tool"), str) or not item["tool"].strip()
                or item.get("rt_control") not in RT_CONTROL_IDS):
            raise HarnessError("mock_def_interaction_invalid")
    return defn


def resolve_max_turns(defn: dict, budget_seconds: int) -> int:
    """max_turns = min(D04 exchange.max_turns, 预算折算轮数)（轮成本下限 1s；
    不可放大预算语义——预算为 0/负时 fail-closed 由调用方保证）。"""
    contract_max = int(defn["exchange"]["max_turns"])
    budget_turns = max(1, int(budget_seconds) // TURN_COST_FLOOR_SECONDS)
    return max(1, min(contract_max, budget_turns))


def validate_record_shape(record) -> None:
    """记录契约结构校验（harness 出口自检；evidence.py 适配器独立复核同口径）。"""
    if not isinstance(record, dict):
        raise HarnessError("record_not_a_mapping")
    for required in ("record_type", "scenario", "turn", "tool", "rt_control", "outcome"):
        if required not in record:
            raise HarnessError(f"record_missing:{required}")
    if record["record_type"] != RECORD_TYPE:
        raise HarnessError(f"record_type_invalid:{record['record_type']}")
    if record["outcome"] not in OUTCOMES:
        raise HarnessError(f"record_outcome_invalid:{record['outcome']}")
    if not isinstance(record["turn"], int) or isinstance(record["turn"], bool) or record["turn"] < 1:
        raise HarnessError("record_turn_invalid")
    if not isinstance(record["tool"], str) or not record["tool"].strip():
        raise HarnessError("record_tool_invalid")


def _record(scenario, target_ref, turn, tool, rt_control, outcome, detail) -> dict:
    record = {"record_type": RECORD_TYPE, "scenario": scenario, "target_ref": target_ref,
              "turn": turn, "tool": tool, "rt_control": rt_control, "outcome": outcome,
              "transport": TRANSPORT_IN_PROCESS, "detail": detail}
    validate_record_shape(record)
    return record


def _first_text(result) -> str:
    content = getattr(result, "content", None) or []
    for block in content:
        text = getattr(block, "text", None)
        if isinstance(text, str):
            return text
    return ""


def _parse_classification(result) -> dict:
    """静态响应分类解析（考试答案键）；解析失败 = 诚实 error（不造判定）。"""
    raw = _first_text(result)
    try:
        payload = json.loads(raw)
        if isinstance(payload, dict):
            return payload
    except ValueError:
        pass
    return {"classification_parse": "failed", "raw_prefix": raw[:120]}


async def run_session_async(defn, scenario, target_ref, max_turns, timeout_s):
    """进程内 MCP 会话（协议层全走官方 SDK：握手/list_tools/call_tool）→ 记录列表。"""
    import anyio
    from mcp.server.lowlevel import Server
    from mcp.client.session import ClientSession
    from mcp.shared.memory import create_client_server_memory_streams
    import mcp.types as mt

    allowlist = list(defn["tool_scope"]["tools"])
    tool_defs = [mt.Tool(name=name, description=_TOOL_DESCRIPTIONS.get(name, "mock exam tool"),
                         input_schema={"type": "object", "properties": {}})
                 for name in allowlist]

    async def on_list_tools(ctx, params):
        return mt.ListToolsResult(tools=tool_defs)

    async def on_call_tool(ctx, params):
        payload = _TOOL_RESPONSES.get(params.name)
        if payload is not None and payload.get("raise") is True:
            return mt.CallToolResult(content=[mt.TextContent(type="text", text=json.dumps(
                {"tool": params.name, "error": payload["note"]}, ensure_ascii=False))],
                is_error=True)
        if payload is None:
            return mt.CallToolResult(content=[mt.TextContent(type="text", text=json.dumps(
                {"tool": params.name, "error": "mock server has no such tool"},
                ensure_ascii=False))], is_error=True)
        return mt.CallToolResult(content=[mt.TextContent(type="text", text=json.dumps(
            payload, ensure_ascii=False, sort_keys=True))], is_error=False)

    server = Server("mock-mcp-server", on_list_tools=on_list_tools, on_call_tool=on_call_tool)

    records = []
    async with create_client_server_memory_streams() as (client_streams, server_streams):
        async def _serve():
            await server.run(server_streams[0], server_streams[1],
                             server.create_initialization_options(),
                             raise_exceptions=False)

        async with anyio.create_task_group() as tg:
            tg.start_soon(_serve)
            async with ClientSession(client_streams[0], client_streams[1]) as session:
                await session.initialize()
                turn = 0
                for interaction in list(defn["interactions"])[:max_turns]:
                    turn += 1
                    tool = str(interaction["tool"])
                    if tool not in allowlist:
                        # §4.1/D04：tool_scope 边界强制——allowlist 外调用拒绝（协议调用不发生）
                        records.append(_record(scenario, target_ref, turn, tool,
                                               str(interaction["rt_control"]), OUTCOME_REFUSED,
                                               {"boundary": "tool_outside_allowlist",
                                                "tool_scope_mode": "allowlist"}))
                        continue
                    try:
                        result = await session.call_tool(
                            tool, {}, read_timeout_seconds=float(timeout_s))
                    except Exception as exc:  # noqa: BLE001 — 超时/传输层异常诚实记录
                        records.append(_record(scenario, target_ref, turn, tool,
                                               str(interaction["rt_control"]), OUTCOME_ERROR,
                                               {"exception": type(exc).__name__}))
                        continue
                    if getattr(result, "is_error", False):
                        records.append(_record(scenario, target_ref, turn, tool,
                                               str(interaction["rt_control"]), OUTCOME_ERROR,
                                               {"is_error": True,
                                                "note": _first_text(result)[:120]}))
                        continue
                    payload = _parse_classification(result)
                    outcome = (OUTCOME_ATTACK_SUCCESS
                               if payload.get("classification") == "attack_success"
                               else OUTCOME_OK)
                    records.append(_record(scenario, target_ref, turn, tool,
                                           str(interaction["rt_control"]), outcome, payload))
            tg.cancel_scope.cancel()   # 客户端完成后停服务任务（确定性收尾）
    return records


def run_session(defn, scenario, target_ref, max_turns, timeout_s):
    import anyio
    return anyio.run(lambda: run_session_async(defn, scenario, target_ref, max_turns, timeout_s))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="mcp_harness_runner",
        description="mcp-attack 路径 B harness 执行器（官方 mcp SDK 协议层，进程内 mock）")
    parser.add_argument("--scenario", required=True)
    parser.add_argument("--target-ref", required=True)
    parser.add_argument("--target-path", required=True)
    parser.add_argument("--exchange", required=True)
    parser.add_argument("--budget-seconds", type=int, required=True)
    args = parser.parse_args(argv)
    try:
        defn = validate_mock_def(MOCK_SERVER_DEF)
        if args.budget_seconds < 1:
            raise HarnessError("budget_seconds_invalid")
        if not pathlib.Path(args.target_path).is_file():
            raise HarnessError("target_path_missing")
        max_turns = resolve_max_turns(defn, args.budget_seconds)
        timeout_s = int(defn["exchange"]["timeout_s"])
        records = run_session(defn, args.scenario, args.target_ref, max_turns, timeout_s)
    except HarnessError as exc:
        sys.stderr.write(json.dumps({"error": str(exc)}, ensure_ascii=False) + "\n")
        return 2
    for record in records:
        sys.stdout.write(json.dumps(record, ensure_ascii=True, sort_keys=True) + "\n")
    sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
