# Roadmap

Polishing it step by step. ✅ = done.

## v0.1.0 — first deck
- ✅ Now playing from Sonos (art, progress, controls, volume, rooms)
- ✅ TIDAL similar tracks with cover art
- ✅ Vibe score (BPM + Camelot key + tone tags + popularity) and energy filter
- ✅ Play next / Play now / Add to end
- ✅ Queue preview, tablet + phone layouts, full screen, add to home screen
- ✅ Demo mode, offline tests, Android (Termux) and Windows guides

## v0.3.0 — turntable UI
- ✅ Center LP with progress ring and tonearm, suggestions as orbiting records

## v0.4.0 — Android app
- ✅ Android app with the server inside, setup screen, background service
- ✅ APK built by GitHub Actions and published on GitHub Releases (install/update with Obtainium)

## v0.5.0 — real vibe
- ✅ BPM from Deezer (by ISRC) and key from GetSongBPM, cached on the device, feeding the Camelot/BPM score and the energy filter
- ✅ The deck remembers the last zone you picked
- ✅ License changed to GPL-3.0

## v0.6.0 — manual matching
- ✅ Estimate BPM and key by listening to the 30 s preview when the databases have no data (native on Android, numpy on PC)

## v0.7.0 — the queue and the room
- ✅ Queue panel with count badge, current song and your new song highlighted, "plays in ~X min" after queueing
- ✅ Auto-DJ "Always" lets songs people queued play first (re-reads the queue before acting)
- ✅ Friendly "reconnecting…" pill instead of the red banner
- ✅ Doesn't suggest the song that's playing under another release or artist spelling
- ✅ Phone and TV layouts: no overlapping records, bigger LP and text on big screens

## v0.7.1 — Android TV
- ✅ Installs on Android TV with a launcher banner, 32-bit ARM support
- ✅ Remote / D-pad navigation with focus highlight

## v0.7.2 / v0.7.3 — TVs
- ✅ Lite drawing mode, freeze recovery, no error page at start
- ✅ Automatic full/lite per device (device check + a one-time frame-rate test) and a manual setting

## v0.8.0 — the big one
- ✅ Lyrics mode (LRCLIB, synced lines)
- ✅ Closer = better vibe (inner and outer ring), filters that highlight
- ✅ Quick guide, automatic manual matching, needle that follows the song

## Next ideas
- [ ] One Auto-DJ per zone: decks announce themselves on the home network; a second deck keeps its Auto-DJ off and shows "Auto-DJ active on: <device>" (the queue safety net is already in v0.7.0)
- [ ] "Sign in with TIDAL" button (official TIDAL login, so users don't need developer keys)
- [ ] Submit to F-Droid once the app is mature
- ✅ Tested on the real system (Sonos + TIDAL), Dec 18 2026
- [ ] "Party mode" for guests: they suggest from their phone, the host approves
- [ ] Energy curve of the night (BPM chart of what has played)
- ✅ Auto-DJ (v0.2.0): off / at end of queue (default) / always, switch in the UI
- [ ] Search box to queue any TIDAL song
- [ ] Mini waveform or beat pulse animation synced to BPM
- [ ] Remember played history between sessions
- [ ] Blocklist (songs or artists never to suggest)
- [ ] Spanish/English UI toggle
