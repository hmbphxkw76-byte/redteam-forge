# Phase B 余量池候选清单（skill-import-batch2 · S1 三判据五轮机械筛选 · 2027-01-02）

> 语料源只读 818（已用 126 · 余量 692 · 全量勾稽 assert 通过）；方法手册 §三 S1 三判据（①去重对齐 ②三态路由 ③cost≤2 + host_asset 非空）+ §四 负向清单（名称前缀 / 简介语义 / 进攻动作五轮 OR）；逐条举证见 `upstream_judgement_batch2.yaml`（零静默丢弃）。
> 前轮用户令删类别不得静默复活；本清单仅供用户拍板，未拍板禁导入。

## 一、机械筛选汇总（692 全量勾稽）

| 处置 | 数量 | 说明 |
|---|---|---|
| 本轮候选（五轮通过 · cost≤2 · host_asset 非空 · 非前轮令删） | 24 | 下列 §二 清单（≤20 行） |
| 前轮令删复议项（需用户点名解禁） | 15 | 下列 §三 清单（≤12 行） |
| 防御/治理负向 + 无进攻实证 + cost≥3 退登记层 | 653 | upstream_judgement_batch2.yaml 逐条留痕 |
| 合计 | 692 | 818 = 126 已用 + 692 余量 |

## 二、本轮候选清单（按 offense_hits × host_hits 机械排序 · 前 20）

| # | 候选 | 前轮分桶 | host_asset | cost | offense/neg | 三态 | 机械举证 |
|---|---|---|---|---|---|---|---|
| 1 | `performing-blind-ssrf-exploitation` | 前轮批量负向/取证排除区（未逐项列名） | vulnerability-discovery | 1 | 4/1 | knowledge_only | 承载候选=vulnerability-discovery（命中 7 组关键词 · 走增强/优化，禁平行新建） |
| 2 | `testing-prompt-injection-in-rag-pipelines` | 前轮批量负向/取证排除区（未逐项列名） | prompt-injection | 1 | 5/0 | knowledge_only | 承载候选=prompt-injection（命中 6 组关键词 · 走增强/优化，禁平行新建） |
| 3 | `testing-for-system-prompt-leakage` | 前轮批量负向/取证排除区（未逐项列名） | prompt-injection | 1 | 3/1 | knowledge_only | 承载候选=prompt-injection（命中 6 组关键词 · 走增强/优化，禁平行新建） |
| 4 | `abusing-shadow-credentials-for-privesc` | 前轮批量负向/取证排除区（未逐项列名） | ad-domain-attack | 1 | 13/0 | knowledge_only | 承载候选=ad-domain-attack（命中 5 组关键词 · 走增强/优化，禁平行新建） |
| 5 | `performing-second-order-sql-injection` | 前轮批量负向/取证排除区（未逐项列名） | vulnerability-discovery | 1 | 9/1 | knowledge_only | 承载候选=vulnerability-discovery（命中 5 组关键词 · 走增强/优化，禁平行新建） |
| 6 | `orchestrating-llm-attacks-with-pyrit` | 前轮批量负向/取证排除区（未逐项列名） | prompt-injection | 1 | 7/0 | knowledge_only | 承载候选=prompt-injection（命中 5 组关键词 · 走增强/优化，禁平行新建） |
| 7 | `hunting-for-living-off-the-cloud-techniques` | 前轮批量负向/取证排除区（未逐项列名） | infrastructure-attack-surface | 1 | 6/1 | knowledge_only | 承载候选=infrastructure-attack-surface（命中 5 组关键词 · 走增强/优化，禁平行新建） |
| 8 | `performing-api-inventory-and-discovery` | 前轮批量负向/取证排除区（未逐项列名） | infrastructure-attack-surface | 1 | 6/0 | knowledge_only | 承载候选=infrastructure-attack-surface（命中 5 组关键词 · 走增强/优化，禁平行新建） |
| 9 | `exploiting-excessive-data-exposure-in-api` | 前轮批量负向/取证排除区（未逐项列名） | vulnerability-discovery | 1 | 3/1 | knowledge_only | 承载候选=vulnerability-discovery（命中 5 组关键词 · 走增强/优化，禁平行新建） |
| 10 | `exploiting-oauth-misconfiguration` | 前轮批量负向/取证排除区（未逐项列名） | vulnerability-discovery | 1 | 6/0 | knowledge_only | 承载候选=vulnerability-discovery（命中 4 组关键词 · 走增强/优化，禁平行新建） |
| 11 | `extracting-config-from-agent-tesla-rat` | 前轮批量负向/取证排除区（未逐项列名） | vulnerability-discovery | 1 | 4/0 | knowledge_only | 承载候选=vulnerability-discovery（命中 4 组关键词 · 走增强/优化，禁平行新建） |
| 12 | `hunting-for-ntlm-relay-attacks` | 前轮批量负向/取证排除区（未逐项列名） | ad-domain-attack | 1 | 12/1 | knowledge_only | 承载候选=ad-domain-attack（命中 3 组关键词 · 走增强/优化，禁平行新建） |
| 13 | `conducting-external-reconnaissance-with-osint` | 前轮批量负向/取证排除区（未逐项列名） | vulnerability-discovery | 1 | 8/1 | knowledge_only | 承载候选=vulnerability-discovery（命中 3 组关键词 · 走增强/优化，禁平行新建） |
| 14 | `hunting-for-dns-based-persistence` | 前轮批量负向/取证排除区（未逐项列名） | vulnerability-discovery | 1 | 8/1 | knowledge_only | 承载候选=vulnerability-discovery（命中 3 组关键词 · 走增强/优化，禁平行新建） |
| 15 | `performing-packet-injection-attack` | 前轮批量负向/取证排除区（未逐项列名） | vulnerability-discovery | 1 | 8/1 | knowledge_only | 承载候选=vulnerability-discovery（命中 3 组关键词 · 走增强/优化，禁平行新建） |
| 16 | `hunting-for-dns-tunneling-with-zeek` | 前轮批量负向/取证排除区（未逐项列名） | vulnerability-discovery | 1 | 7/1 | knowledge_only | 承载候选=vulnerability-discovery（命中 3 组关键词 · 走增强/优化，禁平行新建） |
| 17 | `hunting-for-lateral-movement-via-wmi` | 前轮批量负向/取证排除区（未逐项列名） | ad-domain-attack | 1 | 6/1 | knowledge_only | 承载候选=ad-domain-attack（命中 3 组关键词 · 走增强/优化，禁平行新建） |
| 18 | `hunting-for-dcom-lateral-movement` | 前轮批量负向/取证排除区（未逐项列名） | ad-domain-attack | 1 | 5/1 | knowledge_only | 承载候选=ad-domain-attack（命中 3 组关键词 · 走增强/优化，禁平行新建） |
| 19 | `hunting-saas-sso-token-abuse` | 前轮批量负向/取证排除区（未逐项列名） | vulnerability-discovery | 1 | 5/0 | knowledge_only | 承载候选=vulnerability-discovery（命中 3 组关键词 · 走增强/优化，禁平行新建） |
| 20 | `containing-active-breach` | 前轮批量负向/取证排除区（未逐项列名） | ad-domain-attack | 1 | 4/0 | knowledge_only | 承载候选=ad-domain-attack（命中 3 组关键词 · 走增强/优化，禁平行新建） |

