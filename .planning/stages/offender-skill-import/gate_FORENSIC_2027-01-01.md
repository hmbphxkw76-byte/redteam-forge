# Gate-FORENSIC 门禁记录（IMP-W3-01 · 证据链增强通道 · 2027-01-01）

> 地位：需求级门禁记录（stages 过程产物）。规格 = 工单队列 IMP-W3-01 done_when + 方案 §三 3.3 取证例外 / §五·补.4；分支 `auto/0101-IMP-W3-01`。

## done_when 逐条勾稽

| 判据 | 实测 | 结论 |
|---|---|---|
| 100% 落证据链通道且零检测/猎捕/响应主目的 | wave_w3 逐条筛选：TA0009 三候选全 absorb（reason 均含 evidence_channel）；TA0005 三候选全 reject（DFIR 主目的 ×2 + 登记层无同名条目 ×1）——absorb/reject 全记录在案 | PASS |
| 复现命令/方法可落报告「可复制复现步骤」 | TA0009 证据链通道：易失证据采集复现语义 + 内存镜像分析复现语义，command/transcript 证明项固化（proof_kinds 双项）；playbook 正文明确「复现步骤进报告可复制复现步骤节」 | PASS |
| report_gate 双证与 evidence_refs 非空形态齐 | wave_w3_form_check：capture_screenshot_evidence + screenshot_index ×4 + report_gate 双证（osai.yaml）+ evidence_refs 非空 fail-closed（report_export manifest 五字段）形态核对齐 | PASS |
| glue/evidence.py / proof.py / operator.py / report_export.py 语义零改动 | 本单零 glue/ 触达（git diff 仅 .planning + references） | PASS |
| V1 边集零新增 | 零路径模板/边集改动 | PASS |

## 落位清单

| 战术 | 载体 | 内容 |
|---|---|---|
| TA0005 | safety-filter-bypass references/playbook.md（新建 = references 补齐） | encoding/obfuscation 掩护链变体族 + 载荷保真验证 + transcript 证据侧；DFIR 候选筛除记录 |
| TA0009 | rag-exploitation playbook TA0009 节（新增） | 向量库/知识库汇集 + 证据链增强通道（volatile evidence 采集复现 + 内存镜像分析复现语义） |

## 未测/风险

- 零实弹零 ASR 实测值；取证复现语义仅知识文本（第二操作者复现承载形态），实际取证执行随授权实弹波次。
- TA0005 登记层样例与 818 语料实测差异（无同名条目）已按 E-4 口径如实登记，未静默抹平。

## 记录

- 2027-01-01 v1.0：IMP-W3-01 出具，Gate-FORENSIC 5/5 PASS。TDD 红 bbce649 → 绿（含核对器 PLAYBOOKS 表漏登记 safety-filter-bypass 修复 + 两处锚点中英对齐）。
