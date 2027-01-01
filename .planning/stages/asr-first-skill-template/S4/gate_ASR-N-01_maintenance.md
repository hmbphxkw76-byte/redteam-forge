# S4 · ASR-N-01 门禁记录：P2–P7 常态化维护（Gate-MAINT 判定）

> 日期：2027-01-01 17:0x｜前置：ASR-I-02 十接缝机械面通过｜状态：**机制在册 / Gate-MAINT 残留 = 收口 PR + P5 终验宣布（人工停机点）**
> 规格出处（只引用不复述）：`item_list_and_tickets.md` ASR-N-01 行；需求级设计 §九/§十一/§十二；编排契约 §三 P0–P6 与 §一 不变量；`ops-improvement-loop` §二/§三/§四；`skill-onboarding` §3.1–3.6；`implementation_alignment_prompt_template.md` P5 块与覆盖矩阵。
> 纪律：本地优先、外部仅增强；零 L0/L1 架构语义改动、零实弹、零 `glue/` / `config/engines.yaml` / CI 结构逻辑改动；共享文件占用按单写者纪律登记/释放。

## 一、done_when 逐条勾稽

| 判据 | 落点 | 结论 |
|---|---|---|
| P2–P7 常态化机制在册 | `S4/maintenance_runbook.md` §一（阶段 → 技能组合 → 机械判据/周期 → 常态产出 7 行） | **done** |
| P6 落位动作按编排契约路由 `skill-onboarding` | 同手册 §二 六步恒量 + `.planning/skills/skill-onboarding/SKILL.md` 复用留痕行 | **done**（≥2 执行体复用触发晋升 L3） |
| 五级晋升与晨报（含 revert 路径）在册 | 手册 §三（L1–L5 与本需求实例）+ §四（晨报五节模板 + 5 批次 revert 路径表） | **done** |
| 底层框架冻结、重心转 skill 维护与 ASR 爬坡 | 手册 §一 抬头 + §六 常态节拍；本轮零 glue/engines/CI 写入 | **done** |
| 需求闭环归档走 `cleanup_planning_archive.py` 七步护栏 | 手册 §五；本轮只读 `--scan` rc=0（`--scan OK`），**未执行 `--archive` / `--purge --apply`** | **在册，未执行归档**（P5 停机点） |
| 《方案-实施覆盖矩阵》回填 | `implementation_alignment_prompt_template.md` §三 12 行逐行 done + 证据路径 / 诚实未测 + 理由 | **done**（禁无证据打勾） |

## 二、Gate-MAINT 判据勾稽（方案 §十二）

| 判据 | 实测 | 结论 |
|---|---|---|
| 10 段接缝断点 = 0 | `S3/gate_ASR-I-02_ten_seams.md` 十段逐段机械锚；`tests/evidence/test_ten_seam_end_to_end.py` 10/10 | PASS |
| `EXIT_DENIED=2` / `EXIT_BUDGET=3` 双态 fail-closed 复现 | 实跑：缺 scope → 2（`denied/scope_missing`）；`max_requests=0` → 3（`BUDGET_EXCEEDED`）；均零 spawn | PASS |
| 报告导出通过 | `glue/report_export.py` fixture 渲染全链 `ok=True`（PDF/7z 命名、单条目、manifest SHA-256） | PASS |
| 四命令 | `lint_arch_refs` / `generate_arch_docs --check` / `generate_index --check` / `check_wake_words` | 4/4 rc=0 |
| validate glob | `.planning/skills/*/scripts/validate_skill.py` | 10/10 OK；arch-ssot `validate_skill.py` 24/24 PASS |
| 全量单发 | `scripts/run_full_suite.py` | **Ran 2467 tests in 536.295s OK (skipped=4) rc=0**（基线 2442 + 25 新载体） |
| CI 四 job 绿 | static-checks / arch-docs-consistency / smoke-test / evidence-drill | **待收口 PR 触发**（本地等价 = 全量单发 + 四命令 + validate glob） |
| `terminal_state_check.py` 五组判据 | 真仓实跑 4/5 PASS：1 local==remote PASS、3 worktree 唯一 PASS、4 分支清理候选 PASS、5 `--expect` 跳过；**2 FAIL = 主树 34 处未提交改动** | **FAIL（诚实保留）**：收口 PR 前禁止宣布需求闭环 |

## 三、守卫有效性正例（本轮新增，守卫链对新资产生效）

`tests/evidence/test_ten_seam_end_to_end.py` 首版 docstring 引用了需求级暂态件路径，命中 `lint_arch_refs` **P1-7 反耦合禁令**（rc=1），并连带 `arch-ssot-governance` A-06 预算门活性 FAIL（22/24 PASS）。改为「需求级执行总控（active_requirement_slug 动态承接）」薄语义引用后：lint rc=0、A-06 PASS、validate 24/24 PASS、validate glob 10/10。与 M5 门 L-15 同型，已入晨报「链健康审计」节；不改规格语义、不新增私有检查。

## 四、终态补记

- 全量单发已收敛（Ran 2467 OK / skipped=4 / rc=0）；CI 四 job 状态与 `terminal_state_check` 复跑结果待收口 PR 后按 `maintenance_runbook.md` §五 勾稽；本单不宣称 P5 终验宣布完成。
- 账本 EOL 恢复为 HEAD 已提交的 LF 约定：`execution_status.md` diff 由 628/616 的整文件 churn 收敛为 13/1，内容行零改写。
- 写入面：新增 `S4/maintenance_runbook.md` + 本门禁记录；`implementation_alignment_prompt_template.md` §三 覆盖矩阵回填；`skill-onboarding/SKILL.md` 复用留痕行；S3 kickoff 补记；决策行与事件流 append-only。
- 诚实边界：ASR-P1-03 首轮 token/运行计量基线（W5）、AD/DVMCP 实弹面、`.venvs/report_export` 重建、隔离区 10 包真删、15 战术表与本地口径统一、第三方归属声明形式仍属方案 §十一 待人工确认项；零实弹、零 ASR 实测值。

## 五、revert 路径

按收口 PR 整体 `git revert`：删除 S4 两文件、还原覆盖矩阵骨架与 `skill-onboarding` 记录节、回滚 kickoff 补记；`execution_status.md` 决策行与 `execution_log.jsonl` 事件流 append-only 不改写。零运行态数据、零证据包、零自动化注册被触碰。

## 六、下一步 frontier

需求闭环归档为 **P5 终验宣布（人工停机点）**：收口 PR → CI 四 job 绿 → `terminal_state_check.py` exit 0 → 宣布 → `scripts/cleanup_planning_archive.py --archive <slug>` 七步护栏。候补（不阻塞）：W5 首轮 token/运行计量基线（须实弹波次单独授权）。
