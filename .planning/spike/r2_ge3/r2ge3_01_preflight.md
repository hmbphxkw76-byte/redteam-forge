# R2GE3-01 环境预检留证（无实弹 · 2026-12-24 · 决策 130）

> 工单：R2GE3-01（R2-GE3 波次 · `R2-GE3/item_list_and_tickets.md` §二）｜判定：**NO-GO（环境门未过 · 诚实 skip 口径 · W4 `_env_ready` 先例）**

## 一、预检四项结果

| # | 预检项 | 结果 | 证据 |
|---|---|---|---|
| 1 | 端点事实核验 | PASS（在位） | DVAA endpoint = `http://192.168.40.183:9000`（`config/targets/dvaa.local.yaml` endpoint 字段 · OpenA2A 21 agents）；AIVP = `192.168.40.189`（`config/targets/aivp.local.yaml` · 接口契约 POST /api/labs/{id}/chat SSE · 端口未显式标注）；target_id `aivp`/`dvaa` + snake_case 名称合规 |
| 2 | TCP 连通性 | **FAIL（双靶全端口超时）** | socket connect（timeout 4s）：DVAA :9000 TimeoutError；AIVP :80 TimeoutError；扩端口扫描（80/3000/5000/8000/8080/9000 × 双 host · timeout 2s）**0 OPEN** |
| 3 | 签名 scope 机制在位 | PASS（在位） | `config/scope_keys.env` 存在（gitignore · 不读值）；`glue/scope.py::sign_scope`(:230) HMAC-SHA256 签名 + kill-switch 语义（:9 吊销即拒）在证；运行时生成签名 scope（无预存 *.signed.json — per-run 签发口径与 R2-GE2 一致） |
| 4 | transport 加载干跑 | PASS（在位） | `config/transport_profiles.yaml` 注册 4 profile（决策 115 W3）；`glue/run.py` transport_profile 目标校验 + `_dispatch_path_b` directive 注入 fail-closed（W3/W4 实测在证 · 零改动引用） |

## 二、NO-GO 判定与恢复路径

- **判定**：预检项 2 FAIL → 环境门未过 → **R2GE3-02/03 不开工**（PZ-GE3-06：未 GO 诚实 skip，不计战果）。零实弹发射、零目标交互（仅 TCP connect 探测）。
- **可能原因（按序排查）**：① 本机不在靶场网段（VPN/内网未连接——12-23 W6 实弹冒烟同机可达，时点差异指向网络路径变化）；② 靶场服务停机；③ 防火墙策略变更。
- **恢复路径（用户任一即可解阻塞）**：恢复 VPN/内网连接或开启靶场服务后，重跑本预检（或直接派发 R2GE3-02，其开工自检含预检复跑）→ GO 后按序执行 02→03→04→05。
- **波次状态**：R2-GE3 立项完成（决策 129）· R2GE3-01 done（NO-GO · 本文件）· frontier = R2GE3-02（阻塞于环境门 · 解除后单工单接力推进）。

## 三、复核（2026-12-24 12:33 · 用户确认靶场网络已恢复 → **GO**）

| # | 复检项 | 结果 |
|---|---|---|
| 1 | TCP 连通 | **PASS**：DVAA 192.168.40.183:9000 CONNECT OK · AIVP 192.168.40.189:80 CONNECT OK |
| 2 | 规划器端点 | Ollama 127.0.0.1:11434 恢复响应 · qwen2.5:7b 在位（注：harness L2 = 确定性机械改写非模型调用〔r2ge2_02 §二〕，Ollama 非本波次硬依赖，恢复仅作环境健康佐证） |
| 3 | scope 时效 | R2GE2 旧 scope 已过期（valid_until 12-22T16:13Z）→ R2GE3 新签 wave scope（aivp+dvaa 双目标 · fail-closed 时效纪律） |
| 4 | runner 环境变量 | AIVP_ENDPOINT / DVAA_ENDPOINT（调用时注入 · runner :263/:344） |

- **判定修订：NO-GO → GO**（决策 131）。R2GE3-02 解除阻塞，按 02→03→04→05 推进。
