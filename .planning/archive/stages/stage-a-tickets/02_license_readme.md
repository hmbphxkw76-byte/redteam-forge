# 02: LICENSE 与极简 README

**What to build:** 根级四文件中的两个非 AGENTS.md 文件——LICENSE（源仓 LICENSE 原样延续 + 攻击用途授权边界声明段）与 README（≈30 行：定位 + 授权边界声明 + 各 agent 加载方式含 Gemini CLI 用户侧配置 + 最小运行验证指引）。

**Blocked by:** None（can start immediately；LICENSE 源文件读移植来源）

**Status:** ready-for-agent

**方案依据（章节号）:** §7.1 T1/README/LICENSE 行树注｜ADR-003 ④⑤（D10）｜R8｜M5｜M21｜§12.5 边界声明
**生产组件（§7.1 树行）:** `README.md`、`LICENSE`（T1 行）
**完成态判据:** LICENSE = 源许可正文 + 边界声明段；README ≈30 行且四要素齐全；全库无厂商薄壳文件

- [x] LICENSE 源许可正文原样延续，头部或尾部追加"仅限授权测试"攻击边界声明段
- [x] README 含：定位（攻击方知识库+可复核执行体系）、授权边界声明、Gemini CLI `context.fileName: AGENTS.md` 配置方式、§7.5 极简版验证指引
- [x] 不存在 CLAUDE.md / GEMINI.md / .github/copilot-instructions.md / CONTRIBUTING.md / CHANGELOG.md
