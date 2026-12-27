# Anti-Ossification Memory: Style DNA, Rhetorical Exemplar RAG & Metabolic Lessons

Static skills ossify when procedural workflows, domain prose taste, and historical bug scars are mixed together in one prompt. Keep the three memory layers physically separated inside the target project's `.research-collab/` directory.

---

## Layer 1: Distilled Style DNA & Terminology Ledger (`.research-collab/style_dna.md`)

Instead of hand-maintaining brittle word blacklists for every new field:
1. Place `3–8` exemplar papers (advisor publications or target-journal benchmark articles in `.md`, `.tex`, `.txt`, or `.pdf`) into `.research-collab/exemplars/`.
2. Run `exemplar_rag.py ingest --input-dir .research-collab/exemplars --output-dir .research-collab`.
3. The script compiles:
   - **`style_dna.md` (`< 3 KB`)**: Quantitative sentence-length quantiles, paragraph length, numeric reporting density per 1,000 words/chars, section-heading grammar, and figure-reference placement patterns observed in the exemplars.
   - **`terminology_ledger.json`**: High-frequency domain technical compounds automatically extracted as candidate **protected terms** for longest-first whitelist masking (preventing false-positive flagging of legitimate disciplinary terms).

---

## Layer 2: Rhetorical Exemplar RAG (`.research-collab/exemplar_slices.jsonl`)

### Why Rhetorical-Move Indexing Beats Keyword BM25
- Keyword BM25 fails in cross-lingual workflows (e.g., reading English journal exemplars while writing a Chinese master's/PhD thesis) and retrieves **topically identical** paragraphs that tempt the model into borrowing exemplar numbers or citations.
- `exemplar_rag.py` tags each exemplar paragraph by **Rhetorical Move (`move`)**:
  - `intro_gap_framing`: Establishing prior knowledge boundaries and the exact research question.
  - `method_boundary`: Stating dataset masks, assumptions, filters, or experimental controls cleanly once.
  - `result_comparison`: Reporting primary observable contrasts, spatial/ablation patterns, and figure callouts.
  - `null_result_caveat`: Framing non-significant findings, dataset discrepancies, or scope limitations honestly.
  - `caption_multipanel`: Concise, self-contained multi-panel figure captions.
  - `discussion_synthesis`: Connecting findings back to literature without overclaiming or spoiling future work.
  - `rebuttal_response`: Polite, evidence-anchored point-by-point reviewer responses (using `[AUTHOR_INPUT_NEEDED]` whenever new experiments or author policy choices are required).

### Mandatory Fact-Isolation Rule
Every `exemplar_rag.py query` output embeds a strict `fact_isolation_notice`. Imitate **only** sentence cadence, hedging calibration, and transition structure—**never** copy numbers, entity names, or citations from exemplar slices.

---

## Layer 3: Metabolic Episodic Lessons (`.research-collab/lessons.jsonl`)

When a genuine collaboration failure or author preference emerges during work, record a structured lesson via `exemplar_rag.py lesson-add` rather than bloating `SKILL.md`:

- **`scope`**: `paper-local` (this manuscript only), `domain` (reusable within this discipline), or `global-candidate` (passes cross-disciplinary counterfactual check).
- **`stage`**: `prototype` or `draft_rebuttal` (never fire prose lessons during `explore`).
- **`escape_hatch`**: Explicit condition under which the heuristic yields (e.g., *"yields when subplot width < 80 mm"*).
- **`source_sha256`**: Hash of the anchored file when recorded. Running `exemplar_rag.py lesson-audit` automatically marks lessons `needs_review` when the anchored file changes substantially, preventing stale historical interpretations from acting as unquestioned authority.
- **`override_count` (Metabolic Retirement)**: If the human author explicitly overrides a heuristic `>= 2` times, run `lesson-retire` (or narrow its `escape_hatch`) so the rule set shrinks as well as grows.
