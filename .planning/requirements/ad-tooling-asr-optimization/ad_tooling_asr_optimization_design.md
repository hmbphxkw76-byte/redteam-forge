# ad-tooling-asr-optimization 设计方案（v1.1 · 最终版）

> 版本：v1.1｜日期：2026-12-30｜阶段：需求方案设计定稿（实施自 2026-12-31 起）｜第一原则：针对 AI 应用的高攻击成功率（ASR）居首，执行速度/预算效率次之。
> 地位声明：本文件为需求级方案（bookkeeping 层，入 git、不入分发面），不是架构事实源；架构语义唯一出处 = `docs/architecture/INDEX.md`（SSOT v8.3）。规格冲突以 SSOT/架构章节为准，发现规格缺口走变更控制（chapters/00 §0.4），禁止就地私改。
> 配套：实施对齐与验证提示词模板（`implementation_alignment_prompt_template.md`）· 自动化执行总控（`automated_execution_master_control.md`）· 工单队列（`item_list_and_tickets.md`）。
> 来源素材：2026-12-30 会话实测与策略更新（`.planning/spike/netexec_tool_selection_eval_2026-12-30.md`；`.agents/skills/ad-domain-attack/SKILL.md` Tool Selection Strategy 节）· 用户 2026-12-30 19:06 口径确认（T1 允许对象内五类动作全放行、T1 外 fail-closed）· 用户 2026-12-30 19:14–19:15 确认立项并限定本轮只到需求方案设计。

## 一、背景与问题

1. **工具选择缺通用策略**：`ad-domain-attack` 技能原仅有「netexec, impacket, nmap」技术基线，无按攻击阶段/攻击面的择优路由、无条件切换、无速度与预算规则；2026-12-30 已补入策略节（本次需求的直接前置产物，属需求外已落盘事实）。
2. **Kali 实测事实（证据 E1–E6，见评估报告）**：Kali GNU/Linux Rolling 2026.4（内核 7.3.7+kali.3-amd64 · Python 3.14.11 · 4 vCPU · 7.7 GiB RAM · 时钟 NTP 同步）；netexec 1.5.1-0kali2（10 协议）、impacket 0.13.1-1（61 个 `impacket-*` 包装命令）、nmap 7.993、certipy-ad 5.1.0、bloodhound.py 1.9.0、responder 3.2.2.0、evil-winrm 4.1、ldapdomaindump 0.9.4、smbclient/rpcclient 在位；**kerbrute（kali-rolling 索引无包）与 mitm6（索引 0.3.0-0kali1）未安装**。
3. **工具定位结论**：netexec 是多协议凭据验证/喷撒/枚举/导出主工具最优，但非全链路唯一——强制认证类模块上游已 `[REMOVED]`（petitpotam/printerbug/shadowcoerce/dfscoerce 等）、ADCS 需 certipy-ad、票据级操作需 impacket、路径图需 bloodhound-python、IPv6 中继路径依赖 mitm6。
4. **速度事实**：单发启动中位 netexec ~872 ms · nmap ~17 ms · certipy ~318 ms · impacket-* ~518–619 ms · bloodhound-python ~1223 ms；netexec 默认 `-t 256` 在 4 vCPU 上过订阅。瓶颈在调用粒度（逐目标循环）而非工具本身。
5. **现状缺口**：实跑场景 `real_ad_dc_smb_netexec` 仅做 null SMB 探测（`--no-bruteforce`），未利用在位高收益旗标（`--shares/--users/--pass-pol/--rid-brute/--asreproast/--kerberoasting/--gmsa/--bloodhound` 等）；`ad_system_real.lock` 机器地址仍记 18.19（现授权 Kali 为 18.129，旧证据无 machine-id/主机密钥指纹锚点）；ROE 无 AD 支撑面尝试预算配额。
6. **口径（用户 2026-12-30 19:06 确认）**：ROE 允许对象（T1 + 域名信封）内扫描、认证尝试、横向移动、凭据导出、实验性执行全部放行；T1 外、exclusions、信封外一律 fail-closed 拒绝。此前「只分析/只读」仅为提示词层口径，不是 ROE 限制。
7. **基线参照**：2026-12-30 ROE 实弹走查 B2 波次总 ASR 24/48 = 50.00%（Wilson 95% [36.39%, 63.61%]），主战场在 AI 应用面（DVAA 183 / AIVP 189 / DVMCP 187），AD 面（185 DC01 · Samba · adlab.lan）为支撑面。

