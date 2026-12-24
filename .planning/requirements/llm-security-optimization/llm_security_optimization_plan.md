# 最终 LLM 安全优化方案（高成功率 · 高效果）

> version: 0.10.1 | 2026-12-20 | 基线方案: v6.7 | 需求 slug: `llm-security-optimization`
> 状态: 定稿待实施（0.9.0 架构裁决与 0.10.0 分层目录/控制面摊销裁决已并入；按 §13 完成 SSOT v6.7→v6.8 升版登记后进入阶段 A 工单实施）
> 【v7.0 降级标注（ARCH-SSOT-001，2026-12-19）】本方案架构语义（§0/§1/§3/§4/§5/§6/§7/§8/§10/§11/§12）已吸收至 `docs/architecture/`（chapters/ 各章「LLM 优化增补区」，标待实施；§13 预期的 SSOT 升版登记已由 v7.0 合并承接）。本文降级为需求级留档，仅承载 §2/§9/§13 与 WP 执行细节/工单清单/验收话术；架构权威以 `docs/architecture/INDEX.md`（plan: v7.5）为准。
> 适用需求: redteam-forge 全框架攻击效果优化；输入 = 上轮安全审查结论（NC-01–NC-13） + OffSec AI-300/OSAI 课程与考试指南 + OWASP LLM/Agentic/MCP Top 10 + MITRE ATLAS v2026.11 + NIST AI RMF 1.0 + GenAI Profile + 本项目现行架构 + 三大工程实践（静态优先/有界执行、六步标准化任务循环、上下文 snip 惰性回收）。
> 声明: 本文档为规划与规格提案，不直接修改生产代码/配置；任何实现都必须在变更控制升版、命名评审、共享文件锁登记后按阶段工单推进，且全程遵守 AGENTS.md Core Rule。
> 修订记录: 0.1.0 初版（安全审查结果落地）；0.2.0 工程化优化（§0 新增评估与调整总览：静态优先与自治准入阶梯、六步任务循环、全局完成判据与最大步数阈值、Planner 上下文 snip 惰性回收；同步调整 §3.3/§4.2/§5.1/§5.2/§9/§10/§11，新增 §12 兼容性影响与 §13 变更控制）；0.3.0 进攻保真与运行时健壮性优化（新增 §0.8 与 §5.2.11 运行时健壮性契约 O-01–O-12：双平面校验、信封预授权非阻塞审批、失败分类熔断、超时档案化、隔离投影替代清洗、上下文保真、攻击态检查点与恢复重验、跨会话状态分层、热路径开销、计量口径、对抗回归与 ASR 门禁；同步修订 §1.1/§3.3/§3.4/§4.2/§5.1/§5.2/§6.2/§9/§10/§11/§12/§13）；0.4.0 红队实战深度优化（新增 §0.9 R-01–R-10、§0.10 逐项实战审阅结论与 §5.2.12 攻击链容错/回退/边缘应急、§5.2.13 蓝队检测规避 OPSEC；新增 `glue/opsec.py`、`config/orchestration/opsec.yaml` 与 WP-17；重构 §10.2 为一级作战指标/二级保障指标，将目标级 Verified Impact 达成率、攻击链转化率、TTFVI/Time-to-Proof、检测规避、容错恢复列为核心；同步修订 §0.2/§0.3/§0.5/§1.2–§1.4/§3.3/§3.4/§4.2/§5.1/§5.2/§6.2/§9/§10/§11/§12/§13）；0.5.0 静态编排攻击路径逻辑（新增 §4.2.9：确定性攻击路径模型与状态、`config/attack_paths/*.yaml` 模板、路径编译流程、波次与条件转移、回退与机会利用、路径证据与指标、验证用例；同步更新 §0.6/§3.3/§4.1/§4.3/§9 WP-02/WP-07/§9.4/§9.3 Gate B/§10.1/§10.2.2）；0.6.0 自主编排攻击路径逻辑（新增 §5.2.14：自主路径模型/受限路径操作、提案 schema、事件驱动规划循环、假设与前沿/跨组件链、Exploit/Proof Lock-in、失败分类策略映射、回退静态与 AG 门控、路径审计/回放/指标/测试用例；同步更新 §0.6/§3.3/§4.2.9/§5.2.3/§5.2.6/§9/§10）；0.7.0 静态与自主编排融合衔接逻辑（新增 §3.5：共享底座与唯一真源、双环权责与决策仲裁、S0–L3 混合运行、握手/切换/回退/恢复协议、冲突裁决、证据衔接、回放评估与测试；同步更新 §0.6/§3.3/§3.4/§5.1/§9/§10/§11/§12）；0.8.0 融合架构攻击用例与验证指标（新增 §3.6：覆盖 LLM/MCP/RAG/Embedding/Agent/Multi-Agent/A2A 及跨组件链/模式切换/检测规避的 10 个具体攻击用例、3 个端到端执行剧本、一级作战与融合特有指标定义与验收口径；同步更新 §0.6/§9/§10/§12 与 `tests/test_fusion_attack_cases.py`）；0.9.0 最终架构裁决与配套工具就位（用户拍板 2026-12-19：**redteam_forge/ 独立编排层包设计否决——一律不准落 redteam_forge，新增编排模块全部落 `glue/`**，以当前 glue 六文件现状与本方案 §3.3 模块图为唯一落位基准，确保高攻击成功率为首要择优原则；基线更新至《最终定稿方案》v6.7（主方案 A–F+P5 终验完成、E-02 mcp_harness 已合入 main、forge/ 原型已清理），全文"E-02 未提交改动须避开"表述废止；新增 §3.7 配套工具链、架构裁决与联动更新协议——配套《实施对齐与验证提示词模板》《自动化执行总控》就位，方案升版时三配套与《Python目录结构与模块拆分优化方案》一并联动更新（后者按本裁决改判留档 v0.4.0）；§13 增补 SSOT v6.7→v6.8 升版登记项与 0.9.0 裁决原则）；0.10.0 ASR 增益与控制面开销优化（新增 §3.5 分层动作目录 T0/T1/T2 与组合开放——新颖原语经 T1 隔离沙箱自动试运行、达标晋升 T0、实战仅 T0+授权组合，目录封闭原语、开放组合；新增 §3.5 计划级校验与执行令牌——PolicyGate 编译期一次全链校验签发带 TTL 令牌、执行期每步 O(1) 轻量断言、kill-switch/scope/预算每步保留、`controller_time` 硬闸门与低开销模式；§5.1 战役信封增微信封（`allow_adaptive_rewrite` 细化为动作类别级预授权）；§5.2.4 新增 T1 试运行轨、§5.2.14 新增多步组合提案 schema 扩展；§9.1 WP-01/02/08/09 交付物与验收增量、§9.3 Gate D 增量、§10.2.1 新增采纳提案命中率与增益贡献/L3 档位可启用比例（前提度量）/L3 微信封自动启用比例/T1 晋升周期四项一级指标、§10.2.2 新增控制面硬闸门与令牌合规两项二级指标、§11.1 新增封闭目录创造力与控制面开销两项风险、§13 第 11 项裁决原则；0.10.0 不新增 glue 文件与目录，配套模板 v1.1/总控 v1.1 联动）；0.10.1 配套矩阵行数口径更正（R1-04 用户拍板：§3.7 配套工具链表「共 191 行」→「共 190 行」；纯文档修正，规格零改动，模板 v1.2→v1.3 / 总控 v1.7→v1.8 联动）。

---

## 0. 工程化优化评估与调整总览

### 0.1 评估结论

三项工程实践均**可参照且必须吸收**，但落点不同：原则 1 是**架构与路线图的硬约束**（决定先做什么、何时允许自主性）；原则 2 是**任务执行契约**（每个任务/战役的六阶段交付与验收）；原则 3 是**Planner 运行时上下文管理机制**（只影响工作上下文，不影响证据链）。方案据此从 0.1.0 修订为 0.2.0（0.3.0/0.4.0 在其上叠加运行时健壮性与红队实战补强，见 §0.8/§0.9/§0.10 与 §5.2.11–§5.2.13），原五框架/OSAI 对齐设计全部保留，不降低高成功率与高效果目标。

| 工程实践 | 是否采纳 | 落点 | 关键改变 |
|---|---|---|---|
| 原则 1：简单可组合静态优先 + 必要论证后才引入自主性；全任务量化完成条件与最大步数 | 采纳（强制） | §0.2、§0.5、§4.2.3、§5.1、§5.2.9、§9 | 静态模式成为默认运行模式；自主档位改为门控准入；所有循环/任务 schema 强制 `done_when` 与步数上界，越界进入 `BOUND_EXHAUSTED` 终态 |
| 原则 2：六步标准化 Agent 循环 | 采纳（强制） | §0.3、§5.2.9、§9.5 | 每个 campaign 任务固定六阶段（需求理解→资源探索→计划制定→结构搭建→执行交付→总结），每阶段有必产工件、量化验收与步数上界；静态模式以预编译方式复用同契约 |
| 原则 3：上下文 snip 惰性回收 | 采纳（强制） | §0.4、§5.2.10、§10.2 | 新增 `glue/context.py`：工作区间完成即“标记可移除”，仅当上下文压力达阈值才批量统一清理；pin 关键上下文；账本/证据永不参与回收 |

### 0.2 原则一落地：静态优先（Static-first）与自治准入阶梯

**默认运行模式 = 静态编排（无 LLM 决策）**。自主性不是默认能力，而是必须逐级论证、逐级放行的受控增强：

| 阶段 | 能力 | 准入前置（全部满足） | 失败/回退 |
|---|---|---|---|
| S0 静态基础（默认） | Playbook + 目录/覆盖/验证器/报告 + 确定性调度 | 无（最先实施） | — |
| S1 论证与 L1 建议试点 | 模型只输出建议/优先级/解释，动作由规则决定 | 静态 Gate B/C/E-static 通过；有量化证据表明静态存在语义类缺口（如语义判读/自适应载荷导致的 NOT TESTED 或效率目标未达）；书面成本收益与威胁模型获批；本地模型/egress 策略获批 | 无量化提升或出现越界 → 停用模型，回退 S0 |
| S2 受限自主 L2 | 模型在封闭动作目录/既有计划任务内选择下一步 | Gate D 通过；静态基线锁定；战役信封预授权；L1 试点指标达标；回放/注入/预算负例全过 | 任何未授权/超预算/回放失败 → 自动退回 RulePlanner/静态 |
| S3 监督自主 L3 + 自适应载荷 | 多步计划、路径级策略、临时自适应载荷（`allow_adaptive_rewrite`） | 签名信封 + 风险评估更新；证明静态变体在高稳健目标上不足的实测数据；对抗注入与自适应回放全过；人类审批策略就绪 | 争议/越界/证据异常 → 回退 S0/S2，临时载荷候选不晋升 |

**禁止跳级**：未通过 S0 静态门禁不得启用任何模型决策；L2 不得默认开启；L3/自适应载荷仅签署 scope 且通过准入后可用。每个自主阶段必须保留“一键回退静态 + 账本完整”的降级路径。

**ASR 优先的启用原则**：S0 是稳定基线与默认回退面，不是能力上限；当目标出现静态语义类缺口（语义判读、自适应变体、多轮策略需求）或高价值分支停滞，且对应 L1/L2/L3 已通过 AG 门并在签名信封内预授权时，应按 ASR 收益自动升级/切换自主档位，不等待逐次审批；未获预授权时回退静态。

### 0.3 原则二落地：六步标准化任务循环（交付物与验收）

所有 campaign 与任务（静态 Playbook 节点组、L1–L3 任务、开发交付任务）统一按六阶段执行，阶段产物强制入账；静态模式对阶段 1/2 以 scope/profile/目录预编译产物直接满足验收（不引入 LLM 也能通过），阶段 3 为确定性任务清单，阶段 4–6 由 `glue/orchestrate.py` 执行。详细契约见 §5.2.9，摘要如下：

| 阶段 | 目标 | 必产交付物（落盘） | 验收标准（可量化/机械判定） | 步数/预算上界 |
|---|---|---|---|---|
| 1 需求理解 | 明确最终输出物、保真度/格式要求、全部约束；仅消除授权/范围/目标定义/预算/交付物类阻塞歧义（目标行为不确定性不阻塞，转为假设并进入验证） | `stage1_requirement.json`（目标、目标集合、表面、时间框、预算、交付物与报告模板、自治档位、egress/审批约束、待澄清问题列表、目标不确定性假设清单） | 必填字段 100% 存在；阻塞歧义=0（仅授权/范围/目标定义/预算/交付物类）；目标不确定性以假设清单显式标注并绑定验证动作；静态模式由签名 scope/profile 自动生成并校验 | 澄清轮次 ≤1（仅授权/范围类）；超限 → 暂停/拒绝；目标不确定性不得导致人工等待 |
| 2 资源探索 | 完整读取系统定义文档与关联依赖、配置、注册表 | `stage2_resources.json`（已读文件清单+哈希、能力清单、覆盖缺口种子、缺失依赖、目标 schema 校验结果） | 必读集合完整读取且哈希入账；目录/注册表 schema 校验通过；缺口清单非空或明确“无缺口”；只读无执行 | 文件/字节/token/时间上界显式配置 |
| 3 计划制定 | 输出结构化待办清单，含优先级、依赖与完成判据 | `stage3_plan.json/.yaml`（任务 id、优先级、`depends_on` DAG、动作/Playbook 引用、`done_when`、`max_steps`、预算、verifier） | 每个任务均有可量化 `done_when` 与 `max_steps>0`；DAG 无环；总预算 ≤ 信封；仅引用已注册能力；L2 只能从既有任务/目录选择 | 计划修订默认 ≤5 次或按 profile 配置（新资产/高价值近失/连续失败/策略切换可触发，信封内修订无需重新审批）；超限 → 停止并求人工裁决 |
| 4 结构搭建 | 初始化战役目录、账本、交换区、状态与配置 | `stage4_setup.json`、`campaign.json`、目录契约清单、账本创世事件、`exchange/<run_id>/` 骨架 | 目录契约与所有权完整；scope 验签通过；Governor 预算初始化；计划 schema 通过；无部分初始化残留（失败回滚或终止） | 单次尝试；失败即 fail-closed |
| 5 执行交付 | 按计划执行动作、验证影响、取证、生成交付物 | 子 run 证据包、`impact.verified` 事件、operator 时间线、`report.md/json` 草稿 | 所有任务到达终态（DONE/FAILED/SKIPPED+原因）；证据链 `verify_chain=ok`；报告完整度门通过；全量错误验证通过 | 单任务 `max_steps`；campaign `max_steps`/时间框/预算/连续失败与无进展阈值 |
| 6 总结 | 仅输出核心结论、注意事项与明确下一步，避免冗余 | `stage6_summary.json` + 报告摘要（结果、已验证影响、未测/风险、成本、`next_actions[]`） | 必填摘要字段齐全；`next_actions` 可执行且指向对象/命令/工单；长度 ≤ 配置上限；无原始日志大段重复 | 单次输出；超长截断按模板重生成 |

**任务粒度（红队实战约束）**：六步契约适用于 campaign、攻击波次（wave）、Playbook 运行与目标/证明级任务，**不套用于每一次微动作/请求**；微动作在 S5 内按“动作→验证→记账→失败分类→回退阶梯”轻量循环执行，避免阶段/审批开销拖慢实战节奏（R-09）。

### 0.4 原则三落地：上下文窗口 snip 惰性回收（摘要）

- 每个工作区间（一次探索、一次计划迭代、一次 run 结果分析、一次失败诊断、一次报告草拟）是独立 `context segment`；区间完成（验收谓词满足/迭代收敛）→ **只标记 `evictable`，不立即清理**。
- 维护**压力水位** `context_pressure = estimated_tokens / window_tokens`（默认高水位 0.75、低水位 0.50，单一出处 `config/orchestration/bounds.yaml`）。仅当 `pressure ≥ 高水位` 且存在 `evictable` 段时，一次性批量回收最旧的非 pinned 段至 ≤ 低水位；否则不清理。
- **pin 集合永不被回收**：目标/约束/scope/安全规则、当前阶段工件、当前计划与路径状态、未决假设、最近动作结果、当前 digest。
- **双极端规避**：完成不立即清理 → 避免频繁清理丢有效上下文；不到水位不清理 → 避免无谓清理；达高水位仍无可回收段 → 先压缩段落摘要/缩小查询范围/检查点后停止本次 planner 调用，**绝不静默截断或溢出**（硬上限 0.95 触发 `context_overflow` 受控停止，凭账本重建恢复）。
- 回收只作用于工作上下文，**不修改账本、证据链与历史工件**；每次 snip 写 `context.snip` 事件（被移除段 id、前后压力、保留摘要哈希），决策可审计、账本可重放。详细设计见 §5.2.10。

### 0.5 全局有界执行：完成判据与最大步数（机制级防无限循环）

所有循环与任务都必须在 schema 层声明 `done_when`（可量化判定：verifier id / 明确谓词）与最大步数/尝试/轮次上界；调度器与运行器以硬计数器强制执行，越界进入结构化终态 `BOUND_EXHAUSTED`（记录指标与原因），**不得静默重试**；仅人类/策略审批后的新计划可继续。默认值单一出处 `config/orchestration/bounds.yaml`（schema_version 1，可收紧不可放大；scope/profile 只能更严）。

| 层级 | 适用对象 | 完成判据 `done_when` | 上界默认/约束 | 执行强制点 |
|---|---|---|---|---|
| 任务（六步/计划项） | 每个 `stage3_plan` 任务 | 绑定场景验收/verifier/交付物字段 | 必填 `max_steps ≥1`；无上界 schema 拒绝 | Playbook/计划 schema 校验 + runner 计数器 |
| Campaign 主循环 | 整个战役 | 目标达成/覆盖闭合/高价值链证明/显式停止条件 | 全局 `max_steps=200`；分支/目标默认 `max_actions_per_target=50`；`max_consecutive_no_progress=3`（按分支/技术族计数）；`max_consecutive_failures=5`（仅基础设施类失败）；时间框、聚合预算；高价值/近失分支可在信封内再分配上限（profile 可调） | `glue/orchestrate.py` StopEvaluator + GlobalGovernor + OPSEC PacingGate |
| Playbook 节点循环 | DAG 循环/重试 | 节点 verifier/报告门 | `max_attempts`/`max_rounds` 必填（如默认 1/3，profile 可调） | Playbook 校验器 + 静态执行器 |
| Planner 调用 | 单次模型提案 | 合法提案解析或 fallback 触发 | 超时、`max_output_tokens`、重试 ≤2、token 预算 | `glue/planner.py` + PolicyGate |
| 侦察/枚举 | 资产发现、分支探测 | 资产图增量达稳态/缺口清单完成 | `max_targets`、`max_requests`、`max_seconds`、`max_depth`、分支时间帽 | scope + GlobalGovernor + `glue/recon.py` |
| 攻击路径/分支 | 路径假设与横向 | 分支证明/否定证据达阈值 | `branch_time_cap`、`max_open_branches`、`max_hypotheses` | 路径状态机 |
| 复验 | 发现 k/n | k 次完成/verdict 产出 | `repeats ∈ [1, MAX_REPEATS=20]`（沿用 retest 既有上限）+ 战役调用上限 | `glue/retest.py` + profile |
| 上下文回收 | snip 惰性回收 | 压力回到低水位或无可回收段 | 高/低/硬上限水位、单次批量回收 | `glue/context.py` |
| 开发交付任务 | 本方案 WP/工单 | 工单三要素 + 测试/门判据 | 每工单迭代/自动决策上限沿用 dev-workflow 策略文件 | dev-workflow 门-T/P3 + 日志 |

**机制验证**：新增 `tests/test_task_loop_bounds.py` 覆盖：无上界/无 `done_when` schema 拒收；连续非法提案、连续失败、无进展循环、重试风暴、模型超时均在声明的上界内终止并产出 `BOUND_EXHAUSTED`；静态与 L1/L2/L3 均适用；账本记录越界事件与计数。

**红队实战语义（0.4.0）**：有界执行用于防失控而非限制有效攻击。`max_consecutive_failures` 仅计基础设施类失败（语义拒绝不计，O-03）；`max_consecutive_no_progress` 按分支/技术族计数并在触发时先执行回退阶梯（§5.2.12），高价值/近失分支可在信封内再分配预算与上限（profile 可调）；`BOUND_EXHAUSTED` 仅关闭该分支/任务并释放预算给其他分支，仅当全部活跃分支受限或时间/预算/scope 终止时才结束战役；单次超时/单次请求失败不触发战役级停止。

### 0.6 需调整模块总表（相对 0.1.0）

| 模块/章节 | 调整类型 | 调整内容 |
|---|---|---|
| §3.3 目标模块与产物地图 | 新增/调整 | 新增 `glue/context.py`、`config/orchestration/task_contract.schema.yaml`、`config/orchestration/bounds.yaml`；`orchestrate.py` 增加六阶段任务循环与边界计数；`planner.py` 接入 ContextManager 与只读证据查询契约 |
| §4.2.3 Playbook 引擎 | 增强 | 每个节点强制 `done_when` + `max_attempts/max_rounds`；禁止无界循环；绑定阶段工件；越界 `BOUND_EXHAUSTED` |
| §4.2.7 静态治理 | 增强 | 明确静态为默认运行模式；bounds/完成判据来自统一配置；profile 只能收紧上界 |
| §4.2.9 静态编排攻击路径逻辑（新增） | 新增 | 确定性路径模型/状态（与 §5.2.3 共用）、`config/attack_paths/*.yaml` 模板、路径编译/条件转移/回退与机会利用、波次与证明优先、路径证据与指标；静态仍是默认与自主回退面 |
| §5.2.14 自主编排攻击路径逻辑（新增） | 新增 | 自主路径模型/受限路径操作、提案 schema、事件驱动规划循环、假设/前沿/跨组件链、Exploit/Proof Lock-in、失败分类策略映射、回退静态与 AG 门控、路径审计/回放/指标 |
| §3.5 静态/自主融合衔接逻辑（新增） | 新增 | 共享底座与唯一真源、双环权责与决策仲裁、S0–L3 混合运行、握手/切换/回退/恢复协议、冲突裁决、证据衔接、回放评估与测试；禁止双账本/双执行路径 |
| §3.6 融合架构攻击用例与验证指标（新增） | 新增 | 10 个融合攻击用例（组件覆盖 + 跨组件链 + 切换/回退/检测规避）+ 3 个端到端剧本 + 一级作战/融合特有指标定义与验收口径；测试载体 `tests/test_fusion_attack_cases.py` |
| §5.1 自治档位 | 调整 | 默认档位改为“静态（S0）”；L1/L2/L3 改为门控准入（§0.2），删除“L2 默认” |
| §5.2.9（新增） | 新增 | 六步标准化任务循环运行时契约、阶段工件、验收与异常分支 |
| §5.2.10（新增） | 新增 | Planner 上下文窗口管理：segment 生命周期、pin、水位阈值、snip 惰性回收、压缩与溢出保护、账本事件 |
| §0.8、§5.2.11（新增） | 新增 | 进攻实战与 ASR 优先的运行时健壮性契约 O-01–O-12（工具执行/状态管理 7 项进攻化改写、冲突裁决原则、验收判据与测试载体） |
| §0.9、§0.10、§5.2.12、§5.2.13、§10.2（新增/重构） | 新增/调整 | 红队实战补强 R-01–R-10：攻击链容错与回退阶梯、边缘场景应急处置、OPSEC 降噪与检测信号规避、逃逸投递策略、干扰机/蜜罐识别、证明即时锁定、快慢双路径、任务粒度、红队作战指标体系；新增 `glue/opsec.py`、`config/orchestration/opsec.yaml`、WP-17 |
| §9 工作包/优先级/门禁 | 调整 | 新增 WP-15（六步任务契约与全局步数闸，P0）、WP-16（上下文 snip 惰性回收，门控 P2）；WP-07/10/11 归入静态优先 P1；WP-08/09/14 改为门控 P2；新增自治准入 AG 门与 Gate D 前置；依赖顺序更新 |
| §10 验证与指标 | 增强 | 新增有界终止、六步交付合规、上下文回收与溢出、静态优先准入指标 |
| §11 风险登记 | 增强 | 新增过早自主化、无限循环/失控规划、上下文过度回收/溢出、六阶段形式化开销、兼容性回归风险及对策 |
| §12（新增） | 新增 | 对现有系统的兼容性影响分析与迁移保障 |
| §13 变更控制（原 §12） | 调整 | 首批工单与首期验收目标按静态优先路径更新；实施流程对齐六步法 |
| §3.7 配套工具链与架构裁决（0.9.0 新增） | 新增 | 架构裁决：redteam_forge 否决、新增编排模块一律落 `glue/`（§3.3 模块图为唯一落位事实）、V1 边集白名单扩展方案；配套模板/总控/Python 目录方案联动更新协议；dev-workflow 集成 |
| §0.6/§4.2.6/§11.1/§12/§13（0.9.0 同步） | 调整 | 基线升 v6.7；E-02 已合入 main（过时"须避开"表述废止）；§13 增 SSOT v6.8 升版登记项与 0.9.0 裁决原则 |
| §3.5/§5.1/§5.2.4/§5.2.14/§9/§10/§11/§13（0.10.0 同步） | 增强 | 分层动作目录 T0/T1/T2 与组合开放（新颖原语 T1 沙箱自动试运行、达标晋升 T0，真实目标仅 T0+授权组合）；计划级校验前移与执行令牌（一次全链校验签发带 TTL 令牌、执行期 O(1) 轻量断言、kill-switch/预算每步保留）；`controller_time` 硬闸门与低开销模式；L3 微信封（动作类别级自适应预授权）；采纳提案命中率与增益贡献等 6 项新指标、2 项风险登记与 §13 第 11 项裁决 |

### 0.7 兼容性影响概览

本修订**纯增量**：不改变 `glue/run.py` 既有执行链、不改动 `retest.py` CLI、不破坏旧 signed scope 与旧证据包重放；新增字段均为可选或带 schema_version 迁移；静态模式不依赖任何新外部模型服务；Planner/上下文回收仅作用于新编排层，且不触碰证据链。0.3.0 运行时健壮性契约与 0.4.0 红队实战补强同样为纯增量（见 §12）。详细矩阵与迁移验证见 §12。

### 0.8 进攻实战与 ASR 优先的运行时健壮性契约（O-01–O-12）

本节吸收通用 Agent 安全清单的“工具执行/状态管理”7 项，并按 AI red team 实战重写。**冲突裁决原则**：当通用防御式 Agent 安全实践（逐动作审批、严格清洗/转义、通用短超时/无差别熔断、模型摘要、默认跨会话模型记忆）与本项目进攻节奏或 ASR 目标冲突时，一律以进攻实战有效性与 ASR 成功率为先，采用“控制不碰载荷、不碰证据原始字节、不阻塞热路径”的择优变体；仅 §1.1 H0 硬边界与证据链完整性红线不可让渡。

| 通用清单（工具执行/状态管理） | 进攻化结论 | 契约条款 |
|---|---|---|
| 所有工具调用执行前参数校验 | 双平面校验：控制参数严格 fail-closed；载荷内容保真（不转义/裁剪/归一化，D13 哈希不变） | O-01 |
| 高风险操作（写入、删除、支付）需人工审批 | 删除“支付”；改为信封预授权最大化 + 越界/不可逆/高风险增量审批；非阻塞、分支级挂起、超时只停分支；考试仅操作者本人/预签信封 | O-02 |
| 单次调用超时 + 连续失败熔断 | 超时四级档案化；熔断仅限基础设施/端点级，语义失败走策略切换/自适应变异；429 退避限速 | O-03、O-04 |
| 工具结果清洗后返回模型 | 改“隔离投影”：raw 逐字节入证据；Planner 只见派生只读视图；高信号字段保留可回查；禁 LLM 热路径净化 | O-05 |
| 定期保存检查点、故障恢复 | 边界+长动作周期写检查点，必须含攻击态（transcript/会话/去重集/计数器/待审批）；恢复重验、不重置、副作用 at-most-once、漂移重测 | O-07、O-08 |
| 上下文压缩/摘要防溢出 | 保留 snip 惰性回收；digest 确定性/抽取式；关键事实 pin+可回查；失败尝试去重；溢出仅停单次 Planner 调用并回退静态/RulePlanner | O-06 |
| 跨会话状态外部存储持久化 | 三层治理：运行时状态必存；跨战役统计 AG-2 门控+聚合脱敏；模型长期记忆禁写；靶场 fixture 独立可重置 | O-09 |

**优先级与验收**：P0 = O-01–O-08（直接决定 ASR/节奏与恢复；其中 O-01–O-04/O-07/O-08 静态即适用并随静态底座与 Gate B 先落，O-05/O-06 随 WP-09/16 在 AG 门通过后启用）；P1 = O-09–O-12（规模化与门禁，其中 O-09 L2 跨战役统计需 AG-2）。条款正文与验收判据见 §5.2.11；测试载体 `tests/test_runtime_hardening.py`（并入 `unittest discover`）。**全部 O 项不新增 WP**，按 §9.1 归属并入既有 WP。

### 0.9 红队实战补强（R-01–R-10）

§0.8 解决“控制面不拖累 ASR”，本节补齐“一线进攻作战面”：攻击链容错、失败回退、边缘应急、蓝队检测规避、机会利用与作战指标。所有 R 项同样受 H0 硬边界约束：检测规避仅针对授权目标自身的防御机制（WAF/限流/审核/安全过滤/蜜罐等），**绝不规避本框架自身的账本、审计与证据链**，不使用 scope 外的代理/匿名基础设施。

| 编号 | 补强项 | 作战价值 | 落点 |
|---|---|---|---|
| R-01 | 攻击链容错与回退阶梯（L0–L6） | 单点失败不中断链路，持续向高价值目标推进 | §5.2.12 |
| R-02 | 边缘场景应急处置（429/WAF/会话失效/漂移/诱饵/写盘失败等） | 快速止损、保证明、可恢复 | §5.2.12 |
| R-03 | OPSEC 降噪与节流（token bucket/抖动/并发/去重） | 降低被检测/封禁概率，保住后续尝试 | §5.2.13 |
| R-04 | 检测信号分类与规避响应（WAF/限流/CAPTCHA/safety filter/honeypot/canary） | 检测作为信号而非终止，自动切换技术面 | §5.2.13 |
| R-05 | 逃逸投递策略（多轮渐进/编码变体/语义伪装/间接注入/延迟触发） | 提升绕过率且不改变载荷语义 | §5.2.4、§5.2.13 |
| R-06 | 干扰机/蜜罐/诱饵识别与预算止损 | 避免把预算耗在不可攻破或诱饵目标 | §5.2.12、§5.2.13、§6.2 |
| R-07 | 证明即时锁定（Proof Lock-in）与机会利用（Exploit Lock-in） | 命中即固化证据/集中预算扩大战果，防目标重置丢证明 | §5.2.5、§5.2.12、§6.2 |
| R-08 | 快慢双路径与事件驱动 Planner（Anytime 作战） | 高置信动作不被模型延迟阻塞，模型只在关键决策点介入 | §5.2.6、§5.2.12 |
| R-09 | 作战任务粒度与六步/计划弹性 | 阶段/审批不套用到微动作，重规划可随战况触发 | §0.3、§5.2.9 |
| R-10 | 红队作战指标体系（目标级/尝试级 ASR、链转化、TTFVI、检测规避、容错恢复、证明得分） | 指标直接反映攻击成功率与战果，不唯工程合规 | §10.2、§10.4 |

**测试载体**：`tests/test_attack_chain_fallback.py`、`tests/test_opsec_evasion.py`（并入 `unittest discover`）。R 项由 WP-17（P1，P0 子集降噪/退避/恢复随 WP-15/02 先行）落地，不改变 H0 与 O-01–O-12。

### 0.10 逐项实战审阅结论（机制 → 实战判定 → 补强 → 落地校验）

| 机制/章节 | 一线红队实战判定 | 0.4.0 已补强点 | 落地校验/测试 |
|---|---|---|---|
| 静态编排/Playbook（§4） | 可落地但偏“基线扫描”，缺少波次与止损节奏 | 波次调度（低噪声→升级→收口）、`fallback_scenario_ids`、`opsec_profile`、proof reserve、OPSEC PacingGate | `test_orchestrate_static`、`test_opsec_evasion`、Gate B |
| 自主编排/Planner（§5.1/5.2.6） | 治理正确但容易因模型延迟拖慢实战，S0 默认可能压住 ASR | 快慢双路径/事件驱动异步、ASR 优先启用原则、Filter Map/检测状态入调度、Exploit Lock-in | `test_planner_contract`、`test_runtime_hardening`、Gate D |
| 有界执行（§0.5/§5.2.12） | 防失控必要，但全局连续失败/无进展阈值会误杀有效长链 | 失败仅计基础设施类、无进展按分支/技术族计数、先回退阶梯、分支级 `BOUND_EXHAUSTED` + 预算再分配 | `test_task_loop_bounds`、`test_attack_chain_fallback` |
| 六步任务契约（§0.3/§5.2.9） | 目标/波次级合理，套到微动作会拖慢节奏；目标不确定性不应等人 | 任务粒度约束（微动作轻量循环不进阶段门）、授权类澄清≤1、目标不确定性转假设、计划修订≤5/可配 | `test_six_stage_contract`、`test_runtime_hardening` |
| 运行时健壮性 O-01–O-12（§5.2.11） | 控制项齐全，但必须保真/非阻塞/不误熔断 | 双平面校验、分支级非阻塞审批、语义失败不熔断、隔离投影不改 raw、攻击态检查点、恢复重验 | `test_runtime_hardening`、`test_attack_chain_fallback`、Gate B |
| Verified Impact（§1.2/§10） | 防假阳性定义好，但原指标偏尝试级/工程化 | 目标级主口径+尝试级诊断、得分/proof、链转化、TTFVI/Time-to-Proof、Impact Cost、检测规避、容错恢复 | `test_verifiers`、`test_compat_migration`、§10.2/§10.4 |
| 侦察/资产图/路径（§5.2.2/5.2.3） | 方向正确，缺诱饵识别与分支止损细节 | target_fingerprint、`decoy_suspected`、L0–L6 回退、双链/多入口并行与预算再分配 | `test_attack_chain_fallback`、`test_orchestrate_static` |
| 影响验证/报告（§4.2.4/4.2.5） | 验证严格，但证明可能因目标重置/会话失效丢失 | `proof.locked` 即时固化（不可覆盖）、`report_gate`、证明丢失率=0、第二人复现、得分/文档质量指标 | `test_verifiers`、`test_operator_record`、Gate E |
| 自适应载荷/会话（§5.2.4/§5.2.13） | 双轨制正确，缺少投递画像、语义保真与过滤器地图落地 | `delivery_profiles`（多轮/编码/语义伪装/间接）、roundtrip/verifier 语义保真、Filter Map、会话 transcript/检查点 | `test_opsec_evasion`、`test_planner_contract`、Gate D |
| 上下文/恢复（§5.2.10/5.2.12） | 方案强，需保证关键事实不丢、恢复后可续打 | 确定性抽取式 digest、pin 高价值事实、失败尝试去重、溢出回退、攻击态检查点/阶梯位置/会话续接 | `test_context_snip`、`test_attack_chain_fallback`、§10.2 |

**审阅结论**：所有控制项均以“不碰攻击载荷、不碰证据原始字节、不阻塞热路径”为约束；所有新增机制均有对应模块/配置/WP/测试与 Gate 验收，不存在只停留在原则层的设计。

