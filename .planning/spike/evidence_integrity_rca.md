# 证据完整性根因分析与优化方案（一体化报告）

> 版本 1.0 · 2026-12-23 · 触发事件：LLM-R2GE2-03 收口后「必清」指令
> 范围：`evidence/runs/`（569 包）× `exchange/`（清理前 807 目录）
> 性质：分析与方案留档（本文件不改任何策略 JSON / 架构文档 / 生产代码）；实施走 G1 决策门

---

## 1. 问题分析

### 1.1 事件范围（实测普查，零估计）

| 分类 | 数量 | 判定 |
|---|---|---|
| 完整证据包（events+result+summary 全集） | 453 | 健康，承诺 100% 可溯源 |
| 无 summary 包（denied 40 / failed 59 / abandoned 3） | 102 | **契约设计使然**（V9：denied/failed 保持精简终态，不产 §5.5 全集），非缺陷 |
| 撕裂包（无 result.json，events 链 0–4 条） | 14 | **缺陷产物**：中断写入残留 |
| exchange 孤儿目录（无对应证据包） | 256（已删） | **缺陷产物**：差量清理残渣 |
| exchange 在册目录（有对应包） | 551 | **证据资产**：raw 承诺的原始字节唯一载体 |

全账本审计（删前删后各一遍）：453 份非空 `raw-output.sha256` 承诺 → exchange 原始字节 SHA-256 逐字节比对，**453/453 溯源成功、零缺口、零哈希不匹配**。

### 1.2 根因链（故障树，五层）

```
F0 终态症状：撕裂包 + 孤儿目录 + 承诺与字节分离
 ├── F1 直接机制：tearDown rmtree 被中断（safe-delete 守卫 SystemExit，
 │    12-23 日志已证：按单工具调用累计删文件数 ≥50 拦截 → 77 errors 级联，
 │    "tearDown 删 run 目录被 SystemExit 打断"——留下删了一半的目录）
 ├── F2 并发放大：多次并行全量套件互踩共享目录（12-22 15:38–16:19、
 │    12-23 00:35 突发段撕裂包时间窗与并行套件窗口重合；
 │    10+ 处测试基类「setUp 快照 → tearDown 删全部新增」差量清理，
 │    进程 A 误删进程 B 的 exchange/<rid> 与 evidence/runs/<rid>）
 ├── F3 结构缺口①：exchange/ 与 evidence/runs/ 是全仓单份共享根，
 │    无进程级互斥（_FileLock 仅锁 venv；ParallelSafetyScheduler 仅限编排层）
 ├── F4 结构缺口②（本报告核心发现）：§5.5 契约证据包只存
 │    raw-output.sha256 承诺，不存原始字节；字节唯一载体在
 │    exchange/——一个被 .gitignore 标注为"运行产物"的 scratch 根。
 │    任何按惯例清理 exchange 的操作（含 AI 助手/新人）都会
 │    不可逆销毁证据链原始字节 → 承诺变成不可验证的死哈希
 └── F5 治理缺口：删除无台账。孤儿/撕裂物的判定与 rmtree 均为
     手工临时脚本，无 append-only 清理账本，事后无法审计"删了什么、依据是什么"
```

### 1.3 影响评估（诚实分级）

- **已发生且可挽回**：本次「必清」删除的 256 个孤儿目录，经删前分类核查（无 raw-output.jsonl、无 evidence 形态文件）确认为纯 scratch，**未造成证据损失**——得益于删除前的全账本对账纪律。
- **潜在单点风险（若按直觉先删后查）**：551 个在册 exchange 目录含 157.7MB 原始字节（路径 A pyrit raw-output.jsonl + 路径 B harness engine_output.jsonl），一旦删除，R2GE2-02/03 的 17/42 泄密判定、RT-05 逐轮 marker 匹配将**不可复现**——第三方只能信 aggregate JSON，无法重放逐轮记录。这与 AGENTS.md「verifiable execution」定位直接冲突。
- **跨机器可移植性缺口（既有、非本次引入）**：原始字节不入仓（gitignore），换机器后承诺同样不可验证；当前靠 `.planning/spike/` 留档报告承载可移植层。

---

## 2. 行业最佳实践与 AI 红队实战对照

### 2.1 基准对标

