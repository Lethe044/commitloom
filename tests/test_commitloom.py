"""
Tests for commitloom.

Run with:
    python -m pytest tests/ -v
"""

import os
import sys
import subprocess
import tempfile
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from commitloom.models import CommitConfig, CommitMessage, CommitType, COMMIT_EMOJIS
from commitloom.generator import _parse_response
from commitloom.git import DiffSummary
from commitloom.prompts import build_generation_prompt


# ─────────────────────────────────────────────
# Model tests
# ─────────────────────────────────────────────

class TestCommitMessage(unittest.TestCase):

    def test_short_no_scope(self):
        msg = CommitMessage(type=CommitType.FEAT, subject="add login endpoint")
        self.assertEqual(msg.short(), "feat: add login endpoint")

    def test_short_with_scope(self):
        msg = CommitMessage(type=CommitType.FIX, subject="handle null pointer", scope="auth")
        self.assertEqual(msg.short(), "fix(auth): handle null pointer")

    def test_short_breaking(self):
        msg = CommitMessage(type=CommitType.FEAT, subject="remove v1 endpoints", breaking=True)
        self.assertEqual(msg.short(), "feat!: remove v1 endpoints")

    def test_short_scope_and_breaking(self):
        msg = CommitMessage(type=CommitType.FEAT, subject="drop legacy API", scope="api", breaking=True)
        self.assertEqual(msg.short(), "feat(api)!: drop legacy API")

    def test_full_with_body(self):
        msg = CommitMessage(
            type=CommitType.REFACTOR,
            subject="extract auth middleware",
            body="Moved auth logic to dedicated middleware to reduce duplication."
        )
        full = msg.full()
        self.assertIn("refactor: extract auth middleware", full)
        self.assertIn("Moved auth logic", full)

    def test_full_breaking_includes_breaking_change(self):
        msg = CommitMessage(type=CommitType.FEAT, subject="drop Python 3.8", breaking=True)
        self.assertIn("BREAKING CHANGE", msg.full())

    def test_to_dict_keys(self):
        msg = CommitMessage(type=CommitType.DOCS, subject="update readme")
        d = msg.to_dict()
        for key in ["type", "scope", "subject", "body", "breaking", "short", "full", "alternatives"]:
            self.assertIn(key, d)

    def test_all_commit_types_valid(self):
        for ct in CommitType:
            msg = CommitMessage(type=ct, subject="test subject")
            self.assertIn(ct.value, msg.short())

    def test_emoji_mapping_complete(self):
        for ct in CommitType:
            self.assertIn(ct, COMMIT_EMOJIS)


class TestCommitConfig(unittest.TestCase):

    def test_defaults(self):
        cfg = CommitConfig()
        self.assertEqual(cfg.style, "conventional")
        self.assertEqual(cfg.alternatives, 3)
        self.assertFalse(cfg.emoji)
        self.assertFalse(cfg.breaking)

    def test_custom_values(self):
        cfg = CommitConfig(scope="api", breaking=True, alternatives=5, emoji=True)
        self.assertEqual(cfg.scope, "api")
        self.assertTrue(cfg.breaking)
        self.assertEqual(cfg.alternatives, 5)


# ─────────────────────────────────────────────
# Parser tests
# ─────────────────────────────────────────────

