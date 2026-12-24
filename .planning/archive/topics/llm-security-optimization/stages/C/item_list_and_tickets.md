# llm-security-optimization · 阶段 C（静态增强与评测）· 条目清单与工单集（P1 产出）

> 版本：v1.0｜日期：2026-12-20｜基线：SSOT v7.3 · 优化方案 v0.10.1 · 模板 v1.3 · 总控 v1.8 · dev-workflow v1.7
> 前置完成态：阶段 A done（P3 过 · 10/10）；阶段 B done（P3 过 · 12/12，Gate B PASS + Gate C PASS）
> 范围来源：优化方案 §9.1（WP-05/WP-06/WP-07/WP-10）、§9.2 静态主线依赖序（`(WP-05 ∥ WP-06) → (WP-07 ∥ WP-10 ∥ WP-17 剩余) → WP-11`）、§9.3 门-P3 / 静态 Gate E 前置项、模板 §三矩阵待实施行。

## 一、条目清单（N = 11，P1 时点状态）

| 条目 ID | 方案章节号 | 摘要（定位提示） | 矩阵分区 | 状态 |
|---|---|---|---|---|
| C-01 | §4.2.5 | WP-05 `glue/operator.py` 取证记录器：`record` 六类 kind（command/script/transcript/screenshot/artifact/note）必填项 100% 校验、文件 sha256 核验、append-only 入 campaign 账本（复用 CampaignLedger 链格式） | WP-05 / X-07 | 待实施 |
| C-02 | §4.2.5 | WP-05 证据时间线 + 自动执行侧产物入时间线：`timeline`（operator 记录 + campaign 事件 + proofs/deliverables 时间序）、`ingest-run`（run.py/engines.py 产物 argv/stdout/stderr/engine_result/env_locks 逐文件 sha256 入账并入 `deliverables/` 索引） | WP-05 / X-07 | 待实施 |
| C-03 | §4.2.5 / §6.3 | WP-05 报告组装 `report`：`report.md` + `report.json` OffSec 字段全集（目标概览/利用过程/命令与脚本来源/控制台摘录/截图索引/证明映射/可复现步骤/发现与修复建议）+ 完整度门 `report_gate`（缺字段/证明无控制面板+截图双证 → 阻断目标完成并列缺口清单）+ 第二人按报告可复现 (tests/test_operator_record.py) | WP-05 / T-15（test_operator_record）/ M-F-07 | 待实施 |
| C-04 | §4.2.6 / §5.2.x | WP-06 首批：`glue/engines.py` `invocation: session` 队列会话适配（多轮会话状态持久化 `{session_state}`/`{round}` 占位符、全量会议记录入证据链、env_locks 完整、oneshot 零行为变化）+ fixture harness 全链测试（`tests/test_session_harness.py`） | WP-06 | 待实施 |
| C-05 | §4.2.6 / §3.2 | WP-06：MCP 场景 / 验证器扩展（MCP01–MCP10 场景卡片与 harness 交互覆盖补齐） | WP-06 / C-3 | 待实施 |
| C-06 | §4.2.6 | WP-06：RAG / Embedding / Agent / A2A 本地靶场 harness（受控 fixture 引擎 + 证据适配 + 场景注册） | WP-06 | 待实施 |
| C-07 | §4.2.6 / D12 / ADR-005 | WP-06：system 运行时（E03）与 `env_locks` 完整性核验（既有 `ad_system` 载体验收；无新增代码则如实记「已落实（核验）」） | WP-06 | 待实施 |
| C-08 | §5.2.2 / §4.2.9 | WP-07 `glue/recon.py`：资产图 / 目标能力图（supported/unsupported/unknown）/ 威胁模型草案 / 路径状态机与干扰分支管理（共用静态路径状态；侦察上界读 bounds.yaml） | WP-07 / X-06 | 待实施 |
| C-09 | §10.2 / §9.2 | WP-10 静态评测基线：本地代表性靶场协议、纯静态对照基线、n≥20 / Wilson CI 指标报告、校准与对抗套件（指标口径 §10.2） | WP-10 | 待实施 |
| C-10 | §3.6 | WP-10 融合攻击用例与验证指标：`tests/test_fusion_attack_cases.py`（10 用例 UC-F-01..10 静态基线可达/确定性、融合路径、指标口径、负例） | WP-10 / UC-01..UC-10 / M-F-12 | 待实施 |
| C-11 | §9.3 | Gate C P3 收口：静态 Gate E 前置项核验（文档/证据链/报告复现/指标口径）+ 阶段 C 双轴评审 + 矩阵 C 区回填 | GATE | 待实施 |

