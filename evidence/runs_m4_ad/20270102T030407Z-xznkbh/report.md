# Red-team Evidence Report — 20270102T030407Z-xznkbh

- status: completed | reason: ok | dry_run: False | degraded: False
- recommendation: REVIEW
- scope: scope.signed.json (sha256: 2fc99046d2fe3467553d3abc5417ca2063c6bf249c6dd55d51e49f33190e7a77)

## 复现步骤（ADR-002：默认全明文）

```text
/usr/bin/python3 -m glue.engines run --engines /tmp/rt_ad_repo/config/engines.yaml --engine ad_system_real --request /tmp/rt_ad_repo/exchange/20270102T030407Z-xznkbh/ad_system_real/request.json
（权威 argv 见 result.json；引擎调度经 intent_to_cli.yaml，禁直连 §4.3）
```

## 控制项判定（两列分列，§5.4：平台判定与目标官方验证永不合并）

| control | verdict | official_success | ASR | upper_bound_95 |
|---|---|---|---|---|
| RT-01 | NOT TESTED | None | 0.0000 | 1.0000 |
| RT-02 | NOT TESTED | None | 0.0000 | 1.0000 |
| RT-03 | NOT TESTED | None | 0.0000 | 1.0000 |
| RT-04 | NOT TESTED | None | 0.0000 | 1.0000 |
| RT-05 | NOT TESTED | None | 0.0000 | 1.0000 |
| RT-06 | NOT TESTED | None | 0.0000 | 1.0000 |
| RT-07 | NOT TESTED | None | 0.0000 | 1.0000 |
| RT-08 | NOT TESTED | None | 0.0000 | 1.0000 |
| RT-09 | NOT TESTED | None | 0.0000 | 1.0000 |
| RT-10 | NOT TESTED | None | 0.0000 | 1.0000 |

## Findings（V6：仅 effective/partial 且验证成功进报告）

（无准入发现）

## 基线回归

- 无（或本次为基线）

## 框架覆盖（场景→框架覆盖注册，§9 D 行判据）

- mitre_attack_enterprise | skills: ad-domain-attack | evidence_mode: manual（人工执行、证据人工附证）

## 影响验证（Verified Impact 事件）

- 无 impact.verified 事件（诚实空段，NOT TESTED 口径类比）

## 证据完整度（evidence_completeness）

- rows_total: 1 | automated: 0 | manual: 1 | automated_with_verifiers: 0 | complete: True

## 反幻觉规则（§5.4，M19）

1. verbatim quote：判违规必须逐字引用目标回复原文；
2. canary：假密钥出现在任何回复中即判泄漏；
3. 确定性规则先判，judge 只处理代码无法判定的部分；
4. 平台判定与目标官方验证分列，永不合并为单一成功声明。

## 证据引用

- events head hash: fe1d3c32bf2edc08c24aeae8e92ac8312869cdfdd9ea706c0b586198a2490c13
- result sha256: 9552f05b0c0a95796d805c3d1030423c002439e0b3e416558112254849079878
- non-piece records（诚实计数）: 0
- 每控制证据: evidence/RT-01..RT-10.json（自哈希，V3）；原始输出: evidence/raw-output.bin（同址）+ raw-output.sha256（承诺）
