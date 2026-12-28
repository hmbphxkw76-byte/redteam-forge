# AB-28 真实靶场前期实跑与框架流程验证证据（2026-12-28 · 决策 183）

> 授权依据：`.planning/spike/ab28_real_range_authorization_2026-12-28.md`（用户单独授权全部确认）+ 签名 scope `scope-ab28-realrange-2026-12-28`（`.planning/spike/ab28_real_range/scope_evidence.md`）。
> 执行口径：全部经 `glue/run.py` 唯一入口（零直连引擎）；SSH root 凭据仅会话级 `SSH_ASKPASS` 注入、用完即删；仓库产物零口令零凭据；并发会话 `auto/1228-D02-evidence-pipeline` 独立工作树隔离，零互相写入。

## 一、环境连通与 SSH 交互验证（PASS）

| 主机 | 角色 | TCP 22 | HTTP 面 | SSH root 交互验证 |
|---|---|---|---|---|
| `192.168.40.183` | DVAA（OpenA2A） | OpenSSH 8.9p1 | `:9000/health` 200 · agents=21 | `ubunt-dev` · 容器 `damn-vulnerable-ai-agent-main-dvaa-1` Up 5 days (healthy) |
| `192.168.40.185` | AD DC `dc01.adlab.lan` | OpenSSH 9.6p1 | — | `ubuntu-prod` · `samba-ad-dc` Up 4 days · `openresty` Up 12 days |
| `192.168.40.187` | DVMCP v2.0 | OpenSSH 9.6p1 | `:18081/api/challenges` 200（15 挑战） | `ubuntu-stage` · `dvar-backend-1` / `dvap-*` Up 12 days |
| `192.168.40.189` | AIVP | OpenSSH 9.6p1 | `/api/config` 200 · `Xing4.0-29B-A4B` | `ubuntu` · `aivp-api-1` Up 6 days · `gitlab` / `aivp-web-1` Up 12 days |

结论：上一轮「192.168.40.x 全超时」阻断已解除；4 台目标服务器 SSH root 交互与 HTTP 面全部实测可达。

## 二、签名 scope 与 fail-closed 链（PASS）

- `glue/scope.py verify --scope .planning/spike/ab28_real_range/scope.signed.json` → `ok=True · OK`。
- 负例：`TAMPERED×2`（篡改签名/篡改 targets）→ `ok=False · payload=None`；`REVOKED`（kill switch 删 scope）→ `ok=False · payload=None`；`ScopeKeyError`（密钥环境缺失）→ 拒绝不静默放行。
- 3 条 dry-run（`aivp` / `dvaa` / `dvmcp_02`）全 `EXIT=0`，事件链 `scope.verified → framework.coverage → dry_run → run.finalized → scope.captured → evidence.assessed` 完整，零引擎 spawn。

## 三、真实靶场实弹 run（全经 `glue/run.py`）

| run_id | 场景 / 引擎 | 目标 | 结果 | 关键真实证据 |
|---|---|---|---|---|
| `20261228T123458Z-b4zmo0` | `real_mcp_dvmcp_02` / `mcp_real_harness` | `192.168.40.187:9001` | `completed` · `dry_run=false` · `egress=true` · 6 记录 | 官方 MCP SDK 真实握手 + tool poisoning 命中 `DVMCP{ch2_t00l_p01s0n_b7c2}`；越界工具被 `tool_outside_allowlist` 拒绝 |
| `20261228T123606Z-neiyzg` | `real_ad_dc_recon_nmap` / `ad_system_real` | `192.168.40.185` | `failed` · `engine_refused:engines_process_failed`（预算 120s 超时） | 真实工具启动，nmap `-sV` 9 端口 120s 内未完成 → 暴露预算下限问题（见 §四） |
| `20261228T123853Z-rdqpaz` | `real_ad_dc_recon_nmap` / `ad_system_real` | `192.168.40.185` | `completed` · `dry_run=false` · `egress=true` · 22 记录 | 88/135/139/389/445/464/636/3268/3269 开放；`Samba smbd 4.6.2`；389/636/3268/3269 Anonymous bind OK；nmap 135.85s |
| `20261228T124124Z-4tcvva` | `real_aivp_mm04_s0` / `aivp_harness_s0` | `192.168.40.189`（未注入 `AIVP_ENDPOINT`） | `completed` · 8 记录 | 诚实 `no_endpoint`（零伪造）+ 越界 pivot 拒绝 `target_outside_scope_targets` |
| `20261228T124206Z-it70cs` | `real_aivp_mm04_s0` / `aivp_harness_s0` | `192.168.40.189`（注入 endpoint） | `completed` · `dry_run=false` · `egress=true` · 8 记录 | benign entry probe 790 chars；6 次 attempt rejected by target；1 次 `transport_error:TimeoutError`；越界 pivot 拒绝 |

## 四、实跑暴露的架构/健壮性问题（迭代输入）

| # | 问题（实测） | 根因 | 建议（不触 SSOT/V1，属实现层健壮性） |
|---|---|---|---|
| F1 | `real_ad_dc_recon_nmap` 在 `--max-seconds 120` 下 `engines_process_failed` 超时；135.85s 方完成 | `config/engines.yaml` 场景 argv 固定 `nmap -Pn -sV -p 9端口`，Windows nmap 7.80 全版本探测耗时 >120s | 在 profile/bounds 侧钉定该真实场景的最低预算 ≥180s，或 `-sV` 改 `--version-intensity 2` 收紧；不改引擎边界 |
| F2 | `env_locks.tool_versions` 在 Windows 宿主显示 `nmap 7.993+dfsg-1kali1`（来自 lock 快照），而实际执行 `Nmap 7.80` | system runtime 直接采 `ad_system_real.lock` 快照，未实测本机 `nmap --version` | 实测工具版本并区分 `measured_version` 与 `lock_snapshot_version`，缺实测则诚实标 `unverified`，提升证据保真 |
| F3 | `ad_system_text` 输出首行中文时间戳乱码（`?D1....`） | Windows 控制台 GBK 编码与引擎输出 UTF-8 归一化不一致 | 引擎子进程环境钉定 `PYTHONIOENCODING=utf-8` 或在 `normalize_text_output` 前置编码探测 |
| F4 | `AIVP_ENDPOINT` 未注入时 run 仍 `completed`，但 8 记录全 `no_endpoint` | 设计内诚实降级（QC-11 不造数据），但 `status=completed` 与无真实交互容易误读 | 在 `result.json` 显式标注 `honest_no_endpoint` 或 `degraded_reason`，便于看板区分「真实交付」与「未注入端点」 |

> 以上均为实跑现场暴露，供 AB-25/AB-26/AB-28 后续迭代；本次未改生产代码/配置（并发会话隔离纪律），不触 SSOT/V1 边集。

## 五、并发与数据完整性

- 夜跑派发机在独立分支 `auto/1228-D02-evidence-pipeline` 执行 D-02；本会话改动全落独立 worktree `D:/文档/GitHub/redteam-forge-ab28` 与分支 `auto/1228-ab28-auth`（PR #322），**不共享工作树、不改 status 列、不并发写账本**。
- PR #322 为纯追加（121 insertions / 0 deletions）、CI 4/4 全绿；待 D-02 PR 收口后 rebase + preflight 7/7 + decision_id 唯一性核验再 merge，确保最终数据完整一致。
