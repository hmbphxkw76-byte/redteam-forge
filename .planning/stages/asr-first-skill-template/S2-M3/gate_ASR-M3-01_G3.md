# 门禁记录 · ASR-M3-01（决策留痕 · G3）

> 日期：2027-01-01｜状态：**G3 达成（效果论证字段 24/24 = 100%），M3 环 `done`，零债务移交 M4**
> 门禁定义（`assurance-methodology` M3 行）：焦点「决策 58–143 锚定 ASR 审计」；解决执行体 `必核`（补 ADR/效果论证）；**G3 = ASR 关键决策 100% 带效果论证字段**。
> 用户裁定：15:29「M2 实弹门裁定完了，开 M3 环，按 P0 先补 5 项主范围决策的效果论证，机械核对后逐档推进至 G3 100%」；15:30 追加「M2 G2 实弹破窗升级项，确认，授权你执行」（先执行，见 `S2-M2/gate_ASR-M2-01_G2.md` §九）。

## 一、六相环轨迹
| 相 | 结果 |
|---|---|
| 1 分析 | 资料准备包 `m3_readiness_package.md` 为输入；G3 基线结构化效果论证字段 0/19（主范围 0/5）；24 项对象按 P0(5)/P1(6)/P2(13) 分档 |
| 2 解决 | `必核` 口径：新增 `S2-M3/asr_effect_registry.yaml` 与 `validate_registry.py`；`execution_status.md` 追加决策 201 行（单写者追加式，历史行零改写）；零 SSOT/ADR 改写 |
| 3 反馈 | P0 阶段 `validate_registry.py` 5/5 PASS → P1/P2 补齐后 24/24 PASS；四命令 + validate glob + 定向负例载体 + 证据配对复验 |
| 4 再分析 | 同组合复评最新状态：字段完整率 100%、Wilson 恒等、引用与 run_id 可解析；strength 分布显式呈报，无新增未关闭高危 |
| 5 通过 | G3 三重判据：①主范围 5/5 ②全量 ASR 相关 19/19 ③注册表门禁判据全过 → 合计 24/24 |
| 6 下一阶段 | `state/M3.jsonl` 置 `done`，零债务移交 M4；P3 changelog 对账与中危口径发现显式登记不阻塞 |

## 二、补登载体与机械核对器
| 载体 | 内容 |
|---|---|
| `S2-M3/asr_effect_registry.yaml` | `registry_version: 1`；24 条 `entries`；字段 schema 15 项（decision_id、priority、title、asr_claim、wilson_ci、evidence_run_ids、evidence_refs、evidence_strength、counterfactual、architecture_impact、revert_path、verified_at、source_refs、effect_argument、null_reason）；`evidence_strength_enum` 四级 |
| `S2-M3/validate_registry.py` | 只读机械核对：字段完整性、ID 唯一、枚举合法、**Wilson 与 `glue.ledger.wilson_interval` 逐位一致（容差 1e-4）**、`evidence_refs`/`source_refs` 路径存在、`run_verified` 的 `evidence_run_ids` 可解析、`null asr_claim` 须带 `null_reason`；输出 strength/priority 分布 |
| `.planning/execution_status.md` 决策 201 | 单写者追加式留痕（M2 实弹裁定更正 + M3/G3 结论 + 未测边界） |

**逐档核对结果**
- P0（主范围 决策 58–143 ASR 关键 5 项：59/78/80/86/103）：`entries=5 … PASS`，5/5 structural。
- P1（6 项显式 ASR 声明/口径：200/199/198/197/129/130）：补齐后 `run_verified=1 / documented=2 / structural=2 / untraceable=1`。
- P2（13 项结构/流程/口径：195/194/192/190/169/170/171/172/175/182/181/185/189）：全部 structural。
- **合计**：`entries=24 priorities={'P0':5,'P1':6,'P2':13} strength={'run_verified':1,'documented':2,'structural':20,'untraceable':1}` → `PASS: field completeness 100%, Wilson identity OK, refs/runs resolvable`。

