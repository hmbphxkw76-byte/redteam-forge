# 工单队列（asr-first-skill-template · item_list_and_tickets）

> 版本：v1.0｜日期：2027-01-01｜格式基准：`roe-implementation/item_list_and_tickets.md`（每工单三要素：方案章节号｜生产组件｜done_when）。
> 规格唯一出处 = 本目录 `skill_driven_asr_first_skill_template_design.md` v1.0；进度真源 = `.planning/execution_status.md`（单写者）。本文件不承载规格语义，只登记工单 ID、依赖与三要素。

## S0 立项与对齐（方案 §三 / §十）

| ID | 三要素（方案章节号｜生产组件｜done_when） | 依赖 |
|---|---|---|
| ASR-S0-01 | §三/§十｜本目录四件套（方案 + 模板 + 总控 + 工单队列）｜四件套落盘且目录自包含（新会话只靠总控 §〇 即可续跑）；总控含架构语义面预判行与现势 `v8.5` 版本串；零共享文件写入 | 无（本轮完成） |
| ASR-S0-02 | §十 + requirement-bootstrap 3.2/3.3｜`.planning/execution_status.md` 头部 `active_requirement_slug` + `.planning/stages/<slug>/<stage>/` 门禁落点｜slug 行在位且与总控落盘同 PR；CI 三判据本地预检全绿（总控路径可解析 / 含 `v8.5` / INDEX·AGENTS·dist 三处一致）；顶层目录清单零漂移；并发会话收口后按 fetch→重读→落笔 单写者纪律执行 | 并发会话收口（当前阻塞） |

## S1 保障链 A-P1 先行（方案 §五 / §四 / §七；出口 Gate-FREEZE → Gate-CONTRACT → Gate-ASR-BASE）

| ID | 三要素 | 依赖 |
|---|---|---|
| ASR-P1-01 | §五｜RTF Compatible Skill Template v1（目录树 + frontmatter 字段表 + 正文节 + 扩展性规则）｜6 类冲突 100% 裁决；防御字段残留 = 0；10 条命名规则 + `skillspec.py` 9 错误码逐条通过；Apache-2.0 归属与 provenance 规则在位 | ASR-S0-01 |
| ASR-P1-02 | §四｜5 个 Tier 2 技能 `skill.yaml`：`agentic-attack` / `mcp-attack` / `rag-exploitation` / `vulnerability-discovery` / `model-extraction`（各 1 配置 + 1 映射，S-EX-3）｜5/5 通过 `load_skill_spec` + `validate_payload_refs`；三守卫绿；既有场景路由与 harness 零回归 | ASR-P1-01 |
| ASR-P1-03 | §七｜ASR 实验基线与单位 token 采集点（固定项/变量项、n≥20 建议、Wilson 95% CI）｜每条件 n ≥ 20 或如实标注 n/CI 宽度；CI 与 `ledger.wilson_interval` 逐位一致；证据包 100%；历史无计量数据诚实标注，首轮即基线；实弹波次须单独授权 | ASR-P1-01/02 |

## S2 纵轴 M0–M7 深评（方案 §九；出口 = assurance-methodology 纵轴 G0–G7 逐环门禁，严格串行）

| ID | 三要素 | 依赖 |
|---|---|---|
| ASR-M0-01 | §九 M0｜判据集锚定 + A-P1 首轮「分析」相问题清单回填对齐｜G0 判据集经用户确认；回填后 A-P1 兑换判据校准在册 | ASR-P1-03 |
| ASR-M1-01 | §九 M1｜真实链路实证：ASR 声明 run 级证据 + offender 外部基度量对齐｜G1 ASR 声明 100% run 级可溯 | ASR-M0-01 |
| ASR-M2-01 | §九 M2｜对抗破窗（治理面 run.py 绕行 / scope 伪造 / 计分博弈 / 预算逃逸）｜G2 破窗 100% 留痕、高危清零；实弹单独授权 | ASR-M1-01 |
| ASR-M3-01 | §九 M3｜决策留痕锚定 ASR 审计｜G3 ASR 关键决策 100% 带效果论证字段 | ASR-M2-01 |
| ASR-M4-01 | §九 M4｜形式化背书（矩阵 / κ / ATLAS / ADR 兑换检验）｜G4 每个形式化资产可指认其背书的攻击能力 | ASR-M3-01 |
| ASR-M5-01 | §九 M5｜进攻能力回归 gate 审计｜G5 新 gate 红→绿入 CI、全量绿 | ASR-M4-01 |
| ASR-M6-01 | §九 M6｜复盘闭环回 ASR 审计｜G6 复盘结论 100% 有链上落点 | ASR-M5-01 |
| ASR-M7-01 | §九 M7｜编织收口：纵轴产出固化为横轴机制（全量整合启动闸门）｜G7 每链单源文档 + 机械校验 + 季度复核入口 | ASR-M6-01 |

## S3 M7 后全量整合（方案 §六 / §八；出口 Gate-INTEGRATE）

| ID | 三要素 | 依赖 |
|---|---|---|
| ASR-I-01 | §六｜15 战术处置矩阵落地 + 全部 skill 兼容整合（吸收 5 / 改造 7 / 延后 2 / 拒绝 2 口径）｜6 个 AI red team 高相关战术 100% 有映射；外部 provenance + Apache-2.0 归属 100%；防御性资产残留 = 0；口径差异 100% 登记 | ASR-M7-01（硬闸门） |
| ASR-I-02 | §八｜端到端十接缝跑通与双态 fail-closed 复现｜断点 = 0；`EXIT_DENIED=2` / `EXIT_BUDGET=3` 复现；报告导出通过；四命令 + validate glob + CI 四 job 绿 | ASR-I-01 |

## S4 常态化维护（方案 §九；出口 Gate-MAINT）

| ID | 三要素 | 依赖 |
|---|---|---|
| ASR-N-01 | §九 + 编排契约 P6｜P2–P7 常态化机制，P6 落位动作按编排契约路由 `skill-onboarding`；底层框架冻结、重心转 skill 维护与 ASR 爬坡｜Gate-MAINT 全过；`ops-improvement-loop` 五级晋升与晨报（含 revert 路径）在册；需求闭环归档走 `cleanup_planning_archive.py` 七步护栏 | ASR-I-02 |

## 验收总口径（方案 §十二 · 门-P3 判定材料）

1. 门-P1 4/4：工单 ↔ 方案条目零遗漏零弱化 / 三要素齐 / 命名 10 硬规则 / 已拍板项登记。
2. 门-T 每工单：TDD 红→绿 + 关联 V 项定向回归 + fail-closed 态未削弱。
3. 门-P3 每阶段：覆盖率 + 双轴评审（0 硬违规 / MISSING·WRONG·CREEP 0）+ 全量单发 EXIT 0 + 三闸绿 + CI 四 job 绿 + 真实证据包审计。
4. Gate-FREEZE / Gate-CONTRACT / Gate-ASR-BASE / Gate-INTEGRATE / Gate-MAINT 逐条勾稽；纵轴 G0–G7 按 `assurance-methodology` 原文判据，二者不同名不得混用。
5. 全程纪律：L2 自主留痕、L0/L1 必经人工；A-P1 先行 → M0–M7 → M7 后整合 → 常态化，不得改序；零共享文件污染（方案 §十）。

## 记录

- 2027-01-01 v1.0：P1 立项随四件套落盘；16 个工单（S0×2 / S1×3 / S2×8 / S3×2 / S4×1）；本轮仅 ASR-S0-01 完成，ASR-S0-02 受并发会话保护延后，其余 frontier 未开工。
