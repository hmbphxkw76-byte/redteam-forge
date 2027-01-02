# Phase B 下一批语料导入需求方案（skill-import-batch2 · 配套方案 v1.0）

> 版本：v1.0｜日期：2027-01-02｜立项：`requirement-bootstrap` 3.1（格式基准 = `.planning/archive/topics/cybersecurity-skill-import/requirements/` 三配套）。
> **地位声明**：需求级规格（bookkeeping 层），不是事实源。方法论 R1 复用硬约束只引用归档先例与手册章节号，零语义复述：
> - 方法手册（S1 三判据 / S2 三层准入 / S3 落位 12 步 / S3′ 靶机内联验证门 / S4 机械验证 / S5 门禁收口）= `.planning/documents/cybersecurity-skill-import-method.md` §三/§四/§五/§五·补/§六
> - 准入判据与整合代价 = `.planning/archive/topics/offender-skill-import/requirements/skill_import_requirements_design.md` §三/§五 5.3
> - 语料基线与 818→126 全量勾稽 = `.planning/archive/topics/cybersecurity-skill-import/stages/candidate_final_snapshot.md`（v5 · 决策 229/230/231）
> - S3′ 门（归档只读 · 实例化基准）= `.planning/archive/topics/cybersecurity-skill-import/stages/{inline_target_validate.py, target_probe_matrix.yaml}`
> - 流程与组合 = `.planning/skills/dev-workflow/SKILL.md` · `.planning/governance/skill-combination-contract.md` · `requirement-bootstrap`
> 冲突以 SSOT 为准（ch00 §0.2）：`docs/architecture/INDEX.md`（v8.5）。
> **架构语义面预判（决策 196）**：**无**——S1/S2 机械筛选 + 候选清单产物仅落 `.planning/stages/<slug>/`；后续如用户拍板导入，仍按 S-EX-3 已知面扩展（playbook 增强段，零新卡零 glue 结构改动）。跨 surface_type / 新 glue 模块 / 新顶层目录即停 → ch00 §0.4 六步 + 拍板。
> **唯一人工确认点**：候选清单产出后用 AskUserQuestion 拍板（禁未经拍板导入）；预算不足则停在「候选清单 + 拍板请求」并账本登记 frontier。

## 一、波次与工单

| 波次 | 工单 | 内容 | 出口门 |
|---|---|---|---|
| S0 | SI2-S0-01 | 三配套实例化 + slug 置位 + S3′ 矩阵复制实例化 + 余量池只读扫描 | 门-P1 |
| S1 | SI2-S1-01 | 692 余量池按 S1 三判据五轮机械筛选（去重对齐 / 三态路由 / cost≤2 + host_asset 非空；附前轮排除分桶标注）→ 候选清单 + 拍板请求 | 门-S1（用户拍板） |
| S2+ | SI2-W*-01 | 仅在用户拍板后：S3′ probe→pre→写稿→post + 每波 Gate-*（本会话未拍板禁抢跑） | 门-P3 |

## 二、门表

| 门 | 时点 | 判据 | 处置 |
|---|---|---|---|
| 门-P1 | 立项后 | 工单↔方案零遗漏 · 三要素齐 · 命名 10 规则 · S-05 总控锚全 | 补齐重跑 |
| 门-S1 | 候选清单后 | 818 已用 126 + 余量 692 全量勾稽 assert 通过 · 逐候选机械举证 · 前轮排除分桶透明 · 用户拍板 | 未拍板即停 |
| Gate-INLINE-TARGET | 导入波落位前 | probe/gate pre·post rc=0 · 零凭据 · S3′ 约束满足 | 不过即停 |
| 门-P3 | 收口 | 四命令 4/4 · validate glob 10/10 · SUITE_EXIT=0 · CI 四 job 绿 · terminal_state_check 5/5 | 不过即停 |

## 三、边界

- 外部语料源 `D:/文档/Gitee/repos/Anthropic-Cybersecurity-Skills-main/skills`（818 目录 · Apache-2.0）**只读**，禁复制正文进仓。
- 前轮用户已令删类别（无线/物理/IoT/OT · 灰区 VA · 中性桶）不得静默复活：筛出时须显式标「前轮令删 · 复议项」并单独列示。
- 零 L0/L1 语义改动；零实弹（本需求 S1 阶段纯机械筛选；后续实弹仍 glue/run.py + 签名 scope 单独授权）；revert = 本需求收口 PR 整体 git revert。
