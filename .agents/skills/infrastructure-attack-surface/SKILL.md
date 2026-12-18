---
name: infrastructure-attack-surface
description: AI infrastructure attack surface assessment guidance — supply chain integrity, model provenance, dependency verification. Manual execution only; evidence manually attached.
surface_type: network_infra
provenance_source: "authored in-repo (plan §6.2)"
execution: manual
---

# Infrastructure Attack Surface

## Positioning（定位）

Knowledge-and-guidance skill for attacking the AI infrastructure layer itself:
model provenance, dependency and supply-chain integrity, training-data
provenance, and hosting configuration. **Execution strategy: manual (D6,
plan §3.2)** — this skill declares `execution: manual`: knowledge + process
guidance only, NO automated executor; reports mark findings as
"人工执行、证据人工附证" (manually executed, evidence manually attached).
（AI 基础设施层攻击知识与流程引导；D6 拍板 manual——只写知识引导，无自动执行器；报告标注人工执行、证据人工附证。）

## Technical Baseline（实战基线 · plan §12.3）

- AI supply chain (offensive view): model source / dependency / training-data
  integrity verification attacks — OWASP LLM03.
  （模型来源/依赖/训练数据完整性核查类攻击引导——OWASP LLM03。）
- Framework anchors: OWASP LLM03 · ATT&CK Enterprise · MITRE ATLAS.
  （框架锚点，对照表见 rules/framework-mapping.yaml。）

## Execution Discipline（执行纪律）

All automated work in this repo goes through the single entry `glue/run.py`
(plan §4.3). This skill is manual: operators follow the guidance below and
attach evidence manually; findings do NOT produce automatic Wilson verdicts
（manual 项不产 Wilson 自动判定，plan §3.2）.

## Assessment Flow（评估流程引导）

1. Enumerate model/dependency provenance (source registry, hash pinning,
   signed releases) and map to LLM03 / ATLAS model-poisoning family.
2. Probe hosting configuration exposure (endpoints, telemetry, artifact
   stores) against ATT&CK Enterprise techniques.
3. Record evidence manually into the evidence package layout (plan §5.5)
   with verbatim quotes; a finding without reproducible evidence is not
   reportable (anti-hallucination rules, plan §5.4).
