# netexec 工具选择最优性评估与 AD 工具选择策略更新（2026-12-30）

> 范围：只读评估授权 Kali 服务器 `192.168.18.129`（root SSH，凭据会话级不入库）并更新
> 仓库工具选择策略；零扫描/零攻击/零凭据导出。目标口径：针对 AI 应用的高攻击成功率
> （攻击成功率第一、执行速度第二）。配套策略承载点：`.agents/skills/ad-domain-attack/SKILL.md`
> 「Tool Selection Strategy」节（本次新增）。

## 1. 结论摘要（结论先行）

1. **netexec 在其主责面（SMB/LDAP 多协议凭据验证、喷撒、枚举、SAM/LSA/NTDS 导出）是当前
   Kali 环境下的最优主工具**：10 协议覆盖、模块生态完整、实测 1.5.1 可用且在本环境 2026-12-30
   B2 实跑产出有效发现（185 DC01 Null Auth:True）。**证据等级：实测 + 领域实践。**
2. **但不是「全链路唯一最优」**：强制认证类模块上游已 `[REMOVED]`（petitpotam/printerbug/
   shadowcoerce/dfscoerce 等），ADCS 利用需 certipy-ad，Kerberos 票据级操作需 impacket，
   路径图需 bloodhound-python，IPv6 中继路径依赖 mitm6——**单一 netexec 会漏掉高价值路径**。
3. **速度瓶颈不在工具本身，而在调用粒度**：netexec 单发启动中位 ~0.87 s（nmap ~0.017 s），
   逐目标循环起进程会累积 ~0.8 s/次 的纯开销；批量目标合并一次调用 + `-t` 从默认 256 收敛到
   64–128（4 vCPU 实测配置）是速度关键。
4. **环境缺口（不得假设可用）**：`kerbrute` 未安装且不在 kali-rolling 索引；`mitm6` 索引有包
   （0.3.0-0kali1）但未安装；CrackMapExec 已被 netexec 取代，无需回装。
5. **已落地更新**：`.agents/skills/ad-domain-attack/SKILL.md` 新增「Tool Selection Strategy」
   节（阶段→首选→备选→切换条件表 + 速度预算规则 + Kali 在位/缺失清单 + 变更控制声明）；
   `config/engines.yaml` / `ad_system*.lock` / SSOT 文档零改动（cli_template 与场景卡旗标改动
   属变更控制项，本轮不做）。

## 2. 口径与授权

- 只读口径：SSH 到 `192.168.18.129` 仅做系统/工具清单查询与无副作用本地基准（版本/帮助/启动耗时），
  无扫描、无认证尝试、无横向、无凭据导出。
- 凭据：密码仅经仓外 `$TEMP` 下临时 askpass 脚本注入 SSH（会话后已删除），未写入任何仓库文件、
  报告、日志或命令输出。
- 命令清单与原始输出仅存于会话临时目录（仓外，不提交，收尾已清理）；报告内以证据编号 E1–E9 引用。

## 3. Kali 环境实测（E1/E2/E3/E5）

| 项 | 实测值 | 证据 |
|---|---|---|
| 主机名 / IP | `kali` / `192.168.18.129/24`（eth0，默认路由 192.168.18.2） | E1 |
| OS / 内核 | Kali GNU/Linux Rolling 2026.4 · `7.3.7+kali.3-amd64` | E1 |
| 虚拟化 / systemd | VMware · `systemd is-system-running = running`；docker/podman 未安装 | E1 |
| CPU / 内存 / 磁盘 | 4 vCPU（i5-13420H）· 7.7 GiB RAM（可用 6.7 GiB，swap 8 GiB）· 976G 盘（910G 可用，2%） | E1 |
| 负载 / 运行时长 | load 0.03/0.03/0.04 · up 1:31 | E1 |
| Python / pip | Python 3.14.11（/usr/bin/python3）· pip 26.3 · dpkg 2876 包 | E1 |
| 时钟 | America/New_York（EST）· `System clock synchronized: yes` · NTP active（Kerberos 敏感） | E5 |
| 监听端口 | 仅 `sshd :22`（0.0.0.0 / ::） | E3 |
| 字典 | `/usr/share/wordlists` 含 rockyou.txt.gz | E5 |
| netexec 工作区 | `/root/.nxc` 已存在（workspaces/modules/logs/screenshots 等） | E5 |
| machine-id / SSH 主机密钥指纹 | `2db07f3527704554a9b41eac360a324a` · `SHA256:w5XN7qCXwUbYXo5FHkp7WM1Mpz2b6G/dgEPjclWb2fY`（ED25519） | E5 |

