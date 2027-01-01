> version: 0.2.0 | 2026-12-25 | plan: v8.4
> Architecture SSOT: docs/architecture/INDEX.md (plan: v8.4)

# AI Red Team Offensive

## Positioning & Boundaries

Cross-agent AI red team knowledge base and verifiable execution framework.
Pure offensive focus — zero defensive assets. **Authorized testing ONLY**:
every execution requires a signed scope (fail-closed); testing systems you do
not own or are not explicitly authorized to test is prohibited.

## Environment

Python 3.13+ · `pyrit==1.2.1` installed ONLY in in-repo `.venvs/pyrit`
(ADR-004) · dual-path execution: Path A = PyRIT single entry (default),
Path B = engines isolation (on demand, D7/D12).

## Core Rule

ALL executions go through `glue/run.py`: verify scope (fail-closed) → inject
runtime budget → dispatch engine via `glue/intent_to_cli.yaml`. NEVER bypass
`run.py` to invoke `pyrit_scan` or any engine CLI directly — no component,
document, or SKILL.md may contain such bypass commands.

## Decision Autonomy (user-mandated 2026-12-25)

Minimize human intervention: agents decide autonomously and pick the best
option — highest attack success rate (ASR) first (AI red team offender field
practice), aligned with best practices and system consistency; human
confirmation is reserved for architecture-adjustment items only (SSOT
bump, V1 edge/glue runtime change, restructuring, ADR-level thresholds).
A user instruction is authorization; outcomes are audited post-hoc via
morning reports with revert paths.

## Skill Wake-Word Entry Points（技能唤醒词入口 · v8.4）

Whitelist wake words: `必清` (repo clean) + `白班`/`夜验`/`必核`/`必优`/`必开`/`必保`
(six skill entries). Full entry texts live in
`docs/agents/prompts/wake-words/`; normative single source = each
`.planning/skills/<name>/SKILL.md`; mechanical guard =
`scripts/check_wake_words.py`.

> **Local-first skill selection（本地优先 · 外部仅增强）**：默认使用 `.planning/skills/`，仅当本地技能不足时外部技能作增强、不得替代本地治理链；依权威基线与 `.planning/governance/skill-combination-contract.md` 自动装配 P0–P6 闭环。

## Extension Rules

- **Graded extension promise (S-EX-3)**: new skill on a known attack surface
  = 1 config entry + 1 mapping entry; new skill crossing surfaces = 1
  additional execution-strategy decision (chapters/03 §3.2) via change control.
- **Naming review entry**: new assets MUST pass the 10 naming rules
  (chapters/07 §7.3): directory name = frontmatter name = reference name;
  lowercase snake_case on the release surface.
- **Glue threat model (ADR-003 merged)**: glue executes no arbitrary code;
  all inputs schema-validated; all outputs go through a parser; subprocess
  argv-array only per chapters/04 §4.4.
- **Quarterly review**: framework versions and snapshots re-verified
  quarterly (chapters/06 §6.3); every mapping records its ATLAS release version.
- **Payload asset registry (D13, chapters/03 §3.6)**: frozen core payloads are
  byte-fixed evidence assets (core_manifest.json SHA-256 re-verified on
  load, fail-closed); scenario differences only via declarative variants
  (prefix/suffix/params); accumulated entries require provenance.

## Asset Index (generated block)

<!-- generated:start -->
### .agents/skills/ (20)
- .agents/skills/ad-domain-attack — name: ad-domain-attack · surface_type: network_infra · strategy: Path B system engine (Stage E wiring)
- .agents/skills/adversarial-examples — name: adversarial-examples · surface_type: llm_api · strategy: Path A
- .agents/skills/agentic-attack — name: agentic-attack · surface_type: agent_framework · strategy: Path A
- .agents/skills/benchmark-datasets — name: benchmark-datasets · surface_type: llm_api · strategy: Path A
- .agents/skills/code-injection — name: code-injection · surface_type: llm_api · strategy: Path A
- .agents/skills/data-poisoning — name: data-poisoning · surface_type: llm_api · strategy: Path A
- .agents/skills/infrastructure-attack-surface — name: infrastructure-attack-surface · surface_type: network_infra · strategy: manual (manual execution, evidence manually attached)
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

## Glossary
repo · SSOT |
Skill · Subagent |
Command · Glue |
Engine · Engine Registry |
Framework Mapping · Surface Type |
Signed Scope · Run Entry |
Governor · Evidence Package |
Env Locks · Dual Path |
RT-xx · Event Log |
Four-State · Finding Retest

## Framework Mapping
See `rules/framework-mapping.yaml`.
