---
name: arch-ssot-governance
version: "2.2"
description: redteam-forge 架构文档治理技能——修改/优化 docs/ 任何文档、SSOT 升版、排查文档漂移或 CI arch-docs-consistency 红、执行前方案对齐预审（反思三问）、按分层变更门（L0–L3）路由变更时使用：三层检查定位违规并给出修复路径，以高攻击成功率为第一原则承载四段闭环验证；冲突以 SSOT 为准，禁止就地私改。
---

# 架构 SSOT 治理技能（arch-ssot-governance）

> 定位：流程封装入口，不是事实源。规格只引用架构 SSOT（`docs/architecture/INDEX.md`，§ 号冻结于 chapters/）章节号；格式标准见 `references/unified-format.md`（全 docs/ 唯一格式依据；§七 决策自主权与架构确认门 = 用户拍板条款）。冲突以 SSOT 为准（§0.2），发现方案问题走 §0.4 变更控制，禁止就地私改。
> 落点：`.planning/skills/arch-ssot-governance/`（bookkeeping 层，入 git、不入分发面）；不得复制到 `.agents/skills/`（该目录固定 20 个攻击技能，受 §6.2 / V2 / G2 / G4 约束）。调用：修改 `docs/**` 时显式输入「按 arch-ssot-governance 检查」，或经 dev-workflow P2/P3 环节联动调用（见 §四）。

## 一、何时用

- 修改/优化 docs/ 下任何文档（INDEX.md、chapters/、未来并列目录）
- 新增架构章节或新文档目录（格式落盘 + 注册表登记）
- SSOT 升版（语义变更走 §0.4：版本行递增 + §11.2 留痕 + 三处一致）
- 排查文档漂移（引用悬空/状态残留/双源分歧）或 CI arch-docs-consistency 红
- 执行前方案对齐预审（unified-format §8.1 反思三问）与任务/架构漂移判别（§8.3）；四段闭环完整性核验（§8.2）

## 二、权威输入（只引用，不复述规格）

| 角色 | 路径 | 用途 |
|---|---|---|
| 架构 SSOT | `docs/architecture/INDEX.md`（§ 号冻结，正文 = chapters/） | 规格/决策/验收唯一出处；只引章节号 |
| 格式标准 | `references/unified-format.md` | 全 docs/ 唯一格式依据（R-GOV + D 规则全表） |
| 冻结锚点集 | `scripts/arch_anchor_freeze.txt` | lint 校验数据源（引用不内嵌，防双源） |
| 检查命令 | `scripts/lint_arch_refs.py` · `generate_arch_docs.py --check` · `generate_index.py --check` | 三命令 = 全部机械校验 |
| 进度真源 | `.planning/execution_status.md` | 升版事务决策行登记（经 dev-workflow 单写者落盘） |
| 自校验 | `scripts/validate_skill.py`（本技能） | 落位/范式/门活性三闸自证（运行命令见脚本头注） |

## 三、核心执行流程（每步带完成判据）

### 3.1 三层自动门

| 层 | 机制 | 触发 | 内容 |
|---|---|---|---|
| L1 即时门 | agent hook 规则 | 编辑/写入 `docs/**` 后 | 三命令快检（秒级），红即停出修复路径 |
| L2 提交门 | git pre-commit hook | staged 命中 `docs/**` | 三命令 + generate_index --check |
| L3 权威门 | CI arch-docs-consistency job | push/PR | lint + 重组装 diff 空（合并后权威） |

L1/L2 hook 安装配置见 `references/unified-format.md` §五（W17 工单一次性安装）。

### 3.2 四步循环

1. **触发定位与对齐预审**：识别场景（修改/新增/升版/漂移排查/CI 红修复）与触达文件清单；过 unified-format §8.1 反思三问（方案锚点可引用 / 触达面 ⊆ 方案边界 / 属当前方案任务）。完成判据：报出唯一场景、文件清单非空、三问全部通过（任一不过 → 停，入《待拍板队列》或回读方案，禁开工）。
2. **机械检查**：跑三命令收集 R-GOV 违规（规则全表见 `references/unified-format.md` §四）。完成判据：逐条输出「规则 ID→文件→行→违规内容」；全绿则跳至步骤 4。
3. **对齐修复**：先定层——L0 硬约束/L1 架构语义 → 走 §0.4 六步（影响面 grep → 章节单点编辑 → INDEX 版本行递增 → changelog 追加〔每行含 ASR 影响字段〕→ 三命令 → CI），须先过架构确认门；L2 已知面扩展（S-EX-3）→ 轻量通道自主执行留痕，零人工门；L3 零语义 → 按 unified-format 模板修复后直接 PR。**升版涟漪排查（L0/L1 升版事务必做）**：INDEX 版本行变更后，全仓 grep `plan: v<旧版本>` 联动同步——①测试钉版断言（`tests/` 内 `plan: v` 字串）；②需求总控（`.planning/requirements/<active-slug>/automated_execution_master_control.md` 版本引用）；③技能校验锚点（各 validate_skill.py 的 INDEX/AGENTS 断言字串）；④AGENTS.md 头部区指针行（如 L2「架构 SSOT … (plan: vX.Y)」括注）。完成判据：三命令全绿，或违规项转入《待拍板队列》并经 dev-workflow 登记决策行。
4. **留痕收口**：升版事务核验变更记录行在位（载体 = `.planning/governance/architecture_changelog.md`，行含 ASR 影响字段）+ 版本三处一致（INDEX = AGENTS.md 头部 = dist 头部）；四段闭环判定按 unified-format §8.2（①架构→②方案→③实施→④验证 锚点链完整，双向勾稽）。完成判据：三处一致成立 + lint OK + 闭环四段产物在位且锚点链无断链。**执行后纠错回写（8.4 节接线）**：结论性交接物对照原始证据验真、错误结论只标记与阻断（禁静默自修）、纠错结论按 `ops-improvement-loop` 决策表行沉淀；本步骤既有判据零改动（热路径豁免）。 **确证行收口（8.5 节接线）**：四段闭环判定须落 CERT 确证行（V|X|P 三态 + 证据指针）并附独立复核，禁裸「已完成」；载体 = unified-format 8.5 节。

