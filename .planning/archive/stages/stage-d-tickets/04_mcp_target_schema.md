# D04: targets/mcp_server.schema.yaml 落地（spike 后补）

**What to build:** §3.2 mcp 行目标契约的 D 残余收口（T10 矩阵行"mcp_server.schema 归 D spike"）——按 D01 分支定案落地 `config/targets/mcp_server.schema.yaml`（目标参数契约，类比 llm_api.schema.yaml 形态）：schema_version: 1 + surface_type: mcp_server + 分支对应字段（**有** MCP Target → PyRIT MCP Target 参数契约：server 定位/工具范围/网络边界字段；**无** → 路径 B harness 目标契约形态：harness 定位/交换约定字段——引擎条目注册与调用本身随阶段 E，本单只落契约不建运行时）。校验测试落 tests/（类比 QA-B-03 先例：校验器落 tests/）。**无分支时**同时登记"mcp-attack 执行策略 = 路径 B harness 触发阶段 E"至执行状态.md 决策日志（E 行注记联动）。AGENTS.md config/ 索引计数与清单回填（新增文件入生成区，V2 --check 绿——决策 24/26 教训前置核对）。

**Blocked by:** D01（schema 字段形态依赖 spike 分支定案）

**Status:** ready-for-agent

**方案依据（章节号）:** §3.2 mcp 行（目标契约列 = targets/mcp_server.schema.yaml（spike 后补））｜§7.1 T10 树行（目标参数契约，按 surface_type 一 schema）｜QA-B-03 先例（schema 校验器落 tests/）｜§7.3(5) R5（surface_type 四值——mcp_server 在册，非新增枚举）｜R9（snake_case + schema_version 起版 1）｜§3.4（engines schema 口径类比）｜§6.1（V2 索引回填）
**生产组件（§7.1 树行）:** `config/targets/mcp_server.schema.yaml`（T10 行"按 surface_type 一 schema"落点）｜`tests/test_engines_schema.py` 或新增测试（T11 行）｜`AGENTS.md` 生成区（§6.1，**共享文件锁占用登记**）
**完成态判据:** schema 文件落位（snake_case + schema_version: 1 + surface_type: mcp_server）；校验测试绿（正例通过 + 篡改/缺字段负例 fail-closed）；R5 枚举断言过（四值在册）；AGENTS.md 索引回填 + V2 --check 绿；分支定案决策日志登记（若无分支）；全量 unittest 零回归

实施裁决锚点（P1 自动裁决）：QC-D-05（两分支同落点不同字段形态）、QC-D-06（类比 llm_api.schema.yaml + QA-B-03 校验载体）、QC-D-12（无新增环境依赖）。

- [x] mcp_server.schema.yaml 落位（字段形态按 D01 分支；分支引用显式记录于文件头注释）
- [x] 校验测试落 tests/（正例 + 负例 fail-closed；R5 枚举守护断言）
- [x] AGENTS.md config/ 索引回填（V2 --check 绿；占用登记 + 解除记录）
- [x] 若无分支：决策日志登记"路径 B harness 触发阶段 E" + 执行状态.md E 行注记联动
- [x] 验收：全量 unittest 绿 + CI static-checks 绿（PR 流程并入）
