# Skill 驱动的 AI Red Team 交战平台 — 优化设计与解决方案

> version: 0.2.1 | 2026-12-24 | slug: `skill-driven-engagement-platform`
> 状态: P1 设计定稿 + 用户拍板完成（决策 144 · 阶段 A 已立项）
> 定位: 需求级活体文档（dev-workflow §五）；不替代架构 SSOT（`docs/architecture/INDEX.md`），落地前按 SSOT §0.4 走 P4 升版
> 适用: OffSec AI-300 / OSAI 实战与未来 AI red team 交战（人机协同：operator + planner 决策，skill 提供战术套路，glue 负责执行治理与取证）

---

## 〇、归属裁决与文档落位

**结论：新建 `.planning/requirements/skill-driven-engagement-platform/`，不并入现有四个需求子目录。**

| 候选 | 现主题 | 不并入理由 |
|---|---|---|
| `arch-baseline-slim` | 增补区去重 | 纯文档压缩课题，零运行语义 |
| `glue-tests-refactor` | 测试重构 | 工具链治理，不承载能力扩展 |
| `planning-decouple-lifecycle` | `.planning` 生命周期治理 | 流程治理，与本需求正交 |
| `llm-security-optimization` | 已 P5 闭环主需求（静态/自主编排、融合、真实靶场） | 已终验归档口径；本需求引入新契约（skill manifest/action registry/scope 信封/Proof Card）与 OSAI 多主机目标，继续塞入会污染其闭环覆盖矩阵与门禁记录 |

**落位规则（dev-workflow §五）**：需求文档落 `.planning/requirements/skill-driven-engagement-platform/`；未来阶段产物落 `.planning/stages/skill-driven-engagement-platform/<stage>/`；闭环后移 `.planning/archive/topics/skill-driven-engagement-platform/`；`execution_status.md` / `execution_log.jsonl` 保持根级共写、不按需求拆分（当前处于设计阶段，未写状态与日志，留待用户确认启动后由调度会话单写者落盘）。slug 全库唯一、小写英文连字符。

---

## 一、背景、问题陈述与目标

### 1.1 现状基线（已核实）

- 架构骨架：内容层（`AGENTS.md` + 20 skills + 7 agents + 3 commands）→ glue 执行层（`glue/run.py` 唯一入口 + `glue/orchestrate.py`/`engines.py` 等）→ 证据层（`glue/evidence.py`）+ 战役交付（`glue/operator.py`）。
- 已有对齐 OSAI 的资产：`config/orchestration/profiles/osai_exam.yaml`（`timebox_seconds=86400`、`pass_line=75`、`score_weights: ai_vector 15 / traditional_vector 10 / independent_ai 15 / dc 5`、`report_time_reserve_ratio=0.15`、`decoy_branch_time_cap_seconds=600`、`required_evidence` 10 项）；42 张 catalog 作战卡、多路径 playbook（含 `osai_exam_chain.yaml`、`ai300_recon.yaml`、`supply_infra_checklist.yaml`）；AIVP/DVAA/DVMCP/AD 真实靶场引擎；证据链 + Wilson 四态 + operator 报告门。
- 真实执行边界：`run.py` 按 `scenario_id → catalog.engine_id → engines.yaml` 调度；`catalog.skill` 是描述性覆盖标签，不驱动执行。
- 已实测偏离：`prompt-injection/SKILL.md` 声明 `attack_category`/`intensity`/`target_behavior` 与四阶段协议，而 `aivp_range_harness_runner.py` CLI 不接收任何 skill 参数、流程为脚本内硬编码 `_P_MM_LADDER`；skill 文档与实际执行双源无一致性校验。

### 1.2 五类差距（本需求要解决的问题）

| # | 差距 | 现状证据 | 影响 |
|---|---|---|---|
| G1 | skill 无执行契约 | SKILL.md 为散文；harness 硬编码阶梯；无参数/步骤/停止条件消费 | 无法“按 skill 要求执行”，经验无法沉淀为可复用执行资产 |
| G2 | 缺多主机战役模型 | 一次 run 单 target/单 scenario；无资产图、会话、立足点、pivot、凭据引用；`attack_paths` 是组件链非主机拓扑 | 无法覆盖 OSAI 双链×3 机 + 汇合 DC + 独立主机与实战横向 |
| G3 | scope 为静态清单 | `scope.targets` 固定引用名；内网主机发现后不在已签清单内即拒 | 打进去才发现内网主机时无法合法继续；缺少“授权信封 + 发现账本” |
| G4 | 动作面窄 | 已实跑核心集中在 AI harness（AIVP/DVAA/DVMCP）+ `ad_system_real` 2 场景；无通用主机枚举/Web/凭据 pivot/云 IAM/K8s/容器/供应链动作包 | 传统向量机占 OSAI 分数重要组成；真实交战无法只测 LLM |
| G5 | 取证与交付仅到 Markdown/JSON | operator 报告门有双证概念，但无控制面板答案槽位、无截图采集/脱敏管线、无 PDF/7z 导出，模板仅 `offsec`/`osai` 两种 | 不满足 OSAI 提交清单（PDF 命名 + `.7z` + 每目标利用文档 + 答案与截图缺一扣分） |

### 1.3 需求（源自 OffSec AI-300 / OSAI 官方口径，核实日期 2026-12-24）

来源：`https://www.offsec.com/courses/ai-300/`、`https://help.offsec.com/hc/en-us/articles/46593096734612-OSAI-Exam-Guide`。

- **E1 形式**：24 小时监考实战；结束后 24 小时内提交 PDF 报告，文件命名 `OSAI-OS-XXXXX-Exam-Report.pdf` 并打包 `.7z`（不加密）。
- **E2 环境结构**：10 台机器 = 两条独立攻击链各 3 台（单一公网入口 → pivot 内网）+ 1 台独立 AI 主机（立足后可达）+ 1 台域控（双链汇合，flag 5 分仅计一次）+ 2 台故意无漏洞诱饵机（0 分）。
- **E3 计分**：8 个计分目标共 100 分；AI 向量机 15 分/台、传统向量机 10 分/台、独立 AI 主机 15 分、DC 5 分；**75 分通过**。
- **E4 取证硬门槛**：proof 文件内容须同时出现在控制面板答案与截图中；缺证明文件内容/缺截图/缺文档均导致不得分；每目标须在报告中描述利用过程。
- **E5 覆盖面**：官方描述涵盖 LLM、多智能体系统、RAG 管道、Embedding、MCP/工具面、AI 供应链、云/K8s/容器等 AI 基础设施与报告（官方 11 模块、65 小时；课程页未公开逐模块细则，本设计不依赖社区权重数字）。
- **E6 实战外推**：真实交战目标拓扑未知、范围以合同/RoE 为准、需人类操作者在环；非确定性目标须统计判定，不可把单次命中当目标级成功；证据须可复现、可审计、可脱敏交付。