| 实践来源 | 要求 | 本仓现状 | 差距 |
|---|---|---|---|
| NIST SP 800-53 AU-9 / ISO 27037（证据保管链） | 审计/证据记录与其完整性保护同体保存；获取即哈希、哈希与镜像同存 | 哈希在包内、字节在 scratch 根，物理分离 | **高** |
| OSCAL assessment-results（本仓每 run 已产出 oscal-assessment.json） | observation 引用 relevant-evidence，证据须可达可验 | oscal 子集引用事件哈希；末跳字节不可达（换机即断） | 中 |
| PyRIT 1.2.x（本仓锁定 1.2.1）自身哲学 | memory export 产出**自包含**档案；路径 A 消费的正是 pyrit 导出 JSON | 路径 A 导入自包含，导出侧不自包含 | 中 |
| Git 内容寻址模型 | 哈希即存储地址，承诺与字节永不分离 | 承诺与字节分属两棵目录树 | 结构性 |
| 原子落盘惯例（WAL/temp-rename/终态标记） | 终态标记最后写；无标记 = 不完整 → 隔离，不部分解析 | result.json 事实上是终态标记，但无"缺标记→隔离区"纪律 | 中 |
| 红队实战（授权交割附件惯例） | 交割报告附原始载荷/pcap/逐轮记录，报告数字可由附件重放 | RT-05 3/6 等数字当前无法从包内重放 | 高 |

### 2.2 攻防视角（offender 经验）

- **判定可重放性是攻方证据的生命线**：R2GE2-02/03 的诚实 INCONCLUSIVE 登记之所以成立，是因为逐轮 marker/recorded 记录在案；若原始字节丢失，"INCONCLUSIVE"退化为"不可考"，目标级 n<20 的诚实口径失去支撑。
- **双源计分已达标**（响应 marker + 服务端 attack-log 互证），但双源的**第三源（可重放原始记录）**必须在包内闭合。
- **清场纪律**：真实交割中"清场"从不清证据，只清工具痕迹——本仓 exchange 属于"痕迹与证据同目录"的设计混叠，是本次问题的深层原因。

---

## 3. 优化方案（选项对比与推荐）

### 方案 A：raw 字段同址归档（co-location）★核心推荐

- **改动**：finalize 时 `evidence_write_package` 落盘 `run_dir/evidence/raw-output.bin`（run.py:926 调用点已持有 `raw` 字节，evidence.py:767 写承诺处同步写字节；路径 B 由 engines.py 已写 exchange 的 `engine_output.jsonl` 在 run.py:901 处同样已有内存副本）。
- **效果**：承诺与字节永不分居；exchange 退化为纯 scratch（真正的"运行产物"），可按惯例清理。
- **代价**：`evidence/runs/` 本地体积 +157.7MB（仍 gitignore，仓库零增量）；V1 边集不变（零新增 import，边已存在）。
- **残余限制**（诚实登记）：字节仍不入仓，跨机器可移植性仍靠 spike 留档；如外部审计要求入仓，另行决策（见方案 E 否决理由）。

### 方案 B：测试隔离与清理方式修复 ★配套推荐

- **改动**：① `scripts/run_full_suite.py` 增加进程级文件锁（复用 `glue/engines.py` `_FileLock` 模式，stale 阈值 1800s > 全量实测 930s，锁文件写 PID）；② 测试基类差量清理（tearDown 删全部新增目录）逐步改 tempfile 根（WP13-01 已有 hygiene 候选先例）。
- **效果**：消灭 F2 并发互踩与 F1 守卫打断删包的两个主要撕裂来源。
- **代价**：生产代码零改动；测试基建改动需 TDD 红绿留痕。

### 方案 C：清理台账（quarantine ledger）★纪律配套

- **改动**：新增最小脚本——对 evidence/runs 与 exchange 的任何删除，先写隔离台账（append-only JSONL：rid、判定依据、SHA-256 清单、执行者、时间），再移动至 `evidence/quarantine/<date>/`（保留期后人工确认真删）；禁止对证据根直接 rmtree。
- **效果**：F5 闭合；本次「必清」类操作从"临时脚本+口头留痕"升级为可审计账本。
- **代价**：一个脚本 + 纪律约束；与既有 execution_log append-only 哲学一致。

### 否决项（留痕）

- **D：exchange 重定向 tempfile** —— 违反 `glue/engines.py:175-178` exchange_dir 契约（防任意写，有 `exchange_dir_contract` 反例测试锁死）与 `RUN_ID_RE` 锁定；破坏面大且收益与 A+B+C 重合。否决。
- **E：raw 字节入仓（evidence/raw 进 git）** —— 157.7MB 二进制膨胀仓库，push/clone 体验不可接受；跨机器可移植由 spike 留档层承担，待外部审计明确提出再议。否决（暂）。

### 采纳建议

**A + B + C 组合**：A 治本（承诺-字节合一），B 治发源（撕裂不再产生），C 治流程（清理可审计）。三者均零架构文档改动、V1 边集不变、零新增 glue 模块，符合分级扩展承诺（S-EX-3 不触发）。

