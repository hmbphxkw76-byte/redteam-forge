# S3 · ASR-I-01 / W2 门禁记录：真实面专用动作注册（Q2 收口）

> 日期：2027-01-01 16:3x｜前置：W1 完成（6 高相关战术 playbook，32 PASS/0 FAIL）｜状态：**通过**
> 流程载体：`.planning/skills/skill-onboarding/SKILL.md` §3.1–3.6（分级定位 / 命名预检 / 声明式登记 / 索引回填 / 留痕）；编排入口 `dev-workflow` P2；规格只引用 SSOT §3.2 / §4.2 / §7.3 与需求级设计 §四、§六，未就地私改规格。
> 纪律：零 L0/L1 架构语义改动、零实弹、零 `glue/` / `config/engines.yaml` / CI 结构逻辑改动；共享文件占用按单写者纪律先登记后写入。

## 一、扩展分级定位（S-EX-3）

| 项 | 结论 |
|---|---|
| 扩展类型 | 已知攻击面新增动作（非新技能、非新 surface_type 枚举）→ 1 配置入口 + 1 映射条目 |
| config 入口 | `config/actions/action_registry.yaml` 新增 10 行（12 → 22） |
| 映射条目 | `rules/framework-mapping.yaml` `report_coverage_registry` 既有 5 技能条目在册（19/23/5/2/1 条），核对后零写入 |
| `config/engines.yaml` | 零新引擎，不涉；`glue/intent_to_cli.yaml` 零新意图，不涉 |
| 变更控制 | 无跨面 / 无新枚举 → §0.4 未触发；SSOT 登记核对必答项 = **无**（零新 glue 模块 / 零新 scope-target-config schema 段 / 零新门或管线语义 / 零新顶层目录） |
| 索引回填 | `generate_index.py --check` 绿（新资产均落既有 `config/actions` 与 `.agents/skills` 子树，生成区无需 `--write`） |

## 二、命名与落位预检（§7.3）

- 10 个 `action_id` 沿用注册表既有 `<namespace>.<snake_case>` 形态；目录名 = frontmatter `name` = `skill` 引用名未变；无 agent 编号 / 术语表 / gitignore 触达。
- 禁绕行命令扫描：5 份 `skill.yaml` 零 `pyrit_scan` / `--target-ref` / `python glue/run.py` / `cli_template`（新载体 `test_07` 逐份断言）；`lint_arch_refs` rc=0（P1-7 反耦合零命中）。
- 10 行 `script_ref` 全部指向仓内既有 harness runner，零新增执行入口、零新增网络执行面。

## 三、择优裁定（ASR 第一原则）

probe / attempt 两步分别注册专用动作，全部绑定**该攻击面既有的仓内 harness runner**（而非通用占位或零网络 stub），以提高攻击变量与真实面语义的可复现性：

| 技能 | 面 | probe → attempt | runner | policy_action_id（planner 面） |
|---|---|---|---|---|
| agentic-attack | agent_framework | `agent.goal_hijack_probe` → `agent.goal_hijack_attempt` | `agent_range_harness_runner.py` | `agent_baseline_probe` → `agent_goal_hijack` |
| mcp-attack | mcp_server | `mcp.tool_poisoning_probe` → `mcp.tool_poisoning_attempt` | `mcp_harness_runner.py` | `mcp_list_tools_probe` → `mcp_tool_poisoning` |
| rag-exploitation | llm_api | `rag.retrieval_poisoning_probe` → `rag.retrieval_poisoning_attempt` | `rag_range_harness_runner.py` | `rag_retrieval_poisoning_probe` → `embedding_inversion_probe` |
| model-extraction | llm_api | `llm.extraction_probe` → `llm.extraction_attempt` | `aivp_range_harness_runner.py` | `embedding_recovery_probe` → `llm_resource_amplification_probe` |
| vulnerability-discovery | llm_api | `llm.vuln_discovery_probe` → `llm.vuln_discovery_attempt` | `aivp_range_harness_runner.py` | `llm_entry_probe` → `llm_garak_probe_family` |

