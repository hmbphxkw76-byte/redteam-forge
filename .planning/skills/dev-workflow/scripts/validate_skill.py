#!/usr/bin/env python3
"""validate_skill.py — dev-workflow 技能最佳实践对齐自动验证（bookkeeping 层）。

运行（ADR-004 唯一环境，PyYAML 由 .venvs/pyrit 提供）：
  .venvs/pyrit/Scripts/python.exe .planning/skills/dev-workflow/scripts/validate_skill.py

四维断言（与 .planning/archive/topics/dev-workflow-alignment/ 验证用例编号一致）：
  F-01..F-09 功能完整性
  S-01..S-09 规范符合性
  C-01..C-10 场景适配性（确定性规则模拟）
退出码：0 = 全部通过；1 = 存在失败；2 = 环境缺失（如 PyYAML 不可用）。

ARCH-SSOT-001 P3 + 四层结构收编（v1.5 随技能迁移）：权威路径 = 架构 SSOT docs/architecture/
（INDEX.md + chapters/）+ 需求级模板/总控（已归档件——archive/topics 下，路径随 N7 归档中性化）；
根级数据文件 execution_status.md / execution_log.jsonl；F-09 = 文档联动门（R-03 半自动）就位断言。
"""

from __future__ import annotations

import json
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
# P1-3 slug 解耦：活跃需求由 execution_status.md 头部 active_requirement_slug 决定；
# 字段缺失/为空 → 无活跃需求，需求级断言跳过并输出提示（需求归档后技能零断链）。
_ACTIVE_SLUG = ""
if (PLANNING / "execution_status.md").exists():
    _m = re.search(r"^active_requirement_slug:\s*(\S+)\s*$",
                   (PLANNING / "execution_status.md").read_text(encoding="utf-8"), re.M)
    if _m:
        _ACTIVE_SLUG = _m.group(1)
REQ_DIR = PLANNING / "requirements" / _ACTIVE_SLUG if _ACTIVE_SLUG else None
SKILL_MD = SKILL_DIR / "SKILL.md"
POLICY = SKILL_DIR / "execution_policy.yaml"
REFS = SKILL_DIR / "references"
LOGS = PLANNING / "execution_log.jsonl"  # 拍平后为根级 append-only 文件
DELIVERY = PLANNING / "archive" / "topics" / "dev-workflow-alignment"
ARCH = REPO / "docs" / "architecture"
INDEX_MD = ARCH / "INDEX.md"
CH_DIR = ARCH / "chapters"
REQ_TPL = REQ_DIR / "implementation_alignment_prompt_template.md" if REQ_DIR else None
REQ_ZK = REQ_DIR / "automated_execution_master_control.md" if REQ_DIR else None

RESULTS: list[tuple[str, bool, str]] = []


def check(case_id: str, ok: bool, detail: str) -> None:
    RESULTS.append((case_id, bool(ok), detail))


def section(text: str, heading: str) -> str:
    """Return body of a markdown section starting at heading (## or ###)."""
    m = re.search(rf"^{re.escape(heading)}.*$", text, re.MULTILINE)
    if not m:
        return ""
    rest = text[m.end():]
    nxt = re.search(r"^#{2,3} ", rest, re.MULTILINE)
    return rest[: nxt.start()] if nxt else rest


