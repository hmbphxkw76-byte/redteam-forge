---
name: assurance-methodology
version: "1.2"
description: 工程保障链方法论引擎——以可复核性（「我们没有做错」）保障进攻有效性（「我们能打赢」），攻击成功率为第一原则。纵轴 M0–M7（保障链环节一次性深评与改造）+ 横轴 P1–P7（生命周期常态化兑换链）共用唯一六相微迭代引擎（分析→解决→反馈→再分析→通过→下一阶段），状态落盘 state/ 支持跨会话续接。唤醒词 = `必保`；调用 = `必保` 或显式点名。
---

# 工程保障链方法论引擎（assurance-methodology v1.0）

> 定位：流程封装入口，不是事实源。目标模型（可复核性 → 进攻有效性兑换链）与两条核心需求（攻击成功率第一原则 / AI red team offenders 最佳实践）经用户 2026-12-29 会话确认定稿（对话图谱 v1→v3 演进）；执行序裁定 P1 先行。
> 落点：`.planning/skills/assurance-methodology/`（bookkeeping 层，入 git、不入分发面）；禁复制到 `.agents/skills/`。唤醒词 = `必保`（白名单七词，用户 2026-12-29 裁定扩展；入口全文 = `docs/agents/prompts/wake-words/assurance-methodology.md`）；调用 = `必保` 或显式点名「按 assurance-methodology 执行 <链/环名> <相名>」。

## 何时用

- 按工程保障链对项目做逐环节评估与强化（纵轴 M0–M7 严格串行）
- 运转任一条常态化兑换链（横轴 P1–P7，每阶段内嵌六相环）
- 跨会话续接任一链/环的执行现场（读 `state/` 恢复）
- 用户点名执行任一链/环的任一相

## 权威输入（只引用，不复述）

| 角色 | 路径 | 用途 |
|---|---|---|
| 决策自主权 / 分层判据 | `AGENTS.md`「Decision Autonomy」；chapters/00 §0.4 | 第一原则与判据规范出处（薄指针） |
| 本地优先 | `AGENTS.md` 本地优先条款；`.planning/governance/skill-combination-contract.md` | 解决相执行体选择边界（外部仅增强） |
| 技能族登记 | `.planning/README.md` §7 | 本技能登记与三源版本一致（F-09b/c 同口径） |
| 唤醒词面 | `docs/agents/prompts/wake-words/` | 白名单封闭边界（本技能零占用） |
| 项目进度事实 | `.planning/execution_status.md` | 评估输入（只读，禁写——单写者纪律） |
| 本地技能 | `.planning/skills/`（必优/必开/必核/必清/白班/夜验） | 解决相执行体 |

## 核心原则

1. **第一原则唯一**：进攻有效性（ASR）是真实目标且首要目标；可复核性是保障手段。每个环节必须回答「这如何提高打赢把握」。
2. **兑换链模型**：每条方法论 = 一条「可复核性 → 进攻有效性」兑换链；信心来源 = 多条兑换链交叉覆盖、单链可独立验证运转。
3. **零债务移交**：任何环节不得带着未关闭问题进入下一环节；每阶段小步收敛，防积重难返。
4. **本地优先**：解决相一律优先本地技能；外部技能（pstack 编排 / matt-pocock 工序 / 宿主技能）只作增强，不得替代本地治理链。
5. **两轴同构**：纵轴与横轴使用同一六相引擎（用户 2026-12-29 裁定）；换阶段只换实例参数（技能组合 / 解决执行体 / 门禁判据），引擎本身不变。

## 六相微迭代环（唯一引擎）

| 相 | 动作 | 完成判据 |
|---|---|---|
| 1 分析 | 该阶段技能组合评估 | 分级问题清单产出（只读面） |
| 2 解决 | 本地优先执行修复并验证 | 必优（改进闭环）/ 必开（工作流实施）/ 必核（SSOT·架构项）择一主导；外部工序仅增强内嵌；触发红线事项即 AskUserQuestion 拍板 |
| 3 反馈 | 措施落地 + 机械指标刷新 | 全量套件 `scripts/run_full_suite.py`（单发禁并行）/ 覆盖矩阵 / CI / 证据索引刷新 |
| 4 再分析 | 同阶段同技能组合复评 | 对象 = 刚对齐后的最新项目状态（禁用陈旧状态） |
| 5 通过 | 门禁三重判据 | ① 解决验证对齐 ② 同环复评无新问题 ③ 注册表门禁判据全过 |
| 6 下一阶段 | 零债务移交 | `state/` 追加事件，进入下一阶段 |

