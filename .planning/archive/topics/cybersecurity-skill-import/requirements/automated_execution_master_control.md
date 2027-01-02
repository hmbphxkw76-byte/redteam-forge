# 自动化执行总控（cybersecurity-skill-import · 配套方案 v1.0）

> 版本：v1.0｜日期：2027-01-02｜初始化（`requirement-bootstrap` 立项 · 用户 2027-01-02 批准「按方法手册执行，每波过出口门再放量」）：以归档 `offender-skill-import` 总控 v1.0 为格式基准实例化（§〇 续跑入口 + §九 9.7 预置清单逐节对齐）；SSOT 版本引用 **v8.5**（CI 版本一致步骤 ci.yml P1-2 slug 动态校验要求本总控含现势版本串，漂移即 fail-closed）。
> **地位声明**：本文件是需求级执行编排工具（bookkeeping 层），**不是事实源**。规格只引用本目录 `cybersecurity_skill_import_design.md` v1.0、`docs/architecture/INDEX.md`（v8.5）、`.planning/governance/skill-combination-contract.md`（最佳技能组合 P0–P6 · ASR 第一原则）与 `.planning/skills/dev-workflow/SKILL.md`（唯一流程编排入口）。冲突以原文为准；发现规格缺口走 P4 / R1 变更控制，禁就地私改。
> **已拍板项（不得重复询问）**：见方案头部（凭据导向四级排序 / 六攻击链组保留 / 无线·IoT·灰区删除 / 中性不确定项删除 / 每波过出口门再放量 / 实弹另行授权）；方法论 R1 复用归档 `offender-skill-import` 方案（准入/代价/12 步/波次/验收门只引章节号）。
> **架构语义面预判（决策 196 · 必填项）**：**无** —— 零新 glue 模块、零新 scope/target/config schema 段、零新门/管线运行时语义、零新顶层目录、零 V1 边集新增边、零新 surface_type 枚举；126 项全部为既有 `references/playbook.md` 知识增强；超出预判即走 R1 方案级改判补登（`dev-workflow/references/linkage-map.md` §〇）。
> **续跑方式**：任意新会话引用本文件 → 读 `.planning/execution_status.md` 现势 → 按本文状态机定位 frontier → 按 §五 单写者协议落账。

## 〇、续跑入口（新会话提示词正文 · 先例 §〇 同型）

> 定位：便利入口，不承载规格；规格仍只引用方案/SSOT/契约章节号。任意新会话可整块拷贝以下代码块作为首条消息。

```text
【redteam-forge · cybersecurity-skill-import 续跑总控】
角色：redteam-forge 项目执行会话（按 .planning/execution_status.md 现势定位）。
工作目录：D:\文档\GitHub\redteam-forge

一、唯一权威（只引用路径与章节号，禁凭记忆复述规格）
- 需求方案：.planning/requirements/cybersecurity-skill-import/cybersecurity_skill_import_design.md（v1.0）
- 方法论 R1（只引章节号）：.planning/archive/topics/offender-skill-import/requirements/skill_import_requirements_design.md（§三/§五/§六/§七/§十/§十一）
- 兼容模板：.planning/archive/topics/asr-first-skill-template/requirements/rtf_compatible_skill_template_v1.md（Gate-FREEZE 冻结件，只读）
- 语料基线：.planning/stages/cybersecurity-skill-import/candidate_final_snapshot.md（126 项 · v5 拍板）
- 编排契约：.planning/governance/skill-combination-contract.md（最佳技能组合 P0–P6 · ASR 第一原则）
- 进度真源：.planning/execution_status.md（单写者 · 追加式）
- 编排：本目录 automated_execution_master_control.md（本文）+ implementation_alignment_prompt_template.md + item_list_and_tickets.md
- 上下文：AGENTS.md（核心规则/扩展规则/资产索引；plan:v8.5）

二、执行序（用户裁定，不得改序；每波出口门全绿才放量下一波）
S0 立项 → W0 复用确认 + phasing + Gate-PILOT 黄金样本（assessing-vector-and-embedding-weaknesses）
→ W1 P① 余量 6 → W2 P② 凭据链 22 → W3 侦察 10 + Web/API 53（可分批）→ W4 云 12 + C2 5 → 钓鱼 8 + 逆向 8 + 随行 1 → W5 收口与归档。

三、环境（禁重复安装）
- .venvs/pyrit = pyrit==1.3.0（ADR-004 唯一安装位）；全量一律 scripts/run_full_suite.py 单发禁并行
- 直跑 discover 须 env 摘除 CODEBUDDY_SAFE_DELETE_BULK_STATE_DIR 与 CODEBUDDY_TOOL_CALL_ID
- Git 传输 SSH 优先、HTTPS 单次兜底、双失败即停（禁重试循环）

四、执行协议
1. 先读 .planning/execution_status.md 全文 → 按本文状态机定位当前波次与 frontier → 直接续行。
2. 工单实施：分支 auto/<日期>-<工单号> 自最新 main 拉出（fetch+checkout 单链）→ TDD 红→绿 → PR → CI 四 job 绿 → rebase 并入。
3. 主树脏或并发会话在跑 → git worktree add 隔离树内操作，用完 remove；禁触碰他方未提交改动。
4. 全量测试单发禁并行（共享 evidence/runs + exchange 互踩）；并发会话持 .full_suite.lock 期间不跑全量。
5. 一切实弹经 glue/run.py（scope fail-closed）；实弹波次须单独授权。
6. W2+ 每波 S3 落位前过 S3′ 靶机内联验证门（Gate-INLINE-TARGET）：.planning/stages/cybersecurity-skill-import/inline_target_validate.py（probe --wave <W> → gate --phase pre → 按 constraints 写稿 → gate --phase post）；声明式矩阵 target_probe_matrix.yaml 只增行不改工具；实弹 opt-in 须 --authorized 单独授权，缺即 fail-closed。
```

