# SDE-A-04 PDF/7z 依赖评审与锁定（dependency_review · 工单 1226-E3）

> version: 0.1.0 | 2026-12-25 | slug: `skill-driven-engagement-platform` | stage: A
> 工单依据：`.planning/stages/skill-driven-engagement-platform/A/item_list_and_tickets.md` §二 SDE-A-04 行（设计章节号 §五 5.3、§十一 D-05、§九 A-03）+ M1 细化清单 `.planning/stages/skill-driven-engagement-platform/A/sde_a01_readonly_kickoff_checklist.md` §二 SDE-A-04。
> 口径来源（只引章节号与行号锚，不复述规格）：设计文档 `.planning/requirements/skill-driven-engagement-platform/skill_driven_engagement_platform_design.md` v0.2.1 §五 5.3（design :316-321，其中 :320「首选纯 Python 可审计依赖」+「锁进独立 venv 锁定文件」）+ §十一 D-05（design :423「隔离 venv 引入锁定第三方依赖，须过 license/maturity 评审与 lock 冻结」）。
> 硬红线：禁混装 `.venvs/pyrit`（ADR-004 pyrit 精确锁专仓；设计 v0.2.1 评估②订正已删除「锁进 .venvs/pyrit」选项）；不引入未评审依赖。
> 预确认：用户 2026-12-25 18:38 全量授权（写入面 = dependency_review.md + lock 草案）。

## 一、评审范围与候选集

- **用途**（设计 §五 5.3 :320）：`report.md` → 模板渲染 → PDF（文件名 `OSAI-OS-<OSID>-Exam-Report.pdf`）→ `.7z` 打包 → `report.exported` 记 hash 与文件清单。
- **候选集**：PDF 引擎 ≥2（ReportLab / fpdf2）+ 7z 库 ≥2（py7zr / libarchive-c）——满足工单 `done_when`「至少 2 个候选方案对比」。
- **四维判据**（item_list §二 SDE-A-04）：license / 成熟度 / 可审计性 / 离线可装性，逐项留证（来源+版本号）。
- **评审方法**：WebSearch 实时快照（2026-12-25）核对 PyPI 项目页 license/版本/发布日期 + 本机隔离 venv 安装实测（`importlib.metadata` license 逐包取证 + pip freeze 闭包 + 冒烟运行）。venv 为评审用一次性环境 `.venvs/pdf7z_eval`（gitignored，不入仓；正式锁定位 `.venvs/report_export` 随后续模块落盘工单实建）。

## 二、PDF 引擎候选对比

| 维度 | 候选 1：ReportLab 5.2.0 | 候选 2：fpdf2 2.9.0 |
|---|---|---|
| **license** | BSD-3（OSI Approved BSD；Copyright (c) 2000-2025 ReportLab Inc.）——无 copyleft 传染，商用/内嵌合规负担最低 | LGPL-3.0-only（PyPI license expression 实测）——弱 copyleft，分发/链接形态需合规评估 |
| **成熟度** | 2009 首发至今 106 releases（packagetrack.dev 发版史）；Development Status 5 - Production/Stable；5.2.0 发布于 2026-12-22（PyPI Key dates）；PyPI 累计下载 1.0B+（pepy.tech 2026-12 快照） | 2017 首发至今 55 releases（pyspect 包档案）；Production/Stable；2.9.0 发布于 2026-10-29（PyPI）；1300+ 单测 + 350+ 参考 PDF 三校验器（项目 README） |
| **可审计性** | 主路径纯 Python（wheel `py3-none-any`，TUNA 索引实测）；C 加速仅可选 extra（accel/pycairo/bidi/shaping）；官方安全响应链完整——5.1.3 rl_safe_eval 资源耗尽修复（isec.pl 报告）+ 5.2.0 资源耗尽缓解（官方 changelog） | 纯 Python；已知 GHSA×2（SVG `<use>` 指数膨胀资源耗尽，2.8.8 加固——pyspect 安全档案）；维护活跃 |
| **离线可装性** | 运行依赖仅 pillow 系（Windows 轮子齐备）；国内镜像（TUNA/Aliyun）覆盖；本机 venv 实测安装成功 | 依赖 pillow + fontTools（项目 README「very few dependencies」）；镜像覆盖同左 |

## 三、7z 库候选对比

| 维度 | 候选 1：py7zr 1.1.4 | 候选 2：libarchive-c 5.3 |
|---|---|---|
| **license** | LGPL-2.1-or-later（PyPI license 字段实测）——库级 copyleft，未经修改的库调用形态合规负担可控 | CC0 Public Domain（PyPI license 字段实测）——最宽 |
| **成熟度** | 2019 起持续维护；官方 security policy 明文 1.0.x = supported stable（readthedocs §3.1）；1.1.4 为当前版（docs 手册 v1.1.3 后续修订）；下游 aqtinstall 等活跃使用（PyPI Use Cases） | 5.3 发布于 2025-05-22（PyPI Key dates）后无新发版；维护节奏慢但稳定；python 3.12/3.13 tested |
| **可审计性** | 纯 Python 实现 7z 格式规范（lzma 走标准库 liblzma）；过滤器/加密经小依赖集（pycryptodomex/pyppmd/pybcj/pyzstd 系，均有源码或纯 Python 轮）；算法支持矩阵官方文档留证（readthedocs API 文档） | ctypes 绑定 → 审计面必须含系统 libarchive C 库；行为随 OS/发行版 libarchive 版本漂移（官方 Compatibility 节自认 macOS 旧版不兼容需 LIBARCHIVE env 指路） |
| **离线可装性** | 纯 py3 wheel 无平台绑定；13 包闭包全镜像覆盖；本机 venv 实测安装+压缩回读成功（见 §五） | **pip 包仅 ctypes 绑定层**——实际功能需系统 libarchive 动态库；Windows 无预装，离线机需自备 DLL 并配 LIBARCHIVE env（官方文档明示）——离线场景可装性显著弱 |

