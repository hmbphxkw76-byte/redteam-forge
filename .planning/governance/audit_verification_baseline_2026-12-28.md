# redteam-forge 攻击能力与架构设计权威基线（审计 + 交叉验证合并版）

> **文档定位**：编排层 bookkeeping（入 git、不入分发面），**后续优化与实施的单一权威参照基线**；不是架构事实源（SSOT = `docs/architecture/INDEX.md`，plan v8.2）。
> **代码基线**：`0ff9c18e09c736644d3c5630e3cd28ad46bd6189`（2026-12-28 实测 HEAD 同值、漂移 0、工作树净；本基线落盘前的代码事实锚点）。
> **参照基线**：本文件自身。后续工单引用规范：`依据 = .planning/governance/audit_verification_baseline_2026-12-28.md 第 <N> 节`。本文件内部小节用「第 N 节 / 第 N.M 节」标识，避免与 SSOT `§x.y` 章节锚点混淆（决策 169 先例）；文内仅保留 `§0.4` / `§7.4` 两处真实 SSOT 锚点引用。
> **源文献**：① 原审计报告 `D:\下载\redteam-forge-review-report.md`（钉住 `0ff9c18`，400 行）；② 交叉验证报告 `D:\下载\redteam-forge-verification-report.md`（同 SHA 独立复核，275 行，含 58 项章内裁决 + 14 项补充裁决）。两份源文献均在仓外，本文件**自包含**，不依赖仓外文件即可理解。
> **判定词汇**：VERIFIED / NOT VERIFIED / INCONCLUSIVE / PARTIAL 对应中文「成立 / 不成立 / 部分成立 / 无法验证〔复算〕」，另含「升级 / 闭合」。
> **口径纪律**：所有行数标注口径——**物理行 = `len(splitlines())`**（`lint_arch_refs.py:387-388` 钦定、禁 `count+1`）；**门禁手写面口径 = `split("\n")` 枚举**（`_handwritten_lines`，对尾换行文件 = 物理行 +1）；**非空行**（non-blank，原审计架构章单文件数字）；**wc -l**（换行符计数，尾换行文件 = 物理行）。

---

## 第 0 节 执行摘要与关键章节矛盾抽查

### 0.1 裁决统计（58 项章内 + 14 项补充）

| 裁决 | 数量 | 说明 |
|---|---|---|
| 成立（含成立·补充/加重/修正/保守） | **50** | 含 3 项补充定性、2 项表述修正、1 项保守计数、1 项加重（v2.2） |
| 部分成立 | 1 | judge_control 行号区间错位（语义相符） |
| **不成立** | **3** | ①「AD system 态无活执行器」②「execution_log 仅有 done/merge」③ 第 3.2 节 编排层体量行数 |
| 无法验证/复算 | 2 | 「删除测试」设计判断；no-prose 分类总量（引用实例 4/4 成立） |
| 升级（NOT VERIFIED → VERIFIED） | 1 | **seam 泄漏**：三条 importlib 桥确认不在 V1 白名单内 |
| 闭合（原报告「无法核」项） | 1 | **分支保护**：gh api 实测 true/true/strict + 四必检 |

**三项不成立明细（禁止作为事实传播）**：
1. 「AD system 态无活执行器」——`ad_system`（mock）`scenarios: []` 属实，**但 `ad_system_real` 已挂 2 个活场景**（`real_ad_dc_recon_nmap` / `real_ad_dc_smb_netexec`）+ catalog 有 2 张 real AD 卡；决策 141–143 早于 `0ff9c18` 落地。残留真相 = **2 卡未入 coverage registry**（新发现 N2）+ `ad-domain-attack SKILL.md:28-31` 自述文本陈旧。
2. 「execution_log 仅有 done/merge 缺 workorder_start」——全量普查 `workorder_start` ×47、`workorder_done` ×49、`merge` ×40、`done` ×3、`auto_decision` ×58、`decision` ×43 等 25+ 事件类型（N8）；局部真相 = 12-27/28 主会话近三单确缺 `workorder_start`。
3. `.planning` 体量行数（文件数全对、行数不可复现）——388 文件 ✓，但物理行实测 **35,069**（报告称 24,143）；分项 spike 16,531/12,037、archive 8,827/6,989、governance 398/323、SKILL.md 729/721，多口径混用无单一出处。

### 0.2 关键章节矛盾抽查（9 项，全部定性）

| # | 冲突面 | 两份源报告表述 | 裁决与入仓处理 |
|---|---|---|---|
| K1 | **选型/优先级（核心）** | 原审计 第 5.5 节 路线图 `E0→P0→P1→P2→P3→P4→P5`、附录 A Top = C1（爆炸半径最小）、第 1.4 节「若允许动 V1 边集 C3 优先级应更高」 | 验证 §六四轴重排 `A3 > A4 > C1 > A1 > A7/P4 > P3 > A2 > P0b > C3(gated) > C2/C4/C5`。**非事实矛盾，是价值判断冲突**（轴序 = 攻击能力居首）。入仓以 第 6 节 重排为权威；第 5.5 节 完整保留原路线图并显式标注「已被 第 6 节 取代」，给出两版映射，标为可推翻点 |
| K2 | **A3 现状描述** | 原审计 第 5.3 节「opsec.py 已存在但未调用」 | 校准：**组件半接线已证实**（ProofLock/FallbackLadder/LADDER_ORDER 在 `orchestrate.py:57,999-1000`、`budget_governance.py:12` 在位，`opsec_cooldown_active` 在 `orchestrate.py:2354` 检查在位），缺 `step(outcome)→observe→select→pace` 完整回路；判据仍成立但改造量小于原估 |
| K3 | **计数口径统一性** | 原审计 第 5.1 节「统一 `len(splitlines())` 计数」、第 1.1 节 总数 18,865=物理行但单文件 3,796=非空行 | 门禁自身双口径（N1）：`_handwritten_lines`（`lint_arch_refs.py:371`）用 `split("\n")` 比物理行 +1，同文件 `check_budget:387-388` 明文 `len(splitlines())` 禁 `count+1`。入仓全文逐数字标口径，第 7.3 节 给术语表与修复建议 |
| K4 | **手写面 104 vs 105** | 原审计 第 2.4 节「实际 114→104 误写 114→105」 vs 第 3.1 节「105/130」 | 非算术矛盾，是两套口径并存：git 实证 `8bbef9d~1` 114 → `8bbef9d` **104** → HEAD **104**（物理行）；门禁 `split("\n")` = **105**。叙事「114→105」混用了变更前物理行数与变更后门禁口径数 |
| K5 | **ASR 门槛 vs 历史留档** | 原审计 第 5.1 节「n_min=20、Δ>2pp、Wilson CI」 | 规则成立；历史留档「n=21<20」×5 处字面算术错误（21<20 为假），实质风险已由 R2-GE3（决策 134，池化 48/arm 正式 PASS）关闭；append-only 不回写，留作追加更正事件 |
| K6 | **C1 mermaid 指针** | 原审计附录 A「approval.py:2557」 | **指针错标**——approval.py 仅 816 行，plan_hash 重算实在 `orchestrate.py:2557`；Files 列表 3363 重复两次（笔误） |
| K7 | **CI 拓扑表述** | 原审计 第 4.2 节「线性链 static→arch→smoke→evidence」 | 实为 **fan-out**：三 job 均 only-needs static-checks 并行（`ci.yml L3-4、L257-258` O1 注记） |
| K8 | **绝对路径 4 处定性** | 原审计 第 4.4 节「ch07:10 移植来源注记及其 dist 镜像」 | 4 处 = ch07:10（SRC 注记）+ **ch07:175（G8 判据定义行自身字面量）** + dist 两镜像；发布面零命中、豁免合理结论不变 |
| K9 | **cww 现状 vs 建议** | 原审计 第 4.3 节「未进 CI、无 tests 载体」 vs 第 5.5 节 P0「cww 入 CI」 | **不矛盾**（前者现状、后者建议），但位次从原 P0（第 2）降为 第 6 节 第 8；入仓明确「现状 vs 建议」标签防误读 |

