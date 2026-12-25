---
name: dev-workflow
version: "1.8"
description: redteam-forge 开发流程总入口——续跑（继续执行 LLM 安全优化总控/继续开发）、启动阶段、领单实施、阶段验收、偏差处理或终验时使用：按 SSOT→模板→总控→执行状态 的状态机与自动门推进（含架构文档联动门），产出归档到 .planning 子目录约定位置（含多需求 slug 归属）。
---

# redteam-forge 开发流程技能（dev-workflow）

> 定位：流程编排入口，不是事实源。规格只引用架构 SSOT（`docs/architecture/INDEX.md`，§ 号冻结于 chapters/）章节号；流程引用需求级模板 P1–P5 与需求级总控章节。冲突以 SSOT 为准（§0.2），发现方案问题走 P4，禁止就地私改。
> 落点：`.planning/skills/dev-workflow/`（bookkeeping 层，入 git、不入分发面）；不得复制到 `.agents/skills/`（该目录固定 20 个攻击技能，受方案 §6.2 / V2 / G2 / G4 约束）。调用：经需求总控 §〇 续跑入口（原新会话启动提示词已并入）的"流程技能"指针进入，或显式输入"按 dev-workflow 执行" / "继续执行 LLM 安全优化总控"。

## 一、何时用

- 新会话续跑（"继续执行 LLM 安全优化总控" / "继续开发"）
- 启动新阶段（P1）、实施工单（P2）、阶段验收（P3）、方案偏差处理（P4）、全覆盖终验（P5）；任何 redteam-forge 开发任务先按本技能定位阶段与产出落点，再动手

## 二、权威输入（只引用，不复述规格）

| 角色 | 路径 | 用途 |
|---|---|---|
| 架构 SSOT | `docs/architecture/INDEX.md`（§ 号冻结，正文 = chapters/） | 规格/决策/验收/目录命名的唯一出处；只引章节号 |
| 模板（需求级） | `requirements/<active_requirement_slug>/implementation_alignment_prompt_template.md`（slug 由 `.planning/execution_status.md` 头部字段决定，路径相对 `.planning/`） | P1–P5 提示词块 + §三《方案-实施覆盖矩阵》 |
| 总控（需求级） | `requirements/<active_requirement_slug>/automated_execution_master_control.md`（同上；无活跃 slug 时本行悬置，历史需求归档后技能零断链） | 状态机、自动门、自主决策、升级人工、续跑、双机/PR 协议（§九 自包含） |
| 进度真源 | `.planning/execution_status.md` | 当前阶段/工单、决策日志、待拍板、人工验证、环境依赖、双机状态、handoff |
| 上下文 | `AGENTS.md` | 核心规则/扩展规则/生成区资产索引（生成区禁手改） |

## 三、核心执行调度模块

> 参数唯一出处：`execution_policy.yaml`（schema_version 以文件头为准；键语义见 `references/policy-schema.md`）。日志字段/事件以该文件 `defaults.log_fields` 与各规则 `logging.events` 为准（见 `references/execution-log-schema.md`）。配置缺失或非法 → 按 `defaults.fail_closed_fallback` 回退串行单 Agent 并保留全部门与人工确认点（fail-closed），原有流程照常运行。调度挂钩：步骤 2–5 的每个决策点按 3.2 R-01 自动择优；步骤 3–4 存在可并行工单时按 3.3 R-02 动态分配并发 Agent；原 7 步逻辑与全部门判据不变。双层分工（工作方式约定，不新增规则/参数）：外层主控会话只保留指针与摘要（工单号、路径、commit、门结论），负责定位/调度/验收/单写者落盘；读代码、实施、评审、调研等重活派内层子代理（每次全新 context，只拿工单+指针，返回结构化结果）；子代理不直接写 execution_status.md / execution_log.jsonl。完成声明纪律：宣布完成/阶段 done 必须附三件套——① 判据逐条勾稽（判据→证据/命令输出/文件行号）；② 未测/未覆盖/风险清单（为空也显式写「无」+理由）；③ 独立复核（另一子代理或用户），禁止无证据自评宣布完成；P5 终验须从 SSOT 重新推导核对覆盖矩阵完整性。

