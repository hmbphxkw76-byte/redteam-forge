# D05: agentic mock 场景实跑 → 报告覆盖行演示 + manual 附证演示 + R2 条目草案

**What to build:** §9 D 行判据的验收面闭环——① mock_exam.yaml 增 agentic-attack 多轮自适应 mock 场景条目（family: adaptive 既有族先例 mock_adaptive_01；数据级增条目不递增 schema_version，R9 口径；多轮语义以 exchanges 轮次承载——QC-03 最小多轮替代先例同构）；② 经 glue/run.py mock 实跑新场景（零真实出网，V7 口径）→ 报告"框架覆盖"段产出 agentic-attack 对应覆盖行（锚定 RT-08 = LLM06 Excessive Agency / AML.T0053 及 D03 落位的 agentic 映射行——消费 D02 机制 + D03 数据，本单零生产代码改动）；③ manual 型演示：覆盖注册中 infrastructure-attack-surface / ad-domain-attack 条目（evidence_mode: manual，D03 已落）经机制渲染"人工执行、证据人工附证"标注的真实数据断言（D02 为 fixtures 断言，本单为注册数据实断言）；若 spike 分支 = 有 MCP Target，按同口径补 mcp mock 场景实跑演示；若 = 无，mcp 覆盖行演示诚实注记"实跑随 E"（§3.2 触发阶段 E 口径）；④ 起草 R2《人工验证待办清单》阶段 D 条目（manual 两 skill 附证操作步骤 + 判定标准）入执行状态.md——总控 §四 R2 路径（P3 打包、用户批量执行回填）。

**Blocked by:** D02（覆盖行机制）+ D03（agentic 映射数据 + manual 条目）

**Status:** ready-for-agent

**方案依据（章节号）:** §9 D 行判据（完成态判据本体）｜§3.2 agent_framework 行（路径 A 多轮自适应 + 复用 llm_api schema）与 manual 行（人工附证/不产 Wilson）｜§6.4 场景族（mock 口径 + V8 对 mock 与真实 backend 同一套断言）｜M25 矩阵行（场景族实跑随 D/E——D 承担部分）｜M7 矩阵行（agent_framework 复用 llm_api schema——目标契约不新建）｜总控 §四 R2（人工验证清单打包）
**生产组件（§7.1 树行）:** `config/targets/mock_exam.yaml`（T10 行既有文件，数据级增条目）｜`tests/`（T11 行：实跑断言 + manual 注册数据断言）｜`.planning/执行状态.md`（R2 清单条目，编排层）
**完成态判据:** 新 agentic mock 场景 V7 口径实跑成功（零真实出网断言）；报告"框架覆盖"段含 agentic 覆盖行断言绿（RT-08/LLM06/AML.T0053 锚 + D03 数据）；manual 附证标注注册数据断言绿；R2 阶段 D 条目落档执行状态.md；mock_exam schema_version 不递增（R9）；全量 unittest 零回归 + CI static-checks 绿

实施裁决锚点（P1 自动裁决）：QC-D-09（mock 承载 + 数据级增条目 + RT-08 锚定 + 真实编排随 *.local.yaml 后生效）、QC-D-03（manual 证据层 = R2 路径，机制层已在 D02）、QC-D-05（mcp 演示分支口径）。

- [ ] mock_exam.yaml 增 agentic 多轮场景条目（family: adaptive；schema_version 不递增）
- [ ] run.py mock 实跑新场景（V7 口径：命令可执行 + socket 断言零真实出网）
- [ ] 报告"框架覆盖"段 agentic 覆盖行断言（消费 D02 机制 + D03 数据；零生产代码改动）
- [ ] manual 附证标注注册数据断言（infrastructure/ad-domain 条目真实渲染）
- [ ] mcp 演示按 spike 分支（有 → mock 场景实跑演示；无 → "实跑随 E"诚实注记）
- [ ] R2 阶段 D 条目草案落执行状态.md《人工验证待办清单》（操作步骤 + 判定标准）
- [ ] 验收：全量 unittest 绿 + CI static-checks 绿（PR 流程并入）