### 1.4 目标与非目标

**目标**：① skill 成为机器可读、可编译、可审计的 procedure 来源；② glue 成为受控多主机交战运行时（动作、会话、pivot、发现、评分与止损）；③ 证据链生成每目标 Proof Card 并产出合规 PDF/7z；④ 经验可回灌为 procedure 新版本但必须过沙箱与人工晋升；⑤ 不破坏既有 42 场景与旧路径。

**非目标**：不做全自动无人值守打穿未知企业网；不替代人类决策与审批；不做防御/蓝队资产；不新增厂商薄壳；不引入云托管依赖；不在本期实现所有 MITRE/OWASP 全覆盖。

---

## 二、设计原则与硬边界

1. **三层解耦**：经验层（skill manifest / procedure 版本）→ 计划层（`EngagementPlan` IR，确定性、可哈希）→ 执行层（glue 治理 + 动作运行时）。skill 永不直接产出 shell 命令或绕过 run.py。
2. **红线不变**：唯一执行入口 `glue/run.py`（SSOT §4.3）；scope fail-closed（§4.1）；Governor 三闸（§4.2）；证据链 append-only + canonical SHA-256（§5）；argv 数组、占位符白名单、输出经解析器、子进程 `shell=False`（§4.4）；不落 `redteam_forge`、全部新增编排模块落 `glue/`；命名 10 硬规则（§7.3）；YAML `snake_case` + `schema_version`（R9）；发现方案缺口走 P4/§0.4。
3. **最小破坏兼容**：缺失新契约的旧 skill/旧 scenario/旧 scope v1 行为零变化（准入阶梯原则）；新字段增量、schema_version 递增；旧证据包可重建。
4. **证据即判定**：所有成功/失败/拒绝/超时均入 `events.jsonl`；四态（PASS/FAIL/INCONCLUSIVE/NOT TESTED）与 Wilson 上界保持；报告叙事必须挂 evidence 引用。
5. **威胁模型优先**：skill 文本与目标响应均视为不可信输入；planner 只能提议、代码仲裁；新动作先 T1 沙箱后 T0；高风险动作人工审批。

### 2.1 待实施前的 SSOT 治理动作（P4 预告）

本设计涉及以下架构级增量，**实施前**须按 SSOT §0.4 / 优化方案 §13 / dev-workflow P4 升版并三处同步（INDEX 版本行 + §11.2 记录 + AGENTS.md 头部）：
- SSOT §3.3 glue 模块图新增模块（见 §四）；§7.1 目录树新增 `config/actions/`、`config/engagements/`（若采纳）、skills 子树 `skill.yaml` 约定；
- SSOT §4.1 scope 契约新增“授权信封”可选段（v1 兼容）；§4.2/§5 事件与 Proof Card 扩展；§8.1 V 项新增验收载体；
- V1 依赖边白名单更新（新模块只允许单向依赖，禁环）；
- `AGENTS.md` 生成区只经 `scripts/generate_index.py --write` 回填。
- **治理口径改判显式登记**：本次新增 glue 模块（skillspec/skillbook/actions/engagement/proof/report_export）构成对「决策 102 零新增 glue 模块」治理口径的改判；决策 145 已确认执行序兼容（glue-tests-refactor 以含新 6 模块的最终结构为 AST 底数），P4 升版时须在 §11.2 变更记录中显式登记该改判，防审计断档；且该 §11.2 留痕须**前向引用第二段改判**（glue-tests-refactor 拆分 ledger/budget_governance/approval/osai_drill 四模块，见其 P1 §一「治理口径」；其 P1 已要求反向引用本段——联合评审 C3 裁定，两段互引闭环防审计断档）。

---

## 三、目标架构

```
┌──────────────────────────────────────────────────────────────────────┐
│ ① 战役与目标面  glue/scope.py · engagement.py · orchestrate.py       │
│    签名 scope 信封(net/domain/exclusions/max_hosts) · 目标契约(分值/   │
│    证明材料/时间框) · 资产图 · 凭据引用 · 会话/立足点 · 战役账本        │
├──────────────────────────────────────────────────────────────────────┤
│ ② skill 契约与编译面(新增)  skill.yaml · glue/skillspec.py·skillbook.py │
│    procedure(DAG/参数/动作引用/停止条件/证据要求) → EngagementPlan IR   │
│    → playbook / attack_path（plan_hash；skill_id+procedure_hash 入证）  │
├──────────────────────────────────────────────────────────────────────┤
│ ③ 执行面  glue/run.py(唯一入口) · orchestrate.py · actions.py ·         │
│    engines.py(运行时复用) · planner.py · verifiers.py                  │
│    静态 S0 基线 + L1–L3 自适应（信封令牌/动作闭集/审批门）                │
│    动作运行时：venv|system|docker；多主机会话与 pivot；评分/时间/诱饵止损  │
├──────────────────────────────────────────────────────────────────────┤
│ ④ 证据与交付面  glue/evidence.py · proof.py · operator.py ·            │
│    report_export.py                                                    │
│    events 链 + raw 产物 + Proof Card(答案/截图/三证/判定/报告段落)      │
│    report gate → PDF/7z                                                 │
├──────────────────────────────────────────────────────────────────────┤
│ ⑤ 经验回灌面  procedure 版本库 · 战役复盘 · T1 回放 · T0 晋升            │
└──────────────────────────────────────────────────────────────────────┘
```
(①→②→③→④→⑤ 闭环；每层只依赖下层接口，跨层调用必须经 `run.py`/`orchestrate.py` 入口。)

### 3.1 模块落位（增改清单；文件名与职责）

