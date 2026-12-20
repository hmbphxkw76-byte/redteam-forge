---
name: state-keeper
version: "1.0"
description: redteam-forge 状态维护与交接技能——会话续跑、领单/释放锁、记录决策与门结果、会话收尾 handoff 时使用：维护execution_status.md 唯一进度真源与执行日志，单写者追加式回写。
---

# state-keeper 状态维护与交接技能

> 定位：bookkeeping 层流程技能，不是事实源；规格只引用方案章节号，流程引用总控/模板。落点 `.planning/skills/state-keeper/`；不得复制到 `.agents/skills/`。
> 调用：显式输入"用 state-keeper 回写状态"或由 dev-workflow 调度步骤调用。

## 一、何时用

- 新会话续跑：核对执行状态与上次门状态
- P2 领单/释放共享文件锁；记录 R-01 决策、门-T/P3 结论
- 维护《待拍板队列》《人工验证待办清单》《环境依赖清单》
- 会话收尾 handoff 摘要回写

## 二、权威输入（只引用，不复述规格）

| 角色 | 路径 | 用途 |
|---|---|---|
| 架构 SSOT | `docs/architecture/INDEX.md`（§ 号冻结，正文 = chapters/） | 决策/验收/章节号唯一出处 |
| 总控（需求级） | `.planning/01-specs-orchestration/llm-security-optimization/automated_execution_master_control.md` | §五 续跑协议、§九 9.4 单写者/共享文件锁 |
| 模板（需求级） | `.planning/01-specs-orchestration/llm-security-optimization/implementation_alignment_prompt_template.md` | P2-5 handoff、§三 矩阵回写 |
| 进度真源 | `.planning/execution_status.md` | 唯一进度真源（仅本技能维护） |
| 日志参数 | `.planning/skills/dev-workflow/execution_policy.yaml` | `defaults.log_fields`/`log_path`/`single_writer` |

## 三、核心流程（每步带完成判据）

1. **读取核对**：读 `execution_status.md` 全文 → 校验当前阶段/工单/双机字段（等待人工/人工确认至/占用共享文件）→ 核对上次门状态。完成判据：能报出当前阶段、当前工单（或空）、待办项与上次门结论。
2. **单写者写入**：`git pull --rebase` → 按字段模板修改/追加（决策日志编号顺延、引用方案章节号）→ 冲突重试 ≤2，冲突即停升级。完成判据：修改已落盘且无冲突残留。
3. **锁与工单**：共享文件（`AGENTS.md`、`config/engines.yaml`、`glue/intent_to_cli.yaml`、`rules/framework-mapping.yaml`、`config/constraints.txt`）占用/解除登记；当前工单字段更新。完成判据：占用字段与工单状态一致（总控 §九 9.4）。
4. **日志追加**：向 `defaults.log_path` 追加 JSONL 事件，字段严格按 `defaults.log_fields`，调度会话单写者；不按需求拆分。完成判据：新增行字段齐全且 JSON 可解析。
5. **收尾交接**：按模板 P2-5 生成 handoff（任务/状态/关键路径/未决项/下一步），摘要写回 `execution_status.md`。完成判据：handoff 摘要落盘且与进度字段一致。

## 四、红线（违者即停）

- 追加式记录，绝不裁剪/覆盖他人记录；冲突即停升级（总控 §九 9.4.3，fail-closed）。
- 不私改方案；发现方案问题转 p4-change（方案 §0.4）。
- 不改 `AGENTS.md` 生成区；不绕 `glue/run.py` 执行引擎（方案 §4.3）。
- 状态文件仅本技能维护；多需求归属按 dev-workflow §五 `<需求 slug>` 规则，不复制顶层目录。

## 五、产出落点（`.planning/` 子目录约定）

| 产出 | 落点 | 说明 |
|---|---|---|
| 进度真源 | `.planning/execution_status.md` | 根级全局（ci.yml/引用保护，禁移动） |
| 执行日志 | `.planning/02-state/execution-log/execution_log.jsonl` | 追加式 JSONL，全局共写 |
| 需求级状态 | `.planning/02-state/<需求 slug>/` | 多需求子目录 |
| 门禁记录 | `.planning/02-state/门禁记录/` | gate-runner 产出 |

## 六、参考与验证脚本

- 字段与回写模板：`references/state-fields.md`
- 自动验证：`.venvs/pyrit/Scripts/python.exe .planning/skills/state-keeper/scripts/validate_skill.py`（退出码 0 为通过）

## 记录

- 2026-12-19 v1.0 创建：状态维护与交接技能，对齐 dev-workflow 规范（≤120 行、references、验证脚本、多需求落点）。
