# 阶段 E · 条目清单与工单集（P1 产出 · redteam-forge）

> 依据：方案 v6.6 §9 阶段 E 行 + 模板 v1.6 P1 流程 + 总控 v1.1。阶段 E = 路径 B（按需 + AD 已决）。
> 完成态判据（§9 E 行）：**V15 全断言过**（①–⑦，含 v5.1 增补断言 ⑦）。
> 触发条件核实（§9 E 行）：① 接入 PyRIT 覆盖不了的面（MCP harness）——D01 spike 定案"无 MCP client 类 Target → 路径 B"（2026-12-19 留档 d01_verdict.md）；② AD 面 system 态引擎已决走路径 B（ADR-005/D12）。**两触发条件均已满足，阶段 E 正式启动。**
> 前置完成态：阶段 D done(P3 过 · 2026-12-19)——覆盖率 8/8 = 100%，双轴评审零硬违规零方案级偏差，全量 253/253 绿（执行状态.md 阶段状态表，决策 35）。
> 状态：条目清单已定稿；工单集经 to-spec/to-tickets 正式拆解（技能三铁律执行记录见 §六）。

## 一、本阶段必须落实的方案条目清单（对照模板 §三 矩阵分区，遗漏 = 0）

阶段 E 矩阵行集（20 行；单阶段归属口径 = 该行验证在 E 阶段首次可完整跑通；标注"部分/守护"者随后续阶段或 P5 收口）：

| # | 分区 | 行 | 阶段 E 职责（规格一律以方案章节号为准） |
|---|---|---|---|
| 1 | T（§7.1） | T6（收口） | glue/engines.py 落地（路径 B 专用，三合一 = venv 生命周期 + 子进程调度 + 文件交换，§3.3/§7.1 树行"启用前不实现"→ 本阶段启用实现）——glue 七文件 7/7；AGENTS.md 索引 glue/ 计数回填（V2 绿） |
| 2 | T | T15 | exchange/ 路径 B 文件交换——engines.py 交换协议实现（run.py 既有 EXCHANGE_ROOT/<run_id>/<engine_id>/ 缝承接，§4.5 第 2 条 run 隔离；gitignore 行已在册 M26） |
| 3 | T | T16（收口） | .venvs/ 受管 venv 集合——.venvs/pyrit（B01 已建，只读共享先例）+ .venvs/mcp_harness（E02 建）+ 测试动态 venv（QC-E-02）；venv 生命周期（create/verify/destroy）+ 文件锁（§4.5 第 2 条）；矩阵行 E 收口回填 |
| 4 | T | T9（部分） | config/engines/<engine_id>.lock 每引擎独立依赖锁——mcp_harness.lock（venv 态 pip freeze 口径）+ ad_system.lock（system 态工具版本快照登记，D12 ③）；树行通配符 ⟨engine_id⟩.lock 兑现 |
| 5 | V（§8.1） | V15（主判据） | 路径 B 隔离与动态扩展断言 ①–⑦ 全过：① 三 venv 依赖哈希互不污染；② pyrit venv 内 import garak 失败；③ 子进程返回码/超时正确；④ 框架输出解析无 unmapped 报错（解析器随阶段 E 实现）；⑤ mock 条目动态接入全链；⑥ env_locks 快照入包；⑦ system/docker 态引擎注册与调用断言（v5.1 增补，ADR-005 ④） |
| 6 | V | V1（收口） | "engines.py 不被路径 A import"断言面扩展（零 import 边——QC-E-06 子进程边界最强满足）；glue 内既有单向边集不破 |
| 7 | D（§2.1/2.2） | D6（部分收口） | mcp 路径 B harness 引擎注册与调用兑现（D01 定案"无"分支——engines.yaml 条目 + license/maturity 评审 + harness 执行器 + 目标契约 D04 接线）；network_infra system 态注册随本阶段（矩阵行 D 收口注记既有） |
| 8 | D | D7（收口） | V15 条件验收转正式判定（路径 B 启用，D7 条件满足）；"一期只冻结 engines.yaml schema（定契约不建运行时）"→ 运行时随 E 建立（矩阵行"运行时随 E"注记兑现） |
| 9 | D | D12 | runtime 三态落地承载：venv = mcp_harness（QC-E-01）/ system = ad_system（D12 ②）/ docker = schema 枚举在册无条目（诚实口径，QC-E-10）；三态统一经 glue/run.py（scope fail-closed + Governor，D12 ④）——路径 B 分派缝亦经 run.py 唯一入口；env_locks 按态区分（D12 ③ → C4） |
| 10 | C（§11.4） | C4（收口） | env_locks 按态区分收口：venv 态 = 受管 venv pip freeze（mcp_harness.lock）；system 态 = 工具版本快照采集实现（非 Kali 诚实降级保留）；docker 态 = 镜像 digest 口径在册无条目 |
| 11 | C | C6（收口） | engines.yaml 登记范围收口：pyrit 主条目 + 路径 B 扩展引擎条目落位（mcp_harness + ad_system）——"含 pyrit 主条目 + 扩展引擎"（术语 #8 统一口径） |
| 12 | C | C3（守护） | engines.yaml schema v1 → v2 递增迁移（R9：execution + scenarios 字段扩展，QC-E-07）；runtime 字段语义不变延续（C3 定稿口径不破） |
| 13 | M | M10（收口） | V15② 断言落位（pyrit venv 内 import garak 失败——M10"V15② 断言预留随 E"注记兑现；garak 缺失实测口径延续，garak 引擎不注册 QC-E-03） |
| 14 | M | M25（收口） | 三场景命令矩阵 mcp 场景族实跑随 E——mock_mcp_01 场景实跑全链（V7 口径零真实出网）+"实跑随 E"诚实注记兑现（D05 落档口径）；真实 MCP 目标投放 = *.local.yaml + 授权 scope（越界防护） |
| 15 | M | M31（收口） | Kali 风险行处置收口：system 态引擎注册（D12 ②）+ 执行机非 Kali 时 SKILL.md 降级 manual 流程引导（既有口径核对）+ env_locks 记工具版本快照供复核（D12 ③） |
| 16 | M | M16（部分） | 路径 B 引擎输出解析器随引擎条目实现（evidence.py 适配，QC-E-08）；garak/promptfoo 原生解析器仍延后（本阶段不注册对应引擎——ADR-001 v3 边界不变） |
| 17 | M | M6（守护） | 分层总览路径 B 线兑现：glue/engines.py → .venvs/<id>/ → exchange/<run_id>/（§3.1 路径 B 行）——engines.py 实现即为该线载体 |
| 18 | G（§8.2） | G5（守护） | 动态扩展承诺兑现演示：新引擎 = 1 配置条目（S-EX-1）——mcp_harness/ad_system 条目落地即扩展路径实演；mcp 跨面执行策略决策已在档（D01 定案，G5 分级口径） |
| 19 | C（裁决） | C9（历史行裁决） | 未填行裁决：术语 #7/#8 补全 = X7/X8（AGENTS.md Glossary 载体）+ 方案 §7.4 SSOT 承载；retest 三态统一 = V13/C04 已落。非 E 新职责（QC-E-14），P3 矩阵回填引用 |
| 20 | C（裁决） | C10（历史行裁决） | 未填行裁决：3 攻击面占位固化 = 方案 §7.1 树注 C4/C10 差异（v5.1 固化 D6 拍板结论为定稿）+ M7/D6 矩阵行承载。非 E 新职责（QC-E-14），P3 矩阵回填引用 |

