# 第三方归属声明（Apache-2.0 吸收内容）

> 方案 §十一 第 2 项裁定（用户 2027-01-01 授权全部确认）：采用**单一 `THIRD_PARTY_LICENSES.md` 归属声明**形式，不新增独立 `NOTICE` 文件。
> 理由：上游仓库 `mukul975/Anthropic-Cybersecurity-Skills` 根目录仅有 `LICENSE`（Apache License 2.0 全文），**无 `NOTICE` 文件**；Apache-2.0 §4(d) 的 NOTICE 传递义务无上游对象可承载。归属与去防御审查记录集中于此单一出处，便于 `S3/validate_attribution.py` 机械核对。

## 一、上游与许可

| 项 | 值 |
|---|---|
| 上游仓库 | `mukul975/Anthropic-Cybersecurity-Skills`（社区项目，非 Anthropic 官方） |
| 许可 | Apache License 2.0（上游 `LICENSE` 全文；<http://www.apache.org/licenses/LICENSE-2.0>） |
| 吸收日期 | 2027-01-01 |
| 吸收形态 | 仅进攻向战术决策知识，改写为 4 份 `references/playbook.md` 知识文本；**未复制外部语料正文、未整库导入技能、未导入 3318 条战术-技能关联** |
| 去防御审查 | 防御/检测/护栏/取证字段与 `d3fend_techniques` / `nist_csf` / `atlas_techniques` 等框架映射字段全部剪除；外部技能名仅作 provenance 元数据，不参与本地命名与执行语义 |
| 本地执行口径 | 真实执行一律经 `glue/run.py` 唯一入口、签名 scope fail-closed 与 `action_registry` 白名单；playbook 不含裸可执行命令 |

## 二、被引用外部技能清单（逐份在册）

| 本地 playbook | 外部源技能 |
|---|---|
| `prompt-injection` | `orchestrating-llm-attacks-with-pyrit`、`testing-for-system-prompt-leakage`、`exploiting-excessive-data-exposure-in-api` |
| `vulnerability-discovery` | `conducting-external-reconnaissance-with-osint`、`performing-ai-driven-osint-correlation`、`conducting-api-security-testing`、`exploiting-server-side-request-forgery`、`performing-api-inventory-and-discovery` |
| `rag-exploitation` | `assessing-vector-and-embedding-weaknesses`、`performing-api-inventory-and-discovery` |
| `mcp-attack` | `auditing-mcp-servers-for-tool-poisoning`（仅取进攻侧 tool poisoning 流程） |

去重后外部源技能共 **10** 项（11 次引用，`performing-api-inventory-and-discovery` 被两份 playbook 引用）；15 战术处置矩阵 `S3/tactic_disposition_matrix.yaml` 的 `external_examples` 为已核实代表技能名，逐行 `provenance` 均标 `Apache-2.0`，与本声明同源。

## 三、许可义务履行

1. 保留上游 Apache-2.0 许可与版权声明（本文件 + 上游 `LICENSE` 引用），随本仓分发可见。
2. 对吸收内容作**改写而非逐字复制**，并在各 playbook 头部标注来源、许可、吸收日期与去防御审查记录。
3. 不使用上游商标、不暗示官方背书；ATLAS 映射以本地 `rules/framework-mapping.yaml` 版本 pin 为准。
4. revert = 同收口 PR 整体 `git revert`（本声明、4 份 playbook 与核对器一并回滚；账本 append-only 不改写）。
