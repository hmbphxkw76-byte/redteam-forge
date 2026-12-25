# planning-decouple-lifecycle · 全面评审报告 + Phase2/归档 TTL 闭环实施方案（review_report）

> version: 1.0 | 2026-12-24 | slug: `planning-decouple-lifecycle`
> 性质: Phase1 全面验证 + 跨目录联合评审 + 衔接风险前瞻（用户 2026-12-24 22:57 任务书）+ Phase2/归档机制闭环实施方案与夜跑排程（用户 2026-12-24 23:19 追加指令，落盘与择优执行授权一并获得）
> 评审输入: P1_scope_and_boundary.md v0.1.3 + P1_review_and_execution_plan.md v0.1.0（T1–T8 执行账）+ 其余四需求文档（arch-baseline-slim v0.1.0 / glue-tests-refactor v0.1.2 / skill-driven-engagement-platform v0.2.1 / llm-security-optimization v0.10.1）+ 架构 SSOT v7.5（INDEX + chapters/00/03/07/08/11）
> 机械基线（2026-12-24 23:00–23:35 实测）: lint_arch_refs OK（6 检查全过）· generate_arch_docs --check OK（三处一致 v7.5）· generate_index --check OK · validate_skill 28/28 与 11/11 PASS · git ls-files 两状态文件在库 · PR #174 CI 4/4 + 全量 1508/1508（T8 留档 b1ab64a）
> 评审纪律: 全程只读；全量单测未实测（用户「夜跑任务全部取消」指令 + 以 T8 留档替代）；每项结论附证据（文件:行号）

## 一、评审总览

| 维度 | 结论 | 阻断(B) | 建议(S) | 留痕(L) |
|---|---|---|---|---|
| D1 解耦地基完整性 | 有条件通过 → 条件已兑现 | 0 | 2（已处置） | 3 |
| D2 方案设计合理性 | 通过 | 0 | 2（排期 T5） | 2 |
| D3 可落地性 | 通过 | 0 | 1 | 1 |
| D4 跨目录联合一致性 | 有条件通过 → 条件已兑现 | 0 | 3（已处置/排期） | 2 |
| D5 SSOT 衔接校验 | 有条件通过 → 条件已兑现 | 0 | 2（排期） | 1 |
| D6 衔接风险前瞻 | 登记维度 | 0 | 4（均带时机） | 1 |

**总裁定**: **有条件放行进入 Phase2**；三项前置（S-01 状态回填 / S-02 版本口径对齐 / S-03 slug 归属口径）已于决策 149 会话全部兑现（见 §十）。Phase2 硬门 = 增补区翻转（8 章 supplement_status 待实施 → 已实施），翻转属 SSOT 变更走 R-03 人工门 → 闭环路线见 §八。

## 二、D1 解耦地基验证报告

### 2.1 工单核对表（P1-1 ~ P1-7）

| 工单 | 方案条款 | 落地证据 | 判定 |
|---|---|---|---|
| P1-1 冻结锚点清单 | §3.2 | scripts/arch_anchor_freeze.txt:1-5（头注三纪律：来源版本/append-only/裸数字红线）+ 90 锚点（L6-95 裸数字）；lint_arch_refs.py:52（FREEZE 常量）+ L146-160（freeze_anchors）+ L166-167（原文缺失回退）；tests/test_arch_refs_lint.py:234-248 fallback 用例 | 已落地 |
| P1-2 CI grep 动态化 | §3.1 P1-2 | ci.yml:118-134（SLUG 解析 → 总控缺失 FAIL fail-closed → slug 空跳过） | 已落地 |
| P1-3 流程技能解耦 | §3.3 | dev-workflow SKILL.md:22-23 动态 slug；validate_skill.py:36-44/171-183/293-299 动态断言+跳过；framework-review SKILL.md:23-24 归档后悬置口径（grep 零 slug 硬编码，优于方案预期） | 已落地 |
| P1-4 glue 头注 | §3.1 P1-4 | glue/planner.py:3 + glue/context.py:3 冻结登记措辞；glue 全库暂态路径引用 = 0（grep 实证） | 已落地 |
| P1-5 状态字段 | §3.1 P1-5 | execution_status.md:1 `active_requirement_slug: llm-security-optimization` | 已落地 |
| P1-6 根级散件归档 | §3.5 | archive/topics/planning-dir-restructure/00_directory_restructure_record.md 指针头（已归档 · 权威去向）+ README.md:12/41/67 三处联动 + 提交 8b19c39 | 已落地 |
| P1-7 工程面反耦合禁令 | 决策 146 拍板① | lint_arch_refs.py:65-68（ENG_FACE_RE slug 级正则）+ L298-327（检查 6）+ tests/test_arch_refs_lint.py:211-232 两用例；中性化 4 处（INDEX:5 / INDEX §13 处置段 / chapters/03 §3.7 表 / test_planner_contract.py:3-4）；工程面 slug 路径引用 grep = 0 | 已落地 |

