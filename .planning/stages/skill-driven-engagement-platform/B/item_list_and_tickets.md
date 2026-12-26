# 阶段 B 条目清单与工单集 — skill-driven-engagement-platform

> version: 0.1.0 | 2026-12-26 | slug: `skill-driven-engagement-platform` | stage: B（skill 契约与编译样板）
> 权威输入：`.planning/requirements/skill-driven-engagement-platform/skill_driven_engagement_platform_design.md` v0.2.1（只引用章节号，不复述规格）
> 前置：阶段 A 全 done（E1–E4 + 决策 1226-E4-unblocked）；设计 §九 阶段 B 行；决策 145 执行序；SSOT `docs/architecture/INDEX.md` §0.4 变更控制
> 红线：唯一入口 `glue/run.py`（B-04 入口扩展前不得绕过）；scope fail-closed；Governor 三闸；证据链 append-only + canonical SHA-256；argv 数组（设计 §4.2 占位符整值绑定、禁 shell 拼接）；新增编排模块一律 `glue/`；命名 10 硬规则（§7.3）；YAML snake_case + schema_version 递增；发现方案缺口走 P4/§0.4；不落 `redteam_forge`
> 拆解纪律（总控 §四 S1）：单小时可完成 / 可独立收口 / 判据可机械核验；本文件仅拆解不实施——B-04 属 V1 边/glue 运行时变更类（架构调整确认点），**实施前须用户确认**（queue F4 预确认记录④同口径）

## 一、条目清单（与设计 §九 阶段 B 行 1:1 对齐）

| 条目 | 主题 | 对应设计章节 | 出口判据引用 |
|---|---|---|---|
| B-01 | skillspec 静态校验器 + action loader（skill.yaml/action_registry schema 实装） | 设计 §四 4.1、§四 4.2、§5.1 | AC-01 |
| B-02 | skillbook 编译链：EngagementPlan IR + plan_hash 字节确定 | 设计 §四 4.4、§5.1、§四 4.6 | AC-02 |
| B-03 | prompt-injection 首个 skill.yaml + harness 参数化（attack_category/intensity） | 设计 §四 4.1、§四 4.2、§5.1 | AC-03 |
| B-04 | run.py --skill 增量入口（scope verify → compile → Governor → 节点执行） | 设计 §5.1、§5.2.14 | AC-01/AC-02/AC-07 |
| B-05 | 一致性/负例测试与样机复跑对照（SKILL.md↔manifest CI 断言 + AIVP 复跑） | 设计 §5.1、§8.1 | AC-01/AC-02/AC-03 |

条目数 = 5，与设计 §九 阶段 B 行 5 项一致，遗漏 = 0。

## 二、工单集（三要素：设计章节号｜生产组件｜完成态判据）

### SDE-B-01 — skillspec 静态校验器与 action loader 实装
- 设计章节号：设计 §四 4.1（skill.yaml 契约）、§四 4.2（action_registry.yaml 契约）、§5.1（生效链第 2 步）、§九 B-01
- 生产组件：`glue/skillspec.py`（A 阶段骨架 → 实装）、`glue/actions.py` 骨架（action 加载/检索，V1 边已登记）、`config/actions/action_registry.yaml`（A 阶段空注册表 → 首条动作注册行）、`tests/orchestration/test_skillbook_compile.py`（skillspec 面负例）、`tests/engines/test_action_registry.py`（loader 面）
- 完成态判据：`done_when` = skill.yaml 九类校验错误（`SKILL_SCHEMA_INVALID`/`SKILL_PARAM_UNBOUND`/`SKILL_ACTION_UNKNOWN`/`SKILL_ACTION_TIER_FORBIDDEN`/`SKILL_PROOF_MISSING`/`SKILL_VERIFIER_UNKNOWN`/`SKILL_RUNTIME_UNSUPPORTED`/`SKILL_DAG_INVALID`/`SKILL_PAYLOAD_HASH_MISMATCH`）负例全部 fail-closed 且错误码可定位；action_registry 首条动作行 schema 校验通过（argv_template 占位符整值绑定 · 禁 shell 拼接 · env_refs 只引名）；DAG 显式 `depends_on` 无环可达；TDD 红→绿；全量定向 EXIT 0；`max_steps` = 12
- 依赖：SDE-A-02（schema 冻结）、SDE-A-05（V1 边登记 skillspec/actions）

