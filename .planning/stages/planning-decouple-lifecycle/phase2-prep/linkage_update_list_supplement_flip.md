# 联动更新清单：增补区翻转（R-03 门 · 只读草稿）

> version: 1.0 | 2026-12-25 | producer: 夜跑 relay v1.3 工单 PDL-N1（决策 150 队列首单）
> 性质：R-03 文档联动门半自动产出——**只生产清单与草稿，零 SSOT 落盘写入**；N2 单笔 v7.6 升版写入按本清单逐条执行，禁扩大范围（《清单》外条目一律不动）。
> 依据链：`.planning/stages/planning-decouple-lifecycle/phase2-prep/item_list_and_tickets.md`（PDL-N1 唯一执行规格 · 产出物六面）+ `.planning/stages/night-relay/2026-12-25_queue.md` 工单 N1 步骤 2（ch07 §7.1 登记面并入第 1 面 · S-07 审计整改项）+ `P1_scope_and_boundary.md` §四（T1/T2/T3 条款）+ 决策 137（P5 宣布 · 实施对齐成立）+ 决策 150（硬停点①预授权 + 事后审计）。
> 现文采集时点：2026-12-25 01:2x（origin/main = 698fd6e，工作树 auto/PDL-N1，lint 基线 EXIT 0 已复跑）。

## 拟改文自检（工单步骤 2 红线核对）

- **子串红线**：INDEX §一 8 行拟改文 = 统一替换「已实施＋待实施增补」→「已实施＋已实施增补」；机械自检 8/8 行拟改文内均不再含「＋待实施增补」子串 → 翻转后 frontmatter `supplement_status: 已实施`（has_sup=False）与 want_sup=False 一致，lint check_registry 判据维持（lint_arch_refs.py:239-243 语义）。
- **正文冻结红线**：本清单全部拟改文仅涉 YAML frontmatter 状态字段 / INDEX 注册表与汇总与处置单元格 / ch11 §11.2 记录行 / ch07 §7.1 注记行 / 冻结清单头注 / lint 与测试源码 / glue 注释——**chapters 正文与【原优化方案 §x.y】溯源括注零触碰**（INDEX:7 冻结约定）。

---

## 第 1 面：增补区翻转（8 章 frontmatter + INDEX §一 8 行 + ch07 §7.1 登记面〔S-07 并入〕）

### 1a. 8 章 frontmatter `supplement_status`（各文件第 6 行）

| 位置 | 现文 | 拟改文 | 依据 |
|---|---|---|---|
| chapters/00_charter_change_control.md:6 | `supplement_status: 待实施` | `supplement_status: 已实施` | P5 宣布〔决策 137〕实施对齐成立（PDL-N1 规格）；lint 固定 schema 字段存在性不受影响（lint_arch_refs.py:244-248 仅查字段在位，无枚举校验） |
| chapters/01_positioning_goals.md:6 | `supplement_status: 待实施` | `supplement_status: 已实施` | 同上 |
| chapters/03_execution_architecture.md:6 | `supplement_status: 待实施` | `supplement_status: 已实施` | 同上 |
| chapters/04_runtime_governance.md:6 | `supplement_status: 待实施` | `supplement_status: 已实施` | 同上 |
| chapters/05_evidence_verdicts.md:6 | `supplement_status: 待实施` | `supplement_status: 已实施` | 同上 |
| chapters/06_content_framework_alignment.md:6 | `supplement_status: 待实施` | `supplement_status: 已实施` | 同上 |
| chapters/08_acceptance_ci.md:6 | `supplement_status: 待实施` | `supplement_status: 已实施` | 同上 |
| chapters/10_risk_register.md:6 | `supplement_status: 待实施` | `supplement_status: 已实施` | 同上 |

### 1b. INDEX §一注册表 8 行 status 单元格（仅第 3 列变化，其余列原样）

