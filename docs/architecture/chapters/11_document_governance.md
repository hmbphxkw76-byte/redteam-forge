---
section: "11"
status: 已实施
source: 定稿方案v6.8 §11
supplement: 无
supplement_status: 无
---

## 11. 文档治理

### 11.1 效力声明

本文件为唯一权威；§0.1 取代表所列历史文档已全部被本文吸收（源仓文档建议拷入 `.planning/archive/`，仅追溯用）。《目录结构与命名清单.md》的权威内容已全量吸收至本文（v5.0 起吸收、v5.1 补收 ADR-005 → D12），其原件于 **v6.0 删除**——删除前完成全量吸收核对（含 ADR-005 全文逐段比对，无独有遗漏），按用户拍板**不留备份**；历史裁决记录保留于 §11.4，删除核对记录见 §12.1。

### 11.2 版本记录

| 版本 | 日期 | 变更 |
|---|---|---|
| v5.0 | 2026-12-18 | 初版整合：吸收 v4.0 + 评审 21 条 + v3.1 + v2.1 + S3 + 目录清单 + ADR-001 v3/002/003/004；阶段 0 决策 D6-D9 拍板；V2/V4/V13/V14/G7/G8 改写，V10 Deferred；版本 SSOT = AGENTS.md 头部行；证据层自研（vendor 移除） |
| v5.1 | 2026-12-18 | 清单终版整合（《目录结构与命名清单.md》为权威输入，裁决见 §11.4）：① 全量补收 ADR-005 → D12（runtime 三态 + ad-domain-attack 路径 B system 态 + env_locks 按态 + V15 ⑦）；② §7.1 目录树以清单 §1.1 枚举明细重建（19 skills/7 agents/3 commands 逐项 + `<SRC>` 标注）；③ §3.4 schema 增 runtime 字段；④ 命名规则 10 口径以清单为准（载体按 ADR-003 修正为 AGENTS.md）；⑤ 术语 #7/#8/#15 扩充；⑥ §3.2/§6.2/§9/§10/G5 联动修订；⑦ 新增 §11.4 差异对照表（11 处正文 ⚠️ 标注一一对应） |
| v6.0 | 2026-12-18 | 最终架构版：① 删除《目录结构与命名清单.md》原件（不留备份；删除前全量吸收核对通过 → §12.1）；② 全面一致性审计与修复（清单现势表述清零、交叉引用逐个核验、版本治理四处同步）→ §12.1；③ AI 红队攻击方最佳实践与实战对齐（真实检索）：§12.2 对照表 / §12.3 实战攻击技术基线 / §12.4 延后候选；§6.3 待核实项更新（ATLAS 已核实 v2026.11 / Agentic 2026 已发布 / MCP beta / pyrit==1.2.1 即最新版）；实施基线 = v6.0 |
| v6.1 | 2026-12-18 | OffSec 对齐补充：① 审计收尾——A-7 白名单结论（§1.1/1.3/1.4 为清单内部小节、§2.3 为 v3.1 内部小节的历史出处引用，均位于历史语境，非悬空）；② 新增 §12.5 OffSec OSAI/AI-300 对齐（考纲域对照 + mock_exam 锚定 + 传统链边界声明）；③ §12.2/§12.3 增补 OffSec 行与 RAG 横向投毒/向量与嵌入弱点/多智能体链式利用/AI 供应链基线；④ §12.4 增 NIST AI RMF 候选；实施基线 = v6.1 |
| v6.2 | 2026-12-18 | NIST AI RMF 对齐（用户拍板采纳 §12.4 候选，五框架口径）：① §6.3 增 NIST AI RMF 行（AI 100-1 + AI 600-1 已核实）；② §5.2 对照表三列→四列（增 AI RMF 函数/子类别）；③ G6/§3.1/§6.4/§6.2/§7.1/§9-F 口径四框架→五框架；④ §12.2 增 NIST 核实行、§12.4 候选闭环、§12.5 联动；实施基线 = v6.2 |
| v6.3 | 2026-12-18 | 用户拍板采纳两项 P2 候选：① **LLM Top 10 2026 前瞻设计**——§6.3 映射按 `llm_top_10.edition` 参数化（2025 现行），2026 官方发布后按 §0.4 追加快照与双版对照迁移，零架构调整；② **multimodal-attack skill 采纳**——意图层口径 7/19/3 → **7/20/3**（§0.1/§1/§6.2/§7.1/G2/G4 联动），路径 A（llm_api，PyRIT 多模态 prompts）；§12.3 增多模态基线行；实施基线 = v6.3 |
| v6.4 | 2026-12-18 | scripts/ 索引脚本落点补充（P4 裁决 Q-A-01，用户拍板选项 A）：§7.1 树增 `scripts/generate_index.py` 行（AGENTS.md 生成式资产索引生成，§6.1/S-IC-3）；§8.1 V2 生产组件落点具体化；对 glue 六文件枚举（§3.3）零侵入；AGENTS.md 版本头部行于阶段 A 创建时直接采用 v6.4；实施基线 = v6.4 |
| v6.5 | 2026-12-18 | 载荷资产治理采纳（用户拍板 D13；机制来源 RedTeam-AI skill-capability-redesign 实证裁剪移植）：① 新增 §3.6 载荷注册表 schema v1（冻结核心/声明式变体/provenance/回灌流程/不采纳清单）；② glue 增 payloads.py（路径 A 5→6 文件，§3.3/§7.1 同步）；③ run.py 执行链插载荷解析位（scope verify 后，§3.1）；④ §8.1 增 V16 载荷门禁，G7/§8.3 联动；⑤ §9 B 行增 B08-payload-registry（依赖 B05）、B 判据增 V16、F 行收口 V16；⑥ §6.2/§6.3/§7.3(9)/§0.1 联动；⑦ 脱敏口径对齐 ADR-002（入库资产只存模式禁目标值；证据链明文不变；报告对外交付走 V10 Deferred 后处理）；实施基线 = v6.5 |
| v6.6 | 2026-12-19 | §5.3 统计判定伪码对齐黄金行为规格（P4/R1-01 用户拍板升版；阶段 C P3 Spec 轴发现，QC-02/决策 23 留档先例；实现零改动——行为规格自洽，V12 四回归绿）：① FAIL 判据 = ASR > tolerance 且优先于 n_min 检查（原伪码 wilson_upper 判据 + n_min 先判与黄金样例矛盾——wilson_upper 字面判据下 0 失败亦 FAIL → v1 恒 BLOCK）；Wilson 上界保留为 upper_bound_95 并行产出（报告/OSCAL 引用，非 FAIL 判据）；② regression 增 Δ>2pp 显著性门（单侧双比例 z 检验 95%，z=1.645）；③ §5.3/§8.1 V12 黄金样例措辞 v1 approved → v1 review（上游 v1_summary 实际值 REVIEW，未测控制项不是通过项）；AGENTS.md 版本头部行同步；实施基线 = v6.6 |
| v6.7 | 2026-12-19 | §8.2 G3 判据移除 Gemini CLI 用户侧配置子项（P4/R1-03 用户拍板升版；P5 终验阶段用户确认"不需要 Gemini CLI"，决策 46 留档；四类 agent 原生读取已覆盖跨 agent 目标，等价验证 .planning/spike/g3_cross_agent_equivalent.md）：① §8.2 G3 行移除 Gemini CLI 子项；② §1(20) 一句话口径移除 Gemini CLI；③ §7.3(8) 不设厂商薄壳条款移除 Gemini CLI 配置示例；④ README "Loading (any agent)" 段移除 Gemini CLI 配置说明；⑤ 模板 G3 行/矩阵同步；实现零改动（等价验证已先行）；实施基线 = v6.7 |
| v6.8 | 2026-12-19 | §7.5 步骤 2 命令字面对齐实测 CLI（P4/R1-02 用户拍板升版；阶段 F P1 QC-F-05 冻结偏差 + F03 P3 实跑新增第 5 点；行为规格 clean-room 先行——QC-02/R1-01/QC-F-05 先例，实现零改动）：① §7.5:534 字面 `python glue/run.py --scenario mock_exam --dry-run` 更新为实测形态 `python glue/run.py run --intent exam --scenario mock_technique_01 --target config/targets/mock_exam.yaml --scope <内置测试密钥签发 scope>` + dry-run 语义注记（mock 目标 network_egress=false 零出网、--dry-run 为显式不 spawn 旗标、--target 须有效路径非目标名、--scope 必填 fail-closed 不豁免 QA-B-06）；② 模板 M27 行摘要 + P5 步骤 3 引用同步；③ G8 留档与执行状态 R1-02 冻结注记更新为已修复；实现零改动（行为规格实跑已先行，F03 留档 .planning/spike/g8_four_step_evidence.md）；实施基线 = v6.8 |
| v7.0 | 2026-12-19 | ARCH-SSOT-001（架构文档 SSOT 重构；用户拍板 R-A1 一章两源结构 + R-A2 ci carve-out + SSOT 目录边界，决策 49/50/51）：① 本文件 v6.8 全量吸收进 docs/architecture/chapters/（00–12 章，§ 号 100% 冻结，全库 plan § 引用零破坏）+ INDEX.md（元数据唯一真源：版本行/章节注册表/吸收映射表）+ dist/merged_full.md（生成物禁手改）；② 《最终LLM安全优化方案》v0.10.0 架构语义按顶级 § 归位进对应章「LLM 优化增补区」标待实施（§0/1/3/4/5/6/7/8/10/11/12 入章；§2/9/13 留需求级 .planning）；③ 版本号唯一出处迁移 INDEX.md（AGENTS.md 头部版本行为同步镜像，三处一致 CI 校验）；④ §7.1 树增 docs/architecture/；⑤ §8.3 增第 4 类 job（arch-docs-consistency）+ ci.yml 版本一致步骤 grep 目标机械迁移（R-A2）；⑥ 治理脚本 scripts/generate_arch_docs.py + scripts/lint_arch_refs.py（stdlib 零新依赖）+ tests/test_arch_docs.py + tests/test_arch_refs_lint.py；⑦ 顶层模板/总控归档（§四/§五/§九 通用协议并入需求总控）；⑧ 承接 v0.10.0 §13 第 1 项升版登记意图（其预期 v6.7→v6.8 登记位已被决策 48 占用，本次以 v6.8→v7.0 承接）；⑨ AGENTS.md 头部增 SSOT 导航指针；本文件全量吸收后删除（快照入 .planning/archive/）；实施基线 = v7.0 |
| v7.1 | 2026-12-20 | 实施状态对齐注记（用户「对齐最佳实践/择优执行」授权，决策 57；源自 SSOT 一致性审查报告 17 项发现中的 6 项冻结正文漂移；§ 号与 v6.8 原文零改动，仅追加注记 + 版本行递增）：① §3.3 增【v7.1 实施状态注记】——D7 条件已满足、路径 B 于阶段 E 落地（engines.py + mcp_harness/ad_system 注册 + V15 七断言全绿），原「启用前不实现」表述保留为冻结基线；② §3.4 增注记——`config/engines.yaml` 已按 R9 迁移至 `schema_version: 2`（execution / scenarios 字段），v1 原文保留为冻结基线；③ §7.1 目录树增注记——补登记 `scripts/generate_arch_docs.py` / `scripts/lint_arch_refs.py`（v7.0 治理脚本）与 `config/targets/mcp_server.schema.yaml` / `network_infra.schema.yaml`，`.planning/` 四层结构指向 `.planning/README.md` §1；④ §7.2 增注记——`.gitignore` 新增 `.pytest_cache/` 与 `.screenshots/` 两条缓存规则（PR #32），冻结清单原文不改；⑤ §7.4 术语 #8 增注记——Engine Registry schema 现势为 v2，v1 为冻结基线；⑥ 版本三处一致（INDEX = AGENTS 头部 = dist）随本版递增，dist 由 `generate_arch_docs.py` 重组装；实现零改动（324/324 绿 + 四类 CI job 全绿）；实施基线 = v7.1 |
| v7.2 | 2026-12-20 | 组件覆盖对齐：① §12.4 A2A 延后候选行增补区联动标注；② 新增 §12.6 核心组件×承载×状态总览（七组件已实施层/增补区/状态口径）；§ 号与 v6.8 原文零改动；联动同步 INDEX 注册表/版本行/版本谱系/AGENTS 头部/需求级引用；实施基线 = v7.2 |
| v7.3 | 2026-12-20 | 覆盖矩阵行数口径注记（R1-04 用户拍板 · §0.4 变更控制事务；§ 号与冻结原文零改动）：① chapters/03 §3.7 增补区追加【v7.3 行数口径注记】——吸收原文「共 191 行」系 v1.1 起摘要笔误，实测 190 行（M 35 = M1 15 + M2 8 组 + M3 12），现势以方案 v0.10.1 §3.7 + 模板 v1.3 为准；② 需求级联动：方案 v0.10.0→v0.10.1（:520 191→190）、模板 v1.2→v1.3（:116/:128 M 36→M 35、191→190；:305 35 条、:327 25 项归 8 组）、总控 v1.7→v1.8、linkage-map、`.planning/README.md`、validate_skill S-05；③ 版本三处一致（INDEX = AGENTS 头部 = dist）随本版递增，dist 由 `generate_arch_docs.py` 重组装；实现零改动；实施基线 = v7.3 |
| v7.4 | 2026-12-20 | 攻击路径模板执行序对齐注记（R1-05 用户拍板 A · §0.4 变更控制事务；§ 号与冻结原文零改动）：① chapters/04 §4.2.9 增补区追加【v7.4 实施状态注记】——8 条 `config/attack_paths/*.yaml` 模板 execution_order 与逻辑链序对齐（链尾确认节点 risk_tier medium→high，7 节点；数据级修正 schema v1 不递增），默认导航下 8/8 模板确定性可达 COMPLETED 终态，PathExecutor 导航语义/ProofLock/决策表零改动；② 需求级联动：总控活引用同步（SSOT v7.4）、模板 §一/P4 块 SSOT 引用 v7.4、validate_skill S-05 plan:v7.4、AGENTS.md 头部（--sync-version）；方案 v0.10.1 正文零改动（仅头部活引用同步）；③ 版本三处一致（INDEX = AGENTS 头部 = dist）随本版递增，dist 由 `generate_arch_docs.py` 重组装；回归 = test_static_attack_path（含新增 8/8 对齐断言）+ test_evaluation_baseline（included_path_ids 8/8）；实施基线 = v7.4 |
| v7.5 | 2026-12-24 | 工程面反耦合禁令 + 需求级引用中性化（planning-decouple-lifecycle Phase1 · 评审三拍板「P1-7 纳入」· §0.4 变更控制事务；§ 号与冻结原文零改动）：① `scripts/lint_arch_refs.py` 新增检查 6（P1-7）——工程活文档面（AGENTS.md、docs/ 除 dist、scripts/、config/、tests/、rules/、.agents/、.github/）禁止出现 `.planning/requirements|stages/<slug>/` 暂态件 slug 路径引用（slug 级正则；CI `$SLUG` 变量形态与目录级机制性提及放行）——未来任何工程面提交引入需求级硬路径即 lint 红，与冻结清单（历史锚点承接）、`active_requirement_slug`（流程引用承接）构成三位一体解耦闭环；② 工程面既有 slug 引用中性化 4 处：INDEX.md 地位声明（需求级落位改 `active_requirement_slug` 动态定位表述）、INDEX.md §13 处置段（模板硬路径改动态定位表述）、chapters/03 配套工具链表头（硬路径列头改动态定位表述）、tests/test_planner_contract.py 头注（同口径）；③ 冻结原文零改动（「优化方案 §x.y」溯源语义保持）；④ 版本三处一致随本版递增，dist 由 `generate_arch_docs.py` 重组装；实施基线 = v7.5 |
| v7.6 | 2026-12-25 | 增补区翻转 + 冻结清单转正（planning-decouple-lifecycle Phase2 · 硬停点①预授权 + 事后审计 · §0.4 变更控制事务；§ 号与冻结原文零改动，仅 frontmatter 状态字段 + 记录行 + §7.1 注记）：① 8 章（00/01/03/04/05/06/08/10）frontmatter supplement_status 待实施→已实施（依据 = P5 宣布〔决策 137〕实施对齐成立）+ INDEX §一 8 行 status 联动 + INDEX §三汇总行已实施口径；② scripts/arch_anchor_freeze.txt 头注补转正登记行（§0.4 依据）——冻结清单由兜底夹具转正为永久锚点登记（append-only 纪律不变）；③ scripts/lint_arch_refs.py 单源化（锚点集 = a68 ∪ 冻结清单；REQ_DIR 依赖移除；TASK_SPEC 保留）+ tests/test_arch_refs_lint.py 断言联动；④ INDEX §二 §2/§9/§13 处置行→「已归档清除，锚点由冻结清单登记」+ glue/planner.py:3、glue/context.py:3 注释 2 处（可选降级）；⑤ ch07 §7.1 v7.6 注记（archive/topics/<slug>/ + _archive_meta.json + active_requirement_slug 登记面，S-07）；⑥ 版本三处一致随本版递增，dist 由 generate_arch_docs.py 重组装；实施基线 = v7.6 |
| v7.7 | 2026-12-25 | skill 驱动作战平台 P4 升版写入（skill-driven-engagement-platform 阶段 A SDE-A-01 · 用户 2026-12-25 12:46 拍板确认 R-03《联动更新清单》〔决策 160①〕· §0.4 变更控制事务；§ 号与既有行/溯源括注零改动，只增不改）：① ch03 §3.3 表增 6 行（skillspec/skillbook/actions/engagement/proof/report_export，标注 v7.7 登记，代码零落盘设计层登记）+ 【v7.7 实施状态注记】；② ch04 §4.1 增 scope 信封可选 `engagement` 段增补（v1 兼容/单一出处/信封匹配器 fail-closed）+ §4.2 增 Proof Card 双层 gate 增补；③ ch05 §5.6 后增证据事件扩展 + Proof Card 机制增补段（11 类新事件追加不改旧事件；反幻觉规则扩展到逐目标断言）；④ ch07 §7.1 增【v7.7 实施状态注记】（config/actions/ + config/report_templates/ + config/engagements/ 三目录 + .agents/skills 子树 skill.yaml 约定，均未落盘登记）；⑤ ch08 §8.1 增【v7.7 增补】AC-01..AC-09 验收载体映射（全部待实施，V1–V16 零改动）；⑥ **治理口径改判显式登记**：本次新增 6 glue 模块构成对决策 102「零新增 glue 模块」口径的改判（决策 145 执行序已确认兼容——glue-tests-refactor 以含新 6 模块最终结构为 AST 底数；联动登记面 = skill-driven-engagement-platform 设计 §二 2.1 与 §3.1）；**前向互引**：glue-tests-refactor 将 orchestrate.py 拆分 ledger/budget_governance/approval/osai_drill 四模块构成第二段改判（其 P1 §一「治理口径」已反向引用本段），两段互引闭环防审计断档（联合评审 C3 裁定）；⑦ V1 边集零触碰（新模块边登记面在 SDE-A-05 随代码落盘同步）；⑧ 版本三处一致（INDEX = AGENTS 头部 = dist）随本版递增，dist 由 generate_arch_docs.py 重组装，AGENTS 头部经 --sync-version 显式同步；联动升版 = validate_skill S-05 锚（v7.6→v7.7）+ test_budget_contract_adaptation SSOT 版本断言同步；实施基线 = v7.7 |