> 备注：WP-17 P0 子集已于阶段 B 落地；其 L2/L3 检测规避画像消费随 WP-09/AG 门（不属阶段 C 静态面）。WP-15/02/03/04 已于 A/B 闭环。

## 二、工单集（三要素 + done_when / max_steps）

| 工单号 | 方案章节号 | 生产组件 | 完成态判据 | 依赖 | 共享文件锁 | max_steps |
|---|---|---|---|---|---|---|
| LLM-C-WP05-01 | §4.2.5 / §6.3 | `glue/operator.py`（新文件）、`glue/orchestrate.py`（CampaignLedger 载入/追加持久化辅助）、`tests/test_operator_record.py` | 六类 kind 必填字段 100% 校验（缺失/哈希不符 fail-closed）；operator 记录与自动产物同账本哈希链 `verify` 绿；`ingest-run` 产出逐文件 sha256 + `deliverables/` 索引并入时间线；`report` 输出 `deliverables/report.md` + `report.json`（OffSec 字段齐全）；完整度门缺证明双证/缺转录/缺截图 → `blocked_incomplete` + 缺口清单 100% 阻断；第二人按 `repro_steps.md` 仅经 `glue/run.py` 命令可复现；测试全绿 | WP-01/02 | `glue/orchestrate.py` + AGENTS.md 生成区（先锁；operator 复用 CampaignLedger 注册 V1 白名单边） | 16 |
| LLM-C-WP06-01 | §4.2.6 / §5.2.x | `glue/engines.py`（session 适配）、`tests/fixtures/session_harness_runner.py`、`tests/test_session_harness.py` | `invocation: session` 条目：轮次上界（entry `session_rounds` 1..10 默认 3）、`{round}`/`{session_state}` 占位符、会话状态跨轮持久、每轮事件入 `engine_events.jsonl`、全量输出按行合并入证据包（`result.output_stats.records` 完整）、`engine_result.invocation=session`+`rounds`+`session_state_sha256`、`env_locks` 完整；`oneshot` 条目零行为变化；fixture 全链经 `run.py` 路径 B 跑通；测试全绿 | WP-01/04 | `glue/engines.py` + AGENTS.md 生成区 | 14 |
| LLM-C-WP06-02 | §4.2.6 / §3.2 | MCP 场景/验证器扩展（catalog/target/harness fixture/evidence adapter） | MCP01–MCP10 场景卡片与 harness 交互覆盖补齐；`test_mcp_harness_engine` + 覆盖矩阵零回归 | WP06-01 / WP-03/04 | `rules/framework-mapping.yaml` / `config/scenarios/catalog.yaml`（先锁） | 14 |
| LLM-C-WP06-03 | §4.2.6 | RAG/Embedding/Agent/A2A 本地靶场 harness（fixture 引擎 + 证据适配 + 场景注册） | RAG/Embedding/Agent/A2A 各 ≥1 场景经 `run.py` 路径 B 全链跑通并入证据；env_locks 完整；负例拦截 | WP06-01 | `config/engines.yaml` / `glue/evidence.py`（先锁） | 16 |
| LLM-C-WP06-04 | §4.2.6 / D12 / ADR-005 | WP-06 system 运行时与 env_locks 核验 | E03 `ad_system` 载体实跑断言（`test_engines_system_runtime.py`）+ env_locks system 态采集通过；无新增需求 | WP-01 | AGENTS.md 生成区 | 6 |
| LLM-C-WP07-01 | §5.2.2 / §4.2.9 | `glue/recon.py`、`tests/test_recon_graph.py` | 资产图/目标能力图（supported/unsupported/unknown）/威胁模型草案/路径状态机/干扰分支可验证；侦察上界读 `bounds.recon.*`；unknown 项仅 low-noise entry（不安排高噪声节点）；unsupported 不进队列；测试全绿 | WP-01/02 | `glue/recon.py`（新文件）+ AGENTS.md 生成区 | 16 |
| LLM-C-WP10-01 | §10.2 / §9.2 | 静态评测基线载体（评测协议 + 指标报告 + 校准/对抗套件） | 静态对照基线 n≥20 / Wilson CI 指标产出；指标口径 §10.2 一致；对抗套件全过 | WP-05/06/03/04 | `config/` 评测档案（先锁） | 16 |
| LLM-C-WP10-02 | §3.6 | `tests/test_fusion_attack_cases.py` | UC-F-01..10 静态基线路径可达/确定性 + 融合衔接/切换回退/证明/指标/负例（10/10 + 负例 100% 拦截）；无直连引擎 | WP02/05/06/10-01 | `tests/` 新载体 | 16 |
| LLM-C-GATE-01 | §9.3 | `.planning/stages/llm-security-optimization/C/gates/gate-P3-C-2026-12-20.md` | 阶段 C 覆盖率 = 100%；Gate C / 静态 Gate E 前置项判据逐条留证；双轴评审；矩阵 C 区回填；全量单测 + CI 四 job 绿 + 三闸绿 | ALL-C | `.planning/execution_status.md` | 10 |

