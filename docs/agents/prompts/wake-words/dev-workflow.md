---
wake_word: 必开
aliases: ["按 dev-workflow 执行", "继续开发", "继续执行 LLM 安全优化总控"]
skill_source: .planning/skills/dev-workflow/SKILL.md
skill_version: "1.13"
---

# 必开（dev-workflow）唤醒词入口

> 定位：唤醒词入口全文（跨 IDE 可复制执行）。规范正文单一出处 = `.planning/skills/dev-workflow/SKILL.md`；本文件只承载触发契约与指针，不复制流程正文与恒量，避免双源漂移。

## 命中即执行

命中 `必开` 或别名 `按 dev-workflow 执行` / `继续开发` / `继续执行 LLM 安全优化总控` 时，跳过默认提示词润色，直接执行：

1. 读取 `.planning/skills/dev-workflow/SKILL.md` 全文（唯一事实源，版本 1.12），按 P1–P5 状态机与自动门推进；
2. 定位阶段与 frontier 工单，权威输入按 `SKILL.md` 表逐项读取（架构 SSOT、需求级模板与总控、进度真源、调度参数）；冲突以架构 SSOT 为准，发现方案问题走 P4，禁止就地私改；
3. 完成声明须附三件套：判据逐条勾稽、未测/未覆盖/风险清单（为空也显式写「无」）、独立复核；P5 终验须从 SSOT 重新推导核对覆盖矩阵完整性。

## 内嵌确认点

- 需求总控内嵌确认点与门判据不得由入口 `确认` 预豁免；
- 红线项（架构调整、阈值、编排语义、scope、预算、证据规则）AskUserQuestion 拍板留痕；
- 进度真源与账本单写者、append-only 纪律不得绕过。

## 禁止事项

- 不得跳过定位与门判据直接进入实施，不得以自评替代独立复核；
- 不得复制到 `.agents/skills/`（该目录固定 20 个攻击技能）；
- 命中旧作废词不触发本技能。

## 跨 IDE 使用

将本文件全文粘贴到会话首位，或直接在支持本仓库的会话中输入 `必开`；执行体先读 `SKILL.md` 全文再动手。
