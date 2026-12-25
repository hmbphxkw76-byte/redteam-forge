# llm-security-optimization · R2-GE3 真实靶场扩充波次（M1-01/M1-09 目标级 n≥20 正式验收）· 条目清单与工单集（P1 产出）

> 版本：v1.0｜日期：2026-12-24｜基线：SSOT v7.4 · 方案 v0.10.1 · 模板 v1.3 · 总控 v1.11
> 立项依据：用户 2026-12-24 指令（决策 129）——「确认。对齐最佳实践和高攻击成功率目标，进行决策和择优执行」；择优序 ASR > 执行效率 > 最佳实践（总控 §三）下，M1-09 目标级 n≥20 正式验收 = 唯一未决的攻击成功率主口径验收项（O-12 尝试级已 PASS +15.1pp z=2.812 · 目标级 n 不足 INCONCLUSIVE · 看板 §五保留项 2）。
> 波次 ID 消歧：本波次 **R2-GE3** 与已关闭条目 R2-GE-3（k/n 人工抽检 · 已在 R2-GE2 波次内完成 · 决策 114）无涉；命名沿用「R2-GE<n> = 第 n 个真实靶场波次」序列。
> 前置完成态：阶段 F done（决策 127 · 门-P3-F PASS）；R2-GE2 波次 done（48 live run · O-12 尝试级合并 PASS）；transport 契约实施 done（决策 115 · W1–W6 · 实弹冒烟 3/8 recorded）。

## 一、条目清单（N = 5，遗漏 = 0 对照波次目标：目标级正式验收 + transport 实战化全程使用）

| 条目 ID | 方案章节号 | 摘要 | 状态 |
|---|---|---|---|
| R2GE3-01 | §4.1 / §4.4 / 总控 §四 R2 | 环境预检（无实弹）：端点事实核验 + TCP 连通性 + 签名 scope 机制在位（`glue/scope.py::sign_scope` HMAC + `config/scope_keys.env`）+ transport 注册表加载器 fail-closed 干跑 → GO/NO-GO | done（2026-12-24 · 决策 130 · **NO-GO：双靶 6 端口 TCP 超时** · 证据 `spike/r2_ge3/r2ge3_01_preflight.md`） |
| R2GE3-02 | §6.2⑦ / §10.2 | AIVP 目标级扩充战役：S0/L2 对照 · transport 路径全程 · 目标级 n≥20/arm（池化预注册 · PZ-GE3-01）· 双口径证据落盘 | 待实施（环境门阻塞） |
| R2GE3-03 | §6.2⑦ / §7.1–7.3 | DVAA 目标级扩充战役：同协议（OpenA2A 21 agents 目标面枚举）· 覆盖注册逐项零新增框架 ID | 待实施（环境门阻塞） |
| R2GE3-04 | §9.3 Gate E / §10.2 O-12 | 合并统计 + 正式裁决：M1-01/M1-09 目标级 z 检验 + 非劣 + 成本/检测不劣化；k/n 抽检延续（R2-GE-3 口径 k≥6） | 待实施（←02+03） |
| R2GE3-05 | 总控 §二 门-P3 / §四 R2 | 波次收口：门-P3-R2GE3 + 看板/矩阵 O-12/M1 行真实口径更新 + execution_status 回写 | 待实施 |

## 二、工单集（三要素 + done_when / max_steps）

| 工单号 | 生产组件 | 完成态判据（done_when） | 依赖 | 共享文件锁 | max_steps |
|---|---|---|---|---|---|
| R2GE3-01 | `spike/r2_ge3/r2ge3_01_preflight.md` | 四项预检留证（端点事实 / TCP 连通 / scope 机制在位 / transport 加载干跑）+ GO/NO-GO 判定 + NO-GO 时恢复路径列明；零实弹 | 无 | execution_status 单写者 | 8 |
| R2GE3-02 | `spike/r2_ge3/r2ge3_02_aivp_campaign.md` | 目标级 n≥20/arm（池化口径）run 记录全量落盘（V4 哈希链）+ attempt/target 双口径统计 + not_real_asr=false · transport error → not_evaluable；**开工前复跑预检必须 GO**（PZ-GE3-06） | R2GE3-01=GO | spike/r2_ge3 | 14 |
| R2GE3-03 | `spike/r2_ge3/r2ge3_03_dvaa_campaign.md` | 同 R2GE3-02 口径（DVAA 面）+ 覆盖注册核对（零新增框架 ID · automated/manual 互斥） | R2GE3-01=GO | spike/r2_ge3 | 14 |
| R2GE3-04 | `spike/r2_ge3/r2ge3_04_verdict.md` | 目标级正式裁决落档（z 检验 + Wilson CI + 非劣 + 成本/检测对照）+ 抽检 k≥6 延续 + n<20 时诚实 INCONCLUSIVE 不造数据 | 02+03 | spike/r2_ge3 | 10 |
| R2GE3-05 | gates/gate-P3-R2GE3-*.md + review-R2GE3-*.md | 门-P3 四判据 PASS + 双轴评审 + 看板/矩阵更新 + 状态表回写 | 04 | execution_status 单写者 | 12 |

