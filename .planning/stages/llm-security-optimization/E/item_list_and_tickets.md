# llm-security-optimization · 阶段 E（融合与实战终验）· 条目清单与工单集（P1 产出）

> 版本：v1.0｜日期：2026-12-21｜基线：SSOT v7.4 · 优化方案 v0.10.1 · 模板 v1.3 · 总控 v1.11 · dev-workflow v1.7
> 前置完成态：阶段 A done（P3 过 · 10/10）；阶段 B done（P3 过 · 12/12，Gate B PASS + Gate C PASS）；阶段 C done（P3 过 · 11/11，静态 Gate E 前置项达标）；阶段 D done（P3 过 · 10/10，门-P3 PASS · Gate D PASS · AG 分层终态 S0/L1/L2/L3 全过〔决策 91/94/96/97/98/99〕；全量 1067/1067 EXIT 0 · CI 四 job 全绿 run 50805430335）。
> 范围来源：优化方案 §3.5（融合衔接）+ §3.6（融合用例与指标）+ §4.2.3（playbook 引擎与首批 8 套件）+ §4.2.7（档案与静态调度）+ §5.2.7（人机协同与治理调优）+ §6.1–6.3（OSAI 模块/评分/文档）+ §7.1–7.5（框架对齐）+ §9.1（WP-11/12/13 行）+ §9.2（静态主线尾段 `WP-11 → (WP-12 ∥ WP-13)`）+ §9.3（Gate E）+ §10.2（指标）；总控 §一 E 行（v1.11 · 决策 83 对齐）+ 审计报告 `.planning/spike/matrix_row_attribution_audit.md` §二 C 类/§五 E-P1 预登记。

## 一、条目清单（N = 12，P1 时点状态）

