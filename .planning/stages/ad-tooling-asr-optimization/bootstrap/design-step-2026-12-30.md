# 需求方案设计阶段落盘记录（ad-tooling-asr-optimization · bootstrap · 2026-12-30）

> 判定时间：2026-12-30 19:2x｜判定对象：需求方案设计交付（本需求三配套 + 工单队列）｜依据：用户 19:15 `确认`「先落实到需求方案设计这一步，后续的实施明天再开始」+ 总控 §二 门-P1 判据。

## 一、交付清单

| 交付物 | 路径 | 状态 |
|---|---|---|
| 设计方案（优化 + 实施 + 验证） | `.planning/requirements/ad-tooling-asr-optimization/ad_tooling_asr_optimization_design.md`（v1.0 · 12 节） | done |
| 实施对齐与验证提示词模板 + 覆盖矩阵 | `.planning/requirements/ad-tooling-asr-optimization/implementation_alignment_prompt_template.md`（v1.0） | done |
| 自动化执行总控 | `.planning/requirements/ad-tooling-asr-optimization/automated_execution_master_control.md`（v1.0） | done |
| 工单队列（WP0–WP5 / ADS-00..05 + EF-01） | `.planning/requirements/ad-tooling-asr-optimization/item_list_and_tickets.md`（v1.0） | done |
| 本阶段记录 | `.planning/stages/ad-tooling-asr-optimization/bootstrap/design-step-2026-12-30.md` | done |

## 二、门-P1 判据逐项（设计阶段口径）

| # | 判据 | 结论 | 证据 |
|---|---|---|---|
| ① | 设计方案验收列 ↔ 工单逐条零遗漏 | PASS | 设计方案 §二/§五/§十 的 G1–G7 与验收 1–6 全部映射至 ADS-00/01a/01b/02/03/04/05（模板覆盖矩阵 §3.1 逐行） |
| ② | 工单三要素齐（设计章节号 ｜ 生产组件 ｜ done_when） | PASS | `item_list_and_tickets.md` 全部工单行三列无空 |
| ③ | 命名核对（slug / 文件名） | PASS | slug `ad-tooling-asr-optimization`（小写连字符 · 全库唯一）；文件名 snake_case；目录名 = slug |
| ④ | 已拍板项不重复询问 · 待拍板项显式登记 | PASS | 总控头「已拍板项」3 条（口径 19:06 · 立项 19:15 · 目标/WP 划分）；待拍板 2 项（WP5 L1 · WP2 lock 工具集） |
| ⑤ | 架构语义面预判（决策 196） | PASS | 设计方案 §八 =「无」+ 超预判处置（R1 → 变更控制） |
| ⑥ | SSOT 版本串齐备（v8.3） | PASS | 总控头部含 SSOT v8.3；四命令校验通过 |

## 三、机械校验记录（2026-12-30 实测）

| 命令 | 结果 |
|---|---|
| `scripts/lint_arch_refs.py` | OK（引用可解析/版本三处一致/锚点唯一/注册表一致/重组装一致/归档纪律/frontmatter 仅 section/过程内容探测/glue 登记对账/预算门全过）· EXIT 0 |
| `scripts/generate_arch_docs.py --check` | OK：重组装 diff 为空；版本三处一致（INDEX = AGENTS 头部 = dist 头部 = v8.3）· EXIT 0 |
| `scripts/generate_index.py --check` | V2 CHECK OK：generated index matches the tree; README counts consistent · EXIT 0 |
| `scripts/check_wake_words.py` | OK（6 skill entries / 7 wake words / 版本残留=0 / pointers+enum+registry consistent）· EXIT 0 |

## 四、并发会话与数据完整性保护（用户 19:15 约束）

- **未切换** `active_requirement_slug`（仍为 `roe-implementation`）——避免打断并发的 ROE 活跃需求会话与 CI 版本一致校验对象；实施启动（2026-12-31）时按 `requirement-bootstrap` 3.2 与实施同 PR 置位。
- **未改** 共享账本 `.planning/execution_status.md` / `.planning/execution_log.jsonl`（单写者协议 + 并发保护），本阶段不写决策行；实施启动时由持有工单的会话按单写者协议落账。
- **未改** `config/**`、`docs/**`、`AGENTS.md` 等共享/架构文件；本阶段仅新增 `.planning/requirements/ad-tooling-asr-optimization/` 与 `.planning/stages/ad-tooling-asr-optimization/` 两个自持目录。
- 凭据零出现：新增文件不含任何凭据字面量。

## 五、下一步 frontier

- 实施自 2026-12-31 起（用户 19:15 限定）：首单 **ADS-00（WP0 通用性声明）**；随后 ADS-01a/01b（WP1 场景旗标/枚举场景卡）→ ADS-02（WP4 漂移回填）→ ADS-03（WP5）→ ADS-04（WP2 mitm6）→ ADS-05（WP3 kerbrute）→ 事件触发效果门 EF-01。
- ~~待用户拍板~~ → **已拍板（2026-12-30 19:20，用户答复留痕）**：① WP5 ROE 配额条款 = **参数化配置项**（1/4 默认值，按 engagement 配置可调）；② WP2 = **批准扩充 `ad_system_real.lock` 工具集纳入 mitm6**（判定依据 = 能有效提升攻击成功率；实施时同步精确集合断言与 GPL-2.0 许可证登记）。两项已回写设计方案/总控/工单队列（记录节增补），待拍板项清零，frontier 不变。

## 六、记录

- 2026-12-30 设计阶段落盘完成（design-only）；未实施、未提交、未推送；实施待 2026-12-31 启动。
- 2026-12-30 19:20 用户拍板（WP5 参数化配置项 · WP2 批准扩充工具集纳入 mitm6）已回写三配套与本记录；门-P1 判据 ④ 待拍板项清零后仍 PASS。
