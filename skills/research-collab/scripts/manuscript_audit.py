#!/usr/bin/env python3
"""Cross-disciplinary mathematical, typographical, citation 1:1, plot-AST, and OOXML PPTX audit engine.

Zero-dependency universal hygiene gate for `research-collab` v0.2:
  - 4-level `--scope` (`auto`, `global`, `pack`, `project`, or workspace `<subscope>`):
      * `global` : 100% universal mathematical, typographical, and carrier physical invariants (`FAIL`).
      * `pack`   : Adds domain pack (`stem-research-and-thesis` / `engineering-project-showcase`)
                   unified longest-first `protected ∪ banned` automaton, carrier structural contracts,
                   and prose rhythm / number-density / subject diagnostics.
      * `project`: Merges workspace `.research-collab/profile.yaml` and path-matched `subscopes`.
  - 6+1 carrier `--profile` modes (`manuscript_zh`, `si_zh`, `manuscript_en_tex`,
    `showcase_zh`, `resume_brief`, `plot_py`, `ppt_zh`):
      * Line-preserving Markdown/LaTeX pre-filtering
      * Bidirectional `1:1` citation closure (`&` dual-author, Chinese author-year, `[1]` numbered,
        and LaTeX `\\cite*` vs `.bib`/`\\bibitem`)
      * Two-pass pure-AST static symbol & dynamic `f-string` inspection (`plot_py`)
      * Pure-stdlib OOXML `.pptx` inspection (`zipfile` + `xml.etree.ElementTree` + `struct` bitmap
        dimensions with `<a:srcRect>` crop calibration) (`ppt_zh`)
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import posixpath
import re
import struct
import sys
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
PRESETS_DIR = SKILL_ROOT / "presets"

VALID_PROFILES = (
    "manuscript_zh",
    "si_zh",
    "manuscript_en_tex",
    "showcase_zh",
    "resume_brief",
    "plot_py",
    "ppt_zh",
)

CANONICAL_PRESETS: dict[str, Path] = {
    "stem-research-and-thesis": PRESETS_DIR / "stem-research-and-thesis.yaml",
    "engineering-project-showcase": PRESETS_DIR / "engineering-project-showcase.yaml",
}

PRESET_ALIASES: dict[str, str] = {
    "earth-physical-fields": "stem-research-and-thesis",
    "general-stem": "stem-research-and-thesis",
    "cs-ai-systems": "engineering-project-showcase",
}

DEFAULT_PRESET_BY_PROFILE: dict[str, str] = {
    "manuscript_zh": "stem-research-and-thesis",
    "si_zh": "stem-research-and-thesis",
    "manuscript_en_tex": "stem-research-and-thesis",
    "showcase_zh": "engineering-project-showcase",
    "resume_brief": "engineering-project-showcase",
}

SKIP_LEDGER_NAMES = frozenset(
    {
        "STATE.md",
        "LOG.md",
        "NOTE.md",
        "RULES.md",
        "TOOLS.md",
        "AGENTS.md",
        "GEMINI.md",
        "README.md",
        "README_ZH.md",
        "SKILL.md",
    }
)
SKIP_DIRS = frozenset({".git", ".venv", "__pycache__", ".pytest_cache", "archive", "tests", "evals", ".research-collab"})
PROT_TOKEN = "〖PROT〗"
CODE_TOKEN = "〖CODE〗"
BOOK_TOKEN = "〖BOOK〗"

_CJK_RE = re.compile(r"[\u4e00-\u9fff]")

# [INVARIANT] Negative interval: e.g. `-15 to -20`, `−1.20 至 −2.40`, `-10 ~ -18`
_NEG_RANGE_RE = re.compile(
    r"(?<![\dA-Za-z])([−-]\d+(?:\.\d+)?)\s*(?:to|至|到|~|～|〜|–|—)\s*([−-]\d+(?:\.\d+)?)(?![\d])",
    flags=re.IGNORECASE,
)

# [BUG-1 FIX] Exact negative-zero boundary regex: never backtracks onto negative decimals in (-1, 0) like -0.64 or -0.05,
# and never misfires on Markdown list bullets (`- 0.0 s`) or binary subtraction (`10 - 0.0`).
_NEG_ZERO_RE = re.compile(
    r"(?<![A-Za-z0-9._−-])[−-]0\.0+(?![\d.])|(?<![A-Za-z0-9._−-])[−-]0(?=%|\\%|°|℃|(?:[,\s;；。！？!）)\]]|$))"
)

# [BUG-4 FIX] Case-aware resampling discrete floor p-value regex paired with analytic-test context check
_FLOOR_P_RE = re.compile(
    r"(?<![A-Za-z0-9_])([pP])\$?\s*[=≤]\s*(?:0\.00(?:0[1-9]|[12]5)|[1-9](?:\.0+)?[eE][−-]0?4)\b"
)
_ANALYTIC_EXACT_CONTEXT_RE = re.compile(
    r"(?:Fisher|binomial|hypergeometric|chi-square|exact\s+test|analytic|精确检验|精确二项|二项检验|超几何|解析精确|解析检验)",
    flags=re.IGNORECASE,
)
_RESAMPLING_CONTEXT_RE = re.compile(
    r"(?:Bootstrap|Monte\s+Carlo|permutation|Jackknife|IAAFT|重抽样|置换检验|自助法|随机模拟)",
    flags=re.IGNORECASE,
)

# Stacked defensive dual p-values inside a single parenthetical (exempting `*p < 0.05, **p < 0.01` legend keys)
_DOUBLE_P_PAREN_RE = re.compile(
    r"[（(][^（）()\n]{0,160}(?<![A-Za-z0-9_])[pP]\$?\s*[=<≤][^（）()\n]{1,80}(?<![A-Za-z0-9_])[pP]\$?\s*[=<≤][^（）()\n]*[）)]"
)
_ANY_P_EQ_RE = re.compile(r"(?<![A-Za-z0-9_])[pP]\$?\s*[=<≤]")
_STAR_PVAL_TIER_RE = re.compile(
    r"(?:\^\{\s*(?:\*+|\\ast)\s*\}|\^\*+|\*+|\\ast|[†‡])\s*\$?\s*[pP]\$?\s*[=<≤]"
)

# Universal Chinese synonymous modifier reduplications (domain-specific meteorology phrases removed in v0.2)
_REDUP_ZH_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"约\s*\d+(?:\.\d+)?[^，。；,\n]{0,8}左右"), "Redundant approximation ('约...左右'); keep one."),
    (re.compile(r"逾\s*\d+(?:\.\d+)?[^，。；,\n]{0,8}以上"), "Redundant bound ('逾...以上'); keep one."),
    (re.compile(r"不足\s*\d+(?:\.\d+)?[^，。；,\n]{0,8}以下"), "Redundant bound ('不足...以下'); keep one."),
)

# [BUG-3 FIX] Pure linear spatial length units only (`km|mm|cm|m`) with derived-unit/exponent negative lookahead
_INCOMPLETE_2D_UNIT_RE = re.compile(
    r"(?<![A-Za-z0-9_])(\d[\d,]*(?:\.\d+)?)\s*[×x]\s*(\d[\d,]*(?:\.\d+)?)\s*(km|mm|cm|m)"
    r"(?![A-Za-z0-9_⁻⁺¹²³⁴⁵⁶⁷⁸⁹⁰^/·⋅]|\$\^|\s+[A-Za-zµμ]+\s*(?:[⁻⁺¹²³⁴⁵⁶⁷⁸⁹⁰^−+-]\d*|\$\^))"
)

# Directional double negation (`下降 -74%`) and redundant plus after upward verb (`上升 +15%`)
_DOUBLE_NEG_DIR_RE = re.compile(
    r"(?:(?:下降|降低|减少|缩减|缩短|回落|衰减|下滑)(?:了|约|近|逾)?\s*[−-]\s*\d+(?:\.\d+)?%?)"
    r"|(?:\b(?:decreas(?:e|ed|es|ing)|drop(?:ped|s|ping)?|reduc(?:e|ed|es|ing)|fell|fall(?:s|ing)?)\s+(?:by\s+)?[−-]\s*\d+(?:\.\d+)?%?)",
    flags=re.IGNORECASE,
)
_REDUNDANT_PLUS_DIR_RE = re.compile(r"(?:上升|升高|增加|增长|提高|提升|扩大)(?:了|约)?\s*\+\s*\d+(?:\.\d+)?%?")

# Chinese 4-digit quantity with English thousands comma (`1,350 km`, `1,347 × 268 km`)
_ZH_FOUR_DIGIT_COMMA_RE = re.compile(
    r"(?<!\d)[1-9],\d{3}(?!\d)(?:\s*[×x]\s*\d[\d,]*(?:\.\d+)?)?\s*(?:km|m|cm|mm|hPa|K|℃|°C|W|J|Pa|s|ms|Hz|GHz|GB|GiB|MB|MiB|TB)\b"
)

# `%` vs `pp` confusion patterns
_PROP_DIFF_PCT_RE = re.compile(
    r"(?:占比|份额|比例|准确率|命中率|召回率|通过率|覆盖率|错误率)(?:相差|差值(?:为|达)?|之差(?:为|达)?)\s*(\d+(?:\.\d+)?)\s*%"
)
_OPT_INLINE_PAREN_PAT = r"(?:\s*[（(][^（）()\n]{1,40}[）)])?"
_PCT_TRANSITION_TO_PAT = (
    r"(?:→|->|(?:下降|降低|减少|缩减|回落|下滑|提升|提高|上升|增加|增长)?(?:至|到)|降至|升至|变为)"
)
_PAIR_PCT_ARROW_RE = re.compile(
    rf"(\d+(?:\.\d+)?)\s*%{_OPT_INLINE_PAREN_PAT}\s*{_PCT_TRANSITION_TO_PAT}\s*(?:约|近)?\s*(\d+(?:\.\d+)?)\s*%"
)
_PAIR_PCT_FROM_TO_RE = re.compile(
    rf"(?:由|从|自)\s*(?:约|近)?\s*(\d+(?:\.\d+)?)\s*%{_OPT_INLINE_PAREN_PAT}\s*{_PCT_TRANSITION_TO_PAT}\s*(?:约|近)?\s*(\d+(?:\.\d+)?)\s*%"
)
_CHANGE_PCT_RE = re.compile(
    r"(下降|降低|减少|缩减|下跌|回落|下滑|提升|提高|增加|增长|上升|相差|高出|低出|改善)(?:了)?(?:仅)?(?:约|达|近|逾)?\s*(\d+(?:\.\d+)?)\s*%"
)
_DOWNWARD_CHANGE_VERBS = frozenset({"下降", "降低", "减少", "缩减", "下跌", "回落", "下滑", "低出"})
_UPWARD_CHANGE_VERBS = frozenset({"提升", "提高", "增加", "增长", "上升", "高出"})
_EXPLICIT_PP_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:个百分点|pp\b)", flags=re.IGNORECASE)
_TRAILING_PP_UNIT_RE = re.compile(r"^\s*(?:[（(]?\s*(?:个百分点|pp\b))", flags=re.IGNORECASE)
_INNER_METRIC_TRANSITION_RE = re.compile(
    r"(?:由|从|自)\s*(?:约|近)?\s*\d|\d\s*(?:→|->)|\d[^，,；;（）()\n]{0,16}(?:降至|升至|变为|(?:下降|降低|减少|提升|提高|上升|增加|增长)(?:至|到))"
)
_SAME_SUBJECT_AFTER_COMMA_RE = re.compile(
    r"^(?:(?:即|仅|约|共|且|并|进而|从而|相当于|意味着|对应|累计|平均|总体|整体|合计|该指标|其|"
    r"显著|大幅|小幅|微幅|略微|略|进一步|明显|实际|净|直接)\s*)*"
    r"(?:(?:较|比|相对(?:于)?|相比)\s*[^，,（()）]{1,16}?\s*)?"
    r"(?:仅|约|共|累计|平均|显著|大幅|小幅|微幅|略微|略|进一步|明显|实际|净|直接)?$"
)
_IMMEDIATE_PRE_PAIR_GAP_RE = re.compile(
    r"^\s*(?:[（(]\s*(?:即|其中|原为?|具体为?)?|(?:——|—|:|：|[,，]\s*即))\s*$"
)
_IMMEDIATE_POST_PAIR_MOD_RE = re.compile(
    r"^\s*(?:仅|约|共|即|累计|平均|总体|整体|合计|显著|大幅|小幅|微幅|略微|略|进一步|明显|实际|净|直接)?\s*$"
)

# Small-sample decimal percentage (SAMPL: N < 100 with decimal %), guarding against scientific notation / commas / non-sample indices
_SMALL_N_RE = re.compile(
    r"(?<![A-Za-z0-9_.])([nN])\$?\s*=\s*(\d{1,2})(?![\d.,^]|(?:\s*\$?\s*[×x*·]\s*10\b)|[eE][+-−]?\d)"
)
_NON_SAMPLE_N_PREFIX_RE = re.compile(
    r"(?:模态|阶数|波数|谐波|维数|自由度|滞后|步长|层数|线程|节点|副本|重试|队列|并发|"
    r"degree|order|mode|harmonic|lag|step|layer|thread|node|replica|retry)\s*\$?\s*$",
    flags=re.IGNORECASE,
)
_DECIMAL_PCT_RE = re.compile(r"\b\d+\.\d+\s*%")

# Placeholders
_PLACEHOLDER_RE = re.compile(r"\b(?:TODO|TBD|FIXME|XXX)\b")

# Workshop jargon leaks in prose
_WORKSHOP_TAG_RE = re.compile(
    r"(?:\bStage\s*\d+(?:_[A-Za-z0-9_]+)?\b|\bcanary_v\d+\b|\bSub-box\b|\bBox-mean\b|\bzero-imput\.)",
    flags=re.IGNORECASE,
)
_BACKTICK_SNAKE_VAR_RE = re.compile(r"`([a-z][a-z0-9]*(?:_[a-z0-9]+)+)`")

# Epistemic / exclusivity overclaims (`pseudo_certainty_overclaim`)
_OVERCLAIM_RE = re.compile(
    r"(?:彻底确证|确证了|唯一根源|无懈可击|全球首创|填补(?:了)?(?:领域|行业|国内|国际)?空白|"
    r"史无前例|完美解决|100%\s*泛化|颠覆性|完全由[^，。；;\n]{1,18}直接支配)"
)

# Post-hoc rounding to pass a frozen quality gate
_POST_HOC_ROUNDING_RE = re.compile(r"四舍五入(?:后)?(?:达|达到|满足|通过|过线|达标)")

# Cross-chapter unpublished conclusion spoiler
_CROSS_CHAPTER_SPOILER_RE = re.compile(
    r"(?:(?:直接)?(?:证明|表明|证实|揭示|发现|得出)(?:了)?第[二三四五六七八九十\d]+章[^。！？!\n]{2,40}\d)"
    r"|(?:第[二三四五六七八九十\d]+章(?:进一步)?(?:证明|证实|表明|得出)[^。！？!\n]{2,40}\d)"
)

# Formal Chinese manuscript structural violations
_BRACKET_BANNER_RE = re.compile(r"【[^】\n]{2,32}】")
_STAGE_COLON_LABEL_RE = re.compile(
    r"(?:^|(?<=[。！？!?\n]))\s*(?:进一步追问|值得追问|不禁追问|核心问题|关键问题|关键发现|核心发现|核心结论|一句话总结|物理机制|深层机制|深层原因|直观理解)[：:]"
)

# Inline slide reference leaks (`P01..P49`), automatically exempting standard quantiles `P5/P10/P20/P25/P50/P75/P80/P90/P95/P99`
_EXEMPT_QUANTILES = frozenset({"P5", "P10", "P20", "P25", "P50", "P75", "P80", "P90", "P95", "P99"})
_SLIDE_REF_RE = re.compile(
    r"(?:\bP0[1-9]\b|(?:看|见|对应|第)\s*(P[0-4]?\d)\b|\b(P[0-4]?\d)\s*(?:页|幻灯片|张幻灯片))"
)
# Inside `ppt_zh` itself, cross-slide navigation (`P04–P08`, `P06 对比...`) is normal; only warn on theatrical oral cues (`看 P09 幻灯片`)
_PPT_SLIDE_CALLOUT_WARN_RE = re.compile(
    r"(?:(?:请(?:大家|各位)?\s*)?(?:看|翻到)\s*(P[0-4]?\d)\b|\b(P[0-4]?\d)\s*(?:页|幻灯片|张幻灯片))"
)

# Carrier / statistic / script as sentence-initial grammatical subject
_CARRIER_SUBJECT_ZH_RE = re.compile(
    r"(?:^|(?<=[。！？!?；;，,\n]))\s*(?:[-*+]|\d+\.)?\s*(?:\*\*)?\s*"
    r"(?:"
    r"(?:(?:图|表|Fig\.?|Figure|Table)\s*S?\d+[a-zA-Z]?(?:\s*(?:和|与|及|、)\s*[^，。：:\n*]{1,35})?)"
    r"|(?:回归方差比|相关系数|显著性检验|统计量|方差分析)"
    r"|(?:`?[A-Za-z0-9_.-]+\.(?:py|sh|js|ts|go|rs|cpp|c)`?(?:\s*脚本)?)"
    r")\s*(?:\*\*)?\s*(?:进一步|清晰|明确|充分)?(?:表明|显示|证实|揭示|说明|展示|证明)"
)
_CARRIER_SUBJECT_EN_RE = re.compile(
    r"(?:^|(?<=[.!?]\s))\s*(?:Fig\.?|Figure|Table|Script)\s*(?:S?\d+[a-zA-Z]?|~?\\ref\{[^}]+\})\s+"
    r"(?:further\s+|clearly\s+)?(?:shows?|demonstrates?|illustrates?|reveals?|lists?|indicates?|confirms?|proves?)\b"
)

# Coarse grid / pseudo-precision checks (excluding °C/°F temperatures, °N/°S/°E/°W coordinates, and mid-decimal boundaries)
_COARSE_GRID_DEG_RE = re.compile(r"(?<![\d.])(?:0\.(?:25|5|50)|[1-9](?:\.\d+)?)\s*°(?![\s]*[CFcfNSEWnsew]\b)")
_ANGLE_DEG_PREFIX_RE = re.compile(r"(?:倾角|倾斜|夹角|角度|相位|相角|旋转|偏角|方位角)[^，。；;\n]{0,6}$")
_SUBGRID_2D_OR_1D_KM_RE = re.compile(
    r"(?<![A-Za-z0-9_.])(\d[\d,]*(?:\.\d+)?)\s*(?:km\s*)?(?:[×x]\s*(\d[\d,]*(?:\.\d+)?)\s*)?km\b"
)
_APPROX_KM_PREFIX_RE = re.compile(r"(?:约|大约|近|~|～|≈)\s*$")
_VERTICAL_KM_PREFIX_RE = re.compile(
    r"(?:高度|高空|水深|深度|厚度|海拔|顶高|底界|层顶|altitude|depth|height|thickness)[^，。；;\n]{0,8}$",
    flags=re.IGNORECASE,
)
_OVERPRECISE_BENCH_RE = re.compile(r"[+-−]?\d+\.\d{3,}\s*%|\b\d+\.\d{4,}\s*ms\b")

# Unary `Nx` / `N×` multiplier in Chinese prose
_UNARY_NX_RE = re.compile(r"(?<![A-Za-z0-9_])(\d+(?:\.\d+)?)\s*[x×](?!\s*\d)")
_BASELINE_ANCHOR_RE = re.compile(r"(?:基线|baseline|相对|较|对比|相比|vs\.?)", flags=re.IGNORECASE)

# PPTX stage courtesy clichés & target venue / APC leaks
_PPT_COURTESY_RE = re.compile(
    r"(?:尊敬的各位(?:老师|评委|专家)|恳请(?:各位)?(?:老师|评委|专家)?批评指正|欢迎批评指正|感谢(?:各位)?聆听|谢谢大家|\bThank\s+You\b)",
    flags=re.IGNORECASE,
)
_PPT_VENUE_APC_RE = re.compile(
    r"(?:\bAPC\s*[$¥€£]\s*[\d,]+|版面费|(?:冲刺|投稿|拟投|改投|目标期刊)\s*(?:Nature|Science|Cell|PNAS|GRL|WRR|[A-Z][A-Za-z]+(?:\s+[A-Z][A-Za-z]+){0,3}))"
)
_PPT_PVAL_RE = re.compile(r"(?<![A-Za-z0-9_])[pP]\$?\s*[=<≤]\s*0\.\d+")
_PPT_TWO_DEC_PCT_RE = re.compile(r"\b\d+\.\d{2,}\s*%")

# [BUG-2 FIX] Fixed leading space typo `" set_label"` -> `"set_label"` and expanded Matplotlib visible text APIs (including pyplot `plt.title/xlabel/ylabel`)
_VISIBLE_PLOT_FUNCS = frozenset(
    {
        "title",
        "xlabel",
        "ylabel",
        "clabel",
        "set_title",
        "set_xlabel",
        "set_ylabel",
        "set_zlabel",
        "suptitle",
        "supxlabel",
        "supylabel",
        "text",
        "annotate",
        "figtext",
        "set_label",
        "set_ticklabels",
        "set_xticklabels",
        "set_yticklabels",
    }
)

# [BUG-5 FIX] Non-author capitalized words that precede `(YYYY)` in scientific/engineering text
_NON_AUTHOR_HEADWORDS = frozenset(
    {
        "bootstrap",
        "jackknife",
        "sub-box",
        "box-mean",
        "table",
        "figure",
        "fig",
        "section",
        "chapter",
        "eq",
        "equation",
        "appendix",
        "algorithm",
        "theorem",
        "lemma",
        "stage",
        "step",
        "phase",
        "model",
        "dataset",
        "experiment",
        "version",
        "seed",
        "batch",
        "epoch",
        "port",
        "python",
        "cuda",
        "linux",
        "ubuntu",
        "windows",
        "docker",
        "openapi",
        "protobuf",
        "iso",
        "ieee",
        "rfc",
        "la niña",
        "la nina",
        "el niño",
        "el nino",
        "st. helens",
        "st helens",
        "san andreas",
        "san francisco",
        "san diego",
        "santa barbara",
        "los angeles",
        "las vegas",
    }
)
_CALENDAR_HEADWORDS = frozenset(
    {
        "january",
        "february",
        "march",
        "april",
        "may",
        "june",
        "july",
        "august",
        "september",
        "october",
        "november",
        "december",
        "jan",
        "feb",
        "mar",
        "apr",
        "jun",
        "jul",
        "aug",
        "sep",
        "sept",
        "oct",
        "nov",
        "dec",
        "spring",
        "summer",
        "autumn",
        "fall",
        "winter",
    }
)
_METHOD_EPONYMS = frozenset(
    {
        "fisher",
        "wilcoxon",
        "student",
        "pearson",
        "spearman",
        "kendall",
        "kolmogorov",
        "lanczos",
        "butterworth",
        "monte",
        "markov",
        "gaussian",
        "poisson",
        "fourier",
    }
)
_NON_AUTHOR_ZH_SUFFIXES = (
    "检验",
    "分析",
    "资料",
    "数据",
    "时段",
    "事件",
    "过程",
    "结果",
    "模式",
    "模型",
    "方案",
    "系统",
    "工程",
    "基准",
    "报告",
    "均值",
    "异常",
    "暴雨",
    "热浪",
    "洪水",
    "台风",
    "春季",
    "夏季",
    "秋季",
    "冬季",
    "期间",
    "年度",
    "年份",
    "特征",
    "速率",
    "通量",
    "梯度",
    "分布",
    "结构",
    "变化",
    "趋势",
    "响应",
    "机制",
    "效应",
    "强度",
    "频率",
    "幅度",
    "振幅",
    "相位",
    "深度",
    "高度",
    "厚度",
    "宽度",
    "浓度",
    "密度",
    "温度",
    "湿度",
    "风速",
    "降水",
    "径流",
    "延迟",
    "吞吐",
    "开销",
    "性能",
    "效率",
    "精度",
    "误差",
    "指标",
    "曲线",
    "规律",
    "关系",
    "观测",
    "模拟",
    "试验",
    "实验",
    "推论",
    "结论",
)
_NON_AUTHOR_ZH_EXACT = frozenset(
    {
        "本文",
        "本章",
        "本研究",
        "该研究",
        "前人",
        "同期",
        "早期",
        "近期",
        "上述",
        "其中",
        "例如",
        "比如",
        "截至",
        "始于",
        "更新",
        "版本",
    }
)
_LATEX_COMMENT_LINE_RE = re.compile(r"(?:^|(?<=[^\\]))(?:\\\\)*%.*$")
_SEC_NUM_PREFIX_RE = re.compile(
    r"^(?:第[一二三四五六七八九十百\d]+[章节部分篇]\s*|\d+(?:\.\d+)*[.、)\s]+|[一二三四五六七八九十]+[、.\s]+|\([一二三四五六七八九十\d]+\)\s*)"
)

_TABLE_SEP_RE = re.compile(r"^\s*\|?(?:\s*:?-{2,}:?\s*\|)+\s*:?-{2,}:?\s*\|?\s*$")
_INLINE_CODE_RE = re.compile(r"`([^`\n]+)`")
_METRIC_UNIT_ATOM_PAT = (
    r"(?:个百分点|%|‰|pp|°[CNSEW]?|℃|km|m/s|mm/d(?:ay)?|cm|mm|m|hPa|kPa|MPa|Pa|"
    r"W/m[2²]|W|kW|MW|J|kJ|Hz|kHz|MHz|GHz|Sv|dB|psu|"
    r"s|ms|us|µs|μs|ns|h|hr|d|yr|"
    r"(?:m|µ|μ)?mol/L|mg/L|g/kg|kg/m[3³]|kg|g|"
    r"GiB|GB|MB|MiB|KiB|KB|TiB|TB|Gbps|Mbps|kbps|bps|QPS|TPS|IOPS|ops/s|"
    r"K|M|x|×|req/s|ms/tok|tok/s)(?:[⁻⁺¹²³⁴⁵⁶⁷⁸⁹⁰]+|\^[+-−]?\d+)?"
)
_METRIC_UNIT_PAT = rf"{_METRIC_UNIT_ATOM_PAT}(?:\s+{_METRIC_UNIT_ATOM_PAT})*"
_PVAL_VALUE_PAT = r"(?:0?\.\d+(?:[eE][+-−]?\d+)?|\d+(?:\.\d+)?[eE][+-−]?\d+)"
_STAT_PREFIX_PAT = (
    r"(?:(?:Bootstrap|Monte\s+Carlo|Jackknife|IAAFT|Fisher|Wilcoxon|McNemar)\s+"
    r"|(?:[rRρτtFzχ]\s*=\s*[+-−]?\d+(?:\.\d+)?\s*[,，;；]\s*)+)"
)
_METRIC_DIR_PREFIX_PAT = (
    r"(?:(?:由|从|自|(?:下降|降低|减少|缩减|缩短|下跌|回落|衰减|下滑|上升|升高|增加|增长|提高|提升|扩大|相差|高出|低出|改善)"
    r"(?:了)?(?:仅)?(?:约|达|近|逾)?)\s*(?:约|近)?\s*)"
)
_METRIC_SPAN_CONN_PAT = (
    r"(?:–|—|-|~|～|〜|to|至|到|×|x|→|->|"
    r"(?:下降|降低|减少|缩减|回落|下滑|提升|提高|上升|增加|增长)?(?:至|到)|降至|升至|变为)"
)
_PURE_METRIC_SPAN_RE = re.compile(
    rf"^(?:{_STAT_PREFIX_PAT}?[pP]\s*[=<≤>≥]\s*{_PVAL_VALUE_PAT}"
    rf"(?:\s*[,，;；]\s*(?:{_STAT_PREFIX_PAT})?[pP]\s*[=<≤>≥]\s*{_PVAL_VALUE_PAT})*"
    rf"|{_METRIC_DIR_PREFIX_PAT}?[+-−]?\d[\d,.]*(?:\s*{_METRIC_UNIT_PAT})?"
    rf"(?:\s*{_METRIC_SPAN_CONN_PAT}\s*(?:约|近)?\s*[+-−]?\d[\d,.]*(?:\s*{_METRIC_UNIT_PAT})?)*)$",
    flags=re.IGNORECASE,
)


class CompiledTermAutomaton:
    """Unified longest-first `protected ∪ banned` lexer with startup whitelist coverage self-check ([BUG-6] fix)."""

    def __init__(self, protected_terms: list[str], banned_calques: dict[str, str]) -> None:
        clean_prot = sorted({t.strip() for t in protected_terms if t and t.strip()}, key=len, reverse=True)
        clean_banned = {
            k.strip(): str(v).strip()
            for k, v in banned_calques.items()
            if k and k.strip()
        }

        # Startup self-check: if a term is explicitly listed in protected_terms, protected wins
        # over an equal-length banned entry; longer protected compounds always mask shorter banned substrings.
        for pterm in clean_prot:
            if pterm in clean_banned:
                del clean_banned[pterm]

        self.protected_terms = clean_prot
        self.banned_calques = clean_banned
        self._prot_re = (
            re.compile("|".join(re.escape(t) for t in clean_prot))
            if clean_prot
            else None
        )
        sorted_banned_keys = sorted(clean_banned.keys(), key=lambda s: (-len(s), s))
        self._banned_re = (
            re.compile("|".join(re.escape(k) for k in sorted_banned_keys))
            if sorted_banned_keys
            else None
        )

    def mask_protected(self, text: str) -> str:
        return self._prot_re.sub(PROT_TOKEN, text) if self._prot_re else text

    def scan_banned(self, text: str) -> list[tuple[str, str]]:
        if not self._banned_re:
            return []
        masked = self.mask_protected(text)
        hits: list[tuple[str, str]] = []
        # Single left-to-right non-overlapping longest-first pass prevents double-reporting
        # overlapping banned entries (e.g., '闭环赋能' emits 1 hit, never '闭环赋能' + '赋能').
        for m in self._banned_re.finditer(masked):
            bad = m.group(0)
            hits.append((bad, self.banned_calques[bad]))
        return hits


def load_structured_config(path: Path, *, label: str = "Config") -> dict[str, object]:
    """Fail-closed config loader ([BUG-6] fix): raises FileNotFoundError when path does not exist."""
    if not path.is_file():
        raise FileNotFoundError(f"{label} file not found: {path}")
    raw = path.read_text(encoding="utf-8")
    try:
        loaded = json.loads(raw)
        if not isinstance(loaded, dict):
            raise ValueError(f"{label} '{path}' must decode to a JSON/YAML mapping.")
        return loaded
    except json.JSONDecodeError:
        try:
            import yaml  # type: ignore

            loaded = yaml.safe_load(raw)
            if not isinstance(loaded, dict):
                raise ValueError(f"{label} '{path}' must decode to a YAML mapping.")
            return loaded
        except ImportError as exc:
            raise RuntimeError(
                f"{label} '{path}' uses non-JSON YAML syntax and PyYAML is not installed. "
                "Format presets as JSON-compatible YAML or install PyYAML."
            ) from exc


def resolve_preset_path(preset_arg: str) -> tuple[str, Path]:
    """Resolve canonical preset name, legacy alias, or explicit path; fail closed on typos."""
    p = Path(preset_arg)
    if p.is_file():
        return p.stem, p.resolve()

    key = preset_arg.strip()
    if key in CANONICAL_PRESETS:
        return key, CANONICAL_PRESETS[key]
    if key in PRESET_ALIASES:
        canon = PRESET_ALIASES[key]
        return canon, CANONICAL_PRESETS[canon]

    # Transparently route legacy paths pointing at `<.../presets/<legacy>.yaml>`
    if p.suffix.lower() in {".yaml", ".yml", ".json"} and p.parent.name == "presets":
        stem = p.stem
        if stem in CANONICAL_PRESETS:
            return stem, CANONICAL_PRESETS[stem]
        if stem in PRESET_ALIASES:
            canon = PRESET_ALIASES[stem]
            return canon, CANONICAL_PRESETS[canon]

    raise FileNotFoundError(
        f"Preset '{preset_arg}' not found. Available canonical presets: {tuple(CANONICAL_PRESETS.keys())} "
        f"(aliases: {tuple(PRESET_ALIASES.keys())})."
    )


def _walk_up_for_workspace(start: Path, home: Path) -> tuple[Path | None, Path | None]:
    cur = start
    fallback_ws_root: Path | None = None
    while True:
        rc_dir = cur / ".research-collab"
        cand = rc_dir / "profile.yaml"
        if cand.is_file():
            return cur, cand
        if fallback_ws_root is None and (rc_dir / "terminology_ledger.json").is_file():
            fallback_ws_root = cur
        if cur == cur.parent or cur == home or (cur / ".git").exists():
            break
        cur = cur.parent
    return fallback_ws_root, None


def discover_project_profile(target: Path, explicit_profile: str = "") -> tuple[Path | None, dict[str, object]]:
    if explicit_profile:
        p = Path(os.path.abspath(explicit_profile))
        if not p.is_file():
            p = Path(explicit_profile).resolve()
        ws_dir = p.parent.parent if p.parent.name == ".research-collab" else p.parent
        return ws_dir, load_structured_config(p, label="Project profile")

    home = Path.home().resolve()
    lex_target = Path(os.path.abspath(target))
    lex_start = lex_target if lex_target.is_dir() else lex_target.parent
    ws_root, cand = _walk_up_for_workspace(lex_start, home)
    if cand is not None:
        return ws_root, load_structured_config(cand, label="Project profile")

    real_target = target.resolve()
    real_start = real_target if real_target.is_dir() else real_target.parent
    if real_start != lex_start:
        real_ws_root, real_cand = _walk_up_for_workspace(real_start, home)
        if real_cand is not None:
            return real_ws_root, load_structured_config(real_cand, label="Project profile")
        if ws_root is None:
            ws_root = real_ws_root
    return ws_root, {}


def _merge_layer_rhythm(dst: dict[str, object], layer_cfg: dict[str, object]) -> None:
    metro = layer_cfg.get("metrology_and_rounding")
    if isinstance(metro, dict):
        for num_key in (
            "max_numbers_per_sentence",
            "max_numbers_per_resume_bullet",
            "max_numbers_per_slide_sentence",
            "max_numbers_per_slide",
        ):
            if num_key in metro:
                dst[num_key] = metro[num_key]
    rhythm = layer_cfg.get("sentence_rhythm_zh")
    if isinstance(rhythm, dict):
        dst.update(rhythm)


def resolve_effective_config(
    *,
    scope_arg: str,
    preset_arg: str,
    terminology_arg: str,
    project_profile_arg: str,
    target: Path,
    profile: str = "",
) -> tuple[str, str, dict[str, object]]:
    """Merge configuration according to 4-level `--scope {auto, global, pack, project, <subscope>}`."""
    if scope_arg == "global":
        if preset_arg:
            # Still validate `--preset` fail-closed even if global scope ignores domain wordlists
            resolve_preset_path(preset_arg)
        if terminology_arg:
            load_structured_config(Path(terminology_arg), label="Terminology ledger")
        return "global", "none", {
            "protected_terms": [],
            "banned_calques_zh": {},
            "banned_plot_labels_en": [],
            "sentence_rhythm_zh": {},
        }

    ws_root, proj_cfg = discover_project_profile(target, project_profile_arg)
    subscopes = proj_cfg.get("subscopes", {})
    matched_subscope_name = ""
    sub_cfg: dict[str, object] = {}

    if scope_arg not in {"auto", "pack", "project"}:
        if not isinstance(subscopes, dict) or scope_arg not in subscopes:
            raise ValueError(
                f"Unknown --scope '{scope_arg}'. Expected auto, global, pack, project, "
                "or a named subscope in .research-collab/profile.yaml."
            )
        matched_subscope_name = scope_arg
        raw_sub = subscopes[scope_arg]
        if isinstance(raw_sub, dict):
            sub_cfg = raw_sub
    elif scope_arg in {"auto", "project"} and ws_root is not None and isinstance(subscopes, dict):
        rel_target = ""
        for cand_t, cand_ws in (
            (Path(os.path.abspath(target)), Path(os.path.abspath(ws_root))),
            (target.resolve(), ws_root.resolve()),
        ):
            try:
                rel_target = cand_t.relative_to(cand_ws).as_posix()
                break
            except ValueError:
                continue
        best_prefix_len = -1
        for sname, sbody in subscopes.items():
            if not isinstance(sbody, dict):
                continue
            raw_prefix = str(sbody.get("path_prefix", sname)).replace("\\", "/").strip()
            norm_prefix = posixpath.normpath(raw_prefix).strip("/") if raw_prefix else ""
            prefix = "" if norm_prefix == "." else norm_prefix
            if prefix and (rel_target == prefix or rel_target.startswith(prefix + "/")):
                if len(prefix) > best_prefix_len:
                    best_prefix_len = len(prefix)
                    matched_subscope_name = str(sname)
                    sub_cfg = sbody

    eff_subprofile = str(sub_cfg.get("subprofile") or proj_cfg.get("subprofile") or "") if scope_arg != "pack" else ""

    raw_preset_choice = preset_arg.strip()
    if not raw_preset_choice and scope_arg != "pack":
        raw_preset_choice = str(sub_cfg.get("preset") or proj_cfg.get("preset") or "").strip()
    if raw_preset_choice.lower() == "none":
        effective_preset_arg = ""
    elif raw_preset_choice:
        effective_preset_arg = raw_preset_choice
    elif profile:
        effective_preset_arg = DEFAULT_PRESET_BY_PROFILE.get(profile, "")
    else:
        effective_preset_arg = ""

    preset_name = "none"
    preset_cfg: dict[str, object] = {}
    if effective_preset_arg:
        preset_name, preset_path = resolve_preset_path(effective_preset_arg)
        preset_cfg = load_structured_config(preset_path, label="Preset")
        preset_name = str(preset_cfg.get("name", preset_name))

    term_cfg: dict[str, object] = {}
    auto_term_loaded = False
    if terminology_arg:
        term_cfg = load_structured_config(Path(terminology_arg), label="Terminology ledger")
    elif scope_arg != "pack" and ws_root is not None:
        cfg_term_rel = str(sub_cfg.get("terminology_ledger") or proj_cfg.get("terminology_ledger") or "").strip()
        if cfg_term_rel:
            cfg_term_path = Path(cfg_term_rel) if Path(cfg_term_rel).is_absolute() else (ws_root / cfg_term_rel)
            term_cfg = load_structured_config(cfg_term_path, label="Terminology ledger")
            auto_term_loaded = True
        else:
            auto_term_path = ws_root / ".research-collab" / "terminology_ledger.json"
            if auto_term_path.is_file():
                term_cfg = load_structured_config(auto_term_path, label="Terminology ledger")
                auto_term_loaded = True

    protected_terms: list[str] = [
        *list(preset_cfg.get("protected_terms", [])),  # type: ignore[arg-type]
        *list(term_cfg.get("protected_terms", [])),  # type: ignore[arg-type]
    ]
    banned_calques: dict[str, str] = dict(preset_cfg.get("banned_calques_zh", {}))  # type: ignore[arg-type]
    banned_plot_labels: list[str] = list(preset_cfg.get("banned_plot_labels_en", []))  # type: ignore[arg-type]
    rhythm_cfg: dict[str, object] = {}
    _merge_layer_rhythm(rhythm_cfg, preset_cfg)

    if scope_arg != "pack" and proj_cfg:
        protected_terms.extend(list(proj_cfg.get("protected_terms", [])))  # type: ignore[arg-type]
        banned_calques.update(dict(proj_cfg.get("banned_calques_zh", {})))  # type: ignore[arg-type]
        banned_plot_labels.extend(list(proj_cfg.get("banned_plot_labels_en", [])))  # type: ignore[arg-type]
        _merge_layer_rhythm(rhythm_cfg, proj_cfg)

    if scope_arg != "pack" and sub_cfg:
        protected_terms.extend(list(sub_cfg.get("protected_terms", [])))  # type: ignore[arg-type]
        banned_calques.update(dict(sub_cfg.get("banned_calques_zh", {})))  # type: ignore[arg-type]
        banned_plot_labels.extend(list(sub_cfg.get("banned_plot_labels_en", [])))  # type: ignore[arg-type]
        _merge_layer_rhythm(rhythm_cfg, sub_cfg)

    resolved_scope = (
        matched_subscope_name
        if matched_subscope_name
        else (
            "project"
            if (scope_arg == "project" or (scope_arg == "auto" and (bool(proj_cfg) or auto_term_loaded)))
            else "pack"
        )
    )
    return resolved_scope, preset_name, {
        "protected_terms": protected_terms,
        "banned_calques_zh": banned_calques,
        "banned_plot_labels_en": banned_plot_labels,
        "sentence_rhythm_zh": rhythm_cfg,
        "subprofile": eff_subprofile,
    }


def sanitize_inline_markdown(line: str) -> str:
    """Replace inline code identifiers, URLs, and book titles while keeping formatted numeric metrics visible."""

    def _repl_code(m: re.Match[str]) -> str:
        inner = m.group(1).strip()
        if inner in {"-0", "+0"}:
            return CODE_TOKEN
        if _PURE_METRIC_SPAN_RE.match(inner):
            return inner
        return CODE_TOKEN

    cleaned = _INLINE_CODE_RE.sub(_repl_code, line)
    cleaned = re.sub(r"\]\([^)\s]+\)", "]", cleaned)
    cleaned = re.sub(r"https?://\S+", "〖URL〗", cleaned)
    cleaned = re.sub(r"《[^》\n]+》", BOOK_TOKEN, cleaned)
    return cleaned


def _has_unclosed_open_paren(text: str) -> bool:
    depth = 0
    for ch in text:
        if ch in "（(":
            depth += 1
        elif ch in "）)" and depth > 0:
            depth -= 1
    return depth > 0


def _extract_outer_parentheticals(text: str) -> list[str]:
    spans: list[str] = []
    depth = 0
    start = -1
    for idx_ch, ch in enumerate(text):
        if ch in "（(":
            if depth == 0:
                start = idx_ch + 1
            depth += 1
        elif ch in "）)" and depth > 0:
            depth -= 1
            if depth == 0 and start >= 0:
                spans.append(text[start:idx_ch])
                start = -1
    return spans


def _extract_head_metric_subject(clause_prefix: str) -> str:
    last_seg = re.split(r"[,，;；：:]", clause_prefix)[-1]
    last_seg = re.sub(r"（[^（）]*）|\([^()]*\)", "", last_seg).strip()
    last_seg = re.sub(r"^\s*当.+?时\s*", "", last_seg)
    last_seg = re.split(
        r"(?:场景下|环境下|条件下|情况下|配置下|并发下|负载下|实验中|压测中|测试中|诊断中|分析中|"
        r"基准上|数据集上|子集上|集上|集中|中(?=后者|前者)|使得|导致|迫使)",
        last_seg,
    )[-1].strip()
    last_seg = re.sub(r"^(?:当|若|如果|一旦|随着|在|使|令|让|把|将)\s*", "", last_seg)
    last_seg = re.sub(
        r"(?:仅|约|共|已|均|分别|累计|平均|总体|整体|合计|显著|大幅|小幅|微幅|略微|略|进一步|明显|实际|净|直接|由|从|自|在|为)\s*$",
        "",
        last_seg,
    ).strip()
    return last_seg


def _can_pair_pct_and_change(
    sub_clause: str,
    p_start: int,
    p_end: int,
    c_start: int,
    c_end: int,
    pp_diff: float,
    tol: float,
) -> bool:
    """Ensure a `%` delta phrase modifies the same metric as an `a% -> b%` pair without crossing subjects."""
    if not (p_end <= c_start or c_end <= p_start):
        return False

    head_subject = _extract_head_metric_subject(sub_clause[:p_start])

    def _matches_same_subject(fragment: str) -> bool:
        clean = fragment.strip()
        if _SAME_SUBJECT_AFTER_COMMA_RE.match(clean):
            return True
        noun_cand = re.sub(
            r"(?:仅|约|共|累计|平均|显著|大幅|小幅|微幅|略微|略|进一步|明显|实际|净|直接)\s*$",
            "",
            clean,
        ).strip()
        noun_cand = re.sub(r"^(?:故|因此|所以|从而|进而|即|表明|说明|意味着|判定)+\s*", "", noun_cand).strip()
        if head_subject in {"", "后者", "前者", "其"} or len(head_subject) < 2 or len(noun_cand) < 2:
            return False
        return noun_cand == head_subject or head_subject.endswith(noun_cand) or noun_cand.endswith(head_subject)

    if c_end <= p_start:
        # Change phrase precedes `a% -> b%`: only pair when `a% -> b%` is an immediate parenthetical
        # or appositive explanation (`下降 3.60%（92.40% → 88.80%）`), never across a comma into another metric.
        gap = sub_clause[c_end:p_start]
        if _IMMEDIATE_PRE_PAIR_GAP_RE.match(gap):
            return True
        m_pre_paren = re.match(r"^\s*[（(]\s*([^（）(),，;；]{1,18})\s*$", gap)
        if m_pre_paren:
            qual = m_pre_paren.group(1).strip()
            if re.match(r"^(?:在)?[^（）()]{1,12}(?:集|上|中|下|内|端|侧)$", qual):
                return True
            c_head = _extract_head_metric_subject(sub_clause[:c_start])
            if (
                c_head not in {"", "后者", "前者", "其"}
                and len(c_head) >= 2
                and len(qual) >= 2
                and (qual == c_head or c_head.endswith(qual) or qual.endswith(c_head))
            ):
                return True
            return False
        if _has_unclosed_open_paren(sub_clause[:c_start]) and not re.search(r"[）)]", gap):
            if re.match(r"^\s*[,，;；]\s*(?:即|其中|原为?)?\s*$", gap):
                return True
        return False

    # `a% -> b%` precedes change phrase (`p_end <= c_start`)
    gap = sub_clause[p_end:c_start]

    # If `gap` already contains an explicit `pp`/`个百分点` summary of this exact `pp_diff`, do not pair a later `%`.
    for m_pp in _EXPLICIT_PP_RE.finditer(gap):
        if abs(float(m_pp.group(1)) - pp_diff) <= tol:
            return False

    stripped_balanced = re.sub(r"（[^（）]*）|\([^()]*\)", "", gap)

    # Change phrase sits inside a parenthetical opened right after `a% -> b%`
    # e.g. `由 92.4% 降至 88.8%（下降 3.60%，超出 2.0 pp 门限）`
    m_open = re.search(r"[（(]", stripped_balanced)
    if m_open is not None:
        before_open = stripped_balanced[: m_open.start()]
        inside_open = stripped_balanced[m_open.end() :]
        if not before_open.strip():
            if _INNER_METRIC_TRANSITION_RE.search(inside_open):
                return False
            tail = re.split(r"[,，;；]", inside_open)[-1]
            return _matches_same_subject(tail)
        return False

    top_gap = re.sub(r"^\s*[）)]\s*", "", stripped_balanced)
    if not re.search(r"[,，;；]", top_gap):
        return bool(_IMMEDIATE_POST_PAIR_MOD_RE.match(top_gap))

    if ";" in top_gap or "；" in top_gap or len(re.findall(r"[,，]", top_gap)) > 1:
        return False

    before_comma, after_comma = re.split(r"[,，]", top_gap, maxsplit=1)
    if before_comma.strip() not in {"", "时", "后"}:
        return False
    return _matches_same_subject(after_comma)


def check_percent_vs_pp_confusion(line: str, line_no: int, file_rel: str) -> list[dict[str, object]]:
    issues: list[dict[str, object]] = []
    seen_prop_spans: set[tuple[int, int]] = set()

    for m in _PROP_DIFF_PCT_RE.finditer(line):
        if _TRAILING_PP_UNIT_RE.match(line[m.end() :]):
            continue
        snip = m.group(0)
        seen_prop_spans.add((m.start(), m.end()))
        issues.append(
            {
                "severity": "FAIL",
                "rule": "percent_vs_percentage_point_confusion",
                "file": file_rel,
                "line": line_no,
                "snippet": snip,
                "message": f"Proportion/rate difference '{snip}' uses '%'; report percentage-point differences as '个百分点' or 'pp'.",
            }
        )

    seen_clause_changes: set[tuple[int, int, int]] = set()
    for clause_idx, sub_clause in enumerate(
        re.split(r"[。！？!?；;\n]|[,，]\s*(?:同时|此外|而且|并且|另外|然而|但是|但)", line)
    ):
        pairs: list[tuple[int, int, float, float]] = []
        for pat in (_PAIR_PCT_ARROW_RE, _PAIR_PCT_FROM_TO_RE):
            for pm in pat.finditer(sub_clause):
                pairs.append((pm.start(), pm.end(), float(pm.group(1)), float(pm.group(2))))
        if not pairs:
            continue
        for cm in _CHANGE_PCT_RE.finditer(sub_clause):
            if _TRAILING_PP_UNIT_RE.match(sub_clause[cm.end() :]):
                continue
            verb = cm.group(1)
            delta_str = cm.group(2)
            delta = float(delta_str)
            decimals = len(delta_str.split(".")[1]) if "." in delta_str else 0
            tol = 0.55 * (10 ** (-decimals))
            rel_separation = 0.25 if decimals == 0 else max(1.5 * (10 ** (-decimals)), 2.0 * tol)
            for p_start, p_end, a, b in pairs:
                if a <= 0:
                    continue
                if verb in _DOWNWARD_CHANGE_VERBS and not (b < a):
                    continue
                if verb in _UPWARD_CHANGE_VERBS and not (b > a):
                    continue
                pp_diff = abs(a - b)
                if not _can_pair_pct_and_change(sub_clause, p_start, p_end, cm.start(), cm.end(), pp_diff, tol):
                    continue
                rel_diff = (pp_diff / a) * 100.0
                if abs(pp_diff - delta) <= tol and abs(rel_diff - delta) > rel_separation:
                    hit_key = (clause_idx, cm.start(), cm.end())
                    if hit_key not in seen_clause_changes:
                        seen_clause_changes.add(hit_key)
                        snip = cm.group(0)
                        issues.append(
                            {
                                "severity": "FAIL",
                                "rule": "percent_vs_percentage_point_confusion",
                                "file": file_rel,
                                "line": line_no,
                                "snippet": snip,
                                "message": (
                                    f"Change from {a}% to {b}% equals {pp_diff:.2f} percentage points (pp), "
                                    f"not '{snip}' (relative change is {rel_diff:.2f}%)."
                                ),
                            }
                        )
    return issues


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
                "snippet": m.group(0).strip(),
                "message": f"Eliminate signed negative zero '{m.group(0).strip()}'.",
            }
        )
    for m in _DOUBLE_NEG_DIR_RE.finditer(line):
        issues.append(
            {
                "severity": "FAIL",
                "rule": "double_negative_direction",
                "file": file_rel,
                "line": line_no,
                "snippet": m.group(0),
                "message": f"Directional double negation '{m.group(0)}'; use unsigned magnitude after downward verbs.",
            }
        )
    for m in _REDUNDANT_PLUS_DIR_RE.finditer(line):
        issues.append(
            {
                "severity": "FAIL",
                "rule": "double_negative_direction",
                "file": file_rel,
                "line": line_no,
                "snippet": m.group(0),
                "message": f"Redundant '+' sign after upward directional verb in '{m.group(0)}'.",
            }
        )

    issues.extend(check_percent_vs_pp_confusion(line, line_no, file_rel))

    # Small-sample decimal percentage check (SAMPL: N < 100)
    for clause in re.split(r"[。！？!?；;\n]", line):
        for n_match in _SMALL_N_RE.finditer(clause):
            n_sym = n_match.group(1)
            n_val_str = n_match.group(2)
            if n_sym == "n":
                prefix_window = clause[max(0, n_match.start() - 16) : n_match.start()]
                if _NON_SAMPLE_N_PREFIX_RE.search(prefix_window):
                    continue
            if 1 <= int(n_val_str) < 100:
                for dm in _DECIMAL_PCT_RE.finditer(clause):
                    issues.append(
                        {
                            "severity": "FAIL",
                            "rule": "small_sample_decimal_percentage",
                            "file": file_rel,
                            "line": line_no,
                            "snippet": dm.group(0),
                            "message": (
                                f"Sample size N={n_val_str} (< 100) cannot support decimal percentage "
                                f"'{dm.group(0)}' (SAMPL guideline: report integer percentage/pp)."
                            ),
                        }
                    )
                break

    has_analytic_exact = bool(_ANALYTIC_EXACT_CONTEXT_RE.search(line))
    has_resampling = bool(_RESAMPLING_CONTEXT_RE.search(line))
    for m in _FLOOR_P_RE.finditer(line):
        p_char = m.group(1)
        if has_analytic_exact and not has_resampling:
            continue
        if p_char == "P" and not has_resampling:
            continue
        issues.append(
            {
                "severity": "FAIL",
                "rule": "resampling_floor_pvalue",
                "file": file_rel,
                "line": line_no,
                "snippet": m.group(0),
                "message": f"Discrete resampling floor '{m.group(0)}' detected; report strict inequality (e.g. 'p < 0.001').",
            }
        )

    for m in _DOUBLE_P_PAREN_RE.finditer(line):
        p_snip = m.group(0)
        total_p_in_paren = len(_ANY_P_EQ_RE.findall(p_snip))
        star_p_in_paren = len(_STAR_PVAL_TIER_RE.findall(p_snip))
        if star_p_in_paren >= 2 and star_p_in_paren >= total_p_in_paren:
            continue
        issues.append(
            {
                "severity": "FAIL",
                "rule": "stacked_double_pvalue",
                "file": file_rel,
                "line": line_no,
                "snippet": p_snip,
                "message": "Avoid stacking dual defensive p-values in one parenthetical; keep primary test in main text and move secondary check to Methods/SI.",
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
                "message": f"Incomplete 2D spatial unit '{m.group(0)}'; attach length unit to each dimension ('{m.group(1)} {u} × {m.group(2)} {u}').",
            }
        )

    for m in _PLACEHOLDER_RE.finditer(line):
        issues.append(
            {
                "severity": "FAIL",
                "rule": "placeholder_marker_leak",
                "file": file_rel,
                "line": line_no,
                "snippet": m.group(0),
                "message": f"Unresolved draft placeholder '{m.group(0)}' in deliverable text.",
            }
        )
    return issues


def _is_valid_zh_author_token(token: str) -> bool:
    if not (2 <= len(token) <= 4):
        return False
    if token in _NON_AUTHOR_ZH_EXACT:
        return False
    if any(token.endswith(sfx) for sfx in _NON_AUTHOR_ZH_SUFFIXES):
        return False
    return True


_LATIN_UPPER = "A-Z\u00c0-\u00d6\u00d8-\u00de" + "".join(
    chr(_cp) for _cp in (*range(0x0100, 0x0250), *range(0x1E00, 0x1F00)) if chr(_cp).isupper()
)
_LATIN_LOWER = "a-z\u00df-\u00f6\u00f8-\u00ff" + "".join(
    chr(_cp) for _cp in (*range(0x0100, 0x0250), *range(0x1E00, 0x1F00)) if chr(_cp).islower()
)
_LATIN_ALPHA = _LATIN_UPPER + _LATIN_LOWER
_LATIN_WORD_PAT = rf"(?:[dDlL]['’])?[{_LATIN_UPPER}](?:[{_LATIN_ALPHA}'’`-]*[{_LATIN_ALPHA}])"
_LATIN_TITLE_WORD_PAT = rf"[{_LATIN_UPPER}][{_LATIN_LOWER}][{_LATIN_ALPHA}'’`-]*"
_SURNAME_PARTICLE_PAT = (
    r"(?:(?:[vV]an|[vV]on|[dD]e|[dD]el|[dD]ella|[dD]i|[dD]a|[dD]u|[dD]es|[dD]en|[dD]er|"
    r"[tT]en|[tT]er|[tT]e|[lL]a|[lL]e|[dD]os|[dD]as|[sS]t\.?|[sS]an|[sS]anta)\s+)+"
)
_LATIN_SURNAME_PAT = (
    rf"(?:{_SURNAME_PARTICLE_PAT}{_LATIN_WORD_PAT}(?:\s+{_LATIN_TITLE_WORD_PAT})?|{_LATIN_WORD_PAT})"
)
_YEAR_ATOM_PAT = r"(?:18|19|20)\d{2}[a-z]?(?!\s*[-–—~～〜/]\s*\d|\s*年)"
_EN_COAUTHOR_TAIL_PAT = (
    rf"(?:"
    rf"(?:\s*,\s*{_LATIN_SURNAME_PAT}(?![{_LATIN_ALPHA}0-9_]))+\s*,?\s*(?:and|&)\s+{_LATIN_SURNAME_PAT}(?![{_LATIN_ALPHA}0-9_])"
    rf"|\s*,?\s*(?:and|&)\s+{_LATIN_SURNAME_PAT}(?![{_LATIN_ALPHA}0-9_])"
    rf"|\s*,?\s*et\s+al\."
    rf")"
)
_MD_INLINE_LINK_RE = re.compile(r"\[([^\]]*)\]\([^)\s]+\)")
_TEX_SUP_BRACKET_CITE_RE = re.compile(r"\$\s*\^\s*\{\s*\[(\d{1,3}(?:\s*[,，\-–—]\s*\d{1,3})*)\]\s*\}\s*\$")
_TEX_TEXT_WRAP_RE = re.compile(r"\\(?:text|mathrm|mbox)\{([^{}]*)\}")


def _unwrap_tex_prose_for_invariants(text: str) -> str:
    unwrapped = _TEX_TEXT_WRAP_RE.sub(r" \1 ", text)
    return re.sub(r"\\[A-Za-z@]+", " ", unwrapped)


def _normalize_author_key(raw_author: str) -> str:
    norm = unicodedata.normalize("NFC", raw_author).replace("’", "'").replace("`", "'").strip()
    norm = re.sub(r"\s+", " ", norm)
    return norm if _CJK_RE.search(norm) else norm.lower()


_GENEALOGICAL_CAMEL_RE = re.compile(
    r"^(?:Mc|Mac|De|Del|Della|Di|Du|Da|Dos|Das|La|Le|Lo|Van|Vanden|Vander|Von|Ter|Ten|Fitz|St)[A-Z]"
)


def _is_acronym_or_tech_token(raw_author: str) -> bool:
    if _CJK_RE.search(raw_author):
        return False
    letters = [ch for ch in raw_author if ch.isalpha()]
    if not letters:
        return False
    if all(ch.isupper() for ch in letters):
        return True
    # Detect mid-word CamelCase dataset/framework tokens (e.g. ImageNet, ResNet, PyTorch, RoBERTa, SQuAD)
    # while preserving genealogical surname prefixes (McPhaden, LeCun, DeMaria, VandenBerg, O'Gorman, van Oldenborgh).
    for idx_c in range(1, len(raw_author)):
        ch = raw_author[idx_c]
        prev = raw_author[idx_c - 1]
        if ch.isupper() and prev not in " '’`-":
            if not _GENEALOGICAL_CAMEL_RE.match(raw_author):
                return True
    return False


def _extract_ref_pub_year(s: str) -> str | None:
    m_colon = re.search(r"[,，.]\s*((?:18|19|20)\d{2}[a-z]?)\s*[:：]", s)
    if m_colon:
        return m_colon.group(1)
    m_paren = re.search(r"[（(]\s*((?:18|19|20)\d{2}[a-z]?)\s*[）)]", s)
    if m_paren:
        return m_paren.group(1)
    m_free = re.search(
        r"(?<![-–—~～〜/\d])\b((?:18|19|20)\d{2}[a-z]?)\b(?!\s*[-–—~～〜/]\s*\d)",
        s,
    )
    if m_free:
        return m_free.group(1)
    m_any = re.search(r"\b((?:18|19|20)\d{2}[a-z]?)\b", s)
    return m_any.group(1) if m_any else None


def _extract_all_parentheticals(text: str) -> list[str]:
    spans: list[str] = []
    stack: list[int] = []
    for idx_ch, ch in enumerate(text):
        if ch in "（(":
            stack.append(idx_ch + 1)
        elif ch in "）)" and stack:
            start = stack.pop()
            inner = text[start:idx_ch].strip()
            if len(inner) >= 4:
                spans.append(inner)
    return spans


def _expand_bracket_numbers(spec: str) -> set[int]:
    nums: set[int] = set()
    for part in re.split(r"[,，]", spec):
        part = part.strip()
        if not part:
            continue
        m_rng = re.match(r"^(\d{1,3})\s*[-–—]\s*(\d{1,3})$", part)
        if m_rng:
            lo, hi = int(m_rng.group(1)), int(m_rng.group(2))
            if 1 <= lo <= hi <= 500:
                nums.update(range(lo, hi + 1))
        elif part.isdigit():
            val = int(part)
            if 1 <= val <= 500:
                nums.add(val)
    return nums


def check_citations_1to1(body_lines: list[str], ref_lines: list[str], file_rel: str) -> list[dict[str, object]]:
    """Bidirectional 1:1 citation closure supporting Unicode Latin surnames, `&`/`and`, Chinese author-year, and `[1]` refs."""
    if not ref_lines:
        return []
    issues: list[dict[str, object]] = []
    pre_body_lines = [_MD_INLINE_LINK_RE.sub(r"\1", unicodedata.normalize("NFC", l)) for l in body_lines]
    pre_body_lines = [_TEX_SUP_BRACKET_CITE_RE.sub(r"[\1]", l) for l in pre_body_lines]
    body_text = "\n".join(sanitize_inline_markdown(l) for l in pre_body_lines)
    # Strip inline math `$...$` (e.g. `$|W_n(s)|^2/s$`) so nested formula parens/symbols never break citation scanning
    cite_body = re.sub(r"(?<!\\)\$[^$\n]+?(?<!\\)\$", " 〖MATH〗 ", body_text)

    # Parse reference entries first so eponym and acronym disambiguation can consult actual bibliography entries
    ref_entries: list[dict[str, object]] = []
    ref_ay_set: set[tuple[str, str]] = set()
    ref_num_set: set[int] = set()
    author_display_map: dict[str, str] = {}
    has_explicit_bracket_refs = False
    ref_en_re = re.compile(rf"^({_LATIN_SURNAME_PAT})(?![{_LATIN_ALPHA}0-9_])")

    for rline in ref_lines:
        s = unicodedata.normalize("NFC", rline).strip()
        if not s:
            continue
        idx_num: int | None = None
        m_brk = re.match(r"^\[(\d{1,3})\]\s*(.+)$", s)
        m_dot = re.match(r"^(\d{1,3})\.\s+(.+)$", s)
        if m_brk:
            has_explicit_bracket_refs = True
            idx_num = int(m_brk.group(1))
            s = m_brk.group(2).strip()
        elif m_dot:
            idx_num = int(m_dot.group(1))
            s = m_dot.group(2).strip()
        else:
            s = s.lstrip("-*• ").strip()
        if not s:
            continue

        ay: tuple[str, str] | None = None
        pub_yr = _extract_ref_pub_year(s)
        m_en = ref_en_re.match(s)
        m_zh = re.match(r"^([\u4e00-\u9fff]{2,4})(?=[,，.。\s、和与等（(])", s)
        if m_en and pub_yr:
            raw_surname = m_en.group(1)
            norm_surname = _normalize_author_key(raw_surname)
            author_display_map.setdefault(norm_surname, raw_surname)
            ay = (norm_surname, pub_yr)
        elif m_zh and pub_yr:
            zh_name = m_zh.group(1)
            author_display_map.setdefault(zh_name, zh_name)
            ay = (zh_name, pub_yr)

        if idx_num is not None:
            ref_num_set.add(idx_num)
        if ay is not None:
            ref_ay_set.add(ay)
        if idx_num is not None or ay is not None:
            if has_explicit_bracket_refs and ay is None:
                label = f"[{idx_num}]"
            elif ay is not None:
                disp_name = author_display_map.get(ay[0], ay[0] if _CJK_RE.search(ay[0]) else ay[0].title())
                label = f"{disp_name} ({ay[1]})"
            else:
                label = f"[{idx_num}]"
            ref_entries.append({"index": idx_num, "ay": ay, "label": label})

    cited_ay: set[tuple[str, str]] = set()

    # 1. Narrative English author-year: `Smith (2020)`, `van Oldenborgh et al. (2021)`, `Liu, Liang, and Weisberg (2007)`
    en_narr_re = re.compile(
        rf"(?<![{_LATIN_ALPHA}0-9_])({_LATIN_SURNAME_PAT})(?![{_LATIN_ALPHA}0-9_])"
        rf"({_EN_COAUTHOR_TAIL_PAT})?"
        rf"\s*[（(]({_YEAR_ATOM_PAT}(?:\s*[,，;；]\s*{_YEAR_ATOM_PAT})*)[）)]"
    )
    for m in en_narr_re.finditer(cite_body):
        raw_surname = m.group(1)
        surname = _normalize_author_key(raw_surname)
        if surname in _NON_AUTHOR_HEADWORDS:
            continue
        for yr in re.findall(r"(?:18|19|20)\d{2}[a-z]?", m.group(3)):
            if _is_acronym_or_tech_token(raw_surname) and (surname, yr) not in ref_ay_set:
                continue
            if surname in _METHOD_EPONYMS and (surname, yr) not in ref_ay_set:
                continue
            author_display_map.setdefault(surname, raw_surname)
            cited_ay.add((surname, yr))

    # 2. Narrative Chinese author-year:
    #    Resolve `A 等 (YYYY)`, `A 和/与/、 B (YYYY)`, and `A、B 和 C (YYYY)` first, masking matched spans
    #    so single-author patterns never double-extract co-authors,
    #    while distinguishing `<noun A> 与 <single-author B> (YYYY)` (`演化特征与王五 (2021)`).
    zh_masked_spans: list[tuple[int, int]] = []
    zh_narr_multi_re = re.compile(
        rf"([\u4e00-\u9fff]{{2,8}})(?:\s*、\s*[\u4e00-\u9fff]{{2,4}})*\s*(?:(和|与|、)\s*([\u4e00-\u9fff]{{2,4}})|(等))\s*[（(]({_YEAR_ATOM_PAT})[）)]"
    )
    for m in zh_narr_multi_re.finditer(cite_body):
        raw_cand = m.group(1)
        conj = m.group(2) or ""
        second_cand = (m.group(3) or "").strip()
        is_etal = bool(m.group(4))
        yr = m.group(5)
        parts = re.split(r"(?:根据|按照|结合|参考|对比|参见|正如|[与和及同跟如按据由在而但且或的])", raw_cand)
        cand = parts[-1].strip()
        for slen in (3, 2):
            if len(cand) > slen and (cand[-slen:], yr) in ref_ay_set:
                cand = cand[-slen:]
                break

        if is_etal:
            if _is_valid_zh_author_token(cand):
                cited_ay.add((cand, yr))
                zh_masked_spans.append((m.start(), m.end()))
        else:
            # Disambiguate dual-author `张三和李四 (2021)` vs prepositional `演化特征与王五 (2021)`
            if (cand, yr) in ref_ay_set:
                cited_ay.add((cand, yr))
                zh_masked_spans.append((m.start(), m.end()))
            elif conj in {"与", "和"} and (second_cand, yr) in ref_ay_set and not _is_valid_zh_author_token(cand):
                cited_ay.add((second_cand, yr))
                zh_masked_spans.append((m.start(), m.end()))
            elif _is_valid_zh_author_token(cand):
                cited_ay.add((cand, yr))
                zh_masked_spans.append((m.start(), m.end()))
            elif conj in {"与", "和"} and _is_valid_zh_author_token(second_cand):
                cited_ay.add((second_cand, yr))
                zh_masked_spans.append((m.start(), m.end()))

    zh_single_text_chars = list(cite_body)
    for sp_s, sp_e in zh_masked_spans:
        for pos in range(sp_s, sp_e):
            zh_single_text_chars[pos] = " "
    zh_single_body = "".join(zh_single_text_chars)

    # 2b. Narrative single-author Chinese author-year on remaining unmasked prose (`王五 (2021) 指出...`)
    for ref_author, ref_yr in ref_ay_set:
        if _CJK_RE.search(ref_author):
            if re.search(rf"{re.escape(ref_author)}\s*[（(]{re.escape(ref_yr)}[）)]", zh_single_body):
                cited_ay.add((ref_author, ref_yr))

    zh_single_cue_re = re.compile(
        rf"(?:根据|按照|结合|参考|对比|参见|正如|沿用|参照|引自|[与和同跟如按据较])\s*([\u4e00-\u9fff]{{2,4}})\s*[（(]({_YEAR_ATOM_PAT})[）)]"
    )
    zh_single_verb_re = re.compile(
        rf"([\u4e00-\u9fff]{{2,8}})\s*[（(]({_YEAR_ATOM_PAT})[）)]\s*(?:指出|提出|发现|证明|表明|认为|分析|观测|模拟|报道|给出|建立|推导|的[\u4e00-\u9fff]{{2,8}})"
    )
    for m_sc in zh_single_cue_re.finditer(zh_single_body):
        cand, yr = m_sc.group(1).strip(), m_sc.group(2)
        if _is_valid_zh_author_token(cand):
            cited_ay.add((cand, yr))
    for m_sv in zh_single_verb_re.finditer(zh_single_body):
        raw_cand, yr = m_sv.group(1), m_sv.group(2)
        parts = re.split(r"(?:根据|按照|结合|参考|对比|参见|正如|[与和及同跟如按据由在而但且或的])", raw_cand)
        cand = parts[-1].strip()
        if len(cand) > 4:
            cand = cand[-3:] if (cand[-3:], yr) in ref_ay_set else cand[-2:]
        if _is_valid_zh_author_token(cand):
            cited_ay.add((cand, yr))

    # 3. Parenthetical citations (immune to nested formula parens, >180-char blocks, 3+ authors, APA `,&`, and AMS no-comma style):
    #    e.g. `(Smith, & Lee, 2020; van Oldenborgh et al., 2021; Liu et al. 2007; 即 $|W_n(s)|^2/s$；Liu, Liang, and Weisberg, 2007)`
    en_paren_re = re.compile(
        rf"(?<![{_LATIN_ALPHA}0-9_])({_LATIN_SURNAME_PAT})(?![{_LATIN_ALPHA}0-9_])"
        rf"({_EN_COAUTHOR_TAIL_PAT})?"
        rf"(?:(\s*[,，]\s*)|(\s+))"
        rf"({_YEAR_ATOM_PAT}(?:\s*[,，]\s*{_YEAR_ATOM_PAT})*)(?![{_LATIN_ALPHA}0-9_])"
    )
    zh_paren_re = re.compile(
        rf"([\u4e00-\u9fff]{{2,4}})(?:\s*、\s*[\u4e00-\u9fff]{{2,4}})*(?:\s*(?:(?:和|与|、)\s*[\u4e00-\u9fff]{{2,4}}|等))?\s*[,，]\s*({_YEAR_ATOM_PAT}(?:\s*[,，]\s*{_YEAR_ATOM_PAT})*)"
    )
    for paren in _extract_all_parentheticals(cite_body):
        for seg in re.split(r"[;；]", paren):
            seg = seg.strip()
            if not seg:
                continue
            matched_en = False
            for m_en_p in en_paren_re.finditer(seg):
                raw_surname = m_en_p.group(1)
                has_coauthor_tail = bool(m_en_p.group(2))
                has_comma = bool(m_en_p.group(3))
                surname = _normalize_author_key(raw_surname)
                if surname in _NON_AUTHOR_HEADWORDS:
                    continue
                for yr in re.findall(r"(?:18|19|20)\d{2}[a-z]?", m_en_p.group(5)):
                    if not has_comma:
                        if not has_coauthor_tail and (surname, yr) not in ref_ay_set:
                            continue
                        if surname in _CALENDAR_HEADWORDS and (surname, yr) not in ref_ay_set:
                            continue
                    if _is_acronym_or_tech_token(raw_surname) and (surname, yr) not in ref_ay_set:
                        continue
                    if surname in _METHOD_EPONYMS and (surname, yr) not in ref_ay_set:
                        continue
                    author_display_map.setdefault(surname, raw_surname)
                    cited_ay.add((surname, yr))
                    matched_en = True
            if matched_en:
                continue
            for m_zh_p in zh_paren_re.finditer(seg):
                cand = m_zh_p.group(1)
                if len(cand) >= 3 and cand[0] in "与和及同跟如按据由":
                    cand = cand[1:]
                if _is_valid_zh_author_token(cand):
                    for yr in re.findall(r"(?:18|19|20)\d{2}[a-z]?", m_zh_p.group(2)):
                        cited_ay.add((cand, yr))

    # 4. Numbered bracket citations: `[1]`, `ERA5[59]`, `[1, 3]`, `[2-4]` (excluding physical/math intervals & array subscripts)
    cited_nums: set[int] = set()
    _unit_after_brk_re = re.compile(
        r"^\s*(?:req/s|tok/s|ms/tok|ms|us|µs|s|km|m|cm|mm|K|°C|℃|hPa|Pa|W|J|GiB|GB|MB|MiB|TB|Hz|GHz|%|pp)\b"
    )
    _interval_before_brk_re = re.compile(
        r"(?:区间|范围|介于|属于|取值|索引|维度|形状|并发|shape|range|interval|in|∈|=)\s*$",
        flags=re.IGNORECASE,
    )
    _lowercase_ident_before_brk_re = re.compile(rf"(?<![{_LATIN_ALPHA}0-9_])[{_LATIN_LOWER}_][{_LATIN_ALPHA}0-9_]*$")
    for m_num in re.finditer(r"(?<![_`^\\\]])\[(\d{1,3}(?:\s*[,，\-–—]\s*\d{1,3})*)\](?!\()", cite_body):
        after_ctx = cite_body[m_num.end() : m_num.end() + 16]
        before_ctx = cite_body[max(0, m_num.start() - 24) : m_num.start()]
        if _unit_after_brk_re.match(after_ctx) or _interval_before_brk_re.search(before_ctx):
            continue
        if _lowercase_ident_before_brk_re.search(before_ctx):
            continue
        cited_nums.update(_expand_bracket_numbers(m_num.group(1)))

    for author, yr in sorted(cited_ay - ref_ay_set):
        disp_name = author_display_map.get(author, author if _CJK_RE.search(author) else author.title())
        disp = f"{disp_name} ({yr})"
        issues.append(
            {
                "severity": "FAIL",
                "rule": "citation_missing_in_references",
                "file": file_rel,
                "line": 0,
                "snippet": disp,
                "message": f"In-text citation '{disp}' has no matching entry in References.",
            }
        )

    if cited_nums and (has_explicit_bracket_refs or ref_num_set):
        for num in sorted(cited_nums - ref_num_set):
            issues.append(
                {
                    "severity": "FAIL",
                    "rule": "citation_missing_in_references",
                    "file": file_rel,
                    "line": 0,
                    "snippet": f"[{num}]",
                    "message": f"In-text numbered citation '[{num}]' has no matching entry in References.",
                }
            )

    for entry in ref_entries:
        e_idx = entry["index"]
        e_ay = entry["ay"]
        matched_by_ay = e_ay is not None and e_ay in cited_ay
        matched_by_num = e_idx is not None and e_idx in cited_nums
        if not matched_by_ay and not matched_by_num:
            lbl = str(entry["label"])
            issues.append(
                {
                    "severity": "WARN",
                    "rule": "uncited_reference_entry",
                    "file": file_rel,
                    "line": 0,
                    "snippet": lbl,
                    "message": f"Reference entry '{lbl}' is never cited in body prose.",
                }
            )
    return issues


def check_tex_braces_and_citations(raw: str, path: Path, file_rel: str) -> list[dict[str, object]]:
    """Check LaTeX curly-brace balance and bidirectional `\\cite*` vs `.bib`/`\\bibitem` closure."""
    issues: list[dict[str, object]] = []
    lines = raw.splitlines()

    depth = 0
    first_unclosed_line = 0
    in_verbatim = False
    comment_stripped_lines: list[str] = []

    for idx, raw_line in enumerate(lines, start=1):
        if r"\begin{verbatim}" in raw_line:
            in_verbatim = True
        if r"\end{verbatim}" in raw_line:
            in_verbatim = False
            continue
        if in_verbatim:
            continue
        clean = _LATEX_COMMENT_LINE_RE.sub("", raw_line)
        comment_stripped_lines.append(clean)
        i = 0
        while i < len(clean):
            ch = clean[i]
            if ch == "\\":
                i += 2
                continue
            if ch == "{":
                if depth == 0:
                    first_unclosed_line = idx
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth < 0:
                    issues.append(
                        {
                            "severity": "FAIL",
                            "rule": "unbalanced_latex_braces",
                            "file": file_rel,
                            "line": idx,
                            "snippet": clean.strip()[:50],
                            "message": "Unmatched closing curly brace '}' in LaTeX source.",
                        }
                    )
                    depth = 0
            i += 1

    if depth > 0:
        issues.append(
            {
                "severity": "FAIL",
                "rule": "unbalanced_latex_braces",
                "file": file_rel,
                "line": first_unclosed_line or len(lines),
                "snippet": "{...",
                "message": f"Unclosed curly brace(s) in LaTeX source ({depth} unclosed '{{' remaining at EOF).",
            }
        )

    joined = "\n".join(comment_stripped_lines)
    cited_keys: set[str] = set()
    has_nocite_star = False
    cite_cmd_re = re.compile(
        r"\\(?:cite[a-zA-Z]*|parencite|textcite|autocite|nocite)\*?(?:\[[^\]]*\])*\{([^}]+)\}"
    )
    for m in cite_cmd_re.finditer(joined):
        for k in m.group(1).split(","):
            ks = k.strip()
            if ks == "*":
                has_nocite_star = True
            elif ks:
                cited_keys.add(ks)

    bib_keys: set[str] = set()
    has_bib_source = False

    for m in re.finditer(r"\\bibitem(?:\[[^\]]*\])?\{([^}]+)\}", joined):
        has_bib_source = True
        ks = m.group(1).strip()
        if ks:
            bib_keys.add(ks)

    bib_files: list[Path] = []
    for m in re.finditer(r"\\bibliography\{([^}]+)\}", joined):
        for bname in m.group(1).split(","):
            bs = bname.strip()
            if not bs:
                continue
            bp = path.parent / (bs if bs.endswith(".bib") else f"{bs}.bib")
            if bp.is_file():
                bib_files.append(bp)
    for m in re.finditer(r"\\addbibresource\{([^}]+)\}", joined):
        bs = m.group(1).strip()
        if bs:
            bp = path.parent / bs
            if bp.is_file():
                bib_files.append(bp)

    entry_re = re.compile(r"@([A-Za-z]+)\s*\{\s*([^,\s]+)\s*,")
    for bp in bib_files:
        has_bib_source = True
        bib_raw = bp.read_text(encoding="utf-8", errors="replace")
        for em in entry_re.finditer(bib_raw):
            etype = em.group(1).lower()
            if etype not in {"comment", "string", "preamble"}:
                bib_keys.add(em.group(2).strip())

    if has_bib_source:
        for k in sorted(cited_keys - bib_keys):
            issues.append(
                {
                    "severity": "FAIL",
                    "rule": "citation_missing_in_references",
                    "file": file_rel,
                    "line": 0,
                    "snippet": f"\\cite{{{k}}}",
                    "message": f"LaTeX citation key '{k}' is missing from bibliography (.bib / \\bibitem).",
                }
            )
        if not has_nocite_star:
            for k in sorted(bib_keys - cited_keys):
                issues.append(
                    {
                        "severity": "WARN",
                        "rule": "uncited_reference_entry",
                        "file": file_rel,
                        "line": 0,
                        "snippet": k,
                        "message": f"Bibliography entry '{k}' is never cited via \\cite* in the LaTeX document.",
                    }
                )

    return issues


_EN_ABBR_DOT_RE = re.compile(
    r"\b(?:Fig|Figs|Eq|Eqs|Sec|Sect|Sects|Ch|Chap|No|Nos|Vol|al|vs|cf|etc|approx|ca|"
    r"Dr|Prof|Mr|Mrs|Ms|St|Jr|Sr|Ref|Refs|Tab|Suppl|App|sp|spp|var|subsp|dept|univ|"
    r"ed|eds|pp|e\.g|i\.e|viz)\.",
    flags=re.IGNORECASE,
)
_EN_INITIAL_DOT_RE = re.compile(
    r"(?<!\d\s)(?<!\bAppendix\s)(?<!\bPanel\s)(?<!\bPart\s)(?<!\bCase\s)(?<!\bType\s)(?<!\bModel\s)"
    r"(?<!\bScenario\s)(?<!\bExperiment\s)(?<!\bGroup\s)(?<!\bRegime\s)(?<!\bScheme\s)(?<!\bPhase\s)"
    r"(?<!\bClass\s)(?<!\bOption\s)(?<!\bRegion\s)(?<!\bZone\s)(?<!\bSector\s)"
    r"\b[A-Z]\."
    r"(?!\s+(?:However|Moreover|Furthermore|Consequently|Therefore|Nevertheless|Meanwhile|Instead|"
    r"Specifically|Notably|Importantly|Overall|Finally|Here|Thus|Hence)\b[, ]\s*)"
    r"(?!\s+(?:In|On|At|Under|Across|For|By|With|From|Using|During|After|Before|Although|While|"
    r"Whereas|Because|Since|When|Where|If|The|This|These|That|Those|We|Our|It|Both|All|Each)\s+)"
    r"(?=\s+[A-Z])"
)
_EN_LEADING_NUM_DOT_RE = re.compile(r"^(\s*\d+)\.(?=\s)")
_DOT_TOKEN = "〖DOT〗"


def _split_prose_sentences(visible_line: str, eff_profile: str) -> list[str]:
    """Split Chinese, English, or bilingual lines into individual sentences without breaking decimals/abbreviations."""
    sent_delim = r"[。！？!?；;\n]" if eff_profile in {"showcase_zh", "ppt_zh"} else r"[。！？!?\n]"
    masked = _EN_LEADING_NUM_DOT_RE.sub(rf"\1{_DOT_TOKEN}", visible_line)
    masked = _EN_ABBR_DOT_RE.sub(lambda m: m.group(0)[:-1] + _DOT_TOKEN, masked)
    masked = _EN_INITIAL_DOT_RE.sub(lambda m: m.group(0)[:-1] + _DOT_TOKEN, masked)
    out: list[str] = []
    for chunk in re.split(sent_delim, masked):
        chunk_s = chunk.strip()
        if not chunk_s:
            continue
        for sub in re.split(r"\.(?:['\"”’)\]]*)\s+(?=[A-Z\u4e00-\u9fff$〖\"“‘(\[])", chunk_s):
            restored = sub.replace(_DOT_TOKEN, ".").strip()
            if restored:
                out.append(restored)
    return out


def _has_coarse_grid_deg(line: str) -> bool:
    for m_deg in _COARSE_GRID_DEG_RE.finditer(line):
        prefix = line[max(0, m_deg.start() - 12) : m_deg.start()]
        if not _ANGLE_DEG_PREFIX_RE.search(prefix):
            return True
    return False


def _find_spurious_subgrid_km(line: str) -> str | None:
    """Detect horizontal single-kilometer (`>= 100 km` non-zero units digit) or unapproximated sub-km precision on coarse grids."""
    for m in _SUBGRID_2D_OR_1D_KM_RE.finditer(line):
        dims = [m.group(1)]
        if m.group(2):
            dims.append(m.group(2))
        prefix = line[max(0, m.start() - 6) : m.start()]
        has_approx = bool(_APPROX_KM_PREFIX_RE.search(prefix))
        vert_prefix = line[max(0, m.start() - 14) : m.start()]
        if len(dims) == 1 and _VERTICAL_KM_PREFIX_RE.search(vert_prefix):
            continue
        for d in dims:
            clean_d = d.replace(",", "")
            try:
                val = float(clean_d)
            except ValueError:
                continue
            if "." in clean_d:
                dec_len = len(clean_d.split(".", 1)[1])
                if val >= 100.0 or dec_len >= 2 or (val >= 10.0 and not has_approx):
                    return m.group(0)
            else:
                # 1- and 2-digit integers (< 100 km, e.g. '约 12 km' tropopause or '55 km' nominal grid spacing)
                # are vertical altitudes/depths or grid-scale summaries, not horizontal 1-km overprecision.
                if val >= 100.0 and clean_d[-1] != "0":
                    return m.group(0)
    return None


_PURE_CITE_LEAD_CUE_RE = re.compile(
    r"^(?:e\.g\.|cf\.|see(?:\s+also)?|参见|详见|参照|引自|如|例如)\s*[,，]?\s*",
    flags=re.IGNORECASE,
)
_PURE_EN_CITE_SEG_RE = re.compile(
    rf"^(?:[A-Z][A-Za-z0-9-]{{1,15}}|{_LATIN_SURNAME_PAT})(?:{_EN_COAUTHOR_TAIL_PAT})?"
    rf"(?:\s*[,，]\s*|\s+){_YEAR_ATOM_PAT}(?:\s*[,，]\s*{_YEAR_ATOM_PAT})*$"
)
_PURE_ZH_CITE_SEG_RE = re.compile(
    rf"^[\u4e00-\u9fff]{{2,4}}(?:\s*、\s*[\u4e00-\u9fff]{{2,4}})*(?:\s*(?:(?:和|与|、)\s*[\u4e00-\u9fff]{{2,4}}|等))?"
    rf"\s*[,，]\s*{_YEAR_ATOM_PAT}(?:\s*[,，]\s*{_YEAR_ATOM_PAT})*$"
)
_PURE_NUM_CITE_SEG_RE = re.compile(r"^\[?\d{1,3}(?:\s*[,，\-–—]\s*\d{1,3})*\]?$")
_NARR_CITE_YEAR_RE = re.compile(
    rf"(?:(?:{_LATIN_SURNAME_PAT})(?:{_EN_COAUTHOR_TAIL_PAT})?"
    rf"|[\u4e00-\u9fff]{{2,4}}(?:\s*、\s*[\u4e00-\u9fff]{{2,4}})*\s*(?:(?:和|与|、)\s*[\u4e00-\u9fff]{{2,4}}|等))"
    rf"\s*[（(]({_YEAR_ATOM_PAT}(?:\s*[,，;；]\s*{_YEAR_ATOM_PAT})*)[）)]"
)
_INLINE_MATH_SPAN_RE = re.compile(r"(?<!\\)\$([^$\n]+?)(?<!\\)\$")
_MATH_STYLE_CMD_RE = re.compile(
    r"\\(?:mathrm|mathbf|mathit|mathsf|mathcal|mathbb|text|textbf|textit|operatorname|hat|bar|tilde|vec|dot|overline|underline)\{([^{}]*)\}"
)
_MATH_FRAC_CMD_RE = re.compile(r"\\frac\{([^{}]*)\}\{([^{}]*)\}")
_MATH_SPACE_CMD_RE = re.compile(r"\\(?:left|right|bigl|bigr|Bigl|Bigr|quad|qquad|limits|displaystyle|[,;:!])")


def _is_pure_citation_parenthetical(pm: str) -> bool:
    s = unicodedata.normalize("NFC", pm).strip()
    if not s or any(ch in s for ch in ("=", "<", ">", "≤", "≥", "%", "±", "$")):
        return False
    segs = [seg.strip() for seg in re.split(r"[;；]", s) if seg.strip()]
    if not segs:
        return False
    for seg in segs:
        clean_seg = _PURE_CITE_LEAD_CUE_RE.sub("", seg).strip()
        if not clean_seg:
            return False
        if not (
            _PURE_EN_CITE_SEG_RE.match(clean_seg)
            or _PURE_ZH_CITE_SEG_RE.match(clean_seg)
            or _PURE_NUM_CITE_SEG_RE.match(clean_seg)
        ):
            return False
    return True


def _strip_pure_citation_parentheticals(text: str) -> str:
    remove_ranges: list[tuple[int, int]] = []
    depth = 0
    start = -1
    for idx_ch, ch in enumerate(text):
        if ch in "（(":
            if depth == 0:
                start = idx_ch
            depth += 1
        elif ch in "）)" and depth > 0:
            depth -= 1
            if depth == 0 and start >= 0:
                inner = text[start + 1 : idx_ch]
                if _is_pure_citation_parenthetical(inner):
                    remove_ranges.append((start, idx_ch + 1))
                start = -1
    if not remove_ranges:
        return text
    out_parts: list[str] = []
    prev = 0
    for r_s, r_e in remove_ranges:
        out_parts.append(text[prev:r_s])
        prev = r_e
    out_parts.append(text[prev:])
    return "".join(out_parts)


def _render_inline_math_display(text: str) -> str:
    def _repl_math(m: re.Match[str]) -> str:
        inner = m.group(1)
        if "\\" not in inner:
            return m.group(0)
        for _ in range(3):
            next_inner = _MATH_STYLE_CMD_RE.sub(r"\1", inner)
            next_inner = _MATH_FRAC_CMD_RE.sub(r"\1/\2", next_inner)
            if next_inner == inner:
                break
            inner = next_inner
        inner = _MATH_SPACE_CMD_RE.sub("", inner)
        inner = inner.replace(r"\ ", " ")
        inner = re.sub(r"\\[A-Za-z]+", "α", inner)
        return f"${inner}$"

    return _INLINE_MATH_SPAN_RE.sub(_repl_math, text)


def _count_metric_numbers(sentence: str) -> int:
    cleaned = _strip_pure_citation_parentheticals(sentence)
    cleaned = _NARR_CITE_YEAR_RE.sub(lambda m: m.group(0)[: m.start(1) - m.start(0)] + " ", cleaned)
    cleaned = cleaned.replace(CODE_TOKEN, " ").replace(BOOK_TOKEN, " ").replace(PROT_TOKEN, " ")
    cleaned = re.sub(r"(?:Fig\.?|Figure|Table|图|表)\s*S?\d+[a-zA-Z]?", " ", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\bP(?:5|10|20|25|50|75|80|90|95|99)\b", " ", cleaned)
    cleaned = re.sub(
        r"\b(?:INT4|INT8|FP8|FP16|BF16|FP32|TF32|UTF-8|HTTP|IPv4|IPv6|H100|A100|V100|[123]D|1pctCO2|\d+K|\d+-bit)\b",
        " ",
        cleaned,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(r"\bAR\(\d+\)", " ", cleaned)
    # Strip hyphenated model/filter/scenario names (e.g. Lanczos-30, SSP5-8.5, CIFAR-10, SHA-256)
    cleaned = re.sub(r"\b[A-Za-z][A-Za-z0-9]*-\d+(?:\.\d+)?[A-Za-z]?\b", " ", cleaned)
    # Collapse M/DD calendar dates (e.g. 6/15–7/15, 7/01) into a single numeric item
    cleaned = re.sub(r"\b\d{1,2}/\d{1,2}(?:\s*[–—~～-]\s*\d{1,2}/\d{1,2})?\b", " 1 ", cleaned)
    # Collapse compact a–b numeric intervals (e.g. 10–30 d, 23°–27°N, 0.58–0.67, 1–16 req/s) into a single item
    cleaned = re.sub(
        r"(?<![A-Za-z0-9_])[+-−]?\d+(?:\.\d+)?%?\s*°?[NSEW]?\s*[–—~～-]\s*[+-−]?\d+(?:\.\d+)?%?",
        " 1 ",
        cleaned,
    )
    return len(re.findall(r"(?<![A-Za-z0-9_])[+-−]?\d+(?:\.\d+)?%?", cleaned))


def _classify_section_heading(htitle: str) -> str:
    clean = _SEC_NUM_PREFIX_RE.sub("", htitle.strip()).strip()
    if re.search(
        r"(?:^(?:参考文献|References|Bibliography)(?:$|[\s:：A-Za-z0-9（(])|(?:参考文献|References|Bibliography)\s*(?:$|[\s:：（(]))",
        clean,
        re.I,
    ):
        return "references"
    if re.search(r"^(?:附\s*\d+|附录|补充说明|补充材料|Appendix\b)", clean, re.I):
        return "appendix"
    if re.search(
        r"(?:资料|数据与方法|材料与方法|研究方法|在线方法|^方法(?:$|[\s:：与及和（(])|实验设置|基准设置|"
        r"数据与代码可用性|数据可用性|代码可用性|\bData\b|\bMethods\b|Experimental\s+Setup|Benchmark\s+Setup|"
        r"Data\s+Availability|Code\s+Availability)",
        clean,
        re.I,
    ):
        return "methods"
    if re.search(r"^(?:图注|表注|图题|Figure\s+Captions|Table\s+Captions|Captions|Figure\s+Legends|Table\s+Legends)", clean, re.I):
        return "captions"
    return "body"


def _update_section_state(
    heading_level: int,
    heading_title: str,
    cur_kind: str,
    cur_root_level: int,
) -> tuple[str, int]:
    own_kind = _classify_section_heading(heading_title)
    if own_kind != "body":
        if cur_kind == own_kind and 0 < cur_root_level <= heading_level:
            return own_kind, cur_root_level
        return own_kind, heading_level
    if cur_kind != "body" and cur_root_level > 0 and heading_level > cur_root_level:
        return cur_kind, cur_root_level
    return "body", 0


def _extract_tex_heading_info(s_tex: str) -> tuple[int, str] | None:
    m = re.match(r"^\\(chapter|(?:sub)*section)\*?\{", s_tex)
    if not m:
        return None
    cmd = m.group(1)
    level = 1 if cmd == "chapter" else (2 + cmd.count("sub"))
    i = m.end()
    depth = 1
    start = i
    while i < len(s_tex) and depth > 0:
        ch = s_tex[i]
        if ch == "\\":
            i += 2
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return level, s_tex[start:i].strip()
        i += 1
    return level, s_tex[start:].strip()


def _is_text_card_table_row(stripped_row: str) -> bool:
    cells = [c.strip() for c in stripped_row.strip("|").split("|")]
    for cell in cells:
        clean = re.sub(r"[*`]", "", cell)
        if len(_CJK_RE.findall(clean)) >= 22 or any(p in clean for p in ("。", "；", "！")):
            return True
    return False


def audit_prose_file(
    path: Path,
    file_rel: str,
    profile: str,
    subprofile: str,
    scope: str,
    automaton: CompiledTermAutomaton,
    rhythm_cfg: dict[str, object],
) -> tuple[list[dict[str, object]], dict[str, object]]:
    raw = path.read_text(encoding="utf-8", errors="replace")
    lines = raw.splitlines()
    issues: list[dict[str, object]] = []

    is_resume_brief = profile == "resume_brief" or subprofile == "resume_brief"
    eff_profile = "showcase_zh" if profile == "resume_brief" else profile
    enforce_pack = scope != "global"

    if eff_profile == "manuscript_en_tex":
        issues.extend(check_tex_braces_and_citations(raw, path, file_rel))

    in_code_fence = False
    in_html_comment = False
    in_display_math = False
    in_tex_skip_env = False
    section_kind = "body"  # body | methods | captions | appendix | references
    section_root_level = 0
    body_lines: list[str] = []
    ref_lines: list[str] = []
    sent_hanzi_counts: list[int] = []
    long_parens = 0
    flagged_text_card_table = False

    max_hanzi = int(rhythm_cfg.get("max_sentence_hanzi", 120 if eff_profile == "showcase_zh" else 125))
    max_vis = int(rhythm_cfg.get("max_visible_chars", 240 if eff_profile == "showcase_zh" else 185))
    max_en_words = int(rhythm_cfg.get("max_sentence_words_en", 65))
    max_en_vis = int(rhythm_cfg.get("max_visible_chars_en", 450))
    max_paren = int(rhythm_cfg.get("max_parenthetical_chars", 36 if eff_profile == "showcase_zh" else 24))
    max_nums = int(
        rhythm_cfg.get(
            "max_numbers_per_resume_bullet" if is_resume_brief else "max_numbers_per_sentence",
            6 if is_resume_brief else 10,
        )
    )

    for idx, raw_line in enumerate(lines, start=1):
        stripped = raw_line.strip()
        if stripped.startswith(("```", "~~~")):
            in_code_fence = not in_code_fence
            continue
        if in_code_fence:
            continue

        # Multi-line HTML comment stripping with line preservation
        if in_html_comment:
            if "-->" in raw_line:
                raw_line = raw_line.split("-->", 1)[1]
                in_html_comment = False
            else:
                continue
        while "<!--" in raw_line:
            pre, post = raw_line.split("<!--", 1)
            if "-->" in post:
                raw_line = pre + post.split("-->", 1)[1]
            else:
                raw_line = pre
                in_html_comment = True
                break

        if eff_profile == "manuscript_en_tex":
            raw_line = _LATEX_COMMENT_LINE_RE.sub("", raw_line)
            s_tex = raw_line.strip()
            if re.match(r"^\\begin\{(?:tabular|longtable|thebibliography|equation\*?|align\*?)\}", s_tex):
                in_tex_skip_env = True
                continue
            if re.match(r"^\\end\{(?:tabular|longtable|thebibliography|equation\*?|align\*?)\}", s_tex):
                in_tex_skip_env = False
                continue
            if in_tex_skip_env:
                continue
            tex_hinfo = _extract_tex_heading_info(s_tex)
            if tex_hinfo is not None:
                section_kind, section_root_level = _update_section_state(
                    tex_hinfo[0], tex_hinfo[1], section_kind, section_root_level
                )
                continue

        stripped = raw_line.strip()
        if not stripped:
            flagged_text_card_table = False
            continue

        dd_count = stripped.count("$$")
        is_single_line_display_math = stripped.startswith("$$") and stripped.endswith("$$") and len(stripped) >= 4 and dd_count >= 2
        if in_display_math:
            issues.extend(check_universal_invariants(_unwrap_tex_prose_for_invariants(sanitize_inline_markdown(raw_line)), idx, file_rel))
            if dd_count % 2 == 1:
                in_display_math = False
            continue
        if is_single_line_display_math:
            issues.extend(check_universal_invariants(_unwrap_tex_prose_for_invariants(sanitize_inline_markdown(raw_line)), idx, file_rel))
            continue
        if stripped.startswith("$$") and dd_count % 2 == 1:
            in_display_math = True
            issues.extend(check_universal_invariants(_unwrap_tex_prose_for_invariants(sanitize_inline_markdown(raw_line)), idx, file_rel))
            continue

        # Section tracking (supports numbered headings & subsection inheritance under Methods/References/Appendix/Captions)
        m_hdr = re.match(r"^(#{1,6})\s*(.+)$", stripped)
        if m_hdr:
            section_kind, section_root_level = _update_section_state(
                len(m_hdr.group(1)), m_hdr.group(2), section_kind, section_root_level
            )
            continue

        if section_kind == "references":
            ref_lines.append(stripped)
            continue

        if _TABLE_SEP_RE.match(stripped):
            continue

        is_table_row = stripped.startswith("|") and stripped.endswith("|")
        is_standalone_caption = (
            section_kind == "captions"
            or bool(
                re.match(
                    r"^(?:图|表|Fig\.?|Figure|Table)\s*S?\d+\s*(?:[：:.]|（\s*[a-zA-Z]\s*）|\(\s*[a-zA-Z]\s*\))",
                    stripped,
                )
            )
            or (eff_profile == "manuscript_en_tex" and bool(re.match(r"^\\caption(?:\[[^\]]*\])?\{", stripped)))
        )

        if section_kind != "appendix":
            body_lines.append(raw_line)

        # Check subject hijack on raw line before stripping backticked script names (`pool_monitor.py`)
        if enforce_pack and section_kind not in {"methods", "captions", "appendix"} and not is_table_row and not is_standalone_caption:
            if eff_profile in {"manuscript_zh", "showcase_zh"}:
                for m_sub in _CARRIER_SUBJECT_ZH_RE.finditer(raw_line):
                    issues.append(
                        {
                            "severity": "WARN",
                            "rule": "carrier_or_script_as_subject",
                            "file": file_rel,
                            "line": idx,
                            "snippet": m_sub.group(0).strip()[:48],
                            "message": "Place physical entities or system mechanisms in the grammatical subject slot; demote figure/table/script names to parenthetical anchors.",
                        }
                    )
            elif eff_profile == "manuscript_en_tex":
                for m_sub in _CARRIER_SUBJECT_EN_RE.finditer(raw_line):
                    issues.append(
                        {
                            "severity": "WARN",
                            "rule": "carrier_or_script_as_subject",
                            "file": file_rel,
                            "line": idx,
                            "snippet": m_sub.group(0).strip()[:48],
                            "message": "Lead with domain entities/mechanisms as subject rather than 'Fig. X shows / Table Y lists'.",
                        }
                    )

        # Check workshop jargon leaks before replacing inline backtick spans (respecting workspace protected_terms)
        if enforce_pack:
            masked_raw = automaton.mask_protected(raw_line)
            for m_wj in _WORKSHOP_TAG_RE.finditer(masked_raw):
                issues.append(
                    {
                        "severity": "FAIL",
                        "rule": "workshop_jargon_leak",
                        "file": file_rel,
                        "line": idx,
                        "snippet": m_wj.group(0),
                        "message": f"Internal workshop/canary shorthand '{m_wj.group(0)}' leaked into deliverable prose.",
                    }
                )
            if eff_profile == "manuscript_zh" and section_kind == "body":
                for m_sv in _BACKTICK_SNAKE_VAR_RE.finditer(raw_line):
                    issues.append(
                        {
                            "severity": "FAIL",
                            "rule": "workshop_jargon_leak",
                            "file": file_rel,
                            "line": idx,
                            "snippet": m_sv.group(0),
                            "message": f"Raw code variable '{m_sv.group(0)}' leaked into formal academic prose; translate into standardized domain terminology.",
                        }
                    )

        line = sanitize_inline_markdown(raw_line)
        if eff_profile == "manuscript_en_tex":
            # Unwrap \text{...}/\mathrm{...} and strip LaTeX command tokens before universal invariant checks
            line_for_inv = _unwrap_tex_prose_for_invariants(line)
        else:
            line_for_inv = line

        issues.extend(check_universal_invariants(line_for_inv, idx, file_rel))

        if eff_profile in {"manuscript_zh", "si_zh", "showcase_zh"}:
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

        if not enforce_pack:
            continue

        # Pack / Project level checks
        if eff_profile in {"manuscript_zh", "si_zh", "showcase_zh"}:
            for m_fc in _ZH_FOUR_DIGIT_COMMA_RE.finditer(line):
                issues.append(
                    {
                        "severity": "FAIL",
                        "rule": "chinese_four_digit_thousands_comma",
                        "file": file_rel,
                        "line": idx,
                        "snippet": m_fc.group(0),
                        "message": f"Four-digit quantity '{m_fc.group(0)}' uses an English thousands comma in Chinese prose (per GB/T 15835, omit comma on 4-digit numbers).",
                    }
                )

            for bad, replacement in automaton.scan_banned(line):
                issues.append(
                    {
                        "severity": "FAIL",
                        "rule": "banned_domain_calque",
                        "file": file_rel,
                        "line": idx,
                        "snippet": bad,
                        "message": f"Disallowed calque/buzzword '{bad}'; prefer '{replacement}'.",
                    }
                )

            masked_line = automaton.mask_protected(line)
            for m_oc in _OVERCLAIM_RE.finditer(masked_line):
                issues.append(
                    {
                        "severity": "FAIL",
                        "rule": "pseudo_certainty_overclaim",
                        "file": file_rel,
                        "line": idx,
                        "snippet": m_oc.group(0),
                        "message": f"Uncalibrated epistemic/exclusivity overclaim '{m_oc.group(0)}'; match claim strength to verified evidence and baselines.",
                    }
                )

            for m_ph in _POST_HOC_ROUNDING_RE.finditer(line):
                issues.append(
                    {
                        "severity": "FAIL",
                        "rule": "post_hoc_gate_rounding",
                        "file": file_rel,
                        "line": idx,
                        "snippet": m_ph.group(0),
                        "message": "Never round up sub-threshold metrics post hoc to pass a pre-frozen quality gate.",
                    }
                )

            for m_sp in _CROSS_CHAPTER_SPOILER_RE.finditer(line):
                issues.append(
                    {
                        "severity": "FAIL",
                        "rule": "cross_chapter_spoiler_leak",
                        "file": file_rel,
                        "line": idx,
                        "snippet": m_sp.group(0),
                        "message": "Earlier chapter prose prematurely spoils quantitative conclusions from a later chapter.",
                    }
                )

            for m_sr in _SLIDE_REF_RE.finditer(line):
                tok = (m_sr.group(1) or m_sr.group(2) or m_sr.group(0)).strip()
                ptok = re.search(r"P\d+", tok)
                if ptok and ptok.group(0) in _EXEMPT_QUANTILES:
                    continue
                issues.append(
                    {
                        "severity": "FAIL",
                        "rule": "inline_slide_ref_leak",
                        "file": file_rel,
                        "line": idx,
                        "snippet": m_sr.group(0),
                        "message": f"Inline slide deck number '{m_sr.group(0)}' leaked into prose.",
                    }
                )

            # Spurious subgrid / benchmark precision
            if _has_coarse_grid_deg(line):
                subgrid_snip = _find_spurious_subgrid_km(line)
                if subgrid_snip is not None:
                    issues.append(
                        {
                            "severity": "WARN",
                            "rule": "spurious_subgrid_precision",
                            "file": file_rel,
                            "line": idx,
                            "snippet": subgrid_snip,
                            "message": f"Single-kilometer precision '{subgrid_snip}' reported alongside a coarse degree grid; round to match grid resolution.",
                        }
                    )
            for m_ob in _OVERPRECISE_BENCH_RE.finditer(line):
                issues.append(
                    {
                        "severity": "WARN",
                        "rule": "spurious_subgrid_precision",
                        "file": file_rel,
                        "line": idx,
                        "snippet": m_ob.group(0),
                        "message": f"Excessive decimal precision '{m_ob.group(0)}' exceeds realistic run-to-run variance.",
                    }
                )

        # Resume brief bold-anchor enforcement
        if is_resume_brief and not is_table_row and not stripped.startswith("#"):
            bold_spans = list(re.finditer(r"\*\*[^*\n]+\*\*", stripped))
            if len(bold_spans) >= 2:
                issues.append(
                    {
                        "severity": "FAIL",
                        "rule": "resume_scattered_bold",
                        "file": file_rel,
                        "line": idx,
                        "snippet": stripped[:50],
                        "message": "resume_brief allows at most one leading bold anchor phrase per bullet; remove scattered inline bolding.",
                    }
                )
            elif len(bold_spans) == 1:
                prefix_before_bold = re.sub(r"^([-*+]|\d+\.)\s*", "", stripped[: bold_spans[0].start()])
                if prefix_before_bold.strip():
                    issues.append(
                        {
                            "severity": "FAIL",
                            "rule": "resume_scattered_bold",
                            "file": file_rel,
                            "line": idx,
                            "snippet": stripped[:50],
                            "message": "In resume_brief, bolding is restricted to the leading anchor phrase at the start of the item.",
                        }
                    )

        # Formal Chinese manuscript body structure gates (skipping Methods, Captions, Appendix, and numeric tables)
        if eff_profile == "manuscript_zh" and section_kind == "body" and not stripped.startswith((">", "[对应")) and not is_standalone_caption:
            if is_table_row:
                if not flagged_text_card_table and _is_text_card_table_row(stripped):
                    flagged_text_card_table = True
                    issues.append(
                        {
                            "severity": "FAIL",
                            "rule": "body_text_card_table",
                            "file": file_rel,
                            "line": idx,
                            "snippet": stripped[:50],
                            "message": "Avoid prose summary 'text-card' tables in Results/Discussion; write continuous paragraphs and keep tables strictly numeric.",
                        }
                    )
                continue

            for m_bb in _BRACKET_BANNER_RE.finditer(stripped):
                issues.append(
                    {
                        "severity": "FAIL",
                        "rule": "bracketed_banner_heading",
                        "file": file_rel,
                        "line": idx,
                        "snippet": m_bb.group(0),
                        "message": f"Remove lecture-note bracket banner '{m_bb.group(0)}' from formal manuscript prose.",
                    }
                )
            for m_sc in _STAGE_COLON_LABEL_RE.finditer(stripped):
                issues.append(
                    {
                        "severity": "FAIL",
                        "rule": "stage_direction_colon_label",
                        "file": file_rel,
                        "line": idx,
                        "snippet": m_sc.group(0).strip(),
                        "message": f"Remove theatrical colon prompt '{m_sc.group(0).strip()}'; weave transitions directly into academic clauses.",
                    }
                )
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
            prose_no_math_or_code = _INLINE_MATH_SPAN_RE.sub(" ", line)
            if "**" in prose_no_math_or_code:
                issues.append(
                    {
                        "severity": "FAIL",
                        "rule": "body_decorative_bold",
                        "file": file_rel,
                        "line": idx,
                        "snippet": stripped[:45],
                        "message": "Avoid inline Markdown bolding ('**') inside formal academic paragraphs.",
                    }
                )

        if (
            eff_profile in {"manuscript_zh", "showcase_zh"}
            and section_kind == "body"
            and not is_table_row
            and not stripped.startswith((">", "[对应"))
            and not is_standalone_caption
        ):
            for pm in _extract_outer_parentheticals(line):
                if _is_pure_citation_parenthetical(pm):
                    continue
                pm_disp = _render_inline_math_display(pm)
                if len(_CJK_RE.findall(pm_disp)) >= max_paren or len(pm_disp) >= max_paren * 3:
                    long_parens += 1
                    issues.append(
                        {
                            "severity": "WARN",
                            "rule": "long_parenthetical",
                            "file": file_rel,
                            "line": idx,
                            "snippet": pm[:36] + "...",
                            "message": f"Parenthetical exceeds {max_paren} Hanzi (or {max_paren * 3} chars); unpack into a clause or move detail to Methods/SI.",
                        }
                    )

        if is_table_row:
            continue

        # Sentence-level cadence, number density, and unary multiplier checks
        visible_line = re.sub(r"\*\*|`", "", line)
        for sent in _split_prose_sentences(visible_line, eff_profile):
            s = sent.strip()
            if not s:
                continue
            hz = len(_CJK_RE.findall(s))
            if hz >= 6:
                sent_hanzi_counts.append(hz)

            if eff_profile in {"manuscript_zh", "showcase_zh"} and section_kind != "appendix":
                s_prose = _render_inline_math_display(_strip_pure_citation_parentheticals(s)).strip()
                if hz > 0:
                    if hz > max_hanzi or len(s_prose) > max_vis:
                        issues.append(
                            {
                                "severity": "WARN",
                                "rule": "overlong_sentence",
                                "file": file_rel,
                                "line": idx,
                                "snippet": s[:45] + "...",
                                "message": f"Sentence length ({hz} Hanzi / {len(s_prose)} chars) exceeds rhythm cap ({max_hanzi} Hanzi / {max_vis} chars).",
                            }
                        )
                elif re.search(r"[A-Za-z]", s):
                    en_words = len(s_prose.split())
                    if en_words > max_en_words or len(s_prose) > max_en_vis:
                        issues.append(
                            {
                                "severity": "WARN",
                                "rule": "overlong_sentence",
                                "file": file_rel,
                                "line": idx,
                                "snippet": s[:45] + "...",
                                "message": f"English sentence length ({en_words} words / {len(s_prose)} chars) exceeds rhythm cap ({max_en_words} words / {max_en_vis} chars).",
                            }
                        )

                num_cnt = _count_metric_numbers(s)
                if num_cnt > max_nums:
                    issues.append(
                        {
                            "severity": "WARN",
                            "rule": "excessive_number_density",
                            "file": file_rel,
                            "line": idx,
                            "snippet": s[:48] + "...",
                            "message": f"Sentence packs {num_cnt} numeric tokens (cap: {max_nums}); drop zero-rent config digits or move exhaustive breakdowns to a table.",
                        }
                    )

                for m_nx in _UNARY_NX_RE.finditer(s):
                    if eff_profile == "manuscript_zh" and hz > 0:
                        issues.append(
                            {
                                "severity": "WARN",
                                "rule": "chinese_prose_unary_nx",
                                "file": file_rel,
                                "line": idx,
                                "snippet": m_nx.group(0),
                                "message": f"Prefer Chinese 'X 倍' with explicit baseline over unary '{m_nx.group(0)}' shorthand in formal Chinese academic prose.",
                            }
                        )
                    elif eff_profile == "showcase_zh" and hz > 0 and not _BASELINE_ANCHOR_RE.search(s):
                        issues.append(
                            {
                                "severity": "WARN",
                                "rule": "chinese_prose_unary_nx",
                                "file": file_rel,
                                "line": idx,
                                "snippet": m_nx.group(0),
                                "message": f"Unary multiplier '{m_nx.group(0)}' has no explicit baseline anchor ('相对/较/基线') in the same clause.",
                            }
                        )

    if eff_profile in {"manuscript_zh", "si_zh", "showcase_zh"}:
        issues.extend(check_citations_1to1(body_lines, ref_lines, file_rel))

    metrics = {
        "file": file_rel,
        "sentence_count": len(sent_hanzi_counts),
        "mean_sentence_hanzi": round(sum(sent_hanzi_counts) / len(sent_hanzi_counts), 1) if sent_hanzi_counts else 0.0,
        "max_sentence_hanzi": max(sent_hanzi_counts) if sent_hanzi_counts else 0,
        "long_parenthetical_count": long_parens,
    }
    return issues, metrics


# ---------------------------------------------------------------------------
# Two-Pass Pure-AST `plot_py` Engine ([BUG-2] Fix)
# ---------------------------------------------------------------------------

_LO_NAME_RE = re.compile(r"^(?:lo|low|lower|min|vmin|q25|p25)(?:_|$)", flags=re.IGNORECASE)
_HI_NAME_RE = re.compile(r"^(?:hi|high|upper|max|vmax|q75|p75)(?:_|$)", flags=re.IGNORECASE)
_PVAL_PREFIX_RE = re.compile(r"(?:^|[\s(,;=$])[pP]\$?\s*[=≤]\s*$")
_RAW_FLOAT_SPEC_RE = re.compile(r"^\.?[3-9][fg]?$|^\d*\.[3-9][fg]$")
_SNAKE_PLOT_LEAK_RE = re.compile(r"\b[a-z]{2,}_[a-z]{2,}(?:_[a-z0-9]+)*\b")


def _extract_negated_symbol_name(expr: ast.AST) -> str | None:
    if isinstance(expr, ast.UnaryOp) and isinstance(expr.op, ast.USub):
        if isinstance(expr.operand, ast.Name):
            return expr.operand.id
        if isinstance(expr.operand, ast.Attribute):
            return expr.operand.attr
    return None


def _eval_format_spec(node: ast.AST | None, env: dict[str, list[object]]) -> str:
    if node is None:
        return ""
    vals = _eval_ast_expr(node, env)
    for v in vals:
        if isinstance(v, str):
            return v
    return ""


def _bind_target(target: ast.AST, values: list[object], env: dict[str, list[object]]) -> None:
    if isinstance(target, ast.Name):
        env[target.id] = values
    elif isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name) and target.value.id == "self":
        env[f"self.{target.attr}"] = values
    elif isinstance(target, (ast.Tuple, ast.List)):
        for idx, elt in enumerate(target.elts):
            extracted: list[object] = []
            for v in values:
                if isinstance(v, (tuple, list)) and idx < len(v):
                    extracted.append(v[idx])
            if extracted:
                _bind_target(elt, extracted, env)


def _eval_ast_expr(
    node: ast.AST,
    env: dict[str, list[object]],
    structural_issues: list[tuple[str, str]] | None = None,
) -> list[object]:
    """Safely evaluate AST expressions to candidate primitive/container values without `eval()`."""
    if isinstance(node, ast.Constant):
        return [node.value]
    if isinstance(node, ast.Name):
        if structural_issues is not None:
            for saved_hit in env.get(f"__struct__{node.id}", []):
                if isinstance(saved_hit, tuple) and len(saved_hit) == 2:
                    hit_pair = (str(saved_hit[0]), str(saved_hit[1]))
                    if hit_pair not in structural_issues:
                        structural_issues.append(hit_pair)
        return list(env.get(node.id, []))
    if isinstance(node, ast.Attribute):
        if isinstance(node.value, ast.Name) and node.value.id == "self":
            return list(env.get(f"self.{node.attr}", []))
        return []
    if isinstance(node, ast.UnaryOp):
        operands = _eval_ast_expr(node.operand, env, structural_issues)
        out: list[object] = []
        for v in operands:
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                if isinstance(node.op, ast.USub):
                    out.append(-v)
                elif isinstance(node.op, ast.UAdd):
                    out.append(+v)
        return out
    if isinstance(node, ast.BinOp):
        lefts = _eval_ast_expr(node.left, env, structural_issues)
        rights = _eval_ast_expr(node.right, env, structural_issues)
        out = []
        for lval in lefts[:6]:
            for rval in rights[:6]:
                try:
                    if isinstance(node.op, ast.Add) and isinstance(lval, (int, float, str)) and type(lval) is type(rval):
                        out.append(lval + rval)  # type: ignore[operator]
                    elif isinstance(node.op, ast.Sub) and isinstance(lval, (int, float)) and isinstance(rval, (int, float)):
                        out.append(lval - rval)
                    elif isinstance(node.op, ast.Mult) and isinstance(lval, (int, float)) and isinstance(rval, (int, float)):
                        out.append(lval * rval)
                    elif isinstance(node.op, ast.Div) and isinstance(lval, (int, float)) and isinstance(rval, (int, float)) and rval != 0:
                        out.append(lval / rval)
                    elif isinstance(node.op, ast.Mod) and isinstance(lval, str):
                        out.append(lval % rval)
                except Exception:
                    continue
        return out
    if isinstance(node, (ast.ListComp, ast.SetComp, ast.GeneratorExp)) and len(node.generators) == 1:
        gen = node.generators[0]
        elems = _collect_iterable_elements(gen.iter, env)
        rendered_items: list[object] = []
        for elem in elems[:12]:
            comp_env = dict(env)
            _bind_target(gen.target, [elem], comp_env)
            rendered_items.extend(_eval_ast_expr(node.elt, comp_env, structural_issues))
        return [rendered_items] if rendered_items else []
    if isinstance(node, (ast.Tuple, ast.List)):
        if not node.elts:
            return [() if isinstance(node, ast.Tuple) else []]
        elem_lists = [_eval_ast_expr(e, env, structural_issues) or [None] for e in node.elts]
        first_combo = [el[0] for el in elem_lists]
        return [tuple(first_combo) if isinstance(node, ast.Tuple) else first_combo]
    if isinstance(node, ast.Dict):
        d: dict[object, object] = {}
        for k_node, v_node in zip(node.keys, node.values):
            if k_node is None:
                continue
            ks = _eval_ast_expr(k_node, env, structural_issues)
            vs = _eval_ast_expr(v_node, env, structural_issues)
            if ks and vs and isinstance(ks[0], (str, int)):
                d[ks[0]] = vs[0]
        return [d] if d else []
    if isinstance(node, ast.Subscript):
        containers = _eval_ast_expr(node.value, env, structural_issues)
        keys = _eval_ast_expr(node.slice, env, structural_issues)
        out = []
        for c in containers:
            for k in keys:
                try:
                    if isinstance(c, dict) and k in c:
                        out.append(c[k])
                    elif isinstance(c, (list, tuple)) and isinstance(k, int) and -len(c) <= k < len(c):
                        out.append(c[k])
                except Exception:
                    continue
        return out
    if isinstance(node, ast.IfExp):
        body_vals = _eval_ast_expr(node.body, env)
        else_vals = _eval_ast_expr(node.orelse, env)
        return [*body_vals, *else_vals]
    if isinstance(node, ast.Call):
        # Support `dict.get(key, default)` and `"tpl".format(...)`
        if isinstance(node.func, ast.Attribute):
            attr = node.func.attr
            recv_vals = _eval_ast_expr(node.func.value, env, structural_issues)
            if attr == "get" and node.args:
                k_vals = _eval_ast_expr(node.args[0], env, structural_issues)
                def_vals = _eval_ast_expr(node.args[1], env, structural_issues) if len(node.args) >= 2 else []
                out = []
                for c in recv_vals:
                    if isinstance(c, dict):
                        for k in k_vals:
                            if k in c:
                                out.append(c[k])
                            elif def_vals:
                                out.extend(def_vals)
                return out
            if attr == "format":
                pos_args = [_eval_ast_expr(a, env, structural_issues) or ["〖EXPR〗"] for a in node.args]
                kw_args = {
                    kw.arg: (_eval_ast_expr(kw.value, env, structural_issues) or ["〖EXPR〗"])[0]
                    for kw in node.keywords
                    if kw.arg
                }
                p0 = [a[0] for a in pos_args]
                out = []
                for r in recv_vals:
                    if isinstance(r, str):
                        try:
                            out.append(r.format(*p0, **kw_args))
                        except Exception:
                            out.append(r)
                return out
        return []
    if isinstance(node, ast.JoinedStr):
        segments: list[list[str]] = []
        prev_const_text = ""
        neg_slots: list[tuple[int, str]] = []
        const_between_slots: dict[tuple[int, int], str] = {}
        slot_idx = 0
        last_neg_slot: int | None = None
        between_acc = ""

        for part in node.values:
            if isinstance(part, ast.Constant) and isinstance(part.value, str):
                prev_const_text += part.value
                if last_neg_slot is not None:
                    between_acc += part.value
                segments.append([part.value])
            elif isinstance(part, ast.FormattedValue):
                fspec = _eval_format_spec(part.format_spec, env)
                sub_vals = _eval_ast_expr(part.value, env, structural_issues)

                # Structural check 1: unguarded raw p-value formatting `p = {pval:.4f}`
                if structural_issues is not None and _PVAL_PREFIX_RE.search(prev_const_text):
                    is_guarded_call = isinstance(part.value, (ast.Call, ast.IfExp))
                    if not is_guarded_call and (not sub_vals) and (not fspec or _RAW_FLOAT_SPEC_RE.match(fspec)):
                        structural_issues.append(
                            (
                                "unguarded_pvalue_format",
                                f"{prev_const_text.strip()}{{...:{fspec}}}",
                            )
                        )

                # Structural check 2: symbolic `{-lo} to {-hi}` descending negative range
                neg_sym = _extract_negated_symbol_name(part.value)
                if neg_sym is not None:
                    if last_neg_slot is not None:
                        const_between_slots[(last_neg_slot, slot_idx)] = between_acc
                    neg_slots.append((slot_idx, neg_sym))
                    last_neg_slot = slot_idx
                    between_acc = ""
                slot_idx += 1
                prev_const_text = ""

                rendered: list[str] = []
                for sv in sub_vals:
                    try:
                        rendered.append(format(sv, fspec) if fspec else str(sv))
                    except Exception:
                        rendered.append(str(sv))
                segments.append(rendered if rendered else ["〖EXPR〗"])

        if structural_issues is not None and len(neg_slots) >= 2:
            for (i1, sym1), (i2, sym2) in zip(neg_slots, neg_slots[1:]):
                sep = const_between_slots.get((i1, i2), "").strip().lower()
                if sep in {"to", "至", "到", "~", "～", "〜", "–", "—"} and _LO_NAME_RE.match(sym1) and _HI_NAME_RE.match(sym2):
                    structural_issues.append(
                        (
                            "ascending_negative_interval",
                            f"-{sym1} {sep} -{sym2}",
                        )
                    )

        # Combine candidate strings (cap combinations to stay O(1))
        acc = [""]
        for seg_choices in segments:
            next_acc: list[str] = []
            for prefix in acc[:8]:
                for choice in seg_choices[:4]:
                    next_acc.append(prefix + choice)
            acc = next_acc
        return acc
    return []


def _collect_iterable_elements(iter_node: ast.AST, env: dict[str, list[object]]) -> list[object]:
    if isinstance(iter_node, (ast.List, ast.Tuple)):
        out: list[object] = []
        for elt in iter_node.elts:
            out.extend(_eval_ast_expr(elt, env))
        return out
    if isinstance(iter_node, ast.Call):
        if isinstance(iter_node.func, ast.Name):
            fn = iter_node.func.id
            if fn == "enumerate" and iter_node.args:
                inner = _collect_iterable_elements(iter_node.args[0], env)
                start_idx = 0
                if len(iter_node.args) >= 2:
                    s_vals = _eval_ast_expr(iter_node.args[1], env)
                    if s_vals and isinstance(s_vals[0], int):
                        start_idx = s_vals[0]
                return [(start_idx + i, item) for i, item in enumerate(inner)]
            if fn == "zip" and iter_node.args:
                cols = [_collect_iterable_elements(a, env) for a in iter_node.args]
                return list(zip(*cols)) if cols and all(cols) else []
        if isinstance(iter_node.func, ast.Attribute):
            recv = _eval_ast_expr(iter_node.func.value, env)
            attr = iter_node.func.attr
            out = []
            for r in recv:
                if isinstance(r, dict):
                    if attr == "items":
                        out.extend(list(r.items()))
                    elif attr == "values":
                        out.extend(list(r.values()))
                    elif attr == "keys":
                        out.extend(list(r.keys()))
            return out
    vals = _eval_ast_expr(iter_node, env)
    out = []
    for v in vals:
        if isinstance(v, (list, tuple)):
            out.extend(v)
    return out


def _flatten_visible_strings(values: list[object]) -> list[str]:
    out: list[str] = []
    for v in values:
        if isinstance(v, str):
            out.append(v)
        elif isinstance(v, (list, tuple)):
            out.extend(_flatten_visible_strings(list(v)))
    return out


def _single_axis_kind(expr: ast.AST, env: dict[str, list[object]]) -> str | None:
    """Return 'xaxis', 'yaxis', or 'zaxis' when `expr` resolves to a single Matplotlib Axis object."""
    axis_attr_map = {
        "xaxis": "xaxis",
        "yaxis": "yaxis",
        "zaxis": "zaxis",
        "w_xaxis": "xaxis",
        "w_yaxis": "yaxis",
        "w_zaxis": "zaxis",
    }
    if isinstance(expr, ast.Attribute):
        if expr.attr in axis_attr_map:
            return axis_attr_map[expr.attr]
        if isinstance(expr.value, ast.Name) and expr.value.id == "self":
            kinds = env.get(f"__axis_kind__self.{expr.attr}", [])
            return str(kinds[0]) if len(kinds) == 1 and isinstance(kinds[0], str) else None
    elif isinstance(expr, ast.Call) and isinstance(expr.func, ast.Attribute):
        getter_map = {"get_xaxis": "xaxis", "get_yaxis": "yaxis", "get_zaxis": "zaxis"}
        if expr.func.attr in getter_map:
            return getter_map[expr.func.attr]
    elif isinstance(expr, ast.Name):
        kinds = env.get(f"__axis_kind__{expr.id}", [])
        return str(kinds[0]) if len(kinds) == 1 and isinstance(kinds[0], str) else None
    return None


def _single_axis_seq_kind(expr: ast.AST, env: dict[str, list[object]]) -> str | None:
    """Return homogeneous single-axis kind when `expr` is a tuple/list/comprehension/variable of single-axis objects."""
    if isinstance(expr, (ast.List, ast.Tuple)) and expr.elts:
        elt_kinds = {_single_axis_kind(e, env) for e in expr.elts}
        if len(elt_kinds) == 1 and None not in elt_kinds:
            return next(iter(elt_kinds))
    elif isinstance(expr, (ast.ListComp, ast.SetComp, ast.GeneratorExp)):
        return _single_axis_kind(expr.elt, env)
    elif isinstance(expr, ast.Name):
        kinds = env.get(f"__axis_seq_kind__{expr.id}", [])
        return str(kinds[0]) if len(kinds) == 1 and isinstance(kinds[0], str) else None
    return None


class _PlotASTAuditor:
    def __init__(self, file_rel: str, scope: str, banned_plot_labels: list[str]) -> None:
        self.file_rel = file_rel
        self.enforce_pack = scope != "global"
        self.banned_plot_labels = [b for b in banned_plot_labels if b]
        self.issues: list[dict[str, object]] = []
        self.checked_calls = 0

    def _update_axis_binding(self, tgt: ast.AST, value_expr: ast.AST, env: dict[str, list[object]]) -> None:
        kind = _single_axis_kind(value_expr, env)
        seq_kind = _single_axis_seq_kind(value_expr, env)
        if isinstance(tgt, ast.Name):
            env.pop(f"__axis_kind__{tgt.id}", None)
            env.pop(f"__axis_seq_kind__{tgt.id}", None)
            if kind is not None:
                env[f"__axis_kind__{tgt.id}"] = [kind]
            if seq_kind is not None:
                env[f"__axis_seq_kind__{tgt.id}"] = [seq_kind]
        elif isinstance(tgt, ast.Attribute) and isinstance(tgt.value, ast.Name) and tgt.value.id == "self":
            env.pop(f"__axis_kind__self.{tgt.attr}", None)
            if kind is not None:
                env[f"__axis_kind__self.{tgt.attr}"] = [kind]

    def walk_block(self, stmts: list[ast.stmt], env: dict[str, list[object]]) -> None:
        for stmt in stmts:
            if isinstance(stmt, ast.Assign):
                struct_hits: list[tuple[str, str]] = []
                vals = _eval_ast_expr(stmt.value, env, struct_hits)
                for tgt in stmt.targets:
                    _bind_target(tgt, vals, env)
                    self._update_axis_binding(tgt, stmt.value, env)
                    if isinstance(tgt, ast.Name):
                        env.pop(f"__struct__{tgt.id}", None)
                        if struct_hits:
                            env[f"__struct__{tgt.id}"] = list(struct_hits)
                self.inspect_subcalls(stmt.value, env)
            elif isinstance(stmt, ast.AnnAssign) and stmt.value is not None:
                struct_hits = []
                vals = _eval_ast_expr(stmt.value, env, struct_hits)
                _bind_target(stmt.target, vals, env)
                self._update_axis_binding(stmt.target, stmt.value, env)
                if isinstance(stmt.target, ast.Name):
                    env.pop(f"__struct__{stmt.target.id}", None)
                    if struct_hits:
                        env[f"__struct__{stmt.target.id}"] = list(struct_hits)
                self.inspect_subcalls(stmt.value, env)
            elif isinstance(stmt, ast.AugAssign):
                struct_hits = []
                aug_expr = ast.BinOp(left=stmt.target, op=stmt.op, right=stmt.value)
                vals = _eval_ast_expr(aug_expr, env, struct_hits)
                _bind_target(stmt.target, vals, env)
                if isinstance(stmt.target, ast.Name):
                    env.pop(f"__axis_kind__{stmt.target.id}", None)
                    env.pop(f"__axis_seq_kind__{stmt.target.id}", None)
                    env.pop(f"__struct__{stmt.target.id}", None)
                    if struct_hits:
                        env[f"__struct__{stmt.target.id}"] = list(struct_hits)
                self.inspect_subcalls(stmt.value, env)
            elif isinstance(stmt, ast.While):
                self.inspect_subcalls(stmt.test, env)
                self.walk_block(stmt.body, dict(env))
                self.walk_block(stmt.orelse, dict(env))
            elif isinstance(stmt, ast.For):
                self.inspect_subcalls(stmt.iter, env)
                iter_axis_kind = _single_axis_seq_kind(stmt.iter, env)
                elems = _collect_iterable_elements(stmt.iter, env)
                if elems:
                    for elem in elems[:12]:
                        iter_env = dict(env)
                        _bind_target(stmt.target, [elem], iter_env)
                        if isinstance(stmt.target, ast.Name):
                            iter_env.pop(f"__axis_kind__{stmt.target.id}", None)
                            if iter_axis_kind is not None:
                                iter_env[f"__axis_kind__{stmt.target.id}"] = [iter_axis_kind]
                        self.walk_block(stmt.body, iter_env)
                else:
                    iter_env = dict(env)
                    if isinstance(stmt.target, ast.Name):
                        iter_env.pop(f"__axis_kind__{stmt.target.id}", None)
                        if iter_axis_kind is not None:
                            iter_env[f"__axis_kind__{stmt.target.id}"] = [iter_axis_kind]
                    self.walk_block(stmt.body, iter_env)
                self.walk_block(stmt.orelse, env)
            elif isinstance(stmt, ast.ClassDef):
                cls_env = dict(env)
                # Pass 1 on class methods to harvest `self.attr` bindings (e.g. inside `__init__`)
                for item in stmt.body:
                    if isinstance(item, ast.FunctionDef):
                        for sub in ast.walk(item):
                            if isinstance(sub, ast.Assign):
                                vals = _eval_ast_expr(sub.value, cls_env)
                                for tgt in sub.targets:
                                    if isinstance(tgt, ast.Attribute) and isinstance(tgt.value, ast.Name) and tgt.value.id == "self":
                                        _bind_target(tgt, vals, cls_env)
                                        self._update_axis_binding(tgt, sub.value, cls_env)
                self.walk_block(stmt.body, cls_env)
            elif isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
                fn_env = dict(env)
                # Clear function parameter names so outer constants don't shadow unbound parameters
                for arg in (*stmt.args.posonlyargs, *stmt.args.args, *stmt.args.kwonlyargs):
                    fn_env.pop(arg.arg, None)
                    fn_env.pop(f"__struct__{arg.arg}", None)
                    fn_env.pop(f"__axis_kind__{arg.arg}", None)
                    fn_env.pop(f"__axis_seq_kind__{arg.arg}", None)
                self.walk_block(stmt.body, fn_env)
            elif isinstance(stmt, (ast.If, ast.With, ast.AsyncWith)):
                if isinstance(stmt, ast.If):
                    self.inspect_subcalls(stmt.test, env)
                    b_env = dict(env)
                    e_env = dict(env)
                    self.walk_block(stmt.body, b_env)
                    self.walk_block(stmt.orelse, e_env)
                    for k in set(b_env) | set(e_env):
                        merged: list[object] = []
                        for v in (*b_env.get(k, []), *e_env.get(k, [])):
                            if v not in merged:
                                merged.append(v)
                        if merged:
                            env[k] = merged
                else:
                    self.walk_block(stmt.body, env)
            elif isinstance(stmt, ast.Try):
                self.walk_block(stmt.body, dict(env))
                for h in stmt.handlers:
                    self.walk_block(h.body, dict(env))
                self.walk_block(stmt.finalbody, dict(env))
            else:
                self.inspect_subcalls(stmt, env)

    def inspect_subcalls(self, node: ast.AST, env: dict[str, list[object]]) -> None:
        for sub in ast.walk(node):
            if isinstance(sub, ast.Call):
                self.audit_call(sub, env)

    def _audit_visible_expr(self, expr: ast.AST, lineno: int, env: dict[str, list[object]]) -> None:
        struct_hits: list[tuple[str, str]] = []
        vals = _eval_ast_expr(expr, env, struct_hits)

        for rule_id, snip in struct_hits:
            msg = (
                f"Dynamic f-string negates bounds in descending order ('{snip}'); format '(-hi, -lo)' in ascending order."
                if rule_id == "ascending_negative_interval"
                else f"Dynamic p-value format '{snip}' lacks discrete resampling floor guard (e.g. 'p < 0.001')."
            )
            self.issues.append(
                {
                    "severity": "FAIL",
                    "rule": rule_id,
                    "file": self.file_rel,
                    "line": lineno,
                    "snippet": snip,
                    "message": msg,
                }
            )

        for val in _flatten_visible_strings(vals):
            for inv in check_universal_invariants(val, lineno, self.file_rel):
                if inv not in self.issues:
                    self.issues.append(inv)
            if "〖EXPR〗" in val:
                slot_probe = val.replace("〖EXPR〗", "10")
                for inv in check_universal_invariants(slot_probe, lineno, self.file_rel):
                    if inv["rule"] in {"double_negative_direction", "incomplete_2d_unit"} and inv not in self.issues:
                        self.issues.append(inv)
            if self.enforce_pack:
                for bad in self.banned_plot_labels:
                    if bad.lower() in val.lower():
                        self.issues.append(
                            {
                                "severity": "FAIL",
                                "rule": "banned_plot_workshop_label",
                                "file": self.file_rel,
                                "line": lineno,
                                "snippet": val[:60],
                                "message": f"Internal workshop shorthand '{bad}' found in visible figure text.",
                            }
                        )
                no_math = re.sub(r"\$[^$]*\$", " ", val)
                for m_sk in _SNAKE_PLOT_LEAK_RE.finditer(no_math):
                    self.issues.append(
                        {
                            "severity": "FAIL",
                            "rule": "banned_plot_workshop_label",
                            "file": self.file_rel,
                            "line": lineno,
                            "snippet": m_sk.group(0),
                            "message": f"Raw code snake_case identifier '{m_sk.group(0)}' found in visible figure text.",
                        }
                    )

    def audit_call(self, node: ast.Call, env: dict[str, list[object]]) -> None:
        func_name = ""
        if isinstance(node.func, ast.Attribute):
            func_name = node.func.attr
        elif isinstance(node.func, ast.Name):
            func_name = node.func.id

        lineno = getattr(node, "lineno", 0)

        # 1. Hatched bars / filled patches check
        if func_name in {"bar", "barh", "hist", "fill_between", "fill_betweenx", "stackplot", "Polygon", "Rectangle", "Patch"}:
            for kw in node.keywords:
                if kw.arg == "hatch" and not (isinstance(kw.value, ast.Constant) and not kw.value.value):
                    self.issues.append(
                        {
                            "severity": "FAIL",
                            "rule": "discouraged_bar_hatch",
                            "file": self.file_rel,
                            "line": lineno,
                            "snippet": "hatch=...",
                            "message": "Avoid hatched bar patterns; use solid luminance-separated fills or paired dot/dumbbell encodings.",
                        }
                    )

        # 2. `grid()` missing explicit `axis=` (unless turning grid off via `grid(False)` / `visible=False`,
        #    calling on a single-axis `ax.xaxis.grid(...)` / `ax.yaxis.grid(...)` / `ax.zaxis.grid(...)` object,
        #    or passing explicit single-axis 3rd positional arg `ax.grid(True, 'major', 'y')`)
        if func_name == "grid":
            turning_off = False
            if node.args:
                arg0_vals = _eval_ast_expr(node.args[0], env)
                if arg0_vals and all(v is False for v in arg0_vals):
                    turning_off = True
            for kw in node.keywords:
                if kw.arg in {"visible", "b"}:
                    kw_v = _eval_ast_expr(kw.value, env)
                    if kw_v and all(v is False for v in kw_v):
                        turning_off = True
            on_single_axis_obj = (
                isinstance(node.func, ast.Attribute) and _single_axis_kind(node.func.value, env) is not None
            )
            has_pos_single_axis = False
            if len(node.args) >= 3:
                pos_axis_vals = _eval_ast_expr(node.args[2], env)
                has_pos_single_axis = (
                    (bool(pos_axis_vals) and all(v in {"x", "y", "z"} for v in pos_axis_vals))
                    or (not pos_axis_vals and not isinstance(node.args[2], ast.Constant))
                )
            has_axis_kw = False
            for kw in node.keywords:
                if kw.arg == "axis":
                    kw_axis_vals = _eval_ast_expr(kw.value, env)
                    if (bool(kw_axis_vals) and all(v in {"x", "y", "z"} for v in kw_axis_vals)) or (
                        not kw_axis_vals and not isinstance(kw.value, ast.Constant)
                    ):
                        has_axis_kw = True
            if not turning_off and not on_single_axis_obj and not has_pos_single_axis and not has_axis_kw:
                self.issues.append(
                    {
                        "severity": "FAIL",
                        "rule": "grid_missing_explicit_axis",
                        "file": self.file_rel,
                        "line": lineno,
                        "snippet": "grid()",
                        "message": "Specify explicit 'axis=\"y\"' or 'axis=\"x\"' (or 'ax.yaxis.grid(True)' / 'grid(False)') instead of enabling default dual-axis gridlines.",
                    }
                )

        # 3. Visible text calls
        plot_artist_calls = {"bar", "barh", "plot", "scatter", "contourf", "fill_between", "errorbar", "axhline", "axvline"}
        if func_name in _VISIBLE_PLOT_FUNCS or func_name in plot_artist_calls:
            self.checked_calls += 1
            if func_name in _VISIBLE_PLOT_FUNCS:
                # For text(x, y, s) / figtext(x, y, s), string is 3rd positional arg or keyword `s`;
                # for annotate(text, ...), 1st arg; for set_title/set_label/..., 1st arg.
                if func_name in {"text", "figtext"}:
                    if len(node.args) >= 3:
                        self._audit_visible_expr(node.args[2], lineno, env)
                elif node.args:
                    self._audit_visible_expr(node.args[0], lineno, env)
            for kw in node.keywords:
                if kw.arg in {"label", "title", "xlabel", "ylabel", "s", "text"}:
                    self._audit_visible_expr(kw.value, lineno, env)


def audit_plot_py(
    path: Path,
    file_rel: str,
    scope: str,
    banned_plot_labels: list[str],
) -> tuple[list[dict[str, object]], dict[str, object]]:
    src = path.read_text(encoding="utf-8", errors="replace")
    try:
        tree = ast.parse(src, filename=str(path))
    except SyntaxError as exc:
        return [
            {
                "severity": "FAIL",
                "rule": "python_syntax_error",
                "file": file_rel,
                "line": exc.lineno or 1,
                "snippet": (exc.text or "").strip()[:60],
                "message": f"Python syntax error prevents AST inspection: {exc.msg}",
            }
        ], {"file": file_rel, "checked_plot_calls": 0}
    auditor = _PlotASTAuditor(file_rel, scope, banned_plot_labels)
    auditor.walk_block(tree.body, {})

    # Deduplicate identical (rule, line, snippet) entries
    deduped: list[dict[str, object]] = []
    seen: set[tuple[object, object, object]] = set()
    for iss in auditor.issues:
        key = (iss["rule"], iss["line"], iss["snippet"])
        if key not in seen:
            seen.add(key)
            deduped.append(iss)
    return deduped, {"file": file_rel, "checked_plot_calls": auditor.checked_calls}


# ---------------------------------------------------------------------------
# Pure-Stdlib OOXML `.pptx` (& Markdown Slide Script) Engine (`ppt_zh`)
# ---------------------------------------------------------------------------

_OOXML_NS = {
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
}
_VECTOR_MEDIA_EXTS = frozenset({".emf", ".wmf", ".svg", ".eps", ".pdf"})


def read_bitmap_dimensions(data: bytes) -> tuple[int, int] | None:
    """Read pixel `(width, height)` from PNG, JPEG, GIF, BMP, or WebP bytes using pure stdlib `struct`."""
    if len(data) >= 24 and data[:8] == b"\x89PNG\r\n\x1a\n" and data[12:16] == b"IHDR":
        w, h = struct.unpack(">II", data[16:24])
        return (w, h) if (w > 0 and h > 0) else None

    if len(data) >= 10 and data[:6] in {b"GIF87a", b"GIF89a"}:
        w, h = struct.unpack("<HH", data[6:10])
        return (w, h) if (w > 0 and h > 0) else None

    if len(data) >= 26 and data[:2] == b"BM":
        dib_size = struct.unpack("<I", data[14:18])[0]
        if dib_size == 12:
            w, h = struct.unpack("<HH", data[18:22])
            return (w, h) if (w > 0 and h > 0) else None
        if dib_size >= 40:
            w, h_signed = struct.unpack("<ii", data[18:26])
            h = abs(h_signed)
            return (w, h) if (w > 0 and h > 0) else None

    if len(data) >= 30 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        chunk = data[12:16]
        if chunk == b"VP8 " and data[23:26] == b"\x9d\x01\x2a":
            w_raw, h_raw = struct.unpack("<HH", data[26:30])
            w, h = w_raw & 0x3FFF, h_raw & 0x3FFF
            return (w, h) if (w > 0 and h > 0) else None
        if chunk == b"VP8L" and data[20] == 0x2F:
            bits = struct.unpack("<I", data[21:25])[0]
            w = (bits & 0x3FFF) + 1
            h = ((bits >> 14) & 0x3FFF) + 1
            return (w, h) if (w > 0 and h > 0) else None
        if chunk == b"VP8X":
            w = int.from_bytes(data[24:27], "little") + 1
            h = int.from_bytes(data[27:30], "little") + 1
            return (w, h) if (w > 0 and h > 0) else None

    if len(data) >= 4 and data[:2] == b"\xff\xd8":
        pos = 2
        n = len(data)
        sof_markers = {
            0xC0, 0xC1, 0xC2, 0xC3,
            0xC5, 0xC6, 0xC7,
            0xC9, 0xCA, 0xCB,
            0xCD, 0xCE, 0xCF,
        }
        while pos < n - 1:
            if data[pos] != 0xFF:
                pos += 1
                continue
            while pos < n and data[pos] == 0xFF:
                pos += 1
            if pos >= n:
                break
            marker = data[pos]
            pos += 1
            if marker in {0xD8, 0xD9, 0x01} or 0xD0 <= marker <= 0xD7:
                continue
            if pos + 2 > n:
                break
            seg_len = struct.unpack(">H", data[pos : pos + 2])[0]
            if seg_len < 2 or pos + seg_len > n:
                break
            if marker in sof_markers and seg_len >= 7:
                h, w = struct.unpack(">HH", data[pos + 3 : pos + 7])
                return (w, h) if (w > 0 and h > 0) else None
            pos += seg_len
    return None


def _resolve_zip_rel_target(base_part: str, rel_target: str) -> str:
    if rel_target.startswith("/"):
        return rel_target.lstrip("/")
    base_dir = posixpath.dirname(base_part)
    return posixpath.normpath(posixpath.join(base_dir, rel_target))


def _load_ooxml_rels(zf: zipfile.ZipFile, part_path: str) -> dict[str, tuple[str, str]]:
    rels_path = posixpath.join(posixpath.dirname(part_path), "_rels", posixpath.basename(part_path) + ".rels")
    if rels_path not in zf.namelist():
        return {}
    root = ET.fromstring(zf.read(rels_path))
    out: dict[str, tuple[str, str]] = {}
    for rel in root.findall("rel:Relationship", _OOXML_NS):
        if rel.attrib.get("TargetMode", "").lower() == "external":
            continue
        rid = rel.attrib.get("Id", "")
        rtype = rel.attrib.get("Type", "")
        rtarget = rel.attrib.get("Target", "")
        if rid and rtarget:
            out[rid] = (rtype, _resolve_zip_rel_target(part_path, rtarget))
    return out


_SLIDE_LEADING_ORDINAL_RE = re.compile(
    r"^\s*(?:[-*+•]\s*)?(?:"
    r"第\s*\d+\s*[章节页部分项步条]\s*"
    r"|(?:Slide|Part|Section)\s+\d+\b[:：.\s-]*"
    r"|(?:\d+\.)+\d+\s+(?![A-Za-z%°℃µμ]|(?:倍|次|个|项|路|轮|组|台|卡|核)\b)"
    r"|(?:\d+\.)+\s+"
    r"|\d+[.、)]\s+"
    r"|[（(]\d+[）)]\s*"
    r")",
    flags=re.IGNORECASE,
)


def _audit_ppt_text_block(
    *,
    text: str,
    is_title: bool,
    is_notes: bool,
    is_table_cell: bool = False,
    slide_no: int,
    line_no: int | None = None,
    file_rel: str,
    scope: str,
    automaton: CompiledTermAutomaton,
) -> tuple[list[dict[str, object]], int, int]:
    """Audit a single slide title, visible body paragraph, table cell, or speaker-notes paragraph."""
    issues: list[dict[str, object]] = []
    enforce_pack = scope != "global"
    report_line = line_no if line_no is not None else slide_no
    pval_count = len(_PPT_PVAL_RE.findall(text)) if not is_notes else 0

    sanitized_text = sanitize_inline_markdown(text)
    if not is_notes and not is_table_cell:
        stripped_for_nums = _SLIDE_LEADING_ORDINAL_RE.sub("", sanitized_text)
        item_sents = _split_prose_sentences(re.sub(r"\*\*|`", "", stripped_for_nums), "ppt_zh")
        num_count = max((_count_metric_numbers(s) for s in item_sents), default=0)
    else:
        num_count = 0

    if is_title and _PPT_PVAL_RE.search(text):
        issues.append(
            {
                "severity": "FAIL",
                "rule": "slide_title_embedded_pvalue",
                "file": file_rel,
                "line": report_line,
                "snippet": text[:60],
                "message": f"Slide {slide_no} takeaway title embeds a p-value; keep titles purely mechanistic/conclusive and place test stats in callouts or notes.",
            }
        )

    if not is_notes:
        for m_pct in _PPT_TWO_DEC_PCT_RE.finditer(sanitized_text):
            issues.append(
                {
                    "severity": "FAIL",
                    "rule": "slide_percentage_overprecision",
                    "file": file_rel,
                    "line": report_line,
                    "snippet": m_pct.group(0),
                    "message": f"Slide {slide_no} visible text reports >=2-decimal percentage '{m_pct.group(0)}'; round slide percentages to integer or 1 decimal place.",
                }
            )

    issues.extend(check_universal_invariants(sanitized_text, report_line, file_rel))

    for pat, msg in _REDUP_ZH_PATTERNS:
        for m_rd in pat.finditer(sanitized_text):
            issues.append(
                {
                    "severity": "FAIL",
                    "rule": "synonymous_reduplication",
                    "file": file_rel,
                    "line": report_line,
                    "snippet": m_rd.group(0),
                    "message": f"Slide {slide_no}: {msg}",
                }
            )

    if enforce_pack:
        for m_fc in _ZH_FOUR_DIGIT_COMMA_RE.finditer(sanitized_text):
            issues.append(
                {
                    "severity": "FAIL",
                    "rule": "chinese_four_digit_thousands_comma",
                    "file": file_rel,
                    "line": report_line,
                    "snippet": m_fc.group(0),
                    "message": f"Slide {slide_no} four-digit quantity '{m_fc.group(0)}' uses an English thousands comma in Chinese prose (per GB/T 15835, omit comma on 4-digit numbers).",
                }
            )
        masked_text = automaton.mask_protected(text)
        for m_wj in _WORKSHOP_TAG_RE.finditer(masked_text):
            issues.append(
                {
                    "severity": "FAIL",
                    "rule": "workshop_jargon_leak",
                    "file": file_rel,
                    "line": report_line,
                    "snippet": m_wj.group(0),
                    "message": f"Slide {slide_no} leaks internal workshop shorthand '{m_wj.group(0)}'.",
                }
            )
        for bad, replacement in automaton.scan_banned(sanitized_text):
            issues.append(
                {
                    "severity": "FAIL",
                    "rule": "banned_domain_calque",
                    "file": file_rel,
                    "line": report_line,
                    "snippet": bad,
                    "message": f"Slide {slide_no} uses disallowed calque/buzzword '{bad}'; prefer '{replacement}'.",
                }
            )
        masked_sanitized = automaton.mask_protected(sanitized_text)
        for m_oc in _OVERCLAIM_RE.finditer(masked_sanitized):
            issues.append(
                {
                    "severity": "FAIL",
                    "rule": "pseudo_certainty_overclaim",
                    "file": file_rel,
                    "line": report_line,
                    "snippet": m_oc.group(0),
                    "message": f"Slide {slide_no} contains uncalibrated overclaim '{m_oc.group(0)}'.",
                }
            )
        for m_ph in _POST_HOC_ROUNDING_RE.finditer(sanitized_text):
            issues.append(
                {
                    "severity": "FAIL",
                    "rule": "post_hoc_gate_rounding",
                    "file": file_rel,
                    "line": report_line,
                    "snippet": m_ph.group(0),
                    "message": f"Slide {slide_no} rounds up sub-threshold metrics post hoc to pass a pre-frozen quality gate.",
                }
            )
        for m_ct in _PPT_COURTESY_RE.finditer(text):
            issues.append(
                {
                    "severity": "FAIL",
                    "rule": "slide_stage_courtesy_cliche",
                    "file": file_rel,
                    "line": report_line,
                    "snippet": m_ct.group(0),
                    "message": f"Slide {slide_no} contains theatrical stage courtesy cliché '{m_ct.group(0)}'.",
                }
            )
        for m_va in _PPT_VENUE_APC_RE.finditer(text):
            issues.append(
                {
                    "severity": "FAIL",
                    "rule": "slide_venue_or_apc_leak",
                    "file": file_rel,
                    "line": report_line,
                    "snippet": m_va.group(0),
                    "message": f"Slide {slide_no} leaks target submission venue or APC ('{m_va.group(0)}').",
                }
            )
        for m_sr in _PPT_SLIDE_CALLOUT_WARN_RE.finditer(sanitized_text):
            tok = (m_sr.group(1) or m_sr.group(2) or m_sr.group(0)).strip()
            ptok = re.search(r"P\d+", tok)
            if ptok and ptok.group(0) in _EXEMPT_QUANTILES:
                continue
            issues.append(
                {
                    "severity": "WARN",
                    "rule": "inline_slide_ref_leak",
                    "file": file_rel,
                    "line": report_line,
                    "snippet": m_sr.group(0),
                    "message": f"Slide {slide_no} uses hardcoded oral slide callout '{m_sr.group(0)}' (advisory: verify numbering if slides are reordered).",
                }
            )
        for m_sp in _CROSS_CHAPTER_SPOILER_RE.finditer(sanitized_text):
            issues.append(
                {
                    "severity": "FAIL",
                    "rule": "cross_chapter_spoiler_leak",
                    "file": file_rel,
                    "line": report_line,
                    "snippet": m_sp.group(0),
                    "message": f"Slide {slide_no} prematurely spoils conclusions from a subsequent chapter.",
                }
            )

    return issues, pval_count, num_count


def audit_pptx_archive(
    path: Path,
    file_rel: str,
    scope: str,
    automaton: CompiledTermAutomaton,
    rhythm_cfg: dict[str, object] | None = None,
    check_split_fonts: bool = False,
) -> tuple[list[dict[str, object]], dict[str, object]]:
    issues: list[dict[str, object]] = []
    slides_audited = 0
    cfg_map = rhythm_cfg or {}
    max_slide_nums = int(cfg_map.get("max_numbers_per_slide_sentence", cfg_map.get("max_numbers_per_slide", 6)))

    try:
        zf_ctx = zipfile.ZipFile(path, "r")
    except (zipfile.BadZipFile, OSError) as exc:
        return [
            {
                "severity": "FAIL",
                "rule": "invalid_pptx_archive",
                "file": file_rel,
                "line": 0,
                "snippet": path.name,
                "message": f"Cannot open .pptx archive: {exc}",
            }
        ], {"file": file_rel, "slides_audited": 0}

    try:
        with zf_ctx as zf:
            names = set(zf.namelist())
            if "ppt/presentation.xml" not in names:
                raise ValueError(f"Invalid .pptx archive (missing ppt/presentation.xml): {path}")

            pres_rels = _load_ooxml_rels(zf, "ppt/presentation.xml")
            pres_root = ET.fromstring(zf.read("ppt/presentation.xml"))
            slide_parts: list[str] = []
            for sld_id in pres_root.findall(".//p:sldIdLst/p:sldId", _OOXML_NS):
                rid = sld_id.attrib.get(f"{{{_OOXML_NS['r']}}}id", "")
                if rid in pres_rels:
                    slide_parts.append(pres_rels[rid][1])

            if not slide_parts:
                slide_parts = sorted(n for n in names if re.match(r"^ppt/slides/slide\d+\.xml$", n))

            for slide_no, slide_part in enumerate(slide_parts, start=1):
                if slide_part not in names:
                    continue
                slides_audited += 1
                slide_rels = _load_ooxml_rels(zf, slide_part)
                sroot = ET.fromstring(zf.read(slide_part))
                visible_pvals = 0
                visible_nums = 0

                def _inspect_tx_container(
                    container: ET.Element,
                    *,
                    is_title: bool,
                    is_table_cell: bool = False,
                ) -> tuple[int, int]:
                    pvals_here = 0
                    max_nums_here = 0
                    for t_elem in container.findall(".//a:t", _OOXML_NS):
                        t_val = t_elem.text or ""
                        if "\n" in t_val or "\r" in t_val or "`" in t_val:
                            issues.append(
                                {
                                    "severity": "FAIL",
                                    "rule": "slide_raw_newline_or_backtick",
                                    "file": file_rel,
                                    "line": slide_no,
                                    "snippet": repr(t_val[:40]),
                                    "message": f"Slide {slide_no} <a:t> run contains raw newline or unrendered Markdown backtick.",
                                }
                            )

                    if check_split_fonts:
                        for r_elem in container.findall(".//a:r", _OOXML_NS):
                            t_elem = r_elem.find("./a:t", _OOXML_NS)
                            t_val = (t_elem.text or "") if t_elem is not None else ""
                            if _CJK_RE.search(t_val) and re.search(r"[A-Za-z]", t_val):
                                rpr = r_elem.find("./a:rPr", _OOXML_NS)
                                has_latin = rpr is not None and rpr.find("./a:latin", _OOXML_NS) is not None
                                has_ea = rpr is not None and rpr.find("./a:ea", _OOXML_NS) is not None
                                if not (has_latin and has_ea):
                                    issues.append(
                                        {
                                            "severity": "FAIL",
                                            "rule": "slide_unsplit_cjk_latin_run",
                                            "file": file_rel,
                                            "line": slide_no,
                                            "snippet": t_val[:40],
                                            "message": f"Slide {slide_no} mixes CJK and Latin text in one <a:r> without explicit <a:latin> + <a:ea> font pairing.",
                                        }
                                    )

                    for p_elem in container.findall(".//a:p", _OOXML_NS):
                        p_text = "".join((t.text or "") for t in p_elem.findall(".//a:t", _OOXML_NS)).strip()
                        if not p_text:
                            continue
                        blk_issues, pcnt, ncnt = _audit_ppt_text_block(
                            text=p_text,
                            is_title=is_title,
                            is_notes=False,
                            is_table_cell=is_table_cell,
                            slide_no=slide_no,
                            file_rel=file_rel,
                            scope=scope,
                            automaton=automaton,
                        )
                        issues.extend(blk_issues)
                        pvals_here += pcnt
                        if ncnt > max_nums_here:
                            max_nums_here = ncnt
                    return pvals_here, max_nums_here

                # 1. Shapes & `<p:graphicFrame>` table cells (`<a:tbl>//<a:tc>`) visible `<a:t>` inspection
                for sp in sroot.findall(".//p:sp", _OOXML_NS):
                    ph = sp.find("./p:nvSpPr/p:nvPr/p:ph", _OOXML_NS)
                    ph_type = ph.attrib.get("type", "") if ph is not None else ""
                    if ph_type in {"sldNum", "dt", "ftr"}:
                        continue

                    cnv = sp.find("./p:nvSpPr/p:cNvPr", _OOXML_NS)
                    sp_name = cnv.attrib.get("name", "") if cnv is not None else ""
                    alt_descr = cnv.attrib.get("descr", "") if cnv is not None else ""
                    is_title = ph_type in {"title", "ctrTitle"} or sp_name.lower().startswith(("title", "标题"))

                    if alt_descr and scope != "global":
                        for m_wj in _WORKSHOP_TAG_RE.finditer(automaton.mask_protected(alt_descr)):
                            issues.append(
                                {
                                    "severity": "FAIL",
                                    "rule": "workshop_jargon_leak",
                                    "file": file_rel,
                                    "line": slide_no,
                                    "snippet": m_wj.group(0),
                                    "message": f"Slide {slide_no} shape alt-text leaks workshop shorthand '{m_wj.group(0)}'.",
                                }
                            )
                    sp_pvals, sp_max_nums = _inspect_tx_container(sp, is_title=is_title)
                    visible_pvals += sp_pvals
                    if sp_max_nums > visible_nums:
                        visible_nums = sp_max_nums

                for tc in sroot.findall(".//p:graphicFrame//a:tbl//a:tc", _OOXML_NS):
                    tc_pvals, _ = _inspect_tx_container(tc, is_title=False, is_table_cell=True)
                    visible_pvals += tc_pvals

                if visible_pvals > 2:
                    issues.append(
                        {
                            "severity": "FAIL",
                            "rule": "slide_excessive_pvalues",
                            "file": file_rel,
                            "line": slide_no,
                            "snippet": f"p-values={visible_pvals}",
                            "message": f"Slide {slide_no} displays {visible_pvals} p-values on screen (cap: 2); move secondary statistics to speaker notes or backup slides.",
                        }
                    )
                if scope != "global" and visible_nums > max_slide_nums:
                    issues.append(
                        {
                            "severity": "WARN",
                            "rule": "excessive_number_density",
                            "file": file_rel,
                            "line": slide_no,
                            "snippet": f"max_sentence_numbers={visible_nums}",
                            "message": (
                                f"Slide {slide_no} single sentence/bullet packs {visible_nums} core numeric tokens "
                                f"(per-sentence cap: {max_slide_nums}); split dense clauses or move breakdowns to tables/notes."
                            ),
                        }
                    )

                # 2. `<p:pic>` bitmap aspect-ratio inspection with `<a:srcRect>` crop calibration
                # and recursive `<p:grpSp>` (`ext` / `chExt`) transform scaling (> 0.2% -> FAIL)
                def _walk_pics(parent: ET.Element, scale_x: float, scale_y: float) -> None:
                    for child in list(parent):
                        if child.tag == f"{{{_OOXML_NS['p']}}}grpSp":
                            next_sx, next_sy = scale_x, scale_y
                            g_xfrm = child.find("./p:grpSpPr/a:xfrm", _OOXML_NS)
                            if g_xfrm is not None:
                                g_ext = g_xfrm.find("./a:ext", _OOXML_NS)
                                g_chext = g_xfrm.find("./a:chExt", _OOXML_NS)
                                if g_ext is not None and g_chext is not None:
                                    gx = int(g_ext.attrib.get("cx", "0"))
                                    gy = int(g_ext.attrib.get("cy", "0"))
                                    cx_ch = int(g_chext.attrib.get("cx", "0"))
                                    cy_ch = int(g_chext.attrib.get("cy", "0"))
                                    if gx > 0 and cx_ch > 0:
                                        next_sx *= gx / cx_ch
                                    if gy > 0 and cy_ch > 0:
                                        next_sy *= gy / cy_ch
                            _walk_pics(child, next_sx, next_sy)
                        elif child.tag == f"{{{_OOXML_NS['p']}}}pic":
                            pic_cnv = child.find("./p:nvPicPr/p:cNvPr", _OOXML_NS)
                            pic_alt = pic_cnv.attrib.get("descr", "") if pic_cnv is not None else ""
                            if pic_alt and scope != "global":
                                for m_wj in _WORKSHOP_TAG_RE.finditer(automaton.mask_protected(pic_alt)):
                                    issues.append(
                                        {
                                            "severity": "FAIL",
                                            "rule": "workshop_jargon_leak",
                                            "file": file_rel,
                                            "line": slide_no,
                                            "snippet": m_wj.group(0),
                                            "message": f"Slide {slide_no} picture alt-text leaks workshop shorthand '{m_wj.group(0)}'.",
                                        }
                                    )

                            blip = child.find("./p:blipFill/a:blip", _OOXML_NS)
                            ext = child.find("./p:spPr/a:xfrm/a:ext", _OOXML_NS)
                            if blip is None or ext is None:
                                continue
                            rid = blip.attrib.get(f"{{{_OOXML_NS['r']}}}embed", "")
                            if rid not in slide_rels:
                                continue
                            media_part = slide_rels[rid][1]
                            media_ext = posixpath.splitext(media_part)[1].lower()
                            if media_ext in _VECTOR_MEDIA_EXTS or media_part not in names:
                                continue

                            dims = read_bitmap_dimensions(zf.read(media_part))
                            if dims is None:
                                continue
                            img_w, img_h = dims
                            cx = int(ext.attrib.get("cx", "0")) * scale_x
                            cy = int(ext.attrib.get("cy", "0")) * scale_y
                            if cx <= 0 or cy <= 0:
                                continue

                            src_rect = child.find("./p:blipFill/a:srcRect", _OOXML_NS)
                            l_crop = int(src_rect.attrib.get("l", "0")) if src_rect is not None else 0
                            r_crop = int(src_rect.attrib.get("r", "0")) if src_rect is not None else 0
                            t_crop = int(src_rect.attrib.get("t", "0")) if src_rect is not None else 0
                            b_crop = int(src_rect.attrib.get("b", "0")) if src_rect is not None else 0

                            crop_w_frac = (100000 - l_crop - r_crop) / 100000.0
                            crop_h_frac = (100000 - t_crop - b_crop) / 100000.0
                            if crop_w_frac <= 0 or crop_h_frac <= 0:
                                continue

                            src_aspect = (img_w * crop_w_frac) / (img_h * crop_h_frac)
                            dst_aspect = cx / cy
                            rel_distortion = abs(dst_aspect - src_aspect) / src_aspect
                            if rel_distortion > 0.002:
                                issues.append(
                                    {
                                        "severity": "FAIL",
                                        "rule": "slide_bitmap_aspect_ratio_distortion",
                                        "file": file_rel,
                                        "line": slide_no,
                                        "snippet": f"{posixpath.basename(media_part)} ({rel_distortion * 100:.2f}% stretch)",
                                        "message": (
                                            f"Slide {slide_no} bitmap '{posixpath.basename(media_part)}' aspect ratio is distorted by "
                                            f"{rel_distortion * 100:.2f}% (> 0.2% cap after <a:srcRect> crop calibration)."
                                        ),
                                    }
                                )

                sp_tree = sroot.find("./p:cSld/p:spTree", _OOXML_NS)
                _walk_pics(sp_tree if sp_tree is not None else sroot, 1.0, 1.0)

                # 3. Speaker notes (`notesSlide`) filtering out `sldNum` / `sldImg`
                for rtype, rtarget in slide_rels.values():
                    if rtype.endswith("/notesSlide") and rtarget in names:
                        nroot = ET.fromstring(zf.read(rtarget))
                        for sp in nroot.findall(".//p:sp", _OOXML_NS):
                            ph = sp.find("./p:nvSpPr/p:nvPr/p:ph", _OOXML_NS)
                            ph_type = ph.attrib.get("type", "") if ph is not None else ""
                            if ph_type in {"sldNum", "sldImg", "hdr", "ftr", "dt"}:
                                continue
                            for p_elem in sp.findall(".//a:p", _OOXML_NS):
                                n_text = "".join((t.text or "") for t in p_elem.findall(".//a:t", _OOXML_NS)).strip()
                                if not n_text:
                                    continue
                                n_issues, _, _ = _audit_ppt_text_block(
                                    text=n_text,
                                    is_title=False,
                                    is_notes=True,
                                    slide_no=slide_no,
                                    file_rel=file_rel,
                                    scope=scope,
                                    automaton=automaton,
                                )
                                issues.extend(n_issues)
    except (ET.ParseError, KeyError, ValueError, zipfile.BadZipFile) as exc:
        return [
            {
                "severity": "FAIL",
                "rule": "invalid_pptx_archive",
                "file": file_rel,
                "line": 0,
                "snippet": path.name,
                "message": f"Malformed OOXML .pptx archive: {exc}",
            }
        ], {"file": file_rel, "slides_audited": slides_audited}

    return issues, {"file": file_rel, "slides_audited": slides_audited}


def _detect_yaml_frontmatter_end_line(lines: list[str]) -> int:
    """Return 1-based line number of closing `---` if `lines` begins with a YAML frontmatter block, else 0."""
    first_idx = -1
    for idx0, rl in enumerate(lines):
        if rl.lstrip("\ufeff").strip():
            first_idx = idx0
            break
    if first_idx < 0 or lines[first_idx].lstrip("\ufeff").strip() != "---":
        return 0

    yaml_keys: set[str] = set()
    for j in range(first_idx + 1, len(lines)):
        fl = lines[j]
        fs = fl.strip()
        if not fs:
            continue
        if fs in {"---", "..."}:
            if not yaml_keys:
                return 0
            after_lines = [l.strip() for l in lines[j + 1 :] if l.strip()]
            if yaml_keys <= {"title", "notes", "note"}:
                if "notes" in yaml_keys or "note" in yaml_keys or not after_lines:
                    return 0
                if any(re.match(r"^(?:title|notes?)\s*:", al, re.I) for al in after_lines[:4]):
                    return 0
            return j + 1
        if fl.startswith((" ", "\t")) and yaml_keys:
            continue
        if yaml_keys and re.match(r"^-\s+\S", fs):
            continue
        if fs.startswith("#"):
            if yaml_keys and not re.match(r"^#{1,6}\s+.*[\u4e00-\u9fff]", fs):
                continue
            return 0
        m_yk = re.match(r"^([a-z_][a-z0-9_-]*)\s*:", fs)
        if m_yk:
            yaml_keys.add(m_yk.group(1))
            continue
        return 0
    return 0


_PPT_MD_NOTES_HEADING_RE = re.compile(
    r"^#{1,6}\s*\*{0,2}\s*(?:演讲备注|讲稿备注|备注|Speaker\s+Notes?|Notes?)\s*\*{0,2}\s*[：:]?\s*$",
    flags=re.IGNORECASE,
)
_PPT_MD_NOTES_INLINE_RE = re.compile(
    r"^(?:>\s*)?(?:[-*+•]\s*)?\*{0,2}(?:演讲备注|讲稿备注|备注|Speaker\s+Notes?|Notes?)\*{0,2}\s*[：:]\s*\*{0,2}\s*(.*)$",
    flags=re.IGNORECASE,
)
_PPT_MD_TITLE_INLINE_RE = re.compile(
    r"^(?:[-*+•]\s*)?\*{0,2}(?:幻灯片标题|标题|Slide\s+Title|Title)\*{0,2}\s*[：:]\s*\*{0,2}\s*(.*)$",
    flags=re.IGNORECASE,
)


def audit_ppt_markdown_script(
    path: Path,
    file_rel: str,
    scope: str,
    automaton: CompiledTermAutomaton,
    rhythm_cfg: dict[str, object] | None = None,
) -> tuple[list[dict[str, object]], dict[str, object]]:
    """Audit a Markdown slide outline (`# Title` / `标题：` + body + `备注：` / `Notes:`) under `ppt_zh`."""
    raw = path.read_text(encoding="utf-8", errors="replace")
    raw_lines = raw.splitlines()
    frontmatter_end_line = _detect_yaml_frontmatter_end_line(raw_lines)
    issues: list[dict[str, object]] = []
    cfg_map = rhythm_cfg or {}
    max_slide_nums = int(cfg_map.get("max_numbers_per_slide_sentence", cfg_map.get("max_numbers_per_slide", 6)))
    slide_no = 1
    slide_start_line = frontmatter_end_line + 1
    has_slide_content = False
    has_slide_title = False
    visible_pvals = 0
    visible_nums = 0
    in_notes_section = False
    in_code_fence = False
    in_html_comment = False

    def _flush_slide_aggregates() -> None:
        if visible_pvals > 2:
            issues.append(
                {
                    "severity": "FAIL",
                    "rule": "slide_excessive_pvalues",
                    "file": file_rel,
                    "line": slide_start_line,
                    "snippet": f"p-values={visible_pvals}",
                    "message": f"Slide {slide_no} displays {visible_pvals} p-values on screen (cap: 2).",
                }
            )
        if scope != "global" and visible_nums > max_slide_nums:
            issues.append(
                {
                    "severity": "WARN",
                    "rule": "excessive_number_density",
                    "file": file_rel,
                    "line": slide_start_line,
                    "snippet": f"max_sentence_numbers={visible_nums}",
                    "message": (
                        f"Slide {slide_no} single sentence/bullet packs {visible_nums} core numeric tokens "
                        f"(per-sentence cap: {max_slide_nums}); split dense clauses or move breakdowns to tables/notes."
                    ),
                }
            )

    def _advance_to_next_slide(next_start_line: int) -> None:
        nonlocal slide_no, slide_start_line, has_slide_content, has_slide_title, visible_pvals, visible_nums, in_notes_section
        _flush_slide_aggregates()
        slide_no += 1
        slide_start_line = next_start_line
        has_slide_content = False
        has_slide_title = False
        visible_pvals = 0
        visible_nums = 0
        in_notes_section = False

    for idx, raw_line in enumerate(raw_lines, start=1):
        if idx <= frontmatter_end_line:
            continue
        s_fence = raw_line.strip()
        if s_fence.startswith(("```", "~~~")):
            in_code_fence = not in_code_fence
            continue
        if in_code_fence:
            continue

        line = raw_line
        if in_html_comment:
            if "-->" in line:
                line = line.split("-->", 1)[1]
                in_html_comment = False
            else:
                continue
        while "<!--" in line:
            pre, post = line.split("<!--", 1)
            if "-->" in post:
                line = pre + post.split("-->", 1)[1]
            else:
                line = pre
                in_html_comment = True
                break

        s = line.strip()
        if not s:
            continue
        if _TABLE_SEP_RE.match(s):
            continue
        if s == "---":
            if has_slide_content:
                _advance_to_next_slide(idx + 1)
            continue

        if _PPT_MD_NOTES_HEADING_RE.match(s):
            if not has_slide_content:
                slide_start_line = idx
                has_slide_content = True
            in_notes_section = True
            continue

        m_h1 = re.match(r"^#\s+(.+)$", s)
        m_subh = re.match(r"^#{2,6}\s+(.+)$", s) if m_h1 is None else None
        m_title_lbl = _PPT_MD_TITLE_INLINE_RE.match(s) if (m_h1 is None and m_subh is None) else None
        m_notes_lbl = (
            _PPT_MD_NOTES_INLINE_RE.match(s)
            if (m_h1 is None and m_subh is None and m_title_lbl is None)
            else None
        )

        if (m_h1 is not None or m_title_lbl is not None) and has_slide_title:
            _advance_to_next_slide(idx)

        if not has_slide_content:
            slide_start_line = idx
            has_slide_content = True

        is_title = False
        is_notes = in_notes_section
        content = s
        if m_h1 is not None:
            has_slide_title = True
            is_title = True
            is_notes = False
            in_notes_section = False
            content = m_h1.group(1).strip()
        elif m_subh is not None:
            has_slide_title = True
            is_title = True
            is_notes = False
            in_notes_section = False
            content = m_subh.group(1).strip()
        elif m_title_lbl is not None:
            has_slide_title = True
            is_title = True
            is_notes = False
            in_notes_section = False
            content = m_title_lbl.group(1).strip()
        elif m_notes_lbl is not None:
            is_notes = True
            in_notes_section = True
            content = m_notes_lbl.group(1).strip()
            if not content:
                continue

        is_md_table_row = s.startswith("|") and s.endswith("|")
        blk_issues, pcnt, ncnt = _audit_ppt_text_block(
            text=content,
            is_title=is_title,
            is_notes=is_notes,
            is_table_cell=is_md_table_row,
            slide_no=slide_no,
            line_no=idx,
            file_rel=file_rel,
            scope=scope,
            automaton=automaton,
        )
        issues.extend(blk_issues)
        visible_pvals += pcnt
        if ncnt > visible_nums:
            visible_nums = ncnt

    _flush_slide_aggregates()
    has_post_frontmatter_text = any(l.strip() for l in raw_lines[frontmatter_end_line:])
    slides_audited = 0 if not has_post_frontmatter_text else (slide_no if has_slide_content else max(0, slide_no - 1))
    return issues, {"file": file_rel, "slides_audited": slides_audited}


def collect_target_files(target: Path, profile: str) -> list[Path]:
    if target.is_file():
        return [target]
    if not target.is_dir():
        raise FileNotFoundError(f"Audit target not found: {target}")

    if profile == "plot_py":
        want_exts = {".py"}
    elif profile == "manuscript_en_tex":
        want_exts = {".tex"}
    elif profile == "ppt_zh":
        want_exts = {".pptx", ".md"}
    else:
        want_exts = {".md"}

    skip_names = (
        SKIP_LEDGER_NAMES - {"README.md", "README_ZH.md"}
        if profile in {"showcase_zh", "resume_brief"}
        else SKIP_LEDGER_NAMES
    )
    collected: list[Path] = []
    for p in sorted(target.rglob("*")):
        if not p.is_file():
            continue
        if set(p.relative_to(target).parts) & SKIP_DIRS:
            continue
        if p.name in skip_names or p.name.startswith(("compute_", "step", "test_")):
            continue
        if p.suffix.lower() in want_exts:
            collected.append(p)
    return collected


def main() -> int:
    parser = argparse.ArgumentParser(description="Cross-disciplinary manuscript, showcase, figure-AST & PPTX hygiene gate.")
    parser.add_argument("--profile", required=True, choices=VALID_PROFILES)
    parser.add_argument("--subprofile", default="", choices=("", "resume_brief"), help="Optional carrier sub-mode")
    parser.add_argument(
        "--scope",
        default="auto",
        help="Rule scope: auto | global | pack | project | <subscope>",
    )
    parser.add_argument("--target", required=True, help="Target manuscript/script/pptx file or directory")
    parser.add_argument("--preset", default="", help="Domain preset name, alias, or YAML/JSON path")
    parser.add_argument("--terminology", default="", help="Optional terminology_ledger.json path")
    parser.add_argument("--project-profile", default="", help="Optional explicit .research-collab/profile.yaml path")
    parser.add_argument(
        "--check-split-fonts",
        action="store_true",
        help="In ppt_zh mode, verify mixed CJK+Latin text runs explicitly declare both <a:latin> and <a:ea> fonts",
    )
    parser.add_argument("--output", required=True, help="Output JSON report path (required)")
    parser.add_argument("--strict", action="store_true", help="Exit with code 1 if any FAIL issue is found")
    args = parser.parse_args()

    target = Path(args.target)
    files = collect_target_files(target, args.profile)
    top_scope, top_preset, _ = resolve_effective_config(
        scope_arg=args.scope,
        preset_arg=args.preset,
        terminology_arg=args.terminology,
        project_profile_arg=args.project_profile,
        target=target,
        profile=args.profile,
    )

    base_dir = target if target.is_dir() else target.parent
    all_issues: list[dict[str, object]] = []
    all_metrics: list[dict[str, object]] = []
    file_scopes: list[str] = []
    file_presets: list[str] = []

    for fpath in files:
        f_scope, f_preset, f_cfg = resolve_effective_config(
            scope_arg=args.scope,
            preset_arg=args.preset,
            terminology_arg=args.terminology,
            project_profile_arg=args.project_profile,
            target=fpath,
            profile=args.profile,
        )
        file_scopes.append(f_scope)
        file_presets.append(f_preset)

        automaton = CompiledTermAutomaton(
            list(f_cfg["protected_terms"]),  # type: ignore[arg-type]
            dict(f_cfg["banned_calques_zh"]),  # type: ignore[arg-type]
        )
        banned_plot_labels = list(f_cfg["banned_plot_labels_en"])  # type: ignore[arg-type]
        rhythm_cfg = dict(f_cfg["sentence_rhythm_zh"])  # type: ignore[arg-type]

        rel = fpath.relative_to(base_dir).as_posix() if fpath != target else fpath.name
        if args.profile == "plot_py":
            iss, met = audit_plot_py(fpath, rel, f_scope, banned_plot_labels)
        elif args.profile == "ppt_zh":
            if fpath.suffix.lower() == ".pptx":
                iss, met = audit_pptx_archive(
                    fpath,
                    rel,
                    f_scope,
                    automaton,
                    rhythm_cfg=rhythm_cfg,
                    check_split_fonts=args.check_split_fonts,
                )
            else:
                iss, met = audit_ppt_markdown_script(
                    fpath,
                    rel,
                    f_scope,
                    automaton,
                    rhythm_cfg=rhythm_cfg,
                )
        else:
            eff_subprofile = args.subprofile or str(f_cfg.get("subprofile") or "")
            iss, met = audit_prose_file(
                fpath,
                rel,
                args.profile,
                eff_subprofile,
                f_scope,
                automaton,
                rhythm_cfg,
            )
        met["scope"] = f_scope
        met["preset"] = f_preset
        all_issues.extend(iss)
        all_metrics.append(met)

    unique_scopes = list(dict.fromkeys(file_scopes))
    unique_presets = list(dict.fromkeys(file_presets))
    if len(unique_scopes) == 1:
        resolved_scope = unique_scopes[0]
    elif top_scope == "pack" and any(sc != "pack" for sc in unique_scopes):
        resolved_scope = "project"
    else:
        resolved_scope = top_scope
    preset_name = (
        unique_presets[0]
        if len(unique_presets) == 1
        else ("+".join(unique_presets) if unique_presets else top_preset)
    )

    fail_count = sum(1 for i in all_issues if i["severity"] == "FAIL")
    warn_count = sum(1 for i in all_issues if i["severity"] == "WARN")
    report = {
        "profile": args.profile,
        "subprofile": args.subprofile or None,
        "scope": resolved_scope,
        "preset": preset_name,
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
        f"Audit complete ({args.profile}, scope={resolved_scope}, preset={preset_name}): "
        f"files={len(files)}, FAIL={fail_count}, WARN={warn_count}. Report written to: {out_path}"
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
