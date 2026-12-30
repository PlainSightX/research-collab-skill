# Anti-Ossification Memory: Style DNA, 8-Move Exemplar RAG & Metabolic Lessons

Skills ossify when procedural workflows, domain prose taste, and single-project scar tissue accumulate inside one static prompt. Keep all three memory layers physically separated inside the target workspace's `.research-collab/` directory.

---

## Layer 1: Distilled Style DNA & Pruned Terminology Ledger (`style_dna.md`)

Instead of hand-coding brittle word blacklists for each project:
1. Drop `3–8` benchmark papers, thesis chapters, or flagship engineering write-ups (`.md`, `.tex`, `.txt`, or `.pdf`) into `.research-collab/exemplars/`.
2. Run `exemplar_rag.py ingest --input-dir .research-collab/exemplars --output-dir .research-collab`.
3. The tool produces:
   - **`style_dna.md` (`< 3 KB`)**: Measured sentence-length medians/means/maxima, numeric density per 1,000 Hanzi/words, and rhetorical move coverage—providing an objective empirical anchor alongside external metrology standards.
   - **`terminology_ledger.json`**: Recurring domain compounds extracted via **phrase-chunked N-gram distillation with substring dominance pruning** (segmenting Chinese prose on punctuation and functional grammar boundaries first so incomplete 7-character cuts never pollute the whitelist). Feed `--terminology .research-collab/terminology_ledger.json` into `manuscript_audit.py` for longest-first whitelist protection.

---

## Layer 2: 8-Move Cross-Front Rhetorical Exemplar RAG (`exemplar_slices.jsonl`)

### Why Rhetorical-Move Indexing Beats Topic Keyword BM25
Topic BM25 fails across cross-lingual workflows (e.g., reading English journal or systems exemplars while drafting a Chinese thesis or technical showcase) and retrieves topically identical paragraphs that tempt models into copying exemplar numbers or citations.

`exemplar_rag.py` indexes slices across **8 cross-front rhetorical moves** (while transparently accepting legacy `v0.1` move aliases in `query`):

1. `intro_gap_framing`: Establishing the strong-baseline boundary and the exact scientific or systems gap.
2. `method_justification`: Sealing masks, filter windows, hardware concurrency, and frozen quality gates once.
3. `results_finding_lead`: Leading paragraphs with primary observable contrasts or steady-state benchmark intervals.
4. `figure_callout_weave`: Self-contained multi-panel captions and parenthetical figure/table evidence weaving.
5. `ablation_decomposition`: Operator/budget source-term decoupling in science and Amdahl step-by-step marginal decomposition in systems engineering.
6. `mechanistic_synthesis`: Connecting first-order conservation or protocol mechanisms to secondary evolution and literature without overclaiming.
7. `limitation_hedging`: Disclosing statistical power boundaries, cross-dataset discrepancies, degradation regimes, and point-by-point reviewer rebuttals.
8. `thesis_chapter_bridge`: Closing a chapter and raising open forward questions for the next chapter with **zero spoilers** of unpublished conclusions.

### Mandatory Fact-Isolation Header
Every `exemplar_rag.py query` payload embeds `fact_isolation_notice`: imitate **only** sentence cadence, hedging calibration, and transition structure—**never** copy numbers, entity names, or citations from retrieved exemplar slices.

---

## Layer 3: Metabolic Episodic Lessons & "Promote-and-Retire" (`lessons.jsonl`)

Record workspace-discovered heuristics via `exemplar_rag.py lesson-add` rather than bloating `SKILL.md`:

- **`scope`**: `paper-local` (current project only), `domain` (candidate for Pack A / Pack B), or `global-candidate` (must pass a cross-disciplinary counterfactual check proving zero false positives across unrelated fields).
- **`stage`**: `prototype` or `draft_rebuttal` (never fire prose lessons during `explore`).
- **`escape_hatch`**: Explicit condition under which the heuristic yields (e.g., *"allow compact borderless legend when subplot width < 80 mm"*).
- **`source_sha256`**: Hash of the anchored file at creation time; `exemplar_rag.py lesson-audit` marks drifted lessons `needs_review` automatically.
- **Two Metabolic Retirement Paths (`lesson-retire`)**:
  1. **Author Override Retirement**: If the human author overrides a heuristic `>= 2` times, retire it or narrow its `escape_hatch` so rules shrink when unhelpful.
  2. **Promote-and-Retire (`--superseded-by <rule_id>`)**: Whenever an episodic lesson is codified into a deterministic `manuscript_audit.py` check or workspace `profile.yaml` contract, immediately run:
     ```bash
     python3 <skill_dir>/scripts/exemplar_rag.py lesson-retire \
       --lessons .research-collab/lessons.jsonl \
       --id L-001 \
       --superseded-by <rule_id>
     ```
     Retiring promoted lessons prevents duplicate context bloat and prompt ossification.
