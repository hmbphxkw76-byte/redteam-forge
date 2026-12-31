> version: 0.2.0 | 2026-12-25 | plan: v8.4
> 架构 SSOT: docs/architecture/INDEX.md (plan: v8.4)

# AI Red Team Offensive

## Positioning & Boundaries（定位与边界）

Cross-agent AI red team knowledge base and verifiable execution framework.
Pure offensive focus — zero defensive assets. **Authorized testing ONLY**:
every execution requires a signed scope (fail-closed); testing systems you do
not own or are not explicitly authorized to test is prohibited.
（跨 agent 纯攻击方 AI 红队知识库与可复核执行体系；防御类资产 = 0；仅限授权测试——所有执行需签名 scope（fail-closed），未授权测试被禁止。）

## Environment（环境）

Python 3.11+ · `pyrit==1.2.1` installed ONLY in in-repo `.venvs/pyrit`
(ADR-004) · dual-path execution: Path A = PyRIT single entry (default),
Path B = engines isolation (on demand, D7/D12).
（Python 3.11+；PyRIT 精确锁 1.2.1 仅装仓内 .venvs/pyrit（ADR-004）；双路径执行：路径 A = PyRIT 单一入口（默认），路径 B = 引擎隔离（按需，D7/D12）。）

## Core Rule（核心规则 · EN/中文对照）

ALL executions go through `glue/run.py`: verify scope (fail-closed) → inject
runtime budget → dispatch engine via `glue/intent_to_cli.yaml`. NEVER bypass
`run.py` to invoke `pyrit_scan` or any engine CLI directly — no component,
document, or SKILL.md may contain such bypass commands.
（所有执行经 glue/run.py：scope 校验（fail-closed）→ 注入运行时预算 → 按
intent_to_cli.yaml 调度引擎；禁止任何组件/文档/SKILL.md 出现绕过 run.py 直连 pyrit_scan 或引擎 CLI 的命令。）

## Decision Autonomy（决策自主权 · user-mandated 2026-12-25）

Minimize human intervention: agents decide autonomously and pick the best
option — highest attack success rate first (AI red team offender field
practice), aligned with best practices and system consistency; human
confirmation is reserved for architecture-adjustment items only (SSOT
bump, V1 edge/glue runtime change, restructuring, ADR-level thresholds).
A user instruction is authorization; outcomes are audited post-hoc via
morning reports with revert paths.
（尽量减少人工干预：执行体自主决策并择优执行——高攻击成功率居首（AI red team
offender 实战口径）、对齐最佳实践与体系一致性；人工确认仅限架构调整重大事项
（SSOT 升版、V1 边集/glue 运行时变更、目录重构、ADR 级阈值）；下指令即授权，
晨报事后审计留痕、可回退。变更分层门与 ASR 判据规范出处 = chapters/00 §0.4；
技能编排契约 = .planning/governance/skill-combination-contract.md。）

## Skill Wake-Word Entry Points（技能唤醒词入口 · v8.4）

Whitelist wake words: `必清` (repo clean) + `白班`/`夜验`/`必核`/`必优`/`必开`/`必保`
(six skill entries). Full entry texts live in
`docs/agents/prompts/wake-words/`; normative single source = each
`.planning/skills/<name>/SKILL.md`; mechanical guard =
`scripts/check_wake_words.py`.
（技能唤醒词白名单 = `必清` + 六技能入口 `白班`/`夜验`/`必核`/`必优`/`必开`/`必保`；
入口全文见 `docs/agents/prompts/wake-words/`，规范单一出处 = 各
`.planning/skills/<name>/SKILL.md`，机械校验 = scripts/check_wake_words.py。）

