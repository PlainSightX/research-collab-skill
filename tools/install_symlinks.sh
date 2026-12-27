#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SKILL_SRC="${REPO_DIR}/skills/research-collab"

install_link() {
  local dest_parent="$1"
  local dest="${dest_parent}/research-collab"
  mkdir -p "${dest_parent}"
  ln -sfn "${SKILL_SRC}" "${dest}"
  echo "[OK] Linked ${dest} -> ${SKILL_SRC}"
}

if [[ $# -eq 0 ]]; then
  set -- --antigravity
fi

for arg in "$@"; do
  case "${arg}" in
    --antigravity)
      install_link "${HOME}/.gemini/config/skills"
      ;;
    --claude)
      install_link "${HOME}/.claude/skills"
      ;;
    --codex)
      install_link "${HOME}/.agents/skills"
      ;;
    --all)
      install_link "${HOME}/.gemini/config/skills"
      install_link "${HOME}/.claude/skills"
      install_link "${HOME}/.agents/skills"
      ;;
    *)
      echo "Usage: $0 [--antigravity] [--claude] [--codex] [--all]" >&2
      exit 1
      ;;
  esac
done
