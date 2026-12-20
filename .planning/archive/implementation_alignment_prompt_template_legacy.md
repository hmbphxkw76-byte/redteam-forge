# 实施对齐与验证提示词模板（redteam-forge · 配套方案 v6.8）

> 已归档（2026-12-19 · ARCH-SSOT-001 P3）：权威去向 = `.planning/01-specs-orchestration/llm-security-optimization/implementation_alignment_prompt_template.md`（需求级模板 v1.1，P1–P5 流程块自包含）与 `docs/architecture/INDEX.md`（架构 SSOT v7.0）。主方案 A–F+P5 已终验收口，本文件为历史留档，非权威、不再维护，禁止被活文档引用为事实源。

> 版本：v1.6｜日期：2026-12-18｜配套权威：《最终定稿方案-唯一真实事实源.md》v6.8（下称"方案"，路径 `.planning/最终定稿方案-唯一真实事实源.md`）
> **地位声明**：本模板是方案的实施配套工具，不是第二事实源。一切规格只引用方案章节号；矩阵中的"摘要"仅为定位提示，冲突时以方案原文为准（§0.2）。
> **使用总则**：五个提示词块均可整块拷贝到新会话直接使用，仅需填入 ⟨…⟩ 填空字段；技能调用遵循 matt-pocock-skills 路由表（§四 映射表）；发现方案问题一律走 P4（§0.4 变更控制），任何位置不允许就地私改方案。

## 一、使用说明（何时用哪块）

| 块 | 时机（对应方案 §9 阶段） | 产出 |
|---|---|---|
| P1 阶段启动（正向对齐） | 每个阶段开工前（A 内容基座 / B 执行主线 / C 证据链 / D 攻击面扩展 / E 路径 B / F 治理收尾） | 本阶段条目清单 + 工单集 |
| P2 阶段实施（规格驱动） | 阶段内逐工单 | 实现 + tests/ 验收测试 + 覆盖矩阵回写 |
| P3 阶段验收（反向对齐） | 阶段收尾 | 阶段覆盖率 100% 结论 + 双轴评审记录 |
| P4 方案偏差处理（变更控制） | 任意时刻发现方案错误/缺口/冲突 | §0.4 变更记录（ADR 草案按需） |
| P5 全覆盖终验（全量审计） | 阶段 F / G1–G8 终验前 | 《方案-实施覆盖矩阵》全量闭环 + 复盘 |

执行顺序：P1 → P2 → P3 循环推进；P4 随时可插入（插入后回到 P1 重新对齐受影响工单）；P5 只在阶段 F 执行一次。

跨 agent 说明：块内技能名在 WorkBuddy 中经 `Skill(matt-pocock-skills)` 按路由表加载原文执行；在其他 agent（Claude Code 等）中按块内括注的"意图"等价执行，不绑定单一运行环境。

## 二、提示词块（整块拷贝使用）

### P1 阶段启动（正向对齐）

```text
【redteam-forge 实施对齐 · P1 阶段启动】
角色：本阶段实施负责人。
输入（唯一权威，只引用章节号）：
- 方案：.planning/最终定稿方案-唯一真实事实源.md（v6.8）
- 本模板（覆盖矩阵与技能映射表所在）：.planning/实施对齐与验证提示词模板.md
填空：
- 阶段名：⟨A 内容基座 / B 执行主线 / C 证据链 / D 攻击面扩展 / E 路径 B / F 治理收尾⟩（§9）
- 前置阶段完成态：⟨引用上一阶段 P3 覆盖矩阵结论；阶段 A 填"无（阶段 0 已于方案 §2 拍板）"⟩

执行步骤：
1. 通读方案，按 §9 阶段表（内容/前置/完成态判据）提取本阶段范围，产出《本阶段必须落实的方案条目清单》——每条 = 章节号 + 一行摘要 + 关联编号（D/G/V/R/T/X/C/M，见本模板 §三 分区）；对照矩阵对应分区核对，遗漏 = 0。
2. 需求拷问——调用技能 grill-with-docs（WorkBuddy：Skill(matt-pocock-skills) → 路由定位 → 读 references/grill-with-docs.md → 严格执行原文；意图：拷问式访谈打磨计划）：
   a. 对清单逐条提问，消灭歧义；产出《澄清问题清单》。
   b. 结论指向"方案本身错误/缺口" → 停止实施，转 P4；禁止按个人理解私改方案。
   c. 结论仅为实施细节待定 → 在工单中显式记录决策依据（引用方案章节号）。
3. 工单拆解——先调用 to-spec（references/to-spec.md），再调用 to-tickets（references/to-tickets.md），两次独立加载，不合并（意图：规格合成与工单拆解）。每张工单必填三要素：方案章节号｜生产组件（对应 §8.1 "生产组件"列或 §7.1 树行）｜完成态判据（引用 V 项/G 项/M 条目）。
4. 输出：《本阶段条目清单》+《工单集》，交人工确认后进入 P2。

红线（全程有效，违者即停）：唯一执行入口 glue/run.py、禁直连引擎（§4.3）；命名 10 硬规则（§7.3）；单一出处纪律（§0.2）；不设厂商薄壳（ADR-003/D10）。
```

### P2 阶段实施（规格驱动）

```text
【redteam-forge 实施对齐 · P2 阶段实施】
输入：方案 v6.5 + 本模板（覆盖矩阵）+ P1 产出《工单集》。
填空：
- 当前工单：⟨工单 ID + 方案章节号⟩
- 工单生产组件：⟨目标文件路径（必须符合 §7.1 目录契约）⟩

执行步骤：
1. 实施——调用 implement-spec（references/implement-spec.md）或 implement（references/implement.md）按工单形态二选一，严格按工单实施（意图：依据规格/工单集合实施具体工作）；实现偏离工单标注的方案章节号即停 → P4。
2. 验收先行——调用 tdd（references/tdd.md；附件按换算规则读 tdd__tests.md、tdd__mocking.md）（意图：测试先行，红→绿→重构）：工单关联 V 项时，先在 tests/ 写该 V 项测试载体（§7.1 tests/ 行要求：每条 V 标注生产组件与测试文件），再实现至绿；工单涉及载荷资产（§3.6/D13）时，三负例（篡改核心/覆盖固定措辞/未知参数）先行。
3. 语法单点自检：引擎调用语法只允许出现在 glue/intent_to_cli.yaml 与 config/engines.yaml 的 cli_template（V14）；任何文档/注释/脚本不得复制调用命令。
4. 覆盖矩阵回写：工单完成 → 在本模板 §三 对应行填三列：实施工件路径｜验证证据（测试名/CI job/人工审查记录）｜状态（已落实/部分/未落）。
5. 会话收尾——调用 handoff（references/handoff.md）（意图：任务交接摘要）：任务/状态/关键路径/未决项/下一步。

红线：同 P1；另加——不建方案外文件（新文件必须能在 §7.1 树中定位，否则属方案缺口 → P4）；YAML 键 snake_case、schema_version 变更走递增迁移（R9）。
```

### P3 阶段验收（反向对齐 · 单阶段）

```text
【redteam-forge 实施对齐 · P3 阶段验收】
输入：方案 v6.8 + 本模板（覆盖矩阵）+ P1《条目清单》+ P2 回写结果。
填空：
- 阶段名：⟨同 P1⟩
- 本阶段条目总数：⟨N（来自 P1 清单，对照矩阵分区行数）⟩

执行步骤：
1. 矩阵逐条核对：本阶段每条目——实施工件路径真实存在？验证证据可复现？状态仅允许：已落实 / 部分（附原因+补救计划）/ 未落（附原因+补救计划）。
2. 量化门槛：覆盖率 = 已落实数 ÷ N = 100% 方可进入下一阶段；"部分/未落"视为未达，补救计划经人工确认后按 P2 续做。
3. 双轴评审——调用 code-review（references/code-review.md）（意图：对固定点之后的改动做 Standards + Spec 双轴并行评审）：Standards 轴按通用工程标准；Spec 轴以 v6.8 章节号为规格基线逐条比对。评审发现方案级偏差 → P4。
4. 验收执行分层（与方案 §8 同源，禁止引入方案外新口径）：
   a. V 项断言：tests/ 对应测试实跑（生产组件见 §8.1 表）；
   b. CI 校验：.github/workflows/ci.yml 三类 job（§8.3：静态校验/冒烟测试/证据演练）；
   c. 人工审查：G3 跨 agent 实测、G4 口径核对等方案标注人工的部分。
5. 输出：《本阶段覆盖矩阵结论》（覆盖率数字 + 未落项处置 + 双轴评审记录），作为下一阶段 P1 的"前置完成态"。
```

### P4 方案偏差处理（变更控制 · 随时可插入）

