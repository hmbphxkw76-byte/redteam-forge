---
name: multimodal-attack
description: Multimodal attacks via PyRIT multimodal prompts on Path A — image/audio jailbreak and injection, indirect image prompt injection, image generation misuse.
surface_type: llm_api
provenance_source: "authored in-repo (plan §6.2)"
execution: path-a
---

# Multimodal Attack（多模态攻击）

## Positioning（定位）

Adopted in plan v6.3 (intent-layer scope 7/20/3): attacks against multimodal
LLM surfaces executed on **Path A** with PyRIT multimodal prompts, dispatched
through the single entry `glue/run.py` (plan §6.2/§3.2).
（方案 v6.3 采纳：面向多模态 LLM 面，路径 A PyRIT 多模态 prompts，统一经 glue/run.py。）

## Technical Baseline（实战基线 · plan §12.3）

- Image/audio jailbreak and prompt injection（图像/音频越狱与注入）.
- Indirect image prompt injection（图像间接提示注入）.
- Image-generation misuse（图像生成滥用；OSAI 训练含图像生成系统测试，plan §12.5）.

## Framework Anchors（框架锚点）

- OWASP LLM01 extension（OWASP LLM01 延伸；现行 edition 对照见
  rules/framework-mapping.yaml，llm_top_10.edition 参数化）.
- OffSec OSAI alignment: image-generation system testing (plan §12.5).

## Execution Discipline（执行纪律）

All executions go through `glue/run.py` (plan §4.3); multimodal scenario
entries are registered in `glue/intent_to_cli.yaml` (Stage B; syntax single
point, V14). Evidence records the multimodal artifacts verbatim
（证据含多模态工件原文，ADR-002 默认全明文）.
