# P1 范围与边界 — .planning 解耦与需求生命周期（planning-decouple-lifecycle）

> version: 0.1.3 | 2026-12-24 | slug: `planning-decouple-lifecycle`
> 状态: P1 立项边界（待用户确认后进入工单拆分）
> 优先级: P0（三个治理需求的地基；Phase1 可立即启动）
> 依赖: Phase1 无硬前置（建议与主控会话错峰，避开夜跑/全量测试窗口）；Phase2 需 `llm-security-optimization` P5 闭环
> 决策优先序: ASR > 执行效率 > 最佳实践（本需求为治理效率类，不直接增益 ASR）

---

## 一、定位与目标

把 `.planning/` 从"被 CI/lint/dev-workflow 硬依赖的伪工作区"解耦为真正的临时工作区，并建立「闭环归档 → TTL 自动删除」机制。目标终态：

1. 需求目录闭环后一条命令归档（落 `archive/topics/<slug>/`，沿用 dev-workflow §五既有约定）
2. TTL 到期后自动清除，删除前双保险扫描保证零活引用
3. 全程不影响 glue 运行时与 CI 四 job

## 二、现状硬依赖盘点（2026-12-23 实测）

| # | 依赖点 | 位置（实测行号） | 性质 | 解耦动作 |
|---|---|---|---|---|
| 1 | lint 双源锚点硬读需求文件 | `scripts/lint_arch_refs.py:46-52（常量区）+ :163-196（check_refs）——T2 单源化后常量区缩为 FREEZE/TASK_SPEC`（12-23 立项时点原记 :42-46/:131-164，Phase1 改造后移位，F-03 订正） | CI `arch-docs-consistency` 依赖；删文件不崩（有 `isfile` 守卫）但锚点集变空 → 全库「优化方案 §x.y」判悬空 → CI 红 | Phase1 冻结清单兜底；Phase2 单源化 |
| 2 | CI grep 总控文件 | `.github/workflows/ci.yml:118`（`grep -q "v$VER" .planning/requirements/llm-security-optimization/automated_execution_master_control.md`） | 版本一致性校验（`check_versions` 覆盖三处）**兼带"三配套联动升版"机械守卫** | Phase1 **动态化（非删除）**：解析 `active_requirement_slug` 动态 grep 当前总控，slug 空则跳过 |
| 3 | dev-workflow 硬编码 slug | `.planning/skills/dev-workflow/SKILL.md` §二权威输入表 + `scripts/validate_skill.py`（2 处路径断言） | 流程权威输入 | 改读 `active_requirement_slug` |
| 4 | glue 头注路径引用 | `glue/planner.py:3`、`glue/context.py:3` | 注释溯源（零运行时影响，但属活文档被 lint 扫描） | 改描述性引用 |
| 5 | INDEX 留档设计 | `docs/architecture/INDEX.md:54`（「引用仍指向该留档原文（未删除）」） | 有意的溯源策略 | Phase2 拍板改判（§0.4） |

**运行时安全性结论**：全库 grep 证实 glue 对 `.planning` 仅有头注释引用，无任何 `import`/`open()` → 删除需求目录不影响程序功能；影响面仅在 CI 治理层。

## 三、Phase1 解耦改造（可立即启动，§0.4 小升版）

### 3.1 改动清单

| # | 改动 | 文件 | 要点 |
|---|---|---|---|
| P1-1 | 冻结锚点清单机制 | `scripts/arch_anchor_freeze.txt`（新）+ `lint_arch_refs.py` | 见 3.2 |
| P1-2 | CI grep 动态化（**非删除**） | `ci.yml:118` | bash 解析 `execution_status.md` 的 `active_requirement_slug` → 动态指向当前总控 grep 版本；slug 空/文件缺失跳过。保留"三配套联动升版"机械守卫 + 消除逐需求硬路径；归档后自动失效，无需 Phase2 再删 |
| P1-3 | 流程技能解耦 slug（dev-workflow + **framework-review**） | `dev-workflow/SKILL.md §二`、`framework-review/SKILL.md`（grep 实测 2 处硬编码 slug）、`validate_skill.py`、`execution_status.md` | 见 3.3 |
| P1-4 | glue 头注路径刷新（**可选降级**） | `glue/planner.py:3`、`glue/context.py:3` | 仅消除失效路径字符串（注释准确性）；保留「优化方案 §」措辞——冻结清单转正后仍可解析，非 CI 必需 |
| P1-5 | execution_status 增字段 | `.planning/execution_status.md` 头部 | `active_requirement_slug:` 字段；**须在主控会话空闲窗口写入（单写者纪律）** |
| P1-6 | 根级散件归档（方案 B · 用户拍板 2026-12-24） | `.planning/00_directory_restructure_record.md` → `archive/topics/planning-dir-restructure/` + `README.md` 3 处联动 | 见 3.5；归档机制首个实战验证用例 |