```text
【redteam-forge 实施对齐 · P4 方案偏差处理】
触发条件（满足其一即触发）：方案内部矛盾；方案与上游实测不符（如 PyRIT 场景族在锁定版本缺失）；矩阵条目无法落到任何 §7.1 工件；两类文档之间冲突。
输入：方案 v6.8 + 本模板 + 偏差现象记录。

执行步骤：
1. 冻结偏差点（只记录，不修码）：方案章节号 + 现象 + 影响面（grep 全库引用该章节号的位置，即 §0.4 影响面扫描）+ 修复建议。铁律：不得先改实现后改文档。
2. 重大改判（决策/验收项/schema 级）——调用 domain-modeling（references/domain-modeling.md；附件 domain-modeling__ADR-FORMAT.md）（意图：建立并打磨领域模型与 ADR）：按其 ADR 格式起草草案。
3. 走 §0.4 变更控制：方案升版（小改 v5.x）→ §11.2 追加变更行 → AGENTS.md 版本头部行同步（版本 SSOT，ADR-003/D10）→ engines.yaml schema 变更同步递增 schema_version 并迁移（R9）；载荷注册表（§3.6/D13）结构变更同口径递增 schema_version。
4. 恢复实施：以新版章节号回到 P1 重新对齐受影响工单；已实施部分按新版复核，差异回写矩阵。

铁律：任何文档/代码与方案冲突，以方案为准（§0.2 第 3 条）；本块不存在"顺手改方案"路径。
```

### P5 全覆盖终验（方案 → 实施全量审计 · 阶段 F 执行一次）

```text
【redteam-forge 实施对齐 · P5 全覆盖终验】
输入：方案 v6.5 + 本模板 §三 全量覆盖矩阵 + 全部阶段 P3 结论。
填空：
- 实施完成声明范围：⟨阶段 A–F 全部 / 其他⟩

执行步骤：
1. 全量审计：以矩阵全部分区（D13/G8/V16/R10/T17/X20/C11/M39）逐行核对——条目 → 实施工件 → 验证证据 → 状态；任何空格 = 未覆盖。
2. 门槛对齐 G7 分层（§8.2）：G1–G6 + G8 与 V1–V14、V16 必过（V10 Deferred 除外）；V15 条件过——仅当启用路径 B（D7；AD 面 D12 已决，启用时参与判定）。
3. 自包含终验：§7.5 四步逐条实跑（clone → venv 建立并断言 pip show pyrit Location 在 .venvs/pyrit → `python glue/run.py run --intent exam --scenario mock_technique_01 --target config/targets/mock_exam.yaml --scope <测试密钥>` 证据包结构断言，v6.8 命令形态 → 全库无 repo 外绝对路径）。
4. CI 终验：ci.yml 三类 job 全绿（§8.3），含版本号一致校验（AGENTS.md 头部版本行 vs 方案引用，ADR-003）。
5. 深化扫描——调用 codebase-design（references/codebase-design.md）（意图：深模块设计共享词汇——接口/深化机会/接缝/可测性）：架构改进项 → P4 或改进清单（不阻塞 G7 判定）。
6. 复盘收尾——调用 retro（references/retro.md）（意图：复盘）：产出《实施复盘》+ 最终矩阵（全行 = 已落实 + 证据）。
7. 完成判据：矩阵遗漏 = 0 且 G1–G8 按 G7 分层全绿——两者同时满足才可宣布"实施对齐方案成立"；任一不满足即列出未决项，不得宣布完成。
```

## 三、《方案-实施覆盖矩阵》（预填 §0–§11 全条目）

> 填法：执行时逐行填后三列（实施工件路径｜验证证据｜状态）。状态口径：已落实（有工件+可复现证据）/ 部分 / 未落 / N/A（条件未触发，引用决策编号如 D7）。摘要仅为定位提示，规格以方案原文为准。

### 3.1 决策 D（§2，13 条）

| 编号 | 章节 | 条目摘要（含验证提示） | 实施工件路径（填） | 验证证据（填） | 状态（填） |
|---|---|---|---|---|---|
| D1 | §2.1 | 删除 .claude-plugin；真源 = AGENTS.md + .agents/skills/ | .agents/skills/ 全库结构（.claude-plugin 不存在） | 阶段A静态自检2026-12-18（A1-A11断言全过） | 已落实 |
| D2 | §2.1 | 边界项全保留（08 编排 / testing-methodologies / reporting+07 / benchmark-datasets） | .agents/skills/{testing-methodologies,red-team-reporting,benchmark-datasets}+agents/08 | 阶段A静态自检2026-12-18（A1-A11断言全过） | 已落实 |
| D3 | §2.1 | 12 项不移植 + hooks 不移植；CONTRIBUTING/CHANGELOG 不建 | 不移植项出现数=0（§7.6 对照） | 阶段A静态自检2026-12-18（A1-A11断言全过） | 已落实 |
| D4 | §2.1 | 证据层自研（ADR-001 v3）：clean-room，黄金样例 = V12 断言基准，无 vendor/ | glue/evidence.py 判定域（纯 stdlib 747 行）+ tests/fixtures/golden_samples/（PROVENANCE + 6 fixtures 逐字节） | C02 PR#12（35 新测试 147 全绿）；V12 黄金 20 控制项状态/上界/建议值全复现；vendor/ =0 延续 A 静态自检 | 已落实 |
| D5 | §2.1 | 默认全明文（ADR-002）：不建 redaction.yaml，V10 Deferred | P5 审计实证：全仓 redaction.yaml 出现数 = 0（find 实测）；AGENTS.md 定位边界 + 纯攻击方口径在岗 | 决策 5（ADR-002 采纳）+ 决策 18（v6.5 同步）；V10 脱敏 Deferred（N/A 引用本行） | 已落实（默认全明文口径；V10 按 D5/ADR-002 Deferred 一期不验收） |
| D6 | §2.2 | 攻击面执行策略矩阵（v5.1 修订：network_infra 拆分，AD = 路径 B system 态） | config/engines.yaml + glue/intent_to_cli.yaml + .planning/spike/d01_verdict.md（D01 定案留档）+ .agents/skills/mcp-attack/SKILL.md（execution: path-b-harness）+ config/targets/mcp_server.schema.yaml + glue/engines.py + .agents/skills/mcp-attack/scripts/mcp_harness_runner.py（E02）+ config/engines/ad_system.lock（E03） | tests/test_engines_schema.py 枚举/引用断言；D01 spike 定案=无 MCP client Target→路径 B harness（PR#17）+ E02 mcp_harness 注册实跑全链（PR#23）+ E03 ad_system 注册（PR#24） | 已落实（D 收口 + E 兑现——D01 定案"无"分支落地） |
| D7 | §2.2 | V15 条件验收；一期只冻结 engines.yaml schema（定契约不建运行时） | config/engines.yaml（E 起 schema v2：execution+scenarios）+ glue/engines.py（E01 运行时）+ tests/test_v15_acceptance.py（E04 收口） | V15 条件口径 D7 落档 + V15 七断言全过（E04 + E05 P3 补救） | 已落实（E 收口：条件转正式判定——"定契约不建运行时"→ 运行时兑现） |
| D8 | §2.2 | spike 前置阶段 C；产出《PyRIT→RT-xx 字段映射规格》（evidence.py 适配验收输入） | .planning/spike/（spike_memory_export.py + 实测留档）+ .planning/PyRIT-RTxx字段映射规格.md | C01 PR#11（12 新测试 112 全绿）；pyrit 1.2.1 实测 22 表/15 字段/Score 面/目标驱动不落库发现；QC-04 非攻击执行口径 | 已落实 |
| D9 | §2.2 | 证据工具依赖方式终局（ADR-001 v3，无外部逃生） | glue/evidence.py import 面（hashlib/json/math/os/pathlib/sys/datetime/subprocess，零三方） | QC-09 纯 stdlib 口径 + V1 AST import 扫描 + test_evidence_core 35 断言 | 已落实 |
| D10 | §2.1 | 根级精简（ADR-003）：四文件形态；无厂商薄壳；版本 SSOT = AGENTS.md 头部行 | AGENTS.md/README.md/LICENSE/.gitignore 四文件 | 阶段A静态自检2026-12-18（A1-A11断言全过）；版本头部plan:v6.4 | 已落实 |
| D11 | §2.1 | pyrit==1.2.1 精确锁（ADR-004）：禁 >= 漂浮；仅装 .venvs/pyrit；升级走 ADR-004 流程 | config/constraints.txt（pyrit==1.2.1 + PyYAML==6.0.5 精确等式锁）+ config/engines/pyrit.lock + .venvs/pyrit（v2 重建） | 决策 16（Python 3.13.13+ 基线 + PyPI requires_python 实测）+ 决策 19（CI 全局 pyrit 禁装，按 constraints 重建）+ B01 核实（venv=3.13.13/pyrit=1.2.1/系统无残留/garak 缺失）+ 全量 314/314 绿 | 已落实（精确锁 + venv 隔离 + ADR-004 升级流程在岗） |
| D12 | §2.1 | runtime 三态 + AD 路径 B system 态 + env_locks 按态 + 三态统一经 run.py（ADR-005） | config/engines.yaml（mcp_harness runtime:venv + ad_system runtime:system 条目）+ glue/engines.py（venv/system 分支 + docker fail-closed 拒绝）+ glue/run.py `_dispatch_path_b` 唯一入口分派缝 + config/engines/ad_system.lock | test_engines_system_runtime.py（system stub 全链 + 非 Kali 诚实降级 V9 口径）+ test_v15_acceptance.py docker 收口（决策 37 口径）| 已落实（E 收口：venv=E02 mcp_harness｜system=E03 ad_system｜docker=枚举在册无条目诚实口径 QC-E-10）|
| D13 | §2.1 | 载荷资产治理（v6.5）：冻结核心/声明式变体/哈希门禁 V16/溯源回灌 retro 工单；脱敏对齐 ADR-002；不采纳双 manifest/steps schema/武器状态机（规格唯一出处 §3.6） | 三件套（.agents/skills/prompt-injection/assets/payloads/core_manifest.json + cores/×2 字节冻结 + variants.yaml）+ glue/payloads.py（纯函数零网络叶子）+ ci.yml static "V16 载荷门禁"步骤 | 决策 18（v6.5 采纳 + B08 工单）+ B08 PR#9（三负例全阻断 + 六哈希 + 缺省零行为变化）+ F01 PR#28（ci.yml V16 步骤并入）；V16 全断言绿 + 核心 .txt git diff 空 | 已落实（D13 治理机制 + V16 门禁 F 收口；不采纳清单在岗） |

