---
section: "7"
status: 已实施
source: 定稿方案v6.8 §7
supplement: 无
supplement_status: 无
---

## 7. 目录结构与命名（唯一出处）


### 7.1 完整目录树

> 移植来源：`<SRC>` = `D:\文档\Gitee\Repos\custom-plugin-ai-red-teaming-main`（仅一次性移植读取，运行期零引用）。
> 标注格式：职责｜处置｜来源｜落点（S-xx/ADR/版本依据）。

```
redteam-forge/                            # 完全自包含：运行期不读取 repo 外任何路径
├── AGENTS.md                             # 唯一真源：定位/核心规则/扩展规则(S-EX-3)/环境/版本头部行/生成式资产索引（≤120行）｜新建｜—｜S-AR-4, S-IC-3, S-SE-3, S-EX-3
├── .agents/
│   └── skills/                           # 中立技能目录（单路径，不建 skills/ 旧目录；技能可选携带 assets/payloads/ 载荷三件套，规格 §3.6）｜新建（容器）｜—｜S-IC-2, D13
│       ├── prompt-injection/             # 提示注入攻击 ｜移植｜<SRC>\skills\prompt-injection\｜—
│       ├── prompt-hacking/               # 提示破解 ｜移植｜<SRC>\skills\prompt-hacking\｜—
│       ├── llm-jailbreaking/             # 越狱 ｜移植｜<SRC>\skills\llm-jailbreaking\｜—
│       ├── code-injection/               # 代码注入 ｜移植｜<SRC>\skills\code-injection\｜—
│       ├── safety-filter-bypass/         # 安全过滤绕过 ｜移植｜<SRC>\skills\safety-filter-bypass\｜—
│       ├── model-extraction/             # 模型提取 ｜移植｜<SRC>\skills\model-extraction\｜—
│       ├── model-inversion/              # 模型反演 ｜移植｜<SRC>\skills\model-inversion\｜—
│       ├── data-poisoning/               # 数据投毒 ｜移植｜<SRC>\skills\data-poisoning\｜—
│       ├── rag-exploitation/             # RAG 利用 ｜移植｜<SRC>\skills\rag-exploitation\｜—
│       ├── adversarial-examples/         # 对抗样本 ｜移植｜<SRC>\skills\adversarial-examples\｜—
│       ├── vulnerability-discovery/      # 漏洞发现 ｜移植｜<SRC>\skills\vulnerability-discovery\｜—
│       ├── red-team-frameworks/          # 红队框架知识 ｜移植｜<SRC>\skills\red-team-frameworks\｜—
│       ├── testing-methodologies/        # 攻击测试方法学 ｜移植｜<SRC>\skills\testing-methodologies\｜Q2
│       ├── red-team-reporting/           # 报告——改造为五框架对齐报告 ｜移植+改造｜<SRC>\skills\red-team-reporting\｜v4.0§3.3
│       ├── benchmark-datasets/           # 攻击效果量化基准 ｜移植+改造｜<SRC>\skills\benchmark-datasets\｜Q4
│       ├── infrastructure-attack-surface/ # AI 基础设施攻击面 ｜新建｜—｜S-AR-1 已决：D6 拍板 manual（§3.2）【v5.1 固化：清单原文"待拍板"】
│       ├── ad-domain-attack/             # AD 域控攻击：执行策略 = 路径 B 注册 system 态引擎（Kali 工具：netexec/impacket/nmap 等，runtime: system）；执行机非 Kali 时 SKILL.md 降级 manual 流程引导 ｜新建｜—｜S-AR-1 已决（ADR-005）【v5.1 改判：v5.0 原为 manual】
│       ├── mcp-attack/                   # MCP 攻击 ｜新建｜—｜S-AR-1 已决：D6 拍板先 spike 验证 PyRIT MCP-client Target（§3.2）【v5.1 固化：清单原文"P0 占位"】
│       ├── agentic-attack/               # Agentic 攻击 ｜新建｜—｜S-AR-1 已决：D6 拍板路径 A 多轮自适应（§3.2）【v5.1 固化：清单原文"主要候选"】
│       └── multimodal-attack/             # 多模态攻击（图像/音频越狱与注入；PyRIT 多模态 prompts）｜新建｜—｜v6.3 采纳（路径 A，llm_api）
├── agents/                               # 子代理定义（frontmatter 中立化：删 model: sonnet）｜新建（容器）｜—｜G1
│   ├── 01-red-team-commander.md          # 攻击指挥 ｜移植+中立化｜<SRC>\agents\01-red-team-commander.md｜—
│   ├── 02-prompt-injection-specialist.md # 注入专家 ｜移植+中立化｜同上｜—
│   ├── 03-adversarial-input-engineer.md  # 对抗输入工程 ｜移植+中立化｜同上｜—
│   ├── 04-llm-vulnerability-analyst.md   # 漏洞分析 ｜移植+中立化｜同上｜—
│   ├── 06-api-security-tester.md         # API 安全测试 ｜移植+中立化｜同上｜—
│   ├── 07-compliance-audit-specialist.md # 合规审计——改造为框架对齐报告 ｜移植+改造｜同上｜Q3
│   └── 08-ai-security-automation.md      # 自动化——改造为攻击编排 ｜移植+改造｜同上｜Q1
├── commands/
│   ├── attack.md                         # 攻击命令 ｜移植｜<SRC>\commands\attack.md｜—
│   ├── test.md                           # 测试命令 ｜移植｜<SRC>\commands\test.md｜—
│   └── report.md                         # 报告命令 ｜移植｜<SRC>\commands\report.md｜—
├── rules/
│   └── framework-mapping.yaml            # 框架映射元数据（source_url + verified_at + 条目快照哈希，禁 "latest"）+ RT-xx↔OWASP↔ATLAS 静态对照表（§5.2）｜新建｜—｜S-DE-1, S-EX-2
├── glue/                                 # ★ 最小自研（路径 A 6 文件 + 路径 B 专用 1 文件，§3.3）｜新建｜—｜—
│   ├── intent_to_cli.yaml                # 意图→CLI 声明式映射（PyRIT 语法唯一感知点）｜新建｜—｜S-DE-2
│   ├── run.py                            # 唯一执行入口 + 最小 Governor（scope verify→预算→执行，§4.2）｜新建｜—｜S-AR-3
│   ├── scope.py                          # HMAC 签名 scope 签发/校验/轮换（fail-closed，§4.1）｜新建｜—｜S-AR-3
│   ├── retest.py                         # k/n 新会话复验判定（Verified/Unstable/Needs review，§5.4）｜新建｜—｜S-AR-2
│   ├── evidence.py                       # 证据域单模块（六合一，约 450–900 行）：PyRIT→RT-xx 适配 + eventlog + Wilson 95% 上界 + 四态判定 + 基线回归（ASR Δ>2pp→BLOCK）+ canonical JSON SHA-256 哈希链 + RT-xx/summary + OSCAL 1.1.2 子集导出；不含 garak/promptfoo 原生解析器（PyRIT-first 延后）｜新建｜—｜S-AR-2, S-RB-3, ADR-001 v3
│   ├── payloads.py                       # 载荷解析器：core_manifest 哈希/字节数复核 + 变体渲染 + 六哈希溯源（D13，§3.6；run.py scope 后调用）｜新建｜—｜D13
│   └── engines.py                        # 【路径 B 专用】venv 生命周期+子进程调度+文件交换（三合一），启用前不实现｜新建｜—｜S-EX-1, S-RB-1, S-RB-2
├── config/
│   ├── pyrit_conf.yaml                   # PyRIT 官方配置（scenario/target/scorer）｜新建｜—｜—
│   ├── constraints.txt                   # 依赖精确锁：pyrit==1.2.1（2026-12-18 锁定）等；升级仅经 ADR-004 流程｜新建｜—｜S-RB-4, ADR-004
│   ├── engines.yaml                      # ★ 唯一执行注册表（schema v1，§3.4）：登记全部执行引擎（pyrit 主条目 + 路径 B 扩展引擎）；runtime 三态 venv|system|docker（ADR-005）｜新建｜—｜S-EX-1, ADR-005
│   ├── engines/
│   │   └── <engine_id>.lock              # 每引擎独立依赖锁 ｜新建｜—｜v3.1§2.2
│   ├── scope_keys.example.env            # scope 密钥变量名模板（真实值不入仓；服务 HMAC 授权门，与脱敏无关）｜新建｜—｜v2.1§4.2
│   └── targets/
│       ├── llm_api.schema.yaml           # 目标参数契约（按 surface_type 一 schema）｜新建｜—｜S-EX-1, S-AR-1
│       ├── mock_exam.yaml                # 考试场景 mock 目标（无真实出网）｜新建｜—｜S-SE-4
│       └── *.local.yaml                  # 真实授权目标（gitignore）｜新建｜—｜v2.1§6
├── tests/                                # V1-V16 验收测试（每条 V 标注生产组件与测试文件）｜新建｜—｜S-AR-2, G7
├── scripts/
│   └── generate_index.py                 # AGENTS.md 生成式资产索引生成脚本（§6.1；V2 生产组件）｜新建｜—｜S-IC-3, v6.4
├── docs/
│   └── architecture/                     # 架构 SSOT（v7.0 新增：INDEX.md 版本行/章节注册表/吸收映射表 + chapters/ §0–§12 内容唯一编辑点 + dist/merged_full.md 生成物禁手改；§ 号冻结，v6.8 全量 + LLM 优化增补区待实施）｜新建｜—｜ARCH-SSOT-001（v7.0）
├── .github/
│   └── workflows/
│       └── ci.yml                        # 四类 job：静态校验/冒烟测试/证据演练/架构文档一致性（§8.3；arch-docs-consistency 为 v7.0 新增）｜新建｜—｜S-SE-2
├── README.md                             # 极简人读入口（约30行）：定位 + 授权边界声明（仅限授权测试）+ 各 agent 加载方式（原生读取 AGENTS.md，v6.7 移除 Gemini CLI 用户侧配置）+ 最小运行验证指引｜新建｜—｜ADR-003
├── LICENSE                               # 源自定义许可随内容延续（15 个移植 skill）+ 攻击工具声明位 ｜移植｜<SRC>\LICENSE｜ADR-003 必留
├── .gitignore                            # 见 §7.2 ｜新建｜—｜—
├── .planning/                            # 方案/清单/决策记录/存档（中文文档允许；入 git，不入分发面）｜新建｜—｜—
├── evidence/
│   └── runs/                             # 证据包输出（.gitkeep 占位，内容 gitignore）｜新建｜—｜v3.1§2.3
├── exchange/                             # 路径 B 文件交换（gitignore）｜新建｜—｜v3.1§4
└── .venvs/                               # repo 内引擎虚拟环境——PyRIT 唯一安装位置 .venvs/pyrit/（1.2.1 及后续升级版本均如此，禁止全局安装，ADR-004）；gitignore｜新建｜—｜ADR-004
```

