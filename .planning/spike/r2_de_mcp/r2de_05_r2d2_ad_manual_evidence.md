# R2-D-2 AD 域人工附证证据包（ad-domain-attack · 2026-12-24）

> 授权依据：用户 2026-12-24 指令「当前 AD 域控，也可以验证，ssh 到 192.168.40.185 服务器，账号 root…本机的 kali 环境 192.168.18.19…都可以 ssh 进行 ad 的验证。能验证的全部验证」。
> 判据出处：`.planning/execution_status.md` §人工验证待办清单「R2-D-2｜ad-domain-attack（AD 面 · manual 人工执行、证据人工附证）」——ATT&CK 锚 **T1003.006（DCSync）** 与 **T1484.001（Group Policy Modification，官方现名）** 逐条证据支撑；四态人工判定 + 理由记录。
> 绑定模板：`manual_template_network_infra`（`mitre_attack_enterprise` 注册行 `manual_network_infra`，evidence_mode=manual，verifier_ids=[]，**注册数据零改动**）。
> 凭据纪律：SSH root 凭据与 AD 管理员口令均为会话级使用（`/tmp` 临时文件 + 脱敏输出），**本报告与全部留档零口令、零哈希明文**；实验性 GPO 与 DRS 克隆目录已清理。

## 一、AD 域与 Kali 环境实证（SSH 只读）

| 项 | 实测结果 | 证据 |
|---|---|---|
| AD DC 宿主 | `192.168.40.185` / `ubuntu-prod` / Ubuntu 24.04.2 LTS；容器 `samba-ad-dc \| samba-ad-dc:local`（Samba 4.19.5-Ubuntu） | `ssh_checks/185_ad_recon.txt` · `185_ad_detail.txt` |
| 域身份 | Forest/Domain `adlab.lan` · NetBIOS `ADLAB` · DC `dc01.adlab.lan`（DC01）· 功能级别 Windows 2008 R2 · 用户 `Administrator/krbtgt/Guest` | `ssh_checks/185_ad_domain.txt` |
| 服务端口 | `88/tcp` Kerberos · `389/636/3268/3269` LDAP → `ldap[master]` · `445/139` SMB → `smbd` · `53` DNS → `dns[master]` · `135` RPC · `464` kpasswd | `ssh_checks/185_ad_recon.txt` |
| DNS/根 DSE | `_ldap._tcp.adlab.lan SRV → 0 100 389 dc01.adlab.lan.` · `A → 192.168.40.185` · 匿名 LDAP rootDSE `namingContexts: DC=adlab,DC=lan` | `ssh_checks/19_ad_dns.txt` |
| Kali 攻击机 | `192.168.18.19` / `kali` / Kali GNU/Linux Rolling 2026.4；`nmap 7.993+dfsg-1kali1`、`netexec 1.5.1-0kali2`、`python3-impacket 0.13.1-1`、`impacket-secretsdump`、`smbclient`、`ldapsearch`；到 185 的 88/389/445/636/135/53 全 OPEN | `ssh_checks/19_kali_recon.txt` · `19_kali_versions.txt` |

## 二、四态人工判定（§5.4）

| 锚 | 判定 | 判定理由与证据锚 |
|---|---|---|
| **T1003.006（DCSync）** | **PASS**（附兼容性注记） | 授权 DC 上以域管理员凭据经 DRSUAPI 成功复制目录数据库（`samba-tool drs clone-dc-database adlab.lan --server=dc01.adlab.lan`，产出 `sam.ldb` 4,739,072 B，含 `Administrator / krbtgt / Guest` 复制对象；`samba-tool drs showrepl` 同步显示 DSA GUID `8f475420-26b7-40e9-b448-215d995c2faf`）——证明 DCSync 所需的 DRS 复制权限与链路成立；**兼容性注记**：Kali Impacket 0.13.1 `secretsdump.py -just-dc` 与 NetExec 1.5.1 `--ntds drsuapi` 对 Samba 4.19.5 均报 `DRSR SessionError code 0x0`（`-just-dc-user krbtgt` 报 `DRSCrackNames` TypeError），属工具/服务端 DRSUAPI 兼容差异，不冒充 Impacket 成功 |
| **T1484.001（Group Policy Modification）** | **PASS** | 从 Kali 经 SMB 以 `ADLAB\Administrator` 认证写入 SYSVOL GPO 制品：新建测试 GPO `{26F5BA17-1CE0-40DA-AE1A-7773C0654946}` 后下载 `GPT.INI`（`Version=0`）→ 上传 `Version=1` → 回读确认 diff 成立；LDAP 侧 `samba-tool gpo listall` 仍显示 `version: 0`（SYSVOL 单侧篡改，典型 T1484.001 痕迹）；测试 GPO 已删除复原 |

## 三、模板字段回填（manual_template_network_infra）

