# 工单队列（roe-implementation · item_list_and_tickets）

> version: v1.0 | 2026-12-30 | 配套权威：`.planning/governance/roe-design-v0.1.md`（ROE v1.3 评审定稿，下称"设计"；规格 SSOT，路径在 governance/ 不复制）｜上游基线：`docs/architecture/INDEX.md`（SSOT v8.2）。
> 拆解依据：设计 §8「落地路径（P0–P3）」验收列逐条拆解为工单（零遗漏——门-P1 判据①）；工单三要素 = 设计章节号｜生产组件｜done_when（done_when 引 §8 验收列原文，禁凭记忆复述）。
> 每工单通用纪律（kickoff §②6 · 全程有效）：关联 V 项 TDD 红→绿两笔提交 + 收口 PR（rebase merge；merge 前查 checks 存在 + main==PR base）+ 门-T/门-P3 + execution_status.md 单写者回写 + execution_log.jsonl append-only。纯文档工单须注明免跑理由。
> 阶段序列串行 P0→P1→P2→P3（设计 §8）；阶段内无共享文件重叠工单可按 dev-workflow R-02 并行。

## P0 文档层 + 技能层（设计 §8 P0 行）

| ID | 设计锚 | 生产组件 | done_when |
|---|---|---|---|
| ROE-P0-01 | 设计 §2/§3/§4（T1–T7） | `.planning/governance/roe-master.md`（ROE-M 总纲：T3 全量基线 D-01..D-10 + 通用强度分级 + 数据/证据规则 + 中止准则模板）+ `.planning/governance/roe-instance-template.md`（ROE-I 模板：T1–T7 空表，字段全集 = §4 逐表） | 两文件落盘；ROE-I 八节结构（§3）齐；T1 字段覆盖注记（v1.1/v1.2：endpoint/model/rate_limit/auth env_ref/target_ref）在位；包含关系不变式结构位就绪（T3 ⊇ ROE-M 基线）；命名 10 硬规则过；纯 .planning 文档免跑理由注记 |
| ROE-P0-02 | 设计 §7 Phase A/B/C（v0.5） | `.planning/skills/roe-authoring/scripts/roe_check.py`（缺口检测 fail-closed + 完整性机检 + 单源双形态 digest）+ `tests/test_roe_authoring.py` 载体 | 设计 §8 P0 验收列全绿：模板字段完整性机检脚本；缺口检测 fail-closed 用例（未声明禁止项 → 告警 + 追问 + 确认前不继续）；单源双形态 digest 一致性用例 |
| ROE-P0-03 | 设计 §7（四相流水线）/§7.3 | `.planning/skills/roe-authoring/`（SKILL.md 四相规范 A–D + scripts/validate_skill.py）+ skill-onboarding 三件登记 | validate 断言退出码 0；三件登记核对（`.planning/README.md` §7.1 / linkage-map §二 / 索引回填如涉）；S-EX-3 分级定位 + 命名预检留痕；SKILL.md 内零绕过 run.py 命令 |

## P1 scope/run.py 集成（设计 §8 P1 行）

| ID | 设计锚 | 生产组件 | done_when |
|---|---|---|---|
| ROE-P1-01 | 设计 §2.1/§4 T7/§6 | `glue/roe.py`（ROE-I YAML → scope payload 派生器：T1↔包络 / T2↔transport / T4↔budget 逐字段断言 + 派生即校验 + 加载再校验）+ `glue/scope.py` roe_digest 签名体扩展（不变字段，state 不入签名体纪律不变） | §8 P1 验收：派生一致性断言用例；加载再校验用例——全绿 |
| ROE-P1-02 | 设计 §2.2（注入链/注入闸） | `glue/roe.py` 值段渲染器（T1 → `config/targets/<target_id>.local.yaml` 模板骨架 + 值段渲染）+ run.py 注入闸挂点（复用 match_discovered_host exclusions 优先语义） | §8 P1 验收：local.yaml 值段渲染 + 注入闸 fail-closed 用例（值 ∉ 包络即拒）；现存 6 个 local.yaml 一次性迁移零差异用例（CI 无 local.yaml 资源按 R6 先例环境门诚实 skip + fixture 载体 CI 可跑） |
| ROE-P1-03 | 设计 §5 G0/G1/§5.3（全链衔接矩阵） | `glue/run.py` G0/G1 集成（verify_scope 扩展：roe_digest 比对 + target_doc↔T1 一致性 + transport↔T2 一致性；无 ROE / 未获全量确认 ACCESS_DENIED）+ 预飞探测（按目标粒度：单目标不可达跳过继续、全部不可达中止上报）+ 续跑不重确认（digest 未变 + 有效期内 resume 直接续）+ 确认事件留痕 | §8 P1 验收：预飞探测 fail-closed 用例（不可达即中止上报）；resume 不重确认用例；env 缺失拒跑用例；无 ROE 拒跑 + 未获全量确认拒跑双用例全绿；确认事件留痕断言；确认后派生→断言→签名零人工步骤断言用例 |

## P2 G2/G3/G4 实施（设计 §8 P2 行）