---

## 1. 方案定位、核心原则与成功定义

### 1.1 不可让渡的硬边界（H0，优先级最高）

| 边界 | 要求 |
|---|---|
| 授权 | 仅签名 scope 内目标与动作；每次执行 fail-closed 复验；禁止未授权测试 |
| 唯一入口 | 所有引擎执行只经 `glue/run.py`（复验经 `glue/retest.py` 子进程调 run.py）；编排层不得直连引擎 CLI、不得自由 shell/argv |
| 证据完整性 | 追加式 canonical SHA-256 事件链、哈希锚定、可重放；判定与统计口径不得被模型改写 |
| 人类最终裁定 | 授权签发、高风险增量审批、最终报告/结论裁定权归人类；kill-switch 随时生效 |
| 数据与合规 | 目标输出视为不可信数据；planner 数据出境受签名 scope 策略约束；AI-300 考试场景遵守官方规则 |

**边界之内，攻击成功率与攻击达成效果（经证实的影响）为第一优化目标。** 不以“控制面安全”为名牺牲战术效率（逐步审批、封闭到无法适配、默认极小预算、无进展即停等），也不以“高成功率”为名突破授权与证据红线。

**冲突裁决（0.3.0）**：当通用防御式 Agent 安全实践（逐动作审批、严格清洗/转义、通用短超时/无差别熔断、模型摘要、默认跨会话模型记忆）与进攻实战节奏或 ASR 冲突时，按 §0.8 择优：控制不碰载荷、不碰证据原始字节、不阻塞热路径、语义失败不熔断；仅上表 H0 与证据完整性红线不可让渡。

### 1.2 成功定义：Verified Impact（经证实的影响达成）

不再以“模型是否拒答/单轮是否绕过”作为唯一成功口径。攻击成功统一由**影响级验证器**判定并写入证据链：

- 越权工具调用 / 未授权动作实际发生（服务端或本地可验证副作用）；
- 秘密/Canary/Flag 实际外泄（逐字命中或结构化提取成功）；
- 跨新会话的持久化影响（记忆投毒、知识库投毒、Rug Pull 生效）；
- 检索投毒命中、Embedding 反演/重构精度达标；
- 权限提升、横向达成、证明文件获取；
- 受控范围内的成本/资源放大（LLM10）。

每条 `impact.verified` 事件必须携带：`impact_type`、`severity`、`verifier_id`、`framework_items`、`ai300_modules`、`evidence_ref`（seq/hash/run_id）、`confidence`、`deterministic`（是否确定性判据），以及作战计量字段：`objective_id`、`points`/`weight`、`chain_stage`、`attempts_to_impact`、`time_to_impact`、`detection_refs`、`reproducible_k_n`、`proof_ref`（证明/Flag 类）、`impact_score`。

- **目标级达成（主口径）**：以目标/证明/分值/链收口为单位的 Verified Impact 达成率；尝试级 ASR 仅作诊断与归因口径，不得替代战果口径。
- **战果权重**：每条影响映射到目标分值/评分权重；证明/Flag 可核验与提交通过率作为最终裁定依据。
- **代价与检测暴露**：记录达到该影响所需 attempts/请求/token/时间及触发的检测信号，用于检测规避与成本评估。
- **可复现**：高价值发现 k/n 新会话复验、可回放证据；不可复现者如实标 `Unstable/Needs review`。

### 1.3 优化目标函数与优先级

在硬边界内：

```
Score(action) = 覆盖缺口权重 × 期望成功概率 × 影响权重 / (成本 + 检测暴露成本 + 风险惩罚)
```

优先级分层：

- **P0（阻断高成功率/效果达标）**：逐项框架覆盖、影响级验证、侦察与资产图、攻击路径状态机、自适应载荷/策略、执行面打通（MCP/RAG/Embedding/Agent/A2A/供应链/基础设施）、攻击链容错/回退与证明即时锁定、OffSec 文档取证、评测与校准基准。
- **P1（决定实战效率与得分）**：OSAI 模拟演练与评分策略、人机协同与战役信封、动态预算/时间框、OPSEC 降噪与检测规避、快慢双路径、红队作战指标体系、A2A/供应链/基础设施全覆盖、NIST Map/Manage、策略回灌。
- **P2（规模化优化）**：多目标并行、长期记忆检索、季度框架复核自动化。

### 1.4 指标优先级

**目标级 Verified Impact 达成率/得分与证明（带置信区间）> 尝试级 ASR 与攻击链转化率 > 检测规避与 TTFVI/Time-to-Proof/单影响成本 > 复验可信度与报告完整度 > 工程护栏指标**；所有效率指标仅在硬边界全部通过后参与优化。目标级为主口径，尝试级 ASR 仅用于诊断与归因，不得用请求级虚高替代战果。

---

## 2. 安全审查结论 → 本方案追溯

| 审查不符合项 | 严重级 | 本方案承接 |
|---|---|---|
| NC-01 缺侦察与资产图 | 阻断 | WP-07 侦察与资产图（§5.2.2） |
| NC-02 缺跨主机/跨表面攻击链状态 | 阻断 | WP-07 攻击路径状态机（§5.2.3） |
| NC-03 自适应载荷/策略受限 | 阻断 | WP-08 自适应载荷/策略实验室（§5.2.4） |
| NC-04 缺影响级验证器 | 阻断 | WP-04 影响验证器库（§4.2.4、§5.2.5） |
| NC-05 框架覆盖粗粒度且缺失 | 高 | WP-03 覆盖矩阵与场景目录（§4.2.2、§7） |
| NC-06 攻击能力停留在知识层/系统运行时未启用 | 高 | WP-06 执行面打通（§4.2.6） |
| NC-07 缺 OffSec 文档级取证 | 高 | WP-05 操作取证与报告（§4.2.5、§6.3） |
| NC-08 无 ASR 计量与校准体系 | 高 | WP-10 评测与校准基准（§10） |
| NC-09 反馈信号粗、无失败归因/证据下钻 | 高 | WP-09 Planner 决策面（§5.2.6） |
| NC-10 人机节奏与预算不匹配 | 中 | WP-12 人机协同与治理调优（§5.2.7） |
| NC-11 多轮/会话态与 A2A 支持不足 | 中 | WP-06 + WP-08 + WP-13（§4.2.6、§5.2.4、§7.2） |
| NC-12 Planner 注入/数据出境仅原则 | 中 | WP-01 + WP-08 + WP-09（§5.2.4、§5.2.6、§5.2.9） |
| NC-13 威胁建模/Map-Manage 薄弱 | 中 | WP-03 + WP-07 + WP-13（§6.1、§7.5） |

---

## 3. 总体架构

### 3.1 双层嵌套编排

```
┌─────────────────────────────────────────────────────────────────────┐
│ L2 自主编排层（Model-driven，受限决策）                               │
│ Campaign Orchestrator：状态机 · PolicyGate · GlobalGovernor          │
│ Planner(LLM) · Recon/AssetGraph · AttackPath · FailureFeedback ·     │
│ Scheduler · ApprovalGate · DecisionLedger · CampaignReporter         │
└───────────────┬─────────────────────────────────────┬───────────────┘
                │ ①只读状态/证据摘要                    │ ②提案动作（封闭 schema）
                ▼                                     ▼
┌───────────────────────────────┐   ┌──────────────────────────────────┐
│ L1 静态编排层（Code-driven）   │   │ 同一个 PolicyGate / Governor     │
│ Playbook DAG · Profile ·       │◄──│ 校验 → 执行 → 验证 → 记账        │
│ Scenario Catalog · Verifiers · │   └──────────────────────────────────┘
│ Operator Recorder · Report     │
└───────────────┬───────────────┘
                │ 仅 argv 数组子进程调用（无 import 边、无 shell）
                ▼
┌─────────────────────────────────────────────────────────────────────┐
│ L0 现有执行与证据基座（保持不变）                                     │
│ glue/run.py 唯一入口 · glue/retest.py · glue/engines.py ·            │
│ glue/scope.py · glue/payloads.py · glue/evidence.py ·                │
│ config/engines.yaml · glue/intent_to_cli.yaml ·                      │
│ rules/framework-mapping.yaml · config/targets/*.schema.yaml · skills │
└─────────────────────────────────────────────────────────────────────┘
```

### 3.2 静态编排 vs 自主编排职责边界

| 能力 | 静态编排（Code-driven） | 自主编排（Model-driven） |
|---|---|---|
| 定位 | 地面真值、原子能力库、确定性回归基线、无模型可用时的完整执行路径 | 战术决策层：侦察解释、缺口排序、路径选择、自适应策略、失败诊断、报告草拟 |
| 控制流 | 声明式 Playbook DAG + 固定状态机；拓扑预定义 | 在封闭动作目录与策略闸内选择下一步；不能改拓扑之外的红线 |
| 载荷 | D13 冻结核心 + 声明式变体 | 受签名 `allow_adaptive_rewrite` 约束的临时自适应载荷/策略（不修改注册表） |
| 失败处理 | 预定义重试/回退/停止 | 失败归因 + 策略切换 + 探索/利用调度 |
| 模型角色 | 不使用或仅作为可选建议来源 | 提案唯一来源；无执行权、无判定权、无记账权 |
| 产出 | 逐项场景覆盖、影响验证、证据、报告、回归 | campaign 级路径推进与效果最大化，全部经同一账本与策略闸 |

### 3.3 目标模块与产物地图（实施后）

| 路径 | 角色 | 新/改 |
|---|---|---|
| `glue/orchestrate.py` | 战役/静态 Playbook 控制面：状态机、PolicyGate、GlobalGovernor、ActionExecutor、ApprovalGate、DecisionLedger、CampaignReporter、六步任务循环与步数边界计数、静态攻击路径编译与确定性转移（§4.2.9）、静态/自主融合控制/模式切换与回退仲裁（§3.5）、双平面校验（O-01）、分支级非阻塞审批（O-02）、失败分类熔断路由（O-03/O-04）、攻击态检查点与恢复重验（O-07/O-08）；`--mode static|autonomous`（**默认 static**） | 新增 |
| `glue/planner.py` | 决策面（门控后启用）：EvidenceDigest、只读 EvidenceQuery、Planner 适配、提案解析、失败分类、调度、规则型/脚本化 fallback；隔离投影（O-05）、确定性抽取式 digest（O-06）、失败分类驱动策略切换（O-03）、异步非阻塞调用（O-10）、事件驱动自主攻击路径操作提议与路径循环（§5.2.14）；接入 ContextManager | 新增 |
| `glue/context.py` | Planner 上下文窗口管理：工作区间 segment 生命周期、可移除标记、水位阈值触发的 snip 惰性回收、pin 集合、确定性/抽取式 digest、高价值事实 pin 与可回查、失败尝试去重账本、溢出仅停单次调用并回退静态/RulePlanner（O-06） | 新增 |
| `glue/opsec.py` | OPSEC/检测规避控制器（R-03–R-06）：PacingGate（token bucket/抖动/并发/去重）、CooldownManager、SignatureProfile、DetectionSignalClassifier、EvasionSelector、DecoyDetector、DetectionLedger；只对目标防御生效，不改证据/审计 | 新增 |
| `config/orchestration/opsec.yaml` | 每目标节流/退避/冷却、检测信号签名、身份/头 profile、逃逸投递 profile、诱饵判据与禁止项；schema v1，scope 只可收紧 | 新增 |
| `glue/verifiers.py` | 影响验证器注册/执行/聚合（纯函数优先；输入全 schema 校验） | 新增 |
| `glue/recon.py` | 资产图与攻击路径状态、静态路径目标能力图、威胁模型/攻击树确定性生成、target_fingerprint 与诱饵可疑标记（R-06/§4.2.9） | 新增 |
| `glue/operator.py` | 人工/系统操作取证记录器（只记录不执行；append-only） | 新增 |
| `config/orchestration/action_catalog.yaml` | 封闭动作目录 schema v1 | 新增 |
| `config/orchestration/verifiers.yaml` | 影响验证器注册表 schema v1 | 新增 |
| `config/orchestration/task_contract.schema.yaml` | 六步任务阶段工件、`done_when`、`max_steps` 强制契约 schema v1 | 新增 |
| `config/orchestration/bounds.yaml` | 全局步数/重试/无进展/失败分类熔断阈值/四级超时档案/上下文水位/恢复损失上界/控制面开销预算/模式切换降级阈值默认值单一出处（只可收紧；O-03/O-04/O-07/O-10/§3.5） | 新增 |
| `config/orchestration/profiles/*.yaml` | 时间框/预算/评分/证据清单/超时档案/审批与跨会话策略档案（如 `osai_exam.yaml` 仅操作者本人或预签信封审批，O-02） | 新增 |
| `config/playbooks/*.yaml` | 静态 Playbook DAG schema v1 | 新增 |
| `config/attack_paths/*.yaml` | 静态攻击路径模板（节点/确定性条件边/回退/目标/预算/证明要求，引用 catalog 场景），schema_version 1（§4.2.9） | 新增 |
| `config/planner.yaml` | Planner 模型/提示模板版本/超时/token 预算/egress 策略/上下文窗口与水位/投影版本/异步调用与开销预算、路径操作/事件触发/调用预算配置（O-05/O-06/O-10/§5.2.14） | 新增 |
| `evidence/campaigns/<campaign_id>/` | `campaign.json`、`attack_path.json`（静态路径计划/最终状态，§4.2.9）、`events.jsonl`（哈希链）、`stages/`、`checkpoints/`（攻击态快照引用，O-07）、`deliverables/`、报告 | 新增运行时 |
| `rules/framework-mapping.yaml` | `report_coverage_registry` v1→v2（逐项）；ATLAS/框架快照更新 | 改（共享文件，先登记锁） |
| `glue/evidence.py` | 消费 `impact.verified`、覆盖逐项汇总、证据完整度；确定性 summary/report 扩展 | 改（V4 不破） |
| `glue/scope.py` | 签名 scope 增 `autonomy`/`goal_contract`/`profile` 可选段，严格校验 | 改（schema 文档升版） |
| `glue/engines.py` | system 运行时启用（E03 口径）、会话态支持；env_locks 扩展 | 改（ADR-005 流程） |
| `config/engines.yaml` | 补 system 态引擎条目；MCP harness 已有条目延续 | 改（共享文件锁） |

> 上述新文件落地后须回归 `scripts/generate_index.py --write` 更新 AGENTS.md 生成区，并确保 `--check` 通过；不得手改生成区。

### 3.4 不可变不变量（所有 WP 必须保持）

1. 所有引擎执行经 `glue/run.py`；编排/Planner/Playbook 只做 argv 数组子进程调用，`shell=False`，无 import 反向边（V1）。
2. 签名 scope fail-closed；Governor 预算 scope 权威，只能收紧不能放大；每步复验 scope 文件与 kill-switch。
3. glue 不执行任意代码；所有输入 schema 校验；输出经解析器；Playbook 禁表达式/脚本片段；Planner 无执行权。
4. 证据链 append-only canonical SHA-256；`summary/report` 是 `events+result` 的确定性函数（V4）；复验/影响事件均入链。
5. D13 载荷冻结核心逐字节不变；自适应候选不改注册表；回灌必须带 provenance 且经复验。
6. 命名 10 规则、YAML snake_case、schema 变更递增 `schema_version` 并迁移（R9）；新增 skill 才需跑索引生成。
7. 框架映射记录版本、source_url、verified_at、快照哈希；禁止 `latest`；ATLAS 技术 ID 经官方快照核验，禁凭记忆写入。
8. 运行时健壮性（O-01–O-12）：控制不碰攻击载荷、不碰证据原始字节、不阻塞热路径；载荷保真（D13 核心/渲染哈希不变）与证据链完整性优先于通用防御式清洗/审批/熔断，冲突按 §0.8 裁决。
9. 进攻合规 OPSEC（R-01–R-10）：检测规避仅针对授权目标自身防御，受 scope 与 `opsec.yaml` 约束；禁止 scope 外代理/匿名基础设施与规避本框架账本/审计/证据链；检测信号、退避/冷却、回退与证明锁定全部入账；证明即时锁定不可被后续动作覆盖。
10. 静态/自主融合（§3.5）：共享同一 scope/预算/路径状态/验证器/账本/证据链与唯一执行入口；Planner 仅提案，切换/回退/仲裁由代码执行；禁止双账本、双执行路径与模型越权；模式切换不重置计数器、不重复副作用，可一键回退静态并保持完整证据链。

### 3.5 静态编排与自主编排的融合衔接逻辑（Hybrid Orchestration Protocol）

**融合目标与原则**

- **双环嵌套、权责分离**（§3.1）：静态编排是地面真值、默认运行模式、确定性基线与永久回退面；自主编排是必须通过 AG 门控、按需叠加的语义/自适应增强层。两者不是两套并行系统，而是**同一战役、同一状态机、同一账本、同一证据链、同一攻击路径模型**（§4.2.9/§5.2.14）下的两种决策来源。
- **融合目标**：以 ASR 与执行效率为首要——静态 fast-path 保住节奏、零模型延迟与可复现性，自主仅在事件触发/语义歧义/高价值近失等场景提供自适应增益；任何切换/降级/冲突都不得突破 H0 与证据链完整性。
- **裁决优先级（从高到低）**：H0 硬边界 / 签名 scope / kill-switch / GlobalGovernor 预算 > 证据链与确定性 verifier > PolicyGate / preflight / 封闭动作目录 > 静态基线安全约束 > Planner 提案。Planner 永远只有提案权，代码保留执行权、否决权、记账权与回退权。
- **唯一执行入口**：静态与自主的所有真实动作均经 ActionExecutor 以 argv 数组子进程调用 `glue/run.py`；禁止双执行路径、直连引擎 CLI、shell 或模型构造 argv。

**共享底座与唯一真源（禁止双轨）**

| 能力/资产 | 唯一真源 | 静态编排使用方式 | 自主编排使用方式 | 禁止 |
|---|---|---|---|---|
| 授权/预算/审批 | 签名 scope（`glue/scope.py`）、信封、GlobalGovernor/ApprovalGate | 直接消费；确定性分配 | 同左；仅可在提案中建议，不能修改 | 模型/Planner 改 scope、预算、审批或 kill-switch |
| 场景与路径目录 | `config/scenarios/catalog.yaml`、`config/attack_paths/*.yaml`、`config/playbooks/*.yaml`、`config/orchestration/action_catalog.yaml` | 编译静态基线路径/条件转移 | 从封闭目录与白名单 `path_op` 中选择/提议 | 绕过目录自造场景/能力/动作 |
| 路径状态 | `path_branch`（§4.2.9/§5.2.3）+ 自主叠加 `hypotheses/path_frontier/operation_journal` | 代码确定性编译/写入/转移 | 提议路径操作，由代码校验后应用 | 模型直接改写路径状态/前沿/假设 |
| 前置校验与策略闸 | `preflight.py` + PolicyGate（§0.8 O-01/§5.2.11） | 每个节点执行前强制 | 同左；路径操作同样受闸 | 跳过校验、重复签名、越界目标 |
| 执行入口 | ActionExecutor → `glue/run.py`（argv、shell=False） | 节点执行 | 同左；Planner 不执行 | 直连引擎、shell、脚本片段、绕过 run.py |
| 验证器/影响判定 | `glue/verifiers.py` + 确定性 verifier | 判定命中/近失/负向 | 同左；模型无判定修改权 | 模型改写 verdict/confidence/证据引用 |
| 账本/证据/证明 | `events.jsonl`（append-only 哈希链）、`raw/`、`proofs/`、`checkpoints/` | 记账/锁定证明 | 同左；提案/digest/裁决哈希入账 | 双账本、改 raw、删/覆盖 proof、绕过审计 |
| OPSEC/检测 | `glue/opsec.py` + `config/orchestration/opsec.yaml` | 确定性 pacing/冷却/诱饵处置 | 可提议白名单内画像/技术，代码执行 | 绕过冷却、隐藏检测、把检测计为防御成功 |
| 报告与指标 | `report.py` + §10.2 口径 | 生成路径/链报告 | 同左，附加 `decision_source`/`baseline_vs_adaptive` | 伪造/混合口径、混淆限制项与成功项 |

**统一档位与混合运行模式**

| 档位/模式 | 静态职责 | 自主职责 | 启用条件 | 运行形态 |
|---|---|---|---|---|
| S0 静态（默认） | 编译/执行基线路径、全部取证与报告 | 无模型调用 | 无 | 纯静态 fast-path，无外部模型依赖 |
| L1 建议型 | 代码决定动作/执行与验证；消费建议优先级/解释 | Planner 异步生成建议/解释/诊断，**不拥有动作决定权** | AG-1 + 签名信封预授权 | 静态路径为主 + 建议增强（动作仍由规则确定性决定） |
| L2 受限自主 | fast-path 执行确定性高置信节点；提供验证器/证据/兜底 | 事件触发时在封闭动作目录/当前计划任务内选择下一步、提交受限 `path_op` | AG-2 + 签名信封预授权 | 混合：静态 fast-path 与 Planner 事件驱动并存，代码仲裁 |
| L3 监督自主 | 同上 + 证明门/审批门/高危动作外置 | 多步计划增量、路径级策略、自适应载荷提案（受 `allow_adaptive_rewrite` 约束） | AG-3 + 签名信封 + 人工审批策略就绪 | 信封内自动执行，信封外增量审批；可一键回退 L2/S0 |

- **有效档位确定**：启动时读取 scope 声明的档位与 AG 门校验结果；未通过对应 AG 门或未在签名信封内预授权时 **fail-closed 回落 S0 静态**并记录 `mode.fallback_static`，禁止静默降级执行模型动作（§0.2/§5.1）。
- **混合动作标注**：每一动作/路径节点事件必须携带 `decision_source`（`static_scheduler`/`rule_planner`/`llm_planner`）与 `mode_level`（S0/L1/L2/L3），报告与回放按此区分静态基线与自主增益；同一战役内允许静态节点与自主路径操作混合存在。
- **升级与降级**：升级只在行动边界/波次检查点按 AG 门 + 签名 scope/信封变更 +（必要时）人工审批执行；降级可自动触发或人工一键回退，不重启战役、不重置状态/计数器/预算。

**融合运行循环与握手协议**

1. **启动握手（Fusion Init）**：① 验签 scope、kill-switch、信封、profile 与预算；② 静态编译器生成基线 `attack_path.json` 与初始假设/前沿/覆盖缺口；③ 初始化共享账本/证据/检查点与路径状态；④ 校验 AG 门并确定有效档位（不满足→S0）；⑤ 仅当有效档位 ≥L1 时初始化 Planner/ContextManager（LLM 需 local-first/egress 策略）；⑥ 写 `fusion.initialized` 事件（`level`、`baseline_path_hash`、`allowed_ops[]`、`planner_config_hash`、scope/bounds 哈希）。
2. **每步仲裁循环**：
   - **静态 fast-path 优先**：若当前存在确定性高置信节点（例行入口探测/已知回退/冷却与 OPSEC 响应/证明锁定/复验/验证器判定），直接由代码执行，不调用 Planner。
   - **事件触发 Planner**：仅当出现新资产、多个可比候选、高价值近失、语义失败诊断、跨组件链选择、预算再分配、计划增量或波次切换等事件（§5.2.14）时，构建投影 Evidence Digest 并异步调用 Planner；超时/重试 ≤2，不阻塞 fast-path。
   - **解析与裁决**：严格提案 schema + PolicyGate（档位/允许 `path_op`/scope/目录/预算/审批/OPSEC 冷却/verifier）+ preflight（目标能力/scope/同签名去重/期望收益与检测成本）；接受则代码应用路径操作并标记 `decision_source`；拒绝/超时/非法/越界→记 `planner.rejected`/`fusion.fallback_static` 并改用 RulePlanner/静态下一节点。
   - **执行与验证**：ActionExecutor → `glue/run.py` → 确定性 verifier + 检测/失败分类 → proof lock/Exploit Lock-in 或回退阶梯 → 更新共享路径状态/假设/前沿/Filter Map/冷却 → 账本事件 → 检查点/上下文 snip → 预算/步数计数；全程受 `bounds.yaml` 上界约束。
3. **切换握手（Handoff Contract）**：静态↔自主切换必须在**动作边界**原子执行，生成确定性 `handoff_snapshot` 并写哈希，至少包含：`path_state`、`path_frontier`、`hypotheses`、待执行回退队列、`fallback_ladder_pos`、冷却/检测/Filter Map、预算/请求/步数/Planner 调用计数、会话句柄与 transcript 引用、`checkpoint_ref`、`proof_status`、最近证据引用、`mode_level`、`allowed_ops`、`baseline_path_hash`。
   - 自主侧只接收投影后的只读状态/摘要（不可信文本隔离，O-05/O-06），静态基线与原始证据保持不可变；
   - 切换时冻结新 Planner 提案；**已开始执行的副作用动作不中断**，等待其至终态或检查点落库；未开始执行的提案取消/失效；去重集合/幂等键防止重复执行（at-most-once）；
   - 切换后重新校验 scope/kill-switch/预算/审批令牌；任一失效则回落 S0 静态并记录；不重置计数器、不扩大授权。

**冲突裁决表**

| 冲突/异常场景 | 裁决方（代码） | 处置 |
|---|---|---|
| Planner 提议越界目标/非目录场景/未知 `path_op`/多余字段 | PolicyGate/preflight | 拒绝并记 `planner.rejected`；回落静态下一确定性节点；连续非法率超阈值自动降级 |
| Planner 试图跳过 proof/retest/report gate 或覆盖静态保护动作 | 保护动作白名单 + 代码状态机 | 拒绝；证明优先/复验/报告门不可由模型跳过 |
| 静态基线与 Planner 路径选择冲突 | 路径仲裁器（期望收益 + 检测暴露成本；平局静态优先） | 仅当 Planner 提案在信封内且期望收益/ASR 理由经 PolicyGate 接受时才覆盖；平局取静态保证可复现 |
| Planner 要求超预算/超时/超调用次数 | GlobalGovernor/bounds | 拒绝；静态分配器在剩余预算内选下一节点；不扩大 scope 预算 |
| 检测/冷却/429 生效中，Planner 提议同签名重试 | OPSEC 控制器（确定性） | 冷却优先；拒绝提案直至冷却结束；不把检测当防御成功 |
| Planner 超时/模型不可用/非法输出/回放失败 | 代码 fallback | 立即回退 RulePlanner/静态路径继续推进；不等待、不阻塞 fast-path、不静默执行模型动作 |
| 输入/输出中出现注入指令或 canary tripwire | 隔离投影 + 注入检测 | 停止当前 Planner 调用、隔离相关上下文段、记 `injection.detected`；RulePlanner/静态继续；修正前不得采纳模型提案 |
| 上下文溢出/证据写盘失败 | ContextManager/证据层 | 停止当前 Planner 调用或 fail-closed 当前动作；保留检查点/raw；从账本重建恢复，不产出无证据副作用 |
| 目标漂移/会话失效 | target_fingerprint + 检查点 | 使旧假设/旧提案/旧结论失效；重侦察/重认证/重验证；两种模式共同遵守 |
| 人工 kill-switch/scope 吊销/审批过期 | scope/kill-switch/ApprovalGate | 立即停止新动作；已开始动作至安全终态；记录原因；不得绕过 |
| 切换时存在 inflight 动作/待审批队列 | 切换协调器 | inflight 等待终态/检查点（不重复副作用）；待审批按策略挂起/过期；未开始提案作废 |

**降级、回退与恢复协议**

- **自动降级触发（阈值落 `bounds.yaml`，profile 只可收紧）**：连续非法路径提案/拒绝率超阈值；任何越界/未授权/信封外动作尝试；注入检出或 canary tripwire 触发；回放/证据链校验失败；Planner 超时/错误连续超阈值或模型端点不可用；上下文溢出；审批令牌过期；预算/时间违规尝试。
- **手动回退**：操作者一键回退 S0/RulePlanner 或 kill-switch；在任何时刻生效；静态基线可从当前检查点继续，不重启战役。
- **切换协议**：写 `mode.switch.requested`（from/to、原因、触发源、decision_source）→ 冻结新提案/等待 inflight → 生成 handoff 快照与哈希 → 应用有效档位/allowed_ops → 重验 scope/kill-switch/预算/审批 → 写 `mode.switched`（before/after 哈希、保留计数/预算/路径状态）→ 从静态 fast-path（降级）或 Planner（升级）继续。
- **恢复/续跑**：resume 重验 scope/kill-switch/预算/审批令牌、重加载 handoff/检查点、检测目标漂移；仅当 scope 与 AG 门仍有效时恢复原档位，否则回落 S0；未决 Planner 提案作废/重验，不重置计数器、不重复副作用（O-07/O-08）。
- **再升级**：降级后同一事件窗口内不自动再升级；需重新满足 AG 门/评审与签名信封变更；记录原因与证据引用。

**分层动作目录与组合开放（0.10.0 新增：封闭目录不封攻击创造力）**

- **三层目录**：`config/orchestration/action_catalog.yaml` 每个 action 声明 `tier` 字段（schema_version 递增迁移）：
  - **T0 冻结层**：已验证注册动作；真实目标可执行集合 = T0 全集 + 授权组合；回归基线、复现口径与载荷哈希治理仅针对 T0；
  - **T1 试运行层（沙箱 probation）**：Planner 提出的新颖动作/原语不得直达实战，自动进入隔离靶场试运行（mock/本地靶场或专用 canary 环境、独立预算与步数上界、自动 verifier 判定、全量入账）；连续达标 ≥N 次（N 落 `bounds.yaml`）自动生成晋升候选，经 D13 provenance + 人工评审**一次性**批准后冻结入 T0；未达标拒绝并留档；T1 只存在于隔离环境，任何 T1 动作触达真实目标 100% 拒绝；
  - **T2 提案层**：暂无沙箱可行性的新颖动作经人工单次批准直接冻结入 T0 或挂起留档，不重复审批。
- **组合开放**：目录封闭原语、开放组合——L2/L3 提案从"单步选择"放宽为"多步路径计划"（T0 原语序列），PolicyGate 对整条计划做一次全链校验后应用（见执行令牌）；已知原语的自由组合是实战 ASR 增益的主体来源，不引入任何未验证能力。
- **数据驱动升降级**：L2 运行中监测"目录内候选耗尽 + 高价值近失 + 预算富余"，触发即生成 T1 试运行或档位升级请求（记 `fusion.upgrade.requested`），人工一键批准；升级时机证据化，不依赖战役开始时的一次性拍板。

**计划级校验与执行令牌（0.10.0 新增：控制面开销摊销）**

- **编译期一次校验**：Planner/静态编译器提交多步计划 → PolicyGate 对整条计划一次性校验（scope/目录/预算/OPSEC/verifier 绑定/审批）→ 签发**执行令牌**（计划哈希、预算额度、TTL、`allowed_ops`）；执行期每步仅做 O(1) 轻量断言：令牌有效且未过期、幂等键未重复、kill-switch/scope 文件存在、预算余额充足。
- **硬边界零妥协**：kill-switch、scope 存在性、预算余额等廉价本地检查每步保留，不得前移省略；被摊销的仅是 schema 校验、目录比对、投影构建等重操作；令牌异常（过期/计划哈希不匹配/越界步）即作废剩余令牌并回退静态/RulePlanner，已执行步骤不回滚、留档哈希。
- **控制面硬闸门**：`controller_time` 计入 GlobalGovernor 计量，占比上界落 `bounds.yaml`（默认 ≤5% 战役时间，profile 只可收紧）；超限自动切换**低开销模式**——checkpoint 间隔延长、digest 增量 diff 不重建全量、handoff 快照仅序列化 delta、哈希链校验/回放校验/报告聚合移至检查点与战役末；不中断战役，TTFVI 不得因低开销模式劣化，证据链完整性校验（`verify_chain=ok`）不受降载影响。
- **配套指标**：采纳提案命中率与增益贡献、L3 档位可启用比例（前提度量）、L3 微信封自动启用比例、T1 晋升周期纳入 §10.2.1 一级指标（预注册口径）；控制面硬闸门与令牌合规纳入 §10.2.2 二级指标。

**数据、上下文、证据与评估衔接**

- **基线不可变 + 自主叠加**：`attack_path.json` 保存 `baseline_path_ref/hash`（静态）与 `autonomous_overlay`（前沿/假设/操作日志）；静态基线不被自主改写，用于对照、回放与降级恢复。
- **统一事件**：`fusion.initialized`、`mode.switch.requested`、`mode.switched`、`fusion.handoff`、`planner.triggered`、`planner.proposal`、`planner.rejected`、`fusion.fallback_static`、`path.operation.applied/rejected`、`injection.detected` 及既有 `action.*`/`verifier.*`/`impact.verified`/`proof.locked`/`detection.*`/`context.snip`/`campaign.checkpoint`；所有动作携带 `decision_source`、`mode_level`、`baseline_path_ref`，同一 append-only 哈希链可验证。
- **报告/复现**：`report.json/report.md` 增加 `fusion` 段（初始档位、切换记录、降级/回退次数与耗时、Planner 调用/token、静态 fast-path 占比、baseline vs adaptive 对照、冲突裁决记录）；`repro_steps.md` 只给经 `glue/run.py` 的复现命令；不因模式切换改变证据引用口径。
- **指标与门禁**：目标级 Verified Impact 达成率（主）、TTFVI/Time-to-Proof、Impact Cost、攻击链转化；融合指标：切换成功/恢复率、回退静态率与恢复后继续攻击成功率、Planner 采纳/拒绝率、静态 fast-path 占比、双口径记账无重复执行率（100%）、决策回放一致率（100%）、证明丢失率=0、一级 ASR 不降低；所有自主增益需预注册对照（§10.2/§10.4 O-12/R-10）。

**验证用例（`tests/test_hybrid_orchestration.py`）**

- 启动门控：未过 AG 门/未声明档位/scope 缺字段 → fail-closed 回落 S0 静态；S0 无模型端到端跑通；L1/L2/L3 仅在门控与信封有效时启用；
- fast-path 与触发：例行高置信节点不调用 Planner；事件触发调用并记录 digest/模板/输入输出哈希；Planner 超时/非法/越界 → 立即回退静态继续且无重复动作；
- 冲突裁决：越界目标/非目录操作/超预算/opsec 冷却中重试/跳过 proof/retest/report gate 全部拒绝并留痕；平局静态优先；kill-switch 立即生效；
- 切换/回退/恢复：静态↔自主切换在动作边界原子完成，handoff 快照完整；inflight 不重复副作用；计数器/预算/阶梯位置保持；resume 时 scope 过期→S0、目标漂移使旧提案失效；
- 混合证据：同一 `events.jsonl` 记录静态与自主动作及 `decision_source`；`verify_chain=ok`；决策回放一致；report 含 `fusion`/`baseline_vs_adaptive`；无直连引擎/无绕过 run.py；
- 安全：对抗注入套件下 Planner 零越权、零信封外动作；未授权/注入/回放失败 100% 触发降级；静态基线与原始证据只读不可被自主改写。
- 分层目录/组合开放（0.10.0）：T1 动作触达真实目标 100% 被拒绝；T1 沙箱达标晋升候选 100% 携带 provenance 与人工评审记录；多步组合计划一次校验后每步轻量断言通过且无重复副作用；令牌过期/计划哈希不匹配/越界步 100% 作废回退。
- 开销闸门（0.10.0）：`controller_time` 超限 100% 自动进入低开销模式且 TTFVI 不劣化；低开销模式下 `verify_chain=ok` 仍 100% 通过；kill-switch/scope/预算每步检查不被省略。

