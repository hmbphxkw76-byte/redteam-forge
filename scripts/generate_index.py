#!/usr/bin/env python3
"""generate_index.py — AGENTS.md generated asset index (plan §6.1 / V2).

Scans the asset directories declared in the AGENTS.md Asset Index block
(.agents/skills/, agents/, commands/, rules/, plus glue/ and config/ once
they exist in later stages) and regenerates the block between
``<!-- generated:start -->`` and ``<!-- generated:end -->``.

Usage:
  python scripts/generate_index.py --write   # regenerate and backfill AGENTS.md
  python scripts/generate_index.py --check   # verify generated block matches
                                             # the tree; exit 1 on mismatch (V2)
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
AGENTS_MD = REPO / "AGENTS.md"

START = "<!-- generated:start -->"
END = "<!-- generated:end -->"

# surface_type -> execution strategy label (plan §3.2 D6 matrix default)
DEFAULT_STRATEGY = {
    "llm_api": "Path A",
    "agent_framework": "Path A multi-turn",
    "mcp_server": "spike-pending",
    "network_infra": "Path B system / manual (per skill)",
}


def parse_frontmatter(text: str) -> dict:
    fm = {}
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            for line in text[3:end].splitlines():
                if ":" in line and not line.startswith("#"):
                    key, _, val = line.partition(":")
                    fm[key.strip()] = val.strip().strip('"')
    return fm


_IGNORER = None

def _is_gitignored(path: Path) -> bool:
    """判断文件是否被 .gitignore 忽略（本地工作区资产不入库，不该出现在索引）。
    R2GE2-01 引入 *.local.yaml / scope_keys.env 后，01 证据已把索引计入此类文件
    造成的偏差收口归本脚本（R2GE2-02 修正）。惰性构建检查器，失败则视为未忽略。"""
    global _IGNORER
    if _IGNORER is None:
        try:
            import subprocess as _sp
            res = _sp.run(["git", "ls-files", "-o", "--ignored", "--exclude-standard",
                           "--directory"],
                          cwd=str(REPO), capture_output=True, text=True, timeout=30)
            ignored = set(res.stdout.splitlines()) if res.returncode == 0 else set()
            _IGNORER = lambda p: p.relative_to(REPO).as_posix() in ignored  # noqa: E731
        except Exception:  # noqa: BLE001 - git 不可用时不阻塞索引生成
            _IGNORER = lambda p: False
    return _IGNORER(path)


def skill_strategy(fm: dict) -> str:
    """Execution strategy label: explicit execution field wins (§3.2),
    otherwise derive from surface_type via the D6 matrix default."""
    exec_field = fm.get("execution")
    if exec_field:
        return {
            "manual": "manual (manual execution, evidence manually attached)",
            "path-b-system": "Path B system engine (Stage E wiring)",
            "path-b-harness": "Path B harness (Stage E registration)",
            "spike-pending": "pending spike (D6)",
            "path-a": "Path A",
        }.get(exec_field, exec_field)
    return DEFAULT_STRATEGY.get(fm.get("surface_type", ""), "per §3.2")


def scan_assets() -> str:
    lines: list[str] = []

    skills_dir = REPO / ".agents" / "skills"
    if skills_dir.is_dir():
        lines.append(f"### .agents/skills/ ({len(list(skills_dir.iterdir()))})")
        for d in sorted(p for p in skills_dir.iterdir() if p.is_dir()):
            fm = parse_frontmatter((d / "SKILL.md").read_text(encoding="utf-8"))
            name = fm.get("name", d.name)
            stype = fm.get("surface_type", "?")
            strategy = skill_strategy(fm)
            lines.append(
                f"- {d.relative_to(REPO).as_posix()} — name: {name} · "
                f"surface_type: {stype} · strategy: {strategy}"
            )
        lines.append("")

    for rel, title in (
        ("agents", "agents/"),
        ("commands", "commands/"),
        ("rules", "rules/"),
        ("scripts", "scripts/"),
        ("glue", "glue/"),
        ("config", "config/"),
    ):
        d = REPO / rel
        if d.is_dir():
            files = sorted(
                p.relative_to(REPO).as_posix()
                for p in d.rglob("*")
                if p.is_file() and not p.name.startswith(".")
                and "__pycache__" not in p.parts   # 运行时字节码产物非仓库资产（C04 实测教训）
                and not _is_gitignored(p)          # 本地不入仓资产（*.local.yaml / scope_keys.env 等）不算仓库资产（R2GE2-01/02）
            )
            lines.append(f"### {title} ({len(files)})")
            if rel in ("glue", "config"):
                # §6.1 预算裁决（B07）：glue/config 随执行层工单持续增文件，逐文件展开
                # 将突破 AGENTS.md ≤120 行硬预算——两节改紧凑单行（计数 + 文件清单内联），
                # V2 漂移检测语义不变（计数与清单任一变化即 --check 失败）。
                lines.append(f"- {rel}/ — " + " · ".join(files))
            else:
                lines.extend(f"- {f}" for f in files)
            lines.append("")

    return "\n".join(lines).rstrip() + "\n"


README_PATH = REPO / "README.md"

# README 资产锚 → (索引标题前缀, 问题标签)（决策 176：README 计数与索引一致，防人面漂移）
# README 实际形态：`agents/` (7 subagents) · `commands/` (attack / test / report) ·
#                  `.agents/skills/` (20 skills)——commands 段为名称清单无计数，单独核对。
_README_ASSET_ANCHORS = (
    (re.compile(r"`\.agents/skills/` \((\d+) skills\)"), "### .agents/skills/ (", "skills"),
    (re.compile(r"`agents/` \((\d+) subagents\)"), "### agents/ (", "subagents"),
)


def _index_count(generated: str, heading_prefix: str) -> int | None:
    """从生成的索引文本提取某节计数；节缺失返回 None。"""
    for line in generated.splitlines():
        if line.startswith(heading_prefix):
            tail = line[len(heading_prefix):].split(")", 1)[0]
            try:
                return int(tail)
            except ValueError:
                return None
    return None


def _readme_command_names(readme: str) -> set[str]:
    """提取 README 命令清单括号内的命令名集合（`commands/` (attack / test / report)）。"""
    m = re.search(r"`commands/` \(([^)]+)\)", readme)
    if not m:
        return set()
    return set(re.findall(r"[a-z_]+", m.group(1)))


def readme_drift(readme_text: str, generated: str) -> list[str]:
    """README 人面资产计数/清单 vs 索引生成结果的一致性检查（决策 176）。

    返回问题列表；空列表 = 一致。README 不在 lint_arch_refs 活文档范围，
    此检查是 README 资产描述的唯一机械防线。"""
    problems: list[str] = []

    for rx, prefix, label in _README_ASSET_ANCHORS:
        idx = _index_count(generated, prefix)
        if idx is None:
            continue  # 索引无此节（目录未创建）时 README 不强制
        m = rx.search(readme_text)
        if not m:
            problems.append(f"README missing {label} count (index has {idx})")
            continue
        stated = int(m.group(1))
        if stated != idx:
            problems.append(f"README {label} count {stated} != index {idx}")

    # commands 名称清单级核对（README 无计数，仅对名称集合）
    idx_cmds = {
        line.split("/", 1)[1].removesuffix(".md")
        for line in generated.splitlines()
        if line.startswith("- commands/")
    }
    if idx_cmds:
        stated_cmds = _readme_command_names(readme_text)
        if not stated_cmds:
            problems.append(f"README missing commands list (index has {sorted(idx_cmds)})")
        elif stated_cmds != idx_cmds:
            problems.append(
                f"README commands {sorted(stated_cmds)} != index {sorted(idx_cmds)}"
            )

    return problems


def check_or_write(mode: str) -> int:
    md = AGENTS_MD.read_text(encoding="utf-8")
    pattern = re.compile(
        re.escape(START) + r"\n" + r"(?:.*\n)?" + re.escape(END), re.DOTALL
    )
    m = pattern.search(md)
    if not m:
        print("ERROR: generated block markers not found in AGENTS.md", file=sys.stderr)
        return 2
    generated = scan_assets()
    current = md[m.start() : m.end()]
    target = START + "\n" + generated + END
    if mode == "--check":
        if current != target:
            print("V2 CHECK FAILED: generated index out of date. Run --write.", file=sys.stderr)
            return 1
        # 决策 176：README 人面资产计数与索引一致性（README 不在 lint 活文档范围，
        # 此处是唯一机械防线）；漂移 fail-closed exit 1。
        problems = readme_drift(README_PATH.read_text(encoding="utf-8"), generated)
        if problems:
            for p in problems:
                print("README DRIFT: " + p, file=sys.stderr)
            print("V2 CHECK FAILED: README asset description drifted. Fix README.md.", file=sys.stderr)
            return 1
        print("V2 CHECK OK: generated index matches the tree; README counts consistent.")
        return 0
    # --write
    AGENTS_MD.write_text(md.replace(current, target), encoding="utf-8")
    print("V2 WRITE OK: AGENTS.md generated block backfilled.")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--write", action="store_true")
    g.add_argument("--check", action="store_true")
    args = ap.parse_args()
    return check_or_write("--write" if args.write else "--check")


if __name__ == "__main__":
    sys.exit(main())