- 递归：第 4 相发现新问题 → 回第 2 相循环，直至通过；无「带病进环」出口。
- 不收敛升级：同一问题连续 3 轮未解决 → 升级红线事项 AskUserQuestion 拍板留痕（v3 定稿条款）。

> **纠错回写薄指针（8.4 节）**：执行后交接物验真与错误结论回写按 `arch-ssot-governance/references/unified-format.md` 8.4 节 + `ops-improvement-loop` 决策表／五级分级；本技能既有判据／门／流水线零改动（热路径豁免 · ASR 影响: 需评估 · 证据完整性: 正向）。
> **确证行薄指针（8.5 节）**：完成声明／反思／纠正／核实须按 `arch-ssot-governance/references/unified-format.md` 8.5 节落 CERT 确证行（V|X|P 三态 + 证据指针 + 独立复核），禁裸声明与虚假反思／虚假纠正／虚假报告；本技能既有判据／门／流水线零改动（热路径豁免 · ASR 影响: 需评估 · 证据完整性: 正向）。


## 纵轴注册表 M0–M7（一次性深评与改造 · 严格串行）

| 环 | 焦点 | 评估技能组合 | 解决执行体 | 门禁 |
|---|---|---|---|---|
| M0 前置锚定 | 装配审计 + ASR 判据锚定 | setup-pstack 实测 + ask-matt + 本地技能盘点；grilling + domain-modeling（pstack interrogate reviewers / judgment and prose，预算 large） | 必开（装配矩阵落 `.planning/`） | G0 判据集经用户确认 |
| M1 真实链路实证 | ASR 声明 run 级证据 + 度量对齐 offender 外部基线 | swarm + interrogate reviewers；research + code-review + diagnosing-bugs + verify-this + 夜验 | 必优（证据/度量补强） | G1 ASR 声明 100% run 级可溯 |
| M2 对抗破窗 | 对体系自身治理面破窗（run.py 绕行 / scope 伪造 / 计分博弈 / 预算逃逸） | pstack arena（runners + cross-judge）+ grilling + prototype + 自有攻击技能 dogfooding（prompt-injection / llm-jailbreaking / agentic-attack / mcp-attack） | 必核（治理加固）+ 必优 | G2 破窗 100% 留痕、高危清零；实弹须单独授权 |
| M3 决策留痕 | 决策 58–143 锚定 ASR 审计 | interrogate reviewers + judgment and prose；domain-modeling + grill-with-docs* + docs-canvas | 必核（补 ADR/效果论证） | G3 ASR 关键决策 100% 带效果论证字段 |
| M4 形式化背书 | 矩阵/κ/ATLAS/ADR 兑换检验 | arena 对攻验证；improve-codebase-architecture* + codebase-design + research | 必核（形式化改造） | G4 每个形式化资产可指认其背书的攻击能力 |
| M5 CI 兜底 | 进攻能力回归 gate 审计 | hillclimb + swarm；tdd + code-review + setup-pre-commit + git-guardrails；fix-ci / loop-on-ci / run-smoke-tests / check-compiler-errors | 必开（gate 实施，tdd 红绿） | G5 新 gate 红→绿入 CI、全量绿 |
| M6 复盘 | 复盘闭环回 ASR 审计 | hillclimb + judgment and prose；retro* + handoff + writing-for-agents；weekly-review / run-learning-retrospective / workflow-from-chats / create-learning-path | 必优（闭环落地） | G6 复盘结论 100% 有链上落点 |
| M7 编织收口 | 纵轴产出固化为横轴机制 | swarm + arena 链间交叉验证；to-tickets* + wayfinder* + pr | 必核 + 必清 | G7 每链单源文档 + 机械校验 + 季度复核入口 |

（\* = matt-pocock 仅点名类技能，执行前集中请示用户点名；其余为可自动调用或宿主技能。）

## 横轴注册表 P1–P7（常态化兑换链 · 每阶段内嵌六相环）

