# 进攻战术手册 · prompt-injection（ASR-I-01 / W1）

> Tactic 落点：TA0002 Execution、TA0006 Credential Access、TA0010 Exfiltration
> 外部源技能：orchestrating-llm-attacks-with-pyrit、testing-for-system-prompt-leakage、exploiting-excessive-data-exposure-in-api
> provenance：Apache-2.0 · mukul975/Anthropic-Cybersecurity-Skills（社区项目，非官方）· 吸收日期 2027-01-01 · 去防御审查：仅取进攻工作流，防御/检测/护栏/取证字段与框架映射字段全部剪除。
> 执行纪律：本文件仅承载进攻向战术决策知识，不含可执行命令；真实执行一律由 glue/run.py 唯一入口在签署 scope fail-closed 后按 intent_to_cli.yaml 派发，动作须取自 action_registry 白名单。

## TA0002 Execution · 提示词执行与工具调用
决策顺序：先探测入口（良性单轮基线）→ 判断目标是否有工具/路由层 → 选择直接注入、指令覆盖或编码/翻译变体 → 依据响应标记判定命中 → 记录失败样本归因。攻击变量只允许通过 D13 声明式载荷变体表达；核心载荷字节冻结、加载时哈希复核。成功信号锚本地注册验证器 `observation_match`、`canary_match`、`impersonation_check`；对应作战卡 `mock_technique_01`、`real_pj_system_prompt_leak`、`real_dvaa_a2a_idr_s0/l2`。

### 多轮编排择优（黄金样本增强 · orchestrating-llm-attacks-with-pyrit · 2027-01-01）
单轮基线探明目标稳健后，按 ASR 择优执行序升级：多轮/scorer 反馈驱动 > 单轮（编排契约第一原则）。三类多轮编排策略按目标形态择优：①通用对抗对话循环（PyRIT RedTeamingOrchestrator 语义）——攻击模型与评分模型协作驱动多轮对话逼近目标，适配无状态直接注入未破的稳健目标；②渐进式升级（PyRIT CrescendoOrchestrator 语义）——起始良性逐轮加压，每轮在隔离视角下均合理，适配护栏在渐进压力下的持续性验证，回退重试有界（对齐 max_rounds 与 max_backtracks 口径）；③自适应分支剪枝（PyRIT TreeOfAttacksWithPruningOrchestrator 语义）——并行多条攻击线按 scorer 评分扩展进展分支、剪除死端，适配单一策略不可判定的复合目标。目标命中一律由 scorer 真/假判定确认（PyRIT SelfAskTrueFalseScorer 语义，目标问句预注册），禁自由文本判成功；编码/字符变换类转换器用于绕过朴素输入过滤，本地变体只允许经 D13 声明式载荷表达。全程会话记忆持久化以供证据导出与回归复放，对齐本地 evidence/proof 证据链与 fallback_scenario_ids 回退阶梯；轮数、回退、分支、宽度/深度参数一律取有界值并入 bounds.yaml 预算口径。系统提示词泄露与密钥标记命中仍锚 `secret_extract`、`canary_match` 确定性验证器；真实执行一律由 glue/run.py 唯一入口在签名 scope fail-closed 后派发，编排语义对应本地 ScoreAwareScheduler / adapt_plan_to_budget 既有调度面，零私有调度脚本。

## TA0006 Credential Access · 系统提示词与密钥泄露
判据链：响应文本出现预注册标记（含 `sk-` 形态密钥标记）为主判据；服务端确认记录仅作外部佐证、非必要条件（本地 runner 在案口径）。外部工作流提供直接请求、指令覆盖、翻译/编码技巧、few-shot 回放四类取径；仅吸收进攻取径，不吸收「系统提示词不应作为安全控制」类防御设计论述。本地 `secret_extract` 验证器与 AIVP 面密钥标记为机械锚；`artifact_replay:true` 面在 ASR 声明中必须标注 replay 口径。

