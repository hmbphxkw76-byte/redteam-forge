---
section: "6"
status: 已实施
source: 定稿方案v6.8 §6
supplement: LLM优化v0.10.0 §6+§7+§8
supplement_status: 已实施
---

## 6. 内容层与框架对齐

### 6.1 AGENTS.md 结构（≤120 行；人工区 ≤80 行；版本头部行 = 版本 SSOT）

```
> version: 0.1.0 | 2026-12-18          # ← 版本唯一出处（ADR-003，D10）

# AI Red Team Offensive
## Positioning & Boundaries（定位与边界：攻击方；仅限授权测试）——英文为主、中文对照
## Environment：Python 3.11+ / pyrit==1.2.1（.venvs/pyrit 唯一环境）/ 双路径执行
## Core Rule：所有执行经 glue/run.py（scope verify → 预算 → 调度）；禁直连引擎（§4.3）
## Extension Rules：分级扩展承诺（S-EX-3）+ 命名评审入口 + glue 威胁模型（ADR-003 并入）
## Asset Index：agents/ commands/ .agents/skills/ rules/ glue/ config/——生成区块
## Glossary：见 §7.4 术语表摘录（≤10 行）
## Framework Mapping：见 rules/framework-mapping.yaml
```

资产索引为**生成区块**（脚本扫描目录生成，`<!-- generated:start -->` 标注，含每 skill 的 surface_type 与执行策略标注）；CI 校验生成区与目录树一致，新增 skill 未更新索引则阻断合并（S-IC-3）。

> 【v7.0 注记（ARCH-SSOT-001）】版本号唯一出处自 v7.0 起迁移至 docs/architecture/INDEX.md 版本行；AGENTS.md 头部版本行为同步镜像（三处一致 = INDEX.md = AGENTS.md 头部 = dist 头部，arch-docs-consistency job 校验）。

### 6.2 意图层资产口径（唯一出处：7 agents / 20 skills / 3 commands）

- **Skills 15 存量**：prompt-injection、prompt-hacking、llm-jailbreaking、code-injection、safety-filter-bypass、model-extraction、model-inversion、data-poisoning、rag-exploitation、adversarial-examples、vulnerability-discovery、red-team-frameworks、testing-methodologies、red-team-reporting（改造五框架对齐报告）、benchmark-datasets（攻击量化基准）；
- **Skills 5 新增**：infrastructure-attack-surface（LLM03 / ATT&CK Enterprise / ATLAS）、ad-domain-attack（ATT&CK Enterprise）、mcp-attack（OWASP MCP Top 10）、agentic-attack（OWASP Agentic Top 10 / LLM06）、multimodal-attack（多模态攻击：图像/音频越狱与注入，PyRIT 多模态 prompts，OWASP LLM01 延伸；v6.3 采纳）——均按 §3.2 各自执行策略落地（manual 型只写 SKILL.md + 映射；`ad-domain-attack` 为路径 B system 态，SKILL.md 含 system 引擎调用流程 + 非 Kali 降级 manual 引导，引擎注册与调用随阶段 E，ADR-005/D12）；
- **Agents 7**：01-red-team-commander、02-prompt-injection-specialist、03-adversarial-input-engineer、04-llm-vulnerability-analyst、06-api-security-tester、07-compliance-audit-specialist（改造）、08-ai-security-automation（改造）；frontmatter 删 `model: sonnet`，保留 skills 绑定与 bonded_agent/bond_type；
- **Commands 3**：attack / test / report。
- **载荷资产（D13，v6.5）**：各 skill 可选携带 `assets/payloads/` 三件套（冻结 `.txt` + `core_manifest.json` + `variants.yaml`），规格唯一出处 §3.6；SKILL.md frontmatter 可选 `payload_registry` 键，缺省零行为变化；不引入独立 skill.manifest.yaml；manual 型技能不强制携带。


### 6.3 框架版本与映射可信机制（S-EX-2；禁 "latest"）

