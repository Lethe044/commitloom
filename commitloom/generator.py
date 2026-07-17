"""
Core commit message generator for commitloom.
"""

import json
import re
from typing import List, Optional

import anthropic

from .git import DiffSummary, get_recent_commits
from .models import CommitConfig, CommitMessage, CommitType
from .prompts import SYSTEM_PROMPT, build_generation_prompt


def _parse_response(raw: str, config: CommitConfig) -> List[CommitMessage]:
    """
    Parse JSON response from Claude into CommitMessage objects.
    Tolerates minor formatting issues.
    """
    raw = raw.strip()
    raw = re.sub(r"```[a-z]*\n?", "", raw).strip("`").strip()

    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if match:
            data = json.loads(match.group())
        else:
            raise ValueError(f"Could not parse JSON from response:\n{raw[:300]}")

    messages_raw = data.get("messages", [])
    if not messages_raw:
        raise ValueError("Response contained no messages.")

    messages = []
    for item in messages_raw:
        try:
            commit_type = CommitType(item.get("type", "chore").lower())
        except ValueError:
            commit_type = CommitType.CHORE

        msg = CommitMessage(
            type=commit_type,
            subject=item.get("subject", "").strip().rstrip("."),
            scope=item.get("scope") or config.scope or None,
            body=item.get("body") or None,
            breaking=bool(item.get("breaking", False)) or config.breaking,
        )
        messages.append(msg)

    # Primary message carries alternatives as short strings
    if messages:
        messages[0].alternatives = [m.short() for m in messages[1:]]

    return messages


class CommitGenerator:
    """
    Generates commit messages from git diffs using Claude.

    Usage:
        gen = CommitGenerator()
        messages = gen.generate(diff, config)
    """

    def __init__(self, api_key: Optional[str] = None):
        kwargs = {}
        if api_key:
            kwargs["api_key"] = api_key
        self.client = anthropic.Anthropic(**kwargs)

    def generate(
        self,
        diff: DiffSummary,
        config: Optional[CommitConfig] = None,
        verbose: bool = False,
    ) -> List[CommitMessage]:
        """
        Generate commit messages for the given diff.

        Args:
            diff:    DiffSummary from git.get_staged_diff()
            config:  Generation config (uses defaults if None)
            verbose: Print progress

        Returns:
            List of CommitMessage objects, best first.
        """
        if config is None:
            config = CommitConfig()

        recent = get_recent_commits(5, diff.repo_root)
        prompt = build_generation_prompt(diff, config, recent)

        if verbose:
            print("  Analyzing diff...", end=" ", flush=True)

        response = self.client.messages.create(
            model=config.model,
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}],
        )

        raw = response.content[0].text

        if verbose:
            print("done.")

        return _parse_response(raw, config)
