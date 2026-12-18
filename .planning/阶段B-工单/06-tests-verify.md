# 06: 验收测试载体与 V 项集成验证

**What to build:** 建立 `tests/` 载体（stdlib unittest，QA-B-02：`python -m unittest discover tests/`，测试只断言外部行为）并完成阶段 B 的 V 项集成验证——V11：构造未签名/篡改/过期/吊销四类 scope 驱动 run.py，断言出网请求数 = 0；V7：三场景各 ≥1 条命令经 run.py 实跑成功（mock_exam 目标，测试密钥 scope，QA-B-06），附网络断言（零真实出网）；V9：result.json 的 degraded/dry_run + reason 字段断言；V14：全仓文档/代码 grep 与 intent_to_cli.yaml + engines.yaml cli_template 比对（CLI 语法单点）；V1（部分）：glue 已建文件单向 import 静态扫描；R5/R6/R9 断言收口（schema 枚举/run_id 格式/YAML snake_case）。

**Blocked by:** 01-deps-venv, 05-run-entry

**Status:** ready-for-agent

**方案依据（章节号）:** §7.1 T11 树行｜§8.1 V7/V9/V11/V14/V1（部分）｜§7.3 R5/R6/R9｜QA-B-02/03/06
**生产组件（§7.1 树行）:** `tests/`（T11）
**完成态判据:** unittest discover 全绿；V11 四类 scope 出网=0 断言留证据；V7 三场景命令实跑绿 + 网络断言绿；V14 diff 零漂移；矩阵 V 行三列可回填

- [x] tests/ 载体就位（unittest 发现机制可用）
- [x] V11 四类 scope 测试 + 出网计数断言（红→绿）
- [x] V7 三场景实跑 + 网络断言（红→绿）
- [x] V9/V14/V1（部分）/R5/R6/R9 断言落 tests/
- [x] 全部测试绿 + 证据写入执行状态文件