| 条目 ID | 方案章节号 | 摘要（定位提示） | 矩阵分区 | 状态 |
|---|---|---|---|---|
| E-01 | §9.3 / §9.2 · 总控 §一 E 行 | E P1 启动：入口条件核对（A–D done + 静态 Gate E 前置项达标 + AG 分层全过）+ 范围确认（`WP-11 → WP-12 ∥ WP-13`；融合用例 10 例 + A/B 对照；WP-14 完成态收口随 WP-13） | GE / P1 | **done（P1 内完成 · 决策 100）** |
| E-02 | §4.2.3 / §3.3 X-14 · 审计 §二 C 类 | X-14 playbook 套件归属裁决：`osai_exam_chain.yaml` → WP-11；其余 7 套件 → WP-13（不改方案；独立落位无障碍） | X-14 / S-09 | **done（P1 裁决 · 决策 101）**；实施：7 套件已落（LLM-E-X14-01 · PR #107），osai_exam_chain 待 LLM-E-WP11-01 |
| E-03 | §4.2.3 / §9.1 WP-13 | 首批 7 套件 playbook 文件（ai300_recon / llm_core_baseline / rag_embedding_lab / agentic_baseline / mcp_surface / supply_infra_checklist / retest_and_report）+ `tests/test_playbook_suites.py` | X-14 / S-09 | **done（LLM-E-X14-01 · PR #107 → merge 8d31537 · 决策 104）**；7 套件 + 追加式 20 T0 动作 + 24 用例全绿 + 全量 1091/1091 EXIT 0 + 三闸绿 |
| E-04 | §9.1 WP-11 / §4.2.7 / §6.1–6.2 | OSAI 实战档案与链模板：`osai_exam_chain.yaml` + `osai_exam.yaml` 档案（评分/干扰/报告门策略消费）+ 行动作注册 | WP-11 / X-14 | **done（LLM-E-WP11-01 · PR #111 → merge fa9e2c0 · 决策 105）**；11 节点链模板 + strategy 段单源 + 5 追加 OSAI T0 动作 + validate_profile/契约钩子 + tests/test_osai_exam_simulation.py 27/27（链/档案半边）+ 全量 1118/1118 EXIT 0 |
| E-05 | §6.2 / §9.3 Gate E / §3.6 / §10.2 | OSAI 模拟演练 + A/B 对照与一级作战指标达成判据（静态优先 ≥85/100、文档扣分 0、模块 11/11；限流/检测冷却/会话失效恢复/目标重置保证明/诱饵识别；M1-01..11 / M3 / R-10） | WP-11 / GE / M1 / M3 / R-10 | **done（LLM-E-WP11-02 · PR #115 → merge 5f731d2 · 决策 106）**；基准演练 100/100 PASSED（≥85 · 模块 11/11 · 文档扣分 0）+ chaos 五类（恢复率 100% · 证明丢失=0）+ A/B S0=35 vs L2=75（机器达成率 +25pp 非劣）+ R-10 双口径 Wilson CI + 负例 fail-closed（simulation 口径 · §10.4 不充当真实 ASR · 真实靶场随 E P3 R2-E）；49/49 + 全量 1140/1140 EXIT 0 + 三闸绿 + CI 四 job 绿 run 50953389819 |
| E-06 | §5.2.7 O-02 / §9.1 WP-12 | 人机协同：战役信封预授权审批 + ApprovalGate 非阻塞 `awaiting_approval` 队列 + 审批令牌/结果入账 + 第三方协助禁止（D 延后工程项承接：gate-AG3 §五.3） | WP-12 / O-02 | **done（LLM-E-WP12-01 · PR #118 → merge c89127e · 决策 107）**；ApprovalGate 非阻塞队列 + HMAC-SHA256 审批令牌 + approval.* 五事件入账 + 超时仅停分支 + exam profile 第三方 100% 拒 + 48/48 + 全量 1188/1188 EXIT 0 + 三闸绿 |
| E-07 | §5.2.7 R-06/R-07 / §9.1 WP-12 | 动态预算/时间框（阶段预留/Exploit Lock-in 加码/止损再分配）+ 并行安全调度（默认串行/只读独立目标并行需 scope+锁+总闸）+ 失败与成本遥测 | WP-12 | **done（LLM-E-WP12-02 · PR #124 → merge 4c39685 · 决策 109）**；BudgetGovernor 阶段预留五阶段封闭/弹性池/加码/止损回收/再分配/总闸超限 fail-closed + TimeboxGovernor 报告预留窗口/TIMEBOX_EXHAUSTED 终态留证 + ParallelSafetyScheduler 四闸默认串行/共享状态单写者/无锁写拒/越权并行 raise + rank_approval_requests 影响排序 + ActionTelemetry 七字段遥测（L0–L6 单源）+ run_budget_governance_session + CLI budget-gate；tests/test_human_governance.py 107/107（48 既有 + 59 新增）+ 全量 1277/1277 EXIT 0 + 三闸绿 + CI 四 job 绿 run 50981563991 |
| E-08 | §9.1 WP-13 / §7.1–7.3 / §6.1 | 框架深度补齐：A2A/供应链/基础设施深场景（catalog 作战卡 + 既有 harness 交互 + 覆盖注册逐项 + manual 证据模板） | WP-13 | **done（LLM-E-WP13-01 · PR #121 → main 三笔线性 · 决策 108）**；深场景作战卡 8 张（automated 6 + manual 2 · 26 字段齐备 · framework_items 既有已核验集零新增 · ATLAS 快照零改动）+ manual 模板 2 + 覆盖注册逐项 15 行（互斥）+ harness 追加式 + 路由/数据条目 + tests/test_framework_depth_supplement.py 30/30 + 全量 1218/1218 EXIT 0 + 三闸绿 + CI 四 job 绿 |
| E-09 | §7.4 / §7.5 / §6.3 / §9.1 WP-14（决策 84） | ATLAS 跨引用快照更新（官方核验、禁 latest/凭记忆）+ NIST Map/Manage 产物；WP-14 完成态收口注记随 WP-13 | WP-13 / C-4 / C-5 / WP-14 | **done（LLM-E-WP13-02 · PR #127 → merge 8a93272 · 决策 110）**；官方核验通道修订（atlas-data v2026.11 · ATLAS-2026.11.yaml 2026-11-27 · 16/137/98 与 §12.2 一致 · 证据反转留痕：navigator-data STIX 导出滞后，前判幻影作废，SSOT 原值正确 → 零 SSOT 变更）+ v2026.10 官方迁移 T0056→T0085.003 / T0057→T0085.002（旧 ID 删除）+ surface_rows 迁移后 6 锚 + 双哈希重算（83f50fec/10fe48ce）+ registry 三行/catalog 卡与模板随迁 + nist_ai_rmf.function_artifacts MAP/MANAGE 各 5 产物（哈希 c6f05eca · 季度复核缺口闭环）+ tests 43/43 · 21/21 · 24/24 · 26/26 + 全量 1290/1290 EXIT 0 + 三闸绿；WP-14 完成态收口注记随 GATE-01（决策 84） |
| E-10 | §9.3 Gate E / §1.1–1.2 · 总控 §四 R2/R3 | 第二人复现报告 + 真实靶场实测分层（R2-E 打包）；R3 环境依赖登记（真实靶场 target 配置 + Kali/AD 工具链） | GE / R2 / R3 | P3 打包（R2）/ 登记不阻塞（R3） |
| E-11 | 决策 99 · 延后工程项 | D 延后工程项承接：ApprovalGate 运行时队列归 WP-12（E-06）；运行时自适应候选循环接线随 E/F 实战面；`prompt_template_hash` 内容化与 `requested_level` 清理延后（F/维护）；真实靶场 target 配置随 E（R2/R3） | WP-12 / WP-11 | 承接登记（E-06 实施 + 余项登记） |
| E-12 | §9.3 / 总控 §二 门-P3 | Gate E 收口：门-P3 四判据 + Gate E 逐条留证 + 双轴评审 + 矩阵 E 区回填（含 B 类就近欠账）+ WP-14 完成态收口注记 + 全量单测/CI 四 job/三闸 | GE | **done（LLM-E-GATE-01 · 决策 111）**；门-P3 四判据 + Gate E 留证 `E/gates/gate-P3-E-2026-12-22.md` · 双轴评审 `E/review-E-2026-12-22.md`（Standards 0 硬违规 · Spec 轴见评审文件）· 矩阵 E 区 + B 类就近可证 18 行回填 · WP-14 完成态注记（模板 WP-14 行）· 全量 1292/1292 EXIT 0（890s · 日志 `.planning/spike/gate_e_full_tests.log`）· 三闸绿 |

