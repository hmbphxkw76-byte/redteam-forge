# 自动化执行总控（skill-driven-engagement-platform · 配套设计 v0.2.1）

> 版本：v1.0｜日期：2026-12-25｜初始化（夜跑队列 1226-M4 · 决策 160② slug 绑定）：以归档先例 `.planning/archive/topics/llm-security-optimization/requirements/automated_execution_master_control.md` 为格式基准实例化本需求级总控；状态机 = 设计 §九 阶段 A→E；门-P1 已 PASS（`A/gate-P1-A-2026-12-24.md` 判据 ①–④ 4/4）；SSOT 版本引用 **v7.7**（CI 版本一致步骤依赖——ci.yml P1-2 slug 动态校验：本文件须含现势 SSOT 版本串，漂移即 fail-closed）。
> **地位声明**：本文件是执行编排工具（需求级流程文件 · bookkeeping 层），不是事实源。规格只引用《skill_driven_engagement_platform_design.md》v0.2.1（下称"设计"，路径 `.planning/requirements/skill-driven-engagement-platform/`）；执行层架构与治理以 `docs/architecture/INDEX.md`（v7.7，下称"SSOT"——INDEX.md + chapters/ 为架构唯一事实源）为准。冲突以设计/SSOT 原文为准；本文件禁含 SSOT 语义改写，发现规格问题一律走 P4 变更控制（SSOT chapters/00 §0.4），禁止就地私改。
> **续跑方式**：任意新会话引用本文件 → 读 `.planning/execution_status.md`（本需求经头部 `active_requirement_slug: skill-driven-engagement-platform` 定位）→ 按本文状态机定位当前工单续行；按 §五 单写者协议落账。

## 一、执行状态机（总序）

阶段序列（设计 §九，串行；阶段内可并行但须无资源共享冲突）：

```text
A 契约与治理（当前）→ B skill 契约与编译样板 → C 多主机战役与 scope 信封 → D 证明与交付 → E 调度扩展、经验闭环与基准
```

| 阶段 | 范围（设计章节） | 出口门 |
|---|---|---|
| A 契约与治理 | A-01 P4 升版与模块落位（已兑现：夜跑队列 1226-M3 · PR #216 rebase 65b78bb · SSOT v7.6→v7.7）；A-02 四契约 schema（skill.yaml/action_registry/engagement/proof）+ 校验器；A-03 依赖选型（PDF/7z）与 license 评审；A-04 V1 边与测试载体登记；A-05 实施单 | 门-P1 **PASS**（`.planning/stages/skill-driven-engagement-platform/A/gate-P1-A-2026-12-24.md` · 4/4）；schema 负例全拒；三闸一致 |
| B skill 契约与编译样板 | B-01 skillspec/action loader；B-02 skillbook 编译 IR+hash；B-03 prompt-injection manifest + harness 参数化；B-04 `run.py --skill` 增量入口；B-05 一致性/负例测试 | 门-T；样机 AIVP 复跑参数生效；旧测试零回归 |
| C 多主机战役与 scope 信封 | C-01 scope engagement 段与 matcher；C-02 engagement 状态机与资产图；C-03 动作执行入口扩展（glue/actions+engines）；C-04 3 主机链演练；C-05 发现越界负例 | 门-T；AC-04/AC-05 绿；旧 scope 回归 |
| D 证明与交付 | D-01 proof.py/Card+gate；D-02 截图摄取/脱敏/quarantine 管线；D-03 report_export 模板+PDF+7z；D-04 operator 集成；D-05 导出件命名/格式负例 | 门-T；AC-06 绿；报告证据引用 100% 解析 |
| E 调度扩展、经验闭环与基准 | E-01 评分感知调度与 proof reserve/诱饵止损；E-02 传统向量动作包；E-03 经验回灌 registry；E-04 10 主机基准实验室与模拟评分；E-05 素材与文档闭环 | 门-P3；AC-07/AC-08/AC-09；两轴评审 0 阻塞 |

- **当前工单**：SDE-A-01 写入面已由 1226-M3 兑现（SSOT v7.7 落位 · 决策 160① R-03 用户 2026-12-25 12:46 确认）；当前 frontier = SDE-A-02∥A-03∥A-04（待新队列预告派发，依据 `.planning/stages/night-relay/2026-12-26_queue.md` 后续夜排队预告口径）。
- 每阶段循环：P1 启动 → 逐工单 P2 实施 → P3 验收；P4 任意时刻插入，插入并升版后回 P1 重新对齐受影响工单。
- 本节 frontier 为初始化时点快照，以 `.planning/execution_status.md` 为唯一进度真源。

## 二、自动化门（格式基准先例 §二 · 最小干预）

| 门 | 时机 | 自动判据（全部满足即自动放行） | 失败处置 |
|---|---|---|---|
| 门-P1 | P1 产出后 | 已判定 **PASS 4/4**（条目↔设计 §九 行数一致零遗漏 / 歧义清零 / 工单三要素齐 + done_when/max_steps / 红线核对含 glue 落位）；记录 `.planning/stages/skill-driven-engagement-platform/A/gate-P1-A-2026-12-24.md` | 有缺口 → 补齐后重跑本门 |
| 门-T | 每工单完成 | ① 关联测试绿（TDD 红→绿或纯文档单注明免跑理由）；② 契约/schema 负例先行（三负例拒收）；③ 三闸（lint_arch_refs + generate_arch_docs --check + generate_index --check）+ validate_skill×2（dev-workflow/framework-review）全绿；④ SSOT 版本三处一致（INDEX / AGENTS.md / 本文件引用） | 不绿 → 修复重跑；方案缺口 → P4 |
| 门-P3 | 阶段 E 收尾 | ① 条目覆盖率 100%；② code-review 双轴评审记录完成（以设计 v0.2.1 章节号为基线）；③ 测试实跑绿 + CI 四 job 绿 + 版本一致 | 评审发现方案级偏差 → P4 |

