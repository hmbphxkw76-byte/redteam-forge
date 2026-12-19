# F02: red-team-reporting 五框架改造 + 五覆盖表注册数据补全（G6 收口）

**What to build:** 报告层五框架对齐收口——red-team-reporting SKILL.md 合规报告面从旧四框架（OWASP LLM/NIST/EU_AI_ACT/MITRE ATLAS）改造为方案五框架口径（OWASP LLM 2025 / OWASP Agentic 2026 / OWASP MCP beta / MITRE ATLAS / NIST AI RMF，移除方案外框架 EU_AI_ACT），合规报告模板含五覆盖表结构；report_coverage_registry 数据级增补 technique 族行使五框架 id 注册面全覆盖，报告渲染面可产出五框架覆盖行。完成后 = G6 第三条款"报告含五覆盖表"收口（M36），机制层 D02 覆盖段零改动。

**Blocked by:** None (can start immediately)（与 F01 无共享文件交集可并行；本单登记 rules/framework-mapping.yaml 共享锁占用——总控 §9.4）。

**Status:** ready-for-agent

三要素：方案章节号 §6.2 树行（red-team-reporting 改造五框架对齐报告）/ §6.3 v6.2 采纳行 / §12.2 M36 / §8.2 G6 / §6.4 交付口径（合规 = OSCAL + 五框架覆盖表） ｜ 生产组件 .agents/skills/red-team-reporting/SKILL.md + rules/framework-mapping.yaml ｜ 完成态判据 G6 三条款收口 + 五框架注册面全覆盖 + V4 重建不破 + 全量零回归。

规格锚点（P1 已裁决，QC-F 编号见《阶段F-条目清单与工单集.md》§二）：

- **SKILL.md 五框架改造**（M36 第一 clause）：① frontmatter `owasp_llm_2025`/`nist_ai_rmf` 既有字段保留核对（nist_ai_rmf: [Govern, Map, Measure, Manage] 已在）；② 正文 ComplianceReport `FRAMEWORKS` 映射五框架化——OWASP_LLM_2025 / OWASP_AGENTIC_2026（ASI01–ASI10）/ OWASP_MCP_TOP_10（MCP01:2025–MCP10:2025 beta）/ MITRE_ATLAS / NIST_AI_RMF，**移除 EU_AI_ACT**（方案外框架——五框架口径 v6.2 定稿，§6.3 表为唯一框架集合出处）；③ 合规报告模板增"五框架覆盖表"结构段（每框架一行：框架 id/版本锚/覆盖状态/关联控制项——结构与 rules/framework-mapping.yaml 框架版本段对齐，引用不复制数据，单一出处纪律 §0.2）；④ Quick Reference 与 Report Architecture 图对齐五框架口径；⑤ 命名红线：目录名/frontmatter name 不变（发布面 snake_case），零文件增删（不触 AGENTS.md 索引计数）。
- **注册数据补全**（QC-F-04，QC-D-10 契约内）：report_coverage_registry 增 entry——scenario: mock_technique_01，frameworks = [owasp_llm_top_10（skills: prompt-injection 等 technique 族锚 skill，按既有注册行 skills 字段口径择一在册 skill）, nist_ai_rmf, mitre_atlas]，evidence_mode: automated——映射依据 = rt_cross_reference RT-01..10 ↔ LLM01-10 / AI RMF 四列 / ATLAS release 行（真实映射数据，非造数据；M33 atlas_release: v2026.11 在册）；registry schema_version 不递增（数据级增条目，QC-E-13 先例）；framework-mapping.yaml 其余段（含 snapshot_sha256 各段）零触碰——registry 段自身无快照哈希锚（D03 落档口径），增行不破既有哈希链。
- **测试翻转**（TDD 红→绿）：tests/test_report_coverage.py 两处诚实空段断言翻转——`test_coverage_event_always_in_chain` 的 registrations 空集断言 → mock_technique_01 三框架注册行断言；`test_report_honest_empty_and_v4_rebuild` 的"无覆盖注册"报告断言 → 覆盖行渲染断言（manual 标注缺席 = automated 口径）；V4 逐字节重建断言随事件流自动承载（framework.coverage 事件消化路径不变——机制层零改动）；新增五框架注册面全覆盖断言（五框架 id ∈ registry 并集——防漂移锚，G6 收口验证载体）。
- **守则**：evidence.py 纯 stdlib 禁解析 YAML（QC-09——五覆盖表数据必须落 mapping 文件经 run.py 既有 parse_coverage_registry 缝消化，禁机制内造表）；glue/ 零改动（V1 边集不变）；附加性（§5.4/§5.5——渲染段/契约段既有形状不破）；V14（SKILL.md 改造零引擎语法字面量——语法单点两契约文件口径）；G1（SKILL.md/registry 零绑定词残留——EU_AI_ACT 移除后 grep 复核）。
- **降级预案**（QC-F-04 登记）：若断言翻转引发 V4/全量异常代价，降级为 skill 模板改造 + 机制层不动（注册数据不增），诚实缺口登记 P5——不阻塞 F03。

- [ ] 验收准则 1：SKILL.md 五框架改造完成——FRAMEWORKS 五框架 + EU_AI_ACT 移除 + 五覆盖表结构段 + Quick Reference/架构图对齐（发布面命名/薄壳/G1 红线全过）
- [ ] 验收准则 2：report_coverage_registry 增 mock_technique_01 行（llm/nist/atlas 三框架 automated）——schema_version 不递增 + 其余段哈希锚零触碰
- [ ] 验收准则 3：TDD 红→绿——test_report_coverage 两处断言翻转 + 五框架注册面全覆盖断言 + V4 逐字节重建不破
- [ ] 验收准则 4：全量零回归（双口径基线）+ V2 绿（索引计数零变化）+ V14 单点绿 + G1 发布面零残留
- [ ] 验收准则 5：G6 三条款收口自检记录——① 版本字段快照哈希（M24 既有引用复核）② ATLAS 编号在册（M33 既有引用复核）③ 报告含五覆盖表（本单三面：机制层 D02 既有 + 注册面全覆盖 + skill 模板结构）；模板 §三 G6/M36 行三列回写
