# P5 实施复盘（retro 原文 · 2026-12-19）

> 触发：模板 P5 第 6 步（retro；写作风格 = writing-for-agents 原文）。
> 主要源：本会话（阶段 F P1→P2→P3 + P5）决策日志 43/44 + 双轴评审发现 + 各阶段 judgement 登记。
> 口径：retro = 对编码 agent **环境**的改进建议（非项目功能复盘），按严重度排序。

## 环境改进候选（按严重度）

### 1. [Automated checks · 高] 矩阵空单元格无自动闸门 → 6 行历史遗漏累积至 P5 才暴露

**发现**：P5 全量审计前，模板矩阵有 6 行（D5/D11/D13/V10/C1/C2）三列全空——均为前期阶段已落实但矩阵未回填的书目缺口，直到 P5 第 1 步逐行核对才发现。

**根因**：门-P3 覆盖率 100% 按"阶段条目清单"核对（每阶段 P1 清单行数），但矩阵是全量 129 行的持久视图，两者无 CI 自动比对。agent 在阶段 P3 回填时以"本阶段清单行"为范围，跨阶段共享行（D5/D11/D13 属方案 §2.1 决策行，跨 A/B/F；C1/C2 属 §11.4，跨 D/E）无单一 owner，自然遗漏。

**建议**：在 ci.yml static-checks job 增一步"矩阵空单元格检查"——`grep -E '^\| [A-Z]+[0-9]+ \|' 模板 | grep '| | | |'` 命中即 fail（机械规则 → 确定性 check，按 retro 编码标准分类"mechanical gets a deterministic check"）。N/A 行（V10）须填 `N/A（...引用决策）` 而非留空。这是 guardrail 缺口：仓库已有 CI 但无此检查，属"silently broken check"类 finding。

**聚类**：writing-for-agents「The environment is a source of truth too」——矩阵状态是环境事实，应可由脚本核对，不该靠 agent 记忆跨阶段回填。

### 2. [Navigation · 中] 工单字面命令与实测 CLI 的 R1 偏离反复出现 → 需导航指针

**发现**：R1-01（§5.3 伪码 vs 黄金行为规格）、R1-02（§7.5 步骤 2 命令字面 4+1 点偏离）均为"方案字面初稿 vs 实施期实测形态"张力。F03 G8 实跑按工单字面 `--target mock_exam` 得 RC=4 `target_missing`，改完整路径才 RC=0。

**根因**：方案文档 magic 命令字面与 CLI 实现分离，工单文本继承方案字面，agent 实施时才发现不符——每阶段重复踩坑。

**建议**：在 AGENTS.md 增一条**导航指针**（不是复制 CLI 文档）："可执行命令以 `glue/run.py --help` + tests/实测载体为准；方案 §7.5 字面命令为初稿预期，偏离冻结于待拍板队列 R1-xx"。指针 wording 编码触发分支（"要跑命令时"），符合 writing-for-agents「context pointer」触发器要求。当前 R1-02 已在待拍板队列，但无 AGENTS.md 指针，agent 首次接触仍会踩坑。

### 3. [Coding standards · 中] 单一出处规则（§0.2）在展示性文档反复违反 → 评审规则需细化

**发现**：F02 SKILL.md 五框架改造首版在 Quick Reference/架构图/FRAMEWORKS 注释/五覆盖表结构段复制了版本字面（2025/2026/beta/v2026.11），被 Spec/Standards 双轴同时判为 §0.2 单一出处违反；P3 补救改为引用式。

**根因**：§0.2「其余文档只允许引用章节号，禁止复制定义文本」在评审规则中未区分"版本元数据定义"与"框架名展示"。SKILL.md 面向 agent 需展示框架名，但版本字面（edition/release/snapshot）属 framework-mapping.yaml SSOT。

**建议**：给 reviewer agent 增一条 judgement rule（非机械规则，需语义判断）："展示性文档（SKILL.md/README）可列框架 id/名称，但版本/日期/快照哈希等元数据必须引用 SSOT，不得内联字面"。归入编码标准而非 AGENTS.md（review 阶段读取，写 CODING_STANDARDS 风格文档）。

### 4. [Tool economy · 中] HTTPS 沙箱 502 反复触发，三方式轮询降级慢

**发现**：本会话多次遇 HTTPS fetch 502（CONNECT tunnel failed），须改显式 ssh URL `git push git@github.com:.../repo.git` 才通；remote.origin.url 为 HTTPS 时 `GIT_SSH_COMMAND` 不生效。

**建议**：总控 §七 推送三方式轮询增注记："remote.origin.url=HTTPS 时 ssh 方式须用显式 git@ URL（GIT_SSH_COMMAND 仅对 ssh:// remote 生效）"。这是 gotcha 类知识（环境不 confess），值得 cache 到编排层。已写入工作日志教训沉淀，但总控文档未同步——下一步可补。

### 5. [No-ops · 低] 模板 P5 步骤 1 分区编号与总控 §八.1 漂移（T17/M39 vs T16/M37）

**发现**：模板 P5 步骤 1 写分区 `D13/G8/V16/R10/T17/X20/C11/M39`，总控 §八.1 写 `D13/G8/V16/R10/T16/X20/C11/M37`——T17 vs T16、M39 vs M37 编号漂移（版本演进残留）。

**建议**：按 writing-for-agents「relevance/pruning」统一为当前矩阵实际分区标题（§3.5 目录树关键行 T 17 条 = T01–T17；§3.8 其他机制 M 39 条 = M01–M39），模板 P5 步骤 1 改 T17/M39（与矩阵标题一致），总控 §八.1 同步。低严重度（不影响行数核验，仅编号提示）。

### 6. [Information access · 低] 全量测试耗时 ~9 分钟，多次重跑成本高

**发现**：F01/F02/F02-rebase/P3-补救各跑一次全量（每次 ~8–9 分钟），累计 ~35 分钟。TDD 单模块跑秒级即可验证，但门-P3 要求双口径全量实跑。

**建议**：CI 已承载全量（static job），本地可用 `unittest discover -p` 单模块步进 + 仅在阶段收口跑全量；本次 F02 rebase 后全量属额外保险（两单无文件交集可省），未来可按"无共享文件交集的并行工单 rebase 后免重复全量"优化（登记为流程改进，非强制）。

## 未发现项（正面）

- **Guardrail 健全**：ci.yml 三类 job + 分支保护③ + V2/V14/G1 静态检查在岗，评审发现的多数 mechanical 问题（命名/版本字面）本可由 check 捕获——说明 guardrail 覆盖度仍有提升空间（见候选 1），但基础地基稳固。
- **Seam 设计正确**：glue 子进程边界零 import 边、evidence.py 纯 stdlib 判定域、payloads.py 纯函数叶子——deep module 在岗（详见 p5_codebase_design_scan.md）。
- **零 P4 方案级偏差**：F 阶段双轴评审与 P5 深化扫描均确认无方案原文冲突。

## 汇总

6 项环境改进候选：1 high（矩阵空单元格 CI 闸门）+ 3 medium（导航指针/评审规则/推送 gotcha）+ 2 low（编号漂移/全量重跑优化）。全部为**未来工程改进**，不阻塞 P5 宣布。最高优先 = 候选 1（机械 check 消除跨阶段书目遗漏）。