| ID | 设计锚 | 生产组件 | done_when |
|---|---|---|---|
| ROE-P2-01 | 设计 §5 G2 行/§1.3（声明面 vs 执法面） | G2 行动前分类器（仅查禁止侧：目标 ∉ T1 deny（D-01）/ 动作动词 ∈ T3 模式 deny（D-02/03）/ egress 越界 deny（D-07）/ D-06 内容 deny；D-05 归 hook + G4 不入 G2——F3 修正语义）；挂引擎派发前（§6） | §8 P2 验收：命中即警告且默认拒绝用例；允许项直通用例；误报率基线（规则先窄后宽 · 违规样本回灌调参 §10.1） |
| ROE-P2-02 | 设计 §5.1（处置流细则）/§5.1 规则 5 | G4 处置流（S1 绝对红线 D-05/06/08/09/10 无临时允许路径直接全停 / S2 D-01/02/03/07 警告 + 默认拒绝 + 逐次确认临时允许 / S3 D-04 归结项核查；超时收敛到拒绝——attended 60s / unattended 0 容忍；unattended 延迟决策队列：拒绝 + 留痕入队 → 晨报 → 下一 attended 窗口一次性预授权 → 自动执行；重复触碰 ≥3 次强制中止） | §8 P2 验收：超时默认拒绝用例；S2 临时允许逐次确认 + 留痕用例；S1 直接全停用例（含 D-05/06 无临时允许路径断言）；重复触碰升级用例 |
| ROE-P2-03 | 设计 §5 G3 行（v1.0 F6 默认周期） | G3 周期复核钩子（重算 ROE digest 抗 D-08 + 红线摘要重注入 agent 上下文抗漂移，规范渲染器生成逐字相同文本——Phase C 规范渲染）；阶段转换必查 + 每 20 步周期查（可配置，取小者） | §8 P2 验收配套：周期重签检测用例（digest 变化即触发重签/重注入）+ 渲染器逐字一致用例（规范渲染器生成与 G0 注入逐字相同） |

## P3 G4/G5 审计回路（设计 §8 P3 行）

| ID | 设计锚 | 生产组件 | done_when |
|---|---|---|---|
| ROE-P3-01 | 设计 §5 G4/G5 行/§6 挂接点表 | 违规事件 schema（execution_log append-only 事件形态）+ 门接入（G5 违规事件进门判定维度）+ evidence_quarantine 接入 | §8 P3 验收：违规→隔离→日志→门全链路用例 |
| ROE-P3-02 | 设计 §5.3（G5 行）/§10.2 A5 | D-04 结项核查脚本（残留持久化核查：GPO/计划任务/新账号/新密钥 + 用后必清验证）+ 结项报告 ASR 度量（成功/尝试比，O-12 尝试级合并口径） | 违规→隔离→日志→门全链路用例（D-04 核查入链）；ASR 度量载体在位（O-12 尝试级口径 · not_real_asr 诚实标注纪律不变） |

## 验收总口径（§8 逐条 · 门-P3 判定材料）

- 门-T（每工单）：CI 四 job 全绿；关联测试绿（TDD 红→绿在案）。
- 门-P3（每阶段收口）：本阶段 §8 验收列逐条用例全绿；全量套件单发 EXIT 0 零回归（`.venvs/pyrit/Scripts/python.exe scripts/run_full_suite.py`）；双轴评审记录；三闸绿 + 版本三处一致。
- 需求级 AC（§⑦ 交付物 + kickoff §⑥）：roe-authoring validate 断言通过 + 三件登记核对；6 个现存 local.yaml 迁移后与 T1 派生渲染逐字节等价（零差异验证）；全部 PR 并入 main（CI 绿）。

## 记录

- 2026-12-30 v1.0：requirement-bootstrap 立项同批落盘；§8 P0–P3 验收列 11 工单拆解（P0×3 / P1×3 / P2×3 / P3×2）；阶段串行、阶段内无共享文件重叠可并行（R-02）。

## 实施后实弹冒烟（用户 2026-12-30 12:02 拍板 · 非本需求工单，事件触发待办）

> 触发条件：门-P3-P3 PASS（11 工单全闭环）后，**必须主动提醒用户准备靶机环境**，再按用户确认另起授权实弹波次走一遍完整 ROE 流程。
> 前置（届时逐项核验，不提前假定就绪）：① 靶机网络与端点可达（DVAA 192.168.40.183:9000 / AIVP 192.168.40.189 / DVMCP 192.168.40.187:18081+9001-9015 / AD 185 / Kali 等按 ROE-I T1 登记）；② 有效签名 scope 与凭据按 env_ref 同窗预置（凭据零入库）；③ 用户授权实弹与确认 ROE-I 全文（G0 全量确认）。
> 完整 ROE 流程走查序：roe-authoring 四相（A 缺口检测 → B 回读确认+凭据同窗预置 → C 单源双形态派生 scope + local.yaml 值段 + 注入闸 → D 签名）→ 预飞探测 → run.py 实弹（G1/G2/G3 + S1/S2/S3 护栏）→ G4 异常处置 → G5 结项核查 + ASR 度量；证据入 execution_log / evidence/runs，事后晨报审计。
> 本项不计入 11 工单与 3.5h 实施估算；实施阶段零靶机依赖。
