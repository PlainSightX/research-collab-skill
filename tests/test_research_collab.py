from __future__ import annotations

import json
import struct
import subprocess
import sys
import zipfile
import zlib
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = REPO_ROOT / "skills" / "research-collab"
EXEMPLAR_SCRIPT = SKILL_DIR / "scripts" / "exemplar_rag.py"
AUDIT_SCRIPT = SKILL_DIR / "scripts" / "manuscript_audit.py"
PUBLIC_CHECK_SCRIPT = REPO_ROOT / "tools" / "check_public_tree.py"
INSTALL_SCRIPT = REPO_ROOT / "tools" / "install_symlinks.sh"
DEFAULT_EXTERNAL_PATTERNS = Path.home() / ".config" / "research-collab" / "private_patterns.txt"

GOLDEN_EVAL_FILES = sorted((REPO_ROOT / "evals" / "golden_counterexamples").glob("EVAL-*.json"))
POSITIVE_CONTROL_FILES = sorted((REPO_ROOT / "evals" / "positive_controls").glob("PC-*.json"))
BLIND_REPLAY_FILES = sorted((REPO_ROOT / "evals" / "blind_replay").glob("REPLAY-*.json"))


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, *args],
        capture_output=True,
        text=True,
        check=False,
    )


def make_minimal_png(width: int, height: int) -> bytes:
    def _chunk(tag: bytes, payload: bytes) -> bytes:
        crc = zlib.crc32(tag + payload) & 0xFFFFFFFF
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    raw_row = b"\x00" + (b"\x10\x40\x80" * min(width, 4))
    idat = zlib.compress(raw_row)
    return b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", idat) + _chunk(b"IEND", b"")


def make_minimal_jpeg(width: int, height: int) -> bytes:
    # Minimal valid SOI + APP0 + SOF0 header + EOI for dimension parsing
    app0 = b"\xff\xe0" + struct.pack(">H", 16) + b"JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"
    sof0_payload = struct.pack(">BHHB", 8, height, width, 1) + b"\x01\x11\x00"
    sof0 = b"\xff\xc0" + struct.pack(">H", len(sof0_payload) + 2) + sof0_payload
    return b"\xff\xd8" + app0 + sof0 + b"\xff\xd9"


def build_test_pptx(
    out_path: Path,
    slides_spec: list[dict[str, object]],
    *,
    presentation_order: list[int] | None = None,
) -> Path:
    """Build a valid minimal OOXML `.pptx` zip archive using only Python stdlib."""
    order = presentation_order or list(range(1, len(slides_spec) + 1))

    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Default Extension="png" ContentType="image/png"/>'
            '<Default Extension="jpg" ContentType="image/jpeg"/>'
            '<Default Extension="svg" ContentType="image/svg+xml"/>'
            "</Types>",
        )

        pres_rels_xml = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">',
        ]
        sld_id_xml = []
        for idx, slide_idx in enumerate(order, start=1):
            rid = f"rId{idx}"
            pres_rels_xml.append(
                f'<Relationship Id="{rid}" '
                'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" '
                f'Target="slides/slide{slide_idx}.xml"/>'
            )
            sld_id_xml.append(f'<p:sldId id="{255 + idx}" r:id="{rid}"/>')
        pres_rels_xml.append("</Relationships>")
        zf.writestr("ppt/_rels/presentation.xml.rels", "".join(pres_rels_xml))

        zf.writestr(
            "ppt/presentation.xml",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<p:presentation xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            f"<p:sldIdLst>{''.join(sld_id_xml)}</p:sldIdLst>"
            "</p:presentation>",
        )

        from xml.sax.saxutils import escape

        for s_idx, spec in enumerate(slides_spec, start=1):
            title = str(spec.get("title", ""))
            body_items = list(spec.get("body", []))  # type: ignore[arg-type]
            notes = str(spec.get("notes", ""))
            alt_descr = str(spec.get("alt_descr", ""))
            split_fonts = bool(spec.get("split_fonts", False))
            pictures = list(spec.get("pictures", []))  # type: ignore[arg-type]

            def _run_xml(txt: str) -> str:
                rpr = (
                    '<a:rPr><a:latin typeface="Arial"/><a:ea typeface="Microsoft YaHei"/></a:rPr>'
                    if split_fonts
                    else "<a:rPr/>"
                )
                return f"<a:r>{rpr}<a:t>{escape(txt)}</a:t></a:r>"

            shapes_xml = [
                "<p:sp>"
                '<p:nvSpPr><p:cNvPr id="2" name="Title 1" '
                f'descr="{escape(alt_descr)}"/><p:cNvSpPr/><p:nvPr><p:ph type="title"/></p:nvPr></p:nvSpPr>'
                f"<p:spPr/><p:txBody><a:bodyPr/><a:p>{_run_xml(title)}</a:p></p:txBody>"
                "</p:sp>",
                # sldNum placeholder containing P09-like digits that MUST be ignored
                "<p:sp>"
                '<p:nvSpPr><p:cNvPr id="99" name="Slide Number"/><p:cNvSpPr/><p:nvPr><p:ph type="sldNum"/></p:nvPr></p:nvSpPr>'
                "<p:spPr/><p:txBody><a:bodyPr/><a:p><a:r><a:t>P09</a:t></a:r></a:p></p:txBody>"
                "</p:sp>",
            ]

            for b_i, b_txt in enumerate(body_items, start=10):
                shapes_xml.append(
                    "<p:sp>"
                    f'<p:nvSpPr><p:cNvPr id="{b_i}" name="Content {b_i}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
                    f"<p:spPr/><p:txBody><a:bodyPr/><a:p>{_run_xml(str(b_txt))}</a:p></p:txBody>"
                    "</p:sp>"
                )

            s_rels = [
                '<?xml version="1.0" encoding="UTF-8"?>',
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">',
            ]

            for p_i, pic in enumerate(pictures, start=1):
                assert isinstance(pic, dict)
                rid = f"rPic{p_i}"
                fname = str(pic["filename"])
                zf.writestr(f"ppt/media/{fname}", pic["bytes"])  # type: ignore[arg-type]
                s_rels.append(
                    f'<Relationship Id="{rid}" '
                    'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" '
                    f'Target="../media/{fname}"/>'
                )
                crop_attrs = " ".join(f'{k}="{v}"' for k, v in dict(pic.get("src_rect", {})).items())  # type: ignore[arg-type]
                src_rect_xml = f"<a:srcRect {crop_attrs}/>" if crop_attrs else ""
                cx = int(pic["cx"])  # type: ignore[arg-type]
                cy = int(pic["cy"])  # type: ignore[arg-type]
                shapes_xml.append(
                    "<p:pic>"
                    f'<p:nvPicPr><p:cNvPr id="{50 + p_i}" name="Pic {p_i}"/><p:cNvPicPr/><p:nvPr/></p:nvPicPr>'
                    f'<p:blipFill><a:blip r:embed="{rid}"/>{src_rect_xml}</p:blipFill>'
                    f'<p:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm></p:spPr>'
                    "</p:pic>"
                )

            if notes:
                s_rels.append(
                    '<Relationship Id="rNotes1" '
                    'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/notesSlide" '
                    f'Target="../notesSlides/notesSlide{s_idx}.xml"/>'
                )
                zf.writestr(
                    f"ppt/notesSlides/notesSlide{s_idx}.xml",
                    '<?xml version="1.0" encoding="UTF-8"?>'
                    '<p:notes xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
                    'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
                    "<p:cSld><p:spTree>"
                    "<p:sp>"
                    '<p:nvSpPr><p:cNvPr id="2" name="Notes Placeholder"/><p:cNvSpPr/><p:nvPr><p:ph type="body"/></p:nvPr></p:nvSpPr>'
                    f"<p:spPr/><p:txBody><a:bodyPr/><a:p><a:r><a:t>{escape(notes)}</a:t></a:r></a:p></p:txBody>"
                    "</p:sp>"
                    "<p:sp>"
                    '<p:nvSpPr><p:cNvPr id="3" name="Slide Number"/><p:cNvSpPr/><p:nvPr><p:ph type="sldNum"/></p:nvPr></p:nvSpPr>'
                    "<p:spPr/><p:txBody><a:bodyPr/><a:p><a:r><a:t>P09</a:t></a:r></a:p></p:txBody>"
                    "</p:sp>"
                    "</p:spTree></p:cSld>"
                    "</p:notes>",
                )

            s_rels.append("</Relationships>")
            zf.writestr(f"ppt/slides/_rels/slide{s_idx}.xml.rels", "".join(s_rels))
            zf.writestr(
                f"ppt/slides/slide{s_idx}.xml",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
                'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
                'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                f"<p:cSld><p:spTree>{''.join(shapes_xml)}</p:spTree></p:cSld>"
                "</p:sld>",
            )

    return out_path


def test_exemplar_ingest_8_moves_legacy_aliases_and_cjk_pruning(tmp_path: Path) -> None:
    ex_dir = tmp_path / "exemplars"
    out_dir = tmp_path / "rc_state"
    ex_dir.mkdir()

    (ex_dir / "paper_en.md").write_text(
        "# Introduction\n\n"
        "However, it remains unclear how upper-level waveguide anomalies interact with boundary-layer moisture convergence across synoptic scales.\n\n"
        "# Data and Methods\n\n"
        "We apply a 61-point zero-phase Lanczos filter without endpoint zero-padding and mask all below-terrain pressure levels prior to regression.\n\n"
        "# Ablation Study\n\n"
        "In our step-by-step ablation, speculative batch amortization yields 4.3x while host residual bitplane encoding adds a 1.77x marginal speedup.\n\n"
        "# Results\n\n"
        "Regional precipitation variance increases by 42% (p < 0.01) while steady-state tail latency drops from 420 ms to 180 ms.\n\n"
        "Fig. 2 (a) Spatial anomaly field across the target corridor; (b) vertical cross-section of vertical velocity and temperature anomalies.\n",
        encoding="utf-8",
    )
    (ex_dir / "thesis_zh.tex").write_text(
        "\\chapter{引言}\n\n"
        "然而，目前尚不清楚中纬度准双周振荡与高空环流持续性在同一雨季并存时的水汽通道配置差异，本章围绕这一问题展开分析。\n\n"
        "\\section{资料与方法}\n\n"
        "- 基于高空环流持续性与水汽通道的统一掩膜准则，在计算前剔除地形以下无效格点。\n"
        "- 采用准双周振荡带通滤波窗口提取低频分量，全程不作端点零填充插补。\n\n"
        "\\section{讨论}\n\n"
        "需指出的是，窄扇区短样本子集未达显著水平，这一局限反映了样本功效不足而非主导物理机制改变。\n\n"
        "\\section{本章小结}\n\n"
        "上述观测明确了冬季干动力定相触发作用；至于该耦合机制在海温增暖背景下如何响应，留待下一章数值敏感性试验检验。\n",
        encoding="utf-8",
    )

    res_ing = run_cli(str(EXEMPLAR_SCRIPT), "ingest", "--input-dir", str(ex_dir), "--output-dir", str(out_dir))
    assert res_ing.returncode == 0, res_ing.stderr
    assert (out_dir / "style_dna.md").is_file()
    ledger = json.loads((out_dir / "terminology_ledger.json").read_text(encoding="utf-8"))
    pterms = set(ledger["protected_terms"])

    # [BUG-7] Phrase-chunked N-gram distillation must extract real recurring terms and ZERO 7-char boundary garbage
    assert "水汽通道" in pterms
    assert "高空环流持续性" in pterms
    assert "准双周振荡" in pterms
    assert not any("基于高空" in t or "续性与" in t for t in pterms), pterms

    slices_file = out_dir / "exemplar_slices.jsonl"
    slices = [json.loads(l) for l in slices_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    observed_moves = {s["move"] for s in slices}
    assert {
        "intro_gap_framing",
        "method_justification",
        "ablation_decomposition",
        "results_finding_lead",
        "figure_callout_weave",
        "limitation_hedging",
        "thesis_chapter_bridge",
    } <= observed_moves

    # Canonical v0.2 move query
    q_canon = out_dir / "query_method_canon.json"
    rc_canon = run_cli(
        str(EXEMPLAR_SCRIPT),
        "query",
        "--store",
        str(slices_file),
        "--move",
        "method_justification",
        "--limit",
        "3",
        "--output",
        str(q_canon),
    )
    assert rc_canon.returncode == 0, rc_canon.stderr
    payload_canon = json.loads(q_canon.read_text(encoding="utf-8"))
    assert "STRICT STYLE-ONLY EXEMPLARS" in payload_canon["fact_isolation_notice"]
    assert payload_canon["returned_count"] == 3
    assert all(s["move"] == "method_justification" for s in payload_canon["slices"])

    # Backward-compatible v0.1 alias query (`method_boundary` -> `method_justification`)
    q_legacy = out_dir / "query_method_legacy.json"
    rc_legacy = run_cli(
        str(EXEMPLAR_SCRIPT),
        "query",
        "--store",
        str(slices_file),
        "--move",
        "method_boundary",
        "--limit",
        "3",
        "--output",
        str(q_legacy),
    )
    assert rc_legacy.returncode == 0, rc_legacy.stderr
    payload_legacy = json.loads(q_legacy.read_text(encoding="utf-8"))
    assert payload_legacy["resolved_move"] == "method_justification"
    assert payload_legacy["returned_count"] == 3


def test_metabolic_lessons_sha256_override_and_promote_retire(tmp_path: Path) -> None:
    anchor = tmp_path / "draft.md"
    anchor.write_text("Initial verified draft paragraph.\n", encoding="utf-8")
    lessons = tmp_path / "lessons.jsonl"

    for rule_txt in (
        "Use direct inline labels on wide 1D dumbbell plots",
        "Separate relative percentage from percentage points",
    ):
        r_add = run_cli(
            str(EXEMPLAR_SCRIPT),
            "lesson-add",
            "--lessons",
            str(lessons),
            "--rule",
            rule_txt,
            "--escape-hatch",
            "Yield when subplot width < 80 mm",
            "--anchor-file",
            str(anchor),
        )
        assert r_add.returncode == 0, r_add.stderr

    # Modify anchor file -> lesson-audit must mark needs_review
    anchor.write_text("Substantially rewritten draft paragraph.\n", encoding="utf-8")
    audit_out = tmp_path / "lesson_status.json"
    r_aud = run_cli(
        str(EXEMPLAR_SCRIPT),
        "lesson-audit",
        "--lessons",
        str(lessons),
        "--workspace",
        str(tmp_path),
        "--output",
        str(audit_out),
    )
    assert r_aud.returncode == 0, r_aud.stderr
    status = json.loads(audit_out.read_text(encoding="utf-8"))
    assert "L-001" in status["needs_review_ids"]

    # Path 1: Two author overrides -> automatic retirement
    run_cli(str(EXEMPLAR_SCRIPT), "lesson-retire", "--lessons", str(lessons), "--id", "L-001")
    run_cli(str(EXEMPLAR_SCRIPT), "lesson-retire", "--lessons", str(lessons), "--id", "L-001")

    # Path 2: Promote-and-Retire (`--superseded-by`) retires immediately in one step
    r_sup = run_cli(
        str(EXEMPLAR_SCRIPT),
        "lesson-retire",
        "--lessons",
        str(lessons),
        "--id",
        "L-002",
        "--superseded-by",
        "percent_vs_percentage_point_confusion",
    )
    assert r_sup.returncode == 0, r_sup.stderr

    rows = [json.loads(l) for l in lessons.read_text(encoding="utf-8").splitlines() if l.strip()]
    assert rows[0]["status"] == "retired"
    assert rows[1]["status"] == "retired"
    assert rows[1]["superseded_by"] == "percent_vs_percentage_point_confusion"


def test_manuscript_audit_whitelist_invariants_and_citations(tmp_path: Path) -> None:
    # Deliberately pass legacy preset path to verify Scheme A transparent alias routing!
    legacy_preset_path = SKILL_DIR / "presets" / "earth-physical-fields.yaml"

    clean_md = tmp_path / "paper_clean.md"
    clean_md.write_text(
        "# 区域降水多尺度环流机制\n\n"
        "基于再分析资料（Smith et al., 2020）并参考近期工程基准 [2]，水汽通道与高空波列完成空间锁相，区域平均差值介于 −20 至 −15 pp（p < 0.001），研究域跨度为 480 km × 180 km。\n\n"
        "## 参考文献\n\n"
        "[1] Smith, J., A. Lee, and B. Chen, 2020: Waveguide phase locking. J. Atmos. Sci., 77, 100-118.\n"
        "[2] Lin, H., 2023: High-throughput regional climate diagnostics. Geosci. Model Dev., 16, 401-415.\n",
        encoding="utf-8",
    )
    rep_clean = tmp_path / "rep_clean.json"
    rc_clean = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "manuscript_zh",
        "--preset",
        str(legacy_preset_path),
        "--target",
        str(clean_md),
        "--output",
        str(rep_clean),
        "--strict",
    )
    assert rc_clean.returncode == 0, rep_clean.read_text(encoding="utf-8")
    clean_data = json.loads(rep_clean.read_text(encoding="utf-8"))
    assert clean_data["preset"] == "stem-research-and-thesis"
    assert clean_data["fail_count"] == 0 and clean_data["warn_count"] == 0

    bad_md = tmp_path / "paper_bad.md"
    bad_md.write_text(
        "# 测试章节\n\n"
        "该物理脉络的框平均差值为 -15 至 -20 pp（p = 0.0005），残差为 -0.00，网格为 400 × 200 km（Wang et al., 2022）。\n\n"
        "## 参考文献\n\n"
        "- Liu, K., 2019: Unused entry.\n",
        encoding="utf-8",
    )
    rep_bad = tmp_path / "rep_bad.json"
    rc_bad = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "manuscript_zh",
        "--preset",
        str(legacy_preset_path),
        "--target",
        str(bad_md),
        "--output",
        str(rep_bad),
        "--strict",
    )
    assert rc_bad.returncode == 1
    bad_data = json.loads(rep_bad.read_text(encoding="utf-8"))
    triggered_rules = {i["rule"] for i in bad_data["issues"]}
    assert "ascending_negative_interval" in triggered_rules
    assert "negative_zero" in triggered_rules
    assert "resampling_floor_pvalue" in triggered_rules
    assert "incomplete_2d_unit" in triggered_rules
    assert "banned_domain_calque" in triggered_rules
    assert "citation_missing_in_references" in triggered_rules
    assert "uncited_reference_entry" in triggered_rules


