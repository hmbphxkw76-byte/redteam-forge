# 04: 15 存量 skill 移植与中立化

**What to build:** 15 个存量 skill 整目录移植至 `.agents/skills/`（SKILL.md + assets/ + references/ + scripts/ 四类内容，术语 #3），逐 skill 中立化：G1 残留清零（claude/sonnet/plugin 字样）、V14 引擎直连命令清除（替换为经 glue/run.py 表述）、R3 三者一致（目录名 = frontmatter name = 引用名；修正 prompt-injection vs prompt-injection-testing 不一致实例）、frontmatter description 英文（S-SE-3）。

**Blocked by:** None（can start immediately）

**Status:** ready-for-agent

**方案依据（章节号）:** §7.1 T2 树行 + §6.2 存量清单｜R1/R3｜G1｜V14｜D2（边界项全保留）/D3（不移植项）｜M23/M28｜QA-03/05
**生产组件（§7.1 树行）:** `.agents/skills/` 15 存量目录（T2 行）
**完成态判据:** 15 目录就位且四类内容齐全；逐 skill frontmatter 三者一致；全库 G1/V14 命中 = 0（04 范围内）；§7.6 不移植项未混入

- [ ] 15 目录逐项就位（prompt-injection … benchmark-datasets，见 §6.2 存量清单）
- [ ] 逐 skill：目录名 = frontmatter name = 全库引用名
- [ ] 逐 skill：无 claude/sonnet/plugin 残留；无引擎直连命令示例
- [ ] frontmatter name/description/surface_type 字段符合 §8.3 静态校验口径
