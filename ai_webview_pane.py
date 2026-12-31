r"""
Hidden Background Stealth Edge WebView2 Worker for Teams Stealth Assistant (Final).
- Runs silently with ZERO taskbar icon (WS_EX_TOOLWINDOW) and 100% Screen-Share
  Stealth (WDA_EXCLUDEFROMCAPTURE).
- Loads Google Public AI (google.com/search?udm=50&q=...) invisibly in background,
  waits for the AI answer to finish streaming, extracts ONLY the clean reply text
  (NO Google logo, NO sidebar, NO "Ask anything" bar), and returns it to the app!
- If Google ever asks for sign-in/consent/verification, notifies the user cleanly
  so they can toggle 👁️ View to interact directly (never bypasses any check).
"""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wintypes
import json
import os
import re
import sys
import threading
import time
from pathlib import Path

import webview

APP_DIR = Path(__file__).resolve().parent
PROFILE_DIR = APP_DIR / "webview_profile"

WDA_NONE = 0x00000000
WDA_EXCLUDEFROMCAPTURE = 0x00000011

GWL_EXSTYLE = -20
GWLP_HWNDPARENT = -8
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_APPWINDOW = 0x00040000

SW_HIDE = 0
SW_SHOWNOACTIVATE = 4
SWP_NOZORDER = 0x0004
SWP_NOACTIVATE = 0x0010
SWP_SHOWWINDOW = 0x0040
SWP_HIDEWINDOW = 0x0080

user32 = ctypes.WinDLL("user32", use_last_error=True)
user32.SetWindowDisplayAffinity.argtypes = [wintypes.HWND, wintypes.DWORD]
user32.SetWindowDisplayAffinity.restype = wintypes.BOOL
user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
user32.ShowWindow.restype = wintypes.BOOL
user32.SetWindowPos.argtypes = [
    wintypes.HWND,
    wintypes.HWND,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_int,
    wintypes.UINT,
]
user32.SetWindowPos.restype = wintypes.BOOL

if hasattr(user32, "SetWindowLongPtrW"):
    _GetWindowLongPtr = user32.GetWindowLongPtrW
    _SetWindowLongPtr = user32.SetWindowLongPtrW
else:
    _GetWindowLongPtr = user32.GetWindowLongW
    _SetWindowLongPtr = user32.SetWindowLongW

_GetWindowLongPtr.argtypes = [wintypes.HWND, ctypes.c_int]
_GetWindowLongPtr.restype = ctypes.c_ssize_t
_SetWindowLongPtr.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
_SetWindowLongPtr.restype = ctypes.c_ssize_t

# JS executed inside Google Public AI page to inspect state and extract ONLY the clean answer
JS_INSPECT_GOOGLE_AI = r"""
(() => {
  const url = String(location.href || "");
  const bodyText = (document.body ? (document.body.innerText || "") : "").trim();
  const lowBody = bodyText.toLowerCase();

  // Detect if Google requires user interaction (CAPTCHA / consent / login) — never bypass!
  if (
    url.includes("/sorry/") ||
    url.includes("consent.google") ||
    url.includes("accounts.google") ||
    document.querySelector('iframe[src*="recaptcha"], #captcha-form, form#captcha-form') ||
    lowBody.includes("unusual traffic from your computer") ||
    lowBody.includes("verify you are human")
  ) {
    return { status: "needs_user", url, text: "" };
  }

  // Layer 1: Look for our explicit <<<...>>> answer delimiters (skipping the echoed prompt!)
  const markerRe = /<<<([\s\S]{1,1800}?)>>>/g;
  const markerMatches = [];
  let m;
  while ((m = markerRe.exec(bodyText)) !== null) {
    const candidate = (m[1] || "").trim();
    const low = candidate.toLowerCase();
    if (
      candidate.length >= 2 &&
      !low.includes("your reply here") &&
      !low.includes("triple-bracket") &&
      !low.includes("draft reply:") &&
      !low.includes("correct grammar")
    ) {
      markerMatches.push(candidate);
    }
  }
  if (markerMatches.length > 0) {
    return { status: "ok", source: "markers", text: markerMatches[markerMatches.length - 1] };
  }

  // Layer 2: Look for Google AI Mode boxed reply card (e.g. "Teams Reply" card / pre / code / blockquote)
  const cardEls = document.querySelectorAll('pre, code, blockquote');
  for (const el of cardEls) {
    const t = (el.innerText || "").trim();
    const low = t.toLowerCase();
    if (
      t.length >= 2 &&
      t.length <= 1200 &&
      !low.includes("correct grammar") &&
      !low.includes("draft reply:") &&
      !low.includes("your reply here")
    ) {
      return { status: "ok", source: "card", text: t };
    }
  }

  // Layer 3: Clean line-based extraction from main AI output region
  const root = document.querySelector('[role="main"], main, #search') || document.body;
  const raw = root ? (root.innerText || "") : bodyText;
  const lines = raw.split(/\r?\n/).map(s => s.trim()).filter(Boolean);

  const ignoreExact = new Set([
    "ai mode", "all", "images", "videos", "news", "more", "shopping", "web",
    "ask anything", "teams reply", "reply", "copy", "copied", "feedback",
    "sign in", "settings", "tools", "search", "filters", "sources", "share",
    "good response", "bad response", "regenerate", "ai overview"
  ]);

  const stopPrefixes = [
    "if you'd like", "if you would like", "let me know if", "would you like",
    "ai responses may include mistakes", "generative ai is experimental",
    "ask a follow-up", "ask anything", "related searches", "send feedback",
    "here are a few tips", "note:"
  ];

  // Skip everything up to and including the echoed prompt bubble
  let startIdx = 0;
  for (let i = 0; i < lines.length; i++) {
    const low = lines[i].toLowerCase();
    if (low.includes("draft reply:") || low.includes("correct grammar") || low.includes("based on this microsoft teams")) {
      startIdx = i + 1;
    }
  }

  const kept = [];
  for (let i = startIdx; i < lines.length; i++) {
    const ln = lines[i];
    const low = ln.toLowerCase();
    if (ignoreExact.has(low)) continue;
    if (stopPrefixes.some(p => low.startsWith(p))) break;
    if (low.includes("draft reply:") || low.includes("your reply here")) continue;
    if (ln.length < 2) continue;
    kept.push(ln);
    if (kept.length >= 12) break;
  }

  if (kept.length > 0) {
    return { status: "ok", source: "lines", text: kept.join("\n") };
  }

  return { status: "loading", text: "" };
})();
"""


