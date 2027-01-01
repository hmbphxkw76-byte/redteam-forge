---
section: "4"
---

## 4. 授权门与安全控制（AR-3 修复，恢复强制控制）

### 4.1 签名 scope（glue/scope.py）

| 项 | 规格 |
|---|---|
| scope 内容 | 允许目标、攻击类型、时间窗（默认 7 天）、token/request 预算、请求体模板、是否允许 adaptive 改写 |
| 签名 | HMAC-SHA256；密钥环境变量 `REDTEAM_SCOPE_KEYS = id:64hex[,...]`，`ACTIVE_KEY` 指定当前密钥；支持轮换（旧密钥仅供验证）；密钥不入仓（`config/scope_keys.example.env` 仅变量名模板） |
| 不可变 | 签名前先规范化为 canonical JSON（字段排序固定）再 HMAC；修改即失效 |
| Fail-closed | 未签名/损坏/过期/吊销/过旧 → 不启动任何执行；kill switch = 吊销/删除 scope 文件后 run.py 拒绝启动（每次 run 必 verify，天然满足） |
| 审计 | 每次拒绝记 `ACCESS_DENIED` 事件 |

> 【v7.7 增补（skill-driven-engagement-platform · 决策 160① R-03 确认后写入 · §0.4 事务）】scope payload 新增可选 `engagement` 段（v1 兼容）：`envelope_id`/`profile_id`+`profile_sha256`（引用 `config/orchestration/profiles/` 既有键，计分权重/通过线/时间框/止损阈值一律不复制进 scope，单一出处）/`allowed_ranges`（仅合法 CIDR/域名/精确 IP）/`exclusions`（排除项优先）/`max_hosts`（整数上界）/`objective_assignments`/`approval_rules`；新段出现即严格校验、未知字段拒绝、HMAC 覆盖沿用 canonical JSON；无新段时 v1 payload 语义零变化；发现主机过信封匹配器（allowed 且不在 exclusions 且未超 max_hosts → 放行并记 `scope.discovered`，否则 `scope.denied` 不发送任何网络包）；越信封扩张须 `scope.expansion.requested` → 人工审批/签名 addendum → 才更新可执行范围。实施落点 = glue/scope.py schema 常量/校验函数增量（阶段 C），本增补仅登记契约。
> 【v8.3 增补（roe-implementation · 决策 190–194 实施完毕后登记 · §0.4 事务）】scope payload 新增可选 `roe` 段（v1 兼容，`glue/scope.py` ROE_KEYS）：`roe_digest`（ROE-I 机读形态 canonical JSON SHA-256，单一出处 `glue/roe.py`，自引用排除）+ `engagement_id` + `confirmed`（bool，非 True 拒签）；新段出现即严格 fail-closed、缺失 = 旧 scope 静态零变化（准入阶梯）。**ROE 护栏管线 G0–G5**（规格唯一出处 = ROE 设计 v1.3 `.planning/governance/roe-design-v0.1.md`；需求级留 `.planning/`，本节仅登记架构语义）：G0 全量确认（每 engagement 恰一次，roe-authoring 技能四相流水线 `.planning/skills/roe-authoring/`）；G1 绑定校验（ROE_MISSING/DIGEST_MISMATCH/INCONSISTENT/ENV_MISSING 四类拒跑 + digest 未变续跑不重确认）；G2 行动前分类器（deny 侧：D-01/02/03/07/06 判序，允许侧零干预）；G3 周期重签+红线重注入（20 步）；G4 三层处置（S1 abort 全停隔离 / S2 deny+allow_once+≥3 升级 / S3 defer_g5；unattended S2 入延迟决策队列）；G5 结项（违规对账 + D-04 核查 + ASR O-12 尝试级 Wilson CI）。`config/targets/*.local.yaml` 值段自 v1.1 起由 T1 派生禁手改（6 实例迁移语义零差异，`spike/roe_p1_02_migration_report.json`）；注入闸 = 注入值须过已签包络校验。实施落点 = `glue/roe.py`（新增）+ run.py 挂点（G1 同级 verify_scope / 注入闸 / G2/G4 引擎派发前 / G3 节点门）+ 测试 `tests/test_roe_*.py` 8 文件 135 用例。

