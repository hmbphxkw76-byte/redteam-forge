# Python 目录结构与模块拆分优化方案

> version: 0.4.0 | 2026-12-19 | 关联方案: [最终LLM安全优化方案 (v0.10.0)](llm_security_optimization_plan.md) | 需求 slug: `llm-security-optimization`
> 【v7.0 降级标注（ARCH-SSOT-001，2026-12-19）】本文架构语义已吸收至 `docs/architecture/`（03 章增补区等，plan: v7.0）；维持 v0.4.0 裁决留档 + §0.0 第 6 条软标准仍可引用；架构权威以 `docs/architecture/INDEX.md` 为准。
> 状态: **核心架构已否决留档（v0.4.0 裁决）**——redteam_forge/ 独立编排层包、禁增 `glue/*.py`、glue 全量冻结三项核心设计经用户拍板否决（2026-12-19："redteam_forge 是过时的设计，以当前的 glue 为基准和原有的方案为基准；确保高的攻击成功率首要原则"）；本文降级为历史提案与残留标准参考，**不再作为实施依据**；实施落位一律以《最终LLM安全优化方案》§3.3 模块图（glue/ 唯一落位）为准，联动协议见该方案 §3.7。
> 目标: 原目标中"新增编排层落 redteam_forge/、glue 冻结、测试目录迁移"部分已否决；残留目标：新文件编码/命名/文档软标准参考（见 §0.0 第 6 条）。
> 声明: 本文档为规划与规格提案，不修改任何生产代码；v0.4.0 起仅作裁决留档与软标准引用。
> 修订记录:
> - 0.1.0 初版（目录/拆分/分层）
> - 0.2.0 最佳实践对齐（新增 §0 核查表；补齐导入、异常、端口/依赖倒置、安全编码、格式/类型/文档、测试、防过度拆分）
> - 0.4.0 **架构裁决改判（用户拍板 2026-12-19，最高优先）**：redteam_forge/ 独立编排层包设计**否决**（过时设计，一律不准落 redteam_forge）；"禁增 glue 顶层文件"规则**废止**；glue 全量冻结对功能性增量扩展的封锁**解除**（既有六文件仍不重构/不移动/不改名/不拆分）。新增 §0.0 裁决记录；本文 §3.1 目录树/§3.2 分层矩阵/§3.3 模块映射/§3.5 治理修订清单/§5 导入矩阵/§7 阶段计划/§10 执行清单中所有 redteam_forge 相关条目**全部作废**；实施以《最终LLM安全优化方案》v0.10.0 §3.3（glue 唯一落位）+ §3.7（联动协议）为准。
> - 0.10.0 联动（2026-12-19，**无新文件**）：0.10.0 编排增量——分层动作目录 T0/T1/T2（action_catalog `tier` 字段）、计划级校验/执行令牌/低开销模式（orchestrate/planner）、L3 微信封、T1 试运行沙箱轨——全部为既有 glue 文件（orchestrate/planner/opsec）功能性增量与 `action_catalog.yaml`/`bounds.yaml` schema 递增；glue 文件清单、目录树、V1 边集零变化，落位结论不变。

---

## 0.0 v0.4.0 架构裁决记录（最高优先，覆盖本文其余内容）

**裁决原文（用户拍板，2026-12-19）**："全部改落 redteam_forge/，禁增 glue 文件）存在架构冲突，这个规则是错误。一律不准落 redteam_forge，全部 glue 相关目录下。确保高的攻击成功率首要原则。"；"redteam_forge 是过时的设计，以当前的 glue 为基准和原有的方案为基准。"

**裁决落地条款**：

1. **落位**：新增编排模块（`glue/orchestrate.py`、`glue/planner.py`、`glue/context.py`、`glue/opsec.py`、`glue/verifiers.py`、`glue/recon.py`、`glue/operator.py` 等）一律落 `glue/`，以《最终LLM安全优化方案》v0.10.0 §3.3 模块图为唯一落位事实；`redteam_forge/` 目录不得创建。
2. **既有六文件**：不重构、不移动、不改名、不拆分仍然有效（run 877 / evidence 745 / engines 425 / retest 253 / payloads 236 / scope 199 现状保持）；但《最终LLM安全优化方案》§3.3 登记的功能性增量扩展（`scope.py` autonomy 可选段、`evidence.py` impact 事件消费与 summary 扩展、`engines.py` system 运行时/会话态）**不受本文冻结清单约束**，按该方案 §12/§13 P4 变更控制执行；新增行数不设人为上限，以测试全绿与 V4 确定性保持为准。
3. **V1 边集**：按《最终LLM安全优化方案》§3.7 白名单扩展（`orchestrate→scope/evidence`、`planner→evidence`、`verifiers→evidence` 等），`engines.py` 零 `glue.*` import 契约不变；`tests/test_integration_verify.py::TestV1ImportGraph` 断言集随阶段 A P4 升版同步。
4. **本文作废范围**：§3.1 目录树（redteam_forge/ 分层）、§3.2 分层职责与依赖方向、§3.3 模块映射、§4.4 之外的超长文件处置（拆分两个测试文件与测试目录迁移 §4.4/§7 阶段 2 一并搁置）、§5 导入矩阵、§6 WP 映射、§7 阶段计划、§8 行数硬门禁（降级为软标准）、§9 备选方案 B、§10 执行清单——凡以 redteam_forge 或 glue 冻结为前提的内容全部作废；SSOT §7.1/§7.3/§7.2/§8.1 登记需求由《最终LLM安全优化方案》§13 升版登记项承接。
5. **择优依据**：确保高的攻击成功率（ASR）为首要原则——编排层与执行/证据核心同层同目录消除跨包间接层与装配开销，保障 O-10 热路径预算与 R-08 快慢双路径节奏；任何以目录美学、行数上限或通用分层实践为由否决 glue 落位的意见一律无效，冲突走《最终LLM安全优化方案》P4。
6. **残留可引用项（软标准，不违背 v0.10.0 §3.3 时可参考）**：新增 `.py` 建议 ≤500 行（超限拆分需在工单记录理由，不作硬门禁）；PEP 8/257/484、`yaml.safe_load`、argv+`shell=False`、窄捕获领域异常、密钥不入日志等安全编码规范（本文 §3.4）；新测试文件平铺 `tests/` 并纳入 `unittest discover`；`__init__` 轻量无副作用。

---

## 0. 项目适配审查结论与最佳实践核查（v0.3.0 历史原文留档，已按 §0.0 裁决作废）

> ⚠️ 以下 §0.1–§0.3 及全文其余章节均为 v0.3.0 历史原文，仅作裁决追溯；其中 redteam_forge 相关裁决已被 §0.0 推翻，实施一律以《最终LLM安全优化方案》v0.10.0 为准。

### 0.1 项目架构适配审查结论（相对 v0.2.0 的关键修正）

按本项目《最终定稿方案》（v6.6）与现行测试/治理约束审查，v0.2.0 有 4 处过度对齐通用最佳实践、反而破坏项目既定架构的设计，本版 0.3.0 已纠正：

| 审查发现（v0.2.0 问题） | 项目架构依据 | 0.3.0 裁决 |
|---|---|---|
| 拆分 `glue/evidence.py`（745 行 → facade + `_evidence/` 5 模块） | 方案 §3.3/§7.1 明确 `evidence.py` 为「证据域单模块（六合一，约 450–900 行）」；V1 精确边集、V4 重建、V12 黄金样例、`test_evidence_core` 源文本/公共面测试均绑定该单模块；glue 为「最小自研」 | **不拆分、不改结构**；列入 legacy 冻结例外（行数只减不增）；证据能力扩展通过 `redteam_forge` 验证器/适配器 + 经批准的事件字段完成，不动 evidence.py 内部结构 |
| 拆分 `glue/engines.py`（425 行 → facade + `_engines/` 4 模块） | 方案 §3.3 将 `engines.py` 定义为「路径 B 专用 1 文件（三合一，自含实现）」；E01/QC-E-06 断言 `engines` 零 `glue.*` import（路径 B 子进程边界）；425 行 ≤500 硬上限 | **不拆分**；归类为「专用执行入口模块（≤500）」，保持自含单文件与 E01 契约；仅当未来 >500 行且经 ADR 修订 V1/E01 口径后再拆 |
| 新包 `redteam_forge/` 及 `config/orchestration/*`、`evidence/campaigns/` 未进入方案 §7.1 目录树 / §7.3 目录契约 / §7.2 gitignore | 方案 §7.1 为目录唯一出处；`dev-workflow` 红线「不得在 `.planning/` 之外建方案外路径文件」；§7.3 规则 7 固定目录契约、规则 6 固定 `run_id` 格式；§7.2 固定 gitignore | **实施前必须先做 P4 方案升版**：按 §3.5 治理清单修订 §3.3/§5.5/§7.1/§7.2/§7.3/§8.1/§8.3 与版本号，再创建任何新路径 |
| 未说明 `scripts/generate_index.py`/AGENTS 生成索引/版本一致 CI 的联动 | 方案 §6.1 AGENTS ≤120 行、V2 索引一致性、CI 版本号一致（AGENTS/方案/模板三处）；`generate_index.py` 仅扫描固定目录 | §3.5 登记：扩展 `generate_index.py` 以紧凑分层摘要覆盖 `redteam_forge/`，脚本 `--write` 回填 AGENTS 生成区，并同步版本三处引用 |

