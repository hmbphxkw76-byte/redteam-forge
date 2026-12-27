# CI 与同类流程「重复全量重算」最优解决方案（2026-12-27）

> 载体：`.planning/skills/ops-improvement-loop/SKILL.md`（P0–P6 主循环）+
> `dev-workflow`（TDD 红→绿 / 双轴评审 / 单写者 bookkeeping）+
> `night-relay-ops`（锁互斥 / PR 收口 / 故障决策表）+
> `day-shift-ops`（G5 交接预检）· `arch-ssot-governance` 仅在写 `docs/**` 时启动。
> 优先级（用户 2026-12-27 15:57 裁定）：**数据完整无缺 > 对齐最佳实践 > 效率提升最大化**。
> 范围：仅限本会话上述优化；零攻击面资产改动、零真实靶场交互、零凭据触碰。

## 〇、P2 自动决策（依 AGENTS.md Decision Autonomy 自主择优，减少人工干预）

| 组 | 裁定 | 依据（优先级） |
|---|---|---|
| ① venv 安装方式 | **批准 `pip --no-index --find-links .wheelhouse -r config/constraints.txt`**（P4 实测后修正，见 §二·2.2 关键发现）；`config/constraints.txt` 保持唯一基线，`pyrit.lock` 仅作 Windows 快照子集审计；每次仍 `python -m venv` 现场新建 | 数据完整性：平台闭包语义不变 + 基线/覆盖机械校验 + dry-run 可满足性；最佳实践：消除在线解析不确定性；效率：在线 metadata 归零 |
| ② 决策 165 红线 | **不触红线**，接受单步 80–85%（不启用 O2 安装态缓存 / 单建共享） | 数据完整性优先于效率；防安装态残留污染设计不破 |
| ③ 四 job / 必检 | **保持四 job id、needs 链、`main` 四条 required checks 与 `strict: true` 全不变** | 数据完整性：回归保障零降；效率让位 |
| ④ 本地全量 | **批准 worktree 分片并行**（`--shards N`），零 glue 代码 / 零 V1 边集改动；分片用例总数必须等于全量基线，任一失败即整单失败 | 数据完整性：物理隔离 + 全覆盖聚合；效率：目标 −60~70% |

未获批的备选（O2 安装态缓存、合并 job + 动态必检、env 覆盖 `RUNS_ROOT`/`EXCHANGE_ROOT`）本会话不实施，保留为后续变更控制候选。

## 一、实测基线（逐字保真，2026-12-27 近 8 次 CI run）

run 集合：`52073956380 / 52073291873 / 52072345395 / 52067477860 / 52066880383 / 52066251063 / 52066222913 / 52064295093`

