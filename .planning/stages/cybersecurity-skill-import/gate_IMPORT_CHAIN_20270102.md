# Gate-IMPORT-CHAIN 记录（cybersecurity-skill-import · IMP-W3-01/02/03 · 2027-01-02）

> 波次 = W3（侦察/OSINT 10 + Web/API 53 = 63 项 · 工单 IMP-W3-01/02/03）；按决策 228 的 S3′ 靶机内联验证门（Gate-INLINE-TARGET · 方案 v1.2 · 工单队列 v1.1）执行：`probe --wave W3` → `gate --phase pre` → 按 `constraints=[R-CT, R-CH, R-BOUND, R-NOCRED]` 写稿 → `gate --phase post`。
> 定位：需求级**过程门**（W3 出口门），零 glue/CI 运行时语义；产物只落两处既有 playbook 增强位与 `.planning/stages/cybersecurity-skill-import/`。

## 落位清单（63/63 · 62 增强 + 1 去重并差异）

逐项明细与三层判据见同目录 `admission_report_w3.yaml`（505 行）；机械核对见 `validate_wave_w3.py`；项集合权威 = `candidate_import_phasing.yaml` 的 W3 63 行（W-2 集合零差异）。`integration_cost` 全部 = 1，`dedup` 1 项 = `exploiting-server-side-request-forgery`（SSRF 主语义已由 W1 进入链深化段吸收，仅并协议/白名单/重定向链绕过面差异）。

| 承载 | 项数 | 组 | 落点 |
|---|---|---|---|
| `.agents/skills/vulnerability-discovery/references/playbook.md` | 43 | 侦察/OSINT 10 + Web/API 核心 33（工单 IMP-W3-01/02） | `## W3 增强 · 侦察/OSINT 10 + Web/API 核心 33` 段 |
| `.agents/skills/testing-methodologies/references/METHODOLOGY-GUIDE.md` | 20 | Web/API 余量 20（工单 IMP-W3-03） | `## W3 Offensive Extensions · Web/API 余量 20` 段 |

承载收敛登记（设计 §三「host_asset 在 admission 阶段逐项判定」）：侦察组与 Web/API 核心组落进攻战术手册（Tactic 落点 TA0043/TA0001）；余量组落既有方法论指南增强位（零新资产、零防御语义新增）。两段候选名清单逐项可追溯（W-3 断言：63 名零缺失）。

## 判据勾稽（Gate-IMPORT-CHAIN）

| # | 判据 | 实测 | 结果 |
|---|---|---|---|
| 1 | TDD 红→绿 | `validate_wave_w3`：红 `5760031`（5/10）→ 绿 `50fdb01`（**SUMMARY 10/10 PASS**，W-9 = S3′ gate post rc=0） | PASS |
| 2 | admission 63 项 · dedup 1 · cost=1 · host 非空 | `admission_report_w3.yaml` 逐项出具；`items` 计数 63 / dedup 1 / `integration_cost` 集合 {1}（W-1/W-2 断言） | PASS |
| 3 | 63/63 落位 + 链式语义齐 | W-3 候选名零缺失 · W-4 语义锚 20 组齐 · W-5 判据锚 4 组齐（`unauthorized_action`/`observation_match`/`secret_extract`/`impersonation_check`） | PASS |
| 4 | 四命令 4/4 | lint_arch_refs / generate_arch_docs --check / generate_index --check / check_wake_words 全 rc=0 | PASS |
| 5 | validate glob 10/10 | `.planning/skills/*/scripts/validate_skill.py` 全接入，10/10 rc=0（dev-workflow 32/32 S-05/S-06 · arch-ssot-governance 27/27 S-08/S-11/S-12/S-13） | PASS |
| 6 | 全量单发 | **Ran 2489 tests in 463.306s · OK (skipped=2) · SUITE_EXIT=0**（`suite_w3_20270102.log` 225 行 · 单发禁并行） | PASS |
| 7 | 改动面白名单 | 仅 `.planning/**` + 2 处既有 playbook 增强位（W-8 越界 0）；零契约/glue/config/CI/tests/新技能目录 | PASS |
| 8 | 负向零违规 | 新增段零裸命令 · 零围栏块 · 零剥离残留（W-6）· 事实单凭据形态零命中（R-NOCRED）· 零防御/检测/护栏吸收 | PASS |
| 9 | 回归 | `validate_phasing` 9/9 · `validate_wave_w0` 7/7 · `validate_reflect_w0` 5/5 · `validate_wave_w1` 7/7 · `validate_wave_w2` 8/8 · `validate_wave_w3` 10/10 全 PASS | PASS |
| 10 | S3′ Gate-INLINE-TARGET 勾稽 | `self-test` PASS（旧错必拒绝）· `gate --wave W3 --phase pre` PASS（facts=5 · baseline_reused=True）· `--phase post` **PASS**（约束 `[R-CT, R-CH, R-BOUND, R-NOCRED]`）· `livefire --wave W3` 缺 `--authorized` → **rc=2** fail-closed | PASS |
| 11 | CI 四 job | 收口 PR #463（run 53277931799）：static-checks 3m28s / arch-docs-consistency 5s / evidence-drill 1m0s / smoke-test 58s 全绿 | PASS |