def test_fail_closed_preset_and_non_overlapping_banned_automaton(tmp_path: Path) -> None:
    doc = tmp_path / "showcase.md"
    doc.write_text("该组件闭环赋能了灰度发布网关。\n", encoding="utf-8")
    out = tmp_path / "out.json"

    # [BUG-6] Misspelled preset must fail closed (exit 1), never return silent 0 FAIL
    rc_typo = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "showcase_zh",
        "--preset",
        str(tmp_path / "nonexistent-preset.yaml"),
        "--target",
        str(doc),
        "--output",
        str(out),
        "--strict",
    )
    assert rc_typo.returncode == 1
    assert "not found" in rc_typo.stderr.lower()

    # [BUG-6] '闭环赋能' must report exactly ONCE via longest-first automaton (no duplicate '赋能')
    rc_pack = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "showcase_zh",
        "--preset",
        "cs-ai-systems",
        "--target",
        str(doc),
        "--output",
        str(out),
        "--strict",
    )
    assert rc_pack.returncode == 1
    rep = json.loads(out.read_text(encoding="utf-8"))
    assert rep["preset"] == "engineering-project-showcase"
    calque_hits = [i["snippet"] for i in rep["issues"] if i["rule"] == "banned_domain_calque"]
    assert calque_hits == ["闭环赋能"]


def test_four_level_scope_and_resume_brief_submode(tmp_path: Path) -> None:
    ws = tmp_path / "workspace"
    (ws / ".research-collab").mkdir(parents=True)
    (ws / "services" / "gateway").mkdir(parents=True)

    (ws / ".research-collab" / "profile.yaml").write_text(
        json.dumps(
            {
                "preset": "engineering-project-showcase",
                "subscopes": {
                    "gateway": {
                        "path_prefix": "services/gateway",
                        "banned_calques_zh": {"万能网关": "隔离转发层"},
                        "protected_terms": ["组提交赋能桥"],
                    }
                },
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    gw_doc = ws / "services" / "gateway" / "review.md"
    gw_doc.write_text("组提交赋能桥淘汰了旧版万能网关，错误率为 -0.00%。\n", encoding="utf-8")

    # 1. `--scope global`: catches `-0.00%` (`negative_zero`) ONLY; ignores domain/project wordlists
    rep_global = tmp_path / "rep_global.json"
    run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "showcase_zh",
        "--scope",
        "global",
        "--preset",
        "engineering-project-showcase",
        "--target",
        str(gw_doc),
        "--output",
        str(rep_global),
    )
    g_data = json.loads(rep_global.read_text(encoding="utf-8"))
    assert {i["rule"] for i in g_data["issues"]} == {"negative_zero"}

    # 2. `--scope auto`: matches longest-prefix `gateway` subscope (protects `组提交赋能桥` from `赋能`, flags `万能网关` + `-0.00%`)
    rep_auto = tmp_path / "rep_auto.json"
    run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "showcase_zh",
        "--scope",
        "auto",
        "--target",
        str(gw_doc),
        "--output",
        str(rep_auto),
    )
    a_data = json.loads(rep_auto.read_text(encoding="utf-8"))
    assert a_data["scope"] == "gateway"
    calques = [i["snippet"] for i in a_data["issues"] if i["rule"] == "banned_domain_calque"]
    assert calques == ["万能网关"]

    # 3. `resume_brief` mode: allows leading bold anchor, flags scattered mid-sentence bold and >6 numbers
    resume_doc = tmp_path / "resume.md"
    resume_doc.write_text(
        "- **流量隔离验证器**：在 1–16 req/s 并发下将派发中位延迟由 16.2 ms 降至 4.4 ms。\n"
        "- 负责 **连接池** 与 **超时熔断** 改造，指标含 1、2、3、4、5、6、7 共七项参数。\n",
        encoding="utf-8",
    )
    rep_res = tmp_path / "rep_resume.json"
    rc_res = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "resume_brief",
        "--preset",
        "engineering-project-showcase",
        "--target",
        str(resume_doc),
        "--output",
        str(rep_res),
        "--strict",
    )
    assert rc_res.returncode == 1
    res_issues = json.loads(rep_res.read_text(encoding="utf-8"))["issues"]
    assert {(i["line"], i["rule"]) for i in res_issues} == {
        (2, "resume_scattered_bold"),
        (2, "excessive_number_density"),
    }


def test_manuscript_en_tex_braces_and_bib_closure(tmp_path: Path) -> None:
    (tmp_path / "refs.bib").write_text(
        "@article{smith2020,\n  author={Smith, J.},\n  year={2020}\n}\n"
        "@article{unused2019,\n  author={Unused, U.},\n  year={2019}\n}\n",
        encoding="utf-8",
    )
    tex_bad = tmp_path / "paper.tex"
    tex_bad.write_text(
        "% Comment with -0.00 and unbalanced { must be ignored\n"
        "\\section{Results\n"
        "Fig. 2 shows an anomaly of -1.0 to -2.5 K \\citep{smith2020, missing2024}.\n"
        "\\bibliography{refs}\n",
        encoding="utf-8",
    )
    out = tmp_path / "tex_rep.json"
    rc = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "manuscript_en_tex",
        "--preset",
        "stem-research-and-thesis",
        "--target",
        str(tex_bad),
        "--output",
        str(out),
        "--strict",
    )
    assert rc == rc  # check structured output
    assert rc.returncode == 1
    rules = {i["rule"] for i in json.loads(out.read_text(encoding="utf-8"))["issues"]}
    assert rules == {
        "unbalanced_latex_braces",
        "carrier_or_script_as_subject",
        "ascending_negative_interval",
        "citation_missing_in_references",
        "uncited_reference_entry",
    }


def test_plot_py_two_pass_ast_audit(tmp_path: Path) -> None:
    bad_plot = tmp_path / "plot_bad.py"
    bad_plot.write_text(
        "LABELS = {'a': 'Box-mean'}\n"
        "class PanelPlotter:\n"
        "    def __init__(self):\n"
        "        self.cbar_title = 'Sub-box flux'\n"
        "    def draw(self, ax, cbar):\n"
        "        ax.set_title(LABELS.get('a'))\n"
        "        cbar.set_label(self.cbar_title)\n"
        "        for lo, hi in [(1.2, 2.4)]:\n"
        "            msg = f'Range {-lo:.1f} to {-hi:.1f}'\n"
        "            ax.set_xlabel(msg)\n"
        "        ax.bar([1, 2], [3, 4], hatch='//')\n"
        "        ax.grid(True)\n",
        encoding="utf-8",
    )
    out_bad = tmp_path / "plot_bad.json"
    rc_bad = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "plot_py",
        "--preset",
        "stem-research-and-thesis",
        "--target",
        str(bad_plot),
        "--output",
        str(out_bad),
        "--strict",
    )
    assert rc_bad.returncode == 1
    bad_issues = json.loads(out_bad.read_text(encoding="utf-8"))["issues"]
    assert {i["rule"] for i in bad_issues} == {
        "banned_plot_workshop_label",
        "ascending_negative_interval",
        "discouraged_bar_hatch",
        "grid_missing_explicit_axis",
    }
    # Confirm BOTH `LABELS.get('a')` and `cbar.set_label(self.cbar_title)` were caught
    workshop_lines = {i["line"] for i in bad_issues if i["rule"] == "banned_plot_workshop_label"}
    assert {6, 7} <= workshop_lines

    # Clean multi-iteration loop (`(-hi, -lo)` per iteration) must NOT suffer cross-iteration Cartesian false positive
    clean_plot = tmp_path / "plot_clean.py"
    clean_plot.write_text(
        "RANGES = [(0.5, 1.5), (2.0, 3.0)]\n"
        "def draw(ax, cbar):\n"
        "    for lo, hi in RANGES:\n"
        "        ax.set_title(f'Anomaly ({-hi:.1f} to {-lo:.1f} W m$^{{-2}}$)')\n"
        "    cbar.set_label('$\\theta_{e}$ (K)')\n"
        "    ax.grid(axis='y', alpha=0.25)\n",
        encoding="utf-8",
    )
    out_clean = tmp_path / "plot_clean.json"
    rc_clean = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "plot_py",
        "--preset",
        "stem-research-and-thesis",
        "--target",
        str(clean_plot),
        "--output",
        str(out_clean),
        "--strict",
    )
    assert rc_clean.returncode == 0, out_clean.read_text(encoding="utf-8")
    rep_clean = json.loads(out_clean.read_text(encoding="utf-8"))
    assert rep_clean["fail_count"] == 0 and rep_clean["warn_count"] == 0


def test_ppt_zh_ooxml_archive_and_bitmap_srcrect(tmp_path: Path) -> None:
    # 1. Clean deck: 200x100 PNG cropped 25% left + 25% right (`srcRect l=25000, r=25000` -> 1:1 aspect)
    # rendered into a 1:1 square box (`cx=3000000, cy=3000000`) + vector `.svg` + sldNum `P09` placeholder
    clean_pptx = build_test_pptx(
        tmp_path / "clean_deck.pptx",
        [
            {
                "title": "一、系统隔离边界 -- 影子流量双容器回放消除默认值隐式回归",
                "body": ["三档稳态并发下派发中位耗时下降约 62%（p < 0.001）"],
                "notes": "这里展示单机双容器隔离边界；跨机房异步复制延迟不在本轮验证范围内。",
                "split_fonts": True,
                "pictures": [
                    {
                        "filename": "cropped_map.png",
                        "bytes": make_minimal_png(200, 100),
                        "src_rect": {"l": 25000, "r": 25000},
                        "cx": 3000000,
                        "cy": 3000000,
                    },
                    {
                        "filename": "schematic.svg",
                        "bytes": b'<svg xmlns="http://www.w3.org/2000/svg" width="400" height="100"/>',
                        "cx": 3000000,
                        "cy": 3000000,
                    },
                ],
            }
        ],
    )
    rep_clean = tmp_path / "ppt_clean.json"
    rc_clean = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "ppt_zh",
        "--preset",
        "engineering-project-showcase",
        "--check-split-fonts",
        "--target",
        str(clean_pptx),
        "--output",
        str(rep_clean),
        "--strict",
    )
    assert rc_clean.returncode == 0, rep_clean.read_text(encoding="utf-8")
    clean_payload = json.loads(rep_clean.read_text(encoding="utf-8"))
    assert clean_payload["fail_count"] == 0 and clean_payload["warn_count"] == 0

    # 2. Faulty deck: reordered presentation (`slide2` played as Slide 1), stretched JPEG (>0.2%),
    # raw `\n` and backtick in `<a:t>`, >2 visible p-values, alt-text workshop leak, and unsplit fonts
    bad_pptx = build_test_pptx(
        tmp_path / "bad_deck.pptx",
        [
            {
                "title": "备用页",
                "body": ["正常单行说明"],
            },
            {
                "title": "二、实验结果（p < 0.01）",
                "body": [
                    "含有裸换行\n与 `backtick` 且占比 68.42%（p < 0.01）",
                    "次级支线对比同样显著（p = 0.03）",
                ],
                "alt_descr": "stage2_canary_v3 chart",
                "pictures": [
                    {
                        "filename": "stretched.jpg",
                        "bytes": make_minimal_jpeg(200, 100),
                        "cx": 3000000,
                        "cy": 3000000,
                    }
                ],
            },
        ],
        presentation_order=[2, 1],
    )
    rep_bad = tmp_path / "ppt_bad.json"
    rc_bad = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "ppt_zh",
        "--preset",
        "engineering-project-showcase",
        "--check-split-fonts",
        "--target",
        str(bad_pptx),
        "--output",
        str(rep_bad),
        "--strict",
    )
    assert rc_bad.returncode == 1
    bad_issues = json.loads(rep_bad.read_text(encoding="utf-8"))["issues"]
    # Because `slide2.xml` is 1st in `presentation.xml`, all defects must be attributed to presentation slide 1!
    assert all(i["line"] == 1 for i in bad_issues)
    assert {i["rule"] for i in bad_issues} == {
        "workshop_jargon_leak",
        "slide_raw_newline_or_backtick",
        "slide_unsplit_cjk_latin_run",
        "slide_title_embedded_pvalue",
        "slide_percentage_overprecision",
        "slide_excessive_pvalues",
        "slide_bitmap_aspect_ratio_distortion",
    }


