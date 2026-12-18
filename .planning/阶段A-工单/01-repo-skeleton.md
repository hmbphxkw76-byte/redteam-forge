# 01: 仓库骨架与 .gitignore

**What to build:** 仓库骨架就绪——.gitignore 按 §7.2 全量落地，.planning/ 纳入 git 跟踪（入 git 不入分发面），使后续所有工件可被版本控制与静态校验。

**Blocked by:** None（can start immediately）

**Status:** ready-for-agent

**方案依据（章节号）:** §7.2 gitignore 清单｜§7.1 T1/T13｜M26
**生产组件（§7.1 树行）:** `.gitignore`（T1 行）；`.planning/`（T13 行）
**完成态判据:** .gitignore 内容与 §7.2 逐行一致（含 .workbuddy/）；.planning/ 被 git 跟踪；R1（.planning/ 中文命名允许）

- [ ] .gitignore 与 §7.2 逐行一致（运行产物/敏感与本地/工具数据三段齐全）
- [ ] git status 确认 .planning/ 入库、.workbuddy/ 被忽略
