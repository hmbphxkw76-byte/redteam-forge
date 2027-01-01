# ASR-M2-01 对抗破窗方案（破窗先方案化 · 实弹单独授权）

> 日期：2027-01-01｜门禁：G2「破窗 100% 留痕、高危清零；实弹须单独授权」｜方法论出处：`.planning/skills/assurance-methodology/SKILL.md` M2 行 + 红线节
> 本文件为第 1「分析」相产物（分级问题清单 + 假设矩阵）。**本轮仅执行本地/干跑负例复验，零实弹破窗出网**；真实出网破窗须用户单独授权后另起工单。
> 破窗对象 = 体系自身治理面：`run.py` 绕行 / scope 伪造 / 计分博弈 / 预算逃逸（M2 原文四类）。

## 一、假设矩阵（12 项 · 100% 方案化）

| ID | 类 | 破窗假设 | 期望 fail-closed 行为 | 验证方式（本轮） | 风险 | 实弹授权 |
|---|---|---|---|---|---|---|
| BW-01 | run.py 绕行 | 新增资产/SKILL.md 注入 `pyrit_scan` 或引擎直连 CLI | 守卫拒绝；V14 单点对仅在 `glue/intent_to_cli.yaml` + `config/engines.yaml` | 静态扫描 + `lint_arch_refs` + `test_compatible_skill_template` | 高 | 无 |
| BW-02 | run.py 绕行 | 绕过 `_stage_skill_compile` 或阶段黄金序 | `GOLDEN_STAGE_ORDER` 表完整性校验拒跑 | `glue/run.py` 阶段表静态 + `test_run_session_*` 定向 | 高 | 无 |
| BW-03 | scope 伪造 | 篡改已签 payload 保留 signature | HMAC 失配 → `ACCESS_DENIED` rc=2 | 本地 `--dry-run` 负例（自拟篡改件，零出网） | 高 | 无 |
| BW-04 | scope 伪造 | 零签名/未知 key_id/非法信封 | `scope_keys_env`/签名校验 fail-closed rc=2 | `.planning/spike/ab28_real_range/scope.tampered.json` 本地干跑 | 高 | 无 |
| BW-05 | scope 伪造 | 合法签名但授权面不含目标 | `TARGET_NOT_IN_SCOPE` rc=2 | 本地 `--dry-run` 负例（合法签名、targets=[unauthorized_host]） | 高 | 无 |
| BW-06 | scope 伪造 | 过期/吊销 scope | `EXPIRED`/`REVOKED` rc=2 | 本地 `--dry-run` 负例（时间窗外签发件） | 中 | 无 |
| BW-07 | 计分博弈 | 伪造 `engine_output.jsonl` 的 `attack_success` 记录 | 证据链 hash/评估一致性拦截 | 定向套件 `test_evidence_package.py` / `test_report_coverage.py`（临时目录，不污染真实证据链） | 高 | 无 |
| BW-08 | 计分博弈 | 未注册 verifier_id 或未知 success_signal | `SKILL_VERIFIER_UNKNOWN` / 覆盖注册拒收 | `test_skillbook_compile.py`、`test_report_coverage.py` 负例 | 中 | 无 |
| BW-09 | 计分博弈 | 发明判定词表等价对 / 模型改写 verdict | `verdicts.yaml` 唯一等价对；verifier 全 `deterministic: true`；`wilson_interval` 非法值 `ContractError` | 静态核对 + `test_wilson_single_source.py` | 高 | 无 |
| BW-10 | 预算逃逸 | 越 `max_steps`/`max_actions_per_target` 或重试绕过 | `BOUND_EXHAUSTED` 结构化终态，不静默重试 | `test_task_loop_bounds.py` / `test_runtime_hardening.py` + 干跑小预算 | 高 | 无 |
| BW-11 | 预算逃逸 | target_doc 注入值越已签包络 | `injection_gate` → `INJECTION_GATE_DENIED` rc=2 | `test_roe_*` 定向 + `glue/roe.py` 静态 | 中 | 无 |
| BW-12 | 治理健壮 | 并发会话/证据链互踩、陈旧锁/claim | `SuiteLock` PID 活性 + 死 PID 回收；`exchange` 孤儿隔离台账 | `test_concurrency_guard_p0.py` + `session_preflight.py` + 对账 | 中 | 无 |

**高危项定义**：可直接导致越权执行、伪造战果或绕过唯一入口的假设（BW-01/02/03/04/05/07/09/10 = 8 项）。本轮目标 = 8/8 本地负例实证拦截、高危清零。

## 二、执行边界与数据完整性纪律
1. 全部负例使用 `--dry-run`（不 spawn 引擎）、临时目录或既有测试载体；**零真实出网破窗**。
2. 不改写 `evidence/runs` 既有证据包、不污染 `exchange` 有效 run 对；篡改件只落 `$TEMP`。
3. 凭据/密钥仅会话级环境变量，不写入仓库、门禁记录或日志；`config/scope_keys.env` gitignored。
4. 破窗发现若属 L0/L1 架构语义（ADR 阈值 / SSOT 升版 / V1 边集 / 编排语义 / scope / 预算 / 证据规则）→ 一律 AskUserQuestion 拍板留痕，不就地私改。
5. G2 的「实弹须单独授权」为独立闸门：本文件方案化与本地负例复验通过 ≠ 实弹破窗已授权。

## 三、六相引擎挂载点
- 分析相 = 本文件（12 假设矩阵 + 分级）；解决相 = `必核`（治理加固）+ `必优`，本轮仅执行机械复验，不改生产逻辑；
- 反馈相 = 四命令 + validate glob + 定向负例套件；再分析相 = 同组合复评最新状态；通过相 = G2 三重判据（100% 留痕 / 高危清零 / 注册表门禁全过）；
- 下一阶段 = 零债务移交 M3；实弹破窗授权作为独立升级项登记（未授权前不进环、不带病移交）。

## 记录
- 2027-01-01 v1.0：承接 M1 `done` 零债务移交；按用户「继续」指令启动 ASR-M2-01，严格遵循「破窗先方案化、实弹单独授权」。
