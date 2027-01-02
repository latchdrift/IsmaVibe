"""Talks to the Sonos system on the local network through SoCo.

Reads what is playing and the queue, sends transport commands, and
adds TIDAL tracks to the Sonos queue.

Adding a TIDAL track uses the same URI format the Sonos app itself
puts in the queue (x-sonos-http:track%2f<ID>.flac?sid=174...). That
format is not part of a public Sonos API: IsmaVibe copies it from a
TIDAL track already in your queue, so it keeps your own account
values. If Sonos changes it, reading still works and only queueing
fails.
"""

from __future__ import annotations

import logging
import re
import threading
import time
from xml.sax.saxutils import escape

import soco
from soco.discovery import scan_network

log = logging.getLogger("vibedeck.sonos")

TIDAL_SID = "174"
TIDAL_DESC_FALLBACK = "SA_RINCON44551_X_#Svc44551-0-Token"
_TIDAL_ID_RE = re.compile(r"track(?:%2[fF]|/)(\d+)")


def hms_to_s(v: str | None) -> int:
    if not v or v in ("NOT_IMPLEMENTED",):
        return 0
    try:
        parts = [int(float(p)) for p in v.split(":")]
    except ValueError:
        return 0
    s = 0
    for p in parts:
        s = s * 60 + p
    return s


def tidal_id_from_uri(uri: str | None) -> str | None:
    if not uri or f"sid={TIDAL_SID}" not in uri:
        return None
    m = _TIDAL_ID_RE.search(uri)
    return m.group(1) if m else None


