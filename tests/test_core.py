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
    assert out["bpm"] == 92.0 and out["camelot"] == "5B" and out["v"] == 2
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


def test_bpm_range_setting(tmp_path):
    from vibedeck import server as S
    class E:
        cfg, demo, auto_match, cfg_path = {}, True, True, str(tmp_path / "c.json")
        def apply_config(self, cfg): self.cfg = cfg
    e = E()
    assert S.public_config(e)["bpm_range"] == S.BPM_RANGE_DEFAULT
    assert S.save_config(e, {"bpm_range": "90-180"})["bpm_range"] == "90-180"
    assert S.save_config(e, {"bpm_range": "1-2; rm"})["bpm_range"] == "90-180"   # unknown values ignored


def test_pc_auto_update(tmp_path):
    import importlib.util, io, json as _j, zipfile
    from pathlib import Path
    spec = importlib.util.spec_from_file_location("vd_update", Path(__file__).resolve().parent.parent / "scripts" / "update.py")
    up = importlib.util.module_from_spec(spec); spec.loader.exec_module(up)

    root = tmp_path / "install"
    (root / "vibedeck").mkdir(parents=True)
    (root / "vibedeck" / "__init__.py").write_text('__version__ = "0.8.2"\n')
    (root / "config.json").write_text('{"getsongbpm_api_key": "MINE"}')
    (root / "vibedeck-pear.json").write_text('{"token": "MINE"}')
    (root / "notes.txt").write_text("mine")

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        top = "latchdrift-Sonos-VibeDeck-abc123/"
        z.writestr(top + "vibedeck/__init__.py", '__version__ = "0.8.3"\n')
        z.writestr(top + "vibedeck/new_module.py", "x = 1\n")
        z.writestr(top + "config.json", '{"getsongbpm_api_key": ""}')          # must never replace yours
        z.writestr(top + "android/app/build.gradle.kts", "android")             # not needed on the PC
        z.writestr(top + "scripts/start-windows.bat", "@echo new")              # the running .bat stays
        z.writestr(top + "../evil.txt", "no")
    n = up.apply_zip(buf.getvalue(), root, expect="v0.8.3")
    assert n == 2 and up.local_version(root) == "0.8.3" and (root / "vibedeck" / "new_module.py").exists()
    assert _j.loads((root / "config.json").read_text())["getsongbpm_api_key"] == "MINE"
    assert "MINE" in (root / "vibedeck-pear.json").read_text() and (root / "notes.txt").read_text() == "mine"
    assert not (root / "android").exists() and not (root / "scripts" / "start-windows.bat").exists()
    assert not (tmp_path / "evil.txt").exists()

    import pytest
    with pytest.raises(ValueError):                                        # tag and files must agree
        up.apply_zip(buf.getvalue(), root, expect="v0.9.0")
    assert up.version_tuple("v0.10.0") > up.version_tuple("0.9.9")
    rel = {"tag_name": "v0.8.3", "zipball_url": "https://api.github.com/repos/x/y/zipball/v0.8.3"}
    assert up.latest("x/y", get=lambda u, t: _j.dumps(rel).encode()) == ("v0.8.3", rel["zipball_url"])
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
    assert dj._pick(st)["id"] == "s"                 # without Mantener, the best match as before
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
        def family_cached(self, artist): return {"Metallica": "Metal", "Grupo Niche": "Salsa"}.get(artist)
        def country_cached(self, artist): return {"Metallica": "US", "Grupo Niche": "CO", "Soda Stereo": "AR"}.get(artist)
        def artist_family(self, *a, **k): raise AssertionError("no network while building")

    eng = server.Engine(None, None, None)
    eng.genres = G()
    cur = {"title": "De música ligera", "artist": "Soda Stereo"}
    pool = [{"artist": "Metallica"}, {"artist": "Grupo Niche"}, {"artist": "Nuevo"}]
    eng._mark_families(cur, pool)
    assert cur["family"] == "Rock" and [p["gfit"] for p in pool] == [0.7, 0.0, None]
    assert cur["country"] == "AR" and [p["country"] for p in pool] == ["US", "CO", None]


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
    hb = Heartbeat(tmp_path / "vibedeck-id.json", "sonos", "9.9.9", now=lambda: clock[0])
    first = hb.due()
    assert first["due"] and first["url"].startswith("https://vibedeck-latchdrift.goatcounter.com/count?p=/sonos/")
    assert "t=sonos%209.9.9" in first["url"]
    assert hb.due() == {"due": False}                     # a second screen right after: nothing
    clock[0] += 23 * 3600
    assert hb.due() == {"due": False}
    again = Heartbeat(tmp_path / "vibedeck-id.json", "sonos", "9.9.9", now=lambda: clock[0])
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
        view = eng.view(res)
        assert view["items"] and all(i["country"] == "SA" and i.get("explored") for i in view["items"])
        assert all(i["title"] != st["title"] for i in view["items"])           # never the song that's playing
        scores = [i["match"] for i in view["items"]]
        assert scores == sorted(scores, reverse=True)                          # closest fit first
        assert eng.explorer.status("SA")["songs"] > 0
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


