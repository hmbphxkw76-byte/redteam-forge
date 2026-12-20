# dev-workflow 技能最佳实践对齐 · 实施记录

> 版本：v1.0｜日期：2026-12-19｜对应设计：`01_design_doc.md`（v1.0）
> 原则：每项修改可追溯到对齐项（A-xx）与验证用例（F/S/C-xx）；原有核心功能全部保留；改动限定在 `.planning/` 内。

## 一、改动文件清单

| 文件 | 动作 | 说明 |
|---|---|---|
| `.planning/skills/dev-workflow/SKILL.md` | 重构（v1.1 → v1.2） | 去硬编码阈值、补规则完成判据、补调用方式/version、新增"七、参考与验证脚本"、落点表补 4 行、记录追加 v1.2；7 步循环/门判据/红线/技能链/记录保留 |
| `.planning/skills/dev-workflow/execution_policy.yaml` | 升版（schema_version 1 → 2） | 新增 `defaults.log_format`、`defaults.log_fields`（16 字段单一出处）、R-01 `logging.events: [auto_decision, escalation]`；既有键语义不变 |
| `.planning/skills/dev-workflow/references/policy-schema.md` | 新增 | 参数键语义/取值约束/调优指南/schema_version 迁移记录（数值以 YAML 为准，不复写） |
| `.planning/skills/dev-workflow/references/execution-log-schema.md` | 新增 | 日志写入协议、16 字段定义、事件枚举、示例、6 项监控调优指标 |
| `.planning/skills/dev-workflow/scripts/validate_skill.py` | 新增 | 26 条断言（F8/S8/C10），stdlib + PyYAML，退出码 0/1/2 |
| `.planning/04-topics/dev-workflow-alignment/01_design_doc.md` | 新增 | 结构化设计文档（对齐项 A-01~A-12） |
| `.planning/04-topics/dev-workflow-alignment/02_implementation_record.md` | 新增 | 本文件 |
| `.planning/04-topics/dev-workflow-alignment/03_verification_report.md` | 新增 | 验证用例与结果证据 |
| `.planning/04-topics/dev-workflow-alignment/00_closed_loop_deliverables.md` | 新增 | 闭环总览与验收指标达成 |

未改动（范围外确认）：`.agents/skills/`（仍 20 个）、`AGENTS.md`、`glue/`、`config/`、`rules/`、`tests/`、`.github/workflows/ci.yml`、`.planning/` 根级 12 个文件及 `阶段A–E-工单/`、`spike/`。

## 二、对齐项实施追踪表

