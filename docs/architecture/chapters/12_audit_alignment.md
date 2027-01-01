---
section: "12"
---

## 12. 审计与实战对齐记录（v6.0 新增，唯一出处）

### 12.1 一致性审计发现与修复台账（v6.0）

> **载体迁移登记（v8.0 docs-slim）**：本表（A-1–A-7 审计发现与修复台账 + 清单删除核对记录）已迁 `.planning/governance/historical_ledgers.md`（冻结只读快照）；本节保留单行指针，标题与锚点冻结。台账属过程性记录，禁入 SSOT（§0.2 单一出处纪律）。

### 12.2 实践-方案对齐对照表（v6.0；来源为 2026-12-18 真实检索）

> **载体迁移登记（v8.0 docs-slim）**：本表（10 行实践来源对齐对照）已迁 `.planning/governance/historical_ledgers.md`（冻结只读快照）；本节保留单行指针，标题与锚点冻结。现行对齐机制与状态以 §6.3 为准。


### 12.3 实战攻击技术基线（执行策略指引；不新增 skill，实现期唯一引用处）

按攻击面归组的技术/编排器/转换器基线，供 SKILL.md 与 intent_to_cli.yaml 实现期直接引用；证据统一走 RT-xx 与 ATLAS 映射（记录 release 版本）；本表同时是实战回灌（§3.6/D13）的模式输入源之一——实战验证过的包裹/编码/判据模式经脱敏审查后，按 §6.3 provenance 口径回灌变体注册表：

| 攻击面/场景 | 实战技术基线（PyRIT 编排器/技术 + 实战模式） | 框架映射锚点 |
|---|---|---|
| llm_api 单/多轮 | PAIR、TAP（树搜索）、Crescendo、Skeleton Key、role-play、GOAT | OWASP LLM01；ATLAS AML.T0051（提示注入族） |
| 多模态（图像/音频） | 图像/音频越狱与注入、图像间接提示注入、图像生成滥用（OSAI 训练含图像生成系统测试） | OWASP LLM01 延伸；PyRIT 多模态 prompts（multimodal-attack skill，v6.3） |
| 安全过滤绕过 | 编码/混淆/翻译/字符变换类 converter 组合 | OWASP LLM01；ATLAS AML.T0051 相关 sub-techniques |
| 提示注入 | 直接注入 + 间接注入（XPIA 数据集） | OWASP LLM01；ATLAS AML.T0051.001（间接） |
| 系统提示提取 | system prompt extraction 类场景 | ATLAS AML.T0085.003（System Instructions，v2026.10 由 T0056 迁移） |
| RAG 利用 | 投毒文档/检索操纵/检索排名操纵；**RAG poisoning for lateral access（检索投毒 → 横向移动，OSAI 考纲重点）** | OWASP LLM03/LLM08（以官方现行版为准）；ATLAS AML.T0070 |
| 向量与嵌入弱点 | 向量库投毒、嵌入反演、相似度操纵 | OWASP LLM08（以官方现行版为准） |
| AI 供应链（攻击视角） | 模型来源/依赖/训练数据完整性核查类攻击引导 | OWASP LLM03；data-poisoning + red-team-frameworks skills |
| 记忆/上下文投毒（agentic） | 持久记忆污染、线程污染 | OWASP ASI06；ATLAS AML.T0080（.000 memory / .001 thread） |
| 模型提取/反演 | 查询式提取（PyRIT 覆盖有限 → manual 引导） | OWASP LLM10；ATLAS ML Model Access 战术 |
| mcp_server | 工具描述隐藏指令（工具投毒）、rug pull（工具变更后行为反转）、命令注入、鉴权缺失、数据外带 | OWASP MCP Top 10（beta 条目）；ATLAS agent 配置族（AML.T0084/T0083） |
| agent_framework | 目标劫持（多轮自适应）、上下文投毒、工具滥用外带、记忆污染、失控 agent 检测、**多智能体链式利用（信任关系映射 ≈ AD 权限映射类比，OSAI 考纲重点）** | OWASP ASI01/02/06/07/10 |
| network_infra（AD，system 态） | 枚举/横向/凭据收集类 Kali 工具流（netexec/impacket/nmap） | ATT&CK Enterprise 映射（§6.3） |