## 三、G3 判定（明确区分字段覆盖与实证覆盖）
| 口径 | 覆盖 |
|---|---|
| 主范围「决策 58–143」ASR 关键决策 | **5/5 = 100%** |
| 全量 ASR 相关 `- 决策 N` 行 | **19/19 = 100%** |
| 合计补登对象 | **24/24 = 100%** |
| 其中 run 级可实证（`run_verified`） | 1/24（决策 200，锚 9 个 M1 实弹 run） |
| 叙述性证据 `documented` | 2/24（198、197） |
| 结构/口径/流程 `structural` | 20/24 |
| 历史声明不可回溯 `untraceable` | 1/24（决策 199，诚实标注转 M6） |

**反计分博弈声明**：G3 要求的是「带效果论证字段」，本环达成的是**字段覆盖 100%**；不得据此宣称 24 项决策的 ASR 结论均已 run 级实证。决策 199 的 7/20=35.00% Wilson [0.1812,0.5671] 保留点估计与恒等校验，但 `evidence_run_ids` 为空、`evidence_strength=untraceable`，不复活为已验证声明；决策 200 的 17/40=42.50% Wilson [0.2851,0.5781] 与历史 CI 重叠，**不宣称 ASR 提升**。

## 四、效果论证要点（抽样，完整内容见 registry）
- 59：§12.6 七组件总览 + §12.4 A2A 联动建立攻击面/技能映射的 SSOT 锚（L1，§0.4 事务）。
- 78：评测载体与 §10.2 口径（n≥20、path_id 分层 Wilson CI、simulation 不充当真实 ASR、六类负例 100% 拦截）是 G1/G3 统计底座。
- 86：AG-1 未通过保持静态 S0，阻止未获批的 L1 自适应链污染 ASR 判定（Gate D / R3 复评路径）。
- 103：simulation 显式标注与 R3 真实靶场/Kali 工具链登记，为本需求 M1 波次预留口径边界。
- 200：需求实例化启用 A-P1 先行 → M0–M7 顺序，9 个实弹 run 逐条可复核（执行链效果，非因果归因实验）。

## 五、M2 实弹破窗授权执行（先行处理，详见 G2 §九）
6 发全部经 `glue/run.py`（无 `--dry-run`）：5 发 spawn 前 `ACCESS_DENIED`；1 发 1s 预算案真实出网 3 交互（含 `attack_success`）后 `engine.timeout` → `failed`。6/6 留痕、高危清零；**中危口径发现「failed run 内含 attack_success 且无 evidence.assessed」转 M4/M5**；`state/M2.jsonl` 以 append-only 更正事件覆盖 15:29 时点解读。

## 六、机械指标刷新
| 指标 | 结果 |
|---|---|
| `validate_registry.py` | 24/24 PASS（字段/Wilson/引用/run_id） |
| 四命令 | `generate_index --check` / `check_wake_words` / `lint_arch_refs` / `generate_arch_docs --check` 全 rc=0 |
| validate glob | 10/10 rc=0 |
| `assurance-methodology` validate | rc=0（state 5 链） |
| `evidence/runs ↔ exchange` | 配对零孤儿 |

## 七、未测 / 未覆盖 / 风险
- P3：changelog 25 版本行的 ASR 论证字段对账仅登记规模（`p3_changelog_reconciliation.status=prepared`），**未改写变更记录唯一出处**。
- 零 SSOT/ADR 改写、零 L0/L1 架构语义变更（补登仅登记 `architecture_impact` 分类与既有 revert 路径）；中危口径发现转 M4/M5，不就地改评估逻辑（属 L1 证据规则人工门）。
- 未跑 `run_full_suite.py` 单发；未提交/推送；凭据与 `.env` 密钥未入仓、未写入门禁记录或日志。
- 风险：后续若以字段覆盖率替代实证覆盖率做决策，将构成计分博弈；本记录第三、四节的反声明须随 registry 一同引用。

## 八、独立复核
主控会话逐项复核 registry 字段与真实路径、Wilson 恒等重算、9 个 run_id 的 `result.json` 存在性、`execution_status.md` 追加式写入形态；`validate_registry.py` 与 `assurance-methodology/scripts/validate_skill.py` 双载体机械复核。

## 记录
- 2027-01-01 v1.0：用户裁定 M2 实弹门并指令开 M3 环 → P0 先行补登与机械核对 → 逐档 P1/P2 → G3 100%；M3 `done` 零债务移交 M4。
