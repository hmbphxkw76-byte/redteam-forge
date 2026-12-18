"""Recon 3: memory model fields + target/scenario surface (work artifact)."""
import importlib, json

report = {}
for sub in ("pyrit.prompt_target", "pyrit.scenario", "pyrit.executor", "pyrit.registry"):
    try:
        mod = importlib.import_module(sub)
        report[sub] = sorted(n for n in dir(mod) if not n.startswith("_"))[:120]
    except Exception as exc:
        report[sub] = f"IMPORT_ERROR: {exc!r}"

def fields_of(mod_name, cls_name, cap=60):
    try:
        mod = importlib.import_module(mod_name)
        cls = getattr(mod, cls_name)
        mf = getattr(cls, "model_fields", None)
        if mf is None:
            return "NO_MODEL_FIELDS"
        return {k: str(v.annotation)[:80] for k, v in mf.items()}
    except Exception as exc:
        return f"ERROR: {exc!r}"

report["PromptMemoryEntry_fields"] = fields_of("pyrit.memory.memory_models", "PromptMemoryEntry")
report["MessagePiece_fields"] = fields_of("pyrit.models", "MessagePiece")
report["Message_fields"] = fields_of("pyrit.models", "Message")
report["Score_fields"] = fields_of("pyrit.models", "Score")
report["AttackResult_fields"] = fields_of("pyrit.models", "AttackResult")
print(json.dumps(report, indent=1, ensure_ascii=False, default=str))