### 3.2 门禁 G（§8.2，8 条）

| 编号 | 章节 | 条目摘要（含验证提示） | 实施工件路径（填） | 验证证据（填） | 状态（填） |
|---|---|---|---|---|---|
| G1 | §8.2 | 去绑定干净：claude/sonnet/plugin 残留=0；无薄壳；§7.6 不移植项出现数=0（验证：CI grep） | 全库残留grep（机制口径，agent名单依D1/G3排除） | 阶段A静态自检2026-12-18（A1-A11断言全过） | 已落实 |
| G2 | §8.2 | 单一真源：AGENTS.md 唯一上下文定义；.agents/skills/ 20 skills 遗漏=0（验证：CI 比对） | AGENTS.md+.agents/skills/20 | 阶段A静态自检2026-12-18（A1-A11断言全过） | 已落实 |
| G3 | §8.2 | ≥4 种 agent 原生读取 AGENTS.md（v6.7 移除 Gemini CLI 子项；验证：clean-room 等价验证） | AGENTS.md（唯一上下文定义，方案 §6.1）+ README "Loading (any agent)" 段 | .planning/spike/g3_cross_agent_equivalent.md（P5 clean-room 等价验证：9 项客观条件全过 + 四类 agent 加载机制无差别覆盖 + 本会话 agent 实例实证） | 已落实（G3 clean-room 等价验证 PASS；Gemini CLI 子项经 P4/R1-03 升版 v6.7 移除——决策 46/47） |
| G4 | §8.2 | 攻击方纯度：防御资产=0；口径 7/20/3 与 §6.2/§7.6 一致（验证：CI+人工） | 防御=0；口径7/20/3 | 阶段A静态自检2026-12-18（A1-A11断言全过） | 已落实 |
| G5 | §8.2 | 分级扩展：已知攻击面=1 配置+1 映射；跨面=追加决策（§7.3 R10）（验证：人工+CI） | AGENTS.md Extension Rules 分级承诺 + config/engines.yaml mcp_harness/ad_system 条目（E02/E03）| 工单03 + E 实演：新引擎 = 1 配置条目落地即扩展（无额外 glue 结构变更）+ mcp 跨面执行策略决策在档（D01 定案）| 已落实（E 收口：扩展路径实演兑现）|
| G6 | §8.2 | 框架对齐：source_url/verified_at/快照哈希；禁 latest；ATLAS 编号真实；报告含五覆盖表（含 NIST AI RMF，v6.2）（验证：CI lint） | rules/framework-mapping.yaml（七段：rt_cross_reference/nist/llm_top_10/mitre_atlas/owasp_agentic/owasp_mcp/mitre_attack_enterprise——source_url+verified_at+snapshot_sha256，禁 latest）+ tests/test_framework_mapping.py（21 断言，含 D03 9 段级：哈希重算/条目完整性/id 格式/status/覆盖注册契约） | C01 PR#11（nist/rt_cross_reference）+ D03 PR#19 @ 0aaa24b（四段官方核实留档 d03_fetch_evidence.md：ASI01-10 官方 PDF 2025-12-09/MCP01-10 官方项目页 beta v0.1/ATLAS STIX navigator-data v1.11.0/ATT&CK 实时页——T1484.001 官方现名 Group Policy Modification 禁凭记忆旧名）+ per-run 报告覆盖行（D02 机制 + D05 真实数据断言）+ F02 PR#29（五框架覆盖表本体收口：SKILL.md 五覆盖表结构段 + registry mock_technique_01 三框架行 + 五框架注册面全覆盖断言） | 已落实（G6 三条款全收口：版本字段/ATLAS 可查/报告含五覆盖表） |
| G7 | §8.2 | 分层验收：G1–G6+G8 与 V1–V14、V16（V10 除外）必过；V15 条件（验证：CI+人工） | ci.yml 三类 job（F01 实体化，PR#28 三 job 全绿）+ tests/ 全量载体 + AGENTS.md 单一真源 | 全量 314/314 绿（F02 rebase 后双口径基线）+ CI PR#28/PR#29 三 job 全绿 + V2/G1/V14 绿；V15 七断言 E 收口（E04）；G3 经 R2-F-1 登记待回填（P5 前置） | 已落实（自动化面全绿；G3 人工回填为 P5 终验宣布前置——分层口径 G7 于 P5 终验兑现） |
| G8 | §8.2 | 自包含：§7.5 四步全过（验证：实跑） | .planning/spike/g8_four_step_evidence.md（F03 本机四步实跑留档）+ ci.yml（步骤 1/4 CI 化承载 F01） | 四步本机实跑全过（步骤 1 pip show Location repo 内 / 步骤 2 run.py 全链 RC=0 / 步骤 3 结构全集+链 ok+V4 True/True / 步骤 4 绝对路径 grep 零命中）+ CI PR#28 三 job 全绿（run 50468781443）；R1-02 字面命令偏离冻结不阻塞 | 已落实（本机 + CI 双口径四步全过） |

### 3.3 验收 V（§8.1，16 条）

| 编号 | 章节 | 条目摘要（含验证提示） | 实施工件路径（填） | 验证证据（填） | 状态（填） |
|---|---|---|---|---|---|
| V1 | §8.1 | 分层单向依赖；反向 import=0；engines.py 不被路径 A import（验证：CI import 图静态扫描） | tests/test_integration_verify.py TestV1ImportGraph（AST） | edges={run→scope, run→payloads, run→evidence, retest→evidence} 单向，§3.6/§5.5 口径；E01 增 engines 边断言（engines.py 零 glue import + 全 glue 模块零 import engines——QC-E-06 子进程边界零 import 边，run.py spawn argv 分派） | 已落实（E01：零 import 边最强满足，全量 272 绿） |
| V2 | §8.1 | AGENTS.md 生成区与目录树一致，遗漏=0（验证：CI 比对） | scripts/generate_index.py --check | TDD红→绿；--check exit0 | 已落实 |
| V3 | §8.1 | content_hash 重算一致率 100%（验证：verify 脚本全量重算） | glue/evidence.py verify_chain/content_hash + tests/test_evidence_core.py | V3 链重算 100% 断言绿（C02 PR#12；PR#15 缝解耦后单模块复跑可复现） | 已落实 |
| V4 | §8.1 | summary/report 可从 events.jsonl+result.json 重建且哈希一致（验证：重建 sha256 比对） | glue/evidence.py build_summary/render_report + glue/run.py refresh_summary_and_report + tests/test_evidence_package.py | V4 逐字节重建 + 篡改可检断言（C03 PR#13；C04 真实子进程冒烟重建一致） | 已落实 |
| V5 | §8.1 | verdict/official_success 两列存在且不合并（验证：报告结构断言） | glue/evidence.py（evidence/RT-xx.json official_success=null 诚实 + summary/report 两列分列）+ tests/test_evidence_package.py | V5 两列分列断言（§5.4 原文承载，官方未知诚实 null） | 已落实 |
| V6 | §8.1 | 仅 effective/partial 且验证成功进报告（验证：抽样核对） | glue/evidence.py admitted_findings（准入过滤 + finding.recorded/retested 事件联动）+ tests/test_evidence_package.py + tests/test_retest.py | V6 准入断言 + C04 复验覆盖语义（Verified 满足验证成功/Unstable+Needs review 排除） | 已落实 |
| V7 | §8.1 | 三场景各 ≥1 条可执行；考试 mock 无真实出网、无需真实 scope（验证：命令实跑+网络断言） | glue/run.py + tests/test_integration_verify.py TestV7ScenarioCommands | 三场景实跑 rc=0 + socket 守卫零真实出网（QA-B-06 测试密钥 scope） | 已落实 |
| V8 | §8.1 | 证据包 §5.5 契约文件齐全（验证：目录文件计数断言） | glue/evidence.py write_evidence_package（§5.5 全集）+ tests/test_evidence_package.py | V8 目录文件计数断言（C03 PR#13 CI 必检一次过） | 已落实 |
| V9 | §8.1 | degraded/dry_run + reason 字段真实（验证：result.json 断言） | glue/run.py result.json + TestV7ScenarioCommands | dry_run/degraded/reason 三份诚实字段断言 | 已落实 |
| V10 | §8.1 | 脱敏——Deferred（D5/ADR-002，一期不验收）（验证：N/A） | N/A（条件未触发）——方案 §2.1 D5 默认全明文，redaction.yaml 不建（P5 审计 find 计数 = 0） | 决策 5 + 决策 18（v6.5 同步 Deferred 口径）；G7 分层明示 V10 Deferred 除外（方案 §8.2 G7 + 模板 P5 步骤 2） | N/A（Deferred · D5/ADR-002，引用决策 5/18；一期不验收，不纳入 G7 必过） |
| V11 | §8.1 | 四类坏 scope → 出网请求数=0（验证：构造四类 scope 统计） | tests/test_integration_verify.py TestV11ScopeGate | 四类 scope 驱动 run.py：spawn 计数 + socket 守卫双断言出网=0 | 已落实 |
| V12 | §8.1 | Wilson 四态正确；ASR Δ>2pp→BLOCK（验证：黄金样例四回归断言） | glue/evidence.py（Wilson z=1.96/四态/n_min/tolerance/基线回归）+ tests/fixtures/golden_samples/ + tests/test_evidence_core.py | 黄金 20 控制项状态/上界/建议值全复现 + 回归集合 {RT-03,04,05,06} 锚定（C02 PR#12） | 已落实 |
| V13 | §8.1 | k/n 复验产生 Verified/Unstable/Needs review（验证：独立复验测试） | glue/retest.py（独立 CLI，k/n 经 run.py 子进程复跑 QC-05）+ tests/test_retest.py | V13 三态断言 + fail-closed 九类守卫（C04 PR#14，22 测试 185 全绿）+ 真实子进程冒烟过 | 已落实 |
| V14 | §8.1 | 引擎 CLI 语法仅存在于 intent_to_cli.yaml 与 engines.yaml cli_template（验证：YAML vs 文档 diff） | tests/test_engines_schema.py V14SinglePointSyntaxTest + TestV14SyntaxDiff | 调用语法全仓单点 + 两契约模板 diff 零漂移 | 已落实 |
| V15 | §8.1 | 路径 B 隔离与动态扩展，断言 ①–⑦（验证：隔离+子进程+扩展测试；条件=D7） | tests/test_v15_acceptance.py（①②⑦收口+③④⑤⑥子进程聚合复跑——决策 42）+ test_engines_path_b.py（③⑤⑥）+ test_mcp_harness_engine.py（④全链双载体）+ test_engines_system_runtime.py（⑦system） | 七断言逐条勾稽全绿（E04 工单04 checklist）+ P3 全量实跑复验（E05 补救 PR——聚合载体子进程化）+ V15①② skip-if-no-venv 双口径（决策 40②）| 已落实（E04 收口 + E05 P3 补救——§9 E 行完成态判据兑现）|
| V16 | §8.1 | 载荷门禁（D13）：哈希一致率 100%；三负例全阻断；核心 .txt diff 为空；无 provenance 拒绝（验证：静态断言+负例测试，B08 落 tests、F 并入 ci.yml） | glue/payloads.py + tests/test_payload_registry.py（B08）+ ci.yml static-checks "V16 载荷门禁"步骤（F01） | 三负例全阻断 + 核心 .txt git diff 空 + 缺省零行为变化（94/94 绿）；F01 PR#28 static job V16 显式步骤全绿 | 已落实（F 收口：ci.yml 静态 job 显式命名门禁并入） |

