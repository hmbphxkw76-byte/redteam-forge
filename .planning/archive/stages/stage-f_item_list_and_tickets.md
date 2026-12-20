# 阶段 F · 条目清单与工单集（P1 产出 · redteam-forge）

> 依据：方案 v6.6 §9 阶段 F 行 + 模板 v1.6 P1 流程 + 总控 v1.1。阶段 F = 治理收尾。
> 完成态判据（§9 F 行）：**G1–G8 全绿声明**（G7 分层：G1–G6 + G8 与 V1–V14、V16 必过，V10 Deferred 除外；V15 条件过——E 已兑现）。
> 范围（§9 F 行）：ci.yml 三类 job（含 V16 载荷门禁静态断言收口，D13）+ red-team-reporting 五框架改造 + G1–G8 终验。
> 前置完成态：阶段 E done(P3 过 · 2026-12-19)——覆盖率 20/20 = 100%，双轴评审 0 硬违规 0 方案级偏差，全量 324/324 绿（E05 补救闭环 PR#26，决策 41/42）。
> 状态：条目清单已定稿；工单集经 to-spec/to-tickets 正式拆解（技能三铁律执行记录见 §五）。
> 基线实测（本会话 · 2026-12-19）：V2 --check 双解释器绿；全量 discover（PYTHONPATH= + .venvs/pyrit 解释器）exit=0 绿（10m32s）；PR#27 并行产出（forge 编排层 12 测试）已随 main 在库，V2 口径 AGENTS.md 索引 11→16 已回填。

## 一、本阶段必须落实的方案条目清单（对照模板 §三 矩阵分区，遗漏 = 0）

阶段 F 矩阵行集（9 行；单阶段归属口径 = §9 F 行字面范围 + 该行收尾注记中"随 F"者；守护行随后续 P5 或运营层收口）：

| # | 分区 | 行 | 阶段 F 职责（规格一律以方案章节号为准） |
|---|---|---|---|
| 1 | M（§8.3） | M39（收口） | V16 载荷门禁并入 ci.yml 静态 job——"B 落 tests；F 并入 ci.yml 静态 job"（V16 校验方法列）；§8.3 静态校验明细"载荷注册表门禁（V16：哈希一致/变体 schema/三负例/核心 diff 为空/溯源完整，D13）"落为显式命名步骤（QC-F-03） |
| 2 | M（§8.3） | M29（收口） | CI 三类 job 明细收口——冒烟测试 job 实体化（QA-B-07 收口）+ 证据演练 job 实体化（QC-12 收口）：venv CI 化（§9.5 依赖缓存行：CI 按 constraints.txt 重建 .venvs/pyrit，ADR-004 唯一基线）+ 执行统一走 repo 内 .venvs/pyrit（§8.3 标题行）+ 无 LLM key 全 mock 零密钥（QA-B-06/总控 §9.5） |
| 3 | M（§7.5） | M27 | 独立运行验证四步（= G8 判据）落档收口——四步 CI 化承载（QC-F-06：步骤 1 → 冒烟 job Location 断言步骤；步骤 2+3 → 证据演练 job；步骤 4 → 静态 job grep 步骤）+ 本机预演实跑留档（.planning/spike/，QC-04 内省先例口径） |
| 4 | M（§12.2） | M36（收口） | NIST AI RMF 对齐收尾：red-team-reporting 五框架改造（FRAMEWORKS 五框架化：OWASP LLM 2025 / OWASP Agentic 2026 / OWASP MCP beta / MITRE ATLAS / NIST AI RMF——移除方案外框架 EU_AI_ACT）+ 合规报告模板五覆盖表结构 + Quick Reference/架构图对齐；报告含五覆盖表（G6 第三条款，QC-F-04 双层承载） |
| 5 | G（§8.2） | G6（收口） | 框架对齐三条款收口：① 五框架版本字段带 source_url/verified_at/快照哈希，无 "latest"（M24 既有，引用复核）；② ATLAS 编号真实可查（M33/D03 既有，引用复核）；③ 报告含五覆盖表——机制层 render_report 覆盖段（D02 既有）+ 注册数据补全使五框架 id 注册面全覆盖（条目 6）+ skill 合规模板五覆盖表结构（条目 4） |
| 6 | G（§6.4 交付口径） | 五覆盖表注册数据 | report_coverage_registry 增 mock_technique_01 行（owasp_llm_top_10 + nist_ai_rmf + mitre_atlas，evidence_mode: automated——rt_cross_reference RT-01..10 ↔ LLM01-10/AI RMF 四列/ATLAS release 真实映射依据，非造数据）→ 五框架 id（llm/agentic/mcp/atlas/nist）注册面全覆盖；test_report_coverage 2 处诚实空段断言翻转（注册行口径）；D02 契约内数据级增补（QC-D-10 契约、QC-E-13 数据级先例） |
| 7 | G（§8.2/§9） | G7 + G8 + 全绿声明 | G1–G8 全绿声明落档（§9 F 行完成态判据）：G8 四步实跑全过（条目 3）+ G7 分层核验（V1–V14、V16 全绿 CI 承载；V15 条件过——E 收口；V10 Deferred 除外）+ G1/G2/G4/G5 CI 绿回归 + 模板 §三 F 区收尾行回写（M22/M27/M29/M34/M35/M36/M39/G6/G7/G8/V16） |
| 8 | G（§8.2） | G3（R2 打包） | 跨 agent 实测（≥4 agent 原生读取 AGENTS.md + Gemini CLI 用户侧配置）= 人工验证项 → R2-F-1 打包《人工验证待办清单》（操作步骤 + 判定标准 + 回填位置；总控 §四 R2 路径）；**不阻塞 F 收口**（先例 R2-D/R2-E），P5 终验宣布的前置（G7 必过项） |
| 9 | M（裁决） | M22/M34/M35（历史行裁决） | QC-F-09（QC-E-14 先例防越界）：M22"CI 校验随 F"= V2 索引一致性步骤已在 static job（B07 既有），引用收口；M34 §12.3 基线落地 = A 阶段 15 SKILL.md 移植 + B04 intent_to_cli 既有工件承载，引用收口；M35 §12.5 OffSec 对齐 = agentic-attack SKILL.md:27-28（OSAI 考纲 AD 权限映射）+ multimodal-attack SKILL.md:22,28（OSAI 图像生成测试）实证在岗 + 传统链边界 = AGENTS.md 定位边界在岗，引用收口（非 F 新职责） |

