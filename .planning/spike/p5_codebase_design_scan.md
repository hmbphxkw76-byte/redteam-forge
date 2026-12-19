# P5 深化扫描报告（codebase-design 原文 · 2026-12-19）

> 触发：模板 P5 第 5 步（deep module 设计共享词汇：接口/深化机会/接缝/可测性）。
> 输入：阶段 A–F 全部 judgement 延后工程项 + F 阶段改动（固定点 7975ec4）。
> 口径：架构改进项 → P4 或改进清单，**不阻塞 G7 判定**（模板 P5 第 5 步字面）。
> 词汇严格遵循 codebase-design.md：Module / Interface / Seam / Adapter / Depth / Leverage / Locality。

## 方法（原文原则）

- **Depth** = 接口背后的行为量 ÷ 调用者需学的接口量；深模块 = 小接口 + 大实现。
- **The deletion test**：删除模块看复杂度是否消失（pass-through）或在 N 调用点重现（在岗）。
- **The interface is the test surface**：调用者与测试跨同一 seam。
- **One adapter = hypothetical seam；Two adapters = real seam**：无实际变化不引入 seam。
- **Locality**：变更/缺陷/知识/验证集中一处（fix once, fixed everywhere）。

## 扫描结论（按 G7 影响分类）

扫描覆盖各阶段登记的 20+ judgement 项。**无一项构成 G7 必过缺口**（均为可测性/局部性优化，非行为缺口）；全部归类为"改进清单（不阻塞）"，无需 P4 方案级变更。

### 类别 A — Locality 缺口（知识分散，fix-once 未兑现）｜改进清单

| # |  judgement 项（来源阶段） | 深模块诊断 | 建议（不阻塞） |
|---|---|---|---|
| A1 | E 阶段 record 契约常量 + RUN_ID 校验器三处同源复制（决策 41 judgement ①） | 同一 Interface 不变量（record 形状/run_id 格式）分散 3 Module 实现 → **Locality 缺口**；QC-E-06 零 import 边为设计约束（V1 最强满足），复制是代价而非疏漏 | 维持现状（零 import 边 > 局部性）；若未来增第 4 处引用，提取为无依赖常量模块（新 seam 须两 adapter 实证） |
| A2 | C 阶段重复形状 ×3 / reason 字符串编码 / env_locks 缓存吞 repo_root（决策 27 judgement） | 重复形状 = **Data Clumps**；env_locks 缓存参数吞没 = Interface 隐含约束未显式化 → 可测性风险 | 已在 PR#15 补救 env_locks 导入期绑定缝；剩余重复形状登记改进清单 |
| A3 | D 阶段测试 helper 双份定义 / 错误码字面量重复与粒度 / strategy 映射维护点 / tearDown 卫生（决策 35 judgement） | 测试 helper 双份 = Interface 重复定义；错误码字面量分散 = 契约未单一出处 | 非生产面（tests/）；helper 提取可提升 Leverage（一处改 N 测试受益），延后 |
| A4 | F 阶段三框架集合重复（已补救为常量 TECHNIQUE_FIVE_FRAMEWORK_ROWS） | 已兑现 Locality（单一常量） | ✅ 本阶段已补救 |
| A5 | F 阶段 G3/G7 状态信号偏乐观（"已落实"注记含"待回填"） | 文档 Interface 的"状态"语义混合（已落实 vs 待回填） | 已用注记限定（"自动化面全绿；G3 待回填 = P5 前置"）；语义分层清晰，保留 |

### 类别 B — Interface 语义未显式化（注释承载契约）｜改进清单

| # | judgement 项 | 深模块诊断 | 建议 |
|---|---|---|---|
| B1 | E 阶段 engines.yaml scenarios 空列表双语义靠注释区分（决策 41 judgement ②） | Interface 用 `[]` 同时表达"未配置"与"全匹配"两种语义，靠注释区分 → **接口隐含约束**（调用者须读注释才能正确使用） |  schema v3 可引入显式 `scopes: all\|none` 字段；当前 v2 冻结 + 注释在册 + 单测锚定，不触发变更 |
| B2 | E 阶段 ENGINE_OUTPUT_ASSESSORS 仅 mcp_harness（ad_system 无适配器现不可达，scenarios 空）（决策 41 judgement ③） | **One adapter 阶段**（mcp_harness 一个 adapter）→ 按原文"Two adapters = real seam"，当前 adapter 抽象为未来接缝预埋，非冗余 | 保留；ad_system 若接入真实路径再评估第二 adapter（R2-E-1 触发时） |
| B3 | E 阶段 engines.yaml v2 新增键 harness_script/scenario_tools 超 QC-E-07 迁移声明字面（决策 41 Spec judgement） | Interface 扩展有机制依据（QC-E-04/05 工单交付面），声明字面与实际字段集张力 = 文档滞后 | 口径澄清在档；不改机制 |
| B4 | F 阶段 required_status_checks 仅 static 必检 vs CI 三 job 全绿（决策 44 硬违规①裁决） | 分支保护 Interface（最低线）与 auto-merge 实际门禁（三 job 全绿）为**两个 seam**：GitHub 保护规则层 + Actions 层 | 非矛盾；P5 记录口径澄清（已在决策 44 在档） |

### 类别 C — Adapter / Seam 设计正确（无需改进）

- **glue/engines.py 子进程边界零 import 边**（V1，QC-E-06）：run.py 经 argv spawn `python -m glue.engines` → engines.py 是满足 CLI Interface 的 Adapter，seam 位于进程边界；删除测试：删除则路径 B 消失，复杂度不重现于调用点 → **深模块在岗**。
- **evidence.py 纯 stdlib 判定域**（ADR-001 v3）：小接口（build_summary/verify_chain/rebuild）+ 大实现（Wilson 四态/哈希链/黄金适配）→ **深模块典范**，V4/V12 测试跨同一 seam。
- **payloads.py 纯函数叶子**（D13）：render/verify 小接口 + 六哈希/StrictUndefined/残留即拒大实现 → **深模块在岗**。
- **ci.yml 三 job needs 顺序链**（F01）：每 job 独立 checkout 是 Adapter 隔离，seam 在 Actions job 边界；快速失败 = Leverage（一处失败跳过后续）。

## 汇总

- **G7 必过缺口 = 0**（全部 judgement 为优化项，非行为缺口）。
- **P4 方案级变更 = 0**（无方案原文冲突；B1 schema v3 为未来演进建议，当前不触发）。
- **改进清单 = 10 项**（A1–A5 局部性 + B1–B4 接口语义），全部登记为未来工程优化，不阻塞 P5 全绿声明。
- **本阶段已兑现的深化**（F 阶段 judgement 补救）：三框架集合常量提取（A4 ✅）+ 测试命名精确化 + SKILL 版本字面单一出处化。

依据：codebase-design.md 原文（Depth/Leverage/Locality/Seam/Adapter/deletion test/two-adapter rule）+ 模板 P5 第 5 步 + 决策 27/35/41/44 judgement 登记。