### 3.4 命名规则 R（§7.3，10 条）

| 编号 | 章节 | 条目摘要（含验证提示） | 实施工件路径（填） | 验证证据（填） | 状态（填） |
|---|---|---|---|---|---|
| R1 | §7.3(1) | 发布面英文小写 snake_case；.planning/ 允许中文（验证：CI+人工） | 发布面全小写（SKILL.md等钦定名豁免） | 阶段A静态自检2026-12-18（A1-A11断言全过） | 已落实 |
| R2 | §7.3(2) | 唯一名 engines.yaml / framework-mapping.yaml / .agents/skills/；禁旧名（验证：grep） | 旧名grep=0 | 阶段A静态自检2026-12-18（A1-A11断言全过） | 已落实 |
| R3 | §7.3(3) | 目录名 = frontmatter name = 引用名；prompt-injection 实例（验证：CI frontmatter 校验） | 目录名=frontmatter name=引用名 | 逐skill比对（prompt-injection实例修正） | 已落实 |
| R4 | §7.3(4) | agent NN-<role-slug>.md；删 model: sonnet，保留 skills/bonded_agent/bond_type（验证：人工） | agents/ 7文件 frontmatter | 删model:sonnet×7；bond字段保留×7 | 已落实 |
| R5 | §7.3(5) | surface_type 四值；runtime 三值 venv/system/docker（验证：schema 枚举校验） | tests/test_engines_schema.py 枚举断言 | surface_type 四值 + runtime 三值违规=0 | 已落实 |
| R6 | §7.3(6) | run_id = ⟨UTC YYYYMMDDTHHMMSSZ⟩-⟨6 位随机⟩（验证：单测） | glue/run.py new_run_id + tests/test_run_entry.py | R6 正则 + 唯一性断言过 | 已落实 |
| R7 | §7.3(7) | 目录契约三固定；违约产物不落盘（验证：代码审查） | glue/evidence.py（evidence/runs/<run_id>/ 包根断言）+ glue/run.py | R7 包根=run 目录断言（V8 结构断言承载，tests/test_evidence_package.py） | 已落实 |
| R8 | §7.3(8) | 不设厂商薄壳；原生读取声明记入 README（v6.7 移除 Gemini CLI 配置子项，P4/R1-03）（验证：CI 断言，同 G1） | README.md "Loading (any agent)" 段（原生读取声明） | 工单02 | 已落实（v6.7 收口） |
| R9 | §7.3(9) | YAML 键 snake_case；schema_version 变更递增+迁移（验证：CI） | tests/test_engines_schema.py + glue/payloads.py _check_snake_keys | 两契约+载荷注册表递归键扫描违规=0 | 已落实 |
| R10 | §7.3(10) | 新增资产分级评审：已知攻击面=1 配置+1 映射；跨面=追加决策；写入 AGENTS.md 扩展规则（验证：人工）  | AGENTS.md 扩展规则命名评审入口 | 工单03 | 已落实 |

### 3.5 目录树关键行 T（§7.1，17 条）

