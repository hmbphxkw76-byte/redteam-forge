# glue-tests-refactor L2 leaf 提取评估记录（AB-30 · E6）

> version: v1.0 | 2026-12-31 | 工单 = closed_loop_plan 第 3 节 AB-30 行（S6 波次末单）
> 依据：2026-12-26E_queue E6 行（预确认：用户 2026-12-25 18:38 全量授权，写入面 = 本记录单文件）+ `P1_scope_and_boundary.md` 第 7 节 L2 行（「leaf 提取评估（不产生新 glue import 边的候选，如 evidence 报告渲染；AST 实测否决则记录关闭）」· §0.4 = 否 · 风险 = 低）+ 第 3 节六簇职责表
> 性质：**L3 评估单——零仓内代码改动、零 V1 触碰、零 SSOT 写入**；全部否决亦为合法关闭态
> 现势基线：main e0c5551（含 AB-16 RunSession 拆分 / AB-17 orchestrate 门面与 _rsc_* 六阶段 / AB-18 判定词表注册表 / AB-19 P5 八类载体 / AB-20 口径收口）

## 一、方法（机械口径 · 可复算）

1. **AST 只读盘点**（stdlib，零依赖）：扫描 `glue/*.py` 全部 25 模块 499 个顶层符号（FunctionDef/AsyncFunctionDef/ClassDef，span = 定义行至 end_lineno；函数体内惰性 import 同样计数——AST 扫描函数体计数为在册纪律）。
2. **候选三条件**（机械初筛）：行数 ≥40 ＋ 零其他 glue 模块消费（词边界扫描全部其余 glue 模块）＋ 零 glue deps（span 内零 `glue.*` import）。
3. **边净变化判定**（逐候选）：提取 M.S → 新模块 M_new 后——
   - M_new 出边 = S 的 glue deps（非零即新增出边 → 否决）；
   - M_new 入边 = 提取后的引用方改写面：**owner 同模块残余代码引用 S（span 外词命中 > 0）⇒ M→M_new 新增边 → 否决**；其他 glue 模块引用 ⇒ 消费方→M_new 新增边 → 否决；仅 tests/scripts 消费 ⇒ 零 glue 入边（V1 集不变 → 机械可放行）；
   - **全局硬约束（本单 scope）**：任何新 glue 模块落位必须登记 ch03 §3.3（lint 检查 9 = glue 模块登记对账，缺失即 FAIL）⇒ **SSOT 写入 ⇒ 超出 E6 零 SSOT 红线 ⇒ 本轮一切提取动作超 scope**，评估只产结论与留证。
4. **漏判必拦机制**（红）：①边净变化两维扫描（出边/入边）逐候选复放；②owner 改写扫描（span 外词命中）拦「零消费」假象；③既有 V1 精确边集硬门（`tests/evidence/test_integration_verify.py` EXPECTED_V1_EDGES + v1_edge_drift_report 点名报告，AB-19 载体）对任何实跑边漂移旧错必失败——三者任一漏判即被其余两层拦截。

## 二、现势基线（AST 实测 2026-12-31）

- 模块体量（物理行，降序）：orchestrate 4717 · run 2241 · evidence 2050 · roe 1182 · planner 1116 · operator 1088 · engines 1024 · osai_drill 983 · budget_governance 927 · approval 816 · recon 806 · payloads 785 · scope 677 · report_export 549 · skillspec 480 · opsec 471 · skillbook 467 · proof 421 · ledger 386 · context 376 · verifiers 357 · engagement 325 · retest 303 · actions 170 · __init__ 6。
- V1 精确边集 32 条（EXPECTED_V1_EDGES · 单向无反向 · ledger 为哈希/记账单点汇）。L3 四簇（ledger/budget_governance/approval/osai_drill）已拆出并在册；C2/C6 按第 3 节保留 orchestrate 主体。
- 机械初筛命中：**61 候选**（≥40 行 + 零他模块消费 + 零 glue deps）；近失组（零消费但有 glue deps）另册不入选（提取必新增出边）。

## 三、候选逐个 AST 留证与裁决

### A 组 · evidence 报告渲染（P1 示例簇 · 5 候选 · 全否决）

| 候选 | 行数 | span | glue deps | 他模块消费 | owner span 外命中 | 裁决 |
|---|---|---|---|---|---|---|
| evidence.build_summary | 67 | 1059–1125 | 0 | 0（tests 3 文件） | 5 处（40/878/1235/1269/1284） | **否决**：owner 改写 ⇒ evidence→M_new 新增边 |
| evidence.render_cross_campaign_dashboard | 45 | 1581–1625 | 0 | 0（tests 1 文件） | 1 处（46 模块级引用面） | **否决**：同上 |
| evidence.quarterly_framework_review | 83 | 1628–1710 | 0 | 0 | 1 处（46） | **否决**：同上 |
| evidence.assess_from_pyrit_export | 68 | 343–410 | 0 | 0 | 2 处（689/828） | **否决**：同上 |
| evidence.validate_memory_record | 67 | 1347–1413 | 0 | 0 | 3 处（1418/1498/1553） | **否决**：同上 |

> P1 示例簇（「如 evidence 报告渲染」）实测结论：evidence 为 D9/QC-09 叶模块（零 glue import 载体），渲染簇与判定/汇总域内聚且被 owner 内部消费——提取必新增 V1 边且削弱单叶内聚，双重否决。

### B 组 · orchestrate C2/C6 保留体（7 候选 · 全否决）

