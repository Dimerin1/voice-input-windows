# Contributing

Thanks for considering a contribution.

## Setup

Prereqs: Python 3.11+, Windows 10/11. Install [uv](https://github.com/astral-sh/uv) for env management.

```bash
git clone https://github.com/Dimerin1/voice-input-windows
cd voice-input-windows
uv sync
uv run python voice_input.py --help
```

## Quality gate (run locally before opening a PR)

```bash
uv run ruff check .
uv run ruff format --check .
uv run pytest tests/ -m "not requires_deepgram"
bash scripts/audit-slop.sh
bash scripts/audit-moat.sh
```

The same gate runs in CI on every PR (windows-2022, Python 3.11/3.12/3.13).

## Scope

In-scope: Windows hotkey/UX bugs, Deepgram protocol updates, additional argparse flags. Out-of-scope: macOS/Linux ports, GUI settings panel, cloud sync, alternative STT providers (Whisper, AssemblyAI). Open an issue first for non-trivial changes. Conventional Commits. Sign commits if you can. Squash-merge expected.