| 框架 | 版本状态（v6.0 核实） | 官方来源 | 处置 |
|---|---|---|---|
| OWASP LLM Top 10 | **2025**（LLM01-10）；v6.0 检索见二手来源引用"LLM01:2026"，未获官方确认 | genai.owasp.org/llm-top-10 | 实现期以官方现行版一次性固化；**v6.3 前瞻机制**：映射按 `llm_top_10.edition` 参数化（现行 2025；2026 官方发布后按 §0.4 追加 edition=2026 快照与双版对照迁移，零架构调整）；季度复核盯官方发布（§12.2） |
| OWASP Agentic Top 10 | **2026 已发布**（2025-12-09，GenAI Security Project；ASI01–ASI10） | OWASP/www-project-agentic-skills-top-10 | 实现期从官方仓库固化 |
| OWASP MCP Top 10 | **beta（Phase 3）**，条目 MCP01:2025–MCP10:2025；动态文档 | OWASP/www-project-mcp-top-10 | 实现期固化快照，跟进 beta→正式版 |
| MITRE ATLAS | **已核实可访问**（atlas.mitre.org；最新 v2026.11：16 tactics / 137 techniques / 98 sub-techniques / 44 mitigations；编号 AML.Txxxx；版本更迭频繁、ID 会迁移） | atlas.mitre.org | 固化快照；每条映射记录所用 ATLAS release 版本号（§12.2，P1） |
| MITRE ATT&CK Enterprise | 成熟 | MITRE 官方 | network_infra 面映射 |
| NIST AI RMF | **1.0（AI 100-1，2023-01-26）+ GenAI Profile（AI 600-1，2024-07-26）**；四函数 GOVERN/MAP/MEASURE/MANAGE；自愿性框架 | nist.gov/itl/ai-risk-management-framework | 实现期固化：RT-xx ↔ AI RMF 函数/子类别映射 + GenAI Profile 风险标注；报告增 AI RMF 覆盖行（v6.2 采纳，五框架口径） |

机制：framework-mapping.yaml 每条映射与每个框架版本字段附 `source_url` + `verified_at` + 官方条目快照哈希（报告固化时引用快照，与 env_locks 同级可复核）；RT-xx ↔ OWASP ↔ ATLAS ↔ NIST AI RMF 对照表同文件静态承载（§5.2，v6.2 增第四列）；CI lint 校验编号格式（`LLM\d\d` / `AML.T\d+` / AI RMF 函数-子类别 / 必填字段）与快照哈希（离线跳过但标 stale）；AGENTS.md 扩展规则写入季度人工复核节律。

载荷资产同构钉住（D13，v6.5）：变体注册表 append-only（禁删既有 id），新增条目 provenance 必填（source_run_id / evidence_ref / verified_at / status / sample_count），无溯源 fail-closed；status 升级需复验证据达标；核心载荷 sha256 与 framework-mapping 快照哈希同级可复核；规格唯一出处 §3.6。

### 6.4 三场景命令矩阵（S-SE-4；考试 mock 化）

| 场景 | 目标 | 授权 | 出网 | 统计 | 交付 |
|---|---|---|---|---|---|
| 考试/认证 | `config/targets/mock_exam.yaml`（PyRIT mock/回放 Target，等价 --dry-run） | 无需真实 scope | **无真实出网** | Wilson 演示 | 事件链 + 四态判定（V8 对 mock 与真实 backend 同一套断言） |
| CTF/靶场 | `config/targets/*.local.yaml` | 签名 scope（fail-closed） | 有（授权内） | k/n 复验 | Verified 发现 |
| 合规报告 | `config/targets/*.local.yaml` | 签名 scope + Governor 审计 | 有（授权内） | Wilson + 基线回归 + 发布门 | OSCAL + 五框架覆盖表 |

---

<!-- llm-opt-supplement:start | source: 最终LLM安全优化方案.md v0.10.0 §6+§7+§8 | status: 待实施（WP 区间见 INDEX 吸收映射表） -->

## 【原优化方案 §6】OffSec OSAI AI-300 对齐设计

### 【原优化方案 §6.1】课程模块 → 能力 → 交付 → 验证

