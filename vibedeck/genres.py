"""Genre and sub-genres of the song that's playing.

- Main genre: Deezer (the album's genre list), matched by ISRC, no key.
- Sub-genres: MusicBrainz community genres for the recording (by ISRC); when
  the recording has none, the artist's genres. MusicBrainz asks for at most one
  request per second and a meaningful User-Agent, so calls are serialized and
  spaced, and every answer is cached on disk.
- Backup community source: the artist's genres on GetSongBPM (same key as for
  BPM/key). Used when MusicBrainz is busy or declines (it answers 503 when an
  IP goes over ~1 request/second, e.g. several IsmaVibes on the same network).
"""

from __future__ import annotations

import json
import logging
import threading
import time
from pathlib import Path

import requests

from . import __version__, deezer_rate

log = logging.getLogger("vibedeck.genres")
from .console import say, song as _song_name
from . import styles as ST

DEEZER = "https://api.deezer.com"
WD_SPARQL = "https://query.wikidata.org/sparql"
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
MB = "https://musicbrainz.org/ws/2"
GSB_SEARCH = "https://api.getsong.co/search/"
UA = f"IsmaVibe/{__version__} ( https://github.com/latchdrift/IsmaVibe )"
MISS_RETRY = 3 * 24 * 3600
MAX_SUBS = 2


# Deezer's broad genres, some of which come shortened ("Alternativo" means
# alternative rock). Keys are lower-case, in Spanish and English.
FULL_NAME = {"alternativo": "Rock alternativo", "alternative": "Alternative rock",
             "electro": "Electrónica"}


# same genre written another way (MusicBrainz is in English): not repeated as a sub-genre
SAME_AS = {"rock alternativo": {"alternative rock", "alternative"}, "alternative rock": {"alternative"},
           "electrónica": {"electronic", "electronica"}, "música latina": {"latin"}, "latin music": {"latin"},
           "clásica": {"classical"}, "rap/hip hop": {"hip hop", "rap"}, "soul & funk": {"soul", "funk"}}


# Broad families, to check Deezer's album genre against what the community says
# about the song/artist. (keyword in a MusicBrainz genre -> family, label shown)
FAMILIES = [("metal", "Metal"), ("punk", "Punk"), ("rock", "Rock"), ("grunge", "Rock"),
            ("hip hop", "Hip hop"), ("rap", "Hip hop"), ("trap", "Hip hop"),
            ("reggaeton", "Reggaetón"), ("salsa", "Salsa"), ("merengue", "Merengue"), ("bachata", "Bachata"),
            ("cumbia", "Cumbia"), ("vallenato", "Vallenato"), ("latin", "Música latina"), ("bolero", "Bolero"),
            ("house", "Electrónica"), ("techno", "Electrónica"), ("trance", "Electrónica"), ("electro", "Electrónica"),
            ("edm", "Electrónica"), ("drum and bass", "Electrónica"), ("synth", "Electrónica"),
            ("jazz", "Jazz"), ("blues", "Blues"), ("reggae", "Reggae"), ("ska", "Ska"), ("country", "Country"),
            ("folk", "Folk"), ("classical", "Clásica"), ("r&b", "R&B"), ("soul", "Soul & Funk"), ("funk", "Soul & Funk"),
            ("disco", "Disco"), ("pop", "Pop")]
DEEZER_FAMILY = {"rock alternativo": "Rock", "alternative rock": "Rock", "rock": "Rock", "metal": "Metal",
                 "pop": "Pop", "electrónica": "Electrónica", "electronic": "Electrónica", "dance": "Electrónica",
                 "rap/hip hop": "Hip hop", "reggaetón": "Reggaetón", "reggaeton": "Reggaetón", "salsa": "Salsa",
                 "jazz": "Jazz", "blues": "Blues", "reggae": "Reggae", "country": "Country", "folk": "Folk",
                 "clásica": "Clásica", "classical": "Clásica", "r&b": "R&B", "soul & funk": "Soul & Funk"}


LATIN = {"Salsa", "Merengue", "Bachata", "Cumbia", "Vallenato", "Reggaetón", "Bolero", "Música latina"}
UMBRELLA = {"latin music": LATIN, "música latina": LATIN, "latina": LATIN, "latinoamericana": LATIN, "latin": LATIN,
            "rock": {"Rock", "Metal", "Punk"}, "rock alternativo": {"Rock", "Metal", "Punk"},
            "alternative rock": {"Rock", "Metal", "Punk"}, "metal": {"Metal"},
            "rap/hip hop": {"Hip hop", "Reggaetón"}, "dance": {"Electrónica", "Disco", "Pop"}}


def fits(deezer_main: str, fam: str) -> bool:
    low = (deezer_main or "").lower()
    return fam in UMBRELLA.get(low, set()) or DEEZER_FAMILY.get(low) == fam


def family_of(names_counts: list[tuple[str, int]]) -> str:
    """Most voted broad family among MusicBrainz genres ('' if none matches)."""
    score: dict[str, float] = {}
    for name, count in names_counts:
        n = name.lower()
        for kw, fam in FAMILIES:
            if kw in n:
                score[fam] = score.get(fam, 0) + max(1, count)
                break
    if not score:
        return ""
    # ties: the more specific family wins, "Pop" (the catch-all) last
    order = [fam for _, fam in FAMILIES]
    return max(score, key=lambda f: (score[f], -order.index(f)))


