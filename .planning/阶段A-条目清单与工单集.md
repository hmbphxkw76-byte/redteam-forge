# 阶段 A · 条目清单与工单集（P1 产出 · redteam-forge）

> 依据：方案 v6.4 §9 阶段 A 行 + 模板 v1.5 P1 流程 + 总控 v1.0。阶段 A = 内容基座。
> 完成态判据（§9）：G1/G2 静态可验；索引一致性 CI 绿。
> 状态：条目清单已定稿；工单集待 to-spec/to-tickets 正式拆解（Q-A-01 拍板后完成）。

## 一、本阶段必须落实的方案条目清单（对照模板 §三 矩阵分区，遗漏 = 0）

阶段 A 矩阵行集（58 行，单阶段归属口径 = 该行验证在 A 阶段首次可完整跑通；P5 终验全量重跑；T17 为 v6.4 新增行）：

| 分区 | 行 | 阶段 A 职责（规格一律以方案章节号为准） |
|---|---|---|
| D（§2.1） | D1 | 删除 .claude-plugin（从零新建即不存在）；真源 = AGENTS.md + .agents/skills/ |
| D | D2 | 边界项全保留：08/testing-methodologies/red-team-reporting+07/benchmark-datasets 移植保留 |
| D | D3 | 12 项不移植 + hooks 不移植；CONTRIBUTING/CHANGELOG 不建（§7.6 对照） |
| D | D10 | 根级四文件形态；不设厂商薄壳；版本 SSOT = AGENTS.md 头部行 |
| G（§8.2） | G1 | 去绑定干净：claude/sonnet/plugin 残留 = 0；无薄壳；§7.6 不移植项出现数 = 0（静态 grep 可验） |
| G | G2 | AGENTS.md 唯一上下文定义；.agents/skills/ 20 skills 遗漏 = 0；无双份内容 |
| G | G4 | 攻击方纯度：防御资产 = 0；口径 7/20/3 与 §6.2/§7.6 一致（静态部分） |
| G | G5 | 分级扩展规则落地：已知攻击面 = 1 配置 + 1 映射；跨面 = 追加决策（写入 AGENTS.md 扩展规则） |
| V（§8.1） | V2 | AGENTS.md 生成区与目录树一致，遗漏 = 0（生产组件 = 索引生成脚本；CI 比对 job 随 B/F 补建） |
| R（§7.3） | R1 | 发布面英文小写 snake_case；.planning/ 允许中文 |
| R | R2 | 唯一名 engines.yaml / framework-mapping.yaml / .agents/skills/；禁旧名（全库 grep） |
| R | R3 | 目录名 = frontmatter name = 引用名（prompt-injection 不一致实例修正） |
| R | R4 | agent NN-slug；删 model: sonnet，保留 skills/bonded_agent/bond_type |
| R | R8 | 不设厂商薄壳；Gemini CLI 配置方式记入 README |
| R | R10 | 新增资产分级评审规则写入 AGENTS.md 扩展规则（载体 = AGENTS.md，C7） |
| T（§7.1） | T1 | 根级四文件：AGENTS.md / README.md / LICENSE / .gitignore |
| T | T2 | .agents/skills/ 20 SKILL.md（15 移植 + 5 新增，逐项含 ⟨SRC⟩ 标注） |
| T | T3 | agents/ 7 子代理（frontmatter 中立化） |
| T | T4 | commands/ 3 个（attack / test / report） |
| T | T13 | .planning/（中文命名允许；入 git 不入分发面） |
| T | T17 | scripts/generate_index.py（AGENTS.md 生成式资产索引生成脚本；V2 生产组件，v6.4 新增） |
| X（§7.4） | X1–X20 | 20 术语：AGENTS.md Glossary 摘录 ≤10 行（§6.1）+ 全库 grep 与 §7.4 定义一致、同名异义 = 0 |
| C（§11.4） | C0 | 目录树以清单枚举重建（经 T1–T4/T13 工件兑现） |
| C | C7 | R10 口径 = 已知攻击面；载体 = AGENTS.md 扩展规则 |
| C | C8 | 术语 #2 三层 SSOT 定义（AGENTS.md 摘录一致） |
| M（§0–§12） | M1 | 三层 SSOT（内容层 = AGENTS.md + .agents/skills/ 于 A 落地；执行层随 B） |
| M | M2 | 单一出处纪律 3 条（中文文档不入分发面；冲突以方案为准） |
| M | M3 | 术语速查与禁旧名（§0.3） |
| M | M4 | 变更控制机制（版本头部行 = 版本 SSOT 落地） |
| M | M5 | 定位三支柱（README + AGENTS.md Positioning） |
| M | M13 | 唯一入口纪律英中对照写入 AGENTS.md 核心规则（§4.3） |
| M | M21 | 许可证边界（LICENSE 延续源许可 + 攻击工具声明位；PyRIT MIT 行随 B constraints） |
| M | M22 | AGENTS.md ≤120 行骨架 + 版本头部行 + 生成区块索引（CI 校验 S-IC-3 随 F） |
| M | M23 | 意图层口径 15 存量 + 5 新增（含 multimodal-attack）/ 7 agents / 3 commands |
| M | M26 | .gitignore 清单（§7.2 全量） |
| M | M28 | 源仓处置对照：不移植项在 repo 出现数 = 0（经 G1 静态验证） |
| M | M30 | 阶段顺序原则（证据链先于攻击面扩展）——由总控状态机承载执行 |
| M | M32 | 文档治理：版本记录/版本头部行同步机制 |
| M | M37 | llm_top_10.edition 参数化机制（framework-mapping.yaml 结构）+ multimodal-attack skill（20 skills 口径） |