- `static-checks` 110–176 s（均值 150.0 s）；步骤 9「单元级测试全量（engines.yaml schema 校验 QA-B-03 + V14 单点 + R5/R9 枚举/snake_case + V11/V7/V9/V1 单测级）」`ci.yml:108`，命令 `python -m unittest discover -s tests -v`，103–165 s（均值 **140.9 s**，占 job 94%，其余 10 步合计 7–11 s）；run `52073291873` = `Ran 1801 tests in 161.972s`；V16 步骤另跑 `test_payload_registry.py` 23 用例 0.340 s。
- 耗时归因（同 run，1796/1801 可解析事件，合计 163.4 s）：`orchestration` 80.1 s / 910、`engines` 42.8 s / 269、`entry` 32.2 s / 204、`evidence` 5.0 s / 208、`framework` 2.8 s / 136、`governance` 0.5 s / 69。1391 用例（77.4%）单条 <0.05 s 合计仅 2.4% 时长；Top 50 慢用例占 62.0%；最慢 `entry.test_v15_acceptance.TestV15CarrierRerun.test_v15_3_4_5_6_carriers_rerun_green` **22.7 s（13.9%）**，子进程复跑 `engines.test_engines_path_b` / `test_mcp_harness_engine` / `test_engines_system_runtime`（三模块在同一步 discover 中已执行）；`test_output_truncated_at_50mb` 6.8 s；全仓约 125 处 subprocess 调用点。
- `smoke-test` 重建（`ci.yml:200`）37–60 s（均值 **49.9 s**，占 job 约 96%；真测试 8+35 用例 1.25 s）；`evidence-drill` 重建（`ci.yml:258`）35–56 s（均值 **43.6 s**，占 job 约 96%；真测试 20 用例 1.77 s）。
- 单次 warm 重建拆解（run `52073291873` smoke-test）：`python -m venv` + pip 引导 ≈3.2 s；**125 次 `.whl.metadata` 在线拉取 ≈8.8 s**（`--find-links` 叠加源而非 `--no-index`）；125 wheel 下载 + 解包 ≈38.2 s。wheelhouse 缓存 252,257,767 B；大包 pyarrow 62.7 MB / scipy 35.3 MB / numpy 15.7 MB / pyrit 18.8 MB；`config/engines/pyrit.lock` 128 个精确 pin、零环境 marker；两 job 每 run 合计安装 **256 包**，仅服务 **63 条 3 s** 用例。
- CI 触发 `on: push branches [main]` + `on: pull_request`（无 `paths` 过滤）；`concurrency.cancel-in-progress: true`；`main` protection `required_status_checks` = `["static-checks","arch-docs-consistency","smoke-test","evidence-drill"]`，`strict: true`；当前已注册 automation 数 = 0。
- 同类流程：本地全量 920.225 s（F3）/ 1020.467 s（决策 143）/ 1043.024 s（决策 126）/ 955 s 级（决策 166），约 CI 的 **6.2 倍**；`preflight_check.py` C 项对 `.planning/execution_log.jsonl`（291 行 / 233,268 B）全量逐行 JSON 解析、B 项 5 次独立 `git check-ignore` 子进程；`handoff_gate.py` G5 调用同一 preflight；`night-relay-ops` 决策表 18 行实测先例。
- 历史锚点：`c738a5b`（B07 / QA-B-03 校验器落 `tests/`，不建 `config/engines.schema.json`）、ADR-004、QA-B-05（freeze 128 行一致）、G8 步骤 1（Location 断言）、决策 42（V15 子进程隔离 fail-loud）、决策 165（wheelhouse 层 +「venv 现场新建永不缓存」；O2 互斥弃用）、决策 166（fan-out + O3 三载体聚合；四 job id / 必检清单零变化）、决策 167（validate_skill glob 全接入）；RCA 方案 B（全量单进程互斥锁，`evidence/runs` 与 `exchange` 共享目录禁并行互踩）。
- 端到端天花板：当前关键路径 ≈212 s；两单步各降 90% 后仍受 4 job 启动、2× checkout、setup-python、cache restore、测试执行约 20–30 s 固定开销限制 → 约 45–55 s（−75~79%）。端到端 90%（≤21 s）须减少 job 数与必检上下文，本会话不实施。

## 二、改动设计（按数据完整性优先排序）

### 2.1 Tier 选测（步骤 A）

新载体 `scripts/ci_test_selector.py`（stdlib only）：

- `changed_paths` 来源：PR = `git diff --name-only origin/$BASE...$HEAD`；push = `git diff --name-only $BEFORE...HEAD`；**任何 git 失败、空 diff、未知路径、未知事件 → 回退 full**（fail-closed，禁止静默跳过回归）。
- **Tier-0**（纯 `.planning/**`、`docs/**`、`*.md`、决策 / 台账类）→ 常驻快速集 `FAST_TEST_FILES`，精确覆盖步骤名所示 QA-B-03 / V14 / R5·R9 / V11·V7·V9·V1 单测级；V2/G1/G8/版本/validate_skill/V16 六道静态门禁**一律保留不变**。
- **Tier-2**（`glue/**`、`config/**`、`tests/**`、`scripts/**`、`.github/**`、`.agents/**`、`rules/**` 或任何未识别路径）→ **完整 `discover -s tests -v` 原命令**，用例数不得缩水（≥1801）。
- 执行方式：按文件逐个 `unittest.TestLoader.discover(pattern=文件名, top_level_dir=tests)` 组合 TestSuite，`TextTestRunner(verbosity=2)`，退出码 = `not result.wasSuccessful()`；输出 `Ran N tests` 供机械对账。
- `main` 推送与代码 PR 天然走 Tier-2 全量兜底；路径过滤不改变四 job / 必检清单（strict=true 下不产生 skipped check）。

### 2.2 离线解析安装（步骤 B）

