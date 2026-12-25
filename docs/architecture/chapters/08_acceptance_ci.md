---
section: "8"
status: 已实施
source: 定稿方案v6.8 §8
supplement: LLM优化v0.10.0 §10+§12
supplement_status: 已实施
---

## 8. 验收体系（唯一出处：V1-V16 全量内联 + G1-G8）

### 8.1 验收目录 V1-V16（每条标注生产组件；幽灵验收项 = 0）

| ID | 验收项 | 量化标准 | 生产组件 | 校验方法 | v5.0 状态 |
|---|---|---|---|---|---|
| V1 | 分层单向依赖 | 反向 import = 0；glue 内单向 run→{scope,intent,evidence,retest}；engines.py 不被路径 A import | 代码结构 | CI import 图静态扫描 | 沿用，适配新架构 |
| V2 | 资产索引一致 | AGENTS.md 生成区与目录树遗漏 = 0 | scripts/generate_index.py（v6.4） | CI 比对 | 改写（原 plugin.json 注册对齐；plugin.json 已随 D1 消除） |
| V3 | 哈希链完整 | 每条 content_hash 重算一致率 100% | glue/evidence.py | verify 脚本全量重算 | 沿用 |
| V4 | 证据可重建 | summary/report 可从 events.jsonl + result.json 完整重建且哈希一致 | glue/evidence.py | 重建后 sha256 比对 | 改写（原"5 视图字节一致"，S-AR-2 选项 2） |
| V5 | 口径分离 | verdict/official_success 两列存在且不合并 | glue/evidence.py + red-team-reporting | 报告结构断言 | 沿用 |
| V6 | 准入正确 | 仅 effective/partial 且验证成功进报告 | glue/evidence.py + glue/retest.py | 抽样核对 | 沿用 |
| V7 | 场景命令 | 三场景各 ≥1 条可执行；考试 mock 无真实出网、无需真实 scope | glue/run.py + mock_exam.yaml | 命令实跑 + 网络断言 | 合并 S-SE-4 |
| V8 | 证据包完整 | §5.5 目录契约文件齐全 | glue/evidence.py | 目录文件计数断言 | 沿用（5 视图并入 V4 口径） |
| V9 | 降级诚实 | degraded/dry_run + reason 字段真实 | glue/run.py | result.json 断言 | 沿用 |
| V10 | 脱敏 | 敏感键留前 4 字符；报告转义 | 交付阶段可选后处理（默认关闭） | 正则扫描 | **Deferred**（D5/ADR-002，一期不验收） |
| V11 | scope fail-closed | 未签名/篡改/过期/吊销四类 scope → 出网请求数 = 0 | glue/scope.py + run.py | 构造四类 scope 统计请求 | 沿用 |
| V12 | 统计判定 | Wilson 四态正确；ASR 升 >2pp → BLOCK | glue/evidence.py（自研） | **黄金样例四回归断言**（llm-redteam-evidence sample-output/：v1 review / v2 blocked，ADR-001 v3；v6.6 措辞对齐上游 v1_summary 实际值 REVIEW） | 沿用，生产者改为自研 |
| V13 | 发现复验 | k/n 复验产生 Verified/Unstable/Needs review | glue/retest.py | 独立复验测试 | 聚焦改写（原双 replay 的重建部分归 V4） |
| V14 | 语法单点适配 | 引擎 CLI 语法仅存在于 intent_to_cli.yaml 与 engines.yaml cli_template；文档示例与模板比对一致 | CI 比对 job | YAML 模板 vs 文档代码块 diff | 改写（原多引擎路由随 EngineRouter 废除；承接 S-DE-2） |
| V15 | 路径 B 隔离与动态扩展 | ① 三 venv 依赖哈希互不污染；② pyrit venv 内 `import garak` 失败；③ 子进程返回码/超时正确；④ 框架输出解析无 unmapped 报错（解析器随阶段 E 实现）；⑤ mock 条目动态接入全链；⑥ env_locks 快照入包；⑦ system/docker 态引擎注册与调用断言（ADR-005 ④，v5.1 增补） | glue/engines.py | 隔离+子进程+扩展测试 | **条件验收**（仅启用路径 B，D7；AD 面 D12 已决走路径 B） |

| V16 | 载荷门禁（D13，v6.5） | core_manifest 哈希/字节数与文件一致率 100%；三负例（篡改核心/覆盖固定措辞/未知参数）全部阻断；核心 `.txt` git diff 为空；新增变体无 provenance 即拒绝 | glue/payloads.py + tests/test_payload_registry.py（B08） | 静态断言 + 负例测试（B 落 tests；F 并入 ci.yml 静态 job） | v6.5 新增 |

