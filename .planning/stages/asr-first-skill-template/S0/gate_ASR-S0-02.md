# 门禁记录 · ASR-S0-02（requirement-bootstrap 3.2/3.3 置位与门禁落点）

> 日期：2027-01-01｜前置：ASR-S0-01 四件套已由 `fbf0f98` 入库｜单写者纪律：fetch → 重读最新 → 最小写窗

## 判据逐条勾稽（门-P1 / requirement-bootstrap 3.2–3.3）

| # | 判据 | 证据 |
|---|---|---|
| 1 | `active_requirement_slug` 置位 | `.planning/execution_status.md` 首行 = `asr-first-skill-template`；同笔增决策 200 一行（追加式，历史行零改写） |
| 2 | CI 动态校验三判据本地预检全绿 | `ci.yml` 步骤「版本号一致」：slug 可解析出 `.planning/requirements/asr-first-skill-template/automated_execution_master_control.md`；该文件含 `v8.5`；`AGENTS.md plan:v8.5` = `docs/architecture/INDEX.md` = `dist` 三处一致（由 `generate_arch_docs.py --check` 佐证） |
| 3 | 门禁落点就位 | `.planning/stages/asr-first-skill-template/S0/.gitkeep` |
| 4 | 顶层目录清单零漂移 | `.planning/README.md` 四层结构未改，仅新增既有 `stages/<slug>/<stage>/` 实例 |
| 5 | 并发与数据完整性 | `scripts/session_preflight.py --claim` rc=0（三检 + 主树 claim）；无 `.full_suite.lock`；未触碰 `execution_log.jsonl`、AGENTS 生成区、docs/glue/config 结构逻辑 |

## 未测 / 未覆盖 / 风险
- 未提交/推送本笔变更；`execution_status.md` 为单写者共享文件，后续会话写入前须 fetch → 重读 → 最小写窗。
- 与 `requirement-bootstrap` 红线「slug 置位与总控落盘须同 PR」的时序：总控已先行入库（fbf0f98），本笔为后置置位，不存在「slug 先行、文件缺失」的 CI fail-closed 风险；收口 PR 需将本笔与需求目录一并纳入。

## 独立复核
四命令本地预检 + requirement-bootstrap `validate_skill.py`（前一立项轮 rc=0）；本笔由主控会话复核判据表。
