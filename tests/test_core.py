import pytest
import json
import time
"""Offline tests: no speakers or network needed (python -m pytest tests)."""
from types import SimpleNamespace

from vibedeck import vibe
from vibedeck.sonos_bridge import SonosBridge, tidal_id_from_uri, hms_to_s
from vibedeck.tidal_client import TidalClient, _iso_duration


def test_camelot_and_compat():
    assert vibe.camelot("A", "MINOR") == "8A"
    assert vibe.camelot("FSharp", "MAJOR") == "2B"
    assert vibe.camelot("C#", "MINOR") == "12A"
    assert vibe.key_compat("8A", "9A") == 0.9
    assert vibe.key_compat("12A", "1A") == 0.9
    assert vibe.key_compat("8A", "8B") == 0.85
    assert vibe.bpm_compat(124, 62) == 1.0
    assert vibe.energy_dir(120, 130) == "up"
    assert vibe.energy_dir(128, 64) == "same"


def test_autodj_modes():
    import time
    from vibedeck.autodj import AutoDJ
    from vibedeck.demo import DemoBridge, DemoTidal
    from vibedeck.server import Engine, LastFm

    b = DemoBridge()
    eng = Engine(b, DemoTidal(), LastFm(""))
    dj = AutoDJ(eng, "end")
    eng.autodj = dj

    from vibedeck.demo import TRACKS

    def near_end():
        dur = TRACKS[b.queue[b.pos - 1]]["duration"]
        b.started = time.time() - (dur - 10)

    # 'end': queue still has songs after the current one -> do nothing
    near_end(); dj.tick()
    assert dj.last is None
    # jump to the last song in the queue -> Auto-DJ appends the best match
    b.pos = len(b.queue); near_end(); dj.tick()
    assert dj.last and b.queue[-1] == dj.last["id"]
    assert dj.last["id"] not in ("1001", "1002", "1003", "1004")  # never re-adds queued songs
    # same song again -> no double add
    n = len(b.queue); dj.tick(); assert len(b.queue) == n

    # 'always': puts the pick right after the current song
    dj.set_mode("always"); b.pos = 1; near_end(); dj.tick()
    assert b.queue[1] == dj.last["id"]
    assert dj.last["artist"] != "Midnight Ferry"  # current song's artist
    assert len(set(b.queue)) == len(b.queue)      # no duplicates in the queue


def test_audio_features(tmp_path):
    from vibedeck.audio_features import (AudioFeatures, openkey_to_camelot,
                                         keyof_to_camelot, _clean_title)
    assert openkey_to_camelot("1m") == "8A"      # A minor
    assert openkey_to_camelot("2m") == "9A"      # E minor
    assert openkey_to_camelot("1d") == "8B"      # C major
    assert keyof_to_camelot("Em") == "9A"
    assert keyof_to_camelot("C♯m") == "12A"
    assert keyof_to_camelot("B♭") == "6B"
    assert _clean_title("Paranoid (Remastered 2009)") == "Paranoid"

    class Resp:
        def __init__(self, body): self.body = body
        def raise_for_status(self): pass
        def json(self): return self.body

    calls = []

    def fake_get(url, params=None, timeout=None):
        calls.append(url)
        if "deezer" in url:
            return Resp({"bpm": 0} if "ZERO" in url else {"bpm": 103.4})
        return Resp({"search": [
            {"title": "Master of Puppets", "tempo": "220", "key_of": "Em", "open_key": "2m",
             "artist": {"name": "Metallica"}}]})

    af = AudioFeatures("k", tmp_path / "cache.json", budget=2)
    af._s.get = fake_get
    tracks = [{"isrc": "USX1", "artist": "Metallica", "title": "Master of Puppets (Remastered)"},
              {"isrc": "ZERO", "artist": "Nobody", "title": "Unknown"}]
    assert af.enrich(tracks) == 1
    assert tracks[0]["bpm"] == 103.4 and tracks[0]["camelot"] == "9A"
    assert "bpm" not in tracks[1]
    n = len(calls)
    again = [{"isrc": "USX1", "artist": "Metallica", "title": "Master of Puppets"}]
    af2 = AudioFeatures("k", tmp_path / "cache.json")   # cache survives restarts
    af2._s.get = fake_get
    af2.enrich(again)
    assert again[0]["camelot"] == "9A" and len(calls) == n

    # scores now use tempo + key
    cur = {"bpm": 104, "camelot": "9A"}
    good = vibe.score(cur, {"bpm": 103, "camelot": "9A", "_rank_score": 70})
    bad = vibe.score(cur, {"bpm": 150, "camelot": "3B", "_rank_score": 100})
    assert good > bad


def test_preview_analysis():
    import pytest
    np = pytest.importorskip("numpy")
    from vibedeck.audio_analysis import analyze_samples, SR
    rng = np.random.default_rng(0)
    t = np.arange(30 * SR) / SR
    y = np.zeros_like(t)
    beat = 60 / 120
    for k in range(int(30 / beat)):
        s, n = int(k * beat * SR), int(0.08 * SR)
        env = np.exp(-np.arange(n) / (0.015 * SR))
        y[s:s + n] += (np.sin(2 * np.pi * 60 * np.arange(n) / SR) + 0.5 * rng.standard_normal(n)) * env
    for f in (220, 261.63, 329.63, 392):       # A minor
        y += 0.12 * np.sin(2 * np.pi * f * t)
    r = analyze_samples(y)
    assert abs(r["bpm"] - 120) < 2 and (r["note"], r["scale"]) == ("A", "MINOR")


def test_manual_matching_turns_itself_off():
    import time
    from vibedeck.server import Engine, LastFm

    class Tidal:
        enabled = True
        def get_track(self, t): return {"isrc": "I" + t}
        def similar(self, t, limit): return []

    class Bridge:
        def queue_ids(self): return []

    class Feats:
        can_estimate = True
        def __init__(self): self.est = set()
        def enrich(self, tracks):
            for t in tracks:
                if t.get("isrc") == "I2":
                    t["bpm"] = 120
                elif t.get("isrc") in self.est:
                    t["bpm"], t["est"] = 99, True
        def has_estimate(self, t): return t.get("isrc") in self.est
        def estimate(self, t): self.est.add(t["isrc"])

    e = Engine(Bridge(), Tidal(), LastFm(""), 8)
    e.features = Feats()
    st = lambda i: {"tidal_id": i, "title": "T" + i, "artist": "A", "next": []}
    e.suggestions(st("1"))
    assert e.set_match(True)["on"]
    for _ in range(50):
        if not e.match_status()["busy"]:
            break
        time.sleep(0.02)
    assert e.suggestions(st("1"))["current"]["est"] is True
    e.suggestions(st("3"))                 # still unmatched -> stays on
    assert e.match_status()["on"]
    e.suggestions(st("2"))                 # databases know it -> off
    assert not e.match_status()["on"]


def test_autodj_always_lets_people_go_first():
    import time
    from vibedeck.autodj import AutoDJ
    from vibedeck.demo import DemoBridge, DemoTidal, TRACKS
    from vibedeck.server import Engine, LastFm

    b = DemoBridge()
    eng = Engine(b, DemoTidal(), LastFm(""))
    dj = AutoDJ(eng, "always")
    eng.autodj = dj
    b.pos = 1
    b.started = time.time() - 5            # song just started: snapshot is taken
    dj.tick()
    b.queue.insert(1, "1008")              # someone queues a song during this one
    dur = TRACKS[b.queue[0]]["duration"]
    b.started = time.time() - (dur - 10)
    n = len(b.queue); dj.tick()
    assert len(b.queue) == n and dj.last is None and dj.skipped_for_people == 1


def test_same_song_signature_and_queue_view():
    from vibedeck.server import _sig
    from vibedeck.demo import DemoBridge
    assert _sig("Bebete Vãobora (Remastered)", "Jorge Ben Jor") == _sig("Bebete Vãobora", "Jorge Ben")
    assert _sig("Song - 2011 Remaster", "A, B") == _sig("song", "A")
    q = DemoBridge().queue_list()
    assert q["items"] and q["current"] == 1 and {"n", "title", "artist"} <= set(q["items"][0])


def test_seek():
    from vibedeck.demo import DemoBridge
    seen = []
    br = SonosBridge.__new__(SonosBridge)
    br.coordinator = lambda: SimpleNamespace(seek=seen.append)
    br.control("seek", 3725.6)
    assert seen == ["1:02:05"]
    d = DemoBridge()
    d.control("seek", 90)
    assert 89 <= d.state()["position"] <= 91


def test_auto_matching_needs_no_tap():
    import time
    from vibedeck.server import Engine, LastFm

    class Tidal:
        enabled = True
        def get_track(self, t): return {"isrc": "I" + t}
        def similar(self, t, limit): return []

    class Bridge:
        def queue_ids(self): return []

    class Feats:
        can_estimate = True
        def __init__(self): self.est = set()
        def enrich(self, tracks):
            for t in tracks:
                if t.get("isrc") == "I2":
                    t["bpm"] = 120
                elif t.get("isrc") in self.est:
                    t["bpm"], t["est"] = 99, True
        def has_estimate(self, t): return t.get("isrc") in self.est
        def estimate(self, t): self.est.add(t["isrc"])

    e = Engine(Bridge(), Tidal(), LastFm(""), 8)
    e.features = Feats()
    e.auto_match = True
    st = lambda i: {"tidal_id": i, "title": "T" + i, "artist": "A", "next": []}
    assert e.match_status()["on"] and e.match_status()["auto"]
    e.suggestions(st("1"))                 # unmatched -> estimated without set_match
    for _ in range(50):
        if not e.match_status()["busy"]:
            break
        time.sleep(0.02)
    assert e.suggestions(st("1"))["current"]["est"] is True
    e.suggestions(st("2"))                 # a matched song doesn't switch it off
    e.suggestions(st("3"))
    for _ in range(50):
        if not e.match_status()["busy"]:
            break
        time.sleep(0.02)
    assert e.suggestions(st("3"))["current"]["est"] is True


def test_lyrics_lookup_and_cache(tmp_path):
    from vibedeck.lyrics import Lyrics

    class R:
        def __init__(self, code, body=None, headers=None):
            self.status_code, self._b, self.headers = code, body, headers or {}
        def json(self): return self._b
        def raise_for_status(self):
            if self.status_code >= 400: raise RuntimeError(self.status_code)

    class S:
        def __init__(self, script): self.script, self.calls, self.headers = script, [], {}
        def get(self, url, params=None, timeout=None):
            self.calls.append((url.rsplit("/", 1)[-1], dict(params or {})))
            return self.script(url, params or {})

    # exact /get misses (album differs), search finds the right duration with synced lyrics
    def script(url, p):
        if url.endswith("/get"):
            return R(404)
        return R(200, [{"trackName": "Bebete Vãobora", "artistName": "Jorge Ben", "duration": 300,
                        "syncedLyrics": "[00:01.00] far"},
                       {"trackName": "Bebete Vãobora (Remastered)", "artistName": "Jorge Ben Jor", "duration": 181,
                        "syncedLyrics": "[00:05.00] uno\n[00:09.50] dos"}])
    s = S(script)
    ly = Lyrics(tmp_path / "ly.json", session=s)
    assert "IsmaVibe/" in s.headers["User-Agent"]
    out = ly.get("Bebete Vãobora (Remastered)", "Jorge Ben Jor", "Ao Vivo", 180)
    assert out["status"] == "synced" and out["lines"] == [[5.0, "uno"], [9.5, "dos"]]
    n = len(s.calls)
    assert ly.get("Bebete Vãobora (Remastered)", "Jorge Ben Jor", "Ao Vivo", 180)["status"] == "synced"
    assert len(s.calls) == n                       # served from the cache
    assert (tmp_path / "ly.json").exists()

    # rate limited: error, not cached, and we back off
    s2 = S(lambda url, p: R(429, headers={"Retry-After": "30"}))
    ly2 = Lyrics(None, session=s2)
    assert ly2.get("X", "Y", "", 200)["status"] == "error"
    calls = len(s2.calls)
    assert ly2.get("X", "Y", "", 200)["status"] == "error" and len(s2.calls) == calls

    # plain lyrics only
    s3 = S(lambda url, p: R(200, {"plainLyrics": "a\nb", "syncedLyrics": None}) if url.endswith("/get") else R(200, []))
    out = Lyrics(None, session=s3).get("Song", "Band", "", 100)
    assert out["status"] == "plain" and out["plain"] == "a\nb"


def test_genres_deezer_plus_musicbrainz(tmp_path, monkeypatch):
    from vibedeck import genres as G

    class R:
        def __init__(self, code, body=None): self.status_code, self._b = code, body
        def json(self): return self._b
        def raise_for_status(self):
            if self.status_code >= 400: raise RuntimeError(self.status_code)

    class S:
        def __init__(self, routes): self.routes, self.calls, self.headers = routes, [], {}
        def get(self, url, params=None, timeout=None):
            self.calls.append(url)
            for frag, resp in self.routes:
                if frag in url:
                    return resp
            return R(404)

    monkeypatch.setattr(G.time, "sleep", lambda s: None)   # don't really wait between MusicBrainz calls
    # recording has no genres -> artist genres; the main genre isn't repeated as a sub-genre
    s = S([("/track/isrc:", R(200, {"album": {"id": 7}})),
           ("/album/7", R(200, {"genres": {"data": [{"name": "Rock"}]}})),
           ("/isrc/", R(200, {"recordings": [{"genres": [], "artist-credit": [{"artist": {"id": "A1"}}]}]})),
           ("/artist/A1", R(200, {"genres": [{"name": "rock", "count": 9}, {"name": "hard rock", "count": 7},
                                            {"name": "glam metal", "count": 4}, {"name": "blues rock", "count": 1}]}))])
    g = G.Genres(tmp_path / "g.json", session=s)
    assert "IsmaVibe/" in s.headers["User-Agent"]
    out = g.get("USGF18700001", "Sweet Child O' Mine", "Guns N' Roses")
    assert out["main"] == "Rock" and out["subs"] == ["Hard rock", "Glam metal"] and out["from"] == "artist"
    n = len(s.calls)
    assert g.get("USGF18700001", "x", "y")["subs"] == ["Hard rock", "Glam metal"] and len(s.calls) == n

    # recording genres win over the artist's
    s2 = S([("/track/isrc:", R(200, {"album": {"id": 8}})),
            ("/album/8", R(200, {"genres": {"data": [{"name": "Latin Music"}]}})),
            ("/isrc/", R(200, {"recordings": [{"genres": [{"name": "salsa", "count": 3}, {"name": "salsa dura", "count": 2}],
                                               "artist-credit": [{"artist": {"id": "B"}}]}]}))])
    out = G.Genres(None, session=s2).get("CO123", "Song", "Band")
    assert out == {"main": "Latin Music", "subs": ["Salsa", "Salsa dura"], "from": "recording", "at": out["at"], "v": 2}

    # MusicBrainz busy: keep the Deezer genre, don't cache, flag partial
    s3 = S([("/track/isrc:", R(200, {"album": {"id": 9}})), ("/album/9", R(200, {"genres": {"data": [{"name": "Pop"}]}})),
            ("musicbrainz", R(503))])
    out = G.Genres(None, session=s3).get("X1", "S", "A")
    assert out["main"] == "Pop" and out["partial"]


def test_genre_full_names(monkeypatch):
    from vibedeck import genres as G
    from vibedeck.genres import Genres
    monkeypatch.setattr(G.time, "sleep", lambda s: None)

    class R:
        def __init__(self, code, body=None): self.status_code, self._b = code, body
        def json(self): return self._b
        def raise_for_status(self): pass

    class S:
        headers = {}
        def __init__(self): self.params = []
        def get(self, url, params=None, timeout=None):
            self.params.append(dict(params or {}))
            if "/track/isrc:" in url: return R(200, {"album": {"id": 1}})
            if "/album/1" in url: return R(200, {"genres": {"data": [{"name": "Alternativo"}]}})
            if "/isrc/" in url: return R(200, {"recordings": [{"genres": [], "artist-credit": [{"artist": {"id": "FF"}}]}]})
            if "/artist/FF" in url: return R(200, {"genres": [{"name": "alternative rock", "count": 20},
                                                              {"name": "post-grunge", "count": 12}, {"name": "hard rock", "count": 8}]})
            return R(404)
    s = S()
    out = Genres(None, session=s).get("USRW30700007", "The Pretender", "Foo Fighters")
    assert out["main"] == "Rock alternativo"                 # never the cut-down "Alternativo"
    assert out["subs"] == ["Post-grunge", "Hard rock"]       # "alternative rock" isn't repeated
    assert any(p.get("inc") == "artists genres" for p in s.params)


def test_genre_family_overrides_wrong_album_genre(monkeypatch):
    from vibedeck import genres as G
    monkeypatch.setattr(G.time, "sleep", lambda s: None)

    class R:
        def __init__(self, code, body=None): self.status_code, self._b = code, body
        def json(self): return self._b
        def raise_for_status(self): pass

    class S:
        headers = {}
        def get(self, url, params=None, timeout=None):
            if "/track/isrc:" in url: return R(200, {"album": {"id": 2}})
            if "/album/2" in url: return R(200, {"genres": {"data": [{"name": "Pop"}]}})
            if "/isrc/" in url: return R(200, {"recordings": [{"genres": [], "artist-credit": [{"artist": {"id": "TDG"}}]}]})
            if "/artist/TDG" in url: return R(200, {"genres": [{"name": "alternative metal", "count": 9}, {"name": "post-grunge", "count": 8},
                                                               {"name": "hard rock", "count": 7}, {"name": "nu metal", "count": 3}]})
            return R(404)
    out = G.Genres(None, session=S()).get("CAX1", "I Hate Everything About You", "Three Days Grace")
    assert out["main"] in ("Metal", "Rock") and out["main"] != "Pop"
    assert out["subs"][:2] == ["Alternative metal", "Post-grunge"]


def test_genre_backup_when_musicbrainz_busy(monkeypatch):
    from vibedeck import genres as G
    monkeypatch.setattr(G.time, "sleep", lambda s: None)

    class R:
        def __init__(self, code, body=None): self.status_code, self._b = code, body
        def json(self): return self._b
        def raise_for_status(self): pass

    class S:
        headers = {}
        calls = []
        def get(self, url, params=None, timeout=None):
            self.calls.append(url)
            if "/track/isrc:" in url: return R(200, {"album": {"id": 3}})
            if "/album/3" in url: return R(200, {"genres": {"data": [{"name": "Pop"}]}})
            if "musicbrainz" in url: return R(503)
            if "getsong" in url: return R(200, {"search": [{"title": "Hotel California",
                                                         "artist": {"name": "Eagles", "genres": ["country", "pop", "rock"]}}]})
            return R(404)
    s = S()
    g = G.Genres(None, session=s, gsb_key="k")
    out = g.get("USX1", "Hotel California (2013 Remaster)", "Eagles")
    assert out["main"] == "Rock" and out["subs"] == ["Country"] and out["from"] == "gsb"
    mb_before = sum("musicbrainz" in u for u in s.calls)
    g.get("USX2", "Take It Easy", "Eagles")      # MB is resting: not asked again
    assert sum("musicbrainz" in u for u in s.calls) == mb_before


def test_bpm_prefers_getsongbpm_over_doubled_deezer(monkeypatch):
    from vibedeck.audio_features import AudioFeatures
    f = AudioFeatures("k", None)
    monkeypatch.setattr(f, "deezer_bpm", lambda isrc: 175.2)
    monkeypatch.setattr(f, "getsongbpm", lambda a, t: {"bpm": 92.0, "camelot": "5B"})
    out = f.lookup({"isrc": "GBAYE9200070", "artist": "Radiohead", "title": "Creep"})
    assert out["bpm"] == 92.0 and out["camelot"] == "5B" and out["v"] == 4
    f._cache["isrc:OLD"] = {"bpm": 175.2, "camelot": None, "t": 1}
    assert f._cached("isrc:OLD") is None          # old doubled value is asked again


def test_tempo_estimate_keeps_one_octave():
    import numpy as np
    from vibedeck.audio_analysis import analyze_samples, SR
    rng = np.random.default_rng(1)
    for bpm in (84, 92, 128):
        y = np.zeros(SR * 30); beat = 60 / bpm; t = 0.0; i = 0
        L = int(0.08 * SR); env = np.exp(-np.arange(L) / (0.02 * SR))
        while t < 29.5:
            n = int(t * SR)
            y[n:n + L] += np.sin(2 * np.pi * 60 * np.arange(L) / SR) * env * (1 if i % 2 == 0 else 0.3)
            if i % 2: y[n:n + L] += rng.standard_normal(L) * env * 0.8
            t += beat; i += 1
        y += 0.05 * rng.standard_normal(y.size)
        assert abs(analyze_samples(y)["bpm"] - bpm) < 1.5


# ---------------------------------------------------------------- Rebel Edition
def _pear_queue():
    def row(vid, title, artist, length, selected=False):
        return {"playlistPanelVideoRenderer": {
            "videoId": vid, "selected": selected,
            "title": {"runs": [{"text": title}]},
            "shortBylineText": {"runs": [{"text": artist}]},
            "lengthText": {"runs": [{"text": length}]},
            "thumbnail": {"thumbnails": [{"url": "https://i/x=w60-h60", "width": 60}]}}}
    return {"items": [row("AAAAAAAAAAA", "Creep", "Radiohead", "3:58", True),
                      {"automixPreviewVideoRenderer": {}},
                      row("BBBBBBBBBBB", "Karma Police", "Radiohead", "4:24"),
                      {"playlistPanelVideoWrapperRenderer": {"primaryRenderer":
                          row("CCCCCCCCCCC", "No Surprises", "Radiohead", "3:49")}}]}