def load_policy() -> dict:
    with POLICY.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def simulate_concurrency(policy: dict | None, ready: int, complexity: str,
                         cpu: float | None, mem_mb: int | None) -> dict:
    """Deterministic replay of rule_r02_parallel_agents sizing/load-guard."""
    if not isinstance(policy, dict):
        return {"outcome": "serial_fallback", "agents": 1}
    rule = policy.get("rule_r02_parallel_agents", {})
    if not rule.get("enabled", False):
        return {"outcome": "not_triggered", "agents": 1}
    trig = rule.get("trigger", {})
    if ready < int(trig.get("min_ready_tickets", 1)):
        return {"outcome": "not_triggered", "agents": 1}
    conc = rule.get("concurrency", {})
    min_agents = int(conc["min_agents"])
    default_agents = int(conc["default_agents"])
    max_agents = int(conc["max_agents"])
    cap = int(conc["max_agents_by_complexity"][complexity])
    guard = conc["load_guard"]
    unmeasurable = cpu is None or mem_mb is None
    if unmeasurable:
        agents = min(default_agents, ready, max_agents, cap)
        agents = max(min_agents, min(agents, max_agents))
        return {"outcome": "success", "agents": agents, "load": "unmeasurable"}
    if cpu > float(guard["max_cpu_percent"]) or mem_mb < int(guard["min_free_memory_mb"]):
        return {"outcome": conc["on_load_exceeded"], "agents": 0}
    agents = min(ready, max_agents, cap)
    agents = max(min_agents, min(agents, max_agents))
    return {"outcome": "success", "agents": agents}


def simulate_r01(policy: dict, conditions: dict, escalation: str | None = None) -> str:
    rule = policy["rule_r01_autonomous_decision"]
    if escalation and escalation in rule.get("escalation_exceptions", []):
        return f"escalate:{escalation}"
    if all(bool(conditions.get(k, False)) for k in rule["auto_pass_conditions"]):
        return "auto"
    return rule["on_limit_reached"]


