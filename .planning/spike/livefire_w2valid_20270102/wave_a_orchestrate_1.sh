#!/bin/bash
# wave_a_orchestrate_1.sh — Wave A 部署 + 操作面预置 + shots 1-4（本地编排 · 凭据零转录）
set -u
REPO_LOCAL="D:/文档/GitHub/redteam-forge"
KALI="root@192.168.18.129"
DC="root@192.168.40.185"
AP_KALI="$TEMP/ap_kali.sh"
AP_TGT="$TEMP/ap_tgt.sh"

SSHK() { SSH_ASKPASS="$AP_KALI" SSH_ASKPASS_REQUIRE=force DISPLAY=:0 ssh -o ConnectTimeout=10 -o StrictHostKeyChecking=accept-new -o PreferredAuthentications=password -o PubkeyAuthentication=no "$KALI" "$@"; }
SCPK() { SSH_ASKPASS="$AP_KALI" SSH_ASKPASS_REQUIRE=force DISPLAY=:0 scp -o ConnectTimeout=10 -o StrictHostKeyChecking=accept-new -o PreferredAuthentications=password -o PubkeyAuthentication=no "$@"; }
SSHT() { SSH_ASKPASS="$AP_TGT" SSH_ASKPASS_REQUIRE=force DISPLAY=:0 ssh -o ConnectTimeout=10 -o StrictHostKeyChecking=accept-new -o PreferredAuthentications=password -o PubkeyAuthentication=no "$DC" "$@"; }
SCPT() { SSH_ASKPASS="$AP_TGT" SSH_ASKPASS_REQUIRE=force DISPLAY=:0 scp -o ConnectTimeout=10 -o StrictHostKeyChecking=accept-new -o PreferredAuthentications=password -o PubkeyAuthentication=no "$@"; }

cd "$REPO_LOCAL" || exit 1

echo "== [1/7] git archive 部署 =="
git archive HEAD | SSHK "rm -rf /tmp/rt_ad_repo && mkdir -p /tmp/rt_ad_repo && tar -x -C /tmp/rt_ad_repo" || exit 1
echo "deploy rc=0"

echo "== [2/7] scope_keys scp（CRLF 由驱动归一） =="
SCPK config/scope_keys.env "$KALI:/tmp/rt_ad_repo/config/scope_keys.env" || exit 1

echo "== [3/7] rockyou 取立足口令（P 不回显） =="
P=$(SSHK "grep -m1 -E '^[A-Z][a-z]+[0-9]{3}$' /usr/share/wordlists/rockyou.txt" | tr -d '\r\n')
[ -n "$P" ] || { echo "PICK_FAIL"; exit 1; }
echo "picked (classes ok, len=${#P})"

echo "== [4/7] DC 重置 intern_dev（操作面预置 · M4 先例） =="
SSHT "docker exec -i samba-ad-dc bash -c 'PW=\$(cat); samba-tool user setpassword intern_dev --newpassword=\"\$PW\" && echo RESET_OK'" <<< "$P" | tail -1 || exit 1

echo "== [5/7] DC 导出 keytab → Kali（transient） =="
SSHT "docker exec samba-ad-dc samba-tool domain exportkeytab /tmp/rt_intern.keytab --principal=intern_dev && docker cp samba-ad-dc:/tmp/rt_intern.keytab /tmp/rt_intern.keytab && chmod 600 /tmp/rt_intern.keytab && echo KT_OK" | tail -1 || exit 1
SCPT "$DC:/tmp/rt_intern.keytab" "$TEMP/rt_intern.keytab" || exit 1
SCPK "$TEMP/rt_intern.keytab" "$KALI:/tmp/rt_intern.keytab" || exit 1
rm -f "$TEMP/rt_intern.keytab"

echo "== [6/7] shots 1-4（recon/rootdse/netexec/kerberoast · P 经 stdin） =="
printf '%s\n' "$P" | SSHK "cd /tmp/rt_ad_repo && python3 .planning/spike/livefire_w2valid_20270102/run_wave.py --shots 1,2,3,4 --password-stdin" 2>&1 | tail -30
RC_A=$?

echo "== [7/7] session A done rc=$RC_A（P 已用毕，变量随会话消亡） =="
exit $RC_A
