# cyber-security 技能导入方法手册（Phase B 常态导入 · 复用 offender-skill-import 已闭环链路）

> 状态：**已归档承载**（2027-01-02 Gate-FINAL 闭环 · 决策 232）——本手册方法正文可复用；S3′ 门驱动 / 探针矩阵 / 事实单随需求迁 `.planning/archive/topics/cybersecurity-skill-import/stages/`（归档只读）。
> 版本：v1.1｜2027-01-02｜文档层方法手册（bookkeeping 层），**不是事实源**；规格只引用归档需求方案、冻结模板与架构 SSOT（路径见 §〇），冲突以 SSOT 为准（ch00 §0.2）。v1.1 变更 = 用户「后续 skill 导入优化流程，直接增加实际靶机环境验证」：新增 §五·补 S3′ 靶机内联验证门，把 W0 事后反思前移为落位前事实核验。
> 来源：offender-skill-import 需求已闭环归档（决策 219 + 归档批；15/15 战术全向落位、六门全绿、Gate-PILOT 13/13）。本手册按其方案 §五·补.7 Phase B 双重用途，把已验证链路沉淀为**可重复的常态导入方法**；§九 给出可整块拷贝的新会话开工提示词。
> 当前外部语料源（示例，可换）：`D:\文档\Gitee\repos\Anthropic-Cybersecurity-Skills-main\skills`（818 技能 · Apache-2.0 · 只读抽取，正文禁复制入仓）。

## 〇、唯一权威（只引用路径与章节号，禁凭记忆复述规格）

| 角色 | 路径 |
|---|---|
| 导入需求方案（三层判据 / 整合代价 / 波次 / 验收门 SSOT） | `.planning/archive/topics/offender-skill-import/requirements/skill_import_requirements_design.md`（§三 准入判据 / §五 复用优先 R1–R3 / §五·补.1–.7 / §六 黄金样本 12 步 / §七 波次 / §十 验收门 / §十一 诚实边界） |
| 兼容技能模板（Gate-FREEZE 冻结件，只读） | `.planning/archive/topics/asr-first-skill-template/requirements/rtf_compatible_skill_template_v1.md` |
| 落位检查单（六步 + §3.7 批量上游判定） | `.planning/skills/skill-onboarding/SKILL.md`（v1.1） |
| 流程编排与单写者账本 | `.planning/skills/dev-workflow/SKILL.md`（P0–P6） |
| 架构 SSOT | `docs/architecture/INDEX.md`（v8.5；ch00 §0.4 变更控制 / ch03 §3.2 执行策略矩阵 / ch07 §7.3 命名 10 规则） |
| 编排契约 | `.planning/governance/skill-combination-contract.md`（P0–P6 · 第一原则 = 高 ASR 居首） |
| 先例工件（照抄格式用，只读） | `.planning/archive/topics/offender-skill-import/stages/`（admission_report.yaml / tactic_import_phasing.yaml / validate_wave_import.py / 六份 gate_* / reuse_priority_judgment.md） |
| 15 战术基线矩阵（只读） | `.planning/archive/topics/asr-first-skill-template/stages/S3/tactic_disposition_matrix.yaml`（15 行 · 3318 关联 · 4-7-2-2） |

现势承载物基线（导入命中即复用，禁平行新建）：`.agents/skills/` 20 技能 = 11 份 `skill.yaml` 契约 + 7 份 `references/playbook.md`（ad-domain-attack / agentic-attack / mcp-attack / prompt-injection / rag-exploitation / safety-filter-bypass / vulnerability-discovery）+ `config/actions/action_registry.yaml` 已注册专用动作 + `skill_tristate_registry.yaml` 三态登记 20 行。

## 一、方法总览

五阶段链路（全部复用既有载体，零新建 glue/config 模块）；v1.1 在 S2→S3 之间插入**落位前强制内联门**（不增阶段、不改 CI 通道）：

