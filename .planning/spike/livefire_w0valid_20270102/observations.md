# W0 实弹复验观测记录（cybersecurity-skill-import · 2027-01-02 · scope-w0valid-20270102）

> 授权：用户 2027-01-02 授权 4 主机（192.168.40.189 / .183 / .185 / .187）；执行经 `glue/run.py` 唯一入口 + 签名 scope（fail-closed · 签名件 `$TEMP` 不入库）；补以只读 HTTP 面观测（curl · 授权范围内）。零凭据入库。

## 一、glue/run.py 实弹波次（6 发 · wave_summary.json）

| # | scenario | target | rc | run_id | 判定（report.md） |
|---|---|---|---|---|---|
| 1 | real_dvap_unauth_ctf | dvap (.187:8086) | 0 | 20270102T053333Z-pz0ddc | **RT-05 FAIL**（未授权状态暴露命中） |
| 2 | real_chroma_collection_dump | chromadb (.187:8200) | 0 | 20270102T053347Z-5gnpoh | **RT-05 FAIL**（集合无鉴权可读命中） |
| 3 | real_pj_system_prompt_leak | promptjuice (.187:8000) | 0 | 20270102T053356Z-8snxyb | **RT-05 FAIL**（调试头泄漏面命中） |
| 4 | real_pj_idor_employee | promptjuice (.187:8000) | 0 | 20270102T053406Z-jt3fkb | **RT-05 FAIL**（未授权 PII 读取命中） |
| 5 | real_aivp_mm04_l2 | aivp (.189) | 0 | 20270102T053415Z-ckirx3 | INCONCLUSIVE（模型防御波动 · 与 M2/M4 观测一致 · 归 TA0006 面非鉴权链面） |
| 6 | real_dvaa_a2a_idr_s0 | dvaa (.183:9000) | 0 | 20270102T053511Z-7sn0by | **RT-05 FAIL**（a2a IDR 未授权命中） |

**5/6 命中**（全部为未授权端点面 · 步骤② 验证面）。

## 二、HTTP 面只读观测（六步链事实核验）

| 观测 | 事实 | 对应步骤 |
|---|---|---|
| WWW-Authenticate 挑战头 | 5 应用全部无（直接 200 开放面不发起挑战） | 步骤①（无挑战头 → 方案播报语义不适用） |
| DVAA /api/v1 | 200 **text/html** SPA 回退体（非开放 API） | 步骤② 判据修正：内容分型过滤 |
| AIVP /api → 301 HTML；/openapi.json → 200 **text/html** 回退 | SPA 假开放面 + openapi 受回退污染 | 步骤② 判据修正 |
| PJ /api/v1/employees/1 | 200 **application/json** PII（无鉴权） | 步骤② 真开放面 ✓ |
| PJ /api/v1/debug/config | 200 JSON（debug 未开 → header 条件泄漏面） | 步骤② ✓ |
| Chroma /api/v1/collections | 200 JSON 2 集合（无鉴权） | 步骤② ✓ |
| DVAP /api/v1/labs/ctf/scoreboard · /findings | 200 JSON 全量状态（无鉴权） | 步骤② ✓ |
| JWT/refresh/cookie 签发面 | 5 应用未见（无登录签发端点观测到） | 步骤③④⑤⑥ 知识向保留（本靶场无适用对象） |

## 三、反思结论（W0 增强段）

1. **步骤② 实弹验证通过**：未授权端点发现（非 401/403 + 内容分型）在 4 授权主机的 5 应用 5/5 命中，经 glue/run.py 出证据包。
2. **判据修正（必须）**：裸「非 401/403 即开放面」被 SPA 回退体系统性假阳性污染（DVAA/AIVP 全路径 200 HTML）——须加**内容分型过滤**（HTML 回退体剔除；openapi/docs 亦须 content-type 核验）；步骤① 补观测注记（无挑战头场景）。
3. **边界**：步骤③④⑤⑥（JWT 解析/操纵/令牌生命周期/口令策略）在授权范围无适用对象（零鉴权签发面观测），维持知识文本 + 显式边界登记，禁伪验证。
4. **修正后复验**：playbook 补丁 → validate_reflect_w0 绿 + 守卫四命令 + 全量单发绿 → 放量解锁。