class FakePear:
    """Pear Desktop's API Server, just enough of it."""
    def __init__(self, need_auth=True):
        self.calls, self.need_auth, self.token = [], need_auth, "tok"
        self.q = _pear_queue()

    class R:
        def __init__(self, code, body=None):
            self.status_code, self._b = code, body
            self.content = b"" if body is None else b"x"
        def json(self): return self._b
        def raise_for_status(self):
            if self.status_code >= 400: raise RuntimeError(self.status_code)

    def post(self, url, timeout=None):
        self.calls.append(("AUTH", url))
        return self.R(200, {"accessToken": self.token})

    def request(self, method, url, json=None, headers=None, timeout=None):
        path = url.split("/api/v1", 1)[1]
        if self.need_auth and (headers or {}).get("Authorization") != "Bearer tok":
            return self.R(401, {})
        self.calls.append((method, path, json))
        if (method, path) == ("GET", "/song"):
            return self.R(200, {"title": "Creep", "artist": "Radiohead", "album": "Pablo Honey",
                                "videoId": "AAAAAAAAAAA", "isPaused": False, "songDuration": 238,
                                "elapsedSeconds": 200, "imageSrc": "https://img"})
        if (method, path) == ("GET", "/queue"):
            return self.R(200, self.q)
        if (method, path) == ("GET", "/volume"):
            return self.R(200, {"state": 40, "isMuted": False})
        if (method, path) == ("POST", "/queue"):
            items = self.q["items"]
            new = _pear_queue()["items"][2]
            new = {"playlistPanelVideoRenderer": dict(new["playlistPanelVideoRenderer"], videoId=json["videoId"],
                                                       title={"runs": [{"text": "New"}]})}
            items.insert(1 if json["insertPosition"] == "INSERT_AFTER_CURRENT_VIDEO" else len(items), new)
            return self.R(204)
        return self.R(204)


def test_pear_bridge_state_queue_and_auth(tmp_path):
    from vibedeck.pear_bridge import PearBridge, parse_queue
    items, cur = parse_queue(_pear_queue())
    assert [i["id"] for i in items] == ["AAAAAAAAAAA", "BBBBBBBBBBB", "CCCCCCCCCCC"] and cur == 1
    assert items[1]["duration"] == 264 and items[1]["artist"] == "Radiohead"

    fake = FakePear()
    br = PearBridge("127.0.0.1", 26538, token_file=tmp_path / "pear.json", session=fake)
    import pytest, time as _t
    with pytest.raises(RuntimeError):       # first call: Pear asks for permission, deck doesn't freeze
        br.state()
    for _ in range(50):
        if br._token: break
        _t.sleep(0.02)
    st = br.state()
    assert st["tidal_id"] == "AAAAAAAAAAA" and st["state"] == "PLAYING" and st["queue_pos"] == 1
    assert [n["title"] for n in st["next"]] == ["Karma Police", "No Surprises"] and st["volume"] == 40
    assert sum(c[0] == "AUTH" for c in fake.calls) == 1            # asked Pear once
    br2 = PearBridge("127.0.0.1", 26538, token_file=tmp_path / "pear.json", session=fake)
    br2.state()
    assert sum(c[0] == "AUTH" for c in fake.calls) == 1            # token kept on disk

    res = br.enqueue_tidal("DDDDDDDDDDD", "next")
    assert ("POST", "/queue", {"videoId": "DDDDDDDDDDD", "insertPosition": "INSERT_AFTER_CURRENT_VIDEO"}) in fake.calls
    assert res["position"] == 2 and res["ahead"] == 0 and res["eta"] == 38
    br.enqueue_tidal("EEEEEEEEEEE", "end")
    assert br.upcoming_ids()[-1] == "EEEEEEEEEEE"
    br.control("seek", 61.7)
    assert ("POST", "/seek-to", {"seconds": 61}) in fake.calls
    import pytest
    with pytest.raises(ValueError):
        br.enqueue_tidal("not-an-id", "next")


def test_ytmusic_radio_as_suggestions():
    from vibedeck.ytmusic_client import YTMusicClient, _secs

    class FakeYT:
        n = 0
        def get_watch_playlist(self, videoId, limit, radio):
            self.n += 1
            mk = lambda v, t, a, l: {"videoId": v, "title": t, "length": l, "videoType": "MUSIC_VIDEO_TYPE_ATV",
                                     "artists": [{"name": a}], "album": {"name": "Alb"},
                                     "thumbnail": [{"url": "https://lh3/x=w60-h60", "width": 60},
                                                   {"url": "https://lh3/x=w120-h120", "width": 120}]}
            return {"tracks": [mk(videoId, "Creep", "Radiohead", "3:58"),
                               mk("BBBBBBBBBBB", "Karma Police", "Radiohead", "4:24"),
                               mk("CCCCCCCCCCC", "Black", "Pearl Jam", "5:43")]}
        def search(self, q, filter, limit):
            return [{"videoId": "ZZZZZZZZZZZ", "title": "Found", "artists": [{"name": "X"}], "length": "1:00:01"}]

    yt = FakeYT()
    c = YTMusicClient(ytmusic=yt)
    sim = c.similar("AAAAAAAAAAA", limit=5)
    assert [t["id"] for t in sim] == ["BBBBBBBBBBB", "CCCCCCCCCCC"]
    assert sim[0]["cover"].endswith("=w544-h544") and sim[0]["duration"] == 264 and sim[0]["source"] == "ytmusic"
    assert c.get_track("AAAAAAAAAAA")["title"] == "Creep" and yt.n == 1     # cached
    assert c.search_track("X", "Found")["duration"] == 3601 and _secs("bad") is None
    assert c.search_track("X", "Found")["cover"] == "https://i.ytimg.com/vi/ZZZZZZZZZZZ/hqdefault.jpg"   # no thumbnail


def test_engine_uses_ytmusic_catalog():
    from vibedeck.server import Engine, LastFm

    class Cat:
        source, enabled = "ytmusic", True
        def get_track(self, i): return {"id": i, "title": "Creep", "artist": "Radiohead"}
        def similar(self, i, limit): return [{"id": "BBBBBBBBBBB", "title": "Karma Police", "artist": "Radiohead"}]

    class Br:
        def queue_ids(self): return set()

    e = Engine(Br(), Cat(), LastFm(""), 8)
    res = e.suggestions({"tidal_id": "AAAAAAAAAAA", "title": "Creep", "artist": "Radiohead"})
    assert res["source"] == "ytmusic" and res["items"][0]["id"] == "BBBBBBBBBBB"


def test_pear_clock_and_volume_when_pear_goes_quiet(tmp_path, monkeypatch):
    from vibedeck import pear_bridge as PB
    now = [1000.0]
    monkeypatch.setattr(PB.time, "time", lambda: now[0])
    fake = FakePear(need_auth=False)
    song = {"title": "Folsom Prison Blues", "artist": "Johnny Cash", "videoId": "AAAAAAAAAAA",
            "isPaused": False, "songDuration": 165, "elapsedSeconds": 1}
    real = fake.request
    vol = {"state": 0}
    def req(method, url, json=None, headers=None, timeout=None):
        if url.endswith("/song"): return FakePear.R(200, dict(song))
        if url.endswith("/volume") and method == "GET": return FakePear.R(200, dict(vol))
        return real(method, url, json, headers, timeout)
    fake.request = req
    br = PB.PearBridge(session=fake, token_file=tmp_path / "t.json")
    assert br.state()["position"] == 1
    now[0] += 30                                 # Pear keeps saying 1 s: IsmaVibe counts on its own
    assert br.state()["position"] == 31
    song["isPaused"] = True                      # paused (the deck polls every second): the clock stops
    assert br.state()["position"] == 31
    now[0] += 10
    assert br.state()["position"] == 31
    song["isPaused"] = False; song["elapsedSeconds"] = 50   # Pear reports again: trust it
    assert br.state()["position"] == 50
    br.control("seek", 100); now[0] += 5
    assert br.state()["position"] == 105
    now[0] += 500
    assert br.state()["position"] == 165         # never past the end
    br.control("volume", 60)                     # Pear still says 0
    assert br.state()["volume"] == 60
    vol["state"] = 25                            # changed in Pear itself
    assert br.state()["volume"] == 25


def test_pause_pear_didnt_report_stops_the_clock(tmp_path, monkeypatch):
    from vibedeck import pear_bridge as PB
    now = [1000.0]
    monkeypatch.setattr(PB.time, "time", lambda: now[0])
    fake = FakePear(need_auth=False)
    song = {"title": "Folsom Prison Blues", "artist": "Johnny Cash", "videoId": "AAAAAAAAAAA",
            "isPaused": False, "songDuration": 165, "elapsedSeconds": 10}
    real = fake.request
    def req(method, url, json=None, headers=None, timeout=None):
        if url.endswith("/song"): return FakePear.R(200, dict(song))
        return real(method, url, json, headers, timeout)
    fake.request = req
    sound = {"on": True}
    class Mixer:
        get = staticmethod(lambda: 50)
        sounding = staticmethod(lambda: sound["on"])
    br = PB.PearBridge(session=fake, token_file=tmp_path / "t.json", mixer=Mixer)
    assert br.state()["position"] == 10
    now[0] += 20
    assert br.state()["position"] == 30
    sound["on"] = False                          # paused from Pear / media keys: API still says playing
    assert br.state()["state"] == "PLAYING"      # a short silence isn't a pause yet
    now[0] += 1
    br.state()
    now[0] += 1
    st = br.state()
    assert st["state"] == "PAUSED_PLAYBACK" and st["position"] == 30   # frozen where the sound stopped
    now[0] += 120                                # listening to someone's voice notes
    assert br.state()["position"] == 30
    sound["on"] = True; now[0] += 5             # resumed
    st = br.state()
    assert st["state"] == "PLAYING" and st["position"] == 30
    now[0] += 3
    assert br.state()["position"] == 33


def test_mixer_meter_ignores_muted_slider():
    from vibedeck import win_volume
    import sys, types
    mod = types.ModuleType("pycaw.pycaw"); mod.IAudioMeterInformation = object
    sys.modules.setdefault("pycaw", types.ModuleType("pycaw")); sys.modules["pycaw.pycaw"] = mod
    class Meter:
        def __init__(self, p): self.p = p
        def GetPeakValue(self): return self.p
    class Ctl:
        def __init__(self, p): self.p = p
        def QueryInterface(self, i): return Meter(self.p)
    class Vol:
        def __init__(self, v, m=0): self.v, self.m = v, m
        def GetMasterVolume(self): return self.v
        def GetMute(self): return self.m
    class Proc:
        def name(self): return "YouTube Music.exe"
    def U(vol, peak):
        s = type("S", (), {"Process": Proc(), "SimpleAudioVolume": vol, "_ctl": Ctl(peak)})()
        return type("U", (), {"GetAllSessions": staticmethod(lambda: [s])})
    assert win_volume.sounding(U(Vol(0.5), 0.3)) is True
    assert win_volume.sounding(U(Vol(0.5), 0.0)) is False
    assert win_volume.sounding(U(Vol(0.0), 0.0)) is None      # slider at 0: can't tell, don't freeze
    assert win_volume.sounding(U(Vol(0.5, 1), 0.0)) is None   # muted
    assert win_volume.sounding(type("U", (), {"GetAllSessions": staticmethod(lambda: [])})) is None


def test_volume_through_windows_mixer(tmp_path):
    from vibedeck import win_volume
    from vibedeck.pear_bridge import PearBridge

    class Vol:
        def __init__(self): self.v = 0.3
        def GetMasterVolume(self): return self.v
        def SetMasterVolume(self, v, ctx): self.v = v

    class Proc:
        def __init__(self, n): self.n = n
        def name(self): return self.n

    pear, other = Vol(), Vol()
    sessions = [type("S", (), {"Process": Proc("YouTube Music.exe"), "SimpleAudioVolume": pear})(),
                type("S", (), {"Process": Proc("chrome.exe"), "SimpleAudioVolume": other})()]
    U = type("U", (), {"GetAllSessions": staticmethod(lambda: sessions)})
    assert win_volume.get(U) == 30
    assert win_volume.set(80, U) and pear.v == 0.8 and other.v == 0.3     # only Pear's slider

    class Mixer:
        get = staticmethod(lambda: win_volume.get(U))
        set = staticmethod(lambda v: win_volume.set(v, U))
    fake = FakePear(need_auth=False)
    br = PearBridge(session=fake, token_file=tmp_path / "t.json", mixer=Mixer)
    br.control("volume", 45)
    assert pear.v == 0.45 and not any(c[1] == "/volume" for c in fake.calls if c[0] == "POST")
    assert br.state()["volume"] == 45


def test_deezer_quota_is_paced_and_not_remembered(monkeypatch):
    from vibedeck import deezer_rate
    from vibedeck.audio_features import AudioFeatures
    monkeypatch.setattr(deezer_rate, "GAP", 0)
    monkeypatch.setattr(deezer_rate.time, "sleep", lambda s: None)
    deezer_rate._next[0] = 0

    class R:
        def __init__(self, b): self.b = b
        def raise_for_status(self): pass
        def json(self): return self.b

    calls = []
    class S:
        def get(self, url, params=None, timeout=None):
            calls.append(url)
            return R({"error": {"code": 4, "message": "Quota limit exceeded"}})
    f = AudioFeatures("", None)
    f._s = S()
    t = {"artist": "The Stanley Brothers", "title": "Mountain Dew"}
    key = f._key(t)
    f._fetch(key, t)
    assert key not in f._cache and len(calls) == 2          # retried once, then not remembered as a miss
    f._cache[key] = {"bpm": None, "camelot": None, "t": __import__("time").time(), "v": 2}
    assert f._cached(key) is None                          # old misses get another chance
    deezer_rate._next[0] = 0


def test_deezer_find_falls_back_to_plain_search(monkeypatch):
    from vibedeck import deezer_rate
    from vibedeck.audio_features import AudioFeatures
    monkeypatch.setattr(deezer_rate, "GAP", 0)

    class R:
        def __init__(self, b): self.b = b
        def raise_for_status(self): pass
        def json(self): return self.b

    class S:
        def get(self, url, params=None, timeout=None):
            q = (params or {}).get("q", "")
            if "/search" in url and q.startswith("artist:"):
                return R({"data": [], "total": 0})          # Deezer's strict search misses them
            if "/search" in url:
                return R({"data": [{"id": 9, "title": "Mountain Dew (Remastered)", "preview": "https://p/x.mp3",
                                    "artist": {"name": "The Stanley Brothers"}},
                                   {"id": 8, "title": "Other", "artist": {"name": "Nope"}}]})
            if url.endswith("/track/9"):
                return R({"bpm": 128.5})
            return R({})
    f = AudioFeatures("", None)
    f._s = S()
    assert f.deezer_match("The Stanley Brothers", "Mountain Dew") == 128.5
    assert f.deezer_preview({"artist": "The Stanley Brothers", "title": "Mountain Dew"}) == "https://p/x.mp3"
    assert f.deezer_find("The Stanley Brothers", "Rank Stranger") is None   # wrong title: no match


def test_bpm_range_setting(tmp_path):
    from vibedeck import server as S
    class E:
        cfg, demo, auto_match, cfg_path = {}, True, True, str(tmp_path / "c.json")
        def apply_config(self, cfg): self.cfg = cfg
    e = E()
    assert S.public_config(e)["bpm_range"] == S.BPM_RANGE_DEFAULT
    assert S.save_config(e, {"bpm_range": "90-180"})["bpm_range"] == "90-180"
    assert S.save_config(e, {"bpm_range": "1-2; rm"})["bpm_range"] == "90-180"   # unknown values ignored


def test_old_failed_estimate_is_listened_again():
    import time as _t
    from vibedeck.audio_features import AudioFeatures
    f = AudioFeatures("", None)
    t = {"artist": "Johnny Horsepower", "title": "Ghost Riders"}
    key = f._key(t)
    f._cache["est:" + key] = {"bpm": None, "camelot": None, "t": _t.time(), "v": 2}   # failed before the fixes
    assert not f.has_estimate(t)
    f._cache["est:" + key] = {"bpm": None, "camelot": None, "t": _t.time(), "v": 4}   # a fresh real miss
    assert f.has_estimate(t)
    f._cache["est:" + key] = {"bpm": 120.0, "camelot": "8A", "t": 0, "v": 2}
    assert f.has_estimate(t)


def test_tv_discovery_answer():
    import socket, time
    from vibedeck import discovery
    assert discovery.answer(b"VIBEDECK?", 5000, "PC-Isma") == b"VIBEDECK 5000 PC-Isma"
    assert discovery.answer(b"hello", 5000, "x") is None
    discovery.PORT = 47899                     # a free port for the test
    assert discovery.start(5001, "Sala")
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(2)
    s.sendto(b"VIBEDECK?", ("127.0.0.1", 47899))
    assert s.recvfrom(64)[0] == b"VIBEDECK 5001 Sala"


def test_pc_auto_update(tmp_path):
    import importlib.util, io, json as _j, zipfile
    from pathlib import Path
    spec = importlib.util.spec_from_file_location("vd_update", Path(__file__).resolve().parent.parent / "scripts" / "update.py")
    up = importlib.util.module_from_spec(spec); spec.loader.exec_module(up)

    root = tmp_path / "install"
    (root / "vibedeck").mkdir(parents=True)
    (root / "vibedeck" / "__init__.py").write_text('__version__ = "0.2.0"\n')
    (root / "config.json").write_text('{"getsongbpm_api_key": "MINE"}')
    (root / "vibedeck-pear.json").write_text('{"token": "MINE"}')
    (root / "notes.txt").write_text("mine")

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        top = "latchdrift-IsmaVibe-Rebel-Edition-abc123/"
        z.writestr(top + "vibedeck/__init__.py", '__version__ = "0.3.0"\n')
        z.writestr(top + "vibedeck/new_module.py", "x = 1\n")
        z.writestr(top + "config.json", '{"getsongbpm_api_key": ""}')          # must never replace yours
        z.writestr(top + "android/app/build.gradle.kts", "android")             # not needed on the PC
        z.writestr(top + "scripts/start-windows.bat", "@echo new")              # the running .bat stays
        z.writestr(top + "../evil.txt", "no")
    n = up.apply_zip(buf.getvalue(), root, expect="v0.3.0")
    assert n == 2 and up.local_version(root) == "0.3.0" and (root / "vibedeck" / "new_module.py").exists()
    assert _j.loads((root / "config.json").read_text())["getsongbpm_api_key"] == "MINE"
    assert "MINE" in (root / "vibedeck-pear.json").read_text() and (root / "notes.txt").read_text() == "mine"
    assert not (root / "android").exists() and not (root / "scripts" / "start-windows.bat").exists()
    assert not (tmp_path / "evil.txt").exists()

    import pytest
    with pytest.raises(ValueError):                                        # tag and files must agree
        up.apply_zip(buf.getvalue(), root, expect="v0.4.0")
    assert up.version_tuple("v0.10.0") > up.version_tuple("0.9.9")
    rel = {"tag_name": "v0.3.0", "zipball_url": "https://api.github.com/repos/x/y/zipball/v0.3.0"}
    assert up.latest("x/y", get=lambda u, t: _j.dumps(rel).encode()) == ("v0.3.0", rel["zipball_url"])
    (root / "config.json").write_text('{"auto_update": false}')
    assert not up.enabled(root)


def test_genre_families_and_neighbours():
    from vibedeck.genres import family_label, genre_fit
    assert family_label("Rock alternativo") == "Rock" and family_label("Latin Music") == "Música latina"
    assert family_label("salsa romántica") == "Salsa" and family_label("Hip hop") == "Hip hop"
    assert genre_fit("Rock", "Rock") == 1.0 and genre_fit("Rock", "Metal") == 0.7
    assert genre_fit("Salsa", "Merengue") == 0.7
    assert genre_fit("Rock", "Salsa") == 0.0 and genre_fit("Rock", "Country") == 0.0
    assert genre_fit("Rock", None) is None and genre_fit("", "Salsa") is None


def test_artist_family_cached_per_artist(tmp_path):
    from vibedeck.genres import Genres
    calls = []

    class R:
        status_code = 200
        def __init__(self, b): self.b = b
        def raise_for_status(self): pass
        def json(self): return self.b

    class S:
        headers = {}
        def get(self, url, params=None, timeout=None):
            calls.append(url)
            if "/artist" in url and "musicbrainz" in url:
                return R({"artists": [{"name": "Héctor Lavoe", "score": 100,
                                       "tags": [{"name": "salsa", "count": 9}, {"name": "latin", "count": 2}]}]})
            return R({})
    g = Genres(tmp_path / "g.json", session=S())
    g._mb_last = 0
    assert g.family_cached("Héctor Lavoe") is None
    assert g.artist_family("Héctor Lavoe", title="El Cantante") == "Salsa"
    n = len(calls)
    assert g.artist_family("Héctor Lavoe, Willie Colón", title="Otra") == "Salsa" and len(calls) == n
    assert Genres(tmp_path / "g.json", session=S()).family_cached("Héctor Lavoe") == "Salsa"


