# 实施对齐与验证提示词模板（offender-skill-import · 配套方案 v1.0）

> 版本：v1.0｜日期：2027-01-01｜格式基准：`asr-first-skill-template/implementation_alignment_prompt_template.md` 结构（§一 使用说明 / §二 提示词块 / §三《方案-实施覆盖矩阵》/ §四 技能映射 / §五 配套关系 / 记录）。
> 定位：需求级流程模板（bookkeeping 层），**不是事实源**；规格只引用本目录方案 v1.0 章节号与 `docs/architecture/INDEX.md`（v8.5）章节号，禁凭记忆复述。

## 一、使用说明（何时用哪块）

| 块 | 使用时机 | 权威输入 |
|---|---|---|
| P1 阶段启动（正向对齐） | 每波次开工前 | 方案 §四 战术维度 / §七 波次表 / §九 执行序 / §十 验收门；总控 §一 状态机 |
| P2 阶段实施（规格驱动） | 每工单 | `item_list_and_tickets.md` 三要素；方案 §三 准入判据 / §五 专门 skill 规格 / §六 试点 12 步 |
| P3 阶段验收（反向对齐） | 每波次收口 | 总控 §二 门-P3；方案 §十 各 Gate 判据 |
| P4 方案偏差处理 | 随时可插入 | ch00 §0.4；总控 §四 R1 |
| P5 全覆盖终验 | 需求收口执行一次 | 方案 §七/§九/§十 全条目 + 本文件 §三 覆盖矩阵 |

## 二、提示词块（整块拷贝使用）

### P1 阶段启动（正向对齐）
```text
按 .planning/requirements/offender-skill-import/ 总控 §一 状态机定位当前波次与 frontier。
读方案 v1.0 §四 战术维度、§七 波次表与 §十 验收门，逐条列出本波次工单 ↔ 方案条目 ↔ done_when 的对应关系；
核对命名 10 硬规则（ch07 §7.3）、分层门（本案主体 L2；L0/L1 必经人工）与已拍板项登记；
核对 15 战术表逐字保真（合计 3318 条关联，非独立技能数）、15/15 行有非空分期值（E-7）与口径演进 E-1..E-8 在册；
核对方案 §五 5.3 整合代价评分（每条必填既有承载物 host_asset，integration_cost <= 2 才准入）、5.2 零破坏判据、
§五·补.3 glue 编译/派发契约与 §五·补.4 证据→报告→截图→复现链路承载、口径演进 E-1..E-11 在册；
产出《联动更新清单》：三配套 + 波次队列 + 门禁落点 + 共享文件占用登记。
判据：门-P1 4/4 PASS；缺口即补齐后重跑，禁带病开工。
```

### P2 阶段实施（规格驱动）
```text
按 item_list_and_tickets.md 领单：分支自最新 main 单链拉出 → TDD 红→绿 → 门-T。
执行序不得改：W0（专门 skill + 三层判据 + 分期表 + Gate-PILOT 黄金样本）→ W1 → W2 → W3 → W4 → W5。
Gate-PILOT 九项未全绿前禁放量；外部语料只读抽取，禁复制正文进仓。
准入走方案 §三 三层判据：字段级禁用字段剥离并留去防御审查记录；技能级负向清单（防御/检测/护栏）禁导入；
取证复现例外只走证据链增强通道（glue/evidence.py / glue/proof.py / 证据包 / Proof Card / canonical SHA-256 / Wilson 四态）。
复用优先（方案 §五）：R1 优先复用 asr-first-skill-template 产出的 11 份 skill.yaml 契约 / 4 份 playbook / 专用动作 / 三态登记 / 核对器口径；
仅举证缺口才走 R2 = skill-onboarding 的 L2 增节；R3 新建技能目录须拍板，默认不启用。
落位动作一律路由 .planning/skills/skill-onboarding/ 六步（P6 常量路由不重写）。
AI red team 攻击能力首位（方案 §五·补）：AI 密切相关面按「增强 → 优化 → 补充」三类动作落到既有资产，
PyRIT/garak/promptfoo、prompt injection/jailbreak/system prompt leakage、RAG 与向量/嵌入、MCP tool poisoning、
agentic 工具滥用、model extraction/inversion、data poisoning、adversarial examples、multimodal 优先；传统面不得挤占 AI 波次。
导入对象定位（方案 §五·补.1）：本次导入补的是后段——传统 red team offender 攻击能力 + 取证复现能力；
AI 面攻击成功后仍要靠它们把模型层影响兑换成真实凭据与证据收据。
凭据导向四级（方案 §五·补.2）：P① AI web 相关 AI 应用直接取得凭据（最优先）> P② 传统 offender 凭据链
> P③ 取证复现/证据收据增强 > P④ 其余方向分期；P① 在 W1 优先于任何候选。
图中 15 战术方向均可导入（E-7）：取消战术级拒绝/延后，但技能级防御/检测/护栏负向清单、签名 scope 与
纯破坏性实弹禁区不放宽；TA0040/TA0112 走登记层或授权靶场内受控条件吸收，禁把「可导入」读作「可执行破坏」。
终态与证据闭环（方案 §五·补.4）：终态 = 最终目标的敏感数据（secret_extract / canary_match 确定性判据）；
证据留存走 glue/evidence.py#capture_screenshot_evidence + 证据包 + Proof Card；截图整合进报告走
glue/operator.py#generate_report 的 screenshot_index / report_gate 双证门 + glue/report_export.py PDF/7z；
取证复现命令/方法经 _PROOF_KINDS 的 command/transcript 落到报告「可复制复现步骤」用于实证。
glue 可执行适配（方案 §五·补.3）：导入模板产出可被 glue/run.py _stage_skill_compile 消费的 skill.yaml，
action_ref/success_signals 已注册、proof_requirements ∈ _PROOF_KINDS、evidence_requirements ∈ _EVIDENCE_REQS、
on ∈ _ON_KEYS、argv 整值绑定；实弹仍经 run.py + 签名 scope 单独授权，禁只登记不执行的假适配。
一切执行契约以 skill.yaml 四段 schema v1 为唯一执行语义；Workflow 只进 references/playbook.md 知识文本，禁裸命令。
索引一律 scripts/generate_index.py --write 回填；触 docs/** 走 arch-ssot-governance 三命令 + R-03 清单。
实弹一律经 glue/run.py（签名 scope fail-closed）；实弹波次须单独授权。
共享文件改动前登记占用；全量套件单发禁并行；新核对器只落 stages/<slug>/ 过程产物，禁入 CI 验证通道。
完成声明三件套：判据逐条勾稽 + 未测/风险清单 + 独立复核。
5. 会话收尾：调用 handoff（任务/状态/关键路径/未决项/下一步）→ 摘要写回 .planning/execution_status.md 本需求段（总控 §五 单写者）；execution_log.jsonl append-only 追加事件；P0 并发守卫 claim 语义按 scripts/session_preflight.py 处置。
```

