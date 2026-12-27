#!/usr/bin/env python3
"""Cross-disciplinary mathematical, typographical, citation 1:1, and plot-AST audit engine.

Zero-dependency universal hygiene gate for `research-collab`:
  - Longest-first protected-term whitelist masker (prevents false positives on domain compounds).
  - Universal mathematical & typographical invariants:
      * Ascending negative intervals (`-20 to -15`, never `-15 to -20`)
      * Negative zero elimination (`-0.00`, `-0%`)
      * Resampling discrete floor p-values (`p = 0.0005` -> `p < 0.001`)
      * Stacked double-p-value defensive parentheticals
      * Synonymous modifier reduplication (`约...左右`, `未滤波原始*`, `无缺测完整年`)
      * Incomplete 2D physical unit dimensions (`400 x 200 km` -> `400 km x 200 km`)
  - Prose rhythm & formatting cleanliness (`manuscript_zh`): sentence length, long parentheticals,
    bullet/bold clutter in body prose, and bidirectional `1:1` in-text citation vs. Reference closure.
  - Pure-AST Matplotlib figure script visible-label hygiene (`plot_py`).
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path

VALID_PROFILES = ("manuscript_zh", "si_zh", "manuscript_en_tex", "plot_py")
SKIP_LEDGER_NAMES = frozenset(
    {"STATE.md", "LOG.md", "NOTE.md", "RULES.md", "TOOLS.md", "AGENTS.md", "GEMINI.md", "README.md", "SKILL.md"}
)
SKIP_DIRS = frozenset({".git", ".venv", "__pycache__", ".pytest_cache", "archive", "tests", ".research-collab"})
PROT_TOKEN = "〖PROT〗"

_CJK_RE = re.compile(r"[\u4e00-\u9fff]")
# Negative interval pattern: e.g. `-15 to -20`, `−15.2 至 −20.5`, `-10 ~ -18`
_NEG_RANGE_RE = re.compile(
    r"(?<![\dA-Za-z])([−-]\d+(?:\.\d+)?)\s*(?:to|至|到|~|～|–|—)\s*([−-]\d+(?:\.\d+)?)(?![\d])",
    flags=re.IGNORECASE,
)
_NEG_ZERO_RE = re.compile(r"(?<![\dA-Za-z])[−-]0(?:\.0+)?%?(?![\d])")
_FLOOR_P_RE = re.compile(r"\b[pP]\s*[=≤]\s*0\.00(?:0[1-9]|[12]5)\b")
_DOUBLE_P_PAREN_RE = re.compile(r"[（(][^（）()\n]{0,90}\b[pP]\s*[=<≤][^（）()\n]{1,45}\b[pP]\s*[=<≤][^（）()\n]*[）)]")
_REDUP_ZH_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"约\s*\d+(?:\.\d+)?[^，。；,\n]{0,8}左右"), "Redundant approximation ('约...左右'); keep one."),
    (re.compile(r"逾\s*\d+(?:\.\d+)?[^，。；,\n]{0,8}以上"), "Redundant bound ('逾...以上'); keep one."),
    (re.compile(r"不足\s*\d+(?:\.\d+)?[^，。；,\n]{0,8}以下"), "Redundant bound ('不足...以下'); keep one."),
    (re.compile(r"未(?:经(?:时间|带通)?)?滤波的?原始"), "Redundant modifier ('未滤波' + '原始'); keep one."),
    (re.compile(r"无缺测的?完整年"), "Redundant modifier ('无缺测' + '完整年'); keep one."),
)
_INCOMPLETE_2D_UNIT_RE = re.compile(
    r"\b(\d+(?:\.\d+)?)\s*[×x]\s*(\d+(?:\.\d+)?)\s*(km|mm|cm|m|hPa|GHz|GB|GiB|MB|ms)\b"
)

_VISIBLE_PLOT_FUNCS = frozenset(
    {"set_title", "set_xlabel", "set_ylabel", "suptitle", "text", "annotate", "figtext", " set_label"}
)


def load_structured_config(path: Path | None) -> dict[str, object]:
    if path is None or not path.is_file():
        return {}
    raw = path.read_text(encoding="utf-8")
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        try:
            import yaml  # type: ignore

            loaded = yaml.safe_load(raw)
            return loaded if isinstance(loaded, dict) else {}
        except ImportError as exc:
            raise RuntimeError(
                f"Config '{path}' uses non-JSON YAML syntax and PyYAML is not installed. "
                "Format presets as JSON-compatible YAML or install PyYAML."
            ) from exc


def mask_protected(text: str, protected_terms: list[str]) -> str:
    masked = text
    for term in sorted(set(t for t in protected_terms if t), key=len, reverse=True):
        masked = masked.replace(term, PROT_TOKEN)
    return masked


def check_universal_invariants(line: str, line_no: int, file_rel: str) -> list[dict[str, object]]:
    issues: list[dict[str, object]] = []
    for m in _NEG_RANGE_RE.finditer(line):
        left = float(m.group(1).replace("−", "-"))
        right = float(m.group(2).replace("−", "-"))
        if left < 0 and right < 0 and left > right:
            issues.append(
                {
                    "severity": "FAIL",
                    "rule": "ascending_negative_interval",
                    "file": file_rel,
                    "line": line_no,
                    "snippet": m.group(0),
                    "message": f"Negative interval '{m.group(0)}' is descending on the real line; write '{m.group(2)} to {m.group(1)}'.",
                }
            )
    for m in _NEG_ZERO_RE.finditer(line):
        issues.append(
            {
                "severity": "FAIL",
                "rule": "negative_zero",
                "file": file_rel,
                "line": line_no,
                "snippet": m.group(0),
                "message": f"Eliminate signed negative zero '{m.group(0)}'.",
            }
        )
    for m in _FLOOR_P_RE.finditer(line):
        issues.append(
            {
                "severity": "FAIL",
                "rule": "resampling_floor_pvalue",
                "file": file_rel,
                "line": line_no,
                "snippet": m.group(0),
                "message": f"Discrete resampling floor '{m.group(0)}' detected; report strict inequality (e.g. 'p < 0.001' or 'p < 0.01').",
            }
        )
    for m in _DOUBLE_P_PAREN_RE.finditer(line):
        issues.append(
            {
                "severity": "WARN",
                "rule": "stacked_double_pvalue",
                "file": file_rel,
                "line": line_no,
                "snippet": m.group(0),
                "message": "Avoid stacking dual defensive p-values in one parenthetical; keep primary test in main text and move secondary sensitivity to SI.",
            }
        )
    for m in _INCOMPLETE_2D_UNIT_RE.finditer(line):
        u = m.group(3)
        issues.append(
            {
                "severity": "FAIL",
                "rule": "incomplete_2d_unit",
                "file": file_rel,
                "line": line_no,
                "snippet": m.group(0),
                "message": f"Incomplete 2D unit '{m.group(0)}'; attach unit to each dimension ('{m.group(1)} {u} × {m.group(2)} {u}').",
            }
        )
    return issues


def check_citations_1to1(body_lines: list[str], ref_lines: list[str], file_rel: str) -> list[dict[str, object]]:
    if not ref_lines:
        return []
    issues: list[dict[str, object]] = []
    body_text = "\n".join(body_lines)

    # Extract `(Author et al., 2020; Smith and Lee, 2018)` and narrative `Author et al. (2020)`
    cited_keys: set[tuple[str, str]] = set()
    for m in re.finditer(
        r"\b([A-Z][A-Za-z'-]+)(?:\s+(?:et\s+al\.|and\s+[A-Z][A-Za-z'-]+))?\s*[（(](\d{4}[a-z]?)[）)]",
        body_text,
    ):
        cited_keys.add((m.group(1).lower(), m.group(2)))
    for paren in re.findall(r"[（(]([^（）()\n]{4,140})[）)]", body_text):
        for seg in re.split(r"[;；]", paren):
            m = re.search(r"\b([A-Z][A-Za-z'-]+)(?:\s+et\s+al\.|\s+and\s+[A-Z][A-Za-z'-]+)?\s*,\s*(\d{4}[a-z]?)\b", seg)
            if m:
                cited_keys.add((m.group(1).lower(), m.group(2)))

    ref_keys: set[tuple[str, str]] = set()
    for rline in ref_lines:
        s = rline.strip().lstrip("-*0123456789. ")
        if not s:
            continue
        m_surname = re.match(r"^([A-Z][A-Za-z'-]+)", s)
        m_year = re.search(r"\b(19\d{2}|20\d{2})[a-z]?\b", s)
        if m_surname and m_year:
            yr_full = re.search(r"\b(?:19|20)\d{2}[a-z]?\b", s)
            ref_keys.add((m_surname.group(1).lower(), yr_full.group(0) if yr_full else m_year.group(0)))

    for surname, yr in sorted(cited_keys - ref_keys):
        issues.append(
            {
                "severity": "FAIL",
                "rule": "citation_missing_in_references",
                "file": file_rel,
                "line": 0,
                "snippet": f"{surname.title()} ({yr})",
                "message": f"In-text citation '{surname.title()} ({yr})' has no matching entry in References.",
            }
        )
    for surname, yr in sorted(ref_keys - cited_keys):
        issues.append(
            {
                "severity": "WARN",
                "rule": "uncited_reference_entry",
                "file": file_rel,
                "line": 0,
                "snippet": f"{surname.title()} ({yr})",
                "message": f"Reference entry '{surname.title()} ({yr})' is never cited in body prose.",
            }
        )
    return issues


def audit_prose_file(
    path: Path,
    file_rel: str,
    profile: str,
    protected_terms: list[str],
    banned_calques: dict[str, str],
    rhythm_cfg: dict[str, object],
) -> tuple[list[dict[str, object]], dict[str, object]]:
    raw = path.read_text(encoding="utf-8", errors="replace")
    lines = raw.splitlines()
    issues: list[dict[str, object]] = []

    in_code_fence = False
    in_references = False
    in_appendix = False
    body_lines: list[str] = []
    ref_lines: list[str] = []
    sent_hanzi_counts: list[int] = []
    long_parens = 0

    max_hanzi = int(rhythm_cfg.get("max_sentence_hanzi", 125))
    max_vis = int(rhythm_cfg.get("max_visible_chars", 180))
    max_paren = int(rhythm_cfg.get("max_parenthetical_chars", 24))

    for idx, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith("```"):
            in_code_fence = not in_code_fence
            continue
        if in_code_fence:
            continue

        if profile == "manuscript_en_tex":
            line = re.sub(r"(?<!\\)%.*$", "", line)
            stripped = line.strip()
        if not stripped:
            continue

        if re.match(r"^#{1,3}\s*(参考文献|References|Bibliography)\b", stripped, re.I):
            in_references = True
            in_appendix = False
            continue
        if re.match(r"^#{1,3}\s*(附\s*\d*|附录|Appendix)\b", stripped, re.I):
            in_appendix = True
            in_references = False
            continue

        if in_references:
            ref_lines.append(stripped)
            continue

        if not in_appendix:
            body_lines.append(line)

        issues.extend(check_universal_invariants(line, idx, file_rel))

        if profile in {"manuscript_zh", "si_zh"}:
            for pat, msg in _REDUP_ZH_PATTERNS:
                for m in pat.finditer(line):
                    issues.append(
                        {
                            "severity": "FAIL",
                            "rule": "synonymous_reduplication",
                            "file": file_rel,
                            "line": idx,
                            "snippet": m.group(0),
                            "message": msg,
                        }
                    )

            masked = mask_protected(line, protected_terms)
            for bad, replacement in banned_calques.items():
                if bad and bad in masked:
                    issues.append(
                        {
                            "severity": "FAIL",
                            "rule": "banned_domain_calque",
                            "file": file_rel,
                            "line": idx,
                            "snippet": bad,
                            "message": f"Disallowed calque/jargon '{bad}'; prefer '{replacement}'.",
                        }
                    )

        # Formal body paragraph checks (only for main Chinese manuscript body, skipping headings & index lines)
        if profile == "manuscript_zh" and not in_appendix and not stripped.startswith(("#", ">", "[对应")):
            if re.match(r"^([-*+]|\d+\.)\s+", stripped):
                issues.append(
                    {
                        "severity": "FAIL",
                        "rule": "body_bullet_list",
                        "file": file_rel,
                        "line": idx,
                        "snippet": stripped[:45],
                        "message": "Formal manuscript body should use continuous academic paragraphs rather than bullet lists.",
                    }
                )
            if "**" in stripped:
                issues.append(
                    {
                        "severity": "WARN",
                        "rule": "body_decorative_bold",
                        "file": file_rel,
                        "line": idx,
                        "snippet": stripped[:45],
                        "message": "Avoid inline Markdown bolding ('**') inside formal academic paragraphs.",
                    }
                )
            for pm in re.findall(r"[（(]([^（）()]+)[）)]", stripped):
                if len(_CJK_RE.findall(pm)) >= max_paren:
                    long_parens += 1
                    issues.append(
                        {
                            "severity": "WARN",
                            "rule": "long_parenthetical",
                            "file": file_rel,
                            "line": idx,
                            "snippet": pm[:36] + "...",
                            "message": f"Parenthetical exceeds {max_paren} Hanzi; unpack into a clause or move detail to Methods/SI.",
                        }
                    )
            for sent in re.split(r"[。！？!?]", stripped):
                s = sent.strip()
                if not s:
                    continue
                hz = len(_CJK_RE.findall(s))
                if hz >= 6:
                    sent_hanzi_counts.append(hz)
                if hz > max_hanzi or len(s) > max_vis:
                    issues.append(
                        {
                            "severity": "WARN",
                            "rule": "overlong_sentence",
                            "file": file_rel,
                            "line": idx,
                            "snippet": s[:45] + "...",
                            "message": f"Sentence length ({hz} Hanzi / {len(s)} chars) exceeds rhythm cap ({max_hanzi} Hanzi / {max_vis} chars).",
                        }
                    )

    if profile == "manuscript_zh":
        issues.extend(check_citations_1to1(body_lines, ref_lines, file_rel))

    metrics = {
        "file": file_rel,
        "sentence_count": len(sent_hanzi_counts),
        "mean_sentence_hanzi": round(sum(sent_hanzi_counts) / len(sent_hanzi_counts), 1) if sent_hanzi_counts else 0.0,
        "max_sentence_hanzi": max(sent_hanzi_counts) if sent_hanzi_counts else 0,
        "long_parenthetical_count": long_parens,
    }
    return issues, metrics


def extract_ast_strings(node: ast.AST) -> list[tuple[int, str]]:
    out: list[tuple[int, str]] = []
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        out.append((getattr(node, "lineno", 0), node.value))
    elif isinstance(node, ast.JoinedStr):
        parts = [v.value for v in node.values if isinstance(v, ast.Constant) and isinstance(v.value, str)]
        if parts:
            out.append((getattr(node, "lineno", 0), "".join(parts)))
    return out


def audit_plot_py(
    path: Path,
    file_rel: str,
    banned_plot_labels: list[str],
) -> tuple[list[dict[str, object]], dict[str, object]]:
    src = path.read_text(encoding="utf-8", errors="replace")
    tree = ast.parse(src, filename=str(path))
    issues: list[dict[str, object]] = []
    checked_calls = 0

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func_name = ""
        if isinstance(node.func, ast.Attribute):
            func_name = node.func.attr
        elif isinstance(node.func, ast.Name):
            func_name = node.func.id

        # Check hatched bars
        if func_name in {"bar", "barh"}:
            for kw in node.keywords:
                if kw.arg == "hatch" and not (isinstance(kw.value, ast.Constant) and not kw.value.value):
                    issues.append(
                        {
                            "severity": "FAIL",
                            "rule": "discouraged_bar_hatch",
                            "file": file_rel,
                            "line": getattr(node, "lineno", 0),
                            "snippet": "hatch=...",
                            "message": "Avoid hatched bar patterns; use solid luminance-separated fills or paired dot/dumbbell encodings.",
                        }
                    )

        if func_name in _VISIBLE_PLOT_FUNCS or func_name in {"bar", "plot", "scatter", "contourf"}:
            checked_calls += 1
            candidates: list[tuple[int, str]] = []
            if func_name in _VISIBLE_PLOT_FUNCS:
                for arg in node.args:
                    candidates.extend(extract_ast_strings(arg))
            for kw in node.keywords:
                if kw.arg in {"label", "title", "xlabel", "ylabel", "s"}:
                    candidates.extend(extract_ast_strings(kw.value))

            for lineno, text in candidates:
                issues.extend(check_universal_invariants(text, lineno, file_rel))
                for bad in banned_plot_labels:
                    if bad and bad.lower() in text.lower():
                        issues.append(
                            {
                                "severity": "FAIL",
                                "rule": "banned_plot_workshop_label",
                                "file": file_rel,
                                "line": lineno,
                                "snippet": text[:60],
                                "message": f"Internal workshop shorthand '{bad}' found in visible figure text.",
                            }
                        )

    return issues, {"file": file_rel, "checked_plot_calls": checked_calls}


def collect_target_files(target: Path, profile: str) -> list[Path]:
    if target.is_file():
        return [target]
    if not target.is_dir():
        raise FileNotFoundError(f"Audit target not found: {target}")

    want_exts = {".py"} if profile == "plot_py" else ({".tex"} if profile == "manuscript_en_tex" else {".md"})
    collected: list[Path] = []
    for p in sorted(target.rglob("*")):
        if not p.is_file():
            continue
        if set(p.relative_to(target).parts) & SKIP_DIRS:
            continue
        if p.name in SKIP_LEDGER_NAMES or p.name.startswith(("compute_", "step", "test_")):
            continue
        if p.suffix.lower() in want_exts:
            collected.append(p)
    return collected


def main() -> int:
    parser = argparse.ArgumentParser(description="Cross-disciplinary manuscript & figure-AST hygiene gate.")
    parser.add_argument("--profile", required=True, choices=VALID_PROFILES)
    parser.add_argument("--target", required=True, help="Target manuscript/script file or directory")
    parser.add_argument("--preset", default="", help="Optional domain preset YAML/JSON path")
    parser.add_argument("--terminology", default="", help="Optional terminology_ledger.json path")
    parser.add_argument("--output", required=True, help="Output JSON report path (required)")
    parser.add_argument("--strict", action="store_true", help="Exit with code 1 if any FAIL issue is found")
    args = parser.parse_args()

    preset_cfg = load_structured_config(Path(args.preset)) if args.preset else {}
    term_cfg = load_structured_config(Path(args.terminology)) if args.terminology else {}

    protected_terms = list(preset_cfg.get("protected_terms", [])) + list(term_cfg.get("protected_terms", []))  # type: ignore[arg-type]
    banned_calques = dict(preset_cfg.get("banned_calques_zh", {}))  # type: ignore[arg-type]
    banned_plot_labels = list(preset_cfg.get("banned_plot_labels_en", []))  # type: ignore[arg-type]
    rhythm_cfg = dict(preset_cfg.get("sentence_rhythm_zh", {}))  # type: ignore[arg-type]

    target = Path(args.target)
    base_dir = target if target.is_dir() else target.parent
    files = collect_target_files(target, args.profile)

    all_issues: list[dict[str, object]] = []
    all_metrics: list[dict[str, object]] = []
    for fpath in files:
        rel = fpath.relative_to(base_dir).as_posix() if fpath != target else fpath.name
        if args.profile == "plot_py":
            iss, met = audit_plot_py(fpath, rel, banned_plot_labels)
        else:
            iss, met = audit_prose_file(fpath, rel, args.profile, protected_terms, banned_calques, rhythm_cfg)
        all_issues.extend(iss)
        all_metrics.append(met)

    fail_count = sum(1 for i in all_issues if i["severity"] == "FAIL")
    warn_count = sum(1 for i in all_issues if i["severity"] == "WARN")
    report = {
        "profile": args.profile,
        "preset": preset_cfg.get("name", "none"),
        "files_audited": len(files),
        "fail_count": fail_count,
        "warn_count": warn_count,
        "metrics": all_metrics,
        "issues": all_issues,
    }
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"Audit complete ({args.profile}): files={len(files)}, FAIL={fail_count}, WARN={warn_count}. "
        f"Report written to: {out_path}"
    )
    if args.strict and fail_count > 0:
        return 1
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(1)