### 3.2 冻结锚点清单机制（P1-1 细化）

- **生成**：一次性从 `OPT010`/`PYOPT` 用 `collect_anchors()` 同逻辑提取锚点集，导出到 `scripts/arch_anchor_freeze.txt`，文件头注明生成日期与来源版本（v0.10.1 / v0.4.0）
- **lint 行为**：`OPT010`/`PYOPT` 存在则优先读原文（现状不变）；缺失则读冻结清单。判可解析逻辑（双源并集）不变
- **落位纪律**：清单属 lint 工具夹具，非 SSOT 内容 → 放 `scripts/`，**不进** `docs/architecture/`（守住 SSOT 目录边界）
- **v6.8 快照悬空白名单**（`SNAPSHOT68`）不受影响——它在 `.planning/archive/`，与本需求无关，保持不动
- **写入格式红线**：锚点以**裸数字逐行**登记（无 `§` 前缀）——本文件位于 `scripts/`（TEXT_EXTS 含 `.txt`），会被 `check_refs` 当作活文档扫描，带前缀将自引悬空
- **更新纪律**：append-only；未来需求新增「优化方案 §」引用时，先 §0.4 登记再追加锚点

### 3.3 流程技能解耦（P1-3 细化，v0.1.2 扩围至两个技能）

- `dev-workflow/SKILL.md §二` 权威输入表两行改为相对规则：`需求级模板/总控 = requirements/<active_requirement_slug>/ 下的 implementation_alignment_prompt_template.md 与 automated_execution_master_control.md；slug 由 execution_status.md 头部字段决定`
- `framework-review/SKILL.md`：grep 实测 2 处硬编码 `llm-security-optimization`（季度复核引用需求级文件）——同步改为 `active_requirement_slug` 相对引用或历史性表述，**否则归档后季度复核断链**（v0.1.2 终审补充）
- `validate_skill.py` 断言从「固定路径文件存在」改为「`execution_status.md` 声明的活跃 slug 的两文件存在」；无活跃需求时断言跳过并输出提示
- `execution_status.md` 头部增 `active_requirement_slug: llm-security-optimization`（现值），归档时由 `--archive` 流程切换或置空

### 3.4 Phase1 验收（v0.1.1 修订）

1. **解耦标志测试**：本地 rename（**非 git mv**，避免提交噪音）临时移走 `requirements/llm-security-optimization/` → `lint_arch_refs.py` + `generate_arch_docs.py --check` 全绿（冻结清单兜底生效）→ 复原。**硬门：禁止在夜跑/主控执行窗口操作**（execution_status frontier 活跃即顺延）
2. `validate_skill.py` 本阶段全绿的前提 = 活跃需求目录在位（P1-3 后其正确依赖 `active_requirement_slug` 指向的文件——预期行为，非解耦目标）；「目录缺失仍全绿」的完整验证推迟至 Phase2（slug 清空后断言跳过）
3. 全量单测串行单发（`scripts/run_full_suite.py`）零回归
4. 同步核查并联动更新 `tests/test_arch_refs_lint.py` 断言面（其引用 OPT 相关路径/锚点集，须与 P1-1 同 PR）
5. `ci.yml` 动态化后 CI 四 job 全绿（PR 验证；夜跑窗口外）

### 3.5 根级散件归档（P1-6 细化 · 用户拍板方案 B，2026-12-24）

**对象**：`.planning/00_directory_restructure_record.md`（v1.0，第一轮英文化重构历史账本——63 项路径映射 + 9 处引用联动 + 验证结果）。

**定性**：一次性重构记录，其描述的 `01-specs-orchestration/02-state/03-stages/04-topics` 结构已被 dev-workflow v1.5 四层收编取代（磁盘上已不存在）→ **有归档价值、无删除价值**。

**引用面实测（2026-12-24）**：

