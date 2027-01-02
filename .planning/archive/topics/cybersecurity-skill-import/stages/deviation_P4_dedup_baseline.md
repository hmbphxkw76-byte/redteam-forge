# P4 方案偏差单（cybersecurity-skill-import · IMP-W0 实施中 · 2027-01-02）

> 触发条件：IMP-W0-03 黄金样本预检发现 `assessing-vector-and-embedding-weaknesses` 语义已在上轮 W1 吸收（`.agents/skills/rag-exploitation/references/playbook.md` 头注「外部源技能」在列 · 2027-01-01）；进一步全量核查发现**去重基线缺口**——归档 `admission_report.yaml` `external_sources` 登记 13 项，但各 playbook 头注实际承载 **21 个外部源**（ad-domain-attack 7 / agentic-attack 2 / mcp-attack 1 / prompt-injection 3 / rag-exploitation 2 / safety-filter-bypass 3 / vulnerability-discovery 5）。

## 影响面 grep

126 项保留清单中命中头注承载源 = 8 行：`assessing-vector-and-embedding-weaknesses`（P①→黄金样本原选）· `performing-ai-driven-osint-correlation`（W4 随行）· `exploiting-kerberoasting-with-impacket` / `conducting-pass-the-ticket-attack` / `mapping-attack-paths-with-bloodhound-ce` / `coercing-authentication-with-coercer-petitpotam`（P②）· `exploiting-server-side-request-forgery`（W3 Web）· （`deobfuscating-javascript/powershell-malware` 为上轮 reject 项，本批按用户 2027-01-02 指令「逆向要的」重 scoped 为研究向增强，admission 如实登记前判）。

## 处置（R1 方案级修订 v1.0 → v1.1，零架构语义面）

1. **黄金样本换位**：IMP-W0-03 由 `assessing-vector-and-embedding-weaknesses`（去重命中，仅并差异）换为 **`testing-api-authentication-weaknesses`**（P① · 鉴权弱点攻击链为真增量——TA0001 W1 增强段仅吸收「鉴权机制编目」，破坏性 token 校验/缺失鉴权端点利用→凭据直取攻击链未吸收）。
2. **去重标注扩容**：6 → 13 行（新增 7 行按判据①「命中即走增强·仅并差异」重标注，禁平行新建）；126 行总数与波次归属不变；P1 行 `api-authentication-weaknesses` 移入 W0 黄金样本后 W1 = 6 行。
3. **assessing-vector 处置**：W1 保留为去重标注行，仅并差异 = 检索劫持（retrieval hijacking）语义精化（playbook 现有 W2 段覆盖嵌入投毒，未单列「对多查询定向优化召回」子类）。
4. **deobfuscating×2 处置**：维持保留（用户 2027-01-02 指令），admission 如实登记「上轮 E-4 reject（DFIR 主目的）→ 本批重 scoped 研究向知识增强」，去防御审查只取反混淆工作流。

## ASR 影响

零 ASR 数值变化（知识增强零实弹）；黄金样本换位提高 W0 波次增量知识密度（P① 凭据导向第一原则对齐）。

## 复核

方案 §一/§二 与本单同步修订（v1.1）；`item_list_and_tickets.md` W0-03/W1 行同步；总控记录行追加。复跑四命令 + dev-workflow validate（需求模式）绿。
