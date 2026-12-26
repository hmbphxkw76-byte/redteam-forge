# 阶段 C 条目清单与工单集 — skill-driven-engagement-platform

> version: 0.1.0 | 2026-12-26 | slug: `skill-driven-engagement-platform` | stage: C（多主机战役与 scope 信封）
> 权威输入：`.planning/requirements/skill-driven-engagement-platform/skill_driven_engagement_platform_design.md` v0.2.1（只引用章节号，不复述规格）
> 前置：阶段 B 全 done（B-01..B-05 + 门-T；B-05 在飞收口中，C-01 派发前核验）；设计 §九 阶段 C 行；决策 144 D-02/D-06；决策 145 执行序；SSOT `docs/architecture/INDEX.md` §0.4 变更控制
> 红线：唯一入口 `glue/run.py`；scope fail-closed；Governor 三闸；证据链 append-only + canonical SHA-256；argv 数组（禁 shell 拼接）；新增编排模块一律 `glue/`；命名 10 硬规则（§7.3）；schema_version 递增；发现方案缺口走 P4/§0.4；不落 `redteam_forge`
> 拆解纪律（总控 §四 S1）：单小时可完成 / 可独立收口 / 判据可机械核验；本文件仅拆解不实施；C-02/C-03 属架构调整类确认点（orchestrate 运行时扩展 / V1 边集变更），实施前须用户确认（预确认记录见 2026-12-27CDE 队列头部）

## 一、条目清单（与设计 §九 阶段 C 行 1:1 对齐）

| 条目 | 主题 | 对应设计章节 | 出口判据引用 |
|---|---|---|---|
| C-01 | scope engagement 段与 envelope matcher | 设计 §四 4.3、§六 scope.py 行 | AC-04 |
| C-02 | engagement 状态机与资产图 | 设计 §四 4.4/4.6、§五 5.2、§六 orchestrate.py 行 | AC-05（状态面） |
| C-03 | 动作执行入口扩展（glue/actions+engines） | 设计 §六 actions.py/engines.py 行、§四 4.2 | AC-05（执行面） |
| C-04 | 3 主机链演练（入口→pivot→内网） | 设计 §五 5.2、§八 AC-05 | AC-05 |
| C-05 | 发现越界负例与阶段收口 | 设计 §八 AC-04/AC-05、§九 阶段 C 出口门 | 门-T + AC-04/AC-05 全绿 |

条目数 = 5，与设计 §九 阶段 C 行 5 项一致，遗漏 = 0。

## 二、工单集（三要素：设计章节号｜生产组件｜完成态判据）

### SDE-C-01 — scope engagement 段与 envelope matcher
- 设计章节号：设计 §四 4.3（scope 信封 v1 兼容）、§六 scope.py 行、§九 C-01
- 生产组件：`glue/scope.py`（可选 engagement 段校验 + envelope 匹配器）、`tests/entry/test_engagement_scope_envelope.py`（信封面用例扩展）
- 完成态判据：`done_when` = 信封内主机允许/排除/超 max_hosts/非法发现四类负例 100% 正确拒绝（fail-closed）；无 engagement 段按旧逻辑零强制（v1 兼容）；旧 scope v1 全量回归绿；D-02 口径「信封内自动放行、信封外仅人工签名 addendum」在实现与断言中落地；TDD 红→绿；定向 + 全量（本单明文允许 `scripts/run_full_suite.py` 单发）EXIT 0；`max_steps` = 10
- 依赖：SDE-B-01..B-05（阶段 B 出口门 门-T PASS）
- 确认点: 无（既有模块增量校验面，零运行时语义变更）

### SDE-C-02 — engagement 状态机与资产图（⚠ 架构调整确认点）
- 设计章节号：设计 §四 4.4（IR 消费）、§四 4.6（新证据事件）、§五 5.2（多主机战役路径）、§六 orchestrate.py 行、§九 C-02
- 生产组件：`glue/engagement.py`（状态机 + 资产图实装）、`glue/orchestrate.py`（消费 IR/多主机状态扩展）、`glue/evidence.py`（新事件类型 dispatch）、`tests/test_multi_host_campaign.py`（状态面用例）
- 完成态判据：`done_when` = 会话与凭据引用入资产图（图结构可重建）；新事件类型经 CampaignLedger 沿用 seq/prev_hash/hash 链；orchestrate 旧 playbook/attack_path 执行语义零回归；`summary_schema_version` 升级且旧包重建兼容（缺失新字段默认空）；TDD 红→绿；定向 + 全量单发 EXIT 0；`max_steps` = 15
- 依赖：SDE-C-01
- 确认点: 预确认（推荐选项 = 实施并执行；理由 = orchestrate.py 运行时扩展属设计 §六 既定改造清单、D-02/D-06 已拍板、兼容策略已在册；revert 路径 = PR revert）

