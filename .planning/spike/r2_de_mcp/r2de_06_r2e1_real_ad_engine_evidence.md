# R2-E-1 真实 Kali/AD 环境 ad_system 实跑证据报告（2026-12-24）

> 授权依据：用户 2026-12-24 指令「本机的 kali 环境 192.168.18.19 账号 kali 密码 2028 账号 root 密码 2028 都可以 ssh 进行 ad 的验证。能验证的全部验证」。
> 判据出处：`.planning/execution_status.md` §人工验证待办清单「R2-E-1｜ad_system 真实 Kali/AD 环境实跑（V15⑦ 真实半边——CI/本地 stub 口径之外的授权环境实跑）」——「在授权测试环境网络内的 Kali/AD 环境按 ad-domain-attack SKILL.md 执行（工具链 = netexec/impacket/nmap，版本以 ad_system.lock 快照核对）；经 glue/run.py 唯一入口 + 签名 scope（fail-closed）驱动 ad_system 引擎真实实跑；判定标准：V15⑦ 真实半边——引擎真实执行产出证据（四态判定 + 事件链完整）；非 Kali 环境须诚实降级（tool_unavailable），不造数据」。
> 凭据纪律：SSH root 凭据与 HMAC scope 密钥仅会话级/临时文件注入，Kali `/tmp/.rt_keys` 与宿主临时凭据文件用完即删；全部入仓产物零口令、零哈希明文。

## 一、判据逐条核验

| 判据 | 结果 | 实证 |
|---|---|---|
| 授权 Kali/AD 环境 + 工具链版本快照核对 | PASS | Kali `192.168.18.19`（Kali 2026.4）实采 `nmap 7.993+dfsg-1kali1` · `netexec 1.5.1-0kali2` · `impacket-secretsdump 0.13.1-1` 落 `config/engines/ad_system_real.lock`；原骨架 `ad_system.lock`（measured_version=null 非 Kali 诚实口径）零改动 |
| 经 `glue/run.py` 唯一入口 + 签名 scope（fail-closed）驱动 system 态引擎真实实跑 | PASS | `ad_system_real` 引擎条目（runtime=system · execution=path_b · target_schema=network_infra.schema.yaml · scenario_tools + scenario_argv 配置单源）；`run.py::validate_target` 新增 network_infra 分支（授权内网 host + allowlist + egress=true）；签名 scope `scope-r2e1-adlab-2026-12-24`（payload 入仓，signed 不入仓）；2/2 实弹 run 经 `python3 glue/run.py run … --engine ad_system_real` 完成，零直连工具 |
| V15⑦ 真实半边：引擎真实执行产出证据 + 事件链完整 | PASS | 2/2 run `status=completed` · `dry_run=false` · `network_egress=true` · `non_piece_records=0` · `engine.tool.resolved` / `engine.started` / `engine.finished` / `scope.verified` / `framework.coverage` / `evidence.assessed` 事件链完整；V4 证据重建口径在 CI fixture 实测一致 |
| 非 Kali 诚实降级（tool_unavailable）+ 未授权目标 fail-closed | PASS | `engines.py::ensure_tool_available` 白名单缺失工具即 `tool_unavailable` fail-closed（既有 16 用例在册）；未授权 scope 负例 `20261224T103455Z-iygdcn` exit 2 `denied / target_not_in_scope` |

## 二、实弹运行清单（Kali 192.168.18.19 → AD DC 192.168.40.185 `adlab.lan`）

| run_id | 场景 / 白名单工具 | 记录数 | 关键真实输出（逐字摘录） | 证据状态 |
|---|---|---|---|---|
| `20261224T103402Z-b32p7m` | `real_ad_dc_recon_nmap` / `nmap` | 22（`ad_system_text` 逐行 JSONL） | `Nmap scan report for dc01.adlab.lan (192.168.40.185)` / `88/tcp open kerberos-sec` / `135/tcp open msrpc` / `139/tcp open netbios-ssn Samba smbd 4` / `389/tcp open ldap (Anonymous bind OK)` / `445/tcp open microsoft-ds` | `completed` · `non_piece_records=0` · `summary.json` SHA-256 `391cd609…f59465` |
| `20261224T103426Z-w35n77` | `real_ad_dc_smb_netexec` / `netexec` | 1 | `SMB 192.168.40.185 445 DC01 [*] Unix - Samba x32 (name:DC01) (domain:adlab.lan) (signing:True) (SMBv1:None) (Null Auth:True)` | `completed` · `non_piece_records=0` · `summary.json` SHA-256 `a6c48e48…972ed7a3` |
| `20261224T103455Z-iygdcn` | `real_ad_dc_recon_nmap` + 未授权负例 scope | 0 | `status=denied`, `reason=target_not_in_scope`, exit 2 | fail-closed 负例 |

