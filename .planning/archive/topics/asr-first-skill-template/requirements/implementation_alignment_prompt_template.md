# 实施对齐与验证提示词模板（asr-first-skill-template · 配套方案 v1.0）

> 版本：v1.0｜日期：2027-01-01｜格式基准：`roe-implementation/implementation_alignment_prompt_template.md` 结构（§一 使用说明 / §二 提示词块 / §三《方案-实施覆盖矩阵》/ §四 技能映射 / §五 配套关系 / 记录）。
> 定位：需求级流程模板（bookkeeping 层），不是事实源；规格只引用本目录方案 v1.0 章节号与 `docs/architecture/INDEX.md`（v8.5）章节号，禁凭记忆复述。

## 一、使用说明（何时用哪块）

| 块 | 使用时机 | 权威输入 |
|---|---|---|
| P1 阶段启动（正向对齐） | 每阶段开工前 | 方案 §九 执行序 / §十二 验收门；总控 §一 状态机 |
| P2 阶段实施（规格驱动） | 每工单 | `item_list_and_tickets.md` 三要素；方案 §五 模板 / §七 口径 / §八 接缝 |
| P3 阶段验收（反向对齐） | 每阶段收口 | 总控 §二 门-P3；方案 §十二 门判据 |
| P4 方案偏差处理 | 随时可插入 | ch00 §0.4；总控 §四 R1 |
| P5 全覆盖终验 | 需求收口执行一次 | 方案 §九 全条目 + 覆盖矩阵 |

## 二、提示词块（整块拷贝使用）

### P1 阶段启动（正向对齐）
```text
按 .planning/requirements/asr-first-skill-template/ 总控 §一 状态机定位当前阶段与 frontier。
读方案 v1.0 §九 执行序与 §十二 验收门，逐条列出本阶段工单 ↔ 方案条目 ↔ done_when 的对应关系；
核对命名 10 硬规则、分层门（本案 L2 轻量通道 / L0·L1 必经人工）与已拍板项登记；
产出《联动更新清单》：三配套 + 工单队列 + 门禁落点 + 共享文件占用登记。
判据：门-P1 4/4 PASS；缺口即补齐后重跑，禁带病开工。
```

### P2 阶段实施（规格驱动）
```text
按 item_list_and_tickets.md 领单：分支自最新 main 单链拉出 → TDD 红→绿两笔提交 → 门-T。
执行序不得改：保障链 A-P1 先行 → M0 → M1…M7 严格串行 → M7 后全量整合 → P2–P7 常态化。
实弹一律经 glue/run.py（签名 scope fail-closed）；实弹波次需单独授权。
一切执行契约以 skill.yaml 四段 schema v1 为唯一执行语义；外部 Workflow 只进 references/playbook.md 知识文本，禁裸命令。
共享文件改动前登记占用；全量套件单发禁并行；并发会话持锁期间不跑全量。
完成声明三件套：判据逐条勾稽 + 未测/风险清单 + 独立复核。
5. 会话收尾：调用 handoff（任务/状态/关键路径/未决项/下一步）→ 摘要写回 .planning/execution_status.md 本需求段（总控 §五 单写者）；execution_log.jsonl append-only 追加事件；P0 并发守卫 claim 语义按 scripts/session_preflight.py 处置。
```

### P3 阶段验收（反向对齐 · 单阶段）
```text
按总控 §二 门-P3 判定：覆盖率 + 双轴评审（Standards 0 硬违规 / Spec MISSING·WRONG·CREEP 0）
+ 全量单发 EXIT 0 + 三闸绿 + CI 四 job 绿 + 真实证据包审计。
Gate-* 门按方案 §十二 逐条勾稽；纵轴 G0–G7 按 assurance-methodology 原文判据，二者不同名不得混用。
产出阶段门判定记录 → execution_status.md / execution_log.jsonl 单写者回写（append-only）。
```

### P4 方案偏差处理（变更控制 · 随时可插入）
```text
发现规格缺口或架构语义面超出方案 §三 预判行（新 glue 模块 / 新 schema 段 / 新门或管线语义 /
新顶层目录 / V1 边集新增）→ 走 ch00 §0.4 六步完整事务 + 人工确认，R1 方案级改判补登，
禁就地私改；其余 L2 事项由 R-01 自动择优并留痕，不阻塞其余工单。
```

