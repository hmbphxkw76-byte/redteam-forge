# 01: 依赖锁与 PyRIT 隔离环境

**What to build:** 建立路径 A 的可复现运行环境——从零创建 `.venvs/pyrit`（Python 3.13.x，QA-B-01 基线），经 `config/constraints.txt` 精确锁联网安装 pyrit==1.2.1 与 PyYAML（仅装此 venv，禁系统/全局），并以 pip freeze 全量快照落 `config/engines/pyrit.lock`（头部注释记录解释器版本）。完成后 `python -m pyrit_scan --help`（venv 解释器）可用，且 venv 内 `import garak` 失败（依赖冲突事实 M10 的隔离面）。

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

**方案依据（章节号）:** §3.5 依赖锁定（pyrit==1.2.1 禁 >= 漂浮 + PyYAML 锁）｜§7.1 T8/T9 树行｜§2.1 D11/ADR-004（venv 唯一安装位）｜§8.1 M10｜QA-B-01/05
**生产组件（§7.1 树行）:** `config/constraints.txt`（T8）｜`config/engines/pyrit.lock`（T9）｜`.venvs/pyrit`（树行 .venvs/）
**完成态判据:** venv 内 `pyrit_scan --help` 退出码 0；`pip freeze` 与 pyrit.lock 一致；constraints.txt 无 `>=` 漂浮锁 pyrit/pyyaml；garak import 失败断言通过

- [x] config/constraints.txt 落盘（pyrit==1.2.1、PyYAML==6.0.5，精确等式锁）
- [x] .venvs/pyrit 建立 + 联网安装成功（用户预装，2026-12-18 核实合规：Python 3.13.13 + pyrit==1.2.1 仅装仓内 venv，系统 Python 无 pyrit——ADR-004 通过）
- [x] config/engines/pyrit.lock 快照（128 包，pip freeze 逐行一致 LOCK MATCH OK）+ 解释器版本注释
- [x] venv 隔离断言（pyrit 可用 / garak 缺失 ModuleNotFoundError）
