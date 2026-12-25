# 实施对齐与验证提示词模板（skill-driven-engagement-platform · 配套设计 v0.2.1）

> 版本：v1.0｜日期：2026-12-25｜配套权威：《skill_driven_engagement_platform_design.md》v0.2.1（下称"设计"，路径 `.planning/requirements/skill-driven-engagement-platform/`）；上游基线：`docs/architecture/INDEX.md`（SSOT v7.7，下称"SSOT"——INDEX.md + chapters/ 为架构唯一事实源）。
> **地位声明**：本模板是设计的实施配套工具（需求级流程文件 · bookkeeping 层），不是第二事实源。一切规格只引用设计章节号；矩阵中的"摘要"仅为定位提示，冲突时以设计原文为准。涉及执行层架构（glue 文件清单、目录树、命名、V1 边集、schema_version）时以 SSOT 为最终权威。
> **使用总则**：五个提示词块均可整块拷贝到新会话直接使用，仅需填入 ⟨…⟩ 填空字段；流程编排经 `.planning/skills/dev-workflow` 驱动；发现设计问题一律走 P4（SSOT §0.4 变更控制），任何位置不允许就地私改设计。
> **红线总纲（全程有效）**：唯一执行入口 `glue/run.py`、禁直连引擎（SSOT §4.3）；新增编排模块全部落 `glue/`（0.9.0 用户拍板）；命名 10 硬规则（SSOT §7.3）；单一出处纪律（SSOT §0.2）；V1 边集变更仅限登记型工单（设计 §九 A-04）；禁 --purge --apply。

## 一、使用说明（何时用哪块）

| 阶段 | 块 | 用途 |
|---|---|---|
| 逐工单实施前 | P1 | 正向对齐：设计章节号 → 工单三要素核对 |
| 逐工单实施 | P2 | 规格驱动实施 + TDD + 落账 |
| 阶段/单收尾 | P3 | 反向对齐验收：实施 → 设计逐条回勾 |
| 方案偏差时 | P4 | 变更控制：偏差冻结 → 影响面 → 用户拍板 → 升版 |
| 全需求收口 | P5 | 终验：AC-01..AC-09 全量审计 |

## 二、提示词块（整块拷贝使用）

### P1 阶段启动（正向对齐）

```text
【P1 阶段启动 · skill-driven-engagement-platform】
输入：.planning/requirements/skill-driven-engagement-platform/（设计 v0.2.1 + 本模板 + 总控）。
任务：
1. 读设计 §九 阶段表定位当前阶段条目；逐条核对三要素（设计章节号｜生产组件｜done_when）。
2. grill-with-docs 歧义清零或逐条记录决策依据（引用设计章节号）。
3. 产出条目清单至 .planning/stages/skill-driven-engagement-platform/<stage>/item_list_and_tickets.md。
4. 门-P1 自检（总控 §二）：行数一致零遗漏 / 歧义清零 / 三要素齐 / 红线核对（含 glue 落位）。
红线：不建方案外文件；新增编排模块一律 glue/；SSOT 零写入（写入面走 P4 用户确认）。
```

### P2 阶段实施（规格驱动）

```text
【P2 实施 · ⟨工单号⟩】
输入：设计 ⟨章节号⟩ + 工单三要素 + 总控门-T 判据。
任务：
1. 按设计原文实施；新增编排模块落 glue/；命名过 10 硬规则（SSOT §7.3）。
2. TDD：关联测试先行（.venvs/pyrit/Scripts/python.exe）；契约/schema 负例先行（三负例拒收）。
3. 闸门：三闸（lint_arch_refs + generate_arch_docs --check + generate_index --check）+ validate_skill×2 全绿。
4. 落账：execution_log.jsonl 追加 workorder_start/done；进度真源回写（单写者：fetch 后落笔）。
5. 会话收尾——调用 handoff（references/handoff.md）：任务/状态/关键路径/未决项/下一步；摘要写回 .planning/execution_status.md 本需求段（总控 §五）。
红线：禁改 glue 运行时逻辑与 V1 边集（登记型工单除外）；全量单测按队列口径执行（单发禁并行）。
```

### P3 阶段验收（反向对齐 · 单阶段）

```text
【P3 验收 · ⟨阶段⟩】
任务：
1. 反向对齐：实施产物逐条回勾设计 ⟨阶段表行⟩，零遗漏。
2. code-review 双轴评审（Standards 轴 = SSOT 章节；Spec 轴 = 设计章节号）记录完成。
3. 测试实跑绿 + CI 四 job 绿 + SSOT 版本三处一致（INDEX = AGENTS = 总控引用）。
4. 门记录落 .planning/stages/skill-driven-engagement-platform/<stage>/；R2 人工验证项打包《人工验证待办清单》。
```

