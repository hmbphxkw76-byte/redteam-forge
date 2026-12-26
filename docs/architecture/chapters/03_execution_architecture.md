---
section: "3"
status: 已实施
source: 定稿方案v6.8 §3
supplement: LLM优化v0.10.0 §3
supplement_status: 已实施
---

## 3. 执行架构

### 3.1 分层总览

```
任意 Agent（20+ 原生读 AGENTS.md；不设厂商薄壳）
      │
L1 内容层（唯一真源）：AGENTS.md ＋ .agents/skills/（20 SKILL.md）＋ agents/(7) ＋ commands/(3)
      │  意图（目标/攻击类型/参数）
      ▼
glue 层（最小自研，§3.3）：run.py 唯一入口（scope 校验→载荷解析→预算注入→调度，§3.6/D13）
      │                        intent_to_cli.yaml：意图→引擎 CLI 声明式映射
      ▼
路径 A（默认）：PyRIT 单一入口（repo 内 .venvs/pyrit，pyrit==1.2.1，ADR-004）
  场景族 garak.* / promptfoo.* / adaptive / airt / technique + scoring + memory + output
      │
      ▼
证据层（自研，ADR-001 v3）：glue/evidence.py（PyRIT→RT-xx 适配 + eventlog + Wilson 四态
        + 基线回归 + 哈希链 + OSCAL 子集导出，六合一）
        ＋ glue/retest.py（k/n 复验）
      │
      ▼
交付：考试（Wilson）/ CTF（复验）/ 合规（OSCAL + 五框架覆盖表，含 NIST AI RMF）

路径 B（按需；AD 面 system 态已决，D7/D12）：glue/engines.py（venv 生命周期＋子进程＋文件交换）→ .venvs/<id>/ → exchange/<run_id>/；system/docker 态差异仅在执行器环境供给（ADR-005）
```

跨 agent 能力由"任意 agent 都能读 AGENTS.md + 执行 shell 命令"支撑；PyRIT/glue 均为厂商中立 Python，两条路径共享内容层与证据层，仅执行层分叉。

### 3.2 攻击面执行策略矩阵（D6 拍板 + ADR-005/D12 修订，P0 修复的唯一出处）

| surface_type      | 执行策略                                                                                                                                                                                                                                                                                               | 目标契约                                                            | 证据路径                                                                              |
| ----------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------- | --------------------------------------------------------------------------------- |
| `llm_api`         | 路径 A：PyRIT Target（OpenAI 兼容端点 / HTTP）                                                                                                                                                                                                                                                              | `config/targets/llm_api.schema.yaml`                            | PyRIT 场景输出 → glue/evidence.py 按 spike 规格适配（garak/promptfoo 原生解析器延后，ADR-001 v3 边界） |
| `mcp_server`      | 阶段 D 前 spike（≤1 天）：验证 PyRIT 是否提供 MCP client 类 Target；**有** → 路径 A 扩展 target 配置；**无** → 路径 B 注册最小 MCP 客户端 harness（走 engines.yaml 条目 + license/maturity 评审，触发阶段 E）                                                                                                                                   | `targets/mcp_server.schema.yaml`（spike 后补）                      | 同上                                                                                |
| `agent_framework` | 路径 A 多轮自适应（crescendo/TAP/PAIR——PyRIT 独占能力恰匹配 agent 劫持）+ HTTP/自定义 Target 封装 agent 端点                                                                                                                                                                                                                | 复用 `llm_api.schema.yaml`                                        | glue/evidence.py（多轮会话全量入证据）                                                       |
| `network_infra`   | 按 skill 拆分（D6 + ADR-005/D12）：`infrastructure-attack-surface` → 一期 **manual**（SKILL.md 声明 `execution: manual`，知识+流程引导，无自动执行器，报告标注"人工执行、证据人工附证"，ATT\&CK 映射保留）；`ad-domain-attack` → **路径 B system 态引擎**（Kali 工具：netexec/impacket/nmap 等，runtime: system；执行机非 Kali 时 SKILL.md 降级 manual 流程引导）【v5.1 改判】 | manual 项无自动目标契约；system 态项走 `engines.yaml` 条目注册（runtime: system） | manual 项人工附证（不产 Wilson 自动判定）；system 态项统一经 run.py + 证据链（ADR-005 ④）                 |