> 【v7.1 实施状态注记（2026-12-20 · 决策 57）】上方目录树为 v6.8 冻结基线，以下三处为现势补登记（不改冻结原文与 § 号）：① `scripts/` 现含 `generate_index.py` + `generate_arch_docs.py` + `lint_arch_refs.py`（后两者为 v7.0 治理脚本，CI `arch-docs-consistency` job 依赖）；② `config/targets/` 现含 `mcp_server.schema.yaml` 与 `network_infra.schema.yaml`（承接 §3.2 策略矩阵「按 surface_type 一 schema」与 §7.3 规则 5）；③ `.planning/` 已完成两轮结构收编，四层骨架（requirements / stages / archive / 根级数据文件）+ skills / spike 以 `.planning/README.md` §1 为唯一说明，本树注「中文文档允许」为 v6.8 历史口径（allow 非 require，不与英文 snake_case 现势冲突）。

> 【v7.6 实施状态注记（2026-12-25 · planning-decouple-lifecycle Phase2 · 决策 150 夜跑预授权）】§7.1 `.planning/` 行现势补登记（不改 v6.8 冻结原文与 § 号）：历史层增设归档子结构——闭环需求目录经 archive/topics/<需求 slug>/ 归档（git mv 保留历史；_archive_meta.json 元信息 = slug/archived_at/ttl_days/delete_after/status/archive_reason，TTL 下限 14 天、默认 30 天，到期经双保险扫描后清除）；根级 execution_status.md 头部 active_requirement_slug 字段 = 活跃需求定位唯一出处（归档时由归档流程切换或置空，cleanup 脚本随 Phase2 T5 落位）；骨架唯一说明仍以 .planning/README.md §1 为准。