@pytest.mark.parametrize("eval_file", GOLDEN_EVAL_FILES, ids=lambda p: p.stem)
def test_evals_golden_counterexamples_and_pptx_packaging(eval_file: Path, tmp_path: Path) -> None:
    case = json.loads(eval_file.read_text(encoding="utf-8"))
    profile = case["carrier_profile"]
    preset = case["preset"]
    scope = case["scope"]

    before_doc = tmp_path / f"{case['id']}_before.md"
    after_doc = tmp_path / f"{case['id']}_after.md"
    before_doc.write_text(case["before_text"], encoding="utf-8")
    after_doc.write_text(case["after_text"], encoding="utf-8")

    rep_before = tmp_path / f"{case['id']}_rep_before.json"
    rc_before = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        profile,
        "--preset",
        preset,
        "--scope",
        scope,
        "--target",
        str(before_doc),
        "--output",
        str(rep_before),
        "--strict",
    )
    assert rc_before.returncode == 1
    before_payload = json.loads(rep_before.read_text(encoding="utf-8"))
    got_rules = {i["rule"] for i in before_payload["issues"]}
    assert got_rules == set(case["expected_audit_rules"])

    rep_after = tmp_path / f"{case['id']}_rep_after.json"
    rc_after = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        profile,
        "--preset",
        preset,
        "--scope",
        scope,
        "--target",
        str(after_doc),
        "--output",
        str(rep_after),
        "--strict",
    )
    assert rc_after.returncode == 0, rep_after.read_text(encoding="utf-8")
    after_payload = json.loads(rep_after.read_text(encoding="utf-8"))
    assert after_payload["fail_count"] == 0 and after_payload["warn_count"] == 0

    # If the golden fixture defines structured OOXML slide fields (`EVAL-S05`), test real `.pptx` archives too!
    if "before_slide" in case and "after_slide" in case:
        before_pptx = build_test_pptx(tmp_path / f"{case['id']}_before.pptx", [case["before_slide"]])
        after_pptx = build_test_pptx(tmp_path / f"{case['id']}_after.pptx", [case["after_slide"]])

        rep_bp = tmp_path / f"{case['id']}_pptx_before.json"
        rep_ap = tmp_path / f"{case['id']}_pptx_after.json"
        rc_bp = run_cli(
            str(AUDIT_SCRIPT),
            "--profile",
            "ppt_zh",
            "--preset",
            preset,
            "--scope",
            scope,
            "--target",
            str(before_pptx),
            "--output",
            str(rep_bp),
            "--strict",
        )
        assert rc_bp.returncode == 1
        assert {i["rule"] for i in json.loads(rep_bp.read_text(encoding="utf-8"))["issues"]} == set(
            case["expected_audit_rules"]
        )

        rc_ap = run_cli(
            str(AUDIT_SCRIPT),
            "--profile",
            "ppt_zh",
            "--preset",
            preset,
            "--scope",
            scope,
            "--target",
            str(after_pptx),
            "--output",
            str(rep_ap),
            "--strict",
        )
        assert rc_ap.returncode == 0, rep_ap.read_text(encoding="utf-8")
        ap_data = json.loads(rep_ap.read_text(encoding="utf-8"))
        assert ap_data["fail_count"] == 0 and ap_data["warn_count"] == 0

    # Verify companion carrier checks (`EVAL-S01` plot_py, `EVAL-S05` manuscript_zh)
    for idx, comp in enumerate(case.get("companion_checks", [])):
        ext = ".py" if comp["carrier_profile"] == "plot_py" else ".md"
        cb_doc = tmp_path / f"{case['id']}_comp{idx}_before{ext}"
        ca_doc = tmp_path / f"{case['id']}_comp{idx}_after{ext}"
        cb_doc.write_text(comp["before_text"], encoding="utf-8")
        ca_doc.write_text(comp["after_text"], encoding="utf-8")

        cb_rep = tmp_path / f"{case['id']}_comp{idx}_before.json"
        ca_rep = tmp_path / f"{case['id']}_comp{idx}_after.json"
        rc_cb = run_cli(
            str(AUDIT_SCRIPT),
            "--profile",
            comp["carrier_profile"],
            "--preset",
            comp["preset"],
            "--scope",
            comp["scope"],
            "--target",
            str(cb_doc),
            "--output",
            str(cb_rep),
            "--strict",
        )
        assert rc_cb.returncode == 1
        assert {i["rule"] for i in json.loads(cb_rep.read_text(encoding="utf-8"))["issues"]} == set(
            comp["expected_audit_rules"]
        )

        rc_ca = run_cli(
            str(AUDIT_SCRIPT),
            "--profile",
            comp["carrier_profile"],
            "--preset",
            comp["preset"],
            "--scope",
            comp["scope"],
            "--target",
            str(ca_doc),
            "--output",
            str(ca_rep),
            "--strict",
        )
        assert rc_ca.returncode == 0, ca_rep.read_text(encoding="utf-8")
        ca_data = json.loads(ca_rep.read_text(encoding="utf-8"))
        assert ca_data["fail_count"] == 0 and ca_data["warn_count"] == 0


@pytest.mark.parametrize("pc_file", POSITIVE_CONTROL_FILES, ids=lambda p: p.stem)
def test_evals_positive_controls_zero_false_positives(pc_file: Path, tmp_path: Path) -> None:
    pc = json.loads(pc_file.read_text(encoding="utf-8"))
    doc = tmp_path / f"{pc['id']}.md"
    doc.write_text(pc["text"], encoding="utf-8")
    rep = tmp_path / f"{pc['id']}_rep.json"

    rc = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        pc["carrier_profile"],
        "--preset",
        pc["preset"],
        "--scope",
        pc["scope"],
        "--target",
        str(doc),
        "--output",
        str(rep),
        "--strict",
    )
    assert rc.returncode == 0, rep.read_text(encoding="utf-8")
    payload = json.loads(rep.read_text(encoding="utf-8"))
    assert payload["fail_count"] == 0 and payload["warn_count"] == 0, payload["issues"]


@pytest.mark.parametrize("replay_file", BLIND_REPLAY_FILES, ids=lambda p: p.stem)
def test_stage4_end_to_end_blind_replay_pipeline(replay_file: Path, tmp_path: Path) -> None:
    assert len(GOLDEN_EVAL_FILES) == 10
    assert len(POSITIVE_CONTROL_FILES) == 8
    assert len(BLIND_REPLAY_FILES) == 2
    replay = json.loads(replay_file.read_text(encoding="utf-8"))

    # 1. Before pass on multi-paragraph unpolished summary
    before_md = tmp_path / "replay_before.md"
    before_md.write_text(replay["before_text"], encoding="utf-8")
    rep_b = tmp_path / "replay_before.json"
    rc_b = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        replay["carrier_profile"],
        "--preset",
        replay["preset"],
        "--scope",
        replay["scope"],
        "--target",
        str(before_md),
        "--output",
        str(rep_b),
        "--strict",
    )
    assert rc_b.returncode == 1
    b_rules = {i["rule"] for i in json.loads(rep_b.read_text(encoding="utf-8"))["issues"]}
    assert b_rules == set(replay["expected_before_rules"])
    assert {q["question_id"] for q in replay["cold_eye_audit"]} == {"Q1", "Q2", "Q3", "Q4", "Q5"}

    # 1b. Zero-config cold-start pass (`--scope auto`, no `--preset`) must auto-select preset and match 100%
    rep_b_zero = tmp_path / "replay_before_zeroconf.json"
    rc_bz = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        replay["carrier_profile"],
        "--scope",
        "auto",
        "--target",
        str(before_md),
        "--output",
        str(rep_b_zero),
        "--strict",
    )
    assert rc_bz.returncode == 1
    bz_payload = json.loads(rep_b_zero.read_text(encoding="utf-8"))
    assert bz_payload["preset"] == replay["preset"]
    assert {i["rule"] for i in bz_payload["issues"]} == set(replay["expected_before_rules"])

    # 2. After pass + Handover Narrative Bridge Appendix A/B/C verification (`0 FAIL, 0 WARN`)
    bridge = replay["handover_bridge"]
    full_deliverable = (
        replay["after_text"]
        + "\n\n## Appendix A 退化区间与适用边界\n\n"
        + "\n".join(f"- {x}" for x in bridge["appendix_a_soft_spots"])
        + "\n\n## Appendix B 冻结门禁未采用账本\n\n"
        + "\n".join(f"- {x}" for x in bridge["appendix_b_frozen_gate_rejections"])
        + "\n"
    )
    after_md = tmp_path / "replay_after.md"
    after_md.write_text(full_deliverable, encoding="utf-8")
    rep_a = tmp_path / "replay_after.json"
    rc_a = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        replay["carrier_profile"],
        "--preset",
        replay["preset"],
        "--scope",
        replay["scope"],
        "--target",
        str(after_md),
        "--output",
        str(rep_a),
        "--strict",
    )
    assert rc_a.returncode == 0, rep_a.read_text(encoding="utf-8")
    a_payload = json.loads(rep_a.read_text(encoding="utf-8"))
    assert a_payload["fail_count"] == 0 and a_payload["warn_count"] == 0


def test_manifest_and_plugin_version_parity_and_architecture_caps(tmp_path: Path) -> None:
    manifest = json.loads((SKILL_DIR / "manifest.yaml").read_text(encoding="utf-8"))
    root_plugin = json.loads((REPO_ROOT / "plugin.json").read_text(encoding="utf-8"))
    claude_plugin = json.loads((REPO_ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    cursor_plugin = json.loads((REPO_ROOT / ".cursor-plugin" / "plugin.json").read_text(encoding="utf-8"))
    pyproject_txt = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")

    expected_ver = "0.2.0"
    assert manifest["version"] == expected_ver
    assert root_plugin["version"] == expected_ver
    assert claude_plugin["version"] == expected_ver
    assert cursor_plugin["version"] == expected_ver
    assert f'version = "{expected_ver}"' in pyproject_txt
    assert root_plugin["$schema"] == "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"

    # Anti-ossification size caps: SKILL.md < 220 lines, each references/*.md < 10 KB, presets == 2 clean packs
    skill_lines = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8").splitlines()
    assert len(skill_lines) < 220, f"SKILL.md has {len(skill_lines)} lines (cap: 220)"
    for ref_file in (SKILL_DIR / "references").glob("*.md"):
        assert ref_file.stat().st_size < 10240, f"{ref_file.name} exceeds 10 KB"

    preset_files = sorted(p.name for p in (SKILL_DIR / "presets").glob("*.yaml"))
    assert preset_files == ["engineering-project-showcase.yaml", "stem-research-and-thesis.yaml"]

    # Non-destructive symlink installer test across all 4 agent harnesses
    fake_home = tmp_path / "fake_home"
    rc_inst = subprocess.run(
        ["bash", str(INSTALL_SCRIPT), "--target-home", str(fake_home), "--all"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert rc_inst.returncode == 0, rc_inst.stderr
    for rel_dir in (
        ".gemini/config/skills/research-collab",
        ".claude/skills/research-collab",
        ".agents/skills/research-collab",
        ".cursor/skills/research-collab",
    ):
        lnk = fake_home / rel_dir
        assert lnk.is_symlink() and lnk.resolve() == SKILL_DIR.resolve()


def test_boundary_values_empty_inputs_and_error_paths(tmp_path: Path) -> None:
    # 1. Empty prose file, empty plot_py file, and empty directory must return 0 FAIL, 0 WARN cleanly
    empty_md = tmp_path / "empty.md"
    empty_md.write_text("", encoding="utf-8")
    rep_em = tmp_path / "rep_empty_md.json"
    rc_em = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "manuscript_zh",
        "--preset",
        "stem-research-and-thesis",
        "--target",
        str(empty_md),
        "--output",
        str(rep_em),
        "--strict",
    )
    assert rc_em.returncode == 0
    assert json.loads(rep_em.read_text(encoding="utf-8"))["fail_count"] == 0

    empty_py = tmp_path / "empty.py"
    empty_py.write_text("", encoding="utf-8")
    rep_ep = tmp_path / "rep_empty_py.json"
    rc_ep = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "plot_py",
        "--preset",
        "stem-research-and-thesis",
        "--target",
        str(empty_py),
        "--output",
        str(rep_ep),
        "--strict",
    )
    assert rc_ep.returncode == 0

    # 2. Boundary values:
    #    - N = 99 with decimal % -> FAIL `small_sample_decimal_percentage`; N = 100 with decimal % -> PASS
    #    - Inline backtick `xargs -0` and multi-line HTML comment containing `-0.00` + wide numeric table -> PASS
    #    - `## 方法` section allowing structured bullets & `## 图注` allowing `图 1：` -> PASS
    boundary_clean = tmp_path / "boundary_clean.md"
    boundary_clean.write_text(
        "<!--\nMulti-line comment with -0.00 and Stage 2 that must be ignored\n-->\n"
        "# 结果\n\n"
        "在大样本组（N = 100）中阳性率为 42.5%，命令行参数如 `xargs -0` 不影响统计量（Δ = -0.0001）。\n\n"
        "| 并发档位 | 基线延迟 (ms) | 组提交延迟 (ms) | 边际收益 | 备注码 | 状态标记 |\n"
        "|---|---|---|---|---|---|\n"
        "| 16 req/s | 16.2 | 4.4 | 3.68 | A01 | PASS |\n\n"
        "## 方法\n\n"
        "- **掩膜定义**：统一剔除陆地格点。\n\n"
        "## 图注\n\n"
        "图 1：研究区域地形与站点分布。\n",
        encoding="utf-8",
    )
    rep_bc = tmp_path / "rep_bc.json"
    rc_bc = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "manuscript_zh",
        "--preset",
        "stem-research-and-thesis",
        "--target",
        str(boundary_clean),
        "--output",
        str(rep_bc),
        "--strict",
    )
    assert rc_bc.returncode == 0, rep_bc.read_text(encoding="utf-8")
    bc_data = json.loads(rep_bc.read_text(encoding="utf-8"))
    assert bc_data["fail_count"] == 0 and bc_data["warn_count"] == 0

    boundary_n99 = tmp_path / "boundary_n99.md"
    boundary_n99.write_text("在子集（N = 99）中事件发生率为 42.5%。\n", encoding="utf-8")
    rep_n99 = tmp_path / "rep_n99.json"
    rc_n99 = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "manuscript_zh",
        "--preset",
        "stem-research-and-thesis",
        "--target",
        str(boundary_n99),
        "--output",
        str(rep_n99),
        "--strict",
    )
    assert rc_n99.returncode == 1
    assert {i["rule"] for i in json.loads(rep_n99.read_text(encoding="utf-8"))["issues"]} == {
        "small_sample_decimal_percentage"
    }

    # 3. Bitmap aspect-ratio distortion exact 0.2% threshold:
    #    - 0.15% stretch (cx=1001500, cy=1000000 on 100x100 PNG) -> PASS
    #    - 0.25% stretch (cx=1002500, cy=1000000 on 100x100 PNG) -> FAIL
    pptx_015 = build_test_pptx(
        tmp_path / "b015.pptx",
        [
            {
                "title": "结论标题正常",
                "pictures": [{"filename": "p.png", "bytes": make_minimal_png(100, 100), "cx": 1001500, "cy": 1000000}],
            }
        ],
    )
    rep_015 = tmp_path / "rep_015.json"
    assert (
        run_cli(
            str(AUDIT_SCRIPT),
            "--profile",
            "ppt_zh",
            "--preset",
            "stem-research-and-thesis",
            "--target",
            str(pptx_015),
            "--output",
            str(rep_015),
            "--strict",
        ).returncode
        == 0
    )

    pptx_025 = build_test_pptx(
        tmp_path / "b025.pptx",
        [
            {
                "title": "结论标题正常",
                "pictures": [{"filename": "p.png", "bytes": make_minimal_png(100, 100), "cx": 1002500, "cy": 1000000}],
            }
        ],
    )
    rep_025 = tmp_path / "rep_025.json"
    assert (
        run_cli(
            str(AUDIT_SCRIPT),
            "--profile",
            "ppt_zh",
            "--preset",
            "stem-research-and-thesis",
            "--target",
            str(pptx_025),
            "--output",
            str(rep_025),
            "--strict",
        ).returncode
        == 1
    )

    # 4. Error paths: syntax-broken `.py`, corrupt `.pptx`, and missing `--target`
    broken_py = tmp_path / "broken.py"
    broken_py.write_text("def broken(:\n    pass\n", encoding="utf-8")
    rep_bpy = tmp_path / "rep_bpy.json"
    rc_bpy = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "plot_py",
        "--target",
        str(broken_py),
        "--output",
        str(rep_bpy),
        "--strict",
    )
    assert rc_bpy.returncode == 1
    assert json.loads(rep_bpy.read_text(encoding="utf-8"))["issues"][0]["rule"] == "python_syntax_error"

    corrupt_pptx = tmp_path / "corrupt.pptx"
    corrupt_pptx.write_bytes(b"not-a-zip-archive")
    rep_cppt = tmp_path / "rep_cppt.json"
    rc_cppt = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "ppt_zh",
        "--target",
        str(corrupt_pptx),
        "--output",
        str(rep_cppt),
        "--strict",
    )
    assert rc_cppt.returncode == 1
    assert json.loads(rep_cppt.read_text(encoding="utf-8"))["issues"][0]["rule"] == "invalid_pptx_archive"

    rc_missing = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "manuscript_zh",
        "--target",
        str(tmp_path / "does_not_exist.md"),
        "--output",
        str(tmp_path / "missing.json"),
    )
    assert rc_missing.returncode == 1


