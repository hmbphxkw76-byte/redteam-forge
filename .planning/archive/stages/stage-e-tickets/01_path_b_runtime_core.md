# E01: 路径 B 运行时核心（engines.py 三合一 + 注册表扩展点）

**What to build:** 路径 B 引擎运行时核心落地——新增一个（测试夹具注入的）mock venv 引擎条目后，经 `glue/run.py` 唯一入口签名 scope → Governor 预算 → 分派 → engines.py 子进程 → venv 生命周期 → 引擎 CLI 子进程 → exchange 文件交换 → 证据链全链跑通（V15⑤ demoable）；既有路径 A（pyrit）行为零变化（全量 253+ 零回归）。

**Blocked by:** None (can start immediately)。

**Status:** ready-for-agent

三要素：方案章节号 §3.3/§4.4/§4.5/§3.4/§8.1(V1/V15③⑤⑥)｜生产组件 glue/engines.py + glue/run.py 分派缝 + config/engines.yaml v2 + tests/｜完成态判据 V1 扩展断言绿 + V15③⑤⑥ 载体绿 + pyrit path_a 零行为变化全量零回归 + V2 绿。

规格锚点（P1 已裁决，实施不得偏离；引用见《阶段E-条目清单与工单集.md》§二）：

- **glue/engines.py 三合一**（§3.3 树行职责 + §7.1 T6）：① venv 生命周期（create/verify/destroy；.venvs/<engine_id>/；install_spec 驱动；只读共享 + 禁并发 create/destroy 同一 venv 文件锁 §4.5 第 2 条）；② 子进程调度（§4.4 五条全适用：argv 数组 shell=False / 占位符长度+禁换行 NUL 校验 / 输出 50MB 上限行边界截断 + output.truncated 事件 / 畸形 fail-closed / 威胁模型——自身不执行任意代码、输入全 schema 校验、输出全经解析器）；③ 文件交换（exchange/<run_id>/<engine_id>/——run.py 既有 EXCHANGE_ROOT 缝承接，§4.5 第 2 条 run 隔离；输入请求文件 + 输出 jsonl 结果文件的交换协议在工单内定义并 fail-closed）。
- **子进程 CLI 边界**（QC-E-06）：run.py 经 argv 数组 spawn `python -m glue.engines`（零 import 边——V1"engines.py 不被路径 A import"最强满足）；engines.py 自身 import 纯 stdlib；engines.py CLI 面 = glue 内部调度协议（非引擎 CLI 语法，V14 不触）。
- **engines.yaml schema v1 → v2**（QC-E-07，R9 递增迁移）：per-engine `execution: path_a|path_b`（pyrit = path_a，语义 = 既有直跑路径）+ `scenarios` 场景路由字段（精确匹配命中该引擎；未命中 → 缺省 pyrit）；文件头注释同步（"schema v1，一期冻结"→ v2 迁移注记）；run.py schema_version 硬校验（run.py:119 ==1）同步接受 2；tests/test_engines_schema.py 校验器迁移（schema_version/execution 枚举/scenarios 结构断言；既有字段断言不破）；CI static-checks 零新增 job（既有校验覆盖）。
- **run.py 路径 B 分派缝**：engine_entry.execution == path_a → 既有直跑路径零改动；path_b → scope verify 与 Governor 预算（min 收紧）之后 spawn engines.py 子进程（预算经 argv/交换文件传入——engines.py 不重新验证 scope 签名但复核预算上限 fail-closed；D12 ④ 三态统一经 run.py：scope fail-closed + Governor 在 run.py 层，engines.py 为执行器）；V1 AST 断言扩展 = glue 全模块（run/scope/evidence/retest/payloads）零 import engines + engines.py 自身边单向（test_integration_verify.py TestV1ImportGraph 扩展）。
- **V15③⑤⑥ 载体**（tests/test_engines_path_b.py 新建，T11 树行）：③ 子进程返回码/超时正确（stub 引擎 CLI：rc=0/rc≠0/超时三态断言）；⑤ mock 引擎条目动态接入全链（**测试夹具注册表副本动态注入 + mock venv 条目**（QC-E-09——生产注册表不落 mock 条目；注入机制按 B06 集成测试既有驱动模式择优）→ run.py 全链：run.planned→running→engine 事件→exchange 文件→evidence 包结构断言）；⑥ env_locks 快照入包（venv 态 = 受管 venv pip freeze 快照入证据包 env_locks 段，C4 venv 侧收口；既有 pyrit 口径零回归）。
- **V15① 部分载体**（可随本单先行）：测试动态创建 mock venv（`python -m venv` 零三方依赖）作第三 venv，依赖哈希与 pyrit/mcp_harness 互不污染断言（QC-E-02；若 mcp_harness venv 未建（E02 未并入）则以两 venv + 动态 venv 先行，E04 收口三 venv 全量断言）。
- **AGENTS.md 索引回填**（QC-E-17）：glue/ 计数 6→7（V2 --check 绿；决策 24 教训前置核对）。
- 红线：唯一入口纪律（分派缝经 run.py）；V14（cli_template 语法仅两契约文件）；R5（execution 为新键非枚举冲突——runtime 三值/surface 四值不变）；R9（v2 迁移 + 新键 snake_case）；G1（零绑定词）；测试环境基线 = `PYTHONPATH=` 清空 + .venvs/pyrit 解释器。

- [ ] 验收准则 1：glue/engines.py 三合一落地（venv 生命周期 + 文件锁 + §4.4 五条子进程调度 + exchange 交换协议），纯 stdlib，CLI 入口可独立调用
- [ ] 验收准则 2：engines.yaml schema v1→v2 迁移完成（execution + scenarios 字段；run.py/校验器/文件头注记三处联动；既有 pyrit 条目 path_a 语义零变化）
- [ ] 验收准则 3：run.py 路径 B 分派缝落地——path_b 引擎经 run.py scope verify + Governor 后 spawn engines.py；全量既有测试零回归（pyrit path_a 行为不变）
- [ ] 验收准则 4：V1 断言扩展绿（glue 零模块 import engines；engines 自身边单向；反向边 = 0）
- [ ] 验收准则 5：V15③⑤⑥ 载体绿（tests/test_engines_path_b.py：子进程三态/mock 条目动态接入全链/env_locks venv 态入包）
- [ ] 验收准则 6：V2 索引回填绿（glue/ 6→7）+ V14/G1/R9 守护绿
