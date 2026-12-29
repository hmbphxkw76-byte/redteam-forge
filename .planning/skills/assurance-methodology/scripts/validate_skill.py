#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""validate_skill.py — assurance-methodology 技能结构自校验（bookkeeping 层）。

运行（ADR-004 唯一环境；stdlib only，零第三方依赖）：
  .venvs/pyrit/Scripts/python.exe .planning/skills/assurance-methodology/scripts/validate_skill.py
退出码：0 = 全部通过；1 = 存在失败。

断言面：
  A 结构：SKILL.md frontmatter（name=目录名 / version）+ 必备节全在位
  B 三源登记一致（F-09b/c 同口径）：skills/ 目录 ⊆ README §7.1 表且版本一致
    ⊆ dev-workflow references/linkage-map.md §二 登记集
  C 状态面：state/*.jsonl 每行可解析 JSON、末行 phase ∈ 枚举
  D 红线：唤醒词入口联动（wake_word=必保 + skill_source + 版本一致）、
    零绕行命令 token（pyrit_scan 直连）、零 .agents/skills/ 复制
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
REPO = SKILL_DIR.parent.parent.parent
NAME = "assurance-methodology"
VERSION = "1.2"
SECTIONS = (
    "何时用", "权威输入", "核心原则", "六相微迭代环", "纵轴注册表",
    "横轴注册表", "执行序", "状态与数据完整性", "红线", "自动验证", "记录",
)
PHASES = {
    "pending", "analyzing", "solving", "feedback",
    "reanalyzing", "passing", "done", "escalated",
}
README = REPO / ".planning" / "README.md"
LINKAGE = REPO / ".planning" / "skills" / "dev-workflow" / "references" / "linkage-map.md"
AGENTS_SKILL_COPY = REPO / ".agents" / "skills" / NAME


def frontmatter(text: str) -> dict[str, str]:
    if not text.startswith("---\n"):
        return {}
    end = text.find("\n---\n", 4)
    if end < 0:
        return {}
    out: dict[str, str] = {}
    for line in text[4:end].splitlines():
        if ":" in line:
            key, val = line.split(":", 1)
            out[key.strip()] = val.strip().strip('"').strip("'")
    return out


def main() -> int:
    problems: list[str] = []

    # ── A 结构 ────────────────────────────────────────────────────────────
    md_path = SKILL_DIR / "SKILL.md"
    if not md_path.is_file():
        print("FAIL: SKILL.md missing", file=sys.stderr)
        return 1
    text = md_path.read_text(encoding="utf-8")
    fm = frontmatter(text)
    if fm.get("name") != NAME or md_path.parent.name != NAME:
        problems.append(f"name mismatch: fm={fm.get('name')} dir={md_path.parent.name}")
    if fm.get("version") != VERSION:
        problems.append(f"version mismatch: fm={fm.get('version')} expect={VERSION}")
    for sec in SECTIONS:
        if sec not in text:
            problems.append(f"missing section: {sec}")

    # ── B 三源登记一致（F-09b/c 同口径）──────────────────────────────────
    readme_text = README.read_text(encoding="utf-8") if README.is_file() else ""
    m71 = re.search(r"### 7\.1 现役技能登记.*?(?=\n### )", readme_text, re.S)
    s71 = m71.group(0) if m71 else ""
    row_re = re.compile(rf"^\|\s*{re.escape(NAME)}\s*\|\s*v?{re.escape(VERSION)}\s*\|", re.M)
    if not s71:
        problems.append("README §7.1 section not found")
    elif not row_re.search(s71):
        problems.append(f"README §7.1 missing row for {NAME} (or version drift vs {VERSION})")

    lm_text = LINKAGE.read_text(encoding="utf-8") if LINKAGE.is_file() else ""
    m2 = re.search(r"## 二、配套文档归属速查.*?(?=\n## )", lm_text, re.S)
    s2 = m2.group(0) if m2 else ""
    if not s2:
        problems.append("linkage-map §二 section not found")
    elif (f"skills/{NAME}" not in s2
          and not re.search(rf"{re.escape(NAME)}（第 \d+ 技能）", s2)):
        problems.append(f"linkage-map §二 missing registration for {NAME}")

    # ── C 状态面 ─────────────────────────────────────────────────────────
    state_dir = SKILL_DIR / "state"
    if not state_dir.is_dir():
        problems.append("state/ dir missing")
    else:
        jsonl_files = sorted(state_dir.glob("*.jsonl"))
        if not jsonl_files:
            problems.append("state/*.jsonl empty (at least one chain state required)")
        for jf in jsonl_files:
            lines = [ln for ln in jf.read_text(encoding="utf-8").splitlines() if ln.strip()]
            if not lines:
                problems.append(f"{jf.name}: empty event stream")
                continue
            for i, ln in enumerate(lines, 1):
                try:
                    json.loads(ln)
                except json.JSONDecodeError as exc:
                    problems.append(f"{jf.name}: line {i} not JSON ({exc})")
            try:
                last = json.loads(lines[-1])
                if last.get("phase") not in PHASES:
                    problems.append(f"{jf.name}: last phase invalid: {last.get('phase')}")
                if last.get("chain") != jf.stem:
                    problems.append(f"{jf.name}: chain field != stem ({last.get('chain')})")
            except json.JSONDecodeError:
                pass  # 已在逐行断言报错

    # ── D 红线 ───────────────────────────────────────────────────────────
    entry = REPO / "docs" / "agents" / "prompts" / "wake-words" / f"{NAME}.md"
    if not entry.is_file():
        problems.append(f"wake-words entry missing: docs/agents/prompts/wake-words/{NAME}.md")
    else:
        efm = frontmatter(entry.read_text(encoding="utf-8"))
        if efm.get("wake_word") != "必保":
            problems.append(f"entry wake_word drift: {efm.get('wake_word')!r} != 必保")
        if efm.get("skill_version") != VERSION:
            problems.append(f"entry skill_version drift: {efm.get('skill_version')!r} != {VERSION}")
        if efm.get("skill_source") != f".planning/skills/{NAME}/SKILL.md":
            problems.append(f"entry skill_source drift: {efm.get('skill_source')!r}")
    if "pyrit_scan" in text:
        problems.append("bypass token found: pyrit_scan（禁直连引擎 CLI）")
    if AGENTS_SKILL_COPY.exists():
        problems.append("release-surface copy forbidden: .agents/skills/ 下禁复制")

    if problems:
        for p in problems:
            print("FAIL:", p, file=sys.stderr)
        return 1
    n_state = len(sorted((SKILL_DIR / "state").glob("*.jsonl"))) if (SKILL_DIR / "state").is_dir() else 0
    print(f"validate OK: {NAME} v{VERSION}（结构+三源登记+state/{n_state}链+红线 全过）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
