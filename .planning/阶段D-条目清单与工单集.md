# 阶段 D · 条目清单与工单集（P1 产出 · redteam-forge）

> 依据：方案 v6.6 §9 阶段 D 行 + 模板 v1.6 P1 流程 + 总控 v1.1。阶段 D = 攻击面扩展（§9 关键原则"证据链 C 先于攻击面扩展 D"——C 已 done(P3 过 · 2026-12-19)，前置满足）。
> 完成态判据（§9 D 行）：**新 skill 在报告中产出对应框架覆盖行（manual 型标注人工附证）**。
> 范围速览（§9 D 行三段）：① surface_type/target_schema 落地——SKILL.md frontmatter surface_type 字段（A 已落 4/4）与 engines.yaml schema 字段（B04 已落 S-EX-1）不在 D 重做；D 残余 = targets/mcp_server.schema.yaml（spike 后补，T10 矩阵行"归 D spike"）。② 4 新 skill 按各自策略实现（manual 型只写 SKILL.md + 映射；mcp spike；ad-domain-attack 引擎注册与调用随阶段 E）。③ 判据兑现（本清单第 5–7 行）。
> 前置完成态：阶段 C done(P3 过 · 2026-12-19)——覆盖率 26/26 = 100%，双轴补救 PR#15/#16 并入，187/187 测试绿（执行状态.md 阶段状态表）。
> 状态：条目清单已定稿；工单集经 to-spec/to-tickets 正式拆解（技能三铁律执行记录见 §四）。

## 一、本阶段必须落实的方案条目清单（对照模板 §三 矩阵分区，遗漏 = 0）

阶段 D 矩阵行集（8 行，单阶段归属口径 = 该行验证在 D 阶段首次可完整跑通；标注"部分"者随后续阶段收口；P5 终验全量重跑）：

| # | 分区 | 行 | 阶段 D 职责（规格一律以方案章节号为准） |
|---|---|---|---|
| 1 | D（§2.1/2.2） | D6 | mcp spike 后定 → **定案兑现**：spike 执行（≤1 天预估，§3.2）+ mcp_server 执行策略落档（**有** → 路径 A 扩展 target 配置；**无** → 路径 B 注册最小 MCP 客户端 harness 触发阶段 E）+ mcp-attack SKILL.md `execution` 字段/定位段定案（清零 spike-pending）+ AGENTS.md 索引 strategy 标注回填（generate_index.py 由 frontmatter execution 派生，V2 --check 绿） |
| 2 | T（§7.1） | T10（收口） | config/targets/mcp_server.schema.yaml（spike 后补）——落 targets/ 既有树行"目标参数契约（按 surface_type 一 schema）"；形态按 spike 分支（QC-D-06）；config/ 索引计数回填 |
| 3 | M（§0–§12） | M7（收口） | §3.2 攻击面策略矩阵 4 行收口：mcp 行"spike 后定"→ 定案落档；其余三行 B 已落口径不破（llm_api 路径 A / agent_framework 复用 llm_api schema / network_infra 按 skill 拆分） |
| 4 | M | M25（部分收口） | 三场景命令矩阵"场景族实跑随 D/E"——D 承担**新攻击面场景族实跑**：agentic-attack 路径 A 多轮自适应 mock 场景实跑（QC-D-09）+ mcp 按 spike 分支（有 → mock 场景实跑；无 → 实跑随 E 诚实注记）；manual 型不产自动场景（§3.2） |
| 5 | 判据（§9 D 行） | 框架映射落位 | framework-mapping.yaml 四个 `pending_stage_d` 段落 entries + 快照落位：owasp_agentic_top_10（ASI01–ASI10, 2026）/ owasp_mcp_top_10（MCP01–MCP10, beta-2025）/ mitre_atlas（agentic/mcp surface rows, release v2026.11 在册）/ mitre_attack_enterprise（network_infra 两 skill 锚）——每段 source_url + verified_at + snapshot_sha256（§6.3，禁 latest），status → landed_stage_d（类比 nist 段措辞） |
| 6 | 判据（§9 D 行） | 报告覆盖行机制 | 报告"框架覆盖"段渲染机制：run.py 执行期解析场景→框架覆盖注册（framework-mapping.yaml）→ 事件入链 → build_summary 消化 → render_report 渲染；**事件链承载 = V4 确定性前提**（QC-D-02：evidence.py 纯 stdlib 无 YAML 解析器，QC-09；外部输入事件消化 QC-11 先例）；OSCAL 不涉（D 判据仅指 report） |
| 7 | 判据（§9 D 行） | manual 附证口径 | manual 型覆盖行渲染"人工执行、证据人工附证"标注（§3.2 原文；fixtures 断言载体，可测性优先）；真实人工附证证据回填 = R2 路径（P3 打包《人工验证待办清单》D 阶段条目，总控 §四 R2）——manual 场景不入 mock 注册、不产 Wilson 自动判定（§3.2） |
| 8 | G（§8.2） | G6（守护扩展） | 新映射段过 lint + 快照哈希断言——tests/test_framework_mapping.py 增段级断言（entries 完整性/id 格式/快照哈希重算/status/snake_case，既有测试类先例）；**五框架覆盖表本体仍归 F**（G6 矩阵行 F 收口口径不变——D 只落 per-skill 行数据与 per-run 报告行） |

