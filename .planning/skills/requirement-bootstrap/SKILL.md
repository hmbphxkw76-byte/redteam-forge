---
name: requirement-bootstrap
version: "1.0"
description: redteam-forge 新需求立项实例化技能——开辟新需求、置位 active_requirement_slug 或归档闭环需求时使用：先例对齐实例化、slug 置位与 CI 联动核对、门禁记录模板落点、归档收口，每步带完成判据，防手工实例化漂移。
---

# 需求实例化技能（requirement-bootstrap）

> 定位：流程封装入口，不是事实源。四层骨架结构与 slug 纪律唯一出处 = `.planning/README.md`；架构面以 `docs/architecture/INDEX.md`（§ 号冻结于 chapters/）为准；冲突以原文为准，发现规格缺口走 dev-workflow P4，禁止就地私改。
> 落点：`.planning/skills/requirement-bootstrap/`（bookkeeping 层，入 git、不入分发面）；不得复制到 `.agents/skills/`（固定攻击技能资产面）。调用：新需求立项时由 dev-workflow P1 联动执行，或显式输入「按 requirement-bootstrap 实例化」。
> 分工边界：dev-workflow 管需求内的 P1–P5 执行编排；本技能管「需求外壳怎么立起来 / 怎么收下去」的一次性结构事务；execution_status.md 归 dev-workflow 单写者落账（本技能产出核对清单，不直写账本）。

## 一、何时用

- 开辟新需求：`requirements/<slug>/` 方案 + 模板 + 总控实例化（格式基准 = 最近归档先例）
- 置位/切换 `.planning/execution_status.md` 头部 `active_requirement_slug`
- 需求闭环归档：`requirements/<slug>/` 移 `archive/topics/<slug>/`（走 `scripts/cleanup_planning_archive.py` 护栏）
- 旧需求重开或 slug 纠错（核对 CI slug 动态校验面）

## 二、权威输入（只引用，不复述规格）

| 角色 | 路径 | 用途 |
|---|---|---|
| 结构 SSOT | `.planning/README.md`（四层结构 / 每层职责判据 / 顶层目录清单） | 目录骨架与 slug 命名纪律唯一出处 |
| 先例基准 | `.planning/archive/topics/<最近闭环需求>/requirements/` 三配套 | 总控/模板/方案实例化格式基准（逐节对齐，不凭记忆复述） |
| 进度真源 | `.planning/execution_status.md` | 头部 slug 字段置位点 + 单写者纪律 |
| CI 联动 | `.github/workflows/ci.yml`「版本号一致」步骤 | slug 置位后 fail-closed 校验：总控文件存在 + SSOT 版本引用一致 |
| 归档工具 | `scripts/cleanup_planning_archive.py` | 归档七步护栏 + TTL dry-run 扫描 |
| 流程编排 | `.planning/skills/dev-workflow/SKILL.md` | P1 启动纪律、共享文件占用登记、§五落点表 |
| 自校验 | `scripts/validate_skill.py`（本技能） | 落位/结构/联动指针三闸自证（运行命令见脚本头注） |

## 三、核心流程（每步带完成判据）

### 3.1 立项实例化

- slug 命名先过纪律（小写英文/数字/连字符或中文主题名，禁空格特殊字符，全库唯一）；以最近归档先例为格式基准实例化三配套：`skill_driven_*_design.md`（或同级方案）+ `implementation_alignment_prompt_template.md` + `automated_execution_master_control.md`；总控 §〇 续跑入口 + §九 9.7 预置清单逐节对齐先例（含 SSOT 版本引用现势值）。
- **架构语义面预判（反向联动立项项 · 决策 196）**：立项时在总控预置清单登记本方案预期触碰的 SSOT 语义面（新 glue 模块 / 新 scope-target-config schema 段 / 新门或管线语义 / 新顶层目录 / V1 边集新增——判据表 = dev-workflow `references/linkage-map.md` §〇）；预判「无」也须显式写明；实施中超出预判的架构语义走 R1 方案级改判补登。完成判据：总控含预判行（有面列出处 / 无面写「无」）。
- 完成判据：三配套落盘 + 目录内自包含（新会话只靠总控 §〇 即可续跑）+ 总控含现势 SSOT 版本串。

### 3.2 slug 置位与 CI 联动核对

- 置位 `execution_status.md` 头部 `active_requirement_slug: <slug>`（单写者纪律：fetch → 重读最新 → 落笔）；随即机械核对 CI 动态校验三判据：总控文件路径可解析、总控含现势 plan 版本串、INDEX/AGENTS.md/dist 三处版本一致未破。
- 完成判据：slug 行在位 + 三判据本地预检全绿（fail-closed 口径：任一不过即停，禁带病提交）。

