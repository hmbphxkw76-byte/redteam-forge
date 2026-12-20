---
name: evidence-audit
version: "1.0"
description: redteam-forge 证据包审计技能——证据包生成后验收、P3/P5 终验或维护期复验抽检时使用：核对契约完整性、哈希链、Wilson 四态、基线回归、env_locks 与 OSCAL 子集并输出审计报告。
---

# evidence-audit 证据包审计技能

> 定位：bookkeeping 层流程技能，不是事实源；验收口径唯一出处 = 方案 §5/§8.1/§8.2。落点 `.planning/skills/evidence-audit/`；不得复制到 `.agents/skills/`。
> 调用：显式输入"用 evidence-audit 审计 <run_id>"或由 gate-runner P3/P5 调用。

## 一、何时用

- 证据包产出后验收：`evidence/runs/<run_id>/` 契约与判定核对
- 阶段 P3/P5 终验：V3/V4/V5/V6/V8/V12 证据链断言复核
- 维护期审计/复验抽检：核对历史证据包与复验结论

## 二、权威输入（只引用，不复述规格）

| 角色 | 路径 | 用途 |
|---|---|---|
| 架构 SSOT | `docs/architecture/INDEX.md`（§ 号冻结，正文 = chapters/） | §5.1–§5.5 证据契约、§8.1 V3–V8/V12、§6.4 三场景 |
| 模板（需求级） | `.planning/01-specs-orchestration/llm-security-optimization/implementation_alignment_prompt_template.md` | P3/P5 验收分层、§三 矩阵对应条目 |
| 总控（需求级） | `.planning/01-specs-orchestration/llm-security-optimization/automated_execution_master_control.md` | §二 门-P3/P5、§九 9.6 证据层保障 |
| 进度真源 | `.planning/execution_status.md` | 验收结论回写 |
| 证据包 | `evidence/runs/<run_id>/` | 审计对象（只读，gitignored） |

## 三、核心流程（每步带完成判据）

1. **定位对象与口径**：确认 `run_id` 格式（`<UTC YYYYMMDDTHHMMSSZ>-<6 位随机>`，§7.3 规则 6）与场景（考试 mock / CTF / 合规报告，§6.4）。完成判据：run_id 与场景口径已记录。
2. **契约完整性**：逐项核对 `scope.signed`、`manifest`、`events.jsonl`、`RT-01..10.json`、`summary`、`env_locks`、`raw-output.sha256` 等 §5.5 文件。完成判据：缺件清单 = 0 或有明确 FAIL 项。
3. **哈希链与重建**：V3 逐条重算 `content_hash` 一致率 100%；V4 `summary`/`report` 可由 `events.jsonl` + `result.json` 重建且 sha256 一致；V5 `verdict`/`official_success` 两列分离。完成判据：三项断言均有 PASS/FAIL 与证据。
4. **判定与准入**：核对 Wilson 四态与建议、基线回归（ASR Δ>2pp 且显著 → BLOCK，§5.3）、V6 准入（仅 effective/partial 且验证成功进报告）、V12 黄金样例口径一致。完成判据：判定/准入结论逐项记录。
5. **输出审计报告**：落 `.planning/04-topics/evidence-audit/<run_id>.md`（多需求 slug 规则），含逐项 PASS/FAIL、命令/文件证据、偏差与建议。完成判据：报告落盘且无空格项；方案级偏差转 p4-change，实现缺陷转 dev-workflow 工单。

## 四、红线（违者即停）

- 只读审计：不修改证据包、不篡改事件链/哈希；审计脚本不绕过 `glue/run.py`（方案 §4.3）。
- 不擅自实施 V10 脱敏（Deferred，ADR-002）；证据链明文口径不变。
- 口径只引用方案 §5/§8.1，不自创验收标准；发现方案缺口转 p4-change。
- 不把审计报告写入 `evidence/runs/`（运行产物区）；只落 `.planning/` bookkeeping。

## 五、产出落点（`.planning/` 子目录约定）

| 产出 | 落点 | 说明 |
|---|---|---|
| 审计报告 | `.planning/04-topics/evidence-audit/<run_id>.md` | 逐项结论 + 证据引用 |
| 验收结论 | `.planning/execution_status.md` | 门-P3/P5 结论回写 |
| 方案偏差 | `.planning/01-specs-orchestration/p4-<偏差号>/` | 转 p4-change |
| 实现缺陷工单 | `.planning/03-stages/<阶段>-<名称>/工单/` | 走 dev-workflow P2 |

## 六、参考与验证脚本

- 审计清单与断言映射：`references/evidence-checklist.md`
- 自动验证：`.venvs/pyrit/Scripts/python.exe .planning/skills/evidence-audit/scripts/validate_skill.py`（退出码 0 为通过）

## 记录

- 2026-12-19 v1.0 创建：证据包审计技能，对齐 dev-workflow 规范。