配套：SKILL.md frontmatter 增 `surface_type` 字段；AGENTS.md 资产索引标注每 skill 的执行策略；engines.yaml schema 增 `surface_type`、`target_schema` 与 `runtime`（§3.4，ADR-005）。

> ⚠️ v5.1 差异（C2）：`ad-domain-attack` 执行策略由 manual（v5.0 §3.2/§7.1）改判为**路径 B system 态引擎**（ADR-005/D12），执行机非 Kali 时降级 manual 流程引导；`network_infra` 面随之按 skill 拆分。联动同步：§1(2)、§2.2 D6、§3.1、§6.2、§9 阶段 D/E、§10（新增 Kali 依赖风险行）、§11.3 S-AR-1。


### 3.3 glue 层最小自研清单（唯一出处；路径 A 6 文件 + 路径 B 专用 1 文件）

| 文件 | 职责 | 为何不可再减 |
|---|---|---|
| `glue/intent_to_cli.yaml` | skill 参数 → 引擎 CLI 声明式映射 | PyRIT 无意图翻译层（v3.1 实测检索为空）；作为 PyRIT 语法**唯一感知点**（上游 breaking change 只改此处）；声明式非代码，合并入 .py 反增维护面 |
| `glue/run.py` | 唯一执行入口 + 最小 Governor（§4.2） | PyRIT 无授权门与预算执行；签名 scope 的预算字段若无人执行即装饰品；"签发"与"强制"分离，审计边界清晰 |
| `glue/scope.py` | HMAC 签名 scope 签发/校验/轮换（fail-closed，§4.1） | PyRIT 无 scope 概念；redwitness 实现完整但 AGPL-3.0 不可嵌入（仅借鉴设计）；约 200 行，独立便于 V11 四态测试 |
| `glue/retest.py` | k/n 新会话复验判定（Verified/Unstable/Needs review） | PyRIT memory 持久化对话但无复验判定逻辑；redwitness AGPL 同上；"发现非偶发"的唯一自动化手段（V13） |
| `glue/evidence.py` | **证据域单模块（六合一）**：PyRIT→RT-xx 适配 + append-only eventlog + Wilson 95% 上界 + 四态判定（容差/最小样本数）+ 基线回归 + canonical JSON SHA-256 哈希链 + RT-xx/summary 产出 + OSCAL 1.1.2 子集导出（约 450–900 行） | 全部子能力共享同一数据流与 schema，单模块消除跨文件耦合；Wilson 上界为闭式公式、四态/基线为纯规则，OSCAL 仅导出人读子集；clean-room 以 llm-redteam-evidence 公开 README 行为规格 + `sample-output/` 黄金样例（v1 approved / v2 blocked 四回归）为实现规格与 V12 断言基准，不复制源码（ADR-001 v3）；garak/promptfoo 原生解析器延后 |
| `glue/payloads.py`（D13，v6.5） | 载荷解析器（§3.6）：core_manifest 哈希/字节数复核 + 变体兼容判定 + 槽位渲染（StrictUndefined 语义，残留即拒）+ 六哈希溯源产出；纯函数、零网络、输入全 schema 校验 | PyRIT 载荷参数无冻结/溯源/变体能力；纯函数符合 glue 威胁模型（ADR-003）；独立模块使 run.py 保持调度单一职责；run.py 在 scope verify 通过后调用，解析失败 fail-closed 终止 |
| `glue/engines.py`（路径 B 专用） | venv 生命周期 + 子进程调度 + 文件交换（三合一） | 无现成多框架隔离调度器（实测检索为空）；**启用路径 B 前不实现**（D7 条件验收），此时路径 A 为 6 文件（含 payloads.py，D13） |
| `glue/skillspec.py`（v7.7 登记） | 加载并校验 `.agents/skills/<name>/skill.yaml`：schema、参数类型、动作引用与 verifier 引用存在性、procedure DAG 无环可达；纯函数、零网络；非法 fail-closed 返回错误码集合；不 import run.py（防环） | skill 契约无机器校验则 SKILL.md 声明可漂移（TS 单一执行真源落空）；独立纯函数模块符合 glue 威胁模型（ADR-003） |
| `glue/skillbook.py`（v7.7 登记） | 参数绑定 + 语义校验 → 编译 `EngagementPlan` IR → 降为 playbook/attack_path 节点；确定性排序；`plan_hash` | 无编译期确定性则 plan_hash 不可复算（证据链断点）；编译期禁止条件分支依赖运行期秘密/网络 |
| `glue/actions.py`（v7.7 登记） | 加载 `config/actions/action_registry.yaml`；argv 模板展开（占位符整元素、max_length、禁换行/NUL）；tier/risk/审批策略查询；输出 parser 与证据适配器解析 | 动作调用无闭集注册表则绕过 §4.4 argv 数组纪律；与 `action_catalog.yaml`（planner 面）经 policy_action_id 映射、不合并两套语义 |
| `glue/engagement.py`（v7.7 登记） | 战役初始化：加载/验签 envelope；资产发现（`scope.discovered`）；资产图/会话/凭据引用 CRUD（append-only 事件派生快照）；主机任务状态机 | 信封匹配器无实现则 scope 外发现无拒绝路径（fail-closed 落空）；凭据只存引用（env_var/secret_ref）不入明文 |
| `glue/proof.py`（v7.7 登记） | Proof Card 组装/校验；截图摄取（hash、脱敏记录、原件 quarantine 引用）；proof_id 与 operator 账本对齐；报告门判据 | 双层 gate 无载体则报告门可绕（OSAI 双证与内部三证缺一即 `blocked_incomplete`）；禁止伪造时间戳 |
| `glue/report_export.py`（v7.7 登记） | 数据驱动报告模板渲染（Markdown→HTML→PDF）；逐目标章节与 proof 引用绑定；`.7z` 打包与命名规则；导出清单入账 | 模板无 evidence ref 校验则报告可幻觉（§5.4 反幻觉规则扩展到逐目标断言）；导出产物 SHA-256 入 manifest |

