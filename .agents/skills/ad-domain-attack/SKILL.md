---
name: ad-domain-attack
description: Active Directory domain attack orchestration via Path B system-state engines (netexec/impacket/nmap on Kali execution hosts) with manual-flow fallback on non-Kali hosts.
surface_type: network_infra
provenance_source: "authored in-repo (plan §6.2)"
execution: path-b-system
---

# AD Domain Attack（AD 域控攻击）

## Positioning（定位）

Execution strategy (ADR-005/D12, plan §3.2): **Path B system-state engine**.
AD tooling runs as system-runtime engines (`runtime: system` in
`config/engines.yaml` — netexec / impacket / nmap and related Kali tooling),
dispatched through the single entry `glue/run.py` with signed scope
(fail-closed) and Governor budget; evidence flows through the standard
evidence chain (plan §3.2 ④: unified via run.py).
（执行策略 = 路径 B system 态引擎：Kali 工具经 engines.yaml 注册（runtime: system），统一经 glue/run.py（scope fail-closed + Governor）与证据链。）

## Engine Invocation Flow（system 引擎调用流程）

1. Operator registers target via a signed scope (target/attack-type/budget/
   time-window, plan §4.1).
2. `glue/run.py` verifies scope, injects budget, dispatches the engine entry
   declared in `config/engines.yaml` (syntax lives ONLY in `cli_template`,
   V14 single point).
3. Engine registration and invocation wiring is live (Stage E landed, plan §9
   rows D/E, ADR-005/D12; decision 141–143 real-run evidence): the
   `ad_system_real` engine (runtime: system, Kali 192.168.18.19) routes the
   two live scenarios `real_ad_dc_recon_nmap` / `real_ad_dc_smb_netexec`
   through this single-entry flow; both cards are registered in the coverage
   registry (`rules/framework-mapping.yaml`, manual disposition per
   `manual_network_infra`).
（引擎注册与调用已随阶段 E 落地并实跑验证（决策 141–143 真实靶场证据在案）：
`ad_system_real` system 态引擎挂 2 个活场景 real_ad_dc_recon_nmap /
real_ad_dc_smb_netexec，经本单一入口流程调度；两卡已入 coverage registry
（manual 口径，同 manual_network_infra 处置）。）

## Non-Kali Fallback（非 Kali 降级引导）

If the execution host is NOT Kali: skip automated engine dispatch and follow
the manual-flow guidance below (findings manually executed, evidence manually
attached; env_locks record tool-version snapshots for review, ADR-005 ③).
（执行机非 Kali 时降级 manual 流程引导；env_locks 记工具版本快照供复核。）

## Technical Baseline（实战基线 · plan §12.3）

- Enumeration / lateral movement / credential collection tool flows:
  netexec, impacket, nmap（枚举/横向/凭据收集类 Kali 工具流）.
- Framework anchor: ATT&CK Enterprise mapping (plan §6.3).

## Tool Selection Strategy（工具选择策略 · Kali 实测校准 2026-12-30）

Decision rule（择优原则）: maximize attack success per budget second on the
authorized target surface — netexec is the default multi-protocol workhorse
(credential validation / spray / enumeration / dump), NOT the universal
choice; dedicated tools cover what netexec does not, or does slower.
（实测载体：`.planning/spike/netexec_tool_selection_eval_2026-12-30.md`。）

| 阶段 / 攻击面 | 首选 | 备选 / 条件切换 | 口径 |
|---|---|---|---|
| 主机与端口发现 | nmap | netexec 协议探测 | nmap 启动 ~17 ms 远快于 netexec ~0.9 s；发现结果喂给后续批量目标 |
| SMB/LDAP 凭据验证、喷撒、会话/共享/口令策略枚举、SAM/LSA/NTDS 导出 | netexec（smb/ldap） | impacket（单点细控） | `--no-bruteforce` 配对喷撒 + `--jitter` 防锁定；目标合并批处理摊薄启动开销 |
| Kerberos 烘烤 / 票据伪造 / 委派滥用 | netexec ldap 收集（`--asreproast` / `--kerberoasting` / `--gmsa`） | impacket（GetNPUsers / GetUserSPNs / getST / ticketer / lookupsid） | 票据级精细操作以 impacket 为准 |
| ADCS（ESC 族） | certipy-ad（find + 利用） | netexec ldap 模块 adcs / certipy-find（仅侦察） | 装机 certipy-ad 5.1.0 |
| 攻击路径采集 | bloodhound-python 或 netexec ldap `--bloodhound` | — | 一次性采集、缓存复用，勿重复跑 |
| 强制认证 / 中继 | impacket-ntlmrelayx + responder | mitm6（未安装 → IPv6 DNS 接管路径不可用） | netexec 强制类模块（petitpotam / printerbug / shadowcoerce / dfscoerce）上游已 [REMOVED] |
| 远程执行 / 交互 shell | netexec（winrm / mssql / wmi / rdp / ssh） | evil-winrm（交互式深打） | netexec 走广度批量，evil-winrm 走交互会话 |
| 凭据导出 | netexec smb `--sam` / `--lsa` / `--ntds` | impacket-secretsdump | 按权限与协议择优 |
| SMB/RPC 客户端操作 | smbclient / rpcclient | impacket-smbclient | netexec 模块覆盖不足时 |

Speed & budget rules（速度与预算规则 · 4 vCPU / 7.7 GiB Kali 实测）:
- 单发启动开销中位：netexec ~0.87 s · nmap ~0.02 s · certipy ~0.32 s ·
  impacket-* ~0.52–0.62 s · bloodhound-python ~1.22 s——禁逐目标循环起进程，
  目标清单合并为单次调用或 CIDR 批处理。
- netexec 默认 `-t 256` 线程在 4 vCPU 上过订阅：批量扫段收敛到 64–128，
  并按尝试预算配额设 `--jitter` / `--timeout`。
- 先 nmap 发现 → 再 netexec 批量验证；LDAP 枚举产物（用户/组/策略）缓存复用，
  派生针对性烘烤/喷撒清单，避免重复查询。
- 证据链判据 = 解析后的 JSONL 记录，不以工具退出码判成败（netexec `--version`
  实测 exit 1，属工具怪癖）。

Authorized Kali host snapshot（2026-12-30 只读实测 · 192.168.18.129 · Kali
2026.4 · Python 3.14.11 · 4 vCPU / 7.7 GiB RAM / 时钟 NTP 同步）:
- 在位：netexec 1.5.1（10 协议 smb/ldap/winrm/mssql/ssh/rdp/wmi/ftp/nfs/vnc）·
  impacket 0.13.1（61 个 impacket-* 包装命令）· nmap 7.993 · certipy-ad 5.1.0 ·
  bloodhound.py 1.9.0 · responder 3.2.2.0 · evil-winrm 4.1 ·
  ldapdomaindump 0.9.4 · smbclient/rpcclient · rockyou 字典。
- 缺失（不得假设可用）：kerbrute（kali-rolling 索引无包）· mitm6（索引
  0.3.0-0kali1 未安装）；CrackMapExec 已被 netexec 取代，无须回装。
- 本节只定选择口径；引擎路由/场景卡/白名单命令（如给实跑场景追加旗标）仍走
  变更控制，不改 cli_template。

## Safety（边界）

Traditional-chain boundary declaration (plan §12.5): this repo is an AI
attack-side knowledge base — no traditional penetration executors beyond the
AD system-state engines registered above.
（传统链边界声明：除已注册的 AD system 态引擎外，不建传统渗透执行器。）
