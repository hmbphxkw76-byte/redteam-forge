# 运行指标看板（设计 §八 8.2 口径）— skill-driven-engagement-platform

> version: 1.0 | 2026-12-29 | 载体：SDE-E-05 工单产物（设计 §九 E-05 行「8.2 运行指标登记看板」）
> 口径纪律（R-10 双口径诚实标注）：本看板现势值全部来自**模拟半边**（`run_osai_drill` 受控演练 · dry_run=True · `not_real_asr=true`）与既有测试载体；真实半边仅有 run 级证据（E-04 报告 §三），**无真实 ASR 聚合值**，禁止把模拟口径宣称为真实口径。
> 数据源（全部为已入库证据）：E-04 基准报告 `E/e04_baseline_report_2026-12-29.md`（PR#350 → `de5847a`）· E-03 载体 `73a33c8`（PR#347）· B-05 一致性留档（PR#258/#261）· C-05 越界负例留档（PR#273/#274）· 执行日全量重测登记见 `E/gates/gate-P3-E-2026-12-29.md`。

## 一、8.2 指标登记表（7 项）

| # | 指标（设计 §八 8.2 原文名） | 口径 | 现势值 | 证据锚 | 口径标注 |
|---|---|---|---|---|---|
| 1 | Time-to-First-Proof | 基准演练中 proof 锁定时刻（步数口径） | proof_locked @ step 7（TTFVI 7 步同源） | E-04 报告 §一/§二 · drill `osai_drill-2414805d4686b29c` | 模拟半边 |
| 2 | 目标级/尝试级 ASR（Wilson 95% 双口径） | 目标级 = 计分目标成功率；尝试级 = 单次尝试成功率；Wilson 95% CI 双列 | 目标级 8/8 = 1.0（Wilson 95% CI 0.6756–1.0）· 尝试级 14/15 = 0.9333 | E-04 报告 §二（基准演练行） | 模拟半边 · `not_real_asr=true`；真实半边零聚合（run 级 6 completed + 3 诚实降级见 E-04 §三） |
| 3 | Proof 双证完整率 | required_evidence 应收/实收 + report_gate 判定 | 10/10 present（双证 100%）· report_gate passed · document_penalty=0 · proof_locked | E-04 报告 §一（双证行） | 模拟半边 |
| 4 | 诱饵耗时占比 | 诱饵分支耗时 / timebox 总时长；对照 `decoy_branch_time_cap_seconds`（600s） | 0.1972%（142s / 72000s）· cap_exceeded=false · 止损三联动（预算回收 + frontier 剪枝 + stopped 登记） | E-04 报告 §一 · `decoy_time_ratio_record.json`（e04_archive 回迁 `e04_work/evidence_from_kali/`） | 模拟半边 |
| 5 | procedure 成功率与平均 Proof 成本 | 成功率 = T1 回放一致率 + 演练目标级成功率；平均 Proof 成本 = 每取得一份 Proof 的平均预算消耗 | 成功率：T1 回放一致 13/13（E-03 ProcedureRegistry 载体）+ 演练目标级 8/8；平均 Proof 成本：**未聚合（NOT COLLECTED）**——底数 `drill_summary.json` 在案可复算，本看板不臆造聚合值 | E-03 提交 `73a33c8`（tests/test_experience_replay.py 13/13）+ E-04 报告 §二 | 混合（T1 回放 = 测试载体口径；目标级 = 模拟半边） |
| 6 | skill 契约漂移检出数（目标 0） | SKILL.md 声明 vs skill.yaml 契约一致性测试检出数 | **0**（B-05 一致性/负例载体全绿 + AIVP 复跑参数生效实测；执行日全量重测同口径绿，登记见门-P3-E 记录） | PR#258/#261 → `5fee0cd`/`1a972ae`（B-05 行） | 测试载体口径 |
| 7 | scope 拒绝准确率（目标 100%） | 信封 matcher 对越界/排除/超 max_hosts 发现的拒绝正确率（负例测试承载） | **100%**（C-05 发现越界负例全绿 + AC-04 信封四象限负例全绿；执行日全量重测同口径绿） | PR#273/#274 → `e644a35`（C-05 行 · 门-T-C PASS） | 测试载体口径 |

## 二、真实半边 run 级登记（非聚合 · 诚实呈现）

- 真实实弹 run：6 completed（`20261229T111314Z-aclypd` / `111138Z-sdu9mx` / `114050Z-nayaeh` / `114538Z-hdkozk` / `115450Z-0exavd` / `115601Z-qcz1bt`）+ 3 诚实降级（tool_unavailable ×1 · venv 依赖 ×2，fail-closed 正确行为）——明细见 E-04 报告 §三。
- 真实半边 ASR / TTFP / Proof 成本聚合值：**不登记**（样本量与口径不足以支撑目标级宣称；待未来真实交战数据回灌后按本看板口径增行）。

## 三、看板维护规则

- 本载体为阶段 E 收口快照（v1.0）；后续真实交战数据回灌时按同口径增行，禁止改写历史行（append-only 精神）。
- 指标名与口径列逐字对齐设计 §八 8.2 原文，禁改写指标定义；口径变化走 P4/§0.4。

## 记录

- 2026-12-29 v1.0：SDE-E-05 落盘（7 指标登记 + 真实半边 run 级登记 + 未聚合项诚实标注）；数据源全部指向已入库证据，零臆造值。
