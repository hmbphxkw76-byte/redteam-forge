# S4 / ASR-N-01 常态化维护手册（P2–P7）

> 版本 v1.0｜2027-01-01｜bookkeeping 层过程产物，**不是事实源**。规格只引用 `.planning/governance/skill-combination-contract.md` §二/§三/§四、`.planning/skills/ops-improvement-loop/SKILL.md`、`.planning/skills/skill-onboarding/SKILL.md`、需求级设计 §九/§十一/§十二 与 SSOT `chapters/00 §0.4`；冲突以原文为准。
> 适用范围：本需求全量整合与十接缝收口后的常态运行。底层执行框架冻结，重心转 skill 维护与 ASR 爬坡（设计 §九）。
> 第一原则：高 ASR 居首；治理不得拖慢攻击面扩展、攻击链验证与载荷迭代（编排契约首节）。

## 一、P2–P7 常态化机制表（编排契约 §三 落地）

| 阶段 | 本地技能组合（优先） | 机械判据 / 周期 | 常态产出 |
|---|---|---|---|
| P0 现势与意图 | `in-your-own-words` + `ops-improvement-loop` P0 | 四命令基线 + `scripts/session_preflight.py --allow-dirty`；每轮开工前 | 现势与缺口清单 |
| P1 立项与缺口 | `requirement-bootstrap` + `dev-workflow` P1 | 范围书引 SSOT 章节号 + 联动更新清单；按需 | 工单三要素（方案章节号｜生产组件｜done_when） |
| P2 拍板 | unified-format §七（仅 L0/L1） | L2/L3 轻量通道自主留痕；L0/L1 必经人工 | 决策行（单写者） |
| P3 实施 | `dev-workflow` P2 + `day-shift-ops` G1–G6 + `skill-onboarding`（新扩展资产） + `arch-ssot-governance`（触 `docs/**`） | TDD 红→绿；命名 10 规则；三件登记；四命令 + validate glob | 原子 PR / 门记录 |
| P4 验证对齐 | `arch-ssot-governance` 三命令 + `night-relay-ops` preflight（G5） + `framework-review` | `scripts/run_full_suite.py` 全量单发 EXIT 0（禁并行）；四命令 4/4；validate glob 10/10 | 判定记录 / CI 四 job 绿 |
| P5 收口 | `dev-workflow` 单写者账本 + `night-relay-ops` 收口 | checks 存在 + `main == PR base` → rebase merge；`terminal_state_check.py` 五组判据 | 账本追加事件 / 晨报 |
| P6 沉淀 | `ops-improvement-loop` 五级晋升 + `terminal_state_check` + `no-prose` | ≥2 执行体复用必晋升恒量；决策表行必附实测先例；旧错必失败 | 恒量 / 自测项 / 晨报（含 revert 路径） |

**分层门恒量**：L0 七项不可权衡；L1 架构语义走 §0.4 六步 + 人工；L2 已知面扩展（S-EX-3 = 1 配置 + 1 映射）自主执行留痕、事后晨报审计；L3 零语义文档修复走三命令 + 直接 PR。

## 二、P6 落位路由恒量（skill-onboarding）

W2（10 行真实面专用动作 + 5 契约切换）与 W3（6 行契约升级动作 + 5 份新契约 + 三态登记）两个执行体均经 `skill-onboarding` 落位 → 满足 ops-improvement-loop「≥2 执行体复用必晋升 L3」硬规则，故 **P6 落位动作固定路由 `skill-onboarding`**，禁止临场绕过：

1. **分级定位（§3.1）**：已知攻击面新技能/动作 = 1 配置入口 + 1 映射条目；跨面/新 surface_type 枚举冻结实现，先走 §0.4 变更控制。
2. **命名预检（§3.2）**：§7.3 十硬规则逐条勾稽；目录 = frontmatter `name` = 全库引用名；新资产文档禁出现绕过 `glue/run.py` 直连引擎 CLI 的命令。
3. **声明式登记（§3.3）**：`glue/intent_to_cli.yaml` / `rules/framework-mapping.yaml` / `config/engines.yaml`（如涉）共享文件改动前按 dev-workflow 登记占用；`config/actions/action_registry.yaml` 动作行须带 `policy_action_id` → action_catalog 既有行 + provenance 三项。
4. **载荷三件套（§3.4，携带载荷时）**：冻结核心 + SHA-256 `core_manifest.json` + 声明式 `variants.yaml`；`tests/framework/test_payload_registry.py` 绿。
5. **索引回填与验证（§3.5）**：AGENTS.md 生成区只经 `scripts/generate_index.py --write`；触 `docs/**` 走 arch-ssot-governance 三命令；四命令 + validate glob 收口。
6. **留痕（§3.6）**：`execution_status.md` 单写者决策行 + `execution_log.jsonl` append-only；占用登记随决策行释放。

## 三、五级晋升与复用纪律（ops-improvement-loop §三）

