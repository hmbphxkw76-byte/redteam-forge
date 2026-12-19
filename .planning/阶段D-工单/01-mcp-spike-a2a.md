# D01: spike 定案——PyRIT MCP Target 内省 + A2A 评估 + mcp-attack 策略落定

**What to build:** 用 `.venvs/pyrit` 内 PyRIT==1.2.1 做 Python API 内省，对 §3.2 mcp 行的二值分支定案——PyRIT 是否提供 MCP client 类 Target：**有** → mcp-attack 执行策略落定"路径 A 扩展 target 配置"；**无** → 落定"路径 B 注册最小 MCP 客户端 harness（engines.yaml 条目 + license/maturity 评审）触发阶段 E"。随单评估 §12.4 前瞻行"A2A Target 接入（PyRIT v1.2.0+）"作为 agent_framework 面承接记录。结论 + 内省脚本 + 实测留档落 `.planning/spike/`（非攻击执行，不触唯一入口红线）；mcp-attack SKILL.md 的 frontmatter `execution` 字段（现为 spike-pending）与定位段按定案更新；AGENTS.md 生成区 strategy 标注由 generate_index.py 从 frontmatter 派生回填（V2 --check 绿）。联网核实 PyRIT 官方文档（MCP/A2A Target 文档面）——失败升 R3，本地内省部分继续。

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

**方案依据（章节号）:** §2.2 D6（mcp spike 后定）｜§3.2 mcp 行（有/无两分支 + ≤1 天预估）｜§12.4 A2A 行（随 mcp spike 一并评估）｜§7.1 T13（.planning/spike/ 落点）/T2（SKILL.md）｜§6.1（V2 索引生成区）｜QC-04 先例（spike = Python API 内省非攻击执行）
**生产组件（§7.1 树行）:** `.planning/spike/`（T13，脚本 + 实测留档 + 定案记录，不入分发面）｜`.agents/skills/mcp-attack/SKILL.md`（T2 行）｜`AGENTS.md` 生成区（§6.1，**共享文件锁占用登记**）
**完成态判据:** spike 留档含 MCP Target 有无结论 + A2A 评估记录 + 内省脚本可复现（无 CLI 调用语法）；SKILL.md 与 AGENTS.md 生成区 grep "spike-pending" = 0；V2 --check 绿；分支定案记入执行状态.md 决策日志；全量测试零回归

实施裁决锚点（P1 自动裁决）：QC-D-04（判定物 = prompt_target 面 MCP client Target 内省 + A2A 评估；产物不含 mcp_server.schema.yaml——D04 承接）、QC-D-05（两分支不改 D 工单集形状）、QC-D-12（联网失败 → R3 挂起该项、本地内省继续）。

- [x] spike 内省：.venvs/pyrit 解释器检索 PyRIT 1.2.1 MCP client 类 Target（脚本 + 原始内省输出落 .planning/spike/；无 CLI 语法）
- [x] A2A Target 评估记录（§12.4 承接口径；agent_framework 面影响注记）
- [x] 定案记录落 .planning/spike/（二值结论 + 分支依据 + 日期）+ 决策日志登记
- [x] mcp-attack SKILL.md frontmatter `execution` 字段 + 定位段按定案更新（spike-pending 清零）
- [x] AGENTS.md 生成区回填（generate_index.py 重跑；V2 --check 绿；占用登记 + 解除记录）
- [x] 联网核实官方文档（失败 → R3 登记于执行状态.md 环境依赖清单，本地部分不挂起）
- [x] 验收：全量 unittest 绿（零回归）+ V14 口径不破（无引擎 CLI 语法出现）
