"""Testers fundadores (founding testers): the first people who tested IsmaVibe
for Google Play. Their names stay in About forever, and each one picked a
favorite song: when it plays, the narrator dedicates it to them.

testers.json, one entry per person (link is optional):
    {"name": "Ana", "link": "https://github.com/ana", "song": "Livin' on a Prayer", "artist": "Bon Jovi"}
"""

from __future__ import annotations

import json
import re
import unicodedata
import zlib
from pathlib import Path

DATA = Path(__file__).with_name("testers.json")
_cache: dict = {}


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\s*[\(\[].*?[\)\]]", "", s)          # (Remastered), [Live]…
    s = re.split(r"\s+-\s+", s)[0]                      # " - 2003 Remaster"
    s = s.replace("&", "and")
    s = re.sub(r"ing\b", "in", s.replace("'", ""))      # livin' = living
    return re.sub(r"[^a-z0-9]", "", s)


def _first_artist(a: str) -> str:
    return re.split(r",|&| feat\.? | ft\.? | x ", a or "", maxsplit=1)[0]


def load(path: Path | None = None) -> list[dict]:
    p = Path(path or DATA)
    try:
        mt = p.stat().st_mtime
    except OSError:
        return []
    if _cache.get("path") == p and _cache.get("mt") == mt:
        return _cache["list"]
    try:
        raw = json.loads(p.read_text(encoding="utf-8")).get("testers") or []
    except Exception:  # noqa: BLE001
        raw = []
    out = []
    for t in raw:
        if isinstance(t, dict) and str(t.get("name") or "").strip():
            out.append({"name": str(t["name"]).strip(), "link": str(t.get("link") or "").strip(),
                        "song": str(t.get("song") or "").strip(), "artist": str(t.get("artist") or "").strip()})
    _cache.update(path=p, mt=mt, list=out)
    return out


def credits(path: Path | None = None) -> list[dict]:
    """What About shows: names, links and their songs."""
    return [{"name": t["name"], "link": t["link"] if t["link"].startswith("https://") else "",
             "song": t["song"], "artist": t["artist"]} for t in load(path)]


def fans(title: str, artist: str, path: Path | None = None) -> list[str]:
    """The names of the testers whose favorite this song is."""
    ti, ar = _norm(title), _norm(_first_artist(artist))
    if not ti:
        return []
    out = []
    for t in load(path):
        if t["song"] and _norm(t["song"]) == ti and (not t["artist"] or _norm(_first_artist(t["artist"])) == ar):
            out.append(t["name"])
    return out


def _names(names: list[str], lang: str) -> str:
    if len(names) == 1:
        return names[0]
    return ", ".join(names[:-1]) + (" y " if lang == "es" else " and ") + names[-1]


def dedication(names: list[str], title: str, lang: str = "es", short: bool = False) -> str:
    """One line for the narrator, e.g. «Livin' on a Prayer», la favorita de Ana.
    short: the line already says the title, so don't repeat it."""
    if not names:
        return ""
    who = _names(names, lang)
    seed = zlib.crc32(f"{who}|{title}".encode("utf-8"))
    if lang == "en":
        poss = who + ("'" if who.endswith("s") else "'s")
        opts = ([f"{poss} favorite!", f"This one goes out to {who}, it's their favorite.",
                 f"Dedicated to {who}: their favorite song."] if short else
                [f"\"{title}\", {poss} favorite!", f"This one goes out to {who}: \"{title}\".",
                 f"\"{title}\", the favorite of {who}!"])
    else:
        opts = ([f"¡La favorita de {who}!", f"Esta va para {who}, su favorita.",
                 f"Va dedicada a {who}: es su favorita."] if short else
                [f"«{title}», la favorita de {who}.", f"Esta va para {who}: «{title}».",
                 f"«{title}», ¡la favorita de {who}!"])
    return opts[seed % len(opts)]


def with_dedication(text: str, names: list[str], title: str, lang: str = "es") -> str:
    """The narrator's line with the dedication right after the sentence that names
    the song (or before the send-off, if none does)."""
    if not names:
        return text
    if not text:
        return dedication(names, title, lang)
    parts = re.split(r"(?<=[.!?…»\"])\s+(?=[A-ZÁÉÍÓÚÑ¡¿«\"0-9])", text.strip())
    ti = _norm(title)
    at = next((i for i, p in enumerate(parts) if ti and ti in _norm(p.replace("«", " ").replace("»", " ")
                                                                    .replace('"', " "))), None)
    d = dedication(names, title, lang, short=at is not None)
    if at is None:
        at = max(len(parts) - 2, 0) if len(parts) > 1 else 0
    parts.insert(at + 1, d)
    return " ".join(parts)