门禁记录模板与落点同先例：`.planning/stages/skill-driven-engagement-platform/<stage>/<门>-<阶段>-<时间>.md`（标题/判定对象/结论/判据逐项表/失败项与补救去向/记录）。

## 三、自主决策原则（遇歧义自动择优，按序取第一条适用）

1. 设计原文有规定 → 照办，决策记录引用章节号。
2. 最小工件原则 → 实现必须能落设计 §3.1 模块清单某行（或既有 SSOT §7.1 树既有位置）；落不进去 = 方案缺口 → P4。
3. 安全默认 fail-closed（scope 校验不可验证即拒绝；所有执行经 glue/run.py）。
4. 可测性优先 → 两种等价实现取验收可断言者（tests/ 载体先行）。
5. 均不适用 → 记入《待拍板队列》，跳过该工单继续其余（不阻塞）。

全部自主决策追加至 `.planning/execution_status.md` 决策日志；用户可随时否决，否决项按 P4 流程处置。

## 四、升级人工（三类 · 批量打包 · 不逐项阻塞）

| 类别 | 触发条件 | 自动化处置 |
|---|---|---|
| R1 方案级改判 | 设计/SSOT 语义级改判（schema 字段、模块落位、门判据、验收口径） | 冻结偏差点 → 影响面 grep → 草案入《待拍板队列》；用户确认后走 SSOT §0.4 变更控制升版并回 P1 |
| R2 方案标注人工的验证 | 真实靶场实测、人工抽检、跨 agent 实测 | 每阶段 P3 末打包《人工验证待办清单》，用户批量执行后回填证据 |
| R3 环境依赖 | AIVP 靶场端点、PDF/7z 工具链 license 落地、推送凭据 | 入《环境依赖清单》；提供前相关工单挂起，其余继续 |

## 五、跨会话续跑协议（先例 §五 · 单写者）

- 状态文件：`.planning/execution_status.md`（全需求共用，追加式续写，不改写历史记录）；本需求经头部 `active_requirement_slug` 定位；单写者协议：谁持有工单谁写，`fetch → 重读最新 → 落笔 → push`，发现他方已写即让行，绝不自动裁剪他人记录（fail-closed）。
- 执行日志：根级 `.planning/execution_log.jsonl`（append-only）；夜跑队列工单以 `order=1226-M<N>` 标注。
- 阶段产物：`.planning/stages/skill-driven-engagement-platform/<stage>/`（条目清单、工单集、门禁记录、评审记录）。
- 续跑动作：读状态文件 → 校验上次门完成状态 → 定位当前阶段/工单 → 按本文继续；禁止跳过门。

## 六、提交与推送（先例 §七 · 用户级硬约定）

- 一工单一分支：`auto/<日期>-<工单号>`（夜跑队列口径如 `auto/1226-M4`），自最新 origin/main 拉出；主树脏时用隔离工作树（`git worktree add`），用完 remove。
- 合并方式 = rebase merge（linear history）；PR 必检 CI 四 job 全绿；merge 前核 checks 存在且 main==PR base（陈旧则 update-branch 后复验）。
- 推送三方式轮询（ssh → gh → git，每方式至多一次，同任务内不重试已失败方式；全败登记原因转人工兜底）；禁 force push / --no-verify。
- 共享文件（AGENTS.md / engines.yaml / intent_to_cli.yaml / framework-mapping.yaml / constraints.txt / execution_status.md）改动先在 execution_status.md 登记占用。
- bookkeeping 直推被拒且为非快进（他方先推）→ fetch + rebase origin/main 后同方式重推一次；仍被拒走 PR 收口。

## 七、红线（违者即停）

- 唯一执行入口 `glue/run.py`，禁直连引擎 CLI（SSOT chapters/04 §4.3）；新增编排模块一律落 `glue/`（0.9.0 用户拍板）；命名 10 硬规则（SSOT §7.3）；单一出处纪律（SSOT §0.2）。
- SSOT 变更只走 chapters/00 §0.4 变更控制（版本递增 + INDEX 版本行 + AGENTS.md 头部同步 + dist 重组装）；chapters 正文既有行与【原优化方案 §x.y】溯源括注禁改写；§ 号永不重编；dist/AGENTS 生成区禁手改。
- V1 边集（tests/test_integration_verify.py）变更仅限登记型工单（设计 §九 A-04）且走变更控制。
- 禁 --purge --apply；skills/ 与根级 execution_status.md / execution_log.jsonl 永久驻留不可删；不动 spike/ 与既有 archive 快照；归档件（llm-security-optimization）零触碰。

## 记录

- 2026-12-25 v1.0（夜跑队列 1226-M4 · 决策 160②）：以归档先例为格式基准初始化实例化；`active_requirement_slug: skill-driven-engagement-platform` 置位（execution_status.md 头部同批同 PR）；SSOT 引用 v7.7；门-P1 PASS 承接（A/gate-P1-A-2026-12-24.md）；当前工单 SDE-A-01 写入面已兑现（1226-M3 · PR #216），frontier = SDE-A-02∥A-03∥A-04。
