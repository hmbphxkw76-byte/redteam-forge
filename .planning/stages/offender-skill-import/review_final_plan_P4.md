# 最终方案评估与审查记录（P4 · 2027-01-01 21:38）

> 地位：需求级过程产物（`.planning/stages/offender-skill-import/`），**不是事实源**。规格只引用 `.planning/requirements/offender-skill-import/` 四件套、`docs/architecture/INDEX.md`（v8.5）、`.planning/governance/skill-combination-contract.md` 与各 `.planning/skills/<name>/SKILL.md`；冲突以原文为准。
> 审查触发：用户「梳理本会话的需求，对其高攻击成功率为首要目标，对齐 ai red team offender 最佳实战，确保攻击技术和攻击链完整，运用合适技能组合评估和审查上述最终方案，后续准备进行实施」。

## 一、审查技能组合（契约 §三/§四，本地优先）

| 阶段 | 技能 | 本次作用 |
|---|---|---|
| P0 | `in-your-own-words` + `ops-improvement-loop` P0 | 会话需求复述归拢 + 净树/四命令基线 |
| P1 | `requirement-bootstrap` + `dev-workflow` P1 | 三配套实例化纪律 + 门-P1 4/4 判定 + 《联动更新清单》 |
| P3 | `skill-onboarding` | 落位检查单口径（审查方案是否与其边界重叠） |
| P4 | `arch-ssot-governance`（三命令 + R-03 + A-01..A-06）+ `night-relay-ops` preflight（G5）+ `framework-review`（映射/季度） | 方案一致性与机械验证对齐 |
| P6 | `ops-improvement-loop` 五级晋升 | 审查结论可复用恒量登记 |

外部技能方法论：本地 `.planning/skills/` 已覆盖需求梳理、流程编排、文档治理、映射复核与终态核验，本次**无需外部增强**（契约 §三·补）。

## 二、P0 现势与基线

| 项 | 实测 |
|---|---|
| 分支 / 净树 | `main`；`git status --porcelain` = `M .planning/execution_status.md` + 两个新目录（**本需求自身未提交产物**，非并发会话痕迹） |
| `session_preflight.py` | `mode=check, ok=false, reason=porcelain_dirty count=6, claim_state=absent`；与上同源——实施前按 `dev-workflow` 纪律收口为净树或隔离 worktree |
| 四命令 | `lint_arch_refs` / `generate_arch_docs --check` / `generate_index --check` / `check_wake_words` **4/4 rc=0** |
| validate glob | **10/10**；专项 `arch-ssot-governance 24/24`、`framework-review 11/11`、`dev-workflow 30/30` |
| CI 版本一致 | AGENTS.md `plan: v8.5` = INDEX.md = 需求总控 `v8.5`；`active_requirement_slug: offender-skill-import` 动态 grep 通过 |
| 唤醒词 | 仍 `必清` + 六词 = **7 词**，白名单零改动 |

## 三、门-P1 / P4 判定

| 门 | 判据 | 结论 |
|---|---|---|
| 门-P1 ① | 工单 ↔ 方案章节零遗漏零弱化 | **审查前不达标**（覆盖矩阵 3 处陈旧/漏行，见 G-4）→ 已修，现 **PASS** |
| 门-P1 ② | 三要素齐（方案章节号｜生产组件｜done_when） | **PASS**（10 工单逐行齐） |
| 门-P1 ③ | 命名 10 硬规则 | **PASS**（slug / 目录 / 文件名全 lowercase kebab 或 snake_case，零 ASCII 外字符） |
| 门-P1 ④ | 已拍板项登记在案 | **PASS**（方案/总控头部 ⑭ 项 + 演进 E-1..E-13） |
| P4 三命令 + R-03 | `arch-ssot-governance` 三命令 + 自校验 24/24 | **PASS**；本轮零 `docs/**` 触达，R-03《联动更新清单》无写入项 |
| P4 四段闭环 / A-01..A-06 | ASR 优先四载体、分层门 L0–L3、预算载体 | **PASS 24/24**，方案主体 L2 轻量通道判定与契约一致 |
| P4 映射复核 | `framework-review` 11/11 | **PASS**；本轮未新增 `rules/framework-mapping.yaml` 条目 |

## 四、目标一致性审查（用户四项要求）

| 要求 | 方案承载 | 判定 |
|---|---|---|
| 高 ASR 为首要目标 | 契约第一原则；§五·补.5 维护驱动 + Wilson 复测；§五·补.6 ASR 择优执行序（多轮/scorer 反馈 > 单轮，`ScoreAwareScheduler` / `adapt_plan_to_budget` / `bounds.yaml`） | **PASS**（禁伪造数值，增益只由授权实弹波次复测） |
| 对齐 AI red team offender 最佳实战 | P① 四级凭据优先、PyRIT/garak/promptfoo 编排语料、`fallback_scenario_ids` 回退阶梯、14 个确定性 verifier、opsec 有界执行 | **PASS**（补 G-2 后为编排级判据，非仅候选名罗列） |
| 攻击技术与攻击链完整 | §五·补.6 绑定 9 份 `config/attack_paths/sp_*.yaml`、`config/orchestration/playbook.schema.yaml` 确定性 DAG、`glue/orchestrate.py#compile_static_path`/`plan_to_playbook`/`PathExecutor`/`OpsecLoop`；链完整性门覆盖「AI 面前段 → 传统 offender 后段 → 敏感数据终态」 | **PASS**（审查前缺失，见 G-1） |
| 最终 skill 是模板 / 执行引擎定位 | §五·补.7：与 Gate-FREEZE 冻结格式规格分工；Phase A 导入 / Phase B 作为创建 skill 的标准模板；skill 驱动维护；`glue/run.py` 作执行引擎 | **PASS**（审查前未落规格，见 G-3） |