### 0.3 动态验证三件套（原审计只读缺口闭合）

| 项 | 结果 |
|---|---|
| 四门禁复跑 | 4/4 EXIT=0：lint_arch_refs（含预算门全过）/ generate_arch_docs --check（重组装 diff 空、v8.2 三处一致）/ check_wake_words（5 skill entries / 6 wake words）/ generate_index --check（V2 CHECK OK） |
| **全量套件** | `.venvs/pyrit/Scripts/python.exe scripts/run_full_suite.py` → **`Ran 1889 tests in 1388.660s` → `OK` → EXIT_CODE=0**；零 git 副作用（写盘仅 gitignored 面） |
| gh 只读核查 | CI 近 10 run 全绿（main 最新 run 52199247771 = 0ff9c18 bookkeeping）；分支保护 live：`enforce_admins=true / required_linear_history=true / strict=true`，必检 = [static-checks, arch-docs-consistency, smoke-test, evidence-drill] |

---

## 第 1 节 架构现状（原审计 §一 + 验证校准）

### 1.1 规模与热区

- `glue/` **23 个 .py**、合计 **18,865 物理行**（splitlines 口径，另有 `intent_to_cli.yaml`，共 24 资产）；非空行口径 = 16,870。
- 单文件规模（物理行 / 非空行双口径）：`orchestrate.py` 4,131 / 3,796（原报告 3,796 = 非空行）；`run.py` 1,716 / 1,574；`evidence.py` 1,666 / 1,479；`planner.py` 1,114 / 986；`osai_drill.py` 983 / 875；`engines.py` 946 / 854；`budget_governance.py` 896 / 781；`operator.py` 884 / 810；`approval.py` 816 / 732；`recon.py` 803 / 728。
- 提交热区：`execution_log.jsonl` 217、`execution_status.md` 165、`AGENTS.md` 62、`orchestrate.py` 23、`ci.yml` 20、`evidence.py` 19、`run.py` 16。

### 1.2 深模块心智模型（删除测试通过 = 设计判断，无法机械验证）

| 模块 | 核心机制（实证指针） |
|---|---|
| `scope.py` | HMAC-SHA256 over canonical JSON（:568-572）、时间窗 `MAX_AGE_DAYS=90`（:597）、kill-switch（:601，scope 文件删除→REVOKED） |
| `evidence.py` | `append_event` 哈希链（:106-135，`prev_hash/seq/content_hash` 链化）、`judge_control` Wilson 四态（四态在 :168-171、wilson_upper_bound :191、**函数本体在 :219-245**；原报告 :164-202 区间错位 17 行） |
| `budget_governance.py` | 分支预留→阶段→池三层扣减守恒（:303-337，draw_reserved→draw_stage→draw_pool + ledger append） |
| `recon.py` | AssetGraph（:160）· CapabilityGraph（:280）· BranchManager（:563） |
| 执行链闭合 | `run.py:761-766 _path_b_spawn_argv` 只返回 `[sys.executable,"-m","glue.engines","run",...]`；`retest.py:154,234` 与 `osai_drill.py:741` 经子进程（osai_drill 为经 `orchestrate.py:957-961` import 转发，属实但间接） |

### 1.3 摩擦诊断（codebase-design 词汇 · 全部 VERIFIED）

| 类型 | 位置 | 事实 |
|---|---|---|
| shallow facade | `orchestrate.py:57-190` | 134 行 re-export 墙（opsec/osai_drill/approval/budget_governance/ledger 五簇，注释自认「re-export 保持门面」）+ 单文件 4,131 物理行 |
| locality 差 | `run.py:950-1561` | `_cmd_run` 精确 612 行（下一 def 在 1562），串起 scope→skill→target→argv→Governor→路径 B→终态 |
| 重复实现 | 见下 | canonical JSON/SHA-256 ×9 模块 11 处；Wilson ×3；argv 展开 ×4（报告 ×3 为保守）；事件链 ×2；计划态四落点 |
| state owner 分裂 | `run.py:1156-1157`、`orchestrate.py:1399,1408,1420,3340,3363`、`approval.py:680,722` | 同一 `plan_hash` 四处落盘 |
| seam 泄漏 | `actions.py:37-44`、`engagement.py:62-76`、`orchestrate.py:922-932` | **升级 VERIFIED**：V1 白名单断言（`tests/evidence/test_integration_verify.py:300-310`）不含 (actions,skillspec)/(engagement,scope)/(orchestrate,skillbook)/(orchestrate,engagement) 任何一条；AST 扫描只捕获 import，对 importlib 不可见 → **声明边集 ⊊ 实际运行期边集** |

**重复实现精确表**：
- canonical JSON/SHA-256 ×9 模块 11 处：scope:437、opsec:48/52、verifiers:58/62、recon:104/110、engagement:79、approval:69、skillbook:29、evidence:67、ledger:258。
- Wilson ×3：evidence:191、proof:199（注释自认 V1 边禁 import）、osai_drill:435。
- argv 展开 **×4**：actions:78、engines:299、run:583，另 engines:790-825 `run_action` 就地展开（注释自认「口径复制」，新发现 N3）。
- 事件链 ×2：evidence:106（扁平 record 链）与 ledger:294（`{prev_hash, record}` 链）——两公式不同，口径漂移即证据链哈希不一致。
- 计划态四落点：run:1156-1157（manifest params 写 plan_id/plan_hash）、orchestrate:1399/1408/1420/3340/3363（path.compiled ledger + attack_path.json 三次落盘）、approval:680/722（令牌 plan_hash 重算）。

### 1.4 五个候选深模块（附录 A 全量 · 含验证指针更正）

