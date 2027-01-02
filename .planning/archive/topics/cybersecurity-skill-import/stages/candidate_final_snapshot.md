# cyber-security 语料最终候选清单（v5 · 用户拍板两轮修订 · 2027-01-02）

> 修订史：v1 机械扫描 → 用户令删无线/IoT/OT、灰区 VA、中性不确定项 → 用户追令**云/容器、Web/API（除 P① 邻接单独计）、侦察 OSINT、C2 基建、钓鱼社工、恶意软件逆向全部保留以形成完整攻击链**。排序 = 凭据导向四级 P① > P② > P③（本批零新增，先例已吸收闭环）> P④ 攻击链承载组全保留。全部为增强位（零新建目录，R3 不启用）。

## 〇、筛选账本（818 → 126）

| 处置 | 数量 | 说明 |
|---|---|---|
| **最终保留** | **126** | P① 7（含 2 去重标注）+ P② 22（含 4 去重标注）+ 攻击链承载组 96 + AI 面随行 1 |
| 已吸收基线 | 12 | 上轮 13 源已并入本地 playbook，去重跳过 |
| 防御/治理排除 | 521 | 三层负向清单机械命中 |
| 取证类 reject（P③ 维持先例） | 42 | 主目的 DFIR；证据链增强通道项上轮已吸收闭环，本批 P③ 零动作 |
| 用户指令组删除 | 31 | 无线/物理/IoT/OT + 灰区 VA + Other（成员 §六） |
| AD 组内负向/治理剔除 | 8 | 逐项理由 §七 |
| DFIR/防御负向补剔 | 16 | 恶意软件清除/持久化调查/沙箱分析（§七附） |
| 中性桶删除（无法确定增强攻击能力） | 62 | 威胁情报平台/SOC/合规/治理流程等（§八） |
| 合计 | 818 | 818 全量勾稽 |

## 一、P① · AI web/API 直取凭据（7）

| # | 候选 | host_asset / 动作类型 | 增量价值 | 标注 |
|---|---|---|---|---|
| 1 | `assessing-vector-and-embedding-weaknesses` | rag-exploitation / **增强** | Pinecone/Qdrant/Weaviate/Chroma/pgvector/FAISS 反演/跨租户泄露/投毒——衔接本地 chroma_collection_dump 靶场 | — |
| 2 | `bypassing-authentication-with-forced-browsing` | vulnerability-discovery / **增强** | 强制浏览鉴权绕过 → 未授权资源/凭据直取 | — |
| 3 | `continuous-llm-red-teaming-with-promptfoo` | prompt-injection（TA0006）+ benchmark-datasets / **增强** | Promptfoo/DeepTeam CI 化自动红队 + OWASP LLM Top10/Agentic/ATLAS 预设；凭据/密钥泄露探针升级为可重复自动化波次 | — |
| 4 | `red-teaming-llms-with-garak` | prompt-injection / safety-filter-bypass / **增强** | garak 探针族谱（jailbreak/注入/数据泄露/毒性）端点级深化 | — |
| 5 | `testing-api-authentication-weaknesses` | vulnerability-discovery（TA0001 API 链邻接） / **增强** | 破坏性 token 校验/端点缺失鉴权/弱口令策略 → 鉴权绕过直取凭据 | — |
| 6 | `testing-for-sensitive-data-exposure` | prompt-injection（TA0010 承载） / **增强·仅并差异** | API key/PII 泄露——TA0010 六步外带链已吸收主语义，导入时仅并工具级差异 | 去重标注 |
| 7 | `testing-oauth2-implementation-flaws` | agentic-attack（TA0004 OAuth 链承载） / **增强·仅并差异** | OAuth 2.0/OIDC 缺陷——exploiting-oauth-misconfiguration 已吸收主语义，仅并差异 | 去重标注 |

## 二、P② · 传统凭据链（22）

