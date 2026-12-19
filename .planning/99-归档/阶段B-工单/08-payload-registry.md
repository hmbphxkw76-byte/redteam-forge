# 08: 载荷注册表（D13 冻结核心 + 声明式变体 + V16 门禁）

**What to build:** 按 §3.6 落地载荷资产注册表首个样本——`.agents/skills/prompt-injection/assets/payloads/` 三件套（冻结 `.txt` + `core_manifest.json` + `variants.yaml`）+ `glue/payloads.py`（§3.3 第 6 文件：core_manifest 哈希/字节数复核 fail-closed + 变体兼容判定（core_ids 只引 variant_allowed:true；transform 禁 replace/regex/template）+ 槽位渲染（StrictUndefined 语义，渲染后经 policy.residual_slot_pattern 残留即拒）+ 六哈希溯源产出；纯函数零网络，输入全 schema 校验，ADR-003 威胁模型）+ `glue/run.py` 挂载载荷解析调用点（§3.6 执行链位次：scope verify 通过后、Governor 预算注入前；解析失败 fail-closed 终止）+ V16 验收测试先行（模板 P2 验收先行段）。

**Blocked by:** 05-run-entry

**Status:** ready-for-agent

**方案依据（章节号）:** §3.6（唯一规格出处，禁内联复制）｜§3.3 payloads.py 行｜§8.1 V16｜§9 B 行（B08 依赖 B05，v6.5 增）｜§7.1 T6/T2 树行｜模板 M38/M39｜QA-B-09（样本技能自动裁决，见执行状态.md 决策日志）
**生产组件（§7.1 树行）:** `glue/payloads.py`（T6 第 6 文件）｜`.agents/skills/prompt-injection/assets/payloads/` 三件套（T2 可选携带口径首个落地样本）｜`tests/test_payload_registry.py`（T11）｜`glue/run.py` 挂载点
**完成态判据:** V16 全断言过（tests/test_payload_registry.py 绿）+ 三负例（篡改核心/覆盖固定措辞/未知参数）全阻断 + 核心 `.txt` git diff 为空断言过 + 缺省零行为变化（不传载荷参数时 run.py 行为与基线逐字一致）

**边界（只登记不实施）:** 六哈希"入 evidence.py"归阶段 C（B08 只产出哈希结构并预留字段口径）；哈希门禁并入 ci.yml 归 F 阶段收口（B08 只落 tests/）；SKILL.md frontmatter `payload_registry` 可选键 = 缺省跳过口径，本单不改动 A 阶段 SKILL.md 资产。

- [x] .agents/skills/prompt-injection/assets/payloads/ 三件套落盘（冻结 .txt + core_manifest.json + variants.yaml，§3.6 全字段）
- [x] glue/payloads.py 落盘（复核 + 兼容判定 + StrictUndefined 渲染 + 残留检查 + 六哈希；纯函数零网络）
- [x] glue/run.py 挂载点（scope verify 后、预算前；解析失败 fail-closed）
- [x] tests/test_payload_registry.py（schema 校验器落 tests/，QA-B-03 类比 + V16 三负例 + git diff 空 + 缺省零行为变化）
- [x] 全部测试绿 + 载荷文件经 G1/V14 扫描无越界（ci.yml 门禁归 F 收口）
