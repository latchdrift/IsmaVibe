"""Epic mode: only anthems, the songs a whole crowd sings together.

No music database says whether a song is "epic", so people do:
  1. A starter list of well-known anthems (below), so it works from day one.
  2. Public Deezer playlists that people made and named "stadium anthems",
     "epic rock", "himnos"…: a song is in when at least two of them agree.
  3. Each one is found on the music service (TIDAL or YouTube Music), gets its
     BPM and key, and the deck ranks them against the song that's playing.

Same background job and two-week cache as "explore a country" (explore.py),
in vibedeck-epic.json. Nothing is downloaded until someone turns it on.
"""

from __future__ import annotations

import itertools
import logging
import re
import threading
import time

from . import deezer_rate
from .explore import CountryExplorer, norm, same_artist

log = logging.getLogger("vibedeck.epic")

KEY = "EPIC"
MAX_SONGS = 90
PER_ARTIST = 3
AGREE = 2                 # playlists that must include a song
PLAYLISTS_PER_SEARCH = 4
NOT_THE_SONG = re.compile(r"workout|remix|karaoke|tribute|cover|made famous|\bbpm\b", re.I)
SEARCHES = ("stadium anthems", "epic rock anthems", "sing along anthems", "himnos del rock", "rock en español himnos")

STARTERS = [
    ("Tears for Fears", "Shout"), ("Tears for Fears", "Everybody Wants to Rule the World"),
    ("Queen", "We Are the Champions"), ("Queen", "Bohemian Rhapsody"), ("Queen", "Radio Ga Ga"),
    ("U2", "Where the Streets Have No Name"), ("U2", "With or Without You"),
    ("Coldplay", "Viva la Vida"), ("Coldplay", "Fix You"),
    ("Simple Minds", "Don't You (Forget About Me)"), ("Simple Minds", "Alive and Kicking"),
    ("Bon Jovi", "Livin' on a Prayer"), ("Journey", "Don't Stop Believin'"),
    ("Europe", "The Final Countdown"), ("Scorpions", "Wind of Change"),
    ("Toto", "Africa"), ("Phil Collins", "In the Air Tonight"), ("Peter Gabriel", "Biko"),
    ("David Bowie", "Heroes"), ("The Beatles", "Hey Jude"), ("Oasis", "Don't Look Back in Anger"),
    ("The Verve", "Bitter Sweet Symphony"), ("Pink Floyd", "Another Brick in the Wall, Pt. 2"),
    ("Bruce Springsteen", "Born to Run"), ("The Killers", "All These Things That I've Done"),
    ("Arcade Fire", "Wake Up"), ("My Chemical Romance", "Welcome to the Black Parade"),
    ("Muse", "Uprising"), ("Muse", "Knights of Cydonia"), ("Imagine Dragons", "Radioactive"),
    ("Florence + The Machine", "Dog Days Are Over"), ("Metallica", "Nothing Else Matters"),
    ("The White Stripes", "Seven Nation Army"), ("Foo Fighters", "Best of You"),
    ("M83", "Outro"), ("Kings of Leon", "Use Somebody"), ("Guns N' Roses", "November Rain"),
    ("Soda Stereo", "De Música Ligera"), ("Héroes del Silencio", "Entre Dos Tierras"),
    ("Los Prisioneros", "El Baile de los Que Sobran"), ("Maná", "Rayando el Sol"),
    ("Enanitos Verdes", "Lamento Boliviano"), ("Aterciopelados", "Bolero Falaz"),
    ("Fito Páez", "Mariposa Tecknicolor"), ("Charly García", "Los Dinosaurios"),
    ("Mägo de Oz", "Fiesta Pagana"), ("Caifanes", "La Negra Tomasa"),
]


def song_key(artist: str, title: str) -> tuple[str, str]:
    """Same song across releases: no "(Remastered 2011)", no " - Live", first artist only."""
    t = re.sub(r"\s*[\(\[].*?[\)\]]", "", title or "") or title
    t = re.split(r"\s+-\s+", t)[0]
    a = re.split(r",|&| feat\.? | ft\.? ", artist or "", maxsplit=1)[0]
    return norm(t), norm(a)


STARTER_KEYS = {song_key(a, t) for a, t in STARTERS}


