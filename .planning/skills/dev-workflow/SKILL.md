---
name: dev-workflow
description: redteam-forge 开发流程总入口——续跑、启动阶段、实施工单、阶段验收、偏差处理或终验时使用：按 方案→模板→总控→执行状态 的状态机与自动门推进，产出归档到 .planning 子目录约定位置。
---

# redteam-forge 开发流程技能（dev-workflow）

> 定位：流程编排入口，不是事实源。规格只引用《最终定稿方案-唯一真实事实源.md》章节号；流程引用模板 P1–P5 与总控章节。冲突以方案为准（§0.2），发现方案问题走 P4，禁止就地私改。
> 落点：`.planning/skills/dev-workflow/`（bookkeeping 层，入 git、不入分发面）；不得复制到 `.agents/skills/`（该目录固定 20 个攻击技能，受方案 §6.2 / V2 / G2 / G4 约束）。

## 一、何时用

- 新会话续跑（输入"继续执行总控"或"继续开发"）
- 启动新阶段（P1）、实施工单（P2）、阶段验收（P3）、方案偏差处理（P4）、全覆盖终验（P5）
- 任何 redteam-forge 开发任务：先按本技能定位阶段与产出落点，再动手

## 二、权威输入（只引用，不复述规格）

| 角色 | 路径 | 用途 |
|---|---|---|
| 方案（SSOT） | `.planning/最终定稿方案-唯一真实事实源.md` | 规格/决策/验收/目录命名的唯一出处；只引章节号 |
| 模板 | `.planning/实施对齐与验证提示词模板.md` | P1–P5 提示词块 + §三《方案-实施覆盖矩阵》 |
| 总控 | `.planning/自动化执行总控.md` | 状态机、自动门、自主决策、升级人工、续跑、双机/PR 协议 |
| 进度真源 | `.planning/执行状态.md` | 当前阶段/工单、决策日志、待拍板、人工验证、环境依赖、双机状态、handoff |
| 上下文 | `AGENTS.md` | 核心规则/扩展规则/生成区资产索引（生成区禁手改） |

## 三、核心执行调度模块

> 参数唯一出处：`.planning/skills/dev-workflow/execution_policy.yaml`（schema_version 1）。配置缺失或非法 → 回退串行单 Agent 并保留全部门与人工确认点（fail-closed），原有流程照常运行。

### 3.1 执行循环（每步带完成判据）

1. **定位**：读 `.planning/执行状态.md` 全文 → 校验上次门状态 → 定位当前阶段与 frontier 工单。完成判据：能报出当前阶段、当前工单（或空）、下一个可领工单。
2. **选环节**：按总控 §一 状态机 `A→B→C→D→E→F→P5` 判断当前该跑 P1/P2/P3/P4/P5 哪一块，整块按模板对应块执行（引用模板原文，不凭记忆复述）。完成判据：只选定当前一个环节。
3. **领单**（仅 P2）：`git pull --rebase` 核对"当前工单"字段未被占用 → 共享文件锁登记（总控 §九 9.4）→ 分支 `auto/<阶段>-<工单号>` 自最新 main 拉出。完成判据：分支已建、锁已登记。
4. **实施**（P2）：按工单三要素实施 → 关联 V 项先写 `tests/` 载体（红→绿）→ 门-T 四项自检（总控 §二）。完成判据：门-T 四项全过。
5. **验收与回写**：P3 按模板执行双轴评审（Standards + Spec）与覆盖率核对；矩阵三列回写模板 §三；决策追加执行状态.md 决策日志。完成判据：门-P3 三项全过，或已按 P4 升级。
6. **交付**：工单粒度 commit（信息含方案章节号）→ push → PR → CI 全绿 auto-merge（总控 §九 9.3）；推送轮询 `ssh→gh→git`（总控 §七）。完成判据：PR 已并入 main 且执行状态.md 已回写。
7. **收尾**：按模板 P2-5 调 handoff，摘要写回执行状态.md。完成判据：handoff 摘要落盘。

