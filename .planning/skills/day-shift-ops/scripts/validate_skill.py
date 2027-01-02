#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""day-shift-ops 技能结构自校验（参照 night-relay-ops 自校验形态 · DESIGN.md J.2）。

退出码 0 = 通过。校验面：
1. 落位：SKILL.md 位于 .planning/skills/day-shift-ops/（bookkeeping 层，非发布面）
2. 结构：frontmatter name/version/description + 八节齐
3. 核心条款：高攻击成功率居首 + L0 红线 + 未决事项推荐格式在位
4. 脚本在位：handoff_gate.py（六检函数）+ day_metrics.py（wilson/l1_metrics/l2_classify）；
   handoff_gate 引用 preflight_check.py（G5 复用声明）
5. SSOT 分工：SKILL.md 声明 night-relay-ops.md 为恒量唯一出处
6. 发布面零复制：.agents/skills/ 下无本技能（禁复制红线）
7. 禁 glue import：本技能脚本零 glue 依赖（编排层工具纪律）
8. 无 §数字.数字 悬空引用形态（lint_arch_refs 坑位防线）
"""
from __future__ import annotations

import io
import os
import re
import sys

SKILL_DIRNAME = "day-shift-ops"


def main() -> int:
    here = os.path.dirname(os.path.abspath(__file__))
    skill_dir = os.path.dirname(here)          # .planning/skills/day-shift-ops
    skills_root = os.path.dirname(skill_dir)   # .planning/skills
    repo = os.path.dirname(os.path.dirname(skills_root))
    problems: list[str] = []

    # 1. 落位
    if os.path.basename(skills_root) != "skills" or not skill_dir.endswith(SKILL_DIRNAME):
        problems.append(f"落位违规: 本脚本应位于 .planning/skills/{SKILL_DIRNAME}/scripts/ 下")
    skill_md = os.path.join(skill_dir, "SKILL.md")
    if not os.path.isfile(skill_md):
        problems.append("SKILL.md 缺失")
        print("validate FAIL:")
        for p in problems:
            print("  -", p)
        return 1

    with io.open(skill_md, "r", encoding="utf-8") as f:
        text = f.read()

    # 2. 结构：frontmatter + 八节
    fm = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.S)
    if not fm:
        problems.append("frontmatter 缺失")
    else:
        if not re.search(r"^name:\s*day-shift-ops\s*$", fm.group(1), re.M):
            problems.append("frontmatter name 不是 day-shift-ops")
        if not re.search(r'^version:\s*"\d+\.\d+"', fm.group(1), re.M):
            problems.append("frontmatter version 缺失（需 \"N.N\" 形态）")
        if "description:" not in fm.group(1):
            problems.append("frontmatter description 缺失")
    for heading in ["何时用", "权威输入", "核心原则", "白天主循环", "交接契约",
                    "数据分析模块", "红线", "自动验证"]:
        if heading not in text:
            problems.append(f"SKILL.md 缺少「{heading}」节")

    # 3. 核心条款
    if "高攻击成功率" not in text:
        problems.append("核心条款缺失: 高攻击成功率居首")
    if "glue/run.py" not in text:
        problems.append("红线缺失: 唯一入口 glue/run.py")
    if "首选推荐" not in text or "revert 路径" not in text:
        problems.append("未决事项推荐格式条款缺失（首选推荐 + revert 路径）")
    # v1.2 对齐契约（ops-improvement-loop 闭环 4 项子集白班侧）
    if "chapters/00 0.4 节" not in text:
        problems.append("缺分层判据规范出处薄指针（chapters/00 0.4 节 · v1.2）")
    if "night_metrics" not in text:
        problems.append("缺夜间 L1 信号口径指针（night_metrics · v1.2）")
    if "排障先例" not in text:
        problems.append("缺排障先例薄指针（夜验决策表单向引用 · v1.2）")
    # 8.4 节交接物验真薄指针（2027-01-02 · 交接七检 G1–G7 零改动）
    if "8.4 节" not in text:
        problems.append("缺纠错回写薄指针（unified-format 8.4 节交接物验真 · 热路径豁免）")
    # 8.5 节确证行薄指针（2027-01-02 · 防虚假反思/纠正/报告 · 七检零改动）
    if "8.5 节" not in text or "确证行" not in text:
        problems.append("缺确证行薄指针（unified-format 8.5 节反虚假闭环 · 热路径豁免）")

    # 4. 脚本在位
    gate = os.path.join(here, "handoff_gate.py")
    met = os.path.join(here, "day_metrics.py")
    if not os.path.isfile(gate):
        problems.append("scripts/handoff_gate.py 缺失")
    else:
        with io.open(gate, "r", encoding="utf-8") as f:
            gtext = f.read()
        for fn in ["g1_current_state", "g2_lock_arbitration", "g3_tree_clean",
                   "g4_queue_and_prefire", "g5_preflight_seven", "g6_anchor_version",
                   "g7_background_cleanup",
                   "classify_residual", "build_queue_skeleton", "run_handoff"]:
            if f"def {fn}" not in gtext:
                problems.append(f"handoff_gate 缺函数 {fn}")
        if '"G7"' not in gtext:
            problems.append("handoff_gate 缺 G7 注册（GATE_ORDER 七检 · v1.3）")
        if "session_ctx" not in gtext:
            problems.append("handoff_gate 缺 session_ctx 参数（G7 后台任务申报契约 · v1.3）")
        if "preflight_check.py" not in text:
            problems.append("SKILL.md 未声明 preflight_check.py 复用（G5 契约）")
        if "fail-closed" not in gtext:
            problems.append("handoff_gate 未声明 fail-closed 兜底")
        # 缺口①②载体（优化方案 2026-12-27 P2）：在飞检测谓词 + append 分支
        if "def in_flight_queue_pending" not in gtext:
            problems.append("handoff_gate 缺在飞检测谓词 in_flight_queue_pending（缺口①）")
        if '"append"' not in gtext:
            problems.append("handoff_gate 缺 append 分支（缺口②分支 B 机械载体）")
        if "禁触台账 status 列" not in gtext and "status 列" not in gtext:
            problems.append("handoff_gate 缺 status 列独占写面红线声明")
    if not os.path.isfile(met):
        problems.append("scripts/day_metrics.py 缺失")
    else:
        with io.open(met, "r", encoding="utf-8") as f:
            mtext = f.read()
        for fn in ["wilson", "l1_metrics", "l2_classify", "night_metrics"]:
            if f"def {fn}" not in mtext:
                problems.append(f"day_metrics 缺函数 {fn}")

    # 5. SSOT 分工声明
    if "night-relay-ops.md" not in text or "唯一出处" not in text:
        problems.append("SSOT 分工缺失: SKILL.md 必须声明手册为恒量唯一出处")

    # 6. 发布面零复制
    release_copy = os.path.join(repo, ".agents", "skills", SKILL_DIRNAME)
    if os.path.isdir(release_copy):
        problems.append("发布面违规: .agents/skills/ 下存在本技能复制体（禁复制红线）")

    # 7. 禁 glue import（编排层工具零 glue 依赖）
    for path, label in ((gate, "handoff_gate.py"), (met, "day_metrics.py")):
        if os.path.isfile(path):
            with io.open(path, "r", encoding="utf-8") as f:
                src = f.read()
            if re.search(r"^\s*(import glue|from glue)", src, re.M):
                problems.append(f"{label} 含 glue import（编排层工具禁依赖生产代码）")

    # 8. 无 §数字.数字 悬空引用形态
    for path, label in ((skill_md, "SKILL.md"), (gate, "handoff_gate.py"),
                        (met, "day_metrics.py")):
        if os.path.isfile(path):
            with io.open(path, "r", encoding="utf-8") as f:
                src = f.read()
            hits = re.findall(r"§\s*\d+\.\d+", src)
            if hits:
                problems.append(f"{label} 含 §数字.数字 引用形态（{len(hits)} 处，"
                                "lint_arch_refs 会判悬空——用「N.N 节」形态）")

    if problems:
        print("validate FAIL:")
        for p in problems:
            print("  -", p)
        return 1
    print("validate OK: 落位/结构(八节)/核心条款(高攻击成功率+L0红线+推荐格式+分层指针+夜指标+排障先例)/"
          "三脚本十一函数含 G7/G5 preflight 复用/SSOT 分工/发布面零复制/零 glue import/无悬空引用 全过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
