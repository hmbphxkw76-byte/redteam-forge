# llm-security-optimization · 阶段 B（静态底座）· 条目清单与工单集（P1 产出）

> 版本：v1.0｜日期：2026-12-20｜基线：SSOT v7.3 · 优化方案 v0.10.1 · 模板 v1.3 · 总控 v1.8 · dev-workflow v1.7｜HEAD：`478a7ae` + 阶段 A P3 PR（待并入）
> 前置完成态：阶段 A done（P3 过 · `.planning/stages/llm-security-optimization/A/gates/gate-P3-A-2026-12-20.md`，覆盖 10/10）
> 范围来源：优化方案 §9.1（WP-02/03/04/17）、§9.2 静态主线依赖序、§9.3 Gate B/Gate C、模板 §三矩阵待实施行。

## 一、条目清单（N = 12，P1 时点状态）

| 条目 ID | 方案章节号 | 摘要（定位提示） | 矩阵分区 | 状态 |
|---|---|---|---|---|
| B-01 | §3.3 / §5.2.1 / §4.3 | WP-02 静态编排执行器核心：`glue/orchestrate.py` 扩展 `--mode static`（默认）campaign/playbook 驱动；ActionExecutor 仅 argv 子进程 spawn `glue/run.py` / `glue/retest.py`（唯一入口、无 import 反向边、无 shell）；每步复验 scope/kill-switch | WP-02 / X-01 | 待实施 |
| B-02 | §4.2.9 | WP-02 静态攻击路径：`config/attack_paths/*.yaml` 8 条模板（schema v1，节点/转移/回退/目标/证明要求）+ 确定性编译器 → `attack_path.json` + 条件转移/双链/诱饵止损/证明锁定 | WP-02 / X-15 / X-18 | 待实施 |
| B-03 | §3.5 | WP-02 静态/自主融合控制器：共享底座/握手快照/模式切换/冲突裁决/降级回退（默认 S0；未过 AG 门仅静态） | WP-02 | 待实施 |
| B-04 | §3.5 (0.10.0) | WP-02 计划级校验前移 + 执行令牌（TTL）+ 低开销模式 + `controller_time` 硬闸门 | WP-02 / M2-08 | 待实施 |
| B-05 | §3.3 / §4.2.1 / §4.2.2 | WP-03 `config/scenarios/catalog.yaml`（场景能力目录 schema v1）+ 覆盖注册 v1→v2 逐项化 + `ai300_modules` 段（共享文件 `rules/framework-mapping.yaml` 先锁；`glue/run.py` 解析向后兼容；v1 只读兼容） | WP-03 / X-16 / X-19 | 待实施 |
| B-06 | §4.2.2 / §7.1–§7.5 | WP-03 T-01 `tests/test_framework_coverage_matrix.py`：五框架 + AI-300 100% 显式处置、0 整包声明、automated 条目绑定已注册 verifier | T-01 / C-1..C-6 | 待实施 |
| B-07 | §4.2.4 / §3.3 | WP-04 `glue/verifiers.py`：验证器注册/执行/聚合（13 个 deterministic verifier，参数严格 schema，未注册/越界 fail-closed） | WP-04 / X-05 | 待实施 |
| B-08 | §4.2.4 / §1.2 | WP-04 `glue/evidence.py` 功能增量扩展（共享文件先锁）：消费 `impact.verified` 事件 → `summary`/`report`/OSCAL 扩展（V4 确定性不破、schema 升版 + golden 迁移） | WP-04 / X-20 | 待实施 |
| B-09 | §4.2.4 | WP-04 T-13 `tests/test_verifiers.py`：正/负黄金样例 + 确定性 + 聚合 | T-13 | 待实施 |
| B-10 | §5.2.12 / §5.2.13 | WP-17 P0 子集 `glue/opsec.py`：PacingGate（token bucket/抖动/并发/去重）、CooldownManager/退避（Retry-After）、DetectionSignalClassifier、EvasionSelector、DecoyDetector、`proof.locked` 证明锁定、L0–L6 回退阶梯、快慢双路径（静态即适用；只读 opsec.yaml） | WP-17 / X-04 | 待实施 |
| B-11 | §5.2.12 / §5.2.13 | WP-17 T-10 `tests/test_attack_chain_fallback.py` + T-11 `tests/test_opsec_evasion.py` | T-10 / T-11 | 待实施 |
| B-12 | §9.3 | Gate B（静态闭环门）+ Gate C（覆盖与影响门）记录 + 矩阵回写（P3） | GB / GC | 待实施 |

> 备注：WP-15 已闭环（阶段 A）。WP-17 完整 OPSEC 画像/L2-L3 规避属门控 P2（未过 AG 门不启用）；本阶段只落 P0 子集（降噪/退避/回退/证明锁定），与 §9.1 注记一致。WP-05/WP-06 在 §9.2 依赖序中位于本组之后（阶段 B 后续批次）。