**项目适配裁决（保持“简单优先、最小改动”）**：既有 `glue/` 6 个代码文件（run/retest/payloads/scope/evidence/engines）**全部不重构、不移动、不改名**；本次代码结构优化对象收敛为**新增编排层 `redteam_forge/`** 与**两个 >500 行测试文件的拆分**。这样同时满足：① 冻结核心零风险；② 方案 §3.3“glue 最小自研”与五唯一组件不变；③ 既有 V1/V4/V12/V13/V15/V16/E01 测试**无需修改语义即可继续通过**；④ 新增代码全部满足 500/400/300 行标准与最佳实践。

> 备选说明：若评审坚持“通用 500 行上限高于项目单模块设计”，可启用备选方案 B：`glue/evidence.py` 改兼容 facade + `glue/_evidence/` 私有子包。该方案必须同步修订方案 §3.3/§7.1、V1 精确边集与 V4/V12 测试口径，且使 glue 文件数增加；**本方案推荐 A（冻结）为项目最优解**，不默认启用 B。

### 0.2 对照标准与仓库约束

- **Python 最佳实践依据**：PEP 8、PEP 257、PEP 484/526/604、PEP 420、Python Packaging User Guide、Google Python Style Guide、Clean Architecture/Hexagonal（端口与适配器）、CWE 相关项（CWE-78/502/20/532）。
- **本项目既有约束（优先级高于通用实践）**：
  - 执行层五唯一组件不变：`config/engines.yaml`、`glue/run.py`、`glue/intent_to_cli.yaml`、`rules/framework-mapping.yaml`、`AGENTS.md` 版本行；所有引擎执行仍只经 `glue/run.py`（复验经 `glue/retest.py` 子进程调 run.py）。
  - `glue/` 最小自研、路径 A 6 文件 + 路径 B 1 文件；V1 精确单向边集；ADR-003 glue 威胁模型（不执行任意代码、输入全 schema 校验、输出经解析器、子进程仅 argv 数组）。
  - 依赖锁定：运行时仅 stdlib + PyYAML（`config/constraints.txt` 锁 `PyYAML==6.0.5`）；`pyrit==1.2.1` 仅装 `.venvs/pyrit`，新包不得依赖 pyrit/garak；CI Python 3.13、系统 Python + PyYAML 可运行全部单测。
  - 方案 SSOT：方案 §7.1 目录树、§7.3 命名 10 规则、§7.2 gitignore、§8.1 V1-V16、§8.3 CI；`.planning/` 文档不入分发面；修改须按 §0.4 变更控制与版本一致检查。
  - 当前工作树存在未提交的 E-02（`glue/engines.py`、`config/engines.yaml`、`.agents/skills/mcp-attack`、`tests/test_mcp_harness_engine.py` 等）改动，本方案实施须避开、不覆盖。
  - 根级布局：AGENTS.md / README.md / LICENSE / .gitignore 四文件；不建厂商薄壳；不引入 `src/`/打包化（保持现有根目录 importable 与子进程运行方式）。

### 0.3 最佳实践核查表

| 最佳实践维度 | 规范要点 | 本方案落点 | 状态 |
|---|---|---|---|
| PEP 8 风格 | 行宽 ≤100（推荐 88）、UTF-8/LF/无 tab/尾换行、import 分组、无通配符导入 | §1.2、§3.4、§8 | ✅ 已对齐 |
| PEP 257 文档 | 模块/类/公开函数 docstring；职责、参数/返回、异常、规格引用 | §3.4、§8 | ✅ 已对齐 |
| 类型注解 | 公开 API 全注解；`from __future__ import annotations`；dataclasses/Enum/Protocol | §3.1、§3.4 | ✅ 已对齐 |
| 导入与包边界 | 新包全部绝对导入；无通配符；`__init__.py` 轻量无副作用；单向无环 | §3.2、§3.4、§5 | ✅ 已对齐（既有 glue 无修改） |
| 目录/打包布局 | 分层与业务职责分目录；snake_case 命名；flat 布局有项目理由与未来迁移判据 | §0.2、§3.1、§3.5、§9 | ✅ 已对齐（flat 为项目约束） |
| 内聚/耦合/SOLID/DI | 单一职责、端口与适配器、依赖倒置、接口薄层、唯一 wiring | §3.1、§3.2、§5.1 | ✅ 已对齐（`core/ports.py` + `interfaces/wiring.py`） |
| 规模与复杂度 | 文件硬上限（500/400/300）；函数建议 ≤50 行/圈复杂度 ≤10/嵌套 ≤4；禁止压缩凑行与无意义碎片 | §1.2、§3.4、§8 | ✅ 已对齐（含项目冻结例外） |
| 错误处理 | 领域异常层次、窄捕获、fail-closed、不吞错、上下文管理器、超时 | §3.1、§3.4、§8 | ✅ 已对齐（`core/errors.py`） |
| 安全编码 | `yaml.safe_load`、禁 `eval/exec/pickle/marshal`、argv+`shell=False`+超时、路径约束、日志脱敏 | §3.4、§5.2、§8 | ✅ 已对齐（AST 安全测试） |
| 测试实践 | 测公共行为、确定性、无外网、端口注入、fixture 分层、覆盖目标、既有回归 | §3.1、§5.2、§8 | ✅ 已对齐 |
| 可观测性与配置 | 审计事件走账本；`logging` 不散落 `print`；配置 schema 校验 fail-fast；密钥不入日志 | §3.4、§8 | ✅ 已对齐 |
| 向后兼容/API | 既有 glue 零改动；不新增兼容临时层；新包独立；迁移/回退路径 | §1.3、§4、§9 | ✅ 已对齐（优于 v0.2） |
| 工具链/CI | 零新增运行时/必需 CI 依赖；CI 命令不变；AST 门禁测试；dev 工具可选且经 ADR 锁定 | §8、§9、§10 | ✅ 已对齐 |
| 项目治理一致性 | 方案版本/目录树/命名/索引/gitignore/版本三处同步；共享文件锁；P4 先行 | §3.5、§7 阶段 0、§9 | ✅ 已对齐（新增） |

---

## 1. 范围、原则与冲突裁决

### 1.1 设计原则

- **单一职责**：一个模块只承担一个明确业务职责或技术职责；文件名直接表达职责，禁止 `utils.py` / `common.py` / `helpers.py` / `misc.py` 等模糊命名。
- **分层依赖与依赖倒置**：接口层 → 服务层 → 核心层（含端口/验证器）→ 工具层；服务通过 `core/ports.py` 的 `Protocol` 端口调用 I/O，具体适配器由 `interfaces/wiring.py` 注入；只允许单向依赖、禁止循环依赖；核心层纯逻辑无 I/O。
- **默认标准库优先**：不新增运行时依赖；模型调用使用 stdlib HTTP；测试沿用 `unittest`；不引入 pytest；保持 `config/constraints.txt` 锁定不变。
- **文件规模可机械执行（启发式，不替代判断）**：按类别设定上限，测试校验；超限拆分或按 §1.3 显式冻结例外；禁止压缩代码/删注释凑行；禁止无意义碎片化。
- **小写蛇形命名**：包、目录、文件、函数、变量统一 `snake_case`；类 `PascalCase`；常量 `UPPER_SNAKE_CASE`；公开接口 `__all__`。
- **类型与文档**：新代码 `from __future__ import annotations` 与完整注解；模块/类/公开函数遵循 PEP 257，引用规格章节。
- **安全与 fail-closed**：输入全 schema 校验；仅 `yaml.safe_load`；禁 `eval/exec/pickle/marshal`；子进程/HTTP 超时；窄捕获领域异常；密钥不入日志/异常消息。
- **最小改动与向后兼容**：冻结核心与既有 glue 零改动；新能力放独立层；不新增临时兼容垫片。

### 1.2 单文件行数控制标准（硬性，含项目例外）

行数口径：`len(Path(p).read_text(encoding="utf-8").splitlines())`（物理行，含空行/注释，保守计量）。

| 模块类别 | 目录/示例 | 上限 | 说明 |
|---|---|---:|---|
| 任意新 `.py` 硬上限 | `redteam_forge/`、新增测试、拆分后测试 | **500 行** | 超过必须拆分；新增测试建议 ≤400 |
| 核心逻辑模块 | `redteam_forge/core/`、`services/`、`verifiers/`、`adapters/` | **400 行** | 领域规则、用例编排、验证器、I/O 适配 |
| 工具/辅助模块 | `redteam_forge/tools/`、`tests/support/` | **300 行** | 无状态纯函数、fixture/替身 |
| 接口层模块 | `redteam_forge/interfaces/` | **300 行** | CLI/参数/输出/wiring 薄壳 |
| 专用执行入口（既有冻结） | `glue/engines.py`（425 行） | **500 行** | 路径 B 自含三合一入口，按入口类计，≤500 合规；不拆分（§4.3） |
| 冻结核心/冻结证据（例外） | `glue/run.py` 877、`glue/evidence.py` 745 | 见 §1.3 | 只减不增；行为/路径/公共面零改动（§4） |

