"""Explore a country: music from one country, ranked by how well it fits what's playing.

When someone picks a country on the deck:
  1. Wikidata gives the best-known bands and singers from that country
     (ordered by how many Wikipedias write about them).
  2. The music service (TIDAL or YouTube Music) is searched for each one's songs.
  3. Every song gets its BPM and key, like the regular suggestions.
  4. The deck ranks them against the song that's playing (close BPM, compatible
     key) and fills the screen; Auto-DJ picks from them too.

It runs in the background, step by step, and reports its progress so the deck
can show what it's doing. Results are kept for two weeks in vibedeck-explore.json,
so a country found once comes back right away.
"""

from __future__ import annotations

import json
import logging
import re
import threading
import time
import unicodedata
from pathlib import Path

import requests

from .regions import MAIN, REGIONS, is_region, valid, within

log = logging.getLogger("vibedeck.explore")

SPARQL = "https://query.wikidata.org/sparql"
UA = "IsmaVibe (https://github.com/latchdrift; country explorer)"
KEEP_DAYS = 14
MAX_ARTISTS = 24          # artists asked for on the music service
PER_ARTIST = 3            # songs kept per artist
QUERY = """SELECT ?a ?aLabel ?links WHERE {
  ?c wdt:P297 "%s" .
  { VALUES ?kind { wd:Q215380 wd:Q2088357 wd:Q5741069 } ?a wdt:P31 ?kind ; wdt:P495 ?c . }
  UNION
  { VALUES ?job { wd:Q177220 wd:Q639669 wd:Q488205 wd:Q2252262 wd:Q753110 wd:Q36834 } ?a wdt:P106 ?job ; wdt:P27 ?c . }
  ?a wikibase:sitelinks ?links .
  FILTER(?links >= 3)
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en,es,mul". }
} ORDER BY DESC(?links) LIMIT 120"""

# The same country, but only artists filed under a style (their Wikidata genres'
# English names contain one of these words). So a heavy song playing brings that
# country's rock and metal, not its biggest pop stars.
STYLE_WORDS = {
    "Metal": ("metal", "hardcore", "punk", "grunge"), "Rock": ("rock", "metal", "punk", "grunge"),
    "Punk": ("punk", "hardcore", "ska"), "Hip hop": ("hip hop", "rap", "trap"),
    "Reggaetón": ("reggaeton", "urbano", "latin trap", "dembow"), "Salsa": ("salsa", "son cubano", "timba"),
    "Merengue": ("merengue",), "Bachata": ("bachata",), "Cumbia": ("cumbia", "porro", "champeta"),
    "Vallenato": ("vallenato",),
    "Música latina": ("samba", "bossa nova", "popular brasileira", "forró", "sertanejo", "axé", "tango", "ranchera",
                      "mariachi", "regional mexican", "flamenco", "tropical"), "Bolero": ("bolero", "trova"), "Electrónica": ("electronic", "techno", "house", "trance", "edm"),
    "Disco": ("disco", "funk"), "Jazz": ("jazz",), "Blues": ("blues",), "Reggae": ("reggae", "dub"),
    "Ska": ("ska",), "Country": ("country",), "Folk": ("folk",), "Clásica": ("classical", "opera"),
    "R&B": ("rhythm and blues", "contemporary r&b", "neo soul"), "Soul & Funk": ("soul", "funk"),
}
QUERY_STYLE = """SELECT DISTINCT ?a ?aLabel ?links WHERE {
  ?c wdt:P297 "%s" .
  { VALUES ?kind { wd:Q215380 wd:Q2088357 wd:Q5741069 } ?a wdt:P31 ?kind ; wdt:P495 ?c . }
  UNION
  { VALUES ?job { wd:Q177220 wd:Q639669 wd:Q488205 wd:Q2252262 wd:Q753110 wd:Q36834 } ?a wdt:P106 ?job ; wdt:P27 ?c . }
  ?a wdt:P136 ?g . ?g rdfs:label ?gl . FILTER(LANG(?gl) = "en")
  FILTER(%s)
  ?a wikibase:sitelinks ?links .
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en,es,mul". }
} ORDER BY DESC(?links) LIMIT 150"""


