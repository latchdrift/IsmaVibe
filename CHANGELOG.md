# Changelog

## 0.3.0 — 2026-12-18
- New turntable UI. The song that's playing is a big spinning LP in the middle, with its cover as the record label, a progress ring and a tonearm that drops when it plays and lifts on pause.
- Suggestions orbit around it as smaller spinning records, each with its vibe score and energy arrow, best match on top. They fly in when the song changes.
- Bottom transport bar (title, progress, controls, volume) and a compact queue row. Phones get the same layout with 6 orbiting discs.

## 0.2.0 — 2026-12-18
- **Auto-DJ.** Three modes with a switch in the UI: off, at end of queue (default) and always. It runs in the server, avoids the current artist and the last artists it picked, and never re-adds songs that are already in the queue.
- Suggestions skip every song already in the Sonos queue, not only the upcoming ones.
- The current song uses TIDAL's 640px cover. Sonos speaker artwork is proxied through the server so any browser can show it.
- Sonos reads retry once with fresh discovery instead of failing, and failed suggestions retry by themselves. Fixes "No Sonos speaker found yet" on track change.
- `/api/debug/tidal?id=` returns what TIDAL sends for a track.

## 0.1.0 — 2026-12-18
First version.
- Python server (stdlib HTTP + SoCo + requests)
- Tablet/phone UI with now playing, vibe-matched suggestions, energy filter and one-tap queueing
- TIDAL catalog API client (client credentials), Last.fm fallback
- Demo mode, offline tests, Android (Termux) and Windows guides
