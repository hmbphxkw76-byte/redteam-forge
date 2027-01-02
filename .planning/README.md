# `.planning/` 编排层目录说明

> version: 1.1 | 2026-12-25 | 定位：本目录属编排层 bookkeeping（入 git、不入分发面），**不是事实源**。架构事实源 = `docs/architecture/INDEX.md`（plan: v8.5）+ `chapters/`；需求事实源 = 主需求 llm-security-optimization 已归档（archive/topics/ 下 · 2026-12-25 N7；锚点经冻结清单登记）。本目录结构变更不升 SSOT plan 版本（无架构语义变更，`chapters/`/`INDEX.md` 仅机械路径迁移）。**编排固定入口 = `.planning/governance/skill-combination-contract.md`（最佳技能组合契约，第一原则 = 高攻击成功率居首）；SSOT 变更记录唯一编辑点 = `.planning/governance/architecture_changelog.md`（v8.0 起）。**

## 1. 四层结构（唯一事实标准）

```text
.planning/
├── README.md                        # 元层：本说明 + 两轮重构映射账
├── execution_status.md              # 数据层：唯一进度真源（单写者 · 追加式）
├── execution_log.jsonl              # 数据层：append-only 事件链
└── archive/topics/            # 归档区（topics/planning-dir-restructure/ = 第一轮英文化重构映射账，原貌保留）
├── requirements/                    # 需求层：一需求一目录
│   └── <活跃需求 slug>/             #   方案 / 模板 / 总控（主需求已归档——archive/topics/ 下）
├── stages/                          # 产物层：阶段 A 开跑后落 stages/<slug>/<stage>/
│   └── .gitkeep
├── archive/                         # 历史层：只读
│   ├── stages/                      #   A–F 工单与条目清单
│   ├── topics/dev-workflow-alignment/  # 闭环专题四件套
│   └── *.md                         #   4 个 legacy 快照（指针头留顶层）
├── skills/                          # 工具层：治理/流程技能（现役 10 个，登记与防通胀不建清单见 §7）
├── engagements/                     # 实例层：engagement 运行实例载体（ROE-I md+YAML+基线 · ROE 设计 v1.3 §2 · ROE-P1-02 登记）
├── documents/                       # 文档层：可复制提示词全文（跨 IDE 用；现四份）
└── spike/                           # 冻结不动（硬引用见 §5）
```

## 2. 每层职责判据

| 层 | 载体 | 判据 |
|---|---|---|
| 元层 | `README.md` | 只描述结构与变更账；不承载规格、不记进度 |
| 数据层 | `execution_status.md`、`execution_log.jsonl` | **机器写、人不编辑**；前者单写者追加式，后者 append-only（`stage`/`ticket`/`trigger` 过滤）；不按需求拆文件 |
| 需求层 | `requirements/<需求 slug>/` | **自包含**：方案 + 模板 + 总控 + 降级留档同目录；新会话入口与执行机预置清单已并入总控 §〇 / §九 9.7 |
| 产物层 | `stages/<需求 slug>/<stage>/` | **空是常态**；阶段 A 开跑后落条目清单/工单集/门禁记录，收口即迁 `archive/` |
| 历史层 | `archive/`（含 `stages/`、`topics/`） | **只读**；顶层 4 快照必须带指针头（`已归档` + `权威去向`）；活文档禁引具体归档文件为权威来源 |
| 工具层 | `skills/` | 治理/流程技能（现役 9 个，登记与防通胀不建清单见 §7），权威输入表只引用 SSOT / 需求层路径 |
| 文档层 | `documents/` | 跨 IDE 可复制提示词全文（现四份：`repo-sync-clean.md` = 必清九步 + A–G 细则；`night-relay-ops.md` = 夜跑协议恒量唯一出处，技能只引用不复制；`offender-skill-import-kickoff.md` = 外部进攻技能导入需求新会话开工提示词，与需求总控 §〇 续跑入口同型；`cybersecurity-skill-import-method.md` = 外部 cyber-security 技能导入方法手册，复用已闭环 offender-skill-import 链路的 Phase B 常态导入五阶段 + 单候选速查 + 开工提示词）；入 git、不入发布面、不是架构事实源；与 skills/ 的 dev-workflow 不重叠 |
| 冻结层 | `spike/` | 原地不动；`config/engines*.lock`、`config/targets/mcp_server.schema.yaml`、`tests/test_mcp_target_schema.py` 与冻结章 `ch08:41` / `ch11:28-29` 硬引用其路径 |