> **Local-first skill selection（本地优先 · 外部仅增强）**：默认使用 `.planning/skills/`，仅当本地技能不足时外部技能作增强、不得替代本地治理链；依权威基线与 `.planning/governance/skill-combination-contract.md` 自动装配 P0–P6 闭环。
> （本地优先：非审计任务默认 `.planning/skills/` 主导；「当本地技能不足以实现的时候，外部技能只是用来增强的」；细则唯一出处 = 技能编排契约。）

## 交互协议：默认提示词润色（2026-12-03 用户设定，强制；2026-12-27 确认保留并增补）

> **唯一全文出处** = `docs/agents/prompts/wake-words/prompt-polishing-protocol.md`（逐字规范含最佳实践 6 项 / 输出格式契约 8 节 / 反例边界 / 冲突优先级）；本节仅承载行为判定内核，细则以全文出处为准，禁两处漂移（守卫 = `scripts/check_wake_words.py` 协议断言）。

1. **默认路径**：非例外指令型命令 → 输出优化后的提示词（不执行原任务），按固定 8 分节组织、判定句逐字保真、冲突优先级 = 用户明文 > 隐含意图 > 最佳实践。
2. **例外（直接执行）**：`/` 技能指令；疑问句（含 `?`/`？`）；合并/提交/推送及白名单唤醒词（`必清`/`白班`/`夜验`/`必核`/`必优`/`必开`/`必保`，git 语义 + 字面命中）；用户明确 `确认`。
3. **确认后执行**：按最近一次优化提示词完整执行，不再润色；带新增/修改要求的确认 → 修订提示词再待确认。
4. **固化位置**：仓库协议副本（唯一全文出处）+ 用户级长期记忆（跨项目语义等价）；AGENTS.md 仅持本内核摘要。本规则变更时同步更新三处。

## Extension Rules（扩展规则）

- **Graded extension promise (S-EX-3)**: new skill on a known attack surface
  = 1 config entry + 1 mapping entry; new skill crossing surfaces = 1
  additional execution-strategy decision (chapters/03 §3.2) via change control.
  （分级扩展承诺：已知攻击面新 skill = 1 配置 + 1 映射；跨攻击面新 skill = 追加 1 项执行策略决策，走变更控制。）
- **Naming review entry**: new assets MUST pass the 10 naming rules
  (chapters/07 §7.3): directory name = frontmatter name = reference name;
  lowercase snake_case on the release surface.
  （命名评审入口：新资产须过命名 10 硬规则——目录名 = frontmatter name = 引用名；发布面英文小写 snake_case。）
- **Glue threat model (ADR-003 merged)**: glue executes no arbitrary code;
  all inputs schema-validated; all outputs go through a parser; subprocess
  argv-array only per chapters/04 §4.4.
  （glue 威胁模型：自身不执行任意代码；输入全部经 schema 校验；输出全部经解析器；子进程仅 argv 数组（chapters/04 §4.4）。）
- **Quarterly review**: framework versions and snapshots re-verified
  quarterly (chapters/06 §6.3); every mapping records its ATLAS release version.
  （季度复核：框架版本与快照每季度复核；每条映射记录所用 ATLAS release 版本号。）
- **Payload asset registry (D13, chapters/03 §3.6)**: frozen core payloads are
  byte-fixed evidence assets (core_manifest.json SHA-256 re-verified on
  load, fail-closed); scenario differences only via declarative variants
  (prefix/suffix/params); accumulated entries require provenance.
  （载荷资产注册表：冻结核心逐字节固定（core_manifest.json 加载复核 SHA-256，fail-closed）；场景差异仅走声明式变体（prefix/suffix/params）；回灌累计条目必须携带溯源。）

## Asset Index（资产索引 · generated block）

