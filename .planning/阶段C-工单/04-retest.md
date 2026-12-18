# C04: glue/retest.py k/n 复验（V13 三态判定）

**What to build:** 对一个疑似发现，`python glue/retest.py` 新会话复验同一场景 k 次（经 glue/run.py 唯一入口复跑），聚合判定三态——Verified / Unstable / Needs review（术语 #20），复验记录写入证据包 `retest/<finding-id>.jsonl`，并打通 V6 准入联动（复验状态影响报告准入）。

**Blocked by:** C03（证据包结构与 result.json 契约就绪）

**Status:** ready-for-agent

**方案依据（章节号）:** §3.3 retest.py 职责（k/n 新会话复验判定）｜§5.4 发现复验行（k/n 达标→Verified；否则 Unstable / Needs review）｜§7.4 术语 #20（三态统一）｜§8.1 V13 + V6 联动｜§4.3 唯一入口（复跑必须经 run.py）
**生产组件（§7.1 树行）:** `glue/retest.py`（T6——本单补全 glue 路径 A 6/6）｜`tests/test_retest.py`（T11）
**完成态判据:** V13 独立复验测试：mock 驱动 k 次复跑产生 Verified/Unstable/Needs review 三态各至少一例（零真实出网）；复验记录 retest/<finding-id>.jsonl 结构合规（§5.5）；retest 不 import run.py 内部（独立 CLI 调用 run.py 子进程，QC-05；V1 无反向边）；V6 准入联动断言（复验状态进报告准入判定）；全量 unittest 绿（T6 6/6 补全收口）

实施裁决锚点（P1 自动裁决）：QC-05（独立 CLI + 经 run.py 复跑；实际边集测试登记）。

- [ ] glue/retest.py 独立 CLI（k/n 复跑 + 三态聚合 + retest/<finding-id>.jsonl 写入）
- [ ] tests/test_retest.py：V13 三态断言 + V6 准入联动（TDD 红→绿；mock 驱动零真实出网）
- [ ] glue 路径 A 6/6 收口核验（V1 边集终态 + T6 矩阵行回填准备）
- [ ] 全量 unittest 绿（既有测试零回归）
