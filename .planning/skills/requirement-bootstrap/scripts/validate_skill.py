#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""requirement-bootstrap 技能结构自校验（bookkeeping 层，范式对齐 framework-review validate_skill）。

运行（ADR-004 唯一环境；本脚本纯 stdlib，CI 环境亦可直跑）：
  .venvs/pyrit/Scripts/python.exe .planning/skills/requirement-bootstrap/scripts/validate_skill.py
退出码 0 = 通过；1 = 存在失败。

校验面：
1. 落位：SKILL.md 位于 .planning/skills/requirement-bootstrap/（bookkeeping 层，非发布面）
2. 结构：frontmatter name/version/description + 六节 + 记录节
3. 权威输入指针：README 结构 SSOT / CI slug 校验 / cleanup 护栏 / 单写者纪律在位
4. 红线：append-only / 双保险扫描 / slug 与总控同 PR / 禁凭记忆复述先例
5. 发布面零复制：.agents/skills/ 下无本技能（禁复制红线）
6. 现势一致性：execution_status.md 头部 slug 指向的需求（如置位）其总控文件存在
"""
from __future__ import annotations

import io
import os
import re
import sys

SKILL_DIRNAME = "requirement-bootstrap"


def main() -> int:
    here = os.path.dirname(os.path.abspath(__file__))
    skill_dir = os.path.dirname(here)          # .planning/skills/requirement-bootstrap
    skills_root = os.path.dirname(skill_dir)   # .planning/skills
    planning = os.path.dirname(skills_root)    # .planning
    repo = os.path.dirname(planning)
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

    # 2. 结构：frontmatter + 节
    fm = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.S)
    if not fm:
        problems.append("frontmatter 缺失")
    else:
        if not re.search(r"^name:\s*%s\s*$" % SKILL_DIRNAME, fm.group(1), re.M):
            problems.append("frontmatter name 不是 %s" % SKILL_DIRNAME)
        if not re.search(r'^version:\s*"\d+\.\d+"', fm.group(1), re.M):
            problems.append('frontmatter version 缺失（需 "N.N" 形态）')
        if "description:" not in fm.group(1):
            problems.append("frontmatter description 缺失")
    for heading in ["何时用", "权威输入", "核心流程", "红线", "产出落点", "参考与验证脚本", "记录"]:
        if heading not in text:
            problems.append("SKILL.md 缺少「%s」节" % heading)

    # 3. 权威输入指针
    for anchor in ["active_requirement_slug", "automated_execution_master_control.md",
                   "implementation_alignment_prompt_template.md", "cleanup_planning_archive.py",
                   "ci.yml", "README.md", "archive/topics/"]:
        if anchor not in text:
            problems.append("权威输入指针缺失: %s" % anchor)

    # 4. 红线指针
    if "append-only" not in text:
        problems.append("execution_log.jsonl append-only 红线缺失")
    if "引用扫描" not in text or "仅归档不删除" not in text:
        problems.append("归档双保险红线缺失（引用扫描 + 仅归档不删除）")
    if "同 PR" not in text:
        problems.append("slug 置位与总控同 PR 红线缺失")
    if "凭记忆复述" not in text:
        problems.append("禁凭记忆复述先例红线缺失")
    if "docs/architecture/" not in text:
        problems.append("SSOT 边界红线（禁写 docs/architecture/）缺失")

    # 5. 发布面零复制
    release_copy = os.path.join(repo, ".agents", "skills", SKILL_DIRNAME)
    if os.path.isdir(release_copy):
        problems.append("发布面违规: .agents/skills/ 下存在本技能复制体（禁复制红线）")

    # 6. 现势一致性：active slug（如置位）其总控文件存在（与 CI fail-closed 同口径）
    status_md = os.path.join(planning, "execution_status.md")
    if os.path.isfile(status_md):
        with io.open(status_md, "r", encoding="utf-8") as f:
            head = f.read(2048)
        m = re.search(r"^active_requirement_slug:\s*(\S+)\s*$", head, re.M)
        if m:
            slug = m.group(1)
            mc = os.path.join(planning, "requirements", slug, "automated_execution_master_control.md")
            if not os.path.isfile(mc):
                problems.append("现势不一致: active_requirement_slug=%s 总控文件缺失（CI fail-closed 同口径）" % slug)

    if problems:
        print("validate FAIL:")
        for p in problems:
            print("  -", p)
        return 1
    print("validate OK: 落位/结构/权威输入指针/红线/发布面零复制/现势一致性 全过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
