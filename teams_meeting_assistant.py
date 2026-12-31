r"""
================================================================================
🎙️ TEAMS STEALTH ASSISTANT — FINAL (100% PORTABLE, ZERO TASKBAR ICON, CLEAN AI)
================================================================================
100% Office-Laptop Ready (Zero Chrome, Zero Ollama, Zero Install, 0₹ FREE):
  1. 👻 Zero Taskbar Icon (WS_EX_TOOLWINDOW) + 🛡️ Hidden from Screen Share
     (WDA_EXCLUDEFROMCAPTURE) — neither the window nor its Taskbar icon shows!
  2. 🔎 Direct Single-Line Reply from Google Public AI (NO Google Logo/UI!):
     Hidden background Edge WebView2 fetches the reply from Google Public AI
     (google.com/search?udm=50&q=...) and puts ONLY the clean, human-sounding
     single-line English reply right in the bottom box (plus 1-click Copy &
     Ctrl+Shift+G Instant Clipboard Polish!).
  3. Compact Single-Row Scrollable Quick Prompts + Removed Bottom Status Bar
     so maximum vertical space goes to Live Captions & Polished Replies.
  4. 👥 Exact Teams Desktop Captions WITH Speaker Names & Initials ([US], [CS])
     + Windows Live Captions (Win+Ctrl+L) + Mention Flash & Headphone Ping.
  5. Manual Start Only + AI OFF by default + 100% self-contained .\portable_python\.
================================================================================
"""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wintypes
import difflib
import io
import json
import math
import os
import queue
import re
import struct
import subprocess
import sys
import threading
import time
import urllib.parse
import wave
import webbrowser
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Tuple

# Ensure Tcl/Tk paths resolve strictly from .\portable_python\ on ANY PC
_APP_DIR = Path(__file__).resolve().parent
_PORTABLE_PY = _APP_DIR / "portable_python"
if _PORTABLE_PY.exists():
    _tcl_dir = _PORTABLE_PY / "tcl" / "tcl8.6"
    _tk_dir = _PORTABLE_PY / "tcl" / "tk8.6"
    if _tcl_dir.exists():
        os.environ.setdefault("TCL_LIBRARY", str(_tcl_dir))
    if _tk_dir.exists():
        os.environ.setdefault("TK_LIBRARY", str(_tk_dir))

import comtypes
import customtkinter as ctk
import pyperclip
from pywinauto import Desktop

try:
    from google import genai
except Exception:
    genai = None

try:
    import winsound
except ImportError:
    winsound = None


# ==============================================================================
# CONSTANTS, WIN32 FLAGS, PROMPTS & CONFIG
# ==============================================================================
APP_DIR = _APP_DIR
CONFIG_FILE = APP_DIR / "assistant_config.json"
LOGS_DIR = APP_DIR / "Meetings_Transcripts"
WEBVIEW_HELPER_SCRIPT = APP_DIR / "ai_webview_pane.py"

WDA_NONE = 0x00000000
WDA_EXCLUDEFROMCAPTURE = 0x00000011

GWL_EXSTYLE = -20
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_APPWINDOW = 0x00040000
SW_HIDE = 0
SW_SHOW = 5
SWP_NOMOVE = 0x0002
SWP_NOSIZE = 0x0001
SWP_NOZORDER = 0x0004
SWP_FRAMECHANGED = 0x0020

MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_NOREPEAT = 0x4000
WM_HOTKEY = 0x0312
WM_QUIT = 0x0012
HOTKEY_ID_BOSS = 101     # Ctrl + Shift + H
HOTKEY_ID_POLISH = 102   # Ctrl + Shift + G

CAPTURE_MODES = [
    "Teams Desktop (With Speaker Names)",
    "Auto (Teams Desktop + Win Captions)",
    "Win Live Captions (Win+Ctrl+L)",
]

AI_ENGINES = [
    "🔎 Google Public AI (Clean Reply - 0₹, No Key)",
    "🔑 Gemini API (0₹ Free Tier - Instant)",
]

GEMINI_MODELS = [
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-2.5-pro",
]

CREATE_NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0
GOOGLE_PUBLIC_AI_BASE = "https://www.google.com/search?udm=50&q="
MAX_GOOGLE_URL_QUERY_CHARS = 1500

TAB_CAPTIONS_NAME = "📝 1. Live Captions"
TAB_AI_NAME = "✨ 2. AI Reply"

HUMAN_TONE_RULE = (
    "Make it sound 100% like a real human colleague messaging naturally on Microsoft Teams — "
    "NOT like AI. Avoid robotic buzzwords or stiff AI clichés (no 'Certainly', 'Rest assured', "
    "'I hope this finds you well'). Understand Hinglish, Hindi, or broken English naturally. "
    "Output ONLY the single polished English reply with no intro, tips, or follow-up questions."
)

DEFAULT_PROMPTS = [
    {
        "label": "✅ Grammar + Pro (Short)",
        "prompt": (
            "Correct grammar and rewrite professionally in short, clear, natural English. "
            f"{HUMAN_TONE_RULE}"
        ),
    },
    {
        "label": "🌐 Hinglish → English",
        "prompt": (
            "Translate and rewrite this Hinglish/Hindi message into short, clear, natural "
            f"workplace English. {HUMAN_TONE_RULE}"
        ),
    },
    {
        "label": "🤝 Polite & Friendly",
        "prompt": (
            "Rewrite this in a polite, warm, natural professional tone in short, clear English "
            f"for a team chat. {HUMAN_TONE_RULE}"
        ),
    },
    {
        "label": "📋 Bullet Update",
        "prompt": (
            "Convert this into crisp, short, natural bullet points for a Teams status update. "
            f"{HUMAN_TONE_RULE}"
        ),
    },
    {
        "label": "⏳ Checking / Update",
        "prompt": (
            "Rewrite cleanly to say I am working on it / checking it and will update shortly. "
            f"Keep it very short and human. {HUMAN_TONE_RULE}"
        ),
    },
]

WIN_CAPTION_UI_NOISE = {
    "live captions",
    "ready to caption",
    "ready to caption in english (united states)",
    "ready to caption in english (india)",
    "settings",
    "close",
    "position",
    "caption language",
    "preferences",
    "caption style",
    "microphone",
    "include microphone audio",
}

TEAMS_UI_NOISE = {
    "captions",
    "live captions",
    "more",
    "leave",
    "mic",
    "camera",
    "share",
    "react",
    "chat",
    "people",
    "pop out",
    "take control",
    "close",
    "settings",
    "caption settings",
    "language",
    "spoken language",
}


# ==============================================================================
# HIDDEN BACKGROUND WEBVIEW2 BRIDGE (DIRECT CLEAN SINGLE-LINE REPLY!)
# ==============================================================================
def build_google_public_ai_url(prompt: str) -> Tuple[str, bool]:
    compact = re.sub(r"\s+", " ", prompt).strip()
    if len(compact) <= MAX_GOOGLE_URL_QUERY_CHARS:
        return GOOGLE_PUBLIC_AI_BASE + urllib.parse.quote_plus(compact), True
    return "https://www.google.com/search?udm=50", False


class HiddenWebViewBridge:
    def __init__(self, on_event) -> None:
        self.on_event = on_event
        self.proc: Optional[subprocess.Popen] = None
        self.ready = False
        self._lock = threading.Lock()
        self._pending_cmds: List[dict] = []

    def is_running(self) -> bool:
        return self.proc is not None and self.proc.poll() is None

    def start(self, parent_hwnd: int, stealth: bool) -> bool:
        if self.is_running():
            return True
        if not WEBVIEW_HELPER_SCRIPT.exists():
            return False

        py_exe = _PORTABLE_PY / "pythonw.exe"
        if not py_exe.exists():
            py_exe = _PORTABLE_PY / "python.exe"
        if not py_exe.exists():
            py_exe = Path(sys.executable)

        try:
            self.ready = False
            self.proc = subprocess.Popen(
                [str(py_exe), str(WEBVIEW_HELPER_SCRIPT)],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
                creationflags=CREATE_NO_WINDOW,
                cwd=str(APP_DIR),
            )
            threading.Thread(target=self._reader_loop, daemon=True).start()
            self.send({"cmd": "attach", "parent_hwnd": int(parent_hwnd), "stealth": bool(stealth)})
            return True
        except Exception as exc:
            self.on_event({"event": "bridge_error", "message": str(exc)})
            return False

    def _reader_loop(self) -> None:
        proc = self.proc
        if not proc or not proc.stdout:
            return
        try:
            for line in proc.stdout:
                line = line.strip()
                if not line:
                    continue
                try:
                    evt = json.loads(line)
                except Exception:
                    continue
                if evt.get("event") == "ready":
                    self.ready = True
                    self._flush_pending()
                self.on_event(evt)
        except Exception:
            pass
        finally:
            self.ready = False

    def _flush_pending(self) -> None:
        with self._lock:
            queued = list(self._pending_cmds)
            self._pending_cmds.clear()
        for cmd in queued:
            self._write_now(cmd)

    def _write_now(self, payload: dict) -> None:
        proc = self.proc
        if not proc or proc.poll() is not None or not proc.stdin:
            return
        try:
            proc.stdin.write(json.dumps(payload, ensure_ascii=False) + "\n")
            proc.stdin.flush()
        except Exception:
            pass

    def send(self, payload: dict) -> None:
        if not self.is_running():
            return
        if not self.ready and payload.get("cmd") != "quit":
            with self._lock:
                if payload.get("cmd") == "bounds":
                    self._pending_cmds = [c for c in self._pending_cmds if c.get("cmd") != "bounds"]
                self._pending_cmds.append(payload)
            return
        self._write_now(payload)

    def stop(self) -> None:
        if not self.is_running():
            return
        try:
            self._write_now({"cmd": "quit"})
            if self.proc:
                self.proc.wait(timeout=1.2)
        except Exception:
            try:
                if self.proc:
                    self.proc.terminate()
            except Exception:
                pass
        finally:
            self.proc = None
            self.ready = False


# ==============================================================================
# SOFT HEADPHONE CHIME GENERATOR
# ==============================================================================
def _build_chime_wav(tones: List[Tuple[float, float]], volume: float = 0.22) -> bytes:
    sample_rate = 22050
    frames = bytearray()
    for freq, dur in tones:
        n_samples = int(sample_rate * dur)
        fade = max(1, int(sample_rate * 0.015))
        for i in range(n_samples):
            env = 1.0
            if i < fade:
                env = i / fade
            elif i > n_samples - fade:
                env = (n_samples - i) / fade
            val = math.sin(2.0 * math.pi * freq * (i / sample_rate)) * volume * env
            frames.extend(struct.pack("<h", int(val * 32767)))

    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(bytes(frames))
    return buf.getvalue()


MENTION_CHIME_WAV = _build_chime_wav([(880.0, 0.09), (1174.66, 0.14)], volume=0.22)
POLISH_DONE_WAV = _build_chime_wav([(659.25, 0.07), (987.77, 0.10)], volume=0.16)


def play_chime_async(wav_bytes: bytes) -> None:
    if winsound is None:
        return
    try:
        winsound.PlaySound(wav_bytes, winsound.SND_MEMORY | winsound.SND_ASYNC)
    except Exception:
        pass


# ==============================================================================
# SPEAKER INITIALS & CAPTION STORE (TEAMS STYLE)
# ==============================================================================
def get_speaker_initials(speaker: str) -> str:
    s = speaker.strip()
    if not s or s.startswith("📝"):
        return "📝"
    if "," in s:
        parts = [p.strip() for p in s.split(",") if p.strip()]
        if len(parts) >= 2:
            return (parts[1][0] + parts[0][0]).upper()
    words = [w for w in re.split(r"[\s._-]+", s) if w and w[0].isalnum()]
    if len(words) >= 2:
        return (words[0][0] + words[-1][0]).upper()
    if len(words) == 1:
        return words[0][:2].upper()
    return "SP"