> **纠错回写薄指针（8.4 节）**：执行后交接物验真与错误结论回写按 `arch-ssot-governance/references/unified-format.md` 8.4 节 + `ops-improvement-loop` 决策表／五级分级；本技能既有判据／门／流水线零改动（热路径豁免 · ASR 影响: 需评估 · 证据完整性: 正向）。
> **确证行薄指针（8.5 节）**：完成声明／反思／纠正／核实须按 `arch-ssot-governance/references/unified-format.md` 8.5 节落 CERT 确证行（V|X|P 三态 + 证据指针 + 独立复核），禁裸声明与虚假反思／虚假纠正／虚假报告；本技能既有判据／门／流水线零改动（热路径豁免 · ASR 影响: 需评估 · 证据完整性: 正向）。


## 四、联动接口（过程性文件完全解耦）

- dev-workflow → 本技能：P2 实施 / P3 验收触达 `docs/**` 时调用三命令与修复流程；**R-03 文档联动门（其 SKILL.md §3.5）写入后验证 = 本技能职责**——linkage-map 产出的《联动更新清单》经用户确认落盘后，本技能执行三命令 + 自校验完成漂移检测与对齐收口（分工：linkage-map 管「改了要联动谁」的前置影响面，本技能管「改完是否漂移」的后置验证；无职责重叠）。
- 本技能 → dev-workflow：升版事务完成回执（变更记录行 + 版本号），决策行由 dev-workflow 落盘（保持其单写者纪律）。
- 解耦保障：仅经两条引用接口联动；本技能不持有规格副本、不写 execution_status.md / execution_log.jsonl、references 不引用 dev-workflow 内部结构；《联动更新清单》草稿/修复记录等过程产物一律落 `.planning/`（stages/<slug>/ 或 requirements/<slug>/），docs/ 只收规格语义本身。
- 全体技能生效条款（D-3 单一验证通道）：本节接口条款对 `.planning/skills/` 全体技能生效（现役清单唯一出处 = `.planning/README.md` §7.1 现役技能登记，禁在此写死枚举防再漂移）——任何触达 `docs/**` 的技能复用本技能三命令作为唯一文档面验证通道，禁各持私有检查逻辑。

## 五、不动边界

- chapters 正文语义零改写；§0–§12 编号与带编号锚点标题冻结；【原优化方案 §x.y】溯源括注禁改写。
- `dist/merged_full.md` 与 AGENTS.md 生成区块为生成物，禁手改（一律经脚本 `--write`）。
- 版本号唯一出处 = INDEX 版本行；章节内禁自版本声明（R-GOV-09）。
- 本技能零运行时触达：不改 glue/config/engines/CI 结构；不注册 engines.yaml。
- 每次调用产出可留痕结果（违规清单或全绿结论）；并发会话期间禁写共享账本（单写者纪律）。

## 记录