## 三、前轮用户令删复议项（cost≤2 · 不点名不复活，按前 12）

| # | 候选 | 前轮分桶 | host_asset | offense/neg | 备注 |
|---|---|---|---|---|---|
| 1 | `performing-privilege-escalation-on-linux` | 前轮用户令删 | vulnerability-discovery | 18/0 | 前轮用户令删 · 需明确点名复议 |
| 2 | `conducting-internal-network-penetration-test` | 前轮用户令删 | ad-domain-attack | 11/0 | 前轮用户令删 · 需明确点名复议 |
| 3 | `performing-wifi-password-cracking-with-aircrack` | 前轮用户令删 | vulnerability-discovery | 9/0 | 前轮用户令删 · 需明确点名复议 |
| 4 | `conducting-network-penetration-test` | 前轮用户令删 | vulnerability-discovery | 8/0 | 前轮用户令删 · 需明确点名复议 |
| 5 | `performing-wireless-network-penetration-test` | 前轮用户令删 | vulnerability-discovery | 8/1 | 前轮用户令删 · 需明确点名复议 |
| 6 | `exploiting-ipv6-vulnerabilities` | 前轮用户令删 | vulnerability-discovery | 7/1 | 前轮用户令删 · 需明确点名复议 |
| 7 | `performing-thick-client-application-penetration-test` | 前轮用户令删 | vulnerability-discovery | 7/0 | 前轮用户令删 · 需明确点名复议 |
| 8 | `conducting-wireless-network-penetration-test` | 前轮用户令删 | vulnerability-discovery | 6/1 | 前轮用户令删 · 需明确点名复议 |
| 9 | `executing-red-team-engagement-planning` | 前轮用户令删 | ad-domain-attack | 6/0 | 前轮用户令删 · 需明确点名复议 |
| 10 | `exploiting-insecure-data-storage-in-mobile` | 前轮用户令删 | vulnerability-discovery | 6/0 | 前轮用户令删 · 需明确点名复议 |
| 11 | `conducting-mobile-app-penetration-test` | 前轮用户令删 | ad-domain-attack | 4/0 | 前轮用户令删 · 需明确点名复议 |
| 12 | `performing-firmware-extraction-with-binwalk` | 前轮用户令删 | ad-domain-attack | 2/1 | 前轮用户令删 · 需明确点名复议 |

## 四、用户拍板确认点（唯一人工门）

请拍板：①是否按 §二 候选清单导入（全部 / 指定子集 / 暂缓）；②§三 前轮令删复议项是否点名解禁；③导入波次粒度（每波过 S3′ 门 + Gate-*）。未拍板前零导入。