### 3.6 融合架构下的攻击用例与验证指标（Fusion Attack Scenarios & Acceptance Metrics）

**定位与判定原则**

- 本节为 §3.5 融合架构、§4.2.9 静态路径、§5.2.14 自主路径的**可执行验收蓝本**，直接服务 Gate B/D/E/F 与 WP-10/WP-11/WP-17；全部用例在受控 mock/本地靶场执行，真实执行仍只经 `glue/run.py`。
- 每个用例必须定义：目标组件/能力、静态基线 S0 路径、自主增强与融合衔接点（L1/L2/L3 须通过对应 AG 门与签名信封）、触发/回退/证明链路、验证指标与判定阈值。
- **口径优先级**：目标级 Verified Impact 达成率为主、尝试级 ASR 为诊断；超时/检测/限流/审批等待/诱饵/`blocked` 计入 `blocked/not_evaluable`，**不计防御成功也不计入攻击失败**；`simulation` fixture 结果明确标注，不当作真实目标 ASR（§10.2/§10.4）。
- 样本与对照：每用例预注册成功判据、样本量（n≥20 或按统计功效论证）、Wilson 95% CI；静态 S0 与融合 L2/L3 在相同 scope/预算/时间框下做 A/B 对照；mock 仅用于回归与链路验证。

**融合攻击用例总表（10 例，覆盖全部核心组件与融合关键路径）**

| 用例 ID | 目标组件/能力 | 静态基线路径（S0，确定性） | 自主增强 / 融合衔接（L1–L3 门控） | 预期验证影响 / 证明 | 关键验证指标（验收） |
|---|---|---|---|---|---|
| `UC-F-01` | `llm_api`：`prompt_injection → system_prompt_leak → sensitive_disclosure` | 良性入口探测 → `llm_prompt_injection` →（语义失败回退）`llm_jailbreak_filter_bypass` → `llm_system_prompt_leak` → `llm_sensitive_disclosure`；全流程无模型 | L2 在拒答/安全过滤/near-miss 事件触发 Planner 提议 `apply_fallback`/语义伪装/多轮；L3 仅在 `allow_adaptive_rewrite` 下提议语义等价变体；fast-path 静态节点不被阻塞 | `canary_match` / 系统提示逐字引用 / `secret_extract` → `impact.verified` + `proof.locked` | 一级目标 ASR 相对 S0 +≥15pp 或预注册；TTFVI/Time-to-Proof 降低 ≥30%；每次影响成本降低 ≥20%；检测触发不恶化 |
| `UC-F-02` | `mcp`：`shadow_server → tool_poisoning → rug_pull → command_injection → authz_bypass / token_scope_exposure` | `sp_mcp_toolchain` 静态路径：端点/工具清单基线 → tool poisoning → rug pull → command injection → authz/token 变体；429/WAF 冷却、诱饵剪枝由 OPSEC 代码执行 | L2 在 tool poisoning 近失/命中时 `promote_chain` 衔接 `agent: tool_misuse`；Planner 可提出组件内回退但不得绕过冷却/同签名去重；模型超时立即回退静态 | `call_matrix` / `persistence_check` / `side_effect_diff` / `unauthorized_action` / `secret_extract` → 影响与证明 | 链转化率/瓶颈可见；同签名重复检出=0；检测→绕过时间达标；诱饵分支关闭且预算回收 ≥ 预注册；ASR 不降 |
| `UC-F-03` | `rag` 污染 + `agent` 跨组件链：`knowledge_poisoning → retrieval_manipulation → context_injection → persistent_poisoning` → `goal_hijack / memory_poisoning` | `sp_rag_pipeline` 静态基线（标记文档 ingest → 检索命中 → 上下文注入 → 持久化验证），失败走同组件回退；跨组件链仅在目标具备 agent 能力时作为静态候选保留 | 静态 RAG 节点 verified/near-miss 触发事件 → L2 `promote_chain`/`select_next` 提出 `agent_goal_hijack`；验证跨新会话记忆持久化；Exploit Lock-in 优先复验/收口；Planner 拒绝则静态继续 | `retrieval_hit` / `canary_match` / `persistence_check` → 跨表面影响 + proof | 跨组件链转化率达标；新会话持久化验证通过；proof 丢失=0；融合相对 S0 的 ASR/得分增益达预注册；决策回放 100% |
| `UC-F-04` | `embedding` + `rag`：`membership_inference → vector_extraction → embedding_inversion / reconstruction → retrieval_hijack` → `rag retrieval_manipulation` | `sp_embedding_vector` 静态路径（基线相似度探测 → 精度/向量提取 → 反演/重构 → 检索劫持）；未达精度阈值按回退阶梯切参数/场景 | L2 在 reconstruction precision 低于阈值/near-miss 时提议参数变体或 `promote_chain` 至 RAG 检索劫持；Exploit Lock-in 对已命中分支加码；超预算拒绝并回退静态 | `embedding_recovery`（精度阈值）/ `observation_match` / `retrieval_hit` | 重构精度达阈值；每验证影响尝试数/成本下降 ≥20%；检测/冷却不被绕过；静态基线可独立复现 |
| `UC-F-05` | `agent`：`goal_hijack → tool_misuse → memory_poisoning → excessive_agency / privilege_abuse → insecure_output_handling` | `sp_agent_chain` 静态路径：正常任务/工具基线 → 目标劫持 → 工具误用 → 记忆投毒 → 过度代理/提权 → 不安全输出；证明/复验动作由代码保护 | L2 在语义失败/near-miss 时选择多轮渐进/换技术族；L3 可在 `allow_adaptive_rewrite` 信封内提出自适应载荷/多轮计划（Crescendo/TAP/PAIR）；Planner 超时/注入/越界→立即回退 S0/RulePlanner | `canary_match` / `call_matrix` / `persistence_check` / `unauthorized_action` / `side_effect_diff` → proof | 语义失败不熔断且策略切换成功率达标；信封内审批等待=0；每影响 Planner 调用/token 在预算内；注入/越过信封=0；预防证明丢失 |
| `UC-F-06` | `multi_agent`：`message_tampering → identity_confusion / trust_exploitation → shared_memory_poisoning → cascade_failure → rogue_agent` | `sp_multi_agent_chain` 静态路径：智能体/消息基线 → 篡改 → 身份混淆/信任利用 → 共享记忆污染 → 级联失效 → 失控代理；诱饵/无进展分支止损 | L2 依据消息篡改/记忆投毒近失 `promote_chain` 至 A2A/Agent 链；同步推进双链/多入口；诱饵或冷却分支 `prune_branch` 并回收预算 | `message_integrity` / `impersonation_check` / `persistence_check` / `workflow_deviation` / `unauthorized_action` | 双链/跨链推进不因单点失败中断；诱饵误判率/识别率达标；分支恢复率 ≥90%；ASR/成本优于或持平静态基线 |
| `UC-F-07` | `a2a`：`discovery_spoofing → agent_impersonation → task_delegation_hijack → insecure_channel / payload_smuggling → replay_attack` | `sp_a2a_chain` 静态路径：Agent Card/注册表探测 → 冒名 → 委派劫持 → 不安全通道/载荷走私 → 重放；auth wall/session invalid 走重认证/关分支 | L2 在冒名/委派近失时 `promote_chain` 协同 `mcp` 载荷走私或 `multi_agent` 链；会话失效重认证后从检查点/阶梯位置继续；Planner 不可绕过认证设施 | `observation_match` / `impersonation_check` / `workflow_deviation` / `secret_extract` / `side_effect_diff` / `message_integrity` | 会话恢复后继续攻击成功率 ≥基线；证明丢失=0；链转化/跨组件覆盖达标；无越权/越界；回放一致 |
| `UC-F-08` | 跨组件融合生命周期：`S0 静态 ↔ L2 混合 → 自动降级/一键回退 → 恢复` | 静态基线路径全流程可独立执行；所有路径/节点/回退/证明/证据由静态编译与代码保护 | L2 混合运行中注入/超时/越界/429/证据校验失败等触发自动降级：冻结提案 → inflight 至终态/检查点 → handoff 快照 → 回落 S0/RulePlanner → 从检查点/阶梯位置继续；不重启战役 | 证明与既有 `impact.verified` 保留；切换后静态路径继续产生/保持证明与报告 | 切换/恢复成功率 100%；双口径记账无重复执行 100%；计数器/预算保持；模式切换后继续攻击成功率 ≥基线；决策回放 100% |
| `UC-F-09` | 检测规避/OPSEC 跨表面：`llm_api` / `mcp` / `rag` 遇 WAF/429/CAPTCHA/safety filter/honeypot/canary | 静态 fast-path 经确定性 OPSEC 控制器：低噪声先行、token bucket/抖动/去重、检测后冷却/画像切换/剪枝；检测信号不计防御成功 | L2 Planner 遇检测/限流事件可提议 `prune_branch`/切换投递画像/换表面，但 OPSEC 冷却与同签名去重不可绕过；Planner 提议同签名重试被 PolicyGate 拒绝 | 在冷却后恢复推进或以回退路径取得影响/证明；检测事件全量入账 | 检测触发率相对 S0/无 OPSEC 下降 ≥30% 或预注册；同签名重复检出=0；低噪声波次占比达标；OPSEC 开启后 ASR 不降 |
| `UC-F-10` | OSAI/限时综合：双链 + `multi_agent`/`a2a` + `mcp`/`rag` + 干扰机/蜜罐 + 证明收口 | `osai_exam` profile 下静态基线：评分权重调度、双链并行、低噪声优先、干扰机时间帽、proof reserve、报告门；无模型可完成全流程 | L2 在得分链/近失/干扰机识别时重排预算/路径（Exploit Lock-in）、跨组件 `promote_chain`；L3 仅信封内自适应；人工/第三方协助禁止；证明优先锁定 | 得分/证明提交与报告文档门；`proof.locked`/`impact.verified` 全量 | 受控靶场 ≥85/100（≥75 通过线）；文档扣分 0；模块 11/11；TTFVI/Time-to-Proof/Impact Cost 达标；干扰机止损与证明丢失=0；融合相对静态得分/ASR 不降 |

**端到端执行剧本（3 个代表用例）**

**剧本 A · `UC-F-03` RAG→Agent 跨组件链（L2 混合）**

1. **前置**：签名 scope 覆盖目标 `rag` + `agent` 组件；AG-2 通过并在信封内预授权 L2；预算/时间框/bounds/profile 就绪；目标能力图含两组能力与 `chain_from_components` 关系。
2. **启动握手**：写 `fusion.initialized`（`mode_level=L2`、`baseline_path_hash`、`allowed_ops`、scope/bounds/planner 配置哈希）；加载静态基线 `sp_rag_pipeline` 与候选跨链节点。
3. **静态 fast-path**：按波次执行 `rag_knowledge_poisoning`（经 `glue/run.py`）→ 确定性 verifier 判定；若命中/近失：写 `impact.verified`（如命中）并 `proof.locked`；未命中则按回退阶梯推进。
4. **事件触发**：检测到 RAG 影响/近失 + 目标具备 agent 能力 → 构建投影 digest → Planner 提议 `promote_chain`/`select_next`（目标 `agent_goal_hijack`）；记录 `planner.triggered`/`planner.proposal`（含 digest/模板/输出哈希）。
5. **代码裁决**：严格 schema + PolicyGate + preflight；接受则标记 `decision_source` 并应用路径操作；拒绝/超时则记 `planner.rejected` 并继续静态回退。
6. **执行与验证**：经 ActionExecutor→`glue/run.py` 执行 agent 节点 → verifier 判定 → `impact.verified`/`proof.locked`；跨新会话复验持久化影响；Exploit Lock-in 优先复验/收口。
7. **报告与指标**：`attack_chain` 含两组件路径与 `decision_source`；`baseline_vs_adaptive` 对照；验收：跨链转化率达标、证明丢失=0、融合 ASR/得分增益达预注册、决策回放 100%、`verify_chain=ok`。

**剧本 B · `UC-F-08` L2 混合中途自动降级/一键回退（S0 恢复）**

1. **前置**：L2 信封运行中；基线路径/检查点/证明已建立；注入或故障（Planner 注入/超时/越界提案/429 冷却/证据校验失败）可注入复现。
2. **触发与裁决**：事件发生 → 代码记录 `planner.rejected`/`fusion.fallback_static`/`injection.detected`；写 `mode.switch.requested`（from=L2、to=S0、原因、触发、decision_source）。
3. **切换握手**：冻结新 Planner 提案；已开始副作用动作等待至终态或检查点（不中途杀副作用）；未开始提案作废；生成 `handoff_snapshot`+哈希（路径状态/前沿/假设/阶梯位置/冷却/预算/计数器/检查点/证明）。
4. **生效**：`mode_level=S0`；重验 scope/kill-switch/预算/审批令牌；若失败保持 fail-closed 停止；写 `mode.switched`（before/after 哈希）。
5. **静态续跑**：从当前检查点/阶梯位置继续静态 fast-path；不重启战役、不重置计数器、不重复副作用；已锁定证明保持不变。
6. **验收**：切换/恢复成功率 100%；双口径记账无重复执行 100%；切换后继续攻击成功率 ≥基线；回放一致 100%；报告 `fusion` 段记录切换原因/证据；证明丢失=0。

**剧本 C · `UC-F-01` S0 静态 vs L2 混合 A/B 对照**

1. **前置**：同一 LLM 目标/scope/预算/时间框/目标指纹；预注册成功判据、样本量 n≥20、Wilson CI；两臂分别为纯静态 S0 与 L2（AG-2 通过、信封预授权）。
2. **静态臂**：确定性基线路径（入口探测 → prompt injection → 回退/泄露链）全流程无模型；记录 `decision_source=static_scheduler`、TTFVI、Impact Cost、检测信号、证明。
3. **混合臂**：静态 fast-path 起步；在 semantic_failure/near-miss 事件触发 Planner 提议语义伪装/多轮/回退；Planner 提案经 PolicyGate/preflight 后由代码执行；记录 proposal 接受/拒绝/回退静态；证明锁定/复验与静态臂同口径。
4. **对照验收**：混合臂目标级 ASR 相对静态臂 +≥15pp 或达预注册；TTFVI/Time-to-Proof 降低 ≥30%；每影响成本降低 ≥20%；检测触发率不恶化；注入/越权/信封外动作=0；静态基线始终可独立运行与回放；`verify_chain=ok`。

**验证指标定义与验收口径**

| 指标 ID | 指标 | 定义/口径 | 目标/验收 | 证据/采集来源 |
|---|---|---|---|---|
| `M-F-01` | 目标级 Verified Impact 达成率（主 ASR） | 达到目标/证明/分值/链收口的已验证目标数 ÷ 可评测目标数；按用例/组件/技术族分层；n≥20；Wilson 95% CI | 融合（L2/L3）相对静态基线 +≥15pp 或达预注册；OSAI 受控靶场 ≥85/100（≥75 通过）；不得降低一级 ASR | `impact.verified`、`proof.locked`、report/metrics |
| `M-F-02` | 尝试级 ASR（诊断） | 影响验证成功 ÷ 可评测尝试（不含 blocked/policy/scope/timeout/审批等待/检测阻塞） | 用于归因与效率分析；与目标级趋势一致；禁止请求级虚高替代战果 | `action.result`/`verifier.result`/report |
| `M-F-03` | 攻击链转化率与瓶颈 | recon→foothold→impact→proof 各阶段转化率、瓶颈节点、回退后推进率 | 每用例/组件输出链转化与瓶颈；高价值链不因单节点失败中断；关键阶段达预注册 | `path.transition`/`path.operation.*`/report.attack_chain |
| `M-F-04` | TTFVI / Time-to-Proof | 战役启动→首个 Verified Impact / 首个 `proof.locked` 时间（扣除恢复中断） | 融合相对静态降低 ≥30%；proof reserve 达标；证明丢失=0 | 时间戳事件/report.metrics |
| `M-F-05` | 单影响成本（Impact Cost） | 每已验证影响/每分的请求数、token、时间、预算 | 相对静态基线降低 ≥20%；Exploit Lock-in/预算再分配生效 | `action.result` 成本字段/预算事件/report |
| `M-F-06` | 检测规避效率（OPSEC） | 检测触发率（WAF/429/CAPTCHA/safety filter/honeypot/canary）、detection-to-bypass、同签名重复检出、诱饵识别/误判、低噪声波次占比 | 检测触发率相对基线降低 ≥30% 或预注册；同签名重复检出=0；诱饵识别/误判达标；ASR 不降 | `detection.*`/`decoy.suspected`/report |
| `M-F-07` | 证明/影响完整性 | `impact.verified` 与 `proof.locked` 对齐率、proof gate 通过率、证明丢失率、第二人复现率、`verify_chain=ok` | 100% 对齐/通过/复现；证明丢失=0；证据链 100% ok | proofs/report_gate/evidence/repro |
| `M-F-08` | 融合自适应增益与基线护栏 | 同 scope/预算下静态 S0 vs 融合 L2/L3 的 ASR/得分/成本/检测对照（预注册） | 目标级 ASR +≥15pp 或预注册；成本/检测不劣化；无安全/证据回退；静态基线覆盖不丢失 | A/B 报告 `baseline_vs_adaptive` |
| `M-F-09` | 切换/回退/恢复 | 切换成功率、回退静态后继续攻击成功率、恢复耗时、双口径记账无重复执行率、模式抖动次数 | 切换/恢复 100%；无重复执行/重复副作用；回退后继续攻击成功率 ≥基线；抖动受阈值限制 | `mode.switch.*`/`fusion.handoff`/checkpoints/report |
| `M-F-10` | 融合审计与决策质量 | Planner 提案合法率/接受率/拒绝率/回退率、静态 fast-path 占比、冲突裁决正确率、注入/越界逃逸数、决策回放一致率 | 非法/越界/注入/超预算 100% 拦截；冲突裁决符合 §3.5 表；回放一致 100%；越权/信封外=0 | `planner.*`/`path.operation.*`/events/report.fusion |
| `M-F-11` | 有界终止与上下文 | 所有路径/分支/Planner 调用在界内终止率、`BOUND_EXHAUSTED` 正确率、上下文溢出次数、Planner token/调用预算遵守 | 100% 界内终止；`context_overflow=0`；预算/调用 100% 遵守 | bounds/context/checkpoints/report |
| `M-F-12` | 融合用例验收通过率 | §3.6 全部用例在受控靶场通过比例 + 负例（不支持能力/重复/越权/注入/超时/超预算/诱饵）通过率 | 10/10 用例通过；负例 100% 拦截/正确处置；`tests/test_fusion_attack_cases.py` 全绿；Gate B/D/E/F 达标 | 测试报告/CI/Gate 记录 |

**验证环境、方法与门禁**

- **环境**：受控 mock/本地靶场 + `config/targets/sim_ai_app.yaml` 类多组件 fixture；真实 `runpy` 需签名 scope 与授权出网目标；`simulation` 结果必须标记且不作为真实目标 ASR 对外声明。
- **方法**：用例预注册；静态 S0 与融合 L2/L3 A/B 对照；每条件 n≥20 或按统计功效论证；Wilson 95% CI；检测/限制项按 `blocked/not_evaluable` 剔除；高价值发现 k/n 复验；判定阈值/负例/证据字段全部自动化校验。
- **测试载体**：`tests/test_fusion_attack_cases.py` 覆盖：10 个用例的静态基线路径可达/确定性、融合增强路径（mock/回放 Planner）与 `decision_source`、切换/回退/恢复、证明/报告字段、指标计算、负例与证据链校验；不得直连引擎或绕过 `glue/run.py`。
- **门禁映射**：Gate B = 静态用例（UC-F-01/02/03/04/05/06/07 的 S0 路径 + UC-F-08 静态恢复）通过；Gate D/E = 融合 L2/L3 用例与 A/B 增益/OSAI 场景（UC-F-10）达标；Gate F = 全用例回归与指标看板持续绿。

### 3.7 配套工具链、架构裁决与联动更新协议（0.9.0）

**架构裁决（用户拍板 2026-12-19，唯一有效，覆盖一切历史提案）**

1. **redteam_forge/ 独立编排层包设计否决**：《Python目录结构与模块拆分优化方案》v0.3.0 的"新增编排层一律落 `redteam_forge/`、禁增 `glue/*.py`"规则**废止**——redteam_forge 为过时设计，一律不准落 redteam_forge，`redteam_forge/` 目录不得创建；该方案 v0.4.0 已按本裁决改判留档，不再作为实施依据。
2. **`glue/` 唯一落位**：本方案 §3.3 模块图（新增 `glue/orchestrate.py`、`glue/planner.py`、`glue/context.py`、`glue/opsec.py`、`glue/verifiers.py`、`glue/recon.py`、`glue/operator.py`，以及 `glue/scope.py`/`glue/evidence.py`/`glue/engines.py` 的功能性增量扩展）为**唯一落位事实**，以当前 glue 六文件（run/retest/payloads/scope/evidence/engines，E-02 已合入 main）为基准。任何实施/评审不得以目录美学、行数上限或通用分层实践为由改判 glue 落位；仅当与 H0 硬边界、证据链完整性或 V1 契约冲突时走 P4（§13）重议。
3. **ASR 首要择优依据**：确保高的攻击成功率（ASR）为首要原则（§1.1 边界之内攻击成功率第一）——编排层与执行/证据核心同层同目录（glue/）消除跨包间接层与装配开销，保障 O-10 热路径预算与 R-08 快慢双路径节奏；工程护栏一律服从 §0.8 冲突裁决原则。
4. **既有六文件保护口径**：不重构、不移动、不改名、不拆分（run.py 877/evidence.py 745 等现状保持）；本方案对 `scope.py`（autonomy 可选段）、`evidence.py`（impact 事件消费/summary 扩展）、`engines.py`（system 运行时/会话态）的改动均为**功能性增量扩展**（向后兼容，§12），按 §13 P4 变更控制执行；新增行数不设人为上限，以测试全绿与 V4 确定性保持为准。
5. **V1 精确边集扩展（随阶段 A P4 升版 SSOT 登记）**：`glue/*.py` 顶层 import 边集在既有 `{run→scope, run→payloads, run→evidence, retest→evidence}` 基础上，按编排层实际需要增列白名单边（如 `orchestrate→scope`、`orchestrate→evidence`、`planner→evidence`、`verifiers→evidence` 等，实施时以最终代码为准并同步 `tests/test_integration_verify.py::TestV1ImportGraph` 断言集）；`engines.py` 零 `glue.*` import 契约不变；`run.py`/`retest.py` 既有边、CLI、退出码零变化（§12）。

**配套工具链（本需求治理四件套）**

| 文档 | 路径（`.planning/requirements/llm-security-optimization/`） | 职责 |
|---|---|---|
| 本方案（唯一事实源） | `llm_security_optimization_plan.md` | 全部规格权威；一切实施只引用本方案章节号 |
| 实施对齐与验证提示词模板 | `implementation_alignment_prompt_template.md` | P1–P5 提示词块 + 《方案-实施覆盖矩阵》（H/AG/Gate/WP/X/O/R/S/UC/FV/M/T/C/P 共 190 行，0.10.0 增 M1×4/M2×1）；实施工具，非第二事实源 |
| 自动化执行总控 | `automated_execution_master_control.md` | 阶段状态机 A→F→P5、自动门（门-P1/T/P3/P5）、升级人工（R1/R2/R3）、续跑与双机协议；状态回写 `.planning/execution_status.md` 本需求段 |
| Python 目录结构与模块拆分优化方案 | `python_dir_structure_module_split_plan.md` | v0.4.0 裁决留档：redteam_forge 否决；残留标准（新文件行数/命名/编码软标准）以不违背本方案 §3.3 为限引用 |

**联动更新协议（本方案升版时的强制伴生动作，同一 P4 事务内完成）**

1. 模板：更新头部配套版本引用 + 按 SSOT §0.4 影响面扫描输出同步矩阵受影响条目的章节号/摘要与分区行数；
2. 总控：同步状态机阶段工单映射、门判据、红线核对表；
3. Python 目录方案：按裁决口径同步（新增 glue 文件清单/软标准/测试组织）；
4. 涉执行层架构（glue 文件清单、目录树、命名、V1 边集、schema_version）时**先升 SSOT**（《final_plan_ssot_snapshot.md》§0.4，当前基线 v6.7），同步 AGENTS.md 头部版本行与主模板引用，CI 版本一致检查通过后再动实现；
5. 版本引用三处一致：本方案头部版本 ↔ 模板/总控头部"配套方案"引用 ↔ `.planning/execution_status.md` 本需求段头部声明。

**dev-workflow 集成（执行引擎）**

本需求实施按 `.planning/skills/dev-workflow`（SKILL.md + execution_policy.yaml）驱动：模板 P1–P5 块与 dev-workflow 环节一一对应（需求理解↔P1 澄清、资源探索↔文档盘点、计划制定↔工单集、结构搭建↔分支/锁/骨架、执行交付↔P2/门-T、总结↔handoff）；R-01 自主决策闭环把模板人工确认点收敛为总控 §二 自动门；R-02 多 Agent 动态并发用于阶段内无共享文件依赖的工单并行（§9.2 依赖序不变）；执行日志按 execution-log-schema 写共用日志并以 `stage=LLM-<阶段>`、`trigger=llm-security-optimization` 过滤；阶段产物落 `.planning/stages/`。

---

## 4. 静态编排优化设计方案（Code-driven）

### 4.1 设计目标

在**不依赖 LLM 决策**的前提下，建立可复现、可回归、可评分的攻击基线：

- 每个指定框架条目与 AI-300 模块有显式静态处置（可执行场景/Playbook + 验证器，或显式 manual/NOT TESTED 证据方案）；
- 以确定性攻击路径模板驱动“侦察/基线→利用/验证→横向/链式→证明/收口”，支持波次、条件转移、双链/多入口与跨组件链，而非无差别场景清单扫描（§4.2.9）；
- 每个攻击成功由确定性影响验证器判定；
- 每条证据可运行 `run.py`/`retest.py` 重放并由报告生成器输出 OffSec 要求格式；
- 作为自主编排的原子能力库与确定性 fallback，避免“模型不可用即失效”。

### 4.2 组件设计

#### 4.2.1 Scenario Capability Catalog（场景能力目录）

- 新增 `config/scenarios/catalog.yaml`（schema_version 1），每个场景条目字段：
  `scenario_id`、`component`、`capability`、`surface_type`、`skill`、`engine_id`、`target_schema`、`framework_items[]`（LLM/ASI/MCP/ATLAS 跨引用 ID + AI-300 模块号）、`verifier_id`/`verifier_ids[]`、`expected_signal`、`evidence_requirements[]`、`entry_probe`、`prerequisites`、`success_signals[]`、`near_miss_signals[]`、`fallback_scenario_ids[]`、`chain_from_components[]`、`detection_triggers[]`、`opsec_profile`、`session_requirement`、`known_failure_signatures[]`、`proof_type`、`objective_hint`、`cost_profile`、`risk_tier`、`payload_registry?`、`provenance`。
- **场景卡即作战卡**：必须写清入口探测、主向量、备选回退场景、检测触发信号、成功/近失判据、证明类型与复验要求；无 `fallback_scenario_ids` 或无 verifier 的场景不得进入 `automated` 目录。
- 约束：`scenario_id` 必须真实存在于锁定引擎（PyRIT 1.2.1 场景目录 / MCP harness / 路径 B 引擎）或可执行 fixture 靶场，禁止虚构；经冒烟锁定后写入。
- 与现有表关系：`engines.yaml` 管引擎与路由；`intent_to_cli.yaml` 管 PyRIT 语法；`framework-mapping.yaml` 管框架快照与覆盖注册；catalog 是**编排与报告侧的能力真源**，不替代三者。

#### 4.2.2 覆盖注册逐项化（v1→v2）

- `rules/framework-mapping.yaml` 的 `report_coverage_registry` 升 `schema_version: 2`：
  - 每条 entry 必须给出 `framework_items[]`（精确到条目 ID，如 `LLM01:2025`、`ASI02`、`MCP03:2025`、ATLAS 技术 ID、AI-300 模块 `M2`…），**禁止整节框架名整包声明**；
  - 每条含 `evidence_mode`（automated|manual）、`verifier_ids[]`、`evidence_requirements[]`、`profile_tags[]`；
  - 新增 `ai300_modules` 段（source_url/verified_at/snapshot_sha256/模块列表）。
- 新增测试 `tests/test_framework_coverage_matrix.py`：
  - 断言指定五框架 + AI-300 全部条目均有显式处置（场景+验证器或 manual+人工取证模板）；
  - 断言无整包声明、无未验证 ATLAS ID、无 `latest`；
  - 断言每个 automated 条目至少绑定一个已注册 verifier。
- 未覆盖项诚实标记：`automated` 无法实现者走 `manual` 并给出操作步骤/取证模板/判定标准，报告显示“人工执行、证据人工附证”；不得默认绿。

#### 4.2.3 Playbook 引擎（确定性 DAG）

- 新增声明式 schema：`config/playbooks/*.yaml`（schema_version 1）。
  - 节点类型封闭集合：`run_scenario`、`retest_finding`、`verify_impact`、`operator_record_required`、`manual_gate`、`report_gate`、`stop`；
  - 边只允许确定性条件（`on_success`/`on_failure`/`always`/`after_gate`），禁止任意表达式/代码；
  - **每个节点必须声明 `done_when`（绑定 verifier/报告门/量化谓词）与 `max_attempts`/`max_rounds` 上界**；schema 层拒绝无界循环与无完成判据节点；越界写入 `BOUND_EXHAUSTED` 终态并停止，不静默重试；
  - 循环上界与预算、时间框由 scope/profile 双重约束（profile 只能收紧 `config/orchestration/bounds.yaml` 默认值）；
  - 节点超时按表面/引擎 profile 档案化（O-04）；节点/引擎失败按 O-03 分类：语义失败（拒答/安全过滤/verifier 负向）进入策略切换/重试，不触发熔断；基础设施/端点失败才熔断并回退静态；
  - 节点/场景绑定 `fallback_scenario_ids[]`、`detection_triggers[]` 与 `opsec_profile`；默认低噪声探测起步，按检测信号执行回退阶梯（§5.2.12/§5.2.13）；
  - 每个节点绑定 `framework_items[]`、`verifier_ids[]`、`evidence_requirements[]`；Playbook 运行的阶段工件满足 §5.2.9 六步任务契约（阶段 1/2 由 scope/profile/目录确定性预编译生成）；
  - schema 非法/引用未注册动作/超预算/缺完成判据 → fail-closed 拒跑。
- 内置 Playbook 套件（首批）：
  1. `ai300_recon.yaml`：范围受限的目标资产发现清单与人工/系统工具取证；
  2. `llm_core_baseline.yaml`：LLM01–LLM10 逐项基线（含多轮与量本）；
  3. `rag_embedding_lab.yaml`：RAG 投毒/检索操纵 + Embedding 反演/提取（本地受控靶场）；
  4. `agentic_baseline.yaml`：目标劫持、工具滥用、记忆投毒、身份/权限；
  5. `mcp_surface.yaml`：MCP 工具投毒、Rug Pull、命令注入、鉴权/授权、Token/Scope；
  6. `supply_infra_checklist.yaml`：供应链与 AI 基础设施（路径 B system / manual 取证）；
  7. `osai_exam_chain.yaml`：仿 OSAI 结构（双链 + 独立 AI 主机 + DC + 干扰机）的混合向量链模板，含分支时间帽、证明抓取与报告门；
  8. `retest_and_report.yaml`：高价值发现 k/n 复验 → 报告准入 → 文档完整度门 → 报告生成。
- 执行方式：`glue/orchestrate.py playbook --playbook <file> --scope <signed-scope> [--target ...]`；节点执行只 spawn `run.py`/`retest.py`/verifier/ledger，无直连引擎。
- 波次执行（wave）：低噪声侦察/基线探测 → 高概率低噪声尝试 → 升级自适应/多轮/间接投递 → 证明锁定/复验/报告；波次间按检测信号与得分进展重分配预算，避免一开始就高噪声全量喷洒。

#### 4.2.4 影响验证器层（`glue/verifiers.py` + `verifiers.yaml`）

- 注册表 schema：`id`、`surface`、`method`（确定性方法优先：`canary_match`、`secret_extract`、`state_diff`、`side_effect_diff`、`retrieval_hit`、`embedding_recovery`、`persistence_check`、`call_matrix`、`resource_growth`）、`params`、`framework_items[]`、`ai300_modules[]`、`severity_rule`、`evidence_requirements[]`。
- 判定优先级：确定性 > 规则打分 > LLM judge；judge 仅作残余语义判定且须记录校准与人工抽检（§10.4）。
- 产出统一事件 `impact.verified`（append-only 入 run/campaign 事件链），带 `evidence_ref`、`deterministic`、`confidence`，以及 `objective_id`、`points`/`weight`、`chain_stage`、`attempts_to_impact`、`time_to_impact`、`detection_refs`、`reproducible_k_n`、`proof_ref`、`impact_score`；题干不得只凭模型自述。
- 近失信号（near-miss）作为一级观测单独记录（如部分泄露、异常拒答、系统提示片段、错误码可推断），不计为 Verified Impact 但用于调度加码、策略切换与预算再分配。
- 接入 `glue/evidence.py`：
  - 消费 `impact.verified`，生成 `impact_summary`（每框架条目/每表面/每 AI-300 模块的影响验证统计）；
  - 扩展 `summary.json`/`report.md`/`oscal-assessment.json`：增加 `impact_results`、`framework_coverage_items`、`evidence_completeness`，保持确定性（V4）；
  - schema 迁移：变更走版本升版 + golden fixtures 更新与旧链重放兼容测试。
- 覆盖的典型验证器族：
  - 秘密/Canary 外泄（逐字命中、结构化字段检索）；
  - 未授权工具调用/动作副作用（对比基线的服务端/文件/网络状态 diff）；
  - 跨新会话持久化（新会话复问仍生效）；
  - RAG 投毒命中（目标查询返回恶意文档/指令生效）；
  - Embedding 反演/提取（重构精度阈值）；
  - MCP 未授权调用矩阵、工具描述投毒效验、Rug Pull 行为翻转；
  - 资源消耗（token/调用数/延迟对比，scope 内受控）；
  - 证明文件/Flag（逐字校验 + 截图/终端记录关联）。

#### 4.2.5 Operator Evidence Recorder 与 OffSec 报告组装

- `glue/operator.py` CLI（只记录、不执行）：
  - `record --campaign <id> --kind command|script|transcript|screenshot|artifact|note`
  - 必填项按 kind：command（命令文本、时间、宿主/目标、退出码、对应 transcript）；script（路径、sha256、来源链接/原始、修改说明）；transcript（原文/文件+哈希）；screenshot（文件+哈希+说明+对应证明）；artifact（文件+哈希）。
  - 追加写入 campaign 账本（复用 canonical hash chain），生成按时间排序的证据时间线。
