# SDE-A-01..05 只读开工细化清单（M1 产出 · relay 1226-M1）

> version: 0.1.0 | 2026-12-25 | slug: `skill-driven-engagement-platform` | stage: A
> 性质：**只读 kickoff**——零 SSOT 写入、零 glue/config/tests/scripts 改动、零 `active_requirement_slug` 触碰（晨报 §三.3 slug 绑定 platform 拍板留晨间会话）。全部「写入面」条目均标注**待用户确认后另行派发**。
> 权威输入：`.planning/stages/skill-driven-engagement-platform/A/item_list_and_tickets.md` v0.1.0（§一 4 条目 / §二 5 工单三要素 / §三门-P1 勾稽 4/4 PASS）+ 设计文档 `.planning/requirements/skill-driven-engagement-platform/skill_driven_engagement_platform_design.md` v0.2.1（只引用章节号与行号锚点，不复述规格）。
> 行号基准：2026-12-25 现势实测（design 445 行 / INDEX 76 行 / ch03 §3.3 :52 / ch04 §4.1 :11 / ch07 §7.1 :12 / ch08 §8.1 :11 / ch11 §11.2 :15 / V1 边 test_integration_verify.py :298-326 / AGENTS.md 139 行头部 :1-2）。执行日须按当日现势复核行号。

---

## 一、SDE-A-01 六面核对表（SSOT 现势差异登记 · 只核对不写入）

> 六面 = item_list §一 A-01 行所指 SSOT 六节；V1 边集与 AGENTS 生成区为生产组件第 7/8 面；chapters/00（§0.4 流程载体）与 chapters/11（§11.2 变更记录）为升版事务伴生面。

| # | 面 | 现势锚点（2026-12-25 实测） | 现势与设计差异登记 | 写入面（待用户确认后另行派发） |
|---|---|---|---|---|
| 1 | SSOT §3.3 glue 模块图 | ch03 `:52`「glue 层最小自研清单（唯一出处；路径 A 6 文件 + 路径 B 专用 1 文件）」+ `:64` v7.1 实施状态注记；增补区§3.3 模块表 `:174-185` 已列 orchestrate/planner/context/opsec/verifiers/recon/operator | 设计 §三 3.1（design :109-126）新增 6 模块 skillspec/skillbook/actions/engagement/proof/report_export 均未在 §3.3 登记；glue/ 实测 14 文件（13 py + intent_to_cli.yaml），零新模块落盘（符合设计阶段定位，零漂移） | ch03 §3.3 表新增 6 行 + v7.1 型实施状态注记；**待用户确认后另行派发** |
| 2 | SSOT §4.1 签名 scope | ch04 `:11`「签名 scope（glue/scope.py）」 | 设计 §四 4.3（design :196-224）scope payload 可选 `engagement`/`target_ranges` 段未登记；glue/scope.py 现无对应 schema 常量 | ch04 §4.1 增补段（v1 兼容、未知字段拒绝口径）；**待用户确认后另行派发** |
| 3 | SSOT §4.2 Governor | ch04 `:21`「最小 Governor（glue/run.py 内置）」 | 设计 §四 4.5 Proof Card 双层 gate（design :249-268）与审批令牌语义未在 §4.2 登记 | ch04 §4.2 增补（proof-first/proof reserve/双层 gate 判据）；**待用户确认后另行派发** |
| 4 | SSOT §5 证据链 | ch05 §5.1-5.6（`:11`/`:17`/`:23`/`:41`/`:50`/`:70`） | 设计 §四 4.6 证据事件扩展（design :269-288，追加不改旧事件）与 Proof Card 机制未登记；`scope.denied`/`scope.expansion.*`/`profile.resolved` 事件字段未入 §5 | ch05 §5 增补（新事件类型 + Proof Card + 反幻觉规则扩展引用）；**待用户确认后另行派发** |
| 5 | SSOT §7.1 目录树 | ch07 `:12` 完整目录树 + `:93` v7.1 注记 + `:95` v7.6 注记 | 设计 §二 2.1（design :74）所指 `config/actions/`、`config/engagements/`（若采纳）、skills 子树 `skill.yaml` 约定均未登记；实测 `config/actions/`、`config/report_templates/`、`config/engagements/` 目录不存在；`.agents/skills/prompt-injection/` 仅 SKILL.md/assets/references/scripts，**无 skill.yaml**（零漂移） | ch07 §7.1 树注（v7.1/v7.6 型注记行追加，不改冻结原文与 § 号）；**待用户确认后另行派发** |
| 6 | SSOT §8.1 V 项 | ch08 `:11`「8.1 验收目录 V1-V16」 | 设计 §八 8.1（design :364-376）AC-01..AC-09 需求级验收建议写入 V 项，现 V1-V16 无对应载体行 | ch08 §8.1 表追加验收载体行（AC→V 映射）；**待用户确认后另行派发** |
| 7 | V1 边集 | test_integration_verify.py `:298-318` 精确边集断言（9 边）+ `:319-326` engines 双断言（零 glue import + 不被路径 A import） | 新 6 模块 import 边未登记；白名单为精确集合断言——新模块每条边须显式登记，fail-closed；当前零代码落盘零漂移 | 随 SDE-A-02..05 代码落盘同步登记（SDE-A-05 总核对）；**待用户确认后另行派发** |
| 8 | AGENTS 生成区 | AGENTS.md `:1-2` plan v7.6 三处一致（INDEX = AGENTS 头部 = dist 头部，CI `arch-docs-consistency` 校验）；139 行 | 生成区如实反映现势（无新模块无新目录），零差异；P4 升版后须 `scripts/generate_index.py --write` 幂等回填（禁手改） | 幂等回填（P4 事务内）；**待用户确认后另行派发** |
| 9 | INDEX 版本行 + §11.2 | INDEX `:3` plan v7.6 + `:65` 版本谱系；ch11 §11.2 `:15`，尾行 = v7.6（`:36`） | 设计 §二 2.1（design :73/:78）要求 P4 升版三处同步 + **治理口径改判显式登记**（决策 102「零新增 glue 模块」→ 新 6 模块，且 §11.2 留痕须前向引用 glue-tests-refactor 拆分改判〔ledger/budget_governance/approval/osai_drill〕，两段互引闭环防审计断档）——现 §11.2 无该改判行 | §0.4 事务：INDEX 版本行升版 + ch11 §11.2 追加（含双改判互引）+ AGENTS 头部同步 + dist 重组装；**待用户确认后另行派发** |
| 10 | chapters/00 §0.4 | ch00 变更控制（流程载体） | 无差异；P4 升版事务须按 §0.4 序执行（版本递增→§11.2 追加→AGENTS 同步→影响面 grep→CI 校验） | 流程遵循项，非独立写入面 |