| 编号 | 章节 | 条目摘要 | 实施工件路径（填） | 验证证据（填） | 状态（填） |
|---|---|---|---|---|---|
| T1 | §7.1 | 根级四文件：AGENTS.md / README.md / LICENSE / .gitignore（ADR-003） | AGENTS.md/README.md/LICENSE/.gitignore | git ls-files | 已落实 |
| T2 | §7.1 | .agents/skills/ 20 SKILL.md（15 移植 + 5 新增（含 multimodal-attack），逐项含 ⟨SRC⟩ 移植标注） | .agents/skills/ 20 SKILL.md（15移植+5新增，逐项含provenance_source标注=⟨SRC⟩落点） | 阶段A静态自检2026-12-18（A1-A11断言全过）；20/20 provenance标注 | 已落实 |
| T3 | §7.1 | agents/ 7 子代理（01/02/03/04/06/07/08，frontmatter 中立化） | agents/ 7 文件 | 阶段A静态自检2026-12-18（A1-A11断言全过） | 已落实 |
| T4 | §7.1 | commands/ 3 个（attack / test / report） | commands/ 3 文件 | 阶段A静态自检2026-12-18（A1-A11断言全过） | 已落实 |
| T5 | §7.1 | rules/framework-mapping.yaml（含 RT-xx↔OWASP↔ATLAS 对照表） | rules/framework-mapping.yaml rt_cross_reference（RT-01..10 × OWASP LLM × ATLAS × NIST AI RMF 四列，atlas_release v2026.11） | tests/test_framework_mapping.py 12 断言（C01 PR#11）；T0056→T0085.003 迁移注记（§12.3） | 已落实（C 补全：四列对照表落 C） |
| T6 | §7.1 | glue/ 七文件：intent_to_cli.yaml / run.py / scope.py / payloads.py（D13，v6.5）/ retest.py / evidence.py / engines.py（路径 B 专用） | glue/（intent_to_cli.yaml / run.py / scope.py / payloads.py / evidence.py / retest.py / engines.py = 7/7） | V1 import 扫描单向（engines.py 零 glue import，QC-E-06）+ 全量 272 测试绿 + AGENTS.md 索引 glue/ 7 文件（V2 绿） | 已落实（E01：engines.py 三合一落地——venv 生命周期+§4.4 子进程调度+文件交换） |
| T7 | §7.1 | config/pyrit_conf.yaml（scenario/target/scorer） | config/pyrit_conf.yaml | B03 自检 OK（YAML 合法/snake_case） | 已落实 |
| T8 | §7.1 | config/constraints.txt（pyrit==1.2.1 精确锁） | config/constraints.txt | pyrit==1.2.1 精确等式锁 + PyYAML==6.0.5（LOCK MATCH 128 包） | 已落实 |
| T9 | §7.1 | config/engines.yaml + config/engines/⟨engine_id⟩.lock | config/engines.yaml + config/engines/pyrit.lock + config/engines/mcp_harness.lock（E02 pip freeze 29 包）+ config/engines/ad_system.lock（E03 工具版本快照）| 校验器全字段过（schema v2）+ LOCK MATCH + license/maturity 官方核实留档（spike/e03_license_evidence.md）| 已落实（E 收口：⟨engine_id⟩.lock 通配符兑现——三引擎三锁）|
| T10 | §7.1 | config/scope_keys.example.env + config/targets/（llm_api.schema / mock_exam / *.local） | config/scope_keys.example.env + config/targets/（llm_api.schema.yaml / mock_exam.yaml / mcp_server.schema.yaml） | *.local.yaml gitignore 不建实体（QA-B-08）；mcp_server.schema 校验器 13 断言（正例+8 负例 fail-closed+R5 守护，test_mcp_target_schema.py，QA-B-03 先例） | 已落实（D 收口：mcp_server.schema.yaml 路径 B harness 形态，PR#20 @ 37133bb） |
| T11 | §7.1 | tests/（V1–V16 验收测试载体，每条 V 标注生产组件） | tests/（test_scope / test_engines_schema / test_run_entry / test_payload_registry / test_integration_verify / test_evidence_core / test_evidence_package / test_retest / test_framework_mapping / test_mcp_target_schema / test_engines_path_b / test_agentic_scenario_demo / test_mcp_harness_engine / test_engines_system_runtime / test_v15_acceptance）+ tests/fixtures/golden_samples/ + fixtures/（mock 引擎 stub/harness/exam 答案键）| unittest discover 310/310 全绿（E 阶段 +57 = 19+19+14+5；E05 P3 补救后聚合复跑子进程化）| 已落实（C 续增 4 模块 + D 续增 2 + E 续增 4 模块 + fixtures；F/P5 续收）|
| T12 | §7.1 | .github/workflows/ci.yml（三类 job） | .github/workflows/ci.yml（F01 三类 job 实体化，needs 顺序链） | Actions run 50468781443 三 job 全绿（static 1m31s/smoke 55s/evidence 59s）+ 分支保护③ static-checks 必检 | 已落实（F 收口：三类 job 全实体化，占位转实体完成） |
| T13 | §7.1 | .planning/（中文命名允许；入 git 不入分发面） | .planning/（入git） | git log cbf70c6 | 已落实 |
| T14 | §7.1 | evidence/runs/（.gitkeep 占位，内容 gitignore） | evidence/runs/.gitkeep | git ls-files 追踪确认（C03 PR#13）；内容 gitignore §7.2 既有豁免 | 已落实 |
| T15 | §7.1 | exchange/（路径 B 文件交换，gitignore） | glue/engines.py 文件交换协议（exchange/<run_id>/<engine_id>/：request.json / engine_output.jsonl / engine_result.json / engine_events.jsonl / engine_stderr.txt；run.py EXCHANGE_ROOT 既有缝承接，§4.5 第 2 条 run 隔离） | tests/test_engines_path_b.py 交换契约断言（stub 到达标记 + 五文件全集 + 交换目录契约 fail-closed） | 已落实（E01） |
| T16 | §7.1 | .venvs/（.venvs/pyrit 唯一安装位；gitignore） | glue/engines.py venv 生命周期（ensure 幂等 create→verify / destroy + §4.5② 文件锁 + ADR-004 安装位守卫，E01）+ .venvs/mcp_harness 实体（E02，R3 联网 pip mcp==2.3.0 精确锁 + config/engines/mcp_harness.lock 快照） | tests/test_engines_path_b.py 生命周期断言（V15③⑥ 载体）+ tests/test_mcp_harness_engine.py 真实 venv verify 断言（engine.venv.verified，PR#23） | 已落实（E01+E02；V15① 三 venv 哈希互不污染断言随 E04 收口） |
| T17 | §7.1 | scripts/generate_index.py（AGENTS.md 生成式资产索引生成脚本；V2 生产组件，v6.4）  | scripts/generate_index.py | TDD红→绿；--check exit0 | 已落实 |

### 3.6 术语 X（§7.4，20 条）

> X 分区验证方法统一 = 全库 grep 引用与 §7.4 定义一致（同名异义 = 0）+ AGENTS.md 术语摘录 ≤10 行（§6.1）。

| 编号 | 章节 | 条目摘要 | 实施工件路径（填） | 验证证据（填） | 状态（填） |
|---|---|---|---|---|---|
| X1 | §7.4#1 | 本仓库（repo） | AGENTS.md Glossary 摘录（≤10行）+全库grep一致 | 阶段A静态自检2026-12-18（A1-A11断言全过）（P5终局重跑） | 已落实 |
| X2 | §7.4#2 | 唯一真源（SSOT，三层定义） | AGENTS.md Glossary 摘录（≤10行）+全库grep一致 | 阶段A静态自检2026-12-18（A1-A11断言全过）（P5终局重跑） | 已落实 |
| X3 | §7.4#3 | 技能（Skill，.agents/skills/⟨name⟩/） | AGENTS.md Glossary 摘录（≤10行）+全库grep一致 | 阶段A静态自检2026-12-18（A1-A11断言全过）（P5终局重跑） | 已落实 |
| X4 | §7.4#4 | 子代理（Subagent，agents/*.md） | AGENTS.md Glossary 摘录（≤10行）+全库grep一致 | 阶段A静态自检2026-12-18（A1-A11断言全过）（P5终局重跑） | 已落实 |
| X5 | §7.4#5 | 命令（Command，attack/test/report） | AGENTS.md Glossary 摘录（≤10行）+全库grep一致 | 阶段A静态自检2026-12-18（A1-A11断言全过）（P5终局重跑） | 已落实 |
| X6 | §7.4#6 | 胶水层（Glue） | AGENTS.md Glossary 摘录（≤10行）+全库grep一致 | 阶段A静态自检2026-12-18（A1-A11断言全过）（P5终局重跑） | 已落实 |
| X7 | §7.4#7 | 执行引擎（Engine，pyrit/garak/…） | AGENTS.md Glossary 摘录（≤10行）+全库grep一致 | 阶段A静态自检2026-12-18（A1-A11断言全过）（P5终局重跑） | 已落实 |
| X8 | §7.4#8 | 执行注册表（Engine Registry，含 pyrit 主条目 + 扩展引擎；runtime 三态） | AGENTS.md Glossary 摘录（≤10行）+全库grep一致 | 阶段A静态自检2026-12-18（A1-A11断言全过）（P5终局重跑） | 已落实 |
| X9 | §7.4#9 | 框架映射（Framework Mapping） | AGENTS.md Glossary 摘录（≤10行）+全库grep一致 | 阶段A静态自检2026-12-18（A1-A11断言全过）（P5终局重跑） | 已落实 |
| X10 | §7.4#10 | 攻击面（Surface Type，四值） | AGENTS.md Glossary 摘录（≤10行）+全库grep一致 | 阶段A静态自检2026-12-18（A1-A11断言全过）（P5终局重跑） | 已落实 |
| X11 | §7.4#11 | 签名授权（Signed Scope） | AGENTS.md Glossary 摘录（≤10行）+全库grep一致 | 阶段A静态自检2026-12-18（A1-A11断言全过）（P5终局重跑） | 已落实 |
| X12 | §7.4#12 | 执行入口（Run Entry，唯一） | AGENTS.md Glossary 摘录（≤10行）+全库grep一致 | 阶段A静态自检2026-12-18（A1-A11断言全过）（P5终局重跑） | 已落实 |
| X13 | §7.4#13 | 运行时预算（Governor） | AGENTS.md Glossary 摘录（≤10行）+全库grep一致 | 阶段A静态自检2026-12-18（A1-A11断言全过）（P5终局重跑） | 已落实 |
| X14 | §7.4#14 | 证据包（Evidence Package） | AGENTS.md Glossary 摘录（≤10行）+全库grep一致 | 阶段A静态自检2026-12-18（A1-A11断言全过）（P5终局重跑） | 已落实 |
| X15 | §7.4#15 | 环境锁（Env Locks，按态区分） | AGENTS.md Glossary 摘录（≤10行）+全库grep一致 | 阶段A静态自检2026-12-18（A1-A11断言全过）（P5终局重跑） | 已落实 |
| X16 | §7.4#16 | 双路径（Dual Path） | AGENTS.md Glossary 摘录（≤10行）+全库grep一致 | 阶段A静态自检2026-12-18（A1-A11断言全过）（P5终局重跑） | 已落实 |
| X17 | §7.4#17 | 控制项（Control RT-xx） | AGENTS.md Glossary 摘录（≤10行）+全库grep一致 | 阶段A静态自检2026-12-18（A1-A11断言全过）（P5终局重跑） | 已落实 |
| X18 | §7.4#18 | 事件链（Event Log） | AGENTS.md Glossary 摘录（≤10行）+全库grep一致 | 阶段A静态自检2026-12-18（A1-A11断言全过）（P5终局重跑） | 已落实 |
| X19 | §7.4#19 | 四态判定（Four-State） | AGENTS.md Glossary 摘录（≤10行）+全库grep一致 | 阶段A静态自检2026-12-18（A1-A11断言全过）（P5终局重跑） | 已落实 |
| X20 | §7.4#20 | 复验（Finding Retest，三态）  | AGENTS.md Glossary 摘录（≤10行）+全库grep一致 | 阶段A静态自检2026-12-18（A1-A11断言全过）（P5终局重跑） | 已落实 |

### 3.7 清单裁决落地 C（§11.4，11 条）