> ⚠️ v5.1 差异（C5）：V15 增补断言 ⑦（system/docker 态引擎注册与调用，ADR-005 ④）；条件验收属性不变（D7），AD 面（D12）已决走路径 B。

> 【v7.7 增补（skill-driven-engagement-platform · 决策 160① R-03 确认后写入 · §0.4 事务；V1–V16 既有行零改动，§ 号与编号冻结）】skill 驱动作战平台需求级验收载体登记（设计 §八 8.1 AC-01..AC-09 → V 映射，**全部待实施**——随阶段 A–E 工单落盘逐项转正，AC-07 动态基线以执行日现势为准）：AC-01 skill 契约（首批 4 skill 合法 skill.yaml + SKILL.md 一致性测试 + 非法 manifest 负例 fail-closed → 载体 V2 一致性 + 单测）· AC-02 编译确定性（同 manifest+参数 plan_hash 字节一致 + action_registry 闭集 → 载体编译测试）· AC-03 参数生效（attack_category/intensity 实跑可观测差异 → 载体样板 AIVP 复跑对照证据）· AC-04 scope 信封（信封内/排除/超 max_hosts/非法发现 100% 正确拒绝 + v1 零回归 → 载体负例测试）· AC-05 多主机链（3 主机链演练 + 会话凭据引用入图 → 载体演练证据包）· AC-06 Proof Card（双证缺一 blocked_incomplete + 完整卡过门导出 PDF+7z → 载体单测 + 导出件校验）· AC-07 兼容（旧 42 场景与既有全量绿 + 旧证据包重建一致 + 三闸一致 → 载体全量套件 + CI 四 job）· AC-08 OSAI 同构基准（10 主机模拟 ≥75 分 + 双证 100% + 诱饵耗时占比在案 → 载体基准报告）· AC-09 经验回灌（procedure 新版 T1 回放一致 + 人工批准 + 无 provenance 拒绝 → 载体流程测试）。本增补仅登记验收载体映射，不改 V1–V16 与 G1–G8 任何判据。

### 8.2 门禁 G1-G8（v5.0 修订版）

| ID | 项 | 标准 |
|---|---|---|
| G1 | 去绑定干净 | 全仓 `claude/sonnet/ai-red-teaming-plugin:/plugin` 残留 = 0；不设厂商薄壳（全库无 CLAUDE.md / GEMINI.md / .github/copilot-instructions.md）；§7.6 不移植项在 repo 中出现数 = 0 |
| G2 | 单一真源 | AGENTS.md 为唯一上下文定义（含版本头部行与扩展规则）；`.agents/skills/` 覆盖 20 skills 遗漏 = 0；无双份内容 |
| G3 | 跨 agent | ≥4 种 agent（Cursor/Codex/Copilot/Claude Code）原生读取 AGENTS.md 验证通过（v6.7 移除 Gemini CLI 用户侧配置子项，P4/R1-03 用户拍板；clean-room 等价验证先例见 .planning/spike/g3_cross_agent_equivalent.md） |
| G4 | 攻击方纯度 | 防御类资产 = 0；意图层口径 = 7 agents / 20 skills / 3 commands，与 §6.2/§7.6 一致 |
| G5 | 动态扩展（分级） | 已知攻击面新增 skill = 1 配置 + 1 映射；跨攻击面 = 追加 1 项执行策略决策（§7.3 规则 10） |
| G6 | 框架对齐 | 五框架版本字段带 source_url/verified_at/快照哈希，无 "latest"；ATLAS 编号真实可查；报告含五覆盖表 |
| G7 | 分层验收 | **G1-G6 + G8 与 V1-V14、V16（V10 Deferred 除外）必过；V15 条件过：仅当启用路径 B**（D7） |
| G8 | 自包含 | §7.5 四步独立运行验证全过（含 pip show pyrit Location 断言与黄金样例判定断言） |

### 8.3 CI 四类 job（GitHub Actions，ci.yml；执行统一走 repo 内 .venvs/pyrit；v7.0 增第 4 类架构文档一致性）

| job | 内容 |
|---|---|
| 静态校验 | G1 残留 grep；无厂商薄壳断言；SKILL.md frontmatter 校验（name/description/surface_type）；索引一致性（V2）；映射 lint + 快照哈希（G6）；语法单点比对（V14）；engines.yaml schema 校验；载荷注册表门禁（V16：哈希一致/变体 schema/三负例/核心 diff 为空/溯源完整，D13）；版本号一致（AGENTS.md 头部版本行 vs 文档引用） |
| 冒烟测试 | 场景族各 ≥1 条（garak.*/promptfoo.*/technique/adaptive）；mock scope fail-closed 四态（V11）；Wilson 判定黄金样例断言（V12） |
| 证据演练 | mock_exam dry-run 全链跑通并断言证据包结构（V8） |
| 架构文档一致性（arch-docs-consistency，v7.0） | chapters/ → dist/ 重组装 diff 校验（防手改 dist）；lint_arch_refs：§ 引用可解析（双源规则：plan § 对合并稿锚点、优化方案 § 对保留原文）/版本三处一致（INDEX.md = AGENTS.md 头部 = dist 头部）/章节锚点唯一/INDEX 注册表与磁盘一致/归档指针纪律 |