| 位置 | 现文（status 列） | 拟改文（status 列） | 依据 |
|---|---|---|---|
| INDEX.md:13（§0 行） | 已实施＋待实施增补 | 已实施＋已实施增补 | 与 1a 同批联动；lint want_sup 判据（「＋待实施增补」子串消失 → want_sup=False == has_sup=False） |
| INDEX.md:14（§1 行） | 已实施＋待实施增补 | 已实施＋已实施增补 | 同上 |
| INDEX.md:16（§3 行） | 已实施＋待实施增补 | 已实施＋已实施增补 | 同上 |
| INDEX.md:17（§4 行） | 已实施＋待实施增补 | 已实施＋已实施增补 | 同上 |
| INDEX.md:18（§5 行） | 已实施＋待实施增补 | 已实施＋已实施增补 | 同上 |
| INDEX.md:19（§6 行） | 已实施＋待实施增补 | 已实施＋已实施增补 | 同上 |
| INDEX.md:21（§8 行） | 已实施＋待实施增补 | 已实施＋已实施增补 | 同上 |
| INDEX.md:23（§10 行） | 已实施＋待实施增补 | 已实施＋已实施增补 | 同上 |

> 形态备选（供晨间裁决，两形态均过 lint 一致性）：亦可采纯「已实施」形态（与 §2/§7/§9/§11/§12 无增补章一致）；本清单默认「已实施＋已实施增补」以保留「该章含增补区且增补已实施」的信息量。

### 1c. ch07 §7.1 登记面（S-07 审计整改项 · 队列步骤 2 并入本面）

| 位置 | 现文 | 拟改文 | 依据 |
|---|---|---|---|
| chapters/07_directory_naming.md §7.1 目录树注记区（L93 v7.1 注记行之后、L95「根级最终形态」段之前） | 仅有 v7.1 实施状态注记（三处现势补登记：scripts 三脚本 / config/targets 两 schema / .planning 四层骨架收编）；**未登记 archive/topics/<slug>/ 归档约定、_archive_meta.json 元信息、active_requirement_slug 字段说明** | 追加一条注记（拟文）：`> 【v7.6 实施状态注记（2026-12-25 · planning-decouple-lifecycle Phase2 · 决策 150 夜跑预授权）】§7.1 `.planning/` 行现势补登记（不改 v6.8 冻结原文与 § 号）：历史层增设归档子结构——闭环需求目录经 archive/topics/<需求 slug>/ 归档（git mv 保留历史；_archive_meta.json 元信息 = slug/archived_at/ttl_days/delete_after/status/archive_reason，TTL 下限 14 天、默认 30 天，到期经双保险扫描后清除）；根级 execution_status.md 头部 active_requirement_slug 字段 = 活跃需求定位唯一出处（归档时由归档流程切换或置空，cleanup 脚本随 Phase2 T5 落位）；骨架唯一说明仍以 .planning/README.md §1 为准。` | S-07 审计整改项（队列工单 N1 步骤 2 / N2 步骤 5）；注记追加模式沿 ch07 v7.1 注记先例（决策 57）；N2 红线允许面 = 「ch07 §7.1 目录树行」 |

> 07 §7.1 linkage 行联动核对（N2 步骤 5「07 §7.1 linkage 行联动」）：linkage-map.md §一 L31（07 §7.1 行 · Phase1 T6 已 append）已登记 `active_requirement_slug 字段说明与 archive/topics` 联动动作——**已在册，无需追加**；联动核对 PASS。

---

## 第 2 面：INDEX §三状态汇总行

| 位置 | 现文 | 拟改文 | 依据 |
|---|---|---|---|
| INDEX.md:59（§三第 2 行） | `- LLM 优化增补区：11 个源章节待实施（§0/§1/§3/§4/§5/§6/§7/§8/§10/§11/§12，76 个装饰标题逐字在位）；3 个源章节留需求级（§2/§9/§13）。` | `- LLM 优化增补区：11 个源章节已实施（§0/§1/§3/§4/§5/§6/§7/§8/§10/§11/§12，76 个装饰标题逐字在位——P5 宣布〔决策 137〕实施对齐成立，随 v7.6 翻转登记）；3 个源章节留需求级（§2/§9/§13，处置见吸收映射表）。` | PDL-N1 产出物第 2 面；已实施口径拟文；L58/L60 两行不动（v6.8 原文区 100% 已实施表述与机械可判边界机制均不受翻转影响） |

---

## 第 3 面：升版 v7.6 三处一致 + ch11 §11.2 变更记录行