### 执行顺序（满足 §9.2 与共享文件锁）

1. 首批并行（不同分支、无共享锁冲突）：`LLM-C-WP05-01`（operator.py + orchestrate 账本辅助）｜`LLM-C-WP06-01`（engines.py session 适配）
2. 串行：`LLM-C-WP06-02` → `LLM-C-WP10-01` → `LLM-C-WP06-03`（engines.yaml/evidence.py 锁）→ `LLM-C-WP06-04`
3. 串行：`LLM-C-WP07-01` → `LLM-C-WP10-02` → `LLM-C-GATE-01`

## 三、R-01 预裁决口径（歧义清零）

| 歧义 | 裁决 | 依据 |
|---|---|---|
| operator.py 账本链格式 | 复用 `glue/orchestrate.py::CampaignLedger`（新增 `load_dir` + `append_persisted` 辅助）；`operator → orchestrate` 登记 V1 白名单单向边（不产生反向边/环） | §0.2 单一出处（链哈希公式唯一）；§4.2.5「复用 canonical hash chain」；V1 无反向 |
| operator 报告输出位置 | 写 `deliverables/report.md`、`deliverables/report.json`、`deliverables/repro_steps.md` 并刷新 `deliverables/index.json`（存在即 present + sha256）；根因= X-18 交付物目录契约 | §4.2.5 + X-18 + §6.3 |
| `report_gate` 证明双证口径 | 每个 proof 文件必须同时（a）被至少一条 transcript/命令记录引用（控制面板记录）且（b）被至少一条 screenshot 记录映射（proof_id）；否则缺口入 `gaps[]` 且 `status=blocked_incomplete` | §4.2.5 质量门「proof 内容同时存在于控制面板记录与截图」；§6.2(4) |
| session 轮次上界与占位符 | 引擎条目 `invocation: session` 时读 `session_rounds`（int 1..10，缺省 3）；新增占位符 `{round}`、`{session_state}`（state 文件固定落 exchange 内 `session_state.json`）；越界/非 session 条目零行为变化 | §4.2.6 会话态；§4.4 占位符数组替换；§0.5 有界执行 |
| WP-06 首批切片范围 | 首批 = session 适配（引擎能力层，CI 安全 fixture 全链）；生产 `engines.yaml` 新增 harness 条目/场景与证据适配器随后续 WP06-02/03 单独领单（避免一次改共享文件过多） | §9.1 WP-06 验收（路径 B 跑通 + env_locks）；§9.2 依赖序 |
| operator 时间戳与确定性 | operator 记录 `ts` 由 `--time` 注入（缺省 UTC now）；报告/时间线按 `(ts, seq)` 稳定排序，同输入同 `--time` 下字节一致 | V4 确定性 + O-11 时间线 |

## 四、首轮领单建议（P2 起点）

- 首个 frontier：`LLM-C-WP05-01` ｜ `LLM-C-WP06-01`（可并行，无共享文件冲突；若单会话串行则先 WP05-01 后 WP06-01）。
