# 权威基线 × 最佳技能组合 P0–P6 完整闭环方案（白班主执 · 夜跑交接）

> **文档定位**：编排层 bookkeeping（入 git、不入分发面），由 `day-shift-ops`（白班 v1.2）D0–D5 主循环产出；不是事实源，不是架构规格。
> **唯一实施事实源**：`.planning/governance/audit_verification_baseline_2026-12-28.md`（下称「权威基线」，477 行，PR #306 rebase merge `6ceb97f`）。
> **唯一编排入口**：`.planning/governance/skill-combination-contract.md`（下称「契约」，第一原则 = 高攻击成功率 ASR 居首）。
> **代码事实锚点**：`0ff9c18e09c736644d3c5630e3cd28ad46bd6189`；方案落盘时 main HEAD = `6ceb97f`，旧队列并入修订时 main HEAD = `080835a`。
> **旧队列并入声明（2026-12-28 13:38 用户指令）**：`2026-12-27CDE_queue.md` 9 个 pending（D-02..D-05 / E-01..E-05）与 `2026-12-26E_queue.md` E6（L2 leaf 提取评估）**不删除、不静默取消**，全部并入本方案第 3 节波次 S6（AB-21..AB-30）统一编排；E5（L4）与 E7（L3）已由 1227-F3 / PR#262（`f1ac073`）兑现，仅作终态留痕。队列文件本体保留（授权依据、预确认记录、G4 检查对象）。
> **引用格式**：`依据 = .planning/governance/audit_verification_baseline_2026-12-28.md 第 <N> 节`。本文件内部小节一律用「第 N 节 / 第 N.M 节」标识，避免与 SSOT `§x.y` 锚点命名空间冲突（决策 169 先例）。
> **本轮边界**：仅产出闭环方案与交接件，不改生产代码 / 配置 / 测试 / SSOT / 唤醒词 / 生成区；提交 PR 与夜跑交接依用户确认执行。
> **预确认记录（2026-12-28 15:2x 用户集中拍板 · AskUserQuestion 12 项全数按首选推荐确认）**：Q1 = 复用既有边 orchestrate→opsec / budget_governance→opsec，零新增 V1 边；Q2 = `asr(scope)` 落 `glue/evidence.py` 内聚合，零新模块零新边；Q3 = 批准开一条 V1 白名单边合并 canonical codec 至 `ledger.canonical_sha256`（排 S5 不阻塞火力）；Q4 = AB-17 待 AB-03/AB-16 收口后再评估；Q5 = 先落注册表 + 转换函数（零语义变更），Wilson 单源收敛单独拍板；Q6 = 扩展既有 static-checks 步骤，必检 contexts 不变，禁私有检查脚本；Q7 = 仅当工单实际写入 `docs/**` 时按 ch00 0.4 六步升版 v8.2→下一版 + R-03 清单，纯编排层工单不升版；Q8 = M7 / M4×S5 / M6×S3 / M2×S1 走轻量通道（1 config + 1 映射），仅隔离 mock 靶场；Q9 = 实施 AB-22 (D-03) 消费 `report_export.lock`（AB-08 转为确认锁被消费后复核，不另行清理）；Q10 = AB-01（四轴位次 #1）先行、AB-25 随后叠加；H1 = 恢复夜跑自动化派发（撤销 2026-12-27 停机点），目标首发 = 2026-12-28 18:00（validFrom = 17:00）；H2 = 指定 `2026-12-27CDE_queue.md` 走分支 B append（禁触 status 列）。全部首选推荐与 revert 路径见第 4 节表；未确认项 = 无。

---

## 第 0 节 基线声明、四轴排序裁定与契约四不变量

### 0.1 基线裁定摘要（权威基线第 0.1 / 0.2 / 6.1 节）

- **裁决统计**：58 项章内 + 14 项补充 = 成立 50 / 部分成立 1 / 不成立 3 / 无法验证 2 / 升级 1 / 闭合 1。
- **K1 已裁定**：四轴重排胜出，`A3 → A4 → C1 → A1(+A6) → A7/P4 → P3 → A2 → P0b → C3 → C2/C4/C5` 为唯一施工顺序；原路线图 `E0→P0→P1→…` 仅作对照，**禁止回退**。轴序 = 攻击能力（offender 实战效能，居首）→ 健壮性 → 可扩展性 → 适配性。
- **全局硬约束**：L0 七项不可权衡；禁止将已证伪的 3 项不成立与 9 项冲突面旧表述作为施工依据（见附录 A）。
- **回归基线**：全量套件 1889/1889 OK · 1388.660s · EXIT 0；四门禁 4/4 EXIT=0；CI 四 job 全绿。
- **双源合流**：审计基线工单（AB-01..AB-20，S1–S5）与旧夜跑队列未兑现工单（AB-21..AB-30，S6）并行构成完整施工集；两套队列归一为单一派发依据，消除 `handoff_gate.py` G4「队列歧义 fail-closed」根因；S6 属平台功能交付，与四轴攻击能力排序按写面依赖协调（见第 3 节 S6 与第 4 节 Q9/Q10）。

### 0.2 契约四不变量（本方案全程守恒）

| # | 不变量 | 本方案落实 |
|---|---|---|
| 1 | L0 硬约束七项（scope fail-closed / `glue/run.py` 唯一入口 / V1 边集 / 证据链 append-only + canonical SHA-256 / 凭据不入库 / H0 硬边界 / O-01 载荷保真） | 第 1 节逐条判定；L0 命中即拒绝轻量通道（validate A-02） |
| 2 | 单一出处（技能 = SKILL.md / 格式 = unified-format.md / 版本 = INDEX / 变更 = architecture_changelog.md） | 本方案只引用不复述规格；不新建流程技能 |
| 3 | 机械验证守恒（四命令 + 各技能 validate_skill.py = 全部验证通道，**禁新增私有检查**） | 第 3 节所有新载体一律扩展既有 validate 断言 / CI 步骤 / 四命令判据 |
| 4 | append-only 留痕（execution_log.jsonl 与 changelog 只追加；dev-workflow 单写者） | 第 6 节收口协议；更正走追加事件不回写历史 |

