# 阶段 B · 条目清单与工单集（P1 产出 · redteam-forge）

> 依据：方案 v6.4 §9 阶段 B 行 + 模板 v1.5 P1 流程 + 总控 v1.1。阶段 B = 执行主线。
> 完成态判据（§9）：V7 三场景命令可执行；V11 fail-closed 过。
> 状态：条目清单已定稿；工单集经 to-spec/to-tickets 正式拆解（技能三铁律执行记录见 §四）。

## 一、本阶段必须落实的方案条目清单（对照模板 §三 矩阵分区，遗漏 = 0）

阶段 B 矩阵行集（28 行，单阶段归属口径 = 该行验证在 B 阶段首次可完整跑通；标注"部分"者随后续阶段收口；P5 终验全量重跑）：

| 分区 | 行 | 阶段 B 职责（规格一律以方案章节号为准） |
|---|---|---|
| D（§2.1/2.2） | D6 | 攻击面执行策略经注册机制落地：engines.yaml 登记 surface_type/target_schema/runtime（llm_api=venv 态 pyrit 主条目；network_infra 拆分 manual/system） |
| D | D7 | V15 条件验收确认；一期只冻结 engines.yaml schema（定契约不建运行时，engines.py 不实现） |
| V（§8.1） | V1（部分） | glue 已建文件单向依赖静态扫描（run→{scope,intent}；engines.py 不存在即自然满足） |
| V | V7 | 三场景各 ≥1 条命令实跑可执行；考试 mock 无真实出网（网络断言）；scope 走测试密钥签发（QA-B-06） |
| V | V9 | degraded/dry_run + reason 字段真实（result.json 断言） |
| V | V11 | 未签名/篡改/过期/吊销四类 scope → 出网请求数 = 0（构造四类 scope 统计） |
| V | V14 | 引擎 CLI 语法仅存在于 intent_to_cli.yaml 与 engines.yaml cli_template（YAML vs 文档 diff 断言） |
| R（§7.3） | R5 | surface_type 四值 + runtime 三值枚举校验（schema 校验器） |
| R | R6 | run_id = ⟨UTC YYYYMMDDTHHMMSSZ⟩-⟨6 位随机⟩（单测） |
| R | R9 | YAML 键 snake_case；schema_version 首建为 1（后续变更递增+迁移） |
| T（§7.1） | T6（部分） | glue 3/6 文件：intent_to_cli.yaml / run.py / scope.py（evidence/retest 归 C，engines.py 归 E） |
| T | T7 | config/pyrit_conf.yaml（scenario/target/scorer） |
| T | T8 | config/constraints.txt（pyrit==1.2.1 精确锁 + PyYAML） |
| T | T9 | config/engines.yaml（schema v1 全字段）+ config/engines/pyrit.lock（pip freeze 快照） |
| T | T10（部分） | config/scope_keys.example.env + config/targets/（llm_api.schema.yaml / mock_exam.yaml；*.local.yaml 不建实体） |
| T | T11 | tests/（V1-V15 验收测试载体起步：V11/V1/R6/R5/V14 测试文件） |
| T | T12（部分） | .github/workflows/ci.yml 骨架（静态校验 job 实体；冒烟/证据演练 job 占位，F 收口——§9 F"自 B 起并行建设"） |
| C（§11.4） | C3 | schema v1 runtime 字段落地；pyrit 主条目 runtime: venv；schema_version 保持 1 |
| C | C6（部分） | engines.yaml 登记范围起步 = pyrit 主条目（扩展引擎随 E） |
| M（§0–§12） | M6 | 分层总览兑现：内容层→glue→路径 A（PyRIT）→证据层（接口预留）；路径 B 独立环境供给线（schema 字段占位） |
| M | M7（部分） | 策略矩阵 4 行中 llm_api + network_infra 拆分的注册契约落地（mcp spike 后定，agent_framework 复用 llm_api schema） |
| M | M8（部分） | glue 六文件职责中 3 文件"不可再减"实现（run/scope/intent） |
| M | M9 | engines.yaml schema v1 全字段（含 runtime；invocation oneshot 实现/session 占位） |
| M | M10 | 依赖事实落地：constraints.txt 精确锁；禁同环境装 garak（venv 内 import garak 失败断言预留 V15② 口径） |
| M | M11 | 签名 scope 全规格：HMAC-SHA256/密钥轮换/canonical JSON 不可变/fail-closed/ACCESS_DENIED 审计事件 |
| M | M12 | Governor 三闸门（请求/时长/预算）+ BUDGET_EXCEEDED 事件；不引外部依赖 |
| M | M14 | 子进程安全 5 条：argv 数组 shell=False/占位符校验（长度+禁换行 NUL）/输出 50MB 上限截断/fail-closed 解析/威胁模型（AGENTS.md 已有） |
| M | M15 | run 生命周期：run_id 格式/每 run 独立目录/manifest 状态机（planned/running/finalized）/GC --ttl-days 默认 14 |

