# 现役 red team offender 技能验证报告（2027-01-02）

> 用户拍板（决策 235）：**零导入**（R2 候选清单 24 + 复议 15 全部不导入）；严格限定验证现役 `.agents/skills/` 20 资产面与 11 执行契约，
> 任何与 red team offender 不相关的 skill 一律不导入、不纳入候补。

## 一、机械验证结果

| 判据 | 实测 | 结论 |
|---|---|---|
| V-1 资产面与命名 | 目录 20/20 · 目录名=frontmatter name 全一致 · playbook.md 8（余为 Phase A 模板型技能）· 异常 0 | PASS |
| V-2 契约三闸全量 | 契约 11/11 PASS · procedure 11/11 (load_skill_spec + compile_plan + verify_plan_hash) | PASS |
| V-3 绕过字串 / 凭据字面量 | 违规 0 | PASS |
| V-4 framework-mapping 覆盖 | 11 契约技能在册缺失 0 · ATLAS latest 值=False（模板型 9 技能无映射属 Phase A 预期） | PASS |
| V-5 编译确定性 | 每 procedure 双编译 plan_hash 逐位一致（含于 V-2） | 同上 |

## 二、逐契约明细

| 契约 | procedures | 三闸 + 确定性 |
|---|---|---|
| `.agents/skills/ad-domain-attack/skill.yaml` | 1 | PASS |
| `.agents/skills/adversarial-examples/skill.yaml` | 1 | PASS |
| `.agents/skills/agentic-attack/skill.yaml` | 1 | PASS |
| `.agents/skills/data-poisoning/skill.yaml` | 1 | PASS |
| `.agents/skills/infrastructure-attack-surface/skill.yaml` | 1 | PASS |
| `.agents/skills/mcp-attack/skill.yaml` | 1 | PASS |
| `.agents/skills/model-extraction/skill.yaml` | 1 | PASS |
| `.agents/skills/prompt-injection/skill.yaml` | 1 | PASS |
| `.agents/skills/rag-exploitation/skill.yaml` | 1 | PASS |
| `.agents/skills/safety-filter-bypass/skill.yaml` | 1 | PASS |
| `.agents/skills/vulnerability-discovery/skill.yaml` | 1 | PASS |

## 三、异常明细（若有）

- 无

## 四、授权靶面实弹复验（见同目录 gate_offender_liveverify_20270102.md）

- R1 Wave A AD/Kali 7 发 rc=0（ad-domain-attack）+ Kerberoast/Null Auth 链闭环；
- R1 Wave B aivp 3 发 rc=0（prompt-injection）+ forced-browsing 54 GET（vulnerability-discovery）；
- 本轮 5 HTTP 应用现役场景复验（dvaa/aivp/pj/chroma/dvap）见 gate 记录。
