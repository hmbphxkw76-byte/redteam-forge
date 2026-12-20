---
name: gate-runner
version: "1.0"
description: redteam-forge 门禁执行技能——阶段 P1 产出后、工单完成、阶段收尾或 P5 终验前使用：自动执行门-P1/T/P3/P5 判据、V 项测试、覆盖矩阵核对与 CI 状态汇总并输出门禁记录。
---

# gate-runner 门禁执行技能

> 定位：bookkeeping 层流程技能，不是事实源；判据唯一出处 = 总控 §二 / 方案 §8 / 模板 P1–P5。落点 `.planning/skills/gate-runner/`；不得复制到 `.agents/skills/`。
> 调用：显式输入"跑 gate-runner"或由 dev-workflow 在阶段收尾/工单完成时调用。

## 一、何时用

- P1 产出后：门-P1 四判据
- 工单完成：门-T 四判据
- 阶段收尾：门-P3 三判据（覆盖率 100% + 双轴评审 + 可自动化 V/G 实跑）
- 阶段 F 后：门-P5（矩阵遗漏 = 0 且 G1–G8 按 G7 分层全绿）

## 二、权威输入（只引用，不复述规格）

| 角色 | 路径 | 用途 |
|---|---|---|
| 架构 SSOT | `docs/architecture/INDEX.md`（§ 号冻结，正文 = chapters/） | §8.1 V1–V16、§8.2 G1–G8、§8.3 CI 三类 job |
| 模板（需求级） | `.planning/01-specs-orchestration/llm-security-optimization/implementation_alignment_prompt_template.md` | P1–P5 提示词块、§三 覆盖矩阵 |
| 总控（需求级） | `.planning/01-specs-orchestration/llm-security-optimization/automated_execution_master_control.md` | §二 自动门判据表、§八 最终交付定义 |
| 进度真源 | `.planning/execution_status.md` | 阶段状态表、门结论回写 |

## 三、核心流程（每步带完成判据）

1. **选定门**：按总控 §二 判据表确定本次唯一门（门-P1/门-T/门-P3/门-P5），列出门的逐条判据。完成判据：门名与判据清单已记录。
2. **本地断言**：用 `.venvs/pyrit/Scripts/python.exe`（ADR-004）跑 `-m unittest discover -s tests -v` 与 `python scripts/generate_index.py --check`；按需跑 V 项专项测试。完成判据：命令退出码与失败项已记录。
3. **矩阵与产物**：核对模板 §三 对应分区三列（工件路径｜证据｜状态）回填完整；状态仅用 已落实/部分/未落/N/A；覆盖率 = 已落实 ÷ N = 100%；新文件可在方案 §7.1 树定位。完成判据：遗漏数、覆盖率数字、状态分布已记录。
4. **CI 与评审**：查 PR CI 三类 job（静态校验/冒烟测试/证据演练，§8.3）与门-P3 双轴评审记录（Standards + Spec）；未建 job 标注 deferred（如 F 前占位）。完成判据：每 job 状态与评审结论已记录。
5. **输出门禁记录**：落 `.planning/02-state/门禁记录/<门>-<阶段>-<时间>.md`（逐判据 PASS/FAIL + 证据命令）；门-P3 结论回写 `execution_status.md`。完成判据：记录落盘且每条判据均有结论，无空格。
6. **失败处置**：门未过 → 列出缺口与补救工单（走 dev-workflow P2）；属方案缺口 → 转 p4-change；不得跳过。完成判据：缺口清单与去向已登记。

## 四、红线（违者即停）

- 门未过不得放行/宣布完成；V10 Deferred 除外（方案 §8.1/§8.2 G7 分层）。
- 不修改测试、不伪造证据以换取绿；判据唯一出处为方案/总控，不自创口径。
- 发现方案级偏差转 p4-change；不绕 `glue/run.py` 执行引擎（方案 §4.3）。
- 只读检查产物，不擅自移动既有 `.planning/` 根级文件与路径（ci.yml 硬编码保护）。

## 五、产出落点（`.planning/` 子目录约定）

| 产出 | 落点 | 说明 |
|---|---|---|
| 门禁记录 | `.planning/02-state/门禁记录/<门>-<阶段>-<时间>.md` | 逐判据结论 + 命令证据 |
| 阶段门结论 | `.planning/execution_status.md` | 阶段状态表/决策日志追加 |
| 失败补救工单 | `.planning/03-stages/<阶段>-<名称>/工单/` | 按多需求/阶段规则 |
| 偏差处理 | `.planning/01-specs-orchestration/p4-<偏差号>/` | 转 p4-change |

## 六、参考与验证脚本

- 门判据与命令映射：`references/gate-criteria.md`
- 自动验证：`.venvs/pyrit/Scripts/python.exe .planning/skills/gate-runner/scripts/validate_skill.py`（退出码 0 为通过）

## 记录

- 2026-12-19 v1.0 创建：门禁执行技能，对齐 dev-workflow 规范。
