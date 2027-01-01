# ASR-M7-01 · G7 编织收口门禁记录（七横七纵架构健壮性增强收口）

> 日期：2027-01-01｜状态：**G7 达成（7/7 链单源文档 + 机械校验 + 季度复核入口）**，M0–M7 八环全 `done`，**S3 全量整合硬闸门开启**
> 方法论唯一出处：`.planning/skills/assurance-methodology/SKILL.md` v1.2（M7 编织收口；G7 每链单源文档 + 机械校验 + 季度复核入口；执行序 P1 先行 → M0 → M1…M7 → P2–P7 常态化）
> 执行纪律：`必核` + `必清`；本地优先、外部仅增强；零 L0/L1 架构语义改动、零实弹、零 `glue/config/engines/CI` 结构逻辑改动。

## 一、第 1 相 分析：纵轴产出与横轴机制缺口

纵轴 M0–M7 已完成：判据锚定、真实链路实证、对抗破窗、决策留痕、形式化背书、CI 兜底、复盘闭环、编织收口。缺口是这些产出尚未逐项固化为横轴 P1–P7 的**单源文档 + 机械校验 + 季度复核入口**，导致常态化运转无统一复核面。

## 二、第 2 相 解决：编织注册表与季度复核入口

- `S2-M7/horizontal_weave_registry.yaml`：7 链逐项登记 `single_source_doc` / `mechanical_validator` / `quarterly_review_entry` / `redemption_criterion` / `absorbed_vertical_outputs`；另含 `vertical_to_horizontal` 8 环→7 链映射、ATLAS pin `v2026.11`、§6.3 季度复核上游规格、S3 闸门语义。
- `S2-M7/quarterly_review_entry.md`：七链季度复核清单、框架与版本复核（禁 `latest`、逐映射登记 ATLAS 版本、append-only 事件）、机械执行口径、闸门语义。
- `S2-M7/validate_weave.py`：核对七链三要件可解析、兑换判据与纵轴吸收产出非空、8 环 state 链末行 `phase=done`、映射目标均在七链内、ATLAS pin 与 §6.3 规格、季度复核入口要件。

| 链 | 单源文档 | 机械校验 |
|---|---|---|
| P1 攻击效果 | `S2-M1/gate_ASR-M1-01_G1.md` | `tests/evidence/test_asr_admission_semantics.py` |
| P2 对抗鲁棒 | `S2-M2/break_window_plan_M2.md` | `tests/entry/test_scope.py` |
| P3 证据可信 | `docs/architecture/chapters/05_evidence_verdicts.md` | `tests/evidence/test_evidence_package.py` |
| P4 决策治理 | `.planning/execution_status.md` | `S2-M3/validate_registry.py` |
| P5 度量计量 | `.planning/spike/kappa_recheck_2026-12-24.md` | `tests/evidence/test_wilson_single_source.py` |
| P6 能力扩展 | `rtf_compatible_skill_template_v1.md` | `tests/governance/test_compatible_skill_template.py` |
| P7 学习进化 | `.planning/skills/assurance-methodology/SKILL.md` | `assurance-methodology/scripts/validate_skill.py` |

## 三、第 3 相 反馈：时序性红→绿与机械指标

- 首跑 **44 PASS / 3 FAIL**：M5/M6/M7 三条 state 链尚未落盘（六相环未 done），属时序性红、非框架缺陷。
- 三链六相事件依次补登（`state/*.jsonl` append-only，末行 `phase=done`）后复跑：**47 PASS / 0 FAIL**；`assurance-methodology/scripts/validate_skill.py` rc=0（state 9 链：M0–M7 + P1）。
- 四命令 rc=0、validate glob 10/10；S2-M3/M4/M6 + S3 核对器分别 24/24、212/0、92/0、84/0 PASS。

## 四、第 4 相 再分析：诚实边界

1. 七链单源文档为**既有权威载体的指认与固化**，非新建七套治理文档；不改写 `rules/framework-mapping.yaml` 唯一出处地位。
2. 纵轴产出固化 ≠ 全量技能整合完成；Q1/Q2（契约覆盖 6/20、真实面专用动作未注册）与 AD/DVMCP 实弹面仍留 S3。
3. 架构健壮性增强的定义是「可机械复核 + 可季度复核 + 零高危挂账」，本轮未改任何 `glue/config/engines/CI` 结构逻辑，符合「架构评估不改执行层语义」边界。

## 五、第 5 相 通过：G7 判定

| 判据 | 结果 |
|---|---|
| 每链单源文档 | **7/7** 路径可解析 |
| 每链机械校验 | **7/7** 路径可解析 |
| 每链季度复核入口 | **7/7** 指向统一入口清单 |
| 纵轴产出固化为横轴机制 | **8/8** 环 `done` 且 100% 映射 7 链 |
| 注册表门禁判据 | `validate_weave.py` 47 PASS / 0 FAIL；validate glob 10/10；四命令 rc=0 |
| 高危未关闭 | **0** |

## 六、第 6 相 零债务移交：S3 硬闸门开启

- `state/M7.jsonl` 追加六相事件并置 `done`；M0–M7 八环全绿，七横七纵架构健壮性增强收口。
- **自动接续 ASR-I-01**：已落 `S3/tactic_disposition_matrix.yaml`（15 战术逐字保真、3318 关联、4/7/2/2 处置）+ `S3/validate_tactics.py`（84 PASS / 0 FAIL）+ `S3/gate_ASR-I-01_kickoff.md`（W1–W5 剩余工作包与量化验收）。
- 后续执行序：W1 高相关战术 playbook 吸收 → W2 真实面专用动作注册 → W3 余下 14 技能契约 → ASR-I-02 十接缝跑通 → S4 P2–P7 常态化维护；底层执行框架冻结，重心转 skill 维护与 ASR 爬坡。

## 七、独立复核口径

主控会话逐链复读单源文档与校验载体并核文件存在；逐环复读 `state/*.jsonl` 末行 phase；ATLAS pin 与 `chapters/06 §6.3` 规格独立核对；季度复核入口清单的机械命令逐条可复跑。
