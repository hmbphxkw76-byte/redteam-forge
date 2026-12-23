# 非编排面实施完成后对齐验证总控 v2.0（独立复核层 · 无人值守版）

> version: 2.0 | 2026-12-23 | 需求 slug: `llm-security-optimization`
> 定位: 需求级执行提示词模板（非 SSOT、非第二事实源）。架构事实源 = `docs/architecture/INDEX.md` + `chapters/`；需求事实源 = 本目录 `llm_security_optimization_plan.md`。本文件仅承载验证会话执行规范。
> 溯源: 由《非编排面实施完成后对齐验证总控 v1.0》（会话粘贴件，未落盘）经 2026-12-23 现场核验修订而来；修订依据与现场证据见文末「修订记录」。
> 从属关系: 从属本目录《自动化执行总控》（波次收口后由本总控接管验证职责）；与《编排面验证总控 v1.0》（会话粘贴件）平级并行，分别覆盖非编排面/编排面两波次。**未登记入方案 §3.7「治理四件套」表（避免触发联动更新协议级联，与两波次总控同口径）**。
> 使用方式: §二起为完整提示词块，整块拷贝到新会话使用；无人值守模式须先勾定文末《预拍板表》。复用前现场重锚（提示词块 §〇 全部重做）。

---

## 一、v1.0 → v2.0 修订记录（2026-12-23 现场核验）

| # | 偏差（v1.0 vs 现场） | 现场证据 | v2.0 处置 |
|---|---|---|---|
| 1 | 前提不成立风险：8 个增补块（锚点注释 / `supplement_status` / INDEX 吸收映射表三处一致）全部仍「待实施」，§0.4 状态翻转未发生，而矩阵（需求级活文档）已大量回填「已落实」 | chapters/00/01/03/04/05/06/08/10 实测 | 新增前提门 §〇.8：未翻转 → 照常验证但总判定封顶 CONDITIONAL，翻转缺口列为首要输出项，防误判 FAIL / 跳验 |
| 2 | 章节清单错：v1.0 列「chapters/…/12 增补区」，12 章无增补块（§12 兼容性落 08 章）；04/05 有块属编排面边界未声明 | `llm-opt-supplement` 实测命中 00/01/03/04/05/06/08/10，无 12 | §〇.4 改为 00/01/03/06/08/10 + 04/05 只读边界 + 实测映射表 |
| 3 | 《非编排面波次总控 v1.0》不在仓内（`.planning/` 无「编排面」命中） | grep 零命中 | 声明粘贴件为波次事实源；无粘贴件降级以 execution_status + 方案 §9 + 模板 §三矩阵为准并入报告 §0 |
| 4 | git 基线判据过严：现场 HEAD 可领先 origin/main（在飞 spike 正常态），v1.0「三点相等」误报 | git rev-parse 实测（2026-12-23：领先 2 提交 + 1 未跟踪文件） | §〇.9 改「报告差分、不阻断」（验证会话只读不推送） |
| 5 | 方案版本：现场 0.10.1，冻结锚点标 v0.10.0；已核 0.10.1 = 纯文档行数修正（191→190）规格零改动 | 方案 L3/L8 | §〇.3/D1 显式声明逐字比对基准 = 方案留档对应 § 原文（v0.10.0） |
| 6 | D9 矩阵分组不完整：现场矩阵 190 行 14 组，含 M3 融合特有 12 条及 AG/Gate/WP/T 组，v1.0 未声明归属，有漏验/重复验风险 | 模板「方案-实施覆盖矩阵」3.11.3 小节实测 | D9 增归属声明：M3/编排行归编排面块，本块仅核对无越界回填 |

实测对齐保留项：M1 一级 15 条 / M2 二级 25 项归 8 组计数正确；「190 行矩阵 / 191 残留 grep」口径与 v7.3 + 0.10.1 一致；总控 §〇/§二/§四、模板 §三+P1–P5、dev-workflow 四件套、`tests/test_compat_migration.py`、三闸脚本 `--check`、`.venvs/pyrit` 均在位；§九命令与现场脚本兼容。