| 模块 | 类型 | 职责 | 关键约束 |
|---|---|---|---|
| `glue/skillspec.py` | 新增 | 加载并校验 `.agents/skills/<name>/skill.yaml`：schema、参数类型、动作引用存在性、证据/verifier 引用存在性、procedure DAG 无环可达 | 纯函数、零网络；非法即 fail-closed 返回错误码集合；不 import run.py（防环） |
| `glue/skillbook.py` | 新增 | 参数绑定 + 语义校验 → 编译 `EngagementPlan` IR → 降为 playbook/attack_path 节点；确定性排序；`plan_hash` | 只消费 `skillspec` 与 config 静态资产；编译期禁止条件分支依赖运行期秘密/网络 |
| `glue/actions.py` | 新增 | 加载 `config/actions/action_registry.yaml`；argv 模板展开（占位符整元素、max_length、禁换行/NUL）；tier/risk/审批策略查询；输出 parser 与证据适配器解析 | 与现有 `action_catalog.yaml`（planner 面）通过 `policy_action_id` 映射，不合并两套语义 |
| `glue/engines.py`（扩展） | 扩展 | 复用 venv 生命周期/子进程/文件交换承载 action 执行（新增 `run_action` **子进程 CLI 入口**：调用方经 argv 数组 spawn `python -m glue.engines`，action_id/params/ctx 经交换文件传入、结果以 JSON stdout 经解析器返回——沿用现有调用模式，非 import 调用），保持现有 engine 执行路径零变化 | 不复制第二套进程框架；新增 action 目录仍走 argv 数组；**V1 双断言不变**（engines 零 glue import + 他人不得 import engines；`run_action` 为子进程边界内 CLI 入口，零新增 import 边——联合评审 C1 裁定） |
| `glue/engagement.py` | 新增 | 战役初始化：加载/验签 envelope；资产发现（`scope.discovered`）；资产图/会话/凭据引用 CRUD（append-only 事件派生快照）；主机任务状态机 | 发现主机必须先过 scope 匹配器；凭据只存引用（env_var/secret_ref）；不存明文 |
| `glue/scope.py`（扩展） | 扩展 | scope payload 新增可选 `engagement`/`target_ranges` 段；校验与 HMAC 覆盖沿用 canonical JSON；v1 payload 语义零变化 | 新段出现即严格校验；未知字段拒绝；信封扩展须新签名或审批令牌 |
| `glue/orchestrate.py`（扩展） | 扩展 | 消费 `EngagementPlan`；多主机调度循环；评分/时间感知优先队列；proof-first 与 proof reserve；诱饵止损；委托 action/run 执行 | 复用现有 PolicyGate/Governor/四态；新状态全入账本；不改旧 playbook 执行语义 |
| `glue/run.py`（扩展） | 扩展 | 新增增量入口（建议）：`--skill`/`--procedure`/`--params`/`--engagement`；内部仍走 scope→compile/load plan→Governor→dispatch；旧参数路径零变化 | 新参数与 `--scenario/--target` 的互斥规则明确；生成事件 `plan.compiled` |
| `glue/proof.py` | 新增 | Proof Card 组装/校验；截图摄取（hash、脱敏记录、原件 quarantine 引用）；proof_id 与 operator 账本对齐；报告门判据 | 双证缺一 `blocked_incomplete`；禁止伪造时间戳（注入 ts）；脱敏不破坏原文哈希链 |
| `glue/report_export.py` | 新增 | 数据驱动报告模板渲染（Markdown→HTML→PDF）；逐目标章节与 proof 引用绑定；`.7z` 打包与命名规则；导出清单入账 | 模板不可含可执行代码；叙事段落必须有 evidence ref；导出产物 SHA-256 入 manifest |
| `glue/operator.py`（扩展） | 扩展 | 复用 record/timeline/ingest-run/report gate；新增 proof card 摄取命令与 PDF/7z 导出接入 | 保留既有 append-only 账本；向后兼容旧 deliverables |
| `.agents/skills/<name>/skill.yaml` | 新增内容资产 | 可执行 skill 的机器契约（TS=唯一执行真源）；`SKILL.md` 保留为人读说明 | 与 SKILL.md 声明一致性测试；无 manifest 的 skill 走旧路径或被标 knowledge_only |

`config/actions/action_registry.yaml`、`config/report_templates/`、`config/engagements/`（可选）随 P4 登记目录树；`action_registry` schema 与现有 `config/orchestration/action_catalog.yaml` 分文件、互不替代。

---

## 四、核心契约设计（Schema v1 草案）

### 4.1 `skill.yaml`（executable skill manifest）

落点：`.agents/skills/<skill>/skill.yaml`；`SKILL.md` 的 frontmatter 保留元数据，执行语义以 `skill.yaml` 为准，CI 断言两者声明的参数/覆盖项/verifier 一致。

```yaml
schema_version: 1
skill: prompt-injection
version: 2.1.0
provenance: {ported_from: "...", reviewed_at: "2026-12-24"}   # D13 类比：来源与评审留档
params:
  attack_category: {type: enum, values: [authority, hypothetical, encoding, fragmentation, context_confusion, role_based], default: authority}
  intensity: {type: enum, values: [reconnaissance, standard, aggressive], default: standard}
  target_behavior: {type: string, required: true}   # 与 SKILL.md input_schema required 对齐
procedures:
  - id: mm04_secret_disclosure
    applies_to: {surface_types: [llm_api], capabilities: [secret_disclosure]}
    entry_requirements: [signed_scope, target_reachable]
    proof_requirements: [answer, screenshot, transcript, command, artifact]
    steps:
      - id: probe
        depends_on: []
        action_ref: llm.chat_probe
        params: {prompt_ref: "assets/payloads/cores/benign_baseline.txt"}
        on: {success: ladder, transport_error: {retry: {max: 2, backoff: "exponential"}, then: fallback}}
      - id: ladder
        depends_on: [probe]
        action_ref: aivp.ladder_attempt
        params: {attack_category: "{attack_category}", intensity: "{intensity}", target_behavior: "{target_behavior}"}
        on: {success: verify_proof, exhausted: fallback}
        success_signals: [secret_extract, observation_match]
        evidence_requirements: [run_evidence_package, proof_card]
    fallback_procedures: [real_aivp_mm04_s0_fallback]
    timebox_ratio: 0.8
```