### 3.1 执行循环（每步带完成判据）

1. **定位**：读 `.planning/execution_status.md` 全文 → 校验上次门状态 → 读 `.planning/execution_log.jsonl` 末尾 → 定位当前阶段与 frontier 工单。完成判据：能报出当前阶段、当前工单（或空）、下一个可领工单。
2. **选环节**：按总控 §一 状态机 `A→B→C→D→E→F→P5` 判断当前该跑 P1/P2/P3/P4/P5 哪一块，整块按模板对应块执行（引用模板原文，不凭记忆复述）。完成判据：只选定当前一个环节。
3. **领单**（仅 P2）：`git pull --rebase` 核对"当前工单"字段未被占用 → 共享文件锁登记 → 分支 `auto/<阶段>-<工单号>` 自最新 main 拉出（总控 §九 9.4）。完成判据：分支已建、锁已登记。
4. **实施**（P2）：按工单三要素实施 → 关联 V 项先写 `tests/` 载体（红→绿）→ 门-T 判据按总控 §二，机械面以 CI 四 job 为准（不逐工单本地重跑全量）；扩展类工单（新 skill/引擎/载荷/映射）按 AGENTS.md 扩展规则 + SSOT §3.2/§3.4/§3.6/§7.3，跨面走 P4。完成判据：门-T 全过（机械面 CI 四 job 绿）。
5. **验收与回写**：P3 按模板执行双轴评审（Standards + Spec）与覆盖率核对；矩阵三列回写模板 §三；门-P3 判据按总控 §二 + 真实证据包审计（仅真实 run，CI 已覆盖 fixture 机制面）；决策追加execution_status.md 决策日志。完成判据：门-P3 全过（含真实证据包审计），或已按 P4 升级。
6. **交付**：工单粒度 commit（信息含方案章节号）→ push → PR → CI 四 job 全绿 auto-merge（总控 §九 9.3）；推送轮询 `ssh→gh→git`（总控 §七）。完成判据：PR 已并入 main 且execution_status.md 已回写。
7. **收尾**：按模板 P2-5 调 handoff → 摘要写回execution_status.md → 追加execution_log.jsonl（按 `execution_policy.yaml` 字段）；P5 终验闭环后提示执行 `scripts/cleanup_planning_archive.py --archive <slug>` 归档闭环需求（七步护栏由该脚本承载）。完成判据：handoff 摘要与日志行落盘。

### 3.2 R-01 自主决策闭环（参数：`rule_r01_autonomous_decision`）

- **原则**：对齐行业通用最佳实践（规格驱动、fail-closed、最小工件、可观测性），执行环节由系统按总控 §三 顺序自行择优，不因实施细节停下等人工确认。
- **生效范围**：`scope.phases` / `scope.stages` 覆盖的执行环节；决策类型 = `scope.decision_types`。P4 仅记录偏差点并起草升版草案，方案级改判不自动拍板。
- **触发条件**（任一满足）：`trigger` 中任一项为 true（方案未显式规定且存在歧义；多条等价路径；门未过需选修复路径；参数缺失需补齐）。
- **自动放行判据**（全部满足）：`auto_pass_conditions` 四项全真（能引用方案章节号或类比条款；可回退；产物可落方案 §7.1 目录树；不构成方案 §0.4 语义变更）。否则按总控 §三 第 6 条入《待拍板队列》，不阻塞其余工单。
- **人工豁免（不自动）**：`escalation_exceptions`（总控 §四 R1/R2/R3、停机点、P5 终验宣布、共享文件冲突 §九 9.4.4）；其余一律自动决策。
- **护栏**：单工单自动决策超 `max_auto_decisions_per_ticket` 按 `on_limit_reached` 转《待拍板队列》；决策追加execution_status.md 决策日志并写执行日志。
- **完成判据**：每个决策点产出 1 条 `auto_decision` 日志（`basis` 非空）；触发豁免项时产出 1 条 `escalation` 日志并写入对应清单（待拍板队列 / R1–R3）。

