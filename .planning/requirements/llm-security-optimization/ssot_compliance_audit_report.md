# SSOT 一致性全面审查对比报告

> version: 1.4 | 2026-12-20 | 基准：`docs/architecture/INDEX.md`（plan: v7.2）+ `chapters/00–12` | 性质：编排层 bookkeeping，非架构事实源
> 审查范围：实现 / 执行方案 / 验证流程 / 文档陈旧残留 / 目录组织与命名 / 需求-架构对齐（v1.4 新增 §8）
> 结论：**架构实现面整体合规（324/324 单测绿、四类 CI job 齐备、治理脚本全绿）。共 17 项发现已全部处置：5 项活文档修正（PR #34 / commit `cd1e0ae`）+ 9 项待决项按用户「对齐最佳实践/择优执行」授权经 §0.4 升版 v7.0→v7.1 与单写者回写完成（决策 57）+ 1 项留痕 + 1 项并发会话已解决 + 1 项可选不执行。当前无待拍板项。**（以上为 v1.3 结论，保留留档）
> v1.4 增补（2026-12-20 · 需求-架构对齐核验总控 v3 · 决策 61）：新增 §8《需求-架构对齐核验（v1.4）》——基线 SSOT v7.2 · HEAD `0d8eaf1` · CI run 50582476184 四 job 全绿；D1–D8 核验：7 维 PASS + D5 PARTIAL；偏差 3 项（G-01 待拍板入 R1-04；G-02/G-03 已直修）；本轮零 SSOT 升版（R-03 门未触发）；会话可安全关闭：是。

---

## 1. 审查基线与口径

| 项 | 内容 |
|---|---|
| 架构 SSOT | `docs/architecture/INDEX.md`（版本行唯一出处）+ `chapters/`（内容唯一编辑点）+ `dist/merged_full.md`（生成物，禁手改） |
| 需求级输入 | `.planning/requirements/llm-security-optimization/` 五份文档；`python_dir_structure_module_split_plan.md` v0.4.0 为**降级留档**（`redteam_forge/` 否决、禁增 glue、glue 冻结三项已作废），仅 §0.0 第 6 条软标准可引用，不作漂移判据 |
| 编排事实 | `.planning/README.md`（四层结构 / 两轮映射 / §5 允许清单）、`execution_status.md`（唯一进度真源，append-only 单写者）、`skills/` 七技能 |
| 工作树 | 审查起点 `chore/readme-planning-structure-sync` @ `bd35e09`（干净）；审查期间并发会话完成 PR #31/#32，当前 HEAD = `main` @ `1879cd4`。本轮改动仍为未提交工作树状态（5 改 + 1 新增），无提交、无推送 |
| 分类 | A = 真实漂移｜B = 已裁决豁免｜C = 冻结历史/冻结正文（须走 §0.4）｜D = 待拍板 |

---

## 2. 逐条发现表