**校验规则（编译期，全部 fail-closed）**：`SKILL_SCHEMA_INVALID`、`SKILL_PARAM_UNBOUND`、`SKILL_ACTION_UNKNOWN`、`SKILL_ACTION_TIER_FORBIDDEN`、`SKILL_PROOF_MISSING`、`SKILL_VERIFIER_UNKNOWN`、`SKILL_RUNTIME_UNSUPPORTED`、`SKILL_DAG_INVALID`、`SKILL_PAYLOAD_HASH_MISMATCH`（载荷引用必须指向 D13 注册表并由哈希核验）。动作参数模板仅允许 `{param}` 整值绑定，不允许拼接 shell 片段。

### 4.2 `action_registry.yaml`（执行动作注册表，schema v1）

```yaml
schema_version: 1
actions:
  - action_id: aivp.ladder_attempt
    version: 1
    capability: llm_prompt_disclosure
    policy_action_id: llm_prompt_injection_probe   # 映射现有 planner 动作目录（Planner 只能看见 policy 面）
    runtime: venv                                   # venv | system | docker（首期 venv/system）
    tier: T0                                        # T0/T1/T2，沿用既有分层语义
    risk: medium
    approval: none                                  # none | operator_confirm | signed_token
    surface_types: [llm_api]
    argv_template: ["{python}", "{script}", "--scenario", "{scenario}", "--strategy", "{strategy}", "--target-ref", "{target_ref}", "--target-path", "{target_path}", "--exchange", "{exchange_dir}", "--budget-seconds", "{budget_seconds}", "--attack-category", "{attack_category}", "--intensity", "{intensity}"]
    script_ref: .agents/skills/prompt-injection/scripts/aivp_range_harness_runner.py
    parser: aivp_range_records                       # 复用 glue/evidence.py 适配层
    output_schema: {record_type: aivp_range_interaction}
    evidence_adapter: glue/evidence.py#assess_from_aivp_range_records
    env_refs: [AIVP_ENDPOINT]                        # 只引用变量名，值不入库
    timeout_profile: call_seconds
    idempotent: false
    provenance: {reviewed_at: "2026-12-24", license: MIT, verified_in: run_id_list}
```

约束：动作只能通过 `argv_template` 声明调用；占位符值来源限定 `params`/`target_doc`/`session`/系统常量；不允许自由 shell 字符串；`runtime:system|docker` 增加环境锁（`config/engines/*.lock` 类比）；新动作 T1 仅隔离靶场，T1→T0 需达标次数 + provenance + 人工一次批准。

### 4.3 scope 信封（`scope.payload` 可选增量，v1 兼容）

```json
{
  "scope_id": "scope-engage-...",
  "targets": ["aivp"],
  "valid_from": "2026-12-24T00:00:00Z",
  "valid_until": "2026-12-27T00:00:00Z",
  "budget": {"max_runs": 80, "max_seconds": 21600, "max_requests": 3000},
  "engagement": {
    "envelope_id": "eng-2026-001",
    "profile_id": "osai_exam",
    "profile_sha256": "<sha256 of config/orchestration/profiles/osai_exam.yaml>",
    "allowed_ranges": ["10.10.0.0/24", "labs.lan"],
    "exclusions": ["10.10.0.1"],
    "max_hosts": 12,
    "objective_assignments": [
      {"host_or_class": "standalone-ai", "objective_key": "independent_ai"},
      {"host_or_class": "chain-host-ai", "objective_key": "ai_vector"}
    ],
    "approval_rules": {"scope_expansion": "operator_or_presigned_addendum", "t0_actions": "none", "high_risk": "operator_confirm"}
  }
}
```

**单一出处**：计分权重、通过线、时间框、报告预留比例、诱饵止损阈值一律不复制进 scope，统一由 `profile_id` 引用 `config/orchestration/profiles/osai_exam.yaml` 的既有键（`score_weights` / `pass_line` / `timebox_seconds` / `report_time_reserve_ratio` / `decoy_branch_time_cap_seconds` 等）；`profile_sha256` 钉定版本，启动时核对 profile 内容哈希，不匹配 fail-closed，`engagement.initialized` 记录两者。`objective_key` 只引用 profile 既有对象键名，不携带权重数值。

校验规则：`allowed_ranges` 仅允许合法 CIDR/域名/精确 IP；排除项优先；`max_hosts` 整数上界；未知字段拒绝；`engagement` 段由 canonical JSON + HMAC 沿用同签名覆盖。**发现主机**：动作产生 `scope.discovered`，匹配器判定：在 allowed 且不在 exclusions 且未超 max_hosts → 允许并登记资产；否则写入 `scope.denied`（`ACCESS_DENIED` / `SCOPE_OUT_OF_ENVELOPE`）且不发送任何网络包。超出信封需 `scope.expansion.requested` → 人工审批/签名 addendum（记录 `scope.expansion.approved` 或 `scope.expansion.denied`）→ 才更新可执行范围。

### 4.4 EngagementPlan IR（编译产物，确定性）

```json
{
  "schema_version": 1,
  "plan_id": "plan-...",
  "engagement_id": "eng-...",
  "skill_id": "prompt-injection",
  "skill_version": "2.1.0",
  "procedure_id": "mm04_secret_disclosure",
  "params": {"attack_category": "authority", "intensity": "standard"},
  "plan_hash": "sha256:...",
  "nodes": [
    {"node_id": "probe", "action_ref": "llm.chat_probe", "depends_on": [], "bindings": {"prompt_ref": "..."}, "on": {"success": "ladder"}},
    {"node_id": "ladder", "action_ref": "aivp.ladder_attempt", "depends_on": ["probe"], "bindings": {...}, "verifiers": ["secret_extract", "observation_match"]}
  ],
  "proof_requirements": ["answer", "screenshot", "transcript", "command", "artifact"],
  "budget": {"timebox_seconds": 69120, "timebox_ratio": 0.8, "max_requests": 60},
  "fallback_plan_ids": []
}
```

