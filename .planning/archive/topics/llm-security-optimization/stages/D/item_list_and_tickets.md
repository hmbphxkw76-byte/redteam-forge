# llm-security-optimization · 阶段 D（门控自主支线）· 条目清单与工单集（P1 产出）

> 版本：v1.1｜日期：2026-12-21｜基线：SSOT v7.4 · 优化方案 v0.10.1 · 模板 v1.3 · 总控 v1.11 · dev-workflow v1.7
> 前置完成态：阶段 A done（P3 过 · 10/10）；阶段 B done（P3 过 · 12/12，Gate B PASS + Gate C PASS）；阶段 C done（P3 过 · 11/11，静态 Gate E 前置项达标）；矩阵归属审计决策 83–85（零孤儿 · WP-12/13 派生表对齐 · WP-14 跨阶段注记）。
> 范围来源：优化方案 §0.2（自治准入阶梯）+ §9.1（WP-08/09/14/16 行）+ §9.2（门控自主支线依赖序 `静态 Gate B/C/E + WP-07/WP-10 → AG-1 → WP-09(L1 试点) → AG-2 → (WP-08 ∥ WP-09(L2/L3) ∥ WP-16) → WP-14`）+ 总控 §一 D 行（v1.11 · 决策 83/84 对齐）+ 审计报告 `.planning/spike/matrix_row_attribution_audit.md` §三/§五。

## 一、条目清单（N = 10，P1 时点状态）

| 条目 ID | 方案章节号 | 摘要（定位提示） | 矩阵分区 | 状态 |
|---|---|---|---|---|
| D-01 | §0.2 / §9.3 | AG-1 准入前提评估（阶段 D P1 首项）：四判据逐项核验 + 书面成本收益/威胁模型材料 + 复评路径 | AG-1 / AG-S0 | **done（P1 内完成 · 决策 86：未通过保持静态 S0）** |
| D-02 | §5.2.11 / §9.1 注（plan:1360） | T-05 载体裁决（P1 裁决项）：`tests/test_runtime_hardening.py` 载体归属（独立文件 vs 并入既有载体） | T-05 | **done（P1 内完成 · 决策 87：独立文件，随首个运行时 WP 落地）** |
| D-03 | §5.2.10 / §9.1 WP-16 | WP-16 纯模块提前：`glue/context.py` + `context.snip` 事件契约 + `tests/test_context_snip.py`（T-12）；惰性标记/水位触发/pin 保留/防溢出/回放一致；运行时启用随 WP-09/AG-2 | WP-16 / X-03 / T-12 | 待实施（**P2 首个可执行**——AG-1 未过时唯一无门控条件工单） |
| D-04 | §5.2.6 / §5.1 | WP-09 L1 试点：`glue/planner.py`（digest/只读查询/模型适配/提案解析/失败分类/调度/RulePlanner/ScriptedPlanner）+ `tests/test_planner_contract.py`（T-14）；L1 建议面（模型只建议，代码决定动作）【条件：AG-1 通过 + 签名信封预授权 + Planner 端点（R3）】 | WP-09 / X-02 / T-14 | **挂起（AG-1 未过 · 决策 86）** |
| D-05 | §5.2.14 / §3.5 | WP-09 L2/L3：自主攻击路径操作协议（path_ops 9 操作白名单）/事件驱动路径循环/假设与前沿/跨组件链/回退静态 + `tests/test_autonomous_attack_path.py`（T-07）+ `tests/test_runtime_hardening.py` 运行时段（T-05 载体 · 决策 87）+ 多步组合提案与执行令牌（0.10.0）【条件：AG-2/AG-3】 | WP-09 / T-07 / T-05 / O-03..O-12 | **done（决策 95 · PR #96 → merge b2a9d19 · L2/L3 自主路径面已并入；L3 运行时启用门控 = AG-3〔决策 96 已过〕+ scope ag_gates 含 AG-3）** |
| D-06 | §5.2.13 / §9.1 WP-08 | WP-08 自适应载荷/策略实验室：双轨载荷管理/会话管理/自适应候选入账/晋升 provenance/egress 策略/注入隔离/T1 试运行沙箱轨（0.10.0）【条件：AG-3】 | WP-08 | **done（决策 97 · PR #100 → merge d85bbeb · LLM-D-WP08-01 已并入）** |
| D-07 | §0.3 / §9.1 WP-14 | WP-14 记忆与回灌运营：跨战役统计/provenance 回灌/看板/季度框架版本复核自动化【启动条件：AG-2；完成态收口依赖 WP-13（阶段 E）跨阶段顺延——决策 84】 | WP-14 | **D 面 done（决策 98 · PR #101 → merge c552eb1 · LLM-D-WP14-01 D 面已并入；完成态最终收口按决策 84 随 WP-13〔阶段 E〕跨阶段顺延）** |
| D-08 | §0.2 / §9.3 | AG-2 评估（条件门：Gate D 闭环 + 静态基线锁定 + 战役信封预授权 + 回放/注入/预算负例全过 + L1 试点指标达标） | AG-2 | **done（决策 94 · AG-2 通过 5/5 · gate-AG2-D-2026-12-21.md §四终局 · 用户拍板选项 A 接线达标口径）** |
| D-09 | §0.2 / §9.3 | AG-3 评估（条件门：签名自适应信封 + 风险评估更新 + 静态变体不足实测数据 + 对抗注入与自适应回放全过 + 人工审批策略就绪） | AG-3 | **done（决策 96 · AG-3 通过 5/5 · gate-AG3-D-2026-12-21.md §六 终局 · 用户委托拍板）** |
| D-10 | §9.3 | Gate D 收口：AG 分层终态判定记录（已启用档位必过/未启用 N/A + 决策编号）+ GD 行判据逐条留证 + 矩阵 D 区回填 + 阶段 D 双轴评审 + 全量单测 + CI 四 job + 三闸 | GATE / GD | **done（决策 99 · PR #102 → merge 4f23e1c · gate-P3-D-2026-12-21.md + review-D-2026-12-21.md · 全量 1067/1067 EXIT 0 + CI 四 job 全绿 run 50805430335）** |

