# research-collab-skill (`v0.2`)

An **anti-ossification** human-AI delivery-alignment skill and multi-platform plugin for **Antigravity**, **Claude Code**, **Codex CLI**, and **Cursor**.

AI assistants routinely degrade during **final deliverable freeze**—not from random phrasing quirks, but from **five structural misalignments** between an AI co-worker's sunk-cost perspective and a human reviewer's or interviewer's cold-eye sovereignty across both **academic research/theses** and **hardcore systems engineering showcases**:

| Misalignment Axis | Default AI Sunk-Cost Drift | `v0.2` Mother Law (`U1–U5`) & Dual Gate |
|---|---|---|
| **1. Attention Weight** | Leaks internal pipeline tags (`Box-mean`, `Stage 2`, `canary_v3`), repeats defensive badges, and skips zero-cost baselines | **`U1` One-Time Sealing, Strong-Baseline Map & 10s Self-Evidence** (`workshop_jargon_leak`, `stage_direction_colon_label`, `Q1`) |
| **2. Precision & Numbers** | Packs sub-grid / single-run pseudo-precision, 15+ zero-rent digits/sentence, and `%` vs. `pp` confusion | **`U2` Error-Matched Rounding & Inferential Rent** (Ehrenberg / SAMPL / GUM anchors, `percent_vs_percentage_point_confusion`, `Q2`) |
| **3. Sentence Subject** | Lets `Fig. 3`, `Table 2`, test statistics, or `.py` scripts hijack the subject slot | **`U3` Domain-Entity Agent Subject & 3-Step Causal Closure** (`carrier_or_script_as_subject`, `Q3`) |
| **4. Attribution Logic** | Commits static pie-chart fallacies or bundles `11x` strawman speedups without live homologous checks | **`U4` Phase-Trigger vs. Amplifier & Amdahl Marginal Decomposition** (`pseudo_certainty_overclaim`, `chinese_prose_unary_nx`, `Q4`) |
| **5. Human Sovereignty** | Dumps 20-page bullet outlines, oscillates between extremes, rounds up missed gates, or hides degradation regimes | **`U5` Handover Narrative Bridge (`Appendix A–C`), Dual-Speed Anti-Pendulum & Negative Transparency** (`ppt_zh` OOXML gate, `Q5`) |

---

## Repository Architecture (Zero Runtime Dependencies, Python `>= 3.10` Stdlib)

```text
research-collab-skill/
├── plugin.json                         # Agent Plugins 1.0.0 manifest (+ .claude-plugin/ & .cursor-plugin/)
├── skills/research-collab/
│   ├── SKILL.md                        # <220-line protocol core (U1-U5 laws + 4-stage elasticity)
│   ├── manifest.yaml                   # Multi-axis routing (domain x deliverable x scope x stage)
│   ├── presets/                        # De-jargoned starter packs (legacy preset aliases auto-routed)
│   │   ├── stem-research-and-thesis.yaml
│   │   └── engineering-project-showcase.yaml
│   ├── references/                     # Progressive-disclosure protocols (<10 KB each)
│   │   ├── onboarding-and-tasting.md   # Silent workspace sniffing, 3-question setup & real-data A/B tasting
│   │   ├── handover-and-redteam.md     # Handover Bridge (Appendix A-C), Backward Scan & Cold-Eye Q1-Q5
│   │   └── anti-ossification-memory.md # Style DNA, 8-move Exemplar RAG & Promote-and-Retire lessons
│   └── scripts/                        # Pure-stdlib deterministic CLI gates (file output by default)
│       ├── exemplar_rag.py             # Style-DNA distiller, 8-move RAG & SHA-256 metabolic lesson manager
│       └── manuscript_audit.py         # 4-scope x 6-carrier math/typo/citation, 2-pass AST & OOXML PPTX gate
├── evals/                              # 100% desensitized dual-track benchmark fixtures
│   ├── golden_counterexamples/         # 10 Before -> Diagnosis -> After cases (EVAL-S01..S05, EVAL-E01..E05)
│   ├── positive_controls/              # 8 zero-false-positive boundary guards (PC-01..PC-08)
│   └── blind_replay/                   # Dual-track Stage 4 blind replay fixtures (REPLAY-01..REPLAY-02)
└── tools/
    ├── check_public_tree.py            # Public hygiene scanner with external private-pattern isolation
    └── install_symlinks.sh             # Zero-copy symlink installer for Antigravity, Claude, Codex & Cursor
```

---

## Quick Installation

Link the skill directly into your agent harness (edits take effect immediately with zero copying):

```bash
bash tools/install_symlinks.sh --antigravity   # ~/.gemini/config/skills/research-collab
bash tools/install_symlinks.sh --claude        # ~/.claude/skills/research-collab
bash tools/install_symlinks.sh --codex         # ~/.agents/skills/research-collab
bash tools/install_symlinks.sh --cursor        # ~/.cursor/skills/research-collab
bash tools/install_symlinks.sh --all           # Link all four harnesses
```

---

## Deterministic CLI Quick Start

```bash
# 1. Distill <3 KB style_dna.md, pruned terminology_ledger.json, and 8-move exemplar slices
python3 skills/research-collab/scripts/exemplar_rag.py ingest \
  --input-dir .research-collab/exemplars \
  --output-dir .research-collab

# 2. Retrieve few-shot slices by rhetorical move (cross-lingual safe, strict fact isolation)
python3 skills/research-collab/scripts/exemplar_rag.py query \
  --store .research-collab/exemplar_slices.jsonl \
  --move ablation_decomposition \
  --limit 3 \
  --output .research-collab/retrieved_slices.json

# 3. Retire an episodic lesson once promoted into a deterministic rule ("Promote-and-Retire")
python3 skills/research-collab/scripts/exemplar_rag.py lesson-retire \
  --lessons .research-collab/lessons.jsonl \
  --id L-001 \
  --superseded-by percent_vs_percentage_point_confusion

# 4. Audit Chinese/English manuscripts, engineering showcases, plotting scripts, or .pptx decks
python3 skills/research-collab/scripts/manuscript_audit.py \
  --profile manuscript_zh \
  --scope pack \
  --preset stem-research-and-thesis \
  --target path/to/chapter.md \
  --output .research-collab/audit_report.json \
  --strict
```

### Supported `--profile` Carriers & `--scope` Levels
- **Scopes**: `auto` (default), `global` (100% universal math/typo/physical invariants only), `pack` (Pack A / Pack B terminology & carrier structure), `project` / `<subscope>` (workspace `.research-collab/profile.yaml` overrides).
- **Carriers**: `manuscript_zh`, `si_zh`, `manuscript_en_tex`, `showcase_zh`, `resume_brief`, `plot_py` (two-pass pure-AST dynamic `f-string` inspection), and `ppt_zh` (pure-stdlib OOXML `.pptx` inspection including `<a:srcRect>`-calibrated bitmap aspect-ratio validation).

---

## Verification & Public Cleanliness Gate

```bash
pytest
python3 tools/check_public_tree.py
```

## License

MIT License. See [LICENSE](LICENSE) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
