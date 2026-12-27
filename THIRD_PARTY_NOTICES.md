# Third-Party Notices and Architectural Acknowledgments

`research-collab-skill` is an original open-source implementation licensed under the MIT License. Its collaboration workflow and anti-ossification design draw conceptual inspiration from the following open-source agent skill projects and scholarly works (no third-party source code is bundled):

1. **Anthropic Agent Skills (`doc-coauthoring`, `skill-creator`)** — Apache License 2.0  
   Conceptual inspiration for unstructured context dumping, cold-start reader blind testing, and degree-of-freedom calibration in skill authoring.
2. **Matt Pocock Skills (`grill-me` / `grill-with-docs`)** — MIT License  
   Conceptual inspiration for reading workspace documents before asking high-leverage frontier questions with recommended defaults.
3. **Nature-Skills (`nature-writing`, `nature-reviewer`, `nature-response`)** — Apache License 2.0  
   Conceptual inspiration for multi-axis fragment routing (`manifest.yaml`), document-wide terminology ledgers, and `AUTHOR_INPUT_NEEDED` zero-fabrication rebuttal tracking.
4. **Humanizer-ZH** — MIT License  
   Conceptual inspiration for preserving factual certainty over stylistic smoothing and treating AI-trope lists as diagnostic cues rather than blind global replacements.
5. **K-Dense Scientific Visualization Skill** — MIT License  
   Conceptual reference for truthful, accessible scientific figure auditing (see `arXiv:2609.00065`).
6. **LLM-Wiki (`jackwener/llm-wiki`)** — Apache License 2.0  
   Conceptual inspiration for three-tier reading provenance (`metadata` / `abstract` / `located-text-reading`) and zero premature search infrastructure bloat.
7. **Academic Foundations on Dynamic Agent Memory**:
   - Suzgun et al. (2025), *Dynamic Cheatsheet: Test-Time Learning with Adaptive Memory* (`arXiv:2504.07952`).
   - Wang et al. (2024), *Agent Workflow Memory* (`arXiv:2409.07429`).