**守护行（不新增职责，扩展时不得破坏；门-T ② 与既有测试承载）**：V4（新事件/新段含入逐字节重建比对）、V7（既有三场景 + mock_agentic_01 零回归）、V11（scope 四态 fail-closed 不破——路径 B 亦经 run.py scope 校验）、V14（语法单点——engines.yaml cli_template 为合法第二单点，harness 脚本/文档零语法复制；intent_to_cli.yaml 不动仍绿）、R5（runtime 三值/surface_type 四值枚举——新条目全在册值，非新增枚举）、R9（schema v2 递增迁移 + 新 YAML 键 snake_case）、R6（run_id 口径不变）、R7（包根断言不变）、G1（发布面零残留——新文件/条目/注释无绑定词）、V2（索引计数回填）、V8/V12/V13/V5/V3（证据包全集/黄金判定/复验三态/两列分列/哈希链零回归）。

明确**不属于**阶段 E（防越界）：garak/promptfoo 引擎注册与原生解析器（无方案注册承诺——V15② 仅断言 pyrit venv 内 garak 缺失；术语 #7/#9"pyrit / garak / …"为示例列举非注册要求，QC-E-03；引入走 ADR-004 类比变更控制）；A2A Target 真实投放（§12.4 触发条件未满足——需 pyrit[a2a] extra 走 ADR-004 改锁，D01 已核实类存在性留档）；docker 态引擎真实注册与镜像钉版（无触发——schema 枚举支持 + 校验/分派断言层，QC-E-10 诚实口径）；Kali 真实工具链实跑（授权测试环境 R2/R3 层；CI 全 stub）；mcp_server 真实目标投放（*.local.yaml + 签名 scope，ctf/compliance intent）；ci.yml 冒烟/证据演练 job 本体启用与 V16 门禁并入（F，QA-B-07/QC-12 口径）；red-team-reporting 五框架改造与报告五覆盖表（F，G6 收口）；G8 §7.5 四步实跑（F/P5）；G3/G4 人工验证项（R2 既有清单）。

## 二、澄清问题清单（grilling · frontier = 0 项用户决策，全部自动裁决）

### 自动裁决记录（方案原文/类比条款可自答，禁止升级为用户决策）