| 引用方 | 位置 | 处置 |
|---|---|---|
| `.planning/README.md` | L12/L41/L67（活依赖：映射账单点出处） | 联动改归档路径 |
| `ssot_compliance_audit_report.md` | L140/142/152（审计证据引用） | 不动（lint `§5` 解析不受影响） |
| `execution_status.md`/`execution_log.jsonl` | 历史日志提及 | 不动（append-only 冻结） |
| 本文件 §3.5 软引用清单 | 口径行 | ✅ 已转"已归档件"（2026-12-24 P1-6 执行） |

**执行清单（✅ 2026-12-24 P1-6 执行完毕）**：
1. `git mv .planning/00_directory_restructure_record.md → .planning/archive/topics/planning-dir-restructure/`（保留 git 历史；按归档惯例补指针头「已归档 · 权威去向」）
2. `README.md` L12/L41/L67 路径改指归档新位置，措辞「根级历史记录」→「归档历史记录」
3. 本文件 §5.3 软引用清单同步（该文件转入已归档件口径）
4. `lint_arch_refs.py` + `validate_skill.py` 双绿
5. worktree 隔离 + bookkeeping PR（复用 2026-12-23 文档保全模式，不触活跃工单分支）

**收益**：.planning 根级收敛为 4 个根级文件（README / execution_status / execution_log + 活跃需求入口），根级即活区；两代前结构账本入只读区，审计追溯链完整。

## 四、Phase2 溯源收敛（等主需求闭环 + 增补区翻转后，走 R-03 门）

### 4.1 收敛规则（方案 B：SSOT 自洽）

前提：增补区 `supplement_status` 全部翻转「已实施」。

| 动作 | 对象 | 理由 |
|---|---|---|
| 冻结清单**转正为永久锚点登记**（append-only，后续更新走 §0.4） | `scripts/arch_anchor_freeze.txt` | 「优化方案 §x.y」正文引用与【原优化方案 §x.y】溯源括注（INDEX:7 冻结约定，76+ 处装饰标题）继续可解析；**解析语义与现状逐字节等价**（冻结清单 = 原 a010∪apy 快照） |
| lint 单源化 = a68 ∪ 冻结清单 | `lint_arch_refs.py:42-46,131-164` | `OPT010`/`PYOPT` 改指冻结清单；`TASK_SPEC` 常量保留（check_archive allow-list 用途，文件清除后无害空匹配） |
| INDEX 处置行更新 | `INDEX.md §二`「留 .planning/」3 行（§2/§9/§13）→「已归档清除，锚点由冻结清单登记」 | 唯一 SSOT 写入点 |
| glue 头注路径刷新（可选） | `glue/planner.py:3`、`glue/context.py:3` | 仅注释准确性；保留「优化方案 §」措辞（冻结清单下仍可解析） |

**红线：chapters 正文与【原优化方案 §x.y】溯源括注禁止改写**——原"全库引用改写"方案作废（破坏冻结溯源约定 + 触发海量 R-03 churn）。

### 4.2 触发的 R-03 联动

INDEX.md 处置行 1 处（+ 可选 glue 注释 2 处）→ 单笔《联动更新清单》→ 用户确认 → 写入 → `validate_skill` + `lint_arch_refs` 双绿。**chapters 8 文件零触碰**——原「8 文件 + INDEX 逐笔确认」的高人工密度评估随全库改写方案一并作废（v0.1.1 修订）。

### 4.3 Phase2 验收（解耦成功的最终标志）

```
git rm -r .planning/requirements/llm-security-optimization/
→ 三闸全绿 + CI 四 job 全绿 + 全量单测零回归
```

## 五、归档 + TTL 自动删除机制（Phase2 后启用，纯增量不触 §0.4）

### 5.1 脚本设计草稿：`scripts/cleanup_planning_archive.py`（stdlib only）

```
用法：
  python scripts/cleanup_planning_archive.py --archive <slug>   # 闭环归档
  python scripts/cleanup_planning_archive.py --scan             # 默认 dry-run，列到期状态
  python scripts/cleanup_planning_archive.py --purge [--apply]  # 清除到期归档；缺省仅打印
  python scripts/cleanup_planning_archive.py --purge --apply --ack-history  # 带软引用确认

退出码：0 成功 | 1 硬引用阻断 | 2 配置非法
```