| ID | 严重度 | 规范依据 | 实测证据 | 分类 | 建议修正 | 状态 |
|---|---|---|---|---|---|---|
| F-01 | 重要 | 需求总控 v1.3 §〇 第 4 条（ARCH-SSOT-001 已闭环，下一主线 = llm-security-optimization 阶段 A P1）；`.planning/README.md` §2 数据层唯一进度真源 | `execution_status.md:1` 仍写「当前工单：ARCH-SSOT-001」，同段又记 P0–P4 全 done | A / D | 经单写者**追加式**回写当前工单为「待初始化（llm-security-optimization 阶段 A P1）」，不改写历史行 | 已执行（单写者追加回写，决策 57） |
| F-02 | 重要 | `INDEX.md` 版本行 v7.0；INDEX §四版本三处一致；AGENTS.md 头部 `plan: v7.0` | `execution_status.md:28`「当前方案版本 = v6.8」 | A / D | 同上，追加状态修正行（v7.0） | 已执行（单写者追加回写，决策 57） |
| F-03 | 重要 | 总控 v1.3 §〇 frontier 快照；`INDEX.md` v7.0；`chapters/11` §11.2 v7.0 变更行 | `automated_execution_master_control.md:71` 阶段 A 前置仍写「当前 SSOT v6.7…v6.7→v6.8 P4 升版登记」，与同文件 `:45` 的「已闭环」自相矛盾 | A / D | 总控升 v1.4：阶段 A 前置改为「v7.0 基线干净 + ARCH-SSOT-001 已闭环 + WP-01 启动」 | 已执行（总控 v1.4，决策 57） |
| F-04 | 重要 | `chapters/03` §3.4 唯一执行注册表；`chapters/07` §7.3 规则 2/5/9；优化方案 §3.5 禁同环境装 garak | `.agents/skills/red-team-frameworks/SKILL.md:196` 原写「garak … registered in config/engines.yaml」；实际 `config/engines.yaml` 仅 pyrit / mcp_harness / ad_system 三条，无 garak | A | 改为「NOT currently registered …；注册需 venv 隔离 + V14 单点 cli_template」 | **已修正** |
| F-05 | 提示 | 总控 v1.3 头部（`.planning/README.md` §4 同步适配） | `.github/workflows/ci.yml:5` 注释「总控 v1.1 §九 9.5」 | A | 改「需求级总控 v1.3」 | **已修正** |
| F-06 | 提示 | 同上 | `config/targets/llm_api.schema.yaml:4`、`mcp_server.schema.yaml:9` 注释「总控 v1.1 §九 9.5」 | A | 改「需求级总控 v1.3」 | **已修正** |
| F-07 | 提示 | git log `a7e411a`（PR #30 已合并） | `.planning/README.md:80`「分支 CI 与合并 … 待用户确认后执行」 | A | 改「已执行：PR #30 合并（a7e411a）」 | **已修正** |
| F-08 | 提示 | `.planning/README.md` §5 允许清单原仅列 7 类，遗漏历史变更日志中的旧路径与负向断言 | 旧路径 token 活文档扫描 56 命中，其中 `dev-workflow/SKILL.md:115–117`、`architecture_doc_rebuild_execution_prompt.md:4/110/125/183/184/186`、`validate_skill.py:170` 未落入原清单 | C（清单缺口） | 补 §5 第 8/9 项；§6 计数 38→56 | **已修正** |
| F-09 | 重要 | `chapters/03` §3.4「schema v1（一期冻结；变更走 schema_version 递增）」；§7.4 术语 #8；§7.3 规则 9；INDEX §四（语义变更走 §0.4） | `config/engines.yaml:12` `schema_version: 2`，文件头已记 R9 v1→v2 迁移（execution / scenarios 字段），测试与 CI 全绿 | C | 在 `chapters/03` §3.4 与 `chapters/07` §7.4 #8 追加 v2 迁移注记（版本递增 + §11.2 记录 + dist 重组装），**不直接改冻结正文** | 已执行（v7.1 注记，决策 57） |
| F-10 | 重要 | `chapters/03` §3.3「启用路径 B 前不实现（D7 条件验收）」；§8.1 V15 条件验收（仅启用路径 B） | `glue/engines.py` 609 行、V15 七断言全绿、engines.yaml 注册 mcp_harness(venv)/ad_system(system)、阶段 E done | C | §0.4 注记 D7 条件已满足、路径 B 于阶段 E 落地，保持原冻结文字不改 | 已执行（v7.1 注记，决策 57） |
| F-11 | 提示 | `chapters/07` §7.1 目录树（唯一出处）仅列 `scripts/generate_index.py`；INDEX §四登记治理脚本 | 实际 `scripts/` 含 `generate_arch_docs.py`、`lint_arch_refs.py`（v7.0 新增，CI arch job 依赖） | C | §0.4 补树行，注明两脚本为 v7.0 治理脚本 | 已执行（v7.1 注记，决策 57） |
| F-12 | 提示 | §7.1 树 `config/targets/` 仅列 llm_api.schema.yaml / mock_exam.yaml / *.local.yaml | 实际另有 `mcp_server.schema.yaml`、`network_infra.schema.yaml`，均已由 engines.yaml 条目引用 | C | §0.4 补两行（按 surface_type 一 schema 的既有规则） | 已执行（v7.1 注记，决策 57） |
| F-13 | 提示 | §7.1 `.planning/` 树注「中文文档允许（不入分发面）」 | 两轮重构后 `.planning/` 为四层英文结构（requirements/stages/archive + 根级数据文件），见 `.planning/README.md` §1 | C | §0.4 将树注改为指针式「结构见 `.planning/README.md` §1（非架构语义）」 | 已执行（v7.1 注记，决策 57） |
| F-14 | 提示 | `.planning/README.md` §5 第 1/2 项允许清单 | `chapters/03:419`「当前基线 v6.7」、`chapters/12:33`「latest = v1.2.1」、INDEX:5/70 书名号历史称谓、各章 `llm-opt-supplement` 溯源标记 | B / C | 保留不改（描述过去事实的冻结历史） | 留痕，无需动作 |
| F-15 | 信息 | §7.1 根级树、§7.2 gitignore | 审查起点根级存在空目录 `.screenshots/`（未被 git 跟踪） | C | 并发会话已在 `f2d3c72` 将 `.screenshots/`、`.pytest_cache/` 加入 `.gitignore`；本项按已解决处理，衍生漂移见 F-17 | 已由并发会话解决 |
| F-16 | 提示 | §8.3 静态校验 job 内容列「映射 lint + 快照哈希（G6）」「SKILL.md frontmatter 校验」 | CI 无同名独立步骤，实际由 `python -m unittest discover -s tests` 一步承载（test_framework_mapping / test_agentic_scenario_demo 等）；324 全绿 | A（可理解性） | 可选：在 CI 该步骤注释中列出承载的 §8.3 条目，便于审计追溯 | 可选优化，非合规失败 |
| F-17 | 提示 | `chapters/07` §7.2 gitignore 清单（v6.8 冻结逐字，14 行） | 当前 `.gitignore` 为 16 行（新增 `.pytest_cache/` 第 8 行、`.screenshots/` 第 16 行，随 PR #32 合入 main） | C | 若保留两条规则，须走 §0.4 在 §7.2 增注记（版本递增 + §11.2 + dist 重组装）；否则回退两行。本轮不擅改（并发会话已获用户确认） | 已执行（v7.1 注记，决策 57） |