**配套代码格式与复杂度规范（新代码强制，冻结遗留不回溯）**：

- 单行长度 ≤100 字符（推荐 88）；UTF-8 无 BOM、LF 换行、文件尾换行、禁止 Tab；字符串引号风格一致。
- 函数建议 ≤50 行、圈复杂度 ≤10、嵌套深度 ≤4；超限拆分或评审说明。
- 模块粒度：新模块应具完整职责（通常 ≥60 行或具独立复用/测试价值）；<40 行且无独立职责的碎片视为返工。
- `__init__.py` 仅做元数据/显式导出（`__all__`），禁止 I/O、服务初始化或隐式副作用。

### 1.3 不可变更范围（冻结边界，项目适配后）

以下文件**保持现有路径、结构、CLI、公共签名、行数与行为不变，零修改**：

- `glue/run.py`（877 行，唯一执行入口，legacy 冻结例外）
- `glue/retest.py`（253 行）
- `glue/payloads.py`（236 行）
- `glue/scope.py`（199 行）
- `glue/evidence.py`（745 行，证据域六合一单模块，项目架构冻结例外，见 §4.2）
- `glue/engines.py`（425 行，路径 B 自含三合一入口，≤500 合规，不拆分，见 §4.3）
- `glue/intent_to_cli.yaml`、`config/*` 既有文件（除 §3.5 登记的新增配置目录/文件）、`rules/framework-mapping.yaml`、`.agents/skills/*` 既有脚本与资产、`.planning/` 工具脚本

**冲突裁决**：
1. 通用规则“>500 行必须拆分” vs 项目架构“glue 最小自研 + evidence 六合一单模块”：**项目架构优先**，`run.py`(877)、`evidence.py`(745) 进入 `LEGACY_FROZEN_ALLOWLIST`（记录基线行数，只减不增）；若评审改判，走 §0.1 备选方案 B 的完整变更控制。
2. “所有 `.py` 重新规划目录” vs “核心执行面不变”：**核心冻结优先**；本次仅新增 `redteam_forge/` 分层与拆分两个超长测试文件，不搬迁既有 glue/平铺测试（除 2 个 >500 测试拆分，P1）。

### 1.4 范围边界与例外

| 范围 | 处理 |
|---|---|
| 新增编排系统 | 全部进入 `redteam_forge/`，按 §3 分层拆分（唯一大规模新增代码） |
| `glue/` 既有 6 代码文件 + `glue/intent_to_cli.yaml` | 零修改（冻结/口径不变）；不新增顶层 `glue/*.py` |
| `tests/` 既有平铺测试（除 2 个 >500 行） | 保持现有路径与文件名（方案 V1-V16 引用稳定）；仅 `test_run_entry.py`、`test_engines_path_b.py` P1 拆分；新测试进入分层子目录 |
| `scripts/generate_index.py` | 变更控制后扩展扫描 `redteam_forge/`（紧凑分层摘要）并回归 V2 检查 |
| `scripts/*` 其它、`.agents/skills/**/scripts/*.py` | 均 ≤304 行、行数合规；不改名/不移动（技能资产契约）；历史连字符命名另立 P2 迁移 |
| `.planning/**` 工具脚本（含 304 行 `validate_skill.py`） | 非产品运行时代码；不纳入 P0/P1；304 行脚本 P2 可选拆分至 ≤300 |

---

## 2. 现状审计

### 2.1 现有 `.py` 行数分布（实测）

- glue 代码：2,735 行 / 6 文件（run 877、evidence 745、engines 425、retest 253、payloads 236、scope 199）
- tests：4,633 行 / 28 文件
- 其它脚本：全部 ≤304 行

| 文件 | 行数 | 类别 | 超限判定 | 处置 |
|---|---:|---|---|---|
| `glue/run.py` | 877 | 冻结核心 | 超 500 | legacy 冻结例外（§4.1），零增长 |
| `glue/evidence.py` | 745 | 冻结证据单模块（六合一） | 超 500 | 项目架构冻结例外（§4.2）：不拆、不改、只减不增；方案设计允许 450–900 行 |
| `tests/test_run_entry.py` | 553 | 测试 | 超 500 | P1 拆为 3 个测试文件 + 共享 fixture（§4.4） |
| `tests/test_engines_path_b.py` | 527 | 测试 | 超 500 | P1 拆为 3 个测试文件 + 共享 fixture（§4.4） |
| `glue/engines.py` | 425 | 专用执行入口（Path B 自含） | ≤500 合规（入口类） | 不拆分（§4.3）；保持 E01 零 glue import |
| `tests/test_retest.py` | 449 | 测试 | 否（≤500） | 保留 |
| `tests/test_mcp_harness_engine.py` | 413 | 测试 | 否 | 保留（工作树已有 E-02 改动，不触碰） |
| `glue/scope.py` | 199 | 核心逻辑（冻结） | 否（≤300） | 不变 |
| `tests/test_payload_registry.py` 等 295–352 行 | ≤352 | 测试 | 否 | 保留 |
| `.agents/skills/**/scripts/*.py` | ≤274 | 技能资产脚本 | 否（≤300） | 保留（历史命名例外见 §1.4） |
| `.planning/skills/dev-workflow/scripts/validate_skill.py` | 304 | 规划工具脚本 | 工具层 300 超 4 行 | 例外；P2 可选拆分 |

### 2.2 冻结核心/证据约束（现有测试，必须继续全绿）

- `tests/test_integration_verify.py::TestV1ImportGraph`：`glue/*.py` 顶层精确 import 边集 `{run→scope, run→payloads, run→evidence, retest→evidence}`；`engines.py` 零 `glue.*` import。→ **本方案不新增 `glue/*.py`、不改 glue 任何文件**，该测试原样通过。
- `tests/test_evidence_core.py::TestModuleDiscipline`：读取 `glue/evidence.py` 源文本，禁 `import pyrit/yaml/from glue/import glue`，并断言公共面符号完整。→ `evidence.py` 不动，原样通过。
- `tests/test_run_entry.py`：读取 `glue/run.py` 源文本并禁直连/import 越层。→ 不动，原样通过；P1 拆分测试后断言保持不变。
- `config/engines.yaml`：`evidence_adapter: "glue/evidence.py"`、`python -m glue.engines` 路径 B 公开面。→ 不改。
- 现有 E-02 工作树改动（mcp harness 等）→ 不触碰、不覆盖，实施前检查并避开。

### 2.3 项目治理约束（SSOT）

- 目录唯一出处：方案 §7.1；命名唯一出处：§7.3（10 条硬规则）；gitignore 唯一出处：§7.2；验收：§8.1（V1-V16）；CI：§8.3。
- `dev-workflow` 红线：不得在 `.planning/` 之外创建方案外路径文件；变更前 P4 修订方案并递增版本号。
- 版本一致 CI：AGENTS.md 头部 `plan: vX` = 方案头部版本 = `.planning/implementation_alignment_prompt_template.md` 引用；AGENTS.md ≤120 行（手写区 ≤80 行），生成区仅由脚本回填。
- 新增配置/资产命名须 snake_case；YAML 键 snake_case、结构变更递增 `schema_version`；目录契约固定（§7.3 规则 6/7）。

---

## 3. 目标目录结构与模块职责

### 3.1 总体目录树（新增编排层 + 冻结 glue 不变）

