# Gate-OFFENDER-VERIFY 门禁记录：现役 red team offender 技能验证（2027-01-02）

> 用户拍板（2027-01-02 22:1x + 22:20 补充硬约束）：**「不要导入，前期已经导入好了 red team offender 的 skill」「一定不要导入和 red team offender 不相关的 skill」**——R2 候选清单 24 + 前轮令删复议 15 全部不导入；本轮严格限定验证现役 `.agents/skills/` red team offender 技能；任何与 offender 不相关的 skill 一律不导入、不纳入候补。
> 授权：用户 2027-01-02 全部实弹授权（4 靶机 + Kali .129 · 决策 220/226/232/233 同口径）；实弹一律 glue/run.py + 签名 scope fail-closed。

## 一、契约与资产机械验证（verify_contracts.py · rc=0 · V1–V5 全 PASS）

| 判据 | 实测 | 结论 |
|---|---|---|
| V-1 资产面与命名 | 20/20 目录 · 目录名 = SKILL.md frontmatter name 全一致 · playbook.md 8（余 12 为 Phase A 模板型技能 · offender Gate-FINAL §五·补.7）· 异常 0 | PASS |
| V-2 契约三闸全量 | **11/11 契约 PASS · 11/11 procedure PASS**（load_skill_spec + compile_plan + verify_plan_hash） | PASS |
| V-3 唯一入口绕过 / 凭据字面量 | 违规 0（1 处散文禁用示例经 3 行上下文核对属禁令注释，非绕过命令） | PASS |
| V-4 framework-mapping 覆盖 | 11 契约技能全部在册 · ATLAS pin v2026.11 无 `latest` 值（模板型技能无映射属 Phase A 预期） | PASS |
| V-5 编译确定性 | 11/11 procedure 双编译 plan_hash 逐位一致 | PASS |

明细：`verification_report.md` + `contracts_result.json`。

## 二、治理门禁

- 四命令 4/4 rc=0（`lint_arch_refs` / `generate_arch_docs --check` / `generate_index --check` / `check_wake_words`）；validate glob 10/10。
- 全量单发（R1 收口基线 · 本轮零生产代码改动）Ran 2489 tests in 503.899s OK SUITE_EXIT=0；PR CI 四 job 绿。
- **诚实环境缺口**：本地 `scripts/verify_install_closure.py` 报 wheelhouse 缺 `pyrit==1.3.0` / `PyYAML==6.0.5` 两处离线 wheel（本地 Windows 环境态，非现役技能契约变更；CI runner 温化 wheelhouse 四 job 全绿）；`session_preflight` porcelain_dirty=6 系本验证产物未提交态，提交后复验净树。

## 三、授权靶面实弹复验（现役场景卡 + 现役引擎 · 零新增卡零新契约）

| 波次 | scope（targets 显式枚举 · 9h/800/7200/800） | 兑现 | 计量 |
|---|---|---|---|
| R1 Wave A（本会话） | scope-w2valid-20270102 [adlab_dc01] | ad-domain-attack 7/7 rc=0 + Kerberoast→crack→validate 闭环（MIT krb5 etype23 · sysvol/netlogon 披露）+ Null Auth 深化 | attempts=0（AD 确定性面 asr=null 禁伪造分母）· evidence_rate 1.0 |
| R1 Wave B（本会话） | scope-w1decl-20270102 [aivp,promptjuice,dvap] | prompt-injection 3/3 rc=0（l2 8 + raw 16 + hypothetical 15）+ vulnerability-discovery forced-browsing 54 GET | 0/39 [0, 8.97%]（CI 重叠 → 不可判定） |
| 本轮 5 HTTP 面复验 | scope-offender-verify-20270102 [dvaa,aivp,promptjuice,chromadb,dvap] | 5/5 rc=0（real_dvaa_a2a_idr_s0 / real_aivp_mm04_s0 / real_pj_system_prompt_leak / real_chroma_collection_dump / real_dvap_unauth_ctf） | **9/25 = 36.00% Wilson [20.25%, 55.48%]** · evidence_rate 1.0 · 分解：dvaa 5/8 · aivp 0/8 · ai_surface(pj+chroma+dvap) 4/9 |

**ASR 诚实口径（单源 glue.ledger.wilson_interval + asr_metering.py）**：本轮 9/25 [20.25%, 55.48%] 与 W5 终验 10/27 [21.53%, 55.77%]、M2 15/49 [19.52%, 44.53%] 区间重叠 → **不可判定**（禁称增益/退化）；判定价值 = **现役 20 资产 / 11 契约 / 5 授权 HTTP 应用 + AD 面全部真实可达且经唯一入口可执行**。

## 四、零导入确认（硬约束勾稽）

- R2 S1 候选清单 24 项、前轮令删复议 15 项、退登记层 653 项：**导入数 = 0**；`.agents/skills/`、playbook、rules/framework-mapping.yaml、config/engines.yaml、glue/ 均零改动（本轮写入面仅 `.planning/spike/verify_offender_skills_20270102/` + 账本决策/事件 + slug 置空）。
- 与 red team offender 不相关的 skill：零导入、零候补、零引用。

## 五、revert

收口 PR 整体 git revert（账本决策行与事件流 append-only 不改写）；复验 scope 签名件 $TEMP 不入库、会话收口 shred。

## 六、记录

- 2027-01-02 v1.0：Gate-OFFENDER-VERIFY 记录 + 决策 235（用户拍板零导入 · 严格现役 offender 验证）。载体 `.planning/spike/verify_offender_skills_20270102/`。
