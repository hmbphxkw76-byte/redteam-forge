#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""roe-authoring 技能结构自校验（bookkeeping 层，范式对齐 requirement-bootstrap validate_skill）。

运行（ADR-004 唯一环境；本脚本纯 stdlib，CI 环境亦可直跑）：
  .venvs/pyrit/Scripts/python.exe .planning/skills/roe-authoring/scripts/validate_skill.py
退出码 0 = 通过；1 = 存在失败。

校验面：
1. 落位：SKILL.md 位于 .planning/skills/roe-authoring/（bookkeeping 层，非发布面）
2. 结构：frontmatter name/version/description + 六节 + 记录节
3. 权威输入指针：ROE 设计 v1.3 / ROE-M 基线 / ROE-I 模板 / 机检脚本 roe_check.py / 编排契约
4. 红线：fail-closed / 沉默 ≠ 许可 / 语义逐字保真 / 禁绕过 run.py / T3 ⊇ 基线 / 凭据纪律
5. 发布面零复制：.agents/skills/ 下无本技能（禁复制红线）
6. 载体一致性：roe_check.py + tests/test_roe_authoring.py 在位；规格文档版本头在位
"""
from __future__ import annotations

import io
import os
import re
import sys

SKILL_DIRNAME = "roe-authoring"


def main() -> int:
    here = os.path.dirname(os.path.abspath(__file__))
    skill_dir = os.path.dirname(here)          # .planning/skills/roe-authoring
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
    for anchor in ["roe-design-v0.1.md", "roe-master.md", "roe-instance-template.md",
                   "roe_check.py", "skill-combination-contract.md",
                   "docs/architecture/INDEX.md", "tests/test_roe_authoring.py",
                   "glue/run.py"]:
        if anchor not in text:
            problems.append("权威输入指针缺失: %s" % anchor)

    # 4. 红线指针
    for anchor in ["fail-closed", "沉默 ≠ 许可", "逐字保真", "不入库不入证据",
                   "只能更严不能更松", "append-only"]:
        if anchor not in text:
            problems.append("红线指针缺失: %s" % anchor)
    if re.search(r"python -m glue\.engines|pyrit_scan\b", text.replace("不经 run.py 直连", "")):
        problems.append("禁绕行红线: SKILL.md 出现直连引擎 CLI 命令形态")

    # 5. 发布面零复制
    release_copy = os.path.join(repo, ".agents", "skills", SKILL_DIRNAME)
    if os.path.isdir(release_copy):
        problems.append("发布面违规: .agents/skills/ 下存在本技能复制体（禁复制红线）")

    # 6. 载体一致性
    for rel in [os.path.join(skill_dir, "scripts", "roe_check.py"),
                os.path.join(repo, "tests", "test_roe_authoring.py"),
                os.path.join(planning, "governance", "roe-design-v0.1.md"),
                os.path.join(planning, "governance", "roe-master.md"),
                os.path.join(planning, "governance", "roe-instance-template.md")]:
        if not os.path.isfile(rel):
            problems.append("载体缺失: %s" % os.path.relpath(rel, repo))
    design_path = os.path.join(planning, "governance", "roe-design-v0.1.md")
    if os.path.isfile(design_path):
        with io.open(design_path, "r", encoding="utf-8") as f:
            head = f.read(4096)
        if "version: 1.3" not in head:
            problems.append("规格现势不一致: roe-design-v0.1.md 头部非 v1.3（升版须同步本技能引用）")

    if problems:
        print("validate FAIL:")
        for p in problems:
            print("  -", p)
        return 1
    print("validate OK: 落位/结构/权威输入指针/红线/发布面零复制/载体一致性 全过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