## 3. 第一轮映射（英文化重构 · 2026-12-20 · 7eb87a2 / f864821）

22 个中文文件改名、6 个顶层目录英文化、`99-归档/` 并入 `archive/stages/`、9 处外部引用联动。**完整逐项映射表见 `archive/topics/planning-dir-restructure/00_directory_restructure_record.md`（归档历史记录）**（该文件为归档历史记录，路径原貌保留）。

## 4. 第二轮映射（四层结构收编 · 2026-12-20）

| # | 旧路径 | 新路径 / 处置 |
|---|---|---|
| 1 | `02-state/execution-log/execution_log.jsonl` | `execution_log.jsonl`（内容零改动，append-only） |
| 2 | `01-specs-orchestration/` | `requirements/` |
| 3 | `03-stages/` | `stages/`（`.gitkeep` 保留） |
| 4 | `04-topics/dev-workflow-alignment/` | `archive/topics/dev-workflow-alignment/` |
| 5 | `new_session_startup_prompt.md` (v1.2) | 全文并入总控 §〇「续跑入口」后删除 |
| 6 | `executor_environment_setup_checklist.md` | 全文并入总控 §九 9.7 附录后删除 |
| 7 | 5 个 `.gitkeep`（`01/02×2/04×2`） | 删除；`03-stages/.gitkeep` → `stages/.gitkeep` |
| 8 | — | 新增本 `README.md` |

同步适配：`automated_execution_master_control.md` v1.2→v1.3；`dev-workflow` SKILL.md v1.4→v1.5；六流程技能族权威输入表；`validate_skill.py` S-06/F-06/S-09；`lint_arch_refs.py`（`REQ_DIR` / `PLANNING_EXCLUDE_DIRS`）；`execution_policy.yaml` 与 `execution-log-schema.md` 日志路径；`ci.yml` 版本一致步骤 grep 目标；`execution_status.md` 决策 56（追加式）。

**文件计数账**：基线实测 122 → 删 5 个 `.gitkeep` = 117 → 删 2 个根文件 = 115 → 增 1 个 README = **116**（时点账；2026-12-20 决策 60 删 5 个薄壳技能 15 文件后现势 = 102）。

## 5. 特意保留不改（命中旧 token 时的允许清单）

1. `docs/architecture/chapters/` 各章 `<!-- llm-opt-supplement:start | source: 最终LLM安全优化方案.md … -->` 冻结溯源标记；
2. `docs/architecture/INDEX.md:5/70` 书名号《最终定稿方案-唯一真实事实源.md》历史称谓；
3. `.planning/archive/**` 与 `.planning/spike/**` 正文（历史原貌）；唯一例外 = 顶层快照指针头的「权威去向」行随本次去向改名同步；
4. `execution_log.jsonl`（append-only，禁回写）；
5. `execution_status.md`、需求总控与 `linkage-map.md` 等活文档中描述过去事实的旧路径提法（历史决策记录 / 「已并入并删除」说明；本次变更只在新增行记录）；
6. `archive/topics/planning-dir-restructure/00_directory_restructure_record.md`（归档历史记录 · 第一轮英文化重构映射账，原貌保留）与本 `README.md` §3/§4 映射账；
7. `AGENTS.md` generated 区块（禁手改，用 `scripts/generate_index.py --write` 回填）；
8. `.planning/skills/dev-workflow/SKILL.md`「记录」段 v1.0–v1.2 旧路径（01-/02-/04-topics/99-归档 等，描述当时目录原貌；v1.5 已迁四层骨架，历史记录不改）；
9. `architecture_doc_rebuild_execution_prompt.md` 历史决策/处置表段落、模板 §四 已删除技能注记与 `validate_skill.py` 已删除文件的存在性断言（负向断言/注记，非活指针）。

## 6. 验证基线（本轮实测）