def clean_extracted_text(text: str, mode: str = "single") -> str:
    """Polishes extracted answer text into a crisp reply with zero boilerplate."""
    t = text.strip()
    t = re.sub(r"^<{2,3}\s*|\s*>{2,3}$", "", t).strip()
    t = re.sub(r"^(?:teams\s+reply|polished\s+reply|reply)\s*:\s*", "", t, flags=re.IGNORECASE).strip()

    if mode == "single":
        lines = [ln.strip() for ln in t.splitlines() if ln.strip()]
        cleaned_lines = []
        for ln in lines:
            low = ln.lower()
            if low.startswith(("if you'd like", "if you would like", "let me know", "would you like", "ai responses may")):
                break
            cleaned_lines.append(ln)
        t = " ".join(cleaned_lines) if cleaned_lines else t
        t = re.sub(r"\s+", " ", t).strip()

    # Strip wrapping quotes after removing prefix/suffix chatter
    if len(t) >= 2 and ((t[0] == '"' and t[-1] == '"') or (t[0] == "'" and t[-1] == "'")):
        t = t[1:-1].strip()
    return t


def emit(event: str, **kwargs) -> None:
    try:
        sys.stdout.write(json.dumps({"event": event, **kwargs}, ensure_ascii=False) + "\n")
        sys.stdout.flush()
    except Exception:
        pass


