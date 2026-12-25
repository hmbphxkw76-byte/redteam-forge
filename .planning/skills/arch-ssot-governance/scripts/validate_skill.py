#!/usr/bin/env python3
"""validate_skill.py — arch-ssot-governance 技能最佳实践对齐自动验证（bookkeeping 层）。

运行（ADR-004 唯一环境，PyYAML 由 .venvs/pyrit 提供）：
  .venvs/pyrit/Scripts/python.exe .planning/skills/arch-ssot-governance/scripts/validate_skill.py

断言维度（范式对齐 dev-workflow validate_skill.py）：
  F-01..F-05 功能完整性（frontmatter/四步循环/三层门/权威输入/记录节）
  S-01..S-08 规范符合性（落位纪律/行数上限/禁绕过命令/规则表完备/references 无孤儿/纪律自洽/接线在位/防漂移规则在位）
  G-01..G-03 门执行活性（三命令现跑 EXIT 0 = 落位即验证）
退出码：0 = 全部通过；1 = 存在失败；2 = 环境缺失（PyYAML 不可用）。
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover - 环境缺失路径
    print("ERROR: 需要 PyYAML；请使用 .venvs/pyrit 解释器运行（ADR-004）", file=sys.stderr)
    sys.exit(2)

SCRIPT = Path(__file__).resolve()
SKILL_DIR = SCRIPT.parents[1]
REPO = SCRIPT.parents[4]
PLANNING = REPO / ".planning"
SKILL_MD = SKILL_DIR / "SKILL.md"
REFS = SKILL_DIR / "references"
FMT = REFS / "unified-format.md"
ARCH = REPO / "docs" / "architecture"

RESULTS: list[tuple[str, bool, str]] = []


def check(case_id: str, ok: bool, detail: str) -> None:
    RESULTS.append((case_id, bool(ok), detail))


def section(text: str, heading: str) -> str:
    m = re.search(rf"^{re.escape(heading)}.*$", text, re.MULTILINE)
    if not m:
        return ""
    rest = text[m.end():]
    nxt = re.search(r"^#{2,3} ", rest, re.MULTILINE)
    return rest[: nxt.start()] if nxt else rest


def run_cmd(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(args, cwd=str(REPO), capture_output=True, text=True)


def main() -> int:
    skill_text = SKILL_MD.read_text(encoding="utf-8")
    fmt_text = FMT.read_text(encoding="utf-8")

    # ── F 功能完整性 ─────────────────────────────────────────────────────────
    fm_match = re.match(r"^---\n(.*?)\n---", skill_text, re.DOTALL)
    fm = yaml.safe_load(fm_match.group(1)) if fm_match else {}
    desc = str(fm.get("description", ""))
    check(
        "F-01",
        fm.get("name") == SKILL_DIR.name
        and bool(fm.get("version"))
        and "redteam-forge" in desc
        and "使用" in desc
        and len(desc) <= 200,
        f"frontmatter name={fm.get('name')} version={fm.get('version')} desc_len={len(desc)}",
    )

    loop = section(skill_text, "### 3.2")
    steps_ok = all(k in loop for k in [
        "1. **触发定位与对齐预审**", "2. **机械检查**", "3. **对齐修复**", "4. **留痕收口**",
    ])
    check("F-02", steps_ok and loop.count("完成判据") == 4,
          f"四步齐全={steps_ok} 完成判据数={loop.count('完成判据')}")

    s31 = section(skill_text, "### 3.1")
    check("F-03", all(k in s31 for k in ["L1 即时门", "L2 提交门", "L3 权威门",
                                         "references/unified-format.md"]),
          "三层门齐全 + hook 配置指针在位")

    auth_paths = [
        FMT,
        REPO / "scripts" / "lint_arch_refs.py",
        REPO / "scripts" / "generate_arch_docs.py",
        REPO / "scripts" / "generate_index.py",
        REPO / "scripts" / "arch_anchor_freeze.txt",
        ARCH / "INDEX.md",
        ARCH / "chapters",
        PLANNING / "execution_status.md",
        REPO / "AGENTS.md",
    ]
    missing = [p.name for p in auth_paths if not p.exists()]
    check("F-04", not missing, f"权威输入 9 路径存在（缺失={missing or '无'}）")

    s_rec = section(skill_text, "## 记录")
    check("F-05", "v1.0" in s_rec, "记录节含 v1.0（append-only 谱系起点）")

    # ── S 规范符合性 ─────────────────────────────────────────────────────────
    no_copy = not (REPO / ".agents" / "skills" / SKILL_DIR.name).exists()
    check(
        "S-01",
        fm.get("name") == SKILL_DIR.name
        and SKILL_DIR.parent == PLANNING / "skills"
        and no_copy,
        "目录名=frontmatter name；位于 .planning/skills/；未复制到 .agents/skills/",
    )

    skill_lines = len(skill_text.splitlines())
    check("S-02", skill_lines <= 120, f"SKILL.md 行数={skill_lines}（上限 120）")

    direct_cli = re.findall(r"pyrit_scan|garak\s+--|promptfoo\s+run", skill_text)
    check("S-03", not direct_cli, f"禁绕过命令命中={direct_cli or '无'}")

    rule_ids = [f"R-GOV-{i:02d}" for i in range(1, 10)] + ["D-1", "D-2", "D-3"]
    missing_ids = [r for r in rule_ids if r not in fmt_text]
    check("S-04", not missing_ids, f"unified-format 规则表完备（缺失={missing_ids or '无'}）")

    ref_files = sorted(p.name for p in REFS.glob("*.md"))
    orphans = [f for f in ref_files if f not in skill_text]
    check(
        "S-05",
        not orphans and "validate_skill.py" in skill_text and "unified-format.md" in skill_text,
        f"孤儿 reference={orphans or '无'}；自校验脚本已登记",
    )

    discipline_ok = all(k in fmt_text for k in
                        ["并发会话保护", "docs/**", "AGENTS.md", "pre-commit", "单写者"])
    check("S-06", discipline_ok, "格式标准纪律自洽（并发保护/hook 作用域/提交门/单写者）")

    # S-07 接线在位断言（被依赖方验证依赖方，单向；防接线漂移——误删调用点即报警）
    dw_skill = PLANNING / "skills" / "dev-workflow" / "SKILL.md"
    linkage = PLANNING / "skills" / "dev-workflow" / "references" / "linkage-map.md"
    dw_text = dw_skill.read_text(encoding="utf-8") if dw_skill.is_file() else ""
    wiring_ok = (
        dw_skill.is_file()
        and linkage.is_file()
        and "arch-ssot-governance" in dw_text
        and "arch-ssot-governance" in linkage.read_text(encoding="utf-8")
    )
    check("S-07", wiring_ok,
          "R-03 接线在位（dev-workflow §3.5 调用点 + linkage-map 登记行）")

    # S-08 防漂移规则在位断言（unified-format §8.1–§8.3 全节 + SKILL/dev-workflow 载体引用闭环）
    drift_ok = all(k in fmt_text for k in
                   ["反思三问", "四段完整闭环", "任务漂移 vs 架构漂移", "8.2", "双向验证"]) \
        and "反思三问" in skill_text and "8.2" in skill_text \
        and "反思三问" in dw_text and "8.1" in dw_text
    check("S-08", drift_ok,
          "防漂移规则在位（§8.1–§8.3 全节 + 本 SKILL/dev-workflow 载体引用，反思门指针断言保护）")

    # ── G 门执行活性（三命令现跑 = 落位即验证）────────────────────────────────
    g1 = run_cmd([sys.executable, str(REPO / "scripts" / "lint_arch_refs.py")])
    check("G-01", g1.returncode == 0,
          f"lint_arch_refs rc={g1.returncode} {g1.stdout.strip()[:60]}")

    g2 = run_cmd([sys.executable, str(REPO / "scripts" / "generate_arch_docs.py"), "--check"])
    check("G-02", g2.returncode == 0,
          f"generate_arch_docs --check rc={g2.returncode} {g2.stdout.strip()[:60]}")

    g3 = run_cmd([sys.executable, str(REPO / "scripts" / "generate_index.py"), "--check"])
    check("G-03", g3.returncode == 0,
          f"generate_index --check rc={g3.returncode} {g3.stdout.strip()[:60]}")

    # ── 输出 ────────────────────────────────────────────────────────────────
    width = max(len(cid) for cid, _, _ in RESULTS)
    passed = 0
    for cid, ok, detail in RESULTS:
        if ok:
            passed += 1
        print(f"{cid:<{width}} {'PASS' if ok else 'FAIL'}  {detail}")
    print(f"\nSUMMARY: {passed}/{len(RESULTS)} PASS")
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