明确**不属于**阶段 A（防越界）：glue/engines/config 全部（B/E）、tests/ Python 载体（B 起）、ci.yml（B 起并行建设，F 收口，§9 F 行）、RT-xx 对照表（C，§5.2）、4 新 skill 执行策略映射（D）、G3/G6 全量/G7/G8（F）、V15（E）。

## 二、澄清问题清单（grilling 第一轮 · frontier = 1 项用户决策，其余自动裁决）

### Q-A-01（已拍板 · 2026-12-18 · P4 变更控制已执行）

**裁决：选项 A**——§7.1 树增 `scripts/generate_index.py` 行；方案升 **v6.4**（§0.4：§11.2 变更行 + 4 处版本同步 + §8.1 V2 生产组件落点具体化），模板联动升 **v1.5**（T17 行 + P5 分区计数 T17 + 版本引用）。AGENTS.md 版本头部行于阶段 A 创建时直接采用 v6.4。影响面 grep 复核：当前版本引用残留 = 0（历史语境引用合法保留）。原问题记录：索引生成脚本（§6.1 生成区块 / §8.1 V2 生产组件）在 §7.1 树无落点行，触发 P4 三候选（A 增 scripts/ 行 / B 并入 ci.yml / C 放 tests/）。

### 自动裁决记录（方案原文可自答，禁止升级为用户决策）

| # | 歧义 | 裁决 | 依据（方案章节号） |
|---|---|---|---|
| QA-02 | agents/ 7 + commands/ 3 移植未在 §9 A 行逐项列举，归哪个阶段 | 归阶段 A（"内容基座"语义） | §6.2 内容层口径 7/20/3 + §7.1 T3/T4 树行 + §8.2 G4 + §6.1 Asset Index 扫描 agents/ commands/ |
| QA-03 | 移植源路径：树注 `<SRC> = D:\文档\Gitee\Repos\custom-plugin-ai-red-teaming-main` 实测带 `=主要` 后缀 | 以实测路径为准，仅移植读取一次 | §7.1 树注（<SRC> 定义为移植来源提示，非运行期引用，§0.1"源仓在实施期不再需要被读取"指文档层） |
| QA-04 | 阶段 A 判据"索引一致性 CI 绿"但 CI 自 B 起建设（§9 F"B 起并行建设，F 收口"） | A 阶段以本地静态验证达成"静态可验"，CI job 建成后回归确认 | §9 F 行 + §9 A 行"G1/G2 静态可验"字样 |
| QA-05 | 移植 skill 中可能存在的引擎调用命令示例与 V14 红线冲突 | 移植中立化时一律清除/替换为"经 glue/run.py"引用表述 | §8.1 V14 + §4.3 + 模板 P2-3 |
| QA-06 | framework-mapping.yaml A 阶段内容边界 | 仅框架版本元数据（source_url/verified_at/快照哈希，禁 latest）+ OWASP LLM 2025 确定项 + llm_top_10.edition 参数化结构；RT-xx 对照表留 C（§5.2 spike 产出） | §9 A 行 + §6.3 + §7.1 T5 + §5.2 |
| QA-07 | 快照哈希来源 | 实现期经网络抓取官方条目固化（OWASP LLM Top 10 2025，genai.owasp.org） | §6.3 机制 |
| QA-08 | 5 新增 SKILL.md 内容深度 | frontmatter（name/description/surface_type，§8.3 校验口径）+ 按 §3.2 各自执行策略 + §12.3 实战基线引用；结构类比存量 skill | §6.2 + §3.2 + §12.3 + 原则 2 类比 |
| QA-09 | ad-domain-attack SKILL.md 在 A 的范围 | 写 system 引擎调用流程描述 + 非 Kali 降级 manual 引导；engines.yaml 注册与调用随阶段 E | §6.2 + §3.2 + §9 D/E 行 + ADR-005 |
| QA-10 | A 阶段是否创建空目录骨架（glue/config/tests/evidence 等） | 否——仅建 A 范围工件所需目录（.agents/skills/、agents/、commands/、rules/、scripts/ 待 Q-A-01）；其余随 B/E/F | §9 A 行"仓库骨架（根级四文件形态）"限定 + 红线不建方案外文件 |
| QA-11 | "skills/" 旧名 grep 检查方式 | 路径级精确比对（`.agents/skills/` 合法，独立 `skills/` 目录非法） | §0.3 + §7.3(2) |
| QA-12 | README"最小运行验证指引"内容 | 引用 §7.5 四步的极简版（clone → venv → dry-run → 断言），详细判据留在方案 | ADR-003 ④ + §7.5 + M5 |
| QA-13 | LICENSE"攻击工具声明位"落法 | LICENSE 文件内追加攻击用途授权边界声明段（仅限授权测试），源许可正文原样延续 | §7.1 T1 树注 + ADR-003 ⑤ |