| 对齐项 | 优先级 | 实施动作（文件/位置） | 验证用例 | 状态 |
|---|---|---|---|---|
| A-01 阈值参数单一出处 | P0 | `SKILL.md` §3.2/§3.3/§3.4 改为只引参数键名（`min_ready_tickets`/`max_agents`/`load_guard` 等），删除 80%/2048/默认 2/≤3 等硬编码 | S-01 | 已关闭 |
| A-02 日志字段/事件单一出处 | P0 | `execution_policy.yaml` schema_version 2 新增 `defaults.log_format`/`log_fields`（16 字段）与 R-01 `logging.events`；`SKILL.md` §3.4 与 `references/execution-log-schema.md` 只引用 | F-05 / S-03 | 已关闭 |
| A-03 渐进披露 | P1 | 新增 `references/policy-schema.md`、`references/execution-log-schema.md`；`SKILL.md` 新增"七、参考与验证脚本"指针；行数 120 ≤ 120 | S-08 | 已关闭 |
| A-04 规则完成判据 | P1 | `SKILL.md` §3.2/§3.3/§3.4 各增"完成判据"（日志事件 + 门 + 追加式约束） | F-03 / F-04 / F-05 | 已关闭 |
| A-05 调用入口说明 | P1 | `SKILL.md` 头部新增"调用"行（入口指针 + 显式口令）；与 `new_session_startup_prompt.md` 流程技能指针一致 | F-01 / S-06 | 已关闭 |
| A-06 自动验证脚本 | P0 | 新增 `scripts/validate_skill.py`，实跑 26/26 PASS（退出码 0） | F-01~F-08 / S-01~S-08 / C-01~C-10 | 已关闭 |
| A-07 元数据规范 | P1 | `SKILL.md` frontmatter 增 `version: "1.2"`；description 补触发分支（续跑/启动/领单/验收/偏差/终验），长度 116 ≤ 200；name = 目录名 `dev-workflow` | F-01 | 已关闭 |
| A-08 项目红线合规 | P0 | 验证脚本断言无 `pyrit_scan`/引擎 CLI 直连命令、未复制到 `.agents/skills/`、V2 check 通过、攻击技能仍 20 个 | S-02 / S-04 / S-07 | 已关闭 |
| A-09 口径引用可定位 | P0 | 验证脚本断言方案 §0.2/§0.4/§4.3/§7.1/§7.3/§9、总控 §一/§二/§三/§四/§七/§九 9.2–9.4、模板 §三/§四/P2-5 锚点均存在 | S-05 | 已关闭 |
| A-10 回退行为可验证 | P0 | 验证脚本内置确定性模拟：C-01~C-10 覆盖串行/定容/负载超限/不可测/配置缺失/R-01 放行/升级/冲突冻结 | C-01~C-10 | 已关闭 |
| A-11 交付物落点与索引 | P2 | 新增 `.planning/04-topics/dev-workflow-alignment/` 四件套；`SKILL.md` §五落点表补参数参考/验证脚本/对齐交付物 3 行 | S-06 | 已关闭 |
| A-12 原有核心功能保留 | P0 | 逐项核对见第三节（6/6 保留） | F-02 / F-06 / F-07 / F-08 | 已关闭 |

## 三、原有核心功能保留核对（6/6）

| # | 原功能（v1.1） | v1.2 位置 | 核对结果 |
|---|---|---|---|
| 1 | 7 步执行循环 + 每步完成判据 | `SKILL.md` §3.1（原文保留，仅追加调度挂钩说明） | 保留（F-02：7 步、7 处完成判据） |
| 2 | 自动门与门判据（门-P1/T/P3/P5） | §3.1 步骤 2/4/5 + §四红线"门未过不得跳过" | 保留 |
| 3 | 红线 6 条 | §四（原文保留） | 保留（S-04：6 条，无直连命令） |
| 4 | 产出落点表 | §五（原 9 行保留 + 新增 3 行） | 保留并扩展（S-06） |
| 5 | 技能链 P1–P5 + diagnosing-bugs | §六（原文保留） | 保留（F-07） |
| 6 | 记录（v1.0 / v1.1） | 记录（原文保留 + 追加 v1.2） | 保留（F-08） |

## 四、schema_version 迁移说明（R9）

- 1 → 2：仅新增 `defaults.log_format`、`defaults.log_fields`、`rule_r01_autonomous_decision.logging.events`；既有键与语义零变更。
- 迁移注记写入 `execution_policy.yaml` 文件头与 `references/policy-schema.md` §四。
- 回滚：删除上述新增键并把 `schema_version` 改回 1，同步回退 SKILL.md/references 引用即可（git 单文件回退）。

## 五、实施结论

12/12 对齐项已实施并对应验证用例；未触碰范围外文件；原有 6 项核心功能全部保留；实施过程无方案级变更（P4 未触发）。

## 六、增量变更（v1.3 · 多需求子目录规则）

| 文件 | 动作 | 说明 | 验证用例 |
|---|---|---|---|
| `.planning/skills/dev-workflow/SKILL.md` | 修改（v1.2 → v1.3） | §五压缩表格行腾出行数预算；增补多需求归属、`<需求 slug>` 命名、归属去重、状态/日志共写 4 条规则；专题/规格/归档落点改为 `<需求 slug>/`；记录追加 v1.3 | S-08 / S-09 |
| `.planning/skills/dev-workflow/scripts/validate_skill.py` | 修改 | 新增 S-09：断言 §五 多需求规则齐全 + `04-topics/` 现有子目录 slug 合规（无空格/特殊字符） | S-09 |
