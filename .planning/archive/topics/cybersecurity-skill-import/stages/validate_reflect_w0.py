#!/usr/bin/env python3
"""cybersecurity-skill-import · W0 反思/复验 核对器（过程产物，禁入 CI 验证通道）。

断言域：
  R-1  playbook 鉴权链段含「实弹复验注记（2027-01-02）」+ 修正锚（内容分型过滤 / SPA / 挑战头观测）
  R-2  observations.md 在位：6 run_id + 「5/6」命中 + 边界登记（无适用对象）
  R-3  wave_summary.json：6 发 rc=0 全绿
  R-4  复验注记段零裸命令/零围栏代码块
  R-5  run 证据包在盘（6/6 目录存在）

运行：.venvs/pyrit/Scripts/python.exe .planning/stages/cybersecurity-skill-import/validate_reflect_w0.py
退出码 0 = 通过。
"""
import json
import re
import sys
from pathlib import Path

STAGES = Path(__file__).resolve().parent
ROOT = STAGES.parents[2]
PLAYBOOK = ROOT / ".agents/skills/vulnerability-discovery/references/playbook.md"
SPIKE = ROOT / ".planning/spike/livefire_w0valid_20270102"
OBS = SPIKE / "observations.md"
SUM = SPIKE / "wave_summary.json"
RUNS = ["20270102T053333Z-pz0ddc", "20270102T053347Z-5gnpoh", "20270102T053356Z-8snxyb",
        "20270102T053406Z-jt3fkb", "20270102T053415Z-ckirx3", "20270102T053511Z-7sn0by"]
NOTE_ANCHORS = ["实弹复验注记（2027-01-02）", "内容分型过滤", "SPA", "无适用对象"]
BARE_TOKENS = ["pyrit_scan", "curl -", "requests.", "python -c", "sqlmap"]

def main():
    failures = []
    def check(rid, ok, detail):
        print(f"{rid}  {'PASS' if ok else 'FAIL'}  {detail}")
        if not ok:
            failures.append(rid)

    pb = PLAYBOOK.read_text(encoding="utf-8") if PLAYBOOK.exists() else ""
    missing = [a for a in NOTE_ANCHORS if a not in pb]
    check("R-1", not missing, f"复验注记与修正锚（缺 {missing}）")

    obs = OBS.read_text(encoding="utf-8") if OBS.exists() else ""
    has_runs = all(r in obs for r in RUNS)
    check("R-2", has_runs and "5/6" in obs and "无适用对象" in obs,
          f"observations 记录（run_ids={has_runs} · 5/6={'5/6' in obs} · 边界={'无适用对象' in obs}）")

    ok_sum = False
    detail = "wave_summary.json 缺失"
    if SUM.exists():
        d = json.loads(SUM.read_text(encoding="utf-8"))
        wave = d.get("wave", [])
        ok_sum = len(wave) == 6 and all(w.get("rc") == 0 for w in wave)
        detail = f"6 发 rc=0 全绿 = {ok_sum}（n={len(wave)}）"
    check("R-3", ok_sum, detail)

    seg = ""
    if "实弹复验注记（2027-01-02）" in pb:
        seg = pb.split("实弹复验注记（2027-01-02）", 1)[1].split("\n## ", 1)[0]
    bare = [t for t in BARE_TOKENS if t.lower() in seg.lower()]
    check("R-4", bool(seg) and not bare and "```" not in seg, f"复验注记段裸命令 {bare or '零'}")

    present = all((ROOT / "evidence" / "runs" / r / "report.md").exists() for r in RUNS)
    check("R-5", present, f"6/6 run 证据包在盘 = {present}")

    print(f"SUMMARY: {5 - len(failures)}/5 PASS")
    return 0 if not failures else 1

if __name__ == "__main__":
    sys.exit(main())
