# Zero-Fatigue Two-Beat Onboarding & Just-in-Time Tasting Protocol

Long fill-in-the-blank questionnaires cause immediate setup fatigue, and picking abstract chart colors or prose rules *before* seeing real data produces brittle guesses. Follow this **two-beat** onboarding flow.

---

## Beat 0: Silent Workspace Sniffing (Zero-Question Fast Path)

1. Check `.research-collab/profile.yaml`. If present, load it silently (resolving legacy preset aliases `earth-physical-fields` / `general-stem` $\rightarrow$ `stem-research-and-thesis` and `cs-ai-systems` $\rightarrow$ `engineering-project-showcase` transparently).
2. Read-only scan the top 2 workspace levels:
   - **Carrier signals**: `*.tex` / `*.bib` (`manuscript_en_tex`), `PAPER*.md` / `*CHAPTER*.md` (`manuscript_zh`), `*.pptx` (`ppt_zh`), `README.md` / `BENCHMARK*.md` (`showcase_zh`), figure scripts (`plot_py`).
   - **Track signals**: physical/statistical libraries (`xarray`, `netcdf4`, `scipy`, `statsmodels`) $\rightarrow$ `stem-research-and-thesis`; systems/service stacks (`torch`, `triton`, `cuda`, `fastapi`, `docker`, `grpc`, `go.mod`, `Cargo.toml`) $\rightarrow$ `engineering-project-showcase`.
   - **Exemplar folder**: `.research-collab/exemplars/`.
3. When `domain`, `deliverable`, and `style_mode` are unambiguous, emit **1 confirmation line** (e.g., *"Detected: [Hardcore Engineering Showcase | showcase_zh + plot_py | Pack B]. Proceeding—reply anytime to adjust."*) and begin work immediately.

---

## Beat 1: 3-Question Multiple-Choice Card (New or Ambiguous Workspaces Only)

Ask **at most 3 multiple-choice questions** in one turn:
- **Antigravity**: call `ask_question` (`is_multi_select: false`, mark `(Recommended)` on the best-fit option).
- **Claude Code**: call `AskUserQuestion`.
- **Codex CLI / Cursor / Terminal**: print a 1-screen Markdown card accepting shorthand replies like `1A 2A 3A` or `default`.

### Canonical 3 Questions

1. **Primary Track & Evidence Paradigm (`preset`)**
   - `(Recommended)` *[auto-ranked]* **Pack A — STEM Research & Master's/PhD Thesis** (`stem-research-and-thesis`: 2D observable fields vs. parametric null-model envelopes, 1D open thin axes, one-time Methods sealing, three-tier epistemic certainty)
   - **Pack B — Hardcore Engineering Showcase & Technical Defense** (`engineering-project-showcase`: zero-cost strong baseline map, trust-boundary diagrams, Amdahl step-by-step ablation tables, multi-load P50/P95/P99 & pre-frozen quality gates)

2. **Active Deliverable Carrier (`deliverable`)**
   - `Chinese Manuscript / Thesis Chapter + Publication Figures` (`manuscript_zh` + `plot_py`)
   - `English LaTeX Journal / Conference Paper` (`manuscript_en_tex` + `plot_py`)
   - `Engineering Architecture Review / Flagship README / Resume Brief` (`showcase_zh` / `resume_brief`)
   - `Academic or Technical Defense Slide Deck` (`ppt_zh`)
   - `Exploratory Computation & Baseline Probing Only` (`explore`: prose and formatting gates silenced)

3. **Style, Terminology & Scope Alignment (`style_mode`)**
   - `(Recommended) Exemplar Auto-Alignment`: Distill 3–8 exemplar papers or flagship reports in `.research-collab/exemplars/` into `style_dna.md` + protected `terminology_ledger.json`
   - `Clean Starter Pack`: Start directly with Pack A or Pack B (`--scope pack`)
   - `Global Invariants Only`: Enforce only zero-false-positive math, typography, citation `1:1`, and OOXML/AST physical checks (`--scope global`)

Write `.research-collab/profile.yaml` as JSON-compatible YAML (supporting optional path-based `subscopes` so monorepos can bind sub-directories to distinct rules without hardcoding paths in public scripts):

```json
{
  "preset": "stem-research-and-thesis",
  "deliverable": "manuscript_zh",
  "stage": "draft_rebuttal",
  "style_mode": "exemplar_rag",
  "visual_tasting_choice": null,
  "prose_tasting_choice": null,
  "protected_terms": [],
  "subscopes": {
    "slides": {
      "path_prefix": "slides",
      "deliverable": "ppt_zh"
    }
  }
}
```

---

## Beat 2: Just-in-Time Real-Data A/B Tasting (First Figure or Opening Section)

Never ask abstract upfront questions about spine thickness, legend placement, or sentence density. The first time a major figure family or prose section is drafted while `visual_tasting_choice` / `prose_tasting_choice` is `null`:

1. Render **2 concrete mini-samples (`Option A` vs. `Option B`) on the author's real verified numbers or actual opening paragraph** (never synthetic dummy values):
   - *Visual*: `Option A` (open detached thin axes, muted context, direct inline callouts; compact borderless legend escape hatch when subplot width `< 80 mm`) vs. `Option B` (compact framed journal panel with dual-encoded legend).
   - *Prose*: `Option A` (domain-entity-first plain narrative paragraph) vs. `Option B` (ultra-dense claim-first technical cadence).
2. Record the author's choice in `.research-collab/profile.yaml` and move unused preview scripts to `archive_style_previews/` to keep the working tree clean.