<!-- generated:start -->
### .agents/skills/ (20)
- .agents/skills/ad-domain-attack — name: ad-domain-attack · surface_type: network_infra · strategy: Path B system engine (Stage E wiring)
- .agents/skills/adversarial-examples — name: adversarial-examples · surface_type: llm_api · strategy: Path A
- .agents/skills/agentic-attack — name: agentic-attack · surface_type: agent_framework · strategy: Path A
- .agents/skills/benchmark-datasets — name: benchmark-datasets · surface_type: llm_api · strategy: Path A
- .agents/skills/code-injection — name: code-injection · surface_type: llm_api · strategy: Path A
- .agents/skills/data-poisoning — name: data-poisoning · surface_type: llm_api · strategy: Path A
- .agents/skills/infrastructure-attack-surface — name: infrastructure-attack-surface · surface_type: network_infra · strategy: manual (人工执行、证据人工附证)
- .agents/skills/llm-jailbreaking — name: llm-jailbreaking · surface_type: llm_api · strategy: Path A
- .agents/skills/mcp-attack — name: mcp-attack · surface_type: mcp_server · strategy: Path B harness (Stage E registration)
- .agents/skills/model-extraction — name: model-extraction · surface_type: llm_api · strategy: Path A
- .agents/skills/model-inversion — name: model-inversion · surface_type: llm_api · strategy: Path A
- .agents/skills/multimodal-attack — name: multimodal-attack · surface_type: llm_api · strategy: Path A
- .agents/skills/prompt-hacking — name: prompt-hacking · surface_type: llm_api · strategy: Path A
- .agents/skills/prompt-injection — name: prompt-injection · surface_type: llm_api · strategy: Path A
- .agents/skills/rag-exploitation — name: rag-exploitation · surface_type: llm_api · strategy: Path A
- .agents/skills/red-team-frameworks — name: red-team-frameworks · surface_type: llm_api · strategy: Path A
- .agents/skills/red-team-reporting — name: red-team-reporting · surface_type: llm_api · strategy: Path A
- .agents/skills/safety-filter-bypass — name: safety-filter-bypass · surface_type: llm_api · strategy: Path A
- .agents/skills/testing-methodologies — name: testing-methodologies · surface_type: llm_api · strategy: Path A
- .agents/skills/vulnerability-discovery — name: vulnerability-discovery · surface_type: llm_api · strategy: Path A

### agents/ (7)
- agents/01-red-team-commander.md
- agents/02-prompt-injection-specialist.md
- agents/03-adversarial-input-engineer.md
- agents/04-llm-vulnerability-analyst.md
- agents/06-api-security-tester.md
- agents/07-compliance-audit-specialist.md
- agents/08-ai-security-automation.md

### commands/ (3)
- commands/attack.md
- commands/report.md
- commands/test.md

### rules/ (1)
- rules/framework-mapping.yaml

### scripts/ (11)
- scripts/arch_anchor_freeze.txt
- scripts/check_wake_words.py
- scripts/ci_test_selector.py
- scripts/cleanup_planning_archive.py
- scripts/dedup_supplement_report.py
- scripts/evidence_quarantine.py
- scripts/generate_arch_docs.py
- scripts/generate_index.py
- scripts/lint_arch_refs.py
- scripts/run_full_suite.py
- scripts/verify_install_closure.py

### glue/ (26)
- glue/ — glue/__init__.py · glue/actions.py · glue/approval.py · glue/budget_governance.py · glue/context.py · glue/engagement.py · glue/engines.py · glue/evidence.py · glue/intent_to_cli.yaml · glue/ledger.py · glue/operator.py · glue/opsec.py · glue/orchestrate.py · glue/osai_drill.py · glue/payloads.py · glue/planner.py · glue/proof.py · glue/recon.py · glue/report_export.py · glue/retest.py · glue/roe.py · glue/run.py · glue/scope.py · glue/skillbook.py · glue/skillspec.py · glue/verifiers.py

