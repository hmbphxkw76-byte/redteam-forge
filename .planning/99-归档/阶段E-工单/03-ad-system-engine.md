# E03: AD system 态引擎注册（D12/ADR-005 兑现）

**What to build:** network_infra 面（ad-domain-attack）的路径 B system 态引擎注册与调用路径可用——ad_system 引擎条目注册（runtime: system）+ env_locks system 态工具版本快照采集（C4 收口）+ engines.py system 态分支（无 venv 生命周期；工具白名单 fail-closed；非 Kali 诚实降级）+ V15⑦ system 态 stub 全链调用断言（CI 全 mock）。真实 Kali 工具链实跑不在本单（R2/R3 授权测试环境层——非 Kali 执行机 SKILL.md 降级 manual 流程引导口径不变）。

**Blocked by:** E01（路径 B 运行时核心）。**执行序约束：与 E02 共享 config/engines.yaml + AGENTS.md 锁 → E02 之后串行领取**（§9.4 共享文件锁；本单须登记占用共享文件）。

**Status:** ready-for-agent

三要素：方案章节号 §2.1 D12/§3.2 network_infra 行/§10 Kali 风险行/§8.1(V15⑦/C4)｜生产组件 config/engines.yaml ad_system 条目 + config/engines/ad_system.lock + glue/engines.py system 分支 + tests/｜完成态判据 V15⑦ system stub 全链绿 + env_locks system 态快照断言 + 非 Kali 诚实降级断言 + license/maturity 联网核实落档。

规格锚点（P1 已裁决）：

- **ad_system 单条目**（QC-E-04）：id: ad_system（QC-E-11）+ surface_type: network_infra + runtime: system（D12 ②）+ execution: path_b + target_schema（system 态目标契约形态 P2 工单内按 D04 mcp 契约先例类比定——方案 §3.2 network_infra 行"manual 项无自动目标契约；system 态项走 engines.yaml 条目注册"，target_schema 字段为 schema 必填集成员须给值——落 config/targets/ 下 system 态契约形态或诚实占位口径，P2 裁决记录依据）+ install_spec: config/engines/ad_system.lock + cli_template（工具白名单 + 参数占位符 argv 数组形态——§4.4 fail-closed；工具名 ∈ 白名单校验）+ license/maturity（netexec/impacket/nmap 多工具逐项）+ invocation: oneshot + provenance。
- **ad_system.lock = 工具版本快照登记文件**（D12 ③ + 树行 ⟨engine_id⟩.lock 对 system 态语义）：登记工具清单 + 预期版本 + 实测版本快照位（`netexec --version` / `dpkg -l` 口径）；非 Kali 环境 = 诚实声明未采集（QC-11 不造数据精神；env_locks system 态诚实降级 C03 既有口径延续）。
- **license/maturity 联网核实**（R3 到达点）：netexec/impacket/nmap 官方页面/仓库 license 与 maturity 逐项核实（WebFetch 路径——curl 直连沙箱拦截先例 D03；禁凭记忆写许可名——D03"禁凭记忆"先例）；核实留档落 .planning/spike/（d03_fetch_evidence.md 先例同构）；联网失败 → R3 挂起登记，stub 断言部分继续。
- **engines.py system 态分支**：runtime: system 无 venv 生命周期（venv 创建/销毁跳过——执行器环境直接供给，ADR-005"system/docker 态差异仅在执行器环境供给"）；工具白名单 fail-closed（cli_template 工具占位符 ∈ ad_system.lock 登记清单）；**非 Kali 降级检测**（工具不可用 = 诚实降级 result reason 记录——V9 degraded/dry_run + reason 真实口径承接，类比证据链诚实降级；不产出部分证据 fail-closed）。
- **env_locks system 态采集**（QC-E-16，C4 收口）：路径 B run env_locks 按引擎 runtime 态采集——system 态 = 工具版本快照（ad_system.lock 实测位）入证据包 env_locks 段；docker 态 = 镜像 digest 口径在册无条目（诚实）；venv 态（E01 已落）零回归。
- **V15⑦ system 态载体**（tests/test_engines_path_b.py）：测试夹具 stub system 引擎条目 + stub 工具脚本（CI 零密钥全 mock 口径 §8.3/§9.5）→ run.py 全链调用断言（run.planned→running→engine→exchange→evidence；D12 ④ 三态统一经 run.py 断言）。
- **SKILL.md 口径核对**（零代码改动预期）：ad-domain-attack SKILL.md execution: path-b-system 既有 + 非 Kali 降级 manual 流程引导段核对（§3.2/§10 处置口径；若有引擎语法字面量违规 V14 一并清理——QA-05 先例）。
- **AGENTS.md 索引回填**（QC-E-17）：config/ 计数 9→10（ad_system.lock）。
- 红线：V14（AD 工具命令语法仅 cli_template 单点；SKILL.md/文档零复制）；R5（network_infra 四值在册）；R9（ad_system.lock 新 YAML 键 snake_case）；G1（零绑定词）；真实 Kali 实跑/mcp 真实目标投放均越界（R2/R3 层）。

- [ ] 验收准则 1：ad_system 条目注册（runtime: system + execution: path_b；校验器/CI 绿）；config/engines/ad_system.lock 工具版本快照登记文件落位（非 Kali 诚实未采集口径）
- [ ] 验收准则 2：license/maturity 逐项联网核实落档（netexec/impacket/nmap；WebFetch 路径留档 .planning/spike/；失败升 R3 登记）
- [ ] 验收准则 3：engines.py system 态分支（无 venv 生命周期 + 工具白名单 fail-closed + 非 Kali 诚实降级 reason）
- [ ] 验收准则 4：env_locks system 态采集入包（C4 收口；venv 态零回归；docker 态诚实口径断言）
- [ ] 验收准则 5：V15⑦ system stub 全链断言绿（测试夹具 stub 条目 + stub 工具；CI 全 mock 零出网）
- [ ] 验收准则 6：SKILL.md 降级引导口径核对（V14/G1 零违规）+ AGENTS.md config/ 9→10 回填 V2 绿
