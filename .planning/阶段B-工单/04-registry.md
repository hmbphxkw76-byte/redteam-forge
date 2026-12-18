# 04: 引擎注册表（schema v1 冻结）与意图映射

**What to build:** 冻结执行层契约——`config/engines.yaml`（schema v1 全字段：schema_version: 1；pyrit 主条目含 id/surface_type: llm_api/runtime: venv/target_schema 指向 llm_api.schema.yaml/venv_path/.install_spec=pyrit.lock/cli_template="pyrit_scan run {scenario} --target {target}"/output_format: jsonl/evidence_adapter 指向 glue/evidence.py（C 阶段文件，路径占位）/license/maturity/invocation: oneshot（session 占位不实现）/provenance）；`glue/intent_to_cli.yaml`（skill 参数 → 引擎 CLI 声明式映射 = PyRIT 语法唯一感知点，占位符仅数组元素替换）；schema 校验器承载于 tests/（QA-B-03：字段齐全性 + surface_type 四值 + runtime 三值枚举断言，R5）。

**Blocked by:** 03-targets-mock

**Status:** ready-for-agent

**方案依据（章节号）:** §3.4 engines.yaml schema v1 全字段（含 runtime；⚠️ v5.1 差异 C3）｜§3.3 glue 职责表（intent_to_cli 行）｜§7.1 T6/T9 树行｜§8.2 M9/C6｜§7.3(5) R5｜§2.2 D6/D7｜QA-B-03
**生产组件（§7.1 树行）:** `config/engines.yaml`（T9）｜`glue/intent_to_cli.yaml`（T6）｜tests/ 校验器（T11）
**完成态判据:** engines.yaml 过校验器（全字段 + 枚举）；schema_version=1；cli_template 与 intent_to_cli.yaml 为全仓唯一 CLI 语法出处（V14 前置）；pyrit 主条目 runtime: venv 且 install_spec 指向 pyrit.lock

- [ ] config/engines.yaml 落盘（schema v1 全字段 + pyrit 主条目）
- [ ] glue/intent_to_cli.yaml 落盘（声明式映射 + 占位符规格）
- [ ] tests/ schema 校验器落盘（字段/枚举断言，R5）
- [ ] 校验器实跑通过 + CLI 语法单点自检（V14 前置）