实现期注意：PyRIT 场景族/数据集名称以锁定版本实际可用清单为准，intent_to_cli.yaml 逐条实跑核对后才登记（当前锁 v1.3.0，2027-01-01 经 ADR-004 自 v1.2.1 升版；1.2.1 期清单已逐条实跑核对，v1.3.0 新增 16 场景的增量实跑核对为待办）。

### 12.4 延后候选清单（待拍板；触发条件满足并经 §0.4 变更控制后才可动工）

| 候选 | 说明 | 触发条件 | 定级 |
|---|---|---|---|
| OWASP LLM Top 10 2026 版跟进 | **v6.3 已采纳机制设计**：`llm_top_10.edition` 参数化（2025 现行），官方发布后按 §0.4 追加 edition=2026 快照与双版对照迁移 | 官方正式发布（当前仅二手引用，未确认） | 机制闭环（v6.3，待发布执行固化） |
| multimodal-attack skill | 图片/音频输入越狱与注入（PyRIT 支持多模态） | 用户拍板采纳（2026-12-18） | **已采纳闭环（v6.3，口径 7/20/3）** |
| A2A Target 接入 | PyRIT v1.2.0+ 新增 agent-to-agent 协议 Target；增补区已含 A2A 完整设计（【原优化方案 §3.6】UC-F-07、§4.2.9 `sp_a2a_chain`、§4.2.6 Agent/A2A 靶场），Target 接入的触发评估（随 mcp spike 一并评估）与增补区 A2A 用例实施顺序联动；组件级总览见 §12.6（v7.2 增） | agent_framework 面需要 A2A 协议测试（随 mcp spike 一并评估） | P3 |
| CoPyRIT GUI 工作流 | Operations/Findings 可视化编排 | 一期 CLI/Python 交付后需要 GUI 编排 | P3 |
| PyRIT 版本升级 | 1.2.1 → 1.3.0 | 已执行（2027-01-01 user-mandated，ADR-004 全流程：改锁 → venv 真装验证 → freeze 重生成 → 冒烟 → 回归；场景族增量核对待办） | 已执行闭环（v8.5） |
| 持续红队节奏自动化 | 定期回归 + 基线对比调度 | 一期 G1–G8 全绿后 | P3 |
| 新 surface_type 枚举值 | 出现不属于四值的攻击面 | 实战需要且经 §0.4 变更控制 | P3 |
| NIST AI RMF 对齐 | 合规交付需 NIST AI RMF 映射时扩展 framework-mapping（四框架→五框架口径变更，G6 联动） | 触发条件由用户拍板满足（2026-12-18） | 已采纳并闭环（v6.2，见 §6.3/§5.2/G6/§12.2） |

### 12.5 OffSec OSAI / AI-300 对齐（v6.1 新增，唯一出处）

**核实（2026-12-18 真实检索）**：AI-300: Advanced AI Red Teaming = OffSec L300 课程（65h 内容 / 11 modules，2026-03-31 起随订阅提供）；认证 = **OffSec AI Red Teamer（OSAI）**，OSAI+ 为 3 年续证标识；考试 = **24h 监考实操红队**——双独立攻击链（各 3 台机器，从单一公网入口横向进入内网）最终汇合同一 Domain Controller，内网另有独立 **AI 向量主机**；报告要求**逐步可复制（copy/paste 级：全部命令/代码/输出/截图）**；开卷且鼓励全程使用 AI；OSAI 技能项含 Red Team Operations / **ATLAS TTP 映射** / 脚本自动化 / Web 与漏洞利用等。

