#!/usr/bin/env bash
# Install the GitHub CLI credential helper and repository-local pre-push guard.
set -euo pipefail

command -v gh >/dev/null 2>&1 || {
  printf 'Install GitHub CLI (gh) before installing the publishing guard.\n' >&2
  exit 1
}
command -v git >/dev/null 2>&1 || {
  printf 'Git is required to install the publishing guard.\n' >&2
  exit 1
}

repo_root="$(git rev-parse --show-toplevel 2>/dev/null)" || {
  printf 'Run this installer from inside the RamForZero repository.\n' >&2
  exit 1
}
cd "$repo_root"

gh auth setup-git --hostname github.com
chmod +x scripts/github-preflight.sh .githooks/pre-push
git config --local core.hooksPath .githooks

scripts/github-preflight.sh
printf 'Installed repository-local pre-push guard in %s\n' "$repo_root"