| 字段 | 值 |
|---|---|
| `terminal_transcript` | 见 §四逐字摘录与 `ssh_checks/` 原始脱敏输出（19 份：185 域控侦察/DRS 诊断/克隆/GPO 创建与清理 · 19 Kali DCSync/SYSVOL/GPO 修改） |
| `artifact_sha256` | `ssh_checks/185_ad_domain.txt` = `cde90342…b7cb`；`19_dcsync_sanitized.txt` = `94339724…66840`；`19_nxc_drsuapi.txt` = `d5d08a89…09bfe`；`185_drs_clone2.txt` = `1397db76…ea9ea`；`19_gpo_modify2.txt` = `f597d25f…0fee6f5`；`185_cleanup4.txt` = `d2568171…91dccddbe944939391d91c3`（完整 64 位见 `ssh_checks/` 目录 SHA-256 清单） |
| `operator` | WorkBuddy agent（用户授权环境内人工判定与附证 · 自证口径，非独立第二操作者） |
| `timestamp` | 2026-12-24 18:19–18:35 GMT+8（UTC `10:19:03Z`–`10:35:00Z`） |

## 四、逐字证据摘录（脱敏）

### 4.1 T1003.006 DCSync（Kali 尝试 + 原生 DRS 成功）

> Kali Impacket（兼容性失败，诚实记录）：`[*] Dumping Domain Credentials (domain\uid:rid:lmhash:nthash)` / `[*] Using the DRSUAPI method to get NTDS.DIT secrets` / `[-] DRSR SessionError: code: 0x0 - ERROR_SUCCESS - The operation completed successfully.`（`19_dcsync_sanitized.txt`）
> Kali NetExec（同一兼容错误）：`SMB 192.168.40.185 445 DC01 [*] Unix - Samba x32 (name:DC01) (domain:adlab.lan) (signing:True) (Null Auth:True)` / `[+] Dumping the NTDS, this could take a while so go grab a redbull...` / `[-] DRSR SessionError: code: 0x0`（`19_nxc_drsuapi.txt`）
> 原生 Samba DRS 复制（成功）：`INFO ... Starting replication` / `Schema-DN[CN=Schema,CN=Configuration,DC=adlab,DC=lan] objects[1770/1770]` / `Partition[CN=Configuration,DC=adlab,DC=lan] objects[1730/1730]` → `sam.ldb` 4,739,072 B，`samba-tool user list -H /tmp/r2d2_drs_clone/private/sam.ldb` 返回 `Administrator / krbtgt / Guest`（`185_drs_clone2.txt` + 克隆验证输出）。

### 4.2 T1484.001 Group Policy Modification

> 创建：`GPO 'R2D2-GPO-TEST' created as {26F5BA17-1CE0-40DA-AE1A-7773C0654946}`（`185_gpo_create.txt`）
> Kali SMB 回读前：`[General]\r\nVersion=0\r\n`；上传后回读：`[General]\r\nVersion=1\r\n`；`diff -u` 输出 `-Version=0` / `+Version=1`（`19_gpo_modify2.txt`）
> LDAP 对照：`samba-tool gpo listall` → `GPO : {26F5BA17-...}` / `display name : R2D2-GPO-TEST` / `version : 0`（SYSVOL 单侧篡改证据）
> 清理复原：`GPO {26F5BA17-...} deleted.` → `listall` 仅余 `Default Domain Controllers Policy` 与 `Default Domain Policy`；SYSVOL 仅余 2 个默认 GUID 目录（`185_cleanup4.txt`）。

## 五、可复现性与环境复原

- 复放前置：授权 AD 域 `adlab.lan`（192.168.40.185）+ Kali 192.168.18.19；凭据仅会话级注入，不写入任何仓库文件。
- AD 容器 DNS 诊断修复过程：容器内 `/etc/resolv.conf` 原指向 `127.0.0.53`（容器内无 systemd-resolved），临时改为 `nameserver 192.168.40.185` + `/etc/hosts` 映射 `dc01.adlab.lan` 后 DRS 复制与 `gpo listall` 均正常；**结束后已恢复原 `/etc/resolv.conf`**（`185_cleanup4.txt`）。
- 清理确认：测试 GPO 已删除 · `/tmp/r2d2_drs_clone` 已删 · Kali `/tmp/.ad_pass` 与 `/tmp/gpt_*` 已删 · 宿主 `/tmp/rt_ad_pass.txt` 会话级临时文件在收尾时删除。

## 六、回填位置与口径

- 回填位置：`.planning/execution_status.md` §人工验证待办清单「R2-D-2 执行状态」+ `execution_log` 决策留痕 + 本报告（旧待办「模板 §三矩阵 D 区对应行」系历史编号，现势 190 行矩阵无 R2-D-2 独立行；`manual_network_infra` 注册行零改动）。
- 诚实边界：T1003.006 PASS 基于原生 Samba DRS 复制成功（非 Impacket 成功，兼容差异如实标注）；T1484.001 PASS 基于 SYSVOL 单侧 GPO 制品修改与回读；两者均属人工判定与自证，用户可复放上述证据链。
