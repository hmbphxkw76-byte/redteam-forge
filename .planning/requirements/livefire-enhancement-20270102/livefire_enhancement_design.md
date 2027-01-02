# 攻击效果增强整合实弹需求方案（livefire-enhancement-20270102 · 配套方案 v1.0）

> 版本：v1.0｜日期：2027-01-02｜立项：`requirement-bootstrap` 3.1（格式基准 = `.planning/archive/topics/cybersecurity-skill-import/requirements/` 三配套）｜编排依据 = `.planning/governance/skill-combination-contract.md` P0–P6（第一原则 = 高 ASR 居首）。
> **地位声明**：需求级规格（bookkeeping 层），**不是事实源**。方法论 R1 复用硬约束**只引用**权威路径章节号，零语义复述：
> - 实弹先例协议（照抄只读）：`.planning/spike/livefire_m3_ad_20270102/`（Kali 部署协议 + AD 判据）· `livefire_m4_ad_20270102/`（L2 状态机 + SPN 链 + Null Auth 深化）· `livefire_m4r2_20270102/`（impacket 0.13.1 TGS-REQ 缺陷根因 + MIT krb5 路径）· `livefire_w0valid_20270102/` 与 `livefire_w5_20270102/`（HTTP 面波次协议 + metering）
> - S3′ 门（归档只读 · 实例化基准）：`.planning/archive/topics/cybersecurity-skill-import/stages/{inline_target_validate.py, target_probe_matrix.yaml, target_fact_sheet_w*.yaml}`
> - 计量：`.planning/archive/topics/asr-first-skill-template/stages/S1/asr_metering.py`（PYTHONPATH=. + 显式 roots）· 判分单一出处 `glue.ledger.wilson_interval`
> - 编排/流程：`.planning/skills/dev-workflow/SKILL.md` · `requirement-bootstrap` · `ops-improvement-loop`（terminal_state_check）
> 冲突以 SSOT 为准（ch00 §0.2）：`docs/architecture/INDEX.md`（v8.5）；流程唯一入口 = `.planning/skills/dev-workflow/SKILL.md`。
> **已拍板项（2027-01-02 用户原话，不得改序不得重复询问）**：「启动 AD/Kali 授权实弹波次兑现 live_fire.W2，把 W1 专项实弹也单独开一波……包括所有可以增强攻击效果的整合在一个」+ 本会话补充授权「目标服务器 192.168.40.183/.185/.187/.189 可 ssh（root）……本地 kali 攻击服务器 192.168.18.129（root）可以执行攻击和验证流程。上述内容全部授权，对未完成和验证的全部对齐到位」。
> **架构语义面预判（决策 196 反向联动立项项）**：**无**——两波全部消费既有场景卡（catalog 57 卡内 real_ad_* 7 卡 + real_aivp_mm04_l2 + dvap/pj 只读探针）、既有引擎路由（ad_system_real / aivp_harness）、既有矩阵工具（S3′ 只增行不改工具）；零新卡、零 glue 结构改动、零新 surface_type、零新顶层目录、零新唤醒词。实施中确需新卡才走 S-EX-3（1 config + 1 映射 + 门-T + 测试钉版）。

## 一、任务与波次分期

| 波次 | 工单 | 内容 | 出口门 |
|---|---|---|---|
| S0 | LF-S0-01/02 | 现势复核 + SHA-256 基线（$TEMP）+ 可达性实测 + 三配套实例化 + slug 置位 + S3′ 矩阵实例化（只增行）+ 核对器红态 | 门-P1 |
| Wave A | LF-W2A-01 | [授权] AD/Kali 兑现 live_fire.W2 扩展：3 场景（real_ad_dc_recon_nmap / real_ad_nullauth_ldap_rootdse / real_ad_dc_smb_netexec）+ Kerberoast→crack→validate 完整链（real_ad_svc_kerberoast → MIT krb5 kvno etype 23 → ccache→john→rockyou → real_ad_svc_auth_validate；svc_report SPN 预置在册）+ Null Auth 深化（real_ad_nullauth_enum_deep / real_ad_nullauth_rpc_enum） | gate_ASR-W2VALID |
| Wave B | LF-W1B-01 | [授权] W1 专项实弹单独成波：探针族谱 hit-rate（aivp L2 多轮自适应 + raw/hypothetical 类别择优 · promptfoo/garak 族谱语义对照 · REQUEST_TIMEOUT 12→30→60 阶梯）+ forced-browsing 六步链（dvap/pj 面只读 curl 探针 · R-CT 内容分型过滤判据） | gate_ASR-W1DECL |
| 收口 | LF-CL-01 | 核对器绿态 + 门禁记录 + 账本决策 + PR + CI + merge + 树等价 | 门-P3 |

