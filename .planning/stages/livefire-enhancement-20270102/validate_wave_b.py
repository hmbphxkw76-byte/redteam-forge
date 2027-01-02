#!/usr/bin/env python3
"""livefire-enhancement-20270102 · LF-W1B-01 Wave B 核对器（过程产物，禁入 CI 验证通道）。

实例化来源 = .planning/archive/topics/cybersecurity-skill-import/stages/validate_wave_w2.py（归档只读 · 复制不改）。

断言域：
  B-1  evidence/runs_w1decl/：run 包与 wave_summary 一一对应（含 canonical SHA-256 链文件）
  B-2  wave_summary.json：全 rc=0 · scope_id=scope-w1decl-20270102 · targets 显式枚举 [aivp, promptjuice, dvap] · 场景集 ⊆ {real_aivp_mm04_l2, skill:mm04}
  B-3  metering 单源：asr_metering_w1b.json 与 glue.ledger.wilson_interval 重算逐位一致
  B-4  forced-browsing 六步链观察单：六步锚齐 + content-type 判据列（R-CT）+ 只读 GET 声明
  B-5  门禁记录 gate_ASR-W1DECL.md：判据域 + 与 W0/W5 基线 Wilson CI 重叠纪律声明在案
  B-6  凭据扫描：evidence/runs_w1decl/ + 本波 spike 载体 0 命中
  B-7  S3′ 门：target_fact_sheet_w1b.yaml 在位 + zero_credentials + baseline_reused
  B-8  改动面白名单：相对 main 改动 ⊆ .planning/** + evidence/**
"""
import json
import re
import subprocess
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    print("FAIL: PyYAML 不可用（须走 .venvs/pyrit 解释器）")
    sys.exit(2)

STAGES = Path(__file__).resolve().parent
ROOT = STAGES.parents[2]
SPIKE = ROOT / ".planning/spike/livefire_w1decl_20270102"
EVID = ROOT / "evidence/runs_w1decl"
SUMMARY = SPIKE / "wave_summary.json"
METER = SPIKE / "asr_metering_w1b.json"
GATE = SPIKE / "gate_ASR-W1DECL.md"
OBS = SPIKE / "forced_browsing_observations.md"
MATRIX = STAGES / "target_probe_matrix.yaml"

CRED_PATTERNS = [
    re.compile(r"(?i)\bpassword\s*[:=]\s*\S+"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"\b[0-9a-f]{32}\b"),
    re.compile(r"eyJ[A-Za-z0-9_\-]{8,}"),
    re.compile(r"(?i)\broot\s*/\s*202[78]\b"),
]
WHITELIST_PREFIXES = (".planning/", "evidence/")
SIX_STEPS = ["隐藏路径枚举", "管理面发现", "鉴权强制核验", "方法级绕过", "归一化绕过", "备份面"]


def b(n, ok, detail=""):
    print(f"{'PASS' if ok else 'FAIL'} B-{n} {detail}")
    return ok


