"""Small client for TIDAL's official catalog API (openapi.tidal.com/v2).

Uses the client-credentials flow: you register a free app at
developer.tidal.com and put its Client ID / Secret in config.json.
Only catalog data is read (tracks, albums, artwork); no user account
access is needed.
"""

from __future__ import annotations

import base64
import logging
import re
import threading
import time
from urllib.parse import quote

import requests

log = logging.getLogger("vibedeck.tidal")

TOKEN_URL = "https://auth.tidal.com/v1/oauth2/token"
API = "https://openapi.tidal.com/v2"
JSONAPI = "application/vnd.api+json"


def _iso_duration(value: str | None) -> int | None:
    """'PT3M21S' -> 201 seconds."""
    if not value:
        return None
    m = re.fullmatch(r"P(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+(?:\.\d+)?)S)?)?", value)
    if not m:
        return None
    h, mi, s = m.groups()
    return int(h or 0) * 3600 + int(mi or 0) * 60 + int(float(s or 0))


class TidalClient:
    def __init__(self, client_id: str, client_secret: str, country: str = "CO",
                 timeout: float = 8.0):
        self.client_id = client_id or ""
        self.client_secret = client_secret or ""
        self.country = country or "CO"
        self.timeout = timeout
        self._token = None
        self._token_exp = 0.0
        self._lock = threading.Lock()
        self._s = requests.Session()
        self._track_cache: dict[str, dict] = {}

    @property
    def enabled(self) -> bool:
        return bool(self.client_id and self.client_secret)

    # ---------------------------------------------------------------- auth
    def _get_token(self) -> str:
        with self._lock:
            if self._token and time.time() < self._token_exp - 60:
                return self._token
            creds = base64.b64encode(
                f"{self.client_id}:{self.client_secret}".encode()).decode()
            r = self._s.post(
                TOKEN_URL,
                headers={"Authorization": f"Basic {creds}"},
                data={"grant_type": "client_credentials"},
                timeout=self.timeout,
            )
            r.raise_for_status()
            body = r.json()
            self._token = body["access_token"]
            self._token_exp = time.time() + int(body.get("expires_in", 3600))
            return self._token

    def _get(self, path: str, params: dict | None = None) -> dict:
        params = dict(params or {})
        params.setdefault("countryCode", self.country)
        for attempt in (1, 2):
            r = self._s.get(
                API + path,
                params=params,
                headers={"Authorization": f"Bearer {self._get_token()}",
                         "Accept": JSONAPI},
                timeout=self.timeout,
            )
            if r.status_code == 401 and attempt == 1:
                self._token = None
                continue
            if r.status_code == 429 and attempt == 1:
                time.sleep(float(r.headers.get("Retry-After", 1)))
                continue
            r.raise_for_status()
            return r.json()
        return {}

    # ------------------------------------------------------------- parsing
    @staticmethod
    def _index(doc: dict) -> dict:
        idx = {}
        for res in doc.get("included", []) or []:
            idx[(res.get("type"), res.get("id"))] = res
        return idx

    @staticmethod
    def _rel_ids(res: dict, name: str) -> list[tuple[str, str]]:
        data = ((res.get("relationships") or {}).get(name) or {}).get("data") or []
        if isinstance(data, dict):
            data = [data]
        return [(d.get("type"), d.get("id")) for d in data]

    @staticmethod
    def _pick_image(artwork: dict | None, target: int = 640) -> str | None:
        if not artwork:
            return None
        files = (artwork.get("attributes") or {}).get("files") or []
        best, best_d = None, None
        for f in files:
            w = ((f.get("meta") or {}).get("width")) or 0
            d = abs(w - target)
            if best is None or d < best_d:
                best, best_d = f.get("href"), d
        return best

    def _to_track(self, res: dict, idx: dict) -> dict:
        a = res.get("attributes") or {}
        artists = []
        for key in self._rel_ids(res, "artists"):
            ar = idx.get(key)
            if ar:
                artists.append((ar.get("attributes") or {}).get("name", ""))
        album_title, cover = "", None
        for key in self._rel_ids(res, "albums")[:1]:
            al = idx.get(key)
            if al:
                album_title = (al.get("attributes") or {}).get("title", "")
                for ak in self._rel_ids(al, "coverArt")[:1]:
                    cover = self._pick_image(idx.get(ak))
        title = a.get("title", "")
        if a.get("version"):
            title = f"{title} ({a['version']})"
        pop = a.get("popularity")
        return {
            "id": str(res.get("id")),
            "title": title,
            "artist": ", ".join([x for x in artists if x]),
            "album": album_title,
            "cover": cover,
            "bpm": a.get("bpm"),
            "key": a.get("key"),
            "key_scale": a.get("keyScale"),
            "tags": list(a.get("toneTags") or []),
            "popularity": pop,
            "isrc": a.get("isrc"),
            "explicit": bool(a.get("explicit")),
            "duration": _iso_duration(a.get("duration")),
            "source": "tidal",
        }

    # ------------------------------------------------------------- queries
    def get_tracks(self, ids: list[str]) -> list[dict]:
        """Fetch full track info (with artists and cover art) for ids."""
        ids = [str(i) for i in ids if i]
        out: dict[str, dict] = {}
        missing = [i for i in ids if i not in self._track_cache]
        for start in range(0, len(missing), 20):
            chunk = missing[start:start + 20]
            doc = self._get("/tracks", {
                "filter[id]": ",".join(chunk),
                "include": "artists,albums,albums.coverArt",
            })
            idx = self._index(doc)
            data = doc.get("data") or []
            if isinstance(data, dict):
                data = [data]
            for res in data:
                t = self._to_track(res, idx)
                self._track_cache[t["id"]] = t
        for i in ids:
            if i in self._track_cache:
                out[i] = self._track_cache[i]
        return [out[i] for i in ids if i in out]

    def get_track(self, track_id: str) -> dict | None:
        res = self.get_tracks([track_id])
        return res[0] if res else None

    def similar_ids(self, track_id: str, limit: int = 20) -> list[str]:
        ids: list[str] = []
        path = f"/tracks/{quote(str(track_id))}/relationships/similarTracks"
        params: dict = {}
        while len(ids) < limit:
            doc = self._get(path, params)
            for d in doc.get("data") or []:
                if d.get("id") and d["id"] not in ids:
                    ids.append(str(d["id"]))
            cursor = ((doc.get("links") or {}).get("meta") or {}).get("nextCursor")
            if not cursor:
                break
            params = {"page[cursor]": cursor}
        return ids[:limit]

    def similar(self, track_id: str, limit: int = 20) -> list[dict]:
        ids = self.similar_ids(track_id, limit)
        tracks = self.get_tracks(ids)
        return [t for t in tracks if t["id"] != str(track_id)]

    def search_tracks(self, query: str, limit: int = 10) -> list[dict]:
        """Several tracks for a free query (an artist name, for the country explorer)."""
        q = (query or "").strip()
        if not q:
            return []
        doc = None
        for path, params in (
            (f"/searchResults/{quote(q, safe='')}/relationships/tracks", {}),
            ("/searchResults", {"filter[query]": q, "include": "tracks"}),
        ):
            try:
                doc = self._get(path, params)
                break
            except requests.HTTPError as e:
                log.debug("search variant failed: %s", e)
        if not doc:
            return []
        ids = []
        data = doc.get("data") or []
        if isinstance(data, dict):
            data = [data]
        for d in data:
            if d.get("type") == "tracks":
                ids.append(d["id"])
            else:
                for t in ((d.get("relationships") or {}).get("tracks") or {}).get("data") or []:
                    ids.append(t["id"])
        return self.get_tracks(ids[:limit]) if ids else []

    def search_track(self, artist: str, title: str) -> dict | None:
        """Best-effort lookup of a track by artist + title."""
        q = f"{artist} {title}".strip()
        if not q:
            return None
        doc = None
        for path, params in (
            (f"/searchResults/{quote(q, safe='')}/relationships/tracks", {}),
            ("/searchResults", {"filter[query]": q, "include": "tracks"}),
        ):
            try:
                doc = self._get(path, params)
                break
            except requests.HTTPError as e:
                log.debug("search variant failed: %s", e)
        if not doc:
            return None
        ids = []
        data = doc.get("data") or []
        if isinstance(data, dict):
            data = [data]
        for d in data:
            if d.get("type") == "tracks":
                ids.append(d["id"])
            else:
                for t in ((d.get("relationships") or {}).get("tracks") or {}).get("data") or []:
                    ids.append(t["id"])
        if not ids:
            return None
        tracks = self.get_tracks(ids[:5])
        tl = title.lower()
        for t in tracks:
            if tl and tl in t["title"].lower():
                return t
        return tracks[0] if tracks else None