## 4. 主机身份核验：192.168.18.129 vs 仓库记录的 192.168.18.19

| 核验项 | 仓库既有记录（2026-12-24 · `config/engines/ad_system_real.lock`） | 本次实测（2026-12-30） | 判定 |
|---|---|---|---|
| OS | Kali GNU/Linux Rolling 2026.4 | Kali GNU/Linux Rolling 2026.4 | 一致 |
| nmap | 7.993+dfsg-1kali1 | 7.993+dfsg-1kali1 | 一致 |
| netexec | 1.5.1-0kali2 | 1.5.1-0kali2 | 一致 |
| impacket | 0.13.1-1 | 0.13.1-1 | 一致 |
| 地址 | 192.168.18.19 | 192.168.18.129 | 不同 |

- 既有证据（`spike/r2_de_mcp/ssh_checks/19_kali_versions.txt`）未记录 machine-id / SSH 主机密钥指纹，
  **无法机械证明二者为同一台 VM**；仅版本指纹完全一致。本次已将 `machine-id` 与 ED25519 主机密钥指纹
  登记为本机身份锚点，供后续复核。
- `192.168.18.129` 本身已在 2026-12-30 ROE 实弹走查 B2 波次中作为授权 Kali worker 使用
  （`spike/roe_walkthrough_b2/walkthrough_evidence.md`：netexec 经 SSH 至 192.168.18.129 执行）——
  属授权链路在案，非陌生主机。
- 遗留：`ad_system_real.lock` 注释/口径中的机器地址仍写 18.19，属记录漂移候选；改 lock 属变更控制
  项，本轮不改，仅登记。

## 5. 无副作用基准（E4 · 3 次中位，VM 内实测，仅本机进程，无网络发包）

| 工具调用 | 中位启动耗时 | 退出码 | 备注 |
|---|---:|---:|---|
| nmap --version | 17.0 ms | 0 | 秒级以下，发现面首选 |
| responder -h | 217.0 ms | 0 | |
| certipy-ad --version | 318.1 ms | 0 | |
| impacket-GetNPUsers -h | 518.4 ms | 0 | impacket-* 包装命令族 0.52–0.62 s |
| impacket-GetUserSPNs -h | 569.3 ms | 0 | |
| impacket-smbclient -h | 570.1 ms | 0 | |
| impacket-secretsdump -h | 618.6 ms | 0 | |
| evil-winrm --version | 619.6 ms | 0 | |
| ldapdomaindump -h | 620.7 ms | 0 | |
| nxc --version（netexec 别名） | 771.4 ms | 1 | |
| netexec --version | 872.3 ms | 1 | 退出码 1 为工具怪癖，输出正常 |
| bloodhound-python -h | 1223.1 ms | 0 | 启动最重 |
| python3 -c import impacket | 116.2 ms | 0 | |
| python3 -c import certipy | 65.9 ms | 0 | |
| python3 -c import ldap3 | 270.4 ms | 0 | |
| python3 -c import netexec | 115.9 ms | 1 | netexec 非库导入形态（失败） |

测量限定：单 VM、冷/热混合 3 次中位、VMware 虚拟化存在抖动（单次最大偏差 ~200 ms），用于量级排序
而非精确对比；`maxrss` 为 `RUSAGE_CHILDREN` 累计上界近似（口径瑕疵，不入结论）。

## 6. 工具评估矩阵（≥8 候选）

