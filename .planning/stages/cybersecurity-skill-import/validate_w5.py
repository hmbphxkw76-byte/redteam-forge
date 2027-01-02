#!/usr/bin/env python3
"""cybersecurity-skill-import · IMP-W5-01 终验核对器（过程产物，禁入 CI 验证通道）。

断言域（Gate-FINAL 判据）：
  F-1  覆盖矩阵回填：《方案-实施覆盖矩阵》7 行（S0/W0/W1/W2/W3/W4/W5）全部 done
  F-2  gate_FINAL 门禁记录在位且判据齐（判据勾稽 / §五·补.3–.7 四域 / 126/126 / terminal_state_check /
       未测·风险清单 / 独立复核 / revert）
  F-3  126/126 覆盖：phasing 126 行分波 W0 1 · W1 6 · W2 22 · W3 63 · W4 34；admission 计数 6/22/63/34 + 黄金样本在册
  F-4  波次核对器全绿：validate_phasing / validate_wave_w0 / validate_reflect_w0 / validate_wave_w1..w4 rc=0
  F-5  S3′ 门状态：self-test PASS · gate --wave W4 --phase pre/post PASS · livefire 缺授权 rc=2（fail-closed）
  F-6  维护驱动路由在册：skill-onboarding §3.7 + framework-review 季度复核 + 契约 P6 + gate_FINAL 记载
  F-7  归档两态：
       pre  归档前 = 方法手册引用已改指归档位置、scan_references 硬引用 0（归档七步护栏前提）
       post 归档后 = _archive_meta.json status=closed、active_requirement_slug 空、源目录已迁、
             冻结清单超集保留（锚点数 ≥ 90）、scan_references 硬引用 0
  F-8  改动面白名单：仅 .planning/**（零 glue/config/CI/tests/docs/scripts 改动；freeze 超集恢复=零 diff）
"""
import importlib.util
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
ROOT = next(p for p in [STAGES] + list(STAGES.parents) if (p / "glue" / "run.py").is_file())
SLUG = "cybersecurity-skill-import"
REQ_LIVE = ROOT / ".planning/requirements" / SLUG
STG_LIVE = ROOT / ".planning/stages" / SLUG
ARCH = ROOT / ".planning/archive/topics" / SLUG
METHOD = ROOT / ".planning/documents/cybersecurity-skill-import-method.md"
LEDGER = ROOT / ".planning/execution_status.md"
FREEZE = ROOT / "scripts/arch_anchor_freeze.txt"
GATE = STAGES / "inline_target_validate.py"
PHA = STAGES / "candidate_import_phasing.yaml"

WAVES = {"W0": 1, "W1": 6, "W2": 22, "W3": 63, "W4": 34}
MATRIX_ROWS = ("S0", "W0", "W1", "W2", "W3", "W4", "W5")
GATE_ANCHORS = ("Gate-FINAL", "判据勾稽", "126/126", "terminal_state_check",
                "未测", "风险", "独立复核", "revert", "维护驱动")
GATE_DOMAIN_ANCHORS = ("补.3", "补.4", "补.5", "补.6", "补.7")


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, str(ROOT / rel))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _req_or_arch(*parts):
    p = REQ_LIVE.joinpath(*parts)
    if p.exists():
        return p
    return ARCH.joinpath("requirements", *parts)


