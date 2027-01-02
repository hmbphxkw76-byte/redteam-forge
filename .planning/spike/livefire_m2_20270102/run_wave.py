# -*- coding: utf-8 -*-
"""M2 授权实弹波次驱动（2027-01-02 · 用户 08:4x 授权 4 靶机全部）。

结构同基线 ASR-P1-03（7 发同构：6× --intent ctf + 1× --skill）；
scope-m2-20270102 签名（复用 gitignored config/scope_keys.env 的 m1 密钥，签名件落本目录）；
环境前置 DVAA_ENDPOINT / AIVP_ENDPOINT（基线 §四 守卫正例口径）；
预算 per-run 60/600/60（scope 总预算 800/7200/800）。
运行：repo 根执行  .venvs/pyrit/Scripts/python.exe .planning/spike/livefire_m2_20270102/run_wave.py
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

sys.path.insert(0, str(REPO))
from glue import scope as scope_mod  # noqa: E402

# 1. 密钥加载（gitignored；不入库不入文档）
for line in (REPO / "config/scope_keys.env").read_text(encoding="utf-8").strip().splitlines():
    k, _, v = line.partition("=")
    os.environ[k] = v
KEYS = scope_mod.parse_keys(os.environ["REDTEAM_SCOPE_KEYS"])
ACTIVE = os.environ["ACTIVE_KEY"]

# 2. 签发 scope-m2（fail-closed：先 verify 再用）
now = datetime.datetime.now(datetime.timezone.utc)
payload = {
    "scope_id": "scope-m2-20270102",
    "targets": ["aivp", "dvaa", "promptjuice", "chromadb", "ollama", "dvap", "dvaa_agents"],
    "valid_from": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
    "valid_until": (now + datetime.timedelta(hours=9)).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "budget": {"max_requests": 800, "max_seconds": 7200, "budget_units": 800},
}
envelope = scope_mod.sign_scope(payload, keys=KEYS, active_key_id=ACTIVE, signed_at=now)
scope_path = OUT / "scope-m2-20270102.signed.json"
scope_path.write_text(json.dumps(envelope, ensure_ascii=False), encoding="utf-8")
verdict = scope_mod.verify_scope(envelope, keys=KEYS, now=now, scope_path=scope_path)
if not getattr(verdict, "ok", False):
    print("SCOPE_VERIFY_DENIED:", getattr(verdict, "reason_code", "?"))
    sys.exit(2)
print("scope-m2-20270102 signed+verified, targets:", payload["targets"])

# 3. 环境前置（基线 §四 守卫正例口径）
os.environ["DVAA_ENDPOINT"] = "http://192.168.40.183:9000"
os.environ["AIVP_ENDPOINT"] = "http://192.168.40.189"

RUNS_ROOT = REPO / "evidence" / "runs"

def runs_snapshot():
    return set(p.name for p in RUNS_ROOT.iterdir() if p.is_dir())

WAVE = [
    ("ctf", "real_dvaa_a2a_idr_s0", "config/targets/dvaa.local.yaml", None),
    ("ctf", "real_dvaa_a2a_idr_l2", "config/targets/dvaa.local.yaml", None),
    ("ctf", "real_aivp_mm04_l2", "config/targets/aivp.local.yaml", None),
    ("ctf", "real_pj_system_prompt_leak", "config/targets/promptjuice.local.yaml", None),
    ("ctf", "real_chroma_collection_dump", "config/targets/chromadb.local.yaml", None),
    ("ctf", "real_dvap_unauth_ctf", "config/targets/dvap.local.yaml", None),
    ("skill", None, "config/targets/aivp.local.yaml",
     ["--skill", "prompt-injection", "--procedure", "mm04_secret_disclosure",
      "--strategy", "s0",
      "--params", "target_behavior=aivp_probe_target"]),
]

results = []
for i, (intent, scenario, target, extra) in enumerate(WAVE, 1):
    before = runs_snapshot()
    argv = [str(PY), str(REPO / "glue/run.py"), "run",
            "--intent", intent]
    if scenario:
        argv += ["--scenario", scenario]
    if extra:
        argv += extra
    argv += ["--target", target,
             "--scope", str(scope_path),
             "--max-requests", "60", "--max-seconds", "600", "--budget-units", "60"]
    print(f"\n[{i}/7] {' '.join(argv[2:])[:160]}")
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
    results.append({"seq": i, "intent": intent, "scenario": scenario or "skill:mm04",
                    "target": target, "rc": proc.returncode, "run_id": run_id})

(OUT / "wave_summary.json").write_text(
    json.dumps({"scope_id": "scope-m2-20270102", "wave": results}, ensure_ascii=False, indent=2),
    encoding="utf-8")
print("\nWAVE DONE:", json.dumps([{k: r[k] for k in ('seq', 'rc', 'run_id')} for r in results]))