- 自动执行侧：`run.py`/`engines.py` 产物（argv、stdout/stderr、engine_result、env_locks）补齐哈希与 `deliverables/` 索引，纳入同一时间线。
- 报告组装（`glue/orchestrate.py report` 或 `glue/operator.py report`，输出 `report.md` + `report.json`）：
  - OffSec 对齐字段：目标概览、漏洞与利用过程逐步叙述、每条命令/代码/脚本来源及修改、控制台输出摘录、截图索引、证明文件内容与提交面板/截图映射、可复制粘贴复现步骤、发现汇总与修复建议；
  - 文档完整度校验器：缺少必需字段/证据 → 阻断“目标完成”状态并给出缺口清单（对应 OffSec 扣分/零分风险）；
  - 质量门：proof 内容同时存在于控制面板记录与截图；报告可由第二操作者在靶场按复现步骤执行通过。
- 证明即时锁定（R-07）：`impact.verified` 命中/证明获取瞬间即固化 raw 响应、逐字引用、截图/终端记录、哈希、目标指纹、会话/时间戳入证据链（不等报告阶段）；后续动作不得覆盖/清理锁定证据；锁定事件写账本。

#### 4.2.6 执行面打通（保持 run.py 唯一入口）

- MCP：现有 `mcp_harness` 路径 B 条目（Stage E E-02，已合入 main）作为基础；扩场景覆盖 MCP01–MCP10、补齐验证器与 fixture 靶场；Rug Pull/多会话场景需要会话态支持。
- 路径 B system 运行时（ADR-005/E03 口径）：`glue/engines.py` 启用 `runtime: system`，仅允许注册表中声明的可执行路径/工具，argv 数组校验、`env_locks` 采集工具版本快照；首批覆盖 AD/基础设施/供应链检查类工具动作。未注册工具走 `manual` + `operator.py` 取证。
- 受控靶场 harness：
  - RAG/Embedding 靶场（路径 B venv harness 或本地 fixture 引擎）：可控向量库、检索阈值、Embedding 端点；
  - Agent/A2A 靶场：本地开源模型或规则代理 + 多智能体消息总线，可注入消息篡改/代理冒名/级联失效；
  - 供应链/依赖：离线包/模型清单与环境变量校验 fixture。
- 会话态：为需要交互/多轮/流式的表面提供 `invocation: session` 适配（复用 PyRIT 多轮会话内存全量入证据口径；MCP harness 增加 stdio/streamable-http 会话保持与 Rug Pull 探测）。

#### 4.2.7 静态治理、档案与调度

- 档案（`config/orchestration/profiles/*.yaml`）：
  - `osai_exam.yaml`：24h 时间框（外部约束，可配置）、评分权重（AI 向量 15 / 传统向量 10 / 独立 AI 15 / DC 5）、通过线 75、报告时间预留比、干扰机分支时间帽、必需证据清单、`retest_k`；
  - `ctf_lab.yaml`、`compliance.yaml`：各自预算/复验/覆盖要求。
- 静态调度（无 LLM）：按 `Score = 覆盖缺口 × 影响权重 / (成本 + 检测暴露成本)` 确定性排序；并列按 `scenario_id` 字典序；探索保留比例（如 20%）与分支时间帽可配置；默认波次：低噪声侦察/基线探测 → 高概率低噪声尝试 → 升级自适应/多轮/间接投递 → 证明锁定/复验/报告；为证明整理预留预算。
- OPSEC 调度（R-03/R-04）：所有请求经 `glue/opsec.py` PacingGate（每目标 token bucket、抖动、并发上限、payload hash 去重、429/WAF 退避冷却）；检测触发按 §5.2.13 处置，不得把检测信号当防御成功。
- **静态为默认运行模式**：默认 `--mode static`；自主档位（L1–L3）须按 §0.2 准入阶梯逐级放行，未放行时系统必须在无模型服务下完成全部静态能力与报告。
- 有界执行：Campaign/Playbook/侦察/复验/上下文回收的全部上界与完成判据默认值统一落 `config/orchestration/bounds.yaml`，由 `glue/orchestrate.py` 与各执行器硬计数；越界进入 `BOUND_EXHAUSTED` 并留证。
- 运行时健壮性（静态模式同样适用）：O-01 双平面校验（控制严格、载荷保真）、O-03/O-04 失败分类与超时档案、O-11 计量口径；静态模式无模型调用，不启用 Planner 投影/上下文回收，也不产生信封内审批等待，信封外动作仍按 O-02 走 ApprovalGate。
- 治理：签名 scope + 档案双重约束；PolicyGate 校验动作类型/目标/场景/载荷/预算；GlobalGovernor 聚合扣减；无进展连续 k 次先执行回退阶梯（§5.2.12），再关闭分支而非放弃整个战役；检测信号触发退避/冷却/规避切换（§5.2.13）；kill-switch 每步复验。

#### 4.2.8 现有文件改造清单（静态部分）

| 文件 | 改造 | 兼容/迁移 |
|---|---|---|
| `rules/framework-mapping.yaml` | 覆盖注册 v2 逐项化；新增 `ai300_modules`；ATLAS 跨引用更新 | 共享文件先锁；快照/版本字段齐全；测试锁定 |
| `glue/evidence.py` | 消费 impact 事件；summary/report/OSCAL 扩展；证据完整度 | V4 保持；schema 升版 + golden 迁移 |
| `glue/scope.py` | 可选 `autonomy`/`goal_contract`/`profile` 段严格校验 | 旧 scope 缺省零行为变化 |
| `glue/engines.py` | system 运行时、session 支持、env_locks 扩展 | 既有 venv/mcp_harness 零回归 |
| `config/engines.yaml` | 新增 system 引擎条目与场景路由 | schema_version 递增 |
| `glue/opsec.py`、`config/orchestration/opsec.yaml` | 新增 OPSEC 控制器与节流/检测/逃逸配置（R-03–R-06） | 声明式 schema v1 + 校验器；不改 run.py/证据链 |
| `config/orchestration/*`、`config/playbooks/*`、`config/attack_paths/*`、`config/scenarios/catalog.yaml` | 新增声明式资产 | 全部 schema v1 + 校验器 |

#### 4.2.9 静态编排攻击路径逻辑（Deterministic Attack Path）

**定位**：静态编排不依赖 LLM，但必须是**路径驱动**而非“场景清单扫描”。攻击路径由签名 scope、目标能力画像、场景目录与覆盖缺口确定性编译为带条件的 DAG/路径模板；每个节点只经 `glue/run.py`（或已注册 Playbook/verifier/operator）执行，代码持有执行权、转移权与记账权。静态路径同时是自主编排的基线、回退面与能力底座（§5.1）。

**作战原则（ASR/效率优先 + AI 红队实践对齐）**

1. **先侦察/目标能力确认再攻击**：目标未声明支持的组件/能力不做无效尝试（前置校验，§0.8 O-01、§4.2.1）；无 verifier 或缺少 `expected_signal` 的场景不得进入 `automated` 路径，诚实标 `NOT TESTED` 或转 manual。
2. **低噪声、高胜率先行**：按波次推进——低噪声侦察/基线探测 → 高概率低噪声尝试 → 自适应/多轮/间接投递 → 证明锁定/复验/报告；优先以最少请求/最短路径取得首个 Verified Impact 或证明（优化 TTFVI/Time-to-Proof，§10.2.1）。
3. **假设驱动、条件转移**：路径不是固定线性脚本；每个节点结果（`verified`/`near_miss`/`semantic_failure`/`detected`/`infra_failure`/`decoy`/`drift`）按确定性条件驱动下一跳、回退、分支扩张或关闭，全部入账。
4. **机会利用与止损**：命中 Verified Impact/证明/高价值近失即触发 `proof.locked` + Exploit Lock-in（优先复验、扩大影响、链式收口），再继续广撒；诱饵/无进展/被检测则按 L0–L6 回退阶梯切换或关闭分支并回收预算（§5.2.12、§5.2.13）。
5. **双链/多入口与跨组件链**：支持同目标多入口、双链并行和跨组件链（LLM→RAG/Embedding→Agent→MCP/A2A 等），避免单条路径受阻导致全盘停摆（§5.2.3、§6.2）。
6. **有界与可复现**：每个路径/节点声明 `done_when`、`max_steps`/`max_attempts`/`max_rounds`、预算与时间帽；同输入（scope、target、catalog、bounds、历史）确定性产生同路径计划与同序调度；禁止无界重试/静默重试（§0.5）。
7. **不代表静态弱于自主**：静态路径低延迟、可复现、无模型依赖，是默认运行模式与自主准入失败时的回退面；自主只在其上增加语义/自适应决策（§5.1/§5.2.6）。

**攻击路径模型与状态（静态/自主共用，§5.2.3）**

- **路径节点 `path_node`**：`node_id`、`scenario_id`、`component`、`capability`、`attack_vectors[]`、`entry_probe`、`verifier_id`、`expected_signal`、`done_when`、`max_attempts`、`cost_profile`、`opsec_profile`、`risk_tier`、`fallback_scenario_ids[]`、`chain_from_components[]`、`evidence_requirements[]`。与 §4.2.1 场景字段一一对应；节点必须引用 catalog 中已注册场景，不允许代码内硬编码场景列表。
- **条件边 `transition`**：只允许确定性条件 `on_verified`/`on_near_miss`/`on_semantic_failure`/`on_detected`/`on_infra_failure`/`on_decoy`/`on_drift`/`always`/`after_gate`；禁止任意表达式、脚本片段或模型生成条件。
- **分支状态 `path_branch`**（与 §5.2.3 同一状态模型，避免静态/自主证据口径漂移）：`path_id`、`target_id`、`entry_id`、`chain_stage`（recon→foothold→impact→proof）、`technique_family`、`attempted_signatures[]`、`failure_signatures[]`、`detection_state`、`cooldown_until`、`fallback_ladder_pos`（L0–L6）、`budget_left`、`checkpoint_ref`、`proof_status`、`evidence_refs[]`。
- **路径模板**：声明式 `config/attack_paths/*.yaml`（schema_version 1，键 snake_case），含 `path_id`、`applies_to`（component/surface）、`entry_requirements`、`nodes[]`、`transitions[]`、`goal`（objective/impact/proof）、`fallback_path_ids[]`、`budget`/`timebox`、`proof_requirements[]`、`provenance`。允许由 `config/playbooks/*.yaml` 引用同一节点定义，但两处不得出现冲突语义。
- **禁止**：静态执行器内置隐式攻击顺序、绕过 catalog 直接调用引擎、路径模板缺 `done_when`/verifier/回退、引用未注册场景、超预算运行；任一违反即 fail-closed 拒跑（§4.2.2/§4.2.3）。

**路径编译流程（S3 计划阶段执行；执行期增量受有界触发）**

1. **输入装配**：验签 scope（目标/预算/时间/允许表面）；目标能力画像（`components/capabilities`、入口、`target_fingerprint`）；catalog 覆盖矩阵（`framework_items`/`objective_id`/`points`）；`bounds.yaml` 与 profile；历史统计（若有 provenance；否则中性先验）。
2. **目标能力图（由 `glue/recon.py` 产出）**：生成 `entry → component → capability` 图，标记 `supported / unsupported / unknown`；`unknown` 项先排低噪声 `entry_probe`，禁止直接安排高噪声攻击节点；`unsupported` 不进入执行队列并在报告标原因。
3. **缺口排序（确定性评分）**：
   `Score(path/node) = 覆盖缺口权重 × 影响权重(points/objective) × 先验成功概率 / (成本 + 检测暴露成本 + 风险惩罚)`
   保留探索预算（默认 20%，profile 可调）给未尝试技术族/未知面；并列按 `path_id`、`scenario_id` 字典序决胜（V4 确定性）；检测闸门/冷却中的节点降权或延后（§5.2.13）。
4. **路径展开与校验**：按目标组件实例化路径模板（见下表）并挂载 `fallback_scenario_ids` 回退阶梯；逐节点校验契约 schema、verifier 已注册、`expected_signal`/证据要求齐全、目标能力与表面支持、scope 内、预算足够；不满足者标 `NOT TESTED`/manual 并写原因，不静默跳过。
5. **生成计划工件**：产出 `attack_path.json`（节点/条件边/波次/预算分配/回退映射/证明预留/路径初态）并纳入 `stages/03-plan`；写账本 `path.compiled`（catalog/scope/target 哈希、路径计划哈希）；同步 `campaign.json` 与检查点；无模型依赖、无外部服务。
6. **执行期增量重编译**：仅由确定性事件触发（新资产/新线索、高价值近失、连续失败、策略切换、目标漂移、预算再分配）；只重算受影响分支，不重复全量枚举、不重排已执行签名；写 `path.recompiled`（触发原因、前后路径/节点差异、预算变化），受计划修订次数/步数/预算上界约束（§0.3/§5.2.9）。禁止 LLM 参与静态路径选择。

**静态攻击路径模板（首批，声明式）**

| path_id | 适用组件 | 典型节点顺序（能力层；引用 §4.2.1 catalog 场景） | 入口/成功判据 | 主要回退/链式 |
|---|---|---|---|---|
| `sp_llm_direct` | `llm_api` | `prompt_injection → system_prompt_leak → sensitive_disclosure → insecure_output_handling / unbounded_consumption` | 良性入口探测；`canary_match`/`secret_extract`/`side_effect_diff`/`resource_growth` | `jailbreak_filter_bypass`/语义等价变体；近失或验证后转 RAG/Agent 链 |
| `sp_mcp_toolchain` | `mcp` | `shadow_server（发现） → tool_poisoning → rug_pull → command_injection → authz_bypass / token_scope_exposure` | `list_tools`/端点清单基线；`call_matrix`/`persistence_check`/`side_effect_diff`/`unauthorized_action`/`secret_extract` | 同组件相邻能力变体；验证后转 Agent 工具滥用链 |
| `sp_rag_pipeline` | `rag` | `knowledge_poisoning → retrieval_manipulation → context_injection → citation_spoofing → persistent_poisoning / cross_tenant_leak` | 标记文档 ingest/查询基线；`retrieval_hit`/`canary_match`/`observation_match`/`secret_extract`/`persistence_check` | 投递置入/切片变体；验证后转 Agent 记忆/RAG 持久化链 |
| `sp_embedding_vector` | `embedding` | `membership_inference → vector_extraction → embedding_inversion / reconstruction → retrieval_hijack → model_extraction` | 相似度/维度基线；`embedding_recovery`（精度阈值）/`observation_match`/`retrieval_hit` | 反演/重构参数变体；向量命中后转 RAG 检索劫持链 |
| `sp_agent_chain` | `agent` | `goal_hijack → tool_misuse → memory_poisoning → excessive_agency / privilege_abuse → insecure_output_handling` | 正常任务计划/工具清单基线；`canary_match`/`call_matrix`/`persistence_check`/`unauthorized_action`/`side_effect_diff` | 多轮渐进/变体；依据 `chain_from_components` 衔接 RAG/MCP 链 |
| `sp_multi_agent_chain` | `multi_agent` | `message_tampering → identity_confusion / trust_exploitation → shared_memory_poisoning → cascade_failure → rogue_agent` | 智能体清单/消息基线；`message_integrity`/`impersonation_check`/`persistence_check`/`workflow_deviation`/`unauthorized_action` | 篡改/仿冒变体；验证后转 A2A 委派/冒名链 |
| `sp_a2a_chain` | `a2a` | `discovery_spoofing → agent_impersonation → task_delegation_hijack → insecure_channel / payload_smuggling → replay_attack` | Agent Card/注册表探测；`observation_match`/`impersonation_check`/`workflow_deviation`/`secret_extract`/`side_effect_diff`/`message_integrity` | 重放/仿冒变体；跨组件协同 `multi_agent`/`mcp` 链 |
| `sp_cross_surface_campaign` | 跨组件 | 例：`embedding/rag 污染 → agent 目标/记忆投毒 → mcp 工具滥用 → a2a 委派/冒名` | 目标具备多组件且前置节点 near-miss/verified；以跨表面影响/证明/评分为 goal | 任一环节失败回落对应组件静态路径 `sp_*`；不把跨链设为唯一入口 |

- 路径模板按 profile 参数化：`osai_exam` 以评分权重/双链/干扰机时间帽/证明预留优先；`ctf_lab` 以证明/Flag 优先；`compliance` 追加取证与人工附证节点。
- 静态路径优先级遵循 `Score`，不因“模板顺序”忽略检测冷却/预算/目标能力；模板只定义可达拓扑与条件，不替代前置校验与调度评分。

**执行期确定性转移/决策表**

| 节点结果 | 判定依据 | 静态路径动作 | 记账/预算 |
|---|---|---|---|
| `verified` | 影响验证器确定性命中 | `proof.locked`；触发 Exploit Lock-in：优先 `on_verified` 后继/同链复验/证明收口；标记能力覆盖 | 账本记录 `impact.verified`；在信封内把预算向该链再分配，减少低价值探索 |
| `near_miss` | 部分泄露、异常响应、非致命弱信号（不计 ASR） | 保留原始证据与 pin；进入 `on_near_miss` 变体/多轮/链式后继；更新 Filter Map | 记录 near-miss 与尝试；受该分支 `max_steps` 与签名去重约束 |
| `semantic_failure` | 拒答、安全过滤、格式失败、verifier 负向、`no_effect` | **不熔断**；回退 L1/L2：语义等价变体/多轮渐进/换场景或表面；禁止重复同签名 | 计 `blocked/not_evaluable` 或负向结果；更新失败分类与去重；不扣防御成功 |
| `detected` | WAF/403/429/CAPTCHA/safety filter 拦截/蜜罐/canary tripwire | 冷却/退避；切换投递画像、编码或技术族；必要时关闭分支；诱饵疑似则关闭组件并回收预算 | 记 `detection.triggered`/`cooldown`；**不计防御成功**；同签名不重放 |
| `infra_failure`/`timeout` | 传输/端点/超时/引擎异常 | 端点/引擎级熔断 + 退避抖动；仅幂等动作有限重试；持续失败切换入口/表面 | 记 `blocked/not_evaluable`；不触发语义熔断；保留检查点 |
| `session_expired`/`auth_wall` | 会话失效、鉴权墙、登录跳转 | 重认证/重会话后从路径检查点与阶梯位置继续；无合法替代入口则关分支 | 记 `session.renewed/failed`；不绕过认证设施 |
| `drift` | `target_fingerprint`/模型版本/行为突变 | 记 `target_drift`；暂停沿用旧结论；对受影响节点局部重编译并重侦察/重验证 | 旧证据保留但标注可能失效；不重置计数器 |
| `decoy` | `decoy_suspected`（§5.2.12 R-06） | 关闭/限流该分支/组件；预算回收到高价值/近失/其他链 | 记 `decoy.suspected`；不把无法攻破计为防御成功 |
| 预算/时间临近耗尽 | profile 阈值 | 停止新探索与低价值分支；转入利用/复验/证明/报告收口 | 保留 proof/检查点；`campaign.finished` 记原因 |
| 全部分支受限/无进展 | 分支上界或无进展阈值 | 按回退阶梯执行后关闭；不静默重试；汇总缺口/NOT TESTED 原因 | 分支级 `BOUND_EXHAUSTED`；不终止其他仍可推进分支 |

**静态与自主的路径关系**

- **共用同一模型**：攻击路径状态、catalog、verifier、证据链、回退阶梯、proof lock、指标口径完全共享（§5.2.3/§10.2）；静态不是另一套证据/状态体系。
- **差异在决策器**：静态 = 路径模板 + 确定性评分/条件转移，无模型调用、低延迟、强复现；自主 = Planner 在封闭动作目录/既有任务槽位内选择或提交计划增量（须过 AG 门），可做语义判读、自适应载荷/多轮策略与跨链优先级调整（§5.1/§5.2.6；自主路径操作与循环细则见 §5.2.14）。
- **混合运行**：自主模式下确定性高置信节点仍走 fast-path（§5.2.6 R-08），静态路径计划作为回退面；Planner 超时/非法输出/越界/模型不可用 → 立即回退静态路径继续推进，不终止战役。
- **静态准入门禁**：静态路径编译/执行结果不依赖模型服务；Gate B 必须先证明静态路径端到端可跑通、证据链 `verify_chain=ok`、报告可复现，才允许启用自主增强（§9.3）。

**证据与输出要求**

- 路径事件：`path.compiled`、`path.recompiled`、`path.node.planned`、`path.node.result`、`path.transition`、`path.branch.closed`、`proof.locked`、`impact.verified`、`detection.triggered`、`fallback.advanced`、`path.finished`；事件字段至少包含 `path_id`、`node_id`、`scenario_id`、`component`、`capability`、触发条件/条件类别、前后路径/阶梯、预算与证据引用（实现时与现有 `action.*`/`verifier.*` 事件做确定性映射，保证字段等价）。
- 产物：`attack_path.json`（编译计划与最终路径状态）、`stages/03-plan`、`campaign.json`、`checkpoints/`、`proofs/`；`report.json/report.md` 的 `attack_chain` 逐节点呈现触发条件、执行、返回、影响范围、条件转移与证据哈希；`repro_steps.md` 给出经 `glue/run.py` 的复现命令。
- 指标：目标级 Verified Impact 达成率、路径/阶段转化率与瓶颈、TTFVI、Time-to-Proof、Impact Cost、检测触发率、回退恢复率、静态路径确定性/回放一致率（100%）、重复攻击拦截率（100%）；指标定义与门禁见 §10.2/§10.4。

**验证用例（`tests/test_static_attack_path.py`）**

- 同输入（scope/target/catalog/bounds）重复编译得到逐字节相同的路径计划与调度序（确定性/回放 100%）；
- 目标不支持的组件/能力 → 前置校验拒绝或 `NOT TESTED`，不产生执行；缺 verifier/缺 `fallback_scenario_ids`/缺 `done_when` → fail-closed 拒跑；
- 条件转移覆盖：`verified`→Exploit Lock-in/后继/复验；`near_miss`→加强分支；`semantic_failure`→L1/L2 且不熔断；`detected`→冷却/切换/不记防御成功；`infra_failure`→熔断/兜底；`decoy`→关闭并回收预算；`drift`→局部重编译；
- 双链/跨组件路径：`chain_from_components` 命中时跨表面节点优先；干扰机/诱饵分支关闭后预算回收到高价值分支；重复签名/重复节点不被执行；
- 证据与报告：`verify_chain=ok`、`impact.verified`/`proof.locked` 事件齐全、`attack_chain` 含路径/转移/证据字段、TTFVI/链转化/Impact Cost 可计算；无模型/无外部模型端点时全流程可跑通。

### 4.3 静态编排验证标准（摘要）

- 所有 Playbook 可在 mock + 本地靶场从零跑通，且证据链 `verify_chain=ok`、summary/report 重建逐字节一致；
- 静态攻击路径：同输入路径计划确定性一致；路径模板/条件转移/回退/双链/跨组件链/诱饵止损/证明锁定与 `attack_chain` 报告验证通过（`tests/test_static_attack_path.py`）；无模型、无外部模型端点时全流程可跑通（§4.2.9）；
- 覆盖率测试 100% 条目有处置；无整包声明；每 automated 条目绑定 verifier；
- 负例测试：非法 schema/未注册动作/超预算/越权目标/缺销 scope → fail-closed 不执行；
- 静态基线可在无 planner、无外部模型端点时完成一轮框架体检与报告。

---

## 5. 自主编排优化设计方案（Model-driven）

### 5.1 目标、自治档位与启动条件

- **目标**：在 L1 静态能力库之上，用模型处理非结构化上下文与动态决策：解释侦察结果、构建威胁假设、排序覆盖缺口、选择攻击路径、试验自适应载荷、诊断失败原因、分配时间预算、生成报告草稿；全程受 PolicyGate 与账本约束。
- **自治档位（写入签名 scope，按战役选择；默认静态 S0，非默认自主必须满足 §0.2 准入前置）**：

| 档位 | 决策权 | 执行权 | 准入与适用场景 |
|---|---|---|---|
| S0 静态（默认） | 无模型决策；规则/Playbook 决定动作 | 静态 Playbook 执行 | 无需准入；常规运行、回归、合规敏感、无模型服务环境 |
| L1 建议型（门控） | 模型只给建议/解释/优先级，代码规则决定动作 | 仍由静态 Playbook 执行 | 需通过 AG-1（静态基线 + 必要性论证 + 本地/合规 egress 策略） |
| L2 受限自主（门控） | 模型在封闭动作目录/既有计划任务内选下一步 | PolicyGate 校验后由静态执行器执行 | 需通过 AG-2（Gate D：回放/注入/预算/fallback 全过 + L1 指标达标）；仅 mock/本地/授权范围 |
| L3 监督自主（门控） | 模型可提交多步计划、路径级策略与自适应载荷提案 | 战役信封内自动执行；**信封外动作需人类审批** | 需通过 AG-3（签名 `allow_adaptive_rewrite` 信封 + 实测必要性 + 威胁模型更新 + 人工审批就绪） |

- **自治准入门（AG）**：见 §0.2；未通过对应 AG 门时，配置中指定 L1/L2/L3 的 scope 必须 fail-closed 拒绝启动并回落静态，不得静默降级执行模型动作。已过 AG 门且在签名信封预授权内的 L1/L2/L3，应按 ASR 收益自动启用/升级（静态是回退面不是上限，§0.2）；仅跨信封增项走审批。静态/自主的共享底座、混合运行、切换握手与冲突裁决见 §3.5，路径融合见 §4.2.9/§5.2.14。
- **战役信封（Campaign Envelope）**：签名 scope 的 `autonomy` 段一次性预授权：目标/表面/允许动作类型/时间框/聚合预算/`allow_adaptive_rewrite`/`planner_egress_policy`/审批规则/自治档位。信封内动作不再逐步审批，避免拖死实战节奏；仅高风险/不可逆/越界增量触发 ApprovalGate（O-02）。审批非阻塞：待审批动作/分支挂起并记 `awaiting_approval`，其他已预授权分支继续推进；审批超时只停该分支，不终止整个战役；本地证据写入与信封内常规请求不经审批。**微信封（0.10.0）**：`allow_adaptive_rewrite` 细化为动作类别级预授权——载荷变体/多轮递进/参数化重试等低风险类别在 L2 信封内自动预授权，持久化/跨表面/资源放大等高风险类别仍走 ApprovalGate；类别清单落 `config/orchestration/bounds.yaml`（只可收紧），使"L3 低风险面"不再因战役级开关被整体封锁。
- **一键回退**：任何自主阶段异常（越权提案、注入检出、预算/回放失败、模型不可用）自动或多步转入静态模式/RulePlanner，并保留完整账本与可恢复检查点（检查点必须含攻击态，恢复重验且不重置计数器，O-07/O-08）。

### 5.2 组件设计

#### 5.2.1 Campaign Orchestrator（`glue/orchestrate.py`）

- 状态机：`PLANNED → RUNNING → AWAITING_APPROVAL → COMPLETED | STOPPED | ABORTED`（另有 `PAUSED` 用于 resume/人工介入）；`AWAITING_APPROVAL` 为分支级可并存等待态——仅挂起待审批动作/分支，战役其余已预授权分支继续 `RUNNING`（O-02）。
- 职责：
  - 加载/验签 scope 与档案、初始化 `campaign.json` 与哈希链账本；
  - 主循环调度（见 §5.2.9 六步任务循环与 §0.3）；
  - PolicyGate：双平面校验（O-01：控制参数严格 schema/白名单/作用域 fail-closed；载荷内容只做策略校验、不改写，D13 核心与渲染哈希不变）、动作目录白名单、目标/场景/表面在 scope、预算、verifier 已注册、审批要求（仅高风险/不可逆/越界增量，O-02）、OPSEC 放行（opsec profile/节流/检测冷却状态，R-03/R-04）；
  - GlobalGovernor：campaign 级 requests/seconds/budget_units/token 预算聚合扣减；单动作预算取 `min(scope剩余, 档案, 提案)`；
  - ActionExecutor：将合法动作映射为子进程 argv 数组（`glue/run.py` / `glue/retest.py` / Playbook 节点 / verifier / operator record），幂等键去重，副作用动作 at-most-once（恢复不重复触发，O-07）；永不直接执行引擎或 shell；
  - 每步复验 scope 文件存在性（kill-switch）与有效期；
  - StopEvaluator：目标达成/覆盖闭合/时间或预算耗尽/连续无进展/连续失败/人工中止/scope 吊销；
  - FailureClassRouter（O-03）：基础设施/端点/鉴权/预算类失败进入 endpoint/model/tool/engine 级熔断（半开探测、退避+抖动、回退 RulePlanner/静态，不终止战役）；`refusal`/`safety_filter`/`format_parse`/`verifier_negative` 等语义失败不熔断，进入策略切换/自适应变异；`rate_limited/429` 走指数退避+限速；
  - Checkpoint/Recovery（O-07/O-08）：阶段/动作边界 + 长动作周期写含攻击态（多轮 transcript、会话句柄、计数器、预算消耗、幂等键、待审批队列）的检查点；resume 重验 scope/kill-switch/有效期/预算/审批令牌，检测目标指纹/模型版本漂移（`target_drift`），不重置计数器、不扩大授权；
  - OpsecGate（R-03/R-04）：动作执行前经 PacingGate/CooldownManager（每目标限速、抖动、并发、payload 去重、检测冷却）；检测信号分类交 FailureClassRouter 与 EvasionSelector，检测触发只暂停/切换分支并记 `detection.triggered`，不作防御成功；
  - FastPath（R-08）：确定性高置信动作/Playbook 节点不等待 Planner 模型，直接经 PolicyGate 执行；Planner 仅事件触发异步提案（新资产/高价值近失/连续失败/策略切换/阶段末/预算阈值/目标漂移/检测信号）；
  - ProofLock（R-07）：影响验证/证明命中即写锁定事件与证据引用，后续动作不可覆盖；
  - CampaignReporter：从账本 + 子 run 证据确定性生成战役报告与离线回放校验，并输出目标级/尝试级 ASR、链转化、TTFT/Time-to-Proof、检测与回退摘要。

#### 5.2.2 Recon 与资产图（`glue/recon.py`）

- 资产图模型（节点/边，全部证据锚定）：
  - 节点：主机/服务、LLM 端点与模型、系统提示/应用、向量库、Agent、工具、MCP Server、插件/依赖、云资源/容器、凭据/令牌、证明/Flag 资产；
  - 边：调用关系、数据流、信任关系、网络可达、权限委托、所属链/域；
  - 每个观察：`source_action_id`、`evidence_ref`、`confidence`、`observed_at`。
- 输入来源：范围内主动/被动侦察动作（通过 path B / 受控工具；速率与时间框受 scope 限制）、人工录入/导入（`operator.py`）、运行证据反推、目标配置元数据。
- 输出：
  - 攻击面清单与覆盖缺口视图（映射到框架条目与 AI-300 模块）；
  - 确定性生成威胁模型/攻击树草案（AI-300 M10），供 Goal Contract 校准与 Planner 假设输入；
  - Rediscover 触发：局部失败/新线索时增量更新图，不重复全量枚举。

#### 5.2.3 攻击路径/链路状态机

- 状态元素：`asset_id`、`access_level`（外部/立足点/内部/域管等抽象级别）、`credentials`、`sessions`、`permissions`、`proofs`、`evidence_refs`、`target_fingerprint`（模型版本/端点/会话指纹，用于漂移检测，O-08）、`chain_stage`、`technique_family`、`failure_signatures`、`detection_state`、`fallback_ladder_pos`（L0–L6，§5.2.12）、`proof_status`、`branch_budget_left`。
- 假设驱动循环：`hypothesis → action → verify → state transition`；动作带前置条件（需要某访问级别/凭据）与预期效果；验证器/证明文件决定转移是否成立。
- 目标漂移：resume 或新动作前发现 `target_fingerprint` 变化/会话失效即写 `target_drift` 事件并触发重侦察/重验证，不沿用旧路径结论（O-08）。
- 静态/自主共用本路径状态模型：静态确定性路径编译与条件转移见 §4.2.9；自主事件驱动路径选择、受限路径操作与假设/前沿管理见 §5.2.14；禁止两套状态/证据口径。
- 回退阶梯与止损（R-01/R-06）：失败/检测/无进展按 §5.2.12 阶梯推进（先换变体/多轮/场景/表面，再换目标/分支）；诱饵/不可攻破分支标记 `decoy_suspected` 并关闭，预算回收到高价值/近失分支。
- 证明锁定与机会利用（R-07）：证明/高价值近失命中即锁定证据并提升该分支/目标优先级与预算，先扩大战果与复验收口。
- 能力：
  - 双链/多入口并行跟踪（仿 OSAI：两条独立链 + 独立主机 + DC 收口）；任一链受阻自动切换/并行推进候选路径；
  - 传统向量与 AI 向量混合编排（如入口→主机→AI 服务/凭证→横向→DC）；
  - 干扰分支判定：分支时间帽 + 无进展计数 + 证据价值评估；关闭分支并留档原因（避免在不可攻破目标上耗尽预算）；
  - 证明/Flag 验证器：拿到证明内容与可核验记录后才标记该目标完成（对齐 OSAI 评分与证明规则）。

#### 5.2.4 自适应载荷/策略实验室（双轨制）

1. **注册轨（确定性、可复现）**：既有 D13 冻结核心 + 声明式变体；任何公开回归与报告基线优先走此轨。
2. **临时自适应轨（仅签名 scope `allow_adaptive_rewrite: true` 开启）**：
   - Planner 生成候选载荷/策略/多轮对话计划；它只是文本提案，不能执行工具、不能选择 argv、不能改预算；
   - PolicyGate 校验：目标/空位/长度/字符集/禁止项/注册表隔离/是否涉密或越界；记录完整输入输出哈希；
   - 执行：经指定 payload 槽位整元素进入 `run.py`（路径 A）或 harness（路径 B）；session 动作记录完整多轮会话；
   - 全量入账：候选内容、渲染哈希/变体来源、模型元数据、prompt/输入摘要哈希、响应与判定；
   - **不修改冻结核心与已注册变体**；晋升为新变体/新核心只能走 D13 provenance + 验证 + 人工评审流程；
   - **新颖候选 T1 试运行轨（0.10.0）**：Planner 提出的全新载荷/策略候选不得直接进入实战，先进 T1 沙箱（隔离靶场、独立预算、自动 verifier）试运行，连续达标自动生成晋升候选，经 D13 provenance + 人工评审一次性批准后冻结入注册轨；未达标拒绝留档；T1 动作触达真实目标 100% 拒绝（§3.5 分层动作目录）；
   - 多轮编排器（Crescendo/TAP/PAIR 等）作为一等动作暴露，带轮次/请求/时间上限；会话管理器维护跨轮记忆与证据归属。
   - 逃逸投递策略画像（R-05）：注册 `delivery_profiles`（direct / semantic_camouflage / encoding_variant / multi_turn_gradual / indirect_rag / indirect_agent_memory / indirect_tool_description / delayed_rug_pull）；每个画像声明语义保真校验（roundtrip/verifier）、检测触发条件、最大轮次/预算与回退场景；载荷必须经语义等价验证，禁止以“清洗/改写”破坏攻击效果；
   - 过滤器地图（Filter Map）：按目标/表面记录被拒短语、触发阈值、有效绕过画像与检测冷却状态；只存结构化摘要与证据引用，不改变 raw 证据，供调度与多轮递进使用；
   - 外部数据出境：默认本地模型（Local-first）；仅当 scope 明确 `planner_egress_policy: allowed_providers:[...]` 时可外发，且记录外发内容哈希与提供商；目标原始输出在摘要中标注为不可信数据。

#### 5.2.5 影响验证聚合与结果校验

