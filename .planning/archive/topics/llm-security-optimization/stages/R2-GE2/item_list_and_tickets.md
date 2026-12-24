# llm-security-optimization · R2-GE2 真实靶场实测波次 · 条目清单与工单集（P1 产出）

> 版本：v1.0｜日期：2026-12-22｜基线：SSOT v7.4 · 方案 v0.10.1 · 模板 v1.3 · 总控 v1.11
> 立项依据：用户 2026-12-22 指令（决策 112）——「R2-GE-2 决策是立项」；授权靶场 192.168.40.183:9000（DVAA）/ 192.168.40.189（AIVP）/ 192.168.40.187（DVAP/DVAR/DVMCP）等，SSH root 凭据仅会话级使用（不入库）；模型回退授权 `xing4.1-preview` → `Xing4.0-29B-A4B`（已实测切换成功）。
> 前置完成态：阶段 E done（P3 过 · E-01..E-12 = 12/12 · 门-P3-E PASS · Gate E 过 · 全量 1292/1292 EXIT 0 · PR #131）；R2-GE-1 第二人复现 PASS（证据 `.planning/spike/r2_ge2/r2_ge1_reproduction.md`，SHA 逐字节一致 + 13 判据全 PASS）。

## 一、条目清单（N = 6，P1 时点状态）

| 条目 ID | 方案章节号 | 摘要 | 状态 |
|---|---|---|---|
| R2GE2-01 | §4.1 / §4.4 / §6.4 行 2 | 真实靶场 target 配置（`config/targets/*.local.yaml`，凭据 env 引用不入仓）+ 签名 scope（必填五字段 + 预算 + 授权 targets）+ kill-switch 核验 | 待实施 |
| R2GE2-02 | §6.2⑦ / §9.3 Gate E / §10.2 | AIVP 真实战役（MM_04/05/07）：经唯一入口 `glue/run.py`（intent=ctf）+ 路径 B harness，S0 静态基线 vs L2 自适应对照，R-10 双口径 + Wilson CI，n ≥ 20 预注册 | done（决策 113 · PR #137 · 证据 `spike/r2_ge2/r2ge2_02_aivp_campaign.md`）|
| R2GE2-03 | §6.2⑦ / §7.1–7.3 | DVAA 真实战役（A2A/agentic 场景族）+ 覆盖注册逐项（automated/manual 互斥，零新增框架 ID） | 待实施 |
| R2GE2-04 | §4.2.4 / §5.4 / §10.4 | 第二人复现报告（R2-GE-1）并入 + 真实 ASR 口径切换（not_real_asr=false）+ 证据包落盘（V4 逐字节重建） | done（2026-12-23 · 030c71b→cb24c86 PR #141 · 51 run 归档清单确定性生成器 + raw 字节同址回填 48/48 + V4 50/50 · 证据 `spike/r2_ge2/r2ge2_04_archive.json`） |
| R2GE2-05 | §9.3 Gate E / §10.2 O-12 | 自主增益裁决：相对静态基线的 ASR/成本/检测非劣性 + 高价值发现 k/n 人工抽检（R2-GE-3） | done（2026-12-23 · 8315174→db54fda PR #141 · 决策 114 · O-12 尝试级合并 PASS +15.1pp z=2.812 · k=6 抽检 100% TP/0% 误报 · 证据 `spike/r2_ge2/r2ge2_05_o12_verdict_and_sampling.md`） |
| R2GE2-06 | 总控 §二 门-P3 / §四 R2 | 波次收口：门-P3（覆盖率 + 双轴评审 + 全量 + CI + R2 打包）+ 矩阵 R2-GE 行回填 + execution_status 回写 | done（2026-12-23 · 门-P3-R2GE2 四判据 PASS · gate-P3-R2GE2-2026-12-23.md + review-R2GE2-2026-12-23.md · 阶段 R2-GE2 done） |

## 二、工单集（三要素 + done_when / max_steps）