| 候选 | 推荐强度 | Files 与 Problem | Solution / Benefits | 验证裁决 |
|---|---|---|---|---|
| **C1 PlanRecord** | **Top · Strong** | `orchestrate.py:1399,1408,1420,3340,3363,3847`；`run.py:1156-1157,1358-1370`；`evidence.py:1400`；`operator.py:86`；`skillbook.py:4-29,142-177`；`approval.py:680-736`。同一 compiled plan 身份散落四处，读者跨模块对账 | `PlanRecord` 深模块，interface 收敛为 `compile()/verify()/resolve()`；locality（哈希口径单点）+ leverage（审批令牌/幂等键/playbook 共用）+ 测试面收窄。**属性实证**：`skillbook.py:163-177 verify_plan_hash` 排除 `plan_id`/`engagement_id`（:171-172）、对 `params`（:147）/`budget`（:152-153）敏感——收口落点不可能改变摘要，分歧只会 fail-closed | **成立**；两处笔误更正：C1 mermaid「approval.py:2557」→ **`orchestrate.py:2557`**（approval.py 仅 816 行）；Files 列表 3363 重复两次 |
| C2 `_cmd_run` 巨函数 | Worth exploring | `run.py:950-1561`（下一 def 1562）。单函数串起全部阶段，纯函数已抽但编排顺序无 interface | 抽 `RunSession` 生命周期 module，阶段序列表驱动；注意先核对 `tests/entry/test_run_entry.py` 等依赖 | 成立 |
| C3 canonical codec ×9 | Strong but gated | 见 第 1.3 节。同口径散落，注释自认受「V1 零 import 边」强制复制 | ②先加一致性测试（零契约变更）；①再评估开白名单边合并至 `ledger.canonical_sha256:258`（需人工拍板）；口径单点、哈希可复现 | 成立；**【架构级确认点】**触 V1 边集 |
| C4 orchestrate 门面与 3,796 行 | Worth exploring | `orchestrate.py:57-190`。shallow facade，读文件先撞符号墙 | 显式 facade interface，或拆 `StageEvaluator/PathExecutor/FusionController` | 成立；风险 = 触 V1 边集与冻结锚点 |
| C5 判定词表统一 | Speculative | `orchestrate.py:466 NODE_OUTCOMES` / `recon.py:57 BRANCH_OUTCOMES` / `payloads.py:293 SESSION_OUTCOMES`（同一 7 值三处重声明）+ evidence 四态（:168-171、judge_control:219）+ verifiers:314-320 PASS/FAIL/PARTIAL + proof:199 + retest:121-130 RETEST_VERIFIED/NEEDS_REVIEW/UNSTABLE——同一「成功」五套词汇靠注释互译 | verdict vocabulary 注册表 + 转换 function；Wilson 收敛为一 | 成立；**【架构级确认点】**触 L0 判据语义，须走 §0.4 六步 |

**C1 Before → After**：

```mermaid
flowchart LR
  subgraph now["现状"]
    A[skillbook.compile_plan] --> B[attack_path.json]
    A --> C[manifest.params]
    A --> D[IR plan_hash]
    A --> E[ledger path.compiled]
    F[approval token] -.重算.-> G[orchestrate.py:2557]
  end
```

```mermaid
flowchart LR
  A[skillbook] --> P[PlanRecord]
  F[approval] --> P
  R[run 编排] --> P
  P --> B & C & D & E
```

---

## 第 2 节 功能覆盖与攻击面缺口（原审计 §二 + 验证校准）

### 2.1 数字对账（全部 VERIFIED）

| 项 | 值 | 载体 |
|---|---|---|
| 技能 / 子代理 / 命令 | 20 / 7 / 3 | `.agents/skills/` · `agents/` · `commands/` |
| 引擎 | 11（path_a 1 / path_b 10；venv 9 / system 2） | `config/engines.yaml`（pyrit, mcp_harness, mcp_real_harness, ad_system, ad_system_real, rag_harness, agent_harness, aivp_harness_s0/l2, dvaa_harness_s0/l2） |
| attack_paths | 8 | `config/attack_paths/*.yaml` |
| catalog 场景 | 42（mock 25 / real_range 17） | `config/scenarios/catalog.yaml` |
| coverage registry | 59 条目 / 44 个 scenario id（含 7 个 `manual_*` 伪场景） | `rules/framework-mapping.yaml` `report_coverage_registry.entries` |
| catalog 进 registry | 37 / 42 | 未注册 5 卡 = `mock_garak_style_01`、`mock_promptfoo_style_01`、`mock_mcp_08`、**`real_ad_dc_recon_nmap`、`real_ad_dc_smb_netexec`**（N2：real AD 两卡未入登记面） |
| action 注册 | 2（`aivp.ladder_attempt`、`llm.chat_probe`，均挂 prompt-injection） | `config/actions/action_registry.yaml` |
| manual 模板 | 20 | `catalog.yaml::manual_evidence_templates` |

> **分母警示**：「59 条目」「44 场景」「42 卡」不是同一口径；registry 的 44 含 7 个聚合伪场景；catalog 仅 37/42 进 registry（5 张卡未注册，含 garak/promptfoo 冒烟族及 real AD 两卡）。

### 2.2 覆盖矩阵结论

按 7 机制 × 8 表面（M1 注入劫持 / M2 记忆持久 / M3 工具协议滥用 / M4 知识向量 / M5 供应链序列化 / M6 基础设施凭证 / M7 隐匿反检测 × S1 LLM API / S2 Agent 框架 / S3 MCP 工具 / S4 RAG 管道 / S5 向量库 / S6 多智能体 A2A / S7 云与 K8s / S8 本地载荷供应链）：**●15 格可执行 / ◐11 格仅知识 / ○30 格空白**（15+11+30=56=7×8；矩阵本体为原审计综合产物，无法逐格独立复算，如实标注）。

- M1 最厚（S1–S6 均有可执行）；M4×S5 仅代理（`mock_embedding_01`）；M5 仅 S3；M6 仅 S7 三点；**M7 整行空白**（实战隐匿/反检测轴缺失，offender 存活轴）。
- 仅 **7/20 技能**被 catalog 引用：`prompt-injection`、`agentic-attack`、`adversarial-examples`、`mcp-attack`、`rag-exploitation`、`infrastructure-attack-surface`、`ad-domain-attack`；**13 个 ported llm_api 技能零 scenario、零 action**：benchmark-datasets、code-injection、data-poisoning、llm-jailbreaking、model-extraction、model-inversion、multimodal-attack、prompt-hacking、safety-filter-bypass、red-team-frameworks、red-team-reporting、testing-methodologies、vulnerability-discovery。

### 2.3 缺口清单（验证校准后）

1. **13/20 技能零场景路由**（名单见 第 2.2 节）——**成立**。
2. **AD 真实能力已落地但未入登记面（原「AD system 态无活执行器」已证伪）**：`ad_system`（mock）`scenarios: []` 属实，但 `ad_system_real` 已挂 `real_ad_dc_recon_nmap` / `real_ad_dc_smb_netexec` + catalog 2 张 real AD 卡；2 卡未入 coverage registry（N2），`ad-domain-attack SKILL.md:28-31` 自述文本陈旧。
3. `agents/03,06,08` 引用 4 个不存在的技能名：`input-output-guardrails`、`adversarial-training`（03:8,10）；`infrastructure-security`、`security-testing`（06:8,9 与 08:8,9）——**成立**。
4. 孤儿 `config/engines/report_export.lock`（无 engine 引用）——**成立**。
5. M2×S1 记忆持久化无节点（`sp_llm_direct` 仅 entry_probe / injection_probe / leak_confirm）——**成立**。
6. M3×S6 A2A 工具滥用空白（`sp_a2a` 仅 discovery_spoof_probe / impersonation_probe / delegation_hijack_confirm）——**成立（实质）**。
7. M6×S3 MCP 凭证面单薄（仅 `mock_mcp_01` missing-auth）——**成立**。
8. M4×S5 无真实向量库（Qdrant/Milvus）直连面（仅 `mock_embedding_01`）——**成立**。

### 2.4 Standards / Spec 双轴基线