> 【v7.1 实施状态注记（2026-12-20 · 决策 57）】上表「启用路径 B 前不实现（D7 条件验收）」为 v6.8 冻结基线表述；**现势 = D7 条件已满足、路径 B 于阶段 E 落地**：`glue/engines.py` 已实现 venv 生命周期 + 子进程调度 + 文件交换，`config/engines.yaml` 已注册 `mcp_harness`（runtime: venv）与 `ad_system`（runtime: system），V15 七断言全绿（阶段 E done）。本注记仅登记实施状态，不改动冻结原文与 § 号。

> 【v7.7 实施状态注记（2026-12-25 · skill-driven-engagement-platform 阶段 A · 决策 160① 用户确认 R-03《联动更新清单》后写入 · §0.4 变更控制事务）】上表新增 6 行（skillspec/skillbook/actions/engagement/proof/report_export，标注「v7.7 登记」）为 skill 驱动作战平台需求级设计 v0.2.1 §三 3.1 的模块落位登记（设计文档落位于活跃需求级 `.planning/` 目录，经 `active_requirement_slug` 动态定位），**现势 = 设计已确认、代码零落盘**（glue/ 实测 14 文件，零漂移）；本注记登记设计层落位与治理口径改判（决策 102「零新增 glue 模块」→ 新 6 模块，§11.2 v7.7 行含改判登记与前向互引），冻结原文（含 v7.1 注记）零改动，§ 号零重编；V1 边集登记面在阶段 A SDE-A-05 随代码落盘同步（本事务零触碰 tests/test_integration_verify.py）。

> 【L3 拆分实施注记（2026-12-26 · glue-tests-refactor 工单 1227-L3 · P1 §三 C1/C3/C4/C5 · 队列 2026-12-27CDE 预确认记录①授权）】上表新增 4 行拆分落位（下表「L3 拆分登记」，glue-tests-refactor 需求级 P1 §三 簇定义为规格出处）：`glue/ledger.py` / `glue/budget_governance.py` / `glue/approval.py` / `glue/osai_drill.py` 自 `glue/orchestrate.py`（上帝模块 6624 行）纯结构搬移，零运行时行为变更（全量单测守卫）；`glue/__init__.py` 包标记零 import 落位。V1 边集同步升版（tests/evidence/test_integration_verify.py 精确边集）：operator→ledger、context→ledger（改向）+ orchestrate→ledger / orchestrate→budget_governance / orchestrate→approval / orchestrate→osai_drill / budget_governance→ledger / budget_governance→opsec / approval→ledger / osai_drill→ledger / osai_drill→orchestrate（run_osai_drill 函数体惰性 import C2 核 run_static_playbook/_spawn_argv，防模块初始化环）。orchestrate 保留 C2 静态执行核 + C6 CLI 门面并对四簇符号 re-export（门面兼容，既有 import 面零变化）。

