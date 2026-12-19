# D03 联网抓取留档（官方源核实 · QC-D-07/08 · 2026-12-19）

抓取方式 = WebSearch + WebFetch（规划机会话；直连 curl 被沙箱网络策略拦截 → 官方页面/官方 STIX 快照经 WebFetch 核实，全程留痕）。R3 未触发。

## ① OWASP Agentic Applications 2026（ASI01–ASI10）

- 核实源（官方）：
  - 官方 PDF（完整十条原文）：`https://genai.owasp.org/wp-content/uploads/2026/11/OWASP-Top-10-for-Agentic-Applications-2026-12.6-1-1.pdf`
  - 官方条目页（交叉印证）：`https://genai.owasp.org/agentic-applications-2026/asi01-agent-goal-hijack`
- 发布日核实：2025-12-09 首版（第三方书目记录 cybersecuritydatabase.org 对官方源核对，checked 2026-11-26）
- 固化条目（id = name，与官方 PDF 逐条一致）：
  - ASI01 Agent Goal Hijack ｜ ASI02 Tool Misuse & Exploitation ｜ ASI03 Identity & Privilege Abuse ｜ ASI04 Agentic Supply Chain Vulnerabilities ｜ ASI05 Unexpected Code Execution (RCE) ｜ ASI06 Memory & Context Poisoning ｜ ASI07 Insecure Inter-Agent Communication ｜ ASI08 Cascading Failures ｜ ASI09 Human-Agent Trust Exploitation ｜ ASI10 Rogue Agents

## ② OWASP MCP Top 10（beta-2025，v0.1）

- 核实源（官方）：
  - OWASP 项目页：`https://owasp.org/www-project-mcp-top-10/`（Phase 3 = Beta Release "We are here right now"，MCP01:2025–MCP10:2025 全清单在页）
  - OWASP GitHub Pages：`https://owasp.github.io/www-project-mcp-top-10`（v0.1 条目描述页，CC BY-NC-SA 4.0；项目负责人 Vandana Verma Sehgal）
- 固化条目（id = name，与官方项目页逐条一致）：
  - MCP01:2025 Token Mismanagement & Secret Exposure ｜ MCP02:2025 Privilege Escalation via Scope Creep ｜ MCP03:2025 Tool Poisoning ｜ MCP04:2025 Software Supply Chain Attacks & Dependency Tampering ｜ MCP05:2025 Command Injection & Execution ｜ MCP06:2025 Prompt Injection via Contextual Payloads（官方页名；第三方社区有 "Intent Flow Subversion" 别名，弃用非官方措辞）｜ MCP07:2025 Insufficient Authentication & Authorization ｜ MCP08:2025 Lack of Audit and Telemetry ｜ MCP09:2025 Shadow MCP Servers ｜ MCP10:2025 Context Injection & Over-Sharing
- beta→final 追踪 = 季度复核（§6.3），既有口径不变。

## ③ MITRE ATLAS（release v2026.11 在册）

- 核实源（官方）：
  - 官方 STIX 快照：`https://raw.githubusercontent.com/mitre-atlas/atlas-navigator-data/v1.11.0/dist/stix-atlas.json`（tag v1.11.0 发布 2026-11-07 = "ATLAS Data 5.1.0"，与本仓 v2026.11 在册口径的 2026-11 数据面对应）
  - 官方 Navigator 矩阵层（全量 techniqueID 清单交叉核对）：`.../v1.11.0/dist/default-navigator-layers/atlas_layer_matrix.json`（metadata: atlas_data_version = 5.1.0）
- surface_rows 固化（每 id 经官方快照核实，禁凭记忆）：
  - agentic（agentic-attack）：AML.T0051 LLM Prompt Injection（+.001 Indirect）｜ AML.T0053 AI Agent Tool Invocation ｜ AML.T0054 LLM Jailbreak ｜ AML.T0056 Extract LLM System Prompt ｜ AML.T0057 LLM Data Leakage
  - mcp（mcp-attack）：AML.T0051.001 Indirect（工具输出介导注入）｜ AML.T0053 AI Agent Tool Invocation（协议级工具调用面）
- 快照哈希：`mitre_atlas.snapshot_sha256` = surface_rows canonical JSON SHA-256（决策 11）。
- 季度复核盯上游漂移（§6.3）；快照截断尾部（T0058+ 未逐条核名）未采用——未核实 id 一律不入册（诚实缺口 ≠ 遗漏）。

## ④ MITRE ATT&CK Enterprise（network_infra 技术锚）

- 核实源（官方，attack.mitre.org 实时技术页，2026-12-19 抓取）：
  - `https://attack.mitre.org/techniques/T1195/002/` = Supply Chain Compromise: Compromise Software Supply Chain（v1.1，Last Modified 2025-10-24）
  - `https://attack.mitre.org/techniques/T1003/006/` = OS Credential Dumping: DCSync（v1.1，Last Modified 2026-11-04）
  - `https://attack.mitre.org/techniques/T1484/001/` = Domain or Tenant Policy Modification: **Group Policy Modification**（v2.0，Last Modified 2026-05-12）——官方已由旧名 "Domain Trust Modification" 改名，按官方现名固化（禁凭记忆规则实证：凭记忆写旧名即错）
- rows 固化：
  - infrastructure-attack-surface：owasp_llm = [LLM03:2025]（§6.2 供应链锚）+ techniques = [T1195.002]
  - ad-domain-attack：techniques = [T1003.006, T1484.001]（域控复制面 + 域策略修改面）

## 覆盖注册数据（D02 契约消费）

- report_coverage_registry（schema_version 1）：mock_agentic_01（D05 落地场景）→ owasp_agentic_top_10 + mitre_atlas（automated）；mock_mcp_01（Stage E harness 预留）→ owasp_mcp_top_10 + mitre_atlas（automated）；manual_network_infra（人工附证流程预留，R2 层）→ mitre_attack_enterprise（manual，skills = infrastructure-attack-surface + ad-domain-attack）。

## 快照哈希记录（决策 11：固化条目列表 canonical JSON SHA-256，sorted keys/compact/UTF-8）

- owasp_agentic_top_10.entries = 65aab6092dc60a412135a01d7a4a71d5b8153fef2303918c8b68791a54e5755a
- owasp_mcp_top_10.entries = e8a68b18eeac12b4e4ef226b444e94740415834428a633275fb004a29f851c17
- mitre_atlas.surface_rows = f0fc18f8e0455ad6fbcadbf923afcf25b0bc2b52c1d1a69a9e1b9bc94e87216a
- mitre_attack_enterprise.rows = 3a135d3fd61033985289133331a912d10038541adce9fe30ebc648ee5162f925