**守护行（不新增职责，收口时不得破坏；既有测试 + CI 承载）**：V1（glue 单向边集零变化——F 零 glue 改动）、V2（索引一致性——mock_exam.yaml/SKILL.md 改动不触索引目录计数）、V4（覆盖注册数据变更后逐字节重建不破——framework.coverage 事件消化路径不变）、V5/V3/V8/V12/V13（证据契约/黄金判定/复验零回归）、V7（四族场景命令实跑——增补 promptfoo 族后四族全绿）、V11（scope 四态 fail-closed）、V14（语法单点——ci.yml 检测正则字面量合法仅存于 ci.yml 自身，决策 19 口径；SKILL.md 改造零引擎语法）、V15（E 收口七断言零回归）、R5/R9（枚举/snake_case）、G1（发布面零残留——ci.yml --exclude=ci.yml 既有口径；SKILL.md/registry 无绑定词）、G4（防御 = 0；口径 7/20/3 不变）。

明确**不属于**阶段 F（防越界）：G3 人工实测执行（R2-F-1 用户批量执行层，打包不执行）；P5 全覆盖终验（F P3 过后一次，模板 P5 块）；V10 脱敏（Deferred，D5/ADR-002，一期不验收）；季度复核首季执行（§6.3 延续义务，M24/M33 已登记"季度复核延续"，运营层）；garak/promptfoo 引擎注册与原生解析器（M16 延后边界不变——promptfoo **族 mock 条目**为 §8.3 冒烟字面承载，非引擎注册）；A2A 真实投放（§12.4 触发未满足）；docker 态真实引擎（无触发，E04 口径）；Kali/AD 真实实跑（R2-E-1）；*.local.yaml 真实目标投放（R2-E-2）。

## 二、澄清问题清单（grilling · frontier = 0 项用户决策，全部自动裁决）

### QC-F 裁决表（自动裁决依据 = 总控 §三；全部引用方案章节号）

