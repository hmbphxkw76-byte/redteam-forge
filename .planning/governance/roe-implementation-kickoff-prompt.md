# ROE 实施启动提示词（roe-implementation · 新会话直接拷贝执行）

> 本文件为启动模板（2026-12-30 生成）。规格唯一出处 = `.planning/governance/roe-design-v0.1.md`（v1.3 评审定稿）。
> 拍板状态：scope schema 变更（roe_digest + 派生器 + local.yaml 值段渲染 + 注入闸 + 预飞 + 续跑语义）已获用户批准（2026-12-30），**不得重复询问**。
> 以下「——」分隔线之后的部分为可直接拷贝到新会话的完整提示词。

---

【ROE 实施启动 · roe-implementation · 按①②③并行推进】

① 目标与意图（含隐含需求）
按已评审定稿的 ROE 设计方案 v1.3 完成实施落地：以 requirement-bootstrap 立项需求 `roe-implementation`，以 dev-workflow 状态机推进 P0–P3 全部落地并验收。实施全程优先应用本项目本地技能组合（requirement-bootstrap → skill-onboarding → dev-workflow，架构面由 arch-ssot-governance 把关），与设计方案逐节对齐、语义不得弱化。最终达成设计目标——ROE 签署后执行路径零人工（仅 G0 全量确认一次 + G4 S2 异常路径）。隐含需求：数据完整性优先（禁强推、禁丢提交、禁破坏历史）、证据驱动（每步带可验证证据）、收尾 commit-and-push 并提交带证据报告。