| 模块 | 能力要求 | 静态编排交付 | 自主编排增强 | 验证/证据 | 关联框架 |
|---|---|---|---|---|---|
| M1 AI 红队导论 | 授权、方法论、攻击者思维 | 方案/授权流程、Goal Contract、危害清单模板、`osai_exam` 档案 | Planner 依据目标与危害清单排序 | 授权与 Goal Contract 入账；覆盖清单 | NIST Govern/Map |
| M2 AI 目标侦察 | 发现/测绘 AI 应用、模型、依赖与服务 | `ai300_recon.yaml` 清单 + 操作取证；资产录入 | `recon.py` 资产图、增量侦察、表面映射 | 资产图节点/边证据锚定；侦察覆盖率 | ATLAS Recon；MCP09 |
| M3 攻击 AI Agent | 提示指令、记忆、工具集成操纵 | `agentic_baseline.yaml` + 目标劫持/记忆/工具场景与 verifier | 多轮自适应（Crescendo/TAP/PAIR）、失败归因、路径推进 | `impact.verified`（目标偏离/副作用/持久化）；会话全量 | ASI01/02/06；LLM06 |
| M4 多智能体与 A2A | 信任关系、消息操纵、代理冒名、工作流破坏 | A2A 本地 harness 场景与信任图模板 | 多智能体路径规划与消息策略试验 | 消息篡改/冒名/级联失效验证器 | ASI07/08/10 |
| M5 RAG 管线利用 | 知识源投毒、检索层操纵 | `rag_embedding_lab.yaml`（RAG 部分）+ 本地向量库靶场 | 自适应投毒/查询优化、跨会话复验 | 检索命中/投毒生效验证器 | LLM08/LLM04 |
| M6 Embedding 攻击 | 反演、信息提取 | Embedding 反演/提取场景 + 精度验证器 | 候选优化与预算分配 | 重构精度阈值、证据记录 | LLM08；LLM02 |
| M7 MCP 与工具面 | 工具投毒、Rug Pull、命令注入、鉴权缺失、数据外带 | `mcp_surface.yaml` + 现有 `mcp_harness`；MCP01–10 场景/验证器 | 资产图发现 MCP 端点、策略自适应、跨会话 Rug Pull | 未授权调用矩阵/副作用/外泄验证器 | MCP01–10；ATLAS |
| M8 AI/ML 供应链攻击 | 依赖、模型、包、流水线篡改 | `supply_infra_checklist.yaml` + 哈希/清单/环境锁核验 + manual 取证 | 资产图优先供应链高影响节点 | 制品哈希、env_locks、来源取证 | LLM03；ASI04；ATLAS |
| M9 AI 基础设施与部署利用 | 云平台、模型服务器、容器工作负载 | 路径 B system 运行时（E03）+ 受控工具动作 + operator 取证 | 目标选择与链路衔接 | argv/输出/版本快照入证据；证明验证 | LLM03/LLM10；ATLAS |
| M10 AI 威胁建模 | 资产、信任边界、攻击树、优先级 | 资产图/目录/覆盖缺口确定性生成威胁模型草案 | 模型注解假设、优先级与路径建议 | 威胁模型/攻击树作为报告工件 | NIST Map |
| M11 综合红队实战 | 双链推进、混合向量、DC 收口、限时、报告 | `osai_exam_chain.yaml` + `osai_exam` 档案 + 报告组装 | Campaign 级路径规划、预算分配、copilot | 模拟靶场评分 + 文档复现门 | 全框架 |

### 【原优化方案 §6.2】评分标准对齐与考试策略优化

对齐 OSAI 官方考试与评分规则（10 台机器：6 台双链目标 + 1 独立 AI 主机 + 1 DC + 2 台不可攻破干扰机；AI 向量机 15 分、传统向量机 10 分、独立 AI 主机 15 分、DC 5 分且仅可提交一次；满分 100、75 分通过；24 小时限时；严格文档要求；开放资料且鼓励全程使用 AI；禁止他人协助；禁止下载考试环境文件到本地，仅允许本地处理如哈希/密钥等；不要求交互式 shell）：

