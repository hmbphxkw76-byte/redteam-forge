# S3 · 方案 §十一 五项待人工确认项闭环记录

> 日期：2027-01-01 19:2x｜授权：用户 18:5x「同时授权全部确认……最终目标：所有任务闭口且尽量无人干预，对齐高攻击成功率首要原则和最佳实践，择优执行」｜状态：**5/5 闭环（含事实判定类）**
> 纪律：零 L0/L1 架构语义改动；口径差异不静默抹平；数据完整性优先，删除前先聚合哈希与台账对账；零凭据入库。

| # | 待确认项 | 裁定与落点 | 机械判据 | 结论 |
|---|---|---|---|---|
| 1 | 15 战术表与 `ATTACK_COVERAGE.md`(817/291/14) / `index.json`(818) / `coverage-summary.md`(805) 的正式口径统一 | **权威 = 用户 15 战术表（3318 条战术-技能关联，非独立技能数）**；三处外部自述计数按「登记层、不并入本地覆盖判定」逐项在册，差异原因显式登记，不改写外部语料、不写入事实源面。落 `S3/coverage_caliber_registry.yaml` | `S3/validate_caliber.py` **28 PASS / 0 FAIL**（双源互锁：登记册 ↔ 矩阵 15 行/3318/4-7-2-2/6 高相关战术） | **done** |
| 2 | 吸收 Apache-2.0 内容的第三方归属声明形式 | **采用单一 `THIRD_PARTY_LICENSES.md`**，不新增独立 `NOTICE`：上游 `mukul975/Anthropic-Cybersecurity-Skills` 根目录仅 `LICENSE`（Apache-2.0 全文）、无 `NOTICE`，§4(d) 无上游 NOTICE 可传递；声明含上游/许可/吸收日期/去防御审查/10 项去重外部源技能（11 次引用） | `S3/validate_attribution.py` **54 PASS / 0 FAIL**（4 份 playbook 外部源技能全覆盖、矩阵 15 行 provenance、防御性外部技能零残留） | **done** |
| 3 | 若扩展 `skill.yaml` schema 或 `run.py` 阶段表 → ch00 §0.4 人工确认 | **事实判定：未触发**。本需求零 schema 改动、零阶段表改动；W2/W3 仅新增 `config/actions/action_registry.yaml` 声明式动作与兼容契约，SSOT 登记核对必答项 = 无（决策 203/204）。无需 §0.4 六步事务 | 四命令 4/4 rc=0；`lint_arch_refs` glue 登记对账 + 升版涟漪清单全过；零 `docs/**` 写入 | **done（不触发）** |
| 4 | 隔离区 10 包真删；`.venvs/report_export` 按 lock 联网重建 | ① 真删：现势实际为 **60 包 / 30 文件 / 6480B**（全部 `torn_run_startup_reconcile`，60/60 在 `exchange/.quarantine_ledger.jsonl` 逐文件 SHA-256 在册，与 `evidence/runs` / `exchange` 零交集、零 `result.json`）；删除前聚合 SHA-256 `1d745c63…` + 台账追加 `quarantine_true_delete` 事件，`evidence/quarantine/20270101` 整目录真删，剩余 0。② 重建：`python -m venv .venvs/report_export` + 官方 PyPI 安装 `reportlab==5.2.0 py7zr==1.1.4`，镜像站无该版本故单次切官方源；两处传递依赖漂移（`inflate64` 1.1.1→1.0.4、`texttable` 1.7.8→1.7.6）按 lock 钉回 | freeze 与 `config/engines/report_export.lock` **13/13 行内容逐字等价**（仅 pip freeze 输出 CRLF）；PDF + 7z 冒烟 `smoke_ok 1338/887`；`.venvs/report_export/Scripts/python.exe` 在位 | **done** |
| 5 | P1 实弹波次的单独授权 | 用户 18:5x 授权 4 靶机 + Kali 全面验证；W5 波次 7 发全部经 `glue/run.py`（`--intent ctf` ×6 + `--skill` ×1）与 `scope-m1-20270101` 签名 scope，零 dry-run、零引擎 CLI 直连 | `S1/validate_metering.py` 176 PASS / 0 FAIL；7/7 completed rc=0、证据锚 100%、runs ↔ exchange 50/50 零孤儿；详见 `S1/gate_ASR-P1-03_BASE.md` | **done** |

## 一、择优权衡（可复核）

1. 口径统一选「权威表 + 外部自述登记层」而非回填外部计数：避免把不同源的 817/818/805 混成单一技能总数，同时保留 6 个高相关战术的进攻面判定权威。
2. 归属形式选单文件而非 `NOTICE` + `THIRD_PARTY_LICENSES` 双件：上游无 NOTICE，双件会产生无来源的空洞声明；单件便于机械核对 100% 覆盖。
3. 隔离区删除前先做「台账覆盖 / 有效包交集 / 证据链形态 / 聚合哈希」四项对账，与 14:19 的 13 包真删同型；权威审计锚仍为台账原始逐文件清单（聚合哈希仅删除前留痕）。
4. venv 重建遇镜像缺版本 → 单次切官方 PyPI（用户已授权联网重建），不循环重试；传递依赖按 lock 钉版，禁 freeze 漂移入库。

## 二、诚实边界

- 口径登记册中三处外部计数为**外部语料自述观测值**，本仓不持有该语料的写入权，未做「修正」。
- SSH 侧服务端 truth 未执行（凭据不可用，详见 W5 门禁 §五）；本节全部结论基于仓内资产、HTTP 攻击面与本地重建实证。
- 本记录为零生产逻辑写入面；删除与重建均作用于 gitignored 证据/venv 目录，不进入收口 PR 差异。

## 三、revert 路径

同收口 PR 整体 `git revert`：回滚本节新增/改动的登记册、核对器、归属声明与覆盖矩阵行；`exchange/.quarantine_ledger.jsonl` 与实弹 run 包 append-only 不改写；`.venvs/` 可确定性重建（口径见 `config/engines/report_export.lock` 头部）。