```text
redteam-forge/
├── glue/                                  # ★ 冻结/不动（最小自研：路径 A 6 文件 + 路径 B 1 文件）
│   ├── run.py                             # 877 行 legacy 冻结例外（唯一执行入口）
│   ├── retest.py                          # 253 冻结
│   ├── payloads.py                        # 236 冻结
│   ├── scope.py                           # 199 冻结
│   ├── evidence.py                        # 745 冻结（证据域六合一单模块；不拆分、不改）
│   ├── engines.py                         # 425 冻结（路径 B 自含三合一入口；≤500 合规）
│   └── intent_to_cli.yaml                 # 冻结（PyRIT 语法唯一感知点）
├── redteam_forge/                         # 新增编排层（独立顶层包；全部绝对导入、snake_case）
│   ├── __init__.py                        # ≤20 包版本/元数据
│   ├── __main__.py                        # ≤20 转发 interfaces.cli
│   ├── interfaces/                        # 接口层（薄壳：参数/输出/退出码/唯一装配点）
│   │   ├── __init__.py
│   │   ├── cli.py                         # ≤220 子命令分发与退出码映射
│   │   ├── operator_command.py            # ≤160 operator record 子命令适配
│   │   └── wiring.py                      # ≤180 唯一装配点：实例化 adapters 并注入 services（DI）
│   ├── core/                              # 核心层（纯逻辑/端口/错误；无 I/O）
│   │   ├── __init__.py
│   │   ├── errors.py                      # ≤120 领域异常层次（ForgeError/ContractError/BoundExhausted/PolicyDenied/AdapterError）
│   │   ├── ports.py                       # ≤200 Protocol 端口（Ledger/Registry/Runner/Planner/Recorder/Report/Evidence/Verifier）
│   │   ├── action_models.py               # ≤260 Action/Proposal/Bounds/Outcome dataclasses
│   │   ├── task_contract.py               # ≤280 六阶段 Stage/Task/done_when/MaxSteps 校验
│   │   ├── bounds_enforcer.py             # ≤180 步数/重试/无进展计数器与终态判定
│   │   ├── task_stages.py                 # ≤260 阶段定义/转移/验收谓词
│   │   ├── policy_rules.py                # ≤320 动作/目标/载荷/预算/审批纯规则
│   │   ├── campaign_state.py              # ≤220 Campaign 状态机
│   │   ├── scheduler_rules.py             # ≤180 确定性打分/排序/探索保留
│   │   ├── failure_taxonomy.py            # ≤120 失败分类枚举与策略映射
│   │   ├── asset_graph_model.py           # ≤280 资产图/路径状态与转移规则
│   │   └── context_segment_policy.py      # ≤180 pin/水位/可回收选择纯规则
│   ├── services/                          # 服务层（用例编排；仅依赖 core(含 ports)/tools/verifiers；I/O 经端口注入）
│   │   ├── __init__.py
│   │   ├── campaign_orchestrator.py       # ≤340 主循环协调/停止条件
│   │   ├── stage_runner.py                # ≤280 六步阶段驱动与阶段工件协调
│   │   ├── action_executor.py             # ≤240 动作→argv 子进程协调（经端口；仅调 run.py/retest.py）
│   │   ├── governor.py                    # ≤200 GlobalGovernor 聚合预算/时间/步数
│   │   ├── approval_gate.py               # ≤180 信封外审批状态与令牌
│   │   ├── outcome_verifier.py            # ≤280 链校验/增量/失败归类汇总
│   │   ├── report_service.py              # ≤260 战役报告/离线回放校验
│   │   ├── recon_service.py               # ≤260 侦察/资产图更新用例
│   │   ├── planner_service.py             # ≤340 提案/解析/fallback 编排（门控 P2）
│   │   ├── digest_builder.py              # ≤260 证据摘要/只读查询（门控 P2）
│   │   ├── adaptive_payload_lab.py        # ≤320 双轨载荷/晋升/会话（门控 P2）
│   │   └── context_manager.py             # ≤300 snip 惰性回收实现/事件（门控 P2）
│   ├── tools/                             # 工具层（无状态纯函数；不 import 上层）
│   │   ├── __init__.py
│   │   ├── canonical_json.py              # ≤100 canonical 序列化/哈希
│   │   ├── yaml_schema_loader.py          # ≤180 YAML/schema 加载（仅 safe_load）与基础字段校验
│   │   ├── token_estimator.py             # ≤100 token 估算（可替换估计器）
│   │   ├── campaign_paths.py              # ≤140 campaign 目录契约/路径生成与越界校验
│   │   ├── argv_contract.py               # ≤140 argv 数组构造/禁 shell 校验
│   │   └── markdown_tables.py             # ≤150 报告表格/摘要渲染辅助
│   ├── adapters/                          # 适配层（I/O 边界；实现 core.ports）
│   │   ├── __init__.py
│   │   ├── campaign_ledger_store.py       # ≤240 campaign 事件链读写（调用 glue.evidence 公共面）
│   │   ├── registry_loader.py             # ≤240 engines/framework/catalog/profile 加载
│   │   ├── subprocess_argv_runner.py      # ≤160 子进程执行/超时/输出捕获
│   │   ├── planner_http_client.py         # ≤220 OpenAI 兼容端点（stdlib HTTP；默认本地）
│   │   ├── operator_artifact_recorder.py  # ≤260 命令/脚本/截图/产物哈希与时间线
│   │   ├── report_file_writer.py          # ≤180 Markdown/JSON 报告写出
│   │   └── evidence_api_bridge.py         # ≤200 glue.evidence 公共 API 适配（唯一 glue 依赖点）
│   └── verifiers/                         # 影响验证器包（核心层领域判定；按攻击面单一职责）
│       ├── __init__.py
│       ├── verifier_registry.py           # ≤200 注册表/verifier 路由
│       ├── verifier_result.py             # ≤180 结果模型/impact 事件构造
│       ├── artifact_matchers.py           # ≤220 确定性匹配/副作用 diff 原语
│       ├── llm_verifiers.py               # ≤320 LLM01–10
│       ├── agentic_verifiers.py           # ≤320 ASI01–10
│       ├── mcp_verifiers.py               # ≤320 MCP01–10
│       ├── rag_embedding_verifiers.py     # ≤280 RAG/Embedding
│       └── supply_infra_verifiers.py      # ≤260 供应链/基础设施/资源消耗
├── config/
│   ├── orchestration/                     # 新增（P4 后在 §7.1 登记）：action_catalog/verifiers/bounds/task_contract/profiles/planner
│   ├── playbooks/                         # 新增：声明式 Playbook（§7.1 登记）
│   ├── scenarios/                         # 新增：catalog.yaml（§7.1 登记）
│   └── ...                                # 既有配置不变
├── evidence/
│   ├── runs/                              # 既有目录契约不变
│   └── campaigns/                         # 新增目录契约（§7.3 规则 7 修订；gitignore 登记）：<campaign_id>/
│       └── <campaign_id>/{campaign.json, events.jsonl, stages/, deliverables/}
├── tests/                                 # 既有平铺测试保持；新增分层测试目录
│   ├── support/                           # 新增共享 fixture/fake 端口（≤300）
│   ├── unit/                              # 新增 core/tools/verifiers 纯测（≤400/文件）
│   ├── contract/                          # 新增 schema/边界/安全/兼容契约测（≤400/文件）
│   ├── integration/                       # 新增 services/campaign/OSAI 本地靶场测（≤400/文件）
│   └── test_*.py                          # 既有平铺测试不变（仅 2 个超长文件 P1 拆分）
└── scripts/generate_index.py              # 变更控制后扩展扫描 redteam_forge/（紧凑分层摘要）
```

> 项目适配说明：`redteam_forge/` 保持仓库根目录包布局，不引入 `src/`/`pyproject.toml`（项目无打包化，运行/测试依赖根目录 importable 与现有子进程方式；未来打包化需另立变更）；**不向 `glue/` 新增任何 `.py`**，因此 V1 精确边集与“路径 A 6 文件”契约原样保持。

### 3.2 分层职责与依赖方向

| 层 | 目录 | 职责 | 允许依赖 | 禁止 |
|---|---|---|---|---|
| L5 接口层 | `redteam_forge/interfaces/` | CLI 参数、输出格式、退出码、唯一装配点（wiring 实例化适配器并注入服务） | `services`、`core.action_models`/`core.campaign_state`/`core.errors`、`tools`（渲染）；`adapters`（仅 `wiring.py`） | 业务逻辑、I/O 实现细节、直接 import `glue.run/payloads/engines/retest/scope` |
| L4 服务层 | `redteam_forge/services/` | 用例编排、流程协调、组合端口 | `core`（含 `core.ports`）、`tools`、`verifiers`；I/O 经注入端口 | 直接 import `adapters`；直接 `subprocess`/文件/HTTP；循环服务依赖 |
| L3 验证器包 | `redteam_forge/verifiers/` | 核心层领域判定包：各攻击面影响判定（纯判定 + 结果构造） | `core`、`tools`；数据由服务传入 | `services`、`adapters`、`interfaces`；直接执行引擎 |
| L3 适配层 | `redteam_forge/adapters/` | I/O 边界（文件/子进程/HTTP/注册表/取证/证据桥）；实现 `core.ports` | `core`（ports/数据类/errors）、`tools`、`glue.evidence` 公共面（仅 `evidence_api_bridge`） | `services`、`verifiers`、`interfaces`；import `glue.run/retest/payloads/engines/scope` |
| L2 核心层 | `redteam_forge/core/` | 领域模型、错误/端口、状态机、契约/策略/边界/调度纯规则 | `tools`（仅纯函数）、stdlib | `services`、`adapters`、`verifiers`、`interfaces`、任何 I/O |
| L0 工具层 | `redteam_forge/tools/` | canonical/估算/schema 加载/路径/argv/渲染辅助 | stdlib + PyYAML（仅 `yaml_schema_loader`） | 任何 `redteam_forge` 内部模块 |
| 冻结层 | `glue/` | 既有执行与证据核心（六合一单模块 + Path B 自含入口） | 既有边集不变；不得 import `redteam_forge` | 任何修改；被新包反向控制 |

### 3.3 与原方案模块的映射（CLI 兼容性说明）