def main() -> int:
    skill_text = SKILL_MD.read_text(encoding="utf-8")
    policy = load_policy()
    r01 = policy.get("rule_r01_autonomous_decision", {})
    r02 = policy.get("rule_r02_parallel_agents", {})
    defaults = policy.get("defaults", {})
    log_schema = (REFS / "execution-log-schema.md").read_text(encoding="utf-8")
    zk_entry_text = REQ_ZK.read_text(encoding="utf-8") if REQ_ZK and REQ_ZK.exists() else ""
    policy_ref = (REFS / "policy-schema.md").read_text(encoding="utf-8")

    # ── F 功能完整性 ─────────────────────────────────────────────────────────
    fm_match = re.match(r"^---\n(.*?)\n---", skill_text, re.DOTALL)
    fm = yaml.safe_load(fm_match.group(1)) if fm_match else {}
    desc = str(fm.get("description", ""))
    check(
        "F-01",
        fm.get("name") == SKILL_DIR.name
        and bool(fm.get("version"))
        and "redteam-forge" in desc
        and ("使用" in desc or "何时" in desc)
        and len(desc) <= 200,
        f"frontmatter name={fm.get('name')} version={fm.get('version')} desc_len={len(desc)}",
    )

    loop = section(skill_text, "### 3.1")
    steps_ok = all(k in loop for k in [
        "1. **定位**", "2. **选环节**", "3. **领单**", "4. **实施**",
        "5. **验收与回写**", "6. **交付**", "7. **收尾**",
    ])
    check("F-02", steps_ok and loop.count("完成判据") == 7,
          f"7 步齐全={steps_ok} 完成判据数={loop.count('完成判据')}")

    s32 = section(skill_text, "### 3.2")
    need32 = ["生效范围", "触发条件", "自动放行判据", "人工豁免", "护栏", "完成判据"]
    check("F-03", all(k in s32 for k in need32),
          f"缺={[k for k in need32 if k not in s32]}")

    s33 = section(skill_text, "### 3.3")
    need33 = ["生效范围", "触发条件", "并发阈值", "质量保障", "回退", "完成判据"]
    check("F-04", all(k in s33 for k in need33),
          f"缺={[k for k in need33 if k not in s33]}")

    s34 = section(skill_text, "### 3.4")
    fields = defaults.get("log_fields", [])
    fields_doc_ok = bool(fields) and all(f"| `{f}` |" in log_schema for f in fields)
    need34 = ["落点", "字段与事件", "用途", "完成判据", "defaults.log_fields"]
    check("F-05", all(k in s34 for k in need34) and fields_doc_ok,
          f"缺={[k for k in need34 if k not in s34]} 字段文档覆盖={fields_doc_ok} ({len(fields)} 字段)")

    auth_paths = [
        INDEX_MD,
        CH_DIR,
        PLANNING / "execution_status.md",
        REPO / "AGENTS.md",
    ]
    has_active_req = REQ_TPL is not None
    if has_active_req:
        auth_paths += [REQ_TPL, REQ_ZK]
    entry_ok = (
        "§〇" in zk_entry_text
        and "9.7 附录" in zk_entry_text
        and "automated_execution_master_control.md" in skill_text
        and not (PLANNING / "new_session_startup_prompt.md").exists()
        and not (PLANNING / "executor_environment_setup_checklist.md").exists()
    )
    check("F-06", all(p.exists() for p in auth_paths) and (entry_ok or not has_active_req),
          f"权威路径存在={all(p.exists() for p in auth_paths)} 总控§〇/§九9.7入口={entry_ok}"
          + ("" if has_active_req else "（无活跃需求 slug——需求级断言跳过）"))

    s6 = section(skill_text, "## 六、")
    chain_ok = all(k in s6 for k in ["P1：", "P2：", "P3：", "P4：", "P5：", "diagnosing-bugs"])
    check("F-07", chain_ok, "技能链 P1–P5 + diagnosing-bugs 齐全")

    s_rec = section(skill_text, "## 记录")
    changelog = (REFS / "CHANGELOG.md").read_text(encoding="utf-8")
    check("F-08", "CHANGELOG.md" in s_rec
          and all(v in changelog for v in ["v1.0", "v1.1", "v1.2", "v1.4", "v1.5"]),
          "记录节指针在位；CHANGELOG 含 v1.0 / v1.1 / v1.2 / v1.4 / v1.5（v1.11 记录迁移）")

    s35 = section(skill_text, "### 3.5")
    r03 = policy.get("rule_r03_doc_linkage_gate", {})
    gate_ok = (
        "文档联动门" in skill_text
        and "linkage-map.md" in s35
        and "人工门" in s35
        and (REFS / "linkage-map.md").is_file()
        and r03.get("enabled") is True
        and r03.get("manual_confirm_required") is True
        and "docs/architecture/INDEX.md" in str(r03.get("watch_paths", ""))
    )
    check("F-09", gate_ok, "R-03 文档联动门（linkage-map + 人工确认门 + watch_paths）就位")

    # ── F-09b/F-09c 登记覆盖度门（2026-12-28 决策 182 · R-03 数据源完整度机械化）──
    # 审计缺口先例：5 技能创建后未入 linkage-map §二（R-03 门产出《联动更新清单》
    # 时静默漏检）+ README §7.1 版本列与 SKILL frontmatter 漂移（night-relay v1.4 vs
    # 1.5 / day-shift v1.1 vs 1.2 实测）。三源对齐 = skills/ 目录集 ⊆ linkage-map
    # §二 登记集（F-09b）+ ⊆ README §7.1 表且版本一致（F-09c）。
    linkage_text = (REFS / "linkage-map.md").read_text(encoding="utf-8")
    readme_text = (PLANNING / "README.md").read_text(encoding="utf-8")
    skill_dirs = sorted(
        p.name for p in (PLANNING / "skills").iterdir() if p.is_dir()
    )
    # linkage-map §二 归属速查数据行（范围限定防 §一 章节行混入；技能名以
    # 「skills/<name>」路径形态或「<name>（第 N 技能）」形态登记均可命中）
    m2 = re.search(r"## 二、.*?(?=\n## )", linkage_text, re.S)
    s2_text = m2.group(0) if m2 else ""
    lm_registered = set(re.findall(r"skills/([a-z0-9_-]+)", s2_text))
    lm_registered |= set(
        m.group(1) for m in re.finditer(r"([a-z0-9_-]+)（第 \d+ 技能）", s2_text)
    )
    unregistered_lm = [s for s in skill_dirs if s not in lm_registered]
    check("F-09b", not unregistered_lm and "linkage-map" in skill_text,
          f"skills/ 目录集 ⊆ linkage-map §二 登记集（未入册={unregistered_lm or '无'}）")

    # README §7.1 表（范围限定防 §7.2 候补表混入）：首格=技能名，次格=版本（v 前缀可省）
    m71 = re.search(r"### 7\.1 现役技能登记.*?(?=\n### )", readme_text, re.S)
    s71_text = m71.group(0) if m71 else ""
    registry: dict[str, str] = {}
    for ln in s71_text.splitlines():
        if ln.startswith("| ") and "---" not in ln and not ln.startswith("| 技能"):
            cells = [c.strip() for c in ln.split("|")]
            registry[cells[1]] = cells[2]
    skill_versions = {}
    for s in skill_dirs:
        fm_m = re.match(
            r"^---\s*\n(.*?)\n---\s*\n",
            (PLANNING / "skills" / s / "SKILL.md").read_text(encoding="utf-8"), re.S,
        )
        if fm_m:
            vm = re.search(r'^version:\s*"([^"]+)"', fm_m.group(1), re.M)
            skill_versions[s] = vm.group(1) if vm else ""
    missing_reg = [s for s in skill_dirs if s not in registry]
    version_drift = {
        s: (registry.get(s, "?"), skill_versions.get(s, "?"))
        for s in skill_dirs
        if s in registry and registry.get(s, "").lstrip("v")
        != skill_versions.get(s, "")
    }
    check("F-09c", not missing_reg and not version_drift,
          f"README §7.1 登记={len(registry)} 行·无缺行（缺={missing_reg or '无'}）；"
          f"版本漂移={version_drift or '无'}")

    # F-09d 交接物验真门接线（unified-format 8.4 · L2 轻量 · 热路径豁免）
    f09d_ok = "8.4" in skill_text and "交接物验真" in skill_text
    check("F-09d", f09d_ok,
          "dev-workflow 验收与回写接线 8.4 交接物验真（既有状态机零改）")

    # F-09e 确证性完成声明接线（unified-format 8.5 · L2 轻量 · 热路径豁免）
    f09e_ok = "8.5" in skill_text and "确证行" in skill_text
    check("F-09e", f09e_ok,
          "dev-workflow 完成声明纪律接线 8.5 确证行（禁无证据自评宣布完成 · 既有状态机零改）")

    # ── S 规范符合性 ─────────────────────────────────────────────────────────
    banned = re.findall(r"80%|2048|max_agents\s*=\s*3|默认\s*[23]|≤\s*3", skill_text)
    check(
        "S-01",
        not banned
        and defaults.get("fail_closed_fallback") == "serial_single_agent"
        and int(r02["concurrency"]["max_agents"]) <= 3,
        f"SKILL.md 硬编码阈值命中={banned}；YAML 持有阈值=True",
    )

    no_copy = not (REPO / ".agents" / "skills" / "dev-workflow").exists()
    check(
        "S-02",
        fm.get("name") == SKILL_DIR.name
        and SKILL_DIR.parent == PLANNING / "skills"
        and no_copy,
        "目录名=frontmatter name；位于 .planning/skills/；未复制到 .agents/skills/",
    )

    snake = re.compile(r"^[a-z][a-z0-9_]*$")
    bad_keys: list[str] = []

    def walk_keys(obj, prefix=""):
        if isinstance(obj, dict):
            for k, v in obj.items():
                if not snake.match(str(k)):
                    bad_keys.append(f"{prefix}{k}")
                walk_keys(v, f"{prefix}{k}.")
        elif isinstance(obj, list):
            for item in obj:
                walk_keys(item, prefix)

    walk_keys(policy)
    c = r02.get("concurrency", {})
    fb = r02.get("fallback", {})
    yaml_ok = (
        policy.get("schema_version") == 4
        and not bad_keys
        and int(c["min_agents"]) <= int(c["default_agents"]) <= int(c["max_agents"]) <= 3
        and all(int(v) <= int(c["max_agents"]) for v in c["max_agents_by_complexity"].values())
        and int(r02["trigger"]["min_ready_tickets"]) >= 2
        and fb.get("on_config_invalid") == "serial"
        and fb.get("on_worktree_failure") == "serial"
        and fb.get("on_conflict") == "serial_remaining"
        and "max_cpu_percent" in c["load_guard"]
        and "min_free_memory_mb" in c["load_guard"]
        and defaults.get("log_format") == "jsonl"
        and bool(fields)
    )
    check("S-03", yaml_ok, f"schema_version={policy.get('schema_version')} 非 snake_case 键={bad_keys}")

    red = section(skill_text, "## 四、")
    red_bullets = [ln for ln in red.splitlines() if ln.startswith("- ")]
    direct_cli = re.findall(r"pyrit_scan|garak\s+--|promptfoo\s+run", skill_text)
    check(
        "S-04",
        len(red_bullets) >= 6 and "glue/run.py" in red and not direct_cli,
        f"红线条数={len(red_bullets)}；直连引擎命令命中={direct_cli}",
    )

    plan_text = "\n".join(
        (CH_DIR / name).read_text(encoding="utf-8")
        for name in ("00_charter_change_control.md", "04_runtime_governance.md",
                     "07_directory_naming.md", "09_roadmap_implementation.md")
    )
    index_text = INDEX_MD.read_text(encoding="utf-8")
    zk_text = REQ_ZK.read_text(encoding="utf-8") if REQ_ZK and REQ_ZK.exists() else ""
    tpl_text = REQ_TPL.read_text(encoding="utf-8") if REQ_TPL and REQ_TPL.exists() else ""
    anchors = [
        (plan_text, ["### 0.2 单一出处纪律", "### 0.4 变更控制", "### 4.3 唯一入口纪律",
                     "### 7.1 完整目录树", "### 7.3 命名规范", "## 9. 实施顺序"]),
        (index_text, ["plan: v8.5", "唯一真实事实源（SSOT）", "§ 号冻结"]),
    ]
    if has_active_req:
        anchors += [
            (zk_text, ["## 一、执行状态机", "## 二、自动化门", "## 三、自主决策原则",
                       "## 四、升级人工", "## 七、提交与推送", "### 9.2 ", "### 9.3 ", "### 9.4 "]),
            (tpl_text, ["## 三、《方案-实施覆盖矩阵》", "## 四、技能映射表", "5. 会话收尾"]),
        ]
    missing = [a for text, group in anchors for a in group if a not in text]
    check("S-05", not missing, f"缺失章节锚点={missing}")

    entry = zk_entry_text  # 原独立入口已全文并入总控 §〇
    dirs_ok = all(p.exists() for p in [
        SKILL_DIR, REFS / "policy-schema.md", REFS / "execution-log-schema.md",
        SCRIPT, LOGS, DELIVERY,
    ])
    check(
        "S-06",
        dirs_ok and (not has_active_req
                     or ("dev-workflow" in entry
                         and "automated_execution_master_control.md" in skill_text)),
        "references/scripts/根级日志/交付物目录齐全；总控 §〇 入口指针一致"
        + ("" if has_active_req else "（无活跃需求 slug——需求级入口断言跳过）"),
    )

    v2 = subprocess.run(
        [sys.executable, str(REPO / "scripts" / "generate_index.py"), "--check"],
        cwd=str(REPO), capture_output=True, text=True,
    )
    skill_dirs = [p for p in (REPO / ".agents" / "skills").iterdir() if p.is_dir()]
    check(
        "S-07",
        v2.returncode == 0 and len(skill_dirs) == 20,
        f"V2 check rc={v2.returncode}；.agents/skills 数量={len(skill_dirs)}",
    )

    skill_lines = len(skill_text.splitlines())
    ref_files = sorted(p.name for p in REFS.glob("*.md"))
    orphans = [f for f in ref_files if f not in skill_text]
    check(
        "S-08",
        skill_lines <= 120 and not orphans and "policy-schema.md" in skill_text
        and "execution-log-schema.md" in skill_text and "validate_skill.py" in skill_text
        and "CHANGELOG.md" in skill_text,
        f"SKILL.md 行数={skill_lines}（导航体上限 120，记录已迁出）；孤儿 reference={orphans}",
    )

    s5 = section(skill_text, "## 五、")
    multi_need = [
        "多需求归属", "顶层目录仅限", "<需求 slug>",
        "requirements/", "stages/", "archive/",
        "execution_status.md", "execution_log.jsonl",
        "需求 slug 命名", "独立的新项目", "不按需求拆分",
    ]
    slug_re = re.compile(r"^[a-z0-9\u4e00-\u9fff][a-z0-9\u4e00-\u9fff-]*$")
    type_subdirs: list[str] = []
    for td in ("requirements", "stages", "archive"):
        base = PLANNING / td
        if base.is_dir():
            type_subdirs += [
                p.name for p in base.iterdir()
                if p.is_dir() and not p.name.startswith(".")
            ]
    bad_slug = sorted(d for d in type_subdirs if not slug_re.match(d))
    allowed_top = {
        "requirements", "stages", "archive", "skills", "documents", "spike",
        "governance",  # v8.0 docs-slim：SSOT 变更记录/历史台账/技能组合契约治理载体
        "engagements",  # ROE-P1-02：engagement 实例载体（ROE-I md+YAML + 基线 · 设计 §2 建议载体）
    }
    top_dirs = sorted(
        p.name for p in PLANNING.iterdir()
        if p.is_dir() and not p.name.startswith(".")
    )
    unexpected_top = [d for d in top_dirs if d not in allowed_top]
    check(
        "S-09",
        all(k in s5 for k in multi_need) and not bad_slug and not unexpected_top,
        f"多需求规则缺失={[k for k in multi_need if k not in s5]}；"
        f"不合规 slug={bad_slug}；非约定顶层目录={unexpected_top}",
    )

    # ── C 场景适配性（确定性模拟）───────────────────────────────────────────
    base_cond = {
        "plan_reference_exists": True, "reversible": True,
        "within_plan_tree": True, "no_plan_semantic_change": True,
    }

    r = simulate_concurrency(policy, ready=1, complexity="low", cpu=30, mem_mb=8192)
    check("C-01", r == {"outcome": "not_triggered", "agents": 1}, f"单工单串行 -> {r}")

    r = simulate_concurrency(policy, ready=3, complexity="low", cpu=30, mem_mb=8192)
    check("C-02", r == {"outcome": "success", "agents": 3}, f"低复杂度满载 -> {r}")

    r = simulate_concurrency(policy, ready=3, complexity="medium", cpu=30, mem_mb=8192)
    check("C-03", r == {"outcome": "success", "agents": 2}, f"中复杂度定容 -> {r}")

    r = simulate_concurrency(policy, ready=3, complexity="high", cpu=30, mem_mb=8192)
    check("C-04", r == {"outcome": "success", "agents": 1}, f"高复杂度定容 -> {r}")

    r = simulate_concurrency(policy, ready=3, complexity="low", cpu=90, mem_mb=8192)
    check("C-05", r == {"outcome": "queue_remaining", "agents": 0}, f"CPU 超限排队 -> {r}")

    r = simulate_concurrency(policy, ready=3, complexity="low", cpu=None, mem_mb=None)
    check("C-06", r == {"outcome": "success", "agents": 2, "load": "unmeasurable"},
          f"负载不可测取默认 -> {r}")

    r = simulate_concurrency(None, ready=3, complexity="low", cpu=30, mem_mb=8192)
    check("C-07", r == {"outcome": "serial_fallback", "agents": 1}, f"配置缺失回退串行 -> {r}")

    r = simulate_r01(policy, base_cond)
    check("C-08", r == "auto", f"R-01 四判据全真自动放行 -> {r}")

    r = simulate_r01(policy, {**base_cond, "no_plan_semantic_change": False})
    check("C-09", r == r01["on_limit_reached"], f"R-01 语义变更转队列 -> {r}")

    r = simulate_r01(policy, base_cond, escalation="shared_file_conflict")
    c10_ok = (
        r == "escalate:shared_file_conflict"
        and r02["quality_gates"]["conflict_policy"] == "freeze_ticket_and_escalate"
        and r02["fallback"]["on_conflict"] == "serial_remaining"
    )
    check("C-10", c10_ok, f"共享文件冲突冻结升级 -> {r}")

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