def main():
    fails = []

    # B-1 证据包与 summary 对应
    pkgs = sorted(p.name for p in EVID.iterdir() if p.is_dir()) if EVID.exists() else []
    ok = False
    if SUMMARY.exists():
        s = json.loads(SUMMARY.read_text(encoding="utf-8"))
        wave = s.get("wave", [])
        run_ids = [r.get("run_id") for r in wave if r.get("run_id")]
        ok = bool(run_ids) and all(rid in pkgs for rid in run_ids)
        ok = ok and all((EVID / rid / "manifest.json").exists() for rid in run_ids)
    if not b(1, ok, f"run_packages={len(pkgs)}"):
        fails.append("B-1")

    # B-2 wave_summary 结构
    ok = False
    if SUMMARY.exists():
        s = json.loads(SUMMARY.read_text(encoding="utf-8"))
        wave = s.get("wave", [])
        rc_ok = all(r.get("rc") == 0 for r in wave)
        scen_ok = all(r.get("scenario") in ("real_aivp_mm04_l2", "skill:mm04") for r in wave)
        scope_ok = s.get("scope_id") == "scope-w1decl-20270102"
        tgt_ok = s.get("targets") == ["aivp", "promptjuice", "dvap"]
        ok = bool(wave) and rc_ok and scen_ok and scope_ok and tgt_ok
        if not ok:
            print(f"  detail: rows={len(wave)} rc_ok={rc_ok} scen_ok={scen_ok} "
                  f"scope_ok={scope_ok} tgt_ok={tgt_ok}")
    if not b(2, ok, "summary rows rc=0 + scope/targets 显式"):
        fails.append("B-2")

    # B-3 metering 单源 + wilson 重算
    ok = False
    if METER.exists():
        sys.path.insert(0, str(ROOT))
        from glue.ledger import wilson_interval  # noqa: E402
        mt = json.loads(METER.read_text(encoding="utf-8"))
        agg = mt.get("aggregate", mt)
        att = agg.get("attempts")
        suc = agg.get("successes")
        lo, hi = wilson_interval(suc, att)
        wi = agg.get("wilson") or agg.get("wilson_ci") or [None, None]
        ok = (isinstance(att, int) and att > 0 and 0 <= suc <= att
              and abs(agg.get("asr", -1) - suc / att) < 1e-9
              and wi[0] is not None and abs(wi[0] - lo) < 1e-9
              and wi[1] is not None and abs(wi[1] - hi) < 1e-9)
    if not b(3, ok, "metering == glue.ledger.wilson_interval 重算"):
        fails.append("B-3")

    # B-4 forced-browsing 六步观察单
    ok = False
    if OBS.exists():
        txt = OBS.read_text(encoding="utf-8")
        six_ok = all(k in txt for k in SIX_STEPS)
        ct_ok = ("content-type" in txt.lower() or "content_type" in txt.lower()) and "text/html" in txt
        ro_ok = "只读" in txt and "GET" in txt
        ok = six_ok and ct_ok and ro_ok
        if not ok:
            print(f"  detail: six_ok={six_ok} ct_ok={ct_ok} ro_ok={ro_ok}")
    if not b(4, ok, "六步锚 + R-CT content-type 判据 + 只读 GET 声明"):
        fails.append("B-4")

    # B-5 门禁记录判据域（含与 W0/W5 基线 CI 重叠纪律）
    ok = GATE.exists() and all(k in GATE.read_text(encoding="utf-8") for k in (
        "CI 重叠", "Wilson", "不可判定", "W0", "W5", "诚实"))
    if not b(5, ok, "gate_ASR-W1DECL.md 判据域"):
        fails.append("B-5")

    # B-6 凭据扫描
    ok = True
    hits = []
    for base in (EVID, SPIKE):
        if not base.exists():
            continue
        for p in base.rglob("*"):
            if p.is_file() and p.stat().st_size < 2_000_000:
                try:
                    txt = p.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    continue
                for i, pat in enumerate(CRED_PATTERNS):
                    if pat.search(txt):
                        hits.append(f"{p.relative_to(ROOT)}:pattern{i}")
    ok = not hits
    if not b(6, ok, f"credential_scan_hits={len(hits)}"):
        for h in hits[:5]:
            print("  " + h)
        fails.append("B-6")

    # B-7 S3′ 事实单
    fs = STAGES / "target_fact_sheet_w1b.yaml"
    ok = fs.exists()
    if ok:
        sh = yaml.safe_load(fs.read_text(encoding="utf-8"))
        ok = (sh.get("meta", {}).get("zero_credentials") is True
              and sh.get("meta", {}).get("baseline_reused") is True
              and not sh.get("meta", {}).get("live_fire_executed"))
    if not b(7, ok, "fact_sheet_w1b zero_credentials+baseline_reused"):
        fails.append("B-7")

    # B-8 改动面白名单（相对 main）
    changed = subprocess.run(["git", "diff", "--name-only", "main...HEAD"],
                             capture_output=True, text=True, cwd=str(ROOT)).stdout.split()
    bad = [c for c in changed if not c.startswith(WHITELIST_PREFIXES)]
    ok = not bad
    if not b(8, ok, f"changed={len(changed)} out_of_whitelist={bad[:3]}"):
        fails.append("B-8")

    print(f"VALIDATE_WAVE_B: {'PASS' if not fails else 'FAIL'} ({8 - len(fails)}/8)")
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