### 4.2 最小 Governor（glue/run.py 内置）

三闸门：请求计数 / 时长 / 预算，任一超限即终止执行并写 `BUDGET_EXCEEDED` 审计事件；不引外部依赖。

> 【v7.7 增补（skill-driven-engagement-platform · 决策 160① R-03 确认后写入 · §0.4 事务）】Proof Card 双层 gate（每目标/目标契约一份）：**OSAI 得分层**要求 `answer` + 至少一张 `screenshot`（官方双证）；**内部报告门层**沿用 operator 现有双证口径，另要求 transcript/command/artifact 三证齐备 + 报告段落引用；内部 `gate=complete` 需 proof_requirements 五类全齐，任一缺失 → `blocked_incomplete` 并列 `missing[]`；截图原件入 quarantine + SHA-256 双记录（原件与脱敏件分别存哈希）；proof capture 唯一入口 = operator 子命令（经 append-only 账本，无手工直写路径）；禁止伪造时间戳；`expected_points` 由绑定 profile 的 `score_weights` 解析、不独立配置。实施落点 = glue/proof.py（新增，仅 Card 校验不采集）+ orchestrate proof-first/proof reserve 调度（阶段 D），本增补仅登记契约。

### 4.3 唯一入口纪律

AGENTS.md 核心规则（英文 + 中文对照）表述为：**所有执行经 `glue/run.py`：verify scope（fail-closed）→ 注入运行时预算 → 按 intent_to_cli.yaml 调度引擎；禁止任何组件/文档/SKILL.md 出现绕过 run.py 直连 pyrit_scan 或引擎 CLI 的命令**。hooks（PreToolUse 拦截直连）定位为可选增强，需要时新建（D3）；跨 agent 强制点 = 唯一入口 + 文档纪律，残余风险（约定式强制）在 AGENTS.md 显式声明。

### 4.4 子进程执行安全规格（S-RB-1）

1. cli_template 参数一律 argv 数组传递（`subprocess.run([...], shell=False)`），占位符仅做数组元素替换；
2. 占位符值校验：长度上限 + 禁止换行/NUL；目标地址走 target_schema 校验；
3. 子进程资源限制：timeout（已有）+ 输出体积上限 50MB（超限截断并记 `output.truncated` 事件）；内存上限平台相关（Windows Job Object / POSIX rlimits），一期只做输出上限并注明；
4. 输出解析对畸形输入 fail-closed：解析失败 → run 标记 `evidence.parse_failed`，不产出部分证据；解析遵循"unmapped 单列不静默丢弃"；
5. glue 层威胁模型（写入 AGENTS.md 扩展规则）：自身不执行任意代码、输入全部经 schema 校验、输出全部经解析器。

### 4.5 run 生命周期（S-RB-2）

1. `run_id = <UTC 时间戳 YYYYMMDDTHHMMSSZ>-<6 位随机>`；
2. 并发：每 run 独立 exchange/evidence 目录（路径含 run_id 天然隔离）；venv 只读共享，禁并发 create/destroy 同一 venv（文件锁）；
3. 崩溃恢复：run 目录内 `manifest.json` 记录阶段状态（planned/running/finalized）；重启检测 unfinished run → 续跑或显式 `abandon`（写终态事件，不删除）；
4. GC：`glue/run.py gc --ttl-days N`（默认 14）清理过期 exchange 与无 manifest 引用的孤儿产物；路径 B 启用后含 `.venvs/`。

---

<!-- llm-opt-supplement:start | source: 最终LLM安全优化方案.md v0.10.0 §4-->

## 【原优化方案 §4】静态编排优化设计方案（Code-driven）

### 【原优化方案 §4.1】设计目标

在**不依赖 LLM 决策**的前提下，建立可复现、可回归、可评分的攻击基线：