| 原方案模块（v0.2.0 §3.3） | 新位置 |
|---|---|
| `glue/orchestrate.py` | `interfaces/cli.py` + `interfaces/wiring.py` + `services/campaign_orchestrator.py`、`stage_runner.py`、`action_executor.py`、`governor.py`、`approval_gate.py`、`report_service.py` + `core/*`（含 `errors.py`/`ports.py`） |
| `glue/planner.py` | `services/planner_service.py`、`digest_builder.py`、`adapters/planner_http_client.py`、`core/scheduler_rules.py`、`core/failure_taxonomy.py` |
| `glue/context.py` | `services/context_manager.py` + `core/context_segment_policy.py` + `tools/token_estimator.py` |
| `glue/verifiers.py` | `verifiers/` 包 |
| `glue/recon.py` | `core/asset_graph_model.py` + `services/recon_service.py` |
| `glue/operator.py` | `adapters/operator_artifact_recorder.py` + `interfaces/operator_command.py` + `adapters/report_file_writer.py` |
| `glue/evidence.py` | **保持不变**（`redteam_forge/adapters/evidence_api_bridge.py` 只调用其公共面） |

目标 CLI（实施后；原方案文档中 `python glue/orchestrate.py ...` / `glue/operator.py ...` 引用随之修正）：

```text
python -m redteam_forge playbook --playbook config/playbooks/llm_core_baseline.yaml --scope <signed-scope>
python -m redteam_forge campaign --goal <goal.yaml> --scope <signed-scope> --mode static
python -m redteam_forge operator record --campaign <id> --kind command --file <transcript.txt> --command "<cmd>"
python -m redteam_forge report --campaign <id> --template osai
```

### 3.4 命名、导入、异常与安全编码规范

- 文件/包/函数/变量：`snake_case`；类：`PascalCase`；常量：`UPPER_SNAKE_CASE`；私有前缀 `_`；目录名英文小写 snake_case（对齐方案 §7.3 规则 1）。
- 禁止通用模糊文件名：`utils.py`、`helpers.py`、`common.py`、`misc.py`、`base.py`、`manager.py`（无具体领域名的）。
- **导入规范（PEP 8）**：
  - `redteam_forge/**` 全部使用**绝对导入**（`from redteam_forge.core.ports import ...`），按 stdlib/第三方/项目内分组；无通配符导入；函数内不必要时不做延迟导入。
  - 不新增任何 `glue/*.py`；既有 glue 不做导入风格改造。
  - `__init__.py` 仅轻量元数据/显式导出（`__all__`），禁止 I/O/服务初始化/隐式副作用；不得借 `__init__` 规避分层。
- **文档与类型**：模块 docstring 说明职责/边界/规格章节；类与公开函数遵循 PEP 257；公开 API 全量类型注解；使用 `from __future__ import annotations`、`dataclasses`、`Enum`、`Protocol`；避免无约束 `Any`、可变默认参数、全局可变状态。
- **端口与依赖倒置**：`core/ports.py` 定义 `Protocol`；服务构造注入端口，便于单测 fake；`interfaces/wiring.py` 是唯一创建具体适配器处；核心/服务不感知具体文件路径/网络/子进程实现。
- **错误处理**：
  - `core/errors.py` 定义领域异常基类/子类（`ForgeError`、`ContractValidationError`、`BoundExhaustedError`、`PolicyDeniedError`、`ApprovalRequiredError`、`AdapterIOError` 等）；只抛出领域异常或明确的标准异常；
  - 禁止裸 `except:` 与静默 `pass`；捕获具体异常、保留原因链（`raise ... from exc`）；接口层统一退出码与人类可读输出，调试信息写日志/账本；
  - 使用 `with` 管理资源；子进程与 HTTP 必须超时；失败 fail-closed。
- **安全编码红线（CWE 导向）**：
  - YAML 仅 `yaml.safe_load`；禁止 `eval/exec/compile` 动态执行、`pickle/marshal`/不安全 `yaml.load`；
  - 子进程只允许 argv 数组且 `shell=False`（`tools/argv_contract.py` 校验）；禁止拼接 shell 字符串；
  - 路径经 `campaign_paths.py` 规范化并校验必须位于允许根内（防穿越，CWE-22/23）；文件读写显式 `encoding="utf-8"`；
  - 日志用 stdlib `logging`（接口/适配器边界）；禁止用 `print` 输出控制流信息；禁止日志/异常/报告写入 scope 密钥、token、完整凭据（统一脱敏）；
  - 配置/scope 快速失败（schema + fail-closed）；不信任外部 YAML/模型输出。
- 测试命名：`test_<被测模块>_<行为>.py`；新测试文件 ≤400 行（硬上限 500）；测公共行为、确定性、无真实外网、时间/ID 由端口注入。

### 3.5 项目治理与目录契约修订清单（实施前必须完成）

| 变更项 | 具体修订 | 校验/说明 |
|---|---|---|
| 方案版本升版 | `.planning/final_plan_ssot_snapshot.md`：修改头版本（v6.6→v6.7，或评审确定版本），按 §0.4 记录变更 | CI「版本号一致」要求三处同步：`AGENTS.md` 头部 `plan:` 行、方案头部、`.planning/implementation_alignment_prompt_template.md` 引用 |
| 方案 §3.3/§3.1 | 保留 glue 最小自研清单不变；新增「编排层（`redteam_forge/`）」小节：位于引擎之上的 campaign 控制层，不是新执行引擎入口；仅子进程调 `glue/run.py`/`glue/retest.py`；不改变唯一入口与五唯一组件 | 明确与核心规则关系，避免破坏“五唯一”口径 |
| 方案 §7.1 目录树 | 增加 `redteam_forge/`（分层）、`config/orchestration/`、`config/playbooks/`、`config/scenarios/`、`evidence/campaigns/`、`tests/{support,unit,contract,integration}/` 的目录职责条目 | 解决「方案外路径不得建文件」红线；所有新路径先入树 |
| 方案 §7.2 gitignore | 运行产物增加 `evidence/campaigns/*` + `!evidence/campaigns/.gitkeep` | 与 `evidence/runs/*` 同口径；避免提交 campaign 产物 |
| 方案 §7.3 命名规则 1/6/7/9 | 规则 1 发布面目录加入 `redteam_forge/`；规则 6 增加 `campaign_id` 格式（与 run_id 同构：`<UTC YYYYMMDDTHHMMSSZ>-<6位随机>`）；规则 7 目录契约增加 `evidence/campaigns/<campaign_id>/`（及子目录契约）；规则 9 适用于新 YAML | 目录契约唯一出处；违约产物不得落盘 |
| 方案 §5.5/证据契约 | 增补 campaign 证据包结构（`campaign.json`、`events.jsonl` 哈希链、`stages/01~06-*`、`deliverables/`、报告）与 hash 锚定子 run 证据包规则 | 不改变既有 `evidence/runs/<run_id>/` 契约 |
| 方案 §8.1 验收目录 | 新增 **V17 编排层模块规范**（文件规模/分层无环/安全卫生/端口注入/兼容冻结/项目目录契约），或经评审并入 V1/G7 扩展；V1-V16 文本保持不变（glue 未动，原测试原样通过） | 每个验收项有生产组件与测试载体 |
| 方案 §8.3 CI | 既有 `python -m unittest discover -s tests -v` 自动纳入新测试（无需改 job 结构）；静态 job 可保持 V2 索引检查；新增测试文件放入对应目录 | 不新增 CI 依赖；确保子目录含 `__init__.py` 可被发现 |
| `scripts/generate_index.py` | 增加 `redteam_forge/` 扫描：建议按层紧凑汇总（如 `redteam_forge/ — interfaces(4) · core(12) · …`），避免 AGENTS 行过长；新增/更新 V2 测试 | AGENTS ≤120 行预算；生成区仅 `--write` 回填，禁手改 |
| `AGENTS.md` | 仅更新生成区（含 `redteam_forge/`）与头部 `plan` 版本行；手写区原则上不变，如需补充 Core Rule 注记，须保持 ≤120 行总预算与 ≤80 行手写区 | 不改生成区手工内容；CI V2 与版本一致 |
| `.gitignore` | 按 §7.2 修订；本地确认 `evidence/campaigns/` 不被跟踪 | 与目录契约一致 |
| `README.md` | 默认不改（极简约 30 行）；若评审要求公开 `python -m redteam_forge` 入口，仅加最小运行指引，走同一变更控制 | 不新增厂商薄壳/文档 |
| `config/constraints.txt` | **不变**：新包仅依赖 stdlib + PyYAML（锁定 6.0.5） | 不引入新运行时依赖；可选 dev 工具不在本轮加入 |
| `tests/test_integration_verify.py` 等既有测试 | **不修改语义**；glue 未改动，V1/E01/Evidence 源文本/公共面测试应原样通过 | 若意外需要修改，说明方案已偏离冻结边界，应停止评审 |

---

## 4. 现有超长文件处置清单

