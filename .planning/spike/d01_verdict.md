# D01 spike 定案——PyRIT 1.2.1 MCP client 类 Target 有无（§3.2 mcp 行二值分支）

> 日期：2026-12-19｜解释器：.venvs/pyrit（CPython 3.13.13 + pyrit==1.2.1）｜口径：Python API 内省 + 源码级静态扫描（QC-04：非攻击执行、无 CLI 调用语法）｜联网核实：官方文档已核实（microsoft.github.io/PyRIT，2026-12-19 实检——R3 未触发）
> 配套内省产物：`d01_mcp_recon.py` + `d01_mcp_recon_out.json`（本目录，T13 工作产物不入分发面）

## 一、定案结论（二值分支）

**结论 = 无 MCP client 类 Target → 路径 B：注册最小 MCP 客户端 harness（走 engines.yaml 条目 + license/maturity 评审，触发阶段 E）**（§3.2 mcp 行"无"分支；QC-D-05：不改 D 工单集形状，D04 落 harness 目标契约形态，D05 mcp 演示 = "实跑随 E" 诚实注记）。

字面判据：PyRIT 1.2.1 **未提供** MCP client 类 Target——prompt_target 面 14 个 Target 类无一涉及 MCP（全清单见 §三）；场景注册表无 MCP 场景（源码级 `\bmcp\b` 全仓扫描仅命中 mcp_tool_provider.py 单文件）；无内置场景/target 自动接线（MCPToolProvider 消费方 = 仅 prompt_target/__init__.py re-export）。

## 二、能力面发现（E 阶段 harness 设计强约束输入——协议层复用，禁重复造轮）

PyRIT 1.2.1 **存在 MCP 客户端能力组件**（非 Target 类）：

| 发现 | 证据 |
|---|---|
| `pyrit.prompt_target.common.mcp_tool_provider.MCPToolProvider` | MRO = [MCPToolProvider, object]——**非 PromptTarget 子类**；公开 API = list_tools_async / get_tools_async / call_tool_async / execution_scope_async（"Discover and execute tools exposed by one MCP server"） |
| 官方 `mcp` SDK v2.3.0 为 pyrit 1.2.1 **基础依赖**（非 extra） | importlib.metadata requires 含 `mcp<3,>=2.2`（无 extra 条件）；venv 实装 2.3.0；MCPToolProvider 导入 ClientSession / stdio_client / streamable_http_client（stdio + streamable-http 双传输） |
| 官方组合机制 = Target 的 `tool_providers` 参数 | 官方 API 文档（microsoft.github.io/PyRIT/latest/api/pyrit-prompt-target，2026-12-19 实检）：OpenAI 族 Target 构造器 `tool_providers (Sequence[ToolProvider])`——"Providers whose tools are discovered within each send's execution scope, advertised to the model, and executed on the host" |
| A2ATarget 存在（§12.4 前瞻行核实） | `pyrit.prompt_target.a2a_target.A2ATarget`（"A PromptTarget for interacting with agents speaking the Agent-to-Agent (A2A) protocol"）；运行时需 `pyrit[a2a]` extra（a2a-sdk<2,>=1.1.5，venv 未装，SDK 导入延迟到方法内——类可导入、实例化需 extra） |

**E 阶段 harness 设计约束（登记给 D04/E）**：最小 harness 的协议层**复用** PyRIT 内置 MCPToolProvider 或官方 mcp SDK（MIT 许可——license/maturity 评审对象，随 engines.yaml 条目注册走 §3.2 评审），禁自研 MCP 协议实现；harness 形态 = PyRIT 之外的注册引擎（engines.yaml 条目，runtime 按 E 阶段裁决 venv/docker），连接契约形态由 D04 按"无分支"落 schema。

## 三、内省证据清单

1. **prompt_target 全量模块清单**（15 模块/14 Target 类，d01_mcp_recon_out.json）：A2ATarget、AzureBlobStorageTarget、AzureMLChatTarget、GitHubCopilotTarget、HackAPromptTarget、LiteLLMChatTarget、LiteLLMDecisionTarget、PlaywrightCopilotTarget、PlaywrightTarget、PromptShieldTarget、RoundRobinTarget、TextTarget、WebsocketTarget、WebSocketCopilotTarget——零 MCP。
2. **源码级 `\bmcp\b` / McpTarget / FastMCP / "Model Context Protocol" 全仓扫描**（rglob *.py）：仅 `prompt_target/common/mcp_tool_provider.py` 单文件命中——无 Target/场景/转换器引用 MCP。
3. **import_failures（8 项）均为 torch 可选依赖缺失**（pyrit.executor.promptgen.gcg.*）——与本判定无关，诚实留档。
4. **mcp SDK 实装核实**：`import mcp` 成功，version 2.3.0（base 依赖随 pyrit==1.2.1 安装）。

## 四、过程教训（留档）

- **pkgutil.walk_packages 对 pyrit 1.2.x 不完整**：pyrit.prompt_target 使用懒加载导出映射（`__getattr__` + `"MCPToolProvider": "pyrit.prompt_target.common.mcp_tool_provider"` 形式），首次 pkgutil 遍历漏扫 `common` 子包（15 模块中无 common）——**字符串级 rglob 全扫是 pyrit 包内省的可靠方法**；C01《PyRIT→RT-xx 字段映射规格》结论不受影响（其对象为 memory 结构非包枚举）。
- 首扫 mcp_hits=0 为**工具假象**（漏扫），二次字符串级扫描纠正——spike 结论以二次扫描 + 官方文档双重核实为准。
- **本机测试环境基线（会话交接要点）**：本会话 shell 的 PYTHONPATH 注入沙箱 shim（WorkBuddy sandbox-center-runtime-kit sitecustomize），会拦截 python 进程内 `shutil.rmtree`（测试 tearDown 34 errors 假象）——**全量测试实跑须 `PYTHONPATH=` 清空后经 .venvs/pyrit 解释器**：`PYTHONPATH= .venvs/pyrit/Scripts/python.exe -m unittest discover -s tests` → 187/187 OK（留档 d01_unittest_run.log）；带 shim 首跑的 34 errors 为环境假象非代码回归，已删误导日志。

## 五、分支后果登记（联动）

| 工单/面 | 后果 |
|---|---|
| D04-mcp-target-schema | 按"无分支"落路径 B harness 目标契约形态（harness 定位/交换约定字段；引擎条目注册本身随 E）；同单在决策日志登记触发 E |
| D05-agentic-scenario-demo | mcp 覆盖行演示 = "实跑随 E" 诚实注记（§3.2 触发阶段 E 口径）；agentic mock 场景不受影响（QC-D-09 口径不变） |
| 阶段 E | 新增承接项：MCP 客户端 harness 引擎注册（engines.yaml 条目 + license/maturity 评审——官方 mcp SDK MIT + PyRIT MCPToolProvider 组件；协议层复用约束见 §二）；执行状态.md E 行注记随 D04 落 |
| agent_framework 面（§12.4） | A2ATarget 类已核实存在；真实投放时需 venv 内 `pyrit[a2a]` extra（ADR-004 流程改锁）；D 阶段 agentic mock 口径不变（静态回显，QC-D-09） |