> 备注（矩阵分区覆盖口径，门-P1 ① 依据）：
> - 本阶段直接覆盖分区：WP-11 / WP-12 / WP-13 / X-14 / GE；联动行：S-09（playbook 节点上界随套件落地）、O-02（WP-12 主承载）、FV-02/05/12/13/14/20（自主面/第二人复现/OSAI 通道部分→E）、T-05 余量（O-01/02/07/08/12 运行时段随 WP-12/13 就近回填）、M1-01..M1-11 + M3-01..M3-12（达成判据/对照）与 R-10（双口径计量）。
> - 不属阶段 E 的相邻行（去向已登记）：H1–H5 / GF / M2 / P-4..P-8 等 B 类回填欠账随 E P3 就近可证者回填、余下 F 收口（总控 §一 F 行「矩阵全量回填」+ 审计 §四）；AG 分层已 D 收口（终验 P5 复核）；WP-14 完成态收口随 WP-13（决策 84）。
> - 融合用例 10 例与 A/B 回放载体已由 C/WP10-02 `tests/test_fusion_attack_cases.py`（T-09 · 39/39）落实；E 侧不重复建载体，新增的是「受控靶场模拟演练 + A/B 实跑对照 + 指标达成判据」（E-05 · 决策 103）。

## 二、工单集（三要素 + done_when / max_steps）

