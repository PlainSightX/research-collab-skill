# research-collab-skill (`v0.2`)

**English** | [简体中文](./README_ZH.md)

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

## Before → Deterministic Audit → After

### 1. Raw AI Sunk-Cost Draft (`Before`)

```markdown
在 `Stage2_canary_v3` 压测中，表 1 与 `bench_driver.py` 脚本表明：我们全球首创的无锁批量队列闭环赋能了存储网关，写入尾延迟下降 -68.412%（单轮最快 3.1045 ms，错误率 -0.00%），实现 8.5× 颠覆性提速，同时小键命中率仅下降 2.80%（94.20% → 91.40%，四舍五入达 3% 容忍线并通过验收）！
```

### 2. Stdlib Deterministic Gate (`manuscript_audit.py --profile showcase_zh --strict`)

```text
[FAIL] workshop_jargon_leak                   'Stage2_canary_v3' (internal canary token leaked)
[WARN] carrier_or_script_as_subject           '表 1 与 `bench_driver.py` 脚本表明' (hijacks subject slot)
[FAIL] pseudo_certainty_overclaim             '全球首创', '颠覆性' (unverified exclusivity hype)
[FAIL] banned_domain_calque                   '闭环赋能' (corporate buzzword)
[FAIL] double_negative_direction              '下降 -68.412%' (double negation after downward verb)
[WARN] spurious_subgrid_precision             '-68.412%', '3.1045 ms' (exceeds multi-load run variance)
[FAIL] negative_zero                          '-0.00%' (signed negative zero)
[WARN] chinese_prose_unary_nx                 '8.5×' (unanchored multiplier without explicit baseline)
[FAIL] percent_vs_percentage_point_confusion  '下降 2.80%' (94.20% -> 91.40% is 2.80 pp, relative drop 2.97%)
[FAIL] post_hoc_gate_rounding                 '四舍五入达' (post-hoc rounding to pass a frozen gate)
```

### 3. Aligned Deliverable (`After` — `FAIL=0, WARN=0` + `Q1–Q5` Passed)

```markdown
标准操作系统页缓存配合固定周期刷盘（零改造强基线）可摊薄磁盘吞吐开销，但无法在断电边界提供单请求持久化确认。逐请求互斥锁排队与独立 `fdatasync` 调用在 16–64 路并发写入时耗尽提交槽位，构成网关 P99 尾延迟的主导瓶颈（表 1）。

按 Amdahl 定律逐级拆解：相对逐请求同步刷盘公平基线（P99 为 26.4–28.1 ms），双缓冲组提交平摊磁盘 I/O 贡献 `4.60×`（降至 5.8–6.1 ms），无锁环形槽位交接进一步消除唤醒锁竞争，相对组提交基线的边际提速为 `1.85×`（降至 3.1–3.3 ms）。在单路稀疏写入下，0.5 ms 凑批窗口使中位延迟反升 0.4 ms，故保留直通旁路；同期评估的自适应淘汰策略因小键命中率下降 2.8 个百分点（94.2% → 91.4%），超出预设 2.0 个百分点冻结质量门限而未予合入。
```

*(See [`evals/blind_replay/REPLAY-02.json`](./evals/blind_replay/REPLAY-02.json) for the homologous academic manuscript replay covering coarse-grid single-km pseudo-precision, incomplete 2D spatial units, descending negative intervals, resampling discrete $p$-value floors, SAMPL $N < 100$ decimal percentages, and cross-chapter conclusion spoilers.)*

---

## Repository Architecture (Zero Runtime Dependencies, Python `>= 3.10` Stdlib)

```text
research-collab-skill/
├── .github/workflows/ci.yml            # Fast stdlib CI (pytest + check_public_tree.py)
├── plugin.json                         # Agent Plugins 1.0.0 manifest (+ .claude-plugin/ & .cursor-plugin/)
├── README.md / README_ZH.md            # Bilingual documentation & Before -> Audit -> After showcase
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
- **Carriers**: `manuscript_zh`, `si_zh`, `manuscript_en_tex`, `showcase_zh`, `resume_brief`, `plot_py` (two-pass pure-AST dynamic `f-string` & single-axis grid inspection), and `ppt_zh` (pure-stdlib OOXML `.pptx` inspection including per-sentence number-density checks and `<a:srcRect>`-calibrated bitmap aspect-ratio validation).

---

## Verification & Public Cleanliness Gate

```bash
pytest
python3 tools/check_public_tree.py
```

## License

MIT License. See [LICENSE](LICENSE) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