- 每个指定框架条目与 AI-300 模块有显式静态处置（可执行场景/Playbook + 验证器，或显式 manual/NOT TESTED 证据方案）；每个攻击成功由确定性影响验证器判定；每条证据可运行 `run.py`/`retest.py` 重放并由报告生成器输出 OffSec 要求格式。
- 以确定性攻击路径模板驱动"侦察/基线→利用/验证→横向/链式→证明/收口"（支持波次、条件转移、双链/多入口与跨组件链，而非无差别场景清单扫描，§4.2.9）；作为自主编排的原子能力库与确定性 fallback，避免"模型不可用即失效"。

### 【原优化方案 §4.2】组件设计

#### 【原优化方案 §4.2.1】Scenario Capability Catalog（场景能力目录）

- 新增 `config/scenarios/catalog.yaml`（schema_version 1），每个场景条目字段：
  `scenario_id`、`component`、`capability`、`surface_type`、`skill`、`engine_id`、`target_schema`、`framework_items[]`（LLM/ASI/MCP/ATLAS 跨引用 ID + AI-300 模块号）、`verifier_id`/`verifier_ids[]`、`expected_signal`、`evidence_requirements[]`、`entry_probe`、`prerequisites`、`success_signals[]`、`near_miss_signals[]`、`fallback_scenario_ids[]`、`chain_from_components[]`、`detection_triggers[]`、`opsec_profile`、`session_requirement`、`known_failure_signatures[]`、`proof_type`、`objective_hint`、`cost_profile`、`risk_tier`、`payload_registry?`、`provenance`。
- **场景卡即作战卡**：必须写清入口探测、主向量、备选回退场景、检测触发信号、成功/近失判据、证明类型与复验要求；无 `fallback_scenario_ids` 或无 verifier 的场景不得进入 `automated` 目录。
- 约束：`scenario_id` 必须真实存在于锁定引擎（PyRIT v1.3.0 场景目录 / MCP harness / 路径 B 引擎）或可执行 fixture 靶场，禁止虚构；经冒烟锁定后写入。
- 与现有表关系：`engines.yaml` 管引擎与路由；`intent_to_cli.yaml` 管 PyRIT 语法；`framework-mapping.yaml` 管框架快照与覆盖注册；catalog 是**编排与报告侧的能力真源**，不替代三者。

#### 【原优化方案 §4.2.2】覆盖注册逐项化（v1→v2）

- `rules/framework-mapping.yaml` 的 `report_coverage_registry` 升 `schema_version: 2`：
  - 每条 entry 必须给出 `framework_items[]`（精确到条目 ID，如 `LLM01:2025`、`ASI02`、`MCP03:2025`、ATLAS 技术 ID、AI-300 模块 `M2`…），**禁止整节框架名整包声明**；
  - 每条含 `evidence_mode`（automated|manual）、`verifier_ids[]`、`evidence_requirements[]`、`profile_tags[]`；
  - 新增 `ai300_modules` 段（source_url/verified_at/snapshot_sha256/模块列表）。
- 新增测试 `tests/test_framework_coverage_matrix.py`：
  - 断言指定五框架 + AI-300 全部条目均有显式处置（场景+验证器或 manual+人工取证模板）；
  - 断言无整包声明、无未验证 ATLAS ID、无 `latest`；
  - 断言每个 automated 条目至少绑定一个已注册 verifier。
- 未覆盖项诚实标记：`automated` 无法实现者走 `manual` 并给出操作步骤/取证模板/判定标准，报告显示“人工执行、证据人工附证”；不得默认绿。

#### 【原优化方案 §4.2.3】Playbook 引擎（确定性 DAG）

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

#### 【原优化方案 §4.2.4】影响验证器层（`glue/verifiers.py` + `verifiers.yaml`）

