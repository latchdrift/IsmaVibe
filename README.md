# IsmaVibe for Sonos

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

**A DJ-style "now playing" deck for Sonos, with next-song suggestions that follow the vibe of what's playing.**
Runs on your PC or an Android tablet, and you use it from any browser on your home network: a tablet, a phone or the PC itself. Works with TIDAL.

*[Español abajo](#español)*

![IsmaVibe on a tablet](docs/screenshots/tablet-demo.png)

---

## Why I built this

I play music at home through Sonos and TIDAL. At parties I wanted a big screen with the song that's playing and a few good options for what comes next, and one tap to queue them. The Sonos app wasn't made for that, so I built IsmaVibe.

## What it does

- **Now playing, big.** Album art, title, artist, progress (drag it to move through the song), play/pause/skip and volume, read live from your Sonos system.
- **"What's next" cards.** TIDAL's similar tracks for the current song, each with its cover art.
- **Vibe match.** Every suggestion gets a score from 0 to 100 that weighs **BPM** (half and double time count), **harmonic key** on the Camelot wheel that DJs use, popularity and TIDAL's own similarity ranking. BPM comes from Deezer (matched by ISRC, no setup) and key from [GetSongBPM](https://getsongbpm.com) (free API key). Without a GetSongBPM key it still works, just with BPM only. When neither database knows a song, it's tagged *unmatched* and **manual matching** kicks in on its own: IsmaVibe listens to the 30-second preview and estimates BPM and key (shown with a ~). It can be switched to on-demand in Setup.
- **Closer = better.** The best matches hug the center record; the rest sit on an outer line.
- **Energy filter.** *All*, *Keep ⇔*, *Raise ⇧* or *Lower ⇩* lights up the records going that way, so you can steer the party. *Keep* also stays in the same kind of music or a close one (rock with metal, salsa with merengue; never rock to salsa or country), and Auto-DJ follows it too.
- **Country.** Pick a country and only its artists show, searched across the song's whole radio (not just the records on screen). Auto-DJ gives them priority and, if there are none, keeps the music going with the rest. The playing artist's country shows as a flag next to BPM and key.
- **Favorites (♥).** Save the songs you love with one tap and play them again from your list, on any screen.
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
- **Auto-DJ.** A switch at the top with three settings. *Off* only shows suggestions. *At end of queue* (the default) respects your queue and adds the best match only when it is about to run out, so the music never stops. *Always* puts the best match right after every song. In *Always* it lets songs people queued play first. It never repeats the current artist or songs already in the queue, and it runs in the server, so it keeps going even if the screen you're using turns off.
- **Any screen, any browser.** Landscape layout for tablets and PCs, single column for phones, full screen, and you can add it to the Android home screen.
- **Demo mode.** Try the whole UI with no speakers and no API keys.

## How it works

```
 Tablet / phone browser  ──HTTP──►  IsmaVibe (Python)  ──UPnP/SoCo──►  Sonos speakers (your LAN)
                                         │
                                         ├──HTTPS──►  TIDAL catalog API (similar tracks, popularity, cover art)
                                         └──HTTPS──►  Deezer + GetSongBPM (BPM and key, cached)
                                                      Last.fm (optional fallback)
```

IsmaVibe is a small Python server that runs on any device on your home network: an Android tablet or phone (with Termux), or a Windows/Mac/Linux PC. Sonos speakers only accept control from inside the local network, so it has to run at home. More detail in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Android app

The easiest way: install the **IsmaVibe app** on your Android tablet or phone. The server runs inside the app, so you don't need a PC.

1. Install [Obtainium](https://github.com/ImranR98/Obtainium) (it installs and updates apps straight from GitHub Releases).
2. In Obtainium tap **Add app** and paste `https://github.com/latchdrift/IsmaVibe-Sonos`.
3. Install IsmaVibe, open it and fill in the setup screen (or turn on demo mode to try it).

You can also download the `.apk` directly from the [Releases](https://github.com/latchdrift/IsmaVibe-Sonos/releases) page. Android 8.0+ on ARM, 64-bit or 32-bit.

**Android TV / Google TV:** install the `.apk` with the *Downloader* app (or any file manager). IsmaVibe shows up in the TV's app row and works with the remote: the arrows move between records and buttons, OK plays, Back closes panels, and left/right on the progress bar jumps 10 seconds. Weak TVs get a lighter drawing mode automatically, strong ones the full look (you can choose in Setup → *Visual effects*).

### No Sonos? TIDAL on this device (beta)

Away from home, or no Sonos around: IsmaVibe can drive the **TIDAL app on the same Android phone or tablet**, like a remote. The music plays through the device's speaker, headphones or Bluetooth, and the deck works as usual: vibe suggestions, BPM and key, Auto-DJ, DJ mode, Explore a country and favorites.

1. Install TIDAL on the device and sign in.
2. In IsmaVibe's setup choose **Where does the music play? → TIDAL on this device** (your TIDAL developer keys are still needed for suggestions).
3. The deck asks for **Notification access**. Android only shares other apps' players with apps allowed there. IsmaVibe reads no notifications; it's the same permission smartwatches and car apps use to show and control what's playing.
4. Open TIDAL, play any song, and come back.

How it works: reading and controlling TIDAL (play, pause, next, seek, volume) uses Android's public media-session API. A remote can't add songs to TIDAL's own queue, so IsmaVibe keeps its own "up next" and starts each song when the current one is about to end. To start one particular song it tries the standard ways Android offers (play from link, play from search, the Assistant's play intent, opening the song's link) and remembers the one your TIDAL version accepts. If TIDAL opens the song's page instead of playing it, IsmaVibe presses play and comes back to the deck.

Only on Android: iPhone and iPad don't let apps control other apps' players. Performance: very light. Reading the player is a local call twice a second, with no network; the heavy parts (BPM lookups, exploring a country) are the same as with Sonos.

Ideas taken from open-source remotes: [KDE Connect](https://invent.kde.org/network/kdeconnect-android) (reading other apps' media sessions) and Google's [Media Controller Test](https://github.com/googlesamples/android-media-controller) (play from search / URI).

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
| `tidal_client_id` / `tidal_client_secret` | Your TIDAL developer app (catalog access only, no account login) |
| `country` | Two-letter country code for the TIDAL catalog, e.g. `CO`, `US` |
| `room` | Sonos room to control. Empty = the one that is playing |
| `speaker_ip` | IP address of any Sonos speaker. Use it if discovery fails (common on Android) |
| `lastfm_api_key` | Optional. Last.fm suggestions when the current song is not from TIDAL |
| `suggestions` | Number of cards to show (default 8) |
| `autodj` | Auto-DJ mode at start: `off`, `end` (default) or `always`. You can change it any time from the UI |
| `autodj_lead_seconds` | How many seconds before a song ends Auto-DJ picks the next one (default 25) |
| `host` / `port` | Where the server listens (default `0.0.0.0:5000`) |

Each key can also be set with an environment variable, e.g. `VIBEDECK_SPEAKER_IP`.

## Active-user count

IsmaVibe collects **no personal information**. Once every 24 hours, your IsmaVibe sends one tiny signal (from one of its open screens; the PC makes sure it's only once a day for the whole install) so I can know how many people are actually using it. The signal carries only:

- a random install number, made the first time IsmaVibe runs (it says nothing about you, your PC, your music or your home),
- the edition and the version.

That's all. No names, no songs, no listening history, no device details, no cookies. The count goes to [GoatCounter](https://www.goatcounter.com), an open-source counter: like any website it sees the IP address that sends the signal, and [it doesn't store it](https://www.goatcounter.com/help/sessions). The random number lives in `vibedeck-id.json` next to your config; delete that file and you get a new one. The code is in [`vibedeck/heartbeat.py`](vibedeck/heartbeat.py). Demo mode sends nothing.

## Honest notes

- Reading what's playing, the controls and the queue use SoCo, a mature open-source Sonos library. That part is solid.
- **Queueing a TIDAL track is not a public Sonos API.** IsmaVibe copies the URI format of a TIDAL track that is already in your queue and swaps in the new track ID. This keeps your own account values. If Sonos changes that format, the deck keeps working and only the queue buttons fail.
- If you're casting from the TIDAL app, Sonos isn't using its own queue. *Play next* will warn you, and *Play now* switches playback to the Sonos queue.
- TIDAL's public catalog API doesn't return BPM or key, so IsmaVibe looks them up on Deezer and GetSongBPM and caches them. A few tracks aren't in those databases; they fall back to TIDAL similarity and popularity.
- Not affiliated with Sonos or TIDAL. Sonos® and TIDAL® are trademarks of their owners.

## Roadmap

See [docs/ROADMAP.md](docs/ROADMAP.md). Ideas, issues and pull requests are welcome.

## Credits

- Music catalog and similar tracks: [TIDAL](https://developer.tidal.com).
- BPM and key data: [GetSongBPM](https://getsongbpm.com) and [Deezer](https://www.deezer.com).
- Genres: [Deezer](https://www.deezer.com) and [MusicBrainz](https://musicbrainz.org) (community genres).
- Lyrics: [LRCLIB](https://lrclib.net), the free and open lyrics database. Lyrics belong to their authors and publishers.
- Artist info: members, years and country from [Wikidata](https://www.wikidata.org) (CC0), with [MusicBrainz](https://musicbrainz.org) as a fallback; reviews from [Wikipedia](https://www.wikipedia.org) (CC BY-SA 4.0). Each card credits and links its article.
- Styles and Colors: designed and built by [SERRAFON](https://github.com/SERRAFON) ([his module](https://github.com/Serrafon/Style-and-Colors----VibeDeck-Rebel-Edition-for-YM-)).

## License

**GPL-3.0-or-later** © 2026 latchdrift — see [LICENSE](LICENSE).

IsmaVibe is free software: anyone can use it, study it, share it and improve it. If you distribute IsmaVibe or a modified version, it must stay open source under the same license and keep the original credits — it can't be turned into a closed-source product. Versions up to v0.4.0 were published under the MIT license.

**Estilos y Colores** los diseñó y programó [SERRAFON](https://github.com/SERRAFON) ([su módulo](https://github.com/Serrafon/Style-and-Colors----VibeDeck-Rebel-Edition-for-YM-)).

**Licencia (español):** IsmaVibe es software libre bajo GPL-3.0. Cualquiera puede usarlo, estudiarlo, compartirlo y mejorarlo, pero si lo distribuye, o una versión modificada, debe seguir siendo código abierto con la misma licencia y conservar los créditos originales. Nadie puede convertirlo en un producto de código cerrado.

---

## Español

**IsmaVibe es una consola tipo DJ para Sonos.** En pantalla grande muestra la canción que está sonando y te sugiere las siguientes según la vibra. Con un toque las metes en la cola. Funciona con TIDAL. Corre en tu PC o en una tablet Android, y lo usas desde cualquier navegador de tu red de la casa: una tablet, un celular o el mismo PC.

**Qué hace**
- Muestra lo que suena en Sonos: carátula, título, artista, progreso (puedes arrastrarlo para moverte en la canción), controles y volumen.
- Sugiere canciones parecidas usando la API oficial de TIDAL, cada una con su carátula.
- Les da un puntaje de **vibra** de 0 a 100 que combina **BPM** (cuenta mitad y doble tiempo), **tonalidad** en la rueda Camelot que usan los DJs, popularidad y el ranking de similitud de TIDAL. El BPM llega de Deezer (sin configurar nada) y la tonalidad de [GetSongBPM](https://getsongbpm.com) (llave gratuita). Sin la llave de GetSongBPM funciona igual, solo con BPM. Si ninguna base conoce la canción, aparece como *unmatched* y el **manual matching** arranca solo: escucha su muestra de 30 segundos y estima el BPM y la tonalidad (salen con ~). En la configuración se puede dejar a pedido, con botón.
- Entre más cerca del vinilo central, mejor vibra; las que no caben van en una segunda línea más afuera.
- Tiene un filtro de energía: **Todo**, **Mantener ⇔**, **Subir ⇧** o **Bajar ⇩**, que resalta los discos que van en esa dirección. **Mantener** además se queda en el mismo tipo de música o uno vecino (rock con metal, salsa con merengue; nunca de rock a salsa o country), y el Auto-DJ también lo respeta.
- **País:** elige un país y solo salen sus artistas, buscados en toda la radio de la canción (no solo en los discos de la pantalla). El Auto-DJ les da prioridad y, si no hay ninguno, sigue con los demás. El país del artista que suena sale como bandera junto al BPM y la tonalidad.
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
- **Auto-DJ** con un switch arriba. *Apagado* solo sugiere. *Al final de la cola* (por defecto) respeta tu cola y, cuando se va a acabar, agrega la mejor sugerencia para que la música no pare. *Siempre* pone la mejor sugerencia después de cada canción, pero si alguien ya encoló algo, deja que suene primero lo suyo. Nunca repite el artista que está sonando ni canciones que ya están en la cola.
- Funciona desde cualquier navegador: tablet o PC en horizontal, o celular, en pantalla completa, y se puede agregar al inicio de Android.

**App Android:** instala [Obtainium](https://github.com/ImranR98/Obtainium), toca *Add app*, pega `https://github.com/latchdrift/IsmaVibe-Sonos` e instala IsmaVibe. Al abrirla te pide la configuración (o activa el modo demo). También puedes bajar el `.apk` desde *Releases*. En un **TV con Android** se instala con la app *Downloader*, aparece en la fila de apps y se maneja con el control: las flechas mueven entre discos y botones, OK selecciona y Atrás cierra los paneles.

**Cómo arrancar**
- Guía paso a paso en Android con Termux: [docs/INSTALL-android.md](docs/INSTALL-android.md)
- En Windows: [docs/INSTALL-windows.md](docs/INSTALL-windows.md)
- Para probar sin parlantes: `python -m vibedeck --demo`

**Conteo de usuarios activos:** IsmaVibe **no recolecta información personal**. Cada 24 horas, tu IsmaVibe envía una sola señal diminuta (desde una de sus pantallas abiertas; el PC se asegura de que sea una sola al día por instalación) para saber cuántas personas lo están usando. Lleva solamente un número de instalación al azar (creado la primera vez que corre IsmaVibe; no dice nada de ti, de tu PC, de tu música ni de tu casa), la edición y la versión. Eso es todo: ni nombres, ni canciones, ni historial, ni datos del equipo, ni cookies. El conteo llega a [GoatCounter](https://www.goatcounter.com), un contador de código abierto: como cualquier sitio web ve la IP que envía la señal, y [no la guarda](https://www.goatcounter.com/help/sessions). El número vive en `vibedeck-id.json` junto a tu configuración; si borras ese archivo, se crea uno nuevo. El código está en [`vibedeck/heartbeat.py`](vibedeck/heartbeat.py). El modo demo no envía nada.

**¿Sin Sonos? TIDAL en este dispositivo (beta):** en la configuración de la app elige *¿Dónde suena la música? → TIDAL en este dispositivo*. IsmaVibe maneja la app de TIDAL del mismo celular o tablet como un control remoto (suena por su parlante, audífonos o Bluetooth) y todo lo demás funciona igual: sugerencias, BPM y tonalidad, Auto-DJ, Modo DJ, Explorar un país y favoritos. Android te pide el *acceso a notificaciones*: IsmaVibe no lee tus notificaciones, es el mismo permiso que usan los relojes y los carros para mostrar y controlar lo que suena. Como un control remoto no puede meter canciones en la cola de TIDAL, IsmaVibe lleva su propia cola y pone cada canción cuando la anterior está por terminar. Solo Android (iPhone y iPad no lo permiten). Muy liviano: leer el reproductor es una consulta local dos veces por segundo, sin red.

**Notas honestas**
- Leer el Sonos es estable.
- Meter canciones de TIDAL a la cola usa el mismo formato interno que la app de Sonos. Ese formato no es una API pública, así que si Sonos lo cambia, los botones de cola pueden fallar, pero la pantalla sigue funcionando.
- Antes de usarlo, pon al menos una canción de TIDAL desde la app de Sonos, para que IsmaVibe copie el formato de tu cuenta.