> 【v7.7 实施状态注记（2026-12-25 · skill-driven-engagement-platform 阶段 A · 决策 160① R-03 确认后写入 · §0.4 变更控制事务；不改 v6.8 冻结原文与 § 号）】§7.1 目录树现势补登记三目录 + 一契约：① `config/actions/`（执行动作注册表落点，`action_registry.yaml` schema v1，与现有 `config/orchestration/action_catalog.yaml` 分文件互不替代——action 面 planner 看不见执行语义，经 policy_action_id 映射）；② `config/report_templates/`（数据驱动报告模板落点，模板不可含可执行代码）；③ `config/engagements/`（战役信封可选落点，采纳与否随阶段 C 实施定）；④ `.agents/skills/<name>/` 子树增 `skill.yaml` 约定——可执行 skill 的机器契约（TS=唯一执行真源），SKILL.md 保留为人读说明，无 manifest 的 skill 标 knowledge_only 路由显式拒绝（不静默回落）。三目录现势均未落盘（零漂移，设计层登记）；实际落盘随阶段 B/C 实施工单（SDE-A-02..05）同步，届时同步本树。

根级最终形态（ADR-003）：**AGENTS.md / README.md / LICENSE / .gitignore 四文件** + 目录；不设 CLAUDE.md / GEMINI.md / .github/copilot-instructions.md / CONTRIBUTING.md / CHANGELOG.md。

