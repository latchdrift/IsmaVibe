# Changelog

## 0.8.1 — 2026-12-20
- **Genre and sub-genres.** A new line under the song shows the main genre in the accent color and up to two sub-genres, like *ROCK · Hard rock · Glam metal*; it also shows under the record in lyrics mode. The main genre comes from Deezer (the album's genre, matched by ISRC) and the sub-genres from MusicBrainz community genres for the recording, or the artist's when the recording has none (hover to see which). MusicBrainz is queried at most once per second with VibeDeck's own User-Agent, and everything is cached on disk.
- Title and artist lines are a bit smaller to make room.
- **Night mode.** A new moon button turns everything to grayscale: covers, rings, arrows, buttons, lyrics. It swaps the color palette instead of filtering the whole screen, so it adds no work per frame (safe on TVs). Remembered per screen.
- **Compact Auto-DJ.** The three Auto-DJ options are now icons (⏻ off, end of queue, ∞ always) with their full name on hover, which frees room in the header; on phones it shares the second row with the settings buttons, so the records get more space.

## 0.8.0 — 2026-12-20
- **Lyrics mode.** A new lyrics button turns the deck into a sing-along screen: the record spins on the left with the Auto-DJ status and the BPM and key chips under it, and the lyrics scroll on the right, with the line being sung lit up. Synced lyrics follow the song to the line (seeking moves them too); songs with only plain lyrics scroll smoothly with the progress; instrumentals and songs without lyrics say so. Works with the TV remote (Back closes it) and remembers per screen if it was open. Lyrics come from [LRCLIB](https://lrclib.net) (no key needed), matched by title, artist, album and duration, cached on disk, and VibeDeck backs off if LRCLIB asks it to wait.
- **Quick guide.** The first time VibeDeck opens on a screen, a short guide explains every symbol: the vibe score ring, the green ⇧ / yellow ⇔ / blue ⇩ energy arrows, BPM and Camelot key chips, estimated values with ~, *unmatched* and manual matching, the filters, Auto-DJ modes, the queue, progress ring and needle, and the status dot. Open it again any time with the new **?** button. Works with the TV remote (OK closes it, Back too).
- **Closer means better.** The records with the best vibe now hug the center record, best one at the top right and then clockwise. The ones that don't fit around it go to a second, outer line. On cramped screens (a phone sideways) it falls back to a single ring, still best first.
- **Filters highlight instead of reshuffling.** Todo / Mantener ⇔ / Subir ⇧ / Bajar ⇩ light up the records with that energy and dim the rest, so nothing moves and the distance keeps meaning the vibe. *Todo* is the default now.
- Record labels no longer overlap the record below them (the layout now measures the real label size, also with the bigger TV fonts).

## 0.7.5 — 2026-12-20
- **Manual matching runs on its own.** When neither Deezer nor GetSongBPM knows a song, VibeDeck now listens to its 30-second preview and estimates BPM and key automatically, for the song playing and for unmatched suggestions. No tap needed. The *manual matching* chip and the "(unmatched - manual matching)" note still show, so you know the values (with a ~) are estimates; the chip pulses while it listens.
- New Setup switch **Manual matching automático** (on by default). Turn it off to go back to the on-demand button.
- Fixed a race where a very fast estimate could be missed until the next song.
- A small "by latchdrift" signature under the VibeDeck logo.

## 0.7.4 — 2026-12-19
- **The needle follows the song.** The tonearm drops on the outer groove when a song starts and walks toward the label as it plays, ending just outside it. Seeking moves it too.
- **Settings reachable with the remote.** The ⚙ button now takes focus with the arrows, and the Setup page can be used with a TV remote too: arrows jump between fields and buttons, OK toggles switches and options.

## 0.7.3 — 2026-12-19
- **Full or lite, picked per device.** The Android app checks the device when it opens: 32-bit systems, low-RAM devices and chips with few cores go straight to the lite mode. On everything else the deck starts in full mode, measures its own frame rate for 3 seconds the first time, and keeps full only if it stays smooth. So a strong TV (or tablet) gets the blurred cover background and all the spinning records, and a weak one stays smooth.
- **New setting: Visual effects on this screen** (Setup): Automatic, Full or Lite, saved per screen, with what was decided and why, and a button to measure again. Browsers on a PC keep full unless you choose otherwise.

## 0.7.2 — 2026-12-19
- **Smoother on TVs.** On Android TV the deck uses a lighter drawing mode: no live blur behind the records, no drop shadows redrawn every frame, the small records stand still and the progress bar updates a few times per second. Weak TV chips no longer stutter or draw dark boxes around the turntable. Any screen can use it with `?lite=1` (and `?lite=0` turns it off).
- **Recovers from freezes.** If the page stops answering (frozen record, remote ignored), the app now notices within seconds and reloads it on its own, instead of needing a force close. Same if Android kills the page in the background.
- **No more "Webpage not available" at start.** The app waits on its splash screen until the server is ready.
- The album cover on the records is clipped to a circle on every device.

## 0.7.1 — 2026-12-19
- **Android TV.** VibeDeck now installs on Android TV / Google TV and shows up in the TV's app row with its own banner.
- **32-bit ARM support.** Most Android TVs (and older phones and tablets) run 32-bit Android, where the APK used to fail to install. The app now ships for both 64-bit and 32-bit ARM (Python 3.11 inside the app).
- **Remote and keyboard control.** Arrow keys move between the records and buttons with a clear highlight, OK/Enter selects, Back/Esc closes the queue and the song sheet, and left/right on the progress bar jumps 10 seconds.

## 0.7.0 — 2026-12-19
- **Queue panel.** Tap **EN COLA** (it shows how many songs are left) or the queue row to open the whole Sonos queue: what already played, what's playing and what comes next. The song you just added is highlighted.
- **Move through the song.** Drag or tap the progress bar to jump to any part of the song (a time bubble shows where you land).
- **Know where your song went.** After queueing you see "✓ Plays after this one" or "✓ Added at #5 (3 before) · plays in ~12 min".
- **Auto-DJ respects people.** In *Always* mode, if someone queued a song during the current one, Auto-DJ lets it play first and doesn't add its own pick. Right before acting it reads the Sonos queue again.
- **Friendly connection warning.** The big red error banner is gone. When the WiFi or Sonos drops, a small "Reconnecting…" pill shows (details on tap), the deck dims and keeps its place, and you get "✓ Connected again" when it's back.
- **No more suggesting the song that's playing**, even when TIDAL lists it under another release or artist spelling ("Jorge Ben" vs "Jorge Ben Jor", "(Remastered)").
- **Layout for phones and big TVs.** The orbiting records never overlap each other or the center LP, the LP grows to use the free space, and big screens get larger text.

## 0.6.0 — 2026-12-19
- **Manual matching.** When a song is *unmatched*, a **manual matching** button appears next to it. Turn it on and VibeDeck listens to the song's 30-second Deezer preview and estimates its BPM and key (shown with a ~, like *~128 BPM*). It also estimates the unmatched suggestions. It switches itself off when the next song already has data in Deezer / GetSongBPM, and keeps listening while songs stay unmatched.
- On Android the analysis is native Kotlin (Android's own decoder), so the app barely grows. On a PC it uses numpy + miniaudio, installed by `start-windows.bat`.
- Estimates are cached, so each song is listened to only once.

## 0.5.1 — 2026-12-19
- **"unmatched" tag.** When neither Deezer nor GetSongBPM knows a song's BPM or key, a small dashed *unmatched* chip shows under the title (and in the record's action sheet), with a tooltip explaining why. No more guessing whether it's a bug.
- Docs: updated Windows setup guide.

## 0.5.0 — 2026-12-19
- **Real vibe: BPM and key.** VibeDeck now looks up each track's BPM on Deezer (matched by ISRC, no setup) and its key on GetSongBPM (free API key, new field in the setup screen). The vibe score finally uses tempo and the Camelot wheel, and the *Raise/Lower* energy filter works. Lookups are cached on the device, so each song is checked once.
- **Remembers your zone.** The zone you pick in the deck is kept for the next start.
- **License changed to GPL-3.0-or-later.** VibeDeck stays free and open, and copies or modified versions must stay open too. v0.4.0 and earlier were released under MIT.
- README: a note before we start, why Sonos + TIDAL, and credits.

## 0.4.0 — 2026-12-18
- **Android app.** VibeDeck now runs as an Android app: the same Python server runs inside the app (via Chaquopy) and the deck opens full screen. A background service with a notification keeps Auto-DJ going with the screen off.
- **Setup screen** (`/setup`, gear button): Sonos speaker IP and room, TIDAL Client ID/Secret, country, Last.fm key and demo mode, saved on the device. First launch opens it automatically. Secrets are never sent back to the browser.
- **Automatic builds.** GitHub Actions builds the APK; tagged versions are signed and attached to a GitHub Release. `scripts/make_signing_key.py` creates the signing key.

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