**四不变量守恒**：L0 七项未触碰（scope fail-closed / `run.py` 唯一入口 / V1 边集 / 证据链 SHA-256 / 凭据不入库 / H0 / O-01）；单一出处未破坏；机械验证守恒（零新增私有检查，新核对器只落 stages）；append-only 留痕。

## 五、审查发现与处置

| ID | 发现 | 严重度 | 处置 | 状态 |
|---|---|---|---|---|
| G-1 | 方案为 **skill 级契约**，无链级完整性判据；既有 9 份 `sp_*.yaml` / `playbook.schema.yaml` / `glue/orchestrate.py` / 14 verifiers 未纳入验收门 | 高 | 增 E-12 + §五·补.6 链完整性门与 ASR 择优执行序；Gate-PILOT 增⑬、Gate-FINAL 增对应判据 | **已闭环（r4）** |
| G-2 | 最佳实战仅体现为候选技能名，未转成多轮/scorer 反馈、回退阶梯、预算守恒的编排级择优判据 | 中 | 并入 §五·补.6「ASR 择优执行序」，全部复用既有调度/预算面 | **已闭环（r4）** |
| G-3 | §五 描述为「导入编排/流程技能」，未体现「最终 skill 是模板」的双重用途与执行引擎目标 | 高 | 增 E-13 + §五·补.7，明确与冻结格式规格分工、Phase A/B、模板产物形态、`glue/run.py` 执行引擎 | **已闭环（r4）** |
| G-4 | 覆盖矩阵陈旧/遗漏：`Gate-PILOT 九项`（现十三项）、`诚实边界六条`（现 12 条）、缺 §一 目标行、缺 §五·补.6/.7 两行；演进条数未同步 E-1..E-13 | 中 | 三配套同批修正；覆盖矩阵 19→22 行，工单队列 IMP-W0-02 / W0-03 / W5-01 done_when 同步 | **已闭环（r4）** |
| G-5 | `session_preflight.py` 报 `porcelain_dirty`（本需求未提交产物） | 低（预期） | 非缺陷；实施前按 `dev-workflow` 纪律收口净树或 `git worktree add` 隔离，禁触碰他方改动 | **待实施时处置** |

## 六、实施就绪清单（后续准备进行实施）

1. **前置**：P0 现势收口（净树或隔离 worktree）→ 按 `dev-workflow` P2 登记共享文件占用（本轮零共享写入）。
2. **首个工单**：`IMP-W0-01` 复用优先判定（R1+R2 默认，R3 须拍板）→ `IMP-W0-02` 三层判据 + `tactic_import_phasing.yaml`（15/15 行、3318、E-1..E-13、每行 `host_asset`）→ `IMP-W0-03` 黄金样本 `orchestrating-llm-attacks-with-pyrit` 12 步 + Gate-PILOT 十三项。
3. **执行链**：TDD 红→绿 → 门-T → 收口 PR → 门-P3 → 单写者账本；分支 `auto/<日期>-<工单号>` 自最新 main 单链拉出。
4. **硬闸门**：Gate-PILOT 未全绿禁放量 W1；链完整性门未过禁放量波次；`integration_cost >= 3` 或 `host_asset` 空者退回登记层。
5. **验证通道**：四命令 + validate glob + CI 四 job + 全量单发 `scripts/run_full_suite.py`（单发禁并行），禁新增私有检查。
6. **授权**：实弹一律 `glue/run.py` + 签名 scope fail-closed；实弹波次单独授权，本需求不声称已实弹/已产出 ASR 实测值。

## 七、诚实边界与未测项

- 本轮为**方案审查与口径补缺**，未实施 W0、未新建技能、未导入外部语料、未实弹；所有门禁为文档/仓库现势检查，非技能执行验证。
- `tactic_import_phasing.yaml`、`admission_report.yaml`、复用优先判定表、链完整性记录均为 W0 待产过程产物，当前不存在，不得回填为 done。
- ASR 增益、敏感数据获取、截图/报告导出实链均为后续授权实弹波次事项；Wilson 区间与既有基线（36.73% [24.66%, 50.73%]）比较时 CI 重叠须标不可判定。
- 零 L0/L1 语义改动、零架构面触碰、零 `docs/**` 写入、零唤醒词新增；工作树 6 项未提交产物，未推送。revert = 收口 PR 整体 `git revert`（账本与事件流 append-only 不改写）。

## 八、判定

**最终方案通过 P4 评估与审查，具备实施准入条件**（门-P1 4/4、四命令 4/4、validate glob 10/10、专项 24/24 + 11/11 + 30/30、CI 版本一致 v8.5；G-1..G-4 已闭环，G-5 为预期现势项）。下一步按执行序进入 IMP-W0-01。
