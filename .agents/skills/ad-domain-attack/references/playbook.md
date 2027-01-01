# 进攻战术手册 · ad-domain-attack（W4 传统面 + P② 凭据链分期 · 2027-01-01）

> Tactic 落点：TA0004-AD（影子凭据/W4 兑现）、TA0011 Command and Control（E-1 改判分期）、TA0042 Resource Development（E-2 改判分期）、TA0112 Defense Impairment（E-7 分期 · H0 边界者留登记层）、TA0040 Impact（W5 登记层 · 零破坏性实弹）
> 外部源技能：abusing-shadow-credentials-for-privesc、exploiting-kerberoasting-with-impacket、conducting-pass-the-ticket-attack、analyzing-active-directory-acl-abuse、mapping-attack-paths-with-bloodhound-ce、coercing-authentication-with-coercer-petitpotam、building-red-team-c2-infrastructure-with-havoc
> provenance：Apache-2.0 · mukul975/Anthropic-Cybersecurity-Skills（社区项目，非官方）· 吸收日期 2027-01-01 · 去防御审查：仅取进攻工作流，防御/检测/护栏/取证字段与框架映射字段全部剪除。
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

## 边界
零防御字段（防御框架赋值形态禁入）；C2/基建零绕过 `run.py`（E-1 硬约束）；凭据不入库（恢复的凭据仅存在于证据包引用语义，禁写真实凭据进仓库）；外部名仅作 provenance；任何新目标必须先进入签名 scope 的显式 targets。