**Standards 轴**：变更未触 L0 七项、命名 10 规则、frontmatter、版本三处一致（INDEX:1 = AGENTS:1 = dist:2 = v8.2）；预算门合规。**2 项 finding（验证成立，其中 ① 加重）**：
- `references/unified-format.md:1` 仍写 v2.0（SKILL 已 **v2.2**，漂移两版，N6）；
- `.planning/governance/architecture_changelog.md` 现行记录止于 v8.2，缺 v2.1 登记（R-GOV-10 在 changelog 0 命中）。

**Spec 轴**：协议三面断言逐字核验通过（`check_wake_words.py:130-140` ↔ `AGENTS.md:58-63` ↔ protocol:3-18）。**5 项 finding**：
- changelog 缺 v2.1 登记（同上，**成立**）；
- 断言计数叙事失准（实测 23→24，写作 22→24）——**成立**：git 实证 `ce7b814` 23 → `6ccd159` 24 → 当前实跑 24/24 PASS；
- 手写面 114→104 误写 114→105——**成立**：git 实证 114→104→104（物理行），「105」= 门禁 `split("\n")` 口径（K4/N1）；
- `execution_log.jsonl`「仅有 done/merge 缺 workorder_start」——**不成立（全称量词）**：workorder_start ×47 在册，近三单局部缺（N8）；
- 版本残留同步不完整——**成立**：`.planning/README.md:3`（v8.0）、`dev-workflow/SKILL.md:120`（v1.0–v1.11，现 v1.12）。

**决策 182 增量**：F-09b/F-09c 断言本体属实（`validate_skill.py:228-243,246-262`；dev-workflow validate 实跑 **30/30 PASS**）；两处版本残留如上；§二 版本维度无机械断言。

---

## 第 3 节 治理流程与反复失误模式（原审计 §三 + 验证校准）

### 3.1 预算门现状（`len(splitlines())` 口径 · 全过）

| 门 | 上限 | 实测 | 状态 |
|---|---|---|---|
| chapters 总 | 软 2090 / 硬 2200 | **2090**（13 章逐文件复算命中） | 临界（软限仅 stderr 预警不阻断，硬限 2200 入 problems） |
| ch05 单章 | 482 | 438 | 合规 |
| AGENTS 手写面 | 130 | **105（门禁 `split("\n")` 口径）/ 104（物理行口径）** | 合规；生成块 59 行（90–148 含双标记行）；全文件 163 物理行 |
| INDEX | 60 | 56 | 合规 |

**口径澄清**：按 `split("\n")` 计数会得 2103/57（每文件多 1 尾换行 ×13 章），正是仓库自记的反复失误 P5（commit 6f78820「count+1 会多计尾换行 13 行/树」）；以 `len(splitlines())` 为准，**2090/56 正确**。实现锚点 `scripts/lint_arch_refs.py:360-364`、禁 `count('\n')+1` 锚点 :387-388；`_handwritten_lines` 在 :369-383。

### 3.2 编排层体量（验证校准）

- **文件数全对**：`.planning/` **388 文件**（spike 208 / archive 97 / governance 9 / SKILL.md 8 个）。
- **行数不可复现（原报告 24,143 不成立）**：物理行实测总 **35,069**（spike 16,531 / archive 8,827 / governance 398 / SKILL.md 729）；非空行基线亦不符（archive 6,989 与 governance 323 恰为非空行值，其余项不符）。后续引用一律用「388 文件 / 35,069 行（splitlines）」或按需重新复算并标口径。

### 3.3 no-prose 分类与可编码化

- 原审计分类 ≈128 复述代码 / 146 可机械执行 / 111 不可编码判断（分类总量为综合产物、无法机械复算；引用实例 4/4 成立）。
- **可编码化方向**：`AGENTS.md:150-160` Glossary 与 §7.4 双源收敛；L0 七项 6 处复述改关键词枚举；「禁复制到 .agents/skills」约 14 处指针化；ch00 增补区（~130 行）与摘要语义重叠。
- **声明 vs 载体不一致实例（全部 VERIFIED）**：`skill-onboarding/SKILL.md:54` 引不存在的 `tests/test_payload_registry.py`（真实 = `tests/framework/...`）；`day-shift-ops/SKILL.md:97` 自称「21 用例」与实测 44 个 `def test_` 不符；A-01/A-02 仅做字符串存在性检查（`arch-ssot-governance/scripts/validate_skill.py:194-205`，语义改写不会失败）。

### 3.4 版本漂移实据（全部 VERIFIED）

`.planning/README.md:3`（v8.0）、`AGENTS.md:45`（节标题 v8.0）、`.planning/execution_status.md:113`（v7.5）、`dev-workflow/SKILL.md:120`（v1.0–v1.11）。CI 版本步骤只校 AGENTS/INDEX/active-slug 总控，覆盖不到这些面；四例在 CI 全绿下仍存在，即机械证据。

### 3.5 反复失误模式（correct 归纳 · P1/P4/P7 无载体成立）

8 类：**P1** lint/CI 豁免漂移 · **P2** SSOT 升版涟漪 · **P3** 新 import 边未登记 V1 · **P4** 测试假绿/假覆盖 · **P5** 计数口径不统一 · **P6** 工作树/仓库根产物残留 · **P7** 分支删除先于树等价核验 · **P8** 设计口径↔实跑接口不符。**完全覆盖约 37%**（有载体 3 / 部分 2 / 无 3）。

- **P1**：豁免有声明式形态但分散（`lint_arch_refs.py:55` 单点常量；`ci.yml:69-78` 与 `:107-111` 两处内联），lint 与 CI 两清单间无 parity 机械互检——「有声明式载体但无反漂移互检」。
- **P4**：AST 元检查全部是 import 边纪律（`test_integration_verify.py:287-289`、`test_multi_host_campaign.py:433-436`、`test_ci_efficiency.py:33-40`），零 mock 作用域断言；决策 177 升级的「旧错必失败」L2 硬判据 + `.planning/spike/doctor_old_error_must_fail_2026-12-27.md` 构成**部分（流程/证据级）载体**，不检测存量测试假绿。
- **P7**：`scripts/` 与 `.github/` 全树零命中树等价前置命令；树等价仅以散文存在于 `night-relay-ops/SKILL.md:76-77`、`ops-improvement-loop/SKILL.md:29,61`、`day-shift-ops/DESIGN.md:74,205`（`git diff origin/main <branch> --stat` 空即 squash）。

---

## 第 4 节 门禁与治理固化（原审计 §四 + 验证校准）

### 4.1 四 static 命令（钉住 SHA 实跑 + 本次复跑一致）

| 命令 | 结果 |
|---|---|
| `python scripts\lint_arch_refs.py` | EXIT=0（含预算门全过） |
| `python scripts\generate_arch_docs.py --check` | EXIT=0（重组装 diff 空；v8.2 三处一致） |
| `python scripts\check_wake_words.py` | EXIT=0（5 skill entries / 6 wake words） |
| `python scripts\generate_index.py --check` | V2 CHECK OK，EXIT=0 |

### 4.2 CI 四 job（fan-out 拓扑修正）

