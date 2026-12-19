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

## Next ideas
- [ ] Friendly connection warning: when the phone/tablet loses WiFi or can't reach Sonos, show a small "reconnecting…" pill (raw error only on tap) and keep the deck as it was, instead of the big red technical banner
- [ ] One Auto-DJ per zone: decks announce themselves on the home network; a second deck keeps its Auto-DJ off and shows "Auto-DJ active on: <device>". Safety net: before queueing, Auto-DJ re-reads the Sonos queue and skips if someone already added a song during the current one
- [ ] TV mode (big 16:9 screens): bigger center LP and labels (10-foot UI), records spread without overlapping, remote/D-pad focus, and Android TV support (TV launcher banner) so the APK runs natively on the TV
- [ ] Don't suggest the song that's playing when TIDAL lists it under another release or artist spelling (e.g. "Jorge Ben" vs "Jorge Ben Jor")
- [ ] Queue panel: tap "En cola" (with a count badge) to open the full Sonos queue, current song highlighted and the song you just added marked; after queueing, a confirmation like "✓ Added at #5 · plays in ~12 min"
- [ ] Auto-DJ "Always" shouldn't jump ahead of songs a person just queued with "Play next"
- [ ] Phone layout: keep the orbiting records from overlapping each other and the center LP on narrow screens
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