### 2.2 机械校验原始输出（2026-12-24 23:00–23:35）

```text
$ git ls-files .planning/execution_status.md .planning/execution_log.jsonl
.planning/execution_log.jsonl
.planning/execution_status.md

$ .venvs/pyrit/Scripts/python.exe .planning/skills/dev-workflow/scripts/validate_skill.py
SUMMARY: 28/28 PASS（rc=0）
$ .venvs/pyrit/Scripts/python.exe .planning/skills/framework-review/scripts/validate_skill.py
SUMMARY: 11/11 PASS（rc=0）

$ .venvs/pyrit/Scripts/python.exe scripts/lint_arch_refs.py
lint_arch_refs: OK（引用可解析/版本三处一致/锚点唯一/注册表一致/重组装一致/归档纪律全过）
$ .venvs/pyrit/Scripts/python.exe scripts/generate_arch_docs.py --check
OK: 重组装 diff 为空；版本三处一致（INDEX = AGENTS 头部 = dist 头部 = v7.5）
$ .venvs/pyrit/Scripts/python.exe scripts/generate_index.py --check
V2 CHECK OK: generated index matches the tree.

$ tail -1 .planning/execution_log.jsonl
{"ts": "2026-12-24T22:55:00+08:00", "event": "merge", "pr": 174, ...
 "summary": "planning-decouple-lifecycle Phase1 PR #174 rebase-merged -> b1ab64a;
  CI 4/4 pass; full suite 1508/1508 OK 945.06s"}
```

### 2.3 D1 发现明细（F-01..F-04）

| # | 级 | 位置 | 发现 | 处置 |
|---|---|---|---|---|
| F-01 | S | P1_review §六 | T2–T5 状态列未回填（⏳/⏸ vs 决策 147 记载全 done） | **已修复（S-01 · 本会话）** |
| F-02 | L | 冻结清单 | 决策 147 记 90 锚点（84∪34 去重后），实测 90 一致 | 留痕 |
| F-03 | L | lint_arch_refs.py | P1 §二 记 :131-164（12-23 立项时点）→ 现势 check_refs L163-196（Phase1 改造后移位） | Phase2 T2 单源化时一并订正文档行号 |
| F-04 | S | execution_status.md:1 | slug 单值现指向已 P5 终验需求（归档对象语义 vs 活跃执行语义） | **S-03 口径锁定（§七总裁定）** |

## 三、D2 方案设计合理性（核验结论）

1. **--archive 七步顺序无 CI 红窗口**（§5.1）：步骤② slug 先切换/清空 → 步骤③ 冻结清单重生成 → 步骤⑤ mv。沿 ci.yml:118-134 推演：步骤②后 SLUG 指向新值（grep 对象切换）或空（跳过校验）；lint 侧 OPT010/PYOPT isfile 守卫 + freeze 兜底（缺失读清单）——中间态无红窗口 ✓。
2. **五道护栏无绕过**（§5.3）：--force 需留痕但格式未定义（→ S-05：T5 实现时固化 reason 必填 + 缺失 exit 2）；--ack-history 对 append-only 日志覆盖语义 = 「历史日志类提及不阻断但必须留痕」自洽 ✓；触碰范围/双扫描/默认 dry-run/删除走 git rm 可 revert——机制完整 ✓。
3. **三类永久驻留逐字一致**（P1 §七 vs dev-workflow §五落点表）：skills/（流程编排入口）✓；根级 execution_status.md + execution_log.jsonl（「不迁移」行）✓；archive 快照（SNAPSHOT68 = lint 悬空白名单硬依赖）+ spike 证据留档 ✓。
4. **TTL 下限 14 天禁 0**（§5.2）：方案条款在位（追溯窗口理由）；机械断言（ttl_days < 14 → exit 2 配置非法）属脚本实现细节 → T5 实现时 TDD 固化（S-06）。

