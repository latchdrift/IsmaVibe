"""Auto-DJ: keeps the party going by queueing the best vibe match.

Modes
  off     - only suggests, never queues by itself
  end     - (default) waits until the Sonos queue is about to run out,
            then adds the best match, so your own queue is respected
  always  - near the end of every song, puts the best match right after
            it, unless someone (a person or another IsmaVibe) already
            queued something during this song: people go first

Runs in the server, not in the browser, so it keeps working when the
tablet screen turns off.
"""

from __future__ import annotations

import logging
import threading
import time

log = logging.getLogger("vibedeck.autodj")
from .console import say, dj_chose  # noqa: F401
from .regions import REGIONS, within

MODES = ("off", "end", "always")


def _first_name(a) -> str:
    import re
    return re.split(r"\s*(?:,|&| feat\.? | ft\.? | x | y )\s*", (a or "").strip().lower())[0]


class AutoDJ:
    def __init__(self, engine, mode: str = "end", lead_seconds: int = 25,
                 interval: float = 3.0):
        self.engine = engine
        self.mode = mode if mode in MODES else "end"
        self.lead = int(lead_seconds)
        self.interval = interval
        self.last: dict | None = None      # last track Auto-DJ queued (for the UI)
        self.last_error = ""
        self._done_for: set[str] = set()   # track keys we already acted on
        self._recent_artists: list[str] = []
        self._snap_key = None              # song the queue snapshot belongs to
        self._snap: list[str] = []         # upcoming queue when that song started
        self.skipped_for_people = 0
        self.mine: dict[str, dict] = {}    # songs the Auto-DJ itself queued: a change of mood may take them back
        self.lock = threading.RLock()      # choosing + queueing is one step (the mood change does it too)
        self._stop = threading.Event()
        self._thread = None

    # ------------------------------------------------------------ control
    def set_mode(self, mode: str):
        if mode not in MODES:
            raise ValueError(f"mode must be one of {MODES}")
        self.mode = mode
        log.info("Auto-DJ mode: %s", mode)

    def status(self) -> dict:
        return {"mode": self.mode, "last": self.last, "error": self.last_error,
                "lead_seconds": self.lead}

    def start(self):
        self._thread = threading.Thread(target=self._loop, name="autodj", daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()

    # --------------------------------------------------------------- loop
    def _loop(self):
        while not self._stop.wait(self.interval):
            if self.mode == "off":
                continue
            try:
                self.tick()
            except Exception as e:  # noqa: BLE001
                self.last_error = str(e)
                log.warning("Auto-DJ tick failed: %s", e)

    @staticmethod
    def _key(st: dict) -> str:
        return st.get("tidal_id") or f"{st.get('artist','')}|{st.get('title','')}|{st.get('queue_pos')}"

    def tick(self):
        st = self.engine.bridge.state()
        if not st.get("title") or not st.get("from_queue"):
            return  # nothing playing, or Sonos is not using its queue
        playing = st.get("state") == "PLAYING"
        dur, pos = st.get("duration") or 0, st.get("position") or 0
        if not playing or not dur:
            return
        key = self._key(st)
        if key != self._snap_key:          # new song: remember what was queued
            self._snap_key = key
            try:
                self._snap = self.engine.bridge.upcoming_ids()
            except Exception as e:  # noqa: BLE001
                log.debug("queue snapshot failed: %s", e)
                self._snap = []
            self._swept = 0.0
        sweep = getattr(self.engine, "sweep_queue", None)
        if sweep and time.monotonic() - getattr(self, "_swept", 0.0) > 15:
            self._swept = time.monotonic()
            try:
                sweep()
            except Exception as e:  # noqa: BLE001
                log.debug("queue sweep failed: %s", e)
        remaining = dur - pos
        if remaining > self.lead:
            return
        if key in self._done_for:
            return
        try:  # read the queue again right before acting
            upcoming = self.engine.bridge.upcoming_ids()
        except Exception:  # noqa: BLE001
            upcoming = None
        queue_ends_here = not upcoming if upcoming is not None else not st.get("next")
        if self.mode == "end" and not queue_ends_here:
            return
        if self.mode == "always" and upcoming is not None:
            before = set(self._snap)
            if any(u not in before for u in upcoming):
                # someone queued during this song: let their pick play first
                self._done_for.add(key)
                self.skipped_for_people += 1
                log.info("Auto-DJ: someone already queued during this song, skipping")
                return

        with self.lock:
            if key not in self._done_for:      # a change of mood may have queued one meanwhile
                self._queue_pick(st, key)

    def claim(self, pick: dict):
        """Remember that this one is the Auto-DJ's, not a person's, and the filters it was
        picked with: when they change, it may leave the queue."""
        e = self.engine
        self.mine[str(pick["id"])] = dict(pick, dj_style=getattr(e, "style_filter", ""),
                                          dj_epic=bool(getattr(e, "epic_on", False)))
        while len(self.mine) > 60:
            self.mine.pop(next(iter(self.mine)))

    def _queue_pick(self, st: dict, key: str):
        pick = self._pick(st)
        self._done_for.add(key)
        if len(self._done_for) > 500:
            self._done_for = set(list(self._done_for)[-200:])
        if not pick:
            if not self.last_error:
                self.last_error = "Auto-DJ: no suggestion available for this song"
            return

        self.put(pick, "next" if self.mode == "always" else "end")
        log.debug("Auto-DJ (%s) queued: %s - %s", self.mode, pick.get("artist"), pick.get("title"))
        where = ("justo después de esta", "right after this one") if self.mode == "always" else ("al final de la cola", "at the end of the queue")
        dj_chose(pick, where[0], where[1])

    def put(self, pick: dict, mode: str):
        self.engine.bridge.enqueue_tidal(
            pick["id"], mode, title=pick.get("title", ""), artist=pick.get("artist", ""),
            album=pick.get("album", ""), art=pick.get("cover") or "")
        self.claim(pick)
        self.engine.forget(pick["id"])
        self._recent_artists = ([pick.get("artist", "").lower()] + self._recent_artists)[:3]
        self.last = {"left": getattr(self, "_left_cc", ""), "country": pick.get("country") or "",
                     "id": pick["id"], "title": pick.get("title"), "artist": pick.get("artist"),
                     "cover": pick.get("cover"), "match": pick.get("match"),
                     "mode": self.mode, "at": int(time.time())}
        self.last_error = ""

    def _pick(self, st: dict) -> dict | None:
        res = self.engine.suggestions(st)
        try:  # suggestions may be cached from before something was queued
            in_queue = set(self.engine.bridge.queue_ids())
        except Exception:  # noqa: BLE001
            in_queue = set()
        seen, items = set(), []
        for i in list(res.get("items") or []) + list(res.get("_pool") or []):
            if i.get("id") and i["id"] not in in_queue and i["id"] not in seen:
                seen.add(i["id"])
                items.append(i)
        self.last_error = ""
        every = list(items)             # before any filter: the style can still win over them
        # strict filters (a tone, only anthems): what doesn't fit is never queued,
        # not even as a last resort; the deck shows why if nothing is left
        tone = getattr(self.engine, "tone_filter", "")
        if getattr(self.engine, "epic_on", False):
            items = [i for i in self.engine.in_tone(self.engine.epic_items(res))
                     if i.get("id") and i["id"] not in in_queue]
            pick = self._choose(st, res, items)
            if not pick:
                self.last_error = "Auto-DJ: no anthem fits these filters yet"
            return pick
        if tone:
            items = self.engine.in_tone(items)
            if not items:
                items = [i for i in self.engine.tone_reserve(res.get("current") or {}) if i["id"] not in in_queue]
            if not items:
                self.last_error = "Auto-DJ: no song with that tone for this one"
        cc = getattr(self.engine, "country_filter", "")
        self._left_cc = ""
        if cc:
            # a country is picked: its artists first. If none of them fits (or
            # the radio has none), the party goes on with the rest.
            mine = [i for i in items if within(i.get("country"), cc)]
            explore = getattr(self.engine, "explore_items", None)
            if explore:   # the country's own music, found by "explore a country"
                have = {i.get("id") for i in mine}
                found = explore(res)
                if tone:
                    found = self.engine.in_tone(found)
                mine += [i for i in found if i.get("id") and i["id"] not in in_queue and i["id"] not in have]
            if (res.get("current") or {}).get("family"):
                # the style first, then the country: only that country's songs of this style
                # (or close); a song of another or unknown style never plays for the flag
                mine = [i for i in mine if (i.get("gfit") or 0) >= 0.7]
            pick = self._choose(st, res, mine)
            if pick:
                return pick
            # nothing from that country at all: the music goes on, but only in the same style
            items = [i for i in items if (i.get("gfit") or 0) >= 0.7] or \
                ([] if (res.get("current") or {}).get("family") else items)
            if items:
                self._left_cc = cc       # the deck says it clearly: the music left the country to go on
                if cc in REGIONS:
                    say("🌎 Nada más de esa región con este estilo: para que la música siga, el Auto-DJ sale de ella",
                        "🌎 Nothing more from that region in this style: to keep the music going, Auto-DJ leaves it")
                else:
                    say("🌎 Nada más de ese país con este estilo: para que la música siga, el Auto-DJ pasa a otro país",
                        "🌎 Nothing more from that country in this style: to keep the music going, Auto-DJ moves to another country")
            self.last_error = "" if items else self.last_error
        if not items:
            return None
        pick = self._choose(st, res, items)
        return self._style_wins(st, res, pick, every) if pick else None

    def _checked(self, res: dict, cands: list, most: int = 4) -> list:
        """Songs of unknown style, looked up now (a few, best first) and kept only if they fit
        the playing style: Auto-DJ has time, it picks before the song ends."""
        check = getattr(self.engine, "verify_style", None)
        if not check or not cands:
            return []
        out = []
        for i in sorted(cands, key=lambda i: -(i.get("match") or 0))[:most]:
            try:
                f = check(i, res.get("current") or {})
            except Exception:  # noqa: BLE001
                f = None
            if f is not None and f >= 0.7:
                out.append(dict(i, gfit=f))
        return out

    def _style_wins(self, st: dict, res: dict, pick: dict, items: list) -> dict:
        """A filter (a country…) chose a song of another (or unknown) style while
        songs of the playing song's style are waiting: the style wins."""
        if (pick.get("gfit") or 0) >= 0.7 or not (res.get("current") or {}).get("family"):
            return pick
        better = self._choose(st, res, [i for i in items if (i.get("gfit") or 0) >= 0.7])
        return better or pick

    def _choose(self, st: dict, res: dict, items: list) -> dict | None:
        if not items:
            return None
        avoid = {st.get("artist", "").lower(), *self._recent_artists}

        def ok(i):
            return i.get("artist", "").lower() not in avoid

        def same(i):
            return i.get("energy") in ("same", None)

        keep_genre = getattr(self.engine, "filter", "all") == "keep" and \
            bool((res.get("current") or {}).get("family"))
        if keep_genre:
            # "Mantener": never jump to another kind of music. Same family or a
            # neighbour first, then songs whose genre isn't known yet, and only
            # as a last resort the same artist again (same genre for sure).
            fits = [i for i in items if (i.get("gfit") or 0) >= 0.7]
            cur_a = _first_name((res.get("current") or {}).get("artist"))
            own = [i for i in items if i.get("gfit") is None and _first_name(i.get("artist")) == cur_a]
            # a song of unknown style is never picked in "Keep": only the playing artist's own
            pools = ([i for i in fits if ok(i) and same(i)], [i for i in fits if ok(i)],
                     [i for i in fits if same(i)], fits, own,
                     # the song's own radio whose style isn't known yet: only once it's checked to fit
                     self._checked(res, [i for i in items if i.get("gfit") is None and not i.get("explored") and ok(i)]))
        elif (res.get("current") or {}).get("family"):
            # the playing song's style comes first, always: same style, then a
            # neighbour, then unknown; another style only when nothing else is left
            exact = [i for i in items if (i.get("gfit") or 0) >= 0.85]
            near = [i for i in items if 0.7 <= (i.get("gfit") or 0) < 0.85]
            unknown = [i for i in items if i.get("gfit") is None and not i.get("explored")]
            # another style never plays (folk metal → folk is a different world); a song whose style
            # isn't known yet is looked up first and only plays if it fits
            pools = ([i for i in exact if ok(i) and same(i)], [i for i in exact if ok(i)],
                     [i for i in near if ok(i) and same(i)], [i for i in near if ok(i)],
                     exact, near, self._checked(res, [i for i in unknown if ok(i)] or unknown))
        else:
            # prefer same energy, then anything, always skipping repeated artists
            pools = ([i for i in items if ok(i) and same(i)], [i for i in items if ok(i)], items)
        # every third pick, a song from the world of this style (another country, another band)
        self._nth = getattr(self, "_nth", 0) + 1
        if self._nth % 3 == 0 and (res.get("current") or {}).get("family"):
            w = [i for i in items if i.get("world") and (i.get("gfit") or 0) >= 0.7 and ok(i)]
            if w:
                return max(w, key=lambda i: (i.get("match") or 0))
        for pool in pools:
            if pool:
                return max(pool, key=lambda i: (i.get("gfit") or 0, i.get("match") or 0) if keep_genre
                           else (i.get("match") or 0))
        if keep_genre:
            self.last_error = "Auto-DJ: nothing in the same kind of music for this song"
        return None
