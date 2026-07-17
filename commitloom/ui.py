"""
Interactive terminal UI for commitloom.

Displays generated commit message options and lets the user
select, edit, or reject them before committing.
"""

import sys
from typing import List, Optional

from .models import CommitMessage, COMMIT_EMOJIS

# ANSI colors
_TTY = sys.stdout.isatty()

_C = {
    "reset":  "\033[0m",
    "bold":   "\033[1m",
    "dim":    "\033[2m",
    "green":  "\033[92m",
    "yellow": "\033[93m",
    "cyan":   "\033[96m",
    "blue":   "\033[94m",
    "gray":   "\033[90m",
    "red":    "\033[91m",
}


def _c(text: str, *colors: str) -> str:
    if not _TTY:
        return text
    codes = "".join(_C.get(c, "") for c in colors)
    return f"{codes}{text}{_C['reset']}"


def _bold(text: str) -> str:
    return _c(text, "bold")


def print_diff_summary(files: List[str], added: int, removed: int, branch: str) -> None:
    """Print a compact summary of what's staged."""
    print()
    print(_bold("  Staged changes"))
    print(f"  Branch  : {_c(branch, 'cyan')}")
    print(f"  Files   : {len(files)}")
    print(f"  Lines   : {_c(f'+{added}', 'green')} {_c(f'-{removed}', 'red')}")
    if files:
        for f in files[:5]:
            print(f"    {_c('·', 'gray')} {f}")
        if len(files) > 5:
            print(f"    {_c(f'... and {len(files) - 5} more', 'gray')}")
    print()


def print_messages(messages: List[CommitMessage], emoji: bool = False) -> None:
    """Print all generated commit message options."""
    print(_bold("  Generated commit messages\n"))

    for i, msg in enumerate(messages):
        label = _c(f"  [{i + 1}]", "bold", "cyan") if i == 0 else _c(f"  [{i + 1}]", "gray")
        recommended = _c(" ← recommended", "green") if i == 0 else ""

        short = msg.short()
        if emoji:
            icon = COMMIT_EMOJIS.get(msg.type, "")
            short = f"{icon} {short}"

        print(f"{label} {short}{recommended}")

        if msg.body and i == 0:
            for line in msg.body.splitlines():
                print(f"       {_c(line, 'dim')}")

        if msg.breaking:
            print(f"       {_c('⚠ BREAKING CHANGE', 'yellow', 'bold')}")

    print()


def prompt_user(
    messages: List[CommitMessage],
    emoji: bool = False,
) -> Optional[str]:
    """
    Interactive prompt: let user pick, edit, or abort.

    Returns:
        The final commit message string, or None if aborted.
    """
    options = (
        f"[1-{len(messages)}] select"
        f"  [e] edit"
        f"  [c] custom"
        f"  [q] quit"
    )
    print(f"  {_c(options, 'gray')}\n")

    while True:
        try:
            raw = input("  Choice: ").strip().lower()
        except (KeyboardInterrupt, EOFError):
            print()
            return None

        # Numeric selection
        if raw.isdigit():
            idx = int(raw) - 1
            if 0 <= idx < len(messages):
                chosen = messages[idx]
                final = chosen.short()
                if emoji:
                    icon = COMMIT_EMOJIS.get(chosen.type, "")
                    final = f"{icon} {final}"
                return final
            else:
                print(f"  {_c(f'Enter a number between 1 and {len(messages)}', 'red')}")
                continue

        # Edit the recommended message
        if raw == "e":
            current = messages[0].short()
            print(f"  Edit (current): {current}")
            try:
                edited = input("  New message   : ").strip()
            except (KeyboardInterrupt, EOFError):
                print()
                return None
            if edited:
                return edited
            print(f"  {_c('Empty input — keeping original.', 'gray')}")
            return current

        # Write a completely custom message
        if raw == "c":
            try:
                custom = input("  Custom message: ").strip()
            except (KeyboardInterrupt, EOFError):
                print()
                return None
            if custom:
                return custom
            print(f"  {_c('Empty input — aborted.', 'gray')}")
            return None

        # Quit
        if raw in ("q", "quit", "exit", "n", "no"):
            return None

        print(f"  {_c('Invalid choice. Use a number, e, c, or q.', 'red')}")


def print_commit_success(message: str, output: str) -> None:
    """Print success message after committing."""
    print()
    print(f"  {_c('✓ Committed:', 'green', 'bold')} {message}")
    if output:
        for line in output.splitlines()[:3]:
            print(f"  {_c(line, 'dim')}")
    print()


def print_aborted() -> None:
    print(f"\n  {_c('Aborted — nothing committed.', 'gray')}\n")


def print_error(msg: str) -> None:
    print(f"\n  {_c(f'Error: {msg}', 'red')}\n")


def print_banner() -> None:
    print(_c("\n  commitloom 🧵  AI-powered commit messages\n", "bold"))
