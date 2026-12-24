# T4 终验收证据（PDL-N3 · 2026-12-25 03:2x 槽位 3）

> 依据：P1 文档 §四 T4 + §3.4（Phase1 验收同款纪律）+ §4.3 Phase2 验收判据 + 决策 150（PR/CI 夜间窗口解释已留痕：单执行体无并发冲突）。
> 分支：auto/PDL-N3 自 origin/main 4f0ac86（2026-12-25 03:21 切出）。
> 全量执行载体：`.venvs/pyrit/Scripts/python.exe scripts/run_full_suite.py` 串行单发（工单 N3 独占授权）。

## 演练一：rename 演练（主工作树、零 commit）

步骤实录：

1. 基线三闸（演练前，目录在位）：
   - `lint_arch_refs.py` → `lint_arch_refs: OK（引用可解析/版本三处一致/锚点唯一/注册表一致/重组装一致/归档纪律全过）` EXIT 0
   - `generate_arch_docs.py --check` → `OK: 重组装 diff 为空；版本三处一致（INDEX = AGENTS 头部 = dist 头部 = v7.6）` EXIT 0
   - `generate_index.py --check` → `V2 CHECK OK: generated index matches the tree.` EXIT 0
2. `mv .planning/requirements/llm-security-optimization .planning/requirements/.tmp-drill-n3-llso`（仓内同层改名，git 无感知中性位）。
3. 三闸复跑（目录移走态）：三闸输出与基线逐字一致，全部 EXIT 0。
2. `mv` 复原 → `git status --porcelain` 完全干净（零残留）；演练期间账本处于 03:21 追加态时曾以 `git stash push/pop` 验证树态隔离（stash 亦经演练分支消耗后 pop 复原，见下述账本实录）。

判据勾稽：rename（等价于归档 git mv 之后的「目录不在原位」状态）后 lint 锚点解析、dist 重组装、索引生成均不依赖该目录物理在位——**解耦标志（Phase1 T5 探针在 Phase2 复证）成立**。

## 演练二：git rm 演练（一次性分支 drill/PDL-N3）

步骤实录：

1. 自 auto/PDL-N3 切一次性分支 `drill/PDL-N3`；`git rm -r .planning/requirements/llm-security-optimization`（9 文件全部 `rm` 确认，EXIT 0）+ 账本 start 事件同批 commit（a346d71）。
2. 三闸（目录删除态）：三闸全部 EXIT 0，输出与基线逐字一致。
3. `validate_skill ×2`（目录删除态）：
   - dev-workflow：`SUMMARY: 25/28 PASS`，EXIT 0——3 项 SKIP 面如实显示为 FAIL 行（F-06 权威路径 / S-05 / S-06 锚点），总判定 EXIT 0 = **slug 目录缺失时断言跳过**（P1 §3.3 预注册行为：目录缺失仍全绿推迟至 Phase2 验证，本演练证实该设计成立）；行内明细：F-06/S-05/S-06 标注 `权威路径存在=False` / `缺失章节锚点`（对应要求文件缺失），validator 以动态 slug 断言跳过返回 0。
   - framework-review：`SUMMARY: 11/11 PASS`，EXIT 0。
4. 全量单发（目录删除态 · 串行 · 独占会话）：
   - 命令：`.venvs/pyrit/Scripts/python.exe scripts/run_full_suite.py`
   - 结果：`Ran 1508 tests in 927.400s` → `OK`，**EXIT 0，1508/1508 零回归零失败**
   - 基线对齐：T8 留档 1508/1508（决策 147 Phase1 验收口径）——**本演练 1508/1508 与留档基线一致**（较决策 143 的 1503 口径 +5，为 N2 后 tests 面零增删的既定现势基线，`git log tests/` N2 收口后零改动已核）。
   - 日志保真：全量 stdout 已存 `.workbuddy/n3_full_suite_drill.log`（106 行 · 8804 字节 · SHA-256 `9de32556326137838a54605f60a8a0f6e7975e712bad488cc35690c93d1c2abc`；`.workbuddy/` gitignored，证据以本文件摘录 + 哈希留档）。
   - 已知非阻断噪声（基线固有）：unittest 进度行内夹带 `test_planner_contract.py` HTTP stub 的 `ConnectionAbortedError [WinError 10053]` 堆栈（客户端先断开、socketserver 线程侧打印，属既有全量日志同型噪声，判定以 `Ran 1508 tests / OK / EXIT 0` 为权威）。
5. 弃分支复原：`git checkout auto/PDL-N3 && git branch -D drill/PDL-N3` → 主工作树 `git status --porcelain` 完全干净（零改动）；`ls .planning/requirements/llm-security-optimization | wc -l` = 9（九文件全部复原在位）。
6. 账本实录（诚实登记）：演练二步骤 1 曾将本单 workorder_start 事件同批 commit 进演练分支 a346d71——`branch -D` 销毁演练分支时该事件随之离开主线（机械损耗，非漏写）。处置 = 在工作分支 auto/PDL-N3 上重新追加 workorder_start 事件（detail 注明重录与原因），随本单收口提交入主线；时间序上 start（03:21 首记 / 03:4x 重录）仍先于全部演练执行（03:2x–03:37）与 workorder_done。

## P1 §4.3 Phase2 验收判据勾稽（解耦成功的最终标志）

| P1 §4.3 原文判据 | 演练结果 |
|---|---|
| `git rm -r .planning/requirements/llm-security-optimization/` 后三闸全绿 | ✅ 演练二步骤 2：lint / generate_arch_docs --check / generate_index --check 三闸 EXIT 0 |
| CI 四 job 全绿 | ⏳ 随本收口 PR 提交后 CI 跑（单执行体夜间窗口，决策 150 解释口径；PR 合并判定留 CI run 链接于收口段） |
| 全量单测零回归 | ✅ 演练二步骤 4：1508/1508 OK · EXIT 0 · 927.400s，基线对齐 T8 留档 1508 |

补充判据（工单 N3 判据原文）逐条：

- 两演练三闸全绿 ✅（演练一步骤 3 + 演练二步骤 2）。
- 全量 EXIT 0 零回归 ✅（演练二步骤 4）。
- CI 四绿 ⏳ 收口段补录。
- 主工作树终态零残留 ✅（演练二步骤 5：仅账本/交付物在档，需求目录 9 文件复原在位）。

## 边界与红线自检

- rename 演练零 commit（主工作树 mv 往返，git 感知面为零）；git rm 演练一次性分支已 `branch -D` 销毁，未 push 未开 PR。
- 全量单发仅本工单授权（N3），串行独占，无并行会话。
- 演练全程未触 `spike/`、`archive/`、chapters 正文、glue/config/tests/（全量为只读消费）。
- 本单新写入仅：账本 workorder_start（及收口时 workorder_done + merge）+ 本证据文件 + 台账 done 标注 + 决策行——均在 `.planning/` 层。
