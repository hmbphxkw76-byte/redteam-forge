#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""技能唤醒词入口全文机械校验（单一出处 / 触发词唯一 / 枚举一致）。

用法：python scripts/check_wake_words.py
退出码 0 = 全过；非零 = 漂移，禁止合入。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
WAKE_DIR = REPO / "docs" / "agents" / "prompts" / "wake-words"
AGENTS = REPO / "AGENTS.md"
PROTOCOL = WAKE_DIR / "prompt-polishing-protocol.md"
SKILL_REGISTRY = REPO / ".planning" / "README.md"

CORE_WAKE_WORD = "必清"
DEPRECATED = {
    "必研", "必设", "必落", "同清", "全跑", "必审", "必治", "必解",
    "仓库同清", "仓库同步清理", "repo-sync-clean",
    "规范落地", "/spec-pipeline", "提示词审计", "/prompt-audit", "prompt audit",
}
REQUIRED_SECTIONS = ("命中即执行", "内嵌确认点", "禁止事项", "跨 IDE 使用")
ENUM_RE = re.compile(r"白名单唤醒词指令（`必清`[^）]*）")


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
    if not WAKE_DIR.is_dir():
        print("FAIL: wake-words dir missing", file=sys.stderr)
        return 1

    entries: list[tuple[str, str, list[str], str, str]] = []
    for path in sorted(WAKE_DIR.glob("*.md")):
        if path.name == "prompt-polishing-protocol.md":
            continue
        text = path.read_text(encoding="utf-8")
        fm = frontmatter(text)
        wake = fm.get("wake_word", "")
        source = fm.get("skill_source", "")
        version = fm.get("skill_version", "")
        aliases = [a.strip().strip('"') for a in fm.get("aliases", "").strip("[]").split(",") if a.strip()]
        if not wake:
            problems.append(f"{path.name}: missing wake_word")
        if not source:
            problems.append(f"{path.name}: missing skill_source")
        if not version:
            problems.append(f"{path.name}: missing skill_version")
        for sec in REQUIRED_SECTIONS:
            if sec not in text:
                problems.append(f"{path.name}: missing section {sec}")
        src = REPO / source if source else None
        if src is None or not src.is_file():
            problems.append(f"{path.name}: skill_source not found: {source}")
        else:
            src_fm = frontmatter(src.read_text(encoding="utf-8"))
            if src_fm.get("name") != path.stem:
                problems.append(f"{path.name}: skill name mismatch {src_fm.get('name')}")
            if src_fm.get("version") != version:
                problems.append(f"{path.name}: skill version mismatch {src_fm.get('version')} != {version}")
        entries.append((path.stem, wake, aliases, source, version))

    expected_skills = {
        "day-shift-ops", "night-relay-ops", "arch-ssot-governance",
        "ops-improvement-loop", "dev-workflow",
    }
    actual_skills = {e[0] for e in entries}
    if actual_skills != expected_skills:
        problems.append(f"skill set mismatch: {sorted(actual_skills ^ expected_skills)}")

    all_triggers: dict[str, str] = {CORE_WAKE_WORD: "core"}
    for stem, wake, aliases, _, _ in entries:
        for token in [wake, *aliases]:
            if not token:
                continue
            if token in all_triggers:
                problems.append(f"duplicate trigger {token}: {all_triggers[token]} vs {stem}")
            else:
                all_triggers[token] = stem
            if token in DEPRECATED:
                problems.append(f"deprecated trigger reused: {token} ({stem})")

    whitelist = {e[1] for e in entries} | {CORE_WAKE_WORD}
    for label, path in (("AGENTS.md", AGENTS), ("protocol copy", PROTOCOL)):
        text = path.read_text(encoding="utf-8")
        m = ENUM_RE.search(text)
        if not m:
            problems.append(f"{label}: missing whitelist enum")
            continue
        enum = set(re.findall(r"`([^`]+)`", m.group(0)))
        if enum != whitelist:
            problems.append(f"{label}: enum mismatch {sorted(enum ^ whitelist)}")

    reg = SKILL_REGISTRY.read_text(encoding="utf-8") if SKILL_REGISTRY.is_file() else ""
    for stem, wake, _, _, _ in entries:
        line = next((ln for ln in reg.splitlines() if ln.startswith(f"| {stem} |")), "")
        if f"`{wake}`" not in line:
            problems.append(f"registry missing wake word {wake} for {stem}")

    # AGENTS.md 导航指针断言（v8.0 docs-slim）：手写区必须含 wake-words 目录指针
    agents_text = AGENTS.read_text(encoding="utf-8")
    if "docs/agents/prompts/wake-words/" not in agents_text:
        problems.append("AGENTS.md: missing wake-words directory pointer")

    if problems:
        for p in problems:
            print("FAIL:", p, file=sys.stderr)
        return 1
    print(f"check_wake_words: OK（{len(entries)} skill entries / {len(whitelist)} wake words / pointers+enum+registry consistent）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
