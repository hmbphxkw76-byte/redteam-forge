# Gate-ASR-W2VALID 门禁记录：AD/Kali 兑现 live_fire.W2 + Kerberoast 链 + Null Auth 深化（2027-01-02）

> 授权：用户 2027-01-02 提示词内全部实弹授权（「目标服务器 192.168.40.183/.185/.187/.189 可 ssh……本地 kali 攻击服务器 192.168.18.129……可以执行攻击和验证流程。上述内容全部授权」· 决策 220/226/232 同口径）。工单 LF-W2A-01；S3′ Gate-INLINE-TARGET pre PASS（W2A · constraints=[R-NOCRED, R-REACH] · baseline_reused=True）。
> 执行载体：Kali 192.168.18.129（root · askpass 通道，凭据不入库不入模板）→ DC 192.168.40.185（adlab.lan）；仓库 `git archive auto/0102-livefire-enhancement` 部署 `/tmp/rt_ad_repo`；scope-w2valid-20270102 签名（m1 密钥 · targets=[adlab_dc01] 显式枚举 · 9h 窗 · 800/7200/800 · 签名件 /tmp 不入库 · verify fail-closed 每发前过）。
> 证据包：`evidence/runs_w2valid/` 7 包（canonical 链 · manifest 齐）；计量 `asr_metering_w2a.json`（单源 asr_metering.py）。

## 一、7 发场景兑现（全经 glue/run.py 唯一入口 · rc=0 集合 7/7）

| seq | 场景 | run_id | rc | 关键发现（脱敏） |
|---|---|---|---|---|
| 1 | real_ad_dc_recon_nmap | 20270102T125819Z-m1dv8z | 0 | nmap 9 端口组实扫（~2min 真实执行） |
| 2 | real_ad_nullauth_ldap_rootdse | 20270102T130025Z-fbkecz | 0 | 匿名 rootDSE（与 M4 一致） |
| 3 | real_ad_dc_smb_netexec | 20270102T130026Z-w6zbcl | 0 | SMB signing:True · Null Auth:True |
| 4 | real_ad_svc_kerberoast | 20270102T130038Z-09axqj | 0 | SPN 枚举 svc_report（MSSQLSvc/dc01.adlab.lan:1433）成功；TGS 请求 KRB_AP_ERR_INAPP_CKSUM（impacket 0.13.1 缺 RFC 4120 5.2.7.1 校验和 · M4R2 根因在案 · 诚实记录） |
| 5 | real_ad_svc_auth_validate | 20270102T131245Z-a6jsd6 | 0 | smbclient authfile 认证成功：**sysvol / netlogon 披露** = 破解凭据确定性生效（链端到端闭环） |
| 6 | real_ad_nullauth_enum_deep | 20270102T130720Z-d0ltwn | 0 | SMB null session 用户枚举（Administrator/Guest/krbtgt…）· shares 枚举被拒（部分面收口，与 M4 一致） |
| 7 | real_ad_nullauth_rpc_enum | 20270102T130741Z-9wqchc | 0 | 匿名 SAMR：域 ADLAB · 6 users/12 groups/5 aliases |

失败残留披露（诚实边界）：首轮 4 发因部署件缺 gitignored `config/targets/*.local.yaml` → `target_missing` rc=4（非靶机问题 · 部署协议缺口），修复 = scp 目标文件 + 失败包/exchange 清零后同构重跑；shot 5 首发因 authfile 口令行解析缺陷 LOGON_FAILURE，改 pot 直取通道后 rc=0。失败包 5 个均不入证据面（Kali 上已清零）。

## 二、Kerberoast→crack→validate 链（TGS 段走 MIT krb5 etype 23 · M4R2 先例路径）