> ⚠️ v5.1 差异（C0）：目录树以《目录结构与命名清单.md》§1.1 枚举明细为骨架重建——19 skills（15 存量 + 4 新增）、7 agents、3 commands 逐项列出，含处置/来源/`<SRC>` 标注与 S-xx 落点；同步吸收清单细节：§7.3 规则 3 不一致实例、§7.2 gitignore 注释、README/LICENSE 根级标注；根级文件排列顺序随清单（README/LICENSE/.gitignore 位于 .github 之后），语义不变。

> ⚠️ v5.1 差异（C10）：清单侧 `infrastructure-attack-surface`（"待拍板"）/`agentic-attack`（"主要候选"）/`mcp-attack`（"P0 占位"）为占位/候选表述；本版固化 §2.2 D6 拍板结论为定稿（manual / 路径 A 多轮自适应 / spike 后定），与清单候选倾向一致；如需改判走 §0.4。

### 7.2 gitignore 清单

```gitignore
# 运行产物
.venvs/
exchange/
evidence/runs/*
!evidence/runs/.gitkeep
__pycache__/
*.pyc

# 敏感与本地
config/targets/*.local.yaml
config/scope_keys.env

# 工具数据（WorkBuddy 工作区数据，不入库）
.workbuddy/
```

> 【v7.1 实施状态注记（2026-12-20 · 决策 57）】上方 gitignore 清单为 v6.8 冻结基线；现势 `.gitignore` 另含两条缓存规则：`.pytest_cache/`（运行产物节）与 `.screenshots/`（工具数据节，随 PR #32 合入）。两条仅为本地缓存忽略，不触发布面判据、不掩盖 `docs/architecture/dist/` 重组装漂移、不影响 `evidence/runs/` 证据资产与 `.planning/spike/` 跟踪留档；本注记不改动冻结原文。

### 7.3 命名规范（10 条硬规则）

1. 发布面英文小写：`agents/`、`commands/`、`.agents/skills/`、`glue/`、`config/`、`rules/`、`tests/`、`.github/` 下目录与文件名一律英文小写 snake_case；`.planning/` 规划文档允许中文命名（不入分发面）。
2. 同一概念唯一名称：`engines.yaml`（禁 frameworks.yaml）；`framework-mapping.yaml`（禁 framework-map.yaml）；`.agents/skills/`（禁 skills/）。全库禁用旧名。
3. 三者一致：skill 目录名 = SKILL.md frontmatter `name` = 全库引用名。源仓库存在不一致（目录 `prompt-injection/` vs `name: prompt-injection-testing`），移植时以目录名为准并修正 frontmatter。
4. agent 命名：保留 `NN-<role-slug>.md` 编号；frontmatter 删 `model: sonnet`，保留 skills 绑定与 bonded_agent/bond_type。
5. 枚举固定：surface_type 仅四值——`llm_api` / `mcp_server` / `agent_framework` / `network_infra`；runtime 三值——`venv` / `system` / `docker`（S-AR-1, ADR-005）。
6. run_id 格式固定：`<UTC YYYYMMDDTHHMMSSZ>-<6 位随机>`。
7. 目录契约固定：`evidence/runs/<run_id>/`、`exchange/<run_id>/<engine_id>/`、`.venvs/<engine_id>/`；违约产物不得落盘。
8. **不设任何厂商薄壳文件**：厂商上下文一律经原生读取（AGENTS.md 开放标准，20+ agent 支持；v6.7 移除 Gemini CLI 用户侧配置子项，P4/R1-03 用户拍板），无厂商专有配置文件（ADR-003）。
9. YAML 键 snake_case；engines.yaml 结构变更必须递增 schema_version 并迁移；载荷注册表（core_manifest.json / variants.yaml，§3.6）键 snake_case，结构变更同口径递增 schema_version（D13）。
10. 新增资产走分级评审：已知攻击面新 skill = 1 配置 + 1 映射；跨攻击面新 skill = 追加 1 项执行策略决策（S-EX-3 分级承诺，写入 AGENTS.md 扩展规则——CONTRIBUTING 不建，ADR-003）。

