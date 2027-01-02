# Gate-IMPORT-P2 记录（cybersecurity-skill-import · IMP-W2-01 · 2027-01-02）

> 波次 = W2（P② 凭据链 22）；按决策 228 的 S3′ 靶机内联验证门（Gate-INLINE-TARGET · 方案 v1.2 · 工单队列 v1.1）执行：`probe --wave W2` → `gate --phase pre` → 按 `constraints=[R-NOCRED, R-REACH]` 写稿 → `gate --phase post`。
> 定位：需求级**过程门**（W2 出口门），零 glue/CI 运行时语义；产物只落 `.agents/skills/ad-domain-attack/references/playbook.md` 与 `.planning/stages/cybersecurity-skill-import/`。

## 落位清单（22/22 · 14 增强 + 8 去重并差异）

逐项明细与三层判据见同目录 `admission_report_w2.yaml`（191 行）；机械核对见 `validate_wave_w2.py`。`host_asset` 全部 = `.agents/skills/ad-domain-attack/references/playbook.md`（TA0004-AD），`integration_cost` 全部 = 1。

| # | 候选 | 动作 | 落点锚（W2 增强段） |
|---|---|---|---|
| 1 | abusing-dpapi-for-credential-access | 增强 | DPAPI 凭据恢复面（在线/离线双路径 · 保护对象分型） |
| 2 | coercing-authentication-with-coercer-petitpotam | 增强·仅并差异 | 强制认证与 MITM 衔接段（Coercer/PetitPotam 协议面归并） |
| 3 | conducting-domain-persistence-with-dcsync | 增强 | DCSync 域持久化（MS-DRSR 复制权限 → Golden Ticket 前置） |
| 4 | conducting-internal-reconnaissance-with-bloodhound-ce | 增强 | BloodHound CE 内部侦察（SharpHound/AzureHound 双采集面 → 攻击路径叙事） |
| 5 | conducting-man-in-the-middle-attack-simulation | 增强 | MITM 模拟语义（Ettercap/mitmproxy/Bettercap 三形态 · 降级与凭据截获面） |
| 6 | conducting-pass-the-ticket-attack | 增强·仅并差异 | Kerberos 凭据链段差异并项 |
| 7 | exploiting-active-directory-certificate-services-esc1 | 增强 | ADCS 攻击面 ESC1（SAN 滥用 → PKINIT 取 TGT） |
| 8 | exploiting-active-directory-with-bloodhound | 增强·仅并差异 | BloodHound 图分析差异并项 |
| 9 | exploiting-adcs-with-certipy | 增强 | ADCS 攻击面 Certipy（ESC1–ESC16 家族归类） |
| 10 | exploiting-constrained-delegation-abuse | 增强 | 委派滥用（S4U2Self/S4U2Proxy → 高权冒用） |
| 11 | exploiting-kerberoasting-with-impacket | 增强·仅并差异 | Kerberoasting 并差异段（SPN 枚举/TGS/离线破解 · 工具链边界如实登记） |
| 12 | exploiting-nopac-cve-2021-42278-42287 | 增强 | noPAC 面（sAMAccountName 混淆 → 域控票据） |
| 13 | exploiting-smb-vulnerabilities-with-metasploit | 增强 | SMB 漏洞面（协议版本/签名与中继前置） |
| 14 | exploiting-zerologon-vulnerability-cve-2020-1472 | 增强 | Zerologon（Netlogon 加密缺陷 → 域控机器账户口令置空语义） |
| 15 | mapping-attack-paths-with-bloodhound-ce | 增强·仅并差异 | BloodHound CE 攻击路径映射差异并项 |
| 16 | moving-laterally-with-netexec | 增强 | 横向移动 NetExec 面（多协议凭据验证/执行链） |
| 17 | performing-active-directory-bloodhound-analysis | 增强·仅并差异 | BloodHound 分析差异并项 |
| 18 | performing-credential-access-with-lazagne | 增强 | LaZagne 端点多应用凭据提取面 |
| 19 | performing-kerberoasting-attack | 增强·仅并差异 | Kerberoasting 主语义差异并项 |
| 20 | performing-lateral-movement-with-wmiexec | 增强 | 横向移动 WMIExec 面 |
| 21 | performing-privileged-account-discovery | 增强·仅并差异 | 特权账户发现差异并项 |
| 22 | relaying-ntlm-for-adcs-esc8 | 增强 | ADCS 攻击面 ESC8（NTLM 中继 → 域控证书 → TGT） |

**衔接登记实证**：playbook 第 37 行「与强制认证段衔接为『强制 → 中继 → 证书 → TGT』链」；第 39 行「统一输出『域控机器账户认证』触发面，供 ESC8 中继与 LDAP 中继消费」；第 53 行「W2 内联验证事实（S3′ 门）」块承载 R-NOCRED / R-REACH 写稿约束与可达性边界。

