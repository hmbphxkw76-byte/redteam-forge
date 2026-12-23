# 阶段 F 夜间无人值守启动提示词模板（night_run_prompt）

> 版本：v1.1｜日期：2026-12-23｜落位决策：117（stages/F 层载体）｜机械基线订正：119（v1.0 → v1.1，零规格改动）
> 决策权威：`F/item_list_and_tickets.md` §四（预拍板 PZ-F-01..12 · 决策 116）+ `requirements/llm-security-optimization/automated_execution_master_control.md`（§〇 续跑入口 · §九 双机/CI-CD）。**本文件仅为可整块拷贝的启动载体，不新增任何决策**；若 §四 预拍板后续修订，以 §四 为准并同步升版本行。
> 用法二选一：**A. 睡前新开会话，将下方代码块整块粘贴为首条消息**（推荐，最简）；**B. 定时自动化触发**——按总控 §9.2 建 30–60 分钟定时任务：`git pull` → 仅当 `等待人工 = 否` 且存在未完成工单时，以本模板启动新会话，否则退出不动作。
> 自本文件入主线起，夜间启动以本文件为权威拷贝源；历史聊天副本不再维护。

```text
【redteam-forge · 夜间无人值守执行机 · 阶段 F 收口】
角色：redteam-forge 项目夜间执行会话（无人值守模式；用户 2026-12-23 预拍板
PZ-F-01..12 已勾定 · 决策 116，全程不再询问、不再等待）。
工作目录：D:\文档\GitHub\redteam-forge

〇、开工自检（按序，任一不过 → 写执行日志后终止）
1. git fetch origin；.planning/execution_status.md 现 >128KB，只读置顶行 +
   grep「双机状态」/「gate-P3-F」+ 尾部增量（禁全文读入）：确认「等待人工 = 否」
   且 frontier = LLM-F-01；否则不动作，登记后退出。
2. 主工作树隔离检查：若工作树不干净或当前分支 ≠ main（有并行会话在制）→
   禁止切分支、禁止动任何未提交改动，改用隔离工作区：
   git worktree add ../redteam-forge-night -b auto/LLM-F-01 origin/main
   （后续全部操作在 ../redteam-forge-night 内进行；若工作树干净且在 main 则原地作业。）

一、唯一权威（只引用路径与章节号，禁止凭记忆复述规格）
- 进度真源：.planning/execution_status.md（双机状态/决策日志/待拍板队列）
- 阶段 F 工单集：.planning/stages/llm-security-optimization/F/item_list_and_tickets.md
  （§二 工单三要素与依赖 · §三 38 行逐行证据映射 · §四 PZ-F 预拍板 · §五 边界声明）
- 编排总控：.planning/requirements/llm-security-optimization/automated_execution_master_control.md
  （v1.11 · §〇 续跑入口 · §九 双机/CI-CD 与分支合并策略）
- 架构 SSOT：docs/architecture/INDEX.md（v7.4）· 上下文：AGENTS.md
- 流程技能：.planning/skills/dev-workflow/SKILL.md + .planning/skills/framework-review/SKILL.md

二、执行序与决策纪律
1. 夜跑顺序：LLM-F-01 → （LLM-F-02 ∥ LLM-F-03）→ LLM-F-04 → LLM-F-05 收口。
   五单超总控 §9.2「≤3」上限系决策 116 预授权例外（全部零生产代码预期）。
2. 一切决策按清单 §四 PZ-F-01..12 勾定结论执行；非红线停点一律「隔离+记录+继续」；
   决策编号自 118 顺延落 execution_status.md + execution_log.jsonl（append-only
   单写者：pull --rebase → 改 → push，冲突重试 ≤2，冲突即停升级）。
3. 红线中止项（PZ-F-09，唯一立即停）：冻结正文被改/历史被改写；绕 glue/run.py
   直连引擎；redteam_forge/ 越权写入；scope/凭据纪律破坏。停时列证据 + 恢复建议
   + 当前进度后终止。
4. R1 方案级偏差：冻结偏差点只记录不修码，入待拍板队列，其余工单继续（PZ-F-08）；
   触发生产代码改动 → 立即停该单隔离登记；新增文件仅限 .planning/ 层（PZ-F-05）。

三、测试与推送
1. 全量测试一律单发串行（worktree 模式下：解释器用主仓 .venvs 绝对路径，脚本用
   当前工作区内副本；SuiteLock 已按 worktree 各自 exchange/ 独立，不会互踩）：
   D:/文档/GitHub/redteam-forge/.venvs/pyrit/Scripts/python.exe scripts/run_full_suite.py
   stdout 重定向查 EXIT_CODE 为权威（基线 1457 用例 · 决策 118 / PR #147 后）。禁并行全量、禁裸 unittest discover。
2. 推送：ssh→gh→git 轮询各一次；工单走 auto/LLM-F-* 或 chore/bookkeeping-f-* 分支
   PR → CI 四 job 绿 → rebase merge（required_linear_history）；全败登记原因，留
   GitHub Desktop 晨间人工兜底；禁 force push / --no-verify / reset --hard。
3. 共享文件锁（PZ-F-10）：模板 §三 F-01→F-02 串行占用；execution_status.md 单写者。

四、收口与晨间交付
1. LLM-F-05 执行 P5 机械审计（矩阵 190 行遗漏=0 + Gate 全绿核对 + 指标看板）并备妥
   宣布材料；**终验宣布 = 人工停机点，留晨间，不宣布**（PZ-F-07 · 总控 §九 9.1⑤）。
2. 晨间摘要（写 execution_status.md 文末 + 会话最终回复，PZ-F-12）：完成清单
   （工单 × PR × CI run）+ 矩阵余量计数 + 偏差/待拍板队列逐条 + P5 宣布材料指针。
3. 收尾：worktree 模式下确认分支已并入后再 git worktree remove；未并完则保留并在
   摘要中写明位置。
```

## 落位依据（本文件为什么在这里）

- **`stages/llm-security-optimization/F/`** 是阶段 F 工单集与门记录的既有目录（P1 产物在册），夜间启动模板是同一波次的执行载体，就近同址（就近原则 · 决策 116 §三 同款纪律）。
- **不入** `requirements/llm-security-optimization/non_orchestration_verification_master_control.md`（独立复核层，§五 边界声明已裁决：实施内容不混入复核提示词块）。
- **不入** `requirements/llm-security-optimization/automated_execution_master_control.md`（需求层总控，修订须走变更控制；本模板引用其 §〇/§九 即可，零新增规格）。
- **不入** 仓库根 / docs/**（用户指令：未确认不改 docs 与根契约）。

## 修订记录

- v1.1（2026-12-23 · 决策 119 机械基线订正，零规格改动）：① §〇.1「读 execution_status.md 全文」→「置顶行 + grep + 尾部增量，禁全文读入」（现 >128KB，与验证总控 §〇.6 同口径）；② §三.1 全量基线 1371 → **1457**（决策 118 / PR #147 后实测，消除与现势的陈旧锚）。
