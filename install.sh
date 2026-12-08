#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILLS_SRC="$REPO_ROOT/skills"

TARGETS=(
  "$HOME/.agents/skills"
  "$HOME/.claude/skills"
  "$HOME/.codex/skills"
  "$HOME/.config/opencode/skills"
  "$HOME/.config/kilo/skills"
  "$HOME/.cursor/skills"
  "$HOME/.hermes/skills"
  "$HOME/.gemini/config/skills"
)

for target in "${TARGETS[@]}"; do
  mkdir -p "$target"
  for skill_dir in "$SKILLS_SRC"/*; do
    [ -d "$skill_dir" ] || continue
    name="$(basename "$skill_dir")"
    dest="$target/$name"
    if [ -L "$dest" ]; then
      ln -sfn "$skill_dir" "$dest"
    elif [ -e "$dest" ]; then
      echo "KEEP existing dir: $dest"
    else
      ln -s "$skill_dir" "$dest"
      echo "LINKED: $dest -> $skill_dir"
    fi
  done
done
