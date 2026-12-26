# 阶段 E 条目清单与工单集 — skill-driven-engagement-platform

> version: 0.1.0 | 2026-12-26 | slug: `skill-driven-engagement-platform` | stage: E（调度扩展、经验闭环与 OSAI 同构基准）
> 权威输入：`.planning/requirements/skill-driven-engagement-platform/skill_driven_engagement_platform_design.md` v0.2.1（只引用章节号，不复述规格）
> 前置：阶段 D 全 done（D-01..D-05 + 门-T）；设计 §九 阶段 E 行；决策 144 D-06（OSAI 同构 10 主机模拟得分 ≥75 = 阶段 E 闭环硬门 AC-08）；SSOT `docs/architecture/INDEX.md` §0.4 变更控制
> 红线：唯一入口 `glue/run.py`；scope fail-closed；Governor 三闸；证据链 append-only + canonical SHA-256；argv 数组；新增编排模块一律 `glue/`；命名 10 硬规则（§7.3）；schema_version 递增；发现方案缺口走 P4/§0.4；不落 `redteam_forge`
> 拆解纪律（总控 §四 S1）：单小时可完成 / 可独立收口 / 判据可机械核验；本文件仅拆解不实施
> E-02 动作包边界（设计 §九 原文约束）：起始白名单 8 动作（host.service_scan/host.smb_enum/ad.ldap_domain_enum/credentials.pivot_ssh/web.http_probe/k8s.rbac_review_read/cloud.iam_policy_read/supply.hf_model_inspect）实施前每条须补全 argv_template/parser/evidence_adapter/provenance 并经 T1 沙箱；所有动作默认 tier T1，连续达标 + 人工批准后晋升 T0；不存在「直接可用」的未评审动作

## 一、条目清单（与设计 §九 阶段 E 行 1:1 对齐）

| 条目 | 主题 | 对应设计章节 | 出口判据引用 |
|---|---|---|---|
| E-01 | 评分感知调度与 proof reserve/诱饵止损 | 设计 §五 5.2、§六 orchestrate.py 行 | AC-07（调度面） |
| E-02 | 传统向量动作包（8 动作白名单） | 设计 §九 E-02 白名单、§四 4.2 | 动作包注册 + T1 沙箱 |
| E-03 | 经验回灌 registry | 设计 §五 5.4、§九 E-03 | AC-09 |
| E-04 | 10 主机基准实验室与模拟评分 | 设计 §八 AC-08、§五 5.2 | AC-08（硬门） |
| E-05 | 素材与文档闭环 | 设计 §九 阶段 E 出口门、§八 8.2 | 门-P3 + AC-07/08/09 全绿 |

条目数 = 5，与设计 §九 阶段 E 行 5 项一致，遗漏 = 0。

## 二、工单集（三要素：设计章节号｜生产组件｜完成态判据）

### SDE-E-01 — 评分感知调度与 proof reserve/诱饵止损（⚠ orchestrate 运行时扩展确认点）
- 设计章节号：设计 §五 5.2（评分调度/止损语义）、§六 orchestrate.py 行、§八 8.2（诱饵耗时占比指标）、§九 E-01
- 生产组件：`glue/orchestrate.py`（评分感知调度 + proof reserve + 诱饵止损扩展）、`tests/test_score_aware_scheduling.py`（新增载体）或既有载体扩展
- 完成态判据：`done_when` = 评分感知调度可运行（按分值优先级重排节点）；proof reserve 语义在册（预算预留）；诱饵止损触发 fail-closed（止损后零后续动作）；旧 playbook/attack_path 语义零回归；新事件经 CampaignLedger 链校验；TDD 红→绿；全量单发 EXIT 0；`max_steps` = 15
- 依赖：SDE-D-01..D-05（阶段 D 出口门 门-T PASS）
- 确认点: 预确认（推荐选项 = 实施并执行；理由 = orchestrate 运行时扩展属设计 §六 既定改造清单、C-02 同型先例；revert 路径 = PR revert）

### SDE-E-02 — 传统向量动作包（8 动作白名单 · T1 沙箱逐条评审）
- 设计章节号：设计 §九 E-02 白名单原文、§四 4.2（动作行契约）、§九 D-03（凭据 pivot approval 语义）
- 生产组件：`config/actions/action_registry.yaml`（8 动作行注册：argv_template/parser/evidence_adapter/provenance 逐条补全）、`tests/engines/test_action_registry.py`（动作包负例 + 闭集校验）
- 完成态判据：`done_when` = 8 动作行全注册且 schema 校验通过；每条 provenance 在册（命名 10 硬规则 + 溯源）；全部默认 tier T1（零 T0 晋升）；credentials.pivot_ssh 带 risk high + approval operator_confirm 语义；argv 数组/整值绑定/禁 shell 拼接纪律逐行断言；TDD 红→绿；全量单发 EXIT 0；`max_steps` = 15
- 依赖：SDE-E-01
- 确认点: 预确认（推荐选项 = 按 8 动作白名单注册且全部 T1；理由 = 设计 §九 原文边界、无「直接可用」未评审动作；revert 路径 = registry 行回退 + PR revert）