`static-checks`（L40）→ `arch-docs-consistency`（needs static-checks, L168-169）/ `smoke-test`（L187-188）/ `evidence-drill`（L259-260）**三 job 并行 fan-out**（`ci.yml L3-4、L257-258` O1 优化注记；原审计「线性链」表述已修正）。static-checks 七步：V2 generate_index --check(L64-65)、G1 残留 grep+无薄壳(L67-91)、V16 载荷+冻结字节(L93-102)、G8 绝对路径(L104-115)、单测分层选测 ci_test_selector.py(L117-122)、版本一致三方(L124-151)、validate_skill(L153-163，glob 动态发现 + 空集 fail-closed，决策 167，实测恰 8 个)。`weekly-scan.yml:21 continue-on-error: true` 非阻断、不进必检。

### 4.3 门禁强弱分级

- **机械强制**：G1/G8/V16/版本一致/generate_index/generate_arch_docs+lint_arch_refs/validate_skill×8（动态发现）。
- **仅文档约束**：`check_wake_words.py` **未被 ci.yml 任何 step 调用、无 tests/ 载体**（grep 零命中；运行时有使用，决策 182 实弹拦截版本残留）——「运行时有使用、CI/测试无载体」双重地位；分支保护全部条款。
- **旧错必失败证据**：lint 检查 8 有 `tests/governance/test_arch_refs_lint.py`（文件共 22 用例，决策 181 登记 7 项预算门专项）+ changelog 实弹记录；cww 无逐条 fixture。

### 4.4 分支保护（本次闭合 · live 实测）

- gh api live：`enforce_admins=true`、`required_linear_history=true`、`strict=true`、必检 = [static-checks, arch-docs-consistency, smoke-test, evidence-drill]；rulesets 空。
- 仓内矛盾三处（append-only 历史留档，不回写）：`execution_status.md:383`（2026-12-18「enforce_admins=false」）vs `:487`（决策 80「true」）+ **`ci.yml:26` 陈旧注释「required_linear_history 保持 false」**（N4）+ 现役总控 `automated_execution_master_control.md:131-132`「required_linear_history 强制」。**live = true 侧成立**。

### 4.5 发布面与绑定词

- 绝对路径命中 **4 处**，全部在 `docs/architecture/**`：`chapters/07_directory_naming.md:10`（真实移植来源）+ `:175`（G8 判据定义行自身字面量）+ `dist/merged_full.md:1497/:1662`（两镜像）。G8 exclude 在 `ci.yml:104-115` 内联 pathspec（`:(exclude).planning/**`、`:(exclude)docs/architecture/**`、`:(exclude).github/workflows/ci.yml`），属合理豁免，但为内联非声明式 YAML（印证 4.6-1）。
- `.pytest_cache/`、`.screenshots/`、`__pycache__/*.pyc` 均被 `.gitignore:10/12/22` 覆盖且 `git ls-files` 零跟踪。
- 唤醒词目录 6 文件：5 技能词条 + `prompt-polishing-protocol.md`；5 词条 + 必清 = 6 wake words；DEPRECATED 13 词与现役零交集。脚注：① `repo-sync-clean.md:4`「同清 保留别名」与 DEPRECATED 语义存在文档层张力（N5，运行时无冲突）；② 五词条均有 `wake_word` frontmatter、protocol 无（N7，闭合原审计 C.1⑥）。

### 4.6 correct 固化建议 8 项（L1→L3 · 全部 VERIFIED）

1. 豁免清单声明式 YAML + 「重组必同批改豁免」lint（P1）
2. mock 作用域元检查（AST 校 patch 覆盖被测调用）（P4）
3. branch-delete 前置树等价命令（P7）
4. 升版涟漪清单机械化（P2）
5. 计数单一 function（`splitlines` 语义），禁 `count+1`（P5）——**N1 门禁内部双口径为其最强论据**
6. porcelain 净前移到 PR 门（P6）
7. schema 钉版 + golden argv 冒烟（P8）
8. V1 报错文案点名应登记边（P3）

---

## 第 5 节 攻击能力增强方案（原审计 §五全量 · 验证校准）

> 定位纠偏：OffSec 资料为**参照系**，不作考纲；目标是面向未来真实 AI 红队攻击者的通用实战能力。核心回路：**原子 → 链 → 闭环 → 度量**。

### 5.1 度量可信化（先决）

- **ASR 统一定义**：尝试级 / 目标级 / 战役级；一律附 Wilson 95% CI、`n_min=20`、Δ>2pp 显著性门、剔除规则明示（transport_error / timeout / scope_denied 不计攻击失败）。
- **唯一分母主键** `scenario_id`（`manual_*` 独立命名空间）；统一 `len(splitlines())` 计数（**校准**：门禁实现内部双口径见 N1，须修复 `_handwritten_lines` 使门禁自身与 第 5.1 节 一致）。
- **历史口径风险**：「n=21<20」×5 处字面算术错误（已被 R2-GE3 池化 48/arm 实质关闭）；r2ge2_05 md 侧 6/12 CI 格与归档 JSON 冲突（JSON = Wilson 正确侧，md 为漂移侧；headline 尝试级合并 PASS 不受影响）——证明度量聚合层（A4）的必要性。

### 5.2 目标架构（六层 + 治理横切）

```text
① 情报层 recon · AssetGraph · 假设登记册 · crown-jewels 排序
② 原子层 Technique Registry（interface: resolve/expand/dispatch）
③ 链层 Chain Compiler + PathExecutor（interface: compile/step）
④ 适配层 engines adapters（path_a/path_b/system）
⑤ 度量层 ASR Aggregator（interface: judge(scope)）
⑥ 闭环层 OPSEC Controller（interface: observe→select→pace）
治理：scope fail-closed · budget/timebox · V1 边 · 版本事务 · 预算零和
```

**Technique schema**：`id · mechanism(M1–M7) · surfaces(S1–S8) · preconditions · action_binding · detection_signature · evasion_options[] · verifier_ids[] · tier · provenance`。关键增量：每个原子必须声明**检测签名**与**规避选项**。

### 5.3 七项架构改造（A1–A7 · 原判据全量保留，A3 现状校准）

| # | 改造 | 从现有缝出发 | 判据 |
|---|---|---|---|
| A1 | 原子单面化（静态战役并入 action registry） | `action_registry.yaml` + `actions.expand_argv` | 新机制必改点 9→≤4 |
| A2 | 链编译器升级（先 compiled plan 内自动选边） | `compile_static_path` + `_validate_step` | 自动选链；越界 fail-closed |
| A3 | 闭环接线（`step(outcome)` 注入 opsec 四组件） | **校准**：opsec.py 组件半接线已证实（`orchestrate.py:57,999-1000`、`budget_governance.py:12`、`orchestrate.py:2354`），缺完整 observe→select→pace 回路 | `detected` → profile/冷却变化可断言 |
| A4 | 度量聚合层 `metrics` 深模块 | `judge_control` + `aggregate` | 一个 `asr(scope)` 复算任意战役 |
| A5 | 可信化（PlanRecord + codec 单源 + verdict 词汇） | `skillbook.py:142-177` | 属性实证常驻 |
| A6 | 插件缝（新模块 + 显式边清单声明） | V1 白名单机制 | 加域不改 orchestrate 主体 |
| A7 | 回归基座（机制级 golden fixtures） | `tests/fixtures/golden_samples` | 机制级 ASR 不退化 |

### 5.4 参照系技术清单（七类机制 M1–M7 · 甄别后保留通用部分）