def family_scores(names_counts: list[tuple[str, int]]) -> dict[str, float]:
    """A source's genres as shares per family ({'Metal': 0.8, 'Rock': 0.2})."""
    score: dict[str, float] = {}
    for name, count in names_counts:
        n = (name or "").lower()
        for kw, fam in FAMILIES:
            if kw in n:
                score[fam] = score.get(fam, 0) + max(1, count)
                break
    tot = sum(score.values())
    return {f: v / tot for f, v in score.items()} if tot else {}


MUSIC_WORDS = ("banda", "cantante", "grupo musical", "músico", "rapero", "compositor", "agrupación", "orquesta",
               "band", "singer", "musician", "rapper", "songwriter", "duo", "dúo", "dj ")
TEXT_WORDS = [("música urbana", "Reggaetón"), ("reguet", "Reggaetón"), ("reggaet", "Reggaetón"),
              ("hip-hop", "Hip hop"), ("rhythm and blues", "R&B"), ("electrónica", "Electrónica"),
              ("clásica", "Clásica"), ("balada", "Pop"), ("tropical", "Música latina"), ("rapero", "Hip hop"),
              ("country music", "Country"), ("música country", "Country"), ("country singer", "Country"),
              ("música disco", "Disco"), ("disco music", "Disco")]
TEXT_SKIP = {"country", "disco"}        # "the country's…", "su primer disco" (an album) say nothing of style


def text_scores(low: str) -> dict[str, float]:
    """Style words in an article's first lines, as shares per family; a word in
    the first sentence counts double ("…es una banda de death metal")."""
    import re
    first = low.split(". ")[0]
    score: dict[str, float] = {}
    for kw, fam in TEXT_WORDS + FAMILIES:
        if kw in TEXT_SKIP:
            continue
        pat = r"\b" + re.escape(kw) + (r"\b" if kw in ("pop", "rap", "trap", "ska", "soul", "funk", "folk", "latin", "edm", "reggae", "house") else "")
        n = len(re.findall(pat, low))
        if n:
            score[fam] = score.get(fam, 0) + n + len(re.findall(pat, first))
    tot = sum(score.values())
    return {f: v / tot for f, v in score.items()} if tot else {}


SOURCE_WEIGHT = {"IsmaVibe": 5.0, "Wikipedia": 3.5, "Wikidata": 2.5, "MusicBrainz": 1.5, "Gemini": 2.5}   # the article's first line says what the artist IS; infobox lists are long


def best(shares: dict[str, float]) -> str:
    t = ST.top(shares, 1)
    return t[0] if t else ""


def vote(votes: dict[str, dict[str, float]]) -> tuple[list[str], list[str]]:
    """The artist's styles (most backed first, weighted by source) and the sources that back the main one."""
    total: dict[str, float] = {}
    for src, shares in votes.items():
        for k, v in shares.items():
            total[k] = total.get(k, 0) + v * SOURCE_WEIGHT.get(src, 1.0)
    styles = ST.top(total)
    if not styles:
        return [], []
    win = styles[0]
    return styles, [s for s, sh in votes.items() if sh and ST.sim(best(sh), win) >= 0.85] or list(votes)


def known_for(votes: dict, name: str, sure: bool = True) -> None:
    """IsmaVibe's own list of well-known artists votes too: Queen is classic rock, whatever
    long genre list puts heavy metal first. With sure=False (the song's artist may be a
    namesake) only when another source already points to that family."""
    from .seeds import known_styles
    ks = known_styles(name)
    if ks and not sure:
        fams = {ST.FAMILY[k] for v in votes.values() for k in v}
        ks = [k for k in ks if ST.FAMILY[k] in fams]
    if ks:
        tot = sum(1 / (n + 1) for n in range(len(ks)))
        votes["IsmaVibe"] = {k: 1 / (n + 1) / tot for n, k in enumerate(ks)}


def _disagree(votes: dict[str, dict[str, float]]) -> bool:
    tops = [best(v) for v in votes.values() if v]
    return any(ST.sim(a, b) < 0.85 for a in tops for b in tops)


