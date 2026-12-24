> 已归档 · 权威去向 = 无（一次性重构历史账本；其描述的 01~04 编号结构已被 dev-workflow v1.5 四层收编取代，现势结构以 `.planning/README.md` 为准）
> 归档日期：2026-12-24（planning-decouple-lifecycle Phase1 P1-6 · git mv 保留历史）

> version: 1.0 | 2026-12-20 | branch: chore/planning-dir-restructure | base: main@6ebd173

# `.planning/` 目录英文化重构 · 调整说明

## 1. 变更说明

本次重构将 `.planning/` 目录体系由中文命名全面迁移为英文命名，目标结构：

- **目录** = 小写 kebab-case + 两位序号：`01-specs-orchestration` / `02-state` / `03-stages` / `04-topics`；
- **文件** = `NN_snake_case.md`（阶段工单 `-`→`_`）；
- **归档统一**：`99-归档/` 并入 `archive/`（阶段工单入 `archive/stages/`，4 个 legacy 快照留 `archive/` 根），删除 `99-归档/.gitkeep`；
- **不动**：`spike/`、`skills/`（已全英文，且对 config/tests/docs 有硬依赖）。

规模：62 项路径改名（含 22 个中文文件、6 个顶层目录、6 个阶段工单目录、工单文件；4 个 archive 快照；3 个根级活文档）+ 9 处外部引用联动 + 1 处 `.gitkeep` 删除。

## 2. 完整新旧路径映射表

### 2.1 顶层目录与根级活文档（9 项）

| 旧路径 | 新路径 |
|---|---|
| `.planning/01-规格与编排/` | `.planning/01-specs-orchestration/` |
| `.planning/02-状态/` | `.planning/02-state/` |
| `.planning/03-阶段/` | `.planning/03-stages/` |
| `.planning/04-专题/` | `.planning/04-topics/` |
| `.planning/99-归档/` | `.planning/archive/`（并入，非简单改名） |
| `.planning/执行状态.md` | `.planning/execution_status.md` |
| `.planning/新会话启动提示词.md` | `.planning/new_session_startup_prompt.md` |
| `.planning/执行机环境预置清单.md` | `.planning/executor_environment_setup_checklist.md` |
| `.planning/99-归档/.gitkeep` | （删除） |

### 2.2 规格文档 `01-specs-orchestration/llm-security-optimization/`（5 项）

| 旧文件名 | 新文件名 |
|---|---|
| `架构文档重构执行提示词.md` | `architecture_doc_rebuild_execution_prompt.md` |
| `自动化执行总控.md` | `automated_execution_master_control.md` |
| `实施对齐与验证提示词模板.md` | `implementation_alignment_prompt_template.md` |
| `最终LLM安全优化方案.md` | `llm_security_optimization_plan.md` |
| `Python目录结构与模块拆分优化方案.md` | `python_dir_structure_module_split_plan.md` |

### 2.3 状态目录 `02-state/`

| 旧路径 | 新路径 |
|---|---|
| `02-状态/执行日志/` | `02-state/execution-log/` |
| `02-状态/执行日志/execution_log.jsonl` | `02-state/execution-log/execution_log.jsonl`（append-only，内容零改动） |

### 2.4 专题目录 `04-topics/dev-workflow-alignment/`（4 项）

| 旧文件名 | 新文件名 |
|---|---|
| `00-闭环交付物.md` | `00_closed_loop_deliverables.md` |
| `01-设计文档.md` | `01_design_doc.md` |
| `02-实施记录.md` | `02_implementation_record.md` |
| `03-验证报告.md` | `03_verification_report.md` |

### 2.5 archive legacy 快照（4 项，原 `archive/` 根）

| 旧文件名 | 新文件名 |
|---|---|
| `自动化执行总控.md` | `automated_execution_master_control_legacy.md` |
| `最终定稿方案-唯一真实事实源.md` | `final_plan_ssot_snapshot.md` |
| `实施对齐与验证提示词模板.md` | `implementation_alignment_prompt_template_legacy.md` |
| `PyRIT-RTxx字段映射规格.md` | `pyrit_rtxx_field_mapping_spec.md` |

### 2.6 阶段工单：条目清单与工单集（6 项）