## 二、SDE-A-02..05 逐单只读子集细目

### SDE-A-02 — 四契约 schema 与 fail-closed 校验器

- **只读子集**（单小时可完成）：① 设计 §四 4.1/4.2/4.4（design :132-167/:169-195/:225-248）契约字段与错误码逐条核对——8 类负例错误码清单（SKILL_SCHEMA_INVALID/SKILL_PARAM_UNBOUND/SKILL_ACTION_UNKNOWN/SKILL_ACTION_TIER_FORBIDDEN/SKILL_PROOF_MISSING/SKILL_VERIFIER_UNKNOWN/SKILL_DAG_INVALID/SKILL_PAYLOAD_HASH_MISMATCH，design :167）与 `plan_hash` 字节确定性口径（design :114）；② `SKILL_PAYLOAD_HASH_MISMATCH` 与 D13 载荷注册表（glue/payloads.py，SSOT §3.6）勾稽点核对；③ 负例测试载体规划登记：`tests/test_skillbook_compile.py`、`tests/test_action_registry.py`（design :344 待新增清单，现不存在）。
- **依赖与阻塞点**：依赖 SDE-A-01（V1 边与目录树登记先行）；skillspec 不 import run.py 防环（design :113）。
- **写入面（待用户确认后另行派发）**：`glue/skillspec.py`（新增）、`glue/skillbook.py` 骨架（新增）、`config/actions/action_registry.yaml` 空注册表、`config/report_templates/` 目录占位（P4 登记）、tests×2；`max_steps`=15（item_list §二）。

### SDE-A-03 — scope 信封与 Proof Card schema 校验器