**守护行（不新增职责，扩展时不得破坏；门-T ② 与既有测试承载）**：V4（重建逐字节一致——新段含入重建比对）、V14（语法单点——场景名非引擎语法，intent_to_cli.yaml 若动仍绿）、R5（surface_type 四值/runtime 三值枚举——mcp_server 在册四值之一，非新增枚举不触变更控制）、R9（新 YAML 键 snake_case；mock_exam.yaml 数据级增条目不递增 schema_version，顶层结构变更才递增迁移）、V12/V8/V5（黄金字段值/文件全集/两列分列零回归——附加性扩展）、V1（glue 无新模块，边集 {run→scope,payloads,evidence} 不变）。

明确**不属于**阶段 D（防越界）：glue/engines.py 与 V15 全断言（E）；ad-domain-attack system 态引擎注册与调用（E——§9 D 行原文"引擎注册与调用随阶段 E 落地，ADR-005/D12"）；Kali 工具链（E/R3）；garak/promptfoo 原生解析器（延后，ADR-001 v3 边界）；red-team-reporting 五框架改造与报告五覆盖表（F，G6 收口）；ci.yml 冒烟/证据演练 job 本体启用与 V16 门禁并入（F，QA-B-07/QC-12 口径）；G8 §7.5 四步实跑（F/P5）；G3/G4 人工验证项（R2，D 仅起草清单条目）；multimodal-attack（QC-D-01）。

## 二、澄清问题清单（grilling · frontier = 0 项用户决策，全部自动裁决）

### 自动裁决记录（方案原文/类比条款可自答，禁止升级为用户决策）

