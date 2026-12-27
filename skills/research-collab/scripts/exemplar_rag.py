#!/usr/bin/env python3
"""Style-DNA distiller, Rhetorical-Move Exemplar RAG, and Metabolic Lesson Manager.

Stdlib-first CLI tool for `research-collab`:
  1. `ingest`       : Parses exemplar papers (.md/.tex/.txt, plus .pdf if PyMuPDF is installed),
                      compiles `<3 KB` `style_dna.md` + `terminology_ledger.json`, and writes
                      rhetorically tagged paragraphs to `exemplar_slices.jsonl`.
  2. `query`        : Retrieves few-shot slices by `--move` (and optional `--lang` / `--hint`
                      character N-gram similarity) with strict fact-isolation metadata.
  3. `lesson-add`   : Records a scoped, stage-gated episodic lesson anchored by file SHA-256.
  4. `lesson-audit` : Flags `needs_review` when anchored files drift and flags retirement
                      candidates when `override_count >= 2`.
  5. `lesson-retire`: Marks an overridden or obsolete lesson as `retired` (or increments override).
"""

from __future__ import annotations

import argparse
import collections
import datetime as dt
import hashlib
import json
import math
import re
import statistics
import sys
from pathlib import Path

VALID_MOVES: tuple[str, ...] = (
    "intro_gap_framing",
    "method_boundary",
    "result_comparison",
    "null_result_caveat",
    "caption_multipanel",
    "discussion_synthesis",
    "rebuttal_response",
)

FACT_ISOLATION_NOTICE = (
    "STRICT STYLE-ONLY EXEMPLARS: Imitate sentence cadence, hedging calibration, "
    "transition logic, and figure-callout grammar ONLY. NEVER copy numbers, dataset "
    "names, geographic/system entities, or bibliographic citations from these slices."
)

_CJK_RE = re.compile(r"[\u4e00-\u9fff]")
_NUM_TOKEN_RE = re.compile(r"(?<![A-Za-z_])[+-−]?\d+(?:\.\d+)?%?")
_SENT_SPLIT_RE = re.compile(r"(?<=[。！？!?])\s*|(?<=[.;])\s+(?=[A-Z\u4e00-\u9fff])")
_CJK_COMPOUND_RE = re.compile(r"[\u4e00-\u9fff]{3,7}")
_EN_ACRONYM_RE = re.compile(r"\b[A-Z][A-Za-z0-9-]{2,12}\b")

_STOP_CJK_SUBSTRS = (
    "表明", "显示", "因此", "然而", "此外", "进一步", "显著", "结果", "分析", "研究",
    "其中", "通过", "由于", "可以", "以及", "主要", "不同", "相对", "一致", "如图",
)


