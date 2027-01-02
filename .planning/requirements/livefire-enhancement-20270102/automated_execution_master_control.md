# 自动化执行总控（livefire-enhancement-20270102 · 配套方案 v1.0）

> 单写者账本 = `.planning/execution_status.md`（append-only）；本总控为需求内执行编排，非事实源。

## 〇、续跑入口（新会话提示词正文 · 先例 §〇 同型）

角色：redteam-forge 项目执行会话。工作目录：`D:\文档\GitHub\redteam-forge`。定位：先读 `.planning/execution_status.md` 头部现势（最新决策区在文件头部 2–65 行）确认现势；流程唯一入口 = `.planning/skills/dev-workflow/SKILL.md`；再读本总控（`automated_execution_master_control.md`）§一 执行状态机续跑。若账本与 git 实测漂移，以实测为准（禁凭记忆复述规格）。先用 in-your-own-words 复述确认，再动手。

续跑要点：①现势基线 = main==origin（开工先 fetch 复核）· active_requirement_slug = livefire-enhancement-20270102（收口后置空）· 工单队列见 §一；②两波实弹授权 = 用户 2027-01-02 全部实弹授权（提示词内授权 · 决策 220/226 同口径）；③SSOT 版本现势 = v8.5（开工只读核对 INDEX/AGENTS.md/本总控三处一致）；④四命令 = `scripts/lint_arch_refs.py` / `scripts/generate_arch_docs.py --check` / `scripts/generate_index.py --check` / `scripts/check_wake_words.py`；⑤Kali 协议 = git archive HEAD 部署 /tmp/rt_ad_repo → scope 签名 verify fail-closed → glue/run.py 执行 → 证据回拷 evidence/runs_w2valid/ → 收口 shred 全部临时物（askpass/ccache/authfile/rockyou 解压件/john pot/repo）0 残留；⑥SSH 密码通道 = OpenSSH `SSH_ASKPASS_REQUIRE=force`（askpass 脚本落 $TEMP，收口 shred；凭据不入库不入模板）。

## 一、执行状态机（总序）

| 序 | 工单 | 动作 | 完成判据 |
|---|---|---|---|
| 1 | LF-S0-01 | S0 现势复核 + SHA-256 基线 + 可达性实测（5 HTTP 面 + DC .185 端口 + SSH 4 靶机/Kali） | 基线落 $TEMP · 可达性实测在案 |
| 2 | LF-S0-02 | 三配套实例化 + slug 置位 + CI 三判据本地预检 + S3′ 矩阵实例化（只增行 W2A/W1B）+ 核对器红态先行提交 | 门-P1 4/4 · 红态在案 |
| 3 | LF-W2A-01 | [授权] Wave A：Kali 部署 → scope-w2valid-20270102 → 7 发（3 侦察面 + kerberoast 链 + 2 Null Auth 深化）→ 证据回拷 → Kali 收口 shred → metering | gate_ASR-W2VALID 判据勾稽 |
| 4 | LF-W1B-01 | [授权] Wave B：scope-w1decl-20270102 → aivp L2 hit-rate 发（l2 场景 + skill raw/hypothetical 择优）→ forced-browsing 六步链只读探针（dvap/pj）→ metering | gate_ASR-W1DECL 判据勾稽 |
| 5 | LF-CL-01 | 核对器绿态 + 四命令 + validate glob + 全量单发 + 门禁记录 + 账本决策 + PR + CI + rebase merge + 树等价 + 分支清理 + slug 置空 | 门-P3 全绿 · SUITE_EXIT=0 |

## 二、自动化门（先例 §二 同型）

| 门 | 时点 | 判据 | 处置 |
|---|---|---|---|
| 门-P1 | 立项后 | 工单↔方案零遗漏 · 三要素齐 · 命名 10 规则 · 已拍板项在案 | 补齐重跑 |
| 门-T | 每工单 | TDD 红→绿；核对器红态先行 | 修复重跑 |
| Gate-INLINE-TARGET | 每波前 | probe/gate pre·post rc=0 · 零凭据断言 · livefire 缺 --authorized rc=2 | 不过即停 |
| gate_ASR-* | 每波末 | 判分单源 · CI 重叠纪律 · 凭据扫描 0 · 改动面白名单 | 如实登记 |
| 门-P3 | 收口 | 四命令 4/4 · validate glob 10/10 · SUITE_EXIT=0 · CI 四 job · terminal_state_check | 不过即停 |

## 三、自主决策原则（分层门 · 薄指针）