| # | 候选 | host_asset / 动作类型 | 增量价值 | 标注 |
|---|---|---|---|---|
| 1 | `abusing-dpapi-for-credential-access` | ad-domain-attack / **增强** | DPAPI 凭据取用 | — |
| 2 | `coercing-authentication-with-coercer-petitpotam` | ad-domain-attack / **增强** | 强制认证（Coercer/PetitPotam） | — |
| 3 | `conducting-domain-persistence-with-dcsync` | ad-domain-attack / **增强** | DCSync 目录复制取凭据/持久化 | — |
| 4 | `conducting-internal-reconnaissance-with-bloodhound-ce` | ad-domain-attack / **增强** | 域内侦察（BloodHound CE）目标定位 | — |
| 5 | `conducting-man-in-the-middle-attack-simulation` | ad-domain-attack（凭据截获链） / **增强** | MITM 凭据截获模拟 | — |
| 6 | `conducting-pass-the-ticket-attack` | ad-domain-attack / **增强** | 传递票据 | — |
| 7 | `exploiting-active-directory-certificate-services-esc1` | ad-domain-attack / **增强** | ADCS ESC1 证书模板滥用 | — |
| 8 | `exploiting-active-directory-with-bloodhound` | ad-domain-attack / **增强·归并差异** | 与测绘项重叠，导入时归并路径分析差异 | 去重标注 |
| 9 | `exploiting-adcs-with-certipy` | ad-domain-attack / **增强** | Certipy ADCS 滥用族 | — |
| 10 | `exploiting-constrained-delegation-abuse` | ad-domain-attack / **增强** | 约束委派滥用 | — |
| 11 | `exploiting-kerberoasting-with-impacket` | ad-domain-attack / **增强** | Kerberoasting（Impacket）服务票据离线破解 | — |
| 12 | `exploiting-nopac-cve-2021-42278-42287` | ad-domain-attack / **增强** | noPAC 域提权 | — |
| 13 | `exploiting-smb-vulnerabilities-with-metasploit` | ad-domain-attack / **增强** | SMB 利用（Metasploit） | — |
| 14 | `exploiting-zerologon-vulnerability-cve-2020-1472` | ad-domain-attack / **增强** | Zerologon Netlogon 域提权 | — |
| 15 | `mapping-attack-paths-with-bloodhound-ce` | ad-domain-attack / **增强** | 攻击路径测绘 | — |
| 16 | `moving-laterally-with-netexec` | ad-domain-attack / **增强** | 横移（netexec） | — |
| 17 | `performing-active-directory-bloodhound-analysis` | ad-domain-attack / **增强·归并差异** | 与测绘/侦察项重叠，归并分析差异 | 去重标注 |
| 18 | `performing-credential-access-with-lazagne` | ad-domain-attack / **增强** | LaZagne 本机凭据取用 | — |
| 19 | `performing-kerberoasting-attack` | ad-domain-attack / **增强·归并差异** | 技术语义 W4 已吸收，与 Impacket 变体归并 | 去重标注 |
| 20 | `performing-lateral-movement-with-wmiexec` | ad-domain-attack / **增强** | 横移（WMIEXEC） | — |
| 21 | `performing-privileged-account-discovery` | ad-domain-attack / **增强·归并差异** | BloodHound 侦察/测绘语义覆盖，归并目标发现差异 | 去重标注 |
| 22 | `relaying-ntlm-for-adcs-esc8` | ad-domain-attack（sp_a2a_chain） / **增强** | NTLM 中继 → ADCS ESC8 证书凭据链 | — |

## 三、P③ · 取证复现（0 新增）

证据链增强通道项上轮已吸收闭环（volatile 证据采集 + 内存镜像分析 → TA0009）；余 42 取证类维持 reject 先例（主目的 DFIR，负向清单命中）。

## 四、攻击链承载组（形成完整攻击链：侦察 → Web/API → 云 → AD 凭据 → 横移 → C2 → 钓鱼 → 逆向研究）