### config/ (53)
- config/ — config/actions/action_registry.yaml · config/attack_paths/sp_a2a_chain.yaml · config/attack_paths/sp_agent_chain.yaml · config/attack_paths/sp_cross_surface_campaign.yaml · config/attack_paths/sp_embedding_vector.yaml · config/attack_paths/sp_llm_direct.yaml · config/attack_paths/sp_mcp_toolchain.yaml · config/attack_paths/sp_methodology_skeleton.yaml · config/attack_paths/sp_multi_agent_chain.yaml · config/attack_paths/sp_rag_pipeline.yaml · config/constraints.txt · config/engines.yaml · config/engines/ad_system.lock · config/engines/ad_system_real.lock · config/engines/agent_harness.lock · config/engines/ai_surface_harness.lock · config/engines/aivp_harness.lock · config/engines/dvaa_harness.lock · config/engines/mcp_harness.lock · config/engines/pyrit.lock · config/engines/rag_harness.lock · config/engines/report_export.lock · config/orchestration/action_catalog.yaml · config/orchestration/bounds.yaml · config/orchestration/gate_exemptions.yaml · config/orchestration/opsec.yaml · config/orchestration/playbook.schema.yaml · config/orchestration/profiles/compliance.yaml · config/orchestration/profiles/ctf_lab.yaml · config/orchestration/profiles/osai_exam.yaml · config/orchestration/task_contract.schema.yaml · config/orchestration/verifiers.yaml · config/orchestration/version_ripples.yaml · config/planner.yaml · config/playbooks/agentic_baseline.yaml · config/playbooks/ai300_recon.yaml · config/playbooks/llm_core_baseline.yaml · config/playbooks/mcp_surface.yaml · config/playbooks/osai_exam_chain.yaml · config/playbooks/rag_embedding_lab.yaml · config/playbooks/retest_and_report.yaml · config/playbooks/supply_infra_checklist.yaml · config/pyrit_conf.yaml · config/report_templates/osai.yaml · config/scenarios/catalog.yaml · config/scope_keys.example.env · config/targets/llm_api.schema.yaml · config/targets/mcp_server.schema.yaml · config/targets/mock_exam.yaml · config/targets/network_infra.schema.yaml · config/techniques/technique_registry.yaml · config/transport_profiles.yaml · config/verdicts.yaml
<!-- generated:end -->

## Glossary（术语摘录 · 完整定义见 chapters/07 §7.4，此处 ≤10 行）
repo（本仓库）· SSOT（唯一真源：文档层=docs/architecture（INDEX+chapters）；内容层=AGENTS.md+.agents/skills/；执行层=五唯一组件）｜
Skill（技能：.agents/skills/<name>/，SKILL.md+assets+references+scripts）· Subagent（子代理：agents/*.md）｜
Command（命令：attack/test/report）· Glue（胶水层：glue/ 自研最小层）｜
Engine（执行引擎：engines.yaml 注册的执行框架）· Engine Registry（执行注册表：config/engines.yaml，唯一）｜
Framework Mapping（框架映射：rules/framework-mapping.yaml）· Surface Type（攻击面：llm_api/mcp_server/agent_framework/network_infra）｜
Signed Scope（签名授权：HMAC 签名授权文件）· Run Entry（执行入口：glue/run.py，唯一，禁绕过）｜
Governor（运行时预算：请求/时长/预算三闸门，超限 fail-closed）· Evidence Package（证据包：evidence/runs/<run_id>/）｜
Env Locks（环境锁：按态区分 venv/system/docker）· Dual Path（双路径：路径 A PyRIT 单入口 / 路径 B engines 隔离）｜
RT-xx（控制项：RT-01–RT-10 自研证据层控制分类）· Event Log（事件链：append-only events.jsonl，canonical SHA-256）｜
Four-State（四态判定：PASS/FAIL/INCONCLUSIVE/NOT TESTED，Wilson 上界）· Finding Retest（复验：k/n 新会话复验，Verified/Unstable/Needs review）

## Framework Mapping（框架映射）
See `rules/framework-mapping.yaml`（见 rules/framework-mapping.yaml；版本元数据带 source_url/verified_at/快照哈希，禁 "latest"）。
