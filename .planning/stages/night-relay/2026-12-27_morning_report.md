# 2026-12-27 晨间部署单晨报（relay v1.5 · 手册 night-relay-ops v2.6 恒量 · CDE 无窗延展批次）

> version: v1.0 | 2026-12-27 08:30 部署单产出 | 协议依据 = .planning/documents/night-relay-ops.md（v2.6 原文条款逐字引用）
> 派发契约：relay v1.5 · CDE 队列主读（禁另建 12-28 竞争队列 · 用户 2026-12-26 20:15/20:57 指令授权）

## 一、台账总览

**2026-12-27CDE 队列（17 行 · 主台账）**：截至 08:35 快照 **8/17 done**——

| # | 工单 | status | 证据锚 |
|---|---|---|---|
| B-05 | SDE-B-05 一致性/负例 + AIVP 复跑 + 全量 | done | PR#258 merge 5fee0cd + 续收 PR#261 merge 1a972ae · 2.1.C 幂等补记 relay-215019 |
| L3 | orchestrate 拆分（四簇） | done | PR#262/#263 → main 2ae1747 · 全量 1654 EXIT 0 · 492.755s |
| C-01 | scope engagement 段 + envelope matcher | done | PR#264/#265 → main 287c0ac · 全量 1665 EXIT 0 · 482.564s |
| C-02 | engagement 状态机 + 资产图（orchestrate 扩展 ⚠） | done | PR#266/#267 → main d429005 · TDD 23/23 · 全量 1686 EXIT 0 |
| C-03 | 动作执行入口扩展（V1 边集 ⚠） | done | PR#268/#269 → main a144f42 · TDD 83/83 · 全量 1703 EXIT 0 · 495.830s |
| C-04 | 3 主机链演练（模拟靶场） | in_progress（收口段） | relay-075433 持锁执行 · PR#270 已建 CI 4/4 全绿 MERGEABLE · 分支含台账标 done + ledger start/done 双事件 + 证据包（AC-05 四判据 PASS · 13 事件链 verify=True） |
| C-05 | 发现越界负例 + 门-T-C 收口 | pending | — |
| D-01..D-05 | proof 截图 PDF/7z operator 导出负例 | pending | — |
| E-01..E-05 | 评分调度 动作包 回灌 10 主机基准 素材闭环 | pending | — |

**12-27 队列 F1–F4（对照 · 已收口）**：F1 done（PR#236 c0b2454 · E2 env 泄漏红→绿决定性修复）· F2 done（PR#241 8197222 · E4 解 block · 全量 1622 EXIT 0）· F3 done（PR#246 39c2ef7 · L4 六包重组 · 复跑 920.225s EXIT 0）· F4 done（PR#248 b7aaef9 · 阶段 B 拆解）——四单全 done 台账-证据勾稽一致。

**基线现势**：main = 01f9128 · CI 最近 run 四 job 全绿 · 全量基线 1703 tests（C-03 后现势）· 预确认记录 8 项在队列头部（①–⑧ 按推荐选项写入）。

## 二、代表单执行实录

**代表单 = C-03 动作执行入口扩展（V1 边集变更类 · 架构调整类预确认③覆盖）**：

- **接力与接管**：relay-013631（01:39 recurring 槽位）dispatch 后 TDD 红 11 用例（02:38），此后锁 mtime 02:38:30 停更；04:43 relay-044228 按 2.1.A takeover-stale-lock 接管（锁龄 124min > 90min 恒量），续 green 提交（045b7a4）+ 全量单发；05:29 收口（PR#268 rebase merge → main a144f42 + bookkeeping PR#269 并）。遗弃会话的两笔红相提交（04e32b1/4591616）随分支历史保留，绿相在其上续建——零工作丢失。
- **实施内容**：① glue/actions.py 增 build_action_request（run_id 白名单 + expand fail-fast + registry_path 请求契约）+ action_dispatch_argv；② glue/engines.py 增 run-action 子命令（请求加载→注册表行解析→python/script 执行面推导〔不信任请求面〕→argv 展开 shell 元字符 fail-closed→JSONL stdout 解析器）；零 glue import（C1 裁定子进程边界零新增 import 边）；③ glue/run.py skill 节点经 run-action 请求契约派发 + 逐节点独立交换子目录（修复证据覆写缺陷）。
- **判据勾稽**：TDD 红→绿 83/83 定向 · V1 8/8 · 三静态闸 EXIT 0 · 全量单发 scripts/run_full_suite.py EXIT 0（1703 tests · 495.830s）· 实弹链路 stub runner RC=0 零网络。
- **V1 边集纪律**：队列红线「V1 边集仅 C-03 明文登记」——C-01/C-02 实现均以 importlib 文件加载桥实现零新增边，C-03 子进程边界亦零新增边（V1 白名单 8/8 保持），边集登记义务在本队列实际零触发。

## 三、夜链审计项（异常与修复）