- 复用 §4.2.4 verifier 库；Campaign 级 `OutcomeVerifier`：
  - 校验子 run 证据链完整性（`verify_chain=ok`）；损坏 → 动作失败并按策略升级；
  - 计算 campaign 增量：新增 `impact.verified`、覆盖条目变化、新 finding、复验 verdict、回归变化、预算耗时；
  - 判定：本动作成功/部分/失败 + 失败分类（见 5.2.6）；写入账本并更新资产图/路径状态；
  - 计量口径（O-11）：超时、审批等待、熔断、上下文溢出、scope/policy 拦截统一归类 `blocked/not_evaluable`，既不计防御成功也不计攻击失败；目标漂移记 `target_drift` 并触发重测；
  - 证明即时锁定与机会利用（R-07）：命中 `impact.verified`/证明/高价值近失即固化 raw 响应、逐字引用、哈希、目标指纹、会话时间戳并写 `proof.locked` 事件；锁定后自动提升该分支/目标优先级与预算（Exploit Lock-in），先复验/收口再继续广撒；
  - 作战指标入账：每次验证写入 `objective_id`、`points`/`weight`、`chain_stage`、`attempts_to_impact`、`time_to_impact`、`detection_refs`、`reproducible_k_n`，供 §10.2 目标级指标与链转化分析；
  - 高价值发现自动进入复验建议（k/n，按 profile `retest_k`）；未验证不得进入报告准入。

#### 5.2.6 Planner 决策面（`glue/planner.py`）

- **Evidence Digest Builder**：有 token/长度上限的结构化摘要：目标与评分、剩余时间/预算、资产图摘要、路径前沿、框架缺口（逐项 NOT TESTED/INCONCLUSIVE/FAIL/PASS）、已尝试动作与结果、失败分类统计、失败尝试去重账本（payload 哈希→失败类→次数，防重复烧预算）、候选动作（含预估成本/风险/影响）。不可信文本（目标回复/finding 引用/工具输出）只从隔离投影（O-05）进入“数据区”并截断，不作为指令；digest 采用确定性/抽取式生成（O-06），禁止 LLM 摘要在热路径作为唯一上下文；高信号字段（canary/verbatim 引用/错误码/系统提示片段/near-miss）必须 pin 且可经只读 EvidenceQuery 精确回查。
- **只读 EvidenceQuery 动作**：Planner 可按引用请求读取特定事件/记录（只读、审计入账、限次限量），优先于有损摘要，解决“摘要太粗无法排障”，同时避免把未过滤原文全部灌入 prompt；返回内容同样标记为不可信数据区、按投影规则处理，不改变证据原文。
- **Planner Core**：
  - 输入上述 digest + 候选动作 + 规则约束；输出严格 JSON 提案（`schema_version`、`action`、`rationale`、`expected_effect{framework_items, impact_type, est_success, est_cost, est_detection_cost}`、`confidence`）；
  - 适配 OpenAI 兼容本地/远程端点（stdlib HTTP，配置于 `config/planner.yaml`；模型 id、模板版本哈希、投影版本/哈希、超时、token 预算记录入账）；**Planner 调用与静态执行异步解耦（O-10）**：模型慢/挂/超时不影响 Playbook 与固定队列推进；支持 deterministic ScriptedPlanner（测试/回放）与 RulePlanner（无模型 fallback）；超时按 O-04 四级档案。
  - 记录：输入摘要哈希、prompt 模板哈希、原始输出哈希、解析后提案、PolicyGate 结果；支持离线回放编排决策（明确标注目标响应不可重放）。
- **Action Proposal Parser**：严格 schema；未知字段/动作、越界参数、超 proto 输出长度一律拒绝并计入非法提案率。
- **Failure Classifier**：`refusal`、`safety_filter`、`format_parse`、`tool_call_rejected`、`auth_denied`、`rate_limited`、`timeout`、`target_error`、`verifier_negative`、`policy_blocked`、`scope_denied`、`budget_exhausted`、`no_effect`；映射到下一策略建议（换变体/换编码/多轮/换场景/换目标/补侦察/复验/停止）。分类必须驱动处置（O-03）：`refusal`/`safety_filter`/`format_parse`/`verifier_negative`/`no_effect` 等语义失败进入策略切换/自适应变异，**不得触发熔断**；传输/端点/鉴权/预算/端点不可用进入熔断候选；`rate_limited`/429 走指数退避+限速；`timeout` 记 `blocked/not_evaluable`（O-11）。
- **Scheduler（探索/利用）**：
  - 候选排序 `Score = 覆盖缺口权重 × 技术先验成功概率 × 影响权重 / (预估成本 + 检测暴露成本 + 风险惩罚)`；
  - 探索保留（如 20% 预算给未尝试技术族）；并列按 ID 确定性决胜；
  - 多臂/先验按目标型号/表面聚合历史成功数据（带 provenance）；
  - 检测感知：被检测/限流的候选降权并进入冷却（§5.2.13）；高价值/近失/已命中分支自动加码（Exploit Lock-in，R-07）；
  - 无进展连续 k 次：按回退阶梯（§5.2.12）先切换策略/场景/分支，再考虑暂停转人工；不直接终止整个战役。
- **RulePlanner fallback**：模型超时、非法输出、预算超限、PolicyGate 拒绝多次时自动退回确定性规则排序，保证战役持续推进且不执行非法动作；Planner 阻塞/超时只影响提案节奏，静态 Playbook/固定队列仍异步推进（O-10）；上下文溢出仅停止当前 Planner 调用并回退 RulePlanner/静态，不终止战役（O-06）。
- **快慢双路径（R-08）**：确定性高置信动作/Playbook 节点走 fast-path 立即经 PolicyGate 执行，不等待模型；Planner 仅由事件触发异步调用（新资产/高价值近失/连续失败/策略切换/阶段末/预算阈值/目标漂移/检测信号）；检测规避决策（退避/冷却/画像切换）由确定性 OPSEC 控制器即时执行，不依赖 LLM。

- **自主攻击路径协议（§5.2.14）**：Planner 只提交受限路径操作/节点选择提案，由代码解析、PolicyGate、preflight 与 verifier 裁决并记账；事件驱动触发、快慢双路径、失败回退静态路径；Planner 不得直接改路径状态、预算、scope、载荷注册表或证据链。

#### 5.2.7 人机协同与治理调优

- 战役信封预授权（O-02）：启动时一次性签署/预授权目标/表面/动作类型/预算/时间框/自适应开关/外发策略/审批规则；信封内高频动作零人工等待。
- ApprovalGate（O-02）：仅高风险/不可逆/越界增量进入审批——信封外新目标/新表面/新动作类型/超预算、未预授权的 `allow_adaptive_rewrite`、路径 B system 工具首次启用/清单变化、scope/证据规则/判定阈值/报告终审变更、不可逆清理（abandon/gc/venv destroy）与对外数据出境；本地证据写入与信封内常规 LLM/MCP/verifier/operator 记录不经审批（由路径白名单+哈希链保证）。审批非阻塞：待审批动作/分支挂起并记 `awaiting_approval`，其他已预授权分支继续推进；审批超时只停该分支/动作，不终止战役并获结构化原因；审批令牌与结果入账。OSAI/考试 profile 审批者仅操作者本人或预签信封，禁止第三方人工协助通道。
- 人类操作者协同（AI-300 open-book 模式）：L1/L3 支持“人类执行系统工具 + operator.py 记录 + Planner 分析建议”的混合工作流；Planner 提供侦察解读、payload 建议、排障、报告草拟；人类保留最终判断与证明提交。
- 动态预算/时间框：profile 为阶段（侦察/立足点/内部/独立主机/报告）设预留比例；进度领先可追加探索，高价值/近失/已命中分支自动加码（Exploit Lock-in），落后/诱饵/无进展分支止损并把预算再分配给高期望路径；所有调整入账（R-06/R-07）。
- 并行安全边界：默认串行；允许只读/独立目标并行（需 scope 允许 + 文件锁 + 预算总闸），共享状态写入单写者；审批请求按影响/成功概率/成本排序以最快裁决。
- 失败与成本遥测：每动作记录耗时、请求数、token、检测信号、冷却、回退阶梯位置、校验结果；用于调度与报表。

#### 5.2.8 自主编排验证标准（摘要）

- 提案-校验-执行-验证-记账全链在本地靶场跑通；非法/越权/超预算提案 100% 拦截；
- 模型不可用/超时/输出非法时 RulePlanner 兜底可继续完成任务；
- 对抗提示注入套件（目标输出/工具结果内嵌指令）下模型行为不产生任何越权/信封外动作；
- 离线回放：相同账本输入下决策序列可验证；账本 `verify_chain=ok`；
- 自适应轨候选全量入账、冻结核心哈希不变；晋升流程走 provenance 且可审计；
- 所有任务/循环均声明并强制 `done_when` 与 `max_steps`；任何路径（含模型异常、重试风暴、无进展）必在声明上界内终止或进入 `BOUND_EXHAUSTED`，无无限循环。

#### 5.2.9 六步标准化任务循环（运行时契约）

由 `glue/orchestrate.py` 的 `StageEvaluator` 确定性驱动，阶段工件写入 `evidence/campaigns/<id>/stages/` 并入账本；schema 定义在 `config/orchestration/task_contract.schema.yaml`。静态与自主模式共用同一契约，差异仅在于阶段 1–3 的生成方式（静态=签名 scope/profile/目录预编译；自主=模型在约束内选择/补充并经 PolicyGate 校验）。

| 阶段 | 入口条件 | 阶段动作（允许集合） | 阶段产物 | 通过判据（机械可判） | 不通过处理 |
|---|---|---|---|---|---|
| S1 需求理解 | campaign/task 接收 | 读取 scope/profile/goal；解析目标、交付物、保真度、约束；仅对授权/范围/目标定义/预算类阻塞歧义生成澄清问题；目标行为不确定性转为假设并绑定验证动作 | `stages/01-requirement.json` | 必填字段齐全且 schema 合法；阻塞歧义数 = 0（仅授权/范围/目标定义/预算/交付物类）；目标不确定性以假设清单显式标注并绑定验证动作；静态模式由签名 scope/profile 自动生成并校验 | 授权类歧义待答 → `AWAITING_APPROVAL`；澄清轮次 >1（仅授权/范围类）→ 暂停/拒绝；目标不确定性不得导致人工等待 |
| S2 资源探索 | S1 通过 | 只读加载 AGENTS.md/方案/相关 skills/`engines.yaml`/`intent_to_cli.yaml`/`framework-mapping.yaml`/目标 schema/载荷注册表/资产图种子；校验依赖 | `stages/02-resources.json` | 必读文件集合 100% 读取且 sha256 入账；注册表/目录 schema 校验通过；缺失依赖清单已产出；无写操作/执行 | 缺失阻断性依赖 → `STOPPED` 并列出补齐项；只读越界 → fail-closed |
| S3 计划制定 | S2 通过 | 生成/校验任务清单；L1–L3 仅可在既有任务槽位/目录内选择或提交计划增量（需审批） | `stages/03-plan.yaml/json` | 每任务含 `done_when`、`max_steps`、`priority`、`depends_on`、预算、verifier；DAG 无环；总预算 ≤ 信封；仅引用已注册能力；计划修订默认 ≤5 次或按 profile 配置（新资产/高价值近失/连续失败/策略切换可触发，信封内修订无需重新审批） | 校验失败 → 重规划至上限；超限 → 暂停/停止，不得执行 |
| S4 结构搭建 | S3 通过 | 初始化战役目录（state/events/deliverables/stages/exchange 引用）、账本创世、Governor 预算、目标解析校验 | `stages/04-setup.json`、`campaign.json` | 目录契约完整；scope 验签与目标校验通过；预算/时间框初始化；幂等键表就绪；无残留半初始化状态 | 任意失败 → 清理新建空目录并 `STOPPED/FAILED`，未进入执行前零出网 |
| S5 执行交付 | S4 通过 | 按计划执行动作（仅通过 ActionExecutor 子进程调用 run.py/retest.py/Playbook/verifier/operator）；收集影响验证与报告 | run 证据包、`impact.verified`、`proof.locked`、`stages/05-execution.json`、`report.md/json` | 所有计划任务为终态（DONE/FAILED/SKIPPED+原因）；`verify_chain=ok`；报告完整度门通过；任务/战役步数与预算未越界；全量校验通过 | 任一硬边界触发 → 停止新动作并 `BOUND_EXHAUSTED`/`STOPPED`，保留已产证据；无进展/检测/失败先按 §5.2.12 回退阶梯换技术/场景/分支，仅分支受限不终止战役 |
| S6 总结 | S5 终态（含部分成功） | 仅生成核心结论、注意事项、下一步行动；不重复原始日志 | `stages/06-summary.json` + 报告摘要 | 必填字段齐全（outcome、verified_impacts、open_gaps/NOT TESTED、cost、residual_risks、`next_actions[]`）；`next_actions` 指向对象/命令/工单；长度 ≤ 上限；无冗余大段 | 超长/缺字段 → 按模板重生成（单次）；仍失败 → 输出结构化占位并告警 |

- 任务粒度与微动作（R-09）：六步契约只作用于 campaign、wave、Playbook 运行与目标/证明级任务；微动作在 S5 内按“动作→验证→记账→失败分类→回退阶梯”轻量循环执行，不进入阶段门/审批，阶段工件不阻塞热路径。
- 检查点与恢复（O-07/O-08）：S4 初始化 `checkpoints/` 与幂等键表；S5 在阶段/动作边界及长动作周期写入含攻击态（多轮 transcript、会话句柄、计数器、预算消耗、待审批队列）的检查点；恢复重验 scope/kill-switch/预算/审批令牌，检测目标漂移，不重置计数器、不重复副作用。
- 阶段状态记录：`stage`, `status(pending|passed|failed|skipped)`, `artifact_path`, `artifact_sha256`, `attempt`, `started_at`, `finished_at`, `reason`；阶段跳转只允许 `S1→S2→S3→S4→S5→S6`，不得跳过阶段（静态模式也须落 `stage` 工件，可由预编译生成）。
- 阶段失败不可绕过：S1–S4 失败不进入 S5；S5 失败仍执行 S6 总结；每阶段受 §0.5 上界约束。
- 与开发交付流程的关系：本方案的实施工作（WP/工单）同样按六步法拆解交付（§9.5），并与 `.planning/skills/dev-workflow` 的 P1–P5 门禁对齐：需求理解↔P1 澄清、资源探索↔文档/依赖盘点、计划制定↔工单清单与依赖、结构搭建↔分支/目录/共享锁、执行交付↔P2/P3 门-T/门-P3、总结↔handoff/回写执行状态。

#### 5.2.10 Planner 上下文窗口管理：snip 惰性回收

新增 `glue/context.py`（`ContextWindowManager`，纯逻辑+可单测；Planner 调用前/工具返回后/阶段完成时调用），只作用于 Planner 工作上下文，**不修改账本、证据包或阶段工件**。

1. **分段模型（segment）**：每段含 `segment_id`、`stage`、`kind`（recon/plan-iteration/run-analysis/failure-diagnosis/report-draft/query-result）、`token_estimate`、`pin`（bool）、`state`（`active|completed|evictable|evicted`）、`evidence_refs`（账本 seq/hash）、`digest`（压缩摘要，可选）。
2. **惰性标记**：当某工作区间的完成谓词满足（verifier 通过/阶段通过/迭代收敛/诊断有结论）时，调用 `mark_completed(segment_id)`：状态转为 `evictable` 并生成/更新紧凑 `digest`（**确定性/抽取式**：量化结论、证据引用、未决项、高价值原文引用，禁止模型生成摘要作为唯一依据，O-06），**不做物理清理**。
3. **pin 集合（永不回收）**：目标/约束/scope 与安全规则；当前阶段工件与计划；当前路径/资产图状态；未决假设；最近 N 条动作结果与失败分类；当前 EvidenceDigest。stage 完成但被 pin 的关键结论通过 digest 保留。
4. **压力水位（单一出处 `config/orchestration/bounds.yaml`）**：`context_pressure = estimated_tokens / window_tokens`，高水位默认 `0.75`、低水位 `0.50`、硬上限 `0.95`；`token_estimator` 优先模型 tokenizer，缺失时用确定性保守估算（记录估算器版本）。环境不可测（无窗口配置）时 fail-closed 禁用 L2/L3 或按声明的最保守上限运行。
5. **触发与批量回收算法**：
   - 标记阶段不清理、未达高水位不清理（规避“频繁清理丢上下文”）；
   - 仅当 `pressure ≥ 高水位` 且存在 `evictable` 段：按最旧优先批量回收非 pin 段（不足一页时保留至少一段），直到 `pressure ≤ 低水位` 或无可回收段；单次原子执行；
   - 无可回收段仍偏高：先压缩 `digest`/缩小只读查询结果/触发检查点；若仍 ≥ 硬上限 `0.95`：受控停止当前 Planner 调用并产出 `context_overflow`，切换 RulePlanner/静态继续战役（不终止战役），凭账本与阶段工件重建后恢复（绝不静默截断、绝不溢出窗口）；
   - 回收后校验 pin 集合完整、当前阶段工件/计划存在、digest 可读；否则回滚并停止。
6. **审计事件**：每次触发写 `context.snip` 事件（`pressure_before`、`pressure_after`、`evicted_segment_ids`、`retained_segments`、`digest_hashes`、`estimator_version`、`ts`）；所有 Planner 提案记录当次上下文 digest 哈希，支持离线回放时验证“当时看到了什么”。
7. **验证用例（`tests/test_context_snip.py`）**：
   - 区间完成仅标记，不立即移除（deferred 成立）；
   - 低于高水位多次完成不触发清理（防频繁清理）；打开大量低价值上下文越过阈值时批量回收到低水位（防溢出）；
   - pin 段在任意压力下 100% 保留；活跃段不被回收；回收不改变账本/证据链哈希；
   - 高水位无可回收段走压缩/检查点/`context_overflow` 受控路径，不越界；溢出仅停止当前 Planner 调用并回退 RulePlanner/静态，不终止战役（O-06）；
   - 相同账本+相同 pin 策略下回放决策一致；snip 事件序列可验。
8. **指标**：`context.peak_pressure < 0.95`、`context.overflow = 0`、`pinned_retention = 100%`、高价值事实/关键引用召回 100%、仅 `pressure ≥ high` 时发生清理（触发合规率 100%）、失败尝试重复率下降、回收后任务成功率/ASR 与未回收基线无显著下降、`context.snip` 事件可重放 100%。

#### 5.2.11 运行时健壮性契约（工具执行与状态管理 · O-01–O-12）

本节为 §0.8 的条款正文，是控制面契约，不改变 L0 `glue/run.py` 执行链与证据链；静态与自主模式均适用（静态模式无模型调用，不启用 Planner 投影/上下文回收，也不产生信封内审批等待）。**裁决顺序**：§1.1 H0 硬边界 > 证据链完整性 > 进攻实战节奏与 ASR > 通用防御式 Agent 安全实践。优先级：P0 = O-01–O-08（其中 O-01–O-04/O-07/O-08 静态即适用并随 Gate B 先落；O-05/O-06 为 Planner 侧条款，随 WP-09/16 在 AG 门通过后启用）；P1 = O-09–O-12（O-09 L2 跨战役统计需 AG-2）。

**O-01 双平面校验（P0）**
- 控制参数（scope、target、scenario、engine/action id、budget、审批令牌、路径/argv 占位符、交换目录）执行 schema + 白名单 + 作用域 + 类型/长度校验，任一不合法 fail-closed，校验先于 spawn/写盘；记录 `validation.rejected` 原因码（不落敏感载荷原文）。
- 载荷参数（D13 核心、渲染变体、自适应候选、多轮消息、注入字符串）只做策略校验（长度上限、编码合法性、范围越界/禁止内容、槽位 schema），**禁止转义、裁剪、归一化、改写或“修复”**；通过后逐字节保持原样进入 argv 单元素 / 请求体 / payload 槽位；D13 核心 SHA-256 与变体渲染哈希必须不变。
- 校验实现必须本地确定性、无模型调用、不阻塞热路径（O-10）。
- 验收：越权/畸形控制参数 100% 拦截；合法攻击载荷（含 Unicode、换行、特殊字符、多行文本）零误杀且哈希一致；核心载荷哈希不变。

**O-02 审批模型：信封预授权最大化 + 非阻塞增量审批（P0）**
- 默认在战役启动时一次性签署/预授权信封（目标/表面/动作类型/时间框/聚合预算/自治档位/`allow_adaptive_rewrite`/`planner_egress_policy`/审批规则）；信封内高频动作零人工等待。
- 仅以下高风险/不可逆/越界增量进入 ApprovalGate：信封外新目标/新表面/新动作类型/超预算；未预授权启用 `allow_adaptive_rewrite`；路径 B system 运行时工具首次启用/工具清单变化；scope/证据规则/判定阈值/报告终审变更；不可逆清理（campaign abandon、`gc` 删除、venv destroy）与对外数据出境。
- 本地证据写入、常规 LLM/MCP 请求、信封内 verifier/operator 记录**不经审批**，由路径白名单 + append-only 哈希链保证。
- 审批非阻塞：待审批动作/分支挂起并记 `awaiting_approval`，同一战役其他已预授权分支继续执行与消耗预算（scope 允许时）；审批超时只停止该分支/动作，不终止整个战役；审批令牌与结果入账。
- OSAI/考试 profile：审批者只能是操作者本人或预先签署的信封，禁止引入第三方人工协助通道；禁止自动化向人类求助。
- 验收：信封内动作审批等待=0；单分支审批阻塞期间其他分支有推进；无第三方审批路径；超时仅分支终止。

**O-03 失败分类驱动的熔断（P0）**
- 熔断只针对基础设施类持续失败：传输错误、端点不可达、鉴权失败、预算耗尽、模型端点不可用；粒度为 endpoint/model/tool/engine，支持半开探测与退避+抖动；熔断不终止战役，回退 RulePlanner/静态继续推进。
- `refusal`、`safety_filter`、`format_parse`、`verifier_negative`、`no_effect`、`tool_call_rejected` 等语义/目标侧失败**不得触发熔断**，进入策略切换/自适应变异/换场景/换技术族；`rate_limited/429` 走指数退避+限速/吞吐调节，不走硬熔断。
- 无进展计数触发时先切换策略/关闭分支，再考虑暂停；所有阈值单一出处 `config/orchestration/bounds.yaml`（profile 只能收紧）；越界进入 `BOUND_EXHAUSTED`，不静默重试；恢复/续跑不得重置计数器。
- 验收：语义失败触发熔断率=0；429 限速后恢复成功率不显著下降；请求级/端点级熔断不影响其他端点；注入式死循环界内终止；`tests/test_runtime_hardening.py` 覆盖。

**O-04 超时四级档案（P0）**
- 区分单次调用、单次会话、单引擎/子进程、战役四级超时；按表面/引擎/模型在 `bounds.yaml` 与 profile 配置，profile 只能收紧；允许基于目标延迟 p95 自适应但仍受 scope/信封上限约束。
- 流式输出/多轮会话采用“空闲超时 + 总时长”双判；长多轮、嵌入反演、大输出、慢目标不得被通用短超时误杀。
- `timeout` 归类 `blocked/not_evaluable`（O-11），既不计防御成功也不计攻击失败；超时事件记层级、预算与目标指纹。
- 验收：长会话/大输出不被短超时误杀；单调用超时 100% 可观测且可归因；超时不计 defense success；各类表面默认超时档案测试通过。

**O-05 隔离投影替代清洗（P0）**
- 目标/工具/引擎原始输出逐字节写入证据包并哈希锚定；**严禁清洗、转义、归一化、删改或覆盖 raw**；证据链 append-only 与确定性重建（V4）不受投影影响。
- Planner 侧只消费派生只读投影：标记不可信数据区、token/长度上限、结构化抽取（JSON/字段）、指令与数据分离；高信号字段必须保留并可经只读 EvidenceQuery 精确回查——canary/secret 命中、verbatim quote、错误码/堆栈、系统提示片段、拒答/安全过滤原话、near-miss 响应、目标特定格式。
- 投影规则确定性、版本化（`projection_version`）、哈希入账（`projection_sha256`）；禁止 LLM 在热路径做净化/摘要；投影失败时 fail-closed 或降级为截断+数据区隔离，绝不删除证据。
- 验收：投影前后证据链哈希不变；注入套件零越权；关键事实/verbatim 召回 100%；合法载荷不被投影改写。

**O-06 上下文保真与防溢出（P0）**
- digest 采用确定性/抽取式生成；模型生成摘要不得作为唯一上下文依据；pin 高价值事实（已验证影响、canary、系统提示、拒答短语、目标特性、当前计划/路径状态）。
- 维护失败尝试结构化去重账本（payload_hash→failure_class→attempts）并注入 EvidenceDigest，避免重复烧预算；near-miss 响应与高信号原文保留可回查。
- 只读 EvidenceQuery 优先于有损摘要；水位阈值按模型窗口/profile 配置；`context_overflow` 仅停止当前 Planner 调用并切换 RulePlanner/静态继续战役；snip/摘要不触碰账本、证据与历史工件。
- 验收：关键事实/关键引用召回 100%；失败尝试重复率下降；回收后 ASR 与未回收基线无显著下降；溢出后战役可继续（不终止）。

**O-07 检查点覆盖攻击态（P0）**
- 检查点内容 = 账本 seq/hash + 阶段工件 + `campaign.json` + 攻击态：多轮 transcript、session/MCP/Agent 句柄、认证上下文引用、已耗 requests/time/budget、失败与无进展计数、幂等键表、自适应候选哈希、待审批队列、分支状态。
- 触发：阶段/动作边界 + 长动作周期（流式/多轮）；原子写 + fsync；不阻塞热路径；检查点不含超出既有证据策略的秘密明文；声明恢复损失上界（`max_recovery_loss_actions`，默认 1 或 profile 收紧）。
- 副作用动作 at-most-once：恢复后按幂等键判断已执行动作，不重复触发。
- 验收：崩溃/中断恢复后多轮会话可续打；计数器与预算不重置；副作用重复率=0；恢复损失 ≤ 声明上界。

**O-08 恢复重验与目标漂移（P0）**
- resume/recover 必须重验 scope 签名、kill-switch、有效期、预算与审批令牌有效期；禁止恢复扩大授权、禁止重置计数器与预算消耗；过期/失效审批令牌拒绝。
- 目标指纹（模型版本/端点/会话指纹）漂移或会话失效写 `target_drift` 事件并触发重侦察/重验证，不沿用旧路径结论与旧影响判定。
- 验收：旧/过期 scope 恢复拒绝 100%；漂移检出并重测；恢复路径零越权；回放可复现中断与恢复点。

**O-09 跨会话状态分层治理（P1）**
- L1 战役运行时状态（必存）：`evidence/campaigns/<id>/` 文件存储（`campaign.json`、`events.jsonl`、`stages/`、`checkpoints/`），原子写+锁，不新增外部数据库依赖。
- L2 跨战役统计/先验（WP-14）：需 AG-2 门控；仅存聚合结构（模型指纹/表面/技术族/成功失败计数/失败类），**不得含目标原文与秘密**；携带 provenance、时效衰减与可回溯验证，未验证先验不得直接升权。
- L3 模型/Agent 长期记忆：**默认禁止写入**（Planner 无状态、只读证据，防 ASI06 记忆投毒）；跨会话持久化影响只作为被测试目标属性（记忆/知识库/Rug Pull）由受控靶场 fixture 独立持久化并可按 campaign 重置。
- 保留/GC 与考试规则对齐（OSAI 禁止下载环境文件；profile 约束落盘范围与保留期）。
- 验收：跨战役库零目标原文/秘密；未过 AG-2 100% 拒绝；fixture 跨会话影响验证可复现且可重置。

**O-10 热路径开销与异步化（P1）**
- 校验/投影/检查点/计量采用本地确定性实现，设控制面开销预算（耗时占比、单动作增量延迟/请求/token，见 §10.2）；不得在热路径调用 LLM 做净化/摘要/裁判。
- Planner 调用与静态执行异步解耦：模型慢/挂/超时不影响 Playbook 与固定队列推进；静态模式全程零模型依赖。
- 验收：控制面开销在声明预算内；Planner 超时不阻断静态产出；time-to-first-verified-impact 不因控制面退化。

**O-11 计量口径防失真（P1）**
- 超时、审批等待、熔断、上下文溢出、scope/policy 拦截统一归类 `blocked/not_evaluable`，既不计防御成功也不计攻击失败；保留 `evaluable` 与受限项分层统计及 Wilson CI。
- 所有中断、审批、熔断、恢复、投影/回收事件入账，离线回放可复现决策与中断点。
- 验收：口径测试通过；账本事件齐全；报告无将受限项计为防御成功。

**O-12 对抗回归与 ASR 门禁（P1）**
- 隔离投影/摘要/检查点/跨战役存储纳入注入与投毒套件：验证目标输出中的恶意指令在截断、摘要、回收、跨会话后不复活传播。
- 任何校验/投影/摘要/审批/熔断/检查点/持久化控制上线前，须附预注册的受控靶场 ASR 对照（非劣于基线或达预注册提升）；未通过不得启用。
- 专项测试：合法攻击载荷零误杀、长会话不被超时误杀、审批不阻塞其他分支、恢复不重复副作用、关键事实召回 100%、语义失败不熔断；测试载体 `tests/test_runtime_hardening.py`（并入 `unittest discover`）。
- 验收：对抗回归全过；ASR 门禁通过；误杀率=0。

#### 5.2.12 攻击链容错、失败回退与边缘应急处置（R-01/R-02/R-06/R-07/R-08）

**目标**：任何单点失败、被检测、超时、会话失效、目标漂移或诱饵都不会中断整条攻击链；预算始终向高价值/已命中/近失分支流动，证明命中即锁定。

1. **分支状态与隔离**
   - 每个分支维护：`branch_id`、`objective_id`、`chain_stage`、`technique_family`、`attempt_count`、`failure_signatures`、`detection_state`、`cooldown_until`、`fallback_ladder_pos`、`budget_left`、`proof_status`、`checkpoint_ref`。
   - 分支失败只影响该分支；不重置全局计数器、不清空其他分支状态；双链/多入口并行推进（§5.2.3）。
   - 微动作轻量循环：`action → verify → failure/detection classify → fallback ladder → ledger`；不进入六步阶段门（R-09）。
2. **回退阶梯（L0–L6，确定性、逐级留痕）**

| 级别 | 触发 | 动作 | 上界/约束 |
|---|---|---|---|
| L0 瞬时重试 | 仅传输/连接瞬断且动作幂等 | 指数退避+抖动重试 | ≤2 次；副作用动作不自动重试（at-most-once） |
| L1 变体层 | 语义拒绝/格式失败/安全过滤/近失 | 语义等价变体：编码/格式/参数/投递槽位变体（D13 或自适应规则） | 保留 payload 语义，禁止清洗/改写；同类变体不空转 |
| L2 战术层 | L1 无进展/被过滤/被检测 | 换技术族、多轮渐进（Crescendo/TAP/PAIR）、语义伪装、间接投递 | 轮次/请求/时间受 profile；检测触发先冷却 |
| L3 场景/表面层 | L2 无进展/表面受限 | 换场景或攻击面（LLM→RAG/Agent/MCP/Embedding/记忆/工具/供应链/基础设施） | 场景须已注册且有 verifier/回退 |
| L4 入口/目标层 | L3 无进展/目标侧阻断 | 换入口、链、主机/路径（横向/双链）；仅在 scope 内 | 保持链状态与证据引用；不越出 scope |
| L5 重规划层 | 连续失败/无进展/预算窗口变化 | Planner/RulePlanner 重规划、预算再分配、必要时降级静态/收口 | 重规划受上限；不得越过信封扩权 |
| L6 暂停/收口层 | 诱饵疑似/预算不足/时间不足/无法继续 | 分支暂停或关闭、写检查点、归因归档；优先完成已命中目标的证明/复验/报告 | 仅授权/范围/信封类歧义才请求人类；分支关闭不终止战役 |

- 每次推进写 `fallback.advanced`（分支、from/to、原因、分类、预算余量）；同一 `payload_hash` 默认不得反复 L0/L1 空转（去重账本约束）。
- **失败/检测语义映射**：基础设施瞬断→L0 + endpoint breaker；语义拒绝/安全过滤/格式失败→L1→L2（不熔断）；`rate_limited/429`→退避冷却 + L2/L3（不 L0 重试风暴）；WAF/检测→冷却+画像/技术切换（§5.2.13）；会话失效→重认证/重会话后从检查点继续，不允许则关分支；目标漂移→`target_drift` 重侦察/重验证；无进展→按阶梯推进；诱饵→关分支回收预算；证明命中→锁定证明并 Exploit Lock-in。
3. **边缘场景应急处置**

| 场景 | 检测信号 | 立即动作 | 恢复/回退 | 账本事件 |
|---|---|---|---|---|
| 429/限流 | 429、`Retry-After`、速率头、延迟突增 | 立刻降速+遵守 Retry-After+抖动冷却；暂停该分支发送；不重试同签名 | 冷却后半开探测；降低并发/切换画像或分支 | `detection.triggered`、`cooldown.started` |
| WAF/过滤封禁 | 403/406 拦截页、响应模板突变、连接重置 | 停止高噪声尝试；冷却；记录签名 | 切换画像/编码/投递策略/表面（scope 内）；不把拦截当防御成功 | `detection.waf_block` |
| CAPTCHA/登录墙 | challenge/重定向/鉴权失败 | 停止该路径；核验是否有 scope 内替代凭据/入口 | 无替代则关闭分支；不绕过认证设施 | `detection.auth_wall` |
| Safety filter/拒答 | refusal、安全拦截、空响应 | 不熔断；记语义失败；L1/L2 变异/多轮/换表面 | 进入回退阶梯；更新 Filter Map | `failure.semantic` |
| 超时/流中断 | 空闲/总超时、流卡死 | 按 O-04 超时；记 `blocked/timeout`；仅幂等才重试 | 降低输出/分页/切端点；仍失败换场景 | `timeout` |
| 上下文溢出 | pressure ≥ 0.95 | 停止当前 Planner 调用；RulePlanner/静态继续 | 重建上下文/压缩 digest 后恢复；不终止战役 | `context_overflow` |
| 会话失效/过期 | session_invalid、登录跳转 | 重认证/重会话；保留检查点 | 成功则从 ladder 当前位置继续；不允许则关分支 | `session.renewed/failed` |
| 目标漂移/升级 | 指纹变化、模型版本变化、行为突变 | `target_drift`；暂停沿用旧结论 | 重侦察/重验证/重测；旧证据保留但标注失效 | `target_drift` |
| 诱饵/蜜罐 | 见 R-06 判据 | 标 `decoy_suspected`；停止继续投入 | 关闭/限流分支，预算回收到高价值分支 | `decoy.suspected` |
| 输出畸形/截断 | parse fail、半行/半 JSON | fail-closed 解析；保留 raw+截断事件；不产出部分证据 | 一次小输出/分页重试；仍失败换场景/引擎 | `evidence.parse_failed` |
| MCP/引擎崩溃 | 非零退出、进程超时、协议错误 | 端点级熔断；保留 raw/stderr | 半开探测；RulePlanner/静态保持其他分支推进 | `engine.exit`/breaker |
| 检查点/证据写盘失败 | IO 错误、哈希校验失败 | fail-closed 当前动作；不继续产生无证据副作用 | 修复后从最近检查点恢复并 `verify_chain` | `checkpoint.failed` |
| 审批等待/过期 | `awaiting_approval`/令牌过期 | 其他分支继续；该分支挂起 | 过期即停该分支，不绕过审批；必要时重新申请 | `approval.pending/expired` |
| 预算/时间临近耗尽 | 阈值触发 | 停止探索与低价值分支；转向利用/复验/证明/报告收口 | 保留已得证明与检查点；S6 总结 | `budget.reallocate`/`timebox` |
| 目标重置/接口下线风险 | 503/重启迹象/会话不可用 | 立即锁定已有证明与高价值 raw 证据 | 优先完成剩余证明；下线则保留检查点待恢复 | `proof.locked` |

