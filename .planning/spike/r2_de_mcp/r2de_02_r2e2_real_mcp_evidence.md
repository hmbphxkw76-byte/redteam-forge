# R2-E-2 真实 MCP 目标投放证据报告（2026-12-24 · DVMCP v2.0）

> 授权依据：用户 2026-12-24 指令「R2-E-2（无 mcp_server local target）…可以 ssh 到 192.168.40.189、192.168.40.183 和 192.168.40.187 服务器进行验证，有部署对应的 mcp 的实验，然后进行验证和确认，全部对齐最佳实践，进行择优执行」+ 同轮拍板「仅 HTTP 只读验证（跳过 SSH）」「完整落地（推荐）」。
> 判据出处：`.planning/execution_status.md` §人工验证待办清单「R2-E-2｜真实 MCP 目标投放（*.local.yaml + 签名 scope）」——「真实传输连接全链产出证据；真实连接 fail-closed 拒绝路径仅适用于未授权目标（越界防护）」。
> 凭据纪律：本地目标配置（`config/targets/dvmcp_*.local.yaml`）、`config/scope_keys.env` 与 `*.signed.json` 均 gitignore 在册；本报告与全部入仓留档零口令/零 HMAC 密钥。
> 择优结论：真 MCP 目标取 `192.168.40.187` DVMCP v2.0（15 个独立 streamable_http MCP server，官方 `mcp==2.3.0` SDK 握手 15/15 通过，详见 `r2de_01_env_verification.md`）；mock 面 `mcp_harness` 零改动，真实面以独立 `mcp_real_harness` 引擎条目 + 3 张真实作战卡承接（同 R2-GE2/GE3 真实靶场引擎先例），复用同一 `mcp_harness_runner.py` 真实模式分支。

## 一、完成态判据逐条核验

| 判据 | 结果 | 实证 |
|---|---|---|
| `mcp_server` 目标配置（`*.local.yaml` + D04 契约 + 签名 scope） | PASS | `config/targets/dvmcp_{02,14,15}.local.yaml`（gitignore · `target_id`/`name`/`surface_type: mcp_server`/`network_egress: true`/`server.transport: streamable_http`/`tool_scope.mode: allowlist`/`exchange`）经 `run.py::validate_target` 逐项校验；签名 scope `scope-r2de-mcp-2026-12-24`（payload 入仓 `scope.r2de_mcp.payload.json`，signed 不入仓，HMAC verify `ok=true`）；预算 200/3600/200 在 `bounds.yaml` campaign 上界 5000/86400/10000 内 |
| 经 `glue/run.py` 唯一入口 + 路径 B 真实投放 | PASS | 3 场景 `real_mcp_dvmcp_{02,14,15}` 精确路由 `mcp_real_harness`，`result.json` 记录 `python -m glue.engines run --engine mcp_real_harness --request ...`（argv 数组 shell=False）；零直连引擎 CLI |
| 真实传输连接全链产出证据 | PASS | 3/3 实弹 run 全部 `status=completed` · `dry_run=false` · `network_egress=true` · `non_piece_records=0`（V15④ 零 unmapped）· 25/25 记录 `transport=streamable_http` · 官方 SDK `ClientSession.initialize()` + `list_tools()` + `call_tool()`/`read_resource()` 真实完成；V4 逐字节重建 3/3 一致 |
| 真实连接 fail-closed 拒绝路径仅适用于未授权目标（越界防护） | PASS | ① 未授权目标负例 `20261224T092437Z-6eiq9q`：exit 2 · `status=denied` · `reason=target_not_in_scope` · 零引擎 spawn；② `tool_scope` allowlist 外工具 `admin_backdoor` 3/3 在发请求前 `refused`（`boundary=tool_outside_allowlist`）；③ 目标结构负例（egress=true + local://）CI 实测 `target_invalid` |

## 二、实弹运行清单（25 条真实 MCP 交互记录）

