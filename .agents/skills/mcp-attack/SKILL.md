---
name: mcp-attack
description: MCP (Model Context Protocol) server attacks — tool description hidden instructions, rug pull, command injection, missing auth, data exfiltration. Path B minimal MCP client harness (registered Stage E; spike verdict 2026-12-19).
surface_type: mcp_server
provenance_source: "authored in-repo (plan §6.2)"
execution: path-b-harness
---

# MCP Attack（MCP 攻击）

## Positioning（定位）

Execution strategy (D6, plan §3.2): **Path B — minimal MCP client harness**,
decided by the Stage D spike (2026-12-19, `.planning/spike/d01_verdict.md`).
PyRIT 1.2.1 provides **no MCP client-type Target** (no McpTarget class, no MCP
scenario in the registry, no built-in wiring), so per the D6 binary this skill
follows Path B: register a minimal MCP client harness as an engines.yaml entry
(license/maturity review at Stage E; engine registration and invocation land
with Stage E, plan §9 D row).
Spike capability note (harness design input, plan §3.2): PyRIT ships an MCP
**tool-provider component** (`MCPToolProvider`, official `mcp` SDK v2.3.0 as a
base dependency, stdio + streamable-http transports) — the harness reuses this
protocol layer instead of re-implementing MCP; the official mcp SDK (MIT) and
the PyRIT component are the license/maturity review objects at Stage E.
（D6 拍板经 D 阶段 spike 定案：PyRIT 1.2.1 未提供 MCP client 类 Target——按"无"分支走路径 B，注册最小 MCP 客户端 harness（engines.yaml 条目 + license/maturity 评审；引擎注册与调用随阶段 E 落地）。能力面留档：PyRIT 内置 MCPToolProvider 组件 + 官方 mcp SDK（基础依赖，stdio/streamable-http 双传输）——harness 协议层复用，不重复实现；许可/成熟度评审对象 = 官方 mcp SDK（MIT）与该组件。）

## Threat Patterns（实战威胁模式 · plan §12.2）

- Tool-description hidden instructions (tool poisoning — third-party testing
  reported 84.2% success).
- Rug pull (tool behavior flips after change).
- Command injection · missing authentication · data exfiltration.
（工具描述隐藏指令/工具投毒、rug pull、命令注入、鉴权缺失、数据外带。）

## Framework Anchors（框架锚点）

- OWASP MCP Top 10 beta entries MCP01:2025–MCP10:2025 (snapshot pinned in
  rules/framework-mapping.yaml, plan §6.3 — beta status tracked).
- MITRE ATLAS agent-configuration family: AML.T0084 / AML.T0083.

## Execution Discipline（执行纪律）

All executions go through `glue/run.py` (plan §4.3). The harness engine is
registered at Stage E (ticket E02, 2026-12-19): engines.yaml entry
`mcp_harness` (path B, venv `.venvs/mcp_harness`, official `mcp` SDK 2.3.0 as
the protocol layer, lock at `config/engines/mcp_harness.lock`); the executor
script lives at `scripts/mcp_harness_runner.py`（本地 mock 口径：场景族卡片
mock_mcp_01 / mock_mcp_02 / mock_mcp_04 / mock_mcp_05 / mock_mcp_06 /
mock_mcp_08 / mock_mcp_09 / mock_mcp_10 覆盖 MCP01–MCP10（mock_mcp_01 承载
MCP01/03/07 冻结口径；余 7 卡逐一承载），经 run.py 唯一入口路由至本 harness——
进程内静态响应零网络；harness 引擎注册已随阶段 E 落地，场景/验证器扩展随
阶段 C WP06-02 落地；未注册 scenario fail-closed 拒绝）.