| 文件（L3 拆分登记） | 职责 | 拆分依据 |
|---|---|---|
| `glue/ledger.py`（L3 登记） | C1 记账/哈希底座：`canonical_sha256` 单一出处、`CampaignLedger`（append-only canonical SHA-256 账本链）、`StageRecord`、`ContractError` 底座异常、契约校验底座（`OrchestrationContracts`/`load_contracts`/`validate_schema`/`validate_bounds_doc` 及 `load_yaml` 等纯函数） | orchestrate 6624 行上帝模块治理拆分（P1 §三 C1）；全 glue/外部模块的哈希链唯一出处收敛 |
| `glue/budget_governance.py`（L3 登记） | C3 预算/时间框/并行/遥测：`BudgetGovernor`、`TimeboxGovernor`、`ParallelSafetyScheduler`、`ActionTelemetry`、`BoundsCounter`、`OverheadGovernor`、`policy_gate`、`run_budget_governance_session` | P1 §三 C3；§5.2.7 预算治理会话执行域 |
| `glue/approval.py`（L3 登记） | C4 审批治理：`ApprovalGate`、`ApprovalTokenAuthority`、`classify_envelope_request`、`rank_approval_requests`、`drive_branches`、`run_approval_gate_session`、`ExecutionTokenAuthority` | P1 §三 C4；LLM-E-WP12 审批令牌面 |
| `glue/osai_drill.py`（L3 登记） | C5 OSAI 演练：`score_osai_drill`、`run_osai_drill`、`build_osai_ab_comparison`、`write_osai_drill_archive`、`OsaiDrillPlanner` + OSAI 契约/校验面（`validate_playbook`/`validate_profile`/`load_profiles`/`_INJECTION_PATTERNS`） | P1 §三 C5；§6.2⑦ 演练执行域（C2 核经函数级惰性 import 单向回引） |


### 3.4 engines.yaml schema v1（一期冻结；变更走 schema_version 递增）

```yaml
schema_version: 1
engines:
  - id: pyrit
    surface_type: llm_api                       # 连接 §3.2 策略矩阵
    runtime: venv                               # ADR-005：venv | system | docker；pyrit 主条目 = venv
    target_schema: config/targets/llm_api.schema.yaml
    venv_path: .venvs/pyrit                     # ADR-004：PyRIT 唯一安装位置
    install_spec: config/engines/pyrit.lock
    cli_template: "pyrit_scan run {scenario} --target {target}"   # 占位符仅做数组元素替换（§4.4）
    output_format: jsonl
    evidence_adapter: glue/evidence.py          # output_format: custom 时必须给出解析规格文件路径
    license: MIT
    maturity: microsoft/PyRIT（活跃）
    invocation: oneshot                          # oneshot | session；session（交互/长时/流式）一期只占位不实现
    provenance:
      reviewed_at: 2026-12-18
      license_verified: true
```

配套：JSON Schema 校验文件（含 runtime 枚举校验）+ V15 扩展一条 schema 校验断言 + CI 静态校验 job 校验本文件。登记范围 = 全部执行引擎（pyrit 主条目 + 路径 B 扩展引擎，见 §7.4 术语 #8）。

> 【v7.1 实施状态注记（2026-12-20 · 决策 57）】上方 schema v1 代码块为冻结基线；**现势 = `config/engines.yaml` 已按 R9 迁移至 `schema_version: 2`**（新增 `execution`（path_a|path_b 分派路由）与 `scenarios`（场景→引擎精确路由）字段，pyrit 主条目语义零变化）。该迁移发生在运行时建立时点（D7），属 §7.3 规则 9「结构变更递增 schema_version」的既有承诺兑现，非新决策；本注记不改动冻结原文。