class TestParseResponse(unittest.TestCase):

    def _cfg(self):
        return CommitConfig()

    def test_parse_clean_json(self):
        raw = '''{
          "messages": [
            {"type": "feat", "scope": "auth", "subject": "add OAuth2 support", "body": null, "breaking": false},
            {"type": "feat", "scope": null, "subject": "implement OAuth2 login", "body": null, "breaking": false}
          ]
        }'''
        messages = _parse_response(raw, self._cfg())
        self.assertEqual(len(messages), 2)
        self.assertEqual(messages[0].type, CommitType.FEAT)
        self.assertEqual(messages[0].subject, "add OAuth2 support")
        self.assertEqual(messages[0].scope, "auth")

    def test_parse_with_markdown_fences(self):
        raw = '```json\n{"messages": [{"type": "fix", "scope": null, "subject": "correct off-by-one error", "body": null, "breaking": false}]}\n```'
        messages = _parse_response(raw, self._cfg())
        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0].type, CommitType.FIX)

    def test_parse_unknown_type_defaults_to_chore(self):
        raw = '{"messages": [{"type": "unknown_type", "scope": null, "subject": "something", "body": null, "breaking": false}]}'
        messages = _parse_response(raw, self._cfg())
        self.assertEqual(messages[0].type, CommitType.CHORE)

    def test_parse_sets_alternatives_on_first(self):
        raw = '''{
          "messages": [
            {"type": "feat", "scope": null, "subject": "primary message", "body": null, "breaking": false},
            {"type": "feat", "scope": null, "subject": "alternative one", "body": null, "breaking": false},
            {"type": "chore", "scope": null, "subject": "alternative two", "body": null, "breaking": false}
          ]
        }'''
        messages = _parse_response(raw, self._cfg())
        self.assertEqual(len(messages[0].alternatives), 2)
        self.assertIn("alternative one", messages[0].alternatives[0])

    def test_parse_breaking_from_config(self):
        raw = '{"messages": [{"type": "feat", "scope": null, "subject": "drop support", "body": null, "breaking": false}]}'
        cfg = CommitConfig(breaking=True)
        messages = _parse_response(raw, cfg)
        self.assertTrue(messages[0].breaking)

    def test_parse_scope_from_config_fallback(self):
        raw = '{"messages": [{"type": "feat", "scope": null, "subject": "add feature", "body": null, "breaking": false}]}'
        cfg = CommitConfig(scope="core")
        messages = _parse_response(raw, cfg)
        self.assertEqual(messages[0].scope, "core")

    def test_parse_empty_messages_raises(self):
        raw = '{"messages": []}'
        with self.assertRaises(ValueError):
            _parse_response(raw, self._cfg())

    def test_parse_invalid_json_raises(self):
        with self.assertRaises((ValueError, Exception)):
            _parse_response("not json at all !!!", self._cfg())

    def test_parse_subject_trailing_period_stripped(self):
        raw = '{"messages": [{"type": "fix", "scope": null, "subject": "remove null check.", "body": null, "breaking": false}]}'
        messages = _parse_response(raw, self._cfg())
        self.assertFalse(messages[0].subject.endswith("."))


# ─────────────────────────────────────────────
# Prompt builder tests
# ─────────────────────────────────────────────

class TestPromptBuilder(unittest.TestCase):

    def _make_diff(self, files=None, added=10, removed=5):
        return DiffSummary(
            raw="diff --git a/app.py b/app.py\n+def new_function(): pass",
            files_changed=files or ["app.py", "tests/test_app.py"],
            added_lines=added,
            removed_lines=removed,
            is_empty=False,
            repo_root="/tmp/repo",
            branch="main",
        )

    def test_prompt_contains_diff(self):
        diff = self._make_diff()
        cfg = CommitConfig()
        prompt = build_generation_prompt(diff, cfg, [])
        self.assertIn("def new_function", prompt)

    def test_prompt_contains_file_names(self):
        diff = self._make_diff(files=["src/auth.py", "README.md"])
        cfg = CommitConfig()
        prompt = build_generation_prompt(diff, cfg, [])
        self.assertIn("src/auth.py", prompt)

    def test_prompt_contains_scope_hint(self):
        diff = self._make_diff()
        cfg = CommitConfig(scope="database")
        prompt = build_generation_prompt(diff, cfg, [])
        self.assertIn("database", prompt)

    def test_prompt_contains_breaking_hint(self):
        diff = self._make_diff()
        cfg = CommitConfig(breaking=True)
        prompt = build_generation_prompt(diff, cfg, [])
        self.assertIn("BREAKING", prompt)

    def test_prompt_contains_language(self):
        diff = self._make_diff()
        cfg = CommitConfig(language="Turkish")
        prompt = build_generation_prompt(diff, cfg, [])
        self.assertIn("Turkish", prompt)

    def test_prompt_contains_recent_commits(self):
        diff = self._make_diff()
        cfg = CommitConfig()
        recent = ["feat: add login", "fix: correct typo"]
        prompt = build_generation_prompt(diff, cfg, recent)
        self.assertIn("feat: add login", prompt)

    def test_prompt_alternatives_count(self):
        diff = self._make_diff()
        cfg = CommitConfig(alternatives=4)
        prompt = build_generation_prompt(diff, cfg, [])
        self.assertIn("5", prompt)  # alternatives + 1


