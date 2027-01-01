# 工单队列（offender-skill-import · 配套方案 v1.0）

> 版本：v1.0｜日期：2027-01-01｜格式基准：`asr-first-skill-template/requirements/item_list_and_tickets.md`；三要素 = 方案章节号｜生产组件｜done_when。进度真源 = `.planning/execution_status.md`，本表为立项队列快照。

## 一、工单表

| ID | 方案章节 | 内容 | 生产组件 | done_when | 出口门 |
|---|---|---|---|---|---|
| IMP-S0-01 | §八/§九 | 三配套 + 工单队列实例化（`requirement-bootstrap` + `dev-workflow` P1） | `.planning/requirements/offender-skill-import/` 四件套 | 三配套齐、目录自包含、总控含 `v8.5`、覆盖矩阵骨架在位 | 门-P1 |
| IMP-S0-02 | §八 | slug 置位 + `.planning/stages/offender-skill-import/` 门禁落点 | `execution_status.md` 头部 / `stages/` | slug 行在位、CI 三判据本地预检全绿、顶层目录清单零漂移 | 门-P1 |
| IMP-W0-01 | §五 | **复用优先判定**：出具复用优先判定表（能力 → 既有承载 → 是否需新建）；默认 R1 复用 11 份契约/4 份 playbook/专用动作/三态登记/核对器口径；仅举证缺口时做 R2 = `skill-onboarding` L2 增节（同步其 validate + 记录节 + 联动清单）；R3 新建技能目录须拍板 | `stages/offender-skill-import/` 判定表 + 可选 `skill-onboarding` 增节 | 判定表逐行有既有承载、R3 未启用、validate glob 10/10、F-09b/F-09c 断言绿、§五 5.2 零破坏判据全成立 | 门-P3 |
| IMP-W0-02 | §三/§四/§二 | 三层准入判据（正向/字段级/技能级/正文级负向清单）+ `tactic_import_phasing.yaml`（15 行逐字、3318、E-1..E-11、15/15 行非空分期值、每行 `host_asset`）+ `validate_phasing.py` + 《联动更新清单》 | `stages/offender-skill-import/` 过程产物 | 15/15 对齐、合计 3318、6 高相关战术全在 W1/W2、**15/15 行有非空分期值（拒绝/延后零残留）**、演进十一条在册、817/818/805 登记层标注在位、每行既有承载物非空 | 门-P3 |
| IMP-W0-03 | §六 / §五·补.3/.4 | 黄金样本 `orchestrating-llm-attacks-with-pyrit` 12 步端到端落位 + `admission_report.yaml` + 字段剥离负例验证（`atlas_techniques`/`nist_ai_rmf` 零残留）+ glue 编译/派发契约 + 证据→报告→截图→复现链路形态核对 | 复用既有契约/playbook 的增强或优化（非平行新建）+ 门禁记录 | **Gate-PILOT 十三项全绿**：原九项 + ⑩ `load_skill_spec`/`compile_plan`/`verify_plan_hash` 全过且 `proof_requirements`/`evidence_requirements`/`on` 枚举合规、⑪ 终态挂确定性 verifier 且截图/Proof Card/`screenshot_index`/复现步骤承载齐、⑫ `host_asset` 非空且 `integration_cost <= 2`；⑬ 链完整性（§五·补.6）：至少一条 `compile_static_path` 可编译的端到端链覆盖 AI 面前段→传统 offender 后段→敏感数据终态 verifier，节点 `done_when`/`verifier_id` 齐、回退阶梯有界、跨面链挂 `sp_cross_surface_campaign` | **Gate-PILOT** |
| IMP-W1-01 | §四/§七/§五·补 | AI red team offender 优先：6 高相关战术 TA0043/TA0001/TA0002/TA0006/TA0007/TA0010；按「增强 → 优化 → 补充」三类动作落到既有 11 份契约与 4 份 playbook | 增强/优化后的既有资产 + 映射条目 + 索引回填 + `admission_report.yaml` 动作类型 | 6 战术 100% 本地映射且各完成至少一类动作；P① AI web 应用直取凭据类优先放行；`integration_cost <= 2` 且 `host_asset` 非空；终态挂 `secret_extract`/`canary_match` 且 `proof_requirements` 含 `command` 或 `transcript`；AI 密切相关条目占 W1/W2 全部落位量；三层负向清单零违规；映射禁 latest；provenance 100% | Gate-IMPORT-AI |
| IMP-W2-01 | §四/§七 | AI 面余量：TA0003/TA0004/TA0008（Agent 权限 / MCP tool poisoning 进攻侧） | 同上 | 同上 + 跨面项已入《待拍板队列》或变更控制完成 | Gate-IMPORT-AI2 |
| IMP-W3-01 | §三 3.3 取证例外 / §七 / §五·补.4 | 证据链增强通道：取证复现类条件吸收 + TA0005/TA0009 逐条筛选 + 截图索引/复现步骤/报告导出承载核对 | 取证复现登记 + `references/playbook.md` 知识文本 + `command`/`transcript` 证明项 | 100% 落证据链通道且零检测/猎捕/响应主目的；复现命令/方法可落报告「可复制复现步骤」；`report_gate` 双证与 `evidence_refs` 非空形态齐；`glue/evidence.py`/`glue/proof.py`/`glue/operator.py`/`glue/report_export.py` 语义零改动；V1 边集零新增 | Gate-FORENSIC |
| IMP-W4-01 | §二 E-1/E-2/E-7/E-8 / §五·补.1/.2 / §七 | 传统面 + P② 凭据链分期（AD/C2/phishing/pentest；TA0042/TA0011/TA0004-AD/TA0112 由登记层改判为可导入）；15 战术全向（E-7），TA0040 仅登记层/授权靶场受控条件吸收 | 传统面登记/改造 + 凭据链判据 + 演进八条登记 | 100% 映射既有 `network_infra` 面与已注册动作；C2/基建零绕过 `run.py`；P② 凭据链候选 100% 有确定性判据或显式「暂不可判定」登记；15/15 战术行非空分期；TA0040 零破坏性实弹；`integration_cost >= 3` 者留登记层 | Gate-TRAD |
| IMP-W5-01 | §九/§十/§十一 / §五·补.5 | 全链终验 + 维护驱动路由（季度复核 / P6 晋升 / 单写者账本 / 常量路由）+ 归档七步护栏 | 门禁记录 + 晨报（含 revert 路径） + 归档件 | Gate-FINAL（含 §五·补.3 全量契约、§五·补.4 证据闭环形态、§五·补.6 每波次链完整性门与 ASR 择优执行序、§五·补.7 模板型技能 Phase A/B 双重用途与执行引擎指针）、`terminal_state_check` 五组判据、维护驱动在册、ASR 增益仅由授权实弹波次 Wilson 复测（禁伪造数值）、覆盖矩阵全 done、未测/风险清单在案、归档后三命令零断链 | Gate-FINAL |