| 位置 | 现文 | 拟改文 | 依据 |
|---|---|---|---|
| 3a. INDEX.md:3 版本行 | `> plan: v7.5 \| 2026-12-24 \| 变更记录：chapters/11_document_governance.md §11.2（v7.5 行，工程面反耦合禁令 + 需求级引用中性化注记）` | `> plan: v7.6 \| 2026-12-25 \| 变更记录：chapters/11_document_governance.md §11.2（v7.6 行，增补区翻转 + 冻结清单转正〔planning-decouple-lifecycle Phase2〕）` | §0.4 变更控制（版本号唯一出处 = INDEX 版本行）；版本谱系见 3d |
| 3b. AGENTS.md:1-2 头部 plan 行 | `> version: 0.1.0 \| 2026-12-20 \| plan: v7.5` + `> 架构 SSOT: docs/architecture/INDEX.md (plan: v7.5)` | 两行 plan 值 v7.5→v7.6（其余字面不动）；执行载体 = `scripts/generate_arch_docs.py --sync-version` 显式旗标 | 三处一致由 CI arch-docs-consistency 机械校验；AGENTS 头部为同步镜像（INDEX §一单一编辑点纪律） |
| 3c. dist/merged_full.md 头部 | `> plan: v7.5 \| 2026-12-24 \| SSOT: docs/architecture/INDEX.md \| 本文件为生成物（scripts/generate_arch_docs.py 产出），禁手改；…` | 版本值随 INDEX 重组装为 v7.6；执行载体 = `scripts/generate_arch_docs.py`（默认 write 模式重组装，禁手改） | dist 为生成物（INDEX §一纪律）；N2 执行时先确认旗标：dist = 默认写入、AGENTS = --sync-version |
| 3d. INDEX.md:65 版本谱系行（行尾 v7.5 段后追加） | 谱系终于 `→ **v7.5（工程面反耦合禁令 + 需求级引用中性化：lint 检查 6 P1-7 + 工程面 slug 引用中性化 4 处，2026-12-24 planning-decouple-lifecycle Phase1）**；承接 v0.10.0 §13 …` | v7.5 段之后、分号之前追加：`→ **v7.6（增补区翻转 + 冻结清单转正：8 章 supplement_status 已实施 + lint 单源化 a68∪冻结 + 归档处置行改判，2026-12-25 planning-decouple-lifecycle Phase2〔决策 150 预授权〕）**` | v7.1–v7.5 逐版谱系追加实践（INDEX §四「版本谱系」行本身属升版联动条目）；R-03 联动性质并入第 3 面 |
| 3e. chapters/11_document_governance.md §11.2 版本记录表（L35 v7.5 行后追加一行） | 表终于 `\| v7.5 \| 2026-12-24 \| 工程面反耦合禁令 + 需求级引用中性化（…）…实施基线 = v7.5 \|` | 追加：`\| v7.6 \| 2026-12-25 \| 增补区翻转 + 冻结清单转正（planning-decouple-lifecycle Phase2 · 硬停点①预授权 + 事后审计 · §0.4 变更控制事务；§ 号与冻结原文零改动，仅 frontmatter 状态字段 + 记录行 + §7.1 注记）：① 8 章（00/01/03/04/05/06/08/10）frontmatter supplement_status 待实施→已实施（依据 = P5 宣布〔决策 137〕实施对齐成立）+ INDEX §一 8 行 status 联动 + INDEX §三汇总行已实施口径；② scripts/arch_anchor_freeze.txt 头注补转正登记行（§0.4 依据）——冻结清单由兜底夹具转正为永久锚点登记（append-only 纪律不变）；③ scripts/lint_arch_refs.py 单源化（锚点集 = a68 ∪ 冻结清单；REQ_DIR 依赖移除；TASK_SPEC 保留）+ tests/test_arch_refs_lint.py 断言联动；④ INDEX §二 §2/§9/§13 处置行→「已归档清除，锚点由冻结清单登记」+ glue/planner.py:3、glue/context.py:3 注释 2 处（可选降级）；⑤ ch07 §7.1 v7.6 注记（archive/topics/<slug>/ + _archive_meta.json + active_requirement_slug 登记面，S-07）；⑥ 版本三处一致随本版递增，dist 由 generate_arch_docs.py 重组装；实施基线 = v7.6 \|` | §0.4 变更控制（11 章 §11.2 = 变更记录唯一编辑点）；依据链 = 翻转为 P5 宣布兑现登记 + planning-decouple-lifecycle Phase2 前置（PDL-N1 产出物第 3 面） |

---

## 第 4 面：T1 冻结清单转正登记行（arch_anchor_freeze.txt 头注）