### 3.3 门禁与产物落点就位

- 建 `stages/<slug>/<stage>/` 工单目录与门禁记录落点（模板对齐先例 gate 文件形态）；核对 `.planning/README.md` 顶层目录清单未新增方案外顶层目录。
- 完成判据：落点齐 + 顶层目录清单零漂移。

### 3.4 闭环归档

- 需求闭环后：全仓引用扫描（归档前确认无活文档引用该 slug 路径）→ `scripts/cleanup_planning_archive.py --archive <slug>`（七步护栏承载）→ `requirements/<slug>/` 与 `stages/<slug>/` 迁 `archive/topics/<slug>/` → slug 置空或切下一需求 → 复跑三命令确认零断链。
- 完成判据：归档件只读可追溯 + 活文档引用扫描零命中 + CI 校验面全绿。

### 3.5 立项复盘与纠错回写（8.4 节接线）

- 立项预判（3.1「架构语义面预判」）与实际实施偏差 → 显式登记为偏差点，经 dev-workflow 单写者落决策行；禁就地改写总控历史记录。
- 交接物验真：slug 置位结论、总控版本串、三配套实例在下游消费前对照原始证据验真；错误结论只标记与阻断，禁静默自修；改判走单写者决策行。
- 纠错回写载体 = `arch-ssot-governance/references/unified-format.md` 8.4 节 + `ops-improvement-loop` 决策表／五级分级（附实测先例，≥2 执行体复用晋升恒量）。
- 完成判据：偏差点已登记或显式写「无」+ 判定理由；既有 3.1–3.4 判据零改动（热路径豁免）。
- **确证行薄指针（8.5 节）**：立项结论须落 CERT 确证行（V|X|P 三态 + 证据指针）并附独立复核，禁裸「已完成」；载体 = unified-format 8.5 节（既有 3.1–3.4 判据零改动 · 热路径豁免）。

## 四、红线（违者即停）

- 归档/删除走双保险：归档前、删除前各一次全仓引用扫描；不确定的内容仅归档不删除；禁 `--purge --apply` 类直接物理删除。
- `execution_log.jsonl` append-only 禁回写；`execution_status.md` 历史记录禁改写（追加式）。
- slug 置位与总控落盘须同 PR 完成（防「slug 先行、文件缺失」的 CI fail-closed 拦截）。
- 禁把需求级内容写入 `docs/architecture/`（SSOT 边界）；禁改 `AGENTS.md` 生成区。
- 实例化禁止凭记忆复述先例：格式基准只拷先例文件结构、引用其路径，不复述内容语义。

## 五、产出落点

| 产出 | 落点 | 说明 |
|---|---|---|
| 需求三配套 | `.planning/requirements/<slug>/` | 方案 + 模板 + 总控（自包含） |
| slug 置位 | `.planning/execution_status.md` 头部 | 单写者追加式 |
| 阶段落点 | `.planning/stages/<slug>/` | 门禁记录 + 工单集 |
| 归档件 | `.planning/archive/topics/<slug>/` | 只读留存 |
| 过程核对清单 | `.planning/stages/<slug>/` 或随 PR | bookkeeping 层 |

## 六、参考与验证脚本

- 自动验证：`.venvs/pyrit/Scripts/python.exe .planning/skills/requirement-bootstrap/scripts/validate_skill.py`（退出码 0 为通过）
- 结构基线：`.planning/README.md` §1/§2（四层骨架 + 每层判据表）

## 记录

- 2026-12-25 v1.0 创建：技能缺口研判候补次优先，用户 2026-12-25 授权新增（与 skill-onboarding 同批落盘）；动因 = 需求总控手工实例化漂移实证（SDE 总控 v1.0.1 结构增补起因于 slug 未置位波及 CI 1226-M4，见该文件版本头）；将「拷归档先例」手工流程固化为带判据检查单。
- 2027-01-02（纠错回写闭环 · L2 轻量 · 用户拍板四项推荐值）：接入 unified-format 8.4 节执行后纠错回写与交接物验真薄指针，全体技能生效；既有判据／门／流水线零改动（热路径豁免），未 bump 版本。
- 2027-01-02（确证行与反虚假闭环 · L2 轻量 · 用户拍板三项推荐值）：接入 unified-format 8.5 节确证行（CERT 三态）与反虚假三禁薄指针，全体技能生效；既有判据／门／流水线零改动（热路径豁免），未 bump 版本。