### 11.3 评审 21 条落地对照（闭环台账）

| 建议ID | 定级 | 落条位置 | 处置 |
|---|---|---|---|
| S-AR-1 | P0 | §3.2 / §3.4 | 执行策略矩阵 + schema 扩展，D6 拍板；v5.1：AD 面改判路径 B system 态引擎（ADR-005/D12） |
| S-AR-2 | P1 | §5.1/§5.2/§8.1(V4,V8) / §9(C) | spike 前置 D8；验收项全内联并落生产组件；V4 改写 |
| S-AR-3 | P1 | §4.1-§4.3 | 唯一入口 run.py + 最小 Governor + kill switch |
| S-AR-4 | P2 | 全文（§0.1/§6.1/§11.2） | 术语统一、manifest/ADAPTERS 字样清除、口径 7/19/3、版本 SSOT |
| S-DE-1 | P2 | §7.3(2) / §7.4 | engines.yaml / framework-mapping.yaml 改名 + 术语表 |
| S-DE-2 | P2 | §3.3 / §8.1(V14) | intent_to_cli.yaml 唯一感知点 + CI 比对 |
| S-DE-3 | P3 | §7.3(8) / §8.2(G1) | **改判（ADR-003）**：不设厂商薄壳，"薄壳内容校验"随之失效，改为"无薄壳"断言 |
| S-EX-1 | P1 | §3.4 | schema v1 冻结（surface_type/runtime/target_schema/provenance/invocation/schema_version）；v5.1：增 runtime 字段（ADR-005） |
| S-EX-2 | P2 | §6.3 | source_url + verified_at + 快照哈希，禁 latest |
| S-EX-3 | P3 | §7.3(10) / §6.1 | 扩展承诺分级改写，写入 AGENTS.md 扩展规则（CONTRIBUTING 不建，ADR-003） |
| S-RB-1 | P2 | §4.4 | argv 数组 + 占位符校验 + 输出上限 + fail-closed 解析 + 威胁模型 |
| S-RB-2 | P2 | §4.5 | run_id 规范 + manifest 状态机 + GC |
| S-RB-3 | P2 | §2.1 D4 / §2.2 D9 | **终局（ADR-001 v3）**：自研替代外部依赖，无逃生需求；MIT 已核实仍走 clean-room |
| S-RB-4 | P3 | §3.5 | 精确版本锁 pyrit==1.2.1 + ADR-004 升级与隔离流程 |
| S-IC-1 | P1 | §2.2 D7 / §8.2(G7) / §8.1(V15) | V15 条件化，路径 B 延后 |
| S-IC-2 | P2 | §7.1 / §8.3 | 单路径 .agents/skills/，symlink 方案废弃 |
| S-IC-3 | P3 | §6.1 | 索引生成化 + CI 校验 |
| S-SE-1 | P2 | §2.1 D5（ADR-002） | **改判**：默认全明文，脱敏延后为可选后处理，V10 Deferred |
| S-SE-2 | P3 | §8.3 | CI 三类 job + 版本 SSOT 校验（对象 = AGENTS.md 头部版本行，ADR-003） |
| S-SE-3 | P3 | §6.1 | 核心规则英中对照，SKILL.md description 英文 |
| S-SE-4 | P3 | §6.4 / §8.1(V7) | 考试场景 mock 化，无真实出网 |

