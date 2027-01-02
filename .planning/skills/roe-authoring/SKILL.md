---
name: roe-authoring
version: "1.0"
description: redteam-forge ROE 创建标准技能——攻击正式开始前起草 ROE-I 并走 G0 全量确认闸（设计 §7 · G0 技能载体）：Phase A 采集与缺口检测（fail-closed）→ Phase B 生成与回读确认 → Phase C 单源双形态与派生签名 → Phase D 交付登记，每步带完成判据。
---

# ROE 创建标准技能（roe-authoring）

> 定位：流程封装入口，不是事实源。规格只引用 ROE 设计 v1.3（`.planning/governance/roe-design-v0.1.md`，§ 号冻结）章节号；ROE-M 基线 = `.planning/governance/roe-master.md`；ROE-I 模板 = `.planning/governance/roe-instance-template.md`。冲突以设计原文为准（语义逐字保真），发现规格缺口走 P4 变更控制，禁止就地私改。
> 落位：`.planning/skills/roe-authoring/`（bookkeeping 层，入 git、不入分发面）；不得复制到 `.agents/skills/`（固定攻击技能资产面）。调用：engagement kick-off 前由技能编排契约装配为第一步（G0 拥有者，设计 §7.3），或显式输入「按 roe-authoring 起草 ROE」。
> 分工边界：本技能管「ROE-I 怎么起草、怎么确认、怎么派生签署」的 G0 全流程；glue 派生器/G1 校验管执行面（roe-implementation P1）；framework-review 管季度符合性复核。

## 一、何时用

- 任何攻击 engagement 正式开始前（kick-off 前置；未产出已确认 ROE-I → 后续技能不装配，fail-closed，设计 §7.3）
- ROE-I 任何内容修改后（digest 变化即触发重新机检 + 重新全量确认）
- ROE 签署后 scope 派生 / local.yaml 值段渲染 / roe_digest 绑定（Phase C，与 glue 派生器衔接）

## 二、权威输入（只引用，不复述规格）

| 角色 | 路径 | 用途 |
|---|---|---|
| ROE 规格 SSOT | `.planning/governance/roe-design-v0.1.md`（v1.3 评审定稿） | §3 八节结构 / §4 T1–T7 字段全集 / §5 G0–G5 护栏 / §7 四相流水线；只引章节号 |
| ROE-M 基线 | `.planning/governance/roe-master.md` | T3 全量基线 D-01..D-10 + S1/S2/S3 分级 + 强度分级 + 中止准则模板（Phase A 呈递默认禁止集） |
| ROE-I 模板 | `.planning/governance/roe-instance-template.md` | 八节空表 + 单源双形态纪律（digest 以机读形态为准） |
| 架构 SSOT | `docs/architecture/INDEX.md`（v8.2） | 执行面架构与命名 10 硬规则（§7.3）；只引章节号 |
| 机检脚本 | `.planning/skills/roe-authoring/scripts/roe_check.py` | 完整性机检（Phase B）+ 缺口检测（Phase A）+ roe_digest（Phase C）；测试载体 tests/test_roe_authoring.py |
| 编排契约 | `.planning/governance/skill-combination-contract.md` | kick-off 前置装配（§7.3） |
| 自校验 | `scripts/validate_skill.py`（本技能） | 落位/结构/指针/红线三闸自证（运行命令见脚本头注） |

## 三、核心流程（四相流水线 · 每步带完成判据）

### Phase A —— 采集与缺口检测（fail-closed）

- 解析用户输入：攻击目标对象、强度、时间窗、禁止对象/规则等；调 `roe_check.py --gap` 执行缺口检测。
- **缺口检测规则**：给出攻击目标但未明确禁止项/规则 → **不静默继续**：立即告警「未检测到明令禁止项声明」→ 呈递 ROE-M 红线基线（D-01..D-10）作为默认禁止集 → 结构化追问补齐（禁止目标？禁止动作？强度上限？时间窗？）→ **务必确认后才继续**。
- 语义裁决：**沉默 ≠ 许可**；歧义从严解释（fail-closed 口径）。
- 歧义检测：目标声明含歧义（IP 段覆盖管理接口、通配域名、共享网段、共享宿主机）→ 逐条标记并追问，不得猜测。
- 完成判据：`roe_check.py --gap` 输出 status=OK 且 proceed_allowed=true；GAP/AMBIGUOUS 态一律停于追问。

### Phase B —— ROE-I 生成与回读确认

- 依确认输入填写 T1–T7（模板字段全集）；机检完整性（必填字段、枚举合法、T1 非空、T3 ⊇ ROE-M 基线）：`roe_check.py --yaml <roe.yaml>`。
- **回读验证（read-back，军事/航空通信纪律）**：以规范格式全文回显 ROE → 用户逐项核对 → 确认事件（含内容 hash）留痕（execution_log append-only）→ 任何内容修改 → 重新机检 + 重新确认（digest 变化即触发）。
- **凭据同批预置**：确认交互同窗完成凭据 env 变量预置（值不入仓不入 ROE；T1 仅 env_ref 变量名）——执行路径上无独立凭据人工闸；运行时 env 缺失 → fail-closed 拒跑。
- 完成判据：validate_instance ok=true + 回读确认事件留痕在册。

### Phase C —— 双形态产物与派生签名（防误读/错读/漏读）

