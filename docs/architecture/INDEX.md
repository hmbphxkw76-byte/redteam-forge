# 架构 SSOT 索引（INDEX · 元数据唯一真源）

> plan: v8.5 | 2027-01-01 | 变更记录：`.planning/governance/architecture_changelog.md`（v8.5 行 pyrit 1.2.1→1.3.0 升版（ADR-004 全流程）+ ch06 骨架规格同步 + AGENTS.md Glossary 剪除 + AGENTS.md 纯英文化收口；v8.4 行 AB-15 C3 canonical codec 单源化登记：ledger codec 单点 + V1 边集 +7 + 钉版面 3 叶模块零契约变更；v8.3 行 ROE 契约登记：ch04 §4.1 scope roe 段 + G0–G5 护栏管线语义 + ch03 §3.3 glue/roe.py 注册行；v8.2 行，docs-slim W2 预算治理：lint 检查 8 预算门 + INDEX 预算登记 + ch00 §0.4 预算规则 + ch06 季度瘦身钩子；同时含 v8.1 行 W1 D+ 语义压缩 2350→2090；v8.0 行 docs-slim 治理收口）
>
> **地位声明**：本文件 + `chapters/` 为 redteam-forge 架构**唯一真实事实源（SSOT）**。此前权威文档《最终定稿方案-唯一真实事实源.md》（v6.8）已全量吸收并删除（追溯快照：`.planning/archive/`，非权威）；《最终LLM安全优化方案》（v0.10.0）的架构语义已吸收进各章「LLM 优化增补区」，其需求级内容（§2/§9/§13）与执行产物留 `.planning/` 需求级（活跃需求经 `.planning/execution_status.md` 头部 `active_requirement_slug` 定位）。
> **单一编辑点纪律**：版本号唯一出处 = 本文件版本行；章节内容唯一编辑点 = `chapters/`；`dist/merged_full.md` 为生成物禁手改（`scripts/generate_arch_docs.py` 产出）。AGENTS.md 头部版本行为同步镜像，三处一致（INDEX.md = AGENTS.md 头部 = dist 头部）由 CI `arch-docs-consistency` job 校验。
> **§ 号冻结**：§0–§12 编号 = v6.8 原文一一对应、永不重编；「LLM 优化增补区」原文 § 号以【原优化方案 §x.y】括注溯源、不作本 SSOT 锚点。
> **变更记录唯一编辑点**：`.planning/governance/architecture_changelog.md`（append-only，每行含 `ASR 影响` 字段；v8.0 起承接原 §11.2 载体，§11.2 保留单行指针）。

## 一、章节注册表（固定 schema）

| §号 | 文件路径 | 一句话摘要 |
|---|---|---|
| §0 | chapters/00_charter_change_control.md | 三层 SSOT 总纲/单一出处纪律/变更控制（L0–L3 分层门 + ASR 优先四判据）＋工程化原则（静态优先/六步循环/有界执行/snip 惰性回收/O-01–O-12/R-01–R-10） |
| §1 | chapters/01_positioning_goals.md | 定位与目标＋硬边界 H0/Verified Impact/ASR 优先目标函数与指标优先级 |
| §2 | chapters/02_adr.md | 架构决策记录 D1–D13 唯一出处 |
| §3 | chapters/03_execution_architecture.md | 执行架构（分层/glue 模块/engines schema/依赖锁/载荷注册表）＋双层嵌套编排/融合衔接/攻击用例/配套工具链 |
| §4 | chapters/04_runtime_governance.md | 授权门与安全控制（scope/Governor/入口纪律/子进程安全/run 生命周期）＋静态编排优化设计（Playbook/路径/治理） |
| §5 | chapters/05_evidence_verdicts.md | 证据链机制（Wilson 四态/事件链/证据包/许可证边界）＋自主编排优化设计（档位/组件/路径逻辑）＋证据事件扩展与 Proof Card 增补 |
| §6 | chapters/06_content_framework_alignment.md | 内容层与框架对齐（AGENTS.md 结构/资产口径/映射可信机制/三场景命令）＋OffSec OSAI 对齐/框架逐项对齐矩阵/行业最佳实践对齐 |
| §7 | chapters/07_directory_naming.md | 目录结构与命名（目录树/gitignore/命名 10 硬规则/术语表/独立运行验证/源仓处置） |
| §8 | chapters/08_acceptance_ci.md | 验收体系 V1–V16/G1–G8/CI 四类 job＋AC-01..AC-09 载体映射＋验证标准与效果指标/兼容性影响 |
| §9 | chapters/09_roadmap_implementation.md | 实施顺序（阶段 0/A–F 路线表） |
| §10 | chapters/10_risk_register.md | 风险登记簿＋优化方案风险、对策与非目标 |
| §11 | chapters/11_document_governance.md | 文档治理（效力声明/§11.2 版本记录单行指针/§11.3 评审对照指针/§11.4 差异裁决指针） |
| §12 | chapters/12_audit_alignment.md | 实战对齐（§12.3 实战技术基线/§12.4 延后候选/§12.5 OffSec 对齐/§12.6 组件总览；§12.1/§12.2 台账已迁治理载体留指针） |

