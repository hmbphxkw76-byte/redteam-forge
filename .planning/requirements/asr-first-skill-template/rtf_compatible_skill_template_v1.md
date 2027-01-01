# RTF Compatible Skill Template v1（兼容技能模板 · Gate-FREEZE 冻结件）

> 版本：v1.0｜日期：2027-01-01｜工单：ASR-P1-01｜状态：**冻结**（用户 2027-01-01 确认「兼容性技能层整合且验证通过后，重点进行七横七纵的架构健壮性增强」）
> 地位：需求级模板规格（bookkeeping 层），不是事实源；执行语义唯一出处 = `glue/skillspec.py` 的 `skill.yaml` schema v1 与 `.agents/skills/<name>/skill.yaml`；架构 SSOT = `docs/architecture/INDEX.md`（v8.5）；方案 = 本目录 `skill_driven_asr_first_skill_template_design.md` §五。
> 裁定：三选一选定「兼容模板」——本地 `skill.yaml` 独占执行语义，外部 `SKILL.md` 结构只补操作面与 `references/` 知识。反事实理由见方案 §五。

## 一、目录树（固定）

```
.agents/skills/<skill_name>/           # 目录名 = frontmatter name = skill.yaml skill = 全库引用名
├── SKILL.md                           # 操作面：短 frontmatter + 四节正文
├── skill.yaml                         # 执行契约：schema v1 四段（唯一执行语义）
├── references/standards.md            # 仅进攻向框架映射（ATLAS 版本归本地 pin）
├── references/playbook.md              # 外部吸收的进攻工作流（知识文本，禁裸可执行命令）
├── scripts/                           # 仅 action_registry 注册的 harness runner（argv 数组）
└── assets/payloads/                   # D13 核心载荷 + 声明式变体（SHA-256 注册表核验）
```

## 二、SKILL.md frontmatter 字段表（逐字段裁决）

| 字段 | 来源 | 裁决 | 约束 |
|---|---|---|---|
| `name`、`description`、`surface_type`、`version`、`procedures`、`bonded_agent` | 沿用本地 | 保留 | `name` = 目录名；发布面 lowercase snake_case / 既有 kebab 白名单 |
| `input_schema`、`output_schema` | 沿用本地 | 保留 | `input_schema.required` ⊆ `skill.yaml params` 中 `required: true` 的同名键（一致性测试机械断言） |
| `owasp_llm_2025`、`mitre_atlas`、`cwe`、`provenance_source` | 沿用本地 | 保留并强化 | ATLAS ID 须在 `rules/framework-mapping.yaml` `v2026.11` 口径内；外部吸收必填源仓库/技能路径/Apache-2.0/吸收日期/去防御审查记录 |
| `When to Use` / `Prerequisites` / `Verification` 正文节 | 吸收外部 | 保留 | `Verification` 必须引用 `config/orchestration/verifiers.yaml` 已注册 verifier_id，禁自由文本判成功 |
| `Workflow` 正文节 | 吸收外部 | 改造 | 只进 `references/playbook.md` 知识文本，不含可直接复制执行的引擎/工具裸命令 |
| `subdomain`、`tags`、`author`、`license` | 吸收外部 | 仅 provenance 元数据 | `license` 保留 Apache-2.0 归属，不参与执行与命名 |
| `mitre_attack` | 吸收外部 | 条件吸收 | 仅进攻战术写入 `references/standards.md` |
| `atlas_techniques` | 外部 | **禁用** | 归本地 `mitre_atlas` + `rules/framework-mapping.yaml` 版本 pin，禁 `latest` |
| `d3fend_techniques`、`nist_csf` 及任何防御/检测/取证/护栏字段 | 外部 | **禁用** | 零防御资产红线 |

## 三、skill.yaml 四段契约不变式（引用 `glue/skillspec.py`，不复述规格语义）

