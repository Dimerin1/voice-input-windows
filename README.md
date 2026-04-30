# voice-input-windows

Push-to-talk voice dictation for Windows. Hold a hotkey, speak, release. Deepgram streaming + Win32 SendInput paste. Single Python file, ~200 lines, MIT.

[![CI](https://github.com/Dimerin1/voice-input-windows/actions/workflows/ci.yml/badge.svg)](https://github.com/Dimerin1/voice-input-windows/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)

<img src="assets/demo.gif" alt="voice-input-windows demo" />

## What it is

A single-file Python tool that adds push-to-talk dictation to any focused Windows application. Hold the hotkey, speak, release; the script opens a Deepgram WebSocket session, streams 16 kHz PCM, and on every `is_final` result it pastes the transcript into the focused window via Win32 SendInput. Clipboard contents are restored when recording ends.

Push-to-talk dictation tools for Windows are scarce in OSS. Accessibility users, indie developers, and power users all want hold-to-talk on top of cloud STT (Deepgram, Whisper, AssemblyAI). The commercial options run $99-300/yr. This is a 200-line MIT-licensed alternative covering the push-to-talk-only slice.

## Demo

<img src="assets/demo.gif" alt="Holding End to dictate into VS Code" />

Hold the hotkey, speak, release; the transcript pastes into the focused window in real time.

## Install

```bash
# Option 1: pipx (recommended for end users)
pipx install voice-input-windows
```

```bash
# Option 2: uv tool
uv tool install voice-input-windows
```

```bash
# Option 3: pip into a venv
pip install voice-input-windows
```

Plan 03-03 will add scoop/Releases binary install.

## Configure

1. Get a Deepgram API key from https://console.deepgram.com (free tier covers 200+ hrs/month).
2. Set `DEEPGRAM_API_KEY` in your shell environment, or put `DEEPGRAM_API_KEY=...` in a `.env` file next to where `voice_input.py` runs.
3. Run:

   ```bash
   voice-input
   ```

   Default hotkey is the End key. Hold it, speak, release.

4. Pick a different hotkey:

   ```bash
   voice-input --hotkey f24
   ```

   Any [keyboard library](https://github.com/boppreh/keyboard) key name works.

5. Disable the middle-mouse-button hotkey (keyboard hotkey still works):

   ```bash
   voice-input --no-mouse
   ```

6. Daemon mode (exits when the parent process dies):

   ```bash
   voice-input --watchdog
   ```

### Hotkey conflicts

Some hotkeys collide with Windows shortcuts. Pick one that doesn't fight your daily apps.

- **End key** collides with Excel column-jump. Ctrl+End jumps to the last cell with data, and holding End in browse-mode triggers cell navigation. Workaround: `voice-input --hotkey f24`.
- **F-keys** (F1-F12) collide with system shortcuts and per-app help shortcuts (F1 = Help, F5 = Refresh, F11 = Fullscreen). Recommended replacements: F24 (almost never bound), Scroll Lock, Pause/Break.
- Holding the hotkey is intentional (push-to-talk). Tap-to-toggle is not currently supported.

## Troubleshooting

- **"DEEPGRAM_API_KEY not found"**: check the env var (`echo %DEEPGRAM_API_KEY%` in cmd, or `$env:DEEPGRAM_API_KEY` in PowerShell). For a `.env` file install, the file must sit next to `voice_input.py`. For `pipx install`, set `DEEPGRAM_API_KEY` in your shell profile.
- **"Pasted text appears in the wrong window"**: the script captures the foreground window when you press the hotkey. Click the target window first, then press and hold the hotkey.
- **"No transcription appears"**: verify your microphone is the default input device:

  ```bash
  python -c "import sounddevice; print(sounddevice.query_devices(kind='input'))"
  ```

  Then check the Deepgram dashboard for an active connection under Live Sessions.
- **"Antivirus flags the binary"**: false positive on the keyboard/mouse hook DLL. Workaround: install via pipx instead of the binary.

## How it works

A keyboard hook detects the hotkey press. `sounddevice` streams 16 kHz mono PCM into a thread-safe queue. An asyncio WebSocket session to Deepgram Live consumes the queue, sending raw audio frames. On every `is_final` result, the transcript is pasted via clipboard + Ctrl+V (Win32 SendInput), and the user's prior clipboard contents are restored when recording ends. The whole pipeline lives in one file.

## Comparison

Different scope from each. No trash-talk.

- **vs Windows Speech Recognition**: built into Windows, no API key, runs offline. Quality lags behind Deepgram, and the dictation UX is whole-system rather than push-to-talk.
- **vs Dragon NaturallySpeaking**: commercial ($300+), full dictation suite with macros and custom vocabularies. This tool is push-to-talk only, ~200 LOC, MIT.
- **vs Whisper.cpp / faster-whisper**: local STT, runs offline, no streaming. This tool streams to Deepgram for real-time paste while you are still talking.

## Examples

- **Dictate into VS Code**: click the VS Code editor pane, hold End, speak, release. Transcript pastes at the cursor.
- **Dictate into a browser address bar**: click the address bar, hold End, speak, release. Search query pastes; Enter to submit.

## Build from source

```bash
git clone https://github.com/Dimerin1/voice-input-windows
cd voice-input-windows
uv sync
uv run python voice_input.py --help
```

## License

MIT.
