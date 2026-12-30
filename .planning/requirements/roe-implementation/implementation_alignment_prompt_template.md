# 实施对齐与验证提示词模板（roe-implementation · 配套设计 ROE v1.3）

> 版本：v1.0｜日期：2026-12-30｜配套权威：`.planning/governance/roe-design-v0.1.md`（ROE v1.3 评审定稿，下称"设计"——规格唯一出处，语义逐字保真）；上游基线：`docs/architecture/INDEX.md`（SSOT v8.2，下称"SSOT"）。
> **地位声明**：本模板是设计的实施配套工具（需求级流程文件 · bookkeeping 层），不是第二事实源。一切规格只引用设计章节号；矩阵中的"摘要"仅为定位提示，冲突时以设计原文为准。
> **使用总则**：五个提示词块均可整块拷贝到新会话直接使用，仅需填入 ⟨…⟩ 填空字段；流程编排经 `.planning/skills/dev-workflow` 驱动；发现设计问题一律走 P4（SSOT §0.4 变更控制），任何位置不允许就地私改设计。
> **红线总纲（全程有效）**：唯一执行入口 `glue/run.py`、禁直连引擎（SSOT §4.3）；新增编排模块一律 `glue/` 落位；命名 10 硬规则（SSOT §7.3）；单一出处纪律（SSOT §0.2）；已拍板项（scope schema 变更 2026-12-30）不重复询问，超出已批范围的新架构级变更必须 AskUserQuestion 拍板留痕；禁 --purge --apply；凭据不入库不入证据（T1 auth 段仅 env_ref 变量名）。

## 一、使用说明（何时用哪块）

| 阶段 | 块 | 用途 |
|---|---|---|
| 逐工单实施前 | P1 | 正向对齐：设计章节号 → 工单三要素核对 |
| 逐工单实施 | P2 | 规格驱动实施 + TDD + 落账 |
| 阶段/单收尾 | P3 | 反向对齐验收：实施 → 设计 §8 验收列逐条回勾 |
| 方案偏差时 | P4 | 变更控制：偏差冻结 → 影响面 → 用户拍板 → 升版 |
| 全需求收口 | P5 | 终验：验收列全量审计 |

## 二、提示词块（整块拷贝使用）

### P1 阶段启动（正向对齐）

```text
【P1 阶段启动 · roe-implementation · ⟨阶段⟩】
输入：.planning/governance/roe-design-v0.1.md（设计 v1.3）+ .planning/requirements/roe-implementation/（本模板 + 总控 + item_list_and_tickets.md）。
任务：
1. 读设计 §8 阶段行 + item_list_and_tickets.md 对应段，逐条核对三要素（设计章节号｜生产组件｜done_when）。
2. 歧义清零或逐条记录决策依据（引用设计章节号；语义逐字保真，禁弱化）。
3. 产出条目清单至 .planning/stages/roe-implementation/<stage>/item_list_and_tickets.md。
4. 门-P1/门-T 判据核对（总控 §二）：验收列逐字承载 / 三要素齐 / 命名 10 硬规则 / 已拍板项不重复询问。
红线：不建方案外文件；新增编排模块一律 glue/；SSOT 零写入（写入面走 P4 用户确认）；禁未立项先动 glue/。
```

### P2 阶段实施（规格驱动）

```text
【P2 实施 · roe-implementation · ⟨工单号⟩】
输入：设计 ⟨章节号⟩ + 工单三要素 + 总控门-T 判据。
任务：
1. 按设计原文实施；新增编排模块落 glue/；命名过 10 硬规则（SSOT §7.3）；fail-closed 全链。
2. TDD：关联测试先行（.venvs/pyrit/Scripts/python.exe）；契约/schema 负例先行（fail-closed 负例拒收）；红→绿两笔提交。
3. 闸门：三闸（lint_arch_refs + generate_arch_docs --check + generate_index --check）+ validate_skill 全绿 + 禁绕行断言（零绕过 run.py 命令）。
4. 落账：execution_log.jsonl 追加 workorder_start/done；进度真源回写（单写者：fetch 后落笔）。
5. 会话收尾：摘要写回 .planning/execution_status.md 本需求段（总控 §五）。
红线：全量单测按门-P3 口径单发禁并行；直跑 discover 须 env 摘除 CODEBUDDY_SAFE_DELETE_BULK_STATE_DIR 与 CODEBUDDY_TOOL_CALL_ID；凭据不入库不入证据。
```