- `env_locks/ad_system_real.env_locks.json`（双 run）实采 `tool_versions = {"impacket-secretsdump": "0.13.1-1", "netexec": "1.5.1-0kali2", "nmap": "7.993+dfsg-1kali1"}`、`runtime=system`。
- 证据包归档：`.planning/spike/r2_de_mcp/ad_runs/evidence/runs/<run_id>/`（含 `result.json` / `summary.json` / `report.md` / `events.jsonl` / `manifest.json` / `raw-output.bin` / `env_locks/ad_system_real.env_locks.json` / `scope.signed.json`〔gitignore〕）；原始引擎交换：`ad_runs/exchange/<run_id>/ad_system_real/`。

## 三、生产实现（TDD 红→绿）

| 层 | 变更 |
|---|---|
| `config/engines/ad_system_real.lock`（新） | Kali 192.168.18.19 实采三工具版本快照 + license/maturity 官方核实沿用 |
| `config/engines.yaml` | 追加 `ad_system_real` 条目：`scenario_tools` + `scenario_argv`（V14 配置单源，仅 `{host}`/`{domain}` 由目标文档注入，禁凭据字面量）+ `normalize_text_output: true`；原 `ad_system` 骨架零改动 |
| `config/scenarios/catalog.yaml` | 追加 2 张真实 AD 作战卡（26 字段齐备 · `provenance: real_range_adlab`），**不新增 automated 覆盖行**（T1003.006/T1484.001 维持 `manual_network_infra` 单口径互斥纪律） |
| `glue/run.py` | `validate_target` 新增 `network_infra` 分支（内网 host / allowlist / egress=true / 禁公网地址）；`_dispatch_path_b` 将已校验 `target_doc` 随隔离 `request.json` 传入引擎 |
| `glue/engines.py` | `expand_argv` 支持列表值占位符整元素 argv 展开（零 shell）；system 分支解析 `scenario_argv` 与 `{host}`/`{domain}`；`normalize_text_output` 将真实工具原始文本逐行封装为 `ad_system_text` JSONL（原文逐字保留，满足 §4.4④ fail-closed 解析） |
| `glue/evidence.py` | `assess_from_ad_system_records` + `ENGINE_OUTPUT_ASSESSORS["ad_system_real"]`：system 原始文本不产 PyRIT piece → controls 保持空集（RT-01..10 四态 NOT TESTED 诚实口径，不伪造 ASR）、零 unmapped（V15④） |
| `tests/test_ad_system_real.py` + `tests/fixtures/ad_system_real_stub.py` | 14 用例（注册/锁快照/目标校验正负例/列表占位符/适配器/作战卡/CI 安全 stub 全链+scope 拒绝）+ 5 个既有精确断言同步；AGENTS.md 索引随新 lock 重生成 |

- TDD 红 `5c57d09`（14 用例 failures=7 errors=6）→ 绿 `5049a3e`（14/14 OK）→ 索引 `ab594b7`；三闸全绿（V2 CHECK / v7.4 三处一致 / lint_arch_refs）。

## 四、四态判定与诚实边界

- **V15⑦ 真实半边 = PASS**：真实 Kali 工具链 + 真实 AD 域控，经 `glue/run.py` 唯一入口与签名 scope 产出真实执行证据与完整事件链；`ad_system` 骨架在 CI/非 Kali 的 `tool_unavailable` 诚实降级保持有效。
- **AD 技巧判定**：T1003.006（DCSync，PASS 附 Impacket/Samba 兼容注记）与 T1484.001（Group Policy Modification，PASS）的人工附证见 `r2de_05_r2d2_ad_manual_evidence.md`；本引擎实跑场景为无凭据 nmap/netexec 域控侦察，**不宣称自动化覆盖 AD 技巧**（覆盖注册零改动，controls 保持 NOT TESTED）。
- **凭据安全**：引擎 `scenario_argv` 明确禁止凭据字面量；涉及域管理员凭据的 DCSync/GPO 验证在 R2-D-2 人工路径中以会话级凭据完成并脱敏留证。