明确**不属于**阶段 B（防越界）：glue/evidence.py + glue/retest.py 与 V3/V4/V5/V6/V8/V12/V13（C）、spike 与 RT-xx 对照表（C）、glue/engines.py 与 V15 全断言、路径 B 扩展引擎注册（E）、G3/G6 全量/G7/G8 终验（F）、ci.yml 三 job 收口（F）、config/targets/mcp_server.schema.yaml（D spike 后）、env_locks 入证据包（C，本阶段仅 pyrit.lock 快照文件）。

## 二、澄清问题清单（grilling · frontier = 0 项用户决策，全部自动裁决）

### Q-B-01（用户已拍板 · 2026-12-18）

**Python 环境基线 = 3.13.13 或更新版本**（用户指定）。实测：本机 `python` = 3.13.14、`py -3.13` = 3.13.13；PyPI 实测 pyrit==1.2.1 `requires_python: <3.15,>=3.11` → 3.13.13/3.13.14 均兼容。方案 AGENTS.md 环境行"Python 3.11+"为下限口径，3.13.13+ 满足，无需方案升版；`.venvs/pyrit` 以 3.13.x 建立并将解释器版本记入 pyrit.lock 头部注释（可复核）。

### 自动裁决记录（方案原文可自答，禁止升级为用户决策）