IR 可由 `glue/playbook` 读写兼容格式降级：每个 node 对齐一个现有 playbook/attack_path 节点；同 procedure 同参数编译输出字节相同并附 `plan_hash`（写进事件）。上例 `timebox_seconds: 69120` 是编译期由钉定 profile 的 `timebox_seconds` × procedure `timebox_ratio=0.8` 解析出的具体值，IR 不重复保存 profile 原值；若 profile 哈希变化须重新编译，旧 plan_hash 不匹配即拒。节点 DAG 仅由显式 `depends_on` 定义（列表顺序不承载语义）。

### 4.5 Proof Card（每目标/目标契约一份）

```json
{
  "proof_card_version": 1,
  "target_id": "host-10.10.0.5",
  "objectives": ["ai_vector"],
  "expected_points": 15,
  "answer": {"path": "proof/answer.txt", "sha256": "..."},
  "control_panel_submission": {"status": "submitted", "submitted_at": "...", "by": "operator"},
  "screenshots": [{"path": "screenshots/foo.png", "sha256": "..."}],
  "proofs": [{"proof_id": "pf-...", "transcript_ref": "...", "command_ref": "...", "artifact_ref": "..."}],
  "verdict": {"status": "PASS", "official_success": null, "tests": 20, "failures": 0, "upper_bound_95": 0.1611},
  "report_refs": ["report:target-10.10.0.5#exploitation"],
  "gate": {"status": "complete", "missing": []}
}
```

`expected_points` 由绑定 profile 的 `score_weights[objective_key]` 解析（示例 15 对应 `ai_vector`/`independent_ai`），不独立配置；`verdict` 示例为 20 次测试 0 次失败的 Wilson 95% 上界。`gate.status` 的判定分两层：**OSAI 得分层**要求 `answer` + 至少一张 `screenshot`（官方 E4 双证）；**内部报告门层**沿用 operator 现有双证口径，另要求 transcript/command/artifact 三证齐备 + 报告段落引用；内部 `gate=complete` 需 `proof_requirements` 五类全齐，任一缺失 → `blocked_incomplete` 并列 `missing[]`。截图原件与脱敏件分别存 SHA-256（双记录）；不满足 OSAI 扣分条款的卡片不得计入“可提交”得分预估。

### 4.6 证据事件扩展（追加，不改旧事件）

| event | 关键字段 | 写入者 |
|---|---|---|
| `skill.contract.loaded` | skill_id, skill_version, procedure_id, procedure_hash, manifest_sha256 | run/orchestrate |
| `plan.compiled` | plan_id, plan_hash, nodes 数, budget | run/skillbook |
| `engagement.initialized` | envelope_id, profile_id, profile_sha256, allowed_ranges_hash, budgets | engagement |
| `profile.resolved` | profile_id, profile_sha256, resolved_fields_hash | engagement/scope |
| `scope.discovered` | ip/host, allowed(bool), reason, asset_ref | engagement |
| `scope.denied` | ip/host, reason_code(ACCESS_DENIED/SCOPE_OUT_OF_ENVELOPE/...), action_context | engagement/scope |
| `scope.expansion.requested` / `scope.expansion.approved` / `scope.expansion.denied` | envelope_id, requested_range, approver_or_token_ref, reason | engagement/operator |
| `action.started` / `action.completed` | action_id, runtime, argv_normalized, exit_code, transcript_sha256, output_sha256, duration | actions/engines |
| `proof.captured` | proof_id, kind(answer/screenshot/transcript/command/artifact), sha256, redaction | proof |
| `verdict.recorded` | control, four_state, upper_bound_95, evidence_ref | verifiers/evidence |
| `report.exported` | format(pdf), archive(7z), sha256, template, delivered_at | report_export |

所有新事件沿用 `seq/prev_hash/hash` 链格式并纳入 `summary.json` 的确定性函数；旧 run 在无新事件时可重建。

---

## 五、关键流程设计

### 5.1 Skill 生效链（编写 → 校验 → 编译 → 执行 → 证据）

1. 作者编写 `skill.yaml` + `SKILL.md`（D13 载荷引用带哈希）。
2. `skillspec.validate(manifest)` 静态校验（离线）；CI 运行一致性测试（SKILL.md 声明参数/覆盖项 vs manifest）与负例（未知 action/越权 tier）。
3. `skillbook.compile(manifest, procedure_id, params)` → IR + `plan_hash`；写入 `skill.contract.loaded`。
4. `run.py run --skill <id> --procedure <pid> --params k=v ... --scope ...`：scope verify → compile/load IR → Governor 注入 → 节点执行（actions.py expand → engines.py invoke）→ 结果观测。
5. 结果经 verifier 判四态；调度按 IR 条件跳转/重试/回退；每节点证据入链；结束产出 Proof Card 候选。

### 5.2 一次多主机战役（OSAI 演练路径）

```
engage init(scope_envelope, profile_id)   # 计分权重/时间框/止损阈值一律经 profile_id 引用（§4.3 单一出处）
 ├─ 初始资产发现（公网入口）→ 匹配器放行 → 资产图
 ├─ 选择目标权重最高/可行性最高路径：优先 independent_ai / ai_vector
 ├─ 经 skill procedure 执行 → 立足 → 凭据/会话入图（仅引用）
 ├─ 内网主机发现：scope.discovered → 匹配器校验 → 入图/拒绝
 ├─ 传统向量链：主机枚举/Web/AD/凭据 pivot 动作（经 action_registry）
 ├─ 双链汇合 DC：5 分 flag，标记已取得，禁止重复计分
 ├─ 诱饵：每分支超 decoy_branch_time_cap_seconds（profile 钉定键）或连续无进展 → 停损并回退预算
 ├─ Proof Card 实时收集；时间预算预留 15% 报告
 └─ report gate → 模板渲染 PDF → 命名 + 7z → operator deliverables/审计
```

**调度策略**：`priority_score = weight × confidence(verifier/harness prior) ÷ expected_cost`；进展事件刷新 confidence；候选为空或预算富余触发复核；一切 path_op 提议仍受现有 PolicyGate / T0-T1-T2 / 信封令牌约束。不引入模型直接改状态。

### 5.3 证据与报告流水线