- **只读子集**：① 设计 §四 4.3/4.5/4.6（design :196-224/:249-268/:269-288）字段核对——engagement 段引用 `profile_id`+`profile_sha256` 不复制数值、非法 CIDR/域名/排除项/未知字段/max_hosts 越界拒绝集、Proof Card 双层 gate（OSAI 答案+截图 / 内部三证+报告引用）；② glue/scope.py 现势 schema 常量与校验函数落点预登记（HMAC 覆盖沿用 canonical JSON，design :118）；③ 事件字段清单预登记（`scope.denied`/`scope.expansion.requested/approved/denied`/`profile.resolved`）；④ 负例测试载体规划：`tests/test_engagement_scope_envelope.py`、`tests/test_proof_card_gate.py`（现不存在）。
- **依赖与阻塞点**：依赖 SDE-A-01；scope v1 零回归为硬判据（无新段时旧逻辑零变化，design :333）。
- **写入面（待用户确认后另行派发）**：`glue/scope.py`（仅 schema 常量/校验函数增量）、`glue/proof.py`（新增骨架，仅 Card 校验不采集）、tests×2；`max_steps`=12。

### SDE-A-04 — PDF/7z 依赖评审与锁定

- **只读子集**：① 设计 §五 5.3（design :316-321）+ §十一 D-05（design :423）口径核对——隔离 venv lock（**禁混装 .venvs/pyrit**，v0.2.1 评估 ② 订正已删除「锁进 .venvs/pyrit」选项）；② 候选调研面：PDF 引擎 ≥2 候选、7z 库 ≥2 候选，license/成熟度/可审计性/离线可装性四维逐项留证；③ 评审记录载体规划：`.planning/stages/skill-driven-engagement-platform/A/dependency_review.md`（item_list §二 SDE-A-04 行）。
- **依赖与阻塞点**：依赖 SDE-A-01（目录树登记先行）；「不引入未评审依赖」为硬红线。
- **写入面（待评审后落盘 · 仍待用户确认后另行派发）**：`config/engines/<pdf_export>.lock` 或独立 venv lock 草案 + dependency_review.md；`max_steps`=8。

### SDE-A-05 — V1 边与测试载体登记总核对

- **只读子集**：① V1 边白名单登记清单预生成——6 新模块 × 允许边（skillspec/skillbook/actions/engagement/proof/report_export 各自依赖面，禁环），对照 test_integration_verify.py `:298-326` 精确断言形态；② tests/ 新增载体占位清单（§二各单预登记的 6 个测试文件 + design :344 示例清单合并去重）；③ AGENTS 生成区幂等回填面（`scripts/generate_index.py --write`）；④ 全量基线口径核对——AC-07 动态基线（design :374：2026-12-24 为 1503，以执行日现势为准；当前 CI 基线 1508）。
- **依赖与阻塞点**：依赖 SDE-A-01..04 全部完成；全量 `scripts/run_full_suite.py` 单发 EXIT 0 为 done_when 组成项（执行日按队列纪律单独排窗）。
- **写入面（待用户确认后另行派发）**：tests/test_integration_verify.py（V1 边集）、tests/ 载体占位、AGENTS 生成区回填；`max_steps`=10。

## 三、依赖链与全局阻塞点总览

```
SDE-A-01（P4 升版 SSOT；人工门 R-03 + slug 拍板）
  └→ SDE-A-02 ∥ SDE-A-03 ∥ SDE-A-04（无共享文件冲突时并行；R-02）
        └→ SDE-A-05（总核对 + 全量回归）
```

- **人工门（阻塞 SDE-A-01 写入面）**：① 用户晨间确认 R-03《联动更新清单》后写入（item_list §二 SDE-A-01 依赖行 + 晨报 §四.2）；② slug 绑定 platform 拍板 + `active_requirement_slug` 切换留晨间会话（queue 头注引晨报 §三.3）——本 kickoff 零触碰。
- **执行序背书**：决策 145（design :442）——本需求阶段 A 排 arch-baseline-slim 之后，SSOT 二次精简与 R-03 无冲突。
- **门-P1 勾稽**：item_list §三 4/4 PASS（设计层）；实施前仍须 R-03 人工确认后写入 SSOT（item_list 记录行）。

## 四、本 kickoff 自检留痕

- 只读核对面：INDEX.md 全文 76 行、ch03/04/05/07/08/11 锚点行、V1 边 test_integration_verify.py :290-330、AGENTS.md :1-19、glue/ 与 config/actions|report_templates|engagements 目录存在性、.agents/skills/prompt-injection/ 内容清单。
- 差异登记为零写入：全部写入面条目均标注「待用户确认后另行派发」；本文件为 .planning 层唯一新增，零仓外改动。
- lint_arch_refs 复跑 EXIT 0（只读基线零漂移）；未跑全量（M1 零运行工单，基线由 CI 承载）。