| 旧路径（`99-归档/`） | 新路径（`archive/stages/`） |
|---|---|
| `阶段A-条目清单与工单集.md` | `stage-a_item_list_and_tickets.md` |
| `阶段B-条目清单与工单集.md` | `stage-b_item_list_and_tickets.md` |
| `阶段C-条目清单与工单集.md` | `stage-c_item_list_and_tickets.md` |
| `阶段D-条目清单与工单集.md` | `stage-d_item_list_and_tickets.md` |
| `阶段E-条目清单与工单集.md` | `stage-e_item_list_and_tickets.md` |
| `阶段F-条目清单与工单集.md` | `stage-f_item_list_and_tickets.md` |

### 2.7 阶段工单目录与工单文件（33 项）

目录映射：`99-归档/阶段[A-F]-工单/` → `archive/stages/stage-[a-f]-tickets/`；工单文件名 `-`→`_`。

**阶段 A（9 项）**
| 旧 | 新 |
|---|---|
| `01-repo-skeleton.md` | `01_repo_skeleton.md` |
| `02-license-readme.md` | `02_license_readme.md` |
| `03-agents-md-skeleton.md` | `03_agents_md_skeleton.md` |
| `04-port-15-legacy-skills.md` | `04_port_15_legacy_skills.md` |
| `05-create-5-new-skills.md` | `05_create_5_new_skills.md` |
| `06-port-agents-commands.md` | `06_port_agents_commands.md` |
| `07-framework-mapping-owasp.md` | `07_framework_mapping_owasp.md` |
| `08-index-and-static-verify.md` | `08_index_and_static_verify.md` |
| `09-stage-a-closeout.md` | `09_stage_a_closeout.md` |

**阶段 B（8 项）**
| 旧 | 新 |
|---|---|
| `01-deps-venv.md` | `01_deps_venv.md` |
| `02-scope.md` | `02_scope.md` |
| `03-targets-mock.md` | `03_targets_mock.md` |
| `04-registry.md` | `04_registry.md` |
| `05-run-entry.md` | `05_run_entry.md` |
| `06-tests-verify.md` | `06_tests_verify.md` |
| `07-ci-skeleton.md` | `07_ci_skeleton.md` |
| `08-payload-registry.md` | `08_payload_registry.md` |

**阶段 C（4 项）**
| 旧 | 新 |
|---|---|
| `01-spike-mapping.md` | `01_spike_mapping.md` |
| `02-evidence-core.md` | `02_evidence_core.md` |
| `03-package-integration.md` | `03_package_integration.md` |
| `04-retest.md` | `04_retest.md` |

**阶段 D（5 项）**
| 旧 | 新 |
|---|---|
| `01-mcp-spike-a2a.md` | `01_mcp_spike_a2a.md` |
| `02-report-coverage-mechanism.md` | `02_report_coverage_mechanism.md` |
| `03-mapping-snapshots.md` | `03_mapping_snapshots.md` |
| `04-mcp-target-schema.md` | `04_mcp_target_schema.md` |
| `05-agentic-scenario-demo.md` | `05_agentic_scenario_demo.md` |

**阶段 E（4 项）**
| 旧 | 新 |
|---|---|
| `01-path-b-runtime-core.md` | `01_path_b_runtime_core.md` |
| `02-mcp-harness-engine.md` | `02_mcp_harness_engine.md` |
| `03-ad-system-engine.md` | `03_ad_system_engine.md` |
| `04-v15-acceptance.md` | `04_v15_acceptance.md` |

**阶段 F（3 项）**
| 旧 | 新 |
|---|---|
| `F01-ci-jobs-closeout.md` | `F01_ci_jobs_closeout.md` |
| `F02-reporting-five-framework.md` | `F02_reporting_five_framework.md` |
| `F03-g1-g8-final.md` | `F03_g1_g8_final.md` |

### 2.8 `.gitkeep` 占位（6 项，随目录迁移）

| 旧 | 新 |
|---|---|
| `01-规格与编排/.gitkeep` | `01-specs-orchestration/.gitkeep` |
| `02-状态/.gitkeep` | `02-state/.gitkeep` |
| `02-状态/执行日志/.gitkeep` | `02-state/execution-log/.gitkeep` |
| `03-阶段/.gitkeep` | `03-stages/.gitkeep` |
| `04-专题/.gitkeep` | `04-topics/.gitkeep` |
| `04-专题/dev-workflow-对齐/.gitkeep` | `04-topics/dev-workflow-alignment/.gitkeep` |

