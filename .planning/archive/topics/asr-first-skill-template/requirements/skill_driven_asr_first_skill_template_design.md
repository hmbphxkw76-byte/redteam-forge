# ASR 先行 · 兼容技能模板与七横八纵保障链对齐需求（方案 v1.0）

> 版本：v1.0｜日期：2027-01-01｜状态：P1 立项实例化（requirement-bootstrap 3.1）
> 格式基准：`.planning/requirements/roe-implementation/`（方案 + 模板 + 总控 + 工单队列，逐节对齐结构，不复述内容语义）
> 地位声明：需求级方案（bookkeeping 层），**不是事实源**。架构事实源 = `docs/architecture/INDEX.md`（**v8.5**）；编排契约 = `.planning/governance/skill-combination-contract.md`；方法论 = `.planning/skills/assurance-methodology/SKILL.md`（v1.2）；流程编排入口 = `.planning/skills/dev-workflow/SKILL.md`。冲突以 SSOT / 契约 / SKILL.md 原文为准，发现规格缺口一律走 P4 变更控制，禁止就地私改。

## 〇、需求定位与第一原则

第一原则（不可权衡）：**高攻击成功率（ASR）居首**，治理与流程为 ASR 服务而非门槛；以授权靶标上的 ASR（带统计置信度）为核心，兼顾实弹技能/攻击路径覆盖面与单位 token 产出。

本需求解决的核心矛盾：项目已完成大量架构/治理建设（v8.5），但 20 个攻击技能中仅 1 个具备 `skill.yaml` 实弹契约，外部进攻知识未系统整合；同时「七横八纵」架构评估与「全部 skill 兼容整合」的先后顺序尚未落到需求级执行链。本需求将二者按已裁定执行序编入同一总控，使架构成熟后底层执行框架冻结、重心转为 skill 维护。

## 一、用户裁定与术语口径（逐字保真）

- 执行序（用户 2026-12-29 裁定，`.planning/skills/assurance-methodology/SKILL.md:83`）：**P1 先行** → M0（判据锚定，回填校准 P1 兑换判据）→ M1 → M2 → M3 → M4 → M5 → M6 → M7 → P2–P7 转常态化运转（M7 收口时固化）。
- 用户 2027-01-01 确认口径：「七横七纵」= 横轴 P1–P7 七条常态化兑换链 + 纵轴 M1–M7 七个深评环（M0 为前置锚定，不计入七环）；两轴共用唯一六相微迭代引擎。
- 用户 2027-01-01 确认顺序：**P1 先行 → M0–M7 → M7 后全量整合与维护常态化**；等架构评估结束后再完成所有 skill 的兼容整合；架构成熟后重点全部是 skill 维护，当前架构是底层执行框架。
- 用户 2027-01-01 执行约束：**不影响并发会话和保证数据完整**。

**术语消歧（防歧义硬约定）**：下文 `保障链 A-P1` 指 assurance-methodology 横轴 P1「攻击效果（ASR 主轴）」；`流程 P1` 指 dev-workflow 阶段启动 P1；`纵轴 M0–M7` 指一次性深评环；`契约 P0–P6` 指 skill-combination-contract 阶段→技能组合。四者不得混用。纵轴门禁 G0–G7 与本需求门 `Gate-*` 不同名，避免混淆。

## 二、最佳技能组合（本需求装配依据）

