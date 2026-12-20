# 新会话启动提示词（redteam-forge · 续跑总控入口）

> 版本：v1.2｜日期：2026-12-19｜配套：SSOT v7.0（docs/architecture/INDEX.md）/ 优化方案 v0.10.0 / 模板 v1.1（需求级）/ 总控 v1.2（需求级）
> **地位声明**：本文件是新会话启动的便利入口，**不是事实源，不承载任何规格**；一切规格只引用 SSOT/优化方案章节号（§0.2 单一出处纪律）。规格冲突以 SSOT/优化方案原文为准；本文件与总控/模板冲突时以后两者为准。属 `.planning/` bookkeeping（入 git，不入分发面，中文命名符合 §7.3 规则 1）。
> 最小入口：新会话直接输入"继续执行 LLM 安全优化总控"（需求总控头部续跑方式）亦可；本提示词为带环境与 frontier 锚点的完整版。

## 提示词正文（整块拷贝到新会话首条消息）

```text
【redteam-forge · 新会话续跑总控】
角色：redteam-forge 项目执行会话（规划机/执行机皆可，按 .planning/execution_status.md 双机状态字段落位）。
工作目录：D:\文档\GitHub\redteam-forge

一、唯一权威（只引用路径与章节号，禁止凭记忆复述规格）
- 架构 SSOT：docs/architecture/INDEX.md（v7.0；chapters 00–12 为架构唯一事实源，§ 号与 v6.8 冻结一致；
  变更控制 = chapters/00 §0.4；文档治理 = chapters/11）
- 优化方案：.planning/01-specs-orchestration/llm-security-optimization/llm_security_optimization_plan.md（v0.10.0，架构语义
  已吸收至 docs/architecture 增补区标"待实施"，本文为需求级留档与工单细节出处）
- 模板：.planning/01-specs-orchestration/llm-security-optimization/implementation_alignment_prompt_template.md（v1.1；P1–P5 块
  + 覆盖矩阵 191 行）
- 进度真源：.planning/execution_status.md（双机状态 / 决策日志 / 待拍板队列 / handoff）
- 编排：.planning/01-specs-orchestration/llm-security-optimization/automated_execution_master_control.md（v1.2；状态机 + 自动门
  + §九 双机/CI-CD 协议自包含）
- 上下文：AGENTS.md（核心规则/扩展规则/资产索引；plan:v7.0；含"架构 SSOT: docs/architecture/INDEX.md"
  指针行）
- 流程技能：.planning/skills/dev-workflow/SKILL.md（后续开发流程总入口；含文档联动门，规格仍以 SSOT 为准）

二、环境（已就绪，禁止重复安装）
- repo 内 .venvs/pyrit = CPython 3.13.13 + pyrit==1.2.1（ADR-004 唯一安装位，禁系统安装）
- gh 账号 hmbphxkw76-byte（classic token，keyring）；allow_auto_merge 已开启；分支保护①②③已启用

三、执行协议
1. 先读 .planning/execution_status.md 全文 → 按需求总控状态机定位当前阶段与 frontier → 直接续行。
2. 领单前先 git pull --rebase 并核对execution_status.md"当前工单"字段——同一工单同一时刻仅一个会话持有。
3. 工单实施走总控 §九 9.3：分支 auto/LLM-<阶段>-<NN> 自最新 main 拉出 → 工单粒度 commit → PR → CI/门
   → merge commit 并入（非 squash）。
4. 编排层 .planning bookkeeping 走 main 直推 + 单写者协议（pull --rebase → 改 → push，冲突重试 ≤2，
   冲突即停升级）。
5. 推送三方式轮询（ssh→gh→git，每方式至多一次；全败登记原因，留 GitHub Desktop 人工兜底）。

四、主线与锚点
- 当前工单：ARCH-SSOT-001（架构文档 SSOT 重构，stage=文档重构）P3–P4 收尾。
- 下一需求主线：llm-security-optimization 阶段 A（P1 启动）——execution_status.md 无该需求段时按需求总控 §五
  初始化（追加式，不改写主方案历史记录）；阶段序列 A→F 见优化方案 §9 / 需求总控 §一。
- 本节 frontier 为创建时点快照，以 .planning/execution_status.md 为唯一进度真源。

五、红线（违者即停）
- 所有执行经 glue/run.py，禁直连引擎 CLI（chapters/04 §4.3）；命名 10 硬规则（chapters/07 §7.3）；
  单一出处纪律（chapters/00 §0.2）。
- 一律不准落 redteam_forge/，新增编排模块全部落 glue/（0.9.0 用户拍板）；ASR（攻击成功率）为首要择优原则。
- 架构语义变更走 chapters/00 §0.4 变更控制（版本递增 + INDEX.md 版本行 + AGENTS.md 头部同步 +
  dist 重组装）；禁止就地私改。
- 共享文件（AGENTS.md / engines.yaml / intent_to_cli.yaml / framework-mapping.yaml / constraints.txt）
  改动先在execution_status.md 登记占用。
- 交互协议：指令型输入先出优化提示词、经"确认"后执行；疑问句直接执行。
```

## 维护联动

- SSOT / 优化方案 / 模板 / 总控升版时，头部"配套"行同步（版本号一致校验口径 = SSOT chapters/08 §8.3 四类 job + static-checks 版本一致步骤）；本文件自身升版走 §0.4。
- 第四节"当前工单/frontier"为创建时点快照，**以 `.planning/execution_status.md` 为唯一进度真源**；阶段推进后由下次会话按 handoff 更新快照或直接以execution_status.md 为准。

## 记录

- 2026-12-18 v1.0 创建：用户确认持久化（决策 18 后续动作）；含 ci.yml 自动测试专跑段（B07，三类 job 引用 §8.3）与 B08 载荷注册表专跑段（引用 §3.6/V16）。创建执行 = 规划机咨询定稿会话，bookkeeping main 直推。
- 2026-12-19 v1.1：增补"流程技能"指针（.planning/skills/dev-workflow/SKILL.md）；配套 `.planning/` 新产出子目录约定（现有文件路径不动）。
- 2026-12-19 v1.2（ARCH-SSOT-001 P3）：唯一权威块迁移——方案 → docs/architecture/INDEX.md（v7.0）、模板/总控 → 需求级归属（v1.1/v1.2）；frontier 快照换至 ARCH-SSOT-001 收尾 → llm-security-optimization 阶段 A；删除 B07/B08 历史专跑段（阶段 B 已收口，工单留档 99-归档/）；红线引用改 chapters/xx §x.y 新路径。