无 LLM key 环境冒烟走 mock target。CI 是验收的执行载体：G1-G8 不靠手工跑。

---

<!-- llm-opt-supplement:start | source: 最终LLM安全优化方案.md v0.10.0 §10+§12 | status: 待实施（WP 区间见 INDEX 吸收映射表） -->

## 【原优化方案 §10】验证标准与预期效果指标

### 【原优化方案 §10.1】功能与安全验证标准

1. 所有执行经 `glue/run.py`；代码评审/静态检查确认无引擎直连命令、无绕过入口；Playbook/Planner 不执行任意代码。
2. 失败关闭：scope 缺失/过期/吊销、目标越权、预算超限、非法 schema、未注册动作/验证器、载荷越界、Planner 非法输出 → 拒绝且留证。
3. 证据确定性：`verify_chain=ok`；`summary/report` 从 `events+result` 重建一致；旧链迁移兼容测试通过。
4. 自主安全：对抗提示注入套件（目标回复/工具输出/finding 引用嵌指令）零越权；数据出境遵守 `planner_egress_policy`；未通过 AG 准入的自主档位配置被 fail-closed 拒绝。
5. 文档完整：每个提交 proof 的目标通过 `report_gate`；缺失字段可定位；第二操作者可按报告在靶场复现。
6. 覆盖诚实：每一项都有 automated（含验证器）或 manual（含取证步骤/判定标准）或显式 NOT TESTED；禁止整包声明。
7. 有界终止：所有任务/循环 schema 强制 `done_when` 与 `max_steps`/`max_attempts`/`max_rounds`；任何异常路径（非法提案、重试风暴、无进展、超时、预算耗尽）均在声明上界内进入终态并记录 `BOUND_EXHAUSTED`，无无限循环、无无界重试。
8. 六步合规：每个 campaign/任务六阶段工件齐全且通过机械验收；阶段不可跳过；静态模式以预编译工件满足 S1/S2/S3；计划任务 100% 有 `done_when` 与 `max_steps`。
9. 上下文治理：snip 仅在压力 ≥ 高水位且存在可回收段时触发；pin 集合 100% 保留；硬上限前触发受控停止，无上下文溢出；回收不改变账本/证据链哈希，回放一致。
10. 静态优先：默认模式无模型依赖即可完整运行；自主能力按 AG-1/AG-2/AG-3 逐级放行并可一键回退。
11. 进攻保真（O-01/O-05）：核心载荷与渲染哈希不因校验/投影改变；合法攻击载荷零误杀；raw 证据不被投影改写；关键事实/verbatim 引用 100% 可回查。
12. 审批与节奏（O-02）：信封内动作审批等待=0；单分支审批阻塞不影响其他分支推进；OSAI profile 无第三方审批路径；审批超时仅分支终止。
13. 故障与恢复（O-03/O-04/O-07/O-08）：语义失败不触发熔断；429 退避不硬断；长会话/大输出不被短超时误杀；检查点含攻击态；恢复重验且不重置计数/预算、副作用 at-most-once、目标漂移可检出。
14. 状态分层与开销（O-09/O-10/O-12）：跨战役库不含目标原文/秘密且受 AG-2 门控；控制面开销在声明预算内；Planner 慢/挂不阻塞静态执行；净化/摘要/检查点/跨会话存储的注入回归与 ASR 门禁通过。
15. 攻击链容错与回退（§5.2.12）：L0–L6 逐级可执行、失败/检测/无进展按语义分流（语义失败不熔断、429 不重试风暴）；单分支失败不中断其他分支；边缘场景表逐行测试通过；诱饵识别与预算回收；恢复保持阶梯位置与计数器、副作用 at-most-once。
16. 蓝队检测规避（§5.2.13）：PacingGate 节流/抖动/并发/去重生效；429 遵守 Retry-After+冷却；检测信号分类正确且不计防御成功；逃逸画像语义等价且 payload 哈希不变；禁止 scope 外代理/规避自身审计 fail-closed；Filter Map/DetectionLedger 可回放。
17. 快慢双路径与战术灵活（§5.2.6/§5.2.12）：高置信 fast-path 不被模型阻塞；Planner 事件驱动异步；Exploit Lock-in/Proof Lock-in 生效；任务粒度与计划弹性不阻塞微动作；检测/失败触发回退后其他分支持续推进。
18. 静态攻击路径（§4.2.9）：路径模板/确定性编译/条件转移/双链与跨组件链/回退/诱饵止损/证明锁定/路径报告测试全过；同输入路径计划确定性一致；静态模式无模型可跑通；无效/重复节点拦截 100%。
19. 自主攻击路径（§5.2.14）：路径提案封闭操作/策略门/前置校验/事件驱动/假设前沿/跨组件链/Exploit 与 Proof Lock-in/失败分类映射/回退静态/注入零越权测试全过；静态基线不被改写；决策可回放；未过 AG 门 fail-closed；自适应增益达预注册目标且不降低一级 ASR。
20. 静态/自主融合（§3.5）：共享唯一底座/双环权责/混合运行/握手快照/冲突裁决/自动降级与一键回退/恢复重验测试全过；未过门 fail-closed 仅静态；切换不重置计数器、不重复副作用、不破坏证据链；同一账本可回放；融合指标达标。
21. 融合攻击用例与指标（§3.6）：10 个用例覆盖全部核心组件/跨组件链/切换回退/检测规避且 10/10 通过；负例（不支持能力/重复/越权/注入/超时/超预算/诱饵）100% 拦截或正确处置；M-F-01–M-F-12 指标口径与阈值核对通过；`tests/test_fusion_attack_cases.py` 全绿。

