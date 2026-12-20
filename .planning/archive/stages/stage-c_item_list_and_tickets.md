# 阶段 C · 条目清单与工单集（P1 产出 · redteam-forge）

> 依据：方案 v6.5 §9 阶段 C 行 + 模板 v1.6 P1 流程 + 总控 v1.1。阶段 C = 证据链（关键原则：证据链 C 先于攻击面扩展 D，§9）。
> 完成态判据（§9 C 行）：V3/V4/V8/V12（黄金样例四回归）/V13 可跑；证据包结构断言绿。
> 前置完成态：阶段 B done(P3 过 · 2026-12-18)——覆盖率 31/31 = 100%，双轴补救 PR#10 闭环，100/100 测试绿（执行状态.md 阶段状态表）。
> 状态：条目清单已定稿；工单集经 to-spec/to-tickets 正式拆解（技能三铁律执行记录见 §四）。

## 一、本阶段必须落实的方案条目清单（对照模板 §三 矩阵分区，遗漏 = 0）

阶段 C 矩阵行集（26 行，单阶段归属口径 = 该行验证在 C 阶段首次可完整跑通；标注"部分"者随后续阶段收口；P5 终验全量重跑）：

| 分区 | 行 | 阶段 C 职责（规格一律以方案章节号为准） |
|---|---|---|
| D（§2.1/2.2） | D4 | 证据层自研（ADR-001 v3）落地兑现：glue/evidence.py 六合一单模块存在、零三方依赖、无 vendor/；黄金样例 = V12 断言基准（clean-room 行为规格快照） |
| D | D8 | spike 前置完成：产出《PyRIT→RT-xx 字段映射规格》——glue/evidence.py 适配部分的验收输入 |
| D | D9 | 证据工具依赖方式终局兑现：自研零外部依赖断言（stdlib-only import 面，无外部逃生） |
| V（§8.1） | V1（部分） | glue 边集扩展：run→{scope,payloads,evidence} 单向断言更新（retest.py 独立 CLI 不引入反向边；engines.py 仍不被路径 A import） |
| V | V3 | content_hash 重算一致率 100%（verify 全量重算断言） |
| V | V4 | summary/report 可从 events.jsonl + result.json 重建且哈希一致 |
| V | V5 | verdict/official_success 两列存在且不合并（报告结构断言；red-team-reporting skill 为消费方，A 已移植不改动） |
| V | V6 | 仅 effective/partial 且验证成功进报告（准入过滤断言，联动 V13 复验状态） |
| V | V8 | 证据包 §5.5 契约文件齐全（目录文件计数断言） |
| V | V12 | Wilson 四态正确 + ASR Δ>2pp→BLOCK（黄金样例四回归断言，llm-redteam-evidence sample-output/ v1 approved / v2 blocked） |
| V | V13 | k/n 复验产生 Verified/Unstable/Needs review（独立复验测试） |
| R（§7.3） | R7 | 目录契约三固定（evidence/runs/<run_id>/ 等）+ 违约产物不落盘（V8 结构断言承载） |
| T（§7.1） | T5（补全） | rules/framework-mapping.yaml 补 RT-01–RT-10 ↔ OWASP LLM01-10 ↔ ATLAS ↔ NIST AI RMF 四列对照表（§5.2(3)，A 阶段决策 6"RT-xx 对照表留 C"到期兑现） |
| T | T6（补全） | glue 路径 A 6/6 文件：evidence.py + retest.py 落地（engines.py 仍归 E 不建，D7） |
| T | T11（部分） | tests/ 续增：test_evidence_core / test_evidence_package / test_retest / test_framework_mapping + 黄金样例 fixtures |
| T | T14 | evidence/runs/ .gitkeep 占位落库（内容 gitignore，§7.2） |
| C（§11.4） | C4（部分） | env_locks 按态区分：venv 态（pip freeze + lock 哈希 + registry 快照）入证据包；system/docker 态随 E |
| M（§0–§12） | M6（部分） | 分层总览证据层兑现：PyRIT 场景输出→evidence.py→RT-xx/summary/OSCAL（交付行 F 收口） |
| M | M16 | 证据流：PyRIT→RT-xx 按 spike 规格（garak/promptfoo 原生解析器延后口径不变，ADR-001 v3 边界） |
| M | M17 | spike 3 项：memory 全量导出/字段映射规格/RT-xx 对照表落 framework-mapping.yaml |
| M | M18 | 统计判定伪码逐行实现（n_min→Wilson→四态→基线回归→BLOCK/REVIEW/APPROVE）+ 黄金样例基准 |
| M | M19 | 证据重建 vs 发现复验同名不同义 + 反幻觉规则（verbatim quote/canary/两列分离）落证据层 |
| M | M20 | 证据包目录契约文件全集（scope.signed/manifest/events/result/RT-xx/retest/summary/oscal/env_locks/report） |
| M | M25（部分） | 三场景统计口径能力：考试 Wilson 演示 / CTF k/n 复验 / 合规 OSCAL（命令矩阵本体 B07 已落） |
| M | M29（部分） | 冒烟（V12 黄金样例）/证据演练（V8 结构）两类 job 的测试载体就绪；job 本体 F 收口（QA-B-07 口径不变） |
| M | M33（部分） | RT-xx 对照表每条 ATLAS 映射附带所用 release 版本号（atlas-v2026.11）+ AI RMF 函数/子类别编号固化 |