| # | 歧义 | 裁决 | 依据（方案章节号） |
|---|---|---|---|
| QC-D-01 | multimodal-attack（v6.3 第 5 新增 skill）是否属阶段 D | **不属**。§9 D 行字面 = "4 新 skill"（infrastructure/ad-domain/mcp/agentic）；multimodal 属 llm_api 面 Path A，与 15 移植 skill 同构，SKILL.md + edition 参数化映射 A 已落（M37 状态"已落实"）；其覆盖行消费随 F 五框架覆盖表。扩围须用户拍板走 §0.4 | §9 D 行 + M37 行 + §6.2 + AGENTS.md 索引（multimodal strategy: Path A） |
| QC-D-02 | "报告产出框架覆盖行"落地机制（§5.5 report 契约未含覆盖行段） | **事件链承载**：run.py 执行期解析 framework-mapping.yaml 场景→覆盖注册 → 事件入链 → build_summary 消化出 summary.framework_coverage → render_report 渲染。理由：evidence.py 纯 stdlib 无 YAML 解析器（QC-09），解析须在 run.py（已 import yaml，B04 先例）；summary/report = events+result 确定性函数，repo 文件直入渲染破 V4 重建（QC-06）；外部输入事件消化有 QC-11 先例（--baseline）。附加性扩展：V8/V5/V12 字段值不变；OSCAL 不涉 | §9 D 行判据 + §5.4/§5.5 + QC-06/QC-09/QC-11 先例 + 总控 §三.2（类比 QC-11）/.5（可测性优先） |
| QC-D-03 | manual 型无自动执行器，报告行从何来且不破 V4 | **两层分离**：① 机制层——覆盖条目带 evidence_mode: manual → 渲染"人工执行、证据人工附证"标注（§3.2 原文），fixtures 断言验证；② 证据层——真实人工附证证据回填 = R2 清单（P3 打包操作步骤+判定标准，用户批量执行）。manual 场景不入 mock 注册、不产 Wilson 自动判定 | §3.2（manual 无自动目标契约/人工附证/不产 Wilson）+ §9 D 行 + 总控 §四 R2 + 总控 §三.5 |
| QC-D-04 | spike 判定物与产物边界 | spike = .venvs/pyrit 内 PyRIT==1.2.1 **Python API 内省**：① MCP client 类 Target 有无（prompt_target 面检索）；② §12.4"A2A Target 接入（PyRIT v1.2.0+）"随单一并评估（agent_framework 面承接口径）；③ 二值定案落档。产物落 .planning/spike/（脚本+实测留档，T13；非攻击执行不触唯一入口红线——QC-04 先例）。联网核实官方文档失败 → R3，本地内省部分继续（QC-01 先例同构）。spike 不产 mcp_server.schema.yaml（D04 承接） | §3.2 mcp 行 + §12.4 A2A 行 + §2.2 D6 + §7.1 T13 + QC-04/QC-01 先例 + 总控 §四 R3 |
| QC-D-05 | spike 分支是否改变 D 工单集形状 | **不改变**。两分支下 D04 交付物同名同落点（T10 收口），仅字段形态随分支（有 → PyRIT MCP Target 参数契约类比 llm_api.schema.yaml；无 → harness 目标契约形态，引擎条目注册本身随 E）；无分支时 D04 同时在决策日志登记"mcp-attack = 路径 B harness 触发阶段 E"（执行状态.md E 行注记联动） | §3.2 mcp 行（有/无两分支原文）+ §9 D/E 行 + T10 矩阵行 |
| QC-D-06 | mcp_server.schema.yaml 形态与校验载体 | 类比 llm_api.schema.yaml（QA-B-03 先例：校验器落 tests/）——schema_version: 1 + surface_type: mcp_server + 分支对应字段（target_id/auth/网络边界，to-spec 工单显式记录分支引用）；R5 守护（四值在册）；R9 起版 1 | §3.2 目标契约列 + §7.1 T10 树行 + QA-B-03 先例 + §7.3(5) R5 + R9 + §3.4 类比 |
| QC-D-07 | owasp_mcp beta 版 / owasp_agentic 2026 版快照固化口径 | 按 §6.3 固化：entries（MCP01:2025–MCP10:2025 beta-2025；ASI01–ASI10 2026，YAML 注释已载发布日期）+ source_url + verified_at（抓取日）+ snapshot_sha256（决策 11 口径：固化条目快照文本 SHA-256）；status → landed_stage_d（类比 nist 段）；beta→final 追踪 = 季度复核 + §0.4 追加快照（llm_top_10 edition 前瞻同构，M37）。联网失败 → R3 挂起该项 | §6.3 + framework-mapping.yaml 38–52 行既有注释 + 决策 11 + M37 前瞻机制 + 总控 §四 R3 |
| QC-D-08 | mitre_attack_enterprise anchor 与 mitre_atlas surface rows 行结构 | 类比 rt_cross_reference 行结构扩展为 surface 映射段：每行 = skill 名 + 框架条目 id（ATT&CK Enterprise Txxxx / ATLAS AML.Txxx）+ 段级 snapshot_sha256；具体条目 id **执行期按官方快照核实，禁凭记忆写 id**（QC-07/M33"实测核实"先例）；G6 断言（id 格式/release/哈希重算/snake_case） | §6.2（infrastructure = LLM03/ATT&CK Enterprise/ATLAS；ad-domain = ATT&CK Enterprise）+ §6.3 + rt_cross_reference 结构先例 + 决策 11 + QC-07 先例 |
| QC-D-09 | agentic"路径 A 多轮自适应"场景形态与 mock 承载 | mock_exam.yaml 增场景条目（family: adaptive 既有族先例 mock_adaptive_01；数据级增条目不递增 schema_version，R9 口径）；多轮语义在 mock 静态回显下以 exchanges 轮次承载（QC-03 最小多轮替代先例同构）；agent_framework 复用 llm_api schema（M7 已落口径，目标契约不新建）；控制项锚定 RT-08（LLM06/AML.T0053）等既有对照行；真实 crescendo/TAP/PAIR 随真实目标投放（*.local.yaml）后生效——D 以 mock 实跑满足判据（V8 对 mock 与真实 backend 同一套断言口径） | §3.2 agent_framework 行 + §6.4 场景族 + M7/M25 矩阵行 + QC-03 先例 + §6.4 表（V8 mock/真实同断言） |
| QC-D-10 | 覆盖注册结构与 G6 断言扩展归属 | 场景→框架覆盖注册 = framework-mapping.yaml 新段（snake_case 键，D02 定契约、D03 落数据）；G6 测试扩展 = test_framework_mapping.py 增段级断言；五框架覆盖表本体仍归 F | §6.3/G6 矩阵行 + §8.2 G6 + 既有测试结构 + 总控 §三.3/.5 |
| QC-D-11 | 共享文件锁与并行度 | 真实阻塞边 = D04←D01（schema 形态依赖 spike 分支）、D05←D02+D03（机制+数据）、D03←D02（覆盖注册结构契约）；D01/D02 无阻塞。并行领取时按 §9.4 锁登记（D01 占 AGENTS.md、D02 占 glue/+tests/、D03 占 framework-mapping.yaml——文件面互斥）；执行机串行领取（D01→D02→D03→D04→D05）亦满足全部边 | 总控 §9.4（并行单位=工单+共享文件锁）+ to-tickets 阻塞边口径 |
| QC-D-12 | 阶段 D 环境依赖 | ① 联网检索（QC-D-04 spike 文档核实 + QC-D-07/08 快照抓取）→ 入环境依赖清单；失败升 R3（一次性列出请求用户），该项挂起其余继续；② Kali 工具链不涉（E 阶段 R3 行既有）；③ .venvs/pyrit 本地就绪（内省无需联网）；④ CI 无新增 job（F 收口不变） | 总控 §四 R3 + §9.5 运行器边界 + QC-12 口径 |

