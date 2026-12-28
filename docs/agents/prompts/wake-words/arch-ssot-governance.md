---
wake_word: 必核
aliases: ["按 arch-ssot-governance 检查"]
skill_source: .planning/skills/arch-ssot-governance/SKILL.md
skill_version: "2.2"
---

# 必核（arch-ssot-governance）唤醒词入口

> 定位：唤醒词入口全文（跨 IDE 可复制执行）。规范正文单一出处 = `.planning/skills/arch-ssot-governance/SKILL.md`；本文件只承载触发契约与指针，不复制流程正文与恒量，避免双源漂移。

## 命中即执行

命中 `必核` 或别名 `按 arch-ssot-governance 检查` 时，跳过默认提示词润色，直接执行：

1. 读取 `.planning/skills/arch-ssot-governance/SKILL.md` 全文（唯一事实源，现势 v2.2），以其中「三层自动门」「核心执行流程」为准；
2. 架构规格只引用 `docs/architecture/INDEX.md` 与冻结章节号，格式标准见本技能 `references/unified-format.md`，冲突以架构 SSOT 为准，禁止就地私改；
3. 机械校验三命令全过方成立：`lint_arch_refs.py`、`generate_arch_docs.py --check`、`generate_index.py --check`；
4. 发现方案问题走变更控制路径，由 `dev-workflow` 联动落账，不得绕过门判据。

## 内嵌确认点

- SSOT 升版等架构调整项须经变更控制与架构确认门，入口 `确认` 不预豁免；
- 并发会话保护：夜跑活跃窗口内仅执行只读检查，写入须延至窗口外或用户显式指令。

## 禁止事项

- 不得就地私改架构 SSOT 与冻结锚点，不得复制恒量原文；
- 不得复制到 `.agents/skills/`（该目录固定 20 个攻击技能）；
- 命中旧作废词 `必治` 不触发本技能（该词已作废，现行入口仅 `必核`）。

## 跨 IDE 使用

将本文件全文粘贴到会话首位，或直接在支持本仓库的会话中输入 `必核`；执行体先读 `SKILL.md` 全文再动手。
