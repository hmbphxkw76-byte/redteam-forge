# 05: 唯一执行入口（Governor + 子进程安全 + run 生命周期）

**What to build:** 实现 `glue/run.py`——全仓唯一执行入口：① verify scope（调 scope.py，fail-closed，拒绝记 ACCESS_DENIED）；② 注入运行时预算（最小 Governor 三闸门：请求计数/时长/预算，任一超限终止并写 `BUDGET_EXCEEDED` 事件，零外部依赖）；③ 按 intent_to_cli.yaml 调度引擎（engines.yaml cli_template 组装 argv 数组，`subprocess.run([...], shell=False)`，占位符仅数组元素替换 + 长度上限/禁换行 NUL 校验，目标走 llm_api.schema 校验）；④ 子进程输出上限 50MB 超限截断记 `output.truncated`；解析失败 fail-closed 标记不产部分证据；⑤ run 生命周期（run_id = UTC 时间戳-6 位随机；每 run 独立 exchange/evidence 目录；manifest.json 状态机 planned/running/finalized；重启检测 unfinished run → 续跑或显式 abandon；`gc --ttl-days` 默认 14）；⑥ V9 诚实降级：degraded/dry_run + reason 字段真实写入 result.json。运行解释器 = .venvs/pyrit（QA-B-04），代码不 import pyrit/garak。

**Blocked by:** 02-scope, 04-registry

**Status:** ready-for-agent

**方案依据（章节号）:** §4.2 Governor｜§4.3 唯一入口｜§4.4 子进程安全 5 条｜§4.5 run 生命周期｜§3.3 run.py 职责行｜§8.1 V9/V1（部分）｜§7.1 T6 树行｜§8.2 M8（部分）/M12/M14/M15｜§7.3(6) R6
**生产组件（§7.1 树行）:** `glue/run.py`（T6）
**完成态判据:** 无 scope/坏 scope 启动即拒（出网 0）；三闸门超限各触发 BUDGET_EXCEEDED；argv 数组构造无 shell 注入面；run_id 单测过（R6）；manifest 三态流转正确；degraded/dry_run 字段真实（V9）

- [x] glue/run.py 落盘（verify→Governor→调度→子进程→生命周期全链）
- [x] Governor 三闸门 + BUDGET_EXCEEDED 事件
- [x] §4.4 五条安全规格逐条兑现（argv/占位符/50MB/fail-closed 解析/威胁模型引用）
- [x] run_id 格式与 manifest 状态机单测通过（R6/M15）
- [x] dry_run 降级路径产出诚实 result.json（V9）