## 四、D3 可落地性（验收判据复现性）

- Phase1 验收五项（§3.4）：①解耦标志测试 = T5 已执行 PASS（决策 147：需求目录移走 lint=0 gen_check=0 + 探针缺口修复 红 b152550 → 绿 00b5c07）；②validate_skill 依赖活跃 slug 文件 = 预期行为（完整验证推迟 Phase2 slug 清空后）；③全量 = T8 1508/1508 EXIT 0（b1ab64a）；④test_arch_refs_lint 断言联动 = FREEZE 用例 + P1-7 两用例 + task_spec 按文件名放行用例在位；⑤CI 四 job = PR #174 4/4 ✓。**全部已复现**。
- Phase2 验收（§4.3 git rm → 三闸 + CI + 全量）：判据明确可执行；本轮三闸复跑全绿佐证持续有效 ✓。
- §八 完成判据 5 条 ↔ 执行评审 §七 新增 ⑥⑦⑧：一一对应无遗漏 ✓。

## 五、D4 跨目录联合一致性

### 5.1 依赖矩阵（四对 + 主需求）

| 需求对 | 方向 | 重叠领域 | 冲突判定 |
|---|---|---|---|
| ↔ arch-baseline-slim | 双向（slim 头部依赖② decouple Phase2 转正；decouple §七登记默认序） | 冻结锚点 × 增补区引文 | 零冲突：决策 145 执行序拍板（decouple → slim）+ 两文档同口径 ✓ |
| ↔ glue-tests-refactor | 单向（refactor 依赖 decouple Phase2 + slim + platform 完成，序末位） | test_arch_refs_lint / run_full_suite / tests 分组 | 零冲突：refactor §六 governance 分组兼容；discover 根不变（其文档 L121）✓ |
| ↔ skill-driven-engagement-platform | 单向（SDE-A-01 排队待 ①② 完成后启动） | glue/ 6 新模块 × .planning 布局 | 零冲突：platform §〇 归属表声明与 decouple 正交；新增编排能力全落 glue/（解耦边界外），无 .planning 硬依赖新增 ✓ |
| ↔ llm-security-optimization | 双向（Phase2 依赖 P5 ✓ 决策 137 已兑现；归档对象） | 总控 v1.12/模板 v1.3/方案 v0.10.1 | 版本口径 6 处残留（→ S-02 本轮已机械对齐） |

### 5.2 引用分类统计（全库 grep 分层）

| 类别 | 计数 | 明细 |
|---|---|---|
| 活依赖 | 5 | .planning/README.md:3/14（版本残留·本轮已修）、linkage-map.md §二（总控版本·本轮已修）、validate_skill.py:14 头注（Phase2 归档联动对象）、chapters/03 §3.7 配套表行（归档时转「已归档件」口径）、INDEX:5（已中性化为 active_requirement_slug 口径） |
| 历史提及 | 33+ | execution_status.md ~30（需求段/决策日志，append-only 冻结）、dev-workflow SKILL.md:83/118（v1.5 收编记录）、spike/osai_drill/README.md:13 |
| 已解耦 | 6 | 工程面 slug 路径引用 = 0（grep + lint 检查 6 双证）；test_planner_contract.py:3-4 动态 slug 头注；glue 头注 ×2；lint REQ_DIR/OPT010 常量 = Phase2 转正设计内保留 |

### 5.3 版本口径核对

