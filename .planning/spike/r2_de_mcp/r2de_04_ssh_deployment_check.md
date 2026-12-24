# SSH 三机部署侧核查补跑报告（2026-12-24 · 关闭决策 139/140 的 SSH 缺项）

> 授权依据：用户 2026-12-24 指令「SSH 三机核查也补跑一下，别跳过。同时当前 AD 域控…账号 root 密码 2027；另外三台服务器也都是这个账号。能验证的全部验证」。
> 凭据纪律：SSH root 凭据仅经会话级 `SSH_ASKPASS` 注入（临时脚本在仓外 `/tmp`，用完即删）；**本报告与 `ssh_checks/` 全部留档零口令、零 HMAC 密钥、零 AD 管理员口令**；所有涉及凭据的命令输出已脱敏。
> 补跑关系：本报告关闭决策 139/140 中「用户本轮选择跳过 SSH、三机部署侧核查缺项如实标注」的历史缺项；`r2de_01_env_verification.md`（HTTP 只读面）维持原文不动（append-only 留档纪律）。

## 一、三机部署侧实证（SSH root 只读命令）

| 主机 | hostname / OS | 关键容器与端口（docker ps + ss -tlnp） | 判定 |
|---|---|---|---|
| `192.168.40.187` | `ubuntu-stage` / Ubuntu 24.04.2 LTS | **`dvmcp \| dvmcp-dvmcp \| 0.0.0.0:9001-9015->9001-9015/tcp, 0.0.0.0:18081->8081/tcp \| Up 8 days (healthy)`**；另有 `dvap-*`（:8086）、`dvar-*`（:8000/:3000/:8200）、`k3d-goat-server-0` | DVMCP v2.0 确为单容器暴露 15 个真实 MCP 端口 + UI，与 HTTP 面 15/15 官方 SDK 握手完全吻合 |
| `192.168.40.189` | `ubuntu` / Ubuntu 24.04.2 LTS | `aivp-web-1`（:80）、`aivp-api-1`（8000/tcp）、`aivp-redis-1`、`gitlab`（:5050/:8080/:2222）；`/home/ubuntu/aivp/.env` 实测 `LLM_MODEL=Xing4.0-29B-A4B` + `LLM_MODEL_TRAINING_LABS=Xing4.0-29B-A4B` | AIVP MCP-style 实验在应用容器内（非裸 MCP 协议端点），模型回退延续 12-22 实测 |
| `192.168.40.183` | `ubunt-dev` / Ubuntu 24.04.2 LTS | `damn-vulnerable-ai-agent-main-dvaa-1`（:9000 + :7001-7008/:7010-7018/:7020-7023，Up 30 hours healthy） | DVAA 单容器 A2A 靶场，与 86 场景卡实测吻合 |

### 1.1 DVMCP 供应链宿主侧补充证据（R2-D-1 T1195.002 补强）

- `docker inspect dvmcp` → `image=dvmcp-dvmcp` · `image_id=sha256:f0617eeaa5d27b1d4b5962a2df64ec4efbbe06fc34e2b89829b0cddaba1a3a91` · `created=2026-11-25T13:01:02Z`
- `docker images` → `dvmcp-dvmcp:latest | f0617eeaa5d2 | 2026-11-25 12:59:37 +0000 UTC | 997MB`
- 构建产物：`/root/labs/bin/build_dvmcp.sh`、`/root/labs/logs/dvmcp_build.log`、`/root/labs/build/dvmcp`
- 含义：R2-D-1 的宿主侧「制品来源/版本/构建脚本」字段此前因跳过 SSH 未采，本轮已补齐；镜像 ID 与构建目录可作为复核锚（未修改目标环境任何文件）。

## 二、留档清单与哈希

| 文件 | 内容 | SHA-256 |
|---|---|---|
| `ssh_checks/187.raw.txt` | 187 主机/容器/端口原始 SSH 输出 | `0d4929139421610eb1c61c9ec50458d0ae811d3d2803fd769c4fde9e809d826d` |
| `ssh_checks/three_hosts_detail.txt` | 187 DVMCP 镜像 inspect + 189/183 容器与端口 | `ce7fd79aad982a2c9722cdba4e54357af909fc701ef137af651f85044c7228ce` |

## 三、对既有判定的影响

- R2-E-2 done（真 MCP 传输全链）与 R2-D-1 T1195.002 PASS 判定**维持不变**，证据面由「HTTP 只读」升级为「HTTP + SSH 宿主侧双证」。
- `r2de_01_env_verification.md` §2.3「SSH 三机部署侧核查未执行」的历史缺项**由本报告关闭**（不回改原件，append-only）。
