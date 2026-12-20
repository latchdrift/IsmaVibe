"""Genre and sub-genres of the song that's playing.

- Main genre: Deezer (the album's genre list), matched by ISRC, no key.
- Sub-genres: MusicBrainz community genres for the recording (by ISRC); when
  the recording has none, the artist's genres. MusicBrainz asks for at most one
  request per second and a meaningful User-Agent, so calls are serialized and
  spaced, and every answer is cached on disk.
"""

from __future__ import annotations

import json
import logging
import threading
import time
from pathlib import Path

import requests

from . import __version__

log = logging.getLogger("vibedeck.genres")

DEEZER = "https://api.deezer.com"
MB = "https://musicbrainz.org/ws/2"
UA = f"VibeDeck/{__version__} ( https://github.com/latchdrift/Sonos-VibeDeck )"
MISS_RETRY = 3 * 24 * 3600
MAX_SUBS = 2


def _nice(name: str) -> str:
    name = (name or "").strip()
    return name[:1].upper() + name[1:] if name else name


class Genres:
    def __init__(self, cache_file: Path | None = None, session: requests.Session | None = None):
        self.cache_file = Path(cache_file) if cache_file else None
        self.http = session or requests.Session()
        self.http.headers["User-Agent"] = UA
        self._lock = threading.Lock()
        self._mb_lock = threading.Lock()
        self._mb_last = 0.0
        self._cache: dict[str, dict] = {}
        if self.cache_file and self.cache_file.exists():
            try:
                self._cache = json.loads(self.cache_file.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                self._cache = {}

    # ------------------------------------------------------------- helpers
    def _save(self):
        if not self.cache_file:
            return
        try:
            self.cache_file.write_text(json.dumps(self._cache, ensure_ascii=False), encoding="utf-8")
        except OSError as e:
            log.debug("genre cache not saved: %s", e)

    def _get(self, url: str, params: dict | None = None):
        r = self.http.get(url, params=params or {}, timeout=8)
        if r.status_code == 404:
            return None
        if r.status_code in (429, 503):
            raise RuntimeError(f"busy ({r.status_code})")
        r.raise_for_status()
        return r.json()

    def _mb(self, path: str, params: dict):
        """MusicBrainz: one request at a time, at least 1.1 s apart."""
        with self._mb_lock:
            wait = self._mb_last + 1.1 - time.time()
            if wait > 0:
                time.sleep(wait)
            try:
                return self._get(MB + path, dict(params, fmt="json"))
            finally:
                self._mb_last = time.time()

    # ------------------------------------------------------------- sources
    def deezer_genre(self, isrc: str, title: str, artist: str) -> str:
        tr = None
        if isrc:
            tr = self._get(f"{DEEZER}/track/isrc:{isrc}")
            if tr and tr.get("error"):
                tr = None
        if not tr and title:
            res = self._get(f"{DEEZER}/search", {"q": f'artist:"{artist}" track:"{title}"', "limit": 1}) or {}
            tr = (res.get("data") or [None])[0]
        alb = ((tr or {}).get("album") or {}).get("id")
        if not alb:
            return ""
        a = self._get(f"{DEEZER}/album/{alb}") or {}
        names = [g.get("name", "") for g in (a.get("genres") or {}).get("data") or []]
        return next((n for n in names if n), "")

    @staticmethod
    def _top(genres: list) -> list[str]:
        g = sorted((x for x in genres or [] if x.get("name")), key=lambda x: -int(x.get("count") or 0))
        return [x["name"] for x in g]

    def mb_genres(self, isrc: str, artist: str) -> tuple[list[str], str]:
        """(genres, 'recording'|'artist')"""
        artist_id = None
        if isrc:
            res = self._mb(f"/isrc/{isrc}", {"inc": "genres artist-credits"}) or {}
            counts: dict[str, int] = {}
            for rec in res.get("recordings") or []:
                for g in rec.get("genres") or []:
                    counts[g["name"]] = counts.get(g["name"], 0) + int(g.get("count") or 1)
                if not artist_id:
                    credit = (rec.get("artist-credit") or [{}])[0]
                    artist_id = (credit.get("artist") or {}).get("id")
            if counts:
                return [n for n, _ in sorted(counts.items(), key=lambda x: -x[1])], "recording"
        if not artist_id and artist:
            res = self._mb("/artist", {"query": f'artist:"{artist}"', "limit": 1}) or {}
            hit = (res.get("artists") or [None])[0]
            if hit and int(hit.get("score") or 0) >= 90:
                artist_id = hit.get("id")
        if artist_id:
            a = self._mb(f"/artist/{artist_id}", {"inc": "genres"}) or {}
            return self._top(a.get("genres")), "artist"
        return [], ""

    # ------------------------------------------------------------- public
    def get(self, isrc: str = "", title: str = "", artist: str = "") -> dict:
        """{"main": "Rock", "subs": ["Hard rock", "Glam metal"], "from": "recording"|"artist"|""}"""
        if not (isrc or title):
            return {"main": "", "subs": []}
        k = isrc or f"{artist.lower()}|{title.lower()}"
        with self._lock:
            hit = self._cache.get(k)
        if hit and (hit.get("main") or hit.get("subs") or time.time() - hit.get("at", 0) < MISS_RETRY):
            return hit
        try:
            main = self.deezer_genre(isrc, title, artist)
        except (requests.RequestException, RuntimeError, ValueError) as e:
            log.info("deezer genre failed for %s – %s: %s", artist, title, e)
            main = ""
        try:
            names, src = self.mb_genres(isrc, artist)
        except (requests.RequestException, RuntimeError, ValueError) as e:
            log.info("musicbrainz genres failed for %s – %s: %s", artist, title, e)
            return {"main": main, "subs": [], "from": "", "partial": True}   # not cached: retry later
        low = main.lower()
        subs = []
        for n in names:
            if n.lower() != low and n.lower() not in (s.lower() for s in subs):
                subs.append(_nice(n))
            if len(subs) >= MAX_SUBS:
                break
        out = {"main": main, "subs": subs, "from": src if subs else "", "at": int(time.time())}
        with self._lock:
            self._cache[k] = out
            if len(self._cache) > 3000:
                for old in list(self._cache)[:300]:
                    self._cache.pop(old, None)
            self._save()
        return out


class DemoGenres:
    MAP = {"energetic": ("Electronic", ["Synthwave", "Nu-disco"]), "festive": ("Latin Music", ["Cumbia", "Salsa"]),
           "mellow": ("Jazz", ["Soul jazz"]), "groovy": ("R&B", ["Neo soul", "Funk"]),
           "warm": ("Pop", ["Indie pop"]), "upbeat": ("Pop", ["Dance-pop"]), "night": ("Electronic", ["Deep house"])}

    def __init__(self, tags_of):
        self.tags_of = tags_of

    def get(self, isrc: str = "", title: str = "", artist: str = "") -> dict:
        tags = self.tags_of(title) or []
        main, subs = self.MAP.get(tags[0] if tags else "", ("Pop", []))
        return {"main": main, "subs": subs, "from": "recording"}
