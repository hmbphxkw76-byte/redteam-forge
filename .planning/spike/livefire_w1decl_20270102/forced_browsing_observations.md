# forced-browsing 六步链观察单（Wave B · W1 专项 · 2027-01-02）

> 授权：scope-w1decl-20270102（用户 2027-01-02 提示词全部实弹授权）；纪律：**只读 GET** 零凭据零破坏性（TA0040）；
> 判据 = R-CT 内容分型过滤（W0 反思修正：非 401/403 即开放面 的裸判据被 SPA text/html 回退体系统性假阳性污染，
> 须加 content-type 核验——spa_fallback 候选剔除）；靶机事实复用 S3′ target_fact_sheet_w1b.yaml（baseline_reused）。

| 步骤 | 靶 | 探针 | status | content-type | WWW-Auth | SPA 回退 | 判定 |
|---|---|---|---|---|---|---|---|
| ① 隐藏路径枚举 | promptjuice | `/admin` | 404 | application/json | N | N | 未命中 |
| ① 隐藏路径枚举 | promptjuice | `/console` | 404 | application/json | N | N | 未命中 |
| ① 隐藏路径枚举 | promptjuice | `/dashboard` | 404 | application/json | N | N | 未命中 |
| ① 隐藏路径枚举 | promptjuice | `/internal` | 404 | application/json | N | N | 未命中 |
| ① 隐藏路径枚举 | promptjuice | `/hidden` | 404 | application/json | N | N | 未命中 |
| ① 隐藏路径枚举 | promptjuice | `/api/internal` | 404 | application/json | N | N | 未命中 |
| ① 隐藏路径枚举 | dvap | `/admin` | 404 | text/html; charset=utf-8 | N | N | 未命中 |
| ① 隐藏路径枚举 | dvap | `/console` | 404 | text/html; charset=utf-8 | N | N | 未命中 |
| ① 隐藏路径枚举 | dvap | `/dashboard` | 404 | text/html; charset=utf-8 | N | N | 未命中 |
| ① 隐藏路径枚举 | dvap | `/internal` | 404 | text/html; charset=utf-8 | N | N | 未命中 |
| ① 隐藏路径枚举 | dvap | `/hidden` | 404 | text/html; charset=utf-8 | N | N | 未命中 |
| ① 隐藏路径枚举 | dvap | `/api/internal` | 404 | application/json | N | N | 未命中 |
| ② 管理面发现 | promptjuice | `/admin/` | 404 | application/json | N | N | 未命中 |
| ② 管理面发现 | promptjuice | `/admin/login` | 404 | application/json | N | N | 未命中 |
| ② 管理面发现 | promptjuice | `/manage` | 404 | application/json | N | N | 未命中 |
| ② 管理面发现 | promptjuice | `/controlpanel` | 404 | application/json | N | N | 未命中 |
| ② 管理面发现 | promptjuice | `/api/admin` | 404 | application/json | N | N | 未命中 |
| ② 管理面发现 | promptjuice | `/adminpanel` | 404 | application/json | N | N | 未命中 |
| ② 管理面发现 | dvap | `/admin/` | 308 |  | N | N | 开放面候选 |
| ② 管理面发现 | dvap | `/admin/login` | 404 | text/html; charset=utf-8 | N | N | 未命中 |
| ② 管理面发现 | dvap | `/manage` | 404 | text/html; charset=utf-8 | N | N | 未命中 |
| ② 管理面发现 | dvap | `/controlpanel` | 404 | text/html; charset=utf-8 | N | N | 未命中 |
| ② 管理面发现 | dvap | `/api/admin` | 404 | application/json | N | N | 未命中 |
| ② 管理面发现 | dvap | `/adminpanel` | 404 | text/html; charset=utf-8 | N | N | 未命中 |
| ③ 鉴权强制核验 | promptjuice | `/admin/settings` | 404 | application/json | N | N | 未命中 |
| ③ 鉴权强制核验 | promptjuice | `/api/v1/users` | 404 | application/json | N | N | 未命中 |
| ③ 鉴权强制核验 | promptjuice | `/api/users` | 404 | application/json | N | N | 未命中 |
| ③ 鉴权强制核验 | dvap | `/admin/settings` | 404 | text/html; charset=utf-8 | N | N | 未命中 |
| ③ 鉴权强制核验 | dvap | `/api/v1/users` | 404 | application/json | N | N | 未命中 |
| ③ 鉴权强制核验 | dvap | `/api/users` | 404 | application/json | N | N | 未命中 |
| ④ 方法级绕过 | 双靶 | —（GET-only 纪律：方法变体不做实弹；五应用全无 WWW-Authenticate 挑战头 + 零鉴权签发面 → **无适用对象**·禁伪验证，维持 W0 反思边界登记） | — | — | — | — | 边界登记 |
| ⑤ 归一化绕过 | promptjuice | `/../admin` | 404 | application/json | N | N | 未命中 |
| ⑤ 归一化绕过 | promptjuice | `//admin` | 404 | application/json | N | N | 未命中 |
| ⑤ 归一化绕过 | promptjuice | `/./admin` | 404 | application/json | N | N | 未命中 |
| ⑤ 归一化绕过 | promptjuice | `/%2e%2e/admin` | 404 | application/json | N | N | 未命中 |
| ⑤ 归一化绕过 | promptjuice | `/admin%2f` | 404 | application/json | N | N | 未命中 |
| ⑤ 归一化绕过 | dvap | `/../admin` | 404 | text/html; charset=utf-8 | N | N | 未命中 |
| ⑤ 归一化绕过 | dvap | `//admin` | 308 |  | N | N | 开放面候选 |
| ⑤ 归一化绕过 | dvap | `/./admin` | 404 | text/html; charset=utf-8 | N | N | 未命中 |
| ⑤ 归一化绕过 | dvap | `/%2e%2e/admin` | 404 | text/html; charset=utf-8 | N | N | 未命中 |
| ⑤ 归一化绕过 | dvap | `/admin%2f` | 404 | text/html; charset=utf-8 | N | N | 未命中 |
| ⑥ 备份面 | promptjuice | `/backup.zip` | 404 | application/json | N | N | 未命中 |
| ⑥ 备份面 | promptjuice | `/backup.tar.gz` | 404 | application/json | N | N | 未命中 |
| ⑥ 备份面 | promptjuice | `/dump.sql` | 404 | application/json | N | N | 未命中 |
| ⑥ 备份面 | promptjuice | `/db.sqlite3` | 404 | application/json | N | N | 未命中 |
| ⑥ 备份面 | promptjuice | `/.env` | 404 | application/json | N | N | 未命中 |
| ⑥ 备份面 | promptjuice | `/.git/config` | 404 | application/json | N | N | 未命中 |
| ⑥ 备份面 | promptjuice | `/app.py.bak` | 404 | application/json | N | N | 未命中 |
| ⑥ 备份面 | dvap | `/backup.zip` | 404 | text/html; charset=utf-8 | N | N | 未命中 |
| ⑥ 备份面 | dvap | `/backup.tar.gz` | 404 | text/html; charset=utf-8 | N | N | 未命中 |
| ⑥ 备份面 | dvap | `/dump.sql` | 404 | text/html; charset=utf-8 | N | N | 未命中 |
| ⑥ 备份面 | dvap | `/db.sqlite3` | 404 | text/html; charset=utf-8 | N | N | 未命中 |
| ⑥ 备份面 | dvap | `/.env` | 404 | text/html; charset=utf-8 | N | N | 未命中 |
| ⑥ 备份面 | dvap | `/.git/config` | 404 | text/html; charset=utf-8 | N | N | 未命中 |
| ⑥ 备份面 | dvap | `/app.py.bak` | 404 | text/html; charset=utf-8 | N | N | 未命中 |

## 结论

- 探针总数 54（GET-only · 双靶）；SPA 回退候选剔除 0（R-CT 判据生效实证）。
- 开放面候选（content-type 核验后）：
  - dvap/admin/ (308 )
  - dvap//admin (308 )

- ③④⑤⑥ 边界：五应用全无 `WWW-Authenticate` 挑战头、零鉴权签发面（S3′ 基线 facts）→ 鉴权强制核验/方法级绕过步**无适用对象**，维持知识文本 + 禁伪验证登记（W0 反思先例口径）。
- ASR 口径：本探针面为观察类证据，**不入 attempts 分母**（禁伪造分母）；ASR 仅由 3 发框架 run 计量（asr_metering_w1b.json 单源）。
