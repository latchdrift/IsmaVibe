"""The nerd console: a one-line feed of what IsmaVibe is doing under the hood.

Every module can call say("…", "…") with a Spanish and an English line; the
engine's own log messages (INFO and up) land here too. The last 200 lines are
kept in memory (a few tens of KB at most) and the deck asks for the new ones
with its regular /api/state poll, only when the console is turned on.
"""
from __future__ import annotations

import logging
import threading
import time
from collections import deque

MAX_LINES = 200

_lock = threading.Lock()
_lines: deque = deque(maxlen=MAX_LINES)
_seq = 0


def say(es: str, en: str | None = None, kind: str = "info") -> None:
    """Add one line. Never raises: the console must never break the engine."""
    global _seq
    try:
        with _lock:
            _seq += 1
            _lines.append({"n": _seq, "t": round(time.time(), 1), "es": str(es)[:220],
                           "en": str(en or es)[:220], "k": kind})
    except Exception:  # noqa: BLE001
        pass


def since(n: int) -> dict:
    """The lines after number n (at most the last 40), and the newest number."""
    with _lock:
        new = [x for x in _lines if x["n"] > n]
        return {"seq": _seq, "lines": new[-40:]}


def song(t: dict) -> str:
    return f"{t.get('artist') or '?'} – {t.get('title') or '?'}"


class _Handler(logging.Handler):
    """The engine's own log messages, as they are (English)."""
    def emit(self, record):
        try:
            if record.name.startswith("vibedeck.console"):
                return
            msg = record.getMessage().splitlines()[0]
            kind = "warn" if record.levelno >= logging.WARNING else "log"
            say(msg, msg, kind)
        except Exception:  # noqa: BLE001
            pass


_installed = False


def install() -> None:
    global _installed
    if _installed:
        return
    _installed = True
    h = _Handler(level=logging.INFO)
    logging.getLogger("vibedeck").addHandler(h)
