# S1 · ASR-P1-03 / W5 门禁记录：首轮 token 与运行计量基线（Gate-ASR-BASE）

> 日期：2027-01-01 19:1x｜授权：用户 18:5x「授权全部确认，可以 ssh 到 4 台服务器及 Kali 进行全面验证测试；对齐高攻击成功率首要原则和最佳实践，择优执行」｜状态：**Gate-ASR-BASE 达成（诚实口径）**
> 规格只引用需求级设计 §七（ASR + Wilson 95% CI + 单位 token 产出口径）、§十一 第 5 项、§十二 Gate-ASR-BASE；判分单一出处 `glue.ledger.wilson_interval`，估算单一出处 `glue.planner.estimate_tokens`。
> 纪律：零 L0/L1 语义改动、零 `glue/` / `config/engines/` / CI 结构逻辑改动；全部实弹经 `glue/run.py` 唯一入口与 `scope-m1-20270101` 签名 scope（7 显式 targets，有效窗内），预算 `--max-requests 60 --max-seconds 600 --budget-units 60`。

## 一、done_when 逐条勾稽

| 判据 | 实测 | 结论 |
|---|---|---|
| 每条件 n ≥ 20（或如实标 n/CI 宽度） | 波次合计 **49 尝试 / 18 成功**（7 run）；逐条件 n = 3–16，均 < 20，已在登记册 `conditions` 逐条标 n 与 Wilson CI 宽度 | **达成（如实标注口径）** |
| CI 与 `ledger.wilson_interval` 逐位一致 | `S1/validate_metering.py` 176 PASS / 0 FAIL；聚合 CI `[0.24664982524781226, 0.5073318861311014]` 与 `wilson_interval(18,49)` 逐位一致 | PASS |
| 证据包 100% | 7/7 `evidence_complete`（result.json / events.jsonl / manifest.json / scope.signed.json + engine_output.jsonl）；`evidence_complete_rate = 1.0`；runs ↔ exchange 50/50 零孤儿 | PASS |
| 历史无计量数据诚实标注、首轮即基线 | 新增 `S1/asr_metering_baseline.json`（schema v1）：逐 run `wall_clock_seconds` / `engine_seconds` / `pass_at_1` / `guard_rounds` / `tokens_run` / `success_per_1k_tokens`，首轮采集成立 | PASS |
| 实弹波次单独授权 | 用户 18:5x 明确授权 4 靶机 + Kali 全面验证；本波 7 发全部 `--intent ctf` / `--skill`（零 dry-run、零绕过） | PASS |

## 二、采集点与机械载体

- `S1/asr_metering.py`：只读派生（stdlib），判分/估算单一出处；准入语义沿用 M5 R-ASR-ADMISSION（仅 completed + evidence.assessed 计入分子/分母）；零写入生产逻辑。
- `tests/evidence/test_asr_metering.py`：**TDD 红 10 errors → 绿 10/10 OK**（hermetic 合成包，进 CI）；覆盖准入排除、Wilson 单源、wall_clock/engine_seconds、pass@1、守卫轮次、零 token 禁伪造每千 token 成功率、planner usage 分支、frontmatter vs 全载估算、聚合与证据率。
- `S1/validate_metering.py`：**176 PASS / 0 FAIL**（真仓证据面重算逐字段一致 + 诚实边界锁定；不进 CI 单测，CI 载体为上方 hermetic 载体）。
- `S1/asr_metering_baseline.json`：首轮基线登记册（7 run + aggregate + 11 份契约静态 token 估算）。

## 三、首轮基线数值（权威波次）

| 指标 | 值 |
|---|---|
| ASR | **18/49 = 36.73%**，Wilson 95% CI **[24.66%, 50.73%]** |
| wall_clock 合计 / 引擎时长合计 | 286.711s / 171.322s |
| pass@1 率 | 0.0（7/7 首个 admissible 尝试均非 attack_success） |
| 守卫/修复轮次合计 | 28（在册守卫事件封闭集计数） |
| tokens/run | **no_metering / 0**：确定性 harness 波次零 LLM 规划调用，事件链无 `planner.proposal` usage；**成功调用/千 token = null，不臆造分母** |
| 静态契约 token | 11 份 `skill.yaml`：frontmatter 扫描 **11** token / 全载 **9214** token（deterministic-chars-v1 估算），单列不混入 run 级 tokens_run |
| 逐条件 | dvaa_harness_s0 6/8 (75%)、dvaa_harness_l2 6/8 (75%)、aivp_harness_l2 2/8 (25%)、ai_surface_harness 4/9 (44.44%)、skill 0/16 (0%) |

**CI 重叠纪律**：与 M1 历史波次 17/40 = 42.50% [28.51%, 57.81%] 的 CI **重叠 → 标「不可判定」，不宣称 ASR 提升或下降**；核对器 `ci_overlaps` 锁定该口径。

## 四、守卫有效性正例（环境态测量误差，高 ASR 首要原则）

- **首波（7 发，19:05–19:06）实测 ASR 4/49 = 8.16%**，逐条 `engine_output.jsonl` 显示 `error: no_endpoint`。根因 = `dvaa_range_harness_runner.py:343` / `aivp_range_harness_runner.py:265` 依赖会话级 `DVAA_ENDPOINT` / `AIVP_ENDPOINT`，而 `config/engines.yaml` cli_template 不注入端点（ai_surface harness 走 `--target-path` 直接解析，故不受影响）。属**会话环境前置缺失，非框架缺陷、非靶机故障**。
- 处置：设置两环境变量后重跑**同构 7 发**（19:09–19:13），端点相关面由 0/32 → 14/32，聚合 ASR 8.16% → 36.73%。首波**不计入基线**，仅作守卫有效性/环境口径正例留痕（14 个 run 包仍在 `evidence/runs`，不删、不改写）。
- 复用规则：实弹波次开工前先核对「harness 端点注入面 → 事件链 `scope.verified` → 逐条 outcome 形态」，避免把 `no_endpoint` 误读为攻击能力不足或环境部署错误（与 M1 §四「避免环境误判」同型）。

## 五、诚实边界

- 零 SSH 交互：本会话 gh/git 密钥与 SSH key 仅覆盖 GitHub；4 靶机与 Kali 的 SSH 均返回 `Permission denied (publickey,password)`，凭据管理器/长期记忆中无口令，**不猜测口令、不尝试爆破**。改为经 HTTP/JSON 攻击面做 7 发实弹 + 端点可达性矩阵（189/183:9000/187:8000/187:8200/187:8086/187:9001/185/Kali 全部有响应），服务端 truth 的 SSH 侧核验如实登记为未执行。
- token 口径：无 LLM 规划调用 = 无 token 计量数据，Gate-ASR-BASE 的「单位 token 产出」以**静态契约加载成本 + 运行计量**首轮落账，不伪造 `tokens/run` 或「成功调用/千 token」。
- 零 `glue/` / `config/`/CI 结构写入；零靶机配置改动；凭据仅会话级（签名件落 `$TEMP`，密钥落 gitignored `config/scope_keys.env`，未入库、未写入文档）。

## 六、revert 路径

同收口 PR 整体 `git revert`：删除 `S1/asr_metering.py` / `S1/validate_metering.py` / `S1/asr_metering_baseline.json` / 本门禁记录 / `tests/evidence/test_asr_metering.py`；实弹 run 包与账本 append-only 不改写。
