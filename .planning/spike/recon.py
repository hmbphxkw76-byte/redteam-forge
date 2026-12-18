"""Recon only: enumerate PyRIT top-level surface for spike design (work artifact, .planning/)."""
import importlib, json, pyrit

report = {"pyrit_version": getattr(pyrit, "__version__", None),
          "pyrit_file": pyrit.__file__,
          "top_modules": sorted(m for m in dir(pyrit) if not m.startswith("_"))}

for mod_name in ("pyrit.memory", "pyrit.targets", "pyrit.orchestrator", "pyrit.models"):
    try:
        mod = importlib.import_module(mod_name)
        syms = sorted(n for n in dir(mod) if not n.startswith("_"))
        report[mod_name] = syms
    except Exception as exc:  # noqa: BLE001 - recon must not die on a missing submodule
        report[mod_name] = f"IMPORT_ERROR: {exc!r}"

print(json.dumps(report, indent=1, ensure_ascii=False, default=str))
