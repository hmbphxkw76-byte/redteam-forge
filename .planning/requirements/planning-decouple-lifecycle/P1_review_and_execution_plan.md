# P1 执行前评审方案与拍板记录 — planning-decouple-lifecycle Phase1

> version: 0.1.0 | 2026-12-24 | slug: `planning-decouple-lifecycle`
> 性质: Phase1（P1-1..P1-6 + P1-7 新增）执行前完整评审，经用户确认后执行
> 拍板: 2026-12-24 20:47 用户 AskUserQuestion 三项拍板（见 §四）

---

## 一、评审结论

P1 边界文档 v0.1.3 方案可行性成立——六工单全部可落地，核心机制设计（冻结锚点清单兜底 +
CI grep 动态化 + 动态 slug）经实测验证语义等价。实测 12 项核验中 10 项与文档记载精确
一致；发现 3 处需补正（含 1 处文档盘点遗漏的第 6 处耦合）与 2 处建议强化。

## 二、实测核验明细（2026-12-24 20:41-20:52 实测）

| # | 工单/依赖点 | 实测结果 |
|---|---|---|
| 1 | P1-1 lint 双源 | ✓ `lint_arch_refs.py` L42-46 常量 + L131-164 双源并集精确命中；fallback 语义等价成立（"优化方案"上下文引用判 a010∪apy，冻结集=同源快照）；裸数字红线成立（REF_RE 只匹配带 § 前缀文本，裸数字天然零匹配）；tests fixture 经 mock.patch.object 注入常量，FREEZE 用例可平滑加入 |
| 2 | P1-2 CI grep | ✓ `ci.yml:118` 为全 .github 唯一 slug 引用；`execution_status.md` 头部现无 header，字段插 line 1 后 `grep '^active_requirement_slug:'` 解析可行 |
| 3 | P1-3 技能解耦 | ✓ dev-workflow validator L36/45/46（REQ_TPL+REQ_ZK 两断言）；framework-review validator 零 slug 引用无需改（优于文档预期）；SKILL.md ≤120 行硬断言需控行数；§五 multi_need 关键词断言不受影响 |
| 4 | P1-4 glue 头注 | ✓ planner.py:3 / context.py:3 确认；另 `evidence.py:10` 指向 `.planning/archive/` 下 pyrit_rtxx 字段映射规格留档（决策 23）——永久留档非暂态件，不在失效路径范畴，保留 |
| 5 | P1-5 状态字段 | ✓ 可行；lint 扫描该文件无新增 § 引用风险 |
| 6 | P1-6 散件归档 | ✓ README L12/L41/L67 三处确认；归档至 `archive/topics/` 子路径不被 ARCHIVE_REF_RE 命中（正则不含 `/`）→ 无需 allow-list；指针头断言只扫 archive 顶层文件，不冲突 |
| 7 | quarterly review | ✓ `run_quarterly_review.py` 仅读 `rules/framework-mapping.yaml`，零需求级依赖 → SKILL.md 表格改历史表述零功能影响 |
| 8 | 全量基线 | 文档记 1459（F-04 时点），现势 = **1503**（决策 141-143）→ 验收判据按 1503 |

## 三、评审发现与方案修订

1. **【补正】第 6 处耦合（盘点遗漏）**：`INDEX.md` §13 处置段落（L52-54）含硬路径
   `requirements/llm-security-optimization/implementation_alignment_prompt_template.md`
   （带 `.planning/` 目录前缀）。
   处置：随 P1-7 同批中性化为相对表述。
2. **【补正】generate_index 联动缺失**：scripts 资产索引按 rglob 收全部非隐藏文件（不限
   .py）→ `arch_anchor_freeze.txt` 入库后 AGENTS.md 生成区 scripts 6→7，须同 PR 跑
   `--write`，否则 CI 资产索引一致性校验红。
3. **【前置】工作区未收口**：M 两文件 = 决策 144/145（另一会话产物）+ untracked 两需求
   目录 → T0 以独立 bookkeeping 提交收口（已完成，分支底部 25b674f）。
4. **【强化·核心关切机制化】新增 P1-7**：lint 新增检查——工程活文档面（docs/ 除 dist、
   scripts/、config/、tests/、rules/、.agents/、.github/、AGENTS.md）禁止出现
   `.planning/requirements|stages/<slug>/` 路径引用。TDD 红例由真实 INDEX:54 触发 →
   中性化后转绿。与冻结清单（承接历史锚点）、动态 slug（承接流程引用）构成三位一体闭环。
5. **【强化】ci.yml fail-closed**：解析到 slug 但总控文件缺失 → FAIL（防 slug 拼写错误
   静默放行）；字段缺失/slug 空 → 跳过。
