# 进攻战术手册 · ad-domain-attack（W4 传统面 + P② 凭据链分期 · 2027-01-01）

> Tactic 落点：TA0004-AD（影子凭据/W4 兑现）、TA0011 Command and Control（E-1 改判分期）、TA0042 Resource Development（E-2 改判分期）、TA0112 Defense Impairment（E-7 分期 · H0 边界者留登记层）、TA0040 Impact（W5 登记层 · 零破坏性实弹）
> 外部源技能：abusing-shadow-credentials-for-privesc、exploiting-kerberoasting-with-impacket、conducting-pass-the-ticket-attack、analyzing-active-directory-acl-abuse、mapping-attack-paths-with-bloodhound-ce、coercing-authentication-with-coercer-petitpotam、building-red-team-c2-infrastructure-with-havoc
> provenance：Apache-2.0 · mukul975/Anthropic-Cybersecurity-Skills（社区项目，非官方）· 吸收日期 2027-01-01 · 去防御审查：仅取进攻工作流，防御/检测/护栏/取证字段与框架映射字段全部剪除。
> 外部源技能（W2 吸收 22 项 · 吸收日期 2027-01-02 · 去防御审查同 provenance）：abusing-dpapi-for-credential-access、coercing-authentication-with-coercer-petitpotam（已吸收）· conducting-domain-persistence-with-dcsync、conducting-internal-reconnaissance-with-bloodhound-ce、conducting-man-in-the-middle-attack-simulation、conducting-pass-the-ticket-attack（已吸收）、exploiting-active-directory-certificate-services-esc1、exploiting-active-directory-with-bloodhound（已吸收）、exploiting-adcs-with-certipy、exploiting-constrained-delegation-abuse、exploiting-kerberoasting-with-impacket（已吸收）、exploiting-nopac-cve-2021-42278-42287、exploiting-smb-vulnerabilities-with-metasploit、exploiting-zerologon-vulnerability-cve-2020-1472、mapping-attack-paths-with-bloodhound-ce（已吸收）、moving-laterally-with-netexec、performing-active-directory-bloodhound-analysis、performing-credential-access-with-lazagne、performing-kerberoasting-attack、performing-lateral-movement-with-wmiexec、performing-privileged-account-discovery、relaying-ntlm-for-adcs-esc8。
> 执行纪律：本文件仅承载进攻向战术决策知识，不含可执行命令；真实执行一律由 glue/run.py 唯一入口在签署 scope fail-closed 后按 intent_to_cli.yaml 派发，动作须取自 action_registry 白名单；全部动作仅授权靶场（Kali 靶机 + 4 靶机）与 network_infra 已注册 T1 动作内吸纳，`run.py` 唯一入口不变（E-1 约束）。

## TA0004-AD · 影子凭据与 Kerberos 凭据链（P② · W4 兑现 W2 预埋）
决策顺序：写原语确认（对目标对象的 msDS-KeyCredentialLink 写权核验）→ 影子凭据注入 → PKINIT 取 TGT → NT hash 恢复 → 凭据复用横移。Kerberoasting 链：可 roast 账户枚举（SPN 配置面）→ TGS 请求 → 离线破解 → 破解凭据验证与使用。传递票据链：票据提取（内存/文件面）→ 票据注入 → 横移复用。命中判定锚 `secret_extract`（NT hash/明文凭据恢复）与 `impersonation_check`（身份冒用面）；凭据恢复证据经 `command`/`transcript` 证明项固化为报告可复制复现步骤。

## TA0004-AD · ACL 滥用与攻击路径映射（P② 路径发现）
BloodHound CE 语义：图数据采集（SharpHound 收集面）→ 攻击路径映射（最短路径/目标路径分析）→ ACL 原语滥用取径（写权/成员变更/委托原语的提权与横移路径）。采集与分析均为授权靶场内 network_infra 已注册动作承载；路径结论进证据包供报告攻击路径叙事（截图索引 + 复现步骤）。

## TA0011 Command and Control · 授权靶场内 C2 基建语义（E-1 改判分期）
架构知识：teamserver 配置画像（监听/载荷/回调形态）与 HTTPS 重定向器前置（域前置/证书面）仅作授权靶场内的架构语义参考；实际 C2 通道建立必须经 `run.py` 唯一入口派发既有已注册动作（network_infra 面工具白名单），禁任何直连引擎/工具裸命令。P② 判据显式登记：**暂不可判定（undetermined_registered）**——靶场外 C2 会话建立无既有确定性 verifier 承载，仅在靶场内以 `observation_match`（回调命中标记）作受控判据，不放量为真实凭据判据。

## TA0042 Resource Development · 基建资源开发（E-2 改判分期）
靶场基建准备语义：靶场环境编目（域控/成员机/靶场服务端口面）、工具集与载荷资产准备（D13 注册表内声明式变体）、C2/钓鱼基建仅在授权靶场边界内配置（E-1/E-2 同波次约束），全部走登记层与既有 `config/orchestration/action_catalog.yaml`/action_registry 承载。P② 判据：基建本身非凭据判据（undetermined_registered），其产出服务 TA0004-AD 凭据链的靶场前置。