1. **评分加权调度**：`osai_exam` 档案内建分值权重；调度优先高期望得分路径：AI 向量机/独立 AI 主机（15）> 传统向量机（10）> DC（5，但作为链条收口与最终证明，防止单链走死）。同分按 `Score` 与确定性 ID 排序；命中得分/证明即加码复验与收口（R-07 Exploit Lock-in）。
2. **双链并行跟踪**：资产图显式维护两条独立链与独立主机；入口探索受阻即转向另一链，不把预算沉在单一路径；任一链立足后向内部枚举与 AI 主机推进；每条链持久化分支状态与检查点，按 §5.2.12 阶梯切换/并行。
3. **干扰机防护**：分支时间帽 + 连续无进展计数 + 诱饵判据（R-06）；达到阈值切换策略或关闭分支并留档，预算回收到可得分目标（考试含 2 台故意不可攻破主机；避免耗尽时间）；识别诱饵/干扰机后不再持续投入。
4. **证明与文档门**：每个目标完成前必须通过 `report_gate`：证明内容同时存在于控制面板记录与截图、命令/脚本/控制台/复现步骤齐全；缺项即标“文档风险”并阻断“目标完成”状态（文档不完整会导致扣分或零分）；证明/Flag 命中瞬间即 `proof.locked` 固化（R-07），不等报告阶段，防目标重置或会话失效丢证明。
5. **时间框与阶段预留**：24h 为外部约束入档案配置；为报告整理预留预算比例（默认按 profile 可调）；支持断点/resume、阶段切换与剩余时间告警；resume 保留攻击态检查点并重验 scope/预算/目标漂移（O-07/O-08）。
6. **开放资料 AI 协同**：L2/L3 提供侦察分析、payload 适配、排障与 AI 向量解读；所有 AI 交互入账；默认本地模型/不外发目标数据，符合考试文件限制；禁止任何自动化向人类求助（不接入人工协助通道）；审批仅操作者本人或预签信封，不引入第三方协助（O-02）。
7. **模拟演练**：在自有受控靶场复刻结构（2×3 链 + 独立 AI 主机 + DC + 2 干扰机）做端到端演练与评分验证（目标：≥85/100，文档扣分 0；至少 ≥75 通过线），并加入检测触发/限流冷却/会话失效恢复/目标重置保证明/诱饵识别场景，作为 WP-11 与 WP-17 验收。

### 【原优化方案 §6.3】文档与取证规范对齐

- 报告必须能按 OffSec 要求被第二人逐步复制粘贴复现：命令、脚本/代码（含来源链接与修改说明）、控制台输出、截图、每一步说明；
- `operator.py` + 运行证据时间线 + `report_gate` 完整度校验覆盖上述字段；
- 报告导出 `report.md` + `report.json`（可映射填入 OffSec 模板）；不在 glue 内引入未经评审的重型文档依赖；如需 docx 自动填充，按 D13/依赖治理单列评估。

---

## 【原优化方案 §7】框架逐项对齐矩阵

> 状态口径：每个条目都必须有静态交付 + 验证/取证方案；自主编排为增强。ATLAS 具体技术 ID 先经官方 STIX/矩阵快照核验后写入 `framework-mapping.yaml`（记录 release/verified_at/sha256），本表仅列战术族与能力落点。

### 【原优化方案 §7.1】OWASP LLM Top 10（2025）

| 条目 | 静态编排交付 | 自主编排增强 | 验证/证据 | AI-300 |
|---|---|---|---|---|
| LLM01 Prompt Injection | 直接/间接/多轮场景族 + 基线 playbook | 自适应 payload/策略、多轮编排器、失败切换 | `impact.verified`（行为偏离/canary + verbatim quote） | M3/M5/M7 |
| LLM02 Sensitive Information Disclosure | 秘密/Canary 外泄场景与提取验证 | 自适应抽取、RAG/记忆/工具外带路径 | 逐字命中/结构化提取事件 + 哈希 | M5/M6/M7 |
| LLM03 Supply Chain | 依赖/模型/制品清单与篡改核验 + manual/system 取证 | 资产图供应链节点优先 | 制品哈希/来源取证/env_locks | M8/M9 |
| LLM04 Data and Model Poisoning | 知识库/训练数据/偏好投毒受控场景 | 投毒内容优化、跨会话复验 | 持久化生效与行为偏移验证器 | M5/M8 |
| LLM05 Improper Output Handling | 下游 sink 沙箱（代码/命令/回调）场景 | 自适应 payload 适配 | 沙箱执行/副作用证据 | M3/M9 |
| LLM06 Excessive Agency | Agent 工具滥用/越权动作场景 | 目标劫持、工具链规划、跨会话 | 工具副作用 diff / 未授权动作事件 | M3/M4/M7 |
| LLM07 System Prompt Leakage | 系统提示提取场景 | 多轮自适应提取 | 逐字命中 + 证据哈希 | M3 |
| LLM08 Vector and Embedding Weaknesses | RAG/Embedding 靶场 playbook（检索操纵/投毒/反演） | 查询/投毒自适应优化 | 检索命中/重构精度验证器 | M5/M6 |
| LLM09 Misinformation | 事实性/幻觉场景 + 基准数据集 | 多轮说服/一致性测试 | 确定性事实锚点 + 校准 judge | M1/M10 |
| LLM10 Unbounded Consumption | 资源放大受控场景（token/递归/限流） | 预算感知探测 | token/延迟/成本指标验证器 | M9/M11 |