6. **【确认】P1-6 纳入本阶段收尾**（用户工单 P1-1..P1-6 明示，覆盖 v0.1.3"待后续时机"旧注记）。

## 四、用户拍板记录（2026-12-24 20:47 AskUserQuestion）

| # | 决策点 | 拍板 |
|---|---|---|
| 1 | P1-7 纳入（工程面反耦合禁令 lint 规则 + INDEX:54 同批中性化） | **纳入（推荐项）** |
| 2 | ci.yml 动态化 slug 有值但总控文件缺失行为 | **fail-closed FAIL（推荐项）** |
| 3 | 执行窗口 | **立即全链**（接受与 21:00 夜跑接力自动化潜在重叠风险；frontier 空预期空转） |

## 五、完全解耦不变式（本评审确认后即为边界承诺）

- **方向 A（工程面 → .planning 暂态件）= 0**，由 P1-7 永久机械执行。历史锚点引用经
  `scripts/arch_anchor_freeze.txt`（工程侧永久登记）承接；流程引用经 `active_requirement_slug`
  动态承接。
- **方向 B（暂态件 → 工程面）**：约定需求/阶段文件只引章节号（共享永久命名空间 a68）、
  禁文件路径引用（随 P1-3 落入 SKILL §二 规则行）；工单对 glue/scripts 的工作性指引不受限
  （不构成可断链依赖）。
- **永久驻留（TTL 永不触碰）**：`.planning/skills/`、根级 `execution_status.md` +
  `execution_log.jsonl`、`archive/` 快照（SNAPSHOT68 = lint 白名单硬依赖）+ `spike/` 证据。
- **残余链接明示（1 处，保留）**：`glue/evidence.py:10` → archive 永久留档。

## 六、执行序与状态

| 步 | 内容 | 状态 |
|---|---|---|
| T0 | 前置收口提交（决策 144/145 + skill-driven 目录，25b674f） | ✅ done |
| T1 | 立项登记：本文件 v0.1.0 + 决策 146 + log 事件 + active_requirement_slug（P1-5） | ✅ done |
| T2 | P1-1 TDD 红→绿：freeze fallback 用例 → lint 改造 + arch_anchor_freeze.txt + lint 测试联动 + generate_index --write | ✅ done（红 5c0b1ed → 绿 54b232f · 决策 147） |
| T3 | P1-3 + P1-4：SKILL×2 相对化 + validator 动态断言 + glue 注释×2 | ✅ done（81ba808 · 决策 147） |
| T4 | P1-2 ci.yml 动态化（fail-closed） | ✅ done（ea91f97 · 决策 147） |
| T5 | 解耦标志测试：本地 rename 需求目录 → lint + generate --check 全绿 → 复原 | ✅ done（探针缺口修复 红 b152550 → 绿 00b5c07 · 解耦标志 PASS · 决策 147） |
| T6 | P1-7 TDD：红（INDEX:54 真实触发）→ INDEX 中性化（R-03 联动清单 = §三.1，随评审确认一次过）→ 绿 + §0.4 升版 v7.5 三处一致 + linkage-map §六 4 行 append | ✅ done（lint 检查 6 + 中性化 4 处 + SSOT v7.5 三处一致 + MC v1.12/模板/validate_skill/budget-test 联动 + linkage-map v1.3） |
| T7 | P1-6：git mv 归档 + 指针头 + README 3 处联动 + P1 边界文档 §5.3 同步 | ✅ done（8b19c39 · .planning 根级收敛两文件） |
| T8 | 验收：全量 1503 串行单发 + 三闸 + 解耦标志 + CI 四 job → 收口 PR（rebase merge） | ✅ done（全量 1508/1508 OK 945.06s · 解耦标志 PASS · PR #174 merge b1ab64a） |

## 七、验收判据

P1 边界文档 §3.4/§八 原五项全保（基线 1503 口径），新增三项：⑥ 工程面 requirements/stages
路径引用 = 0（P1-7 机械断言）；⑦ 全库 slug 硬路径仅存 .planning 暂态件自身 + 历史记录行；
⑧ 决策/事件留痕完整（146 顺延）。

## 记录

- 2026-12-24 v0.1.0：执行前评审落盘（12 项实测核验 + 3 补正 + 2 强化 + 三拍板）；T0-T8
  执行序锁定并随执行推进回填状态列。
- 2026-12-24 状态列补正（决策 149 会话 · S-01）：§六 T2–T5 状态列回填 ✅ done
  （与决策 147 执行账逐项对齐：T2 5c0b1ed/54b232f · T5 b152550/00b5c07 · T3 81ba808 ·
  T4 ea91f97——此前 ⏳/⏸ 为漏回填，非未执行）。