class EpicFinder(CountryExplorer):
    def __init__(self, catalog, enrich, cache_path=None, session=None, on_progress=None, song_source=None,
                 pause: float = .15):
        super().__init__(catalog, enrich, cache_path, session, on_progress)
        self.song_source = song_source or self._songs
        self.pause = pause               # between catalog searches, easy on the service

    def start(self, cc: str = KEY, refresh: bool = False) -> dict:
        with self._lock:
            if KEY not in self._jobs and (refresh or KEY not in self._done):
                self._jobs[KEY] = {"cc": KEY, "phase": "artists", "songs": 0, "done": 0, "started": time.time()}
                threading.Thread(target=self._run, args=(KEY,), name="vibedeck-epic", daemon=True).start()
        return self.status(KEY)

    def keys(self) -> set:
        """The anthems found so far, to spot them in a song's radio too."""
        return {song_key(t.get("artist", ""), t.get("title", "")) for t in self.tracks(KEY)}

    def anthem(self, artist: str, title: str) -> bool:
        """Is this song one of the anthems? (also before the list has been searched)"""
        k = song_key(artist, title)
        return k in STARTER_KEYS or k in self.keys()

    def _songs(self) -> list[tuple[str, str]]:
        out, seen = [], set()

        def add(artist, title):
            k = song_key(artist, title)
            if k[0] and k not in seen:
                seen.add(k)
                out.append((artist, title))
        for a, t in STARTERS:
            add(a, t)
        try:
            for a, t in self._from_playlists():
                add(a, t)
        except Exception as e:  # noqa: BLE001
            log.info("no anthem playlists this time, starter list only: %s", e)
        return out[:MAX_SONGS]

    def _from_playlists(self) -> list[tuple[str, str]]:
        """Songs that at least AGREE different playlists of the same search share, most
        agreed first, one search after the other so no language or style takes over."""
        ranked, seen = [], set()
        for q in SEARCHES:
            res = deezer_rate.get(self.http, "https://api.deezer.com/search/playlist", {"q": q, "limit": 25})
            votes, names, sizes, people, took = {}, {}, set(), set(), 0
            for p in res.get("data") or []:
                if took >= PLAYLISTS_PER_SEARCH:
                    break
                n, who = p.get("nb_tracks") or 0, (p.get("user") or {}).get("id")
                if not p.get("id") or p["id"] in seen or not 15 <= n <= 300:   # no dumps of a thousand songs
                    continue
                if n in sizes or (who and who in people):    # a copy of the same playlist isn't another opinion
                    continue
                seen.add(p["id"])
                sizes.add(n)
                people.add(who)
                took += 1
                body = deezer_rate.get(self.http, f"https://api.deezer.com/playlist/{p['id']}/tracks", {"limit": 100})
                mine = {}
                for t in body.get("data") or []:
                    a, ttl = (t.get("artist") or {}).get("name", ""), t.get("title", "")
                    k = song_key(a, ttl)
                    if k[0] and k[1] and not NOT_THE_SONG.search(f"{a} {ttl}"):
                        mine[k] = (a, ttl)
                for k, v in mine.items():
                    votes[k] = votes.get(k, 0) + 1
                    names.setdefault(k, v)
            ranked.append([(k, names[k]) for k in sorted(votes, key=lambda k: -votes[k]) if votes[k] >= AGREE])
        per, done, out = {}, set(), []
        for row in itertools.zip_longest(*ranked):
            for k, name in filter(None, row):
                if k not in done and per.get(k[1], 0) < PER_ARTIST:
                    done.add(k)
                    per[k[1]] = per.get(k[1], 0) + 1
                    out.append(name)
        return out

    def _publish(self, found, n, final):
        keep = [{k: v for k, v in t.items() if not k.startswith("_")} for t in found]
        with self._lock:
            self._done[KEY] = {"at": time.time(), "artists": n, "tracks": keep}
            if final:
                self._jobs.pop(KEY, None)
                if keep:
                    self._save()
                else:
                    self._done.pop(KEY, None)          # nothing found (offline?): try again next time
        self.on_progress()

    def _run(self, cc: str):
        try:
            songs = self.song_source()
            self._step(KEY, phase="songs", total=len(songs))
            found, seen, batch = [], set(), []
            for n, (artist, title) in enumerate(songs, 1):
                try:
                    t = self.catalog.search_track(artist, title)
                except Exception as e:  # noqa: BLE001
                    log.info("search failed for %s - %s: %s", artist, title, e)
                    t = None
                if (t and t.get("id") and t["id"] not in seen and same_artist(artist, t.get("artist", ""))
                        and song_key("", t.get("title", ""))[0] == song_key("", title)[0]):
                    seen.add(t["id"])
                    batch.append(dict(t))
                self._step(KEY, done=n, songs=len(found) + len(batch))
                if len(batch) >= 8 or (n == len(songs) and batch):
                    try:
                        self.enrich(batch)
                    except Exception as e:  # noqa: BLE001
                        log.info("bpm lookup failed: %s", e)
                    found += batch
                    batch = []
                    if n < len(songs) and len(found) in range(8, 32):   # the deck fills up while the rest arrives
                        self._publish(found, n, False)
                time.sleep(self.pause)
            self._publish(found, len(songs), True)
        except Exception as e:  # noqa: BLE001
            log.warning("epic songs failed: %s", e)
            with self._lock:
                self._jobs[KEY] = {"cc": KEY, "phase": "error", "message": str(e)[:200]}
            threading.Timer(60, lambda: self._forget_error(KEY)).start()
            self.on_progress()