---

## 3. 专项一：实现 / 执行方案 / 验证流程符合性

**符合项（机械验证通过）**
- 唯一执行入口：`glue/run.py --help` 暴露 `run/resume/abandon/gc`，`run` 子命令含 `--intent/--scenario/--target/--scope/--dry-run`，与 §7.5 步骤 2 字面一致；未发现 `redteam_forge/` 目录（v0.4.0 裁决兑现）。
- 五唯一组件：`config/engines.yaml`、`glue/run.py`、`glue/intent_to_cli.yaml`、`rules/framework-mapping.yaml`、AGENTS.md 版本行均在位；框架映射带 source_url/verified_at/snapshot_sha256，"latest" 仅出现在禁用规则注释中。
- 证据包契约：抽样 `evidence/runs/20261219T163459Z-12g9z6/` 与 §5.5 全集一致（scope.signed / manifest / events / result / evidence/RT-01..10 / raw-output.sha256 / oscal / summary / env_locks / report）。
- 验收与 CI：§8.3 四类 job 在 `ci.yml` 齐备（static-checks / arch-docs-consistency / smoke-test / evidence-drill）；V1 单向边集、V11/V12/V13/V14/V15/V16 由 324 用例承载，全量实跑 OK。
- 版本三处一致：`generate_arch_docs.py --check`、`lint_arch_refs.py` 均 OK（INDEX = AGENTS 头部 = dist 头部 = v7.0）。
- 生成式索引：`generate_index.py --check` OK；AGENTS.md 120 行（≤120 预算）。
- `.gitignore`：原有 14 行与 §7.2 逐字一致；审查期间并发会话合入两条缓存规则（现 16 行），构成 F-17 冻结口径漂移，不影响运行期行为。

**偏差项**：F-01/F-02/F-03（编排层状态与计划陈旧）、F-04（发布面 skill 事实错误）、F-09/F-10/F-17（SSOT 正文未随实现标注）、F-16（CI 步骤可追溯性）。未发现代码层绕过 `run.py`、schema 越权、证据链断裂或测试缺口。

---

## 4. 专项二：文档陈旧残留与更正

- 旧路径 token 活文档扫描（排除 archive/spike/append-only 日志/dist）：**56 命中**，全部可归入 `.planning/README.md` §5 九类允许清单；未分类 = 0。第一轮两轮重构记录、`execution_status.md` 历史决策段、总控变更记录、负向存在性断言均按「描述过去事实」保留。
- 原允许清单缺两类（dev-workflow SKILL 记录段、架构重构提示词历史段 + validate_skill 负向断言）已补录（F-08），避免了把历史记录误判为活指针。
- 已更正的**活文档过时描述**：F-04/F-05/F-06/F-07（共 5 个文件）。
- 未自动更正的**冻结正文过时描述**：F-09/F-10/F-11/F-12/F-13，须走 chapters/00 §0.4（版本递增 → 11 章 §11.2 → AGENTS 头部同步 → dist 重组装 → lint/CI 绿），不得就地私改。