### P3 阶段验收（反向对齐 · 单波次）
```text
按总控 §二 门-P3 判定：覆盖率 + 双轴评审（Standards 0 硬违规 / Spec MISSING·WRONG·CREEP 0）
+ 全量单发 EXIT 0 + 四命令 4/4 + validate glob 10/10 + check_wake_words 白名单零变 + CI 四 job 绿
+ 真实证据包审计 + admission_report.yaml 逐条可复核。
再按方案 §十 对应 Gate 逐条勾稽；不过即停，禁带病进下一波次。
```

### P4 方案偏差处理
```text
发现方案缺口/冲突 → 停实施 → 写偏差单（触发条件 / 影响面 grep / 候选处置 / ASR 影响）
→ 按 ch00 §0.4 分层门路由（L2 自主留痕；L0/L1 完整六步 + 拍板 + changelog 行含 ASR 影响字段）
→ 架构语义面超出总控预判「无」时走 R1 方案级改判补登 → 复跑三命令后回到 P2。
```

### P5 全覆盖终验
```text
按方案 §七 波次表与 §九 执行序重新推导覆盖矩阵完整性（禁以回填结果代替重推导）；
各 Gate 逐条勾稽；未测/风险五类显式登记；独立复核 = 机械核对器独立重算 + CI 干净检出 tier=full；
terminal_state_check 五组判据 + 归档七步护栏 → 需求闭环归档。
```

## 三、《方案-实施覆盖矩阵》（P5 由执行体逐行回填 done，本表为骨架）