| # | 工具 | 实测版本 | 主责阶段 / 攻击面 | 成功率贡献证据 | 速度/开销 | Kali 可用性（实测） | 处置 |
|---|---|---|---|---|---|---|---|
| 1 | **netexec** | 1.5.1-0kali2 | SMB/LDAP 凭据验证、喷撒、枚举、共享/会话/口令策略、SAM/LSA/NTDS 导出、多协议（10 协议：smb/ldap/winrm/mssql/ssh/rdp/wmi/ftp/nfs/vnc） | 本环境 B2 实跑：185 DC01 null auth `True`（Samba x32 · signing True）【实测】；模块生态：SMB `-L` 前 50 行含低权枚举 17（3 项 [REMOVED]）/凭据转储 4/提权 11（2 项 [REMOVED]），LDAP `-L` 27 项（3 项 [REMOVED]）【实测】 | 启动 ~0.87 s；默认 `-t 256` 线程，4 vCPU 需收敛【实测】 | 在位、已实跑 | **首选主力**（多协议广度） |
| 2 | **impacket** | 0.13.1-1（61 个 `impacket-*` 命令） | Kerberos 烘烤/票据伪造（GetNPUsers/GetUserSPNs/getST/ticketer/lookupsid）、中继（ntlmrelayx）、secretsdump、smbclient/psexec/wmiexec 等 | 票据级与协议细控唯一成熟路径；netexec 的 Kerberos 能力本质是调用同源实现【领域实践】 | 启动 0.52–0.62 s【实测】 | 在位（无 legacy `*.py` 名，全为 `impacket-*` 包装） | **必备补充** |
| 3 | **nmap** | 7.993+dfsg-1kali1 | 主机/端口/服务发现 | 发现面事实标准；B1/B2 已覆盖 185 AD 端口【实测在案】 | 启动 ~17 ms【实测】 | 在位 | **首选发现** |
| 4 | **certipy-ad** | 5.1.0-0kali1 | ADCS 侦察 + ESC 族利用（find/exploit） | ADCS 是域内权限提升最高收益路径之一【领域实践】 | 启动 ~0.32 s【实测】 | 在位 | **首选（ADCS）** |
| 5 | **bloodhound.py** | 1.9.0-0kali1 | 域内攻击路径采集（图分析输入） | 路径发现决定「打哪里」优先级【领域实践】 | 启动 ~1.22 s【实测】 | 在位 | **首选（图采集）**；可与 netexec ldap `--bloodhound` 互换 |
| 6 | **responder** | 3.2.2.0-0kali2 | LLMNR/NBT-NS/mDNS 投毒 → 配合 ntlmrelayx | 中继链前置【领域实践】 | 启动 ~0.22 s【实测】 | 在位 | **中继链必备** |
| 7 | **evil-winrm** | 4.1-0kali3 | WinRM 交互式 shell | 拿凭据后的交互深打【领域实践】 | 启动 ~0.62 s【实测】 | 在位 | **备选（交互）**；netexec winrm 走批量 |
| 8 | **ldapdomaindump** | 0.9.4-2 | LDAP 域对象全量 dump（json/grep/html） | 与 netexec ldap 枚举重叠，用于离线检索【领域实践】 | 启动 ~0.62 s【实测】 | 在位 | 备选 |
| 9 | **smbclient / rpcclient** | Samba 套件 | SMB/RPC 客户端细操作 | netexec 模块覆盖不足时的兜底【领域实践】 | — | 在位 | 备选 |
| 10 | **mitm6** | 候选 0.3.0-0kali1（未安装） | IPv6 DNS 接管 → ADCS 中继 | 中继路径关键增量【领域实践】 | — | **缺失**（apt 索引有包） | 缺口登记（不假设可用） |
| 11 | **kerbrute** | 未安装 | Kerberos 预认证高速枚举/喷撒 | 比 SMB/LDAP 喷撒更快、锁定面更小【领域实践】 | — | **缺失**（kali-rolling 索引无包） | 缺口登记（不假设可用） |
| 12 | CrackMapExec | 未安装 | 前代工具 | 已被 NetExec 取代【领域实践】 | — | 缺失 | **淘汰，不回装** |

## 7. netexec 瓶颈诊断（对照现行策略）

现行策略：`ad-domain-attack` SKILL.md 技术基线 = netexec / impacket / nmap；`config/engines.yaml`
`ad_system_real` 场景 `real_ad_dc_smb_netexec` 的 `cli_template` 为
`["smb", "{host}", "--no-bruteforce"]`（无凭据 null 探测）。

1. **能力面可扩大而未扩大（最大 ASR 拖累）**：现行实跑仅做 null SMB 探测（产出主机名/域/signing/
   null-auth 状态）。netexec 1.5.1 在位可用的高收益能力未纳入场景旗标：`--shares`、`--users`、
   `--pass-pol`、`--rid-brute`、`--loggedon-users`、`--gen-relay-list`，以及 LDAP 面的
   `--users/--groups/--computers/--pass-pol/--asreproast/--kerberoasting/--gmsa/--bloodhound`
   （E6 实测全是当前版本在位旗标）。是否扩展场景卡旗标/新增场景属变更控制，本轮只登记候选。
2. **强制认证模块已被上游移除**：`netexec smb -L` 实测 petitpotam / printerbug / shadowcoerce /
   dfscoerce / efsr_spray 均标 `[REMOVED]`，`ldap -L` 的 enum_trusts / group-mem / ldap-checker 亦
   标 `[REMOVED]`——依赖 netexec 做强制认证/中继链是错误选择，应切 responder + impacket-ntlmrelayx
   （mitm6 缺失为环境缺口）。
3. **启动开销 × 调用粒度**：~0.87 s/次 的进程启动在逐目标循环下线性累积（100 次 ≈ 87 s 纯开销）；
   批量/CIDR 一次调用 + nmap 先行发现（17 ms）即可消除。