明确**不属于**阶段 C（防越界）：glue/engines.py 与 V15 全断言（E）、system/docker 态 env_locks（E）、mcp spike 与 config/targets/mcp_server.schema.yaml（D）、agentic/mcp/multimodal 等 D 阶段攻击面扩展、red-team-reporting 五框架改造与报告五覆盖表（F）、ci.yml 冒烟/证据演练 job 本体启用（F，QA-B-07）、G8 §7.5 四步实跑与五步审计（F/P5）、G3/G4 人工验证项（R2）。

## 二、澄清问题清单（grilling · frontier = 0 项用户决策，全部自动裁决）

### 自动裁决记录（方案原文可自答，禁止升级为用户决策）

| # | 歧义 | 裁决 | 依据（方案章节号） |
|---|---|---|---|
| QC-01 | 黄金样例来源 URL 方案未记录（§5.6 仅记名称 llm-redteam-evidence + MIT 已核实） | C01 执行期联网检索定位 repo 并固化 URL + 快照哈希 + provenance；检索失败 → R3 升级用户提供 URL，该项挂起、spike 本地部分（PyRIT 已装 .venvs/pyrit）继续 | §5.6 + §2.1 D4 + §10 风险行"clean-room 只取当次规格快照" + 总控 §四 R3 |
| QC-02 | n_min/tolerance 数值表方案未给（§5.3 伪码引用两参数未赋值） | 以黄金样例行为规格快照为准（README 行为规格 + sample-output/ 四回归数据反推默认表），evidence.py 内置常量并附规格注记；变更走 §0.4 | §5.3 + §2.1 D4（clean-room 行为规格 = 实现规格）+ 总控 §三.1/.5 |
| QC-03 | crescendo×mock target 可能无法完整多轮（§5.2(1) 要求导出 crescendo memory 全量字段） | spike 目标 = memory 字段结构全量导出（非攻击成功）：crescendo 优先实测，不可行则最小多轮场景替代并在规格文档记录替代决策 | §5.2(1) 意图 + 总控 §三.3/.5 |
| QC-04 | spike 是否违反唯一入口红线 | 不违反：红线禁的是"绕过 run.py 直连引擎 CLI 的命令"出现在组件/文档/SKILL.md；spike 用 Python API 内省（pyrit.memory）做开发期规格研究，产出为规格文档非攻击证据；脚本落 .planning/spike/（不入分发面），不出现 CLI 调用语法（V14 口径延续 B04 先例） | §4.3 + §5.2 + §8.1 V14 + §7.1 T13 |
| QC-05 | retest.py 入口形态（并入 run.py 子命令 or 独立 CLI） | 独立 CLI（与 run.py 同模式）；复验经调用 run.py 复跑 k 次（唯一入口红线不破）；V1 允许集口径 = 单向无反向，实际边集在测试中登记（retest 不被 run import 则无边，合规格） | §3.3 + §5.4 + §8.1 V1 + 总控 §三.2/.3 |
| QC-06 | V4 重建的确定性前提（report.md 含时间戳类易变值则字节比对失败） | finalize 产出的 summary.json/report.md 必须为 events.jsonl+result.json 的确定性函数（易变值一律引自事件重放而非实时时钟），rebuild 输出与原件 sha256 逐字节一致断言 | §5.4 + §8.1 V4 校验方法 + 总控 §三.5 可测性优先 |
| QC-07 | framework-mapping.yaml nist_ai_rmf 段注释"pending_stage_f"与 §5.2"对照表落 C"的张力 | 非方案缺口：四列对照表（含 AI RMF 列）落 C（§5.2(3) 明文）；报告五框架覆盖表归 F（G6 口径）；C01 落映射段并同步修正该注释 | §5.2 + §6.3 + §8.2 G6 |
| QC-08 | OSCAL 1.1.2"子集导出"的范围边界 | 人读 assessment-results 子集：metadata（title/scope.signed 哈希引用）+ findings[]（RT-xx id/四态/Wilson 上界/事件引用）；禁造全量 OSCAL schema（最小工件） | §3.3"OSCAL 仅导出人读子集" + §5.5 + 总控 §三.3 |
| QC-09 | evidence.py 运行解释器与依赖面 | venv 解释器统一（QA-B-04 先例类比）；纯 stdlib（hashlib/json/math），不 import pyrit——适配层按 spike 规格解析 PyRIT 输出数据而非调用其 API | QA-B-04 类比（总控 §三.2）+ §8.1 V1 + §3.3 |
| QC-10 | events.jsonl canonical SHA-256 链的接管方式（run.py 已有无链 append 写入） | evidence.eventlog 提供 canonical 编码 + 链 append/verify 函数，run.py 写事件改经之（边 run→evidence，边写边链防中间态篡改）；C 前旧 run 目录不迁移，verify 对无链旧目录诚实降级标注 | run.py:242 预留注释 + §5.5 + §4.1 fail-closed + 总控 §三.4 |
| QC-11 | 基线回归的 baseline 来源 | finalize 接受可选 --baseline <summary.json>；缺省 = 本次为基线（summary.baseline=null，回归判定跳过并记 reason）；黄金样例四回归用 fixtures 构造 v1→v2 断言 BLOCK | §5.3 + §8.1 V12 |
| QC-12 | ci.yml 冒烟/证据演练 job 是否随 C 提前启用 | 不提前：job 本体 F 收口（QA-B-07 口径不变）；C 交付 V12/V8 测试载体 = F 收口时 job 的内容 | §9 F 行 + QA-B-07 先例（决策 17） |

