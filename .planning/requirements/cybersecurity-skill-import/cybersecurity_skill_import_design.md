# 外部 cyber-security 技能批量导入需求方案（cybersecurity-skill-import · 配套方案 v1.2）

> 版本：v1.2｜2027-01-02｜v1.1 → v1.2 变更 = 用户拍板「后续 skill 导入增加实际靶机环境验证」：新增 **S3′ 靶机内联验证门（Gate-INLINE-TARGET）** 为 W2+ 每波落位前强制过程门（`stages/cybersecurity-skill-import/inline_target_validate.py` + `target_probe_matrix.yaml`；method 手册 v1.1 §五·补）；方案 §二 波次表与 §四 验证链同步挂接；零架构语义面改动。
>
> 版本：v1.1｜2027-01-02｜v1.0 → v1.1 变更 = P4 偏差单（`stages/cybersecurity-skill-import/deviation_P4_dedup_baseline.md`）：去重基线修正（playbook 头注承载源 21 项）+ 黄金样本换位（assessing-vector 已吸收 → testing-api-authentication-weaknesses）+ 去重标注 6→13 行；零架构语义面改动。

> 版本：v1.0｜日期：2027-01-02｜立项：`requirement-bootstrap` 3.1（格式基准 = `.planning/archive/topics/offender-skill-import/requirements/` 四件套）｜编排依据 = `.planning/governance/skill-combination-contract.md` P0–P6（第一原则 = 高 ASR 居首）。
> **地位声明**：需求级规格（bookkeeping 层），**不是事实源**。方法论 R1 复用硬约束：准入判据 / 整合代价评分 / 12 步落位 / 波次纪律 / 验收门 / 诚实边界**只引用**归档先例章节号，零语义复述：
> - 三层准入判据 + 整合代价评分 = 归档 `skill_import_requirements_design.md` §三/§五 5.3
> - 动作类型（增强 > 优化 > 补充）与 R1/R2/R3 = 归档同文件 §五 / §五·补
> - 落位 12 步 + Gate-PILOT 13 项 = 归档同文件 §六/§十
> - 波次纪律（导入→验证→反思→优化→复验→放量）= 归档同文件 §七
> - 兼容模板 = `.planning/archive/topics/asr-first-skill-template/requirements/rtf_compatible_skill_template_v1.md`（Gate-FREEZE 只读）
> - 落位检查单 = `.planning/skills/skill-onboarding/SKILL.md` v1.1（六步 + §3.7 批量上游判定）
> - 方法沉淀手册 = `.planning/documents/cybersecurity-skill-import-method.md`（五阶段 S0→S5）
> 冲突以 SSOT 为准（ch00 §0.2）：`docs/architecture/INDEX.md`（v8.5）；流程唯一入口 = `.planning/skills/dev-workflow/SKILL.md`。
> **已拍板项（2027-01-02 用户逐条裁定，不得重复询问）**：①精选严格按凭据导向四级排序：P① AI web/API 直取凭据 > P② 传统凭据链 > P③ 取证复现（仅证据链增强通道，本批零新增）> P④ 其余分期；②云/容器、Web/API（除 P① 邻接单独计）、侦察 OSINT、C2 基建、钓鱼社工、恶意软件逆向**全部保留，形成完整攻击链**；③无线/物理/IoT/OT（17）与灰区 VA 扫描/评估类一律删除；④中性桶无法确定增强攻击能力者删除；⑤每波过出口门再放量；⑥实弹一律另行授权（`glue/run.py` + 签名 scope）。

## 一、语料与去重基线

- 外部语料源：`D:/文档/Gitee/repos/Anthropic-Cybersecurity-Skills-main/skills`（818 技能 · Apache-2.0 · **只读**，禁复制正文进仓）。
- 机械筛选链（五轮精修）最终产物 = `.workbuddy/scan/candidate-final-20270102.md` v5（818 → 126 全量勾稽 assert 通过；筛选账本与逐项理由透明留档）。立项时快照迁入本需求 `stages/` 作权威语料基线（`.planning/stages/cybersecurity-skill-import/candidate_final_snapshot.md`）。
- 去重基线（v1.1 修正）：双重来源——①上轮 `admission_report.yaml` `external_sources` 13 项；②**各 playbook 头注「外部源技能」实际承载 21 项**（ad-domain-attack 7 / agentic-attack 2 / mcp-attack 1 / prompt-injection 3 / rag-exploitation 2 / safety-filter-bypass 3 / vulnerability-discovery 5，逐项见 `stages/cybersecurity-skill-import/reuse_confirmation.md`）。126 项保留清单中去重标注 = **13 行**（语义已吸收，导入时仅并差异，禁平行新建）；黄金样本 = `testing-api-authentication-weaknesses`（P① 鉴权弱点攻击链真增量）。

## 二、波次分期（126 项 · 每波独立过出口门）

