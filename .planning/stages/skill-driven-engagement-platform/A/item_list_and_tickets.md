# 阶段 A 条目清单与工单集 — skill-driven-engagement-platform

> version: 0.1.0 | 2026-12-24 | slug: `skill-driven-engagement-platform` | stage: A（契约与治理）
> 权威输入：`.planning/requirements/skill-driven-engagement-platform/skill_driven_engagement_platform_design.md` v0.2.0（只引用章节号，不复述规格）
> 前置：决策 144（D-01–D-06 全部拍板）；dev-workflow §三 P1 阶段启动；SSOT `docs/architecture/INDEX.md` §0.4 变更控制
> 红线：唯一入口 `glue/run.py`；scope fail-closed；Governor；证据链；argv 数组；新增编排模块一律 `glue/`；命名 10 硬规则；schema_version 递增；不私改 SSOT

## 一、条目清单（与需求设计 §九 阶段 A 行 1:1 对齐）

| 条目 | 主题 | 对应设计章节 | 出口判据引用 |
|---|---|---|---|
| A-01 | P4 升版与模块落位（SSOT §3.3/§4.1/§4.2/§5/§7.1/§8.1、V1 边、AGENTS 索引） | §二 2.1、§三 3.1、§九 | AC-07 |
| A-02 | 四契约 schema + 静态校验器（`skill.yaml` / `action_registry.yaml` / scope 信封 / Proof Card / EngagementPlan IR） | §四 4.1–4.6 | AC-01/AC-02/AC-04/AC-06 |
| A-03 | PDF/7z 依赖选型与 license/maturity 评审（隔离 venv lock） | §五 5.3、§十一 D-05 | AC-06 |
| A-04 | V1 边与测试载体登记（含负例夹具目录与目录树同步） | §六、§八 8.1 | AC-01/AC-07 |

条目数 = 4，与设计 §九 阶段 A 行 4 项一致，遗漏 = 0。

## 二、工单集（三要素：设计章节号｜生产组件｜完成态判据）

### SDE-A-01 — SSOT P4 升版与模块落位
- 设计章节号：§二 2.1、§三 3.1、§九 A-01
- 生产组件：`docs/architecture/INDEX.md`、`docs/architecture/chapters/{00,03,04,05,07,08,11}`、`AGENTS.md`（生成区）、`tests/test_integration_verify.py`（V1 边集）
- 完成态判据：`done_when` = P4 升版三处一致 + R-03《联动更新清单》用户确认后写入 + `validate_skill.py` / `lint_arch_refs.py` / `scripts/generate_arch_docs.py --check` 三绿 + V1 边集允许新模块单向依赖且零环；`max_steps` = 12
- 依赖：用户确认联动清单（R-03）；不改任何执行代码

### SDE-A-02 — 四契约 schema 与 fail-closed 校验器
- 设计章节号：§四 4.1–4.6、§九 A-02
- 生产组件：`glue/skillspec.py`（新增）、`glue/skillbook.py` 骨架（新增）、`config/actions/action_registry.yaml` 空注册表、`config/report_templates/`（空目录占位待 P4 登记）、`tests/test_skillbook_compile.py`、`tests/test_action_registry.py`
- 完成态判据：`done_when` = 四类 schema 全部定义并校验；`SKILL_SCHEMA_INVALID` / `SKILL_PARAM_UNBOUND` / `SKILL_ACTION_UNKNOWN` / `SKILL_ACTION_TIER_FORBIDDEN` / `SKILL_PROOF_MISSING` / `SKILL_VERIFIER_UNKNOWN` / `SKILL_DAG_INVALID` / `SKILL_PAYLOAD_HASH_MISMATCH` 等负例全部 fail-closed；显式 `depends_on` DAG 无环可达；`plan_hash` 字节确定；TDD 红→绿；`max_steps` = 15
- 依赖：SDE-A-01（V1 边与目录树登记）

### SDE-A-03 — scope 信封与 Proof Card schema 校验器
- 设计章节号：§四 4.3、§四 4.5、§四 4.6、§九 A-02
- 生产组件：`glue/scope.py`（仅 schema 常量/校验函数增量）、`glue/proof.py`（新增骨架，仅 Card 校验不采集）、`tests/test_engagement_scope_envelope.py`、`tests/test_proof_card_gate.py`
- 完成态判据：`done_when` = `engagement` 段引用 `profile_id` + `profile_sha256`，不复制计分/时间框/报告预留/诱饵止损数值；非法 CIDR/域名/排除项/未知字段/`max_hosts` 越界全拒；`scope.denied` / `scope.expansion.*` / `profile.resolved` 事件字段齐全；Proof Card 双层 gate（OSAI 答案+截图；内部三证+报告引用）负例全拒；scope v1 零回归；`max_steps` = 12
- 依赖：SDE-A-01

### SDE-A-04 — PDF/7z 依赖评审与锁定
- 设计章节号：§五 5.3、§十一 D-05、§九 A-03
- 生产组件：`config/engines/<pdf_export>.lock` 或独立 venv lock 草案（仅评审后落盘）、评审记录 `.planning/stages/skill-driven-engagement-platform/A/dependency_review.md`
- 完成态判据：`done_when` = 至少 2 个候选方案对比（PDF 引擎 / 7z 库），license、成熟度、可审计性、离线可装性逐项留证；选定方案精确锁版本；不引入未评审依赖；`max_steps` = 8
- 依赖：SDE-A-01（目录树登记）

### SDE-A-05 — V1 边与测试载体登记总核对
- 设计章节号：§六、§八 8.1、§九 A-04
- 生产组件：`tests/test_integration_verify.py`、`tests/` 新增载体占位与 `scripts/generate_index.py --write`（生成区）
- 完成态判据：`done_when` = 新增 `glue/skillspec.py`/`glue/skillbook.py`/`glue/actions.py`/`glue/engagement.py`/`glue/proof.py`/`glue/report_export.py` 全部在 V1 边白名单登记且无环；AGENTS 生成区幂等回填；全量 `scripts/run_full_suite.py` 单发 EXIT 0；`max_steps` = 10
- 依赖：SDE-A-01..04

## 三、阶段 A 门-P1 自动判据预勾稽

| 判据（总控 §二 门-P1） | 结果 | 证据 |
|---|---|---|
| ① 条目清单与设计 §九 阶段 A 行数一致、遗漏 = 0 | PASS | 本文 §一 4 条 = 设计 §九 A-01..A-04 |
| ② grill-with-docs 歧义清零或记录决策依据 | PASS | 设计 §十一 D-01–D-06 决策 144 全确认；R-03 联动清单列为 SDE-A-01 人工门 |
| ③ 每工单三要素齐全 + `done_when`/`max_steps` 声明 | PASS | 本文 §二 5 工单逐条具备 |
| ④ 红线核对通过（含 glue 落位） | PASS | 无直连引擎/无绕过 run.py；新增模块全落 `glue/`；SSOT 私改禁止显式列为依赖 |

> 工单执行顺序：SDE-A-01 → SDE-A-02 ∥ SDE-A-03 ∥ SDE-A-04 → SDE-A-05（R-02 仅在无共享文件冲突时触发；阶段序列串行）。

## 记录

- 2026-12-24 v0.1.0：阶段 A P1 条目清单 4 条 + 工单 5 张落盘；门-P1-A 判据 4/4 PASS（设计层；实施前仍须 R-03 联动清单人工确认后写入 SSOT）。
