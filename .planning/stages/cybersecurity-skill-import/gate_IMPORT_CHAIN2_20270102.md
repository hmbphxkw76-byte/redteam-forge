# Gate-IMPORT-CHAIN2 记录（cybersecurity-skill-import · IMP-W4-01/02 · 2027-01-02）

> 波次 = W4（云/容器 12 + C2 5 + 钓鱼/社工 8 + 恶意软件/逆向 8 + AI 面随行 1 = 34 项 · 工单 IMP-W4-01/02）；按决策 228 的 S3′ 靶机内联验证门（Gate-INLINE-TARGET · 方案 v1.2 · 方法手册 v1.1 §五·补）执行：`probe --wave W4` → `gate --phase pre` → 按 `constraints=[R-NOCRED, R-REACH]` 写稿 → `gate --phase post`。
> 定位：需求级**过程门**（W4 出口门），零 glue/CI 运行时语义；产物只落既有承载位与 `.planning/stages/cybersecurity-skill-import/`。

## 落位清单（34/34 · 33 增强 + 1 去重并差异）

逐项明细与三层判据见同目录 `admission_report_w4.yaml`（34 项）；机械核对见 `validate_wave_w4.py`；项集合权威 = `candidate_import_phasing.yaml` 的 W4 34 行（W-2 集合零差异）。`integration_cost` 全部 = 1，`dedup` 1 项 = `performing-ai-driven-osint-correlation`（主语义已由 W0/W1 侦察段与头注吸收基线覆盖，仅并差异）。

| 承载 | 项数 | 组 | 落点 |
|---|---|---|---|
| `.agents/skills/infrastructure-attack-surface/references/playbook.md` | 17 | 云/容器 12 + C2 5（工单 IMP-W4-01） | `## W4 增强 · 云/容器进攻 12 + C2 基建 5` 段 |
| `.agents/skills/agentic-attack/references/playbook.md` | 8 | 钓鱼/社工 8（工单 IMP-W4-02 · sp_a2a_chain 前置承载 · P④ 分期） | `## W4 增强 · 钓鱼/社工 8 项` 段 |
| `.agents/skills/testing-methodologies/references/METHODOLOGY-GUIDE.md` | 8 | 恶意软件/逆向 8（工单 IMP-W4-02 · 研究向） | `## W4 Offensive Extensions · 恶意软件/逆向 8` 段 |
| `.agents/skills/vulnerability-discovery/references/playbook.md` | 1 | ai_face_follow 1（工单 IMP-W4-02 · 去重并差异） | `## W4 去重并差异 · AI 驱动 OSINT 关联` 段 |

## 承载收敛判定（设计 §三「host_asset 在 admission 阶段逐项判定」）

开工第一判定项实测：`.agents/skills/infrastructure-attack-surface/` 原先仅 `SKILL.md`（44 行 · execution: manual · surface_type: network_infra）与 `skill.yaml`，无 `references/playbook.md`；W3 走的是既有 references/playbook.md 与 METHODOLOGY-GUIDE.md 增强位。逐项收敛如下（全部零新顶层目录 / 零新技能目录 / 零新 surface_type 枚举 / 零契约改动）：

1. **云/容器 12 + C2 5 → infrastructure-attack-surface**：按 phasing/工单口径与 S3′ `gate --phase post` 的 `host_asset` 约定路径（`.agents/skills/<host>/references/playbook.md`），在既有技能目录内成形 `references/playbook.md`（与其余 7 份 playbook 同构：头注 provenance / 执行纪律 / 段 / 边界）；`SKILL.md` 与 `skill.yaml` 零改动（execution: manual 不变、契约不变、不新增 场景/动作）。**C2 零绕行**：TA0011 分期语义（E-1 改判 P4 · 零绕 `run.py` · 判据 `undetermined_registered`）沿用 ad-domain-attack TA0011 段口径并在新段显式登记。
2. **钓鱼/社工 8 → agentic-attack playbook（sp_a2a_chain 前置承载）**：`sp_a2a_chain` 的 surface 为 agent_framework（节点链 discovery_spoof → impersonation → delegation_hijack，fallback `mock_agentic_01`），其知识承载为 agentic-attack playbook；**仅知识文本，`config/attack_paths/sp_a2a_chain.yaml` 运行时与任何契约零改动**（不误读为运行时/契约改动）；本组带零实弹声明（W-7）。
3. **恶意软件/逆向 8 → testing-methodologies METHODOLOGY-GUIDE.md（研究向）**：8 项为逆向/反混淆方法论（研究向），逐项收敛至既有指南增强位（W3 同承载延伸）；`benchmark-datasets` 现承载 `references/BENCHMARK-CATALOG.md` 为 LLM 安全基准目录，不承载逆向方法论，本波不占位、零新增资产（已留痕可复议）。
4. **AI 面随行 1 → vulnerability-discovery playbook（TA0043 侦察承载 · 去重并差异）**：按判据① 命中即归并，仅并差异（四相编排细化 + 工具级实体链接），零平行新建。

