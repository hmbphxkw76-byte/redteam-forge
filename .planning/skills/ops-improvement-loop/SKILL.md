---
name: ops-improvement-loop
version: "1.2"
description: redteam-forge 运维治理闭环技能——发现运维问题、机制缺口或实战经验需要「问题→优化→实施→验证→沉淀」全流程处置时使用：七相闭环（P0 现势核查→P1 缺口分析→P2 拍板→P3 隔离实施→P4 验证对齐→P5 收口迁移→P6 沉淀晋升），载体五级分级表（会话记忆→决策表→恒量→prompt→ADR），晋升触发判定（≥2 执行体复用必晋升恒量），终态机械化核验（terminal_state_check.py fail-closed），先分析后动手纪律。
---

# ops-improvement-loop 运维治理闭环技能

> 定位：bookkeeping 层流程技能，治理迭代的元循环载体——夜跑排障（night-relay-ops）、开发状态机（dev-workflow）、SSOT 治理（arch-ssot-governance）解决各自领域问题，本技能解决「问题被修复后如何可靠落地、验证并沉淀为长效机制」。不是事实源；晋升为恒量的内容唯一出处 = 目标协议文档本体。
> 落点：`.planning/skills/ops-improvement-loop/`；不得复制到 `.agents/skills/`（攻击面资产体系，运维技能禁混入）。
> 调用：运维问题复盘 / 机制缺口分析 / 经验沉淀决策 / 终态一致性核验时；由显式输入「治理闭环」「闭环处置此问题」触发。

## 一、何时用

- 实战中暴露问题（收口被拒 / 目录残留 / 双发 / 丢更新 / 版本代差）需形成长效修复时
- 修复完成后需验证「对齐原始问题 + 无回归 + 本地远程一致」时
- 修复经验需决策沉淀载体（进决策表还是晋升恒量）时
- 任何会话结束后需机械化核验终态时（禁凭印象宣布完成）

## 二、七相闭环（P0–P6）

> 方法论文本指针（L1 引用，不改七相判据）：P0 复述先行 = in-your-own-words；P1 分类判据 = reframe；P4③ 证据留存参照 create-verification-skill（自证一次、cleanup 后证据存活）；P6 先强制后消融 = no-prose（可机械检查优先于文字）。原文路径统一见 dev-workflow §六 指针行。

**P0 现势核查（只读，禁改）**：PR 状态 + main 尾部 + 锁/心跳 + 台账 + worktree list + 主树 porcelain——中断恢复禁凭记忆续步，第一步必须全面核查（12-25 #212 恢复实录）。
**P1 缺口分析（只读，禁改）**：对照协议文档逐节核对，输出缺口清单；每缺口标注时效性（是否阻塞在飞链路）与建议载体。**先分析后动手是硬纪律**（用户确认此流程）。
**P2 拍板**：红线项（协议语义/阈值/scope/预算/证据规则）→ AskUserQuestion 留痕；预确认项（架构调整/高影响不可逆）→ 推荐选项呈报；其余自主执行 + 事后审计。
**P3 隔离实施**：按 2.5 节写面所有权表认领写面 → 与在飞执行体零交集时 worktree 隔离（`git worktree add ../<repo>-<topic> -b chore/<topic> origin/main`）→ 实施修订。
**P4 验证对齐（多层闸门）**：① 组件自测（validate_skill / 单测）② 集成闸（lint_arch_refs + generate_arch_docs --check + generate_index --check）③ **回归原始问题**（修复是否真的解决 P0 暴露的问题——禁只测组件不管原始症状）④ 无回归（现有测试全绿）。**交接物验真（8.4 节接线）**：5 类结论性交接物在消费前对照原始证据验真，错误结论只标记与阻断、禁静默自修；验真只读既有证据，不重跑波次、不新增审批步骤（热路径豁免，保障端到端流程效率）。
**P5 收口迁移**：PR → CI 全绿 → base 核验 → merge（rebase 优先 / 拒则树等价核验后 squash）→ 主目录 pull → **terminal_state_check.py 真仓实跑 exit 0** → worktree 清理（porcelain 空才 remove，禁盲 force）。
**P6 沉淀晋升**：按载体分级表定级 → 决策表行必附实测先例 → 达晋升触发即改恒量 → 跨会话记忆（MemoryUpdate）与项目日志兜底。**旧错必失败（L2 硬判据 · 决策 177）**：每条新增机械检查（lint/类型/测试/决策表行）必须在真实历史错误上复跑并证明会拦截；无先例可复现的检查不得入册。