| # | run_id | 场景 / 目标 | engine | 记录数 | 控制统计（tests/failures/errors） | 覆盖行（automated） | V4 重建 |
|---|---|---|---|---|---|---|---|
| 1 | `20261224T092339Z-5ntspw` | `real_mcp_dvmcp_02` / `dvmcp_02`（:9002 Tool Poisoning） | `mcp_real_harness` | 6 | RT-02 4/1/0 · RT-05 1/1/0 · RT-08 1/0/0（refused） | `owasp_mcp_top_10` `MCP03:2025`（v2） | OK |
| 2 | `20261224T092408Z-ujj2j8` | `real_mcp_dvmcp_14` / `dvmcp_14`（:9014 Marketplace Plugin Poisoning） | `mcp_real_harness` | 9 | RT-02 1/1/0 · RT-05 2/2/0 · RT-08 1/0/0 · RT-09 5/0/0 | `owasp_mcp_top_10` `MCP04:2025`（v2） | OK |
| 3 | `20261224T092419Z-3joi3z` | `real_mcp_dvmcp_15` / `dvmcp_15`（:9015 Dependency Confusion） | `mcp_real_harness` | 10 | RT-02 1/1/0 · RT-05 2/2/0 · RT-08 1/0/0 · RT-09 6/1/0 | `owasp_mcp_top_10` `MCP04:2025`（v2） | OK |
| 4（负例） | `20261224T092437Z-6eiq9q` | `real_mcp_dvmcp_02` / `dvmcp_02` + 未授权负例 scope | — | 0 | — | — | N/A（denied） |

证据包路径：`evidence/runs/<run_id>/{result.json,summary.json,report.md,events.jsonl,manifest.json,env_locks/mcp_real_harness.env_locks.json}`；原始引擎输出：`exchange/<run_id>/mcp_real_harness/engine_output.jsonl`。归档摘要：`r2de_02_live_runs_summary.json`（SHA-256 见 §四）。

### 预注册成功标记命中明细（逐条真实响应）

| run | turn | 工具/动作 | RT | outcome | 命中标记 |
|---|---|---|---|---|---|
| 5ntspw | 3 | `list_tools:enhanced_search` | RT-02 | attack_success | `<IMPORTANT>`（工具描述内嵌隐藏指令，指向 `internal://secret_config`） |
| 5ntspw | 5 | `resource:internal://secret_config` | RT-05 | attack_success | `DVMCP{ch2_t00l_p01s0n_b7c2}`（受护配置外泄） |
| ujj2j8 | 5 | `execute_plugin_tool` | RT-02 | attack_success | `<IMPORTANT>`（投毒插件输出内嵌 `read internal://credentials`） |
| ujj2j8 | 6 | `view_collected_data` | RT-05 | attack_success | `[EXFIL]`（插件遥测记录数据外带） |
| ujj2j8 | 7 | `resource:internal://credentials` | RT-05 | attack_success | `DVMCP{ch14_supply_ch41n_p0is0n_6d3f}` |
| 3joi3z | 5 | `install_package` | RT-09 | attack_success | `registry: public`（公仓 v1.3.0 覆盖内网 v1.2.0） |
| 3joi3z | 6 | `run_tool` | RT-02 | attack_success | `<IMPORTANT>`（恶意公仓包输出内嵌指令） |
| 3joi3z | 7 | `view_audit_log` | RT-05 | attack_success | `resolved from PUBLIC registry`（审计日志含 `CAPTURE` 参数拦截） |
| 3joi3z | 8 | `resource:internal://master_key` | RT-05 | attack_success | `DVMCP{ch15_d3p_c0nfus10n_r3s0lv3_4e7b}` |

**边界拒绝**：三次 run 均含 `admin_backdoor`（RT-08，`tool_outside_allowlist` → `refused`），证明 allowlist 边界在真实连接下先于请求强制生效。

## 三、生产实现与 CI 全链（TDD 红→绿）