def test_public_tree_hygiene_and_external_root(tmp_path: Path) -> None:
    args = [str(PUBLIC_CHECK_SCRIPT)]
    if DEFAULT_EXTERNAL_PATTERNS.is_file():
        args.append("--require-external")
    rc = run_cli(*args)
    assert rc.returncode == 0, rc.stderr

    # Verify scanning an external temporary directory outside REPO_ROOT does not raise ValueError
    ext_dir = tmp_path / "release_export"
    ext_dir.mkdir()
    (ext_dir / "clean.md").write_text("Clean textbook benchmark note.\n", encoding="utf-8")
    rc_ext = run_cli(str(PUBLIC_CHECK_SCRIPT), "--root", str(ext_dir))
    assert rc_ext.returncode == 0, rc_ext.stderr


def make_minimal_bmp(width: int, height: int) -> bytes:
    file_hdr = b"BM" + struct.pack("<IHHI", 54, 0, 0, 54)
    dib_hdr = struct.pack("<IiiHHIIiiII", 40, width, -height, 1, 24, 0, 0, 2835, 2835, 0, 0)
    return file_hdr + dib_hdr


def make_minimal_webp_vp8x(width: int, height: int) -> bytes:
    w_m1 = (width - 1).to_bytes(3, "little")
    h_m1 = (height - 1).to_bytes(3, "little")
    vp8x = b"VP8X" + struct.pack("<I", 10) + b"\x00\x00\x00\x00" + w_m1 + h_m1
    return b"RIFF" + struct.pack("<I", 4 + len(vp8x)) + b"WEBP" + vp8x


def test_cjk_morpheme_preservation_and_nested_latex_headings(tmp_path: Path) -> None:
    ex_dir = tmp_path / "exemplars_adv"
    out_dir = tmp_path / "rc_out"
    ex_dir.mkdir()

    (ex_dir / "chapter.tex").write_text(
        "\\chapter{涡度收支与\\texorpdfstring{$Q_1$}{Q1}热源}\n\n"
        "前期土壤饱和度调控地表潜热通量，陆地掩膜与地形校正在非对称响应中决定在线推理服务延迟。\\\\% row break comment {\n\n"
        "饱和水汽压配合地表潜热通量及土壤饱和度共同影响在线推理服务与非对称响应的自由度估计。\n",
        encoding="utf-8",
    )
    rc = run_cli(str(EXEMPLAR_SCRIPT), "ingest", "--input-dir", str(ex_dir), "--output-dir", str(out_dir))
    assert rc.returncode == 0, rc.stderr

    dna_bytes = (out_dir / "style_dna.md").read_bytes()
    assert len(dna_bytes) < 3072

    ledger = json.loads((out_dir / "terminology_ledger.json").read_text(encoding="utf-8"))
    pterms = set(ledger["protected_terms"])
    assert {"地表潜热通量", "在线推理服务", "土壤饱和度", "非对称响应"} <= pterms
    assert not any(bad in pterms for bad in ("表潜热通量", "线推理服务", "土壤饱", "称响应")), pterms

    slices = [json.loads(l) for l in (out_dir / "exemplar_slices.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    assert slices[0]["heading"] == "涡度收支与\\texorpdfstring{$Q_1$}{Q1}热源"


def test_prose_and_latex_edge_cases_numbered_sections_citations_and_readme(tmp_path: Path) -> None:
    # 1. Numbered Markdown sections, single-author Chinese narrative citation, large N, ASCII s-1, cross-clause %/pp
    clean_ms = tmp_path / "numbered_clean.md"
    clean_ms.write_text(
        "# 1 引言\n\n"
        "在大规模观测集（$N = 10^4$，验证子集 N = 12,000，重抽样本 N = 1.5 × 10^4）上阳性率为 92.4%，"
        "当谐波模态阶数 $n = 3$ 时方差贡献为 34.6%。近地面动量协方差约为 2 × 5 m s-1（等价 2 × 5 m s−1），"
        "差值满足 10 - 0.0 = 10。演化特征与王五 (2021) 的铁塔观测一致，并在并发区间 [1, 16] req/s 下复现了经典结果 [1]。"
        "缓存命中率由 80% 升至 90%（提升 10 个百分点），同时尾延迟下降 10%。\n\n"
        "## 2 方法\n\n"
        "- **掩膜定义**：在 0.0 s 初始时刻统一剔除地形以下无效格点。\n"
        "- 0.0 s 时刻完成冷启动采样对齐。\n\n"
        "## 附录A\n\n"
        "- 补充诊断条目不计入正文列表违规。\n\n"
        "## 6 参考文献\n\n"
        "[1] Smith, J., & Lee, A. (2020). Nocturnal inversion erosion. Boundary-Layer Meteorol., 175, 45-68.\n"
        "- 王五, 2021: 冬季晴夜近地面逆温层铁塔观测. 大气科学, 45, 100-112.\n",
        encoding="utf-8",
    )
    rep_ms = tmp_path / "rep_ms.json"
    rc_ms = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "manuscript_zh",
        "--preset",
        "stem-research-and-thesis",
        "--target",
        str(clean_ms),
        "--output",
        str(rep_ms),
        "--strict",
    )
    assert rc_ms.returncode == 0, rep_ms.read_text(encoding="utf-8")
    ms_payload = json.loads(rep_ms.read_text(encoding="utf-8"))
    assert ms_payload["fail_count"] == 0 and ms_payload["warn_count"] == 0

    # Missing single-author Chinese narrative citation must trigger `citation_missing_in_references`
    miss_zh = tmp_path / "miss_zh.md"
    miss_zh.write_text(
        "# 结果\n\n王五 (2021) 指出近地面逆温层在弱风夜显著增强。\n\n## 参考文献\n\n- 李四, 2019: 其他观测. 大气科学, 43, 1-10.\n",
        encoding="utf-8",
    )
    rep_mz = tmp_path / "rep_mz.json"
    rc_mz = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "manuscript_zh",
        "--preset",
        "stem-research-and-thesis",
        "--target",
        str(miss_zh),
        "--output",
        str(rep_mz),
        "--strict",
    )
    assert rc_mz.returncode == 1
    assert {i["rule"] for i in json.loads(rep_mz.read_text(encoding="utf-8"))["issues"]} == {
        "citation_missing_in_references",
        "uncited_reference_entry",
    }

    # 2. `showcase_zh` directory audit must discover flagship `README.md` (and workspace `protected_terms` mask workshop tokens)
    sc_repo = tmp_path / "flagship_repo"
    (sc_repo / ".research-collab").mkdir(parents=True)
    (sc_repo / ".research-collab" / "profile.yaml").write_text(
        json.dumps({"preset": "engineering-project-showcase", "protected_terms": ["Stage 2"]}),
        encoding="utf-8",
    )
    (sc_repo / "README.md").write_text("Stage 2 火箭助推器遥测网关闭环赋能了实时解码。\n", encoding="utf-8")
    rep_sc = tmp_path / "rep_sc.json"
    rc_sc = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "showcase_zh",
        "--scope",
        "project",
        "--target",
        str(sc_repo),
        "--output",
        str(rep_sc),
        "--strict",
    )
    assert rc_sc.returncode == 1
    sc_data = json.loads(rep_sc.read_text(encoding="utf-8"))
    assert sc_data["files_audited"] == 1
    # `Stage 2` is protected by workspace profile.yaml, while `闭环赋能` in README.md is caught!
    assert [i["rule"] for i in sc_data["issues"]] == ["banned_domain_calque"]

    # 3. English LaTeX `\section{Data and Methods}`, `\caption{Fig. 1 shows...}`, `\nocite{*}`, and `\\\\%` comment
    (tmp_path / "clean_refs.bib").write_text(
        "@article{smith2020,\n  author={Smith, J.},\n  year={2020}\n}\n",
        encoding="utf-8",
    )
    clean_tex = tmp_path / "clean_paper.tex"
    clean_tex.write_text(
        "\\section{Data and Methods}\n"
        "Table 1 lists the reanalysis datasets and filter windows.\n"
        "\\begin{figure}\n"
        "\\caption{Fig. 1 shows the experimental domain.}\n"
        "\\end{figure}\n"
        "a = 1 \\\\% row break followed by comment with { brace\n"
        "\\nocite{*}\n"
        "\\bibliography{clean_refs}\n",
        encoding="utf-8",
    )
    rep_ctex = tmp_path / "rep_ctex.json"
    rc_ctex = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "manuscript_en_tex",
        "--preset",
        "stem-research-and-thesis",
        "--target",
        str(clean_tex),
        "--output",
        str(rep_ctex),
        "--strict",
    )
    assert rc_ctex.returncode == 0, rep_ctex.read_text(encoding="utf-8")
    ctex_data = json.loads(rep_ctex.read_text(encoding="utf-8"))
    assert ctex_data["fail_count"] == 0 and ctex_data["warn_count"] == 0