- **P4 关键发现（数据完整性优先的口径修正）**：`config/engines/pyrit.lock` 头部自述为 Windows `.venvs/pyrit` 的 `pip freeze` 快照（含 `pywin32==312`）；Linux runner 由 `pip wheel -r config/constraints.txt` 温化的 wheelhouse 实含 **250 个 wheel、较新传递闭包**，逐包比对后 **25/128 个 lock pin 无对应版本**（`mcp==2.3.0` vs 2.4.1、`fastapi==0.168.3` vs 新版等）。因此「以 pyrit.lock 作 `--no-deps --no-index` 完整闭包输入」在 Linux 上不可执行且会制造 CI 红；原方案据此修正为下面口径。
- warm path 两处统一：`python -m venv .venvs/pyrit` → `pip install --no-index --find-links .wheelhouse -r config/constraints.txt`（**仅把 `--find-links` 叠加源改为纯离线解析**，安装语义与在线完全等价、无平台漂移），随后 `pip freeze | grep -qx 'pyrit==1.2.1'` 断言基线落实。
- 新载体 `scripts/verify_install_closure.py`：`constraints.txt` 精确锁 ⊆ `pyrit.lock` 且逐字相同（唯一基线权威）；lock 全为 `==` 精确 pin、零 marker、零重复；wheelhouse 中每个**基线 pin** 有对应 wheel（PEP 427 文件名归一化，连字符发行名转义还原）；任一违反 exit 2（fail-closed）。**lock 不作 Linux 完整闭包**。
- 传递闭包离线可满足性由 CI 的 `pip install --dry-run --no-index --find-links .wheelhouse -r config/constraints.txt` 证明；失败时 smoke 重新温化、evidence 在线回退。
- cold-or-stale path（首轮 / 驱逐 / `restore-keys` 前缀回退到过期 wheelhouse）：闭包校验不过时，smoke 仍为唯一温化权威（`pip wheel -r config/constraints.txt -w .wheelhouse` 后重新校验，仍不过才 `exit 1`）；evidence 只读消费者回退原在线安装，不抢温化权威、不写缓存、不制造 CI 红噪声。
- G8 步骤 1 Location 断言、ADR-004 隔离、`constraints.txt` 唯一基线、决策 165「venv 现场新建永不缓存」四项零变化。

### 2.3 去重复跑（不改回归语义）

- `test_v15_3_4_5_6_carriers_rerun_green`（22.7 s）：**本会话不实施**。P4 前置判定显示任何收敛都会削弱决策 42 的「独立解释器子进程实跑三载体 + `Ran ≥35` 下限 + fail-loud 详情」回归语义；按「数据完整无缺 > 对齐最佳实践 > 效率提升最大化」裁定，保留 22.7 s 复跑，登记为后续可单列的独立 V15 验收 job 候选（需变更四 job 拓扑，P2-③ 未批准）。
- V16 步骤与全量 discover 对 `test_payload_registry.py` 的 0.340 s 重复：收益低于改动风险，**本会话不动**（避免为效率牺牲数据完整性）。

### 2.4 本地全量分片

- `scripts/run_full_suite.py` 增 `--shards N` 父编排 + `--shard-index I` 子模式；分片按 `tests/**/test_*.py` 排序后确定性取模，父进程聚合校验「分片用例总数 == 全量基线文件集全覆盖」+ 全片 exit 0，否则整单失败。
- 每片独立 `git worktree add --detach` 于 `.workbuddy/full_suite_shards/`（gitignore 面），`REPO = Path(__file__).resolve().parents[1]` 使 `RUNS_ROOT`/`EXCHANGE_ROOT` 随 worktree 自然隔离 → **零 glue 代码、零 V1 边集改动**；各片复用主仓 `.venvs/pyrit/Scripts/python.exe` 绝对路径；`build_clean_env` 三变量摘除 + `PYTHONPATH=""` 语义不变。
- 清理纪律：仅当 worktree `git status --porcelain` 为空才 `git worktree remove`（禁 force），随后 `git worktree prune`；`SuiteLock` 与 1800 s 陈旧阈值契约不变。

### 2.5 治理脚本增量化（旧错必失败）

- `preflight_check.py` B 项：5 次独立 `git check-ignore` → 单次 `git check-ignore --stdin`（同口径逐路径判定）。
- C 项：利用 append-only 特性，以 `.workbuddy/ledger_checkpoint.json`（gitignore 面）记录「已校验前缀字节数 / 前缀 SHA-256 / 行数 / prev_id / prev_ts / ts_regress」，仅当**文件前缀哈希与长度均自洽**时增量解析新增段；前缀被改写 / 文件截断 / 检查点损坏 / 任何解析异常 → 全量逐行解析并重建检查点。损坏行、`decision_id` 回退仍必须 FAIL（旧错必失败 L2 硬判据）。
- `handoff_gate.py` G5 与部署前 S4 的重复 preflight：保留两次调用但由 preflight 自身检查点机制摊薄 C 项成本，不改 G1–G6 门序与判定语义（数据完整性优先于消除调用）。

## 三、验收矩阵（可机械核对）

