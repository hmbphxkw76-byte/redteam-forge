# dev-workflow 版本历史（CHANGELOG · append-only）

> 地位：dev-workflow 技能版本历史唯一记录（2026-12-25 v1.11 自 SKILL.md 记录节迁入——导航体行数上限只管导航内容，历史属 reference 层无上限）。纪律：只追加不改写既有行；SKILL.md 内禁再展开历史（单一出处 = 本文件）。

- 2026-12-19 v1.0 创建：技能落点 `.planning/skills/dev-workflow/`；建立 `.planning/` 新产出子目录骨架（01-specs-orchestration / 02-state / 03-stages / 04-topics / 99-归档），现行文件与 ci.yml/引用保持不动。
- 2026-12-19 v1.1：核心执行调度模块新增 R-01 自主决策闭环 + R-02 多 Agent 动态并发；参数落 `execution_policy.yaml`，执行日志落 `.planning/02-state/execution-log/execution_log.jsonl`；原有执行循环与门判据不变。
- 2026-12-19 v1.2：最佳实践对齐（交付物见 `.planning/04-topics/dev-workflow-alignment/`）——参数/日志字段单一出处（YAML schema_version 2）、新增 references 与验证脚本、规则补完成判据、补调用方式与 version 元数据；原 7 步循环/门判据/红线/落点/技能链全部保留。
- 2026-12-19 v1.3：§五 增补多需求子目录命名与归属规则（一仓库一套顶层、`<需求 slug>` 子目录、归属去重、状态/日志共写）；验证脚本增 S-09 断言。
- 2026-12-19 v1.4（ARCH-SSOT-001 P3）：权威输入迁移（方案 → `docs/architecture/INDEX.md` SSOT v7.0，§ 号冻结；模板/总控 → 需求级 v1.1/v1.2）；§三 增 3.5 文档联动门（R-03 半自动：`references/linkage-map.md` + `execution_policy.yaml` schema v3，人工确认后写入）；§五 根级清单同步归档事实；续跑指令改"继续执行 LLM 安全优化总控"。
- 2026-12-20 v1.5（.planning 四层结构收编）：§五 落点表与多需求规则改四层骨架（requirements / stages / archive / 根级数据文件）；入口指针改指需求总控 §〇 与 §九 9.7（两独立文件已并入并删除）；权威输入路径迁 `requirements/llm-security-optimization/`。
- 2026-12-20 v1.6（治理技能去重与接线 · 决策 60）：删除 5 个重复薄壳技能（门禁/资产接入/证据审计/P4 变更/状态维护薄壳）；§三.1 七步内联吸收被删职责（门-T 机械面 CI 四 job、扩展类工单按 AGENTS.md 扩展规则 + SSOT §3.2/§3.4/§3.6/§7.3、门-P3 含真实证据包审计）；§五 门禁记录改引总控 §二 模板；§六 补治理维护 framework-review + 唯一编排入口；治理技能仅剩 dev-workflow + framework-review。
- 2026-12-20 v1.7（双层分工 + 完成声明纪律 · 工作方式约定）：§三 增补外层主控/内层子代理分工与完成声明三件套（判据勾稽/未测清单/独立复核 + P5 矩阵完整性复核）；不新增规则 ID 与参数，门判据/schema/断言不变。
- 2026-12-25 v1.8（T7 挂载 · PDL-N6）：§三.1 步骤 7 追加 P5 闭环后 `--archive` 归档提示（挂载点 P1 §5.4）；零规则/参数/断言变化。
- 2026-12-25 v1.9（R-03 写入后验证接线 · 用户确认；同日因并发分支切换丢失工作树修改，本版随重放恢复）：§3.5 写入后校验升级为调用 `.planning/skills/arch-ssot-governance/`（三命令 + 漂移修复 + 自校验；分工 = linkage-map 前置 / governance 后置），完成判据同步；权威输入表补自校验行；linkage-map §二 append 第 3 技能登记行（其 v1.5/v1.6）。既有门结构/人工确认点零改动。
- 2026-12-25 v1.10（防漂移规则接线 · 用户确认）：R-01 生效范围行扩展 unified-format §8.1 反思三问开工门（方案锚点/漂移风险/任务边界，任一不过即停；R-01 判据 1 = 问题 1 硬检查，arch-ssot-governance references/unified-format.md 为规则单一出处）。
- 2026-12-25 v1.11（导航体/历史分层 · 用户确认上限优化）：记录节自 SKILL.md 迁入本文件（append-only 无上限）；SKILL.md 记录节改一行指针；validate_skill.py F-08 改查本文件版本链、S-08 补本文件在位断言；导航体 ≤120 上限保留（只管导航内容）。
- 2026-12-28 v1.12（R-03 登记覆盖度门 · 决策 182 · 用户「全部按 必优」拍板）：validate_skill.py 28→30 断言——F-09b（skills/ 目录集 ⊆ linkage-map §二 登记集）+ F-09c（skills/ 目录集 ⊆ README §7.1 现役技能表 + 版本列与 frontmatter 一致）；linkage-map v1.7 同批（§一 append 3 行 + §二 append 5 技能 + 复合行拆分）；审计先例 = 5 技能未入册 + 2 版本漂移实弹拦截（红笔 ed43502）。
- 2026-12-31 v1.14（切分支新鲜度门 · OB-3 · 晨报观察项③机械化 · 用户 16:2x 指令「全部执行」授权）：§三 步骤 3 领单增**切分支新鲜度门**——切分支必须单链执行 `git fetch origin && git checkout -b <branch> origin/main`（禁分离两步：fetch 后 origin/main 引用随时再移动），切出后闭环校验 `git fetch origin && git rev-parse HEAD origin/main` 两值相等，不等即删分支重切（零成本重试优于半成品返工）；完成判据增 HEAD==origin/main 实测相等。实录 = 1231 15:4x AB-20 分支基于陈旧 origin/main 引用开工（fetch 后 main 前移）→ 账本/队列重置重放零损失；同日 17:0x OB-3 开工再犯（checkout Aborting）由 stash→pull→重建恢复——两实证同根因晋升纪律。版本联动 v1.13→v1.14 + wake-words 入口同步；SKILL.md 记录节保持指针-only（≤120 上限）。
- 2027-01-02（纠错回写闭环 · L2 轻量 · 未 bump 版本）：§三 步骤 5 验收与回写增**交接物验真（8.4 节薄指针）**——结论性交接物对照原始证据验真、错误结论标记与阻断、禁静默自修；载体 = unified-format 8.4 节 + ops-improvement-loop 决策表；validate_skill.py 增 F-09d 接线断言；既有状态机零改动（热路径豁免）。
- 2027-01-02（确证行与反虚假闭环 · L2 轻量 · 未 bump 版本）：3.1 步骤 5 验收与回写增**确证行收口（8.5 节薄指针）**——完成声明须附 CERT 确证行集合（V|X|P 三态 + 证据指针）与独立复核，禁裸「已完成」；载体 = unified-format 8.5 节；validate_skill.py 增 F-09e 接线断言；既有状态机零改动（热路径豁免）。
