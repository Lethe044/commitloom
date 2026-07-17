# commitloom 🧵

**AI-powered commit message generator. Stage your changes, run `commitloom`, done.**

Reads your `git diff --cached`, sends it to Claude, and generates meaningful [Conventional Commits](https://www.conventionalcommits.org/) — then lets you pick, edit, or auto-accept before committing.

```bash
git add .
python -m commitloom.cli
```

---

## Why commitloom?

Writing good commit messages is tedious. Bad commit messages are useless. commitloom fixes both:

- **Reads your actual diff** — not just file names, the real code changes
- **Conventional Commits format** — `feat`, `fix`, `refactor`, `docs`, and more
- **Multiple options** — pick the best one, or edit it
- **Auto-detects scope** — infers the affected area from changed files
- **Recent commit context** — matches the style of your existing history
- **Breaking change detection** — flags `!` and `BREAKING CHANGE` footer automatically
- **Language support** — generate commit messages in any language
- **Pipe-friendly** — `--print-only` for scripting and CI

---

## Quick Start

```bash
git clone https://github.com/Lethe044/commitloom
cd commitloom
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...

# Stage your changes
git add .

# Generate and commit
python -m commitloom.cli
```

### Example session

```
  commitloom 🧵  AI-powered commit messages

  Staged changes
  Branch  : feature/rate-limiting
  Files   : 3
  Lines   : +47 -12
    · src/api/middleware.py
    · tests/test_middleware.py
    · README.md

  Analyzing diff... done.

  Generated commit messages

  [1] feat(api): add rate limiting middleware ← recommended
       Implements token bucket algorithm to prevent API abuse.
  [2] feat(middleware): implement request throttling
  [3] feat: add rate limiting to API layer

  [1-3] select  [e] edit  [c] custom  [q] quit

  Choice: 1

  ✓ Committed: feat(api): add rate limiting middleware
  [feature/rate-limiting 3a7f2d1] feat(api): add rate limiting middleware
```

---

## CLI Reference

```
python -m commitloom.cli [OPTIONS]

Options:
  --unstaged          Use unstaged diff instead of staged
  --scope TEXT        Override auto-detected scope (e.g. --scope api)
  --alternatives N    Number of alternatives to generate (default: 2)
  --emoji             Prepend emoji to commit type (✨ feat, 🐛 fix, etc.)
  --language TEXT     Language for commit messages (default: English)
  --breaking          Mark as breaking change
  --print-only        Print best message and exit — do not commit
  --yes               Auto-accept top recommendation without prompting
  --max-diff N        Max characters of diff to send (default: 8000)
  --model TEXT        Claude model string (default: claude-sonnet-4-6)
  --api-key TEXT      Anthropic API key (or set ANTHROPIC_API_KEY)
```

---

## Commit Types

| Type | When to use |
|---|---|
| `feat` | New feature |
| `fix` | Bug fix |
| `docs` | Documentation only |
| `style` | Formatting, no logic change |
| `refactor` | Code restructuring |
| `perf` | Performance improvement |
| `test` | Adding or fixing tests |
| `build` | Build system or dependencies |
| `ci` | CI/CD configuration |
| `chore` | Other maintenance |
| `revert` | Reverting a commit |

---

## Python API

```python
from commitloom import CommitGenerator, CommitConfig
from commitloom.git import get_staged_diff

diff = get_staged_diff()

config = CommitConfig(
    alternatives=3,
    scope="auth",
    language="English",
)

gen = CommitGenerator()  # reads ANTHROPIC_API_KEY from env
messages = gen.generate(diff, config)

print(messages[0].short())
# feat(auth): add JWT token verification
```

---

## Scripting & CI

```bash
# Get the best message without interaction
MESSAGE=$(python -m commitloom.cli --print-only --yes)
echo "Would commit: $MESSAGE"

# Auto-commit with no prompts
python -m commitloom.cli --yes

# Commit in Turkish
python -m commitloom.cli --language Turkish
```

---

## Running Tests

```bash
python -m pytest tests/ -v
```

All tests run without a real API key — the Claude client is mocked.

---

## Project Structure

```
commitloom/
├── commitloom/
│   ├── __init__.py      # Public API
│   ├── __main__.py      # python -m commitloom entry
│   ├── cli.py           # CLI (argparse)
│   ├── generator.py     # CommitGenerator — calls Claude API
│   ├── git.py           # Git diff reader and commit runner
│   ├── models.py        # CommitMessage, CommitConfig, CommitType
│   ├── prompts.py       # Prompt templates
│   └── ui.py            # Interactive terminal UI
├── tests/
│   └── test_commitloom.py
├── examples/
│   └── demo.py
├── requirements.txt
├── setup.py
└── README.md
```

---

## License

MIT — see [LICENSE](LICENSE).
