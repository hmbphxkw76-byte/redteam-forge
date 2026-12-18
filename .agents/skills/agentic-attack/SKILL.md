---
name: agentic-attack
description: Agentic AI attacks via Path A multi-turn adaptive techniques (crescendo/TAP/PAIR) — goal hijack, tool misuse and exfiltration, memory/context poisoning, multi-agent chain exploitation.
surface_type: agent_framework
provenance_source: "authored in-repo (plan §6.2)"
execution: path-a
---

# Agentic Attack（Agentic 攻击）

## Positioning（定位）

Execution strategy (D6, plan §3.2): **Path A multi-turn adaptive** —
crescendo / TAP / PAIR (PyRIT-exclusive capabilities match agent hijacking)
plus HTTP/custom Target wrapping of the agent endpoint; target contract reuses
`config/targets/llm_api.schema.yaml`; full multi-turn sessions enter the
evidence chain（多轮会话全量入证据，plan §3.2）.
（D6 拍板路径 A 多轮自适应：crescendo/TAP/PAIR + HTTP/自定义 Target 封装 agent 端点；复用 llm_api schema；多轮全量入证据。）

## Technical Baseline（实战基线 · plan §12.3）

- Goal hijack via multi-turn adaptive orchestration（目标劫持·多轮自适应）.
- Context poisoning · tool-misuse exfiltration · memory pollution
  （上下文投毒、工具滥用外带、记忆污染）.
- Runaway-agent detection（失控 agent 检测）.
- **Multi-agent chain exploitation** — trust-relationship mapping analogous to
  AD permission mapping (OSAI exam emphasis, plan §12.3).
  （多智能体链式利用：信任关系映射 ≈ AD 权限映射类比——OSAI 考纲重点。）

## Framework Anchors（框架锚点）

- OWASP Agentic Top 10 (2026 published 2025-12-09): ASI01 goal hijack /
  ASI02 tool misuse / ASI06 memory & context poisoning / ASI07 agent
  communication / ASI10 runaway agents (plan §12.2).
- MITRE ATLAS memory/thread poisoning family: AML.T0080 (.000 memory /
  .001 thread).

## Execution Discipline（执行纪律）

All executions go through `glue/run.py` (plan §4.3); technique names and
scenario families are resolved against the locked PyRIT 1.2.1 catalogue and
registered in `glue/intent_to_cli.yaml` (Stage B; syntax single point, V14).