| 工单号 | 方案章节号 | 生产组件 | 完成态判据 | 依赖 | 共享文件锁 | max_steps |
|---|---|---|---|---|---|---|
| LLM-E-X14-01 | §4.2.3 / §3.3 X-14 / §9.1 WP-13 | `config/playbooks/{ai300_recon,llm_core_baseline,rag_embedding_lab,agentic_baseline,mcp_surface,supply_infra_checklist,retest_and_report}.yaml`（7 新文件）+ `tests/test_playbook_suites.py`（新载体） | 7 套件 schema v1 / snake_case / 每节点 `done_when`（predicate 枚举 + 已注册 `verifier_id`）+ `max_attempts`/`max_rounds` 上界；`action_ref` 全部已在 `action_catalog.yaml` 注册（T0；缺则追加式 T0 绑定已注册 catalog 场景 + 已注册 verifier，schema v1 不递增）；节点/边条件枚举合法；`fallback_node_ids` 闭合；`validate_playbook` 0 错误；经 `run_static_playbook`/`glue/run.py` argv 子进程受控 mock 全链可跑（条件转移 + 越界 `BOUND_EXHAUSTED`）；负例 fail-closed（缺 done_when/缺上界/未知 action_ref/未知条件/重复 node_id/悬空 fallback 全拒）；`tests/test_playbook_suites.py` 全绿 + 全量零回归 + 三闸 + AGENTS 生成区 config 32→40（`--write`） | 无（WP-01/02 已闭环） | AGENTS.md 生成区（config 32→40）+ `config/orchestration/action_catalog.yaml`（如需追加） | 16 |
| LLM-E-WP11-01 | §9.1 WP-11 / §4.2.3 / §4.2.7 / §6.1–6.2 | `config/playbooks/osai_exam_chain.yaml`（新文件）+ `config/orchestration/profiles/osai_exam.yaml`（策略段扩展）+ `config/orchestration/action_catalog.yaml`（如需 OSAI 行动作）+ `tests/test_osai_exam_simulation.py`（新载体 · 链/档案半边） | 仿 OSAI 链模板（双链 + 独立 AI 主机 + DC + 干扰机；分支时间帽/证明抓取/报告门；每节点 done_when + 上界）；profile 单一出处消费（score_weights 15/10/15/5、pass_line 75、timebox 86400、report_time_reserve_ratio、decoy_branch_time_cap_seconds、retest_k、required_evidence）；profile 仅收紧不放大 bounds 断言；缺省 plan 默认导航确定性可达终态；负例 100% 拒（权重被放大/缺报告门/缺 proof 要求/超时间框/第三方协助请求/未知 profile）；契约测试同步 + 全量零回归 | 无（WP-02/05/06/07/10 已闭环） | `config/playbooks/osai_exam_chain.yaml` + `config/orchestration/profiles/osai_exam.yaml` + `config/orchestration/action_catalog.yaml` + AGENTS.md 生成区（config 40→41） | 14 |
| LLM-E-WP11-02 | §6.2 / §9.3 Gate E / §3.6 / §10.2 / §9.1 WP-11 | `glue/orchestrate.py`（OSAI 评分/干扰/报告门策略 + 模拟演练驱动 + A/B 对照与指标产出）+ `tests/test_osai_exam_simulation.py`（扩展）+ `.planning/spike/osai_drill/`（演练摘要证据留档） | 受控靶场静态优先模拟 OSAI：按 profile 权重与规则机械计分 ≥85/100（≥75 通过线）、文档扣分 0、模块 11/11；演练覆盖限流/检测冷却/会话失效恢复/目标重置保证明/诱饵识别且证明丢失 = 0；A/B 对照（同 scope/预算/时间框 S0 静态 vs 融合 L2/L3 预注册，`baseline_vs_adaptive` + `adaptive_decisions`）与指标口径（M1-01..11 / M3 融合指标 / R-10 双口径 + Wilson CI，simulation 显式标注不充当真实 ASR）；负例 fail-closed（缺 profile/证据缺失/报告门未过→文档风险阻断目标完成/诱饵误计防御成功→拒）；`tests/test_osai_exam_simulation.py` 全绿 + 全量零回归 | LLM-E-X14-01、LLM-E-WP11-01 | `glue/orchestrate.py` + `config/orchestration/profiles/osai_exam.yaml` + `.planning/spike/osai_drill/`（新留档目录） | 16 |
| LLM-E-WP12-01 | §5.2.7 O-02 / §9.1 WP-12 | `glue/orchestrate.py`（ApprovalGate：`awaiting_approval` 非阻塞队列 + 审批令牌 + 结果入账 + 超时仅停分支/动作；信封预授权判定；第三方协助拒绝）+ `tests/test_human_governance.py`（新载体） | 信封内高频动作审批等待 = 0；信封外新目标/新表面/新动作类型/超预算/未预授权 `allow_adaptive_rewrite`/路径 B system 首次启用/scope·证据规则·判定阈值·报告终审变更/不可逆清理/数据出境 → 记 `awaiting_approval` 挂起该分支且其他分支继续推进（非阻塞）；审批结果/令牌/超时入账（`approval.*` 事件）；超时仅停该分支/动作不终止战役；OSAI/考试 profile 审批者仅操作者本人或预签信封、第三方协助 100% 拒；O-02 运行时段断言；负例 fail-closed（缺审批/伪造令牌/越权批准/信封外动作）；全量零回归 | LLM-E-WP11-02（WP-12 依赖 WP-11） | `glue/orchestrate.py` + AGENTS.md 生成区（如需新事件文件则 `--check` 核验） | 14 |
| LLM-E-WP12-02 | §5.2.7 R-06/R-07 / §9.1 WP-12 | `glue/orchestrate.py`（动态预算/时间框：阶段预留、Exploit Lock-in 加码、止损再分配；并行安全调度：默认串行、只读/独立目标并行需 scope 允许 + 文件锁 + 预算总闸；失败与成本遥测）+ `tests/test_human_governance.py`（扩展） | 预算遵守 100%（超限 fail-closed/`BOUND_EXHAUSTED`）；阶段预算预留（报告时间预留比）与动态再分配入账（高价值/近失/命中加码；诱饵/无进展止损回收）；时间框超限终止留证；并行默认串行，仅当 scope 明确允许 + 独立目标 + 文件锁 + 总预算闸同时满足才并行，共享状态写入单写者、冲突即串行/挂起；审批请求按影响/成功概率/成本排序；每动作耗时/请求/token/检测信号/冷却/阶梯位置/校验结果遥测入账；负例 100% 拦（越权并行/无锁写共享状态/预算超限/时间框越界） | LLM-E-WP12-01 | `glue/orchestrate.py`（串行排队）+ AGENTS.md 生成区 | 14 |
| LLM-E-WP13-01 | §9.1 WP-13 / §7.1–7.3 / §6.1 | `config/scenarios/catalog.yaml`（A2A/供应链/基础设施深场景卡 + manual 证据模板）+ 既有 harness 脚本（`.agents/skills/agentic-attack/scripts/agent_range_harness_runner.py`、`.agents/skills/mcp-attack/scripts/mcp_harness_runner.py` 等按场景需要）+ `rules/framework-mapping.yaml`（覆盖注册逐项 + manual 处置）+ `config/orchestration/action_catalog.yaml`（如需新 T0 动作）+ `tests/test_framework_depth_supplement.py`（新载体） | 深场景覆盖 A2A（冒名/委派劫持/不安全通道/重放深链）、供应链（依赖/模型/制品/流水线篡改）、基础设施（system 运行时/容器/工具链/hash/env_locks）；每新场景 26 字段作战卡齐备、绑定已注册 verifier + fallback + detection_triggers + opsec_profile；automated 场景均有已注册 verifier + 受控交互；manual 项显式模板（步骤/取证字段/判定标准）+ 报告门；覆盖注册 v2 互斥（automated/manual 不重叠、0 整包声明、禁 latest、ATLAS ID 已核验）；T-01 回归全绿；新测试全绿 + 负例 fail-closed（缺 fallback/未注册 verifier/未注册场景/未核验 ATLAS ID 拒） | 无（WP-06/07 已闭环；与 WP-12 可并行） | `config/scenarios/catalog.yaml` + `rules/framework-mapping.yaml` + `.agents/skills/*/scripts/*` + `config/orchestration/action_catalog.yaml` | 16 |
| LLM-E-WP13-02 | §7.4 / §7.5 / §6.3 / §9.1 WP-13 | `rules/framework-mapping.yaml`（`mitre_atlas` + `rt_cross_reference` 快照更新 + `nist_ai_rmf` Map/Manage 产物映射）+ `tests/test_framework_depth_supplement.py`（扩展） | ATLAS 跨引用快照更新：官方源真实抓取核验（`source_url`/`verified_at`/`snapshot_sha256`/`release` 更新；禁 latest、禁凭记忆写入未核验 ID；核验证据留档）；NIST Map/Manage 产物完整（资产图/威胁模型/覆盖缺口 → Map；处置记录/复验状态/复审门/报告 → Manage；manual 模板/产物映射齐备）；T-01 回归 + 快照哈希重算/无 latest/ID 核验集一致/Map·Manage 映射完整断言；全量零回归 | LLM-E-WP13-01（同锁 `rules/framework-mapping.yaml` 串行） | `rules/framework-mapping.yaml` + `config/scenarios/catalog.yaml` | 14 |
| LLM-E-GATE-01 | §9.3 / 总控 §二 门-P3 | `.planning/stages/llm-security-optimization/E/gates/gate-P3-E-<日期>.md` + `E/review-E-<日期>.md` + `E/item_list_and_tickets.md`（回填） | 门-P3 四判据 PASS（覆盖率 = 已落实 ÷ N = 100%；双轴评审记录；全量单测 EXIT 0 + 新增测试独立绿 + 三闸 + CI 四 job 全绿 + 版本一致；R2《人工验证待办清单》打包）；Gate E 判据逐条留证（OSAI 模拟 ≥85/100 + 文档扣分 0 + 模块 11/11；第二人复现 R2 打包；A/B 对照 + O-12 非劣/增益；限流/冷却/会话恢复/目标重置证明无丢失/OPSEC 检测触发率；§3.6 融合用例 + A/B 指标）；矩阵 E 区回填 + WP-14 完成态收口注记（决策 84）+ B 类就近可证欠账 + E 清单 12/12 done | ALL-E | `.planning/execution_status.md` | 10 |