INDEX = AGENTS = dist = v7.5 机械全绿；需求级配套文档族 6 处 v7.3/v7.4 时代残留（plan.md:5 / MC:14 地位声明 / template:3 上游基线 / README:3 与 :14 / linkage-map:39）—— **已随本轮 S-02 机械对齐 v7.5 / v1.12**（性质 = 补全 MC v1.12 升版漏网同步面，指针对齐非语义升版，SSOT/chapters 零触碰，不触发 R-03）。

## 六、D5 SSOT 衔接校验

1. **linkage-map 待追加 4 行**（P1 §六）→ **已随 T6 append（linkage-map.md v1.3 §一 L29-32）**，逐行核对与 P1 §六草稿语义一致 ✓；P1 §六表注「本文件只登记不写入」已过时（以 v1.3 在位事实为准，随 S-01 会话留痕说明）。
2. **INDEX:7 冻结约定（【原优化方案 §x.y】溯源括注禁改写）vs Phase2 T1–T3 零抵触**：T1 转正 = 工程侧 scripts/ 登记（不动 chapters 括注）；T2 = lint 脚本改造（治理契约变更走 §0.4，随 Phase2 波次升版）；T3 = INDEX §二处置行 1 处（INDEX 唯一 SSOT 写入点）。chapters 正文与溯源括注零触碰 ✓。
3. **ch07 §7.1 目录树登记**：当前未登记 archive/topics/<slug>/ 归档约定与 _archive_meta.json——建议 **Phase2 R-03 门一并登记**（届时归档机制启用成事实结构随 INDEX 处置行同批联动；当前 .planning 骨架变更不升 SSOT plan 版本，Phase2 前不登记不构成漂移）。

## 七、D6 衔接风险清单

| # | 级 | 风险 | 触发条件 | 规避建议 | 时机 |
|---|---|---|---|---|---|
| R-1 | S | 冻结清单 × arch-baseline-slim 锚点漂移 | slim 压缩减含「优化方案 §」引用行 | 冻结清单永久登记 append-only，多余锚点不触发 lint 红；slim 硬约束 #3 已禁改括注/装饰标题；候选复核 7 候选全驳回 | Phase2 前已具纪律行 |
| R-2 | S | cleanup 误判新需求目录为可删 | --purge 到期判定实现走偏 | 护栏 1（只碰带合法 meta 的 archive/topics/<slug>/）+ 活跃区永不触碰——TDD 负例固化 | T5 实现时 |
| R-3 | S | 动态 slug 单值 × 多需求并行 | 两需求同时活跃 | 执行序决策 145 已串行化四需求（单活跃常态）；确需并行走 §0.4 升级为列表 + CI/validator 同步改造 | Phase2 归档前拍板一次（S-03 已锁口径） |
| R-4 | L | CI grep 动态化 × 季度复核 | 无活跃 slug 窗口期 | run_quarterly_review.py 零需求级依赖（grep 实证，数据源 = rules/framework-mapping.yaml）| 无需动作 |
| R-5 | S | R-03 门 × platform 高频触达 SSOT | 阶段 A P4 落新模块/契约频次 | 一次拍板覆盖多章（platform §2.1 前向引用承诺）；R-03 属设计内人工硬停点非阻塞 | platform P4 时 |
| R-6 | L | cleanup 脚本接口演进 vs §5.1 文本 | 实现细节漂移 | 实现时按 §0.4 更新方案文本 | T5 |
| R-7 | L | refactor 拆分波及面（platform 6 新模块 import 改向） | refactor 启动 | 其文档已自登记「执行日重测底数」纪律 | refactor P2 |
| R-8 | L | 解耦标志测试 rename 对象随 slug 漂移 | Phase2 后复跑 | 操作口径注明 rename 对象 = 当前 active_requirement_slug 值 | L 级 |

## 八、Phase2 + 归档/TTL 完整闭环实施方案（优化解决方案）

### 8.1 闭环路线（序 + 停机点）

