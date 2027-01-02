---
name: skill-onboarding
version: "1.1"
description: redteam-forge 扩展资产落位技能——新增攻击技能、引擎、载荷或映射条目，S-EX-3 扩展分级判定，或 SDE-B 起 skill.yaml 契约落位时使用：分级定位、命名预检、三件登记、载荷三件套、索引回填与验证收口，每步带完成判据。
---

# 扩展资产落位技能（skill-onboarding）

> 定位：流程封装入口，不是事实源。规格只引用架构 SSOT（`docs/architecture/INDEX.md`，§ 号冻结于 chapters/）章节号与 `AGENTS.md` 扩展规则原文；冲突以 SSOT 为准（§0.2），发现规格缺口走 dev-workflow P4，禁止就地私改。
> 落点：`.planning/skills/skill-onboarding/`（bookkeeping 层，入 git、不入分发面）；不得复制到 `.agents/skills/`（该目录为攻击技能资产面，受 §6.2 / V2 / G2 / G4 约束）。调用：dev-workflow P2 扩展类工单实施时执行本检查单（P2 步骤 4 指针集 = AGENTS.md 扩展规则 + SSOT §3.2/§3.4/§3.6/§7.3，本技能即其机械承载），或显式输入「按 skill-onboarding 落位」。
> 分工边界：dev-workflow 管扩展工单的编排与验收时机；本技能管「落位动作怎么做齐」的机械检查单；framework-review 管映射条目的周期复核（本技能只管首次登记）；文档面后置验证统一走 arch-ssot-governance 三命令（D-3 单一验证通道）。

## 一、何时用

- 新增攻击技能（`.agents/skills/<name>/`：SKILL.md + assets + references + scripts）
- 已知攻击面扩展（S-EX-3：1 配置 + 1 映射）或跨攻击面新技能（追加执行策略决策，走变更控制）
- 新增引擎注册（engines.yaml 条目）或载荷条目（载荷注册表三件套）
- `rules/framework-mapping.yaml` 新增映射条目（版本元数据齐备）
- SDE-B 起 `skill.yaml` 契约落位（manifest + SKILL.md 一致性，规格引用需求级设计章节号）

## 二、权威输入（只引用，不复述规格）

| 角色 | 路径 | 用途 |
|---|---|---|
| 架构 SSOT | `docs/architecture/INDEX.md`（§ 号冻结，正文 = chapters/） | §3.2 攻击面执行策略矩阵 / §3.4 engines.yaml schema / §3.6 载荷注册表 D13 / §7.3 命名 10 硬规则 / §0.4 变更控制；只引章节号 |
| 扩展规则 | `AGENTS.md`「Extension Rules」 | S-EX-3 分级承诺、命名评审入口、glue 威胁模型、载荷资产注册表原文 |
| 映射字段基线 | `rules/framework-mapping.yaml`（头注 + 既有条目形态） | 新增条目元数据：source_url / verified_at / 快照哈希 / ATLAS release |
| 索引回填 | `scripts/generate_index.py`（--write 回填 / --check 校验） | AGENTS.md 生成区唯一写入口（禁手改） |
| CI 门 | `.github/workflows/ci.yml` static-checks | V16 载荷门禁 / V2 索引一致性 / snake_case 单测 / G8 路径纪律 |
| 流程编排 | `.planning/skills/dev-workflow/SKILL.md` | P2 工单纪律、共享文件占用登记、单写者落账 |
| 自校验 | `scripts/validate_skill.py`（本技能） | 落位/结构/红线指针三闸自证（运行命令见脚本头注） |

## 三、核心流程（每步带完成判据）

### 3.1 扩展分级定位（S-EX-3）

- 判定扩展类型：已知攻击面新技能 = 1 配置入口 + 1 映射条目；跨攻击面新技能 = 追加 1 项执行策略决策（执行策略矩阵唯一出处 = chapters/03 §3.2），走变更控制；新增 surface_type 枚举值 = 禁直改，先走 §0.4 修订方案并递增版本号。
- 完成判据：报出分级结论 + 引用条款号；跨面/新枚举项冻结实现，待变更控制完成后回本流程续跑。

### 3.2 命名与落位预检

