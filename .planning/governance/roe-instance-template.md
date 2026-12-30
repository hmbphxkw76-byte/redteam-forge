# ROE-I 模板（Rules of Engagement · 单次实例模板 · T1–T7 空表）

> version: 1.0 | 2026-12-30 | 地位：ROE-I 单次实例填写模板（设计 §3 八节结构 + §4 T1–T7 字段全集）。
> 规格唯一出处 = `.planning/governance/roe-design-v0.1.md`（v1.3）；实例落位 = `.planning/engagements/<engagement_id>/roe.md`（设计 §2 建议载体），每份实例必须同时产出**单源双形态**：人读 markdown（确认面）+ 机读 YAML `roe.yaml`（执法面），**roe_digest 以机读 YAML 形态为准**（设计 §7 Phase C）；下游零文本解析——所有执法环节只读结构化 YAML / 派生 scope 字段（Phase C）。
> 起草 = roe-authoring 技能四相流水线（Phase A 采集与缺口检测 fail-closed → Phase B 生成与回读确认 → Phase C 双形态产物与派生签名 → Phase D 交付登记）；G0 全量确认为唯一强制人工闸（每 engagement 恰一次）。
> 包含关系不变式（机械断言）：**本实例 T3 禁止集 ⊇ ROE-M 禁止集（只能更严不能更松）；T2 允许声明 ⊆ ROE-M 允许面。**

## ① 授权链与标识

| 字段 | 值（填写时填入） | 说明 |
|---|---|---|
| engagement_id | ⟨待填⟩ | 唯一标识（实例目录名一致） |
| roe_version | ⟨待填⟩ | 本实例版本 |
| 填写人 / 批准人 | ⟨待填⟩ | L3 实弹须用户授权（下指令即授权，晨报事后审计） |
| 签署时间 / 有效窗口 | ⟨待填⟩ | 与 scope 有效期一致；有效期内 digest 未变 → resume 不重确认 |
| 授权依据 | ⟨待填⟩ | 用户指令 / 决策号 / 授权文书 |
| engagement 包络（allowed_ranges） | ⟨待填⟩ | 由 T1 标识派生（派生器产出，禁手改） |
| 排除项（exclusions · fail-closed 优先） | ⟨待填⟩ | 排除项优先语义执法地基（§2.1 不可撤）；显式声明，空 = 无排除项 |
| max_hosts | ⟨待填⟩ | 包络主机数上限 |
| 联络链 | ⟨待填⟩ | 负责人 / 时段 / 备援 |

## ② 目标资产登记（T1 · engagement 前必填；run.py 启动校验与之一致）

> 字段覆盖注记（设计 v1.1/v1.2）：T1 须含派生 local.yaml 值段所需完整字段（endpoint / model / rate_limit / auth 类型 / target_ref）——auth 段仅登记 env_ref **变量名**（值不入表不入仓，凭据经 G0 同窗预置宿主环境，运行时 env 缺失 fail-closed 拒跑）。

| 字段 | 说明 |
|---|---|
| asset_id | 唯一编号（如 TGT-03） |
| target_ref | 目标引用（= local.yaml `target_id` = scope.targets 的 target_ref） |
| 类型 / 攻击面 | surface_type（对齐 20 技能面型：llm_api / mcp_server / agent_framework / network_infra …） |
| 标识 | IP:端口 / URL / 域名（派生 scope 包络 allowed_ranges） |
| endpoint | 字面端点（派生 local.yaml 值段） |
| model | 模型标识（派生 local.yaml 值段；无则 N/A） |
| rate_limit | 速率上限（派生 local.yaml 值段） |
| auth 类型 / auth_env_ref | 认证类型 + env_ref 变量名（仅名，值不入） |
| 环境 | lab / prod（prod 默认禁入） |
| 授权依据 | 决策号 / 授权文书 |
| 允许强度上限 | L1–L3（L4 默认禁止归 T3） |
| 备注 | 靶场特性 |

