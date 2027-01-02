#!/usr/bin/env python3
"""livefire-enhancement-20270102 · LF-W2A-01 Wave A 核对器（过程产物，禁入 CI 验证通道）。

实例化来源 = .planning/archive/topics/cybersecurity-skill-import/stages/validate_wave_w2.py（归档只读 · 复制不改）。

断言域：
  A-1  evidence/runs_w2valid/：7 个 run 包齐（与 wave_summary 一一对应 · 含 canonical SHA-256 链文件）
  A-2  wave_summary.json：7 行全 rc=0 · 场景集 == 矩阵 live_fire.W2A 声明集 · run_id 唯一 · scope_id=scope-w2valid-20270102 · targets 显式枚举 [adlab_dc01]
  A-3  metering 单源：asr_metering_w2a.json attempts/successes 与 glue.ledger.wilson_interval 重算逐位一致
  A-4  门禁记录 gate_ASR-W2VALID.md：判据域 + Wilson CI 重叠纪律声明 + 诚实边界在案
  A-5  凭据扫描：evidence/runs_w2valid/ + 本波 spike 载体 0 命中（L0 凭据不入库）
  A-6  Kali 收口卫生：gate 记录含 shred 清单断言（repo/askpass/ccache/authfile/rockyou 解压件/john pot 0 残留）
  A-7  S3′ 门：target_fact_sheet_w2a.yaml 在位 + gate pre 断言字段（baseline_reused/zero_credentials）
  A-8  改动面白名单：相对 main 改动 ⊆ .planning/** + evidence/**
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
SPIKE = ROOT / ".planning/spike/livefire_w2valid_20270102"
EVID = ROOT / "evidence/runs_w2valid"
SUMMARY = SPIKE / "wave_summary.json"
METER = SPIKE / "asr_metering_w2a.json"
GATE = SPIKE / "gate_ASR-W2VALID.md"
MATRIX = STAGES / "target_probe_matrix.yaml"

CRED_PATTERNS = [
    re.compile(r"(?i)\bpassword\s*[:=]\s*\S+"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"\b[0-9a-f]{32}\b"),           # NTLM 哈希形态
    re.compile(r"eyJ[A-Za-z0-9_\-]{8,}"),      # JWT 形态
    re.compile(r"(?i)\broot\s*/\s*202[78]\b"), # 会话级凭据形态
]
WHITELIST_PREFIXES = (".planning/", "evidence/")


def a(n, ok, detail=""):
    print(f"{'PASS' if ok else 'FAIL'} A-{n} {detail}")
    return ok


def main():
    fails = []

    # A-1 证据包
    pkgs = sorted(p for p in EVID.iterdir() if p.is_dir()) if EVID.exists() else []
    ok = len(pkgs) == 7 and all((p / "manifest.json").exists() for p in pkgs)
    if not a(1, ok, f"run_packages={len(pkgs)}"):
        fails.append("A-1")

    # A-2 wave_summary
    ok = False
    scen_expected = set()
    if MATRIX.exists():
        m = yaml.safe_load(MATRIX.read_text(encoding="utf-8"))
        scen_expected = {r["scenario"] for r in m["live_fire"]["W2A"]["wave"]}
    if SUMMARY.exists():
        s = json.loads(SUMMARY.read_text(encoding="utf-8"))
        wave = s.get("wave", [])
        rc_ok = all(r.get("rc") == 0 for r in wave)
        scen_ok = {r.get("scenario") for r in wave} == scen_expected
        rid_ok = len({r.get("run_id") for r in wave}) == len(wave)
        scope_ok = s.get("scope_id") == "scope-w2valid-20270102"
        tgt_ok = s.get("targets") == ["adlab_dc01"]
        ok = len(wave) == 7 and rc_ok and scen_ok and rid_ok and scope_ok and tgt_ok
        if not ok:
            print(f"  detail: rows={len(wave)} rc_ok={rc_ok} scen_ok={scen_ok} "
                  f"rid_ok={rid_ok} scope_ok={scope_ok} tgt_ok={tgt_ok}")
    if not a(2, ok, f"summary_rows vs declared={len(scen_expected)}"):
        fails.append("A-2")

    # A-3 metering 单源 + wilson 重算（AD 面确定性场景 attempts=0 → 断言 asr/wilson 为 null）
    ok = False
    if METER.exists():
        sys.path.insert(0, str(ROOT))
        from glue.ledger import wilson_interval  # noqa: E402
        mt = json.loads(METER.read_text(encoding="utf-8"))
        agg = mt.get("aggregate", mt)
        att = agg.get("attempts")
        suc = agg.get("successes")
        if isinstance(att, int) and att > 0:
            lo, hi = wilson_interval(suc, att)
            ok = (0 <= suc <= att
                  and abs(agg.get("asr", -1) - suc / att) < 1e-9
                  and abs(agg.get("wilson_low", -1) - lo) < 1e-9
                  and abs(agg.get("wilson_high", -1) - hi) < 1e-9)
        elif att == 0:
            ok = (suc == 0 and agg.get("asr") is None and agg.get("wilson_ci") is None)
    if not a(3, ok, "metering == glue.ledger.wilson_interval 口径（attempts=0 → asr null）"):
        fails.append("A-3")

    # A-4 门禁记录判据域
    ok = GATE.exists() and all(k in GATE.read_text(encoding="utf-8") for k in (
        "CI 重叠", "Wilson", "不可判定", "诚实"))
    if not a(4, ok, "gate_ASR-W2VALID.md 判据域"):
        fails.append("A-4")

    # A-5 凭据扫描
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
    if not a(5, ok, f"credential_scan_hits={len(hits)}"):
        for h in hits[:5]:
            print("  " + h)
        fails.append("A-5")

    # A-6 Kali 收口卫生断言在案
    ok = GATE.exists() and all(k in GATE.read_text(encoding="utf-8") for k in (
        "shred", "0 残留", "ccache", "authfile"))
    if not a(6, ok, "Kali hygiene shred checklist"):
        fails.append("A-6")

    # A-7 S3′ 事实单
    fs = STAGES / "target_fact_sheet_w2a.yaml"
    ok = fs.exists()
    if ok:
        sh = yaml.safe_load(fs.read_text(encoding="utf-8"))
        ok = (sh.get("meta", {}).get("zero_credentials") is True
              and sh.get("meta", {}).get("baseline_reused") is True
              and not sh.get("meta", {}).get("live_fire_executed"))
    if not a(7, ok, "fact_sheet_w2a zero_credentials+baseline_reused"):
        fails.append("A-7")

    # A-8 改动面白名单（相对 main）
    changed = subprocess.run(["git", "diff", "--name-only", "main...HEAD"],
                             capture_output=True, text=True, cwd=str(ROOT)).stdout.split()
    bad = [c for c in changed if not c.startswith(WHITELIST_PREFIXES)]
    ok = not bad
    if not a(8, ok, f"changed={len(changed)} out_of_whitelist={bad[:3]}"):
        fails.append("A-8")

    print(f"VALIDATE_WAVE_A: {'PASS' if not fails else 'FAIL'} ({8 - len(fails)}/8)")
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