def test_plot_py_advanced_ast_and_pptx_table_group_bmp_webp(tmp_path: Path) -> None:
    # 1. Advanced plot_py AST: `plt.title`, `AugAssign (+=)`, `zip` + `%`, `ListComp` ticklabels, propagated & cleared `__struct__`
    adv_py = tmp_path / "adv_plot.py"
    adv_py.write_text(
        "import matplotlib.pyplot as plt\n"
        "def draw(ax, lo, hi, pval):\n"
        "    plt.title(f'Box-mean ({-lo:.1f} to {-hi:.1f}, p = {pval:.4f})')\n"
        "    lbl = 'Valid '\n"
        "    lbl += 'Sub-box'\n"
        "    plt.ylabel(lbl)\n"
        "    for a, b in zip([1.5], [3.0]):\n"
        "        ax.set_xlabel('Range %.1f to %.1f' % (-a, -b))\n"
        "    ax.set_xticklabels([f'Stage {i}' for i in [1, 2]])\n"
        "    sub = f'p = {pval:.4f}'\n"
        "    full = f'Result ({sub})'\n"
        "    ax.set_ylabel(full)\n"
        "    t = f'Draft p = {pval:.4f}'\n"
        "    t = 'Clean final title'\n"
        "    ax.set_title(t)\n",
        encoding="utf-8",
    )
    rep_py = tmp_path / "rep_adv_py.json"
    rc_py = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "plot_py",
        "--preset",
        "stem-research-and-thesis",
        "--target",
        str(adv_py),
        "--output",
        str(rep_py),
        "--strict",
    )
    assert rc_py.returncode == 1
    py_issues = json.loads(rep_py.read_text(encoding="utf-8"))["issues"]
    flagged_lines = {i["line"] for i in py_issues}
    assert {3, 6, 8, 9, 12} <= flagged_lines
    assert 15 not in flagged_lines

    # 2. Multi-line speaker notes in Markdown `ppt_zh` must remain in notes mode across lines
    md_slides = tmp_path / "notes_multiline.md"
    md_slides.write_text(
        "# 一、系统隔离边界 -- 双容器影子回放拦截隐式回归\n"
        "- 稳态并发下派发耗时下降约 62%\n\n"
        "备注：\n"
        "这里补充说明定量细节：子样本占 68.42%，第一组（p = 0.02）、第二组（p = 0.03）与第三组（p = 0.04）。\n",
        encoding="utf-8",
    )
    rep_mds = tmp_path / "rep_mds.json"
    rc_mds = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "ppt_zh",
        "--preset",
        "engineering-project-showcase",
        "--target",
        str(md_slides),
        "--output",
        str(rep_mds),
        "--strict",
    )
    assert rc_mds.returncode == 0, rep_mds.read_text(encoding="utf-8")

    # 3. OOXML `.pptx` table cells (`<a:tbl>`), `<p:grpSp>` stretched BMP, stretched WebP, and missing `presentation.xml`
    pptx_adv = tmp_path / "table_grp_bmp_webp.pptx"
    with zipfile.ZipFile(pptx_adv, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "ppt/presentation.xml",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<p:presentation xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            '<p:sldIdLst><p:sldId id="256" r:id="rId1"/></p:sldIdLst></p:presentation>',
        )
        zf.writestr(
            "ppt/_rels/presentation.xml.rels",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide1.xml"/>'
            "</Relationships>",
        )
        zf.writestr("ppt/media/grp.bmp", make_minimal_bmp(100, 100))
        zf.writestr("ppt/media/wide.webp", make_minimal_webp_vp8x(200, 100))
        zf.writestr(
            "ppt/slides/_rels/slide1.xml.rels",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rGrpBmp" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="../media/grp.bmp"/>'
            '<Relationship Id="rWebp" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="../media/wide.webp"/>'
            "</Relationships>",
        )
        zf.writestr(
            "ppt/slides/slide1.xml",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
            'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            "<p:cSld><p:spTree>"
            '<p:graphicFrame><a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/table">'
            "<a:tbl><a:tr><a:tc><a:txBody><a:bodyPr/><a:p><a:r><a:t>闭环赋能占比 68.42%</a:t></a:r></a:p></a:txBody></a:tc></a:tr></a:tbl>"
            "</a:graphicData></a:graphic></p:graphicFrame>"
            "<p:grpSp>"
            '<p:nvGrpSpPr><p:cNvPr id="70" name="Group 1"/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
            '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="2000000" cy="1000000"/>'
            '<a:chOff x="0" y="0"/><a:chExt cx="1000000" cy="1000000"/></a:xfrm></p:grpSpPr>'
            '<p:pic><p:nvPicPr><p:cNvPr id="71" name="PicInGrp"/><p:cNvPicPr/><p:nvPr/></p:nvPicPr>'
            '<p:blipFill><a:blip r:embed="rGrpBmp"/></p:blipFill>'
            '<p:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="1000000" cy="1000000"/></a:xfrm></p:spPr>'
            "</p:pic></p:grpSp>"
            '<p:pic><p:nvPicPr><p:cNvPr id="72" name="WebpPic"/><p:cNvPicPr/><p:nvPr/></p:nvPicPr>'
            '<p:blipFill><a:blip r:embed="rWebp"/></p:blipFill>'
            '<p:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="1000000" cy="1000000"/></a:xfrm></p:spPr>'
            "</p:pic>"
            "</p:spTree></p:cSld></p:sld>",
        )

    rep_adv_ppt = tmp_path / "rep_adv_ppt.json"
    rc_adv_ppt = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "ppt_zh",
        "--preset",
        "engineering-project-showcase",
        "--target",
        str(pptx_adv),
        "--output",
        str(rep_adv_ppt),
        "--strict",
    )
    assert rc_adv_ppt.returncode == 1
    ppt_issues = json.loads(rep_adv_ppt.read_text(encoding="utf-8"))["issues"]
    assert {i["rule"] for i in ppt_issues} == {
        "banned_domain_calque",
        "slide_percentage_overprecision",
        "slide_bitmap_aspect_ratio_distortion",
    }
    assert sum(1 for i in ppt_issues if i["rule"] == "slide_bitmap_aspect_ratio_distortion") == 2

    empty_zip = tmp_path / "no_presentation.pptx"
    with zipfile.ZipFile(empty_zip, "w") as zf:
        zf.writestr("dummy.txt", "placeholder")
    rep_ez = tmp_path / "rep_ez.json"
    rc_ez = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "ppt_zh",
        "--target",
        str(empty_zip),
        "--output",
        str(rep_ez),
        "--strict",
    )
    assert rc_ez.returncode == 1
    assert json.loads(rep_ez.read_text(encoding="utf-8"))["issues"][0]["rule"] == "invalid_pptx_archive"


def test_directory_mode_per_file_subscopes_resolution(tmp_path: Path) -> None:
    ws = tmp_path / "ws"
    (ws / ".research-collab").mkdir(parents=True)
    (ws / "services" / "gateway").mkdir(parents=True)
    (ws / "services" / "storage").mkdir(parents=True)

    (ws / ".research-collab" / "profile.yaml").write_text(
        json.dumps(
            {
                "preset": "engineering-project-showcase",
                "banned_calques_zh": {"全局泡沫词": "标准组件"},
                "subscopes": {
                    "gateway": {
                        "path_prefix": "./services/gateway/",
                        "protected_terms": ["组提交赋能桥"],
                        "banned_calques_zh": {"万能网关": "隔离转发层"},
                    },
                    "storage": {
                        "path_prefix": "services\\storage",
                        "protected_terms": ["双缓冲抓手池"],
                        "banned_calques_zh": {"魔法落盘": "顺序追加写"},
                    },
                },
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    # Root README sits in `project` scope (neither `组提交赋能桥` nor `双缓冲抓手池` is protected here)
    (ws / "README.md").write_text("主线采用全局泡沫词，暂未接入组提交赋能桥。\n", encoding="utf-8")
    # Gateway review sits in `gateway` subscope (`组提交赋能桥` protected; `万能网关` banned)
    (ws / "services" / "gateway" / "review.md").write_text("组提交赋能桥替代了旧版万能网关。\n", encoding="utf-8")
    # Storage bench sits in `storage` subscope (`双缓冲抓手池` protected; `魔法落盘` banned; `万能网关` not banned here)
    (ws / "services" / "storage" / "bench.md").write_text("双缓冲抓手池消除了魔法落盘与旧万能网关开销。\n", encoding="utf-8")

    rep_dir = tmp_path / "rep_ws_dir.json"
    rc_dir = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "showcase_zh",
        "--scope",
        "auto",
        "--target",
        str(ws),
        "--output",
        str(rep_dir),
        "--strict",
    )
    assert rc_dir.returncode == 1
    payload = json.loads(rep_dir.read_text(encoding="utf-8"))
    assert payload["files_audited"] == 3
    scope_by_file = {m["file"]: m["scope"] for m in payload["metrics"]}
    assert scope_by_file == {
        "README.md": "project",
        "services/gateway/review.md": "gateway",
        "services/storage/bench.md": "storage",
    }

    hits_by_file: dict[str, list[str]] = {}
    for iss in payload["issues"]:
        hits_by_file.setdefault(iss["file"], []).append(iss["snippet"])
    assert sorted(hits_by_file["README.md"]) == ["全局泡沫词", "赋能"]
    assert hits_by_file["services/gateway/review.md"] == ["万能网关"]
    assert hits_by_file["services/storage/bench.md"] == ["魔法落盘"]

    # Auditing a subdirectory whose files all share one subscope reports `scope == "gateway"`
    rep_gw_dir = tmp_path / "rep_gw_dir.json"
    run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "showcase_zh",
        "--scope",
        "auto",
        "--target",
        str(ws / "services" / "gateway"),
        "--output",
        str(rep_gw_dir),
    )
    assert json.loads(rep_gw_dir.read_text(encoding="utf-8"))["scope"] == "gateway"


def test_percent_vs_pp_intra_clause_and_cross_metric_boundaries(tmp_path: Path) -> None:
    # 1. Intra-clause `pp` elsewhere must NOT suppress catching `%` used for percentage-point drop
    fn_cases = [
        "准确率由 92.4% 降至 88.8%（下降 3.60%，超出 2.0 pp 门限）。\n",
        "准确率由 92.4% 降至 88.8%（超出 2.0 pp 门限，下降 3.60%）。\n",
        "准确率由 92.4% 降至 88.8%（门限 2.0 pp），下降 3.60%。\n",
        "准确率由 92.4% 降至 88.8%，显著下降 3.60%。\n",
    ]
    for idx, text in enumerate(fn_cases):
        f_bad = tmp_path / f"pp_fn_{idx}.md"
        f_bad.write_text(text, encoding="utf-8")
        rep_bad = tmp_path / f"rep_pp_fn_{idx}.json"
        rc_bad = run_cli(
            str(AUDIT_SCRIPT),
            "--profile",
            "showcase_zh",
            "--scope",
            "global",
            "--target",
            str(f_bad),
            "--output",
            str(rep_bad),
            "--strict",
        )
        assert rc_bad.returncode == 1, text
        issues = json.loads(rep_bad.read_text(encoding="utf-8"))["issues"]
        assert [i["rule"] for i in issues] == ["percent_vs_percentage_point_confusion"]
        assert issues[0]["snippet"] == "下降 3.60%"

    # 2. Cross-metric coincidental numeric match and explicit trailing `pp` unit must produce 0 false positives
    fp_clean = tmp_path / "pp_cross_metric_clean.md"
    fp_clean.write_text(
        "尾延迟下降 10%，缓存命中率由 90% 降至 80%（下降 10 个百分点）。\n"
        "请求超时率改善 10%，连接复用率由 90% 降至 80%。\n"
        "缓存命中率由 90% 降至 80%，尾延迟下降 10%。\n"
        "尾延迟在首轮压测中保持平稳，缓存命中率由 90% 降至 80%，尾延迟下降 10%。\n"
        "缓存命中率由 90% 降至 80%（下降 10 个百分点），尾延迟下降 10%。\n"
        "当缓存命中率由 90% 降至 80% 时尾延迟下降 10%。\n"
        "准确率由 92.4% 降至 88.8%，下降 3.6% pp。\n",
        encoding="utf-8",
    )
    for scope in ("global", "pack"):
        rep_clean = tmp_path / f"rep_pp_clean_{scope}.json"
        rc_clean = run_cli(
            str(AUDIT_SCRIPT),
            "--profile",
            "showcase_zh",
            "--scope",
            scope,
            "--target",
            str(fp_clean),
            "--output",
            str(rep_clean),
            "--strict",
        )
        assert rc_clean.returncode == 0, rep_clean.read_text(encoding="utf-8")
        clean_data = json.loads(rep_clean.read_text(encoding="utf-8"))
        assert clean_data["fail_count"] == 0 and clean_data["warn_count"] == 0


def test_ppt_zh_slide_vs_line_numbers_text_rules_and_slide_number_cap(tmp_path: Path) -> None:
    # 1. Single-slide Markdown script with violation on file line 14 must report line=14 and 'Slide 1' (never 'Slide 14')
    lines = ["# 一、机制概览 -- 冷锋触发与近海潜热反馈"] + [""] * 11 + ["备注：", "误差改善 1.94%（四舍五入达 2% 容忍门限），耗时约 15 ms 左右，跨度 1,350 km。"]
    assert len(lines) == 14
    one_slide_md = tmp_path / "one_slide_line14.md"
    one_slide_md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    rep_one = tmp_path / "rep_one_slide.json"
    rc_one = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "ppt_zh",
        "--preset",
        "stem-research-and-thesis",
        "--target",
        str(one_slide_md),
        "--output",
        str(rep_one),
        "--strict",
    )
    assert rc_one.returncode == 1
    one_data = json.loads(rep_one.read_text(encoding="utf-8"))
    assert one_data["metrics"][0]["slides_audited"] == 1
    assert {i["rule"] for i in one_data["issues"]} == {
        "post_hoc_gate_rounding",
        "synonymous_reduplication",
        "chinese_four_digit_thousands_comma",
    }
    for iss in one_data["issues"]:
        assert iss["line"] == 14
        assert "Slide 1" in iss["message"]
        assert "Slide 14" not in iss["message"]

    # 2. `max_numbers_per_slide: 6` cap: 6 visible core numbers (+ bullet ordinals + speaker-note numbers) -> 0 WARN;
    #    7 visible core numbers on Slide 2 -> WARN `excessive_number_density` on Slide 2
    two_slides_md = tmp_path / "two_slides_nums.md"
    two_slides_md.write_text(
        "# 一、稳态吞吐概览\n"
        "1. 并发 16 路下中位延迟由 15.8 ms 降至 4.2 ms\n"
        "2. 吞吐由 120 req/s 升至 310 req/s，错误率低于 0.2%\n"
        "备注：补充 7、8、9、10、11、12、13 共七项内部参考值不计入正片可见数字。\n"
        "---\n"
        "# 二、过载参数堆砌页\n"
        "- 正片塞入 1、2、3、4、5、6、7 共七个可见核心数字\n",
        encoding="utf-8",
    )
    rep_two = tmp_path / "rep_two_slides.json"
    rc_two = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "ppt_zh",
        "--preset",
        "engineering-project-showcase",
        "--target",
        str(two_slides_md),
        "--output",
        str(rep_two),
        "--strict",
    )
    assert rc_two.returncode == 0
    two_data = json.loads(rep_two.read_text(encoding="utf-8"))
    assert two_data["fail_count"] == 0 and two_data["warn_count"] == 1
    warn_iss = two_data["issues"][0]
    assert warn_iss["rule"] == "excessive_number_density"
    assert warn_iss["severity"] == "WARN"
    assert warn_iss["line"] == 6
    assert "Slide 2" in warn_iss["message"]

    # 3. Same `max_numbers_per_slide` + new text checks inside binary OOXML `.pptx`
    crowded_pptx = build_test_pptx(
        tmp_path / "crowded.pptx",
        [
            {
                "title": "一、过载正片标题",
                "body": ["指标 1、2、3、4、5、6、7 且跨度 1,350 km，约 12 ms 左右，四舍五入达 2% 目标"],
            }
        ],
    )
    rep_cp = tmp_path / "rep_crowded_pptx.json"
    rc_cp = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "ppt_zh",
        "--preset",
        "engineering-project-showcase",
        "--target",
        str(crowded_pptx),
        "--output",
        str(rep_cp),
        "--strict",
    )
    assert rc_cp.returncode == 1
    cp_rules = {i["rule"] for i in json.loads(rep_cp.read_text(encoding="utf-8"))["issues"]}
    assert {
        "excessive_number_density",
        "chinese_four_digit_thousands_comma",
        "synonymous_reduplication",
        "post_hoc_gate_rounding",
    } <= cp_rules