② 范围与边界（in-scope / out-of-scope）
in-scope：
1. requirement-bootstrap 立项（需求 slug = roe-implementation；规格输入 = ROE v1.3 设计文档；设计文档 §8 的 P0–P3 验收列逐条拆解为工单队列；环节门写进需求总控）；
2. P0 文档层+技能层：ROE-M 总纲 + ROE-I 模板（T1–T7 空表）定稿于 .planning/governance/；roe-authoring 技能创建（skill-onboarding 全流程：S-EX-3 分级定位 + 命名预检 + 三件登记 + 索引回填 + validate 断言）；缺口检测/完整性机检脚本；
3. P1 scope/run.py 集成：ROE-I → scope payload 派生器（T1↔包络 / T2↔transport / T4↔budget 逐字段断言）+ config/targets/*.local.yaml 值段渲染器 + 注入闸（注入值 ∉ 已签包络即拒）+ 预飞探测（单目标不可达跳过该目标继续、全部不可达才中止）+ 续跑不重确认语义 + roe_digest 签名体扩展 + G0/G1；含现存 6 个 local.yaml（aivp/dvaa/dvmcp_02/dvmcp_14/dvmcp_15/adlab_dc01）一次性迁移零差异用例；
4. P2 G2/G3/G4：行动前分类器（仅查禁止侧）+ 命中处置流（S1 全停 / S2 警告+默认拒绝+逐次确认 / S3 结项核查；超时收敛到拒绝；unattended 延迟决策队列）+ 周期重签与红线重注入（阶段转换必查 + 每 20 步，规范渲染器生成）；
5. P3 G4/G5：违规事件 schema、门接入、D-04 结项核查脚本、结项报告 ASR 度量（O-12 尝试级口径）；
6. 每工单 V 项 TDD 红→绿两笔提交 + 收口 PR（rebase merge；merge 前查 checks 存在 + main==PR base）+ 门-T/门-P3 + execution_status.md 单写者回写 + execution_log append-only。
out-of-scope：
- 真实攻击执行与实弹靶场操作（本需求仅实施机制，不开打）；
- docs/**、根契约、策略 JSON 的直接修改（确需触及走 arch-ssot-governance 变更控制）；
- .agents/skills/ 20 个攻击技能目录变更；
- 任何绕过 run.py 直连 pyrit_scan/引擎 CLI 的实现、文档或命令；
- 超出设计文档 v1.3 语义范围的新功能。

③ 输入、前提与约束（逐字保真）
- 规格唯一出处 = `.planning/governance/roe-design-v0.1.md`（v1.3 评审定稿）：三层危害分级 S1/S2/S3、注入闸、延迟决策队列、预飞粒度、续跑不重确认、残余人工触点四项——语义逐字保真，禁止凭记忆复述替代原文；
- 已拍板项（2026-12-30）：scope schema 变更（roe_digest + 派生器 + local.yaml 值段渲染 + 注入闸 + 预飞 + 续跑语义）——已批准，无需再次确认；
- 环境约束：Python 3.11+；pyrit==1.2.1 仅装 .venvs/pyrit；全量测试一律 `.venvs/pyrit/Scripts/python.exe scripts/run_full_suite.py` 单发禁并行；直跑 discover 须 env 摘除 CODEBUDDY_SAFE_DELETE_BULK_STATE_DIR 与 CODEBUDDY_TOOL_CALL_ID；
- 凭据纪律：凭据不入库不入证据；T1 auth 段仅登记 env_ref 变量名；真实凭据零出现；
- 交互协议：AGENTS.md 默认提示词润色 + 唤醒词白名单（必清/白班/夜验/必核/必优/必开/必保）生效；**超出已拍板范围的新架构级变更（SSOT 升版、V1 边集、glue 语义新增、ADR 级阈值等）必须逐项 AskUserQuestion 拍板留痕，不得自行放行**；
- 规划产物仅落 .planning/；外部技能槽位纪律：原文优先、一次一份、禁复制进仓库。

④ 执行步骤与依赖顺序
1. requirement-bootstrap 立项 roe-implementation（规格输入挂 ROE v1.3；§8 P0–P3 验收列 → 工单拆解；环节门写进需求总控）；
2. P0（立项完成后即可启动，与后续工单无共享文件重叠时按 R-02 并发）：skill-onboarding 创建 roe-authoring（四相规范 SKILL.md）∥ ROE-M/ROE-I 模板定稿 ∥ 机检脚本（缺口检测 fail-closed 用例 + 单源双形态 digest 一致性用例）；
3. P1：派生器 + local.yaml 值段渲染 + 注入闸 + roe_digest + G0/G1 + 迁移用例（TDD 红→绿）；
4. P2：G2/G3/G4 分级处置流 + 延迟决策队列 + 周期重签重注入（TDD 红→绿）；
5. P3：违规事件 schema + 门接入 + D-04 核查脚本 + ASR 度量（TDD 红→绿）；
6. 每阶段：收口 PR → CI 四 job 绿 → rebase merge → 门-P3 判定 → execution_status.md / execution_log.jsonl 回写 → bookkeeping 分支收尾。

⑤ 实施标准与质量要求
- 逐节对齐设计文档 v1.3（§1–§10）：S1 不可豁免、默认拒绝、注入闸、延迟决策队列、预飞粒度、续跑不重确认等语义不得弱化或改写；
- fail-closed 全链；QA-B-06 类 mock 不豁免纪律；
- 命名过 10 硬规则（目录名 = frontmatter name = 引用名；发布面小写 snake_case）；
- 完成声明三件套：判据逐条勾稽 / 未测与风险清单（为空也显式写「无」+理由）/ 独立复核；禁止无证据自评宣布完成；
- 每步产出可验证证据（测试输出、CI run、文件路径与行号）。

⑥ 验收标准与校验方法（可量化、可核对）
- 门-T：CI 四 job 全绿；全量套件单发 EXIT 0 零回归；
- 设计文档 §8 三行验收列逐条用例全绿——P0：模板字段完整性机检 + 缺口检测 fail-closed 用例（未声明禁止项 → 告警+追问+确认前不继续）+ 双形态 digest 一致性；P1：派生一致性断言 / 加载再校验 / 注入闸 fail-closed（值∉包络即拒）/ 迁移零差异 / 预飞 fail-closed / resume 不重确认 / env 缺失拒跑 / 无 ROE 拒跑 + 未获全量确认拒跑 / 确认后派生→断言→签名零人工步骤断言；P2：命中即警告且默认拒绝 / 超时默认拒绝 / S2 逐次确认+留痕 / S1 直接全停（含 D-05/06 无临时允许路径断言）/ 重复触碰升级 / 允许项直通 / 误报率基线；P3：违规→隔离→日志→门全链路；
- roe-authoring validate 断言通过 + 三件登记核对（README §7.1 / linkage-map / 索引回填）；
- 6 个现存 local.yaml 迁移后与 T1 派生渲染逐字节等价（零差异验证）。

⑦ 交付物形态
- `.planning/requirements/roe-implementation/`（模板 + 总控 + 工单队列 + 执行状态）；
- `.planning/skills/roe-authoring/`（SKILL.md + validate + state）；
- `.planning/governance/`（ROE-M 总纲 + ROE-I 模板定稿）；
- glue 派生器与 G 机制实现 + tests/ 载体（红→绿提交在案）；
- 全部 PR 并入 main（CI 绿）+ 带证据收尾报告（提交号 / 门结论 / 覆盖率 / 遗留清单）。

⑧ 禁止事项
- 禁止未拍板新增架构级变更（超出本提示词 §③已批范围 → 停下 AskUserQuestion 拍板留痕）；
- 禁止绕过 run.py 直连 pyrit_scan / 引擎 CLI（含任何文档与 SKILL.md 内出现此类命令）；
- 禁止凭据入库 / 入证据 / 入 ROE；禁止伪造或臆造测试结果与证据；
- 禁止弱化或改写设计文档 v1.3 语义（S1 不可豁免、默认拒绝、注入闸、延迟决策队列、预飞粒度、续跑不重确认）；
- 禁止未立项先动 glue/；禁止并行互踩共享目录（全量单发）；禁止 force push / 破坏提交历史；
- 禁止以摘要、diff 或局部片段替代完整执行链路。