class HiddenWebViewWorker:
    def __init__(self, win: webview.Window) -> None:
        self.win = win
        self.hwnd: int = 0
        self.parent_hwnd: int = 0
        self.stealth: bool = True
        self.visible: bool = False
        self.last_bounds = (100, 100, 760, 260)
        self.active_req_id: int = 0

    def _resolve_hwnd(self) -> int:
        if self.hwnd:
            return self.hwnd
        try:
            native = getattr(self.win, "native", None)
            if native is not None and getattr(native, "Handle", None) is not None:
                self.hwnd = int(native.Handle.ToInt64())
        except Exception:
            try:
                self.hwnd = int(self.win.native.Handle.ToInt32())
            except Exception:
                self.hwnd = 0
        return self.hwnd

    def apply_window_styles(self) -> None:
        hwnd = self._resolve_hwnd()
        if not hwnd:
            return
        try:
            ex = _GetWindowLongPtr(hwnd, GWL_EXSTYLE)
            ex = (ex | WS_EX_TOOLWINDOW) & ~WS_EX_APPWINDOW
            _SetWindowLongPtr(hwnd, GWL_EXSTYLE, ex)
        except Exception:
            pass
        if self.parent_hwnd:
            try:
                _SetWindowLongPtr(hwnd, GWLP_HWNDPARENT, self.parent_hwnd)
            except Exception:
                pass
        try:
            user32.SetWindowDisplayAffinity(hwnd, WDA_EXCLUDEFROMCAPTURE if self.stealth else WDA_NONE)
        except Exception:
            pass

    def set_bounds(self, x: int, y: int, w: int, h: int, visible: bool) -> None:
        self.last_bounds = (x, y, max(120, w), max(80, h))
        self.visible = visible
        hwnd = self._resolve_hwnd()
        if not hwnd:
            return
        self.apply_window_styles()
        try:
            bx, by, bw, bh = self.last_bounds
            flags = SWP_NOZORDER | SWP_NOACTIVATE | (SWP_SHOWWINDOW if visible else SWP_HIDEWINDOW)
            user32.SetWindowPos(hwnd, 0, bx, by, bw, bh, flags)
            user32.ShowWindow(hwnd, SW_SHOWNOACTIVATE if visible else SW_HIDE)
            user32.SetWindowDisplayAffinity(hwnd, WDA_EXCLUDEFROMCAPTURE if self.stealth else WDA_NONE)
        except Exception:
            pass

    def _poll_for_answer(self, req_id: int, mode: str) -> None:
        # Give navigation a brief head start so we don't read the previous page's DOM
        time.sleep(1.3)
        last_text = ""
        stable_hits = 0
        deadline = time.time() + 22.0

        while time.time() < deadline:
            if req_id != self.active_req_id:
                return  # Superseded by a newer request

            try:
                res = self.win.evaluate_js(JS_INSPECT_GOOGLE_AI)
            except Exception:
                res = None

            if isinstance(res, dict):
                status = res.get("status")
                if status == "needs_user":
                    emit(
                        "needs_user_view",
                        req_id=req_id,
                        reason="Google verification/sign-in screen aa gaya — upar '👁️' button click karke directly view/complete karein.",
                    )
                    return

                if status == "ok":
                    raw_txt = (res.get("text") or "").strip()
                    cleaned = clean_extracted_text(raw_txt, mode=mode)
                    if cleaned:
                        if cleaned == last_text:
                            stable_hits += 1
                            if stable_hits >= 2:
                                emit("query_result", req_id=req_id, text=cleaned)
                                return
                        else:
                            last_text = cleaned
                            stable_hits = 0

            time.sleep(0.45)

        if req_id != self.active_req_id:
            return
        if last_text:
            emit("query_result", req_id=req_id, text=last_text)
        else:
            emit(
                "query_timeout",
                req_id=req_id,
                reason="Google AI response thoda slow hai ya sign-in mang raha hai — '👁️' click karke dekh sakte hain.",
            )

    def handle_command(self, msg: dict) -> None:
        cmd = msg.get("cmd")

        if cmd == "attach":
            self.parent_hwnd = int(msg.get("parent_hwnd") or 0)
            self.stealth = bool(msg.get("stealth", True))
            self.apply_window_styles()
            emit("attached", hwnd=self._resolve_hwnd())

        elif cmd == "bounds":
            if msg.get("parent_hwnd"):
                self.parent_hwnd = int(msg["parent_hwnd"])
            if "stealth" in msg:
                self.stealth = bool(msg["stealth"])
            self.set_bounds(
                int(msg.get("x", self.last_bounds[0])),
                int(msg.get("y", self.last_bounds[1])),
                int(msg.get("w", self.last_bounds[2])),
                int(msg.get("h", self.last_bounds[3])),
                bool(msg.get("visible", self.visible)),
            )

        elif cmd == "stealth":
            self.stealth = bool(msg.get("enabled", True))
            self.apply_window_styles()

        elif cmd == "hide":
            self.visible = False
            hwnd = self._resolve_hwnd()
            if hwnd:
                user32.ShowWindow(hwnd, SW_HIDE)

        elif cmd == "query":
            url = (msg.get("url") or "").strip()
            req_id = int(msg.get("req_id") or 0)
            mode = msg.get("mode") or "single"
            self.active_req_id = req_id
            if url:
                try:
                    self.win.load_url(url)
                    threading.Thread(target=self._poll_for_answer, args=(req_id, mode), daemon=True).start()
                except Exception as exc:
                    emit("query_error", req_id=req_id, message=str(exc))

        elif cmd == "navigate":
            url = (msg.get("url") or "").strip()
            if url:
                try:
                    self.win.load_url(url)
                except Exception as exc:
                    emit("error", message=str(exc))

        elif cmd == "quit":
            try:
                self.win.destroy()
            except Exception:
                pass
            os._exit(0)


def main() -> None:
    PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    win = webview.create_window(
        title="Stealth AI Worker",
        html="<html><body style='background:#0f172a;margin:0'></body></html>",
        width=780,
        height=360,
        x=-2400,
        y=-2400,
        frameless=True,
        easy_drag=False,
        hidden=True,
        background_color="#0f172a",
    )

    worker = HiddenWebViewWorker(win)

    def _stdin_loop() -> None:
        for _ in range(50):
            if worker._resolve_hwnd():
                break
            time.sleep(0.05)
        worker.apply_window_styles()
        emit("ready", hwnd=worker._resolve_hwnd())

        for raw_line in sys.stdin:
            line = raw_line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except Exception:
                continue
            worker.handle_command(msg)

        worker.handle_command({"cmd": "quit"})

    threading.Thread(target=_stdin_loop, daemon=True).start()
    webview.start(
        gui="edgechromium",
        private_mode=False,
        storage_path=str(PROFILE_DIR),
        debug=False,
    )


if __name__ == "__main__":
    main()
