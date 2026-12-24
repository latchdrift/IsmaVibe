# Architecture

```
vibedeck/
  __main__.py       CLI (python -m vibedeck [--demo] [--port] [--config])
  server.py         stdlib HTTP server, JSON API, suggestion engine, Last.fm fallback
  sonos_bridge.py   SoCo: discovery, state, controls, TIDAL queueing
  tidal_client.py   TIDAL catalog API (openapi.tidal.com/v2), client-credentials auth
  vibe.py           Camelot keys, BPM/key compatibility, energy direction, match score
  audio_features.py BPM (Deezer, by ISRC) and key (GetSongBPM) lookups with an on-disk cache
  genres.py         genre line: Deezer album genre + MusicBrainz sub-genres (recording, else artist), 1 req/s, disk cache
  lyrics.py         lyrics panel: LRCLIB lookup (exact match, then search by duration), LRC parsing, disk cache
  audio_analysis.py manual matching: tempo + key from a 30 s preview (numpy on PC, AudioAnalyzer.kt on Android)
  demo.py           fake Sonos + fake TIDAL for demo mode
  static/           single-page UI (index.html), manifest, icon
tests/              offline unit tests (pytest)
```

## Data flow
1. The UI polls `GET /api/state` every 2 s. The server reads the group coordinator with SoCo (`GetPositionInfo`, transport and media info, a short preview of the queue) and returns JSON. Between polls the UI interpolates the progress bar.
2. When the track changes, the UI calls `GET /api/suggest`.
   - **TIDAL path.** The TIDAL track ID is parsed from the Sonos track URI (`x-sonos-http:track%2f<ID>.flac?sid=174…`). Then `GET /tracks/{id}/relationships/similarTracks` returns similar track IDs, and `GET /tracks?filter[id]=…&include=artists,albums,albums.coverArt` returns titles, artists, cover art, ISRC and `popularity`. TIDAL's public API leaves `bpm` and `key` empty, so `audio_features.py` fills them in: BPM from Deezer (`/track/isrc:<ISRC>`) and key from GetSongBPM (`/search/`, artist + title, Open Key converted to Camelot). Results are cached in `vibedeck-features.json` next to the config; lookups wait at most ~4 s and finish in the background otherwise.
   - **Last.fm path.** Used when the song isn't from TIDAL: `track.getSimilar`, then each result is looked up on TIDAL so it can be queued.
   - Songs already played this session, songs already in the queue and the current song are filtered out. The current song is also matched by a loose title/artist signature, so another release or artist spelling of it doesn't show up. `vibe.annotate` scores and sorts the rest.
3. Tapping a card calls `POST /api/enqueue` with `{id, mode: next|now|end}`. The answer says where the song landed (`ahead`, `eta` in seconds). `GET /api/queue` returns the whole Sonos queue for the queue panel.

## Auto-DJ
`autodj.py` runs a background thread that reads the Sonos state every 3 s. When the current song has `autodj_lead_seconds` or less left (25 by default):
- `end` (default): it acts only if nothing comes after the current song in the queue, and then appends the best match.
- `always`: it puts the best match right after the current song (`EnqueueAsNext`). It snapshots the upcoming queue when each song starts and reads it again right before acting; if a person queued something in between, it skips that song so theirs plays first.

It acts once per song. The best match is the highest vibe score among the suggestions, skipping songs already in the queue and the current or last 3 artists it picked, and it prefers the same energy. Set it with `POST /api/autodj {mode}`; its status comes with `/api/state`.

## Vibe score (0–100)
`score = 0.75 × weighted(BPM 45%, key 35%, tone tags 10%, popularity 10%) + 0.25 × TIDAL rank`

- **BPM.** Distance in %, counting half and double time; ≤3% scores 1.0 and ≥20% scores 0.1.
- **Key (Camelot).** Same key 1.0, ±1 on the wheel 0.9, relative major/minor 0.85, +2 0.6, diagonal 0.55, anything else 0.25.
- **Energy arrow.** Candidate BPM vs. current BPM (octave-normalized): more than +4 is ⇧, below −4 is ⇩, anything in between is ⇔.

## Queueing TIDAL on Sonos
No public Sonos API takes a TIDAL track ID. The Sonos app queues TIDAL tracks as `x-sonos-http:track%2f<ID>.flac?sid=174&flags=…&sn=<account>`, with DIDL metadata whose `<desc>` holds the service account token (`SA_RINCON44551_…`). IsmaVibe finds an existing TIDAL item (the current track or any queue item), uses its URI as a template with the new ID swapped in, copies its `<desc>`, and calls `AVTransport.AddURIToQueue`:
- `next`: `DesiredFirstTrackNumberEnqueued = current + 1`, `EnqueueAsNext = 1`
- `end`: position 0 (append)
- `now`: append, then `play_from_queue(n-1)`

## API
| Method | Path | Body / query |
|---|---|---|
| GET | `/api/state` | — |
| GET | `/api/suggest` | `?refresh=1` to bypass cache |
| GET | `/api/rooms` | — |
| POST | `/api/room` | `{name}` |
| POST | `/api/control` | `{action: toggle\|play\|pause\|next\|previous\|volume, value}` |
| POST | `/api/enqueue` | `{id, mode, title, artist, album, cover}` |
| GET/POST | `/api/autodj` | `{mode: off\|end\|always}` |
| GET | `/api/debug/tidal` | `?id=<tidal track id>` raw TIDAL track data |
| GET | `/art` | `?u=<sonos art url>` artwork proxy (LAN speakers only) |
| GET | `/api/health` | — |

## Security
The server has no login and is meant for a trusted home LAN. Anyone on your WiFi who opens the page can control the music, which is usually the point at a party. Don't expose the port to the internet. `config.json` holds your TIDAL secret and is git-ignored.