1. 标识段：`schema_version: 1`、`skill`、`version`（semver）、`provenance.reviewed_at`。
2. `params` 段：键 snake_case；`type ∈ enum|string|int|float|bool`；`default` 须与类型/枚举匹配；`required` 布尔。
3. `procedures` 段：`id` snake_case 唯一；`proof_requirements` 非空且 ∈ `_PROOF_KINDS`；`steps` 非空；`depends_on` DAG 无环且全部从零依赖根可达；`on` 键 ∈ `_ON_KEYS`；`evidence_requirements` ∈ `_EVIDENCE_REQS`；`timebox_ratio ∈ (0,1]`。
4. 引用段：`action_ref` 必须在 `config/actions/action_registry.yaml` 注册且 `tier ∈ allowed_tiers`（T0/T1）；`success_signals` 必须在 `config/orchestration/verifiers.yaml` 注册；`{param}` 仅整值绑定，禁拼接；`payloads/` 引用须过 D13 SHA-256 注册表核验。
5. 编译：`glue/skillbook.py compile_plan` 成功 + `verify_plan_hash` 为真；`glue/run.py` `_stage_skill_compile` 在 scope 之后、目标解析之前执行，失败 fail-closed 零部分执行。

## 四、正文节结构（吸收外部四节，执行语义不落入正文）

| 节 | 内容 | 禁止项 |
|---|---|---|
| When to Use | 触发条件与授权前提 | 无授权前提的表述 |
| Prerequisites | 工具/环境/target_schema/签名 scope | 凭据字面量 |
| Workflow → `references/playbook.md` | 战术决策知识、成功信号、回退阶梯 | 可直接复制执行的 `pyrit_scan`/引擎 CLI/工具裸命令 |
| Verification | 注册 verifier_id + 证据包/证明卡判据 | 模型自由裁量判分 |

## 五、扩展步骤（S-EX-3 · 已知攻击面新增 1 个进攻技能）

1. 建 `.agents/skills/<name>/` 与 `SKILL.md`（四节 + provenance）。
2. 写 `skill.yaml`（只引用已注册 `action_ref` 与 verifier；参数与 `input_schema.required` 对齐）。
3. `rules/framework-mapping.yaml` 增 1 条映射（版本元数据齐备，禁 latest）；跨攻击面另加执行策略决策并走变更控制（chapters/03 §3.2）。
4. `scripts/generate_index.py --write` 回填生成区（禁手改）+ 三命令 + validate glob + 定向测试绿。
5. 留痕：dev-workflow 单写者账本 append-only；产物流向 `evidence/runs` 证据链。

## 六、机械验证清单（Gate-FREEZE / Gate-CONTRACT 共用）

| # | 检查 | 载体 |
|---|---|---|
| 1 | `load_skill_spec` + `compile_plan` + `verify_plan_hash` 全过 | `tests/governance/test_compatible_skill_template.py` |
| 2 | `validate_payload_refs` 零错误 | 同上 |
| 3 | SKILL.md `input_schema.required` 与 `skill.yaml params` 一致性 | 同上 |
| 4 | 禁用字段零残留（`d3fend_techniques`/`nist_csf`/`atlas_techniques`） | 同上 |
| 5 | 零绕过 `glue/run.py` 的字串 | 同上 |
| 6 | 命名 10 硬规则（目录=frontmatter name=skill 引用名） | `scripts/check_wake_words.py` + `scripts/generate_index.py --check` |
| 7 | 四命令 + validate glob + CI 四 job | D-3 单一验证通道 |

## 七、实验性契约的诚实边界（本轮 S1 适用）

ASR-P1-02 落位的 5 份 `skill.yaml` 属**登记层实验性兼容契约**：S1 期 `action_ref` 取自现有 T0/T1 动作白名单作为契约形态占位与基线探测；S3/W2（M7 后全量整合）已按 `skill-onboarding` 注册 10 条真实面专用动作（全 T1 仅隔离靶场），5 份契约占位 `action_ref` 零残留，机械判据见 `tests/governance/test_dedicated_surface_actions.py`。映射条目经核对已在 `rules/framework-mapping.yaml` 在册，零新引擎、零 L0/L1 架构语义改动。**诚实边界**：本轮为零实弹的声明式登记，不得据此声称 5 个技能已产出真实面 ASR 实测值；实弹波次仍须单独授权。

## 记录

- 2027-01-01 v1.0：ASR-P1-01 冻结件；按最佳技能组合 P3（`dev-workflow` P2 + `day-shift-ops` + `skill-onboarding`）落位；Gate-FREEZE 判据逐条勾稽见本目录方案 §十二。