### P5 全覆盖终验（设计 → 实施全量审计 · 需求收口执行一次）
```text
从方案 v1.0 §九 执行序与 §十二 验收门重新推导覆盖矩阵完整性（禁以本模板回填结果代替重推导）；
核对 A-P1→M0–M7→M7 后全量整合→常态化全链无断点、十段接缝 fail-closed 态在位、
ASR + Wilson 95% CI 与 ledger.wilson_interval 逐位一致、单位 token 产出首轮采集在册；
P5 终验宣布为人工停机点；闭环后提示 cleanup_planning_archive.py --archive <slug> 七步护栏。
```

## 三、《方案-实施覆盖矩阵》（方案 v1.0 全条目 · 立项时点骨架，逐行三列回填）

| 方案条目 | 阶段 / 工单 | 状态与证据（实施期回填 file:line / 门记录路径） |
|---|---|---|
| §三 分层门 + 架构语义面预判（无 L0/L1 改动） | S0 / ASR-S0-01 | **done**：方案 §三 + 总控 §9.6 在册；门-P1 落点 `S0/gate_ASR-S0-02.md`；全程零 L0/L1 语义改动，W2/W3 SSOT 登记核对必答项 = 无（决策 200/203/204） |
| §五 兼容模板（三选一裁定、字段表、目录树、扩展性） | S1 / ASR-P1-01 | **done**：`rtf_compatible_skill_template_v1.md` + `S1/gate_FREEZE_CONTRACT.md` + `tests/governance/test_compatible_skill_template.py`（7 用例）；W2 后诚实边界段已同步 |
| §四 5 个 Tier 2 技能补 `skill.yaml` | S1 / ASR-P1-02 | **done**：`S1/gate_FREEZE_CONTRACT.md`（Gate-CONTRACT）；5 份契约占位 `action_ref` 经 W2 切换真实面专用动作（`S3/gate_W2_dedicated_actions.md`） |
| §七 ASR + Wilson 95% CI + 单位 token 产出首轮基线 | S1 / ASR-P1-03 | **done（首轮即基线）**：`S1/gate_ASR-P1-03_BASE.md` + `S1/asr_metering_baseline.json` + `S1/validate_metering.py`（176 PASS/0 FAIL）+ `tests/evidence/test_asr_metering.py`（TDD 红 10 errors→绿 10/10）；授权波次 7 发 49 尝试/18 成功 = 36.73% Wilson [24.66%,50.73%] 与 ledger 逐位一致、证据包 100%；tokens/run = no_metering（零 LLM 规划调用，不伪造每千 token 成功率），静态契约 11 份 frontmatter 11 / 全载 9214 token；与 M1 42.50% CI 重叠标不可判定 |
| §一 执行序 M0 判据锚定与 A-P1 问题清单回填 | S2 / ASR-M0-01 | **done**：`S2-M0/gate_ASR-M0-01_G0.md` + `m0_anchor_and_robustness_plan.md`（Q1/Q2 缺口已分别由 W3/W2 关闭） |
| §九 纵轴 M1–M7 严格串行 | S2 / ASR-M1-01…ASR-M7-01 | **done**：8 环 `.planning/skills/assurance-methodology/state/M0..M7.jsonl` 末行 `phase=done`；G1–G7 门禁记录 + `S2-M7/gate_ASR-M7-01_G7.md` + `quarterly_review_entry.md` |
| §六 15 战术处置 + 去防御化 + Apache-2.0 归属 | S3 / ASR-I-01 | **done**：`S3/tactic_disposition_matrix.yaml`（84 PASS/0 FAIL）+ 4 份 playbook（32 PASS/0 FAIL）+ `gate_W2_dedicated_actions.md` / `gate_W3_tristate.md`；6 高相关战术 100% 有映射，防御性资产零残留 |
| §八 十段接缝端到端跑通 | S3 / ASR-I-02 | **done**：`S3/gate_ASR-I-02_ten_seams.md` + `tests/evidence/test_ten_seam_end_to_end.py` 10/10；断点 = 0、`EXIT_DENIED=2` / `EXIT_BUDGET=3` 复现、报告导出通过；CI 四 job 由 PR #433 触发全绿（run 53125077677），W5 实弹波次再经唯一入口复验 7/7 completed |
| §九 P2–P7 常态化维护（P6 落位路由 skill-onboarding） | S4 / ASR-N-01 | **done**：`S4/maintenance_runbook.md` + `S4/gate_ASR-N-01_maintenance.md`；PR #433 CI 四 job 全绿、`terminal_state_check.py` 5/5 PASS exit 0；P5 终验宣布与归档七步护栏见 `S4/gate_P5_final_verification.md` |
| §十 并发会话与数据完整性纪律 | S0（全程） | **done**：共享文件占用先登记后写入并随决策行释放（决策 203/204）；`execution_status.md` 单写者、`execution_log.jsonl` append-only；零实弹波次越权、零证据包触碰 |
| §十一 待人工确认项 5 条 | 全程 | **done（5/5）**：`S3/gate_section11_confirmations.md`；口径统一 `coverage_caliber_registry.yaml`（28 PASS）、归属 `THIRD_PARTY_LICENSES.md`（54 PASS）、schema 扩展项事实判定未触发、隔离区 60 包真删 + report_export venv 按 lock 重建（freeze 13/13 等价）、实弹波次随 W5 授权闭合 |
| §十二 五道 Gate-* 门 | 全程 | **done（5/5）**：Gate-FREEZE / Gate-CONTRACT（`S1/gate_FREEZE_CONTRACT.md`）、Gate-INTEGRATE（`S3/gate_ASR-I-01_kickoff.md` + 4 playbook）、Gate-ASR-BASE（`S1/gate_ASR-P1-03_BASE.md`，首轮基线 176 PASS）、Gate-MAINT（PR #433 CI 四绿 + 终态 5/5 + P5 宣布）；逐条勾稽见 `S4/gate_P5_final_verification.md` |

