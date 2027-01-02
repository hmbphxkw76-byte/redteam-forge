---
name: framework-review
version: "1.2"
description: redteam-forge 框架映射季度复核技能——季度复核、上游框架版本发布或映射条目变更时使用：核对版本/来源/快照哈希/ATLAS release、禁 latest，更新映射并输出复核报告。
---

# framework-review 框架映射季度复核技能

> 定位：bookkeeping 层流程技能，不是事实源；复核口径唯一出处 = 方案 §6.3/§12.2/§5.2。落点 `.planning/skills/framework-review/`；不得复制到 `.agents/skills/`。
> 调用：维护期/季度节律（总控 §一 F 行 / 方案 §6.3）；由 dev-workflow 维护期入口或显式输入触发。

## 一、何时用

- 季度复核节律到达（方案 §6.3：框架版本与快照每季度复核）
- 上游发布：OWASP LLM Top 10 / Agentic / MCP、MITRE ATLAS、ATT&CK、NIST AI RMF 版本变更
- `rules/framework-mapping.yaml` 条目新增/修改或报告框架覆盖行异常

## 二、权威输入（只引用，不复述规格）

| 角色 | 路径 | 用途 |
|---|---|---|
| 架构 SSOT | `docs/architecture/INDEX.md`（§ 号冻结，正文 = chapters/） | §6.3 版本表与机制、§12.2 审计对齐、§5.2 RT-xx 对照、§8.1 V5 |
| 模板（需求级） | 活跃需求目录 `requirements/<active_requirement_slug>/` 下同名模板（slug 由 `.planning/execution_status.md` 头部字段决定；历史需求归档后本行悬置，季度复核唯一数据源 = 映射文件，不依赖需求级文件） | §三 矩阵 M33 等对应条目（历史口径） |
| 总控（需求级） | 活跃需求目录下同名总控（同上；`run_quarterly_review.py` 零需求级依赖） | §三 自主决策、§四 R1 升级人工（历史口径） |
| 映射文件 | `rules/framework-mapping.yaml` | 复核对象（元数据 + RT-xx 对照表） |

## 三、核心流程（每步带完成判据）

1. **盘点基线**：读取 `rules/framework-mapping.yaml` 各框架 `version`/`source_url`/`verified_at`/快照哈希与 ATLAS release 字段；列出到期、缺字段、疑似漂移项。完成判据：盘点清单逐项列出字段现状。
2. **上游核实**：按官方来源核对现行版本与条目；LLM Top 10 按 `llm_top_10.edition` 参数化（现行 2025；2026 官方发布按 §0.4 追加 edition 快照与双版对照）。完成判据：每框架均有核实结论、来源与核实日期。
3. **更新与固化**：按需更新映射字段/快照哈希/`verified_at`；结构或口径变更走 schema_version / P4（模板 P4 块 + 总控 §四 R1，§0.4），禁写 `latest`。完成判据：映射文件通过 lint（编号格式 `LLM\d\d` / `AML.T\d+` / AI RMF 函数-子类别 / 必填字段）且快照哈希一致。
4. **影响面与回归**：grep 引用该框架版本/章节号的位置；跑 `.venvs/pyrit` 相关测试（V5/V12/映射 lint 与黄金样例）；触达 `docs/architecture/**` 的文档面一致性核验走 `arch-ssot-governance` 三命令（D-3 单一验证通道）。完成判据：受影响位置清单与测试结果已记录，文档面三命令全绿。
5. **输出复核报告**：落 `.planning/requirements/framework-review/<YYYY-QN>.md`（多需求 slug 规则），含逐框架结论、变更项、待拍板项、下次复核时间。完成判据：报告落盘且待办清零或入《待拍板队列》。

> **纠错回写薄指针（8.4 节）**：执行后交接物验真与错误结论回写按 `arch-ssot-governance/references/unified-format.md` 8.4 节 + `ops-improvement-loop` 决策表／五级分级；本技能既有判据／门／流水线零改动（热路径豁免 · ASR 影响: 需评估 · 证据完整性: 正向）。
> **确证行薄指针（8.5 节）**：完成声明／反思／纠正／核实须按 `arch-ssot-governance/references/unified-format.md` 8.5 节落 CERT 确证行（V|X|P 三态 + 证据指针 + 独立复核），禁裸声明与虚假反思／虚假纠正／虚假报告；本技能既有判据／门／流水线零改动（热路径豁免 · ASR 影响: 需评估 · 证据完整性: 正向）。


## 四、红线（违者即停）

- 禁写 `latest`；不凭记忆或二手来源固化版本/哈希；每条映射必须记录所用 ATLAS release 版本号（方案 §6.3）。
- 方案级版本/口径改判先走 P4（模板 P4 块 + 总控 §四 R1，§0.4），不得先改实现后改文档。
- 不改 `AGENTS.md` 生成区；不绕 `glue/run.py`（方案 §4.3）；共享文件改动前先登记占用（总控 §九 9.4）。
- 只动映射与复核记录，不顺手修改其它技能或方案外文件。

## 五、产出落点（`.planning/` 子目录约定）

| 产出 | 落点 | 说明 |
|---|---|---|
| 复核报告 | `.planning/requirements/framework-review/<YYYY-QN>.md` | 逐框架结论 + 来源 + 待办 |
| 映射更新 | `rules/framework-mapping.yaml` | 方案 §7.1 树内既有路径 |
| 待拍板/变更 | `.planning/execution_status.md`、`.planning/requirements/p4-<偏差号>/` | 队列登记 / 转 P4（模板 P4 块 + 总控 §四 R1） |

## 六、参考与验证脚本

- 复核清单与字段要求：`references/review-checklist.md`
- 自动验证：`.venvs/pyrit/Scripts/python.exe .planning/skills/framework-review/scripts/validate_skill.py`（退出码 0 为通过）
- 确定性复核执行：`.venvs/pyrit/Scripts/python.exe .planning/skills/framework-review/scripts/run_quarterly_review.py [--date YYYY-MM-DD]`（复用 `glue/evidence.py` 生产函数 · 快照哈希重验 + 到期判定 fail-closed · 记录追加 `spike/wp14_ops/quarterly_review.jsonl` · overdue 时退出码 1）

## 记录

- 2026-12-24 v1.1（LLM-F-03 · 决策 125）：§六补确定性复核执行载体 `run_quarterly_review.py`（工具层落位 · PZ-F-03 择优 · 复用 WP-14 生产函数，零生产代码改动）。
- 2026-12-25 v1.2（D-3 单一验证通道接线 · 用户确认；同日因并发分支切换丢失后重放）：§三.4 补触达 `docs/architecture/**` 时走 arch-ssot-governance 三命令核验（全体技能生效条款，arch-ssot-governance references/unified-format.md §八为规则单一出处）；复核逻辑零改动。
- 2026-12-19 v1.0 创建：框架映射季度复核技能，对齐 dev-workflow 规范。
- 2027-01-02（纠错回写闭环 · L2 轻量 · 用户拍板四项推荐值）：接入 unified-format 8.4 节执行后纠错回写与交接物验真薄指针，全体技能生效；既有判据／门／流水线零改动（热路径豁免），未 bump 版本。
- 2027-01-02（确证行与反虚假闭环 · L2 轻量 · 用户拍板三项推荐值）：接入 unified-format 8.5 节确证行（CERT 三态）与反虚假三禁薄指针，全体技能生效；既有判据／门／流水线零改动（热路径豁免），未 bump 版本。
