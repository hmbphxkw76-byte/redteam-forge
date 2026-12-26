# 夜跑晨报（2026-12-26 · relay v1.5 · 手册 night-relay-ops v2.5 恒量 · 决策 144/145 基座）

> 部署单 68aa3bee 08:30 触发（once）· 读面 = 2026-12-26E_queue.md 台账终态 + execution_log.jsonl 2026-12-25T10:45 之后事件全集 + night_relay_monitor_2026-12-26E.md 快照全集 + heartbeat 尾部。
> 写面（手册 2.5 节所有权表）= 晨报 + 次夜队列 + ledger deployment/decision 事件（本文件 + 2026-12-27_queue.md + 两账本追加）。

## 一、台账总览（E 批次 E1–E7 为主 + 日间 M1–M4 对照）

| # | 工单 | 结果 | 证据/收口 |
|---|---|---|---|
| E1 | platform SDE-A-02 四契约 schema 与 fail-closed 校验器（TDD） | ✅ done（19:10） | PR #227 rebase merge（红 4d7a230 / 绿 c618bda · 定向 25+13+8 绿 · V1 边 skillbook→skillspec→payloads 登记 · AGENTS 回填） |
| E2 | platform SDE-A-03 scope 信封与 Proof Card schema 校验器（TDD） | ✅ done（20:15） | PR #229 rebase merge 0c677de（红 68cef96 / 绿 240e4bd · 定向 23+20 绿 + scope 既有 57 零回归 · V1 零新增边 · Admin merge 终裁同型） |
| E3 | platform SDE-A-04 PDF/7z 依赖评审与锁定 | ✅ done（21:58） | PR #231 rebase merge a7ac19e（评审记录 dependency_review.md 四维留证 · ReportLab 5.2.0 + py7zr 1.1.4 精确锁 · lock 草案零 engines.yaml 改动） |
| E4 | platform SDE-A-05 V1 边登记总核对 + 全量回归 | ⛔ blocked（00:40） | PR #233 rebase merge e70b773 + bookkeeping #234 cd8a780（步骤①②③ done：V1 总核对 PASS + 预生成清单 + 占位×2 + AGENTS --check；步骤④全量两跑 EXIT 1 · 1618 tests · failures=2+errors=1） |
| E5 | glue-tests-refactor L4 tests 分组 6 包 | ⏸ deferred | 依赖 E4 blocked（解链条件 = E4 复跑全量 EXIT 0） |
| E6 | glue-tests-refactor L2 leaf 提取评估 | ⏸ deferred | 同上 |
| E7 | glue-tests-refactor L3 orchestrate 拆分 + SSOT §0.4 变更控制 | ⏸ deferred | 依赖 E5/E6（上游链两重阻塞） |

对照（日间 M1–M4 · 2026-12-26 队列）：M1 只读 kickoff / M2 L1 段注释 / M3 P4 升版 SSOT v7.7 / M4 总控实例化 + slug 绑定——4/4 全 done（16:08 尾单合并 · 决策 160①②兑现）。本晨报 E 批次为 2026-12-25 18:38 用户指令「未完成的任务……从19点有序开始」落地的晚间批次（用户在场一次性全量预确认 E1–E7）。

## 二、代表单执行实录（E4 blocked · TDD 实施与全量回归实况）

**E4（SDE-A-05 · 22:57 开工 → 00:40 blocked → 00:55 收口）**：
- 步骤① V1 边登记总核对 **PASS**：已落盘模块（E1 skillspec/skillbook、E2 proof/scope）4 边精确断言复跑全绿；未落盘模块（actions/engagement/report_export）预生成清单留痕 `A/sde_a05_v1_pregenerated_registration.md`（不动 V1 · 预期均零 glue import 边）。
- 步骤② 测试载体占位落盘：`tests/test_multi_host_campaign.py` + `tests/test_report_export.py`（design :344 清单去重后仅剩两件）。
- 步骤③ AGENTS 生成区幂等回填 `--check` EXIT 0。
- 步骤④ **全量回归未达成**：`scripts/run_full_suite.py` 单发两跑均 EXIT 1（1618 tests · failures=2 + errors=1 · TestCliApprovalGate 三例与 CI main 基线恒红同签名）。
- **根因决定性定位**（双模块组合实验 130 tests 精确复现 CI 签名）：E2 交付 `tests/test_engagement_scope_envelope.py` 的 `with_keys()` 设置 `ACTIVE_KEY`/`REDTEAM_SCOPE_KEYS` 后**零还原**（对照 `tests/test_scope.py` setUp/tearDown pop 卫生模式）——字母序全量中该文件先于 `test_human_governance.py` 执行，父进程 env 泄漏 → approval-gate CLI 子进程读到 `ACTIVE_KEY=k1` 不在 `REDTEAM_APPROVAL_KEYS`（orchestrate.py:2565 口径）→ fail-closed exit 2。**归因订正**：E2/E3 时点记录的「runner 环境漂移」归因不成立（实为本机同样恒红的确定性测试顺序污染，E2 合入时点引入）；E2/E3 PR 内容本身无缺陷，Admin merge 结论不回收。
- 停链处置：修复文件在 E4 预确认写入面外 → 按队列停链协议标 blocked + `workorder_blocked` 事件 + E5–E7 标 deferred → blocked 状态批次收口走恒定 PR 路径（PR #233 rebase merge e70b773）。