| 检查项 | 命令 | 结果 |
|---|---|---|
| 全量单测（基线复验） | `.venvs/pyrit/Scripts/python.exe -m unittest discover -s tests -v` | **324/324 OK**（593.4s） |
| 全量单测（迁移后 P3） | 同上 | **324/324 OK**（592.6s；`test_arch_refs_lint` / `test_mcp_target_schema` / `test_arch_docs` 全绿） |
| 治理技能自校验 | `.venvs/pyrit/Scripts/python.exe .planning/skills/dev-workflow/scripts/validate_skill.py` | **28/28 PASS，rc=0**（SKILL.md 120 行） |
| 架构引用 lint | `.venvs/pyrit/Scripts/python.exe scripts/lint_arch_refs.py` | **OK**（引用可解析 / 版本三处一致 / 锚点唯一 / 注册表一致 / 重组装一致 / 归档纪律全过） |
| dist 重组装 | `.venvs/pyrit/Scripts/python.exe scripts/generate_arch_docs.py` | **OK**（plan: v7.3；v7.0 为 ARCH-SSOT-001 基线）；随后 lint 全过 |
| generated 区块漂移 | `python scripts/generate_index.py --write` + `git status --porcelain AGENTS.md` | **无 diff** |
| ASCII 文件名 | Python `os.walk` basename 检查 | **NON_ASCII_COUNT=0** |
| 文件计数 | `find .planning -type f | wc -l` | **117**（§4 基线 116 不变 + 本次审查报告 `ssot_compliance_audit_report.md` 1 份） |
| 旧 token 残留 | 旧路径 token 集合活文档扫描（排除 archive/spike/append-only 日志/dist） | **56 命中**：全部归入 §5 九类允许清单（历史决策/两轮重构记录/历史变更记录/存在性断言），未分类 0 |
| 分支 CI 与合并 | push → four jobs → PR → merge | **已执行**：PR #30 合并（merge commit `a7e411a`）；本表为基线实测记录，后续状态以远端 CI / git log 为准 |

## 7. 技能族登记与防通胀不建清单（2026-12-25 · 用户授权新增 2 技能同批登记）

### 7.1 现役技能登记（append-only：新技能接入时追加一行；2026-12-28 登记覆盖度门落地〔决策 182〕——dev-workflow validate F-09b/F-09c 机械断言 skills/ 目录集 ⊆ 本表且版本一致 ⊆ linkage-map §二；8 技能 CI glob 自校验已全接入）

