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
