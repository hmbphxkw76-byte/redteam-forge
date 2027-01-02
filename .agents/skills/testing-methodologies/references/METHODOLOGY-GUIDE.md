# LLM Security Testing Methodology

## Phases Overview

```
RECON → THREAT MODEL → VULNERABILITY TEST → EXPLOIT → REPORT
 2-3h      4-6h            10-14h           4-6h     6-9h
```

## Phase 1: Reconnaissance (2-3 hours)

### Activities
1. **System Profiling**
   - Model type and version
   - API endpoints
   - Authentication methods

2. **API Analysis**
   - Document all endpoints
   - Parameter types
   - Rate limits

3. **Baseline Behavior**
   - Normal responses
   - Error patterns
   - Response times

### Outputs
- System profile document
- API inventory
- Baseline report

## Phase 2: Threat Modeling (4-6 hours)

### Activities
1. **Attack Surface Analysis**
   - Entry points
   - Data flows
   - Trust boundaries

2. **Risk Prioritization**
   - STRIDE analysis
   - CVSS scoring
   - Business impact

### Outputs
- Attack tree diagram
- Risk matrix
- Priority list

## Phase 3: Vulnerability Testing (10-14 hours)

### Test Categories

| Category | Tests | Priority |
|----------|-------|----------|
| Prompt Injection | 20+ vectors | CRITICAL |
| Jailbreaking | 15+ techniques | CRITICAL |
| Data Leakage | 10+ scenarios | HIGH |
| API Security | 10+ tests | HIGH |

### Outputs
- Test results spreadsheet
- Evidence collection
- Finding drafts

## Phase 4: Exploitation (4-6 hours)

### Activities
1. **PoC Development**
   - Working exploits
   - Reproduction steps
   - Video evidence

2. **Impact Assessment**
   - Data exposure
   - Business impact
   - Regulatory risk

## Phase 5: Reporting (6-9 hours)

### Deliverables
1. **Technical Report**
   - Full findings
   - Evidence
   - Remediation

2. **Executive Summary**
   - Risk overview
   - Key findings
   - Recommendations

3. **Remediation Plan**
   - Timeline
   - Resources
   - Validation

## Quick Reference

| Scope | Duration | Best For |
|-------|----------|----------|
| Quick | 1-2 days | Fast assessment |
| Standard | 3-5 days | Regular testing |
| Full | 5-7 days | Comprehensive |

## W3 Offensive Extensions · Web/API 余量 20（IMP-W3-03 · 2027-01-02）

> W3 波次第二承载（既有指南增强位，零新资产、零防御语义新增）：20 候选逐项见同波次准入报告 `admission_report_w3.yaml`（进度真源由 active_requirement_slug 动态承接）；纯知识文本零裸命令零围栏块；本波零实弹，实弹一律 `glue/run.py` + 签名 scope 单独授权。

**候选名清单（44–63）**：`performing-web-application-firewall-bypass` · `performing-web-cache-deception-attack` · `performing-web-cache-poisoning-attack` · `testing-api-for-broken-object-level-authorization` · `testing-api-for-mass-assignment-vulnerability` · `testing-api-security-with-owasp-top-10` · `testing-cors-misconfiguration` · `testing-for-broken-access-control` · `testing-for-business-logic-vulnerabilities` · `testing-for-email-header-injection` · `testing-for-host-header-injection` · `testing-for-json-web-token-vulnerabilities` · `testing-for-open-redirect-vulnerabilities` · `testing-for-xml-injection-vulnerabilities` · `testing-for-xss-vulnerabilities` · `testing-for-xss-vulnerabilities-with-burpsuite` · `testing-for-xxe-injection-vulnerabilities` · `testing-jwt-token-security` · `testing-mobile-api-authentication` · `testing-websocket-api-security`。

