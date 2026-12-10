#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [ -d "$REPO_ROOT/.git" ] && [ -d "$REPO_ROOT/githooks" ]; then
  git -C "$REPO_ROOT" config core.hooksPath githooks 2>/dev/null || true
fi
exec python3 "$REPO_ROOT/scripts/sync.py" "$@"
