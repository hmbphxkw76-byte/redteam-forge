# LLM-F-03 首季框架映射复核留档（2026-Q4）

> 执行：2026-12-24 · 工单 LLM-F-03 · 决策 125 · 预拍板 PZ-F-03（工具层择优）/PZ-F-05（新文件仅 .planning 层）
> 载体：`.planning/skills/framework-review/scripts/run_quarterly_review.py`（本单新增 · 复用 `glue/evidence.py::quarterly_framework_review` 生产函数 · WP-14 决策 98 · tests/test_memory_feedback_ops.py 覆盖）
> 在册记录：`spike/wp14_ops/quarterly_review.jsonl` 追加 `qfr-2026-12-24-9a0388f65695`（report_sha256 `9a0388f65695…e48`）

## 一、复核结论（总）

- **8/8 框架 current**（90 天窗口 · due_soon_days=14）：overdue = 0 · due_soon = 0 · warnings = 0。
- **上游零版本变化**：OWASP LLM 2025 / Agentic 2026 / MCP beta-2025 / ATLAS v2026.11（rt_cross_reference.atlas_release）/ NIST 1.0+GenAI Profile 全部与在册 verified_at 口径一致 → **`rules/framework-mapping.yaml` 零改动**（本单零生产代码改动的组成部分）。
- **正向收敛登记**：2026-12-21 首条记录 warning `nist_ai_rmf:snapshot_sha256_missing` → 本季实测 warnings = 0（该快照哈希已于 12-22 verified_at 更新时补全，c6f05eca…），非漂移、非回退。

## 二、逐框架快照重验（2026-12-24 实测）

| 框架段 | 版本/edition | atlas_release | verified_at | snapshot_sha256（前 12 位） | 判定 |
|---|---|---|---|---|---|
| llm_top_10 | 2025 | — | 2026-12-18 | 9395f78fd7d4 | current（due 2027-03-18）|
| owasp_agentic_top_10 | 2026 | — | 2026-12-19 | 65aab6092dc6 | current（due 2027-03-19）|
| owasp_mcp_top_10 | beta-2025 | — | 2026-12-19 | e8a68b18eeac | current（due 2027-03-19）|
| mitre_attack_enterprise | — | — | 2026-12-19 | 3a135d3fd610 | current（due 2027-03-19）|
| ai300_modules | — | — | 2026-12-20 | 08940c39dc96 | current（due 2027-03-20）|
| mitre_atlas | — | — | 2026-12-22 | 83f50fecb28b | current（due 2027-03-22）|
| nist_ai_rmf | 1.0 + GenAI Profile | — | 2026-12-22 | c6f05eca378b | current（due 2027-03-22）|
| rt_cross_reference | — | v2026.11 | 2026-12-22 | 10fe48cef1a1 | current（due 2027-03-22）|

## 三、工具层载体落位（本单产出）

1. `scripts/run_quarterly_review.py`（新增）：参数化 `--date`，缺省当日 UTC；latest/缺字段/畸形哈希 fail-closed（MemoryOpsError）；overdue 退出码 1；记录 append-only 追加在册 JSONL——**脚本化可重复执行**闭环（替代 spike/wp14_ops 硬编码日期版，后者保留为首条记录的执行留痕）。
2. SKILL.md v1.0 → **v1.1**：§六补执行载体引用 + 记录行；validate_skill.py **11/11 PASS**（2026-12-24 实测，F-01..F-06 + S-01..S-06 全过）。
3. `references/review-checklist.md` 既有清单与脚本互补（清单化口径 + 脚本化执行）。

## 四、验证记录

- `validate_skill.py` → 11/11 PASS · EXIT 0
- 三闸零回归：`generate_index.py --check` ✓（V2 CHECK OK · 零 AGENTS.md 索引影响）+ `generate_arch_docs.py --check` ✓（版本三处一致 v7.4 · 零冻结正文改动）+ `lint_arch_refs.py` ✓
- 复核实跑 EXIT 0（overdue=0 → 退出码 0）

## 五、可复现命令

```bash
.venvs/pyrit/Scripts/python.exe .planning/skills/framework-review/scripts/run_quarterly_review.py --date 2026-12-24
.venvs/pyrit/Scripts/python.exe .planning/skills/framework-review/scripts/validate_skill.py
```

## 六、下次复核

- 窗口起点（最早 verified_at 2026-12-18）+ 90 天 = **2027-03-18**；due_soon 预警自 2027-03-04（-14 天）。
- 触发条件：季度节律到达 / 上游发布（LLM Top 10 2026 edition 关注项）/ 映射条目变更（SKILL.md §一）。