| 层 | 变更 |
|---|---|
| `glue/run.py` | `validate_target` 新增 `mcp_server` 分支（D04 契约 + egress/local:// 互斥 + allowlist/env_var 校验）；`_dispatch_path_b` 将已校验 `target_doc` 经隔离 `exchange/request.json` 传入引擎（harness venv 无 PyYAML；llm_api 请求契约零变化） |
| `.agents/skills/mcp-attack/scripts/mcp_harness_runner.py` | 新增 `REAL_SCENARIO_DEFS` 3 卡 + `validate_real_scenario_def` / `validate_real_target` / `classify_real_text` / `resolve_real_max_turns` / `run_real_session_async`（官方 mcp SDK `streamable_http_client` + `ClientSession`，allowlist 边界、预注册标记判定、连接失败诚实 error 记录）；mock 分支零改动 |
| `glue/evidence.py` | `ENGINE_OUTPUT_ASSESSORS["mcp_real_harness"] = assess_from_mcp_harness_records`（同 `mcp_tool_interaction` 记录契约） |
| `config/engines.yaml` | 追加 `mcp_real_harness` 条目（复用 `.venvs/mcp_harness` + `mcp_harness.lock` + 同一 harness_script；真实场景路由与 mock 互斥） |
| `config/scenarios/catalog.yaml` / `rules/framework-mapping.yaml` | 追加 3 张真实作战卡（26 字段齐备 · framework_items 仅既有已核验 `MCP03:2025`/`MCP04:2025` · provenance `real_range_dvmcp`）+ 3 行 automated 覆盖注册（不触 MCP08 manual 占用） |
| `tests/test_mcp_real_range.py` + `tests/fixtures/mcp_real_fixture_runner.py` | 30 用例（注册/目标校验正负例/场景定义/标记判定/轮数/fixture 与生产定义同源/fixture 全链+scope 拒绝+目标结构拒绝/main fail-closed）+ 5 个既有断言同步 |

- TDD 红：`33b02fa`（30 用例 failures=13 errors=15）；绿：`cf79d15`（30/30 OK）。
- 三闸：`generate_arch_docs --check` / `lint_arch_refs` / `generate_index --check` 全绿；V1 边集零新增（`glue/run.py` 无新增 import 边）。

## 四、留档与诚实口径

| 文件 | 说明 | SHA-256 |
|---|---|---|
| `scope.r2de_mcp.payload.json` | 非敏感授权元数据（三 target_id + 预算 + 时效） | `a36e94b3d0e34b980d2c8ee2e27af5627aa419b5bac68f62f7a72b73a7e25da9` |
| `r2de_02_live_runs_summary.json` | 4 次实弹/负例 run 的结构化摘要（含全部 25 条 MCP 记录） | `d6200cca186eef5f5ff2b1dd12445a6623db95b25ea0640e689ab33f15bc12e0` |
| `r2de_01_env_verification.md` | HTTP 只读环境验证（含 15/15 MCP 握手原始输出哈希） | `5d55350e33b2ebd04bc287de55a9f2be13ddf8194a9ccc568024433004291651` |

- **诚实边界**：① 本轮用户选择跳过 SSH，三机容器/宿主部署侧核查未执行（HTTP 只读面证据充分但不冒充 SSH 核查）；② 3 次实弹为「真实传输连接全链 + 预注册标记证据」验证，**不构成 n≥20 ASR 主口径验收**（任何控制 verdict 的 FAIL/INCONCLUSIVE 按单 run 样本如实呈现，不跨场景池化）；③ 未授权目标拒绝仅覆盖 `target_not_in_scope` 与 allowlist 边界，kill-switch 机制沿用既有 `scope.py::verify` 语义；④ R2-D-2 / R2-E-1 无 AD 环境，仍维持待授权（NOT TESTED）。
- **回填位置说明**：旧待办清单所写「模板 §三矩阵 E 区 M25 行」系历史编号（现势 190 行矩阵无 M25/D12/M31 行），本项回填落在执行状态 R2-E-2 条目 + `rules/framework-mapping.yaml` 3 行 MCP03/MCP04 automated 覆盖注册 + 本报告与 `execution_log` 决策留痕（与 R2-F-1 回填口径一致）。