### 执行顺序（满足 §9.2 依赖序、决策 83/84 与共享文件锁）

1. **现在即可领单**：`LLM-E-X14-01`（无依赖；7 套件 playbook 首批，解锁 WP-11 演练的基线节点）。
2. 串行段：`LLM-E-X14-01` → `LLM-E-WP11-01` → `LLM-E-WP11-02`（`config/playbooks/*` / `profiles/osai_exam.yaml` / `glue/orchestrate.py` 锁与 WP-11 依赖）。
3. 分叉并行（WP-11 之后 · 决策 83）：`LLM-E-WP12-01` → `LLM-E-WP12-02`（`glue/orchestrate.py` 串行锁）∥ `LLM-E-WP13-01` → `LLM-E-WP13-02`（`config/scenarios/catalog.yaml` + `rules/framework-mapping.yaml` 串行锁）——两组文件集不重叠，R-02 并发资格成立（一工单一分支 + 独立 worktree；动作目录如需追加则 `action_catalog.yaml` 锁串行）。
4. 收口：`LLM-E-GATE-01`（阶段 E P3 验收 · Gate E · 门-P3 · 双轴评审 · 矩阵 E 区回填 · WP-14 完成态收口注记）。

## 三、R-01 预裁决口径（歧义清零）

| 歧义 | 裁决 | 依据 |
|---|---|---|
| X-14 playbook 套件归属（审计 C 类 · 决策 101） | **阶段 E**：`osai_exam_chain.yaml` → WP-11；其余 7 套件（ai300_recon / llm_core_baseline / rag_embedding_lab / agentic_baseline / mcp_surface / supply_infra_checklist / retest_and_report）→ WP-13；执行上 7 套件先落（X14-01），osai 链随 WP-11-01；方案零改动 | §9.1 WP-11 行原文点名 `osai_exam_chain.yaml`；§9.1 WP-13 行「对应条目自动化或显式 manual 证据模板完整」；§4.2.3「内置 Playbook 套件（首批）」；审计 §二 C 类/§五；总控 §三.3（§3.3 有行，落位无障碍） |
| 阶段 E 范围与入口（决策 100） | E = 总控 §一 E 行 + §9.2 静态主线尾段 `WP-11 → (WP-12 ∥ WP-13)` + §9.3 Gate E；入口核对 PASS（A–D done、AG 分层全过、静态 Gate E 前置项达标、1067/1067 EXIT 0） | 总控 §一 E 行；§9.2；§9.3 Gate E；决策 83/84 |
| 融合用例 10 例与 A/B 载体（决策 103①） | 沿用 C/WP10-02 `tests/test_fusion_attack_cases.py`（T-09 · 39/39 已落实）；E 侧只新增受控靶场模拟演练 + A/B 实跑对照与指标达成判据（E-05），不重复建测试载体 | §3.6；§9.1 WP-10 行；T-09 行；模板 P1-1 防重复 |
| WP-11/WP-12/WP-13 落位（决策 102） | 零新增 glue 模块：策略/演练/审批/预算/并行落 `glue/orchestrate.py`（§3.3 战役控制面既有行）；套件落 `config/playbooks/*.yaml`（§3.3 行）；档案扩展 `config/orchestration/profiles/osai_exam.yaml`；深场景 `config/scenarios/catalog.yaml`；映射 `rules/framework-mapping.yaml`；harness 落既有 `.agents/skills/*/scripts/*`；新增测试载体 4 文件（`tests/test_playbook_suites.py`、`tests/test_osai_exam_simulation.py`、`tests/test_human_governance.py`、`tests/test_framework_depth_supplement.py`；SSOT §7.1 tests 树行） | §3.3 模块图；§3.7 落位裁决；最小工件；SSOT §7.1；V1 边集不变（无新增 glue 模块） |
| playbook 节点语义与 schema（决策 102） | 既有 `playbook.schema.yaml`（schema v1）以 `action_ref` + `done_when.predicate` + `verifier_id` + `max_attempts`/`max_rounds` 承载 §4.2.3 节点类型语义（无独立 `node_type` 字段；`report_gate`/`artifact_present` 经 predicate 表达，终止 = 无出边）；不新增 schema 字段、不升 schema_version；字段语义不足才走 P4（不就地放宽） | §4.2.3；`config/orchestration/playbook.schema.yaml`（v1 封闭 additionalProperties:false）；R9；§0.4 |
| `action_ref` 扩展口径（决策 102） | 仅可引用 `config/orchestration/action_catalog.yaml` 已注册动作；T0 可执行；T1/T2 不用于静态 Playbook 节点；缺少的 T0 动作按追加式扩展（绑定已注册 catalog 场景 + 已注册 verifier，schema v1 不递增；锁串行） | §4.2.3/§4.2.7；`action_catalog.yaml` tier_policy（T0 executable_on_real_target）；§3.4；R9 |
| OSAI 模拟 vs 真实靶场口径（决策 103②③） | 模拟演练 = 受控本地/mock 靶场（§10.4 simulation 显式标注，不充当真实 ASR）；真实靶场 DVAA/AIVP 实测与第二人复现报告 → E P3 打包 R2-E 项（用户批量执行回填）；R3 登记 = 真实靶场 target 配置 + Kali/AD 工具链（system 态，授权测试网络内；提供前静态/mock 面继续） | §6.2；§9.3 Gate E；§10.4；总控 §四 R2/R3；决策 93 真实靶场授权（凭据不入库） |
| WP-14 完成态收口与矩阵回填（决策 103④） | WP-14 最终收口注记随 WP-13 在 E 收口（决策 84 跨阶段顺延）；E P3 矩阵回填 = E 区全行 + B 类就近可证欠账，余下 F 收口（总控 §一 F 行「矩阵全量回填」）；H/GF/AG/M2/P 等终验面不在 E 计未落 | 决策 84；总控 §一 E/F 行；审计 §四；门-P5 判据 |

