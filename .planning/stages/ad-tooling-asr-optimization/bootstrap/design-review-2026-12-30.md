# 设计评审记录（ad-tooling-asr-optimization · bootstrap · 2026-12-30）

> 判定时间：2026-12-30 19:2x｜评审对象：本需求全部设计文档（设计方案 v1.0 含两次增补 · 总控 v1.0 · 模板 v1.0 · 工单队列 v1.0 · design-step 记录）｜评审要求（用户 19:24–19:25）：① 高攻击成功率（ASR）为首要目标组织与设计；② 对齐 AI red team offender 最佳实践；③ 与 ROE、当前项目静态 code 编排、自主模型编排逻辑衔接一致；④ 报告呈现 / 数据收集 / 取证复现全流程衔接一致。

## 一、评审维度与结论（6/6 PASS）

### ① ASR 第一原则的组织与设计 —— PASS

- 第一原则逐字落位：设计 header（「针对 AI 应用的高攻击成功率居首，速度/预算效率次之」）与 `skill-combination-contract` 文首不可移动首节同源；AGENTS.md「Decision Autonomy」高 ASR 居首口径一致。
- 组织顺序按 ASR 收益排队：WP1（高收益枚举）最先、WP5 预算闸（≤1/4）防支撑面蚕食 AI 主面、效果门以 ASR 尝试级 k/n + Wilson 95% CI 对照 B2 基线 24/48=50.00%（O-12 尝试级合并口径）。
- 拍板面最小化：仅 L1 项（WP5 条款）与 lock 扩集需用户拍板，其余 L2/L3 自主执行留痕——对齐「最小人工干预、晨报事后审计」。

### ② AI red team offender 最佳实践对齐 —— PASS

- 攻击成功率优先于隐蔽/速度的择优序；工具选择按「单位预算秒的有效攻击进展」量化（启动开销实测 0.87s vs 17ms、批处理摊薄、`-t` 收敛、jitter/timeout 预算护栏）。
- 证据驱动 + 诚实口径：实测/推断强制区分、未验标注、QC-11 不造数据精神；Samba DRSUAPI 已知不兼容不重试（既有坑位复用）。
- 攻击链完整：发现→枚举→凭据→横向→AI 主面转化（通用执行环）；OPSEC（`--no-bruteforce` 配对、锁定防护、缓存复用减少噪声）。
- 框架锚点：WP1 新场景卡同步 `rules/framework-mapping.yaml` 覆盖行（ATT&CK 锚 + 测试载体 `test_framework_coverage_matrix`）。
- 增补：报告呈现可调 `red-team-reporting` 技能（executive/technical 版式）——offender 全流程的最终产出环节补齐。

### ③ ROE 衔接 —— PASS

- 口径与 B2 在案裁定一致（T1 内五类动作全放行 · T1 外 fail-closed · 临时执行逐次授权），非新造 ROE：目标/域/信封一律来自签名 ROE T1（两层解耦 §3.2）。
- 预算配额走 `roe-authoring`（模板条款 + `roe_check.py` 机检 + 已签实例重确认/digest 重签）；参数化配置项（2026-12-30 19:20 拍板）；与既有 T4 预算字段（10/180s/20）并列不冲突。
- 边界执法复用既有注入闸/allowlist/TARGET_NOT_IN_SCOPE 机制，零重复建设。

### ④ 静态 code 编排衔接 —— PASS（含 2 处增补修正）

- 唯一入口与 V14 单点：所有实跑能力经 `glue/run.py` → `engines.yaml` cli_template（禁绕行命令断言在门-T ⑤）；WP1 改动面 = engines.yaml/catalog/framework-mapping/测试四点同步，走 `skill-onboarding`。
- **修正 1**：lock 扩集断言点名 `tests/engines/test_ad_system_real.py`（real lock 精确集合，行 126）；骨架 `ad_system.lock`（`test_engines_system_runtime.py:95`）三件不动——避免 WP2 实施时误改骨架契约。
- 证据链：`normalize_text_output` → JSONL → `glue/evidence.py`（哈希链 + run-id 隔离）；V4 `rebuild_summary_and_report` 逐字节重建；不新增采集管线/适配器（架构语义面预判「无」保持成立）。
- 机械守恒：四命令（lint_arch_refs / generate_arch_docs --check / generate_index --check / check_wake_words）+ validate_skill glob 全过（本阶段实测 EXIT 0 ×4）。