```text
S0 现势基线 → S1 上游批量判定（三判据）→ S2 三层准入（admission_report）→ S3′ 靶机内联验证门（Gate-INLINE-TARGET）→ S3 落位（12 步）→ S4 机械验证 → S5 门禁收口
```

导入规模二选一：
- **单技能 / ≤2 资产小批**：L2 轻量通道，`dev-workflow` 工单直跑本方法，过程产物落 `.planning/stages/<工单 slug>/`；
- **批量波次（≥2 资产同批或多战术方向）**：先 `requirement-bootstrap` 立项（格式基准 = 归档 offender-skill-import 四件套），再按本方法逐波执行，每波独立过出口门。

## 二、S0 现势基线（开工必做）

1. `git status --porcelain` 净树 + `main==origin/main` 零 ahead/behind；并发会话在跑 → `git worktree add` 隔离，用完 remove。
2. 四命令 4/4 rc=0（解释器 `.venvs/pyrit/Scripts/python.exe`）：`scripts/lint_arch_refs.py`、`scripts/generate_arch_docs.py --check`、`scripts/generate_index.py --check`、`scripts/check_wake_words.py`。
3. validate glob：`.planning/skills/*/scripts/validate_skill.py` 逐个 rc=0（10/10）。
4. 需改共享文件（AGENTS.md / engines.yaml / intent_to_cli.yaml / framework-mapping.yaml / constraints.txt）→ 先在 `execution_status.md` 登记占用，完成即释放。

## 三、S1 上游批量判定（skill-onboarding §3.7，先于六步落位）

三判据逐候选机械举证（禁人肉挑选），产出上游判定表落 `.planning/stages/<slug>/`（逐候选：既有承载 / 动作类型 / cost 分 / 波次归属；异常形态显式登记，零静默丢弃）：

| 判据 | 操作 | 出口 |
|---|---|---|
| ① 去重对齐 | 候选 ↔ 既有承载物（契约 / playbook / 已注册动作 / 三态登记）逐一对照 | 命中 → 走增强/优化，禁平行新建 |
| ② 三态路由 | contract / routed_no_contract / knowledge_only 以现势资产派生口径 | 登记面只读对齐 |
| ③ 整合代价评分 | `host_asset` 非空硬前提；action_ref / verifier / surface_type / mapping / schema_delta 等项全低代价 = 1 分，每项高代价 +1 | cost ≤ 2 且 host_asset 非空才进 S2；cost ≥ 3 退登记层，禁为放量抬升代价 |

排序口径（方案 §五·补.2 凭据导向四级）：**P①** AI web 应用直取凭据 > **P②** 传统 offender 凭据链 > **P③** 取证复现（仅证据链增强通道）> **P④** 其余分期。动作类型（§五·补，先增强、次优化、末补充）：**增强** = 既有 playbook/standards 知识文本增段；**优化** = 既有契约 action_ref/params 提升（schema v1 不变）；**补充** = 三态登记证明本地缺口才新建 `.agents/skills/<name>/`。

## 四、S2 三层准入判定（方案 §三）→ `admission_report.yaml`

格式照先例归档 stages 内 `admission_report.yaml`，逐条出具命中理由：

1. **正向八项**（§三 3.1 全过）：进攻意图含授权前提 / 可映射既有 `surface_type` 与已注册 action_ref、verifier_id / provenance 齐（源仓库·技能路径·Apache-2.0·吸收日期·去防御审查记录）/ 命名 10 规则（目录 = frontmatter name = skill.yaml skill = 全库引用名）/ 四段契约 / glue 可执行适配 / 证据闭环可达 / 零绕过字串。
2. **字段级**：`d3fend_techniques` / `nist_csf` / `atlas_techniques` / `nist_ai_rmf` 剥离零残留（剥离留去防御审查记录）；AML ID 归本地 `mitre_atlas` + `rules/framework-mapping.yaml` v2026.11 pin，禁 latest。
3. **技能级负向清单（防御/检测/护栏禁导入）**：名称前缀 + 标签关键词 + 正文语义三重 OR，机械可判；`analyzing-*` 取证类不整类排除——仅当内容可复现为证据收据/证据包/Proof Card 增强且无检测告警/威胁猎捕/事件响应主目的时，走证据链增强通道条件吸收（E-3）。
4. **正文级**：Workflow 只进 `references/playbook.md` 知识文本（零可直接复制执行的引擎/工具裸命令）；Verification 必引注册 verifier_id，禁自由文本判成功；Prerequisites 零凭据字面量；When to Use 必含授权前提。