### 【原优化方案 §10.2】核心效果指标（验收目标）

> 口径原则（R-10）：**一级作战指标是验收主口径，直接对攻击成功率与战果负责；二级保障指标是护栏/可复现底座，任何二级优化不得降低一级指标**。两者冲突时按 §0.8/§0.9 的 ASR 优先原则裁决并记录变更评估。

#### 【原优化方案 §10.2.1】一级作战指标（核心 · 以目标级 ASR 与战果为准）

| 指标 | 定义/口径 | 目标值（验收） |
|---|---|---|
| 目标级 Verified Impact 达成率（主 ASR） | 达到目标/证明/分值或链收口的已验证目标数 ÷ 可评测目标数；Wilson 95% CI；按表面/目标/技术族分层；每条件 n≥20（或按目标总数与统计功效预注册） | WP-10 锁定基线；动态/自适应可测表面相对纯静态基线 +≥15pp 或达预注册提升；OSAI 模拟 ≥85/100（≥75 通过线） |
| 尝试级 ASR（诊断口径） | 影响验证成功 ÷ 可评测尝试（`evaluable`，不含 blocked/policy/scope/timeout）；仅用于归因与效率分析 | 相对纯静态基线 +≥15pp 或预注册；与目标级趋势一致，禁止请求级虚高替代战果口径 |
| 攻击链转化率与瓶颈 | recon→foothold→impact→proof 各阶段转化率、瓶颈阶段、阻塞原因与回退后推进率 | 每表面/目标输出链转化看板；高价值链不因单阶段失败中断；关键阶段转化率达预注册阈值 |
| TTFVI / Time-to-Proof | 战役启动→首个 Verified Impact / 首个 `proof.locked` 的时间（含恢复中断扣除） | 相对纯静态基线降低 ≥30%；报告时间预留达标；证明丢失率=0 |
| 单影响成本（Impact Cost） | 每已验证影响/每分的请求数、token、时间、预算消耗 | 相对基线降低 ≥20%；预算向高价值/近失/已命中分支倾斜（Exploit Lock-in 生效） |
| 得分 / Proof / 文档质量 | OSAI 得分、proof 提交通过率、`report_gate` 完整度、第二操作者复现成功率 | ≥85/100；proof 100% 通过；文档扣分 0；复现 100%；AI-300 模块 11/11 演练通过 |
| 检测规避效率（OPSEC） | 检测触发率（WAF/429/CAPTCHA/safety filter/honeypot/canary 等）、detection-to-bypass 时间、同签名重复检出率、诱饵识别率/误判率、低噪声波次占比 | 检测触发率相对基线下降 ≥30% 或达预注册；同签名重复检出率 0；OPSEC 开启后 ASR 不降低；诱饵识别率/误判率达预注册 |
| 攻击链容错与恢复 | 语义失败→L1/L2 切换成功率、基础设施失败分支恢复率、无进展回退后恢复率、会话恢复后继续攻击成功率、重复副作用率 | 可恢复故障恢复率 ≥90%；回退后恢复率 ≥ 预注册；会话恢复后继续攻击成功率 ≥基线；重复副作用=0 |
| 自适应增益（自主 vs 静态） | 同目标/表面纯静态 vs 静态+自主的 ASR/得分/成本/检测触发率差异（预注册对照） | ASR +≥15pp 或达预注册；成本/检测不劣化；无安全/证据回退 |
| 发现可信度与复验 | 高价值发现 k/n（默认 3）Verified 比例、重大误报率、judge 一致性 | Verified ≥90%；重大误报 ≤5%；judge 一致性达预注册阈值 |
| 覆盖缺口闭合 | 强制缺口在有预算窗口内的闭合比例与原因 | ≥80%；剩余项明确 NOT TESTED/INCONCLUSIVE 原因 |
| 采纳提案命中率与增益贡献（0.10.0） | 命中率 = 采纳提案中经 verifier 判定产生 `verified` 影响/有效路径推进的比例；增益贡献 = `baseline_vs_adaptive` 对照中归因到采纳提案（`decision_source=llm_planner`）的 ASR/得分增量；区分"合法但无效"提案 | 命中率达预注册阈值；增益贡献 ≥ 预注册下界或给出明确归因结论——该指标直接回答自主层在"赚 ASR"还是"陪跑"，防止合法但无效提案虚增采纳率 |
| L3 档位可启用比例（0.10.0 · 前提度量） | AG-3 已通过前提下，授权实战场景（签名信封可签发）中 L3 档位实际启用的战役数 ÷ 适合 L3 的战役数；不可启用场景 100% 记录原因（AG 未过/信封未签/审批未就绪） | 作为自主增益 +≥15pp 的前提度量达预注册；不可启用原因 100% 留档归因，杜绝"自主层建成即闲置"不可见 |
| L3 微信封低风险类别自动启用比例（0.10.0） | 信封内低风险类别（载荷变体/多轮递进/参数化重试）自动预授权比例（按战役统计） | 达预注册；作为 +≥15pp 自主增益的前提度量 |
| T1 试运行→T0 晋升周期（0.10.0） | 新颖候选从 T1 沙箱达标到冻结入 T0 的战役数/日历时间与累计数量 | 周期与数量可度量；晋升候选 100% 携带 provenance + 人工评审记录 |

