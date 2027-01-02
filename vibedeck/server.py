"""IsmaVibe HTTP server: serves the tablet UI and a small JSON API."""

from __future__ import annotations

import ipaddress
import itertools
import json
import re
import logging
import mimetypes
import os
import queue
import threading
import zlib
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse

import requests

from . import __version__
from .audio_features import AudioFeatures
from .lyrics import DemoLyrics, Lyrics
from .edition import edition, is_play, players
from . import testers
from .genres import DemoGenres, Genres
from .autodj import AutoDJ
from .heartbeat import Heartbeat
from .regions import NAMES as REGION_NAMES, is_region, valid as valid_place, within
from .epic import KEY as EPIC, EpicFinder, song_key
from .explore import CountryExplorer, STYLE_WORDS, job_key
from .favorites import Favorites
from .vibe import TONES, annotate, camelot, tone
from .genres import family_label, genre_fit
from . import styles as ST
from .artist_info import ArtistInfo, DemoArtistInfo
from . import tv_audio
from .narrator import Facts, clean_title, script as narrator_script
from .narrator_ai import DialogAI
from .party import Party, qr_svg

log = logging.getLogger("vibedeck")
from . import console
from .console import say
STATIC = Path(__file__).parent / "static"
CATALOGS = ("tidal", "ytmusic", "lastfm")

# Where the music plays. One app, four situations:
#   sonos    Sonos speakers at home, songs from TIDAL
#   tidal    the TIDAL app on this phone/tablet (Android app only)
#   ytmusic  the YouTube Music app on this phone/tablet (Android app only)
#   pear     Pear Desktop (YouTube Music) on a PC
PLAYERS = ("sonos", "tidal", "ytmusic", "pear")
SESSION_GAP = 3 * 3600     # no deck open this long (or another room): IsmaVibe starts its own Sonos queue
APP_PLAYERS = ("tidal", "ytmusic")          # only inside the Android app


# How loud the narrator is next to the music (Settings → Narrator):
#  clip/plus: the Sonos clip's volume from the music's (vol × clip + plus)
#  duck: how far the music goes down while it talks (Sonos/Pear, when this device speaks)
#  gain: the voice's own volume where the device plays it (phone, browser)
NARR_LEVELS = {
    "same":    {"clip": 1.0,  "plus": 0,  "duck": 0.7,  "gain": 0.6},
    "louder":  {"clip": 1.25, "plus": 4,  "duck": 0.45, "gain": 0.85},
    "loudest": {"clip": 1.5,  "plus": 10, "duck": 0.3,  "gain": 1.0},
}


def narr_level(cfg: dict) -> str:
    v = cfg.get("narrator_level")
    return v if v in NARR_LEVELS else "loudest"      # default: well above the music


def player_mode(cfg: dict) -> str:
    """The mode this config asks for, made possible on this device."""
    p = str(cfg.get("player") or "")
    if p == "android":                   # IsmaVibe for Sonos 0.11/0.12 wrote this for TIDAL on the device
        p = "tidal"
    if p in APP_PLAYERS and not on_android():
        p = "sonos" if p == "tidal" else "pear"
    if is_play():                        # the Google Play edition: Sonos + TIDAL only
        return "sonos"
    return p if p in PLAYERS else "sonos"


def mode_chosen(cfg: dict) -> bool:
    """False on a fresh install: the deck asks "where does the music play?" first.
    Older Sonos installs (TIDAL keys, no player) count as Sonos.
    The Play edition has one mode, so there is nothing to ask."""
    if is_play():
        return True
    return str(cfg.get("player") or "") in PLAYERS + ("android",) or bool(
        cfg.get("tidal_client_id") and cfg.get("tidal_client_secret"))


class LastFm:
    URL = "https://ws.audioscrobbler.com/2.0/"

    def __init__(self, api_key: str):
        self.api_key = api_key or ""

    @property
    def enabled(self):
        return bool(self.api_key)

    def similar(self, artist: str, title: str, limit: int = 20) -> list[dict]:
        r = requests.get(self.URL, params={
            "method": "track.getsimilar", "artist": artist, "track": title,
            "autocorrect": 1, "limit": limit, "api_key": self.api_key,
            "format": "json"}, timeout=8)
        r.raise_for_status()
        out = []
        for t in ((r.json().get("similartracks") or {}).get("track") or []):
            imgs = [i.get("#text") for i in t.get("image", []) if i.get("#text")]
            out.append({"title": t.get("name", ""),
                        "artist": (t.get("artist") or {}).get("name", ""),
                        "cover": imgs[-1] if imgs else None,
                        "match_lfm": float(t.get("match") or 0)})
        return out


GENRE_TIER = {1.0: 0, 0.7: 1, None: 2, 0.0: 3}


def _first(artist) -> str:
    return (str(artist or "").split(",")[0].split("&")[0].split(" feat")[0]).strip().lower()


def style_only(items: list, cur: dict) -> list:
    """With the playing song's style known: only the same style or a neighbour."""
    if not (cur or {}).get("family"):
        return list(items)
    return [i for i in items if (i.get("gfit") or 0) >= 0.7]


def radio_pending(items: list) -> list:
    """The song's own radio songs whose style isn't known yet (never a country's explored list)."""
    return [i for i in items if i.get("gfit") is None and not i.get("explored")]


def style_fit(cur: dict, it: dict) -> float | None:
    """How well a pick follows the playing song: by fine styles (deathcore →
    metalcore yes, heavy metal ballad no) when both are known, else by family."""
    f = ST.profile_fit((cur or {}).get("styles"), it.get("styles"))
    if f is not None:
        k = (cur or {}).get("picked_style")
        if k and not ST.BY_KEY[k][2] and any(ST.FAMILY.get(x) == ST.FAMILY[k] for x in (it.get("styles") or [])[:2]):
            return 1.0         # a radio of all "metal" (or rock, pop…): every kind of it belongs
        return f
    g = genre_fit((cur or {}).get("family"), it.get("family"))
    if g and (cur or {}).get("styles") and not it.get("styles"):
        return min(g, 0.6)     # only the family is known ("metal"): not enough for a deathcore listener yet
    return g


def _cached(g, name: str, artist: str, title: str = ""):
    fn = getattr(g, name, None) if g else None
    if fn is None:
        return None
    try:
        return fn(artist, title)
    except TypeError:            # sources that only know artists (demo, tests)
        return fn(artist)


def artist_style(g, artist: str, title: str = "") -> tuple[str | None, list | None]:
    """(family, styles) of an artist from what's known: None while not looked up.
    With the song's title, the artist who really recorded it (homonyms apart)."""
    f = _cached(g, "family_cached", artist, title)
    st = _cached(g, "styles_cached", artist, title) if f is not None else None
    return f, st


def song_style(g, cur: dict) -> tuple[str | None, list | None]:
    """The playing song's style: the artist's (what the artist IS) first; the
    song's own genre tag only when the artist's style can't be found, or
    without artist lookups (demo)."""
    f, st = artist_style(g, cur.get("artist", ""), cur.get("title", ""))
    if f and st and hasattr(g, "song_identified") and hasattr(g, "cached"):
        # a name shared by two artists and the song not identified: if the song's own tag
        # says a wholly different kind of music (electronic vs thrash), the song wins
        weak = hasattr(g, "sources_cached") and len(g.sources_cached(cur.get("artist", ""), cur.get("title", ""))) <= 1
        if weak or not g.song_identified(cur.get("artist", ""), cur.get("title", "")):
            # a namesake, or the artist's style rests on one source only: the song's own tag can overrule it
            hit = g.cached(cur.get("isrc") or "", cur.get("title", ""), cur.get("artist", "")) \
                or g.cached("", cur.get("title", ""), cur.get("artist", ""))
            k = ST.key_of((hit or {}).get("main") or "")
            # (Deezer files Latin rock under "Latin music", so that one tag can't overrule)
            if k and ST.FAMILY.get(k) != "Música latina" and ST.profile_fit(st, [k]) == 0:
                return ST.FAMILY[k], [k]
    if f:
        return f, st
    if f is None and g and hasattr(g, "family_cached"):
        return None, None                        # being looked up: don't guess from one tag
    hit = (g.cached(cur.get("isrc") or "", cur.get("title", ""), cur.get("artist", ""))
           or g.cached("", cur.get("title", ""), cur.get("artist", ""))) if g and hasattr(g, "cached") else None
    main = (hit or {}).get("main") or ""
    k = ST.key_of(main)
    return (family_label(main) or None), ([k] if k else None)


def style_honest(t: dict) -> None:
    """The vibe score also counts the style: a song of another style (Marilyn Manson →
    a bachata) can't show 88 just because BPM and key fit. Applied once per song."""
    g = t.get("gfit")
    if g is not None and g < 0.7 and t.get("match") is not None and not t.get("_styled"):
        t.setdefault("_match0", t["match"])
        t["match"] = int(round(t["match"] * 0.55))
        t["_styled"] = True


def genre_first(items: list, cur: dict) -> list:
    """Same style as the playing song first, then neighbours, then unknown; another
    style last. Order inside each group is kept. Nothing changes if the playing
    song's style isn't known."""
    if not (cur or {}).get("family"):
        return list(items)
    def tier(i):
        g = i.get("gfit")
        return 2 if g is None else 0 if g >= 0.85 else 1 if g >= 0.7 else 3
    return sorted(items, key=tier)


def _sig(title: str, artist: str) -> tuple[str, str]:
    """Same song even across releases and artist spellings:
    'Bebete Vãobora (Remastered)' / 'Jorge Ben Jor' == 'Bebete Vãobora' / 'Jorge Ben'."""
    import unicodedata
    def norm(s):
        s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
        return re.sub(r"[^a-z0-9]", "", s)
    t = re.split(r"\s+-\s+", re.sub(r"\s*[\(\[].*?[\)\]]", "", title or ""))[0]
    a = re.split(r",|&| feat\.? | ft\.? ", artist or "", maxsplit=1)[0].split()
    return norm(t), norm(" ".join(a[:2]))