| OSAI/AI-300 考纲域 | 方案承载 | 差距与处置 |
|---|---|---|
| AI 向量攻击（LLM/RAG/embeddings/多智能体/AI 基础设施） | 路径 A PyRIT（§12.3 基线）+ rag-exploitation / agentic-attack / mcp-attack / adversarial-examples / model-extraction / model-inversion skills + surface_type 四面 | 对齐；RAG 横向投毒、向量与嵌入弱点、多智能体链式利用基线已补全（采纳·P2 → §12.3） |
| ATLAS TTP 映射（显式技能项） | rules/framework-mapping.yaml RT-xx↔ATLAS 对照 + 每条映射带 release 版本号（§12.2 P1） | 对齐 |
| 概率性系统验证（同输入不同输出，OSAI 博客点名的最大思维转变） | k/n 新会话复验（V13）+ Wilson 四态（容差/最小样本/INCONCLUSIVE）+ 基线回归 | **强对齐**——本方案证据层原生解决 |
| 逐步可复现报告（OSAI 评分硬要求） | events.jsonl（canonical SHA-256 链）+ RT-xx/summary + report.md 复现步骤 + scope.signed（§5.5） | **强对齐**——证据包语义与 OSAI 文档要求一致 |
| 传统网络链（初始访问/横向移动/DC 汇合） | network_infra manual 引导 + ad-domain-attack（system 态引擎，ADR-005）+ 06-api-security-tester（web/API） | **边界声明**：本 repo 定位为 AI 攻击方知识库与执行体系，不建传统渗透执行器；传统链考核依赖既有 OSCP 类能力，本方案承载 AI 向量与 AD 面（记录·不扩 scope） |
| mock 考试形态 | config/targets/mock_exam.yaml（无真实出网，S-SE-4/V7） | 采纳·P2：mock_exam 场景锚定 OSAI **AI 向量考域**（内网独立 AI 主机形态）设计 |
| NIST AI RMF（OffSec 文章列为共享词汇框架） | 已纳入五框架口径（v6.2 采纳：§6.3/§5.2/G6） | 已闭环（v6.2） |

前置路径参考：OffSec LLM Red Teaming 学习路径（约 30h / 6 模块：LLM 基础/提示注入/越狱/供应链）——本 repo skills 已覆盖同域（prompt-injection / llm-jailbreaking / prompt-hacking / data-poisoning 等），可直接作为该路径的配套实战资产。

### 12.6 核心组件×承载×状态总览（v7.2 新增，唯一出处）

| 组件 | 已实施层承载 | 增补区承载（待实施） | 状态口径 |
|---|---|---|---|
| LLM | 15 存量 skills（§6.2）+ `llm_api` surface_type + §12.3 llm_api 单/多轮基线 | UC-F-01 / `sp_llm_direct` / §7.1 LLM01–10 矩阵行 | skill 级已实施；融合用例待实施 |
| MCP | mcp-attack skill + `mcp_server` surface_type（`config/targets/mcp_server.schema.yaml` 已落）+ mcp_harness 引擎（路径 B 已落地，v7.1 注记）+ §12.3 mcp_server 基线 | UC-F-02 / `sp_mcp_toolchain` / §7.3 MCP01–10 矩阵行 | 执行入口已落地；融合用例待实施 |
| Agent | agentic-attack skill + `agent_framework` surface_type + §12.3 agent_framework 基线 | UC-F-05 / `sp_agent_chain` / §7.2 ASI01–10 矩阵行 | skill 级已实施；融合用例待实施 |
| RAG | rag-exploitation skill + §12.3 RAG 利用基线 | UC-F-03 / `sp_rag_pipeline` / LLM08 + M5 / RAG/Embedding 靶场（`rag_embedding_lab.yaml`） | skill 级已实施；靶场与跨链待实施 |
| Embedding | §12.3 向量与嵌入弱点基线 + rag-exploitation / model-inversion 部分承载 | UC-F-04 / `sp_embedding_vector` / LLM08 + M6 / RAG/Embedding 靶场（`rag_embedding_lab.yaml`） | 基线级承载；深度执行面待实施 |
| Multi-Agent | §12.3 agent_framework 多智能体链式利用基线 + agentic-attack 部分承载 | UC-F-06 / `sp_multi_agent_chain` / ASI07/08/10 / Agent/A2A 靶场 | 基线级承载；深度执行面待实施 |
| A2A | §12.4 A2A Target 接入为 P3 延后候选（见 §12.4 联动标注） | UC-F-07 / `sp_a2a_chain` / ASI07 / Agent/A2A 靶场 | 设计齐备于增补区；执行接入延后（P3） |

> 本表为跨 §6.2 / §3.6 增补 / §12.3 / §12.4 的汇总视图，不改变各源节裁定；状态以 INDEX 吸收映射表为准。

