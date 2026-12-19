---
section: "9"
status: 已实施
source: 定稿方案v6.8 §9
supplement: 无
supplement_status: 无
---

## 9. 实施顺序（阶段 0 已于 §2 完成）

| 阶段 | 内容 | 前置 | 完成态判据 |
|---|---|---|---|
| 0 拍板 | 四项架构决策 D6-D9 | — | ✅ 已落本方案 §2（2026-12-18） |
| A 内容基座 | 仓库骨架（根级四文件形态，ADR-003）+ AGENTS.md（版本头部行 + 英中规则 + 扩展规则 + 生成式索引）+ 索引生成脚本 + `.agents/skills/` 20 SKILL.md（15 移植 + 5 新增）移植/落地中立化 + framework-mapping.yaml（先固化 OWASP LLM 2025 确定项）+ README 极简 + LICENSE/.gitignore | 阶段 0 | G1/G2 静态可验；索引一致性 CI 绿 |
| B 执行主线 | glue/intent_to_cli.yaml + run.py（scope verify + Governor）+ scope.py + constraints.txt（pyrit==1.2.1）+ .venvs/pyrit 建立 + engines.yaml schema 冻结 + targets/llm_api.schema.yaml + mock_exam.yaml + **B08-payload-registry（glue/payloads.py + 载荷注册表 schema + 三负例测试，D13/§3.6，依赖 B05，v6.5 增）** | A | V7 三场景命令可执行；V11 fail-closed 过；V16 载荷门禁过（B08 后） |
| C 证据链 | spike（D8）→ glue/evidence.py（六合一，clean-room 按黄金样例规格实现）+ retest.py → framework-mapping.yaml 补 RT-xx 对照表 | B | V3/V4/V8/V12（黄金样例四回归）/V13 可跑；证据包结构断言绿 |
| D 攻击面扩展 | surface_type/target_schema 落地 → 4 新 skill 按各自策略实现（manual 型只写 SKILL.md + 映射；mcp spike；ad-domain-attack 写 system 引擎调用流程 + 非 Kali 降级 manual 引导，引擎注册与调用随阶段 E 落地，ADR-005/D12） | C | 新 skill 在报告中产出对应框架覆盖行（manual 型标注人工附证） |
| E 路径 B（按需 + AD 已决） | glue/engines.py（venv 生命周期 + 子进程 + 文件交换，argv 安全规格）→ V15（含 ⑦） | 触发条件：需字节级原生格式兼容，或接入 PyRIT 覆盖不了的面（MCP harness）；AD 面 system 态引擎已决走路径 B（ADR-005/D12），随 AD 自动执行需求出现时在本阶段落地 | V15 全断言过 |
| F 治理收尾 | ci.yml 三类 job（含 V16 载荷门禁静态断言收口，D13）+ red-team-reporting 五框架改造 + G1-G8 终验 | B 起并行建设，F 收口 | G1-G8 全绿声明 |

关键原则：证据链（C）先于攻击面扩展（D）——没有证据能力的攻击面扩展只会积累不可复核的资产。

---
