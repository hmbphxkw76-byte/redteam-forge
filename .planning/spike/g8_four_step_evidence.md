# G8 独立运行验证四步实跑留档（F03 · 2026-12-19）

> 规格：方案 §7.5 四步（= §8.2 G8 判据）；F 工单 F03 验收准则 1。
> 口径：QC-F-06 双口径——本机预演留档 + CI 三 job 承载固化（fresh-clone 自包含语义由
> smoke job venv 重建承接，Actions run 见下）。本机预演 = 佐证，非唯一承载。
> 留档性质：非攻击执行、非发布面（编排层 .planning/spike/，QC-04 内省先例）。

## 环境基线

- Python 3.13.13 · pyrit==1.2.1（config/constraints.txt 精确锁，ADR-004）
- 命令统一 `PYTHONPATH=` 清空（本机沙箱 shim 拦截 shutil.rmtree 假 errors 的既定基线）
- 执行解释器：`.venvs/pyrit/Scripts/python.exe`（Windows 本机；CI 为 `.venvs/pyrit/bin/python`）

## 步骤 1 — venv 内嵌 + pip show Location 断言（ADR-004）

命令：`.venvs/pyrit/Scripts/python.exe -m pip show pyrit | grep -i '^Location:'`

```text
Location: D:\文档\GitHub\redteam-forge\.venvs\pyrit\Lib\site-packages
```

判定：**PASS** — Location 位于 repo 内 `.venvs/pyrit`。fresh-clone 自包含语义由 F01 smoke
job 的 `python -m venv .venvs/pyrit` + `pip install -r config/constraints.txt` 重建步骤承接
（PR#28 Actions run 50468781443，smoke-test job pass 55s）。

## 步骤 2 — run.py 全链产出证据包（mock 目标零出网）

字面命令（§7.5:534）与实测 CLI 的偏离已于 v6.8 修复（P4/R1-02 用户拍板升版，实现零改动；下方为修复前的偏差留档，保留作决策依据）：
- §7.5 字面 `python glue/run.py --scenario mock_exam --dry-run`：缺 `run` 子命令、缺
  `--intent exam`、`mock_exam` 为目标名非场景、缺 `--scope`、缺 `--target` 有效路径。
- **行为规格等价命令**（本留档实跑）：`python glue/run.py run --intent exam --scenario
  mock_technique_01 --target config/targets/mock_exam.yaml --scope <测试密钥签发 scope>`
  （mock 目标 network_egress=false → 零真实出网，dry_run 等价路径）。
- 首次实测 `--target mock_exam`（工单字面目标名写法）→ RC=4 `target_missing`（run 目录
  `20261219T093048Z-hxuaox`，已清理）；改用完整路径后 RC=0。该偏离并入 R1-02 追踪。

实跑结果：

```text
STEP2_RC: 0
RUN_DIR: evidence/runs/20261219T093103Z-awkskh
```

判定：**PASS** — 完整证据包产出（该 run 目录为留档取证后清理，避免证据产物入仓；
CI 同缝载体 tests.test_evidence_package 在 PR#28 evidence-drill job pass 59s 固化）。

## 步骤 3 — 证据包结构 + 四态判定 + 黄金样例断言

断言载体（对步骤 2 产物实跑）：

```text
STEP3_STRUCTURE_MISSING: []          # 必检清单 = scope.signed.json + manifest.json
                                      # + events.jsonl + result.json + summary.json
                                      # + oscal-assessment.json + report.md（§7.5:535 字面文件集）
                                      # RT-xx 控制判定 = summary.json.controls[]（RT-01..10 全集）
                                      # env_locks = summary/result 的 env_locks 段（C4 按态采集；
                                      # 本 mock 目标 venv 态，E04 已载体断言）均在册
STEP3_SUMMARY_KEYS: [argv, controls, degraded, dry_run, engine, findings,
                     framework_coverage, non_piece_records, provenance, reason,
                     recommendation, regressions, report_rules, retest, run_id,
                     scope_sha256, status]
STEP3_RECOMMENDATION: REVIEW         # 黄金四回归口径 v1 review（v6.6 §5.3）
STEP3_CHAIN_VERIFY: ok               # 每条 content_hash 重算一致率 100%（V3）
STEP3_V4_REBUILD: True True          # summary/report 逐字节可重建（V4）
G8_STEP2_3: PASS
```

Wilson 四态 + 黄金样例判定的独立载体 = `tests/test_evidence_core.py`（35 测试，V12 黄金
四回归全绿；PR#28 smoke-test job pass 55s）。本步骤断言与 CI 载体双口径一致。

判定：**PASS**

## 步骤 4 — 全库绝对路径 grep（repo 外路径 = 0）

命令（QC-F-07；决策 19 `--exclude=ci.yml` 同构）：

```bash
git grep -I -n -E 'D:\\|C:\\|/Users/' -- . \
    ':(exclude).planning/**' ':(exclude).github/workflows/ci.yml'
```

结果：无命中（exit=1，grep 零命中）。tracked 面 − `.planning/`（编排层文件路径引用合法）
− ci.yml 自身（检测正则字面量唯一合法引用处）= 发布面 repo 外绝对路径 = 0。
CI 固化 = F01 static-checks job "G8 步骤 4 绝对路径 grep" 步骤（PR#28 pass 1m31s）。

判定：**PASS**

## 四步结论

| 步骤 | 本机预演 | CI 承载（PR#28 run 50468781443） |
|---|---|---|
| 1 pip show Location | PASS（repo 内 .venvs/pyrit） | smoke-test pass 55s |
| 2 run.py 全链 | PASS（RC=0，完整证据包） | evidence-drill pass 59s |
| 3 结构+四态+黄金 | PASS（链 ok + V4 True/True） | smoke-test（test_evidence_core）pass |
| 4 绝对路径 grep | PASS（零命中） | static-checks pass 1m31s |

**G8 四步全过（本机 + CI 双口径）**。R1-02 冻结偏差（§7.5 字面命令 + F03 `--target`
目标名写法）已于 v6.8 按 §0.4 升版修复（用户拍板，决策 48）——§7.5:534 命令字面更新为本留档
实测形态，行为规格零差异，实现零改动。
