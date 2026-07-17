"""
Prompt templates for commitloom.
"""

from .git import DiffSummary
from .models import CommitConfig, CommitType


_COMMIT_TYPES = "\n".join(
    f"  - {t.value}: {desc}"
    for t, desc in [
        (CommitType.FEAT,     "new feature for the user"),
        (CommitType.FIX,      "bug fix"),
        (CommitType.DOCS,     "documentation only changes"),
        (CommitType.STYLE,    "formatting, missing semicolons, etc. — no logic change"),
        (CommitType.REFACTOR, "code refactoring without feature or bug change"),
        (CommitType.PERF,     "performance improvement"),
        (CommitType.TEST,     "adding or fixing tests"),
        (CommitType.BUILD,    "build system or external dependencies"),
        (CommitType.CI,       "CI/CD configuration"),
        (CommitType.CHORE,    "other changes that don't modify src or test files"),
        (CommitType.REVERT,   "reverts a previous commit"),
    ]
)

SYSTEM_PROMPT = f"""You are an expert software engineer writing git commit messages.

You follow the Conventional Commits specification:
  <type>(<scope>): <subject>

Commit types:
{_COMMIT_TYPES}

Rules for the subject line:
- Use imperative mood: "add feature" not "added feature"
- No capital letter at start
- No period at the end
- Max 72 characters total (type + scope + subject)
- Be specific and meaningful — describe WHAT changed and WHY if not obvious

Rules for scope:
- Lowercase, short identifier of the area changed (e.g. auth, api, cli, db)
- Omit if the change is global or spans many areas

Rules for body (optional):
- Explain the motivation for the change
- Max 3 sentences
- Only include if the subject alone is insufficient

Output ONLY valid JSON — no markdown, no explanation, no preamble.
"""


def build_generation_prompt(
    diff: DiffSummary,
    config: CommitConfig,
    recent_commits: list,
) -> str:
    """Build the user prompt for commit message generation."""

    files_list = "\n".join(f"  - {f}" for f in diff.files_changed[:20])
    recent = "\n".join(f"  - {c}" for c in recent_commits) if recent_commits else "  (none)"

    scope_hint = f"\nForced scope: {config.scope}" if config.scope else ""
    breaking_hint = "\nThis is a BREAKING CHANGE — mark accordingly." if config.breaking else ""
    lang_hint = f"\nWrite the commit message in: {config.language}" if config.language != "English" else ""

    return f"""Analyze this git diff and generate {config.alternatives + 1} commit message options.

Files changed ({len(diff.files_changed)} total):
{files_list}

Stats: +{diff.added_lines} lines added, -{diff.removed_lines} lines removed
Branch: {diff.branch}{scope_hint}{breaking_hint}{lang_hint}

Recent commit history (for style context):
{recent}

Git diff:
{diff.raw}

Generate exactly {config.alternatives + 1} commit message options, ordered from best to least preferred.

Output a JSON object with this exact structure:
{{
  "messages": [
    {{
      "type": "<commit_type>",
      "scope": "<scope_or_null>",
      "subject": "<subject>",
      "body": "<body_or_null>",
      "breaking": false
    }}
  ]
}}

The first message in the array is your primary recommendation.
No markdown. No explanation. Just the JSON object."""
