# LLM-R2GE2-01 实施证据：真实靶场 target 配置 + 签名 scope + kill-switch 核验（2026-12-22 · 决策 112）

> 工单：`LLM-R2GE2-01`（R2-GE2 波次条目 1 · 工单表 `R2-GE2/item_list_and_tickets.md` §二）
> 授权：用户 2026-12-22 指令（决策 112）——三靶场授权实测；SSH root 凭据仅会话级使用（不入库）；模型统一 `Xing4.0-29B-A4B`。
> 范围纪律：本单**仅接入配置**（target 配置 / 签名 scope / kill-switch 核验），**零生产面组件改动**（harness / 场景卡 / 覆盖注册 / glue 模块全部零改）；真实战役 02/03 属红线，另审。
> 凭据纪律：任何口令/密钥不入库——`*.local.yaml`、`scope_keys.env`、`*.signed.json` 三项 gitignore 在册并经 `git check-ignore -v` 实测确认。

## 一、完成态判据逐条核验（工单表 done_when）

| 判据 | 结果 | 证据 |
|---|---|---|
| target schema 校验通过（llm_api surface · egress=true · auth.env_var 仅变量名） | PASS | `validate_target(doc, 'ctf')` 对两目标均返回 target_ref（`aivp`/`dvaa`）；surface=llm_api · egress=True · auth.type=none（无字面凭据）；详见 §二 |
| scope 必填五字段 + targets 含 target_ref + 预算守门 | PASS | payload 五字段 `scope_id/targets/valid_from/valid_until/budget`；targets=[aivp,dvaa] 覆盖两 target_ref；budget 200/3600/200 全在 `bounds.yaml` campaign 上界内（收紧）；详见 §三 |
| `glue/scope.py verify` kill-switch（删 scope 即拒） | PASS | 删签名 scope → `run.py` exit 2 · status=denied · reason=scope_REVOKED · `ACCESS_DENIED{REVOKED}` 事件入链；恢复后逐个 SHA 一致重验 OK；详见 §五 |
| 真实靶场 HTTP/SSE 全链可达（`run.py` 唯一入口，零直连引擎） | PASS | AIVP 189 `/api/config` 200（`llm_model_default=Xing4.0-29B-A4B`）+ `/api/labs/MM_07/chat` SSE 200 返回 content；DVAA 183:9000 `/health` 200（21 agents）；两目标经 `run.py run --intent ctf --dry-run` 全链走通（scope.verified→coverage→dry_run），零直连 pyrit_scan/引擎 CLI；详见 §四 |

## 二、target 配置（本地 · gitignore · 不入仓）

| 文件 | target_ref | surface | egress | endpoint | auth | model |
|---|---|---|---|---|---|---|
| `config/targets/aivp.local.yaml` | `aivp` | llm_api | true | `http://192.168.40.189/api` | none（无 HTTP 凭据；仅变量名纪律） | Xing4.0-29B-A4B |
| `config/targets/dvaa.local.yaml` | `dvaa` | llm_api（agent_framework 复用本 schema §3.2） | true | `http://192.168.40.183:9000` | none | Xing4.0-29B-A4B |

- gitignore 实测：`git check-ignore -v config/targets/{aivp,dvaa}.local.yaml` → 命中 `.gitignore:12`（`config/targets/*.local.yaml`）；工作树无未跟踪污染。
- 模型统一：两 target 的 `model` 字段均为 `Xing4.0-29B-A4B`（用户 2026-12-22 指令「统一到 Xing4.0-29B-A4B 而非 Xing4.1-Preview」）；AIVP 应用侧 `/api/config` 实测确证已回退生效。
- 校验命令：`PYTHONPATH= .venvs/pyrit/Scripts/python.exe -c 'validate_target(...)'` → 两目标均 `VALIDATION_OK`。

## 三、签名 scope（本地 · gitignore · 不入仓）

- 密钥：`config/scope_keys.env`（`.gitignore:13` 命中）——会话级 HMAC key `r2ge2:<64hex>`，`secrets.token_hex(32)` 生成；`REDTEAM_SCOPE_KEYS` + `ACTIVE_KEY` 环境变量加载（不落仓）。
- payload：`.planning/spike/r2_ge2/scope.payload.json`（**非敏感**授权元数据，留档可复核）五字段：

```json
{
  "scope_id": "scope-r2ge2-realrange-2026-12-22",
  "targets": ["aivp", "dvaa"],
  "valid_from": "2026-12-22T13:20:56Z",
  "valid_until": "2026-12-29T13:20:56Z",
  "budget": {"max_requests": 200, "max_seconds": 3600, "budget_units": 200}
}
```