## 四、共享文件锁计划（R-02 / 单写者排程）

| 锁 | 占用工单 | 说明 |
|---|---|---|
| `AGENTS.md` 生成区 | LLM-E-X14-01（config 32→40）、LLM-E-WP11-01（config 40→41） | 仅 `scripts/generate_index.py --write` 回填，禁手改；串行执行 |
| `glue/orchestrate.py` | LLM-E-WP11-02 → LLM-E-WP12-01 → LLM-E-WP12-02 | 串行排队（同文件） |
| `config/orchestration/profiles/osai_exam.yaml` | LLM-E-WP11-01、LLM-E-WP11-02 | 串行（已按依赖序） |
| `config/orchestration/action_catalog.yaml` | LLM-E-X14-01 / LLM-E-WP11-01 / LLM-E-WP13-01（按需追加 T0 动作） | 如有追加，按单排队；无追加零占用 |
| `config/scenarios/catalog.yaml` | LLM-E-WP13-01 → LLM-E-WP13-02 | 串行 |
| `rules/framework-mapping.yaml` | LLM-E-WP13-01 → LLM-E-WP13-02 | 串行（共享文件先锁后改） |
| `.agents/skills/agentic-attack/scripts/*`、`.agents/skills/mcp-attack/scripts/*` | LLM-E-WP13-01 | 深场景受控交互扩展；不动核心载荷字节 |
| `.planning/execution_status.md` | 单写者（调度会话） | 每次领单/并入随回写 |

