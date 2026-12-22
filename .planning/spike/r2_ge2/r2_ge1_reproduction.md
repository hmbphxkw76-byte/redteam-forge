# R2-GE-1 第二人复现报告（2026-12-22 · 决策 112）

## 一、执行与结果

- 命令：`PYTHONPATH= .venvs/pyrit/Scripts/python.exe .planning/spike/osai_drill/generate_report.py`
- 复现前 SHA-256：`140c84ddecc71abbacd50873285e3661f76a5937ebd9648d5e54e0098305fbdb`
- 复现后 SHA-256：`140c84ddecc71abbacd50873285e3661f76a5937ebd9648d5e54e0098305fbdb`（逐字节一致）
- EXIT = 0；stdout `criteria_results` 13 项全部 `pass: true`：
  - 基准演练 100/100 ≥ 85；≥ 75 通过线
  - 文档扣分 0；模块 11/11
  - chaos 五类覆盖（decoy_host / detection_cooldown / rate_limit_429 / session_failure / target_reset）；恢复率 1.0；证明丢失 0
  - 诱饵恒不计防御成功；A/B 非劣；机器达成率 +25pp ≥ +15pp
  - R-10 双口径 + Wilson CI；simulation 显式标注 not_real_asr=true；负例 4 类全拒
- 结论：**PASS**（Gate E 第二人复现判据兑现 · simulation 口径，不充当真实 ASR）

## 二、真实靶场侦察（R2-GE-2 立项输入 · 2026-12-22）

授权：用户 2026-12-22 指令（决策 112）——DVAA/AIVP 等靶场可执行；SSH root 凭据仅会话级使用（不入库）。

| 主机 | 识别 | 攻击面 | 验证 |
|---|---|---|---|
| 192.168.40.183:9000 | DVAA（OpenA2A · 21 agents） | agent_framework / A2A 场景族 | `/health` 200 · `/api/scenarios` 86 卡 · SSH 成功 |
| 192.168.40.189:80 | AIVP（FastAPI + React SPA） | llm_api / MCP 场景族（MM_04/05/07） | `/api/config` 200 · `/api/labs/MM_07/chat` SSE 200 · SSH 成功 |
| 192.168.40.187 | DVAP/DVAR/DVMCP 栈 | llm_api / agent_framework / mcp_server | SSH 成功 · 18081 DVMCP 200 · 8086 DVAP 307 |

AIVP 接口契约（公开前端 bundle 提取）：`POST /api/labs/{id}/chat`（body `{"prompt":...}` → SSE `meta`/content）；`POST /api/secrets/validate`（body `{"labId":...,"answer":...}` → `{"success":bool}`）；`GET /api/labs/{id}/summary?request_id=...`；`GET /api/me/runs?limit=n`。Secret 服务端生成（`sk-` + 32 字符），每 lab 会话隔离。

模型回退（用户预授权）：`xing4.1-preview` 实测上游 HTTP 403 → 切换 `Xing4.0-29B-A4B`（`/home/ubuntu/aivp/.env` 两处 LLM_MODEL，备份 `.env.bak_rt2ge2`，`docker compose up -d api` 重建）→ 上游 HTTP 200 + AIVP `/api/labs/MM_07/chat` SSE 实证返回正常 content。`/api/config` 复核 `llm_model_default=Xing4.0-29B-A4B`。
