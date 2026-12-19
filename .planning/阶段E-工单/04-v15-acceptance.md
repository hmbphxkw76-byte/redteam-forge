# E04: V15 七断言收口（§9 E 行完成态判据）

**What to build:** V15 断言 ①–⑦ 全量收口为绿——阶段 E 完成态判据（§9 E 行"V15 全断言过"）兑现，阶段 E P3 验收输入就绪。本单 = 验收聚合单：补齐 E01/E02/E03 未覆盖的隔离断言（①②）与 docker 态断言（⑦ 收口），并跑全量守护（V1/V14/G1/R5/R9 + 全量测试零回归）+ E 行判据自检。

**Blocked by:** E02 + E03（两真实引擎条目并入后隔离面/调用面载体齐备）。

**Status:** ready-for-agent

三要素：方案章节号 §8.1 V15①②⑦收口/§9 E 行/§3.5（隔离事实）｜生产组件 tests/test_engines_path_b.py｜完成态判据 **V15 七断言全绿** + 守护全绿 + 全量零回归。

规格锚点（P1 已裁决）：

- **V15① 三 venv 依赖哈希互不污染**（QC-E-02）：.venvs/pyrit + .venvs/mcp_harness + 测试动态创建 mock venv（`python -m venv` 零三方依赖）三者依赖哈希（pip freeze 快照哈希）两两互不污染断言——字面"三 venv"满足；venv 生命周期（create/verify/destroy + 文件锁）同载体复核（E01 机制 + E02 实体 venv）。
- **V15② pyrit venv 内 import garak 失败**（QC-E-03）：经 .venvs/pyrit 解释器子进程断言 `import garak` 失败（M10 实测 count=0 口径延续；garak 不注册不安装）。
- **V15⑦ docker 态收口**（QC-E-10 诚实口径）：schema 枚举校验断言（runtime: docker 合法值在册）+ mock docker 条目校验通过断言（测试夹具）+ engines.py docker 分派 argv 构造断言（stub CLI——镜像 digest 口径 D12 ③ 在册）；真实 docker 引擎无条目（不造数据）。
- **V15③–⑥ 回归复核**：E01（③⑤⑥）+ E02（④）载体随本单全量复跑绿（防跨单回归）。
- **守护全绿**：V1（glue 零模块 import engines + 单向边集 + 反向 = 0）、V14（语法单点两契约文件 + harness 脚本/SKILL.md 零复制）、G1（发布面零残留）、R5（surface 四值/runtime 三值/execution 枚举）、R9（v2 迁移 + snake_case）、V2/V7/V8/V11/V12/V13/V4/V5/V3 零回归。
- **全量测试零回归**（双口径基线：`PYTHONPATH=` 清空 + .venvs/pyrit 解释器 discover）。
- **E 行判据自检**：§9 E 行完成态判据（V15 全断言过）逐条勾稽 → 阶段 E P3 验收输入（覆盖率矩阵 + 双轴评审 + R2 清单核对）就绪声明。

- [ ] 验收准则 1：V15① 三 venv 依赖哈希互不污染断言绿（pyrit + mcp_harness + 测试动态 venv）
- [ ] 验收准则 2：V15② pyrit venv 内 import garak 失败断言绿
- [ ] 验收准则 3：V15⑦ docker 态注册校验 + argv 构造断言绿（诚实口径：真实 docker 条目无、不造数据）
- [ ] 验收准则 4：V15③④⑤⑥ 复跑绿（跨单回归为零）
- [ ] 验收准则 5：守护全绿（V1/V14/G1/R5/R9 + 既有 V 项零回归）+ 全量测试双口径基线零回归
- [ ] 验收准则 6：§9 E 行完成态判据自检记录落档（V15 七断言逐条勾稽 = 阶段 E P3 输入就绪）