| # | 歧义 | 裁决 | 依据（方案章节号） |
|---|---|---|---|
| QC-E-01 | MCP harness 引擎 runtime 形态（D01 授权"E 阶段裁决 venv/docker"） | **独立 venv `.venvs/mcp_harness`**（runtime: venv + venv_path + install_spec: config/engines/mcp_harness.lock，mcp SDK 精确锁）。不选 docker（无镜像钉版需求，个人项目最小干预 §9.5）；不复用 .venvs/pyrit（隔离精神 + V15① 断言需受管 venv 对象） | §3.2 mcp 行 + D01 §二（runtime 按 E 裁决授权）+ §3.3 engines.py venv 生命周期职责 + §9.5 |
| QC-E-02 | V15①"三 venv 依赖哈希互不污染"载体（生产受管 venv 预期仅 2 个） | **pyrit + mcp_harness + 测试动态创建 mock venv**（tests 夹具 `python -m venv` 无三方依赖）三者依赖哈希互不污染——字面满足"三 venv"；测试 venv 顺带兑现 venv 生命周期 create/destroy 可测性。生产注册表 venv 态条目 = 2（诚实口径，测试载体补足断言字面） | §8.1 V15① 字面 + §4.5 第 2 条（venv 生命周期）+ 总控 §三.5（可测性优先） |
| QC-E-03 | V15② 载体与 garak 是否注册 | **pyrit venv 内 `import garak` 失败断言**（M10 已实测 count=0 口径延续）；**garak 引擎不注册不安装**——术语 #7/#9"garak"为示例列举非注册要求，§3.5"禁同环境安装 garak"仅隔离口径；无注册承诺即最小工件，引入走变更控制 | §8.1 V15② + M10 矩阵行 + §7.4(#7) + §3.5 + 总控 §三.3 |
| QC-E-04 | AD system 态引擎条目形状（单条目 vs 每工具一条目） | **单条目**（方案 §3.2 单数表述"路径 B system 态引擎"）；cli_template = 工具白名单 + 参数占位符 argv 数组形态（P2 细化，§4.4 fail-closed）；install_spec = `config/engines/ad_system.lock` = 工具版本快照登记文件（树行"每引擎独立依赖锁"对 system 态 = 工具版本快照即其依赖锁，D12 ③）；license/maturity = netexec/impacket/nmap 多许可逐项联网核实 | §3.2 network_infra 行 + D12 ②③ + §7.1 T9 树行 + 总控 §三.3 |
| QC-E-05 | MCP harness 执行器脚本落点（§7.1 树无独立 harness 行） | **`.agents/skills/mcp-attack/scripts/`**（Glossary #3 skill 结构 = SKILL.md+assets+references+scripts；jailbreak-tester.sh 移植先例；B08 决策 20 子树文件不触根级四文件口径；harness 脚本 = 引擎 CLI 本体——engines.yaml cli_template 指向它，V14 单点合规）。glue/engines.py 保持三合一树注纯净（不四合一） | §7.4(#3) + §7.1 mcp-attack 树行 + §7.1 树 scripts 惯例 + 决策 20 + §8.1 V14 |
| QC-E-06 | run.py 与 engines.py 进程边界（import vs 子进程） | **子进程 CLI 边界**：run.py 经 argv 数组 spawn `python -m glue.engines`（§4.4）；零 import 边——V1"engines.py 不被路径 A import"最强满足；§4.5 第 2 条"venv 只读共享禁并发 create/destroy（文件锁）"进程隔离天然满足；glue 威胁模型不破（engines.py 自身不执行任意代码、输入全 schema/白名单校验、输出全经解析器）。engines.py CLI 面 = glue 内部调度协议（非引擎 CLI 语法，V14 不触） | §8.1 V1 字面 + §4.4 + §4.5 第 2 条 + ADR-003 威胁模型（AGENTS.md 扩展规则）+ 总控 §三.4/.5 |
| QC-E-07 | 引擎分派与场景→引擎路由机制（V15⑤"mock 条目动态接入全链"要求无代码改动接入） | **engines.yaml schema v1 → v2（R9 递增迁移）**：per-engine `execution: path_a\|path_b`（pyrit = path_a，既有行为零变化）+ `scenarios` 场景路由字段（精确匹配命中该引擎，未命中 → 缺省 pyrit）。注册表承载引擎能力声明（唯一执行注册表）；§3.6 cores[].scenarios 场景关联声明先例；§3.4"一期冻结；变更走 schema_version 递增"既有许可路径；intent_to_cli.yaml **保持 schema v1 不动**（PyRIT 语法唯一感知点 §3.3 原定位；V14 单点对仅辖 path_a）。run.py schema_version 校验（run.py:119 ==1 硬编码）+ 校验器 + CI 联动迁移 | §8.1 V15⑤ + §3.4 + §3.6（scenarios 先例）+ §7.3(9) R9 + §7.4(#8) + §3.3 + §8.1 V14 + 总控 §三.2（类比 §3.6） |
| QC-E-08 | 路径 B 引擎输出解析落点（V15④"解析器随阶段 E 实现"） | **evidence.py 增路径 B 引擎输出适配**（按引擎分派；unmapped 单列不静默丢弃 + 畸形 fail-closed 口径不变）。依据：ADR-001 v3 证据域单模块（六合一共享数据流）+ M16"路径 B 启用时随引擎条目实现对应解析器" + §4.4④。evidence.py 树注"不含 garak/promptfoo 原生解析器"不冲突（本阶段不注册 garak/promptfoo 引擎，QC-E-03） | §8.1 V15④ + M16 + ADR-001 v3 + §4.4④ + §7.1 evidence.py 树行 |
| QC-E-09 | V15⑤"mock 条目动态接入全链"载体（生产注册表是否落 mock 引擎条目） | **测试夹具动态注入**（注册表副本 + mock 引擎条目 → run.py 全链断言）；生产注册表**不落** mock 引擎条目——engines.yaml 登记范围 = 全部执行引擎（术语 #8），mock 引擎非执行引擎，§7.1 无 mock 引擎树行（最小工件）；mock_exam.yaml = 方案钦定 mock 目标文件先例不可类推到引擎注册表。注入机制 P2 按既有集成测试驱动模式择优（B06 先例） | §8.1 V15⑤ + §7.4(#8) + §7.1 树行 + 总控 §三.3/.5 + 决策 17（seams 口径） |
| QC-E-10 | V15⑦ system/docker 态"注册与调用断言"载体（本机非 Kali、无 docker 引擎条目） | **system 态 = 测试夹具 stub system 引擎条目 + stub 工具脚本全链调用断言**（CI 零密钥全 mock 口径）；**docker 态 = schema 枚举校验断言 + mock docker 条目校验通过 + engines.py docker 分派 argv 构造断言（stub CLI）**——真实 docker 引擎无条目（诚实口径，不造数据 QC-11 精神）；真实 Kali 实跑 = R2/R3 授权环境（人工验证层，非 CI 断言）。§10 Kali 风险行处置 = 降级 manual 引导（SKILL.md 既有）+ env_locks 工具版本快照（QC-E-04 install_spec 承载） | §8.1 V15⑦ + §8.3/§9.5（CI 全 mock 零密钥）+ §10 Kali 行 + §10 风险登记簿 + QC-11 精神 |
| QC-E-11 | 引擎 id 命名（R2 唯一名/R9 键惯例边界） | **`mcp_harness` / `ad_system`**（snake_case 值惯例——R5 surface_type 枚举 mcp_server、mock_agentic_01 场景 id 先例；R9 辖 YAML 键，值沿用同惯例；R1 发布面小写满足）。lock 文件名 = `config/engines/mcp_harness.lock` / `ad_system.lock`（树行 ⟨engine_id⟩.lock） | §7.3(5) R5 + §7.3(9) R9 + §7.3(1) R1 + §7.1 T9 树行 + mock_agentic_01 先例 |
| QC-E-12 | mock MCP server 形态（V7 口径零真实出网） | **local:// 进程内静态响应**（D04 契约既有字段口径："mock 目标使用 local:// 前缀（进程内静态响应，零网络）"）——harness 对 local:// 分支进程内响应零网络，V7 socket 守卫断言零真实出网；真实 MCP server 连接（stdio command / streamable_http url）= *.local.yaml + 授权 scope | D04 契约 server.url 字段注记 + §8.1 V7 + QA-B-06（mock 测试密钥 scope 口径） |
| QC-E-13 | mock_mcp_01 场景落地方式 | mock_exam.yaml **数据级增条目**（schema_version 不递增——mock_agentic_01 先例同构 R9 口径）；覆盖注册 mock_mcp_01 行已在 D03 落位（预留声明条目 → 本阶段实跑，机制零改动）；mcp-attack skill = automated 模式（D03 注册口径既有） | 决策 32/34（mock_agentic_01 先例）+ D03 覆盖注册数据 + R9 |
| QC-E-14 | C9/C10 历史未填行归属 | **E P1 裁决**：C9 = X7/X8（Glossary 载体，A 已落实）+ V13（retest 三态统一，C04 已落）承载；C10 = 方案 §7.1 树注 C4/C10 差异（v5.1 已固化 D6 拍板结论为定稿）+ M7/D6 矩阵行承载。两行非 E 新职责（防越界），E 阶段 P3 矩阵回填引用结行 | §7.4(#7/#8) + X7/X8 + V13 + §7.1 C4/C10 树注 + M7/D6 + 总控 §三.1 |
| QC-E-15 | 阶段 E 环境依赖（R3 到达点） | ① 联网 pip 建 .venvs/mcp_harness（mcp SDK 精确锁 + pip freeze 落 lock）——失败升 R3 挂起 E02/E04，其余继续；② 联网核实 netexec/impacket/nmap license/maturity（WebFetch 官方页面——curl 直连沙箱拦截先例 D03；失败升 R3）；③ mcp SDK MIT + PyRIT MCPToolProvider 组件 = D01 已核实留档，无需重核 | 总控 §四 R3 + D01 §二/§四 + D03 WebFetch 先例 + 总控 §七 |
| QC-E-16 | V15⑥"env_locks 快照入包"承载 | 路径 B run 的 env_locks 按引擎 runtime 态采集（venv = 受管 venv pip freeze；system = 工具版本快照）→ 证据包 env_locks 段扩展（C4 收口）；既有 pyrit venv 态口径零回归；engines.py 产出 → run.py 消化入包（D12 ④ 三态统一经 run.py 证据链） | §8.1 V15⑥ + C4 + D12 ③④ + §5.5 env_locks 契约 |
| QC-E-17 | AGENTS.md 索引联动（决策 24 教训前置） | E01 glue/ 计数 6→7；E02 config/ 计数 8→9（mcp_harness.lock）；E03 config/ 计数 9→10（ad_system.lock）——各工单各自回填 V2 --check 绿；skill 子树新增 scripts/ 文件不触索引（目录级聚合，决策 20 口径） | §6.1 V2 + 决策 24/20 + §8.1 V2 |
| QC-E-18 | domain-modeling 三判据（ADR/术语） | **无触发**：无新术语（Engine/Engine Registry/Env Locks/Dual Path/Exchange 均在册 §7.4/AGENTS.md Glossary）；无新 ADR（E 决策均有方案章节号直系依据——V1 边界/D12/D01 定案/R9 既有迁移路径；无难逆转且脱离上下文即费解的真权衡） | domain-modeling ADR 三判据 + §7.4 + 决策 22/29 先例口径 |

## 三、红线核对（P1 全程）

- 唯一执行入口 glue/run.py（§4.3）：路径 B 分派缝亦经 run.py（D12 ④"三态统一经 glue/run.py"）——engines.py 为 run.py 子进程执行器，非第二入口；AGENTS.md Core Rule 无需改动（表述已覆盖"调度引擎"）。
- 禁直连引擎（V14）：engines.yaml cli_template = 合法第二单点（既有）；harness 脚本/AD 文档/SKILL.md 零引擎语法复制（QA-05 先例——SKILL.md 现状已合规，工单内复核）。
- 命名 10 硬规则（§7.3）：引擎 id/lock 文件名 R1/R2/R5/R9 合规（QC-E-11）；无新增枚举值（R5 四值/三值在册）。
- 单一出处纪律（§0.2）：engines.yaml 结构规格唯一出处 = 方案 §3.4；本清单只引用不定义。
- 不设厂商薄壳（ADR-003/D10）：无新增根级文件；harness 脚本落 skill 子树（Glossary #3 结构内）。
- 不建方案外文件：新文件清单 = glue/engines.py（T6 树行）、config/engines/mcp_harness.lock + ad_system.lock（T9 树行 ⟨engine_id⟩.lock）、.agents/skills/mcp-attack/scripts/mcp_harness.py（Glossary #3 skill 结构 + mcp-attack 树行）、tests/test_engines_path_b.py（T11 树行"V1–V16 验收测试载体"）；全数可在 §7.1 树定位。
- YAML snake_case 与 schema_version 递增迁移（R9）：engines.yaml v1→v2 迁移（QC-E-07）；mock_exam.yaml 数据级增条目不递增（QC-E-13）；新 YAML 键全 snake_case。

## 四、工单集（to-spec → to-tickets 已执行 · 2026-12-19）

tracer-bullet 垂直切片（to-tickets 纪律：每单独立可验证；prefactoring 前置——E01 = 运行时核心 + 注册表扩展点 expand，E02/E03 = 在扩展点上落真实引擎，E04 = V15 收口）。阻塞边与共享文件锁：

```text
E01-path-b-runtime-core（无阻塞）
  ├─ E02-mcp-harness-engine（← E01）
  ├─ E03-ad-system-engine（← E01；与 E02 共享 config/engines.yaml + AGENTS.md 锁 → 执行序 E02→E03 串行）
  └─ E04-v15-acceptance（← E02 + E03）
```

| 工单 | 三要素（方案章节号｜生产组件｜完成态判据） | 交付概要 |
|---|---|---|
| E01-path-b-runtime-core | §3.3/§4.4/§4.5/§3.4/§8.1(V1/V15③⑤⑥)｜glue/engines.py + glue/run.py 分派缝 + config/engines.yaml v2 + tests/test_engines_path_b.py｜V1 扩展断言绿 + V15③⑤⑥ 载体绿 + pyrit path_a 零行为变化全量零回归 + V2 绿 | engines.py 三合一（venv 生命周期 + §4.5② 文件锁 + §4.4 五条子进程调度 + exchange 交换协议）+ CLI 子进程边界；engines.yaml schema v1→v2（execution + scenarios，R9 迁移）+ run.py 路径 B 分派缝（pyrit path_a 零变化）+ V1 断言扩展；V15⑤ mock 引擎条目动态接入全链（测试夹具注册表副本注入）= tracer bullet demoable 产出 |
| E02-mcp-harness-engine | §3.2 mcp 行/§3.4/§8.1(V7/V15④)/D01 定案/D04 契约｜config/engines.yaml mcp_harness 条目 + config/engines/mcp_harness.lock + .venvs/mcp_harness + .agents/skills/mcp-attack/scripts/ + glue/evidence.py 适配 + config/targets/mock_exam.yaml｜mock_mcp_01 全链实跑绿零真实出网（M25 收口）+ V15④ 绿 + license/maturity 评审落档（R3 失败升挂起） | 独立 venv 建立（R3 联网 pip，mcp SDK 精确锁）+ 引擎条目注册（execution: path_b + scenarios: [mock_mcp_01] + license/maturity provenance——官方 mcp SDK MIT + PyRIT MCPToolProvider 组件，D01 留档）+ harness 执行器（协议层复用官方 mcp SDK 禁自研协议；local:// 进程内 mock 零网络）+ evidence.py 路径 B 输出适配（unmapped fail-closed 不变）+ mock_exam.yaml mock_mcp_01 数据级增条目 + V7 口径全链断言 |
| E03-ad-system-engine | §2.1 D12/§3.2 network_infra 行/§10 Kali 行/§8.1(V15⑦/C4)｜config/engines.yaml ad_system 条目 + config/engines/ad_system.lock + glue/engines.py system 分支 + tests/｜V15⑦ system stub 全链绿 + env_locks system 态快照断言 + 非 Kali 诚实降级断言 + license/maturity 联网核实落档（R3 失败升挂起） | ad_system 单条目（runtime: system + execution: path_b + install_spec = ad_system.lock 工具版本快照登记）+ license/maturity 多工具逐项核实（netexec/impacket/nmap）+ engines.py system 态分支（无 venv 生命周期；工具白名单 fail-closed；非 Kali 降级检测）+ env_locks system 态采集（C4 收口）+ V15⑦ stub 全链断言（CI 全 mock）+ SKILL.md 降级引导口径核对 |
| E04-v15-acceptance | §8.1 V15①②⑦收口/§9 E 行判据｜tests/test_engines_path_b.py｜**V15 七断言全绿（§9 E 行完成态判据兑现）**+ 守护全绿 + 全量零回归 | V15① 三 venv 依赖哈希互不污染（pyrit + mcp_harness + 测试动态 venv）+ V15② pyrit venv 内 import garak 失败 + V15⑦ docker 态注册校验/argv 构造断言收口（诚实口径）+ V1/V14/G1/R5/R9 守护 + E 行判据自检（V15 全断言过 = 阶段 E P3 输入就绪） |

测试环境基线（执行纪律，D01 教训）：全量测试实跑须 `PYTHONPATH=` 清空 + .venvs/pyrit 解释器；新测试载体落 tests/test_engines_path_b.py（V15 载体）+ test_engines_schema.py 扩展（v2 迁移）+ test_integration_verify.py 扩展（V1 边）。

## 五、门-P1 判定（自动门 §二 · 2026-12-19）

| 判据 | 结论 |
|---|---|
| ① 条目清单与模板 §三 对应分区行数一致，遗漏 = 0 | **过**——20 行全覆盖（T6/T9/T15/T16 + V15/V1 + D6/D7/D12 + C3/C4/C6 + C9/C10 裁决 + M6/M10/M16/M25/M31 + G5 守护），对照矩阵分区逐行核对无遗漏；"随 E"注记行（矩阵 D6/D7/T6/C4/C6/M10/M25/V1）全数入清单 |
| ② grill-with-docs 歧义清零，或每条歧义已记录决策依据 | **过**——QC-E-01~18 全部自动裁决，每条引用方案章节号；frontier = 0 项用户决策；无 R1 方案级改判（P4 未触发）；domain-modeling 三判据无触发（QC-E-18） |
| ③ 每张工单三要素齐全 | **过**——4 工单均含方案章节号｜生产组件｜完成态判据（§四 表） |
| ④ 红线核对通过 | **过**——§三 七项全过；新文件 4 类全数可在 §7.1 树定位 |

**门-P1 自动放行。** 下一步 = P2 逐工单实施（frontier = E01 无阻塞可领；走 §9.3 PR 流程 `auto/E-01`）。

## 六、技能执行记录（总控 §六 三铁律）

grill-with-docs → 路由两次调用：① grilling（references/grilling.md 原文加载——设计树轮次裁决，事实调查自主完成：engines schema 校验器必填集/run.py 调度缝 EXCHANGE_ROOT/intent_to_cli 现状/SKILL.md frontmatter 现状；决策按总控 §三 自主决策原则自动裁决，本项目既定最小人工干预口径）；② domain-modeling（references/domain-modeling.md 原文加载——三判据核查无触发，QC-E-18）。to-spec → references/to-spec.md 原文加载（接缝裁决：优先既有接缝 run.py CLI 外部行为 + 静态契约文件；唯一新接缝 = 方案钦定 engines.py 专用文件 CLI 面——B/C/D 先例"seams 零新增"口径延续）。to-tickets → references/to-tickets.md 原文加载（tracer-bullet 垂直切片 + prefactoring 前置 + 阻塞边声明；"quiz the user"步 = 门-P1 自动门替代，总控 §二 既有口径）。三铁律全程合规：原文优先/一次一份/附件换算（无附件触发）。

## 七、门-P3 覆盖率回填（20 行三列 · 2026-12-19 · E P3 验收）

> 覆盖率 = 20/20 = 100%（全部已落实；P3 实跑复验补救 = E05 PR 聚合载体子进程化，决策 42）。模板 §三矩阵对应行同步回写（17 行：T6/T15/T16/V1/M25 已随工单回写，本节不重复）。

| # | 行 | 实施工件路径 | 验证证据 | 状态 |
|---|---|---|---|---|
| 1 | T6（收口） | glue/engines.py（三合一：venv 生命周期+§4.4 五条子进程调度+exchange 文件交换）+ glue/run.py `_dispatch_path_b` 分派缝 | V1 零 import 边断言（test_integration_verify TestV1ImportGraph）+ 全量零回归 + AGENTS.md glue/ 7 文件（V2 绿）+ CI PR#22 必检绿 | 已落实（E01——glue 七文件 7/7） |
| 2 | T15 | glue/engines.py 交换协议（exchange/<run_id>/<engine_id>/：request.json/engine_output.jsonl/engine_result.json/engine_events.jsonl/engine_stderr.txt 五文件；run.py EXCHANGE_ROOT 既有缝承接） | tests/test_engines_path_b.py 交换契约断言（五文件全集+fail-closed）+ test_mcp_harness_engine.py 全链双载体交换文件断言 | 已落实（E01+E02） |
| 3 | T16（收口） | glue/engines.py venv 生命周期（ensure 幂等/destroy/ADR-004 安装位守卫/§4.5② O_EXCL 文件锁陈旧接管）+ .venvs/pyrit（B01）+ .venvs/mcp_harness（E02 R3 联网 pip mcp==2.3.0）+ 测试动态 venv | tests/test_engines_path_b.py 生命周期断言 + test_mcp_harness_engine.py 真实 venv verify + test_v15_acceptance.py V15① 三 venv 哈希互不污染 | 已落实（E01+E02+E04 收口） |
| 4 | T9（部分收口） | config/engines.yaml + config/engines/mcp_harness.lock（E02 pip freeze 29 包）+ config/engines/ad_system.lock（E03 工具版本快照）| test_engines_schema.py 校验器全字段 + E03 license 官方核实（spike/e03_license_evidence.md）| 已落实（⟨engine_id⟩.lock 通配符兑现：pyrit+mcp_harness+ad_system 三锁） |
| 5 | V15（主判据） | tests/test_v15_acceptance.py（①②⑦收口+③④⑤⑥子进程聚合复跑——决策 42）+ test_engines_path_b.py（③⑤⑥）+ test_mcp_harness_engine.py（④全链双载体）+ test_engines_system_runtime.py（⑦system） | 七断言逐条勾稽全绿（E04 工单04 checklist 闭环注记）+ P3 全量实跑复验（310 全量 + E05 补救后复跑绿） | 已落实（E04 收口 + E05 P3 补救——聚合载体子进程化） |
| 6 | V1（收口） | tests/test_integration_verify.py TestV1ImportGraph 扩展（engines.py 零 glue import + 全 glue 模块零 import engines） | 零 import 边最强满足（QC-E-06 子进程边界）+ V14 单点绿 + run.py spawn argv 分派 | 已落实（E01） |
| 7 | D6（部分收口） | engines.yaml mcp_harness 条目 + mcp_harness.lock + mcp_harness_runner.py（官方 SDK 协议层）+ mcp_server.schema.yaml（D04 契约接线）+ ad_system 条目（network_infra system 态） | mock_mcp_01 全链实跑绿（零真实出网）+ license/maturity 官方核实留档 + CI PR#23/#24 必检绿 | 已落实（D 收口 mcp 行 + E02/E03 兑现——D01 定案"无"分支落地） |
| 8 | D7（收口） | glue/engines.py 路径 B 运行时（E01）+ engines.yaml schema v2 | V15 七断言全过（E04）+"定契约不建运行时"→ 运行时兑现 | 已落实（V15 条件验收转正式判定） |
| 9 | D12 | engines.yaml（mcp_harness runtime:venv + ad_system runtime:system 条目）+ glue/engines.py（venv/system 分支 + docker fail-closed 拒绝）+ glue/run.py 唯一入口分派缝 + ad_system.lock | test_engines_system_runtime.py（system stub 全链+非 Kali 诚实降级）+ test_v15_acceptance.py docker 收口（决策 37 口径）| 已落实（venv=E02｜system=E03｜docker=枚举在册无条目诚实口径 QC-E-10） |
| 10 | C4（收口） | glue/evidence.py build_env_locks（venv=pip freeze+lock 哈希；system=工具版本快照）+ glue/engines.py 按引擎态采集（engine_env_locks 入包） | test_engines_path_b.py V15⑥ 断言 + test_engines_system_runtime.py system 态快照断言（lock_file_sha256 确定性）+ CI static-checks 降级路径 | 已落实（三态收口：venv/system 落地，docker 在册无条目） |
| 11 | C6（收口） | config/engines.yaml（pyrit 主条目 + mcp_harness + ad_system 扩展引擎条目） | test_engines_schema.py 校验器全字段过（v2）+ 三条目注册断言 | 已落实（登记范围收口——术语 #8 统一口径） |
| 12 | C3（守护） | config/engines.yaml schema v1→v2（execution: path_a\|path_b + scenarios 场景路由，R9 递增迁移 QC-E-07） | test_engines_schema.py v2 校验 + pyrit path_a 零行为变化全量零回归 + intent_to_cli.yaml 保持 v1（V14 单点对不变）| 已落实（runtime 字段语义不变延续；迁移注记引用决策 37） |
| 13 | M10（收口） | tests/test_v15_acceptance.py TestV15GarakIsolation | pyrit venv 内 import garak 失败断言绿（M10 count=0 延续）+ garak 引擎不注册（QC-E-03 最小工件）| 已落实（V15② 断言落位） |
| 14 | M25（收口） | mock_exam.yaml mock_mcp_01 数据级增条目（R9 不递增）+ mcp_harness 全链双载体 + exam 演示（D05 先例同构 dry_run 等价） | test_mcp_harness_engine.py 19 测试（V7 口径零出网 + socket 守卫 + 覆盖行渲染）+ 真实 SDK 本地全链 | 已落实（mcp 场景族实跑兑现；真实 MCP 目标投放 = *.local.yaml + 授权 scope → R2-E-2） |
| 15 | M31（收口） | config/engines/ad_system.lock（工具版本快照）+ glue/engines.py ensure_tool_available（非 Kali 诚实降级）+ ad-domain-attack SKILL.md 降级引导（既有口径核对）| test_engines_system_runtime.py 非 Kali 降级断言（tool_unavailable 诚实）+ license/maturity 官方核实（netexec BSD-2-Clause/impacket Apache 修改版/nmap NPSL）| 已落实（真实 Kali 工具链实跑 = R2-E-1 授权测试环境） |
| 16 | M16（部分收口） | glue/evidence.py ENGINE_OUTPUT_ASSESSORS 按引擎分派（mcp_harness 适配器；unmapped 单列+畸形 fail-closed 不变）| test_mcp_harness_engine.py 适配器断言（注册表+分派+V15④ 零 unmapped）| 已落实（路径 B 解析器随引擎条目兑现；garak/promptfoo 仍延后——不注册对应引擎，ADR-001 v3 边界不变） |
| 17 | M6（守护） | glue/engines.py → .venvs/<id>/ → exchange/<run_id>/（§3.1 路径 B 线载体 = engines.py 实现） | E01/E02/E03 全链实跑（fixture + 真实 SDK 双载体）| 已落实（路径 B 独立环境供给线兑现；交付行 F 收口不变） |
| 18 | G5（守护） | engines.yaml mcp_harness/ad_system 条目落地 = "新引擎 = 1 配置条目"扩展路径实演 | E02/E03 工单实施（无额外 glue 结构变更——注册表条目即扩展点）+ mcp 跨面执行策略决策在档（D01 定案）| 已落实（分级扩展承诺实演） |
| 19 | C9（历史行裁决·QC-E-14） | AGENTS.md Glossary（X7/X8 术语承载，A 已落实）+ glue/retest.py 三态（C04 已落） | V13 复验三态断言（test_retest）+ Glossary 在册 | 已落实（E P1 裁决结行——非 E 新职责，引用结行） |
| 20 | C10（历史行裁决·QC-E-14） | 方案 §7.1 树注 C4/C10 差异（v5.1 固化 D6 拍板结论为定稿）+ M7/D6 矩阵行承载 | D6 行 E 收口注记 + 树注在册 | 已落实（E P1 裁决结行——非 E 新职责，引用结行） |

**R2 阶段 E 条目（P3 末打包，已写入《执行状态.md》人工验证待办清单）**：R2-E-1 ad_system 真实 Kali/AD 环境实跑（V15⑦ 真实半边——CI/本地 stub 口径之外的授权环境实跑）；R2-E-2 真实 MCP 目标投放（*.local.yaml + 签名 scope——当前验收仅辖 local:// mock，决策 38④）。
