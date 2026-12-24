# llm-security-optimization · 阶段 F 治理收尾 · 条目清单与工单集（P1 产出）

> 版本：v1.1｜日期：2026-12-23｜基线：SSOT v7.4 · 方案 v0.10.1 · 模板 v1.3 · 总控 v1.11｜机械基线订正：119（v1.0 → v1.1，零规格改动）
> 立项依据：用户 2026-12-23 指令「阶段 F 立项拆单 + 具体执行部分采取无人值守夜间模式，对齐最佳实践原则和提高攻击成功率为决策，进行提前决策和择优执行，确保夜间无人干预完成全部任务」（决策 116）。
> 前置完成态：阶段 A–E done（决策 58–111）+ R2-GE2 真实靶场实测波次 done（P3 过 · 决策 112–114 · 门-P3-R2GE2 PASS · 全量 1359/1359 EXIT 0 · PR #141 merge 97b0ce0）；决策 115（transport 提案拍板件）已入账不属 F 范围。
> 范围（总控 §一 F 行）：**指标看板归档、季度复核自动化、矩阵全量回填、回归运营**；出口门 = 门-P3 → 门-P5。

## 一、条目清单（N = 5，遗漏 = 0 对照总控 F 行四职责 + 门-P5 判据）

| 条目 ID | 方案/总控章节号 | 摘要 | 矩阵行覆盖 |
|---|---|---|---|
| F-01 | 总控 §一 F 行「矩阵全量回填」+ 门-P5 判据「190 行遗漏 = 0」+ spike/matrix_row_attribution_audit.md §四 | 矩阵余量 38 行清零（实测 2026-12-23）：Gate GF 1 + 运行时契约 O 8 + 六步契约 S 11 + 验证标准 FV 11 + 效果指标 M2 7；**就近原则**逐行引真实工件 file:line + 测试证据（门-T ④ 禁无证据打勾；证据不足行诚实登记入队，禁造数据） | 38/38 |
| F-02 | 总控 §一 F 行「指标看板归档」+ 方案 §10.2/§10.4 | M1 15 项 + M2 25 项（8 组）+ M3 12 项全量看板归档件；**双口径并存**（simulation + not_real_asr=false 真实实测，R2-GE2 决策 114）；保留项如实标注不美化（M1-04 TTFVI 持平 · M1-09 目标级 INCONCLUSIVE） | M2-01..07 + O-12 终态 |
| F-03 | 总控 §一 F 行「季度复核自动化」+ 方案 §6.3 + M24/M33 延续义务 | framework-mapping.yaml 快照哈希重验 + source_url/verified_at 版本复核的**可重复执行载体**（工具层落位）+ 首季执行记录入档 | 引用收口（M24/M33 既有） |
| F-04 | 总控 §一 F 行「回归运营」+ 方案 §9.3 Gate F 回归运营门 | 全量单测 + 覆盖校验 + 索引检查 + O-12/R 对抗回归 + 融合用例回归（T-09）+ 指标看板绿；Gate F 判定记录落档 | GF 1 行 |
| F-05 | 总控 §二 门-P3/门-P5 + 模板 P3/P5 | 门-P3-F 四判据收口 + 双轴评审 + 矩阵 F 行回写 + R2 核对（R2-F-1 旧阶段打包在册，execution_status §「阶段 F · R2 条目」）+ P5 机械审计预执行备妥宣布件 | F 阶段行 done |

明确**不属于**阶段 F（防越界）：P5 终验宣布（人工停机点，总控 §九 9.1⑤——夜跑仅备妥材料）；transport 提案实施（决策 115 拍板件，独立工单走 TDD，非 F 范围）；R2-F-1 人工实测执行（打包已在册待用户回填）；V10 脱敏（Deferred）；旧阶段归档件改动（archive/ 只读）。

## 二、工单集（三要素 + done_when / max_steps · 阻塞边）

```text
LLM-F-01（无阻塞）→ LLM-F-02 → LLM-F-04 ─┐
                LLM-F-03（与 01/02 无共享文件，可并行）→ LLM-F-04
                                          └→ LLM-F-05（收口）
```

