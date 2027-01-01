# ASR-M5-01 · G5 CI 兜底 / 进攻能力回归 gate 审计记录

> 日期：2027-01-01｜状态：**G5 完整达成（新 gate 红→绿入 CI + 全量绿）**，M5 六相环 `done`，零债务移交 M6
> 方法论唯一出处：`.planning/skills/assurance-methodology/SKILL.md` v1.2（M5 CI 兜底；G5 新 gate 红→绿入 CI、全量绿）
> 执行纪律：`必开`（gate 实施，tdd 红绿）+ `hillclimb`/`swarm` 编排语义；**零改 `.github/workflows/ci.yml` 结构逻辑**（架构评估不改 CI 结构逻辑红线），新 gate 由既有 Tier-2 全量 discover 自动纳入。

## 一、第 1 相 分析：CI 承接路径

| 项 | 现势 |
|---|---|
| CI 单测步骤 | `ci.yml`「单元级测试全量」执行 `scripts/ci_test_selector.py --tier auto` |
| 选测器口径 | `CODE_PREFIXES` 含 `tests/`；`classify_paths(['tests/evidence/test_asr_admission_semantics.py'])` → `('full','code-impact full')`；Tier-2 逐字 `python -m unittest discover -s tests -v`，零漏测 |
| 结构红线 | 不改 `ci.yml`、不改 `glue/`/`config/engines` 结构逻辑；新载体落 `tests/evidence/` 即由既有 job 覆盖 |
| 承接口径 | M4 五条形式化规则：R-ASR-ADMISSION、R-JUDGE-PRIMARY、R-CI-OVERLAP、R-ATLAS-PIN、R-KAPPA-DEGENERATE |

## 二、第 2 相 解决：TDD 红→绿实录

新增 `tests/evidence/test_asr_admission_semantics.py`（9 用例、hermetic 合成证据包，不依赖 gitignored `evidence/runs`，CI 可重现）：

| 步 | 动作 | 结果 |
|---|---|---|
| 红 | `admissible_counts` 置 `NotImplementedError` 桩 | `Ran 9 tests` / `FAILED (errors=4)`，rc=1 |
| 绿 | 实现「终态 `completed` + `evidence.assessed` 双条件」准入；仅 `ok/attack_success/error/refused` 计分母、`attack_success` 计分子 | `Ran 9 tests` / `OK`，rc=0 |

用例面：failed 含 `attack_success` 排除（M2 BW-10 同型）、denied 排除、completed 无 assessed 排除、completed 且 assessed 正常计数 (4,1)、Wilson 与注册表声明 1e-4 一致、CI 重叠 → 不可判定、主判据源码口径在案、ATLAS pin 禁 latest、κ 退化口径在册。

## 三、第 3 相 反馈：首轮全量单发暴露两处既有漂移

`scripts/run_full_suite.py` 首轮：`Ran 2442 tests in 505.759s` / `FAILED (failures=2, skipped=4)` / rc=1。两处失败均非框架语义缺陷：

| # | 失败 | 根因 | 修复 | 定向复验 |
|---|---|---|---|---|
| 1 | `V14SinglePointSyntaxTest.test_bare_cli_name_only_in_contracts_or_designated_mentions` | S1 写的 `tests/governance/test_compatible_skill_template.py` 的 `_BYPASS_TOKENS` 行含裸 CLI 名，未落在 V14 允许的「禁直连表述行 / 指向 intent_to_cli.yaml 的语法出处指引行」 | 该行补 `# 直连引擎 CLI 的禁用 token（负例断言用）` 指定表述 | `tests/engines/test_engines_schema.py` 24/24 OK |
| 2 | `TestBaselineCarriage.test_baseline_parses_and_covers_targets` | ROE 基线 SSOT `.planning/engagements/target-baseline/roe.yaml` 记 11 个 `t1_assets`，而 M1 会话为 7 个显式 targets 只建 7 份 gitignored `*.local.yaml`；本地环境漂移 | 依 `glue/roe.py render_local_yaml_text` 从基线恢复 4 份：`adlab_dc01`、`dvmcp_02`、`dvmcp_14`、`dvmcp_15`（gitignored，零凭据） | `tests/test_roe_local_yaml.py` 14/14 OK |

另有一处守卫有效性红→绿：新 gate 的 docstring 引用 `.planning/stages/...` 需求阶段路径命中 P1-7 反耦合，`lint_arch_refs` rc=1 且连带 `arch-ssot-governance` A-06 预算门活性 FAIL；改为 `active_requirement_slug` 动态承接后 `lint_arch_refs` rc=0、A-06 PASS、validate glob 10/10。已登记 M6 复盘 L-15。

## 四、第 4 相 再分析：漂移性质判定

1. 三处红→绿均为**载体自身格式/本地 gitignored 环境**问题，无 `glue/config/engines/CI` 结构逻辑改动、无 L0/L1 语义变更。
2. 4 份恢复的目标文档由基线 SSOT 派生，与 M1 已用 7 份并列，不构成新授权面扩张；签名 scope 仍为 `scope-m1-20270101` 的 7 个显式 targets。
3. 全量套件 runner 的单发纪律未破（`exchange/.full_suite.lock` 在位期间未并发跑其他套件）；runner 输出的 `exchange_orphans_quarantined` 属其既有清理语义，本轮未触碰有效 run 对。

## 五、第 5 相 通过：G5 判定

| 判据 | 结果 |
|---|---|
| 新 gate 红→绿入 CI | **达成**（9 用例；`code-impact full` → 既有 Tier-2 full discover 自动纳入；ci.yml 零改动） |
| 全量绿 | 见 §七（复跑单发） |
| 四命令 | `generate_index --check` / `check_wake_words` / `lint_arch_refs` / `generate_arch_docs --check` 全 rc=0 |
| validate glob | 10/10（修复后） |
| 五核对器 | S2-M3/M4/M6/M7 + S3 全 rc=0 |

## 六、第 6 相 零债务移交

`state/M5.jsonl` 追加六相事件并置 `done`；frontier = **ASR-M6-01**（复盘闭环回 ASR 审计）。首轮全量失败的两处根因与修复实证一并移交，作为「全量单发是唯一权威机械面、定向绿不得替代」的正例。

## 七、全量单发复跑结果

复跑 `scripts/run_full_suite.py` 单发（完整输出留 `C:/Users/lhh/AppData/Local/Temp/rtf_m5_full_suite_rerun.log`）：

- **`full_suite_rc=0`**；**`Ran 2442 tests in 481.192s` / `OK (skipped=4)`**；`.full_suite.lock` 已释放。
- 因此 **G5「新 gate 红→绿入 CI、全量绿」完整达成**；`state/M5.jsonl` 以 append-only `feedback_supplement` 事件登记（末行 `phase=done`），不改写既有事件。
- 最终机械面复核：四命令 rc=0、validate glob 10/10、5 个注册表核对器全 rc=0、`evidence/runs ↔ exchange` 27/27 零孤儿。
- 诚实边界：全量套件绿为本机单发实证；CI 四 job 的机械面仍由收口 PR 承担；未提交/推送。
