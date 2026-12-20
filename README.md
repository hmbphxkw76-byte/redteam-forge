# redteam-forge

AI Red Team Offensive — a cross-agent, attack-oriented knowledge base with
verifiable execution, aligned to OWASP LLM/Agentic/MCP, MITRE ATLAS and
NIST AI RMF. Pure offensive focus: zero defensive assets.

> **Authorization boundary**: for AUTHORIZED security testing only. Every
> execution requires a signed scope (fail-closed). Testing systems you do
> not own or are not explicitly authorized to test is prohibited and illegal.

## Loading (any agent)

- Most agents read `AGENTS.md` natively (Cursor / Codex / Copilot / Claude Code).
- No vendor shim files exist in this repo by design (AGENTS.md is the single source of context).
- Assets: `agents/` (7 subagents) · `commands/` (attack / test / report)
  · `.agents/skills/` (20 skills) · `rules/` · `glue/` · `config/`.

## Minimal verification

1. `git clone` this repo, then `python -m venv .venvs/pyrit` inside it and
   `pip install -r config/constraints.txt` (PyRIT is pinned to `1.2.1` and
   installed ONLY in this in-repo venv).
2. `python glue/run.py --scenario mock_exam --dry-run` — produces a complete
   evidence package under `evidence/runs/<run_id>/` with no real network egress.
3. All executions go through the single entry `glue/run.py`; direct engine
   invocation is forbidden. See `AGENTS.md` for core rules and extension rules.

## License

See `LICENSE` (original custom license continued for ported skills, plus an
offensive-security authorization-boundary notice). Planning documents live in
`.planning/` (four-layer structure: `requirements/`, `stages/`, `archive/` plus
root-level `execution_status.md` and `execution_log.jsonl`; `skills/` and
`spike/` retained; snake_case file names; tracked in git, not part of the
distribution surface). See `.planning/README.md` for the full structure and
both restructuring maps.
