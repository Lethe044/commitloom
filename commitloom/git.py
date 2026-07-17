"""
Git diff reader for commitloom.

Reads staged changes (git diff --cached) and extracts
structured information about what changed.
"""

import os
import subprocess
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class DiffSummary:
    """Structured summary of a git diff."""
    raw:           str          # Full raw diff text
    files_changed: List[str]    = field(default_factory=list)
    added_lines:   int          = 0
    removed_lines: int          = 0
    is_empty:      bool         = False
    repo_root:     str          = ""
    branch:        str          = ""


class GitError(Exception):
    """Raised when git operations fail."""
    pass


def _run(cmd: list, cwd: Optional[str] = None) -> str:
    """Run a git command and return stdout."""
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            cwd=cwd,
        )
        if result.returncode != 0:
            raise GitError(result.stderr.strip() or f"Command failed: {' '.join(cmd)}")
        return result.stdout.strip()
    except FileNotFoundError:
        raise GitError("git not found. Make sure git is installed and in PATH.")


def get_repo_root() -> str:
    """Return the root directory of the current git repo."""
    try:
        return _run(["git", "rev-parse", "--show-toplevel"])
    except GitError:
        raise GitError("Not inside a git repository.")


def get_current_branch() -> str:
    """Return the current branch name."""
    try:
        return _run(["git", "rev-parse", "--abbrev-ref", "HEAD"])
    except GitError:
        return "unknown"


def get_staged_diff(max_chars: int = 8000) -> DiffSummary:
    """
    Read staged changes from git.

    Args:
        max_chars: Truncate diff to this many characters.

    Returns:
        DiffSummary with raw diff and metadata.

    Raises:
        GitError: If not in a git repo or git is unavailable.
    """
    repo_root = get_repo_root()
    branch    = get_current_branch()

    # Get the staged diff
    raw_diff = _run(["git", "diff", "--cached"], cwd=repo_root)

    if not raw_diff.strip():
        # Check if there are any staged files at all
        staged = _run(["git", "diff", "--cached", "--name-only"], cwd=repo_root)
        if not staged.strip():
            return DiffSummary(
                raw="",
                is_empty=True,
                repo_root=repo_root,
                branch=branch,
            )

    # Get file list
    files_raw = _run(["git", "diff", "--cached", "--name-only"], cwd=repo_root)
    files = [f for f in files_raw.splitlines() if f.strip()]

    # Count lines
    added = removed = 0
    for line in raw_diff.splitlines():
        if line.startswith("+") and not line.startswith("+++"):
            added += 1
        elif line.startswith("-") and not line.startswith("---"):
            removed += 1

    # Truncate diff if too large
    if len(raw_diff) > max_chars:
        raw_diff = raw_diff[:max_chars] + f"\n\n[... diff truncated at {max_chars} chars ...]"

    return DiffSummary(
        raw=raw_diff,
        files_changed=files,
        added_lines=added,
        removed_lines=removed,
        is_empty=False,
        repo_root=repo_root,
        branch=branch,
    )


def get_unstaged_diff(max_chars: int = 8000) -> DiffSummary:
    """Read unstaged changes (git diff without --cached)."""
    repo_root = get_repo_root()
    branch    = get_current_branch()

    raw_diff = _run(["git", "diff"], cwd=repo_root)

    if not raw_diff.strip():
        return DiffSummary(raw="", is_empty=True, repo_root=repo_root, branch=branch)

    files_raw = _run(["git", "diff", "--name-only"], cwd=repo_root)
    files = [f for f in files_raw.splitlines() if f.strip()]

    added = removed = 0
    for line in raw_diff.splitlines():
        if line.startswith("+") and not line.startswith("+++"):
            added += 1
        elif line.startswith("-") and not line.startswith("---"):
            removed += 1

    if len(raw_diff) > max_chars:
        raw_diff = raw_diff[:max_chars] + f"\n\n[... diff truncated at {max_chars} chars ...]"

    return DiffSummary(
        raw=raw_diff,
        files_changed=files,
        added_lines=added,
        removed_lines=removed,
        is_empty=False,
        repo_root=repo_root,
        branch=branch,
    )


def do_commit(message: str, repo_root: Optional[str] = None) -> str:
    """
    Run git commit with the given message.

    Returns:
        Output from git commit.
    """
    return _run(["git", "commit", "-m", message], cwd=repo_root)


def get_recent_commits(n: int = 5, repo_root: Optional[str] = None) -> List[str]:
    """Return the last n commit messages for context."""
    try:
        raw = _run(
            ["git", "log", f"--max-count={n}", "--pretty=format:%s"],
            cwd=repo_root,
        )
        return [line for line in raw.splitlines() if line.strip()]
    except GitError:
        return []