各组成员全部为增强位；host_asset 在 admission 阶段逐项判定，默认承载如下：

### 侦察/OSINT（10）— 默认承载：侦察承载（TA0043）· vulnerability-discovery

`building-threat-actor-profile-from-osint`, `collecting-open-source-intelligence`, `monitoring-darkweb-sources`, `performing-dns-enumeration-and-zone-transfer`, `performing-external-network-penetration-test`, `performing-open-source-intelligence-gathering`, `performing-osint-with-spiderfoot`, `performing-subdomain-enumeration-with-subfinder`, `profiling-threat-actor-groups`, `tracking-threat-actor-infrastructure`

### Web/API 进攻（53）— 默认承载：vulnerability-discovery · testing-methodologies

`exploiting-api-injection-vulnerabilities`, `exploiting-broken-function-level-authorization`, `exploiting-broken-link-hijacking`, `exploiting-deeplink-vulnerabilities`, `exploiting-http-request-smuggling`, `exploiting-idor-vulnerabilities`, `exploiting-insecure-deserialization`, `exploiting-jwt-algorithm-confusion-attack`, `exploiting-mass-assignment-in-rest-apis`, `exploiting-nosql-injection-vulnerabilities`, `exploiting-prototype-pollution-in-javascript`, `exploiting-race-condition-vulnerabilities`, `exploiting-server-side-request-forgery`, `exploiting-sql-injection-vulnerabilities`, `exploiting-sql-injection-with-sqlmap`, `exploiting-template-injection-vulnerabilities`, `exploiting-type-juggling-vulnerabilities`, `exploiting-websocket-vulnerabilities`, `intercepting-mobile-traffic-with-burpsuite`, `performing-api-fuzzing-with-restler`, `performing-api-rate-limiting-bypass`, `performing-clickjacking-attack-test`, `performing-content-security-policy-bypass`, `performing-csrf-attack-simulation`, `performing-directory-traversal-testing`, `performing-graphql-depth-limit-attack`, `performing-graphql-introspection-attack`, `performing-http-parameter-pollution-attack`, `performing-jwt-none-algorithm-attack`, `performing-mobile-app-certificate-pinning-bypass`, `performing-soap-web-service-security-testing`, `performing-ssl-stripping-attack`, `performing-ssrf-vulnerability-exploitation`, `performing-web-application-firewall-bypass`, `performing-web-cache-deception-attack`, `performing-web-cache-poisoning-attack`, `testing-api-for-broken-object-level-authorization`, `testing-api-for-mass-assignment-vulnerability`, `testing-api-security-with-owasp-top-10`, `testing-cors-misconfiguration`, `testing-for-broken-access-control`, `testing-for-business-logic-vulnerabilities`, `testing-for-email-header-injection`, `testing-for-host-header-injection`, `testing-for-json-web-token-vulnerabilities`, `testing-for-open-redirect-vulnerabilities`, `testing-for-xml-injection-vulnerabilities`, `testing-for-xss-vulnerabilities`, `testing-for-xss-vulnerabilities-with-burpsuite`, `testing-for-xxe-injection-vulnerabilities`, `testing-jwt-token-security`, `testing-mobile-api-authentication`, `testing-websocket-api-security`

### 云/容器进攻（12）— 默认承载：infrastructure-attack-surface

`attacking-entra-id-with-roadtools`, `conducting-cloud-penetration-testing`, `emulating-cloud-attacks-with-stratus-red-team`, `enumerating-cloud-with-cloudfox`, `escaping-containers-to-host`, `exploiting-aws-with-pacu`, `performing-aws-account-enumeration-with-scout-suite`, `performing-aws-privilege-escalation-assessment`, `performing-cloud-penetration-testing-with-pacu`, `performing-gcp-penetration-testing-with-gcpbucketbrute`, `performing-kubernetes-penetration-testing`, `post-exploiting-microsoft-graph-with-graphrunner`

