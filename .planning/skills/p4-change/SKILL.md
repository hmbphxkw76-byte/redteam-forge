---
name: p4-change
version: "1.0"
description: redteam-forge 方案偏差变更控制技能——发现方案错误/缺口/冲突、需要升版或 ADR 时使用：冻结偏差点、影响面扫描、ADR 草案、§0.4 升版联动并回 P1 对齐。
---

# p4-change 方案偏差变更控制技能

> 定位：bookkeeping 层流程技能，不是事实源；流程遵循模板 P4 与总控 §四 R1。落点 `.planning/skills/p4-change/`；不得复制到 `.agents/skills/`。
> 调用：显式输入"走 p4-change 处理偏差"或由 dev-workflow 调度转入。

## 一、何时用

- 方案内部矛盾；方案与上游实测不符（如 PyRIT 场景族在锁定版本缺失）
- 矩阵条目无法落到方案 §7.1 任何工件；两类文档冲突
- 需要决策/验收项/schema 级改判（R1）或新增跨攻击面执行策略

## 二、权威输入（只引用，不复述规格）

| 角色 | 路径 | 用途 |
|---|---|---|
| 架构 SSOT | `docs/architecture/INDEX.md`（§ 号冻结，正文 = chapters/） | §0.4 变更控制、§11.2 变更记录、§7.1 目录树 |
| 模板（需求级） | `.planning/01-specs-orchestration/llm-security-optimization/implementation_alignment_prompt_template.md` | P4 提示词块（步骤与铁律） |
| 总控（需求级） | `.planning/01-specs-orchestration/llm-security-optimization/automated_execution_master_control.md` | §三 自主决策、§四 R1 升级人工、§二 门-P3 |
| 进度真源 | `.planning/execution_status.md` | 决策日志、待拍板队列、用户否决记录 |

## 三、核心流程（每步带完成判据）

1. **冻结偏差点**：记录方案章节号 + 现象 + 影响面（grep 全库引用该章节号）+ 修复建议；只记录不修码。完成判据：`.planning/01-specs-orchestration/p4-<偏差号>/偏差记录.md` 落盘。
2. **影响面扫描**：按 §0.4 对方案/模板/`AGENTS.md`/执行层组件/测试全库 grep 引用；列出受影响条目清单。完成判据：影响面清单逐条有文件与行号证据。
3. **ADR 草案**：重大改判按 domain-modeling 的 ADR-FORMAT 起草；入《待拍板队列》（R1），不阻塞其余工单。完成判据：ADR 草案落盘且队列项已登记。
4. **升版联动**：用户确认后执行 §0.4：方案版本递增 + §11.2 追加变更行 + `AGENTS.md` 版本头部行同步 + 模板受影响章节号更新 + engines.yaml schema_version 递增迁移（R9）+ 全库引用同步。完成判据：联动清单每项均有落点与状态。
5. **回 P1 对齐**：以新版章节号回 P1 重新对齐受影响工单；已实施部分按新版复核并回写矩阵。完成判据：受影响工单有重新对齐记录且矩阵一致。

## 四、红线（违者即停）

- 禁止先改实现后改文档；方案级改判必须用户拍板（总控 §四 R1），不得就地私改。
- 不自行发明结构；产物落不进方案 §7.1 目录树即止。
- 不改 `AGENTS.md` 生成区；不绕 `glue/run.py`（方案 §4.3）。
- 影响面未扫描完不得升版；冲突/歧义记入《待拍板队列》继续其余工单（fail-closed）。

## 五、产出落点（`.planning/` 子目录约定）

| 产出 | 落点 | 说明 |
|---|---|---|
| 偏差记录/ADR 草案/影响面清单 | `.planning/01-specs-orchestration/p4-<偏差号>/` | 多需求 slug 规则；只读归档随升版 |
| 队列与决策记录 | `.planning/execution_status.md` | 待拍板队列/决策日志追加 |
| 升版后方案/模板/AGENTS.md | 根级与发布面既有路径 | 按 §0.4 联动，禁擅动路径 |

## 六、参考与验证脚本

- 联动清单与命令模板：`references/change-control-checklist.md`
- 自动验证：`.venvs/pyrit/Scripts/python.exe .planning/skills/p4-change/scripts/validate_skill.py`（退出码 0 为通过）

## 记录

- 2026-12-19 v1.0 创建：方案偏差变更控制技能，对齐 dev-workflow 规范。