### SDE-E-03 — 经验回灌 registry
- 设计章节号：设计 §五 5.4（经验回灌闭环）、§九 E-03、§八 AC-09
- 生产组件：回灌 registry 载体（落 `config/` 或 `glue/` 按设计 §三 归属，实施时按 §0.4 判定）、`tests/test_experience_replay.py`（新增载体）
- 完成态判据：`done_when` = procedure 新版本 T1 回放一致（可观测同结果断言）；无 provenance 的升级被拒（fail-closed）；人工审批流经 ApprovalGate 既有面；AC-09 判据逐项勾稽；TDD 红→绿；全量单发 EXIT 0；`max_steps` = 12
- 依赖：SDE-E-02
- 确认点: 无

### SDE-E-04 — 10 主机基准实验室与模拟评分（AC-08 硬门 · ⚠ 靶场环境确认点）
- 设计章节号：设计 §八 AC-08（10 主机实验室：双链×3 + 独立 AI + DC + 2 诱饵；模拟得分 ≥75；双证 100%；诱饵耗时占比在案）、§五 5.2、§九 E-04
- 生产组件：基准报告证据包 `.planning/stages/skill-driven-engagement-platform/E/`（证据包 + 评分表 + 诱饵耗时占比记录）
- 完成态判据：`done_when` = 10 主机实验室搭建完成（模拟靶场沿用既有授权口径决策 93/112/139 · 凭据不入库）；模拟得分 ≥75（评分表逐项留痕）；双证 100%；诱饵耗时占比记录在案；AC-08 判据全勾稽；`max_steps` = 15
- 依赖：SDE-E-01..E-03 全 done；靶场环境可用性为外部前置（不可用即按停链协议标 blocked 留晨间处置，禁跳过硬门）
- 确认点: 预确认（推荐选项 = 按既有靶场授权口径执行 AC-08 硬门验收；理由 = 同源授权延续 + D-06 已拍板硬门语义；revert 路径 = 证据包删除 + 台账注记）

### SDE-E-05 — 素材与文档闭环与阶段收口
- 设计章节号：设计 §九 阶段 E 出口门、§八 8.2（运行指标看板口径）、§九 E-05
- 生产组件：看板/指标登记（8.2 指标口径入看板载体）、素材与文档闭环产物、门-P3 判定记录 `stages/skill-driven-engagement-platform/E/`
- 完成态判据：`done_when` = AC-07/AC-08/AC-09 三判据全绿勾稽；两轴评审 0 阻塞；8.2 运行指标登记看板；全量单发 EXIT 0（基线执行日现势重测登记）；门-P3 判定记录落盘 = **全需求闭环**；`max_steps` = 10
- 依赖：SDE-E-01..E-04 全 done
- 确认点: 无

## 三、阶段 E 门-P1 自动判据预勾稽

| 判据（总控 §二 门-P1 同型） | 结果 | 证据 |
|---|---|---|
| ① 条目清单与设计 §九 阶段 E 行数一致、遗漏 = 0 | PASS | 本文 §一 5 条 = 设计 §九 E-01..E-05 |
| ② grill-with-docs 歧义清零或记录决策依据 | PASS | 设计 v0.2.1 定稿（决策 144 D-06 硬门已拍板）；E-01/E-02/E-04 预确认登记 |
| ③ 每工单三要素齐全 + `done_when`/`max_steps` 声明 | PASS | 本文 §二 5 工单逐条具备 |
| ④ 红线核对通过（含 glue 落位） | PASS | 写入面全落 glue/ + config/ + tests/ + stages/ 证据层；零绕过 run.py；动作包全 T1 + approval 语义在册 |

## 四、依赖链与确认点汇总

- 技术依赖：E-01 → E-02 → E-03 → E-04 → E-05 串行；E-04 为 AC-08 硬门不可跳过（D-06 拍板）
- 用户确认点：E-01（orchestrate 扩展）、E-02（动作包注册）、E-04（靶场硬门执行）= 预确认记录覆盖；全部已入队列预确认记录
- 语义不动面：E 阶段零 SSOT 私改；动作晋升 T0 须连续达标 + 人工批准（非本阶段执行项）；证据链 append-only 语义不变

## 记录

- 2026-12-26 v0.1.0：阶段 E P1 条目清单 5 条 + 工单 5 张落盘（1227-deploy-cde 拆解单 · 用户 20:15 指令授权）；门-P1-E 判据 4 项预勾 PASS（设计层；E-01/E-02/E-04 预确认已入队列预确认记录，不构成阻塞）；E-02 白名单为设计 §九 原文边界逐字引用。
