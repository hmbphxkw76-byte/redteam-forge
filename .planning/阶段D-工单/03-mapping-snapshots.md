# D03: framework-mapping.yaml 四段映射落位 + 快照固化 + 覆盖注册数据 + G6 扩展

**What to build:** §9 D 行判据的映射数据地基——framework-mapping.yaml 四个 `pending_stage_d` 段落按 §6.3 固化落位：① owasp_agentic_top_10 entries（ASI01–ASI10，edition 2026，官方发布 2025-12-09）；② owasp_mcp_top_10 entries（MCP01:2025–MCP10:2025，edition beta-2025）；③ mitre_atlas 增 agentic/mcp surface mapping rows（release v2026.11 在册，条目 id 按官方快照核实，禁凭记忆写 id）；④ mitre_attack_enterprise 增 network_infra 两 skill（infrastructure-attack-surface = LLM03/供应链锚 + ad-domain-attack = 域控技术锚）映射行。每段 source_url + verified_at（抓取日）+ snapshot_sha256（决策 11 口径：固化条目快照文本 SHA-256），status → landed_stage_d（类比 nist 段措辞）。同时按 D02 覆盖注册结构契约落**场景→框架覆盖注册数据**（agentic/mcp 场景 → 对应框架行映射；manual 型条目 evidence_mode: manual）。联网抓取官方条目固化快照（失败 → R3 登记挂起，其余工单继续）；beta→final 追踪 = 季度复核 + §0.4（既有注释口径不变）。tests/test_framework_mapping.py 增段级断言（entries 完整性/id 格式/快照哈希重算/status 措辞/snake_case）。

**Blocked by:** D02（覆盖注册结构契约——D02 工单留档）

**Status:** ready-for-agent

**方案依据（章节号）:** §6.3（source_url + verified_at + 快照哈希，禁 latest；季度复核）｜§6.2（infrastructure-attack-surface = LLM03/ATT&CK Enterprise/ATLAS；ad-domain-attack = ATT&CK Enterprise）｜§9 D 行判据｜决策 11（快照哈希语义 = 固化条目快照文本 SHA-256）｜G6 矩阵行（D 段职责）｜QC-07 先例（条目实测核实）
**生产组件（§7.1 树行）:** `rules/framework-mapping.yaml`（T5 行，**共享文件锁占用登记**）｜`tests/test_framework_mapping.py`（T11 行）
**完成态判据:** 四段 status ≠ pending_stage_d；每段 source_url + verified_at + snapshot_sha256 齐全且哈希重算一致；覆盖注册数据符合 D02 契约（manual 条目 evidence_mode: manual）；G6 新断言绿（既有 14 测试零回归）；R9 snake_case；V14 口径不破；联网失败 → R3 登记记录

实施裁决锚点（P1 自动裁决）：QC-D-07（beta-2025/2026 固化 + beta→final 季度复核口径）、QC-D-08（surface rows 行结构类比 rt_cross_reference + 禁凭记忆写 id）、QC-D-10（G6 断言扩展归属本单）、QC-D-12（联网失败 → R3）。

- [x] 联网抓取：OWASP Agentic Top 10（ASI01–10）/ OWASP MCP Top 10（MCP01–10）/ MITRE ATLAS v2026.11 相关条目 / ATT&CK Enterprise 技术锚——官方源核实 + 抓取留档（.planning/spike/d03_fetch_evidence.md；T1484.001 官方已改名 Group Policy Modification 按现名固化——禁凭记忆规则实证）
- [x] framework-mapping.yaml 四段 entries + snapshot_sha256 + status → landed_stage_d（占用登记）
- [x] 覆盖注册段数据落位（按 D02 契约；agentic/mcp/manual 条目）
- [x] tests/test_framework_mapping.py 增段级断言（四段完整性/哈希重算/id 格式/status/snake_case）
- [x] 验收：全量 unittest 绿（含既有映射测试零回归）+ CI static-checks 绿 + V14 口径不破