def test_autodj_keep_never_jumps_genre():
    from vibedeck.autodj import AutoDJ

    class Bridge:
        def queue_ids(self): return []

    class Eng:
        filter = "keep"
        bridge = Bridge()
        def __init__(self, res): self.res = res
        def suggestions(self, st): return self.res

    salsa = {"id": "s", "artist": "Grupo Niche", "energy": "same", "match": 95, "gfit": 0.0, "family": "Salsa"}
    country = {"id": "c", "artist": "Johnny Cash", "energy": "same", "match": 90, "gfit": 0.0, "family": "Country"}
    metal = {"id": "m", "artist": "Metallica", "energy": "up", "match": 60, "gfit": 0.7, "family": "Metal"}
    rock = {"id": "r", "artist": "Soda Stereo", "energy": "up", "match": 55, "gfit": 1.0, "family": "Rock"}
    res = {"items": [salsa, country, metal], "_pool": [rock], "current": {"family": "Rock"}}
    dj = AutoDJ(Eng(res))
    st = {"artist": "Los Prisioneros"}
    assert dj._pick(st)["id"] == "r"                 # same family first, even from the reserve
    res["_pool"] = []
    assert dj._pick(st)["id"] == "m"                 # then a neighbour, never salsa or country
    res["items"] = [salsa, country]
    assert dj._pick(st) is None and "same kind of music" in dj.last_error
    Eng.filter = "all"
    assert dj._pick(st) is None                      # without Mantener too: another style never plays
    Eng.filter = "keep"
    res["current"] = {"family": None}                # genre of the song unknown: energy rules as before
    assert dj._pick(st)["id"] == "s"


def test_filter_is_shared_and_remembered(tmp_path):
    import json
    from vibedeck import server
    eng = server.Engine(None, None, None)
    eng.cfg, eng.cfg_path = {}, tmp_path / "config.json"
    assert eng.set_filter("keep") == "keep"
    assert json.loads((tmp_path / "config.json").read_text())["filter"] == "keep"
    try:
        eng.set_filter("salsa")
        assert False
    except ValueError:
        pass


def test_engine_marks_families_without_network():
    from vibedeck import server

    class G:
        def cached(self, isrc, title, artist): return {"main": "Rock alternativo"}
        def family_cached(self, artist): return {"Metallica": "Metal", "Grupo Niche": "Salsa", "Soda Stereo": ""}.get(artist)
        def country_cached(self, artist): return {"Metallica": "US", "Grupo Niche": "CO", "Soda Stereo": "AR"}.get(artist)
        def artist_family(self, *a, **k): raise AssertionError("no network while building")

    eng = server.Engine(None, None, None)
    eng.genres = G()
    cur = {"title": "De música ligera", "artist": "Soda Stereo"}
    pool = [{"artist": "Metallica"}, {"artist": "Grupo Niche"}, {"artist": "Nuevo"}]
    eng._mark_families(cur, pool)
    assert cur["family"] == "Rock" and [p["gfit"] for p in pool] == [0.6, 0.0, None]
    assert cur["country"] == "AR" and [p["country"] for p in pool] == ["US", "CO", None]