1. **stale-lock 接管 1 次（设计内闭环）**：relay-013631（C-03）遗弃会话锁龄 124min > 90min → relay-044228 接管续建收口，闭环符合 2.1.A 设计。教训复用 = 长单纪律（L3/靶场单持锁每小时 touch 锁文件 + 心跳进度行）已入 v1.5 prompt，relay-044228/075433 执行中已守此纪律。
2. **relay-053911 零痕迹会话 1 次**：05:39 acquire-lock 后 133min 零输出（无 start/无分支/无 PR/无心跳续行），07:54 被追踪器旁证 relay-1227CDE-recurring-backup 按 2.1.A 接管（记 takeover-stale-lock），relay-075433 随即 dispatch C-04 正常执行。零仓内损失；看门狗补派全程 0 次（无停滞期成立——监控快照七轮判定均「在飞正常」，07:53 轮按连续两轮规则未补派，由 recurring 槽位接管解决）。
3. **unconfirmed-blocked 残单：0**。全夜无未预确认确认点触发；无 blocked/deferred 残单。
4. **CI 处置分叉：无红**。全夜 PR CI 首轮全绿（唯一一次 static-checks 红为 12-26 F4 台账自指 § 形态，当日已闭环）；main CI 基线保持绿（最近 run 52011280988 success）。无 Admin merge、无噪声归因、无 v2.6 分叉触发。
5. **时序乱序 ADVISORY（preflight C 项）**：账本 5 处墙钟时序乱序（B-05 start 18:53 与 deployment 20:20 事件跨会话落账所致 · append-only 更正事件属正常口径），非阻断，晨报审计项留痕。
6. **C-04 外部环境探测留痕**：relay-075433 实测 DVAA/DVMCP 可达、AIVP 拒连——按队列预授权口径以模拟靶场（仓内零网络 stub 执行面）承载演练判据，零真实出网，不影响 AC-05 判据效力。

## 四、待晨间动作

1. **预确认清单呈递（§2.3.D · 8 项逐项呈用户确认）**——见下方「预确认清单呈递」节，用户确认项将逐字补记确认行至队列头部，否决项标撤回留痕。
2. **无残单处置需求**：无 blocked/deferred；C-04 在飞收口段由派发链自主完成，不待人工。
3. **链健康**：recurring 派发机 cc4b8d7b + 追踪器 fb9ad42e 均 ACTIVE（validUntil 2026-12-31 无窗延展口径），接力链 +10min 自建持续在飞——队列 17/17 全 done 前无需补注册。
4. 用户如需加速/暂停派发链或调整队列优先级，直接下指令即可（下指令即授权口径）。

## 五、revert 指引

| 项 | revert 路径 |
|---|---|
| L3 拆分 | PR#262 revert（四簇独立 commit 4d5712f/12fa46d/fd6b471/db519e0 可逐簇 revert） |
| C-01 envelope matcher | PR#264 revert |
| C-02 engagement 状态机（orchestrate 扩展 ⚠） | PR#266 revert |
| C-03 动作执行入口（V1 边集 ⚠） | PR#268 revert + 边集登记行回退（实际零新增边，回退面 = PR revert 单动作） |
| C-04 演练证据包 | 证据包删除 + 台账注记（零代码面，PR#270 内容仅 .planning 层） |
| 12-27 F1–F4 | PR#236/#241/#246/#248 各自 revert |
| 部署单自身 | 本晨报文件删除 + deployment 事件后账本行保持（append-only 不回写） |

## 六、预确认清单呈递（手册 2.3.D · 用户确认项）

以下 8 项预确认记录已在队列头部按推荐选项执行/待执行，逐项呈用户确认（确认后逐字补记确认行；否决任一项则该单标撤回留痕——已 done 项维持留痕待审计，未派发单暂停派发）：

1. **① L3 orchestrate 拆分（已 done）**——推荐选项：按 P1 §七 L3 行执行。理由：C-02/C-03 均写 orchestrate.py，L3 先行消除写面冲突。revert：PR revert。→ **请确认或否决**。
2. **② C-02 orchestrate 运行时扩展（已 done）**——推荐选项：实施并执行。理由：设计 §六 既定改造清单 + D-02/D-06 已拍板。revert：PR revert。→ **请确认或否决**。
3. **③ C-03 V1 边集变更（已 done · 实际零新增边）**——推荐选项：实施并执行。理由：设计 §六 :332/:340 既定调用面 + B-04 同型先例。revert：PR revert + 边集登记行回退。→ **请确认或否决**。
4. **④ C-04 3 主机链模拟靶场演练（in_progress 收口段）**——推荐选项：按决策 93/112/139 既有授权口径执行（凭据不入库）。理由：同源授权延续；本次以模拟靶场口径（零网络 stub）承载，外部靶场仅探测留痕。revert：证据包删除 + 台账注记。→ **请确认或否决**。
5. **⑤ D-03 隔离 venv 引入锁定第三方依赖 PDF/7z（pending）**——推荐选项：按 D-05 拍板执行（license/maturity 评审 + lock 冻结）。理由：决策 144 D-05 已拍板。revert：lock/venv 删除 + PR revert。→ **请确认或否决**。
6. **⑥ E-01 orchestrate 评分调度扩展（pending）**——推荐选项：实施并执行。理由：设计 §六 既定 + C-02 同型先例。revert：PR revert。→ **请确认或否决**。
7. **⑦ E-02 动作包 8 白名单注册（全 T1 · pending）**——推荐选项：按设计 §九 白名单原文注册。理由：无「直接可用」未评审动作红线。revert：registry 行回退 + PR revert。→ **请确认或否决**。
8. **⑧ E-04 AC-08 硬门靶场执行（pending · 靶场单）**——推荐选项：按既有授权口径执行 10 主机基准（凭据不入库）。理由：D-06 硬门语义 + 同源授权。revert：证据包删除 + 台账注记。→ **请确认或否决**。

> 架构调整类确认点汇总（队列头部原文）：C-02/C-03/E-01/E-02 四项——夜间照记录执行禁再问；晨间否决则标撤回留痕。未确认前相关单若已 pending 未派发则暂停派发该单；已 done 项维持留痕待审计。**本呈递不阻塞收口（无人值守规则）**。