| # | 歧义/待定点 | 裁决 | 依据 |
|---|---|---|---|
| QC-F-01 | 冒烟测试 job 测试范围：全量 or §8.3 字面子集？ | 冒烟 job = venv 解释器跑 §8.3 冒烟字面载体（test_integration_verify.py = V7 场景族 + V11 四态；test_evidence_core.py = V12 黄金样例）；全量单测由 static job 既有步骤承载（B07），零重复跑两遍全量（快速失败 + 分钟预算） | §8.3 冒烧行字面 + 总控 §9.5 快速失败 + QA-B-07 载体登记（M29 证据列） |
| QC-F-02 | 证据演练 job 形态：真实 CLI 冒烟 or 测试载体？ | 测试载体 tests/test_evidence_package.py（run.py 全链同缝驱动 + V8 证据包结构全集断言 + dry-run 全链）——QA-B-06 测试密钥口径（fail-closed 不豁免，scope 由内置测试密钥签发），CI 干净 checkout 稳定；真实 CLI 形态 = 同缝测试内已覆盖 | §8.3 证据演练行 + mock_exam.yaml 头注 scope 口径 + M20 V8 载体登记 |
| QC-F-03 | V16 并入静态 job 的形态：discover 全量已含 test_payload_registry，显式步骤是否冗余？ | 落显式命名步骤"V16 载荷门禁"：显式运行 tests.test_payload_registry（三负例/哈希一致/溯源）+ 核心 .txt 字节固定断言（git diff 为空口径）——§8.3 静态校验明细将其列为独立门禁项，命名可见性 = 审计口径（V16 为独立验收项非 discover 内隐含项） | §8.3 静态校验明细"载荷注册表门禁（V16…，D13）" + V16 校验方法列"F 并入 ci.yml 静态 job" + M39 |
| QC-F-04 | G6"报告含五覆盖表"落点：skill 层 / 机制层 / 注册数据？ | 三层合并承载：① 机制层 render_report 框架覆盖段 = D02 既有不动（附加性 §5.4/§5.5，零 glue 改动）；② 注册数据补全 mock_technique_01 行（llm/nist/atlas 三框架行）→ 五框架 id 注册面全覆盖（rt_cross_reference 真实映射依据，非造数据；QC-D-10 契约 + QC-E-13 数据级先例）；③ skill 合规模板五覆盖表结构（条目 4）。验证 = technique 场景全链报告渲染覆盖行 + 五框架注册面断言 + skill 模板结构断言。降级预案：若断言翻转代价异常（V4/全量回归），降级为 ①+③ 并登记 P5（诚实口径不阻塞） | §8.2 G6 第三条款 + §6.4 合规交付"OSCAL + 五框架覆盖表" + §6.3 v6.2 采纳行（M36） + D02 契约（决策 31/32） + QC-09（evidence.py 纯 stdlib 禁解析 YAML——注册数据必须落 mapping 文件而非机制内造表） |
| QC-F-05 | §7.5 步骤 2 字面命令与实测 CLI 不符（4 点：缺 run 子命令 / mock_exam 为目标名非场景 / 缺 --intent / 缺 --scope） | 行为规格 clean-room 实跑（QC-02/R1-01 先例）：四步按行为等价执行——`run --intent exam --scenario mock_technique_01 --target mock_exam --scope <测试密钥签发>`（mock 目标 network_egress=false 零出网 + 可选 --dry-run）；字面偏离冻结 → **R1-02 草案入待拍板队列（不阻塞）** | §0.2（冲突以方案为准、发现问题走 P4） + §0.4 + QC-02（黄金样例行为规格先例） + 决策 27 Spec #1–3/R1-01 模式 |
| QC-F-06 | G8 步骤 1 fresh-clone 语义：本机既有 venv 是否满足？ | 双口径：本机实跑 pip show pyrit Location 断言（venv 位于 repo 内——B01 即按 §7.5 步骤 1 流程建立）+ CI 冒烟 job fresh checkout 重建 .venvs/pyrit 承接 fresh-clone 自包含语义。方案口径"CI 是验收的执行载体：G1–G8 不靠手工跑"——四步 CI 化 = G8 判据的主承载，本机预演留档为佐证 | §8.3 末句"CI 是验收的执行载体：G1-G8 不靠手工跑" + §7.5 步骤 1 + ADR-004 + §9.5 依赖缓存行 |
| QC-F-07 | G8 步骤 4"全库 grep 无 repo 外绝对路径"范围：.planning 编排层文件合法含绝对路径引用怎么办？ | git grep tracked 面 − `.planning/`（编排层文件路径引用合法——方案/状态/工单自身语境）− 检测命令自身字面（决策 19 G1 `--exclude=ci.yml` 检测脚本唯一合法引用处同构）；发布面 = tracked − .planning；untracked 产物不入扫（git grep 天然） | 决策 19（G1 CI 步骤 --exclude=ci.yml 先例） + 决策 15（发布面口径） + §7.5 步骤 4 |
| QC-F-08 | G3 人工实测阻塞 F 收口吗？ | 不阻塞：R2-F-1 打包待用户批量执行（R2-D/R2-E 先例——"打包就绪待回填，不阻塞收口"）；F P3 全绿声明 = 自动化面全绿 + G3 登记待回填；G7 必过在 **P5 终验宣布**时兑现（G3 回填为 P5 前置） | 总控 §四 R2（"提供前相关工单挂起，其余继续"） + 决策 35/E 收口 R2 先例 + G7 字面（P5 判据 §八.3） |
| QC-F-09 | M22/M34/M35 历史未收口行归属：F 新职责 or 引用收口？ | 引用式收口非新职责（QC-E-14 先例防越界）：M22 CI 校验 = V2 static job 既有；M34 = A/B 阶段既有工件（15 SKILL.md 移植 + intent_to_cli）；M35 = skills OSAI 注记实证（grep 证据在册）+ AGENTS.md 传统链边界在岗。P3 矩阵回填引用 | QC-E-14（C9/C10 历史行裁决先例） + §12.3/§12.5 落点锚（agentic-attack/multimodal-attack SKILL.md 实测 grep，本会话核验） |
| QC-F-10 | §8.3 冒烟行"场景族各 ≥1 条（garak.*/promptfoo.*/technique/adaptive）"四族 vs 现有 mock 三族（technique/adaptive/garak_probe）：promptfoo 族缺口？ | 数据级增补 mock_promptfoo_style_01（family: promptfoo_probe， exchanges: 2，描述 PyRIT vendor 场景族口径）——mock_exam.yaml 数据级增条目不递增 schema_version（R9；QC-E-13 mock_mcp_01 先例）；run.py 零 family 校验（实测 grep = 0 引用，纯描述性元数据）；V7 守护面三场景 + 增补族 = 冒烟 job 四族全承载（QC-F-01 载体步进）。注意：这是 **场景族 mock 条目**，非 promptfoo 引擎注册（M16 延后边界不变） | §8.3 冒烧行字面 + QC-E-13（数据级增条目不递增 schema_version 先例） + M16（garak/promptfoo 解析器延后——ADR-001 v3 边界） + V7（量化标准"三场景各 ≥1 条"为验收锚，四族为冒烟覆盖面） |