### P3 阶段验收（反向对齐 · 单阶段）

```text
【P3 验收 · roe-implementation · ⟨阶段⟩】
任务：
1. 反向对齐：实施产物逐条回勾设计 §8 ⟨阶段行验收列⟩，零遗漏零弱化。
2. 双轴评审（Standards 轴 = SSOT 章节；Spec 轴 = 设计章节号）记录完成。
3. 全量套件单发 EXIT 0 零回归（.venvs/pyrit/Scripts/python.exe scripts/run_full_suite.py）+ CI 四 job 绿 + SSOT 版本三处一致。
4. 门记录落 .planning/stages/roe-implementation/<stage>/；完成声明三件套（判据逐条勾稽 / 未测与风险清单〔为空显式写「无」+理由〕/ 独立复核）。
```

### P4 方案偏差处理（变更控制 · 随时可插入）

```text
【P4 变更控制 · roe-implementation · ⟨偏差点⟩】
任务：
1. 冻结偏差点（只记录不修码）；SSOT §0.4 影响面 grep。
2. AskUserQuestion 拍板留痕（超出已批范围的新架构级变更禁自行放行）。
3. 确认后：设计升版 + SSOT §0.4 变更控制（如涉）+ 本文/总控/工单队列引用同步。
红线：未确认前对应工单挂起，其余继续；禁止就地私改设计/SSOT。
```

### P5 全覆盖终验（设计 → 实施全量审计 · 需求收口执行一次）

```text
【P5 终验 · roe-implementation】
判据（三者同时满足才可宣布，宣布保留人工确认停机点）：
1. 设计 §8 P0–P3 验收列逐条用例全绿并回填证据（门-P3-P0/P1/P2/P3 判定记录齐）。
2. roe-authoring validate 断言通过 + 三件登记核对 + 6 个 local.yaml 迁移逐字节等价零差异。
3. 全量测试零回归（单发 EXIT 0）+ CI 四 job 全绿 + SSOT 版本三处一致。
产出：《实施复盘》+ 全量审计记录 + 带证据收尾报告（提交号 / 门结论 / 覆盖率 / 遗留清单）；列未决项即不得宣布完成。
```

## 三、《方案-实施覆盖矩阵》（设计 §8 全条目 · 2026-12-30 全量回填 done · 设计版本 v1.3）

> 回填纪律：每行含实施工件路径｜验证证据｜状态；状态 ∈ {pending, in_progress, done, N/A（注记决策号）}；每条映射记录所用设计版本号（v1.3）。

### 3.1 P0 文档层+技能层（设计 §8 P0 行 · 3 工单）

| ID | 设计锚 | 摘要 | 实施工件 | 证据 | 状态 |
|---|---|---|---|---|---|
| ROE-P0-01 | 设计 §2/§3/§4 | ROE-M 总纲 + ROE-I 模板（T1–T7 空表）定稿 | .planning/governance/roe-master.md v1.0 + roe-instance-template.md v1.0 | PR #373 merge 0110540 · 门-P1 PASS 4/4 | done |
| ROE-P0-02 | 设计 §7 Phase A/B/C | 缺口检测/完整性机检脚本 + P0 验收测试 | .planning/skills/roe-authoring/scripts/roe_check.py + tests/test_roe_authoring.py 24 用例 | PR #374 merge 5360de4 · 24/24 绿 | done |
| ROE-P0-03 | 设计 §7/§7.3 | roe-authoring 技能（四相规范 + validate + 三件登记） | .planning/skills/roe-authoring/（SKILL.md v1.0 + validate_skill.py）+ 三件登记 | PR #374 merge 5360de4 · F-09b/F-09c 绿 | done |

### 3.2 P1 scope/run.py 集成（设计 §8 P1 行 · 3 工单）