| 项 | 基线 | 目标 | 判定方法 |
|---|---|---|---|
| 步骤 9（代码 PR / main push） | 140.9 s / 1801 tests | `Ran N` ≥1801、零漏测 | CI 日志 `Ran .* tests` |
| 步骤 9（纯文档 / 台账 PR） | 140.9 s | ≤14.1 s | ≥5 次 run 步骤级时间戳 |
| smoke 重建 | 49.9 s | ≤10 s（≥80%；不触红线的诚实口径） | 同上 + `Downloading *.whl.metadata` 计数 = 0 |
| evidence 重建 | 43.6 s | ≤10 s（≥80%） | 同上 |
| freeze 等价 | QA-B-05 | `pip freeze` 含基线 `pyrit==1.2.1`；`constraints ⊆ pyrit.lock` 逐字一致 | CI 闭包校验载体 + freeze grep |
| 本地全量 | 920–1043 s | 分片降 ≥60% 且 EXIT 0、用例数不缩水、零残留 worktree | 单发 vs 4 片墙钟对比 |
| 治理脚本 | C 项全量解析 / B 项 5 子进程 | B 项 1 子进程；C 项增量且真实损坏行仍拦截 | 定向契约测试 + 旧错复跑 |
| 门禁 | 四 job 全绿 | `validate_skill` 8/8、三闸 exit 0、`terminal_state_check.py` exit 0、本地全量 EXIT 0、四 required checks 全绿 | 见 P4/P5 记录 |

**回滚路径**：`ci.yml` 单文件还原即可撤销 2.1/2.2；`scripts/run_full_suite.py` 不发生 `--shards` 参数时行为与旧版逐字等价；检查点文件位于 gitignore 运行面，删除即回退全量解析。

## 三·B、P4 实测证据（run 52079903091，2026-12-27 08:14Z，四 job 全绿）

| 项 | 实测 | 对基线 | 判定 |
|---|---|---|---|
| 步骤 9（代码 PR，fail-closed full） | 116.0 s / `Ran 1828 tests in 114.813s` / `SELECTOR: tier=full changed=12 reason=fail-closed full` | 1801 → 1828（净增 27 条新契约，零缩水） | PASS |
| smoke 重建（warm path） | 40.0 s（dry-run 闭包证明 ~4 s + 离线解包安装 ~30 s） | 49.9 → 40.0（−20%） | 部分（见下） |
| evidence 重建（warm path） | 45.0 s | 43.6 → 45.0（持平） | 部分（见下） |
| 在线 `.whl.metadata`（安装本体） | 0 次（唯一命中行是 ci.yml 注释文本，非 pip 行为） | 125 → 0 | PASS |
| 闭包校验 | `CLOSURE: constraints=2 pins · lock=128 pins(Windows 快照审计) · wheels=127 entries` → `OK` | — | PASS |
| QA-B-05 | `pip freeze` 含 `pyrit==1.2.1`（基线落实） | — | PASS |

**重建步未达 ≤10 s 的诚实归因（数据完整性优先，不虚报）**：P4 修正后 warm path 从「`--no-deps` 逐 wheel 落盘」改为「`--no-index` 离线解析 + 完整解包安装」，解包 127 包（pyarrow 62.7 MB / scipy 35.3 MB / numpy 15.7 MB）本身约占 30 s，是平台等价性的必要成本；`--no-deps` 路径在首轮 CI 已实测不可行（Windows pyrit.lock 快照 ≠ Linux 传递闭包，23 pin 缺 wheel）。**如需 ≥90%（≤5 s），唯一剩余路径是决策 165 红线内的既有动作集无法达成，须未来以「缓存已安装 venv（O2）」或「uv 并行解包」立项**——本轮 P2-② 已裁定不触红线，如实登记未达项。

**选测器 P4 收紧（本轮红→绿补丁 b9945a4→5336193）**：`.planning/**` 下仅 `.md` 算文档面；治理脚本（`skills/*/scripts/*.py`）与 jsonl 账本等非 .md 一律回退全量——否则只改 `preflight_check.py` 的 PR 会静默跳过 `test_night_relay_skill` 治理回归。

## 四、不动面（红线）

`.agents/skills/` 固定 20 项、冻结载荷核心与 `.txt` 字节、`config/constraints.txt` 与 `config/engines/pyrit.lock` 锁定内容、`docs/architecture/` SSOT 规格原文、ADR-004 / QA-B-05 / G8 步骤 1 / 决策 42 隔离语义 / 决策 165 红线 / 决策 166 四 job 拓扑、`main` 四条 required checks、`glue/run.py` 单一入口、`run_full_suite.py` 三变量净化与互斥锁语义、git hooks。
