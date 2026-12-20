---
name: asset-onboarding
version: "1.0"
description: redteam-forge 资产扩展接入技能——新增或变更攻击技能、载荷三件套、执行引擎时使用：按分级扩展承诺完成命名、注册映射、载荷哈希与溯源、索引回填及 V2/G1/V16 校验。
---

# asset-onboarding 资产扩展接入技能

> 定位：bookkeeping 层流程技能，不是事实源；扩展规则唯一出处 = 方案 §3.2/§3.4/§3.6/§6.2/§7.3/§8.1。落点 `.planning/skills/asset-onboarding/`；不得复制到 `.agents/skills/`。
> 调用：显式输入"用 asset-onboarding 接入 <资产>"或由 dev-workflow 在扩展类工单调用。

## 一、何时用

- 新增攻击技能（已知攻击面 1 配置 + 1 映射；跨面需追加执行策略决策）
- 新增/升级执行引擎（`config/engines.yaml` 注册、runtime 三态、依赖锁）
- 新增/变更载荷资产（D13 三件套：冻结核心 + 声明式变体 + 哈希门禁）
- 新增框架映射条目（`rules/framework-mapping.yaml`）

## 二、权威输入（只引用，不复述规格）

| 角色 | 路径 | 用途 |
|---|---|---|
| 架构 SSOT | `docs/architecture/INDEX.md`（§ 号冻结，正文 = chapters/） | §3.2 策略矩阵、§3.4 注册表、§3.6 D13、§6.2 口径、§7.3 命名、§8.1 V2/V14/V16 |
| 模板（需求级） | `.planning/01-specs-orchestration/llm-security-optimization/implementation_alignment_prompt_template.md` | §三 矩阵对应条目、P2 实施步骤 |
| 总控（需求级） | `.planning/01-specs-orchestration/llm-security-optimization/automated_execution_master_control.md` | §一 红线、§九 9.4 共享文件锁、§九 9.5 依赖更新 |
| 上下文 | `AGENTS.md` | 扩展规则、生成区资产索引（禁手改） |

## 三、核心流程（每步带完成判据）

1. **判定扩展类型**：已知攻击面新 skill = 1 配置 + 1 映射（S-EX-3）；跨攻击面 = 追加 §3.2 执行策略决策走 p4-change；新引擎走 `engines.yaml` 注册；载荷走 D13 三件套。完成判据：类型、影响面与需改文件清单已记录。
2. **落位与命名**：`.agents/skills/<name>/SKILL.md`（目录名 = frontmatter `name` = 引用名，发布面小写 snake_case；不得建旧 `skills/`）；载荷落 `.agents/skills/<name>/assets/payloads/`。完成判据：命名 10 硬规则自检通过（§7.3）。
3. **注册与映射**：`config/engines.yaml`（snake_case、schema_version 递增迁移 R9）或 `glue/intent_to_cli.yaml`（V14 语法单点）；`rules/framework-mapping.yaml` 记录 `source_url`/`verified_at`/快照哈希与 ATLAS release，禁 `latest`。完成判据：配置/映射条目存在且校验器通过。
4. **载荷三件套（如适用）**：冻结 `.txt` 逐字节固定 + `core_manifest.json`（sha256/bytes/kind/variant_allowed）+ `variants.yaml`（仅 prefix/suffix/params，append-only，provenance 必填）；`.gitattributes * -text`；V16 三负例（篡改核心/覆盖固定措辞/未知参数）先行。完成判据：哈希复核一致、三负例全阻断。
5. **索引与全量校验**：`python scripts/generate_index.py --write` 回填生成区；跑 `.venvs/pyrit` 全量测试 + `--check`（V2）+ G1 残留 grep + 新映射报告覆盖行验证。完成判据：V2 绿、全量测试绿、G1 零残留。

## 四、红线（违者即停）

- 不改 `AGENTS.md` 生成区（只用脚本回填）；不引入独立 `skill.manifest.yaml` 双权威（D13）。
- 不绕 `glue/run.py`；V14 引擎调用语法只存于 `intent_to_cli.yaml` 与 `engines.yaml` 的 `cli_template`（方案 §4.3/§8.1）。
- 不建方案外文件；新文件必须能在方案 §7.1 树定位；共享文件改动前先登记占用（总控 §九 9.4）。
- 载荷无 provenance / 禁 `latest` / 禁复制源码；跨攻击面先走 p4-change，不先改实现。

## 五、产出落点（`.planning/` 子目录约定）

| 产出 | 落点 | 说明 |
|---|---|---|
| 接入记录/校验证据 | `.planning/04-topics/asset-onboarding/<资产名>/` | 多需求 slug 规则 |
| 新增技能/引擎/载荷 | `.agents/skills/<name>/`、`config/`、`glue/`、`rules/` | 方案 §7.1 树内发布面 |
| 跨面决策 | `.planning/01-specs-orchestration/p4-<偏差号>/` | 转 p4-change |
| 共享文件占用 | `.planning/execution_status.md` | 先登记后改 |

## 六、参考与验证脚本

- 资产接入清单：`references/asset-checklist.md`
- 自动验证：`.venvs/pyrit/Scripts/python.exe .planning/skills/asset-onboarding/scripts/validate_skill.py`（退出码 0 为通过）

## 记录

- 2026-12-19 v1.0 创建：资产扩展接入技能，对齐 dev-workflow 规范。