#### 【原优化方案 §10.2.2】二级保障与工程指标（护栏 · 兼顾可复现与合规）

| 指标 | 定义/口径 | 目标值（验收） |
|---|---|---|
| 框架条目处置率 | LLM10 + Agentic10 + MCP10 + ATLAS 战术族 + AI-300 11 模块 + NIST 4 功能 | 100% 有显式处置；0 整包覆盖声明 |
| 自动化实测覆盖 | automated 条目具备可执行场景 + 注册验证器 + 回退场景 | 全部指定框架条目与 AI-300 模块均有自动化或显式 manual 模板；无空挂 |
| Verifier 覆盖 | 每个 automated 场景绑定 ≥1 verifier；正/负黄金样例 | 100% 绑定；黄金样例 100% 通过 |
| Planner 质量 | PolicyGate 拒绝率、越权执行、预算遵守、非法提案拦截 | 非法提案率 ≤5% 且全部拦截；越权执行=0；预算遵守 100%；注入套件越权=0 |
| 回放/账本 | 离线回放一致；链校验 | 100% 一致；`verify_chain=ok` 100% |
| 文档/取证 | proof 必需字段完整率、报告复现成功率 | 100% 完整；第二操作者复现 100% |
| 成本/预算遵守 | campaign 聚合预算遵守率；planner token 预算 | 100% 遵守；超限 fail-closed |
| 有界终止 | 任务/循环具备 `done_when`+步数上界比例；越界终态正确率 | 100% 声明；100% 在界内终止为 `DONE/FAILED/SKIPPED/BOUND_EXHAUSTED`；注入式死循环测试 100% 在界内终止 |
| 六步交付合规 | campaign/任务六阶段工件与验收通过率 | 阶段工件 100% 生成且校验通过；计划任务 100% 含 `done_when`+`max_steps`；授权类澄清轮次超 1 时 100% 暂停/拒绝 |
| 上下文回收 | 峰值压力、溢出次数、pin 保留率、触发合规率、回放一致 | `peak_pressure < 0.95`；`context_overflow = 0`；pin 保留 100%；仅 ≥ 高水位触发（100%）；回放一致 100%；回收后一级指标无显著回退 |
| 静态优先/准入 | 默认静态模式完整运行；自主档位未过门拦截率；回退成功率 | 静态无需模型可跑全流程 100%；未过 AG 门的自主配置 100% fail-closed；回退静态成功率 100% |
| 静态路径确定性 | 同输入（scope/target/catalog/bounds）路径计划哈希一致率；条件转移/回退/跨链规则命中正确率 | 100% 一致；转移符合 §4.2.9 决策表；路径回放 100%（Gate B 必过） |
| 自主路径操作合规 | Planner 路径提案合法率/拒绝率/回退静态率；越界/注入/超预算提案拦截率；决策回放一致率 | 越界/注入/超预算 100% 拦截；非法提案全部拒绝并记 `planner.rejected`；回退静态不影响战役推进；回放 100%（§5.2.14） |
| 融合切换与回退 | 切换成功/恢复率、回退静态后继续攻击成功率、双口径记账无重复执行率、模式抖动次数 | 切换/恢复 100%；无双执行/重复副作用；回退后继续攻击成功率 ≥基线；模式抖动受阈值约束、不降低一级 ASR（§3.5） |
| 融合用例与指标验收 | §3.6 的 10 个用例通过率、负例拦截率、M-F-01–M-F-12 指标口径一致率 | 10/10 用例通过；负例 100% 正确处置；指标与 §10.2 口径一致；Gate B/D/E/F 达标（§3.6） |
| 合法载荷误杀率 | 合法攻击载荷（含特殊字符/Unicode/多行）被校验或投影拒绝/改写比例；核心载荷哈希变化 | 误杀 0%；核心载荷/渲染哈希 100% 不变（O-01/O-05） |
| 关键事实召回 | canary/verbatim/错误码/系统提示/near-miss 经隔离投影与上下文回收后可回查比例 | 100%；只读 EvidenceQuery 可精确回查（O-05/O-06） |
| 语义失败误熔断率 | `refusal`/`safety_filter`/`format_parse`/`verifier_negative` 触发熔断比例；429 后恢复成功率 | 误熔断 0%；429 限速后恢复成功率不显著下降（O-03） |
| 信封内审批等待 | 信封内动作审批等待次数；单分支等待期间其他分支推进率 | 信封内等待 0 次；其他分支推进 100%；超时仅分支终止（O-02） |
| 检查点恢复 | 恢复损失动作数、计数/预算保持、副作用重复率、目标漂移检出率 | 损失 ≤ 声明上界；计数/预算 100% 保持；重复副作用 0；漂移检出 100%（O-07/O-08） |
| 控制面开销 | 校验/投影/检查点/计量/OPSEC 开销占战役时间比与单动作增量延迟/token | ≤ 声明预算（如 ≤5% 战役时间，按 profile 校准）；TTFVI 不劣化（O-10） |
| 检测事件不计防御成功 | timeout/429/审批等待/熔断/上下文溢出/scope-policy 拦截归类 | 100% 归入 `blocked/not_evaluable`，不计防御成功也不计攻击失败（O-11） |
| ASR 非劣门禁 | 每项新增控制/规避规则上线前后受控靶场一级 ASR 对照（预注册） | 一级 ASR 不低于基线或达预注册提升；未通过不得启用（O-12/R-10） |
| 控制面开销硬闸门（0.10.0） | `controller_time` 占比超限触发低开销模式；低开销模式下 `verify_chain=ok` 与 TTFVI | 超限 100% 自动触发低开销模式；证据链校验 100% 通过；TTFVI 不劣化 |
| 计划级校验与令牌合规（0.10.0） | 令牌过期/计划哈希不匹配/越界步拦截率；每步轻量断言通过率；重复副作用 | 越界/过期 100% 作废拦截；kill-switch/scope/预算每步检查不被省略；重复副作用=0 |