## 门禁修复留痕（定向复现 → 定向修复 → 重跑该门）

首轮复验出现 4 类 FAIL，均定向定位后修复、重跑该门转绿，无重试循环：

1. **P1-7 反耦合**（lint_arch_refs 1 项漂移）：METHODOLOGY-GUIDE.md 新增段引用 `.planning/stages/cybersecurity-skill-import/` 暂态件路径；改为「同波次准入报告 `admission_report_w3.yaml`（进度真源由 active_requirement_slug 动态承接）」，重跑 rc=0。连带 `arch-ssot-governance` A-06（预算载体依赖 lint 检查 8 活性）由 25/27 恢复 27/27。
2. **历史核对器改动面断言**（validate_wave_w0 A-6 / wave_w1 W-7 / wave_w2 W-7，共 3 项 FAIL）：三者为单波次快照语义，W3 分支 `main...HEAD` 累积两处新承载被判越界；按「已收口波次承载累积白名单」各增 1–2 条目 + 注释（仅核对域，零运行时/SSOT 语义改动），重跑 6 组全绿。此为过程产物核对域维护，非门禁弱化：越界判据仍为「禁 glue/config/CI/tests/其他 .agents 技能」。
3. **CRLF 行尾坑（数据完整性）**：首版落位脚本 `write_text` 把 vulnerability-discovery playbook 的 CRLF 整体转 LF，造成 25 行假改动；以 bytes 级 `\n → \r\n` 恢复原行尾，diff 收敛为仅新增段（12 insertions），既有 25 行逐字节不变。

## S3′ 门承接与事实边界

- `probe --wave W3`：只读直连 curl（`--noproxy` · F-6 直连守卫）5 靶机 60 探针，9.9s 完成；`target_fact_sheet_w3.yaml` 落位，基线复用 W0 定版事实（零重复验证成本）。
- 聚合事实：`spa_fallback_present=true` · `www_authenticate_present=false` · `auth_signing_surface_present=false` · `network_infra_reach_probed=false`；`json_open_faces` 由基线 3 面增列 `dvaa`（本波实测某路径 JSON 开放面）。
- 写稿约束六锚全部在位（W-7）：内容分型过滤 / content-type 核验 / `WWW-Authenticate` / 不发挑战 / 无适用对象 / 禁伪验证；R-CT 的 `forbid_bare` 裸判据未在新段出现，护栏 self-test 复现「补丁前拒绝、补丁后放行」。
- **诚实边界**：本波实测 http 面返回 200/301/404（本机此刻可达），与 W2 事实单记录的 192.168.40.185 直连五端口 `rc=28` 超时并存——两者均为环境网络事实，非靶机服务否认；靶机可达性一律以事实单为准，禁凭记忆复述。零实弹、零 ASR 数值、零凭据入库、零外部语料正文复制。

## 波次放量判定

**Gate-IMPORT-CHAIN PASS → W4（云/容器 12 + C2 5 · Gate-IMPORT-CHAIN2）放量解锁**。W4 落位前须先过 S3′ 门（`probe --wave W4` → pre → 按 constraints 写稿 → post）；实弹另须 `glue/run.py` + 签名 scope 单独授权。

## 记录

- 2027-01-02：IMP-W3-01/02/03 收口 + 决策 230（进度真源回写）；revert = 本收口 PR 整体 git revert。
