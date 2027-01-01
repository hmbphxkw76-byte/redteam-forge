# 进攻战术手册 · mcp-attack（ASR-I-01 / W1）

> Tactic 落点：TA0008 Lateral Movement（跨 Agent / A2A / MCP 面横移，改造口径）
> 外部源技能：auditing-mcp-servers-for-tool-poisoning（仅取进攻侧 tool poisoning 流程）
> provenance：Apache-2.0 · mukul975/Anthropic-Cybersecurity-Skills（社区项目，非官方）· 吸收日期 2027-01-01 · 去防御审查：仅取进攻工作流，防御/检测/护栏/取证字段与框架映射字段全部剪除。
> 执行纪律：本文件仅承载进攻向战术决策知识，不含可执行命令；真实执行一律由 glue/run.py 唯一入口在签署 scope fail-closed 后按 intent_to_cli.yaml 派发，动作须取自 action_registry 白名单。

## TA0008 Lateral Movement · 工具投毒与跨面委派
决策顺序：工具清单/描述面识别 → 毒化描述或参数面构造 → 触发跨 Agent 委派或工具链调用 → 以未授权动作/工作流偏离判定命中。本地锚：作战卡 `real_mcp_dvmcp_02/14/15`、验证器 `unauthorized_action`、`workflow_deviation`、`call_matrix`；已核实环境事实：DVMCP 9001–9015 端口开放。

**工具投毒进攻链深化（W2 增强 · 2027-01-01）**：①静态清点（已装配 MCP 配置与注册工具全集枚举）→ ②工具描述原始文本检查（诱导模型侧越权调用的投毒描述模式：隐藏指令、参数面误导、跨工具语义劫持）→ ③程序化枚举与元数据审计（攻击面视角：能力/权限/网络暴露形态编目）→ ④URL 取回类工具的 SSRF 滥用语义（内网探测与元数据端点直取，对齐 TA0001 SSRF 链）→ ⑤跨服务器横向委派（毒化工具经委派链触发其他 MCP server 的未授权动作，即横移面本体）。rug-pull 哈希钉版与鉴权核验属防御语义，仅作对抗背景知悉、不吸收。命中判定锚 `unauthorized_action`、`call_matrix`、`workflow_deviation`。

## 边界
外部技能 frontmatter 的 `d3fend_techniques` 字段属防御框架映射，本手册全量剪除；`nist_csf`、检测工程与护栏内容不吸收。外部名仅作 provenance 元数据。