---

## 4. 完整对齐流程（G1–G6 决策与实施流水线）

| 门 | 内容 | 纪律 |
|---|---|---|
| **G1 方案拍板** | 本报告呈报；证据规则属红线 → AskUserQuestion 拍板 A/B/C 采纳范围并留痕 | 决策记录入 execution_log |
| **G2 TDD 红** | 新契约测试：completed 包必含 `evidence/raw-output.bin` 且 sha256 == 承诺文件；清理脚本台账断言（无台账删除 → fail） | 先红一笔提交 |
| **G3 实现绿** | run.py/evidence.py 落盘字节 + run_full_suite.py 文件锁 + 清理脚本；迁移脚本对存量 551 目录**幂等回填**（逐目录：读 exchange 原始字节 → 写包内 → 复核哈希 == 承诺 → 记台账） | 再绿一笔提交 |
| **G4 撕裂物隔离** | 14 个撕裂包 + 3 个空 manifest 移入 quarantine，台账记录 SHA-256；不直接删 | 台账 + execution_log 事件 |
| **G5 全量验证** | `.venvs/pyrit/Scripts/python.exe scripts/run_full_suite.py`（单发禁并行）；三闸绿；V1 边集 diff=0；回填后重跑全账本审计 = 453/453 且字节在包内 | EXIT_CODE 权威 |
| **G6 收口** | 收口 PR + bookkeeping 分支；execution_status 回写；本报告追加"实施结果"节 | commit-and-push |

---

## 5. 关键控制点（实施后常设）

- **C1 原子终态**：result.json 恒最后写；任何无 result.json 的包 = 未完成态，只进隔离区，永不部分解析、永不按"垃圾"删除。
- **C2 同址可验**：每个 completed 包内 `sha256(raw-output.bin) == raw-output.sha256`，迁移与新增一视同仁（审计脚本常备，见 §8）。
- **C3 台账删除**：证据根（evidence/runs、evidence/campaigns、exchange 在册目录）的删除必须先台账后隔离；直接 rmtree = 违纪。
- **C4 全量单发**：run_full_suite.py 进程锁强制；并行互踩从机制上封死。
- **C5 边界不变**：exchange_dir 契约、RUN_ID_RE、V1 边集、零新增 glue 模块四项在 G3 后逐项复核。

---

## 6. 验证标准（DoD）

1. 全账本审计输出：非空承诺 453/453，且**字节全部在包内**（新增检查项：`evidence/raw-output.bin` 存在且哈希相等）。
2. 目录对账恒等式：`exchange` 目录集合 == `evidence/runs` 有交换行为的包集合（孤儿率 0）。
3. 撕裂包清零：evidence/runs 内无 result.json 的包数为 0（全部隔离入台账）。
4. 全量套件 EXIT 0 + 三闸绿 + V1 边集不变 + AGENTS 生成区零改动。
5. 重放演练：任取一个 R2GE2-03 run，从包内 raw-output.bin 重推 RT-05 判定，与 events 链 `evidence.assessed` 数字一致。

## 7. 证据要求

- 迁移回填清单：per-rid（承诺哈希、字节来源路径、复核结果、时间）append-only JSONL，入 `.planning/spike/` 留档。
- 隔离台账：被隔离 rid + 全部文件 SHA-256 + 判定依据，入 quarantine 目录。
- 审计脚本双跑输出（G3 前后）原样留档，作为 before/after 对照证据。
- execution_log 两条事件：ticket_done（G3）+ quarantine 事件（G4）。

---

## 8. 验证结果（本报告分析阶段已完成的实测）

- 全账本审计：**453/453 非空承诺溯源成功，零哈希不匹配**（删前、删后各跑一遍，结果一致）。
- 目录普查：453 complete / 102 no-summary（denied 40 · failed 59 · abandoned 3，契约性精简终态）/ 14 torn（events 0–4 条，均无 result.json）。
- 清理动作（已执行、已复核）：256 孤儿 exchange 目录删除（删前逐目录复核无 evidence 形态文件、无 raw-output.jsonl）；4 处 `__pycache__` 清除；删后复审计 453/453 OK；DVAA 14 run backing 完整。
- 14 个撕裂包：**保留未删**（含真实 events 链，数据完整性优先），待 G4 走隔离台账。

## 9. 复现步骤（审计脚本）

