# 工单队列（ad-tooling-asr-optimization · item_list_and_tickets）

> 版本：v1.1｜日期：2026-12-30｜配套设计方案 v1.1 · 总控 v1.1｜状态：设计阶段定稿；实施自 2026-12-31 起（用户 19:15 限定）。
> 工单三要素 = 设计章节号 ｜ 生产组件/改动面 ｜ done_when。

## 一、WP0 通用性声明（设计方案 §二 G1 · §六 WP0）

| 工单 | 设计章节号 | 生产组件/改动面 | done_when |
|---|---|---|---|
| ADS-00 | 设计方案 §三.2 / §六 WP0 | `.agents/skills/ad-domain-attack/SKILL.md` 策略节首段（目标无关硬口径）+ `tests/engines/test_engines_system_runtime.py`（SKILL 合规断言，如需） | SKILL 含「按攻击面与阶段路由 / 目标由签名 ROE T1 注入 / 禁硬编码目标」口径；test_engines_system_runtime 绿；四命令 + `check_wake_words.py` EXIT 0 |

## 二、WP1 场景旗标/枚举场景（设计方案 §二 G2 · §四 · §六 WP1）

| 工单 | 设计章节号 | 生产组件/改动面 | done_when |
|---|---|---|---|
| ADS-01a（红） | 设计方案 §四 / §六 WP1 | `tests/engines/*`、`tests/framework/*` 新增/修订断言（先红） | 新旗标/新场景路由断言失败在案（红提交） |
| ADS-01b（绿） | 设计方案 §四 / §六 WP1 | `config/engines.yaml`（`real_ad_dc_smb_netexec` cli_template 扩旗标或新增 LDAP 枚举场景卡）、`config/scenarios/catalog.yaml`、`rules/framework-mapping.yaml`（若新卡）、精确集合断言同步；`skill-onboarding` 检查单 | 红→绿两笔提交在案；`glue/run.py` 路由可解析（fail-closed 不变）；对应测试 + 全量单发 EXIT 0；三命令 + validate_skill glob 绿；索引回填（如需） |

## 三、WP4 漂移回填与身份锚点（设计方案 §二 G4 · §六 WP4）

| 工单 | 设计章节号 | 生产组件/改动面 | done_when |
|---|---|---|---|
| ADS-02 | 设计方案 §六 WP4 / §九 | `config/engines/ad_system_real.lock` 注释与 collection_notes（18.19→18.129 口径回填、machine-id/ED25519 锚点引用）+ 对应测试同步 + `.planning/spike/` 证据 | lock 地址口径修正且测试绿；锚点证据在档（凭据零出现）；四命令 + 全量单发 EXIT 0 |

## 四、WP5 ROE 预算配额条款（设计方案 §二 G5 · §六 WP5 · L1 先拍板）

| 工单 | 设计章节号 | 生产组件/改动面 | done_when |
|---|---|---|---|
| ADS-03 | 设计方案 §二 G5 / §五 / §六 WP5 | `.planning/governance/roe-*.md`（模板/基线条款）+ `.planning/skills/roe-authoring/scripts/roe_check.py`（如需）+ `tests/test_roe_*.py` | **已拍板（2026-12-30 19:20）：1/4 默认值 = 参数化配置项**（默认 ≤1/4 总尝试，按 engagement 配置可调）；条款成文；机检/测试绿；已签实例重确认/digest 重签（如语义变化）；全量单发 EXIT 0 |

## 五、WP2 mitm6 安装与登记（设计方案 §二 G3 · §六 WP2）

| 工单 | 设计章节号 | 生产组件/改动面 | done_when |
|---|---|---|---|
| ADS-04 | 设计方案 §二 G3 / §六 WP2 / §九 | Kali 执行机 apt 安装（候选 0.3.0-0kali1）；许可证 GPL-2.0 按 `e03` 口径登记（新证据落 `.planning/spike/`）；`config/engines/ad_system_real.lock` 增列 mitm6（**已拍板 2026-12-30 19:20** · 判定依据 = 能有效提升攻击成功率；同步精确集合断言）；如纳引擎路由走 `skill-onboarding` | 安装实测版本记录在档；许可证/来源/维护状态登记；lock 增列 mitm6 且测试同步；证据留档；四命令 + 全量单发 EXIT 0 |

## 六、WP3 kerbrute 引入（设计方案 §二 G3 · §六 WP3）

| 工单 | 设计章节号 | 生产组件/改动面 | done_when |
|---|---|---|---|
| ADS-05 | 设计方案 §二 G3 / §六 WP3 | Kali 执行机二进制（GitHub Releases，Apache-2.0）；校验和/来源证据落 `.planning/spike/`；许可证登记 | 版本与 SHA-256 校验和、来源 URL 在档；许可证（Apache-2.0）登记；凭据零出现 |

## 七、验收总口径（设计方案 §十 · 门-P3 判定材料）

1. WP0–WP5 全部完成并合入 main（CI 四 job 绿、全量单发 EXIT 0），每 WP 有门-T/门-P3 证据。
2. SKILL 目标无关策略节 + 通用性硬口径在位；四命令 + `check_wake_words.py` 绿。
3. 至少一条高收益枚举路径已注册并经 `glue/run.py` 路由可解析（签名 scope fail-closed 不变）。
4. mitm6/kerbrute 缺口登记完成（或明确未装的能力缺口）；lock 漂移与身份锚点回填完成。
5. ROE 模板配额条款拍板成文；`roe_check.py` + ROE 测试绿。
6. 凭据零泄露、证据链完整、零目标硬编码、active slug 切换事务合规（实施启动时同 PR 置位）。

## 八、效果门（事件触发待办 · 需实弹授权）

| 待办 | 触发 | 指标（设计方案 §七.4） | 呈现/复现载体（§七.5） | 状态 |
|---|---|---|---|---|
| EF-01 真实 run 回填 | WP1/WP2 落地且用户授权实弹 | 枚举覆盖有值率 · ASR（尝试级 k/n + Wilson 95% CI 对照 B2 24/48=50.00%）· AD 预算占比 ≤25%（报告统计软闸）· 批处理耗时节省 | 证据包（JSONL + 哈希链 + run-id）→ `rebuild_summary_and_report`（V4 重建）→ 收尾报告四指标 + `execution_status.md` 决策行；专业版式可调 `red-team-reporting` 技能；复现 = 哈希链 + lock/机器锚点 + 复现命令清单 | 待触发 |

## 九、记录

- 2026-12-30 v1.0：随设计方案 v1.0 落盘；WP0–WP5 共 6 工单（ADS-00/01a/01b/02/03/04/05）+ 效果门待办 EF-01；实施自 2026-12-31 起（用户 19:15 限定）；未改共享账本与 active slug。
- 2026-12-30 v1.0 增补（用户 19:20 拍板留痕）：ADS-03 = 1/4 默认值参数化配置项；ADS-04 = 批准扩充 `ad_system_real.lock` 工具集纳入 mitm6（同步精确集合断言）。待拍板项清零；工单 frontier 不变（ADS-00 起）。
- 2026-12-30 v1.1：随设计方案 v1.1 同步升版引用；工单内容无实质变更，详见设计方案 §十二 v1.1 记录。