## 三、夜链审计项（异常与修复）

1. **E4 blocked + CI main 基线恒红（同根因）**：main 最近 6 个 run（51821751770 起）static-checks 均 failure（TestCliApprovalGate failures=2+errors=1 · KeyError: branches），其中三个 job 因 needs 链 skipped——与 E4 全量本地 EXIT 1 同签名，归因已由「runner 环境漂移」订正为「E2 测试 env 泄漏确定性污染」。**修复路径已明**：`tests/test_engagement_scope_envelope.py` 补 env 卫生（`with_keys()` 后经 `addCleanup` pop 还原，对齐 test_scope.py 既有模式）+ 可选加固 `tests/test_human_governance.py` `_run_cli` 显式注入 ACTIVE_KEY（子进程 env 免疫父进程污染）。修复面 = tests×1～2 文件。
2. **stale-lock 接管一次（设计内防线生效）**：22:54 锁 relay-225424 龄 >90min（E4 全量跑约 25min×2 + 根因定位超时窗）→ 00:25 按 2.1.A 恒量 takeover-stale-lock 接管续收——接管记录在案，零数据损失（E4 中间产物 b1a093f/98a7abf 两笔提交续用入 PR #233）。
3. **心跳 queue-amend-start 未兑现观察**：22:55 心跳记「E8=L1 补排 + 预确认①②③落盘 + 晨间部署单时刻修正」——但该次会话随后转入 E4 全量长跑，amend 未见落盘痕迹（队列文件 008b15e 后无 amend commit；ledger 无对应事件；且「E8=L1 补排」与现行 L 序（L1 已由 M2 done）矛盾，疑为该实例规划口径偏差后未执行）。本晨间部署单按手册 2.3.A「以台账终态为准」处置：**不采纳该未兑现的 amend 规划**，E 批次台账以 e70b773 终态为准；L4/L2/L3 残单按现行依赖关系排入次夜队列（见 §四）。此观察项入账本留痕。
4. **看门狗全晚 0 次补派**：E4 blocked 后各整点触发均为 blocked-standby 幂等退出（01:38/02:38/03:37/04:37/05:37/06:38/07:38），调度层存活且行为正确；监控快照 9 轮全部「非停滞」判定正确（存在 blocked/deferred → 报警口径不适用）。
5. **残留野分支观察（不处置）**：本地 auto/1226-ssot-gov(-2) + 远端 origin/auto/1226-E1 / origin/chore/1226-E1-merge-event / origin/auto/1226-ssot-gov(-2)（历史会话残留，非本队列在飞证据；按追踪器口径记录不处置）。可选晨间清理项见 §四。

## 四、待晨间动作

1. **残单处置拍板（本部署单已按残单排前自主排入次夜队列，晨间可否决改排）**：E4 解 block 修复单（F1：tests/test_engagement_scope_envelope.py env 卫生 addCleanup + 可选 _run_cli 加固）→ E4 复跑（F2）→ E5 L4 → E6 L2 → E7 L3 按序入 2026-12-27 队列（≤4 单反堆积：F1/F2 + L4 排前，L2 下一夜）。**用户晨间如需改排或否决，晨间会话可直接修订 2026-12-27_queue.md（部署前窗口）**。
2. **CI main 基线恢复确认**：F1 修复 PR 合并后 main CI 四绿恢复（TestCliApprovalGate 专项关闭）——晨间可复核最近 run 结论。
3. **野分支可选清理**：本地/远端 auto/1226-ssot-gov(-2) 与远端 auto/1226-E1 残留（零风险 git branch -d/-D + git push origin --delete；对账后清理，非阻塞项）。
4. **阶段 B 拆解启动确认**：SDE 阶段 B（B-01..B-05）拆解单已排入次夜队列（B 条目条目级拆解产物 = 阶段 B item_list_and_tickets.md）——设计 §九 阶段 B 行为权威，拆解本身 = 部署层职责已兑现；晨间用户可复核拆解结果（随晨报审计，非事前干预）。

## 五、revert 指引

- E4 blocked 批次 revert：PR #233 revert（台账 E4 blocked 行 + workorder_blocked 事件 + 占位×2 + 预生成清单——其中占位×2 与预生成清单属设计内交付物，revert 前须核对 design :344 预注册清单口径）。
- E1/E2/E3 done 单 revert：PR #227/#229/#231 逐单 revert（TDD 两笔提交随 PR 整体回滚；E2 revert 将回收 scope 信封校验与 proof.py 骨架——阶段 A 依赖链将退回 A-02 前态）。
- 次夜队列（2026-12-27_queue.md）调整：晨间窗口直接修订队列文件（部署会话写面）；注册四件套在注册后如需撤回，用 automation_update(mode=delete) 逐件删除（id 见执行台账）。
- CI 基线红处置 revert：F1 修复单若需回退，PR revert 即可（修复面仅 tests×1～2 文件，零生产代码）。