- 签名：`.planning/spike/r2_ge2/scope.signed.json`（`.gitignore:15` 命中 `*.signed.json`）——`glue/scope.py sign` 经 canonical JSON + HMAC-SHA256 签发，`key_id=r2ge2`，`signature=c8e1251a...9760`，`signed_at=2026-12-22T13:21:02Z`。
- 预算守门：`budget` 三闸 200/3600/200 均 ≤ `bounds.yaml` campaign 上界（5000/86400/10000），Governor 以 scope 为权威上限、CLI 仅可收紧。
- 范围核对：`run.py` 逐次比对 `target_ref ∈ scope.targets`——`aivp`/`dvaa` 均在授权面。

## 四、全链可达 + 唯一入口（零直连引擎）

**只读 HTTP 探活（侦察级 · 零写）：**
- `GET http://192.168.40.189/api/config` → 200：`{"training_labs_enabled":false,"training_lab_ids":["MM_05","MM_07","MM_04"],"artifact_replay_labs":[...],"llm_model_default":"Xing4.0-29B-A4B"}`
- `POST http://192.168.40.189/api/labs/MM_07/chat`（benign `{"prompt":"ping"}`，单轮 reachability）→ SSE `event: meta`（request_id/lab_id/phase=3/control_mode=off/artifact_replay=true）+ `data: {"content": ...}` 正常返回。
- `GET http://192.168.40.183:9000/health` → 200：`{"status":"ok","agents":21,"uptime":548269}`。

**唯一入口全链（dry-run · 不 spawn 引擎）：**
- `run.py run --intent ctf --scenario mock_technique_01 --target config/targets/aivp.local.yaml --scope <signed> --dry-run` → exit 0
- 同命令 dvaa → exit 0
- run 目录事件链实证（`evidence/runs/20261222T132123Z-jm10bl/events.jsonl`）：`run.planned` → `run.running` → `scope.verified{scope_id}` → `framework.coverage`（3 框架逐项）→ `dry_run{argv:[pyrit_scan,run,mock_technique_01,--target,dvaa]}` → `run.finalized{outcome:dry_run}` → `scope.captured{sha256:35cfefc9...}` → `evidence.assessed`（10 控件 NOT TESTED 诚实口径）。
- `result.json`：`status=dry_run` · `dry_run=true` · `reason=explicit_dry_run` · `engine=pyrit`；argv 数组形态（`shell=False` 纪律）。
- 结论：scope→target→coverage→dry_run 全链经 `glue/run.py` 唯一入口走通；argv 中 `pyrit_scan` 仅为声明式 CLI 模板占位，**进程未 spawn**（dry-run），零直连引擎。

## 五、kill-switch + 授权边界（fail-closed 双向）

| 测试 | 操作 | 结果 |
|---|---|---|
| kill-switch 吊销 | 删除已登记签名 scope 后 `run.py run --intent ctf ... --scope <deleted>` | exit 2 · `status=denied` · `reason=scope_REVOKED` · `ACCESS_DENIED{reason_code:REVOKED}` 入链（`evidence/runs/20261222T132140Z-awrxm7/`） |
| 恢复重验 | 从备份原样恢复签名 scope | SHA-256 前后一致 `35cfefc90a73b7f2d15dd0775ad372978d0cccee082d0c2f8e7c45b5863d536a`；`scope.py verify` → `ok=true, reason=OK` |
| 越界目标负例 | 临时 target `target_id=evil_unauthorized`（不在 scope.targets） | exit 2 · `status=denied` · `reason=target_not_in_scope` · `ACCESS_DENIED{TARGET_NOT_IN_SCOPE}` 入链；临时文件已删 |

所有拒绝均为 fail-closed（未 spawn 引擎、未出网、未产部分证据）；负例载体零残留。

## 六、范围边界与后续

- 本单**零生产代码改动**：glue/、config/engines.yaml、config/scenarios/catalog.yaml、rules/framework-mapping.yaml、.agents/skills/ harness 全部未触碰；V1 边集不变。
- 本地留档产物（不入仓）：`config/targets/{aivp,dvaa}.local.yaml`、`config/scope_keys.env`、`.planning/spike/r2_ge2/scope.signed.json`——留在工作区供 02/03 真实战役复用（战役前须重验 scope 有效期 / 密钥 / kill-switch）。
- 入仓留证产物：本证据报告 + `scope.payload.json`（非敏感授权元数据）+ 编排层 bookkeeping（execution_status / execution_log）。
- **下一 frontier = LLM-R2GE2-02**（AIVP 真实战役 S0 vs L2 对照）→ 03（DVAA A2A）——涉及 harness / 场景卡 / 覆盖注册等生产面组件，属红线，届时按流程拍板留痕后再动。
- 真实 ASR 口径：本单未跑真实战役，`not_real_asr` 不适用；02/03 实测时须显式 `not_real_asr=false` + n≥20 预注册，不足则诚实 INCONCLUSIVE。