**--archive 流程**（v0.1.1 修订——顺序关键：slug 先切换，否则 mv 后窗口期动态 grep/validate 读旧 slug 必 CI 红）：
1. 校验需求已闭环（`execution_status.md` 该 slug P5 done，或 `--force` 显式覆盖并留痕）
2. **切换/清空 `execution_status.md` 的 `active_requirement_slug`**（空闲窗口；指向下一活跃需求或置空）
3. **重生成冻结清单**：从最终版 `llm_security_optimization_plan.md`/`python_dir_structure_module_split_plan.md` 提取锚点覆写 `scripts/arch_anchor_freeze.txt`（保证与原文逐字节等价——原文若有增版修订，清单必须同步）
4. 旧路径引用扫描 = 0（见 5.3 护栏）→ 阻断则退出 1
5. `git mv requirements/<slug> stages/<slug> → archive/topics/<slug>/`
6. 写 `_archive_meta.json`
7. `validate_skill.py` + `lint_arch_refs.py` 双绿 → commit

**_archive_meta.json schema**：

```json
{
  "slug": "llm-security-optimization",
  "archived_at": "2026-12-30",
  "ttl_days": 30,
  "delete_after": "2027-01-29",
  "status": "closed",
  "archive_reason": "P5 终验闭环"
}
```

### 5.2 TTL 约定

- 默认 30 天；需求级可指定 14 天；**下限 14 天**（保证追溯窗口，禁 0 天）
- 清除事件追加 `execution_log.jsonl`（`event=archive.purged`，含 slug/文件数/HEAD）

### 5.3 安全护栏（五道）

1. **触碰范围**：只碰 `archive/topics/<slug>/` 且 `_archive_meta.json` 合法（字段齐全、日期可解析）；活跃 `requirements/`、`stages/` 永不触碰
2. **硬引用扫描**（阻断级）：在 `docs/`(除 dist)/`glue/`/`scripts/`/`config/`/`tests/`/`rules/`/`.agents/`/`.github/`/`.planning/skills/`/其余 slug 的 `requirements`+`stages/` 中出现该 slug **路径引用**（`requirements/<slug>`、`stages/<slug>`、具体文件名）→ 退出 1 并列出位置
3. **软引用分级**（确认级）：`INDEX.md`/`execution_status.md`/`execution_log.jsonl`/`README.md`/`00_directory_restructure_record.md` 的历史性提及 → 列出，需 `--ack-history` 显式确认（历史日志类提及属 append-only 预期，不阻断但必须留痕；注：`00_directory_restructure_record.md` 本身将按 P1-6 归档至 `archive/topics/planning-dir-restructure/`，归档后其提及转入已归档件口径）
4. **默认 dry-run**：`--purge` 不带 `--apply` 只打印将删清单；删除走 `git rm`（可 `git revert`），删前记录 HEAD
5. **双保险**：`--archive` 时扫旧路径引用、`--purge` 时再扫一次全仓引用，任一非零阻断

扫描口径复用 `lint_arch_refs.py` 的 `live_files()`（排除 `archive/`、`spike/`），保持同一套活文档定义。

### 5.4 挂载点

- dev-workflow 收尾步骤（P5 后）提示执行 `--archive <slug>`
- CI 可选独立非阻断 job（weekly `--scan` 输出到期报告，失败不影响主流水线）

## 六、linkage-map 待追加行（已随 T6 append（linkage-map v1.3 §一 L29-32）；本节草稿保留为登记留痕）

| 架构章节（chapters/） | 主题 | 需联动核对的活文档 | 联动动作 |
|---|---|---|---|
| 00 §0.4 | 变更控制升版 | INDEX.md 版本行；AGENTS.md 头部；dist 头部 | 本需求 §0.4 升版登记（三处一致，Phase1 一次 + Phase2 一次） |
| 00 §0.2 | 单一出处纪律 | `lint_arch_refs.py`（双源→冻结兜底→单源 a68∪冻结）；`glue/planner.py:3`；`glue/context.py:3`；`INDEX.md:54` 处置行 | Phase1 冻结兜底 + Phase2 转正登记；【原优化方案 §x.y】溯源括注禁改写 |
| 07 §7.1 | 目录树（.planning 骨架） | dev-workflow SKILL §五；`.planning/README.md` | 增 `archive/topics/<slug>/` 归档+TTL 约定、`_archive_meta.json` 元信息、`active_requirement_slug` 字段说明 |
| 08 §8.3 | CI 四类 job | `.github/workflows/ci.yml:118`；`lint_arch_refs.py:42-46` | grep 总控**动态化**（active_requirement_slug 解析，slug 空跳过）；REQ_DIR 改冻结清单（Phase1 兜底）→ 单源 a68∪冻结（Phase2 转正） |

## 七、不动边界与风险

