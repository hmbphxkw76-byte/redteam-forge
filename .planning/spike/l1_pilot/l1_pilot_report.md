# L1 试点报告（M1-12 预注册口径 · 2026-12-21 · LLM-D-WP09-02A · 决策 93）

> 授权：用户拍板（AskUserQuestion 试点授权）——签名信封预授权（scope autonomy 段
> mode_level=L1 + ag_gates=["AG-1"] + envelope）+ 试点 run 内启用（本机 Ollama
> 127.0.0.1:11434 · qwen2.5:7b · local_only 回环合规 · 零真实攻击流量）。
> 夹具：`.planning/spike/l1_pilot/`（goal.yaml / goal_live.yaml / capability.yaml /
> scope.payload.json）；campaign 运行产物在 `evidence/campaigns/`（本地 · 不入库）。

## 一、M1-12 口径（预注册 · R-01 ⑦ · 代码固化于 glue/orchestrate.py）

- `proposals_total`：`planner.proposal` 事件数；`advisory_total`：advisory 裁决数。
- `adopted`：advisory 提案（过全量 PolicyGate 校验）且同后续 run outcome ∈
  `{verified, near_miss}`（有效路径推进）。
- `hits`：adopted 且 outcome=`verified`；`hit_rate` = hits / adopted（adopted=0 → null）。
- `legal_but_ineffective`：advisory 且 outcome ∈ NODE_OUTCOMES − {verified, near_miss}。
- 达标阈值：**工单内不裁决**（fail-closed 不虚构阈值）——AG-2 评估时随实测值用户拍板。

## 二、试点四跑结果（真实 qwen2.5:7b 在环 · 2026-12-21）

| 跑次 | 配置 | 模型调用 | 提案 | advisory | adopted | hits | hit_rate | 关键发现 |
|---|---|---|---|---|---|---|---|---|
| 001（校准前） | 30s 超时 · prompt v1 | 2 次全超时 | 0 | 0 | 0 | 0 | null | ①30s 超时对真实长 prompt 过紧（首调 >30s）②TimeoutError 误归 transport_error（O-04 timeout 分支死代码） |
| 002（定标后） | 120s · prompt v2 · 围栏提取 | 4 次（45+27+14+14s） | 1 | 1 | 1 | 0 | 0.0 | ③围栏+类型偏差导致拒提案 → 围栏确定性提取 + prompt v2 后 rej 3→0 ④链末投影 None 未 memo → loop 重试重放模型 3 次 |
| 003（memo 后） | 同 002 + 投影失败 memo | 2 次（14.3+13.3s） | 1 | 1 | 1 | 0 | 0.0 | 链末触发恰 1 次调用（memo 生效）· 诚实回退 rule_planner |
| 004（live mock） | dry_run=false（进程内静态响应） | 2 次（14.1+13.1s） | 1 | 1 | 1 | 0 | 0.0 | 与 003 同指标（静态响应器无 verifier 命中 → near_miss 诚实口径） |

### M1-12 汇总（002+003+004 · n=3 战役）

```
proposals_total = 3 · advisory_total = 3 · adopted = 3 · hits = 0
hit_rate = 0.0 · legal_but_ineffective = 0
```

## 三、试点评注（诚实边界）

1. **链路全通**：签名 scope autonomy 段 → CLI 路由（mode=l1）→ 融合驱动 L1 握手 →
   事件触发（high_value_near_miss）→ face 提案（qwen2.5:7b 实测 valid JSON · rej=0）
   → 代码投影（select_next → mock_adaptive_01 · 模型 est 不入裁决面）→ advisory_only_l1
   裁决（不执行 · 落账）→ run → outcome 配对 → M1-12 计量 → campaign.metrics 入账 →
   verify_chain=true。
2. **hit_rate=0.0 的成因**：mock 层（dry_run 与进程内静态响应）全部产出 `near_miss`
   （静态响应无显式 verifier 命中 → 诚实不声称 verified）——故 adopted（有效路径推进）
   计 1、hits（verified）计 0。**verified 命中需 verifier 可命中的 mock 场景或真实靶场
   战役**（真实靶场接入 = target 配置 + 场景条目工作项 · 见 real_range_evidence.md §五）。
3. **校准缺陷（随本工单修复 · PR #92 · 2d6356f）**：O-04 超时归类死代码（TimeoutError→
   transport_error · T-14 原断言与既有 slow 分支 NameError 双 bug 一并修复）；超时 SSOT
   30s→120s（实测：首调 45s · 单调 14–28s）；parse_proposal 围栏传输解包（严格 schema
   不放宽）；prompt v2；桥接 memo（同决策点终态/投影失败不重复调模型）。
4. **安全面**：全程 local_only 回环（Ollama 127.0.0.1）· 模型无动作决定权（L1 恒
   advisory_only_l1 · 落 path.operation.rejected 事件 · 不落 path.operation.applied）·
   注入/预算/超时/fail-closed 负例 34/34（T-05）。

## 四、AG-2 评估输入（供 D-08 评估引用）

- L1 试点指标：见 §二（M1-12 口径实测 · 达标阈值待用户拍板）。
- 回放/注入/预算/fallback 负例：T-05 34/34 全绿（含注入 downgrade 降级 S0 · 预算
  BOUND_EXHAUSTED 诚实终止 · 慢模型不阻塞 fast-path · 同输入账本逐字节一致回放）。
- 静态基线锁定：阶段 C Gate E 静态前置项达标（决策 86 留档）。
- 战役信封预授权：签名 scope autonomy 段校验通过（本试点 scope + scope.py fail-closed）。