### domain-modeling 三判据核验

无新增 ADR/术语（C/D/E P1 先例同构）：F 阶段全部裁决均有方案章节号直系依据（G6/M36/M27/M29/M39/V16/§7.5/§8.3/§6.4）；R1-02 走 §0.4 方案升版流程（非 repo ADR）；无新领域概念——五覆盖表/G8 四步/三类 job 均为方案既有语汇；方案 Glossary（AGENTS.md ≤10 行摘录 + §7.4 全集）不涉 F 新增。

### R1 草案（待拍板队列 · 不阻塞）

**R1-02（2026-12-19 · 阶段 F P1 QC-F-05）——§7.5 步骤 2 命令字面与实测 CLI 四点不符**
- 冻结偏差点（只记录不修码）：§7.5:534 字面 `python glue/run.py --scenario mock_exam --dry-run` vs 实测 CLI：① 缺 `run` 子命令（run.py:935 子命令结构）；② `mock_exam` 为目标名非场景标识（--scenario = 场景 id 占位符，run.py:938）；③ 缺 `--intent exam`（required=True，run.py:936）；④ 缺 `--scope`（mock 场景仍走 scope verify fail-closed 不豁免——QA-B-06 口径，"无需真实 scope" = 无需真实密钥非免校验）。
- 已有留档：V7 实测命令（tests/test_report_coverage.py `_drive` + tests/test_integration_verify.py）+ mock_exam.yaml 头注 scope 口径 + 决策 21③（scope 核心强制集）。
- ADR 草案要点：背景 = §7.5 为方案初稿期 CLI 形态预期，实施期 CLI 演进为 intent/scenario/target/scope 四参子命令结构；建议 = 方案升版（§7.5 步骤 2 命令更新为实测形态 + dry-run 语义注记：mock 目标 network_egress=false 零出网，--dry-run 为显式不 spawn 旗标）；备选 = 仅注记不升版（弱——§7.5 为 G8 判据唯一出处，字面张力存续）；后果 = 升版后实现零改动（行为规格先行，QC-F-05），G8 四步载体不变。
- 影响面（§0.4 grep）：§7.5:534 一处（步骤 2 命令行）；G8 判据行（§8.2:589）引用不变；模板矩阵 M27 行摘要随升版联动。
- 拍板后动作：按 §0.4 升版并回 P1 复核 G8 载体（预期零差异——行为规格实跑已先行）。

### R3 环境依赖

| 依赖 | 状态 |
|---|---|
| CI runner 联网 pip（smoke job 重建 .venvs/pyrit，constraints.txt 基线） | GitHub 托管 runner 网络自带——非用户依赖；总控 §9.5 依赖缓存行承载。登记于此供审计 |
| 本机 G8 四步预演（pip show Location / run.py 全链 / grep） | **已满足**（venv 在位 + 全量基线绿；F03 预演留档时实跑） |

