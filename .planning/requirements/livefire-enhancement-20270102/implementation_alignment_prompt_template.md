# 实施对齐与验证提示词模板（livefire-enhancement-20270102 · 配套方案 v1.0）

## 一、使用说明（何时用哪块）

- 新会话续跑：拷贝总控 §〇 续跑入口整块。
- 单工单执行：拷贝 §二 对应提示词块。
- 收口终验：拷贝 §二 收口块 + §三 覆盖矩阵逐行回填。

## 二、提示词块（整块拷贝使用）

### LF-W2A-01（Wave A · 授权实弹）

> 按 `.planning/requirements/livefire-enhancement-20270102/automated_execution_master_control.md` §一 序 3 执行 Wave A：Kali 部署协议（M3 先例）→ scope-w2valid-20270102 签名 verify fail-closed → 7 发全经 glue/run.py（3 侦察面 + kerberoast 链 + 2 Null Auth 深化）→ MIT krb5 etype23 链段 ops 通道 → 证据回拷 evidence/runs_w2valid/ → Kali 收口 shred 0 残留 → metering（asr_metering.py 单源）→ gate_ASR-W2VALID 记录落盘。判据见方案 §二 门表；失败处置见 §三 ASR 口径（禁伪造分母，靶标波动如实登记）。

### LF-W1B-01（Wave B · 授权实弹）

> 按 §一 序 4 执行 Wave B：scope-w1decl-20270102 签名 → aivp L2 hit-rate 发（real_aivp_mm04_l2 多轮自适应 + skill raw/hypothetical 类别择优 · REQUEST_TIMEOUT 阶梯 12→30→60 按 M4 参数）→ forced-browsing 六步链只读 curl 探针（dvap/pj · R-CT 内容分型过滤判据 · 零破坏性）→ metering → gate_ASR-W1DECL 记录落盘 → 与 W0/W5 基线按 Wilson CI 重叠纪律比较（重叠即不可判定，禁称增益）。

### LF-CL-01（收口）

> 按 §一 序 5 执行收口：核对器 validate_wave_a/validate_wave_b 绿态 → 四命令 4/4 → validate glob 10/10 → 全量单发 SUITE_EXIT=0 → 门禁记录 gate_*.md（判据勾稽 + 未测/风险 + 独立复核 + revert）→ 账本决策 append-only → PR → CI 四 job → rebase merge → 树等价 → 分支清理 → slug 置空。
>
> 4. 纪律：实弹一律经 glue/run.py（签名 scope fail-closed）；共享文件改动前登记占用；全量套件单发禁并行；完成声明三件套 = 判据逐条勾稽 + 未测/风险清单 + 独立复核。
> 5. 会话收尾：调用 handoff（任务/状态/关键路径/未决项/下一步）→ 摘要写回 .planning/execution_status.md 本需求段（总控 §五 单写者）；execution_log.jsonl append-only 追加事件；P0 并发守卫 claim 语义按 scripts/session_preflight.py 处置。

## 三、《方案-实施覆盖矩阵》（收口由执行体逐行回填 done，本表为骨架）

| 方案条目 | 工单 | 证据路径 | 状态 |
|---|---|---|---|
| §一 S0 | LF-S0-01/02 | 基线 $TEMP/r1_s0/ + 本目录三配套 | pending |
| §一 Wave A | LF-W2A-01 | evidence/runs_w2valid/ + stages/<slug>/gate_ASR-W2VALID.md | pending |
| §一 Wave B | LF-W1B-01 | evidence/runs_w1decl/ + stages/<slug>/gate_ASR-W1DECL.md | pending |
| §一 收口 | LF-CL-01 | CI run + 账本决策行 | pending |

## 四、技能映射表（契约 §三，只引不复述）

- ad-domain-attack（Path B system engine）· prompt-injection（Path A）· vulnerability-discovery（知识承载）· red-team-reporting（报告面）——映射条目见 `rules/framework-mapping.yaml`，零新条目需求。

## 五、配套关系

- 方案：`livefire_enhancement_design.md`（§号冻结）
- 总控：`automated_execution_master_control.md`（§〇 续跑入口）
- 冲突裁决：SSOT > 方案 > 总控 > 模板

## 记录

- 2027-01-02 v1.0：立项实例化（格式基准 = cybersecurity-skill-import 归档模板）。
