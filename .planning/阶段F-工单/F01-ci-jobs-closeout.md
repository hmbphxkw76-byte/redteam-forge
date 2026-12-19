# F01: ci.yml 三类 job 收口（冒烟/证据演练实体化 + V16 门禁并入 + G8 步骤 1/4 CI 化）

**What to build:** CI 三类 job（§8.3）全量实体化收口——static-checks job 增 V16 载荷门禁显式步骤与 G8 步骤 4 绝对路径 grep 步骤；smoke-test job 由占位转实体（venv CI 化重建 + G8 步骤 1 pip show pyrit Location 断言 + 场景族四族实跑 + V11 四态 + V12 黄金样例载体）；evidence-drill job 由占位转实体（mock_exam dry-run 全链 + V8 证据包结构断言载体）。完成后 = QA-B-07/QC-12 收口 + M29/M39 收口 + G8 四步的 CI 化承载（步骤 1/4）就位，Actions 三 job 全绿。

**Blocked by:** None (can start immediately)。

**Status:** ready-for-agent

三要素：方案章节号 §8.3 三类 job / §9.5 依赖缓存行 / §8.1 V16 校验方法列 / §7.5 步骤 1·4 / §9 F 行 ｜ 生产组件 .github/workflows/ci.yml + config/targets/mock_exam.yaml（数据级）+ tests/（如需载体步进） ｜ 完成态判据 三类 job Actions 全绿 + V16 显式步骤绿 + G8 步骤 1/4 CI 化步骤绿 + 四族场景实跑绿 + 全量零回归。

规格锚点（P1 已裁决，QC-F 编号见《阶段F-条目清单与工单集.md》§二）：

- **smoke-test job**（QC-F-01/F02 前置事实）：venv 重建按 constraints.txt 唯一基线（`python -m venv .venvs/pyrit` + `pip install -r config/constraints.txt`，POSIX 路径 `.venvs/pyrit/bin/python`——占位注释内 Windows 路径随本单修正）；重建后显式步骤断言 `pip show pyrit` Location 位于 repo 内 `.venvs/pyrit`（ADR-004；= §7.5 步骤 1 CI 化，QC-F-06）；载体 = `.venvs/pyrit/bin/python -m unittest tests.test_integration_verify tests.test_evidence_core`（V7 场景族 + V11 四态 + V12 黄金样例——§8.3 冒烟行字面；全量单测仍由 static job 系统解释器承载，零重复）。
- **场景族四族承载**（QC-F-10）：config/targets/mock_exam.yaml 数据级增条目 mock_promptfoo_style_01（family: promptfoo_probe，exchanges: 2，描述 PyRIT vendor 场景族口径）——schema_version 不递增（R9；QC-E-13 mock_mcp_01 先例；run.py 零 family 校验实测 = 纯描述性元数据）；test_integration_verify V7 载体步进断言四族（technique/adaptive/garak_probe/promptfoo_probe）各 ≥1 条实跑（命令可执行 + 零真实出网）。**此为场景族 mock 条目，非 promptfoo 引擎注册**（M16 延后边界不变）。
- **evidence-drill job**（QC-F-02）：复用 smoke job 的 venv 重建口径（或 depends_on smoke 复用 artifact——择优以 CI 分钟预算与可读性定，倾向独立 job 独立 checkout 保持并行快速失败）；载体 = `.venvs/pyrit/bin/python -m unittest tests.test_evidence_package`（mock_exam dry-run 全链 + V8 证据包结构全集断言——§8.3 证据演练行；QA-B-06 测试密钥 scope 口径 fail-closed 不豁免）。
- **static job 增两步骤**：① "V16 载荷门禁"显式命名步骤（QC-F-03）= `python -m unittest tests.test_payload_registry`（三负例/哈希一致/溯源完整）+ 核心 .txt 字节固定断言（git diff 为空口径——checkout 工作树内 `git diff --quiet` 于载荷核心子树）；② "G8 步骤 4 绝对路径 grep"步骤（QC-F-07）= `git grep -I -n -E` repo 外绝对路径模式（`D:\\`、`C:\\`、`/Users/` 等）于 tracked 面，排除 `.planning/`（编排层文件路径引用合法）与检测命令自身字面（决策 19 G1 `--exclude=ci.yml` 检测脚本唯一合法引用处同构）；命中即 fail。
- **CI/CD 原则全程有效**（总控 §9.5）：快速失败（job 序 = 静态 → 冒烟 → 证据演练——占位转实体后 job id 顺序即此序）；concurrency 去重既有；pip 缓存 cache-dependency-path = config/constraints.txt；零密钥全 mock（QA-B-06）；timeout-minutes 各 job 显式（venv 重建 + 安装预算，参考 static job 10 分钟口径按实测定）；Kali/AD system 态实跑不上 runner（§9.5 运行器边界）。
- **分支保护③联动**：job id `static-checks` 已是必检——本单新增 smoke-test/evidence-drill 两 job **不**自动纳入必检（required_status_checks 变更走 gh api 单独裁决；登记 P3 收口时随门-P3 判据核定，默认保持 static-checks 单必检不扩）。

- [ ] 验收准则 1：smoke-test job 实体化——venv 重建 + pip show pyrit Location 断言（G8 步骤 1 CI 化）+ 四族场景实跑 + V11 四态 + V12 黄金载体全绿（Actions run 留证）
- [ ] 验收准则 2：evidence-drill job 实体化——mock_exam dry-run 全链 + V8 结构断言载体全绿（Actions run 留证）
- [ ] 验收准则 3：static job 增 V16 显式步骤 + G8 步骤 4 grep 步骤全绿（三负例阻断 + 绝对路径 = 0）
- [ ] 验收准则 4：mock_promptfoo_style_01 数据级增条目落地（R9 不递增）+ V7 载体四族步进断言绿 + 全量零回归（双口径基线：PYTHONPATH= 清空 + .venvs/pyrit 解释器）
- [ ] 验收准则 5：三类 job Actions 全绿 run 留证 + 模板 §三 M29/M39 行三列回写（F 收口注记）