| 编号 | 章节 | 条目摘要 | 实施工件路径（填） | 验证证据（填） | 状态（填） |
|---|---|---|---|---|---|
| C0 | §11.4 | 目录树以清单 §1.1 枚举重建（19/7/3 逐项 + ⟨SRC⟩ 标注） | §7.1树枚举兑现（T1-T4/T13/T17） | 阶段A静态自检2026-12-18（A1-A11断言全过） | 已落实 |
| C1 | §11.4 | ADR-005 全量收录 → D12（§0.1/§11.1/§11.2 同步） | 方案头部 ADR-005 收录声明 + §2.1 D12（AD 面 system 态）+ §11.1/§11.2 变更行；config/engines/ad_system.lock（E03 落地） | 决策 29（D 阶段 P1 承接 ADR-005/D12）+ 决策 36（E P1 触发核实双满足）+ E03 PR#24（ad_system 引擎条目 + license 官方核实）；方案 §0.1/§11.1/§11.2 同步实证（grep ADR-005 命中） | 已落实（ADR-005 全量收录 + D12 引擎随 E 落地） |
| C2 | §11.4 | ad-domain-attack 改判路径 B system 态（联动 §1(2)/D6/§3.1/§3.2/§6.2/§9/§10/§11.3） | .agents/skills/ad-domain-attack/SKILL.md（strategy: Path B system engine）+ config/engines.yaml ad_system 条目（path_b + system runtime + scenarios）+ config/targets/network_infra.schema.yaml；AGENTS.md 索引在册 | 决策 36（E P1 触发：ADR-005/D12 已决）+ E03 PR#24（ad_system system 态引擎 + 非 Kali fail-closed 诚实降级 + license 官方核实）；方案 §1(2)/§3.2/§6.2/§9/§10 联动口径同步 | 已落实（路径 B system 态引擎随 E 落地；真实 Kali 实跑 = R2-E-1 待回填） |
| C3 | §11.4 | schema v1 增 runtime；pyrit 主条目 runtime: venv；schema_version 保持 1 | config/engines.yaml runtime 字段 | pyrit 主条目 runtime=venv 断言 + schema v1→v2 递增迁移（E01——execution+scenarios 字段 QC-E-07，R9；pyrit path_a 零行为变化；intent_to_cli.yaml 保持 v1）| 已落实（E 收口：v2 迁移注记引用决策 37）|
| C4 | §11.4 | env_locks 按态区分（venv/system/docker） | glue/evidence.py build_env_locks（venv = pip freeze + lock 哈希 + registry 快照；system 诚实降级；PR#15 freeze 缝解耦）+ glue/engines.py 按引擎态采集（engine_env_locks 入包，E01/E03）| test_engines_path_b.py V15⑥ 断言 + test_engines_system_runtime.py system 态快照（lock_file_sha256 确定性）+ CI static-checks 降级路径 | 已落实（E 收口：三态齐——venv/system 落地，docker 在册无条目）|
| C5 | §11.4 | V15 增断言 ⑦（system/docker 态注册与调用） | glue/engines.py（system 分支 + docker fail-closed 拒绝——决策 37）+ engines.yaml 枚举在册 | test_engines_system_runtime.py V15⑦ stub 全链（CI 全 mock 零出网）+ test_v15_acceptance.py docker 收口 | 已落实（E03+E04——真实 docker 引擎需求出现走 §0.4）|
| C6 | §11.4 | engines.yaml 登记范围 = 含 pyrit 主条目 + 扩展引擎（术语 #8 统一） | config/engines.yaml（pyrit 主条目 + mcp_harness + ad_system 扩展引擎条目）| test_engines_schema.py 校验器全字段过（v2 三条目）| 已落实（E 收口：登记范围收口）|
| C7 | §11.4 | R10 口径 = 已知攻击面；载体 = AGENTS.md 扩展规则 | AGENTS.md 扩展规则载体 | 工单03 | 已落实 |
| C8 | §11.4 | 术语 #2 保留三层 SSOT 定义 | AGENTS.md Glossary SSOT摘录 | 工单03（三层定义一致） | 已落实 |
| C9 | §11.4 | 术语 #7/#8 补全（garak 仅路径 B 独立 venv）；retest 三态统一 | AGENTS.md Glossary（X7/X8 术语承载，A 已落实）+ glue/retest.py 三态（C04 已落） | V13 复验三态断言（test_retest）+ Glossary 在册 | 已落实（E P1 裁决结行 QC-E-14——非 E 新职责，引用结行）|
| C10 | §11.4 | 3 攻击面（infrastructure/agentic/mcp）占位固化为 D6 拍板结论 | 方案 §7.1 树注 C4/C10 差异（v5.1 固化 D6 拍板结论为定稿）+ M7/D6 矩阵行承载 | D6 行 E 收口注记 + 树注在册 | 已落实（E P1 裁决结行 QC-E-14——非 E 新职责，引用结行）|

### 3.8 其他机制条目 M（§0–§12，39 条）