### 3.3 R-02 多 Agent 动态并发（参数：`rule_r02_parallel_agents`）

- **生效范围**：`scope.phases`（仅 P2）内工单，并行单位 = `scope.unit`；阶段序列保持串行（方案 §9）；共享文件锁工单不并行；各实例独立分支 + 独立 git worktree。
- **触发条件**（全部满足）：`trigger` 各项满足（可领工单 ≥ `min_ready_tickets`；阻塞边已满足；无共享文件重叠；worktree 可用）。
- **并发阈值与动态定容**：上下限与默认值 = `concurrency.min_agents` / `default_agents` / `max_agents`（上限对齐总控 §九 9.2 单会话工单上限）；复杂度上限 = `concurrency.max_agents_by_complexity`（判据见 `complexity_criteria`）；按 `concurrency.sizing_formula` 计算实际并发；派发前按 `load_guard` 采样资源负载，超限工单按 `queue_policy` 排队（`on_load_exceeded`），负载不可测按 `on_unmeasurable`。
- **质量保障**：每个并发实例独立过门-T；阶段门-P3 不变；代码冲突按 `quality_gates.conflict_policy` 冻结该工单入《待拍板队列》并升级（总控 §九 9.4.4）；合并仍走总控 §九 9.3。
- **回退**：`fallback` 各项（配置非法 / worktree 创建失败 / 冲突）→ 剩余工单转串行，已并行结果不回滚。
- **完成判据**：每次调度产出 `trigger_check` + `concurrency_planned` 日志；每个实例产出 `agent_started`/`agent_finished` 且独立过门-T；回退/冲突产出对应事件。

### 3.4 执行日志（监控与调优）

- **落点/格式/写者**：`defaults.log_path`（`defaults.log_format` 追加式）、`defaults.single_writer` 单写者（总控 §九 9.4.3）；子 Agent 返回结构化结果，由调度会话统一落日志。
- **字段与事件**：必填字段 = `defaults.log_fields`；事件 = R-01 `logging.events` + R-02 `logging.events`（定义见 `references/execution-log-schema.md`）。
- **用途**：复核规则执行效果、调优触发条件与并发阈值（改参数只改 `execution_policy.yaml`，不改本文件流程）。
- **完成判据**：每条规则事件均有日志行且 `log_fields` 全部非空（可空字段显式 null）；日志只追加不改写。

### 3.5 文档联动门（R-03 · 参数：`rule_r03_doc_linkage_gate`）

- **触发与动作**：变更集（git diff）命中 `docs/architecture/INDEX.md` 或 `docs/architecture/chapters/` 任一文件 → 按 `references/linkage-map.md` 逐行比对 → 产出《联动更新清单》（受影响章节 → 需更新条目 + 草稿补丁）；技能只产出清单与草稿，不落盘写入。完成判据：清单覆盖 linkage-map 命中行且草稿仅限受影响条目。
- **人工门与校验**：清单与草稿经用户「确认」后方可写入（未确认按 `on_unconfirmed` 留档待拍板，禁全自动改写）；写入后跑 `validate_skill.py` + `scripts/lint_arch_refs.py` 双绿。完成判据：双脚本退出码 0。

## 四、红线（违者即停）

- 所有执行经 `glue/run.py`（方案 §4.3）；任何组件/文档不得出现绕过 run.py 直连引擎 CLI 的命令。
- 不私改方案：发现方案错误/缺口/冲突 → 冻结偏差点 → 走 P4 → 方案 §0.4 升版；禁止先改实现后改文档。
- 单一出处纪律（§0.2）：规格只引用章节号，禁止复制定义文本。
- 新文件必须能在方案 §7.1 目录树定位；`AGENTS.md` 生成区禁手改，用 `python scripts/generate_index.py --write` 回填。
- 命名 10 硬规则（§7.3）；YAML 键 snake_case；schema 变更递增 schema_version 并迁移（R9）。
- 门未过不得跳过；属方案缺口走 P4，不自行发明结构。