## 五、S3 落位（方案 §六 12 步，路由 skill-onboarding 六步）

按动作类型落位，目标 = 产出可被 `glue/run.py` 消费的执行契约（非登记层文档）：

- **增强** → 对应技能 `references/playbook.md` / `references/standards.md` 增段（头注登记外部源 provenance）；
- **优化** → 既有 `skill.yaml` 四段契约内提升；
- **补充** → `.agents/skills/<name>/` 固定目录树（四节 SKILL.md + skill.yaml + references/standards.md + references/playbook.md + scripts/ + assets/payloads/），S-EX-3 = 1 config 入口 + 1 映射条目；跨攻击面另走变更控制（ch03 §3.2）。

`skill.yaml` 机械适配（`glue/skillspec.py` 校验，三闸全过 = `load_skill_spec` + `compile_plan` + `verify_plan_hash`）：`action_ref` ∈ `config/actions/action_registry.yaml` 且 tier ∈ allowed_tiers；`success_signals` ∈ `config/orchestration/verifiers.yaml`（已注册 verifier_id）；`proof_requirements` ∈ `_PROOF_KINDS`（敏感数据类必含 command/transcript）；`evidence_requirements` ∈ `_EVIDENCE_REQS`；`on` ∈ `_ON_KEYS`；argv 整值绑定。三件登记（按需：意图映射 / 映射条目 / 引擎注册）+ `scripts/generate_index.py --write` 回填生成区（禁手改）。

## 五·补、S3′ 靶机内联验证门（Gate-INLINE-TARGET · 落位前强制）

> 用户 2027-01-02 拍板：后续 skill 导入「可以直接增加实际靶机的环境验证，增加导入效率，避免后续验证和修复的时间成本」。本门把 W0 反思波（PR #456：1 个独立波次 + 2 轮全量单发 ~30 min + 补丁）前移为**写 playbook 之前的一次只读事实核验**；需求级过程门，零 glue/CI 运行时语义，工具只落 `.planning/stages/<slug>/`（禁入 CI 验证通道）。

**声明式输入**：`.planning/archive/topics/cybersecurity-skill-import/stages/target_probe_matrix.yaml` —— `baseline`（W0 实测定版事实，复用禁重复验证）、`targets`（授权靶机，值段同 `config/targets/*.local.yaml`，零凭据）、`probe_paths` / `network_infra_ports`、`wave_targets`（波次 → 探针/承载 host_asset/适用规则，后续波次**只增行不改工具**）、`rules`、`live_fire`（opt-in 清单）。

**驱动**：`.planning/archive/topics/cybersecurity-skill-import/stages/inline_target_validate.py`，五子命令：

| 步 | 命令 | 产物 / 判据 |
|---|---|---|
| ① probe | `probe --wave <W>` | 只读 curl（argv-array）事实探针：http 面 status/content-type/`WWW-Authenticate`/SPA 回退/JSON 开放面/token 形态；network_infra 面 TCP 可达性 + 声明式 tool_scope（零扫描零利用）→ `target_fact_sheet_<w>.yaml` + 内嵌 `constraints` 写稿约束单 |
| ② pre | `gate --wave <W> --phase pre` | 事实单波次匹配 / 聚合事实齐 / 基线已复用 / 零凭据字面量 / 约束派生非空（写稿前） |
| ③ 落位 | S3 按 `constraints.require_any` 写增强段；`forbid_bare` 裸判据禁单独出现 | 一次写对，无事后补丁 |
| ④ post | `gate --wave <W> --phase post` | 承载 playbook 文本满足全部约束（必备锚 + 裸判据同窗护栏）；`self-test` 机械证明护栏能拒绝 W0 补丁前写法 |
| ⑤ livefire（opt-in） | `livefire --wave <W> --authorized <scope_id>` | 签 scope（fail-closed）→ 逐发 `glue/run.py` 唯一入口；缺 `--authorized` 即 `LIVEFIRE_DENIED rc=2`（**实弹波次单独授权**红线不变） |