- 命名 10 硬规则逐条过（§7.3 唯一出处）：目录名 = frontmatter name = 全库引用名；发布面英文小写 snake_case；agent 编号、gitignore、术语表按原文核对。
- 落位 `.agents/skills/<name>/`（SKILL.md + assets + references + scripts）；SKILL.md 内禁出现绕过 `glue/run.py` 直连引擎 CLI 的命令（CLI 语法仅以引用方式出现且与配置模板一致）。
- 完成判据：命名逐条勾稽表落盘（过程产物）+ 目录树落位 + 禁绕行命令扫描零命中。

### 3.3 声明式登记（三件）

- config 入口（如 `glue/intent_to_cli.yaml` 意图映射）+ `rules/framework-mapping.yaml` 条目（版本元数据齐，禁 latest）+ `config/engines.yaml`（如涉引擎；结构变更递增 schema_version，R9）；三项共享文件改动前先按 dev-workflow 纪律在 `execution_status.md` 登记占用。
- 完成判据：三处登记齐、YAML 可解析、映射条目字段与既有形态一致（含 ATLAS release 版本号）。

### 3.4 载荷三件套（携带载荷时）

- 冻结核心 `.txt`（逐字节固定）+ `core_manifest.json`（SHA-256 加载复核，fail-closed）+ `variants.yaml`（声明式变体 prefix/suffix/params）；累计条目必须带 provenance 来源，禁 latest（§3.6 / D13）。
- 完成判据：core_manifest 校验绿 + `tests/test_payload_registry.py` 绿（与 CI V16 门禁同口径）。

### 3.5 索引回填与验证收口

- `python scripts/generate_index.py --write` 回填 AGENTS.md 生成区（禁手改）；触达 `docs/**` 时统一走 arch-ssot-governance 三命令（D-3 单一验证通道，禁私有检查逻辑）。
- 完成判据：`generate_index.py --check` 绿 + 定向测试绿 + git status 无方案外路径产物 + 跨面项已入《待拍板队列》或变更控制完成。

### 3.6 留痕收口

- 决策行/执行日志按 dev-workflow 单写者纪律落账（本技能不直写账本）；SDE-B 起 `skill.yaml` 落位另需 manifest 一致性测试与负例先行（规格引用需求级设计章节号）。
- 完成判据：日志行落盘 + CI 四 job 绿（合并面以 PR 为准）。

> **纠错回写薄指针（8.4 节）**：执行后交接物验真与错误结论回写按 `arch-ssot-governance/references/unified-format.md` 8.4 节 + `ops-improvement-loop` 决策表／五级分级；本技能既有判据／门／流水线零改动（热路径豁免 · ASR 影响: 需评估 · 证据完整性: 正向）。
> **确证行薄指针（8.5 节）**：完成声明／反思／纠正／核实须按 `arch-ssot-governance/references/unified-format.md` 8.5 节落 CERT 确证行（V|X|P 三态 + 证据指针 + 独立复核），禁裸声明与虚假反思／虚假纠正／虚假报告；本技能既有判据／门／流水线零改动（热路径豁免 · ASR 影响: 需评估 · 证据完整性: 正向）。


### 3.7 批量语料上游判定与波次队列（批量落位时）

- 触发：外部批量语料（多技能/多战术方向）导入或同批落位 ≥2 资产时，**先于 3.1** 执行上游判定，禁逐条直接进六步落位。
- 批量上游判定三判据（逐候选机械举证，禁人肉挑选）：①**去重对齐**——候选与既有承载物（契约/playbook/专用动作/登记面）逐一对照，命中即走增强/优化，禁平行新建；②**三态路由**——contract / routed_no_contract / knowledge_only 三态以现势资产派生口径为准，登记面只读对齐；③**整合代价评分**——`host_asset` 非空为硬前提，action_ref/verifier/surface_type/mapping/schema_delta 六项全低代价 = cost 1，每项高代价 +1，cost ≥ 3 退回登记层，禁为放量抬升代价。
- 波次队列：按「AI 面优先、传统面分期」与凭据导向优先级排波次；每波出口门全绿才放量下一波；波次间共享文件改动前登记占用；跨面项走变更控制，禁跨波抢跑。
- 完成判据：上游判定表（逐候选：既有承载 / 动作类型 / cost 分 / 波次归属）落盘 `.planning/stages/<需求 slug>/` 过程产物；波次分期与口径演进条目在册；异常形态显式登记，零静默丢弃。