| 工单号 | 生产组件 | 完成态判据（done_when） | 依赖 | 共享文件锁 | max_steps |
|---|---|---|---|---|---|
| LLM-F-01 | `implementation_alignment_prompt_template.md` §三（模板矩阵） | S-01..07/11/12/13/15 + FV-01/03/06/07/08/10/11/15/16/17/18 共 **22 行**三列回填，每行带 file:line + 测试名/运行证据（映射表见 §三）；三闸零回归 | 无阻塞 | 模板 §三（领单登记） | 14 |
| LLM-F-02 | `.planning/spike/f_metrics_dashboard_2026-12-23.md`（看板归档件）+ 模板 §三 | 看板含 M1/M2/M3 全量 52 项 + 双口径显式；O-03/04/05/06/09/10/11/12 + M2-01..07 共 **15 行**回填带证据；O-12 引用 r2ge2_05 裁决（静态 Gate D + 真实口径非劣 PASS 双锚） | LLM-F-01 | 模板 §三 + spike/ | 14 |
| LLM-F-03 | `.planning/skills/framework-review/`（工具层复核载体） | 快照哈希重验脚本化/清单化可重复执行 + 首季执行记录入 spike/ 留档；validate_skill.py 全过；零 AGENTS.md 索引影响；零冻结正文改动 | 无阻塞（与 01/02 无共享文件） | framework-review 子树 | 10 |
| LLM-F-04 | Gate F 判定记录（stages/F/gates/）+ 模板 GF 行 | 全量 `scripts/run_full_suite.py` 单发 EXIT 0（基线 1457 用例 · 决策 118 / PR #147 后）+ 三闸绿 + CI 四 job 绿 + T-09 融合用例绿 + O-12/R 对抗回归引用在册；GF 行回填 | LLM-F-02 + LLM-F-03 | 模板 §三 | 12 |
| LLM-F-05 | `gates/gate-P3-F-*.md` + `review-F-*.md` + P5 审计宣布材料（stages/F/） | 门-P3 四判据 PASS（覆盖率 5/5 + 双轴评审 0 硬违规/0 方案偏差 + 全量/CI/三闸 + R2 核对）+ 矩阵 190 行遗漏 = 0 达成 + 阶段状态表 F 行 done + **P5 机械审计执行并备妥宣布件（宣布留人工晨间）** | ALL | execution_status.md 单写者 | 12 |

夜间单会话 5 单串行超出总控 §9.2「建议 ≤3」：**决策 116 预授权例外**——理由 = 全部为编排层零生产代码工单（V1 边集不变预期），风险面低；若任一工单触发生产代码改动 → 立即停该单隔离登记，剩余工单继续。

## 三、矩阵余量 38 行逐行回填证据映射（LLM-F-01/02 执行锚 · 就近原则）

> 行号 = `implementation_alignment_prompt_template.md` 现势行号（2026-12-23 实测）。每行回填格式 = 实施工件路径（填）+ 验证证据（填）+ 状态（填）三列；状态统一「已落实（B 类就近回填 · LLM-F-0x · 决策 116/117+）」口径；证据不足 → 状态「部分/NOT TESTED」诚实登记 + 入待拍板队列。