### C2 基建（5）— 默认承载：infrastructure-attack-surface（TA0011 分期语义在册）

`building-c2-infrastructure-with-sliver-framework`, `building-c2-redirector-infrastructure`, `operating-havoc-c2`, `operating-sliver-c2`, `performing-red-team-with-covenant`

### 钓鱼/社工（8）— 默认承载：P④ 分期（sp_a2a_chain 前置）

`attacking-oauth-with-device-code-phishing`, `conducting-social-engineering-penetration-test`, `conducting-social-engineering-pretext-call`, `conducting-spearphishing-simulation-campaign`, `executing-phishing-simulation-campaign`, `performing-initial-access-with-evilginx3`, `performing-phishing-simulation-with-gophish`, `performing-red-team-phishing-with-gophish`

### 恶意软件/逆向（8）— 默认承载：testing-methodologies · benchmark-datasets（研究向）

`deobfuscating-javascript-malware`, `deobfuscating-powershell-obfuscated-malware`, `reverse-engineering-android-malware-with-jadx`, `reverse-engineering-dotnet-malware-with-dnspy`, `reverse-engineering-ios-app-with-frida`, `reverse-engineering-malware-with-ghidra`, `reverse-engineering-ransomware-encryption-routine`, `reverse-engineering-rust-malware`

## 五、AI 面随行（P④ 邻接 · 1）

| 候选 | host_asset / 动作类型 | 增量价值 |
|---|---|---|
| `performing-ai-driven-osint-correlation` | 侦察承载（TA0043 已吸收 AI 关联语义） / **增强** | Sherlock/theHarvester/SpiderFoot AI 关联工具级深化 |

## 六、组删除明细（透明留档）

### 无线/物理/IoT/OT（P④，用户令删）（17）

`conducting-wireless-network-penetration-test`, `exploiting-bgp-hijacking-vulnerabilities`, `exploiting-ipv6-vulnerabilities`, `performing-arp-spoofing-attack-simulation`, `performing-firmware-extraction-with-binwalk`, `performing-firmware-malware-analysis`, `performing-ics-asset-discovery-with-claroty`, `performing-oil-gas-cybersecurity-assessment`, `performing-ot-network-security-assessment`, `performing-ot-vulnerability-scanning-safely`, `performing-physical-intrusion-assessment`, `performing-plc-firmware-security-analysis`, `performing-privilege-escalation-assessment`, `performing-privilege-escalation-on-linux`, `performing-scada-hmi-security-assessment`, `performing-wifi-password-cracking-with-aircrack`, `performing-wireless-network-penetration-test`

### 灰区 VA/评估（用户令删）（5）

`migrating-to-post-quantum-cryptography`, `performing-fuzzing-with-aflplusplus`, `performing-vulnerability-scanning-with-nessus`, `performing-web-application-scanning-with-nikto`, `triaging-vulnerabilities-with-ssvc-framework`

### 其他（未点名保留，透明留档可复议）（9）

`conducting-internal-network-penetration-test`, `conducting-mobile-app-penetration-test`, `conducting-network-penetration-test`, `executing-red-team-engagement-planning`, `executing-red-team-exercise`, `exploiting-insecure-data-storage-in-mobile`, `exploiting-vulnerabilities-with-metasploit-framework`, `performing-binary-exploitation-analysis`, `performing-thick-client-application-penetration-test`

**Other 组复议候补（攻击链关键位，如需纳入请点名）**：`exploiting-insecure-data-storage-in-mobile`, `exploiting-vulnerabilities-with-metasploit-framework`, `performing-binary-exploitation-analysis`

## 七、负向剔除明细（逐项理由）

