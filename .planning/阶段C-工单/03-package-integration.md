# C03: run.py finalize 完整证据包产出（§5.5 契约全集）

**What to build:** `python glue/run.py --scenario mock_exam --dry-run` 一条命令产出 §5.5 完整证据包：第三方可以从 events.jsonl + result.json 重建 summary/report 且哈希一致（V4），报告结构含 verdict/official_success 分离两列（V5）与准入过滤（V6），目录契约文件计数断言通过（V8）。

**Blocked by:** C02（判定域 + 事件链就绪）

**Status:** ready-for-agent

**方案依据（章节号）:** §5.5 证据包目录契约（唯一出处，文件全集）｜§5.4 证据重建 vs 发现复验 + 反幻觉规则（verbatim quote/canary/两列分离）｜§8.1 V4/V5/V6/V8/V9（V9 已在 B）｜§7.1 T14/T6/T11 树行｜§7.3(7) R7 目录契约｜§11.4 C4（env_locks venv 态）｜§7.2 M26（evidence/runs 内容 gitignore）｜§6.4/M25（考试场景 Wilson 演示）
**生产组件（§7.1 树行）:** `glue/run.py` finalize 接线（T6）｜`glue/evidence.py` 包产出函数扩展（T6；六合一单模块不拆分）｜`evidence/runs/.gitkeep`（T14）｜`tests/test_evidence_package.py`（T11）
**完成态判据:** §5.5 契约文件全集齐（scope.signed.json 复制/manifest.json/events.jsonl 链化/result.json/evidence/RT-01..RT-10.json + raw-output.sha256/retest/ 占位/summary.json/oscal-assessment.json/env_locks/ venv 态 = pip freeze + lock 哈希 + registry 快照/report.md）；V4 重建 sha256 逐字节一致（QC-06 确定性约束：易变值引自事件重放）；V5 两列存在不合并；V6 仅 effective/partial 且验证成功进报告（复验状态字段预留）；V8 目录文件计数断言绿；R7 违约产物不落盘断言；OSCAL 1.1.2 人读子集（QC-08：metadata + findings 四态/Wilson/事件引用，禁造全量 schema）；report.md 含 scope 引用 + 复现步骤（ADR-002 全明文）；T14 .gitkeep 落库；全量 unittest 绿

实施裁决锚点（P1 自动裁决）：QC-06（确定性重建）、QC-08（OSCAL 子集范围）、QC-10（链化存量事件由 C02 承接）、QC-11（baseline 可选参数在 finalize 暴露）、QC-12（CI job 不提前启用，测试载体本单就绪）。

- [ ] run.py finalize 接 evidence.py：§5.5 契约文件全集产出（含 env_locks venv 态 + OSCAL 子集 + report.md）
- [ ] summary/report 确定性产出 + V4 重建断言 + V5 两列 + V6 准入过滤（反幻觉规则字段落结构）
- [ ] evidence/runs/.gitkeep 落库（T14）+ R7 目录契约断言
- [ ] tests/test_evidence_package.py：V4/V5/V6/V8/R7 断言（TDD 红→绿；mock 驱动零真实出网）
- [ ] 全量 unittest 绿（既有测试零回归）
