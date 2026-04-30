# voice-input-windows

Push-to-talk voice dictation for Windows. Hold a hotkey (default: End key or middle mouse button), speak, release. Audio streams to Deepgram in real time, finalized transcripts get pasted into the focused window via Win32 SendInput.

## Status

Alpha. API may change.

## Install

```bash
pip install voice-input-windows
```

Requires a Deepgram API key in `DEEPGRAM_API_KEY` env var.

## License

MIT
