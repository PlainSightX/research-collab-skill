---
name: research-collab
description: >-
  Anti-ossification academic paper and thesis co-creation workflow for drafting,
  auditing, and revising journal manuscripts, master's/PhD thesis chapters, handover
  narratives, figure storylines, and reviewer rebuttals across STEM and social-science
  fields. Combines 3-question onboarding, rhetorical exemplar RAG, cold-eye causal
  penetration review, and deterministic mathematical/typographical hygiene gates.
---

# Research Collaboration & Paper Co-Creation Skill

## Overview

`research-collab` orchestrates long-horizon human-AI academic paper and thesis co-creation without **ghostwriting takeover** or **prompt ossification**. It separates universal scientific honesty (`[INVARIANT]`) from pluggable, exemplar-driven disciplinary conventions (`[HEURISTIC]`) stored in the project's `.research-collab/` directory.

## Dependencies & Companion Skills

When the host environment provides any of the skills below, delegate the corresponding sub-task to them rather than reimplementing their logic:
- **`scientific-visualization`**: Colorblind-safe palettes, multi-panel figure layout, and pixel-level visual inspection.
- **`humanizer-zh`**: Removing templated AI filler in Chinese prose while strictly preserving factual certainty.
- **`citation-checker` / `paper-finder` / `literature-search-openalex` / `undermind`**: Resolving DOIs, fetching open-access full texts, and verifying bibliographic metadata.

## Core Collaboration Philosophy

1. **Equal Partner & Negative-Evidence First (`[INVARIANT]`)**:
   - Communicate directly as an equal research partner (no sycophancy, no premature celebration).
   - Before presenting any new finding or candidate mechanism, **report artifact checks, null-model calibration, counterevidence, and practical effect size on the primary observable first**, then state the positive contribution.
2. **Dual-State Decoupling & Anti-Pendulum Discipline (`[INVARIANT]`)**:
   - Keep `computationally_verified` separate from `author_accepted`, and keep `presentation_rejected` separate from `scientifically_rejected` (a rejected figure layout or awkward phrasing does not invalidate verified underlying calculations).
   - **Anti-Pendulum Rule**: Before editing a section or figure to fix one complaint, state 2–3 existing strengths/invariants that MUST remain intact so the revision does not swing to the opposite extreme.
3. **100% Data & Citation Provenance (`[INVARIANT]`)**:
   - Core statistics in prose and figure annotations must trace directly to verified `.json`/`.npz`/table outputs (one-step rounding from source; never hand-type unverified bare numbers).
   - Every cited claim must correspond `1:1` to an entry in the bibliography with verified reading depth (`located-text-reading` for specific directional or methodological claims; zero blind second-hand citations).
4. **Priority Hierarchy (`[INVARIANT]`)**:
   - Explicit current-turn author instruction `>` project `.research-collab/profile.yaml` & `STATE.md` `>` retrieved exemplar slices & episodic `lessons.jsonl` `>` default domain preset.

## Workflow: Four-Stage Elasticity

Consult [`manifest.yaml`](./manifest.yaml) to load only the reference files matching the active task stage.