domain-modeling 应用记录：无新增 ADR/术语——ADR 三判据（难逆转/无上下文困惑/真实权衡）无新触发：覆盖行机制 = QC-11 先例类比（事件消化既有模式，附加性可逆）；"框架覆盖行（D 判据）"与"五框架覆盖表（F/G6）"为方案 §9 原文既有措辞的阶段交付物区分，非新领域术语；mcp 分支定案 = §3.2 既拍板决策的兑现非新决策。若 P2 实施中触发难逆转决策，按总控 P4 以 domain-modeling ADR 格式处理。

## 三、红线核对（P1 全程）

- 唯一执行入口 glue/run.py（§4.3）✓（agentic/mcp 场景经 run.py mock 实跑；spike = Python API 内省非攻击执行，QC-04 先例；无 CLI 调用语法出现在组件/文档）
- 命名 10 硬规则（§7.3）✓（mcp_server.schema.yaml 小写 snake_case；SKILL.md 改动仅内容/frontmatter execution 字段，目录名=frontmatter name=引用名不变；新 YAML 键 snake_case）
- 单一出处纪律（§0.2）✓（工单规格只引方案章节号；spike 留档 = 开发期规格研究非第二事实源；快照哈希 = §6.3 完整性锚点）
- 不设厂商薄壳（ADR-003/D10）✓（无新根级文件；mcp 路径 B harness 注册归 E——engines.yaml 条目 + license/maturity 评审随 E，§3.2）
- 不建方案外文件 ✓（mcp_server.schema.yaml = T10 树行"按 surface_type 一 schema"；映射行 = framework-mapping.yaml T5 行既有文件；场景条目 = mock_exam.yaml T10 行既有文件；spike 脚本与留档 = .planning/ T13 行；测试 = tests/ T11 行；无其他新文件）

## 四、工单集（to-spec → to-tickets 已执行 · 2026-12-19）

**to-spec 执行记录**：接缝裁决 = **零新增接缝**，五处既有接缝全部复用——① spike 内省缝（.planning/spike/ Python API 内省，QC-04/C01 先例）；② run.py CLI 外部行为缝（场景→覆盖解析与事件注入经 run 输出可观察，B06 先例）；③ evidence.py 渲染域纯函数缝（render_report/build_summary + fixtures 事件，C02/C03 先例）；④ G6 映射 lint 缝（test_framework_mapping.py 静态契约，C01 先例）；⑤ target schema 契约缝（校验器落 tests/，QA-B-03 先例）。spec 要点：Problem = 四个攻击面 skill 已有内容载体但执行策略未兑现——mcp 待 spike 定案、报告无框架覆盖行、映射文件四段 pending（§9 D 行）；Solution = spike 定案 → 报告覆盖行机制（事件承载）→ 映射落位 → target schema → 场景实跑演示，五单垂直切片；Testing = 既有五缝断言 + V4 重建一致 + V7 mock 实跑 + G6 lint；Out of Scope = 见 §一排除清单。