---

## 5. 专项三：目录组织与命名

| 检查维度 | 依据 | 结论 |
|---|---|---|
| 发布面英文小写 snake_case | §7.3 规则 1、规则 9 | 通过：tracked 路径非 ASCII = 0；20 个 skill 目录名 = frontmatter `name` = 引用名，失配 = 0 |
| 同一概念唯一名称 | §7.3 规则 2 | 通过：无 `skills/` 根目录、无 `frameworks.yaml` / `framework-map.yaml`、无厂商薄壳 |
| agent / 命令命名 | §7.3 规则 4、§7.1 | 通过：7 个 `NN-<role-slug>.md`、3 个命令文件、frontmatter 无 `model: sonnet`（发布面） |
| 枚举固定 | §7.3 规则 5 | 通过：surface_type 四值、runtime 三值；docker 无条目不构造数据（V15 诚实降级） |
| run_id 与目录契约 | §7.3 规则 6/7 | 通过：抽样 run_id 符合 `<UTC>-<6位随机>`；`evidence/runs/<id>/`、`exchange/<id>/<engine_id>/` 契约在位 |
| gitignore | §7.2 | 审查起点逐字一致（14 行）；并发会话后 16 行，新增两条缓存规则未同步冻结正文（F-17） |
| 目录树唯一出处 | §7.1 | **部分过时**：scripts/ 与 config/targets/ 三项未登记、`.planning/` 树注未反映四层结构（F-11/F-12/F-13） |
| .planning 四层结构 | `.planning/README.md` §1 | 通过：requirements / stages / archive / 根级数据文件 + skills / spike；实测文件数 116 与 §4 账一致 |
| 职责单一性 | §7.1 / `.planning/README.md` §2 | 通过：需求级自包含、产物层空为常态、历史层只读、数据层单写者 |

**结论**：目录组织整体清晰、命名准确；唯一实质问题是 §7.1 作为「唯一出处」未随 v7.0 治理脚本与路径 B 扩展同步，属文档侧漂移而非目录侧混乱。

---

## 6. 验证记录

| 检查 | 命令 / 口径 | 结果 |
|---|---|---|
| 架构重组装 + 版本一致 | `scripts/generate_arch_docs.py --check` | OK，diff 为空，v7.0 三处一致 |
| 架构引用 lint | `scripts/lint_arch_refs.py` | OK（引用/版本/锚点/注册表/重组装/归档纪律全过） |
| 生成式索引 | `scripts/generate_index.py --check` | V2 CHECK OK |
| 治理技能自校验 | `.planning/skills/dev-workflow/scripts/validate_skill.py` | 28/28 PASS，rc=0 |
| 全量单测（审查基线） | `PYTHONPATH= .venvs/pyrit/Scripts/python.exe -m unittest discover -s tests` | Ran 324 tests，OK（277.7s） |
| 全量单测（更正后复跑） | 同上 | 见下方「复跑结果」 |
| 旧路径 token 残留 | 活文档集合扫描（含本次新增允许项） | 56 命中，全部落入 §5 九类，未分类 0 |
| 非 ASCII tracked 路径 | `git ls-files` + Python 字符检查 | 0 |
| skill 命名三者一致 | 20 目录 vs SKILL.md frontmatter `name` | 失配 0 |
| 工作树（报告落地时） | `git status --short` | PR #34 已合入 `main@cd1e0ae`；v7.1 注记批次在 `chore/ssot-v7.1-status-alignment` 分支待提交 |
| PR #34 CI | `gh pr checks 34 --watch` | 四类 job 全绿：static-checks 1m15s / arch-docs-consistency 8s / smoke-test 1m1s / evidence-drill 46s（run 50575097755） |

**复跑结果**：更正后全量复跑 `Ran 324 tests in 442.005s → OK`（`PYTHONPATH=` 清空 + `.venvs/pyrit` 解释器）；重组装 --check 与版本三处一致同轮输出 OK。无回归、无新增失败。

---

## 7. 处置闭环与下一步（v1.2 更新）

