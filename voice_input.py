"""
voice-input-windows — push-to-talk voice dictation for Windows.

Hold END key or middle mouse button to record. Audio streams to Deepgram
in real time. Finalized transcripts paste into the focused window via
Win32 SendInput. Press Ctrl+Alt+Q to quit.
"""

import argparse
import asyncio
import ctypes
import ctypes.wintypes
import json
import os
import queue
import sys
import threading
import time

import keyboard
import mouse
import numpy as np
import pyperclip
import sounddevice as sd
import websockets

# Win32 constants and structures
user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
VK_MENU = 0x12
VK_SHIFT = 0x10
VK_CONTROL = 0x11
VK_V = 0x56


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", ctypes.c_ushort),
        ("wScan", ctypes.c_ushort),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
    ]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", ctypes.c_long),
        ("dy", ctypes.c_long),
        ("mouseData", ctypes.c_ulong),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", ctypes.c_ulong),
        ("wParamL", ctypes.c_ushort),
        ("wParamH", ctypes.c_ushort),
    ]


class _INPUT_UNION(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT), ("hi", HARDWAREINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", ctypes.c_ulong), ("union", _INPUT_UNION)]


def _key_event(vk, up=False):
    inp = INPUT()
    inp.type = INPUT_KEYBOARD
    inp.union.ki.wVk = vk
    inp.union.ki.dwFlags = KEYEVENTF_KEYUP if up else 0
    return inp


def send_ctrl_v():
    """Ctrl+V via SendInput, releasing Alt/Shift first to avoid interference."""
    events = [
        _key_event(VK_MENU, up=True),
        _key_event(VK_SHIFT, up=True),
        _key_event(VK_CONTROL),
        _key_event(VK_V),
        _key_event(VK_V, up=True),
        _key_event(VK_CONTROL, up=True),
    ]
    arr = (INPUT * len(events))(*events)
    user32.SendInput(len(events), arr, ctypes.sizeof(INPUT))


def get_foreground_window():
    return user32.GetForegroundWindow()


def set_foreground_window(hwnd):
    if hwnd:
        user32.SetForegroundWindow(hwnd)


def is_process_alive(pid):
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    STILL_ACTIVE = 259
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return False
    exit_code = ctypes.wintypes.DWORD()
    kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code))
    kernel32.CloseHandle(handle)
    return exit_code.value == STILL_ACTIVE


# Config
try:
    from dotenv import load_dotenv

    load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))
except ImportError:
    pass

DEEPGRAM_API_KEY = os.environ.get("DEEPGRAM_API_KEY", "")
SAMPLE_RATE = 16000
CHANNELS = 1

# State
recording = False
active_session = None
source_window = None
state_lock = threading.Lock()
audio_queue = queue.Queue()
paste_lock = threading.Lock()


audio_chunk_count = 0


def audio_callback(indata, frames, time_info, status):
    global audio_chunk_count
    if recording:
        audio_chunk_count += 1
        audio_queue.put((indata * 32767).astype(np.int16).tobytes())


def paste_text(text, target_hwnd):
    """Paste text into the target window."""
    with paste_lock:
        set_foreground_window(target_hwnd)
        time.sleep(0.05)
        pyperclip.copy(text)
        send_ctrl_v()
        time.sleep(0.1)


# Live streaming session
class LiveSession:
    def __init__(self, target_hwnd):
        self.target_hwnd = target_hwnd
        self.loop = None
        self.thread = None
        self._stop = threading.Event()
        self._has_output = False
        self._saved_clipboard = ""

    def start(self):
        try:
            self._saved_clipboard = pyperclip.paste()
        except Exception:
            self._saved_clipboard = ""
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def stop(self):
        self._stop.set()

    def finish(self):
        if self.thread:
            self.thread.join(timeout=5)
        try:
            pyperclip.copy(self._saved_clipboard)
        except Exception:
            pass

    def _run(self):
        loop = asyncio.new_event_loop()
        self.loop = loop
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(self._stream())
        except Exception as e:
            print(f"Stream error: {e}")
        finally:
            loop.close()

    async def _stream(self):
        url = (
            "wss://api.deepgram.com/v1/listen"
            f"?model=nova-2&language=en&smart_format=true&punctuate=true"
            f"&interim_results=true&encoding=linear16&sample_rate={SAMPLE_RATE}"
        )
        headers = {"Authorization": f"Token {DEEPGRAM_API_KEY}"}
        try:
            # websockets v11-12 uses extra_headers, v13+ uses additional_headers
            import inspect

            ws_params = inspect.signature(websockets.connect).parameters
            header_kwarg = (
                "additional_headers" if "additional_headers" in ws_params else "extra_headers"
            )
            async with websockets.connect(url, **{header_kwarg: headers}) as ws:
                print("  [WS connected]")
                sender = asyncio.create_task(self._send_audio(ws))
                receiver = asyncio.create_task(self._receive_results(ws))
                await asyncio.gather(sender, receiver)
                print("  [WS closed]")
        except Exception as e:
            print(f"WebSocket error: {e}")

    async def _send_audio(self, ws):
        loop = asyncio.get_event_loop()
        while not self._stop.is_set():
            try:
                chunk = await loop.run_in_executor(None, lambda: audio_queue.get(timeout=0.1))
                await ws.send(chunk)
            except queue.Empty:
                continue
            except Exception:
                break
        # Drain remaining
        while not audio_queue.empty():
            try:
                await ws.send(audio_queue.get_nowait())
            except Exception:
                break
        await ws.send(json.dumps({"type": "CloseStream"}))

    async def _receive_results(self, ws):
        last_final = ""
        async for msg in ws:
            data = json.loads(msg)
            if data.get("type") != "Results":
                continue
            alt = data.get("channel", {}).get("alternatives", [{}])[0]
            transcript = alt.get("transcript", "")
            is_final = data.get("is_final", False)
            if not transcript:
                continue
            if is_final:
                if transcript == last_final:
                    continue
                last_final = transcript
                sep = " " if self._has_output else ""
                paste_text(sep + transcript, self.target_hwnd)
                self._has_output = True
                print(f"  >> {transcript}")
            else:
                print(f"  ... {transcript}", end="\r")