def test_tv_audio_stream_reaches_every_deck_and_stops_when_alone():
    import math, struct, threading, time, requests
    from http.server import ThreadingHTTPServer
    from vibedeck import server, tv_audio

    made = []

    class Tone:
        def __init__(self):
            self.i = 0
            self.closed = False
            made.append(self)
        def read(self):
            time.sleep(0.02)
            out = bytearray()
            for _ in range(960):   # 20 ms of a 440 Hz tone
                v = int(8000 * math.sin(2 * math.pi * 440 * self.i / tv_audio.RATE))
                out += struct.pack("<hh", v, v)
                self.i += 1
            return bytes(out)
        def close(self):
            self.closed = True

    eng = server.Engine(None, None, None)
    eng.cfg, eng.demo = {}, True
    eng.tv_audio = tv_audio.AudioHub(Tone, linger=0.3)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), server.make_handler(eng))
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/api/audio/stream"

    def grab(n):
        with requests.get(url, stream=True, timeout=5) as r:
            assert r.headers["X-Audio-Format"] == "s16le;48000;2"
            got = b""
            for piece in r.iter_content(4096):
                got += piece
                if len(got) >= n:
                    return got

    out = {}
    ts = [threading.Thread(target=lambda k=k: out.__setitem__(k, grab(tv_audio.CHUNK * 3))) for k in "ab"]
    [t.start() for t in ts]; [t.join(10) for t in ts]
    assert len(made) == 1                                  # two TVs, one capture
    for k in "ab":
        samples = struct.unpack("<%dh" % (len(out[k]) // 2), out[k])
        assert max(samples) > 7000                            # the tone arrived
    time.sleep(1.5)
    assert eng.tv_audio.listeners() == 0 and made[0].closed  # nobody listening: capture stops
    srv.shutdown()


def test_tv_audio_only_where_pear_plays_on_windows():
    from vibedeck import tv_audio
    assert tv_audio.available() is False or __import__("sys").platform == "win32"


def test_artist_country_from_musicbrainz(tmp_path):
    from vibedeck.genres import Genres, _country

    class R:
        status_code = 200
        def __init__(self, b): self.b = b
        def raise_for_status(self): pass
        def json(self): return self.b

    class S:
        headers = {}
        def get(self, url, params=None, timeout=None):
            if "musicbrainz" in url:
                return R({"artists": [{"name": "Grupo Niche", "score": 100, "country": "CO",
                                       "tags": [{"name": "salsa", "count": 5}]}]})
            return R({})
    g = Genres(tmp_path / "g.json", session=S())
    g._mb_last = 0
    assert g.country_cached("Grupo Niche") is None
    assert g.artist_family("Grupo Niche", title="Cali Pachanguero") == "Salsa"
    assert g.country_cached("Grupo Niche") == "CO"
    g._cache[g._fam_key("Viejo")] = {"fam": "Rock", "at": 9e12}    # saved by 0.4.0: no country yet
    assert g.family_cached("Viejo") is None                        # looked up once more
    assert _country({"country": "XW", "area": {"iso-3166-1-codes": ["PR"]}}) == "PR"
    assert _country({}) == ""


def test_country_filter_uses_the_whole_pool():
    from vibedeck import server
    eng = server.Engine(None, None, None, n_suggestions=2)
    eng.cfg = {}
    pool = [{"id": str(k), "country": c, "match": 90 - k} for k, c in enumerate(["US", "US", "CO", "PR", "CO", ""])]
    res = {"source": "ytmusic", "items": pool[:2], "_pool": pool, "current": {}, "message": ""}
    v = eng.view(res)
    assert "_pool" not in v and [x["id"] for x in v["items"]] == ["0", "1"]
    assert v["countries"] == [["CO", 2], ["US", 2], ["PR", 1]]
    eng.set_country("co")
    v = eng.view(res)
    assert eng.country_filter == "CO" and [x["id"] for x in v["items"]] == ["2", "4"]   # found beyond the screen
    eng.set_country("JP")
    assert eng.view(res)["items"] == [] and "país" in eng.view(res)["message"]
    eng.set_country("")
    assert len(eng.view(res)["items"]) == 2


def test_autodj_prefers_the_country_but_never_stops():
    from vibedeck.autodj import AutoDJ

    class Bridge:
        def queue_ids(self): return []

    class Eng:
        filter, country_filter, bridge = "all", "CO", Bridge()
        def __init__(self, res): self.res = res
        def suggestions(self, st): return self.res

    us = {"id": "u", "artist": "Metallica", "energy": "same", "match": 95, "country": "US"}
    co = {"id": "c", "artist": "Grupo Niche", "energy": "same", "match": 60, "country": "CO"}
    res = {"items": [us], "_pool": [co], "current": {}}
    dj = AutoDJ(Eng(res))
    assert dj._pick({"artist": "x"})["id"] == "c"          # from Colombia, even with a lower match
    res["_pool"] = []
    assert dj._pick({"artist": "x"})["id"] == "u"          # no Colombian artist: the music goes on


def test_country_filter_never_touches_tidal_country(tmp_path):
    import json
    from vibedeck import server
    eng = server.Engine(None, None, None)
    eng.cfg, eng.cfg_path = {"country": "CO"}, tmp_path / "config.json"
    eng.apply_config({"country": "CO"}, force_demo=True)
    assert eng.country_filter == ""                  # TIDAL's market is not a filter
    eng.set_country("PR")
    saved = json.loads((tmp_path / "config.json").read_text())
    assert saved["country"] == "CO" and saved["country_filter"] == "PR"


class _R:
    def __init__(self, b, code=200): self.b, self.status_code = b, code
    def json(self): return self.b
    def raise_for_status(self):
        if self.status_code >= 400: raise __import__("requests").HTTPError(str(self.status_code))


def _wd_session(calls):
    """Wikidata + Wikipedia as they answer for The Verve (shapes checked against the real APIs)."""
    class S:
        headers = {}
        def get(self, url, params=None, timeout=None):
            calls.append((url, (params or {}).get("action")))
            p = params or {}
            if "wikidata.org/w/api.php" in url:
                if p["action"] == "wbsearchentities":
                    return _R({"search": [
                        {"id": "Q1146260", "label": "Verve EP", "description": "álbum de The Verve"},
                        {"id": "Q1124849", "label": "Verve Records", "description": "sello discográfico estadounidense"},
                        {"id": "Q488916", "label": "The Verve", "description": "banda británica de rock"}]})
                if p["action"] == "wbgetentities" and p.get("props") == "claims|sitelinks|labels":
                    t = lambda y: {"mainsnak": {"datavalue": {"value": {"time": f"+{y}-00-00T00:00:00Z"}}}}
                    item = lambda q, **qual: {"mainsnak": {"datavalue": {"value": {"id": q}}},
                                              "qualifiers": {k: [{"datavalue": {"value": {"time": f"+{v}-00-00T00:00:00Z"}}}] for k, v in qual.items()}}
                    return _R({"entities": {"Q488916": {"labels": {"es": {"value": "The Verve"}},
                        "sitelinks": {"eswiki": {"title": "The Verve"}, "enwiki": {"title": "The Verve"}},
                        "claims": {"P31": [item("Q215380")], "P571": [t(1990)], "P495": [item("Q145")],
                                   "P527": [item("Q368354"), item("Q1480135"), item("Q924058", P580="1996", P582="1999")]}}}})
                if p["action"] == "wbgetentities":
                    names = {"Q368354": "Richard Ashcroft", "Q1480135": "Nick McCabe", "Q924058": "B. J. Cole", "Q145": "Reino Unido"}
                    return _R({"entities": {q: {"labels": {"es": {"value": names[q]}}} for q in p["ids"].split("|")}})
                if p["action"] == "wbgetclaims":
                    return _R({"claims": {"P297": [{"mainsnak": {"datavalue": {"value": "gb"}}}]}})
            if "es.wikipedia.org/api/rest_v1/page/summary/The_Verve" in url:
                return _R({"type": "standard", "title": "The Verve", "extract": "The Verve fue una banda británica de rock. " * 30,
                           "content_urls": {"desktop": {"page": "https://es.wikipedia.org/wiki/The_Verve"}}})
            return _R({}, 404)
    return S()


def test_artist_card_from_wikidata_and_wikipedia(tmp_path):
    from vibedeck.artist_info import ArtistInfo
    calls = []

    class G:
        http = _wd_session(calls)
        def _mb(self, *a): raise AssertionError("Wikidata had the members: no MusicBrainz")

    a = ArtistInfo(G(), tmp_path / "a.json").get("The Verve, Richard Ashcroft")
    assert a["found"] and a["qid"] == "Q488916" and a["kind"] == "group"            # not the EP, not the label
    assert a["begin"] == "1990" and a["country"] == "GB" and a["area"] == "Reino Unido"
    assert [m["name"] for m in a["members"]] == ["Nick McCabe", "Richard Ashcroft", "B. J. Cole"]
    assert a["members"][2]["ended"] and a["members"][2]["begin"] == "1996"
    assert a["bio_lang"] == "es" and a["wiki_url"].endswith("/The_Verve") and len(a["bio"]) <= 700
    n = len(calls)
    assert ArtistInfo(G(), tmp_path / "a.json").get("The Verve")["found"] and len(calls) == n   # cached


def test_artist_card_never_shows_musicbrainz_errors(tmp_path):
    from vibedeck.artist_info import ArtistInfo

    class Down:
        headers = {}
        def get(self, *a, **k): raise __import__("requests").ConnectionError("no network")

    class G:
        http = Down()
        _mb_off_until = 9e12          # MusicBrainz resting after a 503
        def _mb(self, *a): raise AssertionError("must not wait for a resting MusicBrainz")

    ai = ArtistInfo(G(), tmp_path / "a.json")
    a = ai.get("Nadie")
    assert a == {"found": False, "name": "Nadie"} and "nadie" not in ai._cache       # no error text, retried next tap


def test_heartbeat_once_a_day_with_a_random_install_number(tmp_path):
    from vibedeck.heartbeat import Heartbeat
    clock = [1_000_000.0]
    hb = Heartbeat(tmp_path / "vibedeck-id.json", "rebel", "9.9.9", now=lambda: clock[0])
    first = hb.due()
    assert first["due"] and first["url"].startswith("https://vibedeck-latchdrift.goatcounter.com/count?p=/rebel/")
    assert "t=rebel%209.9.9" in first["url"]
    assert hb.due() == {"due": False}                     # a second screen right after: nothing
    clock[0] += 23 * 3600
    assert hb.due() == {"due": False}
    again = Heartbeat(tmp_path / "vibedeck-id.json", "rebel", "9.9.9", now=lambda: clock[0])
    clock[0] += 2 * 3600                                    # 25 h later, after a restart: due again
    second = again.due()
    assert second["due"] and second["url"].split("&")[0] == first["url"].split("&")[0]   # same install number
    import json
    saved = json.loads((tmp_path / "vibedeck-id.json").read_text())
    assert set(saved) == {"id", "last"} and len(saved["id"]) == 16    # nothing else is kept


def test_heartbeat_off_in_demo():
    from vibedeck import server
    eng, srv = server.build(server.load_config(__import__("pathlib").Path("/nonexistent.json")) | {"port": 0, "host": "127.0.0.1"}, demo=True)
    assert eng.heartbeat is None
    srv.server_close()


def test_explore_country_finds_ranks_and_caches(tmp_path):
    import time
    from vibedeck.explore import CountryExplorer, same_artist
    assert same_artist("Mohammed Abdu", "Mohammed Abdu, Rabeh Saqer")
    assert same_artist("Rabeh Saqer", "Mohammed Abdu & Rabeh Saqer")
    assert not same_artist("Abdu", "Abdul Majeed Abdullah")
    assert same_artist("محمد عبده", "محمد عبده")                     # names in other scripts

    class Cat:
        def search_tracks(self, q, limit=10):
            return [{"id": f"{q}-{i}", "title": f"Song {i}", "artist": q if i != 1 else "Someone Else"}
                    for i in range(5)]
    enriched = []
    def enrich(ts):
        for t in ts:
            t["bpm"] = 120 + len(enriched)
            enriched.append(t["id"])
    done = []
    ex = CountryExplorer(Cat(), enrich, tmp_path / "explore.json", on_progress=lambda: done.append(1),
                         artist_source=lambda cc: ["Mohammed Abdu", "Rabeh Saqer"])
    assert ex.status("SA")["phase"] == "idle"
    ex.start("SA")
    for _ in range(100):
        if ex.status("SA")["phase"] == "done":
            break
        time.sleep(.02)
    st = ex.status("SA")
    assert st == {"cc": "SA", "phase": "done", "songs": 6, "artists": 2}       # 3 per artist, never "Someone Else"
    tracks = ex.tracks("SA")
    assert all(t["country"] == "SA" and t["bpm"] for t in tracks)
    assert not any(t["artist"] == "Someone Else" for t in tracks)
    assert done                                                                # the decks were told
    again = CountryExplorer(Cat(), enrich, tmp_path / "explore.json", artist_source=lambda cc: 1 / 0)
    assert again.status("SA")["phase"] == "done" and len(again.tracks("SA")) == 6   # from the file, no new search


def test_explore_items_ranked_for_the_playing_song_and_autodj_uses_them():
    import time
    from vibedeck import server
    eng, srv = server.build(server.load_config(__import__("pathlib").Path("/nonexistent.json")) | {"port": 0, "host": "127.0.0.1"}, demo=True)
    try:
        eng.set_country("SA")
        for _ in range(200):
            if eng.explorer.status("SA")["phase"] == "done":
                break
            time.sleep(.05)
        st = eng.bridge.state()
        res = eng.suggestions(st, refresh=True)
        assert eng.explorer.status("SA")["songs"] > 0
        # with the playing song's style known, the country's songs of that style are ranked for it
        res["current"]["family"] = "Pop"
        eng.genres.family_cached = lambda a: "Pop"
        got = eng.explore_items(res)
        assert got and all(i["country"] == "SA" and i.get("explored") for i in got)
        assert all(i["title"] != st["title"] for i in got)                     # never the song that's playing
        scores = [i["match"] for i in got]
        assert scores == sorted(scores, reverse=True)                          # closest fit first
        # style unknown: the famous names (any style) aren't used, the song's own radio is
        res["current"]["family"] = None
        assert eng.explore_items(res) == []
    finally:
        eng.set_country("")
        srv.server_close()


def test_favorites_add_remove_keep_order_and_survive_restart(tmp_path):
    import pytest
    from vibedeck.favorites import Favorites
    f = Favorites(tmp_path / "fav.json")
    f.add({"id": "1", "title": "A", "artist": "X", "bpm": 120, "junk": "no"})
    f.add({"id": "2", "title": "B", "artist": "Y"})
    f.add({"id": "1", "title": "A", "artist": "X"})                 # again: moves to the top, no duplicate
    assert f.ids() == ["1", "2"] and "junk" not in f.list()[0]
    with pytest.raises(ValueError):
        f.add({"title": "no id"})
    rev = f.rev
    assert f.remove("2") and not f.remove("2") and f.rev == rev + 1
    assert Favorites(tmp_path / "fav.json").ids() == ["1"]          # kept on disk


# ------------------------------------------------ YouTube Music on this device
class FakeMB:
    """Stands in for MediaBridge.kt: a player app that only obeys one method.
    tidal=True: the TIDAL app (numeric ids, its own set of methods)."""
    def __init__(self, accepts="search", tidal=False):
        self.accepts = accepts
        self.tidal = tidal
        pkg = "com.aspiro.tidal" if tidal else "com.google.android.apps.youtube.music"
        self.s = {"access": True, "app_installed": True, "volume": 40, "package": pkg,
                  "state": "PLAYING", "title": "Enter Sandman", "artist": "Metallica", "album": "",
                  "art": "", "duration_ms": 330000, "position_ms": 100000, "actions": 0}
        self.tries = []
        self.cmds = []
        self.app = ""

    def setApp(self, pkg):
        self.app = pkg

    def state(self):
        import json as _j
        return _j.dumps(self.s)

    def hasAccess(self):
        return True

    def command(self, action, value):
        self.cmds.append((action, value))
        return True

    def playTrack(self, method, tid, title, artist, album):
        self.tries.append(method)
        refused = ("scheme", "link", "uri_tidal", "uri_web") if self.tidal else ("link", "uri_web")
        if method in refused:
            return False
        if method == self.accepts:
            self.s.update(title=title, artist=artist, position_ms=0, state="PLAYING", duration_ms=200000)
        return True


def _bridge(mb, **kw):
    from vibedeck import android_bridge as ab
    ab.WAIT.update({m: 0.9 for m in ab.WAIT})
    if getattr(mb, "tidal", False):
        kw.setdefault("app", ab.TIDAL)
    return ab.AndroidBridge(mb=mb, start=False, **kw)


def test_android_finds_and_remembers_method():
    mb, saved = FakeMB(accepts="intent"), []
    b = _bridge(mb, on_method=saved.append)
    assert b.play({"id": "aaaaaaaaaa1", "title": "Fuel", "artist": "Metallica"})
    assert mb.tries == ["search", "link", "uri_web", "intent"]
    assert b.method == "intent" and saved == ["intent"]
    mb.tries.clear()
    assert b.play({"id": "aaaaaaaaaa2", "title": "One", "artist": "Metallica"})
    assert mb.tries == ["intent"]          # straight to what worked


def test_android_queue_and_end_of_song():
    mb = FakeMB(accepts="search")
    b = _bridge(mb, resolver=lambda a, t: {"id": "aaaaaaaaa77", "title": t, "artist": a, "cover": "c.jpg"})
    b.enqueue_tidal("aaaaaaaaaa5", "end", title="Fuel", artist="Metallica")
    b.enqueue_tidal("aaaaaaaaaa6", "next", title="One", artist="Metallica")
    assert b.upcoming_ids() == ["aaaaaaaaaa6", "aaaaaaaaaa5"]
    st = b.state()
    assert st["from_queue"] and st["queue_left"] == 2 and st["next"][0]["title"] == "One"
    q = b.queue_list()
    assert [i["n"] for i in q["items"]] == [1, 2, 3] and q["current"] == 1
    b.tick(json.loads(mb.state()))                 # middle of the song: nothing happens
    assert not b.busy and mb.tries == []
    mb.s["position_ms"] = 329000                   # the last second
    b.tick(json.loads(mb.state()))
    for _ in range(40):
        if not b.busy:
            break
        time.sleep(0.05)
    assert mb.s["title"] == "One" and b.upcoming_ids() == ["aaaaaaaaaa5"]
    assert b.state()["tidal_id"] == "aaaaaaaaaa6"            # the song IsmaVibe started keeps its id


def test_android_tidal_jumps_on_its_own():
    mb = FakeMB(accepts="search")
    b = _bridge(mb)
    b.enqueue_tidal("aaaaaaaaaa6", "end", title="One", artist="Metallica")
    mb.s["position_ms"] = 325000
    b.tick(json.loads(mb.state()))                 # 5 s left: wait
    assert not b.busy
    mb.s.update(title="Some Radio Song", artist="Other", position_ms=500)
    b.tick(json.loads(mb.state()))                 # TIDAL moved on by itself: ours goes first
    for _ in range(40):
        if not b.busy:
            break
        time.sleep(0.05)
    assert mb.s["title"] == "One"


def test_android_next_and_controls():
    mb = FakeMB()
    b = _bridge(mb)
    b.control("next")
    assert mb.cmds == [("next", 0.0)]              # empty queue, no picker: TIDAL's own next
    b.control("volume", 55)
    assert mb.cmds[-1] == ("volume", 55.0)


def test_android_same_title():
    from vibedeck.android_bridge import same_title
    assert same_title("Enter Sandman", "Enter Sandman (Remastered 2021)")
    assert not same_title("One", "Fuel")


def test_android_skip_feedback_and_no_double_skip():
    mb = FakeMB(accepts="search")
    b = _bridge(mb)
    b.enqueue_tidal("aaaaaaaaaa6", "end", title="One", artist="Metallica")
    r = b.control("next")
    assert r["starting"] and r["title"] == "One"
    r2 = b.control("next")                         # tapped again while it starts
    assert r2.get("busy") and ("next", 0.0) not in mb.cmds   # TIDAL's own next was NOT pressed
    for _ in range(40):
        if not b.busy:
            break
        time.sleep(0.05)
    assert mb.s["title"] == "One"


def test_android_artist_dash_title_lookup():
    seen = []

    def resolver(a, t):
        seen.append((a, t))
        return {"id": "aaaaaaaaaa9", "title": "Raga Bhairav", "artist": "Charanjit Singh"} if a == "Charanjit Singh" else None
    mb = FakeMB()
    mb.s.update(title="Charanjit Singh - Raga Bhairav", artist="Raj")
    b = _bridge(mb, resolver=resolver)
    b.state()
    for _ in range(40):
        if b.state()["tidal_id"]:
            break
        time.sleep(0.05)
    assert b.state()["tidal_id"] == "aaaaaaaaaa9" and ("Charanjit Singh", "Raga Bhairav") in seen


def test_android_next_with_empty_queue_takes_best_pick_and_previous_goes_back():
    mb = FakeMB(accepts="search")
    b = _bridge(mb, picker=lambda st: {"id": "aaaaaaaaa42", "title": "Fuel", "artist": "Metallica"})
    b.history = [{"id": "aaaaaaaaaa1", "title": "Enter Sandman", "artist": "Metallica"}]
    r = b.control("next")
    assert r["starting"] and r["title"] == "Fuel"
    for _ in range(40):
        if not b.busy:
            break
        time.sleep(0.05)
    assert mb.s["title"] == "Fuel"
    mb.s["position_ms"] = 20000
    assert b.control("previous").get("restart") and mb.cmds[-1] == ("seek", 0.0)
    mb.s["position_ms"] = 1000
    r = b.control("previous")
    assert r["starting"] and r["title"] == "Enter Sandman"
    for _ in range(40):
        if not b.busy:
            break
        time.sleep(0.05)
    assert mb.s["title"] == "Enter Sandman" and b.upcoming_ids() == ["aaaaaaaaa42"]


def test_android_uses_youtube_music_media_id():
    mb = FakeMB()
    mb.s["media_id"] = "dQw4w9WgXcQ"
    b = _bridge(mb)
    assert b.state()["tidal_id"] == "dQw4w9WgXcQ"
    try:
        b.enqueue_tidal("123", "end", title="x")
        assert False, "short ids are not YouTube ids"
    except ValueError:
        pass


def test_android_learns_media_id_format_and_plays_by_id():
    mb = FakeMB(accepts="media_id")
    tried = []
    orig = mb.playTrack

    def play(method, ident, title, artist, album):
        tried.append((method, ident))
        if method == "media_id":
            mb.s.update(title=title, artist=artist, position_ms=0, media_id=ident)
            return True
        return orig(method, ident, title, artist, album)
    mb.playTrack = play
    mb.s.update(title="Crying Fire", artist="Avatar", media_id="ytm:AAAAAAAAAA1")
    b = _bridge(mb, resolver=lambda a, t: {"id": "AAAAAAAAAA1", "title": t, "artist": a})
    for _ in range(40):
        if b.state()["tidal_id"]:
            break
        time.sleep(0.05)
    assert b.state()["tidal_id"] == "AAAAAAAAAA1" and b.mid_tpl == "ytm:{id}"
    assert b.play({"id": "BBBBBBBBBB2", "title": "Fuel", "artist": "Metallica"})
    assert tried[0] == ("media_id", "ytm:BBBBBBBBBB2") and b.method == "media_id"
    assert b.state()["tidal_id"] == "BBBBBBBBBB2"     # read straight from the media id now


def test_android_open_buttons_call_the_app():
    calls = []
    mb = FakeMB()
    mb.openApp = lambda: calls.append("app")
    mb.openAccessSettings = lambda: calls.append("access")
    b = _bridge(mb)
    b.open_app(); b.open_access()
    assert calls == ["app", "access"]


def test_android_pick_is_lenient_but_safe():
    from vibedeck.android_bridge import pick
    cands = [{"id": "AAAAAAAAAA1", "title": "Pain Remains III: In a Sea of Fire", "artist": "Lorna Shore, Someone"},
             {"id": "AAAAAAAAAA2", "title": "Other", "artist": "Lorna Shore"}]
    assert pick(cands, "Lorna Shore", "Pain Remains III: In a Sea of Fire")["id"] == "AAAAAAAAAA1"
    assert pick([{"id": "AAAAAAAAAA3", "title": "Pain Remains III: In a Sea of Fire", "artist": "LORNA SHORE (Official)"}],
                "Lorna Shore", "Pain Remains III: In a Sea of Fire")["id"] == "AAAAAAAAAA3"
    assert pick([{"id": "AAAAAAAAAA4", "title": "Totally Different", "artist": "Nobody"}], "Lorna Shore", "Pain") is None


def test_android_lookup_reports_what_it_got():
    mb = FakeMB()
    mb.s.update(title="Song X", artist="Band Y")
    b = _bridge(mb, resolver=lambda a, t: [{"id": "AAAAAAAAAA5", "title": "Unrelated", "artist": "Other"}])
    b.state()
    for _ in range(40):
        if b.last_lookup:
            break
        time.sleep(0.05)
    assert "got: Other - Unrelated" in b.last_lookup


def test_estimates_that_learn_nothing_do_not_refresh_forever():
    """A song no one can estimate (no analyzer on the phone, no preview) must not
    make the suggestions rebuild and redraw every couple of seconds."""
    from vibedeck.server import Engine, LastFm

    class Bridge:
        def queue_ids(self): return set()

    class Tidal:
        enabled = True
        def get_track(self, tid): return {"title": "T", "artist": "A", "isrc": "X"}
        def similar(self, tid, limit=20): return []

    class Feats:
        can_estimate = True
        calls = 0
        def enrich(self, tracks): pass
        def has_estimate(self, t): return False      # never stores anything
        def estimate(self, t): Feats.calls += 1

    e = Engine(Bridge(), Tidal(), LastFm(""), 8)
    e.features = Feats()
    e.auto_match = True
    st = {"tidal_id": "1", "title": "T", "artist": "A", "next": []}
    rev = e.match_rev
    for _ in range(5):
        e.suggestions(st, refresh=True)
        time.sleep(0.05)
    assert Feats.calls == 1 and e.match_rev == rev


# ---- TIDAL on this device (same bridge, the TIDAL app) ----

def test_tidal_parsing():
    doc = {
        "data": [{"id": "77", "type": "tracks",
                  "attributes": {"title": "Song", "bpm": 120, "key": "A", "keyScale": "MINOR",
                                 "duration": "PT3M21S", "popularity": 0.8, "toneTags": ["warm"]},
                  "relationships": {"artists": {"data": [{"id": "a1", "type": "artists"}]},
                                    "albums": {"data": [{"id": "al1", "type": "albums"}]}}}],
        "included": [
            {"id": "a1", "type": "artists", "attributes": {"name": "Artist"}},
            {"id": "al1", "type": "albums", "attributes": {"title": "Album"},
             "relationships": {"coverArt": {"data": [{"id": "art1", "type": "artworks"}]}}},
            {"id": "art1", "type": "artworks", "attributes": {"files": [
                {"href": "https://x/160.jpg", "meta": {"width": 160}},
                {"href": "https://x/640.jpg", "meta": {"width": 640}}]}},
        ]}
    tc = TidalClient("id", "secret")
    tc._get = lambda path, params=None: doc
    t = tc.get_track("77")
    assert t["artist"] == "Artist" and t["album"] == "Album"
    assert t["cover"] == "https://x/640.jpg" and t["duration"] == 201
    assert _iso_duration("PT45S") == 45


def test_sonos_helpers_and_enqueue():
    uri = "x-sonos-http:track%2f12345.flac?sid=174&flags=8224&sn=7"
    assert tidal_id_from_uri(uri) == "12345"
    assert tidal_id_from_uri("x-sonos-spotify:abc?sid=12") is None
    assert hms_to_s("0:03:21") == 201

    calls = {}
    meta = ('<DIDL-Lite><item><desc id="cdudn" nameSpace="x">SA_RINCON44551_X_#Svc44551-0-Token'
            '</desc></item></DIDL-Lite>')

    class FakeAV:
        def AddURIToQueue(self, args):
            calls.update(dict(args))
            return {"FirstTrackNumberEnqueued": 4}

    coord = SimpleNamespace(
        avTransport=FakeAV(), player_name="Sala", ip_address="1.2.3.4", volume=20, group=None,
        get_current_track_info=lambda: {"uri": uri, "metadata": meta, "playlist_position": "3",
                                        "title": "T", "artist": "A", "album": "",
                                        "album_art": "", "position": "0:00:10",
                                        "duration": "0:03:00"},
        get_current_transport_info=lambda: {"current_transport_state": "PLAYING"},
        get_current_media_info=lambda: {"uri": "x-rincon-queue:RINCON_X#0"},
        get_queue=lambda **k: [],
        play_from_queue=lambda i: calls.setdefault("played", i),
    )
    b = SonosBridge()
    b.coordinator = lambda: coord
    r = b.enqueue_tidal("999", "next", title="New & <Song>")
    assert calls["EnqueuedURI"] == "x-sonos-http:track%2f999.flac?sid=174&flags=8224&sn=7"
    assert calls["DesiredFirstTrackNumberEnqueued"] == 4 and calls["EnqueueAsNext"] == 1
    assert "New &amp; &lt;Song&gt;" in calls["EnqueuedURIMetaData"]
    assert "Svc44551-0-Token" in calls["EnqueuedURIMetaData"]
    assert r["position"] == 4
    b.enqueue_tidal("999", "now")
    assert calls["played"] == 3


def test_android_finds_and_remembers_method_tidal():
    mb, saved = FakeMB(accepts="intent", tidal=True), []
    b = _bridge(mb, on_method=saved.append)
    assert b.play({"id": "1", "title": "Fuel", "artist": "Metallica"})
    assert mb.tries == ["search", "uri_tidal", "uri_web", "scheme", "link", "intent"]
    assert b.method == "intent" and saved == ["intent"]
    mb.tries.clear()
    assert b.play({"id": "2", "title": "One", "artist": "Metallica"})
    assert mb.tries == ["intent"]          # straight to what worked


def test_android_queue_and_end_of_song_tidal():
    mb = FakeMB(accepts="search", tidal=True)
    b = _bridge(mb, resolver=lambda a, t: {"id": "77", "title": t, "artist": a, "cover": "c.jpg"})
    b.enqueue_tidal("5", "end", title="Fuel", artist="Metallica")
    b.enqueue_tidal("6", "next", title="One", artist="Metallica")
    assert b.upcoming_ids() == ["6", "5"]
    st = b.state()
    assert st["from_queue"] and st["queue_left"] == 2 and st["next"][0]["title"] == "One"
    q = b.queue_list()
    assert [i["n"] for i in q["items"]] == [1, 2, 3] and q["current"] == 1
    b.tick(json.loads(mb.state()))                 # middle of the song: nothing happens
    assert not b.busy and mb.tries == []
    mb.s["position_ms"] = 329000                   # the last second
    b.tick(json.loads(mb.state()))
    for _ in range(40):
        if not b.busy:
            break
        time.sleep(0.05)
    assert mb.s["title"] == "One" and b.upcoming_ids() == ["5"]
    assert b.state()["tidal_id"] == "6"            # the song IsmaVibe started keeps its id


def test_android_tidal_jumps_on_its_own_tidal():
    mb = FakeMB(accepts="search", tidal=True)
    b = _bridge(mb)
    b.enqueue_tidal("6", "end", title="One", artist="Metallica")
    mb.s["position_ms"] = 325000
    b.tick(json.loads(mb.state()))                 # 5 s left: wait
    assert not b.busy
    mb.s.update(title="Some Radio Song", artist="Other", position_ms=500)
    b.tick(json.loads(mb.state()))                 # TIDAL moved on by itself: ours goes first
    for _ in range(40):
        if not b.busy:
            break
        time.sleep(0.05)
    assert mb.s["title"] == "One"


def test_android_skip_feedback_and_no_double_skip_tidal():
    mb = FakeMB(accepts="search", tidal=True)
    b = _bridge(mb)
    b.enqueue_tidal("6", "end", title="One", artist="Metallica")
    r = b.control("next")
    assert r["starting"] and r["title"] == "One"
    r2 = b.control("next")                         # tapped again while it starts
    assert r2.get("busy") and ("next", 0.0) not in mb.cmds   # TIDAL's own next was NOT pressed
    for _ in range(40):
        if not b.busy:
            break
        time.sleep(0.05)
    assert mb.s["title"] == "One"


def test_android_artist_dash_title_lookup_tidal():
    seen = []

    def resolver(a, t):
        seen.append((a, t))
        return {"id": "9", "title": "Raga Bhairav", "artist": "Charanjit Singh"} if a == "Charanjit Singh" else None
    mb = FakeMB(tidal=True)
    mb.s.update(title="Charanjit Singh - Raga Bhairav", artist="Raj")
    b = _bridge(mb, resolver=resolver)
    b.state()
    for _ in range(40):
        if b.state()["tidal_id"]:
            break
        time.sleep(0.05)
    assert b.state()["tidal_id"] == "9" and ("Charanjit Singh", "Raga Bhairav") in seen


def test_android_next_with_empty_queue_takes_best_pick_and_previous_goes_back_tidal():
    mb = FakeMB(accepts="search", tidal=True)
    b = _bridge(mb, picker=lambda st: {"id": "42", "title": "Fuel", "artist": "Metallica"})
    b.history = [{"id": "1", "title": "Enter Sandman", "artist": "Metallica"}]
    r = b.control("next")
    assert r["starting"] and r["title"] == "Fuel"
    for _ in range(40):
        if not b.busy:
            break
        time.sleep(0.05)
    assert mb.s["title"] == "Fuel"
    mb.s["position_ms"] = 20000
    assert b.control("previous").get("restart") and mb.cmds[-1] == ("seek", 0.0)
    mb.s["position_ms"] = 1000
    r = b.control("previous")
    assert r["starting"] and r["title"] == "Enter Sandman"
    for _ in range(40):
        if not b.busy:
            break
        time.sleep(0.05)
    assert mb.s["title"] == "Enter Sandman" and b.upcoming_ids() == ["42"]


# ---- one app, four modes ----

def test_player_modes_and_first_run(monkeypatch):
    from vibedeck import server as S
    monkeypatch.setattr(S, "on_android", lambda: True)
    assert S.player_mode({"player": "android"}) == "tidal"          # IsmaVibe for Sonos 0.11/0.12 configs
    assert S.player_mode({"player": "ytmusic"}) == "ytmusic"
    assert S.player_mode({}) == "sonos"
    assert not S.mode_chosen({})                                     # fresh install: ask first
    assert S.mode_chosen({"tidal_client_id": "a", "tidal_client_secret": "b"})   # old Sonos install
    assert S.mode_chosen({"player": "pear"})
    monkeypatch.setattr(S, "on_android", lambda: False)
    assert S.player_mode({"player": "ytmusic"}) == "pear"            # a PC can't drive a phone app
    assert S.player_mode({"player": "tidal"}) == "sonos"


def test_switching_mode_rebuilds_player_and_catalog(tmp_path, monkeypatch):
    from vibedeck import server as S
    from vibedeck import android_bridge as ab
    monkeypatch.setattr(S, "on_android", lambda: True)
    monkeypatch.setattr(ab, "_mb", lambda app: FakeMB(tidal=app is ab.TIDAL))
    cfg = S.load_config(tmp_path / "config.json")
    cfg["player"] = "ytmusic"
    e = S.Engine(None, None, S.LastFm(""), 8)
    e.cfg_path = str(tmp_path / "config.json")
    e.apply_config(cfg)
    assert e.mode == "ytmusic" and e.bridge.app is ab.YTMUSIC and e.tidal.source == "ytmusic"
    out = S.save_config(e, {"player": "tidal"})
    assert out["player"] == "tidal" and e.bridge.app is ab.TIDAL and type(e.tidal).__name__ == "TidalClient"
    assert not out["configured"]                    # TIDAL modes still need the TIDAL keys
    assert "TIDAL keys" in e._no_suggestions()
    assert S.save_config(e, {"player": "nope"})["player"] == "tidal"    # unknown modes are ignored
    assert out["modes"] == ["sonos", "tidal", "ytmusic", "pear"]


def test_notification_summary_shows_dj_now_and_next():
    import time as _t
    from vibedeck.demo import DemoBridge, DemoTidal
    from vibedeck.autodj import AutoDJ
    from vibedeck.server import Engine, LastFm
    b = DemoBridge()
    e = Engine(b, DemoTidal(), LastFm(""))
    e.mode = "sonos"
    e.autodj = AutoDJ(e, "always")
    n = e.notice()
    st = b.state()
    assert n["title"] == st["title"] and n["autodj"] == "always" and n["mode"] == "sonos"
    if st["next"]:
        assert n["next"]["title"] == st["next"][0]["title"] and n["next_by"] == "queue"
    b.queue = b.queue[: b.pos]                       # nothing queued after this song
    e.notice()
    for _ in range(50):
        if getattr(e, "_notice_pick", None):
            break
        _t.sleep(0.05)
    n = e.notice()
    assert n["next"] is None or n["next_by"] == "dj"
    e.autodj.set_mode("off")
    assert e.notice()["next"] is None                # Auto-DJ off: IsmaVibe won't pick the next one


def test_android_song_the_app_refuses_is_skipped_not_retried():
    """TIDAL obeys 'search', but one song never starts: IsmaVibe must not
    open TIDAL in front (link/scheme/intent) nor retry it forever; it skips it
    and plays the next suggestion."""
    import time as _t

    class Picky(FakeMB):
        def playTrack(self, method, tid, title, artist, album):
            self.tries.append(method)
            if method == "search" and tid != "666":
                self.s.update(title=title, artist=artist, position_ms=0, state="PLAYING", duration_ms=200000)
            return True

    mb = Picky(accepts="search", tidal=True)
    picks = iter([{"id": "222", "title": "Fuel", "artist": "Metallica"}])
    b = _bridge(mb, method="search", picker=lambda st: next(picks, None))
    b.enqueue_tidal("666", title="Promises (Skrillex & Nero Remix)", artist="NERO")
    b._advance_async()
    for _ in range(80):
        if not b.busy:
            break
        _t.sleep(0.05)
    assert not b.busy
    assert not any(m in ("scheme", "link", "intent") for m in mb.tries)    # TIDAL never thrown in front
    assert mb.s["title"] == "Fuel"                                          # moved on to the next pick
    assert "666" in b.skipped and "666" in b.queue_ids() and not b.queue and not b.error


def test_android_remix_credited_to_other_artist_counts_as_started():
    mb = FakeMB(accepts="search", tidal=True)
    b = _bridge(mb, method="search")
    real = mb.playTrack

    def credited(method, tid, title, artist, album):
        ok = real(method, tid, title, artist, album)
        mb.s["artist"] = "Skrillex"           # TIDAL credits the remixer
        return ok
    mb.playTrack = credited
    assert b.play({"id": "7", "title": "Promises (Skrillex & Nero Remix)", "artist": "NERO"})


# ---- the narrator ----

def test_narrator_lineup_for_the_song_year():
    from vibedeck.narrator import Facts
    members = [
        {"name": "Jon Bon Jovi", "begin": "1983", "end": "", "ended": False, "roles": ["lead vocals", "original"]},
        {"name": "Tico Torres", "begin": "1983", "end": "", "ended": False, "roles": ["drums (drum set)"]},
        {"name": "Alec John Such", "begin": "1983", "end": "1994", "ended": True, "roles": ["bass guitar"]},
        {"name": "Hugh McDonald", "begin": "1994", "end": "", "ended": False, "roles": ["bass guitar"]},
    ]
    lu = Facts.lineup_for(members, 1995)
    assert lu == {"vocals": ["Jon Bon Jovi"], "drums": ["Tico Torres"], "bass": ["Hugh McDonald"]}
    assert Facts.lineup_for(members, 1986)["bass"] == ["Alec John Such"]


def test_narrator_script_spanish_and_english():
    from datetime import datetime
    from functools import partial
    from vibedeck import narrator
    from vibedeck.narrator import clean_title
    script = partial(narrator.script, now=datetime(2000, 1, 1, 10))     # a 5-year-old song: no "classic" talk here
    facts = {"year": 1995, "kind": "group",
             "lineup": {"vocals": ["Jon Bon Jovi"], "drums": ["Tico Torres"], "bass": ["Hugh McDonald"]}}
    song = {"title": "These Days", "artist": "Bon Jovi", "bpm": 90, "genre": "Rock"}
    es = script(song, facts, "es", prev_bpm=124, upcoming=False)
    assert "Bon Jovi, «These Days», del 95." in es
    assert "Jon Bon Jovi a la voz, Tico Torres en la batería y Hugh McDonald en el bajo." in es
    assert "Rock de los noventa, a medio tiempo, unos 90 BPM." in es
    assert es.startswith(("Bajamos un cambio…", "Vamos con algo más tranquilo", "Respiramos un poco…"))
    en = script(song, facts, "en", prev_bpm=124, upcoming=False)
    assert 'Bon Jovi, "These Days", from ’95.' in en
    assert "Jon Bon Jovi on vocals, Tico Torres on drums and Hugh McDonald on bass." in en
    assert "Mid-tempo nineties rock, about 90 BPM." in en
    # same song, same words; unknowns are left out; tags are cleaned
    assert script(song, facts, "es", prev_bpm=124, upcoming=False) == es
    bare = script({"title": "Drop It (Original Mix)", "artist": "KillaGraham", "bpm": 140, "genre": "Electrónica"}, {}, "en", upcoming=False)
    assert '"Drop It".' in bare and "on drums" not in bare and "High-energy electronic, about 140 BPM." in bare
    assert clean_title("Promises (feat. Nero)") == ("Promises", "Nero")
    assert clean_title("Smells Like Teen Spirit - 2009 Remaster")[0] == "Smells Like Teen Spirit"
    assert clean_title("Promises (Skrillex & Nero Remix)")[0] == "Promises (Skrillex & Nero Remix)"
    # half/double time counts as the same groove
    assert script(song, facts, "en", prev_bpm=180, upcoming=False).startswith(("Keeping the groove going", "Same vibe, next track", "Holding that rhythm"))


def test_narration_endpoint_text_and_duck(tmp_path):
    from vibedeck.demo import DemoBridge, DemoTidal
    from vibedeck.server import Engine, LastFm
    from vibedeck.narrator import Facts

    class FakeGenres:
        def get(self, isrc, title, artist):
            return {"main": "Rock", "subs": []}
    e = Engine(DemoBridge(), DemoTidal(), LastFm(""))
    e.mode, e.features, e.genres, e.demo = "sonos", None, FakeGenres(), False
    e.facts = Facts(FakeGenres())          # no MusicBrainz here: facts stay empty
    e.narr_cfg, e._narr, e.kokoro = {"voice": "system", "es": "", "en": ""}, {}, None
    n = e.narrated("es")
    st = e.bridge.state()
    assert st["title"] in n["text"] and n["audio"] == "" and "Rock" in n["text"]
    assert e.narrated("en")["text"].startswith(("This is IsmaVibe", "Here we go", "Listen up", "Let's get started"))
    vol = st["volume"]
    assert e.duck(True)["ok"] and e.bridge.state()["volume"] < vol
    assert e.duck(True)["ok"] is False                     # already down: never lower it twice
    assert e.duck(False)["ok"] and e.bridge.state()["volume"] == vol
    # with Kokoro chosen but no Kokoro here (the app), it says so: the phone makes Michael itself
    e.narr_cfg["voice"] = "kokoro"
    n = e.narrated("en")
    assert n["voice"] == "kokoro" and n["audio"] == ""


def test_narrator_facts_from_musicbrainz_answers():
    """The same shapes MusicBrainz answers with (recording search, artist + artist-rels)."""
    from vibedeck.narrator import Facts

    class MB:
        calls = []

        def _mb(self, path, params):
            self.calls.append(path)
            if path == "/recording":
                return {"recordings": [
                    {"score": 100, "first-release-date": "1995-06-27",
                     "artist-credit": [{"artist": {"id": "bj", "name": "Bon Jovi"}}]},
                    {"score": 95, "first-release-date": "1996-03-01",
                     "artist-credit": [{"artist": {"id": "bj", "name": "Bon Jovi"}}]},
                    {"score": 90, "first-release-date": "1980",
                     "artist-credit": [{"artist": {"id": "x", "name": "Somebody Else"}}]}]}
            if path == "/artist/bj":
                rel = lambda n, attrs, b, e="": {"type": "member of band", "direction": "backward",  # noqa: E731
                                                  "artist": {"name": n}, "attributes": attrs,
                                                  "begin": b, "end": e, "ended": bool(e)}
                return {"type": "Group", "relations": [
                    rel("Jon Bon Jovi", ["original", "lead vocals", "guitar"], "1983"),
                    rel("Tico Torres", ["original", "drums (drum set)"], "1983"),
                    rel("Alec John Such", ["original", "bass guitar"], "1983", "1994-11"),
                    rel("Hugh McDonald", ["bass guitar"], "1994", "2016"),
                    {"type": "tribute", "direction": "backward", "artist": {"name": "Cover Band"}}]}
            raise AssertionError(path)
    mb = MB()
    f = Facts(mb)
    fx = f.get("These Days", "Bon Jovi")
    assert fx == {"year": 1995, "kind": "group",
                  "lineup": {"vocals": ["Jon Bon Jovi"], "drums": ["Tico Torres"], "bass": ["Hugh McDonald"]}}
    n = len(mb.calls)
    f.get("These Days", "Bon Jovi")
    assert len(mb.calls) == n                      # cached: MusicBrainz isn't asked again


def test_narrator_announces_the_next_song():
    from datetime import datetime
    from functools import partial
    from vibedeck import narrator
    script = partial(narrator.script, now=datetime(2000, 1, 1, 10))
    facts = {"year": 1995, "kind": "group", "lineup": {"vocals": ["Jon Bon Jovi"], "drums": [], "bass": []}}
    t = script({"title": "These Days", "artist": "Bon Jovi", "bpm": 90, "genre": "Rock"}, facts, "en", prev_bpm=124)
    lead = t.split(":")[0]
    assert lead.split(",")[0] in ("Coming up", "Next up", "Up next", "Right after this", "Stay tuned for",
                                  "Coming your way", "After this one", "Still to come")
    assert lead.split(", ")[1] in ("taking it down a notch", "easing off a little", "slowing things down")
    assert ': Bon Jovi, "These Days", from ’95.' in t
    assert t.endswith(("Enjoy!", "Have fun!", "This one's for you.", "Sit back and enjoy.", "Hope you love it.",
                       "Enjoy the ride.", "Have a good one!", "Feel it.", "You're gonna love this one.",
                       "Saturday morning!"))


def test_narrator_talks_like_a_live_radio_host():
    from datetime import datetime
    from vibedeck.narrator import script, _star
    now = datetime(2026, 12, 26, 22, 30)            # a Saturday night
    metallica = {"year": 1984, "kind": "group",
                 "lineup": {"vocals": ["James Hetfield"], "drums": ["Lars Ulrich"], "bass": ["Cliff Burton"]}}
    assert _star(metallica, "Metallica") == "James" and _star({"kind": "person"}, "Billy Idol") == "Billy"
    assert _star({"kind": "group", "lineup": {"vocals": ["A B", "C D"]}}, "Duo") == ""     # two singers: no first name
    songs = [{"title": t, "artist": "Metallica", "bpm": 104, "genre": "Rock"} for t in
             ("For Whom the Bell Tolls", "Enter Sandman", "One", "Fade to Black", "Master of Puppets", "Battery",
              "Sad but True", "Nothing Else Matters", "Seek & Destroy", "The Unforgiven")]
    texts = [script(s, metallica, "en", prev_bpm=104, now=now) for s in songs]
    classic = [t for t in texts if "classic" in t]
    assert len(classic) >= 4 and any("James" in t.split(":")[0] for t in classic)       # most of the time
    assert all("by Metallica" in t for t in classic)
    assert any("IsmaVibe Radio" in t for t in texts)                                     # the station, now and then
    assert any("Saturday night" in t for t in texts)                                     # and the night it is
    es = [script(s, metallica, "es", prev_bpm=104, now=now) for s in songs]
    assert any("clásico de James" in t for t in es) and any("IsmaVibe Radio" in t for t in es)
    # the same artist twice in a row
    b2b = script(songs[1], metallica, "en", prev_bpm=104, prev_artist="Metallica", now=now)
    assert b2b.startswith(("Back to back Metallica", "More Metallica", "Staying with Metallica"))
    # a new song is "fresh", never a classic
    new = [script({"title": f"Song {i}", "artist": "Nova", "bpm": 120, "genre": "Pop"}, {"year": 2026, "kind": "group"},
                  "en", prev_bpm=120, now=now) for i in range(12)]
    assert not any("classic" in t for t in new) and any(w in " ".join(new) for w in ("fresh", "Brand new", "Hot off"))


def test_narration_next_locks_in_the_auto_dj_pick():
    from vibedeck.demo import DemoBridge, DemoTidal
    from vibedeck.autodj import AutoDJ
    from vibedeck.server import Engine, LastFm
    from vibedeck.narrator import Facts

    class FakeGenres:
        def get(self, isrc, title, artist):
            return {"main": "Pop", "subs": []}
    b = DemoBridge()
    e = Engine(b, DemoTidal(), LastFm(""))
    e.mode, e.features, e.genres, e.demo = "sonos", None, FakeGenres(), False
    e.facts = Facts(FakeGenres())
    e.narr_cfg, e._narr, e.kokoro = {"voice": "system", "lang": "en", "es": "", "en": ""}, {}, None
    e.autodj = AutoDJ(e, "always")
    b.queue = b.queue[: b.pos]                             # nothing after this song
    n = e.narrated("", "next")
    nxt = b.state(queue_preview=1)["next"]
    assert nxt and nxt[0]["title"] in n["text"]            # announced = what's queued now
    assert n["seconds"] > 3 and n["now"].endswith(b.state()["title"])
    e.autodj.tick()                                        # the Auto-DJ doesn't add a second one
    assert len(b.state(queue_preview=5)["next"]) == 1
    e.autodj.set_mode("off")
    b.queue = b.queue[: b.pos]
    assert e.narrated("", "next")["text"] == ""            # Auto-DJ off and nothing queued: nothing to announce


def test_sonos_clip_goes_to_every_speaker_in_the_group():
    from vibedeck import sonos_clip
    sent = []

    class FakeWS:
        def __init__(self, ip):
            self.answers = [
                [{"householdId": "HH", "success": False}, {}],
                [{"success": True}, {"groups": [{"id": "G", "playerIds": ["P1", "P2"]}, {"id": "H", "playerIds": ["P3"]}],
                                     "players": [
                    {"id": "P1", "websocketUrl": f"wss://{ip}:1443/websocket/api", "capabilities": ["AUDIO_CLIP"]},
                    {"id": "P2", "websocketUrl": "wss://10.0.0.2:1443/websocket/api", "capabilities": ["AUDIO_CLIP"]},
                    {"id": "P3", "websocketUrl": "wss://10.0.0.3:1443/websocket/api", "capabilities": ["AUDIO_CLIP"]}]}],
                [{"success": True}, {"id": "c1"}], [{"success": True}, {"id": "c2"}]]

        def send(self, obj):
            sent.append(obj)

        def recv(self):
            return self.answers.pop(0)

        def close(self):
            pass
    assert sonos_clip.play("10.0.0.1", "http://10.0.0.5:5000/api/clip.wav?n=1", 20, ws_factory=FakeWS) == 2
    clips = [m for m in sent if m[0].get("command") == "loadAudioClip"]
    assert [c[0]["playerId"] for c in clips] == ["P1", "P2"]          # the group, not the other room
    assert clips[0][1]["streamUrl"].endswith("/api/clip.wav?n=1") and clips[0][1]["volume"] == 20


def test_narrator_voice_volume_levels(tmp_path):
    from vibedeck.demo import DemoBridge, DemoTidal
    from vibedeck.server import Engine, LastFm, NARR_LEVELS, narr_level
    from vibedeck.narrator import Facts

    class FakeGenres:
        def get(self, isrc, title, artist):
            return {"main": "Rock", "subs": []}
    assert narr_level({}) == "loudest" and narr_level({"narrator_level": "nope"}) == "loudest"
    e = Engine(DemoBridge(), DemoTidal(), LastFm(""))
    e.mode, e.features, e.genres, e.demo = "sonos", None, FakeGenres(), False
    e.facts = Facts(FakeGenres())
    e._narr, e.kokoro = {}, None
    gains = []
    for lv in ("same", "louder", "loudest"):
        e.narr_cfg = {"voice": "system", "es": "", "en": "", "level": lv}
        gains.append(e.narrated("en")["gain"])
        vol = e.bridge.state()["volume"]
        assert e.duck(True)["ok"]
        assert e.bridge.state()["volume"] == max(3, round(vol * NARR_LEVELS[lv]["duck"]))
        assert e.duck(False)["ok"] and e.bridge.state()["volume"] == vol
    assert gains == sorted(gains) and gains[0] < gains[-1] == 1.0
    # the louder the setting, the louder the Sonos clip next to music at 30
    clip = [min(100, max(12, round(30 * NARR_LEVELS[lv]["clip"] + NARR_LEVELS[lv]["plus"]))) for lv in ("same", "louder", "loudest")]
    assert clip == [30, 42, 55]


def test_sonos_clip_said_once_when_several_screens_announce(monkeypatch):
    from vibedeck import sonos_clip
    from vibedeck.demo import DemoBridge, DemoTidal
    from vibedeck.server import Engine, LastFm

    class Coord:
        ip_address, volume = "127.0.0.1", 30
    b = DemoBridge()
    b.coordinator = lambda: Coord()
    e = Engine(b, DemoTidal(), LastFm(""))
    e.mode, e.demo, e.port, e.narr_cfg = "sonos", False, 5000, {"level": "louder"}
    sent = []
    monkeypatch.setattr(sonos_clip, "play", lambda ip, url, vol: sent.append(vol) or 2)
    monkeypatch.setattr(sonos_clip, "local_ip_towards", lambda ip: "127.0.0.1")
    assert e.play_clip(b"RIFF")["speakers"] == 2
    assert e.play_clip(b"RIFF").get("dup")            # a second screen, same moment
    assert sent == [42]                               # once, a bit louder than the music (30)


class _FakeResp:
    def __init__(self, data, status=200):
        self._d, self.status_code = data, status

    def json(self):
        return self._d

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


class _FakeHttp:
    def __init__(self, answer):
        self.answer, self.posts = answer, []

    def post(self, url, json=None, headers=None, timeout=None, **kw):
        self.posts.append((url, json, headers or {}))
        return _FakeResp(self.answer(url, json))

    def get(self, url, timeout=None):
        return _FakeResp({"models": [{"name": "gemma3:4b"}]})


def test_narrator_ai_checks_what_it_writes():
    from vibedeck.narrator_ai import DialogAI
    song = {"title": "For Whom the Bell Tolls", "artist": "Metallica", "bpm": 104, "genre": "Rock / Thrash metal"}
    facts = {"year": 1984, "kind": "group", "lineup": {"vocals": ["James Hetfield"], "drums": ["Lars Ulrich"]}}
    ok = DialogAI.valid("Here's another classic from James! For Whom the Bell Tolls by Metallica, straight outta ’84. "
                        "Lars Ulrich on the drums, 104 BPM of thrash. It's IsmaVibe Radio!", song, facts)
    assert ok == ""
    assert DialogAI.valid("For Whom the Bell Tolls by Metallica, number 1 in 1986!", song, facts).startswith("number")
    assert DialogAI.valid("Next, For Whom the Bell Tolls by Metallica with Kirk Hammett shredding.", song, facts) == \
        "unknown name Kirk"
    assert DialogAI.valid("Metallica rocks.", song, facts) == "2 words"
    assert DialogAI.valid("Up next, a classic from James for you on IsmaVibe Radio, enjoy it.", song, facts) == "no title"
    assert DialogAI.clean('**"Coming up: For Whom the Bell Tolls!"**') == "Coming up: For Whom the Bell Tolls!"


def test_narrator_ai_ollama_and_gemini_requests(tmp_path):
    from vibedeck.narrator_ai import DialogAI
    song = {"title": "These Days", "artist": "Bon Jovi", "bpm": 90, "genre": "Rock"}
    facts = {"year": 1995, "kind": "group", "lineup": {"vocals": ["Jon Bon Jovi"]}}
    good = "Here's a classic from Jon: These Days by Bon Jovi, from 1995. Easy now, about 90 BPM. Stay with IsmaVibe Radio!"
    http = _FakeHttp(lambda url, j: {"response": good} if "11434" in url else
                     {"candidates": [{"content": {"parts": [{"text": "thinking…", "thought": True}, {"text": good}]}}]})
    ai = DialogAI(tmp_path / "vibedeck-dialog.json", session=http)
    cfg = {"narrator_dialog": "ollama"}
    assert ai.write(cfg, song, facts, "en", True, "Coming up: Bon Jovi.") == good
    url, body, _ = http.posts[-1]
    assert url.endswith("/api/generate") and body["model"] == "gemma3:4b" and "Jon Bon Jovi" in body["prompt"]
    assert "Use ONLY the facts below" in body["prompt"] and "Year: 1995" in body["prompt"]
    assert ai.write(cfg, song, facts, "en", True, "x") == good and len(http.posts) == 1      # asked once per song
    assert DialogAI(tmp_path / "vibedeck-dialog.json", session=http).write(cfg, song, facts, "en", True, "x") == good
    gcfg = {"narrator_dialog": "gemini", "gemini_api_key": "k-123"}
    assert ai.write(gcfg, song, facts, "en", True, "x") == good                              # thoughts left out
    url, body, headers = http.posts[-1]
    assert "generativelanguage.googleapis.com" in url and headers["x-goog-api-key"] == "k-123" and "k-123" not in url
    assert ai.write({"narrator_dialog": "gemini"}, song, facts, "en", False, "x") == ""        # no key: templates
    assert ai.write({"narrator_dialog": "templates"}, song, facts, "en", False, "x") == ""
    # a made-up fact: the template speaks
    bad = DialogAI(None, session=_FakeHttp(lambda u, j: {"response": "These Days by Bon Jovi, with Richie Sambora on guitar!"}))
    assert bad.write(cfg, song, facts, "en", True, "x") == ""
    assert ai.ollama_status(cfg)["has_model"] is True


def test_narration_uses_the_ai_line_or_falls_back(tmp_path):
    from vibedeck.demo import DemoBridge, DemoTidal
    from vibedeck.server import Engine, LastFm
    from vibedeck.narrator import Facts
    from vibedeck.narrator_ai import DialogAI

    class FakeGenres:
        def get(self, isrc, title, artist):
            return {"main": "Rock", "subs": []}
    e = Engine(DemoBridge(), DemoTidal(), LastFm(""))
    e.mode, e.features, e.genres, e.demo = "sonos", None, FakeGenres(), False
    e.facts = Facts(FakeGenres())
    e.narr_cfg, e._narr, e.kokoro = {"voice": "system", "es": "", "en": "", "level": "louder"}, {}, None
    st = e.bridge.state()
    line = f"Rolling on IsmaVibe Radio with {st['artist']} and {st['title']}, pure rock right here."
    e.dialog = DialogAI(None, session=_FakeHttp(lambda u, j: {"response": line}))
    e.dialog_cfg = {"narrator_dialog": "ollama"}
    n = e.narrated("en")
    assert n["text"] == line and n["by"] == "ai"
    e._narr = {}
    e.dialog = DialogAI(None, session=_FakeHttp(lambda u, j: {"response": "Totally invented Grammy winner!"}))
    n = e.narrated("en")
    assert n["by"] == "template" and st["title"] in n["text"]


def test_narrator_ai_says_why_gemini_failed_and_finds_the_model():
    from vibedeck.narrator_ai import DialogAI
    song = {"title": "These Days", "artist": "Bon Jovi", "bpm": 90}
    good = "Coming up on IsmaVibe Radio, These Days by Bon Jovi, sit back and enjoy it."

    class Http:
        def __init__(self, first):
            self.first, self.urls = first, []

        def post(self, url, json=None, headers=None, timeout=None):
            self.urls.append(url)
            if "gemini-flash-latest" in url:
                return _FakeResp(*self.first)
            return _FakeResp({"candidates": [{"content": {"parts": [{"text": good}]}}]})

        def get(self, url, headers=None, timeout=None):
            return _FakeResp({"models": [
                {"name": "models/gemini-3.6-flash-image", "supportedGenerationMethods": ["generateContent"]},
                {"name": "models/gemini-2.5-flash", "supportedGenerationMethods": ["generateContent"]},
                {"name": "models/gemini-3.6-flash", "supportedGenerationMethods": ["generateContent"]},
                {"name": "models/text-embedding", "supportedGenerationMethods": ["embedContent"]}]})
    cfg = {"narrator_dialog": "gemini", "gemini_api_key": "AQ.secret"}
    h = Http(({"error": {"code": 404, "message": "not found"}}, 404))
    ai = DialogAI(None, session=h)
    assert ai.write(cfg, song, {}, "en", True, "x") == good and h.urls[-1].endswith("gemini-3.6-flash:generateContent")
    ai = DialogAI(None, session=Http(({"error": {"status": "UNAUTHENTICATED", "details": [
        {"reason": "ACCESS_TOKEN_TYPE_UNSUPPORTED"}]}}, 401)))
    assert ai.write(cfg, song, {}, "en", True, "x") == "" and ai.last_error == "key_unsupported"
    ai = DialogAI(None, session=Http(({"error": {"message": "quota"}}, 429)))
    assert ai.write(cfg, song, {}, "en", True, "x") == "" and ai.last_error == "quota"


def test_narrator_ai_gemini_overloaded_tries_a_lighter_model(monkeypatch):
    from vibedeck import narrator_ai
    from vibedeck.narrator_ai import DialogAI
    monkeypatch.setattr(narrator_ai.time, "sleep", lambda s: None)
    good = "Coming up on IsmaVibe Radio, These Days by Bon Jovi, sit back and enjoy it."

    class Http:
        def __init__(self):
            self.urls = []

        def post(self, url, json=None, headers=None, timeout=None):
            self.urls.append(url)
            if "lite" in url:
                return _FakeResp({"candidates": [{"content": {"parts": [{"text": good}]}}]})
            return _FakeResp({"error": {"message": "high demand"}}, 503)

        def get(self, url, headers=None, timeout=None):
            return _FakeResp({"models": [{"name": "models/gemini-3.6-flash", "supportedGenerationMethods": ["generateContent"]},
                                         {"name": "models/gemini-3.6-flash-lite", "supportedGenerationMethods": ["generateContent"]}]})
    h = Http()
    ai = DialogAI(None, session=h)
    cfg = {"narrator_dialog": "gemini", "gemini_api_key": "k"}
    assert ai.write(cfg, {"title": "These Days", "artist": "Bon Jovi"}, {}, "en", True, "x") == good
    assert h.urls[-1].endswith("gemini-3.6-flash-lite:generateContent") and len(h.urls) == 3


def test_ai_host_works_ahead_and_retries_before_the_templates(monkeypatch):
    from vibedeck import server
    from vibedeck.demo import DemoTidal
    from vibedeck.server import Engine, LastFm
    from vibedeck.narrator import Facts
    from vibedeck.narrator_ai import DialogAI

    class Bridge:
        def state(self, queue_preview=0):
            return {"title": "Now Song", "artist": "Band A", "duration": 300, "position": 10,
                    "next": [{"title": "These Days", "artist": "Bon Jovi", "id": "1"}]}

    class FakeGenres:
        def get(self, isrc, title, artist):
            return {"main": "Rock", "subs": []}
    clock = [1000.0]
    monkeypatch.setattr(server.time, "monotonic", lambda: clock[0])
    e = Engine(Bridge(), DemoTidal(), LastFm(""))
    e.mode, e.features, e.genres, e.demo, e.autodj = "sonos", None, FakeGenres(), False, None
    e.facts = Facts(FakeGenres())
    e.narr_cfg, e._narr, e.kokoro = {"voice": "system", "lang": "en", "es": "", "en": "", "level": "loudest"}, {}, None
    calls = []
    good = "Next on IsmaVibe Radio, These Days by Bon Jovi, a classic for your night."

    def answer(url, j):
        calls.append(1)
        return {"response": good if len(calls) >= 3 else "These Days by Bon Jovi, with Richie Sambora!"}   # made up twice
    from tests.test_core import _FakeHttp
    e.dialog = DialogAI(None, session=_FakeHttp(answer))
    e.dialog_cfg = {"narrator_dialog": "ollama"}
    assert e.ahead_step() == "nobody listening"
    e._narr_used = clock[0]
    assert e.ahead_step() == "retry later"            # 1st try: made up -> keep trying
    assert e.ahead_step() == "waiting"                # 20 s later, not before
    clock[0] += 21
    assert e.ahead_step() == "retry later"            # 2nd try
    clock[0] += 41
    assert e.ahead_step() == "ready" and len(calls) == 3
    # when the narrator asks ~90 s before the end, the AI's line is there already
    n = e.narrated("en", "next")
    assert n["text"] == good and n["by"] == "ai" and len(calls) == 3


def test_install_number_kept_from_the_start_for_about(tmp_path):
    from vibedeck.heartbeat import Heartbeat
    p = tmp_path / "vibedeck-id.json"
    hb = Heartbeat(p, "sonos", "0.13.1", now=lambda: 10_000_000.0)
    assert p.exists() and len(hb.install_id) == 16
    assert Heartbeat(p, "sonos", "0.13.1").install_id == hb.install_id      # same number after a restart
    assert hb.install_id in hb.due()["url"]                                 # and it's the one that's counted


# ------------------------------------------------------------ strict filters: tone and epic
def _tone_engine(pool, **kw):
    from vibedeck import server

    class Bridge:
        def queue_ids(self): return set()
    eng = server.Engine(Bridge(), None, None, n_suggestions=kw.get("n", 8))
    eng.cfg = {}
    return eng, {"source": "tidal", "items": pool[:2], "_pool": pool, "current": {"title": "x", "artist": "y"}, "message": ""}


def _s(i, cam, **kw):
    return dict({"id": i, "title": f"Song {i}", "artist": f"Band {i}", "camelot": cam, "match": 80, "energy": "same"}, **kw)


def test_tone_is_strict_and_unknown_keys_stay_out():
    from vibedeck.vibe import tone
    assert [tone(c) for c in ("8B", "12A", None, "")] == ["light", "dark", None, None]
    eng, res = _tone_engine([_s("1", "8A"), _s("2", None), _s("3", "8B"), _s("4", "9B")])
    eng.set_tone("light")
    v = eng.view(res)
    assert [i["id"] for i in v["items"]] == ["3", "4"] and v["tones"] == {"light": 2, "dark": 1, "unknown": 1}
    eng.set_tone("dark")
    assert [i["id"] for i in eng.view(res)["items"]] == ["1"]
    eng.set_tone("")
    assert [i["id"] for i in eng.view(res)["items"]] == ["1", "2"]
    with pytest.raises(ValueError):
        eng.set_tone("blue")


def test_autodj_never_breaks_the_tone_and_uses_the_reserve():
    from vibedeck.autodj import AutoDJ
    eng, res = _tone_engine([_s("1", "8A", match=99), _s("3", "8B", match=40)])
    eng.suggestions = lambda st: res
    dj = AutoDJ(eng)
    eng.set_tone("light")
    assert dj._pick({"artist": "y"})["id"] == "3"           # lower match, right tone
    res["_pool"] = res["items"] = [_s("1", "8A", match=99), _s("2", None)]
    assert dj._pick({"artist": "y"}) is None and "tone" in dj.last_error
    eng._seen = {"9": _s("9", "5B"), "8": _s("8", "5A")}
    assert dj._pick({"artist": "y"})["id"] == "9"           # seen earlier this session
    eng.history = ["9"]
    assert dj._pick({"artist": "y"}) is None                # already played
    eng.history, eng.country_filter = [], "CO"
    eng.explore_items = lambda r: [_s("c1", "8A"), _s("c2", "8B")]
    assert dj._pick({"artist": "y"})["id"] == "c2"


def test_tone_widens_the_search_once():
    import time
    calls = []

    class Cat:
        def similar(self, tid, limit=20):
            calls.append(tid)
            return [_s("n1", "8B")]
    eng, res = _tone_engine([_s("1", "8A"), _s("3", "8B")])
    eng.tidal = Cat()
    eng.set_tone("light")
    eng._widen_tone("k", res)
    for _ in range(100):
        if not eng._tone_busy:
            break
        time.sleep(.01)
    eng._widen_tone("k", res)
    assert calls == ["3"] and [t["id"] for t in eng._tone_more["k"]] == ["n1"]


def test_key_from_listening_when_only_the_bpm_is_known(tmp_path):
    from vibedeck.audio_features import AudioFeatures
    f = AudioFeatures("", tmp_path / "f.json")
    t = {"isrc": "AA", "bpm": None}
    f._cache = {"isrc:AA": {"bpm": 120.0, "camelot": None, "t": 9e12, "v": 4},
                "est:isrc:AA": {"bpm": 119.0, "camelot": "8B", "t": 9e12, "v": 4}}
    f.enrich([t])
    assert t["bpm"] == 120.0 and t["camelot"] == "8B" and t["est_key"] and not t.get("est")


def test_epic_playlists_need_two_people_to_agree():
    from vibedeck.epic import EpicFinder, song_key
    assert song_key("Queen, Someone", "We Are the Champions - Remastered 2011") == song_key("Queen", "We Are The Champions")

    class R:
        def __init__(self, d): self.d = d
        def raise_for_status(self): pass
        def json(self): return self.d

    class Http:
        def get(self, url, params=None, timeout=0):
            if "search" in url:
                return R({"data": [{"id": 1, "nb_tracks": 50}, {"id": 2, "nb_tracks": 60}, {"id": 3, "nb_tracks": 2000},
                                   {"id": 4, "nb_tracks": 50}]})
            both = {"title": "Anthem", "artist": {"name": "A"}}
            gym = {"title": "Anthem (Workout Remix)", "artist": {"name": "Gym"}}
            return R({"data": [both, gym, {"title": "Only " + url.split("/")[-2], "artist": {"name": "B"}}]})
    assert EpicFinder(None, None, session=Http())._from_playlists() == [("A", "Anthem")]


def test_epic_mode_in_the_deck_and_autodj():
    import time
    from pathlib import Path
    from vibedeck import server
    eng, srv = server.build(server.load_config(Path("/nonexistent.json")) | {"port": 0, "host": "127.0.0.1"}, demo=True)
    try:
        eng.set_epic(True)
        for _ in range(200):
            if eng.epic.status("EPIC")["phase"] == "done":
                break
            time.sleep(.05)
        st = eng.bridge.state()
        v = eng.view(eng.suggestions(st, refresh=True))
        assert v["items"] and all(i["epic"] for i in v["items"])
        eng.set_tone("dark")
        v = eng.view(eng.suggestions(st, refresh=True))
        assert v["items"] and all(i["camelot"].endswith("A") for i in v["items"])
        p = eng.autodj._pick(st)
        assert p["epic"] and p["camelot"].endswith("A")
    finally:
        eng.set_epic(False); eng.set_tone("")


def _fake_sonos(queue_size, pos, playing=True, from_queue=True, removed=None, cleared=None):
    uri = "x-sonos-http:track%2f555.flac?sid=174&flags=8224&sn=7"
    meta = ('<DIDL-Lite><item><desc id="cdudn" nameSpace="x">SA_RINCON44551_X_#Svc44551-0-Token'
            '</desc></item></DIDL-Lite>')

    class FakeAV:
        def RemoveTrackRangeFromQueue(self, args):
            removed.append((dict(args)["StartingIndex"], dict(args)["NumberOfTracks"]))
            return {"NewUpdateID": 1}

        def AddURIToQueue(self, args):
            removed.append(("add", dict(args)["EnqueuedURI"]))
            return {"FirstTrackNumberEnqueued": 1}

    return SimpleNamespace(
        avTransport=FakeAV(), player_name="Sala", ip_address="1.2.3.4", volume=20, group=None,
        queue_size=queue_size, clear_queue=lambda: cleared.append(True),
        get_current_track_info=lambda: {"uri": uri, "metadata": meta, "playlist_position": str(pos),
                                        "title": "T", "artist": "A", "album": "", "album_art": "",
                                        "position": "0:00:10", "duration": "0:03:00"},
        get_current_transport_info=lambda: {"current_transport_state": "PLAYING" if playing else "PAUSED_PLAYBACK"},
        get_current_media_info=lambda: {"uri": "x-rincon-queue:RINCON_X#0" if from_queue else "x-sonosapi-radio:x"},
        get_queue=lambda **k: [], play_from_queue=lambda i: None)


def test_new_ismavibe_queue_keeps_only_the_song_playing():
    removed, cleared, kept = [], [], []
    b = SonosBridge(on_tpl=kept.append)
    b.coordinator = lambda: _fake_sonos(40, 12, removed=removed, cleared=cleared)
    r = b.fresh_queue()
    assert removed == [(13, 28), (1, 11)]           # the old songs after it, then the ones already played
    assert r == {"ok": True, "removed": 39, "kept": 0} and not cleared
    assert kept and "{ID}" in kept[0][0]              # the TIDAL format is kept for later

    # a party already going (playing, only a few coming up): those stay
    removed.clear()
    b.coordinator = lambda: _fake_sonos(5, 3, removed=removed, cleared=cleared)
    assert b.fresh_queue()["kept"] == 2 and removed == [(1, 2)]
    # …but the queue panel's "Nueva" button clears them too
    removed.clear()
    assert b.fresh_queue(keep_if_playing=0)["removed"] == 4

    # Sonos plays something else (radio): the whole old queue goes
    b.coordinator = lambda: _fake_sonos(9, 0, from_queue=False, removed=removed, cleared=cleared)
    assert b.fresh_queue()["removed"] == 9 and cleared == [True]


def test_tidal_format_remembered_for_an_empty_queue():
    removed = []
    c = _fake_sonos(0, 0, from_queue=False, removed=removed, cleared=[])
    c.get_current_track_info = lambda: {"uri": "x-sonosapi-radio:x", "metadata": "", "playlist_position": "0",
                                        "title": "", "artist": "", "album": "", "album_art": "",
                                        "position": "0:00:00", "duration": "0:00:00"}
    b = SonosBridge(tpl=["x-sonos-http:track%2f{ID}.flac?sid=174&flags=8224&sn=7", "SA_RINCON44551_X_#Svc44551-0-Token"])
    b.coordinator = lambda: c
    b.enqueue_tidal("777", "end")
    assert ("add", "x-sonos-http:track%2f777.flac?sid=174&flags=8224&sn=7") in removed


def test_deck_after_a_while_starts_a_new_sonos_queue(tmp_path):
    from vibedeck.server import Engine, SESSION_GAP
    calls = []
    e = Engine(SimpleNamespace(room="Sala", fresh_queue=lambda k: calls.append(k) or {"ok": True}), None, None)
    e.mode, e.demo = "sonos", False
    e._load_sess(tmp_path)
    e._pool = SimpleNamespace(submit=lambda f: f())
    assert e.deck_seen(now=1_000_000) and calls == [3]           # first deck: new queue
    assert not e.deck_seen(now=1_000_000 + 600)                 # same party, a bit later: nothing
    e2 = Engine(SimpleNamespace(room="Sala", fresh_queue=lambda k: calls.append(k)), None, None)
    e2.mode, e2.demo, e2._pool = "sonos", False, e._pool
    e2._load_sess(tmp_path)                                     # the app restarted: it remembers
    assert not e2.deck_seen(now=1_000_000 + 1200)
    assert e2.deck_seen(now=1_000_000 + 1200 + SESSION_GAP + 1)  # hours later: new queue
    e2.bridge.room = "Terraza"
    assert e2.deck_seen(now=1_000_000 + 1300 + SESSION_GAP)     # another room: new queue
    e2.mode = "tidal"
    assert not e2.deck_seen(now=9_999_999_999)                  # only with Sonos
    assert len(calls) == 3


def test_party_mode_guests_ask_for_songs():
    from vibedeck import server
    from vibedeck.party import Party, qr_svg, GAP_SECONDS
    eng, srv = server.build(server.load_config(__import__("pathlib").Path("/nonexistent.json")) | {"port": 0, "host": "127.0.0.1"}, demo=True)
    try:
        assert not eng.party.on and eng.party.url(5000) == ""
        eng.party.start()
        k = eng.party.key
        assert eng.party.allowed(k) and not eng.party.allowed("nope") and "/fiesta?k=" + k in eng.party.url(5000)
        st = eng.party_state()
        assert st["now"]["title"] and st["picks"] and all(p["id"] for p in st["picks"])
        assert eng.party_search("x") == [] and eng.party_search("bogot")[0]["title"] == "Bailando en Bogotá"
        pick = st["picks"][0]["id"]
        r = eng.party_request("10.0.0.7", {"track": {"id": pick, "title": "fake <b>"}, "name": "Ana"})
        assert r["ok"] and r["title"] != "fake <b>"                       # the catalog's name, not the page's
        assert pick in eng.bridge.queue_ids()
        assert eng.party.status()["last"]["name"] == "Ana" and eng.party.status()["n"] == 1
        assert eng.party_request("10.0.0.7", {"track": {"id": pick}})["error"] == "already"
        other = st["picks"][1]["id"]
        assert eng.party_request("10.0.0.7", {"track": {"id": other}})["error"].startswith("wait:")
        assert eng.party_request("10.0.0.8", {"track": {"id": other}})["ok"]   # another guest
        assert eng.party_request("10.0.0.8", {"track": {"id": "nope"}})["error"] == "unknown"
        eng.party.stop()
        assert not eng.party.allowed(k)
        eng.party.start()
        assert eng.party.key != k                                           # a new code each party
    finally:
        srv.server_close()
    p = Party()
    p.start()
    for i in range(3):
        p.requested("g", "", {"id": str(i)})
        p._guests["g"][0] -= GAP_SECONDS + 1
    assert p.check("g", "9", {"0", "1", "2"}) == "full"                    # 3 waiting is the most
    assert p.check("g", "9", {"2"}) == ""                                   # once they play, more
    svg = qr_svg("http://192.168.1.20:5000/fiesta?k=abc")
    assert svg.startswith("<svg") and "<path" in svg


def test_play_edition_is_sonos_and_tidal_only(monkeypatch, tmp_path):
    import threading
    import urllib.request
    from vibedeck import server
    monkeypatch.delenv("VIBEDECK_EDITION", raising=False)
    assert server.player_mode({"player": "pear"}) == "pear"
    monkeypatch.setenv("VIBEDECK_EDITION", "play")
    assert server.player_mode({"player": "pear"}) == "sonos" and server.player_mode({"player": "ytmusic"}) == "sonos"
    assert server.mode_chosen({}) is True                     # one mode: nothing to ask
    cfg = tmp_path / "config.json"
    cfg.write_text("{}", encoding="utf-8")
    eng, srv = server.build(server.load_config(cfg) | {"port": 0, "host": "127.0.0.1"}, cfg_path=cfg, demo=True)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        c = server.public_config(eng)
        assert c["edition"] == "play" and c["player"] == "sonos"
        server.save_config(eng, {"player": "ytmusic"})
        assert server.public_config(eng)["player"] == "sonos"
        page = urllib.request.urlopen(base + "/").read().decode()
        assert '<html data-edition="play"' in page and "vd-play.js" in page
        assert json.loads(urllib.request.urlopen(base + "/api/lyrics").read())["status"] == "off"
        assert json.loads(urllib.request.urlopen(base + "/api/health").read())["edition"] == "play"
        monkeypatch.setenv("VIBEDECK_EDITION", "full")
        assert '<html data-edition' not in urllib.request.urlopen(base + "/").read().decode()
    finally:
        srv.shutdown()
        srv.server_close()


def test_founding_testers_credits_and_dedication(tmp_path):
    from vibedeck import testers
    p = tmp_path / "testers.json"
    p.write_text(json.dumps({"testers": [
        {"name": "Ana", "link": "https://github.com/ana", "song": "Livin' on a Prayer", "artist": "Bon Jovi"},
        {"name": "Luis", "link": "javascript:alert(1)", "song": "Livin on a prayer"},
        {"name": " "}]}), encoding="utf-8")
    cr = testers.credits(p)
    assert [t["name"] for t in cr] == ["Ana", "Luis"] and cr[1]["link"] == ""        # only https links
    assert testers.fans("Living On A Prayer (2003 Remaster)", "Bon Jovi, Someone", p) == ["Ana", "Luis"]
    assert testers.fans("Living On A Prayer", "Cover Band", p) == ["Luis"]             # Ana chose Bon Jovi's
    assert testers.fans("Always", "Bon Jovi", p) == []
    line = testers.with_dedication("A continuación: Bon Jovi, «Livin' On A Prayer». ¡Disfrútala!", ["Ana"], "Livin' On A Prayer")
    assert line.startswith("A continuación: Bon Jovi, «Livin' On A Prayer». ") and "Ana" in line and line.endswith("¡Disfrútala!")
    assert "Ana" in testers.with_dedication("Coming up next. Enjoy!", ["Ana"], "Livin' on a Prayer", "en")
    assert testers.credits(tmp_path / "none.json") == [] and testers.load() == []      # the shipped list starts empty


def test_fresh_install_narrator_stays_quiet(monkeypatch, tmp_path):
    from vibedeck import server
    monkeypatch.setenv("VIBEDECK_EDITION", "play")
    cfg = tmp_path / "config.json"
    cfg.write_text("{}", encoding="utf-8")
    eng, srv = server.build(server.load_config(cfg) | {"port": 0, "host": "127.0.0.1"}, cfg_path=cfg, demo=True)
    try:
        assert eng.notice()["ready"] is True                # demo: the user turned it on
        eng.demo = False
        assert eng._narrator_ready() is False               # Sonos found, but nothing set up yet
        eng.cfg = dict(eng.cfg, tidal_client_id="a", tidal_client_secret="b")
        assert eng._narrator_ready() is True
        monkeypatch.setenv("VIBEDECK_EDITION", "full")
        eng.cfg = {}
        assert eng._narrator_ready() is False               # full edition: "where does it play?" not answered
    finally:
        srv.server_close()


# ------------------------------------------------------------ the mood changes from the next song
def _mood_engine(queue, pool, mode="always"):
    from vibedeck import server
    from vibedeck.autodj import AutoDJ

    class Bridge:
        q = list(queue)
        def state(self, queue_preview=5):
            return {"title": "Now", "artist": "Dark", "tidal_id": "0", "from_queue": True, "state": "PLAYING",
                    "duration": 200, "position": 50}
        def queue_ids(self): return {"0", *self.q}
        def upcoming_ids(self): return list(self.q)
        def remove_upcoming(self, ids):
            n = len(self.q); self.q = [i for i in self.q if i not in ids]; return n - len(self.q)
        def enqueue_tidal(self, tid, mode="next", **_):
            self.q.insert(0, tid) if mode == "next" else self.q.append(tid)
    eng = server.Engine(Bridge(), None, None)
    eng.cfg, eng.MOOD_STEP = {}, .01
    eng.autodj = AutoDJ(eng, mode)
    res = {"source": "tidal", "items": [], "_pool": pool, "current": {"title": "Now", "artist": "Dark"}}
    eng.suggestions = lambda st, refresh=False: res
    return eng, res


def _settle(check):
    import time
    for _ in range(200):
        if check():
            return True
        time.sleep(.01)
    return False


def test_mood_change_takes_back_only_the_djs_songs():
    eng, _ = _mood_engine(["dj-dark", "guest-dark", "dj-light"], [_s("new", "8B")])
    eng.autodj.mine = {"dj-dark": _s("dj-dark", "8A"), "dj-light": _s("dj-light", "9B")}
    eng.set_tone("light")
    assert _settle(lambda: eng.mood.get("title") == "Song new")
    assert eng.bridge.q == ["new", "guest-dark", "dj-light"] and eng.mood["removed"] == 1
    assert "0" in eng.autodj._done_for and "new" in eng.autodj.mine
    eng.set_tone("")                                        # back to any key: the queue stays as it is
    assert eng.bridge.q == ["new", "guest-dark", "dj-light"]


def test_mood_change_waits_for_a_song_that_fits():
    import time
    eng, res = _mood_engine(["dj-dark"], [_s("other", "8A")])
    eng.autodj.mine = {"dj-dark": _s("dj-dark", "8A")}
    eng.set_tone("light")
    time.sleep(.1)
    assert eng.bridge.q == ["dj-dark"]                      # the music doesn't run out while it looks
    res["_pool"] = [_s("found", "8B")]
    assert _settle(lambda: eng.bridge.q == ["found"])


def test_mood_change_last_tap_wins_and_dj_off_adds_nothing():
    eng, _ = _mood_engine([], [_s("l", "8B"), _s("d", "8A")])
    eng.set_tone("light"); eng.set_tone("dark")
    assert _settle(lambda: eng.mood.get("title") == "Song d")
    assert _settle(lambda: eng.bridge.q == ["d"])
    eng, _ = _mood_engine(["x"], [_s("l", "8B")], mode="off")
    eng.autodj.mine = {"x": _s("x", "8A")}
    eng.set_tone("light")
    assert _settle(lambda: eng.bridge.q == [])


def test_sonos_removes_upcoming_from_the_end():
    from vibedeck.sonos_bridge import SonosBridge
    b = SonosBridge.__new__(SonosBridge)
    ids = ["1", "2", "3", "1", "4"]
    b.queue_list = lambda: {"from_queue": True, "current": 2, "items": [{"n": k + 1, "tidal_id": t} for k, t in enumerate(ids)]}
    b.coordinator = lambda: None
    cut = []
    b._remove = lambda c, n, count: cut.append((n, count))
    assert b.remove_upcoming({"1", "2", "4"}) == 2 and cut == [(5, 1), (4, 1)]    # never the past or the current one


def test_pear_removes_by_raw_row_and_stops_if_it_does_not_work():
    from vibedeck.pear_bridge import PearBridge
    row = lambda v, sel=False: {"playlistPanelVideoRenderer": {"videoId": v, "selected": sel}}
    for works in (True, False):
        b = PearBridge.__new__(PearBridge)
        rows, calls = [row("a", True), {"automixPreviewVideoRenderer": {}}, row("b"), row("c"), row("b")], []
        def req(method, path, body=None):
            if method == "GET":
                return {"items": list(rows)}
            calls.append(path)
            if works:
                rows.pop(int(path.rsplit("/", 1)[1]))
        b._req, b._forget_queue = req, lambda: None
        assert b.remove_upcoming({"b"}) == (2 if works else 0)
        assert calls == (["/queue/4", "/queue/2"] if works else ["/queue/4"])


def test_console_keeps_lines_and_serves_only_new_ones():
    from vibedeck import console
    console.say("uno", "one")
    n = console.since(-1)["seq"]
    console.say("dos", "two", "warn")
    got = console.since(n)
    assert [l["en"] for l in got["lines"]] == ["two"] and got["lines"][0]["k"] == "warn"
    assert console.since(got["seq"])["lines"] == []
    for i in range(300):
        console.say(str(i))
    assert len(console.since(-1)["lines"]) <= 40


def test_autodj_moods_say_something_for_any_song():
    from vibedeck import console
    n = console.since(-1)["seq"]
    console.dj_feels({"artist": "Bon Jovi", "title": "These Days", "bpm": 90, "camelot": "8A"}, 92)
    console.dj_feels({"artist": "X", "title": "Y"})
    console.dj_chose({"artist": "Europe", "title": "The Final Countdown", "match": 88}, "al final de la cola", "at the end of the queue")
    got = console.since(n)["lines"]
    assert len(got) == 3 and all(l["k"] == "dj" for l in got)
    assert "Europe" in got[2]["es"] and "Final Countdown" in got[2]["en"]


def test_country_explore_keeps_the_style_of_the_playing_song():
    from vibedeck import server
    eng, srv = server.build(server.load_config(__import__("pathlib").Path("/nonexistent.json")) | {"port": 0, "host": "127.0.0.1"}, demo=True)
    try:
        eng.country_filter = "CO"
        songs = {"CO": [{"id": "1", "title": "La Canción", "artist": "J Balvin", "bpm": 118},
                        {"id": "2", "title": "Provenza", "artist": "KAROL G", "bpm": 111},
                        {"id": "3", "title": "A Dios le Pido", "artist": "Juanes", "bpm": 120}],
                 "CO:Metal": [{"id": "4", "title": "Fotosíntesis", "artist": "Kraken", "bpm": 116}]}
        started = []
        eng.explorer.tracks = lambda key: [dict(t) for t in songs.get(key, [])]
        eng.explorer.start = lambda cc, refresh=False, style="": started.append((cc, style)) or {}
        fams = {"J Balvin": "Reggaetón", "KAROL G": "Reggaetón", "Juanes": "Rock"}
        eng.genres.family_cached = lambda a: fams.get(a)
        eng._learn_families = lambda ts: None
        res = {"current": {"title": "Vive Tu Vida", "artist": "La Pestilencia", "family": "Metal", "bpm": 118}}
        got = eng.explore_items(res)
        names = [t["artist"] for t in got]
        assert ("CO", "Metal") in started                       # went looking for Colombian metal
        assert "J Balvin" not in names and "KAROL G" not in names  # a jump to reggaetón is left out
        assert names[0] == "Kraken"                               # same style first
    finally:
        eng.country_filter = ""
        srv.server_close()


def test_autodj_puts_the_playing_style_before_any_filter():
    from types import SimpleNamespace
    from vibedeck.autodj import AutoDJ
    items = [{"id": "k", "title": "Si Antes Te Hubiera Conocido", "artist": "KAROL G", "gfit": 0.0, "match": 99, "country": "CO"},
             {"id": "r", "title": "Round and Round", "artist": "Ratt", "gfit": 1.0, "match": 80},
             {"id": "b", "title": "Livin' on a Prayer", "artist": "Bon Jovi", "gfit": 0.7, "match": 90}]
    res = {"items": items, "_pool": items, "current": {"title": "Nobody's Fool", "artist": "Cinderella", "family": "Metal"}}
    eng = SimpleNamespace(suggestions=lambda st: res, bridge=SimpleNamespace(queue_ids=lambda: []),
                          filter="all", tone_filter="", epic_on=False, country_filter="", in_tone=lambda x: x)
    dj = AutoDJ.__new__(AutoDJ)
    dj.engine, dj._recent_artists, dj.last_error = eng, [], ""
    st = {"title": "Nobody's Fool", "artist": "Cinderella"}
    assert dj._pick(st)["artist"] == "Ratt"                 # same style beats a higher vibe score
    eng.country_filter = "CO"
    eng.explore_items = lambda r: [items[0]]
    assert dj._pick(st)["artist"] == "Ratt"                 # even with Colombia picked


def test_autodj_country_song_of_unknown_style_loses_to_the_same_style():
    from types import SimpleNamespace
    from vibedeck.autodj import AutoDJ
    disney = {"id": "d", "title": "No se habla de Bruno", "artist": "Carolina Gaitán", "gfit": None, "match": 65, "country": "CO"}
    metal = {"id": "m", "title": "Psychosocial", "artist": "Korn", "gfit": 1.0, "match": 70}
    res = {"items": [disney, metal], "_pool": [disney, metal], "current": {"title": "Duality", "artist": "Slipknot", "family": "Metal"}}
    eng = SimpleNamespace(suggestions=lambda st: res, bridge=SimpleNamespace(queue_ids=lambda: []), filter="all",
                          tone_filter="", epic_on=False, country_filter="CO", in_tone=lambda x: x,
                          explore_items=lambda r: [disney])
    dj = AutoDJ.__new__(AutoDJ)
    dj.engine, dj._recent_artists, dj.last_error = eng, [], ""
    assert dj._pick({"title": "Duality", "artist": "Slipknot"})["artist"] == "Korn"


def test_styles_learned_later_apply_to_cached_suggestions():
    from vibedeck import server
    eng, srv = server.build(server.load_config(__import__("pathlib").Path("/nonexistent.json")) | {"port": 0, "host": "127.0.0.1"}, demo=True)
    try:
        karol = {"id": "k", "title": "Si Antes Te Hubiera Conocido", "artist": "KAROL G", "match": 93, "family": None, "gfit": None}
        kraken = {"id": "r", "title": "Vestido de cristal", "artist": "Kraken", "match": 80, "family": None, "gfit": None}
        res = {"source": "tidal", "items": [karol, kraken], "_pool": [karol, kraken],
               "current": {"title": "Éxodo", "artist": "Masacre", "family": None}}
        eng.genres.cached = lambda *a: None
        fams = {"Masacre": "Metal", "KAROL G": "Reggaetón", "Kraken": "Rock"}
        eng.genres.family_cached = lambda a: fams.get(a)
        eng._restyle(res)
        assert res["current"]["family"] == "Metal"                       # from the artist, the song's genre was unknown
        assert karol["gfit"] == 0.0 and karol["match"] < 60              # another style: honest score
        view = eng.view(res)
        assert [i["artist"] for i in view["items"]] == ["Kraken"]        # never shown next to Masacre
    finally:
        srv.server_close()


def test_artist_style_is_voted_by_several_sources():
    from vibedeck import genres as G
    g = G.Genres()
    g._mb = lambda *a, **k: {"artists": [{"name": "Masacre", "score": 100, "tags": [{"name": "alternative", "count": 1}],
                                          "area": {"iso-3166-1-codes": ["CO"]}}]}
    from vibedeck import styles as ST
    g._wikidata_genres = lambda n, cc: ST.from_names([("death metal", 1), ("thrash metal", 1)])
    g._wikipedia_genres = lambda n, cc: ST.from_text("masacre es una banda colombiana de death metal. su primer disco salió en 1991.")
    g.deezer_genre = lambda *a: "Alternative"
    assert g.artist_family("Masacre", "", "Éxodo") == "Metal"
    assert g.family_cached("Masacre") == "Metal"
    # the words that don't say style don't count
    assert g.styles_cached("Masacre")[0] == "death metal"
    assert ST.from_text("an american band from the country's south. their first disco") == {}
    assert G.best(ST.from_text("karol g es una cantante colombiana de reguetón y pop latino.")) == "reggaeton"


def test_gemini_breaks_ties_only_with_a_key():
    from vibedeck import genres as G
    g = G.Genres(gemini_key="x")
    g._mb = lambda *a, **k: {}
    g._wikidata_genres = lambda n, cc: {}
    g._wikipedia_genres = lambda n, cc: {}
    asked = []
    g._gemini_styles = lambda n, t, cc: asked.append(n) or {"metalcore": 1.0}
    g.deezer_genre = lambda *a: "Pop"
    assert g.artist_family("Banda Rara", "", "x") == "Metal" and asked == ["Banda Rara"]
    g2 = G.Genres()
    for k in ("_mb", "_wikidata_genres", "_wikipedia_genres", "deezer_genre"):
        setattr(g2, k, getattr(g, k))
    assert g2.artist_family("Banda Rara", "", "x") == "Pop"          # no key: no question, Deezer as before



def test_fine_styles_keep_the_vibe():
    from vibedeck import styles as ST
    from vibedeck import genres as G
    # Lorna Shore as the sources file it
    wd = ST.from_names([("deathcore", 1), ("symphonic deathcore", 1), ("blackened deathcore", 1)])
    wp = ST.from_text("lorna shore is an american deathcore band from warren county, new jersey. "
                      "their sound mixes symphonic deathcore with black metal.")
    mb = ST.from_names([("deathcore", 5), ("symphonic deathcore", 3), ("metal", 1)])
    styles, srcs = G.vote({"Wikidata": wd, "Wikipedia": wp, "MusicBrainz": mb})
    assert styles[0] in ("deathcore", "symphonic deathcore") and ST.FAMILY[styles[0]] == "Metal"
    assert set(srcs) == {"Wikidata", "Wikipedia", "MusicBrainz"}
    assert ST.key_of("Symphonic Deathcore") == "symphonic deathcore"
    assert ST.key_of("popular music") == "" and ST.key_of("emotional") == ""
    lorna = ["symphonic deathcore", "deathcore"]
    fit = lambda other: ST.profile_fit(lorna, other)
    assert fit(["deathcore"]) >= 0.85                       # Whitechapel, Thy Art Is Murder
    assert fit(["death metal"]) >= 0.85                     # Masacre
    assert fit(["metalcore"]) >= 0.7                        # close enough for Keep
    assert fit(["heavy metal"]) < 0.7                       # Kraken: another world for this listener
    assert fit(["christian", "latin pop"]) == 0             # Alex Campos
    assert fit(["reggaeton"]) == 0 and fit(["latin pop"]) == 0
    assert ST.profile_fit(["pop punk"], ["skate punk"]) >= 0.85
    assert ST.profile_fit(["pop punk"], ["hardcore punk"]) < 0.7
    assert ST.profile_fit(["metalcore"], ["post-hardcore"]) >= 0.7
    assert ST.profile_fit(["salsa"], ["merengue"]) >= 0.7 and ST.profile_fit(["salsa"], ["vallenato"]) < 0.7


def test_real_wikipedia_leads_read_right():
    from vibedeck import styles as ST
    lorna = ST.top(ST.from_text("lorna shore is an american deathcore band formed in new jersey in 2009."))
    kraken = ST.top(ST.from_text("kraken es una banda de hard rock y heavy metal colombiana fundada en medellín en junio de 1984."))
    campos = ST.top(ST.from_text("álex campos es un cantante, compositor y productor colombiano de música cristiana evangélica."))
    assert lorna == ["deathcore"] and set(kraken) == {"hard rock", "heavy metal"} and campos == ["christian"]
    assert ST.profile_fit(lorna, kraken) < 0.7 and ST.profile_fit(lorna, campos) == 0
    assert ST.profile_fit(lorna, ["symphonic metal"]) < 0.7                   # Nightwish
    assert ST.profile_fit(kraken, ["heavy metal"]) >= 0.85                    # Kraken → Iron Maiden: yes


def test_lorna_shore_deck_only_shows_deathcore_and_kin():
    from vibedeck import server
    eng, srv = server.build(server.load_config(__import__("pathlib").Path("/nonexistent.json")) | {"port": 0, "host": "127.0.0.1"}, demo=True)
    try:
        sty = {"Lorna Shore": ["deathcore"], "Alex Campos": ["christian"], "Shakira": ["latin pop", "dance pop"],
               "Kraken": ["heavy metal", "hard rock"], "Whitechapel": ["deathcore"], "Masacre": ["death metal"],
               "Bring Me The Horizon": ["metalcore", "post-hardcore"]}
        from vibedeck import styles as ST
        eng.genres.family_cached = lambda a: ST.FAMILY[sty[a][0]] if a in sty else None
        eng.genres.styles_cached = lambda a: sty.get(a)
        eng.genres.cached = lambda *a: {"main": "Rock"}
        eng.genres.artist_family = lambda *a, **k: ""
        eng.genres.country_cached = lambda a: None
        items = [{"id": str(n), "title": f"t{n}", "artist": a, "match": 95 - n}
                 for n, a in enumerate(["Alex Campos", "Shakira", "Kraken", "Whitechapel", "Nuevo", "Masacre", "Bring Me The Horizon"])]
        res = {"source": "tidal", "items": list(items), "_pool": items, "current": {"title": "Unbreakable", "artist": "Lorna Shore"}}
        eng._mark_families(res["current"], items)
        assert res["current"]["styles"] == ["deathcore"]            # the artist, not Deezer's "Rock"
        eng.filter = "keep"
        shown = [i["artist"] for i in eng.view(res)["items"]]
        # known fits first; the radio's song whose style is still unknown after them (never another style)
        assert shown == ["Whitechapel", "Masacre", "Bring Me The Horizon", "Nuevo"]
        assert all(i["match"] < 60 for i in items if i["artist"] in ("Alex Campos", "Shakira", "Kraken"))
    finally:
        srv.server_close()


def test_a_film_with_the_bands_name_never_gives_its_country():
    from vibedeck import genres as G
    g = G.Genres()
    g._get = lambda url, params=None: {"results": {"bindings": [
        {"l": {"value": "Satyricon"}, "a": {"value": "film"}, "g": {"value": "drama film"}, "cc": {"value": "IT"}},
        {"l": {"value": "Satyricon"}, "a": {"value": "film"}, "g": {"value": "fantasy film"}, "cc": {"value": "IT"}},
        {"l": {"value": "Satyricon"}, "a": {"value": "band"}, "g": {"value": "black metal"}, "cc": {"value": "NO"}},
    ]}} if "wikidata" in url else None
    assert g._wikidata_genres("Satyricon") == {"black metal": 1.0}
    assert g._wd_cc["satyricon"] == "NO"


def test_two_artists_with_one_name_are_told_apart_by_the_song():
    from vibedeck import genres as G
    g = G.Genres()
    # what the name alone gives: the thrash guitarist
    g._cache[g._fam_key("ANTONIO ROMANO")] = {"fam": "Metal", "styles": ["thrash metal"], "cc": "AR", "src": ["Wikidata"],
                                              "mb": "thrash-id", "at": int(__import__("time").time()), "v": 10}
    assert g.styles_cached("ANTONIO ROMANO") == ["thrash metal"]
    # the song "Private Jet" was recorded by another Antonio Romano
    g._mb = lambda path, params: {"recordings": [{"score": 100, "artist-credit": [{"artist": {"id": "dj-id", "name": "Antonio Romano"}}]}]} \
        if path == "/recording" else {"tags": [{"name": "tech house", "count": 3}], "area": {"iso-3166-1-codes": ["IT"]}}
    g._get = lambda url, params=None: {"results": {"bindings": []}}
    assert g.song_artist_id("ANTONIO ROMANO", "", "Private Jet") == "dj-id"
    assert g.styles_cached("ANTONIO ROMANO", "Private Jet") is None          # not the guitarist's styles
    assert g.artist_family_by_id("dj-id", "ANTONIO ROMANO", "", "Private Jet") == "Electrónica"
    assert g.styles_cached("ANTONIO ROMANO", "Private Jet") == ["house"]
    assert g.country_cached("ANTONIO ROMANO", "Private Jet") == "IT"
    assert g.styles_cached("ANTONIO ROMANO") == ["thrash metal"]              # the guitarist keeps his own


def test_a_namesake_of_another_kind_of_music_loses_to_the_songs_own_tag():
    from vibedeck import server
    class G:
        def cached(self, isrc, title, artist): return {"main": "Pop"}
        def family_cached(self, artist, title=""): return "Metal"
        def styles_cached(self, artist, title=""): return ["death metal", "metalcore"]
        def song_identified(self, artist, title): return False
    fam, st = server.song_style(G(), {"title": "Take It Back", "artist": "Yaksa"})
    assert fam == "Pop" and st == ["pop"]
    class H(G):
        def song_identified(self, artist, title): return True       # the recording says it's the metal band
    assert server.song_style(H(), {"title": "Take It Back", "artist": "Yaksa"})[1] == ["death metal", "metalcore"]


def test_the_articles_first_line_leads_over_a_long_genre_list():
    from vibedeck import genres as G, styles as ST
    wd = ST.from_names([("nu metal", 1), ("metalcore", 1), ("death metal", 1)])
    wp = ST.from_text("yaksa is a chinese metalcore band that became active in beijing's rock scene in 1997.")
    mb = ST.from_names([("death metal", 2), ("rock", 1)])
    assert G.vote({"Wikidata": wd, "Wikipedia": wp, "MusicBrainz": mb})[0][0] == "metalcore"


def test_prose_words_and_partial_names_dont_make_a_style():
    from vibedeck import styles as ST, genres as G
    # "rock scene" isn't the band's style; the first sentence decides
    assert ST.top(ST.from_text("yaksa is a chinese metalcore band that became active in beijing's rock scene in 1997. "
                               "they toured with death metal bands.")) == ["metalcore"]
    # an actress who sings: no style words at all, and "grand slam" isn't slam death metal
    assert ST.from_text("zhou xun is a chinese actress and singer. she won a grand slam of awards.") == {}
    assert ST.key_of("mandopop") == "asian pop" and ST.FAMILY["asian pop"] == "Pop"
    yaksa = G.vote({"Wikipedia": ST.from_text("yaksa is a chinese metalcore band that became active in beijing's rock scene in 1997."),
                    "Wikidata": ST.from_names([("nu metal", 1), ("metalcore", 1), ("death metal", 1)]),
                    "MusicBrainz": ST.from_names([("death metal", 3)])})
    assert yaksa[0][0] == "metalcore"
    g = G.Genres()
    g._mb = lambda path, params: {"artists": [{"name": "Xun", "score": 100, "tags": [{"name": "technical death metal", "count": 5}]}]}
    g._wikidata_genres = lambda n, cc: {}
    g._wikipedia_genres = lambda n, cc: {}
    g.deezer_genre = lambda *a: "Pop"
    assert g.styles_cached("Zhou Xun") is None
    g.artist_family("Zhou Xun", "", "Ou Yu")
    assert g.styles_cached("Zhou Xun") == ["pop"]            # the band "Xun" is someone else


def test_style_menu_scores_for_the_chosen_style():
    from vibedeck import server
    eng, srv = server.build(server.load_config(__import__("pathlib").Path("/nonexistent.json")) | {"port": 0, "host": "127.0.0.1"}, demo=True)
    try:
        cur = {"title": "Lavender Field", "artist": "AKB48", "family": "Pop", "styles": ["asian pop"]}
        items = [{"id": "1", "artist": "Eluveitie", "family": "Metal", "styles": ["folk metal"], "match": 80, "country": "CH"},
                 {"id": "2", "artist": "Ayumi", "family": "Pop", "styles": ["asian pop"], "match": 90, "country": "JP"}]
        res = {"source": "tidal", "items": items, "_pool": items, "current": cur}
        eng._suggestions = lambda st, refresh=False: res
        assert eng.suggestions({})["current"]["styles"] == ["asian pop"]       # no style picked: the song's
        eng.set_style("folk metal")
        got = eng.suggestions({})
        assert got["current"]["styles"] == ["folk metal"] and got["current"]["title"] == "Lavender Field"
        assert [i["artist"] for i in eng.view(got)["items"]] == ["Eluveitie"]
        assert items[0]["match"] == 80                                          # the cached ones untouched
        try:
            eng.set_style("polka sinfónica")
            assert False
        except ValueError:
            pass
    finally:
        srv.server_close()


def test_brazilian_styles():
    from vibedeck import styles as ST
    assert ST.key_of("bossa nova") == "bossa nova" and ST.key_of("MPB") == "mpb" and ST.key_of("pagode") == "samba"
    assert ST.key_of("funk carioca") == "funk carioca" and ST.key_of("funk") == "funk"
    assert ST.top(ST.from_text("joão gilberto foi um cantor e violonista brasileiro, um dos criadores da bossa nova.")) == ["bossa nova"]
    assert ST.profile_fit(["bossa nova"], ["mpb"]) >= 0.85 and ST.profile_fit(["bossa nova"], ["samba"]) >= 0.7
    assert ST.profile_fit(["bossa nova"], ["jazz"]) >= 0.7 and ST.profile_fit(["samba"], ["funk carioca"]) < 0.7


def test_rap_styles():
    from vibedeck import styles as ST
    assert ST.key_of("rap en español") == "rap en español" and ST.key_of("Hip Hop") == "hip hop"
    assert ST.key_of("gangsta rap") == "gangsta rap" and ST.key_of("conscious hip hop") == "boom bap"
    assert ST.top(ST.from_text("canserbero fue un rapero venezolano, referente del rap en español.")) == ["rap en español"]
    assert ST.profile_fit(["rap en español"], ["boom bap"]) >= 0.7 and ST.profile_fit(["rap en español"], ["reggaeton"]) < 0.7
    assert ST.family_label_of("Hip hop") == "Hip hop / Rap"


def test_the_world_joins_when_the_radio_is_thin():
    from vibedeck import server
    eng, srv = server.build(server.load_config(__import__("pathlib").Path("/nonexistent.json")) | {"port": 0, "host": "127.0.0.1"}, demo=True)
    try:
        class Ex:
            started = []
            def start_world(self, k): self.started.append(k)
            def tracks(self, key): return [{"id": "w1", "title": "Happy Little Boozer", "artist": "Korpiklaani", "world_style": "folk metal"},
                                           {"id": "w2", "title": "Cup of Joe", "artist": "Nobody Pop", "world_style": "folk metal"}]
        eng.explorer = Ex()
        eng.genres.family_cached = lambda a, t="": {"Nobody Pop": "Pop"}.get(a)
        eng.genres.styles_cached = lambda a, t="": {"Nobody Pop": ["pop"]}.get(a)
        eng.country_filter = ""
        cur = {"title": "Lai Lai Hei", "artist": "Ensiferum", "family": "Metal", "styles": ["folk metal"]}
        res = {"source": "tidal", "items": [], "_pool": [], "current": cur}
        got = eng._with_world(res)
        assert Ex.started == ["folk metal"]
        assert [i["artist"] for i in got["_pool"]] == ["Korpiklaani"]          # the pop namesake's real style wins
        eng.country_filter = "FI"
        assert eng._with_world(res) is res                                      # a country has its own search
    finally:
        srv.server_close()


def test_from_zero_pauses_and_waits_for_a_pick():
    from vibedeck import server
    eng, srv = server.build(server.load_config(__import__("pathlib").Path("/nonexistent.json")) | {"port": 0, "host": "127.0.0.1"}, demo=True)
    try:
        sent = []
        eng.bridge.control = lambda a, v=None: sent.append(a) or {}
        class Ex:
            def start(self, cc, refresh=False, style=""): self.key = (cc, style)
            def start_style(self, cc, k): pass
            def status(self, key): return {"phase": "done"}
            def tracks(self, key): return [{"id": "1", "title": "A", "artist": "Canserbero", "country": "VE"},
                                           {"id": "2", "title": "B", "artist": "Karol G", "country": "CO"},
                                           {"id": "3", "title": "C", "artist": "Kase.O", "country": "CO"}]
        eng.explorer = Ex()
        sty = {"Canserbero": ["rap en español"], "Karol G": ["reggaeton"], "Kase.O": ["rap en español"]}
        eng.genres.family_cached = lambda a, t="": "Hip hop" if a in sty else None
        eng.genres.styles_cached = lambda a, t="": sty.get(a)
        eng.reset_filters()
        assert sent == ["pause"] and eng.fresh
        st = {"state": "PAUSED", "title": "Raining Blood", "artist": "Slayer"}
        assert eng.suggestions(st)["items"] == [] and "De cero" in eng.suggestions(st)["message"]
        eng.set_country("CO"); eng.set_style("rap en español")
        got = eng.view(eng.suggestions(st))
        assert [i["artist"] for i in got["items"]] == ["Kase.O"] and got["source"] == "fresh"
        eng._fresh_at -= 10
        eng.suggestions({"state": "PLAYING", "title": "C", "artist": "Kase.O"})
        assert not eng.fresh                                                    # a song was chosen: new round
    finally:
        srv.server_close()



def test_autodj_checks_an_unknown_style_before_playing_it():
    from vibedeck.autodj import AutoDJ

    class Bridge:
        def queue_ids(self): return []

    class Eng:
        filter = "all"
        bridge = Bridge()
        def __init__(self, res): self.res = res
        def suggestions(self, st): return self.res
        def verify_style(self, item, cur): return {"Gontzal Mendibil": 0.0, "Korpiklaani": 0.85}[item["artist"]]

    folk = {"id": "f", "artist": "Gontzal Mendibil", "match": 95, "gfit": None}
    korpi = {"id": "k", "artist": "Korpiklaani", "match": 70, "gfit": None}
    res = {"items": [folk, korpi], "_pool": [], "current": {"family": "Metal", "styles": ["folk metal"]}}
    dj = AutoDJ(Eng(res))
    assert dj._pick({"artist": "Arkona"})["id"] == "k"          # pure folk after folk metal: never


def test_every_style_has_a_world_radio_even_with_the_databases_down(tmp_path):
    import time, requests
    from vibedeck import styles as ST, seeds as SD
    from vibedeck.explore import CountryExplorer, exact_artist
    assert not exact_artist("Ghost", "Ghost Town") and exact_artist("Simon & Garfunkel", "Simon & Garfunkel")
    for d in ST.DEFS:
        assert len(SD.seeds(d[0])) >= 8, d[0]
        assert all(len(c) == 2 and c.isupper() and a.strip() == a for a, c in SD.SEEDS[d[0]]), d[0]

    class Down:
        def get(self, *a, **k): raise requests.ConnectionError("down")
    class Cat:
        def search_tracks(self, q, limit=10):
            return [{"id": f"{q}-{i}", "title": f"S{i}", "artist": q} for i in range(5)]
    told = []
    ex = CountryExplorer(Cat(), lambda ts: None, tmp_path / "e.json", session=Down(), on_progress=lambda: told.append(1))
    def wait(key):
        for _ in range(300):
            if ex.status(key)["phase"] not in ("artists", "songs", "bpm"): return ex.status(key)["phase"]
            time.sleep(.01)
    for d in ST.DEFS:
        ex.start_world(d[0])
        assert wait("WW:" + d[0]) == "done" and len(ex.tracks("WW:" + d[0])) >= 20, d[0]
    assert ex._done["WW:black metal"]["keep"] == 3600         # a source was down: looked up again soon
    ex.start_style("NO", "black metal"); wait("NO:black metal")
    assert {t["country"] for t in ex.tracks("NO:black metal")} == {"NO"}
    ex.start_style("FJ", "black metal")
    assert wait("FJ:black metal") == "error"                  # not "nothing there": nobody answered
    st = ex.status("FJ:black metal")
    assert 13 <= st["retry_in"] <= 15 and st["wait"] == 15 and st["who"] == ["Wikidata"]
    n = len(told)
    ex._forget_error("FJ:black metal")
    assert len(told) == n + 1                                 # the decks ask again: a new try starts
    ex.start_style("FJ", "black metal"); wait("FJ:black metal")
    assert ex.status("FJ:black metal")["wait"] == 30          # a source that's resting gets more time
    ex.mb = lambda path, params: {"artists": []}
    ex._forget_error("FJ:black metal"); ex.start_style("FJ", "black metal")
    assert wait("FJ:black metal") == "empty"                  # one answered "none": that's an answer


def test_a_radio_shows_songs_while_it_still_searches(tmp_path):
    import threading, time
    from vibedeck.explore import CountryExplorer
    gate = threading.Event()
    class Cat:
        n = 0
        def search_tracks(self, q, limit=10):
            Cat.n += 1
            if Cat.n > 6: gate.wait(5)
            return [{"id": q, "title": "S", "artist": q}]
    ex = CountryExplorer(Cat(), lambda ts: None, tmp_path / "e.json", session=object())
    ex.start_world("black metal")
    for _ in range(200):
        if len(ex.tracks("WW:black metal")) >= 3: break
        time.sleep(.01)
    assert ex.status("WW:black metal")["phase"] == "songs" and len(ex.tracks("WW:black metal")) >= 3
    gate.set()


def test_a_radio_of_all_metal_takes_every_kind_of_metal():
    from vibedeck import server
    cur = {"family": "Metal", "styles": ["metal"], "picked_style": "metal"}
    assert server.style_fit(cur, {"family": "Metal", "styles": ["black metal"]}) == 1.0
    assert server.style_fit(cur, {"family": "Pop", "styles": ["latin pop"]}) == 0.0
    assert server.style_fit({"family": "Metal", "styles": ["black metal"], "picked_style": "black metal"},
                            {"family": "Metal", "styles": ["glam metal"]}) < 0.7


def test_the_dj_greets_everyone_before_repeating():
    from vibedeck import console
    console._loves_left.clear()
    n = console.since(-1)["seq"]
    console.dj_loves(0)
    assert console.since(n)["lines"] == []
    for _ in console.LOVES:
        console.dj_loves(1)
    said = [x["es"] for x in console.since(n)["lines"] if x["k"] == "dj"]
    assert sorted(said) == sorted(f"💛 El DJ ama a {w}" for w in console.LOVES)


def test_a_new_radio_leaves_nothing_old_in_the_queue():
    from vibedeck import server
    eng, srv = server.build(server.load_config(__import__("pathlib").Path("/nonexistent.json")) | {"port": 0, "host": "127.0.0.1"}, demo=True)
    try:
        eng.autodj.stop()
        eng.autodj.claim({"id": "1003", "title": "We Are the Champions", "artist": "Queen"})
        assert eng.bridge.upcoming_ids()
        eng.new_radio("", "hip hop")
        assert eng.bridge.upcoming_ids() == [] and eng.autodj.mine == {} and not eng.bridge.playing
        eng.enqueue({"id": "1009", "title": "T", "artist": "A", "mode": "next"})   # even "after this one": it starts the radio
        assert eng.bridge.queue == ["1009"] and not eng.fresh and eng.bridge.playing
        # play while it waits: the radio's first record, never the old song on pause
        eng.new_radio("", "hip hop")
        eng.suggestions = lambda st, refresh=False: {"source": "fresh", "items": [{"id": "1010", "title": "B", "artist": "C"}]}
        eng.control("toggle")
        assert eng.bridge.queue == ["1010"]
        del eng.suggestions                                 # "from zero" with nothing picked: play just resumes
        eng.reset_filters()
        assert not eng.bridge.playing
        eng.control("toggle")
        assert eng.bridge.playing
    finally:
        srv.server_close()


def test_well_known_artists_keep_their_own_style():
    from vibedeck import genres as G, styles as ST
    from vibedeck.seeds import known_styles
    assert known_styles("Queen") and ST.FAMILY[known_styles("Queen")[0]] == ST.FAMILY["classic rock"]
    assert known_styles("Nobody At All") == []
    votes = {"Wikidata": ST.from_names([("heavy metal", 1), ("hard rock", 1), ("progressive rock", 1)])}
    G.known_for(votes, "Queen")
    assert G.vote(votes)[0][0] == known_styles("Queen")[0]
    other = {"MusicBrainz": ST.from_names([("techno", 3)])}
    G.known_for(other, "Queen", sure=False)                  # a namesake of another kind: left alone
    assert G.vote(other)[0] == ["techno"]


def test_anthems_dont_stay_behind_when_epic_goes_off():
    from vibedeck import server
    from vibedeck.demo import TRACKS
    cfg = server.load_config(__import__("pathlib").Path("/nonexistent.json")) | {"port": 0, "host": "127.0.0.1", "autodj": "end"}
    eng, srv = server.build(cfg, demo=True)
    old = dict(TRACKS["1003"])
    try:
        eng.autodj.stop()
        eng._sweep_soon = lambda: eng.sweep_queue()
        eng._change_mood = lambda: None
        assert eng.autodj.mode == "always"                 # the old default, saved by itself, becomes the new one
        eng.bridge.fresh_queue()
        song = {"id": "1003", "title": "Welcome to the Black Parade", "artist": "My Chemical Romance"}
        TRACKS["1003"].update(title=song["title"], artist=song["artist"])
        eng.set_epic(True)
        eng.autodj.put(song, "next")
        assert eng.bridge.upcoming_ids() == ["1003"]
        eng.set_epic(False)
        assert eng.bridge.upcoming_ids() == []
        # left from before a restart: out of a folk metal radio, unless a person asked for it
        eng.set_style("folk metal")
        eng.bridge.queue.append("1003")
        assert eng.sweep_queue() == 1 and eng.bridge.upcoming_ids() == []
        eng.enqueue({"id": "1003", "mode": "end"})
        assert eng.sweep_queue() == 0 and eng.bridge.upcoming_ids() == ["1003"]
        # the radio's own songs stay; with another style they leave
        eng.bridge.fresh_queue()
        eng.autodj.put({"id": "1005", "title": "x", "artist": "y"}, "next")
        assert eng.sweep_queue() == 0
        eng.set_style("salsa")
        assert eng.bridge.upcoming_ids() == []
    finally:
        TRACKS["1003"].clear(); TRACKS["1003"].update(old)
        srv.server_close()


def test_regions_cover_every_country_once():
    import re
    from pathlib import Path
    from vibedeck import regions as R
    js = (Path(__file__).parent.parent / "vibedeck/static/index.html").read_text(encoding="utf-8")
    every = set(re.search(r'const ALLCC = "([^"]+)', js).group(1).split())
    whole = ("R-AM", "R-EU", "R-AS", "R-AF", "R-OC")
    flat = [c for r in whole for c in R.REGIONS[r]]
    assert every <= set(flat) and len(flat) == len(set(flat))           # all of them, each on one continent
    assert set(re.findall(r'"(R-[A-Z]{2})": \["', js)) == set(R.REGIONS) == set(R.NAMES)   # the deck has the same ones
    assert all(set(R.MAIN[r]) == set(R.REGIONS[r]) for r in R.REGIONS)
    assert R.within("CO", "R-SA") and R.within("CO", "R-AM") and R.within("CO", "CO") and R.within("", "")
    assert not R.within("MX", "R-SA") and not R.within(None, "R-SA") and not R.within("ES", "R-AM")
    assert R.valid("R-SA") and R.valid("CO") and not R.valid("R-XX") and not R.valid("XYZ")


def test_region_search_is_strict_and_takes_turns():
    import threading
    from vibedeck.explore import CountryExplorer

    class Cat:
        label = "TIDAL"
        def search_tracks(self, q, limit=10):
            return [{"id": f"{q}-{n}", "title": f"t{n}", "artist": q} for n in range(2)]

    class Wd(CountryExplorer):
        asked = []
        def _wikidata(self, cc):
            self.asked.append(cc)
            return [f"{cc} band {n}" for n in range(9)]
        def _filed(self, style, cc=""):
            return [("Sepultura", "BR"), ("Andean Band", "PE")]
    done = threading.Event()
    ex = Wd(Cat(), lambda ts: None, on_progress=lambda: done.set() if not ex._jobs else None)
    ex.start("R-SA")
    assert done.wait(10)
    got = ex.tracks("R-SA")
    from vibedeck.regions import within
    assert got and all(within(t["country"], "R-SA") for t in got)
    assert {"BR", "AR", "CO", "CL", "PE"} <= {t["country"] for t in got}        # not only Brazil
    assert Wd.asked == ["BR", "AR", "CO", "CL", "VE", "PE"]
    done.clear()
    ex.start_style("R-SA", "folk metal")
    assert done.wait(10)
    got = ex.tracks("R-SA:folk metal")
    assert any(t["country"] == "PE" for t in got) and all(within(t["country"], "R-SA") for t in got)
    assert all(t["world_style"] == "folk metal" for t in got)


def test_region_filed_keeps_the_country_inside():
    from vibedeck.explore import CountryExplorer

    class H:
        def get(self, url, params=None, **k):
            H.q = params["query"]
            rows = [("Q1x", "Dual", "US"), ("Q1x", "Dual", "FI"), ("Q2x", "Solo", "SE"), ("Q3x", "Out", "US")]
            class R:
                def raise_for_status(self): pass
                def json(self): return {"results": {"bindings": [
                    {"a": {"value": a}, "aLabel": {"value": l}, "cc": {"value": c}} for a, l, c in rows]}}
            return R()
    ex = CountryExplorer(None, None, session=H())
    assert ex._filed("folk metal", "R-EN") == [("Dual", "FI"), ("Solo", "SE")]
    assert '"SE" "NO" "FI"' in H.q


def test_engine_takes_a_region():
    from vibedeck import server
    eng, srv = server.build(server.load_config(__import__("pathlib").Path("/nonexistent.json")) | {"port": 0, "host": "127.0.0.1"}, demo=True)
    try:
        eng.autodj.stop()
        assert eng.set_country("r-eu") == "R-EU" and eng.notice()["region"] == ["Europa", "Europe"]
        try:
            eng.set_country("R-XX"); assert False
        except ValueError:
            pass
        assert eng.new_radio("R-SA", "salsa")["country"] == "R-SA"
    finally:
        srv.server_close()
