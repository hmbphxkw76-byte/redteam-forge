---
wake_word: 白班
aliases: ["白天开发", "交接夜跑"]
skill_source: .planning/skills/day-shift-ops/SKILL.md
skill_version: "1.3"
---

# 白班（day-shift-ops）唤醒词入口

> 定位：唤醒词入口全文（跨 IDE 可复制执行）。规范正文单一出处 = `.planning/skills/day-shift-ops/SKILL.md`；本文件只承载触发契约与指针，不复制流程正文与恒量，避免双源漂移。

## 命中即执行

命中 `白班` 或别名 `白天开发` / `交接夜跑` 时，跳过默认提示词润色，直接执行：

1. 读取 `.planning/skills/day-shift-ops/SKILL.md` 全文（唯一事实源，版本 1.3），以其中「何时用」「核心原则」「核心执行流程」为准；
2. 从流程第一步机械执行，不重新推导流程；夜跑协议恒量只引用 `.planning/documents/night-relay-ops.md`，禁凭记忆复述；
3. 开发状态机直接引用 `dev-workflow`（P1–P5 唯一编排入口），本技能不复制其流程；
4. 涉及日→夜交接（D5）时，按本技能交接闸门与七检执行（含 G7 后台任务清算申报），夜跑侧恒量语义零改动。

## 内嵌确认点

- 红线项（签名 scope、唯一入口 `glue/run.py`、SSOT、V1 边集、账本单写者、保护分支恒走 PR、禁 force push / `--no-verify`）不得以入口 `确认` 预豁免；触发时按红线规则 AskUserQuestion 留痕。
- 预确认项与交接闸门未预确认时 fail-closed，不得静默放行。

## 禁止事项

- 不得把本入口当作流程事实源，不得复制或改写 `SKILL.md` 与夜跑协议恒量原文；
- 不得复制到 `.agents/skills/`（该目录固定 20 个攻击技能）；
- 命中旧作废词不触发本技能。

## 跨 IDE 使用

将本文件全文粘贴到会话首位，或直接在支持本仓库的会话中输入 `白班`；执行体先读 `SKILL.md` 全文再动手。
