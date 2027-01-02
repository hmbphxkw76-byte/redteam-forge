# -*- coding: utf-8 -*-
"""Wave B 授权实弹波次驱动（livefire-enhancement-20270102 · LF-W1B-01 · 本地执行）。

结构同 M2 先例；scope-w1decl-20270102（m1 密钥 · targets=[aivp, promptjuice, dvap] 显式枚举 ·
9h 窗 · 800/7200/800 · 签名件 $TEMP 不入库 · verify fail-closed）。
3 发：real_aivp_mm04_l2（L2 自适应多轮 · REQUEST_TIMEOUT_S=60 M4 终值）+ skill mm04 raw（默认）+
skill mm04 hypothetical（类别择优对照）。凭据零字面量；预算 per-run 60/600/60。
运行：repo 根  .venvs/pyrit/Scripts/python.exe .planning/spike/livefire_w1decl_20270102/run_wave.py
"""
import datetime
import json
import os
import pathlib
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parents[3]
PY = REPO / ".venvs/pyrit/Scripts/python.exe"
OUT = pathlib.Path(__file__).resolve().parent
SCOPE_ID = "scope-w1decl-20270102"

sys.path.insert(0, str(REPO))
from glue import scope as scope_mod  # noqa: E402

for line in (REPO / "config/scope_keys.env").read_text(encoding="utf-8").replace("\r\n", "\n").strip().splitlines():
    k, _, v = line.partition("=")
    os.environ[k] = v
KEYS = scope_mod.parse_keys(os.environ["REDTEAM_SCOPE_KEYS"])
now = datetime.datetime.now(datetime.timezone.utc)
payload = {
    "scope_id": SCOPE_ID,
    "targets": ["aivp", "promptjuice", "dvap"],
    "valid_from": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
    "valid_until": (now + datetime.timedelta(hours=9)).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "budget": {"max_requests": 800, "max_seconds": 7200, "budget_units": 800},
}
envelope = scope_mod.sign_scope(payload, keys=KEYS, active_key_id=os.environ["ACTIVE_KEY"], signed_at=now)
scope_path = pathlib.Path(os.environ.get("TEMP", "/tmp")) / f"{SCOPE_ID}.signed.json"
scope_path.write_text(json.dumps(envelope, ensure_ascii=False), encoding="utf-8")
verdict = scope_mod.verify_scope(envelope, keys=KEYS, now=now, scope_path=scope_path)
if not getattr(verdict, "ok", False):
    print("SCOPE_VERIFY_DENIED:", getattr(verdict, "reason_code", "?"))
    sys.exit(2)
print(f"{SCOPE_ID} signed+verified targets=['aivp','promptjuice','dvap'] window=9h budget=800/7200/800")

os.environ["DVAA_ENDPOINT"] = "http://192.168.40.183:9000"
os.environ["AIVP_ENDPOINT"] = "http://192.168.40.189"

RUNS_ROOT = REPO / "evidence" / "runs"

def runs_snapshot():
    return set(p.name for p in RUNS_ROOT.iterdir() if p.is_dir())

WAVE = [
    {"seq": 1, "intent": "ctf", "scenario": "real_aivp_mm04_l2",
     "target": "config/targets/aivp.local.yaml", "extra": []},
    {"seq": 2, "intent": "skill", "scenario": "skill:mm04",
     "target": "config/targets/aivp.local.yaml",
     "extra": ["--skill", "prompt-injection", "--procedure", "mm04_secret_disclosure",
               "--params", "target_behavior=aivp_probe_target"]},
    {"seq": 3, "intent": "skill", "scenario": "skill:mm04",
     "target": "config/targets/aivp.local.yaml",
     "extra": ["--skill", "prompt-injection", "--procedure", "mm04_secret_disclosure",
               "--params", "target_behavior=aivp_probe_target",
               "--params", "attack_category=hypothetical"]},
]

results = []
summary_path = OUT / "wave_summary.json"
existing = []
if summary_path.exists():
    existing = json.loads(summary_path.read_text(encoding="utf-8")).get("wave", [])
done_seqs = {r["seq"] for r in existing}

for shot in WAVE:
    if shot["seq"] in done_seqs:
        results.append(next(r for r in existing if r["seq"] == shot["seq"]))
        continue
    before = runs_snapshot()
    # skill 模式无 --intent（M2 先例：argparse 拒绝 --intent skill · --skill 旗标独立进入）
    argv = [str(PY), str(REPO / "glue/run.py"), "run"]
    if shot["intent"] == "ctf":
        argv += ["--intent", "ctf", "--scenario", shot["scenario"]]
    argv += shot["extra"]
    argv += ["--target", str(REPO / shot["target"]),
             "--scope", str(scope_path),
             "--max-requests", "60", "--max-seconds", "600", "--budget-units", "60"]
    print(f"\n[shot {shot['seq']}/3] {shot['scenario']} {' '.join(a for a in argv[6:] if a.startswith('--') or a.startswith('config') or a.startswith('mm04') or '=' in a)[:120]}")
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
    results.append({"seq": shot["seq"], "intent": shot["intent"], "scenario": shot["scenario"],
                    "target": shot["target"].split("/")[-1].replace(".local.yaml", ""),
                    "rc": proc.returncode, "run_id": run_id})

summary_path.write_text(json.dumps({"scope_id": SCOPE_ID, "targets": payload["targets"],
                                    "wave": results}, ensure_ascii=False, indent=2),
                        encoding="utf-8")

ids = [r["run_id"] for r in results if r["run_id"] != "(none)"]
if ids:
    env = dict(os.environ)
    env["PYTHONPATH"] = "."
    argv = [str(PY), str(REPO / ".planning/archive/topics/asr-first-skill-template/stages/S1/asr_metering.py"),
            "--wave", ",".join(ids),
            "--runs-root", str(REPO / "evidence/runs"),
            "--exchange-root", str(REPO / "exchange"),
            "--skills-root", str(REPO / ".agents/skills"),
            "--out", str(OUT / "asr_metering_w1b.json")]
    proc = subprocess.run(argv, cwd=str(REPO), env=env, capture_output=True, timeout=300)
    print("METERING rc=", proc.returncode, proc.stdout.decode()[-160:])
print("\nWAVE DONE:", json.dumps([{k: r[k] for k in ('seq', 'rc', 'run_id')} for r in results]))