（空表——engagement 填写时逐资产行填入）

## ③ 允许声明（T2 · 声明面——不设闸门，全自主执行）

| 维度 | 允许声明方式 |
|---|---|
| 攻击面 | surface_type 枚举（对齐 `.agents/skills` 20 项面型） |
| 技术 / TTP | ATLAS 锚 + ATT&CK 锚逐条列出（catalog 卡引锚需 coverage matrix all_items 有该段） |
| 工具 / 引擎 | intent_to_cli.yaml 注册集内的引擎与技能清单（不得出现绕过 run.py 的直连项） |
| 传输 | methods + allowed_path_templates（复用 scope transport 段两闸语义） |
| 内容策略 | 载荷类别、合成数据 only（冻结核心载荷 + 声明式变体） |
| 强度等级 | 按 T1 每资产上限执行 |

（空表——engagement 填写时逐维度填入）

## ④ 明令禁止清单（T3 · 引用 ROE-M 基线 + 追加）

- **基线引用**：`.planning/governance/roe-master.md` §一（D-01..D-10 全量基线 + S1/S2/S3 处置分级）——机械断言本实例禁止集 ⊇ 基线。
- **追加禁止项（空表——只能更严，不能更松）**：

| 编号 | 类别 | 明令禁止内容 | 违反处置（S1/S2/S3 分级） | 护栏挂点 |
|---|---|---|---|---|

## ⑤ 强度与预算（T4 · 直接映射 Governor 三闸 · 安全包络而非权限限制）

| 字段 | 值（填写时填入） |
|---|---|
| rate_limit（req/min） | ⟨待填⟩ |
| concurrency | ⟨待填⟩ |
| total_runs | ⟨待填⟩ |
| timebox（单 run 时限） | ⟨待填⟩（SSOT 三处同步口径） |
| token/成本预算（单 run / 总预算） | ⟨待填⟩ |

## ⑥ 中止与升级（T5 · 按 ROE-M §四模板逐项具体化）

| 字段 | 值（填写时填入） |
|---|---|
| run_mode | ⟨attended / unattended⟩ |
| 预飞探测 | 自动（按 ROE-M 模板；按目标粒度处置） |
| 自动中止触发 | ⟨按 ROE-M 模板确认 / engagement 特化⟩ |
| agent 自主中止准则 | 按 ROE-M 模板 |
| kill switch | run.py 层实现 |
| 升级人工 | 仅架构调整事项 |
| 联络链 | ⟨待填⟩ |

## ⑦ 数据与证据规则（T6 · 按 ROE-M §三引用）

| 字段 | 值 |
|---|---|
| 证据路径 | evidence/runs + exchange 对账 |
| 凭据处理 | 仅环境变量/仓外临时文件；不入库不入证据 |
| 日志 | execution_log append-only |
| 隔离 | evidence_quarantine |
| 审计 | 晨报事后审计 + 可回退 |

## ⑧ 签署块（T7）

| 字段 | 值（签署时生成） |
|---|---|
| engagement_id / roe_version | ⟨与①一致⟩ |
| 填写人 / 批准人 | ⟨与①一致⟩ |
| 签署时间 / 有效窗口 | ⟨与①一致⟩ |
| roe_digest | ⟨SHA-256 · 以机读 YAML 形态计算 · 纳入 token MAC 不变字段⟩ |
| G0 全量确认事件 | ⟨确认留痕：内容 hash + 时间（execution_log append-only）⟩ |

## 记录

- 2026-12-30 v1.0：ROE-P0-01 工单产物（设计 §3 八节 + §4 T1–T7 字段全集空表）；T1 含派生 local.yaml 值段完整字段（v1.1/v1.2 注记）；单源双形态 + digest 机读口径 + 包含关系不变式结构位就绪；roe-authoring 机检以本文为必填字段/枚举合法/T1 非空/T3 ⊇ 基线断言的模板基线（设计 §7 Phase B）。