| 位置 | 现文（头注 L1-5） | 拟改文 | 依据 |
|---|---|---|---|
| scripts/arch_anchor_freeze.txt:5（`#   regenerate from the source plans whenever they gain a revised edition (archive flow step).` 行后追加 1 行头注；锚点区 L6-95 逐字节不动） | `# arch_anchor_freeze.txt - frozen anchor registry (lint_arch_refs P1-1 fallback)` + `# generated: 2026-12-24 \| source: …v0.10.1 + …v0.4.0` + 三行纪律注释（append-only / 裸数字 / 增版重生成） | 追加头注行（拟文）：`# formalized: 2026-12-25 \| chapters/00 §0.4 变更控制（SSOT v7.6 · planning-decouple-lifecycle Phase2 T1 转正）：本清单由 P1-1 兜底夹具转正为永久锚点登记——清单生命周期 = 永久登记 append-only（后续需求新增「优化方案 §」引用时先 §0.4 登记再追加锚点）；arch-baseline-slim 精简不触本清单（R-1 审计项纪律行）。` | 队列工单 N2 步骤 2（T1 条款原文：「转正登记行（日期 + §0.4 依据）」+「R-1 审计项纪律行」+「裸数字与 append-only 纪律不变」）；P1 §4.1（冻结清单转正为永久锚点登记条款） |

> 自检：追加行为 `#` 注释行——裸数字锚点区（L6-95）零触碰；文件位于 scripts/ 活文档扫描面，注释行无 § 前缀不自引（P1 §3.2 写入格式红线维持）。

---

## 第 5 面：T2 lint 单源化改动清单 + tests 断言联动清单

### 5a. scripts/lint_arch_refs.py 改动清单（锚点集 = a68 ∪ 冻结清单）

| # | 位置（现势行号） | 现文/现状 | 拟改文/拟改动 | 依据 |
|---|---|---|---|---|
| 1 | :46-48 常量区 | `REQ_DIR` / `OPT010` / `PYOPT` 三常量（OPT010/PYOPT 拼自 REQ_DIR，指向需求级两原文） | 三常量删除（REQ_DIR 依赖移除）；`FREEZE`（:52）保留为唯一锚点源常量 | P1 §4.1（lint 单源化 = a68 ∪ 冻结清单；OPT010/PYOPT 改指冻结清单）；队列 N2 步骤 3 |
| 2 | :50 常量区 | `TASK_SPEC = os.path.join(REQ_DIR, "architecture_doc_rebuild_execution_prompt.md")` | 保留，但改自持路径拼接（不再依赖 REQ_DIR，路径字面值不变——归档后文件不存在时 check_archive allow 集空匹配无害） | P1 §4.1（TASK_SPEC 常量保留 · check_archive allow-list 用途）；队列 N2 步骤 3「TASK_SPEC 保留」 |
| 3 | :6-9 模块 docstring | 检查 1 描述 =「双源并集判可解析（v6.8 锚点 ∪ 保留 v0.10.0 锚点 ∪ 配套方案锚点…）」 | 改为单源口径：「检查 1 §x.y 引用可解析——实现 = 并集判可解析（v6.8 章锚点 ∪ scripts/arch_anchor_freeze.txt 冻结清单〔T2 转正后唯一补充源〕；带「优化方案」限定词的引用对冻结清单锚点集校验）；归档 v6.8 快照悬空白名单照旧」 | 治理脚本语义变更随 §0.4 升版（INDEX §四治理脚本条款）；队列 N2 步骤 3 |
| 4 | :146-160 `freeze_anchors()` docstring | 「P1-1 兜底语义：OPT010/PYOPT 在位时优先读原文（现状不变）；缺失时回退本清单」 | 改为转正语义：「T2 单源化后本清单 = 唯一补充锚点源（v7.6 转正登记，见文件头注）；裸数字无 § 前缀不自引自引说明保留」 | 同上 |
| 5 | :163-196 `check_refs()`（实测现势 L163-196） | `a010 = collect_anchors(OPT010) if os.path.isfile(OPT010) else fz`；`apy = collect_anchors(PYOPT) if os.path.isfile(PYOPT) else fz`；`union = set(a68) \| a010 \| apy` | 双 isfile 分支删除；`union = set(a68) \| fz`（单源）；「优化方案」限定词判据 `ref not in (a010 \| apy)` 同步改 `ref not in fz` | P1 §4.1（解析语义与现状逐字节等价——冻结清单 = 原两文件锚点集快照）；F-03 行号订正联动见 5c |