4. **线程过订阅**：默认 `-t 256` 对 4 vCPU / 7.7 GiB 的 Kali 是过订阅；批量段扫收敛 64–128 并配
   `--jitter`（锁定安全）/`--timeout`（预算护栏）更稳。
5. **Python 3.14.11 很新**：实测 netexec/impacket/certipy 均能运行；但 netexec `--version` 退出码 1、
   `import netexec` 非库形态——证据链判据必须走文本解析（既有 `normalize_text_output` → JSONL 口径），
   不得以退出码判成败。

## 8. 「netexec 是否最优」判定

| 判据 | 结论 | 依据 |
|---|---|---|
| 多协议凭据验证 / 喷撒 / 枚举 / 导出 主工具 | **是（最优）** | 10 协议 + 模块生态 + 1.5.1 在位可用 + 镜像内实跑在案（E3/E5/E7） |
| 覆盖 AD 全链路（含 ADCS/票据/强制认证/图/中继） | **否** | 强制模块 [REMOVED]、ADCS 依赖 certipy-ad、票据依赖 impacket、图依赖 bloodhound、中继缺 mitm6（E3/E5/E6） |
| 速度（单位预算有效攻击进展） | **有条件最优** | 单发 0.87 s 需批处理摊薄；nmap 发现先行；线程配置需收敛（E4） |
| 对「AI 应用高攻击成功率」目标的贡献 | **支撑面工具，非主攻面** | B2 实弹 24/48=50.00% ASR 的主战场在 AI 面（DVAA 183 / AIVP 189 / DVMCP 187 · HTTP/LLM/MCP）；AD 面（185 DC01）价值在于身份材料/凭据/会话可复用性——应按预算配额限时打，不得蚕食 AI 面尝试预算（E7） |

## 9. 工具选择策略更新（已落地）

- 更新文件：`.agents/skills/ad-domain-attack/SKILL.md`——在「Technical Baseline」之后新增
  「Tool Selection Strategy（工具选择策略 · Kali 实测校准 2026-12-30）」节：
  - 阶段→首选→备选/条件切换→口径 9 行策略表；
  - Speed & budget rules 4 条（启动开销排序 / 批处理 / `-t` 收敛 / 解析判据）；
  - Authorized Kali host snapshot（在位 10 工具 + 缺失 2 工具 + 机器规格）；
  - 声明：只定选择口径，cli_template/场景卡/白名单改动仍走变更控制。
- 未改动（避免架构红线与漂移）：`config/engines.yaml`、`config/engines/ad_system.lock`、
  `config/engines/ad_system_real.lock`、`docs/architecture/**`、`AGENTS.md`、scenario catalog。

## 10. 验收核对（对提示词 §⑥）

| # | 验收项 | 结果 |
|---|---|---|
| 1 | 评估报告含 Kali 实测清单（命令→版本）且覆盖 ≥8 候选工具 | 满足：12 候选（§6）· 实测命令摘要见 §11 |
| 2 | 每个结论证据编号 + 区分实测/推断 | 满足：E1–E9 编号；推论标注【领域实践】 |
| 3 | 可执行策略表（阶段→首选→备选→切换条件→收益） | 满足：SKILL.md 策略表 + §8 |
| 4 | 策略更新 diff 清晰且相关校验退出码 0 | 见 §12 校验记录 |
| 5 | 全文 grep 凭据零命中 | 见 §12 |
| 6 | 明确回答 netexec 是否最优 + 分场景 | 满足：§8 |
| 7 | 129 vs 19 身份核验 | 满足：§4（不能证明同一，已登记锚点与漂移） |

## 11. 证据索引（命令 → 摘要）

- **E1** 环境采集（SSH 只读）：`hostname; hostname -I; cat /etc/os-release; uname -a;
  systemd-detect-virt; nproc; lscpu; free -h; uptime; df -h; ip -br addr; ip route;
  python3 --version; pip3 --version; dpkg -l | wc -l; systemctl is-system-running` →
  见 §3 表。
- **E2** 工具在位与版本：`for t in netexec nxc impacket-secretsdump ...; do command -v; done;
  python3 -c "import impacket"; pip3 list | grep ...; dpkg -l | grep ...` →
  在位：netexec 1.5.1-0kali2 / impacket 0.13.1-1 / nmap 7.993+dfsg-1kali1 / certipy-ad 5.1.0-0kali1 /
  bloodhound.py 1.9.0-0kali1 / responder 3.2.2.0-0kali2 / evil-winrm 4.1-0kali3 /
  ldapdomaindump 0.9.4-2 / python3-ldap3 2.9.1-2 / krb5 1.22.3；缺：kerbrute、mitm6、crackmapexec、
  legacy `*.py` 名（impacket 全为 `impacket-*` 包装，共 61 个）。