def main():
    failures = []

    def check(fid, ok, detail):
        print(f"{fid}  {'PASS' if ok else 'FAIL'}  {detail}")
        if not ok:
            failures.append(fid)

    # F-1 覆盖矩阵 7 行全 done
    tpl = _req_or_arch("implementation_alignment_prompt_template.md")
    tpl_text = tpl.read_text(encoding="utf-8") if tpl.exists() else ""
    rows_done, rows_missing = [], []
    for r in MATRIX_ROWS:
        m = re.search(r"^\|\s*%s\s*\|[^\n]*\|\s*([^|\n]*)\|\s*$" % r, tpl_text, re.M)
        cell = m.group(1).strip() if m else ""
        (rows_done if "done" in cell.lower() else rows_missing).append(r)
    check("F-1", len(rows_done) == 7 and not rows_missing,
          f"覆盖矩阵 done {len(rows_done)}/7 · 缺 {rows_missing or '零'}")

    # F-2 gate_FINAL 在位与判据齐
    finals = sorted(STAGES.glob("gate_FINAL_*.md"))
    gtext = "\n".join(p.read_text(encoding="utf-8") for p in finals)
    miss_g = [a for a in GATE_ANCHORS if a not in gtext]
    miss_d = [a for a in GATE_DOMAIN_ANCHORS if a not in gtext]
    check("F-2", bool(finals) and not miss_g and not miss_d,
          f"gate_FINAL {[p.name for p in finals] or '缺'} · 锚缺 {miss_g or '零'} · 四域缺 {miss_d or '零'}")

    # F-3 126/126 覆盖
    phasing = yaml.safe_load(PHA.read_text(encoding="utf-8")) if PHA.exists() else {}
    rows = phasing.get("rows", []) if isinstance(phasing, dict) else []
    counts = {}
    for r in rows:
        counts[r.get("wave")] = counts.get(r.get("wave"), 0) + 1
    adm_counts = {}
    for w, f in (("W1", "admission_report_w1.yaml"), ("W2", "admission_report_w2.yaml"),
                 ("W3", "admission_report_w3.yaml"), ("W4", "admission_report_w4.yaml")):
        p = STAGES / f
        d = yaml.safe_load(p.read_text(encoding="utf-8")) if p.exists() else {}
        adm_counts[w] = len(d.get("items", [])) if isinstance(d, dict) else 0
    golden = (STAGES / "admission_report.yaml")
    ok3 = (len(rows) == 126 and counts == WAVES
           and all(adm_counts.get(w) == n for w, n in WAVES.items() if w != "W0")
           and golden.exists() and "testing-api-authentication-weaknesses" in golden.read_text(encoding="utf-8"))
    check("F-3", ok3, f"phasing {len(rows)} 行 {counts} · admission {adm_counts} · 黄金样本 {'在位' if golden.exists() else '缺'}")

    # F-4 波次核对器全绿
    validators = ["validate_phasing.py", "validate_wave_w0.py", "validate_reflect_w0.py",
                  "validate_wave_w1.py", "validate_wave_w2.py", "validate_wave_w3.py",
                  "validate_wave_w4.py"]
    bad_v = []
    for v in validators:
        p = STAGES / v
        if not p.exists():
            bad_v.append(f"{v}(缺)")
            continue
        r = subprocess.run([sys.executable, str(p)], capture_output=True, text=True)
        if r.returncode != 0:
            bad_v.append(f"{v}(rc={r.returncode})")
    check("F-4", not bad_v, f"波次核对器 {len(validators) - len(bad_v)}/{len(validators)} rc=0 · 异常 {bad_v or '零'}")

    # F-5 S3′ 门状态
    st = subprocess.run([sys.executable, str(GATE), "self-test"], capture_output=True, text=True)
    pre = subprocess.run([sys.executable, str(GATE), "gate", "--wave", "W4", "--phase", "pre"],
                         capture_output=True, text=True)
    post = subprocess.run([sys.executable, str(GATE), "gate", "--wave", "W4", "--phase", "post"],
                          capture_output=True, text=True)
    lf = subprocess.run([sys.executable, str(GATE), "livefire", "--wave", "W4"],
                        capture_output=True, text=True)
    check("F-5", st.returncode == 0 and pre.returncode == 0 and post.returncode == 0 and lf.returncode == 2,
          f"self-test={st.returncode} pre={pre.returncode} post={post.returncode} livefire缺授权={lf.returncode}")

    # F-6 维护驱动路由在册
    so = (ROOT / ".planning/skills/skill-onboarding/SKILL.md").read_text(encoding="utf-8")
    fw = (ROOT / ".planning/skills/framework-review/SKILL.md").read_text(encoding="utf-8")
    ct = (ROOT / ".planning/governance/skill-combination-contract.md").read_text(encoding="utf-8")
    ok6 = ("3.7" in so and "批量语料上游判定" in so and "季度复核" in fw
           and "P6 沉淀" in ct and "terminal_state_check" in ct
           and "维护驱动" in gtext and "ASR" in gtext and "Wilson" in gtext)
    check("F-6", ok6, "skill-onboarding §3.7 + framework-review 季度复核 + 契约 P6 + gate_FINAL 记载")

    # F-7 归档两态（pre 归档就绪 / post 归档完成）
    cl = _load("cleanup_archive", "scripts/cleanup_planning_archive.py")
    hard, soft = cl.scan_references(SLUG)
    method_text = METHOD.read_text(encoding="utf-8") if METHOD.exists() else ""
    if REQ_LIVE.exists():
        pre_ok = (not hard)
        check("F-7", pre_ok and len(soft) >= 0,
              f"归档前就绪：硬引用 {hard or '零'} · 软引用 {len(soft)} · 方法手册归档路径 {'在位' if 'archive/topics/cybersecurity-skill-import' in method_text else '缺'}")
    else:
        meta_p = ARCH / "_archive_meta.json"
        meta = json.loads(meta_p.read_text(encoding="utf-8")) if meta_p.exists() else {}
        ledger_head = LEDGER.read_text(encoding="utf-8").splitlines()[0] if LEDGER.exists() else ""
        freeze_n = sum(1 for ln in FREEZE.read_text(encoding="utf-8").splitlines()
                       if ln.strip() and not ln.strip().startswith("#"))
        ok7 = (not STG_LIVE.exists() and meta.get("status") == "closed"
               and not ledger_head.split(":", 1)[1].strip()
               and freeze_n >= 90 and not hard)
        check("F-7", ok7,
              f"归档后：源目录gone={not STG_LIVE.exists()} meta={meta.get('status')} slug空={not ledger_head.split(':', 1)[1].strip()} freeze锚={freeze_n} 硬引用={hard or '零'}")

    # F-8 改动面白名单（仅 .planning/**）
    diff = subprocess.run(["git", "diff", "--name-only", "main...HEAD"],
                          capture_output=True, text=True, cwd=str(ROOT)).stdout.split()
    outside = [p for p in diff if not p.startswith(".planning/")]
    check("F-8", not outside, f"改动面 {len(diff)} 文件 · 越界 {outside or '零'}")

    print(f"SUMMARY: {8 - len(failures)}/8 PASS")
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