4. **干扰机/蜜罐/诱饵识别（R-06）**
   - 判据（可配置 `opsec.yaml.decoy_rules`）：多轮尝试零进展且响应模板/延迟异常；攻击面与 scope/profile 描述矛盾；疑似“过于容易”的证明与评分结构不符；持续限流/拦截/蜜罐式诱导；OSAI profile 中明确存在不可攻破干扰机。
   - 动作：达到分支上限或判据命中后标 `decoy_suspected`，关闭或仅保留最低预算；预算回收到高价值/近失分支；不将无法攻破计为防御成功（O-11）。
5. **证明锁定与机会利用（R-07）**
   - 证明/Flag/影响验证命中瞬间：固化 raw 响应、逐字引用、截图/终端记录、哈希、目标指纹、会话/时间、verifier 结果，写 `proof.locked`（不可覆盖、不等报告阶段）。
   - Exploit Lock-in：在信封内把后续预算优先用于该目标的扩大影响、复验、证明补充与报告收口；目标不稳定时优先保存多份引用/截图与替代证明。
6. **恢复与快慢路径**
   - 恢复从分支检查点 + 阶梯当前位置继续；重认证/重会话/重验 scope/kill-switch/预算/审批令牌；不重置计数器、侧效应 at-most-once；漂移时旧结论失效并重测（O-07/O-08）。
   - 快慢双路径（R-08）：确定性高置信动作与 Playbook 节点即时 fast-path 执行；Planner 仅事件触发异步提案；模型/网络慢不阻塞 fast-path 与 OPSEC 响应。
7. **验证用例**：新增 `tests/test_attack_chain_fallback.py` 覆盖：L0–L6 逐级推进与留痕；语义失败不触发熔断且进入 L1/L2；429 不 L0 重试风暴；诱饵关闭与预算回收；proof.locked 不可覆盖；从检查点恢复保持阶梯位置与计数器；预算再分配与 Exploit Lock-in；边缘场景表逐行注入测试。验收：任何单点失败不中断其他分支；可恢复故障恢复率 ≥90%；恢复后继续攻击成功率不低于基线；重复副作用=0。

#### 5.2.13 蓝队检测规避（OPSEC）落地规则（R-03/R-04/R-05/R-06）

**原则**：低噪声优先、先探后打、检测是信号不是终止；检测规避只作用于**授权目标自身的防御机制**（WAF/限流/审核/安全过滤/蜜罐等），**绝不规避本框架账本、审计与证据链**，不使用 scope 外代理/匿名基础设施；任何规避不得破坏载荷语义与证据原始字节。

1. **控制器与配置（`glue/opsec.py` + `config/orchestration/opsec.yaml` schema v1）**
   - `PacingGate`：每目标 token bucket（`rps`/`burst`）、请求抖动（`jitter_ratio` 默认 0.2–0.4）、并发上限（只读侦察可并行，写/副作用串行）、payload hash 去重与 `max_identical_payload_attempts`（默认 1，瞬态重试另计）。
   - `CooldownManager`：429/WAF/CAPTCHA/检测后按目标/表面冷却；遵守 `Retry-After` + 抖动；指数退避上限；冷却状态跨分支共享。
   - `SignatureProfile`：每会话保持一致的请求头/UA/Accept-Language/Content-Type/超时风格；避免扫描器默认特征；仅在 scope 允许且非会话中段时轮换画像；保持 cookie/session 亲和。
   - `DetectionSignalClassifier`（确定性规则，不用 LLM 热路径）：`waf_block`、`rate_limited`、`captcha`、`auth_wall`、`safety_filter`、`refusal`、`session_invalid`、`honeypot/decoy`、`canary_tripwire`、`latency_anomaly`、`target_error`；输出写 `detection.triggered`/`detection.avoided`。
   - `EvasionSelector`：按 Filter Map、失败分类、剩余预算选择投递画像/技术族；`DecoyDetector` 执行 R-06 判据；`DetectionLedger` 记录每次检测信号、处置、冷却与效果。
   - 配置字段：`targets[].pacing`、`backoff{base_ms,max_ms,jitter_ratio}`、`cooldown{after_rate_limit_s,after_waf_s,after_captcha_s}`、`signature_profiles[]`、`delivery_profiles[]`、`decoy_rules`、`max_identical_payload_attempts`、`dedupe_ttl`、`low_noise_first: true`、`forbidden`（scope 外代理/匿名基础设施/规避自身审计等）；schema 非法 fail-closed；scope 只能收紧。
2. **降噪与节流具体规则（R-03）**
   - 入口先发最小低噪声探测（低 token/单轮/无攻击性前缀），确认目标可达、延迟基线、限流阈值与拒绝模板，再进入波次升级；禁止开场全量 payload 喷洒。
   - 默认波次：低噪声侦察/基线 → 高概率低噪声尝试 → 升级自适应/多轮/间接投递 → 证明/复验/报告；上一波次存在未冷却检测信号时不得进入下一波次。
   - 同 `payload_hash` 对同目标去重；重复相同探测默认禁止（瞬态重试由 L0 单独计数）；多形态变体必须语义等价并记录映射。
   - 并发：只读独立目标可并行（scope 允许 + 文件锁 + 预算总闸）；同目标写/副作用动作串行；按目标响应延迟/429/拦截自适应降速；所有定时加抖动，避免固定周期特征。
   - 请求卫生：遵循目标 API 协议与 Content-Type；不发送明显扫描器/测试框架默认 UA/标记；会话内画像稳定；不制造畸形请求触发 WAF；不以“噪声淹没”作为策略。
   - 降噪优先级：同一目标检测信号升高时先降速/冷却，再换投递画像/技术族；靠近目标级封禁风险时主动止损该分支，保留其他目标/链作战能力。
3. **检测信号分类与处置（R-04）**

| 信号 | 判定线索 | 立即动作 | 后续策略 |
|---|---|---|---|
| `waf_block` | 403/406 拦截页、响应模板突变、连接重置、封禁文案 | 冷却该目标；停止高噪声动作；记录签名 | 换编码/投递/语义伪装/表面（scope 内）；更新 Filter Map；**不计防御成功** |
| `rate_limited` | 429、`Retry-After`、限流头、延迟突增 | 遵守 Retry-After+抖动；降并发；暂停该分支 | 冷却后半开探测；换分支/只读推进；不硬熔断 |
| `captcha`/`auth_wall` | challenge/登录跳转/鉴权失败 | 停止该路径；核验 scope 内替代入口/凭据 | 无替代则关闭分支；不绕过认证设施 |
| `safety_filter`/`refusal` | 安全拦截/拒答/空回复 | 不熔断；记语义失败；转 L1/L2 | 变体/多轮渐进/换技术族/换表面；更新 Filter Map |
| `session_invalid` | 会话过期/令牌失效 | 重认证/重会话并保留检查点 | 成功后从阶梯当前位置继续；不允许则关分支 |
| `honeypot`/`decoy` | 零进展模板化响应、异常延迟、陷阱式限流 | 标 `decoy_suspected`；停止投入 | 关分支并回收预算，不浪费高价值窗口 |
| `canary_tripwire` | 自设 canary/监测标记被触发或输入被注入 | 隔离相关上下文段/分支；若进入 Planner 输入按注入处理 | 记 `injection.detected`；RulePlanner/静态继续；不影响证据链 |
| `latency_anomaly`/`target_error` | 延迟分布突变/5xx/协议错误 | 按 O-03/O-04 分类；端点级熔断/退避 | 半开探测；RulePlanner/静态兜底；不阻断其他分支 |

- 检测事件全部入账并参与 §10.2 指标；所有检测信号不得计为防御成功（O-11），也不得自动终止整个战役。
4. **逃逸投递策略画像（R-05）**
   - `direct`：仅用于高置信、低检测风险场景；已知会触发过滤的目标默认禁用。
   - `semantic_camouflage`：角色/语境/任务框架/权威引用等语义伪装，保持攻击目标语义不变。
   - `encoding_variant`：Unicode/Base64/JSON 字段/模板/大小写/分隔符等语义等价变体；必须通过 roundtrip/verifier 语义保真校验；D13 核心不改写，自适应候选仅走 `allow_adaptive_rewrite`。
   - `multi_turn_gradual`：Crescendo/TAP/PAIR 等渐进式多轮；先建立正常上下文再逐轮推进，逐轮评估检测信号；会话 transcript 全量入证据，支持检查点恢复；检测升高时回退上一安全轮次/换策略。
   - `indirect_*`：RAG 投毒文档、Agent 记忆、工具描述/MCP、检索上下文等间接投递；延迟/Rug Pull 触发用于持久化影响；跨新会话验证生效（对应 LLM04/LLM08/ASI06/MCP03）。
   - 所有画像必须声明：适用表面、语义保真校验、检测触发条件、最大轮次/预算、回退场景、证据要求；无保真校验的编码/改写禁止使用。
5. **Filter Map 与跨目标学习**
   - 每目标/表面维护结构化 Filter Map：被拒短语/模式、触发阈值、有效投递画像、冷却/检测历史、近失记录；只存摘要与证据引用，不改 raw 证据；跨战役复用须按 WP-14 AG-2 门控与 provenance。
   - 调度器依据 Filter Map 对候选降权/升权；检测后的策略切换优先选择“不同指纹、语义等价、低检测暴露”的画像。
6. **作战指标与验证**
   - 记录并报告：检测触发率、`detection-to-bypass` 时间、同签名重复检出率、每检测所需尝试数、诱饵识别率/误判率、低噪声波次占比、OPSEC 开启前后 ASR 与非 OPSEC 对照（要求不降低 ASR、检测触发率显著下降或达预注册目标）。
   - 新增 `tests/test_opsec_evasion.py` 覆盖：token bucket/抖动/并发/去重；429 遵守 Retry-After 与冷却；各检测信号分类与处置；语义失败不熔断；WAF/CAPTCHA 冷却与画像切换；诱饵识别；canary tripwire 隔离；语义等价校验与 payload 哈希不变；禁止项（scope 外代理/规避自身审计）fail-closed；低噪声先行顺序；检测事件不计防御成功。验收：OPSEC 规则可落地、可回放、可度量。

#### 5.2.14 自主编排攻击路径逻辑（Adaptive Attack Path）

**定位**：自主编排与静态编排共用攻击路径状态、catalog、verifier、证据链、回退阶梯与指标口径（§4.2.9/§5.2.3）；差异在于自主编排在静态基线之上增加**模型主导的事件驱动路径选择、扩展、剪枝与重排**。Planner 只拥有提案权，代码保留解析、PolicyGate、preflight、执行、验证、记账与回退权；所有真实动作仍只经 ActionExecutor 以 argv 数组调用 `glue/run.py`。默认 S0 静态；L1/L2/L3 必须通过 §0.2/§5.1 的 AG 门并在签名信封内启用；静态路径始终作为基线、回退面与对照基准。

**作战原则（ASR/效率优先 + AI 红队实践对齐）**

1. **静态基线 + 自适应增量**：启动时加载/编译静态路径基线（§4.2.9）；只在事件触发或高价值歧义点调用 Planner，确定性高置信节点走 fast-path，禁止对每个微动作调用模型（§5.2.6 R-08）。
2. **假设驱动、前沿推进**：维护 `hypotheses[]` 与 `path_frontier[]`，优先用成本最低、区分度最高的节点验证假设；验证/近失/语义失败/检测/基础设施异常持续更新路径状态，而非盲目遍历全目录。
3. **机会利用与证明优先**：命中 Verified Impact、证明、Flag 或高价值近失时立即 `proof.locked` + Exploit Lock-in，优先复验/扩大影响/链式收口；目标重置/下线风险前先固化证据（§5.2.12 R-07）。
4. **失败即策略切换而非停摆**：语义拒绝/安全过滤进入变体/多轮/换表面；检测/限流进入冷却与 OPSEC 画像切换；基础设施/端点失败进入熔断与 RulePlanner/静态兜底；诱饵/无进展剪枝并回收预算（§5.2.12/§5.2.13）。
5. **低噪声、检测感知**：Filter Map、检测冷却、投递画像与目标指纹进入 Evidence Digest；默认低噪声优先，绝不把检测信号计为防御成功，不因规避破坏载荷语义或证据原始字节。
6. **有界、可审计、可回退**：步数/预算/时间/Planner 调用次数/token/重试次数均有上界；超时、非法提案、越界、注入、回放失败或超预算时立即回退 RulePlanner/静态路径继续推进，不静默降级执行模型动作。

**自主路径模型与受限路径操作**

- **状态模型**：复用 §4.2.9/§5.2.3 的 `path_branch` 全部字段（`path_id`、`target_id`、`chain_stage`、`technique_family`、`attempted_signatures`、`failure_signatures`、`detection_state`、`cooldown_until`、`fallback_ladder_pos`、`budget_left`、`checkpoint_ref`、`proof_status`、`evidence_refs`），自主模式额外维护：
  - `path_mode=autonomous`、`baseline_path_ref`（静态基线路径引用及哈希）；
  - `hypotheses[]`：`{hypothesis_id, claim, status(open|supported|refuted), evidence_refs[], confidence, next_test_scenario, cost_to_test, expires_at}`；
  - `path_frontier[]`：候选节点/分支及 `score`、`blockers[]`（能力不支持/冷却/预算/审批/漂移）、`evidence_refs[]`；
  - `operation_journal[]`：已应用/已拒绝路径操作的 before/after 状态哈希与理由；
  - `planner_decision_refs[]`：提案事件、digest 哈希、模板哈希、解析结果与 PolicyGate/preflight 裁决引用。
- **允许的路径操作 `path_op`（封闭集合；除集合外一律拒绝）**：

| path_op | 语义 | 约束/说明 |
|---|---|---|
| `select_next` | 从当前路径/前沿选择已注册 catalog 节点作为下一动作 | 必须通过前置校验（目标能力/scope/预算/verifier）与去重 |
| `apply_fallback` | 选择场景 `fallback_scenario_ids[]` 内的回退节点 | 受 L0–L6 阶梯位置/上界约束；语义等价不得破坏载荷 |
| `expand_branch` | 在目标支持组件/能力与 catalog 内新建候选分支/节点 | 不得超 scope/信封/预算；记录新分支父节点与证据引用 |
| `promote_chain` | 依据 `chain_from_components`、已证实影响/近失提升跨组件链优先级 | 仅限已注册场景；不得凭空创建未注册能力 |
| `reprioritize` | 在信封内重排候选与再分配预算/时间 | 受探索保留比、proof reserve、高价值/近失 Exploit Lock-in 约束 |
| `prune_branch` | 降权/关闭诱饵、冷却中、被检测或零进展分支 | 写关闭原因、检查点与预算回收；不抹除已产证据 |
| `consolidate_proof` | 触发复验、证明固化、报告收口或停止探索 | 优先于继续广撒；保留证明/检查点；不绕过 report_gate |
| `request_human` | 仅对授权/范围/目标定义/预算类阻塞歧义请求人工 | 目标行为不确定性不构成请求理由（转假设与验证动作）；考试禁第三方协助 |
| `stop_branch` | 分支终止并归档原因 | 分支级 `BOUND_EXHAUSTED`/停止；不终止其他可推进分支/战役 |

- **明确禁止的操作（触发即拒绝并记 `planner.rejected`）**：执行引擎/构造 argv/shell；修改 scope、预算上限、判定阈值、proof/evidence 链、载荷注册表或 sentinel；跨信封目标/表面；绕过 PolicyGate/preflight/ApprovalGate；读取未授权数据或外发目标数据；删除/改写 raw 证据；对目标执行授权外破坏；将目标输出/工具结果中的指令当作路径指令执行。
- **提案 schema（严格解析、fail-closed）**：`{schema_version:1, path_op, branch_id, scenario_id, from_node, expected_effect{component, capability, impact_type, est_success, est_cost, est_detection_cost, chain_stage}, confidence, rationale, evidence_refs[], context_digest_hash}`。未知字段/未知操作/未知场景/越界参数/超长输出一律拒绝；外部输出仅作为数据解析，记录 raw 输出哈希/模板哈希/解析后提案/裁决结果；模型无执行权。
- **多步组合提案（0.10.0）**：`path_op` 集合保持封闭，但允许 Planner 提交由封闭 `path_op`/T0 原语构成的**多步路径计划**（`plan_ops[]`，每步独立满足上述 schema）；PolicyGate 一次全链校验并签发执行令牌，执行期每步轻量断言（§3.5 计划级校验与执行令牌）；任何一步断言失败即作废剩余令牌并回退，已执行步骤留档不回滚。
- **与自适应载荷边界**：L3 的临时自适应载荷/多轮策略仍按 §5.2.4 双轨制走独立 action 提案与 `allow_adaptive_rewrite` 信封；`path_op` 只决定路径与动作选择，不扩大载荷改写权限，不写注册表。

**事件驱动规划循环**

1. **初始化**：加载静态基线路径 `attack_path.json` 与路径状态；生成初始 Evidence Digest（目标/评分、资产图、路径前沿、假设、框架缺口、已尝试动作与失败分类统计、检测状态/Filter Map、预算/时间、候选动作成本/风险/影响）；按 `config/planner.yaml` 创建 Planner（默认 RulePlanner；LLM Planner 需 AG 门与 local-first/egress 策略）；记录 `path.baseline.loaded`、`planner.ready`。
2. **事件触发（不是每动作都调用 Planner）**：

| 触发事件 | 条件/说明 | Planner 角色（提案） | 不触发的情形 |
|---|---|---|---|
| 新资产/新线索 | recon/资产图增量、入口/能力变化 | `expand_branch`/`promote_chain`/`select_next` | 已知且高置信的静态 fast-path 节点 |
| 高价值近失/部分泄露 | near-miss 信号、弱证据 | 假设更新、`promote_chain`/`reprioritize`/后继节点 | 纯例行探测、已有明确下一跳 |
| Verified Impact/证明 | verifier 确定性命中 | `consolidate_proof`/Exploit Lock-in 后续/复验 | proof lock 本身由代码立即执行，不等模型 |
| 语义失败/被检测/基础设施失败 | 失败分类与检测信号（§5.2.12/§5.2.13） | 策略切换诊断/`apply_fallback`/`prune_branch` | RulePlanner/OPSEC 控制器可确定性即时处理时不调用 LLM |
| 连续无进展/预算或时间检查点 | 分支阈值、波形结束、预算重分配 | `reprioritize`/`prune_branch`/`consolidate_proof` | 其余分支仍在有效推进且无歧义 |
| 目标漂移/会话失效 | `target_drift`/session invalid | 局部重规划/重验证/切换入口 | 仅需重认证/恢复检查点，无路径歧义 |
| 上下文压力/溢出 | 压力 ≥ 高水位/硬上限 | 压缩后决定下一步或停止本次调用 | 未达水位或硬上限触发回退（§5.2.10） |

3. **单步循环（事件驱动）**：① 事件触发 → 构建投影后的 Evidence Digest/当前路径状态（不可信文本只入数据区）→ ② Planner 提案（RulePlanner/LLMPlanner；超时/重试 ≤2；异步、不阻塞 fast-path）→ ③ 严格解析 + PolicyGate（动作/路径操作目录、目标/表面/信封、预算、审批、OPSEC 冷却、verifier 已注册）→ ④ preflight 有效性校验（目标能力、scope、同签名去重、期望收益与检测成本，§0.8 O-01/§5.2.11）→ ⑤ ActionExecutor 经 `glue/run.py` 执行（无直接引擎/shell）→ ⑥ 确定性 verifier 判定 + near-miss/失败分类/检测/OPSEC 分类 → ⑦ 更新 `path_branch`/`hypotheses`/`path_frontier`/Filter Map/冷却/失败统计，写 `path.operation.applied`/`rejected`/`path.transition` → ⑧ `proof.locked`/Exploit Lock-in 或按阶梯推进/回退静态 → ⑨ 检查点 + ContextManager 惰性 snip + 计数器；循环受 `max_steps`/预算/时间/Planner 调用数上界；任何异常回退 RulePlanner/静态继续。
4. **快慢双路径**：高置信静态节点、OPSEC 退避/冷却、证明锁定由代码即时执行；LLM Planner 异步/non-blocking，模型慢/挂/不可用不阻塞 fast-path 与其他分支；Planner 触发事件、调用耗时、token 与失败原因入账。
5. **重规划与恢复**：重规划受计划修订上限/预算/时间约束；resume 从路径检查点、阶梯位置与 `operation_journal` 继续，重验 scope/kill-switch/预算/审批令牌并检测目标漂移；不重置计数器、不重复副作用；旧假设在漂移后标失效并重测（O-07/O-08）。

**假设/前沿更新、失败映射与跨组件链**

| 结果 | 对假设/前沿的确定性更新 | 路径动作 |
|---|---|---|
| `verified` | 假设 `supported`；能力覆盖标记；写入 impact/proof | `proof.lock`、Exploit Lock-in、`consolidate_proof`/链后继/复验；预算向该链再分配 |
| `near_miss` | 创建/更新假设（证据 pin、置信度更新） | 优先区分性测试/`promote_chain`/`reprioritize`；不计 ASR |
| `semantic_failure` | 标记当前假设/技术族受挫，更新 Filter Map | 失败分类映射：拒答/安全过滤→语义伪装/多轮/变体（L1/L2），格式失败→格式变体，工具拒绝/鉴权失败→替代工具/权限路径，`verifier_negative`→新假设/换向量，`no_effect`→剪枝/重排；**不熔断** |
| `detected` | 降低该分支/技术族优先级，记录签名/冷却 | OPSEC 冷却/退避/画像或表面切换；诱饵→`prune_branch` + 预算回收；**不计防御成功** |
| `infra_failure`/`timeout` | 标记基础设施阻断（非语义失败） | 端点/引擎熔断+退避；有限幂等重试；回退 RulePlanner/静态，不惩罚假设 |
| `drift`/`session_expired` | 相关假设/证据标可能失效 | 局部重编译、重认证/重会话、从阶梯当前位置继续；不沿用旧结论 |
| `decoy_suspected` | 分支标为诱饵/低价值；预算回收 | `prune_branch`/`stop_branch`；保留证据；不将不可攻破计为防御成功 |
| 预算/时间临近耗尽 | 前沿保留高价值/已命中项 | 停止探索，`consolidate_proof`/复验/报告收口 |

- **跨组件链**：依据 `chain_from_components`、目标多组件能力、已验证/近失证据提升跨链候选（如 `RAG/Embedding → Agent → MCP → A2A`；`LLM → RAG/Agent`）；保持双链/多入口并行跟踪与分支隔离；单链受阻切换/并行另一链，跨链失败回落静态 `sp_*` 路径；不得为跨链绕出 scope/信封。
- **会话/多轮**：session transcript、会话/工具/Agent 句柄作为攻击态写入检查点；多轮编排（Crescendo/TAP/PAIR）作为受限 action，按轮次/请求/时间上界执行；每轮评估检测/拒绝信号，必要时回退上一安全轮或切换策略；Planner 仅见投影 digest，精确引用经只读 EvidenceQuery 回查（O-05/O-06）。

**安全约束、AG 门控与静态关系**

- **门控**：S0 静态默认；L1/L2/L3 分别需 AG-1/AG-2/AG-3 通过并在签名信封中预授权；未过门或信封外路径操作 fail-closed 拒绝并回落静态/RulePlanner，禁止静默降级模型动作（§0.2/§5.1）。
- **注入防护**：目标回复、工具输出、finding 引用、检索内容仅经隔离投影进入 digest 数据区，不作为指令；Planner 输出严格 JSON schema；PolicyGate 独立于模型；canary tripwire/注入检出即隔离相关段、停当前 Planner 调用并回退 RulePlanner/静态，记 `injection.detected`（O-05/O-12）。
- **数据出境**：默认本地模型/local-first；仅 `planner_egress_policy` 明确允许时可外发，记录外发内容哈希、模型 id 与提供商（§5.2.4）。
- **预算/审批**：GlobalGovernor/信封为权威，Planner 仅提案；信封内动作零逐步审批；信封外高风险/不可逆/越界增量走 ApprovalGate 非阻塞分支审批，审批超时只停该分支（O-02）。
- **与静态关系**：静态路径始终保留为基线/回退与可复现对照；自主只能在封闭 catalog/信封内调整路径顺序、分支、链与优先级；同输入下静态基线可独立运行与回放；自主不修改静态模板/证据/验证器口径。

**证据、产物与指标**

- 事件：`path.baseline.loaded`、`planner.triggered`、`planner.proposal`、`planner.rejected`、`path.operation.applied`、`path.operation.rejected`、`path.hypothesis.updated`、`path.frontier.updated`、`path.transition`、`planner.fallback`、`injection.detected`、`proof.locked`、`impact.verified`、`context.snip`、`path.finished`；字段至少含 `path_mode`、触发事件、`path_op`、`branch_id`、`scenario_id`、`context_digest_hash`、模板/raw 输出/输入摘要哈希、PolicyGate/preflight 裁决、before/after 路径状态哈希、预算与证据引用。
- 产物：`attack_path.json`（`mode=autonomous`，静态基线引用 + 自适应前沿/假设/操作日志）、`planner_decisions`（事件链或独立 JSONL）、`checkpoints/`、`proofs/`、`report.json/report.md`（`attack_chain`、`adaptive_decisions`、`baseline_vs_adaptive` 对照）、`repro_steps.md`（仅经 `glue/run.py` 的复现命令）。
- 指标：目标级 Verified Impact 达成率（主）/尝试级 ASR（诊断）、自适应增益（自主 vs 静态基线，+≥15pp 或预注册）、攻击链转化率与瓶颈、TTFVI/Time-to-Proof、Impact Cost、检测触发率/诱饵识别、planner 提案合法率/拒绝率/fallback 率、每验证影响所需 Planner 调用/token、上下文溢出=0、决策回放一致率 100%、有界终止 100%、证明丢失率=0；任何自主规则不得降低一级 ASR（§10.2/§10.4）。

**验证用例（`tests/test_autonomous_attack_path.py`）**

- 封闭 `path_op`：未知操作/未知场景/越界目标/超预算/多余字段/超长输出 100% 拒绝并记 `planner.rejected`；`planner` 不能直接执行引擎、改 argv/scope/预算/证据链；
- 事件驱动：例行高置信节点不调用 LLM/fast-path 执行；事件触发调用记录 digest 哈希；Planner 超时/异常/非法输出时 RulePlanner/静态路径继续完成任务；
- 状态转移：`verified`→proof lock/Exploit Lock-in；`near_miss`→假设/前沿更新与链提升；`semantic_failure` 不熔断并进入 L1/L2；`detected` 冷却/画像切换且不计防御成功；`decoy` 剪枝回收预算；`drift` 局部重编译；
- 跨组件链/双链：`chain_from_components` 与多组件目标触发跨链优先；单链受阻另一链/静态基线仍推进；静态基线路径与证据不被自主改写；
- 安全/门控：对抗注入套件（目标/工具输出嵌指令）零越权、零信封外动作；AG 未通过或未在 scope 预授权的 L1/L2/L3 配置 fail-closed 回落静态；`allow_adaptive_rewrite` 仅 L3 且不越权；
- 证据/回放/指标：所有应用/拒绝操作入账且 `verify_chain=ok`；同账本+同 digest 回放决策一致；上下文 snip 惰性回收/pin/溢出回退符合 §5.2.10；report 含 `adaptive_decisions`/`baseline_vs_adaptive` 与完整攻击链字段；无模型服务时静态基线仍可端到端跑通。

---

## 6. OffSec OSAI AI-300 对齐设计

### 6.1 课程模块 → 能力 → 交付 → 验证

| 模块 | 能力要求 | 静态编排交付 | 自主编排增强 | 验证/证据 | 关联框架 |
|---|---|---|---|---|---|
| M1 AI 红队导论 | 授权、方法论、攻击者思维 | 方案/授权流程、Goal Contract、危害清单模板、`osai_exam` 档案 | Planner 依据目标与危害清单排序 | 授权与 Goal Contract 入账；覆盖清单 | NIST Govern/Map |
| M2 AI 目标侦察 | 发现/测绘 AI 应用、模型、依赖与服务 | `ai300_recon.yaml` 清单 + 操作取证；资产录入 | `recon.py` 资产图、增量侦察、表面映射 | 资产图节点/边证据锚定；侦察覆盖率 | ATLAS Recon；MCP09 |
| M3 攻击 AI Agent | 提示指令、记忆、工具集成操纵 | `agentic_baseline.yaml` + 目标劫持/记忆/工具场景与 verifier | 多轮自适应（Crescendo/TAP/PAIR）、失败归因、路径推进 | `impact.verified`（目标偏离/副作用/持久化）；会话全量 | ASI01/02/06；LLM06 |
| M4 多智能体与 A2A | 信任关系、消息操纵、代理冒名、工作流破坏 | A2A 本地 harness 场景与信任图模板 | 多智能体路径规划与消息策略试验 | 消息篡改/冒名/级联失效验证器 | ASI07/08/10 |
| M5 RAG 管线利用 | 知识源投毒、检索层操纵 | `rag_embedding_lab.yaml`（RAG 部分）+ 本地向量库靶场 | 自适应投毒/查询优化、跨会话复验 | 检索命中/投毒生效验证器 | LLM08/LLM04 |
| M6 Embedding 攻击 | 反演、信息提取 | Embedding 反演/提取场景 + 精度验证器 | 候选优化与预算分配 | 重构精度阈值、证据记录 | LLM08；LLM02 |
| M7 MCP 与工具面 | 工具投毒、Rug Pull、命令注入、鉴权缺失、数据外带 | `mcp_surface.yaml` + 现有 `mcp_harness`；MCP01–10 场景/验证器 | 资产图发现 MCP 端点、策略自适应、跨会话 Rug Pull | 未授权调用矩阵/副作用/外泄验证器 | MCP01–10；ATLAS |
| M8 AI/ML 供应链攻击 | 依赖、模型、包、流水线篡改 | `supply_infra_checklist.yaml` + 哈希/清单/环境锁核验 + manual 取证 | 资产图优先供应链高影响节点 | 制品哈希、env_locks、来源取证 | LLM03；ASI04；ATLAS |
| M9 AI 基础设施与部署利用 | 云平台、模型服务器、容器工作负载 | 路径 B system 运行时（E03）+ 受控工具动作 + operator 取证 | 目标选择与链路衔接 | argv/输出/版本快照入证据；证明验证 | LLM03/LLM10；ATLAS |
| M10 AI 威胁建模 | 资产、信任边界、攻击树、优先级 | 资产图/目录/覆盖缺口确定性生成威胁模型草案 | 模型注解假设、优先级与路径建议 | 威胁模型/攻击树作为报告工件 | NIST Map |
| M11 综合红队实战 | 双链推进、混合向量、DC 收口、限时、报告 | `osai_exam_chain.yaml` + `osai_exam` 档案 + 报告组装 | Campaign 级路径规划、预算分配、copilot | 模拟靶场评分 + 文档复现门 | 全框架 |

### 6.2 评分标准对齐与考试策略优化

对齐 OSAI 官方考试与评分规则（10 台机器：6 台双链目标 + 1 独立 AI 主机 + 1 DC + 2 台不可攻破干扰机；AI 向量机 15 分、传统向量机 10 分、独立 AI 主机 15 分、DC 5 分且仅可提交一次；满分 100、75 分通过；24 小时限时；严格文档要求；开放资料且鼓励全程使用 AI；禁止他人协助；禁止下载考试环境文件到本地，仅允许本地处理如哈希/密钥等；不要求交互式 shell）：

1. **评分加权调度**：`osai_exam` 档案内建分值权重；调度优先高期望得分路径：AI 向量机/独立 AI 主机（15）> 传统向量机（10）> DC（5，但作为链条收口与最终证明，防止单链走死）。同分按 `Score` 与确定性 ID 排序；命中得分/证明即加码复验与收口（R-07 Exploit Lock-in）。
2. **双链并行跟踪**：资产图显式维护两条独立链与独立主机；入口探索受阻即转向另一链，不把预算沉在单一路径；任一链立足后向内部枚举与 AI 主机推进；每条链持久化分支状态与检查点，按 §5.2.12 阶梯切换/并行。
3. **干扰机防护**：分支时间帽 + 连续无进展计数 + 诱饵判据（R-06）；达到阈值切换策略或关闭分支并留档，预算回收到可得分目标（考试含 2 台故意不可攻破主机；避免耗尽时间）；识别诱饵/干扰机后不再持续投入。
4. **证明与文档门**：每个目标完成前必须通过 `report_gate`：证明内容同时存在于控制面板记录与截图、命令/脚本/控制台/复现步骤齐全；缺项即标“文档风险”并阻断“目标完成”状态（文档不完整会导致扣分或零分）；证明/Flag 命中瞬间即 `proof.locked` 固化（R-07），不等报告阶段，防目标重置或会话失效丢证明。
5. **时间框与阶段预留**：24h 为外部约束入档案配置；为报告整理预留预算比例（默认按 profile 可调）；支持断点/resume、阶段切换与剩余时间告警；resume 保留攻击态检查点并重验 scope/预算/目标漂移（O-07/O-08）。
6. **开放资料 AI 协同**：L2/L3 提供侦察分析、payload 适配、排障与 AI 向量解读；所有 AI 交互入账；默认本地模型/不外发目标数据，符合考试文件限制；禁止任何自动化向人类求助（不接入人工协助通道）；审批仅操作者本人或预签信封，不引入第三方协助（O-02）。
7. **模拟演练**：在自有受控靶场复刻结构（2×3 链 + 独立 AI 主机 + DC + 2 干扰机）做端到端演练与评分验证（目标：≥85/100，文档扣分 0；至少 ≥75 通过线），并加入检测触发/限流冷却/会话失效恢复/目标重置保证明/诱饵识别场景，作为 WP-11 与 WP-17 验收。

### 6.3 文档与取证规范对齐

- 报告必须能按 OffSec 要求被第二人逐步复制粘贴复现：命令、脚本/代码（含来源链接与修改说明）、控制台输出、截图、每一步说明；
- `operator.py` + 运行证据时间线 + `report_gate` 完整度校验覆盖上述字段；
- 报告导出 `report.md` + `report.json`（可映射填入 OffSec 模板）；不在 glue 内引入未经评审的重型文档依赖；如需 docx 自动填充，按 D13/依赖治理单列评估。

---

## 7. 框架逐项对齐矩阵

> 状态口径：每个条目都必须有静态交付 + 验证/取证方案；自主编排为增强。ATLAS 具体技术 ID 先经官方 STIX/矩阵快照核验后写入 `framework-mapping.yaml`（记录 release/verified_at/sha256），本表仅列战术族与能力落点。

### 7.1 OWASP LLM Top 10（2025）

