# framework-review 季度复核清单

> 口径唯一出处：方案 §6.3、§12.2、§5.2；本文件只做核对提示。

## 一、框架与来源（方案 §6.3）

| 框架 | 官方来源 | 固化要求 |
|---|---|---|
| OWASP LLM Top 10 | genai.owasp.org/llm-top-10 | 按 `llm_top_10.edition` 参数化（现行 2025；2026 发布走 §0.4 追加 edition 快照 + 双版对照） |
| OWASP Agentic Top 10 | OWASP/www-project-agentic-skills-top-10 | 2026 已发布（ASI01–ASI10），官方仓库固化 |
| OWASP MCP Top 10 | OWASP/www-project-mcp-top-10 | beta（Phase 3）快照固化，跟进正式版 |
| MITRE ATLAS | atlas.mitre.org | 记录所用 release（例 v2026.11）；ID 迁移需复核 |
| MITRE ATT&CK Enterprise | MITRE 官方 | network_infra 面映射 |
| NIST AI RMF | nist.gov/itl/ai-risk-management-framework | 1.0 + GenAI Profile；RT-xx ↔ 函数/子类别 |

## 二、每条映射必查字段

- `version`（禁 `latest`）
- `source_url`
- `verified_at`（本次核实日期）
- 官方条目快照哈希（与 `env_locks` 同级可复核）
- ATLAS release 版本号

## 三、校验与影响面

- 映射 lint 与快照哈希：载体 = `tests/test_framework_mapping.py`（随 CI static-checks job 承载，不在此复制命令字面；离线时标 stale）。
- 引用影响面：只读 grep `LLM0` / `AML.T` / `AI RMF` 于 `rules/` 与 `.planning/`。

校验格式：`LLM\d\d` / `AML.T\d+` / AI RMF 函数-子类别 / 必填字段齐全。

## 四、复核报告模板

```markdown
# 框架映射复核：<YYYY-QN>
- 复核日期：<date>
- 逐框架：版本 / 来源 / verified_at / 快照哈希 / 结论（无变化/已更新/待拍板）
- 变更项：<文件/字段/原因>
- 待拍板项：<入队列或 P4 偏差编号 p4-<编号>>
- 下次复核：<date>
```

## 五、红线

- 禁写 `latest`；不凭记忆或二手来源固化。
- 方案级版本/口径改判先走 P4（模板 P4 块 + 总控 §四 R1）；不改其它技能与方案外文件。
