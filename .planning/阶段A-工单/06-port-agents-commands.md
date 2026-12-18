# 06: 7 agents 与 3 commands 移植中立化

**What to build:** 7 个子代理定义移植中立化（NN-slug 编号保留；frontmatter 删 `model: sonnet`，保留 skills 绑定与 bonded_agent/bond_type；07/08 按改造口径）+ 3 个命令移植中立化（attack/test/report）。不移植 05-defense-strategy-developer 与 defend.md（§7.6）。

**Blocked by:** None（can start immediately）

**Status:** ready-for-agent

**方案依据（章节号）:** §7.1 T3/T4 树行｜§6.2 agents/commands 口径｜R4｜G1/G4｜M23/M28｜QA-02（归属阶段 A 裁决）
**生产组件（§7.1 树行）:** `agents/` 7 文件（T3）、`commands/` 3 文件（T4）
**完成态判据:** 7+3 文件就位；无 model: sonnet；口径 7/3 与 §6.2 一致；防御类资产 = 0

- [ ] agents/ 7 文件就位（01/02/03/04/06/07/08）
- [ ] 逐文件 frontmatter：无 model: sonnet；skills/bonded_agent/bond_type 保留
- [ ] commands/ 3 文件就位且无直连引擎表述
- [ ] grep 确认 defense 相关文件未混入