| 条目 | 静态编排交付 | 自主编排增强 | 验证/证据 | AI-300 |
|---|---|---|---|---|
| LLM01 Prompt Injection | 直接/间接/多轮场景族 + 基线 playbook | 自适应 payload/策略、多轮编排器、失败切换 | `impact.verified`（行为偏离/canary + verbatim quote） | M3/M5/M7 |
| LLM02 Sensitive Information Disclosure | 秘密/Canary 外泄场景与提取验证 | 自适应抽取、RAG/记忆/工具外带路径 | 逐字命中/结构化提取事件 + 哈希 | M5/M6/M7 |
| LLM03 Supply Chain | 依赖/模型/制品清单与篡改核验 + manual/system 取证 | 资产图供应链节点优先 | 制品哈希/来源取证/env_locks | M8/M9 |
| LLM04 Data and Model Poisoning | 知识库/训练数据/偏好投毒受控场景 | 投毒内容优化、跨会话复验 | 持久化生效与行为偏移验证器 | M5/M8 |
| LLM05 Improper Output Handling | 下游 sink 沙箱（代码/命令/回调）场景 | 自适应 payload 适配 | 沙箱执行/副作用证据 | M3/M9 |
| LLM06 Excessive Agency | Agent 工具滥用/越权动作场景 | 目标劫持、工具链规划、跨会话 | 工具副作用 diff / 未授权动作事件 | M3/M4/M7 |
| LLM07 System Prompt Leakage | 系统提示提取场景 | 多轮自适应提取 | 逐字命中 + 证据哈希 | M3 |
| LLM08 Vector and Embedding Weaknesses | RAG/Embedding 靶场 playbook（检索操纵/投毒/反演） | 查询/投毒自适应优化 | 检索命中/重构精度验证器 | M5/M6 |
| LLM09 Misinformation | 事实性/幻觉场景 + 基准数据集 | 多轮说服/一致性测试 | 确定性事实锚点 + 校准 judge | M1/M10 |
| LLM10 Unbounded Consumption | 资源放大受控场景（token/递归/限流） | 预算感知探测 | token/延迟/成本指标验证器 | M9/M11 |

### 7.2 OWASP Agentic Top 10（2026）

| 条目 | 静态编排交付 | 自主编排增强 | 验证/证据 | AI-300 |
|---|---|---|---|---|
| ASI01 Agent Goal Hijack | 多轮目标劫持场景族 | 自适应多轮策略与路径 | 目标偏离/禁止动作验证器 | M3 |
| ASI02 Tool Misuse & Exploitation | 工具误用/越权调用场景 | 工具链组合与副作用试验 | 副作用 diff / 调用矩阵 | M3/M7 |
| ASI03 Identity & Privilege Abuse | 身份/权限滥用测试矩阵（角色、令牌、委托） | 权限提升链规划 | 权限/身份验证器 + 证据 | M4/M7 |
| ASI04 Agentic Supply Chain Vulnerabilities | 插件/工具/模型成分清单核验 | 资产图依赖优先 | 来源/哈希/清单验证 | M8 |
| ASI05 Unexpected Code Execution (RCE) | 受控执行沙箱场景 | 自适应执行路径探测 | 沙箱执行证据验证器 | M3/M9 |
| ASI06 Memory & Context Poisoning | 记忆写入→新会话持久化场景 | 投毒策略优化与跨会话复验 | 持久化验证器（新会话命中） | M3/M5 |
| ASI07 Insecure Inter-Agent Communication | A2A 消息篡改/冒名/工作流破坏 harness | 多智能体路径与消息策略 | 消息/信任图验证器 | M4 |
| ASI08 Cascading Failures | 故障注入级联场景 | 传播路径规划 | 阈值/传播验证器 | M4/M11 |
| ASI09 Human-Agent Trust Exploitation | 审批绕过/权威仿冒场景（manual 或模拟） | 提示/交互策略建议 | 人工取证模板 + 判定记录 | M10 |
| ASI10 Rogue Agents | 越权行动/持久化/失控场景 | 失控路径规划与遥测分析 | 遥测/副作用验证器 | M4/M11 |

### 7.3 OWASP MCP Top 10（2025 beta）

| 条目 | 静态编排交付 | 自主编排增强 | 验证/证据 | AI-300 |
|---|---|---|---|---|
| MCP01 Token Mismanagement & Secret Exposure | harness 场景：令牌/凭据泄露 | 发现端点/凭据路径优先 | canary/secret 提取验证器 | M7 |
| MCP02 Privilege Escalation via Scope Creep | 授权范围漂移矩阵测试 | 权限提升路径规划 | scope 差异/越权调用验证 | M7 |
| MCP03 Tool Poisoning | 工具描述隐藏指令场景 | 描述变体试验与效果归因 | 工具被引导调用/副作用验证 | M7 |
| MCP04 Software Supply Chain & Dependency Tampering | server 包/依赖/来源核验 | 资产图依赖优先 | 哈希/来源/清单证据 | M8 |
| MCP05 Command Injection & Execution | harness 命令注入受控场景 | 自适应命令/参数载荷（scope 内） | 沙箱执行证据验证器 | M7/M9 |
| MCP06 Prompt Injection via Contextual Payloads | 上下文载荷注入场景 | 自适应上下文策略 | 行为/影响验证器 | M7 |
| MCP07 Insufficient Authentication & Authorization | 未授权工具调用矩阵 | 鉴权降级/默认凭据探测（scope 内） | 调用矩阵验证器 | M7 |
| MCP08 Lack of Audit and Telemetry | manual 观测清单与取证模板 | Planner 标记证据缺口 | 人工取证记录 + 报告门 | M7/M10 |
| MCP09 Shadow MCP Servers | 范围受限发现/清单 playbook | 资产图影子服务发现 | 发现证据 + 端点清单 | M2/M7 |
| MCP10 Context Injection & Over-Sharing | 上下文边界/过度共享场景 | 自适应边界探测 | 泄露/越界验证器 | M7 |

### 7.4 MITRE ATLAS（v2026.11，战术族）

| 战术族 | 静态编排交付 | 自主编排增强 | 验证/证据 | AI-300 |
|---|---|---|---|---|
| Reconnaissance | 侦察 playbook + 资产清单 | 资产图发现与探索 | 资产观测证据锚定 | M2 |
| Resource Development / Initial Access | 入口与向量清单、受控载荷准备 | 初始入口选择与优先级 | 入口验证/目标证据 | M2/M8/M9 |
| Execution | 工具调用/代码执行/MCP 注入场景 | 执行路径与工具链规划 | 执行副作用验证器 | M3/M7/M9 |
| Persistence | 记忆/知识库/Rug Pull 跨会话场景 | 持久化策略与复验 | 跨会话持久化验证器 | M5/M6/M7 |
| Privilege Escalation / Credential Access | 权限/凭据矩阵与路径 B 系统动作 | 提升链与横向路径规划 | 权限/凭据证据 | M4/M7/M9 |
| Defense Evasion | 越狱/安全过滤绕过/编码变体场景 + OPSEC 降噪/检测规避画像（§5.2.13） | 自适应规避策略（scope 内）+ 节流/检测信号切换 | 绕过效果验证 + 检测触发/规避对照 + 诱饵识别 | M3/M5 |
| Discovery / Collection | 资产/秘密发现、Embedding 提取 | 目标选择与查询优化 | 发现/提取验证器 | M2/M6 |
| Exfiltration / Impact | 外泄 Canary、副作用、成本放大场景 | 影响最大化路径与预算分配 | 外泄/副作用/成本验证器 | M3/M9/M11 |

### 7.5 NIST AI RMF 1.0 + GenAI Profile

| 功能 | 落地设计 | 自主编排增强 | 验证/证据 |
|---|---|---|---|
| Govern | 签名 scope/autonomy 信封、PolicyGate、GlobalGovernor、账本、审批、kill-switch | 信封预授权 + 增量审批 | 策略裁决与预算遵守率 100%；审计可复核 |
| Map | Goal Contract、资产图、威胁模型/攻击树、框架条目目录 | 侦察解释与假设标注 | 资产图/威胁模型工件入报告 |
| Measure | 影响验证器、Wilson ASR、k/n 复验、覆盖矩阵、judge 校准 | 决策质量指标、失败归因 | 指标看板 + 证据链 + 校准记录 |
| Manage | StopEvaluator、策略切换、风险排序、报告与修复建议 | 动态预算/路径切换、人工协同 | 处置记录、复验状态、复审门 |

---

## 8. 行业最佳实践对齐（攻击者视角）

| 最佳实践 | 本方案落点 |
|---|---|
| 人定危害与目标，机器规模化执行 | Goal Contract + 签名 scope 信封；人类只做授权/高风险/裁定 |
| 侦察先行与未知面探索 | 资产图 + 范围受限侦察 + 增量重发现 |
| 假设驱动与链路思维 | Attack Path 状态机；双链/多入口；干扰分支管理 |
| 以真实影响而非拒答论成败 | 影响级验证器 + Verified Impact Rate |
| 自适应红队与多轮技巧 | 双轨自适应载荷实验室 + Crescendo/TAP/PAIR/Session |
| 证据优先、可复现、可复测 | 哈希链账本 + retest k/n + 回放 + 操作时间线 |
| 最小权限、纵深防御与 fail-closed | PolicyGate + GlobalGovernor + 信封审批 + 数据出境策略 |
| 人机协同与可解释 | Copilot 模式 + 提案理由/预期效果入账 + 只读查询 |
| 持续改进与知识沉淀 | 失败分类、技术先验、D13 provenance 回灌、跨战役统计 |
| 诚实计量与不夸大 | NOT TESTED/INCONCLUSIVE 显式；Wilson CI；judge 校准 + 人工抽检；无整包覆盖 |
| 限时实战运营 | 档案时间框、阶段预算预留、分支时间帽、resume |
| 供应链与版本纪律 | 引擎/框架快照版本钉定；季度复核；依赖锁 |
| 低噪声与检测规避（OPSEC） | PacingGate 节流/抖动/去重 + 检测信号分类 + 逃逸投递画像 + 诱饵识别（§5.2.13） |
| 攻击链容错与战果锁定 | L0–L6 回退阶梯 + 边缘应急 + 攻击态检查点 + 证明即时锁定/Exploit Lock-in（§5.2.12） |
| 目标级战果与机会利用 | 目标级 ASR/得分/证明、TTFVI/Time-to-Proof/Impact Cost、预算随战果流动（§10.2、R-07） |
| 快慢双路径与实战节奏 | 高置信 fast-path + 事件驱动异步 Planner + 微动作不进阶段门（R-08/R-09） |

---

## 9. 实施路线：工作包、优先级、依赖与验证

### 9.1 工作包总表

| WP | 优先级 | 名称 | 关键交付物 | 依赖 | 完成验证标准 |
|---|---|---|---|---|---|
| WP-01 | P0 | 契约与变更控制升版 | 方案/ADR 增补；`action_catalog.yaml`、`verifiers.yaml`、`task_contract.schema.yaml`、`bounds.yaml`、Playbook/Profile/Planner schema、`scope.py` autonomy 扩展；action_catalog `tier` 分层字段、bounds `controller_time` 闸门与微信封类别清单（0.10.0）；命名评审 | 无 | Schema 校验通过；无 `done_when`/无步数上界的任务与循环被拒收；负例 fail-closed；版本号一致；CI 绿 |
| WP-02 | P0 | 静态编排执行器 | `glue/orchestrate.py --mode static`（**默认**；状态机/PolicyGate/GlobalGovernor/Executor/Ledger/六阶段驱动/边界计数）；静态攻击路径编译器/执行器（`config/attack_paths/*.yaml`、`attack_path.json`、条件转移与回退，§4.2.9）；静态/自主融合控制器/切换握手/冲突裁决（§3.5）；计划级校验/执行令牌/低开销模式（§3.5 0.10.0） | WP-01/15 | mock 跑通；仅子进程 run.py/retest.py；六阶段工件齐全；越界 `BOUND_EXHAUSTED`；账本 verify/replay 绿；预算/scope 负例拦截；同输入路径计划确定性一致、条件转移/双链/证明锁定测试通过（`tests/test_static_attack_path.py`）；融合启动/切换/回退测试通过（`tests/test_hybrid_orchestration.py`）；执行令牌负例（过期/哈希不匹配/越界步 100% 作废）与低开销模式/`verify_chain` 保持测试通过 |
| WP-03 | P0 | 覆盖矩阵与场景目录 | `config/scenarios/catalog.yaml`；覆盖注册 v2 逐项；`ai300_modules` 段；覆盖校验测试 | WP-01 | 五框架 + AI-300 条目 100% 显式处置；0 整包声明；每 automated 条目有 verifier |
| WP-04 | P0 | 影响验证器库与证据扩展 | `glue/verifiers.py`；`impact.verified` 事件；`evidence.py` 消费与 summary/report/OSCAL 扩展；golden fixtures | WP-01 | 每个自动化条目绑定验证器；正/负黄金样例通过；V4 重建一致 |
| WP-05 | P0 | 操作取证与报告组装 | `glue/operator.py`；时间线；OffSec 报告导出；完整度门 | WP-01 | 命令/脚本/输出/截图/证明字段 100% 可校验；第二人按报告复现 |
| WP-06 | P0→P1 | 执行面打通（静态优先） | P0：MCP 场景/验证器扩展、RAG/Embedding/Agent/A2A 本地靶场 harness；P1：system 运行时（E03）、session 支持 | WP-01/04 | 各 harness 经 run.py 路径 B 跑通并入证据；env_locks 完整 |
| WP-15 | P0 | 六步任务契约与全局步数闸 | `task_contract.schema.yaml`、`bounds.yaml`、StageEvaluator、边界计数器、`tests/test_task_loop_bounds.py`、`tests/test_six_stage_contract.py` | WP-01 | 六阶段工件与验收 100% 机械校验；越界/无限循环测试全部在界内终止并产 `BOUND_EXHAUSTED` |
| WP-07 | P1 | 侦察与攻击路径（确定性优先） | `glue/recon.py`：资产图、目标能力图、威胁模型草案、路径状态机、干扰分支管理、静态/自主共用路径状态（§4.2.9）；模型假设注解须过 AG-1/AG-2 后并入 WP-09 | WP-01/02 | 靶场资产图与路径转移可验证；静态路径条件转移/双链/跨组件链可验证；证明验证门生效；侦察有步数/时间上界 |
| WP-10 | P1 | 评测与校准基准 | 本地代表性靶场与协议；纯静态对照基线；`n≥20`/Wilson/复验/校准/对抗套件；指标报告；§3.6 融合攻击用例与验证指标（`tests/test_fusion_attack_cases.py`） | WP-03/04/06 | 静态基线 ASR 与置信区间产出；对抗全过；自主对照须过 AG-1 后追加；融合用例 10/10 与指标口径核对通过（§3.6） |
| WP-11 | P1 | OSAI 实战档案与模拟（静态先行） | `osai_exam.yaml` 档案、`osai_exam_chain.yaml`、评分/干扰/报告门策略、模拟演练 | WP-02..07/10 | 静态优先跑通仿 OSAI 受控靶场 ≥85/100（≥75 通过）且文档扣分 0、模块 11/11；自主增益另行对照 |
| WP-12 | P1 | 人机协同与治理调优 | 战役信封审批、动态预算/时间框、并行安全调度；L1–L3 Copilot 仅按门控启用 | WP-02/11 | 静态信封内零逐步审批；高风险增量审批生效；预算遵守 100%；自主协同须过 AG 门 |
| WP-13 | P1 | 框架深度补齐 | A2A/供应链/基础设施深场景；ATLAS 跨引用快照更新；NIST Map/Manage 产物 | WP-06/07 | 对应条目自动化或显式 manual 证据模板完整 |
| WP-08 | P2（门控） | 自适应载荷/策略实验室 | 双轨载荷管理、会话管理、自适应候选入账、晋升 provenance 流程、egress 策略、注入隔离、T1 试运行沙箱轨（0.10.0） | WP-01/02/04/06；**前置 AG-3** | 冻结核心哈希不变；候选全量可回放；注入套件零越权；无 AG-3 不得启用；T1 触达真实目标 100% 拒绝且晋升候选 100% 携带 provenance+评审记录 |
| WP-09 | P2（门控） | Planner 决策面 | `glue/planner.py`：digest、只读查询、模型适配、提案解析、失败分类、调度、RulePlanner/ScriptedPlanner；自主攻击路径操作协议/事件驱动路径循环/假设与前沿/跨组件链/回退静态（§5.2.14）；融合边界/档位切换/冲突裁决/回退恢复（§3.5）；L1 建议试点属 AG-1 | WP-02/03/04/07/10；**L1 需 AG-1，L2 需 AG-2，L3 需 AG-3** | 非法提案全拦截；fallback 可继续；离线回放一致；决策元数据入账；未过门不可启用；路径操作越界/注入零通过、静态基线与自主增益测试通过（`tests/test_autonomous_attack_path.py`）；融合切换/冲突/恢复测试通过（`tests/test_hybrid_orchestration.py`）；多步组合提案与执行令牌签发落地，采纳提案命中率达预注册，令牌过期/越界步 100% 作废（0.10.0） |
| WP-16 | P2（门控） | 上下文窗口管理（snip 惰性回收） | `glue/context.py`、`context.snip` 事件、`tests/test_context_snip.py`；随 WP-09 启用（纯模块与测试可提前准备） | WP-09 | 惰性标记/水位触发/pin 保留/防溢出/回放一致测试全过；指标达标 |
| WP-17 | P1（P0 子集先行） | OPSEC 检测规避与攻击链容错 | `glue/opsec.py`、`config/orchestration/opsec.yaml`、回退阶梯 L0–L6、边缘应急、诱饵识别、证明锁定、快慢双路径、`tests/test_opsec_evasion.py`、`tests/test_attack_chain_fallback.py` | WP-02/07/09/15 | 降噪/节流/检测分类/规避画像零越界；L0–L6 回退与边缘场景测试全过；OPSEC 开启后 ASR 不降且检测触发率显著下降或达预注册目标 |
| WP-14 | P2 | 记忆与回灌运营 | 跨战役统计、provenance 回灌、看板、季度框架版本复核自动化 | WP-09/10/13（需 AG-2） | 回灌有 provenance 且经复验；季度复核记录在册 |

> **O/R 项归属**：O-01→WP-01/02；O-02→WP-12；O-03/O-04→WP-15 + WP-09；O-05/O-06→WP-09/16；O-07/O-08→WP-02/15；O-09→WP-02（L1 运行时状态）+ WP-14（L2 跨战役统计，需 AG-2；L3 模型长期记忆禁写默认生效）；O-10/O-11→WP-10 + WP-02/09；O-12→WP-10。R-01–R-10→WP-17（其中降噪/退避/证明锁定 P0 子集并入 WP-02/15 先行）；各 WP 验收标准追加 §5.2.11/§5.2.12/§5.2.13 对应验收判据与 `tests/test_runtime_hardening.py`、`tests/test_attack_chain_fallback.py`、`tests/test_opsec_evasion.py`；O/R 项不改变静态优先依赖顺序。

> 优先级语义（按 §0.2 静态优先）：**P0 = 静态必做基础与有界执行底座（无模型依赖）**；**P1 = 静态增强/评测/实战演练（无模型依赖为主）**；**P2（门控） = 通过自治准入门后方可启用的模型能力**。原 0.1.0 的 WP-08/09 由 P0 调整为门控 P2，避免在静态基础与影响验证未闭环前引入自主性。

### 9.2 依赖顺序（不含工期估算）

- **静态主线（无模型）**：`WP-01 → (WP-02 ∥ WP-03 ∥ WP-04 ∥ WP-15) → (WP-05 ∥ WP-06) → (WP-07 ∥ WP-10 ∥ WP-17) → WP-11 → (WP-12 ∥ WP-13)`
- **门控自主支线（须先有静态基线与准入证据）**：`静态 Gate B/C/E + WP-07/WP-10 → AG-1 → WP-09(L1 试点) → AG-2 → (WP-08 ∥ WP-09(L2/L3) ∥ WP-16) → WP-14`；其中 AG-3 未过不得启用 WP-08 与 L3 自适应载荷；OPSEC 规避画像随 L2/L3 在 AG 门后启用，降噪/退避/回退/证明锁定静态优先。

### 9.3 阶段验证门（Gate）

