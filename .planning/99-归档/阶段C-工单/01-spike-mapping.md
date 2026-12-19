# C01: spike 实测 + PyRIT→RT-xx 映射规格 + 四列对照表落 framework-mapping.yaml

**What to build:** 证据链的规格地基——用 `.venvs/pyrit` 内 PyRIT==1.2.1 实测导出一次多轮攻击的 memory 全量字段，产出《PyRIT→RT-xx 字段映射规格》（evidence.py 适配部分的验收输入）；同时把 RT-01–RT-10 ↔ OWASP LLM01-10 ↔ ATLAS ↔ NIST AI RMF 四列静态对照表落进 `rules/framework-mapping.yaml`，并抓取 llm-redteam-evidence 黄金样例规格快照（README 行为规格 + sample-output/ 四回归数据）作为 V12 断言基准 fixtures。

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

**方案依据（章节号）:** §2.2 D8（spike 前置 C）｜§5.2 spike 规格 3 项｜§5.1 证据流（转换规格未验证前不得声明证据能力）｜§6.3/M33（ATLAS release 版本号 + AI RMF 子类别）｜§2.1 D4/ADR-001 v3（clean-room 行为规格 + 黄金样例，零源码复制）｜§7.1 T5/T13 树行
**生产组件（§7.1 树行）:** `.planning/spike/`（T13，脚本 + 原始导出，工作产物不入分发面）｜`.planning/PyRIT-RTxx字段映射规格.md`（T13）｜`rules/framework-mapping.yaml` rt_cross_reference 段（T5）｜`tests/fixtures/golden_samples/`（T11 行 tests/ 下）
**完成态判据:** spike memory 字段全量导出可复现（脚本在库）；映射规格逐字段 + unmapped 处理规则（§4.4④ 单列不静默丢弃）；对照表 RT-01..10 全行、ATLAS 列带 release 版本号（atlas-v2026.11）、AI RMF 列真实子类别编号、段自身附 snapshot_sha256（决策 11 口径：对固化条目快照文本取 SHA-256；llm_top_10 既有哈希不变）；黄金样例四回归数据入库带 provenance（source_url/verified_at/快照哈希）；R9 snake_case 与既有 YAML lint 通过；V14 口径不破（无 CLI 调用语法出现）

实施裁决锚点（P1 自动裁决）：QC-01（黄金样例 URL 执行期联网检索，失败升 R3 挂起该项、spike 本地部分继续）、QC-03（crescendo 优先，不可行按最小多轮替代并记录）、QC-04（spike = Python API 内省，非攻击执行，不触唯一入口红线）、QC-07（nist_ai_rmf 段注释"pending_stage_f"同步修正为"映射段 C 落地；报告五覆盖表 F"）。

- [x] spike 实测：.venvs/pyrit 解释器导出多轮攻击 memory 全量字段（脚本 + 原始导出落 .planning/spike/；无 CLI 语法）
- [x] 《PyRIT→RT-xx 字段映射规格》落 .planning/（逐字段映射 + unmapped 规则 + 替代决策记录）
- [x] framework-mapping.yaml rt_cross_reference 四列对照表（RT-01..10 × LLM01-10 × ATLAS+release × AI RMF 函数/子类别）+ 段 snapshot_sha256 + nist/mitre 段注释修正
- [x] 黄金样例规格快照 + tests/fixtures/golden_samples/（v1 approved / v2 blocked 四回归数据 + provenance；零源码复制）
- [x] 验收：tests/test_framework_mapping.py（对照表完整性/ATLAS release 非空/AI RMF 编号格式/快照哈希/R9）+ 全量 unittest 绿
