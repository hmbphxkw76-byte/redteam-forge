# SSOT 反向登记缺口分析（ops-improvement-loop P0/P1 留痕 · 2026-12-30）

## P0 现势核查（只读）
- main = fc9aade（决策 195 · SSOT v8.3 ROE 契约登记已闭环）；工作树干净；frontier = 空。
- 触发事件：roe-implementation 11 工单全闭环（决策 190–194）后，docs/architecture/ 全域 ROE = 0 命中；靠用户发起对齐终验才发现登记缺口，走决策 195 升版补齐。

## P1 缺口分析：三类实例成类（/correct 判据：同类错误 ≥2 次即成类）

| # | 实例 | 表现 | 发现方式 |
|---|---|---|---|
| 1 | skill-driven-engagement-platform（v7.7 · 决策 160） | 6 个新 glue 模块设计确认时 SSOT 仅"设计级登记、代码零落盘"，实施登记滞后至阶段注记 | 阶段 A 注记补登 |
| 2 | roe-implementation（决策 190–194） | glue/roe.py + scope roe 段 + G0–G5 全链实施完毕，SSOT 零登记 | 用户发起对齐终验（决策 195） |

- **根因（方向性盲区）**：
  1. linkage-map 只有正向联动（SSOT 变更 → 反查需求文档），无反向链（需求实施引入架构语义 → 登记 SSOT）；
  2. dev-workflow 步骤 7 收尾判据核对 handoff/账本/归档，无"架构语义面是否新增"核对项；
  3. 机械守卫管版本一致性（CI static-checks / check_wake_words / lint 版本三处一致），不管 glue 文件集 ↔ ch03 §3.3 注册行集的登记对账。

## 缺口清单与载体建议（P2 拍板已获用户确认 2026-12-30 15:50「确认，按四层方案走完整闭环」）

| 层 | 缺口动作 | 载体 | 判据 |
|---|---|---|---|
| 1 架构 | dev-workflow 步骤 7 + 门-P3 判据增"SSOT 登记核对"必答项（新增 glue 模块/schema 段/门语义/顶层目录 → §0.4 事务并入收口 PR） | dev-workflow SKILL.md | 步骤 7 判据行 + 门-P3 判据 |
| 2 lint | glue/*.py ↔ ch03 §3.3 注册行双向核对，漂移 FAIL 且报错指明登记章节 | scripts/lint_arch_refs.py 新检查 + tests/governance/test_arch_refs_lint.py | TDD 红→绿 |
| 3 证明 | 新检查在 v8.3 前历史树复跑必 FAIL（glue/roe.py 在、ch03 无行） | 本留痕文件记录复跑输出 | L2 旧错必失败（决策 177） |
| 4 文档 | linkage-map 增反向联动节；requirement-bootstrap 总控模板增"架构语义面预判"立项项 | linkage-map.md + requirement-bootstrap SKILL.md + 模板 | validate_skill 全绿 |

## 时效性
- 全部缺口非阻塞在飞链路（frontier = 空）；第 2 层机械检查为最高优先（独立于流程纪律生效）。
