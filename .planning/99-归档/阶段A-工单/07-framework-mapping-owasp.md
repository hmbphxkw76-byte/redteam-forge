# 07: framework-mapping.yaml（OWASP LLM 2025 固化 + edition 参数化）

**What to build:** rules/framework-mapping.yaml 初版——框架版本元数据机制（每条映射与每个框架版本字段附 source_url + verified_at + 官方条目快照哈希，禁 "latest"）+ OWASP LLM Top 10 2025 官方条目固化（经网络抓取 genai.owasp.org/llm-top-10 固化快照）+ `llm_top_10.edition` 参数化结构（v6.3 前瞻机制，现行 2025）。RT-xx 对照表不在本工单（阶段 C，§5.2）。

**Blocked by:** None（can start immediately）

**Status:** ready-for-agent

**方案依据（章节号）:** §6.3 机制（S-EX-2）｜§7.1 T5 树行｜M24 部分/M33 部分/M37 edition 部分｜G6 部分（A 范围 = OWASP 行）｜QA-06/07
**生产组件（§7.1 树行）:** `rules/framework-mapping.yaml`（T5 行）
**完成态判据:** 版本元数据字段齐全且无 "latest"；edition 键存在且值 = 2025；OWASP 条目带快照哈希与 verified_at

- [x] yaml 键 snake_case（R9）；框架版本段含五框架占位结构（OWASP LLM 填实，其余留待后续阶段固化）
- [x] OWASP LLM Top 10 2025 条目固化 + source_url + verified_at + 快照哈希
- [x] llm_top_10.edition: 2025 参数化结构就位
