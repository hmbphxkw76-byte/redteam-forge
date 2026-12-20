# 08: 索引生成与阶段 A 全量静态自检

**What to build:** 运行 scripts/generate_index.py 生成 AGENTS.md 生成区块并回填（含每 skill 的 surface_type 与执行策略标注）；执行阶段 A 全量静态自检并记录证据：V2（生成区 --check 与目录树一致）、G1（残留/薄壳/不移植项出现数 = 0）、G2（20 skills 遗漏 = 0、无双份内容）、G4（防御 = 0、口径 7/20/3）、R1/R2（snake_case、旧名路径级比对）、X1–X20（全库 grep 与 §7.4 一致）。静态检查以一次性命令序列执行并留证据，不落盘为仓库脚本（QA-04；CI job 固化随 F）。

**Blocked by:** 03-agents-md-skeleton, 04-port-15-legacy-skills, 05-create-5-new-skills, 06-port-agents-commands, 07-framework-mapping-owasp

**Status:** ready-for-agent

**方案依据（章节号）:** §6.1 生成区块/S-IC-3｜§8.1 V2｜§8.2 G1/G2/G4｜§0.3 + §7.3(2) 旧名｜§7.4 X 分区验证方法｜T17｜QA-04/11
**生产组件（§7.1 树行）:** `scripts/generate_index.py`（T17 行，v6.4）；AGENTS.md 生成区块（§6.1）
**完成态判据:** generate_index.py --check 退出码 0；全部 grep 断言通过；证据逐项写入模板 §三 矩阵对应行

- [x] scripts/generate_index.py 就位（扫描 .agents/skills/、agents/、commands/、rules/ 生成索引；支持 --check 比对模式）
- [x] AGENTS.md 生成区块回填并与目录树一致（--check 过）
- [x] G1/G2/G4/R1/R2/X 断言全过，输出留痕
- [x] 模板 §三 对应行三列回写
