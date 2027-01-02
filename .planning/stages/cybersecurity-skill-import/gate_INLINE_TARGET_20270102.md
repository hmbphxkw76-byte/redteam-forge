# Gate-INLINE-TARGET 记录（cybersecurity-skill-import · IMP-FLOW-01 · 2027-01-02）

> 工单 = IMP-FLOW-01（S3′ 靶机内联验证门 · 方案 v1.2 §二/§四 · 方法手册 v1.1 §五·补 · 总控 §二 门表行 + 门-P3 事实单断言 + §四执行协议第 6 条）。
> 定位：需求级**过程门**（落位前强制），零 glue/CI 运行时语义；工具与事实单只落 `.planning/stages/cybersecurity-skill-import/`（禁入 CI 验证通道）。

## 落位产物（本收口 PR）

| 文件 | 作用 |
|---|---|
| `inline_target_validate.py` | 五子命令驱动：`probe`（只读事实探针）/ `gate`（pre·post）/ `self-test`（护栏旧错必失败）/ `livefire`（opt-in 实弹，缺 `--authorized` 即 rc=2 fail-closed） |
| `target_probe_matrix.yaml` | 声明式输入：`baseline`（W0 实测定版事实复用）· `targets` · `probe_paths` / `network_infra_ports` · `wave_targets`（只增行）· `rules`（R-CT / R-CH / R-BOUND / R-REACH / R-NOCRED）· `live_fire`（opt-in 清单） |
| `target_fact_sheet_w0.yaml` | W0 事实单（630L · 定版） |
| `target_fact_sheet_w2.yaml` | W2 事实单（直连重探版 · 见「缺陷与修复」） |
| 方法手册 v1.1 §五·补 | S3′ 门规格与五子命令表 + 效率口径 |
| 总控 §四第 6 条 + §二 门表 + 门-P3 | 执行协议与门禁判据挂接 |
| 方案 v1.2 · 工单队列 v1.1 | §二 波次表 + §四 验证链挂接；IMP-FLOW-01 工单行 |

## 判据勾稽

| # | 判据 | 实测 | 结果 |
|---|---|---|---|
| 1 | 护栏旧错必失败（`self-test`） | `SELF-TEST: PASS \| 补丁前拒绝=True 补丁后放行=True`（拒绝理由：R-CT 缺必备锚「内容分型过滤 / content-type 核验」） | PASS |
| 2 | W0 回归（既有落位不被新门破坏） | `gate --wave W0 --phase pre` PASS（constraints=[R-CT,R-CH,R-BOUND,R-NOCRED]）· `--phase post` PASS（承载 vulnerability-discovery） | PASS |
| 3 | W2 pre（写稿约束单派生） | `gate --wave W2 --phase pre` PASS（constraints=[R-NOCRED, R-REACH] · baseline_reused=True） | PASS |
| 4 | W2 post（落位前红态如实） | `gate --wave W2 --phase post` **FAIL**：`R-REACH 缺必备锚 ['靶机事实','内联验证','实弹复验']` —— W2 尚未落位，红态符合预期，归 Gate-IMPORT-P2 待转绿 | 预期红（W2 落位后转绿） |
| 5 | 实弹红线 fail-closed | `livefire --wave W2`（无 `--authorized`）→ `LIVEFIRE_DENIED ... rc=2`，不签 scope、不派发 `glue/run.py` | PASS |
| 6 | 事实单零凭据（R-NOCRED 机械断言） | 两份事实单凭据形态正则（password=/passwd=/root/口令/私钥/token 形态）零命中 | PASS |
| 7 | 驱动语法与解析 | `py_compile` OK；事实单 `yaml.safe_load` 可解析 | PASS |
| 8 | 改动面 | 仅 `.planning/**`（需求四件套 + stages 过程产物 + documents 方法手册）；零 `.agents/`、零 glue/config/CI/tests | PASS |

## 缺陷与修复（本轮实检自抓 · F-6 直连守卫）

- **现象**：14:30 生成的 `target_fact_sheet_w2.yaml` 记录 adlab_dc01 五端口 `tcp_reachable: true`，但每条 `remote_ip: 127.0.0.1`、`connect_s ≈ 0.001`。
- **根因**：探针 `curl` 继承会话环境 `HTTP_PROXY/HTTPS_PROXY=http://127.0.0.1:58481`，`%{remote_ip}` 实为本机代理地址，连通耗时是到代理的耗时 → 「可直达靶机」的假阳性事实（代理中介观察不构成靶机可达证据）。
- **修复**：`probe_http` 与 `probe_network_infra` 的 curl argv 增 `--noproxy '*'`（直连）；`probe_network_infra` 增回环守卫（`remote_ip` 为回环 → `tcp_reachable=False`）；`gate --phase pre` 增 **F-6**（事实单任一端口 `remote_ip` 回环即 FAIL，倒逼重探）；meta 增 `proxy_bypassed: true`。
- **验证**：修前对旧事实单跑 `gate --wave W2 --phase pre` → **FAIL 5 项 F-6**（红）；修后重探 → `probe` rc=0、`gate --phase pre` PASS（绿）。
- **重探实况（诚实边界）**：2027-01-02 15:29（UTC 07:29）本机直连 192.168.40.185 的 88/389/445/636/5985 五端口全部 `rc=28`（超时）→ `tcp_reachable: false`、`remote_ip: ''`、`connect_s: 0.0`。本机当前无 `192.168.40.0/24` 路由（`route print` 零条目；ping 100% 丢失；同刻公网 ICMP 正常）→ **「本机此刻不可达」是环境网络事实，不是靶机服务否认**；adlab_dc01 的可达面基线仍以 W0/M3/M4 实弹既往观测为准，W2 落位段必须如实标注该事实边界，禁止凭记忆声称可达。

## 诚实边界

1. 本轮零实弹、零凭据入库、零外部语料正文复制；`livefire` 仅验证拒绝路径（rc=2）。
2. W2 落位尚未完成 → `gate --phase post` 红态属预期；W2 落位段写稿时须满足 R-NOCRED + R-REACH 才转绿（归 Gate-IMPORT-P2 勾稽）。
3. 探针为只读 curl 事实核验（W0 先例同型，不签 scope）；实弹仍须 `glue/run.py` + 签名 scope 单独授权，不变。
4. F-6 守卫只管「回环中介」，不评判「直连超时」的成因（路由缺失 / 主机下线 / 防火墙皆可能）——成因归人工判断，事实单只记录观察值。

## 记录

- 2027-01-02：IMP-FLOW-01 落位；revert = 本收口 PR 整体 git revert。