### 4.1 `glue/run.py`（877 行）— 冻结例外
- 不修改、不移动、不拆分；列入 `LEGACY_FROZEN_ALLOWLIST`（基线 877，只减不增）。
- 与要求 3 冲突时核心冻结优先（§1.3）。未来若需严格 ≤500，另立变更控制内部委托拆分（不改路径/CLI/函数签名），本轮不执行。

### 4.2 `glue/evidence.py`（745 行）— 项目架构冻结例外（修正 v0.2）
- 方案 §3.3/§7.1 将其定义为「证据域单模块（六合一，约 450–900 行）」；745 行在批准设计区间内，且为 V1/V4/V12/V13 与公共面测试的单一实现载体。
- 裁决：**不拆分、不改结构、不改公共符号/字节语义**；列入 `LEGACY_FROZEN_ALLOWLIST`（基线 745，只减不增；新增功能不得向该文件堆叠行数）。
- 新能力（impact 事件消费/影响聚合/证据完整度上报）通过 `redteam_forge` 验证器/适配器/新增编排层事件完成；确需扩展 `glue.evidence` 公共函数时，另立变更控制并按需评估备选方案 B。

### 4.3 `glue/engines.py`（425 行）— Path B 自含入口，不拆分（修正 v0.2）
- 方案 §3.3「路径 B 专用 1 文件（三合一）」，E01 要求零 `glue.*` import 维持子进程边界；425 行 ≤500 硬上限。
- 裁决：按「专用执行入口」类别（≤500）合规，不拆分、不新增 `glue/_engines/`；保持 `python -m glue.engines` 与 `config/engines.yaml` 契约不变。
- 未来若 >500 行：另立 ADR 与 V1/E01 测试口径修订后再拆分；本轮不做。

### 4.4 超长测试文件拆分（2 个）

| 现有文件 | 行数 | 拆分目标 | 预计行数 | 说明 |
|---|---:|---|---:|---|
| `tests/test_run_entry.py` | 553 | `tests/contract/test_run_entry_cli.py`、`tests/contract/test_run_entry_scope_dispatch.py`、`tests/contract/test_run_entry_v1_contracts.py` + `tests/support/run_entry_fixtures.py` | 180–220 / 180–220 / 140–180 / ≤150 | 按职责拆：CLI/参数/退出码；scope/dry-run/分派；V1 源文本契约；共享 Fake/临时目标/密钥构造 |
| `tests/test_engines_path_b.py` | 527 | `tests/contract/test_engines_path_b_cli.py`、`tests/contract/test_engines_path_b_dispatch.py`、`tests/contract/test_engines_path_b_schema.py` + `tests/support/path_b_fixtures.py` | 160–210 each + ≤140 | 按 seam① CLI、seam② run 分派、schema/负例；共享 fixture |

**迁移注意**：拆分文件进入 `tests/contract/` 子包（含 `__init__.py`），`tests/support/` 放 fixture；在 `support/repo_paths.py` 提供 `REPO_ROOT` 并注入 sys.path；确保 `python -m unittest discover -s tests -v` 可发现；原有断言/用例名核对无遗漏（先新后删，红→绿）；其余既有 `tests/test_*.py` 保持原路径不动（≤500 已合规），P2 可选迁移不强制。

### 4.5 其它脚本审计
- `.agents/skills/**/scripts/*.py`：≤274 行 ≤300；不改名/不移动（技能引用固化）；全仓 snake_case 迁移另立 P2 变更。
- `.planning/skills/dev-workflow/scripts/validate_skill.py`（304 行）：非产品运行时；例外；P2 可选拆至 ≤300。
- `scripts/generate_index.py`（122 行）：不改结构，仅按 §3.5 走变更控制扩展扫描。

---

## 5. 依赖关系与无环保障

### 5.1 依赖规则（导入矩阵）

| 源 \ 目标 | tools | core（含 ports/errors） | verifiers | adapters | services | interfaces | glue.evidence（仅 bridge） |
|---|---|---|---|---|---|---|---|
| tools | — | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| core | ✓（纯工具） | 同包内单向（errors/models→ports） | ✗ | ✗ | ✗ | ✗ | ✗ |
| verifiers | ✓ | ✓ | 同包内单向（registry→surface） | ✗ | ✗ | ✗ | ✗ |
| adapters | ✓ | ✓（ports/数据类/errors） | ✗ | 同包内互不依赖 | ✗ | ✗ | ✓（仅 `evidence_api_bridge.py`） |
| services | ✓ | ✓ | ✓ | ✗（仅经注入的 `core.ports` 端口） | 单向：orchestrator→其它 service（叶子不反向） | ✗ | ✗（经注入的 EvidenceBridge 端口） |
| interfaces | ✓（渲染辅助） | ✓（模型/常量/errors） | ✗ | ✓（仅 `wiring.py` 装配） | ✓ | — | ✗ |
| glue（冻结） | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | 既有边集不变，零修改 |

- **服务层内部拓扑（单向无环）**：
  `interfaces.wiring → 构造 adapters 并注入 → campaign_orchestrator → {stage_runner, action_executor, governor, approval_gate, outcome_verifier, report_service, recon_service, planner_service(门控), adaptive_payload_lab(门控), context_manager(门控)}`
  `planner_service → digest_builder / core.scheduler_rules / 注入的 PlannerClient 端口`
  `stage_runner → action_executor / core.task_contract / core.bounds_enforcer / 注入的 Runner、Ledger 端口`
  `outcome_verifier → verifiers.verifier_registry / core.failure_taxonomy / 注入的 EvidenceBridge、Ledger 端口`
  叶子服务（governor/approval_gate/digest_builder/report_service）不得反向 import orchestrator；共享逻辑放 `core/` 或 `tools/`；服务不得直接 import `adapters`。
- **跨边界规则**：
  - `redteam_forge` 永不 import `glue.run/glue.retest/glue.payloads/glue.engines/glue.scope`；仅 `adapters/evidence_api_bridge.py` 可 import `glue.evidence`（只用公共面）。
  - `glue/*` 永不 import `redteam_forge`；本方案不改 glue，因此既有 V1/E01 精确边集自然保持。
  - 执行边界继续用子进程 + argv 数组（`adapters/subprocess_argv_runner.py`）调用 `glue/run.py` / `glue/retest.py`，无 import 引擎或 mock 引擎。
- **导入风格与无副作用**：`redteam_forge/**` 一律绝对导入；无通配符；`__init__.py` 不 import 服务/适配器、不读取环境/文件/网络。
- **运行时无环机制**：服务经构造函数注入 `core/ports.py` 协议实现；`interfaces/wiring.py` 为唯一装配点；延迟导入仅用于门控可选功能且不形成顶层回边。

### 5.2 机械校验测试（零新增依赖，stdlib `ast`）

1. `tests/unit/test_architecture_layers.py`
   - 扫描 `redteam_forge/**/*.py` 构建 import 图；断言 §5.1 许可矩阵；断言无相对导入/通配符；`services` 不直接 import `adapters`（仅 `wiring.py` 可装配）；`core` 不 import I/O 模块；`redteam_forge` 不 import 冻结执行/证据模块（除 `evidence_api_bridge` 导 `glue.evidence`）；
   - Tarjan/DFS 检测 SCC：任何环即 fail（TYPE_CHECKING 分支单独检查无运行时回边）。
2. `tests/unit/test_glue_freeze_contract.py`
   - 断言 `glue/run.py`、`retest.py`、`payloads.py`、`scope.py`、`evidence.py`、`engines.py`、`intent_to_cli.yaml` 的 sha256 与基线一致；断言 `glue/` 顶层 `.py` 集合仍为原 6 个（禁止新增顶层 glue 文件）；
   - 既有 `TestV1ImportGraph`、`TestModuleDiscipline` 原样保留运行；若需改动它们即视为违反冻结面并阻断。
3. `tests/contract/test_python_file_limits.py`
   - 按 §1.2 对新增/重构文件执行上限；`LEGACY_FROZEN_ALLOWLIST = {"glue/run.py": 877, "glue/evidence.py": 745}` 仅允许不增；`glue/engines.py` 按入口类 ≤500；新文件 snake_case 命名；新文件行宽 ≤100、无 tab、UTF-8、尾换行；新测试文件 ≤400（硬上限 500）。
4. `tests/unit/test_security_hygiene.py`
   - AST/源扫描 `redteam_forge/**` 与新增测试：禁止 `eval/exec/compile`、`pickle/marshal`、不安全 `yaml.load`（强制 `yaml.safe_load`）、`shell=True`、裸 `except:`；禁止 `print(` 出现在 `core/services/adapters`（CLI 输出层用 `sys.stdout`/渲染函数）；确认仅 `evidence_api_bridge` 可 `import glue.evidence`。
5. `tests/unit/test_error_contract.py`
   - 覆盖领域异常层次、异常原因链、接口层退出码映射、适配器错误包装与敏感信息不泄露。

---

## 6. 目标模块规模估算与 WP 映射

