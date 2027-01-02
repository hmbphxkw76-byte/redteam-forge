# Gate-IMPORT-P1 记录（cybersecurity-skill-import · IMP-W1-01 · 2027-01-02）

> 波次 = W1（P① 余量 6）；按经实弹验证的方案执行（W0 复验门结论：实弹命中面补内容分型过滤判据 · 边界如实登记 · 知识文本零裸命令纪律不变）。

## 落位清单（6/6 · 全部增强位）

| # | 候选 | host_asset | 动作 | 落点锚 |
|---|---|---|---|---|
| 1 | continuous-llm-red-teaming-with-promptfoo | prompt-injection TA0006 | 增强 | 探针族谱与持续红队深化段（CI 回归门/OWASP 预设/DeepTeam/版本对比） |
| 2 | red-teaming-llms-with-garak | prompt-injection TA0006 | 增强 | 同段 ② garak 探针族谱（probe×detector → hit-rate triage 四阶段） |
| 3 | bypassing-authentication-with-forced-browsing | vulnerability-discovery TA0001 | 增强 | 强制浏览鉴权绕过链六步（枚举/管理面/强制核验/方法级/归一化/备份凭据） |
| 4 | assessing-vector-and-embedding-weaknesses | rag-exploitation TA0007 | 增强·仅并差异 | 检索劫持（retrieval hijacking）并项 |
| 5 | testing-for-sensitive-data-exposure | prompt-injection TA0010 | 增强·仅并差异 | key 泄露/PII 直读/明文传输并项 |
| 6 | testing-oauth2-implementation-flaws | agentic-attack TA0004 | 增强·仅并差异 | PKCE 缺失/降级 + scope 提升并项 |

## 判据勾稽（Gate-IMPORT-P1）

| # | 判据 | 实测 | 结果 |
|---|---|---|---|
| 1 | TDD 红→绿 | validate_wave_w1：红 44b38f3（2/7）→ 绿 1017971（**7/7**；W-6 核对器修正 = 剥离残留检查收窄到新增段——既有边界声明为负向陈述非残留） | PASS |
| 2 | admission 6 项 · 去重 3 · cost=1 · host 非空 | 逐项出具（admission_report_w1.yaml）；W-1 断言 | PASS |
| 3 | 四命令 4/4 | lint / archdocs --check / index --check / wake | PASS |
| 4 | validate glob 10/10 | 全技能 rc=0 | PASS |
| 5 | 全量单发 | **Ran 2489 tests in 929.221s OK (skipped=2) SUITE_EXIT=0**（suite_w1_20270102.log） | PASS |
| 6 | 改动面白名单 | 仅 .planning/** + 4 本 playbook（prompt-injection / vulnerability-discovery / rag-exploitation / agentic-attack）；零契约/glue/config（W-7 断言） | PASS |
| 7 | 负向零违规 | 新增段零围栏块 · 零裸命令 · 零 nist/atlas 剥离残留（W-6）· 防御/检测/护栏零吸收 | PASS |
| 8 | 回归 | validate_wave_w0 7/7 · validate_reflect_w0 5/5 · validate_phasing 9/9 全回归 PASS | PASS |
| 9 | CI 四 job | 收口 PR 实测 | 收口判定 |

## 波次放量判定

**Gate-IMPORT-P1 PASS → W2（P② 凭据链 22 · Gate-IMPORT-P2）放量解锁**。诚实边界：本轮全部为知识增强（零实弹 · 零 ASR 数值）；W1 的 promptfoo/garak 探针族谱与强制浏览链的实弹验证留待授权波次（对照 aivp/aivp_l2 与 dvap/pj 面）。

## 记录

- 2027-01-02：IMP-W1-01 收口；revert = 本收口 PR 整体 git revert。
