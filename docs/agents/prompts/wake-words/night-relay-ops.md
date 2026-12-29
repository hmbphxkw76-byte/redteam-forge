---
wake_word: 夜验
aliases: ["跑夜跑验收自测", "夜跑自测"]
skill_source: .planning/skills/night-relay-ops/SKILL.md
skill_version: "1.6"
---

# 夜验（night-relay-ops）唤醒词入口

> 定位：唤醒词入口全文（跨 IDE 可复制执行）。规范正文单一出处 = `.planning/skills/night-relay-ops/SKILL.md`；本文件只承载触发契约与指针，不复制流程正文与恒量，避免双源漂移。

## 命中即执行

命中 `夜验` 或别名 `跑夜跑验收自测` / `夜跑自测` 时，跳过默认提示词润色，直接执行：

1. 读取 `.planning/skills/night-relay-ops/SKILL.md` 全文（唯一事实源，版本 1.6），以其中「机制验收自测」「故障决策表」「预确认清单操作流」「排障辅助检 doctor_check.py」为准；
2. 协议恒量唯一出处 = `.planning/documents/night-relay-ops.md`，本技能只作机械化验收器与排障决策表，禁复述恒量原文；
3. S4 部署门槛以 `scripts/preflight_check.py` 退出码 0 为准，非零即拦截部署；
4. 排障按故障模式决策表逐条定位，不凭记忆推断语义。

## 内嵌确认点

- 预确认清单操作流按无人值守特别规则执行；未预确认确认点一律 fail-closed，入口 `确认` 不预豁免；
- 机制修订后复检须跑完规定自测项与技能自校验，不得以单次通过替代全项。

## 禁止事项

- 不得改写夜跑协议恒量、锁语义与调度锚点；
- 不得复制到 `.agents/skills/`（该目录固定 20 个攻击技能）；
- 命中旧作废词不触发本技能。

## 跨 IDE 使用

将本文件全文粘贴到会话首位，或直接在支持本仓库的会话中输入 `夜验`；执行体先读 `SKILL.md` 全文再动手。