1. **F-01～F-03 已执行**：`execution_status.md` 的「当前工单 / 当前方案版本 / 双机状态字段」已单写者追加式更正；需求总控 v1.3→v1.4 修正阶段 A 前置基线（随后 v1.5 按用户指令清理阶段 A P1 需求段，见决策 58）。
2. **F-09～F-13、F-17 已执行**：按 chapters/00 §0.4 升版 v7.0→v7.1——INDEX 版本行 + chapters/11 §11.2 变更行 + AGENTS 头部 + dist 重组装 + 六处【v7.1 实施状态注记】（冻结原文与 § 号零改动）；需求模板/方案/`.planning/README.md`/`validate_skill.py` 的 SSOT 引用同步 v7.1；实现零改动。
3. **F-14 留痕不改、F-15 已由 PR #32 解决、F-16 可选不执行**（不影响合规判定）。
4. **提交链**：`chore/ssot-compliance-audit` @ `4c07ecb` → PR #34 → merge commit `cd1e0ae`；v7.1 注记批次走 `chore/ssot-v7.1-status-alignment`，待 CI 四 job 全绿后 merge commit 并入 main。全程无 force push、无 `--no-verify`。
5. **下一 frontier**：无（用户 2026-12-20 指令清理阶段 A P1 .planning 需求段，见决策 58；需要时再按总控 §五 初始化）。

---

## 8. 需求-架构对齐核验（v1.4 · 2026-12-20 · 独立事务）

> 触发：用户粘贴《需求-架构对齐核验总控 v3》定稿提示词（等价「确认」）。事务口径 = 需求-架构 SSOT 对齐核验（不初始化需求段、不新建 WP、不实施阶段 A–F 工单）；流程按 `.planning/skills/dev-workflow/SKILL.md` v1.6 §三.1 七步循环 + `execution_policy.yaml`（schema v3）。核验范围 = `.planning/requirements/` 整体（当前 1 slug / 6 文档）+ `docs/architecture/`（INDEX + chapters 00–12 + dist）。

### 8.1 基线快照（2026-12-20 实测）

| 项 | 值 |
|---|---|
| 架构 SSOT | `docs/architecture/INDEX.md` 版本行 plan: **v7.2**（= AGENTS.md 头部 = dist 头部；`generate_arch_docs.py --check` exit 0「版本三处一致」） |
| 需求级文档 | 方案 v0.10.0 · 总控 v1.7 · 模板 v1.2 · 重构提示词 v1.4（留档） · Python 目录方案 v0.4.0（降级留档，不作漂移判据） · 本报告 v1.3→**v1.4** |
| 流程/治理技能 | dev-workflow v1.6（validate_skill 28/28 PASS）· framework-review v1.0（11/11 PASS） |
| 工作树 | `main` @ `0d8eaf1`（= origin/main，干净；ssh fetch 首中；PR #38 merge commit） |
| CI 基线 run | **50582476184** 四 job 全绿（static-checks / arch-docs-consistency / smoke-test / evidence-drill，均 success） |
| 三闸 | generate_arch_docs --check exit 0 · lint_arch_refs exit 0 · generate_index --check exit 0（V2 CHECK OK） |
| 当前阶段/工单 | 无活跃需求段、无在领工单；本会话 = 需求-架构对齐核验独立事务（不建需求段/不建 WP） |

### 8.2 D1–D8 逐维结论

