# E02: MCP 客户端 harness 引擎注册与实跑（D01 定案兑现）

**What to build:** mcp_server 攻击面的路径 B harness 引擎端到端可用——`run.py run exam --scenario mock_mcp_01 --target mock_exam` 经唯一入口全链跑通：mcp_harness 引擎条目注册 → 独立 venv 生命周期 → harness 执行器（协议层复用官方 mcp SDK，local:// 进程内 mock 零网络）→ 输出经 evidence.py 适配入证据链 → 报告覆盖行渲染（mock_mcp_01 注册行从预留变实跑）。V7 口径零真实出网；M25"mcp 场景族实跑随 E"诚实注记兑现。

**Blocked by:** E01（路径 B 运行时核心——分派缝 + schema v2 + engines.py 子进程边界就绪）。

**Status:** ready-for-agent

三要素：方案章节号 §3.2 mcp 行/§3.4/§8.1(V7/V15④)/§12.4(A2A 前瞻核实档)/D01 定案/D04 契约｜生产组件 config/engines.yaml mcp_harness 条目 + config/engines/mcp_harness.lock + .venvs/mcp_harness + .agents/skills/mcp-attack/scripts/ + glue/evidence.py 适配 + config/targets/mock_exam.yaml｜完成态判据 mock_mcp_01 全链实跑绿零真实出网（M25 收口）+ V15④ 绿 + license/maturity 评审落档。

规格锚点（P1 已裁决）：

- **独立 venv 建立**（QC-E-01，R3 到达点）：`.venvs/mcp_harness`（联网 pip 安装官方 mcp SDK 精确锁——版本 = pyrit 1.2.1 基础依赖实测 2.3.0 口径锚定，升级走变更控制类比 ADR-004）；`pip freeze` 落 `config/engines/mcp_harness.lock`（pyrit.lock 先例格式）；联网失败 → R3 挂起本单（环境依赖清单登记），E03/E04 继续。
- **engines.yaml mcp_harness 条目**（§3.4 全字段 + C6 收口）：id: mcp_harness（QC-E-11）+ surface_type: mcp_server + runtime: venv + execution: path_b + scenarios: [mock_mcp_01] + target_schema: config/targets/mcp_server.schema.yaml（D04 契约接线）+ venv_path: .venvs/mcp_harness + install_spec: config/engines/mcp_harness.lock + cli_template（指向 harness 执行器——V14 合法第二单点）+ output_format: jsonl + evidence_adapter: glue/evidence.py + license: MIT（官方 mcp SDK）+ maturity（官方 SDK 活跃口径）+ invocation: oneshot + provenance（reviewed_at/license_verified——D01 已核实留档 d01_verdict.md §二：官方 mcp SDK MIT + PyRIT MCPToolProvider 组件；无需重核）。
- **harness 执行器脚本**（QC-E-05）：落 `.agents/skills/mcp-attack/scripts/`（Glossary #3 skill 结构；B08 决策 20 子树文件不触索引口径）；**协议层复用官方 mcp SDK（MIT），禁自研 MCP 协议实现**（D01 §二 E 阶段强约束）；stdio + streamable_http 双传输承接（D04 契约 server.transport 枚举）；`local://` 前缀 = 进程内静态响应零网络（QC-E-12，D04 契约字段既有口径）；输入全经 D04 契约校验（tool_scope 边界与 scope 授权核对 §4.1；max_turns 与 Governor 预算取 min 收紧 D04 契约字段口径）；输出 jsonl 经 exchange 交换文件交 evidence 链。
- **evidence.py 路径 B 输出适配**（QC-E-08，V15④）：按引擎分派的输出适配（mcp_harness jsonl → RT-xx 可消费格式）；unmapped 单列不静默丢弃 + 畸形 fail-closed 口径不变（§4.4④）；ADR-001 v3 证据域单模块（evidence.py 内扩展，不新建解析文件）；V1 边集不破（engines.py 产出文件 → run.py/evidence.py 消费，无新 import 边——具体接线 P2 按交换协议定，适配函数入 evidence.py）；V4 逐字节重建含新事件零回归。
- **mock_mcp_01 场景落地**（QC-E-13）：mock_exam.yaml 数据级增条目（schema_version 不递增 R9——mock_agentic_01 先例；family/exchanges 语义对齐 D03 注册描述）；V7 口径实跑全链断言（socket 守卫零真实出网 fail-loud + dry_run/mock_target 等价路径 + argv 冻结断言——test_agentic_scenario_demo.py 先例同构）；framework.coverage 事件 → summary.framework_coverage → 报告覆盖段渲染（mock_mcp_01 行 automated 口径——D02/D05 机制零改动消费）。
- **AGENTS.md 索引回填**（QC-E-17）：config/ 计数 8→9（mcp_harness.lock）。
- 红线：V14（harness 脚本/SKILL.md 零引擎语法复制——SKILL.md 现状已合规复核即可）；G1（零绑定词）；R9（mock_exam 数据级增条目不递增 schema_version）；§12.4 A2A 不动工（触发条件未满足——a2a-sdk extra 未装，D01 留档诚实口径，防越界）。

- [x] 验收准则 1：.venvs/mcp_harness 建立且 pip freeze 落 config/engines/mcp_harness.lock（R3 到达点；失败升 R3 挂起登记）
- [x] 验收准则 2：engines.yaml mcp_harness 条目注册（schema v2 全字段 + execution: path_b + scenarios: [mock_mcp_01]；校验器/CI 绿）
- [x] 验收准则 3：harness 执行器落 mcp-attack/scripts/（协议层复用官方 mcp SDK；local:// 进程内 mock 零网络；D04 契约校验 + tool_scope/scope 授权核对 + max_turns 与 Governor 取 min）
- [x] 验收准则 4：evidence.py 路径 B 输出适配（unmapped fail-closed 不变；V15④ 断言绿；V4 重建/V8 全集零回归）
- [x] 验收准则 5：mock_mcp_01 全链实跑绿（V7 口径 socket 守卫零真实出网 + 报告覆盖行渲染 + M25 mcp 收口）
- [x] 验收准则 6：AGENTS.md config/ 8→9 回填 V2 绿 + license/maturity provenance 落档

---
> **闭环记录（2026-12-19 · PR#23 MERGED @ 24f8828，CI 必检绿 44s auto-merge）**：六项验收准则全兑现；全量 291/291 OK 零回归 + V2/V14/G1 绿；R3 已满足（联网 pip 成功，mcp==2.3.0）；设计裁决 4 条详录决策 38（exam 演示 D05 先例同构 dry_run 等价路径 / harness 全链测试双载体 / 记录契约 mcp_tool_interaction / 真实传输 fail-closed 诚实拒绝）。TDD 红→绿轨迹 = e5adc6b → 8029697。