### P4 方案偏差处理（变更控制 · 随时可插入）

```text
【P4 变更控制 · ⟨偏差点⟩】
任务：
1. 冻结偏差点（只记录不修码）；SSOT §0.4 影响面 grep。
2. 按 ADR 格式起草草案入《待拍板队列》（execution_status.md）。
3. 用户确认后：设计升版 + SSOT §0.4 变更控制（版本递增 + INDEX 版本行 + AGENTS 头部同步 + dist 重组装）+ 本文/总控引用同步。
红线：未确认前对应工单挂起，其余继续；禁止就地私改设计/SSOT。
```

### P5 全覆盖终验（设计 → 实施全量审计 · 需求收口执行一次）

```text
【P5 终验 · skill-driven-engagement-platform】
判据（三者同时满足才可宣布，宣布保留人工确认停机点）：
1. 设计 §八 8.1 AC-01..AC-09 全绿并回填证据。
2. 阶段 B–E 出口门（门-T×3 + 门-P3）全绿记录。
3. 全量测试零回归 + CI 四 job 全绿 + SSOT 版本三处一致。
产出：《实施复盘》+ 全量审计记录；列未决项即不得宣布完成。
```

## 三、《方案-实施覆盖矩阵》（预填设计 v0.2.1 全条目 · 阶段 A 起逐步回填）

> 回填纪律：每行含实施工件路径｜验证证据｜状态；状态 ∈ {pending, in_progress, done, N/A（注记决策号）}；每条映射记录所用设计版本号。

### 3.1 阶段 A 条目（设计 §九 A 行 · 5 工单）

| ID | 设计锚 | 摘要 | 实施工件 | 证据 | 状态 |
|---|---|---|---|---|---|
| SDE-A-01 | 设计 §二 2.1/§三 3.1 | SSOT P4 升版与模块落位 | docs/architecture（v7.7） | 1226-M3 PR #216 rebase 65b78bb | done |
| SDE-A-02 | 设计 §四 4.1/4.2/4.3/4.5 | 四契约 schema + 校验器 | ⟨待实施⟩ | — | pending |
| SDE-A-03 | 设计 §五 5.3 | 依赖选型（PDF/7z）与 license 评审 | ⟨待实施⟩ | — | pending |
| SDE-A-04 | 设计 §九 A-04 | V1 边与测试载体登记 | ⟨待实施⟩ | — | pending |
| SDE-A-05 | 设计 §三 3.1 | 实施单（代码落盘） | ⟨待实施⟩ | — | pending |

### 3.2 阶段 B–E 条目（设计 §九 B–E 行 · 待阶段 P1 细化后回填行）

| 阶段 | 工单集 | 状态 |
|---|---|---|
| B skill 契约与编译样板 | B-01..B-05 | pending |
| C 多主机战役与 scope 信封 | C-01..C-05 | pending |
| D 证明与交付 | D-01..D-05 | pending |
| E 调度扩展、经验闭环与基准 | E-01..E-05 | pending |

## 四、技能映射表（调用方式与真实路由表一致）

| 工步 | 技能（matt-pocock-skills references/） | 对应 |
|---|---|---|
| P1-2 歧义清零 | grill-with-docs | 设计逐条核对 |
| P1-3 工单拆解 | to-spec / to-tickets（两次独立加载） | 条目清单 + 三要素 |
| P2-1 实施 | implement-spec 或 implement | 规格驱动 |
| P2-2 测试 | tdd | 红→绿 |
| P3-3 评审 | code-review | 双轴（Standards+Spec） |
| P4-2 改判 | domain-modeling（含 ADR-FORMAT） | 变更控制草案 |
| 故障排查 | diagnosing-bugs | P2 按需 |
| 会话收尾 | handoff | 摘要回写 |

## 五、配套关系与升版联动（SSOT §0.4 协议摘引）

- 三配套（设计 / 本模板 / 总控）随设计升版同事务联动：版本引用互相同步；SSOT 活引用同步走 §0.4（INDEX 版本行 + AGENTS.md 头部 + dist 重组装）。
- 每条映射记录所用设计 release 版本号；季度复核按 `.planning/skills/framework-review` 执行。

## 记录

- 2026-12-25 v1.0（夜跑队列 1226-M4 收口波及）：以归档先例（llm-security-optimization 模板 v1.3）为格式基准实例化；矩阵预填阶段 A 5 工单（SDE-A-01 done 回填）+ B–E 概览行；五块提示词 + 技能映射 + 联动协议全装。
