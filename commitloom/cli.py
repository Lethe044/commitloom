"""
commitloom CLI

Usage:
    python -m commitloom.cli [OPTIONS]
    commitloom [OPTIONS]
"""

import argparse
import os
import sys

from .generator import CommitGenerator
from .git import GitError, get_staged_diff, get_unstaged_diff, do_commit
from .models import CommitConfig
from .ui import (
    print_banner, print_diff_summary, print_messages,
    prompt_user, print_commit_success, print_aborted, print_error,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="commitloom",
        description="🧵 commitloom — AI-powered commit message generator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Stage your changes, then run:
  git add .
  commitloom

  # Generate for unstaged changes too
  commitloom --unstaged

  # Force a scope
  commitloom --scope api

  # Get more alternatives
  commitloom --alternatives 5

  # Print message only, don't commit (pipe-friendly)
  commitloom --print-only

  # Use emoji prefixes
  commitloom --emoji

  # Non-English commit messages
  commitloom --language Turkish
        """,
    )

    parser.add_argument(
        "--unstaged",
        action="store_true",
        help="Use unstaged diff instead of staged (git diff vs git diff --cached)",
    )
    parser.add_argument(
        "--scope",
        default=None,
        help="Override auto-detected scope (e.g. --scope api)",
    )
    parser.add_argument(
        "--alternatives",
        type=int,
        default=2,
        help="Number of alternative messages to generate (default: 2)",
    )
    parser.add_argument(
        "--emoji",
        action="store_true",
        help="Prepend emoji to commit type",
    )
    parser.add_argument(
        "--language",
        default="English",
        help="Language for commit messages (default: English)",
    )
    parser.add_argument(
        "--breaking",
        action="store_true",
        help="Mark as breaking change",
    )
    parser.add_argument(
        "--print-only",
        action="store_true",
        help="Print the best message and exit — do not commit",
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="Auto-accept the top recommendation without prompting",
    )
    parser.add_argument(
        "--max-diff",
        type=int,
        default=8000,
        help="Max characters of diff to send to the model (default: 8000)",
    )
    parser.add_argument(
        "--model",
        default="claude-sonnet-4-6",
        help="Claude model string (default: claude-sonnet-4-6)",
    )
    parser.add_argument(
        "--api-key",
        default=None,
        help="Anthropic API key (or set ANTHROPIC_API_KEY)",
    )

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()

    # Resolve API key
    api_key = args.api_key or os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print_error("No API key found. Set ANTHROPIC_API_KEY or pass --api-key.")
        sys.exit(1)

    print_banner()

    # Read diff
    try:
        if args.unstaged:
            diff = get_unstaged_diff(max_chars=args.max_diff)
        else:
            diff = get_staged_diff(max_chars=args.max_diff)
    except GitError as e:
        print_error(str(e))
        sys.exit(1)

    if diff.is_empty:
        if args.unstaged:
            print_error("No unstaged changes found. Make some changes first.")
        else:
            print_error(
                "No staged changes found. Stage your changes first:\n"
                "    git add <files>   or   git add ."
            )
        sys.exit(1)

    print_diff_summary(diff.files_changed, diff.added_lines, diff.removed_lines, diff.branch)

    # Build config
    config = CommitConfig(
        model=args.model,
        max_diff=args.max_diff,
        scope=args.scope,
        breaking=args.breaking,
        alternatives=args.alternatives,
        emoji=args.emoji,
        language=args.language,
    )

    # Generate
    try:
        gen = CommitGenerator(api_key=api_key)
        messages = gen.generate(diff, config, verbose=True)
    except Exception as e:
        print_error(f"Generation failed: {e}")
        sys.exit(1)

    if not messages:
        print_error("No messages were generated.")
        sys.exit(1)

    # Print-only mode
    if args.print_only:
        print(messages[0].short())
        sys.exit(0)

    # Display messages
    print_messages(messages, emoji=args.emoji)

    # Auto-accept or interactive
    if args.yes:
        chosen = messages[0].short()
        if args.emoji:
            from .models import COMMIT_EMOJIS
            icon = COMMIT_EMOJIS.get(messages[0].type, "")
            chosen = f"{icon} {chosen}"
    else:
        chosen = prompt_user(messages, emoji=args.emoji)

    if chosen is None:
        print_aborted()
        sys.exit(0)

    # Commit
    try:
        output = do_commit(chosen, repo_root=diff.repo_root)
        print_commit_success(chosen, output)
    except GitError as e:
        print_error(f"Commit failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