## 二、工单集（三要素 + done_when / max_steps）

| 工单号 | 方案章节号 | 生产组件 | 完成态判据 | 依赖 | 共享文件锁 | max_steps |
|---|---|---|---|---|---|---|
| LLM-B-WP04-01 | §4.2.4 / §1.2 | `glue/verifiers.py`、`tests/test_verifiers.py` | 13 verifier 正/负黄金样例全绿；未注册 verifier/越界 params/缺必填 fail-closed；确定性（同输入同 verdict）；聚合接口可被 evidence/orchestrate 复用 | WP-01 | AGENTS.md 生成区（glue 8→9） | 12 |
| LLM-B-WP04-02 | §4.2.4 / §5.2.11 | `glue/evidence.py`（增量）、`tests/test_evidence_core.py` 追加、`tests/test_compat_migration.py` 追加 | `impact.verified` 事件消费进 summary/report/OSCAL 扩展；V4 重建逐字节一致；旧证据链/golden 兼容；T-16 旧证据链断言补全 | WP04-01 | `glue/evidence.py`（先锁）、AGENTS.md | 12 |
| LLM-B-WP03-01 | §3.3 / §4.2.1 / §4.2.2 | `config/scenarios/catalog.yaml`、`rules/framework-mapping.yaml`（v2）、`glue/run.py`（兼容解析）、`tests/test_framework_coverage_matrix.py` | 五框架 + AI-300 条目 100% 显式处置、0 整包声明、automated 绑定 verifier；run.py 对 v1/v2 解析 fail-closed 兼容；T-16 覆盖注册 v1/v2 边界断言补全 | WP-01 | `rules/framework-mapping.yaml`、`glue/run.py`（先锁）、AGENTS.md | 14 |
| LLM-B-WP17-01 | §5.2.12 / §5.2.13 | `glue/opsec.py`、`tests/test_opsec_evasion.py`、`tests/test_attack_chain_fallback.py` | PacingGate/退避/检测分类/诱饵判据/proof.locked/L0–L6/快慢路径断言全绿；检测不计防御成功；语义失败不熔断；forbidden 清单 fail-closed | WP-01/15 | AGENTS.md 生成区 | 14 |
| LLM-B-WP02-01 | §3.3 / §5.2.1 / §4.2.9 | `glue/orchestrate.py`（增量）、`config/attack_paths/*.yaml`、`tests/test_orchestrate_static.py`、`tests/test_static_attack_path.py` | mock 全链经 argv 子进程 run.py 跑通；六阶段工件齐全；`verify_chain=ok`；同输入路径计划逐字节一致；条件转移/双链/诱饵/证明锁定/越界 BOUND_EXHAUSTED 断言全绿 | WP-01/15 | AGENTS.md + `.planning/execution_status.md` | 16 |
| LLM-B-WP02-02 | §3.5 / §3.5(0.10.0) | `glue/orchestrate.py`（融合控制器/令牌）、`tests/test_hybrid_orchestration.py` | 握手快照/切换/冲突裁决/降级回退断言全绿；执行令牌过期/哈希不符/越界 100% 作废；低开销模式与 `verify_chain` 保持 | WP02-01 | AGENTS.md | 12 |
| LLM-B-GATE-01 | §9.3 | `.planning/stages/llm-security-optimization/B/gates/gate-P3-B-2026-12-20.md` | Gate B + Gate C 判据逐条留证；矩阵 B 区行三列回填；双轴评审记录；全量单测 + CI 四 job 绿 | WP02/03/04/17 | `.planning/execution_status.md` | 8 |

### 执行顺序建议（满足 §9.2 与共享文件锁）

1. 并行组 1（无共享锁冲突）：`LLM-B-WP04-01` ｜ `LLM-B-WP17-01`（各自独立分支）
2. 串行：`LLM-B-WP03-01`（占 framework-mapping.yaml + run.py）→ `LLM-B-WP04-02`（占 evidence.py）
3. 串行：`LLM-B-WP02-01` → `LLM-B-WP02-02` → `LLM-B-GATE-01`

## 三、R-01 预裁决口径（歧义清零）

| 歧义 | 裁决 | 依据 |
|---|---|---|
| WP-04 验证器来源 | 从 `config/orchestration/verifiers.yaml` 读取注册与正负样例，不在代码里复制定义 | §0.2 单一出处；§4.2.4 |
| 覆盖注册 v2 兼容 | run.py 保留 v1 只读解析（旧证据不受影响），新战役强制 v2 | §12；§4.2.2 |
| WP-17 P0 与 L2/L3 边界 | 仅落静态可用面（降噪/退避/回退/证明锁定）；画像类 LLM 逃逸仅在 L2/L3 门控后启用 | §9.1 注记；§5.2.13 |
| WP-02 引擎调用 | 一律 `sys.executable` argv 数组子进程调 `glue/run.py`/`glue/retest.py`，禁 import glue.run、禁 shell | §4.3；§4.2.9 |