# Start / Stop recording
def start_recording():
    global recording, source_window, active_session
    with state_lock:
        if recording or active_session:
            return
        source_window = get_foreground_window()
        while not audio_queue.empty():
            audio_queue.get_nowait()
        recording = True

    global audio_chunk_count
    audio_chunk_count = 0
    print("Recording...")
    session = LiveSession(source_window)
    with state_lock:
        active_session = session
    session.start()


def stop_recording():
    global recording, active_session
    with state_lock:
        if not recording and not active_session:
            return
        recording = False
        session = active_session
        active_session = None

    if session:
        session.stop()

        def cleanup():
            session.finish()
            print(f"\nDone. (audio chunks: {audio_chunk_count})")

        threading.Thread(target=cleanup, daemon=True).start()


# Mouse handler
def on_mouse_event(event):
    if not isinstance(event, mouse.ButtonEvent) or event.button != "middle":
        return
    if event.event_type == "down":
        start_recording()
    elif event.event_type == "up":
        stop_recording()


# Watchdog (opt-in via --watchdog)
def parent_watchdog():
    parent_pid = os.getppid()
    while True:
        time.sleep(3)
        if not is_process_alive(parent_pid):
            print("Parent process gone, exiting.")
            os._exit(0)


def _build_arg_parser():
    parser = argparse.ArgumentParser(
        prog="voice-input",
        description="Push-to-talk voice dictation for Windows. Hold a hotkey, speak, release.",
    )
    parser.add_argument(
        "--watchdog",
        action="store_true",
        help="Exit if the parent process dies. Useful when launched as a daemon. Off by default.",
    )
    parser.add_argument(
        "--hotkey",
        default="end",
        help="Keyboard hotkey to hold for recording. Default: end. Examples: f24, scroll lock, pause.",
    )
    parser.add_argument(
        "--quit-key",
        default="ctrl+alt+q",
        help="Key combo to quit. Default: ctrl+alt+q.",
    )
    parser.add_argument(
        "--no-mouse",
        action="store_true",
        help="Disable middle-mouse-button hotkey. Keyboard hotkey still works.",
    )
    return parser


# Main
def main():
    parser = _build_arg_parser()
    args = parser.parse_args()

    if not DEEPGRAM_API_KEY:
        print("DEEPGRAM_API_KEY not found.")
        print("Set DEEPGRAM_API_KEY in env or in a .env file next to voice_input.py.")
        sys.exit(1)

    if args.watchdog:
        threading.Thread(target=parent_watchdog, daemon=True).start()

    dev_info = sd.query_devices(kind="input")
    print("=" * 50)
    print("  voice-input-windows (LIVE)")
    print(f"  Input: {dev_info['name']}")
    print(
        f"  Hold [{args.hotkey.upper()}]"
        + ("" if args.no_mouse else " or [MIDDLE MOUSE]")
        + " to talk"
    )
    print(f"  Press [{args.quit_key.upper()}] to quit")
    print("=" * 50)

    stream = sd.InputStream(
        samplerate=SAMPLE_RATE,
        channels=CHANNELS,
        dtype="float32",
        callback=audio_callback,
        blocksize=1024,
    )
    stream.start()

    # Hotkey - hold to talk (suppress repeats)
    _hotkey_held = False

    def _hotkey_handler(e):
        nonlocal _hotkey_held
        if e.event_type == "down":
            if not _hotkey_held:
                _hotkey_held = True
                start_recording()
        else:
            _hotkey_held = False
            stop_recording()

    keyboard.hook_key(args.hotkey, _hotkey_handler)

    # Mouse middle button - hold to talk
    if not args.no_mouse:
        mouse.hook(on_mouse_event)

    keyboard.wait(args.quit_key)
    if not args.no_mouse:
        mouse.unhook_all()
    stream.stop()
    stream.close()
    print("Bye.")


if __name__ == "__main__":
    main()
