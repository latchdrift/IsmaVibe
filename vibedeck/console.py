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


# ---- the Auto-DJ's moods: a little personality in the console. Chosen from what is
# known about the song (tempo, bright or dark key, how well the next ones fit).
import random  # noqa: E402

def _pick(options):
    return random.choice(options)


# the Auto-DJ's family: a greeting for each one, now and then
LOVES = ("Marrón", "Mavilerias", "Tati", "Walsipun")
_loves_left: list = []


def dj_loves(chance: float = 1 / 6) -> None:
    """About one song in six; everyone gets a turn before anyone repeats."""
    if random.random() >= chance:
        return
    if not _loves_left:
        _loves_left.extend(random.sample(LOVES, len(LOVES)))
    who = _loves_left.pop()
    say(f"💛 El DJ ama a {who}", f"💛 The DJ loves {who}", "dj")


def dj_feels(cur: dict, best: int | None = None) -> None:
    """One line about how the Auto-DJ feels about the song that just started."""
    try:
        name = song(cur)
        bpm = cur.get("bpm") or 0
        cam = str(cur.get("camelot") or "")
        minor = cam.endswith("A")
        opts = []
        if bpm >= 124:
            opts += [("🕺 El Auto-DJ se para a bailar con {s}", "🕺 The Auto-DJ gets up and dances to {s}"),
                     ("⚡ Al Auto-DJ se le acelera el pulso con {s}", "⚡ {s} gets the Auto-DJ's pulse racing")]
        elif bpm and bpm < 92:
            opts += [("😌 El Auto-DJ cierra los ojos y se relaja con {s}", "😌 The Auto-DJ closes its eyes and relaxes with {s}"),
                     ("🌙 El Auto-DJ baja las luces para {s}", "🌙 The Auto-DJ dims the lights for {s}")]
        if minor:
            opts += [("🤔 El Auto-DJ reflexiona con {s}", "🤔 The Auto-DJ gets thoughtful with {s}"),
                     ("💭 Al Auto-DJ le llega la letra de {s}", "💭 The lyrics of {s} hit the Auto-DJ")]
        elif cam:
            opts += [("😊 El Auto-DJ sonríe: le encanta {s}", "😊 The Auto-DJ smiles: it loves {s}"),
                     ("☀️ {s} le alegra el día al Auto-DJ", "☀️ {s} brightens the Auto-DJ's day")]
        if best and best >= 90:
            opts += [("🤩 El Auto-DJ ya tiene la siguiente en mente: hay discos con {b} de vibra",
                      "🤩 The Auto-DJ already has the next one in mind: records with {b} vibe")]
        opts += [("🎧 El Auto-DJ se acomoda los audífonos y tararea {s}", "🎧 The Auto-DJ adjusts its headphones and hums along to {s}"),
                 ("❤️ Al Auto-DJ le gustó {s}", "❤️ The Auto-DJ liked {s}")]
        es, en = _pick(opts)
        say(es.format(s=name, b=best), en.format(s=name, b=best), "dj")
    except Exception:  # noqa: BLE001
        pass


def dj_chose(pick: dict, where_es: str, where_en: str) -> None:
    """The Auto-DJ picking the next song, with a little attitude."""
    try:
        name, m = song(pick), pick.get("match", "?")
        es, en = _pick([
            ("😏 El Auto-DJ sonríe y elige {s} (vibra {m}), {w}", "😏 The Auto-DJ smiles and picks {s} (vibe {m}), {x}"),
            ("🎯 El Auto-DJ lo tiene claro: {s} (vibra {m}), {w}", "🎯 The Auto-DJ knows exactly: {s} (vibe {m}), {x}"),
            ("🧐 El Auto-DJ revisa sus discos y saca {s} (vibra {m}), {w}", "🧐 The Auto-DJ digs through its records and pulls out {s} (vibe {m}), {x}"),
            ("😎 El Auto-DJ guiña un ojo: {s} (vibra {m}), {w}", "😎 The Auto-DJ winks: {s} (vibe {m}), {x}"),
        ])
        say(es.format(s=name, m=m, w=where_es), en.format(s=name, m=m, x=where_en), "dj")
    except Exception:  # noqa: BLE001
        pass


# ---- the deck's own address, announced in the console when nothing else is happening,
# so anyone on the same Wi-Fi (an iPhone's Safari too) can open the full deck.
_url = {"at": 0.0, "v": ""}


def deck_url(port) -> str:
    """http://<this device on the home network>:<port>/ (worked out once a minute)."""
    try:
        if time.time() - _url["at"] > 60:
            from .party import lan_ip
            ip = lan_ip()
            _url["v"] = "" if ip.startswith("127.") or not port else f"http://{ip}:{int(port)}/"
            _url["at"] = time.time()
        return _url["v"]
    except Exception:  # noqa: BLE001
        return ""