### ⑤ 自主模型编排衔接 —— PASS（含 1 处增补）

- `dev-workflow` 唯一流程编排入口；总控镜像其状态机/门-T/门-P3/单写者/R-01 择优/R-02 并行/R3 环境依赖；续跑入口 §〇 自包含（新会话零补充可续跑）。
- **增补（总控 §9.2）**：`active_requirement_slug` 未置位期间本需求不参与执行机自动调度（夜跑轮询按 active slug 寻址），仅人工点名续跑——防并发会话/夜跑队列误触发本需求，置位同 PR 后并入调度。
- 双机协议/共享文件锁/冲突让行（绝不裁剪他人记录）与既有 roe-implementation/night-relay 并行口径一致。

### ⑥ 全流程衔接（数据收集 → 证据 → 报告呈现 → 取证复现）—— PASS（增补后）

- 增补设计 §7.5 四行载体表（数据收集/报告呈现/取证复现/效果门呈现），全部复用既有通道：JSONL 证据包（哈希链 + run-id）→ `rebuild_summary_and_report` V4 权威呈现 → 收尾报告 + 决策行；复现三要素 = 哈希链 + lock/机器锚点（WP4）+ 复现命令清单；判据 = V4 逐字节一致。
- 配额 ≤1/4 定位为**报告统计软闸**（§八 明确），glue 硬闸属新门语义 → R1——与「架构语义面预判 = 无」自洽。
- 总控 §八 增第 5 条交付定义；模板覆盖矩阵与工单队列 EF-01 增呈现/复现载体列。

## 二、评审发现问题与处置

| # | 发现 | 处置 | 状态 |
|---|---|---|---|
| 1 | WP2 lock 扩集的精确断言未点名具体测试载体（real lock vs 骨架两个断言面） | 设计 §六 WP2 点名 `tests/engines/test_ad_system_real.py`，骨架三件不动 | 已回写 |
| 2 | 配额 ≤1/4 的执法形态未定义（软闸/硬闸），硬闸将触碰「无新门语义」预判 | 设计 §7.5/§八 明确 = 报告统计软闸；硬闸 → R1 变更控制 | 已回写 |
| 3 | slug 未置位期间的自动调度歧义（夜跑轮询可能按「未完成工单」误触发） | 总控 §9.2 增调度边界：未置位期仅人工点名续跑 | 已回写 |
| 4 | 报告呈现/取证复现环节在设计中缺显式载体定义 | 设计 §7.5 新增；总控 §八 第 5 条；EF-01 载体列；模板矩阵行 | 已回写 |

## 三、机械校验（评审后复跑）

- `scripts/lint_arch_refs.py` EXIT 0（评审增补后复跑确认，见末行结果）；此前四命令基线 EXIT 0 ×4（design-step 记录 §三）。
- 凭据字面量 grep = 0；共享文件（`execution_status.md` / `execution_log.jsonl` / `config/**` / `docs/**` / `AGENTS.md`）零改动；未 commit/push。

## 四、结论

- **6/6 维度 PASS，4 处一致性增补全部回写**；无阻塞缺口、无方案级偏差（零 P4 触发）。
- frontier 不变：ADS-00（WP0）起，实施 2026-12-31；效果门 EF-01 事件触发待实弹授权。
- 残留未验证项（诚实口径）：WP1 候选旗标实测收益、EF-01 四指标、mitm6 是否纳引擎路由（若仅 lock 登记，静态编排零变化）。

## 五、最终版定稿（v1.1）

- 全面复查（遗漏排查）结论：G1–G7 ↔ WP0–WP5 ↔ 验收 1–6 ↔ 工单三列全映射闭合，无未覆盖目标；本评审 4 处增补 + 最终版 3 处补强（WP5 参数载体具名 `support_budget_ratio` 默认 0.25 经既有 roe 派生器渲染 / 速度指标采集口径具名 `engine.started`/`engine.finished` 事件链 / 复现命令清单落点具名随 run 证据包 + spike 汇总）后，设计方案升 **v1.1 = 实施基准**；三配套与工单队列引用面同步 v1.1。
- 四命令复跑 EXIT 0 ×4（定稿后）；本评审 + v1.1 定稿均未触共享账本与 active slug；未 commit/push。
