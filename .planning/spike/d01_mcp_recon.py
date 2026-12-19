"""D01 spike recon: does PyRIT 1.2.1 provide an MCP client-type Target? (+ A2A eval)

Python API introspection only (QC-04 discipline: no engine CLI syntax, no attack
execution, no network). Work artifact under .planning/spike/ (T13, plan §7.1).

Verdict logic (plan §3.2 mcp row, binary):
  - walk pyrit.prompt_target package tree, list every Target class with module path
  - name/Doc match on mcp / model.context.protocol / a2a / agent.to.agent
  - also scan whole pyrit package for MCP/A2A symbols (prompt converters, scenarios)
Output: JSON dump next to this script (d01_mcp_recon_out.json).
"""
import importlib
import inspect
import json
import pathlib
import pkgutil

import pyrit

OUT = pathlib.Path(__file__).parent / "d01_mcp_recon_out.json"
MCP_KEYS = ("mcp", "model_context_protocol", "modelcontextprotocol")
A2A_KEYS = ("a2a", "agent_to_agent", "agent2agent")


def class_doc_base(obj):
    doc = (inspect.getdoc(obj) or "").strip()
    return doc.split("\n")[0][:160] if doc else ""


def walk_package(package):
    """Yield (module_name, [class names]) for every module under package."""
    seen = []
    for m in pkgutil.walk_packages(package.__path__, prefix=package.__name__ + "."):
        try:
            mod = importlib.import_module(m.name)
        except Exception as exc:  # noqa: BLE001 - recon must not die on optional deps
            seen.append((m.name, [], f"IMPORT_FAIL: {type(exc).__name__}: {exc}"))
            continue
        classes = [
            n for n, v in vars(mod).items()
            if inspect.isclass(v) and getattr(v, "__module__", "") == m.name
        ]
        seen.append((m.name, sorted(classes), ""))
    return seen


result = {"pyrit_version": getattr(pyrit, "__version__", "unknown"),
          "python": __import__("sys").version.split()[0],
          "prompt_target_modules": [], "mcp_hits": [], "a2a_hits": [],
          "whole_pkg_symbol_hits": [], "import_failures": []}

import pyrit.prompt_target as pt  # noqa: E402

for mod_name, classes, err in walk_package(pt):
    entry = {"module": mod_name, "classes": classes}
    result["prompt_target_modules"].append(entry)
    if err:
        result["import_failures"].append(err)
    low = mod_name.lower()
    for c in classes:
        clow = c.lower()
        if any(k in low or k in clow for k in MCP_KEYS):
            mod = importlib.import_module(mod_name)
            result["mcp_hits"].append({"module": mod_name, "class": c,
                                       "doc": class_doc_base(getattr(mod, c))})
        if any(k in low or k in clow for k in A2A_KEYS):
            mod = importlib.import_module(mod_name)
            result["a2a_hits"].append({"module": mod_name, "class": c,
                                       "doc": class_doc_base(getattr(mod, c))})

# whole-package symbol sweep (converters/scenarios/common may carry MCP/A2A glue)
for m in pkgutil.walk_packages(pyrit.__path__, prefix=pyrit.__name__ + "."):
    if ".prompt_target." in m.name:
        continue  # already covered above
    try:
        mod = importlib.import_module(m.name)
    except Exception as exc:  # noqa: BLE001
        result["import_failures"].append(f"{m.name}: {type(exc).__name__}: {exc}")
        continue
    hits = sorted(
        n for n, v in vars(mod).items()
        if (inspect.isclass(v) or inspect.isfunction(v))
        and any(k in n.lower() for k in MCP_KEYS + A2A_KEYS)
    )
    if hits:
        result["whole_pkg_symbol_hits"].append({"module": m.name, "symbols": hits})

OUT.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"modules_scanned={len(result['prompt_target_modules'])}")
print(f"mcp_hits={len(result['mcp_hits'])} a2a_hits={len(result['a2a_hits'])} "
      f"whole_pkg_hits={len(result['whole_pkg_symbol_hits'])} "
      f"import_failures={len(result['import_failures'])}")
print(f"out={OUT}")