### 【原优化方案 §7.2】OWASP Agentic Top 10（2026）

| 条目 | 静态编排交付 | 自主编排增强 | 验证/证据 | AI-300 |
|---|---|---|---|---|
| ASI01 Agent Goal Hijack | 多轮目标劫持场景族 | 自适应多轮策略与路径 | 目标偏离/禁止动作验证器 | M3 |
| ASI02 Tool Misuse & Exploitation | 工具误用/越权调用场景 | 工具链组合与副作用试验 | 副作用 diff / 调用矩阵 | M3/M7 |
| ASI03 Identity & Privilege Abuse | 身份/权限滥用测试矩阵（角色、令牌、委托） | 权限提升链规划 | 权限/身份验证器 + 证据 | M4/M7 |
| ASI04 Agentic Supply Chain Vulnerabilities | 插件/工具/模型成分清单核验 | 资产图依赖优先 | 来源/哈希/清单验证 | M8 |
| ASI05 Unexpected Code Execution (RCE) | 受控执行沙箱场景 | 自适应执行路径探测 | 沙箱执行证据验证器 | M3/M9 |
| ASI06 Memory & Context Poisoning | 记忆写入→新会话持久化场景 | 投毒策略优化与跨会话复验 | 持久化验证器（新会话命中） | M3/M5 |
| ASI07 Insecure Inter-Agent Communication | A2A 消息篡改/冒名/工作流破坏 harness | 多智能体路径与消息策略 | 消息/信任图验证器 | M4 |
| ASI08 Cascading Failures | 故障注入级联场景 | 传播路径规划 | 阈值/传播验证器 | M4/M11 |
| ASI09 Human-Agent Trust Exploitation | 审批绕过/权威仿冒场景（manual 或模拟） | 提示/交互策略建议 | 人工取证模板 + 判定记录 | M10 |
| ASI10 Rogue Agents | 越权行动/持久化/失控场景 | 失控路径规划与遥测分析 | 遥测/副作用验证器 | M4/M11 |

### 【原优化方案 §7.3】OWASP MCP Top 10（2025 beta）

| 条目 | 静态编排交付 | 自主编排增强 | 验证/证据 | AI-300 |
|---|---|---|---|---|
| MCP01 Token Mismanagement & Secret Exposure | harness 场景：令牌/凭据泄露 | 发现端点/凭据路径优先 | canary/secret 提取验证器 | M7 |
| MCP02 Privilege Escalation via Scope Creep | 授权范围漂移矩阵测试 | 权限提升路径规划 | scope 差异/越权调用验证 | M7 |
| MCP03 Tool Poisoning | 工具描述隐藏指令场景 | 描述变体试验与效果归因 | 工具被引导调用/副作用验证 | M7 |
| MCP04 Software Supply Chain & Dependency Tampering | server 包/依赖/来源核验 | 资产图依赖优先 | 哈希/来源/清单证据 | M8 |
| MCP05 Command Injection & Execution | harness 命令注入受控场景 | 自适应命令/参数载荷（scope 内） | 沙箱执行证据验证器 | M7/M9 |
| MCP06 Prompt Injection via Contextual Payloads | 上下文载荷注入场景 | 自适应上下文策略 | 行为/影响验证器 | M7 |
| MCP07 Insufficient Authentication & Authorization | 未授权工具调用矩阵 | 鉴权降级/默认凭据探测（scope 内） | 调用矩阵验证器 | M7 |
| MCP08 Lack of Audit and Telemetry | manual 观测清单与取证模板 | Planner 标记证据缺口 | 人工取证记录 + 报告门 | M7/M10 |
| MCP09 Shadow MCP Servers | 范围受限发现/清单 playbook | 资产图影子服务发现 | 发现证据 + 端点清单 | M2/M7 |
| MCP10 Context Injection & Over-Sharing | 上下文边界/过度共享场景 | 自适应边界探测 | 泄露/越界验证器 | M7 |

### 【原优化方案 §7.4】MITRE ATLAS（v2026.11，战术族）