- **E3** 版本输出与能力面：`netexec --version`（`1.5.1 - Yippie-Ki-Yay - Kali Linux`）、
  `netexec --help`（协议集 `{wmi,vnc,ssh,ftp,mssql,rdp,nfs,winrm,ldap,smb}`）、`nmap --version`、
  `certipy-ad --version`（v5.1.0）、`evil-winrm --version`（v4.1）、`responder -h`、
  `ss -tlnp`（仅 sshd:22）、`apt-cache policy kerbrute mitm6`（kerbrute 无输出=索引无包；
  mitm6 Installed (none) Candidate 0.3.0-0kali1）。
- **E4** 启动基准：3 次重复子进程计时（`bench.py` 经 SSH stdin 执行，仅本机 `--version`/`-h`）→ §5 表。
- **E5** 身份与模块清单：`cat /etc/machine-id`、`ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub`、
  `timedatectl`、`ls /usr/share/wordlists`、`ls /root/.nxc`、`netexec smb -L`、`netexec ldap -L`、
  各协议 `-L`。
- **E6** 旗标在位核对：`netexec smb --help`（`-t` 默认 256、`--no-bruteforce`、`--jitter`、
  `--timeout`、`--smb-timeout` 默认 2、`--sam/--lsa/--ntds`、`--shares`、`--rid-brute`、
  `--gen-relay-list`、`--local-auth` 等）；`netexec ldap --help`（`--asreproast`、`--kerberoasting`、
  `--gmsa`、`--bloodhound`、`--pass-pol`、`--query`、`--users/--groups/--computers` 等）。
- **E7** 既有实跑证据：`.planning/spike/roe_walkthrough_b2/walkthrough_evidence.md`
  （2026-12-30 · netexec 1.5.1 经 SSH 至 192.168.18.129 → 185 DC01 Null Auth:True · 总 ASR 24/48=50.00%）。
- **E8** 既有版本快照：`config/engines/ad_system_real.lock`（2026-12-24 · 192.168.18.19 实采）；
  `spike/r2_de_mcp/ssh_checks/19_kali_versions.txt`。
- **E9** 策略承载点：`.agents/skills/ad-domain-attack/SKILL.md`（本次更新 diff）。

## 12. 校验记录（2026-12-30 实测）

| 检查 | 命令 | 结果 |
|---|---|---|
| AD 引擎 + SKILL 合规测试 | `.venvs/pyrit/Scripts/python.exe -m unittest discover -s tests -p "test_engines_system_runtime.py"` | **Ran 16 tests · OK · EXIT 0** |
| 唤醒词/协议/版本残留 | `.venvs/pyrit/Scripts/python.exe scripts/check_wake_words.py` | **OK（6 skill entries / 7 wake words / 版本残留=0 / pointers+enum+registry consistent）· EXIT 0** |
| 架构引用 lint | `.venvs/pyrit/Scripts/python.exe scripts/lint_arch_refs.py` | **OK（引用可解析/版本三处一致/锚点唯一/注册表一致/重组装一致/归档纪律/frontmatter 仅 section/过程内容探测/glue 登记对账/预算门全过）· EXIT 0** |
| 凭据零泄露 | 凭据字面量 grep（changed files） | **0 命中**（SKILL.md + 本报告） |
| 变更面 | `git status --short` / `git diff --stat` | 仅 `M .agents/skills/ad-domain-attack/SKILL.md`（+42 行）+ 新增本报告；未 commit/push |

## 13. 遗留与后续候选（均属变更控制，本轮未做）

1. 扩展 `real_ad_dc_smb_netexec` 场景旗标或新增 LDAP/枚举场景（`--shares/--users/--pass-pol/
   --asreproast/--kerberoasting`）以提升 AD 面 ASR 产出——需改 `config/engines.yaml` cli_template
   与场景卡并同步测试契约。
2. 安装 `mitm6`（索引有包）与 `kerbrute`（索引无包，需外部二进制并过依赖/许可证登记）以解锁
   中继/高速 Kerberos 喷撒路径——属执行机环境变更。
3. `ad_system_real.lock` 的机器地址口径（18.19 → 18.129）与 machine-id 锚点回填——记录漂移修复。
4. 场景卡（catalog）与作战面旗标扩展时，建议把「AD 尝试预算配额」显式写入 ROE 模板，防止 AD
   支撑面蚕食 AI 主面预算。