| 维度 | 结论 | 证据（命令 / 文件:行号 / 输出摘录） |
|---|---|---|
| D1 版本一致性 | **PASS** | INDEX.md:3 = AGENTS.md:1-2 = dist 头部 = v7.2（--check「版本三处一致」）；需求总控 :9/:74 v7.2；模板 :3/:30 v7.2；方案 :5 plan: v7.2；`.planning/README.md:3` v7.2；ci.yml:114-121 版本一致步骤目标 = `docs/architecture/INDEX.md` + 需求总控；validate_skill.py:267 S-05 断言 `plan: v7.2`。留档类（python_dir_structure :4 / 重构提示词 :4 的 v7.0 时点表述）按口径不判漂移 |
| D2 吸收完整性 | **PASS** | INDEX §二 映射 14 源章节：11 章 → 8 章增补区（00/01/03/04/05/06/08/10），§2/§9/§13 留需求级；装饰标题锚点 **76 个唯一**（逐章 11/5/8/13/17/11/8/3，归属零错位）；抽检 §0.8 冲突裁决 / §10.2.1 M1 行 / §3.3 模块名与方案原文逐字一致；lint「锚点唯一 + 重组装一致」OK；frontmatter `supplement_status: 待实施` 8 章与映射表一致 |
| D3 引用有效性 | **PASS（附清单补录 G-03）** | lint_arch_refs OK（§ 引用可解析/归档指针纪律/注册表一致）；旧路径 token 活文档扫描 **85 命中（8 文件）**（排除 archive/spike/execution_log/dist）全部落入 README §5 允许清单（补录后清单外 = 0）；中文旧路径 token 15 命中全在 `00_directory_restructure_record.md`（§5 第 6 项）；tracked 非 ASCII 路径 = 0 |
| D4 实施状态对齐 | **PASS** | engines.yaml `schema_version: 2` + pyrit(path_a)/mcp_harness(venv,path_b)/ad_system(system,path_b)；v7.1 注记在位（chapters/03:64/90、07:93/120/162）；v7.2 §12.6 七组件总览与 §6.2（15 存量/20 skills）及 surface_type 实测一致；§7.1 树+v7.1 注记与现场树一致（scripts 3 / config/targets 4 / engines lock 3）；`.gitignore` 16 行与 §7.2 注记一致；chapters/08 §8.1 V15「条件验收」位于「v5.0 状态」历史列、§8.2 G7 为条件规则、ch02 D7 为历史决策行——非滞后声明，本轮无需 §0.4 注记 |
| D5 编排联动 | **PARTIAL（G-01 待拍板 · G-02/G-03 已修）** | 总控 v1.7 / 模板 v1.2 / README / linkage-map（:34/:35 版本备注）/ validate_skill 的 SSOT 引用全部 v7.2；治理 2 技能在位且 ci.yml:124-127 自校验；覆盖矩阵 14 分区**实测 190 行**（M 35）vs 文档声明「M 36 / 191 行」→ G-01；README:14（修复前 :13）「总控 v1.3→v1.7」/ §1 树漏 `00_directory_restructure_record.md` / §4 计数账 116（现势 tracked 102）→ G-02；允许清单 3 处边界未枚举 → G-03 |
| D6 事实复核 | **PASS** | `rules/framework-mapping.yaml`：llm_top_10(edition 2025, verified_at 2026-12-18) / agentic 2026 / mcp beta-2025 / ATLAS `release: v2026.11` / NIST 1.0+GenAI Profile 均带 source_url + verified_at + snapshot_sha256；"latest" 仅存于禁用规则注释（:4）；`test_framework_mapping` 21/21 OK（快照哈希重算 + provenance + 条目完整性）；verified_at 均在季度复核窗内 |
| D7 豁免口径未漂移 | **PASS** | 三处 carve-out 在位：ci.yml:58 `--exclude-dir=architecture`（决策 54 注释）、ci.yml:96 `':(exclude)docs/architecture/**'`（决策 54/55 同构注释）、tests/test_engines_schema.py:52-53 `SCAN_SKIP_DIRS` 含 architecture；`git diff fd758aa..HEAD -- .github/workflows/ci.yml` 仅注释/版本步骤/validate 步骤，carve-out 零放宽；全仓仅 `docs/architecture` 一个 architecture 目录；v7.1/v7.2 未新增 SSOT 文件（仅内容/版本行变更，在既有豁免面内） |
| D8 优先序与指标口径 | **PASS** | 总控 :107 原则 0「ASR 首要…控制不碰载荷、不碰证据原始字节、不阻塞热路径（§0.8）」；chapters/00 增补含 §0.8 冲突裁决；chapters/01:35/69-71 目标函数与指标优先级（目标级主口径 > 尝试级诊断 > … > 工程护栏）；chapters/08 增补 R-10「一级作战指标为验收主口径，二级不得降低一级」；全库 grep「合规优先/防御优先/未清洗即违规」= 0，无口径倒置 |

### 8.3 偏差表（v1.4）

