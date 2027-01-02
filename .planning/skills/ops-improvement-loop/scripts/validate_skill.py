"""ops-improvement-loop 结构自校验（技能载体完整性 fail-closed）。"""

from __future__ import annotations

import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main() -> int:
    problems: list[str] = []
    skill_root = os.path.dirname(HERE)
    sk = os.path.join(skill_root, "SKILL.md")

    # 1. 落位：必须在 .planning/skills/ 且不在发布面
    norm = skill_root.replace("\\", "/")
    if "/.planning/skills/ops-improvement-loop" not in norm:
        problems.append(f"落位错误: {skill_root}")
    repo_root = skill_root.split("/.planning/")[0]
    if os.path.isdir(os.path.join(repo_root, ".agents", "skills",
                                  "ops-improvement-loop")):
        problems.append("禁发布面复制：.agents/skills/ 出现本技能")

    # 2. 结构：frontmatter + 七相 + 分级表 + 决策表
    with io.open(sk, "r", encoding="utf-8") as f:
        text = f.read()
    fm = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.S)
    if not fm:
        problems.append("frontmatter 缺失")
    else:
        if not re.search(r'^name:\s*ops-improvement-loop\s*$', fm.group(1), re.M):
            problems.append("frontmatter name 不符")
        if not re.search(r'^version:\s*"\d+\.\d+"', fm.group(1), re.M):
            problems.append("frontmatter version 缺失")
    for heading in ["何时用", "七相闭环", "载体分级", "终态机械化核验",
                    "故障模式决策表"]:
        if heading not in text:
            problems.append(f"SKILL.md 缺「{heading}」节")
    for phase in ["P0", "P1", "P2", "P3", "P4", "P5", "P6"]:
        if phase not in text:
            problems.append(f"七相缺 {phase}")

    # P6 旧错必失败硬判据在位（L2 · 决策 177）：防判据被删后静默降级回 L1
    if "旧错必失败" not in text:
        problems.append("P6 缺「旧错必失败」L2 硬判据（决策 177）")

    # 8.4 节纠错回写载体指针在位（2027-01-02 · L2 轻量 · 防并发丢失）
    if "8.4 节" not in text:
        problems.append("SKILL.md 缺 unified-format 8.4 节纠错回写薄指针（决策 177 旧错必失败守卫）")

    # 8.5 节确证行载体指针在位（2027-01-02 · L2 轻量 · 防虚假反思/纠正/报告）
    if "8.5 节" not in text or "确证行" not in text:
        problems.append("SKILL.md 缺 unified-format 8.5 节确证行薄指针（反虚假闭环 · 决策 177 守卫）")

    # 3. 决策表 ≥7 数据行，先例列非空
    rows = [ln for ln in text.splitlines()
            if ln.startswith("|") and "---" not in ln
            and not ln.startswith("| 症状")]
    decision_rows = [ln for ln in rows if ln.count("|") >= 5]
    if len(decision_rows) < 7:
        problems.append(f"决策表数据行不足 7（现 {len(decision_rows)}）")
    else:
        empty = [i for i, ln in enumerate(decision_rows)
                 if ln.split("|")[-2].strip() == ""]
        if empty:
            problems.append(f"决策表第 {empty} 行实测先例列为空")

    # 4. 终态脚本五组判据函数在位 + fail-closed 声明
    ts = os.path.join(HERE, "terminal_state_check.py")
    if not os.path.isfile(ts):
        problems.append("scripts/terminal_state_check.py 缺失")
    else:
        with io.open(ts, "r", encoding="utf-8") as f:
            ttext = f.read()
        for fn in ["check_local_remote", "check_porcelain", "check_worktree",
                   "check_stray_branches", "check_expectations"]:
            if f"def {fn}" not in ttext:
                problems.append(f"terminal_state 缺函数 {fn}")
        if "fail-closed" not in ttext:
            problems.append("terminal_state 未声明 fail-closed")

    if problems:
        print("validate FAIL:")
        for p in problems:
            print(" -", p)
        return 1
    print("validate OK: 落位/结构(七相+分级表)/决策表(7+)/终态脚本五函数+fail-closed/发布面零复制 全过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