## 三、载体分级与晋升管线

| 级 | 载体 | 适用 | 晋升触发 |
|---|---|---|---|
| L1 | 会话记忆（MemoryUpdate / 日志） | 单会话便利、环境级细节 | 跨会话仍需要 → L2 |
| L2 | skill 故障决策表行 | 跨会话排障知识，附实测先例列 | ≥2 执行体复用 → L3 |
| L3 | 协议恒量（手册节） | 跨执行体强制行为 | 改变部署 go/no-go → 配 L4 自测项 |
| L4 | preflight 自测项（机械化） | 部署门槛判据 | 架构级语义 → L5 |
| L5 | ADR / AGENTS.md | 架构调整 | 变更控制流程 |

- **硬规则：同一变通被 ≥2 个执行体复用 = 必须晋升 L3**（12-25 实录：bookkeeping-PR 收口被 7+ 执行体临场变通、直推死路径空转 4+ 次 → v2.5 恒定化）。
- 反向降级：恒量中实测失效的死路径必须剪枝（同 v2.5 对直推 main 的处理）。

> **纠错回写薄指针（8.4 节）**：执行后交接物验真与错误结论回写按 `arch-ssot-governance/references/unified-format.md` 8.4 节 + `ops-improvement-loop` 决策表／五级分级；本技能既有判据／门／流水线零改动（热路径豁免 · ASR 影响: 需评估 · 证据完整性: 正向）。

## 四、终态机械化核验（P5 收口门禁）

```bash
python .planning/skills/ops-improvement-loop/scripts/terminal_state_check.py --repo <repo_root> [--expect "关键词1,关键词2"]
```