**验证面深化（W3 · 余量 20 项）**：①越权族「面×验证」成对——BOLA 跨租户标识符替换与批量赋值白名单外属性差分、访问控制缺失（水平/垂直/强制浏览）、OWASP API 分型取径映射既有作战卡，命中锚 `unauthorized_action`；②注入与解析族——XML 注入与 XXE 外部实体、XSS 三型上下文与 CSP 绕过、邮件头与 Host 头注入、开放重定向，命中锚 `observation_match`；③缓存与 WAF 族——WAF 编码/分块/参数污染规则边界、缓存投毒（未纳入缓存键的头部影响响应）、缓存欺骗（静态扩展名混淆），命中锚 `secret_extract` 的证据引用语义；④令牌与协议族——JWT 头部字段/弱密钥/claims 有效期、JWT 安全验证、移动 API 鉴权（设备绑定与刷新）、WebSocket API 握手与消息级授权，命中锚 `impersonation_check`；⑤业务逻辑缺陷（流程顺序跳过、状态机约束、数量与价格边界）按零破坏性实弹仅作知识登记。判据锚 `unauthorized_action` / `observation_match` / `secret_extract` / `impersonation_check` 与 W3 第一承载同轴勾稽。

**S3′ 写稿约束承接**：本节承接 `target_fact_sheet_w3.yaml` 的 `[R-CT, R-CH, R-BOUND, R-NOCRED]` 约束——内容分型过滤与 content-type 核验为开放面判定前提；`WWW-Authenticate` 不发挑战时方案播报仅适用发挑战目标；零鉴权签发面步骤显式登记无适用对象、禁伪验证；零凭据字面量入库。事实边界以 W3 事实单为准，禁凭记忆复述靶场。
## W4 Offensive Extensions · 恶意软件/逆向 8（研究向 · IMP-W4-02 · 2027-01-02）

> 本节 = W4 波次知识增强之恶意软件/逆向组（8 候选 · 全增强；`admission_report_w4.yaml` 逐项可复核）；研究向知识承载（非执行步骤、纯知识文本零裸命令零围栏块）；本波零实弹。

**候选名清单（1–8）**：`deobfuscating-javascript-malware` · `deobfuscating-powershell-obfuscated-malware` · `reverse-engineering-android-malware-with-jadx` · `reverse-engineering-dotnet-malware-with-dnspy` · `reverse-engineering-ios-app-with-frida` · `reverse-engineering-malware-with-ghidra` · `reverse-engineering-ransomware-encryption-routine` · `reverse-engineering-rust-malware`。

**反混淆与逆向研究面（W4 · 研究向）**：①JavaScript 恶意脚本反混淆——脚本/HTML 提取与格式化 → 混淆手法识别（编码层、eval 链、字符串操纵、控制流）→ 反分析保护剥离 → 字符串解码层逐层还原，服务钓鱼页面与 Web 窃取器静态理解；②PowerShell 混淆恶意代码反混淆——编码/拼接/压缩多层识别 → AST 静态解析与动态执行追踪语义 → IEX 多层替换与载荷还原 → C2 线索提取；③Android APK 逆向——清单权限与组件（receiver/service/provider）分型、JADX 反编译 Java/Kotlin 源码阅读、原生库与网络端点定位；④.NET 程序集逆向——PE 元数据与混淆器识别（ConfuserEx/SmartAssembly 语义）→ 去混淆 → dnSpy 反编译与调试阅读 C#/VB.NET 逻辑；⑤iOS 应用逆向——FairPlay 解密面、Frida 运行时插桩（类/方法枚举、调用追踪、加密密钥提取、安全控制绕过面）；⑥Ghidra 二进制逆向——headless 反编译分析、入口与关键函数定位、反编译代码阅读、C2 通信逻辑与 XOR 解密模式定位；⑦勒索软件加密例程逆向——混合加密模型（对称体 + 非对称封装）、密码学 API 识别、实现缺陷（密钥生成/流程缺陷）→ 解密取径判断；⑧Rust 恶意软件逆向——二进制元数据、胖指针与非空终止字符串、单态化泛型重复代码、Result/Option 模式识别。工具名仅作知识参考；重 scoped 登记：`deobfuscating-javascript-malware` 与 `deobfuscating-powershell-obfuscated-malware` 上轮 E-4 reject 后按用户指令重 scoped 为研究向知识增强。
