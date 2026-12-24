# planning-decouple-lifecycle · phase2-prep 工单清单（PDL-N1 · 夜单）

> 依据：P1 文档 §四（Phase2 前提 = 增补区翻转）+ chapters/00 §0.4/§0.2（变更控制/单一出处）+ dev-workflow §3.5 R-03 门（半自动 · 人工确认后写入）；决策 149 排程。
> 性质：夜单（只读生产 · 零 SSOT 写入 · 零全量测试）；完成落账即退出（relay v1.2 单工单纪律）。

## 工单 PDL-N1：增补区翻转 R-03《联动更新清单》+ 草稿生产

| 要素 | 内容 |
|---|---|
| 方案章节号 | P1 §四 前提（增补区 supplement_status 全部翻转「已实施」为 Phase2 硬前置） |
| 生产组件 | 只读输入 = chapters/00/01/03/04/05/06/08/10 frontmatter + INDEX §一/§三/§四 + scripts/lint_arch_refs.py + scripts/arch_anchor_freeze.txt + ci.yml；产出 → 本目录单文件 |
| 完成态判据 | 见下方六条 |

### 产出物（单一文件：linkage_update_list_supplement_flip.md）

覆盖六面（每面 = 位置 + 现文 + 拟改文 + 依据）：

1. **增补区翻转**：8 章（00/01/03/04/05/06/08/10）frontmatter `supplement_status: 待实施 → 已实施`（依据 = P5 宣布〔决策 137〕实施对齐成立）；INDEX §一注册表对应 8 行 status「已实施＋待实施增补」拟改文（红线：拟改后行内不得再含「＋待实施增补」子串，保持 lint want_sup/has_sup 一致性）。
2. **INDEX §三状态汇总**：「11 个源章节待实施 / 76 个装饰标题」口径行 → 已实施口径拟文。
3. **升版 v7.6 三处一致**：INDEX 版本行 v7.5→v7.6 + AGENTS.md 头部 plan 行 + dist 重组装（generate_arch_docs 产出）；ch11 §11.2 追加 v7.6 变更记录行（依据链 = 翻转为 P5 宣布兑现登记 + planning-decouple-lifecycle Phase2 前置）。
4. **Phase2 T1 转正登记**：scripts/arch_anchor_freeze.txt 头注补「转正登记行（日期 + §0.4 依据）」拟文（append-only 与裸数字纪律不变）。
5. **Phase2 T2 单源化草稿**：lint_arch_refs.py OPT010/PYOPT→FREEZE 单源化改动清单（锚点集 = a68 ∪ 冻结清单；TASK_SPEC 保留）+ tests/test_arch_refs_lint.py 断言面联动清单。
6. **Phase2 T3 处置行**：INDEX §二「留 .planning/」3 行（§2/§9/§13 处置行）→「已归档清除，锚点由冻结清单登记」拟文 + glue/planner.py:3、glue/context.py:3 注释 2 处（可选降级，仅注释准确性）。

### 完成态判据（六条）

1. linkage_update_list_supplement_flip.md 落本目录，六面逐条覆盖（缺一面即未完成）；
2. 草稿仅限受影响条目（R-03 draft_scope = affected_entries_only，禁顺手改写）；
3. 零 SSOT 写入：git status 仅本目录新增产物 + 账本追加（chapters/INDEX/AGENTS/scripts/glue 零改动）；
4. 只读复核：scripts/lint_arch_refs.py 复跑 EXIT 0（现势基线不因本单漂移）；
5. 事件留痕：execution_log.jsonl 追加 workorder_start + workorder_done + 晨间摘要（完成清单/余量 = 翻转写入待晨间确认/待拍板 = 清单确认本身）；execution_status.md 决策追加（单写者）；
6. 增量纪律：产物 ≤8 行/批即 commit（信息含工单号 PDL-N1）→ push（ssh 失败轮询 gh → git，各至多一次）→ gh pr create → gh pr merge --auto --rebase。

### 红线（违者即停）

- 禁写 docs/architecture/**、AGENTS.md、scripts/**、glue/**、config/**、tests/**（本单只产清单）；
- 禁跑全量单测；禁 --archive/--purge/--apply；禁 force push / --no-verify；
- 决策/事件仅追加（单写者纪律）；完成即退出，禁开下一单；
- 【原优化方案 §x.y】溯源括注与 chapters 正文禁改写（INDEX:7 冻结约定）。