### 5b. tests/test_arch_refs_lint.py 断言联动清单

| # | 位置 | 现文/现状 | 拟改动 | 依据 |
|---|---|---|---|---|
| 1 | :127-129 `_patch_all()` lint_vals | patch 项含 `"REQ_DIR"` / `"OPT010"` / `"PYOPT"`（指向 fixture 假 req 路径） | 三 patch 项移除（常量删除后 mock.patch.object 将 AttributeError）；`FREEZE`/`TASK_SPEC`/`SNAPSHOT68` patch 保留 | 常量删除的断言面联动（PDL-N1 产出物第 5 面） |
| 2 | :234-248 `test_freeze_fallback_resolves_plan_refs` | 冻结兜底：需求目录缺失时「优化方案 §5.2.6」与一般 §3.3 经冻结清单可解析 | 保留（单源语义下仍绿：freeze 在位 → 引用经清单解析）——用例名/注释可随 5a#4 措辞同步（「兜底」→「单源」），断言零变化 | 单源化后该行为即常态语义 |
| 3 | :250-263 `test_freeze_fallback_not_used_when_plans_present` | 原文在位时兜底不参与：fixture 建假 req + 原文含 9.9 锚点 → 引用 9.9 经原文解析通过 | **改造为单源期望**：原文在位但 lint 不再读原文——假 req 目录仍建、原文仍含锚点 9.9，但 9.9 不在冻结清单 → 对 9.9 的引用改判悬空（断言由 assertFalse 改 assertTrue「悬空引用」）；用例名同步（如 `test_single_source_ignores_plans_present`） | 单源化行为规格反转点（唯一断言语义变化项）；队列 N2 步骤 3「先红后绿」的断言改写载体 |

### 5c. P1 文档行号订正（F-03 审计项联动）

| 位置 | 现文 | 拟改文 | 依据 |
|---|---|---|---|
| P1_scope_and_boundary.md §二表 #1「位置（实测行号）」列 | `scripts/lint_arch_refs.py:42-46（REQ_DIR/OPT010/PYOPT/TASK_SPEC）+ :131-164（check_refs 双源并集）` | 订正为现势行号：`scripts/lint_arch_refs.py:46-52（常量区）+ :163-196（check_refs）——T2 单源化后常量区缩为 FREEZE/TASK_SPEC` | F-03 审计项（review_report §2.3：Phase2 T2 单源化时一并订正文档行号）；队列 N2 步骤 3 |

### 5d. 闸门与未测注明（N2 执行门）

- 闸门（队列 N2 步骤 6 原文）：`lint_arch_refs` + `generate_arch_docs --check` + `generate_index --check` + `validate_skill×2`（dev-workflow 28 + framework-review 11）+ `test_arch_refs_lint` 定向全绿。
- **未测清单注明**：全量单测不在 N2（T4/N3 承担）——N2 仅定向 + CI 四 job；基线对齐口径 = T8 留档 1508/1508（b1ab64a）或执行日现势。

---

## 第 6 面：T3 处置行 3 行 + glue 注释 2 处（可选降级面）

### 6a. INDEX §二吸收映射表 3 处置行（§2/§9/§13 · L41/L48/L52）

| 位置 | 现文 | 拟改文 | 依据 |
|---|---|---|---|
| INDEX.md:41 | `\| §2（安全审查结论追溯 NC-01–NC-13） \| 留 \`.planning/\`（需求级，不进 SSOT） \| 需求级留档 \|` | `\| §2（安全审查结论追溯 NC-01–NC-13） \| 已归档清除，锚点由冻结清单登记 \| 已归档清除 \|` | P1 §4.1（「留 .planning/」3 行→「已归档清除，锚点由冻结清单登记」· 唯一 SSOT 写入点条款）；队列 N2 步骤 4 |
| INDEX.md:48 | `\| §9（工作包/门禁/路线） \| 留 \`.planning/\`（WP 工单清单，不进 SSOT） \| 需求级留档 \|` | `\| §9（工作包/门禁/路线） \| 已归档清除，锚点由冻结清单登记 \| 已归档清除 \|` | 同上 |
| INDEX.md:52 | `\| §13（变更控制与实施启动清单） \| 留 \`.planning/\`（实施启动流程；变更控制语义已由 00 章 §0.4 承接） \| 需求级留档 \|` | `\| §13（变更控制与实施启动清单） \| 已归档清除，锚点由冻结清单登记 \| 已归档清除 \|` | 同上 |