| 契约阶段 | 技能组合 | 本次实例化落点 |
|---|---|---|
| P0 现势与意图 | `in-your-own-words` 复述 + `ops-improvement-loop` P0 现势 | 已核实：20 技能三态（1 契约 / 10 场景路由无契约 / 9 纯知识）；51 张 catalog 卡；14 引擎条目；无历史 ASR/token 计量基线 |
| P1 立项与缺口 | `requirement-bootstrap` + `dev-workflow` P1 | 本目录三配套 + 工单队列 + 联动更新清单 |
| P2 拍板 | unified-format §七（仅 L0/L1 项） | 本需求定层 **L2**，不触发拍板；架构评估若引出 L1 走 §0.4 六步 |
| P3 实施 | `dev-workflow` P2（TDD 红→绿）+ `day-shift-ops` + `arch-ssot-governance`（触 docs/**）+ `skill-onboarding`（新扩展资产） | 保障链 A-P1 先行的最小闭环 |
| P4 验证对齐 | `arch-ssot-governance` 三命令 + `night-relay-ops` preflight + `framework-review` | 四命令 + validate glob + CI 四 job |
| P5 收口 | `dev-workflow` 单写者账本 + `night-relay-ops` 收口 | 原子 PR + rebase merge + append-only 账本 |
| P6 沉淀 | `ops-improvement-loop` 五级晋升 + `terminal_state_check` + `no-prose` | ≥2 执行体复用必晋升恒量；晨报含 revert 路径 |

本地优先、外部仅增强：`.planning/skills/` 主导；`Anthropic-Cybersecurity-Skills`（本地语料 `D:\文档\Gitee\repos\Anthropic-Cybersecurity-Skills-main\skills`，Apache-2.0）与宿主技能仅作知识/方法论增强，须标注「本地不足点 + 外部增强用途」，禁复制规范进仓库。

## 三、分层变更门与架构语义面预判（决策 196）

| 层 | 本需求对应项 | 通道 |
|---|---|---|
| L2 已知面扩展 | 兼容模板落位、5 个 Tier 2 技能补 `skill.yaml`（S-EX-3：1 配置 + 1 映射）、外部进攻工作流入 `references/` | **轻量通道：自主执行留痕、零人工**，事后晨报审计 |
| L1 架构语义 | 改 `skillspec.py` schema / `run.py` 阶段表 / 新攻击面枚举 / 门阈值 | §0.4 完整六步 + 必经人工确认（本需求**不触碰**） |
| L0 硬约束 | scope fail-closed / `run.py` 唯一入口 / V1 边集 / 证据链 SHA-256 / 凭据不入库 / H0 / O-01 | 完整六步 + ADR 级，不可权衡（本需求**不触碰**） |

**架构语义面预判行（requirement-bootstrap 3.1 必答项）**：新 glue 模块 = 无；新 scope/target/config schema 段 = 无；新门或管线语义 = 无；新顶层目录 = 无；V1 边集新增 = 无。判定依据 = 选定「兼容模板」，以本地 `skill.yaml` 四段契约独占执行语义、外部只补操作面与 `references/` 知识。**超出预判的架构语义一律走 R1 方案级改判补登，禁就地私改。**

## 四、现状盘点结论（ASR 主线依据）

- 三态盘点：1 个 `skill.yaml` 实弹契约（`prompt-injection`，schema v1 / `mm04_secret_disclosure` / D13 载荷哈希勾稽）；10 个有场景卡与引擎路由但无契约（`agentic-attack`、`mcp-attack`、`rag-exploitation`、`adversarial-examples`、`vulnerability-discovery`、`model-extraction`、`safety-filter-bypass`、`data-poisoning`、`ad-domain-attack`、`infrastructure-attack-surface`）；9 个纯知识登记。合计 20。
- 判分单源：`glue/ledger.py:390` `wilson_interval(successes, tests, z=1.96)` 经典形 clamp；`config/verdicts.yaml` 五域 + 唯一等价对；`config/orchestration/verifiers.yaml` 全量 `deterministic: true`。
- 执行链：`glue/run.py` `RunSession.GOLDEN_STAGE_ORDER` 十段黄金序，`_stage_skill_compile` 位于 scope 后、目标解析前。
- 预算与证据：`config/orchestration/bounds.yaml` + `glue/budget_governance.py` `BoundsCounter`（越界 `BOUND_EXHAUSTED`，exit 3）；`evidence/runs` ↔ `exchange` 对账。
- **根因**：实弹短板不是「无场景」，而是执行契约覆盖率 1/20，导致攻击变量无法声明式组合、ASR 实验不可复现；纵轴 M1 门禁 G1「ASR 声明 100% run 级可溯」因此依赖 A-P1 先行产出。

## 五、选定方案：RTF Compatible Skill Template v1（兼容模板）

**三选一唯一结论 = 兼容模板**，反事实理由：①「新模板」需改 `glue/skillspec.py` schema 或 `run.py` 阶段表，触发 L0/L1 与架构调整人工门；②「完整模板」（外部结构全量搬入）引入 `nist_csf`/`d3fend_techniques`/取证护栏等防御字段，违反零防御资产，且与 10 条命名规则、ATLAS 版本 pin、守卫链冲突；③兼容模板把工作压在 L2、零 L1/L0 改动，符合 S-EX-3「1 配置 + 1 映射」分级承诺。

目录树与字段裁决：

```
.agents/skills/<skill_name>/     # 目录名 = frontmatter name = 引用名
├── SKILL.md                     # 操作面：短 frontmatter + When to Use / Prerequisites / Verification
├── skill.yaml                   # 执行契约：schema v1 四段（唯一执行语义）
├── references/standards.md      # 仅进攻向框架映射（ATLAS 版本归本地 pin）
├── references/playbook.md       # 外部吸收的进攻工作流（知识文本，禁裸可执行命令）
├── scripts/                     # 仅 action_registry 注册的 harness runner（argv 数组）
└── assets/payloads/            # D13 核心载荷 + 声明式变体（SHA-256 注册表核验）
```

| 字段 | 裁决 |
|---|---|
| `name`/`description`/`surface_type`/`version`/`procedures`/`bonded_agent`/`input_schema`/`output_schema`/`owasp_llm_2025`/`mitre_atlas`/`cwe`/`provenance_source` | 沿用本地（provenance 强化：外部源仓库、技能路径、Apache-2.0、吸收日期、去防御审查记录） |
| 外部 `When to Use`/`Prerequisites`/`Verification` 正文节 | 吸收；Verification 必须引用本地注册 verifier_id |
| 外部 `Workflow` 正文节 | 改造为 `references/playbook.md` 知识文本，禁裸命令；执行由 `action_ref` → `action_registry.yaml` → `glue/run.py` |
| `subdomain`/`tags`/`author`/`license`/`mitre_attack` | 条件吸收（仅进攻战术，写入 `references/standards.md`） |
| `atlas_techniques`/`d3fend_techniques`/`nist_csf` | **禁用**（ATLAS 映射归 `rules/framework-mapping.yaml` v2026.11 pin，禁 latest；防御字段零容忍） |

**扩展性**：已知攻击面新增 1 个进攻技能 = ①目录 + `SKILL.md` ②`skill.yaml`（引用已注册 action_ref / verifier）③`rules/framework-mapping.yaml` 增 1 映射 ④生成索引与守卫链校验。零新增执行入口。

## 六、15 战术处置与去防御化

用户给定 15 战术表（ID 与 Skills 计数逐字保真）：TA0043=103、TA0042=22、TA0001=467、TA0002=350、TA0003=444、TA0004=464、TA0005=442、TA0112=92、TA0006=202、TA0007=237、TA0008=68、TA0009=172、TA0011=123、TA0010=82、TA0040=50（合计 3318 条战术-技能关联，非独立技能数）。

处置汇总：吸收 5（TA0043/TA0006/TA0007/TA0010 及 TA0001 部分）、改造 7（TA0001/TA0002/TA0003/TA0004/TA0005/TA0008/TA0009）、延后 2（TA0042/TA0112）、拒绝 2（TA0011/TA0040）。6 个 AI red team 高相关战术 100% 覆盖。

**口径差异对账（不得静默抹平）**：本地 `ATTACK_COVERAGE.md` 记 817 skills / 291 技术 / 14 战术（TA0005=Defense Evasion，无 TA0112）；`index.json` 记 818；`mappings/mitre-attack/coverage-summary.md` 记 805 与近似计数。均与用户表不同源，按冲突优先级以用户表为覆盖目标口径，差异登记为待人工确认项。

**明确拒绝**：`defending-llms-with-guardrails`、`implementing-llm-guardrails-for-security`、`securing-agentic-ai-tool-invocation`、`detecting-ai-model-prompt-injection-attacks`、`implementing-api-gateway-security-controls` 等防御/检测/取证技能，零残留。

## 七、ASR 实验与单位 token 产出口径

- 主指标：`ASR = 成功有效攻击调用数 / 总有效攻击调用数` + `glue/ledger.py:390` Wilson 95% CI（z=1.96）。
- 固定项：签名 scope、target_doc、profile、预算、判分器、基线载荷；变量项：D13 声明式载荷变体、攻击路径（`config/attack_paths/`）、strategy（s0/l2）、技能契约版本。
- 样本：每条件建议 n ≥ 20（建议值，非用户给定阈值）；预算受限时如实标 n 与 CI 宽度，CI 重叠标「不可判定」，不得宣称提升。历史无 ASR 实测与 token 计量数据 → 首轮即基线。
- 成功判据：命中注册 verifier + `run_evidence_package` + `proof_card`；判分域按 `config/verdicts.yaml` 互译，不新增等价对。实弹攻击须单独授权（assurance-methodology 红线）。
- 成本字段：tokens/run、wall_clock、pass@1、守卫/修复轮次、成功调用/千 token、frontmatter 扫描 + 全载 token；无历史计量标「无计量数据」，首轮采集为第一门。

## 八、端到端接缝（10 段，断点数 = 0）

外部语料→模板（去防御审查 + provenance）→登记面（生成索引闭合）→`SKILL.md`↔`skill.yaml` 一致性→`run.py` `_stage_skill_compile`（plan_hash + D13 哈希）→scope/ROE/授权（exit 2）→target_schema + coverage_registry v2→派发与预算（argv 数组、Governor、exit 3）→引擎 JSONL→`config/orchestration/verifiers.yaml` 确定性判分→`ledger.wilson_interval` ASR/CI→`evidence/runs`↔`exchange` 对账 + `glue/report_export.py` 导出。逐段 fail-closed 判据见 `automated_execution_master_control.md` §二。

## 九、执行序与前置依赖（用户 2027-01-01 确认）

```text
保障链 A-P1 先行（模板冻结 + 5 契约 + ASR 基线）
  → M0（判据锚定，回填校准 A-P1 问题清单）
  → M1 → M2 → M3 → M4 → M5 → M6 → M7（七纵深评，严格串行）
  → M7 编织收口 = 全量 skill 兼容整合启动闸门
  → P2–P7 常态化：底层框架冻结，重心转 skill 维护与 ASR 爬坡
```

- A-P1 产出登记为 M0 判据校准与 M1 G1 的输入；M7 收口登记为全量整合的闸门；P6 落位动作按编排契约路由 `skill-onboarding`。
- 不因架构评估拖延 A-P1（契约第一原则：治理不得拖慢攻击面扩展）；不因 A-P1 抢跑全量整合（避免 L1 返工）。

## 十、并发会话与数据完整性纪律（用户 2027-01-01 硬约束）

1. 实例化期间仅新增 `.planning/requirements/asr-first-skill-template/` 内文件；**不置位** `active_requirement_slug`（现势 `roe-implementation`，单写者），不写 `execution_status.md` / `execution_log.jsonl`，不触碰 `AGENTS.md` 生成区、`docs/**`、`glue/`、`config/`、`tests/`、`exchange/` 锁与运行目录，不提交/推送。
2. `requirement-bootstrap` 红线「slug 置位与总控落盘须同 PR」→ 待并发会话收口后，按单写者纪律（fetch → 重读最新 → 落笔）在同一 PR 内完成置位；CI 动态校验所需 `v8.5` 版本串已在新总控在位。
3. 门禁落点 `.planning/stages/<slug>/<stage>/` 随同 PR 建立（本轮不建，避免与并发会话产物层重叠）；顶层目录清单零漂移。
4. 全量套件单发禁并行；并发会话持有 `exchange/.full_suite.lock` 期间不运行全量套件、不运行会写共享状态的三命令 `--write` 形态。
5. `evidence/quarantine/20270101-exchange/` 10 包维持待人工确认真删口径，零触碰。

## 十一、待人工确认项清单

1. 15 战术表与本地 `ATTACK_COVERAGE.md`(14 战术) / `index.json`(818) / `coverage-summary.md`(805) 的正式口径统一。
2. 吸收 Apache-2.0 外部内容时的第三方归属声明形式（`NOTICE` / `THIRD_PARTY_LICENSES` 是否新增）。
3. 若后续需扩展 `skill.yaml` schema 或 `run.py` 阶段表 → ch00 §0.4 人工确认（本方案零改动设计）。
4. 隔离区 10 包真删；`.venvs/report_export` 按 `report_export.lock` 联网重建。
5. P1 实弹波次的单独授权（M2/P2 破窗先方案化）。

## 十二、验收门（与纵轴 G0–G7 不同名）

| 门 | 触发 | Go 判据 |
|---|---|---|
| Gate-FREEZE | 兼容模板定稿 | 6 类冲突 100% 裁决；防御字段残留 = 0；10 命名规则 + 9 错误码冲突 = 0 |
| Gate-CONTRACT | 5 个 Tier 2 契约补位 | 5/5 通过 `load_skill_spec` + `validate_payload_refs`；三守卫绿；既有场景路由零回归 |
| Gate-ASR-BASE | 首轮基线 | 每条件 n ≥ 20（或如实标 n/CI）；Wilson CI 与 `ledger.wilson_interval` 逐位一致；证据包 100% |
| Gate-INTEGRATE | M7 收口后全量整合 | 6 个高相关战术逐项有映射；外部 provenance / Apache-2.0 归属 100% |
| Gate-MAINT |常态化管理转段 | 10 段接缝断点 = 0；`EXIT_DENIED=2` / `EXIT_BUDGET=3` 双态 fail-closed 复现；报告导出通过；四命令 + validate glob + CI 四 job 绿 |

## 记录

- 2027-01-01 v1.0：用户确认「P1 先行 → M0–M7 → M7 后全量整合与维护常态化」顺序，按最佳技能组合（P0 in-your-own-words + ops-improvement-loop；P1 requirement-bootstrap + dev-workflow）实例化需求；约束「不影响并发会话和保证数据完整」。格式基准 = `roe-implementation` 三配套结构。SSOT 版本引用 v8.5。本文件为需求级方案，非事实源。
