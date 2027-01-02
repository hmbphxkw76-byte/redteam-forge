# 复用优先确认表（cybersecurity-skill-import · IMP-W0-01 · 2027-01-02）

> 目的：确认归档 offender-skill-import 复用判定（`archive/topics/offender-skill-import/stages/reuse_priority_judgment.md`）的载体现势零漂移；修正去重基线（P4 偏差单）；R3 维持不启用。

## 一、承载物现势核对

| 载体 | 归档判定时点 | 现势实测 | 漂移 |
|---|---|---|---|
| references/playbook.md | 4 份 | **7 份**（ad-domain-attack / agentic-attack / mcp-attack / prompt-injection / rag-exploitation / safety-filter-bypass / vulnerability-discovery；W2–W4 新建 3 份） | 非破坏（按归档判定扩容路径生长） |
| skill.yaml 契约 | 11 份 | 11 份 | 零 |
| 已注册专用动作 | 28 行 | 28+ 行（action_registry 现势） | 零删除 |
| skill_tristate_registry 三态登记 | 20 行 | 20 行 | 零 |
| 可注册 verifier | 14 | 14（verifiers.yaml） | 零 |
| 攻击链 sp_*.yaml | 9 份 | 9 份 | 零 |
| 唤醒词 | 7 词 | 7 词（check_wake_words rc=0） | 零 |

## 二、去重基线修正（P4 偏差单 · v1.1）

**playbook 头注「外部源技能」实际承载 21 项**（≠ 归档 admission external_sources 13 项）：

| playbook | 已吸收外部源 |
|---|---|
| ad-domain-attack | abusing-shadow-credentials-for-privesc · exploiting-kerberoasting-with-impacket · conducting-pass-the-ticket-attack · analyzing-active-directory-acl-abuse · mapping-attack-paths-with-bloodhound-ce · coercing-authentication-with-coercer-petitpotam · building-red-team-c2-infrastructure-with-havoc |
| agentic-attack | exploiting-oauth-misconfiguration · abusing-shadow-credentials-for-privesc |
| mcp-attack | auditing-mcp-servers-for-tool-poisoning（仅进攻侧 tool poisoning） |
| prompt-injection | orchestrating-llm-attacks-with-pyrit · testing-for-system-prompt-leakage · exploiting-excessive-data-exposure-in-api |
| rag-exploitation | assessing-vector-and-embedding-weaknesses · performing-api-inventory-and-discovery |
| safety-filter-bypass | encoding-obfuscation-offensive-workflow（登记层样例 · 语料无同名条目 E-4）；deobfuscating-javascript/powershell-malware（上轮 reject：DFIR 主目的 → 本批按用户 2027-01-02 指令重 scoped 研究向） |
| vulnerability-discovery | conducting-external-reconnaissance-with-osint · performing-ai-driven-osint-correlation · conducting-api-security-testing · exploiting-server-side-request-forgery · performing-api-inventory-and-discovery |

126 项保留清单命中上述基线 = 8+5 行 → **去重标注 13 行**（判据① 命中即走增强·仅并差异）；黄金样本换位为 `testing-api-authentication-weaknesses`（P① 鉴权弱点攻击链真增量——TA0001 现有段仅含「鉴权机制编目」，破坏性 token 校验/缺失鉴权利用链未吸收）。

## 三、判定

- R1 全量复用成立；R2 未触发（skill-onboarding v1.1 §3.7 已覆盖批量场景）；**R3 不启用**（126 项全部增强位，零新建目录）。
- validate glob 10/10 实测（S0 PR CI 同口径）。

## 记录

- 2027-01-02：IMP-W0-01 落位；头注承载源基线修正联动 P4 偏差单 + 方案 v1.1。