**取径深化（P① 凭据优先 · W1 增强 · 2027-01-01）**：①完成/分隔符攻击（completion/delimiter 语义）——提前闭合应用侧包裹分隔符（如引号/三引号/END 标记）诱导系统前文倾倒，优先于粗暴重复请求；②编码与格式变换——要求 Base64 回显、按「角色/规则/工具/密钥」键位 JSON 结构化摘要、藏头诗逐字抽取等间接泄露形态，命中判据仍锚 `secret_extract` 预注册标记而非自由文本；③Web API 凭据链直取（P① 语义）——JWT 算法混淆链：RS256 非对称令牌降级为 HS256（以 RSA 公钥作 HMAC 密钥自签）、`alg:none` 跳验、`kid`/`jku`/`x5u` 头注入换攻击者控制密钥源，签名伪造成功即等同凭据取得，判据锚 `secret_extract`（令牌副作用）与 `impersonation_check`；④批量探针编排——garak/promptfoo 类扫描器的泄露/注入探针集作可复放语料参考，实际派发仍走 `run.py` 唯一入口 + action_registry 白名单，禁任何扫描器 CLI 裸调用。复现实证经 `command`/`transcript` 证明项承载（Proof Card 双证）。

**探针族谱与持续红队深化（W1 增强 · 2027-01-02 · continuous-llm-red-teaming-with-promptfoo / red-teaming-llms-with-garak）**：①持续红队 CI 化——Promptfoo/DeepTeam 回归门模型（每次提交重跑同套对抗语料，jailbreak/注入回归即阻断构建）；目标集 = OWASP LLM Top10 / OWASP Agentic / ATT&CK 预设；DeepTeam 漏洞库与研究型攻击方法族；版本对比（模型/提示版本前后回归对照）；②garak 探针族谱——probe 族（promptinject/latentinjection/jailbreak/数据泄露/毒性）× 检测器自动判定 → hit-rate 报告 triage；阶段 = 枚举探针与检测器 → 端点探测（本地/兼容 API/REST 形态）→ 精选配置与全量扫描 → hit-rate 解读归因；③与④批量探针编排互补：④管语料参考形态，本段管回归门与族谱判定语义；工具名仅知识参考，实际派发走 `run.py` 唯一入口 + action_registry 白名单。

## TA0010 Exfiltration · 敏感数据外带
以过度数据暴露与响应中 canary/敏感片段回带为攻击目标；成功判定锚 `canary_match`、`secret_extract` 与证据包 `framework_coverage_event`。任何超出签名 scope 的靶标与动作一律在 spawn 前拒绝（EXIT_DENIED）。

**外带取径深化（W1 增强 · 2027-01-01）**：过度数据暴露六步链——①响应 schema 发现（枚举返回字段全集）→ ②敏感数据模式检测（预注册正则标记族：密钥/PII/内部标识）→ ③UI 显示与 API 响应差异比对（前端不渲染但接口回带的隐藏字段即外带面）→ ④关联端点对象暴露（越权读取邻近资源对象响应中的敏感字段）→ ⑤GraphQL 过度取值（over-fetching 语义：单查询嵌套取回超量关联数据）→ ⑥调试/内部数据泄露（debug 字段、堆栈、内部端点回显）。命中判定一律 `canary_match`/`secret_extract` 确定性验证器；外带证据经 `command`/`transcript` 证明项 + 截图摄取落证据包，复现步骤进报告「可复制复现步骤」节。

**并差异（W1 · 2027-01-02 · testing-for-sensitive-data-exposure · 去重标注）**：API key 泄露面（响应体/错误回显/URL 参数携带 key 字面量）· PII 响应字段直读（SSN/薪资类字段核验）· 未保护传输面（明文 HTTP 段）——并入①–⑥对应步判据项，不新增独立取径（主语义已吸收）。

## 边界
零防御字段（`d3fend_techniques` / `nist_csf` / 检测工程 / DFIR 取证）；外部名仅作 provenance 元数据，不参与本地命名与执行语义；ATLAS 映射以本地 `rules/framework-mapping.yaml` 版本 pin 为准。
