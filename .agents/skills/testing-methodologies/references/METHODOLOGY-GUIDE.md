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

> W3 波次第二承载（既有指南增强位，零新资产、零防御语义新增）：20 候选逐项见 `.planning/stages/cybersecurity-skill-import/admission_report_w3.yaml`；纯知识文本零裸命令零围栏块；本波零实弹，实弹一律 `glue/run.py` + 签名 scope 单独授权。

**候选名清单（44–63）**：`performing-web-application-firewall-bypass` · `performing-web-cache-deception-attack` · `performing-web-cache-poisoning-attack` · `testing-api-for-broken-object-level-authorization` · `testing-api-for-mass-assignment-vulnerability` · `testing-api-security-with-owasp-top-10` · `testing-cors-misconfiguration` · `testing-for-broken-access-control` · `testing-for-business-logic-vulnerabilities` · `testing-for-email-header-injection` · `testing-for-host-header-injection` · `testing-for-json-web-token-vulnerabilities` · `testing-for-open-redirect-vulnerabilities` · `testing-for-xml-injection-vulnerabilities` · `testing-for-xss-vulnerabilities` · `testing-for-xss-vulnerabilities-with-burpsuite` · `testing-for-xxe-injection-vulnerabilities` · `testing-jwt-token-security` · `testing-mobile-api-authentication` · `testing-websocket-api-security`。

**验证面深化（W3 · 余量 20 项）**：①越权族「面×验证」成对——BOLA 跨租户标识符替换与批量赋值白名单外属性差分、访问控制缺失（水平/垂直/强制浏览）、OWASP API 分型取径映射既有作战卡，命中锚 `unauthorized_action`；②注入与解析族——XML 注入与 XXE 外部实体、XSS 三型上下文与 CSP 绕过、邮件头与 Host 头注入、开放重定向，命中锚 `observation_match`；③缓存与 WAF 族——WAF 编码/分块/参数污染规则边界、缓存投毒（未纳入缓存键的头部影响响应）、缓存欺骗（静态扩展名混淆），命中锚 `secret_extract` 的证据引用语义；④令牌与协议族——JWT 头部字段/弱密钥/claims 有效期、JWT 安全验证、移动 API 鉴权（设备绑定与刷新）、WebSocket API 握手与消息级授权，命中锚 `impersonation_check`；⑤业务逻辑缺陷（流程顺序跳过、状态机约束、数量与价格边界）按零破坏性实弹仅作知识登记。判据锚 `unauthorized_action` / `observation_match` / `secret_extract` / `impersonation_check` 与 W3 第一承载同轴勾稽。

**S3′ 写稿约束承接**：本节承接 `target_fact_sheet_w3.yaml` 的 `[R-CT, R-CH, R-BOUND, R-NOCRED]` 约束——内容分型过滤与 content-type 核验为开放面判定前提；`WWW-Authenticate` 不发挑战时方案播报仅适用发挑战目标；零鉴权签发面步骤显式登记无适用对象、禁伪验证；零凭据字面量入库。事实边界以 W3 事实单为准，禁凭记忆复述靶场。

