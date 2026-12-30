#!/usr/bin/env python3
"""Style-DNA distiller, Rhetorical-Move Exemplar RAG, and Metabolic Lesson Manager.

Stdlib-first CLI tool for `research-collab` v0.2:
  1. `ingest`       : Parses exemplar documents (.md/.tex/.txt, plus .pdf if PyMuPDF is installed),
                      compiles `<3 KB` `style_dna.md` + pruned `terminology_ledger.json`, and writes
                      rhetorically tagged paragraphs to `exemplar_slices.jsonl`.
  2. `query`        : Retrieves few-shot slices across 8 cross-front rhetorical moves (with legacy
                      v0.1 move alias compatibility) and strict fact-isolation metadata.
  3. `lesson-add`   : Records a scoped, stage-gated episodic lesson anchored by file SHA-256.
  4. `lesson-audit` : Flags `needs_review` when anchored files drift and flags retirement
                      candidates when `override_count >= 2`.
  5. `lesson-retire`: Marks an overridden or promoted lesson as `retired` (supports
                      `--superseded-by <rule_id>` so promoted deterministic rules retire immediately).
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
    "method_justification",
    "results_finding_lead",
    "figure_callout_weave",
    "ablation_decomposition",
    "mechanistic_synthesis",
    "limitation_hedging",
    "thesis_chapter_bridge",
)

LEGACY_MOVE_ALIASES: dict[str, str] = {
    "method_boundary": "method_justification",
    "result_comparison": "results_finding_lead",
    "null_result_caveat": "limitation_hedging",
    "caption_multipanel": "figure_callout_weave",
    "discussion_synthesis": "mechanistic_synthesis",
    "rebuttal_response": "limitation_hedging",
}

REVERSE_LEGACY_MOVES: dict[str, set[str]] = {
    "method_justification": {"method_boundary"},
    "results_finding_lead": {"result_comparison"},
    "limitation_hedging": {"null_result_caveat", "rebuttal_response"},
    "figure_callout_weave": {"caption_multipanel"},
    "mechanistic_synthesis": {"discussion_synthesis"},
}

FACT_ISOLATION_NOTICE = (
    "STRICT STYLE-ONLY EXEMPLARS: Imitate sentence cadence, hedging calibration, "
    "transition logic, and figure-callout grammar ONLY. NEVER copy numbers, dataset "
    "names, geographic/system entities, or bibliographic citations from these slices."
)

_CJK_RE = re.compile(r"[\u4e00-\u9fff]")
_NON_CJK_SPLIT_RE = re.compile(r"[^\u4e00-\u9fff]+")
_NUM_TOKEN_RE = re.compile(r"(?<![A-Za-z_])[+-−]?\d+(?:\.\d+)?%?")
_SENT_SPLIT_RE = re.compile(r"(?<=[。！？!?；])\s*|(?<=[.;])\s+(?=[A-Z\u4e00-\u9fff])")
_EN_ACRONYM_RE = re.compile(r"\b[A-Z][A-Za-z0-9-]{2,14}\b")

# Phrase-chunking delimiters for unsegmented Chinese prose ([BUG-7] fix):
# split on functional prepositions, conjunctions, particles, and reporting verbs
# BEFORE extracting repeated technical N-grams, guarding single-char particles
# against slicing bound technical morphemes (e.g. 地表/地形/陆地, 饱和, 对称/对流, 在线, 过拟合, 自由度, 指令).
_CJK_FUNCTION_BOUNDARY_RE = re.compile(
    r"(?:需指出的是|值得注意的是|目前尚不清楚|尚不清楚|结果表明|分析表明|观测表明|"
    r"基于|通过|采用|利用|结合|针对|围绕|按照|依据|根据|由于|因为|因此|然而|此外|"
    r"同时|其中|以及|或者|并且|不仅|而且|对于|关于|相对于|随着|伴随|进入|置于|纳入|"
    r"剔除|排除|表明|显示|说明|揭示|证实|印证|反映|意味着|提示|存在|具有|呈现|"
    r"处于|位于|介于|达到|高达|低于|高于|优于|次于|保持|完成|展开|进行|实现|发生|"
    r"出现|作为|充当|源于|来自|导致|迫使|使得|避免|防止|无需|不作|未达|尚不能|"
    r"可以|能够|可能|主要|显著|明显|进一步|分别|统一|定量|有效|严格|直接|完全|"
    r"共同|不同|相同|一致|如下|如图|见图|见表|本章|本文|本研究|该研究|上述|"
    r"这一|这种|这些|各个|每段|"
    r"(?<![潜存内驻外实所健])在(?![线场位职世])|"
    r"(?<![服顺遵主依])从(?![属容事])|"
    r"(?<![相绝配成比反非不])对(?![称流比照齐象数偶应抗话接焦])|"
    r"(?<![参赋赠给])与|"
    r"(?<![饱调温亲柔总求加中混谐])和(?![平风谐])|"
    r"(?<![普涉提触危波顾企])及|"
    r"(?<!或)或(?!许)|"
    r"的|"
    r"(?<![陆极盆山湿草林耕场基实落本异局天海工农驻])地(?![表图面域区形质下球带点位基层貌转磁址温气块震幔壳铁])|"
    r"(?<![获取赢测求所不见记难值懂使免])得(?![到出益知分失体当意罪])|"
    r"了|"
    r"着(?![色陆落手重眼急])|"
    r"(?<![通经超略越穿跨绕闪])过(?![程滤渡拟载调剩热冷饱期错失境])|"
    r"(?<![麻少中上准])将(?![来军近])|"
    r"(?<![握火刀手])把(?![手握持控柄])|"
    r"(?<![植覆地棉])被(?![动害告])|"
    r"(?<![假即纵出大公行驱指促迫致])使(?![用命者节劲])|"
    r"(?<![指口命法军时夏冬禁通])令(?![牌人])|"
    r"(?<![自路理原缘来经事])由(?![来此于衷])|"
    r"(?<![比计校])较)"
)

_STOP_CJK_EXACT = frozenset(
    {
        "核心问题",
        "研究结果",
        "分析结果",
        "实验结果",
        "计算结果",
        "观测结果",
        "主要结论",
        "显著差异",
        "定量对比",
        "提取方案",
    }
)

_LATEX_HEADING_CMD_RE = re.compile(r"^\\(?:chapter|(?:sub)*section)\*?\{")
_LATEX_COMMENT_RE = re.compile(r"(?:^|(?<=[^\\]))(?:\\\\)*%.*$", flags=re.MULTILINE)
_LIST_ITEM_RE = re.compile(r"^(?:[-*+]|\d+[.)]|[①②③④⑤⑥⑦⑧⑨⑩]|\\item\b)\s*(.*)$")


def parse_latex_heading_line(s: str) -> tuple[str, str] | None:
    """Parse `\\chapter*?{...}` or `\\(sub)*section*?{...}` supporting nested curly braces."""
    m = _LATEX_HEADING_CMD_RE.match(s)
    if not m:
        return None
    i = m.end()
    depth = 1
    start = i
    while i < len(s) and depth > 0:
        ch = s[i]
        if ch == "\\":
            i += 2
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return s[start:i].strip(), s[i + 1 :].strip()
        i += 1
    return s[start:].strip(), ""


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
            raw = _LATEX_COMMENT_RE.sub("", raw)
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

    # 1. Thesis chapter bridge / forward transition
    if any(
        k in h
        for k in ("本章小结", "章节衔接", "承上启下", "chapter summary", "chapter bridge", "transition")
    ) or any(
        k in pl
        for k in (
            "下一章",
            "下章将",
            "承上启下",
            "留待下一章",
            "in the next chapter",
            "next chapter examines",
            "following chapter",
        )
    ):
        return "thesis_chapter_bridge"

    # 2. Multi-panel figure captions & dense panel-callout weaving
    if re.match(r"^(?:fig\.?|figure|table|图|表)\s*s?\d+", pl) and (
        re.search(r"\([a-f]\)|[a-f]\)|（[a-f]）", pl) or len(p) >= 65
    ):
        return "figure_callout_weave"

    # 3. Limitation, statistical power boundary, degradation regime, or reviewer rebuttal hedging
    if (
        any(k in h for k in ("reviewer", "referee", "response", "limitation", "审稿", "回复", "局限", "退化"))
        or re.match(r"^(?:response|reply|we thank the reviewer|感谢审稿)", pl)
        or any(
            k in pl
            for k in (
                "not statistically significant",
                "no significant",
                "limitation",
                "caveat",
                "remains uncertain",
                "insufficient power",
                "out of scope",
                "degradation regime",
                "未达显著",
                "不显著",
                "局限",
                "尚不能",
                "需指出的是",
                "功效不足",
                "不在验证范围内",
                "退化区",
                "拒绝上线",
            )
        )
    ):
        return "limitation_hedging"

    # 4. Operator / budget decoupling & Amdahl step-by-step ablation decomposition
    if any(k in h for k in ("ablation", "decomposition", "消融", "拆解", "解耦")) or any(
        k in pl
        for k in (
            "amdahl",
            "marginal speedup",
            "step-by-step ablation",
            "ablation study",
            "budget decomposition",
            "逐级消融",
            "逐级拆解",
            "边际提速",
            "边际贡献",
            "算子解耦",
            "收支拆解",
            "源项拆解",
        )
    ):
        return "ablation_decomposition"

    # 5. Heading-guided classification
    if any(
        k in h
        for k in (
            "method",
            "data",
            "setup",
            "experimental",
            "baseline",
            "资料",
            "方法",
            "数据",
            "实验设置",
            "基准设置",
        )
    ):
        return "method_justification"
    if any(k in h for k in ("intro", "background", "motivation", "引言", "绪论", "背景", "问题的提出")):
        return "intro_gap_framing"
    if any(k in h for k in ("discuss", "conclu", "mechanism", "synthesis", "讨论", "结论", "机制", "机理", "总结")):
        return "mechanistic_synthesis"
    if any(k in h for k in ("result", "evaluation", "benchmark", "结果", "诊断", "对比", "评测")):
        if len(re.findall(r"(?:fig\.?|figure|图)\s*\d+[a-f]?", pl)) >= 2:
            return "figure_callout_weave"
        return "results_finding_lead"

    # 6. Signal-phrase fallback for unheaded letters / short communications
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
        return "method_justification"
    if len(re.findall(r"(?:fig\.?|figure|图)\s*\d+[a-f]?", pl)) >= 2:
        return "figure_callout_weave"
    if any(k in pl for k in ("fig.", "figure ", "table ", "图 ", "表 ", "p <", "p =", "±")):
        return "results_finding_lead"
    return "mechanistic_synthesis"


def split_into_paragraphs(raw: str) -> list[tuple[str, str]]:
    """Split Markdown/LaTeX/plain text into `(heading, slice_text)` pairs.

    Fixes `[BUG-7]`:
      - Recognizes `\\chapter*{...}` in addition to `\\(sub)*section*{...}` and `#` headings.
      - Splits multi-line bullet/numbered/LaTeX `\\item` lists into individual slices rather
        than merging an entire list into a 400-character pseudo-sentence.
    """
    heading = "general"
    out: list[tuple[str, str]] = []
    buf: list[str] = []
    in_code_fence = False
    in_tabular = False

    def flush_buf() -> None:
        if not buf:
            return
        text = re.sub(r"\s+", " ", " ".join(buf)).strip()
        buf.clear()
        if not text:
            return
        min_chars = 22 if len(_CJK_RE.findall(text)) >= 10 else 45
        if len(text) < min_chars:
            return
        out.append((heading, text))

    for raw_line in raw.splitlines():
        s = raw_line.strip()
        if s.startswith(("```", "~~~")):
            flush_buf()
            in_code_fence = not in_code_fence
            continue
        if in_code_fence:
            continue
        if re.match(r"^\\begin\{(?:tabular|longtable|table\*?|figure\*?|align\*?|equation\*?)\}", s):
            if "tabular" in s or "longtable" in s or "align" in s or "equation" in s:
                flush_buf()
                in_tabular = True
            continue
        if re.match(r"^\\end\{(?:tabular|longtable|align\*?|equation\*?)\}", s):
            in_tabular = False
            continue
        if in_tabular:
            continue

        if not s:
            flush_buf()
            continue

        # Skip Markdown table lines
        if s.startswith("|") and s.endswith("|"):
            flush_buf()
            continue

        # Markdown headings
        if s.startswith("#"):
            flush_buf()
            heading = s.lstrip("#").strip() or heading
            continue

        # LaTeX \chapter / \section / \subsection headings (nested-brace safe)
        tex_hdr = parse_latex_heading_line(s)
        if tex_hdr is not None:
            flush_buf()
            heading = tex_hdr[0] or heading
            trailing = tex_hdr[1]
            if trailing:
                buf.append(trailing)
            continue

        # Skip pure LaTeX structural commands
        if s.startswith(("\\documentclass", "\\usepackage", "\\begin{document}", "\\end{document}", "\\label{")):
            continue

        # Split list items cleanly so multi-line lists never merge into one giant sentence
        m_list = _LIST_ITEM_RE.match(s)
        if m_list:
            flush_buf()
            item_body = m_list.group(1).strip()
            if item_body:
                buf.append(item_body)
            continue

        buf.append(s)

    flush_buf()
    return out


def extract_cjk_phrase_chunks(text: str) -> list[str]:
    """Segment Chinese prose on punctuation and functional grammar tokens first."""
    chunks: list[str] = []
    for coarse in _NON_CJK_SPLIT_RE.split(text):
        if len(coarse) < 3:
            continue
        for piece in _CJK_FUNCTION_BOUNDARY_RE.split(coarse):
            clean = piece.strip()
            if len(clean) >= 3 and clean not in _STOP_CJK_EXACT:
                chunks.append(clean)
    return chunks


def distill_cjk_protected_terms(zh_paragraphs: list[str], max_terms: int = 35) -> list[str]:
    """Extract repeated Chinese technical compounds (`3..8` Hanzi) with substring dominance pruning."""
    ngram_doc_freq: collections.Counter[str] = collections.Counter()
    chunk_bonus: collections.Counter[str] = collections.Counter()

    for para in zh_paragraphs:
        chunks = extract_cjk_phrase_chunks(para)
        seen_in_slice: set[str] = set()
        for chunk in chunks:
            if 3 <= len(chunk) <= 8:
                chunk_bonus[chunk] += 1
            max_n = min(8, len(chunk))
            for n in range(3, max_n + 1):
                for i in range(len(chunk) - n + 1):
                    cand = chunk[i : i + n]
                    if cand not in _STOP_CJK_EXACT:
                        seen_in_slice.add(cand)
        for cand in seen_in_slice:
            ngram_doc_freq[cand] += 1

    recurring = {t: c for t, c in ngram_doc_freq.items() if c >= 2}
    if not recurring:
        return []

    # Substring dominance pruning: drop incomplete sub-fragments whose frequency
    # is explained by a longer recurring compound (e.g., drop '水汽通' under '水汽通道').
    pruned: list[tuple[str, int, int]] = []
    sorted_by_len = sorted(recurring.keys(), key=len, reverse=True)
    kept_longer: list[str] = []
    for term in sorted_by_len:
        freq = recurring[term]
        dominated = False
        for longer in kept_longer:
            if term in longer and recurring[longer] >= math.ceil(0.8 * freq):
                dominated = True
                break
        if not dominated:
            kept_longer.append(term)
            pruned.append((term, freq, chunk_bonus[term]))

    pruned.sort(key=lambda item: (item[1], item[2], len(item[0])), reverse=True)
    return [term for term, _, _ in pruned[:max_terms]]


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
    zh_paragraphs: list[str] = []
    total_units = 0
    total_numbers = 0
    en_terms: collections.Counter[str] = collections.Counter()
    move_counts: collections.Counter[str] = collections.Counter()

    en_stopwords = {
        "The",
        "This",
        "That",
        "These",
        "Those",
        "Fig",
        "Figure",
        "Table",
        "Section",
        "Chapter",
        "However",
        "Moreover",
        "Therefore",
        "Furthermore",
        "While",
        "When",
        "Where",
        "Here",
        "Data",
        "Methods",
        "Results",
        "Discussion",
    }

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
                zh_paragraphs.append(para)
                hanzi = _CJK_RE.findall(para)
                total_units += max(1, len(hanzi))
                for s in _SENT_SPLIT_RE.split(para):
                    hz = len(_CJK_RE.findall(s))
                    if hz >= 8:
                        sent_lengths_zh.append(hz)
            else:
                words = para.split()
                total_units += max(1, len(words))
                for s in _SENT_SPLIT_RE.split(para):
                    wc = len(s.split())
                    if wc >= 5:
                        sent_lengths_en.append(wc)
            for acr in _EN_ACRONYM_RE.findall(para):
                if acr not in en_stopwords:
                    en_terms[acr] += 1

    slices_path = out_dir / "exemplar_slices.jsonl"
    with slices_path.open("w", encoding="utf-8") as f:
        for row in slices:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    cjk_protected = distill_cjk_protected_terms(zh_paragraphs, max_terms=35)
    en_protected = [t for t, c in en_terms.most_common(25) if c >= 2]
    protected_candidates = cjk_protected + [t for t in en_protected if t not in cjk_protected]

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
        + (", ".join(f"`{m}` ({move_counts[m]})" for m in VALID_MOVES if move_counts[m] > 0) or "(none)"),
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

    accepted_moves = ("any", *VALID_MOVES, *LEGACY_MOVE_ALIASES.keys())
    if args.move not in accepted_moves:
        raise ValueError(
            f"Unknown --move '{args.move}'. Choose from: {('any', *VALID_MOVES)} "
            f"(legacy aliases also accepted: {tuple(LEGACY_MOVE_ALIASES.keys())})"
        )
    if args.limit <= 0:
        raise ValueError("--limit must be a positive integer")

    resolved_move = LEGACY_MOVE_ALIASES.get(args.move, args.move)
    acceptable_tags = (
        None
        if resolved_move == "any"
        else {resolved_move, args.move, *REVERSE_LEGACY_MOVES.get(resolved_move, set())}
    )

    rows = [json.loads(line) for line in store.read_text(encoding="utf-8").splitlines() if line.strip()]
    pool = [
        r
        for r in rows
        if (acceptable_tags is None or r.get("move") in acceptable_tags)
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
        "resolved_move": resolved_move,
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
        "superseded_by": None,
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
            if args.superseded_by:
                r["superseded_by"] = args.superseded_by
                r["status"] = "retired"
                r["retired_at"] = dt.datetime.now(dt.timezone.utc).isoformat()
            else:
                r["override_count"] = int(r.get("override_count", 0)) + 1
                if args.retire_now or int(r["override_count"]) >= 2:
                    r["status"] = "retired"
                    r["retired_at"] = dt.datetime.now(dt.timezone.utc).isoformat()
    if not matched:
        raise KeyError(f"Lesson ID '{args.id}' not found in {lessons_path}")
    with lessons_path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"Success! Updated lesson {args.id} in: {lessons_path}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Rhetorical Exemplar RAG & Metabolic Lesson CLI (v0.2).")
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

    p_ret = sub.add_parser("lesson-retire", help="Record an author override or retire a promoted lesson.")
    p_ret.add_argument("--lessons", required=True, help="Path to lessons.jsonl")
    p_ret.add_argument("--id", required=True, help="Lesson ID (e.g. L-001)")
    p_ret.add_argument("--retire-now", action="store_true", help="Immediately mark retired")
    p_ret.add_argument(
        "--superseded-by",
        default="",
        help="Immediately retire this lesson because it was promoted into deterministic rule/contract <rule_id>",
    )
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
