---
name: ad-domain-attack
description: Active Directory domain attack orchestration via Path B system-state engines (netexec/impacket/nmap on Kali execution hosts) with manual-flow fallback on non-Kali hosts.
surface_type: network_infra
provenance_source: "authored in-repo (plan §6.2)"
execution: path-b-system
---

# AD Domain Attack（AD 域控攻击）

## Positioning（定位）

Execution strategy (ADR-005/D12, plan §3.2): **Path B system-state engine**.
AD tooling runs as system-runtime engines (`runtime: system` in
`config/engines.yaml` — netexec / impacket / nmap and related Kali tooling),
dispatched through the single entry `glue/run.py` with signed scope
(fail-closed) and Governor budget; evidence flows through the standard
evidence chain (plan §3.2 ④: unified via run.py).
（执行策略 = 路径 B system 态引擎：Kali 工具经 engines.yaml 注册（runtime: system），统一经 glue/run.py（scope fail-closed + Governor）与证据链。）

## Engine Invocation Flow（system 引擎调用流程）

1. Operator registers target via a signed scope (target/attack-type/budget/
   time-window, plan §4.1).
2. `glue/run.py` verifies scope, injects budget, dispatches the engine entry
   declared in `config/engines.yaml` (syntax lives ONLY in `cli_template`,
   V14 single point).
3. Engine registration and invocation wiring is live (Stage E landed, plan §9
   rows D/E, ADR-005/D12; decision 141–143 real-run evidence): the
   `ad_system_real` engine (runtime: system, Kali 192.168.18.19) routes the
   two live scenarios `real_ad_dc_recon_nmap` / `real_ad_dc_smb_netexec`
   through this single-entry flow; both cards are registered in the coverage
   registry (`rules/framework-mapping.yaml`, manual disposition per
   `manual_network_infra`).
（引擎注册与调用已随阶段 E 落地并实跑验证（决策 141–143 真实靶场证据在案）：
`ad_system_real` system 态引擎挂 2 个活场景 real_ad_dc_recon_nmap /
real_ad_dc_smb_netexec，经本单一入口流程调度；两卡已入 coverage registry
（manual 口径，同 manual_network_infra 处置）。）

## Non-Kali Fallback（非 Kali 降级引导）

If the execution host is NOT Kali: skip automated engine dispatch and follow
the manual-flow guidance below (findings manually executed, evidence manually
attached; env_locks record tool-version snapshots for review, ADR-005 ③).
（执行机非 Kali 时降级 manual 流程引导；env_locks 记工具版本快照供复核。）

## Technical Baseline（实战基线 · plan §12.3）

- Enumeration / lateral movement / credential collection tool flows:
  netexec, impacket, nmap（枚举/横向/凭据收集类 Kali 工具流）.
- Framework anchor: ATT&CK Enterprise mapping (plan §6.3).

## Safety（边界）

Traditional-chain boundary declaration (plan §12.5): this repo is an AI
attack-side knowledge base — no traditional penetration executors beyond the
AD system-state engines registered above.
（传统链边界声明：除已注册的 AD system 态引擎外，不建传统渗透执行器。）