## 三、工单集（to-spec/to-tickets 产出 · 阻塞边）

```text
F01-ci-jobs-closeout（无阻塞）──┐
                                ├──→ F03-g1-g8-final（G8 四步收口 + 全绿声明 + 矩阵收尾回写 + R2-F-1 打包）
F02-reporting-five-framework ───┘
（F01 与 F02 无共享文件交集可并行；F02 登记 framework-mapping.yaml 共享锁占用；
 串行 F01→F02→F03 亦满足全部边；F03 矩阵回写走 .planning 编排层）
```

| 工单 | 三要素（方案章节号｜生产组件｜完成态判据） | 共享文件 |
|---|---|---|
| F01-ci-jobs-closeout | §8.3 三类 job/§9.5/QA-B-07/QC-12/V16 校验方法/§7.5 步骤 1·4 ｜ .github/workflows/ci.yml + config/targets/mock_exam.yaml（数据级）+ tests/ ｜ 三类 job Actions 全绿 + V16 显式步骤绿 + G8 步骤 1/4 CI 化步骤绿 + 四族场景实跑绿 + 全量零回归 | 无（ci.yml/mock_exam.yaml 均非锁清单——锁清单 = AGENTS.md/engines.yaml/intent_to_cli.yaml/framework-mapping.yaml/constraints.txt） |
| F02-reporting-five-framework | §6.2/§6.3/§12.2(M36)/§8.2 G6/§6.4 交付口径 ｜ .agents/skills/red-team-reporting/SKILL.md + rules/framework-mapping.yaml ｜ G6 三条款收口（版本字段/ATLAS 可查/五覆盖表）+ 五框架注册面全覆盖 + V4 重建不破 + 全量零回归 | rules/framework-mapping.yaml（登记占用）；SKILL.md 改动不触 AGENTS.md 索引（frontmatter name 不变零增删文件） |
| F03-g1-g8-final | §7.5/§8.2 G7·G8/§9 F 行判据 ｜ .planning/spike/ 留档 + 模板 §三 F 区回写 ｜ G8 四步全过留档 + G1–G8 全绿声明落档（自动化面）+ R2-F-1 打包 + 矩阵 F 区收尾行回写 | 无（.planning 编排层单写者协议 §9.4） |

## 四、门-P1 自检（总控 §二 自动判据）

1. **条目清单与矩阵分区行数一致，遗漏 = 0**：F 区行集 = M22/M27/M29/M34/M35/M36/M39 + V16 + G3/G6/G7/G8 = 9 条（含历史行裁决与 R2 打包），对照模板 §三 G 区（8 行中 F 涉 4 + 4 守护）、V 区（V16 收口 + 15 守护）、M 区（涉 7 行）——全部覆盖，遗漏 = 0。✓
2. **歧义清零或每条歧义已记录决策依据**：QC-F-01~10 全部裁决并引用方案章节号；R1-02 冻结偏差入待拍板队列（不阻塞）。✓
3. **每张工单三要素齐全**：见 §三 工单集表（章节号｜生产组件｜完成态判据）。✓
4. **红线核对**：唯一入口零触（F 零 glue 改动，QC-F-04 附加性口径）；命名 10 硬规则（SKILL.md 目录名/frontmatter 名不变；mock_promptfoo_style_01 场景 id snake_case）；单一出处（ci.yml 步骤引用 §8.3 章节号；五框架口径单一出处 = framework-mapping.yaml）；不设厂商薄壳（零新薄壳路径）；YAML snake_case + schema_version 不递增（数据级增补 QC-E-13 先例）；不建方案外文件（留档落 .planning/spike/ 既有目录；ci.yml/mock_exam.yaml/SKILL.md/registry 均为 §7.1 树内既有文件）。✓

**门-P1 结论：四判据全过，自动放行（总控 §二——不等待确认）。frontier = F01/F02 无阻塞可领（输入"继续执行总控"领单 P2，走 §9.3 PR 流程 `auto/F-01` 等）。**

## 五、技能执行记录（总控 §六）

grill-with-docs → grilling（references/grilling.md 原文：设计树轮次——frontier 全部自动裁决为 QC-F-01~10，0 项用户决策，总控 §二门-P1 自动化口径）→ domain-modeling（references/domain-modeling.md 原文：三判据核验无触发）；to-spec + to-tickets 两次独立加载（references/to-spec.md + references/to-tickets.md）产出本 §三 工单集（阻塞边见 DAG）。三铁律遵守：原文优先/一次一份/附件换算。