- 新增 `redteam_forge/` 运行时代码估算约 **5,200–7,300 行**（40+ 模块，单文件均 ≤ 类别上限：工具/接口 ≤300、核心/服务/适配/验证 ≤400、硬上限 500；较未拆分模块估算上浮来自模块边界/契约/端口注入/错误层次/CLI 薄层）。
- 既有 glue 代码 **0 行修改**；仅拆分 2 个超长测试文件（净增约 200–350 行测试模板/共享 fixture）；配置 YAML 与测试新增按原方案 v0.2 执行。
- 新增 Python 中门控 P2（planner/digest/adaptive/context）约 1,300–2,000 行；P0/P1 静态主线约 3,900–5,300 行。

| Work Package | 新目录主要落点 | 优先级 |
|---|---|---|
| WP-01 契约/schema/bounds | `core/errors.py`、`core/ports.py`、`core/action_models.py`、`core/task_contract.py`、`core/bounds_enforcer.py`、`tools/yaml_schema_loader.py` + `config/orchestration/*` | P0 |
| WP-02 静态编排执行器 | `interfaces/cli.py`、`interfaces/wiring.py`、`services/campaign_orchestrator.py`、`stage_runner.py`、`action_executor.py`、`governor.py`、`approval_gate.py`、`adapters/*` | P0 |
| WP-03/04 覆盖与验证器 | `verifiers/*`、`adapters/evidence_api_bridge.py`（调用既有 `glue.evidence` 公共面，不改它） | P0 |
| WP-05 取证与报告 | `adapters/operator_artifact_recorder.py`、`report_file_writer.py`、`interfaces/operator_command.py`、`services/report_service.py` | P0/P1 |
| WP-06 执行面 harness | 既有 `.agents/skills/mcp-attack/scripts`（≤274；工作树 E-02 不触碰）；新增 harness 落 `adapters`/本地测试目录 | P0/P1 |
| WP-07 侦察与资产图 | `core/asset_graph_model.py`、`services/recon_service.py` | P1 |
| WP-08 自适应载荷实验室 | `services/adaptive_payload_lab.py` + `verifiers/*` + `adapters/planner_http_client.py`（门控） | P2 |
| WP-09 Planner 决策面 | `services/planner_service.py`、`digest_builder.py`、`core/scheduler_rules.py`、`failure_taxonomy.py` | P2 |
| WP-10/11 评测与 OSAI | 测试/配置层（profiles/playbooks、`tests/integration/`） | P1 |
| WP-15 六步任务循环/边界 | `core/task_stages.py`、`task_contract.py`、`bounds_enforcer.py`、`services/stage_runner.py` | P0 |
| WP-16 上下文 snip 回收 | `core/context_segment_policy.py`、`services/context_manager.py`、`tools/token_estimator.py` | P2 |
| 既有 glue | **冻结零修改**；新增 `test_glue_freeze_contract.py` 守门 | P0 |
| 测试拆分 | `tests/contract/test_run_entry_*.py`、`test_engines_path_b_*.py`、`tests/support/*` | P1 |

---

## 7. 分阶段实施计划（优先 P0/P1 新增模块）

### 阶段 0：项目治理先行与基线门禁（P0，未改任何生产代码前）

| 任务 | 交付物 | 验证标准 |
|---|---|---|
| T0-1 **P4 变更控制与方案升版** | 按 §3.5 修订《最终定稿方案》（§3.1/§3.3/§5.5/§7.1/§7.2/§7.3/§8.1/§8.3）、版本号递增；同步 AGENTS.md 头部、方案头部、提示词模板引用 | CI 版本号一致通过；新路径全部在 §7.1 目录树中；方案文档评审通过 |
| T0-2 索引与目录契约准备 | 扩展 `scripts/generate_index.py`（紧凑分层摘要）、AGENTS 生成区脚本回填；`.gitignore` 增加 `evidence/campaigns/*` + `!.gitkeep`；目录契约写入 §7.3 | `generate_index --check` 通过；AGENTS ≤120 行；V2 测试绿 |
| T0-3 落地规则测试与冻结守门 | `tests/contract/test_python_file_limits.py`、`tests/unit/test_architecture_layers.py`、`tests/unit/test_glue_freeze_contract.py`、`tests/unit/test_security_hygiene.py`；冻结 allowlist（run 877、evidence 745 只减不增） | 规则测试全绿；违规样例被拒（超行/超宽/模糊名/通配符/eval/shell=True/裸 except/新增顶层 glue 文件）；既有全量测试绿 |
| T0-4 创建包与测试骨架 | `redteam_forge/{interfaces,core,services,tools,adapters,verifiers}/__init__.py`；`tests/{support,unit,contract,integration}/__init__.py`；预留 errors/ports/wiring 契约位置 | 目录符合 §3.1；`unittest discover -s tests -v` 发现既有+新测试；`__init__` 无副作用 |

### 阶段 1：P0 新增模块按分层落地（最高优先；不改 glue）

实施顺序（每文件落盘即过行数/格式/分层/安全测试；先写契约测试红→绿；公开 API 带 docstring 与类型注解）：

1. **tools 层**：`canonical_json.py`、`yaml_schema_loader.py`、`campaign_paths.py`、`argv_contract.py`、`markdown_tables.py`、`token_estimator.py`；
2. **core 层（静态）**：`errors.py`、`ports.py`、`action_models.py`、`task_contract.py`、`bounds_enforcer.py`、`task_stages.py`、`policy_rules.py`、`campaign_state.py`、`scheduler_rules.py`（静态排序）、`failure_taxonomy.py`；
3. **adapters 层**：`campaign_ledger_store.py`、`registry_loader.py`、`subprocess_argv_runner.py`、`operator_artifact_recorder.py`、`report_file_writer.py`、`evidence_api_bridge.py`（实现 `core.ports`；超时/窄异常包装/脱敏）；
4. **verifiers 包**：`verifier_registry.py`、`verifier_result.py`、`artifact_matchers.py`、`llm_verifiers.py`、`agentic_verifiers.py`、`mcp_verifiers.py`、`rag_embedding_verifiers.py`、`supply_infra_verifiers.py`；
5. **services（静态）**：`campaign_orchestrator.py`、`stage_runner.py`、`action_executor.py`、`governor.py`、`approval_gate.py`、`outcome_verifier.py`、`report_service.py`；
6. **interfaces**：`cli.py`、`operator_command.py`、`wiring.py`、`__main__.py`；
7. **测试**：`tests/unit/test_task_contract.py`、`test_bounds_enforcer.py`、`test_scheduler_rules.py`、`test_error_contract.py`、`tests/contract/test_verifiers_registry.py`、`tests/integration/test_campaign_static.py`、`test_six_stage_flow.py` 等（新测试 ≤400；mock/dry-run、无真实出网、端口注入 fake）。

**阶段 1 验收**：新文件 100% 满足行数/行长/命名/类型/文档规则；架构无环/安全卫生/冻结守门测试全绿；`glue/` 全部文件哈希与基线一致（0 修改）；既有全部测试（V1/E01/Evidence/V4/V12 等）原样通过；静态 mock 流程可经 `python -m redteam_forge campaign --mode static` 跑通六阶段并落盘。

### 阶段 2：P1 新模块与超长测试拆分

| 任务 | 内容 | 验证标准 |
|---|---|---|
| T2-1 P1 新模块 | `core/asset_graph_model.py`、`services/recon_service.py`；OSAI/profile/eval 与本地靶场辅助（`adapters`/测试层，均 ≤上限） | 上限/分层/无环全过；资产图与路径状态测试通过 |
| T2-2 超长测试拆分 | `tests/test_run_entry.py`、`tests/test_engines_path_b.py` 按 §4.4 拆入 `tests/contract/` + `tests/support/`；支持模块放 `tests/support` | 新测试文件 ≤400；原断言无遗漏；`unittest discover` 全绿；不修改 glue 生产代码 |
| T2-3 兼容/治理回归 | 方案文档映射（原 `glue/orchestrate.py` 等引用改新 CLI/路径）；`generate_index --write`（若 §3.5 已扩展）；`.gitignore` 验证 | 全量测试绿；`generate_index --check` 绿；旧 scope/旧证据链/`python -m glue.engines`/`from glue.evidence import ...` 全过 |

### 阶段 3：P2 门控自主模块 + 可选收尾

- **P2 新增（AG 门放行后）**：`services/planner_service.py`、`digest_builder.py`、`adaptive_payload_lab.py`、`context_manager.py`；`core/context_segment_policy.py`；`adapters/planner_http_client.py`；对应 `tests/unit/test_context_segment_policy.py`、`test_context_manager_snip.py`、`tests/contract/test_planner_contract.py`、`tests/integration/test_policy_gate_autonomy.py`（均 ≤400）。
- **可选收尾**：存量平铺测试按目录迁移（需保持 discover 与路径断言）；`.agents/skills` 脚本 snake_case 迁移（需同步 SKILL 引用与索引）；`.planning` 304 行 validator 拆分；均不阻塞 P0/P1。
- **阶段 3 验收**：非豁免新 `.py` 100% 满足类别上限；`LEGACY_FROZEN_ALLOWLIST` 仅含 `glue/run.py` 877、`glue/evidence.py` 745（未增）；`glue/engines.py` 425 未变；依赖图零循环；全量测试与 CI 绿。

