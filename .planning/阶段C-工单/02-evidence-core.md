# C02: glue/evidence.py 判定域核心（哈希链 + 统计判定 + PyRIT 适配）

**What to build:** 证据层判定域可独立验证：输入 PyRIT 输出数据（按 C01 映射规格）+ 事件流 → canonical SHA-256 哈希链校验 + RT-xx 证据产出 + Wilson 95% 上界四态判定 + 基线回归建议，全部纯函数、零网络、零三方依赖（stdlib hashlib/json/math）。run.py 的事件写入改为经 evidence.eventlog 边写边链（接管 run.py:242 预留）。

**Blocked by:** C01（映射规格 + 黄金样例 fixtures 为适配与 V12 断言的验收输入）

**Status:** ready-for-agent

**方案依据（章节号）:** §2.1 D4/D9（六合一单模块 450–900 行预算；零外部逃生）｜§5.1 证据流｜§5.3 统计判定伪码逐行（n_min→Wilson→四态→基线回归→BLOCK/REVIEW/APPROVE）｜§4.4④ fail-closed 解析 + unmapped 单列不静默丢弃｜§5.5 events.jsonl 权威过程链（append-only canonical SHA-256）｜§8.1 V1/V3/V12
**生产组件（§7.1 树行）:** `glue/evidence.py`（T6）｜`glue/run.py` 事件写入改经 eventlog（T6 既有）｜`tests/test_evidence_core.py` + V1 边集断言更新（T11）
**完成态判据:** V3 content_hash 重算一致率 100%；V12 黄金样例四回归断言判定正确（fixtures 消费）+ ASR Δ>2pp→BLOCK；链篡改检测 fail-closed 负例全阻断；四态/回归单测全过；V1 边集 run→{scope,payloads,evidence} 单向断言绿；全量 unittest 绿且既有 100 测试零回归；evidence.py 不 import pyrit（QC-09），n_min/tolerance 默认常量按黄金样例规格注记（QC-02）

实施裁决锚点（P1 自动裁决）：QC-02（默认参数表来源）、QC-09（解释器与依赖面）、QC-10（事件链接管方式：边写边链；C 前旧 run 目录不迁移，verify 对无链旧目录诚实降级标注）、QC-11（baseline 可选 --baseline，缺省本次为基线记 reason）。

- [ ] glue/evidence.py 判定域落地（eventlog 链 append/verify + PyRIT→RT-xx 适配 + Wilson/四态/基线回归 + recommendation 三值）
- [ ] run.py 事件写入改经 evidence.eventlog（边写边链；ACCESS_DENIED/BUDGET_EXCEEDED 等既有事件结构不变）
- [ ] tests/test_evidence_core.py：V3 + V12（黄金样例四回归）+ 链负例 + 四态/回归单测（TDD 红→绿）
- [ ] V1 边集断言更新（run→{scope,payloads,evidence} 单向；retest 无反向边预留）
- [ ] 全量 unittest 绿（既有 100 零回归）
