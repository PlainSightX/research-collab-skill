# Handover Narrative Bridge, Penetration Audit & Cold-Start Red Team

Long AI-assisted research projects fail when the agent produces polished-looking drafts whose hidden statistical fragility, subtle citation misattributions, or causal leaps remain opaque to the human author. Use these three protocols to preserve 100% human intellectual ownership.

---

## 1. Penetration Audit on Existing Drafts ("Read-Only First, Single Clean Landing")

Whenever asked to review, polish, or restructure an existing manuscript or chapter:

1. **Do NOT start editing paragraphs piecemeal.** Perform a complete read-only penetration pass checking four structural axes:
   - **Top-Level Causal Closure**: Do the Introduction questions, Results progression, and Discussion synthesis form one unbroken causal chain without orphan sub-analyses or backward figure jumps (`Fig. 1 -> Fig. N` forward flow)?
   - **Section Weight & Method Placement**: Are data masks, filtering windows, and statistical testing protocols stated cleanly once in Data/Methods rather than repeated as defensive badges in every Results paragraph?
   - **Citation Attribution Fidelity**: Does every cited paper actually support the exact direction, region/regime, and mechanism attributed to it in `catalog.json` / source PDFs?
   - **Text-Cache-Figure Parity**: Do directions (e.g., northward/upward signs), sample sizes $N$, units, and rounded values match the verified computation outputs and figure labels?
2. **Deliver a Compact Diagnosis + Decision Checklist**:
   - Group defects by root cause and list `2–7` genuine scientific/structural trade-offs requiring the author's judgment (each with a recommended option).
   - Once the author approves, land all edits in **one clean pass** and run `manuscript_audit.py` before returning.

---

## 2. The Handover Narrative Bridge (Before Submission, Advisor Briefing, or Thesis Merge)

When transitioning from exploratory results/figures to formal presentation or manuscript freeze, produce (or update) a **Handover Narrative Document** containing three mandatory parts:

1. **Coherent Plain-Spoken Full Narrative**:
   - Continuous, jargon-free academic paragraphs (`0` bullet-wall shortcuts, `0` defensive hype) walking through the complete scientific story from motivation to final figure, with optional 1-line figure/slide index tags placed strictly under subheadings rather than inside prose sentences.
   - Strict **Non-Spoiler Boundary** in the closing outlook: raise open questions emerging directly from the current study's observables without prematurely revealing unpublished conclusions or undefined terminology from companion/future chapters.
2. **Honest Soft-Spots & Retired-Hypotheses Disclosure (`Appendix A`)**:
   - Explicitly list statistical boundary cases (e.g., sub-sample power limits, domain-edge sensitivity, dataset disagreement) and hypotheses tested and **rejected** during `Explore` (with exact null-model $p$-values), so the author is never blindsided in peer review or thesis defense.
3. **Actionable Polishing & Decision Ledger (`Appendix B`)**:
   - Enumerate remaining figure-label micro-fixes and author decision toggles prior to final freeze.

---

## 3. Cold-Start Reader Blind Test & 10-Second First-Principles Red Team

Before declaring a chapter, paper, or multi-agent breakthrough hunt complete:

- **10-Second First-Principles Red Team** (mandatory whenever parallel agents hunt for "novel mechanisms"):
  - Assign a zero-write critic to test: ① Does this mechanism produce a measurable positive gain on the primary observable? ② Does it stay within the paper's scoped subtraction boundary rather than bloating into a second paper? ③ Can a senior co-author outside the narrow sub-specialty verify it visually from basic observables within 10 seconds?
- **Cold-Start Reader Blind Test** (inspired by `doc-coauthoring`):
  - Spawn a fresh read-only subagent with **no conversation history**; provide *only* the manuscript text and rendered figures. Ask it to summarize the core claim, identify any undefined symbol/term or logical leap, and point out where a skeptical referee would stop believing.