# ─────────────────────────────────────────────
# Git module tests (no real git repo needed)
# ─────────────────────────────────────────────

class TestDiffSummary(unittest.TestCase):

    def test_empty_diff(self):
        diff = DiffSummary(raw="", is_empty=True, branch="main", repo_root="/tmp")
        self.assertTrue(diff.is_empty)
        self.assertEqual(diff.files_changed, [])

    def test_diff_with_files(self):
        diff = DiffSummary(
            raw="diff content",
            files_changed=["a.py", "b.py"],
            added_lines=20,
            removed_lines=5,
            branch="feature/login",
            repo_root="/tmp",
        )
        self.assertEqual(len(diff.files_changed), 2)
        self.assertEqual(diff.added_lines, 20)
        self.assertFalse(diff.is_empty)


# ─────────────────────────────────────────────
# Generator tests (mocked API)
# ─────────────────────────────────────────────

class TestCommitGenerator(unittest.TestCase):

    def _make_diff(self):
        return DiffSummary(
            raw="diff --git a/app.py b/app.py\n+x = 1",
            files_changed=["app.py"],
            added_lines=1,
            removed_lines=0,
            branch="main",
            repo_root="/tmp",
        )

    def test_generate_returns_messages(self):
        from commitloom.generator import CommitGenerator

        mock_response = MagicMock()
        mock_response.content = [MagicMock()]
        mock_response.content[0].text = '''{
          "messages": [
            {"type": "feat", "scope": "core", "subject": "add new utility function", "body": null, "breaking": false},
            {"type": "chore", "scope": null, "subject": "add utility helper", "body": null, "breaking": false}
          ]
        }'''

        with patch("anthropic.Anthropic") as MockAnthropic:
            instance = MockAnthropic.return_value
            instance.messages.create.return_value = mock_response

            gen = CommitGenerator(api_key="test-key")
            gen.client = instance

            messages = gen.generate(self._make_diff(), CommitConfig())

        self.assertGreater(len(messages), 0)
        self.assertEqual(messages[0].type, CommitType.FEAT)
        self.assertEqual(messages[0].subject, "add new utility function")

    def test_generate_with_scope_override(self):
        from commitloom.generator import CommitGenerator

        mock_response = MagicMock()
        mock_response.content = [MagicMock()]
        mock_response.content[0].text = '{"messages": [{"type": "fix", "scope": null, "subject": "resolve edge case", "body": null, "breaking": false}]}'

        with patch("anthropic.Anthropic"):
            gen = CommitGenerator(api_key="test-key")
            gen.client = MagicMock()
            gen.client.messages.create.return_value = mock_response

            cfg = CommitConfig(scope="parser")
            messages = gen.generate(self._make_diff(), cfg)

        self.assertEqual(messages[0].scope, "parser")


# ─────────────────────────────────────────────
# CLI smoke tests
# ─────────────────────────────────────────────

class TestCLI(unittest.TestCase):

    def test_help_runs(self):
        result = subprocess.run(
            [sys.executable, "-m", "commitloom.cli", "--help"],
            capture_output=True, text=True,
            cwd=os.path.join(os.path.dirname(__file__), "..")
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("commitloom", result.stdout)

    def test_no_api_key_exits_with_error(self):
        env = os.environ.copy()
        env.pop("ANTHROPIC_API_KEY", None)
        result = subprocess.run(
            [sys.executable, "-m", "commitloom.cli"],
            capture_output=True, text=True,
            env=env,
            cwd=os.path.join(os.path.dirname(__file__), "..")
        )
        self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