| ID | 设计锚 | 摘要 | 实施工件 | 证据 | 状态 |
|---|---|---|---|---|---|
| ROE-P1-01 | 设计 §2.1/§4 T7/§6 | 派生器（逐字段断言）+ roe_digest 签名体扩展 | glue/roe.py + glue/scope.py roe 段 + tests/test_roe_derivation.py 24 用例 | PR #376 merge 316c275 · V1 边 roe→scope | done |
| ROE-P1-02 | 设计 §2.2 | local.yaml 值段渲染器 + 注入闸 + 迁移零差异 | glue/roe.py 渲染器/注入闸 + run.py ③''' 挂点 + 真实 6 local.yaml 迁移 6/6 零差异（spike/roe_p1_02_migration_report.json）+ 基线 roe.yaml 入仓 | PR #377 merge 58bcd50 | done |
| ROE-P1-03 | 设计 §5 G0/G1/§5.3 | G0/G1 集成 + 预飞 + 续跑不重确认 + 确认留痕 | run.py ①'' G1 verify_roe_binding + preflight_probe + confirmation_record + tests/test_roe_run_gates.py 17 用例 | PR #378 merge ef1a25c | done |

### 3.3 P2 G2/G3/G4 实施（设计 §8 P2 行 · 3 工单）

| ID | 设计锚 | 摘要 | 实施工件 | 证据 | 状态 |
|---|---|---|---|---|---|
| ROE-P2-01 | 设计 §5 G2/§1.3 | 行动前分类器（仅查禁止侧） | glue/roe.py classify_action + tests/test_roe_gates_p2.py 16 用例（10 良性 0 误报基线） | PR #380 merge 7054019 | done |
| ROE-P2-02 | 设计 §5.1 | 处置流（S1/S2/S3 分级 + 超时收敛 + 延迟决策队列） | glue/roe.py resolve_disposition + 触碰台账/延迟队列 + run.py ④' 挂点 + tests/test_roe_g4_disposition.py | PR #381 merge 678b06b | done |
| ROE-P2-03 | 设计 §5 G3 | 周期重签与红线重注入（规范渲染器） | glue/roe.py render_redline_summary/g3_periodic_check + run.py 非技能 G3 + skill 节点级闸 + tests/test_roe_g3_reinjection.py 9 用例 | PR #382 merge e77ff4a | done |

### 3.4 P3 G4/G5 审计回路（设计 §8 P3 行 · 2 工单）

| ID | 设计锚 | 摘要 | 实施工件 | 证据 | 状态 |
|---|---|---|---|---|---|
| ROE-P3-01 | 设计 §5 G4/G5/§6 | 违规事件 schema + 门接入 + 隔离 | glue/roe.py violation schema/对账 + run.py 落账/隔离子进程 + S1 端到端全链路用例 | PR #384 merge 02f7404 | done |
| ROE-P3-02 | 设计 §5.3/§10.2 A5 | D-04 结项核查脚本 + ASR 度量（O-12 尝试级） | glue/roe.py closeout_d04_check/closeout_asr_metric/closeout_report + tests/test_roe_closeout.py 17 用例 | PR #384 merge 02f7404 | done |

## 四、技能映射表（调用方式与真实路由一致）

| 工步 | 技能 | 对应 |
|---|---|---|
| P1 歧义清零 | dev-workflow §3.1 定位 + 设计逐条核对 | 条目核对 |
| P2 技能落位（P0-03） | skill-onboarding | S-EX-3 分级 + 三件登记 |
| P2 测试 | tdd 纪律（红→绿两笔） | tests/ 载体先行 |
| P3 评审 | code-review（双轴 · 外部槽位原文点名） | Standards + Spec |
| P4 改判 | domain-modeling（含 ADR-FORMAT · 外部槽位） | 变更控制草案 |
| 故障排查 | diagnosing-bugs | P2 按需 |
| 会话收尾 | handoff 纪律 | 摘要回写 |

## 五、配套关系与升版联动（SSOT §0.4 协议摘引）

- 三配套（本模板 / 总控 / 工单队列）随设计升版同事务联动：版本引用互相同步；SSOT 活引用同步走 §0.4（INDEX 版本行 + AGENTS.md 头部 + dist 重组装）。
- 每条映射记录所用设计版本号（现势 v1.3）；季度复核按 `.planning/skills/framework-review` 执行（设计 §6 门体系挂接）。

## 记录

- 2026-12-30 v1.0：requirement-bootstrap 立项同批落盘；以需求先例（skill-driven-engagement-platform 模板 v1.0）为格式基准；矩阵预填 11 工单（设计 §8 P0–P3 验收列）；五块提示词 + 技能映射 + 联动协议全装。
