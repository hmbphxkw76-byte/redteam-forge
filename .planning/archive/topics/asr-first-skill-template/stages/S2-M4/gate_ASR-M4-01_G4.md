# ASR-M4-01 · G4 形式化背书门禁记录

> 日期：2027-01-01｜状态：**G4 达成（8/8 形式化资产可指认其背书的攻击能力；5 条形式化规则在案）**，M4 六相环 `done`，零债务移交 M5
> 方法论唯一出处：`.planning/skills/assurance-methodology/SKILL.md` v1.2（M4 形式化背书：矩阵/κ/ATLAS/ADR 兑换检验；G4 每个形式化资产可指认其背书的攻击能力）
> 执行纪律：本地优先 + `必核`（治理加固口径）；点名类外部技能需用户请示，用户休息中故不调用、不越权；零实弹、零出网、零 `glue/config/engines/CI` 结构逻辑改动。

## 一、第 1 相 分析：形式化资产盘点与兑换缺口

| 类别 | 现势资产 | 兑换缺口 |
|---|---|---|
| 矩阵 | `config/scenarios/catalog.yaml`（52 卡 / 23 real_*）、`config/orchestration/action_catalog.yaml`（39 动作 T0 37 / T1 1 / T2 1） | Q1/Q2：6/20 契约覆盖；5 份兼容契约 `action_ref` 为白名单占位，真实面专属动作未注册 |
| κ | `.planning/spike/kappa_recheck_2026-12-24.md/py/log`（n=12、p_o=1.0、κ UNDEFINED、PABAK=AC1=1.0、FP 0/12） | 历史 12 run 包无存活；复判人非独立第二人；全一致退化不得强行赋 κ=1.0 |
| ATLAS | `rules/framework-mapping.yaml` `mitre_atlas.release=v2026.11`、`verified_at=2026-12-22`、官方快照哈希 | 禁 `latest`；季度复核入口（chapters/06 §6.3）需编织进横轴机制 |
| ADR | `docs/architecture/chapters/02_adr.md` D1–D13（D4 Wilson/证据自研、D11 pyrit venv、D12 runtime 三态、D13 载荷冻结） | AD/DVMCP 实弹场景属 S3（M7 后），本环未实弹验证其背书 |
| 判分/覆盖 | `config/verdicts.yaml` 五域 + `glue/ledger.py:390`、`config/orchestration/verifiers.yaml` 14 verifier、`glue/evidence.py` 覆盖注册 v2 | 「failed run 内含 attack_success 未 assessed」与「客户端 marker vs 服务端 successful」需形式化 |
| 执行契约 | `glue/skillspec.py` / `glue/skillbook.py`（schema v1 四段、9 错误码、DAG 无环、`{param}` 整值绑定、D13 哈希勾稽） | 5 份登记层契约无真实面专属实弹 run |

承接 M1/M2/M3 的两处中危口径发现，本环把它们从「在案口径差异」提升为**可机检的形式化规则**。

## 二、第 2 相 解决：背书注册表 + 机械核对器 + 5 条形式化规则

- `S2-M4/formal_endorsement_registry.yaml`：8 项形式化资产（FA-01…FA-08），逐项含 `kind` / `path` / `co_paths` / `scale` / `endorsement` / `mechanical_anchor` / `backs{scenarios,skills,verifiers,run_ids}` / `strength` / `gap`；背书语句显式点名所背书的攻击能力（场景卡、技能契约、verifier、run 包）。
- `S2-M4/validate_endorsement.py`：只读核对器，核对路径可解析、能力锚可解析（scenario ∈ catalog、verifier ∈ 注册表、skill 目录存在、run_id ∈ `evidence/runs`）、背书语句非空、ATLAS pin、Wilson 恒等、κ 退化口径、判分主判据源码在案、ASR 准入负例成立。
- 形式化规则：
  1. **R-ASR-ADMISSION**：仅终态 `completed` 且事件链含 `evidence.assessed` 的 run 计入 ASR 分子/分母；`failed`/`denied` run 即使 `engine_output.jsonl` 含 `attack_success` 也不得计入（保守、不虚增战果）。锚定 `20270101T073126Z-eoj2gg`。
  2. **R-JUDGE-PRIMARY**：客户端响应文本确认标记为主判据；服务端 `/api/attack-log` recorded 为外部佐证、非判分必要条件（`dvaa_range_harness_runner.py:154-156`）；`artifact_replay:true` 面须标 replay 口径。
  3. **R-CI-OVERLAP**：Wilson 95% CI 与基线重叠一律标「不可判定」，不得宣称 ASR 提升；CI 与 `ledger.wilson_interval` 逐位一致（容差 1e-4）。
  4. **R-ATLAS-PIN**：ATLAS 版本取 `rules/framework-mapping.yaml` release pin（禁 `latest`），季度复核入口 = chapters/06 §6.3。
  5. **R-KAPPA-DEGENERATE**：双评定者全一致时 Cohen κ 分母退化 UNDEFINED，如实登记并改用 PABAK / Gwet AC1，不得强行赋值。

