#!/usr/bin/env python3
"""validate_skill.py — arch-ssot-governance 技能最佳实践对齐自动验证（bookkeeping 层）。

运行（ADR-004 唯一环境，PyYAML 由 .venvs/pyrit 提供）：
  .venvs/pyrit/Scripts/python.exe .planning/skills/arch-ssot-governance/scripts/validate_skill.py

断言维度（范式对齐 dev-workflow validate_skill.py）：
  F-01..F-05 功能完整性（frontmatter/四步循环/三层门/权威输入/记录节）
  S-01..S-10 规范符合性（落位/行数/禁绕过/规则表/无孤儿/纪律自洽/接线在位/防漂移规则/载体指针/现行态声明）
  G-01..G-03 门执行活性（三命令现跑 EXIT 0 = 落位即验证）
  A-01..A-06 ASR 优先与分层门守恒（四载体条款/分层表/L0 一致/ch00 载体条款/契约文首原则/预算载体在位）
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

    # S-08 防漂移规则在位断言（unified-format 8.1–8.5 节 全节 + SKILL/dev-workflow 载体引用闭环）
    # 边界扩到 8.4/8.5 元层条款由 S-13 守护，防回退到 8.1–8.3 节。
    drift_ok = all(k in fmt_text for k in
                   ["反思三问", "四段完整闭环", "任务漂移 vs 架构漂移", "8.2", "双向验证",
                    "8.4", "8.5", "CERT", "断言强度自守卫"]) \
        and "反思三问" in skill_text and "8.2" in skill_text \
        and "反思三问" in dw_text and "8.1" in dw_text
    check("S-08", drift_ok,
          "防漂移规则在位（8.1–8.5 节 全节 + 本 SKILL/dev-workflow 载体引用，S-13 守护边界）")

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

    # ── S-09/S-10 + A-01..A-05（v2.0 docs-slim：载体指针 + 分层门 + ASR 判据）──
    changelog = PLANNING / "governance" / "architecture_changelog.md"
    changelog_text = changelog.read_text(encoding="utf-8") if changelog.is_file() else ""
    ch00 = (ARCH / "chapters" / "00_charter_change_control.md").read_text(encoding="utf-8")
    contract = PLANNING / "governance" / "skill-combination-contract.md"
    contract_text = contract.read_text(encoding="utf-8") if contract.is_file() else ""
    agents_text = (REPO / "AGENTS.md").read_text(encoding="utf-8")

    # S-09 变更记录载体指针在位（SKILL 引用 changelog 路径 + ch11 §11.2 指针形态）
    ch11 = (ARCH / "chapters" / "11_document_governance.md").read_text(encoding="utf-8")
    s09_ok = (
        changelog.is_file()
        and "governance/architecture_changelog.md" in skill_text
        and "载体迁移登记" in ch11
        and "architecture_changelog.md" in ch11
    )
    check("S-09", s09_ok, "变更记录载体指针在位（changelog 载体存在 + SKILL/ch11 §11.2 指针）")

    # S-10 目标态转现行态声明（unified-format 头部「转为现行态」句式 + 契约载体存在）
    s10_ok = (
        "转为「现行态契约」" in fmt_text and contract.is_file()
    )
    check("S-10", s10_ok, "R-GOV 目标态已转现行态声明 + 技能组合契约载体存在")

    # A-01 ASR 优先条款在位（四载体：fmt §七 / SKILL / ch00 §0.4 / AGENTS.md）
    a01_ok = all(
        "高攻击成功率" in t or "ASR" in t
        for t in (fmt_text, skill_text, ch00, agents_text)
    ) and all("ASR 影响" in t for t in (changelog_text, ch00))
    check("A-01", a01_ok, "ASR 优先条款四载体在位 + changelog ASR 影响字段")

    # A-02 分层变更门在位（L0–L3 表 + S-EX-3 轻量通道三载体同源）
    a02_ok = all(
        k in t for t in (fmt_text, ch00) for k in ("L0 硬约束", "L1 架构语义", "L2 已知面扩展", "L3 零语义")
    ) and "S-EX-3" in ch00 and "L0 硬约束" in contract_text
    check("A-02", a02_ok, "分层变更门 L0–L3 三载体在位（fmt/ch00/契约）+ S-EX-3 轻量通道")

    # A-03 L0 清单与 AGENTS.md 核心规则一致性（run.py 唯一入口 + scope fail-closed 交集非空）
    a03_ok = (
        "glue/run.py" in ch00 and "run.py" in agents_text
        and "scope" in ch00 and "fail-closed" in agents_text.lower()
        and "V1 边集" in ch00
    )
    check("A-03", a03_ok, "L0 清单与 AGENTS.md 核心规则一致（run.py/scope fail-closed/V1 交集）")

    # A-04 ch00 §0.4 载体条款在位（六步 + changelog 载体路径出现在 §0.4 正文）
    s04 = re.search(r"### 0\.4 变更控制.*?(?=### 0\.5|## )", ch00, re.S)
    a04_ok = bool(s04) and "architecture_changelog.md" in s04.group(0) \
        and "分层变更门" in s04.group(0)
    check("A-04", a04_ok, "ch00 §0.4 嵌入分层门 + changelog 载体条款")

    # A-05 契约文首原则节在位（第一原则 = 高攻击成功率居首，位于文首 header 区）
    a05_ok = contract.is_file() and "第一原则" in contract_text[:600] \
        and "高攻击成功率" in contract_text[:600]
    check("A-05", a05_ok, "技能组合契约文首第一原则节在位（高 ASR 居首）")

    # A-06 预算载体在位（R-GOV-10 登记于 fmt 规则表 + INDEX §五预算登记节 + lint 检查 8 活性）
    fmt_rule10 = "R-GOV-10" in fmt_text and "预算门" in fmt_text
    index_text = (ARCH / "INDEX.md").read_text(encoding="utf-8")
    index_budget = "文档预算登记" in index_text and "手写面" in index_text
    budget_probe = run_cmd([sys.executable, str(REPO / "scripts" / "lint_arch_refs.py")])
    budget_active = budget_probe.returncode == 0 and "预算门全过" in budget_probe.stdout
    check("A-06", fmt_rule10 and index_budget and budget_active,
          "预算载体在位（fmt R-GOV-10 + INDEX §五登记 + lint 检查 8 活性）")

    # S-11 执行后纠错回写门覆盖度（unified-format 8.4 全体技能生效 · 2027-01-02 · L2 轻量）
    # 旧错必失败（决策 177）：在 v1.3 并发丢失 / 12-28 五技能未入册先例上复跑证明会拦截。
    s84 = re.search(r"### 8\.4 .*?(?=\n## |### 8\.5|\Z)", fmt_text, re.S)
    s84_text = s84.group(0) if s84 else ""
    carriers = sorted((PLANNING / "skills").glob("*/SKILL.md"))
    markers = ("纠错回写薄指针", "交接物验真（8.4 节薄指针）",
               "立项复盘与纠错回写（8.4 节接线）")
    uncovered = [p.parent.name for p in carriers
                  if not ("8.4" in p.read_text(encoding="utf-8")
                          and any(m in p.read_text(encoding="utf-8") for m in markers))]
    s11_ok = (
        bool(s84)
        and all(k in s84_text for k in
                ("热路径豁免", "交接物验真", "禁静默自修", "ASR 影响", "取证复现"))
        and not uncovered
        and "8.4" in skill_text and "8.4" in dw_text
    )
    check("S-11", s11_ok,
          f"8.4 纠错回写门在位 + 全体技能指针覆盖（未覆盖={uncovered or '无'}）")

    # S-12 确证性完成声明与反虚假闭环覆盖度（unified-format 8.5 全体技能生效 · 2027-01-02 · L2 轻量）
    # 旧错必失败（决策 177）：在 v1.3 并发丢失 / 12-28 五技能未入册 / 裸完成声明先例上复跑证明会拦截。
    s85 = re.search(r"### 8\.5 .*?(?=\n## |### 8\.6|\Z)", fmt_text, re.S)
    s85_text = s85.group(0) if s85 else ""
    # 判据强度（P4 复跑自抓）：只认显式指针标记，不认记录节泛化字串——
    # 否则「确证行缺失」可由记录节字串蒙混（虚假纠正形态）。
    markers85 = ("确证行薄指针（8.5 节）", "确证行收口（8.5 节薄指针）",
                 "确证行收口（8.5 节接线）")
    uncovered85 = [p.parent.name for p in carriers
                   if not ("8.5" in p.read_text(encoding="utf-8")
                           and any(m in p.read_text(encoding="utf-8") for m in markers85))]
    s12_ok = (
        bool(s85)
        and all(k in s85_text for k in
                ("热路径豁免", "CERT", "V|X|P", "虚假反思", "虚假纠正",
                 "虚假报告", "独立复核", "ASR 影响", "取证复现"))
        and not uncovered85
        and any(m in skill_text for m in markers85)
        and any(m in dw_text for m in markers85)
    )
    check("S-12", s12_ok,
          f"8.5 确证行/反虚假三禁在位 + 全体技能指针覆盖（未覆盖={uncovered85 or '无'}）")

    # S-13 断言强度自守卫（元层漂移机械拦截 · 2027-01-02 · L2 轻量）
    # 旧错必失败（决策 177）：P4 自抓缺陷 = 覆盖度判据退化为泛化字串后，
    # 记录节字串可蒙混（虚假纠正形态）。本断言守护 S-08/S-11/S-12 判据强度本身。
    guard_src = Path(__file__).read_text(encoding="utf-8")
    drift_block = re.search(r"# S-08 .*?(?=    check\(\"S-08\")", guard_src, re.S)
    strength_block = re.search(r"# S-11 .*?(?=    # S-13 )", guard_src, re.S)
    d = drift_block.group(0) if drift_block else ""
    s = strength_block.group(0) if strength_block else ""
    m85 = re.search(r"markers85 = \((.*?)\)", s, re.S)
    strength_ok = (
        bool(d) and bool(s)
        and '"8.4"' in d and '"8.5"' in d and '"CERT"' in d
        and "markers = (" in s and "markers85 = (" in s
        and 'any(m in p.read_text(encoding="utf-8") for m in markers)' in s
        and 'any(m in p.read_text(encoding="utf-8") for m in markers85)' in s
        and bool(m85) and len(m85.group(1).split(",")) >= 3
        and "断言强度自守卫" in fmt_text
        and "8.4" in fmt_text and "8.5" in fmt_text
    )
    check("S-13", strength_ok,
          "断言强度自守卫（S-08 边界 8.4/8.5 + S-11/S-12 显式 markers + 8.5 元层条款；泛化字串退化即拦截）")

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