# ------------------------------------------------ TIDAL on this device
class FakeMB:
    """Stands in for MediaBridge.kt: a TIDAL app that only obeys one method."""
    def __init__(self, accepts="search"):
        self.accepts = accepts
        self.s = {"access": True, "tidal_installed": True, "volume": 40, "package": "com.aspiro.tidal",
                  "state": "PLAYING", "title": "Enter Sandman", "artist": "Metallica", "album": "",
                  "art": "", "duration_ms": 330000, "position_ms": 100000, "actions": 0}
        self.tries = []
        self.cmds = []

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
        if method in ("scheme", "link"):
            return False
        if method in ("uri_tidal", "uri_web"):
            return False                     # not offered by this player
        if method == self.accepts:
            self.s.update(title=title, artist=artist, position_ms=0, state="PLAYING", duration_ms=200000)
        return True


def _bridge(mb, **kw):
    from vibedeck import android_bridge as ab
    ab.WAIT.update({m: 0.9 for m in ab.WAIT})
    return ab.AndroidBridge(mb=mb, start=False, **kw)


def test_android_finds_and_remembers_method():
    mb, saved = FakeMB(accepts="intent"), []
    b = _bridge(mb, on_method=saved.append)
    assert b.play({"id": "1", "title": "Fuel", "artist": "Metallica"})
    assert mb.tries == ["search", "uri_tidal", "uri_web", "scheme", "link", "intent"]
    assert b.method == "intent" and saved == ["intent"]
    mb.tries.clear()
    assert b.play({"id": "2", "title": "One", "artist": "Metallica"})
    assert mb.tries == ["intent"]          # straight to what worked


def test_android_queue_and_end_of_song():
    mb = FakeMB(accepts="search")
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


def test_android_tidal_jumps_on_its_own():
    mb = FakeMB(accepts="search")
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


def test_android_artist_dash_title_lookup():
    seen = []

    def resolver(a, t):
        seen.append((a, t))
        return {"id": "9", "title": "Raga Bhairav", "artist": "Charanjit Singh"} if a == "Charanjit Singh" else None
    mb = FakeMB()
    mb.s.update(title="Charanjit Singh - Raga Bhairav", artist="Raj")
    b = _bridge(mb, resolver=resolver)
    b.state()
    for _ in range(40):
        if b.state()["tidal_id"]:
            break
        time.sleep(0.05)
    assert b.state()["tidal_id"] == "9" and ("Charanjit Singh", "Raga Bhairav") in seen


def test_android_next_with_empty_queue_takes_best_pick_and_previous_goes_back():
    mb = FakeMB(accepts="search")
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
