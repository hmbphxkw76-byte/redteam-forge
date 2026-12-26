# 阶段 D 条目清单与工单集 — skill-driven-engagement-platform

> version: 0.1.0 | 2026-12-26 | slug: `skill-driven-engagement-platform` | stage: D（证明与交付：Proof Card + 截图 + PDF/7z）
> 权威输入：`.planning/requirements/skill-driven-engagement-platform/skill_driven_engagement_platform_design.md` v0.2.1（只引用章节号，不复述规格）
> 前置：阶段 C 全 done（C-01..C-05 + 门-T）；设计 §九 阶段 D 行；决策 144 D-05（PDF/7z 依赖策略 = 隔离 venv 引入锁定第三方依赖，须过 license/maturity 评审与 lock 冻结）；SSOT `docs/architecture/INDEX.md` §0.4 变更控制
> 红线：唯一入口 `glue/run.py`；scope fail-closed；证据链 append-only + canonical SHA-256；新增编排模块一律 `glue/`；命名 10 硬规则（§7.3）；schema_version 递增；发现方案缺口走 P4/§0.4；不落 `redteam_forge`
> 拆解纪律（总控 §四 S1）：单小时可完成 / 可独立收口 / 判据可机械核验；本文件仅拆解不实施

## 一、条目清单（与设计 §九 阶段 D 行 1:1 对齐）

| 条目 | 主题 | 对应设计章节 | 出口判据引用 |
|---|---|---|---|
| D-01 | proof.py Proof Card + gate | 设计 §四 4.5、§五 5.3、§六 proof.py/operator.py 行 | AC-06（卡面） |
| D-02 | 截图摄取/脱敏/quarantine 管线 | 设计 §五 5.3、§六 evidence.py 行、§七 威胁模型增量 | AC-06（证据面） |
| D-03 | report_export 模板 + PDF + 7z | 设计 §五 5.3、§六 operator.py 行、§九 D-03 | AC-06（导出面） |
| D-04 | operator 集成 | 设计 §六 operator.py 行、§五 5.3 | AC-06（集成面） |
| D-05 | 导出件命名/格式负例与阶段收口 | 设计 §八 AC-06、§九 阶段 D 出口门 | 门-T + AC-06 全绿 |

条目数 = 5，与设计 §九 阶段 D 行 5 项一致，遗漏 = 0。

## 二、工单集（三要素：设计章节号｜生产组件｜完成态判据）

### SDE-D-01 — proof.py Proof Card 与 gate
- 设计章节号：设计 §四 4.5（Proof Card 契约：每目标/目标契约一份）、§五 5.3、§六 proof.py 行、§九 D-01
- 生产组件：`glue/proof.py`（Card 生成 + gate 判定实装）、`tests/test_proof_card_gate.py`（A 阶段占位 → 实作用例）
- 完成态判据：`done_when` = 每目标双证缺一 → `blocked_incomplete`；完整卡过 gate（双证齐 + 哈希核验 + 契约字段齐）；TDD 红→绿；定向 + 全量单发 EXIT 0；`max_steps` = 10
- 依赖：SDE-C-01..C-05（阶段 C 出口门 门-T PASS）
- 确认点: 无（骨架实装，V1 边已登记，零运行时语义变更）

### SDE-D-02 — 截图摄取/脱敏/quarantine 管线
- 设计章节号：设计 §五 5.3（证据流水线）、§六 evidence.py 行（新事件类型/适配器 dispatch/summary 新字段）、§七 威胁模型增量、§九 D-02
- 生产组件：`glue/evidence.py`（截图摄取 + 适配器 dispatch + quarantine 接入，复用 scripts/evidence_quarantine.py 既有面）、`tests/test_evidence_pipeline.py`（管线用例，若 A 阶段已登记载体则扩展）
- 完成态判据：`done_when` = 截图摄取→脱敏→quarantine 全链可运行；敏感面脱敏后不可逆（断言在册）；quarantine 命中 fail-closed 不入主证据链；summary 新字段缺省空且旧包重建兼容；TDD 红→绿；全量单发 EXIT 0；`max_steps` = 12
- 依赖：SDE-D-01
- 确认点: 无