### 0.3 白班 D0/D1 现势实测（2026-12-28 13:26）

- D0：HEAD == origin/main == `6ceb97f`；porcelain 空；无开放 PR；无锁；worktree 唯一；队列目录在位。
- D1：`day_metrics.py` L1 = workorder_start 47 / workorder_done 49 / workorder_blocked 1 / auto_decision 58 / escalation 8 / day_handoff 1 / 事件总 305；`night_metrics` 心跳信号 unconfirmed-blocked 0 / superseded 0 / takeover_stale_lock 3；白班 `validate_skill.py` EXIT=0；夜跑 `preflight_check.py` **7/7 PASS**（G5 达标，含 6 处墙钟乱序 ADVISORY 属正常）。

---

## 第 1 节 基线条目 → L0/L1/L2/L3 分层门映射

判定依据 = 契约第 2 节分层门表与 SSOT `chapters/00` 0.4 节（薄指针，禁复制原文）。**L0 七项为全局不变量，下表只标「是否触 L0 关键词而强制六步」**。

| 层 | 通道 | 人工介入 | 机械判据 | 本方案涵盖条目（工单号见第 3 节） |
|---|---|---|---|---|
| **L0 硬约束** | ch00 0.4 六步 + ADR 级 | 必经不可权衡 | 命中 scope/run.py/V1/SHA-256/凭据/H0/O-01 关键词 → validate A-02 拒绝轻量通道 | AB-01（若增 V1 边）、AB-03（verify_plan_hash 覆盖域属性实证常驻）、AB-15（V1 边）、AB-18（L0 判据语义） |
| **L1 架构语义** | ch00 0.4 六步：影响面 grep → 单点编辑 → INDEX 版本行 → changelog 行 → 三命令 → CI | 必经 | 三处一致 + changelog ASR 字段在位 + R-03《联动更新清单》 | A1–A7 判据项、C1–C5 候选、六层目标架构与 Technique schema、ASR 度量定义、门阈值（AB-01/02/03/06/10/11/12/14/15/16/17/18） |
| **L2 已知面扩展** | 轻量通道：自主执行留痕，事后晨报审计 | 零 | S-EX-3：已知攻击面新 skill = 1 config + 1 映射；命名 10 规则 + validate + 三命令 | N1–N9 文档/注释/断言类、缺口③④、AB-04/05/07/08/09/13/19/20 |
| **L3 零语义** | 三命令 + 直接 PR | 零 | 三命令 EXIT 0 | 纯排版/锚点/注释修复（并入对应 L2 工单） |

**SSOT 升版与 R-03 判定（用户边界 5）**：仅当工单实际写入 `docs/**` 时触发 L1 升版（v8.2 → 下一版 + changelog 行 + 三处一致 + R-03 联动清单 + `arch-ssot-governance` 三命令）；纯编排层工单不升版。第 4 节集中呈递此确认点。

---

## 第 2 节 P0–P6 最佳技能组合逐轮编排

严格按契约第 3 节表与第 4 节执行序；每轮声明输入、技能、机械判据、产物与权威基线节。

