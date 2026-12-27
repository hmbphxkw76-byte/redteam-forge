# redteam-forge 最终完整优化解决方案（final_optimization_solution · 2026-12-27）

> 地位：本轮 docs-slim 优化的事后留档（执行已落地，本文件固化结论与后续编排入口）。执行载体 = docs-slim v8.0 原子 PR；后续全部迭代的固定编排入口 = `.planning/governance/skill-combination-contract.md`。

## 一、目标与达成判定

| 目标 | 达成态 |
|---|---|
| docs/ 收窄为稳定架构文件，过程态全部迁出 | ✅ §11.2/§11.3/§11.4/§12.1/§12.2/§0.1 取代表/INDEX §二§三§四§五 → `.planning/governance/`（changelog + historical_ledgers），docs/ 各节保留单行指针（标题锚点全保留，冻结清单引用零破坏） |
| 治理规则同步改写（防技能验旧锚） | ✅ ch00 §0.4 重写（分层门 + ASR 四判据）；SKILL §3.2 载体改指 changelog；unified-format §二B 载体行改写 |
| 高 ASR 优先 + 治理分层入位最重要位置 | ✅ 四载体同源：ch00 §0.4（规范位）/ INDEX §四（入口指针位）/ AGENTS.md Decision Autonomy（跨 IDE 面）/ unified-format §七 + skill-combination-contract 文首第一原则节；validate A-01..A-05 断言守护 |
| 最佳技能组合契约落盘 | ✅ `.planning/governance/skill-combination-contract.md`（P0–P6 阶段×技能×机械判据×产物；L0 七项不可权衡） |
| 缺口清零 | ✅ AGENTS.md wake-words 导航指针（checker 新增断言）；`.planning/README.md` 计数 7→8 + 顶部契约指针；wake-words 载体 skill_version 同步 2.0 |
| 版本升版 v7.7→v8.0 | ✅ 三处一致（INDEX = AGENTS 头部 = dist 头部）；changelog 首行 v8.0 含 ASR 影响字段 |

## 二、变更清单（文件级）

- `docs/architecture/`：ch00（frontmatter 收敛 + §0.1 取代表指针化 + §0.4 重写）、ch11（三节指针化）、ch12（§12.1/§12.2 指针化 + 页脚删除）、13 章 frontmatter `{section}`、8 章增补标记行剥 status、INDEX v8.0 重写、dist 重组装。
- `.planning/governance/`（新建 3 载体）：architecture_changelog.md（v5.0–v8.0 全谱系 + ASR 字段）、historical_ledgers.md（五表冻结快照）、skill-combination-contract.md（编排契约）。
- `.planning/skills/arch-ssot-governance/`：SKILL v2.0（分层路由 + 载体指针）、unified-format v2.0（§七分层门 + 现行态声明）、validate_skill.py 23 断言（+S-09/S-10/A-01..A-05）。
- `scripts/`：lint_arch_refs.py（检查 3 重写 + 检查 7 D-2 探测器）、check_wake_words.py（+AGENTS 导航指针断言）。
- 测试联动：tests/governance/test_arch_refs_lint.py（fixture v8.0 schema + 检查 7 四用例 + frontmatter 越界用例）、tests/orchestration/test_budget_contract_adaptation.py（SSOT 断言 v8.0）。
- 其余：AGENTS.md（v8.0 头部 + wake-words 入口节 + 契约指针）、.planning/README.md（v8.0 + 计数 8 + 契约指针）、dev-workflow validate（governance 白名单 + S-05 锚 v8.0）、需求级活引用同步（总控/模板 v8.0）。

## 三、验证矩阵（全绿实测）

- 四命令：lint_arch_refs OK（8 检查）/ generate_arch_docs --check v8.0 / generate_index --check / check_wake_words（6 词 + 导航指针断言）。
- 技能 validate：arch-ssot-governance 23/23、dev-workflow 28/28、framework-review 11/11、其余 5 技能 OK。
- 治理测试：tests/governance/test_arch_*.py 19/19 OK。
- 全量套件：S5 单发复跑（见 PR 描述）。

## 四、后续编排（固定入口）

1. 后续全部工单按 skill-combination-contract §四执行序链路：反思三问 → 定层（L0–L3）→ P3 实施 → P4 验证 → P5 收口 → P6 沉淀。
2. 下一批 = 9 单（D-02→E-05，队列 `2026-12-27CDE_queue.md` 8/17 done），从 v8.0 基线起跑，预确认记录沿用。
3. 条件触发候选：docs/agents/ 多 prompt 家族（≥10 文件）时做生成式索引 + `--check`（本轮裁决：不加手写索引）。