| 链 | 主轴 | 技能组合 | 兑换判据（= 通过判据） | 接口 |
|---|---|---|---|---|
| P1 攻击效果（ASR 主轴 · 第一原则主载体） | 目标选择/scope → 攻击面测绘 → 技能装配 → 实弹波次 → 判分裁决 → 爬坡迭代 | pstack〔hillclimb 爬坡主编排 + arena 技能对攻 + swarm 波次并行〕+ prototype + research + diagnosing-bugs + 本地 20 攻击技能 + 白班/夜验 | 每波 ASR 入基线；竞技胜者入装配矩阵；失败样本 100% 归因 | 供证 M1、供手法 M2、消费 M6 |
| P2 对抗鲁棒 | 假设枚举 → 破窗 → 影响评级 → 加固 → 回归 → 破窗登记簿滚动 | arena 持续对攻 + interrogate reviewers；grilling + prototype + code-review；本地攻击技能打治理面 | 假设清单滚动；高危破窗 0 挂账；每季全谱系一轮 | 入 M4/M5，消费 M3 |
| P3 证据可信 | 采集 → exchange↔runs 对账 → 隔离附证 → κ 式复核 → 归档索引 | swarm 并行对账 + cross-judge；diagnosing-bugs + code-review + verify-this；必清 + generate_index | 对账差异 = 0；关键声明机械复判一致率 100% | 支撑 M1/M4 |
| P4 决策治理 | 提案 → 拷问 → 红线拍板 → append-only 留痕 → 复议 → 季度回看 | interrogate reviewers + judgment and prose；grilling + grill-with-docs* + to-questionnaire*；必核 | 新决策 100% 带 ASR 论证字段；不可决事项转问卷不阻塞 | 消费 M2/P2，供 M4 |
| P5 度量计量 | 口径定义 → 采样设计 → 检验方法（池化/非劣/z_NI）→ κ 复核 → 基线版本化 | cross-judge + hillclimb；research + prototype + domain-modeling；κ 复核载体 | 口径变更全版本化；季度 κ 复核一致率达标 | 供 M1/P1 度量服务 |
| P6 能力扩展 | 新攻击面识别 → 命名 10 硬规则 → 配置+映射 → 实证 → 收录索引 | feature/refactoring + interrogate reviewers；to-spec* + tdd + codebase-design；check_wake_words/lint_arch_refs + 必开；落位动作按编排契约语义路由 skill-onboarding（命名预检 / 三件登记 / 索引回填） | 新资产 100% 带实证与 ASR 边际论证 | 入 M4/M5 |
| P7 学习进化 | 复盘 → 提炼 → 入库 → 传播 → 应用验证 | judgment and prose + swarm；retro* + workflow-from-chats + teach* + writing-for-agents；weekly-review 系 + 必优 | 每条经验有应用验证记录 | 消费 M6，供 P1 战术输入 |

解决执行体原则（横轴通用）：按问题类型在 必优/必开/必核（清理类加 必清）中择一主导；复评 = 该链该阶段原技能组合；通过 = 该链兑换判据。

## 执行序（用户裁定 2026-12-29）

**P1 先行** → M0（判据锚定，回填校准 P1 兑换判据）→ M1 → M2 → M3 → M4 → M5 → M6 → M7 → P2–P7 转常态化运转（M7 收口时固化）。

- P1 先行注记：P1 首轮「分析」相产出的问题清单，在 M0 判据集确认后回填对齐；两轴引擎同构不变。

## 状态与数据完整性

- 状态 = `state/<CHAIN>.jsonl` append-only 事件流（每链一文件，降低并发写冲突）；事件 schema `{ts, chain, event, phase, cycle, note}`；当前 phase = 末行事件。
- phase 枚举：pending / analyzing / solving / feedback / reanalyzing / passing / done / escalated。
- 并发隔离：本目录自包含；禁写共享文件（`execution_status.md` / `AGENTS.md` / `docs/**` / 策略 JSON / 根契约）。
- 净化：不存凭据、不存原始 run 数据（只引用路径）；对齐「凭据不入库」铁律。
- 收口：每轮通过后追加事件 + bookkeeping 分支 PR 收口（rebase merge 纪律；合并前查 checks 存在 + main==PR base）。

## 红线（违者即停）