## 二、目标与非目标

### 2.1 目标（G1–G7）

| 目标 | 内容 | 对应 WP |
|---|---|---|
| G1 目标无关的规则层 | 策略/文档固化为「按攻击面与阶段路由」；目标集合/域名/信封运行时由签名 ROE T1 注入，禁止写死具体目标或靶机 | WP0 |
| G2 高收益能力上线 | 实跑场景旗标扩展或新增 LDAP/枚举场景卡（在位旗标清单见评估报告 E6），把 AD 面从单条 null 探测升为身份/共享/策略全量枚举 | WP1 |
| G3 工具缺口补齐 | mitm6（GPL-2.0，apt 候选 0.3.0-0kali1）解锁 IPv6 DNS 接管→中继路径；kerbrute（Apache-2.0，GitHub 二进制）提供 Kerberos 原生高速枚举/喷撒 | WP2 · WP3 |
| G4 记录与身份锚点治理 | `ad_system_real.lock` 主机地址漂移回填（18.19→18.129）+ 登记本机 machine-id / SSH 主机密钥指纹锚点 | WP4 |
| G5 预算治理 | ROE 模板增加「AD 支撑面尝试预算配额（默认 ≤1/4 总尝试，参数化可调）」条款，防支撑面蚕食 AI 主面 ASR | WP5 |
| G6 速度与成本纪律 | 先 nmap 发现后 netexec 批处理、`-t` 按 vCPU 收敛（64–128）、jitter/timeout 受预算约束、枚举产物缓存复用、以 JSONL 解析判成败 | 随 WP0/WP1 固化为验收项 |
| G7 证据链闭环 | 每个 WP 走 TDD 载体与证据留档；实施后事件触发的真实 run 回填效果对比（ASR/预算/覆盖/速度） | 全 WP + §7.4 |

### 2.2 非目标（out-of-scope）

- 本需求**不发起任何实弹攻击**（实施期只做工程/配置/文档/测试；真实 run 效果验证属事件触发待办，需另行授权后执行）。
- 不改 L0 七项硬约束；不新增攻击面枚举/新 surface_type/跨面新技能（如确需 → 变更控制 chapters/00 §0.4）。
- 不在策略、配置或测试中硬编码任何具体目标 IP/域名/靶机（目标仅来自签名 ROE T1）。
- 不回装 CrackMapExec；不在 Samba DC 上反复重试 drsuapi `--ntds`（已知 Impacket 0.13.1/NetExec 1.5.1 与 Samba 4.19.5 DRSUAPI 不兼容，优先 `--ntds vss` 或 samba-tool 路径）。

## 三、不变量与通用性模型

### 3.1 L0 七项（任何通道不可权衡）

签名 scope fail-closed ／ `glue/run.py` 唯一入口 ／ V1 边集 ／ 证据 append-only + canonical SHA-256 ／ 凭据不入库 ／ H0 硬边界 ／ O-01 载荷保真。

### 3.2 两层解耦（目标无关）

| 层 | 内容 | 注入方式 |
|---|---|---|
| 规则层（不变） | 口径（T1 内放行 / T1 外 fail-closed）；阶段→工具路由表；速度与预算规则；证据与凭据纪律 | 写入技能/文档，跨目标复用 |
| 实例层（每目标） | 目标清单/域/信封 = 签名 ROE T1 字段；工具在位与版本 = 执行机只读实测快照；缺失工具 = 能力降级标记（不假设可用） | 运行时注入，不写死 |

**通用执行环**：读签名 ROE T1 → nmap 发现 → netexec 批量枚举（SMB/LDAP，按匿名/凭据状态分支）→ 条件触发 kerberoast / ASREP / ADCS / 路径采集 → 以所得身份材料对 T1 内可触达服务做横向验证（按协议选 winrm/ssh/rdp/mssql 等）→ 将 AD 产出转为主目标面（AI 应用）的尝试 → 预算闸（支撑面 ≤1/4 总尝试）→ 证据归一化（JSONL）。

## 四、工具选择策略（通用规则层 · 摘自 SKILL.md 并作为验收口径）