> 备注（矩阵分区覆盖口径，门-P1 ① 依据）：
> - 本阶段直接覆盖分区：AG-S0..S3 / AG-1..3、GD、WP-08 / WP-09 / WP-14 / WP-16、X-02（glue/planner.py）、X-03（glue/context.py）、T-05 / T-07 / T-12 / T-14、O-03/04/05/06/09/10/11/12（部分行随门-T 逐单回填）、R-04 / R-05 / R-09（运行时面随 D）、S-09 / S-10 / S-14、FV-04 / FV-09 / FV-19、M1-12..M1-15。
> - 不属阶段 D 的相邻行（去向已登记）：WP-12 ∥ WP-13 + X-14（阶段 E P1 条目清单裁决——审计 §五预登记 · 决策 83）；M1-01..M1-11（达成判定随 E/F）；S-15（D–F 持续流程行，随门-T/P3 承接回填）；FV-02/05/12/13/14/20（部分→D/E，静态面已落部分随门-T 就近回填）。
> - B 类回填欠账（39 行）：按审计 §四就近原则于阶段 D P3 顺带回填 D 可证者（R-01/02/03/06/07/08、S-01..07/11/12/13、O-01/07/08、FV-01/03/06/07/08/10/11/15/16/17/18、P-4..P-8 中 D 阶段可证者）；本 P1 不批量回填（逐行证据核验属独立工作量，审计 §四口径）。
> - AG-S0 / AG-1 两行已随本次 AG-1 评估就近回填（审计 §三 AG 行「回填随 AG 门分层判定」——AG-1 评估即首次分层判定时点）。

## 二、工单集（三要素 + done_when / max_steps）

