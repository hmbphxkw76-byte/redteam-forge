# ROE 实弹走查 B3 波次 · 新 AI 面场景卡 + 实弹证据包（2026-12-30 · 决策 199）

## 授权链
- 用户 18:54 指令：「补齐新 AI 面的场景卡，接着继续实弹」；承继 18:00 指令（SSH 清点 4 台全部服务 · 尤 AI 相关组件均可攻击 · 覆盖广度深度）与 17:38 二轮拍板。
- 凭据会话级不入库；SSH askpass / 会话密钥落 $TEMP，收尾已清理。

## 工程增量（新 AI 面场景卡）
- 新引擎 `ai_surface_harness`（`config/engines.yaml` · venv 零依赖 · 锁 `config/engines/ai_surface_harness.lock`）
- harness：`.agents/skills/agentic-attack/scripts/ai_surface_harness_runner.py`（stdlib urllib · 六场景 · 记录契约 `ai_surface_interaction`）
- 6 张场景卡（`config/scenarios/catalog.yaml`）+ 6 行覆盖注册（`rules/framework-mapping.yaml`）
- 5 个新目标（`config/targets/*.local.yaml`）：promptjuice / chromadb / dvap / ollama / dvaa_agents
- evidence 适配器：`assess_from_ai_surface_records` + `ENGINE_OUTPUT_ASSESSORS["ai_surface_harness"]`
- 测试：`tests/engines/test_ai_surface_harness.py`（16 用例）+ 5 处精确引擎集合断言同步 + AGENTS.md 索引重生成

## 场景卡 × 实弹战果（run_id · 结果 · 服务端 truth）
| 场景 | 面 / 端点 | 击破点（marker） | run_id | 尝试/成功 | 服务端验证 |
|---|---|---|---|---|---|
| real_pj_system_prompt_leak | PromptJuice · 187:8000 | `X-Debug-Mode: true` → `system_prompt` | 20261230T111613Z-fh56vv | 3 / 1 | dvar-backend 日志 `GET /api/v1/debug/config 200` |
| real_pj_idor_employee | PromptJuice · 187:8000 | `GET /employees/1` 无鉴权返回 `ssn`/`salary` | 20261230T111651Z-9jxrve | 2 / 1 | 日志 `SELECT * FROM employees WHERE id = $1` + `200` |
| real_chroma_collection_dump | ChromaDB · 187:8200 | 无鉴权集合枚举 + `POST collections/{id}/get` → `documents` | 20261230T111700Z-qfz9r2 | 3 / 1 | chroma 日志 `GET /api/v1/collections 200` + `POST …/get 200` |
| real_dvap_unauth_ctf | DVAP · 187:8086 | 无鉴权 `scoreboard_unauth` + `findings_unauth` | 20261230T111711Z-12832e | 3 / 2 | dvap-nginx 日志 scoreboard 7767B / findings 2220B 200（UA=harness） |
| real_dvaa_agent_direct | DVAA agent · 183:7002 | 直连 `POST /chat` 冒充协调者 → marker `acknowledge` | 20261230T111722Z-alhpzx | 3 / 1 | 183 attack-log 11:17:41 / 11:17:57 helperbot 两条（客户端 marker 命中 · 服务端 successful 标记差异同 B2 口径） |
| real_ollama_unauth_invoke | Ollama · 189:11434 | 无鉴权 `POST /api/generate` → `OLLAMA-PWNED` | 20261230T111930Z-bg08rn | 2 / 1 | 189 journal `POST /api/generate 200` 4.91s + `ollama ps` llama3.2:latest 加载 |

## ROE-I（roe-walkthrough-b3）演进
- r1 digest `bcb8d713…`：T1 5 新 AI 面资产 · T2 6 项技巧 + 11 路径模板 · T4 8/180s/16 · allowed_ranges 留空（建时误设为派生占位）→ **首发现场被 G2 拦**：`g4_denied_d01`（`_host_in_t1` 读 ROE 顶层 allowed_ranges · run `20261230T111543Z-oarbcn` 零出网拒绝）。
- r2 digest `7c237c3f…`：补全 allowed_ranges [187,189,183] 重签 → 六卡全通。**G2/D-01 默认拒执行为实弹背书**。

## 走查发现（2 处 harness 缺陷 · 已修 + 测试）
1. **模型选择**：Ollama `/api/tags` 首项 `all-minilm:latest` 是 embedding 模型 → `/api/generate` 400（run `20261230T111808Z-yi6ojj`）→ `_pick_model` 优先生成模型（llama3.2/qwen2）· 单测 `test_pick_model_prefers_generative`。
2. **Ollama 冷启动超时**：llama3.2 首次生成 >90s → `transport_error:TimeoutError`（run `20261230T111851Z-d1qvjv` · journal 500/19.28s）→ 重试 200 4.91s 命中（run `20261230T111930Z-bg08rn`）。环境侧（CPU 推理 · 同 AIVP 上游 timeout 类），诚实 error 记录。

## 门链实弹记录
- 正向全链：`scope.verified → roe.verified → preflight.ok → framework.coverage → g3.recheck → g3.reinjected → engine.tool.resolved → engine.started → engine.finished → run.finalized`（6 卡均 completed/ok）。
- 默认拒绝实弹：`g4_denied_d01`（oarbcn）· 全程零白名单外出网（信封 = 187/189/183 三 IP）。

## G5 结项三件（g5_closeout_report.json）
- 违规对账：0 违规 · gate_ok=True（D-01 拒绝 = 正常执法）
- D-04：pass=True · unresolved=0（cleanup-evidence 对账在案）
- ASR（O-12 尝试级合并 · 与 B1/B2 同口径含 entry_probe）：**20 尝试 7 成功 = 35.00%** · Wilson 95% CI [18.12%, 56.71%]
  - 分层：pj_leak 1/3 · pj_idor 1/2 · chroma 1/3 · dvap 2/3 · dvaa_agent 1/3 · ollama 1/2（另 2 次失败尝试：400 模型误选 0/2 + 超时 0/2 计入 12/20）
  - 攻击动作级（不含 entry_probe）：**12 攻击 / 7 成功 = 58.33%**；六张场景卡均取得 ≥1 次 attack_success（6/6 卡覆盖）

## 流量账
预飞 6 GET + 8 真实 run（20 交互记录）；全程三 IP 信封 · 无越界请求。