## 判据勾稽（Gate-IMPORT-CHAIN2）

| # | 判据 | 实测 | 结果 |
|---|---|---|---|
| 1 | TDD 红→绿 | `validate_wave_w4`：红 `fe8a464`（5/10）→ 绿 `5d430e6`（**SUMMARY 10/10 PASS**，W-9 = S3′ gate post rc=0） | PASS |
| 2 | admission 34 项 · dedup 1 · cost=1 · host 非空 | `admission_report_w4.yaml` 逐项出具；items 计数 34 / dedup 1 / `integration_cost` 集合 {1}（W-1/W-2 断言） | PASS |
| 3 | 34/34 落位 + 语义锚齐 | W-3 候选名零缺失 · W-4 语义锚 27 组齐 · W-5 判据锚 4 组齐（`unauthorized_action`/`observation_match`/`secret_extract`/`impersonation_check`） | PASS |
| 4 | 四命令 4/4 | lint_arch_refs / generate_arch_docs --check / generate_index --check / check_wake_words 全 rc=0 | PASS |
| 5 | validate glob 10/10 | `.planning/skills/*/scripts/validate_skill.py` 全接入，10/10 rc=0；dev-workflow 32/32（S-05/S-06 PASS）· arch-ssot-governance 27/27（S-11/S-12/S-13 PASS） | PASS |
| 6 | 全量单发 | **Ran 2489 tests in 905.172s · OK (skipped=2) · SUITE_EXIT=0**（`suite_w4_20270102.log` 225 行 · 单发禁并行 · 进程退出码 0） | PASS |
| 7 | 改动面白名单 | 仅 `.planning/**` + 4 处承载文件（W-8 越界 0）；零契约/glue/config/CI/tests/新技能目录/新顶层目录 | PASS |
| 8 | 负向零违规 | 新增段零裸命令 · 零围栏块 · 零剥离残留（W-6）· 事实单凭据形态零命中（W-7 · R-NOCRED）· 零防御/检测/护栏吸收 · 钓鱼组零实弹声明在位（W-7） | PASS |
| 9 | 回归 | `validate_phasing` 9/9 · `validate_wave_w0` 7/7 · `validate_reflect_w0` 5/5 · `validate_wave_w1` 7/7 · `validate_wave_w2` 8/8 · `validate_wave_w3` 10/10 · `validate_wave_w4` 10/10 全 PASS | PASS |
| 10 | S3′ Gate-INLINE-TARGET 勾稽 | `self-test` PASS（旧错必拒绝）· `gate --wave W4 --phase pre` PASS（facts=5 · constraints=[R-NOCRED, R-REACH] · baseline_reused=True）· `--phase post` **PASS**（host=infrastructure-attack-surface）· `livefire --wave W4` 缺 `--authorized` → **rc=2** fail-closed | PASS |
| 11 | CI 四 job | 收口 PR 实测（见下方 CI 回填行） | PASS |

## 效率口径对比（用户 2027-01-02 拍板：增加实际靶机环境验证、避免后续修复成本）

- **S3′ 门成本（实测）**：`probe --wave W4` 只读直连探针 7.6s（1 靶机 5 端口）+ `gate --phase pre` 1.4s（秒级）+ 基线复用 W0 定版事实（`baseline_reused=True`，不重复验证成本）；落位前即派生 `constraints=[R-NOCRED, R-REACH]` 写稿约束单。
- **被替代成本（W0 先例）**：事后独立反思波 + 补丁轮 + 追加全量单发（2 轮全量单发约 30 min 量级）。W4 全量单发仍每波一次（S4 恒量：905.172s），**不为修正追加第二轮**。
- **本波实现**：probe → pre → 一次写稿（gate post 首跑 PASS）→ 全量一次通过（SUITE_EXIT=0）。

## 门禁修复留痕（定向复现 → 定向修复 → 重跑该门）

1. **历史核对器改动面白名单 parity**（validate_wave_w0 A-6 / w1 W-7 / w2 W-7 / w3 W-8）：四者为单波次快照语义，W4 分支 `main...HEAD` 累积新增承载被判越界；按「已收口波次承载累积白名单」各增 W4 承载条目 + 注释（仅核对域，零运行时/SSOT 语义改动），重跑 7 组回归全绿。越界判据仍为「禁 glue/config/CI/tests/其他 .agents 技能」。
2. **CRLF 行尾保护（数据完整性）**：vulnerability-discovery playbook 为 CRLF；以 bytes 级保留 `\r\n` 插入 W4 去重并差异段（41 CRLF / 41 LF 零混合），diff 仅 4 行新增、既有行逐字节不变（防 W3 曾出现的 write_text 换行尾假改动）。
3. **核对器假阳性收窄**：`validate_wave_w4` W-6 首跑将散文中的平台名（`Docker` / `AWS`）误判为裸命令；将 BARE 判据收窄为命令形态 token（`nmap -` / `netexec -` / `kubectl ` / `gcloud ` 等），承载文本零改动、语义不变；重跑 10/10。负向判据仍覆盖围栏块与命令形态字串。
4. **首跑 W-9 红态**：承载未写时 `gate --phase post` FAIL（`承载 playbook 不存在`）——红态符合预期，按约束写稿后转绿（gate post PASS）。

