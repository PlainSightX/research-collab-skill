#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SKILL_SRC="${REPO_DIR}/skills/research-collab"
TARGET_HOME="${HOME}"

targets=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    --target-home)
      if [[ $# -lt 2 ]]; then
        echo "Error: --target-home requires a directory argument" >&2
        exit 1
      fi
      TARGET_HOME="$2"
      shift 2
      ;;
    --antigravity|--claude|--codex|--cursor|--all)
      targets+=("$1")
      shift
      ;;
    *)
      echo "Usage: $0 [--target-home <dir>] [--antigravity] [--claude] [--codex] [--cursor] [--all]" >&2
      exit 1
      ;;
  esac
done

if [[ ${#targets[@]} -eq 0 ]]; then
  targets=(--antigravity)
fi

install_link() {
  local dest_parent="$1"
  local dest="${dest_parent}/research-collab"
  mkdir -p "${dest_parent}"
  ln -sfn "${SKILL_SRC}" "${dest}"
  echo "[OK] Linked ${dest} -> ${SKILL_SRC}"
}

for arg in "${targets[@]}"; do
  case "${arg}" in
    --antigravity)
      install_link "${TARGET_HOME}/.gemini/config/skills"
      ;;
    --claude)
      install_link "${TARGET_HOME}/.claude/skills"
      ;;
    --codex)
      install_link "${TARGET_HOME}/.agents/skills"
      ;;
    --cursor)
      install_link "${TARGET_HOME}/.cursor/skills"
      ;;
    --all)
      install_link "${TARGET_HOME}/.gemini/config/skills"
      install_link "${TARGET_HOME}/.claude/skills"
      install_link "${TARGET_HOME}/.agents/skills"
      install_link "${TARGET_HOME}/.cursor/skills"
      ;;
  esac
done