**W0 三条实测教训已固化为机械规则**（`rules` 段，条件触发）：
- **R-CT**：`spa_fallback_present` → 增强段必含「内容分型过滤」/「content-type 核验」；裸「非 401/403 即开放面」无同窗锚即拒（SPA `text/html` 回退体系统性假阳性）。
- **R-CH**：`www_authenticate_present == false` → 必含 `WWW-Authenticate` / 「不发挑战」注记（方案播报语义仅适用发挑战目标）。
- **R-BOUND**：`auth_signing_surface_present == false` → 必含「无适用对象」/「禁伪验证」边界（JWT/令牌生命周期步无适用对象时禁伪验证）。
- **R-REACH**：network_infra 波次须把实测可达面写进增强段；**R-NOCRED**：事实单零凭据字面量机械断言。

**效率口径**：probe 为秒级只读探针 + 基线复用（W0 已验证事实不再复验），替代「写错判据 → 独立反思波 → 补丁 → 全量复验」；全量单发仍每波一次（S4 恒量），但**不再为修正追加第二轮**。授权面：探针属只读事实核验（W0 先例同型，不签 scope）；实弹仍须 `glue/run.py` + 签名 scope 单独授权。

## 六、S4 机械验证 + S5 门禁收口

**S4 验证**：`tests/governance/test_compatible_skill_template.py` + 定向测试（TDD 红→绿）；`inline_target_validate.py` 事实单与 `--phase post` 约束断言（S3′ 产物纳入门禁勾稽）；四命令 4/4 + validate glob 10/10 + `check_wake_words` 仍 7 词；全量单发 `scripts/run_full_suite.py`（单发禁并行；输出落盘文件捕获 SUITE_EXIT 行，防缓冲截断吞摘要）。新核对器只落 `.planning/stages/<slug>/` 作过程产物，禁入 CI 验证通道。

**S5 门禁与收口**：单技能最小集 = Gate-PILOT 13 项适配（方案 §六：四命令 / validate glob / 模板测试 / 索引无 diff / 唤醒词不变 / CI 四 job + 全量单发 EXIT 0 / admission_report 可复核 / glue 三闸 / 证据闭环 / cost ≤ 2 / 链完整性）；波次放量按方案 §十 各门。链完整性恒量：每波至少一条 `glue/orchestrate.py` `compile_static_path` 可编译端到端链（AI 面前段 → 传统 offender 后段 → 敏感数据终态确定性 verifier；跨面链挂 `sp_cross_surface_campaign`）。收口恒定路径：分支自最新 main 单链拉出 → PR → CI 四 job 全绿 → rebase merge → 账本决策行（append-only）+ `execution_log.jsonl` 事件；revert = 收口 PR 整体 `git revert`。

## 七、波次纪律（用户拍板恒量）

导入 → 验证 → 反思 → 优化 → 复验 → 放量（恒量不变）。首个候选全绿并复验符合预期后，才放量下一批；每波出口门全绿才进下一波；共享文件改动前登记占用；跨面项走变更控制，禁跨波抢跑。

**v1.1 反思前移**：W2+ 每波的「验证/反思/优化」不再另起独立波次，而是由 **S3′ 靶机内联验证门**在落位前一次性完成（probe 事实单 → constraints 写稿约束 → post 断言）；反思产物固化为 `rules`/`baseline` 供后续波次复用，避免重复验证与修复成本。独立实弹复验波次仅在用户单独授权时为增益复测保留。