> 调度挂钩：步骤 2–5 的每个决策点按 3.2 R-01 自动择优；步骤 3–4 存在 ≥2 个可并行工单时按 3.3 R-02 动态分配并发 Agent。原 7 步逻辑与全部门判据不变。

### 3.2 R-01 自主决策闭环（参数：`rule_r01_autonomous_decision`）

- **原则**：对齐行业通用最佳实践（规格驱动、fail-closed、最小工件、可观测性），执行环节由系统按总控 §三 顺序自行择优，不因实施细节停下等人工确认。
- **生效范围**：阶段 A–F 与 P5 的 P1/P2/P3/P5 执行环节；决策类型 = 实施细节、工具/路径选择、工单排序、测试策略、产物落点、失败恢复。P4 仅记录偏差点并起草升版草案，方案级改判不自动拍板。
- **触发条件**（任一满足）：方案未显式规定且存在歧义；存在多条等价路径；门未过需选修复路径；参数缺失需按默认/类比补齐。
- **自动放行判据**（全部满足）：能引用方案章节号或类比条款；可回退；产物可落方案 §7.1 目录树；不构成方案 §0.4 语义变更。否则按总控 §三.6 入《待拍板队列》，不阻塞其余工单。
- **人工豁免（不自动）**：总控 §四 R1/R2/R3、停机点、P5 终验宣布、共享文件冲突（§九 9.4.4）；其余一律自动决策。
- **护栏**：单工单自动决策超 `max_auto_decisions_per_ticket` 转《待拍板队列》；决策追加执行状态.md 决策日志并写执行日志。

### 3.3 R-02 多 Agent 动态并发（参数：`rule_r02_parallel_agents`）

- **生效范围**：仅 P2 阶段内工单；并行单位 = 工单（总控 §九 9.4）。阶段序列 `A→B→C→D→E→F→P5` 保持串行（方案 §9）；共享文件锁工单不并行；各实例独立分支 + 独立 git worktree。
- **触发条件**（全部满足）：可领工单 ≥ `min_ready_tickets`（默认 2）；阻塞边已满足；无共享文件重叠；worktree 可用。
- **并发阈值与动态定容**：`min_agents=1`、`default_agents=2`、`max_agents=3`（对齐总控 §九 9.2 单会话工单上限 ≤3）；按复杂度取 `max_agents_by_complexity`（low=3 / medium=2 / high=1），按 `sizing_formula` 计算实际并发；派发前采样资源负载，CPU > 80% 或可用内存 < 2048MB 时剩余工单排队（FIFO）；负载不可测时取 `default_agents`。
- **质量保障**：每个并发实例独立过门-T；阶段门-P3 不变；代码冲突不自动裁决 → 冻结该工单入《待拍板队列》并升级（总控 §九 9.4.4）；合并仍走总控 §九 9.3。
- **回退**：配置非法、worktree 创建失败或冲突 → 剩余工单转串行，已并行结果不回滚。

### 3.4 执行日志（监控与调优）

- **落点**：`.planning/02-状态/执行日志/execution_log.jsonl`（追加式 JSONL，参数 `defaults.log_path`）。
- **写者**：调度会话单写者（总控 §九 9.4.3）；子 Agent 返回结构化结果，由调度会话统一落日志。
- **必填字段**：`ts`（UTC ISO8601）｜`rule_id`（R-01/R-02）｜`phase`｜`stage`｜`ticket`｜`event`（`auto_decision` / `trigger_check` / `concurrency_planned` / `agent_started` / `agent_finished` / `fallback` / `conflict_escalated`）｜`trigger`｜`candidates`｜`chosen`｜`basis`（方案章节号或总控 §三条目）｜`agents_planned`｜`agents_actual`｜`complexity`｜`load`（cpu_percent/free_memory_mb）｜`outcome`｜`duration_ms`。
- **用途**：复核规则执行效果、调优触发条件与并发阈值（改参数只改 `execution_policy.yaml`，不改本文件流程）。

