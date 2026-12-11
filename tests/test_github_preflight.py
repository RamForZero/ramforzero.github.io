#!/usr/bin/env python3
"""Regression tests for the RamForZero GitHub publishing preflight."""
import os
import pathlib
import shutil
import subprocess
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
PREFLIGHT = REPO_ROOT / "scripts" / "github-preflight.sh"
PRE_PUSH = REPO_ROOT / ".githooks" / "pre-push"
CANONICAL_REMOTE = "https://github.com/RamForZero/ramforzero.github.io.git"


class GitHubPreflightTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="ramforzero-gh-guard-")
        self.bin_dir = pathlib.Path(self.temp.name) / "bin"
        self.git_only_dir = pathlib.Path(self.temp.name) / "git-only"
        self.fake_root = pathlib.Path(self.temp.name) / "repo"
        self.bin_dir.mkdir()
        self.git_only_dir.mkdir()
        self.fake_root.mkdir()
        self.write_executable(
            self.bin_dir / "git",
            """#!/bin/sh
set -eu
if [ "$1" = "rev-parse" ] && [ "$2" = "--show-toplevel" ]; then
  printf '%s\\n' "${MOCK_ROOT:-/tmp/fake-repo}"
  exit 0
fi
if [ "$1" = "remote" ] && [ "$2" = "get-url" ] && [ "$3" = "origin" ]; then
  [ -n "${MOCK_REMOTE:-}" ] || exit 2
  printf '%s\\n' "$MOCK_REMOTE"
  exit 0
fi
if [ "$1" = "config" ] && [ "$2" = "--get-urlmatch" ]; then
  printf '%s\\n' "${MOCK_HELPER:-!gh auth git-credential}"
  exit 0
fi
echo "unexpected git invocation: $*" >&2
exit 90
""",
        )
        shutil.copy2(self.bin_dir / "git", self.git_only_dir / "git")
        self.write_executable(
            self.bin_dir / "gh",
            """#!/bin/sh
set -eu
if [ "$1" = "auth" ] && [ "$2" = "status" ]; then
  [ "${MOCK_AUTH:-ok}" = "ok" ] || exit 1
  exit 0
fi
if [ "$1" = "api" ] && [ "$2" = "user" ]; then
  [ "${MOCK_AUTH:-ok}" = "ok" ] || exit 1
  printf '%s\\n' "${MOCK_USER:-nilansa}"
  exit 0
fi
if [ "$1" = "api" ] && [ "$2" = "repos/RamForZero/ramforzero.github.io" ]; then
  [ "${MOCK_AUTH:-ok}" = "ok" ] || exit 1
  printf '%s\\n' "${MOCK_PUSH:-true}"
  exit 0
fi
echo "unexpected gh invocation: $*" >&2
exit 91
""",
        )

    def tearDown(self):
        self.temp.cleanup()

    @staticmethod
    def write_executable(path, content):
        path.write_text(content)
        path.chmod(0o755)

    def run_command(self, command, **overrides):
        env = os.environ.copy()
        env.update(
            {
                "PATH": str(self.bin_dir) + os.pathsep + "/usr/bin:/bin",
                "MOCK_ROOT": str(self.fake_root),
                "MOCK_REMOTE": CANONICAL_REMOTE,
                "MOCK_AUTH": "ok",
                "MOCK_USER": "nilansa",
                "MOCK_PUSH": "true",
                "MOCK_HELPER": "!gh auth git-credential",
            }
        )
        env.update(overrides)
        return subprocess.run(
            [str(command)],
            cwd=str(REPO_ROOT),
            env=env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )

    def test_accepts_authorized_canonical_https_repository(self):
        result = self.run_command(PREFLIGHT)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("PASS", result.stdout)

    def test_accepts_canonical_ssh_remote(self):
        result = self.run_command(
            PREFLIGHT,
            MOCK_REMOTE="git@github.com:RamForZero/ramforzero.github.io.git",
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_rejects_wrong_github_identity(self):
        result = self.run_command(PREFLIGHT, MOCK_USER="ramfor0")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("nilansa", result.stderr)

    def test_rejects_expired_or_missing_authentication(self):
        result = self.run_command(PREFLIGHT, MOCK_AUTH="expired")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("authentication", result.stderr.lower())

    def test_rejects_wrong_repository_remote(self):
        result = self.run_command(
            PREFLIGHT,
            MOCK_REMOTE="https://github.com/another-owner/another-repo.git",
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("origin", result.stderr.lower())

    def test_rejects_missing_push_permission(self):
        result = self.run_command(PREFLIGHT, MOCK_PUSH="false")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("push", result.stderr.lower())

    def test_rejects_git_not_configured_with_gh_credential_helper(self):
        result = self.run_command(PREFLIGHT, MOCK_HELPER="osxkeychain")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("credential helper", result.stderr.lower())

    def test_rejects_missing_origin_remote(self):
        result = self.run_command(PREFLIGHT, MOCK_REMOTE="")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("origin", result.stderr.lower())

    def test_rejects_missing_gh_cli(self):
        env = os.environ.copy()
        env.update(
            {
                "PATH": str(self.git_only_dir) + os.pathsep + "/usr/bin:/bin",
                "MOCK_ROOT": str(self.fake_root),
                "MOCK_REMOTE": CANONICAL_REMOTE,
            }
        )
        result = subprocess.run(
            [str(PREFLIGHT)],
            cwd=str(REPO_ROOT),
            env=env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("gh", result.stderr.lower())

    def test_pre_push_hook_runs_the_preflight(self):
        result = self.run_command(PRE_PUSH, MOCK_ROOT=str(REPO_ROOT))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("PASS", result.stdout)

    def test_pre_push_hook_blocks_wrong_identity(self):
        result = self.run_command(
            PRE_PUSH, MOCK_ROOT=str(REPO_ROOT), MOCK_USER="ramfor0"
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("nilansa", result.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