class Engine:
    """Glue between the player (Sonos, Pear or an app on this phone), the
    catalog (TIDAL or YouTube Music) and the vibe scoring. The catalog is
    called self.tidal for history: it can be YouTube Music too."""

    def __init__(self, bridge, tidal, lastfm, n_suggestions=8):
        self.bridge = bridge
        self.tidal = tidal
        self.lastfm = lastfm
        self.n = n_suggestions
        self._cache: dict[str, dict] = {}
        self._lock = threading.Lock()
        self.history: list[str] = []  # TIDAL ids played this session
        self._pool = ThreadPoolExecutor(max_workers=6)
        self.autodj = None
        # manual matching: listen to previews when the databases have no BPM/key
        self.match_on = False
        self.auto_match = False     # apply_config turns it on: estimate unmatched songs without a tap
        self.match_rev = 0          # bumps when new estimates are ready
        self._fam_tried: dict = {}    # songs whose families were looked up → when (retried if some stay unknown)
        self._fam_busy = False
        self.filter = "all"         # Todo / Mantener / Subir / Bajar, shared by every deck
        self.country_filter = ""    # "" = every country; "CO", "PR"… = only artists from there
        self._fam_explored = set()  # explored artists whose family was already looked up
        self.tone_filter = ""       # "" = any key; "light" = only major keys, "dark" = only minor
        self.style_filter = ""      # "" = the playing song's style; "folk metal"… = that style instead
        self.asked: deque = deque(maxlen=200)     # songs people picked here (to tell who chose the one playing)
        self.fresh, self._fresh_at = False, 0.0   # after "From zero": nothing playing until a song is chosen
        self.epic_on = False        # only anthems (see epic.py)
        self._tone_more: dict[str, list] = {}   # second-hop songs found for a song, when its radio had too few
        self._tone_tried: set = set()
        self._tone_busy = 0
        self._mood_gen = 0          # each change of a strict filter cancels the one before
        self.mood: dict = {}        # what the last change did, for the deck ("next: …  ▶ now")
        self._seen: dict[str, dict] = {}        # songs with a known key from this session: Auto-DJ's reserve
        self._match_busy = 0
        self._match_pool = ThreadPoolExecutor(max_workers=2)
        self._last_built = {}
        self._sess: dict = {}       # vibedeck-queue.json: when a deck was last open, the TIDAL format, the party code
        self._sess_path = None
        self._sess_saved = 0.0
        self.party = None

    def _best_pick(self, st: dict):
        """What the Auto-DJ would choose now (⏭ on the phone with an empty queue)."""
        if self.autodj:
            return self.autodj._pick(st)
        items = (self.suggestions(st) or {}).get("items") or []
        return items[0] if items else None

    def apply_config(self, cfg: dict, force_demo: bool = False):
        """(Re)build the player and the catalog from a config dict.
        Used at start-up and whenever the setup page saves new values."""
        self.cfg = cfg
        self.filter = cfg.get("filter") if cfg.get("filter") in FILTERS else "all"
        cc = str(cfg.get("country_filter") or "").upper()   # not "country": that one is TIDAL's market
        self.country_filter = cc if valid_place(cc) else ""
        self.tone_filter = cfg.get("tone_filter") if cfg.get("tone_filter") in TONES else ""
        self.style_filter = cfg.get("style_filter") if cfg.get("style_filter") in ST.BY_KEY else ""
        self.epic_on = cfg.get("epic") is True
        self._seen, self._tone_more, self._tone_tried = {}, {}, set()
        base = Path(self.cfg_path).parent if getattr(self, "cfg_path", None) else Path.home()
        self.mode = player_mode(cfg)
        old = self.bridge
        if old is not None and hasattr(old, "close"):
            old.close()
        old_tv = getattr(self, "tv_audio", None)
        self.tv_audio = None
        if force_demo or str(cfg.get("demo", "")).lower() in ("1", "true", "yes"):
            from .demo import DemoBridge, DemoTidal
            self.bridge, self.tidal = DemoBridge(), DemoTidal()
            self.demo = True
        else:
            if self.mode in ("sonos", "tidal"):
                from .tidal_client import TidalClient
                self.tidal = TidalClient(cfg.get("tidal_client_id", ""),
                                         cfg.get("tidal_client_secret", ""), cfg.get("country", "CO"))
            else:
                from .ytmusic_client import YTMusicClient
                self.tidal = YTMusicClient(cfg.get("language", "es"))
            if self.mode in APP_PLAYERS:
                # an app on this same phone/tablet, controlled like a remote
                from .android_bridge import APPS, AndroidBridge
                cat = self.tidal
                if self.mode == "tidal":
                    resolver = lambda artist, title: cat.search_track(artist, title) if cat.enabled else None  # noqa: E731
                else:
                    resolver = lambda artist, title: cat.search_tracks(f"{artist} {title}".strip(), 5)  # noqa: E731
                key = "android_method" if self.mode == "tidal" else "android_method_ytmusic"
                self.bridge = AndroidBridge(
                    resolver=resolver, method=cfg.get(key, ""),
                    on_method=lambda m: remember(self, key, m),
                    picker=self._best_pick, app=APPS[self.mode])
            elif self.mode == "pear":
                from .pear_bridge import PearBridge
                self.bridge = PearBridge(cfg.get("pear_host", "127.0.0.1"), int(cfg.get("pear_port", 26538) or 26538),
                                         token_file=base / "vibedeck-pear.json")
                # Pear's sound for the TV: only where IsmaVibe runs next to Pear on Windows
                local = str(cfg.get("pear_host", "127.0.0.1")) in ("127.0.0.1", "localhost", "::1")
                if local and tv_audio.available():
                    self.tv_audio = old_tv or tv_audio.AudioHub()
            else:
                from .sonos_bridge import SonosBridge
                self._load_sess(base)
                self.bridge = SonosBridge(cfg.get("room", ""), cfg.get("speaker_ip", ""),
                                          tpl=self._sess.get("tpl"), on_tpl=self._keep_tpl)
            self.demo = False
        if old_tv is not None and self.tv_audio is not old_tv and hasattr(old_tv, "close"):
            try:
                old_tv.close()
            except Exception:  # noqa: BLE001
                pass
        self.lastfm = LastFm(cfg.get("lastfm_api_key", ""))
        self.features = None if self.demo else AudioFeatures(
            cfg.get("getsongbpm_api_key", ""), base / "vibedeck-features.json")
        self.lyrics = DemoLyrics() if self.demo else Lyrics(base / "vibedeck-lyrics.json")
        if self.demo:
            from .demo import TRACKS
            self.genres = DemoGenres(lambda title: next((t.get("tags") for t in TRACKS.values()
                                                         if t["title"] == title), []))
        else:
            self.genres = Genres(base / "vibedeck-genres.json", gsb_key=cfg.get("getsongbpm_api_key", ""),
                                 gemini_key=cfg.get("gemini_api_key", ""))
        # the ⓘ card: members (MusicBrainz) and a short review (Wikipedia)
        self.artists = DemoArtistInfo() if self.demo else ArtistInfo(self.genres, base / "vibedeck-artists.json")
        # the narrator: year and band lineup (MusicBrainz), and on a PC the Kokoro voice
        self.facts = Facts(self.genres, None if self.demo else base / "vibedeck-lineup.json")
        if not on_android() and getattr(self, "kokoro", None) is None:
            from .voice import Kokoro
            self.kokoro = Kokoro(base / "kokoro")
        if (not on_android() and not self.demo and (cfg.get("narrator_voice") or "kokoro") == "kokoro"
                and getattr(self, "kokoro", None) is not None and self.kokoro.state not in ("ready", "error")):
            try:
                self.kokoro.prepare()          # once, in the background: install + ~120 MB
            except Exception as e:  # noqa: BLE001
                log.info("Kokoro not prepared: %s", e)
        self.port = int(cfg.get("port") or 5000)
        # default: Michael (Kokoro), on this PC or made on the phone; until it's ready the device's voice speaks
        self.narr_cfg = {"voice": cfg.get("narrator_voice") or "kokoro",
                         "level": narr_level(cfg),
                         "lang": "es" if cfg.get("narrator_lang") == "es" else "en",   # English by default
                         "es": cfg.get("narrator_voice_es") or "", "en": cfg.get("narrator_voice_en") or ""}
        self._narr = {}
        # the narrator's lines by an AI (Ollama on this PC, or Gemini with the user's key)
        if getattr(self, "dialog", None) is None:
            self.dialog = DialogAI(None if self.demo else base / "vibedeck-dialog.json")
            threading.Thread(target=self._ahead_loop, name="vibedeck-narrator-ahead", daemon=True).start()
        self.dialog_cfg = {k: cfg.get(k) or "" for k in ("narrator_dialog", "ollama_model", "ollama_url",
                                                          "gemini_api_key", "gemini_model")}
        if on_android() and self.dialog_cfg["narrator_dialog"] == "ollama":
            self.dialog_cfg["narrator_dialog"] = "templates"      # Ollama runs on a PC
        self.heartbeat = None if self.demo else Heartbeat(base / "vibedeck-id.json",
                                                             ("play-" if is_play() else "") + self.mode, __version__)
        # favorite songs, kept on the PC and shared by every screen
        self.favorites = Favorites(None if self.demo else base / "vibedeck-favorites.json")
        # "explore a country": its music, ranked against what's playing (see explore.py)
        if self.demo:
            from .demo import demo_artists
        self.explorer = CountryExplorer(self.tidal, self._enrich,
                                        None if self.demo else base / "vibedeck-explore.json",
                                        on_progress=self._explored,
                                        artist_source=demo_artists if self.demo else None,
                                        mb=None if self.demo else (lambda path, params: self.genres._mb(path, params)))
        if self.country_filter:
            self.explorer.start(self.country_filter)
        if self.demo:
            from .demo import demo_epic
        self.epic = EpicFinder(self.tidal, self._enrich, None if self.demo else base / "vibedeck-epic.json",
                               on_progress=self._explored, song_source=demo_epic if self.demo else None)
        if self.epic_on:
            self.epic.start()
        self.n = int(cfg.get("suggestions", 8))
        self.auto_match = bool(cfg.get("auto_match", True))
        with self._lock:
            self._cache.clear()
        if self.party is None:      # party mode: guests ask for songs with a QR code
            if not self.demo:
                self._load_sess(base)
            key = self._sess.get("party") or ""
            self.party = Party(key, on=bool(key), on_change=self._keep_party)

    # ---- the session file: IsmaVibe starts its own queue (Sonos), remembers the party code
    def _load_sess(self, base: Path):
        if self._sess_path:
            return
        self._sess_path = base / "vibedeck-queue.json"
        try:
            self._sess = json.loads(self._sess_path.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            self._sess = {}
        self.asked.extend(str(i) for i in self._sess.get("asked") or [])

    def _save_sess(self):
        if not self._sess_path:
            return
        try:
            self._sess_path.write_text(json.dumps(self._sess), encoding="utf-8")
            self._sess_saved = time.time()
        except OSError as e:
            log.debug("session file not saved: %s", e)

    def _keep_tpl(self, tpl):
        self._sess["tpl"] = list(tpl)
        self._save_sess()

    def _ask(self, tid: str):
        """A person picked this song here: it's never taken out of the queue (also after a restart)."""
        self.asked.append(str(tid))
        self._sess["asked"] = list(self.asked)[-60:]
        self._save_sess()

    def _keep_party(self, key: str):
        self._sess["party"] = key
        self._save_sess()

    def deck_seen(self, now: float | None = None) -> bool:
        """A deck asked for the state. In Sonos mode, the first time after a
        while (or in another room) IsmaVibe starts its own queue: the song on
        now stays, the old queue goes, and the Auto-DJ plus what people pick
        fill it. Returns True when a new queue was started."""
        if self.mode != "sonos" or self.demo or not hasattr(self.bridge, "fresh_queue"):
            return False
        now = now or time.time()
        room = getattr(self.bridge, "room", "") or ""
        seen, was = float(self._sess.get("seen") or 0), self._sess.get("room")
        new = now - seen > SESSION_GAP or (was is not None and was != room)
        if new or now - self._sess_saved > 60:
            self._sess["seen"], self._sess["room"] = now, room
            self._save_sess()
        if new:
            self._pool.submit(self.fresh_queue)
        return new

    # ---- party mode: what the guests' page sees and asks for
    @staticmethod
    def _guest_track(t: dict) -> dict:
        return {"id": str(t.get("id", "")), "title": t.get("title", ""), "artist": t.get("artist", ""),
                "album": t.get("album", ""), "cover": proxy_art(t.get("cover") or t.get("art") or "")}

    def party_state(self) -> dict:
        st = self.bridge.state()
        try:
            res = self.view(self.suggestions(st))
            picks = [self._guest_track(i) for i in (res.get("items") or [])[:6] if i.get("id")]
        except Exception as e:  # noqa: BLE001
            log.debug("party picks failed: %s", e)
            picks = []
        return {"on": True, "playing": st.get("state") == "PLAYING",
                "now": {"title": st.get("title", ""), "artist": st.get("artist", ""),
                        "art": proxy_art(st.get("art", ""))},
                "next": [{"title": n.get("title", ""), "artist": n.get("artist", "")}
                         for n in (st.get("next") or [])[:5]],
                "picks": picks}

    def party_search(self, text: str) -> list[dict]:
        text = " ".join(str(text or "").split())[:60]
        if len(text) < 2 or not getattr(self.tidal, "enabled", False):
            return []
        try:
            queued = set(self.bridge.queue_ids())
        except Exception:  # noqa: BLE001
            queued = set()
        out = []
        for t in self.tidal.search_tracks(text, 12) or []:
            if t and t.get("id"):
                g = self._guest_track(t)
                g["queued"] = g["id"] in queued
                out.append(g)
        return out

    def party_request(self, guest: str, b: dict) -> dict:
        tid = str((b.get("track") or {}).get("id") or b.get("id") or "")
        if not tid or len(tid) > 40:
            raise ValueError("no song")
        t = None
        try:   # the song's own name from the catalog, not what the page sent
            t = self.tidal.get_track(tid)
        except Exception as e:  # noqa: BLE001
            log.debug("party track lookup failed: %s", e)
        if not t:
            return {"ok": False, "error": "unknown"}
        try:
            queued = set(self.bridge.queue_ids())
        except Exception:  # noqa: BLE001
            queued = set()
        why = self.party.check(guest, tid, queued)
        if why:
            return {"ok": False, "error": why}
        res = self.bridge.enqueue_tidal(tid, "end", title=t.get("title", ""), artist=t.get("artist", ""),
                                        album=t.get("album", ""), art=t.get("cover") or "")
        self._ask(tid)
        self.autodj.mine.pop(tid, None) if self.autodj else None    # a person wants it: it's theirs now
        self.forget(tid)
        self.party.requested(guest, str(b.get("name") or ""), dict(t, id=tid))
        return {"ok": True, "title": t.get("title", ""), "artist": t.get("artist", ""),
                "ahead": res.get("ahead"), "eta": res.get("eta")}

    def fresh_queue(self, keep_if_playing: int = 3) -> dict:
        if not hasattr(self.bridge, "fresh_queue"):
            raise ValueError("only with Sonos")
        try:
            res = self.bridge.fresh_queue(keep_if_playing)
        except Exception as e:  # noqa: BLE001
            log.warning("could not start a new queue: %s", e)
            raise
        with self._lock:
            self._cache.clear()
        return res

    def note_played(self, tidal_id, st=None):
        if tidal_id and (not self.history or self.history[-1] != tidal_id):
            if st and st.get("title"):
                say(f"▶ Sonando: {st.get('artist')} – {st.get('title')}", f"▶ Now playing: {st.get('artist')} – {st.get('title')}")
                radio = self.style_filter or self.country_filter
                if radio and self.mode == "sonos" and not getattr(self, "fresh", False) and self.autodj \
                        and str(tidal_id) not in self.autodj.mine and str(tidal_id) not in self.asked:
                    say("👀 Esta no la eligió IsmaVibe ahora: ya estaba en la cola de Sonos o llegó desde otra app",
                        "👀 IsmaVibe didn't pick this one now: it was already in the Sonos queue or came from another app", "warn")
            self.history.append(tidal_id)
            self.history = self.history[-200:]

    def forget(self, track_id):
        """Drop a queued track from every cached suggestion list."""
        with self._lock:
            for res in self._cache.values():
                res["items"] = [i for i in res.get("items", []) if i.get("id") != track_id]
                if res.get("_pool"):
                    res["_pool"] = [i for i in res["_pool"] if i.get("id") != track_id]

    def _enrich(self, tracks):
        """Add BPM / key from Deezer + GetSongBPM (never fails the request)."""
        if not getattr(self, "features", None):
            return
        try:
            self.features.enrich(tracks)
        except Exception as e:  # noqa: BLE001
            log.warning("BPM/key lookup failed: %s", e)

    # ---------------------------------------------------- manual matching
    def match_status(self) -> dict:
        f = getattr(self, "features", None)
        avail = bool(f and f.can_estimate)
        return {"on": self.match_on or (self.auto_match and avail), "auto": self.auto_match,
                "busy": self._match_busy > 0, "rev": self.match_rev, "available": avail}

    def set_match(self, on: bool) -> dict:
        f = getattr(self, "features", None)
        self.match_on = bool(on) and bool(f and f.can_estimate)
        if self.match_on and self._last_built:
            self._schedule_estimates(dict(self._last_built))
        return self.match_status()

    @staticmethod
    def _unmatched(t: dict) -> bool:
        return not t.get("bpm") and not t.get("camelot")

    def _schedule_estimates(self, built: dict):
        """Listen to previews of the current song first, then unmatched picks."""
        f = getattr(self, "features", None)
        if not f or not getattr(f, "can_estimate", True):
            return          # nothing here can listen to previews (e.g. the phone app without an analyzer)
        now = time.time()
        tried = self.__dict__.setdefault("_est_tried", {})

        def fresh(t):
            # each song is listened to at most once every 10 minutes, even when it
            # gives nothing (no preview, a network hiccup): otherwise the rebuild that
            # follows would schedule it again and the suggestions would refresh forever
            k = f"{t.get('artist', '')}|{t.get('title', '')}".lower()
            if now - tried.get(k, 0) < 600:
                return False
            tried[k] = now
            return True
        cur = built.get("current") or {}
        todo = [cur] if (self._unmatched(cur) and not f.has_estimate(cur) and fresh(cur)) else []
        todo += [i for i in built.get("items") or [] if self._unmatched(i) and not f.has_estimate(i) and fresh(i)]
        if self.tone_filter and not self.epic_on and not self.country_filter:
            # strict tone: a song without a key can't get in, so listen to a few of them,
            # only while the screen isn't full (each rebuild comes back here for more)
            pool = built.get("_pool") or []
            if sum(tone(i.get("camelot")) == self.tone_filter for i in pool) < self.n:
                have = {id(i) for i in todo}
                more = (i for i in pool if not i.get("camelot") and id(i) not in have
                        and not f.has_estimate(i) and fresh(i))
                todo += list(itertools.islice(more, 4))
        if len(tried) > 2000:
            for k in sorted(tried, key=tried.get)[:1000]:
                tried.pop(k, None)
        if not todo:
            return
        key = built.get("_key")

        def run(tracks):
            got = False
            try:
                for t in tracks:
                    f.estimate(t)
                    got = got or f.has_estimate(t)   # stored (even "nothing found"): worth one rebuild
            finally:
                with self._lock:
                    self._match_busy -= 1
                    if got:
                        self._cache.pop(key, None)   # rebuild with the estimates
                if got:
                    self.match_rev += 1               # only redraw when something new was learned

        with self._lock:
            self._match_busy += 1
        self._match_pool.submit(run, todo)

    def _after_build(self, key, res):
        """Automatic: every unmatched song gets estimated. Manual (auto_match
        off): turns itself off when the databases know the new song, and keeps
        listening when they don't."""
        cur = res.get("current") or {}
        res["_key"] = key
        if self.auto_match and res.get("source") in CATALOGS:
            self._last_built = res
            self._schedule_estimates(res)
            return
        if not self.match_on or res.get("source") not in CATALOGS:
            self._last_built = res
            return
        new_track = self._last_built.get("_key") != key
        self._last_built = res
        if new_track and not self._unmatched(cur) and not cur.get("est"):
            self.match_on = False
            self.match_rev += 1
            return
        self._schedule_estimates(res)

    def _key(self, st):
        return st.get("tidal_id") or f"{st.get('artist','')}|{st.get('title','')}"

    def suggestions(self, st: dict, refresh=False) -> dict:
        """The suggestions for this song; with a style picked in the style menu, scored
        for that style instead of the playing song's (country and Auto-DJ follow it).
        After "From zero", until a song plays: only the style and country picked."""
        if getattr(self, "fresh", False):
            if st.get("state") in ("PLAYING", "TRANSITIONING") and time.time() - self._fresh_at > 4:
                self.fresh = False                       # a song was chosen: a new round starts
            else:
                return self._fresh_res()
        res = self._with_world(self._suggestions(st, refresh))
        k = getattr(self, "style_filter", "")
        if not k or k not in ST.BY_KEY or res.get("source") in ("none", "error"):
            return res
        cur = res.get("current") or {}
        target = dict(cur, family=ST.FAMILY[k], styles=[k], picked_style=k)

        def again(i):
            c = dict(i)
            c.pop("_styled", None)
            if c.get("_match0") is not None:
                c["match"] = c["_match0"]
            c["gfit"] = style_fit(target, c)
            style_honest(c)
            return c
        out = dict(res, current=target)
        res = self._with_world(res, target)
        pool = res.get("_pool")
        if pool is not None:
            by_id = {id(i): again(i) for i in pool}
            out["_pool"] = list(by_id.values())
            out["items"] = [by_id.get(id(i)) or again(i) for i in res.get("items") or []]
        else:
            out["items"] = [again(i) for i in res.get("items") or []]
        return out

    def _fresh_res(self) -> dict:
        """The deck after "From zero": no playing song, only the style and country picked.
        A country: its artists (in that style's family); only a style: the world's best known."""
        k, cc = getattr(self, "style_filter", ""), self.country_filter
        target = {"title": "", "artist": "", "family": ST.FAMILY[k] if k else None, "styles": [k] if k else None}
        res = {"source": "fresh", "fresh": True, "current": target, "items": [], "_pool": []}
        ex = getattr(self, "explorer", None)
        if not (k or cc):
            res["message"] = "De cero: elige un estilo (🎸) y/o un país (🌎). Después toca una canción para empezar."
            return res
        if ex is None:
            return res
        if k:
            key = f"{cc or 'WW'}:{k}"
            ex.start_style(cc or "WW", k)
        else:
            key = cc
            ex.start(cc)
        phase = ex.status(key).get("phase")
        busy = phase not in ("done", "empty", "error")
        g = getattr(self, "genres", None)
        pick = {"family": ST.FAMILY[k], "styles": [k], "picked_style": k} if k else None
        by_artist: dict[str, list] = {}
        for t in self._unplayed(ex.tracks(key), {}):
            f, sts = artist_style(g, t.get("artist", ""), t.get("title", ""))
            ws = t.get("world_style")
            if ws and (not sts or t.get("seed")):        # known for it, or filed under it
                f, sts = ST.FAMILY[ws], [ws] + [x for x in sts or [] if x != ws]
            t["family"], t["styles"] = f, sts
            t["country"] = t.get("country") or _cached(g, "country_cached", t.get("artist", ""), t.get("title", ""))
            if cc and t.get("country") and not within(t["country"], cc):
                continue
            fit = style_fit(pick, t) if k else 1.0
            if fit is None or fit < 0.7:
                continue
            t["gfit"], t["match"] = fit, int(round(100 * fit))
            by_artist.setdefault((t.get("artist") or "").lower(), []).append(t)
        # one song of each artist, then the second ones: eight records, eight artists
        rows = list(by_artist.values())
        items = [r[n] for n in range(max(map(len, rows), default=0)) for r in rows if n < len(r)]
        res["items"] = res["_pool"] = items
        if not items:
            if busy:
                res["message"] = "Buscando canciones para esta radio…"
            elif phase == "error":
                res["message"] = "Las bases de datos de música no responden ahora. Lo intento otra vez en unos segundos…"
            elif cc:
                res["message"] = ("Ya busqué: nada de ese estilo en esa región. Prueba otra o todo el mundo." if is_region(cc)
                                  else "Ya busqué: nada de ese estilo en ese país. Prueba otro país o todo el mundo.")
            else:
                res["message"] = "Ya busqué en todo el mundo y no encontré canciones de ese estilo en este servicio."
        return res

    def _with_world(self, res: dict, target: dict | None = None) -> dict:
        """When the song's own radio has few songs of its style, the world's best-known
        artists of that style join the pool (found in the background, kept two weeks).
        Only with no country picked: a country has its own search."""
        cur = target or res.get("current") or {}
        sts = cur.get("styles") or []
        ex = getattr(self, "explorer", None)
        if not sts or self.country_filter or ex is None or not hasattr(ex, "start_world") \
                or res.get("source") in ("none", "error"):
            return res
        pool = res.get("_pool") or res.get("items") or []
        key = sts[0]
        ex.start_world(key)
        tracks = ex.tracks(f"WW:{key}")
        if not tracks:
            return res
        have = {i.get("id") for i in pool}
        g = getattr(self, "genres", None)
        extra = []
        for t in self._unplayed(tracks, cur):
            if t.get("id") in have:
                continue
            f, st = artist_style(g, t.get("artist", ""), t.get("title", ""))
            ws = t.get("world_style") or key
            t["family"], t["styles"] = (f, st) if st and not t.get("seed") \
                else (ST.FAMILY[ws], [ws] + [x for x in st or [] if x != ws])
            t["country"] = t.get("country") or _cached(g, "country_cached", t.get("artist", ""), t.get("title", ""))
            t["world"] = True
            extra.append(t)
        if not extra:
            return res
        extra = annotate(cur, extra) if cur.get("title") else extra
        for t in extra:
            t["gfit"] = style_fit(cur, t)
            style_honest(t)
        extra = [t for t in extra if (t.get("gfit") or 0) >= 0.7]
        extra.sort(key=lambda t: -(t.get("match") or 0))
        return dict(res, _pool=list(pool) + extra)

    def set_style(self, value: str) -> str:
        value = (value or "").strip().lower()
        if value and value not in ST.BY_KEY:
            raise ValueError("unknown style")
        self.style_filter = value
        remember(self, "style_filter", value)
        self._filter_changed()
        self._sweep_soon()
        return value

    def _suggestions(self, st: dict, refresh=False) -> dict:
        key = self._key(st)
        with self._lock:
            hit = self._cache.get(key) if not refresh else None
        if hit is not None:
            self._restyle(hit)          # styles learned since it was built count right away
            return hit
        res = self._build(st)
        if res.get("source") == "error":
            return res  # don't cache failures, the next request retries
        with self._lock:
            self._cache[key] = res
            if len(self._cache) > 100:
                self._cache.pop(next(iter(self._cache)))
        # after caching: a quick estimate job must be able to drop this entry
        self._after_build(key, res)
        self._schedule_families(res)
        self._widen_tone(key, res)
        return res

    def _exclude(self, st, items):
        played = set(self.history)
        try:  # never suggest something that is already in the queue
            played |= set(self.bridge.queue_ids())
        except Exception as e:  # noqa: BLE001
            log.debug("queue ids unavailable: %s", e)
        upcoming = {_sig(n.get("title", ""), n.get("artist", "")) for n in st.get("next") or []}
        cur = _sig(st.get("title", ""), st.get("artist", ""))
        out = []
        for it in items:
            sig = _sig(it.get("title", ""), it.get("artist", ""))
            if (it.get("id") in played or it.get("id") == st.get("tidal_id")
                    or sig in upcoming or sig == cur):
                continue
            out.append(it)
        return out

    def _build(self, st: dict) -> dict:
        tid = st.get("tidal_id")
        if not tid and st.get("title") and hasattr(self.bridge, "open_access") and self.tidal.enabled:
            # on the phone the app may not share the song's id: find it in the catalog
            try:
                from .android_bridge import pick
                cands = self.tidal.search_tracks(f"{st.get('artist', '')} {st.get('title', '')}".strip(), 5)
                hit = pick(cands, st.get("artist", ""), st.get("title", ""))
                if hit and hit.get("id"):
                    tid = hit["id"]
                    st = dict(st, tidal_id=tid)
            except Exception as e:  # noqa: BLE001
                log.info("catalog lookup for the playing song failed: %s", e)
        current = {"title": st.get("title"), "artist": st.get("artist")}
        try:
            if tid and self.tidal.enabled:
                say(f"🔎 Buscando vibra parecida a {current['artist']} – {current['title']}: radio de TIDAL",
                    f"🔎 Looking for the same vibe as {current['artist']} – {current['title']}: TIDAL's radio")
                info = self.tidal.get_track(tid) or {}
                current.update({k: info.get(k) for k in ("bpm", "key", "key_scale", "tags", "cover", "isrc")})
                items = self._exclude(st, self.tidal.similar(tid, limit=self.n * (5 if self.tone_filter else 3)))
                have = {i.get("id") for i in items}
                items += [dict(t) for t in self._exclude(st, self._tone_more.get(self._key(st), [])
                          if self.tone_filter else []) if t.get("id") not in have]
                self._enrich([current] + items)
                pool = annotate(current, items)
                items = pool[: self.n]
                src = getattr(self.tidal, "source", "tidal")
            elif self.lastfm.enabled and st.get("title"):
                lf = self.lastfm.similar(st.get("artist", ""), st.get("title", ""), self.n * 2)
                if self.tidal.enabled:
                    found = list(self._pool.map(
                        lambda t: self.tidal.search_track(t["artist"], t["title"]), lf[: self.n * 2]))
                    items = [f for f in found if f]
                    cur_t = self.tidal.search_track(st.get("artist", ""), st.get("title", ""))
                    if cur_t:
                        current.update({k: cur_t.get(k) for k in ("bpm", "key", "key_scale", "tags", "isrc")})
                    items = self._exclude(st, items)
                    self._enrich([current] + items)
                    pool = annotate(current, items)
                    items = pool[: self.n]
                else:
                    items = [dict(t, id=None, match=int(t["match_lfm"] * 100), energy="same")
                             for t in lf][: self.n]
                src = "lastfm"
            else:
                return {"source": "none", "items": [], "current": current, "message": self._no_suggestions()}
        except Exception as e:  # noqa: BLE001
            log.exception("suggestions failed")
            return {"source": "error", "items": [], "current": current, "message": str(e)}
        current["camelot"] = current.get("camelot") or camelot(current.get("key"), current.get("key_scale"))
        pool = locals().get("pool") or items
        if items:
            b = items[0]
            if self.autodj and getattr(self.autodj, "mode", "off") != "off":
                console.dj_feels(current, b.get("match"))
                console.dj_loves()
            say(f"🧮 {len(pool)} canciones puntuadas por BPM, tono Camelot, popularidad y similitud · mejor: {b.get('artist')} – {b.get('title')} ({b.get('match')})",
                f"🧮 {len(pool)} songs scored by BPM, Camelot key, popularity and similarity · best: {b.get('artist')} – {b.get('title')} ({b.get('match')})")
        self._mark_families(current, pool)
        for i in pool:
            if i.get("id") and tone(i.get("camelot")):
                self._seen[i["id"]] = i
        while len(self._seen) > 300:
            self._seen.pop(next(iter(self._seen)))
        return {"source": src, "items": items, "current": current, "message": "", "_pool": pool}

    def notice(self) -> dict:
        """What the phone's notification shows: the DJ's mode, the song now
        and the next one. Cheap: the state the deck already reads, plus the
        Auto-DJ's next pick worked out once per song in the background."""
        st = self.bridge.state(queue_preview=1)
        nxt, by = None, ""
        if st.get("next"):
            n0 = st["next"][0]
            nxt, by = {"title": n0.get("title", ""), "artist": n0.get("artist", "")}, "queue"
        adj = self.autodj.mode if self.autodj else "off"
        key = self._key(st) if st.get("title") else ""
        if not nxt and key and adj != "off":
            pk = getattr(self, "_notice_pick", None)
            if pk and pk[0] == key:
                if pk[1]:
                    nxt, by = pk[1], "dj"
            elif not getattr(self, "_notice_busy", False):
                self._notice_busy = True

                def work(k=key, s0=st):
                    try:
                        p = self._best_pick(s0)
                        self._notice_pick = (k, {"title": p.get("title", ""), "artist": p.get("artist", "")}
                                             if p else None)
                    except Exception as e:  # noqa: BLE001
                        log.debug("no next pick for the notification: %s", e)
                        self._notice_pick = (k, None)
                    finally:
                        self._notice_busy = False
                self._pool.submit(work)
        return {"mode": self.mode, "where": getattr(self.bridge, "room", "") or "",
                "title": st.get("title", ""), "artist": st.get("artist", ""),
                "playing": st.get("state") in ("PLAYING", "TRANSITIONING"),
                "autodj": adj, "filter": self.filter, "country": self.country_filter,
                "region": list(REGION_NAMES.get(self.country_filter, ())),      # its name, es and en
                "tone": self.tone_filter, "epic": self.epic_on,
                "next": nxt, "next_by": by, "art": st.get("art", "") if st.get("title") else "",
                # for the narrator in the Android service (it keeps time while the app is in the background)
                "key": f"{st.get('artist', '')}|{st.get('title', '')}" if st.get("title") else "",
                "position": st.get("position") or 0, "duration": st.get("duration") or 0,
                "state": st.get("state", ""),
                # set up and chosen by the user: before that the narrator stays quiet
                # (a fresh install must not start talking through the house speakers)
                "ready": self._narrator_ready()}

    def _narrator_ready(self) -> bool:
        if getattr(self, "demo", False):
            return True
        cfg = getattr(self, "cfg", {}) or {}
        if not mode_chosen(cfg):
            return False
        if self.mode in ("sonos", "tidal"):
            return bool(cfg.get("tidal_client_id") and cfg.get("tidal_client_secret"))
        return True

    # ------------------------------------------------------------ the narrator
    def _song_for_narration(self, song: dict) -> dict:
        """BPM and genre for one song, from the same (cached) sources as the deck."""
        t = {"title": song.get("title", ""), "artist": song.get("artist", ""), "id": song.get("tidal_id") or song.get("id")}
        isrc = ""
        try:
            if t["id"] and self.tidal.enabled and hasattr(self.tidal, "get_track"):
                isrc = (self.tidal.get_track(str(t["id"])) or {}).get("isrc") or ""
        except Exception as e:  # noqa: BLE001
            log.debug("isrc lookup for the narrator failed: %s", e)
        if isrc:
            t["isrc"] = isrc
        bpm = song.get("bpm")
        if not bpm and self.features:
            try:
                self.features.enrich([t])
                bpm = t.get("bpm")
            except Exception as e:  # noqa: BLE001
                log.debug("bpm for the narrator failed: %s", e)
        g = {}
        try:
            g = self.genres.get(isrc, t["title"], t["artist"]) or {}
        except Exception as e:  # noqa: BLE001
            log.debug("genre for the narrator failed: %s", e)
        subs = [x for x in (g.get("subs") or []) if x]
        return {"title": t["title"], "artist": t["artist"], "bpm": bpm, "genre": g.get("main", ""),
                "sub": subs[0] if subs else ""}

    def narration(self, lang: str = "es", song: dict | None = None, prev_bpm=None, upcoming: bool = False,
                  prev_artist: str = "") -> dict:
        """The intro for the song playing now (or `song`): its text, and with
        Kokoro ready on this PC the address of its audio."""
        lang = "en" if lang == "en" else "es"
        if song is None:
            st = self.bridge.state()
            song = {"title": st.get("title", ""), "artist": st.get("artist", ""), "tidal_id": st.get("tidal_id")}
        if not song.get("title"):
            return {"text": "", "audio": ""}
        key = f"{song.get('artist', '')}|{song.get('title', '')}"
        hit = self._narr.get((key, lang, upcoming))
        ai_on = (getattr(self, "dialog_cfg", None) or {}).get("narrator_dialog") in ("ollama", "gemini")
        if hit and ai_on and hit.get("by") == "template" and time.monotonic() - hit.get("tried", 0) > 15:
            hit = None                    # the AI failed last time: give it another go
        if not hit:
            info = self._song_for_narration(song)
            if prev_bpm is None:
                prev = getattr(self, "_narr_last", None)
                prev_bpm = prev[1] if prev and prev[0] != key else None
            try:
                facts = self.facts.get(info["title"], info["artist"])
            except Exception as e:  # noqa: BLE001
                log.info("narrator facts failed: %s", e)
                facts = {}
            text = narrator_script(info, facts, lang, prev_bpm, upcoming=upcoming, prev_artist=prev_artist)
            ai = self._ai_line(info, facts, lang, upcoming, text, prev_bpm, prev_artist)
            said = ai or text
            fans = testers.fans(info["title"], info["artist"])      # a founding tester's favorite
            if fans:
                said = testers.with_dedication(said, fans, clean_title(info["title"])[0], lang)
            hit = {"key": key, "text": said, "lang": lang, "bpm": info["bpm"], "by": "ai" if ai else "template",
                   "tried": time.monotonic()}
            self._narr[(key, lang, upcoming)] = hit
            if len(self._narr) > 60:
                self._narr.pop(next(iter(self._narr)))
        out = dict(hit, audio="", voice=self.narr_cfg["voice"],
                   gain=NARR_LEVELS[self.narr_cfg.get("level", "loudest")]["gain"])   # the app makes Michael itself if "kokoro"
        k = getattr(self, "kokoro", None)
        if self.narr_cfg["voice"] == "kokoro" and k is not None and k.state == "ready":
            out["audio"] = f"/api/narration.wav?k={zlib.crc32(hit['text'].encode('utf-8')):x}&lang={lang}"
            self._narr_audio = getattr(self, "_narr_audio", {})
            self._narr_audio[f"{zlib.crc32(hit['text'].encode('utf-8')):x}"] = (hit["text"], lang)
        return out

    def _ai_line(self, info: dict, facts: dict, lang: str, upcoming: bool, template: str,
                 prev_bpm=None, prev_artist: str = "") -> str:
        """The AI's version of the line, or '' (the template speaks)."""
        dc = getattr(self, "dialog_cfg", None) or {}
        if dc.get("narrator_dialog") not in ("ollama", "gemini") or getattr(self, "dialog", None) is None:
            return ""
        title, feat = clean_title(info.get("title", ""))
        artist = (info.get("artist") or "").split(",")[0].strip()
        bpm, year = info.get("bpm"), int(facts.get("year") or 0)
        move = ""
        if prev_bpm and bpm:
            r = float(bpm) / float(prev_bpm)
            r = r * 2 if r < 0.6 else r / 2 if r > 1.7 else r
            move = "faster, more energy" if r > 1.07 else "slower, calmer" if r < 0.93 else "same groove"
        now = time.localtime()
        hints = {"Move from the last song": move if upcoming else "",
                 "Same artist as the song on now": "yes" if upcoming and prev_artist and
                 prev_artist.split(",")[0].strip().lower() == artist.lower() else "",
                 "It's a classic (20+ years old)": "yes" if year and now.tm_year - year >= 20 else "",
                 "Right now": time.strftime("%A", now) + " " + ("morning" if 5 <= now.tm_hour < 12 else "afternoon"
                                                                 if now.tm_hour < 18 and now.tm_hour >= 12 else "evening"
                                                                 if 18 <= now.tm_hour < 21 else "night")}
        song = {"title": title, "artist": artist, "feat": feat, "bpm": bpm,
                "genre": ", ".join(x for x in (info.get("genre"), info.get("sub")) if x)}
        return self.dialog.write(dc, song, facts, lang, upcoming, template, hints)

    def narrated(self, lang: str = "", which: str = "now") -> dict:
        """What the narrator says, in the language set in Settings (English by default).

        which="now": presents the song that is playing (the first song, or one
        nobody announced). which="next": announces the song that comes after
        this one, to be said near the end of this one. If nothing is queued
        yet, the Auto-DJ picks it now and queues it, so the song announced is
        the song that plays. The audio (Kokoro) is made here, so the deck knows
        how long it lasts and can time it to end ~10 s before the song does."""
        lang = lang or self.narr_cfg.get("lang", "en")
        self._narr_used = time.monotonic()           # someone has the radio on: the AI can work ahead
        st = self.bridge.state(queue_preview=1)
        if not st.get("title"):
            return {"text": "", "audio": ""}
        now = {"title": st.get("title", ""), "artist": st.get("artist", ""), "tidal_id": st.get("tidal_id")}
        now_key = f"{now['artist']}|{now['title']}"
        if which != "next":
            out = self.narration(lang, now, upcoming=False)
        else:
            nxt = (st.get("next") or [None])[0]
            if not nxt and self.autodj and self.autodj.mode != "off":
                nxt = self._lock_next(st)
            if not nxt:
                return {"text": "", "audio": "", "now": now_key, "reason": "nothing next"}
            out = self._narrate_next(lang, now, nxt)
        out["now"] = now_key
        out["seconds"] = round(len(out.get("text", "").split()) / 2.6 + 0.8, 1)    # a device voice's pace
        if out.get("audio"):
            try:
                wav = self.narration_wav(out["audio"].split("k=")[1].split("&")[0])
                out["seconds"] = round((len(wav) - 44) / 2 / 24000, 1)          # 16-bit mono 24 kHz
            except Exception as e:  # noqa: BLE001
                log.info("narrator audio failed, the device voice will speak: %s", e)
                out["audio"] = ""
        return out

    def _narrate_next(self, lang: str, now: dict, nxt: dict) -> dict:
        now_key = f"{now.get('artist', '')}|{now.get('title', '')}"
        cur = self._narr.get((now_key, lang, False)) or self._narr.get((now_key, lang, True)) or {}
        now_bpm = cur.get("bpm")
        if now_bpm is None:
            now_bpm = self._song_for_narration(now).get("bpm")
        return self.narration(lang, {"title": nxt.get("title", ""), "artist": nxt.get("artist", ""),
                                     "tidal_id": nxt.get("tidal_id") or nxt.get("id")},
                              prev_bpm=now_bpm, upcoming=True, prev_artist=now.get("artist", ""))

    # ---- the AI host works ahead: from the start of each song it writes the line for the
    # next one, and keeps trying (a few times, further apart each time) if the AI fails,
    # so by the time the narrator needs it (~75-110 s before the end) it's usually ready.
    AHEAD_TRIES = 6

    def ahead_step(self) -> str:
        """One step of the work-ahead loop (every few seconds). Returns what it did (for tests)."""
        if (getattr(self, "dialog_cfg", None) or {}).get("narrator_dialog") not in ("ollama", "gemini"):
            return "off"
        if time.monotonic() - getattr(self, "_narr_used", -1e9) > 45 * 60:
            return "nobody listening"                 # no device asked the narrator lately
        st = self.bridge.state(queue_preview=1)
        if not st.get("title"):
            return "nothing playing"
        now = {"title": st.get("title", ""), "artist": st.get("artist", ""), "tidal_id": st.get("tidal_id")}
        now_key = f"{now['artist']}|{now['title']}"
        a = getattr(self, "_ahead", None)
        if not a or a["song"] != now_key:
            a = self._ahead = {"song": now_key, "tries": 0, "next_try": 0.0, "done": False, "pick": None}
        rem = (st.get("duration") or 0) - (st.get("position") or 0)
        if a["done"] or a["tries"] >= self.AHEAD_TRIES or time.monotonic() < a["next_try"]:
            return "waiting"
        if st.get("duration") and rem < 100:
            return "too late"                         # the narrator asks for it now itself
        nxt = (st.get("next") or [None])[0]
        if not nxt and self.autodj and self.autodj.mode != "off":
            if a["pick"] is None:                     # the Auto-DJ's choice, kept so the one announced is the one queued
                try:
                    a["pick"] = self.autodj._pick(st) or {}
                except Exception as e:  # noqa: BLE001
                    log.debug("no pick to work ahead on: %s", e)
                    a["pick"] = {}
            nxt = a["pick"] or None
        if not nxt:
            return "nothing next"
        lang = self.narr_cfg.get("lang", "en")
        a["tries"] += 1
        out = self._narrate_next(lang, now, nxt)
        if out.get("by") == "ai":
            a["done"] = True
            return "ready"
        a["next_try"] = time.monotonic() + 20 * a["tries"]          # 20 s, 40 s, 60 s…
        return "retry later"

    def _ahead_loop(self):
        while True:
            time.sleep(5)
            try:
                self.ahead_step()
            except Exception as e:  # noqa: BLE001
                log.debug("narrator work-ahead: %s", e)

    def _lock_next(self, st: dict):
        """The Auto-DJ's next pick, queued now (as the Auto-DJ would do a bit
        later), so the narrator announces exactly what will play."""
        a = self.autodj
        ahead = getattr(self, "_ahead", None) or {}
        try:
            mine = ahead.get("pick") if ahead.get("song") == f"{st.get('artist', '')}|{st.get('title', '')}" else None
            pick = mine or a._pick(st)                 # the one the AI host already wrote about
        except Exception as e:  # noqa: BLE001
            log.debug("no pick to announce: %s", e)
            return None
        if not pick:
            return None
        key = a._key(st)
        a._done_for.add(key)                           # the Auto-DJ won't add another one for this song
        self.bridge.enqueue_tidal(pick["id"], "next" if a.mode == "always" else "end",
                                  title=pick.get("title", ""), artist=pick.get("artist", ""),
                                  album=pick.get("album", ""), art=pick.get("cover") or "")
        a.claim(pick)
        self.forget(pick["id"])
        a._recent_artists = ([pick.get("artist", "").lower()] + a._recent_artists)[:3]
        a.last = {"left": getattr(a, "_left_cc", ""), "country": pick.get("country") or "",
                  "id": pick["id"], "title": pick.get("title"), "artist": pick.get("artist"),
                  "cover": pick.get("cover"), "match": pick.get("match"), "mode": a.mode, "at": int(time.time())}
        log.info("Auto-DJ (narrator) queued: %s - %s", pick.get("artist"), pick.get("title"))
        return {"title": pick.get("title", ""), "artist": pick.get("artist", ""), "id": pick["id"]}

    def narration_wav(self, k: str) -> bytes:
        text, lang = (getattr(self, "_narr_audio", {}) or {})[k]
        return self.kokoro.speak(text, lang, self.narr_cfg.get(lang) or "")

    def play_clip(self, wav: bytes) -> dict:
        """The narrator through the Sonos speakers: Sonos plays the clip over
        the music (lowering it by itself) on every speaker of the group."""
        if self.mode != "sonos" or self.demo or not hasattr(self.bridge, "coordinator"):
            return {"ok": False, "reason": "only with Sonos"}
        from . import sonos_clip
        # several screens with the radio ON (tablet, phone, PC) announce the same song:
        # the speakers say it once
        now = time.monotonic()
        if now - getattr(self, "_clip_at", -1e9) < 20:
            return {"ok": True, "speakers": 0, "dup": True}
        self._clip_at = now
        n = getattr(self, "_clip_n", 0) + 1
        self._clip_n = n
        self._clip = (n, wav)
        try:
            c = self.bridge.coordinator()
            ip = c.ip_address
            url = f"http://{sonos_clip.local_ip_towards(ip)}:{self.port}/api/clip.wav?n={n}"
            try:
                vol = int(c.volume)
            except Exception:  # noqa: BLE001
                vol = None
            # the voice relative to the music's volume (Settings → Narrator); Sonos ducks the music under it
            lv = self._level()
            got = sonos_clip.play(ip, url, None if vol is None else
                                  min(100, max(12, round(vol * lv["clip"] + lv["plus"]))))
            return {"ok": True, "speakers": got}
        except Exception as e:  # noqa: BLE001
            log.info("Sonos clip failed: %s", e)
            return {"ok": False, "reason": str(e)[:200]}

    def _level(self) -> dict:
        return NARR_LEVELS[getattr(self, "narr_cfg", {}).get("level", "loudest")]

    def duck(self, on: bool) -> dict:
        """Lower the music while the narrator talks (Sonos and Pear; on the
        phone Android does it by itself). Comes back up after 30 s at most."""
        if self.mode not in ("sonos", "pear") or self.demo:
            return {"ok": False}
        try:
            if on:
                vol = self.bridge.state().get("volume")
                if vol is None or getattr(self, "_duck_from", None) is not None:
                    return {"ok": False}
                self._duck_from = int(vol)
                self.bridge.control("volume", max(3, round(int(vol) * self._level()["duck"])))
                t = threading.Timer(30, lambda: self.duck(False))
                t.daemon = True
                t.start()
            else:
                vol, self._duck_from = getattr(self, "_duck_from", None), None
                if vol is not None:
                    self.bridge.control("volume", vol)
            return {"ok": True}
        except Exception as e:  # noqa: BLE001
            log.info("duck failed: %s", e)
            return {"ok": False}

    def _no_suggestions(self) -> str:
        if self.mode in ("sonos", "tidal") and not self.tidal.enabled:
            return "Add your TIDAL keys in Settings to get suggestions."
        return {"tidal": "Play something in TIDAL to get suggestions.",
                "ytmusic": "Play something in YouTube Music to get suggestions.",
                "pear": "Play something in Pear Desktop to get suggestions."}.get(
                    self.mode, "Play something to get suggestions.")

    # ------------------------------------------------------ genre families
    def _mark_families(self, current: dict, pool: list):
        """Family of the playing song and of every pick, from what's already
        known (no network here); unknown ones are looked up in the background."""
        g = getattr(self, "genres", None)
        if not g or not hasattr(g, "artist_family"):
            return
        current["family"], current["styles"] = song_style(g, current)
        self._announce_style(current)
        current["country"] = _cached(g, "country_cached", current.get("artist", ""), current.get("title", ""))
        for it in pool:
            it["family"], it["styles"] = artist_style(g, it.get("artist", ""), it.get("title", ""))
            it["country"] = _cached(g, "country_cached", it.get("artist", ""), it.get("title", ""))
            if it.get("family") is None and current.get("family") and _first(it.get("artist")) == _first(current.get("artist")):
                it["family"], it["styles"] = current["family"], current.get("styles")   # same artist, same style
            it["gfit"] = style_fit(current, it)
            style_honest(it)

    def _announce_style(self, cur: dict):
        """One console line per song with the playing artist's style and where it came from."""
        sts, a = cur.get("styles"), cur.get("artist", "")
        key = (a, cur.get("title", ""))
        if not sts or getattr(self, "_announced", None) == key:
            return
        self._announced = key
        g = getattr(self, "genres", None)
        src = []
        try:
            src = g.sources_cached(a, cur.get("title", ""))
        except Exception:  # noqa: BLE001
            pass
        tail = f" ({', '.join(src)})" if src else ""
        say(f"🎸 {cur.get('artist', '')}: {' · '.join(ST.label(k) for k in sts)}{tail}",
            f"🎸 {cur.get('artist', '')}: {' · '.join(ST.label(k, 'en') for k in sts)}{tail}")

    def _restyle(self, res: dict):
        """Styles looked up after these suggestions were built (the song's genre, each
        artist's family) are applied now: no waiting for the next song to respect them."""
        g = getattr(self, "genres", None)
        cur = res.get("current") or {}
        if not g or not hasattr(g, "family_cached") or not cur.get("title") or res.get("source") in ("none", "error"):
            return
        pool = res.get("_pool") or res.get("items") or []
        changed = False
        fam, sts = song_style(g, cur)
        if fam and (fam != cur.get("family") or sts != cur.get("styles")):
            cur["family"], cur["styles"], changed = fam, sts, True
            self._announce_style(cur)
        if not cur.get("family"):
            self._schedule_families(res)          # still looking: make sure the lookup runs
            return
        for it in pool:
            if it.get("family") is None:
                f, st = artist_style(g, it.get("artist", ""), it.get("title", ""))
                if f is None and _first(it.get("artist")) == _first(cur.get("artist")):
                    f, st = cur["family"], cur.get("styles")
                if f is not None:
                    it["family"], it["styles"], changed = f, st, True
            if changed or it.get("gfit") is None:
                it.pop("_styled", None)
                it["match"] = it.get("_match0", it.get("match"))
                it["gfit"] = style_fit(cur, it)
                style_honest(it)
        if changed:
            self.match_rev += 1

    def _schedule_families(self, res: dict):
        g = getattr(self, "genres", None)
        key = res.get("_key")
        if not g or not hasattr(g, "artist_family") or res.get("source") in ("none", "error"):
            return
        cur = res.get("current") or {}
        pool = res.get("_pool") or res.get("items") or []
        todo = [i for i in pool if i.get("family") is None]
        if cur.get("title") and cur.get("country") is None:
            todo = [cur] + todo        # the playing artist's country, for the deck
        verify = bool(cur.get("title")) and hasattr(g, "song_checked") and \
            not g.song_checked(cur.get("artist", ""), cur.get("title", ""))
        if (cur.get("family") is not None or not cur.get("title")) and not todo and not verify:
            return
        with self._lock:
            # sources can be slow or resting (MusicBrainz 503): try again after a while, not never
            if self._fam_busy or time.time() - self._fam_tried.get(key, 0) < 45:
                return
            self._fam_tried[key] = time.time()
            if len(self._fam_tried) > 300:
                self._fam_tried = dict(list(self._fam_tried.items())[-100:])
            self._fam_busy = True
        shown = {id(i) for i in res.get("items") or []}

        def refresh():
            with self._lock:
                self._cache.pop(key, None)
            self.match_rev += 1

        def run():
            try:
                if verify:
                    # who really recorded this song (two artists can share a name)
                    mb = g.song_artist_id(cur.get("artist", ""), cur.get("isrc") or "", cur.get("title", ""))
                    if mb:
                        g.artist_family_by_id(mb, cur.get("artist", ""), cur.get("isrc") or "", cur.get("title", ""))
                    if hasattr(g, "get"):
                        # the song's own tag, to catch a namesake or a style resting on one source
                        g.get(cur.get("isrc") or "", cur.get("title", ""), cur.get("artist", ""))
                    refresh()
                if not cur.get("family") and cur.get("title"):
                    # the artist's style decides (what the artist IS), the song's tag is only a fallback
                    try:
                        g.artist_family(cur.get("artist", ""), cur.get("isrc") or "", cur.get("title", ""), announce=True)
                    except TypeError:     # a source without announcements (demo)
                        g.artist_family(cur.get("artist", ""), cur.get("isrc") or "", cur.get("title", ""))
                    if g.family_cached(cur.get("artist", "")) == "":
                        g.get(cur.get("isrc") or "", cur.get("title", ""), cur.get("artist", ""))
                    refresh()
                seen = set()
                from concurrent.futures import ThreadPoolExecutor
                # the records on screen first, then the reserve Auto-DJ can use; four artists at a
                # time (MusicBrainz and Gemini keep their own pace inside)
                for batch in ([i for i in todo if id(i) in shown or i is cur], [i for i in todo if id(i) not in shown and i is not cur]):
                    one = []
                    for i in batch:
                        a = (i.get("artist") or "").lower()
                        if a not in seen:
                            seen.add(a)
                            one.append(i)
                    if hasattr(g, "prefetch"):
                        g.prefetch([i.get("artist", "") for i in one])
                    with ThreadPoolExecutor(4) as pool_:
                        list(pool_.map(lambda i: g.artist_family(i.get("artist", ""), i.get("isrc") or "", i.get("title", "")), one))
                    refresh()
            except Exception as e:  # noqa: BLE001
                log.info("genre family lookup failed: %s", e)
            finally:
                with self._lock:
                    self._fam_busy = False

        self._match_pool.submit(run)

    def set_country(self, value: str, search: bool = True) -> str:
        value = (value or "").strip().upper()
        if value and not valid_place(value):
            raise ValueError("country must be a 2-letter code, a region or empty")
        self.country_filter = value
        remember(self, "country_filter", value)
        if value and search and getattr(self, "explorer", None):
            self.explorer.start(value)          # go and find that country's music
        return value

    def explore_status(self) -> dict:
        """The search the deck should tell about: the new radio's, else the chosen country's."""
        ex = getattr(self, "explorer", None)
        if ex is None:
            return {}
        k = getattr(self, "style_filter", "")
        if getattr(self, "fresh", False) and k:
            cc = self.country_filter or "WW"
            return dict(ex.status(f"{cc}:{k}"), cc=cc, style=k, es=ST.label(k), en=ST.label(k, "en"))
        return ex.status(self.country_filter)

    def _explored(self):
        """A country's music is ready (or a step finished): decks reload their suggestions."""
        with self._lock:
            self._cache.clear()
        self.match_rev += 1

    def explore_items(self, res: dict) -> list[dict]:
        """The chosen country's music, best fit first for the song that's playing
        (close BPM, compatible key); what's already played or queued is left out."""
        ex = getattr(self, "explorer", None)
        if not ex or not self.country_filter:
            return []
        cur = res.get("current") or {}
        if not cur.get("family"):
            # the playing song's style isn't known yet: the country's famous names (any
            # style) would be a guess; this song's own radio fills the screen meanwhile
            return []
        # keep the style: a metal song brings that country's rock and metal, not its pop stars
        style = cur.get("family") if cur.get("family") in STYLE_WORDS else ""
        styled = []
        if style:
            ex.start(self.country_filter, style=style)          # found once, kept two weeks
            styled = ex.tracks(job_key(self.country_filter, style))
        fine = cur.get("picked_style")
        if fine and hasattr(ex, "start_style"):                  # a radio: exactly that style from there
            ex.start_style(self.country_filter, fine)
            own = ex.tracks(f"{self.country_filter}:{fine}")
            ids = {t.get("id") for t in own}
            styled = own + [t for t in styled if t.get("id") not in ids]
        seen_ids = {t.get("id") for t in styled}
        tracks = styled + [t for t in ex.tracks(self.country_filter) if t.get("id") not in seen_ids]
        if not tracks:
            return []
        cur_sig = _sig(cur.get("title", ""), cur.get("artist", ""))
        played = set(self.history)
        try:
            played |= set(self.bridge.queue_ids())
        except Exception:  # noqa: BLE001
            pass
        tracks = [t for t in tracks if t.get("id") not in played
                  and _sig(t.get("title", ""), t.get("artist", "")) != cur_sig]
        ranked = annotate(cur, tracks) if cur.get("title") else tracks
        g = getattr(self, "genres", None)
        styled_ids = {t.get("id") for t in styled}
        unknown = []
        for t in ranked:
            if not is_region(self.country_filter):           # a region: each song keeps its country
                t["country"] = self.country_filter
            t["explored"] = True
            fam, sts = artist_style(g, t.get("artist", ""), t.get("title", ""))
            ws = t.get("world_style")
            if ws and (not sts or t.get("seed")):
                fam, sts = ST.FAMILY[ws], [ws] + [x for x in sts or [] if x != ws]
            if fam is None and t.get("id") in styled_ids:
                fam = style                                     # filed under that style on Wikidata
            t["family"], t["styles"] = fam, sts
            t["gfit"] = style_fit(cur, t)
            style_honest(t)
            if sts is None:
                unknown.append(t)
        if cur.get("family"):
            # only the same style or a neighbour; a jump (metal → reggaetón) and
            # artists whose style isn't known yet (looked up now) are left out
            ranked = [t for t in ranked if (t["gfit"] or 0) >= 0.7]
            ranked.sort(key=lambda t: -(t["gfit"] or 0))
            self._learn_families(unknown)
        return ranked

    def _learn_families(self, tracks: list):
        """Families of explored artists not known yet, looked up once in the background."""
        g = getattr(self, "genres", None)
        todo = [t for t in tracks if (t.get("artist") or "").lower() not in self._fam_explored]
        if not g or not hasattr(g, "artist_family") or not todo:
            return
        for t in todo:
            self._fam_explored.add((t.get("artist") or "").lower())

        self._learning = getattr(self, "_learning", 0) + 1

        def run():
            try:
                for t in todo:
                    try:
                        g.artist_family(t.get("artist", ""), t.get("isrc") or "", t.get("title", ""))
                    except Exception:  # noqa: BLE001
                        pass
            finally:
                self._learning -= 1
            with self._lock:
                self._cache.clear()
            self.match_rev += 1
        self._match_pool.submit(run)

    # ---------------------------------------------------- tone and epic filters
    def _filter_changed(self):
        """A strict filter changed: forget what was built or picked with the old one."""
        with self._lock:
            self._cache.clear()
        self._notice_pick = None
        self._ahead = None
        self.match_rev += 1

    def set_tone(self, value: str) -> str:
        if value not in TONES:
            raise ValueError("tone must be light, dark or empty")
        self.tone_filter = value
        self._tone_tried = set()
        self._est_tried = {}
        remember(self, "tone_filter", value)
        self._filter_changed()
        self._change_mood()
        return value

    def set_epic(self, on: bool) -> bool:
        self.epic_on = bool(on)
        remember(self, "epic", self.epic_on)
        if self.epic_on and getattr(self, "epic", None):
            self.epic.start()
        self._filter_changed()
        self._change_mood()
        self._sweep_soon()
        return self.epic_on

    def _leftover(self, tid: str, artist: str, title: str) -> bool:
        """A song in the queue that doesn't belong to what's on now: the DJ put it there for
        filters that have changed, or it's an anthem nobody asked for here (from before a
        restart, or another IsmaVibe) in a radio of another style."""
        k, t = self.style_filter, self.autodj.mine.get(tid)
        if t is not None and "dj_epic" in t:
            return bool((t["dj_epic"] and not self.epic_on) or (k and not t["dj_epic"] and t["dj_style"] != k))
        if not k or self.epic_on or tid in self.asked or not self.epic.anthem(artist, title):
            return False
        f, sts = artist_style(getattr(self, "genres", None), artist, title)
        fit = style_fit({"family": ST.FAMILY[k], "styles": [k], "picked_style": k}, {"family": f, "styles": sts}) if f else None
        return (fit or 0) < 0.7

    def sweep_queue(self) -> int:
        """Leftovers out of the queue. What people picked here is never touched."""
        dj = self.autodj
        if not dj or not self.bridge or getattr(self, "epic", None) is None:
            return 0
        with dj.lock:
            q = self.bridge.queue_list()
            cur = q.get("current") or 0
            if not q.get("from_queue") or not cur:
                return 0
            out = {str(i["tidal_id"]): i for i in q.get("items") or [] if i["n"] > cur and i.get("tidal_id")
                   and self._leftover(str(i["tidal_id"]), i.get("artist", ""), i.get("title", ""))}
            if not out:
                return 0
            gone = self.bridge.remove_upcoming(set(out))
            if gone > 0:
                for tid in out:
                    dj.mine.pop(tid, None)
                dj._done_for.clear()                  # its turn is free again: one that fits takes it
                for i in out.values():
                    say(f"🧹 Fuera de la cola: {i.get('artist')} – {i.get('title')} (no va con lo que suena ahora)",
                        f"🧹 Out of the queue: {i.get('artist')} – {i.get('title')} (it doesn't go with what's on now)")
            return max(0, gone)

    def _sweep_soon(self):
        def run():
            try:
                self.sweep_queue()
            except Exception as e:  # noqa: BLE001
                log.info("queue sweep failed: %s", e)
        if self.autodj and self.bridge:
            threading.Thread(target=run, name="vibedeck-sweep", daemon=True).start()

    MOOD_WAIT = 45              # seconds looking for a song that fits before giving up
    MOOD_STEP = 2.0

    def fits(self, t: dict) -> bool:
        """Does this song obey the strict filters that are on?"""
        if self.epic_on and song_key(t.get("artist", ""), t.get("title", "")) not in self.epic.keys():
            return False
        return not self.tone_filter or tone(t.get("camelot")) == self.tone_filter

    def _change_mood(self):
        """A strict filter was just picked: the change is heard from the very next song.
        The Auto-DJ's own songs that don't fit leave the queue and one that fits goes
        right after the song playing. What people asked for is never removed."""
        self._mood_gen += 1
        gen = self._mood_gen
        if not (self.tone_filter or self.epic_on) or not self.autodj or not self.bridge:
            return
        threading.Thread(target=self._mood_job, args=(gen,), name="vibedeck-mood", daemon=True).start()

    def _mood_job(self, gen: int):
        dj, until = self.autodj, time.monotonic() + self.MOOD_WAIT
        try:
            while gen == self._mood_gen:
                late = time.monotonic() >= until
                with dj.lock:
                    if gen != self._mood_gen:
                        return
                    st = self.bridge.state()
                    if not st.get("title") or not st.get("from_queue"):
                        return                              # nothing playing, or not from the queue
                    try:
                        coming = [str(i) for i in self.bridge.upcoming_ids()]
                    except Exception:  # noqa: BLE001
                        coming = []
                    wrong = {i for i in coming if i in dj.mine and not self.fits(dj.mine[i])}
                    first = dj.mine.get(coming[0]) if coming else None
                    ready = first if first and self.fits(first) else None
                    pick = None if ready or dj.mode == "off" or late else dj._pick(st)
                    if ready or pick or late or dj.mode == "off":
                        if gen != self._mood_gen:
                            return
                        gone = self.bridge.remove_upcoming(wrong) if wrong else 0
                        for i in wrong:
                            dj.mine.pop(i, None)
                        if pick:
                            dj.put(pick, "next")
                            dj._done_for.add(dj._key(st))   # its turn for this song is used
                        nxt = pick or ready
                        if nxt:
                            self._notice_pick = None
                            self.mood = {"n": gen, "title": nxt.get("title", ""), "artist": nxt.get("artist", ""),
                                         "song": self._key(st), "removed": gone}
                        log.info("Mood change: %d of the DJ's songs out, next: %s", gone, (nxt or {}).get("title"))
                        return
                time.sleep(self.MOOD_STEP)
        except Exception as e:  # noqa: BLE001
            log.warning("mood change failed: %s", e)

    def in_tone(self, items: list) -> list:
        """Strict: a song with another tone, or whose key nobody knows, stays out."""
        if not self.tone_filter:
            return list(items)
        return [i for i in items if tone(i.get("camelot")) == self.tone_filter]

    def _unplayed(self, tracks: list, cur: dict) -> list:
        played = set(self.history)
        try:
            played |= set(self.bridge.queue_ids())
        except Exception:  # noqa: BLE001
            pass
        sig = _sig(cur.get("title", ""), cur.get("artist", ""))
        return [t for t in tracks if t.get("id") not in played
                and _sig(t.get("title", ""), t.get("artist", "")) != sig]

    def epic_items(self, res: dict) -> list[dict]:
        """The anthems, closest to the playing song first; with a country picked, only from there."""
        cur = res.get("current") or {}
        tracks = self.epic.tracks(EPIC)
        known, ids = self.epic.keys(), {t.get("id") for t in tracks}
        tracks += [dict(i) for i in res.get("_pool") or [] if i.get("id") not in ids
                   and song_key(i.get("artist", ""), i.get("title", "")) in known]
        tracks = self._unplayed(tracks, cur)
        g = getattr(self, "genres", None)
        for t in tracks:
            t["epic"], t["gfit"] = True, None
            if g and hasattr(g, "country_cached") and not t.get("country"):
                t["country"] = g.country_cached(t.get("artist", ""))
        if self.country_filter:
            tracks = [t for t in tracks if within(t.get("country"), self.country_filter)]
        return annotate(cur, tracks) if cur.get("title") else tracks

    def tone_reserve(self, cur: dict) -> list[dict]:
        """Songs in the chosen tone seen earlier this session, when this song's radio has none."""
        return annotate(cur, [dict(i) for i in self._unplayed(self.in_tone(list(self._seen.values())), cur)])

    def _widen_tone(self, key: str, res: dict):
        """Too few songs in the chosen tone: ask for the radio of the closest ones
        that do have it (once per song, in the background)."""
        if not self.tone_filter or self.epic_on or self.country_filter or res.get("source") not in ("tidal", "ytmusic"):
            return
        mine = self.in_tone(res.get("_pool") or [])
        mark = (key, self.tone_filter)
        if len(mine) >= self.n or not mine or mark in self._tone_tried:
            return
        self._tone_tried.add(mark)
        seeds = [i["id"] for i in mine[:2] if i.get("id")]
        self._tone_busy += 1

        def run():
            try:
                more, seen = [], set()
                for s in seeds:
                    for t in self.tidal.similar(s, limit=self.n * 3):
                        if t.get("id") and t["id"] not in seen:
                            seen.add(t["id"])
                            more.append(t)
                self._tone_more[key] = more
                while len(self._tone_more) > 30:
                    self._tone_more.pop(next(iter(self._tone_more)))
            except Exception as e:  # noqa: BLE001
                log.info("could not widen the search for this tone: %s", e)
            finally:
                self._tone_busy -= 1
                with self._lock:
                    self._cache.pop(key, None)
                self.match_rev += 1
        self._pool.submit(run)

    def view(self, res: dict) -> dict:
        if res.get("source") == "fresh":
            out = {k: v for k, v in res.items() if k != "_pool"}
            out["items"] = (res.get("items") or [])[: self.n]
            counts = {}
            for i in res.get("items") or []:
                if i.get("country"):
                    counts[i["country"]] = counts.get(i["country"], 0) + 1
            out["countries"] = sorted(([c, n] for c, n in counts.items()), key=lambda x: (-x[1], x[0]))
            out["country"], out["style"] = self.country_filter, getattr(self, "style_filter", "")
            out["tone"], out["epic"], out["tones"] = "", False, {"light": 0, "dark": 0, "unknown": 0}
            return out
        return self._view(res)

    def _view(self, res: dict) -> dict:
        """What the deck gets: the country filter applied over the whole radio
        pool (only 6-8 records fit on screen), the countries in it, no pool.

        The playing song's style comes before every filter. When it's known, only
        songs of the same style or a neighbour are shown: a song whose style isn't
        known yet waits (it's being looked up) and another style never shows."""
        out = {k: v for k, v in res.items() if k != "_pool"}
        cur = res.get("current") or {}
        known = bool(cur.get("family"))
        pool_all = genre_first(res.get("_pool") or res.get("items") or [], cur)
        pool = style_only(pool_all, cur)
        ok = res.get("source") not in ("none", "error")
        if ok and known:
            # the song's radio repeats a few bands: a third of the records go to the world's
            # songs of this style (Spain, India, Germany…), when there are
            world = [i for i in pool if i.get("world")]
            radio = [i for i in pool if not i.get("world")]
            k = min(len(world), max(2, self.n // 3)) if radio else len(world)
            mix = radio[: self.n - k] + world[:k]
            mix += [i for i in pool if i not in mix][: self.n - len(mix)]
            out["items"] = mix[: self.n]
            if len(out["items"]) < self.n:
                # the song's own radio, whose style is still being looked up (slow sources): shown
                # after the known fits rather than an empty deck; a country's famous list never is
                out["items"] += radio_pending(pool_all)[: self.n - len(out["items"])]
        counts: dict[str, int] = {}
        for i in pool_all:
            if i.get("country"):
                counts[i["country"]] = counts.get(i["country"], 0) + 1
        out["countries"] = sorted(([c, n] for c, n in counts.items()), key=lambda x: (-x[1], x[0]))
        out["country"] = self.country_filter
        out["style"] = getattr(self, "style_filter", "")
        out["tone"], out["epic"] = self.tone_filter, self.epic_on
        tones = [tone(i.get("camelot")) for i in pool_all]
        out["tones"] = {"light": tones.count("light"), "dark": tones.count("dark"), "unknown": tones.count(None)}
        if ok and self.epic_on:
            out["items"] = genre_first(self.in_tone(self.epic_items(res)), cur)[: self.n]
            if not out["items"]:
                busy = self.epic.status(EPIC).get("phase") in ("artists", "songs")
                out["message"] = ("Reuniendo himnos…" if busy else "No hay himnos que cumplan con estos filtros.")
            return out
        if ok and self.tone_filter and not self.country_filter:
            out["items"] = self.in_tone(pool)[: self.n]
            if not out["items"]:
                out["message"] = ("Buscando canciones con ese tono…" if self._tone_busy or self._match_busy
                                  else "Nada con ese tono en la radio de esta canción.")
        if self.country_filter and ok:
            explored = genre_first(self.in_tone(self.explore_items(res)), cur)
            have = {i.get("id") for i in explored}
            mine = [i for i in self.in_tone(pool) if within(i.get("country"), self.country_filter) and i.get("id") not in have]
            explored += mine
            # strict: only that country, never filled with other countries' songs (fewer
            # records, or the "looking" message, is better than the wrong country)
            explored = [i for i in explored if within(i.get("country"), self.country_filter)]
            out["items"] = genre_first(explored, cur)[: self.n]
            if not out["items"]:
                st_key = job_key(self.country_filter, cur.get("family") or "")
                busy = (any(self.explorer.status(k).get("phase") in ("artists", "songs", "bpm")
                            for k in {self.country_filter, st_key})
                        if getattr(self, "explorer", None) else False)
                # say what it's doing: exploring the country, checking its songs' styles, or done
                reg = is_region(self.country_filter)
                out["message"] = (("Buscando música de esta región con este estilo…" if reg else
                                   "Buscando música de este país con este estilo…") if busy
                                  else ("Revisando el estilo de las canciones de esta región…" if reg else
                                        "Revisando el estilo de las canciones de este país…") if getattr(self, "_learning", 0)
                                  else "Ya busqué en esta región: nada de este estilo. Prueba otra o quita el filtro." if reg
                                  else "Ya busqué en este país: nada de este estilo. Prueba otro país o quita el filtro.")
        if ok and getattr(self, "style_filter", "") and not out.get("items") and not out.get("message"):
            out["message"] = "Nada de ese estilo en la radio de esta canción. Elige también un país para buscarlo allí."
        if ok and known and not out.get("items") and not out.get("message"):
            out["message"] = "Buscando discos con la misma vibra…"   # styles still being looked up
        return out

    def verify_style(self, item: dict, cur: dict) -> float | None:
        """How well this song fits the playing style, looking its artist up now if needed
        (Auto-DJ asks before it picks a song whose style isn't known yet)."""
        g = getattr(self, "genres", None)
        if not g or not hasattr(g, "artist_family"):
            return None
        a, t = item.get("artist", ""), item.get("title", "")
        try:
            g.artist_family(a, item.get("isrc") or "", t)
        except Exception as e:  # noqa: BLE001
            log.info("style check for %s: %s", a, e)
        f, st = artist_style(g, a, t)
        if f is None:
            return None
        return style_fit(cur, {"family": f, "styles": st})

    def new_radio(self, country: str, style: str) -> dict:
        """📻 New radio: every filter off, the music paused, then this country (or the whole
        world) and this style; the deck waits for a song to start from."""
        self.reset_filters()
        self._empty_queue()
        cc = self.set_country(country, search=not style) if country else ""
        st = self.set_style(style) if style else ""
        return {"country": cc, "style": st, "fresh": True}

    def _empty_queue(self):
        """A new radio starts clean: nothing queued before it (another radio's songs, the
        anthems, an old queue) may play in it."""
        dj = self.autodj
        try:
            with (dj.lock if dj else threading.RLock()):
                if hasattr(self.bridge, "fresh_queue"):
                    gone = self.bridge.fresh_queue(0).get("removed", 0)
                else:
                    gone = 0
                    for _ in range(4):
                        ids = {str(i) for i in self.bridge.upcoming_ids()}
                        n = self.bridge.remove_upcoming(ids) if ids else 0
                        gone += n
                        if n <= 0:
                            break
                if dj:
                    dj.mine.clear()
                    dj._done_for.clear()
            if gone:
                say(f"🧹 Cola limpia para la radio nueva: salieron {gone} canciones de antes",
                    f"🧹 Clean queue for the new radio: {gone} earlier songs out")
        except Exception as e:  # noqa: BLE001
            log.warning("could not empty the queue for the new radio: %s", e)

    def enqueue(self, b: dict) -> dict:
        """A person's pick. The first one of a new radio always plays right away (the old
        song waiting on pause isn't part of it) and leaves the old songs out of the queue."""
        tid, first = str(b.get("id", "")), getattr(self, "fresh", False)
        res = self.bridge.enqueue_tidal(tid, "now" if first else b.get("mode", "next"), title=b.get("title", ""),
                                        artist=b.get("artist", ""), album=b.get("album", ""), art=b.get("cover") or "")
        if first:
            self.fresh = False
            if self.mode == "pear":              # Pear was paused for the new radio: make sure it plays
                try:
                    self.bridge.control("play")
                except Exception as e:  # noqa: BLE001
                    log.info("play after the first song failed: %s", e)
            if hasattr(self.bridge, "only_from"):
                try:
                    self.bridge.only_from(int(res.get("position") or 0))
                except Exception as e:  # noqa: BLE001
                    log.info("could not take the old songs out of the queue: %s", e)
        self._ask(tid)
        if self.autodj:
            self.autodj.mine.pop(tid, None)          # a person's pick, not the DJ's
        self.forget(tid)
        return res

    def control(self, action: str, value=None) -> dict | None:
        """▶ or ⏭ while a new radio waits for its first song: the first record on the deck
        starts it, never the old song left on pause."""
        if action in ("play", "toggle", "next") and getattr(self, "fresh", False) and (self.style_filter or self.country_filter):
            st = self.bridge.state()
            res = self.suggestions(st)
            if res.get("source") == "fresh" and st.get("state") != "PLAYING":
                items = self.view(res).get("items") or []     # the same first record the deck shows
                if not items:
                    raise ValueError("la radio todavía no tiene canciones: espera un momento o elige otra")
                self.enqueue(items[0])
                return {"radio": True, "title": items[0].get("title", ""), "artist": items[0].get("artist", "")}
        return self.bridge.control(action, value)

    def reset_filters(self, fresh: bool = True) -> dict:
        """Start from zero: every filter off (vibe, tone, anthems, country, style) at once, the
        music paused and nothing in the middle: the deck shows only what the style and the
        country picked next bring, waiting for a song to be chosen (a new round)."""
        if fresh:
            try:
                self.bridge.control("pause", None)
            except Exception as e:  # noqa: BLE001
                log.info("pause on reset failed: %s", e)
        self.fresh, self._fresh_at = bool(fresh), time.time()
        self.filter, self.tone_filter, self.epic_on = "all", "", False
        self.country_filter, self.style_filter = "", ""
        for k, v in (("filter", "all"), ("tone_filter", ""), ("epic", False), ("country_filter", ""), ("style_filter", "")):
            remember(self, k, v)
        self._tone_tried, self._est_tried = set(), {}
        self._filter_changed()
        self._change_mood()
        return {"filter": "all", "tone": "", "epic": False, "country": "", "style": ""}

    def set_filter(self, value: str) -> str:
        if value not in FILTERS:
            raise ValueError(f"filter must be one of {FILTERS}")
        self.filter = value
        remember(self, "filter", value)
        return value


def proxy_art(url: str) -> str:
    """Route Sonos speaker artwork (http://<lan-ip>:1400/...) through IsmaVibe
    so any browser can show it; leave other URLs untouched."""
    if url and _sonos_art_ok(url):
        return "/art?u=" + quote(url, safe="")
    return url


def _sonos_art_ok(url: str) -> bool:
    u = urlparse(url)
    if u.scheme != "http" or u.port != 1400 or not u.hostname:
        return False
    try:
        return ipaddress.ip_address(u.hostname).is_private
    except ValueError:
        return False


def make_handler(engine: Engine):
    class Handler(BaseHTTPRequestHandler):
        server_version = f"IsmaVibe/{__version__}"

        def log_message(self, fmt, *args):  # quieter console
            log.debug("%s - %s", self.address_string(), fmt % args)

        # ---------------------------------------------------------- helpers
        def _json(self, obj, code=200):
            body = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _body(self):
            n = int(self.headers.get("Content-Length") or 0)
            if not n:
                return {}
            return json.loads(self.rfile.read(n) or b"{}")

        def _static(self, rel):
            p = (STATIC / rel).resolve()
            if STATIC.resolve() not in p.parents and p != STATIC.resolve():
                return self._json({"error": "not found"}, 404)
            if not p.is_file():
                return self._json({"error": "not found"}, 404)
            data = p.read_bytes()
            if p.suffix == ".html" and is_play():    # the pages hide what this edition doesn't have
                data = data.replace(b"<html", b'<html data-edition="play"', 1)
            self.send_response(200)
            ctype = mimetypes.guess_type(str(p))[0] or "application/octet-stream"
            if p.suffix == ".webmanifest":
                ctype = "application/manifest+json"
            elif p.suffix in (".css", ".js"):    # Windows may report other types from its registry
                ctype = "text/css; charset=utf-8" if p.suffix == ".css" else "text/javascript; charset=utf-8"
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _audio_stream(self):
            """Pear's sound as raw 16-bit stereo 48 kHz PCM, for as long as the
            deck keeps listening."""
            hub = getattr(engine, "tv_audio", None)
            if not hub:
                return self._json({"error": "TV audio needs IsmaVibe and Pear on the same Windows PC"}, 404)
            q = hub.subscribe()
            try:
                self.send_response(200)
                self.send_header("Content-Type", "application/octet-stream")
                self.send_header("X-Audio-Format", f"s16le;{tv_audio.RATE};{tv_audio.CHANNELS}")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                while True:
                    try:
                        piece = q.get(timeout=1)
                    except queue.Empty:
                        piece = bytes(tv_audio.CHUNK)      # nothing yet: silence keeps the line open
                    self.wfile.write(piece)
                    self.wfile.flush()
            except OSError:
                pass   # the deck stopped listening
            finally:
                hub.unsubscribe(q)

        # ----------------------------------------------------------- routes
        def do_GET(self):
            u = urlparse(self.path)
            q = parse_qs(u.query)
            try:
                if u.path in ("/", "/index.html"):
                    return self._static("index.html")
                if u.path == "/setup":
                    return self._static("setup.html")
                if u.path == "/api/config":
                    return self._json(public_config(engine))
                if u.path == "/api/audio/stream":
                    return self._audio_stream()
                if u.path == "/api/narration":
                    want = (q.get("lang") or [""])[0]
                    which = "next" if (q.get("which") or ["now"])[0] == "next" else "now"
                    return self._json(engine.narrated(want if want in ("es", "en") else "", which))
                if u.path == "/api/narration.wav":
                    try:
                        wav = engine.narration_wav((q.get("k") or [""])[0])
                    except Exception as e:  # noqa: BLE001
                        return self._json({"error": str(e)}, 404)
                    self.send_response(200)
                    self.send_header("Content-Type", "audio/wav")
                    self.send_header("Content-Length", str(len(wav)))
                    self.send_header("Cache-Control", "max-age=3600")
                    self.end_headers()
                    self.wfile.write(wav)
                    return None
                if u.path == "/api/clip.wav":      # what the Sonos fetches for a clip
                    clip = getattr(engine, "_clip", None)
                    if not clip or (q.get("n") or [""])[0] != str(clip[0]):
                        return self._json({"error": "no such clip"}, 404)
                    self.send_response(200)
                    self.send_header("Content-Type", "audio/wav")
                    self.send_header("Content-Length", str(len(clip[1])))
                    self.end_headers()
                    self.wfile.write(clip[1])
                    return None
                if u.path == "/api/dialog":        # the narrator's AI: Ollama on this PC / Gemini
                    dc = getattr(engine, "dialog_cfg", {}) or {}
                    out = {"dialog": dc.get("narrator_dialog") or "templates", "gemini_key_set": bool(dc.get("gemini_api_key"))}
                    if not on_android():
                        out["ollama"] = engine.dialog.ollama_status(dc)
                    return self._json(out)
                if u.path == "/api/narrator":
                    k = getattr(engine, "kokoro", None)
                    return self._json(dict(k.status() if k else {"state": "unavailable"}, voice=engine.narr_cfg["voice"]))
                if u.path == "/api/notify":     # the phone's notification (see VibeDeckService.kt)
                    n = engine.notice()
                    n["art"] = proxy_art(n.get("art", ""))
                    return self._json(n)
                if u.path.startswith("/static/"):
                    return self._static(u.path[len("/static/"):])
                if u.path == "/fiesta":
                    return self._static("fiesta.html")
                if u.path == "/api/party":
                    return self._json(engine.party.status(engine.port))
                if u.path == "/api/styles":
                    fams = list(dict.fromkeys(d[1] for d in ST.DEFS))
                    return self._json({"current": getattr(engine, "style_filter", ""),
                                       "families": [[f, ST.family_label_of(f)] for f in fams],
                                       "styles": [[d[0], d[3], d[4], d[1]] for d in ST.DEFS]})
                if u.path == "/api/setup/qr.svg":
                    # a phone on the same Wi-Fi opens this device's settings at one section,
                    # to paste a long key there instead of typing it with a TV remote
                    from .console import deck_url
                    base = deck_url(engine.port)
                    if not base:
                        return self._json({"error": "no home network address"}, 404)
                    sec = "".join(c for c in (q.get("s") or ["gemini"])[0] if c.isalnum())[:20] or "gemini"
                    body = qr_svg(f"{base}setup#{sec}card").encode()
                    self.send_response(200)
                    self.send_header("Content-Type", "image/svg+xml")
                    self.send_header("Cache-Control", "no-store")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return None
                if u.path == "/api/party/qr.svg":
                    url = engine.party.url(engine.port)
                    if not url:
                        return self._json({"error": "party mode is off"}, 404)
                    body = qr_svg(url).encode()
                    self.send_response(200)
                    self.send_header("Content-Type", "image/svg+xml")
                    self.send_header("Cache-Control", "no-store")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return None
                if u.path in ("/api/party/state", "/api/party/search"):
                    if not engine.party.allowed((q.get("k") or [""])[0]):
                        return self._json({"error": "closed"}, 403)
                    if u.path.endswith("search"):
                        return self._json({"items": engine.party_search((q.get("q") or [""])[0])})
                    return self._json(engine.party_state())
                if u.path == "/api/state":
                    engine.deck_seen()
                    st = engine.bridge.state()
                    engine.note_played(st.get("tidal_id"), st)
                    st = dict(st, art=proxy_art(st.get("art", "")),
                              next=[dict(n, art=proxy_art(n.get("art", ""))) for n in st.get("next", [])],
                              autodj=engine.autodj.status() if engine.autodj else None,
                              match=engine.match_status(), filter=engine.filter, country=engine.country_filter,
                              tone=engine.tone_filter, epic=engine.epic_on, mood=engine.mood,
                              epic_job=engine.epic.status(EPIC) if engine.epic_on else {},
                              explore=engine.explore_status(),
                              fav_rev=engine.favorites.rev if getattr(engine, "favorites", None) else 0,
                              mode=engine.mode,
                              console=console.since(int((q.get("con") or ["-1"])[0] or -1)) if "con" in q else None,
                              deck_url=console.deck_url(engine.port) if "con" in q else None,
                              party=engine.party.status(),
                              tv_audio=({"listeners": engine.tv_audio.listeners(), "error": engine.tv_audio.error}
                                        if getattr(engine, "tv_audio", None) else None))
                    return self._json(st)
                if u.path == "/api/suggest":
                    st = engine.bridge.state()
                    res = engine.suggestions(st, refresh="refresh" in q)
                    return self._json(engine.view(res))
                if u.path == "/api/lyrics" and is_play():
                    return self._json({"status": "off"})
                if u.path == "/api/lyrics":
                    st = engine.bridge.state()
                    res = engine.lyrics.get(st.get("title", ""), st.get("artist", ""),
                                            st.get("album", ""), st.get("duration", 0))
                    return self._json(dict(res, title=st.get("title", ""), artist=st.get("artist", ""),
                                           key=st.get("tidal_id") or f"{st.get('artist','')}|{st.get('title','')}"))
                if u.path == "/api/artist":
                    name = (q.get("name") or [""])[0] or engine.bridge.state().get("artist", "")
                    lang = "en" if (q.get("lang") or ["es"])[0] == "en" else "es"
                    return self._json(engine.artists.get(name, lang))
                if u.path == "/api/genre":
                    st = engine.bridge.state()
                    isrc = ""
                    try:   # just this track's ISRC (cached), no need to wait for the suggestions
                        if st.get("tidal_id") and engine.tidal.enabled:
                            isrc = (engine.tidal.get_track(st["tidal_id"]) or {}).get("isrc") or ""
                    except Exception as e:  # noqa: BLE001
                        log.debug("isrc lookup failed: %s", e)
                    res = engine.genres.get(isrc, st.get("title", ""), st.get("artist", ""))
                    g = engine.genres
                    if hasattr(g, "styles_cached") and st.get("artist"):
                        sts = g.styles_cached(st.get("artist", ""))
                        if sts:     # what the artist IS, by vote of several sources
                            with g._lock:
                                src = (g._cache.get(g._fam_key(st["artist"])) or {}).get("src") or []
                            res = {"main": ST.label(sts[0]), "subs": [ST.label(k) for k in sts[1:]],
                                   "from": "vote", "src": src, "at": res.get("at")}
                        elif sts is None:
                            res = dict(res, partial=True, soon=True)    # still being looked up
                    return self._json(dict(res, key=st.get("tidal_id") or f"{st.get('artist','')}|{st.get('title','')}"))
                if u.path == "/api/queue":
                    q = engine.bridge.queue_list()
                    q["items"] = [dict(i, art=proxy_art(i.get("art", ""))) for i in q["items"]]
                    return self._json(q)
                if u.path == "/api/diag":
                    if not hasattr(engine.bridge, "diag"):
                        return self._json({"error": "only for an app on this device"}, 404)
                    return self._json(engine.bridge.diag(search=(q.get("search") or [""])[0]))
                if u.path == "/api/localart":
                    data = engine.bridge.local_art() if hasattr(engine.bridge, "local_art") else b""
                    if not data:
                        return self._json({"error": "no art"}, 404)
                    self.send_response(200)
                    self.send_header("Content-Type", "image/jpeg")
                    self.send_header("Cache-Control", "max-age=3600")
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
                    return
                if u.path == "/api/rooms":
                    return self._json({"rooms": engine.bridge.rooms(),
                                       "current": engine.bridge.room})
                if u.path == "/art":
                    url = (q.get("u") or [""])[0]
                    if not _sonos_art_ok(url):
                        return self._json({"error": "not allowed"}, 400)
                    r = requests.get(url, timeout=6)
                    self.send_response(r.status_code)
                    self.send_header("Content-Type", r.headers.get("Content-Type", "image/jpeg"))
                    self.send_header("Cache-Control", "max-age=3600")
                    self.send_header("Content-Length", str(len(r.content)))
                    self.end_headers()
                    self.wfile.write(r.content)
                    return
                if u.path == "/api/debug/tidal":
                    tid = (q.get("id") or [""])[0]
                    if not tid.isdigit() or not engine.tidal.enabled or not hasattr(engine.tidal, "_get"):
                        return self._json({"error": "need ?id=<tidal track id> and TIDAL configured"}, 400)
                    return self._json(engine.tidal._get(f"/tracks/{tid}", {}))
                if u.path == "/api/autodj":
                    return self._json(engine.autodj.status())
                if u.path == "/api/favorites":
                    return self._json({"items": engine.favorites.list(), "rev": engine.favorites.rev})
                if u.path == "/api/beat":       # active-user count, once a day (see heartbeat.py)
                    hb = getattr(engine, "heartbeat", None)
                    return self._json(hb.due() if hb else {"due": False})
                if u.path == "/api/testers":    # founding testers, for About
                    return self._json({"testers": testers.credits()})
                if u.path == "/api/health":
                    hb = getattr(engine, "heartbeat", None)
                    return self._json({"ok": True, "version": __version__,
                                       "install": hb.install_id if hb else "", "mode": engine.mode,
                                       "edition": edition()})
                return self._json({"error": "not found"}, 404)
            except Exception as e:  # noqa: BLE001
                log.warning("GET %s failed: %s", u.path, e)
                return self._json({"error": str(e)}, 503)

        def do_POST(self):
            u = urlparse(self.path)
            try:
                if u.path == "/api/clip" and (self.headers.get("Content-Type") or "").startswith("audio/"):
                    # the phone's own voice, recorded to a WAV, to play on the Sonos
                    n = int(self.headers.get("Content-Length") or 0)
                    if not 44 < n <= 8_000_000:
                        raise ValueError("send a WAV of up to 8 MB")
                    return self._json(engine.play_clip(self.rfile.read(n)))
                b = self._body()
                if u.path == "/api/control":
                    res = engine.control(b.get("action", ""), b.get("value"))
                    return self._json(dict(res or {}, ok=True))
                if u.path == "/api/favorites":
                    act = b.get("action")
                    if act == "add":
                        t = dict(b.get("track") or {})
                        if not t.get("id") and t.get("title"):
                            # playing from the speaker without a catalog match: find it, so it can be played again
                            hit = None
                            cat = getattr(engine, "tidal", None)
                            if cat is not None and getattr(cat, "enabled", True) and hasattr(cat, "search_track"):
                                hit = cat.search_track(t.get("artist", ""), t.get("title", ""))
                            if not hit or not hit.get("id"):
                                raise ValueError("no la encontré en el catálogo para poder volver a ponerla")
                            t["id"] = str(hit["id"])
                            t["cover"] = t.get("cover") or hit.get("cover") or ""
                        engine.favorites.add(t)
                        return self._json({"ids": engine.favorites.ids(), "rev": engine.favorites.rev, "id": t.get("id", "")})
                    elif act == "remove":
                        engine.favorites.remove(b.get("id", ""))
                    else:
                        raise ValueError("action must be add or remove")
                    return self._json({"ids": engine.favorites.ids(), "rev": engine.favorites.rev})
                if u.path == "/api/enqueue":
                    return self._json(engine.enqueue(b))
                if u.path == "/api/party":           # the host: {"on": true|false}
                    return self._json(engine.party.start() if b.get("on") else engine.party.stop())
                if u.path == "/api/party/request":   # a guest asks for a song
                    if not engine.party.allowed(str(b.get("k", ""))):
                        return self._json({"ok": False, "error": "closed"}, 403)
                    return self._json(engine.party_request(self.client_address[0], b))
                if u.path == "/api/queue":           # {"action": "fresh"}: start a new queue
                    if b.get("action") != "fresh":
                        raise ValueError("action must be fresh")
                    return self._json(engine.fresh_queue(keep_if_playing=0))
                if u.path == "/api/autodj":
                    engine.autodj.set_mode(str(b.get("mode", "")))
                    return self._json(engine.autodj.status())
                if u.path == "/api/match":
                    return self._json(engine.set_match(bool(b.get("on"))))
                if u.path == "/api/country":
                    return self._json({"country": engine.set_country(str(b.get("country") or ""))})
                if u.path == "/api/style":
                    return self._json({"style": engine.set_style(str(b.get("style") or ""))})
                if u.path == "/api/tone":
                    return self._json({"tone": engine.set_tone(str(b.get("tone") or ""))})
                if u.path == "/api/epic":
                    return self._json({"epic": engine.set_epic(b.get("on") is True)})
                if u.path == "/api/reset":
                    return self._json(engine.reset_filters(b.get("fresh") is not False))
                if u.path == "/api/newradio":
                    return self._json(engine.new_radio(str(b.get("country") or ""), str(b.get("style") or "")))
                if u.path == "/api/filter":
                    return self._json({"filter": engine.set_filter(str(b.get("filter", "")))})
                if u.path == "/api/android":
                    act = b.get("action")
                    if not hasattr(engine.bridge, "open_access"):
                        raise ValueError("IsmaVibe is not playing through an app on this device")
                    if act == "access":
                        engine.bridge.open_access()
                    elif act in ("tidal", "app"):
                        engine.bridge.open_app()
                    else:
                        raise ValueError("action must be access or app")
                    return self._json({"ok": True})
                if u.path == "/api/dialog":         # {"action": "pull"} the Ollama model, {"action": "test"} a line
                    act = b.get("action")
                    if act == "pull":
                        if on_android():
                            raise ValueError("Ollama runs on a PC")
                        return self._json(engine.dialog.ollama_pull(engine.dialog_cfg))
                    if act == "test":
                        engine._narr = {}
                        engine.dialog._cache.clear()
                        engine.dialog.last_error = ""
                        n = engine.narration(engine.narr_cfg.get("lang", "en"))
                        return self._json({"text": n.get("text", ""), "by": n.get("by", "template"),
                                           "why": engine.dialog.last_error})
                    raise ValueError("action must be pull or test")
                if u.path == "/api/narrator":       # {"action": "prepare"}: install + download Kokoro
                    k = getattr(engine, "kokoro", None)
                    if not k:
                        raise ValueError("Kokoro only runs on a PC")
                    return self._json(k.prepare())
                if u.path == "/api/clip":          # {"k": ...}: the narrator's Kokoro audio, on the Sonos
                    return self._json(engine.play_clip(engine.narration_wav(str(b.get("k", "")))))
                if u.path == "/api/duck":
                    return self._json(engine.duck(bool(b.get("on"))))
                if u.path == "/api/room":
                    engine.bridge.set_room(b.get("name", ""))
                    remember_room(engine, b.get("name", ""))
                    return self._json({"ok": True})
                if u.path == "/api/config":
                    return self._json(save_config(engine, b))
                return self._json({"error": "not found"}, 404)
            except Exception as e:  # noqa: BLE001
                log.warning("POST %s failed: %s", u.path, e)
                return self._json({"ok": False, "error": str(e)}, 400)

    return Handler


EDITABLE = ("player", "room", "speaker_ip", "tidal_client_id", "tidal_client_secret",
            "country", "pear_host", "pear_port", "language",
            "narrator_voice", "narrator_voice_es", "narrator_voice_en", "narrator_lang", "narrator_level",
            "narrator_dialog", "ollama_model", "gemini_api_key", "gemini_model",
            "lastfm_api_key", "getsongbpm_api_key", "demo", "auto_match", "bpm_range")
SECRETS = ("tidal_client_secret", "lastfm_api_key", "getsongbpm_api_key", "gemini_api_key")


BPM_RANGES = ("off", "78-156", "90-180")
BPM_RANGE_DEFAULT = "off"   # how the deck *shows* BPM; the vibe math always allows half/double time


def on_android() -> bool:
    """True inside the Android app (Chaquopy), where TIDAL or YouTube Music can be driven."""
    try:
        import java  # noqa: F401
        return True
    except ImportError:
        return False


def public_config(engine) -> dict:
    """Config for the setup page. Secrets are never sent back, only
    whether they are set."""
    cfg = getattr(engine, "cfg", {}) or {}
    out = {k: cfg.get(k, "") for k in EDITABLE if k not in SECRETS}
    for k in SECRETS:
        out[k + "_set"] = bool(cfg.get(k))
    out["demo"] = bool(getattr(engine, "demo", False))
    out["auto_match"] = bool(getattr(engine, "auto_match", True))
    mode = getattr(engine, "mode", None) or player_mode(cfg)
    tidal_keys = bool(cfg.get("tidal_client_id") and cfg.get("tidal_client_secret"))
    out["configured"] = out["demo"] or (tidal_keys if mode in ("sonos", "tidal") else True)
    out["tidal_keys"] = tidal_keys
    # how the deck shows BPM: TIDAL gives ISRCs (tempos arrive right), YouTube Music
    # songs are found by name (more doubled/halved tempos), so its default is a range
    out["bpm_range"] = cfg.get("bpm_range") or ("78-156" if mode in ("ytmusic", "pear") else BPM_RANGE_DEFAULT)
    out["bpm_range_set"] = bool(cfg.get("bpm_range"))
    out["version"] = __version__
    out["player"] = mode
    out["mode_chosen"] = mode_chosen(cfg) or out["demo"]
    out["android"] = on_android()   # this server runs inside the Android app
    out["modes"] = list(players()) if out["android"] else ["sonos", "pear"]
    out["edition"] = edition()
    out["tv_audio"] = bool(getattr(engine, "tv_audio", None))
    k = getattr(engine, "kokoro", None)
    out["narrator"] = {"voice": cfg.get("narrator_voice") or "kokoro", "kokoro": k.status()["state"] if k else "unavailable",
                       "lang": "es" if cfg.get("narrator_lang") == "es" else "en", "level": narr_level(cfg),
                       "es": cfg.get("narrator_voice_es") or "", "en": cfg.get("narrator_voice_en") or "",
                       "dialog": cfg.get("narrator_dialog") or "templates"}
    out["pear_port"] = cfg.get("pear_port") or 26538
    out["pear_host"] = cfg.get("pear_host") or "127.0.0.1"
    return out


def save_config(engine, body: dict) -> dict:
    cfg = dict(getattr(engine, "cfg", {}) or {})
    for k in EDITABLE:
        if k not in body:
            continue
        v = body[k]
        if k in SECRETS and (v is None or v == ""):
            continue  # empty secret field = keep the current one
        if k == "bpm_range" and v not in BPM_RANGES:
            continue
        if k == "player" and v not in players():
            continue
        if k == "narrator_voice" and v not in ("system", "kokoro"):
            continue
        if k == "narrator_dialog" and v not in ("templates", "ollama", "gemini"):
            raise ValueError("narrator_dialog must be templates, ollama or gemini")
        if k == "narrator_level" and v not in NARR_LEVELS:
            raise ValueError("narrator_level must be same, louder or loudest")
        if k == "narrator_lang" and v not in ("es", "en"):
            continue
        cfg[k] = v.strip() if isinstance(v, str) else v
    path = getattr(engine, "cfg_path", None)
    if path:
        Path(path).write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    engine.apply_config(cfg)
    return dict(public_config(engine), ok=True)


FILTERS = ("all", "keep", "up", "down")


def remember(engine, key: str, value):
    """Keep a choice made in the deck for the next start (no rebuild)."""
    cfg = getattr(engine, "cfg", None)
    if cfg is None or cfg.get(key) == value:
        return
    cfg[key] = value
    path = getattr(engine, "cfg_path", None)
    if path:
        try:
            Path(path).write_text(json.dumps(cfg, indent=2), encoding="utf-8")
        except OSError as e:
            log.warning("could not save %s: %s", key, e)


def remember_room(engine, name: str):
    """Keep the zone picked in the deck for the next start (no rebuild)."""
    cfg = getattr(engine, "cfg", None)
    if cfg is None or cfg.get("room") == name:
        return
    cfg["room"] = name
    path = getattr(engine, "cfg_path", None)
    if path:
        try:
            Path(path).write_text(json.dumps(cfg, indent=2), encoding="utf-8")
        except OSError as e:
            log.warning("could not save the zone: %s", e)


def load_config(path: Path) -> dict:
    cfg = {"host": "0.0.0.0", "port": 5000, "room": "", "speaker_ip": "",
           "tidal_client_id": "", "tidal_client_secret": "", "country": "CO",
           "pear_host": "127.0.0.1", "pear_port": 26538, "language": "es",
           "lastfm_api_key": "", "getsongbpm_api_key": "", "suggestions": 8,
           "autodj": "always", "autodj_lead_seconds": 25, "demo": False}
    if path.is_file():
        cfg.update(json.loads(path.read_text(encoding="utf-8")))
    for k in list(cfg):
        env = os.environ.get("VIBEDECK_" + k.upper())
        if env:
            cfg[k] = env
    return cfg


def build(cfg: dict, demo: bool = False, cfg_path: Path | None = None):
    """Create the engine, Auto-DJ and HTTP server (not started)."""
    console.install()
    engine = Engine(None, None, LastFm(""), int(cfg.get("suggestions", 8)))
    engine.cfg_path = str(cfg_path) if cfg_path else None
    engine.apply_config(cfg, force_demo=demo)
    mode = str(cfg.get("autodj", "always"))
    if mode == "end" and not cfg.get("autodj_set"):
        mode = cfg["autodj"] = "always"      # "end" was the old default, saved by itself: nobody chose it
    engine.autodj = AutoDJ(engine, mode, int(cfg.get("autodj_lead_seconds", 25)))
    engine.autodj.start()
    srv = ThreadingHTTPServer((cfg["host"], int(cfg["port"])), make_handler(engine))
    srv.daemon_threads = True
    return engine, srv


def run(cfg: dict, demo: bool = False, cfg_path: Path | None = None):
    engine, srv = build(cfg, demo, cfg_path)
    url = f"http://localhost:{cfg['port']}"
    print(f"\n  IsmaVibe {__version__}{' (DEMO)' if engine.demo else ''} running")
    print(f"  On this device: {url}")
    try:
        import socket
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        print(f"  From the tablet: http://{s.getsockname()[0]}:{cfg['port']}")
        s.close()
    except OSError:
        pass
    print(f"  Auto-DJ: {engine.autodj.mode}")
    print(f"  Music plays on: {engine.mode}")
    from . import discovery
    if discovery.start(int(cfg["port"])):
        print("  TV app: finds this PC by itself on your Wi-Fi")
    print("  Ctrl+C to stop\n")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