- 本案主体 = **L2 已知面整合**（既有场景卡/引擎/矩阵工具消费，零新契约零新 glue）；轻量通道自主执行留痕、事后晨报审计。
- 命中以下任一项即升 L0/L1：新增 surface_type、新 glue 模块、新门/管线运行时语义、新顶层目录、V1 边集新增、新增唤醒词 → ch00 §0.4 完整六步 + 拍板。
- 技能组合只引 `.planning/governance/skill-combination-contract.md` §三/§四。

## 四、升级人工（R1 方案级改判）

实施中出现方案未覆盖的架构语义面或口径冲突 → 停实施 → 偏差单 → 按 §三 定层 → 补登 → 复跑三命令 → 回执行序。禁就地私改 SSOT 与生成区。

## 五、单写者协议

`execution_status.md` 与 `execution_log.jsonl` 单写者 append-only；共享文件（catalog / engines.yaml / action_registry / framework-mapping）改动前账本登记占用；分支 auto/<日期>-<工单> 自最新 main 单链拉出；PR base=main，合并前核实 base 未移动。

## 七、提交与推送

- Git 传输：SSH 优先、HTTPS 单次命令级兜底、双失败即停（禁重试循环）。
- PR body 用 `--body-file` 禁 heredoc；`MSYS_NO_PATHCONV=1`（git show branch:path）。
- 收口 PR 需：改动面白名单核对 → 门禁记录 → 账本决策行 → CI 四 job 绿 → rebase merge → patch-id/树等价 → 分支清理。

### 9.2 安全基线（先例 §九 9.2 同型）

签名 scope fail-closed；凭据不入库（askpass/口令只走 stdin/远端变量通道）；实弹一律 glue/run.py 唯一入口且每波单独授权；零破坏性（TA0040 · netexec --no-bruteforce · 高危不可逆面仅知识文本）。

### 9.3 分支与并发（先例 §九 9.3 同型）

主树脏或并发会话在跑 → `git worktree add` 隔离，用完 `remove`；共享文件改动前登记占用；`.full_suite.lock` 期间禁跑全量（陈旧接管须核验持有者 pid 已亡）。

### 9.4 门禁记录（先例 §九 9.4 同型）

门禁记录落 `.planning/spike/livefire_w2valid_20270102/` 与 `.planning/spike/livefire_w1decl_20270102/`（gate_ASR-*.md）；完成声明三件套 = 判据逐条勾稽 + 未测/风险清单 + 独立复核。

## 九、执行机环境预置清单（9.7 附录 · 先例同型）

| 项 | 值/口径 |
|---|---|
| Python / venv | `.venvs/pyrit/Scripts/python.exe`（ADR-004 唯一安装位）；Kali 侧 = 系统 python3 |
| 全量套件 | `scripts/run_full_suite.py` 单发禁并行；陈旧锁阈值 1800s（接管前核验持有者 pid 已亡） |
| 四命令 | `lint_arch_refs.py` / `generate_arch_docs.py --check` / `generate_index.py --check` / `check_wake_words.py` 基线 4/4 rc=0 |
| validate glob | `.planning/skills/*/scripts/validate_skill.py` 全 10/10 |
| 版本一致 | AGENTS.md `plan: v8.5` = INDEX.md = 本总控 v8.5；slug 置位后 CI 动态 grep 本文件 |
| 授权 | 实弹一律 glue/run.py + 签名 scope fail-closed；本需求两波已获用户 2027-01-02 提示词授权 |
| SSH 通道 | askpass 脚本（$TEMP · 收口 shred）；靶机 root（凭据会话级不入库不入模板）；Kali .129 root |
| Kali 工具链 | nmap/netexec/john/MIT krb5 kvno（krb5-user 已装）/impacket-GetUserSPNs/smbclient/rpcclient/ldapsearch（M4 实测在册） |
| AD 预置 | svc_report（SPN MSSQLSvc/dc01.adlab.lan:1433）+ intern_dev 预置账户在册（M4R2 保留裁定）；口令若不复知晓则按 M4 操作面预置先例重置为 rockyou 在册值（revert = samba-tool user delete） |
| Git 传输 | SSH 优先、HTTPS 单次兜底、双失败即停 |

## 记录

- 2027-01-02 v1.0：立项实例化（requirement-bootstrap 3.1/3.2/3.3；格式基准 = cybersecurity-skill-import 归档三配套）；架构语义面预判「无」；slug 置位与 CI 三判据预检同批完成。零 L0/L1 语义改动。revert = 本需求收口 PR 整体 git revert。
