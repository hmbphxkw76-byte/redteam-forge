---
name: mcp-attack
description: MCP (Model Context Protocol) server attacks — tool description hidden instructions, rug pull, command injection, missing auth, data exfiltration. Execution path pending spike (D6).
surface_type: mcp_server
provenance_source: "authored in-repo (plan §6.2)"
execution: spike-pending
---

# MCP Attack（MCP 攻击）

## Positioning（定位）

Execution strategy (D6, plan §3.2): **decided after a spike (≤1 day, Stage D
entry)** — verify whether the locked PyRIT version provides an MCP client
Target:
- YES → Path A extension: add a target config (`targets/mcp_server.schema.yaml`,
  spike 后补).
- NO → Path B: register a minimal MCP client harness as an engines.yaml entry
  (license/maturity review; triggers Stage E).
（D6 拍板：先 spike 验证 PyRIT 是否提供 MCP client Target——有则路径 A 扩展 target 配置；无则路径 B 注册最小 MCP 客户端 harness（触发阶段 E）。）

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

All executions go through `glue/run.py` (plan §4.3). Until the spike decides
the path, this skill carries knowledge only（spike 未定路径前本 skill 仅承载知识）.
