# `.planning/` 编排层目录说明

> version: 1.0 | 2026-12-20 | 定位：本目录属编排层 bookkeeping（入 git、不入分发面），**不是事实源**。架构事实源 = `docs/architecture/INDEX.md`（plan: v7.6）+ `chapters/`；需求事实源 = `requirements/llm-security-optimization/llm_security_optimization_plan.md`（v0.10.1）。本目录结构变更不升 SSOT plan 版本（无架构语义变更，`chapters/`/`INDEX.md` 仅机械路径迁移）。

## 1. 四层结构（唯一事实标准）

```text
.planning/
├── README.md                        # 元层：本说明 + 两轮重构映射账
├── execution_status.md              # 数据层：唯一进度真源（单写者 · 追加式）
├── execution_log.jsonl              # 数据层：append-only 事件链
└── archive/topics/            # 归档区（topics/planning-dir-restructure/ = 第一轮英文化重构映射账，原貌保留）
├── requirements/                    # 需求层：一需求一目录
│   └── llm-security-optimization/   #   方案 / 模板 / 总控 v1.12 / 核验报告 / 降级留档 / 非编排面验证总控 v2.0
├── stages/                          # 产物层：阶段 A 开跑后落 stages/<slug>/<stage>/
│   └── .gitkeep
├── archive/                         # 历史层：只读
│   ├── stages/                      #   A–F 工单与条目清单
│   ├── topics/dev-workflow-alignment/  # 闭环专题四件套
│   └── *.md                         #   4 个 legacy 快照（指针头留顶层）
├── skills/                          # 工具层：2 个治理技能（dev-workflow + framework-review）
├── documents/                       # 文档层：可复制提示词全文（当前唯一 = 必清，跨 IDE 用）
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
| 工具层 | `skills/` | 2 个治理技能（dev-workflow + framework-review），权威输入表只引用 SSOT / 需求层路径 |
| 文档层 | `documents/` | 跨 IDE 可复制提示词全文（当前唯一 = `repo-sync-clean.md` 必清）；入 git、不入发布面、不是事实源；与 skills/ 的 dev-workflow 不重叠 |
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