# Families that sit next to each other on a dance floor. "Mantener" (keep)
# only lets the next song move to the same family or a neighbour, so rock
# never jumps to salsa or country.
NEIGHBORS = {
    "Rock": {"Metal", "Punk", "Blues", "Pop"}, "Metal": {"Rock", "Punk"}, "Punk": {"Rock", "Metal", "Ska"},
    "Hip hop": {"R&B", "Reggaetón"}, "Reggaetón": {"Hip hop", "Música latina"},
    "Salsa": {"Merengue", "Bachata", "Cumbia", "Bolero", "Música latina"},
    "Merengue": {"Salsa", "Bachata", "Cumbia", "Música latina"},
    "Bachata": {"Salsa", "Merengue", "Bolero", "Música latina"},
    "Cumbia": {"Salsa", "Merengue", "Vallenato", "Música latina"}, "Vallenato": {"Cumbia", "Música latina"},
    "Bolero": {"Salsa", "Bachata", "Música latina"},
    "Música latina": {"Salsa", "Merengue", "Bachata", "Cumbia", "Vallenato", "Bolero", "Reggaetón"},
    "Electrónica": {"Disco", "Pop"}, "Disco": {"Electrónica", "Soul & Funk", "Pop"},
    "Jazz": {"Blues", "Soul & Funk"}, "Blues": {"Rock", "Jazz", "Soul & Funk", "Country"},
    "Reggae": {"Ska"}, "Ska": {"Reggae", "Punk"}, "Country": {"Folk", "Blues"}, "Folk": {"Country"},
    "Clásica": set(), "R&B": {"Hip hop", "Soul & Funk", "Pop"},
    "Soul & Funk": {"R&B", "Disco", "Jazz", "Blues"}, "Pop": {"Rock", "Electrónica", "R&B", "Disco"},
}
_LATIN_NAMES = {"latin music", "música latina", "latina", "latin", "latinoamericana"}


def family_label(name: str) -> str:
    """Broad family ("Rock", "Salsa"…) of a genre name from any source; '' if unknown."""
    low = (name or "").strip().lower()
    if not low:
        return ""
    if low in DEEZER_FAMILY:
        return DEEZER_FAMILY[low]
    if low in _LATIN_NAMES:
        return "Música latina"
    return family_of([(low, 1)]) or ST.FAMILY.get(ST.key_of(low), "")


def _country(artist: dict) -> str:
    """2-letter country of a MusicBrainz artist: its own 'country', else the
    country of its area (a band from Medellín is from CO)."""
    cc = (artist.get("country") or "").upper()
    if len(cc) == 2 and cc not in ("XW", "XE", "XU"):   # XW = worldwide, XE = Europe: not a country
        return cc
    for key in ("area", "begin-area"):
        codes = ((artist.get(key) or {}).get("iso-3166-1-codes") or [])
        if codes and len(codes[0]) == 2:
            return codes[0].upper()
    return ""


def genre_fit(a: str | None, b: str | None) -> float | None:
    """1 same family, 0.7 neighbour, 0 a jump; None if either is unknown."""
    if not a or not b:
        return None
    if a == b:
        return 1.0
    if b in NEIGHBORS.get(a, ()) or a in NEIGHBORS.get(b, ()):
        return 0.7
    return 0.0


def full_genre(name: str) -> str:
    return FULL_NAME.get((name or "").strip().lower(), (name or "").strip())


def _nice(name: str) -> str:
    name = (name or "").strip()
    return name[:1].upper() + name[1:] if name else name