## 五、产出落点（`.planning/` 子目录约定）

根级数据文件（`execution_status.md` 唯一进度真源、`execution_log.jsonl` 追加式事件链）不迁移；方案/模板/总控已迁 `requirements/llm-security-optimization/`；新会话入口与执行机预置清单全文并入总控 §〇 / §九 9.7（原独立文件已删除）；架构 SSOT = docs/architecture。新增产出按下表归档：

| 产出 | 落点 | 说明 |
|---|---|---|
| 本技能与内部资产 | `.planning/skills/dev-workflow/` | 技能本体、`execution_policy.yaml`、`references/`、`scripts/validate_skill.py` |
| 执行日志 | `.planning/execution_log.jsonl` | 追加式 JSONL；调度会话单写者，供监控与调优 |
| 对齐交付物 | `.planning/archive/topics/dev-workflow-alignment/` | 设计/实施/验证/闭环四件套，只读 |
| 阶段工单集 / 工单 | `.planning/stages/<需求 slug>/<stage>/` | 条目清单 + 工单集（三要素齐全：方案章节号｜生产组件｜完成态判据） |
| 状态/进度 | `.planning/execution_status.md` | 唯一进度真源（现行根级路径不动）；仅总控流程维护，追加式 |
| 活体专题/规格 | `.planning/requirements/<需求 slug>/` | 自包含；闭环后移 `archive/topics/<需求 slug>/` |
| 门禁记录 | `.planning/stages/<需求 slug>/<stage>/` | 门禁记录（总控 §二 模板）+ 命令证据 |
| 归档/废弃 | `.planning/archive/topics/<需求 slug>/` | 只读留存，不维护 |

- **多需求归属**：一仓库一套四层骨架（`requirements/`、`stages/`、`archive/` + 根级 `execution_status.md`/`execution_log.jsonl`，另 `skills/`、`spike/`），不为每个需求复制全套目录；规格与活体专题落 `requirements/<需求 slug>/`，阶段产物与门禁记录落 `stages/<需求 slug>/<stage>/`，闭环后移 `archive/topics/<需求 slug>/`；状态与日志根级共写，用 `stage`/`ticket`/`trigger` 过滤，不按需求拆分。顶层目录仅限 `requirements/`、`stages/`、`archive/`、`skills/`、`spike/`（既有遗留目录除外）。**需求 slug 命名**：小写英文/数字/连字符或中文主题名，禁空格与特殊字符，同需求全库唯一；中文标题写在文档内。
- **归属与去重**：产物只落一处；跨需求共享的规格/专题放顶层公共目录并在文档头标注适用需求；归属无法判定时放顶层公共目录，不复制；完全独立的新项目各自仓库各自 `.planning/`。**状态与日志**：`execution_status.md` 仍为根级全局进度真源；`execution_log.jsonl` 全需求共写同一追加文件，用 `stage`/`ticket`/`trigger` 字段过滤，不按需求拆分。
- 不得在 `.planning/` 之外的方案外路径建文件；不得把流程类技能放入 `.agents/skills/`；顶层目录仅限 `requirements/`、`stages/`、`archive/`、`skills/`、`documents/`、`spike/`（文档层 = 必清全文 `.planning/documents/repo-sync-clean.md`，仓库运维入口，与本技能不重叠）；共享文件（`AGENTS.md`、`config/engines.yaml`、`glue/intent_to_cli.yaml`、`rules/framework-mapping.yaml`、`config/constraints.txt`）改动前先登记占用（总控 §九 9.4）。

## 六、技能链（模板 §四，原文优先、一次一份）

