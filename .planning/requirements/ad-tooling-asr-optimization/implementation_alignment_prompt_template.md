# 实施对齐与验证提示词模板（ad-tooling-asr-optimization · 配套设计 v1.1）

> 版本：v1.1｜日期：2026-12-30｜地位：流程工具（bookkeeping 层），不是事实源；规格只引用设计方案 `ad_tooling_asr_optimization_design.md`（v1.1）与 `docs/architecture/INDEX.md`（SSOT v8.3）。冲突以设计与 SSOT 为准；发现规格缺口走 P4 变更控制。

## 一、使用说明（何时用哪块）

- P1 块：需求启动/阶段启动对齐时用；P2 块：领单实施时用；P3 块：阶段验收时用；P4 块：方案偏差随时插入；P5 块：需求全覆盖终验收口用。
- 使用纪律：整块拷贝使用，不改判据语义；设计原文优先，禁凭记忆复述规格；全量测试一律 `scripts/run_full_suite.py` 单发。

## 二、提示词块（整块拷贝使用）

### P1 阶段启动（正向对齐）

```text
【ad-tooling-asr-optimization · P1 对齐】
读 .planning/requirements/ad-tooling-asr-optimization/ 三配套（设计方案 v1.1 + 本模板 + 总控 v1.1）与工单队列；读 .planning/execution_status.md 现势。
确认：本阶段工单 ↔ 设计方案验收列逐条对齐（零遗漏零弱化）；工单三要素齐；已拍板项不重复询问；待拍板项已列。
产出：阶段对齐结论 + 门-P1 判定记录落 .planning/stages/ad-tooling-asr-optimization/<stage>/。
禁止：绕过 glue/run.py 的命令；把具体目标 IP/域名写进策略/配置/测试。
```

### P2 阶段实施（规格驱动）

```text
【ad-tooling-asr-optimization · P2 实施 <工单号>】
唯一规格：设计方案 §<章节> + 工单三要素；分支 auto/<日期>-<工单号> 自最新 main 拉出。
执行：TDD 红→绿两笔提交（先 tests/ 载体红，再实现绿）；门-T 判据逐条自证；共享文件先登记占用。
完成判据：门-T 全过（机械面以 CI 四 job 为准）+ 证据/门禁记录落点 + PR 含工单号。
```

### P3 阶段验收（反向对齐 · 单阶段）

```text
【ad-tooling-asr-optimization · P3 验收 <阶段>】
对照设计方案验收列与工单 done_when 逐条勾稽（判据→证据/命令输出/文件行号）；双轴评审（Standards=SSOT 章节 / Spec=设计方案章节）；全量单发 EXIT 0 + 四命令 + validate_skill glob 绿；未测/风险显式列。
产出：门-P3 判定记录 + execution_status.md / execution_log.jsonl 回写（单写者）。
```

### P4 方案偏差处理（变更控制 · 随时可插入）

```text
【ad-tooling-asr-optimization · P4 偏差】
偏差点：<现象 + 设计条款>。判定：方案缺口 / 实现缺陷 / 环境约束。
方案缺口 → 冻结偏差点 → AskUserQuestion 拍板（R1）→ 设计方案升版 v1.x → 联动更新模板/总控/工单队列 → 回对受影响工单。
架构语义超出预判 → 先走 chapters/00 §0.4 变更控制（SSOT 升版三处一致）再继续。
```

### P5 全覆盖终验（设计 → 实施全量审计 · 需求收口执行一次）

```text
【ad-tooling-asr-optimization · P5 终验】
从设计方案重新推导验收列与 WP 覆盖矩阵完整性（100%）；核验全部 PR 已并入 main、CI 四 job 绿、全量单发 EXIT 0、四命令 + validate_skill glob 绿、凭据 grep 0、零目标硬编码；核验 active_requirement_slug 切换事务合规、效果门待办已登记。
产出：终验判定记录 + 收尾报告（提交号/门结论/覆盖率/遗留/效果门待办）+ 归档（requirement-bootstrap 3.4）或继续挂起待效果门。
```

## 三、《方案-实施覆盖矩阵》（设计方案验收 → 工单）

### 3.1 设计方案 §二/§五/§六 目标与 WP 行