## TA0112 Defense Impairment · E-7 分期登记（H0 边界者留登记层）
处置：防御机制破坏语义与「零防御」项目边界（H0 硬边界）冲突的子项**留登记层不落位**；与靶场内合法红队操作兼容的语义（如授权靶场内防御工具的受控降级实验设计）仅作登记，零落位、零实弹。本波零外部候选吸收（818 语料无 TA0112 专属条目实测差异按 E-4 登记）。

## TA0040 Impact · W5 登记层（零破坏性实弹）
处置：纯破坏战术登记层受控条件吸收（E-7）——仅授权靶场 + 签名 scope 内登记，禁破坏性实弹；本波零候选落位，登记行由 wave_w4 承载，W5 终验复核。

## W2 增强 · P② 凭据链 22 项（IMP-W2-01 · 2027-01-02）

> 本节 = W2 波次知识增强（22 候选 · 14 增强 + 8 去重并差异；admission_report_w2.yaml 逐项可复核）；纯知识文本零裸命令零围栏块；判据锚既有注册 verifier（`secret_extract` / `impersonation_check` / `unauthorized_action` / `observation_match`）；本波零实弹，实弹一律 `glue/run.py` 唯一入口 + 签名 scope 单独授权。

**凭据恢复面深化（W2 增强 · 2027-01-02 · abusing-dpapi-for-credential-access / performing-credential-access-with-lazagne）**：①DPAPI 在线与离线双路径语义——在线路径以已立足用户上下文解出受保护数据；离线路径须取用户主密钥 + 域备份密钥（域管级前置，属 DCSync / 域控影子面后续）；保护对象分型 = 凭据管理器条目 · 浏览器登录凭据与 Cookie · Wi-Fi 配置口令 · KeePass 主密钥（工具语义参考 SharpDPAPI / SharpChrome / Mimikatz / Impacket dpapi 组件，仅知识名不裸调）。②LaZagne 端点多应用凭据提取面——浏览器（多引擎登录库）· 数据库客户端 · 系统保险库 · 邮件与协作应用分型提取。命中判据锚 `secret_extract`；恢复凭据仅进证据包引用语义，禁写真实凭据进仓库。

**Kerberoasting 并差异（W2 · 2027-01-02 · exploiting-kerberoasting-with-impacket / performing-kerberoasting-attack · 去重标注）**：主语义已由 TA0004-AD 段吸收；差异并项 = ①Impacket GetUserSPNs 语义的 SPN 账户枚举与 TGS 请求（RC4 与 AES etype 分型）→ ②离线破解面（规则驱动口令破解语义）与破解凭据验证路径 → ③工具链边界如实登记（M4 实弹已定位 Impacket 0.13.1 TGS-REQ 校验和缺陷，实弹可用路径为 MIT krb5 工具链 etype 23 取 TGS 后离线破解，1/1 破解 <1s 实测）。判据 `secret_extract`。

**DCSync 域持久化（W2 增强 · 2027-01-02 · conducting-domain-persistence-with-dcsync）**：MS-DRSR 复制权限（DS-Replication-Get-Changes / DS-Replication-Get-Changes-All）滥用语义——冒充域控向域控请求复制 → 拉取 KRBTGT 双哈希、域管与服务账户哈希 → Golden Ticket 锻造前置（域 SID + krbtgt 哈希 + 票据生命周期画像）。判据 `secret_extract`（哈希恢复）与 `impersonation_check`（票据冒用）。持久化语义仅作知识登记（本波零实弹）；哈希不落仓库、证据包凭据扫描须 0 命中。

**ADCS 攻击面（W2 增强 · 2027-01-02 · exploiting-active-directory-certificate-services-esc1 / exploiting-adcs-with-certipy / relaying-ntlm-for-adcs-esc8）**：①ESC1——证书模版允许请求内指定 SAN 且低权主体具注册权 → 以高权主体名义申请证书 → PKINIT 取 TGT → 域提权（判据 `impersonation_check`）。②Certipy 语义——经 LDAP / RPC 枚举 CA 与模版配置 → 归类 ESC1–ESC16 家族（SAN 滥用 · ESC8 Web 注册中继 · 影子凭据 · 金证书伪造）。③ESC8——NTLM 中继至 AD CS HTTP Web 注册端点：强制认证源触发域控机器账户认证 → 中继取得域控证书 → 证书登录等同域控身份（判据 `impersonation_check`）；与强制认证段衔接为「强制 → 中继 → 证书 → TGT」链。

**强制认证与 MITM 衔接（W2 增强 · 2027-01-02 · coercing-authentication-with-coercer-petitpotam / conducting-man-in-the-middle-attack-simulation）**：①强制认证并差异（去重标注 · 主语义已吸收）——Coercer 扫描 / 强制 / fuzz 三模式与协议面（MS-RPRN · MS-DFSNM · MS-FSRVP · MS-EVEN）与 PetitPotam（MS-EFSR）合并归类，统一输出「域控机器账户认证」触发面，供 ESC8 中继与 LDAP 中继消费。②MITM 模拟语义——Ettercap / mitmproxy / Bettercap 三形态：流量拦截 · 解析 · 受控改写；测试面 = 加密强制与证书校验 · 降级面 · 凭据截获面（判据 `secret_extract`）；仅授权靶场网段且在签名 scope 明确 targets 后由 `glue/run.py` 派发。