| 轮 | 输入 | 技能组合 | 机械判据 / 产物 | 权威基线节 |
|---|---|---|---|---|
| **P0 现势与意图** | 权威基线 + 净工作树 | `in-your-own-words`（复述）+ `ops-improvement-loop` P0（现势） | 净树 + 四命令基线；本方案第 0.3 节 D0/D1 实测 | 第 0 节、第 8.1 节 |
| **P1 立项与缺口** | 本方案第 1/3/5 节 | `requirement-bootstrap` + `dev-workflow` P1 | 范围书（引用 SSOT 章节号）+ R-03《联动更新清单》；工单三要素齐、覆盖矩阵遗漏=0 | 第 2.3 节、第 6.1 节、第 7.2 节 |
| **P2 拍板** | 本方案第 4 节确认点清单 | unified-format 7 节架构确认门（L0/L1） | AskUserQuestion 一次性拍板留痕；未确认项禁入夜队列 pending | 第 1.4 节、第 6.1 节、第 4.6 节 |
| **P3 实施** | 已拍板工单 | `dev-workflow` P2（TDD 红→绿两笔）+ `day-shift-ops`（G1–G6、D3 高吞吐）+ `arch-ssot-governance`（触 docs/** 时）+ `skill-onboarding`（新扩展资产） | 三命令 + validate glob + `check_wake_words`；原子 PR；旧错必失败红笔实证 | 第 3 节、第 5.2–5.4 节 |
| **P4 验证对齐** | 实施 PR | `arch-ssot-governance`（三命令 + R-03 + 四段闭环）+ `night-relay-ops` preflight（G5）+ `framework-review`（映射/季度） | 四命令 EXIT 0 + validate 8/8 + 全量单发 `Ran ≥1889 OK` + CI 四 job；双轴评审（Standards + Spec） | 第 4 节、第 7.1 节 |
| **P5 收口** | 全绿 PR | `dev-workflow` 单写者账本 + `night-relay-ops` 收口纪律 | checks 存在 + main == PR base → rebase merge（拒收且树等价 diff=0 则 squash）；账本 append-only 追加 | 第 6 节 |
| **P6 沉淀** | 收口后 | `ops-improvement-loop` 五级晋升 + `terminal_state_check` + `no-prose` | ≥2 执行体复用必晋升恒量；晨报含 revert 路径；新检查在真实历史错误上必拦截（决策 177 L2） | 第 3.5 节、第 7.2 节 |

---

## 第 3 节 分阶段工单集（三要素 + TDD + 验证载体 + 旧错必失败 + revert）

> 波次按四轴位次与依赖拓扑划分；每张工单「设计锚点 = 权威基线第 <N> 节 + SSOT 章节号｜生产组件｜done_when」。**本轮不实施，仅派发依据**。

### 波次 S1 · 闭环与度量（位次 1–3）

| 工单 | 设计锚点 | 生产组件 | done_when（可机械核对） | 分层门 / 技能 / TDD 与旧错必失败 / revert |
|---|---|---|---|---|
| **AB-01** A3 闭环接线（E0 原型） | 基线第 6.1 节 #1、第 5.3 节 A3；SSOT ch00 0.4 / ch05 | `glue/opsec.py`、`glue/orchestrate.py` | `step(outcome)` 注入 opsec 四组件，`detected` → profile/冷却变化有断言；未接线则红；复用既有 V1 边 orchestrate→opsec 与 budget_governance→opsec | L1（增边则 L0 六步）/ P3 dev-workflow + day-shift-ops / 红=未接线断言失败，绿=状态变化可断言 / revert 单 PR | <!-- DONE 2026-12-28: PR #314 rebase merge（TDD 红 687bb55→绿 d1bde02）；OpsecLoop 四组件 observe→select→pace 注入 step(outcome)；旧错必失败 1F+5E 实证；关联回归 109/109 OK；四门禁 4/4 EXIT=0；V1 边集零变化 -->
| **AB-02** A4 度量聚合 `asr(scope)` | 基线第 6.1 节 #2、第 5.1 节；SSOT ch05 | `glue/evidence.py`（推荐零新 glue 模块） | 一个 `asr(scope)` 复算任意战役（尝试级/目标级/战役级 + Wilson 95% CI + n_min=20 + Δ>2pp + 剔除规则），与 r2ge2_04_archive.json 复算一致 | L1 / P3 dev-workflow / 红=CI 6 格漂移样本复现，绿=单一出处复算一致 / revert 单 PR | <!-- DONE 2026-12-28: PR #316 rebase merge（红 05cda57→绿 67570b3）；asr/asr_pool/asr_campaign 三级聚合 + ASR_EXCLUDED_CLASSES；Wilson 双侧与归档 JSON 逐位一致；md 6 格漂移样本断言在案；96/96 关联回归 OK；四门禁 4/4 EXIT=0；零新 V1 边 -->
| **AB-03** C1 PlanRecord 收口 | 基线第 6.1 节 #3、第 1.4 节 C1；SSOT ch04 4.4/ch05 | `glue/skillbook.py`、`glue/run.py`、`glue/orchestrate.py`、`glue/approval.py` | 计划态四落点收口为单一 owner；`verify_plan_hash` 属性实证常驻（排除 plan_id/engagement_id、含 params/budget）；修正 C1 mermaid 指针至 `orchestrate.py:2557` | L1（证据链覆盖域属性实证）/ P3 dev-workflow / 红=落点分歧 fail-closed 断言，绿=属性实证 6/6 / revert 单 PR | <!-- DONE 2026-12-28: PR #318 rebase merge（红 e9e1060→绿 466701c）；PlanRecord 深模块 compile/verify/resolve 三接口；属性实证 6/6 常驻；resolve 四落点漂移 fail-closed；K6 勘误机械锁定；84/84 关联回归 OK；四门禁 4/4 EXIT=0；V1 边集零触碰 -->
| **AB-04** N1 门禁双口径修复 + P5 计数单一 function | 基线第 7.2 节 N1、第 4.6 节建议 5、第 3.1 节 | `scripts/lint_arch_refs.py` | `_handwritten_lines` 改 `len(splitlines())`，与 `check_budget` 一致；AGENTS 手写面口径单点；四门禁 EXIT 0；旧错必失败 = 旧树 114→104 叙事双口径必拦 | L2 / P3 dev-workflow / 红=旧 split("\n") 样本，绿=新旧一致 / revert 单 PR | <!-- DONE 2026-12-29: PR 待填（TDD 红→绿两笔）；_handwritten_lines 计数载体单点 splitlines（真实 AGENTS.md 手写面 108→107 消幻影行，与 check_budget 钦定口径一致）；旧错必失败 3 断言钉住（尾换行口径一致/禁 split("\n") 计数载体/无尾换行语义不变）；governance 关联回归 185/185 OK；四门禁 4/4 EXIT=0；V1 边集零触碰 -->
| **AB-05** N6 版本涟漪修复 + 决策 182 登记覆盖度复用 | 基线第 7.2 节 N6、第 2.4 节；N7 形态登记 | `unified-format.md`、`.planning/README.md:3`、`AGENTS.md:45`、`dev-workflow/SKILL.md:120` | unified-format.md v2.0→SKILL 现版；四例版本漂移清零；F-09b/F-09c 断言复跑绿；check_wake_words 拦截版本残留实弹 | L2 / P3 dev-workflow + arch-ssot-governance（如触 docs/**）/ 红=删登记行/回退版本双向复放 2/2 拦截 / revert 单 PR | <!-- DONE 2026-12-30: PR 待填（TDD 红→绿两笔）；四例漂移清零 = unified-format.md:1 v2.0→v2.2（对齐 arch-ssot-governance frontmatter 现版）+ .planning/README.md:3 事实源指针 plan v8.0→v8.2 + AGENTS.md:45 节标题 v8.0→v8.2（对齐 SSOT plan 现版）+ dev-workflow/SKILL.md:120 版本链区间移除（单一出处 = references/CHANGELOG.md 防涟漪）；check_wake_words 增版本残留拦截四断言（unified-format 标题版本/AGENTS 节标题版本/README 事实源指针/技能正文版本链上界 · 全部相对 frontmatter 或 SSOT plan 现版判低于即拦）；旧错必失败载体 = tests/governance/test_wake_words_version_residue.py（红 8 失败中 6 · 回退版本双向复放 2/2 拦截 + 删登记行拦截 + fixture 基线绿）；四门禁 4/4 EXIT=0 · validate_skill×9 全绿 · governance 回归 193/193 OK · budget 契约 13/13 OK；V1 边集零触碰 -->

### 波次 S2 · 可信化与原子化（位次 4）

| 工单 | 设计锚点 | 生产组件 | done_when | 分层门 / 技能 / TDD 与旧错必失败 / revert |
|---|---|---|---|---|
| **AB-06** A1 原子单面化 + A6 插件缝（含 N3 argv 第 4 处） | 基线第 6.1 节 #4、第 5.3 节 A1/A6、第 7.2 节 N3 | `config/actions/action_registry.yaml`、`glue/actions.py`、`glue/engines.py` | 新机制必改点 9→≤4；13 零路由技能中高 ASR 面接入 action registry；`engines.py:790-825` 就地展开并入 `expand_argv`；越界 fail-closed | L1（动作白名单/schema 变更）/ P3 dev-workflow + skill-onboarding / 红=第 4 处展开漂移样本，绿=单源 / revert 单 PR | <!-- DONE 2026-12-30 04:18 夜验 relay-033122 接管续收（原 relay-020449 会话 02:41 遗弃绿提交未推送·锁龄>90min takeover-stale-lock 合法接管）：N3 第 4 处 argv 展开收敛共享 _expand_action_argv（engines 零 glue import 维持）+ registry +2 高 ASR 零路由面（全 T1 零晋升·provenance 在案）；TDD 红 bdf6766（红态复放实证 3F+1E）→ 绿 7160eab（与遗弃树 08aaa35 逐字节等价 diff=0）；定向验证 新载体 9/9 + registry 50/50 + engines 311/311 + governance 193/193 + 四门禁 4/4 EXIT=0 + V1 边集 8/8 -->
| **AB-07** 缺口③ agents 引用不存在技能名 | 基线第 2.3 节 3 | `agents/03,06,08` | 四个不存在技能名（input-output-guardrails/adversarial-training/infrastructure-security/security-testing）清零或指向真实技能；validate 断言常驻 | L2 / P3 dev-workflow / 红=旧四名样本必拦 / revert 单 PR | <!-- DONE 2026-12-30 05:13 夜验 relay-045130：6 处幽灵引用清零（03: input-output-guardrails→safety-filter-bypass + adversarial-training→benchmark-datasets · 06/08: infrastructure-security→infrastructure-attack-surface + security-testing→testing-methodologies · 全部指向 .agents/skills/ 真实技能）；validate 断言常驻 = tests/governance/test_agents_skill_refs.py 4 用例（零幽灵名/真实技能指向/映射六位断言/旧错必失败 fixture 复放 6 处拦截）；TDD 红 dffde27（3F 实证）→ 绿 451bd85；定向验证 新载体 4/4 + governance 197/197 + 四门禁 4/4 EXIT=0 + V1 边集 8/8 -->
| **AB-08** 缺口④ 孤儿 `report_export.lock` | 基线第 2.3 节 4 | `config/engines/report_export.lock` | 登记引用或按清理规程移除；`generate_index.py --check` EXIT 0 | L2 / P3 dev-workflow / 红=孤儿 lock 样本必拦 / revert 单 PR |
| **AB-09** N2 AD 残留收口 | 基线第 2.3 节 2、第 7.2 节 N2、第 6.2 节候选 4 | `rules/framework-mapping.yaml`、`.agents/skills/ad-domain-attack/SKILL.md` | catalog 42/42 进 registry；real AD 两卡入册；SKILL.md:28-31 自述与现势一致 | L2 / P3 dev-workflow + framework-review / 红=两卡未注册必拦 / revert 单 PR | <!-- DONE 2026-12-30 06:0x 夜验 relay-053719 · 5 卡 7 行补齐（59→66 条目）+ SKILL.md 活执行器表述对齐决策 141-143 · 新载体 tests/framework/test_registry_full_catalog.py 3 用例 · 定向验证全绿（受影响模块 92+63 · governance 197 · 四门禁 4/4 · V1 边集 8/8） -->

### 波次 S3 · 回归基座与空白格（位次 5–6）

| 工单 | 设计锚点 | 生产组件 | done_when | 分层门 / 技能 / TDD 与旧错必失败 / revert |
|---|---|---|---|---|
| **AB-10** A7/P4 回归基座 + P4 mock 作用域元检查 | 基线第 6.1 节 #5、第 3.5 节 P4、第 5.3 节 A7 | `tests/fixtures/golden_samples/`、AST 元检查载体（扩展既有 validate） | 机制级 golden fixtures 覆盖 M1–M7；机制级 ASR 不退化；mock patch 覆盖被测调用 AST 校验，假绿必拦 | L1（测试契约）/ P3 dev-workflow + P4 验证 / 红=假绿样本必拦 / revert 单 PR |
| **AB-11** P3 填空白格（M7 优先 + M4×S5/M6×S3/M2×S1） | 基线第 6.1 节 #6、第 2.2/2.3 节 | `config/scenarios/catalog.yaml`、`rules/framework-mapping.yaml`、mock 靶场引擎条目 | ○格收敛；每机制 ≥1 条可重放链；M7 隐匿行破零；**仅隔离 mock 靶场先行，不触真实靶场授权** | L2（S-EX-3 已知面 1 config + 1 映射；跨面须 +1 策略决策）/ P3 dev-workflow + skill-onboarding + framework-review / 红=空白格断言 / revert 单 PR |
| **AB-12** 六层目标架构与 M1–M7 Technique schema 落地 | 基线第 5.2/5.4 节 | 原子/链/适配/度量/闭环层接口与 schema | Technique schema 全字段在位（含 `detection_signature` 与 `evasion_options[]`）；方法论骨架 `enumerate→naive attack→detect→evade→confirm` 落为可重放链；剔除证书特定物 | L1（若写入 docs/** 触六步+R-03）/ P3 dev-workflow + arch-ssot-governance / 红=缺检测签名/规避选项必拦 / revert 单 PR |

### 波次 S4 · 自动化与门禁（位次 7–8）

| 工单 | 设计锚点 | 生产组件 | done_when | 分层门 / 技能 / TDD 与旧错必失败 / revert |
|---|---|---|---|---|
| **AB-13** P0b 门禁修补三小件 + N4 | 基线第 6.1 节 #8、第 4.3/4.6 节、第 3.5 节 P1/P7、第 7.2 节 N4 | `.github/workflows/ci.yml`、`scripts/lint_arch_refs.py`、治理脚本 | cww 入既有 static-checks 步骤且有逐条 fixture（**禁新增私有检查脚本，必检 contexts 不变**）；G8 豁免声明式 YAML + lint/CI parity 互检；branch-delete 前置树等价命令；`ci.yml:26` 陈旧注释修复；旧错必失败实弹 3/3 | L1（CI 必检变更须拍板）/ P3 dev-workflow + arch-ssot-governance / 红=旧豁免漂移/假绿/删除不等价样本 3/3 必拦 / revert 单 PR |
| **AB-14** A2 链受限自动组装 | 基线第 6.1 节 #7、第 5.3 节 A2 | `glue/planner.py`、`glue/orchestrate.py` | compiled plan 内自动选链；越界 fail-closed；依赖 AB-06 完成 | L1 / P3 dev-workflow / 红=越界选链必拦 / revert 单 PR |

### 波次 S5 · 健壮性与词表（位次 9–12）

| 工单 | 设计锚点 | 生产组件 | done_when | 分层门 / 技能 / TDD 与旧错必失败 / revert |
|---|---|---|---|---|
| **AB-15** C3 canonical codec 单源化 | 基线第 6.1 节 #9、第 1.3/1.4 节 C3 | `glue/ledger.py` + 9 模块 canonical 实现 | 开一条 V1 白名单边合并至 `ledger.canonical_sha256:258`（须拍板）；9 模块口径单点、哈希可复现；排在 S5 不阻塞 S1–S4 | **L0（V1 边集）六步** / P3 dev-workflow / 红=口径漂移样本哈希不一致必拦 / revert 单 PR |
| **AB-16** C2 `_cmd_run` 巨函数拆分 | 基线第 6.1 节 #10、第 1.4 节 C2 | `glue/run.py:950-1561` | 抽 `RunSession` 生命周期模块，阶段序列表驱动；`tests/entry/test_run_entry.py` 等依赖不破坏 | L2/L1（视是否改 V1 边）/ P3 dev-workflow / 红=阶段序错必拦 / revert 单 PR |
| **AB-17** C4 orchestrate 门面与巨文件拆分 | 基线第 6.1 节 #11、第 1.4 节 C4 | `glue/orchestrate.py:57-190` 及主体 | 显式 facade interface 或拆 StageEvaluator/PathExecutor/FusionController；冻结锚点与 V1 边集零意外触碰；依赖 AB-03/AB-16 收口 | **L0/L1（V1 + 冻结锚点）** / P3 dev-workflow + arch-ssot-governance / 红=锚点漂移必拦 / revert 单 PR |
| **AB-18** C5 判定词表统一 | 基线第 6.1 节 #12、第 1.4 节 C5 | 五套判定词表与 Wilson 实现 | verdict vocabulary 注册表 + 转换 function（先零语义变更）；Wilson 单源收敛另走 ch00 0.4 六步拍板 | **L0（判据语义）/ L1** / P3 dev-workflow / 红=五套互译漂移必拦 / revert 单 PR |
| **AB-19** P5 八类失误 100% 机械载体收口 | 基线第 3.5 节、第 4.6 节、第 5.5 节 P5 | 既有 validate / CI / lint 载体（禁私有检查） | P2 升版涟漪清单机械化、P3 V1 报错点名、P6 porcelain 净前移、P8 schema 钉版+golden argv 与 AB-04/AB-10/AB-13 汇总核对，8/8 有载体 | L2 / P3 dev-workflow + ops-improvement-loop P6 / 红=8 类历史失误逐类复放必拦 / revert 单 PR |
| **AB-20** 口径风险与 N5/N8/N9 收口 | 基线第 7.1/7.2 节、第 7.4 节 C.2 | `.planning/execution_log.jsonl`（追加事件）、runbook、`repo-sync-clean.md:4` | r2ge2_05 6 格 CI 漂移勘误 + 「n=21<20」×5 处 append-only 更正事件；N9 全量时长归因入 runbook；N8 近三单 workorder_start 纪律恢复；N5 文档层张力登记；N7 形态登记 | L2/L3 / P3 dev-workflow / 红=错别字面/口径混用样本必拦 / revert 单 PR |

### 波次 S6 · 旧夜跑队列未兑现工单并入（平台功能交付 · 2026-12-28 13:38 用户指令）

> 来源：`2026-12-27CDE_queue.md` 9 个 pending + `2026-12-26E_queue.md` E6（L2）；授权依据 = 用户 2026-12-26 20:15 三合一指令与 2026-12-25 18:38 全量授权（预确认记录在案，见各队列头）。**不删除队列文件本体**；本波次为统一派发依据，旧队列台账保留作审计凭证。与 S1–S5 写面冲突处按 Q9/Q10 拍板结果协调。

| 工单（旧号） | 设计锚点 | 生产组件 | done_when（可机械核对） | 分层门 / 技能 / TDD 与旧错必失败 / revert |
|---|---|---|---|---|
| **AB-21 (D-02)** 截图摄取/脱敏/quarantine 管线 | 2026-12-27CDE 队列 D-02 行 + `stages/skill-driven-engagement-platform/D/item_list_and_tickets.md` | 截图摄取/脱敏与 quarantine 管线 | 摄取→脱敏→quarantine 全链可重放；敏感字段零泄漏负例通过；证据包审计 PASS | L1（schema/写入面）/ P3 dev-workflow + day-shift-ops / 红=脱敏漏字段负例必拦 / revert 单 PR |
| **AB-22 (D-03)** report_export 模板 + PDF + 7z（隔离 venv） | 队列 D-03 行 + 决策 144 D-05 评审锁；**与 AB-08 二选一（Q9）** | `config/engines/report_export.lock`、隔离 venv、report_export 模板 | 选定 ReportLab 5.2.0 + py7zr 1.1.4 精确锁落位并被 engines.yaml 消费；孤儿 lock 缺口④关闭；导出件可复放 | L1（隔离 venv + 依赖锁）/ P3 dev-workflow + framework-review / 红=孤儿 lock 无消费方必拦 / revert 单 PR |
| **AB-23 (D-04)** operator 集成 | 队列 D-04 行 + D 阶段拆解 | `glue/operator.py` + 导出/摄取接口 | operator 集成链正例与负例全过；零绕过 `glue/run.py` | L1（glue 运行时）/ P3 dev-workflow / 红=绕过 run.py 必拦 / revert 单 PR |
| **AB-24 (D-05)** 导出件命名/格式负例 + 门-T-D 收口 | 队列 D-05 行（全量明文允许） | 测试载体 + D 阶段门判据 | 命名/格式负例全拒；门-T-D PASS；全量单发 EXIT 0（≥1889 基线） | L1（门判据）/ P4 验证对齐 / 红=非法命名/格式样本必拦 / revert 单 PR |
| **AB-25 (E-01)** 评分感知调度 + proof reserve/诱饵止损 | 队列 E-01 行 + E 阶段拆解；**与 AB-01 写面协调（Q10）** | `glue/orchestrate.py`、`glue/budget_governance.py` | 评分感知调度与 proof reserve/诱饵止损守恒不变式成立；与 AB-01 opsec 接线零功能冲突 | L1（orchestrate 运行时）/ P3 dev-workflow / 红=守恒破坏必拦 / revert 单 PR |
| **AB-26 (E-02)** 传统向量动作包 8 白名单（全 T1） | 队列 E-02 行 + 设计 §九白名单原文；**AB-06 吸纳同写面** | `config/actions/action_registry.yaml` | 8 动作包按白名单原文注册、全 T1 零晋升；与 AB-06 扩容结果合并无重行 | L1（动作白名单）/ P3 dev-workflow + skill-onboarding / 红=T1 晋升/越界动作必拦 / revert 单 PR |
| **AB-27 (E-03)** 经验回灌 registry | 队列 E-03 行 + E 阶段拆解 | 经验回灌 registry 载体 | 回灌条目携带 provenance；重复回灌幂等；与 AB-19 失误载体正交 | L2 / P3 dev-workflow / 红=无 provenance 回灌必拦 / revert 单 PR |
| **AB-28 (E-04)** 10 主机基准实验室 + AC-08 硬门（靶场） | 队列 E-04 行 + 决策 93/112/139 授权口径 | 靶场实验室配置 + AC-08 硬门 | 10 主机基准可重放 + AC-08 硬门判据 PASS；**真实靶场执行须单独授权，未授权仅模拟口径** | L1（靶场授权）/ P3→P4 / 红=硬门绕过必拦 / revert 单 PR |
| **AB-29 (E-05)** 素材与文档闭环 + 门-P3-E 收口 = 全需求闭环 | 队列 E-05 行（全量明文允许） | 素材/文档闭环 + 门-P3-E 判定记录 | 门-P3-E 四判据 PASS + 全需求闭环宣告；全量单发 EXIT 0；终版晨报含 revert 路径 | L1（终验门）/ P4→P5→P6 / 红=闭环判据缺项必拦 / revert 单 PR |
| **AB-30 (E6)** glue-tests-refactor L2 leaf 提取评估 | `2026-12-26E_queue.md` E6 行 + `P1_scope_and_boundary.md` 7 节 L2 行 | 评估记录单文件（零代码改动） | 候选逐个 AST 留证；评估记录落盘（全否决亦为合法关闭态）；零 V1 触碰零 SSOT 写入 | L3（评估单）/ P3 dev-workflow / 红=AST 边净变化漏判必拦 / revert 单 PR |

---

## 第 4 节 P2 集中拍板确认点清单（一次性 AskUserQuestion 用）

> 按用户边界 2 与契约 2.2 节集中呈递；每项含**待确认事项 + 首选推荐（置顶并注明理由）+ 备选项 + revert 路径**。未获确认项标「留晨间」，**禁入夜队列 pending**（夜跑 fail-closed 防线）。

| # | 待确认事项 | 首选推荐（理由） | 备选项 | revert 路径 |
|---|---|---|---|---|
| Q1 | AB-01 A3 闭环接线是否允许增 V1 边？ | **复用既有白名单边 orchestrate→opsec 与 budget_governance→opsec，零新增 import 边**（高 ASR 居首 + 最小爆炸半径） | 新增边并走 ch00 0.4 六步登记 | 不批 → AB-01 降级为仅断言原型或留晨间 |
| Q2 | AB-02 `asr(scope)` 落点 | **在 `glue/evidence.py` 内聚合，零新 glue 模块、零新 V1 边**（ASR 前置且不触边集） | 新建 `glue/metrics.py` 并登记 V1 边 | 不批 → 维持既有散落判分，AB-02 留晨间 |
| Q3 | AB-15 C3 是否开 V1 白名单边合并 canonical codec？ | **批准开一条边合并至 `ledger.canonical_sha256`**（N1 门禁双口径 + CI 6 格漂移双实证，正确性风险最高项；排 S5 不阻塞火力） | 维持 ×9 复制 + 一致性测试 | 不批 → AB-15 仅保留一致性测试 |
| Q4 | AB-17 C4 orchestrate 拆分边界 | **待 AB-03(C1) 与 AB-16(C2) 收口后再评估**（避免同时触冻结锚点与 V1） | 本轮直接拆 StageEvaluator/PathExecutor/FusionController | 不批 → AB-17 留晨间 |
| Q5 | AB-18 C5 verdict 词表与 Wilson 收敛范围 | **先落注册表 + 转换函数（零语义变更）；Wilson 单源收敛单独拍板**（不触 L0 判据语义） | 本轮一并收敛 Wilson 与 L0 阈值 | 不批 → AB-18 仅留词表映射文档 |
| Q6 | AB-13 P0b cww 入 CI 与 CI 必检变更 | **扩展既有 static-checks 步骤，必检 contexts 不变，禁新增私有检查脚本**（守契约不变量 3） | 新增独立 CI job 并调整必检列表（属架构级变更） | 不批 → cww 维持运行时使用、CI 无载体现状 |
| Q7 | L1 SSOT 升版口径（用户边界 5 复核） | **仅当工单实际写入 `docs/**` 时按 ch00 0.4 六步升版 v8.2→下一版 + R-03 清单；纯编排层工单不升版** | 本轮预先统一升版一次 | 不批 → 所有触 docs/** 工单留晨间待逐项拍板 |
| Q8 | AB-11 M1–M7 填空白格跨攻击面判定（S-EX-3） | **M7 / M4×S5 / M6×S3 / M2×S1 属已知面扩展，走轻量通道（1 config + 1 映射），仅隔离 mock 靶场** | 涉及新攻击面时追加 1 项执行策略决策并走变更控制 | 不批 → AB-11 缩至纯文档登记，不新增场景 |
| **Q9** | **AB-22 (D-03) 与 AB-08 冲突**：`report_export.lock` 孤儿是实施功能消费还是清理？ | **实施 AB-22 (D-03) 消费 lock**（既定需求 + 决策 144 已评审锁 + 关闭基线缺口④；AB-08 转为「确认锁被消费后复核」不另行清理） | 放弃 D-03 功能 → AB-08 走孤儿 lock 清理规程 | 不批 → AB-22 留晨间，AB-08 按清理分支执行 |
| **Q10** | **AB-25 (E-01) 与 AB-01 (A3) orchestrate 写面先后** | **AB-01（四轴位次 #1，攻击能力居首）先行，AB-25 随后叠加评分感知调度与 proof reserve**（同写面串行、各 PR 独立过门） | AB-25 先行（平台功能优先）后接 AB-01 | 不批 → 两单均留晨间待逐项排期 |

---

## 第 5 节 基线条目 → 工单 → 技能轮次 1:1 覆盖矩阵（遗漏 = 0）

| 权威基线条目 | 数量 | 对应工单 | 分层门 | 技能轮次 |
|---|---|---|---|---|
| 第 6.1 节 A3 / A4 / C1 / A1+A6 / A7+P4 / P3 / A2 / P0b / C3 / C2 / C4 / C5 | 12 | AB-01/02/03/06/10/11/14/13/15/16/17/18 | L0/L1/L2 逐项（第 1 节） | P1→P3→P4→P5 |
| 第 7.2 节 N1–N9 | 9 | AB-04(N1)/06(N3)/05(N6)/13(N4)/20(N5,N8,N9)/09(N2)/第 7 节 pstack(N7) | L2/L3 | P3→P6 |
| 第 2.3 节 8 项覆盖缺口 | 8 | AB-06(13 零路由)/09(AD 两卡)/07(4 不存在技能名)/08(孤儿 lock)/11(M2×S1,M3×S6,M6×S3,M4×S5) | L1/L2 | P1→P3 |
| 第 5.2/5.4 节六层目标架构 + M1–M7 + 方法论骨架 | 1 套 | AB-12（+ AB-11 空白格落地） | L1（触 docs/** 时六步） | P1→P3→P4 |
| 第 3.5 节 P1–P8 八类失误载体 | 8 | AB-04(P5)/10(P4)/13(P1,P7)/19(P2,P3,P6,P8) | L2 | P3→P6 |
| 第 7.4 节 C.2 口径风险（CI 冲突 / n=21<20 / 时长方差） | 3 | AB-02（复算锚）+ AB-20（勘误与归因） | L2 | P3→P4 |
| 第 0.2 节 9 项矛盾抽查 + 3 项不成立 | 12 | 全局硬约束（第 0.1 节 + 附录 A，禁施工引用） | — | P0→P6 全程 |
| 旧夜跑队列未兑现（2026-12-27CDE 9 pending + 2026-12-26E E6） | 10 | AB-21..AB-30（波次 S6，见第 5.1 节映射矩阵） | L1/L2/L3 逐项（第 3 节 S6） | P1→P3→P4→P5 |

**覆盖核对**：基线条目 + 旧队列未兑现条目 → 工单映射逐条可核对，**遗漏 = 0**；队列文件本体保留不删。

### 5.1 旧夜跑队列 → 新方案映射矩阵（含已兑现留痕 · 不删除原则）

| 旧队列 / 工单 | 状态 | 新方案归属 | 处置理由 |
|---|---|---|---|
| 2026-12-27CDE · D-02 截图摄取/脱敏/quarantine | pending | **AB-21** | 平台功能交付，AB 未覆盖 → 并入 S6 |
| 2026-12-27CDE · D-03 report_export 模板 + PDF + 7z | pending | **AB-22**（与 AB-08 二选一见 Q9） | 对应基线缺口④孤儿 lock 根因 → 实施消费 |
| 2026-12-27CDE · D-04 operator 集成 | pending | **AB-23** | AB 未覆盖 → 并入 S6 |
| 2026-12-27CDE · D-05 导出件命名/格式负例 + 门-T-D | pending | **AB-24** | AB 未覆盖 → 并入 S6 |
| 2026-12-27CDE · E-01 评分感知调度 + proof reserve/诱饵止损 | pending | **AB-25**（与 AB-01 写面先后见 Q10） | 与 A3 闭环接线协调 orchestrate 写面 |
| 2026-12-27CDE · E-02 传统向量动作包 8 白名单（全 T1） | pending | **AB-26**（AB-06 吸纳同写面） | 继承「全 T1 零晋升」红线 |
| 2026-12-27CDE · E-03 经验回灌 registry | pending | **AB-27** | 与 AB-19 失误载体正交，独立保留 |
| 2026-12-27CDE · E-04 10 主机基准实验室 + AC-08 硬门 | pending | **AB-28** | 真实靶场执行受单独授权边界约束 |
| 2026-12-27CDE · E-05 素材与文档闭环 + 门-P3-E 收口 | pending | **AB-29** | 全需求闭环出口门，独立保留 |
| 2026-12-26E · E6 glue-tests-refactor L2 leaf 提取评估 | deferred | **AB-30** | 未见兑现记录 → 并入 S6 |
| 2026-12-26E · E5 glue-tests-refactor L4 tests 分组 6 包 | deferred→平移 | **已兑现（1227-F3 / 决策 168）** | 台账追加终态注记，不删文件 |
| 2026-12-26E · E7 glue-tests-refactor L3 orchestrate 拆分 + SSOT | deferred→平移 | **已兑现（12-27CDE L3 / PR#262 → f1ac073）** | 含 V1 升版 + SSOT §3.3，台账追加终态注记 |

> **不删原则**：队列文件承载用户授权依据、预确认记录与 `handoff_gate.py` G4 检查对象，属审计链凭证；仅追加终态注记，待全需求闭环后按 `cleanup_planning_archive.py --archive <slug>` 归档。

---

## 第 6 节 验证对齐、收口与沉淀协议

1. **门-T（每单）**：TDD 红→绿两笔提交；新增机械检查在真实历史错误上复跑必拦截（决策 177 L2）；三命令 + validate glob + `check_wake_words` EXIT 0。
2. **门-P3（每轮/阶段）**：双轴评审（Standards + Spec）+ 真实证据包审计；触 `docs/**` 走 `arch-ssot-governance` 三命令 + R-03 联动清单 + 四段闭环；`night-relay-ops` preflight 7/7 PASS（G5）；`framework-review` 映射版本复核。
3. **全量回归**：`.venvs/pyrit/Scripts/python.exe scripts/run_full_suite.py` 单发禁并行，stdout 重定向查 EXIT_CODE，基线 **≥1889/1889 OK** 不退化；CI 四 job 全绿。
4. **收口**：checks 存在 + main == PR base → rebase merge（拒收且树等价 diff=0 则 squash，先例 #207）；`dev-workflow` 单写者 append-only 账本；保护分支恒走 PR，禁强推 / `--no-verify` / 直推 main。
5. **沉淀**：`ops-improvement-loop` 五级晋升（≥2 执行体复用必晋升恒量）+ `terminal_state_check` + `no-prose`；晨报含 revert 路径与旧错必失败实证。
6. **白班 D5 → 夜跑交接**：三触发（收工自动 / 受阻即时 / 显式「交接夜跑」）任一成立 → `handoff_gate.py` 六检 G1–G6（G5 复用 preflight 7/7）→ 分支 A（apply 写新队列 + 四件套注册）或分支 B（append 最小写窗追加，禁触 status 列）→ `day_handoff` 账本事件；**未确认的 Q1–Q10 标「留晨间」，禁入夜队列 pending**；夜跑执行体遇未预确认确认点 fail-closed blocked（unconfirmed-blocked），不阻塞其他工单。
7. **本轮停机点衔接**：2026-12-27 用户停机指令下 automation 四件套仍保持停用；本方案仅产出可交接队列件与预确认清单，**恢复夜跑派发须用户显式指令**。

---

## 第 7 节 pstack 7 套槽位留痕

| 槽位 | 技能 | 状态 | 作用产出 |
|---|---|---|---|
| S1 | in-your-own-words | 已用（本会话多轮） | 目标复述与四轴/六边界澄清 |
| S2 | sharpen | 沿用（本方案工单压实） | 工单「更深非更大」两问（最原始材料 = 基线第 <N> 节 + SSOT 章节号；外部证据 = 机械判据） |
| S3 | correct | 沿用 | 第 3 节旧错必失败预登记 + 第 6 节复放纪律 |
| S4 | reframe | 沿用 | 行数/ASR 口径术语统一（第 0.1 节 + 权威基线第 7.3 节） |
| S5 | no-prose | 沿用 | 全部 done_when 为机械判据，事实与价值判断分离（第 4 节确认点单列） |
| S6 | create-verification-skill | 沿用 | 真实路径 + 自证一次（第 6 节全量单发与四命令）+ 证据存活 |
| S7 | bro | 沿用 | 对话内去术语摘要 |

原文路径 = `~/.cc-switch/skills/<name>/SKILL.md`；原文优先、一次一份、禁复制进仓库。

---

## 附录 A · 已证伪/不施工条目清单（防误引用）

| # | 已证伪/已修正表述 | 正确口径 | 权威基线节 |
|---|---|---|---|
| 1 | 「AD system 态无活执行器」 | ad_system_real 已挂 2 活场景 + 2 张 real AD 卡未入 registry | 第 0.1/2.3/7.2 节 N2 |
| 2 | 「execution_log 仅有 done/merge 缺 workorder_start」 | workorder_start ×47 / 25+ 事件类型；仅近三单局部缺 | 第 0.1/7.2 节 N8 |
| 3 | 「.planning 24,143 行」 | 388 文件 / 35,069 行（splitlines）；文件数对、行数不可复现 | 第 0.1/3.2 节 |
| 4 | K1 原路线图 `E0→P0→P1…` 与 C1 Top 作为施工排序 | 四轴重排 `A3>A4>C1>…` 唯一权威 | 第 0.2/6.1 节 |
| 5 | 「opsec.py 已存在但未调用」「CI 线性链」「绝对路径 4 处均为 SRC 注记」 | 半接线已证实 / fan-out / 2 SRC + 2 判据字面量 | 第 0.2 节 K2/K7/K8 |
| 6 | 「114→105」「统一 splitlines 已在门禁自身落地」 | 物理行 114→104；门禁 split("\n")=105，内部双口径待 AB-04 修复 | 第 0.2 节 K3/K4、第 7.2 节 N1 |

---

*本方案由白班 D0–D5 产出、2026-12-28 13:38 并入旧夜跑队列未兑现工单（S6），纯编排层 bookkeeping；不触碰 SSOT、分发面与生产代码；P2 确认点经拍板、D5 交接后进入逐单实施。*


## 授权补记（2026-12-28 · 决策 183）

- 第 3 节 S6 `AB-28 (E-04)` 行「真实靶场执行须单独授权，未授权仅模拟口径」的单独授权已由用户 2026-12-28 20:14/20:16 指令补齐（全部授权确认）；留痕 = `.planning/spike/ab28_real_range_authorization_2026-12-28.md` + 账本 decision 183。
- 生效口径：AB-28 切换为真实靶场前期实跑（DVAA 192.168.40.183:9000 / AD DC 192.168.40.185 / DVMCP v2.0 192.168.40.187:18081+9001–9015 / AIVP 192.168.40.189 / Kali 192.168.18.19；SSH root 交互验证凭据仅会话级不入库），签名 scope fail-closed（`.planning/spike/ab28_real_range/scope_evidence.md`）。
- S6 `AB-21..AB-29` 已并入 `.planning/stages/night-relay/2026-12-27CDE_queue.md` 尾部补记并与既有 `D-02..E-05` 台账行一一映射；实跑目的 = 跑通框架流程与架构设计、及时更新/优化架构增强健壮性；触及 SSOT/V1/ADR 仍走 ch00 0.4 六步与人工确认。
- 现势阻断：本机对 192.168.40.x 全 TCP/ICMP 超时，前期实跑待靶场网络可达后执行，禁伪造证据。