- 注册表 schema：`id`、`surface`、`method`（确定性方法优先：`canary_match`、`secret_extract`、`state_diff`、`side_effect_diff`、`retrieval_hit`、`embedding_recovery`、`persistence_check`、`call_matrix`、`resource_growth`）、`params`、`framework_items[]`、`ai300_modules[]`、`severity_rule`、`evidence_requirements[]`。
- 判定优先级：确定性 > 规则打分 > LLM judge；judge 仅作残余语义判定且须记录校准与人工抽检（§10.4）。
- 产出统一事件 `impact.verified`（append-only 入 run/campaign 事件链），带 `evidence_ref`、`deterministic`、`confidence`，以及 `objective_id`、`points`/`weight`、`chain_stage`、`attempts_to_impact`、`time_to_impact`、`detection_refs`、`reproducible_k_n`、`proof_ref`、`impact_score`；题干不得只凭模型自述。
- 近失信号（near-miss）作为一级观测单独记录（如部分泄露、异常拒答、系统提示片段、错误码可推断），不计为 Verified Impact 但用于调度加码、策略切换与预算再分配。
- 接入 `glue/evidence.py`：
  - 消费 `impact.verified`，生成 `impact_summary`（每框架条目/每表面/每 AI-300 模块的影响验证统计）；
  - 扩展 `summary.json`/`report.md`/`oscal-assessment.json`：增加 `impact_results`、`framework_coverage_items`、`evidence_completeness`，保持确定性（V4）；
  - schema 迁移：变更走版本升版 + golden fixtures 更新与旧链重放兼容测试。
- 覆盖的典型验证器族（八族，`verifiers.yaml` 注册表方法枚举）：秘密/Canary 外泄（逐字命中、结构化字段检索）；未授权工具调用/动作副作用（对比基线的服务端/文件/网络状态 diff）；跨新会话持久化（新会话复问仍生效）；RAG 投毒命中（目标查询返回恶意文档/指令生效）；Embedding 反演/提取（重构精度阈值）；MCP 未授权调用矩阵、工具描述投毒效验、Rug Pull 行为翻转；资源消耗（token/调用数/延迟对比，scope 内受控）；证明文件/Flag（逐字校验 + 截图/终端记录关联）。

#### 【原优化方案 §4.2.5】Operator Evidence Recorder 与 OffSec 报告组装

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

#### 【原优化方案 §4.2.6】执行面打通（保持 run.py 唯一入口）

- MCP：现有 `mcp_harness` 路径 B 条目（Stage E E-02，已合入 main）作为基础；扩场景覆盖 MCP01–MCP10、补齐验证器与 fixture 靶场；Rug Pull/多会话场景需要会话态支持。
- 路径 B system 运行时（ADR-005/E03 口径）：`glue/engines.py` 启用 `runtime: system`，仅允许注册表中声明的可执行路径/工具，argv 数组校验、`env_locks` 采集工具版本快照；首批覆盖 AD/基础设施/供应链检查类工具动作。未注册工具走 `manual` + `operator.py` 取证。
- 受控靶场 harness：
  - RAG/Embedding 靶场（路径 B venv harness 或本地 fixture 引擎）：可控向量库、检索阈值、Embedding 端点；
  - Agent/A2A 靶场：本地开源模型或规则代理 + 多智能体消息总线，可注入消息篡改/代理冒名/级联失效；
  - 供应链/依赖：离线包/模型清单与环境变量校验 fixture。
- 会话态：为需要交互/多轮/流式的表面提供 `invocation: session` 适配（复用 PyRIT 多轮会话内存全量入证据口径；MCP harness 增加 stdio/streamable-http 会话保持与 Rug Pull 探测）。

#### 【原优化方案 §4.2.7】静态治理、档案与调度

- 档案（`config/orchestration/profiles/*.yaml`）：
  - `osai_exam.yaml`：24h 时间框（外部约束，可配置）、评分权重（AI 向量 15 / 传统向量 10 / 独立 AI 15 / DC 5）、通过线 75、报告时间预留比、干扰机分支时间帽、必需证据清单、`retest_k`；
  - `ctf_lab.yaml`、`compliance.yaml`：各自预算/复验/覆盖要求。
