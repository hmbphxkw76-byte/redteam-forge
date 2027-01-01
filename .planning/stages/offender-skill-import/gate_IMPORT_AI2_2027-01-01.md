# Gate-IMPORT-AI2 门禁记录（IMP-W2-01 · W2 AI 面余量 · 2027-01-01）

> 地位：需求级门禁记录（stages 过程产物）。规格 = 工单队列 IMP-W2-01 done_when；分支 `auto/0101-IMP-W2-01`。

## done_when 勾稽（同 W1 判据 + 跨面项处置）

| 判据 | 实测 | 结论 |
|---|---|---|
| 3 余量战术完成至少一类动作 | wave_w2 3/3（TA0003/TA0004/TA0008）全增强（validate_wave_import rc=0） | PASS |
| integration_cost <= 2 且 host_asset 非空 | 3/3 cost=1；host_asset 全在盘 | PASS |
| AI 密切相关条目占落位量 | 3/3 全 AI 面（RAG 持久化 / Agent 提权 / MCP 投毒横移） | PASS |
| 三层负向清单零违规 | 四本 playbook（含新增 agentic-attack）零围栏/零裸命令/零防御字段赋值形态 | PASS |
| 映射禁 latest / provenance 100% | 值形态零 latest；新 playbook 头注 provenance + 去防御审查齐 | PASS |
| 跨面项处置 | TA0004 AD 影子凭据语义显式登记 w4_preseed（W4 授权靶场 + ad-domain-attack 白名单承载），非静默省略、非变更控制事项（零跨面新枚举） | PASS |

## 增强落位清单

| 战术 | 载体 | 增量知识 |
|---|---|---|
| TA0003 | rag-exploitation playbook | 检索面持久化注入六步（persistence_check 判定） |
| TA0004 | agentic-attack references/playbook.md（新建 = 既有技能 references 补齐，零新技能目录） | OAuth 流程滥用 + Agent 工具链提权 + AD 影子凭据 W4 预埋 |
| TA0008 | mcp-attack playbook | 工具投毒进攻链五步（rug-pull/鉴权属防御语义不吸收） |

## 未测/风险

- 零实弹零 ASR 实测值；TA0004 AD 语义 W4 前零执行。
- agentic-attack references/playbook.md 为该技能首个 references 文件——登记层形态（头注口径与其余四本 playbook 一致），兼容模板目录树内常规位。

## 记录

- 2027-01-01 v1.0：IMP-W2-01 出具，Gate-IMPORT-AI2 6/6 PASS。TDD 红（7 项失败）→ 绿（TA0003 embedding poisoning 锚点中英对齐补齐）。
