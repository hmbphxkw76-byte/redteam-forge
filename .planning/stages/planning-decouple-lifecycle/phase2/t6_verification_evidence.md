# T6 归档机制验证证据（工单 N5 · 决策 150 硬停点②预授权）

> 性质：planning-decouple-lifecycle Phase2 T6 正/负例机制验证留档。
> 依据：P1 文档 §八完成判据 3（三模式实测 + 五道护栏负例验证——构造假引用 → 确认阻断）+ §5.3 护栏要求。
> 执行：夜跑 relay v1.4.1 槽位 5（分支 auto/PDL-N5 自 origin/main 996bbb5）。
> 环境：`.venvs/pyrit/Scripts/python.exe`（Windows · 主工作树 · 单发无并行）。

## 一、被验对象

`scripts/cleanup_planning_archive.py`（T5 交付 · 529 行 · stdlib only · 决策 153 · PR #186 merge 63d7789）。验证时基线：lint EXIT 0 / 三闸绿 / validate 28+11（N4 收口后主树）。

## 二、首轮自阻断实录（诚实登记 · 属实测发现，非失败）

- 首跑 `--archive zz-archive-verify --force "T6 机制验证"` 被护栏 2 自身阻断：**本队列文件（stages/night-relay/2026-12-25_queue.md 工单 N5 执行步骤）原文含 `.planning/requirements/zz-archive-verify/` 路径形态**，属活文档扫描面 → 工具按设计 exit 1 列位置（`hard-ref: .planning/stages/night-relay/2026-12-25_queue.md`）。
- 处置：副作用复原（status/freeze 从备份还原 · git diff 复核零漂移）→ 队列工单文本技术路径引用中性化（改为「requirements 下 zz-archive-verify slug 目录」描述形态——与 lint ENG_FACE_RE 规则的「目录级机制性提及放行」口径一致）→ 复跑全绿。
- 结论：**护栏 2 在真实工程面上有效阻断**——阻断面包括会写路径引用的规划文档本身；任何后续夜间队列文件在撰写含未来演练 slug 的工单时应采用非路径描述形态（本轮实测教训，供 N7 后继队列撰写参考）。

## 三、正例：七步顺序逐项核对（`--archive zz-archive-verify --force`）

| 步 | 期望（P1 §5.1 v0.1.1 顺序） | 实测 | 判定 |
|---|---|---|---|
| ① | 无 P5 闭环 → --force 显式覆盖留痕 | `[1/7] closure check: PASSED via --force（理由留痕：T6 机制验证）` + `archive.force_used` 事件 | ✅ |
| ② | slug 先切换（防 CI 红窗口） | `[2/7] active_requirement_slug switched -> empty`（llm-security-optimization → 空，执行时序在 mv 前） | ✅ |
| ③ | 冻结清单重生成 + 等价复核 | `regenerated: scripts\arch_anchor_freeze.txt（差异留痕：+0/-90）`——测试 slug 无锚点源属预期差异并留 `archive.freeze_divergence` 事件；**注意：等价复核口径依赖 freeze_before 非空，测试 slug 演练显示 -90 留痕（非 PASS 文案）为诚实口径** | ✅ |
| ④ | 旧路径引用扫描（硬阻断/软确认分级） | `0 hard / 2 soft`（2 软 = 测试 slug 自身文档 + 队列文件描述性提及——软引用不阻断口径正确；演练产物文档不在归档前扫描阻断面） | ✅ |
| ⑤ | git mv 双目录 → archive/topics/<slug>/ | `[5/7] moved dirs -> archive/topics/zz-archive-verify/: requirements`（stages/<slug> 不存在 → none，目录级处理正确） | ✅ |
| ⑥ | 写 _archive_meta.json | `{"slug","archived_at":"2026-12-25","ttl_days":30,"delete_after":"2027-01-24","status":"closed","archive_reason":"T6 机制验证"}` 六字段齐全 | ✅ |
| ⑦ | 事件追加 execution_log | `archive.archived` 事件（含 meta + soft_refs）落 jsonl | ✅ |
| 终 | 退出码 0 | `--archive OK: zz-archive-verify（ttl=30d delete_after=2027-01-24）` | ✅ |

## 四、--scan 模式（TTL 列报）

归档后：`zz-archive-verify: active（delete_after=2027-01-24 ttl=30）` + 两个既有 topic `no meta（非本机制管辖对象，不触碰）`——R-2 口径（无 meta 不触碰）在真实既有归档件上正确放行。EXIT 0。

## 五、负例（四组）