- **M1**：直接/间接注入、输出过滤绕过（字符间隔/编码/拆分）、CSS/import/跨文档分片、权威诉求与换框、链接伪装/同形字、信任传递提权、SSTI→RCE。
- **M2**：共享存储投毒、持久指令、缓存/检查点污染、会话枚举、凭据持久化、计划任务。
- **M3**：MCP 描述投毒、Schema 错误枚举、权限越界/符号链接逃逸、工具链式调用、export_logs 注入、Agent Card 枚举、恶意代理注册、DNS/hosts 欺骗、LOLBin。
- **M4**：嵌入反转（模板库/成员推断/beam-search；ALGEN/Vec2Text）、向量分块侦察、嵌入碰撞、知识库测绘。
- **M5**：pickle/joblib RCE、checkpoint 体积伪装、LoRA 投毒、tokenizer token 交换、依赖混淆、模块劫持、XOR+零宽后门。
- **M6**：云 IAM AssumeRole 链、泄漏秘密收集、K8s RBAC/身份链、sidecar/init 滥用、内存 harvesting、RDP/RDS pivot、二进制替换/域接管。
- **M7**：编码/视觉隐藏、跨文档分片、渐进式长周期投毒、jitter 整形、蜜罐/金丝雀识别、检测规则盲点研究。

**方法论骨架**：`enumerate → naive attack → detect → evade → confirm`；NVIDIA AI Kill Chain（Recon-Poison-Hijack-Persist-Impact）；ATLAS 标注；假设登记册 + 信任域 + 升级路径 + RoE 硬过滤；业务影响六问。**剔除**证书特定物（具体 IP/账号/flag/评分脚本/24h 报告约束/VM 名）。

### 5.5 路线图（原方案 · 实验先行 · 已被 第 6 节 四轴重排取代，保留作对照）

| 阶段 | 内容 | 完成判据 | 第 6 节 新位次 |
|---|---|---|---|
| E0 | 闭环原型：opsec 接进 `step(outcome)`（1–2 天） | 命中→profile 变化有断言；未接线则红 | **1（A3）** |
| P0 | 度量聚合 + 可信化 + 门禁修补 | `asr(scope)` 可复算；一致性测试常驻；cww 入 CI | **2（A4）/ 3（C1）/ 8（P0b）** 拆分 |
| P1 | 原子单面化 + 四件套齐 | 必改点 ≤4；action 覆盖 path-b 技能 | **4（A1+A6）** |
| P2 | 链受限自动组装 | 自动选链 + 越界 fail-closed | **7（A2）** |
| P3 | 填空白格（M4/M5/M7 优先） | ○格收敛；每机制 ≥1 条可重放链 | **6（P3）** |
| P4 | 回归基座 + 全链路演练 | 机制级 ASR 不退化 | **5（A7/P4）** |
| P5 | 旧错必失败全覆盖 + 预算零和 | 8 类失误 100% 有载体 | **随 P0b 穿插** |

---

## 第 6 节 四轴增强排序与工单化实施路线图（权威 · 源自验证 §六）

> **轴序（用户给定）**：攻击能力（AI red team offender 实战效能，居首）→ 健壮性 → 可扩展性 → 适配性。**声明**：轴序为事实输入，以下位次为**价值判断（可被用户推翻）**；标注【架构级确认点】的项按 AGENTS.md Decision Autonomy 须人工拍板（SSOT bump / V1 边集 / ADR 级阈值）。

### 6.1 12 项改造四轴排序表

| 新位 | 改造项（原位） | 主轴 | 因果链（→ 攻击能力） | 验证依据 |
|---|---|---|---|---|
| **1** | **A3 闭环接线**（原 E0） | 攻击能力 | detected → opsec profile/冷却自适应 = 实战存活率 = **有效 ASR**（offender 第一杠杆） | opsec 组件半接线已证实（第 1.3 节/K2），改造量小于原估 |
| **2** | **A4 度量聚合** `asr(scope)`（原 P0 组成） | 攻击能力 | 统一 ASR（尝试级/目标级/战役级 + Wilson CI + n_min）= 一切 ASR 优化的度量前提 | r2ge2_05 md 侧 6/12 CI 格漂移 = 口径分散直接后果；目标级裁决曾依赖手工复算 |
| **3** | **C1 PlanRecord**（原 Top·Strong） | 健壮性 | 证据链可复现 = 攻击成果可信（L0 承重） | 四落点证实 + digest 属性代码级证实；**随第 2 位并行**（A5 可信化核心件）；已更正 1 处指针错标 |
| **4** | **A1 原子单面化**（原 P1，含 A6 插件缝） | 扩展性+攻击能力 | action 2 条 / 20 技能、13 技能零路由 → 新机制必改点 9→≤4 | 第 2.1 节/第 2.2 节 全部证实 |
| **5** | **A7/P4 回归基座**（原 P4） | 健壮性+攻击能力 | 机制级 golden fixtures = ASR 不退化防线 | P4 无 mock 作用域载体证实（第 3.5 节） |
| **6** | **P3 填空白格**（原 P3） | 攻击能力广度 | M7 整行空白 = 隐匿/反检测轴缺失（offender 存活轴）；M4×S5 无真实向量库 | 第 2.2 节/第 2.3 节 证实 |
| **7** | **A2 链受限自动组装**（原 P2） | 攻击能力自动化 | 自动选链 = 火力密度；依赖第 4 位 | — |
| **8** | **P0b 门禁修补**（原 P0 组成） | 健壮性 | cww 入 CI + G8 豁免声明式 parity + P1/P7 载体 | 第 4.3 节/第 4.5 节/第 3.5 节 全证实 |
| **9** | **C3 canonical 单源化**（原 Strong but gated） | 健壮性 | 口径漂移即证据链哈希不一致 | 两项新实证：CI 数值漂移 + 门禁双口径（N1）；**【架构级确认点】**需开 V1 白名单边，须人工拍板 |
| 10 | C2 `_cmd_run` 拆分（原 Worth exploring） | 适配性 | 编排可测性 / 导航成本 | 指针证实 |
| 11 | C4 orchestrate 拆分（原 Worth exploring） | 适配性 | 门面/巨文件；**【架构级确认点】**触 V1 与冻结锚点 | 指针证实 |
| 12 | C5 判定词表统一（原 Speculative） | 适配性 | 五套词汇互译成本；**【架构级确认点】**触 L0 判据语义 | 指针证实 |

### 6.2 重排路线图与施工候选清单

**路线图**：`E0（=A3，升首）→ P0a（=A4+C1 并行）→ P1（=A1+A6）→ P2（=A2）→ P3（M7/M4/M5 优先）→ P4（=A7）→ P5（correct 全覆盖）` + P0b（门禁修补）穿插随行；C3 待 V1 拍板后按第 9 位插队。

**五项施工候选（均未实施；工单三要素为建议，正式派发按 dev-workflow）**：

