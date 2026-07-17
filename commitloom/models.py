"""
Data models for commitloom.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class CommitType(str, Enum):
    """Conventional commit types."""
    FEAT     = "feat"       # New feature
    FIX      = "fix"        # Bug fix
    DOCS     = "docs"       # Documentation
    STYLE    = "style"      # Formatting, missing semicolons, etc.
    REFACTOR = "refactor"   # Code refactoring
    PERF     = "perf"       # Performance improvement
    TEST     = "test"       # Adding or fixing tests
    BUILD    = "build"      # Build system or dependencies
    CI       = "ci"         # CI configuration
    CHORE    = "chore"      # Other changes
    REVERT   = "revert"     # Revert a commit


@dataclass
class CommitMessage:
    """
    A generated commit message in conventional commit format.

    Format: <type>(<scope>): <subject>

    Example: feat(auth): add OAuth2 login support
    """
    type:    CommitType
    subject: str
    scope:   Optional[str]    = None
    body:    Optional[str]    = None
    breaking: bool            = False
    alternatives: list        = field(default_factory=list)  # List[str]

    def short(self) -> str:
        """Return the one-line commit message."""
        scope_part = f"({self.scope})" if self.scope else ""
        breaking   = "!" if self.breaking else ""
        return f"{self.type.value}{scope_part}{breaking}: {self.subject}"

    def full(self) -> str:
        """Return the full commit message including body."""
        msg = self.short()
        if self.body:
            msg += f"\n\n{self.body}"
        if self.breaking:
            msg += "\n\nBREAKING CHANGE: " + (self.body or self.subject)
        return msg

    def to_dict(self) -> dict:
        return {
            "type":         self.type.value,
            "scope":        self.scope,
            "subject":      self.subject,
            "body":         self.body,
            "breaking":     self.breaking,
            "short":        self.short(),
            "full":         self.full(),
            "alternatives": self.alternatives,
        }


@dataclass
class CommitConfig:
    """
    Configuration for commit message generation.

    Attributes:
        model:        Claude model to use.
        max_diff:     Max characters of diff to send (truncated if larger).
        style:        "conventional" (default) or "simple".
        scope:        Override the auto-detected scope.
        breaking:     Force mark as breaking change.
        alternatives: Number of alternative messages to generate.
        emoji:        Prepend emoji to commit type.
        language:     Language for commit messages.
    """
    model:        str  = "claude-sonnet-4-6"
    max_diff:     int  = 8000
    style:        str  = "conventional"
    scope:        Optional[str] = None
    breaking:     bool = False
    alternatives: int  = 3
    emoji:        bool = False
    language:     str  = "English"


# Emoji mapping for commit types
COMMIT_EMOJIS = {
    CommitType.FEAT:     "✨",
    CommitType.FIX:      "🐛",
    CommitType.DOCS:     "📝",
    CommitType.STYLE:    "💄",
    CommitType.REFACTOR: "♻️",
    CommitType.PERF:     "⚡",
    CommitType.TEST:     "✅",
    CommitType.BUILD:    "🏗️",
    CommitType.CI:       "👷",
    CommitType.CHORE:    "🔧",
    CommitType.REVERT:   "⏪",
}
