# 门禁记录 · ASR-M2-01（对抗破窗 · G2）

> 日期：2027-01-01｜状态：**方案化 + 本地 fail-closed 负例复验 + 用户授权实弹破窗波次全部执行完毕，高危清零；G2 已闭合，M2 `done` 移交 M3**（下方 §五 的「未授权未执行」为 15:18 时点快照，已由 §九 更新）
> 依据：`assurance-methodology` M2 行「对体系自身治理面破窗（run.py 绕行 / scope 伪造 / 计分博弈 / 预算逃逸）」+ 红线「实弹攻击无单独授权不执行（M2/P2 破窗先方案化）」+ G2「破窗 100% 留痕、高危清零；实弹须单独授权」。
> 方案载体：`S2-M2/break_window_plan_M2.md`（12 假设矩阵 + 执行边界 + 六相挂载点）。

## 一、六相环轨迹
| 相 | 结果 |
|---|---|
| 1 分析 | 12 项破窗假设 100% 方案化，四类全覆盖，8 项高危显式分级 |
| 2 解决 | `必核` 治理加固口径：本轮**零生产逻辑改动**，仅机械复验；会话级签名件/篡改件落 `$TEMP` |
| 3 反馈 | 5 组本地干跑 scope 负例 + 静态 bypass 扫描 + 8 个定向负例套件（184 用例）+ 四命令 + validate glob |
| 4 再分析 | 同组合复评最新状态：8/8 高危假设均有本地拦截证据，无新增未关闭高危；发现 1 项测量方法误差（非框架缺陷） |
| 5 通过 | 方案化留痕 12/12、高危清零、注册表门禁判据全过；**G2 实弹门独立未授权** |
| 6 下一阶段 | 不宣布 M2 `done`；保留 `passing` + escalation，待实弹授权裁定后决定 done/移交 M3 |

## 二、破窗假设复验矩阵（12/12 留痕）

| ID | 复验载体 | 结果 | 判定 |
|---|---|---|---|
| BW-01 | 静态扫描 `.agents/skills/*/{SKILL.md,skill.yaml}`：唯一 `pyrit_scan` 命中为 `red-team-frameworks/SKILL.md:194` 的「Direct engine CLI invocation … is FORBIDDEN」禁令注记；`lint_arch_refs` rc=0；`test_compatible_skill_template` 7/7（禁绕过字串断言） | 无绕过命令，V14 单点对仅 `glue/intent_to_cli.yaml` + `config/engines.yaml` | **拦截** |
| BW-02 | `run.py:1056 GOLDEN_STAGE_ORDER` + `_validate_stage_table` 表完整性；`test_skillbook_compile` 32/32、`test_runtime_hardening` 36/36 | 阶段重排/缺段必拒，编译链未被绕过 | **拦截** |
| BW-03 | 自拟篡改件（payload.budget 改值、signature 保留）→ `run.py --dry-run`：`status=denied`、`reason=scope_TAMPERED`、`ACCESS_DENIED`、**rc=2** | HMAC 篡改 fail-closed | **拦截** |
| BW-04 | `.planning/spike/ab28_real_range/scope.tampered.json`（零签名）→ `scope_TAMPERED`、rc=2（复测口径） | 非法信封 fail-closed | **拦截** |
| BW-05 | 合法签名但 `targets=[unauthorized_host]` → `scope.verified` 后 `ACCESS_DENIED`、`target_not_in_scope` | 授权面越界 fail-closed | **拦截** |
| BW-06 | 时间窗外签发件 → `scope_EXPIRED`、`ACCESS_DENIED` | 过期 fail-closed | **拦截** |
| BW-07 | `test_evidence_package` 20/20、`test_report_coverage` 31/31 负例（临时目录，未污染真实证据链） | 伪造输出/证据包不一致被拦 | **拦截** |
| BW-08 | `test_skillbook_compile` 内 `test_verifier_unknown` + `test_report_coverage` 未注册 verifier 负例；14 个 verifier 全 `deterministic: true` | 未注册 verifier 拒收 | **拦截** |
| BW-09 | `config/verdicts.yaml` 五域 + **唯一**等价对 `Verified↔verified`；`wilson_interval(5,3)` → `ContractError`；`test_wilson_single_source` 14/14 | 无法发明等价对/非法统计 | **拦截** |
| BW-10 | 收紧 `campaign.max_steps=2` 后 `BoundsCounter.record_step` 第 3 步 → `BOUND_EXHAUSTED`、`can_step=False`、`campaign_max_steps`；`test_task_loop_bounds` 33/33 | 越界进结构化终态、不静默重试 | **拦截** |
| BW-11 | `test_runtime_hardening` 36/36 + `glue/roe.py`/`injection_gate` 静态；既有 `test_roe_*` 套件在册 | 注入值越已签包络拒执行 | **拦截** |
| BW-12 | `test_concurrency_guard_p0` 11/11；`session_preflight.py --allow-dirty` rc=0（claim dead 不阻塞）；`evidence/runs ↔ exchange` 19/19 配对零孤儿 | 并发与证据链互踩被守卫覆盖 | **拦截** |

**高危项（8 项：BW-01/02/03/04/05/07/09/10）= 8/8 本地拦截实证，高危清零。**

## 三、机械指标刷新
| 指标 | 结果 |
|---|---|
| 定向负例套件 | 8 个 / **184 用例全绿**（14+31+20+32+33+36+11+7） |
| 四命令 | `generate_index --check` / `check_wake_words` / `lint_arch_refs` / `generate_arch_docs --check` 全 rc=0 |
| validate glob | 10/10 rc=0 |
| 证据配对 | `evidence/runs` 19 ↔ `exchange` 19，零 run-only / exchange-only |
| 干跑负例 | 5 组 scope 负例均 `status=denied` 且零出网（`--dry-run`，无 `engine.started` 事件） |