---

## 11.4 《目录结构与命名清单.md》差异对照与裁决表（v5.1 新增，唯一出处）

**判定原则**：
1. 目录树/命名规则/术语表/ADR 与清单冲突时，以清单为准（清单为本版最新定稿输入）；
2. 清单仅占位/待拍板而本方案已拍板的议题，维持本方案拍板结论并标注；
3. 清单内部与其自身 ADR 矛盾处，按其 ADR 修正并标注；
4. 全部裁决逐条落正文行内 ⚠️ 标注（共 11 处），与本表一一对应。

| 对照# | 差异点 | v5.0（旧） | 清单（权威输入） | v5.1 裁决 | 正文标注位置 |
|---|---|---|---|---|---|
| C0 | 目录树明细骨架 | 折叠式树（15 存量 skill 折叠、agents/commands 未逐项） | §1.1 枚举明细（19 skills + 7 agents + 3 commands 逐项，含处置/来源/`<SRC>`） | 以清单枚举为骨架重建 §7.1，并吸收清单细节（规则 3 不一致实例、gitignore 注释、README/LICENSE 标注、根级顺序） | §7.1 |
| C1 | ADR-005 整体缺失 | 未收录 | 清单 §六 ADR-005 全文 | 新增 D12 全量收录；§0.1/§11.1/§11.2 同步 | §2.1 |
| C2 | ad-domain-attack 执行策略 | manual（§3.2/§7.1） | 路径 B system 态引擎（非 Kali 降级 manual） | 以 ADR-005 为准改判；§1(2)/§2.2 D6/§3.1/§6.2/§9/§10/§11.3 联动 | §3.2 |
| C3 | engines.yaml schema v1 | 无 runtime 字段 | schema v1 含 runtime（venv/system/docker） | 补 runtime；pyrit 主条目 runtime: venv；schema_version 保持 1（契约发布前定稿，非发布后迁移）；§0.3/§7.3(5) 同步 | §3.4 |
| C4 | env_locks 口径 | 仅 pip-freeze | 按态区分（venv=freeze/system=版本快照/docker=digest） | 以 ADR-005 ③ 为准；术语 #15 同步 | §5.5 |
| C5 | V15 验收范围 | 断言 ①–⑥ | 扩展至 system/docker 态注册与调用断言 | 增补 ⑦（ADR-005 ④）；条件验收属性不变 | §8.1 |
| C6 | engines.yaml 登记范围 | 术语 #8 仅"schema v1"；§3.4 含 pyrit 主条目 | 术语 #8 原文"登记 PyRIT 之外的扩展引擎" | 统一为"含 pyrit 主条目 + 路径 B 扩展引擎"：清单 #8 字段清单（venv_path/cli_template/install_spec）与 §3.4 pyrit 条目一致、ADR-005 ② 亦经 engines.yaml 注册接入，清单 #8 按扩展用途理解，不作排除 pyrit 解读 | §7.4(#8) |
| C7 | 命名规则 10 | "llm_api 面"；承诺写入 AGENTS.md | "已知攻击面"；承诺写入 CONTRIBUTING | 面口径以清单为准（已知攻击面）；载体按 ADR-003 修正为 AGENTS.md 扩展规则（清单原文与其自身 ADR-003"CONTRIBUTING 不建"矛盾，予以修正）；G5 同步 | §7.3(10) |
| C8 | 术语 #2 SSOT 定义 | 三层 SSOT（文档/内容/执行） | "AGENTS.md + .agents/skills/" | 保留三层定义：清单表述为内容层子集（清单头部自证"以本方案为唯一权威"），不构成实质冲突 | §7.4(#2) |
| C9 | 术语 #7/#8 与 retest 三态 | #7 "pyrit / …"；retest 三态 | #7 "pyrit / garak / …"；清单树注 retest 缺 "Needs review" | 术语 #7/#8 以清单为准补全（garak 注明仅路径 B 独立 venv）；retest 全文统一三态（清单术语 #20 与本方案 §3.3/§5.4 一致） | §7.4(#7) |
| C10 | 3 攻击面决策状态 | D6 已拍板 | 占位/待拍板/主要候选 | 固化 D6 拍板结论为定稿（与清单候选倾向一致）；如需改判走 §0.4 | §7.1 |

**补记（去重声明）**：① 清单 §五 自检记录为过程性台账，不入本方案（§0.2 单一出处纪律）；② 清单 §1.3 独立运行验证与本方案 §7.5 重复且为其子集，以 §7.5 为唯一出处；③ 清单 §1.4 处置对照与 §7.6 同源，以 §7.6 为唯一出处；④ 清单 §4.1/§4.2（最小自研/外部复用）已被 §3.3/§3.5 完整承载；⑤ 清单原件已于 **v6.0 删除**（删除前全量吸收核对通过，不留备份；本条为 v5.1 时期"存档零修改"承诺的终态记录）。

---