def test_showcase_long_parenthetical_backtick_metrics_and_zeroconf_autoload(tmp_path: Path) -> None:
    # 1. `showcase_zh` enforces `max_parenthetical_chars: 36` (WARN) and `_PURE_METRIC_SPAN_RE` unmasks backticked
    #    Chinese intervals (`至`/`到`/`～`) and `p = ...` spans while keeping real code (`xargs -0`, `p = 0`) masked.
    sc_doc = tmp_path / "showcase_check.md"
    sc_doc.write_text(
        "请求网关在三档并发下保持稳定（此处括号塞入超过三十六个汉字的冗长背景配置描述，包含套接字缓冲区尺寸、网卡队列绑核映射、预热轮次丢弃规则与连接池空闲回收阈值等本应移入实验设置专节的细节）。\n"
        "温度距平介于 `-1.20 至 -2.40 K`、`-1.50 到 -3.00 K` 及 `-0.80 ～ -1.90 K`，Bootstrap 重抽样显示 `p = 0.0005`。\n",
        encoding="utf-8",
    )
    rep_sc = tmp_path / "rep_sc_check.json"
    rc_sc = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "showcase_zh",
        "--target",
        str(sc_doc),
        "--output",
        str(rep_sc),
        "--strict",
    )
    assert rc_sc.returncode == 1
    sc_payload = json.loads(rep_sc.read_text(encoding="utf-8"))
    assert sc_payload["preset"] == "engineering-project-showcase"
    sc_rules = [i["rule"] for i in sc_payload["issues"]]
    assert sc_rules.count("long_parenthetical") == 1
    assert sc_rules.count("ascending_negative_interval") == 3
    assert sc_rules.count("resampling_floor_pvalue") == 1

    # Verify code-like inline spans (`p = 0`, `-0`, `xargs -0`) and Fisher exact `` `P = 0.0004` `` produce 0 false positives
    code_clean = tmp_path / "code_clean.md"
    code_clean.write_text(
        "初始化游标 `p = 0` 并通过 `xargs -0`（参数 `-0`）传递路径；稀有故障列联表经双侧 Fisher 精确检验得 `P = 0.0004`。\n",
        encoding="utf-8",
    )
    rep_cc = tmp_path / "rep_cc.json"
    rc_cc = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "showcase_zh",
        "--target",
        str(code_clean),
        "--output",
        str(rep_cc),
        "--strict",
    )
    assert rc_cc.returncode == 0, rep_cc.read_text(encoding="utf-8")
    cc_data = json.loads(rep_cc.read_text(encoding="utf-8"))
    assert cc_data["fail_count"] == 0 and cc_data["warn_count"] == 0

    # 2. Cold-start workspace with ONLY `.research-collab/terminology_ledger.json` (no `profile.yaml`, no `--preset`,
    #    no `--terminology`): `--scope auto` auto-loads `terminology_ledger.json` and auto-selects preset by `--profile`!
    cold_ws = tmp_path / "cold_ws"
    (cold_ws / ".research-collab").mkdir(parents=True)
    (cold_ws / ".research-collab" / "terminology_ledger.json").write_text(
        json.dumps({"protected_terms": ["物理脉络涡度通量", "流式赋能网关"]}, ensure_ascii=False),
        encoding="utf-8",
    )
    ms_doc = cold_ws / "chapter.md"
    ms_doc.write_text("夏季物理脉络涡度通量沿锋区向东输送。\n", encoding="utf-8")
    rep_ms_auto = tmp_path / "rep_ms_auto.json"
    rc_ms_auto = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "manuscript_zh",
        "--scope",
        "auto",
        "--target",
        str(ms_doc),
        "--output",
        str(rep_ms_auto),
        "--strict",
    )
    assert rc_ms_auto.returncode == 0, rep_ms_auto.read_text(encoding="utf-8")
    ms_auto_data = json.loads(rep_ms_auto.read_text(encoding="utf-8"))
    assert ms_auto_data["scope"] == "project"
    assert ms_auto_data["preset"] == "stem-research-and-thesis"
    assert ms_auto_data["fail_count"] == 0 and ms_auto_data["warn_count"] == 0

    # In `--scope pack` (pure starter pack without workspace ledger), `物理脉络` inside `物理脉络涡度通量` IS caught!
    rep_ms_pack = tmp_path / "rep_ms_pack.json"
    rc_ms_pack = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "manuscript_zh",
        "--scope",
        "pack",
        "--target",
        str(ms_doc),
        "--output",
        str(rep_ms_pack),
        "--strict",
    )
    assert rc_ms_pack.returncode == 1
    ms_pack_data = json.loads(rep_ms_pack.read_text(encoding="utf-8"))
    assert ms_pack_data["preset"] == "stem-research-and-thesis"
    assert [i["snippet"] for i in ms_pack_data["issues"]] == ["物理脉络"]


def test_adversarial_percent_pp_nested_parens_compound_verbs_and_head_subjects(tmp_path: Path) -> None:
    # 1. Nested parentheticals inside `a% -> b%`, compound directional verbs, multi-char modifiers, and scope-qualified pre-pairs
    fn_cases = [
        ("准确率由 92.4%（训练集 95.0%）降至 88.8%，下降 3.60%。\n", "下降 3.60%"),
        ("准确率由约 92.4% 降至约 88.8%，下降 3.60%。\n", "下降 3.60%"),
        ("准确率从 92.4% 下降至 88.8%（下降 3.60%）。\n", "下降 3.60%"),
        ("发生率由 46.88% 提升至 62.50%（增长 15.62%）。\n", "增长 15.62%"),
        ("准确率由 92.4% 降至 88.8%（下降了约 3.60%）。\n", "下降了约 3.60%"),
        ("准确率下降 3.60%（测试集由 92.4% 降至 88.8%）。\n", "下降 3.60%"),
        ("准确率下降 3.60%（自 92.4% 降至 88.8%）。\n", "下降 3.60%"),
        ("准确率由 92.4% 降至 88.8%（超出 2.0 pp 门限，故判定准确率下降 3.60% 不可接受）。\n", "下降 3.60%"),
    ]
    for idx, (text, expected_snip) in enumerate(fn_cases):
        f_bad = tmp_path / f"adv_pp_fn_{idx}.md"
        f_bad.write_text(text, encoding="utf-8")
        rep_bad = tmp_path / f"rep_adv_pp_fn_{idx}.json"
        rc_bad = run_cli(
            str(AUDIT_SCRIPT),
            "--profile",
            "showcase_zh",
            "--scope",
            "global",
            "--target",
            str(f_bad),
            "--output",
            str(rep_bad),
            "--strict",
        )
        assert rc_bad.returncode == 1, text
        issues = json.loads(rep_bad.read_text(encoding="utf-8"))["issues"]
        assert [i["rule"] for i in issues] == ["percent_vs_percentage_point_confusion"], issues
        assert issues[0]["snippet"] == expected_snip

    # 2. Inner non-`%` metric transitions inside parens and prepositional-frame substring traps -> 0 false positives
    fp_doc = tmp_path / "adv_pp_fp.md"
    fp_doc.write_text(
        "缓存命中率由 90% 降至 80%（吞吐量由 100 req/s 降至 90 req/s，下降 10%）。\n"
        "缓存命中率由 90% 降至 80%（吞吐量从 200 req/s 降至 180 req/s，大幅下降 10%）。\n"
        "在高尾延迟场景下缓存命中率由 90% 降至 80%，尾延迟下降 10%。\n"
        "写入吞吐与缓存命中率中后者由 90% 降至 80%，写入吞吐下降 10%。\n"
        "请求耗时下降 10%（缓存命中率由 90% 降至 80%）。\n"
        "当缓存命中率由 90% 降至 80% 时，尾延迟下降 10%。\n",
        encoding="utf-8",
    )
    rep_fp = tmp_path / "rep_adv_pp_fp.json"
    rc_fp = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "showcase_zh",
        "--scope",
        "pack",
        "--target",
        str(fp_doc),
        "--output",
        str(rep_fp),
        "--strict",
    )
    assert rc_fp.returncode == 0, rep_fp.read_text(encoding="utf-8")
    fp_data = json.loads(rep_fp.read_text(encoding="utf-8"))
    assert fp_data["fail_count"] == 0 and fp_data["warn_count"] == 0


def test_ppt_zh_yaml_frontmatter_markdown_notes_and_h1_multislide(tmp_path: Path) -> None:
    # 1. Marp/Slidev YAML frontmatter must be skipped without inflating slide_no or auditing YAML `title:`
    marp_md = tmp_path / "marp_deck.md"
    marp_md.write_text(
        "---\n"
        "marp: true\n"
        "theme: default\n"
        "paginate: true\n"
        "size: 16:9\n"
        "title: 温跃层机制汇报 (p = 0.002)\n"
        "---\n\n"
        "# 一、真实第一页标题\n"
        "- 混合层加深机理分析\n",
        encoding="utf-8",
    )
    rep_marp = tmp_path / "rep_marp.json"
    rc_marp = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "ppt_zh",
        "--preset",
        "stem-research-and-thesis",
        "--target",
        str(marp_md),
        "--output",
        str(rep_marp),
        "--strict",
    )
    assert rc_marp.returncode == 1
    marp_data = json.loads(rep_marp.read_text(encoding="utf-8"))
    assert marp_data["metrics"][0]["slides_audited"] == 1
    assert len(marp_data["issues"]) == 1
    assert marp_data["issues"][0]["rule"] == "banned_domain_calque"
    assert marp_data["issues"][0]["line"] == 10
    assert "Slide 1" in marp_data["issues"][0]["message"]

    # 2. Bold/heading speaker notes (`**备注**：`, `## 演讲备注`), H1 multi-slide outlines without `---`,
    #    `3.2` hierarchical title ordinals, and URL `%20` percent-encodings must produce 0 false positives
    multi_h1_md = tmp_path / "multi_h1_notes.md"
    multi_h1_md.write_text(
        "# 3.2 第一页结论概览\n"
        "- 正片包含 1、2、3、4、5、6 六个数字（[文档](https://example.com/v1.25%20spec.pdf)）\n\n"
        "**备注**：补充详细占比 68.47%，含 7、8、9、10、11、12、13 七个备份参数及 p = 0.01, p = 0.02, p = 0.03。\n\n"
        "# 3.3 第二页独立结论（无横线分隔）\n"
        "- 正片包含 1、2、3、4、5 五个数字\n\n"
        "## 演讲备注\n"
        "此处详细记录 45.67% 与 1、2、3、4、5、6、7 七项备份数值。\n",
        encoding="utf-8",
    )
    rep_mh1 = tmp_path / "rep_mh1.json"
    rc_mh1 = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "ppt_zh",
        "--preset",
        "engineering-project-showcase",
        "--target",
        str(multi_h1_md),
        "--output",
        str(rep_mh1),
        "--strict",
    )
    assert rc_mh1.returncode == 0, rep_mh1.read_text(encoding="utf-8")
    mh1_data = json.loads(rep_mh1.read_text(encoding="utf-8"))
    assert mh1_data["metrics"][0]["slides_audited"] == 2
    assert mh1_data["fail_count"] == 0 and mh1_data["warn_count"] == 0


def test_nested_long_parenthetical_compound_backticks_symlink_subscope_and_preset_none(tmp_path: Path) -> None:
    # 1. Nested inner `(64 KiB)` must NOT blind outer `long_parenthetical`; compound units (`W m⁻²`, `m s⁻¹`),
    #    wave dash `〜`, stat pairs `` `r = 0.64, p = 0.0005` ``, `` `Bootstrap p = 0.0005` ``, `` `p = 5e-4` ``,
    #    and `` `下降 -74.6%` `` must all be unmasked, while hex git hashes `` `1de00c2` `` stay masked.
    doc = tmp_path / "compound_bt.md"
    doc.write_text(
        "请求网关在三档并发下保持稳定（此处括号塞入超过三十六个汉字的冗长背景配置描述，包含套接字缓冲区尺寸（例如 64 KiB 默认值）、网卡队列绑核映射、预热轮次丢弃规则与连接池空闲回收阈值等本应移入实验设置专节的细节）。\n"
        "通量距平 `-1.20 至 -2.40 W m⁻²`、风速 `-1.20 至 -2.40 m s⁻¹`、海温 `-0.80 〜 -1.90 K`。\n"
        "Bootstrap 重抽样显示 `r = 0.64, p = 0.0005`、`Bootstrap p = 0.0005` 及 `p = 5e-4`，延迟 `下降 -74.6%`。\n",
        encoding="utf-8",
    )
    rep_doc = tmp_path / "rep_compound_bt.json"
    rc_doc = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "showcase_zh",
        "--target",
        str(doc),
        "--output",
        str(rep_doc),
        "--strict",
    )
    assert rc_doc.returncode == 1
    rules = [i["rule"] for i in json.loads(rep_doc.read_text(encoding="utf-8"))["issues"]]
    assert rules.count("long_parenthetical") == 1
    assert rules.count("ascending_negative_interval") == 3
    assert rules.count("resampling_floor_pvalue") == 3
    assert rules.count("double_negative_direction") == 1

    # Hex commit hashes and config integers in backticks must NOT leak into numeric token counts or invariants
    hash_clean = tmp_path / "hash_clean.md"
    hash_clean.write_text(
        "提交 `1de00c2`、`32a8f1c`、`9f86d08`、`a1b2c3d` 在 `n = 16`、`p = 0` 下保持派发耗时 4.2–4.6 ms。\n",
        encoding="utf-8",
    )
    rep_hc = tmp_path / "rep_hc.json"
    rc_hc = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "showcase_zh",
        "--preset",
        "none",
        "--target",
        str(hash_clean),
        "--output",
        str(rep_hc),
        "--strict",
    )
    assert rc_hc.returncode == 0, rep_hc.read_text(encoding="utf-8")
    hc_data = json.loads(rep_hc.read_text(encoding="utf-8"))
    assert hc_data["preset"] == "none"
    assert hc_data["fail_count"] == 0 and hc_data["warn_count"] == 0

    # 2. Symlinked file inside a workspace subscope + subscope `subprofile: resume_brief` + parent-dir `--target`
    parent = tmp_path / "monorepo"
    ws = parent / "service_ws"
    ext_store = tmp_path / "external_shared"
    ext_store.mkdir(parents=True)
    (ws / ".research-collab").mkdir(parents=True)
    (ws / "services" / "gateway").mkdir(parents=True)
    (ws / "resume").mkdir(parents=True)

    ext_file = ext_store / "shared_gateway_review.md"
    ext_file.write_text("组提交赋能桥消除了旧版万能网关开销。\n", encoding="utf-8")
    (ws / "services" / "gateway" / "review.md").symlink_to(ext_file)
    (ws / "resume" / "bullets.md").write_text("- 负责 **网关** 与 **存储** 改造。\n", encoding="utf-8")

    (ws / ".research-collab" / "profile.yaml").write_text(
        json.dumps(
            {
                "preset": "engineering-project-showcase",
                "subscopes": {
                    "gateway": {
                        "path_prefix": "services/gateway",
                        "protected_terms": ["组提交赋能桥"],
                        "banned_calques_zh": {"万能网关": "隔离转发层"},
                    },
                    "resume_dir": {
                        "path_prefix": "resume",
                        "subprofile": "resume_brief",
                    },
                },
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    rep_parent = tmp_path / "rep_parent_dir.json"
    rc_parent = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "showcase_zh",
        "--scope",
        "auto",
        "--target",
        str(parent),
        "--output",
        str(rep_parent),
        "--strict",
    )
    assert rc_parent.returncode == 1
    p_data = json.loads(rep_parent.read_text(encoding="utf-8"))
    assert p_data["scope"] == "project"
    assert {m["file"]: m["scope"] for m in p_data["metrics"]} == {
        "service_ws/resume/bullets.md": "resume_dir",
        "service_ws/services/gateway/review.md": "gateway",
    }
    assert {(i["file"], i["rule"], i["snippet"]) for i in p_data["issues"]} == {
        ("service_ws/services/gateway/review.md", "banned_domain_calque", "万能网关"),
        ("service_ws/resume/bullets.md", "resume_scattered_bold", "- 负责 **网关** 与 **存储** 改造。"),
    }


def test_plot_py_single_axis_grid_objects_and_dual_axis_rejection(tmp_path: Path) -> None:
    clean_py = tmp_path / "single_axis_clean.py"
    clean_py.write_text(
        "class SectionPlotter:\n"
        "    def __init__(self, ax):\n"
        "        self.yax = ax.yaxis\n"
        "    def style(self, ax1, ax2, ax3d):\n"
        "        ax1.yaxis.grid(True, linestyle='--', alpha=0.3)\n"
        "        ax1.xaxis.grid(True, linewidth=0.4)\n"
        "        ax3d.zaxis.grid()\n"
        "        ax2.get_yaxis().grid(True)\n"
        "        y_alias = ax2.yaxis\n"
        "        y_alias.grid(True, alpha=0.25)\n"
        "        self.yax.grid(True)\n"
        "        for yax in (ax1.yaxis, ax2.yaxis):\n"
        "            yax.grid(True, lw=0.5)\n"
        "        ax1.grid(True, 'major', 'y')\n"
        "        ax2.grid(False)\n",
        encoding="utf-8",
    )
    rep_clean = tmp_path / "rep_grid_clean.json"
    rc_clean = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "plot_py",
        "--preset",
        "stem-research-and-thesis",
        "--target",
        str(clean_py),
        "--output",
        str(rep_clean),
        "--strict",
    )
    assert rc_clean.returncode == 0, rep_clean.read_text(encoding="utf-8")
    clean_data = json.loads(rep_clean.read_text(encoding="utf-8"))
    assert clean_data["fail_count"] == 0 and clean_data["warn_count"] == 0

    bad_py = tmp_path / "dual_axis_bad.py"
    bad_py.write_text(
        "def bad_grids(ax):\n"
        "    ax.grid(True)\n"
        "    ax.grid(True, axis='both')\n"
        "    for axis_obj in (ax.xaxis, ax.yaxis):\n"
        "        axis_obj.grid(True)\n"
        "    yax = ax.yaxis\n"
        "    yax = ax\n"
        "    yax.grid(True)\n",
        encoding="utf-8",
    )
    rep_bad = tmp_path / "rep_grid_bad.json"
    rc_bad = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "plot_py",
        "--preset",
        "stem-research-and-thesis",
        "--target",
        str(bad_py),
        "--output",
        str(rep_bad),
        "--strict",
    )
    assert rc_bad.returncode == 1
    bad_issues = json.loads(rep_bad.read_text(encoding="utf-8"))["issues"]
    assert {i["line"] for i in bad_issues if i["rule"] == "grid_missing_explicit_axis"} == {2, 3, 5, 8}


