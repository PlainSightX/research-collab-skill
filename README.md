# research-collab-skill

An **anti-ossification** academic paper and thesis co-creation skill for AI coding/research agents (**Antigravity**, **Claude Code**, and **Codex CLI**).

Most academic writing prompts and skills fail in one of two ways:
1. **Black-box ghostwriting** that strips the human author of intellectual ownership, fabricates citations or numbers, and buries statistical caveats; or
2. **Rule ossification**, where months of scar-tissue blacklists pile up inside a monolithic prompt—nagging during early exploratory coding and misfiring across disciplines.

`research-collab-skill` solves both problems by separating **invariant scientific honesty** from **pluggable, exemplar-driven domain style**.

---

## Core Architecture: Three-Layer Anti-Ossification

```text
skills/research-collab/
├── SKILL.md                      # <250-line procedural core (4-stage elasticity + invariant vs heuristic split)
├── manifest.yaml                 # Multi-axis on-demand routing (domain x deliverable x stage)
├── presets/                      # Optional zero-config starter presets
│   ├── earth-physical-fields.yaml
│   ├── cs-ai-systems.yaml
│   └── general-stem.yaml
├── references/                   # Progressive-disclosure protocols (loaded only when needed)
│   ├── onboarding-and-tasting.md # 3-question zero-fatigue setup + real-data A/B tasting cards
│   ├── handover-and-redteam.md   # Handover Narrative Bridge + Cold-Start Reader Blind Test
│   └── anti-ossification-memory.md
└── scripts/                      # Stdlib-first deterministic CLI helpers (file output by default)
    ├── exemplar_rag.py           # Style-DNA distiller, Rhetorical-Move slice RAG & SHA-256 lesson manager
    └── manuscript_audit.py       # Longest-first protected-term lexer, math/typo invariants & plot AST gate
```

### Key Innovations

- **Four-Stage Elasticity Valve**: Automatically silences prose and formatting lint during **`Explore`** (data probing), activates full causal-chain & caveat disclosure during **`Verify & Handover`**, enforces single-sample sign-off during **`Prototype`**, and runs strict multi-carrier gates during **`Draft & Rebuttal`**.
- **Handover Narrative Bridge**: Before major rewrites or advisor/journal submission, produces a plain-spoken end-to-end causal narrative paired with explicit statistical soft spots, retired hypotheses, and human decision toggles—keeping the human researcher 100% in command.
- **Zero-Fatigue Two-Beat Onboarding**:
  - **Beat 0**: Silently sniffs workspace `.tex`/`.md`/`.bib` files; skips questions when obvious.
  - **Beat 1**: At most **3 multiple-choice questions** (rendered via native clickable UI cards such as `ask_question` / `AskUserQuestion`, or a 1-screen `1A 2A 3A` card in terminal CLIs).
  - **Beat 2**: Defers color palettes, 1D chart styling, and prose density to **Just-in-Time A/B tasting previews** rendered on the user's actual data or opening paragraph.
- **Rhetorical Exemplar RAG (`exemplar_rag.py`)**: Instead of brittle keyword BM25 (which fails across English-to-Chinese thesis writing and risks copying exemplar facts), users drop 3–8 target-journal or advisor papers into `.research-collab/exemplars/`. The tool compiles a `<3 KB` `style_dna.md` + protected `Terminology Ledger`, and retrieves few-shot paragraphs indexed by **rhetorical move** (`intro_gap_framing`, `method_boundary`, `result_comparison`, `null_result_caveat`, `caption_multipanel`, `rebuttal_response`) with strict fact-isolation headers.
- **Metabolic Episodic Memory (`lessons.jsonl`)**: Stores project lessons scoped by `stage`, `scope`, and `source_sha256` (auto-flagging `needs_review` when underlying files change, and retiring heuristics overridden twice by the author).

---

## Quick Installation

Link the skill directly into your agent harness (zero copy—edits in this repo take effect immediately):

```bash
bash tools/install_symlinks.sh --antigravity   # Links ~/.gemini/config/skills/research-collab
bash tools/install_symlinks.sh --claude        # Links ~/.claude/skills/research-collab
bash tools/install_symlinks.sh --codex         # Links ~/.agents/skills/research-collab
```

---

## CLI Utilities Quick Start

```bash
# 1. Distill Style DNA, Terminology Ledger, and rhetorical slices from exemplar papers (.md/.tex/.pdf)
python3 skills/research-collab/scripts/exemplar_rag.py ingest \
  --input-dir .research-collab/exemplars \
  --output-dir .research-collab

# 2. Retrieve 3 few-shot exemplar slices by rhetorical move (cross-lingual safe, zero fact contamination)
python3 skills/research-collab/scripts/exemplar_rag.py query \
  --store .research-collab/exemplar_slices.jsonl \
  --move method_boundary \
  --limit 3 \
  --output .research-collab/retrieved_slices.json

# 3. Run cross-disciplinary mathematical, typographical, citation 1:1, and plot-AST audit
python3 skills/research-collab/scripts/manuscript_audit.py \
  --profile manuscript_zh \
  --preset skills/research-collab/presets/earth-physical-fields.yaml \
  --target path/to/manuscript.md \
  --output .research-collab/audit_report.json
```

---

## Development & Public Hygiene Check

```bash
pytest
python3 tools/check_public_tree.py
```

## License

MIT License. See [LICENSE](LICENSE) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