| # | 歧义 | 裁决 | 依据（方案章节号） |
|---|---|---|---|
| QA-B-02 | 测试框架选型（pytest 未获方案批准，引入即依赖面扩大） | tests/ 载体 = Python 标准库 unittest（`python -m unittest discover tests/`），零新增依赖 | 原则 3 最小工件 + 原则 5 可测性 + §3.5 依赖冲突事实（禁扩大 PyRIT 冲突面） |
| QA-B-03 | §3.4"JSON Schema 校验文件"在 §7.1 树无独立行 | 校验器承载于 tests/（tests/engines_schema 校验 + 枚举断言），文件可在 T11 行定位；不新增 config/engines.schema.json 防方案外文件；P5 审计复核 | §3.4 配套句 + §7.1 T11 + 红线"不建方案外文件" + 原则 2（类比 QA-A-01 先例的保守面） |
| QA-B-04 | run.py/scope.py 自身运行解释器 | 以 `.venvs/pyrit` 内解释器运行（PyYAML 可用）；glue 代码不 import pyrit/garak 模块（V1 单向依赖与 V15② 隔离边界保持）；引擎调用经 cli_template 子进程指向 venv 内 pyrit_scan | ADR-004/D11（venv 唯一环境）+ §3.5（PyYAML 锁于 constraints.txt）+ §8.1 V1/V15 |
| QA-B-05 | constraints.txt 与 pyrit.lock 内容边界 | constraints.txt = 精确等式锁运行时直接依赖（pyrit==1.2.1 + pyyaml==⟨实测固化⟩）；config/engines/pyrit.lock = pip freeze 全量快照 + 解释器版本注释 | §3.5 + §7.1 T8/T9 树注 |
| QA-B-06 | V7"考试 mock 无需真实 scope"与 §4.1 fail-closed 的张力 | mock 场景仍走 scope verify（fail-closed 全链不豁免）；"无需真实 scope"释为不需要针对真实目标的授权——scope 由仓库内置测试密钥签发（scope_keys.example.env 模板 + 测试夹具注入），真实目标必须真实密钥 | §8.1 V7 语境 + §4.1 Fail-closed + 原则 4 fail-closed 优先 |
| QA-B-07 | ci.yml 的 B 阶段范围 | B 建 ci.yml 骨架：静态校验 job 实体（V2 --check/G1 grep/schema 校验/V14 diff）；冒烟与证据演练 job 占位注释；B 的 P3 通过后启用分支保护③ | §9 F 行"ci.yml 自 B 起并行建设，F 收口" + 总控 v1.1 §九 9.3 时序 |
| QA-B-08 | config/targets/*.local.yaml 是否建实体 | 不建（gitignore 模式已就位，真实授权目标由用户后置投放） | §7.1 T10 树注（gitignore）+ §7.2 M26 |

domain-modeling 应用记录：无新增 ADR/术语需求——D6/D7/D11/D12 已内联方案 §2.1；X1–X20 已于阶段 A 落 AGENTS.md Glossary。若 P2 实施中触发新决策，按总控 P4 以 domain-modeling ADR 格式处理。

## 三、红线核对（P1 全程）

- 唯一执行入口 glue/run.py（§4.3）✓（B 的核心即实现该入口；V14 断言保障无直连表述回流）
- 命名 10 硬规则（§7.3）✓（R5/R6/R9 在 B 落地；glue/config 文件名全部小写 snake_case）
- 单一出处纪律（§0.2）✓（glue 只读 engines.yaml/intent_to_cli.yaml，不复制定义）
- 不设厂商薄壳（ADR-003/D10）✓（无新增根级文件）
- 不建方案外文件 ✓（新文件均落 §7.1 树行：glue 3 文件=T6、config 5 文件=T7/T8/T9/T10、tests/=T11、ci.yml=T12；QA-B-03 已防越界）

## 四、工单集（to-spec → to-tickets 已执行 · 2026-12-18）

**to-spec 执行记录**：接缝裁决 = 沿用方案 §8 已定义验收面，零新增接缝——① run.py 命令行外部行为（scope verify fail-closed 四态、三场景 mock 实跑、result.json 断言）为最高缝；② 静态文件契约（engines.yaml schema 枚举、V14 YAML vs 文档 diff、V2 索引比对）为文件级缝。tracker 适配 = `.planning/阶段B-工单/`（A 阶段先例：工作产物隔离约定 + T13）。spec 要点：Problem = 内容基座无执行能力，攻击场景无法以可验证方式运行（§0.1 执行层/§9 B）；Solution = 路径 A 五唯一组件中的 B 阶段子集（glue 3 文件 + config 注册表/锁/mock 目标 + venv + tests 起步）；Testing = 外部行为断言（scope 四态出网=0、三场景命令实跑、result.json 字段断言）；Out of Scope = evidence/retest/engines.py、V15 全断言、RT-xx 对照表、CI 收口。

**to-tickets 执行记录**：7 张 tracer-bullet 工单已发布至 `.planning/阶段B-工单/`（每工单一文件），阻塞边 = 01/02/03 无阻塞 → 04 阻塞于 03 → 05 阻塞于 02/04 → 06 阻塞于 01/05 → 07 阻塞于 06。粒度自检：单片一个上下文窗口可承受（05 内部 = run.py 单模块 ~400 行上限）；quiz 步骤由门-P1 替代（总控 §二，A 阶段先例）。

| 工单 | 交付 | 矩阵行覆盖 |
|---|---|---|
| 01-deps-venv | constraints.txt + pyrit.lock + .venvs/pyrit 建立 | T8、T9 部分、M10、QA-B-01/05 |
| 02-scope | glue/scope.py + scope_keys.example.env | T6 部分、T10 部分、M11、V11（单测级） |
| 03-targets-mock | targets/llm_api.schema.yaml + mock_exam.yaml + pyrit_conf.yaml | T7、T10 部分、M7 部分 |
| 04-registry | glue/intent_to_cli.yaml + config/engines.yaml + schema 校验器 | T6 部分、T9、M9、C3、C6 部分、R5、D6/D7 |
| 05-run-entry | glue/run.py（Governor + 子进程安全 + run 生命周期 + V9 字段） | T6 部分、M8 部分、M12/M14/M15、R6、V1 部分 |
| 06-tests-verify | tests/ 全套 + V7/V11/V9/V14 集成验证 | T11、V7/V9/V11/V14、R9 |
| 07-ci-skeleton | .github/workflows/ci.yml 骨架（静态校验 job 实体） | T12 部分、QA-B-07 |

**门-P1 结论（2026-12-18）**：① 清单 28 行与模板 §三 分区一致，工单覆盖核对遗漏 = 0；② grill-with-docs 歧义清零（QA-B-01 用户拍板 + QA-B-02~08 自动裁决留档）；③ 每张工单三要素齐全（方案章节号｜生产组件｜完成态判据）；④ 红线核对通过 → **自动放行进入 P2**（总控 §二，不等待确认）。