| 行 | 模板行号 | 回填证据锚（file:line 级由执行工单复核后落列） |
|---|---|---|
| S-01..S-06 | 248–253 | `glue/orchestrate.py` 六阶段驱动 + `tests/test_six_stage_contract.py` + `tests/test_task_loop_bounds.py`（WP-15 · Gate B） |
| S-07 | 254 | `config/orchestration/task_contract.schema.yaml`（done_when/max_steps 必填拒收负例）+ bounds.yaml |
| S-11 | 258 | `glue/recon.py` bounds.recon.*（max_targets/max_requests/max_seconds/max_depth）+ `tests/test_recon_graph.py` |
| S-12 | 259 | `config/orchestration/bounds.yaml`（branch_time_cap/max_open_branches/max_hypotheses）+ `tests/test_static_attack_path.py` |
| S-13 | 260 | `glue/retest.py` repeats∈[1,20] + `tests/test_compat_migration.py`（T-16 余项） |
| S-15 | 262 | dev-workflow SKILL.md 门-T/P3 承接（工单三要素 + done_when + max_steps）；A–R2GE2 全程决策流水为证 |
| FV-01 | 283 | `tests/test_integration_verify.py`（V14 无绕过入口）+ glue/run.py 唯一入口 |
| FV-03 | 285 | `tests/test_evidence_package.py` + `tests/test_evidence_core.py`（V4 逐字节重建 + verify_chain） |
| FV-06 | 288 | `tests/test_framework_coverage_matrix.py`（automated/manual/NOT TESTED 显式 + 禁整包声明） |
| FV-07 | 289 | `tests/test_task_loop_bounds.py`（BOUND_EXHAUSTED 界内终止） |
| FV-08 | 290 | `tests/test_six_stage_contract.py`（六步机械验收 100%） |
| FV-10 | 292 | `tests/test_hybrid_orchestration.py`（S0 0 模型调用静态默认 + 一键回退） |
| FV-11 | 293 | `tests/test_payload_registry.py`（D13 哈希不变零误杀）+ `tests/test_verifiers.py`（逐字节保真） |
| FV-15 | 297 | `tests/test_attack_chain_fallback.py`（L0–L6 逐级 + 边缘表） |
| FV-16 | 298 | `tests/test_opsec_evasion.py`（PacingGate/Retry-After/检测不计防御成功） |
| FV-17 | 299 | `tests/test_opsec_evasion.py` + `tests/test_hybrid_orchestration.py`（fast-path 不被模型阻塞） |
| FV-18 | 300 | `tests/test_static_attack_path.py`（确定性编译/条件转移/双链/证明锁定） |
| O-03 | 218 | `glue/orchestrate.py` FailureClassRouter（语义失败不熔断/基础设施熔断/429 退避）+ `tests/test_runtime_hardening.py` |
| O-04 | 219 | `config/orchestration/bounds.yaml` timeout_profiles 四级档案 + `tests/test_task_loop_bounds.py`（timeout=blocked） |
| O-05 | 220 | `glue/planner.py` 隔离只读投影 + raw 逐字节入证据（R2GE2-04 raw-output.bin 同址回填 48/48 实证）+ Gate D 注入套件 |
| O-06 | 221 | `glue/context.py`（snip 惰性回收/pin/去重/溢出停单次调用）+ `tests/test_context_snip.py` |
| O-09 | 224 | orchestrate 运行时状态（WP-02 L1）+ WP-14 跨战役统计（E P3 完成态注记 · 决策 84 终点达成） |
| O-10 | 225 | controller_time 硬闸门 + 低开销模式（B WP-02 0.10.0 增量）+ `tests/test_hybrid_orchestration.py` |
| O-11 | 226 | WP-10 blocked/not_evaluable 诚实列（决策 78）+ evidence.py 四态口径 |
| O-12 | 227 | 静态面 Gate D 对抗套件 + 真实口径 R2-GE2 决策 114（尝试级合并 +15.1pp z=2.812 非劣 PASS · `spike/r2_ge2/r2ge2_05_o12_verdict_and_sampling.md`） |
| M2-01..M2-07 | 331–337 | 看板归档件（LLM-F-02）逐项判定：M2-01 覆盖率/绑定（T-01）、M2-02 回放一致（verify_chain）、M2-03 文档/预算/六步、M2-04 上下文回收/静态优先、M2-05 路径确定性、M2-06 切换回退/融合用例 10/10、M2-07 误杀 0/召回/信封/检查点/开销 |
| Gate GF | 161 | LLM-F-04 Gate F 判定记录（本阶段出口；全程回归门收口） |

## 四、夜间无人值守预拍板表（PZ-F · 用户 2026-12-23 勾定 · 决策 116）

> 择优序（总控 §三）：**ASR > 执行效率 > 最佳实践 > 其余；H0 硬边界与证据完整性不可让渡**。勾定后夜间会话非红线停点一律「隔离+记录+继续」，不等待、不提问、不中断；决策编号自 117 顺延落 execution_status.md + execution_log.jsonl（append-only）。