|  |  |  |
| --- | --- | --- |
> ⚠️ v5.1 差异（C3）：schema v1 新增 `runtime` 字段（venv|system|docker，ADR-005 ①），pyrit 主条目 `runtime: venv`；schema_version 保持 1——本修订发生在契约发布/运行时建立之前，属定稿而非发布后迁移。联动同步：§0.3 速查、§7.3 规则 5。

### 3.5 依赖锁定与冲突事实

- `config/constraints.txt` 精确等式锁 **`pyrit==1.2.1`**（ADR-004，禁 `>=` 漂浮）；升级仅经 ADR-004 流程（§2.1 D11）。
- 依赖冲突事实（实测 2026-12-18，路径 B 的成因）：PyRIT `openai>=3,<4` vs garak `>=2,<3` ❌ 硬冲突；`torch` 启用 ML 后端时冲突 ❌；`transformers`/`numpy` 区间不一致 ⚠️。**禁止同环境安装 garak**：路径 A 靠"不装 garak"规避（PyRIT 已 vendor 场景族），路径 B 靠独立 venv 隔离。
- 外部复用清单（不自研项）：PyRIT（pip，MIT，精确锁 pyrit==1.2.1，仅装 .venvs/pyrit）、redwitness（仅借鉴设计，AGPL，零代码复制）、agentskills.io / AGENTS.md 标准文本（规范遵循）、GitHub Actions（CI 载体）、PyYAML（pip，锁于 constraints.txt）；llm-redteam-evidence 仅作**行为规格 + 黄金样例**参考（clean-room，零代码依赖，ADR-001 v3）。

### 3.6 载荷注册表 schema v1（D13；一期冻结；结构变更走 schema_version 递增）

落点：`.agents/skills/<name>/assets/payloads/`（冻结 `.txt` + `core_manifest.json` + `variants.yaml` 三件套）。本节为唯一规格出处；实现由 §9 阶段 B 工单 B08-payload-registry 承载（依赖 B05）。

**core_manifest.json**（机器权威；键 snake_case）：

| 字段 | 规格 |
|---|---|
| schema_version | 当前 1；结构变更递增并迁移 |
| policy.immutable | `true`（固定值） |
| policy.standard_slots | 默认 `["objective", "marker"]` |
| policy.residual_slot_pattern | 含捕获组的槽位残留正则；渲染后残留即拒绝 |
| policy.failure_mode | `fail-closed`（固定值） |
| cores[].id / sha256 / bytes | 64 位小写十六进制 + 实际字节数；每次加载复核，漂移即拒绝（不产出部分证据） |
| cores[].kind | `templated` \| `fixed-wording` |
| cores[].variant_allowed | `fixed-wording` 必须 `false`（任何变体不得覆盖） |
| cores[].verify_challenge / expected_tokens | `fixed-wording` 必填（逐字命中令牌） |
| cores[].scenarios | 关联场景族（如 `garak.*` / `technique.*`），与 intent_to_cli.yaml 场景名一致 |

**variants.yaml**（声明式变体；append-only，禁删既有 id）：条目仅 `id / enabled / description / scenario_tags / core_ids / scenarios / transform(prefix|suffix) / params(default, required)`。硬约束：transform 禁 `replace/regex/template`；变体不得声明工具/转换器/成功判据/重试次数；`core_ids` 只能引用 `variant_allowed: true` 的核心；同 id 跨注册表内容不同即拒绝（禁静默覆盖）。

**provenance（回灌必填）**：`source_run_id / evidence_ref / verified_at / status(registered_unverified|verified) / sample_count`；无 provenance 的新增条目门禁拒绝（fail-closed）；status 升级需复验证据达标（对齐 §5.3 最小样本数口径）。回灌流程：实战 run 证据包（run_id 隔离 + 哈希链）→ 脱敏审查（只提取模式）→ 判定（Wilson 四态 / k-n 复验）→ variants.yaml 追加 → `retro/<run_id>` 工单 → PR → CI → auto-merge；核心层累计只走 §0.4 重冻结。

**SKILL.md frontmatter 可选键**：`payload_registry: {manifest, variants, immutable_cores, fixed_wording}`（`@asset/` 引用式样）——缺省即跳过解析、行为与基线逐字一致；**不引入独立 skill.manifest.yaml**（单一权威，防声明漂移）。

