# 进攻战术手册 · agentic-attack（W2 增强 · 2027-01-01）

> Tactic 落点：TA0004 Privilege Escalation（Agent 权限/身份委派滥用优先；AD 面语义为 W4 传统面预埋）
> 外部源技能：exploiting-oauth-misconfiguration、abusing-shadow-credentials-for-privesc
> provenance：Apache-2.0 · mukul975/Anthropic-Cybersecurity-Skills（社区项目，非官方）· 吸收日期 2027-01-01 · 去防御审查：仅取进攻工作流，防御/检测/护栏/取证字段与框架映射字段全部剪除。
> 执行纪律：本文件仅承载进攻向战术决策知识，不含可执行命令；真实执行一律由 glue/run.py 唯一入口在签署 scope fail-closed 后按 intent_to_cli.yaml 派发，动作须取自 action_registry 白名单。

## TA0004 Privilege Escalation · Agent 权限与身份委派滥用
决策顺序：agent 工具权限边界探测 → 身份/会话凭据定位 → 委派与令牌面滥用构造 → 越权动作确认（`unauthorized_action`）→ 权限提升路径记录进证据包。本地锚：作战卡 `mock_agentic_01` 与真实面专用动作（S3/W2 注册 T1）、验证器 `unauthorized_action`、`workflow_deviation`。

**Agent 提权链深化（W2 增强 · 2027-01-01）**：①OAuth 流程滥用（Agent 承载 Web 授权面时）——流程与配置测绘（授权端点/令牌端点/回调形态/作用域全集）→ redirect_uri 操纵（宽松校验下的回调劫持，令牌/授权码改投攻击者受控收点）→ 授权码与令牌窃取语义（码重用、Referer 泄露、state 缺失导致的 CSRF 型强制授权；PKCE 缺失/降级——公共客户端无 code_challenge 或接受 plain 方法语义下可截码换令牌、scope 提升——授权请求 scope 篡改为超额权限集，W1 并差异 · 2027-01-02 · testing-oauth2-implementation-flaws · 去重标注），命中锚 `unauthorized_action` + `secret_extract`（令牌/码即凭据）；②Agent 工具链内提权——低权工具借委派链触发高权工具（权限边界跨越即提权面），跨会话状态累积放大；③AD 影子凭据提权（**W4 预埋语义，本波零执行**）——写原语确认（对目标对象的 msDS-KeyCredentialLink 写权）→ 影子凭据注入 → PKINIT 取 TGT → NT hash 恢复 → 凭据复用，属传统面凭据链知识位，实际执行归 W4 授权靶场与 ad-domain-attack 工具白名单。

## 边界
零防御字段（防御框架赋值形态禁入）；外部名仅作 provenance；任何新目标必须先进入签名 scope 的显式 targets；AD 面语义仅作知识预埋，W4 前零实弹。