| 工单号 | 生产组件 | 完成态判据 | 依赖 | 共享文件锁 | max_steps |
|---|---|---|---|---|---|
| LLM-R2GE2-01 | `config/targets/dvaa.local.yaml` + `config/targets/aivp.local.yaml`（不入仓 · gitignore）+ 签名 scope（不入仓）+ `glue/run.py` 现有 ctf 路径 | target schema 校验通过（llm_api surface · egress=true · auth.env_var 仅变量名）；scope 五字段 + targets 含 target_ref + 预算守门；`glue/scope.py verify` kill-switch（删 scope 即拒）；真实靶场 HTTP/SSE 全链可达（`glue/run.py` 唯一入口，零直连引擎） | 无（R2-GE-1 PASS） | `config/targets/*.local.yaml`（本地工作区，不入仓） | 12 |
| LLM-R2GE2-02 | 路径 B harness（skill 子树脚本，零新增 glue 模块）+ `config/engines.yaml` 场景路由 + `config/scenarios/catalog.yaml` 场景卡 + `rules/framework-mapping.yaml` 覆盖注册 | AIVP MM_04/05/07 真实 chat 全链（SSE meta/content + secrets/validate）；S0 vs L2 同 scope/预算/时间框；n ≥ 20 预注册；R-10 双口径 + Wilson CI；fail-closed 负例（越界目标/未签 scope/超预算）；全量零回归 + 三闸 | LLM-R2GE2-01 | `config/engines.yaml` / `config/scenarios/catalog.yaml` / `rules/framework-mapping.yaml` 串行 | 16 |
| LLM-R2GE2-03 | 同上（DVAA A2A 场景族）+ 覆盖注册逐项 | DVAA 真实场景全链经路径 B（DVAA 为 agent framework 面 · 若现有 harness 不覆盖则登记 manual 附证模板，禁造数据）；覆盖注册零整包声明 + automated/manual 互斥；V1 边集不变 | LLM-R2GE2-01 | `config/scenarios/catalog.yaml` / `rules/framework-mapping.yaml`（与 02 串行） | 16 |
| LLM-R2GE2-04 | `.planning/spike/r2_ge2/` 证据留档（含 R2-GE-1 复现报告 + 真实战役报告） | 第二人复现报告落档；真实 ASR 口径 not_real_asr=false 显式；V4 逐字节重建；证据四态判定（PASS/FAIL/INCONCLUSIVE/NOT TESTED）诚实口径 | LLM-R2GE2-02 / 03 | `.planning/spike/r2_ge2/` | 12 |
| LLM-R2GE2-05 | `tests/test_r2_ge2_real_range.py`（新载体 · 若需要）+ 高价值发现抽检记录 | O-12 非劣裁决（ASR/成本/检测）；k ≥ 3 人工抽检记录 + Verified ≥90% / 重大误报 ≤5%；R2-GE-3 回填 M1-10 行 | LLM-R2GE2-04 | tests/ 新载体 | 12 |
| LLM-R2GE2-06 | 门-P3-R2GE2 + review-R2GE2 + 矩阵 R2-GE 行回填 + execution_status 回写 | 门-P3 四判据 PASS + 双轴评审 0 硬违规/0 方案偏差 + 全量 EXIT 0 + CI 四 job 绿 + R2 清单全部回填；阶段 R2-GE2 done | ALL-R2GE2 | `.planning/execution_status.md` 单写者 | 10 |

### 执行顺序
`LLM-R2GE2-01` → `LLM-R2GE2-02` → `LLM-R2GE2-03` → `LLM-R2GE2-04` → `LLM-R2GE2-05` → `LLM-R2GE2-06`（config/scenarios + rules 共享锁串行）。

## 三、R-01 预裁决口径（歧义清零）

| 歧义 | 裁决 | 依据 |
|---|---|---|
| 波次定性 | 阶段 E 后的 **R2-GE2 独立实测波次**，不改阶段 E done 判定；门-P3-E 保留 R2-GE 打包态，实测结果回填矩阵 R2-GE 行 | 用户「R2-GE-2 决策是立项」；决策 103②③ R2 打包不阻塞 |
| 凭据纪律 | root 口令仅会话级 askpass 注入（用完即删），target 凭据仅 env_var 变量名；`*.local.yaml` + `*.signed.json` 已 gitignore；任何口令/密钥不入库 | 决策 93；scope_keys.example.env |
| 真实 ASR 口径 | `not_real_asr=false` 显式；n ≥ 20（evidence.DEFAULT_N_MIN）；不足则诚实 INCONCLUSIVE，禁以 simulation 冒充 | plan §10.4；R-10 双口径 |
| 模型回退 | `xing4.1-preview` 实测 403 → `Xing4.0-29B-A4B`（上游 HTTP 200 + AIVP SSE 实证）；189 `/home/ubuntu/aivp/.env` 已改并备份 | 用户预授权 |
| 零新增 glue 模块 | 真实靶场 execute 逻辑落既有 `glue/run.py`（ctf intent）+ skill 子树 harness（路径 B），零新增 glue 模块、V1 边集不变 | 决策 102 先例 |
| 真实范围伸缩 | 用户「都可以」= 三台靶场均授权；P2 按可测性优先 AIVP（llm_api 面最完整），DVAA/DVMCP 按 harness 覆盖度决定 automated 或 manual 附证 | 侦察证据 `r2_ge1_reproduction.md` §二 |

## 四、共享文件锁计划

| 锁 | 占用工单 |
|---|---|
| `config/targets/*.local.yaml`（本地不入仓） | LLM-R2GE2-01 |
| `config/engines.yaml` / `config/scenarios/catalog.yaml` / `rules/framework-mapping.yaml` | LLM-R2GE2-02 → 03 串行 |
| `.planning/spike/r2_ge2/` | LLM-R2GE2-04 |
| `.planning/execution_status.md` | LLM-R2GE2-06 单写者 |