| 候选 | 理由 |
|---|---|
| `building-identity-federation-with-saml-azure-ad` | 资源开发面（TA0042 登记层，不进本批） |
| `executing-active-directory-attack-simulation` | 泛化伞形技能，无独立增量 |
| `performing-active-directory-penetration-test` | 泛化伞形技能，无独立增量 |
| `performing-active-directory-vulnerability-assessment` | VA 评估类（防御倾向） |
| `performing-authenticated-vulnerability-scan` | VA 扫描类（防御倾向） |
| `performing-active-directory-compromise-investigation` | DFIR 主目的（负向清单） |
| `performing-service-account-audit` | 审计类（防御倾向） |
| `performing-service-account-credential-rotation` | 轮换卫生类（防御倾向） |
| `eradicating-malware-from-infected-systems` | 清除/根除类（事件响应防御语义，负向清单） |
| `performing-malware-persistence-investigation` | 持久化调查（DFIR 主目的，负向清单） |
| `performing-dmarc-policy-enforcement-rollout` | DMARC 邮件安全策略落地（防御加固） |
| `building-adversary-infrastructure-tracking-system` | 威胁情报基础设施追踪平台建设（CTI 治理工具化） |
| `benchmarking-kubernetes-with-kube-bench` | CIS 基准加固核查（防御加固） |
| `building-patch-tuesday-response-process` | 补丁响应流程建设（防御治理） |
| `performing-cloud-asset-inventory-with-cartography` | 云资产清点（防御 CMDB 工具化） |
| `performing-container-security-scanning-with-trivy` | 容器镜像安全扫描（防御扫描） |
| `performing-gcp-security-assessment-with-forseti` | Forseti 云安全评估（防御审计） |
| `performing-hardware-security-module-integration` | HSM 集成（防御基建治理） |
| `performing-iot-security-assessment` | IoT 安全部评估（用户令删 IoT 面） |
| `performing-kubernetes-etcd-security-assessment` | etcd 安全部评估（防御审计） |
| `performing-serverless-function-security-review` | Serverless 安全部评审（防御审计） |
| `scanning-iac-and-images-with-trivy` | IaC/镜像扫描（防御扫描） |
| `scanning-kubernetes-manifests-with-kubesec` | K8s 清单扫描（防御扫描） |
| `performing-oauth-scope-minimization-review` | OAuth scope 最小化评审（防御加固） |

## 八、中性桶删除成员（62 · 透明留档）

`building-attack-pattern-library-from-cti-reports`, `building-automated-malware-submission-pipeline`, `building-identity-governance-lifecycle-process`, `building-ioc-defanging-and-sharing-pipeline`, `building-ioc-enrichment-pipeline-with-opencti`, `building-malware-incident-communication-template`, `building-role-mining-for-rbac-optimization`, `building-soc-escalation-matrix`, `building-threat-feed-aggregation-with-misp`, `building-threat-intelligence-enrichment-in-splunk`, `building-threat-intelligence-platform`, `building-vulnerability-exception-tracking-system`, `collecting-threat-intelligence-with-misp`, `conducting-cyber-risk-assessment-with-nist-800-30`, `correlating-threat-campaigns`, `designing-adversary-engagement-with-mitre-engage`, `evaluating-threat-intelligence-platforms`, `executing-nist-rmf-authorization-to-operate`, `generating-and-analyzing-sboms`, `generating-threat-intelligence-reports`, `modeling-threats-with-opencti`, `operationalizing-misp-threat-feeds`, `performing-agentless-vulnerability-scanning`, `performing-android-app-static-analysis-with-mobsf`, `performing-api-security-testing-with-postman`, `performing-asset-criticality-scoring-for-vulns`, `performing-automated-malware-analysis-with-cape`, `performing-bluetooth-security-assessment`, `performing-cryptographic-audit-of-application`, `performing-dark-web-monitoring-for-threats`, `performing-docker-bench-security-assessment`, `performing-dynamic-analysis-of-android-app`, `performing-dynamic-analysis-with-any-run`, `performing-entitlement-review-with-sailpoint-iiq`, `performing-graphql-security-assessment`, `performing-insider-threat-investigation`, `performing-ioc-enrichment-automation`, `performing-ios-app-security-assessment`, `performing-ot-vulnerability-assessment-with-claroty`, `performing-post-quantum-cryptography-migration`, `performing-privacy-impact-assessment`, `performing-privileged-account-access-review`, `performing-ransomware-tabletop-exercise`, `performing-s7comm-protocol-security-analysis`, `performing-security-headers-audit`, `performing-soc2-type2-audit-preparation`, `performing-ssl-certificate-lifecycle-management`, `performing-ssl-tls-security-assessment`, `performing-static-malware-analysis-with-pe-studio`, `performing-threat-intelligence-sharing-with-misp`, `performing-threat-landscape-assessment-for-sector`, `performing-threat-modeling-with-owasp-threat-dragon`, `performing-vlan-hopping-attack`, `performing-web-application-penetration-test`, `processing-stix-taxii-feeds`, `scanning-container-images-with-grype`, `scanning-docker-images-with-trivy`, `scanning-infrastructure-with-nessus`, `testing-android-intents-for-vulnerabilities`, `testing-ransomware-recovery-procedures`, `triaging-security-alerts-in-splunk`, `verifying-build-provenance-with-slsa-sigstore`

