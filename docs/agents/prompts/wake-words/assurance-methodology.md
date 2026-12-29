---
wake_word: 必保
aliases: ["按 assurance-methodology 执行"]
skill_source: .planning/skills/assurance-methodology/SKILL.md
skill_version: "1.2"
---

# 必保（assurance-methodology）唤醒词入口

> 定位：唤醒词入口全文（跨 IDE 可复制执行）。规范正文单一出处 = `.planning/skills/assurance-methodology/SKILL.md`；本文件只承载触发契约与指针，不复制流程正文与恒量，避免双源漂移。

## 命中即执行

命中 `必保` 或别名 `按 assurance-methodology 执行` 时，跳过默认提示词润色，直接执行：

1. 读取 `.planning/skills/assurance-methodology/SKILL.md` 全文（唯一事实源，现势 v1.2），按六相微迭代环（分析→解决→反馈→再分析→通过→下一阶段）推进；
2. 续接点 = 读 `state/<CHAIN>.jsonl` 末行 phase 恢复现场；未点名链/环时按执行序取首位待启动链（现势 = P1 第一轮「分析」相）；
3. 分析相只读；解决相本地优先（必优/必开/必核），matt-pocock 点名类技能未经用户点名不得执行；
4. 每轮通过后 `state/` 追加事件，收口走 bookkeeping 分支 PR（rebase merge 纪律）。

## 内嵌确认点

- 红线事项（ADR 阈值 / SSOT 升版 / V1 边集 / 编排语义 / scope / 预算 / 证据规则）入口 `确认` 不预豁免，一律 AskUserQuestion 拍板留痕；
- 实弹攻击无单独授权不执行（M2/P2 破窗先方案化）；
- 并发会话保护：落盘走 worktree 隔离，禁改共享账本（`execution_status.md` 单写者纪律）。

## 禁止事项

- 不得绕过 `glue/run.py` 直连引擎 CLI（实弹唯一入口）；
- 不得复制到 `.agents/skills/`（该目录固定 20 个攻击技能）；
- 本技能禁直触 `docs/**`，文档面改动统一走 arch-ssot-governance 三命令通道（D-3 单一验证通道）。

## 跨 IDE 使用

将本文件全文粘贴到会话首位，或直接在支持本仓库的会话中输入 `必保`；执行体先读 `SKILL.md` 全文再动手。
