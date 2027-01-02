# 实施对齐与验证提示词模板（skill-import-batch2 · 配套方案 v1.0）

## 一、使用说明（何时用哪块）

- 新会话续跑：拷贝总控 §〇 续跑入口整块。
- S1 机械筛选：拷贝 §二 SI2-S1-01 块。
- 拍板后导入与收口：拷贝 §二 导入块 + §三 覆盖矩阵。

## 二、提示词块（整块拷贝使用）

### SI2-S1-01（余量池机械筛选 + 拍板请求）

> 按 `.planning/requirements/skill-import-batch2/automated_execution_master_control.md` 序 2 执行 S1：语料源只读扫描（818 已用 126 → 余量 692）→ 方法手册 §三 S1 三判据五轮机械筛选（去重对齐 / 三态路由 / cost≤2 + host_asset 非空）→ 候选清单逐项机械举证 + 前轮排除分桶透明标注 → AskUserQuestion 唯一人工拍板点；未拍板禁导入。

### SI2-W*（拍板后导入）

> 按批准清单执行：S3′ probe → gate pre → 按 constraints 写增强段 → gate post → 每波 Gate-* → 四命令 4/4 · validate glob 10/10 · 全量单发 SUITE_EXIT=0 · CI 四 job 绿。

> 4. 纪律：零复制正文进仓；前轮用户令删类别不得静默复活；零实弹（实弹另签 scope）；全量单发禁并行。
> 5. 会话收尾：调用 handoff（任务/状态/关键路径/未决项/下一步）→ 摘要写回 .planning/execution_status.md 本需求段（总控 §五 单写者）；execution_log.jsonl append-only 追加事件。

## 三、《方案-实施覆盖矩阵》（骨架）

| 方案条目 | 工单 | 证据路径 | 状态 |
|---|---|---|---|
| §一 S0 | SI2-S0-01 | 三配套 + S3′ 复制件 | done |
| §一 S1 | SI2-S1-01 | `.planning/stages/skill-import-batch2/candidate_list_batch2.md` | pending（待拍板） |
| §一 S2+ | SI2-W*-01 | 批准清单后落位 + Gate-* | blocked（拍板门） |

## 四、技能映射表（只引不复述）

- 本地优先：`.agents/skills/` 20 资产面 + `rules/framework-mapping.yaml` pin v2026.11；零新条目（S1 阶段）。

## 五、配套关系

- 方案：`skill_import_batch2_design.md`；总控：`automated_execution_master_control.md`；冲突裁决 SSOT > 方案 > 总控 > 模板。

## 记录

- 2027-01-02 v1.0：立项实例化（格式基准 = cybersecurity-skill-import 归档模板）。
