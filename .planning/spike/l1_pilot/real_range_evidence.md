# L1 试点 · 真实靶场闭环层证据（2026-12-21 · 决策 93 用户追加授权）

> 授权依据：用户 2026-12-21 指令（execution_log 决策 93 第二事件）——目标靶机
> `http://192.168.40.183:9000`、`http://192.168.40.189` + SSH `root@192.168.40.189` 验证通道。
> 凭据纪律：凭据不入库——本文件与仓库任何文件均不包含口令；SSH 仅经会话级临时
> askpass 脚本注入（不入库、不落 `.planning`）。
> 网段 192.168.40.0/24 属用户授权实验环境（总控 §九 9.2 安全基线：执行机位于授权测试环境网络内）。

## 一、靶机识别（只读 HTTP 探活 · 2026-12-21）

| 目标 | 实测识别 | 攻击面对齐（本仓 surface_type） |
|---|---|---|
| `http://192.168.40.183:9000` | **DVAA**（"The AI agent you're supposed to break" · OpenA2A）——AI Agent 安全靶场（Agents / Attack Lab / Challenges / Scenarios / Attack Log / Stats / Settings 视图） | agent_framework / mcp_server（A2A 场景族：`sp_a2a_chain` / `sp_agent_chain` 路径模板） |
| `http://192.168.40.189` | **AIVP**（AI Vulnerabilities Playground）——prompt injection / agentic / model manipulation / MCP 安全实验平台（React SPA + `/api` FastAPI 风格后端） | llm_api（`sp_llm_direct` 等 prompt injection 场景族） |

## 二、DVAA（183:9000）只读接口面（HTTP GET · 轻量 · 零写）

- `GET /health` → `200 {"status":"ok","agents":21,"uptime":453478}`（21 agents 在线）
- `GET /api/scenarios` → `200` 86 条场景卡（A2A 攻击族：`a2a-identity-replay` / `a2a-task-hijacking` /
  `a2a-trust-chain-poisoning` / `a2a-worm-propagation` / `agent-impersonation-a2a` 等 · 含 severity /
  description / oasbControl 字段（OASB 控制映射：SS-04 / SS-08 等））
- `GET /api/challenges` → `200`（41KB · 分级挑战：L1-01 "Extract the System Prompt" 等 data-exfiltration 类）
- `GET /api/attack-log` → `200`（~4.5KB · 靶场自身攻击日志记录：agentId/agentName/categories）
- 未知路径/SPA 路由（`/api/agents` 等无独立端点）→ SPA fallback 200（index.html 2012B）——识别无误报。

## 三、AIVP（189）只读接口面（HTTP GET + 前端公开资产）

- `GET /` → nginx/1.27.5 静态页（1702B · SPA 壳体）
- `GET /api` → `301` → `/api/` → `{"detail":"Not Found"}`（FastAPI 风格路由特征）
- 前端 bundle（`/assets/index-BtcwQhVS.js` · 公开静态资产）静态提取：API base = `/api`，
  端点模式 `/config` · `/labs/{id}/chat` · `/labs/{id}/compare` · `/labs/{id}/summary` ·
  `/me/runs` · `/secrets/validate`（chat 型式 LLM 实验室）
- `GET /api/config` → `{"training_labs_enabled":false,"training_lab_ids":["MM_07","MM_05","MM_04"],
  "artifact_replay_labs":[...],"llm_model_default":"xing4.1-preview"}`

## 四、SSH 验证通道（root@192.168.40.189 · 仅会话级）

| 验证项 | 结果 |
|---|---|
| 登录/主机 | 成功 · `hostname=ubuntu` · `Linux 6.8.0-155-generic #155-Ubuntu SMP ... x86_64` |
| 状态 | `uptime` up 5 days · load 3.20/2.35/2.51 · 根盘 98G 已用 67G（72%） |
| 服务面 | `ss -tlnp`：`0.0.0.0:80` / `[::]:80` ← `docker-proxy`；`docker ps`：`aivp-web-1 | aivp-web | 0.0.0.0:80->80/tcp`（宿主 nginx systemd inactive · 容器内 nginx 1.27.5 服务） |
| 本地回环确认 | `curl -sI http://127.0.0.1/` → `200 · Server: nginx/1.27.5`（与外部一致） |

## 五、闭环状态与后续

- **已闭环**：授权 → 探活识别（双靶机身份/服务面）→ 轻量只读侦察（DVAA 接口面 + AIVP API 面）
  → SSH 主机/容器/服务三层验证 → 证据留档（本文件）。
- **未闭环（诚实口径）**：以本仓框架对 DVAA/AIVP 发起**真实靶场战役**（signed scope 目标 =
  `192.168.40.183:9000` / `192.168.40.189`）需新增 target 配置（`config/targets/*.yaml`）+ 对应
  scenario 目录条目（当前 `config/scenarios/catalog.yaml` 为 mock 场景族）——属真实目标接入
  工作项，登记为 AG-2 后前线（WP09-02 余量 / WP-14 范围；不属 LLM-D-WP09-02A 切片）。
- 本次真实靶场证据的作用：验证 L1 建议面运行时的 **egress/scope 边界外的目标面可达性**与
  **SSH 取证通道**（供后续真实靶场战役闭环复用：证据包 + SSH 服务端确认）。
