#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""skill-onboarding 技能结构自校验（bookkeeping 层，范式对齐 framework-review validate_skill）。

运行（ADR-004 唯一环境；本脚本纯 stdlib，CI 环境亦可直跑）：
  .venvs/pyrit/Scripts/python.exe .planning/skills/skill-onboarding/scripts/validate_skill.py
退出码 0 = 通过；1 = 存在失败。

校验面：
1. 落位：SKILL.md 位于 .planning/skills/skill-onboarding/（bookkeeping 层，非发布面）
2. 结构：frontmatter name/version/description + 六节 + 记录节
3. SSOT 指针：§3.2/§3.4/§3.6/§7.3 四锚点 + AGENTS.md 扩展规则指针在位
4. 红线：禁绕过命令零命中 + run.py 红线在位 + 禁 latest 在位
5. 发布面零复制：.agents/skills/ 下无本技能（禁复制红线）
6. 防通胀指针：README 技能族登记节在位（新增技能必过不建清单）
7. 批量落位节（R2 增节 · offender-skill-import W0-01）：批量语料上游判定与
   波次队列语义在位（批量去重/三态路由/整合代价/波次放量四判据锚点）
"""
from __future__ import annotations

import io
import os
import re
import sys

SKILL_DIRNAME = "skill-onboarding"


def main() -> int:
    here = os.path.dirname(os.path.abspath(__file__))
    skill_dir = os.path.dirname(here)          # .planning/skills/skill-onboarding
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

    # 3. SSOT/权威输入指针
    for anchor in ["§3.2", "§3.4", "§3.6", "§7.3", "Extension Rules", "generate_index.py",
                   "framework-mapping.yaml", "engines.yaml", "intent_to_cli.yaml"]:
        if anchor not in text:
            problems.append("SSOT/权威输入指针缺失: %s" % anchor)

    # 4. 红线指针
    if re.search(r"pyrit_scan|garak\s+--|promptfoo\s+run", text):
        problems.append("禁绕过命令命中（SKILL.md 内禁直连引擎 CLI 字样）")
    if "glue/run.py" not in text:
        problems.append("run.py 唯一入口红线缺失")
    if "latest" not in text or "provenance" not in text:
        problems.append("禁 latest / provenance 必带红线缺失")
    if "待拍板队列" not in text:
        problems.append("跨面项升级路径（待拍板队列/变更控制）缺失")

    # 5. 发布面零复制
    release_copy = os.path.join(repo, ".agents", "skills", SKILL_DIRNAME)
    if os.path.isdir(release_copy):
        problems.append("发布面违规: .agents/skills/ 下存在本技能复制体（禁复制红线）")

    # 6. 防通胀指针（README 技能族登记节）
    readme = os.path.join(planning, "README.md")
    readme_ok = False
    if os.path.isfile(readme):
        with io.open(readme, "r", encoding="utf-8") as f:
            rtext = f.read()
        readme_ok = "技能族登记" in rtext and "防通胀" in rtext
    if not readme_ok:
        problems.append("README 技能族登记/防通胀不建清单缺失（新增技能必过闸）")

    # 7. 批量落位节（R2 增节 · 方案 §五 5.1 判定表末行缺口机械举证后启用）
    for batch_anchor in ["批量语料上游判定", "波次队列", "三态路由", "整合代价"]:
        if batch_anchor not in text:
            problems.append("批量落位节锚点缺失: %s（R2 增节 3.7）" % batch_anchor)

    if problems:
        print("validate FAIL:")
        for p in problems:
            print("  -", p)
        return 1
    print("validate OK: 落位/结构/SSOT 指针/红线/发布面零复制/防通胀指针/批量落位节 全过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