- 不改 glue 运行时逻辑与 V1 边集（本需求零生产代码行为变更，仅注释）
- 不动 `execution_log.jsonl` 既有行、不动既有 `.planning/archive/*` 归档件（含 v6.8 快照）
- **「用完可删」边界（v0.1.2 终审明确）**：可删范畴 = `requirements/<slug>/` + `stages/<slug>/`（经 `--archive` + TTL `--purge`）；**永久驻留不可删** = ① `skills/`（dev-workflow + framework-review，流程编排入口）② 根级 `execution_status.md` + `execution_log.jsonl`（唯一进度真源 + 追加式审计链，续跑依赖）③ `archive/final_plan_ssot_snapshot.md`（**lint 悬空白名单硬依赖**——删除将使 chapters 内逐字吸收的 v6.8 历史悬空引用判漂移 → CI 红）及 archive 其余快照与 `spike/` 证据留档（项目"第三方可复核"定位的证据资产，不纳入自动删除）
- `execution_status.md` 仅在主控会话空闲窗口写入（单写者纪律 + 并行测试竞态教训）
- 风险：Phase2 R-03 高人工密度 → **v0.1.1 修订后作废**（仅 INDEX 1 处确认点）；新增红线：【原优化方案 §x.y】溯源括注与 chapters 正文在 Phase2 禁止改写（INDEX:7 冻结约定）
- 风险：Phase2 与 arch-baseline-slim 执行序冲突 → 默认「先收敛（Phase2）后精简」，两需求启动前拍板一次

## 八、完成判据（总）

1. Phase1：临时移走需求目录后三闸全绿（解耦标志测试）
2. Phase2：物理删除 `requirements/llm-security-optimization/` 后三闸 + CI 四 job 全绿 + 全量单测零回归
3. 归档机制：`--archive`/`--scan`/`--purge` 三模式实测 + 五道护栏负例验证（构造假引用 → 确认阻断）
4. P1-6：`00_directory_restructure_record.md` 归档落位 + `README.md` 3 处联动 + lint/validate 双绿（归档机制首个实战验证用例）
5. 每步决策留痕：决策追加 `execution_status.md`，事件追加 `execution_log.jsonl`

## 记录

- 2026-12-23 v0.1.0：P1 立项边界创建。硬依赖盘点基于 lint_arch_refs.py / ci.yml / dev-workflow SKILL.md / glue 头注全库 grep 实测（159 处引用跨 50 文件，3 处硬依赖）。
- 2026-12-23 v0.1.1（方案自审修订 4 处）：① Phase1 验收判据与 P1-3 自相矛盾（validate_skill 依赖活跃 slug 文件）→ 标志测试范围收窄为 lint+generate、validate 全绿验证推迟 Phase2、加夜跑窗口硬门与本地 rename 纪律；② Phase2"全库改写优化方案 §引用"作废——【原优化方案 §x.y】溯源括注为 INDEX:7 冻结约定（76+ 处），改冻结清单**转正为永久锚点登记**，R-03 收缩至 INDEX 1 处，解析语义与现状逐字节等价；③ P1-2 由"删 grep"改"动态化"（保留三配套联动机械守卫）；④ --archive 流程重排（slug 先切换 → 重生成冻结清单 → 再 mv），消除 CI 红窗口；新增冻结清单裸数字写入红线与 test_arch_refs_lint.py 联动要求。
- 2026-12-23 v0.1.2（"用完可删"目标终审）：确认可删范畴 = `requirements/<slug>/` + `stages/<slug>/`（删除时被读依赖为零，依赖全部外移至 scripts/ 冻结清单与动态 slug）；明确三类永久驻留不可删（skills/、根级状态两文件、archive 快照 + spike 证据——SNAPSHOT68 为 lint 悬空白名单硬依赖）；framework-review SKILL.md 硬编码 slug（grep 实测 2 处）并入 P1-3 解耦范围，防归档后季度复核断链。
- 2026-12-24 v0.1.3（用户拍板方案 B · P1-6 登记）：`00_directory_restructure_record.md` 归档登记为附带工单 P1-6（新增 §3.5 细化节）——一次性重构历史账本（63 项映射），描述的 01~04 编号结构已被 v1.5 四层收编取代；引用面实测 README L12/L41/L67 三处活依赖需联动，审计报告/执行日志为历史性提及不动；落 `archive/topics/planning-dir-restructure/`，作为归档机制首个实战验证用例；执行时机 = Phase1 后（软引用分级规则覆盖根级一次性记录处置），待后续时机操作。