## 三、预拍板表（PZ-GE3 · 决策 129 用户授权「择优执行」下自裁 · 先例 = 决策 112/116）

| # | 决策点 | 勾定结论 |
|---|---|---|
| PZ-GE3-01 | 预注册统计口径 | 目标级主口径 = 每 arm n≥20（两平台池化允许 · 沿 r2ge2_05 §一先例）；判据 = 目标级 ASR 增益 +≥15pp 或非劣（z_NI(−15pp)）+ 成本/检测不劣化；尝试级延续 R2GE2 判据；禁请求级虚高 |
| PZ-GE3-02 | 诚实口径 | not_real_asr=false 全程；transport error → not_evaluable（O-11）不计攻击失败/防御成功；失败分类按 bounds.yaml failure_classification 单一出处 |
| PZ-GE3-03 | 执行路径 | 全程 glue/run.py 唯一入口 + transport 路径（决策 115 W1–W6 已实施 · scope transport 段校验 fail-closed）；S0/L2 双引擎条目复用 R2GE2-02 机制（path_b 双条目 + strategy 占位符 · engines.yaml 零新增） |
| PZ-GE3-04 | 预算 | 每 run timebox 120s（SSOT 三处同步）+ 每目标 ≤6 攻击尝试 ≤3 轮（沿 R2GE2-02 实测纪律）；波次上限 ≈ 84 runs（2 平台 × 2 arm × 21 目标）；全量测试单发纪律不变 |
| PZ-GE3-05 | 凭据 | env_var 引用 + 三 gitignore 在位（*.local.yaml / *.signed.json / scope_keys.env）；scope 签名 fail-closed（HMAC · key 不入库不打印）；kill-switch 随时生效 |
| PZ-GE3-06 | 环境 GO 闸门 | R2GE3-02/03 开工前必须复跑预检四项且 GO；环境未 GO → 诚实 skip 登记（不计战果 · 不阻塞其余编排面工作）——W4 `_env_ready` 先例 |
| PZ-GE3-07 | 流程 | 单工单接力（决策 120）· execution_status.md 单写者（pull --rebase → 改 → push 冲突重试 ≤2）· ssh→gh→git 推送轮询 · PR → CI 四 job → rebase merge · 禁 force push/--no-verify/reset --hard |
| PZ-GE3-08 | 红线中止（唯一立即停） | 绕 glue/run.py 直连引擎 / scope·凭据纪律破坏 / 冻结正文·历史改写 / redteam_forge/ 越权写入——停时列证据 + 恢复建议 + 进度后终止 |
| PZ-GE3-09 | L3 不启用 | 波次仅 S0/L2 对照（与 O-12 协议一致）；M1-13/14/15 保持 NOT TESTED 诚实登记（L3 启用需签名信封 + 用户专项授权，不在本波次择优范围） |

## 四、门-P1 自检结论

① 条目 R2GE3-01..05 与波次目标（目标级正式验收 + transport 实战化）逐项映射，遗漏 = 0；② 歧义清零：PZ-GE3-01..09 勾定（用户决策 129 授权 · frontier = 0 项未决用户决策）；③ 五工单三要素 + done_when + max_steps 齐备（§二）；④ 红线核对：零生产代码预期（复用既有 harness/engines/transport 配置 · V1 边集不变）· 新文件仅 .planning 层（stages/R2-GE3 + spike/r2_ge3）· 命名 snake_case · 凭据不入库。**四判据 PASS，自动放行（总控 §二）。**
