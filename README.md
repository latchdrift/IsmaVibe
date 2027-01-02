# IsmaVibe

```
        |       |
    |   |   |   |       |
    |   | | |   |   |   |
  | | | | | | | | | | | |
 =========================
```

> **A note before we start.** I've always been a DJ in silence, and IsmaVibe was born from that. I believe in free software: free of charge, reusable, and made to add value to great hardware. I'm very grateful to Sonos for the quality of their sound and for the hardware they build. That's why IsmaVibe is not, and won't be, a paid product. It's my contribution to the experience of having Sonos and TIDAL, for everyone who loves music.
>
> The Sonos + TIDAL combination has always been great for me because it brings together the best of both worlds. On one side, a platform that takes both the music and the people who make it seriously: it usually pays artists noticeably more per stream than the competition, and it offers lossless, high-fidelity audio. On the other, Sonos's top-notch hardware, which connects over Wi-Fi and makes the most of every detail of that quality, without the losses of Bluetooth. In short, you get clean, powerful sound on beautifully built equipment, knowing you're supporting the bands and musicians you listen to in a fairer way. From here, my personal bravo to the Sonos team and the people at TIDAL for what they do.
>
> **Una nota antes de empezar.** Siempre fui un DJ en silencio, y IsmaVibe nació de eso. Creo en el software libre: gratis, reutilizable y hecho para sumarle a grandes productos de hardware. Le estoy muy agradecido a Sonos por la calidad de su sonido y por el hardware que construyen. Por eso IsmaVibe no es ni será un producto de pago. Es mi aporte a la experiencia de tener Sonos y TIDAL, para todos los que amamos la música.
>
> La combinación de Sonos y TIDAL siempre ha sido genial para mí porque une lo mejor de ambos mundos: por un lado, una plataforma que se toma en serio tanto la música como a quienes la crean, que suele pagarles a los artistas bastante mejor por reproducción que la competencia y ofrece audio de altísima fidelidad sin pérdidas; y por el otro, el hardware de primera de Sonos, que al conectarse por Wi-Fi aprovecha cada detalle de esa calidad, sin las pérdidas del Bluetooth. En pocas palabras, disfrutas de un sonido limpio y potente en un equipo muy bien construido, con la tranquilidad de estar apoyando de una forma más justa a las bandas y músicos que escuchas. Desde aquí, mi ¡bravo! personal al equipo de Sonos y a la gente de TIDAL por lo que hacen.

> **New name: VibeDeck is now IsmaVibe.** This project was born as *VibeDeck*. In December 2026 we found that many other projects already use that name for very different things: two music player apps in the app stores, a dating app, a hardware controller, several AI-coding tools and dozens of GitHub repositories. To give it a name of its own, it's now **IsmaVibe**, from my name, Ismael. Same app, same features, same updates: nothing changes for you, and old links keep working.
>
> **Nuevo nombre: VibeDeck ahora es IsmaVibe.** Este proyecto nació como *VibeDeck*. En diciembre de 2026 nos dimos cuenta de que muchos otros desarrollos ya usan ese nombre para cosas muy distintas: dos reproductores de música en las tiendas de apps, una app de citas, un control de hardware, varias herramientas para programar con IA y decenas de repositorios en GitHub. Para darle identidad propia, ahora se llama **IsmaVibe**, por mi nombre, Ismael. Es la misma app, con las mismas funciones y actualizaciones: para ti no cambia nada y los enlaces anteriores siguen funcionando.

> **One app for every situation.** Until version 0.12 there were two editions: *IsmaVibe for Sonos* (Sonos + TIDAL) and *IsmaVibe Rebel Edition* (YouTube Music through Pear Desktop). From 0.13 they are **one app**: you pick where the music plays (🏠 Sonos at home, 📱 TIDAL on this phone, 📱 YouTube Music on this phone, or 💻 Pear on a PC) and switch whenever you want. If you used the Sonos edition, the app updates as always and keeps your settings. The Rebel Edition repository stays online but won't get new versions.
>
> **Una sola app para cada situación.** Hasta la versión 0.12 había dos ediciones: *IsmaVibe for Sonos* (Sonos + TIDAL) e *IsmaVibe Rebel Edition* (YouTube Music con Pear Desktop). Desde la 0.13 son **una sola app**: eliges dónde suena la música (🏠 Sonos en casa, 📱 TIDAL en este celular, 📱 YouTube Music en este celular o 💻 Pear en un PC) y cambias cuando quieras. Si usabas la edición de Sonos, la app se actualiza como siempre y conserva tu configuración. El repositorio de la Rebel Edition sigue en línea, pero ya no recibe versiones nuevas.

**A DJ-style "now playing" deck with next-song suggestions that follow the vibe of what's playing.**
At home with Sonos and TIDAL, on the go with TIDAL or YouTube Music on your Android phone, or with YouTube Music in Pear Desktop on a PC. You use it from the Android app or any browser on your home network: a tablet, a TV, a phone or the PC itself.