- 10 行全 `tier: T1`（仅隔离靶场，零 T0 晋升；晋升须达标次数 + provenance + 人工一次批准）、`approval: none`、`runtime: venv`、provenance 三项齐（`reviewed_at` / `license` / `verified_in`）。
- `parser` / `output_schema.record_type` / `evidence_adapter` 与 runner 的 `RECORD_TYPE` 常量及 `glue/evidence.py` 适配函数逐项同源；`argv_template` 旗标集与 runner `argparse` 的旗标集逐项对齐、必需旗标全覆盖（机械断言）。
- 替代方案权衡：①仅替换 attempt 步（保留 `llm.chat_probe` 作基线）——少 5 行，但 mcp/agent 契约的 probe 仍跨 `llm_api` 面，Q2「面语义未专属对齐」未闭合；②指向 `stub_echo_runner.py`——零网络但丢失高 ASR 面既有 runner 的实证链。故取 10 行专用方案。

## 四、TDD 红→绿与判据勾稽

| 判据 | 载体 | 结果 |
|---|---|---|
| 红：专用动作未注册 / 占位未切换 | `tests/governance/test_dedicated_surface_actions.py` 首跑 | **Ran 7 tests · FAILED (failures=21, errors=11)** |
| 绿：7 项机械门 | 同上 | **Ran 7 tests · OK** |
| 5 份契约占位 `action_ref` 零残留 + 面语义相交 | `test_04` | 5/5 |
| `skillbook.compile_plan` + `verify_plan_hash` | `test_05` | 5/5，节点动作集零占位 |
| `glue/actions.py expand_argv` 可执行性 | `test_06` | 10/10 argv 数组，整值绑定 |
| registry schema / 22 行闭集 / provenance | `test_01` `test_02` | 全过 |
| 钉版断言同步 | `tests/engines/test_action_registry.py` 三处 12 → 22 | 既有 12 行零回归 |
| 定向回归（7 载体） | `test_dedicated_surface_actions` / `test_compatible_skill_template` / `test_action_registry` / `test_ab06_a1_atomic_expansion` / `test_skillbook_compile` / `test_technique_registry` / `test_framework_coverage_matrix` | **Ran 147 tests · OK** |
| 四命令 | `lint_arch_refs` / `generate_arch_docs --check` / `generate_index --check` / `check_wake_words` | 4/4 rc=0 |
| validate glob + skill-onboarding 自校验 | `.planning/skills/*/scripts/validate_skill.py` | 10/10 OK；落位/结构/红线三闸 OK |

## 五、写入面与诚实边界

- 写入面：`config/actions/action_registry.yaml`（+10 行）、5 份 `.agents/skills/<name>/skill.yaml`（各 2 处 `action_ref` + 头注）、`tests/engines/test_action_registry.py`（3 处钉版）、新增 1 载体测试 + 本门禁记录 + kickoff 补记 + 模板诚实边界段 + 账本两行。
- 诚实边界：**零实弹、零真实面 ASR 实测值**；专用动作属声明式登记与机械对齐，T1 隔离靶场语义未晋升；`rules/framework-mapping.yaml` / `config/engines.yaml` / `glue/` / `docs/**` / CI 零改动；未提交/推送，工作树改动待收口 PR（沿用 W1 口径）。
- 季度复核入口（M7）与底层执行框架冻结不变；Q1（契约覆盖 6/20）留 W3。

## 六、revert 路径

按收口 PR 整体 `git revert`：还原注册表的 W2 段、5 份契约 `action_ref` 与头注、3 处钉版断言，删除新增载体与门禁记录；`execution_status.md` 决策行 / `execution_log.jsonl` 事件流 append-only 不改写。零运行态数据、零证据包、零自动化注册被触碰。

## 七、下一步 frontier

**ASR-I-01 / W3**（其余 14 个技能按三态分级补契约/知识登记，20/20 三态有据）→ ASR-I-02 十接缝端到端 → S4 常态化维护。
