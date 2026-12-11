#!/usr/bin/env bash
# Fail closed before publishing to the canonical RamForZero Pages repository.
set -euo pipefail

EXPECTED_GITHUB_LOGIN="nilansa"
EXPECTED_REPOSITORY="RamForZero/ramforzero.github.io"

fail() {
  printf 'GitHub publishing preflight FAILED: %s\n' "$1" >&2
  exit 1
}

command -v git >/dev/null 2>&1 || fail "git is not installed or not on PATH."
command -v gh >/dev/null 2>&1 || fail "GitHub CLI (gh) is missing. Install it and authenticate first."

repo_root="$(git rev-parse --show-toplevel 2>/dev/null)" ||
  fail "Not inside a Git repository."
[ -n "$repo_root" ] || fail "Git did not return a repository root."
cd "$repo_root"

remote_url="$(git remote get-url origin 2>/dev/null)" ||
  fail "The origin remote is missing. Expected $EXPECTED_REPOSITORY."

remote_without_suffix="${remote_url%.git}"
remote_lower="$(printf '%s' "$remote_without_suffix" | tr '[:upper:]' '[:lower:]')"
case "$remote_lower" in
  "https://github.com/ramforzero/ramforzero.github.io" | \
  "git@github.com:ramforzero/ramforzero.github.io" | \
  "ssh://git@github.com/ramforzero/ramforzero.github.io")
    ;;
  *)
    fail "origin points to '$remote_url', not the canonical $EXPECTED_REPOSITORY repository."
    ;;
esac

credential_helper="$(git config --get-urlmatch credential.helper "$remote_url" 2>/dev/null || true)"
case "$credential_helper" in
  *"gh auth git-credential"*) ;;
  *)
    fail "Git is not configured to use the authenticated GitHub CLI credential helper. Run: gh auth setup-git --hostname github.com"
    ;;
esac

gh auth status --hostname github.com >/dev/null 2>&1 ||
  fail "GitHub CLI authentication is missing or expired. Run: gh auth login --hostname github.com"

actual_login="$(gh api user --jq .login 2>/dev/null)" ||
  fail "Could not verify the authenticated GitHub identity."
[ "$actual_login" = "$EXPECTED_GITHUB_LOGIN" ] ||
  fail "Authenticated GitHub user is '$actual_login'; expected '$EXPECTED_GITHUB_LOGIN'. Stop rather than switching accounts automatically."

push_permission="$(gh api "repos/$EXPECTED_REPOSITORY" --jq '.permissions.push' 2>/dev/null)" ||
  fail "Could not inspect push permission for $EXPECTED_REPOSITORY."
[ "$push_permission" = "true" ] ||
  fail "GitHub user '$actual_login' does not have push permission on $EXPECTED_REPOSITORY."

printf 'GitHub publishing preflight PASS: user=%s repository=%s push=true credential_helper=gh\n' \
  "$actual_login" "$EXPECTED_REPOSITORY"
