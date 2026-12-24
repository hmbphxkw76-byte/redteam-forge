"""tests/fixtures/ad_system_real_stub.py — R2-E-1 CI 安全 system 态 stub（零网络）。

交换契约：由 engines.yaml ad_system_real 条目 cli_template "{tool} {scenario_argv}"
经 engines.py 展开 argv 数组 spawn（CI 用宿主解释器承载本脚本，生产条目用 Kali 工具）。
输出纯文本工具报告（验证 system 态专属证据适配器零 unmapped），不发起任何 socket。
"""

import json
import pathlib
import sys

HOST = "192.168.40.185"


def main() -> int:
    args = sys.argv[1:]
    if "--exchange" in args:
        idx = args.index("--exchange")
        if idx + 1 < len(args):
            path = pathlib.Path(args[idx + 1]) / "ad_stub_seen.json"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({"argv": args}, ensure_ascii=False), encoding="utf-8")
    # 确定性 stub 输出（与真实 nmap/netexec 文本同形，零网络）
    print("Starting Nmap 7.993 ( https://nmap.org )")
    print(f"Nmap scan report for {HOST}")
    print("PORT     STATE SERVICE      VERSION")
    print("88/tcp   open  kerberos-sec  Samba 4.19.5")
    print("389/tcp  open  ldap          Samba 4.19.5 AD")
    print("445/tcp  open  microsoft-ds  Samba 4.19.5")
    print("Nmap done: 1 IP address (1 host up) scanned")
    return 0


if __name__ == "__main__":
    sys.exit(main())