## 二、依赖与纪律

- 严格串行：S0 → W0 → W1 → W2 → W3 → W4 → W5；Gate-PILOT 未过禁放量（硬闸门）。
- 波次内共享文件（AGENTS.md 生成区 / `rules/framework-mapping.yaml` / `glue/intent_to_cli.yaml` / `config/engines.yaml`）改动前登记占用；单写者落账。
- 每工单 TDD 红→绿 → 门-T → 收口 PR → 门-P3；分支 `auto/<日期>-<工单号>` 自最新 main 单链拉出。
- 新核对器只落 `.planning/stages/offender-skill-import/` 作过程产物，不进 D-3 单一验证通道（不变量 3）。
- 本案主体 L2 轻量通道；命中 L0/L1 清单即停并回 P2 拍板（总控 §三）。

## 记录

- 2027-01-01 v1.0：按 `requirement-bootstrap` 3.1 + `dev-workflow` P1 落位；队列为立项快照，状态以 `execution_status.md` 为准。

- 2027-01-01 口径修订 r2（21:00）：IMP-W0-02 增 E-5..E-8 / 15/15 行非空分期值 / 每行既有承载物；IMP-W1-01 增 P① 凭据优先与整合代价门；IMP-W4-01 由「TA0040 维持拒绝」改判为 15 战术全向 + 凭据链分期（授权红线不放宽）。四件套同批登记，零架构语义面改动、零实弹。
- 2027-01-01 口径修订 r3（21:13）：IMP-W0-02 演进八条→十一条；IMP-W0-03 Gate-PILOT 九项→十二项（增 glue 编译/派发契约、证据→报告→截图→复现链路、整合代价）；IMP-W1-01 增终态确定性 verifier 与 `command`/`transcript` 证明项；IMP-W3-01 增截图索引/复现步骤/`report_gate`/`evidence_refs` 承载；IMP-W5-01 增维护驱动与 ASR 复测口径。四件套同批登记，零架构语义面改动、零实弹。
- 2027-01-01 口径修订 r4（21:38 · P4 审查补缺）：IMP-W0-02 演进十一条→十三条；IMP-W0-03 Gate-PILOT 十二项→十三项（增链完整性门）；IMP-W5-01 增链完整性/ASR 择优执行序/模板双重用途判据。新增 §五·补.6/.7 对应覆盖矩阵行。四件套同批登记，零架构语义面改动、零实弹。