class SonosBridge:
    def __init__(self, room: str = "", speaker_ip: str = "", tpl: tuple | None = None, on_tpl=None):
        self.room = room or ""
        self.speaker_ip = speaker_ip or ""
        self._zone = None
        self._lock = threading.Lock()
        self._last_discover = 0.0
        # how a TIDAL song looks in the queue (copied from one), kept so IsmaVibe
        # can still add songs after it started a new, empty queue
        self._tpl = tuple(tpl) if tpl and len(tpl) == 2 and "{ID}" in str(tpl[0]) else None
        self._on_tpl = on_tpl

    # ------------------------------------------------------------ discovery
    def _all_zones(self):
        zones = None
        if self.speaker_ip:
            try:
                z = soco.SoCo(self.speaker_ip)
                zones = z.all_zones
            except Exception as e:  # noqa: BLE001
                log.warning("speaker_ip %s not reachable: %s", self.speaker_ip, e)
        if not zones:
            zones = soco.discover(timeout=3) or set()
        if not zones:
            # multicast is often blocked on Android/Termux: scan the subnet
            zones = set(scan_network(multi_household=True) or [])
        return zones

    def zone(self):
        with self._lock:
            if self._zone is not None:
                return self._zone
            # another request may have just failed to find speakers: wait a
            # moment instead of failing, then try discovery again
            wait = 2 - (time.time() - self._last_discover)
            if wait > 0:
                time.sleep(wait)
            self._last_discover = time.time()
            zones = self._all_zones()
            if not zones:
                raise RuntimeError("No Sonos speaker found on this network")
            chosen = None
            if self.room:
                chosen = next((z for z in zones if z.player_name.lower() == self.room.lower()), None)
            if chosen is None:
                # prefer a coordinator that is playing something
                coords = [z for z in zones if z.is_coordinator]
                for z in coords:
                    try:
                        if z.get_current_transport_info()["current_transport_state"] == "PLAYING":
                            chosen = z
                            break
                    except Exception:  # noqa: BLE001
                        pass
                chosen = chosen or (coords[0] if coords else next(iter(zones)))
            self._zone = chosen
            self.room = chosen.player_name
            log.info("Using Sonos room '%s' (%s)", chosen.player_name, chosen.ip_address)
            return chosen

    def reset(self):
        with self._lock:
            self._zone = None

    def coordinator(self):
        z = self.zone()
        try:
            return z.group.coordinator if z.group else z
        except Exception:  # noqa: BLE001
            self.reset()
            raise

    def rooms(self) -> list[dict]:
        out = []
        z = self.zone()
        for g in z.all_groups:
            names = sorted(m.player_name for m in g.members if m.is_visible)
            if names:
                out.append({"name": g.coordinator.player_name,
                            "label": " + ".join(names)})
        return sorted(out, key=lambda r: r["label"])

    def set_room(self, name: str):
        with self._lock:
            self.room = name
            self._zone = None
            self._last_discover = 0.0

    # --------------------------------------------------------------- state
    def state(self, queue_preview: int = 5) -> dict:
        """Current playback state. Retries once with fresh discovery if the
        speaker does not answer (e.g. during a track change or regrouping)."""
        try:
            return self._state(queue_preview)
        except Exception as e:  # noqa: BLE001
            log.info("Sonos read failed (%s), retrying with fresh discovery", e)
            self.reset()
            return self._state(queue_preview)

    def _state(self, queue_preview: int = 5) -> dict:
        c = self.coordinator()
        t = c.get_current_track_info()
        transport = c.get_current_transport_info().get("current_transport_state", "")
        media_uri = (c.get_current_media_info() or {}).get("uri", "") or ""
        from_queue = media_uri.startswith("x-rincon-queue:") or (
            not media_uri and str(t.get("playlist_position", "0")) not in ("0", ""))
        pos = int(t.get("playlist_position") or 0)

        nxt = []
        if from_queue and queue_preview:
            try:
                q = c.get_queue(start=pos, max_items=queue_preview, full_album_art_uri=True)
                for it in q:
                    nxt.append({
                        "title": getattr(it, "title", ""),
                        "artist": getattr(it, "creator", ""),
                        "art": getattr(it, "album_art_uri", "") or "",
                    })
            except Exception as e:  # noqa: BLE001
                log.debug("queue preview failed: %s", e)

        left = None
        if from_queue:
            try:
                left = max(0, int(c.queue_size) - pos)
            except Exception as e:  # noqa: BLE001
                log.debug("queue size unavailable: %s", e)

        try:
            vol = c.group.volume if c.group else c.volume
        except Exception:  # noqa: BLE001
            vol = c.volume

        return {
            "room": c.player_name,
            "state": transport,
            "title": t.get("title", ""),
            "artist": t.get("artist", ""),
            "album": t.get("album", ""),
            "art": t.get("album_art", ""),
            "position": hms_to_s(t.get("position")),
            "duration": hms_to_s(t.get("duration")),
            "uri": t.get("uri", ""),
            "tidal_id": tidal_id_from_uri(t.get("uri")),
            "from_queue": bool(from_queue),
            "queue_pos": pos,
            "next": nxt,
            "queue_left": left,
            "volume": vol,
            "speaker_ip": c.ip_address,
        }

    def queue_list(self, max_items: int = 300) -> dict:
        """The whole Sonos queue (for the queue panel): position (1-based),
        title, artist, art, duration (s) and TIDAL id of every track."""
        c = self.coordinator()
        st = self.state(queue_preview=0)
        items, start = [], 0
        while start < max_items:
            q = c.get_queue(start=start, max_items=100, full_album_art_uri=True)
            for i, it in enumerate(q):
                res = (getattr(it, "resources", None) or [None])[0]
                items.append({
                    "n": start + i + 1,
                    "title": getattr(it, "title", ""),
                    "artist": getattr(it, "creator", ""),
                    "art": getattr(it, "album_art_uri", "") or "",
                    "duration": hms_to_s(getattr(res, "duration", None) if res else None),
                    "tidal_id": tidal_id_from_uri(getattr(res, "uri", "") if res else ""),
                })
            if len(q) < 100:
                break
            start += 100
        return {"from_queue": st["from_queue"], "current": st["queue_pos"],
                "position": st["position"], "duration": st["duration"], "items": items}

    def upcoming_ids(self) -> list[str]:
        """TIDAL ids (or titles) queued after the current song, in order."""
        q = self.queue_list()
        cur = q["current"] or 0
        return [i["tidal_id"] or i["title"] for i in q["items"] if i["n"] > cur]

    def queue_ids(self, max_items: int = 1000) -> set[str]:
        """TIDAL ids of every track in the Sonos queue (played or upcoming)."""
        c = self.coordinator()
        ids: set[str] = set()
        start = 0
        while start < max_items:
            q = c.get_queue(start=start, max_items=100)
            for it in q:
                res = (getattr(it, "resources", None) or [None])[0]
                tid = tidal_id_from_uri(getattr(res, "uri", "") if res else "")
                if tid:
                    ids.add(tid)
            if len(q) < 100:
                break
            start += 100
        return ids

    # ------------------------------------------------------------ controls
    def control(self, action: str, value=None):
        c = self.coordinator()
        if action == "play":
            c.play()
        elif action == "pause":
            c.pause()
        elif action == "toggle":
            st = c.get_current_transport_info().get("current_transport_state")
            c.pause() if st == "PLAYING" else c.play()
        elif action == "next":
            c.next()
        elif action == "previous":
            c.previous()
        elif action == "seek":
            s = max(0, int(float(value)))
            c.seek(f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}")
        elif action == "volume":
            v = max(0, min(100, int(value)))
            if c.group and len(c.group.members) > 1:
                c.group.volume = v
            else:
                c.volume = v
        else:
            raise ValueError(f"unknown action {action}")

    # ------------------------------------------------------------- queueing
    def _tidal_template(self, c) -> tuple[str, str]:
        """Return (uri_template_with_{ID}, desc) copied from a TIDAL item."""
        t = c.get_current_track_info()
        uri = t.get("uri") or ""
        desc = None
        if tidal_id_from_uri(uri):
            m = re.search(r"<desc[^>]*>([^<]+)</desc>", t.get("metadata") or "")
            if m:
                desc = m.group(1)
        else:
            uri = ""
        if not uri or not desc:
            try:
                for it in c.get_queue(max_items=200):
                    res = (getattr(it, "resources", None) or [None])[0]
                    ruri = getattr(res, "uri", "") if res else ""
                    if tidal_id_from_uri(ruri):
                        uri = uri or ruri
                        d = getattr(it, "desc", None)
                        if d and d != "RINCON_AssociatedZPUDN":
                            desc = desc or d
                        if uri and desc:
                            break
            except Exception as e:  # noqa: BLE001
                log.debug("queue scan failed: %s", e)
        if not uri:
            if self._tpl:
                return self._tpl
            raise RuntimeError(
                "No TIDAL track found in the Sonos queue to copy the format from. "
                "Play any TIDAL song from the Sonos app first.")
        tpl = _TIDAL_ID_RE.sub(lambda m: m.group(0).replace(m.group(1), "{ID}"), uri, count=1)
        got = (tpl, desc or (self._tpl[1] if self._tpl else TIDAL_DESC_FALLBACK))
        if got != self._tpl:
            self._tpl = got
            if self._on_tpl:
                try:
                    self._on_tpl(got)
                except Exception as e:  # noqa: BLE001
                    log.debug("could not keep the TIDAL format: %s", e)
        return got

    def fresh_queue(self, keep_if_playing: int = 3) -> dict:
        """IsmaVibe starts its own queue instead of inheriting the old one:
        only the song on now stays; the Auto-DJ and the people fill the rest.

        If the speaker is playing and only a few songs are coming up (up to
        keep_if_playing), they stay: that is a party already going (maybe
        started from another IsmaVibe), not an old queue."""
        c = self.coordinator()
        try:   # remember the TIDAL format before the queue is emptied
            self._tidal_template(c)
        except Exception as e:  # noqa: BLE001
            log.debug("no TIDAL format to keep: %s", e)
        st = self.state(queue_preview=0)
        try:
            size = int(c.queue_size)
        except Exception:  # noqa: BLE001
            size = 0
        out = {"ok": True, "removed": 0, "kept": 0}
        if not size:
            return out
        pos = st.get("queue_pos") or 0
        if not st.get("from_queue") or not pos or pos > size:
            c.clear_queue()            # nothing of the queue is playing: start empty
            out["removed"] = size
            return out
        after = size - pos
        playing = st.get("state") == "PLAYING"
        if after and not (playing and after <= keep_if_playing):
            self._remove(c, pos + 1, after)
            out["removed"] += after
        else:
            out["kept"] = after
        if pos > 1:                    # songs already played: out of the new queue
            try:
                self._remove(c, 1, pos - 1)
                out["removed"] += pos - 1
            except Exception as e:  # noqa: BLE001
                log.info("could not remove the songs already played: %s", e)
        log.info("New IsmaVibe queue: removed %d songs, kept %d coming up", out["removed"], out["kept"])
        return out

    def only_from(self, pos: int) -> int:
        """Songs before this place leave the queue (a new radio just started there): with
        repeat or shuffle on, Sonos would bring the old ones back."""
        if pos > 1:
            self._remove(self.coordinator(), 1, pos - 1)
        return max(0, pos - 1)

    def remove_upcoming(self, ids: set) -> int:
        """Take these songs out of what's coming up (never the one playing or the past)."""
        q = self.queue_list()
        cur = q["current"] or 0
        if not q["from_queue"] or not cur:
            return 0
        spots = [i["n"] for i in q["items"] if i["n"] > cur and i["tidal_id"] in ids]
        c = self.coordinator()
        for n in reversed(spots):                # from the end, so the other positions don't move
            self._remove(c, n, 1)
        return len(spots)

    @staticmethod
    def _remove(c, start: int, count: int):
        c.avTransport.RemoveTrackRangeFromQueue([
            ("InstanceID", 0), ("UpdateID", 0),
            ("StartingIndex", int(start)), ("NumberOfTracks", int(count))])

    @staticmethod
    def _didl(track_id: str, title: str, artist: str, album: str, art: str, desc: str) -> str:
        item_id = f"10032020track%2f{track_id}"
        art_xml = f"<upnp:albumArtURI>{escape(art)}</upnp:albumArtURI>" if art else ""
        return (
            '<DIDL-Lite xmlns:dc="http://purl.org/dc/elements/1.1/" '
            'xmlns:upnp="urn:schemas-upnp-org:metadata-1-0/upnp/" '
            'xmlns:r="urn:schemas-rinconnetworks-com:metadata-1-0/" '
            'xmlns="urn:schemas-upnp-org:metadata-1-0/DIDL-Lite/">'
            f'<item id="{item_id}" parentID="" restricted="true">'
            f"<dc:title>{escape(title or '')}</dc:title>"
            f"<dc:creator>{escape(artist or '')}</dc:creator>"
            f"<upnp:album>{escape(album or '')}</upnp:album>"
            f"{art_xml}"
            "<upnp:class>object.item.audioItem.musicTrack</upnp:class>"
            '<desc id="cdudn" nameSpace="urn:schemas-rinconnetworks-com:metadata-1-0/">'
            f"{escape(desc)}</desc></item></DIDL-Lite>"
        )

    def enqueue_tidal(self, track_id: str, mode: str = "next", title: str = "",
                      artist: str = "", album: str = "", art: str = "") -> dict:
        """mode: 'next' | 'end' | 'now'. Returns info for the UI."""
        if not re.fullmatch(r"\d+", str(track_id)):
            raise ValueError("invalid TIDAL track id")
        c = self.coordinator()
        tpl, desc = self._tidal_template(c)
        uri = tpl.replace("{ID}", str(track_id))
        meta = self._didl(str(track_id), title, artist, album, art, desc)

        st = self.state(queue_preview=0)
        from_queue = st["from_queue"]
        cur = st["queue_pos"]

        if mode == "next" and from_queue and cur:
            position, as_next = cur + 1, 1
        else:
            position, as_next = 0, 0  # 0 = end of queue

        res = c.avTransport.AddURIToQueue([
            ("InstanceID", 0),
            ("EnqueuedURI", uri),
            ("EnqueuedURIMetaData", meta),
            ("DesiredFirstTrackNumberEnqueued", position),
            ("EnqueueAsNext", as_next),
        ])
        added_at = int(res.get("FirstTrackNumberEnqueued", 0))

        note = ""
        if mode == "now":
            c.play_from_queue(added_at - 1)
        elif mode == "next" and not from_queue:
            note = ("Added to the Sonos queue, but Sonos is not playing from its "
                    "queue right now (for example the TIDAL app is casting). "
                    "Use 'Play now' to switch.")
        eta = None
        if mode != "now" and from_queue and cur and added_at > cur:
            try:
                q = self.queue_list()
                left = max(0, (q["duration"] or 0) - (q["position"] or 0))
                eta = left + sum(i["duration"] for i in q["items"] if cur < i["n"] < added_at)
            except Exception as e:  # noqa: BLE001
                log.debug("eta unavailable: %s", e)
        return {"ok": True, "position": added_at, "mode": mode, "note": note,
                "current": cur, "ahead": max(0, added_at - cur - 1) if cur else None, "eta": eta}