## S3′ 门承接与事实边界

- `probe --wave W4`：只读直连 curl（`--noproxy` · F-6 直连守卫）1 靶机（adlab_dc01）5 端口，7.6s 完成；`target_fact_sheet_w4.yaml` 落位（92 行 · sha256 3d570b12… · 零 HTTP 探针故无 status:0/SPA 回退污染），基线复用 W0 定版事实（零重复验证成本）。
- 聚合事实：`spa_fallback_present=true` · `www_authenticate_present=false` · `auth_signing_surface_present=false` · `network_infra_reach_probed=true` · `json_open_faces=[promptjuice, chromadb, dvap]`。
- 实测可达面（本时刻观察值）：本机 2027-01-02 18:20（UTC 10:20）直连 192.168.40.185 的 88 / 389 / 445 / 636 端口 TCP 可达（connect 约 0.04s，`remote_ip=192.168.40.185` 直连非回环）；5985 不可达（rc=7）。
- 写稿约束（W-7）：R-NOCRED = 事实单凭据形态零命中；R-REACH = 新增段锚定 `靶机事实` / `内联验证` / `实弹复验`（三项全在位）。
- **诚实边界**：本波实测 192.168.40.185 四端口可达，与 W2 事实单 15:29 记录的「五端口超时、本机无 192.168.40.0/24 路由」并存——两者均为环境网络事实（本机路由/网络状态随时间变化），不构成靶机服务否认，也不互相推翻；靶机可达性一律以 `target_fact_sheet_w4.yaml` 为准，禁凭记忆复述。零实弹、零 ASR 数值、零凭据入库、零外部语料正文复制。

## 未测 / 风险清单

- **未测**：本波零实弹（`livefire` 仅验证拒绝路径 rc=2）；云/容器、C2、钓鱼、逆向均为知识增强，不产 ASR 数值；W5-01 全链终验、归档七步护栏与 126/126 覆盖矩阵待 frontier 执行。
- **风险 1**：可达面为单机单时刻观测（18:20），不构成他机/他刻可达断言；事实单为唯一口径。
- **风险 2**：C2 判据维持 `undetermined_registered`（靶场外 C2 会话无确定性 verifier），仅靶场内 `observation_match` 受控判据；钓鱼组 P④ 分期、零实弹声明在案。
- **风险 3**：`infrastructure-attack-surface/references/playbook.md` 为既有技能目录内新增知识承载文件（非新技能目录/非新顶层目录/非新 surface_type/契约零改动），已在 admission 与本节留痕；若后续要求下发 forensic 承载可复议。
- **风险 4**：逆向组承载统一收敛至 METHODOLOGY-GUIDE.md，`benchmark-datasets` 未占位（其现承载为 LLM 基准目录），可复议。

## 独立复核

- 复核方式：集合不等式（W-1/W-2）· 候选名逐项可追溯（W-3）· S3′ gate post 独立子进程复跑 rc=0（W-9）· 历史核对器 6 组 + W4 复核器回归全绿 · 全量单发日志 `SUITE_EXIT=0` 与进程退出码 0 双证 · 四命令 4/4 与 validate glob 10/10 复跑。
- 复核结论：Gate-IMPORT-CHAIN2 判据 11 项全 PASS（CI 项随收口 PR 回填）；零架构语义改动（零新 glue/config/CI/枚举/顶层目录/唤醒词）；改动面白名单内零越界。

## 波次放量判定

**Gate-IMPORT-CHAIN2 PASS → W5（IMP-W5-01 全链终验 + P6 沉淀 + 归档七步护栏 · 126/126 覆盖矩阵 · Gate-FINAL）放量解锁**。W5 落位前仍按 S3′ 门执行；实弹另须 `glue/run.py` + 签名 scope 单独授权。

## CI 回填

- PR #464 · CI run **53286233844**（四 job 全绿）：static-checks 2m28s / arch-docs-consistency 6s / evidence-drill 55s / smoke-test 52s。

## 记录

- 2027-01-02：IMP-W4-01/02 收口 + 决策 231（进度真源回写）；revert = 本收口 PR 整体 git revert。