**映射合计（以 git 文件级变更为准）**：62 个 rename + 1 个删除（`99-归档/.gitkeep`）= **63 项文件变更**。上表 2.1/2.3 中的目录级改名（`01`–`04` 顶层目录、`执行日志` 目录）经 2.8 的 `.gitkeep` rename 体现，不重复计数；`99-归档/`→`archive/` 为目录并入（阶段工单入 `archive/stages/`、4 快照留 `archive/` 根）。另有 9 处外部引用联动（§3）。

## 3. 外部引用联动（9 处）

| 文件 | 改动 |
|---|---|
| `scripts/lint_arch_refs.py` | L20 docstring 排除表说明 + L49 `PLANNING_EXCLUDE_DIRS={"archive","spike","04-topics"}` |
| `scripts/validate_skill.py`（dev-workflow 内） | L40 `LOGS` 路径 `执行日志`→`execution-log`；S-09 multi_need `99-归档/`→`archive/`、type_subdirs 元组、删除 `legacy_archived` 豁免、allowed_top 清理 |
| `glue/evidence.py` | 旧路径引用机械迁移 |
| `.github/workflows/ci.yml` | L115 grep 目标 → `.planning/new_session_startup_prompt.md`；L116/L119 文案 |
| `README.md` | L30–33 改 "English naming" 表述 |
| `docs/architecture/INDEX.md` | 活正文路径引用迁移（历史书名号引用保留，见 §4） |
| `docs/architecture/chapters/03` | 文档职责表 409/410/411/412 行文件名更新；执行落点 `03-阶段/`→`03-stages/` |
| `docs/architecture/dist/merged_full.md` | 由 `generate_arch_docs.py` 重生成（禁手改） |
| `.planning/skills/**` 与活文档 | SKILL.md L90/L94/L96、6 个流程技能族 SKILL.md、5 个规格文件、4 个专题文件、3 个根级活文档路径引用迁移 |

## 4. 特意保留不改（冻结历史）

以下位置保留旧路径/旧文档名，因其为**描述过去事实的历史记录**或**冻结溯源标记**，改动会篡改历史语义：

1. `docs/architecture/chapters/` 各章 `<!-- llm-opt-supplement:start | source: 最终LLM安全优化方案.md ... -->` 冻结溯源标记（16 处）；
2. `docs/architecture/INDEX.md:5/70` 书名号《最终定稿方案-唯一真实事实源.md》历史引用；`chapters/03:419` 与 `dist:718` 同构书名号 §0.4 引用；
3. `.planning/02-state/execution-log/execution_log.jsonl` — append-only 事件日志，内容零改动；
4. `.planning/archive/**` 正文（46 处命中）与 `spike/**` — 冻结历史；
5. `execution_status.md:87`、`new_session_startup_prompt.md:67`、`SKILL.md:116`、`01_design_doc.md:112`、`architecture_doc_rebuild_execution_prompt.md:4/110/184/186` — 历史决策/变更记录段落中的旧路径提法。

残留扫描（给定 token 集合、排除 archive/spike/execution_log.jsonl）共 75 处命中，**全部**归入上述 5 类，**0 处未分类**。

## 5. 验证结果

| 检查项 | 命令 | 结果 |
|---|---|---|
| 全量单元测试 | `.venvs/pyrit/Scripts/python.exe -m unittest discover -s tests -v` | **Ran 324 tests → OK**（637.6s）；`test_arch_refs_lint`、`test_mcp_target_schema` 全绿 |
| 治理技能自校验 | `.venvs/pyrit/Scripts/python.exe .planning/skills/dev-workflow/scripts/validate_skill.py` | **28/28 PASS，rc=0** |
| generated 区块漂移 | `python scripts/generate_index.py --write` + `git status --porcelain AGENTS.md` | **无 diff**（.planning 不在 Asset Index） |
| 残留旧 token 扫描 | 给定 rg 命令 + Python 分类 | **75 命中全归冻结历史类，0 未分类** |
| ASCII 文件名校验 | Python `os.walk` basename 检查 | **NON_ASCII_COUNT=0** |
| 文件计数 | `find .planning -type f \| wc -l` | 重构前 HEAD=122 → 删除 `.gitkeep` 后 121 → 本篇文档落地后 **122** |
| dist 重组装 | `python scripts/generate_arch_docs.py` | **OK**；`lint_arch_refs.py` **OK**（引用/版本/锚点/注册表/重组装/归档纪律全过） |

**备注**：任务书给出的文件计数基线"重构前 121"与 git HEAD 实测 122 差 1（HEAD 含 7 个 `.gitkeep`）；以实测为准，本篇记录文档落地后为 122。