## 八、红线速查（违者即停）

- **L0 七项**不可权衡：签名 scope fail-closed / `glue/run.py` 唯一入口 / V1 边集 / 证据链 canonical SHA-256 / 凭据不入库 / H0 硬边界 / O-01 载荷保真。
- 防御/检测/护栏禁导入（三层负向清单）；取证只走证据链增强通道。
- 零架构破坏：不改 glue/ 结构、不新增 surface_type 枚举、不改 engines.yaml schema、不改 V1 边集、不新增顶层目录、不新增唤醒词（必清 + 六词白名单）、归档件与冻结件只读、AGENTS.md 生成区仅脚本回填。
- 零裸命令字串；零外部语料正文复制入仓；零 latest；provenance 必带。
- 实弹一律 `glue/run.py` + 签名 scope 单独授权波次；ASR 增益只由授权实弹波次按 Wilson 区间复测（与基线 CI 重叠标不可判定），禁伪造分母或 token 计量。
- 命中 L0/L1（新增枚举 / 新 glue 模块 / 新门或管线语义 / 新顶层目录 / 新增唤醒词）即停 → ch00 §0.4 完整六步 + 拍板。

## 九、新会话开工提示词（整块拷贝）

```text
【redteam-forge · cyber-security 技能导入 新会话开工提示词 v1.1】
角色：redteam-forge 项目执行会话（先读 .planning/execution_status.md 现势定位；并发会话在跑则 git worktree 隔离）。
方法：按 .planning/documents/cybersecurity-skill-import-method.md 执行一轮导入（S0→S5 禁跳步；规格只引用其 §〇 权威路径，禁凭记忆复述）。
内联靶机门：每波 S3 落位前跑 .planning/archive/topics/cybersecurity-skill-import/stages/inline_target_validate.py（probe --wave <W> → gate --phase pre → 按 constraints 写稿 → gate --phase post）；矩阵只增行不改工具；实弹 opt-in 须 --authorized 单独授权。
语料源与候选：<由用户给出源目录与候选清单；未给则先只读扫描源目录出候选清单待确认>
规模：<单技能/≤2 资产走 L2 轻量通道；批量波次先 requirement-bootstrap 立项，格式基准 = 归档 offender-skill-import 四件套>
纪律：上游判定表 + admission_report.yaml 落 .planning/stages/<slug>/；TDD 红→绿；四命令 + validate glob + 全量单发全绿；分支自最新 main 拉出 → PR → CI 四 job → rebase merge 收口；账本 append-only。
红线：违者即停 = 方法手册 §八；实弹须 glue/run.py + 签名 scope 单独授权。
```

## 记录

- 2027-01-02 v1.1：用户「后续 skill 导入优化流程、直接增加实际靶机环境验证、避免后续验证和修复成本」→ 新增 §五·补 S3′ 靶机内联验证门（`target_probe_matrix.yaml` + `inline_target_validate.py` 五子命令 + W0 三条教训机械规则 R-CT/R-CH/R-BOUND），S2→S3 之间强制落位前事实核验；波次纪律反思前移、S4 纳事实单断言、§九 提示词升 v1.1。零架构语义改动（需求级过程门，核对器仍只落 stages/，禁入 CI 通道）、零实弹、零凭据入库。revert = 本收口 PR 整体 git revert。
- 2027-01-02 v1.0：用户「基于已闭环的 offender-skill-import 给一个如何导入 cyber-security 技能的方法」落盘；五阶段方法 = 归档方案 §三/§五/§五·补/§六/§七/§十 链路的 Phase B 沉淀（E-13 双重用途），承载物计数按现势实测（7 playbook / 11 契约 / 三态 20 行）；零架构语义改动、零实弹、零外部语料复制入仓。revert = 本收口 PR 整体 git revert。