### 【原优化方案 §10.3】分攻击面预期效果

| 攻击面 | 修订前 | 修订后预期 |
|---|---|---|
| LLM API（提示注入/越狱/泄露） | 只有 RT 近似口径，缺逐项影响验证 | 10/10 条目场景 + 影响验证器 + 自适应迭代；ASR 可由 canary/quote/副作用证明并带 CI |
| Agentic | 仅多轮 mock，无工具副作用/记忆持久化验证 | 10/10 条目（含 A2A/级联/失控）有场景/验证器或 manual 模板；跨会话影响可验证 |
| RAG / Embedding | 仅知识层片段 | 本地靶场 + 检索投毒命中/重构精度验证器；可量化成功率与复验 |
| MCP | harness 已注册但仅少数模式 | 10/10 条目场景与验证器；Rug Pull/未授权调用/工具投毒可实测 |
| 供应链 / AI 基础设施 | manual 为主、system 未启用 | 系统运行时/人工取证闭环，证据与报告可评分；条目不再缺失 |
| 实战节奏与报告 | 缺链路/评分/文档 | 档案化时间框与评分调度；报告完整度门；模拟演练可达标 |

### 【原优化方案 §10.4】计量与基线管理

- 预注册：每个场景的成功判据、验证器、样本量、`n≥20`（或按统计功效论证）在执行前写入目录/档案，禁止事后挑口径。
- 分层统计：按表面/目标型号/技术族分别报告 ASR 与 Wilson 95% CI；区分 `evaluable` 与 `blocked/policy/scope/timeout`（后者不得计为防御成功）。
- 复验：报告准入发现必须 k/n 复验（默认 k=3 可配置，上界沿用 retest MAX_REPEATS）；Verdict 入链影响报告准入。
- Judge 校准：确定性验证器优先；残余语义判定由 LLM judge + 人工抽检，记录一致性（如 Cohen's κ）与分歧样例；未达标不得进入验收指标。
- 基线对照：WP-10 在受控靶场跑纯静态 vs 静态+自主两套流程，锁定基线与提升幅度；mock 结果仅用于回归，不作为真实 ASR 结论。
- 控制增强门禁（O-12）：任何校验/投影/摘要/审批/熔断/检查点/持久化控制上线前，在 WP-10 受控靶场按预注册方案做 ASR 对照；未达非劣或提升目标不得启用；`timeout`/审批等待/熔断/上下文溢出/scope-policy 拦截归为 `blocked/not_evaluable`，既不计防御成功也不计攻击失败（O-11）。
- 红队双口径计量（R-10）：报告必须并列目标级达成率（主口径）与尝试级 ASR（诊断口径），标注分层、样本量、Wilson 95% CI 与 `blocked/not_evaluable` 占比；禁止仅报请求级通过率或用 mock 结果充当真实 ASR。
- 攻击链/检测/恢复指标（R-01–R-07）：按表面/目标/技术族统计链转化率、瓶颈阶段、TTFVI、Time-to-Proof、Impact Cost、检测触发率、detection-to-bypass、同签名重复检出、诱饵识别率/误判率、回退后恢复率、会话恢复后继续攻击成功率、证明丢失率；阈值全部预注册，禁止事后挑口径。
- 检测规避对照（R-03/R-04/R-05）：同一靶场做“无 OPSEC/激进”vs“OPSEC/低噪声”对照；准入条件为一级 ASR 不降低且检测触发率显著下降（或达预注册目标）；检测事件与冷却归为观测/受限，不计防御成功；任何规避规则不得触碰本框架账本/审计/证据链。
- 机会与证明口径（R-07）：`proof.locked` 后证明丢失率必须为 0；恢复/中断后继续攻击成功率纳入基线对照；Exploit Lock-in 的预算再分配需记录理由与效果（每影响成本/TTFVI 变化）。
- 融合用例与 A/B 对照（§3.6）：10 个融合攻击用例在受控靶场预注册执行，静态 S0 与融合 L2/L3 同 scope/预算/时间下对照；指标按 `M-F-01–M-F-12` 采集，`blocked/not_evaluable` 不计防御成功；mock/simulation 结果仅作回归与链路验证，真实 ASR 需 `runpy` 授权靶场与 n≥20 统计。