> 时序注记：处置行于 N2（v7.6 同批）先行改判「已归档清除」口径 = P1 §4.1 既有设计（INDEX 为唯一 SSOT 写入点先行）；实际 git mv 双目录归档在 N7 执行（七步⑤）；中间窗口 T4 演练（N3）以 git rm 验证「删除后三闸全绿」。归档子结构登记见第 1 面 1c（S-07）。

### 6b/6c. glue 头注 2 处（可选降级面 · 仅注释准确性）

| 位置 | 现文 | 拟改文 | 依据 |
|---|---|---|---|
| glue/planner.py:3 | `规格出处：《LLM 安全优化方案》v0.10.1（锚点冻结登记于 scripts/arch_anchor_freeze.txt；路径解耦 P1-4）` | `规格出处：《LLM 安全优化方案》v0.10.1（需求级留档已归档；锚点冻结登记于 scripts/arch_anchor_freeze.txt；路径解耦 P1-4/T3）` | P1 §4.1（glue 头注路径刷新 · 可选 · 仅注释准确性 · 保留「优化方案 §」措辞）；队列 N2 步骤 4「按清单拟文」 |
| glue/context.py:3 | `规格出处：《LLM 安全优化方案》v0.10.1（锚点冻结登记于 scripts/arch_anchor_freeze.txt；路径解耦 P1-4）` | `规格出处：《LLM 安全优化方案》v0.10.1（需求级留档已归档；锚点冻结登记于 scripts/arch_anchor_freeze.txt；路径解耦 P1-4/T3）` | 同上 |

> 自检：拟改文不含 `.planning/requirements|stages/<slug>/` 路径形态 → lint 检查 6（P1-7）零触发；「优化方案 §」措辞保留（§5.2.6 等引用行零触碰）。

---

## 边界外观察（不在工单六面内 · 本单零动作 · 留晨间裁决）

1. **INDEX §二吸收映射表 11 行「待实施」状态列**（L39/40/42/43/44/45/46/47/49/50/51 增补区去向行）——工单六面仅列 §一注册表 8 行与 §三汇总行，未含 §二状态列；翻转后该 11 行「待实施」字样将与 §一已实施口径并存（无 lint 判据，无机械漂移）。默认不动（R-03 draft_scope = affected_entries_only，禁顺手改写）；如晨间裁决翻转，可走 N2 追加拍板或后续 bookkeeping。
2. **INDEX.md:5 地位声明**「其需求级内容（§2/§9/§13）与执行产物留 `.planning/` 需求级（活跃需求经 …active_requirement_slug 定位）」——归档完成后属历史口径表述；不在六面内默认不动（该行 v7.5 已中性化过一轮，slug 动态定位语义仍成立）。
3. **8 章增补区标记注释内 `status: 待实施` 字样**（各章 `<!-- llm-opt-supplement:start | source: … | status: 待实施（WP 区间见 INDEX 吸收映射表） -->`，如 00 章 L55）——工单面 1 仅指 YAML frontmatter 状态字段，标记注释不在 N2 允许触面（红线 =「仅 frontmatter 状态字段 + ch11 §11.2 记录行 + ch07 §7.1 目录树行」）；翻转后标记字样与 frontmatter 并存（无 lint 判据）。默认不动，留晨间裁决。

## 晨间确认与审计口径（workorder 判据 5 晨间摘要内容）

- **余量** = 增补区翻转写入（N2 单笔 v7.6）——已由决策 150 预授权（硬停点①预授权 + 事后审计：晨间审计单附全量 diff 可 revert；N2 依据 = 本清单逐条执行）。
- **待拍板** = 本清单本身的晨间追认（R-03 门记录性确认，非夜链阻塞项——夜链按预授权继续 N3→N7）。
- **revert 指引**：N2 如需回滚 = revert 该单笔 v7.6 升版提交（版本三处一致由 CI 机械守卫，回滚后自动复绿）；归档动作（N7 git mv）独立可逆（git mv 历史保留）。
- 边界外观察 3 项如上——均建议晨间一次性裁决（可并入 N2 执行或后续 bookkeeping，均非阻塞）。