# The artists filed under a style, by any of its names or aliases ("metal" is an alias of heavy
# metal). Only music artists (they have a MusicBrainz id). The best known are chosen first, in the
# inner query, and only those get a name and a country: the whole thing stays quick for big genres.
QUERY_FILED = """SELECT ?a ?aLabel ?links ?cc WHERE {
  { SELECT DISTINCT ?a ?links WHERE {
      { SELECT DISTINCT ?g WHERE { VALUES ?gl { %(names)s } ?g rdfs:label|skos:altLabel ?gl . } }
      ?a wdt:P136 ?g ; wdt:P434 ?mb ; wikibase:sitelinks ?links . %(where)s
      FILTER(?links >= %(least)d)
    } ORDER BY DESC(?links) LIMIT 250 }
  OPTIONAL { ?a wdt:P495|wdt:P27 ?c . ?c wdt:P297 ?cc }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en,es,mul". }
} ORDER BY DESC(?links)"""
WORLD = "WW"      # the key of the world search: "WW:folk metal"


def job_key(cc: str, style: str = "") -> str:
    """'CO' for a country's best-known music, 'CO:Metal' for its music in a style."""
    return f"{cc}:{style}" if style in STYLE_WORDS else cc


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def same_artist(wanted: str, found: str) -> bool:
    """Is the song really by the artist we looked for? (search results bring other people too)"""
    a, b = norm(wanted), norm(found)
    if not a or not b:
        return (wanted or "").strip().lower() in (found or "").lower()   # names in other scripts
    return a == b or f" {a} " in f" {b} "     # "Mohammed Abdu" in "Mohammed Abdu, Rabeh Saqer"


def exact_artist(wanted: str, found: str) -> bool:
    """The artist itself or one of the credited ones, never a longer name that contains it
    ("Ghost" isn't "Ghost Town")."""
    a = norm(wanted)
    if not a:
        return same_artist(wanted, found)
    return a == norm(found) or a in {norm(x) for x in re.split(r",|;|&|/| feat\.? | ft\.? | x ", found or "")}