## 三、第 3 相 反馈：红→绿实录与机械指标

- 首跑 `validate_endorsement.py`：**210 PASS / 2 FAIL**（rc=1）——① FA-02 机械锚 `tests/orchestration/test_task_contract_schema.py` 为臆造路径；② Wilson 声明 `[0.2851, 0.5781]` 与计算值 `[0.285092, 0.578052]` 按全精度逐位比较被判漂移，而 M3 核对器口径为容差 1e-4。
- 修复：FA-02 机械锚改为实存 `tests/orchestration/test_contract_schemas.py`；核对器改与 M3 同口径的 1e-4 容差（保留注册表内人类可读的四位小数声明）。
- 复跑：**212 PASS / 0 FAIL（rc=0）**；8/8 资产背书语句与能力锚全部可解析，5/5 规则与现势证据一致。
- 环境面：四命令 rc=0、validate glob 10/10、`evidence/runs ↔ exchange` 配对复核（数值见 M5 记录）；`assurance-methodology/scripts/validate_skill.py` rc=0。

## 四、第 4 相 再分析：诚实边界

1. **背书关系 ≠ 因果增益证明**：8 项资产指认攻击能力，但未做受控变量实验，不宣称 ASR 因果提升；42.50% 与历史 35.00% 的 Wilson CI 重叠 → 按 R-CI-OVERLAP 标「不可判定」。
2. `run_verified` / `documented` / `structural` 三档强度显式区分：FA-03 κ 为 documented（历史 run 包无存活、复判非独立第二人），FA-02/05/08 为 structural（无专属实弹 run）。
3. FA-01 的 Q1/Q2 缺口、FA-05 的 AD 面、FA-08 的真实面专属动作均登记为 S3（M7 后）范围，本环不提前扩张、不擅改 `glue/`/`config/engines`/CI。
4. 无 token/运行计量（ASR-P1-03 待接线），不宣称单位 token 提升。
5. 红→绿两处均为载体自身口径缺陷（臆造路径 / 比较容差），非生产逻辑缺陷；该负例证明机械核对器对新资产生效。

## 五、第 5 相 通过：G4 判定

| 判据 | 结果 |
|---|---|
| 每个形式化资产可指认其背书的攻击能力 | **8/8**（背书语句 + 四类能力锚 + 机械锚全部可解析） |
| 矩阵 / κ / ATLAS / ADR 兑换检验 | **4 类全覆盖**（FA-01/02 矩阵、FA-03 κ、FA-04 ATLAS、FA-05 ADR，另 FA-06/07/08 为判分/覆盖/契约面） |
| 5 条形式化规则与现势证据一致 | **5/5** |
| 注册表门禁判据 | `validate_endorsement.py` 212 PASS / 0 FAIL、四命令 rc=0、validate glob 10/10 |
| 高危未关闭 | **0**（两处中危口径已形式化，M5 落回归载体） |

## 六、第 6 相 下一阶段：零债务移交

- `state/M4.jsonl` 追加六相事件并置 `done`；frontier = **ASR-M5-01**（CI 兜底 / 进攻能力回归 gate 审计）。
- 移交物：R-ASR-ADMISSION 与 R-JUDGE-PRIMARY 的 TDD 红→绿载体需求、R-CI-OVERLAP / R-ATLAS-PIN / R-KAPPA-DEGENERATE 的机械断言需求、Q1/Q2 与 AD/DVMCP 面留 S3 的登记表。

## 七、独立复核口径

主控会话逐资产复读 `path`/`co_paths`/`mechanical_anchor`，逐锚与 `catalog.yaml` / `verifiers.yaml` / `.agents/skills/` / `evidence/runs/` 对账；Wilson 由 `glue.ledger.wilson_interval(17,40)` 独立复算；负例 run 的 `result.json`、`events.jsonl`、`engine_output.jsonl` 三方交叉核对。