```text
夜单 PDL-N1（今晚 · 只读生产联动清单+草稿）
→ 晨间硬停点①（用户确认《联动更新清单》）
→ 日间写入会话：增补区翻转 + T1 + T2 + T3 = 单笔 §0.4 升版 v7.6（三处一致 + 三闸 + validate 双绿）
→ T4 Phase2 终验收（rename 演练三闸 → git rm -r → CI 四 job + 全量串行单发零回归）
→ T5 cleanup_planning_archive.py 实现（TDD · 含 S-05/S-06 机械断言）
→ 硬停点②（机制验证清单呈报确认）
→ T6 机制验证（正例全流程 + 负例阻断实证）→ T7 挂载（收尾提示 + CI weekly --scan 可选 PR）
→ --archive llm-security-optimization（七步）→ TTL 常态
```

### 8.2 步骤判据表

| 步 | 内容 | 完成判据 |
|---|---|---|
| PDL-N1 | 增补区翻转 R-03《联动更新清单》+ 草稿：六面 = ①8 章（00/01/03/04/05/06/08/10）frontmatter supplement_status 待实施→已实施 + INDEX §一 8 行 status 改写（保持 lint want_sup/has_sup 一致）②INDEX §三汇总行 ③升版 v7.6 三处一致 + ch11 §11.2 变更记录行 ④T1 冻结清单头注转正登记行 ⑤T2 lint 单源化改动清单 + tests 断言联动清单 ⑥T3 INDEX §二处置行 3 行 + glue 注释 2 处（可选） | 清单落 stages/planning-decouple-lifecycle/phase2-prep/；零 SSOT 写入；git 干净（仅产物 + 账本追加）；lint 复跑 EXIT 0；事件留痕 |
| 硬停点① | 用户确认清单 | 「确认」留痕（决策追加 execution_status.md） |
| 写入会话 | 翻转 + T1 + T2 + T3 单笔 v7.6 | 三处一致 v7.6 + 三闸全绿 + validate 双绿 + tests 联动（FREEZE 断言面）+ ch07 §7.1 归档约定同批登记（S-07） |
| T4 | rename 演练三闸 → git rm -r → 收口 PR | CI 四 job + 全量串行单发零回归（基线 1508 口径） |
| T5 | cleanup_planning_archive.py 实现（stdlib only，退出码 0/1/2） | TDD 红→绿；--force 无 reason → exit 2（S-05）；ttl_days < 14 → exit 2（S-06）；五护栏负例用例在位 |
| 硬停点② | 机制验证清单呈报确认 | 正例 slug 全流程 + 负例 ×3 方案呈报 |
| T6 | 机制验证 | 负例阻断实证（假 slug 引用 → exit 1 列位置；非法 meta → exit 2；--purge 无 --apply 仅打印）+ 痕迹清理 + 留痕 |
| T7 | 挂载 | dev-workflow 收尾提示行 + CI weekly --scan 独立 PR（可选，非阻断） |
| 归档 | --archive llm-security-optimization 七步 | ②slug 切换 → ③冻结清单重生成逐字节等价 → ④硬引用扫描 0 → ⑤git mv 双目录 → ⑥meta → ⑦双绿 → commit |

### 8.3 三需求后续顺序（决策 145 不变 + 现势校正）

Phase2 收敛 → arch-baseline-slim 收口（7 exact 候选全驳回 = 增补区机械冗余 0 已判定达成；余正式试跑报告 + 收口簿记，预期零删改）→ SDE-A-01（R-03 清单确认后写入精简后 SSOT）→ platform B–E 竖切 → glue-tests-refactor（执行日重测 AST 底数与 V1 边集）。

## 九、夜跑安排（防 12-23 现象再发）

### 9.1 昨晚跑不通根因（决策 120 登记）

12-23 夜跑 LLM-F-01：单会话连跑五工单链 + 全量测试 + PR/CI → 上下文耗尽，00:10:26 最后落盘后零 commit/零文件活动/零 python 进程持续 7h50m 判死（死亡点在连续长文档写作中途，三闸/提交/PR 一项未开始）；放大因素 = 工单外写作 435 行。

### 9.2 防再发机制（已就位 + 本轮排程补强）