## 四、选定结论

- **PDF 引擎 = ReportLab 5.2.0**（精确锁 `reportlab==5.2.0`）。理由：① license 维度 BSD-3 无传染，与仓内既有依赖谱系（pyrit BSD 系）兼容面最宽；② 成熟度维度下载体量（1.0B+）、发版史（106 releases）、官方安全响应链最完整；③ 能力对齐设计 §五 5.3 :319 模板渲染与 `{{evidence:...}}` 引用校验的复杂排版需求（Platypus flowable 体系）；④ 满足 :320「首选纯 Python 可审计依赖」明文偏好。
- **7z 库 = py7zr 1.1.4**（精确锁 `py7zr==1.1.4`）。理由：① 离线可装性为决定性优势——纯 Python 无系统库依赖（libarchive-c 在 Windows 离线环境需自备 libarchive DLL，直接违背本仓离线可装性判据）；② :320「首选纯 Python 可审计依赖」明文偏好；③ LGPL-2.1+ 在「独立 venv 子进程调用、零库源码修改」的使用形态下合规负担可控（license 义务不向调用方代码传导）。
- **候选否决登记**：fpdf2（LGPL-3.0-only + 排版能力面较窄）；libarchive-c（离线可装性否决——系统库依赖）。
- **两项均为未评审不得引入红线下的已评审依赖**：本记录 + lock 草案 + venv 实测三重留痕后引入；engines.yaml 引擎条目注册与 venv 实建随 `glue/report_export.py` 落盘工单执行（SDE-A-05 判据清单内模块；本单零 glue 代码零 engines.yaml 改动）。

## 五、实测留痕（2026-12-25 本机）

- 环境：隔离 venv `.venvs/pdf7z_eval`（CPython 3.13.14，Windows 布局 Scripts/）；与 `.venvs/pyrit` 物理隔离（禁混装红线全程遵守）。
- 安装实测：`pip install reportlab==5.2.0 py7zr==1.1.4` 成功，闭包 13 包（freeze 快照 = lock 草案逐行来源）。
- 逐包 license 取证（`importlib.metadata`）：reportlab BSD / py7zr LGPL-2.1-or-later / pycryptodomex BSD,Public Domain / brotli MIT / pyppmd LGPL-2.1-or-later / pybcj LGPL-2.1-or-later / multivolumefile LGPL-2.1+ / inflate64 LGPL-2.1-or-later / backports.zstd PSF-2.0 / psutil BSD-3-Clause / texttable MIT / charset-normalizer MIT / pillow MIT-CMU。
- 冒烟实测：ReportLab 生成 A4 PDF 1378 字节成功；py7zr 压缩回读条目名保留（`OSAI-OS-TEST-Exam-Report.pdf` 命名形态按 §五 5.3 :320 规则）成功。
- 镜像注记：宿主 pip 默认源 TUNA 对 pip UA 返回 403（curl 同 URL 200，镜像端 UA 策略）；本次实测单次改用 Aliyun 源完成，未改动用户级 pip.ini。锁定版本号与源无关（wheel sha256 由 pip 校验）。

## 六、lock 草案落盘

- 文件：`config/engines/report_export.lock`（工单占位符 `<pdf_export>.lock` 的落地名——对齐设计 §六改造清单与 SDE-A-05 判据行的未来模块实名 `glue/report_export.py` + 命名 10 硬规则 snake_case；一把锁覆盖 PDF 渲染 + 7z 打包两用途，与设计 §5.3 流水线单模块委托口径一致）。
- 形态：对齐 `config/engines/mcp_harness.lock` 先例（头部注记：generated/interpreter/重建口径/锁定依据/隔离约束/草案性质 + freeze 逐行闭包）。
- 性质：**草案**——正式激活（engines.yaml `install_spec` 增行 + `.venvs/report_export` 实建）随 report_export 模块落盘工单；本单不触碰 engines.yaml。
- venv 布局规划位：`.venvs/report_export`（Windows `Scripts/`，与 mcp_harness.lock 头注同构）。

## 七、自检与 done_when 对照

| 判据（item_list §二 SDE-A-04） | 结果 |
|---|---|
| 至少 2 个候选方案对比（PDF/7z） | PASS——§二/§三 各 2 候选四维全对比 |
| license、成熟度、可审计性、离线可装性逐项留证 | PASS——§二/§三 表内逐格带来源（PyPI/packagetrack/pepy/readthedocs/pyspect）+ §五本机取证 |
| 选定方案精确锁版本 | PASS——reportlab==5.2.0 + py7zr==1.1.4 + 闭包 13 包逐行 freeze |
| 不引入未评审依赖 | PASS——零 engines.yaml 改动零 glue 代码；lock 为草案性质，正式激活随模块落盘工单 |
| max_steps = 8 | 执行步内完成（调研→评审→锁草案→自检→收口） |
| PR CI 四绿 | 收口时核验（恒定路径） |

## 记录

- 2026-12-25 v0.1.0：工单 1226-E3 评审落盘；候选四维留证齐；锁定 reportlab==5.2.0 + py7zr==1.1.4；lock 草案 `config/engines/report_export.lock` 同批落盘。