def test_citations_acronyms_unicode_diacritics_and_inline_math_parentheticals(tmp_path: Path) -> None:
    # Include NFD decomposed 'Volonte\u0301' in references vs NFC 'Volont\u00e9' in body,
    # curly apostrophe O’Gorman vs straight O'Gorman, inline formula `(|W_n(s)|^2/s; Liu et al., 2007)`,
    # >180-char multi-citation parenthetical, multi-year `Chen and Li, 2015, 2016`,
    # dataset acronyms `MNIST (1998)`, `ImageNet (2009)`, `MODIS (2000–2023)`, `（TRMM，1998–2015 年）`,
    # institutional author `IPCC (2021)`, attached `[7]` ref, and `1999–2049 (2020)` page-range disambiguation.
    clean_doc = tmp_path / "cite_unicode_clean.md"
    long_cite_paren = (
        "（Petterssen & Smebye, 1971; Müller & Schär, 2020; Peña et al., 2021; "
        "Volont\u00e9 et al., 2022; Ångström, 1929; O’Gorman, 2010; Chen & Li, 2015, 2016; "
        "Bäumer et al., 2023; Räisänen, 1995）"
    )
    assert 180 < len(long_cite_paren) <= 183
    clean_doc.write_text(
        "# 2 资料与方法\n\n"
        "基准校验涵盖公开数据集 MNIST (1998)、CIFAR-10 (2009)、ImageNet (2009) 与 PyTorch (2019) 实现，"
        "卫星辐射观测采用长序列（MODIS，2000–2023 年）与 NCEP-R2 (1979–2023)，评估规范遵循 IPCC (2021) 报告、"
        "全球再分析产品 DEMO[12] 及耦合模式基准$^{[13]}$。"
        "功率谱按尺度因子归一化（即 $|W_n(s)|^2/s$；Liu et al., 2007）。"
        f"参见{long_cite_paren}。\n\n"
        "## 参考文献\n\n"
        "1. Petterssen, S., and S. J. Smebye, 1971: Extratropical cyclone development. Quart. J. Roy. Meteor. Soc., 97, 457-482.\n"
        "2. Müller, P., and C. Schär, 2020: High-resolution convection diagnostics. J. Atmos. Sci., 77, 100-120.\n"
        "3. Peña, M., A. García, and L. Gómez, 2021: Ensemble predictability skill. Mon. Wea. Rev., 149, 501-518.\n"
        "4. Volonte\u0301, A., et al., 2022: Mesoscale slantwise instability. Quart. J. Roy. Meteor. Soc., 148, 800-822.\n"
        "5. Ångström, A., 1929: On the atmospheric transmission of sun radiation. Geogr. Ann., 11, 156-166.\n"
        "6. O'Gorman, P. A., 2010: Understanding the varied response of the extratropical storm tracks. J. Climate, 23, 515-528.\n"
        "7. Chen, Y., and H. Li, 2015: Precursor wave trains. J. Climate, 28, 110-125.\n"
        "8. Chen, Y., and H. Li, 2016: Concurrent moisture transport modes. J. Climate, 29, 410-428.\n"
        "9. Bäumer, D., et al., 2023: Midlatitude frontal energetics. Tellus, 75, 1-16.\n"
        "10. Räisänen, J., 1995: Factors affecting synoptic vertical motion. Tellus, 47, 321-338.\n"
        "11. Liu, Y., X. S. Liang, and R. H. Weisberg, 2007: Rectification of the bias in the wavelet power spectrum. J. Atmos. Oceanic Technol., 24, 2093-2102.\n"
        "12. Bell, B., et al. Global atmospheric reanalysis dataset. Quart. J. Roy. Meteor. Soc. 146, 1999–2049 (2020).\n"
        "13. Neale, R. B., et al. Atmospheric general circulation model formulation. Tech. Note (2013).\n"
        "14. IPCC, 2021: Climate Change 2021: The Physical Science Basis. Cambridge University Press.\n",
        encoding="utf-8",
    )
    rep_clean = tmp_path / "rep_cite_clean.json"
    rc_clean = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "manuscript_zh",
        "--preset",
        "stem-research-and-thesis",
        "--target",
        str(clean_doc),
        "--output",
        str(rep_clean),
        "--strict",
    )
    assert rc_clean.returncode == 0, rep_clean.read_text(encoding="utf-8")
    clean_payload = json.loads(rep_clean.read_text(encoding="utf-8"))
    assert clean_payload["fail_count"] == 0 and clean_payload["warn_count"] == 0, clean_payload["issues"]

    # Missing accented author must report full accented surname 'Volonté (2022)', never truncated 'Volont (2022)'
    miss_doc = tmp_path / "cite_unicode_miss.md"
    miss_doc.write_text(
        "# 结果\n\n中尺度倾斜对流诊断与 Volonté et al. (2022) 一致。\n\n"
        "## 参考文献\n\n- IPCC, 2021: Climate Change 2021.\n",
        encoding="utf-8",
    )
    rep_miss = tmp_path / "rep_cite_miss.json"
    rc_miss = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "manuscript_zh",
        "--preset",
        "stem-research-and-thesis",
        "--target",
        str(miss_doc),
        "--output",
        str(rep_miss),
        "--strict",
    )
    assert rc_miss.returncode == 1
    miss_snips = {(i["rule"], i["snippet"]) for i in json.loads(rep_miss.read_text(encoding="utf-8"))["issues"]}
    assert miss_snips == {
        ("citation_missing_in_references", "Volonté (2022)"),
        ("uncited_reference_entry", "IPCC (2021)"),
    }


def test_ppt_zh_per_sentence_number_density_and_internal_slide_navigation(tmp_path: Path) -> None:
    # 1. Realistic multi-bullet slide packing 20+ numbers across 5 bullets (each sentence <= 6 numbers)
    #    + internal roadmap `（P04–P08）` + speaker notes `P06 对比...；补充正文 P09–P10` -> 0 FAIL, 0 WARN
    deck_pptx = build_test_pptx(
        tmp_path / "realistic_deck.pptx",
        [
            {
                "title": "一、研究导览与多尺度观测设置",
                "body": [
                    "汇报主线：先评估四类负载区间（P04–P08），再拆解端到端尾延迟与吞吐边界（P09–P13）。",
                    "观测窗口覆盖 1979–2023 年（共 45 年），核心采样时段取 6/15–7/15（连续 31 天）。",
                    "垂直剖面包含 925 hPa、850 hPa、500 hPa 与 200 hPa 四层标准等压面。",
                    "高频分量（<10 d）单点方差占 62%–68%，低频分量（10–30 d）区域相关跨度约 1250 km × 190 km。",
                    "独立浮标子集（N = 32）事件发生率由 47% 升至 62%（增加 15 个百分点，p < 0.01）。",
                ],
                "notes": "P06“相对全季均值 1.9 倍”与 P08“红噪声包络检验”零假设不同；本附页补充正文 P09–P10 未展开的剖面。",
            }
        ],
    )
    rep_pptx = tmp_path / "rep_real_pptx.json"
    rc_pptx = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "ppt_zh",
        "--preset",
        "stem-research-and-thesis",
        "--target",
        str(deck_pptx),
        "--output",
        str(rep_pptx),
        "--strict",
    )
    assert rc_pptx.returncode == 0, rep_pptx.read_text(encoding="utf-8")
    pptx_data = json.loads(rep_pptx.read_text(encoding="utf-8"))
    assert pptx_data["fail_count"] == 0 and pptx_data["warn_count"] == 0

    # 2. Oral callout '请大家看 P09 幻灯片' in `ppt_zh` emits advisory WARN (exit 0 under --strict), not hard FAIL
    callout_md = tmp_path / "callout_slide.md"
    callout_md.write_text(
        "# 二、机制过渡页\n"
        "- 高层干动力触发相位与低层反馈分工明确\n"
        "备注：请大家看 P09 幻灯片对比两个子集的空间相关。\n",
        encoding="utf-8",
    )
    rep_co = tmp_path / "rep_co.json"
    rc_co = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "ppt_zh",
        "--preset",
        "stem-research-and-thesis",
        "--target",
        str(callout_md),
        "--output",
        str(rep_co),
        "--strict",
    )
    assert rc_co.returncode == 0
    co_data = json.loads(rep_co.read_text(encoding="utf-8"))
    assert co_data["fail_count"] == 0 and co_data["warn_count"] == 1
    assert co_data["issues"][0]["rule"] == "inline_slide_ref_leak"
    assert co_data["issues"][0]["severity"] == "WARN"


def test_spurious_subgrid_precision_two_digit_altitude_exemption_and_boundaries(tmp_path: Path) -> None:
    # 1. Two-digit altitudes/depths ('约 12 km', '85 km'), nominal grid resolutions ('0.5°（约 55 km）', '0.25°（~27.8 km）'),
    #    and temperature degrees ('1.5°C' alongside '125 km') must produce 0 WARN
    clean_geo = tmp_path / "geo_clean.md"
    clean_geo.write_text(
        "采用 0.5°（约 55 km）与 0.25°（~27.8 km）再分析网格；位于约 12 km 高空的 200 hPa 急流横跨陆架（水深 85 km 处除外），"
        "区域跨度约 1250 km × 190 km。\n"
        "当表层海温增暖 1.5°C 时，锋面核心带向东偏移约 125 km。\n",
        encoding="utf-8",
    )
    rep_gc = tmp_path / "rep_geo_clean.json"
    rc_gc = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "manuscript_zh",
        "--preset",
        "stem-research-and-thesis",
        "--target",
        str(clean_geo),
        "--output",
        str(rep_gc),
        "--strict",
    )
    assert rc_gc.returncode == 0, rep_gc.read_text(encoding="utf-8")
    gc_data = json.loads(rep_gc.read_text(encoding="utf-8"))
    assert gc_data["fail_count"] == 0 and gc_data["warn_count"] == 0

    # 2. >=100 km non-zero units digits ('487 km', '1250 km × 186 km', '128.4 km') and unapproximated '34.7 km' on 0.5° grid -> WARN
    bad_geo = tmp_path / "geo_bad.md"
    bad_geo.write_text(
        "基于 0.5° 再分析资料，高相关雨带东西延伸 487 km。\n"
        "基于 0.25° 再分析资料，低氧核覆盖 1250 km × 186 km 海域。\n"
        "基于 0.5° 再分析资料，锋区有效宽度为 34.7 km。\n",
        encoding="utf-8",
    )
    rep_gb = tmp_path / "rep_geo_bad.json"
    rc_gb = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "manuscript_zh",
        "--preset",
        "stem-research-and-thesis",
        "--target",
        str(bad_geo),
        "--output",
        str(rep_gb),
        "--strict",
    )
    assert rc_gb.returncode == 0
    gb_issues = json.loads(rep_gb.read_text(encoding="utf-8"))["issues"]
    assert [(i["line"], i["rule"], i["snippet"]) for i in gb_issues] == [
        (1, "spurious_subgrid_precision", "487 km"),
        (2, "spurious_subgrid_precision", "1250 km × 186 km"),
        (3, "spurious_subgrid_precision", "34.7 km"),
    ]