## 四、红线（违者即停）

- 所有执行经 `glue/run.py`；新资产文档禁出现绕过 run.py 直连引擎 CLI 的命令。
- 禁先改实现后改文档：跨攻击面 / 新 surface_type 先走 §0.4 变更控制，禁直接动工。
- AGENTS.md 生成区禁手改（一律 `generate_index.py --write` 回填）；禁 latest 标签；provenance 必带。
- 冻结核心载荷逐字节固定（V16 fail-loud），场景差异仅走声明式变体。
- 共享文件（AGENTS.md / engines.yaml / intent_to_cli.yaml / framework-mapping.yaml / constraints.txt）改动前先登记占用。
- 本技能零运行时触达：不改 glue/config/engines/CI 结构逻辑；不注册 engines.yaml 自身。
- 新增 `.planning/skills/` 技能前先过 `.planning/README.md`「技能族登记与防通胀不建清单」，低频面禁预建技能（防技能通胀）。

## 五、产出落点

| 产出 | 落点 | 说明 |
|---|---|---|
| 技能资产 | `.agents/skills/<name>/` | 发布面（SKILL.md + assets + references + scripts） |
| 配置/映射登记 | `glue/intent_to_cli.yaml` · `rules/framework-mapping.yaml` · `config/engines.yaml` | 方案 §7.1 树内既有路径 |
| 载荷三件套 | `.agents/skills/<name>/assets/`（含 core_manifest.json + variants.yaml） | 冻结 + 溯源 |
| 索引回填 | AGENTS.md 生成区 | 仅经脚本 --write |
| 过程产物（勾稽表/清单） | `.planning/stages/<需求 slug>/` | bookkeeping 层 |

## 六、参考与验证脚本

- 自动验证：`.venvs/pyrit/Scripts/python.exe .planning/skills/skill-onboarding/scripts/validate_skill.py`（退出码 0 为通过）
- 交叉验证：`scripts/lint_arch_refs.py`（引用纪律全局面）+ `scripts/generate_index.py --check`（索引一致性）

## 记录

- 2026-12-25 v1.0 创建：技能缺口研判候补首选，用户 2026-12-25 授权新增（与 requirement-bootstrap 同批落盘）；承接 AGENTS.md 扩展规则与 SSOT §3.2/§3.4/§3.6/§7.3 的落位检查单；SDE-B 起 skill.yaml 契约面预留接口（规格以需求级设计章节号为准）。
- 2027-01-01 复用留痕（S4/ASR-N-01）：W2（10 行真实面专用动作 + 5 契约 action_ref 切换）与 W3（6 行契约升级动作 + 5 份新契约 + 三态登记）两执行体均按本技能六步落位，触发编排契约 P6 / ops-improvement-loop「≥2 执行体复用必晋升恒量」，S4 起 P6 落位动作固定路由本技能；恒量正文与 revert 路径见 S4 常态化维护手册 §二/§四（薄语义指针，需求闭环归档后由 archive/topics 对应 slug 承载；本行仅留痕，不复制规格）。
- 2027-01-01 v1.1（R2 增节 · offender-skill-import IMP-W0-01）：判定表末行「批量语料上游判定 / 波次编排」缺口机械举证（六步为单资产检查单，无批量去重/三态批量路由/波次队列语义）后启用 R2——增 3.7 节（批量三判据 + 波次队列 + 完成判据，L2 流程技能修订，规格引用需求级设计章节号不复述）；validate 配套断言 +7（4 锚点）；版本同步 README 7.1 与 linkage-map §二。零架构语义面改动、零新目录（R3 未启用）。
- 2027-01-02（纠错回写闭环 · L2 轻量 · 用户拍板四项推荐值）：接入 unified-format 8.4 节执行后纠错回写与交接物验真薄指针，全体技能生效；既有判据／门／流水线零改动（热路径豁免），未 bump 版本。
- 2027-01-02（确证行与反虚假闭环 · L2 轻量 · 用户拍板三项推荐值）：接入 unified-format 8.5 节确证行（CERT 三态）与反虚假三禁薄指针，全体技能生效；既有判据／门／流水线零改动（热路径豁免），未 bump 版本。