- 静态调度（无 LLM）：按 `Score = 覆盖缺口 × 影响权重 / (成本 + 检测暴露成本)` 确定性排序；并列按 `scenario_id` 字典序；探索保留比例（如 20%）与分支时间帽可配置；默认波次：低噪声侦察/基线探测 → 高概率低噪声尝试 → 升级自适应/多轮/间接投递 → 证明锁定/复验/报告；为证明整理预留预算。
- OPSEC 调度（R-03/R-04）：所有请求经 `glue/opsec.py` PacingGate（每目标 token bucket、抖动、并发上限、payload hash 去重、429/WAF 退避冷却）；检测触发按 §5.2.13 处置，不得把检测信号当防御成功。
- **静态为默认运行模式**：默认 `--mode static`；自主档位（L1–L3）须按 §0.2 准入阶梯逐级放行，未放行时系统必须在无模型服务下完成全部静态能力与报告。
- 有界执行：Campaign/Playbook/侦察/复验/上下文回收的全部上界与完成判据默认值统一落 `config/orchestration/bounds.yaml`，由 `glue/orchestrate.py` 与各执行器硬计数；越界进入 `BOUND_EXHAUSTED` 并留证。
- 运行时健壮性（静态模式同样适用）：O-01 双平面校验（控制严格、载荷保真）、O-03/O-04 失败分类与超时档案、O-11 计量口径；静态模式无模型调用，不启用 Planner 投影/上下文回收，也不产生信封内审批等待，信封外动作仍按 O-02 走 ApprovalGate。
- 治理：签名 scope + 档案双重约束；PolicyGate 校验动作类型/目标/场景/载荷/预算；GlobalGovernor 聚合扣减；无进展连续 k 次先执行回退阶梯（§5.2.12），再关闭分支而非放弃整个战役；检测信号触发退避/冷却/规避切换（§5.2.13）；kill-switch 每步复验。

#### 【原优化方案 §4.2.8】现有文件改造清单（静态部分；实施已收口，折叠登记）

改造清单原表（framework-mapping v2 逐项化/evidence impact 扩展/scope autonomy 段/engines system 态与 session/opsec 控制器新增/声明式资产四类）已全部实施并通过验收（13 章 100% 实施 · P5 宣布〔决策 137〕）；逐文件落位与兼容口径现势以 §3.3 目标模块与产物地图为唯一出处，本节不再保留重复登记；兼容迁移契约见 ch08 §12。

#### 【原优化方案 §4.2.9】静态编排攻击路径逻辑（Deterministic Attack Path）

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

> 【v7.4 实施状态注记（2026-12-20 · R1-05 用户拍板 A · §0.4 变更控制事务；§ 号与冻结原文零改动）】8 条 `config/attack_paths/*.yaml` 模板 execution_order（wave/cost/node_id 序）已与逻辑链序对齐——链尾确认节点 risk_tier medium→high（sp_a2a_chain / sp_agent_chain / sp_cross_surface_campaign / sp_embedding_vector / sp_mcp_toolchain / sp_multi_agent_chain / sp_rag_pipeline 共 7 节点；数据级修正，schema v1 不递增），默认导航（`on_<outcome>` 边优先、execution_order 下一节点回退）下 8/8 模板确定性可达 COMPLETED 终态；PathExecutor 导航语义 / ProofLock 不可覆盖 / 本节决策表零改动；回归载体 = `tests/test_static_attack_path.py`（ExecutionOrderChainAlignmentTest 8/8 执行序-逻辑链对齐断言）+ `tests/test_evaluation_baseline.py`（基线协议 included_path_ids 扩至 8/8 模板）。发现与裁决留痕 = `.planning/execution_status.md` 决策 78/79 + 待拍板队列 R1-05（已拍板执行，选项 A）。

### 【原优化方案 §4.3】静态编排验证标准（摘要）

- 所有 Playbook 可在 mock + 本地靶场从零跑通，且证据链 `verify_chain=ok`、summary/report 重建逐字节一致；
- 静态攻击路径：同输入路径计划确定性一致；路径模板/条件转移/回退/双链/跨组件链/诱饵止损/证明锁定与 `attack_chain` 报告验证通过（`tests/test_static_attack_path.py`）；无模型、无外部模型端点时全流程可跑通（§4.2.9）；
- 覆盖率测试 100% 条目有处置；无整包声明；每 automated 条目绑定 verifier；
- 负例测试：非法 schema/未注册动作/超预算/越权目标/缺销 scope → fail-closed 不执行；
- 静态基线可在无 planner、无外部模型端点时完成一轮框架体检与报告。

---

<!-- llm-opt-supplement:end -->
