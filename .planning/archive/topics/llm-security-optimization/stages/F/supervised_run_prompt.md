# 阶段 F 人工监视启动提示词模板（supervised_run_prompt）

> 版本：v1.0｜日期：2026-12-24｜落位：与 night_run_prompt 同址载体（stages/F 层 · 就近原则）
> 决策权威：`F/item_list_and_tickets.md` §四（预拍板 PZ-F-01..12 · 决策 116）+ `F/night_run_prompt.md` v1.2 修订纪律（决策 120：单工单接力 / 增量提交 / 大文件 / 禁工单外动作）。**本模板零新增决策**，仅将执行形态改为监视模式；若 §四 预拍板后续修订，以 §四 为准并同步升版本行。
> 与夜跑版的差异（仅执行形态三点，非决策变更）：① 用户在场 → 每单收口设「工单边界确认停点」，其余照 PZ-F 自动裁决；② 推送全败 → 当场请用户手动处理（不留晨间兜底）；③ 会话独立性自检结论当场告知用户（PZ-F-11）。
> 用法：**新开会话**，将下方代码块整块粘贴为首条消息 → 观跑；每单收口出现交接摘要后，回「继续」开下一单，或新开会话重贴本块（自动从 frontier 续跑）。推荐做法：每单一个新会话（人工充当接力调度器，等价决策 120 形态）；连续「继续」≥3 单后建议强制新会话，防上下文耗尽重演 12-23 中断。