- **单源双形态**：同一结构化源渲染「人读 markdown（确认面）+ 机读 YAML（执法面）」，roe_digest 以机读形态为准（`roe_digest()` · canonical JSON SHA-256 · 自引用排除）。
- **下游零文本解析**：后续所有环节（scope 派生、G1/G2 检查、G3 重注入、agent 上下文注入）只读结构化 YAML / 派生 scope 字段。
- **规范渲染注入**：G0 注入与 G3 红线重注入统一由规范渲染器从 YAML 生成逐字相同的文本。
- 派生 → 一致性断言 → 自动签名（G0 确认后「派生 → 断言 → MAC 签名 → run.py 启动」零人工步骤，设计 §2.1/§5.2）。
- 完成判据：md 形态 digest 与机读重算值逐字一致（verify_dual_form=true）+ 派生产物（scope payload + local.yaml 值段）落盘。

### Phase D —— 交付与登记

- 产物：ROE-I（md + YAML）+ 签名 scope payload + 确认事件（execution_log）+ roe_digest；实例落位 `.planning/engagements/<engagement_id>/`（roe.md + roe.yaml）。
- 技能合规：命名过 10 硬规则；三件登记（README §7.1 + linkage-map + 索引回填如涉）；validate 断言。
- 完成判据：产物四件落盘 + 登记核对通过 + validate_skill 退出码 0。

## 四、红线（违者即停）

- 无 ROE / 未获全量确认不启动攻击流程（G0 fail-closed，与 verify_scope 同级；QA-B-06 mock 不豁免的同类纪律）；ROE 全量确认为内嵌人工确认点，不被入口级「确认」预豁免。
- 所有执行经 `glue/run.py`；本技能文档与产物零绕过 run.py 直连引擎 CLI 的命令。
- 语义逐字保真：S1 不可豁免（D-05/06/08/09/10 命中即全停、无临时允许路径）、默认拒绝、注入闸、延迟决策队列、预飞粒度、续跑不重确认——禁弱化或改写设计 v1.3 语义。
- ROE-I 禁止集 ⊇ ROE-M 基线（只能更严不能更松）；本技能不修改 ROE-M（升版走变更控制）。
- 凭据不入库不入证据不入 ROE：T1 auth 段仅 env_ref 变量名；沉默 ≠ 许可；歧义从严。
- 禁伪造确认事件与 digest；execution_log append-only。

> **纠错回写薄指针（8.4 节）**：执行后交接物验真与错误结论回写按 `arch-ssot-governance/references/unified-format.md` 8.4 节 + `ops-improvement-loop` 决策表／五级分级；本技能既有判据／门／流水线零改动（热路径豁免 · ASR 影响: 需评估 · 证据完整性: 正向）。
> **确证行薄指针（8.5 节）**：完成声明／反思／纠正／核实须按 `arch-ssot-governance/references/unified-format.md` 8.5 节落 CERT 确证行（V|X|P 三态 + 证据指针 + 独立复核），禁裸声明与虚假反思／虚假纠正／虚假报告；本技能既有判据／门／流水线零改动（热路径豁免 · ASR 影响: 需评估 · 证据完整性: 正向）。


## 五、产出落点

| 产出 | 落点 | 说明 |
|---|---|---|
| ROE-I 实例 | `.planning/engagements/<engagement_id>/roe.md` + `roe.yaml` | 单源双形态（实例面，gitignore 口径随 engagements 目录纪律） |
| 签名 scope payload + 派生值段 | glue 派生器产物（P1 落位） | ROE-I → scope payload + targets/*.local.yaml 值段 |
| 确认事件 | `.planning/execution_log.jsonl` | append-only · G0 确认留痕（内容 hash） |
| 过程产物 | `.planning/stages/<需求 slug>/` | bookkeeping 层 |

## 六、参考与验证脚本

- 自动验证：`.venvs/pyrit/Scripts/python.exe .planning/skills/roe-authoring/scripts/validate_skill.py`（退出码 0 为通过）
- 机检：`python .planning/skills/roe-authoring/scripts/roe_check.py --yaml <roe.yaml> [--signed]` / `--gap`（缺口检测 · EXIT 0=放行 / 2=确认前不继续）
- 测试载体：`tests/test_roe_authoring.py`（24 用例 · 设计 §8 P0 验收列）

## 记录

- 2026-12-30 v1.0 创建（ROE-P0-02/P0-03 工单 · roe-implementation 需求）：设计 §7 四相流水线 A–D 落位；机检脚本 roe_check.py（完整性/缺口检测 fail-closed/单源双形态 digest）+ tests/test_roe_authoring.py 24 用例（TDD 红→绿）；三件登记（README §7.1 + linkage-map §二）同批；S-EX-3 分级定位 = 治理/流程技能（bookkeeping 层，非攻击面资产）。
- 2027-01-02（纠错回写闭环 · L2 轻量 · 用户拍板四项推荐值）：接入 unified-format 8.4 节执行后纠错回写与交接物验真薄指针，全体技能生效；既有判据／门／流水线零改动（热路径豁免），未 bump 版本。
- 2027-01-02（确证行与反虚假闭环 · L2 轻量 · 用户拍板三项推荐值）：接入 unified-format 8.5 节确证行（CERT 三态）与反虚假三禁薄指针，全体技能生效；既有判据／门／流水线零改动（热路径豁免），未 bump 版本。