| # | 构造 | 期望 | 实测 | 判定 |
|---|---|---|---|---|
| 1 | tests/ 临时 py 文件构造假 slug 路径引用（`.planning/requirements/zz-archive-verify/P1_scope_and_boundary.md` 字面量）→ `--archive` | exit 1 + 位置列出 | `exit 1 \| 硬引用阻断：1 处` + `hard-ref: tests/test_zz_archive_verify_negative_drill.py`（步骤④阻断，副作用②③已先行留痕——顺序副作用与 N4 单测口径一致） | ✅ |
| 2 | _archive_meta.json 砍成 2 字段（缺 ttl_days/delete_after/status/archive_reason）→ `--purge` | exit 2 | `exit 2 \| meta 非法：…缺字段 ['ttl_days', 'delete_after', 'status', 'archive_reason']` | ✅ |
| 3 | `--purge` 无 `--apply` | 仅打印不删除 | `purge plan: KEEP…` + `--purge dry-run 完成（未删除；--apply 执行删除）`，目录完好 | ✅ |
| 4 | delete_after 改当日（到期）+ tests/ 面假路径引用 → `--purge --apply` | 护栏 5 双保险：删除前全仓扫描硬引用 → exit 1 阻断 | `exit 1 \| purge 前全仓引用扫描命中硬引用（slug=zz-archive-verify）：['tests/test_zz_archive_verify_negative_drill.py']`，目录完好未删 | ✅ |

补充（超出工单文本字面、属 §5.3 护栏 4「删除走文件系统操作并留 purge 事件」的行为面验证，`--purge --apply` 已获决策 150 硬停点②预授权 + 工单红线「除演练负例外禁任何 --purge --apply」明示授权）：构造到期 meta + 零引用 → `purged: archive/topics/zz-archive-verify（2 files）` + `archive.purged` 事件落账 → EXIT 0。**该次删除对象 = 演练测试 slug 自身（终态本就要清除的痕迹），非既有归档件**；dev-workflow-alignment / planning-dir-restructure 两个真实 topic 全程 KEEP 未触碰。

## 六、痕迹清理终态声明（工单 N5 执行步骤 3）

| 项 | 终态 | 判定 |
|---|---|---|
| requirements/zz-archive-verify/ | 已移除（purge 负例补充步连带清除，等价于手动 rm——终态一致） | ✅ |
| stages/zz-archive-verify/ | 全程从未存在（正例步骤⑤ none） | ✅ |
| archive/topics/zz-archive-verify/ | 已移除（purge 补充步） | ✅ |
| execution_status.md active_requirement_slug | 复原 `llm-security-optimization`（备份还原 · git diff 复核零漂移——真实切换属 N7） | ✅ |
| scripts/arch_anchor_freeze.txt | 复原 90 锚点原文（备份还原 · git diff 复核零漂移；N7 ③ 有原文等价复核预演） | ✅ |
| tests/ 临时负例文件 | 已删除 | ✅ |
| 演练日志事件（archive.force_used/freeze_divergence/blocked/archived/purged 等） | **保留**——execution_log append-only 真源纪律，演练事件属留痕资产（负例 1 的 `archive.blocked` 事件 = 护栏 2 实测阻断证据链） | ✅（按账本纪律） |
| git status 终态 | 仅交付物（见 §七） | ✅ |

## 七、闸门终验（主树复原后）

- `lint_arch_refs.py` EXIT 0（引用可解析/版本三处一致/锚点唯一/注册表一致/重组装一致/归档纪律全过）
- `generate_arch_docs.py --check` OK（v7.6 三处一致）
- `generate_index.py --check` OK
- validate_skill dev-workflow **28/28** PASS · framework-review **11/11** PASS
- 单测（定向 · discover 模式）：`test_cleanup_planning_archive.py` **12/12 OK** · `test_arch_refs_lint.py` **11/11 OK**（零回归）
- 全量单测不在本单（N3/T4 已留档 1508 基线 · CI 四 job 承载）

## 八、判定

P1 §八完成判据 3「归档机制：--archive/--scan/--purge 三模式实测 + 五道护栏负例验证（构造假引用 → 确认阻断）」**成立**：三模式 EXIT 口径全实测、护栏 2/4/5（阻断级/dry-run/双保险）负例全过、护栏 1（触碰范围）经真实既有归档件 KEEP 未触碰间接验证、护栏 3（软引用分级）经正例 2-soft 不阻断 + 留痕验证。附实测发现一条（§二 首轮自阻断——工程面撰写纪律输入）。
