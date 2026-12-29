#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""night-relay-ops 技能结构自校验（参照 dev-workflow / framework-review 自校验形态）。

退出码 0 = 通过。校验面：
1. 落位：SKILL.md 位于 .planning/skills/night-relay-ops/（bookkeeping 层，非发布面）
2. 结构：SKILL.md 五节齐（何时用/权威输入/验收自测/故障决策表/记录）+ frontmatter name/version
3. 决策表：≥9 数据行，每行 4 列（症状/根因/处置/实测先例），先例列非空
4. preflight：scripts/preflight_check.py 存在且含七项 check_ 函数 + fail-closed 兜底
5. doctor：scripts/doctor_check.py 存在且含三检查函数（v1.5 排障辅助检载体）
6. 发布面零复制：.agents/skills/ 下无本技能（禁复制红线）
7. SSOT 分工：SKILL.md 声明手册为恒量唯一出处（不复制恒量原文的边界声明在位）
8. 记录节：版本演进行含实测提交锚（旧错必失败同源留痕纪律）
"""
from __future__ import annotations

import io
import os
import re
import sys

SKILL_DIRNAME = "night-relay-ops"


def main() -> int:
    here = os.path.dirname(os.path.abspath(__file__))
    skill_dir = os.path.dirname(here)          # .planning/skills/night-relay-ops
    skills_root = os.path.dirname(skill_dir)   # .planning/skills
    repo = os.path.dirname(os.path.dirname(skills_root))
    problems: list[str] = []

    # 1. 落位
    if os.path.basename(skills_root) != "skills" or not skill_dir.endswith(SKILL_DIRNAME):
        problems.append(f"落位违规: 本脚本应位于 .planning/skills/{SKILL_DIRNAME}/scripts/ 下")
    skill_md = os.path.join(skill_dir, "SKILL.md")
    if not os.path.isfile(skill_md):
        problems.append("SKILL.md 缺失")
        print("validate FAIL:"); [print("  -", p) for p in problems]; return 1

    with io.open(skill_md, "r", encoding="utf-8") as f:
        text = f.read()

    # 2. 结构：frontmatter + 四节
    fm = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.S)
    if not fm:
        problems.append("frontmatter 缺失")
    else:
        if not re.search(r"^name:\s*night-relay-ops\s*$", fm.group(1), re.M):
            problems.append("frontmatter name 不是 night-relay-ops")
        if not re.search(r'^version:\s*"\d+\.\d+"', fm.group(1), re.M):
            problems.append("frontmatter version 缺失（需 \"N.N\" 形态）")
        if "description:" not in fm.group(1):
            problems.append("frontmatter description 缺失")
    for heading in ["何时用", "权威输入", "验收自测", "故障模式决策表", "预确认清单操作流", "记录"]:
        if heading not in text:
            problems.append(f"SKILL.md 缺少「{heading}」节")

    # 3. 决策表 ≥9 数据行 × 4 列，先例列非空
    rows = [ln for ln in text.splitlines() if ln.startswith("|") and not ln.startswith("|---")
            and "---" not in ln and not ln.startswith("| 症状") and not ln.startswith("| #")]
    decision_rows = [ln for ln in rows if ln.count("|") >= 5]
    if len(decision_rows) < 9:
        problems.append(f"故障决策表数据行不足 9（现 {len(decision_rows)}）")
    else:
        empty_example = [i for i, ln in enumerate(decision_rows)
                         if ln.split("|")[-2].strip().rstrip("-") == ""]
        if empty_example:
            problems.append(f"决策表第 {empty_example} 行实测先例列为空")

    # 4. preflight 七项 + fail-closed
    pf = os.path.join(here, "preflight_check.py")
    if not os.path.isfile(pf):
        problems.append("scripts/preflight_check.py 缺失")
    else:
        with io.open(pf, "r", encoding="utf-8") as f:
            pftext = f.read()
        for fn in ["check_lock_atomicity", "check_gitignore_isolation", "check_ledger_integrity",
                   "check_closeout_path", "check_fallback_chain", "check_schedule_anchor",
                   "check_prefire_completeness", "check_registry_hygiene"]:
            if f"def {fn}" not in pftext:
                problems.append(f"preflight 缺函数 {fn}")
        if "fail-closed" not in pftext:
            problems.append("preflight 未声明 fail-closed 兜底（自测器异常必须拦截）")

    # 5. doctor 三检查函数（v1.5 排障辅助检载体）
    doc = os.path.join(here, "doctor_check.py")
    if not os.path.isfile(doc):
        problems.append("scripts/doctor_check.py 缺失（v1.5 排障辅助检载体）")
    else:
        with io.open(doc, "r", encoding="utf-8") as f:
            dtext = f.read()
        for fn in ["doctor_next_run_at_slots", "doctor_superseded_scan",
                   "doctor_worktree_hygiene"]:
            if f"def {fn}" not in dtext:
                problems.append(f"doctor 缺函数 {fn}")
        if "import glue" in dtext or "from glue" in dtext:
            problems.append("doctor_check.py 含 glue import（编排层载体禁依赖生产代码）")
        if "fail-closed" not in dtext:
            problems.append("doctor_check.py 未声明 fail-closed 兜底")

    # 5b. 记录节版本演进行含实测提交锚（v1.5 契约）
    if "## 记录" in text:
        rec_seg = text.split("## 记录", 1)[1]
        anchors = ["88fb9cd", "3c4f851", "110bd00", "5047a36", "4b61b98"]
        missing = [a for a in anchors if a not in rec_seg]
        if missing:
            problems.append(f"记录节缺实测提交锚 {missing}（禁凭记忆复述演进史）")

    # 6. 发布面零复制
    release_copy = os.path.join(repo, ".agents", "skills", SKILL_DIRNAME)
    if os.path.isdir(release_copy):
        problems.append("发布面违规: .agents/skills/ 下存在本技能复制体（禁复制红线）")

    # 6. SSOT 分工声明
    if "night-relay-ops.md" not in text or "唯一出处" not in text:
        problems.append("SSOT 分工缺失: SKILL.md 必须声明手册为恒量唯一出处")

    if problems:
        print("validate FAIL:")
        for p in problems:
            print("  -", p)
        return 1
    print("validate OK: 落位/结构(五节含记录)/决策表(9+)/preflight 七函数+fail-closed/"
          "doctor 三检查/记录节提交锚/发布面零复制/SSOT 分工 全过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
