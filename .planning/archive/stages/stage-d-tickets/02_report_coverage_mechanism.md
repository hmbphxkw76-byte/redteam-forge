# D02: 报告框架覆盖行机制（事件承载 + manual 附证标注 + 覆盖注册契约）

**What to build:** §9 D 行判据的机制地基——报告"框架覆盖"段渲染链路：run.py 执行期解析 rules/framework-mapping.yaml 中**场景→框架覆盖注册**新段（本单定契约：段结构/键名 snake_case/条目字段 = 框架 id + skill 归属 + evidence_mode），解析结果作为事件入链（append 经 evidence.eventlog 边写边链既有路径）；build_summary 消化该事件产出 summary.framework_coverage 段；render_report 渲染"框架覆盖"段——每条含框架 id/skill 归属，`evidence_mode: manual` 条目渲染"人工执行、证据人工附证"标注（§3.2 原文口径）；无覆盖注册的场景 = 诚实空段（NOT TESTED 口径类比）。TDD 红→绿；fixtures 承载断言（机制与真实映射数据解耦——真实数据 D03 落位）。

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

**方案依据（章节号）:** §9 D 行判据（"新 skill 在报告中产出对应框架覆盖行（manual 型标注人工附证）"）｜§5.4/§5.5（report 契约——附加性扩展，V5 两列/V8 文件全集不变）｜§4.1/§4.4（fail-closed——解析失败拒跑）｜QC-06（V4 确定性：summary/report = events+result 确定性函数）｜QC-09（evidence.py 纯 stdlib 不解析 YAML——解析在 run.py）｜QC-11 先例（外部输入经事件消化）｜§3.2 manual 附证口径
**生产组件（§7.1 树行）:** `glue/run.py` + `glue/evidence.py`（§3.3 路径 A 既有文件，**无新模块——V1 边集不变**）｜`tests/`（T11 行：fixtures 事件 + 机制断言）
**完成态判据:** V4 重建逐字节一致（含 framework_coverage 段）；V5 两列/V8 文件全集/V12 黄金字段值零回归（附加性扩展）；manual 附证标注 fixture 断言绿；覆盖注册结构契约留档（工单内记录，D03 按契约落数据）；全量 unittest 绿；CI static-checks 绿

实施裁决锚点（P1 自动裁决）：QC-D-02（事件链承载机制 + evidence.py 不读 YAML）、QC-D-03（机制层 manual 标注 / 证据层 R2 回填两层分离）、QC-D-10（覆盖注册结构契约本单定、数据 D03 落）。风险注记：若黄金断言存在全量 dict 等值比较面，按行为规格扩展断言（QC-02 clean-room 口径——§9 D 判据 = 方案行为，非字面冲突）。

- [x] TDD 红：覆盖注册解析→事件→summary 段→报告段全链断言（fixtures 事件先行）
- [x] run.py：场景→框架覆盖注册解析（framework-mapping.yaml 读取——yaml 既有 import）+ fail-closed（注册结构非法即拒）+ 事件入链（复用 evidence.eventlog 边写边链）
- [x] evidence.py：build_summary 消化覆盖事件 → summary.framework_coverage（缺事件 = 空段诚实口径，不造数据）
- [x] render_report："框架覆盖"段渲染 + evidence_mode: manual → "人工执行、证据人工附证"标注
- [x] V4 重建含新段逐字节一致断言 + V5/V8/V12 零回归断言
- [x] 覆盖注册结构契约留档（键名/条目字段/evidence_mode 枚举）供 D03
- [x] 验收：全量 unittest 绿 + CI static-checks 绿（PR 流程并入）

## 覆盖注册结构契约留档（QC-D-10 · 本单定契约，D03 按此落数据）

**段名**：`report_coverage_registry`（framework-mapping.yaml 顶层段；段缺失 = 无注册 → 诚实空段）

```yaml
report_coverage_registry:
  schema_version: 1                # 整数，恒 = 1（R9 迁移口径：递增走 §0.4 变更控制）
  entries:                          # 非空 list；条目 = 场景 → 框架行绑定
    - scenario: <run.py --scenario 精确匹配>   # 非空 str
      frameworks:                   # 非空 list；一场景可绑多框架行（多条目同场景全部入选）
        - framework: <本文件既有顶层段 id>      # R9 snake_case；不在本文件 = fail-closed 拒跑
          skills: [<skill 目录名>]              # 非空 list；小写连字符（发布面目录名，§7.3）
          evidence_mode: automated | manual     # 枚举二值；manual = 人工执行、证据人工附证（§3.2）
```

**语义**：run.py 执行期按 `--scenario` 精确匹配 entries，选中行作 `framework.coverage` 事件入链（scenario + registrations 字段）；evidence.build_summary 消化为 `summary.framework_coverage`（行列表，缺事件 = 空段）；render_report 渲染"框架覆盖"段——每行 = 框架 id | skills | evidence_mode，manual 行附"（人工执行、证据人工附证）"标注。无匹配/无注册 = 诚实空段（"无覆盖注册"行，NOT TESTED 口径类比）。

**fail-closed 面**（全部 → RunError `coverage_registry_invalid` / `coverage_registry_unknown_framework`）：段非 dict / 键集不精确（含未知键）/ schema_version ≠ 1 / entries 非列表或空 / 条目键集不精确 / scenario 空 / frameworks 非列表或空 / 行键集不精确 / framework 非 snake_case 或不在本文件 / skills 空或含非法名 / evidence_mode 越枚举。解析位置 = scope 校验与授权范围核对之后、载荷解析之前（scope 校验先于一切，Spec #5 先例）；dry-run 亦消费。
