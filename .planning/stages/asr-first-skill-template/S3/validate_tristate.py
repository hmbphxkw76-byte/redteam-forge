#!/usr/bin/env python3
"""ASR-I-01 / W3 机械核对器：20/20 三态由现势资产派生、契约覆盖 6→11 可核对、11 契约全编译。"""
from __future__ import annotations

import collections
import pathlib
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from glue import skillbook, skillspec  # noqa: E402

REG = pathlib.Path(__file__).with_name("skill_tristate_registry.yaml")
doc = yaml.safe_load(REG.read_text(encoding="utf-8"))
catalog = yaml.safe_load((ROOT / "config/scenarios/catalog.yaml").read_text(encoding="utf-8"))
scenario_skills = {x["skill"] for x in catalog["scenarios"] if x.get("skill")}
registry = skillspec.load_action_registry(ROOT / "config/actions/action_registry.yaml")
by_action = {a["action_id"]: a for a in registry["actions"]}
verifiers = skillspec.load_known_verifiers(ROOT / "config/orchestration/verifiers.yaml")
payloads = ROOT / ".agents/skills/prompt-injection/assets/payloads"

errors: list[str] = []
ok = 0
rows = doc.get("rows", [])
dirs = sorted(p.name for p in (ROOT / ".agents/skills").iterdir()
              if p.is_dir() and (p / "SKILL.md").is_file())
by_skill = {r["skill"]: r for r in rows}
if len(dirs) == 20 and len(rows) == 20 and set(by_skill) == set(dirs):
    ok += 1
else:
    errors.append(f"技能目录/登记面覆盖不等: dirs={len(dirs)} rows={len(rows)}")

for name in dirs:
    p = ROOT / ".agents/skills" / name
    text = (p / "SKILL.md").read_text(encoding="utf-8")
    fm = yaml.safe_load(text.split("---\n", 2)[1]) if text.startswith("---\n") else {}
    derived = ("contract" if (p / "skill.yaml").is_file()
               else "routed_no_contract" if name in scenario_skills
               else "knowledge_only")
    row = by_skill.get(name, {})
    if row.get("state") == derived and row.get("surface_type") == fm.get("surface_type"):
        ok += 1
    else:
        errors.append(f"{name} 三态/面漂移: 登记={row.get('state')} 派生={derived}")
    ev = row.get("evidence") or []
    if ev and all((ROOT / rel).exists() for rel in ev) and row.get("asr_rationale"):
        ok += 1
    else:
        errors.append(f"{name} 证据锚不可解析或 ASR 理由缺失")

counts = collections.Counter(r["state"] for r in rows)
if all(counts[k] == v for k, v in doc["expected_state_counts"].items()):
    ok += 1
else:
    errors.append(f"三态分布不符: {dict(counts)}")
if counts["contract"] > doc["baseline_contract_count"]:
    ok += 1
else:
    errors.append("契约覆盖未相对基线提升")
if len(registry["actions"]) == doc["expected_action_registry_count"]:
    ok += 1
else:
    errors.append(f"action_registry.yaml 行数漂移: {len(registry['actions'])}")
if skillspec.validate_action_registry(registry) == []:
    ok += 1
else:
    errors.append("action registry schema 校验非零错误")

for name in dirs:
    path = ROOT / ".agents/skills" / name / "skill.yaml"
    if not path.is_file():
        continue
    spec = skillspec.load_skill_spec(path, registry_doc=registry,
                                    known_verifiers=verifiers)
    given = {k: (v.get("default") if "default" in v
                 else (v["values"][0] if v.get("type") == "enum"
                       else "authorized-test-target"))
             for k, v in (spec.get("params") or {}).items()}
    for proc in spec["procedures"]:
        ir = skillbook.compile_plan(spec, proc["id"], given,
                                    registry_doc=registry, known_verifiers=verifiers,
                                    payload_dir=payloads)
        if skillbook.verify_plan_hash(ir) and ir["nodes"]:
            ok += 1
        else:
            errors.append(f"{name}/{proc['id']} plan_hash 或节点校验失败")
        surfaces = set(proc["applies_to"]["surface_types"])
        for step in proc["steps"]:
            action = by_action.get(step["action_ref"])
            if action and surfaces & set(action["surface_types"]):
                ok += 1
            else:
                errors.append(f"{name}/{step['id']} 动作面未对齐: {step['action_ref']}")

print(f"ASR-I-01/W3 CHECK: {ok} PASS / {len(errors)} FAIL; "
      f"skills={len(dirs)} contracts={counts['contract']} actions={len(registry['actions'])}")
for x in errors:
    print("  FAIL", x)
sys.exit(1 if errors else 0)