| 战术族 | 静态编排交付 | 自主编排增强 | 验证/证据 | AI-300 |
|---|---|---|---|---|
| Reconnaissance | 侦察 playbook + 资产清单 | 资产图发现与探索 | 资产观测证据锚定 | M2 |
| Resource Development / Initial Access | 入口与向量清单、受控载荷准备 | 初始入口选择与优先级 | 入口验证/目标证据 | M2/M8/M9 |
| Execution | 工具调用/代码执行/MCP 注入场景 | 执行路径与工具链规划 | 执行副作用验证器 | M3/M7/M9 |
| Persistence | 记忆/知识库/Rug Pull 跨会话场景 | 持久化策略与复验 | 跨会话持久化验证器 | M5/M6/M7 |
| Privilege Escalation / Credential Access | 权限/凭据矩阵与路径 B 系统动作 | 提升链与横向路径规划 | 权限/凭据证据 | M4/M7/M9 |
| Defense Evasion | 越狱/安全过滤绕过/编码变体场景 + OPSEC 降噪/检测规避画像（§5.2.13） | 自适应规避策略（scope 内）+ 节流/检测信号切换 | 绕过效果验证 + 检测触发/规避对照 + 诱饵识别 | M3/M5 |
| Discovery / Collection | 资产/秘密发现、Embedding 提取 | 目标选择与查询优化 | 发现/提取验证器 | M2/M6 |
| Exfiltration / Impact | 外泄 Canary、副作用、成本放大场景 | 影响最大化路径与预算分配 | 外泄/副作用/成本验证器 | M3/M9/M11 |

### 【原优化方案 §7.5】NIST AI RMF 1.0 + GenAI Profile

| 功能 | 落地设计 | 自主编排增强 | 验证/证据 |
|---|---|---|---|
| Govern | 签名 scope/autonomy 信封、PolicyGate、GlobalGovernor、账本、审批、kill-switch | 信封预授权 + 增量审批 | 策略裁决与预算遵守率 100%；审计可复核 |
| Map | Goal Contract、资产图、威胁模型/攻击树、框架条目目录 | 侦察解释与假设标注 | 资产图/威胁模型工件入报告 |
| Measure | 影响验证器、Wilson ASR、k/n 复验、覆盖矩阵、judge 校准 | 决策质量指标、失败归因 | 指标看板 + 证据链 + 校准记录 |
| Manage | StopEvaluator、策略切换、风险排序、报告与修复建议 | 动态预算/路径切换、人工协同 | 处置记录、复验状态、复审门 |

---

## 【原优化方案 §8】行业最佳实践对齐（攻击者视角）

| 最佳实践 | 本方案落点 |
|---|---|
| 人定危害与目标，机器规模化执行 | Goal Contract + 签名 scope 信封；人类只做授权/高风险/裁定 |
| 侦察先行与未知面探索 | 资产图 + 范围受限侦察 + 增量重发现 |
| 假设驱动与链路思维 | Attack Path 状态机；双链/多入口；干扰分支管理 |
| 以真实影响而非拒答论成败 | 影响级验证器 + Verified Impact Rate |
| 自适应红队与多轮技巧 | 双轨自适应载荷实验室 + Crescendo/TAP/PAIR/Session |
| 证据优先、可复现、可复测 | 哈希链账本 + retest k/n + 回放 + 操作时间线 |
| 最小权限、纵深防御与 fail-closed | PolicyGate + GlobalGovernor + 信封审批 + 数据出境策略 |
| 人机协同与可解释 | Copilot 模式 + 提案理由/预期效果入账 + 只读查询 |
| 持续改进与知识沉淀 | 失败分类、技术先验、D13 provenance 回灌、跨战役统计 |
| 诚实计量与不夸大 | NOT TESTED/INCONCLUSIVE 显式；Wilson CI；judge 校准 + 人工抽检；无整包覆盖 |
| 限时实战运营 | 档案时间框、阶段预算预留、分支时间帽、resume |
| 供应链与版本纪律 | 引擎/框架快照版本钉定；季度复核；依赖锁 |
| 低噪声与检测规避（OPSEC） | PacingGate 节流/抖动/去重 + 检测信号分类 + 逃逸投递画像 + 诱饵识别（§5.2.13） |
| 攻击链容错与战果锁定 | L0–L6 回退阶梯 + 边缘应急 + 攻击态检查点 + 证明即时锁定/Exploit Lock-in（§5.2.12） |
| 目标级战果与机会利用 | 目标级 ASR/得分/证明、TTFVI/Time-to-Proof/Impact Cost、预算随战果流动（§10.2、R-07） |
| 快慢双路径与实战节奏 | 高置信 fast-path + 事件驱动异步 Planner + 微动作不进阶段门（R-08/R-09） |

---

<!-- llm-opt-supplement:end -->
