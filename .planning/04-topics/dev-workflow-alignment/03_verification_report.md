# dev-workflow 技能最佳实践对齐 · 验证报告

> 版本：v1.0｜日期：2026-12-19｜对应设计：`01_design_doc.md`；对应实施：`02_implementation_record.md`
> 验证对象：`.planning/skills/dev-workflow/`（SKILL.md v1.3 + execution_policy.yaml schema_version 2 + references + scripts）

## 一、验证环境与命令

- 解释器：`.venvs/pyrit/Scripts/python.exe`（ADR-004 唯一环境，PyYAML 由该 venv 提供）
- 自动验证命令：

```powershell
.venvs/pyrit/Scripts/python.exe .planning/skills/dev-workflow/scripts/validate_skill.py
```

- 实跑结果：**27/27 PASS，退出码 0**（2026-12-19）
- 附加项目校验（脚本内 S-07 同步执行）：`python scripts/generate_index.py --check` → `V2 CHECK OK`；`.agents/skills/` 目录数 = 20

## 二、功能完整性（F，8 项）

| 用例 | 验证内容 | 预期 | 实跑证据 | 结果 |
|---|---|---|---|---|
| F-01 | frontmatter：name=目录名、version 存在、description 含"做什么+何时用"且 ≤200 字符 | 全满足 | name=dev-workflow，version=1.2，desc_len=116 | PASS |
| F-02 | §3.1 原 7 步齐全且每步含完成判据 | 7 步 + 7 判据 | 7 步齐全=True，完成判据数=7 | PASS |
| F-03 | §3.2 R-01 含生效范围/触发条件/自动放行判据/人工豁免/护栏/完成判据 | 6 项齐全 | 缺=[] | PASS |
| F-04 | §3.3 R-02 含生效范围/触发条件/并发阈值/质量保障/回退/完成判据 | 6 项齐全 | 缺=[] | PASS |
| F-05 | §3.4 日志含落点/字段与事件/用途/完成判据；YAML 16 字段在 schema 文档逐一有定义 | 全满足 | 缺=[]，字段文档覆盖=True（16 字段） | PASS |
| F-06 | 5 个权威输入路径存在；入口指针存在 | 全存在 | 权威路径存在=True，入口指针=True | PASS |
| F-07 | §六 技能链 P1–P5 + diagnosing-bugs | 齐全 | 齐全 | PASS |
| F-08 | 记录含 v1.0 / v1.1 / v1.2 | 齐全 | 齐全 | PASS |

## 三、规范符合性（S，8 项）

| 用例 | 验证内容 | 预期 | 实跑证据 | 结果 |
|---|---|---|---|---|
| S-01 | 阈值单一出处：SKILL.md 无硬编码阈值（80%/2048/默认 2/≤3 等），数值仅在 YAML | 无命中 | 命中=[]；YAML 持有阈值=True | PASS |
| S-02 | 命名一致（目录名=frontmatter name）；位于 `.planning/skills/`；未复制到 `.agents/skills/` | 全满足 | 满足 | PASS |
| S-03 | YAML：schema_version=2；全部键 snake_case；min≤default≤max≤3；复杂度上限≤max；fallback 键齐全；log_format=jsonl；log_fields 非空 | 全满足 | schema_version=2，非 snake_case 键=[] | PASS |
| S-04 | 红线 ≥6 条且含 `glue/run.py`；无 `pyrit_scan`/`garak --`/`promptfoo run` 直连命令 | 满足 | 红线条数=6，直连命令命中=[] | PASS |
| S-05 | 引用章节锚点在方案/总控/模板中可定位（§0.2/§0.4/§4.3/§7.1/§7.3/§9；总控 §一/§二/§三/§四/§七/§九 9.2–9.4；模板 §三/§四/P2-5） | 无缺失 | 缺失章节锚点=[] | PASS |
| S-06 | references/scripts/日志目录/交付物目录齐全；入口指针一致（新会话启动提示词 ↔ SKILL.md） | 齐全一致 | 齐全一致 | PASS |
| S-07 | 项目校验：V2 索引一致；`.agents/skills/` 仍为 20 个 | rc=0 且 20 | V2 rc=0，数量=20 | PASS |
| S-08 | 渐进披露：SKILL.md ≤120 行；references 无孤儿；references/scripts 均被 SKILL.md 引用 | 满足 | 行数=120，孤儿=[] | PASS |
| S-09 | 多需求子目录命名与归属规则：§五 含多需求归属/一仓库一套顶层/`<需求 slug>`/归属去重/状态日志共写/独立项目边界；四类类型目录子目录 slug 合规；顶层目录仅限约定集合 | 规则齐全且目录合规 | 多需求规则缺失=[]，不合规 slug=[]，非约定顶层目录=[] | PASS |

## 四、场景适配性（C，10 项确定性模拟）

> 模拟逻辑与 `execution_policy.yaml` 同源（读取实际配置值计算），验证规则在典型场景下的输出与回退行为。

| 用例 | 场景 | 预期 | 实跑输出 | 结果 |
|---|---|---|---|---|
| C-01 | 仅 1 个可领工单 | 不触发并发，串行 1 | `not_triggered, agents=1` | PASS |
| C-02 | 3 个低复杂度工单，负载正常 | 并发 3 | `success, agents=3` | PASS |
| C-03 | 3 个中复杂度工单，负载正常 | 并发 2 | `success, agents=2` | PASS |
| C-04 | 3 个高复杂度工单，负载正常 | 并发 1 | `success, agents=1` | PASS |
| C-05 | CPU 90% 超过护栏 | 剩余工单排队 | `queue_remaining, agents=0` | PASS |
| C-06 | 负载不可测 | 取 default_agents | `success, agents=2` | PASS |
| C-07 | 配置缺失/非法 | 回退串行单 Agent | `serial_fallback, agents=1` | PASS |
| C-08 | R-01 四判据全真且无豁免项 | 自动决策 | `auto` | PASS |
| C-09 | R-01 涉及方案语义变更 | 转《待拍板队列》 | `enqueue_pending_decision` | PASS |
| C-10 | 共享文件冲突 | 冻结升级 + 剩余转串行 | `escalate:shared_file_conflict`（conflict_policy=freeze_ticket_and_escalate，on_conflict=serial_remaining） | PASS |

## 五、核心验收指标达成

| # | 验收指标 | 目标 | 实际 | 达成 |
|---|---|---|---|---|
| 1 | 对齐项关闭率 | 12/12 = 100% | 12/12 | 是 |
| 2 | 验证用例通过率 | 27/27 = 100% | 27/27（F8 + S9 + C10） | 是 |
| 3 | 原有核心功能保留项 | 6/6 | 6/6（见实施记录 §三） | 是 |
| 4 | 项目校验 | V2 绿 + `.agents/skills/` = 20 | V2 rc=0 + 20 | 是 |
| 5 | 可追溯三元组覆盖率 | 100% | 12/12 对齐项均映射到改动位置与验证用例 | 是 |

## 六、验证结论

- 全部对齐项（A-01~A-12）已落地并通过对应验证用例，无遗漏、无偏差。
- 自动验证可复跑：命令退出码 0 即通过；失败时逐条输出 FAIL 明细。
- 遗留风险：无阻断项。后续真实执行阶段产生 `execution_log.jsonl` 后，可按 `references/execution-log-schema.md` §五 指标进行阈值调优（只改 YAML，不改 SKILL.md 流程）。