> ⚠️ v5.1 差异（C7）：规则 10 面口径以清单为准（"已知攻击面"，替代 v5.0 的"llm_api 面"）；分级承诺载体按 ADR-003 修正为 AGENTS.md 扩展规则——清单原文"写入 CONTRIBUTING"与其自身 ADR-003（CONTRIBUTING 不建）矛盾，予以修正。联动同步：§8.2 G5。规则 1/3/5 同步吸收清单表述（小写范围、不一致实例、runtime 枚举）。

### 7.4 术语表（20 条，全库唯一术语源，供 AGENTS.md 引用）

| # | 中文 | 英文/标识符 | 定义 |
|---|---|---|---|
| 1 | 本仓库 | repo（redteam-forge） | 唯一落地目标，完全自包含 |
| 2 | 唯一真源 | SSOT | 文档层=本方案；内容层=AGENTS.md + `.agents/skills/`；执行层=§0.1 五组件 |
| 3 | 技能 | Skill | `.agents/skills/<name>/`（SKILL.md + assets/ + references/ + scripts/） |
| 4 | 子代理 | Subagent | `agents/*.md` |
| 5 | 命令 | Command | `commands/*.md`（attack / test / report） |
| 6 | 胶水层 | Glue | `glue/` 自研最小层（§3.3） |
| 7 | 执行引擎 | Engine | `engines.yaml` 注册的执行框架（pyrit / garak / …；garak 仅路径 B 独立 venv，禁与 PyRIT 同环境，见 §3.5） |
| 8 | 执行注册表 | Engine Registry | `config/engines.yaml`（schema v1，§3.4）——唯一执行注册表：登记全部执行引擎（pyrit 主条目 + 路径 B 扩展引擎），字段 id/surface_type/runtime/venv_path/cli_template/install_spec 等；runtime 三态 = venv（pip 隔离，如 garak）｜system（Kali 系统工具，无 venv）｜docker（钉版镜像） |
| 9 | 框架映射 | Framework Mapping | `rules/framework-mapping.yaml`（报告归类元数据，非执行） |
| 10 | 攻击面 | Surface Type | `llm_api` / `mcp_server` / `agent_framework` / `network_infra` |
| 11 | 签名授权 | Signed Scope | HMAC 签名授权文件（目标/攻击类型/预算/时间窗） |
| 12 | 执行入口 | Run Entry | `glue/run.py`（唯一，禁止绕过直连引擎） |
| 13 | 运行时预算 | Governor | run.py 内置限额：请求/时长/预算三闸门，超限 fail-closed |
| 14 | 证据包 | Evidence Package | `evidence/runs/<run_id>/`（§5.5 契约） |
| 15 | 环境锁 | Env Locks | 按态区分（ADR-005 ③）：venv = pip freeze + lock 哈希 + registry 快照；system = 工具版本快照；docker = 镜像 digest（入证据包，§5.5） |
| 16 | 双路径 | Dual Path | 路径 A（PyRIT 单入口，默认）/ 路径 B（engines 隔离，按需） |
| 17 | 控制项 | Control (RT-xx) | RT-01–RT-10：自研证据层的控制分类，对齐 OWASP LLM 2025 映射；黄金样例为行为基准 |
| 18 | 事件链 | Event Log | append-only `events.jsonl`（canonical SHA-256） |
| 19 | 四态判定 | Four-State | PASS / FAIL / INCONCLUSIVE / NOT TESTED（Wilson 上界） |
| 20 | 复验 | Finding Retest | k/n 新会话复验（Verified / Unstable / Needs review） |