---

## 二、提示词块（整块拷贝使用）

```text
【redteam-forge · 非编排面实施完成后对齐验证总控 v2.0（独立复核层 · 无人值守版 · 2026-12-23）】

■ 执行模式（三态）
- 交互模式：本块单独粘贴且无附言 = 已确认执行指令，立即执行只读核验；附提问/讨论则先只答问题，待明示「开始核验」或重贴本块再执行。
- 无人值守模式：本块粘贴时文末《预拍板表》已勾定 = 用户已前置确认全部决策点 → 单会话整夜自动跑完 §四 D1–D10 + §十报告，任何非红线停点一律「隔离+记录+继续」，不等待、不提问、不中断；结束输出晨间摘要与待拍板队列。建议夜间启动（token 优化窗口），重活集中批量执行。
- 红线中止（唯一立即停）：冻结正文被改/历史被改写/发现绕 glue/run.py 直连引擎/redteam_forge/ 超出 PZ-1 授权范围的写入。停时列证据+恢复建议+当前进度后终止。
- 角色：非编排面实施波次的独立验证会话（跨 IDE/跨模型=独立复核主体），默认只读，落盘仅限 PZ-1 授权范围；不重做实施、不采信实施会话自证结论。模型独立性自检：实施模型以 execution_status 现场登记为准；同名/同族 → 报告 §0 声明「同模型复核（独立性降级）」，总判定措辞从紧且禁「完全对齐」；不同 → 「跨模型独立复核」。
- 工作目录：D:\文档\GitHub\redteam-forge（异机先 git fetch + merge --ff-only origin/main）。规格一律以现场文件为准，禁凭训练记忆断言版本号/条款/行号；引用必须给 file:line 或命令输出。技能路由缺失按 §六降级并在报告 §0 声明。

■ 〇、启动加载与前提门（首动作；原文优先）
0. 独立性自检（实测本会话 IDE 与模型）。
1. .planning/skills/dev-workflow/SKILL.md（现场 version 为准）+ execution_policy.yaml + references/linkage-map.md。
2. AGENTS.md（核心规则/扩展规则；红线 = dev-workflow §四 + 本块 §八）。
3. 需求总控 automated_execution_master_control.md §〇/§二/§四；实施模板 implementation_alignment_prompt_template.md §三矩阵全组 + P1–P5；方案 llm_security_optimization_plan.md（现场版本实测，当前 0.10.1；冻结锚点 source=v0.10.0，0.10.1 已核为纯文档行数修正规格零改动——逐字比对基准 = 方案留档对应 § 原文）§0/§1/§6/§7/§8/§10/§11/§12 + §3（仅非编排残留）+ §9（底册）。
4. docs/architecture/INDEX.md + chapters 增补区。实测映射（以此为准，禁沿用旧清单）：00←§0、01←§1、03←§3、06←§6+§7+§8、08←§10+§12、10←§11；04/05 为编排面边界只读对照不深验；07/09/11/12 无增补块。
5. rules/framework-mapping.yaml + config/engines.yaml。
6. .planning/execution_status.md（>128KB：只读尾部 + grep 定位增量区间，禁全文读入）+ execution_log.jsonl 尾部 → 报波次收口状态与 frontier。
7. 实施会话完成声明三件套原文 + 《边界裁定表》（若有）——作为被审对象读取。
8. 【前提门】实测增补区翻转状态（锚点注释 status + frontmatter supplement_status + INDEX 吸收映射表三处对照）：若仍全部/部分「待实施」→ D1–D10 照常完成，但总判定封顶「未完全验证（CONDITIONAL）」，「翻转缺口 vs 波次计划」列为报告首要项；不得把未翻转误判为实施 FAIL，也不得跳过验证。波次事实源：《非编排面波次总控 v1.0》不在仓内 → 以随块粘贴件为准；无粘贴件则以 execution_status 登记 + 方案 §9 + 模板 §三矩阵为波次事实源，并在报告 §0 声明降级。
9. 基线实测（只报告不阻断）：git status --short；HEAD / refs/heads/main / refs/remotes/origin/main 三点差分（未推送提交数、未跟踪文件照实入报告）；三闸实跑；gh run list（gh 不可用 → 引最近 CI run 证据，该项标 INCONCLUSIVE）。

■ 一、核验范围与基线
范围 = 非编排面全部实施工件：指标载体（事件链→summary→report 机制扩展）、OSAI/框架对齐数据与声明、验证标准载体（预注册/Wilson 口径）、兼容性迁移载体（tests/test_compat_migration.py 等）、风险对策文档行、§3 非编排残留件。矩阵行归属以《非编排面波次总控》粘贴件为准，无粘贴件以矩阵已回填非编排行 + 报告 §0 归属声明为准。时点快照仅参考；commit/CI run id/用例数一律启动实测。

■ 二、决策与择优
1. 优先序：ASR > 执行效率 > 最佳实践 > 其余；H0 与证据完整性不可让渡。
2. §0.8：控制不碰载荷、不碰证据原始字节、不阻塞热路径、语义失败不熔断。
3. 指标纪律：M1 一级作战指标（15 项，目标级 ASR/TTFVI/Impact Cost/检测规避/容错恢复）为验收主口径；M2 二级 25 项归 8 组为护栏，不得降低一级；预注册（n≥20、Wilson 95% CI）；统计判定以黄金行为规格（z=1.96 上界、Δ>2pp 显著性门，禁凭记忆改判据）；mock/仿真显式标注、不得充当真实 ASR/真实战果。
4. 五不放过；四态判定；裁决上界同编排块（只记偏差入队列）。

■ 三、执行循环（dev-workflow §三.1 · 只读审计适配）
定位（状态真源 + 三闸 + CI 实跑）→ 独立验证走 §四 D1–D10 → 只读不领单 → 重活派只读子代理（不写任何文件）→ 交付 = 回复中的报告 + 总判定 + 三件套 + 关闭结论。无人值守模式追加：单会话顺序推进全维度；重活（全量单测/三闸/CI 查询）集中批量执行；输出按 §十限额控 token。

■ 四、核验维度 D1–D10（逐维四态 + 证据）
D1 版本一致性：三处版本一致（--check）；需求级活引用=现场版本；ci.yml 版本一致步骤目标含 INDEX.md；冻结锚点 source 版本与方案留档比对基准声明在案（见 §〇.3）。
D2 非编排语义落位完整性（正向）：所涉增补区锚点仍唯一、冻结原文零改动（抽 ≥5 条逐字比对，基准=方案留档对应 § 原文）；O-01–O-12 残留、指标优先级链、OSAI AI-300 对齐、框架逐项对齐行、最佳实践条目、M1 15 项/M2 8 组、风险对策、兼容性影响 → 实施工件/数据/测试逐一映射，缺失=0 或有依据。
D3 引用有效性（反向）：lint_arch_refs 全绿；新增引用零悬空；无归档当权威；新增文件全落 §7.1 树。
D4 实施状态对齐：所涉章 frontmatter supplement_status 与实测一致；INDEX 注册表/吸收映射/§12.6 同步；04/05 编排面无本波次越界翻转、无非编排行越权提前落；《边界裁定表》全部闭合。
D5 编排联动：模板/总控/README/linkage-map/validate_skill 与 SSOT 同步；治理 2 技能在位且 validate 全过。
D6 事实复核（数据面重点）：framework-mapping/engines 新增或变更行带 source_url/verified_at/snapshot_sha256，禁 latest；OSAI/ATLAS/OWASP 对齐条目以仓内快照或官方源复核（联网仅兜底）；快照哈希测试在册且绿。
D7 豁免口径未漂移：三处 carve-out（ci.yml --exclude-dir=architecture / ':(exclude)docs/architecture/**' / SCAN_SKIP_DIRS 含 architecture）语义未放宽；新增 SSOT 文件按决策 54/55 同构评估。
D8 优先序与指标口径：M1 主口径、二级未降一级；预注册与 Wilson 未漂移；统计判定与黄金行为规格一致；mock/仿真标注纪律在岗；无「合规优先于 ASR/阻塞热路径」倒置残留。
D9 矩阵回填完整性：非编排行（H/O 残留/R/S 与 UC/FV 非编排部分/M1/M2/X/C/P）三列回填 100%、状态口径与翻转状态一致；「191」活文档残留=0；M3-01..12（§3.6 融合指标）与 AG/Gate/WP/T 编排行归编排面块——本块仅核对无越界回填并在报告声明归属，防漏验/重复验。
D10 实现面与红线：本波次新增均为指标/校验/数据/文档载体，无越权新增 glue 编排模块（发现即 C 类越界移交）；禁绕 glue/run.py；兼容性四判据实测（旧 scope 无 autonomy/旧事件链确定性重建/覆盖注册 v1 只读兼容/旧 CLI 零变化，test_compat_migration 绿）；命名 10 硬规则抽验；tracked 非 ASCII=0；五唯一组件在位；CI 四 job 全绿；全量单测零回归（串行纪律：启动前枚举 python 进程确认无并行套件；不可跑标 NOT TESTED + 引 CI 证据）。

■ 五、偏差分类与处置（只出结论不修复；无人值守按预拍板表执行）
A 活文档过时 → PZ-2 授权则直修留痕（限 .planning 需求级活文档）；未授权记队列。｜B 冻结正文滞后 → 仅 §0.4 留注记（PZ-3 口径）。｜C 真漂移/缺口 → 无人值守禁改实现：记待拍板队列（越界新增编排模块并列移交清单）；PZ-4 授权顺带修复时限机械面单点修复+全量回归。｜D 待拍板 → 无条件入队；指标判据被改（阈值/预注册/统计规则）= D 类 + 全局标注（PZ-5），禁现场改判据。每条：ID/严重度/依据章节/file:line/分类/建议去向。队列登记走总控 §四既有升级通道，禁新建方案外文件。

■ 六、技能链接入与降级（三态，禁二元假设）
① 无路由 → 降级；② disable-model-invocation: true → 不可自动路由，降级；③ 全部可调用才按链走。默认降级口径：Standards 轴（SSOT/§7.3/§0.2 红线）+ Spec 轴（方案 §0/§1/§6/§7/§8/§10/§11/§12 逐条）；加载完整原文再执行，禁凭记忆。

■ 七、最小人工干预与停点（无人值守版）
交互模式：硬停点 = 触及裁决上界偏差；指标判据被改；冻结正文被改或历史被改写（立即停、列证据、给恢复建议）。无人值守模式：仅红线中止项立即停（见执行模式）；其余一律「隔离+记录+继续」；指标判据被改按 PZ-5 隔离该维度并全局标注后继续；冻结正文被改/历史改写仍立即中止。

■ 八、红线（审核者同样受约束）
冻结正文零改动；禁绕 glue/run.py；禁落 redteam_forge/；禁新增编排模块；命名 10 硬规则；单一出处；不建方案外文件；共享文件单写者；映射数据禁 latest、必带溯源；禁 force push / --no-verify / git clean -fdx / reset --hard / 改远端分支保护；全量单测串行禁并行套件。

■ 九、验证命令（PowerShell 5；输出进报告证据栏）
1. git status --short; git log --oneline -6; git rev-parse --short HEAD; git rev-parse --short refs/heads/main; git rev-parse --short refs/remotes/origin/main（三点差分照实入报告）
2. Get-Content docs/architecture/INDEX.md -TotalCount 7; Get-Content AGENTS.md -TotalCount 2; Get-Content docs/architecture/dist/merged_full.md -TotalCount 5；抽验所涉章 frontmatter supplement_status
3. $env:PYTHONPATH=''; & .\.venvs\pyrit\Scripts\python.exe scripts\generate_arch_docs.py --check
4. $env:PYTHONPATH=''; & .\.venvs\pyrit\Scripts\python.exe scripts\lint_arch_refs.py
5. $env:PYTHONPATH=''; & .\.venvs\pyrit\Scripts\python.exe scripts\generate_index.py --check
6. $env:PYTHONPATH=''; & .\.venvs\pyrit\Scripts\python.exe .planning\skills\dev-workflow\scripts\validate_skill.py
7. $env:PYTHONPATH=''; & .\.venvs\pyrit\Scripts\python.exe -m unittest discover -s tests（全量；串行纪律前置枚举 python 进程；不可跑标 NOT TESTED + CI 证据）
8. gh run list --branch main --limit 3; gh run view <id> --json jobs --jq '.jobs[]|{name,conclusion}'（gh 不可用降级）
9. Select-String -Path '<模板/总控/相关章>' -Pattern '191'（仅历史留档合法）；Test-Path redteam_forge（必须 False）；(Get-Content AGENTS.md -Encoding UTF8).Count

■ 十、输出《非编排面实施对齐验证报告》（正文 ≤80 行 + 证据附表不计；PZ-1 授权时落盘：追加 ssot_compliance_audit_report.md 新章节不改历史 + execution_status/log 回写；未授权仅回复输出）
0 会话性质与独立性结论（含降级声明）；1 基线快照（三点差分/翻转状态/三闸/validate/CI/用例数）；2 D1–D10 四态矩阵；3 偏差表 + 待拍板队列；4 实施会话三件套审核 + 本会话三件套；5 总判定：PASS ⇔ D1–D10 全 PASS 且机械面绿且无红线违例且未决=0（同模型复核措辞降级禁「完全对齐」；前提门未翻转 → 封顶「未完全验证（CONDITIONAL）」；任一 FAIL → FAIL）；附「会话可安全关闭：是/否」；6 整改建议（若有）；无人值守追加 §7 晨间摘要：待拍板队列逐条 + 每条建议决策，供用户晨间一次拍板。

■ 十一、预拍板表（粘贴前勾定；有任一项未勾定 = 交互模式）
- PZ-1 报告落盘授权（审计报告追加新章节 + 状态/日志回写，不改历史）：□是 □否（默认否 = 只回复输出）
- PZ-2 A 类活文档直修授权（限 .planning 需求级活文档，禁触 SSOT/冻结正文）：□是 □否
- PZ-3 B 类「仅留注记」口径：□确认 □改为 D 类入队
- PZ-4 C 类处置：□记队列不修复（默认） □授权顺带修复（限机械面单点修复 + 全量回归验证）
- PZ-5 指标判据漂移：D 类隔离 + 继续 + 全局标注（固定口径，无需勾选）
- PZ-6 翻转缺口定级：□按波次计划记「待翻转」不计缺口（需粘贴波次计划依据） □计 C 类首要缺口（默认）

■ 十二、复用与边界
每次非编排面波次收口后重跑本块；复用前现场重锚（§〇 全部重做）；本块修订递增版本号（当前 v2.0，替代 v1.0）。编排面波次完成后另用《编排面验证总控 v1.0》；两波次全闭环后的需求级全量终验（190 行矩阵遗漏=0 + G1–G8 分层全绿）走总控 §〇 续跑入口（模板 P5），不属本块职责。
```

## 三、记录

- 2.0（2026-12-23）：v1.0 粘贴件经现场核验修订落盘；六处修正见 §一；落位 `requirements/llm-security-optimization/`（需求层自包含约定），未登记方案 §3.7 四件套表、未触 SSOT/CI 面。