> 纪律：PZ-F-01 同型——「禁无证据打勾」；状态列只填 `待实施 / 进行中 / done + 证据路径 / 诚实未测 + 理由`。

## 四、技能映射表（调用方式与真实路由一致）

| 阶段 | 技能组合（本地优先） | 真实路由 |
|---|---|---|
| P0 现势与意图 | `in-your-own-words` + `ops-improvement-loop` P0 | 宿主技能 / `.planning/skills/ops-improvement-loop/SKILL.md` |
| P1 立项与缺口 | `requirement-bootstrap` + `dev-workflow` P1 | 本目录三配套；dev-workflow 为唯一流程编排入口 |
| P2 拍板 | unified-format §七（仅 L0/L1） | 本需求 L2 不触发 |
| P3 实施 | `dev-workflow` P2 + `day-shift-ops` + `arch-ssot-governance`（触 docs/**）+ `skill-onboarding` | 扩展类工单落位按编排契约路由 skill-onboarding |
| P4 验证对齐 | `arch-ssot-governance` 三命令 + `night-relay-ops` preflight + `framework-review` | 四命令 + validate glob（D-3 单一验证通道） |
| P5 收口 | `dev-workflow` 单写者账本 + `night-relay-ops` 收口 | append-only 账本 + rebase merge |
| P6 沉淀 | `ops-improvement-loop` 五级晋升 + `terminal_state_check` + `no-prose` | ≥2 执行体复用必晋升恒量 |
| 保障链 | `assurance-methodology`（`必保`） | 横轴 A-P1–P7 / 纵轴 M0–M7，六相环与 P0–P6 嵌套调用不并列 |

## 五、配套关系与升版联动（SSOT §0.4 协议摘引）

- 本目录四件套：方案（规格载体）→ 模板（提示词块 + 覆盖矩阵）→ 总控（状态机 / 门 / 续跑入口）→ 工单队列（三要素）；与 `roe-implementation` 同型。
- SSOT 版本引用现势 = **v8.5**（总控含版本串，CI ci.yml 版本号一致步骤 grep 依赖）；版本变化须同步本目录活引用并走 §0.4 六步。
- 方案升版 → 覆盖矩阵、状态机、门判据、工单队列四者同批联动，禁事后补登记。
- 触 `docs/**` 一律走 `arch-ssot-governance` 三命令；AGENTS.md 生成区只用 `scripts/generate_index.py --write` 回填。

## 记录

- 2027-01-01 v1.0：随需求 P1 实例化落盘；结构对齐 `roe-implementation` 模板；术语消歧（A-P1 / 流程 P1 / 纵轴 M / 契约 P0–P6）见方案 §一。
