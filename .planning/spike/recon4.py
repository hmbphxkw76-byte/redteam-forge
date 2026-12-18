"""Recon 4: crescendo-family techniques + TextTarget + full memory columns (work artifact)."""
import importlib, json

report = {}
for sub in ("pyrit.scenario.technique", "pyrit.scenario.adaptive", "pyrit.scenario.garak"):
    try:
        mod = importlib.import_module(sub)
        report[sub] = sorted(n for n in dir(mod) if not n.startswith("_"))[:90]
    except Exception as exc:
        report[sub] = f"IMPORT_ERROR: {exc!r}"

tt = getattr(importlib.import_module("pyrit.prompt_target"), "TextTarget")
report["TextTarget_methods"] = sorted(m for m in dir(tt) if not m.startswith("_"))[:40]

cm = getattr(importlib.import_module("pyrit.memory"), "CentralMemory")
report["CentralMemory_classmethods"] = sorted(
    m for m in dir(cm) if not m.startswith("__") and (m.startswith("get") or m.startswith("set"))
)[:40]

mp = getattr(importlib.import_module("pyrit.models"), "MessagePiece")
report["MessagePiece_fields_full"] = sorted(getattr(mp, "model_fields", {}).keys())

pme = getattr(importlib.import_module("pyrit.memory.memory_models"), "PromptMemoryEntry")
try:
    report["PromptMemoryEntry_columns"] = [c.name for c in pme.__table__.columns]
    report["PromptMemoryEntry_relationships"] = [r.key for r in pme.__mapper__.relationships]
except Exception as exc:
    report["PromptMemoryEntry_columns"] = f"ERROR: {exc!r}"

sm = getattr(importlib.import_module("pyrit.memory"), "SQLiteMemory")
report["SQLiteMemory_read_methods"] = sorted(
    m for m in dir(sm) if not m.startswith("_") and (m.startswith("get") or m.startswith("get_"))
)[:60]

print(json.dumps(report, indent=1, ensure_ascii=False, default=str))