## 二、吸收映射表（历史吸收关系）

> v8.0 起本表为单行指针：v6.8 全量继承（§0–§12 → chapters/）与 v0.10.0 增补区吸收（11 源章节 → 各章增补区已实施）的逐版映射明细已迁 `.planning/governance/historical_ledgers.md` 与 changelog 历史记录（冻结只读）。现势结论：13 章 100% 已实施（P5 宣布〔决策 137〕），增补区 11 源章节已实施（76 装饰标题逐字在位）。

## 三、状态汇总（指针）

- v6.8 原文区：13 章 100% 已实施（机械保真校验 13/13 PASS）；状态机制已于 v8.0 退役（frontmatter 收敛 `{section}`），现行态以本注册表为准。
- LLM 优化增补区：11 个源章节已实施（P5 宣布〔决策 137〕实施对齐成立，随 v7.6 翻转登记）；3 个源章节留需求级（§2/§9/§13，锚点由冻结清单登记）。
- 增补区边界机械可判：章内 `<!-- llm-opt-supplement:start/end -->` 定界符标记块（v8.0 起标记行仅保留 source 溯源子句）。

## 四、变更控制入口

- 变更一律走 00 章 §0.4 分层门：L0/L1 = 完整六步（影响面 grep → 章节单点编辑 → 本 INDEX 版本行递增 → `.planning/governance/architecture_changelog.md` 追加〔含 ASR 影响字段〕→ AGENTS.md 头部同步 → 三命令 + CI）；L2 = 已知面扩展轻量通道（自主执行留痕，S-EX-3）；L3 = 零语义直接 PR。变更记录唯一编辑点 = changelog 载体。
- 版本谱系（v5.0–v7.7 逐版叙事）已迁 `.planning/governance/architecture_changelog.md`；现势版本 = v8.3（ROE 契约登记，2026-12-30；W2 预算治理于 v8.2，W1 压缩于 v8.1，治理收口于 v8.0）。
- 治理脚本：`scripts/generate_arch_docs.py`（chapters → dist 组装 + 版本一致检查）；`scripts/lint_arch_refs.py`（§ 引用可解析/版本三处一致/锚点唯一/注册表一致/归档纪律/工程面反耦合/frontmatter 仅 section/过程内容探测/预算门）。脚本行为 = 治理契约一部分，其语义变更同走 §0.4。

## 五、文档预算登记（B1 · v8.2 · 机械执行 = lint 检查 8）

| 面 | 上限 | 计数口径 |
|---|---|---|
| chapters/ 总量 | 软 2090 / 硬 2200 | 13 章 `len(splitlines())` 合计（硬超限阻断、软超限预警；处置 = 同章零和或 §0.4 预算交易，ch00 §0.4） |
| ch05 单章 | 482 | W1 实际 438 × 1.10 校准（最长章单独设防） |
| AGENTS.md | 130 | 手写面 = 全文件剔除 `generated:start/end` 机械生成资产索引块（2026-12-27 用户拍板：生成块随资产数自动伸缩，非手写治理内容） |
| INDEX.md | 60 | 全文件（本节自身计入） |
| dist/merged_full.md | 不设 | 生成物禁手改（lint 检查 4 守护），不入预算 |

## 六、最佳技能组合契约指针

- 编排层固定入口 = `.planning/governance/skill-combination-contract.md`（第一原则 = 高攻击成功率居首；P0–P6 阶段×技能×机械判据×产物；分层变更门路由）。