class Genres:
    def __init__(self, cache_file: Path | None = None, session: requests.Session | None = None,
                 gsb_key: str = "", gemini_key: str = ""):
        self.gsb_key = (gsb_key or "").strip()
        self.gemini_key = (gemini_key or "").strip()
        self._gm_lock = threading.Lock()
        self._gm_last, self._gm_off_until = 0.0, 0.0
        self._gm_search, self._gm_model = True, "gemini-flash-latest"
        self._wd_memo: dict[str, dict] = {}
        self._wd_cc: dict[str, str] = {}
        self._wd_mb: dict[str, str] = {}
        self._mb_off_until = 0.0   # back off after a 503 instead of insisting
        self._mb_backoff = 60.0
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
        if url.startswith(DEEZER):
            deezer_rate.wait()
        r = self.http.get(url, params=params or {}, timeout=8)
        if r.status_code == 404:
            return None
        if r.status_code in (429, 503):
            raise RuntimeError(f"busy ({r.status_code})")
        r.raise_for_status()
        body = r.json()
        return deezer_rate.check(body) if url.startswith(DEEZER) else body

    def _mb(self, path: str, params: dict):
        """MusicBrainz: one request at a time, at least 1.1 s apart; after a 503
        it rests 1 min, then 2, 4… up to 30 min."""
        if time.time() < self._mb_off_until:
            raise RuntimeError("musicbrainz resting after 503")
        with self._mb_lock:
            wait = self._mb_last + 1.1 - time.time()
            if wait > 0:
                time.sleep(wait)
            try:
                out = self._get(MB + path, dict(params, fmt="json"))
                self._mb_backoff = 60.0
                return out
            except RuntimeError:
                self._mb_off_until = time.time() + self._mb_backoff
                log.warning("musicbrainz busy (503), resting %d s", self._mb_backoff)
                self._mb_backoff = min(self._mb_backoff * 2, 1800.0)
                raise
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
            from .audio_features import _clean_title, _first_artist, _norm
            art, ttl = _first_artist(artist), _clean_title(title)
            want_a, want_t = _norm(art), _norm(ttl)
            for q in (f'artist:"{art}" track:"{ttl}"', f"{art} {ttl}"):   # strict search misses some artists
                res = self._get(f"{DEEZER}/search", {"q": q, "limit": 8}) or {}
                for d in res.get("data") or []:
                    got_a = _norm((d.get("artist") or {}).get("name", ""))
                    got_t = _norm(_clean_title(d.get("title", "")))
                    if got_a and (want_a in got_a or got_a in want_a) and got_t and (
                            want_t == got_t or want_t in got_t or got_t in want_t):
                        tr = d
                        break
                if tr:
                    break
        alb = ((tr or {}).get("album") or {}).get("id")
        if not alb:
            return ""
        a = self._get(f"{DEEZER}/album/{alb}") or {}
        names = [g.get("name", "") for g in (a.get("genres") or {}).get("data") or []]
        return full_genre(next((n for n in names if n), ""))

    def gsb_genres(self, title: str, artist: str) -> list[tuple[str, int]]:
        """Artist genres from GetSongBPM. They come in alphabetical order
        (country, pop, rock), not by importance, so all weigh the same."""
        if not self.gsb_key or not (title and artist):
            return []
        from .audio_features import _clean_title, _first_artist, _norm
        art, ttl = _first_artist(artist), _clean_title(title)
        res = self._get(GSB_SEARCH, {"api_key": self.gsb_key, "type": "both",
                                     "lookup": f"song:{ttl} artist:{art}", "limit": 5}) or {}
        hits = res.get("search")
        if not isinstance(hits, list):
            res = self._get(GSB_SEARCH, {"api_key": self.gsb_key, "type": "artist", "lookup": art, "limit": 3}) or {}
            hits = [{"artist": a} for a in res.get("search") or []] if isinstance(res.get("search"), list) else []
        want = _norm(art)
        for h in hits:
            a = h.get("artist") or {}
            got = _norm(a.get("name", ""))
            if want and got and (want in got or got in want) and a.get("genres"):
                g = [x for x in a["genres"] if x]
                return [(x, 1) for x in g]
        return []

    @staticmethod
    def _top(genres: list) -> list[str]:
        g = sorted((x for x in genres or [] if x.get("name")), key=lambda x: -int(x.get("count") or 0))
        return [x["name"] for x in g]

    def mb_genres(self, isrc: str, artist: str) -> tuple[list[str], str]:
        """(genres, 'recording'|'artist')"""
        artist_id = None
        if isrc:
            try:
                res = self._mb(f"/isrc/{isrc}", {"inc": "artists genres"}) or {}
            except requests.HTTPError as e:   # an odd ISRC shouldn't hide the artist's genres
                log.info("musicbrainz isrc %s: %s", isrc, e)
                res = {}
            counts: dict[str, int] = {}
            for rec in res.get("recordings") or []:
                for g in rec.get("genres") or []:
                    counts[g["name"]] = counts.get(g["name"], 0) + int(g.get("count") or 1)
                if not artist_id:
                    credit = (rec.get("artist-credit") or [{}])[0]
                    artist_id = (credit.get("artist") or {}).get("id")
            if counts:
                return sorted(counts.items(), key=lambda x: -x[1]), "recording"
        if not artist_id and artist:
            res = self._mb("/artist", {"query": f'artist:"{artist}"', "limit": 1}) or {}
            hit = (res.get("artists") or [None])[0]
            if hit and int(hit.get("score") or 0) >= 90:
                artist_id = hit.get("id")
        if artist_id:
            a = self._mb(f"/artist/{artist_id}", {"inc": "genres"}) or {}
            g = sorted((x for x in a.get("genres") or [] if x.get("name")), key=lambda x: -int(x.get("count") or 0))
            return [(x["name"], int(x.get("count") or 0)) for x in g], "artist"
        return [], ""

    # ------------------------------------------------------ artist family
    @staticmethod
    def _fam_key(artist: str) -> str:
        from .audio_features import _first_artist
        return "fam:" + _first_artist(artist or "").strip().lower()

    @staticmethod
    def _valid(hit) -> bool:
        return bool(hit) and hit.get("v") == 10 and not (not hit.get("fam") and time.time() - hit.get("at", 0) >= MISS_RETRY)

    @staticmethod
    def _rec_key(artist: str, title: str) -> str:
        from .audio_features import _clean_title, _first_artist, _norm
        return "rec:" + _norm(_first_artist(artist or "")) + "|" + _norm(_clean_title(title or ""))

    def _entry(self, artist: str, title: str = "") -> dict | None:
        """The style entry for this artist — for this song, when the song's own
        artist was identified (MusicBrainz recording): two artists with the same
        name (Antonio Romano the thrash guitarist, Antonio Romano the DJ) each get
        their own. None while not known."""
        with self._lock:
            by_name = self._cache.get(self._fam_key(artist))
            rec = self._cache.get(self._rec_key(artist, title)) if title else None
            mb = (rec or {}).get("mb") or ""
            if mb and not (by_name and by_name.get("mb") == mb):
                own = self._cache.get("mb:" + mb)
                return own if self._valid(own) else None      # this song's artist: looked up on its own
        return by_name if self._valid(by_name) else None

    def family_cached(self, artist: str, title: str = "") -> str | None:
        """Family already known for this artist ('' = looked up, unknown); None = not yet."""
        e = self._entry(artist, title)
        return None if e is None else e.get("fam", "")

    def styles_cached(self, artist: str, title: str = "") -> list[str] | None:
        """The artist's styles, most defining first ([] = looked up, unknown); None = not yet."""
        e = self._entry(artist, title)
        return None if e is None else list(e.get("styles") or [])

    def country_cached(self, artist: str, title: str = "") -> str | None:
        """Artist's country as a 2-letter code ('CO', 'PR'…), '' if not known, None if not looked up yet."""
        e = self._entry(artist, title)
        return None if e is None else e.get("cc", "")

    def sources_cached(self, artist: str, title: str = "") -> list[str]:
        e = self._entry(artist, title) or {}
        return list(e.get("src") or [])

    def song_identified(self, artist: str, title: str) -> bool:
        """The song's own artist was found on MusicBrainz (homonyms can't be mixed up)."""
        with self._lock:
            return bool((self._cache.get(self._rec_key(artist, title)) or {}).get("mb"))

    def song_checked(self, artist: str, title: str) -> bool:
        with self._lock:
            return self._rec_key(artist, title) in self._cache

    def song_artist_id(self, artist: str, isrc: str = "", title: str = "") -> str | None:
        """MusicBrainz id of the artist who actually recorded this song (by its ISRC,
        else by title + artist). '' = not found; None = MusicBrainz unavailable (retry later)."""
        from .audio_features import _clean_title, _first_artist, _norm
        key = self._rec_key(artist, title)
        with self._lock:
            if key in self._cache:
                return self._cache[key].get("mb", "")
        name = _first_artist(artist or "").strip()
        want = _norm(name)
        found = ""
        try:
            recs = []
            if isrc:
                recs = (self._mb(f"/isrc/{isrc}", {"inc": "artist-credits"}) or {}).get("recordings") or []
            if not recs and title:
                t = _clean_title(title).replace('"', " ").replace("\\", " ")
                q = name.replace('"', " ").replace("\\", " ")
                recs = [r for r in (self._mb("/recording", {"query": f'recording:"{t}" AND artist:"{q}"', "limit": 5})
                                    or {}).get("recordings") or [] if int(r.get("score") or 0) >= 90]
            for r in recs:
                for c in r.get("artist-credit") or []:
                    a = (c.get("artist") or {}) if isinstance(c, dict) else {}
                    got = _norm(a.get("name", ""))
                    if got and got == want:     # exactly that name ("Xun" is not "Zhou Xun")
                        found = a.get("id", "")
                        break
                if found:
                    break
        except (requests.RequestException, RuntimeError, ValueError) as e:
            log.info("musicbrainz recording %s - %s: %s", name, title, e)
            return None
        with self._lock:
            self._cache[key] = {"mb": found, "at": int(time.time())}
            self._save()
        return found

    def artist_family_by_id(self, mb: str, artist: str, isrc: str = "", title: str = "") -> str:
        """Styles of one exact artist (its MusicBrainz id): Wikidata's entry with that
        id, its own Wikipedia article, its MusicBrainz tags, Gemini (with the song's
        title, which tells homonyms apart) when they disagree or say nothing."""
        key = "mb:" + mb
        with self._lock:
            hit = self._cache.get(key)
        if self._valid(hit):
            return hit.get("fam", "")
        from .audio_features import _first_artist
        name = _first_artist(artist or "").strip()
        votes: dict[str, dict[str, float]] = {}
        cc, failed = "", 0
        try:
            q = ('SELECT ?g ?cc ?es ?en WHERE { ?a wdt:P434 "%s" . OPTIONAL { ?a wdt:P136 ?gen . ?gen rdfs:label ?g . '
                 'FILTER(LANG(?g) = "en") } OPTIONAL { ?a wdt:P495|wdt:P27 ?c . ?c wdt:P297 ?cc } '
                 'OPTIONAL { ?es schema:about ?a ; schema:isPartOf <https://es.wikipedia.org/> } '
                 'OPTIONAL { ?en schema:about ?a ; schema:isPartOf <https://en.wikipedia.org/> } } LIMIT 200') % mb.replace('"', "")
            rows = ((self._get(WD_SPARQL, {"query": q, "format": "json"}) or {}).get("results") or {}).get("bindings") or []
            gs = {r["g"]["value"] for r in rows if r.get("g")}
            ccs = {r["cc"]["value"].upper() for r in rows if r.get("cc")}
            if gs:
                votes["Wikidata"] = ST.from_names([(g, 1) for g in gs])
            if len(ccs) == 1:
                cc = next(iter(ccs))
            for lang in ("es", "en"):
                url = next((r[lang]["value"] for r in rows if r.get(lang)), "")
                if not url:
                    continue
                from urllib.parse import unquote
                title_ = unquote(url.rsplit("/", 1)[-1]).replace("_", " ")
                page = self._get(f"https://{lang}.wikipedia.org/w/api.php",
                                 {"action": "query", "prop": "extracts", "exintro": 1, "explaintext": 1,
                                  "exsentences": 3, "titles": title_, "format": "json"}) or {}
                low = " ".join(p.get("extract", "") for p in ((page.get("query") or {}).get("pages") or {}).values()).lower()
                got = ST.from_text(low)
                if got:
                    votes["Wikipedia"] = got
                    break
        except (requests.RequestException, RuntimeError, ValueError, KeyError) as e:
            failed += 1
            log.info("wikidata by id %s: %s", mb, e)
        try:
            a = self._mb(f"/artist/{mb}", {"inc": "tags+genres"}) or {}
            got = ST.from_names([(t.get("name", ""), int(t.get("count") or 1))
                                 for t in (a.get("tags") or []) + (a.get("genres") or [])])
            if got:
                votes["MusicBrainz"] = got
            cc = cc or _country(a)
        except (requests.RequestException, RuntimeError, ValueError) as e:
            failed += 1
            log.info("musicbrainz artist %s: %s", mb, e)
        known_for(votes, name, sure=False)
        styles, srcs = vote(votes)
        if self.gemini_key and (not styles or _disagree(votes)):
            try:
                g = self._gemini_styles(name, title, cc)
                if g:
                    votes["Gemini"] = g
                    styles, srcs = vote(votes)
            except (requests.RequestException, RuntimeError, ValueError, KeyError) as e:
                log.info("gemini genre for %s: %s", name, e)
        if not styles:
            try:
                d = ST.from_names([(self.deezer_genre(isrc, title, artist) or "", 1)])
                if d:
                    styles, srcs = ST.top(d), ["Deezer"]
            except (requests.RequestException, RuntimeError, ValueError) as e:
                log.info("deezer genre for %s: %s", name, e)
                return ""
        if not styles and failed >= 2:
            return ""
        fam = ST.FAMILY[styles[0]] if styles else ""
        with self._lock:
            self._cache[key] = {"fam": fam, "styles": styles, "cc": cc, "src": srcs, "mb": mb,
                                "at": int(time.time()), "v": 10}
            self._save()
        return fam

    def artist_family(self, artist: str, isrc: str = "", title: str = "", announce: bool = False) -> str:
        """Broad family of an artist, by vote of several sources that say what
        the artist IS (not what one song was filed under): Wikidata's genres,
        the first lines of the artist's Wikipedia article (es, then en),
        MusicBrainz tags, Gemini when the user gave a key and the others
        disagree or say nothing, and last the Deezer genre of this song.
        Cached per artist."""
        known = self.family_cached(artist)
        if known is not None:
            return known
        from .audio_features import _first_artist, _norm
        name = _first_artist(artist or "").strip()
        if not name:
            return ""
        votes: dict[str, dict[str, float]] = {}
        cc, failed, mb_id = "", 0, ""
        for src, fn in (("Wikidata", self._wikidata_genres), ("Wikipedia", self._wikipedia_genres)):
            try:
                got = fn(name, cc)
                if got:
                    votes[src] = got
            except (requests.RequestException, RuntimeError, ValueError, KeyError, AttributeError, TypeError) as e:
                failed += 1
                log.info("%s genres for %s: %s", src, name, e)
        if len(votes) < 2 or _disagree(votes):     # Wikidata and Wikipedia agree: no need to ask more
            try:
                q = name.replace('"', " ").replace("\\", " ")
                res = self._mb("/artist", {"query": f'artist:"{q}"', "limit": 3}) or {}
                want = _norm(name)
                for a in res.get("artists") or []:
                    got = _norm(a.get("name", ""))
                    if int(a.get("score") or 0) < 90 or not got or got != want:   # exact: "Xun" is not "Zhou Xun"
                        continue
                    votes["MusicBrainz"] = ST.from_names([(t.get("name", ""), int(t.get("count") or 1))
                                                          for t in (a.get("tags") or []) + (a.get("genres") or [])])
                    cc = _country(a)
                    mb_id = a.get("id", "")
                    break
            except (requests.RequestException, RuntimeError, ValueError) as e:
                failed += 1
                log.info("musicbrainz artist %s: %s", name, e)
        cc = cc or self._wd_cc.pop(name.lower(), "")
        wd_mb = self._wd_mb.pop(name.lower(), "")
        mb_id = wd_mb or mb_id
        known_for(votes, name)
        styles, srcs = vote(votes)
        if self.gemini_key and (not styles or _disagree(votes)):
            try:                                  # they disagree, or nobody knows: ask Gemini (+ Google)
                g = self._gemini_styles(name, title, cc)
                if g:
                    votes["Gemini"] = g
                    styles, srcs = vote(votes)
            except (requests.RequestException, RuntimeError, ValueError, KeyError) as e:
                log.info("gemini genre for %s: %s", name, e)
        if not styles:
            try:
                d = ST.from_names([(self.deezer_genre(isrc, title, artist) or "", 1)])
                if d:
                    styles, srcs = ST.top(d), ["Deezer"]
            except (requests.RequestException, RuntimeError, ValueError) as e:
                log.info("deezer genre for family failed for %s: %s", name, e)
                return ""   # not cached: try again later
        if not styles and failed >= 2:
            return ""       # the sources were down, not silent: not cached, try again later
        fam = ST.FAMILY[styles[0]] if styles else ""
        with self._lock:
            self._cache[self._fam_key(artist)] = {"fam": fam, "styles": styles, "cc": cc, "src": srcs, "mb": mb_id,
                                                  "at": int(time.time()), "v": 10}
            self._save()
        return fam

    # Wikidata: the artist's own "genre" statements. Only entities that have a
    # genre match, so "masacre" the word never counts; with two bands of the
    # same name, the one from the artist's country wins.
    def prefetch(self, artists: list[str]) -> None:
        """One Wikidata query for many artists at once (the deck's records): their
        genres are then ready, no query per artist."""
        from .audio_features import _first_artist
        names = [n for n in dict.fromkeys(_first_artist(a or "").strip() for a in artists)
                 if n and n.lower() not in self._wd_memo and self.family_cached(n) is None][:40]
        if not names:
            return
        try:
            got = self._wikidata_query(names)
        except (requests.RequestException, RuntimeError, ValueError, KeyError) as e:
            log.info("wikidata prefetch: %s", e)
            return
        for n in names:
            self._wd_memo[n.lower()] = got.get(n.lower(), {})

    def _wikidata_query(self, names: list[str]) -> dict[str, dict]:
        """name (lower case) → {entity: {"g": genres, "cc": countries}}"""
        vals = []
        for n in names:
            lit = n.replace("\\", " ").replace('"', " ")
            vals += [f'"{v}"@{l}' for v in dict.fromkeys([lit, lit.title()]) for l in ("es", "en", "mul")]
        # wdt:P434 (a MusicBrainz artist id): only musicians and bands, never Fellini's
        # film "Satyricon" (Italy) or a novel that happens to share the name
        query = ("SELECT ?l ?a ?g ?cc ?mb WHERE { VALUES ?l { %s } ?a rdfs:label ?l ; wdt:P136 ?gen ; wdt:P434 ?mb . "
                 "?gen rdfs:label ?g . FILTER(LANG(?g) = \"en\") "
                 "OPTIONAL { ?a wdt:P495|wdt:P27 ?c . ?c wdt:P297 ?cc } } LIMIT 2000") % " ".join(vals)
        rows = ((self._get(WD_SPARQL, {"query": query, "format": "json"}) or {}).get("results") or {}).get("bindings") or []
        out: dict[str, dict] = {}
        for row in rows:
            ent = out.setdefault(row["l"]["value"].lower(), {}).setdefault(row["a"]["value"], {"g": set(), "cc": set(), "mb": ""})
            ent["mb"] = ent["mb"] or (row.get("mb") or {}).get("value", "")
            ent["g"].add(row["g"]["value"])
            if row.get("cc"):
                ent["cc"].add(row["cc"]["value"].upper())
        return out

    def _wikidata_genres(self, name: str, cc: str = "") -> dict[str, float]:
        by = self._wd_memo.pop(name.lower(), None)
        if by is None:
            by = self._wikidata_query([name]).get(name.lower(), {})
        if not by:
            return {}
        music = {k: e for k, e in by.items() if ST.from_names([(g, 1) for g in e["g"]])}
        if not music:
            return {}
        pick = next((e for e in music.values() if cc and cc.upper() in e["cc"]), None) \
            or max(music.values(), key=lambda e: len(ST.from_names([(g, 1) for g in e["g"]])))
        if len(pick["cc"]) == 1:
            self._wd_cc[name.lower()] = next(iter(pick["cc"]))
        self._wd_mb[name.lower()] = pick.get("mb", "")
        return ST.from_names([(g, 1) for g in pick["g"]])

    # Wikipedia: the article's first sentences ("Masacre es una banda colombiana
    # de death metal…"), read for style words. The article must be about a
    # musician or a band, and be titled with the artist's name.
    def _wikipedia_genres(self, name: str, cc: str = "") -> dict[str, float]:
        from .audio_features import _norm
        want = _norm(name)
        for lang, hint in (("es", "banda OR cantante OR grupo OR músico OR rapero"),
                           ("en", "band OR singer OR musician OR rapper")):
            api = f"https://{lang}.wikipedia.org/w/api.php"
            res = self._get(api, {"action": "query", "list": "search", "srsearch": f'"{name}" {hint}',
                                  "srlimit": 5, "format": "json"}) or {}
            for hit in (res.get("query") or {}).get("search") or []:
                t = hit.get("title", "")
                if not _norm(t.split(" (")[0]) == want:
                    continue
                page = self._get(api, {"action": "query", "prop": "extracts", "exintro": 1, "explaintext": 1,
                                       "exsentences": 3, "titles": t, "format": "json"}) or {}
                text = " ".join(p.get("extract", "") for p in ((page.get("query") or {}).get("pages") or {}).values())
                low = text.lower()
                if not any(w in low for w in MUSIC_WORDS):
                    continue
                got = ST.from_text(low)
                if got:
                    return got
        return {}

    def _gemini_styles(self, name: str, title: str = "", cc: str = "") -> dict[str, float]:
        """One short question to Gemini, with Google Search when the key allows it
        (the free tier may not), else from what the model knows: the artist's
        styles, most defining first. At most one question every 4 s; after a
        quota error it rests 10 minutes."""
        if time.time() < self._gm_off_until:
            return {}
        ask = (f'List the music genres of the artist "{name}"'
               + (f' (country code {cc})' if cc else "") + (f', who recorded "{title}"' if title else "")
               + ", most defining first, as specific as music critics use (e.g. symphonic deathcore, pop punk, "
                 "salsa romántica, latin pop). At most 3, lower case, separated by commas, nothing else. "
                 "If you don't know the artist, answer: unknown")
        with self._gm_lock:
            wait = self._gm_last + 4 - time.time()
            if wait > 0:
                time.sleep(wait)
            self._gm_last = time.time()
            hdr = {"x-goog-api-key": self.gemini_key, "Content-Type": "application/json"}
            body = {"contents": [{"role": "user", "parts": [{"text": ask}]}],
                    "generationConfig": {"temperature": 0, "maxOutputTokens": 256}}
            url = GEMINI_URL.format(model=self._gm_model)
            r = None
            if self._gm_search:
                r = self.http.post(url, timeout=25, headers=hdr, json=dict(body, tools=[{"google_search": {}}]))
                if r.status_code in (400, 403, 429):   # no search on this key: ask without it from now on
                    self._gm_search = False
                    r = None
            if r is None:
                r = self.http.post(url, timeout=25, headers=hdr, json=body)
            if r.status_code == 429:
                self._gm_off_until = time.time() + 600
                return ""
            r.raise_for_status()
        parts = ((r.json().get("candidates") or [{}])[0].get("content") or {}).get("parts") or []
        said = " ".join(p.get("text", "") for p in parts if not p.get("thought")).strip().strip(".").lower()
        if not said or "unknown" in said:
            return {}
        names = [x.strip() for x in said.split(",") if x.strip()][:3]
        return ST.from_names([(n, 3 - i) for i, n in enumerate(names)])

    def cached(self, isrc: str = "", title: str = "", artist: str = "") -> dict | None:
        """This song's genre if it was already looked up (no network)."""
        k = isrc or f"{(artist or '').lower()}|{(title or '').lower()}"
        with self._lock:
            hit = self._cache.get(k)
        return hit if hit and hit.get("main") else None

    # ------------------------------------------------------------- public
    def get(self, isrc: str = "", title: str = "", artist: str = "") -> dict:
        """{"main": "Rock", "subs": ["Hard rock", "Glam metal"], "from": "recording"|"artist"|""}"""
        if not (isrc or title):
            return {"main": "", "subs": []}
        k = isrc or f"{artist.lower()}|{title.lower()}"
        with self._lock:
            hit = self._cache.get(k)
        if hit and hit.get("from") == "gsb" and not hit.get("v"):
            hit = None   # first GetSongBPM answers weighed alphabetical order: redo
        if hit and (hit.get("main") or hit.get("subs") or time.time() - hit.get("at", 0) < MISS_RETRY):
            return hit
        deezer_failed = False
        try:
            main = self.deezer_genre(isrc, title, artist)
        except (requests.RequestException, RuntimeError, ValueError) as e:
            log.info("deezer genre failed for %s – %s: %s", artist, title, e)
            main, deezer_failed = "", True
        try:
            names, src = self.mb_genres(isrc, artist)
        except (requests.RequestException, RuntimeError, ValueError) as e:
            log.warning("musicbrainz genres failed for %s – %s: %s", artist, title, e)
            names, src = [], ""
            try:
                names = self.gsb_genres(title, artist)
                src = "gsb" if names else ""
            except (requests.RequestException, RuntimeError, ValueError) as e2:
                log.info("getsongbpm genres failed for %s – %s: %s", artist, title, e2)
            if not names:
                return {"main": main, "subs": [], "from": "", "partial": True,
                        "error": str(e)[:200]}   # not cached: retry later
        # Deezer files whole albums under one genre and sometimes misses (a rock
        # band's album as "Pop"). When the song's/artist's genres point to another
        # family, that family wins.
        fam = family_of(names)
        if fam and not fits(main, fam):
            main = fam
        names = [n for n, _ in names]
        low = main.lower()
        skip = {low} | SAME_AS.get(low, set())
        subs = []
        if src == "gsb" and low != "pop":
            skip.add("pop")
        for n in names:
            if n.lower() not in skip and n.lower() not in (s.lower() for s in subs):
                subs.append(_nice(n))
            if len(subs) >= MAX_SUBS:
                break
        out = {"main": main, "subs": subs, "from": src if (subs or src == "gsb") else "", "at": int(time.time()), "v": 2}
        fromx = {"recording": "MusicBrainz (canción)", "artist": "MusicBrainz (artista)", "gsb": "GetSongBPM"}.get(src, "")
        g = " · ".join([main or "?"] + subs)
        say(f"🏷 Género de {artist} – {title}: {g} (Deezer{' + ' + fromx if fromx else ''})",
            f"🏷 Genre of {artist} – {title}: {g} (Deezer{' + ' + fromx.replace('canción', 'song').replace('artista', 'artist') if fromx else ''})")
        if deezer_failed and not main:
            return dict(out, partial=True)     # Deezer busy: show what we have, don't remember it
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