| ID | 严重度 | 依据 | 证据 | 分类 | 处置 | 裁决依据章节号 | 状态 |
|---|---|---|---|---|---|---|---|
| G-01 | 提示 | 模板 §三 分区行数声明；方案 v0.10.0 §3.7；SSOT chapters/03:414（逐字吸收） | 模板 :116/:128 与总控 :150 称「M 36 / 191 行」、总控 :27 称「覆盖矩阵 191 行」、linkage-map :34 称「§三矩阵 191 行」、方案 :520 与 chapters/03:414 称「共 191 行」；实测矩阵 **190 行**（M 35 = M1 15 + M2 8 + M3 12；其余 13 分区 155 与声明一致）；模板 3.11.1/3.11.2/3.11.3 子分区标题 15+8+12=35、:305 小节标题「M（§10.2/§3.6，30 条）」均与摘要行矛盾；溯源 v1.0 基线 185 实测一致、0.10.0「+4 行 +1 组」= +5 → 应 190 | D（待拍板） | 入《待拍板队列》**R1-04** 草案（P4/ADR 格式）；本轮不改 191 文本（与需求方案原文一致） | 红线「不私改方案」+ 总控 §三 第 6 条 + §二.5 裁决上界（触及方案原文/SSOT 冻结增补区）+ 方案 §13 | 待拍板（挂起不阻塞） |
| G-02 | 提示 | `.planning/README.md` §1（唯一事实标准）与现场树/版本 | README:13（修复前；修复后 :14）「总控 v1.3」（现势 v1.7，v1.4–v1.7 未联动）；§1 树漏根级 `00_directory_restructure_record.md`（实际存在、§3 引用）；§4 文件计数账 116 / §6 117（现势 tracked 102，决策 60 删 5 薄壳技能 15 文件） | A（活文档过时） | 直修：:13 → 总控 v1.7 + 核验报告；§1 树补 00_record 行；§4 计数账加时点注记（现势 102） | 总控 §三 第 1 条 + R-01 四判据（引 §7.1 树 / 可回退 / 落方案树内 / 不构成 §0.4 语义变更） | 已执行（chore 分支） |
| G-03 | 提示 | `.planning/README.md` §5 允许清单 × 旧路径 token 扫描 | 活文档 85 命中中 linkage-map.md:38（「已并入并删除」过去事实注记）、README §3/§4 自身映射账、模板:425（已删除技能注记）未逐字落入 §5 九类枚举 | C（缺口：清单补录） | 直修：§5 第 5/6/9 项措辞扩涵盖（清单外 = 0） | 决策 57 F-08 先例 + 总控 §三 第 1 条 | 已执行（chore 分支） |

### 8.4 升版记录

- 本轮**无 SSOT 升版**：D4 核验未发现需 §0.4 追加注记的冻结正文滞后项；未写入 `docs/architecture/**` → R-03 文档联动门未触发。
- G-01 若用户拍板采纳升版方案，届时按 chapters/00 §0.4 走 v7.3 + 需求方案 v0.10.1 + 模板/总控/linkage-map 联动（见 R1-04）；本轮不擅改。

### 8.5 未决项

- **R1-04（待用户拍板）**：覆盖矩阵行数口径更正（191→190，涉及方案 v0.10.0 §3.7 / SSOT chapters/03:414 冻结增补区 / 模板 / 总控 / linkage-map）。草案见 `.planning/execution_status.md`《待拍板队列》R1-04；不阻塞本核验事务收口。

### 8.6 验证记录（v1.4 收口）

| 检查 | 命令 / 口径 | 结果 |
|---|---|---|
| 架构三闸 | generate_arch_docs.py --check / lint_arch_refs.py / generate_index.py --check | 全 exit 0（v7.2 三处一致 / 引用与锚点全过 / V2 CHECK OK） |
| 治理技能自校验 | dev-workflow validate_skill.py + framework-review validate_skill.py | 28/28 PASS + 11/11 PASS |
| 框架映射测试 | unittest discover -s tests -p test_framework_mapping.py | 21/21 OK |
| 全量单测 | `PYTHONPATH= .venvs/pyrit/Scripts/python.exe -m unittest discover -s tests` | Ran 324 tests in 337.758s → OK（零回归） |
| 旧路径残留 | 活文档 token 扫描（排除 archive/spike/execution_log/dist） | 85 命中，§5 补录后清单外 0 |
| tracked 非 ASCII 路径 | git ls-files + Python 字符检查 | 0 |
| 本事务 PR CI | PR #39（run 50585394670）| 四 job 全绿：static-checks 1m26s / arch-docs-consistency 7s / smoke-test 47s / evidence-drill 1m4s；merge commit `151e8c6`（2026-12-20）|
| 工作树 | git status；main = origin/main | 收口时干净（merge commit 并入后同步） |

**会话可安全关闭：是**（G-01 待拍板项已入 R1-04 留档、不阻塞；无未完成工单/无占用共享文件）