domain-modeling 应用记录：无新增 ADR/术语需求——ADR 三判据（难逆转/无上下文困惑/真实权衡）无新触发（证据层自研已是 §2.1 D4/ADR-001 v3；术语 X14/X17–X20 已于 A 固化）；evidence/retest 规格均方案内联。若 P2 实施中触发新决策，按总控 P4 以 domain-modeling ADR 格式处理。

## 三、红线核对（P1 全程）

- 唯一执行入口 glue/run.py（§4.3）✓（retest 经 run.py 复跑；spike 非攻击执行不触红线，QC-04；V14 语法单点口径延续）
- 命名 10 硬规则（§7.3）✓（evidence.py/retest.py 小写 snake_case；R7 目录契约本阶段落地断言；YAML 新增键 snake_case/R9）
- 单一出处纪律（§0.2）✓（工单规格只引方案章节号；黄金样例 = clean-room 行为规格快照 + provenance 注记，非第二事实源）
- 不设厂商薄壳（ADR-003/D10）✓（根级零新增文件）
- 不建方案外文件 ✓（evidence.py/retest.py = T6 行；fixtures 与新测试 = tests/ = T11 行；.gitkeep = T14 行；spike 脚本与规格文档 = .planning/ = T13 行；无其他新文件）

## 四、工单集（to-spec → to-tickets 已执行 · 2026-12-18）

