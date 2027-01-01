# S3 · ASR-I-01 启动记录（M7 收口后全量整合首个增量）

> 日期：2027-01-01｜前置：M7 / G7 编织收口通过（硬闸门已开）｜状态：**首个增量落盘并通过机械核对；ASR-I-01 未整体结项**
> 执行序不变：A-P1 先行 → M0–M7 → **M7 后全量整合（S3）** → P2–P7 常态化；用户授权后续全线自动决策与择优执行，减少人工干预。
> 纪律：L2 轻量通道、本地优先、外部仅增强；零 L0/L1 架构语义改动；零实弹；零 `glue/config/engines/CI` 结构逻辑改动。

## 一、闸门核验

| 项 | 状态 |
|---|---|
| M0–M7 八环 `state/*.jsonl` 末行 `phase=done` | 8/8 |
| G7 每链单源文档 + 机械校验 + 季度复核入口 | 7/7（`S2-M7/validate_weave.py`） |
| 季度复核入口落盘 | `S2-M7/quarterly_review_entry.md`（§6.3 上游规格 + 七链清单 + 机械口径 + S3 闸门语义） |
| 纵轴产出 → 横轴机制 | 8 环 100% 映射 P1–P7 |

## 二、首个增量：15 战术处置矩阵落地

- `S3/tactic_disposition_matrix.yaml`：用户给定 15 战术（Tactic / ID / Skills 计数）**逐字保真**，合计 3318 条战术-技能关联；逐行给出 AI red team 相关性、本地资产映射、外部语料代表技能、处置（吸收/改造/延后/拒绝）、理由与 Apache-2.0 provenance。
- `S3/validate_tactics.py`：84 PASS / 0 FAIL（15/15 逐字对齐、合计 3318、处置分布 4/7/2/2、6 个高相关战术 100% 有本地映射、吸收/改造条目零防御性外部技能、provenance 100%）。
- **口径差异如实登记**：本地 `ATTACK_COVERAGE.md` 记 817 skills / 291 技术 / 14 战术（TA0005=Defense Evasion、无 TA0112），`index.json`=818，`coverage-summary.md`=805；按冲突优先级以用户 15 战术表为准，差异不静默抹平。
- **算术更正**：先前方案摘要写「吸收 5 / 改造 7 / 延后 2 / 拒绝 2」，逐行实算为 **4/7/2/2 = 15**；已登记 M6 复盘 L-14 并由核对器锁定。

## 三、自动接续：W1 已落盘（首个后续任务完成）

- 4 份 `references/playbook.md`：`prompt-injection`（TA0002/TA0006/TA0010）、`vulnerability-discovery`（TA0043/TA0001）、`rag-exploitation`（TA0007）、`mcp-attack`（TA0008 改造面）。每份含 6 相战术决策知识、Apache-2.0 provenance + 吸收日期 + 去防御审查记录、唯一入口与 fail-closed 纪律、本地作战卡/验证器/环境事实锚。
- `S3/validate_playbooks.py`：**32 PASS / 0 FAIL** —— 6/6 高相关战术有落点、4/4 provenance 与入口纪律在案、零裸命令/工具调用、零防御字段残留、6 个外部源技能路径可解析。
- 四命令 rc=0、validate glob 10/10；`execution_status.md` 追加决策 202（append-only 单写者）。

## 四、ASR-I-01 剩余工作包（按依赖顺序，自动接续）

| # | 工作包 | 依赖 | 量化验收 |
|---|---|---|---|
| W1 | 6 个高相关战术的外部进攻工作流吸收进 `references/playbook.md` | 矩阵吸收/改造条目 | **已完成**（32 PASS/0 FAIL） |
| W2 | 按 `skill-onboarding` 注册真实面专用动作并做 TDD 红→绿（Q2） | W1 + `config/actions/action_registry.yaml` | **已完成**（`gate_W2_dedicated_actions.md`；7/7 红→绿、四命令 + validate glob 全绿） |
| W3 | 其余 14 个技能按三态分级补契约/知识登记（Q1，现势 6/20） | W2 | **已完成**（`gate_W3_tristate.md`；20/20 三态有据、契约 6/20→11/20、核对器 78 PASS/0 FAIL） |
| W4 | 十段接缝端到端跑通（ASR-I-02） | W3 | 断点 = 0；`EXIT_DENIED=2` / `EXIT_BUDGET=3` 双态复现；报告导出通过 |
| W5 | ASR-P1-03 首轮 token/运行计量基线 | 实弹波次（用户已预授权授权靶标范围） | `tokens/run`、`wall_clock`、`pass@1`、成功调用/千 token 首轮采集 |

## 五、诚实边界

- 本增量**未复制外部语料正文、未整库导入 818 技能、未导入 3318 条关联**；`external_examples` 仅为已核实代表技能名，供 W1 逐条取证。
- 5 份 `skill.yaml` 仍属登记层兼容契约；W2 已切换真实面专用动作（声明式登记 + 机械核对），但零实弹，故仍不得宣称真实面 ASR 实测值。
- AD / DVMCP 实弹场景、`.venvs/report_export` 重建仍属后续范围；未提交/推送，工作树改动待收口 PR。

## 六、下一步 frontier

**需求收口**（PR → CI 四 job → P5 终验宣布〔人工停机点〕→ 归档七步护栏）；W1/W2/W3（ASR-I-01 全量整合）、ASR-I-02 十接缝、S4 常态化机制均已落盘，季度复核入口已就位，底层执行框架冻结。

## 七、W2/W3 收口补记（2027-01-01 16:3x–16:4x）

- W2 按 `skill-onboarding` 完成：S-EX-3 分级（已知面新动作 = 1 配置入口 + 1 映射条目在册核对）、命名预检、10 行声明式登记、TDD 红→绿、四命令与 validate glob 全绿。详见 `gate_W2_dedicated_actions.md`。
- W3 同流程完成 Q1：5 份「有路由无契约」技能升级为执行契约（6/20→11/20）、6 行专用动作、20/20 三态登记录 + 机械核对器。详见 `gate_W3_tristate.md`。
- ASR-I-02：十段接缝逐段有机械锚（断点 = 0）、`EXIT_DENIED=2` / `EXIT_BUDGET=3` 双态零 spawn 复现、报告导出通过、`tests/evidence/test_ten_seam_end_to_end.py` 10/10。详见 `gate_ASR-I-02_ten_seams.md`。
- S4/ASR-N-01：P2–P7 常态化机制与 P6 落位路由恒量、五级晋升、晨报 revert 路径表、覆盖矩阵回填在册。详见 `S4/gate_ASR-N-01_maintenance.md` 与 `S4/maintenance_runbook.md`。