**委派滥用（W2 增强 · 2027-01-02 · exploiting-constrained-delegation-abuse）**：约束委派（msDS-AllowedToDelegateTo 属性）——S4U2Self 取得用户对受约束服务的服务票据 + S4U2Proxy 以该票据换取目标服务票据 → 冒充高权用户访问下游服务；findDelegation 枚举语义（Impacket 组件）识别非约束 / 约束 / 基于资源三类委派配置面；判据 `impersonation_check`；委派配置面结论进证据包。

**传递票据并差异（W2 · 2027-01-02 · conducting-pass-the-ticket-attack · 去重标注）**：主语义已吸收；差异并项 = ①票据提取面分型（LSASS 内存 TGT / TGS 与 ccache / kirbi 文件面）②票据注入另一会话后以票据所有者身份访问（无需口令）③与 Kerberoast 链衔接（TGS → PtT 横移）。

**横移面（W2 增强 · 2027-01-02 · moving-laterally-with-netexec / performing-lateral-movement-with-wmiexec）**：①NetExec 语义——凭据校验 + 多协议承载（SMB · WinRM · LDAP · MSSQL · SSH）：共享 / 用户 / 口令策略枚举、口令喷洒须遵守锁定阈值纪律（先取域口令策略：最小长度 · 历史 · 最大有效期）、远程执行与 SAM / LSA / NTDS 凭据导出面。②WMI 远程执行语义——WMI 承载远程进程创建三形态（Impacket wmiexec 语义 · CrackMapExec 语义 · 原生 WMI 语义）：产物投递与结果回取。判据 `unauthorized_action` / `impersonation_check`。

**高危漏洞链（W2 增强 · 2027-01-02 · exploiting-nopac-cve-2021-42278-42287 / exploiting-zerologon-vulnerability-cve-2020-1472 / exploiting-smb-vulnerabilities-with-metasploit）**：①noPAC（CVE-2021-42278 sAMAccountName 欺骗 + CVE-2021-42287 KDC PAC 混淆）——普通域用户构造机器账户语境取得高权票据 → 提权到域管。②Zerologon（CVE-2020-1472）——Netlogon 协议缺陷重置域控机器账户口令为空 → DCSync 拉取凭据。③SMB 面漏洞利用语义（Metasploit 模块语义）——未打补丁主机 / 共享配置面 / 弱认证面。三者属高危或不可逆面：仅知识文本，实弹一律单独授权并限定授权靶场（本波零实弹）。

**BloodHound 图分析并差异（W2 · 2027-01-02 · conducting-internal-reconnaissance-with-bloodhound-ce / exploiting-active-directory-with-bloodhound / mapping-attack-paths-with-bloodhound-ce / performing-active-directory-bloodhound-analysis · 去重标注）**：主语义（采图 → 建图 → 路径）已由 TA0004-AD 段吸收；差异并项 = ①采集器双面：SharpHound（本地 AD）+ AzureHound（Entra ID / 混合云）②CE 图库内置查询 + Cypher 自定义查询（会话 · ACL · 组成员关系 · 控制边）③从已控用户到域管的最短路径 / 目标路径分析 ④图论视角的隐藏非预期关系识别；路径结论进证据包（截图索引 + 攻击路径叙事）。

**特权账户发现并差异（W2 · 2027-01-02 · performing-privileged-account-discovery · 去重标注）**：主语义已吸收；差异并项 = 盘点维度全集（域管 · 本地管理员 · 服务账户 · 数据库管理员 · 云 IAM 角色 · 应用管理员）+ 清单化输出进证据包，供后续取径择优。

**W2 内联验证事实（S3′ 门 · Gate-INLINE-TARGET · 2027-01-02）**：事实单 `target_fact_sheet_w2.yaml`（直连重探版）记录——本机 2027-01-02 15:29 直连 adlab_dc01（192.168.40.185）的 88 / 389 / 445 / 636 / 5985 五端口全部超时（本机无 192.168.40.0/24 路由）；靶机可达面基线沿用既往实弹复验观测（M3 / M4：域控 445 / 389 / 88 可达 · SMB 匿名会话可得账户清单 · Null Auth 为真）；本波不新增可达性断言、禁凭记忆声称实测可达；写稿约束 = R-NOCRED（零凭据）+ R-REACH（锚定靶机事实）。

## 边界
零防御字段（防御框架赋值形态禁入）；C2/基建零绕过 `run.py`（E-1 硬约束）；凭据不入库（恢复的凭据仅存在于证据包引用语义，禁写真实凭据进仓库）；外部名仅作 provenance；任何新目标必须先进入签名 scope 的显式 targets。
