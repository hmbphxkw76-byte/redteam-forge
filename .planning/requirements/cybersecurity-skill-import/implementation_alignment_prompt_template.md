# 实施对齐与验证提示词模板（cybersecurity-skill-import · 配套方案 v1.0）

> 版本：v1.0｜日期：2027-01-02｜格式基准：归档 `offender-skill-import/requirements/implementation_alignment_prompt_template.md`（结构逐节对齐）；方法论 R1 复用归档方案章节号，零语义复述。

## 一、使用说明（何时用哪块）

- P1 阶段启动：新会话开跑本需求时用「P1 启动」块。
- P2 阶段实施：每工单实施前用「P2 实施」块（规格驱动，TDD 红→绿）。
- P3 阶段验收：每波次收口前用「P3 验收」块（反向对齐 + 门-P3 判据）。
- P4 方案偏差 / P5 全覆盖终验：同先例形态，触发即用。

## 二、提示词块（整块拷贝使用）

### P1 阶段启动（正向对齐）

```text
按 .planning/requirements/cybersecurity-skill-import/ 总控 §〇 续跑入口开工；
先读 .planning/execution_status.md 现势与四件套 → 复跑四命令 + validate glob 确认基线 →
按工单队列领当前工单（方法论 R1 = 归档 offender-skill-import 方案 §三/§五/§六/§七/§十，只引章节号）。
```

### P2 阶段实施（规格驱动）

```text
实施 IMP-<工单号>：
1. 落位：动作类型 = 增强（既有 references/playbook.md 知识文本）；provenance 头注必填
   （源仓库/技能路径/Apache-2.0/吸收日期/去防御审查记录）；skill.yaml 四段 schema v1 为唯一执行语义（涉契约时）。
2. 准入：admission 条目按归档 §三 三层判据出具；零裸命令、零正文复制、零 latest。
3. 验证：TDD 红→绿（核对器落 .planning/stages/cybersecurity-skill-import/，禁入 CI 通道）；
   索引一律 scripts/generate_index.py --write 回填；触 docs/** 走 arch-ssot-governance 三命令 + R-03 清单。
4. 纪律：实弹一律经 glue/run.py（签名 scope fail-closed），实弹波次须单独授权；共享文件改动前登记占用；
   全量套件单发禁并行；完成声明三件套 = 判据逐条勾稽 + 未测/风险清单 + 独立复核。
5. 会话收尾：调用 handoff（任务/状态/关键路径/未决项/下一步）→ 摘要写回 .planning/execution_status.md 本需求段
   （总控 §五 单写者）；execution_log.jsonl append-only 追加事件；P0 并发守卫 claim 语义按 scripts/session_preflight.py 处置。
```

### P3 阶段验收（反向对齐 · 单波次）

```text
按门-P3 判据勾稽：覆盖率 + admission 条目可复核 + host_asset 非空 + integration_cost <= 2 +
四命令 4/4 + validate glob 10/10 + 全量单发 EXIT 0 + CI 四 job 绿 + 零架构破坏；
出口门 Gate-* 量化判据逐条勾稽 → 波次收口 PR → 账本决策行 → 下一波放量。
```

### P4 方案偏差处理 / P5 全覆盖终验

同归档先例形态（总控 §四 / 方案 §十 Gate-FINAL + `terminal_state_check` 五组判据 + 覆盖矩阵逐行回填 done）。

## 三、《方案-实施覆盖矩阵》（P5 由执行体逐行回填 done，本表为骨架）

| 波次 | 工单 | 126 项覆盖 | done |
|---|---|---|---|
| S0 | IMP-S0-01/02 | 四件套 + slug + stages | done（决策 224 · 门-P1 4/4 PASS） |
| W0 | IMP-W0-01/02/03 | 复用确认 + phasing 126 行 + 黄金样本 1 | done（决策 225 · Gate-PILOT 13 项 · 黄金样本 testing-api-authentication-weaknesses） |
| W1 | IMP-W1-01 | P① 余量 6 | done（决策 227 · Gate-IMPORT-P1 · 6/6 落位） |
| W2 | IMP-W2-01 | P② 22 | done（决策 229 · Gate-IMPORT-P2 11/11 · 22/22 落位） |
| W3 | IMP-W3-01/02/03 | 侦察 10 + Web 53 | done（决策 230 · Gate-IMPORT-CHAIN 11/11 · 63/63 落位） |
| W4 | IMP-W4-01/02 | 云 12 + C2 5 + 钓鱼 8 + 逆向 8 + 随行 1 | done（决策 231 · Gate-IMPORT-CHAIN2 11/11 · 34/34 落位） |
| W5 | IMP-W5-01 | 收口 + 归档 | done（Gate-FINAL · 126/126 覆盖 · 归档七步护栏） |

## 四、技能映射表（契约 §三，只引不复述）

编排按 `.planning/governance/skill-combination-contract.md` P0–P6；落位检查单 = `skill-onboarding` v1.1；流程 = `dev-workflow`；验收门形态 = 归档 `gate_*.md` 先例。

## 五、配套关系

方案 + 模板 + 总控 + 工单队列同目录自包含；续跑入口 = 总控 §〇；进度真源 = `execution_status.md`。

## 记录

- 2027-01-02 v1.0：立项实例化（requirement-bootstrap 3.1）；零架构语义面改动。