def sha256_path(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def detect_lang(text: str) -> str:
    cjk_count = len(_CJK_RE.findall(text))
    return "zh" if cjk_count >= max(8, len(text) // 10) else "en"


def read_document_text(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in {".md", ".txt", ".tex"}:
        raw = path.read_text(encoding="utf-8", errors="replace")
        if suffix == ".tex":
            # Strip LaTeX comments while preserving escaped \%
            raw = re.sub(r"(?<!\\)%.*$", "", raw, flags=re.MULTILINE)
        return raw
    if suffix == ".pdf":
        try:
            import pymupdf  # type: ignore
        except ImportError:
            try:
                import fitz as pymupdf  # type: ignore
            except ImportError as exc:
                raise RuntimeError(
                    f"Cannot read PDF '{path.name}': install optional dependency `pymupdf` "
                    "or provide `.md`/`.tex`/`.txt` exemplars."
                ) from exc
        chunks: list[str] = []
        with pymupdf.open(path) as doc:
            for page in doc:
                chunks.append(page.get_text("text"))
        return "\n\n".join(chunks)
    raise ValueError(f"Unsupported exemplar file extension: {path}")


def classify_rhetorical_move(paragraph: str, active_heading: str) -> str:
    h = active_heading.lower()
    p = paragraph.strip()
    pl = p.lower()

    # 1. Explicit rebuttal cues
    if any(k in h for k in ("reviewer", "referee", "response", "审稿", "回复")) or re.match(
        r"^(response|reply|we thank the reviewer|感谢审稿)", pl
    ):
        return "rebuttal_response"

    # 2. Multi-panel figure captions
    if re.match(r"^(fig\.?|figure|图)\s*\d+", pl) and (
        re.search(r"\([a-d]\)|[a-d]\)|（[a-d]）", pl) or len(p) >= 80
    ):
        return "caption_multipanel"

    # 3. Null-result / limitation / caveat framing
    if any(
        k in pl
        for k in (
            "not statistically significant",
            "no significant",
            "limitation",
            "caveat",
            "remains uncertain",
            "insufficient power",
            "未达显著",
            "不显著",
            "局限",
            "尚不能",
            "需指出的是",
            "功效不足",
        )
    ):
        return "null_result_caveat"

    # 4. Heading-guided classification
    if any(k in h for k in ("method", "data", "setup", "experimental", "资料", "方法", "数据", "实验设置")):
        return "method_boundary"
    if any(k in h for k in ("intro", "background", "motivation", "引言", "背景", "问题的提出")):
        return "intro_gap_framing"
    if any(k in h for k in ("discuss", "conclu", "outlook", "summary", "讨论", "结论", "总结", "展望")):
        return "discussion_synthesis"
    if any(k in h for k in ("result", "evaluation", "ablation", "结果", "诊断", "对比", "评测")):
        return "result_comparison"

    # 5. Signal-phrase fallback for unheaded letters / short communications
    if any(
        k in pl
        for k in (
            "however, it remains unclear",
            "here we show",
            "yet few studies",
            "in this study",
            "然而",
            "目前尚不清楚",
            "本文聚焦",
            "本章围绕",
        )
    ):
        return "intro_gap_framing"
    if any(
        k in pl
        for k in (
            "we apply",
            "is masked",
            "we evaluate on",
            "hyperparameter",
            "filter",
            "采用",
            "掩膜",
            "定义为",
            "检验方法",
        )
    ):
        return "method_boundary"
    if any(k in pl for k in ("fig.", "figure ", "table ", "图 ", "表 ", "p <", "p =", "±")):
        return "result_comparison"
    return "discussion_synthesis"


def split_into_paragraphs(raw: str) -> list[tuple[str, str]]:
    heading = "general"
    out: list[tuple[str, str]] = []
    blocks = re.split(r"\n\s*\n+", raw)
    for blk in blocks:
        text = blk.strip()
        if not text:
            continue
        first_line = text.splitlines()[0].strip()
        if first_line.startswith("#") or re.match(r"^\\(sub)*section\*?\{", first_line):
            heading = re.sub(r"^[#\\\s]+|\{|\}", "", first_line).strip()
            rest = "\n".join(text.splitlines()[1:]).strip()
            if not rest:
                continue
            text = rest
        # Skip code fences, tables, or ultra-short fragments (22+ chars for CJK, 45+ chars for Latin)
        min_chars = 22 if len(_CJK_RE.findall(text)) >= 10 else 45
        if text.startswith("```") or text.startswith("|") or len(text) < min_chars:
            continue
        compact = re.sub(r"\s+", " ", text)
        out.append((heading, compact))
    return out


def char_ngrams(text: str, ns: tuple[int, ...] = (2, 3)) -> collections.Counter[str]:
    norm = re.sub(r"\s+", "", text.lower())
    counts: collections.Counter[str] = collections.Counter()
    for n in ns:
        for i in range(max(0, len(norm) - n + 1)):
            counts[norm[i : i + n]] += 1
    return counts


def cosine_counter(a: collections.Counter[str], b: collections.Counter[str]) -> float:
    if not a or not b:
        return 0.0
    common = set(a) & set(b)
    num = sum(a[k] * b[k] for k in common)
    den = math.sqrt(sum(v * v for v in a.values())) * math.sqrt(sum(v * v for v in b.values()))
    return num / den if den > 0 else 0.0


def cmd_ingest(args: argparse.Namespace) -> int:
    in_dir = Path(args.input_dir)
    out_dir = Path(args.output_dir)
    if not in_dir.is_dir():
        raise FileNotFoundError(f"Exemplar input directory does not exist: {in_dir}")
    out_dir.mkdir(parents=True, exist_ok=True)

    files = sorted(
        p for p in in_dir.rglob("*") if p.is_file() and p.suffix.lower() in {".md", ".tex", ".txt", ".pdf"}
    )
    if not files:
        raise ValueError(f"No .md/.tex/.txt/.pdf exemplar files found in {in_dir}")

    slices: list[dict[str, object]] = []
    sent_lengths_zh: list[int] = []
    sent_lengths_en: list[int] = []
    total_units = 0
    total_numbers = 0
    cjk_terms: collections.Counter[str] = collections.Counter()
    en_terms: collections.Counter[str] = collections.Counter()
    move_counts: collections.Counter[str] = collections.Counter()

    for fpath in files:
        raw = read_document_text(fpath)
        paragraphs = split_into_paragraphs(raw)
        for idx, (heading, para) in enumerate(paragraphs):
            lang = detect_lang(para)
            move = classify_rhetorical_move(para, heading)
            move_counts[move] += 1
            slices.append(
                {
                    "slice_id": f"{fpath.stem}::p{idx:03d}",
                    "source": fpath.name,
                    "heading": heading,
                    "move": move,
                    "lang": lang,
                    "char_len": len(para),
                    "text": para,
                }
            )
            total_numbers += len(_NUM_TOKEN_RE.findall(para))
            if lang == "zh":
                hanzi = _CJK_RE.findall(para)
                total_units += max(1, len(hanzi))
                for s in _SENT_SPLIT_RE.split(para):
                    hz = len(_CJK_RE.findall(s))
                    if hz >= 8:
                        sent_lengths_zh.append(hz)
                for m in _CJK_COMPOUND_RE.findall(para):
                    if not any(sw in m for sw in _STOP_CJK_SUBSTRS):
                        cjk_terms[m] += 1
            else:
                words = para.split()
                total_units += max(1, len(words))
                for s in _SENT_SPLIT_RE.split(para):
                    wc = len(s.split())
                    if wc >= 5:
                        sent_lengths_en.append(wc)
            for acr in _EN_ACRONYM_RE.findall(para):
                if acr not in {"The", "This", "Fig", "Figure", "Table", "Section", "However"}:
                    en_terms[acr] += 1

    slices_path = out_dir / "exemplar_slices.jsonl"
    with slices_path.open("w", encoding="utf-8") as f:
        for row in slices:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    protected_candidates = [
        t for t, c in cjk_terms.most_common(35) if c >= 2
    ] + [t for t, c in en_terms.most_common(25) if c >= 2]
    ledger_path = out_dir / "terminology_ledger.json"
    ledger_payload = {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source_count": len(files),
        "protected_terms": protected_candidates[:45],
    }
    ledger_path.write_text(json.dumps(ledger_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    num_per_1k = (total_numbers * 1000.0 / total_units) if total_units else 0.0
    zh_summary = (
        f"median `{int(statistics.median(sent_lengths_zh))}` Hanzi "
        f"(mean `{statistics.mean(sent_lengths_zh):.1f}`, max `{max(sent_lengths_zh)}`)"
        if sent_lengths_zh
        else "N/A (no Chinese exemplar paragraphs)"
    )
    en_summary = (
        f"median `{int(statistics.median(sent_lengths_en))}` words "
        f"(mean `{statistics.mean(sent_lengths_en):.1f}`, max `{max(sent_lengths_en)}`)"
        if sent_lengths_en
        else "N/A (no English exemplar paragraphs)"
    )

    dna_lines = [
        "# Distilled Exemplar Style DNA",
        "",
        f"- **Exemplars ingested**: `{len(files)}` files (`{len(slices)}` rhetorical slices)",
        f"- **Chinese sentence cadence**: {zh_summary}",
        f"- **English sentence cadence**: {en_summary}",
        f"- **Numeric density**: `{num_per_1k:.1f}` numeric tokens per 1,000 Hanzi/words",
        "- **Rhetorical move coverage**: "
        + ", ".join(f"`{m}` ({move_counts[m]})" for m in VALID_MOVES if move_counts[m] > 0),
        "- **Top domain terms protected**: "
        + (", ".join(f"`{t}`" for t in protected_candidates[:18]) or "(none detected)"),
        "",
        "## Usage Guardrail",
        FACT_ISOLATION_NOTICE,
    ]
    dna_path = out_dir / "style_dna.md"
    dna_path.write_text("\n".join(dna_lines) + "\n", encoding="utf-8")

    print(
        f"Success! Ingested {len(files)} exemplars ({len(slices)} slices). "
        f"Outputs written to: {dna_path}, {ledger_path}, {slices_path}"
    )
    return 0


def cmd_query(args: argparse.Namespace) -> int:
    store = Path(args.store)
    if not store.is_file():
        raise FileNotFoundError(f"Exemplar slice store not found: {store}")
    if args.move != "any" and args.move not in VALID_MOVES:
        raise ValueError(f"Unknown --move '{args.move}'. Choose from: {('any', *VALID_MOVES)}")
    if args.limit <= 0:
        raise ValueError("--limit must be a positive integer")

    rows = [json.loads(line) for line in store.read_text(encoding="utf-8").splitlines() if line.strip()]
    pool = [
        r
        for r in rows
        if (args.move == "any" or r.get("move") == args.move)
        and (args.lang == "any" or r.get("lang") == args.lang)
    ]

    if args.hint:
        q_vec = char_ngrams(args.hint)
        scored = sorted(
            pool,
            key=lambda r: cosine_counter(q_vec, char_ngrams(str(r.get("text", "")))),
            reverse=True,
        )
        selected = scored[: args.limit]
    else:
        # Diversify across exemplar sources when no structural hint is supplied
        selected = []
        seen_sources: set[str] = set()
        for pass_idx in (0, 1):
            for r in pool:
                if len(selected) >= args.limit:
                    break
                src = str(r.get("source", ""))
                if pass_idx == 0 and src in seen_sources:
                    continue
                if r not in selected:
                    selected.append(r)
                    seen_sources.add(src)

    payload = {
        "fact_isolation_notice": FACT_ISOLATION_NOTICE,
        "requested_move": args.move,
        "requested_lang": args.lang,
        "total_matching_pool": len(pool),
        "returned_count": len(selected),
        "slices": selected,
    }
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Success! Retrieved {len(selected)}/{len(pool)} slices written to: {out_path}")
    return 0


def cmd_lesson_add(args: argparse.Namespace) -> int:
    lessons_path = Path(args.lessons)
    lessons_path.parent.mkdir(parents=True, exist_ok=True)
    existing: list[dict[str, object]] = []
    if lessons_path.is_file():
        existing = [json.loads(l) for l in lessons_path.read_text(encoding="utf-8").splitlines() if l.strip()]

    anchor_sha = None
    if args.anchor_file:
        ap = Path(args.anchor_file)
        if not ap.is_file():
            raise FileNotFoundError(f"Anchor file not found: {ap}")
        anchor_sha = sha256_path(ap)

    lesson_id = f"L-{len(existing) + 1:03d}"
    entry = {
        "id": lesson_id,
        "created_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "rule": args.rule,
        "scope": args.scope,
        "stage": args.stage,
        "escape_hatch": args.escape_hatch,
        "anchor_file": args.anchor_file,
        "source_sha256": anchor_sha,
        "override_count": 0,
        "status": "active",
    }
    existing.append(entry)
    with lessons_path.open("w", encoding="utf-8") as f:
        for row in existing:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"Success! Added lesson {lesson_id} to: {lessons_path}")
    return 0


def cmd_lesson_audit(args: argparse.Namespace) -> int:
    lessons_path = Path(args.lessons)
    ws = Path(args.workspace)
    rows: list[dict[str, object]] = []
    if lessons_path.is_file():
        rows = [json.loads(l) for l in lessons_path.read_text(encoding="utf-8").splitlines() if l.strip()]

    needs_review: list[str] = []
    retire_candidates: list[str] = []
    for r in rows:
        if r.get("status") == "retired":
            continue
        anchor = r.get("anchor_file")
        expected_sha = r.get("source_sha256")
        if isinstance(anchor, str) and anchor and expected_sha:
            ap = Path(anchor) if Path(anchor).is_absolute() else (ws / anchor)
            if not ap.is_file() or sha256_path(ap) != expected_sha:
                r["status"] = "needs_review"
                needs_review.append(str(r["id"]))
        if int(r.get("override_count", 0)) >= 2:
            retire_candidates.append(str(r["id"]))

    if lessons_path.is_file():
        with lessons_path.open("w", encoding="utf-8") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")

    report = {
        "total_lessons": len(rows),
        "active_lessons": [r for r in rows if r.get("status") == "active"],
        "needs_review_ids": needs_review,
        "retirement_candidate_ids": retire_candidates,
    }
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"Success! Audited {len(rows)} lessons (needs_review={len(needs_review)}, "
        f"retire_candidates={len(retire_candidates)}). Report written to: {out_path}"
    )
    return 0


def cmd_lesson_retire(args: argparse.Namespace) -> int:
    lessons_path = Path(args.lessons)
    if not lessons_path.is_file():
        raise FileNotFoundError(f"Lessons file not found: {lessons_path}")
    rows = [json.loads(l) for l in lessons_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    matched = False
    for r in rows:
        if r.get("id") == args.id:
            matched = True
            r["override_count"] = int(r.get("override_count", 0)) + 1
            if args.retire_now or int(r["override_count"]) >= 2:
                r["status"] = "retired"
    if not matched:
        raise KeyError(f"Lesson ID '{args.id}' not found in {lessons_path}")
    with lessons_path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"Success! Updated lesson {args.id} in: {lessons_path}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Rhetorical Exemplar RAG & Metabolic Lesson CLI.")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_ing = sub.add_parser("ingest", help="Distill style_dna.md and rhetorical slices from exemplars.")
    p_ing.add_argument("--input-dir", required=True, help="Directory of exemplar .md/.tex/.txt/.pdf files")
    p_ing.add_argument("--output-dir", required=True, help="Output directory (e.g. .research-collab)")
    p_ing.set_defaults(func=cmd_ingest)

    p_qry = sub.add_parser("query", help="Retrieve style-only exemplar slices by rhetorical move.")
    p_qry.add_argument("--store", required=True, help="Path to exemplar_slices.jsonl")
    p_qry.add_argument("--move", required=True, help=f"Rhetorical move: any | {' | '.join(VALID_MOVES)}")
    p_qry.add_argument("--lang", default="any", choices=("any", "zh", "en"), help="Language filter")
    p_qry.add_argument("--hint", default="", help="Optional structural phrase cue for character N-gram ranking")
    p_qry.add_argument("--limit", type=int, required=True, help="Maximum slices to return (required)")
    p_qry.add_argument("--output", required=True, help="Output JSON file path (required)")
    p_qry.set_defaults(func=cmd_query)

    p_add = sub.add_parser("lesson-add", help="Add a scoped episodic lesson with SHA-256 file anchor.")
    p_add.add_argument("--lessons", required=True, help="Path to lessons.jsonl")
    p_add.add_argument("--rule", required=True, help="Concise heuristic or project lesson")
    p_add.add_argument("--scope", default="paper-local", choices=("paper-local", "domain", "global-candidate"))
    p_add.add_argument("--stage", default="draft_rebuttal", choices=("prototype", "draft_rebuttal"))
    p_add.add_argument("--escape-hatch", default="", help="Explicit exception condition")
    p_add.add_argument("--anchor-file", default="", help="Optional path to anchored manuscript/config file")
    p_add.set_defaults(func=cmd_lesson_add)

    p_aud = sub.add_parser("lesson-audit", help="Audit lessons for SHA-256 staleness and override retirement.")
    p_aud.add_argument("--lessons", required=True, help="Path to lessons.jsonl")
    p_aud.add_argument("--workspace", default=".", help="Workspace root for relative anchor paths")
    p_aud.add_argument("--output", required=True, help="Output JSON status file")
    p_aud.set_defaults(func=cmd_lesson_audit)

    p_ret = sub.add_parser("lesson-retire", help="Record an author override or retire a lesson.")
    p_ret.add_argument("--lessons", required=True, help="Path to lessons.jsonl")
    p_ret.add_argument("--id", required=True, help="Lesson ID (e.g. L-001)")
    p_ret.add_argument("--retire-now", action="store_true", help="Immediately mark retired")
    p_ret.set_defaults(func=cmd_lesson_retire)

    return p


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return int(args.func(args))


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(1)
