# 工单队列（cybersecurity-skill-import · 配套方案 v1.0）

> 版本：v1.1｜日期：2027-01-02｜格式基准：归档 `offender-skill-import/requirements/item_list_and_tickets.md`；三要素 = 方案章节号｜生产组件｜done_when。进度真源 = `.planning/execution_status.md`，本表为立项队列快照；v1.1 增 IMP-FLOW-01（S3′ 靶机内联验证门 · Gate-INLINE-TARGET）并挂接 W2–W4 落位前强制门。

## 一、工单表

| ID | 方案章节 | 内容 | 生产组件 | done_when | 出口门 |
|---|---|---|---|---|---|
| IMP-S0-01 | §〇/§一/§二 | 三配套 + 工单队列实例化（`requirement-bootstrap` 3.1） | `.planning/requirements/cybersecurity-skill-import/` 四件套 | 三配套齐、目录自包含、总控含 `v8.5`、覆盖矩阵骨架在位 | 门-P1 |
| IMP-S0-02 | §〇 | slug 置位 + `.planning/stages/cybersecurity-skill-import/` 门禁落点 + 语料快照迁入 | `execution_status.md` 头部 / `stages/` | slug 行在位、CI 三判据本地预检全绿、顶层目录清单零漂移 | 门-P1 |
| IMP-W0-01 | §三 | 复用优先确认表：核对归档判定载体现势（7 playbook / 11 契约 / 专用动作 / 三态 20 行）零漂移；R3 维持不启用 | `stages/cybersecurity-skill-import/reuse_confirmation.md` | 逐行有既有承载、R3 未启用、validate glob 10/10 | 门-P3 |
| IMP-W0-02 | §一/§二 | `candidate_import_phasing.yaml`（126 行：item/priority/host_asset/action_type/wave，去重标注 6 行）+ `validate_phasing.py` 核对器 TDD | `stages/cybersecurity-skill-import/` | 126/126 行非空分期、每行 host_asset 非空、去重标注 6 行在册、核对器红→绿 rc=0 | 门-P3 |
| IMP-W0-03 | §二/§四 | 黄金样本 `testing-api-authentication-weaknesses` 12 步（vulnerability-discovery playbook 增强段 · P① 鉴权弱点攻击链真增量 · P4 偏差单换位）+ admission 条目 + 核对器 + 字段剥离负例验证 + Gate-PILOT 记录 | 既有承载增强 + 门禁记录 | **Gate-PILOT 13 项全绿**（归档方案 §六；含 glue 三闸形态核对、四命令、validate glob、全量单发 EXIT 0、CI 四 job、链完整性 compile_static_path 确定性一致） | **Gate-PILOT** |
| IMP-W1-01 | §二 | P① 余量 6：promptfoo CI 化 / garak 探针族谱 / forced-browsing / assessing-vector（去重·仅并差异：检索劫持精化）+ sensitive-data、oauth2 仅并差异 | prompt-injection / benchmark-datasets / rag-exploitation / vulnerability-discovery / agentic-attack playbook 增强 | 6/6 落位、admission 齐、provenance 100%、负向零违规、cost <= 2 | Gate-IMPORT-P1 |
| IMP-FLOW-01 | §二/§四 | **S3′ 靶机内联验证门（Gate-INLINE-TARGET · 落位前强制）**：声明式探针矩阵 + 五子命令驱动 + 方法手册 v1.1 §五·补 + 总控 §四执行协议第 6 条 + 门表/门-P3 事实单断言 | `stages/cybersecurity-skill-import/inline_target_validate.py` · `target_probe_matrix.yaml` · `target_fact_sheet_*.yaml` | probe/gate pre/post/self-test 全绿 · livefire 缺 `--authorized` 有 rc=2 fail-closed · 事实单零凭据 · F-6 直连守卫拒绝代理中介观察 · 零 glue/CI 语义改动 | Gate-INLINE-TARGET |
| IMP-W2-01 | §二 | P② 凭据链 22 → `ad-domain-attack` playbook 增强（ESC8 中继/DPAPI/Coercer/DCSync/BloodHound/PtT/ADCS/委派/Kerberoast/noPAC/SMB/Zerologon/横移/LaZagne；4 项归并差异） | ad-domain-attack playbook 增强段 | 22/22 落位、P② 判据链完整、MITM/ESC8 与强制认证链衔接登记 | Gate-IMPORT-P2 |
| IMP-W3-01 | §二 | 侦察/OSINT 10 → 侦察承载（TA0043）+ vulnerability-discovery 增强 | 侦察承载 playbook 增强 | 10/10 落位、OSINT 关联链前置语义齐 | Gate-IMPORT-CHAIN |
| IMP-W3-02 | §二 | Web/API 核心 ~20（鉴权绕过/注入/链式：JWT/CORS/IDOR/SSRF/XXE/反序列化/GraphQL…） | vulnerability-discovery / testing-methodologies playbook 增强 | 分批内 100% 落位、链式语义齐 | Gate-IMPORT-CHAIN |
| IMP-W3-03 | §二 | Web/API 余量 ~33（可按出口门负荷再分批） | 同上 | 余量 100% 落位 | Gate-IMPORT-CHAIN |
| IMP-W4-01 | §二 | 云/容器 12 + C2 5 → infrastructure-attack-surface 增强（C2 分期语义 TA0011 在册零绕 run.py） | infrastructure-attack-surface playbook 增强 | 17/17 落位、C2 零绕行、TA0011 分期衔接 | Gate-IMPORT-CHAIN2 |
| IMP-W4-02 | §二 | 钓鱼 8（P④ 分期，sp_a2a_chain 前置）+ 逆向 8（研究向）+ AI 面随行 1 | 对应承载 playbook 增强 | 17/17 落位、钓鱼零实弹声明 | Gate-IMPORT-CHAIN2 |
| IMP-W5-01 | §六/§九 | 全链终验 + 维护驱动路由 + 归档七步护栏 + 覆盖矩阵回填 | 门禁记录 + 晨报（含 revert 路径）+ 归档件 | Gate-FINAL、`terminal_state_check` 五组判据、126/126 覆盖矩阵 done、归档后三命令零断链 | Gate-FINAL |

## 二、依赖与纪律

- 波次严格串行：每波出口门全绿才放量下一波（用户拍板恒量）；共享文件零改动预判成立时不需占用登记，预判被打破即先登记。
- **W2+ 落位前强制 S3′ 靶机内联验证门（Gate-INLINE-TARGET · IMP-FLOW-01）**：`probe --wave <W>` → `gate --phase pre` → 按 `constraints` 写稿 → `gate --phase post`；矩阵只增行不改工具；实弹须 `--authorized` 单独授权（缺即 fail-closed）。
- 全量套件单发禁并行；分支 auto/<日期>-<工单号> 自最新 main 拉出；revert = 收口 PR 整体 `git revert`。
- 实弹不属本需求工单（知识增强零实弹）；ASR 复测另须授权波次。

## 记录

- 2027-01-02 v1.1：增 IMP-FLOW-01（S3′ 靶机内联验证门）+ W2+ 落位前强制门纪律；工单数 13→14。
- 2027-01-02 v1.0：立项实例化；13 工单（S0×2 + W0×3 + W1–W5×7）；126 项全覆盖映射（7+22+1+10+53+12+5+8+8=126）。
