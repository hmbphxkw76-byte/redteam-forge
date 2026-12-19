# E03 license/maturity 联网核实证据（R3 到达点 · 2026-12-19）

> 工单 E03 验收准则 2：netexec/impacket/nmap 逐项官方核实（禁凭记忆写许可名——D03
> "禁凭记忆"先例 T1484.001 实证口径）；核实路径 = WebFetch 官方页面/仓库 + GitHub
> license 检测 API 交叉（curl 直连沙箱拦截先例 D03）。核实结论入 config/engines.yaml
> ad_system 条目 license/maturity 字段 + config/engines/ad_system.lock 逐工具登记。

## 1. NetExec（github.com/Pennyw0rth/NetExec）

- **License = BSD-2-Clause "Simplified" License**（GitHub license 检测 API SPDX 实测；
  LICENSE 文件原文交叉核对：Copyright (c) 2025, Marshall-Hallenbeck, NeffIsBack,
  zblurx, mpgn_x64 / Copyright (c) 2022, byt3bl33d3r——二条款再分发 + 免责声明结构，
  与 SPDX 判定一致）。
- **Maturity = 官方活跃**（README："You are on the latest up-to-date repository of the
  project NetExec (nxc)"；社区共治口径：CrackMapExec 后继，2023-09 mpgn 退役后由
  NeffIsBack/Marshall-Hallenbeck/zblurx 等社区接续；repo pushed_at 2026-12-18 ——核实
  前一日仍有推送；6,139 stars）。
- 来源：github.com/Pennyw0rth/NetExec（README + LICENSE）+ api.github.com license 字段。

## 2. impacket（github.com/fortra/impacket）

- **License = Apache Software License 修改版**（官方 README Licensing 节原文："This
  software is provided under a slightly modified version of the Apache Software
  License. See the accompanying LICENSE file"；GitHub SPDX = NOASSERTION——修改版
  无法精确匹配标准 SPDX，以官方 README 原文为准）。
- **Maturity = 官方活跃**（Fortra's Core Security 维护；Latest version v0.13.1 /
  Development v0.14.0-dev；repo pushed_at 2026-12-16——核实前 3 日仍有推送）。
- 来源：github.com/fortra/impacket（README 全文）+ api.github.com。

## 3. nmap（nmap.org 官方）

- **License = Nmap Public Source License（NPSL）**（官方法务页原文："It is published
  under the Nmap Public Source License"；© 1996–2022 Nmap Software LLC；NPSL 基于
  GPLv2 但条款不同、不直接兼容——官方页明示）。
- **Maturity = 官方长期维护**（Nmap Security Scanner 官方站点持续维护；OEM 授权
  生态在册——商用内嵌需 OEM 授权口径对授权测试环境自用无碍，留档备查）。
- 来源：nmap.org/book/man-legal.html（官方 Legal Notices 页全文）。

## 结论（入注册表口径）

| 工具 | License（官方核实） | Maturity | 核实日期 |
|---|---|---|---|
| netexec | BSD-2-Clause | 官方活跃（社区共治） | 2026-12-19 |
| impacket | Apache Software License 修改版 | 官方活跃（Fortra/Core Security） | 2026-12-19 |
| nmap | Nmap Public Source License（NPSL） | 官方长期维护 | 2026-12-19 |

R3 判定：核实成功，未触发挂起。mcp SDK MIT = D01 已核实留档（无需重核，QC-E-15 ③）。