class CountryExplorer:
    def __init__(self, catalog, enrich, cache_path: Path | None = None, session=None,
                 on_progress=None, artist_source=None, style_source=None, mb=None):
        self.catalog = catalog            # TidalClient / YTMusicClient: search_tracks(query, limit)
        self.enrich = enrich              # adds bpm / key to a list of tracks, in place
        self.cache_path = Path(cache_path) if cache_path else None
        self.http = session or requests.Session()
        self.on_progress = on_progress or (lambda: None)
        self.artist_source = artist_source or self._wikidata
        # with a custom (demo/test) artist list and no style list, a style just uses that list
        self.style_source = style_source or (self._wikidata_style if not artist_source
                                             else (lambda cc, style: self.artist_source(cc)))
        self._wikidata_sources = artist_source is None       # a demo or a test brings its own
        self.mb = mb                      # MusicBrainz request (its own pace), for style searches
        self._lock = threading.Lock()
        self._jobs: dict[str, dict] = {}
        self._fails: dict[str, int] = {}
        self._done: dict[str, dict] = self._load()

    # ------------------------------------------------------------ cache
    def _load(self) -> dict:
        if not self.cache_path:
            return {}
        try:
            d = json.loads(self.cache_path.read_text(encoding="utf-8"))
            fresh = time.time() - KEEP_DAYS * 86400
            # world searches of 0.15.5/6 (no "v") could be empty or off: looked up again
            return {k: v for k, v in d.items() if isinstance(v, dict) and v.get("at", 0) > fresh
                    and (v.get("v") or not k.startswith(WORLD + ":"))}
        except Exception:  # noqa: BLE001
            return {}

    def _save(self):
        if not self.cache_path:
            return
        try:
            tmp = self.cache_path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self._done, ensure_ascii=False), encoding="utf-8")
            tmp.replace(self.cache_path)
        except Exception as e:  # noqa: BLE001
            log.info("explore cache not saved: %s", e)

    # ------------------------------------------------------------ public
    def _fresh_done(self, key: str) -> dict | None:
        """A finished search still worth keeping: two weeks, but only minutes when it came
        out empty or a source was down (with the lock held)."""
        d = self._done.get(key)
        if d and time.time() - d.get("at", 0) < d.get("keep", KEEP_DAYS * 86400):
            return d
        return None

    def tracks(self, cc: str) -> list[dict]:
        """What's found for a search: already while it's still going on."""
        with self._lock:
            job = self._jobs.get(cc) or {}
            if job.get("_found"):
                return [dict(t) for t in job["_found"]]
            d = self._done.get(cc)
            return [dict(t) for t in d["tracks"]] if d else []

    def status(self, cc: str) -> dict:
        """What the deck shows: idle / artists / songs / bpm / done / empty / error, with counts."""
        if not cc:
            return {"cc": "", "phase": "idle"}
        with self._lock:
            job = self._jobs.get(cc)
            if job:
                out = {k: v for k, v in job.items() if not k.startswith("_")}
                if job.get("_retry_at"):                # a countdown for the decks
                    out["retry_in"] = max(0, round(job["_retry_at"] - time.time()))
                elif job.get("started"):
                    out["secs"] = round(time.time() - job["started"])
                return out
            d = self._done.get(cc)
            if d:
                return {"cc": cc, "phase": "done" if d["tracks"] else "empty", "songs": len(d["tracks"]),
                        "artists": d.get("artists", 0)}
        return {"cc": cc, "phase": "idle"}

    def start(self, cc: str, refresh: bool = False, style: str = "") -> dict:
        """Look the country up in the background (nothing to do if it's already known or running).
        With a style ("Metal", "Salsa"…), only that country's artists filed under it."""
        cc = (cc or "").upper()
        if not valid(cc):
            return self.status("")
        key = job_key(cc, style)
        with self._lock:
            if key in self._jobs or (self._fresh_done(key) and not refresh):
                pass
            else:
                self._jobs[key] = {"cc": cc, "style": style if key != cc else "", "phase": "artists",
                                   "songs": 0, "artists": 0, "done": 0, "started": time.time()}
                threading.Thread(target=self._run_region if is_region(cc) else self._run, args=(key,), daemon=True).start()
        return self.status(key)

    def start_world(self, style_key: str) -> dict:
        """One fine style from the whole world, in the background."""
        return self.start_style(WORLD, style_key)

    def start_style(self, cc: str, style_key: str) -> dict:
        """One fine style ("black metal") from a country, or from the whole world (WORLD)."""
        from . import styles as ST
        if style_key not in ST.BY_KEY:
            return self.status("")
        key = f"{cc}:{style_key}"
        with self._lock:
            if key not in self._jobs and not self._fresh_done(key):
                self._jobs[key] = {"cc": cc, "style": style_key, "phase": "artists",
                                   "songs": 0, "artists": 0, "done": 0, "started": time.time()}
                threading.Thread(target=self._run_style, args=(key,), daemon=True).start()
        return self.status(key)

    def _filed(self, style_key: str, cc: str = "") -> list[tuple[str, str]]:
        """(artist, country) filed under a style on Wikidata, best known first."""
        from . import styles as ST
        d = ST.BY_KEY[style_key]
        words = {style_key, *d[5]}
        words |= {f"{w} music" for w in words}
        names = " ".join(f'"{w}"@{l}' for w in sorted(words) for l in ("en", "es") if '"' not in w)
        codes = " ".join(f'"{c}"' for c in REGIONS.get(cc, (cc,)))
        where = f'VALUES ?code {{ {codes} }} ?a wdt:P495|wdt:P27 ?in . ?in wdt:P297 ?code .' if cc else ""
        r = self.http.get(SPARQL, params={"format": "json", "query": QUERY_FILED % {
                              "names": names, "where": where, "least": 0 if cc or d[2] else 15}},
                          headers={"User-Agent": UA, "Accept": "application/sparql-results+json"}, timeout=40)
        r.raise_for_status()
        rows: dict[str, tuple] = {}
        for b in r.json().get("results", {}).get("bindings", []):
            uri, label = b.get("a", {}).get("value"), b.get("aLabel", {}).get("value", "")
            if not label or re.fullmatch(r"Q\d+", label):
                continue
            c = (b.get("cc") or {}).get("value", "").upper()
            if cc and not is_region(cc):
                c = cc
            # someone with two countries: in a region, the one that's there
            if uri not in rows or (is_region(cc) and not within(rows[uri][1], cc) and within(c, cc)):
                rows[uri] = (label, c)
        return [r for r in rows.values() if not is_region(cc) or within(r[1], cc)]

    def _tagged(self, style_key: str, cc: str = "") -> list[tuple[str, str]]:
        """(artist, country) tagged with a style on MusicBrainz, most votes first: one request."""
        from . import styles as ST
        q = f'tag:"{style_key}"' + (" AND country:(" + " OR ".join(f'"{c}"' for c in REGIONS.get(cc, (cc,))) + ")" if cc else "")
        rows = []
        for a in (self.mb("/artist", {"query": q, "limit": 100}) or {}).get("artists") or []:
            votes = max((int(t.get("count") or 0) for t in a.get("tags") or []
                         if ST.key_of(t.get("name", "")) == style_key), default=0)
            if votes > 0 and a.get("name"):
                rows.append((votes, a["name"], a.get("country") or ""))
        rows.sort(key=lambda r: -r[0])
        return [(n, c) for _, n, c in rows]

    # ------------------------------------------------------------ the job
    def _step(self, cc, **kw):
        with self._lock:
            if cc in self._jobs:
                self._jobs[cc].update(kw)        # the decks read this through /api/state

    @staticmethod
    def _mixed(rows: list[tuple[str, str]]) -> list[tuple[str, str]]:
        """Best known first, but taking turns with each country's best known, so a world
        radio has Finland, Spain or India and not only the two countries with most bands."""
        by_cc: dict[str, list] = {}
        for r in rows:
            by_cc.setdefault(r[1], []).append(r)
        order = sorted(by_cc, key=lambda c: -len(by_cc[c]))
        turns = [by_cc[c][n] for n in range(max(map(len, by_cc.values()), default=0))
                 for c in order if n < len(by_cc[c])]
        out, seen = [], set()
        for pair in zip(rows, turns):
            for r in pair:
                if r[0].lower() not in seen:
                    seen.add(r[0].lower())
                    out.append(r)
        return out

    def _run_style(self, key: str):
        """Known artists of the style first (songs on the deck in seconds), then the ones
        Wikidata files under it, or MusicBrainz if Wikidata brings few or doesn't answer."""
        from .seeds import seeds
        cc, _, style = key.partition(":")
        where = "" if cc == WORLD else cc
        found: list[dict] = []
        who: list[str] = []                       # the sources that didn't answer
        try:
            asked: set[str] = set()
            tries = {"ok": 0, "bad": 0}
            most = MAX_ARTISTS * 2
            if self._wikidata_sources:
                first = seeds(style, where)[:MAX_ARTISTS]
                self._songs_of(key, first, found, asked, tries, seed=True)
                more, answered = [], 0
                try:
                    more = self._filed(style, where)
                    answered += 1
                except Exception as e:  # noqa: BLE001
                    who.append("Wikidata")
                    log.info("wikidata style %s: %s", key, e)
                if len(more) < 15 and self.mb:
                    try:
                        more += self._tagged(style, where)
                        answered += 1
                    except Exception as e:  # noqa: BLE001
                        who.append("MusicBrainz")
                        log.info("musicbrainz style %s: %s", key, e)
                more = more if where and not is_region(where) else self._mixed(more)
            else:
                more, answered = [(a, MAIN[cc][0] if is_region(cc) else where) for a in self.artist_source(cc)], 1
            more = [r for r in more if r[0].lower() not in asked][:max(0, most - len(asked))]
            self._songs_of(key, more, found, asked, tries)
            if not found and (tries["bad"] and not tries["ok"]):
                who = [getattr(self.catalog, "label", "") or "TIDAL / YouTube Music"]
                raise RuntimeError("the music service doesn't answer")
            if not found and not answered:         # one that answered "nothing" is an answer
                raise RuntimeError("the music databases don't answer")
            self._measure(key, found)
            keep = [{k: v for k, v in t.items() if not k.startswith("_")} for t in found]
            entry = {"at": time.time(), "artists": len(asked), "tracks": keep, "v": 2}
            if not keep or who:
                entry["keep"] = 600 if not keep else 3600
            with self._lock:
                self._fails.pop(key, None)
                self._done[key] = entry
                self._jobs.pop(key, None)
                self._save()
        except Exception as e:  # noqa: BLE001
            log.warning("style explore failed for %s: %s", key, e)
            with self._lock:
                self._jobs[key] = {"cc": cc, "style": style, "phase": "error", "message": str(e)[:200],
                                   "who": who}
            self._retry_later(key)
        self.on_progress()

    def _songs_of(self, key, rows, found, asked, tries, seed=False):
        """Songs of these artists, three searches at a time; the decks see them as they come."""
        from concurrent.futures import ThreadPoolExecutor
        from . import styles as ST
        cc, _, style = key.partition(":")
        if not rows:
            return
        base = len(asked)
        asked |= {a.lower() for a, _ in rows}
        self._step(key, phase="songs", artists=len(asked))
        have = {t["id"] for t in found}

        def one(row):
            try:
                return row, self.catalog.search_tracks(row[0], limit=10) or [], True
            except Exception as e:  # noqa: BLE001
                log.info("search failed for %s: %s", row[0], e)
                return row, [], False
        with ThreadPoolExecutor(3) as pool:
            for n, ((name, country), res, ok) in enumerate(pool.map(one, rows), 1):
                tries["ok" if ok else "bad"] += 1
                mine = 0
                for t in res:
                    if mine >= PER_ARTIST or not t or not t.get("id") or t["id"] in have:
                        continue
                    if not exact_artist(name, t.get("artist", "")):
                        continue
                    have.add(t["id"])
                    if style in ST.BY_KEY:
                        t["world_style"] = style            # filed under it
                    if seed:
                        t["seed"] = True
                    if country:
                        t["country"] = country
                    found.append(t)
                    mine += 1
                with self._lock:
                    if key in self._jobs:
                        self._jobs[key].update(done=base + n, songs=len(found), _found=list(found))
                if n in (3, 8) or n % 8 == 0 or n == len(rows):
                    self.on_progress()

    def _measure(self, key, found):
        self._step(key, phase="bpm", done=0, total=len(found))
        for i in range(0, len(found), 6):               # BPM and key, a few at a time
            try:
                self.enrich(found[i:i + 6])
            except Exception as e:  # noqa: BLE001
                log.info("bpm lookup failed: %s", e)
            self._step(key, done=min(i + 6, len(found)))

    REGION_COUNTRIES = 6      # countries of a region asked one by one
    REGION_EACH = 5           # artists taken from each

    def _run_region(self, key: str):
        """A whole region ("R-SA"), of any style or of one family ("R-SA:Metal"): the artists
        IsmaVibe already knows from there (songs in seconds), then the best known of its
        main countries, taking turns so one country doesn't fill it."""
        from .seeds import seeds_from
        cc, _, style = key.partition(":")
        found: list[dict] = []
        who: list[str] = []
        try:
            asked: set[str] = set()
            tries = {"ok": 0, "bad": 0}
            first = self._mixed(seeds_from(cc, style))[:MAX_ARTISTS] if self._wikidata_sources else []
            self._songs_of(key, first, found, asked, tries, seed=True)
            more, answered = [], 0
            countries = MAIN[cc][:self.REGION_COUNTRIES if self._wikidata_sources else 1]
            for c in countries:
                try:
                    names = self.style_source(c, style) if style else self.artist_source(c)
                    answered += 1
                    names = [n for n in names if n.lower() not in asked]
                    more += [(n, c) for n in names[:self.REGION_EACH if len(countries) > 1 else MAX_ARTISTS]]
                except Exception as e:  # noqa: BLE001
                    who = ["Wikidata"]
                    log.info("region %s, %s: %s", key, c, e)
                    if not answered:
                        break                   # the source is down: don't wait for it six times
            self._songs_of(key, self._mixed(more), found, asked, tries)
            if not found and tries["bad"] and not tries["ok"]:
                who = [getattr(self.catalog, "label", "") or "TIDAL / YouTube Music"]
                raise RuntimeError("the music service doesn't answer")
            if not found and not answered:
                raise RuntimeError("the music databases don't answer")
            self._measure(key, found)
            entry = {"at": time.time(), "artists": len(asked), "v": 2,
                     "tracks": [{k: v for k, v in t.items() if not k.startswith("_")} for t in found]}
            if not found or who:
                entry["keep"] = 600 if not found else 3600
            with self._lock:
                self._fails.pop(key, None)
                self._done[key] = entry
                self._jobs.pop(key, None)
                self._save()
        except Exception as e:  # noqa: BLE001
            log.warning("region explore failed for %s: %s", key, e)
            with self._lock:
                self._jobs[key] = {"cc": cc, "phase": "error", "message": str(e)[:200], "who": who}
            self._retry_later(key)
        self.on_progress()

    def _run(self, key: str):
        cc, _, style = key.partition(":")
        try:
            artists = (self.style_source(cc, style) if style else self.artist_source(cc))[:MAX_ARTISTS]
            self._step(key, phase="songs", artists=len(artists), done=0)
            found, seen = [], set()
            for n, name in enumerate(artists, 1):
                try:
                    res = self.catalog.search_tracks(name, limit=10) or []
                except Exception as e:  # noqa: BLE001
                    log.info("search failed for %s: %s", name, e)
                    res = []
                mine = 0
                for t in res:
                    if mine >= PER_ARTIST or not t or not t.get("id") or t["id"] in seen:
                        continue
                    if not same_artist(name, t.get("artist", "")):
                        continue
                    seen.add(t["id"])
                    t["country"] = cc
                    found.append(t)
                    mine += 1
                self._step(key, done=n, songs=len(found))
            self._measure(key, found)
            keep = [{k: v for k, v in t.items() if not k.startswith("_")} for t in found]
            with self._lock:
                self._done[key] = {"at": time.time(), "artists": len(artists), "tracks": keep}
                self._jobs.pop(key, None)
                self._save()
        except Exception as e:  # noqa: BLE001
            log.warning("country explore failed for %s: %s", key, e)
            with self._lock:
                self._jobs[key] = {"cc": cc, "phase": "error", "message": str(e)[:200]}
            self._retry_later(key)
        self.on_progress()

    def _retry_later(self, key):
        """Tried again by itself: after 15 s, then 30, 60 and 120, so a source that's
        resting isn't hammered. The decks show the countdown."""
        with self._lock:
            n = self._fails[key] = self._fails.get(key, 0) + 1
            wait = min(120, 15 * 2 ** (n - 1))
            self._jobs[key].update(_retry_at=time.time() + wait, wait=wait, tries=n)
        t = threading.Timer(wait, lambda: self._forget_error(key))
        t.daemon = True
        t.start()

    def _forget_error(self, cc):
        with self._lock:
            if (self._jobs.get(cc) or {}).get("phase") == "error":
                self._jobs.pop(cc, None)
        self.on_progress()                # the decks ask again, and that starts the new try

    def _wikidata_style(self, cc: str, style: str) -> list[str]:
        words = STYLE_WORDS.get(style, ())
        cond = " || ".join(f'CONTAINS(LCASE(?gl), "{w}")' for w in words) or "false"
        return self._names(QUERY_STYLE % (cc, cond))

    def _wikidata(self, cc: str) -> list[str]:
        return self._names(QUERY % cc)

    def _names(self, query: str) -> list[str]:
        r = self.http.get(SPARQL, params={"query": query, "format": "json"},
                          headers={"User-Agent": UA, "Accept": "application/sparql-results+json"}, timeout=40)
        r.raise_for_status()
        names, seen = [], set()
        for b in r.json().get("results", {}).get("bindings", []):
            uri, label = b.get("a", {}).get("value"), b.get("aLabel", {}).get("value", "")
            if not label or uri in seen or re.fullmatch(r"Q\d+", label):
                continue
            seen.add(uri)
            names.append(label)
        return names