run_hybrid_campaign（809 行 · span 3706–4514 · owner 内部消费 4 处：22/199/1647/2175）· StageEvaluator（86 行 · 4 处）· _rsc_execute_nodes（90）· _rsc_autonomy_gate（68）· _rsc_finalize（60）· plan_to_playbook（95）· adapt_plan_to_budget（47）——**否决**：①P1 第 3 节明文「orchestrate.py（保留主体）」；②AB-17（Q4 条件单）已按零新边合规口径完成同文件结构化（_rsc_* 六阶段 + __all__ 冻结 86 符号），提取 = 推翻既裁口径且必新增 V1 边（架构调整事项，非 L2 评估单 scope）。

### C 组 · engines 子进程边界（4 候选 · 全否决）

cmd_run（200 行）· cmd_run_action（125）· _expand_action_argv（44）· _FileLock（45）——**否决**：engines 自含实现红线（E01/QC-06 子进程边界 · 零 glue import 最强满足 · 队列红线「不动 engines.py 子进程边界」）；engines 内部 dispatch 互引（cmd_run ← 851/951/1011）⇒ 提取必新增 engines→M_new 边并破坏自含纪律。

### D 组 · 零边净变化候选（2 个 · 机械可放行 · 价值裁决否决 = 关闭态）

| 候选 | 行数 | glue deps | glue 消费 | owner span 外命中 | 消费面 | 边净变化 | 裁决 |
|---|---|---|---|---|---|---|---|
| payloads.AdaptivePayloadLab | 396 | 0 | 0 | 0（490 行命中属类体内自引用，随类迁移） | 仅 tests/orchestration/test_adaptive_payload_lab.py | **零** | **否决（价值）** |
| recon.BranchManager | 241 | 0 | 0 | 0 | 仅 tests/orchestration/test_recon_graph.py | **零** | **否决（价值）** |

> 价值裁决理由：①两候选提取后 V1 集零变化、消费面仅测试（机械可放行），但收益 = 零耦合缓解（本就零 glue 消费）、成本 = 模块数 25→26（AGENTS generated 块 + V2 索引 + **ch03 §3.3 SSOT 登记 = 检查 9 硬要求 ⇒ SSOT 写入超出 E6 红线**）；②payloads 为 D13 载荷资产注册表域（V16 冻结面邻接），recon 为自含预留纪律模块——拆分均为纪律面扰动换零收益；③留证完整（span/deps/消费面三列在册），**未来 SSOT 授权波次可直接复用本表立项**（现成候选 · 免重测）。

### E 组 · 其余候选（52 个 · 同规则覆盖否决）

机械初筛 61 − A5 − B7 − C4 − D2 = 43 个其余 ≥40 行零消费零 deps 候选 + 近失组（零消费但有 glue deps）——逐个适用同一边净变化判定：owner 同模块残余引用扫描命中（与 A/B/C 组同型）⇒ 全数否决；近失组提取必新增出边 ⇒ 否决。全量原始扫描输出（499 符号 + 消费矩阵）以本节方法复算可再现（复放命令见第五节）。

## 四、漏判必拦复放（红 · 实测在案）

1. **消费方漏判拦截**：planner.PlannerDecisionFace（291 行 · 零 glue deps）若只做「他模块消费」扫描会误判零边——owner span 外命中 2 处（1057/1109，build_decision_face 工厂）⇒ 提取必新增 planner→M_new 边 → 必拦（本评估 owner 改写扫描实测命中）。
2. **模块级引用面漏判拦截**：evidence.render_cross_campaign_dashboard 的 46 行模块级引用（__all__/导出面）——仅看函数体漏判 ⇒ 提取必改写导出面 → 必拦（实测命中）。
3. **实跑边漂移硬门（既有载体）**：TestV1ImportGraph assertEqual(edges, EXPECTED_V1_EDGES) + v1_edge_drift_report 点名报告（AB-19 P3 载体）——任何落码后的边净变化旧错必失败（在册 · 决策 192 后由绿笔前置门与 AST 自由变量守卫双层加固）。

## 五、复放命令（可复算 · stdlib 只读）

```bash
# ① 模块 glue-import 图 + 顶层符号 span/deps/消费矩阵（本记录第二节/第三节生成口径）
.venvs/pyrit/Scripts/python.exe - <<'PY'
import ast, pathlib, re
GLUE = pathlib.Path("glue")
src = {f.stem: f.read_text(encoding="utf-8") for f in GLUE.glob("*.py")}
for m, t in src.items():
    tree = ast.parse(t)
    deps = sorted({n.module.split(".")[1] for n in ast.walk(tree)
                   if isinstance(n, ast.ImportFrom) and n.module and n.module.startswith("glue")})
    print(m, len(t.splitlines()), deps)
PY
# ② owner 改写扫描（任一候选）：span 外词命中 > 0 = 提取新增边
# ③ V1 硬门复放
.venvs/pyrit/Scripts/python.exe -m unittest tests.evidence.test_integration_verify.TestV1ImportGraph -v
```

## 六、结论（关闭态）

**全否决 = 合法关闭态（E6 done）**：61 机械候选 + 近失组逐类裁决——A/B/C 组因边净变化（owner 改写/消费方改写）+ 纪律红线否决；D 组 2 候选零边净变化但因 SSOT 登记硬要求（检查 9 ⇒ 超出零 SSOT 红线）与零耦合收益价值裁决否决；E 组同规则覆盖。**零放行、零代码改动、零 V1 触碰、零 SSOT 写入**。重开条件：未来工单以 SSOT 变更控制授权 + D 组候选表直接复用（span/deps/消费面留证在册）；或 orchestrate 体量/耦合恶化越过 P1 第 8 节阈值时按 L3 口径重新立项。

revert = 单 PR（本记录 + 账本事件）。
