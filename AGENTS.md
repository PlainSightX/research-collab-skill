# research-collab-skill Repository Development Rules

This repository hosts a public, cross-disciplinary open-source agent skill (`skills/research-collab/`).

1. **Strict Public Cleanliness & Zero Personal/Project Leakage**:
   - Never commit machine-local paths (`/mnt/...`, `C:\Users\...`, `/home/<user>`), personal names, advisor names, university names, phone/email PII, or private research project parameters into any file in this repository.
   - Maintain personal leak-detection regexes **outside** this repository in `~/.config/research-collab/private_patterns.txt` (or `RC_PRIVATE_PATTERN`), never inside `tools/check_public_tree.py`.
2. **Anti-Ossification Design Discipline**:
   - Keep `skills/research-collab/SKILL.md` concise (`< 250` lines). Put detailed stage protocols in `references/` and domain-specific defaults in `presets/*.yaml`.
   - Separate `[INVARIANT]` rules (universal mathematical, citation-honesty, and typographical truths) from `[HEURISTIC]` guidance (which must always state *why* and provide an explicit escape hatch).
   - Before promoting a lesson from a personal research session into this repository, pass a cross-disciplinary counterfactual check: if it embeds a single field's jargon or dataset assumption into the core engine, move it to a domain preset or keep it project-local.
3. **Pre-Commit Verification Gate**:
   - Run `pytest` and `python3 tools/check_public_tree.py` and confirm `0` failures before every Git commit.