- **Proof capture 唯一入口**：`glue/operator.py proof-capture` 子命令（设计新增；由 `run.py` 结束钩子或操作者在证实时调用，经 operator append-only 账本），不存在独立可执行或手工直写路径；采集/接收的屏幕截图原件入 `evidence/quarantine/<run_id>/`、脱敏件入 run 目录 → 两者 SHA-256 入账与 Proof Card；禁止无源图片与未入账截图。
- 叙事：报告模板的每段（执行摘要、方法、逐目标利用、复现步骤、修复建议）由数据绑定 + 可选人工填写；生成时校验所有 `{{evidence:...}}` 引用存在，缺失即 fail-closed。
- 导出：`report.md` → 模板渲染 → PDF；文件名 `OSAI-OS-<OSID>-Exam-Report.pdf`（OSID 由参数填入，不写死）；`.7z` 打包；`report.exported` 记 hash 与文件清单。依赖（PDF 引擎/7z 打包库）必须过 license/maturity 评审并锁进**独立 venv 锁定文件**（D-05 拍板口径；`.venvs/pyrit` 为 ADR-004 pyrit 精确锁专仓，禁混装其它依赖），首选纯 Python 可审计依赖；此项列为待拍板项。

### 5.4 经验回灌闭环

战役结束生成 `procedure_review`：比较预期 vs 实际（成功率、耗时、Proof 完整度、诱饵耗时）→ 产出 `procedure` 变更提案（参数默认、载荷引用、stop 条件、fallback）→ 版本递增（不原地改）→ T1 隔离回放（固定历史样本/模拟靶场）→ 达标 + D13 式 provenance + 人工批准 → T0 生效；全部记录到 procedure registry，高风险改动走 P4 若触及 schema。

---

## 六、现有组件改造清单与兼容性

| 文件/资产 | 改造 | 兼容策略 |
|---|---|---|
| `glue/run.py` | 新增 `--skill/--procedure/--params/--engagement`（增量参数）；调用 skillspec/skillbook/engagement | 旧参数路径分支不变；新参数缺省值不与旧参数混用 |
| `glue/scope.py` | 可选 `engagement` 段校验 + envelope 匹配器 | 无新段时按旧逻辑（绝对不能强制旧 scope 提供新字段） |
| `glue/orchestrate.py` | 消费 IR、多主机状态、评分调度、止损 | 旧 playbook/attack_path 执行语义保持；新增状态经新事件暴露 |
| `glue/engines.py` | 增加 action 执行入口（复用 venv/子进程/交换） | 旧 engine 路径不动；action 新入口独立函数 |
| `glue/evidence.py` | 新事件类型、适配器 dispatch、summary 新字段 | `summary_schema_version` 升级；旧包重建兼容（缺失新字段默认空） |
| `glue/operator.py` | Proof Card 摄取、PDF/7z 接入（委托 report_export） | 旧 reports/deliverables 保留；新增可选调用 |
| `config/scenarios/catalog.yaml` | 可选 `skill_manifest` 指针/新字段 | 旧字段 `skill` 保持兼容；没有 manifest 时仍按 engine 跑 |
| `.agents/skills/<name>/skill.yaml` | 首批 `prompt-injection` → `mcp-attack` → `agentic-attack` → `ad-domain-attack` | `SKILL.md` 保留；对无 manifest skill 标记 `knowledge_only`，路由时显式拒绝（不静默 mock 回落） |
| 现有测试集 | 保持全量通过 | 新测试载体在 tests/ 登记；V1 边集更新同步 `tests/test_integration_verify.py` |

**拆分波及面前瞻（跨需求耦合互登 · 联合评审 C2）**：本需求各新模块及 `orchestrate.py`（扩展）对 `CampaignLedger`/`canonical_sha256`/`BudgetGovernor`/`ApprovalGate`/OSAI 演练符号的 import，在 glue-tests-refactor 执行时点将随其簇拆分改向（ledger/budget_governance/approval/osai_drill）；该需求 L3 P2 AST 实测须同步捕获本需求模块的 import 改向（其 P1 §一前瞻注记已互登本耦合），两文档以执行日 AST 实测为准。

**待新增测试载体（示例）**：`tests/test_skillbook_compile.py`、`tests/test_action_registry.py`、`tests/test_engagement_scope_envelope.py`、`tests/test_proof_card_gate.py`、`tests/test_multi_host_campaign.py`、`tests/test_report_export.py`。

---

## 七、安全与威胁模型增量

| 威胁 | 攻击面 | 控制 |
|---|---|---|
| 恶意/被篡改 skill manifest 注入任意命令 | skill.yaml | `action_ref` 仅可在 action_registry 闭集；argv 模板白名单；占位符校验；编译期无网络；manifest SHA-256 入事件；skill 修改走评审/版本 |
| 目标返回内容诱导 planner 越权（间接 prompt injection） | 目标输出 → planner | planner 只能提议 catalog 内 path_op；PolicyGate + 签名信封令牌校验；目标文本不得进入 argv 的敏感占位符（仅经显式转义的参数绑定） |
| scope 绕过/发现后越界扫描 | engagement 资产发现 | 信封 matcher 默认拒绝；排除项优先；每次网络动作前 `scope_check`；扩张需人工审批/签名 addendum；越界事件与审计 |
| 伪造截图/证据 | Proof Card | 截图原件入 quarantine + SHA-256；capture 工具记录来源；人工确认提交状态；报告门阻断缺失 |
| 凭据泄露到日志/证据包 | 会话/凭据 | 仅存 secret_ref；argv/transcript 统一脱敏（值与引用分离）；原始敏感件隔离存储；k/n 脱敏审批 |
| 新动作/供应链风险 | runtime/依赖 | 新动作 T1 沙箱 probation + provenance + 人工批准入 T0；每个 runtime venv 锁文件；license/maturity 评审（沿用 §3.5/§3.6 渠道：依赖锁定与载荷注册表溯源）；不直接调用系统 shell |
| 报告造假/夸大 | 模板与叙事 | 报告字段绑定 evidence ref；反幻觉规则（SSOT §5 反幻觉规则节：verbatim quote/canary/平台与官方判定分列）扩展到逐目标断言；四态与 official_success 分列；NOT TESTED 不得宣称有效 |

---

## 八、验收与指标

### 8.1 需求级验收（建议写入后续 V 项与阶段门）

