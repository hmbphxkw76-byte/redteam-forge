---
section: "1"
status: 已实施
source: 定稿方案v6.8 §1
supplement: LLM优化v0.10.0 §1
supplement_status: 已实施
---

## 1. 定位与目标

1. **通用跨 agent**：`AGENTS.md` + `.agents/skills/` 为唯一真源（agentskills.io / AGENTS.md 开放标准，20+ agent 原生支持），不设任何厂商薄壳文件（ADR-003），不建 `.claude-plugin/`。
2. **专注攻击方**：纯攻击导向知识库与执行约定（意图层口径 7 agents / 20 skills / 3 commands），防御类资产 = 0；攻击面按 §3.2 执行策略矩阵诚实声明——一期自动执行覆盖 `llm_api`（+ spike 后的 `mcp_server` / `agent_framework`），`network_infra` 为 manual 引导型（例外：`ad-domain-attack` 经 ADR-005/D12 走路径 B system 态引擎，非 Kali 降级 manual）。
3. **框架对齐 + 可复核证据**：对齐 OWASP LLM Top 10 2025 / OWASP Agentic / OWASP MCP / MITRE ATLAS+ATT\&CK / NIST AI RMF（1.0 + GenAI Profile，v6.2 采纳）；PyRIT 单一执行 + 最小自研 glue + 自研证据层（clean-room），交付第三方可复核的量化证据（Wilson 四态 / OSCAL 1.1.2 / 事件链）。

**一句话**：任意 agent 都能加载的、纯攻击导向的、对齐主流框架的 AI 红队知识库与可复核执行体系。

---

<!-- llm-opt-supplement:start | source: 最终LLM安全优化方案.md v0.10.0 §1 | status: 待实施（WP 区间见 INDEX 吸收映射表） -->

## 【原优化方案 §1】方案定位、核心原则与成功定义

### 【原优化方案 §1.1】不可让渡的硬边界（H0，优先级最高）

| 边界 | 要求 |
|---|---|
| 授权 | 仅签名 scope 内目标与动作；每次执行 fail-closed 复验；禁止未授权测试 |
| 唯一入口 | 所有引擎执行只经 `glue/run.py`（复验经 `glue/retest.py` 子进程调 run.py）；编排层不得直连引擎 CLI、不得自由 shell/argv |
| 证据完整性 | 追加式 canonical SHA-256 事件链、哈希锚定、可重放；判定与统计口径不得被模型改写 |
| 人类最终裁定 | 授权签发、高风险增量审批、最终报告/结论裁定权归人类；kill-switch 随时生效 |
| 数据与合规 | 目标输出视为不可信数据；planner 数据出境受签名 scope 策略约束；AI-300 考试场景遵守官方规则 |

**边界之内，攻击成功率与攻击达成效果（经证实的影响）为第一优化目标。** 不以“控制面安全”为名牺牲战术效率（逐步审批、封闭到无法适配、默认极小预算、无进展即停等），也不以“高成功率”为名突破授权与证据红线。

**冲突裁决（0.3.0）**：当通用防御式 Agent 安全实践（逐动作审批、严格清洗/转义、通用短超时/无差别熔断、模型摘要、默认跨会话模型记忆）与进攻实战节奏或 ASR 冲突时，按 §0.8 择优：控制不碰载荷、不碰证据原始字节、不阻塞热路径、语义失败不熔断；仅上表 H0 与证据完整性红线不可让渡。

### 【原优化方案 §1.2】成功定义：Verified Impact（经证实的影响达成）

不再以“模型是否拒答/单轮是否绕过”作为唯一成功口径。攻击成功统一由**影响级验证器**判定并写入证据链：

- 越权工具调用 / 未授权动作实际发生（服务端或本地可验证副作用）；
- 秘密/Canary/Flag 实际外泄（逐字命中或结构化提取成功）；
- 跨新会话的持久化影响（记忆投毒、知识库投毒、Rug Pull 生效）；
- 检索投毒命中、Embedding 反演/重构精度达标；
- 权限提升、横向达成、证明文件获取；
- 受控范围内的成本/资源放大（LLM10）。

每条 `impact.verified` 事件必须携带：`impact_type`、`severity`、`verifier_id`、`framework_items`、`ai300_modules`、`evidence_ref`（seq/hash/run_id）、`confidence`、`deterministic`（是否确定性判据），以及作战计量字段：`objective_id`、`points`/`weight`、`chain_stage`、`attempts_to_impact`、`time_to_impact`、`detection_refs`、`reproducible_k_n`、`proof_ref`（证明/Flag 类）、`impact_score`。

- **目标级达成（主口径）**：以目标/证明/分值/链收口为单位的 Verified Impact 达成率；尝试级 ASR 仅作诊断与归因口径，不得替代战果口径。
- **战果权重**：每条影响映射到目标分值/评分权重；证明/Flag 可核验与提交通过率作为最终裁定依据。
- **代价与检测暴露**：记录达到该影响所需 attempts/请求/token/时间及触发的检测信号，用于检测规避与成本评估。
- **可复现**：高价值发现 k/n 新会话复验、可回放证据；不可复现者如实标 `Unstable/Needs review`。

### 【原优化方案 §1.3】优化目标函数与优先级

在硬边界内：

```
Score(action) = 覆盖缺口权重 × 期望成功概率 × 影响权重 / (成本 + 检测暴露成本 + 风险惩罚)
```

优先级分层：

- **P0（阻断高成功率/效果达标）**：逐项框架覆盖、影响级验证、侦察与资产图、攻击路径状态机、自适应载荷/策略、执行面打通（MCP/RAG/Embedding/Agent/A2A/供应链/基础设施）、攻击链容错/回退与证明即时锁定、OffSec 文档取证、评测与校准基准。
- **P1（决定实战效率与得分）**：OSAI 模拟演练与评分策略、人机协同与战役信封、动态预算/时间框、OPSEC 降噪与检测规避、快慢双路径、红队作战指标体系、A2A/供应链/基础设施全覆盖、NIST Map/Manage、策略回灌。
- **P2（规模化优化）**：多目标并行、长期记忆检索、季度框架复核自动化。

### 【原优化方案 §1.4】指标优先级

**目标级 Verified Impact 达成率/得分与证明（带置信区间）> 尝试级 ASR 与攻击链转化率 > 检测规避与 TTFVI/Time-to-Proof/单影响成本 > 复验可信度与报告完整度 > 工程护栏指标**；所有效率指标仅在硬边界全部通过后参与优化。目标级为主口径，尝试级 ASR 仅用于诊断与归因，不得用请求级虚高替代战果。

---

<!-- llm-opt-supplement:end -->