| 方案条目 | 波次/工单 | 机械载体 | 状态 |
|---|---|---|---|
| §一 目标与非目标（目标 1–10） | 全程 | 覆盖矩阵 + 各 Gate 判据 | done（目标 1–10 经判定表/分期表/准入报告/六门记录逐条承载） |
| §二 口径演进 E-1..E-13 | W0 | `tactic_import_phasing.yaml`（15/15 行有分期值）+ `validate_phasing.py` | done（IMP-W0-02 · E-1..E-13 在册 · validate rc=0） |
| §五 5.3 整合代价评分 | W0–W5 | `admission_report.yaml` 的 `host_asset` / `integration_cost` | W0 done（黄金样本 cost=1）；W1–W5 随波次 |
| §三 三层准入判据 | W0 | `admission_report.yaml` + 核对器 | done（IMP-W0-03 · validate_golden_sample rc=0） |
| §四 15 战术分期表 | W0 | `tactic_import_phasing.yaml`（15/3318 逐字） | done（IMP-W0-02 · 15/15 · 3318 · host_asset 15/15） |
| §五 复用优先分级（R1/R2/R3）+ 5.2 零破坏判据 | W0 | 复用优先判定表 + 四命令/validate glob 守恒 | done（IMP-W0-01 · 门-P3 PASS） |
| §五·补 AI 攻击能力增强/优化/补充 | W1/W2 | `admission_report.yaml` 动作类型 + Gate-IMPORT-AI | done（W1 6/6 + W2 3/3 全增强） |
| §五·补.1 两段链路 / §五·补.2 凭据四级 | W1/W3/W4 | 凭据链判据 + Gate-TRAD | done（P① W1 首位 / P③ W3 证据通道 / P② W4 deterministic + 显式登记） |
| §五·补.3 glue 实际执行契约 | W0/W1–W5 | `skill.yaml` 编译/派发 + Gate-PILOT ⑩ | W0 done（Gate-PILOT ⑩ 三闸+链编译实测 PASS）；W1–W5 随波次 |
| §五·补.4 敏感数据→证据→报告截图→复现实证 | W1/W3/W5 | 截图索引 / Proof Card / `report_gate` / `evidence_refs` | done（终态双锚 + 四载体形态核对 + command/transcript 复现承载） |
| §五·补.5 维护驱动与高 ASR | W5 | 季度复核 + P6 晋升 + Wilson 复测口径 | done（P6 常量路由在册 + 季度复核入口 + 零伪造 ASR 声明） |
| §五·补.6 攻击链完整性与 ASR 择优执行序 | W0/W1–W5 | `sp_*.yaml` + `compile_static_path` + 链完整性门 | W0 done（Gate-PILOT ⑬ 确定性编译 PASS）；W1–W5 每波次链门 |
| §五·补.7 模板型技能双重用途 / 执行引擎 | W0/W5 | 模板 SKILL.md（若 R3）+ Phase A/B 路由 | done（Phase A 闭环宣告；R2 增节承载判定面；R3 未启用；glue/run.py 执行引擎） |
| §六 黄金样本 12 步 / Gate-PILOT 十三项 | W0 | 试点资产 + 门禁记录 | done（IMP-W0-03 · gate_PILOT_2027-01-01.md） |
| §七 W1 AI 面 6 高相关战术 | W1 | 落位资产 + 映射条目 | done（IMP-W1-01 · Gate-IMPORT-AI 8/8 PASS · 6/6 增强落位） |
| §七 W2 AI 余量 | W2 | 同上 | done（IMP-W2-01 · Gate-IMPORT-AI2 6/6 PASS · 3/3 增强落位） |
| §七 W3 证据链增强通道 | W3 | 取证复现登记 + Gate-FORENSIC | done（IMP-W3-01 · Gate-FORENSIC 5/5 PASS · 逐条筛选在案） |
| §七 W4 传统面 + 凭据链（15 战术全向 E-7） | W4 | 传统面登记/改造 + Gate-TRAD | done（IMP-W4-01 · Gate-TRAD 6/6 PASS · P② 判据/登记层处置在案） |
| §八 三配套/slug/stages 落点 | W0 | CI 版本号一致步骤 | done（IMP-S0-01/02 · 四件套在位 · CI 版本一致 v8.5） |
| §九 P0–P6 组合 | 全程 | 决策行 + `execution_log.jsonl` | done（决策 212–219 + 事件流 append-only 全程） |
| §十 各 Gate | 各波次 | 门禁记录 | done（门-P3 ×2 + PILOT 13/13 + AI 8/8 + AI2 6/6 + FORENSIC 5/5 + TRAD 6/6 + FINAL 全绿） |
| §十一 风险与诚实边界（12 条） | W5 | 未测/风险清单 | done（Gate-FINAL §六 六项汇总 + 各门未测/风险清单） |

## 四、技能映射表（契约 §三，只引不复述）

| 阶段 | 技能 | 本案用途 |
|---|---|---|
| P0 | `in-your-own-words` + `ops-improvement-loop` P0 | 复述对齐 + 净树/四命令基线 |
| P1 | `requirement-bootstrap` + `dev-workflow` P1 | 三配套实例化 + 联动更新清单 |
| P3 | `dev-workflow` P2 + `day-shift-ops` + `skill-onboarding`（R1 复用；缺口时 R2 增节）+ `arch-ssot-governance` | 波次实施 / 交接 / 落位动作与上游判定 / docs 门 |
| P4 | `arch-ssot-governance` + `night-relay-ops` + `framework-review` | 三命令 + preflight + 映射复核 |
| P5/P6 | `dev-workflow` + `night-relay-ops` + `ops-improvement-loop` | 账本 / 收口 / 恒量晋升 |

## 五、配套关系

- 方案：本目录 `skill_import_requirements_design.md`（规格唯一出处，需求级）
- 总控：本目录 `automated_execution_master_control.md`（状态机 + 门 + 续跑入口）
- 工单：本目录 `item_list_and_tickets.md`
- 阶段产物：`.planning/stages/offender-skill-import/`
- 架构 SSOT：`docs/architecture/INDEX.md`（v8.5）；编排契约：`.planning/governance/skill-combination-contract.md`

## 记录

- 2027-01-01 v1.0：按 `requirement-bootstrap` 3.1 以归档先例结构实例化；P1–P5 块与覆盖矩阵骨架落盘，状态行由执行体回填，不预填 done。