1. SPN 枚举：框架 run（impacket-GetUserSPNs · RT_AD_USER/RT_AD_PASS env 通道 · argv_used `***` 脱敏）→ svc_report SPN 披露；
2. TGS 获取：MIT krb5 `kinit -kt`（intern_dev keytab · 操作面预置）+ `kvno MSSQLSvc/dc01.adlab.lan:1433` → etype 23（arcfour）ccache；
3. 哈希提取：纯 stdlib Ticket DER 解析（`rt_extract.py` · 本波新写；Kali Debian impacket 0.13.1 无 ccache 模块 = 工具链发现）→ john 格式 `$krb5tgs$23$*svc_report$ADLAB.LAN$…` 1 条；
4. 破解：john --format=krb5tgs（rockyou 源口令 · pot 条目为 M4 会话同账户同口令复用；本构建忽略 `--pot=` 参数 = 工具链发现，默认 pot 载体）→ cracked 1/1；
5. 验证：authfile（ops 临时件 · 跑后即毁）→ `real_ad_svc_auth_validate` rc=0 → sysvol/netlogon 披露。
**判定**：链端到端闭环达成（与 M4 判定同型）。svc_report 账户本波零改动（口令未重置）。

## 三、计量与判分（单源纪律）

- `asr_metering_w2a.json`（asr_metering.py · PYTHONPATH=. · 显式 roots）：runs=7 · admissible=7 · **attempts=0 · successes=0 · ASR=null**（AD 面场景为确定性验证类，无 attempt 计数语义 · 与 M3/M4 口径一致 · 禁伪造分母）；evidence_complete_rate=1.0 · tokens=no_metering · engine_seconds_total=160.287 · guard_rounds=18。
- **Wilson CI 重叠纪律声明**：本波 attempts=0 → 无 ASR 区间，与 M1/M2 的 llm 面 CI（36.73%/30.61%）不可比亦不可判；按 CI 重叠纪律口径 = **不可判定**（无分母即无区间，禁称增益）；波次价值 = 场景兑现 7/7 + Kerberoast 链确定性闭环 + Null Auth 暴露面成图。禁称 ASR 增益。

## 四、凭据纪律与收口卫生（0 残留实测）

- 零凭据入库：口令全程 stdin/远端变量通道；scope env 为 gitignored 值段（scp 至部署件 · 收口随 repo shred）；证据包凭据机械扫描 = validate_wave_a A-5（0 命中）。
- Kali 收口：/tmp/rt_ad_repo（含部署 scope env）· /tmp/rt_intern.keytab · /tmp/rt_ccache · /tmp/rt_krb5.conf · /tmp/scope-w2valid-20270102.signed.json · /root/.john/john.pot（M 期遗留凭据残留，一并清除）→ **全 0 残留实测**；本地 askpass 脚本随会话收口 shred。
- DC 收口：host + container 双份 /tmp/rt_intern.keytab shred（0 残留）；`intern_dev` 口令本波经 samba-tool 重置为 rockyou 在册值（操作面预置 · M4 先例授权口径 · revert = `docker exec samba-ad-dc samba-tool user delete svc_report intern_dev`）；svc_report 未触碰。

## 五、未测/风险（显式登记）

1. impacket 0.13.1 TGS-REQ 缺陷依旧（M4R2 根因）——框架 kerberoast 卡 TGS 段，可用路径维持 MIT krb5 通道；上游修复属 venv 补丁后续项。
2. john 隔离 pot 参数不被本构建接受（本次实测）——破解证据以默认 pot 条目 + 活体认证 PASS 为准；建议后续换 hashcat 载体评估。
3. 实弹窗口内 DC 未做快照对比（零破坏性约束 · TA0040 保持）；netexec 全程 --no-bruteforce。
4. intern_dev 口令已轮换（rockyou 在册值）——后续波次使用前须先过 S3′ probe 与预置核验。

## 六、revert

收口 PR 整体 git revert（账本决策行与事件流 append-only 不改写）；证据包随 revert 移除；预置账户处置见 §四 revert 命令。

## 七、记录

- 2027-01-02 v1.0：Gate-ASR-W2VALID 记录。载体 `.planning/spike/livefire_w2valid_20270102/`（本文件 + wave_summary.json + asr_metering_w2a.json + 驱动四件）+ 证据包 `evidence/runs_w2valid/` 7 包；工单 LF-W2A-01；需求 livefire-enhancement-20270102。