### SDE-C-03 — 动作执行入口扩展（⚠ 架构调整确认点 · V1 边集）
- 设计章节号：设计 §四 4.2（动作行契约）、§六 actions.py/engines.py 行、§九 C-03
- 生产组件：`glue/actions.py`（多主机节点 action 执行入口扩展）、`glue/engines.py`（action 新入口独立函数，复用 venv/子进程/交换）、`tests/engines/test_action_registry.py`（执行面用例扩展）、`tests/test_integration_verify.py`（V1 边集登记 actions/engines 新边）
- 完成态判据：`done_when` = action 执行走 run.py 执行链原序零绕过（argv 数组/整值绑定/禁 shell 拼接纪律保持）；旧 engine 路径零回归；V1 边集新边登记且 test_integration_verify 8/8 绿；三静态闸 EXIT 0；TDD 红→绿；全量单发 EXIT 0；`max_steps` = 12
- 依赖：SDE-C-02
- 确认点: 预确认（推荐选项 = 实施并执行；理由 = V1 边/glue 运行时变更属架构调整类，但变更面为设计 §六 :332/:340 既定调用面与同步规则、B-04 同型先例已拍板；revert 路径 = PR revert + 边集登记行回退）

### SDE-C-04 — 3 主机链演练（入口→pivot→内网）
- 设计章节号：设计 §五 5.2（OSAI 演练路径）、§八 AC-05、§九 C-04
- 生产组件：演练证据包 `.planning/stages/skill-driven-engagement-platform/C/`（run_id + 会话/凭据入图证据 + 事件链快照）；模拟靶场沿用既有真实靶场授权（决策 93/112/139 口径 · 凭据不入库）
- 完成态判据：`done_when` = 3 主机链（入口→pivot→内网）在模拟靶场完成；会话与凭据引用入图；证据完整（每节点 run 记录 + 事件链 verify() 通过）；AC-05 判据逐项勾稽；`max_steps` = 15
- 依赖：SDE-C-03；靶场环境可用性为外部前置（不可用即按停链协议标 blocked 留晨间处置）
- 确认点: 预确认（推荐选项 = 按决策 93/112/139 既有授权口径执行模拟靶场演练；理由 = 同源授权延续、凭据不入库红线继承；revert 路径 = 证据包删除 + 台账注记）

### SDE-C-05 — 发现越界负例与阶段收口
- 设计章节号：设计 §八 AC-04/AC-05、§九 阶段 C 出口门、§九 C-05
- 生产组件：`tests/entry/test_engagement_scope_envelope.py` + `tests/test_multi_host_campaign.py`（负例面收口）、门-T 判定记录 `stages/skill-driven-engagement-platform/C/`
- 完成态判据：`done_when` = 发现越界负例全拒（越界发现/未授权主机动作/信封外 pivot 三类）；AC-04/AC-05 判据全绿勾稽；旧 scope v1 回归绿；全量单发 EXIT 0（基线执行日现势重测登记）；门-T 判定记录落盘；`max_steps` = 10
- 依赖：SDE-C-01..C-04 全 done
- 确认点: 无

## 三、阶段 C 门-P1 自动判据预勾稽

| 判据（总控 §二 门-P1 同型） | 结果 | 证据 |
|---|---|---|
| ① 条目清单与设计 §九 阶段 C 行数一致、遗漏 = 0 | PASS | 本文 §一 5 条 = 设计 §九 C-01..C-05 |
| ② grill-with-docs 歧义清零或记录决策依据 | PASS | 设计 v0.2.1 定稿（决策 144 D-01–D-06）；C-02/C-03 确认点显式登记 |
| ③ 每工单三要素齐全 + `done_when`/`max_steps` 声明 | PASS | 本文 §二 5 工单逐条具备 |
| ④ 红线核对通过（含 glue 落位） | PASS | 写入面全落 glue/ + tests/ + stages/ 证据层；零绕过 run.py；发现越界 fail-closed |

## 四、依赖链与确认点汇总

- 技术依赖：C-01 → C-02 → C-03 → C-04 → C-05 串行（D-06 阶段内串行；C-02/C-03 写面部分重叠——orchestrate/actions/engines 三文件——不并行）
- 用户确认点：C-02（orchestrate 运行时扩展）、C-03（V1 边集变更）= 架构调整类；C-04（靶场授权沿用）；三项已按无人值守规则入队列预确认记录
- 排程耦合：L3 orchestrate 拆分（glue-tests-refactor 收尾单）与 C-02/C-03 均写 orchestrate.py——L3 须先于 C-02 完成，队列按此排序
- 语义不动面：C 阶段零 SSOT 私改（scope 信封为 §4.3 既定增量，非 SSOT 升版项）；证据链 append-only 语义不变

## 记录

- 2026-12-26 v0.1.0：阶段 C P1 条目清单 5 条 + 工单 5 张落盘（1227-deploy-cde 拆解单 · 用户 20:15 指令「所有未完成拆解成工单、依次进行到全部完成、取消 07:59 限制」= 授权依据）；门-P1-C 判据 4 项预勾 PASS（设计层；C-02/C-03 实施前确认点已入队列预确认记录，不构成阻塞）。