- 所有实弹执行经 `glue/run.py`（禁绕行直连引擎 CLI）；本技能零运行时触达（不改 glue/config/engines/CI 结构逻辑）。
- 红线事项（ADR 阈值 / SSOT 升版 / V1 边集 / 编排语义 / scope / 预算 / 证据规则）一律 AskUserQuestion 拍板留痕。
- 实弹攻击无单独授权不执行（M2/P2 破窗先方案化）。
- matt-pocock 点名类技能（24 套）执行前集中请示用户点名。
- 文档面后置验证统一走 arch-ssot-governance 三命令（D-3 单一验证通道）；本技能自身禁直触 `docs/**`。

## 自动验证

- `.venvs/pyrit/Scripts/python.exe .planning/skills/assurance-methodology/scripts/validate_skill.py`（退出码 0 = 通过）。
- 断言面：结构（frontmatter name=目录名、版本、必备节）；三源登记一致（README §7.1 行 + 版本一致 / linkage-map §二 登记，F-09b/c 同口径）；state/*.jsonl 末行 phase 枚举；唤醒词入口联动（`docs/agents/prompts/wake-words/assurance-methodology.md` · wake_word=必保 · skill_source/版本一致）；零绕行命令 token；零 `.agents/` 复制。

## 记录

- 2026-12-29 v1.0 创建：对话图谱 v1→v3 演进，v3 经用户确认定稿；执行序裁定 P1 先行；两轴同构确认。防通胀门槛对照 `.planning/README.md` §7.2：不在否决清单；判据无既有内嵌承载（全新方法论，无既有流程承载 M0–M7/P1–P7 引擎）；触发频率 × 杠杆高（逐环节循环 + P1 先行即启）——通过建技能门槛（用户 2026-12-29 明示「形成可复用技能」授权）。同批登记：README §7.1（含分域索引行）、linkage-map §二（F-09b/c 三源对齐）。
- 2026-12-29 边界盯防登记（用户确认补登；不改变目录结构与三源登记）：
  - **盯防① 引擎嵌套关系（assurance-methodology × ops-improvement-loop）**：六相环与七相 P0–P6 是嵌套调用而非并列重复——第 2「解决」相即把问题路由进 必优（P0–P6）的调用点。**盯防条件**：若实战中六相环被证明与 P0–P6 语义同构，须走变更控制（chapters/00 §0.4）将六相环归并为 P0–P6 的实例，禁两套环各自独立演化。
  - **盯防② 季度动作归并观察（保障线 × framework-review）**：M7 门禁 G7 季度复核入口与 P2/P5「每季」判据，功能上靠近 framework-review 的季度节律。**盯防条件**：保障线常态化后季度动作高频重叠时，评估将 framework-review 收编为保障线季复实例（现保留——framework-review 触发面独立、保留成本低，不动）。
- 2026-12-29 v1.1（P6 落位路由补正 · 用户确认）：横轴 P6 技能组合补「落位动作按编排契约语义路由 skill-onboarding（命名预检 / 三件登记 / 索引回填）」——依据 = 编排契约 `skill-combination-contract.md` 扩展行把落位检查单挂载于扩展类工单，assurance-methodology P6 落位动作与之同一语义面；版本三源同步 README §7.1 → v1.1（linkage-map §二 行保持 v1.0 创建口径不动，append-only 纪律）；既有行语义不变。
- 2026-12-29 v1.2（唤醒词 `必保` 接入 · 用户裁定白名单 6→7 扩展，修订 2026-12-27 六词封闭裁定）：新增入口全文 `docs/agents/prompts/wake-words/assurance-methodology.md`（四节触发契约 · 薄指针不复制正文）；同步面 = 协议副本白名单枚举行 + AGENTS.md 逐词在位（EN/CN 入口节 + 协议内核例外行）+ README §7.1 唤醒词列 + `scripts/check_wake_words.py` 期望技能集（5→6）+ generate_index 索引回填（docs 计数）+ validate_skill.py 唤醒词联动断言；版本三源同步 v1.2。
- 2027-01-02（纠错回写闭环 · L2 轻量 · 用户拍板四项推荐值）：接入 unified-format 8.4 节执行后纠错回写与交接物验真薄指针，全体技能生效；既有判据／门／流水线零改动（热路径豁免），未 bump 版本。
- 2027-01-02（确证行与反虚假闭环 · L2 轻量 · 用户拍板三项推荐值）：接入 unified-format 8.5 节确证行（CERT 三态）与反虚假三禁薄指针，全体技能生效；既有判据／门／流水线零改动（热路径豁免），未 bump 版本。