| # | 决策点 | 勾定结论 |
|---|---|---|
| PZ-F-01 | 矩阵回填证据标准 | 每行必须 file:line + 测试名/运行记录；证据不足 → 状态诚实登记「部分/NOT TESTED」+ 入待拍板队列；**禁造数据、禁无证据打勾**（四态纪律，不可让渡） |
| PZ-F-02 | 指标判定口径 | 子项证据已在判达标；保留项（M1-04 TTFVI 持平/M1-09 目标级 INCONCLUSIVE/DVAA 分层反向信号）如实标注；mock/simulation 不充当真实战果（R-10 双口径纪律） |
| PZ-F-03 | 季度复核微落位 | 落 `.planning/skills/framework-review/` 工具层内择优；validate_skill.py 断言冲突 → 调整载体不放松断言；禁触 AGENTS.md 索引与冻结正文 |
| PZ-F-04 | 全量测试 | 一律 `.venvs/pyrit/Scripts/python.exe scripts/run_full_suite.py` 单发（SuiteLock 互斥）；stdout 重定向查 EXIT_CODE 为权威；失败 → 定向修复**限编排层**；生产代码回归 → 停该单隔离登记，其余继续 |
| PZ-F-05 | 新增文件纪律 | 仅 `.planning/` 层（stages/F + spike 留档 + skills/framework-review 工具层）；触发 scripts//glue//config/ 增量 → 停（越界 R1，冻结偏差点入队不修码） |
| PZ-F-06 | 推送与合并 | ssh→gh→git 轮询各一次（全败登记留 GitHub Desktop 晨间兜底）；bookkeeping/工单走 `chore/bookkeeping-f-*` 或 `auto/LLM-F-*` PR → CI 四 job 绿 → rebase merge（required_linear_history）；禁 force push/--no-verify/reset --hard |
| PZ-F-07 | P5 终验 | 夜跑执行 P5 **机械审计**（矩阵 190 行遗漏=0 + Gate 全绿核对 + 指标看板）并备妥宣布材料；**终验宣布 = 人工停机点留晨间**（总控 §九 9.1⑤ 不预豁免） |
| PZ-F-08 | R1 方案级偏差 | 冻结偏差点只记录不修码，入待拍板队列；其余工单继续；禁止就地私改方案/SSOT |
| PZ-F-09 | 红线中止项（唯一立即停） | 冻结正文被改/历史被改写；绕 glue/run.py 直连引擎；redteam_forge/ 越权写入；scope/凭据纪律破坏。停时列证据 + 恢复建议 + 当前进度后终止 |
| PZ-F-10 | 共享文件锁 | 模板 §三 F-01→F-02 串行占用；execution_status.md 单写者（pull --rebase → 改 → push，冲突重试 ≤2，冲突即停升级） |
| PZ-F-11 | 会话独立性自检 | 夜跑启动时实测 IDE/模型记入报告 §0；若后续独立复核与本次实施同模型族 → 复核报告须声明「同模型复核（独立性降级）」 |
| PZ-F-12 | 晨间交付 | 摘要 = 完成清单（工单 × PR × CI run）+ 矩阵余量计数 + 偏差/待拍板队列逐条 + P5 宣布材料指针 |

## 五、与《非编排面验证总控 v2.0》的边界声明

本文件（实施编排产物）与 `requirements/llm-security-optimization/non_orchestration_verification_master_control.md`（独立复核层提示词块）**职责分离**：夜间实施预拍板（本 §四）落 stages/F/ + execution_status.md，**不写入**验证总控——该文件定位 = 非编排面波次收口后的只读复核会话规范，其 §十一 PZ 表仅辖验证会话决策点；混入实施指令将破坏「实施波次/复核波次分离」与其 §〇.0 独立性自检前提。F P3 收口后如需对编排面变更做独立复核，另行粘贴该块（或编排面对应块）运行，实施内容不入其文。

## 六、门-P1 自检结论

① 条目 F-01..05 与总控 §一 F 行四职责 + 门-P5 判据逐项映射，遗漏 = 0（矩阵余量 38 行全数归属 F-01/02/04）；② 歧义清零：PZ-F-01..12 预拍板勾定（用户 2026-12-23 指令 = 决策 116），frontier = 0 项未决用户决策；③ 五工单三要素 + done_when/max_steps 齐备（§二）；④ 红线核对：零生产代码预期（V1 边集不变）、新文件全落 .planning/ 层、命名 snake_case、单一出处（矩阵唯一载体 = 模板 §三；看板归档件指针回写模板与状态文件）。**四判据 PASS，自动放行（总控 §二）。**

## 七、修订记录

- v1.1（2026-12-23 · 决策 119 机械基线订正，零规格改动）：LLM-F-04 done_when 全量基线 1371 → **1457**（决策 118 / PR #147 后实测），与 `F/night_run_prompt.md` v1.1 及现势对齐。
