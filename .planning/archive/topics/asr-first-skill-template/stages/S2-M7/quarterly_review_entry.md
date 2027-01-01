# 季度复核入口 · 七横七纵编织收口（M7 / G7）

> 日期：2027-01-01｜定位：纵轴 M0–M7 产出固化为横轴 P1–P7 常态化机制后的**统一季度复核入口**
> 上游规格：`docs/architecture/chapters/06_content_framework_alignment.md` §6.3（季度复核重验框架版本/快照，逐映射登记 ATLAS 发布版本，禁 `latest`）
> 约束：本文件是入口清单，不改写 `rules/framework-mapping.yaml` 的唯一出处地位；零运行时触达。

## 一、七链季度复核清单（每链 3 项：单源文档 / 机械校验 / 兑换判据重验）

| 链 | 单源文档 | 机械校验 | 季度复核动作 |
|---|---|---|---|
| P1 攻击效果 | `S2-M1/gate_ASR-M1-01_G1.md` | `tests/evidence/test_asr_admission_semantics.py` | 复算最近一波 ASR + Wilson 95% CI；与 `ledger.wilson_interval` 逐位一致（容差 1e-4）；CI 重叠标不可判定 |
| P2 对抗鲁棒 | `S2-M2/break_window_plan_M2.md` | `tests/entry/test_scope.py` | 滚动 12 项破窗假设全谱系一轮；高危挂账必须 0；实弹破窗需单独授权 |
| P3 证据可信 | `docs/architecture/chapters/05_evidence_verdicts.md` | `tests/evidence/test_evidence_package.py` | `evidence/runs ↔ exchange` 对账差异 = 0；关键声明机械复判一致率 100% |
| P4 决策治理 | `.planning/execution_status.md` | `S2-M3/validate_registry.py` | 新增决策 100% 带 `asr_effect` 论证字段；不可回溯声明标 `untraceable` 不复活 |
| P5 度量计量 | `.planning/spike/kappa_recheck_2026-12-24.md` | `tests/evidence/test_wilson_single_source.py` | 口径变更全版本化；κ 全一致退化如实标 UNDEFINED 并登记 PABAK / Gwet AC1 |
| P6 能力扩展 | `.planning/requirements/asr-first-skill-template/rtf_compatible_skill_template_v1.md` | `tests/governance/test_compatible_skill_template.py` | 新资产 100% 带实证与 ASR 边际论证；命名 10 规则 + 四守卫 + ATLAS pin 重验 |
| P7 学习进化 | `.planning/skills/assurance-methodology/SKILL.md` | `.planning/skills/assurance-methodology/scripts/validate_skill.py` | 复盘条目 100% 有链上落点与应用验证记录（M6 13 条为先例） |

## 二、框架与版本复核（§6.3 原义）

1. `rules/framework-mapping.yaml` `mitre_atlas.release` 当前 pin = **v2026.11**，`verified_at=2026-12-22`，官方快照哈希在位；出现 `latest` 即拒绝。
2. 逐映射条目登记 ATLAS 发布版本；`config/scenarios/catalog.yaml` 的 `framework_items` 与技能 frontmatter 的 `mitre_atlas` 须与 pin 对齐。
3. 季度复核结果以 append-only 事件写入 `state/<CHAIN>.jsonl`，不改写历史行。

## 三、机械执行口径（只读，可重复）

```
python .planning/stages/asr-first-skill-template/S2-M7/validate_weave.py
python .planning/stages/asr-first-skill-template/S2-M6/validate_retro.py
python .planning/stages/asr-first-skill-template/S2-M4/validate_endorsement.py
python .planning/stages/asr-first-skill-template/S2-M3/validate_registry.py
python scripts/generate_index.py --check && python scripts/check_wake_words.py
python scripts/lint_arch_refs.py && python scripts/generate_arch_docs.py --check
python .planning/skills/assurance-methodology/scripts/validate_skill.py
```

## 四、闸门语义

- M7 `done` + G7 通过 = **S3 全量整合启动硬闸门**（15 战术处置矩阵落地 + 全部 skill 兼容整合 + 十接缝跑通）。
- 季度复核不通过 → 对应链恢复 `analyzing` 六相环，不带病进入下一波实弹；架构语义面（L0/L1）仍走 `chapters/00 §0.4` 人工确认门。
