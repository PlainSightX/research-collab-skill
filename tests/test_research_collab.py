from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = REPO_ROOT / "skills" / "research-collab"
EXEMPLAR_SCRIPT = SKILL_DIR / "scripts" / "exemplar_rag.py"
AUDIT_SCRIPT = SKILL_DIR / "scripts" / "manuscript_audit.py"
PUBLIC_CHECK_SCRIPT = REPO_ROOT / "tools" / "check_public_tree.py"


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, *args],
        capture_output=True,
        text=True,
        check=False,
    )


def test_exemplar_ingest_and_rhetorical_query(tmp_path: Path) -> None:
    ex_dir = tmp_path / "exemplars"
    out_dir = tmp_path / "rc_state"
    ex_dir.mkdir()

    (ex_dir / "paper_en.md").write_text(
        "# Introduction\n\n"
        "However, it remains unclear how upper-level waveguide anomalies interact with boundary-layer moisture convergence across synoptic scales.\n\n"
        "# Data and Methods\n\n"
        "We apply a 61-point zero-phase Lanczos filter without endpoint zero-padding and mask all below-terrain pressure levels prior to regression.\n\n"
        "# Results\n\n"
        "As shown in Fig. 2, regional precipitation variance increases by 42% (p < 0.01) while single-run latency drops from 420 ms to 180 ms.\n\n"
        "Fig. 2 (a) Spatial anomaly field across the target corridor; (b) vertical cross-section of vertical velocity and temperature anomalies.\n",
        encoding="utf-8",
    )
    (ex_dir / "thesis_zh.md").write_text(
        "# 引言\n\n"
        "然而，目前尚不清楚中纬度准双周振荡与局地天气尺度扰动在同一雨季并存时的三维环流配置差异，本章围绕这一核心问题展开定量对比。\n\n"
        "# 资料与方法\n\n"
        "采用水汽通道与准双周振荡分量统一提取方案，在计算前逐日剔除地形以下无效格点，不作缺测插补。\n\n"
        "# 讨论\n\n"
        "需指出的是，窄扇区短样本子集未达显著水平，这一局限反映了样本功效不足而非主导物理机制改变。\n",
        encoding="utf-8",
    )

    res_ing = run_cli(str(EXEMPLAR_SCRIPT), "ingest", "--input-dir", str(ex_dir), "--output-dir", str(out_dir))
    assert res_ing.returncode == 0, res_ing.stderr
    assert (out_dir / "style_dna.md").is_file()
    assert (out_dir / "terminology_ledger.json").is_file()
    slices_file = out_dir / "exemplar_slices.jsonl"
    assert slices_file.is_file()

    q_out = out_dir / "query_method.json"
    res_qry = run_cli(
        str(EXEMPLAR_SCRIPT),
        "query",
        "--store",
        str(slices_file),
        "--move",
        "method_boundary",
        "--limit",
        "3",
        "--output",
        str(q_out),
    )
    assert res_qry.returncode == 0, res_qry.stderr
    payload = json.loads(q_out.read_text(encoding="utf-8"))
    assert "STRICT STYLE-ONLY EXEMPLARS" in payload["fact_isolation_notice"]
    assert payload["returned_count"] == 2
    assert all(s["move"] == "method_boundary" for s in payload["slices"])


def test_metabolic_lessons_sha256_and_retirement(tmp_path: Path) -> None:
    anchor = tmp_path / "draft.md"
    anchor.write_text("Initial verified draft paragraph.\n", encoding="utf-8")
    lessons = tmp_path / "lessons.jsonl"

    r1 = run_cli(
        str(EXEMPLAR_SCRIPT),
        "lesson-add",
        "--lessons",
        str(lessons),
        "--rule",
        "Use direct inline labels on wide 1D dumbbell plots",
        "--escape-hatch",
        "Yield when subplot width < 80 mm",
        "--anchor-file",
        str(anchor),
    )
    assert r1.returncode == 0, r1.stderr

    # Modify anchor file -> lesson-audit must mark needs_review
    anchor.write_text("Substantially rewritten draft paragraph.\n", encoding="utf-8")
    audit_out = tmp_path / "lesson_status.json"
    r2 = run_cli(
        str(EXEMPLAR_SCRIPT),
        "lesson-audit",
        "--lessons",
        str(lessons),
        "--workspace",
        str(tmp_path),
        "--output",
        str(audit_out),
    )
    assert r2.returncode == 0, r2.stderr
    status = json.loads(audit_out.read_text(encoding="utf-8"))
    assert "L-001" in status["needs_review_ids"]

    # Two author overrides -> automatic retirement
    run_cli(str(EXEMPLAR_SCRIPT), "lesson-retire", "--lessons", str(lessons), "--id", "L-001")
    run_cli(str(EXEMPLAR_SCRIPT), "lesson-retire", "--lessons", str(lessons), "--id", "L-001")
    rows = [json.loads(l) for l in lessons.read_text(encoding="utf-8").splitlines() if l.strip()]
    assert rows[0]["status"] == "retired"


def test_manuscript_audit_whitelist_invariants_and_citations(tmp_path: Path) -> None:
    preset = SKILL_DIR / "presets" / "earth-physical-fields.yaml"

    # 1. Clean manuscript protecting legitimate domain compounds (`水汽通道`, `锁相`, `客观分析`)
    clean_md = tmp_path / "paper_clean.md"
    clean_md.write_text(
        "# 区域降水多尺度环流机制\n\n"
        "基于客观分析资料（Smith et al., 2020），水汽通道与高空波列完成空间锁相，区域平均差值介于 −20 至 −15 pp（p < 0.001），研究域跨度为 480 km × 180 km。\n\n"
        "## 参考文献\n\n"
        "- Smith, J., A. Lee, and B. Chen, 2020: Waveguide phase locking. J. Atmos. Sci., 77, 100-118.\n",
        encoding="utf-8",
    )
    rep_clean = tmp_path / "rep_clean.json"
    rc_clean = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "manuscript_zh",
        "--preset",
        str(preset),
        "--target",
        str(clean_md),
        "--output",
        str(rep_clean),
        "--strict",
    )
    assert rc_clean.returncode == 0, rep_clean.read_text(encoding="utf-8")

    # 2. Faulty manuscript triggering descending negative range, -0.00, floor p, banned calque, 2D unit, and missing ref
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
        str(preset),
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


def test_plot_py_ast_audit(tmp_path: Path) -> None:
    preset = SKILL_DIR / "presets" / "earth-physical-fields.yaml"
    bad_plot = tmp_path / "plot_fig1.py"
    bad_plot.write_text(
        "def draw(ax):\n"
        "    ax.set_title('Box-mean anomaly (-10 to -15%)')\n"
        "    ax.bar([1, 2], [3, 4], hatch='//')\n",
        encoding="utf-8",
    )
    out = tmp_path / "plot_audit.json"
    rc = run_cli(
        str(AUDIT_SCRIPT),
        "--profile",
        "plot_py",
        "--preset",
        str(preset),
        "--target",
        str(bad_plot),
        "--output",
        str(out),
        "--strict",
    )
    assert rc.returncode == 1
    rules = {i["rule"] for i in json.loads(out.read_text(encoding="utf-8"))["issues"]}
    assert "banned_plot_workshop_label" in rules
    assert "ascending_negative_interval" in rules
    assert "discouraged_bar_hatch" in rules


def test_public_tree_hygiene() -> None:
    rc = run_cli(str(PUBLIC_CHECK_SCRIPT))
    assert rc.returncode == 0, rc.stderr