| 级 | 载体 | 本需求已落位实例 |
|---|---|---|
| L1 | 会话记忆 / 项目日志 | 本会话决策 203/204/205 与 `.workbuddy/memory/` 进度行 |
| L2 | skill 故障决策表行（附实测先例） | W2 红→绿（21 失败/11 错）、W3 红→绿（5 失败/25 错）、契约缩进红→绿实录 |
| L3 | 协议恒量 | 本文 §二「P6 落位路由 skill-onboarding」；S3 kickoff 执行序补记 |
| L4 | preflight 自测项（机械化） | `tests/governance/test_dedicated_surface_actions.py`（7）、`test_skill_tristate.py`（8）、`tests/evidence/test_ten_seam_end_to_end.py`（10） |
| L5 | ADR / AGENTS.md | **未触发**：全程零 L0/L1 架构语义改动，SSOT 登记核对必答项 = 无 |

**旧错必失败**：每条新增机械检查在真实历史错误上可拦截——W2/W3 载体首跑红（专用动作/登记面/契约缺失即失败）；十接缝载体对缺 scope / 预算越界均实跑复现拦截。

## 四、晨报五节模板（含 revert 路径）

```text
【S4 常态化晨报 · <日期>】
一、台账总览：本轮工单/门结论（决策号 + 门记录路径）与 W1→W2→W3→I-02→S4 对照。
二、代表单实录：红→绿笔数、判据勾稽数、独立核对器 PASS/FAIL。
三、链健康审计：四命令 rc、validate glob、全量单发 EXIT、`evidence/runs ↔ exchange` 配对、
    并发锁/claim 状态、CI 基线。
四、待晨间动作：未决项按「推荐选项 + 理由 + revert 路径」呈递，不阻塞其余工单。
五、revert 指引：按收口 PR 整体 git revert；账本决策行与事件流 append-only 不改写。
```

| 批次 | 写入面 | revert 路径 |
|---|---|---|
| W1 | 4 份 `references/playbook.md` + `S3/validate_playbooks.py` | 收口 PR revert（删 playbook + 核对器）；账本不回写 |
| W2 | `action_registry.yaml` +10 行、5 契约 `action_ref`、3 处钉版、1 载体 | 同 PR revert；`S3/gate_W2_dedicated_actions.md` §六 |
| W3 | `action_registry.yaml` +6 行、5 新契约、三态登记录 + 核对器、4 处钉版 | 同 PR revert；`S3/gate_W3_tristate.md` §六 |
| ASR-I-02 | `tests/evidence/test_ten_seam_end_to_end.py` + 门记录 | 同 PR revert；`S3/gate_ASR-I-02_ten_seams.md` §四 |
| S4 | 本手册 + `gate_ASR-N-01_maintenance.md` + 覆盖矩阵回填 | 同 PR revert；账本不回写 |

## 五、季度复核与归档护栏

- **季度复核入口**：`S2-M7/quarterly_review_entry.md`（七链单源文档 + 机械口径 + S3 闸门语义）；`framework-review` 负责框架版本/快照季度重验，映射条目 ATLAS release 逐条在册（`rules/framework-mapping.yaml`，禁 latest）。
- **归档七步护栏**（`scripts/cleanup_planning_archive.py --archive <slug>`）：触碰范围限定 → 硬引用扫描阻断 → 软引用分级 `--ack-history` → 默认 dry-run → 双保险（归档前/删除前各一次全仓引用扫描）；活跃 `requirements/` 与 `stages/` 永不触碰；归档前须全仓引用扫描。本轮仅执行只读 `--scan`（rc=0，`--scan OK`），**未执行 `--archive` / `--purge --apply`**。
- **P5 终验宣布 = 人工停机点**（模板 P5 块）：宣布前需 `terminal_state_check.py` 五组判据真仓实跑 exit 0；现势实测 **4/5 PASS**（第 2 项 FAIL = 主树 34 处未提交改动），即收口 PR 前禁止宣布需求闭环。
- **CI 四 job**（static-checks / arch-docs-consistency / smoke-test / evidence-drill）由收口 PR 触发；本地等价核验 = 全量单发 + 四命令 + validate glob。

## 六、常态节拍与下一步

1. 每轮开工：P0 现势核查 → 四命令基线 → 按本文 §一 选技能组合 → 分层门定层。
2. 扩展类工单一律经 §二 六步；共享文件先登记占用；全量套件单发禁并行。
3. 每轮收尾：P6 沉淀判定 → 晨报五节 → 决策行/事件流 append-only → 季度复核钩子。
4. 候补 frontier（不阻塞需求收口）：W5 = ASR-P1-03 首轮 token/运行计量基线（须实弹波次单独授权）；AD / DVMCP 实弹场景、`.venvs/report_export` 重建、隔离区 10 包真删仍属方案 §十一 待人工确认项。

## 记录

- 2027-01-01 v1.0：ASR-N-01 常态化机制落盘；P6 落位路由因 W2/W3 两执行体复用晋升 L3 恒量；晨报五节与 revert 路径表在册；归档护栏只读核验，P5 终验宣布诚实保留为人工停机点。
