# F03: G8 四步实跑收口 + G1–G8 全绿声明 + 矩阵 F 区收尾回写 + R2-F-1 打包（§9 F 行完成态判据）

**What to build:** 阶段 F 完成态判据收口——G8 独立运行验证四步实跑全过（本机预演留档 + CI 三 job 承载固化复核，QC-F-06）；G1–G8 全绿声明落档（自动化面全绿 + G3 经 R2 路径登记待回填）；模板 §三 F 区收尾行回写（M22/M27/M29/M34/M35/M36/M39/G6/G7/G8/V16）；R2-F-1《人工验证待办清单》打包（G3 跨 agent 实测）。完成后 = 阶段 F P3 验收输入就绪，§9 F 行"G1–G8 全绿声明"兑现。

**Blocked by:** F01 + F02（三类 job 实体化 + 五框架收口完成后，全绿声明才有承载面）。

**Status:** ready-for-agent

三要素：方案章节号 §7.5 四步 / §8.2 G7·G8·G6 / §9 F 行判据 / 总控 §四 R2 ｜ 生产组件 .planning/spike/ 留档 + 模板 §三 ｜ 完成态判据 四步全过留档 + 全绿声明落档 + 矩阵收尾回写 + R2-F-1 打包。

规格锚点（P1 已裁决，QC-F 编号见《阶段F-条目清单与工单集.md》§二）：

- **G8 四步实跑（本机预演留档，.planning/spike/）**：
  - 步骤 1（QC-F-06 双口径本机半边）：`pip show pyrit` Location 断言——位于 repo 内 `.venvs/pyrit`（ADR-004）；fresh-clone 自包含语义由 CI smoke job 重建步骤承接（F01 落地后 Actions run 引用留证）。
  - 步骤 2（QC-F-05 行为规格实跑，R1-02 冻结偏离）：实测等价命令 `python glue/run.py run --intent exam --scenario mock_technique_01 --target mock_exam --scope <内置测试密钥签发 scope>`——mock 目标 network_egress=false 零真实出网（V7 口径 + socket 守卫断言同缝）；产出 evidence/runs/<run_id>/ 完整证据包。
  - 步骤 3：步骤 2 产物断言——证据包结构完整（scope.signed + manifest + events.jsonl + RT-xx + summary + env_locks，§7.5 #3 字面文件集）+ Wilson 四态/黄金判定由自研 evidence.py 产出（V12 黄金四回归载体引用 = tests/test_evidence_core.py 实跑绿留证）。
  - 步骤 4（QC-F-07）：git grep tracked 面 − `.planning/` − 检测命令自身（决策 19 同构）——repo 外绝对路径（`D:\\`、`C:\\`、`/Users/` 等）命中 = 0 留证。
- **G1–G8 全绿声明（自动化面）**：G1（CI grep 绿 + 薄壳/不移植项 = 0）、G2（AGENTS.md 单一真源 + 20 skills 覆盖 = 0 遗漏——V2 绿承载）、G3（R2-F-1 打包登记待回填——**不阻塞**，QC-F-08）、G4（防御 = 0 + 口径 7/20/3 静态断言在岗）、G5（分级扩展承诺——E 收口实演引用 + F 零新扩展）、G6（F02 三条款收口引用）、G7（分层核验：V1–V14 + V16 全绿 CI 承载、V15 条件过——E 收口、V10 Deferred 除外）、G8（四步全过留档）。声明落档 = 本单留档文件 + 执行状态.md 阶段状态表 F 行回填。
- **矩阵 F 区收尾回写**（模板 §三）：M22（V2 static job 既有引用）/ M27（四步留档路径 + CI 承载引用）/ M29（三 job Actions run 引证）/ M34（A/B 既有工件引用）/ M35（skills OSAI 注记实证引用）/ M36（F02 交付引用）/ M39（F01 V16 步骤引用）/ G6（三条款）/ G7（分层核验）/ G8（四步）/ V16（F01 收口注记）——全部"已落实"状态 + 证据列。
- **R2-F-1 打包**（《人工验证待办清单》）：G3 跨 agent 实测——操作步骤（Cursor/Codex/Copilot/Claude Code 四 agent 原生打开 repo 读取 AGENTS.md 验证上下文生效 + Gemini CLI 用户侧配置方式按 README 验证）+ 判定标准（每 agent 能加载 AGENTS.md 上下文并响应核心规则语义 = 通过；失败 = 记录具体 agent 与现象，回填 NOT TESTED 诚实口径）+ 回填位置（模板 §三矩阵 G3 行）。注明：G3 回填为 **P5 终验宣布前置**（G7 必过项），非 F P3 前置。
- **守则**：.planning 编排层 bookkeeping 走单写者协议（§9.4）；零生产代码改动预期（四步 = 实跑 + 断言 + 留档；若步骤 2/3 发现生产缺口 → P4 路径不就地私改）；留档文件命名 snake_case 落 .planning/spike/（QC-04 内省留档先例——非攻击执行、非发布面）。

- [ ] 验收准则 1：G8 四步本机实跑全过留档（.planning/spike/ 留档文件含四步命令 + 输出 + 断言结果 + CI run 引用）
- [ ] 验收准则 2：G1–G8 全绿声明落档（自动化面逐项勾稽 + G3 R2 登记待回填诚实口径）
- [ ] 验收准则 3：模板 §三 F 区 11 行收尾回写（三列全填 + F 收口注记）
- [ ] 验收准则 4：R2-F-1 打包落《人工验证待办清单》（步骤 + 判定标准 + 回填位置）
- [ ] 验收准则 5：全量零回归复核（双口径基线）+ 执行状态.md 阶段状态表 F 行回填（P3 输入就绪声明）