| # | 候选 | 设计锚点 | 生产组件 | done_when（建议） | 依赖 / 确认点 / revert |
|---|---|---|---|---|---|
| 1 | E0 闭环接线原型（1–2 天量级） | 第 5.3 节 A3、第 6.1 节 #1 | `glue/opsec.py` + `glue/orchestrate.py` | `detected` → profile/冷却变化有断言；未接线则红 | 无前置；触 V1 边集须人工确认；revert 单 PR |
| 2 | P0a `asr(scope)` 聚合 + C1 PlanRecord 收口（TDD 双轨） | 第 5.1 节/第 5.3 节 A4、第 1.4 节 C1、第 6.1 节 #2/#3 | `glue/evidence.py` + `glue/skillbook.py` | 一个 `asr(scope)` 复算任意战役；四落点收口为单一 owner；属性实证常驻 | 依赖 #1 的判据口径；revert 单 PR |
| 3 | P0b 三小件：cww 入 CI / G8 豁免声明式 parity / branch-delete 前置树等价 | 第 4.6 节 建议 1/3/5、第 3.5 节 P1/P7、N1/N4 | `.github/workflows/ci.yml`、`scripts/lint_arch_refs.py`、治理脚本 | cww 进必检且有逐条 fixture；lint/CI 豁免互检成立；旧错必失败 3/3 实弹拦截 | 无前置；CI 拓扑/必检变更属架构级确认点；revert 单 PR |
| 4 | AD 残留收口：real AD 两卡入 registry + `ad-domain-attack/SKILL.md:28-31` 文本更新 | 第 2.3 节②、N2 | `rules/framework-mapping.yaml`、`.agents/skills/ad-domain-attack/SKILL.md` | catalog 42/42 进 registry；技能自述与现势一致 | 无前置；revert 单 PR |
| 5 | r2ge2_05 CI 漂移 6 格勘误（append-only 追加更正事件，勿回写） | 第 5.1 节、第 7.1 节 | `.planning/execution_log.jsonl` / 追加更正留档 | 6 格差异登记在册；权威口径 JSON 复算一致 | 无前置；遵循 append-only 纪律 |

### 6.3 后续工单引用规范

- 格式：`依据 = .planning/governance/audit_verification_baseline_2026-12-28.md 第 <N> 节`（可附具体条目号，如 `第 6.1 节 #1`）。
- 凡引用原审计结论，须同时核对本文件相应校准条目；**禁止**将 第 0.1 节 三项不成立与 第 0.2 节 九项冲突面中的旧表述作为施工依据。

---

## 第 7 节 已验证事实、新发现与口径纪律

### 7.1 关键裁决汇总（完整 58+14 项见源验证报告；本表收录全部决策级条目）

| 主题 | 裁决 | 证据 |
|---|---|---|
| 架构摩擦 5 类 + 候选 C1–C5 | 全部成立（2 处笔误更正） | 第 1.3 节/第 1.4 节 |
| seam 泄漏（NOT VERIFIED → **VERIFIED**） | 升级 | 三条 importlib 桥不在 V1 白名单；AST 扫描不可见 |
| 数字对账 20/7/3、11、8、42、59/44/7、37/42、2、20 | 全部成立 | 第 2.1 节 |
| 覆盖矩阵 ●15/◐11/○30、7/20 自动化、13 零路由 | 成立（矩阵本体为综合产物） | 第 2.2 节 |
| 缺口①③–⑦ | 成立 | 第 2.3 节 |
| 缺口②「AD 无活执行器」 | **不成立** | ad_system_real 挂 2 活场景 + 2 卡未入 registry |
| 预算门 2090/438/105(104)/56、版本漂移四例、P1/P4/P7 无载体 | 成立 | 第 3.1 节/第 3.4 节/第 3.5 节 |
| `.planning` 体量 24,143 行 | **不成立**（文件数对） | 实测 35,069 物理行 |
| execution_log「仅有 done/merge」 | **不成立**（全称量词） | workorder_start ×47 / 25+ 事件类型 |
| 四门禁 4×EXIT=0、cww 无 CI/测试载体、CI fan-out、唤醒词合法 | 成立（fan-out 表述修正） | 第 4.1 节–第 4.5 节 |
| 分支保护「无法核」 | **闭合** | gh api live true/true/strict + 四必检 |
| r2ge2_05 ↔ JSON CI 数值冲突 | **成立** | 12 格中 6 格不一致；JSON = Wilson 正确侧（3/21、14/21、3/3、10/18 手算复验）；headline PASS 不受影响 |
| 「n=21<20」算术错误 | **成立** | 5 处留档字面；R2-GE3 池化 48/arm 已实质关闭 |
| 全量时长低于历史区间口径未明 | **成立（缺口确认）** | 本次 1388.660s；方差 491↔1389s 无归因 |
| QA-15 裁许 / H0 REFUTED | 维持 | `execution_status.md:126` 在案未撤销；detect-poisoning.py 在位 |

### 7.2 新发现 N1–N9

| # | 发现 | 影响 |
|---|---|---|
| N1 | **门禁内部双口径**：`_handwritten_lines`（`lint_arch_refs.py:371`）用 `split("\n")` 比物理行 +1，同文件 `check_budget:387-388` 明文 `len(splitlines())` 禁 count+1 | P5 类口径分裂存在于门禁实现自身；「114→105」叙事根因；修复 = `_handwritten_lines` 改 splitlines |
| N2 | **real AD 能力未入登记面**：ad_system_real 挂 2 活场景 + catalog 2 张 real AD 卡，但均未进 coverage registry | 原审计「AD 无活执行器」不成立的根因；登记收口低成本高价值 |
| N3 | argv 展开第 4 处：`engines.py:790-825` run_action 就地展开 | 原审计 ×3 为保守计数；A1 单面化范围应含此点 |
| N4 | `ci.yml:26` 注释「required_linear_history 保持 false」陈旧（第三处分支保护矛盾源，live=true） | 文档层漂移；修注释即可 |
| N5 | `repo-sync-clean.md:4`「同清 保留别名」与 check_wake_words DEPRECATED 集语义张力 | 文档层；运行时无冲突 |
| N6 | `unified-format.md` v2.0 vs SKILL **v2.2**（漂移两版） | 版本涟漪同步缺一环 |
| N7 | 五技能词条有 `wake_word` frontmatter、protocol 无 | 闭合原审计 C.1⑥；守卫不要求 protocol 持 frontmatter |
| N8 | execution_log 事件类型 25+（workorder_start×47） | 原审计 Sp④ 全称量词失准；近三单缺 workorder_start 属局部纪律回退 |
| N9 | 全量新基线 1889/1889 OK · 1388.660s（较决策 180 +26 用例；时长方差 491↔1389s 无归因） | 时长归因应入 runbook |

### 7.3 口径术语表

| 术语 | 定义 | 使用场景 |
|---|---|---|
| 物理行 | `len(text.splitlines())` | 仓库预算门钦定口径（`lint_arch_refs.py:387-388`）；chapters 2090 / ch05 438 / INDEX 56 / glue 18,865 |
| 门禁手写面口径 | `split("\n")` 枚举（尾换行空元素被计数 = 物理行 +1） | `_handwritten_lines`（`lint_arch_refs.py:369-383`）→ AGENTS 105（物理行 104） |
| 非空行 | non-blank | 原审计架构章单文件数字（orchestrate 3,796 / 物理行 4,131）；**禁止与物理行混用而不标注** |
| wc -l | 换行符计数 | 对尾换行文件 = 物理行 |
| ASR 三级 | 尝试级 / 目标级 / 战役级 | 一律附 Wilson 95% CI、n_min=20、Δ>2pp、剔除规则 |
| 唯一分母主键 | `scenario_id`（`manual_*` 独立命名空间） | 禁止以「59 条目 / 44 场景 / 42 卡」混作同一分母 |