- P1：grill-with-docs → to-spec → to-tickets
- P2：implement-spec 或 implement → tdd → handoff
- P3：code-review（Standards + Spec 双轴）
- P4：domain-modeling（含 ADR-FORMAT）
- P5：codebase-design → retro
- 实施故障按需：diagnosing-bugs；治理维护：framework-review（季度/映射变更）；本技能为唯一流程编排入口

## 七、参考与验证脚本

- 参数参考：`references/policy-schema.md`；日志 schema：`references/execution-log-schema.md`（字段/事件/指标）；联动映射：`references/linkage-map.md`（R-03 门数据源）
- 自动验证：`.venvs/pyrit/Scripts/python.exe .planning/skills/dev-workflow/scripts/validate_skill.py`（退出码 0 为通过）
## 记录
- 2026-12-19 v1.0 创建：技能落点 `.planning/skills/dev-workflow/`；建立 `.planning/` 新产出子目录骨架（01-specs-orchestration / 02-state / 03-stages / 04-topics / 99-归档），现行文件与 ci.yml/引用保持不动。｜v1.1：核心执行调度模块新增 R-01 自主决策闭环 + R-02 多 Agent 动态并发；参数落 `execution_policy.yaml`，执行日志落 `.planning/02-state/execution-log/execution_log.jsonl`；原有执行循环与门判据不变。
- 2026-12-19 v1.2：最佳实践对齐（交付物见 `.planning/04-topics/dev-workflow-alignment/`）——参数/日志字段单一出处（YAML schema_version 2）、新增 references 与验证脚本、规则补完成判据、补调用方式与 version 元数据；原 7 步循环/门判据/红线/落点/技能链全部保留。
- 2026-12-19 v1.3：§五 增补多需求子目录命名与归属规则（一仓库一套顶层、`<需求 slug>` 子目录、归属去重、状态/日志共写）；验证脚本增 S-09 断言。
- 2026-12-19 v1.4（ARCH-SSOT-001 P3）：权威输入迁移（方案 → `docs/architecture/INDEX.md` SSOT v7.0，§ 号冻结；模板/总控 → 需求级 v1.1/v1.2）；§三 增 3.5 文档联动门（R-03 半自动：`references/linkage-map.md` + `execution_policy.yaml` schema v3，人工确认后写入）；§五 根级清单同步归档事实；续跑指令改"继续执行 LLM 安全优化总控"。
- 2026-12-20 v1.5（.planning 四层结构收编）：§五 落点表与多需求规则改四层骨架（requirements / stages / archive / 根级数据文件）；入口指针改指需求总控 §〇 与 §九 9.7（两独立文件已并入并删除）；权威输入路径迁 `requirements/llm-security-optimization/`；行数仍 ≤120。
- 2026-12-20 v1.6（治理技能去重与接线 · 决策 60）：删除 5 个重复薄壳技能（门禁/资产接入/证据审计/P4 变更/状态维护薄壳）；§三.1 七步内联吸收被删职责（门-T 机械面 CI 四 job、扩展类工单按 AGENTS.md 扩展规则 + SSOT §3.2/§3.4/§3.6/§7.3、门-P3 含真实证据包审计）；§五 门禁记录改引总控 §二 模板；§六 补治理维护 framework-review + 唯一编排入口；治理技能仅剩 dev-workflow + framework-review；行数仍 ≤120。
- 2026-12-20 v1.7（双层分工 + 完成声明纪律 · 工作方式约定）：§三 增补外层主控/内层子代理分工与完成声明三件套（判据勾稽/未测清单/独立复核 + P5 矩阵完整性复核）；不新增规则 ID 与参数，门判据/schema/断言不变，SKILL.md 仍 120 行。｜v1.8（2026-12-25 T7 挂载 · PDL-N6）：§三.1 步骤 7 追加 P5 闭环后 `--archive` 归档提示（挂载点 P1 §5.4）；零规则/参数/断言变化，行数仍 ≤120。
