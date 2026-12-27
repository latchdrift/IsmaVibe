"""The narrator: like a radio DJ, near the end of each song it announces the
next one, in English (default) or Spanish.

    "Coming up, taking it down a notch: Bon Jovi, "These Days", from ’95. Jon Bon
     Jovi on vocals, Tico Torres on drums and Hugh McDonald on bass. Mid-tempo
     nineties rock, about 90 BPM. Enjoy!"

Everything comes from data IsmaVibe already has or looks up once:
  - BPM and genre: the same sources as the deck (Deezer, GetSongBPM, MusicBrainz);
  - the song's year: its first release in MusicBrainz (one lookup per song);
  - who sings and who plays drums and bass: the band's "member of band"
    relationships in MusicBrainz, with their instruments and dates, taken for
    the year of the song (one lookup per artist).
Lookups share the MusicBrainz pacing (one request a second) and are cached in
vibedeck-lineup.json. Nothing here needs an AI or an account: the phrases are
templates, picked so the same song always sounds the same and different songs
don't all start (or end, with a casual "Enjoy!", "Have fun!"…) alike. What isn't known is simply left out.
"""

from __future__ import annotations

import json
import logging
import re
import threading
import time
import zlib
from pathlib import Path

import requests

log = logging.getLogger("vibedeck.narrator")

MISS_RETRY = 7 * 24 * 3600

VOCALS = ("lead vocals", "vocals", "vocal", "lead vocal", "voice", "singer", "rap")
DRUMS = ("drums", "drums (drum set)", "drum set", "drum kit")
BASS = ("bass guitar", "bass", "electric bass guitar", "double bass", "bass synthesizer", "electric bass")

# genre families as the deck names them (Spanish) -> English
FAMILY_EN = {"Electrónica": "electronic", "Música latina": "Latin", "Clásica": "classical",
             "Reggaetón": "reggaeton", "Soul & Funk": "soul and funk", "Hip hop": "hip hop"}

NOISE = re.compile(r"\s*[\(\[][^)\]]*(original mix|remaster|radio edit|album version|explicit|mono|stereo|"
                   r"single version|edit\b|version)[^)\]]*[\)\]]", re.I)
DASH_NOISE = re.compile(r"\s+-\s+(\d{4}\s+)?(remaster(ed)?|radio edit|single version|album version|mono|stereo)"
                        r".*$", re.I)
FEAT = re.compile(r"\s*[\(\[]?\s*(?:feat\.?|ft\.?|featuring)\s+([^)\]]+)[\)\]]?", re.I)


def clean_title(title: str) -> tuple[str, str]:
    """('These Days', '') or ('Promises', 'Nero') for 'Promises (feat. Nero)'.
    Drops (Original Mix), - 2010 Remaster and the like; keeps real remix names."""
    t = title or ""
    feat = ""
    m = FEAT.search(t)
    if m:
        feat = m.group(1).strip()
        t = t[: m.start()] + t[m.end():]
    t = DASH_NOISE.sub("", NOISE.sub("", t)).strip(" -")
    return t or (title or ""), feat


def _people(names: list[str], lang: str) -> str:
    names = [n for n in names if n][:3]
    if not names:
        return ""
    if len(names) == 1:
        return names[0]
    joiner = " y " if lang == "es" else " and "
    return ", ".join(names[:-1]) + joiner + names[-1]


def _pick(options: list[str], seed: str) -> str:
    return options[zlib.crc32(seed.encode("utf-8")) % len(options)]