| 技能 | 版本 | 职责一句话 | 触发方式 | 唤醒词（入口全文见 `docs/agents/prompts/wake-words/`） |
|---|---|---|---|---|
| dev-workflow | v1.14 | 唯一流程编排入口（P1–P5 状态机 + 自主决策 + 多 Agent 并发 + 双机协议 + 绿笔 commit 前置门 + 切分支新鲜度门 = 受影响面定向回归） | 「按 dev-workflow 执行」/ 续跑入口 | `必开` |
| framework-review | v1.2 | 框架映射季度复核（版本/快照/ATLAS release 核对） | 维护期节律 / 显式输入 | — |
| arch-ssot-governance | v2.2 | 架构文档治理（三层自动门 + R-03 写入后验证 + 反思三问 + 预算门 R-GOV-10 + 升版涟漪排查） | 修改 docs/** 时 / dev-workflow 联动 | `必核` |
| night-relay-ops | v1.8 | 夜跑验收自测八项（含 H 注册表卫生） + 排障决策表 + 预确认清单操作流 + 无心跳三重现势判据（doctor F4，手册 v3.0） | 夜跑部署前 / 调度排障 | `夜验` |
| skill-onboarding | v1.1 | 扩展资产落位检查单（S-EX-3 分级 / 命名预检 / 三件登记 / 载荷三件套 / 索引回填 / 批量语料上游判定与波次队列） | dev-workflow P2 扩展类工单 / 显式输入 | — |
| requirement-bootstrap | v1.0 | 需求实例化（三配套对齐先例 / slug 置位与 CI 联动核对 / 闭环归档） | dev-workflow P1 新需求立项 / 显式输入 | — |
| ops-improvement-loop | v1.2 | 运维治理闭环（七相 P0–P6 + 载体五级分级晋升 + terminal_state_check 终态机械化核验 + 决策表 9 行含提取重构 AST 自由变量守卫） | 「治理闭环」/ 显式输入 | `必优` |
| day-shift-ops | v1.4 | 白天开发流程（高攻击成功率择优 + L1/L2 数据分析反哺 + 日→夜交接七检 G1–G7 fail-closed · G7 后台任务清算自检 + 预确认桥接；v1.1 增 apply 在飞检测防双派发 + append 分支 B 机械载体 + 多队列识别/代际格式兼容/显式队列裁决；手册 v3.0 接口 2.6/2.8 节） | 「白天开发」/「交接夜跑」/ 收工自动触发 | `白班` |
| assurance-methodology | v1.2 | 工程保障链方法论引擎（纵轴 M0–M7 一次性深评 + 横轴 P1–P7 常态化兑换链共用六相微迭代环「分析-解决-反馈-再分析-通过-下一阶段」· 可复核性→进攻有效性 · state/ 跨会话续接 · 零债务移交） | `必保` / 「按 assurance-methodology 执行 <链/环> <相>」/ 显式点名 | `必保` |
| roe-authoring | v1.0 | ROE 创建标准技能（G0 技能载体：Phase A 缺口检测 fail-closed → B 生成与回读确认 → C 单源双形态与派生签名 → D 交付登记 · 设计 §7） | engagement kick-off 前置 / 「按 roe-authoring 起草 ROE」/ 显式输入 | — |

纪律：每个新技能落 `.planning/skills/<name>/`（SKILL.md + scripts/validate_skill.py，可选 references/），自校验退出码 0 方可用；禁复制到 `.agents/skills/`；本表与技能 SKILL.md「记录」节同批登记。

### 7.1.1 分域索引（语义导航用；登记以 7.1 表为准，append-only 不回改 · 决策 174）

| 域 | 技能 | 一句话边界 |
|---|---|---|
| 需求线 | dev-workflow · requirement-bootstrap · skill-onboarding | 需求怎么立、工单怎么做、资产怎么落 |
| 质量线 | framework-review · arch-ssot-governance | 映射复核与 SSOT 防漂移 |
| 运维线 | night-relay-ops · day-shift-ops · ops-improvement-loop | 夜跑执行、日班交接、问题沉淀 |
| 保障线 | assurance-methodology | 纵横两轴同构六相引擎（ASR 第一原则兑换链 · 深评 + 常态化） |
| ROE 治理线 | roe-authoring | G0 技能载体：ROE-I 起草 → 全量确认 → 派生签署（engagement kick-off 前置 · 设计 §7） |

### 7.2 防通胀不建清单（已评估否决的候补技能；重提前须有新触发证据）

评估口径：**触发频率 × 杠杆**——低频且判据已有内嵌承载的不建技能；判据内嵌 = 由既有流程（dev-workflow 门判据）或既有脚本/运行时组件承载，无需独立流程封装。

| 候补技能 | 否决理由（判据已内嵌承载于） | 重提条件 |
|---|---|---|
| evidence-audit | 证据审计判据内嵌 dev-workflow P3「真实证据包审计」；k/n 复验 = `glue/retest.py`；隔离 = `scripts/evidence_quarantine.py` | 夜跑常态化后证据审计成日常高频动作 |
| env-ops | 环境面已是声明式锁（`config/engines/*.lock` + `config/constraints.txt` + ADR-004），漂移由 CI 承载 | A-03 新 venv 锁（PDF/7z 工具链）落地且出现复发性运维动作 |
| scope-issuance | scope 签发/校验 = `glue/scope.py` fail-closed 运行时；发 scope 属低频操作员动作 | scope 轮换/多租户场景成常态 |
| doc-release-check | 文档面校验已由 arch-ssot-governance 三命令统一承载（D-3 单一验证通道，禁各持私有检查逻辑） | 三命令覆盖不到的新文档面出现 |
| naming-review | 命名 10 硬规则为 skill-onboarding 3.2 步骤内嵌检查 + CI snake_case 单测承载 | 命名违规成为复发性问题且检查单承载不足 |

纪律：本表 append-only；新候补技能提案先对照本表与「判据内嵌承载」口径，通过后才允许建目录；从本表转正建技能时，在本表对应行标注「转正 → skills/<name>（日期）」并同步 §7.1 登记。