### SDE-B-02 — skillbook 编译链（EngagementPlan IR + plan_hash）
- 设计章节号：设计 §四 4.4（IR 契约）、§5.1（生效链第 3 步）、§四 4.6（`plan.compiled` 事件行）、§九 B-02
- 生产组件：`glue/skillbook.py`（A 阶段骨架 → 编译实装）、`glue/context.py`（`plan.compiled` 事件扩展接入）、`tests/orchestration/test_skillbook_compile.py`（编译面实作用例替换 A 阶段占位——pre-registration 撤销口径见 test_multi_host_campaign 先例）
- 完成态判据：`done_when` = 同 manifest+procedure+params 编译输出字节一致（plan_hash 字节断言）；节点全在 action_registry 闭集；IR 不复制 profile 原值（timebox 由钉定 profile × ratio 解析，哈希变化须重编译——旧 plan_hash 不匹配即拒）；`plan.compiled` 事件字段齐（plan_id/plan_hash/nodes 数/budget）且沿用 seq/prev_hash/hash 链；旧 run 零新事件可重建；TDD 红→绿；`max_steps` = 10
- 依赖：SDE-B-01

### SDE-B-03 — prompt-injection 首个 skill.yaml 与 harness 参数化
- 设计章节号：设计 §四 4.1（manifest 落点与样例）、§四 4.2（动作行首注册）、§5.1（生效链第 1 步）、§九 B-03
- 生产组件：`.agents/skills/prompt-injection/skill.yaml`（新增）、`.agents/skills/prompt-injection/scripts/aivp_range_harness_runner.py`（attack_category/intensity 参数化）、`config/actions/action_registry.yaml`（`aivp.ladder_attempt` 动作行补全 — `policy_action_id` 对齐 planner 动作目录）、`tests/engines/test_action_registry.py`（manifest↔registry 交叉校验）
- 完成态判据：`done_when` = 首个 skill.yaml 过 skillspec 全部静态校验（provenance 留档 · params 与 SKILL.md input_schema required 对齐 · 载荷引用指向 D13 注册表并过哈希核验）；harness runner 接受 attack_category/intensity 两参数并产生可观测不同的载荷/轮次/事件记录（非仅记录参数——AC-03 语义）；动作行 runtime/approval/tier 沿用既有分层语义；`max_steps` = 12
- 依赖：SDE-B-01；样机对照复跑归 SDE-B-05（隔离靶场授权范围沿用 DVAA/AIVP 既有 scope）

### SDE-B-04 — run.py --skill 增量入口（⚠ 架构调整确认点）
- 设计章节号：设计 §5.1（生效链第 4 步）、§5.2.14、§九 B-04
- 生产组件：`glue/run.py`（--skill/--procedure/--params 增量旗标，scope verify → compile/load IR → Governor 注入 → 节点执行顺序不变）、`glue/engagement.py` 骨架接线、`tests/entry/test_run_entry.py`（入口面增量用例）
- 完成态判据：`done_when` = --skill 入口经 run.py 执行链 ①–⑩ 原序（零绕过：scope fail-closed → 预算注入 → Governor → actions.py expand → engines.py invoke argv 数组子进程）；V1 边零新增（engagement/actions 复用 SDE-A-05 已登记边）；旧入口（--intent/--scenario）零回归；`skill.contract.loaded` 事件字段齐；TDD 红→绿；`max_steps` = 15
- **依赖：SDE-B-02 + 用户确认（本单触碰 run.py 执行链与 V1 语义面 = 架构调整类确认点；未确认前本工单不派发——12-27 队列工单 F4 预确认记录④「B-04 实施前须用户确认」同口径）**
- 依赖（技术面）：SDE-B-02