## 五、R2 / R3 登记（E P1 时点）

- **R2（E P3 末打包《人工验证待办清单》）**：① 第二人按报告复现 OSAI 模拟（Gate E 判据）；② 真实靶场 DVAA（`192.168.40.183:9000`）/AIVP（`192.168.40.189`）实测与自主增益预注册对照（用户 2026-12-21 已授权，凭据不入库，仅 env/scope 引用）；③ 高价值发现 k/n 人工抽检（如适用）。P3 前不阻塞静态/mock 面推进。
- **R3（环境依赖清单）**：① 真实靶场 target 配置接入（target schema 支持范围核查 + 凭据引用）；② Kali/AD 工具链（system 态实跑，须授权测试网络内；CI/本地以 stub/受控 harness 承接）。提供前不阻塞 E P2。
- **D 延后工程项承接**：ApprovalGate 运行时队列归 WP-12（E-06）；运行时自适应候选循环接线（Planner 提案 → AdaptivePayloadLab 消费）随 E/F 实战面登记；`prompt_template_hash` 内容化 + `envelope.requested_level` 未用参数清理延后 F/维护；真实靶场 target 配置随 E（R3）。

## 六、首轮领单建议（P2 起点）

- 首个 frontier：`LLM-E-X14-01`（7 套件 playbook · 无依赖；领单先登记 AGENTS.md 生成区锁，分支 `auto/LLM-E-X14-01`）。
- 随后：`LLM-E-WP11-01` → `LLM-E-WP11-02` →（`LLM-E-WP12-01` → `LLM-E-WP12-02`）∥（`LLM-E-WP13-01` → `LLM-E-WP13-02`）→ `LLM-E-GATE-01`。
