# 07: CI 骨架（静态校验 job 实体，F 收口）

**What to build:** 建 `.github/workflows/ci.yml` 骨架——静态校验 job 实体（§8.3 B 阶段可跑项：V2 索引一致性 --check、G1 残留 grep + 无薄壳断言、engines.yaml schema 校验、V14 YAML vs 文档 diff、AGENTS.md 版本头部行一致性）；冒烟测试与证据演练 job 以占位注释声明（依赖 C 阶段 evidence.py 与 venv CI 化，F 收口）。并发去重（concurrency group = 分支 + cancel-in-progress）与 pip 缓存按总控 v1.1 §九 9.5 原则预置。本工单完成后分支保护③（CI 必检 + up-to-date）具备启用条件（规划机经 gh api 启用，总控 9.3 时序）。

**Blocked by:** 06-tests-verify

**Status:** ready-for-agent

**方案依据（章节号）:** §7.1 T12 树行｜§8.3 静态校验 job 内容｜§9 F 行"自 B 起并行建设，F 收口"｜QA-B-07｜总控 v1.1 §九 9.3/9.5
**生产组件（§7.1 树行）:** `.github/workflows/ci.yml`（T12）
**完成态判据:** ci.yml 语法合法；静态校验 job 全步绿（本地模拟等价断言 + push 后 Actions 绿）；占位 job 有 F 收口标注；concurrency/缓存配置在位

- [x] ci.yml 骨架落盘（静态校验 job 实体 + 两占位 job）
- [x] 静态校验 job 本地等价实跑绿
- [x] concurrency + pip 缓存配置（§九 9.5）
- [x] push 后 GitHub Actions 首跑绿（触发 ③ 启用条件）
