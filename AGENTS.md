# Repository-specific GitHub publishing rules

Canonical repository: `RamForZero/ramforzero.github.io`
Expected publishing identity: `nilansa`

## Mandatory pre-push checks

Before any write to this GitHub repository:

1. Use the local Mac Git and GitHub CLI (`git` and `gh`), not the ChatGPT GitHub connector for writes.
2. Run `scripts/github-preflight.sh`. It verifies the canonical origin, GitHub CLI authentication, exact authenticated username, Git credential helper, and repository push permission.
3. Keep the repository-local `.githooks/pre-push` hook installed with `scripts/install-github-preflight.sh`. Do not bypass it with `--no-verify`.
4. If the preflight fails, stop and report the exact failed check. Never silently switch to another GitHub account.
5. Never print, paste, commit, or log authentication tokens.
6. After a push, verify the remote ref and read back the expected commit or file content.

## Recovery

- Authenticate the intended account using `gh auth login --hostname github.com`.
- Configure Git's credential helper using `gh auth setup-git --hostname github.com`.
- From this repository, run `scripts/install-github-preflight.sh`.
- Confirm `gh api user --jq .login` returns `nilansa` and rerun the preflight.

The expected identity is repository-specific. If repository ownership or the intended publishing account changes, update this file, the preflight constants, and its tests together.