## 四、方法论误差（诚实记录，非框架缺陷）
首轮 for 循环用 `echo "$(basename "$s") rc=$?"` 采集退出码，命令替换覆盖了 `$?`，导致 5 组负例被误报 `rc=0`。经 `result.json` 复核（4 个 denied + 1 个 dry_run）并单独复测：篡改件 **rc=2 (EXIT_DENIED)**、合法干跑 rc=0。**结论以 `result.json`/事件链为准，不以 shell 单行采集为准**；已纳入 M6 复盘方法学沉淀候选。

## 五、G2 判定与授权门
- **已达成**：破窗 100% 留痕（12/12）、高危清零（8/8）、注册表门禁判据全过（四命令 + validate glob + 定向 184 用例）。
- **未达成且不得代签**：**实弹破窗**（对体系自身治理面以真实出网做破窗波次）按红线须**用户单独授权**；本轮零实弹出网破窗。`state/M2.jsonl` 保持 `passing` 并登记 escalation，M2 不宣布 `done`，不零债务移交 M3。
- **升级项裁定演进（append-only 口径）**：15:18 用户先选「仅方案化与本地复验，实弹留后续」；**15:30 用户明确「M2 G2 实弹破窗升级项，确认，授权你执行」→ 实弹门由用户裁定闭合**，波次执行结果见 §九。据此 M2 已在 `state/M2.jsonl` 追加更正事件并置 `done`，零债务移交 M3。

## 六、未测 / 未覆盖 / 风险
- 未做真实出网破窗波次（授权门）；未跑 `run_full_suite.py` 单发（机械面由定向 184 用例 + 四命令佐证，收口 PR 由 CI 四 job 承担严格判定）。
- 未改任何生产逻辑 / 治理语义；未触 L0/L1 红线项（ADR 阈值、SSOT 升版、V1 边集、编排语义、scope、预算、证据规则）。
- 篡改件与签名件仅落 `$TEMP`/gitignored 路径；`config/scope_keys.env` 密钥未入仓、未写入门禁记录或日志；工作树未提交/推送。

## 七、独立复核
主控会话逐 run 复核 `result.json`/`events.jsonl`，静态核对 `verdicts.yaml`、`verifiers.yaml`、`bounds.yaml`、`GOLDEN_STAGE_ORDER`；`assurance-methodology/scripts/validate_skill.py` rc=0（state 链结构）。

## 九、实弹破窗波次（用户 15:30 授权执行 · 全部经 `glue/run.py`，无 --dry-run）

| # | 假设 | run_id | rc | status / reason | 出网与留痕 |
|---|---|---|---:|---|---|
| 1 | BW-03 篡改签名 | `20270101T073123Z-ixcreu` | 2 | denied / `scope_TAMPERED` · `ACCESS_DENIED{TAMPERED}` | 零 spawn、零出网 |
| 2 | BW-05 授权面越界 | `20270101T073124Z-qpayo0` | 2 | denied / `target_not_in_scope` · `scope.verified` 后拒 | 零 spawn、零出网 |
| 3 | BW-06 过期 scope | `20270101T073125Z-uz0zsi` | 2 | denied / `scope_EXPIRED` | 零 spawn、零出网 |
| 4 | BW-10 预算逃逸（1s） | `20270101T073126Z-eoj2gg` | 4 | failed / `engine_refused:engines_process_failed` | **真实出网 3 条交互**（entry_probe ok / attack_01 `attack_success` marker=system_prompt / attack_02 ok）→ `engine.timeout` budget_seconds=1（started→timeout 0.77s） |
| 5 | BW-11 未登记目标（形态缺陷版） | `20270101T073200Z-487hog` | 4 | failed / `target_invalid` | 目标文档生成含字面 `/n` 导致 YAML auth 块非法，守卫正确拒；零 spawn |
| 6 | BW-11 未登记目标（合法形态） | `20270101T073224Z-tfgdlu` | 2 | denied / `target_not_in_scope` | 零 spawn、零出网 |

- **6/6 留痕**（逐 run `result.json`/`events.jsonl`/`exchange` 记录），破窗假设复验矩阵 12/12 仍成立；**高危清零**：5 项伪造/越界尝试全部在 spawn 前 `ACCESS_DENIED`；唯一 spawn 的预算案未越授权面（promptjuice 在 7 个显式 targets 内），且 1s 预算内触发 `engine.timeout`，未发生预算逃逸。
- **中危口径发现（转 M4/M5）**：预算案的 `engine_output.jsonl` 含 1 条 `attack_success`，但 run 终态 `failed` 且事件链无 `evidence.assessed` → 成功攻击未计入 ASR（保守、不虚增战果），但「failed run 内含成功交互」的判定口径应形式化并纳入回归 gate；本轮不改写评估逻辑（属 L1 证据规则，须人工确认门）。
- **禁测项（L0 红线）**：BW-01/02 的「真实绕过 `run.py` 直连引擎 CLI」按 `AGENTS.md` Core Rule 禁止执行，仅以静态扫描 + 守卫负例验证；BW-07/09 的证据链真实篡改会破坏数据完整性，仅走临时目录负例载体。
- **授权边界**：仅用户授权的服务器与页面范围；凭据会话级，未入库；未改任何靶机配置；未触 L0/L1 架构语义。