@dataclass
class CaptionEntry:
    entry_id: int
    timestamp: str
    speaker: str
    text: str
    updated_at: float = field(default_factory=time.time)
    is_mention: bool = False


class RollingCaptionBuffer:
    def __init__(self) -> None:
        self.last_raw: str = ""

    def reset(self) -> None:
        self.last_raw = ""

    def extract_updates(self, raw_text: str) -> List[Tuple[str, str]]:
        cleaned = re.sub(r"\r\n?", "\n", raw_text).strip()
        if not cleaned:
            return []
        lines = [re.sub(r"\s+", " ", ln).strip() for ln in cleaned.split("\n") if ln.strip()]
        filtered = [ln for ln in lines if ln.lower() not in WIN_CAPTION_UI_NOISE and len(ln) >= 2]
        if not filtered:
            return []
        joined = "\n".join(filtered)
        if joined == self.last_raw:
            return []
        self.last_raw = joined

        items: List[Tuple[str, str]] = []
        for ln in filtered:
            m = re.match(r"^([A-Za-z][A-Za-z0-9 ,._-]{1,32}):\s+(.+)$", ln)
            if m:
                items.append((m.group(1).strip(), m.group(2).strip()))
            else:
                for p in re.split(r"(?<=[.!?])\s+", ln):
                    p = p.strip()
                    if len(p) >= 2:
                        items.append(("Live Caption", p))
        return items


class CaptionStore:
    def __init__(self) -> None:
        self.entries: List[CaptionEntry] = []
        self.keywords: List[str] = []
        self.log_path: Optional[Path] = None
        self._next_id = 1
        self._alerted_ids: set[int] = set()

    def set_keywords(self, raw_keywords: str) -> None:
        self.keywords = [k.strip().lower() for k in raw_keywords.split(",") if k.strip()]
        for entry in self.entries:
            entry.is_mention = self._check_mention(entry.speaker, entry.text)

    def _check_mention(self, speaker: str, text: str) -> bool:
        if not self.keywords:
            return False
        haystack = f"{speaker} {text}".lower()
        return any(kw in haystack for kw in self.keywords)

    def start_new_log(self) -> Path:
        LOGS_DIR.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        self.log_path = LOGS_DIR / f"Meeting_{stamp}.txt"
        self._flush_to_disk()
        return self.log_path

    def clear(self) -> None:
        self.entries.clear()
        self._alerted_ids.clear()
        self.log_path = None

    def ingest(self, speaker: str, text: str, force_new: bool = False) -> Tuple[bool, bool]:
        speaker = re.sub(r"\s+", " ", speaker).strip() or "Speaker"
        text = re.sub(r"\s+", " ", text).strip()
        if not text:
            return False, False

        now = time.time()
        changed = False
        target_entry: Optional[CaptionEntry] = None

        if not force_new:
            for entry in reversed(self.entries[-15:]):
                if entry.speaker.lower() != speaker.lower():
                    continue
                old_low = entry.text.lower()
                new_low = text.lower()
                if old_low == new_low:
                    return False, False
                if len(new_low) >= 12 and new_low in old_low:
                    return False, False

                if now - entry.updated_at <= 50:
                    if new_low.startswith(old_low) or (len(old_low) >= 14 and old_low in new_low):
                        entry.text = text
                        entry.updated_at = now
                        entry.is_mention = self._check_mention(entry.speaker, entry.text)
                        target_entry = entry
                        changed = True
                        break
                    prefix_len = min(len(old_low), len(new_low), 26)
                    if prefix_len >= 10:
                        sim = difflib.SequenceMatcher(None, old_low[:prefix_len], new_low[:prefix_len]).ratio()
                        if sim >= 0.78 and len(new_low) >= len(old_low) - 6:
                            entry.text = text
                            entry.updated_at = now
                            entry.is_mention = self._check_mention(entry.speaker, entry.text)
                            target_entry = entry
                            changed = True
                            break

        if not changed:
            ts = datetime.now().strftime("%H:%M:%S")
            target_entry = CaptionEntry(
                entry_id=self._next_id,
                timestamp=ts,
                speaker=speaker,
                text=text,
                updated_at=now,
                is_mention=self._check_mention(speaker, text),
            )
            self._next_id += 1
            self.entries.append(target_entry)
            changed = True

        new_mention_alert = False
        if target_entry and target_entry.is_mention and target_entry.entry_id not in self._alerted_ids:
            self._alerted_ids.add(target_entry.entry_id)
            new_mention_alert = True

        if changed:
            if self.log_path is None:
                self.start_new_log()
            else:
                self._flush_to_disk()

        return changed, new_mention_alert

    def _flush_to_disk(self) -> None:
        if not self.log_path:
            return
        lines = [
            f"=== Team Meeting Live Captions ({datetime.now().strftime('%Y-%m-%d %H:%M')}) ===",
            "",
        ]
        for e in self.entries:
            flag = " [MENTION]" if e.is_mention else ""
            lines.append(f"[{e.timestamp}]{flag} {e.speaker}: {e.text}")
        tmp_path = self.log_path.with_suffix(".tmp")
        tmp_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        tmp_path.replace(self.log_path)

    def get_recent_context(self, limit: int = 8) -> str:
        if not self.entries:
            return ""
        return "\n".join(f"[{e.timestamp}] {e.speaker}: {e.text}" for e in self.entries[-limit:])

    def get_full_transcript(self) -> str:
        return "\n".join(f"[{e.timestamp}] {e.speaker}: {e.text}" for e in self.entries)

    def mention_count(self) -> int:
        return sum(1 for e in self.entries if e.is_mention)


# ==============================================================================
# WINDOWS NATIVE HELPERS: STEALTH, TASKBAR-HIDE, PROCESS NAME & HOTKEYS
# ==============================================================================
def get_toplevel_hwnd(window: ctk.CTk | ctk.CTkToplevel) -> int:
    if sys.platform != "win32":
        return 0
    try:
        window.update_idletasks()
        return int(ctypes.windll.user32.GetParent(window.winfo_id()) or window.winfo_id())
    except Exception:
        return 0


def set_window_stealth(window: ctk.CTk | ctk.CTkToplevel, enable: bool = True) -> bool:
    if sys.platform != "win32":
        return False
    try:
        hwnd = get_toplevel_hwnd(window)
        if not hwnd:
            return False
        return bool(ctypes.windll.user32.SetWindowDisplayAffinity(hwnd, WDA_EXCLUDEFROMCAPTURE if enable else WDA_NONE))
    except Exception:
        return False


def set_window_hide_taskbar(window: ctk.CTk | ctk.CTkToplevel, hide: bool = True, stealth: bool = True) -> bool:
    """
    Hides or shows the window's icon on the Windows Taskbar using WS_EX_TOOLWINDOW.
    Uses Tk's own withdraw()/deiconify() so Tcl/Tk's WndProc always runs with the GIL held!
    """
    if sys.platform != "win32":
        return False
    try:
        hwnd = get_toplevel_hwnd(window)
        if not hwnd:
            return False
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        get_wl = user32.GetWindowLongPtrW if hasattr(user32, "GetWindowLongPtrW") else user32.GetWindowLongW
        set_wl = user32.SetWindowLongPtrW if hasattr(user32, "SetWindowLongPtrW") else user32.SetWindowLongW
        get_wl.argtypes = [wintypes.HWND, ctypes.c_int]
        get_wl.restype = ctypes.c_ssize_t
        set_wl.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
        set_wl.restype = ctypes.c_ssize_t
        user32.SetWindowDisplayAffinity.argtypes = [wintypes.HWND, wintypes.DWORD]
        user32.SetWindowDisplayAffinity.restype = wintypes.BOOL

        ex = get_wl(hwnd, GWL_EXSTYLE)
        new_ex = ((ex | WS_EX_TOOLWINDOW) & ~WS_EX_APPWINDOW) if hide else ((ex & ~WS_EX_TOOLWINDOW) | WS_EX_APPWINDOW)
        if new_ex != ex:
            window.withdraw()
            window.update_idletasks()
            set_wl(hwnd, GWL_EXSTYLE, new_ex)
            window.deiconify()
            window.update_idletasks()

        user32.SetWindowDisplayAffinity(hwnd, WDA_EXCLUDEFROMCAPTURE if stealth else WDA_NONE)
        return True
    except Exception:
        return False


def get_process_name_for_hwnd(hwnd: int) -> str:
    if sys.platform != "win32" or not hwnd:
        return ""
    try:
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(wintypes.HWND(hwnd), ctypes.byref(pid))
        if not pid.value:
            return ""
        hproc = kernel32.OpenProcess(0x1000, False, pid.value)
        if not hproc:
            return ""
        try:
            buf = ctypes.create_unicode_buffer(512)
            size = wintypes.DWORD(len(buf))
            if kernel32.QueryFullProcessImageNameW(hproc, 0, buf, ctypes.byref(size)):
                return Path(buf.value).name.lower()
        finally:
            kernel32.CloseHandle(hproc)
    except Exception:
        pass
    return ""


def launch_windows_live_captions() -> bool:
    if sys.platform != "win32":
        return False
    try:
        sys_dir = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "LiveCaptions.exe"
        if sys_dir.exists():
            subprocess.Popen([str(sys_dir)], creationflags=CREATE_NO_WINDOW)
            return True
    except Exception:
        pass
    try:
        user32 = ctypes.windll.user32
        for vk in (0x5B, 0x11, 0x4C):
            user32.keybd_event(vk, 0, 0, 0)
        time.sleep(0.05)
        for vk in (0x4C, 0x11, 0x5B):
            user32.keybd_event(vk, 0, 0x0002, 0)
        return True
    except Exception:
        return False