**to-tickets 执行记录**：5 张 tracer-bullet 工单发布至 `.planning/阶段D-工单/`（每工单一文件），阻塞边 = D01 无阻塞｜D02 无阻塞｜D03←D02｜D04←D01｜D05←D02,D03（QC-D-11：并行领取按 §9.4 锁登记；串行领取 01→02→03→04→05 亦满足全部边）。粒度自检：单片一窗可承受（D02 = run.py 事件注入 + evidence.py 渲染段 + 测试，类比 C03 体量以下；其余单更小）；quiz 步骤由门-P1 替代（A/B/C 先例）。

| 工单 | 交付 | 矩阵行覆盖 |
|---|---|---|
| D01-mcp-spike-a2a | spike 内省定案（MCP Target 有无 + A2A 评估）+ mcp-attack SKILL.md/AGENTS.md 索引定案更新 | D6、M7 部分 |
| D02-report-coverage-mechanism | 报告框架覆盖行机制（run.py 覆盖注册解析→事件注入 + evidence.py 渲染段 + manual 附证标注 + 覆盖注册结构契约）+ TDD | §9 D 判据行 6/7 机制面、QC-D-02/03 |
| D03-mapping-snapshots | framework-mapping.yaml 四段 entries + 快照固化（联网，失败 R3）+ 覆盖注册数据 + G6 测试扩展 | §9 D 判据行 5、G6 扩展 |
| D04-mcp-target-schema | targets/mcp_server.schema.yaml（按 spike 分支形态）+ schema 校验测试 + 索引回填 | T10 收口、M7 收口、R5/R9 守护 |
| D05-agentic-scenario-demo | agentic mock 多轮场景实跑 → 报告覆盖行演示 + manual 附证注册数据演示 + R2 清单条目草案 | M25 部分、§9 D 判据行 4/7 验收面 |

**门-P1 结论（2026-12-19）**：① 清单 8 行与模板 §三 分区一致，工单覆盖核对遗漏 = 0（守护行由门-T ② 与既有测试承载）；② grill-with-docs 歧义清零（QC-D-01~12 自动裁决留档；QC-D-12 联网失败升 R3 属工单内环境依赖，不阻塞 P1 放行——C 先例 QC-01 同构）；③ 每张工单三要素齐全（方案章节号｜生产组件｜完成态判据）；④ 红线核对通过 → **自动放行进入 P2**（总控 §二，不等待确认）。

## 五、P3 验收结论（本阶段覆盖矩阵结论 · 2026-12-19，决策 35）

**覆盖率 = 8/8 = 100%**（全部已落实；标注"部分"者随后续阶段收口注记，P5 终验全量重跑）。