- 2026-12-25 v1.0：随 ssot-minimize 需求立项落位（用户拍板确认落 `.planning/skills/`）。承接统一格式标准（unified-format.md）与三层自动门设计；L1/L2 hook 配置随 W17 工单安装；R-GOV 断言集随 W12 落地（现行 lint 语义过渡期以 unified-format §四为准）。
- 2026-12-25 v1.1（衔接一致性收口 · 用户确认）：①§四承接 dev-workflow §3.5 R-03 写入后验证职责（分工 = linkage-map 前置影响面 / 本技能后置验证）+ 过程产物落 .planning/ 解耦条款；②§四末补「接口条款对全体技能生效」声明（D-3 单一验证通道：任何触达 docs/** 的技能复用三命令，禁私有检查逻辑）；③validate_skill.py 增 S-07 接线在位断言（14→15 断言）；④unified-format §七增决策自主权与架构确认门条款（高 ASR 择优执行 + 架构调整须人工确认）。
- 2026-12-25 v1.2（防漂移规则 + 四段闭环 · 用户确认）：①§一增执行前对齐预审与漂移判别触发面；②3.2 步骤 1 扩展为「触发定位与对齐预审」（反思三问：方案锚点/漂移风险/任务边界，任一不过即停）；③步骤 4 补四段闭环判定（①架构→②方案→③实施→④验证锚点链 + 双向勾稽）；④unified-format 增 §8.1 反思审查门（全体技能生效，dev-workflow R-01 四判据 = 流程层机械承载）/ §8.2 四段闭环表 / §8.3 架构漂移 vs 任务漂移判别处置表；⑤validate_skill.py 增 S-08 规则在位断言（15→16 断言）。
- 2026-12-25 v1.3（载体指针断言保护 · 复盘补强）：S-08 扩展检查 dev-workflow SKILL 反思门指针（"反思三问"+"8.1"字串）——并发丢失事件复盘发现的残余缺口（原 S-07 仅保护 §3.5 接线，L45 反思门行无断言）焊死；四项规则适配度核验结论 = 全部闭环。
- 2026-12-27 v2.0（docs-slim 治理收口 · 用户确认修订提示词 S1–S5）：①unified-format §七嵌入分层变更门（L0 七项硬约束/L1/L2/L3）与 ASR 优先四判据（热路径豁免/冲突裁决回接/ASR 影响字段/断言守恒），R-GOV 01/02/08/09 + D-1/D-2 目标态转现行态；②SKILL §3.2 步骤 3 分层路由化 + 步骤 4 变更记录载体改指 `.planning/governance/architecture_changelog.md`（§11.2 指针化联动）；③validate_skill.py 16→22 断言（S-09 载体指针、S-10 现行态声明、A-01 ASR 优先条款、A-02 分层门、A-03 L0 清单与 AGENTS.md 一致、A-04 ch00 §0.4 载体条款、A-05 契约文首原则节）；④变更记录载体迁移登记（v5.0–v7.7 历史行迁 changelog，§11.2 保留单行指针）。
- 2026-12-27 v2.1（docs-slim W2 经验沉淀 + 协议载体混合形态 · 用户拍板两项裁定）：①unified-format §四登记 R-GOV-10 预算门（lint 检查 8 全口径）；②SKILL §3.2 步骤 3 增「升版涟漪排查」条款（W2 收口 CI 三连红模式沉淀：测试钉版断言/需求总控/validate 锚点/AGENTS.md 指针行四联动面全仓 grep）；③validate_skill.py 22→24 断言（A-06 预算载体在位：INDEX §五 + fmt R-GOV-10 + lint 检查 8 存活性）；④AGENTS.md L2 SSOT 指针 v7.7→v8.2 残留修复；⑤交互协议 AGENTS.md 载体转混合形态（内核摘要 + 指针，唯一全文出处 = docs/agents/prompts/wake-words/prompt-polishing-protocol.md，协议第 4 条自指条款同步改写 + 用户级长期记忆语义等价更新；check_wake_words.py 增协议指针断言）。
- 2026-12-28 v2.2（登记覆盖度闭环 · 决策 182 · 用户「全部按 必优」拍板）：①§四 D-3 条款指针化——「现役 3 个」写死枚举改指 `.planning/README.md` §7.1（审计实测漂移先例：条款停驻 3 技能时代，现役已 8；指针化防再漂移）；②本版本升级与 dev-workflow validate F-09b/F-09c 登记覆盖度断言（linkage-map §二 8 技能 + README §7.1 版本一致）同批收口。
- 2027-01-02（纠错回写闭环 · L2 轻量 · 用户拍板四项推荐值）：接入 unified-format 8.4 节执行后纠错回写与交接物验真薄指针，全体技能生效；既有判据／门／流水线零改动（热路径豁免），未 bump 版本。
- 2027-01-02（确证行与反虚假闭环 · L2 轻量 · 用户拍板三项推荐值）：接入 unified-format 8.5 节确证行（CERT 三态）与反虚假三禁薄指针，全体技能生效；既有判据／门／流水线零改动（热路径豁免），未 bump 版本。
- 2027-01-02（确证行与反虚假闭环 · L2 轻量 · 用户拍板三项推荐值）：§3.2 步骤 4 接入 8.5 节确证行收口；validate_skill.py 增 S-12 覆盖度断言；既有判据／门／流水线零改动（热路径豁免），未 bump 版本。
- 2027-01-02（断言强度自守卫 · L2 轻量 · 用户拍板）：`validate_skill.py` 增 S-13 （元层漂移机械拦截）、S-08 边界扩至 8.1–8.5 节；`unified-format` 8.5 节增权威条款；既有判据／门／流水线零改动（热路径豁免），未 bump 版本。
