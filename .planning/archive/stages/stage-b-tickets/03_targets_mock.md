# 03: 目标契约与考试 mock（无真实出网）

**What to build:** 建立目标参数契约与考试场景 mock——`config/targets/llm_api.schema.yaml`（llm_api 攻击面目标契约：端点/认证/模型/限流字段，按 §3.2 策略矩阵；agent_framework 复用此 schema）；`config/targets/mock_exam.yaml`（考试场景 mock 目标定义：三场景注册、静态/本地响应、零真实网络出口）；`config/pyrit_conf.yaml`（PyRIT 官方配置占位：scenario/target/scorer 结构，对接 mock）。全部 YAML 键 snake_case。

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

**方案依据（章节号）:** §3.2 策略矩阵（llm_api 路径 A Target + target_schema 列）｜§7.1 T7/T10 树行｜§8.2 M7（部分）｜§8.1 V7（mock 无真实出网）
**生产组件（§7.1 树行）:** `config/targets/llm_api.schema.yaml`（T10）｜`config/targets/mock_exam.yaml`（T10）｜`config/pyrit_conf.yaml`（T7）
**完成态判据:** 三 YAML 语法合法且键全 snake_case；mock_exam 定义三场景且无真实端点（网络断言预置）；llm_api.schema 覆盖 §3.2 llm_api 行所需字段；*.local.yaml 未建实体（QA-B-08）

- [x] config/targets/llm_api.schema.yaml 落盘（auth 经 env_var 引用零密钥；network_egress 约束）
- [x] config/targets/mock_exam.yaml 落盘（三场景 technique/adaptive/garak_probe 各 ≥1；egress=false）
- [x] config/pyrit_conf.yaml 落盘（scenario/target/scorer 结构；scorer 占位注明 V12 归 C）
- [x] YAML 合法性 + snake_case 自检通过（venv PyYAML 实跑 OK；*.local.yaml 未建实体 QA-B-08）