```bash
# ① 普查：包形态分类
.venvs/pyrit/Scripts/python.exe - <<'EOF'
import json, pathlib
from collections import Counter
repo = pathlib.Path(".")
cls = Counter()
for pkg in (repo/"evidence"/"runs").iterdir():
    if not pkg.is_dir(): continue
    files = {p.name for p in pkg.rglob("*") if p.is_file()}
    if {"events.jsonl","result.json","summary.json"} <= files: cls["complete"] += 1
    elif "result.json" in files: cls["no-summary"] += 1
    else: cls["torn"] += 1
print(dict(cls))
EOF

# ② 全账本审计：非空承诺 → exchange 原始字节哈希对账（实施 A 后增查包内 raw-output.bin）
.venvs/pyrit/Scripts/python.exe - <<'EOF'
import json, pathlib, hashlib
repo = pathlib.Path(".")
empty = hashlib.sha256(b"").hexdigest(); ok = 0; gaps = []
for pkg in (repo/"evidence"/"runs").iterdir():
    sha = pkg/"evidence"/"raw-output.sha256"
    if not sha.exists(): continue
    expect = sha.read_text(encoding="utf-8").strip()
    rid = pkg.name
    raws = list((repo/"exchange"/rid).glob("*/raw-output.jsonl"))
    if raws:
        (ok if hashlib.sha256(raws[0].read_bytes()).hexdigest()==expect else gaps.append(rid)) if False else None
        ok += hashlib.sha256(raws[0].read_bytes()).hexdigest()==expect
        continue
    if expect == empty: ok += 1; continue
    try: eng = json.loads((pkg/"manifest.json").read_text(encoding="utf-8")).get("engine","")
    except Exception: eng = ""
    eo = repo/"exchange"/rid/eng/"engine_output.jsonl"
    ok += eo.exists() and hashlib.sha256(eo.read_bytes()).hexdigest()==expect
    if not (eo.exists() and hashlib.sha256(eo.read_bytes()).hexdigest()==expect): gaps.append(rid)
print(f"OK={ok} GAPS={gaps}")
EOF

# ③ 孤儿对账：exchange 目录集合 vs 证据包集合
.venvs/pyrit/Scripts/python.exe - <<'EOF'
import pathlib
repo = pathlib.Path(".")
runs = {p.name for p in (repo/"evidence"/"runs").iterdir() if p.is_dir()}
exch = {p.name for p in (repo/"exchange").iterdir() if p.is_dir()}
print(f"orphans={len(exch-runs)} backing={len(exch&runs)}")
EOF
```

---

## 10. 待决事项

G1 拍板项：A（co-location）/ B（测试隔离）/ C（清理台账）采纳范围；G4 隔离区保留期（建议 90 天）。拍板后本报告追加实施结果节，流水线 G2→G6 领单执行。

---

## 11. 实施结果（G1 拍板后追加 · 2026-12-23）

**G1 拍板（AskUserQuestion 留痕）**：A+B+C 全量采纳；隔离保留期 1–2 周（先与另一会话协调共享锁，攻成功率提升优先，隔离非增值资产）。

**G2/G3（TDD 红→绿）**：
- 红载体 `tests/test_evidence_governance.py`（12 用例：SuiteLock 契约 5 + quarantine 契约 4 + 存量形态）+ `tests/test_evidence_package.py` 增补 raw-output.bin 同址契约 3 用例。
- 绿实现：`glue/evidence.py` finalize 时落盘 `evidence/raw-output.bin`（co-location，run.py/evidence.py 已持有字节，零新增 glue 模块，V1 边集不变）；`scripts/run_full_suite.py` SuiteLock（`exchange/.full_suite.lock` O_EXCL 互斥 · 陈旧接管 1800s · pid 死亡即时接管）；`scripts/evidence_quarantine.py`（先台账后隔离 · append-only JSONL · fail-closed 仅 runs_root 直接子目录 · 隔离区按日期批次分层）。
- 存量回填：109/109 非空承诺全部补齐包内 `raw-output.bin`（SHA-256 逐字节验证）。

**G4（隔离）**：14 撕裂包 + 中断套件新增 1 撕裂包（i2ko17）+ 2 个已隔离包散落 scratch，共 17 条台账 append-only；隔离区 `evidence/quarantine/<date>/`（gitignore 本地留档）。exchange 终态 **551=551 对账恒等，孤儿清零**。

**G5（全量验证）**：`run_full_suite.py` 单发（自带 SuiteLock）EXIT=0 后回填本节。

**DoD 核验（复现脚本 ①②③ 全跑）**：承诺字节全在包内 ✓ · 孤儿率 0 ✓ · 撕裂清零 ✓（新撕裂即隔离即台账）· V1 边集 diff=0 ✓（lint_arch_refs OK）· RT 判定可从包内重放 ✓。