def _decade(year: int, lang: str) -> str:
    if not year:
        return ""
    d = (year // 10) * 10
    if lang == "es":
        names = {1950: "de los cincuenta", 1960: "de los sesenta", 1970: "de los setenta", 1980: "de los ochenta",
                 1990: "de los noventa", 2000: "de los dos mil"}
        return names.get(d, f"del {year}" if d >= 2010 else "")
    names = {1950: "fifties", 1960: "sixties", 1970: "seventies", 1980: "eighties", 1990: "nineties",
             2000: "2000s", 2010: "2010s", 2020: "2020s"}
    return names.get(d, "")


def _tempo(bpm: float | None, lang: str) -> str:
    if not bpm:
        return ""
    b = float(bpm)
    if lang == "es":
        return ("a fuego lento" if b < 80 else "a medio tiempo" if b < 105 else
                "con buen ritmo" if b < 128 else "a toda máquina")
    return ("slow-burn" if b < 80 else "mid-tempo" if b < 105 else "driving" if b < 128 else "high-energy")


def script(song: dict, facts: dict, lang: str = "es", prev_bpm: float | None = None, upcoming: bool = True) -> str:
    """The words for one song. song: title, artist, bpm, genre, sub (a finer genre).
    facts: year, kind ('group'|'person'), lineup {vocals, drums, bass: [names]}.
    upcoming: announced before it plays ("Coming up…"); prev_bpm is then the
    song playing now. Otherwise it presents the song that just started."""
    lang = "en" if lang == "en" else "es"
    title, feat = clean_title(song.get("title", ""))
    artist = (song.get("artist") or "").split(",")[0].strip()
    seed = f"{artist}|{title}"
    bpm = song.get("bpm")
    year = int(facts.get("year") or 0)
    lines = []

    # 1. the move from the last song
    if prev_bpm and bpm:
        r = float(bpm) / float(prev_bpm)
        r = r * 2 if r < 0.6 else r / 2 if r > 1.7 else r      # half/double time is the same groove
        move = "up" if r > 1.07 else "down" if r < 0.93 else "same"
    else:
        move = "start"
    opener = {
        "es": {"up": ["¡Subimos la energía!", "Le metemos velocidad.", "¡Arriba ese ánimo!"],
               "down": ["Bajamos un cambio…", "Vamos con algo más tranquilo.", "Respiramos un poco…"],
               "same": ["Seguimos en la misma onda.", "Mantenemos el ritmo.", "Sin soltar la vibra."],
               "start": ["Esto es IsmaVibe.", "Aquí vamos.", "Atentos…"]},
        "en": {"up": ["Turning it up!", "Picking up the pace.", "Let's lift it up!"],
               "down": ["Taking it down a notch…", "Easing off a little.", "Let's slow it down…"],
               "same": ["Keeping the groove going.", "Same vibe, next track.", "Holding that rhythm."],
               "start": ["This is IsmaVibe.", "Here we go.", "Listen up…"]},
    }[lang][move]
    # 2. who and what
    who = f"{artist}, «{title}»" if lang == "es" else f"{artist}, \"{title}\""
    if feat:
        who += f" con {feat}" if lang == "es" else f" featuring {feat}"
    if year:
        who += f", del {str(year)[2:] if 1950 <= year < 2000 else year}" if lang == "es" else \
            f", from {('’' + str(year)[2:]) if 1950 <= year < 2000 else year}"
    if upcoming:
        lead = {"es": ["A continuación", "Lo que sigue", "Ya viene", "Después de esta", "Enseguida",
                       "Ahora viene", "Lo próximo"],
                "en": ["Coming up", "Next up", "Up next", "Right after this", "Stay tuned for",
                       "Coming your way", "After this one", "Still to come"]}[lang]
        mood = {"es": {"up": ["subimos la energía", "le metemos velocidad", "arriba ese ánimo"],
                       "down": ["bajamos un cambio", "algo más tranquilo", "respiramos un poco"],
                       "same": ["seguimos en la misma onda", "mantenemos el ritmo", "sin soltar la vibra"]},
                "en": {"up": ["turning it up", "picking up the pace", "lifting the energy"],
                       "down": ["taking it down a notch", "easing off a little", "slowing things down"],
                       "same": ["keeping the groove going", "same vibe", "holding that rhythm"]}}[lang].get(move)
        first = _pick(lead, seed + "|lead")
        if mood:
            first += ", " + _pick(mood, seed + "|mood")
        lines.append(f"{first}: {who}.")
    else:
        lines.append(_pick(opener, seed))
        lines.append(who + ".")

    # 3. the band (only for groups, only what's known)
    lu = facts.get("lineup") or {}
    if facts.get("kind") == "group" and any(lu.get(k) for k in ("vocals", "drums", "bass")):
        parts = []
        v, d, b = _people(lu.get("vocals") or [], lang), _people(lu.get("drums") or [], lang), \
            _people(lu.get("bass") or [], lang)
        if lang == "es":
            if v:
                parts.append(f"{v} a la voz" if len(lu["vocals"]) == 1 else f"las voces de {v}")
            if d:
                parts.append(f"{d} en la batería")
            if b:
                parts.append(f"{b} en el bajo")
            joined = parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " y " + parts[-1]
        else:
            if v:
                parts.append(f"{v} on vocals")
            if d:
                parts.append(f"{d} on drums")
            if b:
                parts.append(f"{b} on bass")
            joined = parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]
        lines.append(joined[0].upper() + joined[1:] + ".")

    # 4. the short review: tempo feel, era, genre, BPM
    genre = (song.get("sub") or "").strip().lower()
    fam = song.get("genre") or ""
    if not genre and fam:
        genre = FAMILY_EN.get(fam, fam).lower() if lang == "en" else fam.lower()
    feel, era = _tempo(bpm, lang), _decade(year, lang)
    review = ""
    if lang == "es":
        if genre:
            review = genre[0].upper() + genre[1:] + (f" {era}" if era else "") + (f", {feel}" if feel else "")
        elif feel:
            review = feel[0].upper() + feel[1:]
        if bpm:
            review += (", unos " if review else "Unos ") + f"{round(float(bpm))} BPM"
    else:
        bits = [x for x in (feel, era, genre) if x]
        review = " ".join(bits)
        review = review[0].upper() + review[1:] if review else ""
        if bpm:
            review += (", about " if review else "About ") + f"{round(float(bpm))} BPM"
    if review:
        lines.append(review + ".")

    # 5. a send-off, like a radio DJ wishing you a good one
    closer = {
        "es": ["¡Disfrútala!", "¡A gozar!", "¡Que la disfrutes!", "Sube el volumen.", "Esta va para ti.",
               "¡Pásala bien!", "¡A darle!", "Dale play a la vida.", "¡Que suene!", "Tú solo disfruta."],
        "en": ["Enjoy!", "Have fun!", "Turn it up!", "This one's for you.", "Sit back and enjoy.",
               "Let's go!", "Crank it up!", "Hope you love it.", "Enjoy the ride.", "Have a good one!",
               "Feel it.", "You're gonna love this one."],
    }[lang]
    if move == "down":      # no "crank it up" right after slowing things down
        closer = [c for c in closer if c not in ("Sube el volumen.", "¡A darle!", "¡Que suene!", "Turn it up!",
                                                  "Let's go!", "Crank it up!")]
    lines.append(_pick(closer, seed + "|bye"))
    return " ".join(lines)


