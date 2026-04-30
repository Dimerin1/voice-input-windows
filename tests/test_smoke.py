"""Smoke tests for voice_input. Mock-mode only, no live Deepgram needed."""

import os
import subprocess
import sys
from pathlib import Path

import pytest


def test_imports():
    """Module imports without raising on the target Python version."""
    import voice_input  # noqa: F401


def test_main_callable():
    """voice_input.main exists and is callable (used by [project.scripts] entry point)."""
    import voice_input

    assert callable(voice_input.main), "voice_input.main is not callable"


def test_help_exits_zero():
    """`python voice_input.py --help` exits 0."""
    voice_input_path = Path(__file__).resolve().parent.parent / "voice_input.py"
    assert voice_input_path.exists(), f"voice_input.py not found at {voice_input_path}"
    result = subprocess.run(
        [sys.executable, str(voice_input_path), "--help"],
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert result.returncode == 0, f"--help exited {result.returncode}; stderr: {result.stderr}"


def test_help_lists_argparse_flags():
    """--help stdout names all four argparse flags from Plan 03-01."""
    voice_input_path = Path(__file__).resolve().parent.parent / "voice_input.py"
    result = subprocess.run(
        [sys.executable, str(voice_input_path), "--help"],
        capture_output=True,
        text=True,
        timeout=15,
    )
    stdout = result.stdout
    for flag in ("--watchdog", "--hotkey", "--quit-key", "--no-mouse"):
        assert flag in stdout, f"--help output missing flag {flag}"


@pytest.mark.requires_deepgram
@pytest.mark.skipif(
    not os.environ.get("DEEPGRAM_API_KEY"),
    reason="DEEPGRAM_API_KEY not set; skipping live Deepgram test.",
)
def test_live_deepgram_placeholder():
    """Placeholder for live integration tests. Skipped in CI (D-07)."""
    pytest.skip("Live integration tests are out-of-scope for v0.1.0 (D-07).")
