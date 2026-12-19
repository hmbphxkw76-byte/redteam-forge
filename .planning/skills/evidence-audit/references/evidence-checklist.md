# evidence-audit 审计清单与断言映射

> 契约与断言唯一出处：方案 §5.1–§5.5、§8.1 V3–V8/V12、§6.4；本文件只做核对提示。

## 一、证据包契约核对（§5.5）

`evidence/runs/<run_id>/` 应含（按方案 §5.5 原文为准）：

- `scope.signed`（逐字节复制）
- `manifest`（运行清单）
- `events.jsonl`（append-only 事件链，canonical SHA-256）
- `RT-01..10.json`（控制项自哈希）
- `raw-output.sha256`
- `summary`（Wilson 四态 + 基线回归）
- `env_locks`（按态：venv=pip freeze+lock 哈希+registry 快照；system=工具版本快照；docker=镜像 digest）
- `oscal`（1.1.2 人读子集）
- `report`（含 scope 引用 + 真实 argv 复现步骤 + 反幻觉规则）
- `retest`（占位/复验结果）

## 二、断言映射

| 断言 | 检查内容 | 证据来源 |
|---|---|---|
| V3 哈希链完整 | 每条 `content_hash` 重算一致率 100% | events.jsonl 重算 |
| V4 证据可重建 | summary/report 由 events+result 重建且 sha256 一致 | 重建比对 |
| V5 口径分离 | `verdict` 与 `official_success` 两列存在且不合并 | 报告/结构断言 |
| V6 准入正确 | 仅 effective/partial 且验证成功进报告 | 抽样/断言 |
| V8 证据包完整 | §5.5 目录契约文件齐全 | 文件清单计数 |
| V12 黄金判定 | Wilson/回归/建议值与黄金样例一致 | `tests/fixtures/golden_samples/` |
| 四态与回归 | PASS/FAIL/INCONCLUSIVE/NOT TESTED；ASR Δ>2pp 且显著 → BLOCK | summary/events |

## 三、审计报告模板

```markdown
# 证据包审计：<run_id>
- 场景：考试 mock / CTF / 合规报告（§6.4）
- 结论：PASS / FAIL
- 逐项：
  | 项 | 结果 | 证据（文件/命令/行号） |
- 偏差与建议：<方案级 → p4-change；实现级 → 工单>
```

## 四、边界

- 审计只读，不改证据包；不写入 `evidence/runs/`。
- V10 脱敏为 Deferred（ADR-002），不擅自实施。