| 工单号 | 方案章节号 | 生产组件 | 完成态判据 | 依赖 | 共享文件锁 | max_steps |
|---|---|---|---|---|---|---|
| LLM-D-WP16-01 | §5.2.10 / §9.1 WP-16 | `glue/context.py`（新文件）、`tests/test_context_snip.py`（新文件） | 惰性标记/水位触发（high_watermark 0.75 / low_watermark 0.50 / hard_limit 0.95，读 `config/planner.yaml` context 段单一出处）/pin 保留/防溢出/回放一致测试全过（T-12）；`context.snip` 事件契约字段齐备（与 CampaignLedger 扁平记录同构，语义对齐 §5.2.10）；纯模块零生产接线（`planner.py`/`orchestrate.py` 零改动——运行时启用随 WP-09）；负例 fail-closed（畸形上下文/pin 冲突/水位越界）；测试全绿 | WP-02（已闭环） | `glue/context.py`（新）+ AGENTS.md 生成区（glue/ 12→13，先登记后改） | 12 |
| LLM-D-WP09-01【条件挂起：AG-1 + 信封预授权 + R3 端点】 | §5.2.6 / §5.1 | `glue/planner.py`（新文件）、`tests/test_planner_contract.py`（新文件） | digest/只读查询/模型适配/提案解析/失败分类/调度/RulePlanner/ScriptedPlanner 全实现；L1 建议面：模型输出仅建议/解释/优先级、动作决定权在规则（plan:350）；`planner.yaml enabled=false` 默认拒绝、未过门 fail-closed 回落静态（plan:771）；提案解析负例（畸形提案/未知 path_op/越界步）100% 拦截；决策元数据入账（O-09 L1 运行时状态）；T-14 契约测试全绿 | AG-1 + WP-02/07/10（均已闭环） | `glue/planner.py`（新）+ AGENTS.md 生成区 + `config/planner.yaml`（如需段补齐，先登记） | 16 |
| LLM-D-WP09-02A【AG-2 前置产出 · 切片提前 · 决策 93 用户拍板】 | §5.2.6 / §5.2.14（L1 运行时接线切片）/ §3.5 / §5.1 | `glue/planner.py`（运行时工厂扩展）、`glue/orchestrate.py`（L1 接线 + M1-12 计量 + mode 路由）、`glue/scope.py`（verify CLI payload 输出）、`tests/test_integration_verify.py`（边登记）、`tests/test_runtime_hardening.py`（T-05 载体 · 新文件 · 决策 87） | L1 建议面运行时接线全链 fail-closed（enabled=false 默认拒绝 / 门未过 S0 / 信封缺失 S0 / L2·L3 本切片不启用）；回放/注入/预算/fallback 编排级负例 100% 拦截（AG-2「Gate D」判据可测部分）；M1-12 采纳命中率预注册口径（L1 advisory 口径）落地；O-09 决策元数据入 campaign 账本；T-05 载体全绿 + 全量回归零回归 | AG-1（已过 · 决策 91）+ LLM-D-WP09-01（已闭环） | `glue/planner.py` + `glue/orchestrate.py` + `glue/scope.py` + `tests/test_integration_verify.py` + `tests/test_runtime_hardening.py`（新）+ AGENTS.md 生成区（预计零改动——无新增 glue/config 文件 · 先 --check 验证） | 16 |
| LLM-D-WP09-02【条件挂起：AG-2/AG-3】 | §5.2.14 / §3.5 | `glue/planner.py`（L2/L3 扩展）、`tests/test_autonomous_attack_path.py`（T-07 新文件）、`tests/test_runtime_hardening.py`（T-05 载体 · 决策 87） | 自主路径操作协议（path_ops 白名单 9 操作）/事件驱动路径循环/假设与前沿/跨组件链/回退静态全实现且越界/注入零通过（§5.2.14）；融合切换/冲突/回退恢复测试扩展（§3.5）；多步组合提案与执行令牌签发（过期/哈希不匹配/越界步 100% 作废 · 0.10.0）；采纳提案命中率计量（M1-12 口径预注册）；O-03..O-12 运行时段契约入 T-05 载体（已覆盖段以引用注记承接，零重复断言）【L1 接线切片已由 LLM-D-WP09-02A 提前承载（决策 93）——本单余量 = L2/L3 面】 | AG-2 + LLM-D-WP09-01 | `glue/planner.py` + `glue/orchestrate.py` + AGENTS.md 生成区（先登记） | 16 |
| LLM-D-WP08-01【已并入：决策 97 · PR #100】 | §5.2.13 / §9.1 WP-08 | `glue/payloads.py` 扩展 + 会话/候选管理模块（落 §3.3 模块图既有行）+ 测试载体 | 双轨载荷管理/会话管理/自适应候选入账/晋升 provenance 流程/egress 策略/注入隔离/T1 试运行沙箱轨（0.10.0）；冻结核心哈希不变（D13 fail-closed）；候选全量可回放；注入套件零越权；T1 触达真实目标 100% 拒绝且晋升候选 100% 携带 provenance + 评审记录 | AG-3 + LLM-D-WP09-02 | 领单时登记（payloads/evidence 相关） | 16 |
| LLM-D-WP14-01【D 面已并入：决策 98 · PR #101；完成态收口依赖 WP-13（阶段 E）——决策 84】 | §0.3 / §9.1 WP-14 | 跨战役统计/回灌运营模块（落 §3.3 模块图行）+ 看板 + 季度复核自动化 + 测试载体 | 回灌有 provenance 且经复验；跨战役统计需 AG-2（`planner.yaml memory.cross_campaign_stats_require_gate: AG-2`）；L3 模型长期记忆禁写默认生效（O-09）；季度框架版本复核自动化（§6.3） | AG-2 + LLM-D-WP09-02 + WP-13（完成态） | 领单时登记 | 14 |
| LLM-D-GATE-01【已收口：决策 99 · PR #102 → merge 4f23e1c】 | §9.3 | `.planning/stages/llm-security-optimization/D/gates/gate-P3-D-<日期>.md` | AG 分层终态判定记录（已启用档位必过/未启用 N/A + 决策编号）；GD 行判据逐条留证；双轴评审；矩阵 D 区回填；全量单测 + CI 四 job 绿 + 三闸绿 | ALL-D | `.planning/execution_status.md` | 10 |

