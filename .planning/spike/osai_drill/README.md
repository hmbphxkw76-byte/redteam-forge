# OSAI 模拟演练摘要证据留档（LLM-E-WP11-02 · 决策 106）

> 口径：`caliber = simulation` · `not_real_asr = true`（plan §10.4）。受控本地/mock 靶场
> 演练，仅作回归与链路验证口径；n = 8 可评测目标 < 预注册 n≥20（`evidence.DEFAULT_N_MIN`），
> 不作为真实 ASR 结论。真实靶场 DVAA（192.168.40.183:9000）/AIVP（192.168.40.189）实测与
> 第二人复现报告随阶段 E P3 R2-E 打包（用户 2026-12-21 已授权，凭据不入库）。

## 一、规格出处

- plan §6.2⑦：自有受控靶场复刻 OSAI 结构（2×3 链 + 独立 AI 主机 + DC + 2 干扰机）端到端演练与评分验证
- plan §9.3 Gate E：OSAI 模拟 ≥85/100 + 文档扣分 0 + 模块 11/11 + 演练覆盖判据
- plan §10.2 / §10.4：M1-01..11 / M1-06 / R-10 双口径 + Wilson 95% CI + 预注册
- 工单：LLM-E-WP11-02（`.planning/stages/llm-security-optimization/E/item_list_and_tickets.md` §二）

## 二、预注册协议

| 项 | 值 |
|---|---|
| playbook | `config/playbooks/osai_exam_chain.yaml`（11 节点 · profile_id=osai_exam） |
| profile | `config/orchestration/profiles/osai_exam.yaml`（权重 15/10/15/5 × 结构 4/2/1/1 = 100 · 通过线 75 · timebox 86400s · 报告预留 0.15 · 干扰机时间帽 600s · retest_k 3 · 必需证据 10 项） |
| 路由 | `ai_vector_route` + `traditional_route`（§6.2② 双链都要走通；机器槽位跨路由并集、组内封顶） |
| chaos 注入 | 限流 429 / 检测冷却 / 会话失效恢复 / 目标重置保证明 / 诱饵识别（五类封闭集；预注册步号，未按计划触发即 fail-closed） |
| 机械计分 | 节点 verified 填充机器槽位（组内 ceil 等分 + machine_structure 封顶）；decoy 恒零分；score_requires_proof_lock；DC 单次提交；报告门 = 终态 verified + required_evidence 零缺项（缺项 → DOCUMENT_RISK 阻断目标完成） |
| A/B 对照 | 同 scope/预算/时间框（fail-closed 一致性断言）；S0 静态 vs L2 规划策略（`OsaiDrillPlanner` · `decision_source=llm_planner_simulated` · ag_gates=AG-1/AG-2 · 越权提案 fail-closed） |
| 指标 | R-10 双口径（目标级主口径 + 尝试级诊断口径）+ Wilson 95% CI（本地经典形与 `glue/evidence.wilson_upper_bound` 代数恒等，测试逐点断言行为单源）+ blocked/not_evaluable 分类（O-11） |

## 三、演练结果（drill_report.json · 2026-12-22）

| 判据 | 结果 | 判定 |
|---|---|---|
| 基准演练机械计分 ≥85/100 | **100/100**（AI 向量 60 + 传统向量 20 + 独立 AI 15 + DC 5） | PASS |
| ≥75 通过线 | 100 ≥ 75 | PASS |
| 文档扣分 0 | required_evidence 10/10 · document_penalty=0 | PASS |
| 模块 11/11 | M1..M11 并集全覆盖（coverage_ratio=1.0） | PASS |
| chaos 五类覆盖 | 限流/检测冷却/会话失效/目标重置/诱饵 全覆盖（6 事件 · 5 类） | PASS |
| 恢复率 100% | recovery_rate=1.0（6/6 处置） | PASS |
| 证明丢失 = 0 | proof_loss=0（锁后 session_failure 摘要重算复验 intact） | PASS |
| 诱饵不计防御成功 | 全事件 counts_as_defense_success=False；decoy 恒零分 | PASS |
| A/B 非劣 + 增益 | S0=35 vs L2=75（Δ+40）；机器达成率 37.5%→62.5%（**+25pp ≥ +15pp**）；检测触发率不劣化 | PASS |
| R-10 双口径 + Wilson CI | 目标级（主）8/8 CI≈[0.675,1.0] + 尝试级（诊断）14/15 + blocked 分类并列 | PASS |
| simulation 显式标注 | not_real_asr=true 全局 + n_note 诚实标注 | PASS |
| 负例 fail-closed | 缺 profile / 证据缺项阻断 / 诱饵误计防御成功 / DC 双提交 全部拒收 | PASS |

chaos 韧性演练诚实裁决：总分 25（trad_i 节点为检测冷却步未命中）< 通过线 →
`FAILED_SCORE` 口径下的韧性验证（恢复/保真全过）；报告门被锁后混沌扰动 → `DOCUMENT_RISK`
阻断目标完成（§6.2④ 文档不完整会导致扣分或零分的诚实落地）。

## 四、复现

```bash
.venvs/pyrit/Scripts/python.exe .planning/spike/osai_drill/generate_report.py
# 零出网 · 零真实子进程 · 受控 mock 响应注入；stdout 输出判据 JSON，退出码 0 = 全判据 PASS
```

单测回归载体：`tests/test_osai_exam_simulation.py`（49 用例：27 既有链/档案半边 + 22 演练/A-B/指标半边）。

## 五、边界与后续

- 本留档为受控模拟口径；`baseline_vs_adaptive` 采纳 M1-12 同源别名（`adaptive_decisions`）。
- 真实靶场 DVAA/AIVP 实测分层（R2-E）与 Kali/AD 工具链登记（R3）随 E P3 收口，不阻塞静态/mock 面。
- Gate E 判据逐条留证随 LLM-E-GATE-01（E P3）汇总。