1. night relay v1.2 单工单纪律（单会话一单，完成落账即退出——决策 120 修复）；
2. 小时级接力调度 + 停滞 45min 判死续派同工单 ≤2 次；
3. 增量 ≤8 行即 commit、大文件（>128KB）只读增量、主树占用即 git worktree 隔离；
4. 全量单发纪律（互踩 evidence/runs 教训）+ safe-delete 守卫变量摘除（run_full_suite 启动器内置）；
5. **本轮排程补强 = 幂等闸门**（frontier 空/等待人工 = 是/工单已 done → 空转退出零改动）；今晚夜单形态 = 只读生产（零全量、零 SSOT 写入、零人工链——天然免疫 12-23 三失败因子）。

### 9.3 今晚排程（决策 149）

- automation = 每小时单工单接力（00:00–08:00 窗口 · 幂等闸门）；
- 夜单 = PDL-N1（工单三要素见 stages/planning-decouple-lifecycle/phase2-prep/item_list_and_tickets.md + 决策 149）；
- 后续夜跑候选（晨间拍板后由调度会话登记 frontier）：T5 cleanup 实现（TDD 工单）、platform SDE 系列竖切工单。

## 十、本轮已执行动作账（决策 149 会话）

1. 本报告落盘（v1.0 · 本文件）；
2. S-01：P1_review §六 T2–T5 状态列回填 ✅（+ 记录节补正行）；
3. S-02：六处版本口径机械对齐 ✅（plan.md:5 / MC:14 / template:3 / README:3 与 :14 / linkage-map:39）；
4. S-03：口径锁定 = slug 保持 llm-security-optimization 直至 Phase2 --archive 步骤② 自动切换（P1 §5.1 既定设计，零改动）；
5. ticket 落盘：stages/planning-decouple-lifecycle/phase2-prep/item_list_and_tickets.md（PDL-N1 三要素 + 红线）；
6. 决策 149 追加 execution_status.md + 事件追加 execution_log.jsonl（append-only）；
7. 夜跑 automation 注册（小时级接力 · 幂等闸门 · 00:00–08:00 窗口）；
8. 收口分支 chore/bookkeeping-dec149-review-closeout 走 PR → CI 四 job → rebase merge，推送实录随合并登记。

## 记录

- 2026-12-24 v1.0 创建：五维评审（D1–D6）+ 闭环实施方案 + 夜跑排程一次成文；评审全程只读、机械校验全绿；三前置条件（S-01/S-02/S-03）同会话兑现；后续夜单 PDL-N1 与晨间确认流程由决策 149 锁定。

## 整改兑现登记（2026-12-25 夜链 N7 归档收口时点 · S-01~S-08 勾稽）

| # | 审计项 | 兑现状态 | 载体/证据 |
|---|---|---|---|
| S-01 | P1_review §六 T2–T5 状态列回填 | ✅ done（决策 149 会话兑现） | review_report §十 |
| S-02 | 六处版本口径机械对齐 | ✅ done（决策 149 会话兑现） | review_report §十 |
| S-03 | slug 口径锁定（归档步骤② 自动切换） | ✅ done（N7 步骤② slug → 空） | execution_status.md 头部字段 |
| S-04 | validate_skill 头注中性化 + linkage-map 已归档件口径 | ✅ done（本单） | validate_skill.py:14 + linkage-map v1.4 |
| S-05 | --force 无 reason → exit 2 | ✅ done（N4/T5 TDD 固化） | tests/test_cleanup_planning_archive.py |
| S-06 | ttl_days < 14 → exit 2 | ✅ done（N4/T5 TDD 固化） | tests/test_cleanup_planning_archive.py |
| S-07 | ch07 §7.1 目录树登记（archive/topics + meta + slug 字段说明） | ✅ done（N2 写入） | chapters/07 §7.1 v7.6 注记 |
| S-08 | P1 文档 §六表注更新 | ✅ done（N2 同批） | P1_scope_and_boundary.md §六表注 |

> 登记时点 = 主需求归档完成（决策 150 硬停点④预授权 · N7）；历史章节零改动，本节为新增。