## 一、执行状态机（总序）

阶段序列（方案 §二，串行；波次内无共享文件重叠工单按 R-02 评估并行）：

```text
S0 立项与对齐 → W0 phasing + 黄金样本 → W1 P① 余量 → W2 P② 凭据链 → W3 侦察 + Web/API → W4 云/C2/钓鱼/逆向 → W5 收口与沉淀
```

| 阶段 | 工单（`item_list_and_tickets.md` 同 ID） | 出口门 |
|---|---|---|
| S0 立项 | IMP-S0-01 三配套 + 工单队列实例化／IMP-S0-02 slug 置位与门禁落点 | 门-P1 |
| W0 | IMP-W0-01 复用优先确认表／IMP-W0-02 `candidate_import_phasing.yaml` + 核对器 TDD／IMP-W0-03 黄金样本 12 步 | Gate-PILOT |
| W1 | IMP-W1-01 P① 余量 6（promptfoo/garak/api-auth/forced-browsing + 2 并差异） | Gate-IMPORT-P1 |
| W2 | IMP-W2-01 P② 凭据链 22（ad-domain-attack 增强） | Gate-IMPORT-P2 |
| W3 | IMP-W3-01 侦察 10／IMP-W3-02 Web 核心／IMP-W3-03 Web 余量（可再分批） | Gate-IMPORT-CHAIN |
| W4 | IMP-W4-01 云 12 + C2 5／IMP-W4-02 钓鱼 8 + 逆向 8 + 随行 1 | Gate-IMPORT-CHAIN2 |
| W5 | IMP-W5-01 全链终验 + P6 沉淀 + 归档 | Gate-FINAL → 需求闭环归档 |

- **当前工单**：IMP-S0-01（本轮完成）；frontier = IMP-S0-02 → IMP-W0-01。
- 每阶段循环：逐工单 TDD 红→绿 → 门-T → 收口 PR → 门-P3 判定 → `execution_status.md` / `execution_log.jsonl` 回写（单写者）。
- 本节 frontier 为初始化时点快照，以 `.planning/execution_status.md` 为唯一进度真源。

## 二、自动化门（先例 §二 同型）

| 门 | 时机 | 自动判据（全部满足即放行） | 失败处置 |
|---|---|---|---|
| 门-P1 | 立项拆解后 | PASS 4/4：①工单 ↔ 方案 §二/§四 逐条零遗漏零弱化；②工单三要素齐；③命名 10 硬规则核对（slug / 文件名）；④已拍板项登记在案不重复询问 | 补齐后重跑 |
| 门-T | 每工单 | TDD 红→绿；关联 V 项定向回归；`EXIT_DENIED=2` / `EXIT_BUDGET=3` fail-closed 态未削弱 | 修复后重跑 |
| 门-P3 | 每波次 | 覆盖率 + 双轴评审（Standards 0 硬违规 / Spec MISSING·WRONG·CREEP 0）+ 全量单发 EXIT 0 + 四命令 4/4 + validate glob 10/10 + CI 四 job 绿 + admission 条目可复核 + `host_asset` 非空 + `integration_cost <= 2` + 零架构破坏判据 + glue 编译/派发契约（涉契约时）+ **S3′ 事实单断言（W2+：`target_fact_sheet_<w>.yaml` 在位且 `gate --wave <W> --phase pre/post` rc=0）** | P4 升级或补齐；代价超限退登记层 |
| Gate-INLINE-TARGET | W2+ 每波落位前（S3 前） | 事实单有效 + 基线复用 + 零凭据（F-1/F-2/F-4/F-5）+ 事实单零代理中介观察（F-6 直连守卫）+ `constraints` 非空且承载 playbook `--phase post` 满足必备锚（`self-test` 证明护栏可拒旧错写法）；实弹 opt-in 缺 `--authorized` 即 rc=2 fail-closed | 不过即停，禁带病落位 |
| Gate-* | 见方案 §二 | 各门量化判据逐条勾稽（Gate-PILOT 13 项 = 归档方案 §六） | 不过即停，禁带病进波次 |

## 三、自主决策原则（分层门与编排契约 · 薄指针）