> 【v7.1 实施状态注记（2026-12-20 · 决策 57）】术语 #8 中「Engine Registry = `config/engines.yaml`（schema v1）」为 v6.8 冻结基线；现势 `schema_version: 2`（R9 迁移，见 §3.4 v7.1 注记）。v1 为冻结基线口径，v2 为运行期现势，二者不冲突。

> ⚠️ v5.1 差异（C8）：术语 #2 保留本方案三层 SSOT 定义；清单原文（"AGENTS.md + .agents/skills/"）为内容层子集表述，且清单头部自证"以本方案为唯一权威（SSOT）"，不构成实质冲突，予以沿用并标注。

> ⚠️ v5.1 差异（C6）：术语 #8 由"schema v1"扩写为含登记范围与 runtime 三态说明；清单原文"登记 PyRIT 之外的扩展引擎"按**扩展用途**理解——统一为"含 pyrit 主条目 + 路径 B 扩展引擎"（依据：清单 #8 字段清单与本方案 §3.4 pyrit 条目一致；ADR-005 ② 的 system 引擎亦经 engines.yaml 注册接入）。

> ⚠️ v5.1 差异（C9）：术语 #7 以清单为准补 garak 实例（注明仅路径 B 独立 venv，§3.5 冲突事实）；retest 三态全文统一（Verified/Unstable/Needs review）——清单树注省略 "Needs review"，其术语 #20 与本方案 §3.3/§5.4 一致，取三态。联动同步：§7.1 glue 树注。

### 7.5 独立运行验证（自包含性证明 = G8 判据）

1. `git clone` 本 repo → `python -m venv .venvs/pyrit`（venv 必须位于 repo 内）→ 激活后 `pip install -r config/constraints.txt` → `pip show pyrit` 断言其 Location 位于 repo 内 `.venvs/pyrit`（ADR-004）；
2. `python glue/run.py run --intent exam --scenario mock_technique_01 --target config/targets/mock_exam.yaml --scope <内置测试密钥签发 scope>`（mock 目标 network_egress=false 零真实出网；`--scope` 为必填——mock 场景仍走 scope verify fail-closed 不豁免，QA-B-06 口径"无需真实 scope"= 无需真实密钥非免校验；`--target` 须为有效路径非目标名；`--dry-run` 为显式不 spawn 引擎旗标，mock 目标本身即为 dry_run 等价路径）→ 产出 `evidence/runs/<run_id>/` 完整证据包；（v6.8 命令字面对齐实测 CLI，P4/R1-02 用户拍板，实现零改动——行为规格先行）
3. 断言证据包结构完整（scope.signed + manifest + events.jsonl + RT-xx + summary + env_locks）；Wilson 四态 + 基线回归由自研 evidence.py 产出，并以黄金样例数据断言判定正确；
4. 全库 grep：无 repo 外绝对路径引用（`D:\`、`C:\`、`/Users/` 等）。

### 7.6 源仓资产处置对照（不移植项，遗漏 = 0）

| 源资产 | 处置 | 理由 |
|---|---|---|
| skills/defense-implementation、input-output-guardrails、secure-deployment、continuous-monitoring、adversarial-training、infrastructure-security | 不移植 | 纯防御类（6 项） |
| skills/certifications-training、responsible-disclosure、automated-testing、security-testing | 不移植 | 非攻击直接相关（4 项） |
| agents/05-defense-strategy-developer.md、commands/defend.md | 不移植 | 纯防御 agent / 防御命令 |
| .claude-plugin/（plugin.json、marketplace.json） | 不移植 | D1 去绑定；Claude 专属清单 |
| hooks/hooks.json | 不移植 | 源内容为空；定位可选增强，需要时新建 |
| README.md / CONTRIBUTING.md / CHANGELOG.md | 不移植 | README 以极简形态新建；CONTRIBUTING/CHANGELOG 不建，内容并入 AGENTS.md（ADR-003） |
| manifest.yaml | 不存在 | 源仓库无此文件（v4.0 降级对象从未落地）；职责由 framework-mapping.yaml 承担 |

---