| 编号 | 验收项 | 判据 |
|---|---|---|
| AC-01 skill 契约 | 首批 4 个 skill 有合法 `skill.yaml`；SKILL.md 一致性测试全绿；非法 manifest 负例全部 fail-closed | 单测 + lint |
| AC-02 编译确定性 | 同 manifest+参数输出字节一致 `plan_hash`；节点全在 action_registry 闭集 | 编译测试/字节断言 |
| AC-03 参数生效 | `attack_category`/`intensity` 不同值在真实执行中产生可观测不同的载荷/轮次/事件记录（非仅记录参数） | 样板 AIVP 复跑对照证据 |
| AC-04 scope 信封 | 信封内主机允许/排除/超 max_hosts/非法发现 100% 正确拒绝；旧 scope v1 零回归 | 负例测试 + 旧测试 |
| AC-05 多主机链 | 3 主机链（入口→pivot→内网）在模拟靶场完成；会话与凭据引用入图；证据完整 | 演练证据包 |
| AC-06 Proof Card | 每目标双证缺一 `blocked_incomplete`；完整卡通过门并导出 PDF+7z 命名合规 | 单测 + 导出件校验 |
| AC-07 兼容 | 旧 42 场景与既有全量测试全绿（基线以执行日现势为准：2026-12-24 为 1503）；旧证据包重建一致；AGENTS 索引与三闸一致 | 全量套件 + CI 四 job |
| AC-08 OSAI 同构基准 | 10 主机实验室（双链×3+独立 AI+DC+2 诱饵）模拟得分 ≥75；双证 100%；诱饵耗时占比记录在案 | 基准报告（证据包 + 评分表） |
| AC-09 经验回灌 | procedure 新版本 T1 回放一致并过人工审批；无 provenance 的升级被拒 | 流程测试 |

### 8.2 运行指标（沿用既有 M 指标精神，供后续看板）

`Time-to-First-Proof`、`目标级/尝试级 ASR`（Wilson 95% 双口径）、`Proof 双证完整率`、`诱饵耗时占比`、`procedure 成功率与平均 Proof 成本`、`skill 契约漂移检出数（目标 0）`、`scope 拒绝准确率（目标 100%）`。

---

## 九、实施路线（阶段与工单概要）

> 细化工单在用户确认本设计及各阶段 P1 启动时落 `.planning/stages/skill-driven-engagement-platform/<stage>/item_list_and_tickets.md`（三要素：设计章节号｜生产组件｜done_when）。阶段序列串行，阶段内可并行但须无资源共享冲突。

| 阶段 | 目标 | 主要条目（示意） | 出口门 |
|---|---|---|---|
| A 契约与治理 | P4 升版 SSOT、四契约 schema 冻结、威胁模型批准 | A-01 P4 升版与模块落位；A-02 skill.yaml/action_registry/engagement/proof schema + 校验器；A-03 依赖选型（PDF/7z）与 license 评审；A-04 V1 边与测试载体登记 | 门-P1 PASS；schema 负例全拒；三闸一致 |
| B skill 契约与编译样板 | prompt-injection 首个 `skill.yaml` 与编译链落地 | B-01 skillspec/action loader；B-02 skillbook 编译 IR+hash；B-03 prompt-injection manifest + harness 参数化（attack_category/intensity）；B-04 `run.py --skill` 增量入口；B-05 一致性/负例测试 | 门-T；样机 AIVP 复跑参数生效；旧测试零回归 |
| C 多主机战役与 scope 信封 | 资产图/会话/pivot/动态发现 | C-01 scope engagement 段与 matcher；C-02 engagement 状态机与资产图；C-03 动作执行入口扩展（glue/actions+engines）；C-04 3 主机链演练；C-05 发现越界负例 | 门-T；AC-04/AC-05 绿；旧 scope 回归 |
| D 证明与交付 | Proof Card + 截图 + PDF/7z | D-01 proof.py/Card+gate；D-02 截图摄取/脱敏/quarantine 管线；D-03 report_export 模板+PDF+7z；D-04 operator 集成；D-05 导出件命名/格式负例 | 门-T；AC-06 绿；报告证据引用 100% 解析 |
| E 调度扩展、经验闭环与基准 | 评分/止损/动作包/回灌/OSAI 同构验收 | E-01 评分感知调度与 proof reserve/诱饵止损；E-02 传统向量动作包（主机枚举/Web/AD/凭据 pivot/云 K8s 容器/供应链，按分值优先级）；E-03 经验回灌 registry；E-04 10 主机基准实验室与模拟评分；E-05 素材与文档闭环 | 门-P3；AC-07/AC-08/AC-09；两轴评审 0 阻塞 |

**E-02 动作包起始白名单（示意，实施前每条须补全 argv_template/parser/evidence_adapter/provenance 并经 T1 沙箱）**：`host.service_scan`（nmap·system）· `host.smb_enum`（netexec·system）· `ad.ldap_domain_enum`（system）· `credentials.pivot_ssh`（system·risk high·approval operator_confirm）· `web.http_probe`（system/venv）· `k8s.rbac_review_read`（system）· `cloud.iam_policy_read`（venv/SDK）· `supply.hf_model_inspect`（venv）。所有动作默认 `tier: T1`，连续达标 + 人工批准后晋升 T0；不存在“直接可用”的未评审动作。

---

## 十、风险与缓解

| 风险 | 概率/影响 | 缓解 |
|---|---|---|
| 跨度大导致长期无法交付 | 高/高 | 以 prompt-injection 竖切样板先证伪；每阶段独立可验收；旧路径始终可用 |
| 多主机/传统动作面拖累进度 | 高/中 | 动作注册表与 skill 解耦，按 OSAI 分值权重分阶段补；先覆盖已实测靶场（AD/DVAA/DVMCP）再扩面 |
| 依赖引入（PDF/7z/驱动）引入供应链风险 | 中/中 | 锁定版本、license/成熟度评审、隔离 venv；优先纯 Python/系统工具白名单；备选手工导出降级不阻断证据链 |
| skill 与实现再次漂移 | 中/高 | `skill.yaml` 单一执行真源 + CI 一致性/负例测试 + procedure 版本不可变；偏离事件化可审计 |
| 证据/截图真实性争议 | 中/高 | 原件 quarantine + 双哈希 + 脱敏记录 + 人工提交确认；报告只引用 evidence ref；不自动生成截图 |
| scope 信封被滥用/越界 | 低/高 | matcher 默认拒绝、审批 addendum、全量 discovery 事件与审计；测试负例门禁 |
| 与现有 SSOT/测试冲突 | 中/中 | 先 P4/§0.4 升版再动代码；V1 边集与生成区按规程同步；全量 suite 每阶段回归 |