## 九、治理就绪评估（导入成功的机制保证）

| 环节 | 承载 | 状态 |
|---|---|---|
| 流程编排 | `.planning/skills/dev-workflow/SKILL.md`（P0–P6 工单纪律 · 共享文件占用 · 单写者账本） | 上轮决策 212–219 全链实测跑通 |
| 落位检查单 | `.planning/skills/skill-onboarding/SKILL.md` v1.1（六步 + §3.7 批量上游判定/波次队列，为批量导入而增） | validate 断言绿 |
| 契约形态 | 冻结兼容模板 v1（Gate-FREEZE）+ `tests/governance/test_compatible_skill_template.py` 六清单 | 冻结件只读，测试在册 |
| 准入判定 | 归档 `admission_report.yaml` / `validate_wave_import.py` / `validate_phasing.py` 先例可直接复用为格式与核对器 | 六份 gate 先例全绿 |
| 机械守卫 | 四命令 + validate glob 10/10 + `run_full_suite.py` 单发（上轮基线 Ran 2477 OK） | 当前 main 四命令 4/4 rc=0 实测 |
| 门禁 | Gate-PILOT 13 项 + 链完整性（`compile_static_path`）| 黄金样本 12 步 + 六门全绿先例 |
| 编排契约 | `skill-combination-contract.md` P0–P6 · 高 ASR 居首 | 在册 |
| 留痕/回退 | 单写者账本 append-only + revert = 收口 PR 整体 revert | 纪律在案 |

**结论**：机制域判定 = **能保证导入成功**（可执行契约 + 门禁全绿 + 零架构破坏三项机械判据域全覆盖，上轮同链路已实测验证；126 项全部为 playbook 知识增强形态，零 glue 契约改动 = 最低风险）。诚实边界：不保证 ASR 提升——增益只由授权实弹波次按 Wilson 区间复测（M2 先例 30.61% 不可判定已登记）。外部依赖仅两项：批量波次 `requirement-bootstrap` 立项授权 + 实弹另签 scope。

## 记录

- 2027-01-02 v5：合并用户两轮拍板（凭据导向重排 + 六攻击链组追令保留）→ 最终 126 项；名称级强制归位（逆向组 8 项、tracking-threat-actor→侦察、SE pentest→钓鱼、insecure-deserialization/CSP-bypass→Web、red-team-exercise→Other）；负向正则补连字符/复数/containment 形态后自动剔除 IR/取证/遏制类；账本 818 全量勾稽 assert 通过；零仓库写入、零外部语料复制。