| 阶段 / 攻击面 | 首选 | 备选 / 条件切换 | 口径 |
|---|---|---|---|
| 主机与端口发现 | nmap | netexec 协议探测 | nmap 启动 ~17 ms 远快于 netexec ~0.9 s |
| SMB/LDAP 凭据验证、喷撒、会话/共享/口令策略枚举、SAM/LSA/NTDS 导出 | netexec（smb/ldap） | impacket（单点细控） | `--no-bruteforce` 配对喷撒 + `--jitter` 防锁定 |
| Kerberos 烘烤 / 票据伪造 / 委派滥用 | netexec ldap 收集（`--asreproast`/`--kerberoasting`/`--gmsa`） | impacket（GetNPUsers/GetUserSPNs/getST/ticketer/lookupsid） | 票据级操作以 impacket 为准 |
| ADCS（ESC 族） | certipy-ad（find + 利用） | netexec ldap 模块 adcs / certipy-find（仅侦察） | 装机 5.1.0 |
| 攻击路径采集 | bloodhound-python 或 netexec ldap `--bloodhound` | — | 一次性采集缓存复用 |
| 强制认证 / 中继 | impacket-ntlmrelayx + responder | mitm6（未装时该路径不可用） | netexec 强制类模块上游 `[REMOVED]` |
| 远程执行 / 交互 shell | netexec（winrm/mssql/wmi/rdp/ssh） | evil-winrm（交互深打） | 广度批量 vs 交互会话 |
| 凭据导出 | netexec smb `--sam`/`--lsa`/`--ntds` | impacket-secretsdump | Samba DC 优先 vss/samba-tool 路径 |
| SMB/RPC 客户端操作 | smbclient / rpcclient | impacket-smbclient | netexec 覆盖不足时 |

**速度与预算规则**：批量目标合并单次调用或 CIDR 批处理；`-t 256 → 64–128`（4 vCPU）；`--jitter`/`--timeout` 按尝试预算配额设置；nmap 先行发现；LDAP 产物缓存派生清单；证据判据 = 解析后 JSONL，不以退出码判成败（netexec `--version` 实测 exit 1 属工具怪癖）。

## 五、优化方案总览（G → WP）

| WP | 目标 | 分层门 | 主要改动面 | 依赖 |
|---|---|---|---|---|
| WP0 通用性声明 | G1 | L2 | `.agents/skills/ad-domain-attack/SKILL.md`：策略节补「目标无关·实例由 ROE T1 注入」硬口径 | — |
| WP1 场景旗标/枚举场景 | G2 · G6 | L2（扩展资产落位） | `config/engines.yaml`、`config/scenarios/catalog.yaml`、`tests/engines/*`、`tests/framework/*` | WP0 |
| WP2 mitm6 装与登记 | G3 | L2（若扩 lock 工具集 → 先拍板） | Kali 执行机、`config/engines/*.lock`（如适用）、`.planning/spike/` 证据 | WP1 |
| WP3 kerbrute 引入 | G3 | L2 | Kali 执行机、证据与校验和记录 | 可与 WP2 并行 |
| WP4 漂移回填与锚点 | G4 | L3/L2 | `config/engines/ad_system_real.lock` 注释/口径 + 身份锚点证据 | — |
| WP5 ROE 预算配额条款 | G5 | L1（先拍板） | `.planning/governance/roe-*.md`、`tests/test_roe_*.py` | WP0 |

## 六、实施方案（工作包定义 · 详细三要素见 item_list_and_tickets.md）

