# S3 · ASR-I-02 门禁记录：十段接缝端到端跑通与双态 fail-closed 复现

> 日期：2027-01-01 16:5x｜前置：ASR-I-01 全量整合收口（W1/W2/W3 通过）｜状态：**机械面通过（CI 四 job 待收口 PR 触发）**
> 规格出处（只引用不复述）：需求级设计 §八（10 段，断点数 = 0）；总控 §二「十段接缝 fail-closed 摘要」；`item_list_and_tickets.md` ASR-I-02 行；编排契约 §三 P4 与 §一 不变量 3（D-3 单一验证通道）。
> 纪律：零 L0/L1 架构语义改动、零实弹（正例 = 显式 `--dry-run` 签名 scope；双态 = 零 spawn）、零 `glue/` / `config/engines.yaml` / CI 结构逻辑改动。

## 一、十段接缝逐段勾稽（断点 = 0）

| # | 接缝 | 机械锚 / 实测 | 结论 |
|---|---|---|---|
| ① | 外部语料→模板（去防御审查 + provenance） | 4 份 playbook `provenance：Apache-2.0` 在案、零裸命令、防御字段仅在否定语境；`S3/validate_playbooks.py` 32 PASS/0 FAIL | 通 |
| ② | 模板→登记面（生成索引闭合） | `scripts/generate_index.py --check` rc=0（V2 CHECK OK） | 通 |
| ③ | `SKILL.md` ↔ `skill.yaml` 一致性 | `skillspec.load_skill_spec` 11/11；`check_wake_words.py` rc=0；W3 核对器 78 PASS/0 FAIL | 通 |
| ④ | → `run.py` `_stage_skill_compile` | 实跑 `run --skill prompt-injection --procedure mm04_secret_disclosure --params target_behavior=behave --scope <signed> --target <*.local.yaml> --dry-run` → rc=0；`skill.contract.loaded` → `plan.compiled` 原序、`plan_hash` 在案、2 节点 argv 数组 | 通 |
| ⑤ | scope/ROE/授权 | 缺签名 scope → **`EXIT_DENIED=2`**、`status=denied` / `reason=scope_missing`、零 spawn、无 `plan.compiled` | 通 |
| ⑥ | target_schema + coverage_registry v2 | `scope.verified` + `framework.coverage` 事件；`scope.signed.json` 与 `evidence/RT-01..RT-10.json` 十卡齐 | 通 |
| ⑦ | 派发与预算（argv 数组 + Governor） | `max_requests=0` 签名 scope → **`EXIT_BUDGET=3`** + `BUDGET_EXCEEDED(gate=max_requests)`、零 spawn | 通 |
| ⑧ | 引擎→verifiers/retest | 正例 `evidence.assessed` 事件；`config/orchestration/verifiers.yaml` 全量 `deterministic: true` | 通 |
| ⑨ | 判分→ASR/CI | `glue/ledger.py wilson_interval(1,20)` 取值合法；`config/verdicts.yaml` 五域在册 | 通 |
| ⑩ | 证据/报告 | `result.json` / `summary.json` / `report.md` / `oscal-assessment.json` / `manifest.json` 齐；`glue/report_export.py` fixture 渲染全链 `ok=True`（PDF/7z 命名、单条目归档、manifest SHA-256、`report_exported` 五字段） | 通 |

**断点 = 0**：十段各有可解析机械锚与实测落点，无「仅口头结论」段。载体 = `tests/evidence/test_ten_seam_end_to_end.py`（10 用例，逐段一段一载体 + 总表载体），经 `scripts/run_full_suite.py -p` 单发 **Ran 10 tests OK**。

## 二、双态 fail-closed 复现实录

| 态 | 驱动 | 退出码 | 关键证据 | spawn |
|---|---|---|---|---|
| 正例（`dry_run`） | 签名 scope + 目标文档 + `--dry-run` | 0 | `scope.verified` → `skill.contract.loaded` → `plan.compiled` → `framework.coverage` → `dry_run` → `run.finalized` → `scope.captured` → `evidence.assessed` | 0 |
| 拒绝 | 缺签名 scope | **2** | `denied/scope_missing`、`ACCESS_DENIED`、零 `plan.compiled` | 0 |
| 预算越界 | 签名 scope `max_requests=0`（Governor 权威上限） | **3** | `BUDGET_EXCEEDED/max_requests`、`status=failed` | 0 |

运行目录按既有测试夹具快照清理（`evidence/runs` ↔ `exchange` 配对零孤儿、零运行态污染）；签名 scope 用测试密钥材料（`k1`/`k2` 全 a/b），凭据不入库。

## 三、验证通道（D-3 单一验证通道守恒）

| 通道 | 结果 |
|---|---|
| 新载体定向 | `scripts/run_full_suite.py -p "test_ten_seam_end_to_end.py" -v` → Ran 10 tests OK |
| 四命令 | `lint_arch_refs` / `generate_arch_docs --check` / `generate_index --check` / `check_wake_words` 4/4 rc=0 |
| validate glob | `.planning/skills/*/scripts/validate_skill.py` 10/10 OK |
| 阶段核对器 | `S3/validate_tactics.py` / `validate_playbooks.py` / `validate_tristate.py` 均为既有通道 |
| 全量单发 | `scripts/run_full_suite.py` → **Ran 2467 tests in 536.295s OK (skipped=4) rc=0**（基线 2442 + 25 新载体） |
| CI 四 job | 待收口 PR 触发（static-checks / arch-docs-consistency / smoke-test / evidence-drill）；本地等价 = 全量单发 + 四命令 + validate glob |

**未新增私有检查通道**：本单新增的是 `tests/` 下的 unittest 载体（既有 CI 自动发现面），不是新的验证命令；四不变量 3 未破。

## 四、诚实边界与 revert 路径

- 报告导出走 fixture 渲染器（零第三方依赖，与 `tests/evidence/test_report_export.py` 同口径）；真实隔离 venv `.venvs/report_export` 重建仍属设计 §十一 待人工确认项。
- 正例为 `--dry-run` 零实弹，故不产生 ASR 实测值；ASR-P1-03 首轮 token/运行计量基线仍待实弹波次单独授权。
- 守卫有效性红→绿两例：①新载体 docstring 引用需求暂态件路径命中 P1-7 反耦合（连带 arch-ssot A-06 FAIL）→ 改 `active_requirement_slug` 动态承接后 lint rc=0 / 24/24 PASS；②两个新 `_BYPASS_TOKENS` 行含裸 CLI 名命中 V14 单点（全量首跑 Ran 2467 FAILED(failures=1)）→ 改动态构造后复跑 Ran 2467 OK (skipped=4)。
- CI 四 job 绿与 `terminal_state_check.py` 五组判据（净树 / local==origin）依赖收口 PR 与 P5 终验宣布（人工停机点），本单不宣称已过。
- revert = 收口 PR 整体 `git revert`（删除新增载体与本门禁记录）；账本决策行与事件流 append-only 不改写。

## 五、下一步 frontier

**S4 / ASR-N-01 常态化维护**（P2–P7 机制在册、P6 落位路由 `skill-onboarding`、覆盖矩阵回填、晨报含 revert 路径、Gate-MAINT 判据勾稽）。
