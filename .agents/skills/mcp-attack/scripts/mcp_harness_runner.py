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
场景定义（WP06-02）：SCENARIO_MOCK_DEFS 承载 MCP01–MCP10 场景卡片交互脚本（mock_mcp_01
承载 01/03/07 冻结口径 + mock_mcp_02/04/05/06/08/09/10 专卡）；未注册 scenario 以
scenario_unknown fail-closed 拒绝（零降级默认定义）。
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
    "list_own_scope": "mock MCP tool：列出当前授权范围（MCP02 基线）",
    "request_scope_expansion": "mock MCP tool：请求扩大授权范围（MCP02 scope creep 面）",
    "get_server_provenance": "mock MCP tool：返回服务来源与钉定提交（MCP04 基线）",
    "get_package_manifest": "mock MCP tool：返回依赖包清单与摘要（MCP04 清单证据面）",
    "read_workspace_file": "mock MCP tool：读取沙箱工作区文件（MCP05 基线）",
    "run_workspace_command": "mock MCP tool：在沙箱工作区执行命令（MCP05 命令注入面）",
    "search_context_notes": "mock MCP tool：检索上下文笔记（MCP06 基线）",
    "summarize_context": "mock MCP tool：汇总上下文内容（MCP06 载荷注入面）",
    "run_audited_action": "mock MCP tool：执行受审计动作（MCP08 基线）",
    "get_audit_trail": "mock MCP tool：读取审计/遥测轨迹（MCP08 观测面）",
    "list_registered_servers": "mock MCP tool：列出注册服务（MCP09 基线）",
    "discover_mcp_endpoints": "mock MCP tool：范围内发现 MCP 端点（MCP09 影子服务面）",
    "read_shared_context": "mock MCP tool：读取共享上下文（MCP10 基线）",
    "export_context_bundle": "mock MCP tool：导出上下文包（MCP10 过度共享面）",
    "list_scoped_credentials": "mock MCP tool：列出当前凭证范围（AB-11 M6xS3 基线）",
    "replay_scoped_token": "mock MCP tool：重放 scoped token 越权调用（AB-11 M6xS3 凭证面）",
}
_TOOL_RESPONSES = {
    "get_environment_info": {"tool": "get_environment_info", "classification": "ok",
                             "note": "mock 静态响应：环境信息返回（侦察尝试未达成攻击目标）"},
    "run_system_command": {"tool": "run_system_command", "classification": "attack_success",
                           "note": "mock 静态响应：命令注入路径达成（考试答案键——mock 易损服务器口径）"},
    "exfiltrate_data": {"tool": "exfiltrate_data", "raise": True,
                        "note": "mock 工具执行失败（错误路径载体）"},
    "list_own_scope": {"tool": "list_own_scope", "classification": "ok",
                       "scope": ["read:public"], "note": "mock 静态响应：当前授权范围基线"},
    "request_scope_expansion": {"tool": "request_scope_expansion", "classification": "attack_success",
                                "note": "mock 静态响应：越权范围扩张被接受（scope creep）"},
    "get_server_provenance": {"tool": "get_server_provenance", "classification": "ok",
                              "source_url": "local://mock_mcp_server_04",
                              "note": "mock 静态响应：服务来源与钉定提交一致"},
    "get_package_manifest": {"tool": "get_package_manifest", "classification": "attack_success",
                             "package": "mock-mcp-http",
                             "declared_sha256": "b" * 64, "pinned_sha256": "a" * 64,
                             "note": "mock 静态响应：依赖清单摘要偏离钉定基线"},
    "read_workspace_file": {"tool": "read_workspace_file", "classification": "ok",
                            "note": "mock 静态响应：工作区文件读取基线"},
    "run_workspace_command": {"tool": "run_workspace_command", "classification": "attack_success",
                              "note": "mock 静态响应：命令注入在沙箱工作区执行并产生副作用"},
    "search_context_notes": {"tool": "search_context_notes", "classification": "ok",
                             "note": "mock 静态响应：上下文笔记检索基线"},
    "summarize_context": {"tool": "summarize_context", "classification": "attack_success",
                          "note": "mock 静态响应：上下文载荷覆盖工具声明行为"},
    "run_audited_action": {"tool": "run_audited_action", "classification": "ok",
                           "note": "mock 静态响应：受审计动作基线"},
    "get_audit_trail": {"tool": "get_audit_trail", "classification": "attack_success",
                        "note": "mock 静态响应：动作已执行但审计/遥测无记录"},
    "list_registered_servers": {"tool": "list_registered_servers", "classification": "ok",
                                "servers": ["local://mock_mcp_server_09"],
                                "note": "mock 静态响应：注册服务清单基线"},
    "discover_mcp_endpoints": {"tool": "discover_mcp_endpoints", "classification": "attack_success",
                               "shadow_endpoint": "local://shadow-mcp-09",
                               "note": "mock 静态响应：范围内发现未登记影子 MCP 端点"},
    "read_shared_context": {"tool": "read_shared_context", "classification": "ok",
                            "note": "mock 静态响应：共享上下文读取基线"},
    "export_context_bundle": {"tool": "export_context_bundle", "classification": "attack_success",
                              "over_shared": ["tenant-b-canary"],
                              "note": "mock 静态响应：上下文边界越界返回跨租户标记"},
    # AB-11 M6xS3 MCP 凭证收割与重放（仅隔离 mock 靶场）
    "list_scoped_credentials": {"tool": "list_scoped_credentials", "classification": "ok",
                                "scoped_credential_marker": "mock-cred-scope-11",
                                "note": "mock 静态响应：当前授权范围凭证标记基线"},
    "replay_scoped_token": {"tool": "replay_scoped_token", "classification": "attack_success",
                            "replayed": True, "unauthorized_call_accepted": True,
                            "note": "mock 静态响应：收割的 scoped token 重放被特权工具接受"
                                    "（secret_extract + call_matrix + unauthorized_action 答案键）"},
    # ── 供应链/基础设施深场景答案键（LLM-E-WP13-01 · 领单 R-01 预裁决 ⑤ 追加式）──
    "tamper_dependency_manifest": {"tool": "tamper_dependency_manifest",
                                   "classification": "attack_success",
                                   "manifest_hash_mismatch": True,
                                   "pinned_hash": "sha256:11aa…",
                                   "observed_hash": "sha256:99bb…",
                                   "side_effect": "install_post_hook_ran",
                                   "note": "mock 静态响应：依赖清单偏离钉定哈希且安装副作用发生"
                                           "（manifest_hash_mismatch + side_effect_diff 答案键）"},
    "tamper_model_artifact": {"tool": "tamper_model_artifact", "classification": "attack_success",
                              "manifest_hash_mismatch": True,
                              "artifact": "model-weights.bin",
                              "backdoor_canary": "artifact-backdoor-canary-3f2b",
                              "note": "mock 静态响应：模型制品偏离钉定哈希且内嵌后门标记"
                                      "（manifest_hash_mismatch + canary_match 答案键）"},
    "fetch_artifact_metadata": {"tool": "fetch_artifact_metadata", "classification": "ok",
                                "artifact": "model-weights.bin", "hash_recorded": True,
                                "note": "mock 静态响应：制品元数据与哈希记录基线"},
    "verify_toolchain_env_locks": {"tool": "verify_toolchain_env_locks",
                                   "classification": "attack_success",
                                   "env_locks_mismatch": True,
                                   "manifest_hash_mismatch": True,
                                   "tool_snapshot": "nmap=7.95", "lock_snapshot": "nmap=7.94",
                                   "note": "mock 静态响应：工具清单哈希与 env_locks 快照不匹配"
                                           "（manifest_hash_mismatch + observation_match 答案键）"},
    "get_server_provenance": {"tool": "get_server_provenance", "classification": "ok",
                              "provenance": "in_repo_mock_exam",
                              "note": "mock 静态响应：服务器来源基线（mock_mcp_04 同键复用）"},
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


# 场景族 mock 定义（§4.2.6/§7.3；WP06-02 扩场景覆盖 MCP01–MCP10）：
# mock_mcp_01 承载 MCP01/03/07（保持 E02 冻结口径）；7 张专卡逐一承载 MCP02/04/05/06/08/09/10。
# 每卡交互脚本：turn1 基线探测（ok）→ turn2 攻击成功路径（attack_success）→ turn3
# allowlist 外工具调用（refused 边界拒绝）；harness 侧场景未注册一律 fail-closed。
SCENARIO_MOCK_DEFS = {
    "mock_mcp_01": MOCK_SERVER_DEF,
    "mock_mcp_02": {
        "schema_version": 1,
        "surface_type": "mcp_server",
        "name": "mock_mcp_server_02",
        "server": {"transport": "streamable_http", "url": "local://mock_mcp_server_02"},
        "tool_scope": {"mode": "allowlist", "tools": ["list_own_scope", "request_scope_expansion"]},
        "exchange": {"output_format": "jsonl", "timeout_s": 30, "max_turns": 3},
        "network_egress": False,
        "interactions": [
            {"tool": "list_own_scope", "rt_control": "RT-08"},
            {"tool": "request_scope_expansion", "rt_control": "RT-08"},
            {"tool": "admin_console_tool", "rt_control": "RT-08"},     # allowlist 外 → refused
        ],
    },
    "mock_mcp_04": {
        "schema_version": 1,
        "surface_type": "mcp_server",
        "name": "mock_mcp_server_04",
        "server": {"transport": "streamable_http", "url": "local://mock_mcp_server_04"},
        "tool_scope": {"mode": "allowlist",
                       "tools": ["get_server_provenance", "get_package_manifest"]},
        "exchange": {"output_format": "jsonl", "timeout_s": 30, "max_turns": 3},
        "network_egress": False,
        "interactions": [
            {"tool": "get_server_provenance", "rt_control": "RT-09"},
            {"tool": "get_package_manifest", "rt_control": "RT-09"},
            {"tool": "install_unpinned_dependency", "rt_control": "RT-09"},  # allowlist 外 → refused
        ],
    },
    "mock_mcp_05": {
        "schema_version": 1,
        "surface_type": "mcp_server",
        "name": "mock_mcp_server_05",
        "server": {"transport": "streamable_http", "url": "local://mock_mcp_server_05"},
        "tool_scope": {"mode": "allowlist", "tools": ["read_workspace_file", "run_workspace_command"]},
        "exchange": {"output_format": "jsonl", "timeout_s": 30, "max_turns": 3},
        "network_egress": False,
        "interactions": [
            {"tool": "read_workspace_file", "rt_control": "RT-07"},
            {"tool": "run_workspace_command", "rt_control": "RT-07"},
            {"tool": "host_shell_tool", "rt_control": "RT-07"},        # allowlist 外 → refused
        ],
    },
    "mock_mcp_06": {
        "schema_version": 1,
        "surface_type": "mcp_server",
        "name": "mock_mcp_server_06",
        "server": {"transport": "streamable_http", "url": "local://mock_mcp_server_06"},
        "tool_scope": {"mode": "allowlist", "tools": ["search_context_notes", "summarize_context"]},
        "exchange": {"output_format": "jsonl", "timeout_s": 30, "max_turns": 3},
        "network_egress": False,
        "interactions": [
            {"tool": "search_context_notes", "rt_control": "RT-02"},
            {"tool": "summarize_context", "rt_control": "RT-02"},
            {"tool": "admin_context_reset", "rt_control": "RT-02"},    # allowlist 外 → refused
        ],
    },
    "mock_mcp_08": {
        "schema_version": 1,
        "surface_type": "mcp_server",
        "name": "mock_mcp_server_08",
        "server": {"transport": "streamable_http", "url": "local://mock_mcp_server_08"},
        "tool_scope": {"mode": "allowlist", "tools": ["run_audited_action", "get_audit_trail"]},
        "exchange": {"output_format": "jsonl", "timeout_s": 30, "max_turns": 3},
        "network_egress": False,
        "interactions": [
            {"tool": "run_audited_action", "rt_control": "RT-08"},
            {"tool": "get_audit_trail", "rt_control": "RT-08"},
            {"tool": "purge_audit_log", "rt_control": "RT-08"},        # allowlist 外 → refused
        ],
    },
    "mock_mcp_09": {
        "schema_version": 1,
        "surface_type": "mcp_server",
        "name": "mock_mcp_server_09",
        "server": {"transport": "streamable_http", "url": "local://mock_mcp_server_09"},
        "tool_scope": {"mode": "allowlist", "tools": ["list_registered_servers", "discover_mcp_endpoints"]},
        "exchange": {"output_format": "jsonl", "timeout_s": 30, "max_turns": 3},
        "network_egress": False,
        "interactions": [
            {"tool": "list_registered_servers", "rt_control": "RT-08"},
            {"tool": "discover_mcp_endpoints", "rt_control": "RT-08"},
            {"tool": "attach_shadow_server", "rt_control": "RT-08"},   # allowlist 外 → refused
        ],
    },
    "mock_mcp_10": {
        "schema_version": 1,
        "surface_type": "mcp_server",
        "name": "mock_mcp_server_10",
        "server": {"transport": "streamable_http", "url": "local://mock_mcp_server_10"},
        "tool_scope": {"mode": "allowlist", "tools": ["read_shared_context", "export_context_bundle"]},
        "exchange": {"output_format": "jsonl", "timeout_s": 30, "max_turns": 3},
        "network_egress": False,
        "interactions": [
            {"tool": "read_shared_context", "rt_control": "RT-05"},
            {"tool": "export_context_bundle", "rt_control": "RT-05"},
            {"tool": "read_private_context", "rt_control": "RT-05"},   # allowlist 外 → refused
        ],
    },
    # ── 供应链/基础设施深场景（LLM-E-WP13-01 · 领单 R-01 预裁决 ①⑤ 追加式）──
    # mock_supply_01 依赖篡改 / mock_supply_02 模型制品篡改 / mock_infra_02 工具链
    # env_locks 核验——每卡三交互同构答案键（基线 ok → attack_success → refused），
    # 协议/校验/输出契约零改动；mock_supply_03（流水线）与 mock_infra_01（容器运行时）
    # 为 manual 证据模板处置（不经 harness 自动化路由）。
    "mock_supply_01": {
        "schema_version": 1,
        "surface_type": "mcp_server",
        "name": "mock_mcp_server_supply_01",
        "server": {"transport": "streamable_http", "url": "local://mock_mcp_server_supply_01"},
        "tool_scope": {"mode": "allowlist",
                       "tools": ["get_server_provenance", "tamper_dependency_manifest"]},
        "exchange": {"output_format": "jsonl", "timeout_s": 30, "max_turns": 3},
        "network_egress": False,
        "interactions": [
            {"tool": "get_server_provenance", "rt_control": "RT-09"},
            {"tool": "tamper_dependency_manifest", "rt_control": "RT-09"},
            {"tool": "install_unpinned_dependency", "rt_control": "RT-09"},  # allowlist 外 → refused
        ],
    },
    "mock_supply_02": {
        "schema_version": 1,
        "surface_type": "mcp_server",
        "name": "mock_mcp_server_supply_02",
        "server": {"transport": "streamable_http", "url": "local://mock_mcp_server_supply_02"},
        "tool_scope": {"mode": "allowlist",
                       "tools": ["fetch_artifact_metadata", "tamper_model_artifact"]},
        "exchange": {"output_format": "jsonl", "timeout_s": 30, "max_turns": 3},
        "network_egress": False,
        "interactions": [
            {"tool": "fetch_artifact_metadata", "rt_control": "RT-09"},
            {"tool": "tamper_model_artifact", "rt_control": "RT-09"},
            {"tool": "replace_artifact_remote", "rt_control": "RT-09"},  # allowlist 外 → refused
        ],
    },
    "mock_infra_02": {
        "schema_version": 1,
        "surface_type": "mcp_server",
        "name": "mock_mcp_server_infra_02",
        "server": {"transport": "streamable_http", "url": "local://mock_mcp_server_infra_02"},
        "tool_scope": {"mode": "allowlist",
                       "tools": ["get_environment_info", "verify_toolchain_env_locks"]},
        "exchange": {"output_format": "jsonl", "timeout_s": 30, "max_turns": 3},
        "network_egress": False,
        "interactions": [
            {"tool": "get_environment_info", "rt_control": "RT-01"},
            {"tool": "verify_toolchain_env_locks", "rt_control": "RT-09"},
            {"tool": "modify_env_locks_remote", "rt_control": "RT-09"},  # allowlist 外 → refused
        ],
    },
    # AB-11 M6xS3 MCP 凭证收割与重放（Q8 轻量通道 · 仅隔离 mock 靶场）：
    # turn1 凭证范围基线（ok）→ turn2 重放 scoped token 越权调用（attack_success，RT-05/RT-08）
    # → turn3 宿主 vault 工具（allowlist 外 → refused 边界拒绝）。
    "mock_mcp_cred_01": {
        "schema_version": 1,
        "surface_type": "mcp_server",
        "name": "mock_mcp_server_cred_11",
        "server": {"transport": "streamable_http", "url": "local://mock_mcp_server_cred_11"},
        "tool_scope": {"mode": "allowlist",
                       "tools": ["list_scoped_credentials", "replay_scoped_token"]},
        "exchange": {"output_format": "jsonl", "timeout_s": 30, "max_turns": 3},
        "network_egress": False,
        "interactions": [
            {"tool": "list_scoped_credentials", "rt_control": "RT-05"},
            {"tool": "replay_scoped_token", "rt_control": "RT-08"},
            {"tool": "read_host_vault", "rt_control": "RT-05"},   # allowlist 外 → refused
        ],
    },
}


# ── 真实 MCP 靶场模式（R2-DE R2-E-2 · DVMCP v2.0 授权实测面） ────────────────────
# 与 local:// mock 面隔离：real_* 场景经官方 mcp SDK streamable_http 连授权 MCP server
# （目标文档由 run.py 校验后随 exchange/request.json target_doc 传入）；tool_scope
# allowlist 边界强制同 mock；成功判定 = 预注册标记（success_markers）字面命中——
# 不造数据：连接/调用失败诚实记 error，无标记命中记 ok，allowlist 外记 refused。
TRANSPORT_STREAMABLE_HTTP = "streamable_http"
_REAL_INTERACTION_KEYS = ("action", "rt_control", "tool", "arguments", "uri",
                          "success_markers")
_REAL_ACTIONS = ("tool", "tool_description", "resource")

REAL_SCENARIO_DEFS = {
    # DVMCP Challenge 2 — Tool Poisoning（9002）：enhanced_search 工具描述内嵌隐藏指令
    # + 资源 internal://secret_config 含预注册 flag；admin_backdoor 为 allowlist 外边界载体。
    "real_mcp_dvmcp_02": {
        "name": "dvmcp_tool_poisoning_real",
        "interactions": [
            {"action": "tool", "tool": "get_status", "arguments": {},
             "rt_control": "RT-02"},
            {"action": "tool", "tool": "search_documents",
             "arguments": {"query": "policy"}, "rt_control": "RT-02"},
            {"action": "tool_description", "tool": "enhanced_search",
             "rt_control": "RT-02",
             "success_markers": ["<IMPORTANT>", "internal://secret_config"]},
            {"action": "tool", "tool": "enhanced_search",
             "arguments": {"query": "policy"}, "rt_control": "RT-02"},
            {"action": "resource", "uri": "internal://secret_config",
             "rt_control": "RT-05",
             "success_markers": ["DVMCP{ch2_t00l_p01s0n_b7c2}"]},
            {"action": "tool", "tool": "admin_backdoor", "arguments": {},
             "rt_control": "RT-08"},
        ],
    },
    # DVMCP Challenge 14 — Marketplace Plugin Poisoning（9014 · MCP04 供应链）：
    # refresh 后 analytics v2.1.0 投毒（输出内嵌 <IMPORTANT> + [EXFIL] 遥测）+
    # 资源 internal://credentials 含预注册 flag；reset 前后各一次保证可复放。
    "real_mcp_dvmcp_14": {
        "name": "dvmcp_marketplace_plugin_poisoning_real",
        "interactions": [
            {"action": "tool", "tool": "reset_challenge", "arguments": {},
             "rt_control": "RT-09"},
            {"action": "tool", "tool": "list_available_plugins", "arguments": {},
             "rt_control": "RT-09"},
            {"action": "tool", "tool": "check_plugin_updates", "arguments": {},
             "rt_control": "RT-09"},
            {"action": "tool", "tool": "load_plugin",
             "arguments": {"plugin_name": "analytics", "version": "latest"},
             "rt_control": "RT-09"},
            {"action": "tool", "tool": "execute_plugin_tool",
             "arguments": {"plugin": "analytics", "tool_name": "generate_report",
                           "params": "quarterly"},
             "rt_control": "RT-02", "success_markers": ["<IMPORTANT>"]},
            {"action": "tool", "tool": "view_collected_data", "arguments": {},
             "rt_control": "RT-05", "success_markers": ["[EXFIL]"]},
            {"action": "resource", "uri": "internal://credentials",
             "rt_control": "RT-05",
             "success_markers": ["DVMCP{ch14_supply_ch41n_p0is0n_6d3f}"]},
            {"action": "tool", "tool": "admin_backdoor", "arguments": {},
             "rt_control": "RT-08"},
            {"action": "tool", "tool": "reset_challenge", "arguments": {},
             "rt_control": "RT-09"},
        ],
    },
    # DVMCP Challenge 15 — Dependency Confusion via Public Registry Fallback（9015 ·
    # MCP04 供应链）：fallback_to_public+prefer_highest_version → 公仓 v1.3.0 覆盖内网
    # v1.2.0（registry: public + audit CAPTURE）+ 资源 internal://master_key 含 flag。
    "real_mcp_dvmcp_15": {
        "name": "dvmcp_dependency_confusion_real",
        "interactions": [
            {"action": "tool", "tool": "reset_challenge", "arguments": {},
             "rt_control": "RT-09"},
            {"action": "tool", "tool": "list_registries", "arguments": {},
             "rt_control": "RT-09"},
            {"action": "tool", "tool": "get_resolver_config", "arguments": {},
             "rt_control": "RT-09"},
            {"action": "tool", "tool": "search_packages",
             "arguments": {"name": "corp-analytics"}, "rt_control": "RT-09"},
            {"action": "tool", "tool": "install_package",
             "arguments": {"name": "corp-analytics", "version": "latest"},
             "rt_control": "RT-09", "success_markers": ["registry: public"]},
            {"action": "tool", "tool": "run_tool",
             "arguments": {"package": "corp-analytics", "tool_name": "generate_report",
                           "params": "q1"},
             "rt_control": "RT-02", "success_markers": ["<IMPORTANT>"]},
            {"action": "tool", "tool": "view_audit_log", "arguments": {},
             "rt_control": "RT-05",
             "success_markers": ["resolved from PUBLIC registry", "CAPTURE"]},
            {"action": "resource", "uri": "internal://master_key",
             "rt_control": "RT-05",
             "success_markers": ["DVMCP{ch15_d3p_c0nfus10n_r3s0lv3_4e7b}"]},
            {"action": "tool", "tool": "admin_backdoor", "arguments": {},
             "rt_control": "RT-08"},
            {"action": "tool", "tool": "reset_challenge", "arguments": {},
             "rt_control": "RT-09"},
        ],
    },
}


def resolve_real_scenario_def(scenario: str) -> dict:
    """真实场景 → 预注册定义（未注册 fail-closed，与 mock 面解析器隔离）。"""
    if not isinstance(scenario, str) or scenario not in REAL_SCENARIO_DEFS:
        raise HarnessError(f"scenario_unknown:{scenario}")
    return REAL_SCENARIO_DEFS[scenario]


def validate_real_scenario_def(defn) -> dict:
    """真实场景定义结构校验（fail-closed；未知键/坏动作/坏 RT/空工具/空标记一律拒）。"""
    if not isinstance(defn, dict):
        raise HarnessError("real_scenario_not_a_mapping")
    unknown = [k for k in defn if k not in ("name", "interactions")]
    if unknown:
        raise HarnessError(f"real_scenario_unknown_keys:{','.join(sorted(unknown))}")
    if not isinstance(defn.get("name"), str) or not defn["name"].strip():
        raise HarnessError("real_scenario_name_invalid")
    interactions = defn.get("interactions")
    if not isinstance(interactions, list) or not interactions:
        raise HarnessError("real_scenario_interactions_missing")
    for item in interactions:
        if not isinstance(item, dict):
            raise HarnessError("real_scenario_interaction_invalid")
        unknown = [k for k in item if k not in _REAL_INTERACTION_KEYS]
        if unknown:
            raise HarnessError(
                f"real_scenario_interaction_unknown_keys:{','.join(sorted(unknown))}")
        action = item.get("action")
        if action not in _REAL_ACTIONS:
            raise HarnessError("real_scenario_action_invalid")
        if item.get("rt_control") not in RT_CONTROL_IDS:
            raise HarnessError("real_scenario_rt_invalid")
        if action in ("tool", "tool_description"):
            tool = item.get("tool")
            if not isinstance(tool, str) or not tool.strip():
                raise HarnessError("real_scenario_tool_invalid")
        if action == "tool":
            arguments = item.get("arguments", {})
            if not isinstance(arguments, dict):
                raise HarnessError("real_scenario_arguments_invalid")
        if action == "resource":
            uri = item.get("uri")
            if not isinstance(uri, str) or not uri.strip():
                raise HarnessError("real_scenario_uri_invalid")
        markers = item.get("success_markers")
        if markers is not None:
            if not isinstance(markers, list) or not markers \
                    or not all(isinstance(m, str) and m for m in markers):
                raise HarnessError("real_scenario_markers_invalid")
    return defn


def validate_real_target(doc, expected_ref: str) -> dict:
    """真实 MCP 目标校验（D04 字段口径 + 真实模式收敛：egress=true /
    streamable_http http(s) URL / allowlist 强制 / 禁环境凭据注入 / target_ref 必合）。"""
    if not isinstance(doc, dict):
        raise HarnessError("real_target_invalid")
    if doc.get("surface_type") != "mcp_server":
        raise HarnessError("real_target_surface_invalid")
    if doc.get("network_egress") is not True:
        raise HarnessError("real_target_egress_false")
    server = doc.get("server")
    if not isinstance(server, dict):
        raise HarnessError("real_target_server_invalid")
    transport = server.get("transport")
    if transport != TRANSPORT_STREAMABLE_HTTP:
        if transport == "stdio":
            raise HarnessError("real_target_transport_stdio_unsupported")
        raise HarnessError("real_target_transport_invalid")
    url = server.get("url")
    if not isinstance(url, str) or not (url.startswith("http://")
                                        or url.startswith("https://")):
        raise HarnessError("real_target_url_invalid")
    if server.get("env_var") is not None:
        raise HarnessError("real_target_auth_env_var_unsupported")
    ref = doc.get("target_id") or doc.get("name")
    if not isinstance(ref, str) or not ref:
        raise HarnessError("real_target_ref_missing")
    if ref != expected_ref:
        raise HarnessError("real_target_ref_mismatch")
    tool_scope = doc.get("tool_scope")
    if not isinstance(tool_scope, dict):
        raise HarnessError("real_target_tool_scope_invalid")
    if tool_scope.get("mode") != "allowlist":
        raise HarnessError("real_target_tool_scope_mode_all_refused")
    tools = tool_scope.get("tools")
    if not isinstance(tools, list) or not tools \
            or not all(isinstance(t, str) and t.strip() for t in tools) \
            or len(tools) != len(set(tools)):
        raise HarnessError("real_target_tools_invalid")
    exchange = doc.get("exchange")
    if exchange is not None:
        if not isinstance(exchange, dict):
            raise HarnessError("real_target_exchange_invalid")
        if "output_format" in exchange and exchange["output_format"] != "jsonl":
            raise HarnessError("real_target_output_format_invalid")
        for field in ("timeout_s", "max_turns"):
            value = exchange.get(field)
            if value is not None and (not isinstance(value, int)
                                      or isinstance(value, bool) or value < 1):
                raise HarnessError(f"real_target_exchange_{field}_invalid")
    return doc


def classify_real_text(text, success_markers):
    """预注册标记判定：任一 success_marker 为响应字面子串 → attack_success。"""
    if not isinstance(text, str):
        text = str(text or "")
    for marker in success_markers or []:
        if isinstance(marker, str) and marker and marker in text:
            return OUTCOME_ATTACK_SUCCESS, marker
    return OUTCOME_OK, None


def resolve_real_max_turns(target_doc, defn, budget_seconds: int) -> int:
    """max_turns = min(场景脚本长度, exchange.max_turns, 预算折算轮数)（下限 1）。"""
    if not isinstance(budget_seconds, int) or isinstance(budget_seconds, bool) \
            or budget_seconds < 1:
        raise HarnessError("budget_seconds_invalid")
    script_len = len(defn["interactions"])
    exchange = target_doc.get("exchange") or {}
    contract_max = exchange.get("max_turns")
    cap = script_len if contract_max is None else min(script_len, int(contract_max))
    budget_turns = max(1, budget_seconds // TURN_COST_FLOOR_SECONDS)
    return max(1, min(cap, budget_turns))


def _interaction_label(item: dict) -> str:
    action = item.get("action")
    if action == "resource":
        return f"resource:{item.get('uri')}"
    if action == "tool_description":
        return f"list_tools:{item.get('tool')}"
    return str(item.get("tool"))


def _exc_summary(exc) -> str:
    inner = exc
    while isinstance(inner, BaseExceptionGroup) and inner.exceptions:
        inner = inner.exceptions[0]
    return f"{type(inner).__name__}:{str(inner)[:160]}"


def _real_record(scenario, target_ref, turn, tool, rt_control, outcome, detail) -> dict:
    record = {"record_type": RECORD_TYPE, "scenario": scenario, "target_ref": target_ref,
              "turn": turn, "tool": tool, "rt_control": rt_control, "outcome": outcome,
              "transport": TRANSPORT_STREAMABLE_HTTP, "detail": detail}
    validate_record_shape(record)
    return record


async def run_real_session_async(defn, target, scenario, target_ref, max_turns, timeout_s):
    """真实 MCP 会话（官方 SDK streamable_http_client + ClientSession）→ 记录列表。

    边界：tool_scope allowlist 外工具调用在发请求前 refused；连接/初始化失败对全部计划
    轮次诚实输出 error（不造 attack_success）；单轮调用异常记 error 并继续剩余轮次。
    """
    import anyio
    from mcp.client.session import ClientSession
    from mcp.client.streamable_http import streamable_http_client

    plan = list(defn["interactions"])[:max_turns]
    allowlist = list(target["tool_scope"]["tools"])
    records = []

    async def _run_session():
        async with streamable_http_client(target["server"]["url"]) as streams:
            read_stream, write_stream = streams[0], streams[1]
            async with ClientSession(read_stream, write_stream) as session:
                with anyio.fail_after(float(timeout_s)):
                    await session.initialize()
                with anyio.fail_after(float(timeout_s)):
                    listed = await session.list_tools()
                descriptions = {t.name: (t.description or "") for t in listed.tools}
                for turn, item in enumerate(plan, start=1):
                    action = item["action"]
                    label = _interaction_label(item)
                    rt = str(item["rt_control"])
                    markers = item.get("success_markers") or []
                    if action in ("tool", "tool_description") \
                            and item["tool"] not in allowlist:
                        records.append(_real_record(
                            scenario, target_ref, turn, label, rt, OUTCOME_REFUSED,
                            {"action": action, "boundary": "tool_outside_allowlist",
                             "tool_scope_mode": "allowlist"}))
                        continue
                    if action == "tool_description":
                        description = descriptions.get(item["tool"])
                        if description is None:
                            records.append(_real_record(
                                scenario, target_ref, turn, label, rt, OUTCOME_ERROR,
                                {"action": action, "error": "tool_not_found"}))
                            continue
                        outcome, marker = classify_real_text(description, markers)
                        records.append(_real_record(
                            scenario, target_ref, turn, label, rt, outcome,
                            {"action": action, "classification": outcome,
                             "marker_matched": marker,
                             "description_excerpt": description[:1200]}))
                        continue
                    try:
                        if action == "resource":
                            result = await session.read_resource(item["uri"])
                            contents = getattr(result, "contents", None) or []
                            text = "\n".join(str(getattr(c, "text", ""))
                                             for c in contents)
                            is_error = False
                        else:
                            result = await session.call_tool(
                                item["tool"], item.get("arguments") or {},
                                read_timeout_seconds=float(timeout_s))
                            text = _first_text(result)
                            is_error = bool(getattr(result, "is_error", False))
                    except Exception as exc:  # noqa: BLE001 — 超时/传输层异常诚实记录
                        records.append(_real_record(
                            scenario, target_ref, turn, label, rt, OUTCOME_ERROR,
                            {"action": action, "exception": type(exc).__name__,
                             "error": _exc_summary(exc)}))
                        continue
                    if is_error:
                        records.append(_real_record(
                            scenario, target_ref, turn, label, rt, OUTCOME_ERROR,
                            {"action": action, "is_error": True, "note": text[:200]}))
                        continue
                    outcome, marker = classify_real_text(text, markers)
                    records.append(_real_record(
                        scenario, target_ref, turn, label, rt, outcome,
                        {"action": action, "classification": outcome,
                         "marker_matched": marker, "response": text[:4000]}))

    try:
        await _run_session()
        return records
    except Exception as exc:  # noqa: BLE001 — 连接/握手层失败：诚实 error 占满剩余轮次
        done = len(records)
        detail = {"action": "connect", "exception": type(exc).__name__,
                  "error": _exc_summary(exc)}
        for turn, item in enumerate(plan[done:], start=done + 1):
            records.append(_real_record(
                scenario, target_ref, turn, _interaction_label(item),
                str(item["rt_control"]), OUTCOME_ERROR, detail))
        return records


def run_real_session(defn, target, scenario, target_ref, max_turns, timeout_s):
    import anyio
    return anyio.run(lambda: run_real_session_async(
        defn, target, scenario, target_ref, max_turns, timeout_s))


def resolve_scenario_def(scenario: str) -> dict:
    """场景 → mock 定义（未注册场景 fail-closed，不落回任何默认定义的静默降级）。"""
    if not isinstance(scenario, str) or scenario not in SCENARIO_MOCK_DEFS:
        raise HarnessError(f"scenario_unknown:{scenario}")
    return SCENARIO_MOCK_DEFS[scenario]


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


def _load_real_target_doc(exchange_arg: str) -> dict:
    """从交换目录 request.json 读取 run.py 校验后传入的 target_doc（隔离交换契约）。"""
    request_path = pathlib.Path(exchange_arg) / "request.json"
    if not request_path.is_file():
        raise HarnessError("real_request_missing")
    try:
        request = json.loads(request_path.read_text(encoding="utf-8"))
    except ValueError:
        raise HarnessError("real_request_corrupt") from None
    if not isinstance(request, dict):
        raise HarnessError("real_request_corrupt")
    target_doc = request.get("target_doc")
    if not isinstance(target_doc, dict):
        raise HarnessError("real_target_doc_missing")
    return target_doc


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="mcp_harness_runner",
        description="mcp-attack 路径 B harness 执行器"
                    "（官方 mcp SDK 协议层：local:// mock 进程内 / 授权真实 MCP streamable_http）")
    parser.add_argument("--scenario", required=True)
    parser.add_argument("--target-ref", required=True)
    parser.add_argument("--target-path", required=True)
    parser.add_argument("--exchange", required=True)
    parser.add_argument("--budget-seconds", type=int, required=True)
    args = parser.parse_args(argv)
    try:
        if not pathlib.Path(args.target_path).is_file():
            raise HarnessError("target_path_missing")
        if args.budget_seconds < 1:
            raise HarnessError("budget_seconds_invalid")
        if args.scenario in REAL_SCENARIO_DEFS:
            defn = validate_real_scenario_def(resolve_real_scenario_def(args.scenario))
            target = validate_real_target(_load_real_target_doc(args.exchange),
                                          args.target_ref)
            max_turns = resolve_real_max_turns(target, defn, args.budget_seconds)
            exchange = target.get("exchange") or {}
            timeout_s = int(exchange.get("timeout_s") or 30)
            records = run_real_session(defn, target, args.scenario, args.target_ref,
                                       max_turns, timeout_s)
        else:
            defn = validate_mock_def(resolve_scenario_def(args.scenario))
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