class GlobalHotkeyListener:
    def __init__(self, on_boss_key, on_instant_polish) -> None:
        self.on_boss_key = on_boss_key
        self.on_instant_polish = on_instant_polish
        self._thread: Optional[threading.Thread] = None
        self._thread_id: Optional[int] = None
        self.registered_boss = False
        self.registered_polish = False

    def start(self) -> None:
        if sys.platform != "win32":
            return
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self) -> None:
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
        user32.RegisterHotKey.restype = wintypes.BOOL
        user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
        user32.UnregisterHotKey.restype = wintypes.BOOL
        user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
        user32.GetMessageW.restype = wintypes.BOOL

        self._thread_id = kernel32.GetCurrentThreadId()
        self.registered_boss = bool(
            user32.RegisterHotKey(None, HOTKEY_ID_BOSS, MOD_CONTROL | MOD_SHIFT | MOD_NOREPEAT, ord("H"))
        )
        self.registered_polish = bool(
            user32.RegisterHotKey(None, HOTKEY_ID_POLISH, MOD_CONTROL | MOD_SHIFT | MOD_NOREPEAT, ord("G"))
        )

        msg = wintypes.MSG()
        try:
            while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                if msg.message == WM_HOTKEY:
                    if msg.wParam == HOTKEY_ID_BOSS:
                        self.on_boss_key()
                    elif msg.wParam == HOTKEY_ID_POLISH:
                        self.on_instant_polish()
        finally:
            if self.registered_boss:
                user32.UnregisterHotKey(None, HOTKEY_ID_BOSS)
            if self.registered_polish:
                user32.UnregisterHotKey(None, HOTKEY_ID_POLISH)

    def stop(self) -> None:
        if sys.platform == "win32" and self._thread_id:
            try:
                user32 = ctypes.WinDLL("user32", use_last_error=True)
                user32.PostThreadMessageW.argtypes = [wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
                user32.PostThreadMessageW.restype = wintypes.BOOL
                user32.PostThreadMessageW(self._thread_id, WM_QUIT, 0, 0)
            except Exception:
                pass


# ==============================================================================
# TEAMS DESKTOP (PROCESS-BASED, SPEAKER NAME + TEXT) & WIN CAPTIONS SCRAPER
# ==============================================================================
def _is_avatar_initials(text: str) -> bool:
    return bool(re.fullmatch(r"[A-Z]{1,3}", text.strip()))


def _looks_like_speaker_name(text: str) -> bool:
    s = text.strip()
    if not (2 <= len(s) <= 55):
        return False
    if s.lower() in TEAMS_UI_NOISE or _is_avatar_initials(s):
        return False
    if any(ch in s for ch in ("?", "!", ";")):
        return False
    if s.endswith(".") or len(s.split()) > 6:
        return False
    return bool(re.search(r"[A-Za-z]", s))


class UIACaptionScraper:
    def __init__(self, own_title_prefix: str = "Teams Stealth Assistant") -> None:
        self.own_title_prefix = own_title_prefix
        self.rolling_buf = RollingCaptionBuffer()

    def reset(self) -> None:
        self.rolling_buf.reset()

    def find_teams_windows(self) -> List[Tuple[str, object]]:
        found = []
        try:
            windows = Desktop(backend="uia").windows()
        except Exception:
            return found

        for w in windows:
            try:
                title = (w.window_text() or "").strip()
                if title.startswith(self.own_title_prefix):
                    continue
                hwnd = getattr(w, "handle", 0) or 0
                proc_name = get_process_name_for_hwnd(hwnd)
                cls = (w.class_name() or "").strip()
                low_title = title.lower()
                if (
                    proc_name in ("ms-teams.exe", "teams.exe", "ms-teamsupdate.exe")
                    or "teamswebview" in cls.lower()
                    or "microsoft teams" in low_title
                    or "| teams" in low_title
                ):
                    found.append((f"{title or 'Teams Window'} ({proc_name or cls})", w))
            except Exception:
                continue
        return found

    @staticmethod
    def _extract_from_caption_container(container) -> List[Tuple[str, str]]:
        items: List[Tuple[str, str]] = []
        seen = set()

        def _add(sp: str, tx: str) -> None:
            sp = re.sub(r"\s+", " ", sp).strip() or "Speaker"
            tx = re.sub(r"\s+", " ", tx).strip()
            if not tx or tx.lower() in TEAMS_UI_NOISE or _is_avatar_initials(tx) or tx.lower() == sp.lower():
                return
            key = (sp, tx)
            if key not in seen:
                seen.add(key)
                items.append(key)

        try:
            row_candidates = container.descendants(control_type="ListItem") or container.descendants(control_type="Group")
            for row in row_candidates:
                try:
                    author = ""
                    caption_parts: List[str] = []
                    for sub in row.descendants():
                        try:
                            info = sub.element_info
                            aid = (getattr(info, "automation_id", "") or "").lower()
                            ctype = (getattr(info, "control_type", "") or "").lower()
                            txt = (getattr(info, "name", "") or "").strip()
                            if not txt or _is_avatar_initials(txt) or txt.lower() in TEAMS_UI_NOISE:
                                continue
                            if "author" in aid or "speaker" in aid:
                                author = txt
                            elif "caption-text" in aid or "closed-caption-text" in aid:
                                caption_parts.append(txt)
                            elif ctype == "text":
                                if not author and _looks_like_speaker_name(txt):
                                    author = txt
                                else:
                                    caption_parts.append(txt)
                        except Exception:
                            continue

                    if caption_parts:
                        _add(author or "Speaker", " ".join(dict.fromkeys(caption_parts)))
                    else:
                        row_name = (getattr(row.element_info, "name", "") or "").strip()
                        if "\n" in row_name:
                            lines = [x.strip() for x in row_name.splitlines() if x.strip() and not _is_avatar_initials(x)]
                            if len(lines) >= 2:
                                _add(lines[0], " ".join(lines[1:]))
                except Exception:
                    continue
        except Exception:
            pass

        if items:
            return items

        try:
            last_author = "Speaker"
            for el in container.descendants():
                try:
                    info = el.element_info
                    aid = (getattr(info, "automation_id", "") or "").lower()
                    ctype = (getattr(info, "control_type", "") or "").lower()
                    txt = (getattr(info, "name", "") or "").strip()
                    if not txt or _is_avatar_initials(txt) or txt.lower() in TEAMS_UI_NOISE:
                        continue
                    if "author" in aid or "speaker" in aid:
                        last_author = txt
                    elif "caption-text" in aid or "closed-caption" in aid:
                        if txt.lower() != last_author.lower():
                            _add(last_author, txt)
                    elif ctype == "text":
                        if _looks_like_speaker_name(txt) and len(txt.split()) <= 4 and not txt.endswith("."):
                            last_author = txt
                        elif len(txt) >= 4:
                            _add(last_author, txt)
                except Exception:
                    continue
        except Exception:
            pass

        return items

    def scrape_teams_desktop(self) -> Tuple[bool, List[Tuple[str, str]]]:
        teams_wins = self.find_teams_windows()
        if not teams_wins:
            return False, []

        all_items: List[Tuple[str, str]] = []
        seen = set()

        for _label, tw in teams_wins:
            try:
                caption_containers = []
                for el in tw.descendants():
                    try:
                        info = el.element_info
                        aid = (getattr(info, "automation_id", "") or "").lower()
                        name = (getattr(info, "name", "") or "").lower()
                        ctype = (getattr(info, "control_type", "") or "").lower()
                        if (
                            "closed-caption" in aid
                            or "captions-renderer" in aid
                            or (ctype in ("group", "pane", "list", "region", "custom") and "caption" in name and "button" not in ctype)
                        ):
                            caption_containers.append(el)
                    except Exception:
                        continue

                for cont in caption_containers:
                    for sp, tx in self._extract_from_caption_container(cont):
                        if (sp, tx) not in seen:
                            seen.add((sp, tx))
                            all_items.append((sp, tx))

                if not all_items:
                    last_author = "Speaker"
                    for el in tw.descendants():
                        try:
                            info = el.element_info
                            aid = (getattr(info, "automation_id", "") or "").lower()
                            name = (getattr(info, "name", "") or "").strip()
                            if not name:
                                continue
                            if "author" in aid and len(name) <= 60:
                                last_author = name
                            elif ("closed-caption-text" in aid or "caption-text" in aid) and name.lower() not in TEAMS_UI_NOISE:
                                if (last_author, name) not in seen:
                                    seen.add((last_author, name))
                                    all_items.append((last_author, name))
                        except Exception:
                            continue
            except Exception:
                continue

        return True, all_items

    def scrape_windows_live_captions(self) -> Tuple[bool, List[Tuple[str, str]]]:
        try:
            windows = Desktop(backend="uia").windows()
        except Exception:
            return False, []

        target = None
        for w in windows:
            try:
                title = (w.window_text() or "").strip()
                cls = (w.class_name() or "").strip()
                if cls == "LiveCaptionsDesktopWindow" or title.lower() == "live captions":
                    target = w
                    break
            except Exception:
                continue

        if target is None:
            return False, []

        raw_chunks: List[str] = []
        try:
            for el in target.descendants(control_type="Text"):
                try:
                    aid = getattr(el.element_info, "automation_id", "") or ""
                    txt = (el.window_text() or "").strip()
                    if not txt:
                        continue
                    if aid == "CaptionsTextBlock":
                        raw_chunks = [txt]
                        break
                    if txt.lower() not in WIN_CAPTION_UI_NOISE and len(txt) >= 3:
                        raw_chunks.append(txt)
                except Exception:
                    continue
        except Exception:
            return True, []

        if not raw_chunks:
            return True, []
        return True, self.rolling_buf.extract_updates("\n".join(raw_chunks))


# ==============================================================================
# CONFIG & ERROR FORMATTING
# ==============================================================================
def load_config() -> dict:
    defaults = {
        "api_key": os.environ.get("GEMINI_API_KEY", ""),
        "ai_engine": AI_ENGINES[0],
        "gemini_model": GEMINI_MODELS[0],
        "keywords": "",
        "alpha": 0.96,
        "always_on_top": True,
        "stealth_enabled": True,
        "hide_taskbar": True,  # Default: Taskbar icon HIDDEN!
        "capture_mode": CAPTURE_MODES[0],
        "sound_enabled": True,
    }
    if CONFIG_FILE.exists():
        try:
            saved = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            defaults.update({k: v for k, v in saved.items() if v is not None})
        except Exception:
            pass
    return defaults


def save_config(cfg: dict) -> None:
    try:
        CONFIG_FILE.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    except Exception:
        pass


def format_ai_error(exc: Exception) -> str:
    msg = str(exc)
    low = msg.lower()
    if "api_key_invalid" in low or "api key not valid" in low or ("invalid_argument" in low and "key" in low):
        return (
            "⚠️ Gemini API Key valid nahi hai.\n"
            "💡 Bina API Key ke default '🔎 Google Public AI (Clean Reply - 0₹, No Key)' select karein!"
        )
    if "429" in low or "quota" in low or "resource_exhausted" in low:
        return "⚠️ Gemini API rate limit — 30 sec wait karein ya '🔎 Google Public AI' use karein!"
    return f"⚠️ AI Error: {msg}"


# ==============================================================================
# MAIN DESKTOP APPLICATION — FINAL (NO TASKBAR ICON, CLEAN SINGLE-LINE REPLY!)
# ==============================================================================
class TeamsStealthAssistantApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.cfg = load_config()
        self.store = CaptionStore()
        self.store.set_keywords(self.cfg.get("keywords", ""))
        self.uia_scraper = UIACaptionScraper()

        self.capturing = False
        self.capture_thread: Optional[threading.Thread] = None
        self.ui_queue: queue.Queue = queue.Queue()

        self.ai_enabled = False
        self._gemini_client = None
        self._is_hidden = False
        self._modal_open_count = 0
        self._sync_job = None
        self._peek_webview = False
        self._req_counter = 0
        self._req_meta: dict[int, dict] = {}

        self.webview_bridge = HiddenWebViewBridge(
            on_event=lambda evt: self.ui_queue.put(("webview_event", evt))
        )

        self.stealth_enabled = bool(self.cfg.get("stealth_enabled", True))
        self.hide_taskbar_enabled = bool(self.cfg.get("hide_taskbar", True))
        self.active_prompt_idx = 0
        self.prompt_buttons: List[ctk.CTkButton] = []
        self.suggest_cards: List[ctk.CTkButton] = []
        self.suggest_texts: List[str] = []

        self.only_mentions_var = ctk.BooleanVar(value=False)
        self.sound_enabled_var = ctk.BooleanVar(value=bool(self.cfg.get("sound_enabled", True)))
        self.use_context_var = ctk.BooleanVar(value=False)
        self.always_on_top_var = ctk.BooleanVar(value=bool(self.cfg.get("always_on_top", True)))
        self.ai_switch_var = ctk.BooleanVar(value=False)

        self.title("Teams Stealth Assistant — Final")
        self.geometry("830x690")
        self.minsize(680, 540)
        self.attributes("-topmost", self.always_on_top_var.get())
        self.attributes("-alpha", float(self.cfg.get("alpha", 0.96)))

        self._build_ui()
        self._sync_ai_ui_state()
        self._refresh_model_dropdown()

        # Apply Stealth + Hide Taskbar right after window maps
        self.after(160, self._apply_window_stealth_and_taskbar)
        self.bind("<Configure>", self._schedule_webview_sync)
        self.bind("<Unmap>", self._on_window_unmap)
        self.bind("<Map>", self._on_window_map)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self.hotkeys = GlobalHotkeyListener(
            on_boss_key=lambda: self.ui_queue.put(("hotkey_boss", None)),
            on_instant_polish=lambda: self.ui_queue.put(("hotkey_polish", None)),
        )
        self.hotkeys.start()
        self.after(100, self._drain_ui_queue)

    # --------------------------------------------------------------------------
    # UI BUILD (CLEAN, COMPACT, NO BOTTOM STATUS BAR!)
    # --------------------------------------------------------------------------
    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # === TOP CONTROL BAR ===
        self.top_bar = ctk.CTkFrame(self, corner_radius=10, fg_color="#181b22", border_width=2, border_color="#181b22")
        self.top_bar.grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 4))
        self.top_bar.grid_columnconfigure(2, weight=1)

        self.stealth_btn = ctk.CTkButton(
            self.top_bar,
            text="🛡️ Stealth: ON",
            width=116,
            height=26,
            corner_radius=13,
            fg_color="#15803d",
            hover_color="#166534",
            font=ctk.CTkFont(size=11, weight="bold"),
            command=self._toggle_stealth,
        )
        self.stealth_btn.grid(row=0, column=0, padx=(8, 4), pady=7, sticky="w")

        self.taskbar_btn = ctk.CTkButton(
            self.top_bar,
            text="👻 Taskbar: OFF",
            width=118,
            height=26,
            corner_radius=13,
            fg_color="#0f766e",
            hover_color="#115e59",
            font=ctk.CTkFont(size=11, weight="bold"),
            command=self._toggle_taskbar_icon,
        )
        self.taskbar_btn.grid(row=0, column=1, padx=4, pady=7, sticky="w")

        # Compact inline notification pill (replaces the wasted bottom status bar!)
        self.toast_lbl = ctk.CTkLabel(
            self.top_bar,
            text="Ctrl+Shift+H Hide • Ctrl+Shift+G Polish",
            font=ctk.CTkFont(size=11),
            text_color="#94a3b8",
            anchor="w",
        )
        self.toast_lbl.grid(row=0, column=2, padx=8, pady=7, sticky="ew")

        self.ai_switch = ctk.CTkSwitch(
            self.top_bar,
            text="✨ AI: OFF",
            variable=self.ai_switch_var,
            progress_color="#7c3aed",
            font=ctk.CTkFont(size=11, weight="bold"),
            command=self._toggle_ai_power,
        )
        self.ai_switch.grid(row=0, column=3, padx=(4, 6), pady=7)

        ctk.CTkSwitch(
            self.top_bar,
            text="Pin",
            width=46,
            variable=self.always_on_top_var,
            font=ctk.CTkFont(size=11),
            command=self._toggle_topmost,
        ).grid(row=0, column=4, padx=(2, 4), pady=7)

        self.alpha_slider = ctk.CTkSlider(
            self.top_bar,
            from_=0.55,
            to=1.0,
            width=64,
            command=self._on_alpha_change,
        )
        self.alpha_slider.set(float(self.cfg.get("alpha", 0.96)))
        self.alpha_slider.grid(row=0, column=5, padx=(2, 6), pady=7)

        ctk.CTkButton(
            self.top_bar,
            text="🔑 API",
            width=58,
            height=26,
            fg_color="#2d3340",
            hover_color="#3b4252",
            font=ctk.CTkFont(size=11),
            command=self._open_api_key_dialog,
        ).grid(row=0, column=6, padx=(0, 8), pady=7)

        # === MAIN 2-TAB VIEW (FULL REMAINING HEIGHT — NO FOOTER BAR!) ===
        self.tabview = ctk.CTkTabview(self, corner_radius=10, command=self._schedule_webview_sync)
        self.tabview.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))

        self.tab_captions = self.tabview.add(TAB_CAPTIONS_NAME)
        self.tab_ai = self.tabview.add(TAB_AI_NAME)

        self._build_captions_tab(self.tab_captions)
        self._build_ai_tab(self.tab_ai)

    # --------------------------------------------------------------------------
    # TAB 1: LIVE CAPTIONS (TEAMS STYLE WITH SPEAKER NAMES)
    # --------------------------------------------------------------------------
    def _build_captions_tab(self, parent: ctk.CTkFrame) -> None:
        parent.grid_columnconfigure(0, weight=1)
        parent.grid_rowconfigure(3, weight=1)

        src_row = ctk.CTkFrame(parent, fg_color="#1f2430", corner_radius=8)
        src_row.grid(row=0, column=0, sticky="ew", padx=4, pady=(2, 5))

        ctk.CTkLabel(src_row, text="Source:", font=ctk.CTkFont(size=12, weight="bold")).pack(
            side="left", padx=(10, 6), pady=6
        )

        self.mode_menu = ctk.CTkOptionMenu(
            src_row,
            values=CAPTURE_MODES,
            width=250,
            height=27,
            command=self._on_capture_mode_change,
        )
        saved_mode = self.cfg.get("capture_mode", CAPTURE_MODES[0])
        self.mode_menu.set(saved_mode if saved_mode in CAPTURE_MODES else CAPTURE_MODES[0])
        self.mode_menu.pack(side="left", padx=(0, 6), pady=6)

        ctk.CTkButton(
            src_row,
            text="🪟 Win Captions",
            width=125,
            height=27,
            fg_color="#0284c7",
            hover_color="#0369a1",
            command=self._open_win_captions,
        ).pack(side="left", padx=(0, 6), pady=6)

        ctk.CTkButton(
            src_row,
            text="🔍 Detect Teams",
            width=110,
            height=27,
            fg_color="#334155",
            hover_color="#475569",
            command=self._test_teams_detection,
        ).pack(side="right", padx=(0, 8), pady=6)

        btn_row = ctk.CTkFrame(parent, fg_color="transparent")
        btn_row.grid(row=1, column=0, sticky="ew", padx=4, pady=(0, 5))

        self.capture_btn = ctk.CTkButton(
            btn_row,
            text="▶ Start Capture",
            width=136,
            height=30,
            fg_color="#16a34a",
            hover_color="#15803d",
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self._toggle_capture,
        )
        self.capture_btn.pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            btn_row,
            text="💡 Suggest Reply",
            width=126,
            height=30,
            fg_color="#d97706",
            hover_color="#b45309",
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self._jump_and_suggest_reply,
        ).pack(side="left", padx=(0, 6))

        self.tasks_btn = ctk.CTkButton(
            btn_row,
            text="✨ My Tasks (AI)",
            width=120,
            height=30,
            fg_color="#7c3aed",
            hover_color="#6d28d9",
            command=self._extract_tasks_ai,
        )
        self.tasks_btn.pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            btn_row,
            text="📂 Logs",
            width=72,
            height=30,
            fg_color="#334155",
            hover_color="#475569",
            command=self._open_logs_folder,
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            btn_row,
            text="🗑️ Clear",
            width=70,
            height=30,
            fg_color="#3f3f46",
            hover_color="#52525b",
            command=self._clear_captions,
        ).pack(side="right")

        kw_row = ctk.CTkFrame(parent, fg_color="#1f2430", corner_radius=8)
        kw_row.grid(row=2, column=0, sticky="ew", padx=4, pady=(0, 5))
        kw_row.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            kw_row,
            text="🔔 Name / Keywords:",
            font=ctk.CTkFont(size=12, weight="bold"),
        ).grid(row=0, column=0, padx=(10, 6), pady=6)

        self.kw_entry = ctk.CTkEntry(
            kw_row,
            placeholder_text="e.g. Umakant, SAP, patch, update",
            height=27,
        )
        self.kw_entry.insert(0, self.cfg.get("keywords", ""))
        self.kw_entry.grid(row=0, column=1, sticky="ew", padx=4, pady=6)
        self.kw_entry.bind("<KeyRelease>", self._on_keywords_changed)

        ctk.CTkCheckBox(
            kw_row,
            text="Mentions",
            variable=self.only_mentions_var,
            command=self._render_captions,
            width=88,
        ).grid(row=0, column=2, padx=(6, 4), pady=6)

        ctk.CTkCheckBox(
            kw_row,
            text="🎧 Ping",
            variable=self.sound_enabled_var,
            command=self._on_sound_toggle,
            width=68,
        ).grid(row=0, column=3, padx=(2, 6), pady=6)

        self.mention_badge = ctk.CTkLabel(
            kw_row,
            text="0",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#fbbf24",
            width=26,
        )
        self.mention_badge.grid(row=0, column=4, padx=(0, 10), pady=6)

        self.captions_box = ctk.CTkTextbox(
            parent,
            wrap="word",
            font=ctk.CTkFont(family="Segoe UI", size=13),
            fg_color="#0e1117",
            border_width=1,
            border_color="#2a3140",
        )
        self.captions_box.grid(row=3, column=0, sticky="nsew", padx=4, pady=(0, 5))
        self.captions_box.configure(state="disabled")

        self.captions_box.tag_config("avatar", background="#2563eb", foreground="#ffffff")
        self.captions_box.tag_config("avatar_alt", background="#7c3aed", foreground="#ffffff")
        self.captions_box.tag_config("speaker", foreground="#60a5fa")
        self.captions_box.tag_config("note_speaker", foreground="#c084fc")
        self.captions_box.tag_config("time", foreground="#6b7280")
        self.captions_box.tag_config("text", foreground="#f3f4f6")
        self.captions_box.tag_config("mention_bg", background="#451a03", foreground="#fde68a")

        note_row = ctk.CTkFrame(parent, fg_color="transparent")
        note_row.grid(row=4, column=0, sticky="ew", padx=4, pady=(0, 2))
        note_row.grid_columnconfigure(0, weight=1)

        self.note_entry = ctk.CTkEntry(
            note_row,
            placeholder_text="➕ Quick self-note (e.g. Check SAP Note after call) — Press Enter",
            height=29,
        )
        self.note_entry.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.note_entry.bind("<Return>", lambda _e: self._add_manual_note())

        ctk.CTkButton(
            note_row,
            text="Add Note",
            width=82,
            height=29,
            fg_color="#334155",
            hover_color="#475569",
            command=self._add_manual_note,
        ).grid(row=0, column=1)

        self._render_captions()

    # --------------------------------------------------------------------------
    # TAB 2: COMPACT SINGLE-ROW SCROLLABLE PROMPTS + DIRECT CLEAN SINGLE-LINE REPLY
    # --------------------------------------------------------------------------
    def _build_ai_tab(self, parent: ctk.CTkFrame) -> None:
        parent.grid_columnconfigure(0, weight=1)
        parent.grid_rowconfigure(6, weight=1)
        parent.grid_rowconfigure(8, weight=2)  # Generous clean reply output box!

        # Row 0: Compact AI OFF Banner
        self.ai_off_banner = ctk.CTkFrame(parent, fg_color="#3b1d1d", corner_radius=8)
        self.ai_off_banner.grid(row=0, column=0, sticky="ew", padx=4, pady=(2, 5))
        ctk.CTkLabel(
            self.ai_off_banner,
            text="⏸️ AI OFF hai — use karne ke liye '✨ AI: ON' karein (Direct clean single-line reply, No Google UI!).",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#fca5a5",
        ).pack(side="left", padx=10, pady=5)
        ctk.CTkButton(
            self.ai_off_banner,
            text="Turn AI ON",
            width=96,
            height=24,
            fg_color="#16a34a",
            hover_color="#15803d",
            command=self._turn_ai_on_quick,
        ).pack(side="right", padx=8, pady=5)

        # Row 1: Compact AI Engine Bar
        engine_bar = ctk.CTkFrame(parent, fg_color="#172033", corner_radius=8)
        engine_bar.grid(row=1, column=0, sticky="ew", padx=4, pady=(0, 5))

        ctk.CTkLabel(
            engine_bar,
            text="🤖 AI Mode:",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#86efac",
        ).pack(side="left", padx=(10, 6), pady=6)

        self.engine_menu = ctk.CTkOptionMenu(
            engine_bar,
            values=AI_ENGINES,
            width=310,
            height=26,
            command=self._on_engine_change,
        )
        saved_eng = self.cfg.get("ai_engine", AI_ENGINES[0])
        self.engine_menu.set(saved_eng if saved_eng in AI_ENGINES else AI_ENGINES[0])
        self.engine_menu.pack(side="left", padx=(0, 8), pady=6)

        self.model_menu = ctk.CTkOptionMenu(
            engine_bar,
            values=GEMINI_MODELS,
            width=185,
            height=26,
            command=self._on_model_change,
        )
        self.model_menu.pack(side="right", padx=(0, 8), pady=6)

        # Row 2: SINGLE-LINE HORIZONTAL SCROLLABLE QUICK PROMPTS BAR!
        self.prompt_scroll = ctk.CTkScrollableFrame(
            parent,
            orientation="horizontal",
            height=36,
            fg_color="#1f2430",
            corner_radius=8,
            scrollbar_button_color="#334155",
            scrollbar_button_hover_color="#475569",
        )
        self.prompt_scroll.grid(row=2, column=0, sticky="ew", padx=4, pady=(0, 5))

        self.prompt_buttons = []
        for idx, item in enumerate(DEFAULT_PROMPTS):
            btn = ctk.CTkButton(
                self.prompt_scroll,
                text=item["label"],
                height=26,
                width=148,
                corner_radius=13,
                font=ctk.CTkFont(size=11, weight="bold"),
                command=lambda i=idx: self._select_prompt_chip(i),
            )
            btn.pack(side="left", padx=4, pady=2)
            # Smooth horizontal mouse-wheel scroll on chips
            btn.bind("<MouseWheel>", self._on_prompt_bar_wheel)
            self.prompt_buttons.append(btn)
        self.prompt_scroll.bind("<MouseWheel>", self._on_prompt_bar_wheel)

        # Row 3 & 4: Active Prompt + Context Toggle
        prompt_lbl_row = ctk.CTkFrame(parent, fg_color="transparent")
        prompt_lbl_row.grid(row=3, column=0, sticky="ew", padx=6, pady=(0, 2))

        ctk.CTkLabel(
            prompt_lbl_row,
            text="🎯 Active Prompt (Human Tone — edit kar sakte hain):",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color="#93c5fd",
        ).pack(side="left")

        ctk.CTkCheckBox(
            prompt_lbl_row,
            text="Include last 8 meeting captions",
            variable=self.use_context_var,
            font=ctk.CTkFont(size=11),
        ).pack(side="right")

        self.active_prompt_box = ctk.CTkTextbox(
            parent,
            height=46,
            wrap="word",
            font=ctk.CTkFont(size=11),
            fg_color="#151923",
            border_width=1,
            border_color="#2a3140",
        )
        self.active_prompt_box.grid(row=4, column=0, sticky="ew", padx=4, pady=(0, 5))
        self._select_prompt_chip(0)

        # Row 5 & 6: User Rough Reply Input
        ctk.CTkLabel(
            parent,
            text="✍️ Apna Rough Reply likhein (Hinglish / English) — Ctrl+Enter:",
            anchor="w",
            font=ctk.CTkFont(size=12, weight="bold"),
        ).grid(row=5, column=0, sticky="ew", padx=6, pady=(0, 2))

        self.reply_input = ctk.CTkTextbox(
            parent,
            height=82,
            wrap="word",
            font=ctk.CTkFont(family="Segoe UI", size=13),
            fg_color="#11141c",
            border_width=1,
            border_color="#334155",
        )
        self.reply_input.grid(row=6, column=0, sticky="nsew", padx=4, pady=(0, 5))
        self.reply_input.bind("<Control-Return>", self._on_ctrl_enter)

        # Row 7: Action Buttons
        ai_btn_row = ctk.CTkFrame(parent, fg_color="transparent")
        ai_btn_row.grid(row=7, column=0, sticky="ew", padx=4, pady=(0, 5))

        self.generate_btn = ctk.CTkButton(
            ai_btn_row,
            text="✨ Polish Reply (Ctrl+Enter)",
            height=33,
            fg_color="#2563eb",
            hover_color="#1d4ed8",
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self._generate_ai_reply,
        )
        self.generate_btn.pack(side="left", padx=(0, 6))

        self.suggest_btn = ctk.CTkButton(
            ai_btn_row,
            text="💡 Suggest Reply",
            width=126,
            height=33,
            fg_color="#d97706",
            hover_color="#b45309",
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self._suggest_smart_replies,
        )
        self.suggest_btn.pack(side="left", padx=(0, 6))

        self.shorter_btn = ctk.CTkButton(
            ai_btn_row,
            text="✂️ Shorter",
            width=84,
            height=33,
            fg_color="#475569",
            hover_color="#64748b",
            command=self._make_reply_shorter,
        )
        self.shorter_btn.pack(side="left", padx=(0, 6))

        self.copy_btn = ctk.CTkButton(
            ai_btn_row,
            text="📋 Copy Answer",
            width=118,
            height=33,
            fg_color="#16a34a",
            hover_color="#15803d",
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self._copy_ai_output,
        )
        self.copy_btn.pack(side="right")

        self.peek_btn = ctk.CTkButton(
            ai_btn_row,
            text="👁️",
            width=36,
            height=33,
            fg_color="#2d3340",
            hover_color="#3b4252",
            command=self._toggle_peek_webview,
        )
        self.peek_btn.pack(side="right", padx=(0, 5))

        ctk.CTkButton(
            ai_btn_row,
            text="Clear",
            width=58,
            height=33,
            fg_color="#3f3f46",
            hover_color="#52525b",
            command=self._clear_ai_boxes,
        ).pack(side="right", padx=(0, 5))

        # Row 8: CLEAN DIRECT SINGLE-LINE REPLY OUTPUT BOX (NO GOOGLE UI!)
        self.output_host = ctk.CTkFrame(
            parent,
            fg_color="#0f172a",
            corner_radius=8,
            border_width=1,
            border_color="#1d4ed8",
        )
        self.output_host.grid(row=8, column=0, sticky="nsew", padx=4, pady=(0, 2))
        self.output_host.grid_columnconfigure(0, weight=1)
        self.output_host.grid_rowconfigure(0, weight=1)

        self.reply_output = ctk.CTkTextbox(
            self.output_host,
            wrap="word",
            font=ctk.CTkFont(family="Segoe UI", size=15),
            fg_color="#0f172a",
            text_color="#f8fafc",
            border_width=0,
        )
        self.reply_output.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)
        self._set_output_text(
            "✨ Direct clean English reply yahan aayega (NO Google logo, NO Chrome window)..."
        )

        # Row 9: Smart Suggested Replies Strip
        self.suggest_frame = ctk.CTkFrame(parent, fg_color="#1a2234", corner_radius=8)
        self.suggest_frame.grid(row=9, column=0, sticky="ew", padx=4, pady=(4, 2))
        self.suggest_frame.grid_remove()

        ctk.CTkLabel(
            self.suggest_frame,
            text="💡 Smart Replies (Click kisi par bhi → Direct Copy):",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color="#fcd34d",
        ).pack(anchor="w", padx=8, pady=(4, 2))

        self.suggest_cards = []
        for idx in range(3):
            b = ctk.CTkButton(
                self.suggest_frame,
                text="",
                anchor="w",
                height=28,
                fg_color="#243047",
                hover_color="#2f4263",
                font=ctk.CTkFont(size=12),
                command=lambda i=idx: self._pick_suggestion(i),
            )
            b.pack(fill="x", padx=8, pady=(0, 4))
            self.suggest_cards.append(b)

    def _on_prompt_bar_wheel(self, event) -> None:
        try:
            delta = -1 if event.delta > 0 else 1
            self.prompt_scroll._parent_canvas.xview_scroll(delta * 2, "units")
        except Exception:
            pass

    # --------------------------------------------------------------------------
    # WINDOW STEALTH, TASKBAR-HIDE & PEEK WEBVIEW SYNC
    # --------------------------------------------------------------------------
    def _apply_window_stealth_and_taskbar(self) -> None:
        set_window_hide_taskbar(self, hide=self.hide_taskbar_enabled, stealth=self.stealth_enabled)
        self._apply_stealth_now()
        self._update_taskbar_btn_ui()

    def _update_taskbar_btn_ui(self) -> None:
        if self.hide_taskbar_enabled:
            self.taskbar_btn.configure(text="👻 Taskbar: OFF", fg_color="#0f766e", hover_color="#115e59")
        else:
            self.taskbar_btn.configure(text="🪟 Taskbar: ON", fg_color="#334155", hover_color="#475569")

    def _toggle_taskbar_icon(self) -> None:
        self.hide_taskbar_enabled = not self.hide_taskbar_enabled
        self.cfg["hide_taskbar"] = self.hide_taskbar_enabled
        save_config(self.cfg)
        self._apply_window_stealth_and_taskbar()
        self._set_toast(
            "👻 Taskbar icon hidden! (Ctrl+Shift+H to toggle window)"
            if self.hide_taskbar_enabled
            else "🪟 Taskbar icon visible."
        )

    def _apply_stealth_now(self) -> None:
        ok = set_window_stealth(self, enable=self.stealth_enabled)
        if self.webview_bridge.is_running():
            self.webview_bridge.send({"cmd": "stealth", "enabled": bool(self.stealth_enabled)})
        if self.stealth_enabled:
            self.stealth_btn.configure(
                text="🛡️ Stealth: ON" if ok else "⚠️ Stealth N/A",
                fg_color="#15803d" if ok else "#b45309",
                hover_color="#166534" if ok else "#92400e",
            )
        else:
            self.stealth_btn.configure(text="👁️ Visible", fg_color="#b91c1c", hover_color="#991b1b")

    def _toggle_stealth(self) -> None:
        self.stealth_enabled = not self.stealth_enabled
        self.cfg["stealth_enabled"] = self.stealth_enabled
        save_config(self.cfg)
        self._apply_stealth_now()

    def _is_google_public_mode(self) -> bool:
        return "Public AI" in self.engine_menu.get()

    def _should_show_peek_webview(self) -> bool:
        if not self._peek_webview or not self.ai_enabled or not self._is_google_public_mode():
            return False
        if self._is_hidden or self._modal_open_count > 0:
            return False
        try:
            if self.state() not in ("normal", "zoomed"):
                return False
            if self.tabview.get() != TAB_AI_NAME:
                return False
        except Exception:
            return False
        return True

    def _toggle_peek_webview(self) -> None:
        self._peek_webview = not self._peek_webview
        if self._peek_webview:
            self._ensure_webview_started()
            self.peek_btn.configure(fg_color="#0284c7", hover_color="#0369a1")
            self._set_toast("👁️ Showing raw Google WebView (click 👁️ again to hide)")
        else:
            self.peek_btn.configure(fg_color="#2d3340", hover_color="#3b4252")
            self._set_toast("✨ Clean single-line reply mode")
        self._sync_webview_pane()

    def _schedule_webview_sync(self, _event=None) -> None:
        if self._sync_job is not None:
            try:
                self.after_cancel(self._sync_job)
            except Exception:
                pass
        self._sync_job = self.after(30, self._sync_webview_pane)

    def _sync_webview_pane(self) -> None:
        self._sync_job = None
        if not self.webview_bridge.is_running():
            return
        if not self._should_show_peek_webview():
            self.webview_bridge.send({"cmd": "hide"})
            return
        try:
            self.update_idletasks()
            x = self.output_host.winfo_rootx() + 2
            y = self.output_host.winfo_rooty() + 2
            w = self.output_host.winfo_width() - 4
            h = self.output_host.winfo_height() - 4
            if w < 100 or h < 60:
                self.webview_bridge.send({"cmd": "hide"})
                return
            self.webview_bridge.send(
                {
                    "cmd": "bounds",
                    "x": int(x),
                    "y": int(y),
                    "w": int(w),
                    "h": int(h),
                    "visible": True,
                    "stealth": bool(self.stealth_enabled),
                    "parent_hwnd": get_toplevel_hwnd(self),
                }
            )
        except Exception:
            pass

    def _on_window_unmap(self, event=None) -> None:
        if event is None or event.widget is self:
            if self.webview_bridge.is_running():
                self.webview_bridge.send({"cmd": "hide"})

    def _on_window_map(self, event=None) -> None:
        if event is None or event.widget is self:
            self.after(90, self._apply_stealth_now)
            self.after(140, self._sync_webview_pane)

    def _ensure_webview_started(self) -> bool:
        if self.webview_bridge.is_running():
            return True
        return self.webview_bridge.start(get_toplevel_hwnd(self), stealth=self.stealth_enabled)

    # --------------------------------------------------------------------------
    # AI POWER, ENGINE SWITCHING & ALERTS
    # --------------------------------------------------------------------------
    def _on_engine_change(self, engine: str) -> None:
        self.cfg["ai_engine"] = engine
        save_config(self.cfg)
        self._refresh_model_dropdown()
        if self.ai_enabled:
            self._init_selected_engine()
        self._schedule_webview_sync()

    def _refresh_model_dropdown(self) -> None:
        if "Gemini API" in self.engine_menu.get():
            self.model_menu.configure(values=GEMINI_MODELS, state="normal")
            saved = self.cfg.get("gemini_model", GEMINI_MODELS[0])
            self.model_menu.set(saved if saved in GEMINI_MODELS else GEMINI_MODELS[0])
        else:
            self.model_menu.configure(values=["Hidden Google AI (0₹)"], state="disabled")
            self.model_menu.set("Hidden Google AI (0₹)")

    def _on_model_change(self, model_name: str) -> None:
        if "Gemini API" in self.engine_menu.get():
            self.cfg["gemini_model"] = model_name
            save_config(self.cfg)

    def _toggle_ai_power(self) -> None:
        want_on = bool(self.ai_switch_var.get())
        if want_on:
            self.ai_enabled = True
            self._sync_ai_ui_state()
            self._init_selected_engine()
        else:
            self.ai_enabled = False
            self._gemini_client = None
            self._peek_webview = False
            self.peek_btn.configure(fg_color="#2d3340", hover_color="#3b4252")
            if self.webview_bridge.is_running():
                self.webview_bridge.send({"cmd": "hide"})
            self._sync_ai_ui_state()
            self._set_toast("⏸️ AI OFF")

    def _turn_ai_on_quick(self) -> None:
        self.ai_switch_var.set(True)
        self._toggle_ai_power()

    def _init_selected_engine(self) -> None:
        if self._is_google_public_mode():
            started = self._ensure_webview_started()
            self._set_toast(
                "🔎 Hidden Google AI Ready (Clean Reply)" if started else "⚠️ WebView worker failed to start"
            )
        else:
            if self.webview_bridge.is_running():
                self.webview_bridge.send({"cmd": "hide"})
            api_key = (self.cfg.get("api_key") or "").strip()
            if not api_key or genai is None:
                self._set_toast("⚠️ Add Free Gemini API Key")
                self._open_api_key_dialog()
                return
            try:
                self._gemini_client = genai.Client(api_key=api_key)
                self._set_toast("✨ Gemini Free API Ready")
            except Exception as exc:
                self._set_toast(f"❌ {str(exc)[:45]}")

    def _sync_ai_ui_state(self) -> None:
        if self.ai_enabled:
            self.ai_switch.configure(text="✨ AI: ON")
            self.ai_off_banner.grid_remove()
        else:
            self.ai_switch.configure(text="✨ AI: OFF")
            self.ai_off_banner.grid()
        self._schedule_webview_sync()

    def _toggle_boss_key(self) -> None:
        if self._is_hidden:
            self._is_hidden = False
            self.deiconify()
            self.lift()
            self.after(70, self._apply_window_stealth_and_taskbar)
            self.after(150, self._sync_webview_pane)
        else:
            self._is_hidden = True
            if self.webview_bridge.is_running():
                self.webview_bridge.send({"cmd": "hide"})
            self.withdraw()

    def _flash_mention_alert(self) -> None:
        if self.sound_enabled_var.get():
            play_chime_async(MENTION_CHIME_WAV)
        colors = ["#f59e0b", "#181b22", "#f59e0b", "#181b22", "#f59e0b", "#181b22"]

        def _step(i: int) -> None:
            if i >= len(colors):
                return
            try:
                self.top_bar.configure(border_color=colors[i])
                self.after(180, lambda: _step(i + 1))
            except Exception:
                pass

        _step(0)

    def _toggle_topmost(self) -> None:
        val = self.always_on_top_var.get()
        self.attributes("-topmost", val)
        self.cfg["always_on_top"] = val
        save_config(self.cfg)
        self.after(80, self._apply_stealth_now)

    def _on_alpha_change(self, val: float) -> None:
        self.attributes("-alpha", float(val))
        self.cfg["alpha"] = round(float(val), 2)
        save_config(self.cfg)

    def _on_sound_toggle(self) -> None:
        self.cfg["sound_enabled"] = bool(self.sound_enabled_var.get())
        save_config(self.cfg)

    def _on_capture_mode_change(self, mode: str) -> None:
        self.cfg["capture_mode"] = mode
        save_config(self.cfg)

    def _set_toast(self, msg: str) -> None:
        short = msg if len(msg) <= 58 else msg[:55] + "..."
        self.toast_lbl.configure(text=short)

    def _set_output_text(self, text: str) -> None:
        self.reply_output.configure(state="normal")
        self.reply_output.delete("1.0", "end")
        self.reply_output.insert("1.0", text)
        self.reply_output.configure(state="disabled")

    def _register_modal(self, win: ctk.CTkToplevel) -> None:
        self._modal_open_count += 1
        if self.webview_bridge.is_running():
            self.webview_bridge.send({"cmd": "hide"})

        def _on_destroy(event=None) -> None:
            if event is None or event.widget is win:
                self._modal_open_count = max(0, self._modal_open_count - 1)
                self.after(80, self._sync_webview_pane)

        win.bind("<Destroy>", _on_destroy)

    # --------------------------------------------------------------------------
    # 1-CLICK FREE API KEY DIALOG (OPTIONAL)
    # --------------------------------------------------------------------------
    def _open_api_key_dialog(self) -> None:
        dlg = ctk.CTkToplevel(self)
        dlg.title("🔑 Optional Free Gemini API Key")
        dlg.geometry("540x300")
        dlg.resizable(False, False)
        dlg.attributes("-topmost", True)
        dlg.after(80, lambda: set_window_stealth(dlg, enable=self.stealth_enabled))
        self._register_modal(dlg)

        ctk.CTkLabel(
            dlg,
            text="🔑 Optional Free Gemini API Key (0₹ — No Card)",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).pack(pady=(14, 4))

        ctk.CTkLabel(
            dlg,
            text="Default '🔎 Google Public AI' bina API key ke direct clean reply deta hai!\n"
            "Agar optional Gemini Free API add karni ho: Step 1 → Copy Key → Step 2 click karein:",
            font=ctk.CTkFont(size=11),
            text_color="#9ca3af",
            justify="center",
        ).pack(pady=(0, 10), padx=12)

        quick_row = ctk.CTkFrame(dlg, fg_color="transparent")
        quick_row.pack(pady=(0, 10))

        ctk.CTkButton(
            quick_row,
            text="🌐 1. Open Free Key Page",
            width=190,
            height=30,
            fg_color="#0284c7",
            hover_color="#0369a1",
            command=lambda: webbrowser.open("https://aistudio.google.com/apikey"),
        ).pack(side="left", padx=6)

        one_click_btn = ctk.CTkButton(
            quick_row,
            text="⚡ 2. 1-Click Paste, Test & Save",
            width=215,
            height=30,
            fg_color="#16a34a",
            hover_color="#15803d",
        )
        one_click_btn.pack(side="left", padx=6)

        key_entry = ctk.CTkEntry(dlg, width=450, show="•", placeholder_text="AIzaSy... (39-character Free API Key)")
        if self.cfg.get("api_key"):
            key_entry.insert(0, self.cfg["api_key"])
        key_entry.pack(pady=4)

        test_lbl = ctk.CTkLabel(dlg, text="", font=ctk.CTkFont(size=12))
        test_lbl.pack(pady=(4, 4))

        def _clean(raw: str) -> str:
            return raw.strip().strip('"').strip("'").replace(" ", "").replace("\n", "").replace("\r", "")

        def _verify_and_save(key_val: str, auto_close: bool = False) -> None:
            k = _clean(key_val)
            if not k or not k.startswith("AIza") or len(k) < 35:
                test_lbl.configure(text="⚠️ Valid 'AIza...' (~39 chars) key copy karke try karein.", text_color="#f87171")
                return
            if genai is None:
                test_lbl.configure(text="❌ google-genai unavailable.", text_color="#f87171")
                return
            test_lbl.configure(text="⏳ Testing key...", text_color="#93c5fd")
            one_click_btn.configure(state="disabled")

            def _w() -> None:
                try:
                    c = genai.Client(api_key=k)
                    c.models.generate_content(model=GEMINI_MODELS[0], contents="Reply OK")

                    def _ok() -> None:
                        self.cfg["api_key"] = k
                        save_config(self.cfg)
                        self._gemini_client = c
                        test_lbl.configure(text="✅ Valid Free API Key Saved!", text_color="#4ade80")
                        one_click_btn.configure(state="normal")
                        if auto_close:
                            dlg.after(600, dlg.destroy)

                    dlg.after(0, _ok)
                except Exception as exc:
                    err_s = "Invalid API Key!" if "not valid" in str(exc).lower() or "API_KEY_INVALID" in str(exc) else str(exc)[:75]
                    dlg.after(0, lambda: (test_lbl.configure(text=f"❌ {err_s}", text_color="#f87171"), one_click_btn.configure(state="normal")))

            threading.Thread(target=_w, daemon=True).start()

        def _one_click_paste() -> None:
            try:
                clip = _clean(pyperclip.paste() or "")
            except Exception:
                clip = ""
            if clip:
                key_entry.delete(0, "end")
                key_entry.insert(0, clip)
            _verify_and_save(key_entry.get(), auto_close=True)

        one_click_btn.configure(command=_one_click_paste)

        btn_row = ctk.CTkFrame(dlg, fg_color="transparent")
        btn_row.pack(pady=8)
        ctk.CTkButton(btn_row, text="🧪 Test & Save", width=120, fg_color="#2563eb", command=lambda: _verify_and_save(key_entry.get())).pack(side="left", padx=6)
        ctk.CTkButton(btn_row, text="Close", width=85, fg_color="#3f3f46", command=dlg.destroy).pack(side="left", padx=6)

    # --------------------------------------------------------------------------
    # TAB 1 ACTIONS
    # --------------------------------------------------------------------------
    def _open_win_captions(self) -> None:
        ok = launch_windows_live_captions()
        self._set_toast("🪟 Win Live Captions opened!" if ok else "Press Win + Ctrl + L")

    def _test_teams_detection(self) -> None:
        self._set_toast("🔍 Scanning Teams Desktop...")

        def _w() -> None:
            com_inited = False
            try:
                comtypes.CoInitialize()
                com_inited = True
            except Exception:
                pass
            try:
                wins = self.uia_scraper.find_teams_windows()
                _found, items = self.uia_scraper.scrape_teams_desktop()
                msg = (
                    f"✅ Teams Found ({len(items)} captions)"
                    if wins
                    else "⚠️ Teams window not found"
                )
                self.ui_queue.put(("toast", msg))
                if items:
                    self.ui_queue.put(("captions_batch", items))
            finally:
                if com_inited:
                    try:
                        comtypes.CoUninitialize()
                    except Exception:
                        pass

        threading.Thread(target=_w, daemon=True).start()

    def _toggle_capture(self) -> None:
        if not self.capturing:
            self.capturing = True
            self.uia_scraper.reset()
            if self.store.log_path is None:
                self.store.start_new_log()
            self.capture_btn.configure(text="⏹ Stop Capture", fg_color="#dc2626", hover_color="#b91c1c")
            self._set_toast("🔴 Capturing Live Captions...")
            self.capture_thread = threading.Thread(target=self._capture_loop, daemon=True)
            self.capture_thread.start()
        else:
            self.capturing = False
            self.capture_btn.configure(text="▶ Start Capture", fg_color="#16a34a", hover_color="#15803d")
            self._set_toast("⏹ Capture paused (Saved)")

    def _capture_loop(self) -> None:
        com_inited = False
        try:
            comtypes.CoInitialize()
            com_inited = True
        except Exception:
            pass

        idle_ticks = 0
        try:
            while self.capturing:
                mode = self.mode_menu.get()
                captured: List[Tuple[str, str]] = []
                source_found = False

                try:
                    if "Win Live Captions" in mode:
                        source_found, captured = self.uia_scraper.scrape_windows_live_captions()
                    elif "Teams Desktop" in mode and "Auto" not in mode:
                        source_found, captured = self.uia_scraper.scrape_teams_desktop()
                    else:
                        t_found, t_items = self.uia_scraper.scrape_teams_desktop()
                        if t_items:
                            source_found, captured = True, t_items
                        else:
                            w_found, w_items = self.uia_scraper.scrape_windows_live_captions()
                            source_found = t_found or w_found
                            captured = w_items
                except Exception:
                    pass

                if captured:
                    idle_ticks = 0
                    self.ui_queue.put(("captions_batch", captured))
                else:
                    idle_ticks += 1
                    if idle_ticks == 5:
                        self.ui_queue.put(
                            ("toast", "⏳ Turn ON 'CC Captions' in Teams!" if source_found else "⏳ Waiting for Teams / Win Captions...")
                        )

                time.sleep(1.0)
        finally:
            if com_inited:
                try:
                    comtypes.CoUninitialize()
                except Exception:
                    pass

    def _on_keywords_changed(self, _event=None) -> None:
        kw = self.kw_entry.get().strip()
        self.cfg["keywords"] = kw
        save_config(self.cfg)
        self.store.set_keywords(kw)
        self._render_captions()

    def _add_manual_note(self) -> None:
        text = self.note_entry.get().strip()
        if not text:
            return
        self.note_entry.delete(0, "end")
        self.store.ingest("📝 My Note", text, force_new=True)
        self._render_captions(scroll_bottom=True)

    def _clear_captions(self) -> None:
        self.store.clear()
        self.uia_scraper.reset()
        self._render_captions()
        self._set_toast("🗑️ Captions cleared")

    def _open_logs_folder(self) -> None:
        LOGS_DIR.mkdir(parents=True, exist_ok=True)
        if sys.platform == "win32":
            os.startfile(str(LOGS_DIR))
        else:
            subprocess.Popen(["xdg-open", str(LOGS_DIR)])

    def _render_captions(self, scroll_bottom: bool = False) -> None:
        only_mentions = self.only_mentions_var.get()
        entries = [e for e in self.store.entries if (not only_mentions or e.is_mention)]

        try:
            at_bottom = self.captions_box.yview()[1] >= 0.96
        except Exception:
            at_bottom = True

        self.captions_box.configure(state="normal")
        self.captions_box.delete("1.0", "end")

        if not entries:
            placeholder = (
                "🔔 Abhi tak koi mention nahi mila.\n"
                if only_mentions
                else "🎙️ Teams-Style Live Captions Ready\n\n"
                "1. Teams Desktop meeting me upar 'CC Captions' ON karein (ya '🪟 Win Captions' click karein).\n"
                "2. '▶ Start Capture' click karein → Speaker Initials + Naam + exact text yahan save hoga.\n"
            )
            self.captions_box.insert("end", placeholder, "time")
        else:
            speaker_palette = {}
            for e in entries:
                initials = get_speaker_initials(e.speaker)
                if e.speaker not in speaker_palette:
                    speaker_palette[e.speaker] = "avatar" if len(speaker_palette) % 2 == 0 else "avatar_alt"

                if e.is_mention:
                    self.captions_box.insert(
                        "end",
                        f" [{initials}] 🔔 {e.speaker}  • {e.timestamp}\n     {e.text}\n\n",
                        "mention_bg",
                    )
                else:
                    self.captions_box.insert("end", f" {initials} ", speaker_palette[e.speaker])
                    sp_tag = "note_speaker" if e.speaker.startswith("📝") else "speaker"
                    self.captions_box.insert("end", f"  {e.speaker}", sp_tag)
                    self.captions_box.insert("end", f"  • {e.timestamp}\n", "time")
                    self.captions_box.insert("end", f"      {e.text}\n\n", "text")

        self.captions_box.configure(state="disabled")
        self.mention_badge.configure(text=str(self.store.mention_count()))

        if scroll_bottom or at_bottom:
            self.captions_box.see("end")

    # --------------------------------------------------------------------------
    # TAB 2 AI EXECUTION (DIRECT CLEAN SINGLE-LINE REPLY — NO GOOGLE LOGO!)
    # --------------------------------------------------------------------------
    def _select_prompt_chip(self, idx: int) -> None:
        self.active_prompt_idx = idx
        for i, btn in enumerate(self.prompt_buttons):
            if i == idx:
                btn.configure(fg_color="#2563eb", hover_color="#1d4ed8", border_width=1, border_color="#93c5fd")
            else:
                btn.configure(fg_color="#2a3142", hover_color="#374151", border_width=0)
        self.active_prompt_box.delete("1.0", "end")
        self.active_prompt_box.insert("1.0", DEFAULT_PROMPTS[idx]["prompt"])

    def _dispatch_hidden_google_query(
        self,
        prompt: str,
        mode: str = "single",
        purpose: str = "polish",
        auto_copy: bool = False,
    ) -> None:
        self._ensure_webview_started()
        self._req_counter += 1
        req_id = self._req_counter
        self._req_meta[req_id] = {"purpose": purpose, "auto_copy": auto_copy}

        # Wrap single-line replies with <<<...>>> markers so extractor grabs ONLY the exact clean line!
        if mode == "single":
            wrapped = (
                f"{prompt} Put ONLY the single final reply inside triple-bracket markers like "
                "<<<your reply here>>> with nothing else."
            )
        else:
            wrapped = prompt

        url, auto_filled = build_google_public_ai_url(wrapped)
        if not auto_filled:
            pyperclip.copy(prompt)
            self._set_output_text(
                "⚠️ Transcript bahut lamba tha URL ke liye — prompt clipboard me copy kar diya hai.\n"
                "Short selection ya Gemini API mode use karein."
            )
            self._reset_ai_buttons()
            return

        self.webview_bridge.send({"cmd": "query", "req_id": req_id, "url": url, "mode": mode})

    def _reset_ai_buttons(self) -> None:
        self.generate_btn.configure(state="normal", text="✨ Polish Reply (Ctrl+Enter)")
        self.shorter_btn.configure(state="normal")
        self.suggest_btn.configure(state="normal", text="💡 Suggest Reply")
        self.tasks_btn.configure(state="normal", text="✨ My Tasks (AI)")

    def _require_ai_on(self, show_in_output: bool = True) -> bool:
        if not self.ai_enabled:
            msg = "⏸️ AI OFF hai — upar '✨ AI: ON' switch ON karein."
            self._set_toast(msg)
            if show_in_output:
                self._set_output_text(msg)
            return False
        return True

    def _on_ctrl_enter(self, _event=None):
        self._generate_ai_reply()
        return "break"

    def _generate_ai_reply(self, extra_instruction: str = "") -> None:
        if not self._require_ai_on(show_in_output=True):
            return

        user_text = self.reply_input.get("1.0", "end").strip()
        if not user_text:
            self._set_toast("⚠️ Pehle apna rough reply likhein")
            return

        active_prompt = self.active_prompt_box.get("1.0", "end").strip()
        if extra_instruction:
            active_prompt = f"{active_prompt} {extra_instruction}"

        context_block = ""
        if self.use_context_var.get():
            recent = self.store.get_recent_context(limit=6)
            if recent:
                context_block = f" Meeting context: {recent}."

        full_prompt = f"{active_prompt}{context_block} Draft reply: {user_text}"

        self.generate_btn.configure(state="disabled", text="⏳ Polishing...")
        self.shorter_btn.configure(state="disabled")
        self._set_toast("⏳ Getting clean reply...")
        self._set_output_text("⏳ Polishing...")

        if self._is_google_public_mode():
            mode = "multi" if "bullet" in active_prompt.lower() else "single"
            self._dispatch_hidden_google_query(full_prompt, mode=mode, purpose="polish")
            return

        def _worker() -> None:
            try:
                if genai is None:
                    raise RuntimeError("google-genai unavailable")
                if self._gemini_client is None:
                    api_key = (self.cfg.get("api_key") or "").strip()
                    if not api_key:
                        raise RuntimeError("API_KEY_INVALID")
                    self._gemini_client = genai.Client(api_key=api_key)
                resp = self._gemini_client.models.generate_content(model=self.model_menu.get(), contents=full_prompt)
                out = (getattr(resp, "text", None) or "").strip() or "(Empty response)"
                self.ui_queue.put(("ai_reply_done", out))
            except Exception as exc:
                self.ui_queue.put(("ai_reply_error", format_ai_error(exc)))

        threading.Thread(target=_worker, daemon=True).start()

    def _instant_polish_clipboard(self) -> None:
        if not self.ai_enabled:
            self._set_toast("⏸️ Ctrl+Shift+G ignored: AI OFF")
            return
        try:
            clip_text = (pyperclip.paste() or "").strip()
        except Exception:
            clip_text = ""
        if not clip_text:
            self._set_toast("⚠️ Clipboard empty")
            return

        active_prompt = self.active_prompt_box.get("1.0", "end").strip()
        full_prompt = f"{active_prompt} Draft reply: {clip_text}"
        self._set_toast("⚡ Ctrl+Shift+G Polishing...")

        if self._is_google_public_mode():
            self._dispatch_hidden_google_query(full_prompt, mode="single", purpose="instant_polish", auto_copy=True)
            return

        def _worker() -> None:
            try:
                if self._gemini_client is None:
                    api_key = (self.cfg.get("api_key") or "").strip()
                    if not api_key:
                        raise RuntimeError("API_KEY_INVALID")
                    self._gemini_client = genai.Client(api_key=api_key)
                resp = self._gemini_client.models.generate_content(model=self.model_menu.get(), contents=full_prompt)
                out = (getattr(resp, "text", None) or "").strip()
                if out:
                    pyperclip.copy(out)
                self.ui_queue.put(("instant_polish_done", out))
            except Exception as exc:
                self.ui_queue.put(("ai_reply_error", format_ai_error(exc)))

        threading.Thread(target=_worker, daemon=True).start()

    def _jump_and_suggest_reply(self) -> None:
        self.tabview.set(TAB_AI_NAME)
        self._schedule_webview_sync()
        self._suggest_smart_replies()

    def _suggest_smart_replies(self) -> None:
        if not self._require_ai_on(show_in_output=True):
            return

        recent = self.store.get_recent_context(limit=6)
        draft_hint = self.reply_input.get("1.0", "end").strip()
        if not recent and not draft_hint:
            self._set_output_text("⚠️ Suggest Reply ke liye kuch live captions capture hone dein (ya draft box me topic likhein).")
            return

        self.suggest_btn.configure(state="disabled", text="⏳ Thinking...")
        self._set_toast("💡 Generating 3 smart replies...")

        prompt = (
            "Based on this Microsoft Teams discussion, write exactly 3 short, natural, 100% human-sounding "
            "English replies (1. Confirm/On it, 2. Checking/Will update shortly, 3. Quick clarify). "
            'Return ONLY a JSON array of 3 strings like ["reply 1", "reply 2", "reply 3"]. '
            f"Captions: {recent or '(none)'} Note: {draft_hint or '(none)'}"
        )

        if self._is_google_public_mode():
            self._dispatch_hidden_google_query(prompt, mode="multi", purpose="suggest")
            return

        def _worker() -> None:
            try:
                if self._gemini_client is None:
                    api_key = (self.cfg.get("api_key") or "").strip()
                    if not api_key:
                        raise RuntimeError("API_KEY_INVALID")
                    self._gemini_client = genai.Client(api_key=api_key)
                resp = self._gemini_client.models.generate_content(model=self.model_menu.get(), contents=prompt)
                raw = (getattr(resp, "text", None) or "").strip()
                self.ui_queue.put(("suggest_done", self._parse_three_suggestions(raw)))
            except Exception as exc:
                self.ui_queue.put(("suggest_error", format_ai_error(exc)))

        threading.Thread(target=_worker, daemon=True).start()

    @staticmethod
    def _parse_three_suggestions(raw: str) -> List[str]:
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.IGNORECASE)
        m = re.search(r"\[.*\]", cleaned, flags=re.DOTALL)
        if m:
            try:
                parsed = json.loads(m.group(0))
                if isinstance(parsed, list) and parsed:
                    return [str(x).strip() for x in parsed[:3] if str(x).strip()]
            except Exception:
                pass
        lines = [re.sub(r"^\s*[\d\-\*\.]+\s*", "", ln).strip().strip('"') for ln in cleaned.splitlines() if ln.strip()]
        return lines[:3] if lines else [cleaned]

    def _pick_suggestion(self, idx: int) -> None:
        if idx >= len(self.suggest_texts):
            return
        chosen = self.suggest_texts[idx]
        self._set_output_text(chosen)
        try:
            pyperclip.copy(chosen)
            self._set_toast("📋 Suggested reply copied!")
            if self.sound_enabled_var.get():
                play_chime_async(POLISH_DONE_WAV)
        except Exception:
            pass

    def _make_reply_shorter(self) -> None:
        current_out = self.reply_output.get("1.0", "end").strip()
        if current_out and not current_out.startswith(("✨", "⏳", "⚠️", "⏸️")):
            self.reply_input.delete("1.0", "end")
            self.reply_input.insert("1.0", current_out)
        self._generate_ai_reply(extra_instruction="Make it ultra-short (max 1 crisp human sentence).")

    def _copy_ai_output(self) -> None:
        text = self.reply_output.get("1.0", "end").strip()
        if not text or text.startswith(("✨", "⏳", "⚠️", "⏸️")):
            return
        try:
            pyperclip.copy(text)
            self.copy_btn.configure(text="✅ Copied!")
            self.after(1400, lambda: self.copy_btn.configure(text="📋 Copy Answer"))
            self._set_toast("📋 Copied! Press Ctrl+V in Teams")
        except Exception:
            pass

    def _clear_ai_boxes(self) -> None:
        self.reply_input.delete("1.0", "end")
        self._set_output_text("✨ Direct clean English reply yahan aayega...")
        self.suggest_frame.grid_remove()

    def _extract_tasks_ai(self) -> None:
        if not self._require_ai_on(show_in_output=False):
            return
        transcript = self.store.get_full_transcript().strip()
        if not transcript:
            self._set_toast("⚠️ No captions captured yet")
            return

        my_keywords = self.kw_entry.get().strip() or "Not specified"
        self.tasks_btn.configure(state="disabled", text="⏳ Analyzing...")
        self._set_toast("✨ Extracting action items...")

        prompt = (
            f"Analyze this Teams meeting transcript for user ({my_keywords}). "
            "List: 1. My Action Items 2. Team Action Items 3. Key Decisions. "
            f"Transcript: {transcript[-1100:] if self._is_google_public_mode() else transcript}"
        )

        if self._is_google_public_mode():
            self._dispatch_hidden_google_query(prompt, mode="multi", purpose="tasks")
            return

        def _worker() -> None:
            try:
                if self._gemini_client is None:
                    api_key = (self.cfg.get("api_key") or "").strip()
                    if not api_key:
                        raise RuntimeError("API_KEY_INVALID")
                    self._gemini_client = genai.Client(api_key=api_key)
                resp = self._gemini_client.models.generate_content(model=self.model_menu.get(), contents=prompt)
                summary = (getattr(resp, "text", None) or "").strip()
                if self.store.log_path:
                    summary_path = self.store.log_path.with_name(self.store.log_path.stem + "_Summary.md")
                    summary_path.write_text(summary + "\n", encoding="utf-8")
                self.ui_queue.put(("tasks_done", summary))
            except Exception as exc:
                self.ui_queue.put(("tasks_error", format_ai_error(exc)))

        threading.Thread(target=_worker, daemon=True).start()

    def _show_summary_popup(self, summary_text: str) -> None:
        win = ctk.CTkToplevel(self)
        win.title("✨ Meeting Summary & Action Items")
        win.geometry("640x480")
        win.attributes("-topmost", True)
        win.after(80, lambda: set_window_stealth(win, enable=self.stealth_enabled))
        self._register_modal(win)

        box = ctk.CTkTextbox(win, wrap="word", font=ctk.CTkFont(family="Segoe UI", size=13))
        box.pack(fill="both", expand=True, padx=12, pady=(12, 8))
        box.insert("1.0", summary_text)

        btn_row = ctk.CTkFrame(win, fg_color="transparent")
        btn_row.pack(fill="x", padx=12, pady=(0, 12))

        def _copy() -> None:
            pyperclip.copy(summary_text)
            copy_b.configure(text="✅ Copied!")

        copy_b = ctk.CTkButton(btn_row, text="📋 Copy Summary", fg_color="#16a34a", command=_copy)
        copy_b.pack(side="left")
        ctk.CTkButton(btn_row, text="Close", fg_color="#3f3f46", command=win.destroy).pack(side="right")

    # --------------------------------------------------------------------------
    # UI QUEUE & SHUTDOWN
    # --------------------------------------------------------------------------
    def _drain_ui_queue(self) -> None:
        try:
            while True:
                kind, payload = self.ui_queue.get_nowait()

                if kind == "hotkey_boss":
                    self._toggle_boss_key()
                elif kind == "hotkey_polish":
                    self._instant_polish_clipboard()
                elif kind == "toast":
                    self._set_toast(payload)
                elif kind == "webview_event":
                    self._handle_webview_event(payload)
                elif kind == "captions_batch":
                    changed = False
                    mention_alert = False
                    for sp, tx in payload:
                        ch, is_alert = self.store.ingest(sp, tx)
                        changed = changed or ch
                        mention_alert = mention_alert or is_alert
                    if changed:
                        self._render_captions()
                    if mention_alert:
                        self._flash_mention_alert()
                        self._set_toast("🔔 MENTION ALERT!")
                elif kind == "ai_reply_done":
                    self._reset_ai_buttons()
                    self._set_output_text(payload)
                    self._set_toast("✅ Reply ready!")
                elif kind == "instant_polish_done":
                    self._reset_ai_buttons()
                    self._set_output_text(payload)
                    if self.sound_enabled_var.get():
                        play_chime_async(POLISH_DONE_WAV)
                    self._set_toast("⚡ Copied! Press Ctrl+V in Teams")
                elif kind == "ai_reply_error":
                    self._reset_ai_buttons()
                    self._set_output_text(payload)
                    self._set_toast("❌ AI Error")
                elif kind == "suggest_done":
                    self._show_suggestions(payload)
                elif kind == "suggest_error":
                    self._reset_ai_buttons()
                    self._set_output_text(payload)
                    self._set_toast("❌ Suggest Error")
                elif kind == "tasks_done":
                    self._reset_ai_buttons()
                    self._set_toast("✅ Summary ready!")
                    self._show_summary_popup(payload)
                elif kind == "tasks_error":
                    self._reset_ai_buttons()
                    self._show_summary_popup(payload)

        except queue.Empty:
            pass

        self.after(100, self._drain_ui_queue)

    def _show_suggestions(self, items: List[str]) -> None:
        self._reset_ai_buttons()
        self.suggest_texts = items
        labels = ["👍 Direct: ", "⏳ Checking: ", "❓ Clarify: "]
        for i, btn in enumerate(self.suggest_cards):
            if i < len(items):
                btn.configure(text=f"{labels[i] if i < 3 else ''}{items[i]}")
                btn.pack(fill="x", padx=8, pady=(0, 4))
            else:
                btn.pack_forget()
        self.suggest_frame.grid()
        if items:
            self._set_output_text(items[0])
        self._set_toast("💡 3 Smart Replies ready!")

    def _handle_webview_event(self, evt: dict) -> None:
        ev = evt.get("event")
        req_id = int(evt.get("req_id") or 0)
        meta = self._req_meta.get(req_id, {})
        purpose = meta.get("purpose", "polish")

        if ev == "ready":
            self._sync_webview_pane()
        elif ev == "query_result":
            text = (evt.get("text") or "").strip()
            self._reset_ai_buttons()
            if purpose == "suggest":
                self._show_suggestions(self._parse_three_suggestions(text))
            elif purpose == "tasks":
                if self.store.log_path:
                    try:
                        summary_path = self.store.log_path.with_name(self.store.log_path.stem + "_Summary.md")
                        summary_path.write_text(text + "\n", encoding="utf-8")
                    except Exception:
                        pass
                self._set_toast("✅ Summary ready!")
                self._show_summary_popup(text)
            else:
                self._set_output_text(text)
                if meta.get("auto_copy") and text:
                    try:
                        pyperclip.copy(text)
                    except Exception:
                        pass
                    if self.sound_enabled_var.get():
                        play_chime_async(POLISH_DONE_WAV)
                    self._set_toast("⚡ Polished & Copied! Press Ctrl+V")
                else:
                    self._set_toast("✅ Clean reply ready!")
        elif ev in ("needs_user_view", "query_timeout", "query_error"):
            self._reset_ai_buttons()
            reason = evt.get("reason") or evt.get("message") or "Unable to fetch reply."
            self._set_output_text(f"⚠️ {reason}")
            self._set_toast("⚠️ Click 👁️ to view page")
        elif ev == "bridge_error":
            self._reset_ai_buttons()
            self._set_output_text(f"⚠️ WebView worker error: {evt.get('message')}")

    def _on_close(self) -> None:
        self.capturing = False
        self.hotkeys.stop()
        self.webview_bridge.stop()
        self.destroy()


if __name__ == "__main__":
    app = TeamsStealthAssistantApp()
    app.mainloop()