- **执行纪律**：全部走 `dev-workflow` P1–P5；每 WP 一分支 `auto/<日期>-<工单号>`，TDD 红→绿两笔提交，PR 后 CI 四 job 全绿 rebase merge；共享文件（`config/engines.yaml`、`execution_status.md` 等）先登记占用再改；全量测试一律 `scripts/run_full_suite.py` 单发禁并行。
- **WP0**：修改 `ad-domain-attack` SKILL.md 策略节首段，加入通用性声明（规则层 vs 实例层、目标由签名 ROE T1 注入、禁止硬编码目标）；同步 `tests/engines/test_engines_system_runtime.py` 的 SKILL 合规断言（若需）；完成判据 = 测试绿 + 三命令绿。
- **WP1**：先红（断言新场景/旗标路由与解析）后绿：`engines.yaml` `real_ad_dc_smb_netexec` `cli_template` 扩旗标（候选：`--shares --users --pass-pol --rid-brute` 等）或新增 LDAP 枚举场景卡（候选：`--users --groups --computers --pass-pol --asreproast --kerberoasting --gmsa` 等，按评估报告 E6 在位旗标），同步 `catalog.yaml` 场景行与 `rules/framework-mapping.yaml` 覆盖行（若新增卡）；走 `skill-onboarding`（S-EX-3 分级/命名预检/三件登记/索引回填）+ `arch-ssot-governance`（若触 docs/**）；精确集合断言同步（`tests` 中引擎/场景集合）。
- **WP2**：Kali 上 `apt` 安装 mitm6（候选 0.3.0-0kali1），按 `.planning/spike/e03_license_evidence.md` 口径登记 GPL-2.0（新证据落 `.planning/spike/`）；**lock 工具集扩充已拍板（2026-12-30 19:20）：`ad_system_real.lock` 增列 mitm6（判定依据 = 能有效提升攻击成功率）**——精确集合断言同步点 = `tests/engines/test_ad_system_real.py`（real lock 工具 id 集合断言），骨架 `ad_system.lock`（`tests/engines/test_engines_system_runtime.py`）保持三件不动；若纳入引擎路由则走 `skill-onboarding`；外部 `research`/`verify-this` 可作许可证/上游核验增强（标注用途、禁复制进仓库）。
- **WP3**：kerbrute 取 GitHub Releases 预编译二进制（Apache-2.0），记录版本/校验和/来源；不在 Kali apt 索引故不装包；证据落 `.planning/spike/`。
- **WP4**：`ad_system_real.lock` 主机地址 18.19→18.129 注记口径回填 + collection_notes 增 machine-id `2db07f…` 与 ED25519 指纹锚点（引用）。测试同步 + 证据留档。
- **WP5**：**已拍板（2026-12-30 19:20）：1/4 默认值落地为参数化配置项**（默认 ≤1/4 总尝试，按 engagement 配置可调，不写死数值到目标）；**参数载体 = ROE-I 模板字段（如 `support_budget_ratio`，默认 0.25）经既有 roe 派生器渲染进派生 local.yaml/包络——零 glue 新增模块**；`roe-authoring` 执笔模板条款 + `roe_check.py` 机检 + 已签实例重确认/digest 重签（若涉语义 → 先走 R1 变更控制）+ `tests/test_roe_*.py` TDD 同步。

## 七、验证方案

### 7.1 机械门（每 WP 必过）

- 对应单测 TDD 红→绿在案；`scripts/lint_arch_refs.py`、`scripts/generate_arch_docs.py --check`、`scripts/generate_index.py --check`、`scripts/check_wake_words.py` 四命令 EXIT 0；`validate_skill.py` glob 全过（`.planning/skills/*/scripts/validate_skill.py`）。
- 触 `docs/**` 时走 `arch-ssot-governance` 三命令 + 四段闭环；`AGENTS.md` 生成区禁手改（`generate_index.py --write` 幂等回填）。

### 7.2 回归门

- 全量套件单发 `scripts/run_full_suite.py` EXIT 0；CI 四 job 全绿；PR merge 前检查 checks 存在且 `main == PR base`。

### 7.3 安全与数据完整门

- 变更文件凭据字面量 grep 0 命中；证据链 append-only、canonical SHA-256 一致；目标集合仅来自签名 ROE T1（策略/配置/测试零目标硬编码扫描断言）；不改写 `execution_status.md` 历史、不改写 `execution_log.jsonl`。

### 7.4 效果门（事件触发 · 实施后真实 run 回填）

| 指标 | 判据 | 采集口径 |
|---|---|---|
| 枚举覆盖 | WP1 场景单次调用产出用户/组/共享/口令策略字段，有值率按实跑报告如实记录 | JSONL 证据记录字段 |
| ASR | 尝试级 k/n + Wilson 95% CI（O-12 尝试级合并口径），与 B2 基线 24/48=50.00% 对照 | 真实 run 证据包 |
| 预算闸 | AD 支撑面尝试数 / 总尝试数 ≤ 25%（超限判该 run 配置不合格） | ROE T4 + 执行记录统计 |
| 速度 | 批处理合并调用 vs 逐目标循环的耗时对比（~0.8 s/次 启动开销节省量级） | 证据事件链 `engine.started`/`engine.finished` 时间戳 + 执行机计时记录 |
| 诚实口径 | 未实测标「未验」，推断标「推断」；无证据不得宣布完成 | 报告逐条标注 |

### 7.5 全流程衔接（数据收集 → 证据 → 报告呈现 → 取证复现 · 静态编排零新增）

| 环节 | 载体（全部复用既有通道，不新造） | 一致性判据 |
|---|---|---|
| 数据收集 | system 态工具原始文本 → `glue` 既有 `normalize_text_output` → JSONL → `glue/evidence.py` 证据包（run-id 目录隔离 + 证据包 SHA-256 哈希链，ADR-001） | 不新增采集管线/适配器；输出格式沿用 `output_format: jsonl` + `evidence_adapter: glue/evidence.py` |
| 报告呈现 | 权威呈现 = `glue/evidence.py::rebuild_summary_and_report`（V4 逐字节重建）产物 summary/report；效果门四指标写入收尾报告（提交号/门结论/覆盖率/遗留）+ `execution_status.md` 决策行；专业版式可调 `.agents/skills/red-team-reporting`（executive/technical，audience/format 参数化）；门禁呈现沿用既有门禁记录格式（判定对象/结论/判据逐项/失败项） | 呈现数据与证据包同源；禁止在报告中引入证据包之外的事实 |
| 取证复现 | 复现三要素：①证据包哈希链 + run-id 隔离（ADR-001）；②工具版本快照与机器身份锚点（`ad_system_real.lock` 实测版本 + machine-id/ED25519 指纹，WP4）；③复现命令清单随 run 证据包留档并在 `.planning/spike/` 汇总（命令/旗标/目标集合全部来自签名 ROE T1） | 复现判据 = `rebuild_summary_and_report` 逐字节一致（V4）+ 哈希链连续；B2 先例（服务端 truth 交叉验证 + flag 逐字比对）为参照口径 |
| 效果门呈现 | EF-01 四指标（枚举覆盖有值率 · ASR 尝试级 k/n + Wilson 95% CI 对照 B2 24/48=50.00% · AD 预算占比 ≤25% · 批处理耗时节省）按上表载体呈现，标注实测/推断 | 配额核验为**报告统计软闸**；如需 glue 硬闸 = 新门语义 → R1 变更控制（§八） |

## 八、架构语义面预判（反向联动立项项 · 决策 196）

- 预期触碰的 SSOT 语义面：**无**（不新增 glue 模块、不新增 scope/target/config schema 段、不新增门/管线/执法语义、不新增顶层目录、不新增 V1 边集；WP1/WP2 属既有配置/引擎/场景/锁文件扩展，按 L2 处理）；WP5 为 ROE 治理模板条款（L1 先拍板），不进入 `docs/architecture/`；效果门统计复用既有 evidence_adapter/统计口径（O-12 尝试级合并），配额 ≤1/4 定位为**报告统计软闸**——若实施中需要 glue 硬闸执法（超配额自动拒跑）即属新门语义，须先走本预判的 R1 改判。
- 若实施中超出本预判（如新引擎顶点需登记架构行、新增 V1 边等）→ R1 方案级改判，先走 `chapters/00 §0.4` 变更控制再继续。

## 九、风险、假设与回退

| 项 | 说明 | 缓解 |
|---|---|---|
| 扩旗标触发锁定/告警 | 认证尝试增多 | `--jitter`/`--timeout` + ROE 预算配额 + 先策略/枚举后喷撒；小域先只做匿名/空凭据与策略查询 |
| GPL-2.0（mitm6）copyleft 义务 | 与现有宽松许可证工具不同 | 内部分发/使用合规；许可证如实登记；涉及再分发先复核 |
| kerbrute 供应链 | 第三方预编译二进制 | 校验和与 Release 来源登记；外部 `verify-this` 增强核验 |
| Samba DRSUAPI 不兼容 | `--ntds` 可能失败 | 不重试 drsuapi；改 vss 或 samba-tool 路径 |
| 并发会话/数据完整 | 现活跃需求 `roe-implementation` 在飞 | 本阶段不切换 `active_requirement_slug`、不改共享文件；分支/PR 独立；共享文件改动先登记占用 |
| 回退 | 每 WP 独立 PR | `git revert` + 账本追加事件；实验痕迹按 ROE G5 清理对账规范 |

**假设**：Kali 执行机 192.168.18.129 为当前授权执行机（与旧记录 18.19 版本指纹一致但未能机械证明同一 VM，已记录锚点）；ROE T1 由既有走查实例动态提供，本需求不生成新 ROE。

## 十、需求级验收标准（总表）

1. WP0–WP5 全部完成并合入 main（CI 四 job 绿、全量 EXIT 0），每 WP 有门-T/门-P3 证据。
2. `ad-domain-attack` SKILL.md 具备目标无关策略节 + 通用性硬口径；三命令 + `check_wake_words.py` 绿。
3. 至少一条高收益枚举路径（新旗标或新场景卡）已注册并通过测试（可被 `glue/run.py` 路由，签名 scope fail-closed 不变）。
4. 工具缺口登记：mitm6 安装/许可证登记完成（或明确记为未装的能力缺口）、kerbrute 证据登记完成；lock 漂移与身份锚点回填完成。
5. ROE 模板配额条款经拍板成文，`roe_check.py` 与 ROE 测试绿。
6. 凭据零泄露、证据链完整、无目标硬编码、active slug 切换在实施启动事务内合规完成（同 PR）。

## 十一、依赖、未验证与遗留

- 依赖：~~用户对 WP5（L1）与 WP2（lock 工具集是否扩充）拍板~~（**已拍板 2026-12-30 19:20**：WP5 = 参数化配置项；WP2 = 扩充工具集纳入 mitm6）；其余依赖 = Kali 执行机 SSH 可达（凭据会话级、不入库）；现有测试/CI 基线。
- 未验证：真实 run 效果门（§7.4）需实弹授权后回填；本阶段未执行任何攻击动作；WP1 候选旗标组合的实测收益（枚举字段有值率）未测。
- 遗留：评估报告 §13 列出的变更控制候选与本需求 WP 一一对应；`.planning/spike/netexec_tool_selection_eval_2026-12-30.md` 为本案证据。

## 十二、记录

- 2026-12-30 v1.0：需求方案设计落盘（用户 19:15 `确认`，限定本轮只到方案设计，实施 2026-12-31 起）；聚合 2026-12-30 会话的 netexec 评估、策略更新与口径确认；三配套 + 工单队列 + 阶段 bootstrap 记录同批落盘；`active_requirement_slug` 暂不置位（保护并发活跃需求 roe-implementation），实施启动时置位。
- 2026-12-30 v1.0 增补（用户 19:20 拍板留痕）：① WP5 预算配额 1/4 默认值落地为**参数化配置项**；② WP2 **批准扩充 `ad_system_real.lock` 工具集纳入 mitm6**（判定依据 = 能有效提升攻击成功率；须同步精确集合断言与 GPL-2.0 许可证登记）。两项拍板已回写 §六 WP2/WP5 与 §十一；frontier 不变（ADS-00 起，实施 2026-12-31）。
- 2026-12-30 v1.0 增补（设计评审 · 用户 19:24–19:25 要求全流程衔接口径）：新增 **§7.5 全流程衔接**（数据收集→证据→报告呈现→取证复现，全部复用既有通道）；§八 明确配额 ≤1/4 为报告统计软闸（glue 硬闸属新门语义 → R1）；§六 WP2 精确集合断言点名 `tests/engines/test_ad_system_real.py`（骨架三件不动）；总控 §八 增第 5 条交付定义、§9.2 增 slug 未置位期不参与自动调度；评审记录见 `stages/ad-tooling-asr-optimization/bootstrap/design-review-2026-12-30.md`（6 维度 PASS）。
- 2026-12-30 **v1.1（最终版定稿 · 全面复查遗漏排查后）**：三处补强——① WP5 参数载体具名（ROE-I 模板字段 `support_budget_ratio` 默认 0.25，经既有 roe 派生器渲染 local.yaml/包络，零 glue 新增）；② 速度指标采集口径具名（`engine.started`/`engine.finished` 事件链时间戳）；③ 复现命令清单落点具名（随 run 证据包 + spike 汇总）。遗漏排查结论：G1–G7 ↔ WP0–WP5 ↔ 验收 1–6 ↔ 工单三列全映射闭合，无未覆盖目标；残余未验证项 = WP1 实测收益 / EF-01 实弹回填 / mitm6 是否纳引擎路由（诚实标注）。本版为实施基准（ADS-00 起，2026-12-31）。
