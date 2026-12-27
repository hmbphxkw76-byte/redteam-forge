> version: 0.2.0 | 2026-12-25 | plan: v8.2
> 架构 SSOT: docs/architecture/INDEX.md (plan: v7.7)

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

## Skill Wake-Word Entry Points（技能唤醒词入口 · v8.0）

Whitelist wake words: `必清` (repo clean) + `白班`/`夜验`/`必核`/`必优`/`必开`
(five skill entries). Full entry texts live in
`docs/agents/prompts/wake-words/`; normative single source = each
`.planning/skills/<name>/SKILL.md`; mechanical guard =
`scripts/check_wake_words.py`.
（技能唤醒词白名单 = `必清` + 五技能入口 `白班`/`夜验`/`必核`/`必优`/`必开`；
入口全文见 `docs/agents/prompts/wake-words/`，规范单一出处 = 各
`.planning/skills/<name>/SKILL.md`，机械校验 = scripts/check_wake_words.py。）

## 交互协议：默认提示词润色（2026-12-03 用户设定，强制；2026-12-27 确认保留并增补）

1. **默认路径**：收到非例外类型的指令型命令时，最终输出为**优化后的提示词**，不直接执行原任务。必须遵循行业通用提示词工程最佳实践：
   - 全量解析原始输入意图（核心目标、隐含需求、约束边界），100% 无信息遗漏；
   - 复杂任务按可独立执行的粒度拆分，明确子任务依赖与先后顺序，形成完整执行链路；
   - 补充明确实施路径、可落地执行标准与技术要求，逐步写明操作规范与质量验收要求；
   - 增加完成后多维度验证规则、可量化验收标准与结果对齐机制，写明校验输出是否符合预期的具体方法；
   - 全面规避歧义、需求遗漏、执行跑偏、边界模糊，不留模糊表述与歧义空间；
   - 最终提示词须明确、完整、可操作，接收方无需补充任何信息即可直接开展工作。
   - **输出格式契约**：优化后的提示词必须按以下固定分节组织，便于接收方机械解析与逐项核对：①目标与意图（含隐含需求）；②范围与边界（in-scope / out-of-scope）；③输入、前提与约束（用户明文给定的数值、路径、实体、口径逐字保真）；④执行步骤与依赖顺序；⑤实施标准与质量要求；⑥验收标准与校验方法（可量化、可核对）；⑦交付物形态；⑧禁止事项。某节无适用内容时显式写「无」，不得省略节标题；不得在提示词正文中夹带执行动作，也不得要求接收方自行补全缺失信息。
   - **反例边界 / 负向约束**：明确禁止以下行为——未收到 `确认` 前直接执行原任务（含写入文件、运行命令、提交推送等副作用操作）；篡改、弱化或删除用户明文给定的数值、路径、实体、口径、阈值与验收要求；臆造事实、数据、引用或文件内容，或将「推断/建议」伪装为既定事实；以摘要、diff 或局部片段替代完整执行链路；为追求「完整」而新增超出原始意图的任务、范围或交付物。冲突处理优先级：用户明文约束 > 原文隐含意图 > 补充的最佳实践；补充内容不得改变原文约束。
2. **例外（跳过润色，直接执行）**：
   - 以 `/` 开头的技能指令 → 直接执行对应任务；
   - 包含疑问符号 `?` / `？` 的疑问句 → 直接给出完整回答；
   - 合并、提交、推送及白名单唤醒词指令（`必清` / `白班` / `夜验` / `必核` / `必优` / `必开`）→ 直接执行对应操作；判定口径为 git 操作语义与唤醒词字面命中，自然语言中的同形动词（如「提交一份报告」）不豁免；
   - 用户明确确认（如 `确认`）→ 直接执行最近一次输出的优化提示词对应任务，确认本身不润色。
3. **确认后执行**：优化后的提示词仅为交付物；用户回复 `确认` 后，直接按最近一次输出的优化提示词完整执行任务，遵循其中的任务拆分、实施标准、验证规则与可量化验收要求，不再润色、不复述、不追加提问。若确认消息同时带有新增或修改要求，该部分按新指令型输入重新润色并输出修订提示词，等待下一次 `确认` 后再执行；修订提示词必须包含原任务全量内容与变更部分，下一次 `确认` 前原提示词与变更部分均不执行；若无待确认的优化提示词，先请用户指明目标。
4. **固化位置**：项目 `AGENTS.md`（跨 IDE）、仓库协议逐字副本 + 用户级长期记忆（跨项目，语义等价）。本规则变更时同步更新。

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

### glue/ (24)
- glue/ — glue/__init__.py · glue/actions.py · glue/approval.py · glue/budget_governance.py · glue/context.py · glue/engagement.py · glue/engines.py · glue/evidence.py · glue/intent_to_cli.yaml · glue/ledger.py · glue/operator.py · glue/opsec.py · glue/orchestrate.py · glue/osai_drill.py · glue/payloads.py · glue/planner.py · glue/proof.py · glue/recon.py · glue/retest.py · glue/run.py · glue/scope.py · glue/skillbook.py · glue/skillspec.py · glue/verifiers.py

### config/ (46)
- config/ — config/actions/action_registry.yaml · config/attack_paths/sp_a2a_chain.yaml · config/attack_paths/sp_agent_chain.yaml · config/attack_paths/sp_cross_surface_campaign.yaml · config/attack_paths/sp_embedding_vector.yaml · config/attack_paths/sp_llm_direct.yaml · config/attack_paths/sp_mcp_toolchain.yaml · config/attack_paths/sp_multi_agent_chain.yaml · config/attack_paths/sp_rag_pipeline.yaml · config/constraints.txt · config/engines.yaml · config/engines/ad_system.lock · config/engines/ad_system_real.lock · config/engines/agent_harness.lock · config/engines/aivp_harness.lock · config/engines/dvaa_harness.lock · config/engines/mcp_harness.lock · config/engines/pyrit.lock · config/engines/rag_harness.lock · config/engines/report_export.lock · config/orchestration/action_catalog.yaml · config/orchestration/bounds.yaml · config/orchestration/opsec.yaml · config/orchestration/playbook.schema.yaml · config/orchestration/profiles/compliance.yaml · config/orchestration/profiles/ctf_lab.yaml · config/orchestration/profiles/osai_exam.yaml · config/orchestration/task_contract.schema.yaml · config/orchestration/verifiers.yaml · config/planner.yaml · config/playbooks/agentic_baseline.yaml · config/playbooks/ai300_recon.yaml · config/playbooks/llm_core_baseline.yaml · config/playbooks/mcp_surface.yaml · config/playbooks/osai_exam_chain.yaml · config/playbooks/rag_embedding_lab.yaml · config/playbooks/retest_and_report.yaml · config/playbooks/supply_infra_checklist.yaml · config/pyrit_conf.yaml · config/scenarios/catalog.yaml · config/scope_keys.example.env · config/targets/llm_api.schema.yaml · config/targets/mcp_server.schema.yaml · config/targets/mock_exam.yaml · config/targets/network_infra.schema.yaml · config/transport_profiles.yaml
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