| 设计方案条目 | 工单 | 判据 |
|---|---|---|
| G1 通用性硬口径（§二/§六 WP0） | ADS-00 | SKILL 策略节含「目标无关·实例由 ROE T1 注入·禁止硬编码目标」+ 合规断言绿 |
| G2 高收益能力上线（§六 WP1） | ADS-01a → ADS-01b | 新旗标/新场景卡经 `glue/run.py` 路由可解析；TDD 红→绿；精确集合断言同步 |
| G3 mitm6（§六 WP2） | ADS-04 | 安装版本/许可证（GPL-2.0）登记 + lock 决策（拍板后）+ 证据留档 |
| G3 kerbrute（§六 WP3） | ADS-05 | Releases 二进制来源/校验和/Apache-2.0 登记 + 证据留档 |
| G4 漂移回填与锚点（§六 WP4） | ADS-02 | lock 地址 18.19→18.129 口径回填 + machine-id/ED25519 锚点入档；测试绿 |
| G5 预算配额（§六 WP5） | ADS-03 | 模板条款拍板成文 + `roe_check.py` + `tests/test_roe_*.py` 绿 |
| G6 速度/预算纪律（§四） | ADS-00 / ADS-01b | 策略节规则在位 + 验收项写明 |
| G7 证据链闭环（§七） | 全部 | 每 WP 门禁记录 + 证据留档；效果门事件触发待办登记 |
| 全流程衔接口径（§7.5 数据收集→证据→报告呈现→取证复现） | EF-01 + 全 WP | 采集/呈现/复现全部复用既有通道（normalize_text_output→JSONL→evidence 包；`rebuild_summary_and_report` V4 权威呈现；哈希链 + 锚点 + 复现命令清单）；配额核验 = 报告统计软闸 |
| 安全与数据完整（§七.3） | 全部 | 凭据 grep 0；四命令；全量单发；不改写共享账本 |
| 架构语义面预判（§八） | 全部 | 无超预判；如有 → R1 改判记录 |

### 3.2 记录

- 2026-12-30 v1.0：随设计方案 v1.0 落盘；覆盖矩阵 P1 时点初版（实施后逐行回填证据列，同名追加）。

## 四、技能映射表（调用方式与真实路由一致）

| 阶段/动作 | 技能 | 触发/调用 | 产物 |
|---|---|---|---|
| 全流程编排 | dev-workflow | 「按 dev-workflow 执行」/ 必开 | 分支/PR/门禁/账本 |
| 需求立项与归档 | requirement-bootstrap | P1 联动 / 「按 requirement-bootstrap 实例化」 | 三配套/slug 置位/归档 |
| 扩展落位（WP1/WP2） | skill-onboarding | dev-workflow P2 扩展类工单 | 分级/命名/三件登记/索引回填 |
| 触 docs/** 变更 | arch-ssot-governance | 必核 / dev-workflow 联动 | 三命令 + 四段闭环 |
| ROE 模板条款（WP5） | roe-authoring | 「按 roe-authoring 起草 ROE」 | 模板修订 + `roe_check.py` + 重确认 |
| 白班批次/交接 | day-shift-ops | 白班 | G1–G7 交接检查 |
| 夜跑验收 | night-relay-ops | 夜验 | preflight G5 / 收口纪律 |
| 外部增强（许可证/发布核验） | research / verify-this | 显式点名、一次一份 | 许可证/校验和证据（标注用途，禁复制进仓库） |

## 五、配套关系与升版联动

- 三配套 = 设计方案（`ad_tooling_asr_optimization_design.md`）+ 本模板 + 总控（`automated_execution_master_control.md`）+ 工单队列（`item_list_and_tickets.md`）。
- 设计方案升版：总控头部版本 + 状态机工单映射 + 本模板矩阵 + 工单队列同事务联动（详见总控 §十一）。
- 涉架构语义：先走 `chapters/00 §0.4` 变更控制（SSOT 升版三处一致）再回写本层。
- 2026-12-30 v1.1：随设计方案 v1.1 同步升版引用；覆盖矩阵含 §7.5 全流程衔接口径行；详见设计方案 §十二 v1.1 记录。