*[Español abajo](#español)*

![IsmaVibe on a tablet](docs/screenshots/tablet-demo.png)

---

## Why I built this

I've always been a DJ in silence. The kind of person who, at a gathering, is already thinking about the next song: reading the room, knowing when to turn it up and when to let the music breathe, without ever having had a booth.

IsmaVibe was born from that: wanting the music at home to sound like someone was taking care of it. One song leading into the next without breaking the vibe, and anyone, from a tablet or a phone, able to join in.

I built it on nights and weekends, with my family as its first audience. My kids pitched in: one wanted the DJ to travel the world, and another laughed at a zombie hand that looked like a Pac-Man ghost, until we got it right. My friends tested it song by song. That's why IsmaVibe carries a little of each of them.

**The whole song, start to finish.** I love letting a song play all the way through. IsmaVibe never trims a song or blends it into the next one: the intro and the ending are part of it too. The one that does talk over the end is the radio host, because that's what keeps the music moving. So it has an ON / OFF switch (🎙 HOST, in the player): if you'd rather hear every last note, turn it off and that's it.

It's free and it will stay free. It isn't a product: it's my way of thanking music for everything it has given me. If a song it suggested ever made you close your eyes or pull someone up to dance, it was worth it.

Thanks for letting it play in your home.

— **Isma** · *latchdrift* · Bogotá · [github.com/latchdrift/IsmaVibe](https://github.com/latchdrift/IsmaVibe) · free software (GPL)

## What it does

- **Now playing, big.** Album art, title, artist, progress (drag it to move through the song), play/pause/skip and volume, read live from your Sonos system.
- **"What's next" cards.** TIDAL's similar tracks for the current song, each with its cover art.
- **Vibe match.** Every suggestion gets a score from 0 to 100 that weighs **BPM** (half and double time count), **harmonic key** on the Camelot wheel that DJs use, popularity and TIDAL's own similarity ranking. BPM comes from Deezer (matched by ISRC, no setup) and key from [GetSongBPM](https://getsongbpm.com) (free API key). Without a GetSongBPM key it still works, just with BPM only. When neither database knows a song, it's tagged *unmatched* and **manual matching** kicks in on its own: IsmaVibe listens to the 30-second preview and estimates BPM and key (shown with a ~). It can be switched to on-demand in Setup.
- **Closer = better.** The best matches hug the center record; the rest sit on an outer line.
- **Energy filter.** *All*, *Keep ⇔*, *Raise ⇧* or *Lower ⇩* lights up the records going that way, so you can steer the party. *Keep* also stays in the same kind of music or a close one (rock with metal, salsa with merengue; never rock to salsa or country), and Auto-DJ follows it too.
- **Light and Dark (☀️ / 🌑).** *Light* lets in only songs in a major key, *Dark* only songs in a minor one. It's strict: if a song's key isn't known, it stays out, and Auto-DJ obeys it too. The mood changes from the very next song, or right away with **▶ Now**; songs that people picked stay in the queue. The key isn't always the mood of the lyrics.
- **Epic (🏟️).** Only anthems, the songs everyone sings together. They come from a starter list and from public Deezer playlists where more than one agrees. Combine it with Light, Dark or a country.
- **Country.** Pick a country and only its artists show, searched across the song's whole radio (not just the records on screen). Auto-DJ gives them priority and, if there are none, keeps the music going with the rest. The playing artist's country shows as a flag next to BPM and key.
- **Favorites (♥).** Save the songs you love with one tap and play them again from your list, on any screen.
- **Continents and regions (🌎🌍🌏).** The same menu takes a whole continent or a part of it: the Americas (North, Central, the Caribbean, South), Europe (North, West, South, East), Asia (East, Southeast, South, Central, the Middle East), Africa and Oceania. With a style too: *Folk metal* from *Northern Europe*.
- **Explore a country (🌎).** Pick any country and IsmaVibe finds its music, puts first the songs closest to what's playing (BPM and key) and lets Auto-DJ take you on a trip there.
- **DJ mode (⚡).** A pixel DJ fills the screen and plays the music for you: put on one song and he keeps the vibe going, moving to each song's beat, with the BPM, key, time and your city in the corner. Some bands hide a surprise, and the DJ travels to each song's country: its flag colors on his scarf and a landscape from that part of the world.
- **Artist info (ⓘ).** Tap the *i* next to who's playing: members (Wikidata) and a short review from Wikipedia, with the link to the article.
- **Spanish or English.** Each screen follows its device's language, or pick one in *Temas → Idioma*.
- **Temas (Styles and Colors).** One button with two sections: three layouts for the records (*Original* around the turntable, *Row* below a bigger turntable, *List* in a column) and five palettes for the whole room: Original, Ocean, Fire, Emerald and **To the beat**, where each song takes the color of its key on the Camelot wheel and the background light pulses on its BPM. Each screen remembers its choice.
- **iPhone and iPad.** Open the deck's address in Safari and choose *Share → Add to Home Screen*: it opens like an app, with its own icon.
- **One tap to queue.** *Play next*, *Play now* or *Add to end* of the Sonos queue.
- **Genre and sub-genres.** Under the song: the main genre from Deezer and up to two sub-genres from [MusicBrainz](https://musicbrainz.org) (the recording's, or the artist's when the recording has none), like *ROCK · Hard rock · Glam metal*.
- **Night mode.** One tap turns the whole deck grayscale for late listening.
- **Lyrics mode.** One tap on the lyrics button and the deck becomes a sing-along screen: the record spins on the left with the Auto-DJ status, BPM and key, and the lyrics scroll on the right with the current line lit up, in time with the song (seeking moves them too). Lyrics come from [LRCLIB](https://lrclib.net), a free and open lyrics database. IsmaVibe doesn't include any lyrics; they're fetched while the song plays.
- **Queue.** Shows the next songs, and a tap on *EN COLA* opens the whole Sonos queue. After queueing it tells you where your song landed and when it plays.
- **Its own queue (Sonos).** IsmaVibe doesn't inherit an old Sonos queue: when a deck opens after a few hours (or in another room), only the song playing stays and the Auto-DJ plus what people pick build the new queue. The queue panel's **New** button does it any time.
- **Party mode (QR).** Guests scan a QR code on the deck and ask for songs from their phone's browser, on the same Wi‑Fi, without installing anything. Their picks go to the end of the queue, with a short wait between requests so nobody takes over, and the deck shows who asked for what. Each party gets a new code.
- **Pixel visualizer.** LED bars in pixel squares around the record jump to each beat, like the old Winamp spectrum. They follow the song's BPM (IsmaVibe never touches the audio itself). Off on TVs by default.
- **Auto-DJ.** A switch at the top with three settings. *Off* only shows suggestions. *At end of queue* respects your queue and adds the best match only when it is about to run out, so the music never stops. *Always* (the default) puts the best match right after every song. In *Always* it lets songs people queued play first. It never repeats the current artist or songs already in the queue, and it runs in the server, so it keeps going even if the screen you're using turns off.
- **Any screen, any browser.** Landscape layout for tablets and PCs, single column for phones, full screen, and you can add it to the Android home screen.
- **Demo mode.** Try the whole UI with no speakers and no API keys.

## Where the music plays

Open the menu at the top of the deck (or *Settings → Where does the music play?*) and pick your mode: **Sonos Mode**, **TIDAL Mode**, **YT Mode** or **YT Pear Mode**. The deck, the suggestions, Auto-DJ, DJ mode, favorites and *Explore a country* work the same in all four.

| Mode | Where it sounds | Songs and suggestions from | You need |
|---|---|---|---|
| 🏠 **Sonos at home** | Your Sonos speakers | TIDAL | Sonos on the same Wi-Fi + free TIDAL developer keys |
| 📱 **TIDAL here** | This Android phone or tablet (speaker, headphones, Bluetooth) | TIDAL | The TIDAL app signed in + the same TIDAL keys |
| 📱 **YouTube Music here** | This Android phone or tablet | YouTube Music | The YouTube Music app with **Premium** (without it, it pauses when it's not on screen) |
| 💻 **Pear on a PC** | The PC running [Pear Desktop](https://github.com/pear-devs/pear-desktop) (and, if you want, the TV) | YouTube Music | Pear Desktop + IsmaVibe on that PC |

The two "here" modes exist only in the Android app (iPhone and iPad don't let apps control other apps' players). In the Android app, *Pear on a PC* means the app finds the PC on your Wi-Fi and shows its deck.

**Performance of switching modes:** none while you use it. Only the chosen mode runs; switching rebuilds the player and the catalog once (a second or two).

### The notification (Android)

While IsmaVibe runs, Android shows a notification, also on the lock screen, with:

- **what the DJ is doing**: *DJ in charge* (Auto-DJ always), *DJ on standby* (adds a song when the queue runs out) or *DJ only suggests*, plus the energy filter, the country you're exploring and where it plays (*Sonos Living room*, *TIDAL here*…);
- **the song now** with its cover;
- **the next song**: the next one in the queue, or the one the DJ will pick;
- **⏮ ⏯ ⏭** and **Stop**.

Performance: very light. The app asks its server for a tiny summary (a few hundred bytes) every 2 seconds with the screen on and every 5 seconds with it off, redraws only when something changes and downloads each cover once, as a small thumbnail. The DJ's next pick is worked out once per song, from suggestions the deck already has. On TVs it stays off in *Pear on a PC* mode, where nobody would see it.

### 🎙 The narrator

Like a radio DJ: near the end of each song it announces the next one, finishing about 10 seconds before the song ends: who sings it, who's on drums and bass (for the year of the song), the year and a short review, like *"Coming up, taking it down a notch: Bon Jovi, "These Days", from ’95. Jon Bon Jovi on vocals, Tico Torres on drums and Hugh McDonald on bass. Mid-tempo nineties rock, about 90 BPM. Enjoy!"* When you turn it on it presents the song playing. If nothing is queued, the Auto-DJ picks the next song right then, so what's announced is what plays.

- What it says: IsmaVibe's own phrases, or written by an AI like a live host, free: **AI on this PC** with [Ollama](https://ollama.com) (Gemma 3 4B, offline) or **AI in the cloud** with Gemini and your own free Google AI Studio key. The AI only gets facts IsmaVibe already has and each line is checked; if it makes something up, the usual phrases speak.
- The **🎙 HOST** button in the player (next to the volume) turns it on and off on each device: it comes **ON** by default; tap it for **OFF**. With several screens ON at once (a tablet, a phone, the PC), the Sonos speakers still say each announcement only once.
- English by default (Spanish in *Settings → Narrator*).
- Voice: **Kokoro** (Michael). On a PC, pick it in Settings; the PC downloads it once (about 120 MB), then works offline. In the Android app on a 64-bit phone or tablet, pick *Michael · Kokoro* in Settings and the app downloads it once (about 122 MB) and makes the voice right on the device with [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx), also for the Sonos speakers. Otherwise (TVs, 32-bit devices, Spanish) the device's own voice.
- The music goes down while it talks and comes back up after.
- Data: MusicBrainz band memberships and first-release dates, plus the deck's own BPM and genre. No AI, no account.

Performance: turned OFF, none. ON, one MusicBrainz lookup per new song and per new artist, cached. Kokoro costs the PC about a second of CPU per intro (prepared ahead for the next song) and ~300 MB of RAM once loaded; phones and TVs only play a small WAV. Michael on a phone or tablet: a few seconds of CPU per song (about as long as the line itself on a recent phone), started ~110 s before the song ends so it's ready in time (if not, the system voice says it), and ~300 MB of RAM while the narrator is on (freed when it's turned off).

## How it works

```
 Tablet / phone / TV  ──HTTP──►  IsmaVibe (Python)  ──►  the player:  Sonos (UPnP/SoCo)
                                       │                              TIDAL or YouTube Music app (Android media session)
                                       │                              Pear Desktop (its local API)
                                       ├──HTTPS──►  the catalog: TIDAL API or YouTube Music (ytmusicapi)
                                       └──HTTPS──►  Deezer + GetSongBPM (BPM and key, cached), Last.fm (optional)
```

IsmaVibe is a small Python server that runs on any device on your home network: an Android tablet or phone (with Termux), or a Windows/Mac/Linux PC. Sonos speakers only accept control from inside the local network, so it has to run at home. More detail in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Android app

The easiest way: install the **IsmaVibe app** on your Android tablet, phone or TV. The server runs inside the app, so you don't need a PC (except for *Pear on a PC*).

1. Install [Obtainium](https://github.com/ImranR98/Obtainium) (it installs and updates apps straight from GitHub Releases).
2. In Obtainium tap **Add app** and paste `https://github.com/latchdrift/IsmaVibe`.
3. Install IsmaVibe, open it and pick where the music plays (or turn on demo mode in Settings to try it).

You can also download the `.apk` directly from the [Releases](https://github.com/latchdrift/IsmaVibe/releases) page. Android 8.0+ on ARM, 64-bit or 32-bit.

**Android TV / Google TV:** install the `.apk` with the *Downloader* app (or any file manager). IsmaVibe shows up in the TV's app row and works with the remote: the arrows move between records and buttons, OK plays, Back closes panels, and left/right on the progress bar jumps 10 seconds. Weak TVs get a lighter drawing mode automatically, strong ones the full look (you can choose in Setup → *Visual effects*).

### TIDAL or YouTube Music on this device

Away from home, or no Sonos around: IsmaVibe can drive the **TIDAL or YouTube Music app on the same Android phone or tablet**, like a remote. The music plays through the device's speaker, headphones or Bluetooth, and the deck works as usual: vibe suggestions, BPM and key, Auto-DJ, DJ mode, Explore a country and favorites.

1. Install TIDAL (or YouTube Music, with Premium) on the device and sign in.
2. Open the menu at the top of the deck and choose **TIDAL Mode** or **YT Mode** (TIDAL still needs your TIDAL developer keys for suggestions; YouTube Music needs nothing else).
3. The deck asks for **Notification access**. Android only shares other apps' players with apps allowed there. IsmaVibe reads no notifications; it's the same permission smartwatches and car apps use to show and control what's playing.
4. Open the app, play any song, and come back.

How it works: reading and controlling the app (play, pause, next, seek, volume) uses Android's public media-session API. A remote can't add songs to the app's own queue, so IsmaVibe keeps its own "up next" and starts each song when the current one is about to end. To start one particular song it tries the standard ways Android offers (play from search, play from link, the Assistant's play intent, opening the song's link) and remembers the one your app version accepts. If TIDAL opens the song's page instead of playing it, IsmaVibe presses play and comes back to the deck. YouTube Music doesn't tell other apps the song's id, so IsmaVibe finds the playing song in the YouTube Music catalog by its name.

Only on Android: iPhone and iPad don't let apps control other apps' players. Performance: very light. Reading the player is a local call twice a second, with no network; the heavy parts (BPM lookups, exploring a country) are the same as with Sonos.

Ideas taken from open-source remotes: [KDE Connect](https://invent.kde.org/network/kdeconnect-android) (reading other apps' media sessions) and Google's [Media Controller Test](https://github.com/googlesamples/android-media-controller) (play from search / URI).

### Pear on a PC (YouTube Music)

1. Install Pear Desktop from its [releases page](https://github.com/pear-devs/pear-desktop/releases/latest) (on Windows the installer is still named `YouTube-Music-Web-Setup-….exe`) and sign in to YouTube Music in it.
2. In Pear: **Plugins → API Server → on**. If you don't see the menu, press **Alt**.
3. Install [Python 3.11+](https://www.python.org/downloads/), download this repo and run `scripts\start-windows.bat`. In the deck, pick **Pear on a PC**.
4. Pear asks whether to allow IsmaVibe: press **Allow** (once).
5. On the phone, tablet or TV, open the IsmaVibe app and pick **Pear on a PC**: it finds the PC on your Wi-Fi by itself. Or open the "From the tablet" address in any browser.

**Sound on the TV.** In this mode, the speaker button (🔊 *Escuchar aquí*) sends Pear's sound to the TV too: only Pear's, never anything else from the PC. It arrives about half a second later than on the PC, so turn the PC down. Needs IsmaVibe and Pear on the same Windows 10 (2004 or later) or 11 PC; about 1.5 Mbps of Wi-Fi per device listening, and the capture only runs while someone listens.

IsmaVibe never plays or downloads YouTube audio. It only tells Pear Desktop what to queue, the same way you would by clicking. Pear has plugins (ad blocking, downloads). IsmaVibe doesn't need or use any of them.

## Quick start (PC or Termux)

**Just try it (demo):**
```bash
pip install -r requirements.txt
python -m vibedeck --demo
# open http://localhost:5000
```

**For real:**
1. Get a free TIDAL developer app at [developer.tidal.com](https://developer.tidal.com): Dashboard → *Create app* → copy the Client ID and Client Secret.
2. `cp config.example.json config.json` and fill in `tidal_client_id`, `tidal_client_secret` and `country`. Optionally fill in `room` or `speaker_ip`.
3. Play any TIDAL song on Sonos from the Sonos app, so the queue has one TIDAL track for IsmaVibe to copy the format from.

You can also fill in these values from the **setup screen** (gear button, or `/setup`).
4. `python -m vibedeck`, then open the address it prints in any browser on your network (tablet, phone or the PC itself).

Step-by-step guides: **[Android (Termux)](docs/INSTALL-android.md)** · **[Windows](docs/INSTALL-windows.md)**

## Config (`config.json`)

| Key | What it is |
|---|---|
| `player` | Where the music plays: `sonos`, `tidal` (TIDAL app on this Android device), `ytmusic` (YouTube Music app on this Android device) or `pear` |
| `tidal_client_id` / `tidal_client_secret` | Your TIDAL developer app (catalog access only, no account login) |
| `country` | Two-letter country code for the TIDAL catalog, e.g. `CO`, `US` |
| `room` | Sonos room to control. Empty = the one that is playing |
| `speaker_ip` | IP address of any Sonos speaker. Use it if discovery fails (common on Android) |
| `pear_host` / `pear_port` | Where Pear Desktop runs (default `127.0.0.1`, `26538`). Its access token is kept in `vibedeck-pear.json` |
| `getsongbpm_api_key` | Free key for musical key (recommended) |
| `lastfm_api_key` | Optional. Last.fm suggestions when the catalog has no radio for the song |
| `suggestions` | Number of cards to show (default 8) |
| `autodj` | Auto-DJ mode at start: `off`, `end` (default) or `always`. You can change it any time from the UI |
| `autodj_lead_seconds` | How many seconds before a song ends Auto-DJ picks the next one (default 25) |
| `host` / `port` | Where the server listens (default `0.0.0.0:5000`) |

Each key can also be set with an environment variable, e.g. `VIBEDECK_SPEAKER_IP`.

## Active-user count

IsmaVibe collects **no personal information**. Once every 24 hours, your IsmaVibe sends one tiny signal (from one of its open screens; the PC makes sure it's only once a day for the whole install) so I can know how many people are actually using it. The signal carries only:

- a random install number, made the first time IsmaVibe runs (it says nothing about you, your PC, your music or your home),
- the mode (`sonos`, `tidal`, `ytmusic` or `pear`) and the version.

That's all. No names, no songs, no listening history, no device details, no cookies. The count goes to [GoatCounter](https://www.goatcounter.com), an open-source counter: like any website it sees the IP address that sends the signal; it only keeps the **country** it comes from (since Dec 27, 2026, so the developer can tell his own installs apart from everyone else's), and [doesn't store the IP](https://www.goatcounter.com/help/sessions). The random number lives in `vibedeck-id.json` next to your config; delete that file and you get a new one. The code is in [`vibedeck/heartbeat.py`](vibedeck/heartbeat.py). Demo mode sends nothing.

## Honest notes

- Reading what's playing, the controls and the queue use SoCo, a mature open-source Sonos library. That part is solid.
- **Queueing a TIDAL track is not a public Sonos API.** IsmaVibe copies the URI format of a TIDAL track that is already in your queue and swaps in the new track ID. This keeps your own account values. If Sonos changes that format, the deck keeps working and only the queue buttons fail.
- If you're casting from the TIDAL app, Sonos isn't using its own queue. *Play next* will warn you, and *Play now* switches playback to the Sonos queue.
- TIDAL's public catalog API doesn't return BPM or key, so IsmaVibe looks them up on Deezer and GetSongBPM and caches them. A few tracks aren't in those databases; they fall back to TIDAL similarity and popularity.
- Pear Desktop and ytmusicapi are community projects, not official. If Google changes YouTube Music, they may break until the community fixes them.
- Not affiliated with Sonos, TIDAL or Google. Sonos® and TIDAL® are trademarks of their owners; YouTube, YouTube Music and Google are trademarks of Google LLC.

## Roadmap

See [docs/ROADMAP.md](docs/ROADMAP.md). Ideas, issues and pull requests are welcome.

## Thanks

**Thanks to…** For a song to play and the next ones to show up, many pieces have to work together. These are them:

**The ones that make the music play**

- **[Sonos](https://www.sonos.com) and the free [SoCo](https://github.com/SoCo/SoCo) library**, for letting a home-made program find the speakers on your Wi-Fi, read what's playing and build the queue as if it were the official app.
- **[TIDAL](https://developer.tidal.com) and its developer API**, for the catalog, the covers and each song's "radio", where the suggestions come from.
- **[Kokoro](https://huggingface.co/hexgrad/Kokoro-82M)** and **[kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx)**, the free speech model that gives the narrator its voice, and **[sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx)** with **[eSpeak NG](https://github.com/espeak-ng/espeak-ng)**, which run it on phones and tablets.
- **[Pear Desktop](https://github.com/pear-devs/pear-desktop)**, the free YouTube Music app the community built, with the local API that lets other apps read the song and edit the queue, and **[ytmusicapi](https://github.com/sigma67/ytmusicapi)**, for YouTube Music's catalog and "radio". Together they opened the door YouTube Music never did.
- **Android's media-session API**, the one watches and cars use, for letting IsmaVibe drive the TIDAL or YouTube Music app on your phone like a remote. The idea came from two open projects: [KDE Connect](https://invent.kde.org/network/kdeconnect-android) and Google's [Media Controller Test](https://github.com/googlesamples/android-media-controller).

**The ones that give each song meaning**

- **[GetSongBPM](https://getsongbpm.com) and [Deezer](https://www.deezer.com)**, for BPM and key. With them and the **Camelot wheel**, the one DJs use to mix in harmony, IsmaVibe decides whether a song keeps, raises or lowers the energy.
- **[Last.fm](https://www.last.fm)**, for similar songs when the catalog falls short.
- **[MusicBrainz](https://musicbrainz.org) and Deezer**, for the genres made by the community and music lovers.
- **[LRCLIB](https://lrclib.net)**, the free and open lyrics database.
- **[Wikidata](https://www.wikidata.org) and [Wikipedia](https://www.wikipedia.org)**, for each artist's members, country and story. Thanks to them, *Explore a country* can travel through the music of any corner of the world.

**The ones that make it work on any screen**

- **[Python](https://www.python.org)**, the heart of IsmaVibe, and **[Chaquopy](https://chaquo.com/chaquopy/)**, which carries all of it inside an Android app.
- **Kotlin and Android's WebView**, for the TV, tablet and phone app that finds your PC on the network by itself.
- **Windows and its per-process audio capture**, which sends only Pear's sound to the TV and nothing else, and its mixer, which lets the deck set Pear's volume.
- **[GitHub Actions](https://github.com/features/actions)**, which builds and signs every version in the cloud, and **[Obtainium](https://github.com/ImranR98/Obtainium)**, which delivers it to everyone without app stores.
- **[GoatCounter](https://www.goatcounter.com)**, for counting active users without collecting a single piece of personal data.

**The ones who gave it a soul**

- **[SERRAFON](https://github.com/SERRAFON)**, who first pointed me to Pear Desktop (IsmaVibe plays YouTube Music too because of him), designed and built *Styles and Colors* ([his module](https://github.com/Serrafon/Style-and-Colors----VibeDeck-Rebel-Edition-for-YM-)) and tests every version before anyone else.
- **Marrón**, tester and source of ideas. Picking the music by continent and region is his.
- **My family**, who listened to it, criticized it and gave it ideas: a DJ who travels the world, and a zombie hand that had to stop looking like a Pac-Man ghost.
- The **pixel DJ**, his 210 flags, his landscapes and his graveyard: all drawn by hand, dot by dot, copied from no one.
- **[Project Nayuki's QR Code generator](https://www.nayuki.io/page/qr-code-generator-library)** (MIT), which draws the party mode's QR code.

*Data licenses:* Wikidata facts are CC0; Wikipedia reviews are CC BY-SA 4.0, and each card credits and links its article. Lyrics belong to their authors and publishers.

## License

**GPL-3.0-or-later** © 2026 latchdrift — see [LICENSE](LICENSE).

IsmaVibe is free software: anyone can use it, study it, share it and improve it. If you distribute IsmaVibe or a modified version, it must stay open source under the same license and keep the original credits — it can't be turned into a closed-source product. Versions up to v0.4.0 were published under the MIT license.

**Estilos y Colores** los diseñó y programó [SERRAFON](https://github.com/SERRAFON) ([su módulo](https://github.com/Serrafon/Style-and-Colors----VibeDeck-Rebel-Edition-for-YM-)).

**Licencia (español):** IsmaVibe es software libre bajo GPL-3.0. Cualquiera puede usarlo, estudiarlo, compartirlo y mejorarlo, pero si lo distribuye, o una versión modificada, debe seguir siendo código abierto con la misma licencia y conservar los créditos originales. Nadie puede convertirlo en un producto de código cerrado.

---

## Español

**IsmaVibe es una consola tipo DJ.** En pantalla grande muestra la canción que está sonando y te sugiere las siguientes según la vibra. Con un toque las metes en la cola. En casa con Sonos y TIDAL, en la calle con TIDAL o YouTube Music del celular Android, o con YouTube Music en Pear Desktop en un PC. La usas desde la app de Android o desde cualquier navegador de tu red: una tablet, un TV, un celular o el mismo PC.

**Dónde suena la música:** abre el menú de arriba de la consola (o *Configuración → ¿Dónde suena la música?*) y elige tu modo: **Sonos Mode**, **TIDAL Mode**, **YT Mode** o **YT Pear Mode**. Todo lo demás funciona igual en los cuatro.

| Modo | Dónde suena | Canciones y sugerencias de | Necesitas |
|---|---|---|---|
| 🏠 **Sonos en casa** | Tus parlantes Sonos | TIDAL | Sonos en el mismo Wi-Fi + llaves gratis de desarrollador de TIDAL |
| 📱 **TIDAL aquí** | Este celular o tablet Android (parlante, audífonos, Bluetooth) | TIDAL | La app de TIDAL con tu cuenta + las mismas llaves |
| 📱 **YouTube Music aquí** | Este celular o tablet Android | YouTube Music | La app de YouTube Music con **Premium** (sin él se pausa cuando no está en pantalla) |
| 💻 **Pear en un PC** | El PC con [Pear Desktop](https://github.com/pear-devs/pear-desktop) (y si quieres, el TV) | YouTube Music | Pear Desktop + IsmaVibe en ese PC |

Los dos modos "aquí" solo están en la app de Android. En la app, *Pear en un PC* significa que la app busca el PC en tu Wi-Fi y muestra su consola. Cambiar de modo no pesa nada mientras lo usas: solo corre el modo elegido, y al cambiar se arma el reproductor y el catálogo una vez (un segundo o dos).

**La notificación (Android):** mientras IsmaVibe corre, Android muestra una notificación, también en la pantalla de bloqueo, con lo que está haciendo el DJ (*DJ al mando*, *DJ de respaldo* o *El DJ solo sugiere*, más el filtro de energía, el país que estás explorando y dónde suena), la canción actual con su carátula, la siguiente (la de la cola o la que va a elegir el DJ) y los botones **⏮ ⏯ ⏭** y **Detener**. Es muy liviana: pide un resumen de unos cientos de bytes cada 2 segundos con la pantalla prendida y cada 5 con la pantalla apagada, solo se redibuja cuando algo cambia y baja cada carátula una vez, pequeñita. En los TV no aparece en el modo *Pear en un PC*, porque nadie la vería.

**Qué hace**
- Muestra lo que suena en Sonos: carátula, título, artista, progreso (puedes arrastrarlo para moverte en la canción), controles y volumen.
- Sugiere canciones parecidas usando la API oficial de TIDAL, cada una con su carátula.
- Les da un puntaje de **vibra** de 0 a 100 que combina **BPM** (cuenta mitad y doble tiempo), **tonalidad** en la rueda Camelot que usan los DJs, popularidad y el ranking de similitud de TIDAL. El BPM llega de Deezer (sin configurar nada) y la tonalidad de [GetSongBPM](https://getsongbpm.com) (llave gratuita). Sin la llave de GetSongBPM funciona igual, solo con BPM. Si ninguna base conoce la canción, aparece como *unmatched* y el **manual matching** arranca solo: escucha su muestra de 30 segundos y estima el BPM y la tonalidad (salen con ~). En la configuración se puede dejar a pedido, con botón.
- Entre más cerca del vinilo central, mejor vibra; las que no caben van en una segunda línea más afuera.
- Tiene un filtro de energía: **Todo**, **Mantener ⇔**, **Subir ⇧** o **Bajar ⇩**, que resalta los discos que van en esa dirección. **Mantener** además se queda en el mismo tipo de música o uno vecino (rock con metal, salsa con merengue; nunca de rock a salsa o country), y el Auto-DJ también lo respeta.
- **Luz y Sombra (☀️ / 🌑):** *Luz* deja pasar solo canciones en tono mayor y *Sombra* solo en tono menor. Es estricto: si no se conoce la tonalidad, la canción no entra, y el Auto-DJ también lo cumple. El ambiente cambia desde la siguiente canción, o al instante con **▶ Ya**; lo que eligió la gente se queda en la cola. El tono no siempre es el ánimo de la letra.
- **Épica (🏟️):** solo himnos, las canciones que se cantan entre todos. Salen de una lista base y de listas públicas de Deezer en las que coincide más de una. Se combina con Luz, Sombra o un país.
- **País:** elige un país y solo salen sus artistas, buscados en toda la radio de la canción (no solo en los discos de la pantalla). El Auto-DJ les da prioridad y, si no hay ninguno, sigue con los demás. El país del artista que suena sale como bandera junto al BPM y la tonalidad.
- **Continentes y regiones (🌎🌍🌏):** el mismo menú acepta un continente entero o una parte: América (Norteamérica, Centroamérica, el Caribe, Suramérica), Europa (norte, occidental, sur, este), Asia (oriental, sudeste, sur, central, Medio Oriente), África y Oceanía. También con estilo: *Folk metal* de *Europa del norte*.
- **Favoritas (♥):** guarda con un toque las canciones que te encantan y vuelve a ponerlas desde tu lista, en cualquier pantalla.
- **Explorar un país (🌎):** elige cualquier país y IsmaVibe busca su música, pone primero las canciones más parecidas a lo que suena (BPM y tonalidad) y el Auto-DJ te lleva de viaje por allá.
- **Modo DJ (⚡):** un DJ en pixeles llena la pantalla y pone la música por ti: pon una canción y él sigue con esa vibra, moviéndose al ritmo de cada canción, con BPM, tonalidad, la hora y tu ciudad en la esquina. Algunas bandas esconden una sorpresa, y el DJ viaja al país de cada canción: los colores de su bandera en la bufanda y un paisaje de esa parte del mundo.
- **Info del artista (ⓘ):** toca la *i* junto a quien suena: integrantes (Wikidata) y una breve reseña de Wikipedia, con el enlace al artículo.
- **Español o inglés:** cada pantalla sigue el idioma de su equipo, o lo eliges en *Temas → Idioma*.
- **Temas (Estilos y Colores):** un botón con dos secciones: tres acomodos de los discos (*Original* alrededor del tocadiscos, *Fila* debajo de un tocadiscos más grande, *Lista* en columna) y cinco paletas para todo el entorno: Original, Océano, Fuego, Esmeralda y **Al ritmo de la música**, donde cada canción toma el color de su tonalidad en la rueda Camelot y la luz del fondo late con sus BPM. Cada pantalla recuerda su elección.
- **iPhone y iPad:** abre la dirección del deck en Safari y elige *Compartir → Agregar a inicio*: se abre como una app, con su propio ícono.
- **Género y subgéneros:** bajo la canción sale el género principal (de Deezer) y hasta dos subgéneros de [MusicBrainz](https://musicbrainz.org), por ejemplo *ROCK · Hard rock · Glam metal*.
- **Modo noche:** con el botón de la luna todo queda en escala de grises.
- **Modo letra:** con el botón de letra la consola se vuelve karaoke: el disco gira a la izquierda con el estado del Auto-DJ, el BPM y la tonalidad, y a la derecha la letra va subiendo al ritmo de la canción con la línea actual resaltada. Las letras vienen de [LRCLIB](https://lrclib.net), una base libre y abierta; IsmaVibe no incluye ninguna letra, las pide mientras suena la canción.
- Tiene tres botones: **Poner después de esta**, **Sonar ya** y **Al final de la cola**, y te dice en qué puesto quedó tu canción y en cuánto suena. Tocando *EN COLA* ves la cola completa del Sonos.
- **Modo fiesta (QR):** los invitados escanean un QR y piden canciones desde el navegador de su celular, en el mismo Wi-Fi y sin instalar nada. Lo que piden va al final de la cola y la consola muestra quién pidió qué. Cada fiesta tiene un código nuevo.
- **Cola propia (Sonos):** IsmaVibe no hereda la cola vieja del Sonos. Si abres la consola después de unas horas, solo se queda la canción que suena, y el Auto-DJ y la gente arman la nueva.
- **Visualizador en pixeles:** barras LED alrededor del disco que saltan con cada beat, como el viejo Winamp. En los TV viene apagado.
- **Auto-DJ** con un switch arriba. *Apagado* solo sugiere. *Al final de la cola* (por defecto) respeta tu cola y, cuando se va a acabar, agrega la mejor sugerencia para que la música no pare. *Siempre* pone la mejor sugerencia después de cada canción, pero si alguien ya encoló algo, deja que suene primero lo suyo. Nunca repite el artista que está sonando ni canciones que ya están en la cola.
- Funciona desde cualquier navegador: tablet o PC en horizontal, o celular, en pantalla completa, y se puede agregar al inicio de Android.

**App Android:** instala [Obtainium](https://github.com/ImranR98/Obtainium), toca *Add app*, pega `https://github.com/latchdrift/IsmaVibe` e instala IsmaVibe. Al abrirla te pregunta dónde suena la música (o activa el modo demo en la configuración). También puedes bajar el `.apk` desde *Releases*. En un **TV con Android** se instala con la app *Downloader*, aparece en la fila de apps y se maneja con el control: las flechas mueven entre discos y botones, OK selecciona y Atrás cierra los paneles.

**Cómo arrancar**
- Guía paso a paso en Android con Termux: [docs/INSTALL-android.md](docs/INSTALL-android.md)
- En Windows: [docs/INSTALL-windows.md](docs/INSTALL-windows.md)
- Para probar sin parlantes: `python -m vibedeck --demo`

**Conteo de usuarios activos:** IsmaVibe **no recolecta información personal**. Cada 24 horas, tu IsmaVibe envía una sola señal diminuta (desde una de sus pantallas abiertas; el PC se asegura de que sea una sola al día por instalación) para saber cuántas personas lo están usando. Lleva solamente un número de instalación al azar (creado la primera vez que corre IsmaVibe; no dice nada de ti, de tu PC, de tu música ni de tu casa), el modo (`sonos`, `tidal`, `ytmusic` o `pear`) y la versión. Eso es todo: ni nombres, ni canciones, ni historial, ni datos del equipo, ni cookies. El conteo llega a [GoatCounter](https://www.goatcounter.com), un contador de código abierto: como cualquier sitio web ve la IP que envía la señal; solo guarda el **país** desde donde llega (desde el 27-dic-2026, para que el desarrollador pueda separar sus propias instalaciones de las de los demás), y [no guarda la IP](https://www.goatcounter.com/help/sessions). El número vive en `vibedeck-id.json` junto a tu configuración; si borras ese archivo, se crea uno nuevo. El código está en [`vibedeck/heartbeat.py`](vibedeck/heartbeat.py). El modo demo no envía nada.

**¿Sin Sonos? TIDAL o YouTube Music en este dispositivo:** abre el menú de arriba y elige *TIDAL Mode* o *YT Mode* (YouTube Music necesita Premium). IsmaVibe maneja esa app del mismo celular o tablet como un control remoto (suena por su parlante, audífonos o Bluetooth) y todo lo demás funciona igual: sugerencias, BPM y tonalidad, Auto-DJ, Modo DJ, Explorar un país y favoritos. Android te pide el *acceso a notificaciones*: IsmaVibe no lee tus notificaciones, es el mismo permiso que usan los relojes y los carros para mostrar y controlar lo que suena. Como un control remoto no puede meter canciones en la cola de la app, IsmaVibe lleva su propia cola y pone cada canción cuando la anterior está por terminar. Solo Android (iPhone y iPad no lo permiten). Muy liviano: leer el reproductor es una consulta local dos veces por segundo, sin red.

**🎙 Narrador:** como un DJ de radio, al final de cada canción anuncia la siguiente y termina unos 10 segundos antes de que acabe: quién la canta, quién toca la batería y el bajo (los del año de la canción), el año y una reseña corta. Viene encendido; con el botón **🎙 LOCUTOR** del reproductor lo apagas o lo enciendes en cada dispositivo. Habla en inglés por defecto (español en *Configuración → Narrador*). La voz es **Kokoro** (Michael): en el PC se elige en la configuración y el PC la descarga una vez (unos 120 MB); en la app de Android, en un celular o tablet de 64 bits, se elige *Michael · Kokoro* y la app la descarga una vez (unos 122 MB) y la genera en el propio dispositivo, también para los Sonos. Si no (TV, equipos de 32 bits, español), la voz del dispositivo. La música baja mientras habla. Rendimiento: apagado, nada; encendido, una consulta a MusicBrainz por canción y por artista nuevos (guardadas), y con Kokoro cerca de un segundo de CPU del PC por presentación y unos 300 MB de RAM; celulares y TV solo reproducen un audio pequeño. Michael en el celular o la tablet: unos segundos de CPU por canción (más o menos lo que dura la frase en un celular reciente), empezando ~110 s antes del final para que esté a tiempo (si no, habla la voz del sistema), y ~300 MB de RAM mientras el narrador está encendido.

**Pear en un PC (YouTube Music):** instala [Pear Desktop](https://github.com/pear-devs/pear-desktop/releases/latest), entra con tu cuenta de YouTube Music y activa *Plugins → API Server*. Corre `scripts\start-windows.bat`, elige *Pear en un PC* en la consola y dale *Permitir* en Pear la primera vez. En el TV o el celular, la app de IsmaVibe encuentra el PC sola. Con el botón 🔊 *Escuchar aquí* el sonido de Pear (solo el de Pear) sale también por el TV. IsmaVibe nunca reproduce ni descarga audio de YouTube: solo le dice a Pear qué poner en la cola. Pear tiene plugins (bloqueo de anuncios, descargas). IsmaVibe no los necesita ni los usa.

**Notas honestas**
- Leer el Sonos es estable.
- Pear Desktop y ytmusicapi son proyectos de la comunidad, no oficiales: si Google cambia YouTube Music, pueden fallar hasta que la comunidad los arregle.
- Meter canciones de TIDAL a la cola usa el mismo formato interno que la app de Sonos. Ese formato no es una API pública, así que si Sonos lo cambia, los botones de cola pueden fallar, pero la pantalla sigue funcionando.
- Antes de usarlo, pon al menos una canción de TIDAL desde la app de Sonos, para que IsmaVibe copie el formato de tu cuenta.

### Por qué lo hice

Siempre fui un DJ en silencio. De esos que en una reunión están pendientes de la siguiente canción, que leen el ambiente y saben cuándo subirle y cuándo dejar que la música respire, aunque nunca hayan tenido una cabina.

IsmaVibe nació de eso: de querer que la música de mi casa sonara como si alguien la estuviera cuidando. Que una canción llevara a la otra sin cortar la vibra, y que cualquiera, desde una tablet o un celular, pudiera sumarse.

Lo construí en mis noches y fines de semana, con mi familia como primer público. Mis hijos le pusieron ideas. Uno quiso que el DJ viajara por el mundo y otro se rió de una mano de zombi que parecía un fantasma de Pac-Man, hasta que quedó bien. Mis amigos lo probaron canción por canción. Por eso IsmaVibe tiene un poco de cada uno de ellos.

**La canción completa, de principio a fin.** Me encanta respetar la canción entera. IsmaVibe no la recorta ni la funde con la siguiente: la introducción y el final también son parte de ella. El único que habla sobre el final es el locutor, porque así la música no pierde su dinámica. Por eso tiene un interruptor ON / OFF (🎙 LOCUTOR, en el reproductor): si prefieres oír hasta la última nota, lo apagas y listo.

Es gratis y lo seguirá siendo. No es un producto: es mi forma de agradecerle a la música todo lo que me ha dado. Si alguna vez una canción que te sugirió te hizo cerrar los ojos o sacar a bailar a alguien, ya valió la pena.

Gracias por dejarlo sonar en tu casa.

— **Isma** · *latchdrift* · Bogotá · [github.com/latchdrift/IsmaVibe](https://github.com/latchdrift/IsmaVibe) · software libre (GPL)

### Agradecimientos

**Gracias a…** Para que suene una canción y aparezcan las siguientes, muchas piezas tienen que trabajar juntas. Estas son:

**Los que hacen sonar la música**

- **[Sonos](https://www.sonos.com) y la librería libre [SoCo](https://github.com/SoCo/SoCo)**, por dejar que un programa casero encuentre los parlantes en tu Wi-Fi, lea qué suena y arme la cola como si fuera la app oficial.
- **[TIDAL](https://developer.tidal.com) y su API para desarrolladores**, por el catálogo, las portadas y la «radio» de cada canción, de donde salen las sugerencias.
- **[Pear Desktop](https://github.com/pear-devs/pear-desktop)**, la app libre de YouTube Music que hizo la comunidad, con la API local que deja leer la canción y editar la cola, y **[ytmusicapi](https://github.com/sigma67/ytmusicapi)**, por el catálogo y la «radio» de YouTube Music. Entre las dos abrieron la puerta que YouTube Music nunca abrió.
- **Android y su API de sesiones de medios**, la misma que usan los relojes y los carros, por dejar que IsmaVibe maneje la app de TIDAL o de YouTube Music de tu celular como un control remoto. La idea salió de dos proyectos abiertos: [KDE Connect](https://invent.kde.org/network/kdeconnect-android) y el [Media Controller Test](https://github.com/googlesamples/android-media-controller) de Google.

**Los que le dan sentido a cada canción**

- **[GetSongBPM](https://getsongbpm.com) y [Deezer](https://www.deezer.com)**, por el BPM y la tonalidad. Con esos datos y la **rueda de Camelot**, la misma que usan los DJ para mezclar en armonía, IsmaVibe decide si una canción mantiene, sube o baja la energía.
- **[Last.fm](https://www.last.fm)**, por las canciones parecidas cuando el catálogo no alcanza.
- **[MusicBrainz](https://musicbrainz.org) y Deezer**, por los géneros que hacen la comunidad y los melómanos.
- **[LRCLIB](https://lrclib.net)**, la base de letras libre y abierta.
- **[Wikidata](https://www.wikidata.org) y [Wikipedia](https://www.wikipedia.org)**, por los integrantes, el país y la historia de cada artista. Gracias a ellas, *Explorar un país* puede recorrer la música de cualquier rincón del mundo.

**Los que lo hacen funcionar en cualquier pantalla**

- **[Python](https://www.python.org)**, el corazón de IsmaVibe, y **[Chaquopy](https://chaquo.com/chaquopy/)**, que lo lleva completo adentro de una app de Android.
- **Kotlin y el WebView de Android**, por la app de TV, tablet y celular que encuentra tu PC sola en la red.
- **Windows y su captura de audio por proceso**, que manda al TV solo el sonido de Pear, nada más, y su mezclador, que deja manejar el volumen de Pear desde la consola.
- **[GitHub Actions](https://github.com/features/actions)**, que compila y firma cada versión en la nube, y **[Obtainium](https://github.com/ImranR98/Obtainium)**, que se la lleva a todos sin tiendas de por medio.
- **[GoatCounter](https://www.goatcounter.com)**, por contar usuarios activos sin recoger un solo dato personal.

**Los que le pusieron alma**

- **[SERRAFON](https://github.com/SERRAFON)**, que me mostró Pear Desktop (por él IsmaVibe también suena con YouTube Music), diseñó y programó *Estilos y Colores* ([su módulo](https://github.com/Serrafon/Style-and-Colors----VibeDeck-Rebel-Edition-for-YM-)) y prueba cada versión antes que nadie.
- **Marrón**, tester y fuente de ideas. Suya es la de elegir la música por continente y por región.
- **Mi familia**, que lo escuchó, lo criticó y le dio ideas: un DJ que viaja por el mundo, y una mano de zombi que tuvo que dejar de parecer un fantasma de Pac-Man.
- El **DJ en pixeles**, sus 210 banderas, sus paisajes y su cementerio: todo dibujado a mano, punto por punto, sin copiar a nadie.