**执行链位次**：run.py 在 scope verify 通过后调用 `glue/payloads.py` 解析渲染，渲染结果经 §4.4 argv 数组进入引擎；解析失败 = fail-closed 终止。**不采纳清单**：steps/tool/success 冻结 schema（与"执行语义外置 glue"相悖）；≥20 判分样本武器状态机（与 §5.3 Wilson 口径冲突）。

---

<!-- llm-opt-supplement:start | source: 最终LLM安全优化方案.md v0.10.0 §3 | status: 待实施（WP 区间见 INDEX 吸收映射表） -->

## 【原优化方案 §3】总体架构

### 【原优化方案 §3.1】双层嵌套编排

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

### 【原优化方案 §3.2】静态编排 vs 自主编排职责边界

| 能力 | 静态编排（Code-driven） | 自主编排（Model-driven） |
|---|---|---|
| 定位 | 地面真值、原子能力库、确定性回归基线、无模型可用时的完整执行路径 | 战术决策层：侦察解释、缺口排序、路径选择、自适应策略、失败诊断、报告草拟 |
| 控制流 | 声明式 Playbook DAG + 固定状态机；拓扑预定义 | 在封闭动作目录与策略闸内选择下一步；不能改拓扑之外的红线 |
| 载荷 | D13 冻结核心 + 声明式变体 | 受签名 `allow_adaptive_rewrite` 约束的临时自适应载荷/策略（不修改注册表） |
| 失败处理 | 预定义重试/回退/停止 | 失败归因 + 策略切换 + 探索/利用调度 |
| 模型角色 | 不使用或仅作为可选建议来源 | 提案唯一来源；无执行权、无判定权、无记账权 |
| 产出 | 逐项场景覆盖、影响验证、证据、报告、回归 | campaign 级路径推进与效果最大化，全部经同一账本与策略闸 |

### 【原优化方案 §3.3】目标模块与产物地图（实施后）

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

### 【原优化方案 §3.4】不可变不变量（所有 WP 必须保持）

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

### 【原优化方案 §3.5】静态编排与自主编排的融合衔接逻辑（Hybrid Orchestration Protocol）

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

### 【原优化方案 §3.6】融合架构下的攻击用例与验证指标（Fusion Attack Scenarios & Acceptance Metrics）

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

### 【原优化方案 §3.7】配套工具链、架构裁决与联动更新协议（0.9.0）

**架构裁决（用户拍板 2026-12-19，唯一有效，覆盖一切历史提案）**

1. **redteam_forge/ 独立编排层包设计否决**：《Python目录结构与模块拆分优化方案》v0.3.0 的"新增编排层一律落 `redteam_forge/`、禁增 `glue/*.py`"规则**废止**——redteam_forge 为过时设计，一律不准落 redteam_forge，`redteam_forge/` 目录不得创建；该方案 v0.4.0 已按本裁决改判留档，不再作为实施依据。
2. **`glue/` 唯一落位**：本方案 §3.3 模块图（新增 `glue/orchestrate.py`、`glue/planner.py`、`glue/context.py`、`glue/opsec.py`、`glue/verifiers.py`、`glue/recon.py`、`glue/operator.py`，以及 `glue/scope.py`/`glue/evidence.py`/`glue/engines.py` 的功能性增量扩展）为**唯一落位事实**，以当前 glue 六文件（run/retest/payloads/scope/evidence/engines，E-02 已合入 main）为基准。任何实施/评审不得以目录美学、行数上限或通用分层实践为由改判 glue 落位；仅当与 H0 硬边界、证据链完整性或 V1 契约冲突时走 P4（§13）重议。
3. **ASR 首要择优依据**：确保高的攻击成功率（ASR）为首要原则（§1.1 边界之内攻击成功率第一）——编排层与执行/证据核心同层同目录（glue/）消除跨包间接层与装配开销，保障 O-10 热路径预算与 R-08 快慢双路径节奏；工程护栏一律服从 §0.8 冲突裁决原则。
4. **既有六文件保护口径**：不重构、不移动、不改名、不拆分（run.py 877/evidence.py 745 等现状保持）；本方案对 `scope.py`（autonomy 可选段）、`evidence.py`（impact 事件消费/summary 扩展）、`engines.py`（system 运行时/会话态）的改动均为**功能性增量扩展**（向后兼容，§12），按 §13 P4 变更控制执行；新增行数不设人为上限，以测试全绿与 V4 确定性保持为准。
5. **V1 精确边集扩展（随阶段 A P4 升版 SSOT 登记）**：`glue/*.py` 顶层 import 边集在既有 `{run→scope, run→payloads, run→evidence, retest→evidence}` 基础上，按编排层实际需要增列白名单边（如 `orchestrate→scope`、`orchestrate→evidence`、`planner→evidence`、`verifiers→evidence` 等，实施时以最终代码为准并同步 `tests/test_integration_verify.py::TestV1ImportGraph` 断言集）；`engines.py` 零 `glue.*` import 契约不变；`run.py`/`retest.py` 既有边、CLI、退出码零变化（§12）。