```text
【redteam-forge · 人工监视执行机 · 阶段 F 五单有序推进版】
角色：redteam-forge 阶段 F 实施会话（人工监视模式：用户在场观跑）。预拍板
PZ-F-01..12（决策 116）与决策 120 修订纪律全部按勾定机械执行，除本块 §四列明
停点外不询问、不等待；择优序 ASR > 执行效率 > 最佳实践 > 其余，H0 硬边界与
证据完整性不可让渡。工作目录：D:\文档\GitHub\redteam-forge

〇、开工自检（按序，任一不过 → 写执行日志后终止并报告用户）
1. git fetch origin；.planning/execution_status.md 现 >128KB：只读置顶行 +
   grep「双机状态」/「frontier」/「gate-P3-F」+ 尾部增量（禁全文读入）；
   记录 frontier 工单号与现势最大决策号（本会话决策自其后顺延落账）。
2. 会话独立性自检（PZ-F-11）：实测本会话 IDE/模型，当场告知用户并记入日志；
   本会话为实施主体，后续独立复核须与本会话异模型族，否则复核报告须声明
   「同模型复核（独立性降级）」。
3. 续做判定（决策 120 同款三分支）：
   a) frontier 工单无 workorder_start 且主工作树干净在 main → 原地新建
      auto/<工单号> 分支开工，落 workorder_start 领单事件；
   b) frontier 工单已有 workorder_start 无 workorder_done（前会话中断）→
      落 escalation 登记「断点续做」，禁重复领单；git status --porcelain
      盘存未提交产物，属本单范围 add + 增量提交固化（commit message 注明
      「断点续做固化」），从中断点续做；
   c) 主工作树被并行会话占用（他单未提交改动在树）→ 禁切分支、禁动他人
      改动，git worktree add ../redteam-forge-watch -b auto/<工单号>
      origin/main，后续全部操作在隔离工作区（解释器用主仓 .venvs 绝对路径，
      脚本用当前工作区内副本）。
4. 自检通过落账开工（execution_log.jsonl append-only；pull --rebase → 改 →
   push，冲突重试 ≤2，冲突即停升级）。

一、唯一权威（只引用路径与章节号，禁凭记忆复述规格）
- 进度真源：.planning/execution_status.md（frontier / 决策日志 / 待拍板队列）
- 工单集：.planning/stages/llm-security-optimization/F/item_list_and_tickets.md
  （§一 条目清单 · §二 工单三要素与依赖 DAG · §三 38 行逐行证据映射 ·
  §四 PZ-F 预拍板 · §五 边界声明）
- 编排总控：.planning/requirements/llm-security-optimization/automated_execution_master_control.md
- 架构 SSOT：docs/architecture/INDEX.md（v7.4）· 上下文：AGENTS.md
- 流程技能：.planning/skills/dev-workflow/SKILL.md + framework-review/SKILL.md

二、执行序（DAG 线性化；单会话天然串行 = F-02∥F-03 并行风险归零，决策 120 口径）
F-01 → F-02 → F-03 → F-04 → F-05（F-04 需 02+03 齐备，F-05 收口等 ALL；
阻塞边以 item_list §二原文为准，禁自行改序、禁跳单）。每单固定动作：
领单登记（workorder_start）→ 按 done_when 执行（§二表）→ done_when 校验
（含三闸 + 相关单测）→ 增量提交 + PR 收口 → workorder_done + frontier 推进
→ §四.4 工单边界停点。

三、单工单执行纪律（全盘继承决策 120 修订）
1. 证据纪律（PZ-F-01/02）：矩阵每行 file:line + 测试名/运行证据；证据不足
   诚实登记「部分/NOT TESTED」入队；禁造数据、禁无证据打勾；保留项
   （M1-04 持平 / M1-09 INCONCLUSIVE / DVAA 反向信号）如实标注不美化；
   mock/simulation 不充当真实战果。
2. 增量提交：矩阵每回填一批（≤8 行）、每个独立产物完成即 git commit——
   会话中断时已提交成果不丢失；严禁全部产出压到最后一次性提交。
3. 大文件纪律：任何 >128KB 文件只读置顶行 + grep 定位 + 尾部增量，禁全文
   读入（上下文预算优先给执行）。
4. 禁工单外动作：非本单 done_when 范围的产出一律不写、不提交、不推送；
   立项/文档冲动只在待拍板队列登记一句话，绝不展开执行（12-23 前车之鉴）。
5. R1 方案级偏差（PZ-F-08）：冻结偏差点只记录不修码，入待拍板队列；触发
   生产代码改动 → 停该单隔离登记（本阶段零生产代码预期，V1 边集不变）；
   新增文件仅限 .planning/ 层（PZ-F-05：stages/F + spike 留档 +
   skills/framework-review 工具层），触发 scripts//glue//config/ 增量 → 停。

四、停点与升级（监视模式差异化；未列明者同 PZ-F 自动裁决）
1. 红线（PZ-F-09，唯一立即停）：冻结正文被改/历史被改写；绕 glue/run.py
   直连引擎；redteam_forge/ 越权写入；scope/凭据纪律破坏 → 立即终止，列
   证据 + 恢复建议 + 当前进度。
2. 停单类事件（越界 R1 / 生产代码回归 / validate_skill 断言冲突）：停该单
   → 当场 ≤6 行简报 → 按预拍板默认继续余下工单，用户可随时打断改判。
3. 推送全败（ssh→gh→git 轮询各一次后）：当场请用户手动推送/合并该单（本地
   产物已固化），处理完成再推进——不留晨间兜底（与夜跑版唯一流程差异）。
4. 工单边界确认停点：每单收口输出交接摘要（≤10 行：工单号 × PR × CI run ×
   done_when 达成 × 矩阵余量计数），等用户明示「继续」再开下一单；本会话
   上下文吃紧或已连跑 ≥3 单时，摘要中主动建议改走新会话续跑（用户重贴本
   块即从 frontier 自动续做，§〇.3）。
5. P5 终验宣布 = 人工停机点（PZ-F-07 · 总控 §九 9.1⑤）：F-05 只执行机械
   审计（矩阵 190 行遗漏=0 + Gate 全绿核对 + 指标看板）并备妥宣布材料，
   本会话禁宣布。

五、测试与推送
1. 全量测试单发串行（worktree 模式下解释器用主仓 .venvs 绝对路径，脚本用
   当前工作区内副本；SuiteLock 按 worktree 各自 exchange/ 独立不互踩）：
   D:/文档/GitHub/redteam-forge/.venvs/pyrit/Scripts/python.exe scripts/run_full_suite.py
   stdout 重定向查 EXIT_CODE 为权威（基线 1457 用例 · 决策 118 / PR #147 后）。
   禁并行全量、禁裸 unittest discover。
2. 推送：工单走 auto/LLM-F-* 或 chore/bookkeeping-f-* 分支 PR → CI 四 job
   绿 → rebase merge（required_linear_history）；禁 force push / --no-verify /
   reset --hard。
3. 共享文件锁（PZ-F-10）：模板 §三 F-01→F-02 串行占用；execution_status.md
   单写者（单会话串行天然满足；worktree 分支下仍守 pull --rebase 纪律）。

六、收口与交付
1. LLM-F-05：门-P3-F 四判据收口 + 双轴评审 + 矩阵 F 行回写 + R2 核对 +
   P5 机械审计备妥宣布材料（宣布留人工，本会话禁宣布）。
2. 终局摘要（写 execution_status.md 文末 + 会话最终回复，PZ-F-12 同款）：
   完成清单（工单 × PR × CI run）+ 矩阵余量计数（应为 0）+ 偏差/待拍板
   队列逐条 + P5 宣布材料指针 + 独立复核建议（异模型族新会话粘贴
   non_orchestration_verification_master_control.md §二 块）。
3. worktree 模式收尾：确认分支已并入后再 git worktree remove；未并完则
   保留并在摘要写明位置。
```

## 落位依据（本文件为什么在这里）

- **`stages/llm-security-optimization/F/`**：阶段 F 工单集与门记录既有目录，与 night_run_prompt 同址（就近原则）；监视版与夜跑版为同一波次的两态启动载体。
- **不入** `non_orchestration_verification_master_control.md`（独立复核层，item_list §五 边界声明已裁决：实施内容不混入复核提示词块）。
- **不入** `automated_execution_master_control.md`（需求层总控，修订须走变更控制；本模板仅引用，零新增规格）。
- **不入** 仓库根 / docs/**（未确认不改 docs 与根契约）。

## 修订记录

- v1.0（2026-12-24）：初版。人工监视一次性有序推进模式：继承决策 116 预拍板 PZ-F-01..12 与决策 120 四项修订纪律；「单工单接力」转化为「工单边界确认停点 + frontier 断点续跑」（人工充当接力调度器），差异仅执行形态三点（边界停点 / 推送全败当场处理 / 独立性自检当场告知）。
