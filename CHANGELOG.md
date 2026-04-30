# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-04-30

### Added
- Push-to-talk voice dictation for Windows. Hold a hotkey, speak, release.
- Deepgram Nova-2 streaming via WebSocket with interim and final results.
- Win32 SendInput paste of finalized transcripts into the focused window.
- Clipboard restore after paste (the user's prior clipboard content is preserved).
- argparse flags: `--hotkey`, `--quit-key`, `--watchdog`, `--no-mouse`.
- Configurable via `DEEPGRAM_API_KEY` env var or local `.env` file.
- Single-file Python (~200 lines), MIT licensed.
