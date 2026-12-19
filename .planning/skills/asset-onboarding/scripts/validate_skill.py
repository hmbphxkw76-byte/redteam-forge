#!/usr/bin/env python3
"""validate_skill.py — asset-onboarding 技能结构自校验（bookkeeping 层）。"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
REPO = Path(__file__).resolve().parents[4]
SKILL_MD = SKILL_DIR / "SKILL.md"
REQUIRED = [
    "## 一、何时用", "## 二、权威输入", "## 三、核心流程",
    "## 四、红线", "## 五、产出落点", "## 六、参考与验证脚本", "## 记录",
]


def main() -> int:
    text = SKILL_MD.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---", text, re.DOTALL)
    fm = m.group(1) if m else ""
    desc_m = re.search(r"description:\s*(.+)", fm)
    desc = desc_m.group(1).strip() if desc_m else ""
    refs = sorted(p.name for p in (SKILL_DIR / "references").glob("*.md"))
    banned = re.findall(r"pyrit_scan|garak\s+--|promptfoo\s+run", text)
    checks = [
        ("F-01", f"name: {SKILL_DIR.name}" in fm and "version:" in fm and bool(desc), "frontmatter name/version/description"),
        ("F-02", 0 < len(desc) <= 200 and ("使用" in desc or "何时" in desc), f"description len={len(desc)}"),
        ("F-03", all(s in text for s in REQUIRED), "required sections"),
        ("F-04", text.count("完成判据") >= 4, f"完成判据数={text.count('完成判据')}"),
        ("F-05", bool(refs) and all(r in text for r in refs), f"references={refs}"),
        ("S-01", len(text.splitlines()) <= 120, f"lines={len(text.splitlines())}"),
        ("S-02", not banned, f"direct_cli={banned}"),
        ("S-03", "glue/run.py" in text, "run.py red line"),
        ("S-04", not (REPO / ".agents" / "skills" / SKILL_DIR.name).exists(), "not copied to .agents/skills"),
        ("S-05", "方案" in text and "总控" in text, "authority refs"),
        ("S-06", any(k in text for k in ("需求 slug", "多需求", "slug")), "output placement rule"),
    ]
    passed = 0
    for cid, ok, detail in checks:
        print(f"{cid} {'PASS' if ok else 'FAIL'}  {detail}")
        passed += int(bool(ok))
    print(f"\nSUMMARY: {passed}/{len(checks)} PASS")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