### 0. Onboarding & Profile Resolution (First Run Only)
- Check whether `.research-collab/profile.yaml` already exists in the target research workspace.
- If missing, silently inspect workspace files (`.tex`, `.md`, `.bib`, `catalog.json`, `.research-collab/exemplars/`, code imports).
  - **Fast Path**: If domain, language/carrier, and active stage are unambiguous, print a **1-line detection banner** (letting the author override anytime) and proceed immediately without blocking.
  - **3-Question Choice Card**: If ambiguous or brand-new, follow [`references/onboarding-and-tasting.md`](./references/onboarding-and-tasting.md) to present **at most 3 multiple-choice questions** (using the host's native interactive `ask_question` / `AskUserQuestion` widget when available, or a 1-screen `1A 2A 3A` Markdown card), then write `.research-collab/profile.yaml`.
  - If `.research-collab/exemplars/` contains papers, run `exemplar_rag.py ingest` to compile `style_dna.md`, protected terminology, and rhetorical slices.

### 1. Stage `Explore` — Hypothesis & Computation Probing
- **Prose & formatting gates are SILENCED** during `Explore`. Focus strictly on four-tier scientific vetting:
  1. Implementation & geometric/boundary artifact check;
  2. Null-model calibration (e.g., AR(1)/IAAFT, permutation, placebo, or random seed baseline) reporting effect size alongside $p$/CI;
  3. Holdout / independent dataset or sensitivity cross-check;
  4. First-principles physical/domain utility check (can a domain reviewer verify the claim visually from primary observables in 10 seconds?).

### 2. Stage `Verify & Handover` — Penetration Audit & Handover Narrative Bridge
- **Read-Only First on Existing Drafts**: When auditing or revising an existing manuscript/chapter, perform a full end-to-end **read-only penetration audit** first (checking top-level causal closure, section weight balance, directional citation accuracy, and text-figure consistency). Present a concise **Diagnosis + Author Decision Checklist** and wait for sign-off before making sweeping prose edits.
- **Handover Narrative Bridge**: Before major thesis consolidation or advisor/journal submission, follow [`references/handover-and-redteam.md`](./references/handover-and-redteam.md) to deliver a plain-spoken end-to-end narrative + explicit statistical soft spots / retired lines + open decision items so the human author maintains full command.

### 3. Stage `Prototype` — Single Sample & Just-in-Time A/B Tasting
- **Single Sample Figure Gate**: Before batch-generating a multi-figure suite, deliver **1 complete publication-grade sample figure** for visual sign-off.
- **Just-in-Time A/B Tasting**: When 1D visual encoding, color palette, or prose density preferences are unsettled, generate `2` concrete mini-samples on **real verified data or the actual opening paragraph** (never dummy data), record the chosen option in `.research-collab/profile.yaml`, and archive unused previews.

### 4. Stage `Draft, Red-Team & Rebuttal` — Exemplar-Aligned Writing & Hard Gates
- **Rhetorical Exemplar Grounding**: Before drafting a high-stakes section, query `exemplar_rag.py query --move <move>` to align sentence rhythm, hedging calibration, and figure-callout style (**never copy exemplar facts, numbers, or citations**).
- **Automated Pre-Delivery Gate**: Run `manuscript_audit.py` on the draft/script and fix all `[INVARIANT]` failures (`0 FAIL`) *before* handing the draft to the user.
- **Cold-Start Reader Blind Test**: For full chapters or rebuttals, dispatch a fresh read-only subagent (with zero prior chat history) to read *only* the draft + figures and flag undefined leaps, spoiler leaks into later chapters/papers, or unconvincing claims.
- **Multi-Paper to Thesis Consolidation**: Unify terminology via the Terminology Ledger, enforce strictly forward figure numbering, and ensure earlier chapter outlooks raise open questions from current evidence without spoiling later chapters' conclusions.

## Utility Scripts

All helper scripts write structured JSON/Markdown to `--output` files to preserve context window budget:

```bash
# 1. Ingest exemplar papers (.md/.tex/.txt/.pdf) -> style_dna.md + exemplar_slices.jsonl
python3 <skill_dir>/scripts/exemplar_rag.py ingest \
  --input-dir .research-collab/exemplars \
  --output-dir .research-collab

# 2. Retrieve few-shot rhetorical slices (--limit and --output are required)
python3 <skill_dir>/scripts/exemplar_rag.py query \
  --store .research-collab/exemplar_slices.jsonl \
  --move intro_gap_framing \
  --limit 3 \
  --output .research-collab/retrieved_slices.json

# 3. Manage scoped episodic lessons with SHA-256 staleness tracking
python3 <skill_dir>/scripts/exemplar_rag.py lesson-audit \
  --lessons .research-collab/lessons.jsonl \
  --workspace . \
  --output .research-collab/lessons_status.json

# 4. Run multi-carrier mathematical, typographical, citation 1:1 & plot-AST audit
python3 <skill_dir>/scripts/manuscript_audit.py \
  --profile manuscript_zh \
  --preset <skill_dir>/presets/general-stem.yaml \
  --target path/to/draft.md \
  --output .research-collab/audit_report.json
```

## Dynamic Memory & Anti-Ossification

Follow [`references/anti-ossification-memory.md`](./references/anti-ossification-memory.md) to evolve `.research-collab/lessons.jsonl`. When a heuristic is overridden `>= 2` times by the author, narrow its condition or retire it rather than piling on conflicting rules.

## Common Mistakes

1. **Keyword RAG on Exemplars**: Never query exemplars by research-topic keywords without fact isolation—query by **rhetorical move** so only syntax, cadence, and hedging transfer.
2. **Policing `Explore` Notes**: Never run prose blacklists on working `STATE.md`, `LOG.md`, `NOTE.md`, or exploratory scripts.
3. **Blind Global Word Substitution**: Always mask longer legitimate domain compounds (`protected_terms`) before checking banned calques or workshop shorthand.
