# 自动化执行总控（skill-import-batch2 · 配套方案 v1.0）

> 单写者账本 = `.planning/execution_status.md`（append-only）；本总控为需求内执行编排，非事实源。

## 〇、续跑入口（新会话提示词正文 · 先例 §〇 同型）

角色：redteam-forge 项目执行会话。工作目录：`D:\文档\GitHub\redteam-forge`。定位：先读 `.planning/execution_status.md` 头部现势（最新决策区在文件头部）确认现势；流程唯一入口 = `.planning/skills/dev-workflow/SKILL.md`；再读本总控（`automated_execution_master_control.md`）§一 执行状态机续跑。若账本与 git 实测漂移，以实测为准（禁凭记忆复述规格）。先用 in-your-own-words 复述确认，再动手。

## 一、执行状态机（总序）

| 序 | 工单 | 动作 | 完成判据 |
|---|---|---|---|
| 1 | SI2-S0-01 | 三配套实例化 + slug 置位 + S3′ 矩阵复制实例化 + 语料源只读扫描（818 已用 126 → 余量 692） | 门-P1 4/4 · 全量勾稽 |
| 2 | SI2-S1-01 | S1 三判据五轮机械筛选 → 候选清单 + 唯一人工确认点（AskUserQuestion） | 门-S1 · 禁未拍板导入 |
| 3 | SI2-W*-01 | 拍板后按批准清单执行：S3′ probe→pre→写稿→post + 每波 Gate-* + 门禁记录 | 门-P3 |

## 二、自动化门（先例 §二 同型）

| 门 | 时点 | 判据 | 处置 |
|---|---|---|---|
| 门-P1 | 立项后 | 工单零遗漏 · 命名 10 规则 · S-05 锚全 · CI 版本串一致 | 补齐重跑 |
| 门-S1 | 候选清单后 | 818=126+692 勾稽 · 逐候选机械举证 · 前轮排除分桶透明 · 用户拍板 | 未拍板即停 |
| Gate-INLINE-TARGET | 每波落位前 | probe/pre/post rc=0 · 零凭据 · 约束满足 | 不过即停 |
| 门-P3 | 收口 | 四命令 4/4 · validate glob 10/10 · SUITE_EXIT=0 · CI 四 job · terminal_state_check 5/5 | 不过即停 |

## 三、自主决策原则（薄指针）

- 本案主体 = **L2 已知面扩展**（playbook 增强段）；轻量通道自主执行留痕、事后晨报审计。
- 命中 L0/L1 语义面即停 → ch00 §0.4 六步 + 拍板。
- 技能组合只引 `.planning/governance/skill-combination-contract.md` §三/§四。

## 四、升级人工

候选清单拍板 = 唯一人工确认点；实施中新增架构语义面或口径冲突 → 偏差单 → §三 定层 → 补登 → 回执行序。

## 五、单写者协议

`execution_status.md` 与 `execution_log.jsonl` 单写者 append-only；分支 auto/<日期>-<工单> 自最新 main 单链拉出；共享文件改动前登记占用；PR base=main。

## 七、提交与推送

SSH 优先、HTTPS 单次兜底、双失败即停；PR body 用 `--body-file` 禁 heredoc；合并前核实 base 未移动，移动则先 rebase。

### 9.2 安全基线（先例 §九 9.2 同型）

签名 scope fail-closed；凭据不入库；外部语料只读；零绕过字串；实弹单独授权。

### 9.3 分支与并发（先例 §九 9.3 同型）

主树脏或并发会话在跑 → `git worktree add` 隔离；共享文件改动前登记占用；`.full_suite.lock` 期间禁跑全量。

### 9.4 门禁记录（先例 §九 9.4 同型）

门禁记录落 `.planning/stages/skill-import-batch2/`；完成声明三件套 = 判据逐条勾稽 + 未测/风险清单 + 独立复核。

## 九、执行机环境预置清单（9.7 附录 · 先例同型）

| 项 | 判据 |
|---|---|
| Python / venv | `.venvs/pyrit/Scripts/python.exe` = pyrit 1.3.0（ADR-004 唯一安装位） |
| 四命令 | `lint_arch_refs.py` / `generate_arch_docs.py --check` / `generate_index.py --check` / `check_wake_words.py` 基线 4/4 rc=0 |
| validate glob | `.planning/skills/*/scripts/validate_skill.py` 全 10/10 |
| 版本一致 | AGENTS.md `plan: v8.5` = INDEX.md = 本总控 `v8.5`；slug 置位后 CI 动态 grep 本文件 |
| 外部语料 | `D:/文档/Gitee/repos/Anthropic-Cybersecurity-Skills-main/skills`（818 只读 · 已用 126 · 余量 692） |
| 授权 | 实弹一律 glue/run.py + 签名 scope 单独授权；S1 阶段零实弹 |

## 记录

- 2027-01-02 v1.0：立项实例化（requirement-bootstrap 3.1/3.2/3.3）；架构语义面预判「无」；S1 候选清单后拍板。revert = 本需求收口 PR 整体 git revert。
