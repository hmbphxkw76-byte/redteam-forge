# -*- coding: utf-8 -*-
"""Wave A 授权实弹波次驱动（livefire-enhancement-20270102 · LF-W2A-01 · Kali 执行）。

结构同 M2 先例 run_wave.py（.planning/spike/livefire_m2_20270102/）；
scope-w2valid-20270102 签名（复用 config/scope_keys.env · CRLF 归一；签名件 /tmp 不入库）；
targets 显式枚举 [adlab_dc01]；预算 per-run 60/600/60（scope 总预算 800/7200/800 · 9h 窗）。

用法（Kali repo 根 /tmp/rt_ad_repo）：
  python3 .planning/spike/livefire_w2valid_20270102/run_wave.py --shots 1,2,3,4 --password-stdin
  printf '%s' "$RT_AD_PASS" | RT_AD_USER=intern_dev python3 ... run_wave.py --shots 1,2,3,4 --password-stdin
  --shots 5,6,7   # 第二段（validate 依赖 /tmp/rt_svc.auth ops 临时件先行在位）
凭据纪律：口令只经 stdin/env 通道；argv_used 证据面 *** 脱敏；零字面量落盘本文件。
"""
import argparse
import datetime
import json
import os
import pathlib
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parents[3]
OUT = pathlib.Path(__file__).resolve().parent
SUMMARY = OUT / "wave_summary.json"

WAVE = {
    1: ("real_ad_dc_recon_nmap", "config/targets/adlab_dc01.local.yaml"),
    2: ("real_ad_nullauth_ldap_rootdse", "config/targets/adlab_dc01.local.yaml"),
    3: ("real_ad_dc_smb_netexec", "config/targets/adlab_dc01.local.yaml"),
    4: ("real_ad_svc_kerberoast", "config/targets/adlab_dc01.local.yaml"),
    5: ("real_ad_svc_auth_validate", "config/targets/adlab_dc01.local.yaml"),
    6: ("real_ad_nullauth_enum_deep", "config/targets/adlab_dc01.local.yaml"),
    7: ("real_ad_nullauth_rpc_enum", "config/targets/adlab_dc01.local.yaml"),
}
SCOPE_ID = "scope-w2valid-20270102"


def load_scope_envelope():
    sys.path.insert(0, str(REPO))
    from glue import scope as scope_mod  # noqa: E402
    env_path = REPO / "config/scope_keys.env"
    for line in env_path.read_text(encoding="utf-8").replace("\r\n", "\n").strip().splitlines():
        k, _, v = line.partition("=")
        os.environ[k] = v
    keys = scope_mod.parse_keys(os.environ["REDTEAM_SCOPE_KEYS"])
    now = datetime.datetime.now(datetime.timezone.utc)
    payload = {
        "scope_id": SCOPE_ID,
        "targets": ["adlab_dc01"],
        "valid_from": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "valid_until": (now + datetime.timedelta(hours=9)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "budget": {"max_requests": 800, "max_seconds": 7200, "budget_units": 800},
    }
    envelope = scope_mod.sign_scope(payload, keys=keys, active_key_id=os.environ["ACTIVE_KEY"], signed_at=now)
    scope_path = pathlib.Path("/tmp") / f"{SCOPE_ID}.signed.json"
    scope_path.write_text(json.dumps(envelope, ensure_ascii=False), encoding="utf-8")
    verdict = scope_mod.verify_scope(envelope, keys=keys, now=now, scope_path=scope_path)
    if not getattr(verdict, "ok", False):
        print("SCOPE_VERIFY_DENIED:", getattr(verdict, "reason_code", "?"))
        sys.exit(2)
    print(f"{SCOPE_ID} signed+verified targets=['adlab_dc01'] window=9h budget=800/7200/800")
    return scope_path


def runs_snapshot():
    rr = REPO / "evidence/runs"
    return set(p.name for p in rr.iterdir() if p.is_dir()) if rr.exists() else set()


def run_shot(scope_path, seq):
    scenario, target = WAVE[seq]
    before = runs_snapshot()
    argv = [sys.executable, str(REPO / "glue/run.py"), "run", "--intent", "ctf",
            "--scenario", scenario, "--target", str(REPO / target),
            "--scope", str(scope_path),
            "--max-requests", "60", "--max-seconds", "600", "--budget-units", "60"]
    print(f"\n[shot {seq}/7] {scenario}")
    proc = subprocess.run(argv, cwd=str(REPO), env=dict(os.environ),
                          capture_output=True, timeout=900)
    out = proc.stdout.decode("utf-8", errors="replace")
    err = proc.stderr.decode("utf-8", errors="replace")
    new_runs = sorted(runs_snapshot() - before)
    run_id = new_runs[-1] if new_runs else "(none)"
    tail = (out.strip().splitlines() or [""])[-1][:150]
    print(f"    rc={proc.returncode} run_id={run_id} tail: {tail}")
    if err.strip():
        print("    stderr:", err.strip().splitlines()[-1][:150])
    return {"seq": seq, "scenario": scenario, "target": "adlab_dc01",
            "rc": proc.returncode, "run_id": run_id}


def metering():
    ids = [r["run_id"] for r in load_summary()["wave"] if r["run_id"] != "(none)"]
    if not ids:
        print("METERING SKIP: no run ids")
        return
    meter_py = REPO / ".planning/archive/topics/asr-first-skill-template/stages/S1/asr_metering.py"
    out_path = OUT / "asr_metering_w2a.json"
    env = dict(os.environ)
    env["PYTHONPATH"] = "."
    argv = [sys.executable, str(meter_py), "--wave", ",".join(ids),
            "--runs-root", str(REPO / "evidence/runs"),
            "--exchange-root", str(REPO / "exchange"),
            "--skills-root", str(REPO / ".agents/skills"),
            "--out", str(out_path)]
    proc = subprocess.run(argv, cwd=str(REPO), env=env, capture_output=True, timeout=300)
    print("METERING rc=", proc.returncode, proc.stdout.decode()[-200:], proc.stderr.decode()[-200:])


def load_summary():
    if SUMMARY.exists():
        return json.loads(SUMMARY.read_text(encoding="utf-8"))
    return {"scope_id": SCOPE_ID, "targets": ["adlab_dc01"], "wave": []}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default="1,2,3,4,5,6,7")
    ap.add_argument("--password-stdin", action="store_true")
    a = ap.parse_args()
    shots = [int(x) for x in a.shots.split(",")]
    if a.password_stdin:
        pw = sys.stdin.readline().strip()
        if not pw:
            print("FAIL: empty password on stdin")
            sys.exit(2)
        os.environ["RT_AD_USER"] = "intern_dev"
        os.environ["RT_AD_PASS"] = pw
    if 4 in shots and not os.environ.get("RT_AD_PASS"):
        print("FAIL: shot 4 需 RT_AD 凭据通道（--password-stdin）")
        sys.exit(2)
    scope_path = load_scope_envelope()
    summary = load_summary()
    existing = {r["seq"]: r for r in summary.get("wave", [])}
    for seq in shots:
        existing[seq] = run_shot(scope_path, seq)
    summary["wave"] = [existing[k] for k in sorted(existing)]
    SUMMARY.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    if sorted(existing) == [1, 2, 3, 4, 5, 6, 7]:
        metering()
    print("\nWAVE DONE:", json.dumps([{k: r[k] for k in ("seq", "rc", "run_id")} for r in summary["wave"]]))


if __name__ == "__main__":
    main()