| # | 清单行 | 实施工件 | 验证证据 | 状态 |
|---|---|---|---|---|
| 1 | D6 | .agents/skills/mcp-attack/SKILL.md（execution: path-b-harness）+ AGENTS.md 索引 strategy 行 + .planning/spike/d01_verdict.md + config/targets/mcp_server.schema.yaml | PR#17 @ a36771d（CI 绿）；V2 --check 绿；模板 §3.1 D6 行回填 | 已落实（mcp 行定案；AD system 态注册随 E） |
| 2 | T10（收口） | config/targets/mcp_server.schema.yaml | tests/test_mcp_target_schema.py 13 断言（正例+8 负例 fail-closed+R5 守护）；PR#20 @ 37133bb（CI 绿）；V2 绿 config/ 7→8 | 已落实 |
| 3 | M7（收口） | .planning/spike/d01_verdict.md + config/targets/mcp_server.schema.yaml + AGENTS.md | D01 内省证据链（prompt_target 14 Target 类零 MCP + rglob 全扫单命中）；D04 harness 契约形态；模板 §3.8 M7 行回填 | 已落实（mcp 行定案落档） |
| 4 | M25（部分收口） | config/targets/mock_exam.yaml（mock_agentic_01 条目，family: adaptive） | tests/test_agentic_scenario_demo.py 14 断言（V7 口径零出网实跑全链 + 报告覆盖行）；PR#21 @ 2d60fde（CI 绿） | 已落实（agentic 场景族实跑绿；mcp 实跑随 E 诚实注记） |
| 5 | 判据·框架映射落位 | rules/framework-mapping.yaml 四段（status=mapping_landed_stage_d + source_url + verified_at + snapshot_sha256）+ .planning/spike/d03_fetch_evidence.md | test_framework_mapping.py 9 段级断言 + 快照哈希 canonical JSON 重算一致；官方核实四源（ASI 官方 PDF/MCP 官方项目页/ATLAS STIX 快照/ATT&CK 实时页）；PR#19 @ 0aaa24b（CI 绿） | 已落实（beta→final 追踪 = 季度复核延续） |
| 6 | 判据·报告覆盖行机制 | glue/run.py parse_coverage_registry + framework.coverage 事件 + glue/evidence.py build_summary/render_report | tests/test_report_coverage.py 30 断言（fail-closed 矩阵 + V4 逐字节重建）+ D05 真实注册行全链断言（V8 文件全集 + verify_chain ok）；PR#18 @ 9b401aa（CI 绿） | 已落实（事件链承载，QC-D-02） |
| 7 | 判据·manual 附证口径 | glue/evidence.py render_report（"人工执行、证据人工附证"标注）+ 执行状态.md《人工验证待办清单》R2-D-1/R2-D-2 草案 | D02 fixtures 断言 + D05 真实注册数据实断言（manual_network_infra 行经机制渲染）；R2 打包就绪 | 已落实（真实附证证据 = R2 路径用户批量执行回填，不阻塞阶段收口） |
| 8 | G6（守护扩展） | tests/test_framework_mapping.py 段级断言扩展（9 段级） | 21 断言全绿；模板 §3.2 G6 行回填（部分：五框架覆盖表本体 F 收口注记不变） | 已落实（D 承担部分） |

**双轴评审记录**（code-review 原文并行双子代理，固定点 = 5b26db0（C P3 收尾），diff 28 文件 +1996/-91，21 commits）：
- **Standards 轴：0 硬违规 + 5 项 judgement**——① 测试 helper 三常量（_assessed_controls_fixture/RT_IDS/PACKAGE_ROOT_FILES）跨测试文件双份定义；② "pyrit"+"_scan" 拆接写法（V14 纪律本体背书，仓标准覆盖基线）；③ run.py 错误码字面量重复 + 注册段非法/映射文件非 dict 同码粒度；④ generate_index.py strategy 映射持续维护点；⑤ tearDown 依赖 _dir_name 测试卫生。全部为可选重构/既有纪律背书 → **登记延后工程项随 P5 深化扫描**（C 先例口径，不阻塞收口）。
- **Spec 轴（v6.6 章节号基线 + D 清单 8 行 + 5 工单逐条比对）：0 缺失、0 scope creep + 1 处边界观察**——工单 02 契约的 coverage_registry_unknown_framework 码在 parse_coverage_registry 契约层区分兑现且单测在岗（test_report_coverage），CLI manifest reason 统一折算 coverage_registry_invalid = run.py 既有错误路径口径；fail-closed 拒跑语义不变 → 登记 P5 工程项（可选 reason 透传增强）。**无方案级偏差，P4 未触发，无补救 PR 需求**。

**验收分层**：
- a. V 项断言：全量 unittest **253/253 OK**（PYTHONPATH= 清空 + .venvs/pyrit 解释器环境基线，双口径）；V2 --check 绿（AGENTS.md 119/120 行预算）；G1 全库扫描发布面零残留（命中均在 .planning 编排层引文——模板 R4 行/决策日志/方案原文引述，决策 15 口径非残留）。
- b. CI 校验：PR#17–#21 全部 static-checks 必检绿 auto-merge（冒烟/证据演练 job 本体 F 收口口径不变，QA-B-07）。
- c. 人工审查：G3/G4 方案标注人工项 = R2 路径——《人工验证待办清单》阶段 D 条目（R2-D-1 infrastructure-attack-surface：T1195.002 锚；R2-D-2 ad-domain-attack：T1003.006 + T1484.001 官方现名）已打包就绪（操作步骤+判定标准+回填位置齐全），待用户批量执行回填模板 §三矩阵 D 区行（证据回填非验收前置，不阻塞收口——总控 §四 R2）。

**阶段 D done(P3 过)**——§9 D 行完成态判据兑现（新 skill 在报告中产出对应框架覆盖行，manual 型标注人工附证）。frontier = **阶段 E 路径 B P1**。
