"""Party mode: guests scan a QR code and ask for songs from their phones.

The host turns it on from the deck. IsmaVibe then shows a QR code with a
link like http://192.168.1.20:5000/fiesta?k=<code>. Anyone on the same
Wi-Fi who opens it can see what's playing and put songs at the end of the
queue, without installing anything. Nothing leaves the home network.

The code changes every time the party starts, so an old photo of the QR
doesn't work at the next party. Each guest waits a little between
requests and can't have too many songs waiting, so nobody takes over.
"""

from __future__ import annotations

import secrets
import socket
import threading
import time

from .qrcodegen import QrCode

GAP_SECONDS = 20        # a guest waits this long between two requests
MAX_WAITING = 3         # songs one guest can have waiting in the queue
LOG_SIZE = 30


def lan_ip() -> str:
    """This device's address on the home network (no traffic is sent)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
    except OSError:
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip


def qr_svg(text: str, dark: str = "#0b0b10", light: str = "#ffffff") -> str:
    """The QR code as a small SVG (one path, crisp at any size)."""
    qr = QrCode.encode_text(text, QrCode.Ecc.MEDIUM)
    n, border = qr.get_size(), 3
    parts = [f"M{x + border},{y + border}h1v1h-1z"
             for y in range(n) for x in range(n) if qr.get_module(x, y)]
    size = n + border * 2
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" '
            f'shape-rendering="crispEdges"><rect width="100%" height="100%" fill="{light}"/>'
            f'<path d="{"".join(parts)}" fill="{dark}"/></svg>')


def clean_name(name: str) -> str:
    name = "".join(c for c in str(name or "") if c.isprintable() and c not in "<>&\"'")
    return " ".join(name.split())[:20]


class Party:
    def __init__(self, key: str = "", on: bool = False, on_change=None):
        self.on = bool(on and key)
        self.key = key if self.on else ""
        self.since = time.time() if self.on else 0
        self._on_change = on_change
        self._lock = threading.Lock()
        self._guests: dict[str, list] = {}     # guest -> [last request time, [track ids]]
        self.log: list[dict] = []              # recent requests, for the deck's toast
        self.n = 0

    # ------------------------------------------------------------ host
    def start(self) -> dict:
        with self._lock:
            if not self.on:
                self.on, self.key, self.since = True, secrets.token_urlsafe(6), time.time()
                self._guests.clear()
        self._changed()
        return self.status()

    def stop(self) -> dict:
        with self._lock:
            self.on, self.key = False, ""
            self._guests.clear()
        self._changed()
        return self.status()

    def _changed(self):
        if self._on_change:
            try:
                self._on_change(self.key if self.on else "")
            except Exception:  # noqa: BLE001
                pass

    def url(self, port: int, ip: str | None = None) -> str:
        return f"http://{ip or lan_ip()}:{int(port)}/fiesta?k={self.key}" if self.on else ""

    def status(self, port: int | None = None) -> dict:
        out = {"on": self.on, "n": self.n, "last": self.log[-1] if self.log else None}
        if port and self.on:
            out["url"] = self.url(port)
        return out

    # ----------------------------------------------------------- guests
    def allowed(self, key: str) -> bool:
        return self.on and bool(key) and secrets.compare_digest(str(key), self.key)

    def check(self, guest: str, track_id: str, queued: set[str]) -> str:
        """'' if this guest may ask for this song now, else why not."""
        now = time.time()
        with self._lock:
            last, mine = self._guests.get(guest, [0.0, []])
            mine = [t for t in mine if t in queued]          # still waiting
            self._guests[guest] = [last, mine]
            if track_id in queued:
                return "already"
            if now - last < GAP_SECONDS:
                return f"wait:{int(GAP_SECONDS - (now - last)) + 1}"
            if len(mine) >= MAX_WAITING:
                return "full"
        return ""

    def requested(self, guest: str, name: str, track: dict):
        with self._lock:
            last, mine = self._guests.get(guest, [0.0, []])
            self._guests[guest] = [time.time(), mine + [str(track.get("id", ""))]]
            self.n += 1
            self.log = (self.log + [{"n": self.n, "name": clean_name(name),
                                     "title": track.get("title", ""), "artist": track.get("artist", ""),
                                     "at": int(time.time())}])[-LOG_SIZE:]
