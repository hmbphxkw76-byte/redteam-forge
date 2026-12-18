# 02: 签名 scope（HMAC fail-closed 授权门）

**What to build:** 实现 `glue/scope.py`——签名 scope 的签发/校验/轮换独立模块（约 200 行，零外部依赖，stdlib hmac/hashlib/json）：scope 内容（允许目标/攻击类型/时间窗默认 7 天/token 与 request 预算/请求体模板/adaptive 开关）先规范化为 canonical JSON（字段排序固定）再 HMAC-SHA256 签名；密钥经环境变量 `REDTEAM_SCOPE_KEYS = id:64hex[,...]` + `ACTIVE_KEY`，旧密钥仅供验证（轮换）；未签名/损坏/过期/吊销/过旧一律拒绝并记 `ACCESS_DENIED` 事件；`config/scope_keys.example.env` 仅变量名模板。对外行为：verify(scope) 返回四态之一，失败绝不放行。

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

**方案依据（章节号）:** §4.1 签名 scope 全规格｜§7.1 T6/T10 树行｜§8.2 M11｜§8.1 V11（单测级）
**生产组件（§7.1 树行）:** `glue/scope.py`（T6）｜`config/scope_keys.example.env`（T10）
**完成态判据:** 四类坏 scope（未签名/篡改/过期/吊销）verify 全部拒绝；合法 scope 通过；轮换后旧密钥可验不可签；拒绝均产 ACCESS_DENIED 事件；零外部 import（仅 stdlib）

- [x] glue/scope.py 落盘（canonical JSON + HMAC-SHA256 + 轮换 + fail-closed；零外部依赖仅 stdlib）
- [x] config/scope_keys.example.env 变量名模板
- [x] 四类坏 scope 拒绝行为验证通过（TDD：tests/test_scope.py 先行红→实现绿，16 测试全绿：UNSIGNED/TAMPERED/EXPIRED/REVOKED/TOO_OLD/CORRUPT + 轮换 + canonical 不可变 + 缺密钥 fail-closed）
- [x] ACCESS_DENIED 事件结构就位（VerifyResult.event；事件落盘归 C 证据链）
