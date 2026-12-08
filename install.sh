#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILLS_SRC="$REPO_ROOT/skills"
CHECK_ONLY=0
if [ "${1:-}" = "--check" ]; then
  CHECK_ONLY=1
fi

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
  [ "$CHECK_ONLY" -eq 0 ] && mkdir -p "$target"
  for skill_dir in "$SKILLS_SRC"/*; do
    [ -d "$skill_dir" ] || continue
    name="$(basename "$skill_dir")"
    dest="$target/$name"

    if [ "$CHECK_ONLY" -eq 1 ]; then
      if [ -L "$dest" ]; then
        echo "FAIL symlink: $dest"
        exit 1
      fi
      if [ ! -f "$dest/SKILL.md" ]; then
        echo "FAIL missing: $dest/SKILL.md"
        exit 1
      fi
      continue
    fi

    if [ -L "$dest" ]; then
      rm -f "$dest"
    elif [ -d "$dest" ] && [ ! -f "$dest/.apex-managed" ]; then
      echo "KEEP existing unmanaged dir: $dest"
      continue
    elif [ -d "$dest" ]; then
      rm -rf "$dest"
    fi

    mkdir -p "$dest"
    cp -aL "$skill_dir"/. "$dest"/
    touch "$dest/.apex-managed"
    echo "SYNCED: $dest"
  done
done

if [ "$CHECK_ONLY" -eq 1 ]; then
  echo "PASS: all agent targets have real, non-symlinked apex-skills copies"
fi