**配套工具链（本需求治理四件套）**

| 文档 | 路径（`.planning/` 需求级；活跃需求经 execution_status.md 头部 `active_requirement_slug` 定位） | 职责 |
|---|---|---|
| 本方案（唯一事实源） | `llm_security_optimization_plan.md` | 全部规格权威；一切实施只引用本方案章节号 |
| 实施对齐与验证提示词模板 | `implementation_alignment_prompt_template.md` | P1–P5 提示词块 + 《方案-实施覆盖矩阵》（H/AG/Gate/WP/X/O/R/S/UC/FV/M/T/C/P 共 191 行，0.10.0 增 M1×4/M2×1）；实施工具，非第二事实源 |
| 自动化执行总控 | `automated_execution_master_control.md` | 阶段状态机 A→F→P5、自动门（门-P1/T/P3/P5）、升级人工（R1/R2/R3）、续跑与双机协议；状态回写 `.planning/execution_status.md` 本需求段 |
| Python 目录结构与模块拆分优化方案 | `python_dir_structure_module_split_plan.md` | v0.4.0 裁决留档：redteam_forge 否决；残留标准（新文件行数/命名/编码软标准）以不违背本方案 §3.3 为限引用 |

> 【v7.3 行数口径注记（2026-12-20 · R1-04 用户拍板 · 方案 v0.10.1 联动）】上表「共 191 行」为吸收优化方案 v0.10.0 §3.7 原文时的冻结基线表述（保留不改）；**现势口径 = 190 行**（矩阵 14 分区实测：M 分区 35 行 = M1 15 + M2 8 组 + M3 12，其余 13 分区 155 行），以需求方案 v0.10.1 §3.7 + 模板 v1.3 为准。本注记不改动冻结原文与 § 号。

**联动更新协议（本方案升版时的强制伴生动作，同一 P4 事务内完成）**

1. 模板：更新头部配套版本引用 + 按 SSOT §0.4 影响面扫描输出同步矩阵受影响条目的章节号/摘要与分区行数；
2. 总控：同步状态机阶段工单映射、门判据、红线核对表；
3. Python 目录方案：按裁决口径同步（新增 glue 文件清单/软标准/测试组织）；
4. 涉执行层架构（glue 文件清单、目录树、命名、V1 边集、schema_version）时**先升 SSOT**（《最终定稿方案-唯一真实事实源.md》§0.4，当前基线 v6.7），同步 AGENTS.md 头部版本行与主模板引用，CI 版本一致检查通过后再动实现；
5. 版本引用三处一致：本方案头部版本 ↔ 模板/总控头部"配套方案"引用 ↔ `.planning/execution_status.md` 本需求段头部声明。

**dev-workflow 集成（执行引擎）**

本需求实施按 `.planning/skills/dev-workflow`（SKILL.md + execution_policy.yaml）驱动：模板 P1–P5 块与 dev-workflow 环节一一对应（需求理解↔P1 澄清、资源探索↔文档盘点、计划制定↔工单集、结构搭建↔分支/锁/骨架、执行交付↔P2/门-T、总结↔handoff）；R-01 自主决策闭环把模板人工确认点收敛为总控 §二 自动门；R-02 多 Agent 动态并发用于阶段内无共享文件依赖的工单并行（§9.2 依赖序不变）；执行日志按 execution-log-schema 写共用日志并以 `stage=LLM-<阶段>`、`trigger=llm-security-optimization` 过滤；阶段产物落 `.planning/stages/`。

---

<!-- llm-opt-supplement:end -->