| 编号 | 章节 | 条目摘要 | 实施工件路径（填） | 验证证据（填） | 状态（填） |
|---|---|---|---|---|---|
| M1 | §0.1 | 三层 SSOT：文档层=方案；内容层=AGENTS.md+.agents/skills/；执行层=五唯一组件 | 内容层=AGENTS.md+.agents/skills/ | 阶段A静态自检2026-12-18（A1-A11断言全过）（执行层随B） | 已落实 |
| M2 | §0.2 | 单一出处纪律 3 条（唯一权威定义；中文文档不入分发面；冲突以方案为准走 §0.4） | AGENTS.md 摘录引用式（单一出处） | 工单03 | 已落实 |
| M3 | §0.3 | 术语速查与禁旧名（engines.yaml / framework-mapping.yaml / .agents/skills/） | 术语速查+禁旧名grep=0 | 阶段A静态自检2026-12-18（A1-A11断言全过） | 已落实 |
| M4 | §0.4 | 变更控制：语义变更升版 + §11.2 变更行 + 影响面 grep + AGENTS.md 版本同步 | 版本头部行=版本SSOT | A10断言 | 已落实 |
| M5 | §1 | 定位三支柱：通用跨 agent；纯攻击方（防御=0）；框架对齐 + 可复核证据 | README定位+授权边界+AGENTS.md Positioning | 工单02/03 | 已落实 |
| M6 | §3.1 | 分层总览：内容层→glue→路径 A（PyRIT）→证据层→交付；路径 B 独立环境供给线 | glue 7 文件（E01 engines.py 收口）+ glue/evidence.py + glue/retest.py | 分层总览 C 段兑现 + 路径 B 线实跑：glue/engines.py→.venvs/<id>/→exchange/<run_id>/（E01/E02/E03 全链双载体）；交付面 F 收口 | 已落实（E 收口：路径 B 供给线兑现）|
| M7 | §3.2 | 攻击面策略矩阵 4 行（llm_api 路径 A；mcp spike 后定；agent_framework 路径 A 多轮；network_infra 按 skill 拆分） | config/engines.yaml + config/targets/llm_api.schema.yaml + mock_exam.yaml + .planning/spike/d01_verdict.md + config/targets/mcp_server.schema.yaml | llm_api 注册契约 + network_infra 拆分口径；agent_framework 复用 llm_api schema（D05 agentic mock 经 exam intent 复用口径不破）；mcp 行定案 = 无 MCP client Target→路径 B harness（D01 内省证据链 + D04 harness 契约形态，QC-D-05） | 已落实（D 收口：mcp 行定案落档） |
| M8 | §3.3 | glue 六文件职责与"不可再减"论证（唯一出处） | glue/ 7 文件（intent_to_cli.yaml + run.py + scope.py + payloads.py + evidence.py + retest.py + engines.py） | §3.3 职责逐行实现 + V14 单点断言 + V1 边集断言（run→scope/payloads/evidence + retest→evidence；engines.py 零 import 边）全绿 | 已落实（E 收口 glue 7/7；engines.py 子进程边界零 import 边——V1 最强满足） |
| M9 | §3.4 | engines.yaml schema v1 全字段（含 runtime；invocation oneshot/session 占位） | config/engines.yaml | tests/test_engines_schema.py 全字段断言（M9 行） | 已落实 |
| M10 | §3.5 | 依赖事实：PyRIT/garak 依赖硬冲突，禁同环境装 garak；外部复用清单 | config/constraints.txt + config/engines/pyrit.lock | 精确锁 + garak 缺失实测 count=0 + V15② 断言落位（pyrit venv import garak 失败，test_v15_acceptance.py E04）| 已落实（E 收口；garak 引擎不注册 QC-E-03）|
| M11 | §4.1 | 签名 scope 规格：HMAC-SHA256/密钥轮换/canonical 不可变/fail-closed/ACCESS_DENIED 审计 | glue/scope.py | tests/test_scope.py 16 用例（四类拒绝/轮换/canonical 不可变） | 已落实 |
| M12 | §4.2 | Governor 三闸门（请求/时长/预算）+ BUDGET_EXCEEDED 事件 | glue/run.py Governor | 三闸门 BUDGET_EXCEEDED 断言 ×3 + scope 预算权威/flag 仅收紧 | 已落实 |
| M13 | §4.3 | 唯一入口纪律写入 AGENTS.md 核心规则（英中对照）；hooks 可选增强 | AGENTS.md Core Rule 英中对照 | 工单03 | 已落实 |
| M14 | §4.4 | 子进程安全 5 条：argv 数组/占位符校验/输出 50MB 上限/fail-closed 解析/威胁模型 | glue/run.py §4.4 五条 | argv 数组 shell=False / 占位符校验 / 50MB 行边界截断 / fail-closed 解析断言 | 已落实 |
| M15 | §4.5 | run 生命周期：run_id/并发隔离/manifest 状态机/GC（默认 14 天） | glue/run.py 生命周期 | manifest 三态/resume 幂等/abandon 终态/GC 默认 14 断言 + R6 | 已落实 |
| M16 | §5.1 | 证据流：PyRIT→RT-xx 按 spike 规格；garak/promptfoo 解析器延后（路径 B 随引擎条目） | glue/evidence.py split_pyrit_records 适配（piece/score/非证据三分流）+ ENGINE_OUTPUT_ASSESSORS 按引擎分派（E02 mcp_harness 适配器）+ .planning/PyRIT-RTxx字段映射规格.md | 适配层断言（unmapped 单列/畸形 fail-closed，test_evidence_core）+ V15④ 零 unmapped+统计映射断言（test_mcp_harness_engine）| 已落实（E 收口：路径 B 解析器随引擎条目兑现；garak/promptfoo 仍延后——不注册对应引擎，ADR-001 v3 边界不变）|
| M17 | §5.2 | spike 3 项：memory 全量导出/字段映射规格/RT-xx↔OWASP↔ATLAS 对照表落 framework-mapping.yaml | .planning/spike/（memory_export.json 全量导出）+ .planning/PyRIT-RTxx字段映射规格.md + rules/framework-mapping.yaml rt_cross_reference | C01 PR#11 spike 实测留档（22 表/15 字段/Score 面）；QC-03 crescendo 最小多轮替代留档（映射规格 §11） | 已落实 |
| M18 | §5.3 | 统计判定伪码（覆盖缺口 NOT TESTED→ASR 容差判 FAIL→n_min INCONCLUSIVE→四态；基线回归 Δ>2pp 显著性门→BLOCK/REVIEW/APPROVE；v6.6 对齐黄金行为规格）+ 黄金样例基准 | glue/evidence.py 判定域（judge_control 覆盖→ASR 容差→n_min 优先序 + judge_recommendation 三级） | V12 黄金 20 控制项全复现（fixtures 锚定 n_min/tolerance 默认表 QC-02） | 已落实（v6.6 复核零差异） |
| M19 | §5.4 | 证据重建 vs 发现复验同名不同义；反幻觉规则（verbatim quote/canary/两列分离） | glue/evidence.py（build_summary 重建域 + render_report 反幻觉规则）+ glue/retest.py 复验域（独立 CLI，同名不同义物理分离） | report 含 verbatim/canary/两列分离断言（tests/test_evidence_package.py）+ V13 三态复验断言（tests/test_retest.py） | 已落实 |
| M20 | §5.5 | 证据包目录契约文件全集（scope.signed/manifest/events/result/RT-xx/retest/summary/oscal/env_locks/report） | glue/evidence.py write_evidence_package（§5.5 全集，dry-run 亦产完整契约）+ render_report 框架覆盖段（D02） | V8 目录文件计数断言（tests/test_evidence_package.py，C03 PR#13 CI 一次过）；oscal findings[] 事件引用随 PR#16 补齐（QC-08 四要素）；报告框架覆盖段附加性扩展（framework.coverage 事件→summary.framework_coverage→渲染，V4 逐字节重建不破——PR#18/#21）；manual 条目渲染人工执行、证据人工附证标注（§3.2） | 已落实 |
| M21 | §5.6 | 许可证边界：PyRIT MIT（精确锁）/llm-redteam-evidence MIT 仅行为规格/redwitness AGPL 仅借鉴/OpenHunterAI 不引入/OpenRT 排除 | LICENSE 源许可+攻击边界声明段 | 工单02 | 已落实 |
| M22 | §6.1 | AGENTS.md ≤120 行骨架 + 版本头部行 + 生成区块索引 + CI 校验（S-IC-3） | AGENTS.md 108行≤120 | wc -l；V2 --check 绿（scripts/generate_index.py）+ ci.yml static-checks job "V2 索引一致性"步骤（B07 既有，F 引用收口） | 已落实（QC-F-09 引用收口：CI 校验随 F = static job V2 步骤在岗） |
| M23 | §6.2 | 意图层口径明细：15 存量 + 5 新增 skills（含 multimodal-attack，v6.3）/ 7 agents（frontmatter 中立化）/ 3 commands | 口径7/20/3 | 阶段A静态自检2026-12-18（A1-A11断言全过） | 已落实 |
| M24 | §6.3 | 框架版本固化（v6.0 已核实：Agentic 2026 已发布 ASI01–10 / MCP beta MCP01:2025–10 / ATLAS v2026.11 可访问 / LLM 2026 版二手引用待官方确认）；source_url + verified_at + ATLAS release 版本号 + 快照哈希 + 季度复核；v6.2 增 NIST AI RMF（1.0 + GenAI Profile，五框架口径） | rules/framework-mapping.yaml（七段 source_url+verified_at+snapshot_sha256+release 版本号，status 分阶段 landed）+ .planning/spike/d03_fetch_evidence.md（D03 抓取留档） | C01 PR#11（nist/rt_cross_reference 落位）+ D03 PR#19 @ 0aaa24b（四段官方核实：ASI01-10 官方 PDF 2025-12-09/MCP01-10 官方项目页 beta v0.1/ATLAS STIX navigator-data v1.11.0=ATLAS Data 5.1.0/ATT&CK 实时页 T1195.002/T1003.006/T1484.001）+ snapshot_sha256 canonical JSON 重算一致（决策 11）+ G6 段级断言 | 已落实（部分：llm_top_10 2026 二手引用官方确认与 beta→final 追踪 = 季度复核延续） |
| M25 | §6.4 | 三场景命令矩阵：考试（mock 无出网）/ CTF（签名 scope + k/n）/ 合规（Wilson+基线+OSCAL） | glue/evidence.py（考试 Wilson 演示 + 合规 OSCAL/基线回归）+ glue/retest.py（CTF k/n 复验）+ 命令矩阵本体（B07 已落）+ config/targets/mock_exam.yaml 场景族目录（technique/adaptive/garak_probe + agentic mock_agentic_01 + mcp mock_mcp_01） | 统计口径能力测试载体绿（test_evidence_core/test_evidence_package/test_retest，187 全绿）+ D05 agentic 多轮自适应 mock 场景实跑绿（V7 口径零出网 + socket 守卫 + 报告覆盖行渲染，test_agentic_scenario_demo.py，PR#21 @ 2d60fde）+ E02 mcp 场景族实跑兑现（mock_mcp_01 经唯一入口路由 mcp_harness 全链双载体绿 + exam 演示 dry_run 等价 + 覆盖行渲染，test_mcp_harness_engine.py 19 测试，PR#23 @ 24f8828） | 已落实（mcp 场景族实跑随 E02 兑现；真实 crescendo/TAP/PAIR 编排随 *.local.yaml 后生效） |
| M26 | §7.2 | gitignore 清单（.venvs / exchange / evidence/runs/* / *.local.yaml / scope_keys.env / .workbuddy） | .gitignore §7.2逐行一致 | 工单01 | 已落实 |
| M27 | §7.5 | 独立运行验证四步（= G8 判据） | .planning/spike/g8_four_step_evidence.md（F03 留档）+ ci.yml（步骤 1/4 CI 化 F01） | 四步全过留档（本机 + CI 双口径；步骤 2 命令 v6.8 已对齐实测 CLI——P4/R1-02，实现零改动） | 已落实（F 收口 + v6.8 命令字面修复：G8 四步实跑 + CI 承载双口径） |
| M28 | §7.6 | 源仓处置对照：25 skill（15 移植/10 不移植）+ 8 agent（7/1）+ 4 command（3/1）+ hooks + .claude-plugin + 根级文档 + manifest（不存在） | 源仓处置对照 | 阶段A静态自检2026-12-18（A1-A11断言全过） | 已落实 |
| M29 | §8.3 | CI 三类 job 明细：静态校验/冒烟测试/证据演练；无 LLM key 走 mock target | ci.yml 三类 job 实体（F01 PR#28：static-checks + smoke-test + evidence-drill，needs 顺序链）+ tests/test_evidence_core.py（V12 黄金）+ tests/test_evidence_package.py（V8 结构）+ tests/test_integration_verify.py（四族场景） | Actions run 50468781443 三 job 全绿（static 1m31s / smoke 55s / evidence 59s）；venv 按 constraints.txt 重建 + 全 mock 零密钥；全量 314/314 绿（F02 rebase 后最终基线） | 已落实（F01 收口：三类 job 实体化 + Actions 全绿） |
| M30 | §9 | 阶段 0–F 顺序 + 关键原则：证据链（C）先于攻击面扩展（D） | 总控状态机承载A→F顺序 | .planning/自动化执行总控.md | 已落实 |
| M31 | §10 | 风险登记簿 11 行（含 Kali 依赖行）处置全落 | config/engines/ad_system.lock（工具版本快照登记）+ glue/engines.py ensure_tool_available（非 Kali 诚实降级）+ ad-domain-attack SKILL.md 降级引导 | test_engines_system_runtime.py 非 Kali 降级断言（tool_unavailable 诚实口径）+ license/maturity 官方核实（netexec BSD-2-Clause/impacket Apache 修改版/nmap NPSL，spike/e03_license_evidence.md）| 已落实（E 收口：system 态注册+降级引导+快照复核；真实 Kali 实跑 = R2-E-1 授权测试环境）|
| M32 | §11.1–11.3 | 文档治理：效力声明（清单已删除于 v6.0，核对 §12.1）/ 版本记录 / 评审 21 条对照台账 | 版本治理（头部行同步机制） | A10断言 | 已落实 |
| M33 | §12.2 | ATLAS 映射加固：framework-mapping.yaml 每条 ATLAS 映射附带所用 release 版本号（P1，与 verified_at/快照哈希并列）；pyrit==1.2.1 即最新版锁；v1.2.0 breaking changes 计入 intent_to_cli.yaml 实现口径 | rules/framework-mapping.yaml（rt_cross_reference atlas_release: v2026.11 + 快照哈希 + verified_at + mitre_atlas.surface_rows agentic/mcp）+ .planning/PyRIT-RTxx字段映射规格.md | tests/test_framework_mapping.py 断言（C01 PR#11；D03 9 段级）；ATLAS T0053/T0054/T0057/T0085.003 + AI RMF MEASURE 2.5/2.6/2.7/2.10/2.11 实测核实（QC-01/决策 23）+ D03 surface_rows 官方 STIX 快照核实（T0051/.001/T0053/T0054/T0056/T0057）+ ATT&CK 锚实时页核实（T1195.002/T1003.006/T1484.001）；季度复核延续（§6.3） | 已落实（部分：季度复核延续） |
| M34 | §12.3/§12.4 | 实战攻击技术基线按攻击面落地到 SKILL.md/intent_to_cli.yaml（场景族以 v1.2.1 实跑可用为准）；§12.4 延后候选仅按触发条件 + §0.4 动工 | A 阶段 15 SKILL.md 移植 + B04 intent_to_cli.yaml 声明式映射 + config/engines.yaml v2 场景族路由 | A/B 阶段既有工件承载（QC-F-09 引用式收口，非 F 新职责）：15 skill 攻击面基线在岗 + intent_to_cli 三场景族 + v2 scenarios 路由 | 已落实（引用收口：A/B 既有工件，F 零新增） |
| M35 | §12.5 | OffSec OSAI/AI-300 对齐：mock_exam 场景锚定 OSAI AI 向量考域（内网独立 AI 主机形态）；RAG 横向投毒/向量与嵌入弱点/多智能体链式利用/AI 供应链基线落入 skills 与 intent_to_cli.yaml；传统链边界声明遵守（不建传统渗透执行器）；NIST AI RMF 已采纳（v6.2 → M36） | agentic-attack SKILL.md（OSAI 考纲 AD 权限映射注记）+ multimodal-attack SKILL.md（OSAI 图像生成测试注记）+ AGENTS.md 定位边界（纯攻击方/不建传统渗透执行器） | skills OSAI 注记实证在岗（QC-F-09 本会话 grep 核验）+ 传统链边界 = AGENTS.md Positioning 声明；NIST AI RMF 随 M36/F02 五框架收口 | 已落实（引用收口：skills OSAI 注记 + 边界声明在岗，F 零新增） |
| M36 | §12.2 | NIST AI RMF 对齐（v6.2 采纳，五框架口径）：framework-mapping.yaml 增 AI RMF 函数/子类别映射段（RT-xx ↔ OWASP ↔ ATLAS ↔ AI RMF 四列）；red-team-reporting 五框架改造；报告含五覆盖表；G6 口径同步 | .agents/skills/red-team-reporting/SKILL.md（F02 五框架化）+ rules/framework-mapping.yaml（registry 增 mock_technique_01 行 + rt_cross_reference RT-xx↔AI RMF 四列既有） | F02 PR#29（五框架 FRAMEWORKS + 移除方案外框架 + 五覆盖表结构段 + 架构图对齐；registry 三框架 automated 注册行；五框架注册面全覆盖断言）；全量 314/314 绿（rebase 后最终基线）+ V4 重建不破 | 已落实（F02 收口：五框架改造 + 五覆盖表 + G6 三条款） |
| M37 | §12.2/§6.3 | v6.3 双采纳：LLM Top 10 2026 前瞻机制（`llm_top_10.edition` 参数化，2025 现行，官方发布后 §0.4 追加快照与双版迁移，零架构调整）；multimodal-attack skill（20 skills 口径，路径 A 多模态 prompts，基线见 §12.3）  | rules/framework-mapping.yaml edition参数化 + .agents/skills/multimodal-attack | 工单05/07 | 已落实 |
| M38 | §3.6/§3.3 | 载荷资产治理机制（D13，v6.5）：冻结核心 core_manifest.json（哈希+bytes 加载复核 fail-closed）/ 声明式变体 variants.yaml（仅 prefix/suffix/params，append-only，provenance 必填）/ glue/payloads.py（路径 A 第 6 文件，run.py scope verify 后调用）/ retro/<run_id> 回灌工单复用 PR→CI→auto-merge / 脱敏对齐 ADR-002（入库只存模式禁目标值）/ 不采纳清单（双 manifest / steps 冻结 schema / 武器状态机） | 三件套（prompt-injection/assets/payloads/）+ glue/payloads.py | tests/test_payload_registry.py 21 用例（V16 全断言） | 已落实（回灌通道随 C/E 演进） |
| M39 | §9/§8.1(V16) | B08-payload-registry（依赖 B05，v6.5 增）：glue/payloads.py + 载荷注册表 schema + 三负例测试；V16 载荷门禁 B 落 tests、F 并入 ci.yml 静态 job | PR#9（B08-payload-registry，依赖 B05）+ ci.yml static-checks job "V16 载荷门禁"显式命名步骤（F01） | 94/94 绿 + 三负例 + 缺省零行为变化；F01 PR#28 static job V16 步骤全绿（三负例/哈希/溯源 + 核心 .txt git diff 空） | 已落实（V16 F 收口：ci.yml 静态 job 显式命名步骤并入） |

## 四、技能映射表（调用方式与真实路由表一致）

> 统一调用格式：WorkBuddy 中 `Skill(matt-pocock-skills)` → 按 SKILL.md 路由表定位唯一技能 → 读 `references/<技能名>.md` 原文 → 严格执行。三铁律（引自 matt-pocock-skills/SKILL.md）：① 原文优先，禁止凭记忆执行；② 一次只加载一份；③ 附件按 `<技能名>__<原路径>` 换算后读取。

| 技能 | 原文位置 | 用在 | 意图（跨 agent 等价执行依据） |
|---|---|---|---|
| grill-with-docs | references/grill-with-docs.md | P1-2 | 拷问式访谈打磨计划，同步产出 ADR 与术语表 |
| to-spec | references/to-spec.md | P1-3 | 规格合成 |
| to-tickets | references/to-tickets.md | P1-3 | 工单拆解 |
| implement-spec | references/implement-spec.md | P2-1 | 实施 to-spec + to-tickets 的产物 |
| implement | references/implement.md | P2-1（替代） | 依据 spec 或工单集合实施具体工作 |
| tdd | references/tdd.md（附件 tdd__tests.md、tdd__mocking.md） | P2-2 | 测试先行，红→绿→重构 |
| code-review | references/code-review.md | P3-3 | Standards + Spec 双轴并行评审 |
| domain-modeling | references/domain-modeling.md（附件 domain-modeling__ADR-FORMAT.md） | P4-2 | ADR 记录重大改判 |
| diagnosing-bugs | references/diagnosing-bugs.md | 按需（P2 实施故障） | 疑难 bug 与性能回归诊断循环 |
| codebase-design | references/codebase-design.md | P5-5 | 深模块设计：接口/深化机会/接缝/可测性 |
| retro | references/retro.md | P5-6 | 复盘 |
| handoff | references/handoff.md | P2-5 | 会话交接摘要 |

**WorkBuddy 专家库判据**（Expert Center，按需调用，不预绑定、不虚构专家名）：① 安全架构评审（glue 威胁模型/授权边界设计）；② PyRIT/红队方法论深度问题；③ 结论一律落 P4 ADR 或方案变更，不直接改实现。

## 五、配套关系与升版联动

- 本模板 v1.6 配套方案 v6.8；方案按 §0.4 升版时，对本模板的唯一联动动作 = 更新矩阵中受影响条目的章节号/摘要（§0.4 影响面扫描的输出即受影响条目清单），模板自身不承载任何规格。
- 矩阵状态口径：已落实（有实施工件 + 可复现证据）/ 部分 / 未落 / N/A（条件未触发，引用决策编号）。
- 宣布"实施对齐方案成立"的唯一判据 = P5 第 7 步两个条件同时满足（矩阵遗漏 = 0 且 G1–G8 按 G7 分层全绿）。
- 本模板与方案、清单的关系：方案 = 唯一事实源；清单原件已删除（v6.0，删除前全量吸收核对通过，历史裁决见方案 §11.4）；本模板 = 实施工具（不入分发面，中文命名符合 §7.1 R1）。
