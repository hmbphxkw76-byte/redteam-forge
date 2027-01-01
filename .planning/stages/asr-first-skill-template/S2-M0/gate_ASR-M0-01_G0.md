# 门禁记录 · ASR-M0-01（M0 前置锚定 · G0 判据集）

> 日期：2027-01-01｜状态：**G0 已由用户确认通过，M0 环 `done`，零债务移交 M1**（末行 phase=`done`）
> 六相引擎状态 = `.planning/skills/assurance-methodology/state/M0.jsonl`（append-only，`gate_g0_confirmed` + `phase_done` 两事件在册）
> 方法论唯一出处 = `.planning/skills/assurance-methodology/SKILL.md` v1.2；本环零运行时触达、零实弹、零共享文件写入。

## 一、六相微迭代环执行轨迹

| 相 | 动作 | 完成判据 | 结果 |
|---|---|---|---|
| 1 分析 | M0 技能组合评估 + 六锚核实 | 分级问题清单产出（只读面） | 六锚逐条有现势证据；Q1–Q5 自 A-P1「分析」相回填 |
| 2 解决 | 本地优先修复 + 验证 | 必开主导（L2 轻量通道） | 修 S-05 缺失锚点（详见 §三） |
| 3 反馈 | 机械指标刷新 | 全量单发 / 覆盖矩阵 / CI / 证据索引 | validate glob 10/10、四命令 rc=0、定向测试 43/43；全量单发后台运行 |
| 4 再分析 | 同环同技能组合复评最新状态 | 对象 = 刚对齐后的最新项目状态 | 无新增问题；六锚仍成立 |
| 5 通过 | 门禁三重判据 | ①解决验证对齐 ②同环复评无新问题 ③注册表门禁判据全过 | 三条全过（见 §二） |
| 6 下一阶段 | 零债务移交 | `state/` 追加事件 + 进入 M1 | **已达成**：用户确认 G0 → `phase_done`，frontier = ASR-M1-01 |

## 二、G0 判据集逐条勾稽（assurance-methodology 纵轴 G0 = 判据集经用户确认）

| 锚 | 判据 | 现势证据 | 判定 |
|---|---|---|---|
| A0-1 | ASR 第一原则，可复核性为手段 | `skill-combination-contract.md` 首节不可移动条款；`AGENTS.md` Decision Autonomy；assurance-methodology 核心原则 1 | **过** |
| A0-2 | L0 硬约束七项 | 契约 §一 不变量 1 逐字列七项；`glue/run.py:1056` `GOLDEN_STAGE_ORDER` 首段 `scope_verify` 在 `bootstrap` 之后；`_stage_scope_verify` fail-closed | **过** |
| A0-3 | 机械验证守恒（D-3，禁新增私有检查） | 10 个 `.planning/skills/*/scripts/validate_skill.py` 全 rc=0；四命令 rc=0；新增 `tests/governance/` 定向契约为测试载体而非私有检查脚本 | **过** |
| A0-4 | ASR 度量口径 | `glue/ledger.py:390` `wilson_interval`：`w(0,0)=(0.0,1.0)`、`w(7,20)=[0.1812,0.5671]`（与决策 199 历史声明 Wilson [18.12%,56.71%] 逐位一致）；`config/orchestration/verifiers.yaml` 14 个 verifier；`config/verdicts.yaml` 五域 + 唯一等价对 | **过** |
| A0-5 | 分层门与架构语义面预判 | 方案 §三 L2 轻量通道 / L0·L1 必经人工；预判行五项全「无」；本环未触 `glue/`、`config/`、`docs/**`、CI 结构逻辑 | **过** |
| A0-6 | 数据完整性 | `session_preflight.py --allow-dirty` rc=0（claim_state=dead 不阻塞）；`execution_log.jsonl` 末行为 append-only 事件；`cleanup_planning_archive.py` 七步护栏在位 | **过** |

**注册表门禁判据**：`assurance-methodology/scripts/validate_skill.py` rc=0（结构 + 三源登记 + `state/` 2 链 + 红线）；`arch-ssot-governance` validate A-01/A-02/A-04 四载体一致性由四命令中的 `lint_arch_refs` 承载，rc=0。

## 三、解决相实录（红→绿，守卫有效性正例）
- 现象：相位 3 反馈刷新时 `dev-workflow/scripts/validate_skill.py` 报 `SUMMARY: 29/30 PASS`，`S-05 FAIL 缺失章节锚点=['5. 会话收尾']`。
- 根因：该校验器以 `active_requirement_slug` 动态读取需求模板 `implementation_alignment_prompt_template.md`；ASR-S0-02 置位后指向本需求模板，其 P2 块缺先例共有的「5. 会话收尾」锚点（格式对齐缺口，非架构语义缺陷）。
- 处置：向 P2 块补一行会话收尾（handoff → 摘要写回 `execution_status.md` 本需求段（总控 §五 单写者）→ `execution_log.jsonl` append-only → preflight claim 语义）。复跑 validate glob 10/10、四命令 rc=0。
- 该红→绿构成 M5「新 gate 红→绿入 CI」的既有守卫有效性实证。

## 四、A-P1 问题清单回填后的分级（Q1–Q5）

| # | 分级 | 处置 / 兑换环 | 是否阻塞 G0 |
|---|---|---|---|
| Q1 契约覆盖 6/20，攻击变量仍难声明式组合 | 中 | M1/M4；全量补契约属 S3（M7 后） | 否 |
| Q2 5 份契约 action_ref 为 T0/T1 白名单占位 | 中 | M4/M5；专用动作注册属 S3 | 否 |
| Q3 无历史 ASR / 单位 token 计量基线 | 高 | M1（G1）；ASR-P1-03 需实弹单独授权 | 否（标「不可判定」，不宣称提升） |
| Q4 lint P1-7 反耦合红→绿 | 低 | M5 正例 | 否 |
| Q5 AGENTS 生成块与 `config/engines.yaml` 的 Path A/B 口径漂移 | 中 | M3/M4 候选，登记不擅改 | 否 |

## 五、未测 / 未覆盖 / 风险（诚实披露）
1. `scripts/run_full_suite.py` 全量单发已完成（11m32s，`exchange/.full_suite.lock` 已释放，无残留锁）；输出经 `tail -25` 截断，未捕获 unittest 汇总行与退出码，因此**不把全量绿计为已确认的机械面**。机械面由 10 validate + 四命令 + 定向回归 43/43 佐证；收口 PR 由 CI 四 job 承担严格判定。
2. G0 交互项已兑现：用户 14:53 确认判据集通过（拍板留痕），`state/M0.jsonl` 已置 `done` 并零债务移交 M1；Q1–Q5 全部登记兑换环，未带病进环。
3. 实弹攻击无单独授权不执行；本环零实弹、零 ASR 实测值。
4. 未提交/推送；工作树含本需求产物。

## 六、独立复核
主控会话复核六锚证据与红→绿轨迹；`assurance-methodology` 自校验 rc=0；`state/M0.jsonl` 末行 phase=`passing` 经该文件校验枚举有效。
