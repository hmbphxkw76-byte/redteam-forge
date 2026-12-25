# SDE-A-05 V1 边预生成登记清单（E4 步骤 1 补记 · checklist 第 7 行口径）

> version: 0.1.0 | 2026-12-26 | slug: `skill-driven-engagement-platform` | stage: A
> 性质：**checklist 型补记**——预生成「未落盘模块」V1 边登记清单；**不动 V1 白名单**（本单零 test_integration_verify.py 改动）；已落盘模块边已随 E1/E2 登记完毕，本文件只做总核对留痕 + 后续落盘工单的预登记依据。
> 依据：item_list §二 SDE-A-05 行 + kickoff checklist（`sde_a01_readonly_kickoff_checklist.md`）第 7/9 行「随 SDE-A-02..05 代码落盘同步登记（SDE-A-05 总核对）」+ 2026-12-26E 队列工单 E4 步骤 1。
> 行号锚：test_integration_verify.py 精确边集断言 `:298-331`（执行日现势实测）。

## 一、已落盘模块 V1 登记核对结果（执行日复跑留痕）

| 模块 | 登记边 | 来源工单 | 核对结果 |
|---|---|---|---|
| glue/skillspec.py | skillspec→payloads | E1（PR #227 收口） | ✅ 精确断言在册 · 复跑 OK |
| glue/skillbook.py | skillbook→skillspec | E1（PR #227 收口） | ✅ 精确断言在册 · 复跑 OK |
| glue/proof.py | proof→∅（零新增边 fail-closed） | E2（PR #229 收口） | ✅ 精确断言在册 · 复跑 OK |
| glue/scope.py（增量） | scope→∅（零新增边 fail-closed） | E2（PR #229 收口） | ✅ 精确断言在册 · 复跑 OK |

- 执行日复跑：`test_integration_verify.py` 8 用例全绿（含 V1 精确边集断言 + engines 双断言）；无环（精确集合断言天然排除反向/成环边）。
- 结论：**已落盘模块（E1/E2 交付）V1 登记完备**，零遗漏零漂移。

## 二、未落盘模块预生成清单（后续落盘工单随代码同步登记 · 现禁触碰 V1）

| 模块 | 预生成允许边（待落盘工单 AST 实测确认后按实际登记） | 预期依据 | 被测载体（归组前瞻） |
|---|---|---|---|
| glue/actions.py | actions→∅（预期零 glue import） | 设计 §三 3.1（动作注册表校验，schema 层自含）；落地前任何 glue import 出现即 V1 违例 | test_action_registry.py（E1 已落盘 · 归组前瞻 engines） |
| glue/engagement.py | engagement→∅（预期零 glue import；若需消费 scope 校验须经 CLI 子进程 stdout 通道，对齐 R-01 ③ 口径） | 设计 §三 3.1（engagement 编排）；多主机扩展落盘工单实测 | test_multi_host_campaign.py（E4 占位已落盘 · 归组前瞻 orchestration） |
| glue/report_export.py | report_export→∅（预期零 glue import；PDF/7z 渲染经隔离 venv（E3 lock 草案 report_export.lock）运行时加载，不经 glue import 面） | 设计 §三 3.1 + §五 5.3 + §十一 D-05；落盘工单实测 | test_report_export.py（E4 占位已落盘 · 归组前瞻 evidence） |

- 登记时机 = 各模块落盘工单内随代码同步登记（checklist 第 7 行口径）；登记形态 = 精确集合断言逐边追加（禁环；白名单注释按现风格注明决策来源与工单号）。
- fail-closed 纪律：模块落盘前其名字出现在任何 glue import 边中 = V1 违例（精确断言即时拦截）。

## 三、执行日核对留痕（2026-12-26 E4）

- ① V1 已落盘边总核对：PASS（见 §一；`test_integration_verify.py` 定向 8/8 OK）。
- ② 测试载体占位：`tests/test_multi_host_campaign.py` + `tests/test_report_export.py` 定向 2+2 全绿（占位守护断言与 design :344 六载体清单核对均过）。
- ③ AGENTS 生成区幂等：`scripts/generate_index.py --check` EXIT 0（本单零 config 改动，生成区无漂移）。
- ④ 全量回归：**未达成**——两次单发 EXIT 1（1618 tests · failures=2 + errors=1，TestCliApprovalGate 3 用例），根因定位与停链处置见 execution_log.jsonl `workorder_blocked` 事件（1226-E4）：E2 交付 `tests/test_engagement_scope_envelope.py` env 设置零还原（ACTIVE_KEY 泄漏）致测试顺序污染，修复文件在 E4 预确认写入面外，按队列停链协议 blocked。
- 本文件随 E4 blocked 状态同批 PR 留痕；E4 解 block 后步骤④复跑全量单发 EXIT 0 为剩余唯一判据。

## 四、晨间处置建议（供 08:30 部署单拍板 · 本单不实施）

1. 根因修复（推荐）：`tests/test_engagement_scope_envelope.py` 补 env 卫生——`with_keys()` 后经 `self.addCleanup` 还原 `ACTIVE_KEY`/`REDTEAM_SCOPE_KEYS`（对齐既有 `test_scope.py` setUp/tearDown 卫生模式）；属 E2 交付缺陷修复，需授权 tests×1 写入面。
2. 可选加固：`tests/test_human_governance.py` `_run_cli` 显式注入 `ACTIVE_KEY=apr-local`（子进程 env 免疫父进程污染）。
3. 修复后：独立小单走 PR → main CI 四绿恢复（TestCliApprovalGate 专项关闭）→ E4 解 block 复跑全量 → 台账恢复。
4. 归因订正：E2/E3 记录的「runner 环境漂移」归因不成立（实为上述确定性测试顺序污染，E2 合入时点引入；本地全量同签名恒红为决定性反证）；E2/E3 PR 内容本身无缺陷，其 Admin merge 结论不回收。
