# research-collab-skill Repository Development Rules

This repository hosts a public, cross-disciplinary open-source agent skill and plugin (`skills/research-collab/` + root/multi-platform `plugin.json`).

1. **Strict Public Cleanliness & Zero Personal/Project Leakage**:
   - Never commit machine-local paths (`/mnt/...`, `C:\Users\...`, `/home/<user>`), personal names, advisor names, university names, company targets, phone/email PII, or unpublished research project parameters into any file in this repository (including `presets/` and `evals/`).
   - Maintain personal leak-detection regexes **outside** this repository in `~/.config/research-collab/private_patterns.txt` (or `RC_PRIVATE_PATTERN`), never inside `tools/check_public_tree.py`.
2. **Anti-Ossification Design Discipline**:
   - Keep `skills/research-collab/SKILL.md` concise (`< 220` lines) and each `references/*.md` under `10 KB`. Put detailed stage protocols in `references/` and track-specific defaults in `presets/*.yaml`.
   - Separate `[INVARIANT]` rules (universal mathematical, metrology, citation-honesty, AST/OOXML, and typographical truths) from `[HEURISTIC]` guidance (which must always state *why* and provide an explicit escape hatch).
   - Before promoting a lesson from a personal research or engineering session into this repository, pass a cross-disciplinary counterfactual check: if it embeds a single project's jargon or dataset assumption into the core engine, move it to a domain preset or keep it workspace-local in `.research-collab/`. When a lesson is promoted into deterministic code, retire it from dynamic memory via `lesson-retire --superseded-by <rule_id>`.
3. **Pre-Commit Verification Gate**:
   - Keep runtime dependencies strictly empty (`dependencies = []`, Python `>= 3.10` standard library only).
   - Run `pytest` (covering all `evals/golden_counterexamples/*.json` and `evals/positive_controls/*.json`) and `python3 tools/check_public_tree.py` (`--require-external` whenever local private rules exist) and confirm `0` failures before every Git commit.