## 判据勾稽（Gate-IMPORT-P2）

| # | 判据 | 实测 | 结果 |
|---|---|---|---|
| 1 | TDD 红→绿 | `validate_wave_w2`：红 `8b7d353` → 绿 `0a059e9`（rebase 合并后 `cdefb3f` → `ba46b25`）；**SUMMARY 8/8 PASS**（W-8 = S3′ gate post rc=0） | PASS |
| 2 | admission 22 项 · dedup 8 · cost=1 · host 非空 | `admission_report_w2.yaml` 逐项出具；`items` 计数 22 / dedup 8 / `integration_cost` 集合 {1}（W-1/W-2 断言） | PASS |
| 3 | 四命令 4/4 | lint_arch_refs / generate_arch_docs --check / generate_index --check / check_wake_words 全 rc=0 | PASS |
| 4 | validate glob 10/10 | `.planning/skills/*/scripts/validate_skill.py` 全接入，10/10 rc=0 | PASS |
| 5 | 全量单发 | **Ran 2489 tests in 409.815s · OK (skipped=2) · SUITE_EXIT=0**（`suite_w2_20270102.log` 225 行 · 补跑完整版） | PASS |
| 6 | 改动面白名单 | 仅 `.agents/skills/ad-domain-attack/references/playbook.md` + `.planning/stages/cybersecurity-skill-import/`（W-7 断言：越界 0）；零契约/glue/config/CI/tests | PASS |
| 7 | 负向零违规 | 新增段零裸命令 · 零围栏块 · 零剥离残留（W-5）· 事实单凭据形态零命中（R-NOCRED）· 零防御/检测/护栏吸收 | PASS |
| 8 | 回归 | `validate_phasing` 9/9 · `validate_wave_w0` 7/7 · `validate_reflect_w0` 5/5 · `validate_wave_w1` 7/7 · `validate_wave_w2` 8/8 全 PASS | PASS |
| 9 | S3′ Gate-INLINE-TARGET 勾稽 | `self-test` PASS（旧错必拒绝）· `gate --wave W2 --phase pre` PASS（facts=5 · baseline_reused=True）· `--phase post` **PASS**（约束 `[R-NOCRED, R-REACH]`，闭环 `gate_INLINE_TARGET_20270102.md` 判据 4 的预期红）· `livefire --wave W2` 缺 `--authorized` → `LIVEFIRE_DENIED` **rc=2** fail-closed | PASS |
| 10 | CI 四 job | 收口 PR #461（run 53270235652）static-checks / arch-docs-consistency / evidence-drill / smoke-test 全绿 | PASS |
| 11 | done_when（工单队列 IMP-W2-01） | 22/22 落位 · P② 判据链完整（`secret_extract` / `impersonation_check` / `unauthorized_action` / `observation_match` 既有注册 verifier）· MITM/ESC8 与强制认证链衔接登记在位（W-3/W-4/W-6） | PASS |

## 全量单发补跑与陈旧锁处置

- 首次 W2 套件日志（15:54 中断）为部分日志，无 `SUITE_EXIT` 汇总；根因是并发全量互斥锁 `exchange/.full_suite.lock`（15:52:16 写入 · PID 22964）在进程消亡后残留，`SUITE_LOCK_STALE_SECONDS=1800` 未到期前 `acquire()` 10s 窗口内不接管，第一次补跑以 `full_suite_lock_timeout` / `SUITE_EXIT=1` 失败（已如实诊断，不伪造）。
- age 达 1874s 后实测 `_pid_alive(22964)=False`、`_stale()=True`，脚本按自身契约留痕 `lock_reclaim_dead_pid` 并接管陈旧锁；诊断后一次性补跑得 `SUITE_EXIT=0`，锁在 `release()` 中释放。锁事件为 append-only 运行面日志，不入库。

## 波次放量判定

**Gate-IMPORT-P2 PASS → W3（侦察 10 + Web/API 53 · Gate-IMPORT-CHAIN）放量解锁**。诚实边界：本轮全部为知识增强（零实弹 · 零 ASR 数值）；靶机可达性按 W2 事实单如实标注——本机 15:29 直连 192.168.40.185 的 88/389/445/636/5985 五端口全 `rc=28` 超时（本机无 192.168.40.0/24 路由），属环境网络事实而非靶机服务否认；可达面基线沿用 W0/M3/M4 既往实弹观测，W3 落位前须先过 S3′ 门，实弹另须 `glue/run.py` + 签名 scope 单独授权。

## 记录

- 2027-01-02：IMP-W2-01 收口 + 决策 229（进度真源回写）；revert = 本收口 PR 整体 git revert。