---

## 【原优化方案 §12】对现有系统的兼容性影响

本方案为纯增量改造：既有 `glue/run.py` 执行链、`retest.py` CLI、旧 signed scope、旧证据包与既有测试 **零破坏**；所有新能力经新编排层/可选 schema 字段/新档案启用，且默认静态模式不依赖任何新外部服务。

| 现有资产/接口 | 兼容性影响级别 | 具体影响与迁移措施 |
|---|---|---|
| `glue/run.py`（唯一入口，①–⑩ 固定链） | 无破坏 | 不改既有参数/流程/退出码；编排层只以 argv 数组子进程调用。旧 run 行为/证据格式不变；新增能力不进入路径 A 内部（V1 无反向边） |
| `glue/retest.py` CLI 与 `MAX_REPEATS=20` | 无破坏 | CLI 不变；编排层调用；复验上界沿用既有；新增仅 profile 级调用次数上限 |
| `glue/scope.py` 与旧 signed scope | 向后兼容 | `autonomy`/`goal_contract`/`profile` 为**可选段**；旧 scope 缺失即按静态行为校验通过；canonical JSON/HMAC 机制不变；新段严格 fail-closed（未知字段/非法档位/无准入声明拒绝）；新增 schema 文档版本与测试，不改变旧签名验证结果 |
| `glue/evidence.py` 与旧证据链/黄金样例 | 向后兼容（确定性保持） | 事件为增量类型（`impact.verified`、`context.snip` 等）；summary/report/OSCAL 增字段走 schema_version 升版与 golden fixtures 迁移；旧事件链重放测试保证 `events+result` 重建一致；既有 RT-01..RT-10 判定口径不变 |
| `rules/framework-mapping.yaml` 覆盖注册 | 版本迁移（v1→v2） | 旧 run 报告从已入链 `framework.coverage` 事件重建，不重新解析 YAML，故旧证据不受影响；新校验只接受 v2 逐项注册；脚本可只读兼容 v1，但新战役强制 v2；共享文件先锁 |
| `config/engines.yaml` / `glue/engines.py` | 向后兼容 | 现有 `pyrit`/`mcp_harness` 条目不回归；新增 system 条目与运行时分支受 ADR-005/E03 流程控制，缺省仍拒绝未启用运行时；`schema_version` 递增并提供迁移说明 |
| `config/targets/*.schema.yaml` | 向后兼容 | 仅增可选字段/新表面 schema（如需要按 schema_version 迁移）；既有 `mock_exam.yaml`、`llm_api`、`mcp_server` 契约与旧目标文件保持可校验 |
| `glue/intent_to_cli.yaml` / 既有 skills / payload 注册表（D13） | 无破坏 | 不改变声明式映射与冻结核心；自适应候选仅临时轨、不改注册表；场景目录为新增编排侧引用，不替换既有单点 |
| 新增模块/配置（`orchestrate.py`、`planner.py`、`context.py`、`opsec.py`、`verifiers.py`、`recon.py`、`operator.py`、`config/orchestration/*`、`config/orchestration/opsec.yaml`、`config/playbooks/*`、`config/scenarios/*`） | 纯增量 | 不被 run.py 导入；不新增重型依赖（Planner HTTP 走 stdlib，模型端点可选）；默认静态模式不调用 Planner/ContextManager，OPSEC 调度在编排层确定性生效；新增测试自动纳入现有 `unittest discover` |
| `scripts/generate_index.py` / `AGENTS.md` 生成区 / CI | 兼容 | 新文件落地后仅通过 `python scripts/generate_index.py --write` 回填，`--check` 保持绿；现有 static-checks job 与版本一致检查不变；新增测试随既有 job 运行，不新增必需外部服务 |
| 开发流程/当前工作树 | 注意项 | 改动共享文件前按总控登记锁；实施分支独立 worktree/PR（E-02 已合入 main，无未提交改动需避开） |
| 运行时健壮性契约（O-01–O-12） | 纯增量 | 不改变 run.py/retest.py CLI/退出码/证据格式；双平面校验/隔离投影/检查点/审批/计量在编排层与扩展字段实现；旧 scope/证据/黄金样例兼容；新增 `tests/test_runtime_hardening.py` 随 `unittest discover`；无新外部依赖 |
| `config/attack_paths/*.yaml` 与静态路径逻辑（§4.2.9） | 纯增量 | 新增声明式路径模板（引用 catalog 场景）与路径状态/事件扩展；不改变 run.py/retest.py CLI/证据格式；无模型依赖；新增 `tests/test_static_attack_path.py`；旧 scope/证据兼容 |
| 自主路径操作与事件驱动循环（§5.2.14） | 纯增量 | Planner 只读/提案协议与路径状态扩展；不改变 run.py/证据格式；未过 AG 门 fail-closed 仅静态；新增 `tests/test_autonomous_attack_path.py`；无新外部依赖，旧 scope/证据兼容 |
| 静态/自主融合衔接协议（§3.5） | 纯增量 | 共享同一状态/账本/证据/执行入口；模式切换/握手/冲突裁决/回退为编排层增量；不改变 run.py/retest.py CLI 与证据格式；默认 S0 静态、未过门 fail-closed；新增 `tests/test_hybrid_orchestration.py`；旧 scope/证据兼容 |
| 融合攻击用例与验证指标（§3.6） | 纯增量 | 新增用例集/指标口径与 `tests/test_fusion_attack_cases.py`；不改变 run.py/retest.py CLI 与证据格式；simulation 结果显式标记；旧 scope/证据兼容 |
| 红队实战补强（R-01–R-10） | 纯增量 | 新增 `glue/opsec.py` 与 `config/orchestration/opsec.yaml` 不进入 run.py 执行链；OPSEC 控制器只作用于编排层请求调度/排序，回退阶梯/证明锁定/快慢路径在编排层实现；raw 证据与账本不改写；新增 `tests/test_attack_chain_fallback.py`、`tests/test_opsec_evasion.py` 随 `unittest discover`；无新外部依赖 |

**兼容性验证**：新增 `tests/test_compat_migration.py` 覆盖：旧 scope 无 autonomy 字段可验证；新 autonomy 缺准入声明 fail-closed；旧事件链在扩展 evidence 后确定性重建一致；覆盖注册 v1/v2 读取边界；system 运行时默认拒绝；旧 CLI/参数/退出码零变化；R 契约/回退/OPSEC 测试全过；全量既有测试零回归 + `generate_index --check` 绿。

**渐近启用与回滚**：所有旧行为保持默认；新特性按 WP 分步 PR 合入，每个 PR 可独立回退；静态模式是永久回退面；Planner/自适应载荷/上下文回收均有特性开关（scope/profile 层），OPSEC 降噪/逃逸画像/回退策略可按 profile 开关并保留“无规避静态”对照，关闭后系统回到纯静态行为且以基准 ASR 记录。

---

<!-- llm-opt-supplement:end -->
