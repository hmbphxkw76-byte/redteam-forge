# doctor_check.py 旧错必失败实证（P4 留档 · 2026-12-27）

> 载体 = `.planning/skills/night-relay-ops/scripts/doctor_check.py`（v1.5 新增）
> 硬判据出处 = ops-improvement-loop P6「旧错必失败」（决策 177）：每条新增机械检查必须在真实历史错误上复跑并证明会拦截。
> 复跑方式 = `python -m pytest tests/governance/test_night_relay_skill.py -k "flags_locked_worktree or detects_duplicate_terminal or corrupt_ledger_fail_closed or missing_ledger_fail_closed"`；本记录复跑结果 4 passed（0.14s）。

## 实证矩阵

| 检查 | 旧错形态（真实先例） | fixture 构造 | 拦截证明 |
|---|---|---|---|
| F3 doctor_worktree_hygiene | 12-25 #212 收口后 `redteam-forge-nru` worktree 残留（手册 2.1.B v2.5 防线对象） | `.git/worktrees/redteam-forge-nru/gitdir` 指向真实存在目录 | `ok=False`，输出 `F3 FAIL: 残留 worktree（旧错必失败 · 手册 2.1.B 防线）→ redteam-forge-nru`；CLI exit 1 |
| F3 反例（prunable） | — | gitdir 指向不存在路径 | `ok=True`（git prune 语义不算残留，禁误伤） |
| F2 doctor_superseded_scan | 手册 2.1.G 写序列化对象；真实账本零实弹先例（决策 166 文字引用），故 advisory 非门禁 | 两笔同 (workorder, order) workorder_done | `ok=True` + 输出含 `advisory` 与重复单标识 `O-1`（形态可检出） |
| F2 fail-closed 面 | 数据完整性优先（day_metrics 同纪律） | 账本行 `{broken` | `ok=False`，输出 `F2 FAIL: 账本第 1 行损坏（fail-closed 禁静默跳过）` |
| night_metrics 账本面 | 同上 | 损坏行 / 缺账本 | ValueError raise（与 l1_metrics 同 fail-closed） |

## 设计裁定留痕（P1 复核 2026-12-27）

1. **F1 = SKIP 语义**：S4-F 判据（nextRunAt == 目标首发）依赖 automation 注册面实测，载体只产队列槽位比对清单，比对由会话执行——决策 158 锚点滑动实录的复检辅助，不构成独立门禁。
2. **F2 = advisory**：真实账本零实弹先例 → 按决策 177 不得作门禁；重复终态形态检出报出，损坏账本面仍 fail-closed。
3. **F3 = 门禁**：nru 残留有 12-25 实录 + 手册 2.1.B 恒量防线，旧错必失败成立。
4. **存量 §2.1/§2.2/§6.2 不动**：可解析于 chapters/02/06 命名空间（CI lint_arch_refs 绿态在案），v1.5 悬空检查只锁新增段（记录节 + 分层指针行），禁误伤存量。