**to-spec 执行记录**：接缝裁决 = 零新增接缝，沿用方案已定义验收面——① evidence.py 判定域纯函数缝（黄金样例四回归 + 链篡改负例，最高缝）；② run.py CLI 外部行为缝（finalize 后证据包结构断言，B06 先例）；③ retest.py CLI 外部行为缝。tracker 适配 = `.planning/阶段C-工单/`（B 阶段先例：工作产物隔离 + T13）。spec 要点：Problem = 执行主线已通但证据不可复核——run 产出仅 result.json/events 雏形（无哈希链/四态/重建/复验），第三方无法验证攻击结论（§5.1/§9 C 行）；Solution = 证据层三步走（spike 规格 → evidence.py 六合一 → retest.py）+ run.py finalize 产出 §5.5 完整证据包；Testing = 黄金样例四回归 + 包结构断言 + 重建哈希一致 + 复验三态；Out of Scope = engines.py/V15、garak/promptfoo 解析器、CI job 启用、报告五覆盖表、system/docker 态 env_locks。

**to-tickets 执行记录**：4 张 tracer-bullet 工单发布至 `.planning/阶段C-工单/`（每工单一文件），阻塞边 = C01 无阻塞 → C02←C01 → C03←C02 → C04←C03（线性链：glue/tests/framework-mapping 共享文件串行天然满足总控 §9.4，无并行锁需求）。粒度自检：单片一窗可承受（C02 evidence.py 判定域 ~450 行上限；§3.3 六合一总预算 450–900 行由 C02+C03 分担）；quiz 步骤由门-P1 替代（A/B 先例）。

| 工单 | 交付 | 矩阵行覆盖 |
|---|---|---|
| C01-spike-mapping | spike 实测 + 《PyRIT→RT-xx 字段映射规格》+ RT-xx 四列对照表落 framework-mapping.yaml + 黄金样例规格快照/fixtures | D8、M17、T5 补全、M33 部分、M36 部分（映射段） |
| C02-evidence-core | glue/evidence.py 判定域（链/Wilson/四态/基线/适配）+ run.py 事件写入接管 + V3/V12 | D4、D9、V3、V12、M16、M18、T6 部分、V1 部分、M6 部分、T11 部分 |
| C03-package-integration | run.py finalize 完整证据包（§5.5 全集）+ T14 + V4/V5/V6/V8/R7/C4 venv 态 | V4/V5/V6/V8、R7、T14、T6 部分、C4 部分、M20、M19 部分、M25 部分、M29 部分 |
| C04-retest | glue/retest.py k/n 复验 + V13 + 准入联动 | V13、V6 联动、M19、M25 部分、T6 补全 |

**门-P1 结论（2026-12-18）**：① 清单 26 行与模板 §三 分区一致，工单覆盖核对遗漏 = 0；② grill-with-docs 歧义清零（QC-01~12 自动裁决留档；QC-01 检索失败升 R3 属工单内环境依赖，不阻塞 P1 放行）；③ 每张工单三要素齐全（方案章节号｜生产组件｜完成态判据）；④ 红线核对通过 → **自动放行进入 P2**（总控 §二，不等待确认）。