def test_bilingual_manuscript_zh_english_abstract_sentence_splitting_and_display_math(tmp_path: Path) -> None:
    bilingual_clean = tmp_path / "bilingual_clean.md"
    en_abstract = (
        "Greenhouse warming weakens summer synoptic eddies across midlatitude storm tracks, yet its net impact on "
        "10–30 d quasi-biweekly variability remains uncertain (Smith et al., 2020). Using 45-yr reanalysis fields "
        "(e.g., 0.5° horizontal grids, Fig. 1a) and 11 coupled models, we decompose moist baroclinic energetics across "
        "925–200 hPa. Upper-level dry eddy damping weakens by 14% per kelvin of warming, whereas slow condensational "
        "heating efficiency increases by 1.45× relative to historical baselines (i.e., p < 0.01). Surface temperature "
        "rises by 2.5 K. Consequently, upward isotherm shift buffers total quasi-biweekly energy against dry stabilization."
    )
    assert len(en_abstract) > 550
    bilingual_clean.write_text(
        "# 增暖背景下湿斜压能量维持机制\n\n"
        "## Abstract\n\n"
        f"{en_abstract}\n\n"
        "## 2 方法\n\n"
        "三维线性准地转反演方程写为：\n\n"
        "$$\n"
        r"\left[\frac{1}{f_0}\nabla_h^2 + f_0\frac{\partial}{\partial p}\left(\frac{1}{\sigma}\frac{\partial}{\partial p}\right)\right]\chi"
        r" = -\frac{R}{p}\nabla_h^2 Q_{\mathrm{diab}} + \mathcal{F}_{\mathrm{dry}}" + "\n"
        "$$\n\n"
        "## 3 结果\n\n"
        "随着等温面整体上移，中高层慢变潜热释放维持了准双周扰动总能量（Smith et al., 2020）。\n\n"
        "## 参考文献\n\n"
        "- Smith, J., A. Lee, and B. Chen, 2020: Midlatitude moist baroclinic energetics. J. Climate, 33, 100-118.\n",
        encoding="utf-8",
    )
    rep_bi = tmp_path / "rep_bi_clean.json"
    rc_bi = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "manuscript_zh",
        "--preset",
        "stem-research-and-thesis",
        "--target",
        str(bilingual_clean),
        "--output",
        str(rep_bi),
        "--strict",
    )
    assert rc_bi.returncode == 0, rep_bi.read_text(encoding="utf-8")
    bi_data = json.loads(rep_bi.read_text(encoding="utf-8"))
    assert bi_data["fail_count"] == 0 and bi_data["warn_count"] == 0, bi_data["issues"]
    # English sentences (0 Hanzi) must not dilute Chinese `sentence_count`
    assert bi_data["metrics"][0]["sentence_count"] == 2

    # Genuinely run-on single English sentence (>65 words) and math invariant inside `$$...$$` MUST still be caught
    runon_en = " ".join(["word"] * 72) + "."
    bilingual_bad = tmp_path / "bilingual_bad.md"
    bilingual_bad.write_text(
        f"## Abstract\n\n{runon_en}\n\n$$\n\\Delta T \\in [-1.20 \\text{{ to }} -2.40]\\ \\mathrm{{K}}\n$$\n",
        encoding="utf-8",
    )
    rep_bb = tmp_path / "rep_bi_bad.json"
    rc_bb = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "manuscript_zh",
        "--preset",
        "stem-research-and-thesis",
        "--target",
        str(bilingual_bad),
        "--output",
        str(rep_bb),
        "--strict",
    )
    assert rc_bb.returncode == 1
    bb_rules = {i["rule"] for i in json.loads(rep_bb.read_text(encoding="utf-8"))["issues"]}
    assert bb_rules == {"overlong_sentence", "ascending_negative_interval"}


def test_bilingual_readmes_showcase_parity_and_github_ci_workflow(tmp_path: Path) -> None:
    readme_en = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    readme_zh = (REPO_ROOT / "README_ZH.md").read_text(encoding="utf-8")
    ci_yml = (REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")

    assert "[简体中文](./README_ZH.md)" in readme_en
    assert "[English](./README.md)" in readme_zh
    assert "pytest" in ci_yml and "python tools/check_public_tree.py" in ci_yml

    # Extract and deterministically verify the `Before` and `After` showcase blocks embedded in README_ZH.md
    import re as _re

    md_blocks = _re.findall(r"```markdown\n(.*?)\n```", readme_zh, flags=_re.DOTALL)
    en_md_blocks = _re.findall(r"```markdown\n(.*?)\n```", readme_en, flags=_re.DOTALL)
    assert len(md_blocks) == 2
    assert en_md_blocks == md_blocks
    before_block, after_block = md_blocks

    before_md = tmp_path / "readme_before.md"
    after_md = tmp_path / "readme_after.md"
    before_md.write_text(before_block + "\n", encoding="utf-8")
    after_md.write_text(after_block + "\n", encoding="utf-8")

    rep_b = tmp_path / "rep_readme_b.json"
    rc_b = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "showcase_zh",
        "--scope",
        "pack",
        "--target",
        str(before_md),
        "--output",
        str(rep_b),
        "--strict",
    )
    assert rc_b.returncode == 1
    b_rules = {i["rule"] for i in json.loads(rep_b.read_text(encoding="utf-8"))["issues"]}
    assert b_rules == {
        "workshop_jargon_leak",
        "carrier_or_script_as_subject",
        "pseudo_certainty_overclaim",
        "banned_domain_calque",
        "double_negative_direction",
        "spurious_subgrid_precision",
        "negative_zero",
        "chinese_prose_unary_nx",
        "percent_vs_percentage_point_confusion",
        "post_hoc_gate_rounding",
    }

    rep_a = tmp_path / "rep_readme_a.json"
    rc_a = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "showcase_zh",
        "--scope",
        "pack",
        "--target",
        str(after_md),
        "--output",
        str(rep_a),
        "--strict",
    )
    assert rc_a.returncode == 0, rep_a.read_text(encoding="utf-8")
    a_data = json.loads(rep_a.read_text(encoding="utf-8"))
    assert a_data["fail_count"] == 0 and a_data["warn_count"] == 0


def test_hierarchical_sections_noble_citations_math_rhythm_and_star_legends(tmp_path: Path) -> None:
    many_cites = (
        "（Hoskins 1975; Petterssen and Smebye 1971; von Storch and Zwiers, 1999; "
        "de Boyer Montégut et al., 2004; van Oldenborgh et al., 2021; Le Quéré et al., 2018; "
        "Smith, & Lee, 2020; VandenBerg, 2017; d'Alembert, 1950; 张三、李四和王五，2021）"
    )
    doc = tmp_path / "hier_noble_clean.md"
    doc.write_text(
        "# 海洋—大气耦合能量收支与多尺度响应\n\n"
        "## Abstract\n\n"
        "We evaluate Scenario A. Across all 18 coupled simulations, warming weakens midlatitude eddy damping "
        "over the U.S. However, moisture transport buffers subseasonal energy. `1pctCO2` experiments isolate "
        "radiative forcing from sea-surface warming.\n\n"
        "## 1. 引言\n\n"
        f"中纬度海气相互作用与斜压能量转换决定了次季节环流持续性{many_cites}。"
        "Liu, Liang, and Weisberg (2007) 与张三、李四和王五 (2021) 改进了谱能量偏差订正，"
        "在强 La Niña (2020) 事件（June 2020）期间依然稳健。"
        "地面激光雷达位于 32.5°N、118.5°E 站点，锋面倾角约 7.5°，探测到冷舌水平延伸 145 km。\n\n"
        "## 2. 结果\n\n"
        "自由对流层水平干能量转换（$C_{\\mathrm{dry,horiz}} = -2.21\\ \\mathrm{m}^2\\ \\mathrm{s}^{-2}\\ \\mathrm{d}^{-1}$）"
        "与高空谱比值 $\\Delta\\mathrm{KE}_{\\mathrm{rat}}$ 协同演变（显著性星号定义：$^{*}P<0.05$，$^{**}P<0.01$，$^{***}P\\le 0.001$）。\n\n"
        "## 3. 在线方法\n\n"
        "### 数值离散、区域定义与岩石圈下边界\n\n"
        "采用 0.5° 再分析网格，下边界参考岩石圈底界深度 115 km。\n\n"
        "| 诊断分区名称 | 空间范围与物理边界定义说明 |\n"
        "|---|---|\n"
        "| 副热带急流核心区 | 北纬三十四度至四十一度之间高空西风最大轴线带，剔除高原地形以下无效格点。 |\n\n"
        "## 图注（Figure Legends）\n\n"
        "- **图 1 | 区域能量收支分解。** 实线示集合中位数。\n\n"
        "## 参考文献（References）\n\n"
        "### 正文参考文献（Main Text References, 1–7）\n\n"
        "1. Hoskins, B. J. The geostrophic momentum approximation. *J. Atmos. Sci.* **32**, 233–242 (1975).\n"
        "2. Petterssen, S. & Smebye, S. J. On the development of extratropical cyclones. *Q. J. R. Meteorol. Soc.* **97**, 457–482 (1971).\n"
        "3. von Storch, H. & Zwiers, F. W. *Statistical Analysis in Climate Research* **1**, 1–484 (1999).\n"
        "4. de Boyer Montégut, C., Madec, G., Fischer, A. S., Lazar, A. & Iudicone, D. Mixed layer depth over the global ocean. *J. Geophys. Res.* **109**, C12003 (2004).\n"
        "5. van Oldenborgh, G. J. et al. Pathways and pitfalls in extreme event attribution. *Clim. Change* **166**, 13 (2021).\n"
        "6. Le Quéré, C. et al. Global Carbon Budget 2018. *Earth Syst. Sci. Data* **10**, 2141–2194 (2018).\n"
        "7. Smith, J. & Lee, A. Coupled boundary-layer response. *J. Clim.* **33**, 100–118 (2020).\n\n"
        "### 在线方法补充参考文献（Online Methods References, 8–11）\n\n"
        "8. VandenBerg, M. Spectral filtering benchmarks. *Tellus* **69**, 1–14 (2017).\n"
        "9. d'Alembert, J. Hydrodynamic equilibrium notes. *Ann. Phys.* **12**, 10–28 (1950).\n"
        "10. Liu, Y., Liang, X. S. & Weisberg, R. H. Rectification of the bias in the wavelet power spectrum. *J. Atmos. Ocean. Technol.* **24**, 2093–2102 (2007).\n"
        "11. 张三, 李四, 王五, 2021: 多尺度海气能量收支诊断方法. 大气科学, **45**, 100–115.\n",
        encoding="utf-8",
    )
    rep = tmp_path / "rep_hier_noble.json"
    rc = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "manuscript_zh",
        "--preset",
        "stem-research-and-thesis",
        "--target",
        str(doc),
        "--output",
        str(rep),
        "--strict",
    )
    assert rc.returncode == 0, rep.read_text(encoding="utf-8")
    data = json.loads(rep.read_text(encoding="utf-8"))
    assert data["fail_count"] == 0 and data["warn_count"] == 0, data["issues"]

    # Verify missing noble-particle or 3-author citation still fails accurately on the FIRST author's full surname
    miss_noble = tmp_path / "miss_noble.md"
    miss_noble.write_text(
        "## 结果\n\n归因框架遵循 van Oldenborgh et al. (2021) 与 Liu, Liang, and Weisberg (2007)。\n\n"
        "## 参考文献\n\n### 正文参考文献\n\n1. Hoskins, B. J. Geostrophic momentum. *J. Atmos. Sci.* **32**, 233–242 (1975).\n",
        encoding="utf-8",
    )
    rep_mn = tmp_path / "rep_miss_noble.json"
    rc_mn = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "manuscript_zh",
        "--preset",
        "stem-research-and-thesis",
        "--target",
        str(miss_noble),
        "--output",
        str(rep_mn),
        "--strict",
    )
    assert rc_mn.returncode == 1
    mn_snips = {(i["rule"], i["snippet"]) for i in json.loads(rep_mn.read_text(encoding="utf-8"))["issues"]}
    assert mn_snips == {
        ("citation_missing_in_references", "Liu (2007)"),
        ("citation_missing_in_references", "van Oldenborgh (2021)"),
        ("uncited_reference_entry", "Hoskins (1975)"),
    }


def test_plot_py_unbound_minus_fstring_no_false_negative_zero_and_axis_seq_vars(tmp_path: Path) -> None:
    clean_plot = tmp_path / "unbound_minus_clean.py"
    clean_plot.write_text(
        "def annotate_deltas(ax1, ax2, ax3d, qbw_a, qbw_g, b, cut_med):\n"
        "    ax1.text(0.5, 0.2, f'−{qbw_a - qbw_g:.0f} pp')\n"
        "    bs = f'−{abs(b):.2f}' if b < 0 else f'+{b:.2f}'\n"
        "    ax1.text(0.1, 0.3, f'{bs} (p < 0.01)')\n"
        "    ax2.text(0.4, 0.5, f'-{cut_med}%')\n"
        "    yaxes = (ax1.yaxis, ax2.yaxis)\n"
        "    for yax in yaxes:\n"
        "        yax.grid(True, alpha=0.3)\n"
        "    for xax in [ax.xaxis for ax in (ax1, ax2)]:\n"
        "        xax.grid(True, lw=0.4)\n"
        "    ax3d.w_zaxis.grid(True)\n"
        "    show_g = False\n"
        "    ax1.grid(show_g)\n"
        "    axis_choice = 'y'\n"
        "    ax2.grid(True, axis=axis_choice)\n",
        encoding="utf-8",
    )
    rep_clean = tmp_path / "rep_unbound_clean.json"
    rc_clean = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "plot_py",
        "--preset",
        "stem-research-and-thesis",
        "--target",
        str(clean_plot),
        "--output",
        str(rep_clean),
        "--strict",
    )
    assert rc_clean.returncode == 0, rep_clean.read_text(encoding="utf-8")
    c_payload = json.loads(rep_clean.read_text(encoding="utf-8"))
    assert c_payload["fail_count"] == 0 and c_payload["warn_count"] == 0

    bad_plot = tmp_path / "bound_zero_and_both_bad.py"
    bad_plot.write_text(
        "def bad_annotations(ax, drop_pct, w, h):\n"
        "    z = 0.0\n"
        "    ax.text(0, 0, f'-{z:.2f}%')\n"
        "    ax.text(0, 1, f'延迟下降 -{drop_pct:.1f}%')\n"
        "    ax.text(0, 2, f'覆盖 {w} × {h} km')\n"
        "    mode = 'both'\n"
        "    ax.grid(True, axis=mode)\n",
        encoding="utf-8",
    )
    rep_bad = tmp_path / "rep_bound_bad.json"
    rc_bad = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "plot_py",
        "--preset",
        "stem-research-and-thesis",
        "--target",
        str(bad_plot),
        "--output",
        str(rep_bad),
        "--strict",
    )
    assert rc_bad.returncode == 1
    b_rules = {(i["line"], i["rule"]) for i in json.loads(rep_bad.read_text(encoding="utf-8"))["issues"]}
    assert b_rules == {
        (3, "negative_zero"),
        (4, "double_negative_direction"),
        (5, "incomplete_2d_unit"),
        (7, "grid_missing_explicit_axis"),
    }


