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
CONTRACT = REPO / ".planning" / "governance" / "skill-combination-contract.md"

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
        "ops-improvement-loop", "dev-workflow", "assurance-methodology",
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
    agents_text = AGENTS.read_text(encoding="utf-8")
    # 协议副本保持完整白名单枚举行；AGENTS.md 转混合形态后按逐词在位校验
    # （内核摘要的紧凑枚举不再匹配 ENUM_RE 单行正则——2026-12-27 用户拍板）
    proto_text = PROTOCOL.read_text(encoding="utf-8") if PROTOCOL.is_file() else ""
    m = ENUM_RE.search(proto_text)
    if not m:
        problems.append("protocol copy: missing whitelist enum")
    else:
        enum = set(re.findall(r"`([^`]+)`", m.group(0)))
        if enum != whitelist:
            problems.append(f"protocol copy: enum mismatch {sorted(enum ^ whitelist)}")
    for wake in whitelist:
        if f"`{wake}`" not in agents_text:
            problems.append(f"AGENTS.md: wake word missing {wake}")

    reg = SKILL_REGISTRY.read_text(encoding="utf-8") if SKILL_REGISTRY.is_file() else ""
    for stem, wake, _, _, _ in entries:
        line = next((ln for ln in reg.splitlines() if ln.startswith(f"| {stem} |")), "")
        if f"`{wake}`" not in line:
            problems.append(f"registry missing wake word {wake} for {stem}")

    # AGENTS.md 导航指针断言（v8.0 docs-slim）：手写区必须含 wake-words 目录指针
    if "docs/agents/prompts/wake-words/" not in agents_text:
        problems.append("AGENTS.md: missing wake-words directory pointer")

    # 协议载体混合形态断言（2026-12-27 用户拍板）：AGENTS.md 内核摘要 + 指针，
    # 全文唯一出处 = PROTOCOL；三面守恒防漂移（agents_text/proto_text 已在上方读取）
    if PROTOCOL.is_file():
        # ① AGENTS.md 持针：唯一全文出处指针 + 内核四特征
        for token in ("prompt-polishing-protocol.md", "唯一全文出处", "默认路径",
                      "确认后执行", "固化位置"):
            if token not in agents_text:
                problems.append(f"AGENTS.md: protocol core missing token {token}")
        # ② 副本全文性：四条编号条款 + 8 节契约正文特征字串（选正文独有、
        #    不与固化条款描述行重叠的子串，防断言假绿——实弹验证修正）
        for token in ("1. **默认路径**", "2. **例外", "3. **确认后执行**",
                      "4. **固化位置**", "①目标与意图（含隐含需求）",
                      "反例边界 / 负向约束", "唯一全文出处"):
            if token not in proto_text:
                problems.append(f"protocol copy: missing token {token}")
        # ③ 副本不得退化为指针壳（全文条款计数下限）
        proto_lines = len(proto_text.splitlines())
        if proto_lines < 15:
            problems.append(f"protocol copy: degenerated to pointer shell ({proto_lines} lines < 15)")
    else:
        problems.append("protocol copy missing: prompt-polishing-protocol.md")

    # 本地优先 + 外部仅增强断言（2026-12-28 用户拍板）：AGENTS.md 持最小指针 + 契约细则在位
    for token in ("本地优先", "外部技能只是用来增强的", "skill-combination-contract.md"):
        if token not in agents_text:
            problems.append(f"AGENTS.md: local-first skill selection missing token {token}")
    contract_text = CONTRACT.read_text(encoding="utf-8") if CONTRACT.is_file() else ""
    for token in ("当本地技能不足以实现的时候，外部技能只是用来增强的",
                  "本地不足点 + 外部增强用途", "不得替代或绕过本契约四不变量"):
        if token not in contract_text:
            problems.append(f"skill-combination-contract.md: local-first clause missing token {token}")

    # 版本残留拦截（AB-05 · N6 版本涟漪修复 · 基线第 7.2 节 N6/第 3.4 节）：
    # skills frontmatter = 版本唯一出处（F-09c 同口径）；三类版本指针面出现
    # 低于现版的声明即拦（CI 全绿下四例漂移的机械补环；删行/回退双向复放红 =
    # tests/governance/test_wake_words_version_residue.py）。
    def _residue_fm_ver(path: Path) -> str:
        m = re.search(r'^version:\s*"([^"]+)"', path.read_text(encoding="utf-8"), re.M)
        return m.group(1) if m else ""

    def _ver_lt(a: str, b: str) -> bool:
        ta = tuple(int(x) for x in a.split("."))
        tb = tuple(int(x) for x in b.split("."))
        n = max(len(ta), len(tb))
        ta += (0,) * (n - len(ta))
        tb += (0,) * (n - len(tb))
        return ta < tb

    skills_dir = REPO / ".planning" / "skills"
    plan_m = re.search(r"plan: v([0-9.]+)", agents_text)

    # ① unified-format 标题版本 = arch-ssot-governance 技能现版
    uf = skills_dir / "arch-ssot-governance" / "references" / "unified-format.md"
    gov_ver = _residue_fm_ver(skills_dir / "arch-ssot-governance" / "SKILL.md")
    if uf.is_file() and gov_ver:
        m = re.search(r"arch-ssot-governance v([0-9.]+)",
                      uf.read_text(encoding="utf-8").splitlines()[0])
        if not m:
            problems.append("版本残留: unified-format.md 标题缺版本指针")
        elif _ver_lt(m.group(1), gov_ver):
            problems.append(
                f"版本残留: unified-format.md 标题 v{m.group(1)} 低于技能现版 v{gov_ver}")

    # ② AGENTS.md 节标题版本指针 ≥ SSOT plan 现版
    head_m = re.search(r"技能唤醒词入口 · v([0-9.]+)", agents_text)
    if plan_m and head_m and _ver_lt(head_m.group(1), plan_m.group(1)):
        problems.append(
            f"版本残留: AGENTS.md 节标题 v{head_m.group(1)} 低于 SSOT plan v{plan_m.group(1)}")

    # ③ .planning/README.md 架构事实源指针版本 ≥ SSOT plan 现版
    rm = re.search(r"架构事实源.*?plan: v([0-9.]+)", reg, re.S)
    if plan_m and rm and _ver_lt(rm.group(1), plan_m.group(1)):
        problems.append(
            f"版本残留: README 架构事实源 plan v{rm.group(1)} 低于 SSOT plan v{plan_m.group(1)}")

    # ④ 技能正文版本链范围上界 ≥ 自身 frontmatter 现版
    for d in sorted(skills_dir.iterdir()):
        sm = d / "SKILL.md"
        if not sm.is_file():
            continue
        ver = _residue_fm_ver(sm)
        if not ver:
            continue
        for m in re.finditer(r"v(\d+(?:\.\d+)*)–v(\d+(?:\.\d+)*)",
                             sm.read_text(encoding="utf-8")):
            if _ver_lt(m.group(2), ver):
                problems.append(
                    f"版本残留: {d.name}/SKILL.md 版本链上界 v{m.group(2)} 低于现版 v{ver}")

    if problems:
        for p in problems:
            print("FAIL:", p, file=sys.stderr)
        return 1
    print(f"check_wake_words: OK（{len(entries)} skill entries / {len(whitelist)} wake words / 版本残留=0 / pointers+enum+registry consistent）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