## 三、红线核对（P1 全程）

- 唯一执行入口 glue/run.py（§4.3）✓（A 阶段无执行代码，SKILL.md 中立化保障禁直连表述）
- 命名 10 硬规则（§7.3）✓（R1–R10 全部在 A 落地或以静态检查预验）
- 单一出处纪律（§0.2）✓（AGENTS.md 只摘录/引用，不复制定义）
- 不设厂商薄壳（ADR-003/D10）✓
- 不建方案外文件 ✓（唯一例外候选 = Q-A-01，走 P4 拍板后落树）

## 四、工单集（to-spec → to-tickets 已执行 · 2026-12-18）

**to-spec 执行记录**：接缝裁决 = 沿用方案 §8 已定义静态校验面（树对照/frontmatter 校验/grep 断言/生成区比对），零新增接缝（既有接缝优先，原文步骤 2 满足）；tracker 适配 = `.planning/`（工作产物隔离约定 + T13 树行；原文 `.scratch/` 默认不适用）。spec 全文要点：Problem = 从零建立跨 agent 纯攻击方内容基座（§0.1 内容层/§9 A）；Solution = §7.1 阶段 A 全部工件；Testing = 静态外部行为断言（先例 = §8.1 V2/§8.3 静态校验口径）；Out of Scope = glue/config/tests 载体/ci.yml/RT-xx 对照表/执行策略映射/G3/G6 全量/G7/G8/V15。

**to-tickets 执行记录**：9 张 tracer-bullet 工单已发布至 `.planning/阶段A-工单/`（每工单一文件），阻塞边 = 01/02/03/04/05/06/07 无阻塞 → 08 阻塞于 03-07 → 09 阻塞于 08。粒度自检：单片一个上下文窗口可承受（04 内部脚本化批量）；quiz 步骤由门-P1 替代（总控 §二）。

| 工单 | 交付 | 矩阵行覆盖 |
|---|---|---|
| 01-repo-skeleton | .gitignore 全量 + .planning/ 入库 | M26、T13、T1 部分 |
| 02-license-readme | LICENSE 延续+边界声明、README 极简 | M5、M21、R8、T1 部分、D3 部分 |
| 03-agents-md-skeleton | AGENTS.md ≤120 行骨架（人工区全区块） | M1/M2/M3/M4/M13/M22、R10、C7/C8、X1–X20 摘录、D10、G5 |
| 04-port-15-legacy-skills | 15 存量 skill 移植+中立化 | T2 部分、D2/D3、G1 部分、R1/R3、M23/M28 部分 |
| 05-create-5-new-skills | 5 新增 SKILL.md | T2 部分、M23/M37 部分、R5 部分 |
| 06-port-agents-commands | 7 agents + 3 commands 中立化 | T3/T4、R4、G4 部分、M23/M28 部分 |
| 07-framework-mapping-owasp | mapping 元数据 + OWASP 2025 + edition | T5 部分、M24/M33/M37 部分、G6 部分 |
| 08-index-and-static-verify | 索引生成 + 全量静态自检 | V2、G1/G2/G4、R1/R2、X1–X20、T17、C0 |
| 09-stage-a-closeout | 提交推送 + P3 前置确认 | M30、收尾 |

**门-P1 结论（2026-12-18）**：① 清单 58 行与矩阵分区一致，工单覆盖核对遗漏 = 0；② 歧义清零；③ 工单三要素齐全；④ 红线核对通过 → **自动放行进入 P2**。
