# Gate-IMPORT-AI 门禁记录（IMP-W1-01 · W1 AI 面 6 高相关战术 · 2027-01-01）

> 地位：需求级门禁记录（stages 过程产物）。规格 = 工单队列 IMP-W1-01 done_when + 方案 §七/§五·补；分支 `auto/0101-IMP-W1-01`。

## done_when 逐条勾稽

| 判据 | 实测 | 结论 |
|---|---|---|
| 6 战术 100% 本地映射且各完成至少一类动作 | wave_w1 六条目齐（TA0043/TA0001/TA0002/TA0006/TA0007/TA0010），全部增强动作（validate_wave_import 6/6 · rc=0） | PASS |
| P① AI web 应用直取凭据类优先放行 | TA0006 条目 p1_first + 波次首位（system prompt leakage 直取凭据 + JWT 混淆凭据链语义） | PASS |
| integration_cost <= 2 且 host_asset 非空 | 6/6 条目 cost=1（六字段全低代价）；host_asset 全在盘 | PASS |
| 终态挂 secret_extract/canary_match 且 proof 含 command/transcript | TA0006/TA0010 双锚 secret_extract/canary_match + command/transcript 证明项（TA0001 command · TA0043/TA0007 transcript） | PASS |
| AI 密切相关条目占 W1/W2 全部落位量 | W1 落位 6/6 全 AI 面（编排/注入/凭据/发现/外带） | PASS |
| 三层负向清单零违规 | 三本 playbook 零围栏代码块/零裸命令/零防御字段赋值形态残留（核对器断言） | PASS |
| 映射禁 latest | framework-mapping.yaml 零代码行 latest 值（仅注释纪律字样） | PASS |
| provenance 100% | 三本 playbook 头注 provenance + 去防御审查口径在位 + admission_report 逐条登记 | PASS |

## 增强落位清单（全部既有承载物内深化，零新文件零契约改动）

| 战术 | 载体 | 增量知识 |
|---|---|---|
| TA0006（P① 首位） | prompt-injection playbook | 分隔符/completion 攻击 + 编码格式变换 + JWT 算法混淆凭据链 + 批量探针语料 |
| TA0010 | prompt-injection playbook | 过度数据暴露六步外带链 |
| TA0001 | vulnerability-discovery playbook | API 攻击面编目 + SSRF 六步链（含云元数据凭据 P② 语义） |
| TA0043 | vulnerability-discovery playbook | 被动资产测绘 + AI 驱动 OSINT 关联四相 |
| TA0007 | rag-exploitation playbook | API 编目五步 + 向量/嵌入弱点（反演/成员推断/多租户） |
| TA0002 | prompt-injection playbook | （W0-03 黄金样本多轮编排段，既有动作凭证） |

## 未测/风险

- 零实弹、零 ASR 实测值：知识增强的攻击增益须授权实弹波次 Wilson 复测（CI 重叠标不可判定）。
- TA0001 SSRF 链含 P② 云元数据凭据直取语义，为 W4 传统凭据链预埋知识位；本波仅知识文本零执行。

## 记录

- 2027-01-01 v1.0：IMP-W1-01 出具，Gate-IMPORT-AI 8/8 PASS。TDD 红 e464815 → 绿（核对器两处误报修正：防御字段边界声明形态 + mapping 注释 latest 字样；绿笔含四锚点中英对齐补齐）。