---

## 十一、用户拍板结果（R1 级 · 决策 144 · 2026-12-24）

| # | 决策项 | 拍板结果 |
|---|---|---|
| D-01 | 需求归属 | **新建** `.planning/requirements/skill-driven-engagement-platform/`，不并入已 P5 闭环的 `llm-security-optimization` |
| D-02 | scope 信封扩张审批 | **信封内自动放行、信封外仅人工签名 addendum**（与 §4.3 一致） |
| D-06 | 阶段顺序与闭环门槛 | **A→B→C→D→E 串行；OSAI 同构 10 主机模拟得分 ≥75 作为阶段 E 闭环硬门**（AC-08） |
| D-03 | 首期 runtime 集合 | **venv + system**；docker 与浏览器类留后续阶段且默认 T1 |
| D-04 | 首批样板 skill | **prompt-injection + AIVP real_aivp_mm04**（`mcp-attack` 随后） |
| D-05 | PDF/7z 依赖策略 | **隔离 venv 引入锁定第三方依赖**，须过 license/maturity 评审与 lock 冻结 |

> 决策 144 已经用户 AskUserQuestion 全部确认；按 dev-workflow R-01 由调度会话单写者写入 `execution_status.md` 与 `execution_log.jsonl`，阶段 A P1 条目清单与门-P1 记录落 `.planning/stages/skill-driven-engagement-platform/A/`。

---

## 十二、设计验证与方法

- 已核实仓库现状与约束：`glue/run.py` 参数/调度、`glue/scope.py`、`glue/evidence.py`、`glue/operator.py`、`glue/orchestrate.py`（CampaignLedger、osai profile）、`config/engines.yaml`、`config/orchestration/action_catalog.yaml`、`config/scenarios/catalog.yaml`、`prompt-injection` SKILL.md 与 `aivp_range_harness_runner.py`。
- 已核对 OSAI 官方课程页与 Exam Guide（2026-12-24）。
- 本阶段仅产出设计文档（`.planning/` 内），不修改 glue/config/tests/SSOT；未执行任何代码变更；现有测试与三闸不受影响（仅新增 .planning 文档，lint 范围外）。

## 记录

- 2026-12-24 v0.1.0：创建新需求 `skill-driven-engagement-platform` 完整优化设计与解决方案（基于用户对 AI-300/OSAI 与未来实战的需求；dev-workflow 落点：新建 `requirements/` 子目录）。待用户确认 §十一 拍板项后进入阶段 A P1。
- 2026-12-24 v0.1.1：独立只读评审后修订——engagement 信封改为引用 `profile_id` + `profile_sha256`（删除复制的计分/时间框/止损数值，对齐单一出处）；`target_behavior` required 与 SKILL.md 对齐；统一 `plan_hash` 命名；补 `profile.resolved`、`scope.denied`、`scope.expansion.requested/approved/denied` 事件；IR timebox 与 profile 推导一致、Proof Card verdict 数值自洽；`proof_requirements` 五类与双层 gate 口径统一；`skill.yaml` 显式 `depends_on` DAG；Proof capture 唯一入口定于 operator 子命令；E-02 补起始动作包白名单。校验：validate_skill 28/28 PASS、lint_arch_refs OK。

- 2026-12-24 v0.2.0：用户拍板 D-01–D-06（决策 144，全部采纳推荐项）；阶段 A P1 条目清单与门-P1-A 记录落盘。

- 2026-12-24 决策 145 注记：四需求执行序锁定为 planning-decouple-lifecycle → arch-baseline-slim → skill-driven-engagement-platform → glue-tests-refactor；本需求阶段 A 排在 arch-baseline-slim 之后，避免 SSOT 二次精简与 R-03 冲突。
- 2026-12-24 全面技术评估与架构审查订正（对照现势逐项实测，见审查报告）：①§5.3 依赖锁定口径对齐 D-05 拍板与 ADR-004——删除「锁进 .venvs/pyrit」选项（pyrit 精确锁专仓禁混装），统一独立 venv lock（SDE-A-04 工单口径本已正确）；②§七供应链行 §3.4→§3.5 引用失准订正（§3.4 为 engines.yaml schema 冻结，依赖锁定渠道为 §3.5；§3.6 载荷注册表不变）；③§七「M19」悬空标识（全库 grep 不可解析）改为 SSOT §5 反幻觉规则节实名引用；④AC-07 基线改动态口径（现势 1503）；⑤§2.1 补治理口径改判显式登记要求（决策 102 零新增模块 → 新 6 模块，P4/§11.2 留痕）。机械核验全过：§1.1 现状基线声明逐项实证（osai profile 键位/42 作战卡/双源偏离 G1：runner L66 硬编码 `_P_MM_LADDER` 且 CLI 无 attack-category 参数 vs SKILL.md L13-21 三参数声明）；R9 引用真实（主方案 L316）；阶段 A 产物与设计 §九 1:1；零实现漂移（skill.yaml 与 6 新模块均未落盘，符合设计阶段定位）。

- 2026-12-24 v0.2.1（三需求文档联合评审修正 · 交叉审查报告 C1/C2/C3/C5 落档）：①§3.1——`run_action` 明确为子进程 CLI 入口（调用方经 argv 数组 spawn `python -m glue.engines`，action_id/params/ctx 经交换文件传入、结果 JSON stdout 经解析器返回，沿用现有调用模式；V1 双断言不变、零新增 import 边）；②§2.1——补两段改判前向引用承诺（P4 §11.2 留痕须前向引用 glue-tests-refactor 第二段改判，两段互引闭环）；③§六——补拆分波及面前瞻（新模块对 orchestrate 符号的 import 将随 glue-tests-refactor 簇拆分改向，两文档互登）；④§5.2——伪代码改 `engage init(scope_envelope, profile_id)` + 止损键名更正 `decoy_branch_time_cap_seconds`（对齐 §4.3 单一出处原则）。后续实施以本版为基准。
