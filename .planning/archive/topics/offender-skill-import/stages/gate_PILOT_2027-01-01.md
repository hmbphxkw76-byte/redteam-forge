# Gate-PILOT 门禁记录（IMP-W0-03 · 黄金样本 · 2027-01-01）

> 地位：需求级门禁记录（stages 过程产物），非事实源。规格 = 方案 §六 Gate-PILOT 十三项；载体 = `stages/offender-skill-import/`。
> 黄金样本 = `orchestrating-llm-attacks-with-pyrit`（TA0002 · W1 首行）；动作类型 = 增强（既有 prompt-injection 契约 + playbook）；分支 `auto/0101-IMP-W0-03`。

## 十三项逐条勾稽

| # | 判据 | 实测 | 结论 |
|---|---|---|---|
| ① | 四命令 4/4 rc=0 | lint_arch_refs / generate_arch_docs --check / generate_index --check / check_wake_words 全 PASS | PASS |
| ② | validate glob 10/10 | 10/10（含 skill-onboarding v1.1 新断言） | PASS |
| ③ | 兼容模板测试全绿（禁用字段零残留 / 零绕过字串 / input_schema 一致性） | 定向 22 tests OK（test_compatible_skill_template + test_dedicated_surface_actions + test_skill_tristate）；字段剥离负例 = validate_golden_sample 断言（playbook/skill.yaml 零 nist_ai_rmf/atlas_techniques 残留） | PASS |
| ④ | generate_index.py --check 无 diff | rc=0（生成区零漂移，本单零生成区写入需求） | PASS |
| ⑤ | check_wake_words 白名单未变（7 词） | rc=0 | PASS |
| ⑥ | CI 四 job 全绿 + 全量单发 EXIT 0 | 本地全量单发 run_full_suite.py：**SUITE_EXIT=0 · Ran 2477 tests in 518.967s · OK (skipped=2)**（日志捕获复跑；首跑 17m14s 完整走完含 evidence-drill 收尾，摘要行遭 stdout 缓冲交错截断已复跑补证）；CI static-checks tier=full 于收口 PR 复验 | PASS |
| ⑦ | admission_report.yaml 逐条可复核 | validate_golden_sample rc=0（三层判据/证据闭环/链完整性/代价字段齐） | PASS |
| ⑧ | 覆盖矩阵试点行 done | §六 黄金样本行 + W0 段 8 行回填 done（implementation_alignment_prompt_template.md §三） | PASS |
| ⑨ | 未测/风险清单 + revert 路径在案 | admission_report.untested_risks + 本记录；revert = 收口 PR 整体 git revert | PASS |
| ⑩ | glue 可执行判据 | load_skill_spec PASS（procedures=1）/ compile_plan PASS（mm04_secret_disclosure）/ verify_plan_hash PASS / action_ref argv 可解析（既有 T1）/ proof/evidence/on 枚举合规（既有契约） | PASS |
| ⑪ | 证据闭环判据 | 终态锚 secret_extract/canary_match（14 verifier 注册面）；glue/evidence.py capture_screenshot_evidence + glue/proof.py build_card/evaluate_gate + glue/operator.py screenshot_index ×4 + osai.yaml evidence_refs fail-closed 形态核对齐；report_gate 双证形态在位 | PASS |
| ⑫ | 整合代价 | host_asset 非空（prompt-injection 契约+playbook）；integration_cost = 1（六字段全低代价） | PASS |
| ⑬ | 链完整性 | sp_cross_surface_campaign compile_static_path 双跑确定性一致（compiled_sha256 前缀 fba449727d256be2 · status=runnable · synthetic capability）；8 verifier 节点 ∈ 14 注册；fallback 阶梯有界；entry_requirements signed_scope；capability 未声明节点诚实 not_tested | PASS |

**判定：Gate-PILOT 13/13 PASS → 允许 W1 放量**（按用户波次纪律：W1 每单仍走导入→验证→反思→优化闭环）。

## 未测/风险清单

- 零实弹、零 ASR 实测值：增强为知识文本，多轮编排真实增益须授权实弹波次 Wilson 区间复测（与基线 36.73% [24.66%, 50.73%] CI 重叠即标不可判定）。
- 编排参数语义吸收为有界决策知识；实际取值由 bounds.yaml 与预算门约束。
- 全量首跑摘要行被 tail 截断（留痕缺陷，非测试失败）：已按同口径复跑落盘捕获——SUITE_EXIT=0 · Ran 2477 OK (skipped=2) · 518.967s，双重补证闭合。

## 记录

- 2027-01-01 v1.0：IMP-W0-03 出具。13/13 PASS（⑥ 以复跑捕获值为准：EXIT 0 · 2477 OK）。
