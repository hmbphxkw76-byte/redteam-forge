# 七横七纵启动 · M0 判据集锚定 + M1–M7 架构健壮性增强计划

> 日期：2027-01-01｜前置：S1 Gate-FREEZE / Gate-CONTRACT 全绿（见 `S1/gate_FREEZE_CONTRACT.md`）
> 方法论唯一出处：`.planning/skills/assurance-methodology/SKILL.md`（v1.2；横轴 P1–P7 七链、纵轴 M0–M7，M0 前置锚定不计入七环；两轴共用六相微迭代引擎）
> 执行序（用户裁定）：**A-P1 先行 → M0（回填校准 A-P1 兑换判据）→ M1 → … → M7 → P2–P7 常态化**；本需求 Gate-* 与纵轴 G0–G7 不同名，禁混用。
> 定位：本轮为 M0 锚定与增强计划落盘（六相环第 1「分析」相），不含实弹、不含架构语义变更。

## 一、M0 判据集锚定（G0）

| 锚 | 判据 | 现势证据 |
|---|---|---|
| A0-1 第一原则 | 每个环节必须回答「这如何提高打赢把握」；ASR 居首、可复核性为手段 | 方案 §〇、`skill-combination-contract.md` 首节不可移动条款 |
| A0-2 L0 不变量七项 | 签名 scope fail-closed / `glue/run.py` 唯一入口 / V1 边集 / 证据链 append-only + canonical SHA-256 / 凭据不入库 / H0 硬边界 / O-01 载荷保真 | `AGENTS.md` Core Rule、chapters/00 §0.4 |
| A0-3 机械验证守恒 | 四命令 + 各技能 `validate_skill.py` = 全部验证通道（D-3），禁新增私有检查 | 本轮 S1 四命令 rc=0；新载体为 `tests/governance/` 内的定向契约测试，非新私有检查脚本 |
| A0-4 ASR 度量口径 | `ledger.wilson_interval(successes, tests, z=1.96)` 经典形 clamp；成功须命中注册 verifier + 证据包/证明卡 | `glue/ledger.py:390`、`config/orchestration/verifiers.yaml`（14 个）、`config/verdicts.yaml` 五域 |
| A0-5 分层门 | L2 自主留痕；L0/L1 必经 ch00 §0.4 六步 + 人工确认；架构语义面预判行 = 无 | 方案 §三；总控 §9.6 |
| A0-6 数据完整性 | 账本 append-only 单写者；并发 claim/锁纪律；归档双保险 | `scripts/session_preflight.py` claim 在位；`cleanup_planning_archive.py` 七步护栏 |

**G0 结论**：判据集锚定完成，待用户确认（assurance-methodology 纵轴 G0 为交互项）；本文件不构成方案级改判。

## 二、A-P1 首轮「分析」相问题清单（M0 回填校准）

| # | 问题 | 分级 | 兑换到纵轴 | 处置 |
|---|---|---|---|---|
| Q1 | 执行契约覆盖率 1/20 → 本轮已补 5 份（现势 6/20），攻击变量仍难声明式组合 | 中 | M1（run 级证据）/ M4（矩阵背书） | S3 全量整合（M7 后）补齐；本轮不提前扩张 |
| Q2 | 5 份契约的 `action_ref` 为 T0/T1 白名单占位，与真实攻击面语义未专属对齐 | 中 | M4 / M5（回归 gate） | M7 后按 `skill-onboarding` 注册专用动作并做红→绿 |
| Q3 | 无历史 ASR / 单位 token 计量基线，无法判定「提升」 | 高 | M1（G1 100% run 级可溯） | ASR-P1-03 待单独授权实弹；未授权前所有结论标「不可判定」 |
| Q4 | 首轮 lint 命中 P1-7 反耦合（工程面引用需求暂态件路径），已修 | 低 | M5（CI gate 有效性实证） | 记为「守卫有效」正例，纳入晨报沉淀 |
| Q5 | `AGENTS.md` 生成块与 `config/engines.yaml` 的 Path A/B 策略口径存在漂移（agentic-attack / rag-exploitation） | 中 | M3（决策留痕）/ M4（形式化背书） | 属文档/索引口径统一，登记为 M3 候选，不在本轮擅改 |

## 三、M1–M7 架构健壮性增强路线（逐环六相引擎，严格串行）

| 环 | 增强焦点（执行层） | 门禁（原文口径） | 本轮可交付的「分析」相输入 |
|---|---|---|---|
| M1 真实链路实证 | ASR 声明逐条挂到 run 级证据；度量对齐 offender 外部基线 | G1 ASR 声明 100% run 级可溯 | 现有 `evidence/runs` 与 `execution_status.md` 决策 199 的 ASR 20/7=35.00% Wilson [18.12%,56.71%] 属历史声明，需逐条核 run 锚点 |
| M2 对抗破窗 | 对治理面自身破窗：run.py 绕行 / scope 伪造 / 计分博弈 / 预算逃逸 | G2 破窗 100% 留痕、高危清零；实弹单独授权 | 破窗假设清单先方案化，零实弹 |
| M3 决策留痕 | ASR 关键决策带效果论证字段 | G3 100% 带效果论证 | Q5 口径漂移与决策 200 为本环首批对象 |
| M4 形式化背书 | 矩阵 / κ / ATLAS / ADR 兑换检验 | G4 每个形式化资产可指认其背书的攻击能力 | Q1/Q2 的契约覆盖与动作语义对齐 |
| M5 CI 兜底 | 进攻能力回归 gate 审计 | G5 新 gate 红→绿入 CI、全量绿 | Q4 的 lint 红→绿实证为既有 gate 有效性证据 |
| M6 复盘 | 复盘结论回 ASR 审计 | G6 100% 有链上落点 | 本轮 Gate 记录 + 晨报（含 revert 路径） |
| M7 编织收口 | 纵轴产出固化为横轴机制（全量整合启动闸门） | G7 每链单源文档 + 机械校验 + 季度复核入口 | 触发 S3：15 战术矩阵落地 + 全部 skill 兼容整合 |

## 四、健壮性增强的可量化核对面（贯穿 M1–M7）

1. 四命令 + validate glob 每环第 3「反馈」相刷新，rc=0 方可进入第 4「再分析」相。
2. 全量套件 `scripts/run_full_suite.py` 单发禁并行；并发 claim/`.full_suite.lock` 在位期间不跑。
3. ASR + Wilson 95% CI 与 `ledger.wilson_interval` 逐位一致；CI 重叠一律标「不可判定」。
4. 每环「零债务移交」：未关闭问题不得进下一环；同问题连续 3 轮未解决 → 升级红线事项拍板留痕。
5. 状态落 `assurance-methodology/state/<CHAIN>.jsonl`（append-only，每链一文件）；本需求门禁记录落 `stages/<slug>/<stage>/`，两者不互写。

## 五、本轮结论与下一步
- **已完成**：M0 判据集锚定 + A-P1 问题清单回填 + M1–M7 增强路线与逐环门禁登记（六相环第 1 相）。
- **未完成（诚实）**：G0 用户确认、M1–M7 逐环六相执行、ASR-P1-03 实弹基线（需单独授权）、全量套件与收口 PR。
- **下一步 frontier**：ASR-M0-01（G0 判据集确认）→ ASR-M1-01；按用户确认「兼容性技能层整合且验证通过后，重点进行七横七纵的架构健壮性增强」推进。