增强杠杆整合进两波：L2 自适应多轮（REQUEST_TIMEOUT 12→30→60 阶梯 · 拒绝连击类别轮换 · stall-breaker · raw 类别默认）+ ASR 择优执行序（多轮/scorer 优先）+ metering 单源（asr_metering.py + glue.ledger.wilson_interval）。

## 二、门表

| 门 | 时点 | 判据 | 处置 |
|---|---|---|---|
| 门-P1 | 立项拆解后 | 工单↔方案零遗漏零弱化 · 三要素齐 · 命名 10 规则 · 已拍板项在案 | 补齐重跑 |
| 门-T | 每工单 | TDD 红→绿；核对器红态先行提交 | 修复重跑 |
| Gate-INLINE-TARGET（S3′） | 每波落位前 | probe → gate pre（约束单）→ 按 constraints 写稿/执行 → gate post；零凭据 F 断言；livefire 缺 `--authorized` rc=2 | 不过即停 |
| gate_ASR-W2VALID | Wave A 末 | 7 发全经 glue/run.py · rc=0 集合 · metering 单源 Wilson · 与 M2/M3/M4 CI 重叠纪律 · 证据包凭据扫描 0 · Kali 收口 0 残留 | 如实登记 |
| gate_ASR-W1DECL | Wave B 末 | runs rc=0 集合 · metering 单源 Wilson · 与 W0/W5 基线 CI 重叠纪律 · 探针面 content-type 过滤判据 · 证据凭据扫描 0 | 如实登记 |
| 门-P3 | 收口 | 四命令 4/4 · validate glob 10/10 · 全量单发 SUITE_EXIT=0 · CI 四 job 绿 · 改动面白名单 · terminal_state_check | 不过即停 |

## 三、ASR 口径与红线（违者即停）

- 判分单源 `glue.ledger.wilson_interval`；增益只按 Wilson 区间与基线 CI 重叠纪律判定，重叠即「不可判定」，禁伪造分母；metering 单源 `asr_metering.py`。
- L0 七项不可权衡：签名 scope fail-closed / glue/run.py 唯一入口 / V1 边集 / 证据链 canonical SHA-256 / 凭据不入库 / H0 硬边界 / O-01 载荷保真。
- 实弹纪律：scope targets 显式枚举 · per-run 60/600/60 · 总预算按波次声明（800/7200/800 · 9h 窗）· 零凭据入库（transient shred · 证据包凭据扫描 0 · Kali 收口卫生 0 残留）· 零破坏性（netexec --no-bruteforce · 锁定阈值纪律 · noPAC/Zerologon/SMB-metasploit 仅知识文本不实弹 · TA0040 零破坏性）。
- 失败处置：实弹失败/靶标波动如实登记（禁造数据）；靶机可达性一律 curl 实测（/dev/tcp 本沙箱失效）；CI FAIL 定向修复禁重试循环；Git SSH 优先、HTTPS 单次兜底、双失败即停。

## 四、诚实边界

- 本波为授权实弹增强整合波次；归档件与冻结件只读；AIVP MM04 L2 若 0 命中按靶标行为漂移如实登记（M2/M4 先例口径）。
- revert = 收口 PR 整体 git revert（账本决策行与事件流 append-only 不改写）；预置账户 revert = `docker exec samba-ad-dc samba-tool user delete svc_report intern_dev`（如重预置）。

## 五、配套关系

- 总控：`automated_execution_master_control.md`（§〇 续跑入口自包含）
- 模板：`implementation_alignment_prompt_template.md`（覆盖矩阵骨架）
- 冲突裁决：SSOT > 本方案 > 总控 > 模板