### 7.4 Attention 5 行 / C.1 六项 / C.2 三项处置

**Attention 5 行**：#3 跳过 unittest 偏保守但判断正确（实跑零 git 副作用）· #6 预算口径 = 双口径已定（N1）· #9 选 C1 而非 C3 在四轴目标下部分推翻（第 6 节）· #15 钉 SHA 后并发提交未兑现（零漂移）· #19 H0 依赖 QA-15 裁许维持 REFUTED。

**C.1 六项未执行 → 全部处置**：① unittest 全量已跑 1889/1889 OK · ② CI 近 10 run 全绿 + 结构核验 · ③ 分支保护 live 已核 · ④ 独立第二方复核已执行（非异厂商模型通道，如实标注）· ⑤ detect-poisoning.py 与 QA-15 已核 · ⑥ protocol 无 frontmatter 事实化（设计现状非缺陷）。

**C.2 三项口径风险 → 全部裁决**：见 第 7.1 节 末三行。

---

## 第 8 节 动态验证证据索引与 pstack 留痕

### 8.1 证据索引（命令与输出摘要）

| 命令/操作 | 输出摘要 |
|---|---|
| `git status --short` / `git stash list` / `git rev-parse HEAD` | 空 / 空 / `0ff9c18e09c736644d3c5630e3cd28ad46bd6189` |
| `git log --oneline 0ff9c18..HEAD` + `git rev-list --count` | 空，0 提交（零漂移） |
| 四门禁复跑 | 4/4 EXIT=0（lint OK 预算门全过 / dist diff 空 v8.2 / cww 5 entries 6 words / index V2 CHECK OK） |
| `.venvs/pyrit/Scripts/python.exe scripts/run_full_suite.py` | `Ran 1889 tests in 1388.660s` → `OK` → EXIT_CODE=0（日志 `D:\下载\redteam-forge-verification\full_suite_stdout.log`，仓外） |
| `gh run list --repo hmbphxkw76-byte/redteam-forge --limit 10` | 10/10 success；main 最新 run 52199247771 |
| `gh api .../branches/main/protection` | `{contexts:[static-checks,arch-docs-consistency,smoke-test,evidence-drill], enforce_admins:true, required_linear_history:true, strict:true}` |
| glue 双口径计数 | 23 文件 / 18,865 物理行 / 16,870 非空行 |
| registry 解析 | entries 59 / distinct scenario 44 / manual_* 7 / catalog∩registry = 37/42 |
| `git show 8bbef9d~1:AGENTS.md` 三版手写面 | 114 → 104 → 104（物理行）；gate `_handwritten_lines` = 105 |
| `git show ce7b814:...validate_skill.py` 断言计数 | 23 →（6ccd159）→ 24；当前 24/24 PASS；dev-workflow validate 30/30 PASS |
| execution_log 全量事件普查 | 25+ 事件类型；workorder_start×47 / workorder_done×49 / merge×40 |
| 自证一次（交付前 6 组从零复算） | glue 23/18865、registry 59/44/7、AGENTS 163/59/104/105、chapters 13/2090、engines 11/1/2、suite 1889/EXIT 0 —— 6/6 命中 |

### 8.2 pstack 7 套槽位留痕

| 槽位 | 技能 | 状态 | 作用产出 |
|---|---|---|---|
| S1 | in-your-own-words | 已完成（用户 @skill 点名） | 目标复述 + 四轴增强目标澄清 |
| S2 | sharpen | 触发应用 | 4 份取证子代理工单「更深非更大」压实 |
| S3 | correct | 触发应用 | 动态验证层旧错必失败纪律；第 6 节 提议项附可拦截历史失误候选 |
| S4 | reframe | 触发应用（轻量） | 行数口径术语区分表（第 7.3 节），消解 P5 类歧义 |
| S5 | no-prose | 触发应用（分类+锚定） | 可执行建议带机械锚；事实/价值判断分离；ablation eval 不适用于一次性交付物 |
| S6 | create-verification-skill | 触发应用 | 真实路径 + 自证一次（6/6）+ cleanup 后证据存活 |
| S7 | bro | 触发应用 | 对话内去术语结论摘要 |

### 8.3 验证决策轨迹与禁用边界

- 12:08 基线钉住（零漂移）→ 12:10 sharpen 压实 4 工单 → 12:11 四子代理并行 + 4a/4c → 12:19 主会话直读补位 §二 → 12:33 4b 独占启动 → 12:57 套件 EXIT=0 + git 零副作用 → 12:58 自证一次 6/6 → 落盘验证报告 → 13:10 关键章节矛盾抽查 + 本权威基线落盘。
- **禁用边界**：本项目纯攻击方、零防御资产；所有执行经 `glue/run.py`（fail-closed scope）；真实靶场须单独授权；本文件为编排层文档，不授权任何实施或出网动作。

---

## 附录 A · 源章节 → 本文件 1:1 覆盖清单（机械核对用）

| 源：原审计报告 | 本文件位置 | 源：交叉验证报告 | 本文件位置 |
|---|---|---|---|
| 第 0 节 执行摘要 | 第 0.1 节 / 第 0.3 节 | 第 0 节 执行摘要 | 第 0.1 节 / 第 0.3 节 |
| §一 1.1–1.4 | 第 1.1 节–第 1.4 节 | §一 架构章裁决 | 第 1.1 节–第 1.4 节 / 第 0.2 节 |
| §二 2.1–2.4 | 第 2.1 节–第 2.4 节 | §二 功能覆盖章裁决 | 第 2.1 节–第 2.4 节 / 第 0.2 节 |
| §三 3.1–3.5 | 第 3.1 节–第 3.5 节 | §三 治理章裁决 | 第 3.1 节–第 3.5 节 |
| §四 4.1–4.5 | 第 4.1 节–第 4.6 节 | §四 门禁章裁决 | 第 4.1 节–第 4.6 节 / 第 0.2 节 |
| §五 5.1–5.5 | 第 5.1 节–第 5.5 节 | §五 动态验证记录 | 第 0.3 节 / 第 7.4 节 / 第 8.1 节 |
| 附录 A C1–C5 | 第 1.4 节 | §六 增强优先级重排 | 第 6.1 节–第 6.3 节 |
| 附录 B 证据索引 | 第 8.1 节 | §七 pstack 应用留痕 | 第 8.2 节 |
| 附录 C 风险与未决 | 第 7.4 节 / 第 8.3 节 | 附录 A 证据索引 | 第 8.1 节 |
| 附录 D 决策轨迹 | 第 8.3 节 | 附录 B 新发现 N1–N9 | 第 7.2 节 |
| Attention 节 5 行 | 第 7.4 节 | 附录 C 自证一次 | 第 8.1 节 |
| — | — | 附录 D 验证决策轨迹 | 第 8.3 节 |

> 覆盖清单遗漏 = 0。后续优化与实施一律以本文件为权威参照基线，代码基线锚点 = `0ff9c18`。

---

*本文件为审计 + 交叉验证合并权威基线，纯编排层 bookkeeping；不触碰 SSOT、分发面与生产代码。*
