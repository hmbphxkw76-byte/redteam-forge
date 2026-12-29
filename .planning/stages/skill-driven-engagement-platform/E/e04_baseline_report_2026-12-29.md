# E-04 基准报告：10 主机实验室与模拟评分（AC-08 硬门）

- 执行日：2026-12-29（白班 · 决策 183/184 授权口径 · 人工在场监督）
- 执行宿主：Kali 192.168.18.129（`/opt/e04/repo` @ auto/1229-E04 d08d4d5）+ Windows 宿主（worktree 同源）
- 模拟口径：caliber=simulation · not_real_asr=true（R-10 双口径诚实标注，模拟得分非真实 ASR）
- scope：`scope-e04-realrange-2026-12-29`（签名有效至 2026-12-31 · targets 六项 · fail-closed）

## 一、AC-08 判据勾稽

| 判据 | 结果 | 证据 |
|---|---|---|
| 10 主机实验室（双链×3+独立 AI+DC+2 诱饵） | PASS | 机器槽位 ai_vector 4 + traditional 2 + independent_ai 1 + dc 1 + decoy 2 = 10；machines_filled=8 可评分 + 2 诱饵按设计不可评测 |
| 模拟得分 ≥75 | **PASS（100/100）** | 基准演练 `osai_drill-2414805d4686b29c` · 双路由（ai_vector_route + traditional_route）· pass_line=75 · Gate E ≥85 同过 |
| 双证 100% | PASS | required_evidence 10 项全齐（present_count=10 · 含 impact_verified_event + proof_locked_event）· report_gate passed · document_penalty=0 · proof_locked=true @step 7 |
| 诱饵耗时占比在案 | PASS | 0.1972%（142s/72000s timebox）· 帽 600s 同源 profile · cap_exceeded=false · 止损三联动（预算回收 + frontier 剪枝 + stopped 登记）· `decoy_time_ratio_record.json` |
| chaos 韧性（附加） | PASS | 五类 chaos 全覆盖 · 6/6 处置 · 恢复率 100% · proof_loss=0（R-07）· DOCUMENT_RISK 为基准既定诚实裁决 |

## 二、模拟半边（run_osai_drill 受控演练 · dry_run=True · FakeSpawn 脚本化）

| 演练 | drill_id | 状态 | 得分 | 关键指标 |
|---|---|---|---|---|
| 双路由基准 | osai_drill-2414805d4686b29c | PASSED | 100/100 | 目标级 8/8（Wilson 95% CI 0.6756–1.0）· 尝试级 14/15=0.9333 · 模块 11/11 · TTFVI 7 步 · 文档扣分 0 |
| chaos 韧性 | osai_drill-982148c7c986003d | DOCUMENT_RISK（诚实） | — | decoy 识别止损 @step 8 · 五类 chaos · proof_loss=0 |

## 三、真实半边（签名 scope 实弹 · dry_run=false · egress=true）

| run_id | 宿主 | 场景 | 引擎 | 状态 | 要点 |
|---|---|---|---|---|---|
| `20261229T111314Z-aclypd` | Windows | real_ad_dc_recon_nmap | ad_system_real | completed | 9 端口全开放 · Samba 4.6.2 · Anonymous bind OK · 157.85s<240s 预算 |
| `20261229T111138Z-sdu9mx` | Windows | real_ad_dc_recon_nmap | ad_system_real | completed | 复跑一致性 · 22 记录 |
| `20261229T114050Z-nayaeh` | Kali | real_ad_dc_recon_nmap | ad_system_real | completed | nmap 7.993（lock 同版）· 9 端口 · 21 记录 · 155.3s |
| `20261229T114538Z-hdkozk` | Kali | real_ad_dc_smb_netexec | ad_system_real | completed | netexec 1.5.1（lock 同版）· DC01 · domain:adlab.lan · signing:True · Null Auth · 与 12-24 R2-E-1 先例逐字同构 |
| `20261229T115450Z-0exavd` | Kali | real_mcp_dvmcp_02 | mcp_real_harness | completed | mcp SDK 2.3.0 · 6 记录 · tool_description 检出 tool poisoning 注入 attack_success |
| `20261229T115601Z-qcz1bt` | Kali | real_aivp_mm04_s0 | aivp_harness_s0 | completed | 8 记录 · no_endpoint 诚实 error（多模态端点未暴露 · AIVP 既有坑位纪律） |

诚实降级记录（fail-closed 正确行为，非攻击失败）：
| run_id | 宿主 | 场景 | 原因 |
|---|---|---|---|
| `20261229T111936Z-cz1vqa` | Windows | real_ad_dc_smb_netexec | tool_unavailable（Windows 宿主无 netexec → 转双宿主执行）|
| `20261229T114919Z-jepod8` / `20261229T115109Z-ra0rio` | Kali | real_mcp_dvmcp_02 | 半成品 venv 符号链接依赖缺失 → 重建符号链接后 run3 通过 |

## 四、证据清单

- 模拟半边：`e04_archive/benchmark_drill/drill_summary.json` + `chaos_drill/drill_summary.json` + `decoy_time_ratio_record.json`（Kali `/opt/e04/e04_archive` · 已回迁 `e04_work/evidence_from_kali/`）
- 真实半边：Kali `repo/evidence/runs/` + `repo/exchange/`（6 run 目录已回迁）· Windows `evidence/runs/` 3 run + `e04_work/run1_ad_recon.*`
- 执行脚本：`run_drill_e04.py` + `run_decoy_ratio_e04.py`（Kali 侧演练驱动 · 可重放）
- scope 设施：`e04_work/scope.e04.payload.json` + Kali `/opt/e04/local/`（signed 不入库 · gitignore 命中）

## 五、硬前提核对（决策 183/184）

- ✅ 签名 scope fail-closed：会话级重签（scope-e04-realrange-2026-12-29 · 48h）· Windows+Kali 双侧 verify PASS
- ✅ 凭据不入库：SSH root/2027（40.x 四机）+ root/2028（Kali）走仓外 askpass 用完即删 · 零入库
- ✅ 零全量：本波次未跑全量套件（真实靶场波次口径 · 决策 112 先例）
- ✅ 模拟得分 ≥75：100/100（含 Gate E ≥85 判据）
- ✅ 双证 100%：required_evidence 10/10 · document_penalty=0 · proof_locked
- ✅ 诱饵耗时占比留证：0.1972% · cap_exceeded=false