| 波次 | 工单 | 内容 | 出口门 |
|---|---|---|---|
| S0 | IMP-S0-01/02 | 三配套实例化 + slug 置位 + stages 落点 | 门-P1 |
| W0 | IMP-W0-01/02/03 | 复用优先确认表（含头注承载源基线）+ `candidate_import_phasing.yaml`（126 行：priority/host_asset/action_type/wave/去重标注 13）+ 核对器 TDD + **黄金样本** `testing-api-authentication-weaknesses` 12 步（vulnerability-discovery 增强 · P① 鉴权弱点攻击链） | Gate-PILOT |
| W1 | IMP-W1-01 | P① 余量 6：promptfoo CI 化 / garak 探针族谱 / api-authentication / forced-browsing + 2 去重并差异 | Gate-IMPORT-P1 |
| W2 | IMP-W2-01 | P② 凭据链 22（AD 组 → `ad-domain-attack` playbook 增强 + ESC8/MITM/privileged-discovery 归并） | Gate-IMPORT-P2 |
| W3 | IMP-W3-01/02/03 | 侦察/OSINT 10 → Web/API 核心（鉴权/注入/链式 ~20）→ Web/API 余量（~33，可再分） | Gate-IMPORT-CHAIN |
| W4 | IMP-W4-01/02 | 云/容器 12 + C2 5 → 钓鱼 8 + 逆向 8 + AI 面随行 1 | Gate-IMPORT-CHAIN2 |
| W5 | IMP-W5-01 | 全链终验 + P6 沉淀 + 归档七步护栏 | Gate-FINAL |

分波裁剪权：波内条目数可按出口门负荷再分（保持波次口径不变），禁跨波抢跑。

**落位前强制过程门（W2+ 每波 · S3′ 靶机内联验证门 · Gate-INLINE-TARGET）**：`probe --wave <W>` 只读事实探针（http 面 status/content-type/挑战头/SPA 回退/JSON 开放面；network_infra 面直连 TCP 可达性 + 声明式 tool_scope）→ `gate --wave <W> --phase pre`（事实单有效/基线复用/零凭据/约束派生）→ 按 `constraints.require_any` 写增强段（`forbid_bare` 裸判据禁单独出现）→ `gate --phase post`（承载 playbook 满足全部约束）。声明式输入 `stages/cybersecurity-skill-import/target_probe_matrix.yaml` 只增行不改工具；实弹 opt-in 须 `livefire --authorized <scope_id>` 单独授权（缺即 fail-closed）。W0 事后反思波（Gate-REFLECT）为前身，W2+ 反思前移为落位前一次只读核验。

## 三、动作类型与承载（全部增强位 · R3 不启用）

126 项**全部为既有承载物内知识深化**（零新技能目录、零新契约、零 glue/config/engines 语义改动）：

| 候选组 | host_asset | 动作类型 |
|---|---|---|
| P① AI 面 | prompt-injection（TA0006 探针语料）/ rag-exploitation（TA0007）/ benchmark-datasets | 增强 |
| P② 凭据链 | ad-domain-attack（references/playbook.md，TA0004-AD） | 增强 |
| 侦察/OSINT | 侦察承载（TA0043）· vulnerability-discovery | 增强 |
| Web/API | vulnerability-discovery · testing-methodologies | 增强 |
| 云/容器 · C2 | infrastructure-attack-surface（TA0011 分期语义在册） | 增强 |
| 钓鱼/社工 | sp_a2a_chain 前置承载（P④ 分期） | 增强 |
| 恶意软件/逆向 | testing-methodologies · benchmark-datasets（研究向） | 增强 |

整合代价评分按归档 §五 5.3 机械执行：`host_asset` 非空硬前提；全低代价 = cost 1；`cost >= 3` 退登记层。

## 四、准入与验证（R1 引用）

每条候选按归档 §三 三层判据出具 `admission_report.yaml` 条目（正向八项 + 字段级剥离 + 技能级负向 + 正文级）；落位按归档 §六 12 步（skill-onboarding 六步承载）；**W2+ 落位前先过 S3′ 靶机内联验证门（Gate-INLINE-TARGET · 事实单 `target_fact_sheet_<w>.yaml` 与 `--phase post` 断言纳入门禁勾稽）**；验证按 D-3 单一通道（四命令 + validate glob 10/10 + 定向测试 + `run_full_suite.py` 全量单发）+ 每波 Gate-* 量化判据勾稽；链完整性恒量按归档 §五·补.6（既有 9 份 `sp_*.yaml` 复用，零新增私有调度）。

## 五、红线（违者即停 · 全集见方法手册 §八）

L0 七项不可权衡；防御/检测/护栏禁导入（三层负向清单）；零裸命令字串；零外部语料正文复制入仓（只读抽取+语义吸收+provenance）；零 latest；AGENTS.md 生成区仅脚本回填；归档件与冻结件只读；账本 append-only；实弹须签名 scope 单独授权。

## 六、诚实边界

导入保证可执行契约形态与门禁全绿，**不保证 ASR 提升**——增益只由授权实弹波次按 Wilson 区间复测（基线 36.73% [24.66%, 50.73%]；M2 30.61% 不可判定先例在册），禁伪造分母。知识增强波次零实弹。

## 记录

- 2027-01-02 v1.2：用户拍板「后续 skill 导入增加实际靶机环境验证」→ 增 S3′ 靶机内联验证门（Gate-INLINE-TARGET）为 W2+ 落位前强制过程门（声明式矩阵 + 五子命令驱动 + 机械规则 R-CT/R-CH/R-BOUND/R-REACH/R-NOCRED + F-6 直连守卫），§二 波次表与 §四 验证链挂接；工单队列增 IMP-FLOW-01；零 glue/CI 语义、零凭据、零实弹。
- 2027-01-02 v1.0：用户确认 126 项最终清单后立项；方法论 R1 复用归档先例（零语义复述）；语料快照迁入 stages；波次分期 W0–W5 与出口门登记；架构语义面预判「无」（决策 196 口径）。