---

## 8. 验证标准与 CI 门禁（汇总）

| 标准 | 量化判定 | 落地方式 |
|---|---|---|
| 文件行数与格式 | 新文件：工具/接口 ≤300、新增测试 ≤400、核心/服务/适配/验证 ≤400、硬上限 500；行宽 ≤100、UTF-8/LF/无 tab/尾换行；`glue/run.py` 877 与 `glue/evidence.py` 745 冻结不增；`glue/engines.py` 425 不变且 ≤500 | `test_python_file_limits.py` |
| 命名规范 | 新增/重构文件全小写 snake_case；无禁止通用名；目录/包单一职责 | 同一测试 + 评审 |
| 依赖无环与分层 | `redteam_forge` import 图 SCC=0；矩阵违例=0；无相对/通配符导入；`services` 不直接 import `adapters`；仅 `wiring.py` 装配；唯一 glue 依赖为 `evidence_api_bridge → glue.evidence` 公共面 | `test_architecture_layers.py` |
| 冻结核心/证据不变 | `glue/` 6 文件 + `intent_to_cli.yaml` sha256 与基线一致；顶层无新增 glue `.py`；V1 精确边集、E01 零 glue import、Evidence 源文本/公共面、V4/V12 原测试全绿 | `test_glue_freeze_contract.py` + 既有测试 |
| 安全卫生 | 新代码 `eval/exec/compile/pickle/marshal`、不安全 `yaml.load`、`shell=True`、裸 `except:`、`core/services/adapters` 中 `print` = 0；子进程/HTTP 超时；日志脱敏 | `test_security_hygiene.py` + 评审 |
| 异常与错误 | 领域异常层次完备；错误原因链保留；接口退出码映射；无敏感信息泄露 | `test_error_contract.py` |
| 类型与文档 | 公开模块/类/函数 docstring 100%；公开 API 类型注解 100%；`from __future__ import annotations`、dataclasses/Enum/Protocol | 抽查 + 评审；可选 mypy 经 ADR |
| 可测试性 | core/tools 纯逻辑无 I/O；服务通过 fake 端口离线单测；适配器契约测覆盖错误路径 | 测试结构 + 评审 |
| 覆盖率目标 | `core/tools/verifiers` 行覆盖 ≥90%；新增代码整体 ≥85%（可选 `coverage` dev 工具，经 ADR 锁定；未装时以测试映射 + 评审替代） | 覆盖率报告/评审 |
| 项目治理一致 | 方案版本三处同步；`redteam_forge`/新配置/`evidence/campaigns` 在 §7.1/§7.3 登记；AGENTS 生成区 `--check` 绿；AGENTS ≤120 行；新目录 gitignore 生效；现有 CI 命令不变 | CI 版本一致 + V2 + 评审 |
| 兼容性 | 旧 scope/旧证据链/旧 CLI/`python -m glue.engines`/`from glue.evidence import ...` 全过；既有测试无需改语义 | 全量回归 |
| 可维护性 | 单一职责、公开文档/类型、`__all__`；无超长新增；无 <40 行且无独立职责碎片；`print` 不用于控制流 | 测试 + 评审 |
| 观测与配置 | 日志走 `logging` 且脱敏；审计事件走账本；配置 schema 校验失败 fail-fast | 测试 + 评审 |

---

## 9. 兼容性、项目风险与回退

- **零改动冻结面**：`glue/` 全部 6 个代码文件（含 `evidence.py`/`engines.py`）与 `intent_to_cli.yaml` 零修改；`glue/evidence.py` 公共面与字节语义、`python -m glue.engines`、V1/E01/Evidence/Retest 测试原样保持；不存在“门面切换”回退风险。
- **新包隔离**：`redteam_forge/` 为纯新增目录；不 import 执行层（仅 `evidence_api_bridge` 导 `glue.evidence` 公共面）；通过子进程 + argv 数组调 `glue/run.py`/`retest.py`；旧工作流与 CLI 零影响。
- **项目治理风险（最高优先处理）**：
  1. **方案外路径风险**：任何新文件前必须完成 §3.5 的 §7.1/§7.3/§7.2/§8.1 修订与版本升版，否则违反 SSOT 与目录红线；
  2. **版本同步风险**：方案升版必须同步 `AGENTS.md` 头部、方案头部、提示词模板（CI 会拦截）；生成区仅 `--write` 回填；
  3. **AGENTS 行预算风险**：`redteam_forge/` 索引须用紧凑分层摘要，避免手写区膨胀超过 ≤120 行预算；
  4. **目录契约/gitignore 漂移**：`evidence/campaigns/<campaign_id>/` 必须写入 §7.3 规则 7 与 §7.2，`campaign_id` 遵循固定格式；违约产物不得落盘；
  5. **共享文件锁/并行工作树**：当前工作树含 E-02 未提交改动（`glue/engines.py`、`config/engines.yaml`、`mcp-attack`、`tests/test_mcp_harness_engine.py` 等），实施必须避开或等待其合入；修改 `scripts/generate_index.py`、AGENTS、方案文档前按总控 §九 9.4 登记文件锁。
- **技术与质量风险**：
  - 过度拆分/碎片化：按 §1.2 最小内聚模块规则评审否决；行数上限为启发式，不牺牲可读性；
  - 最佳实践形式化：可机械判定项（行数/导入/分层/安全红线/冻结哈希）由零依赖 AST 测试守门；主观项入 PR 评审清单；
  - 注入/密钥/日志风险：统一在 `core/errors.py` + `tools/*` + `adapters/*` 治理；安全卫生测试强制；
  - 工具链风险：不强制引入新 dev 依赖；若启用 `ruff/black/mypy/coverage`，须另立 ADR 并在约束文件中锁版本，不改现有 CI 必需依赖；
  - 冻结例外压力：禁止新增行数进入 `run.py`/`evidence.py`；新增证据/报告能力通过 `redteam_forge` 适配层与既有 `glue.evidence` 公共函数组合实现，确需修改 glue 时另立变更控制并重新评估备选方案 B。

---

## 10. 执行清单（可直接开单）

1. T0-1 P4 方案升版 + 版本三处同步（方案 §3.1/§3.3/§5.5/§7.1/§7.2/§7.3/§8.1/§8.3 + AGENTS 头部 + 模板引用）（P0，最先）
2. T0-2 扩展 `scripts/generate_index.py`（紧凑分层摘要）、AGENTS 生成区回填、`.gitignore` 增加 `evidence/campaigns/*`（P0）
3. T0-3 落地规则/分层/冻结/安全测试：`test_python_file_limits.py`、`test_architecture_layers.py`、`test_glue_freeze_contract.py`、`test_security_hygiene.py`（P0）
4. T0-4 创建 `redteam_forge/` 与 `tests/{support,unit,contract,integration}/` 骨架（P0）
5. T1-1 `redteam_forge/tools/` 6 模块（P0）
6. T1-2 `redteam_forge/core/` 静态核心 10 模块（含 `errors.py`、`ports.py`；P0）
7. T1-3 `redteam_forge/adapters/` 6 模块（P0；`evidence_api_bridge` 只调 `glue.evidence` 公共面）
8. T1-4 `redteam_forge/verifiers/` 8 模块（P0）
9. T1-5 `redteam_forge/services/` 静态服务 7 模块 + 门控占位接口（P0；仅经端口做 I/O）
10. T1-6 `redteam_forge/interfaces/` CLI/operator/`wiring.py`/`__main__`（P0）
11. T1-7 P0 单元/契约/集成测试（含六阶段、边界、覆盖、安全卫生、错误契约；≤400/文件）（P0）
12. T2-1 `core/asset_graph_model.py` + `services/recon_service.py` 及测试（P1）
13. T2-2 拆分 `tests/test_run_entry.py`、`tests/test_engines_path_b.py` 及 support（P1；glue 不动）
14. T2-3 兼容性测试/文档映射/`generate_index --write`（P1）
15. T3-1 P2 门控模块（planner/digest/adaptive/context）及拆分后测试（P2，过 AG 门后启动）
16. T3-2 可选测试目录迁移与技能脚本命名收尾（P2）

**完成定义（DoD）**：新包全部文件按分层落位且行数/行长/命名/格式达标；公开 docstring/类型注解齐全；无安全红线违规；`glue/` 全部文件零改动（哈希与基线一致，V1/E01/Evidence/V4/V12 原测试全绿）；依赖图无环且由测试强制（服务仅经 `core.ports` 注入）；方案 §7.1/§7.3/§7.2/§8.1 与新目录/契约一致且版本三处同步；AGENTS 生成索引 `--check` 绿且 ≤120 行；全量新旧测试与现有 CI 门禁通过；旧 scope/旧证据链/`python -m glue.engines`/`from glue.evidence import ...` 全兼容。