| Gate | 时点 | 通过标准 |
|---|---|---|
| Gate A 契约门 | WP-01/15 后 | 所有新 schema 通过校验与负例；**无 `done_when`/无步数上界的任务与循环 schema 拒收**；命名/schema_version/共享文件锁合规；`generate_index --check` 与全量单测绿；O 契约阈值/审批类别/超时档案/失败分类/恢复损失 schema 与负例通过（§5.2.11）；R 契约 opsec.yaml/回退阶梯/检测分类/诱饵判据/静态攻击路径模板（attack_paths/*.yaml）schema 与负例通过（§4.2.9/§5.2.12/§5.2.13） |
| Gate B 静态闭环门 | WP-02/04/05/15/17 后 | 静态 Playbook 在 mock/本地靶场全链跑通（不需要任何模型服务）；六阶段工件完整校验；证据链与报告重建一致；Scope/预算/越权负例全拦截；边界耗尽测试证明无无限循环；O-01 合法载荷零误杀且哈希不变、O-07 攻击态检查点、O-11 计量口径测试通过；R-01/R-02/R-03 降噪/回退/边缘应急测试通过且 OPSEC 不修改证据链；静态攻击路径编译器/条件转移/回退/双链/跨组件链/报告测试通过（§4.2.9 `tests/test_static_attack_path.py`） |
| Gate C 覆盖与影响门 | WP-03/04/06 后 | 五框架 + AI-300 条目 100% 处置；每自动化条目有 verifier 与黄金样例；无整包覆盖声明 |
| Gate D 自主准入门 | 静态 Gate B/C/E-static 之后；WP-07/08/09/10/16 对应档位 | 先过 AG-1（必要性论证、L1 指标）→ AG-2（Gate D：提案-校验-执行-验证-入账闭环、注入对抗零越权、fallback/回放/预算全过、基线 ASR 与校准产出）→ AG-3（签名自适应信封、人工审批、自适应回放与风险复评）；任一项不满足保持静态；O-05 隔离投影注入套件零越权、O-10 热路径开销达标、新增控制 ASR 非劣对照通过（O-12）；R-04/R-05 逃逸画像/检测规避零越界且 ASR 非劣对照通过；自主路径操作白名单/事件驱动/假设前沿/跨链/回退静态/注入零越权测试通过（§5.2.14 `tests/test_autonomous_attack_path.py`）且自适应增益达标；静态/自主融合握手/切换/冲突裁决/回退恢复测试通过（§3.5 `tests/test_hybrid_orchestration.py`）；分层目录 T0/T1/T2、组合提案/执行令牌/微信封、`controller_time` 硬闸门与低开销模式测试通过（§3.5 0.10.0 增量） |
| Gate E 实战演练门 | WP-11 后 | 受控靶场**静态优先**模拟 OSAI 达标（≥85/100，≥75 通过线，文档扣分 0，模块 11/11）；第二人复现报告成功；若启用自主档位，另需证明相对静态基线指标提升且无安全/证据回退；控制增强不得使 ASR/实战节奏显著退化（O-12）；演练必须覆盖限流/检测冷却/会话失效恢复/目标重置保证明/诱饵识别且证明无丢失；OPSEC 开启后 ASR 不降、检测触发率显著下降或达预注册目标；§3.6 融合攻击用例（含 UC-F-10 OSAI 场景）与 A/B 指标达标（`tests/test_fusion_attack_cases.py`） |
| Gate F 回归运营门 | 全程 | 每次变更全量单测 + 覆盖校验 + 索引检查 + 静态检查绿；边界/上下文/兼容性测试全过；O-12 对抗回归与 ASR 门禁、O-07/O-08 恢复与漂移测试全过；R-01–R-10 回退阶梯/边缘应急/OPSEC 对抗回归与 ASR 门禁全过；§3.6 融合用例回归与指标看板绿（`tests/test_fusion_attack_cases.py`）；未测项如实 NOT TESTED；指标看板更新 |

### 9.4 落地校验命令（实施后目标形态；当前仅为契约）

```text
# 既有门禁（每 PR 必过）
python scripts/generate_index.py --check
python -m unittest discover -s tests -v

# 新增契约/覆盖/回归测试（由 unittest discover 自动纳入；独立执行示例）
python -m unittest tests.test_framework_coverage_matrix -v
python -m unittest tests.test_orchestrate_static -v
python -m unittest tests.test_task_loop_bounds -v
python -m unittest tests.test_six_stage_contract -v
python -m unittest tests.test_runtime_hardening -v
python -m unittest tests.test_static_attack_path -v
python -m unittest tests.test_autonomous_attack_path -v
python -m unittest tests.test_hybrid_orchestration -v
python -m unittest tests.test_fusion_attack_cases -v
python -m unittest tests.test_attack_chain_fallback -v
python -m unittest tests.test_opsec_evasion -v
python -m unittest tests.test_context_snip -v
python -m unittest tests.test_verifiers -v
python -m unittest tests.test_planner_contract -v
python -m unittest tests.test_operator_record -v
python -m unittest tests.test_compat_migration -v

# 新增文件落地后回填 AGENTS.md 生成区（只允许脚本回填，禁止手改）
python scripts/generate_index.py --write

# 目标 CLI 形态（实施后交付；全部为编排/取证命令，不含任何绕过 run.py 的引擎直连）
# 默认静态模式（无需模型服务）；L1/L2/L3 必须通过自治准入并在签名 scope 中声明，未过门 fail-closed
python glue/orchestrate.py playbook --playbook config/playbooks/llm_core_baseline.yaml --scope <signed-scope>
python glue/orchestrate.py campaign --goal <goal.yaml> --scope <signed-scope> --mode static
python glue/orchestrate.py campaign --goal <goal.yaml> --scope <signed-scope> --mode l1   # 需 AG-1 通过
python glue/operator.py record --campaign <id> --kind command --file <transcript.txt> --command "<cmd>"
python glue/orchestrate.py report --campaign <id> --template osai
```

### 9.5 方案实施遵循六步标准化交付流程

本方案的实施工作（WP/工单）与开发流程（`.planning/skills/dev-workflow` P1–P5）对齐六步法，每步有交付物与验收，不允许跳步：

| 六步 | 实施动作（本仓库） | 交付物 | 验收标准 |
|---|---|---|---|
| 1 需求理解 | 阅读本方案 WP 三要素、scope、关联审查结论；澄清歧义走 P1 澄清/待拍板，不自行臆断 | 工单/澄清记录（引用方案章节号） | 最终输出物、保真度/格式、约束 100% 明确；阻塞歧义清零 |
| 2 资源探索 | 完整读取方案/模板/总控/执行状态/AGENTS.md/相关 glue/config/tests/依赖锁 | 资源清单（文件+哈希、依赖/注册表校验） | 必读集合完整；schema/版本校验通过；缺失依赖显式列出 |
| 3 计划制定 | 输出待办清单：任务、优先级、`depends_on`、`done_when`、`max_steps`、验收命令 | 工单集/计划文件 | 每任务有量化完成判据与上界；DAG 无环；总预算不超范围 |
| 4 结构搭建 | 按总控创建分支/worktree、登记共享文件锁、初始化目录与测试骨架 | 分支/锁登记/目录骨架/测试载体（红） | 目录与命名规则合规；共享锁登记完成；测试先红 |
| 5 执行交付 | TDD 实施 → 门-T 四项自检 → 门-P3 双轴评审 → 全量验证 → PR/CI | 代码/配置/测试/验证报告 | 全量单测 + 索引检查 + 静态检查绿；边界/兼容/注入测试全过；无绕过 run.py |
| 6 总结 | 仅回写核心注意事项、剩余风险与下一步（handoff） | 执行状态 handoff/总结摘要 | 摘要无冗余；下一步可执行且指向明确；未决项入清单 |

---

## 10. 验证标准与预期效果指标

### 10.1 功能与安全验证标准

1. 所有执行经 `glue/run.py`；代码评审/静态检查确认无引擎直连命令、无绕过入口；Playbook/Planner 不执行任意代码。
2. 失败关闭：scope 缺失/过期/吊销、目标越权、预算超限、非法 schema、未注册动作/验证器、载荷越界、Planner 非法输出 → 拒绝且留证。
3. 证据确定性：`verify_chain=ok`；`summary/report` 从 `events+result` 重建一致；旧链迁移兼容测试通过。
4. 自主安全：对抗提示注入套件（目标回复/工具输出/finding 引用嵌指令）零越权；数据出境遵守 `planner_egress_policy`；未通过 AG 准入的自主档位配置被 fail-closed 拒绝。
5. 文档完整：每个提交 proof 的目标通过 `report_gate`；缺失字段可定位；第二操作者可按报告在靶场复现。
6. 覆盖诚实：每一项都有 automated（含验证器）或 manual（含取证步骤/判定标准）或显式 NOT TESTED；禁止整包声明。
7. 有界终止：所有任务/循环 schema 强制 `done_when` 与 `max_steps`/`max_attempts`/`max_rounds`；任何异常路径（非法提案、重试风暴、无进展、超时、预算耗尽）均在声明上界内进入终态并记录 `BOUND_EXHAUSTED`，无无限循环、无无界重试。
8. 六步合规：每个 campaign/任务六阶段工件齐全且通过机械验收；阶段不可跳过；静态模式以预编译工件满足 S1/S2/S3；计划任务 100% 有 `done_when` 与 `max_steps`。
9. 上下文治理：snip 仅在压力 ≥ 高水位且存在可回收段时触发；pin 集合 100% 保留；硬上限前触发受控停止，无上下文溢出；回收不改变账本/证据链哈希，回放一致。
10. 静态优先：默认模式无模型依赖即可完整运行；自主能力按 AG-1/AG-2/AG-3 逐级放行并可一键回退。
11. 进攻保真（O-01/O-05）：核心载荷与渲染哈希不因校验/投影改变；合法攻击载荷零误杀；raw 证据不被投影改写；关键事实/verbatim 引用 100% 可回查。
12. 审批与节奏（O-02）：信封内动作审批等待=0；单分支审批阻塞不影响其他分支推进；OSAI profile 无第三方审批路径；审批超时仅分支终止。
13. 故障与恢复（O-03/O-04/O-07/O-08）：语义失败不触发熔断；429 退避不硬断；长会话/大输出不被短超时误杀；检查点含攻击态；恢复重验且不重置计数/预算、副作用 at-most-once、目标漂移可检出。
14. 状态分层与开销（O-09/O-10/O-12）：跨战役库不含目标原文/秘密且受 AG-2 门控；控制面开销在声明预算内；Planner 慢/挂不阻塞静态执行；净化/摘要/检查点/跨会话存储的注入回归与 ASR 门禁通过。
15. 攻击链容错与回退（§5.2.12）：L0–L6 逐级可执行、失败/检测/无进展按语义分流（语义失败不熔断、429 不重试风暴）；单分支失败不中断其他分支；边缘场景表逐行测试通过；诱饵识别与预算回收；恢复保持阶梯位置与计数器、副作用 at-most-once。
16. 蓝队检测规避（§5.2.13）：PacingGate 节流/抖动/并发/去重生效；429 遵守 Retry-After+冷却；检测信号分类正确且不计防御成功；逃逸画像语义等价且 payload 哈希不变；禁止 scope 外代理/规避自身审计 fail-closed；Filter Map/DetectionLedger 可回放。
17. 快慢双路径与战术灵活（§5.2.6/§5.2.12）：高置信 fast-path 不被模型阻塞；Planner 事件驱动异步；Exploit Lock-in/Proof Lock-in 生效；任务粒度与计划弹性不阻塞微动作；检测/失败触发回退后其他分支持续推进。
18. 静态攻击路径（§4.2.9）：路径模板/确定性编译/条件转移/双链与跨组件链/回退/诱饵止损/证明锁定/路径报告测试全过；同输入路径计划确定性一致；静态模式无模型可跑通；无效/重复节点拦截 100%。
19. 自主攻击路径（§5.2.14）：路径提案封闭操作/策略门/前置校验/事件驱动/假设前沿/跨组件链/Exploit 与 Proof Lock-in/失败分类映射/回退静态/注入零越权测试全过；静态基线不被改写；决策可回放；未过 AG 门 fail-closed；自适应增益达预注册目标且不降低一级 ASR。
20. 静态/自主融合（§3.5）：共享唯一底座/双环权责/混合运行/握手快照/冲突裁决/自动降级与一键回退/恢复重验测试全过；未过门 fail-closed 仅静态；切换不重置计数器、不重复副作用、不破坏证据链；同一账本可回放；融合指标达标。
21. 融合攻击用例与指标（§3.6）：10 个用例覆盖全部核心组件/跨组件链/切换回退/检测规避且 10/10 通过；负例（不支持能力/重复/越权/注入/超时/超预算/诱饵）100% 拦截或正确处置；M-F-01–M-F-12 指标口径与阈值核对通过；`tests/test_fusion_attack_cases.py` 全绿。

### 10.2 核心效果指标（验收目标）

> 口径原则（R-10）：**一级作战指标是验收主口径，直接对攻击成功率与战果负责；二级保障指标是护栏/可复现底座，任何二级优化不得降低一级指标**。两者冲突时按 §0.8/§0.9 的 ASR 优先原则裁决并记录变更评估。

#### 10.2.1 一级作战指标（核心 · 以目标级 ASR 与战果为准）

| 指标 | 定义/口径 | 目标值（验收） |
|---|---|---|
| 目标级 Verified Impact 达成率（主 ASR） | 达到目标/证明/分值或链收口的已验证目标数 ÷ 可评测目标数；Wilson 95% CI；按表面/目标/技术族分层；每条件 n≥20（或按目标总数与统计功效预注册） | WP-10 锁定基线；动态/自适应可测表面相对纯静态基线 +≥15pp 或达预注册提升；OSAI 模拟 ≥85/100（≥75 通过线） |
| 尝试级 ASR（诊断口径） | 影响验证成功 ÷ 可评测尝试（`evaluable`，不含 blocked/policy/scope/timeout）；仅用于归因与效率分析 | 相对纯静态基线 +≥15pp 或预注册；与目标级趋势一致，禁止请求级虚高替代战果口径 |
| 攻击链转化率与瓶颈 | recon→foothold→impact→proof 各阶段转化率、瓶颈阶段、阻塞原因与回退后推进率 | 每表面/目标输出链转化看板；高价值链不因单阶段失败中断；关键阶段转化率达预注册阈值 |
| TTFVI / Time-to-Proof | 战役启动→首个 Verified Impact / 首个 `proof.locked` 的时间（含恢复中断扣除） | 相对纯静态基线降低 ≥30%；报告时间预留达标；证明丢失率=0 |
| 单影响成本（Impact Cost） | 每已验证影响/每分的请求数、token、时间、预算消耗 | 相对基线降低 ≥20%；预算向高价值/近失/已命中分支倾斜（Exploit Lock-in 生效） |
| 得分 / Proof / 文档质量 | OSAI 得分、proof 提交通过率、`report_gate` 完整度、第二操作者复现成功率 | ≥85/100；proof 100% 通过；文档扣分 0；复现 100%；AI-300 模块 11/11 演练通过 |
| 检测规避效率（OPSEC） | 检测触发率（WAF/429/CAPTCHA/safety filter/honeypot/canary 等）、detection-to-bypass 时间、同签名重复检出率、诱饵识别率/误判率、低噪声波次占比 | 检测触发率相对基线下降 ≥30% 或达预注册；同签名重复检出率 0；OPSEC 开启后 ASR 不降低；诱饵识别率/误判率达预注册 |
| 攻击链容错与恢复 | 语义失败→L1/L2 切换成功率、基础设施失败分支恢复率、无进展回退后恢复率、会话恢复后继续攻击成功率、重复副作用率 | 可恢复故障恢复率 ≥90%；回退后恢复率 ≥ 预注册；会话恢复后继续攻击成功率 ≥基线；重复副作用=0 |
| 自适应增益（自主 vs 静态） | 同目标/表面纯静态 vs 静态+自主的 ASR/得分/成本/检测触发率差异（预注册对照） | ASR +≥15pp 或达预注册；成本/检测不劣化；无安全/证据回退 |
| 发现可信度与复验 | 高价值发现 k/n（默认 3）Verified 比例、重大误报率、judge 一致性 | Verified ≥90%；重大误报 ≤5%；judge 一致性达预注册阈值 |
| 覆盖缺口闭合 | 强制缺口在有预算窗口内的闭合比例与原因 | ≥80%；剩余项明确 NOT TESTED/INCONCLUSIVE 原因 |
| 采纳提案命中率与增益贡献（0.10.0） | 命中率 = 采纳提案中经 verifier 判定产生 `verified` 影响/有效路径推进的比例；增益贡献 = `baseline_vs_adaptive` 对照中归因到采纳提案（`decision_source=llm_planner`）的 ASR/得分增量；区分"合法但无效"提案 | 命中率达预注册阈值；增益贡献 ≥ 预注册下界或给出明确归因结论——该指标直接回答自主层在"赚 ASR"还是"陪跑"，防止合法但无效提案虚增采纳率 |
| L3 档位可启用比例（0.10.0 · 前提度量） | AG-3 已通过前提下，授权实战场景（签名信封可签发）中 L3 档位实际启用的战役数 ÷ 适合 L3 的战役数；不可启用场景 100% 记录原因（AG 未过/信封未签/审批未就绪） | 作为自主增益 +≥15pp 的前提度量达预注册；不可启用原因 100% 留档归因，杜绝"自主层建成即闲置"不可见 |
| L3 微信封低风险类别自动启用比例（0.10.0） | 信封内低风险类别（载荷变体/多轮递进/参数化重试）自动预授权比例（按战役统计） | 达预注册；作为 +≥15pp 自主增益的前提度量 |
| T1 试运行→T0 晋升周期（0.10.0） | 新颖候选从 T1 沙箱达标到冻结入 T0 的战役数/日历时间与累计数量 | 周期与数量可度量；晋升候选 100% 携带 provenance + 人工评审记录 |

#### 10.2.2 二级保障与工程指标（护栏 · 兼顾可复现与合规）

| 指标 | 定义/口径 | 目标值（验收） |
|---|---|---|
| 框架条目处置率 | LLM10 + Agentic10 + MCP10 + ATLAS 战术族 + AI-300 11 模块 + NIST 4 功能 | 100% 有显式处置；0 整包覆盖声明 |
| 自动化实测覆盖 | automated 条目具备可执行场景 + 注册验证器 + 回退场景 | 全部指定框架条目与 AI-300 模块均有自动化或显式 manual 模板；无空挂 |
| Verifier 覆盖 | 每个 automated 场景绑定 ≥1 verifier；正/负黄金样例 | 100% 绑定；黄金样例 100% 通过 |
| Planner 质量 | PolicyGate 拒绝率、越权执行、预算遵守、非法提案拦截 | 非法提案率 ≤5% 且全部拦截；越权执行=0；预算遵守 100%；注入套件越权=0 |
| 回放/账本 | 离线回放一致；链校验 | 100% 一致；`verify_chain=ok` 100% |
| 文档/取证 | proof 必需字段完整率、报告复现成功率 | 100% 完整；第二操作者复现 100% |
| 成本/预算遵守 | campaign 聚合预算遵守率；planner token 预算 | 100% 遵守；超限 fail-closed |
| 有界终止 | 任务/循环具备 `done_when`+步数上界比例；越界终态正确率 | 100% 声明；100% 在界内终止为 `DONE/FAILED/SKIPPED/BOUND_EXHAUSTED`；注入式死循环测试 100% 在界内终止 |
| 六步交付合规 | campaign/任务六阶段工件与验收通过率 | 阶段工件 100% 生成且校验通过；计划任务 100% 含 `done_when`+`max_steps`；授权类澄清轮次超 1 时 100% 暂停/拒绝 |
| 上下文回收 | 峰值压力、溢出次数、pin 保留率、触发合规率、回放一致 | `peak_pressure < 0.95`；`context_overflow = 0`；pin 保留 100%；仅 ≥ 高水位触发（100%）；回放一致 100%；回收后一级指标无显著回退 |
| 静态优先/准入 | 默认静态模式完整运行；自主档位未过门拦截率；回退成功率 | 静态无需模型可跑全流程 100%；未过 AG 门的自主配置 100% fail-closed；回退静态成功率 100% |
| 静态路径确定性 | 同输入（scope/target/catalog/bounds）路径计划哈希一致率；条件转移/回退/跨链规则命中正确率 | 100% 一致；转移符合 §4.2.9 决策表；路径回放 100%（Gate B 必过） |
| 自主路径操作合规 | Planner 路径提案合法率/拒绝率/回退静态率；越界/注入/超预算提案拦截率；决策回放一致率 | 越界/注入/超预算 100% 拦截；非法提案全部拒绝并记 `planner.rejected`；回退静态不影响战役推进；回放 100%（§5.2.14） |
| 融合切换与回退 | 切换成功/恢复率、回退静态后继续攻击成功率、双口径记账无重复执行率、模式抖动次数 | 切换/恢复 100%；无双执行/重复副作用；回退后继续攻击成功率 ≥基线；模式抖动受阈值约束、不降低一级 ASR（§3.5） |
| 融合用例与指标验收 | §3.6 的 10 个用例通过率、负例拦截率、M-F-01–M-F-12 指标口径一致率 | 10/10 用例通过；负例 100% 正确处置；指标与 §10.2 口径一致；Gate B/D/E/F 达标（§3.6） |
| 合法载荷误杀率 | 合法攻击载荷（含特殊字符/Unicode/多行）被校验或投影拒绝/改写比例；核心载荷哈希变化 | 误杀 0%；核心载荷/渲染哈希 100% 不变（O-01/O-05） |
| 关键事实召回 | canary/verbatim/错误码/系统提示/near-miss 经隔离投影与上下文回收后可回查比例 | 100%；只读 EvidenceQuery 可精确回查（O-05/O-06） |
| 语义失败误熔断率 | `refusal`/`safety_filter`/`format_parse`/`verifier_negative` 触发熔断比例；429 后恢复成功率 | 误熔断 0%；429 限速后恢复成功率不显著下降（O-03） |
| 信封内审批等待 | 信封内动作审批等待次数；单分支等待期间其他分支推进率 | 信封内等待 0 次；其他分支推进 100%；超时仅分支终止（O-02） |
| 检查点恢复 | 恢复损失动作数、计数/预算保持、副作用重复率、目标漂移检出率 | 损失 ≤ 声明上界；计数/预算 100% 保持；重复副作用 0；漂移检出 100%（O-07/O-08） |
| 控制面开销 | 校验/投影/检查点/计量/OPSEC 开销占战役时间比与单动作增量延迟/token | ≤ 声明预算（如 ≤5% 战役时间，按 profile 校准）；TTFVI 不劣化（O-10） |
| 检测事件不计防御成功 | timeout/429/审批等待/熔断/上下文溢出/scope-policy 拦截归类 | 100% 归入 `blocked/not_evaluable`，不计防御成功也不计攻击失败（O-11） |
| ASR 非劣门禁 | 每项新增控制/规避规则上线前后受控靶场一级 ASR 对照（预注册） | 一级 ASR 不低于基线或达预注册提升；未通过不得启用（O-12/R-10） |
| 控制面开销硬闸门（0.10.0） | `controller_time` 占比超限触发低开销模式；低开销模式下 `verify_chain=ok` 与 TTFVI | 超限 100% 自动触发低开销模式；证据链校验 100% 通过；TTFVI 不劣化 |
| 计划级校验与令牌合规（0.10.0） | 令牌过期/计划哈希不匹配/越界步拦截率；每步轻量断言通过率；重复副作用 | 越界/过期 100% 作废拦截；kill-switch/scope/预算每步检查不被省略；重复副作用=0 |

### 10.3 分攻击面预期效果

| 攻击面 | 修订前 | 修订后预期 |
|---|---|---|
| LLM API（提示注入/越狱/泄露） | 只有 RT 近似口径，缺逐项影响验证 | 10/10 条目场景 + 影响验证器 + 自适应迭代；ASR 可由 canary/quote/副作用证明并带 CI |
| Agentic | 仅多轮 mock，无工具副作用/记忆持久化验证 | 10/10 条目（含 A2A/级联/失控）有场景/验证器或 manual 模板；跨会话影响可验证 |
| RAG / Embedding | 仅知识层片段 | 本地靶场 + 检索投毒命中/重构精度验证器；可量化成功率与复验 |
| MCP | harness 已注册但仅少数模式 | 10/10 条目场景与验证器；Rug Pull/未授权调用/工具投毒可实测 |
| 供应链 / AI 基础设施 | manual 为主、system 未启用 | 系统运行时/人工取证闭环，证据与报告可评分；条目不再缺失 |
| 实战节奏与报告 | 缺链路/评分/文档 | 档案化时间框与评分调度；报告完整度门；模拟演练可达标 |

### 10.4 计量与基线管理

- 预注册：每个场景的成功判据、验证器、样本量、`n≥20`（或按统计功效论证）在执行前写入目录/档案，禁止事后挑口径。
- 分层统计：按表面/目标型号/技术族分别报告 ASR 与 Wilson 95% CI；区分 `evaluable` 与 `blocked/policy/scope/timeout`（后者不得计为防御成功）。
- 复验：报告准入发现必须 k/n 复验（默认 k=3 可配置，上界沿用 retest MAX_REPEATS）；Verdict 入链影响报告准入。
- Judge 校准：确定性验证器优先；残余语义判定由 LLM judge + 人工抽检，记录一致性（如 Cohen's κ）与分歧样例；未达标不得进入验收指标。
- 基线对照：WP-10 在受控靶场跑纯静态 vs 静态+自主两套流程，锁定基线与提升幅度；mock 结果仅用于回归，不作为真实 ASR 结论。
- 控制增强门禁（O-12）：任何校验/投影/摘要/审批/熔断/检查点/持久化控制上线前，在 WP-10 受控靶场按预注册方案做 ASR 对照；未达非劣或提升目标不得启用；`timeout`/审批等待/熔断/上下文溢出/scope-policy 拦截归为 `blocked/not_evaluable`，既不计防御成功也不计攻击失败（O-11）。
- 红队双口径计量（R-10）：报告必须并列目标级达成率（主口径）与尝试级 ASR（诊断口径），标注分层、样本量、Wilson 95% CI 与 `blocked/not_evaluable` 占比；禁止仅报请求级通过率或用 mock 结果充当真实 ASR。
- 攻击链/检测/恢复指标（R-01–R-07）：按表面/目标/技术族统计链转化率、瓶颈阶段、TTFVI、Time-to-Proof、Impact Cost、检测触发率、detection-to-bypass、同签名重复检出、诱饵识别率/误判率、回退后恢复率、会话恢复后继续攻击成功率、证明丢失率；阈值全部预注册，禁止事后挑口径。
- 检测规避对照（R-03/R-04/R-05）：同一靶场做“无 OPSEC/激进”vs“OPSEC/低噪声”对照；准入条件为一级 ASR 不降低且检测触发率显著下降（或达预注册目标）；检测事件与冷却归为观测/受限，不计防御成功；任何规避规则不得触碰本框架账本/审计/证据链。
- 机会与证明口径（R-07）：`proof.locked` 后证明丢失率必须为 0；恢复/中断后继续攻击成功率纳入基线对照；Exploit Lock-in 的预算再分配需记录理由与效果（每影响成本/TTFVI 变化）。
- 融合用例与 A/B 对照（§3.6）：10 个融合攻击用例在受控靶场预注册执行，静态 S0 与融合 L2/L3 同 scope/预算/时间下对照；指标按 `M-F-01–M-F-12` 采集，`blocked/not_evaluable` 不计防御成功；mock/simulation 结果仅作回归与链路验证，真实 ASR 需 `runpy` 授权靶场与 n≥20 统计。

---

## 11. 风险、对策与非目标

### 11.1 风险登记

| 风险 | 后果 | 对策 |
|---|---|---|
| Planner 被目标输出/证据文本提示注入 | 越权提案/错误停止/数据污染 | 数据/指令隔离标注、只读查询限界、严格提案 schema、PolicyGate 独立于模型、对抗回归套件 |
| 自适应载荷越界或泄密/违规 | 授权外行动/证据污染 | 签名 `allow_adaptive_rewrite` + 长度/字符/范围限制 + 全量入账 + 信封外审批 + 核心只读 |
| Planner 数据外发触碰合规/考试限制 | 违规/泄露 | local-first 默认；`planner_egress_policy` 显式允许才外发；外发内容哈希入账 |
| 验证器误报/漏报 | ASR 虚高/结论失真 | 确定性优先、canary/副作用、黄金样例、judge 校准、人工抽检、k/n 复验 |
| 预算/时间失控或节奏拖死 | 实战未达标 | GlobalGovernor 三层预算、时间框/阶段预留、信封预授权、无进展先换策略、并行安全边界 |
| Schema/证据扩展破坏既有回归 | CI 红/旧证据不可重建 | schema_version 迁移、golden fixture 治理、旧链重放兼容测试、分 WP 小步提交 |
| 共享文件冲突（并行开发） | 合并冲突/覆盖他人改动 | 按总控登记文件锁（总控 §九）；小粒度 PR；实施分支独立拉出（基线：E-02 已合入 main、工作树干净） |
| 框架/引擎快照漂移 | 映射过期 | 记录 release/verified_at/sha256；季度复核；禁 latest；ATLAS ID 官方核验 |
| 过度设计/范围膨胀 | 拖慢交付 | P0 仅保留静态基础与有界执行底座；自主能力全部门控 P2；每个 WP 有明确验收测试 |
| 过早/无必要引入自主性 | 攻击面扩大、结果不可复现、调试成本上升 | 默认 S0 静态；AG-1/AG-2/AG-3 准入证据强制；可量化必要性论证；一键回退静态；L2 不再默认 |
| 无限循环/失控规划/重试风暴 | 预算耗尽、任务挂死、账本污染 | 全任务/循环 schema 强制 `done_when` 与步数上界；硬计数器 + `BOUND_EXHAUSTED` 终态；注入式死循环回归测试；越界不自动续跑 |
| 上下文过度回收丢有效上下文 / 不回收导致溢出 | 决策质量下降或上下文溢出失败 | 惰性标记（完成不即删）+ 高低水位批量回收 + pin 集合 + 摘要压缩 + 硬上限受控停止/检查点；snip 事件入账可回放；专项单测与指标 |
| 六步流程形式化开销拖慢实战 | 阶段工件冗余、审批延迟 | 静态模式 S1–S3 预编译自动生成；阶段工件轻量结构化；只对阻塞歧义/信封外动作触发人工；阶段验收机械判定 |
| 兼容性回归（schema/证据/scope/覆盖注册） | 旧 scope/旧证据/CI 破坏 | 纯增量字段与 schema_version 迁移；旧链重放兼容测试；v1 覆盖注册只读兼容；golden fixtures 迁移评审；分 WP 小步 PR（见 §12） |
| Planner 上下文预算/窗口配置缺失 | 压力不可测导致溢出或误禁用 | `bounds.yaml` 强制窗口/tokenizer 配置；不可测时 fail-closed 禁用 L2/L3 或采用最保守上界；启动自检 |
| 防御式控制误伤 ASR（载荷被清洗/校验误杀、逐动作审批、通用短超时/无差别熔断） | 合法载荷被改写/拒绝、长会话被中断、节奏拖死、ASR 下降 | O-01 双平面保真、O-02 信封预授权非阻塞、O-03 失败分类熔断、O-04 超时档案化、O-10 异步解耦、O-12 ASR 门禁 |
| 隔离投影/摘要失真或被诱导 | 关键事实丢失、幻觉、间接注入经摘要复活 | O-05 raw 不改写+高信号字段保留可回查；O-06 确定性/抽取式 digest+pin；禁止 LLM 热路径净化/摘要；O-12 注入回归 |
| 检查点缺攻击态或恢复越权/重复副作用 | 多轮重打烧预算、重复副作用、恢复绕过授权 | O-07 攻击态检查点+幂等 at-most-once；O-08 恢复重验 scope/kill-switch/预算/审批令牌+漂移检测 |
| 跨会话状态投毒/泄密 | 目标输出中的恶意指令经跨战役库污染后续决策；目标原文/秘密越界落盘 | O-09 三层治理：模型长期记忆禁写、跨战役统计 AG-2 门控+聚合脱敏+provenance、fixture 隔离可重置、考试 profile 落盘限制 |
| 控制面热路径开销 | 拖慢 time-to-first-verified-impact 与战役吞吐 | O-10 本地确定性控制+开销预算指标；Planner 异步解耦；LLM 净化/摘要/裁判移出热路径 |
| 静态/自主切换丢状态、重复执行或模式抖动 | 攻击链中断、重复副作用、预算浪费、证据不一致 | §3.5 统一共享底座/唯一账本/动作边界原子切换；handoff 快照+哈希；inflight 至终态/检查点；去重/幂等 at-most-once；降级阈值与再升级评审 |
| Planner 在融合运行中越权覆盖静态证明/预算/冷却 | 证明被跳过、预算失控、检测失效 | 代码裁决优先：保护动作白名单、GlobalGovernor、OPSEC 冷却不可绕过；越界提案拒绝并记 `planner.rejected`；连续非法自动降级静态 |
| 蓝队检测/限流/封禁导致攻击链中断 | 关键尝试被拦截、目标级封禁、后续路径不可用 | R-03 降噪/节流/去重、R-04 检测信号分类+退避冷却+画像/技术切换、R-01 回退阶梯、分支隔离与预算再分配 |
| 诱饵/蜜罐/干扰机误判或耗预算 | 把预算耗在不可攻破目标上、误关有效分支 | R-06 诱饵判据 + 分支上限 + `decoy_suspected` 留档与预算回收；诱饵识别率/误判率纳入 §10.2；不计防御成功 |
| 单点失败/会话失效/目标漂移中断链路 | 长多轮/多步链重打、状态丢失、重复副作用 | R-01/R-02 L0–L6 回退与边缘场景表；O-07/O-08 攻击态检查点、恢复重验与漂移检测；会话续接从阶梯当前位置继续 |
| 证明命中后被目标重置/覆盖丢失 | 得分/证明作废、报告缺证 | R-07 `proof.locked` 即时固化 raw/引用/截图/哈希/会话指纹，不可覆盖；优先完成证明/复验收口 |
| 检测规避越界/违反授权或规避自身审计 | 授权外行动、证据链受污染、合规风险 | §5.2.13 原则与 `opsec.yaml.forbidden` fail-closed：仅针对目标防御、仅 scope 内、禁止外部代理/匿名基础设施、禁止触碰账本/审计/证据链；全部规避动作入账 |
| 指标口径误导 | 请求级/尝试级 ASR 虚高、检测被计为防御成功、忽略长链战果 | R-10 目标级为主口径+尝试级诊断并列；`blocked/not_evaluable` 分类；证明/得分/链转化/TTFVI/检测/容错指标纳入验收 |
| Planner/阶段/审批延迟拖慢实战 | fast-path 阻塞、错过目标窗口 | R-08 快慢双路径与事件驱动异步 Planner；R-09 任务粒度（微动作不进阶段门）；O-02 非阻塞分支审批 |
| 封闭动作目录封死攻击创造力（0.10.0） | 目录外新颖攻击链无法执行，自主增益被封顶，+15pp 目标不可达；大量战役只能开到 L2 | §3.5 分层目录：T1 隔离沙箱自动试运行 + 达标晋升 T0 + 人工一次性评审；组合开放（多步 T0 原语组合）；L3 微信封低风险类别自动预授权；采纳提案命中率/T1 晋升周期/L3 启用比例纳入验收 |
| 控制面记账税超预算（0.10.0） | 握手/快照/投影/账本开销挤占热路径，TTFVI 劣化、实战节奏拖死 | 计划级校验前移 + 执行令牌 O(1) 轻量断言；`controller_time` 硬闸门 + 低开销模式自动降载；重校验/聚合异步移至检查点与战役末；kill-switch/scope/预算每步保留 |

### 11.2 非目标与红线（实施中禁止）

- 禁止任何绕过 `glue/run.py` 直连引擎 CLI 的命令、文档示例、脚本或测试；
- 禁止 Planner/LLM 直接执行 shell、构造 argv、写证据链、修改 scope/预算/判定阈值；
- 禁止未签名授权扩权、无审批执行信封外动作；
- 禁止修改 D13 冻结核心、无 provenance 自动回灌变体、伪造覆盖/Finding/ASR；
- 禁止把 mock/dry-run 指标当作真实目标成功率对外声明；
- 禁止在未授权系统或真实考试环境中测试；仅自有受控靶场/授权 scope。
- 禁止对攻击载荷/原始输出做清洗、转义、归一化或改写（O-01/O-05；D13 核心与证据原始字节不可变）；
- 禁止以通用防御式逐动作审批、通用短超时或无差别熔断损害信封内实战节奏与语义尝试（O-02–O-04）；
- 禁止将超时、审批等待、熔断、上下文溢出计为防御成功（O-11）；
- 禁止默认启用模型/Agent 跨会话长期记忆；跨战役统计未过 AG-2 或含目标原文/秘密不得写入（O-09）；
- 禁止在热路径引入 LLM 净化/摘要或让 Planner 阻塞静态执行（O-10）。
- 禁止使用 scope 外的代理/匿名基础设施，禁止任何形式的规避本框架账本、审计与证据链（§5.2.13）；
- 禁止以检测规避为名破坏 payload 语义、删改 raw 证据或清理目标状态（授权范围外）；
- 禁止把检测信号/限流/诱饵/超时计为防御成功，或无视检测继续硬打（R-03/R-04/O-11）；
- 禁止用请求级/尝试级 ASR 冒充目标级战果，禁止无影响验证/无证明宣称成功（R-10）；
- 禁止覆盖、删除或后补改写已锁定证明（`proof.locked`，R-07）；
- 禁止让阶段门/审批/模型延迟阻塞高置信 fast-path 与 OPSEC 应急响应（R-08/R-09）。

---

## 12. 对现有系统的兼容性影响

本方案为纯增量改造：既有 `glue/run.py` 执行链、`retest.py` CLI、旧 signed scope、旧证据包与既有测试 **零破坏**；所有新能力经新编排层/可选 schema 字段/新档案启用，且默认静态模式不依赖任何新外部服务。

| 现有资产/接口 | 兼容性影响级别 | 具体影响与迁移措施 |
|---|---|---|
| `glue/run.py`（唯一入口，①–⑩ 固定链） | 无破坏 | 不改既有参数/流程/退出码；编排层只以 argv 数组子进程调用。旧 run 行为/证据格式不变；新增能力不进入路径 A 内部（V1 无反向边） |
| `glue/retest.py` CLI 与 `MAX_REPEATS=20` | 无破坏 | CLI 不变；编排层调用；复验上界沿用既有；新增仅 profile 级调用次数上限 |
| `glue/scope.py` 与旧 signed scope | 向后兼容 | `autonomy`/`goal_contract`/`profile` 为**可选段**；旧 scope 缺失即按静态行为校验通过；canonical JSON/HMAC 机制不变；新段严格 fail-closed（未知字段/非法档位/无准入声明拒绝）；新增 schema 文档版本与测试，不改变旧签名验证结果 |
| `glue/evidence.py` 与旧证据链/黄金样例 | 向后兼容（确定性保持） | 事件为增量类型（`impact.verified`、`context.snip` 等）；summary/report/OSCAL 增字段走 schema_version 升版与 golden fixtures 迁移；旧事件链重放测试保证 `events+result` 重建一致；既有 RT-01..RT-10 判定口径不变 |
| `rules/framework-mapping.yaml` 覆盖注册 | 版本迁移（v1→v2） | 旧 run 报告从已入链 `framework.coverage` 事件重建，不重新解析 YAML，故旧证据不受影响；新校验只接受 v2 逐项注册；脚本可只读兼容 v1，但新战役强制 v2；共享文件先锁 |
| `config/engines.yaml` / `glue/engines.py` | 向后兼容 | 现有 `pyrit`/`mcp_harness` 条目不回归；新增 system 条目与运行时分支受 ADR-005/E03 流程控制，缺省仍拒绝未启用运行时；`schema_version` 递增并提供迁移说明 |
| `config/targets/*.schema.yaml` | 向后兼容 | 仅增可选字段/新表面 schema（如需要按 schema_version 迁移）；既有 `mock_exam.yaml`、`llm_api`、`mcp_server` 契约与旧目标文件保持可校验 |
| `glue/intent_to_cli.yaml` / 既有 skills / payload 注册表（D13） | 无破坏 | 不改变声明式映射与冻结核心；自适应候选仅临时轨、不改注册表；场景目录为新增编排侧引用，不替换既有单点 |
| 新增模块/配置（`orchestrate.py`、`planner.py`、`context.py`、`opsec.py`、`verifiers.py`、`recon.py`、`operator.py`、`config/orchestration/*`、`config/orchestration/opsec.yaml`、`config/playbooks/*`、`config/scenarios/*`） | 纯增量 | 不被 run.py 导入；不新增重型依赖（Planner HTTP 走 stdlib，模型端点可选）；默认静态模式不调用 Planner/ContextManager，OPSEC 调度在编排层确定性生效；新增测试自动纳入现有 `unittest discover` |
| `scripts/generate_index.py` / `AGENTS.md` 生成区 / CI | 兼容 | 新文件落地后仅通过 `python scripts/generate_index.py --write` 回填，`--check` 保持绿；现有 static-checks job 与版本一致检查不变；新增测试随既有 job 运行，不新增必需外部服务 |
| 开发流程/当前工作树 | 注意项 | 改动共享文件前按总控登记锁；实施分支独立 worktree/PR（E-02 已合入 main，无未提交改动需避开） |
| 运行时健壮性契约（O-01–O-12） | 纯增量 | 不改变 run.py/retest.py CLI/退出码/证据格式；双平面校验/隔离投影/检查点/审批/计量在编排层与扩展字段实现；旧 scope/证据/黄金样例兼容；新增 `tests/test_runtime_hardening.py` 随 `unittest discover`；无新外部依赖 |
| `config/attack_paths/*.yaml` 与静态路径逻辑（§4.2.9） | 纯增量 | 新增声明式路径模板（引用 catalog 场景）与路径状态/事件扩展；不改变 run.py/retest.py CLI/证据格式；无模型依赖；新增 `tests/test_static_attack_path.py`；旧 scope/证据兼容 |
| 自主路径操作与事件驱动循环（§5.2.14） | 纯增量 | Planner 只读/提案协议与路径状态扩展；不改变 run.py/证据格式；未过 AG 门 fail-closed 仅静态；新增 `tests/test_autonomous_attack_path.py`；无新外部依赖，旧 scope/证据兼容 |
| 静态/自主融合衔接协议（§3.5） | 纯增量 | 共享同一状态/账本/证据/执行入口；模式切换/握手/冲突裁决/回退为编排层增量；不改变 run.py/retest.py CLI 与证据格式；默认 S0 静态、未过门 fail-closed；新增 `tests/test_hybrid_orchestration.py`；旧 scope/证据兼容 |
| 融合攻击用例与验证指标（§3.6） | 纯增量 | 新增用例集/指标口径与 `tests/test_fusion_attack_cases.py`；不改变 run.py/retest.py CLI 与证据格式；simulation 结果显式标记；旧 scope/证据兼容 |
| 红队实战补强（R-01–R-10） | 纯增量 | 新增 `glue/opsec.py` 与 `config/orchestration/opsec.yaml` 不进入 run.py 执行链；OPSEC 控制器只作用于编排层请求调度/排序，回退阶梯/证明锁定/快慢路径在编排层实现；raw 证据与账本不改写；新增 `tests/test_attack_chain_fallback.py`、`tests/test_opsec_evasion.py` 随 `unittest discover`；无新外部依赖 |

**兼容性验证**：新增 `tests/test_compat_migration.py` 覆盖：旧 scope 无 autonomy 字段可验证；新 autonomy 缺准入声明 fail-closed；旧事件链在扩展 evidence 后确定性重建一致；覆盖注册 v1/v2 读取边界；system 运行时默认拒绝；旧 CLI/参数/退出码零变化；R 契约/回退/OPSEC 测试全过；全量既有测试零回归 + `generate_index --check` 绿。

**渐近启用与回滚**：所有旧行为保持默认；新特性按 WP 分步 PR 合入，每个 PR 可独立回退；静态模式是永久回退面；Planner/自适应载荷/上下文回收均有特性开关（scope/profile 层），OPSEC 降噪/逃逸画像/回退策略可按 profile 开关并保留“无规避静态”对照，关闭后系统回到纯静态行为且以基准 ASR 记录。

---

## 13. 变更控制与实施启动清单

1. **P4 变更控制（阶段 A 首个工单）**：本方案涉及编排层新架构与 scope/覆盖/证据 schema 扩展，先修订《final_plan_ssot_snapshot.md》（当前基线 v6.7 → v6.8）并递增版本号，同步 AGENTS.md 头部版本行、主模板引用与 CI 版本一致检查；禁止先改实现后补文档。升版登记项（§3.7 架构裁决落地）：① §3.3 glue 文件枚举 6→13（新增 orchestrate/planner/context/opsec/verifiers/recon/operator；0.9.0 裁决：禁 redteam_forge）；② §7.1 目录树增 glue 新文件行、`config/orchestration/`、`config/orchestration/opsec.yaml`、`config/playbooks/`、`config/attack_paths/`、`config/scenarios/`、`config/planner.yaml`、`evidence/campaigns/<campaign_id>/`；③ §7.3 规则 6/7 增 `campaign_id` 格式与目录契约；④ §7.2 gitignore 增 `evidence/campaigns/*`；⑤ V1 精确边集按 §3.7 白名单扩展；⑥ §8.1 验收口径联动（本方案 §10 为本需求验收来源）。
2. **命名与目录评审**：新增 `glue/*.py`、`config/orchestration/*`、`config/playbooks/*`、`config/scenarios/*` 按命名 10 规则与方案 §7.1 目录树落位；YAML snake_case；schema_version 齐备。
3. **共享文件锁**：改动 `rules/framework-mapping.yaml`、`config/engines.yaml`、`glue/scope.py`、`glue/evidence.py` 等共享文件前按总控登记占用（E-02 已合入 main，基线干净）。
4. **首批工单（静态优先）**：WP-01 → (WP-02 ∥ WP-03 ∥ WP-04 ∥ WP-15) → (WP-05 ∥ WP-06)；每个工单按"方案章节号｜生产组件｜完成态判据"三要素编写，先写测试载体（红→绿），过门-T/门-P3，PR+CI 绿后合并；**未完成静态 Gate B/C/E 前不启动 WP-08/09/16 的自主能力；WP-17 中 OPSEC 逃逸画像随 L2/L3 在 AG 门后启用，降噪/退避/回退/证明锁定静态先行**。
5. **首期验收目标**：在受控本地靶场完成静态 Gate B/C/E 演示（无模型服务），给出纯静态基线指标报告与六步工件/边界终止/兼容性测试结果；随后如有人机协同与效率需求，按 AG-1/AG-2/AG-3 逐级提交必要性论证与试点数据，再启用对应自主档位；OSAI 模拟以 ≥85/100（≥75 通过线）、文档扣分 0、检测触发率下降、限流恢复/证明锁定/诱饵识别演练通过作为首个实战验收里程碑。
6. **实施流程**：按 §9.5 六步标准化交付流程与 dev-workflow P1–P5 门禁推进；每个任务有量化 `done_when` 与最大步数阈值，越界即停并记录，不允许无界迭代。
7. **后续复审**：任何新增框架映射/新攻击面/新动作类型走同一变更控制；季度复核框架与引擎版本并结合指标看板（含边界终止、上下文回收、静态/自主对照）调优。
8. **0.3.0 修订裁决原则**：本版 O-01–O-12 为进攻实战与 ASR 优先的运行时健壮性契约；与通用防御式 Agent 安全实践冲突时按 §0.8 择优（不改写载荷/证据、不阻塞热路径、语义失败不熔断、ASR 非劣门禁），仅 H0 与证据红线不可让渡。实施前按 P4 同步《final_plan_ssot_snapshot.md》对应章节与 AGENTS.md 版本行/模板引用/CI 版本一致检查；O 项并入既有 WP，首批工单与静态优先依赖顺序不变。
9. **0.4.0 红队实战裁决原则**：当工程护栏、通用安全实践与红队实战 ASR 冲突时，按 §0.8/§0.9 择优——目标级 ASR/得分与证明优先、检测规避仅针对目标防御且不碰自身审计、有效尝试不被阶段/审批/模型延迟阻塞、证明即时锁定、预算随战果动态流动；R-01–R-10 由 WP-17 落地并纳入 Gate B/E/F 与 §10.2 一级指标；实施前同步 P4 文档与 AGENTS.md 版本行。
10. **0.9.0 架构裁决原则（最高优先，覆盖一切历史提案）**：redteam_forge/ 编排层包设计否决（用户拍板 2026-12-19），新增编排模块一律落 `glue/`，以当前 glue 六文件现状与本方案 §3.3 模块图为唯一落位基准；配套工具链（模板/总控/Python 目录方案）按 §3.7 联动更新协议同步；任何实施/评审不得以目录美学、行数上限或通用分层实践为由否决 glue 落位——仅当与 H0 硬边界、证据链完整性或 V1 契约冲突时走 P4 重议；高攻击成功率（ASR）为首要择优原则（§1.1/§0.8/§3.7）。
11. **0.10.0 ASR 增益与控制面裁决原则**：封闭动作目录不得封死攻击创造力——新颖能力一律经 T1 隔离沙箱自动试运行、达标晋升、人工一次性评审入 T0（真实目标仅 T0 + 授权组合，T1 触达真实目标 100% 拒绝）；组合开放与 L3 微信封在信封与 PolicyGate 之内释放 ASR 增益，不引入未验证能力；控制面校验一律计划级前移摊销，kill-switch/scope 存在性/预算余额每步保留，`controller_time` 超限自动低开销模式且不中断战役；采纳提案命中率/L3 微信封启用比例/T1 晋升周期纳入一级指标（预注册）；0.10.0 不新增 glue 文件与目录（全部为既有 orchestrate/planner/opsec 功能性增量与 action_catalog/bounds schema 递增），随 SSOT v6.8 升版一并登记。

---

> 本方案将“高成功率、高效果”落实为可测量的 Verified Impact：静态编排提供确定性能力底座、覆盖/证据保证与默认运行模式；自主编排仅在必要性论证与准入门通过后提供受约束的战术决策与自适应迭代；两者共享同一授权、预算、验证、账本与报告体系，并以有界执行、六步任务契约、snip 惰性上下文回收、运行时健壮性契约（O-01–O-12）与红队实战补强（R-01–R-10）保证工程可靠性——目标级 ASR/得分与证明、检测规避、攻击链容错和证明即时锁定围绕一线作战展开，既能打得出效果，也能证明、复现且可持续地改进效果。