- 本案主体 = **L2 已知面扩展**（126 项全部为既有 playbook 知识增强；S-EX-3 口径零新配置零新映射），轻量通道自主执行留痕、事后晨报审计。
- 命中以下任一项即升 **L0/L1**：新增 `surface_type` 枚举、新 glue 模块、新门/管线运行时语义、新顶层目录、V1 边集新增边、新增唤醒词 → ch00 §0.4 完整六步 + 拍板 + `.planning/governance/architecture_changelog.md` 追加行（含 `ASR 影响` 字段）+ 三处版本一致 + 三命令 + CI。
- 技能组合与执行序只引 `.planning/governance/skill-combination-contract.md` §三/§四（本地优先；外部仅增强，不得替代治理链）。

## 四、升级人工（R1 方案级改判）

实施中出现方案未覆盖的架构语义面或口径冲突 → 停实施 → 偏差单（触发条件 / 影响面 grep / 候选处置 / ASR 影响）→ 按 §三 定层 → 补登架构语义面预判行与覆盖矩阵 → 复跑三命令 → 回 P2。禁就地私改 SSOT 与生成区。

## 五、单写者协议

`execution_status.md` 追加式（头部 `active_requirement_slug` 为唯一可置位字段），`execution_log.jsonl` append-only；共享文件（AGENTS.md / engines.yaml / intent_to_cli.yaml / framework-mapping.yaml / constraints.txt）改动前按 dev-workflow 纪律登记占用；完成声明三件套 = 判据逐条勾稽 + 未测/风险清单 + 独立复核；回退 = 收口 PR 整体 `git revert` + 账本追加事件。

## 七、提交与推送

- 分支 `auto/<日期>-<工单号>` 自最新 main 单链拉出（fetch + checkout 单链）；TDD 红→绿两笔提交；收口 PR → CI 四 job 绿 → rebase 并入 main。
- 推送按 Git 传输策略：SSH 优先、HTTPS 单次兜底、双失败即停，禁重试循环。
- 触 `docs/**` 时联动人工门；AGENTS.md 生成区仅 `generate_index.py --write` 回填。
- 未提交/未推送状态在 `execution_status.md` 显式登记；净树是 P0 现势与 P5 收口共同判据。

### 9.2 安全基线（先例 §九 9.2 同型）

签名 scope fail-closed；凭据不入库；实弹波次须单独授权；外部语料只读抽取，禁复制正文进仓。

### 9.3 分支与并发（先例 §九 9.3 同型）

主树脏或并发会话在跑 → `git worktree add` 隔离，用完 `remove`；共享文件改动前登记占用；`.full_suite.lock` 期间禁跑全量。

### 9.4 门禁记录（先例 §九 9.4 同型）

门禁记录落 `.planning/stages/cybersecurity-skill-import/`；完成声明三件套 = 判据逐条勾稽 + 未测/风险清单 + 独立复核。

## 九、执行机环境预置清单（9.7 附录 · 先例同型）

| 项 | 判据 |
|---|---|
| Python / venv | `.venvs/pyrit/Scripts/python.exe` = pyrit 1.3.0（ADR-004 唯一安装位，禁重复安装） |
| 全量套件 | `scripts/run_full_suite.py` 单发禁并行；直跑 discover 须摘除 `CODEBUDDY_SAFE_DELETE_BULK_STATE_DIR` / `CODEBUDDY_TOOL_CALL_ID` |
| 四命令 | `lint_arch_refs.py` / `generate_arch_docs.py --check` / `generate_index.py --check` / `check_wake_words.py`，基线 4/4 rc=0 |
| validate glob | `.planning/skills/*/scripts/validate_skill.py` 全接入；新技能自校验退出码 0 方可用 |
| 版本一致 | AGENTS.md `plan: v8.5` = INDEX.md = 本总控 `v8.5`；slug 置位后 CI 动态 grep 本文件 |
| 外部语料 | `D:/文档/Gitee/repos/Anthropic-Cybersecurity-Skills-main/skills`（818 目录）**只读**；禁复制正文进仓 |
| 授权 | 实弹一律 `glue/run.py` + 签名 scope fail-closed；实弹波次须单独授权 |
| Git 传输 | SSH 优先、HTTPS 单次兜底、双失败即停（禁重试循环） |

## 记录

- 2027-01-02 v1.1：用户拍板「后续 skill 导入增加实际靶机环境验证」→ §四执行协议第 6 条（S3′ 靶机内联验证门 Gate-INLINE-TARGET：probe → gate pre → 按 constraints 写稿 → gate post）+ §二 门表 Gate-INLINE-TARGET 行 + 门-P3 判据增 S3′ 事实单断言（IMP-FLOW-01）。
- 2027-01-02 v1.0：`in-your-own-words` 复述确认 → P0 现势（净树 porcelain 0、main==origin 77b6c60、四命令 4/4 rc=0、validate glob 10/10、零并发会话）→ `requirement-bootstrap` 3.1/3.2/3.3 实例化；方法论 R1 复用归档先例（零语义复述）；含架构语义面预判「无」（决策 196）与 9.7 预置清单；语料基线 = 用户 v5 拍板 126 项（候选清单 v5 五轮机械精修，818→126 勾稽 assert 过）。零 L0/L1 语义改动、零实弹、零外部语料复制。revert = 本需求收口 PR 整体 git revert（账本决策行与事件流 append-only 不改写）。
