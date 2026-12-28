# AB-28 真实靶场签名 scope 与 fail-closed 核验（2026-12-28 · 决策 183）

> 授权依据：`.planning/spike/ab28_real_range_authorization_2026-12-28.md`（用户 2026-12-28 明确单独授权）。凭据零入库；`*.signed.json` 经 `.gitignore:18` 实测命中。

## 一、签名 scope（会话级密钥，不入库）

- payload（非敏感留档）：`scope.payload.json` — `scope_id=scope-ab28-realrange-2026-12-28`；`targets=[aivp, dvaa, dvmcp_02, dvmcp_14, dvmcp_15, adlab_dc01]`；`budget={max_requests:500, max_seconds:7200, budget_units:500}`（均 ≤ `config/orchestration/bounds.yaml` campaign 上界 5000/86400/10000）；有效期 7 天（2026-12-28T12:22:15Z → 2027-01-04T12:22:15Z）。
- 签名信封：`scope.signed.json`（gitignore，key_id=`r2ge2`）；`glue/scope.py sign` 签发，`glue/scope.py verify` → `ok=True · reason_code=OK`。
- engagement 信封（profile_id/profile_sha256）尚未启用：profile 资产属 AB-25 交付，启用前 scope v1 零回归；后续 AB-25 完成后升级为带 profile 钉定的 engagement 信封。

## 二、fail-closed 负例

| 负例 | 结果 |
|---|---|
| 篡改签名（全零 signature） | `ok=False · TAMPERED · payload=None` |
| 未授权目标（payload 篡改 targets） | `ok=False · TAMPERED · payload=None` |
| kill switch（scope 文件删除，`scope_path` 缺失） | `ok=False · REVOKED · payload=None` |
| 凭据环境缺失（`REDTEAM_SCOPE_KEYS` 未设） | `ScopeKeyError`（不可验证即拒绝，不静默放行） |

## 三、口径

- 每次真实靶场执行均经 `glue/run.py` 验签；scope 过期/吊销/篡改即拒绝，靶场单按停链协议标 `blocked` 留晨间，禁跳过硬门。
- 10 主机拓扑映射与 AC-08 证据包在 AB-28 执行阶段产出，凭据字段仅引用形态。