### SDE-D-03 — report_export 模板 + PDF + 7z（D-05 依赖策略单）
- 设计章节号：设计 §五 5.3、§六 operator.py 行（PDF/7z 委托 report_export）、§九 D-03、决策 144 D-05
- 生产组件：`config/engines/report_export.lock`（锁定第三方依赖冻结，如已有则按执行日复核升版）、`.venvs/report_export`（隔离 venv）、`glue/operator.py`（导出接入）/既有 report_export 引擎载体（按 §六 兼容策略：旧 reports/deliverables 保留，新增可选调用）
- 完成态判据：`done_when` = 依赖 lock 冻结（license/maturity 评审留痕 · D-05 口径）+ 隔离 venv 装载成功（不污染 pyrit 主 venv）；PDF/7z 导出件生成成功且命名合规（命名 10 硬规则）；导出件校验（页数/条目/哈希）断言在册；TDD 红→绿；全量单发 EXIT 0；`max_steps` = 15
- 依赖：SDE-D-02
- 确认点: 预确认（推荐选项 = 按锁定依赖引入隔离 venv；理由 = D-05 已拍板、依赖面为报告导出非编排运行时；revert 路径 = lock/venv 删除 + PR revert）

### SDE-D-04 — operator 集成
- 设计章节号：设计 §六 operator.py 行（Proof Card 摄取、PDF/7z 接入）、§五 5.3、§九 D-04
- 生产组件：`glue/operator.py`（Card 摄取 + 导出编排集成）、`tests/test_operator_integration.py`（集成面用例，若既有载体则扩展）
- 完成态判据：`done_when` = run 末段 operator 摄取 Card → gate → 导出全链贯通（run.py 执行链原序零绕过）；旧 reports/deliverables 零回归；TDD 红→绿；全量单发 EXIT 0；`max_steps` = 10
- 依赖：SDE-D-03
- 确认点: 无

### SDE-D-05 — 导出件命名/格式负例与阶段收口
- 设计章节号：设计 §八 AC-06、§九 阶段 D 出口门、§九 D-05
- 生产组件：`tests/test_proof_card_gate.py` + `tests/test_report_export.py`（负例面收口）、门-T 判定记录 `stages/skill-driven-engagement-platform/D/`
- 完成态判据：`done_when` = 命名/格式负例全拒（非法命名/缺双证导出/格式不合规三类 fail-closed）；AC-06 判据全绿（每目标双证缺一 blocked_incomplete + 完整卡导出 PDF+7z 命名合规）；报告证据引用 100% 解析；全量单发 EXIT 0（基线执行日现势重测登记）；门-T 判定记录落盘；`max_steps` = 10
- 依赖：SDE-D-01..D-04 全 done
- 确认点: 无

## 三、阶段 D 门-P1 自动判据预勾稽

| 判据（总控 §二 门-P1 同型） | 结果 | 证据 |
|---|---|---|
| ① 条目清单与设计 §九 阶段 D 行数一致、遗漏 = 0 | PASS | 本文 §一 5 条 = 设计 §九 D-01..D-05 |
| ② grill-with-docs 歧义清零或记录决策依据 | PASS | 设计 v0.2.1 定稿（决策 144 D-05 依赖策略已拍板）；D-03 预确认登记 |
| ③ 每工单三要素齐全 + `done_when`/`max_steps` 声明 | PASS | 本文 §二 5 工单逐条具备 |
| ④ 红线核对通过（含 glue 落位） | PASS | 写入面全落 glue/ + config/ + tests/ + stages/ 证据层；零绕过 run.py；导出件走命名硬规则 |

## 四、依赖链与确认点汇总

- 技术依赖：D-01 → D-02 → D-03 → D-04 → D-05 串行
- 用户确认点：D-03（隔离 venv 引入锁定第三方依赖）已按无人值守规则入队列预确认记录
- 语义不动面：D 阶段零 SSOT 私改；`summary_schema_version` 升级走 schema_version 递增纪律；旧报告/交付物零回归

## 记录

- 2026-12-26 v0.1.0：阶段 D P1 条目清单 5 条 + 工单 5 张落盘（1227-deploy-cde 拆解单 · 用户 20:15 指令授权）；门-P1-D 判据 4 项预勾 PASS（设计层；D-03 预确认已入队列预确认记录，不构成阻塞）。