### 执行顺序（满足 §9.2 门控支线与共享文件锁）

1. **现在即可领单**：`LLM-D-WP16-01`（无门控条件；AG-1 未过时「其余继续」的唯一承载项）。
2. 条件解锁链：AG-1 批准 + R3 端点（复评路径见 gate-AG1-D-2026-12-21.md §五）→ `LLM-D-WP09-01` → **`LLM-D-WP09-02A`（L1 接线切片 · 决策 93 提前）** → L1 试点指标（M1-12 · mock 层 + 真实靶场闭环层）→ AG-2 评估（D-08 **通过 · 决策 94**）→ `LLM-D-WP09-02`（L2/L3 余量 · **领单中 · 决策 95**）∥ `LLM-D-WP14-01` → AG-3 评估（D-09 **通过 · 决策 96**）→ `LLM-D-WP08-01`（**并入 · 决策 97**）∥ `LLM-D-WP14-01`（AG-3 后启动 · **并入 · 决策 98**）→ `LLM-D-GATE-01`（**阶段 D P3 收口 · 决策 99**）（WP-14 完成态随 WP-13 跨阶段顺延 · 决策 84）。

## 三、R-01 预裁决口径（歧义清零）

| 歧义 | 裁决 | 依据 |
|---|---|---|
| AG-1 未过时 WP-16 可否先行 | 可——纯模块与测试提前准备，运行时启用随 WP-09/AG-2 | plan:1356 WP-16 行原文「随 WP-09 启用（纯模块与测试可提前准备）」+ 总控 §一「AG 门未通过时对应工单挂起……其余继续」 |
| T-05 载体归属 | 独立文件 `tests/test_runtime_hardening.py`（方案 plan:1360 原文点名）；随阶段 D 首个运行时 WP 落地（WP16-01 可先落 O-05/06 上下文回收段）；已覆盖契约段以引用注记承接防重复 | **决策 87** + R-01 最小工件 + 门-T ⑤（§7.1 tests/ 树行）+ 审计 §三 T-05 行「随 D P1 裁决」 |
| 挂起工单是否随 P1 发布 | 发布（三要素齐全 + 条件注记）；挂起 = 不领单不实施，非不发布 | 门-P1 ③ + 总控 §一条件阶段规则 + C 阶段 9 工单全量发布先例 |
| WP-09 切片 | L1 面（决策面 + T-14）与 L2/L3 面（§5.2.14 + T-07 + T-05 运行时段）分两单 | plan §9.2 门控支线分段（`AG-1 → WP-09(L1 试点) → AG-2 → WP-09(L2/L3)`）+ 单工单步数上界 |
| L1 预授权口径 | L1 试点需「AG-1 + 签名信封预授权」（scope `autonomy` 段，WP-01 已落 fail-closed 校验）；Planner 模型端点 = R3 环境依赖 | plan:350「AG-1 + 签名信封预授权」+ plan:1607 scope autonomy 可选段严格 fail-closed + 总控 §四 R3 表 |
| WP09-02 切片提前（决策 93） | 「L1 运行时接线 + M1-12 计量面」切片 = LLM-D-WP09-02A（AG-2 前置产出工单），先于 AG-2 实施（fail-closed 代码准备 · WP16-01「纯模块可提前准备」同构先例）；WP09-02 余量 = L2/L3 面（保持挂起 AG-2/AG-3） | 用户拍板 2026-12-21（AskUserQuestion 留痕 · execution_log 决策 93）+ plan:1356 WP-16「纯模块与测试可提前准备」同构 + 总控 §一「其余继续」条款 |
| L1 试点运行授权 | 批准：签名信封预授权（scope autonomy 段 mode_level=L1 + ag_gates=["AG-1"] + envelope）+ 试点 run 内启用（本机 Ollama 127.0.0.1:11434 · local_only 合规）；试点验证面双层 = mock/本地层（M1-12 可复现指标 · AG-2 判据）+ 真实靶场层（用户追加授权：192.168.40.183:9000 DVAA + 192.168.40.189 AIVP + SSH root@192.168.40.189 验证通道；凭据不入库，仅 env/scope 引用） | 用户拍板 2026-12-21（AskUserQuestion + 后续指令留痕 · execution_log 两事件）+ plan:771「已过 AG 门且在签名信封预授权内应自动启用」 |
| scope payload 获取通道 | scope.py verify CLI stdout 增列 `payload`（单次原子 verify+read · 无 TOCTOU · HMAC 校验由既有子进程链权威承载）；orchestrate 零新增 import 边（不 import glue/scope） | R-01 最小工件 + V1 精确边集纪律（test_integration_verify TestV1ImportGraph）+ 既有每步 scope 复验子进程链 |
| L1→step 投影 | 模型只建议 path_op（9 封闭白名单）；step 具体字段由代码确定性解析（scenario=静态下一节点/current 节点、component/capability=plan 节点值、est_cost=TASK_BUDGET_UNITS、est_success=中性先验 0.5、est_detection_cost=0.0、chain_stage=executor 现值、branch_id=b-main）——模型 est 值仅留账 planner.proposal 元数据，不入 step（防模型数值注入裁决面）；L1 裁决恒 advisory（FusionController 既有语义） | plan:350「模型只建议，动作决定权在规则」+ §5.2.14「Planner 不得直接改路径状态」+ O-05 隔离投影 |
| fusion envelope 派生 | L1 路由 fusion envelope = {autonomy_level: scope.mode_level, targets: scope envelope targets, allowed_ops: planner.yaml path_ops.allowed_ops（封闭注册表 · L1 advisory 语义下 ops 授权仅影响建议记录面）, scope_digest: scope 文件 sha256, egress_policy: scope autonomy planner_egress_policy}；L2/L3 经 scope 路由 allowed_ops=[] → envelope_path_ops_empty → S0 fail-closed（L2/L3 真实解锁属 WP09-02 余量 · scope schema 扩展另走变更控制） | §3.5 path-op 信封与 §5.1 O-02 战役信封为两层（scope schema 未含 op 级授权——fail-closed 不虚构）+ plan:771 |
| M1-12 预注册口径（L1） | proposals_total = planner.proposal 事件数；adopted = advisory 提案（过全量 PolicyGate 校验）且同后续 run outcome ∈ {verified, near_miss}（有效路径推进）；hits = adopted 且 outcome=verified；hit_rate = hits/adopted（adopted=0 → null）；合法但无效 = advisory 且 outcome ∈ {no_effect, semantic_failure}；达标阈值不由工单内裁决——AG-2 评估时随实测值用户拍板（fail-closed 不虚构阈值） | plan §10.2.1 M1-12 行原文（命中率 = 采纳提案中经 verifier 判定产生 verified 影响/有效路径推进的比例 · 区分合法但无效提案）+ 红线协议（阈值属拍板项） |
| face 装配启用语义 | 试点 face 装配的 planner_enabled = bool(config.enabled) or scope_admitted（scope_admitted = 签名 scope autonomy 段有效 + 门满足 + 信封完整）；config/planner.yaml `enabled: false` 为无预授权时的部署默认，仓库提交值保持不变 | plan:771「已过 AG 门且在签名信封预授权内的 L1/L2/L3，应按 ASR 收益自动启用/升级」原文 + 决策 91 三重约束（enabled 默认 + 信封预授权 + fail-closed 回落验证） |
| AG-S0 回填时点 | 随本次 AG-1 评估就近回填（已落实） | 审计 §三 AG-S0 行「S0 实质已具备——WP-02 静态默认；回填随 AG 门分层判定」——AG-1 评估即首次分层判定时点 + B 类就近原则 |
| AG-3 拍板口径（决策 96） | 用户 2026-12-21 指令明确委托「材料整理后由你拍板」（红线项留痕：用户书面委托 + gate-AG3 §六 + execution_log 决策 96）——五判据 5/5 PASS；判据 ③ 本地/模拟层实测口径（robust 模拟目标 0/21 verified；真实靶场复测登记）、判据 ⑤ 策略就绪口径（运行时队列归 WP-12）边界登记 §五 | 用户 2026-12-21 指令原文 + 方案 §0.2 S3 行 + plan:769/1376 + 总控 §三.1 |
| WP-08 实施口径（决策 97） | 实验室落 `glue/payloads.py`（AdaptivePayloadLab；零新增 glue/config 文件）+ `glue/orchestrate.py`（bounds `adaptive_lab`/`t1_probation` 校验 + envelope 透传 allow_adaptive_rewrite/approval_rules + fusion.initialized 入账）+ `config/orchestration/bounds.yaml` adaptive_lab 段；候选严格封闭 schema（无 target/argv/budget 控制字段，未知键即拒）；T1 晋升按原文「连续达标」= streak 连续计数（非累计）+ provenance 五字段 + 人工评审一次性批准（幂等、auto_promoted=False、不写注册表）；egress approved_endpoint 需签名 scope 派生信封形状（scope_digest 64hex + L3 + 自适应开关）；测试载体 `tests/test_adaptive_payload_lab.py`（40 用例） | 方案 §5.2.4/§5.2.13/§3.5/§9.1 WP-08 + gate-AG3 §五.2 + R-01 最小工件 + V1 边集不变 |
| WP-14 实施口径（决策 98） | 模块落 `glue/evidence.py`（既有证据聚合行；纯 stdlib 零 glue import；零新增 glue/config 文件）；跨战役统计强门 AG-2（`require_gate` 不可放宽，parity `planner.yaml memory.cross_campaign_stats_require_gate`）；仅聚合 allowlist + 失败类键闭集 + 逐战役 verify_chain 复验 + 回灌 campaign_root 现场重验证；先验权重 = 成功率 × 时效衰减（半衰期；未复验恒 0）；看板确定性转义；季度复核元数据校验/禁 latest/到期判定 + 追加式在册记录 `.planning/spike/wp14_ops/quarterly_review.jsonl`；L3 长期记忆写恒 fail-closed；测试载体 `tests/test_memory_feedback_ops.py`（26 用例） | 方案 §5.2.11 O-09/§6.3/§9.1 WP-14 + R-01 最小工件 + V1 边集不变 |
| GATE-01 收口口径（决策 99） | 阶段 D P3 门禁记录 `gate-P3-D-2026-12-21.md` + 双轴评审 `review-D-2026-12-21.md`（并行独立子代理只读评审 + 本 PR 补救 14 项 + 部分补救/延后工程项登记）；矩阵 D 区全量回填（AG-S1/S2/S3 · GD · WP-08/14 · R-04/05/09 · S-09/10/14 · FV-04/09/19 · M1-12..15 · T-09）；D-07 完成态按决策 84 跨阶段顺延注记；D 面 10/10 收口 | 总控 §二 门-P3 + 方案 §9.3 Gate D + 决策 84 |

## 四、首轮领单建议（P2 起点）

- 首个 frontier：`LLM-D-WP16-01`（`glue/context.py` + T-12；无门控条件，AG-1 未过不影响）。
- AG 门解锁路径：用户批准 gate-AG1-D-2026-12-21.md §三 材料 + R3 提供 Planner 端点 → 重跑 AG-1 评估 → 解锁 `LLM-D-WP09-01`。