### SDE-B-05 — 一致性/负例测试与样机复跑对照
- 设计章节号：设计 §5.1（生效链 CI 一致性测试）、§8.1（AC-01/AC-02/AC-03 判据行）、§九 B-05 出口门
- 生产组件：`tests/orchestration/test_skillbook_compile.py`（一致性面收口）、`tests/entry/test_run_entry.py`/`tests/engines/test_action_registry.py`（负例面收口）、样机复跑证据 `.planning/stages/skill-driven-engagement-platform/B/`（AIVP 参数生效对照 run_id）
- 完成态判据：`done_when` = SKILL.md 声明参数/覆盖项/verifier ↔ skill.yaml 一致性 CI 断言绿（漂移即红）；未知 action/越权 tier/未绑定参数/载荷哈希不匹配四类负例全拒；样机 AIVP 复跑对照证据在册（同 procedure 不同 attack_category/intensity 产生可观测差异 · AC-03）；旧测试零回归（全量单发 EXIT 0）；`max_steps` = 10
- 依赖：SDE-B-03（+SDE-B-04 若已确认派发；B-04 未派发时一致性面覆盖到 compile/load 层，run 入口层留 B-04 后补验）

## 三、阶段 B 门-P1 自动判据预勾稽

| 判据（总控 §二 门-P1 同型） | 结果 | 证据 |
|---|---|---|
| ① 条目清单与设计 §九 阶段 B 行数一致、遗漏 = 0 | PASS | 本文 §一 5 条 = 设计 §九 B-01..B-05 |
| ② grill-with-docs 歧义清零或记录决策依据 | PASS | 设计 v0.2.1 定稿（决策 144 D-01–D-06 已拍板）；B-04 确认点显式登记为实施前人工门 |
| ③ 每工单三要素齐全 + `done_when`/`max_steps` 声明 | PASS | 本文 §二 5 工单逐条具备 |
| ④ 红线核对通过（含 glue 落位） | PASS | 新增实施面全落 `glue/`（skillspec/skillbook/actions/engagement/run 增量）；无直连引擎/无绕过 run.py；载荷引用走 D13 注册表 |

> 工单执行顺序：SDE-B-01 → SDE-B-02 → SDE-B-03 →（SDE-B-04 须用户确认）→ SDE-B-05；B-01→B-02 串行（编译链依赖），B-03 与 B-02 无共享文件冲突可并行（B-03 写 manifest/registry/harness，B-02 写 skillbook 编译面——registry.yaml 首行动作注册归 B-03 单一写者，B-02 只读闭集校验）。阶段序列串行（总控 §二）。

## 四、依赖链与确认点汇总

- 技术依赖：B-01（校验器+loader）→ B-02（编译链）→ B-05（收口验证）；B-03（manifest+harness）→ B-05；B-04（入口）→ B-05 run 入口层
- 用户确认点：**B-04 实施前须用户确认**（run.py 执行链增量 + V1 语义面 = 架构调整类）；B-05 的 AIVP 样机复跑沿用真实靶场既有授权依据（决策 93/112 口径 · 凭据不入库）
- 语义不动面：B 阶段全部工单零 SSOT 私改（P4 升版已于 A-01 完成）；scope v1 零回归（信封段属 C 阶段）；证据链 append-only 语义不变

## 记录

- 2026-12-26 v0.1.0：阶段 B P1 条目清单 5 条 + 工单 5 张落盘（1227-F4 拆解单 · 决策 169 · 设计 §九 B 行 1:1）；门-P1-B 判据 4 项预勾 PASS（设计层；B-04 实施前确认点显式登记，未派发前不构成阻塞）；实施单不入本拆解文件（后续夜派发）。