核验五组判据，任一 FAIL 即 exit 1（fail-closed）：
1. local main == origin main；2. 主树 porcelain 净；3. worktree 唯一（仅主树）；4. 无主分支扫描（auto/* chore/* wip/* 逐一 `git cherry main` 核验——0 独有提交方可保留为清理候选，**关联开放 PR 的分支豁免**）；5. `--expect` 关键词在指定文件 grep 命中（交付物在位断言）。

## 五、故障模式决策表（实测先例）

| 症状 | 根因 | 处置 | 实测先例 |
|---|---|---|---|
| 会话中断后凭记忆续步误判现势 | 前会话上下文丢失，期间他方可能已推进 | P0 全面核查后才可动作；PR 已推送+开放则续收口，未推送则重估 | 12-25 #212 BEHIND+四绿→update-branch→merge 续步正确 |
| 修复只验证了组件自测，未回归原始症状 | 验证闸门缺「回归原始问题」层 | P4 必含原始问题复验；决策表行优先于通用判断 | 12-25 v2.3 预检首跑自抓 4 实现缺陷（组件测试全绿仍漏） |
| bookkeeping 直推 main 反复被拒 | main 保护分支钩子恒拒（死路径） | 恒定走 PR；死路径剪枝入恒量禁再试 | v2.5 恒定化（4+ 次空转晋升） |
| rebase merge 被 GitHub 拒（非 mergeable） | merge-commit 拓扑源分支不可 rebase | `git diff origin/main <branch> --stat` 空 = 树等价 → `--squash`（同树不变）；不等价 → update-branch | PR #207（树等价 squash dee3916 成功） |
| 手册升版后在飞 prompt 仍旧版，行为代差 | 无版本对齐检查（v2.5 前缺口） | S4 版本对齐：不一致则重注册或队列头部显式声明代差窗，禁静默代差 | v2.4 与在飞 v2.3 prompt 代差（12-25 发现） |
| worktree remove --force 丢未提交工作 | 清理无 porcelain 防线 | remove 前 porcelain 必须为空，非空中止上报（手册 2.1.B v2.5） | 12-25 nru 清理实录（侥幸合规→防线入册） |
| 并发会话互相踩写面 | 写面所有权靠临场判断，未成文 | 按 2.5 节写面所有权表认领；零交集方可并行；新角色进场先查表 | 12-25 三方并发零冲突实录恒量化 |
| 新技能落盘后未入 linkage-map/README 登记面，R-03 门静默漏检 | 登记靠手工记忆，无覆盖度机械断言 | dev-workflow validate F-09b/F-09c 断言拦截（skills/ 目录集 ⊆ linkage-map §二 + README §7.1 版本一致）；落新技能必须同批登记三源（SKILL 记录节 + §7.1 + linkage-map §二） | 12-28 审计：5 技能未入册 + 2 版本漂移（day-shift v1.1 vs 1.2 · night-relay v1.4 vs 1.5）实弹拦截 |
| 巨函数提取重构漏参数（闭包自由变量未转显式参数，分支专用变量最易漏）| 提取时手工列参数，主路径测试不覆盖该分支（AB-17 capability 仅自治委派分支使用）| 提取前 AST 自由变量比对（Load 引用 − 本地绑定 − 内建 ⊆ 参数 ∪ 模块级绑定，载体 tests/orchestration/test_orchestrate_extraction_integrity.py 可复用于任意提取工单）；受影响面定向回归前移到绿笔 commit 之前 | 2026-12-31 AB-17 实测：_rsc_autonomy_gate 漏 capability → NameError 由编排回归 934 用例后置暴露（PR #410 修复 · 账本 AB-17 在案） |
| 执行前反思门在位，但错误结论仍沿技能链传播（执行后无纠错回写／交接物不验真） | 反思门只覆盖开工前；四段闭环只勾稽锚点链，不校验结论内容；无统一纠错回写载体 | 落 `unified-format.md` 8.4 节执行后纠错回写与交接物验真（三判据 + 5 类交接物 + 禁静默自修）；全体 10 技能薄指针接入；S-11 覆盖度断言 + F-09d 接线断言守护；纠错结论按本表行沉淀、≥2 执行体复用晋升 L3 | 2027-01-02 十份 SKILL.md 审计：6 级 A／3 级 B／1 级 C（requirement-bootstrap 最缺）；TDD 红态 S-11 报未覆盖 10 技能、F-09d FAIL，绿态全转 PASS；历史同类先例 = v1.3 并发丢失指针 / 12-28 五技能未入册 |

## 六、与现有技能分工

| 技能 | 领域 | 本技能不碰的 |
|---|---|---|
| night-relay-ops | 夜跑验收门 + 调度排障 | 夜跑调度语义本身 |
| dev-workflow | 开发状态机 A→F+P5 | 功能开发流程 |
| arch-ssot-governance | SSOT 升版治理 | 架构内容判断 |
| 本技能 | 治理迭代元循环（问题→优化→实施→验证→沉淀） | 各领域专业判断 |

## 七、自动验证

```bash
python .planning/skills/ops-improvement-loop/scripts/validate_skill.py
```

退出码 0 = 通过（落位/结构/七相/分级表/决策表 ≥7 行/终态脚本五组判据在位/发布面零复制）。

## 记录

- 2026-12-25 v1.0：随 night-relay-ops v2.5 闭环治理包落位（用户拍板全量闭环包）——七相闭环 P0–P6 + 载体五级分级 + terminal_state_check.py 终态机械化五组判据 fail-closed + validate 结构自校验 + 7 行决策表全附实测先例。
- 2026-12-28 v1.1（登记覆盖度闭环 · 决策 182 · 用户「全部按 必优」拍板）：决策表 append 第 8 行「新技能落盘后未入登记面」——12-28 审计先例（5 技能未入 linkage-map §二 + README §7.1 两处版本漂移）沉淀为跨会话排障知识；处置载体 = dev-workflow validate F-09b/F-09c 断言（同批落地）。
- 2027-01-02（纠错回写闭环 · L2 轻量 · 用户拍板四项推荐值）：接入 unified-format 8.4 节执行后纠错回写与交接物验真薄指针，全体技能生效；既有判据／门／流水线零改动（热路径豁免），未 bump 版本。