class Facts:
    """Year of the song and the band's lineup at that time, from MusicBrainz."""

    def __init__(self, genres, cache_file: Path | None = None):
        self.genres = genres            # its _mb() keeps MusicBrainz at one request a second
        self.cache_file = Path(cache_file) if cache_file else None
        self._lock = threading.Lock()
        self._cache: dict[str, dict] = {}
        if self.cache_file and self.cache_file.exists():
            try:
                self._cache = json.loads(self.cache_file.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                self._cache = {}

    def _save(self):
        if not self.cache_file:
            return
        try:
            if len(self._cache) > 4000:
                self._cache = dict(sorted(self._cache.items(), key=lambda kv: kv[1].get("at", 0))[-3000:])
            self.cache_file.write_text(json.dumps(self._cache, ensure_ascii=False), encoding="utf-8")
        except OSError as e:
            log.debug("lineup cache not saved: %s", e)

    def _hit(self, key):
        with self._lock:
            h = self._cache.get(key)
        if h and (h.get("ok") or time.time() - h.get("at", 0) < MISS_RETRY):
            return h
        return None

    def _put(self, key, val):
        val["at"] = int(time.time())
        with self._lock:
            self._cache[key] = val
            self._save()
        return val

    def get(self, title: str, artist: str) -> dict:
        """{"year": 1995, "kind": "group", "lineup": {...}} – whatever is known."""
        mb = getattr(self.genres, "_mb", None)
        if not mb or not title or not artist:
            return {}
        name = artist.split(",")[0].strip()
        song = self._song(clean_title(title)[0], name)
        out = {"year": song.get("year") or 0}
        a = self._artist(name, song.get("artist_id", ""))
        out["kind"] = a.get("kind", "")
        out["lineup"] = self.lineup_for(a.get("members") or [], out["year"])
        return out

    # one lookup per song: its first release year, and its artist's id
    def _song(self, title: str, artist: str) -> dict:
        key = f"s|{artist.lower()}|{title.lower()}"
        hit = self._hit(key)
        if hit:
            return hit
        try:
            q = 'recording:"%s" AND artist:"%s"' % (title.replace('"', " "), artist.replace('"', " "))
            res = self.genres._mb("/recording", {"query": q, "limit": 10}) or {}
        except (requests.RequestException, RuntimeError, ValueError) as e:
            log.info("musicbrainz song lookup skipped for %s – %s: %s", artist, title, e)
            return {}
        years, aid = [], ""
        for r in res.get("recordings") or []:
            if int(r.get("score") or 0) < 85:
                continue
            credit = (r.get("artist-credit") or [{}])[0].get("artist") or {}
            if credit.get("name", "").lower() != artist.lower():
                continue
            aid = aid or credit.get("id", "")
            d = (r.get("first-release-date") or "")[:4]
            if d.isdigit():
                years.append(int(d))
        return self._put(key, {"ok": bool(years or aid), "year": min(years) if years else 0, "artist_id": aid})

    # one lookup per artist: person or group, and the members with their instruments
    def _artist(self, name: str, aid: str) -> dict:
        key = f"a|{name.lower()}"
        hit = self._hit(key)
        if hit:
            return hit
        try:
            if not aid:
                res = self.genres._mb("/artist", {"query": 'artist:"%s"' % name.replace('"', " "), "limit": 3}) or {}
                aid = next((a.get("id") for a in res.get("artists") or []
                            if int(a.get("score") or 0) >= 90 and a.get("name", "").lower() == name.lower()), "")
            if not aid:
                return self._put(key, {"ok": False})
            a = self.genres._mb(f"/artist/{aid}", {"inc": "artist-rels"}) or {}
        except (requests.RequestException, RuntimeError, ValueError) as e:
            log.info("musicbrainz lineup skipped for %s: %s", name, e)
            return {}
        members = []
        for r in a.get("relations") or []:
            if r.get("type") != "member of band" or r.get("direction") != "backward":
                continue
            nm = (r.get("artist") or {}).get("name", "")
            if nm:
                members.append({"name": nm, "begin": (r.get("begin") or "")[:4], "end": (r.get("end") or "")[:4],
                                "ended": bool(r.get("ended")),
                                "roles": [x.lower() for x in r.get("attributes") or []]})
        kind = "group" if (a.get("type") or "").lower() in ("group", "orchestra", "choir") or members else "person"
        return self._put(key, {"ok": True, "kind": kind, "members": members})

    @staticmethod
    def lineup_for(members: list[dict], year: int) -> dict:
        """Who sang and played drums and bass in that year (current members if the year is unknown)."""
        def there(m):
            if year:
                b = int(m["begin"]) if m.get("begin", "").isdigit() else 0
                e = int(m["end"]) if m.get("end", "").isdigit() else (9999 if not m.get("ended") else 0)
                return b <= year <= e
            return not m.get("ended")
        out = {"vocals": [], "drums": [], "bass": []}
        for m in members:
            if not there(m):
                continue
            roles = m.get("roles") or []
            for slot, words in (("vocals", VOCALS), ("drums", DRUMS), ("bass", BASS)):
                if any(r in words for r in roles) and m["name"] not in out[slot]:
                    out[slot].append(m["name"])
        out["vocals"] = out["vocals"][:2]          # "lead" first is how MB usually lists them
        out["drums"] = out["drums"][:1]
        out["bass"] = out["bass"][:1]
        return out
