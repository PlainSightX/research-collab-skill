#!/usr/bin/env python3
"""Pre-commit & pre-release public repository hygiene scanner for research-collab-skill.

IMPORTANT PRIVACY ARCHITECTURE:
  Never hardcode maintainer usernames, advisor names, university names, or local project codenames
  inside this public file! Generic path/credential shapes are checked built-in, while personal
  maintainer patterns are loaded strictly from outside the repository:
    1. `~/.config/research-collab/private_patterns.txt` (one regex per line)
    2. `RC_PRIVATE_PATTERN` environment variable
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_EXTERNAL_PATTERNS = Path.home() / ".config" / "research-collab" / "private_patterns.txt"

SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".venv"}
FORBIDDEN_TRACKED_DIRS = {".idea", ".vscode", ".local", ".research-collab"}

BUILTIN_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("wsl_mount_path", re.compile(r"/mnt/[a-z]/(?!\.\.\.|<)[A-Za-z0-9_.-]+")),
    ("windows_user_path", re.compile(r"[A-Za-z]:\\Users\\(?!\.\.\.|<user>|user\b)[A-Za-z0-9_.-]+")),
    ("concrete_home_path", re.compile(r"/(?:home|Users)/(?!<user>|user\b|runner\b|\.\.\.)[A-Za-z0-9_.-]+/")),
    ("api_secret_key", re.compile(r"\b(?:sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{30,}|AIza[0-9A-Za-z_-]{35})\b")),
)


def load_private_patterns(ext_file: Path) -> list[tuple[str, re.Pattern[str]]]:
    loaded: list[tuple[str, re.Pattern[str]]] = []
    if ext_file.is_file():
        for idx, raw in enumerate(ext_file.read_text(encoding="utf-8").splitlines(), start=1):
            s = raw.strip()
            if not s or s.startswith("#"):
                continue
            loaded.append((f"external_private_rule_{idx}", re.compile(s, flags=re.IGNORECASE)))
    env_pat = os.environ.get("RC_PRIVATE_PATTERN", "").strip()
    if env_pat:
        loaded.append(("env_RC_PRIVATE_PATTERN", re.compile(env_pat, flags=re.IGNORECASE)))
    return loaded


def scan_repository(root: Path, ext_file: Path, require_external: bool = False) -> list[str]:
    private_pats = load_private_patterns(ext_file)
    if require_external and not private_pats:
        return [f"Missing external private pattern configuration at {ext_file}"]

    all_pats = [*BUILTIN_PATTERNS, *private_pats]
    try:
        self_rel: str | None = Path(__file__).resolve().relative_to(root).as_posix()
    except ValueError:
        self_rel = None
    violations: list[str] = []

    for p in sorted(root.rglob("*")):
        rel_parts = set(p.relative_to(root).parts)
        if rel_parts & SKIP_DIRS:
            continue
        bad_dirs = rel_parts & FORBIDDEN_TRACKED_DIRS
        if bad_dirs:
            violations.append(f"{p.relative_to(root).as_posix()}: forbidden workspace directory {sorted(bad_dirs)}")
            continue
        if not p.is_file():
            continue
        rel = p.relative_to(root).as_posix()
        text = p.read_text(encoding="utf-8", errors="replace")
        for line_no, line in enumerate(text.splitlines(), start=1):
            for label, pat in all_pats:
                # Allow built-in regex definitions inside this scanner file itself, while still running external private patterns on it!
                if rel == self_rel and not label.startswith(("external_", "env_")):
                    continue
                m = pat.search(line)
                if m:
                    violations.append(f"{rel}:{line_no} [{label}] matched '{m.group(0)}'")
    return violations


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify public cleanliness of research-collab-skill.")
    parser.add_argument("--root", type=Path, default=REPO_ROOT)
    parser.add_argument("--private-file", type=Path, default=DEFAULT_EXTERNAL_PATTERNS)
    parser.add_argument("--require-external", action="store_true", help="Fail if external private pattern file is absent")
    args = parser.parse_args()

    violations = scan_repository(args.root.resolve(), args.private_file, args.require_external)
    if violations:
        print(f"[FAIL] Public tree hygiene check found {len(violations)} issue(s):", file=sys.stderr)
        for v in violations:
            print(f"  - {v}", file=sys.stderr)
        return 1

    ext_status = "loaded" if args.private_file.is_file() else "not present (builtin rules only)"
    print(f"[PASS] Public tree is clean (0 leaks; external private patterns: {ext_status}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
