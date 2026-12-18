"""Recon 2: submodules + memory/target/orchestrator API surface (work artifact)."""
import importlib, json, pkgutil, pyrit

report = {}
pkgs = [m.name for m in pkgutil.iter_modules(pyrit.__path__) if m.ispkg]
report["subpackages"] = sorted(pkgs)

def dump_class_api(mod_name, cls_names):
    try:
        mod = importlib.import_module(mod_name)
    except Exception as exc:
        return {"IMPORT_ERROR": repr(exc)}
    out = {}
    for cn in cls_names:
        cls = getattr(mod, cn, None)
        if cls is None:
            out[cn] = "NOT_FOUND"
            continue
        try:
            out[cn] = {
                "module": cls.__module__,
                "methods": sorted(m for m in dir(cls) if not m.startswith("_"))[:60],
                "init_params": [p for p in getattr(getattr(cls, "__init__", None), "__code__", None).co_varnames[:20]] if hasattr(cls, "__init__") else [],
            }
        except Exception as exc:
            out[cn] = f"INTROSPECT_ERROR: {exc!r}"
    return out

report["memory_api"] = dump_class_api("pyrit.memory", ["CentralMemory", "SQLiteMemory", "PromptMemoryEntry", "MemoryInterface"])
for sub in report["subpackages"]:
    if any(k in sub for k in ("target", "orchestr", "scenario", "attack", "chat")):
        try:
            mod = importlib.import_module(f"pyrit.{sub}")
            syms = [n for n in dir(mod) if not n.startswith("_")]
            report[f"pyrit.{sub}"] = syms[:80]
        except Exception as exc:
            report[f"pyrit.{sub}"] = f"IMPORT_ERROR: {exc!r}"

print(json.dumps(report, indent=1, ensure_ascii=False, default=str))
