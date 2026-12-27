# Zero-Fatigue Two-Beat Onboarding & Just-in-Time Tasting Protocol

People dislike long open-ended fill-in-the-blank questionnaires, and choosing abstract chart colors or prose rules *before* seeing real data produces brittle guesses. Use this **two-beat** protocol instead.

---

## Beat 0: Silent Workspace Sniffing (Zero-Question Fast Path)

Before asking any question:
1. Check `.research-collab/profile.yaml`. If present, load it silently and proceed.
2. Scan the project directory (read-only, top 2 levels):
   - Manuscript format: `*.tex`, `PAPER*.md`, `*CHAPTER*.md`, `*.bib`, `catalog.json`.
   - Domain signals: `cartopy`/`xarray`/`netcdf4` (`earth-physical-fields`), `torch`/`vllm`/`fastapi`/`docker` (`cs-ai-systems`), etc.
   - Exemplar folder: `.research-collab/exemplars/`.
3. If all three axes (`domain`, `deliverable`, `style_source`) are clear from existing files, emit **1 confirmation line** (e.g., *"Detected: [Earth/Physical Fields | Chinese Thesis + English Figures | Exemplar-Aligned]. Proceeding—reply anytime to adjust."*) and start working immediately.

---

## Beat 1: 3-Question Multiple-Choice Card (New or Ambiguous Projects Only)

Ask **at most 3 multiple-choice questions** in a single batch:
- **Host UI Adaptation**:
  - In **Antigravity**: call the native `ask_question` tool (`is_multi_select: false`, put `(Recommended)` on the best-fit option).
  - In **Claude Code**: call `AskUserQuestion`.
  - In **Codex CLI / Terminal**: print the compact 1-screen Markdown card below so the author can reply `1A 2A 3A` or `default`.

### Canonical 3 Questions

1. **Research Domain & Primary Evidence Form (`domain`)**
   - `(Recommended)` *[auto-ranked from workspace]* **Physical / Earth / Engineering Continuous Fields** (`earth-physical-fields`: spatial maps/profiles, conservation masks, null-model spectra)
   - **CS / AI / Systems Engineering** (`cs-ai-systems`: architecture diagrams, matched-budget ablations, P50/P95/P99 latency/throughput)
   - **General STEM / Experimental & Quantitative Science** (`general-stem`: primary observables, effect sizes & CIs, strict association-vs-causation hedging)

2. **Target Deliverable & Language Register (`deliverable`)**
   - `(Recommended) Chinese Thesis / Chapter + English Publication Figures` (`manuscript_zh` + `plot_py`: asymmetric bilingual register—object-first Chinese headings + concise English figure labels)
   - `English Journal / Conference Manuscript` (`manuscript_en_tex`: active-voice topic sentences, tight word/number budget)
   - `Chinese Core Journal Manuscript` (`manuscript_zh`: native paragraph cadence + statutory SI unit formatting)
   - `Exploratory Computation & Storyline Only` (`explore`: silence prose/typography gates until findings stabilize)

3. **Style, Terminology & Aesthetic Alignment (`style_mode`)**
   - `(Recommended) Exemplar Auto-Alignment`: Drop 3–8 target-journal or advisor papers into `.research-collab/exemplars/`; automatically distill `style_dna.md`, protected terminology, and rhetorical move slices
   - `Clean Domain Preset`: Start immediately with the built-in de-jargoned preset (`presets/<domain>.yaml`)
   - `Minimal Invariant Mode`: Enforce only data/citation provenance and universal math/typography checks without prose-style opinionation

Save the resolved configuration to `.research-collab/profile.yaml` (JSON-compatible YAML):

```json
{
  "domain": "earth-physical-fields",
  "deliverable": "manuscript_zh",
  "stage": "draft_rebuttal",
  "style_mode": "exemplar_rag",
  "preset": "earth-physical-fields",
  "visual_tasting_choice": null,
  "prose_tasting_choice": null
}
```

---

## Beat 2: Just-in-Time A/B Sample Tasting (Triggered on First Real Figure or Opening Section)

Never ask abstract questions about spine thickness, label leader lines, or sentence cadence up front. Instead, the **first time** a new 1D figure type or major prose chapter is drafted (and `visual_tasting_choice` / `prose_tasting_choice` is still `null`):

1. Render **2 concrete mini-samples (`Option A` vs `Option B`) using the author's real verified cache data or actual opening paragraph** (never synthetic placeholder numbers):
   - *Visual example*: `Option A` (open thin axes, greyed context, direct inline value callouts) vs `Option B` (classic compact journal frame with colorblind-safe dual-encoded legend).
   - *Prose example*: `Option A` (native flagship journal object-first plain prose) vs `Option B` (ultra-compact Nature-family claim-first prose).
2. Once the author picks `A` or `B` (or a hybrid), record it in `.research-collab/profile.yaml` and archive unused preview scripts into `archive_style_previews/` so the workspace stays clean.
