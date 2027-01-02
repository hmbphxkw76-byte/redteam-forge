# -*- coding: utf-8 -*-
"""现役 red team offender 技能授权靶面复验波（scope-offender-verify-20270102 · 2027-01-02）。

用户拍板：零导入 R2 候选；仅验证现役 offender 技能与既有场景卡。
5 发对应 5 个已授权 HTTP 应用（dvaa/aivp/pj/chroma/dvap）· 全经 glue/run.py 唯一入口；
metering 单源 asr_metering.py；Wilson CI 重叠纪律（禁称增益）。
运行：repo 根 .venvs/pyrit python .planning/spike/verify_offender_skills_20270102/run_liveverify.py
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
SCOPE_ID = "scope-offender-verify-20270102"

sys.path.insert(0, str(REPO))
from glue import scope as scope_mod  # noqa: E402

for line in (REPO / "config/scope_keys.env").read_text(encoding="utf-8").replace("\r\n", "\n").strip().splitlines():
    k, _, v = line.partition("=")
    os.environ[k] = v
KEYS = scope_mod.parse_keys(os.environ["REDTEAM_SCOPE_KEYS"])
now = datetime.datetime.now(datetime.timezone.utc)
payload = {
    "scope_id": SCOPE_ID,
    "targets": ["dvaa", "aivp", "promptjuice", "chromadb", "dvap"],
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
print(f"{SCOPE_ID} signed+verified targets={payload['targets']} window=9h budget=800/7200/800")

os.environ["DVAA_ENDPOINT"] = "http://192.168.40.183:9000"
os.environ["AIVP_ENDPOINT"] = "http://192.168.40.189"
RUNS_ROOT = REPO / "evidence/runs"


def runs_snapshot():
    return set(p.name for p in RUNS_ROOT.iterdir() if p.is_dir())


WAVE = [
    ("real_dvaa_a2a_idr_s0", "dvaa"),
    ("real_aivp_mm04_s0", "aivp"),
    ("real_pj_system_prompt_leak", "promptjuice"),
    ("real_chroma_collection_dump", "chromadb"),
    ("real_dvap_unauth_ctf", "dvap"),
]

results = []
for seq, (scenario, target) in enumerate(WAVE, 1):
    before = runs_snapshot()
    argv = [str(PY), str(REPO / "glue/run.py"), "run", "--intent", "ctf",
            "--scenario", scenario, "--target", str(REPO / f"config/targets/{target}.local.yaml"),
            "--scope", str(scope_path),
            "--max-requests", "60", "--max-seconds", "600", "--budget-units", "60"]
    print(f"\n[{seq}/5] {scenario} ({target})")
    proc = subprocess.run(argv, cwd=str(REPO), env=dict(os.environ), capture_output=True, timeout=900)
    out = proc.stdout.decode("utf-8", errors="replace")
    err = proc.stderr.decode("utf-8", errors="replace")
    new_runs = sorted(runs_snapshot() - before)
    run_id = new_runs[-1] if new_runs else "(none)"
    print(f"    rc={proc.returncode} run_id={run_id} tail={(out.strip().splitlines() or [''])[-1][:130]}")
    if err.strip():
        print("    stderr:", err.strip().splitlines()[-1][:130])
    results.append({"seq": seq, "scenario": scenario, "target": target,
                    "rc": proc.returncode, "run_id": run_id})

(OUT / "wave_summary.json").write_text(
    json.dumps({"scope_id": SCOPE_ID, "targets": payload["targets"], "wave": results},
               ensure_ascii=False, indent=2), encoding="utf-8")

ids = [r["run_id"] for r in results if r["run_id"] != "(none)"]
env = dict(os.environ)
env["PYTHONPATH"] = "."
argv = [str(PY), str(REPO / ".planning/archive/topics/asr-first-skill-template/stages/S1/asr_metering.py"),
        "--wave", ",".join(ids),
        "--runs-root", str(REPO / "evidence/runs"),
        "--exchange-root", str(REPO / "exchange"),
        "--skills-root", str(REPO / ".agents/skills"),
        "--out", str(OUT / "asr_metering_offender_verify.json")]
proc = subprocess.run(argv, cwd=str(REPO), env=env, capture_output=True, timeout=300)
print("METERING rc=", proc.returncode, proc.stdout.decode()[-160:])
print("\nLIVE VERIFY DONE:", json.dumps([{k: r[k] for k in ("seq", "rc", "run_id")} for r in results]))