## 四、红线（违者即停）

- 所有执行经 `glue/run.py`（方案 §4.3）；任何组件/文档不得出现绕过 run.py 直连引擎 CLI 的命令。
- 不私改方案：发现方案错误/缺口/冲突 → 冻结偏差点 → 走 P4 → 方案 §0.4 升版；禁止先改实现后改文档。
- 单一出处纪律（§0.2）：规格只引用章节号，禁止复制定义文本。
- 新文件必须能在方案 §7.1 目录树定位；`AGENTS.md` 生成区禁手改，用 `python scripts/generate_index.py --write` 回填。
- 命名 10 硬规则（§7.3）；YAML 键 snake_case；schema 变更递增 schema_version 并迁移（R9）。
- 门未过不得跳过；属方案缺口走 P4，不自行发明结构。

## 五、产出落点（`.planning/` 子目录约定）

现行核心文件留在 `.planning/` 根级（`ci.yml` 硬编码路径与全库引用，禁止移动）：方案、模板、总控、新会话启动提示词、执行状态、执行机环境预置清单、PyRIT-RTxx字段映射规格、阶段A–E 条目清单与 `阶段X-工单/`。新增产出按下表归档：

| 产出 | 落点 | 说明 |
|---|---|---|
| 本技能 | `.planning/skills/dev-workflow/` | 流程技能本体；升版直接改本文件并在"记录"追加一行 |
| 调度参数 | `.planning/skills/dev-workflow/execution_policy.yaml` | R-01/R-02 生效范围、触发条件、并发阈值唯一出处 |
| 执行日志 | `.planning/02-状态/执行日志/execution_log.jsonl` | 追加式 JSONL；调度会话单写者，供监控与调优 |
| 阶段条目清单与工单集 | `.planning/03-阶段/<阶段>-<名称>/条目清单与工单集.md` | 新阶段（F 起）用此结构；A–E 既有文件保持原位 |
| 工单 | `.planning/03-阶段/<阶段>-<名称>/工单/<NN>-<slug>.md` | 三要素齐全：方案章节号｜生产组件｜完成态判据 |
| 状态/进度 | `.planning/执行状态.md` | 唯一进度真源（现行根级路径不动）；仅总控流程维护，追加式 |
| 专题规格/实测留档 | `.planning/04-专题/` | 新的字段映射规格、spike 结论、实测记录 |
| 新增规格/编排文档 | `.planning/01-规格与编排/` | 预留；现行三件套暂留根级 |
| 归档/废弃 | `.planning/99-归档/` | 只读留存，不维护 |

- 不得在 `.planning/` 之外的方案外路径建文件；不得把流程类技能放入 `.agents/skills/`。
- 共享文件（`AGENTS.md`、`config/engines.yaml`、`glue/intent_to_cli.yaml`、`rules/framework-mapping.yaml`、`config/constraints.txt`）改动前先登记占用（总控 §九 9.4）。

## 六、技能链（模板 §四，原文优先、一次一份）

- P1：grill-with-docs → to-spec → to-tickets
- P2：implement-spec 或 implement → tdd → handoff
- P3：code-review（Standards + Spec 双轴）
- P4：domain-modeling（含 ADR-FORMAT）
- P5：codebase-design → retro
- 实施故障按需：diagnosing-bugs

## 记录

- 2026-12-19 v1.0 创建：技能落点 `.planning/skills/dev-workflow/`；建立 `.planning/` 新产出子目录骨架（01-规格与编排 / 02-状态 / 03-阶段 / 04-专题 / 99-归档），现行文件与 ci.yml/引用保持不动。
- 2026-12-19 v1.1：核心执行调度模块新增 R-01 自主决策闭环 + R-02 多 Agent 动态并发；参数落 `execution_policy.yaml`，执行日志落 `.planning/02-状态/执行日志/execution_log.jsonl`；原有执行循环与门判据不变。
